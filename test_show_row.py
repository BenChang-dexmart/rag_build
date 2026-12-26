"""DEXRAG_SHOWROW (show_row.py), CPU: a stand-in says what the model would; the fact route, the check, the hand-over tables and the service
are the real ones, the rows are the manuals' own. ADDED is what the model writes beside the manual: the check takes the sentence out for it."""
from __future__ import annotations

import json
import os

import pytest

os.environ.setdefault("DEXRAG_MVP", "3")

import desk  # noqa: E402
import hr  # noqa: E402
import mvp4  # noqa: E402
import show_row  # noqa: E402
from deploy import release  # noqa: E402
from deploy.config import ENGINE_ENV_ABSENT, T48  # noqa: E402
from test_answer1 import CHUNKS, chunk, engine as fact_engine  # noqa: E402
from test_chatwrite import site  # noqa: E402, F401 — fixture
from test_detail import Talk, engine, talk  # noqa: E402, F401 — fixtures

CN5 = chunk("dev-ss", "|7|CAN_L|")  # the first of the two connectors
ROW7, ROW8 = "|7|CAN_L|CANBUS L*|對應連接器: 選配|", "|8|CAN_H|CANBUS H*|對應連接器: 選配|"
REMARK = "*CN5 / CN6 / CN8 通訊連接器，RS485 和 CANBUS 只能擇一使用。"
SHOWN7 = "Pin：7｜功能：CAN_L｜說明：CANBUS L*｜對應連接器: 選配"
SHOWN8 = SHOWN7.replace("7", "8").replace("L｜", "H｜").replace("L*", "H*")
Q, ADDED = "DEV 的 CN5 哪一腳是 CAN_L？", "模型自己加上的話 987 公尺"


def said(*quotes, text=ADDED, passage=1):
    return json.dumps({"status": "answer", "answer_type": "concise", "claims": [{"text": text, "passage": passage, "quote": q} for q in quotes]}, ensure_ascii=False)


def ask(*quotes, passages=(CN5,), question=Q, calls=None, raw=None, **kw):
    e = fact_engine(list(passages), None)
    e.titles = mvp4.titles()

    def call_llm(q, messages, **more):
        (calls if calls is not None else []).append((messages, more))
        return raw or said(*quotes)
    e.call_llm = call_llm
    return e._ask_fact(question, **kw)


def bare(r):
    return {k: v for k, v in r.items() if k != "timings"}


@pytest.fixture(autouse=True)
def on(monkeypatch):
    monkeypatch.setenv("DEXRAG_SHOWROW", "1")


@pytest.fixture
def before(monkeypatch):
    """The same request without the switch."""
    def run(*quotes, **kw):
        with monkeypatch.context() as m:
            m.delenv("DEXRAG_SHOWROW")
            return ask(*quotes, **kw)
    return run


def stays(before, *quotes, **kw):
    return bare(ask(*quotes, **kw)) == bare(before(*quotes, **kw))


# --- the switch -----------------------------------------------------------------------------------------------------------------------
def test_the_switch_is_registered_off_and_in_the_release():
    assert "DEXRAG_SHOWROW" in ENGINE_ENV_ABSENT and T48["env"]["DEXRAG_SHOWROW"] is None and "show_row.py" in release.T48_CODE


def test_off_is_not_found_and_on_asks_the_model_no_more(before):
    one, two = [], []
    off, r = before(ROW7, calls=one), ask(ROW7, calls=two)
    assert off["status"] == "abstain" and off["reply"].startswith(mvp4.ABSTAIN["zh"]) and "showrow" not in off["trace"]
    assert one == two and len(two) == 1 and r["status"] == r["trace"]["status"] == "answer"
    assert r["trace"]["dropped"] == off["trace"]["dropped"] and r["trace"]["llm_raw"] == off["trace"]["llm_raw"]


