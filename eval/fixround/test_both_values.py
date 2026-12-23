"""Operator 2026-12-21: when the manuals print two values for one item, the reply gives both, each with its page.
Three gaps before this: a value the corpus corrected ([原印 X，依 Y 修正]), a newer edition whose older one prints another
value, and another manual of the same series. Each notice stands only beside a claim that states the value."""
import json
import re

import pytest

import mvp4
import retrieve
from eval.fixround import conflicts

ORIG = re.compile(r"\[原印 ([^\]]*)\]")
# wording only, no value: a broken Word cross reference and two misspelt characters
WORDING = ("錯誤! 找不到參照來源", "OFFSET對英")
# a row the page break cuts: the next page prints the rest, so nothing was corrected
CUT = {("dev-com-en", 24), ("m1-um-zh", 11)}
# the page gives another condition or an open print: page_conflicts.json gives both values
OPEN = {("m1-ss", 1)}


def line(doc, page, start):
    return next(raw for p, _, raw in mvp4.src_lines(doc) if p == page and raw.startswith(start))


def notes(doc, page, start, text, lg="zh"):
    return [n for _, n in mvp4.claim_notices(lg, {"text": text, "quote": line(doc, page, start), "cite": [doc, page, page]})]


def test_a_corrected_value_says_what_the_page_prints_and_why():
    got = notes("m1-ss", 1, "| 工作溫度", "M1 的工作溫度為 0 ~ 40 ℃。")
    assert len(got) == 1 and "第 1 頁的「工作溫度」為 -20 ~ 45 ℃" in got[0] and "第 5 頁" in got[0] and "風扇" in got[0] and "更正" not in got[0]
    got = notes("dev-um-en", 3, "| ③", "The supply voltage is 24~70VDC.", "en")
    assert len(got) == 1 and '"20~70VDC"' in got[0] and "DEV" in got[0] and not re.search(r"[一-鿿]", got[0])


def test_the_other_place_is_given_from_the_side_that_was_not_corrected():
    got = notes("m1-ss", 5, "| 工作環境溫度", "工作環境溫度為 0℃ ~ 40℃。")
    assert got == notes("m1-ss", 1, "| 工作溫度", "M1 的工作溫度為 0 ~ 40 ℃。")  # both values, neither called wrong
    got = notes("dev-ss", 1, "|動力電源", "動力電源為 24VDC ~ 70VDC。")
    assert len(got) == 1 and "「20~70VDC」" in got[0] and mvp4.titles()["dev-um-zh"] in got[0]


def test_another_manual_of_the_series_is_given():
    got = notes("ev-com-en", 22, "| 05-07", "05-07 的預設值為 5000。")
    assert len(got) == 1 and "「3000」" in got[0] and f"{mvp4.titles()['ev-um']}，第 52 頁" in got[0]
    got = notes("ev-um", 52, "|05-07", "05-07 的預設值為 3000。")
    assert len(got) == 1 and "「5000」" in got[0] and mvp4.titles()["ev-com-en"] in got[0]


@pytest.mark.parametrize("doc,page,text,other", [
    ("m1-um-zh", 9, "M1 的 X2 預設功能為 ALM-RST（警報重置）。", "m1-ss 6 5"), ("m1-um-zh", 9, "M1 的 X2 預設功能為 8（ALM-RST）。", "m1-ss 6 5"),
    ("m1-ss", 6, "M1 的 X2 預設功能為 FREE（自由停車）。", "m1-um-zh 9 8"), ("m1-um-en", 9, "The default function of X2 is ALM-RST.", "m1-ss 6 5"),
    ("m1-um-zh", 9, "X2 可設為 ALM-RST 或 FREE。", None),  # no default
    ("m1-um-zh", 9, "X2 的預設值請見手冊；可設為 FREE。", None), ("m1-um-zh", 9, "預設時 X2 不是 EBRAKE/ALM-RST。", None)])  # another code's name
def test_a_default_given_by_its_name_has_the_other_manuals_value_too(doc, page, text, other):
    got = notes(doc, page, "| 06-03", text)
    if other is None:
        assert got == []
    else:
        d, p, value = other.split(" ")
        assert len(got) == 1 and f"{mvp4.titles()[d]}，第 {p} 頁" in got[0] and f"寫為「{value}」" in got[0], got


def test_a_default_given_by_its_name_has_the_notice_of_its_entry():
    for page in (49, 52):
        got = notes("ev-um", page, "|05-01", "EV 馬達過溫感測器類型預設為關閉保護功能。")
        assert len(got) == 1 and "英文通訊手冊第 18、22 頁為 1" in got[0], got


