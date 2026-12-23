"""Fix 3 of docs/briefs/2026-12-22/13-four-fixes.md, CPU, no model: a claim whose quote joins several rows of one table is
checked row by row; when every row is printed and the sentence's numbers are theirs, the program prints those rows and
never the model's sentence, under the heading of their connector. A table the manual does not name a connector for, or names one for
twice, stays dropped, as anything else. The rows here do not follow each other in the table: a quote of
adjacent rows is one piece of the passage and passes check() as it always did."""
from __future__ import annotations

import json
import os
from types import SimpleNamespace

import pytest

os.environ.setdefault("DEXRAG_MVP", "3")

import flow
import hr
import mvp4
from pathlib import Path

CHUNKS = [json.loads(x) for x in (Path(__file__).resolve().parent / "index_mvp3" / "chunks.jsonl").read_text("utf-8").splitlines()]


def passage(doc, text):
    return next(dict(c) for c in CHUNKS if c["doc_id"] == doc and text in c["text"])


EV = passage("ev-ss-zh", "| 3 | OUT1+ | 電磁剎車接點+ |")
DEV = passage("dev-ss", "|U1|馬達 1 輸出 U (TB2)|")
LC1 = passage("lc1-ss", "| 2 | TXD |")
CN4 = passage("bvp-ss-zh", "| 18 | PO-PWR |")
BVP = passage("bvp-ss-zh", "| 3 | STO2 | STO 輸入 2*1 |")  # CN2, CN3 and CN4 in one passage
HALL, ENCODER = passage("afs-ss-en", "(Hall model)"), passage("afs-ss-en", "(Encoder model)")
CN5, CN8 = passage("dev-ss", "|4|RS485_A"), passage("dev-ss", "|4|VCC_5V")
BITS = passage("bvp-com-en", "| 1400h | Lower | NET-X7")
FEEDBACK = passage("ev-ss-en", "## CN6 Feedback Connector")


def row(c, start):
    return next(x for x in c["text"].split("\n") if x.startswith(start))


def two(c, a, b):
    return row(c, a) + "\n" + row(c, b)


def asks(question, passages, *claims):
    out = {"status": "answer", "answer_type": "concise", "claims": [{"text": t, "passage": n, "quote": q} for t, n, q in claims]}
    return mvp4.answer({"id": "x", "question": question}, {"text": json.dumps(out)}, passages)


def ask(question, c, *claims, route="fact"):
    out = {"status": "answer", "answer_type": "concise", "claims": [{"text": t, "passage": 1, "quote": q} for t, q in claims]}
    return mvp4.answer({"id": "x", "question": question}, {"text": json.dumps(out)}, [c], route=route)


BRAKE = ("EV 的電磁剎車要接 CN2 的哪兩個端子？", EV)  # ds2-020
BRAKE_ROWS = "| 1 | OUT1- | 電磁剎車接點- |\n| 3 | OUT1+ | 電磁剎車接點+ |"
PINS = ("LC1 CN3接角", LC1)
TWO = row(LC1, "| 2 |") + "\n" + row(LC1, "| 6 |")  # TXD, GND


def test_the_two_brake_terminals_are_printed_as_rows():
    said = "電磁剎車應連接至 CN2 的端子 1 (OUT1- / MB-) 和端子 3 (OUT1+ / MB+)。"
    got = ask(*BRAKE, (said, BRAKE_ROWS))
    assert [c["text"] for c in got["claims"]] == ["CN2 電磁剎車連接器：端子: 1; 名稱: OUT1-; 說明: 電磁剎車接點-",
                                                  "CN2 電磁剎車連接器：端子: 3; 名稱: OUT1+; 說明: 電磁剎車接點+"]
    assert [c["quote"] for c in got["claims"]] == BRAKE_ROWS.split("\n") and all(c["cite"] == ["ev-ss-zh", 5, 5] for c in got["claims"])
    assert said not in json.dumps(got, ensure_ascii=False) and "MB-" not in got["reply"]