# --- where the quote stands -------------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("quote", [ROW7, "CAN_L|7|CANBUS L*", "Pin=7；功能=CAN_L；說明=CANBUS L*", "| CANBUS L* | CAN_L |"], ids=["as printed", "other order", "name=value", "two cells"])
def test_a_row_stands_whole_under_its_column_names(quote):
    r = ask(quote)
    assert r["reply"] == "\n".join([show_row.LINE["zh"], "介面 > CN5 / CN6 通訊連接器", SHOWN7, REMARK + f"（{mvp4.titles()['dev-ss']}，第 3 頁）"])
    assert ADDED not in r["reply"] and "987" not in r["reply"] and ADDED not in json.dumps(r["claims"], ensure_ascii=False)
    c, = r["claims"]
    assert (c["doc_id"], c["pages"]) == ("dev-ss", [3, 3]) and c["quote"] == ROW7


@pytest.mark.parametrize("quote", ["|7|CAN_H|CANBUS H*|", "|7|CAN_L|CANBUS X*|", "第 7 腳是 CAN_L", "|9|CAN_L|CANBUS L*|", "CANBU", "對應連接器: 選配", ""],
                         ids=["cells of two rows", "a cell not printed", "words of its own", "another pin", "a piece of a word", "in every row", "none"])
def test_a_quote_that_cannot_be_placed_stays_not_found(before, quote):
    assert stays(before, quote)


def test_a_sentence_that_points_past_the_passages_stays_not_found(before):
    assert stays(before, raw=said(ROW7, passage=7))


def test_a_word_that_two_rows_print_shows_both():
    assert ask("GND")["reply"].count("Pin：") == 2


def test_a_title_stands_for_the_table_under_it():
    r = ask("## CN5 / CN6 通訊連接器")
    assert SHOWN7 + "\n" + SHOWN8 in r["reply"] and r["reply"].count("Pin：") == 8 and r["reply"].count(REMARK) == 1 and len(r["claims"]) == 1


def test_of_a_long_table_the_column_names_stand_and_the_page():
    c, ask_for = next(c for c in CHUNKS.values() if c["doc_id"] == "bvp-com-zh" and "I/O 參數" in c["text"].split("\n")[0]), "BVP 有哪些 I/O 參數？"
    r = ask(c["text"].split("\n")[0], passages=[c], question=ask_for)
    assert r["trace"]["showrow"] == hr.PRINTED["zh"][1] and "ID 號｜名稱" in r["reply"] and len(r["claims"]) == 1
    row = next(x for x in c["text"].split("\n") if x.startswith("| 0"))
    number, name = [x.strip() for x in row.split("|")[1:3]]
    assert number not in r["reply"]
    r = ask(row, passages=[c], question=ask_for)
    assert r["trace"]["showrow"] == show_row.LINE["zh"] and f"ID 號：{number}" in r["reply"] and f"名稱：{name}" in r["reply"]


def test_a_part_of_a_table_is_not_shown_as_the_table(before):
    c = chunk("dev-com-zh", "| 05-03 |")
    assert c["text"].startswith("#") and stays(before, c["text"].split("\n")[0], passages=[c], question="DEV 有哪些保護參數？")


def test_a_line_of_text_keeps_the_lines_it_hangs_on():
    c = chunk("ev-um", "位置指令資料設定例 (08-15 設為 1 時)")
    line = next(x for x in c["text"].split("\n") if x.startswith("Example1:") and "57E4h" in x)
    r = ask(line, passages=[c], question="EV 位置指令資料的例子？")
    assert r["reply"].index("位置指令資料設定例 (08-15 設為 1 時)\n" + line) > 0 and "7.5.1" in r["reply"] and "08-15 設為 0" not in r["reply"]


# --- several sentences --------------------------------------------------------------------------------------------------------------------
def test_sentences_on_one_row_show_it_once_and_rows_of_one_table_share_its_title():
    r = ask(ROW7, "| CANBUS L* | CAN_L |", ROW8)
    assert len(r["claims"]) == 2 and r["reply"].count("Pin：") == 2 and r["reply"].count("介面 > ") == 1 and r["reply"].count(REMARK) == 1
    assert mvp4.LEFT_OUT["zh"] not in r["reply"]


