"""DEXRAG_STRICT (strict_check.py), CPU, no model: a sentence that passes the check goes when the manual prints, around its quote, what
contradicts it; a sentence that agrees, or that has nothing to be compared with, stays. The rows are the manuals' own."""
from __future__ import annotations

import os

import pytest

os.environ.setdefault("DEXRAG_MVP", "3")

import mvp4  # noqa: E402
import strict_check  # noqa: E402
from deploy.config import ENGINE_ENV_ABSENT, T48  # noqa: E402
from deploy.release import T48_CODE  # noqa: E402
from test_again import ask, first, second  # noqa: E402
from test_answer1 import chunk  # noqa: E402


@pytest.fixture(autouse=True)
def on(monkeypatch):
    monkeypatch.setenv("DEXRAG_STRICT", "1")
    monkeypatch.setenv("DEXRAG_HR", "1")


def reason(doc, quote, text, question="", at=None):
    """Why the sentence goes, "" when it stays. Without the switch it always stays: the project's check passes it."""
    chunks, claim = [chunk(doc, at or quote)], {"text": text, "passage": 1, "quote": quote}
    assert not isinstance(before := mvp4.check(dict(claim), chunks, question, route="fact"), str), before
    after = mvp4.checked_twice(claim, chunks, question, route="fact")
    return after if isinstance(after, str) else ""


def test_the_switch_is_registered_off_and_in_the_release():
    assert "DEXRAG_STRICT" in ENGINE_ENV_ABSENT and T48["env"]["DEXRAG_STRICT"] is None and "strict_check.py" in T48_CODE


# --- the connector ---

RXD = "| 3 | RS232_RXD | 驅動器 RS232 RXD |"  # EV, CN4
WIRE = "CN{} 的第 3 腳是 RS232_RXD。"


def test_a_row_of_another_connector():
    assert "names ['CN5'], the quoted row stands under ['CN4']" in reason("ev-ss-zh", RXD, WIRE.format(5))
    assert reason("ev-ss-zh", RXD, WIRE.format(5), question="CN5 的第 3 腳是什麼？")  # the customer's own word does not move the row
    assert not reason("ev-ss-zh", RXD, WIRE.format(4))
    assert not reason("ev-ss-zh", RXD, "第 3 腳是 RS232_RXD。")  # no connector said
    assert not reason("ev-ss-zh", RXD, "要接 CN5 的 IO 時，通訊仍走 CN4 的第 3 腳 RS232_RXD。")  # both said


def test_a_heading_for_several_connectors_holds_for_each():
    a, can = "|4|RS485_A|RS485 A*|對應連接器: 選配|", "|7|CAN_L|CANBUS L*|對應連接器: 選配|"  # DEV, CN5 / CN6; the second row is printed under CN8 too
    assert not reason("dev-ss", a, "CN5 的第 4 腳是 RS485_A。") and not reason("dev-ss", a, "CN6 的第 4 腳是 RS485_A。")
    assert reason("dev-ss", a, "CN8 的第 4 腳是 RS485_A。") and not reason("dev-ss", can, "CN8 的第 7 腳是 CAN_L。")


def test_a_row_that_names_its_connector_itself():
    row = next(x for x in chunk("m1-ss", "1.4. 驅動器各部名稱與說明")["text"].splitlines() if x.startswith("|") and "CN3" in x)
    assert not reason("m1-ss", row, "CN3 是電磁剎車的連接器。")


def test_a_remark_over_a_table_is_no_title():
    titles = strict_check._titles("bvp-ss-zh", 4)  # the switches; over them "*1. 當 PWR-LED ... 應注意 CN3 訊號線是否接上"
    assert not any("CN3" in x for x in titles)
    assert strict_check._connectors_over("bvp-ss-zh", 8) == {"CN2"}  # a title line without heading marks


def test_the_same_row_under_the_other_connector_too(monkeypatch):
    chunks, claim = [chunk("ev-ss-zh", RXD)], {"text": WIRE.format(5), "passage": 1, "quote": RXD}
    rows, over = mvp4.table_rows("ev-ss-zh"), strict_check._connectors_over
    own = next(r for r in rows if r[4] == mvp4.mvp_index.ws(RXD))
    other = next(r for r in rows if over("ev-ss-zh", r[2]) == {"CN5"})
    monkeypatch.setattr(mvp4, "table_rows", lambda doc: [*rows, (*other[:4], own[4])])
    assert strict_check.why(claim, chunks, "") is None


# --- a number inside a symbol ---

NTC = "1 pt: MOTOR-OT (NTC: R25=10K, R25/100~=4000)"