def test_a_reply_that_lost_a_sentence_says_so_once_and_as_a_note():
    kept, lost = ("CN3 的第 1 腳位定義為 RXD。", row(LC1, "| 1 |")), ("第 5 與第 6 腳位為 GND。", row(LC1, "| 6 |"))
    whole, part = ask(*PINS, kept), ask(*PINS, kept, lost, lost)
    assert len(part["claims"]) == 1 and len(part["dropped"]) == 2
    assert part["reply"] == whole["reply"] + "\n" + mvp4.LEFT_OUT["zh"] and mvp4.LEFT_OUT["zh"] not in whole["reply"]
    reply = {"status": "answer", "reply": part["reply"], "flow": {"next": "finish"},
             "claims": [{"text": c["text"], "doc_id": c["cite"][0], "title": mvp4.titles().get(c["cite"][0], c["cite"][0]), "pages": c["cite"][1:]}
                        for c in part["claims"]]}
    import desk
    out = desk.layout(reply, PINS[0])
    assert [a["text"] for a in out["sections"]["answer"]] == [kept[0]]
    assert {"text": mvp4.LEFT_OUT["zh"], "item": None} in out["sections"]["notes"] and out["sections"]["sources"]
    en = ask("What is pin 1 of LC1 CN3?", LC1, ("Pin 1 of CN3 is RXD.", kept[1]), ("Pins 5 and 6 are GND.", lost[1]))
    assert en["reply"].endswith("\n" + mvp4.LEFT_OUT["en"])
    none = ask(*PINS, lost)
    assert none["reply"] == mvp4.ABSTAIN["zh"]
    split = ask(*BRAKE, ("電磁剎車應連接至 CN2 的端子 1 (OUT1- / MB-) 和端子 3 (OUT1+ / MB+)。", BRAKE_ROWS))
    assert len(split["claims"]) == 2 and mvp4.LEFT_OUT["zh"] not in split["reply"]  # printed as rows: nothing is missing


def test_one_controlword_bit_per_sentence_gives_every_bit():
    """dsc-010 in capitals, the host run of 2026-12-24: one sentence per bit, and the schema ended the list before bit 0."""
    question, quote = "WITH CIA 402, WHICH CONTROLWORD BITS DO I SET FOR THE SHUTDOWN COMMAND?", "| Shutdown | 0 | X | 1 | 1 | 0 | 2,6,8 |"
    said = [f"For the Shutdown command, Bit {bit} must be set to {value}." for bit, value in ((7, 0), (2, 1), (1, 1), (0, 0))]
    said.insert(1, "For the Shutdown command, Bit 3 (enable operation) is a don't care (X).")
    allowed = said[:mvp4.fact_schema()["properties"]["claims"]["maxItems"]]  # guided decoding closes the list there
    got = ask(question, passage("cia402", quote), *[(x, quote) for x in allowed])
    assert "Bit 0 must be set to 0" in got["reply"] and [c["text"] for c in got["claims"]] == said
    assert mvp4.CAPPED["en"] not in got["reply"]  # five: the model wrote past what it was asked for and ended the list itself


def test_the_prompts_ask_for_the_number_the_notice_goes_by():
    word = {4: "four", 8: "eight"}[mvp4.CLAIMS_ASKED]
    for name in ("claims_system", "claims_system_cases", "claims_system_rownum"):
        assert f"one to {word} claims" in (mvp4.PROMPTS / f"{name}.txt").read_text("utf-8"), name


