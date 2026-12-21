"""Item 丁: the candidate list, the data file's format and the notice it adds. The entries are made up from ev-um 04-01,
whose range starts at 1 on page 28 and at 2 on page 48; whether it is a misprint is for the two readers."""
import json
import re

import pytest

import lookup_v3
import mvp4
from eval.fixround import conflicts

ENTRY = {"doc_id": "ev-um", "parameter": "04-01", "field": "設定範圍",
         "values": [{"page": 28, "value": "1 ~ 100 (1=0.1 s)"}, {"page": 48, "value": "2 ~ 100 (1=0.1 s)"}]}


def claim(page, text, parameter="04-01", doc="ev-um", cite=None):
    quote = next(raw for p, _, raw in mvp4.src_lines(doc) if p == page and raw.startswith(f"|{parameter}"))
    return {"text": text, "quote": quote, "cite": [doc, *(cite or (page, page))]}


@pytest.fixture
def listed(monkeypatch):
    monkeypatch.setattr(mvp4, "page_conflicts", lambda: [ENTRY])


def test_the_candidates_hold_the_known_pair_and_no_difference_of_spacing():
    rows = conflicts.candidates()
    assert ENTRY in rows and conflicts.wrong(rows) == []
    assert len({(r["doc_id"], r["parameter"], r["field"]) for r in rows}) == len(rows)
    assert conflicts.same("0~1,000") == conflicts.same("0 ～ 1000") != conflicts.same("0 ~ 10000")


@pytest.mark.parametrize("header,want", [("設定範圍", "設定範圍"), ("範圍[單位]", "設定範圍"), ("Scope [Unit]", "設定範圍"), ("初始值", "預設值"),
                                         ("Def.", "預設值"), ("建議設定", None), ("設定值", None), ("類比輸入範圍", None)])
def test_a_column_is_known_by_its_header_alone(header, want):
    assert conflicts.field(header) == want


@pytest.mark.parametrize("page,other", [(48, 28), (28, 48)])
def test_the_notice_gives_the_other_pages_value(listed, page, other):
    value = next(v["value"] for v in ENTRY["values"] if v["page"] == other)
    text = f"04-01 可設 {2 if page == 48 else 1} ~ 100。"
    reply = mvp4.render("zh", [claim(page, text)])
    assert reply.split("\n") == [f"{text}（{mvp4.where('zh', 'ev-um', page, page)}）",
                                 f"注意：04-01 的設定範圍，手冊另一處（{mvp4.titles()['ev-um']}，第 {other} 頁）寫為「{value}」。"]
    assert mvp4.render("en", [claim(page, "04-01 accepts up to 100.")]).split("\n")[1] == \
        f'Note: for the setting range of 04-01, another place in the manuals ({mvp4.titles()["ev-um"]}, p. {other}) gives "{value}".'


def test_every_other_value_is_given_and_pages_with_one_value_are_joined(monkeypatch):
    entry = ENTRY | {"values": [*ENTRY["values"], {"page": 60, "value": "3 ~ 100"}, {"page": 71, "value": "1 ~ 100 (1=0.1 s)"}]}
    monkeypatch.setattr(mvp4, "page_conflicts", lambda: [entry])
    cl = claim(48, "04-01 可設 2 ~ 100。")
    title = mvp4.titles()["ev-um"]
    assert mvp4.render("zh", [cl]).split("\n")[1] == \
        f"注意：04-01 的設定範圍，手冊另一處（{title}，第 28、71 頁）寫為「1 ~ 100 (1=0.1 s)」，手冊另一處（{title}，第 60 頁）寫為「3 ~ 100」。"
    assert mvp4.render("en", [cl]).split("\n")[1] == \
        (f'Note: for the setting range of 04-01, another place in the manuals ({title}, p. 28, 71) gives "1 ~ 100 (1=0.1 s)", '
         f'another place in the manuals ({title}, p. 60) gives "3 ~ 100".')


def given_alone(entry, place, val):
    """Whether a page other than the claim's gives this value alone: a page that also prints the claim's own value has none to add."""
    pages = {}
    for v in entry["values"]:
        pages.setdefault((v.get("doc_id", entry["doc_id"]), v["page"]), set()).add(mvp4.conflict_value(entry, v))
    return any(vals == {val} for at, vals in pages.items() if at != place)