def test_no_more_than_three_and_the_reply_says_so():
    rows = [x for x in CN5["text"].split("\n") if x.startswith("|") and x[1].isdigit()][:5]
    r = ask(*rows)
    assert len(r["claims"]) == 3 and r["reply"].count("Pin：") == 3 and mvp4.LEFT_OUT["zh"] in r["reply"]


def test_one_sentence_that_passes_is_the_reply_as_before(before):
    raw = json.loads(said(ROW7, ROW8))
    raw["claims"][0]["text"] = "Pin 7 是 CAN_L。"
    raw = json.dumps(raw, ensure_ascii=False)
    assert before(raw=raw)["status"] == "answer" and stays(before, raw=raw)


def test_a_sentence_taken_out_for_where_its_quote_stands_shows_nothing(before):
    dropped = [{"passage": 1, "quote": ROW7, "text": "", "reason": why} for why in ("strict: another connector", "superseded by a newer revision", "row tag missing")]
    for d in dropped:
        assert show_row.reply(Q, said(ROW7), {"status": "abstain", "dropped": [d]}, [CN5]) is None


# --- what stays as it was -----------------------------------------------------------------------------------------------------------------
def test_a_reply_without_an_answer_and_one_that_cannot_be_read_stay(before):
    for raw in (json.dumps({"status": "insufficient", "claims": [], "answer_type": "concise"}), "not json"):
        assert stays(before, raw=raw)


@pytest.mark.parametrize("more", ["", "1"])
def test_a_hand_over_table_goes_its_own_way(talk, engine, monkeypatch, more):  # noqa: F811
    from test_hranswer import ZH, fact, serve
    monkeypatch.setenv("DEXRAG_HRANSWER", more)
    serve(engine, fact(ZH, "abstain"))
    c = next(c for c in hr.load()["chunks"].values() if c["doc_id"] == "canopen-zh" and ZH[2] in c["text"])
    d = {"status": "abstain", "dropped": [{"passage": 1, "quote": ZH[2], "text": "", "reason": "numbers not in quote: ['1']"}]}
    assert show_row.reply(ZH[0], said(ZH[2]), d, [c]) is None
    assert talk().say(ZH[0])["route"] == "hr_handoff"


def test_without_a_model_the_reply_is_the_question_which_model(before):
    kw = {"question": "哪一腳是 CAN_L？"}
    assert before(ROW7, **kw)["status"] in ("clarify", "abstain") and stays(before, ROW7, **kw)


def test_the_family_that_was_only_guessed_is_the_question_which_model(before):
    from test_oneseries import DEV, ROW, Q as KEY  # the key stands in one family's manuals only
    kw = {"passages": [DEV], "question": KEY}
    assert before(ROW, **kw)["trace"]["gate"] == "one_series" and stays(before, ROW, **kw)
    assert ask(ROW, passages=[DEV], question="DEV 第二軸的" + KEY)["trace"]["showrow"] == show_row.LINE["zh"]


# --- notices, marks and languages -----------------------------------------------------------------------------------------------------------
def test_a_corrected_cell_has_the_notice_any_answer_has():
    c = chunk("bvp-com-zh", "4601h[原印 4061h")
    row = next(x for x in c["text"].split("\n") if "4601h[原印" in x)
    r = ask(row, passages=[c], question="BVP 的 4601h 是什麼？")
    assert "4601h" in r["reply"] and "[原印" not in r["reply"]
    answer = mvp4.Notices("zh")
    claim, = show_row.places({"passage": 1, "quote": row}, [c], "zh")
    want = [n for _, n in answer.of(claim)] + answer.last()
    assert want and all(n in r["reply"] for n in want)


