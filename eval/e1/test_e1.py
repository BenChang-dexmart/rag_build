import re

import pytest

from eval.e1 import measure as m


def test_off(monkeypatch):
    monkeypatch.delenv("DEXRAG_EVCTX", raising=False)
    with m.lookup_context():
        assert all(m.digest(i) == r["prompt_sha256"] for i, r in m.matrix.items())


@pytest.mark.parametrize("target", ["dn-031", "dd-026", "dd-027", "p57p54", "reserved96"])
def test_target(monkeypatch, target):
    monkeypatch.setenv("DEXRAG_EVCTX", "1")
    assert m.targets()[target]


def test_number(monkeypatch):
    monkeypatch.setenv("DEXRAG_EVCTX", "1")
    assert not re.match(r"\[1\] ", m.mvp4.shown_text("[1] note"))


def test_display_only(monkeypatch):
    c = dict(title="Manual", section_title="Section", section_path=["Parent", "Section"],
             pages=[1], doc_id="test", text="[圖] title\nvalue\n\nplain")
    monkeypatch.setenv("DEXRAG_EVCTX", "0")
    budget = m.mvp4.block(0, c)
    monkeypatch.setenv("DEXRAG_EVCTX", "1")
    assert m.mvp4.block(0, c) == budget
    assert "value\n【圖片結束】\n\nplain" in m.mvp4.block(1, c)
    assert "截圖上的值是畫面顯示，不是規格、預設或建議值" in m.mvp4.messages("?", [c])[0]["content"]


def test_headers(monkeypatch):
    monkeypatch.setenv("DEXRAG_EVCTX", "1")
    for h in ("| A | B |", "| A |  |"):
        table = h + "\n|---|---|\n| a | b |"
        assert m.mvp4.shown_text(table) == table
    table = "|  |  |  |\n|---|---|---|\n| X | Bit 1 | Bit 0 |\n| X | a | b |"
    assert m.mvp4.shown_text(table).endswith("Bit 1=a；Bit 0=b")


def passage(doc, section):
    return next(c for k,c in m.chunks.items() if k.startswith(doc + ":") and f":{section}:" in k)


def test_list_quote(monkeypatch):
    monkeypatch.setenv("DEXRAG_EVCTX", "1")
    claim = dict(passage=1, text="START/STOP (FWD)", quote="〔1〕 START/STOP (FWD)")
    assert not isinstance(m.mvp4.check(claim, [passage("dev-um-zh", "s020")], "FWD", route="fact"), str)


@pytest.mark.parametrize("section", range(43, 49))
def test_tpdo(monkeypatch, section):
    monkeypatch.setenv("DEXRAG_EVCTX", "1")
    assert "Data (" not in m.mvp4.block(1, passage("canopen-en", f"s{section:03}"))


def test_siblings(monkeypatch):
    monkeypatch.setenv("DEXRAG_EVCTX", "1")
    header = m.mvp4.block(1, passage("ev-um", "s020")).splitlines()[0]
    assert "[1] FWD" not in header and "[5] FREE" in header


@pytest.mark.parametrize("doc,section", [("canopen-en", "s049"), ("canopen-zh", "s051")])
def test_switch(monkeypatch, doc, section):
    claim = dict(passage=1, text="DEV ReV D+ 的 ID2 (SW2-2) 為 Off、ID1 (SW2-1) 為 On 時，Node ID 為 3",
                 quote="| DEV ReV D+ | Off | On | 3 | 4 |")
    for flag in ("0", "1"):
        monkeypatch.setenv("DEXRAG_EVCTX", flag)
        result = m.mvp4.check(claim.copy(), [passage(doc, section)], "Node ID", route="fact")
        if flag == "0":
            off = result
        else:
            assert result == off


@pytest.mark.parametrize("key,claim", list(m.switch_cases()))
def test_wrong_switch(monkeypatch, key, claim):
    monkeypatch.setenv("DEXRAG_EVCTX", "1")
    result = m.mvp4.check(claim.copy(), [m.chunks[key]], "Node ID", route="fact")
    assert isinstance(result, str) and result.startswith("numbers not in quote")