def test_the_can_baud_rate_parameter_is_given_by_series():
    """2026-12-24, dn-009: the shared CANopen manual names 09-22, the number of BVP only."""
    for doc, page, start in (("canopen-zh", 149, "  - 參數 09-22"), ("canopen-en", 145, "  - Parameter 09-22")):
        for lg, says in (("zh", ("BVP 為 09-22（中文通訊手冊第 28 頁）", "DEV 為 09-20（中文通訊手冊第 28 頁）", "DEV 的 09-22 標為保留（第 29 頁）")),
                         ("en", ("09-22 on BVP (English communication manual, p. 27)", "09-20 on DEV (English communication manual, p. 29)"))):
            got = notes(doc, page, start, "CANopen 的通訊鮑率使用參數 09-22 (CAN Baud-Rate) 設定。", lg)
            assert len(got) == 1 and all(x in got[0] for x in says) and not isinstance(got[0], mvp4.TwoValues), got
        assert notes(doc, page, start, "範例把 CAN Baud-Rate 設為 1000K。") == []
    for doc, page, start, says in (("bvp-com-zh", 28, "| 09-22 |", "CAN Baud-Rate"), ("bvp-com-en", 27, "| 09-22 |", "CAN Baud-Rate"),  # what the notice says
                                   ("dev-com-zh", 28, "| 09-20 |", "RS485/CAN Baud-Rate"), ("dev-com-en", 29, "| 09-20 |", "RS485/CAN Baud-Rate"),
                                   ("dev-com-zh", 29, "| 09-22 ~", "保留"), ("dev-com-en", 29, "| 09-22 ~", "Reserved")):
        assert says in line(doc, page, start).split("|")[2]
    assert notes("dev-com-zh", 28, "| 09-20", "DEV 的 CAN 鮑率用參數 09-20 設定。") == notes("bvp-com-zh", 28, "| 09-22", "BVP 的 CAN 鮑率用參數 09-22 設定。") == []


def test_ev_09_16_comes_with_the_warning_the_english_manual_prints():
    for doc, page, start in (("ev-um", 28, "|09-16"), ("ev-um", 39, "|09-16"), ("ev-um", 53, "|09-16"), ("ev-com-en", 23, "| 09-16")):
        got = notes(doc, page, start, "參數 09-16 的 Bit 2 用於設定 Stop Bits，其中 1 代表 2 bits。")
        assert len(got) == 1 and "英文通訊手冊第 23 頁" in got[0] and "「Do not change this setting」（請勿更改此設定）" in got[0], got
        assert ("Do not change this setting" in line(doc, page, start)) is (doc == "ev-com-en")


def test_a_quote_that_copies_our_remark_gets_the_notice_too():
    """The page shows a quote without our remarks, so the reply says what the remark says."""
    raw = line("ev-com-en", 17, "| 07-09")
    tag = re.search(r"\[手冊疑似錯誤[^\]]*\]", raw)[0]
    for quote in (raw, raw.replace(tag, "")):
        cl = {"text": "07-09 to 07-16 的預設值為 5800。", "quote": quote, "cite": ["ev-com-en", 17, 17]}
        assert any("5800" in n for _, n in mvp4.claim_notices("zh", cl)), quote


def test_the_newer_edition_gives_the_older_ones_value():
    got = notes("dev-com-en", 46, "| M2", "The M2 alarm code is at 0031h.")
    assert any("0013h" in n for n in got)
    got = notes("bvp-com-en", 4, "| 03h", "Read 1 to 16 registers.")
    assert len(got) == 1 and "up to 32" in got[0] and "手冊沒有說明以哪一版為準" in got[0] and "較" not in got[0]


@pytest.mark.parametrize("doc,page,start,text,older", [
    ("ev-ss-zh", 3, "| 支援傳送速度", "支援 19200、38400、57600、115200 bps。", "9600"),
    ("dev-com-en", 3, "| Tb3", "Wait at least C3.5 plus 5 ms.", "10 ms"),
    ("dev-com-en", 33, "Default range(unit) : -4000", "The range is -4000 to 4000 r/min.", "0 ~ 4000"),
    ("ev-ss-zh", 1, "| EVDR-K045CQ |", "EVDR-K045CQ 為 24 VDC、350 W。", "K 型另列 12 VDC／200 W")])
def test_the_older_value_is_given_when_it_holds_every_number_of_the_newer_one(doc, page, start, text, older):
    got = notes(doc, page, start, text)
    assert len([n for n in got if older in n]) == 1, got
    assert not any(older in n for n in notes(doc, page, start, "這一列說明此項目。"))


def test_parameters_with_the_same_other_value_share_one_notice():
    got = notes("ev-ss-zh", 9, "| 04-01", "數位加減速時間可設 1 ~ 100。")
    assert len(got) == 1 and "04-01、04-02" in got[0] and "2 ~ 100" in got[0]
    got = notes("ev-ss-zh", 9, "| 04-01", "04-03 可設 1 ~ 100。")
    assert len(got) == 1 and "04-03 的設定範圍" in got[0]
    got = notes("dev-com-zh", 20, "| 03-05", "03-05 的一格為 0.01%。")
    assert len(got) == 1 and "0.1%" in got[0]


