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
    ("ev-ss-zh", 1, "| EVDR-K045CQ |", "EVDR-K045CQ 為 24 VDC、350 W。", "12 VDC, 200 W")])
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
    ("bvp-ss-zh", 1, "| 工作溫度", "BVP 的工作溫度為 -20 ~ 45 ℃。"),
    ("lc1-ss", 1, "| 工作溫度", "LC1 的工作溫度為 0 ~ 40 ℃。")])
def test_no_notice_when_the_claim_is_about_something_else(doc, page, start, text):
    assert notes(doc, page, start, text) == []


def corrected():
    for doc in sorted(mvp4.titles()):
        for page, _, raw in mvp4.src_lines(doc):
            for m in ORIG.finditer(raw):
                if not any(w in m[1] for w in WORDING):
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
    assert seen == 63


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