def test_a_name_read_from_the_drawing_says_so():
    c = chunk("oms1-ss", "[判讀] plate thickness")
    row = next(x for x in c["text"].split("\n") if "[判讀] plate thickness" in x)
    r = ask(row, passages=[c], question="OMS1 的板厚？")
    assert r["status"] == "answer" and "[判讀]" not in r["reply"] and "plate thickness（依圖判讀，手冊未印名稱）" in r["reply"]


def test_two_tables_that_only_a_line_below_tells_apart_are_not_shown(before):
    c = chunk("afs-ss-en", "4.20mm pitch")
    row = next(x for x in c["text"].split("\n") if x.replace(" ", "").startswith("|3|U|"))
    assert stays(before, row, passages=[c], question="AFS 的 CN3 第 3 腳？")


def test_an_english_customer_reads_english_around_the_manuals_words():
    r = ask(ROW7, question="Which pin of CN5 on the DEV is CAN_L?")
    assert r["reply"].startswith(show_row.LINE["en"] + " " + show_row.IN_CHINESE + "\n") and "Pin: 7｜功能: CAN_L" in r["reply"]
    out = desk.layout(r, "Which pin of CN5 on the DEV is CAN_L?")
    assert out["lang"] == "en" and desk.TICKET["en"] in out["text"]


# --- the place a row stands in ----------------------------------------------------------------------------------------------------------------
CN4_ROW, CN5_ROW = "|3|RS232_RXD|驅動器 RS232 RXD|", "|3|X3|數位輸入信號 *|FREE|"


@pytest.mark.parametrize("pin,title,other", [(CN4_ROW, "- 通訊信號連接 CN4", "CN5"), (CN5_ROW, "- IO 連接 CN5", "CN4")])
def test_a_pin_stands_under_its_connector_however_far_above_the_table_it_is_printed(before, pin, title, other):
    kw = {"passages": [chunk("ev-um", "- IO 連接 CN5\n")], "question": "EV 第 3 腳的名稱？"}
    r = ask(pin, **kw)
    assert r["status"] == "answer" and r["reply"].count(title + "\n") == 1 and r["reply"].index(title) < r["reply"].index("Pin No.：3")
    # and is no answer about another one, whether the question names it or the sentence does; the number check speaks first there
    raw = said(pin, text=f"{other} 第 3 腳，{ADDED}")
    assert before(raw=raw, **kw)["trace"]["dropped"][0]["reason"].startswith("numbers ")
    assert stays(before, raw=raw, **kw) and stays(before, pin, **kw | {"question": f"EV {other} 第 3 腳的名稱？"})


def test_a_table_under_the_names_of_several_connectors_is_not_shown(before):
    row = "| DC+ | Control power input (optional) |"  # CN1, CN2, CN 3 and CN 4 are named one after the other over it
    assert stays(before, row, passages=[chunk("m1-um-en", row)], question="M1 的 DC+ 腳位？")


@pytest.mark.parametrize("doc,row,question", [
    ("bvp-com-zh", "| 9 | SLIGHT", "BVP 的馬達狀態 9？"), ("bvp-com-en", "| 9 | STO", "What is motor state 9 of the BVP?"),
    ("dev-com-zh", "| 8 | SLIGHT", "DEV 的馬達狀態 8？"), ("ev-com-en", "| 9 [手冊疑似錯誤", "EV 的馬達狀態 9？"), ("ev-ss-zh", "| DC BUS 低電壓下限", "EV 的 DC BUS 低電壓下限？")])
def test_a_listed_conflict_is_said_of_a_row_that_runs_over_several_lines(doc, row, question):
    c = next(c for c in CHUNKS.values() if c["doc_id"] == doc and any(row in x for x in c["text"].split("\n")))
    line = next(x for x in c["text"].split("\n") if row in x)
    r = ask(line, passages=[c], question=question)
    claim, = r["claims"]
    want = mvp4.conflict_notes(mvp4.lang(question), {"text": " ".join(claim["text"].split()), "quote": line, "cite": [doc, *claim["pages"]]})
    assert want and all(n in r["reply"] for n in want)


