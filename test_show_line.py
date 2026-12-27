"""DEXRAG_SHOWLINE (show_line.py), CPU: a stand-in says what the model would; the fact route, the check and the desk are the real ones, the
places are the manuals' own."""
from __future__ import annotations

import json
import os

import pytest

os.environ.setdefault("DEXRAG_MVP", "3")

import desk  # noqa: E402
import mvp4  # noqa: E402
import show_line  # noqa: E402
from deploy import release  # noqa: E402
from deploy.config import ENGINE_ENV_ABSENT, T48  # noqa: E402
from test_answer1 import CHUNKS, chunk, engine as fact_engine  # noqa: E402
from test_show_row import bare  # noqa: E402

BRAKE = chunk("m1-um-zh", "| 06-29 ")
BRAKE_ROW = next(x for x in BRAKE["text"].split("\n") if x.startswith("| 06-29 "))
FREE = next(c for c in CHUNKS.values() if c["doc_id"] == "ev-um" and c["text"].startswith("## [5] FREE"))
DIVIDER = next(c for c in CHUNKS.values() if c["doc_id"] == "m1-um-zh" and "除數應至少為100" in c["text"])
FUNCTIONS = chunk("afs-ss-en", "| Output | 14 |")
STATES = next(c for c in CHUNKS.values() if c["doc_id"] == "bvp-com-zh" and "馬達狀態說明" in (c["section_title"] or "") and "| STOP |" in c["text"])
CLOSED = next(c for c in CHUNKS.values() if c["doc_id"] == "omx-mit" and "Byte[2] = p[7:0]" in c["text"])
NONE = '{"status": "insufficient", "claims": []}'


class Chat:
    """turn.Talk, as far as the fact route asks it."""
    latest, before, own = "那我這樣做了", [["前一句", "前一個回答"]], None

    def __init__(self, kind):
        self.note = {"message_is": kind}

    def lends(self, question):
        return question

    def put_in(self, make, limit, reading=True):
        return make(""), limit, None


def said(*claims):
    return json.dumps({"status": "answer", "answer_type": "concise", "claims": [{"text": t, "passage": 1, "quote": q} for t, q in claims]}, ensure_ascii=False)


def ask(question, c, raw, **kw):
    e = fact_engine([c], None)
    e.titles, e.call_llm = mvp4.titles(), lambda *_, **__: raw
    return e._ask_fact(question, **kw)


@pytest.fixture(autouse=True)
def on(monkeypatch):
    for k in ("DEXRAG_SHOWLINE", "DEXRAG_SHOWROW"):
        monkeypatch.setenv(k, "1")


@pytest.fixture
def off(monkeypatch):
    def run(*a, **kw):
        with monkeypatch.context() as m:
            m.delenv("DEXRAG_SHOWLINE")
            return ask(*a, **kw)
    return run


def test_the_switch_is_registered_off_and_in_the_release():
    assert "DEXRAG_SHOWLINE" in ENGINE_ENV_ABSENT and T48["env"]["DEXRAG_SHOWLINE"] is None and "show_line.py" in release.T48_CODE


# --- (a) what the quoted place prints and the reply leaves out ------------------------------------------------------------------------------
BRAKE_Q, BRAKE_SAID = "M1 的煞車電壓比例在哪個參數設定？", "M1 的煞車電壓比例由參數 06-29 設定。"


def test_a_warning_of_the_quoted_row_stands_below_the_answer_and_changes_none_of_it(off):
    a = BRAKE_Q, BRAKE, said((BRAKE_SAID, BRAKE_ROW))
    one, two = off(*a), ask(*a)
    line, = two["trace"].pop("showline")
    assert "06-29" in line and "請勿變更此設定" in line and line.endswith("頁）") and bare(one) == bare(two)
    out = desk.layout({**two, "trace": two["trace"] | {"showline": [line]}}, BRAKE_Q)
    before = desk.layout(one, BRAKE_Q)
    assert out["sections"]["answer"] == before["sections"]["answer"] and out["sections"]["notes"] == [{"text": line, "item": None}, *before["sections"]["notes"]]


def test_a_warning_the_reply_gives_is_not_repeated():
    r = ask(BRAKE_Q, BRAKE, said((BRAKE_SAID.rstrip("。") + "；除非您驗證了釋放電磁煞車的要求，否則請勿變更此設定。", BRAKE_ROW)))
    assert r["status"] == "answer" and "showline" not in r["trace"]


def test_two_sentences_on_one_row_show_its_warning_once():
    r = ask(BRAKE_Q, BRAKE, said((BRAKE_SAID, BRAKE_ROW), ("參數 06-29 是電磁煞車控制。", BRAKE_ROW)))
    assert len(r["claims"]) == 2 and len(r["trace"]["showline"]) == 1


