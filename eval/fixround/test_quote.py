"""Fix round, item 乙: a quote made of a column name and cells of that column, and a quote of a word the source breaks
at a line end. The number check itself is unchanged; whatever is released keeps a quote the hand-off and the notices
can find."""
import json

import pytest

import flow
import hr
import mvp4

CHUNKS = {c["chunk_id"]: c for c in map(json.loads, (mvp4.ROOT / "index_mvp3/chunks.jsonl").open(encoding="utf-8"))}
NOT_IN, CELL = "quote not in passage", "number from an unquoted cell"
DIP = CHUNKS["dev-ss:SS-01-S0571-rev1.7:s015:c000"]  # a registered table
NOTED = CHUNKS["bvp-ss-zh:SS-01-S0595-rev1.6:s003:c000"]  # a cell with a [手冊不一致] note
WRAPPED = next(c for c in CHUNKS.values() if c["doc_id"] == "ev-um" and "透過 STOP-\nMODE" in c["text"])
TABLE = dict(NOTED, section_title="", section_headings=[], text="""| 項目 | ZX-10 | ZX-20 |
|---|---|---|
| 重量 | 5 kg | 7 kg |
| 外殼 | 鋁 | 鋼 |
| 長度 | 300 mm | 400 mm |
| 寬度 | 80 mm | 80 mm |
| 高度 | 80 mm | 90 mm |""")


@pytest.fixture(autouse=True)
def on(monkeypatch):
    monkeypatch.setenv("DEXRAG_EVCTX", "1")
    monkeypatch.setenv("DEXRAG_EVQUOTE", "1")
    for name in ("DEXRAG_ROWPRINT", "DEXRAG_ROWNUM"):
        monkeypatch.delenv(name, raising=False)


def run(c, quote, text, question="請問規格"):
    claim = dict(passage=1, quote=quote, text=text)
    return mvp4.check(claim, [c], question, route="fact"), claim


def replied(c, *claims):
    out = {"text": json.dumps({"status": "answer", "claims": [dict(passage=1, quote=q, text=t) for q, t in claims]})}
    return mvp4.answer({"question": "請問規格"}, out, [c])


def test_a_column_name_and_one_of_its_cells_is_that_row():
    got, claim = run(TABLE, "ZX-20 | 7 kg", "ZX-20 的重量是 7 kg")
    assert got[0] == "bvp-ss-zh"
    assert (claim["quote"], claim["quote_shown"]) == ("| 重量 | 5 kg | 7 kg |", "ZX-20 | 7 kg")


def test_a_column_name_and_several_cells_are_those_rows():
    got, claim = run(TABLE, "| ZX-20 | 7 kg | 鋼 | 400 mm |", "ZX-20 重 7 kg，鋼殼，長 400 mm")
    assert not isinstance(got, str)
    assert claim["quote"].split("\n") == ["| 重量 | 5 kg | 7 kg |", "| 外殼 | 鋁 | 鋼 |", "| 長度 | 300 mm | 400 mm |"]


@pytest.mark.parametrize("quote,text", [
    ("ZX-20 | 7 kg", "ZX-20 的重量是 5 kg"),  # the other model's cell of the same row
    ("ZX-20 | 7 kg | 400 mm", "ZX-20 長 300 mm"),
    ("ZX-20 | 7 kg", "ZX-20 長 400 mm"),  # a cell of the column that was not quoted
    ("ZX-20 | 鋼 | 90 mm", "ZX-20 寬 400 mm"),  # a row between the quoted ones
])
def test_a_number_comes_from_the_quoted_cells_only(quote, text):
    assert run(TABLE, quote, text)[0] == CELL


def test_a_number_the_table_does_not_print_is_still_missing():
    assert run(TABLE, "ZX-20 | 7 kg", "ZX-20 的重量是 12 kg")[0].startswith("numbers not in quote")


@pytest.mark.parametrize("quote", [
    "ZX-20 | 5 kg",  # a cell of another column
    "ZX-20 | 7",  # part of a cell
    "ZX-2 | 7 kg",  # part of a column name
    "ZX-20 | 400 mm | 7 kg",  # not in the order printed
    "ZX-20 | 7 kg | 5 kg",
    "ZX-10 | 80 mm",  # two rows print it
    "重量 | 7 kg | 鋼",  # a row name is not a column name
    "ZX-10 | ZX-20 | 5 kg",
])
def test_anything_else_stays_out(quote):
    got, claim = run(TABLE, quote, "重量如表")
    assert got == NOT_IN and "quote_shown" not in claim


@pytest.mark.parametrize("text", [
    TABLE["text"].replace("| 項目 | ZX-10 |", "| 項目 | ZX-20 |"),  # two columns of one name
    TABLE["text"] + "\n\n| 項目 | ZX-20 |\n|---|---|\n| 重量 | 9 kg |",  # two tables with the name
    TABLE["text"].replace("| 外殼 | 鋁 | 鋼 |", "| 外殼 | 鋼 |"),  # a row that does not fit the header
])
def test_a_column_that_is_not_certain_stays_out(text):
    assert run(dict(TABLE, text=text), "ZX-20 | 7 kg", "重 7 kg")[0] == NOT_IN