@pytest.mark.parametrize("doc,section,line,question", [
    ("ev-um", "5.4.1.", "參數 08-01「控制模式」設為 0", "EV 用內部 VR 調速的參數？"), ("ev-um", "5.4.1.", "參數 02-10「轉速調整方法」設為 0", "EV 用內部 VR 調速的參數？"),
    ("ev-um", "5.4.2.", "參數 02-10「轉速調整方法」設為 0", "EV 用外部類比調速的參數？"),
    ("lc1-com", "2.3.2", "| 數位轉速 No.0 (上位) |", "LC1 寫入寄存器的例子？"), ("lc1-com", "2.3.3", "| 數位轉速 No.0 (上位) |", "LC1 寫入數個寄存器的例子？")])
def test_words_that_two_sections_print_stand_under_the_heading_of_the_passage(doc, section, line, question):
    c = next(c for c in CHUNKS.values() if c["doc_id"] == doc and (c["section_title"] or "").startswith(section) and line in c["text"])
    title = ask(next(x for x in c["text"].split("\n") if line in x), passages=[c], question=question)["reply"].split("\n")[1]
    assert title.split(" > ")[-1].startswith(section)


def test_a_table_drawn_again_under_the_next_heading_stays_under_its_own():
    c = next(c for c in CHUNKS.values() if c["doc_id"] == "omj1e-ss" and c["section_title"] == "UART" and "Y0 (DOUT)" in c["text"])
    r = ask("| 1 | Y0 (DOUT) |", passages=[c], question="OMJ1E 的 Y0 在哪一腳？")
    assert "Interface > IO\n" in r["reply"] and "Y0 (DOUT)" in r["reply"]


# --- the two motors of the DEV ----------------------------------------------------------------------------------------------------------------
CN7 = chunk("dev-ss", "|M1 SPD-OUT|")
PIN1, PIN2, PIN0 = "|12|YH1|高速數位出 YH1|M1 SPD-OUT|", "|16|YH3|高速數位出 YH3|M2 SPD-OUT|", "|5|GND|信號地 GND|-|"
FEEDS = chunk("dev-com-zh", "| 01-06<br>01-22 |")  # a line for each motor in the cells of one row
OUTPUT = next(c for c in CHUNKS.values() if c["doc_id"] == "dev-com-zh" and "| 06-20 |" in c["text"])
LINE_PAIR, LINE_BOTH = (next(x for x in c["text"].split("\n") if k in x) for c, k in ((FEEDS, "| 01-06<br>01-22 |"), (OUTPUT, "| 06-20 |")))


def pins(r):
    return [n for n in ("12", "16") if f"Pin：{n}｜" in r["reply"] or f"Pin: {n}｜" in r["reply"]]


@pytest.mark.parametrize("question,shown", [
    ("DEV 第二軸的轉速輸出？", ["16"]), ("DEV 第 1 顆馬達的轉速輸出？", ["12"]), ("DEV 馬達2 的轉速輸出？", ["16"]), ("DEV 軸 1 的轉速輸出？", ["12"]), ("DEV 的 M2 轉速輸出？", ["16"]),
    ("DEV M1 的轉速輸出？", ["12"]), ("Speed output of the second motor of the DEV?", ["16"]), ("Speed output of the DEV, axis 1?", ["12"]), ("DEV 是不是第二軸才有轉速輸出？", ["16"]),
    # none is named
    ("DEV 的轉速輸出？", []), ("DEV 的馬達一直沒有轉速輸出？", []), ("DEV 馬達 2 極的轉速輸出？", []), ("DEV 第一個轉速輸出？", []),
    # both are
    ("DEV M1 跟 M2 的轉速輸出？", []), ("DEV M1/M2 的轉速輸出？", []), ("DEV 第一、第二軸的轉速輸出？", []), ("DEV 軸 1 和 2 的轉速輸出？", []), ("DEV 第一軸有轉速輸出，第二個沒有？", []),
    ("Speed output of the first and second motor of the DEV?", []), ("DEV: axis 1 has a speed output, the second one has none?", []),
    # the other one
    ("DEV 第一軸有轉速輸出，另一軸沒有？", []), ("DEV 另一顆馬達的轉速輸出？", []), ("DEV 第一軸有轉速輸出，剩下那顆呢？", []), ("DEV 除了第一軸，轉速輸出？", []), ("DEV 不是 M1 的轉速輸出？", []),
    ("DEV: axis 1 has a speed output, the other one has none?", []),
    # the product M1, or the input beside M0
    ("DEV 的 M0、M1 轉速輸出？", []), ("DEV 跟 M1 的轉速輸出？", []), ("M1 的轉速輸出？", []), ("DEV 跟 M1 驅動器的轉速輸出？", [])])