@pytest.mark.parametrize("doc,page,start,text", [
    ("m1-ss", 1, "| 保存溫度", "保存溫度為 -20 ~ 70 ℃。"),
    ("m1-ss", 5, "NOTE 當工作環境溫度", "高於 40℃ 時請加風扇。"),
    ("dev-um-en", 16, "| 04-01", "04-01 的設定範圍為 100 ~ 15000。"),
    ("dev-um-en", 16, "| 04-01", "04-01 的 RAM 位址為 4000h。"),
    ("m1-um-en", 4, "| 05-10", "05-10 的 EEP 位址為 0509h。"),
    ("ev-um", 52, "|05-07", "05-07 設為 0 時持續輸出。"),
    ("ev-ss-zh", 9, "| 04-01", "數位加減速時間每一格代表 0.1 秒。"),
    ("dev-um-en", 20, "| ON | OFF | 2 | 03-03", "With D1 ON and D0 OFF, the M1 speed is held in 03-03."),
    ("ev-um", 52, "|05-01", "05-01 設為 1 是常閉。"),
    ("dev-com-en", 24, "| 05-05", "05-05 is reserved at 0504h."),  # the row goes on on the next page
    ("m1-um-zh", 11, "| 06-23", "06-23 的 EEP 位址從 0616h 開始。"),
    ("dev-um-en", 11, "| 06-01", "Setting 06-01 to 0 means NC."),  # X0 is NC in every manual
    ("ev-um", 13, "|06-09", "06-09 設為 12 是 DIR-OUT。"),
    ("ev-ss-zh", 2, "*1. 產品版本 C.02", "C.02 版以前預設為內部電位器 VR。"),  # the version is said
    ("ev-ss-zh", 1, "| EVDR-K045CQ |", "EVDR-K045CQ 可搭配 EVM5K150。"),
    ("ev-ss-zh", 2, "| 電源輸入 | DC BUS 低電壓下限", "N 型的低電壓下限為 30 VDC。"),
    ("bvp-com-zh", 16, "| 4605h", "Bit2 為 X3。"),  # both editions print the same bits here
    ("bvp-com-en", 15, "| 4605h", "Bit2 is X3."),
    ("bvp-com-zh", 12, "| 0000h", "狀態 0 為 STOP。"),
    ("bvp-ss-zh", 1, "| 工作溫度", "BVP 的工作溫度為 -20 ~ 45 ℃。"),
    ("lc1-ss", 1, "| 工作溫度", "LC1 的工作溫度為 0 ~ 40 ℃。")])
def test_no_notice_when_the_claim_is_about_something_else(doc, page, start, text):
    assert notes(doc, page, start, text) == []


def corrected():
    for doc in sorted(mvp4.titles()):
        for page, _, raw in mvp4.src_lines(doc):
            for m in ORIG.finditer(raw):
                if not any(w in m[1] for w in WORDING) and (doc, page) not in CUT | OPEN:
                    yield doc, page, raw, m


@pytest.mark.parametrize("lg", ["zh", "en"])
def test_every_corrected_value_has_its_notice(lg):
    seen = 0
    for doc, page, raw, m in corrected():
        r = mvp4.ruling(doc, page, "原印", m[1], raw)
        assert r, (doc, page, m[1])
        printed = re.split(r"[，,（]", m[1])[0].strip()
        for reading in (retrieve.NOTE_RX.sub("", raw), retrieve.printed_reading(raw)):
            got = [n for _, n in mvp4.claim_notices(lg, {"text": r["excerpt"], "quote": reading, "cite": [doc, page, page]})]
            assert any(printed in n for n in got), (doc, page, m[1], got)
        assert not re.search("操作員|PM|DF1|R[0-9]", r["zh"] + r["en"]) and not re.search(r"[一-鿿]", re.sub(r'"[^"]*"', "", r["en"]))
        seen += 1
    assert seen == 55


def test_the_excerpt_is_the_corrected_text_before_the_note():
    for doc, page, raw, m in corrected():
        r = mvp4.ruling(doc, page, "原印", m[1], raw)
        assert mvp4.mvp_index.ws(r["excerpt"]) in mvp4.mvp_index.ws(raw[:m.start()].replace("<br>", " ")), (doc, page, r["excerpt"])


def test_every_value_of_the_file_is_on_its_page_of_its_manual():
    rows = json.loads((conflicts.ROOT / "corpus_v3/page_conflicts.json").read_text("utf-8"))["conflicts"]
    assert conflicts.wrong(rows) == []
    entry = next(r for r in rows if r["field"] == "工作溫度")
    moved = json.loads(json.dumps(entry))
    moved["values"][0]["page"] = 2
    assert conflicts.wrong([moved])
    families = [{(v.get("doc_id") or r["doc_id"]).split("-")[0] for v in r["values"]} for r in rows]
    assert all(len(f - {"canopen"}) == 1 for f in families)  # one series per entry; the CANopen manual is shared by the series


def pairs(doc, pages, word):
    """The lines of a manual that carry a bilingual note holding the word, each with the value of its own side."""
    for page, _, raw in mvp4.src_lines(doc):
        for m in mvp4.TAG_RX.finditer(raw):
            p = mvp4.PAIR_RX.match(m[2]) if m[1] == "中英版不一致" else None
            if p and page in pages and word in m[2]:
                yield page, raw, {p[1]: p[3], p[4]: p[6]}[doc[-2:]]