def test_off_without_the_switch(monkeypatch):
    monkeypatch.setenv("DEXRAG_EVQUOTE", "0")
    assert run(TABLE, "ZX-20 | 7 kg", "重 7 kg")[0] == NOT_IN


def test_a_released_claim_on_a_registered_table_is_still_handed_off():
    for quote, text in (("軸 2 ID | 4", "軸 2 的 ID 是 4"), ("軸 2 ID | 4 | 8", "軸 2 的 ID 有 4 和 8")):
        reply = replied(DIP, (quote, text))
        assert reply["status"] == "answer"
        claims = [dict(x, doc_id=x["cite"][0], pages=x["cite"][1:]) for x in reply["claims"]]
        got = hr.apply(dict(reply, claims=claims, trace=dict(chunk_ids=[DIP["chunk_id"]])), "zh")
        assert got.get("route") == "hr_handoff"


def test_a_note_on_a_quoted_cell_is_still_shown_and_the_page_is_the_rows():
    row = next(x for x in NOTED["text"].split("\n") if "[手冊不一致" in x)
    notice = replied(NOTED, (mvp4.retrieve.NOTE_RX.sub("", row), "過壓放電設定為 73VDC"))["reply"].split("\n", 1)[1]
    assert notice.startswith("注意：")
    cells = "73VDC (可調整)，2Amax，外接回生電阻依系統電源與慣量而定。"
    for quote in (f"BVPC-F190CE | {cells}", f"BVPC-F190CE | {cells} | 80 VDC"):
        reply = replied(NOTED, (quote, "過壓放電設定為 73VDC"))
        assert reply["claims"][0]["cite"] == ["bvp-ss-zh", 1, 1]
        assert reply["reply"].split("\n", 1)[1] == notice


def test_a_word_broken_at_a_line_end_is_one_word():
    got, claim = run(WRAPPED, "馬達停止方法，透過 STOP-MODE 設定。", "停止方法由 STOP-MODE 設定")
    assert got[0] == "ev-um"
    assert claim["quote"] == "馬達停止方法，透過 STOP- MODE 設定。"  # as the source prints it, so that it can be found again
    assert mvp4.has(claim["quote"], mvp4.mvp_index.ws(WRAPPED["text"]))


@pytest.mark.parametrize("lines,quote", [
    ("19 XH0-\n21 XH1+", "XH0-21 XH1+"),  # two pin names, not one word: the manual prints no XH0-21
    ("可設定 5\n1 段", "可設定 51 段"),
    ("設定 STOP\nMODE 停止", "設定 STOP-MODE 停止"),
    ("設定 STOP-\n\nMODE 停止", "設定 STOP-MODE 停止"),
])
def test_other_line_ends_stay_spaces(lines, quote):
    assert run(dict(WRAPPED, text=lines), quote, "如手冊所述")[0] == NOT_IN


def test_numbers_of_a_broken_word_are_checked():
    c = dict(WRAPPED, text="轉速由參數(ID:03-\n01)設定")
    assert not isinstance(run(c, "轉速由參數(ID:03-01)設定", "轉速由 03-01 設定")[0], str)
    assert run(c, "轉速由參數(ID:03-01)設定", "轉速由 03-02 設定")[0] == CODE  # a parameter number is a code too
    assert run(c, "轉速由參數(ID:03-01)設定", "轉速由 03-01 設定為 7")[0].startswith("numbers not in quote")


CODE = "code not in the bound rows"


@pytest.mark.parametrize("quote,text", [
    ("ZX-20 | 7 kg", "ZX-20 選機種代碼 K 時重 7 kg"),  # a code the rows and the column name do not print
    ("ZX-20 | 7 kg", "ZX-20B 的重量是 7 kg"),
    ("ZX-20 | 7 kg", "ZX-20 配 RS-485 時重 7 kg"),
    ("ZX-20 | 7 kg", "參數 05-01 設 ZX-20 重量為 7 kg"),
])
def test_a_column_quote_releases_no_code_its_rows_do_not_print(quote, text):
    assert run(TABLE, quote, text)[0] == CODE


@pytest.mark.parametrize("text", ["ZX-20 的重量是 7 kg", "ZX 系列的 ZX-20 重 7 kg", "The ZX-20 weighs 7 kg"])

def test_codes_of_the_column_name_and_the_rows_stay(text):
    assert run(TABLE, "ZX-20 | 7 kg", text)[0][0] == "bvp-ss-zh"


def test_a_broken_word_quote_releases_no_code_it_does_not_print():
    c = dict(WRAPPED, text="轉速由參數(ID:03-\n01)設定")
    assert not isinstance(run(c, "轉速由參數(ID:03-01)設定", "轉速由 ID 03-01 設定")[0], str)
    assert run(c, "轉速由參數(ID:03-01)設定", "轉速由 03-01 設定，限 EV 機種")[0] == CODE


def test_the_other_column_names_are_not_the_bound_cells():
    assert run(TABLE, "ZX-20 | 7 kg", "ZX-10 與 ZX-20 同表，ZX-20 為 7 kg")[0] == CODE


def test_a_quote_printed_as_it_is_is_not_narrowed():
    assert run(TABLE, "| 重量 | 5 kg | 7 kg |", "ZX-99 的重量是 7 kg")[0] != CODE
