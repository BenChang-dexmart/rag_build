"""corpus_v3/verify.py (decision 22 gates): regression on corpus_v2's reviewed dev, bvp, ev; planted errors; the new
rules (fig blocks C11/C12, raster second read, waivers, C10 header band, English token compare); build fig sidecar.
Needs the regression gates: .venv/bin/python corpus_v3/gen_gates.py dev bvp ev --docs-file corpus_v3/test/docs_v2.json
--out corpus_v3/test/gates --figs corpus_v3/test/figs   (ev reuses the ev-um docling cache when present).
Run: pytest test_verify_v3.py"""
import collections
import importlib.util
import json
import re
import shutil
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent
V3 = ROOT / "corpus_v3"
TEST = V3 / "test"
sys.path.insert(0, str(V3))


def load():
    spec = importlib.util.spec_from_file_location("verify", V3 / "verify.py")
    v = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(v)
    v.GATES, v.DOCS_BASE = TEST / "gates", TEST
    v.DOCS = json.loads((TEST / "docs_v2.json").read_text(encoding="utf-8"))["docs"]
    return v


V = load()
HAVE = lambda d: (TEST / "gates" / d / "figures.json").exists()

# Every regression failure must be one of these (doc, check, page or None, substring), each explained:
EXPLAINED = [
    # v2 sources write figures as bare `[圖]` lines; decision 22 wants fig blocks, so every v2 figure line is now
    # outside a block (C7), every gate figure lacks a block (C12), and the `圖` of those lines counts as a new char (C3)
    (None, "C7", None, "figure line outside a fig block"),
    (None, "C12", None, "has no fig block"),
    (None, "C3", None, "chars not on this PDF page outside figures: 圖"),
    # dev p1 model-code table: docling reads 3 columns, v2 (checked by hand) has 4
    ("dev", "C8", 1, "missing [3]"),
    # dev p2 note `(Ver:D 起，新增接地螺絲)` lies inside docling's interface-drawing box (v2: body, v3: figure text)
    ("dev", "C3", 2, "絲螺起"), ("dev", "C9", 2, "Ver:D"), ("dev", "C9", 2, "新增接地螺絲"),
    # bvp p3/p4: drawing labels printed in black next to the connector drawings: v2 hand boxes, v3 no box -> body
    ("bvp", "C3", 3, "chars missing"), ("bvp", "C3", 4, "chars missing"), ("bvp", "C4", 4, "missing from cleaned page"),
    # bvp p4 `外部24V` lies in docling's wiring-diagram box (v3 figure text, v2 body)
    ("bvp", "C9", 4, "24V"),
    # ev: 106 drawing labels that v2 excluded by hand boxes or colour runs lie outside every v3 figure box (docling
    # missed the drawing, the cluster had < 3 colour runs, or a docling text item excludes them) -> v3 asks for them
    # as body text (loud, never silent): C3 on these pages, C4 p54
    *[("ev", "C3", p, "chars missing") for p in (6, 8, 9, 11, 15, 20, 21, 22, 23, 24, 29, 33, 40, 41, 54, 57)],
    ("ev", "C4", 54, "missing from cleaned page"),
    # ev p3, p45: docling finds one more table than the reviewed R6 rebuild (p3 2.3 legend; p45 register halves)
    ("ev", "C8", 3, "lists 4 tables"), ("ev", "C8", 45, "lists 4 tables"),
]


def explained(doc, msg):
    return any((d in (None, doc)) and msg.startswith(c + " ") and s in msg
               and (p is None or re.match(rf"{c} p{p}\b", msg)) for d, c, p, s in EXPLAINED)


@pytest.mark.parametrize("doc", ["dev", "bvp", "ev"])
def test_regression_v2_sources(doc):
    if not HAVE(doc):
        pytest.skip(f"no regression gates for {doc}")
    fails, info = V.check_doc(doc)
    other = [f for f in fails if not explained(doc, f)]
    print(doc, collections.Counter(f.split()[0] for f in fails))
    assert not other, "\n".join(other)