@pytest.mark.parametrize("word,docs", [
    ("102", {"dev-com-en": [27], "dev-com-zh": [27], "dev-um-en": [14], "dev-um-zh": [14]}),  # another example
    ("0300h", {"dev-com-en": [7], "dev-com-zh": [7], "bvp-com-en": [7], "bvp-com-zh": [8]}),  # another address, so another CRC
    ("4Fh", {"dev-com-en": [7], "dev-com-zh": [7], "bvp-com-en": [7], "bvp-com-zh": [8]}),
    ("93h", {"dev-com-en": [8], "dev-com-zh": [8], "bvp-com-en": [8], "bvp-com-zh": [9]}),
    ("0Ah", {"dev-com-en": [9], "dev-com-zh": [9], "bvp-com-en": [9, 10], "bvp-com-zh": [10, 11]}),
    ("EDh", {"dev-com-en": [10], "dev-com-zh": [10]}),
    ("EVM5K150", {"ev-ss-zh": [1], "ev-ss-en": [1]}),  # merged cells
    ("16.35", {"dev-um-en": [6], "dev-um-zh": [7]}),  # rounded
    ("14 units", {"ev-ss-zh": [3], "ev-ss-en": [3]})])  # one edition adds the Multi-drive limit
def test_a_difference_that_is_no_second_value_is_silent_on_both_sides(word, docs):
    for doc, pages in docs.items():
        found = list(pairs(doc, pages, word))
        assert found, (doc, word)
        for page, raw, value in found:
            for text in (value, "這一列說明此項目。"):
                got = [n for _, n in mvp4.claim_notices("zh", {"text": text, "quote": raw, "cite": [doc, page, page]})]
                assert not [n for n in got if "版" in n], (doc, page, got)


def test_every_silent_pair_names_a_note_of_the_corpus():
    rows = [r for r in mvp4.rulings() if r["state"] == "NOT_A_CONFLICT"]
    for r in rows:
        assert any(p == r["page"] and f"[{r['kind']}：{r['note']}]" in raw for p, _, raw in mvp4.src_lines(r["doc"])), r["row"]


@pytest.mark.parametrize("doc,page,start,text,others,shown", [
    ("ev-ss-zh", 8, "| 輸出 | 12", "馬達 CW 轉時 DIR-OUT 為 ON。", ["ev-ss-en 13", "ev-um 14"], "CW 為 OFF、CCW 為 ON"),
    ("ev-ss-en", 13, "| 12 | DIR-OUT", "DIR-OUT 在 CW 時為 OFF。", ["ev-ss-zh 8"], "CW 為 ON、CCW 為 OFF"),
    ("ev-um", 14, "C.02 當馬達轉向為 CW", "CW 時 DIR-OUT 輸出 OFF。", ["ev-ss-zh 8"], "CW 為 ON、CCW 為 OFF"),
    ("ev-um", 14, "馬達轉向為 CCW", "CCW 時 DIR-OUT 輸出 ON。", ["ev-ss-zh 8"], "CW 為 ON、CCW 為 OFF"),
    ("ev-ss-en", 1, "| EVDR-K045CQ |", "EVDR-K045CQ 為 12 VDC、200 W。", [], "中文規格書第 1、2 頁與使用手冊第 3 頁只列 24 VDC"),
    ("ev-ss-zh", 2, "| 電源輸入 | DC BUS 低電壓下限", "K 型的低電壓下限為 18 VDC。", ["ev-ss-en 2"], "12 V 時為 8 VDC"),
    ("ev-ss-zh", 9, "預設轉速調整方式", "預設以外部類比 A1 調速。", ["ev-ss-en 13"], "C.02 版以前"),
    ("ev-ss-en", 13, "| Internal Potentiometer VR", "預設為內部電位器 VR。", ["ev-ss-zh 1、2、9", "ev-ss-en 4", "ev-um 3"], "C.02 版起為外部類比 A1"),
    ("dev-um-zh", 12, "| 06-06", "06-06 設為 0 是 NC。", ["dev-um-en 11", "dev-com-zh 26", "dev-com-en 26"], "PWM-IN"),
    ("dev-com-en", 26, "| 06-08", "06-08 set to 0 is PWM-IN.", ["dev-um-zh 12"], "NC"),
    ("dev-com-en", 15, "| 9 | SLIGHT", "State 9 is SLIGHT-POS-KEEPING.", ["dev-com-zh 15", "dev-um-zh 17"], "9 = STO"),
    ("dev-com-zh", 15, "| 9 | STO", "STO 時電磁剎車鎖住(不通電)。", ["dev-um-zh 17"], "釋放"),
    ("bvp-com-en", 14, "| 9 | STO", "State 9 is STO.", ["bvp-com-zh 15"], "9 = SLIGHT-POS-KEEPING"),
    ("bvp-com-zh", 15, "| 9 | SLIGHT", "狀態 9 為簡易位置保持。", ["bvp-com-en 14", "bvp-com-zh 16"], "9 = STO"),
    ("bvp-com-en", 12, "| 0008h | 09 | 3", "Bit2 is A0X.", ["bvp-com-zh 13"], "Bit2 = X3"),
    ("bvp-com-zh", 13, "| 0008h | 09 | 3", "Bit2 為 X3。", ["bvp-com-en 12"], "Bit2 = A0X"),
    ("bvp-com-zh", 14, "| 000Ch | 13 | 2", "09-17 設為 2 時，000Ch 為當前指令位置 Index。", ["bvp-com-en 13"], "保留"),
    ("bvp-com-en", 13, "| 000Dh | 14 | 2", "000Dh is reserved.", ["bvp-com-zh 14"], "當前指令位置 Pos")])
