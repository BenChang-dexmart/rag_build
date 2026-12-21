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


def line(doc, page, start):
    return next(raw for p, _, raw in mvp4.src_lines(doc) if p == page and raw.startswith(start))


def notes(doc, page, start, text, lg="zh"):
    return [n for _, n in mvp4.claim_notices(lg, {"text": text, "quote": line(doc, page, start), "cite": [doc, page, page]})]


def test_a_corrected_value_says_what_the_page_prints_and_why():
    got = notes("m1-ss", 1, "| 工作溫度", "M1 的工作溫度為 0 ~ 40 ℃。")
    assert len(got) == 1 and "「-20 ~ 45 ℃」" in got[0] and "第 5 頁" in got[0]
    got = notes("dev-um-en", 3, "| ③", "The supply voltage is 24~70VDC.", "en")
    assert len(got) == 1 and '"20~70VDC"' in got[0] and "DEV" in got[0] and not re.search(r"[一-鿿]", got[0])


def test_the_other_place_is_given_from_the_side_that_was_not_corrected():
    got = notes("m1-ss", 5, "| 工作環境溫度", "工作環境溫度為 0℃ ~ 40℃。")
    assert got == [f"注意：M1 的工作溫度，手冊另一處（{mvp4.titles()['m1-ss']}，第 1 頁）寫為「-20 ~ 45 ℃」。"]
    got = notes("dev-ss", 1, "|動力電源", "動力電源為 24VDC ~ 70VDC。")
    assert len(got) == 1 and "「20~70VDC」" in got[0] and mvp4.titles()["dev-um-zh"] in got[0]


def test_another_manual_of_the_series_is_given():
    got = notes("ev-com-en", 22, "| 05-07", "05-07 的預設值為 5000。")
    assert len(got) == 1 and "「3000」" in got[0] and f"{mvp4.titles()['ev-um']}，第 52 頁" in got[0]
    got = notes("ev-um", 52, "|05-07", "05-07 的預設值為 3000。")
    assert len(got) == 1 and "「5000」" in got[0] and mvp4.titles()["ev-com-en"] in got[0]


def test_the_newer_edition_gives_the_older_ones_value():
    got = notes("dev-com-en", 46, "| M2", "The M2 alarm code is at 0031h.")
    assert any("0013h" in n for n in got)
    got = notes("m1-um-en", 4, "| 05-10", "05-10 can be set from 1,500 to 63,000.")
    assert len(got) == 1 and "6300" in got[0] and "較舊（中文版）" in got[0]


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
    ("ev-um", 51, "|02-03", "02-03 的預設值為 0。"),  # p. 3: the factory default changed with version C.02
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
                if not any(w in m[1] for w in WORDING) and (doc, page) not in CUT:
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
    assert seen == 57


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
    assert all(len(f) == 1 for f in families)  # one series per entry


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
    assert rows and all(r["kind"] == "中英版不一致" for r in rows)
    for r in rows:
        assert any(p == r["page"] and f"[中英版不一致：{r['note']}]" in raw for p, _, raw in mvp4.src_lines(r["doc"])), r["row"]