def plant(tmp_path, edit):
    src = (ROOT / "corpus_v2/src/dev.md").read_text(encoding="utf-8")
    new = edit(src)
    assert new != src
    (tmp_path / "dev.md").write_text(new, encoding="utf-8")
    V.DOCS["dev"] = {**V.DOCS["dev"], "src": str(tmp_path / "dev.md")}
    try:
        return V.check_doc("dev")[0]
    finally:
        V.DOCS["dev"]["src"] = "../../corpus_v2/src/dev.md"


@pytest.mark.skipif(not HAVE("dev"), reason="no regression gates for dev")
def test_planted_table_cell(tmp_path):
    fails = plant(tmp_path, lambda s: s.replace("|④|最大電流|050 :|50A|", "|④|最大電流|050 :|57A|"))
    new = [f for f in fails if not explained("dev", f)]
    assert new and all(re.match(r"C\d+ p1: .*57", f) for f in new), new  # C9 '57A' (C4 lets table numbers come from p2)


@pytest.mark.skipif(not HAVE("dev"), reason="no regression gates for dev")
def test_planted_fig_block(tmp_path):
    block = ("<!-- fig doc_id=dev page=5 id=p5-f1 kind=wiring -->\n[圖] 連接圖\n\n| 項目 | 值 |\n|---|---|\n"
             "| Fuse | 40A |\n| MBRAKE | 98765 |\n<!-- /fig -->")
    fails = plant(tmp_path, lambda s: s.replace("## 連接圖\n[圖] 連接圖", "## 連接圖\n" + block))
    p5 = [f for f in fails if re.match(r"C\d+ p5\b", f)]
    assert p5 == ["C11 p5: number '98765' in fig block p5-f1 is not printed in that figure"], p5


@pytest.mark.skipif(not HAVE("dev"), reason="no regression gates for dev")
def test_fig_block_id_and_shape(tmp_path):
    bad = "<!-- fig doc_id=dev page=5 id=p5-f9 kind=wiring -->\n[圖] 連接圖\n<!-- /fig -->"
    fails = plant(tmp_path, lambda s: s.replace("[圖] 連接圖\n<!-- page 6 -->", bad + "\n<!-- page 6 -->"))
    assert any(f.startswith("C7 p5: fig block id p5-f9 is not a figure") for f in fails), fails
    assert any(f.startswith("C12 p5: figure p5-f1") for f in fails), fails
    fails = plant(tmp_path, lambda s: s.replace("[圖] 連接圖\n<!-- page 6 -->",
                                                "<!-- fig doc_id=dev page=5 id=p5-f1 kind=wiring -->\n[圖] 連接圖\n<!-- page 6 -->"))
    assert any("not closed" in f for f in fails), fails


def test_raster_second_read(tmp_path, monkeypatch):
    monkeypatch.setattr(V, "FIGS", tmp_path)
    fig = {"id": "p5-f1", "raster": True, "words": []}
    block = lambda vals: {"doc": "m1-ss", "page": 5, "id": "p5-f1", "kind": "dimension",
                          "lines": ["[圖] 安裝尺寸圖", "| 尺寸 | mm |", "|---|---|"] + [f"| A | {x} |" for x in vals]}
    run = lambda vals: (lambda out: (V.check_fig_block("m1-ss", 5, block(vals), {"p5-f1": fig}, "安裝尺寸圖", [], out), out)[1])([])
    assert run([]) == []  # caption only: no second read needed
    assert any("is missing" in f for f in run(["120.5", "8"]))
    (tmp_path / "m1-ss").mkdir()
    (tmp_path / "m1-ss" / "p5-f1.read2.json").write_text(json.dumps(["8", "120.5 mm"]), encoding="utf-8")
    assert run(["120.5", "8"]) == []
    assert any("differ from the second read" in f for f in run(["120.6", "8"]))