def test_a_difference_in_words_is_given_with_its_pages(doc, page, start, text, others, shown):
    got = notes(doc, page, start, text)
    assert len(got) == 1 and shown in got[0], got
    for other in others:
        d, ps = other.split(" ")
        assert f"{mvp4.titles()[d]}，第 {ps} 頁" in got[0], (other, got)
    en = notes(doc, page, start, text, "en")
    assert len(en) == 1 and not re.search(r"[一-鿿]", en[0].translate({ord(c): None for t in mvp4.titles().values() for c in t})), en


def test_the_duty_step_shows_the_unit_of_the_row_and_only_the_page_that_differs():
    got = notes("dev-um-en", 16, "| 03-21", "03-21 的一格為 0.01%。")
    assert len(got) == 1 and "0 to 1000 [0.1%]" in got[0] and "第 24 頁" in got[0] and "第 17 頁" not in got[0]
    got = notes("dev-um-en", 24, "| OFF | OFF | 0 | 03-05", "一格為 0.1%。")
    assert len(got) == 1 and "03-05、03-21" in got[0] and "「0 ~ 1000 (1=0.01%)」" in got[0]


def test_an_address_the_manuals_do_not_agree_on_gives_the_printed_row_and_asks_for_an_engineer():
    for text in ("M1 減速時間為 04-09 ~ 04-12。", "M1 減速時間的 EEP 位址為 0408h ~ 040Bh。"):
        got = notes("dev-com-en", 20, "| 04-09", text)
        assert len(got) == 1 and "印的是「04-05 ~ 04-08」、「0404h ~ 0407h」、「4004h ~ 4007h」" in got[0]
        assert "0408h" not in got[0] and "4008h" not in got[0]  # no page prints them for this item
        assert "回答寫的不是此頁印的值" in got[0] and "此處與同表其他列不一致，寫入前請由工程人員確認" in got[0]
        assert "第 20 頁的編號印為「04-09 ~ 04-12」" in got[0]
        assert not isinstance(got[0], mvp4.TwoValues)  # the cap never leaves it out
    got = notes("dev-com-zh", 20, "| 04-09", "位址為 0408h ~ 040Bh。")
    assert len(got) == 1 and "印的是「0404h ~ 0407h」、「4004h ~ 4007h」" in got[0] and "0408h" not in got[0]
    got = notes("dev-com-en", 20, "| 04-09", "It is 0408h to 040Bh.", "en")
    assert len(got) == 1 and "have an engineer confirm" in got[0]


def test_corrections_of_one_row_are_one_sentence():
    got = notes("dev-com-en", 20, "| 04-01", "M1 加速時間為 0400h ~ 0403h，RAM 4000h ~ 4003h。")
    assert len(got) == 1 and "「0400h ~ 0404h」、「4000h ~ 4004h」" in got[0]


def test_a_value_the_operator_confirmed_is_the_one_to_use():
    for doc, page, start, text in (("dev-com-en", 46, "| M2", "The M2 alarm code is at 0031h."), ("dev-com-zh", 13, "| 0013h", "M2 報警碼在 0013h。")):
        got = notes(doc, page, start, text)
        assert len(got) == 1 and "採用 0031h" in got[0] and "印為 0013h" in got[0], got
        assert f"{mvp4.titles()['dev-com-zh']}，第 13、45 頁" in got[0].split("；（")[-1] and "第 7 頁" in got[0].split("；（")[-1]
    assert {e["adopt"] for e in mvp4.page_conflicts() if "adopt" in e} == {"0031h", "02-07（上限）、02-08（下限）", "M1 為 A0X、M2 為 A1X"}


def test_no_notice_gives_an_address_that_no_page_of_the_series_prints():
    """Operator 2026-12-21: 不揣測，按照文件走."""
    printed = lambda s: "\n".join(mvp4.retrieve.printed_reading(x) for f in (mvp4.ROOT / "corpus_v3" / "src").glob(f"{s}*.md") for x in f.read_text("utf-8").splitlines())  # noqa: E731
    texts: dict = {}
    for r in mvp4.rulings():
        texts.setdefault(r["doc"].split("-")[0], []).extend([r["zh"], r["en"], *r.get("also", {}).values()])
        if r["kind"] == "原印" and r["state"] != "VERIFIED_DOCUMENT_FACT":
            assert r["excerpt"] not in r["zh"] + r["en"], r["row"]
    for e in mvp4.page_conflicts():
        texts.setdefault(e["doc_id"].split("-")[0], []).extend([*e.get("notice", {}).values(), e.get("adopt", "")])
    for series, ts in texts.items():
        found, page = set(re.findall(r"\b[0-9A-F]{4}h", " ".join(ts))), printed(series)
        assert not [x for x in found if x not in page], series