@pytest.mark.parametrize("doc,page,start,text,others,shown", [
    ("ev-ss-zh", 8, "| 輸出 | 12", "馬達 CW 轉時 DIR-OUT 為 ON。", ["ev-ss-en 13", "ev-um 14"], "CW 為 OFF、CCW 為 ON"),
    ("ev-ss-en", 13, "| 12 | DIR-OUT", "DIR-OUT 在 CW 時為 OFF。", ["ev-ss-zh 8"], "CW 為 ON、CCW 為 OFF"),
    ("ev-um", 14, "C.02 當馬達轉向為 CW", "CW 時 DIR-OUT 輸出 OFF。", ["ev-ss-zh 8"], "CW 為 ON、CCW 為 OFF"),
    ("ev-um", 14, "馬達轉向為 CCW", "CCW 時 DIR-OUT 輸出 ON。", ["ev-ss-zh 8"], "CW 為 ON、CCW 為 OFF"),
    ("ev-ss-en", 1, "| EVDR-K045CQ |", "EVDR-K045CQ 為 12 VDC、200 W。", ["ev-ss-zh 1、2", "ev-um 3"], "只列 24 VDC"),
    ("ev-ss-zh", 2, "| 電源輸入 | DC BUS 低電壓下限", "K 型的低電壓下限為 18 VDC。", ["ev-ss-en 2"], "12 V 時為 8 VDC"),
    ("ev-ss-zh", 9, "預設轉速調整方式", "預設以外部類比 A1 調速。", ["ev-ss-en 13"], "C.02 版以前"),
    ("ev-ss-en", 13, "| Internal Potentiometer VR", "預設為內部電位器 VR。", ["ev-ss-zh 1、2、9", "ev-ss-en 4", "ev-um 3"], "C.02 版起為外部類比 A1"),
    ("dev-ss", 1, "|輸出規格", "外部電源為 5 ~ 60VDC 25mA。", ["dev-um-zh 11", "dev-um-en 10", "dev-ss 5"], "Y0、Y1 為 25 mA max，使用外部電源時 100 mA max；YH0～YH3 為 25 mA max"),
    ("dev-um-en", 9, "External 5 to 60VDC 100mA", "The external supply gives 100 mA.", ["dev-um-en 10", "dev-ss 5", "dev-um-zh 11"], "Y0、Y1 為 25 mA max，使用外部電源時 100 mA max；YH0～YH3 為 25 mA max"),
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


def test_the_number_and_the_addresses_of_one_row_are_one_sentence():
    got = notes("dev-com-en", 20, "| 04-09", "M1 減速時間為 04-09 ~ 04-12，EEP 0408h ~ 040Bh，RAM 4008h ~ 400Bh。")
    assert len(got) == 1 and got[0].count("注意") == 1
    assert "「04-05 ~ 04-08」、「0404h ~ 0407h」、「4004h ~ 4007h」" in got[0] and "「04-09 ~ 04-12」、「0408h ~ 040Bh」、「4008h ~ 400Bh」" in got[0]
    got = notes("dev-com-en", 20, "| 04-09", "It is 04-09 to 04-12, EEP 0408h ~ 040Bh.", "en")
    assert len(got) == 1 and '"04-05 ~ 04-08", "0404h ~ 0407h"' in got[0] and "4004h" not in got[0]


def many():
    at = [("dev-um-en", 3, "| ③", "The supply voltage is 24~70VDC."), ("ev-ss-zh", 3, "| 支援傳送速度", "支援 19200、38400、57600、115200 bps。"),
          ("m1-ss", 1, "| 工作溫度", "M1 的工作溫度為 0 ~ 40 ℃。"), ("ev-com-en", 22, "| 05-07", "05-07 的預設值為 5000。"),
          ("dev-com-en", 46, "| M2", "The M2 alarm code is at 0031h.")]
    return [{"text": t, "quote": line(d, p, s), "cite": [d, p, p]} for d, p, s, t in at]


@pytest.mark.parametrize("lg,kind", [("zh", "concise"), ("zh", "detailed"), ("en", "detailed")])
def test_a_long_reply_says_how_many_are_left_and_where_they_are(lg, kind):
    reply = mvp4.render(lg, many(), kind)
    last = reply.split("\n")[-1]
    assert sum(("注意：" if lg == "zh" else "Note: ") in x for x in reply.split("\n")) == mvp4.TWO_VALUES_MAX + 1
    assert ("另有 2 項" if lg == "zh" else "2 more items") in last
    for doc, page in (("ev-com-en", 22), ("ev-um", 52), ("dev-com-en", 46), ("dev-com-zh", 45)):
        assert mvp4.where(lg, doc, page, page) in last, last
    assert "另有" not in mvp4.render("zh", many()[:3])


def test_a_safety_notice_is_never_left_out():
    flagged = {"text": "R+ 接大於 5 ohm、40W 的電阻。", "quote": "R+ | Connect to a resistor more than 5 ohm, 40W", "cite": ["dev-um-en", 8, 8]}
    alone = [n for _, n in mvp4.claim_notices("zh", flagged) if not isinstance(n, mvp4.TwoValues)]
    assert alone and all(n in mvp4.render("zh", [*many(), flagged]) for n in alone)


def test_the_output_current_is_told_by_condition_not_as_two_values():
    for at in (("dev-ss", 1, "|輸出規格", "外部電源為 5 ~ 60VDC 25mA。"), ("dev-um-zh", 10, "外部限流電阻時", "可使用外部 100 mA。")):
        got = notes(*at)
        assert len(got) == 1 and "寫為" not in got[0] and "第 11 頁" in got[0], got