def test_a_row_printed_for_one_motor_is_shown_to_the_question_that_names_that_one(question, shown):
    r = ask(PIN1, PIN2, passages=[CN7], question=question)
    assert pins(r) == shown and (r["status"] == "answer") == bool(shown)


@pytest.mark.parametrize("question", ["DEV 的轉速輸出？", "DEV 第一軸的轉速輸出？"])
def test_the_question_as_understood_says_the_motor_and_the_chat_does_not(question):
    import turn
    chat = turn.Talk({"before": [["DEV 第二顆馬達的端子？", "答"]], "latest": "第二軸的轉速輸出"}, {}, question)
    assert pins(ask(PIN1, PIN2, passages=[CN7], question=question, chat=chat)) == (["12"] if "第一軸" in question else [])


@pytest.mark.parametrize("question", ["DEV 第二軸的轉速輸出？", "DEV 的轉速輸出？", "DEV 另一軸的轉速輸出？"])
def test_a_row_that_names_no_motor_is_as_before(before, question):
    kw = {"passages": [CN7], "question": question}
    assert stays(before, PIN1, **kw)
    assert "GND" in ask(next(x for x in CN7["text"].split("\n") if "|GND|" in x), **kw)["reply"]
    c = chunk("dev-com-zh", "| 2 | RUN | 速度或 Duty")  # M1/M2: each alike
    assert ask(next(x for x in c["text"].split("\n") if "| 2 | RUN | 速度或 Duty" in x), passages=[c], question=question)["trace"].get("showrow")


@pytest.mark.parametrize("motor", ["第一軸", "第二軸", "", "第一軸和第二軸", "另一軸"])
def test_a_row_for_both_is_shown_where_it_says_which_is_whose(before, motor):
    kw = {"passages": [FEEDS], "question": f"DEV {motor}的編碼器解析度？"}
    if motor in ("第一軸", "第二軸"):
        r = ask(LINE_PAIR, **kw)
        assert "01-06\n　01-22" in r["reply"] and "M2 編碼器解析度" in r["reply"]
    else:
        assert stays(before, LINE_PAIR, **kw)
    assert stays(before, LINE_BOTH, passages=[OUTPUT], question=f"DEV {motor}的輸出 Y3 功能？")


def test_a_row_with_one_address_for_two_motors_does_not_say_whose_it_is(before):
    c = chunk("dev-um-en", "| 07-02<br>07-18 |")
    row = next(x for x in c["text"].split("\n") if "| 07-02<br>07-18 |" in x)
    assert stays(before, row, passages=[c], question="DEV 第二軸的 Kp 參數？")


def test_terminals_beside_each_other_say_whose_they_are():
    c = chunk("dev-um-en", "| U1 | Motor 1 Output U")
    assert ask(next(x for x in c["text"].split("\n") if "| U1 | Motor 1 Output U" in x), passages=[c], question="DEV 第二軸的 U 相端子？")["trace"].get("showrow")