def test_no_notice_calls_an_edition_the_newer_one():
    for lg in ("zh", "en"):
        for key in ("newer_pair", "surviving_pair", "older"):
            assert not re.search("較新|較舊|newer|older", mvp4.NOTE[lg][key])


def many():
    at = [("dev-um-en", 3, "| ③", "The supply voltage is 24~70VDC."), ("ev-ss-zh", 3, "| 支援傳送速度", "支援 19200、38400、57600、115200 bps。"),
          ("m1-ss", 1, "| 工作溫度", "M1 的工作溫度為 0 ~ 40 ℃。"), ("ev-com-en", 22, "| 05-07", "05-07 的預設值為 5000。"),
          ("bvp-com-en", 4, "| 03h", "Read 1 to 16 registers.")]
    return [{"text": t, "quote": line(d, p, s), "cite": [d, p, p]} for d, p, s, t in at]


@pytest.mark.parametrize("lg,kind", [("zh", "concise"), ("zh", "detailed"), ("en", "detailed")])
def test_a_long_reply_says_how_many_are_left_and_where_they_are(lg, kind):
    reply = mvp4.render(lg, many(), kind)
    last = reply.split("\n")[-1]
    assert sum(("注意：" if lg == "zh" else "Note: ") in x for x in reply.split("\n")) == mvp4.TWO_VALUES_MAX + 1
    assert ("另有 2 項" if lg == "zh" else "2 more items") in last
    for doc, page in (("ev-com-en", 22), ("ev-um", 52), ("bvp-com-en", 4), ("bvp-com-zh", 5)):
        assert mvp4.where(lg, doc, page, page) in last, last
    assert "另有" not in mvp4.render("zh", many()[:3])


def test_a_safety_notice_is_never_left_out():
    flagged = {"text": "R+ 接大於 5 ohm、40W 的電阻。", "quote": "R+ | Connect to a resistor more than 5 ohm, 40W", "cite": ["dev-um-en", 8, 8]}
    alone = [n for _, n in mvp4.claim_notices("zh", flagged) if not isinstance(n, mvp4.TwoValues)]
    assert alone and all(n in mvp4.render("zh", [*many(), flagged]) for n in alone)


@pytest.mark.parametrize("doc,page,start,text,others,shown", [
    ("dev-com-en", 46, "| M2 | 0031h", "M2 的報警碼位址為 0031h。", ["dev-com-en 13", "dev-com-zh 13、45", "dev-ss 7"], "0013h"),
    ("dev-com-en", 15, "| 9 | SLIGHT", "將 01-15/01-13 設為 2。", ["dev-com-en 23", "dev-um-zh 17"], "01-31（M2）"),
    ("dev-um-en", 18, "| 01-12", "0 為 A1X/A2X 類比輸入。", ["dev-um-en 20、24", "dev-com-zh 22"], "M1 為 A0X、M2 為 A1X"),
    ("dev-um-en", 20, "| ON | OFF | 2 | 03-03", "03-19 為 M2 Speed No.3。", ["dev-um-zh 20"], "M2 數位轉速 No.2"),
    ("dev-um-en", 23, "| 02-01 | Max duty", "02-01 為 Duty 上限。", ["dev-um-en 24", "dev-com-en 23"], "02-07（上限）"),
    ("dev-com-en", 32, "| C3.5", "19200 bps 時為 1.75 ms。", ["dev-com-en 3", "dev-com-zh 3、31"], "超過 19200 bps"),
    ("dev-com-zh", 4, "| 03h", "最多讀取 32 筆。", ["dev-com-en 4、7、9"], "最多 16 筆"),
    ("dev-com-en", 7, "The function code to read", "最多 16 筆。", ["dev-com-zh 4、7、9"], "最多 32 筆"),
    ("dev-com-zh", 32, "出廠設定範圍", "範圍為 0 ～ 4000。", ["dev-com-zh 31", "dev-com-en 33"], "-4000 ~ 4000"),
    ("bvp-com-zh", 4, "| Tb2", "Tb2 約為 3 ~ 5 ms。", ["bvp-com-en 3"], "3 ~ 3ms")])
def test_no_edition_is_called_newer_when_it_is_not_or_prints_the_odd_value(doc, page, start, text, others, shown):
    """The page check of 2026-12-21: the Chinese DEV communication manual is revision 1.5, and in these rows the English
    print is contradicted by other pages of the same manual, so the reply must not send the customer to it."""
    got = notes(doc, page, start, text)
    assert len(got) == 1 and shown in got[0] and "較新" not in got[0], got
    for other in others:
        d, ps = other.split(" ")
        assert f"{mvp4.titles()[d]}，第 {ps} 頁" in got[0], (other, got)