@pytest.mark.parametrize("part,sentence,shown", [
    ("使用外部限流電阻時，可使用外部 5 至 60 VDC 100 mA", "最高可使用 60 VDC。", True),
    ("使用外部限流電阻時，可使用外部 5 至 60 VDC 100 mA", "使用外部限流電阻時最高 60 VDC、100 mA。", False),
    ("外部電源: 5～60VDC", "外部電源為 5 to 60 VDC。", False),
    ("延遲 1000 ms，最大 5 A", "延遲為 1000 ms，最大 5 A。", False),
    ("抱閘輸出 1A (主電源電壓 PWM)", "最大電流為 1A。", True),
    ("7: 僅在速度模式時有效", "設為 3 時有效。", False),
    ("Read Only", "這個值是 5。", False)], ids=["condition and rating", "both said", "other spelling", "same values", "bracket", "another option", "access"])
def test_a_line_counts_where_it_limits_what_is_said(part, sentence, shown):
    assert show_line._condition(part, sentence, sentence) is shown


@pytest.mark.parametrize("q,quoted,claim,rating", [
    ("DEV 的數位輸出外面接電最高可以幾伏？", "5 至 60 VDC 100 mA", "DEV 的數位輸出最高可使用 60 VDC。", "100 mA"),
    ("DEV 的數位輸出用內部電源是幾伏？", "帶內部 5VDC (25mA) 的電晶體輸出", "DEV 的數位輸出使用內部電源時為 5VDC。", "25mA")], ids=["the line listed", "the line beside it"])
def test_a_rating_the_manuals_print_differently_comes_with_its_notice(q, quoted, claim, rating):
    c = chunk("dev-um-zh", quoted)
    r = ask(q, c, said((claim, next(x for x in c["text"].split("\n") if quoted in x))))
    line, notice = r["trace"]["showline"]
    assert rating in line and notice.startswith("注意：DEV 的數位輸出電流") and "3 mA" in notice and notice not in r["reply"]
    assert [x["text"] for x in desk.layout(r, q)["sections"]["notes"]][:2] == [line, notice]


def test_a_line_for_another_variant_is_not_shown():
    assert show_line._variant("EVDR-K045CQ□ 24VDC 2A 以下", "EVDR-N045CQ 最大電流為 2A。") and not show_line._variant("24VDC 2A 以下", "EVDR-N045CQ 最大電流為 2A。")


# --- (b) a sentence taken out for a number ---------------------------------------------------------------------------------------------------
def test_the_place_of_a_sentence_taken_out_for_its_number_is_shown():
    q = "OMX MIT 回傳的位置在第幾個 byte？"
    high = next(x.strip() for x in CLOSED["text"].split("\n") if "p[15:8]" in x)
    low = next(x.strip() for x in CLOSED["text"].split("\n") if "Byte[2] = p[7:0]" in x)
    r = ask(q, CLOSED, said(("位置的高位元 p[15:8] 放在 Byte[1]。", high), ("位置的低 987 位元 p[7:0] 放在 Byte[2]。", low)))
    assert len(r["claims"]) == 1 and any("Byte[2] = p[7:0]" in x for x in r["trace"]["showline"]) and "987" not in "".join(r["trace"]["showline"])


def test_a_row_the_editors_corrected_is_not_called_the_manuals_own_words():
    c = chunk("dev-um-zh", "[原印 20~70VDC")
    row = next(x for x in c["text"].split("\n") if "[原印 20~70VDC" in x)
    dropped = [{"passage": 1, "quote": row, "text": "電源電壓為 24~70VDC，最大 987 V。", "reason": "numbers not in quote: ['987']"}]
    assert show_line.lines("DEV 的電源電壓？", {"reply": "", "claims": [], "dropped": dropped}, [mvp4.passage(c["chunk_id"], CHUNKS)]) == []


# --- (c) what the customer does to the machine ---------------------------------------------------------------------------------------------
@pytest.mark.parametrize("question,c,printed", [
    ("在 EV 上把 FREE 輸入設為 ON 會怎樣？", FREE, "馬達喪失所有保持力"),
    ("在 M1 上將 SPD-OUT 分頻器設定為 50 會怎樣？", DIVIDER, "除數應至少為100")], ids=["block", "remark of a long block"])
def test_an_action_gets_the_place_about_its_function(off, question, c, printed):
    a = question, c, NONE
    r = ask(*a, chat=Chat(desk.DOES))
    assert r["status"] == "answer" and printed in r["reply"] and r["trace"]["showrow"] and r["claims"]
    assert off(*a, chat=Chat(desk.DOES))["status"] == "abstain" and ask(*a, chat=Chat("asks"))["status"] == "abstain" and ask(*a)["status"] == "abstain"
    body = desk.layout({**r, "trace": r["trace"] | {"turn": {"message_is": desk.DOES}}}, question)
    assert body["sections"]["notes"][0]["text"] == desk.NOT_APPROVED["zh"]


@pytest.mark.parametrize("question,c", [
    ("在 EV 上把加速旋鈕轉到底會怎樣？", FREE), ("AFS 的電壓改成 14 V 會怎樣？", FUNCTIONS),
    ("BVP 停止時保持力設定為 0，車停在斜坡上會怎樣？", STATES)], ids=["another part", "a quantity", "the number of another thing: state 0, brake locked"])
def test_an_action_the_passage_does_not_name_stays_not_found(question, c):
    assert ask(question, c, NONE, chat=Chat(desk.DOES))["status"] == "abstain"