def test_the_heading_says_whose_a_row_is_that_names_no_motor(before):
    c = next(c for c in CHUNKS.values() if c["doc_id"] == "canopen-zh" and "馬達 1 速度控制" in (c["section_title"] or "") and "201h (200h+ID)" in c["text"])
    row = next(x for x in c["text"].split("\n") if "201h (200h+ID)" in x)
    assert "10.3" in ask(row, passages=[c], question="DEV 第一顆馬達用 PDO 控制速度？")["reply"]
    assert all(stays(before, row, passages=[c], question=q) for q in ("DEV 第二顆馬達用 PDO 控制速度？", "DEV 用 PDO 控制速度？", "用 PDO 控制速度？"))


def test_the_other_products_have_one_motor_and_the_m1_is_one_of_them(before):
    c = chunk("m1-um-zh", "| 01-03 | M1 馬達極數")
    assert "01-03" in ask(next(x for x in c["text"].split("\n") if "| 01-03 |" in x), passages=[c], question="M1 的馬達極數？")["reply"]
    c = next(c for c in CHUNKS.values() if c["doc_id"] == "canopen-zh" and (c["section_title"] or "").startswith("13.2.2.1") and "M1: Shunt I" in c["text"])
    row = next(x for x in c["text"].split("\n") if "M1: Shunt I" in x)  # the part of the BVP
    assert ask(row, passages=[c], question="BVP 的 TPDO 電流？")["trace"].get("showrow")
    c = next(c for c in CHUNKS.values() if c["doc_id"] == "canopen-zh" and (c["section_title"] or "").startswith("16.1") and "M1: Shunt I" in c["text"])
    row = next(x for x in c["text"].split("\n") if "M1: Shunt I" in x)  # for every product
    assert [bool(ask(row, passages=[c], question=q)["trace"].get("showrow")) for q in ("BVP 的 TPDO 電流？", "BVP 另外的 TPDO 電流？", "M1 的 TPDO 電流？", "DEV 第一軸的 TPDO 電流？", "DEV 的 TPDO 電流？", "第二軸的 TPDO 電流？")] \
        == [True, True, True, True, False, False]


def test_the_notes_of_the_next_connector_are_not_printed_under_this_one():
    c = chunk("ev-um", "- IO 連接 CN5\n")
    cn4, = show_row.places({"passage": 1, "quote": CN4_ROW}, [c], "zh")
    cn5, = show_row.places({"passage": 1, "quote": CN5_ROW}, [c], "zh")
    assert not any("15 Pin" in x for x in cn4["row"]["table_notes"]) and "15 Pin" not in ask(CN4_ROW, passages=[c], question="EV CN4 第 3 腳的名稱？")["reply"]
    assert "* 功能可使用參數設定。" in cn5["under"]


# --- what the customer sees ---------------------------------------------------------------------------------------------------------------
def test_it_is_an_answer_with_its_page_and_the_way_to_a_person():
    r = ask(ROW7, ROW8)
    out = desk.layout(r, Q)
    first, second = out["sections"]["answer"]
    assert out["desk"] == "answer" and first["text"].startswith(show_row.LINE["zh"] + "\n") and first["refs"] == second["refs"] == [1]
    assert second["text"] == SHOWN8 and out["text"].count(show_row.LINE["zh"]) == 1
    assert out["sections"]["sources"][0]["title"] == mvp4.titles()["dev-ss"] and desk.TICKET["zh"] in out["text"]


def test_in_a_chat_it_is_the_same_and_a_ticket_is_offered(site):  # noqa: F811
    from test_chatwrite import LINE, note, writes
    svc = site(DEXRAG_SHOWROW="1", DEXRAG_COMPLETE="1")
    t = Talk(svc)
    svc.engine.written = writes(ADDED)
    out = t.say("DEV 的說明？")
    assert (out["status"], out["desk"], out["ticket_offer"]) == ("answer", "answer", "engineering")
    assert show_row.LINE["zh"] in out["text"] and LINE[:20] in out["text"] and "987" not in out["text"]
    out = t.say("DEV 還有嗎？")
    assert out["status"] == "answer" and "987" not in out["text"] and note(svc) is not None