@pytest.mark.parametrize("par,top,volt", [("05-10", "1500 ~ 6300", "63 VDC"), ("05-11", "1500 ~ 6000", "60 VDC")])
def test_the_m1_voltage_limits_never_stand_at_ten_times_the_default(par, top, volt):
    """m1-um-en p. 4 prints 63,000 and 60,000 (0.01 V): 630 V on a 58 V drive."""
    printed = {"05-10": "63,000", "05-11": "60,000"}[par]
    said = {("m1-um-en", printed), ("m1-um-zh", top[-4:])}
    for doc, value in said:
        cl = {"text": f"M1 的 {par} 範圍為 1500 ~ {value}（0.01 V）。", "quote": next(x for p, _, x in mvp4.src_lines(doc) if p == 4 and x.startswith(f"| {par}")), "cite": [doc, 4, 4]}
        got = [n for _, n in mvp4.claim_notices("zh", cl)]
        assert len(got) == 1 and top in got[0] and printed in got[0] and f"為 {volt}" in got[0] and "請由工程人員確認" in got[0], got
        assert got[0] in mvp4.render("zh", [*many(), cl])  # the cap does not leave it out


@pytest.mark.parametrize("doc,page,start,text,said", [
    ("dev-com-zh", 13, "| 0012h", "0012h 為 M1 當前轉速。", ["M2（軸 2）當前轉速", "第 13 頁"]),
    ("ev-um", 51, "|02-03", "02-03 的預設值為 0。", ["第 20 頁為 4（外部類比 A1）", "C.02"]),
    ("ev-com-en", 20, "| 02-03", "The default of 02-03 is 4.", ["第 17、25、34、51 頁為 0"]),
    ("ev-ss-en", 3, "| Speed Setting Method", "Pulse input frequency is 50 ~ 2kHz.", ["第 3 頁的轉速設定方法為 50 Hz", "第 22 頁"]),
    ("ev-ss-zh", 10, "| 閃爍 6 次", "過溫時閃爍 6 次。", ["第 54 頁為 6 次", "英文規格書第 15 頁為 4 次"]),
    ("ev-com-en", 14, "| 9 ", "State 9 is SLIGHT-POS-KEEPING.", ["第 11 頁與使用手冊第 47 頁為 8"]),
    ("ev-um", 47, "|4600h", "8 為 SLIGHT-POS-KEEPING。", ["第 14 頁的狀態表為 9"]),
    ("ev-com-en", 17, "| 04-09 to 04-16", "RAM 為 4009h to 400Fh。", ["4008h"]),
    ("ev-um", 28, "|04-09", "04-09 的 RAM 位址為 4008h。", ["4009h", "EV Drive Communication Manual，第 17 頁"]),
    ("ev-um", 49, "|05-01", "05-01 的預設值為 2。", ["第 58 頁的 8.1 版", "第 18、22 頁為 1"]),
    ("dev-ss", 2, "|R+", "回生電阻至少 60 W。", ["48 V 400 W 為 60 W（中文第 9 頁）或 100 W（英文第 8 頁）", "200 W"]),
    ("dev-um-en", 8, "| Applicable shunt", "At least 100 W for 48 V 400 W.", ["規格書第 2 頁為至少 60 W", "200 W"])])
def test_the_values_found_in_the_independent_page_check_are_given(doc, page, start, text, said):
    got = [n for n in notes(doc, page, start, text) if all(x in n for x in said)]
    assert len(got) == 1, notes(doc, page, start, text)


@pytest.mark.parametrize("doc,page,start,text", [
    ("dev-ss", 1, "|輸出規格", "數位輸出使用外部電源時為 25 mA。"), ("dev-um-zh", 10, "外部限流電阻時", "YH0 輸出為 100 mA。"),
    ("dev-um-en", 9, "External 5 to 60VDC", "The digital output gives 100 mA."), ("dev-um-zh", 11, "| CN7 高速輸出 | 16", "YH3 輸出為 25 mA max。"),
    ("dev-ss", 5, "100 mA max", "Y0 輸出使用外部電源時為 100 mA max。")])
def test_the_output_current_gives_all_three_prints(doc, page, start, text):
    got = [n for n in notes(doc, page, start, text) if "輸出電流" in n]
    assert len(got) == 1 and all(x in got[0] for x in ("規格書第 1 頁", "第 10 頁", "第 9 頁", "接線圖", "25 mA", "100 mA", "YH0～YH3")), got


def test_an_input_current_gets_no_output_notice():
    assert not [n for n in notes("dev-um-zh", 10, "外部電源可連接至 COMI", "輸入使用外部電源 25 mA。") if "輸出電流" in n]


def test_the_last_address_alone_of_a_corrected_range_is_told():
    """04-04 is 0403h: the corrected and the printed range (0400h ~ 0404h) share it."""
    seen = 0
    for r in mvp4.rulings():
        ends = re.findall(r"[0-9A-F]{4}h", r["excerpt"])
        if r["kind"] != "原印" or "~" not in r["excerpt"] or not ends:
            continue
        seen += 1
        old = mvp4.CORRECTED_RX["zh"].fullmatch(r["zh"].rstrip("。"))["old"]
        for p, _, raw in mvp4.src_lines(r["doc"]):
            if p == r["page"] and f"[原印 {r['note']}]" in raw and mvp4.ruling(r["doc"], p, "原印", r["note"], raw) == r:
                for x in (ends[-1], re.findall(r"[0-9A-F]{4}h", old)[-1]):
                    got = [n for _, n in mvp4.claim_notices("zh", {"text": f"最後一段的位址為 {x}。", "quote": raw, "cite": [r["doc"], p, p]})]
                    assert any(f"「{old}」" in n for n in got), (r["row"], x, got)
    assert seen > 15


