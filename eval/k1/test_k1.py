"""K1: a copied 「欄名=值」 line is checked as the source row it was printed from."""
import json
import os
import subprocess
import sys

import pytest

import mvp4

CHUNKS = [json.loads(x) for x in (mvp4.ROOT / "index_mvp3/chunks.jsonl").open(encoding="utf-8")]
NOT_IN = "quote not in passage"
CELL = "number from an unquoted cell"
N015 = "OMS2C-N015RE<br>OMS2E-N015RE"


def find(doc, text):
    return next(c for c in CHUNKS if c["doc_id"] == doc and text in c["text"])


OMS = find("oms2-ss", "| 45 for 10 sec | 60 for 5 sec |")
REV_C = find("canopen-zh", "| DEV Rev B/C | Off | On | 3 | 4 |")
REV_D = find("canopen-zh", "| DEV ReV D+ | Off | On | 3 | 4 |")
HEAD = dict(OMS, text="| 項目 | 項目 | 24V 機型 | 48V 機型 |\n|---|---|---|---|\n| 電流 | 額定 | 5 | 8 |\n"
                      "| 回生 | 內建 | 支援 | 不支援 |", section_title="", section_headings=[])


@pytest.fixture(autouse=True)
def on(monkeypatch):
    monkeypatch.setenv("DEXRAG_EVCTX", "1")
    monkeypatch.setenv("DEXRAG_EVQUOTE", "1")
    for name in ("DEXRAG_ROWPRINT", "DEXRAG_ROWNUM"):
        monkeypatch.delenv(name, raising=False)


def run(c, quote, text, question="請問規格"):
    claim = dict(passage=1, quote=quote, text=text)
    return mvp4.check(claim, [c], question, route="fact"), claim


def test_a_one_segment():
    quote = N015 + "=45 for 10 sec"
    got, claim = run(OMS, quote, "最大輸出電流為 45 A，持續 10 秒")
    assert got == ("oms2-ss", 2, 2)
    assert claim["quote"] == "| Maximum output current (rms) | A | 45 for 10 sec | 60 for 5 sec |"
    assert claim["quote_shown"] == quote


def test_b_whole_line():
    got, claim = run(REV_C, "ID1 (SW2-1)=Off；ID2 (SW2-2)=On；Node ID (M1)=3；Node ID (M2)=4", "M1 的 Node ID 為 3，M2 為 4")
    assert got == ("canopen-zh", 57, 57)
    assert claim["quote"] == "| DEV Rev B/C | Off | On | 3 | 4 |"


@pytest.mark.parametrize("text", ["ID1 (SW2-1) 為 On 時，Node ID 為 1", "M2 的 Node ID 為 2"])
def test_c_column_name_gives_no_number(text):
    got, claim = run(REV_D, "ID2 (SW2-2)=Off；ID1 (SW2-1)=On；Node ID=3；Node ID (M2)=4", text)
    assert got == CELL and "quote_shown" in claim


@pytest.mark.parametrize("quote,text", [
    ("24V 機型=5", "48V 機型的額定電流為 5 A"),
    ("24V 機型=支援", "48V 機型支援內建回生"),  # the header line is also a nearby line (PH-6)
])
def test_c_header_row_gives_no_number(quote, text):
    assert run(HEAD, quote, text)[0] == CELL


@pytest.mark.parametrize("quote", [
    N015 + "=60 for 5 sec",  # another column's value
    N015 + "=45 for 10",  # a prefix
    "Maximum output current (rms)=45 for 10 sec",
])
def test_d_changed_segment(quote):
    assert run(OMS, quote, "最大輸出電流為 60 A，持續 5 秒")[0] == NOT_IN


def test_e_two_rows():
    got, claim = run(REV_C, "Node ID (M1)=1；Node ID (M2)=4", "M1 的 Node ID 為 1，M2 為 4")
    assert got == NOT_IN and "quote_shown" not in claim


def test_e_piece_in_two_different_rows():
    c = dict(HEAD, text="| 項目 | 項目 | 規格 |\n|---|---|---|\n| 電流 | 額定 | 5 |\n| 電流 | 最大 | 5 |")
    got, claim = run(c, "規格=5", "最大電流為 5 A")
    assert got == NOT_IN and "quote_shown" not in claim
    assert run(c, "項目 (2)=最大；規格=5", "最大電流為 5 A")[0] == ("oms2-ss", 2, 2)


def test_sound_table_has_no_pair_line():
    c = dict(HEAD, text="| 項目 | 值 |\n|---|---|\n| 電流 | 5 |")
    assert run(c, "值=5", "電流為 5 A")[0] == NOT_IN


def test_f_unquoted_cell():
    assert run(OMS, N015 + "=45 for 10 sec", "最大輸出電流為 60 A，持續 5 秒")[0] == CELL
    # the key cell has no column name, so the copied line never shows it
    bits = dict(HEAD, text="|  |  |  |\n|---|---|---|\n| 12 | Bit 1 | Bit 0 |\n| 12 | 5 | 8 |")
    assert run(bits, "Bit 1=5", "數值為 5")[0] == ("oms2-ss", 2, 2)
    assert run(bits, "Bit 1=5", "數值為 12")[0] == CELL


def test_f_hex_by_value():
    c = dict(HEAD, text="| 項目 | 資料 | 資料 |\n|---|---|---|\n| 命令 | 0Ah | 0x14 |")
    assert run(c, "資料 (1)=0Ah", "資料為 0x0A")[0] == ("oms2-ss", 2, 2)
    assert run(c, "資料 (1)=0Ah", "資料為 14h")[0] == CELL


def test_f_decimal_before_h():
    c = dict(HEAD, text="| 項目 | 項目 | 型號 |\n|---|---|---|\n| 接頭 | 通訊 | DF14A-3P-1.25H(52) |")
    assert run(c, "項目 (2)=通訊", "腳距為 1.25 mm")[0] == CELL


def test_f_question_number_is_exempt():
    assert run(OMS, N015 + "=45 for 10 sec", "不是 60 A，是 45 A", "最大輸出電流是 60 A 嗎？")[0] == ("oms2-ss", 2, 2)


def test_g_off(monkeypatch):
    for value in (None, "0"):
        monkeypatch.delenv("DEXRAG_EVQUOTE") if value is None else monkeypatch.setenv("DEXRAG_EVQUOTE", value)
        got, claim = run(OMS, N015 + "=45 for 10 sec", "最大輸出電流為 45 A")
        assert got == NOT_IN and "quote_shown" not in claim


@pytest.mark.parametrize("evctx,code", [(None, 1), ("0", 1), ("1", 0)])
def test_h_refuses_to_start(evctx, code):
    env = {k: v for k, v in os.environ.items() if k != "DEXRAG_EVCTX"} | {"DEXRAG_EVQUOTE": "1"}
    if evctx:
        env["DEXRAG_EVCTX"] = evctx
    got = subprocess.run([sys.executable, "-c", "import mvp4"], cwd=mvp4.ROOT, env=env, capture_output=True, text=True)
    assert got.returncode == code
    assert ("DEXRAG_EVQUOTE" in got.stderr) == bool(code)


@pytest.mark.parametrize("line", ["[適用：OMS2]", "｜適用範圍以該列文字為準", "[適用範圍以該列文字為準]", "【圖片開始】", "【圖片結束】"])
def test_i_display_marks(line):
    for quote in (line, line + "；" + N015 + "=45 for 10 sec"):
        assert run(OMS, quote, "最大輸出電流為 45 A")[0] == NOT_IN