def test_vector_fig_tokens():
    def frag(x, *ts):  # one label printed as fragments 1 pt apart (fake spaces), at x
        out = []
        for t in ts:
            out.append([t, x, 100, x + 6, 106])
            x += 7
        return out
    fig = {"id": "p2-f1", "raster": False, "words": frag(0, "C", "N1") + frag(50, "20", ".", "4") + frag(100, "Pow", "er")
           + frag(150, "編碼器") + frag(200, "接線")}
    b = {"doc": "x", "page": 2, "id": "p2-f1", "kind": "wiring",
         "lines": ["[圖] 接線圖", "| Pin | 線色 |", "|---|---|", "| CN1 | 20.4 power 編碼器接線 |", "| CN2 | 99 範例 |"]}
    out = []
    V.check_fig_block("x", 2, b, {"p2-f1": fig}, "接線圖", [], out)
    assert sorted(out) == ["C11 p2: number '2' in fig block p2-f1 is not printed in that figure",
                           "C11 p2: number '99' in fig block p2-f1 is not printed in that figure",
                           "C11 p2: text '範例' in fig block p2-f1 is not printed in that figure",
                           "C11 p2: token 'CN2' in fig block p2-f1 is not printed in that figure"], out


@pytest.mark.skipif(not HAVE("dev"), reason="no regression gates for dev")
def test_fig_near_miss_values(tmp_path):
    """Review 🔴: a value that is only a piece of a printed one (72.5 of 172.5, pin 12 of `1 25`, CN1 of CN12)."""
    blk = lambda p, fid, rows: (f"<!-- fig doc_id=dev page={p} id={fid} kind=dimension -->\n[圖] x\n\n| a | b |\n|---|---|\n"
                                + "".join(f"| {r} | v |\n" for r in rows) + "<!-- /fig -->\n")
    fails = plant(tmp_path, lambda s: s.replace("<!-- page 7 -->", blk(6, "p6-f1", ["172.5", "±0.20", "72.5", "85.0", "0.6", "5118"])
                                                + "<!-- page 7 -->").replace("<!-- page 4 -->", blk(3, "p3-f1", ["2", "26", "61", "12", "22"]) + "<!-- page 4 -->"))
    c11 = sorted(re.findall(r"number '([^']+)'", " ".join(f for f in fails if f.startswith("C11"))))
    assert c11 == sorted(["72.5", "85.0", "0.6", "5118", "61", "12", "22"]), c11
    nums, toks, _ = V.fig_vocab([["CN12", 0, 0, 10, 5]])
    assert "cn1" not in toks and "cn12" in toks


def test_english_compare():
    pool = V.pools(V.clean("The commu-\nnication speed is conﬁgured by “SW1”.\nDIR-\nOUT"))
    for tok in ("communication", "configured", "Speed", "SW1", "DIR-OUT"):
        assert V.found(tok, pool), tok
    assert not V.found("communicator", pool)
    assert V.clean("①℃ﬂ") == "①℃fl"  # no blanket NFKC


def test_c10_header_band():
    """ELV p34: a vertical label printed as single characters (資/料) matches the header cell 資料 of another column."""
    t = ["|項目|說明|資料|", "|---|---|---|", "|ID|站號|01h|", "|FC|功能碼|03h|", "|資料|寄存器數 (上位) 的說明 文字|01h|"]
    w = lambda s, x, y: (s, x, y, x + 20, y + 8)
    words = [w("項目", 50, 598), w("說明", 150, 598), w("資料", 455, 598), w("ID", 50, 620), w("站號", 150, 620),
             w("01h", 455, 620), w("FC", 50, 640), w("功能碼", 150, 640), w("03h", 455, 640), w("資", 50, 660),
             w("料", 50, 670), w("寄存器數", 150, 660), w("01h", 455, 660)]
    assert V.c10_table(t, words) == []
    swapped = t[:3] + ["|03h|功能碼|FC|"] + t[4:]
    assert any("printed under column" in b for b in V.c10_table(swapped, words))


def test_waivers(tmp_path, monkeypatch):
    monkeypatch.setattr(V, "WAIVERS", tmp_path)
    (tmp_path / "d.json").write_text(json.dumps([{"check": "C3", "page": 2, "match": "chars missing", "reason": "r"}]),
                                     encoding="utf-8")
    real, waived = V.apply_waivers("d", ["C3 p2: 3 chars missing: abc", "C3 p12: 1 chars missing: x", "C4 p2: chars missing"])
    assert real == ["C3 p12: 1 chars missing: x", "C4 p2: chars missing"] and len(waived) == 1