def test_a_reply_with_as_many_sentences_as_the_model_may_write_says_there_may_be_more(monkeypatch):
    cap = mvp4.SCHEMA["properties"]["claims"]["maxItems"]
    pins, table = ("BVP CN4接角", CN4), CN4["text"].split("\n")
    at = table.index(row(CN4, "| 1 | X1 |"))
    lines = table[at:at + cap + 1]
    said = [(f"CN4 第 {x.split('|')[1].strip()} 腳是 {x.split('|')[2].strip()}。", x) for x in lines]
    full = "可能還有其他內容未列出；請看出處的手冊原頁。"
    # the prompt asks for one to four and the schema stops at eight: at either the model may have left something out
    assert [n for n in range(1, cap + 1) if full in ask(*pins, *said[:n])["reply"]] == [4, 8]
    at = ask(*pins, *said[:cap])
    assert len(at["claims"]) == cap == 8 and at["reply"].endswith("）\n" + full)
    assert at["reply"] == mvp4.render("zh", at["claims"]) + "\n" + full
    lost = ask(*pins, *said[:cap - 1], ("CN4 第 99 腳是 GND。", lines[-1]))  # counted as the model gave them
    assert lost["reply"].split("\n")[-2:] == [mvp4.LEFT_OUT["zh"], full] and len(lost["claims"]) == cap - 1
    import desk
    body = {"status": "answer", "reply": lost["reply"], "flow": {"next": "finish"},
            "claims": [{"text": c["text"], "doc_id": c["cite"][0], "title": mvp4.titles().get(c["cite"][0], c["cite"][0]), "pages": c["cite"][1:]}
                       for c in lost["claims"]]}
    out = desk.layout(body, pins[0])
    assert [x["text"] for x in out["sections"]["notes"]][-2:] == [mvp4.LEFT_OUT["zh"], full] and full in out["text"]
    # the controller reads the reply it read before
    assert full not in flow.messages(pins[0], body)[1]["content"] and mvp4.LEFT_OUT["zh"] in flow.messages(pins[0], body)[1]["content"]
    en = ask("BVP CN4 pins", CN4, *[(f"Pin {x.split('|')[1].strip()} of CN4 is {x.split('|')[2].strip()}.", x) for x in lines[:cap]])
    assert en["reply"].endswith("\nThere may be more than is listed here. Please see the cited manual pages.")
    assert ask(*pins, *[("CN4 第 99 腳是 GND。", lines[0])] * cap)["reply"] == mvp4.ABSTAIN["zh"]  # no answer: no line
    assert full not in ask(*pins, *said[:cap], route="s1")["reply"]  # the groups have a list and a cap of their own
    whole = ask("BVP 的 CN4 有哪些腳位？", CN4, *said[:cap])  # the program prints the whole table
    assert len(whole["claims"]) > cap and full not in whole["reply"]
    listed = {"status": "cases", "claims": [], "answer_type": "concise",
              "cases": [{"condition": f"第 {x[2]} 腳", "text": t, "passage": 1, "quote": x} for t, x in said[:cap]]}
    got = mvp4.answer({"id": "x", "question": pins[0]}, {"text": json.dumps(listed)}, [CN4])
    assert got["cases"]["shown"] == cap and full not in got["reply"]


def test_rows_without_their_outer_bars_and_beside_a_sentence_that_passes():  # ls-023
    got = ask("DEV 驅動器的主電源與馬達輸出端子台，有哪些端子？", DEV, ("主電源輸入端子為 B+，位於 TB1。", "B+|主電源輸入 (TB1)"),
              ("馬達 1 輸出端子為 U1、V1，位於 TB2 端子台。", "U1|馬達 1 輸出 U (TB2)\nV1|馬達 1 輸出 V (TB2)"),
              ("馬達 1 輸出端子為 V1、W1，位於 TB2 端子台。", "V1|馬達 1 輸出 V (TB2)\\nW1|馬達 1 輸出 W (TB2)"))
    assert [c["text"] for c in got["claims"]] == ["主電源輸入端子為 B+，位於 TB1。"] + [
        f"電源連接端子 (TB1/TB2/TB3/TB4)：Pin: {x}1; 說明: 馬達 1 輸出 {x} (TB2)" for x in "UVW"]


def test_a_sentence_that_swaps_two_pins_is_never_shown():
    said = "CN3 第 2 腳是 GND，第 6 腳是 TXD。"
    got = ask(*PINS, (said, TWO))
    assert [c["quote"] for c in got["claims"]] == TWO.split("\n") and "第 2 腳是 GND" not in json.dumps(got, ensure_ascii=False)
    assert "2; " in got["claims"][0]["text"] and "TXD" in got["claims"][0]["text"] and "GND" in got["claims"][1]["text"]