def shipped_notes(lg, entry):
    """The notices of a shipped entry, from a claim on each of its lines that states the line's value."""
    out, field = [], entry["field"] if lg == "zh" else mvp4.CONFLICT_FIELD.get(entry["field"], entry["field"])
    for v in entry["values"]:
        doc = v.get("doc_id", entry["doc_id"])
        for p, _, raw in mvp4.src_lines(doc):
            row = (raw.startswith("|") and entry["parameter"] in lookup_v3.keys(lookup_v3.cells(raw)[0]) if mvp4.is_parameter(entry)
                   else mvp4.stands_in(entry, v, raw))
            if p == v["page"] and row:
                shown = v.get("shown", "")
                item = f"{entry['parameter']} {entry['field']}"  # alone too: a value that names its version gets no notice
                texts = (f"{item} {v['value']} {shown['zh'] if isinstance(shown, dict) else shown}", item)
                got = [mvp4.conflict_notes(lg, {"text": t, "quote": raw, "cite": [doc, p, p]}) for t in texts]
                out += [((doc, p), n) for n in got[0] or got[1] if (n == entry["notice"][lg] if "notice" in entry else n == mvp4.adopt_note(lg, entry) if "adopt" in entry else entry["parameter"] in n and field in n)]
    return out


@pytest.mark.parametrize("lg", ["zh", "en"])
def test_no_shipped_notice_shows_a_tag_and_every_part_of_a_value_is_kept_apart(lg):
    entries, broken = mvp4.page_conflicts(), 0
    for e in entries:
        notes = shipped_notes(lg, e)
        assert notes, e
        for place, note in notes:
            assert not re.search(r"<[^>]*>", note), note
            if "notice" in e or "adopt" in e:
                continue  # its own sentence: the pages are in it
            own = {mvp4.conflict_value(e, v) for v in e["values"] if (v.get("doc_id", e["doc_id"]), v["page"]) == place}
            for val in {mvp4.conflict_value(e, v) for v in e["values"]} - own:
                same = [v.get("shown", v["value"]) for v in e["values"] if mvp4.conflict_value(e, v) == val and not v.get("quiet")]
                shown = [x[lg] if isinstance(x, dict) else (f"「{x}」" if lg == "zh" else f'"{x}"') for x in (y if isinstance(y, dict) else " ".join(re.split(r"<br\s*/?>", y)) for y in same)]
                assert any(x in note for x in shown) or not shown or not given_alone(e, place, val), (e, note)
        broken += any("<br" in v["value"] and "shown" not in v for v in e["values"])
    assert broken == 1


def test_the_notice_is_printed_once(listed):
    two = [claim(48, "04-01 可設 2 ~ 100。"), claim(48, "04-01 最大為 100。")]
    assert mvp4.render("zh", two).count("手冊另一處") == 1


def test_the_page_is_the_rows_own_not_the_passages(listed):
    assert "第 28 頁）寫為" in mvp4.render("zh", [claim(48, "04-01 可設 2 ~ 100。", cite=(47, 49))])


def test_no_notice_for_another_parameter_or_a_claim_without_the_value(listed):
    other = next(raw.split("|")[1] for p, _, raw in mvp4.src_lines("ev-um") if p == 48 and raw.startswith("|04-") and "|04-01" not in raw)
    for cl in (claim(48, "04-01 用來設定時間。"), claim(48, "可設 2 ~ 100。", other)):
        assert "手冊另一處" not in mvp4.render("zh", [cl])


def test_the_shipped_file_is_readable_and_every_value_is_on_its_page():
    rows = json.loads((conflicts.ROOT / "corpus_v3/page_conflicts.json").read_text("utf-8"))["conflicts"]
    assert mvp4.page_conflicts() == rows and conflicts.wrong(rows) == []


def test_a_value_on_the_wrong_page_is_refused():
    moved = ENTRY | {"values": [{"page": 27, "value": "1 ~ 100 (1=0.1 s)"}, ENTRY["values"][1]]}
    assert conflicts.wrong([moved]) == ["ev-um 04-01 設定範圍: not printed on page 27"]
    assert conflicts.wrong([ENTRY | {"values": ENTRY["values"][:1]}])


def test_the_file_travels_with_the_engine():
    from eval.flow1 import matrix
    assert "corpus_v3/page_conflicts.json" in matrix.ENGINE_FILES