def test_build_fig_sidecar(tmp_path, monkeypatch):
    spec = importlib.util.spec_from_file_location("build3", V3 / "build.py")
    b = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(b)
    monkeypatch.setattr(b, "HERE", tmp_path)
    (tmp_path / "src").mkdir()
    src = tmp_path / "src" / "x.md"
    src.write_text("<!-- page 1 -->\n## A\ntext\n\n<!-- fig doc_id=x page=1 id=p1-f1 kind=dimension -->\n[圖] 尺寸圖\n"
                   "| a | b |\n|---|---|\n| 1 | 2 |\n<!-- /fig -->\n\nafter\n", encoding="utf-8")
    b.build(src)
    md = (tmp_path / "x.md").read_text(encoding="utf-8").split("\n")
    figs = json.loads((tmp_path / "x.md.figs.json").read_text(encoding="utf-8"))["figures"]
    assert "<!--" not in "\n".join(md)
    s, e = figs[0]["lines"]
    assert md[s - 1] == "[圖] 尺寸圖" and md[e - 1] == "| 1 | 2 |" and figs[0]["image"] == "figs/x/p1-f1.png"


def test_c13_clean_planted():
    # Data-Fix-1 DA-01 / DA-06: a value split by a space, raw layout text, a cell continued as a paragraph
    fails = V.check_clean(5, ["| 02-12 | 偏移速度 | 8 5 | C |", "Model      Rated      Current"], [])
    assert any("value split by a space: '8 5'" in f for f in fails), fails
    assert any("raw layout text" in f for f in fails), fails
    page = ["bit0=X1, bit1=X2", "1 = ON", "", "| Register Hex | Field name |", "|---|---|", "| 0001h | IO |"]
    fails = V.check_clean(15, page, ["| 0001h | IO |"])
    assert [f for f in fails if "continued from p14" in f] == [
        "C13 p15: cell text continued from p14 written as a paragraph: 'bit0=X1, bit1=X2'",
        "C13 p15: cell text continued from p14 written as a paragraph: '1 = ON'"], fails
    assert V.check_clean(15, page[3:], ["| 0001h | IO |"]) == []  # moved into the table: clean
    assert V.check_clean(5, ["| 02-12 | 85 | S/D/P | 4601h |", "Please check the wiring."], []) == []


def test_c14_pairs_planted(monkeypatch):
    # Data-Fix-1 DA-02 / DA-21: a correction made in one language only, a default that differs between manuals
    sys.path.insert(0, str(ROOT))
    import lookup_v3
    head = ["ID", "Name", "EEP", "RAM", "Description", "Default"]
    row = lambda doc, cells, page=22: {"doc_id": doc, "page": page, "kind": "table", "cont": False, "header": head,
                                       "key": [cells[0]], "row": cells}
    recs = [row("dev-com-zh", ["01-30", "M2", "011Dh", "3D1Dh[原印 3D1Ch，依 RAM = EEP + 3C00h 修正]", "…", "0"]),
            row("dev-com-en", ["01-30", "M2", "011Dh", "3D1Ch", "…", "0"]),
            row("dev-um-en", ["06-16", "Input logic", "060Fh", "420Fh", "…", "65535"], 11),
            row("dev-com-en", ["06-16", "Input logic", "060Fh", "420Fh", "…", "64767"], 27)]
    monkeypatch.setattr(lookup_v3, "build", lambda: recs)
    fails = V.check_pairs()
    assert any("register addresses differ" in f and "01-30" in f for f in fails), fails
    assert any("corrects 3D1Ch" in f for f in fails), fails
    assert any("06-16 default 65535 vs 64767" in f for f in fails), fails
    recs[1]["row"][3] = "3D1Dh[原印 3D1Ch，依 RAM = EEP + 3C00h 修正]"
    recs[3]["row"][5] = "64767[手冊不一致：使用手冊 65535，通訊手冊 64767]"
    assert V.check_pairs() == []