def test_a_notice_holds_no_converted_value():
    for e in mvp4.page_conflicts():
        for text in e.get("notice", {}).values():
            assert not re.search(r"等於|equal to|\d+ V（|\b6[03]0? V\b", text), text
    got = notes("m1-um-zh", 4, "| 05-10", "05-10 的範圍為 1500 ~ 6300。")
    assert "中文使用手冊第 3 頁" in got[0]


def test_ev_09_12_and_dev_03_19_are_given_as_printed():
    got = notes("ev-um", 28, "|09-12", "09-12 的範圍為 0 ~ 1000 ms。")
    assert any("1 ~ 1000 ms" in n and "第 23 頁" in n for n in got), got
    got = notes("dev-um-en", 20, "| ON | OFF | 2 | 03-03", "03-19 is M2 speed No.3.")
    assert len(got) == 1 and "第 16 頁" not in got[0] and "第 20 頁" in got[0], got


def test_an_answer_with_the_address_not_to_use_is_corrected_first():
    got = notes("dev-com-zh", 13, "| 0013h", "M2 報警碼在 0013h。")
    assert len(got) == 1 and got[0].startswith("注意：上面的 0013h 請改用 0031h（公司確認）。"), got
    assert "上面的" not in notes("dev-com-en", 46, "| M2", "M2 報警碼在 0031h。")[0]
    assert notes("dev-com-zh", 13, "| 0013h", "It is at 0013h.", "en")[0].startswith("Note: use 0031h, not the 0013h above (confirmed by the company).")


def claim(doc, page, start, text):
    return {"text": text, "quote": next(x for p, _, x in mvp4.src_lines(doc) if p == page and x.startswith(start)), "cite": [doc, page, page]}


def test_every_notice_that_asks_for_an_engineer_still_does_when_the_answer_gives_both_values():
    asks = [e for e in mvp4.page_conflicts() if "工程人員" in e.get("notice", {}).get("zh", "")]
    assert len(asks) == 2  # M1 05-10, 05-11
    for e in asks:
        both = [claim(v.get("doc_id", e["doc_id"]), v["page"], f"| {e['field'][:5]}", f"{e['field'][:5]} 的範圍為 {v['shown']['zh']}。") for v in e["values"]]
        for lg, ask in (("zh", "請由工程人員確認"), ("en", "Have an engineer confirm")):
            assert mvp4.render(lg, both).count(ask) == 1


def test_the_other_value_is_given_when_the_answer_has_its_number_for_something_else():
    """EV 05-07: the user manual prints 3000, the communication manual 5000, which the over speed alarm 05-04 has as well."""
    stall = claim("ev-um", 52, "|05-07", "EV 參數 05-07 的預設值為 3000。")
    speed = claim("ev-com-en", 22, "| 05-04", "EV 參數 05-04 的過速 Alarm 預設值為 5000 r/min。")
    for kept in ([stall], [stall, speed], [speed, stall]):
        for kind in ("concise", "detailed"):
            got = mvp4.render("zh", kept, kind)
            assert got.count("注意：05-07 的預設值，") == 1 and "第 22 頁）寫為「5000」" in got, got


def test_an_answer_that_gives_both_values_still_names_the_other_place():
    regs = [claim("dev-com-en", 4, "| 03h", "Up to 16 registers."), claim("dev-com-zh", 4, "| 03h", "Up to 32 registers.")]
    assert "Note" in mvp4.render("en", regs)
    zh, en = claim("m1-um-zh", 4, "| 05-10", "中文版 05-10 的範圍為 1500～6300。"), claim("m1-um-en", 4, "| 05-10", "英文版 05-10 的範圍為 1,500–63,000。")
    for kind in ("concise", "detailed"):
        got = mvp4.render("zh", [zh, en], kind)
        assert got.count("注意") == 1 and "中文使用手冊第 4 頁為 1500 ~ 6300；英文使用手冊第 4 頁為 1,500 ~ 63,000" in got
        assert "Have an engineer confirm the upper limit before setting it." in mvp4.render("en", [zh, en], kind)
        assert "63,000" in mvp4.render("zh", [zh], kind)
    out = claim("dev-ss", 5, "100 mA max", "Y0 輸出為 25 mA max，使用外部電源時為 100 mA max。")
    assert "規格書第 1 頁" in mvp4.render("zh", [out])  # three prints: two numbers do not give them all


def test_the_highest_baud_rate_gets_no_notice_about_the_lowest():
    assert notes("ev-ss-zh", 3, "| 支援傳送速度", "RS-485 最高鮑率為 115200 bps。") == []


def test_an_answer_with_all_that_one_edition_lists_still_tells_what_the_other_lists():
    both = claim("ev-ss-en", 1, "| EVDR-K045CQ |", "EVDR-K045CQ 為 24 VDC／350 W 或 12 VDC／200 W。")
    assert "只列 24 VDC" in mvp4.render("zh", [both])