@pytest.mark.parametrize("text, goes", [
    ("馬達過熱偵測用的 NTC 在 100 ℃ 時是 4000。", True), ("The NTC reads 4000 at 100 °C.", True),
    ("NTC 的規格是 R25=10K，R25/100~=4000。", False), ("NTC 的 R25/100 約為 4000。", False)])
def test_a_piece_of_a_symbol_is_no_temperature(text, goes):
    assert bool(reason("rms1-ss-en", NTC, text)) == goes


@pytest.mark.parametrize("n, printed, goes", [
    ("100", "R25/100", True), ("1", "SW2-1 | ON", True), ("24", "DC24", False), ("24", "DC+24V", False), ("10", "NTC10K", False), ("6", "Ø6", False),
    ("100", "R25/100 | 100", False), ("25", "0 ~ 25", False), ("7", "R25/100", False)])
def test_what_is_a_piece_of_a_symbol(n, printed, goes):
    assert strict_check._only_in_symbols(n, printed) == goes


# --- the values of one cell ---

OUT = "POUT1: 2A switch to GND (PWM supported)<br>POUT2: 3A switch to GND (PWM supported)"
SUPPLY = "| ② | Power Supply Voltage | K : 24VDC / 12VDC<br>N : 48VDC |"


@pytest.mark.parametrize("doc, quote, text, goes", [
    ("bvp-ss-en", OUT, "POUT1 可以開關 3 A。", True), ("bvp-ss-en", OUT, "POUT2 can switch 2 A to GND.", True),
    ("bvp-ss-en", OUT, "POUT2 可以開關 3 A。", False), ("bvp-ss-en", OUT, "POUT1 是 2 A，POUT2 是 3 A。", False),
    ("bvp-ss-en", OUT, "兩個大電流輸出分別是 2 A 和 3 A。", False), ("bvp-ss-en", OUT, "POUT1 是 2 A，另一個輸出是 3 A。", False),
    ("ev-ss-en", SUPPLY, "型號電壓碼 K 的機種要接 48 VDC。", True), ("ev-ss-en", SUPPLY, "The N version takes 24 VDC.", True),
    ("ev-ss-en", SUPPLY, "型號電壓碼 K 的機種接 24 VDC 或 12 VDC。", False), ("ev-ss-en", SUPPLY, "型號電壓碼 K 的機種可接 12 VDC。", False),
    ("oms1-ss", "2 pts: STO1、STO2 (5~30VDC)<br>1 pt: MOTOR-OT (NTC: R25=10K, R25/100~=4000)", "除了 2 pts 的 STO，另有 NTC 輸入（R25=10K）。", False)])
def test_the_value_of_another_label(doc, quote, text, goes):
    assert bool(reason(doc, quote, text)) == goes


# --- the reply ---

Q = "EV 的 CN5 第 3 腳是什麼？"


def test_only_the_sentence_goes_and_the_reply_says_so(monkeypatch):
    io, right = chunk("ev-ss-zh", RXD), (WIRE.format(4), RXD)
    got, _ = ask(first((WIRE.format(5), RXD), right), passages=(io,), question=Q)
    assert got["status"] == "answer" and [c["text"] for c in got["claims"]] == [right[0]] and mvp4.LEFT_OUT["zh"] in got["reply"]
    assert WIRE.format(5) not in got["reply"] and got["trace"]["dropped"][0]["reason"].startswith("strict: names")
    monkeypatch.delenv("DEXRAG_STRICT")
    off, _ = ask(first((WIRE.format(5), RXD), right), passages=(io,), question=Q)
    assert len(off["claims"]) == 2 and off["trace"]["dropped"] == []


def test_no_sentence_left_is_the_reply_of_a_question_not_found():
    io = chunk("ev-ss-zh", RXD)
    got, _ = ask(first((WIRE.format(5), RXD)), passages=(io,), question=Q)
    known, _ = ask(first((WIRE.format(5), "| 3 | 手冊沒有這一列 |")), passages=(io,), question=Q)
    assert got["status"] == known["status"] == "abstain" and got["reply"] == known["reply"] and got["claims"] == []


def test_a_sentence_written_again_is_compared_too(monkeypatch):
    monkeypatch.setenv("DEXRAG_AGAIN", "1")
    said, io = first(("第 3 腳和第 47 腳是通訊腳 RS232_RXD。", RXD)), chunk("ev-ss-zh", RXD)
    got, calls = ask(said, second((1, WIRE.format(5))), passages=(io,), question=Q)
    assert len(calls) == 2 and got["status"] == "abstain"
    got, _ = ask(said, second((1, WIRE.format(4))), passages=(io,), question=Q)
    assert [c["text"] for c in got["claims"]] == [WIRE.format(4)]