@pytest.mark.parametrize("said,quote", [
    ("CN3 第 2 腳是 GND，第 6 腳是 TXD。", TWO.replace("TXD", "@").replace("GND", "TXD").replace("@", "GND")),  # cells swapped
    ("CN3 第 2 腳是 TXD，第 9 腳是 GND。", row(LC1, "| 2 |") + "\n| 9 | GND | UART | |"),  # a row made up
    ("CN3 第 2 腳是 TXD，第 5 腳是 GND。", TWO),  # a number of neither row
    ("CN3 第 2 腳是 TXD，第 6 腳是 GND，接 J7。", TWO),  # a connector of neither row
    ("CN3 有 TXD 與 GND 兩支腳。", TWO),  # no number
    ("CN3 第 2 腳是 TXD，第 6 腳是 GND。", row(LC1, "| 2 |") + "\n第 6 腳是 GND"),  # a line that is no row
    ("CN3 第 2 腳是 TXD。", row(LC1, "| 2 |") + "\n" + row(LC1, "| 2 |")),  # one row twice
    ("CN3 第 2 腳是 TXD，第 6 腳是 GND。", "| 2 | TXD |\n| 6 | GND |"),  # cells left out
])
def test_everything_else_stays_dropped(said, quote):
    got = ask(*PINS, (said, quote))
    assert (got["status"], got["claims"], got["dropped"][0]["reason"]) == ("abstain", [], "quote not in passage")


def test_rows_of_two_tables_stay_dropped():
    j7 = passage("lc1-ss", "J7 IO 連接器")
    both = LC1 | {"text": j7["text"] + "\n\n" + LC1["text"], "pages": [3, 3]} if j7["chunk_id"] != LC1["chunk_id"] else LC1
    quote = next(x for x in j7["text"].split("\n") if x.startswith("| 3 |")) + "\n" + row(LC1, "| 6 | GND")
    assert ask("LC1 J7 和 CN3 的腳位", both, ("第 3 腳與第 6 腳。", quote))["status"] == "abstain"


def test_a_number_from_a_line_nearby_does_not_count():
    c = LC1 | {"text": LC1["text"] + "\n\nCN3 第 2 腳與第 6 腳的電壓為 77 V。"}
    assert ask("LC1 CN3接角", c, ("第 2 腳 TXD、第 6 腳 GND 為 77 V。", TWO))["status"] == "abstain"


def test_a_table_whose_first_row_was_read_as_its_header_stays_dropped_or_names_no_column():
    c = passage("bvp-ss-zh", "| ① | 產品別 |")
    got = ask("BVPC-F190CE 的電流", c, ("④ 是 190A，③ 是 12 ~ 70VDC。", row(c, "| ③ |") + "\n" + row(c, "| ④ |")))
    assert "①" not in got["reply"]


def test_only_the_fact_route():
    assert ask(*BRAKE, ("端子 1 和端子 3。", BRAKE_ROWS), route="s1")["status"] == "abstain"


def test_no_list_is_completed_from_it():
    lines = [x for x in LC1["text"].split("\n") if x.startswith("| ") and x[2].isdigit()][:6]
    lines.pop(4)
    got = ask("LC1 CN3 有哪些腳位", LC1, *[(f"第 {x[2]} 腳。", x) for x in lines[:3]], ("第 4 腳和第 6 腳。", "\n".join(lines[3:5])))
    assert [c["quote"] for c in got["claims"]] == lines


# --- whose rows they are (review 2026-12-22) ---
def test_two_connectors_are_told_apart():
    j7 = passage("lc1-ss", "J7 IO 連接器")
    lines = [x for x in j7["text"][j7["text"].index("J7 IO"):].split("\n") if x.startswith("| ") and x[2].isdigit()]
    got = asks("LC1 的 J7 和 CN3 第 1、6 腳各是什麼？", [j7, LC1], ("J7 第 1 腳和第 6 腳。", 1, lines[0] + "\n" + lines[5]),
               ("CN3 第 2 腳是 TXD，第 6 腳是 GND。", 2, TWO))
    assert [c["text"].split("：")[0] for c in got["claims"]] == ["J7 IO 連接器"] * 2 + ["CN3 UART"] * 2


HALL_SAID = ("Hall 機型的 CN4 第 3 腳是 NC（保留），第 9 腳是馬達霍爾 W（HW）。", 1, two(HALL, "| 3 |", "| 9 |"))
CN4_ASKED = "AFS 的 CN4 第 3 腳和第 9 腳是什麼訊號？"


@pytest.mark.parametrize("question,passages,claims", [
    (CN4_ASKED, [HALL, ENCODER], [HALL_SAID, ("Encoder 機型的 CN4 第 3 腳是 ENC Z+，第 9 腳是 ENC Z-。", 2, two(ENCODER, "| 3 |", "| 9 |"))]),
    (CN4_ASKED, [ENCODER], [("Encoder 機型的 CN4 第 3 腳是 ENC Z+，第 9 腳是 ENC Z-。", 1, two(ENCODER, "| 3 |", "| 9 |"))]),
    ("BVP 的 CN3 和 CN4 第 1、3 腳各是什麼？", [BVP], [("CN3 第 1 腳是 STO1，第 3 腳是 STO2。", 1, two(BVP, "| 1 | STO1", "| 3 | STO2")),
                                              ("CN4 第 1 腳是 X1，第 3 腳是 X2。", 1, two(BVP, "| 1 | X1", "| 3 | X2"))]),
    ("BVP 的 CN3 第 1、3 腳各是什麼？", [BVP], [("CN3 第 1 腳是 X1，第 3 腳是 X2。", 1, two(BVP, "| 1 | X1", "| 3 | X2"))]),
    ("DEV 的 CN5 和 CN8 第 4 腳和第 7 腳各是什麼？", [CN5, CN8], [
        ("DEV 的 CN5 第 4 腳是 RS485_A，第 7 腳是 CAN_L。", 1, two(CN5, "|4|", "|7|")), ("DEV 的 CN8 第 4 腳是 VCC_5V，第 7 腳是 CAN_L。", 2, two(CN8, "|4|", "|7|"))]),
    ("LC1 的 J7 第 2、6 腳各是什麼？", [LC1], [("第 2 腳是 TXD，第 6 腳是 GND。", 1, TWO)]),  # the rows of CN3
    ("LC1 的 J7 和 CN3 第 2、6 腳各是什麼？", [LC1], [("J7 第 2 腳是 TXD，第 6 腳是 GND。", 1, TWO)]),
])
def test_rows_whose_connector_or_model_is_unclear_stay_dropped(question, passages, claims):
    got = asks(question, passages, *claims)
    assert (got["status"], got["claims"], len(got["dropped"])) == ("abstain", [], len(claims))


@pytest.mark.parametrize("question", ["BVP 寄存器 1400h 的 Bit 0 和 Bit 15 各是什麼？", "What are Bit 0 and Bit 15 of register 1400h on the BVP?"])
def test_rows_under_a_second_header_row_stay_dropped(question):  # Lower: Bit 7 to Bit 0, not Bit 15 to Bit 8
    rows = [x for x in BITS["text"].split("\n") if x.startswith("| 1400h |") and "NET-X" in x]
    assert len(rows) == 2
    got = ask(question, BITS, ("1400h: Bit 0 = NET-X0, Bit 15 = NET-X15.", mvp4.retrieve.NOTE_RX.sub("", "\n".join(rows))))
    assert got["status"] == "abstain" and not any("NET-X7" in line for items in mvp4._lists(BITS["text"]) for line, *_ in items)


def test_a_high_risk_table_still_goes_to_a_person(monkeypatch):
    monkeypatch.setenv("DEXRAG_HR", "1")
    said, two_rows = "Pin 1 and pin 3 of CN6.", two(FEEDBACK, "| 1 |", "| 3 |")
    ans = ask("What are pins 1 and 3 of CN6 on the EV?", FEEDBACK, (said, two_rows))
    assert ans["status"] == "answer" and len(ans["claims"]) == 2
    raw = json.dumps({"status": "answer", "claims": [{"text": said, "passage": 1, "quote": two_rows}]})
    fact = dict(status="answer", reply=ans["reply"], timings={}, model="m", trace=dict(chunk_ids=[FEEDBACK["chunk_id"]], dropped=[], llm_raw=raw),
                claims=[dict(text=c["text"], quote=c["quote"], doc_id=c["cite"][0], pages=c["cite"][1:]) for c in ans["claims"]])
    got = flow.ask(SimpleNamespace(replay=True), "What are pins 1 and 3 of CN6 on the EV?", fact=fact)
    assert got["handoff"]["class"] == ["note"] and hr.apply(fact, "en") is not fact
