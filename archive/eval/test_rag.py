"""Ingestion invariants for Milestone 1. Run: pytest test_rag.py

Unit tests use small synthetic inputs; corpus tests run the real manifest
into a temp dir once per session.
"""
import filecmp
import json
import sys
from pathlib import Path

import importlib.util
import pytest

import ingest
from ingest import HARD_LIMIT, SOFT_LIMIT, Block, ManifestError, chunk_blocks, clean_lines, parse_blocks, parse_sections, split_oversized

HERE = Path(__file__).parent


@pytest.fixture(autouse=True)
def _no_gate_fit(tmp_path, monkeypatch):
    """A committed, adopted eval/results/Gate_fit.json adds `gate` to every retrieve() result; Gate tests set their own."""
    import retrieve
    monkeypatch.setattr(retrieve, "GATE_FIT", tmp_path / "no_Gate_fit.json")
    monkeypatch.setattr(retrieve, "GATE_ADOPTED", False)  # tests that need the adopted behaviour set it


@pytest.fixture
def fake_rerank(monkeypatch):
    """DEFAULT_RERANK is on, so a default retrieve() would read the real score store or load the GPU model: use a deterministic stand-in scorer."""
    import zlib
    import retrieve
    monkeypatch.setattr(retrieve, "_rr_scorer", lambda model: (lambda q, cs: [(zlib.crc32(c["chunk_id"].encode()) % 1000) / 100 - 5 for c in cs]))


# ------------------------------------------------------------------ cleaning
def test_cleaning_preserves_technical_values():
    lines = ["15A", "45A", "24VDC", "CANopen", "3009h", "E07", "UVW", "<!-- image -->", "| a | b |", "-", "0x706"]
    stats = {}
    out = clean_lines(lines, [], stats)
    for v in ("15A", "45A", "24VDC", "CANopen", "3009h", "E07", "UVW", "-", "0x706", "| a | b |"):
        assert v in out
    assert "<!-- image -->" not in out
    assert stats == {"dropped_placeholder": 1}


def test_repeated_heading_keeps_first_occurrence():
    lines = ["## Drive", "text", "## Drive", "more", "## Drive", "## Other"]
    stats = {}
    out = clean_lines(lines, ["## Drive"], stats)
    assert out == ["## Drive", "text", "more", "## Other"]
    assert stats["dropped_repeated_heading"] == 2


def test_toc_rows_only_with_dot_leaders():
    lines = ["| Product Summary ........ 3 |", "| Rated Torque [N.m] | 5 |", "| x ... y |"]
    out = clean_lines(lines, [], {})
    assert out == ["| Rated Torque [N.m] | 5 |", "| x ... y |"]


# ------------------------------------------------------------------- blocks
def test_blocks_separate_paragraphs_and_tables():
    blocks = parse_blocks(["p1 line1", "p1 line2", "", "| h | v |", "|---|---|", "| a | 1 |", "p2"], 3)
    assert [(b.block_id, b.kind) for b in blocks] == [
        ("s003:b000", "paragraph"), ("s003:b001", "table"), ("s003:b002", "paragraph")]
    assert blocks[1].text == "| h | v |\n|---|---|\n| a | 1 |"


def table(rows: int, width: int = 20) -> Block:
    lines = ["| key | value |", "|---|---|"] + [f"| r{i:03d} | {'x' * width} |" for i in range(rows)]
    return Block("s001:b002", "table", "\n".join(lines))


def test_small_table_stays_atomic():
    t = table(5)
    assert split_oversized(t, HARD_LIMIT) == [t]
    chunks = chunk_blocks([t], ["## Spec"])
    assert len(chunks) == 1 and chunks[0]["text"].endswith(t.text)


def test_oversized_table_splits_by_rows_with_header_and_lineage():
    t = table(200)  # ~6400 chars
    parts = split_oversized(t, 1000)
    assert len(parts) > 1
    rows = []
    for i, p in enumerate(parts):
        assert p.block_id == f"s001:b002:p{i:03d}"
        assert p.parent_block_id == "s001:b002"
        assert p.kind == "table"
        lines = p.text.split("\n")
        assert lines[:2] == ["| key | value |", "|---|---|"]
        assert len(p.text) <= 1000
        rows.extend(lines[2:])
    assert rows == t.text.split("\n")[2:]  # every row survives, in order, once


def test_oversized_single_row_falls_back_to_marked_overflow():
    huge = "| k | " + "y" * 2000 + " |"
    t = Block("s002:b000", "table", "\n".join(["| k | v |", "|---|---|", "| a | 1 |", huge, "| b | 2 |"]))
    parts = split_oversized(t, 800)
    kinds = [p.kind for p in parts]
    assert "table_overflow" in kinds and "table" in kinds
    joined = "".join(p.text.split("\n", 2)[2] for p in parts if p.kind == "table_overflow")
    assert joined == huge  # windows concatenate back to the exact row
    assert all(p.parent_block_id == "s002:b000" for p in parts)
    assert all(len(p.text) <= 800 for p in parts)


def test_oversized_paragraph_split_and_lineage():
    para = Block("s000:b000", "paragraph", "\n".join(f"line {i} " + "z" * 50 for i in range(100)))
    parts = split_oversized(para, 500)
    assert all(p.parent_block_id == "s000:b000" and len(p.text) <= 500 for p in parts)
    assert "\n".join(p.text for p in parts) == para.text


# ------------------------------------------------------------------ chunking
def test_chunk_hard_limit_with_heading_and_overlap():
    blocks = [Block(f"s000:b{i:03d}", "paragraph", "w" * 1400) for i in range(4)]
    blocks.append(Block("s000:b004", "paragraph", "q" * (HARD_LIMIT + 500)))
    chunks = chunk_blocks(blocks, ["## " + "Heading " * 10])
    assert all(len(c["text"]) <= HARD_LIMIT for c in chunks)
    covered = {bl["parent_block_id"] or bl["block_id"] for c in chunks for bl in c["block_lineage"]}
    assert covered == {b.block_id for b in blocks}
    big = [c for c in chunks if "s000:b004" in c["source_block_ids"]]
    assert big and all(c["overlap_block_id"] is None for c in big)  # no overlap when it would not fit


def test_overlap_is_previous_last_block():
    blocks = [Block(f"s000:b{i:03d}", "paragraph", "a" * 400) for i in range(6)]
    chunks = chunk_blocks(blocks, ["## H"], soft=SOFT_LIMIT)
    assert len(chunks) >= 2
    assert chunks[1]["overlap_block_id"] == chunks[0]["block_ids"][-1]
    assert chunks[1]["text"].count("a" * 400) == len(chunks[1]["block_ids"]) + 1


# ------------------------------------------------------------------ manifest
def write_manifest(tmp: Path, docs: list[dict]) -> Path:
    m = tmp / "corpus.json"
    m.write_text(json.dumps({"documents": docs}, ensure_ascii=False), encoding="utf-8")
    return m


def doc(doc_id: str, md: str, **kw) -> dict:
    d = {"doc_id": doc_id, "version": "v1", "is_current": True, "enabled": True, "title": doc_id,
         "format": "docling", "markdown": md, "repeated_headings": []}
    d.update(kw)
    return d


def test_manifest_fails_fast(tmp_path):
    (tmp_path / "a.md").write_text("## A\n\ntext\n", encoding="utf-8")
    cases = [
        ([doc("a", "missing.md")], "not found"),
        ([doc("a", "none-*.md")], "no markdown sources"),
        ([doc("a", "a.md", format="pdf")], "unsupported format"),
        ([doc("a", "a.md"), doc("a", "a.md", version="v2")], "more than one active"),
        ([doc("a", "a.md"), doc("a", "a.md")], "duplicate revision"),
        ([doc("a", "a.md"), doc("b", "a.md")], "already used by"),
        ([doc("a", "a.md", title="")], "missing required"),
    ]
    for docs, msg in cases:
        with pytest.raises(ManifestError, match=msg):
            ingest.ingest(write_manifest(tmp_path, docs), tmp_path / "out")
    with pytest.raises(ManifestError, match="must be a list"):
        m = tmp_path / "bad.json"
        m.write_text('{"documents": {}}', encoding="utf-8")
        ingest.ingest(m, tmp_path / "out")


def test_disabled_revision_skipped_and_duplicates_kept(tmp_path):
    same = "## Spec\n\n| k | v |\n|---|---|\n| torque | 5 |\n"
    (tmp_path / "a.md").write_text(same, encoding="utf-8")
    (tmp_path / "b.md").write_text(same, encoding="utf-8")
    m = write_manifest(tmp_path, [doc("a", "a.md"), doc("b", "b.md"), doc("c", "nope.md", enabled=False)])
    rep = ingest.ingest(m, tmp_path / "out")
    rows = [json.loads(l) for l in (tmp_path / "out/chunks.jsonl").read_text(encoding="utf-8").splitlines()]
    assert {r["doc_id"] for r in rows} == {"a", "b"}  # identical text across docs both kept
    assert any("same sha256" in w for w in rep["warnings"])
    assert not any("duplicate content" in w for w in rep["warnings"])  # dedup only within a revision


# -------------------------------------------------------------- real corpus
@pytest.fixture(scope="session")
def corpus(tmp_path_factory):
    out = tmp_path_factory.mktemp("index")
    rep = ingest.ingest(HERE / "corpus.json", out)
    chunks = [json.loads(l) for l in (out / "chunks.jsonl").read_text(encoding="utf-8").splitlines()]
    blocks = [json.loads(l) for l in (out / "blocks.jsonl").read_text(encoding="utf-8").splitlines()]
    return rep, chunks, blocks, out


def test_corpus_every_source_block_in_some_chunk(corpus):
    """Every block is in a chunk, or excluded with a reason in report.json (S4.11); never both."""
    rep, chunks, blocks, _ = corpus
    covered = {(c["doc_id"], c["version"], sid) for c in chunks for sid in c["source_block_ids"]}
    excluded = {(x["doc_id"], x["version"], x["block_id"]) for x in rep["excluded_blocks"] if x["reason"] in ("toc",)}
    missing = [(b["doc_id"], b["block_id"]) for b in blocks if (b["doc_id"], b["version"], b["block_id"]) not in covered | excluded]
    assert not missing and not covered & excluded
    assert excluded == {(b["doc_id"], b["version"], b["block_id"]) for b in blocks if b["excluded"]}


def test_corpus_hard_limit_and_ids(corpus):
    _, chunks, _, _ = corpus
    assert chunks and all(c["n_chars"] == len(c["text"]) <= HARD_LIMIT for c in chunks)
    ids = [c["chunk_id"] for c in chunks]
    assert len(ids) == len(set(ids))
    for c in chunks:
        assert c["chunk_id"] == f"{c['doc_id']}:{c['version']}:s{c['section_index']:03d}:c{int(c['chunk_id'].rsplit(':c', 1)[1]):03d}"
        assert c["source_sha256"] and not Path(c["source_path"]).is_absolute() and (HERE / c["source_path"]).is_file()


def test_corpus_tables_keep_header_and_rows(corpus):
    _, chunks, blocks, _ = corpus
    by_id = {(b["doc_id"], b["block_id"]): b for b in blocks}
    checked = 0
    for c in chunks:
        for bl in c["block_lineage"]:
            if bl["kind"] != "table" or bl["parent_block_id"] is None:
                continue
            src = by_id[(c["doc_id"], bl["parent_block_id"])]["text"].split("\n")
            assert c["text"].count(src[0]) >= 1  # header row repeated in derived part
            checked += 1
    assert checked > 0
    merged = {(c["doc_id"], m) for c in chunks for bl in c["block_lineage"] for m in bl["merged_block_ids"]}
    for b in blocks:  # atomic tables: every row appears in a chunk of that doc verbatim
        if b["kind"] == "table" and b["n_chars"] <= 1000:
            # S4.4: a continued table loses only its repeated header and separator
            body = "\n".join(b["text"].split("\n")[2:]) if (b["doc_id"], b["block_id"]) in merged else b["text"]
            assert any(body in c["text"] for c in chunks if c["doc_id"] == b["doc_id"])


def test_corpus_deterministic_byte_for_byte(corpus, tmp_path):
    _, _, _, first = corpus
    ingest.ingest(HERE / "corpus.json", tmp_path)
    for name in ("chunks.jsonl", "blocks.jsonl"):
        assert filecmp.cmp(first / name, tmp_path / name, shallow=False), name


def test_corpus_section_identity_and_page_granularity(corpus):
    _, chunks, _, _ = corpus
    for c in chunks:
        assert c["section_key"] in ("preamble", "heading")
        if c["section_key"] == "heading":
            assert c["section_title"] and c["section_title_source"] == "heading"
        assert c["page_granularity"] == "page"  # every current revision has a page map (P1 decision 27)
        lo, hi = c["pages"]
        assert 1 <= lo <= hi
    # no fabricated title (S4.3): a preamble title is verbatim source text, or the approved generated 「圖面」
    pji_pre = [c for c in chunks if c["doc_id"].startswith("pji") and c["section_key"] == "preamble"]
    assert {c["section_title_source"] for c in pji_pre} == {"table_header", "preamble_header", "generated"}
    for c in pji_pre:
        if c["section_title_source"] == "generated":
            assert c["section_title"] == "圖面" and c["section_kind"] == "drawing"
        elif c["chunk_id"].endswith("c000"):
            assert c["section_title"] in c["text"]
    assert all(c["pages"][1] <= 11 for c in chunks if c["doc_id"] == "mit")
    assert all(c["pages"][1] <= 6 for c in chunks if c["doc_id"].startswith("pji"))


def test_pagemap_duplicate_tables_and_merged_cells():
    import pipeline
    row = "| {i} | RPDO1 Mapping | {s} | Read/Write | unsigned32 | 00000000h |"
    raw_row = "| | | {s} | Read/Write | unsigned32 00000000h | |"  # docling: merged cells blank, columns joined
    t1 = [row.format(i="1600h", s=f"0{k}h") for k in range(1, 5)]
    raw = {1: "Mapping = 0\n" + "\n".join(raw_row.format(s=f"0{k}h") for k in (1, 2)),
           2: "\n".join(raw_row.format(s=f"0{k}h") for k in (3, 4)) + "\nMapping = 1",
           3: "\n".join(raw_row.format(s=f"0{k}h") for k in range(1, 5))}
    lines = ["Mapping = 0"] + t1 + ["Mapping = 1"] + t1  # the same table twice, as in CANopen 14.2.2
    ivs, _ = pipeline.align_pages(lines, raw, {p: "" for p in raw}, 1, 3)
    assert [iv[0] for iv in ivs] == [1, 1, 1, 2, 2, 2, 3, 3, 3, 3]  # each copy on its own pages, one row per row


def test_pagemap_intervals_and_chunk_pages(tmp_path):
    import pipeline
    raw = {1: "Intro one\n\nSpec table", 2: "| a | b |\n|---|---|\n| r1 | x |\n| r2 | y |", 3: "Closing words here"}
    text = {1: "intro one spec table", 2: "a b r1 x r2 y mergedrowtext", 3: "closing words here"}
    lines = ["Intro one", "", "Spec table", "", "| a | b |", "|---|---|", "| r1 | x |", "| r2 | y |",
             "| merged row text |", "hand transcribed", "", "Closing words here"]
    ivs, inferred = pipeline.align_pages(lines, raw, {p: pipeline.qc.squash(t) for p, t in text.items()}, 1, 3)
    assert ivs[0] == (1, 1) and ivs[6] == (2, 2) and ivs[11] == (3, 3)  # paired with docling lines
    assert ivs[8] == (2, 3)  # unpaired, between a p2 line and the next paired line on p3
    moved, _ = pipeline.align_pages(["Intro one", "row moved across break", "Spec table"], {1: "Intro one\nSpec table"},
                                    {1: "introonespectable", 2: "rowmovedacrossbreak"}, 1, 2)
    assert moved[1] == (1, 2)  # neighbours say p1, text layer only on the next page: widened, not moved
    assert ivs[9] == (2, 3) and 10 in inferred  # hand text between p2 and p3: interval, no guessed page
    md = tmp_path / "d.md"
    md.write_text("\n".join(lines) + "\n", encoding="utf-8")
    runs = [[i + 1, a, b] for i, (a, b) in enumerate(ivs) if i == 0 or ivs[i - 1] != (a, b)]
    side = tmp_path / ("d.md" + ingest.PAGEMAP_SUFFIX)
    side.write_text(json.dumps({"markdown_sha256": ingest.sha256_file(md), "n_lines": len(lines), "runs": runs}), "utf-8")
    tagged = ingest.load_pagemap(md, lines)
    blocks = ingest.parse_blocks(tagged[4:], 0)  # table: lines 5-9; the merged row widens it to p3
    assert ingest.span(blocks[0].line_pages) == [2, 3]
    big = ingest.Block("s0:b0", "table", "\n".join(tagged[4:9]), line_pages=[(1, 1), None, (2, 2), (3, 3), (3, 3)])
    parts = ingest.split_oversized(big, 30)
    assert len(parts) > 1 and ingest.span(parts[0].line_pages) == [2, 2]  # repeated header does not widen
    ch = ingest.chunk_blocks([ingest.Block("s0:b1", "paragraph", "x", line_pages=[(3, 3)])], [tagged[0]])
    assert ch[0]["pages"] == [1, 3]  # heading line (p1) plus block (p3)
    md.write_text("changed\n", encoding="utf-8")
    with pytest.raises(ingest.PageMapError):  # a stale page map never ships pages
        ingest.load_pagemap(md, ["changed"])


# ----------------------------------------------------------------- tokenizer
from tokenizer import tokenize  # noqa: E402


@pytest.mark.parametrize("text,expected", [
    ("PJI57", ["pji57"]),
    ("PJI106", ["pji106"]),
    ("3009h", ["3009h"]),
    ("300Ah", ["300ah"]),
    ("0x706", ["0x706"]),
    ("07-23", ["07-23"]),
    ("CANopen SDO CSP", ["canopen", "sdo", "csp"]),
    ("15.5", ["15.5"]),
    ("E07 UVW", ["e07", "uvw"]),
])
def test_identifiers_atomic(text, expected):
    assert tokenize(text) == expected


def test_real_queries():
    assert tokenize("PJI57 的額定轉矩是多少") == ["pji57", "的額", "額定", "定轉", "轉矩", "矩是", "是多", "多少"]
    assert tokenize("怎麼用 SDO 讀取 3009h 的參數") == ["怎麼", "麼用", "sdo", "讀取", "3009h", "的參", "參數"]
    assert tokenize("參數 07-23 的意義") == ["參數", "07-23", "的意", "意義"]
    assert tokenize("COB-ID 0x706 是什麼") == ["cob-id", "cob", "id", "0x706", "是什", "什麼"]


def test_query_and_document_forms_meet():
    assert tokenize("ＰＪＩ５７") == tokenize("pji57") == ["pji57"]          # fullwidth (NFKC)
    assert tokenize("CiA 402") == tokenize("CiA402") == ["cia402"]
    assert tokenize("motor\\_id") == tokenize("motor_id")                   # docling escape
    assert "pji57" in tokenize("PJI57-T5R10N-DE-NB-EC-A0")                   # model code parts
    assert {"15", "a"} <= set(tokenize("15A")) and "15a" in tokenize("15 a 15A")  # number+unit
    assert tokenize("0.1ms")[:2] == ["0.1ms", "0.1"]
    assert tokenize("3046h") == ["3046h"]  # hex suffix h is not a unit


def test_cjk_bigrams_and_singletons():
    assert tokenize("電流") == ["電流"]
    assert tokenize("和") == ["和"]
    assert tokenize("額定電流") == ["額定", "定電", "電流"]
    assert tokenize("SDO讀取") == ["sdo", "讀取"]  # script boundary splits without space


def test_decimal_and_param_boundaries():
    assert tokenize("13.2.1") == ["13.2.1"]     # dotted section number stays one word, not a decimal
    assert tokenize("10%") == ["10"]
    assert tokenize("v1.2") == ["v1.2"]
    assert "07-23" not in tokenize("2026-07-23")  # dates are not parameter numbers


def test_tokenizer_deterministic_on_corpus(corpus):
    _, chunks, _, _ = corpus
    sample = chunks[::25]
    assert [tokenize(c["text"]) for c in sample] == [tokenize(c["text"]) for c in sample]
    assert all(tokenize(c["text"]) for c in sample)


# ------------------------------------------------- headings (decision 2026-10-20)
def test_empty_heading_run_merges_into_next_section():
    secs = parse_sections(["## 4.5 SDO 讀取 FWVersion", "", "## 步驟如下：", "| a | b |", "## 5 PDO", "text"], "")
    assert [s.heading_lines for s in secs] == [["## 4.5 SDO 讀取 FWVersion", "## 步驟如下："], ["## 5 PDO"]]
    assert secs[0].title == "4.5 SDO 讀取 FWVersion > 步驟如下："


def test_trailing_heading_only_section_kept():
    secs = parse_sections(["## A", "body", "## Wiring Diagrams"], "")
    assert secs[-1].heading_lines == ["## Wiring Diagrams"] and not secs[-1].has_body()
    assert chunk_blocks([], secs[-1].heading_lines)[0]["text"] == "## Wiring Diagrams"


def test_heading_only_in_first_chunk_and_preamble_not_injected():
    blocks = [Block(f"s000:b{i:03d}", "paragraph", "a" * 700) for i in range(6)]
    chunks = chunk_blocks(blocks, ["## H1", "## H2"])
    assert chunks[0]["text"].startswith("## H1\n\n## H2\n\n")
    assert all("## H" not in c["text"] for c in chunks[1:])
    pre = parse_sections(["intro text", "## Next", "x"], "9 參數說明")[0]
    assert pre.key == "preamble" and pre.title == "9 參數說明" and pre.heading_lines == []
    assert "參數說明" not in chunk_blocks(parse_blocks(pre.lines, 0), pre.heading_lines)[0]["text"]


def out_report(out):
    return json.loads((out / "report.json").read_text(encoding="utf-8"))


def test_corpus_every_heading_line_exactly_once_and_none_synthesized(corpus):
    _, chunks, _, out = corpus
    by_source: dict = {}
    for c in chunks:
        by_source.setdefault((c["doc_id"], c["version"], Path(c["source_path"]).stem), []).append(c)
    for (doc_id, version, stem), cs in by_source.items():
        cleaned = (out / "cleaned" / doc_id / version / f"{stem}.md").read_text(encoding="utf-8")
        src = [l for l in cleaned.split("\n") if l.startswith("## ")]
        for h in out_report(out)["headings_without_chunk"]:  # S4.5: empty sections, title kept in section_path
            if (h["doc_id"], h["version"], Path(h["source_path"]).stem) == (doc_id, version, stem):
                src.remove(h["heading"])
        got = [l for c in cs for l in c["text"].split("\n") if l.startswith("## ")]
        assert got == src, (doc_id, stem)  # same lines, same order, each once
    for c in chunks:
        assert c["section_headings"] == [l[3:].strip() for l in c["text"].split("\n") if l.startswith("## ")] or not c["chunk_id"].endswith("c000")


# ------------------------------------------------------------- benchmark V0
__import__("sys").path.insert(0, str(HERE / "eval"))
import benchmark  # noqa: E402


def test_benchmark_validates_against_current_index():
    qs, chunks = benchmark.load_jsonl(benchmark.BENCH), benchmark.load_jsonl(benchmark.CHUNKS)
    assert benchmark.validate(qs, chunks) == []


def test_bv2_files_validate_against_current_index():
    chunks = benchmark.load_jsonl(benchmark.CHUNKS)  # BV2 item 12: both v2 files, including the BV2 rules
    for path, full in ((benchmark.BENCH_V2, True), (benchmark.HOLDOUT_V2, False)):
        qs = benchmark.load_jsonl(path)
        assert benchmark.validate(qs, chunks, full_set=full) == [] and benchmark.bv2_problems(qs, chunks) == [], path.name
    dev = benchmark.load_jsonl(benchmark.BENCH_V2) + benchmark.load_jsonl(benchmark.BENCH)
    assert benchmark.overlap(benchmark.load_jsonl(benchmark.HOLDOUT_V2), dev) == []  # item 6, on the real files
    tags = [n for path in (benchmark.BENCH_V2, benchmark.HOLDOUT_V2) for q in benchmark.load_jsonl(path)
            for n in q["notes"].split() if n.startswith("errata:")]
    assert len(tags) == len(set(tags)), "item 5: each erratum used once across dev and holdout"


def _fake_chunk(doc, sec, n=0, text="x"):
    return {"chunk_id": f"{doc}:v:s{sec:03d}:c{n:03d}", "doc_id": doc, "section_index": sec, "text": text}


def test_metrics_oracle_and_miss():
    q = {"id": "t", "category": "exact_spec", "answerability": "answerable",
         "entities": {"products": ["pji57"], "identifiers": []},
         "relevant": [{"doc_id": "pji57", "section_index": 0, "evidence": "x"}],
         "forbidden_products": ["pji78"], "forbidden_doc_ids": []}
    hit = benchmark.score_question(q, [(9.0, _fake_chunk("pji78", 0)), (5.0, _fake_chunk("pji57", 0)), (1.0, _fake_chunk("mit", 2))])
    assert hit["rank"] == 2 and hit["hit"] == {1: False, 3: True, 6: True} and hit["rr"] == 0.5
    assert hit["correct_product_at_1"] is False
    assert hit["contamination"][1] == 1.0 and abs(hit["contamination"][3] - 1 / 3) < 1e-9
    assert hit["score_margin"] == 4.0
    miss = benchmark.score_question(q, [])
    assert miss["rank"] is None and miss["rr"] == 0.0 and miss["top_score"] == 0.0 and miss["score_margin"] is None
    assert benchmark.score_question(q, [(5.0, _fake_chunk("pji57", 0))])["score_margin"] is None
    agg = benchmark.aggregate([hit, miss])
    assert agg["Hit@3"] == 0.5 and agg["MRR"] == 0.25


def test_s5_evidence_metric():
    # the relevant section's first chunk lacks the evidence; its second chunk has it
    q = {"id": "t", "category": "exact_spec", "answerability": "answerable", "entities": {"products": [], "identifiers": []},
         "relevant": [{"doc_id": "d", "section_index": 1, "evidence": "15A"}], "forbidden_products": [], "forbidden_doc_ids": []}
    hits = [(3.0, _fake_chunk("d", 1, 0, "intro")), (2.0, _fake_chunk("d", 2, 0, "15A elsewhere")),
            (1.0, _fake_chunk("d", 1, 1, "rated 15A"))]
    row = benchmark.score_question(q, hits)
    assert row["rank"] == 1 and row["evidence_rank"] == 3 and row["evidence_hit"] == {1: False, 3: True, 6: True}
    assert row["returned_chars"] == len("intro") + len("15A elsewhere") + len("rated 15A")
    agg = benchmark.aggregate([row])
    assert agg["EvidenceMRR"] == round(1 / 3, 4) and agg["MRR"] == 1.0


def test_run_is_deterministic_and_skips_non_answerable_in_hit():
    chunks = benchmark.load_jsonl(benchmark.CHUNKS)
    by_sec = {}
    for c in chunks:
        by_sec.setdefault((c["doc_id"], c["section_index"]), c)
    qs = benchmark.load_jsonl(benchmark.BENCH)
    q_by_text = {q["question"]: q for q in qs}

    def oracle(question):
        q = q_by_text[question]
        return [(1.0, by_sec[(r["doc_id"], r["section_index"])]) for r in q["relevant"]]

    a, b = benchmark.run(oracle, qs), benchmark.run(oracle, qs)
    assert a == b
    assert a["overall"]["Hit@1"] == 1.0 and a["overall"]["MRR"] == 1.0
    assert a["overall"]["n_answerable_scored"] == sum(1 for q in qs if q["answerability"] == "answerable" and q["relevant"])
    assert {r["id"] for r in a["non_answerable"]} == {q["id"] for q in qs if q["answerability"] != "answerable"}


# ---------------------------------------------------------------- P1 pipeline
import re  # noqa: E402

import pipeline  # noqa: E402
import qc  # noqa: E402


def test_split_sections_keeps_page_ranges_and_rebuilds_text():
    pages = {1: "cover", 2: "## 1 A\ntext a", 3: "more a\n\n## 2 B\ntext b", 4: "end b"}
    secs = pipeline.split_sections(pages, re.compile(r"^## \d+ "))
    assert [(t, a, b) for t, a, b, _ in secs] == [("front matter", 1, 1), ("1 A", 2, 3), ("2 B", 3, 4)]
    assert secs[1][3] == "## 1 A\ntext a\n\nmore a\n"
    joined = "\n\n".join(pages[n] for n in sorted(pages))
    assert re.sub(r"\s", "", "".join(t for *_, t in secs)) == re.sub(r"\s", "", joined)  # nothing lost
    whole = pipeline.split_sections(pages, None)
    assert [(t, a, b) for t, a, b, _ in whole] == [("whole document", 1, 4)]


def test_qc_helpers():
    assert qc.squash("| 3014h | Net-IO |\n") == "3014hNet-IO"
    assert qc.squash("Current – generic") == qc.squash("Current - generic")  # dash variants
    assert qc.squash("額定電壓") != qc.squash("額定电压")  # NFKC keeps simplified distinct
    assert qc.furniture_key(qc.squash("Page 12 of 173")) == qc.furniture_key(qc.squash("Page 13 of 173"))
    table = "\n".join(f"{i:04X}h        Name {i}        Read Only" for i in range(6))
    assert qc.is_table_page(table) and not qc.is_table_page("plain sentence one.\nplain sentence two.")
    assert qc.md_range("<!-- source: x.pdf (sha256 ab) | §1 A | pages 6-9 | gen -->\nbody", 99) == (6, 9)
    assert qc.md_range("no header", 99) == (1, 99)


def test_check_rows_flags_merged_and_shifted_cells():
    pdf = [[["201h"], ["0"], ["5"], ["0"], ["1"], ["2"], ["3"], ["4"], ["5"], ["6"], ["7"]],
           [["6081h", "profile", "velocity"], ["unsigned32", "rw"], ["user"], ["unit"]]]
    md = ("| 201h | 0 | 5 | 0 | 1 | 2 | 3 | 4 | 5 6 | 7 |\n\n"  # byte 5 and 6 in one cell
          "| 201h | 0 | 5 | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 |\n\n"
          "| Profile velocity | Unsigned32(rw) | user | unit | 6081h |\n\n"  # index moved to the last column
          "| 6081h Profile velocity | Unsigned32(rw) | user | unit |\n")
    assert [(n, kind) for n, kind, _ in qc.check_rows(md, pdf)] == [(1, "一格含多欄的值"), (5, "欄位順序與 PDF 不同")]


def test_stale_qc_report_detected(tmp_path):
    import hashlib
    import pipeline
    md = tmp_path / "PJI57 (1).md"  # real PDF stems contain spaces and parentheses
    md.write_text("body\n", encoding="utf-8")
    rep = tmp_path / "QC_REPORT.md"
    rep.write_text(f"## PJI57 (1).md (PDF p1-2, sha256 {hashlib.sha256(b'body\n').hexdigest()[:16]})\n", encoding="utf-8")
    assert not pipeline.stale_report(rep, [md])
    md.write_text("edited\n", encoding="utf-8")
    assert pipeline.stale_report(rep, [md])


def test_source_registry_checked(tmp_path):
    import hashlib
    import pipeline
    (tmp_path / "a.pdf").write_bytes(b"pdf bytes")
    e = {"source_pdf": "a.pdf", "owner": "x", "origin": "y", "classification": "confidential",
         "audience": "external", "doc_type": "product_spec", "product_id": "pji57",
         "pdf_sha256": hashlib.sha256(b"pdf bytes").hexdigest()}
    assert pipeline.registry_problems(e, tmp_path) == []
    assert pipeline.registry_problems({**e, "owner": "TODO"}, tmp_path) == ["owner missing"]  # convert placeholder
    assert pipeline.registry_problems({**e, "owner": " TODO "}, tmp_path) == ["owner missing"]
    assert pipeline.registry_problems({k: v for k, v in e.items() if k != "audience"}, tmp_path) == ["audience missing"]
    assert pipeline.registry_problems({**e, "doc_type": "manual"}, tmp_path)[0].startswith("doc_type 'manual' not in")
    (tmp_path / "a.pdf").write_bytes(b"other bytes")  # PDF replaced after registration
    assert pipeline.registry_problems(e, tmp_path) == ["source_pdf sha256 differs from pdf_sha256: a.pdf"]
    assert pipeline.registry_problems({**e, "source_pdf": "gone.pdf"}, tmp_path) == ["source_pdf not found: gone.pdf"]
    outside = [p for p in pipeline.registry_problems({**e, "source_pdf": str(tmp_path / "a.pdf")}, tmp_path)]
    assert outside and outside[0].startswith("source_pdf must be a path inside")  # absolute path refused
    assert pipeline.registry_problems({**e, "source_pdf": "../a.pdf"}, tmp_path / "sub")[0].startswith("source_pdf must be")


def test_only_listed_people_approve(tmp_path):
    import pipeline
    log = tmp_path / "CONVERSION_LOG.md"
    log.write_text("x\nApproved: 2026-10-20 claude_2 (agent review)\n", encoding="utf-8")
    assert pipeline.approved_by(log, ["operator1"]) is None  # agents never sign
    log.write_text("x\nApproved: 2026-10-21 operator1\n", encoding="utf-8")
    assert pipeline.approved_by(log, ["operator1"]) == "operator1"
    log.write_text("Approved: (pending; replace ...)\n", encoding="utf-8")
    assert pipeline.approved_by(log, ["operator1"]) is None


CANOPEN_PDF = HERE / "tech file" / "DEXMART CANopen 說明-v8-20260115.pdf"


@pytest.mark.skipif(not CANOPEN_PDF.exists(), reason="CANopen PDF not in this checkout")
def test_check_rows_acceptance_on_prefix_canopen():
    """P1 item 5: the row check flags the named misalignments of the pre-fix revision."""
    named = {"EMCY header": ("06-emcy.md", 33, 34), "10.x byte 5 6": ("10-dev-examples.md", 204, 208),
             "10.x byte 5 6 (2)": ("10-dev-examples.md", 89, 93), "12-1 RPDO labels": ("12-m0x-od.md", 48, 77),
             "14-1 RPDO labels": ("14-omsx-od.md", 50, 78), "CST bit12": ("17-10-cyclic-sync-torque.md", 76, 84),
             "17-03 shift": ("17-03-profile-position.md", 125, 130), "17-12 shift": ("17-12-basic-joint-control.md", 47, 63)}
    layouts = {p: qc.page_text(CANOPEN_PDF, p, layout=True) for p in range(1, qc.n_pages(CANOPEN_PDF) + 1)}
    flagged = {}
    for f in sorted({f for f, _, _ in named.values()}):
        md = (HERE / "sources/canopen/v8-20260115" / f).read_text(encoding="utf-8")
        a, b = qc.md_range(md, len(layouts))
        flagged[f] = {n for n, _, _ in qc.check_rows(md, qc.layout_lines(layouts, a, b))}
    assert [k for k, (f, a, b) in named.items() if not any(a <= n <= b for n in flagged[f])] == []


def test_benchmark_remap_moves_unique_and_grouped_evidence_and_reports_ambiguous():
    def ch(sec, text):
        return {"doc_id": "d", "section_index": sec, "chunk_id": f"d:v:s{sec:03d}:c000", "text": text}
    chunks = [ch(0, "intro"), ch(1, "alpha"), ch(2, "beta X"), ch(3, "beta Y"), ch(4, "gamma"), ch(5, "gamma")]
    qs = [{"id": "q1", "relevant": [{"doc_id": "d", "section_index": 0, "section_title": None, "evidence": "alpha"}]},
          {"id": "q2", "relevant": [{"doc_id": "d", "section_index": 1, "section_title": None, "evidence": "beta"},
                                    {"doc_id": "d", "section_index": 2, "section_title": None, "evidence": "beta"}]},
          {"id": "q3", "relevant": [{"doc_id": "d", "section_index": 3, "section_title": None, "evidence": "gamma"}]},
          {"id": "q4", "relevant": [{"doc_id": "d", "section_index": 1, "section_title": None, "evidence": "alpha"}]}]
    problems = benchmark.remap(qs, chunks)
    assert qs[0]["relevant"][0]["section_index"] == 1  # unique match moves
    assert [r["section_index"] for r in qs[1]["relevant"]] == [2, 3]  # same count, moved in order
    assert qs[2]["relevant"][0]["section_index"] == 3 and len(problems) == 1 and problems[0].startswith("q3:")
    assert qs[3]["relevant"][0]["section_index"] == 1  # already valid: untouched


def test_benchmark_remap_checks_section_title_not_only_evidence():
    def ch(sec, title, text):
        return {"doc_id": "d", "section_index": sec, "section_title": title, "chunk_id": f"d:v:s{sec:03d}:c000", "text": text}
    # a heading was removed: "Spec" moved from s7 to s6; s7 is now "Power" and also has the evidence
    chunks = [ch(6, "Spec", "XT30 table"), ch(7, "Power", "XT30 pins"), ch(8, "Other", "XT30 note")]
    qs = [{"id": "q1", "relevant": [{"doc_id": "d", "section_index": 7, "section_title": "Spec", "evidence": "XT30"}]},
          {"id": "q2", "relevant": [{"doc_id": "d", "section_index": 7, "section_title": "Gone", "evidence": "XT30"}]}]
    problems = benchmark.remap(qs, chunks)
    assert qs[0]["relevant"][0]["section_index"] == 6  # follows the title, not the stale index
    assert qs[1]["relevant"][0]["section_index"] == 7 and [p[:3] for p in problems] == ["q2:"]
    q3 = [{"id": "q3", "relevant": [{"doc_id": "d", "section_index": 9, "evidence": "XT30"}]}]  # no section_title key
    assert benchmark.remap(q3, chunks)[0].startswith("q3: entry without section_title") and q3[0]["relevant"][0]["section_index"] == 9


# --- B0 plain BM25 ---

import math  # noqa: E402

import retrieve  # noqa: E402


def test_bm25_toy_corpus_ranking_idf_and_ties():
    docs = [("d:a", "alpha beta common"), ("d:b", "alpha alpha gamma common"),
            ("d:z2", "zeta common"), ("d:z1", "zeta common")]
    ix = retrieve.BM25([{"chunk_id": i, "text": t} for i, t in docs])
    assert all(v > 0 for v in ix.idf.values())  # "common" is in every chunk, IDF still positive
    assert ix.idf["gamma"] == pytest.approx(math.log(1 + (4 - 1 + 0.5) / (1 + 0.5)))
    tf, dl = 1, 4  # gamma in d:b
    norm = 1.2 * (1 - 0.75 + 0.75 * dl / ix.avgdl)
    assert ix.search("gamma")[0][0] == pytest.approx(ix.idf["gamma"] * tf * 2.2 / (tf + norm))
    assert [c["chunk_id"] for _, c in ix.search("alpha beta")][:2] == ["d:a", "d:b"]
    assert [c["chunk_id"] for _, c in ix.search("zeta")] == ["d:z1", "d:z2"]  # equal score: chunk_id order
    assert ix.search("nothing") == []  # zero-score chunks are not returned


@pytest.mark.skipif(not benchmark.CHUNKS.exists(), reason="run ingest.py first")
def test_b0_b1_results_files_are_byte_identical(tmp_path, monkeypatch):
    outs = []
    for n in (1, 2):
        monkeypatch.setattr(retrieve, "RESULTS", tmp_path / f"B0-{n}.json")
        monkeypatch.setattr(retrieve, "RESULTS_B1", tmp_path / f"B1-{n}.json")
        retrieve.write_results()
        outs.append(((tmp_path / f"B0-{n}.json").read_bytes(), (tmp_path / f"B1-{n}.json").read_bytes()))
    assert outs[0] == outs[1]


# --- B1 concept tokens ---

def test_b1_concepts_are_added_on_both_sides_never_replacing():
    a = retrieve.Analyzer(("terms",))
    q = a.query("扭力多少")
    assert q[:len(retrieve.tokenize("扭力多少"))] == retrieve.tokenize("扭力多少") and "#term:torque" in q
    c = a.chunk({"doc_id": "x", "text": "額定轉矩 (Rated Torque)"})
    assert c.count("#term:torque") == 2  # one per occurrence: 轉矩, torque
    assert retrieve.Analyzer().query("扭力 OMS1") == retrieve.tokenize("扭力 OMS1")  # B0: R1 only


def test_b1_ascii_aliases_match_on_token_boundaries():
    a = retrieve.Analyzer(("aliases",))
    has = lambda text, p: f"#product:{p}" in a.query(text)  # noqa: E731
    assert has("OMS1C-N010RE 規格", "pji78") and has("PJI57-T5R10N-DE-NB-EC-A0", "pji57") and has("omj1e", "pji57")
    assert not has("oms12", "pji78") and not has("xpji57", "pji57") and not has("OMS10", "pji78")


def test_b1_doc_product_tags_chunks_once():
    a = retrieve.Analyzer(("doc_product",))
    assert a.chunk({"doc_id": "pji78", "text": "Overvoltage"}).count("#product:pji78") == 1
    assert not [t for t in a.chunk({"doc_id": "no-product-doc", "text": "motor"}) if t.startswith("#")]


def test_b1_list_validation(tmp_path, monkeypatch):
    reg = tmp_path / "reg.json"
    reg.write_text(json.dumps({"products": {"p1": {"aliases": ["AB1"]}, "p2": {"aliases": ["ab1"]}}}), "utf-8")
    monkeypatch.setattr(retrieve, "REGISTRY", reg)
    with pytest.raises(ValueError, match="listed in"):
        retrieve.load_concepts(("aliases",))
    reg.write_text(json.dumps({"products": {"p1": {"aliases": ["AB1"]}}}), "utf-8")
    man = tmp_path / "corpus.json"
    man.write_text(json.dumps({"documents": [{"doc_id": "d", "is_current": True, "product_id": "nope"}]}), "utf-8")
    monkeypatch.setattr(retrieve, "MANIFEST", man)
    with pytest.raises(ValueError, match="unknown product_id"):
        retrieve.doc_products()


def test_b1_real_lists_load():
    assert len(retrieve.load_concepts()) > 3 and set(retrieve.doc_products().values()) == {"pji57", "pji78", "pji106"}


@pytest.mark.skipif(not CANOPEN_PDF.exists(), reason="needs the CANopen PDF")
def test_pagemap_committed_matches_generator_and_cross_check():
    import pipeline
    d = HERE / "sources" / "canopen" / "v8-20260115-p2"
    md = d / "14-14-omsx-od.md"  # holds the two identical 14.2.2 PDO mapping tables
    raw = json.loads(next((d / "raw").glob("*.pages.json")).read_text(encoding="utf-8"))
    pm = pipeline.build_pagemap(md, raw["pages"], CANOPEN_PDF, raw["pdf_sha256"], {})
    assert pm == json.loads((d / (md.name + ingest.PAGEMAP_SUFFIX)).read_text(encoding="utf-8"))
    assert pm["docling_models"] == "unrecorded"  # P1 decision 36: converted before models were recorded
    assert pipeline.build_pagemap(md, raw["pages"], CANOPEN_PDF, raw["pdf_sha256"], {}, {"ocr": "auto"})["docling_models"] == {"ocr": "auto"}
    assert pipeline.pagemap_problems([md], CANOPEN_PDF, raw["pdf_sha256"], {})[0] == []
    lines = ingest.normalize(md.read_text(encoding="utf-8")).split("\n")
    tagged = ingest.load_pagemap(md, lines)
    page_of: dict = {}
    for ln in tagged:
        if ln.startswith("| 16"):
            page_of.setdefault(ln.split("|")[3].strip() + ln.split("|")[1].strip(), ln.pages)  # first table only
    assert page_of["01h1601h"] == (82, 82) and page_of["00h1602h"] == (82, 82)  # first table: p82 (PDF)


def test_pagemap_hand_set_pages():
    """P1 decision 34: a disagreement without a hand-set entry is unresolved; an entry replaces the interval."""
    lines = ["a", "same", "same", "<!-- image -->", ""]
    ivs = [(1, 1), (1, 1), (2, 2), (2, 2), (2, 2)]
    ivs2 = [(1, 1), (2, 2), (3, 3), (3, 3), (3, 3)]  # line 2-4 disagree; line 4 is dropped by ingest, line 5 blank
    out, used, open_ = pipeline.resolve_crossed(lines, ivs, ivs2, {})
    assert out == ivs and used == [] and open_ == [[2, 1, 1, 2, 2], [3, 2, 2, 3, 3]]
    out, used, open_ = pipeline.resolve_crossed(lines, ivs, ivs2, {("same", 2): (3, 3)})  # second "same" only
    assert out[2] == (3, 3) and used == [[3, 2, 2, 3, 3]] and open_ == [[2, 1, 1, 2, 2]]
    assert pipeline.occurrences(["x", "y", "x"]) == [1, 1, 2]
    text = {2: "header body", 3: "header other"}
    assert pipeline.hand_set_problem("header", (2, 2), (2, 2), (3, 3), text) is None  # either tool's page, if printed there
    assert "outside" in pipeline.hand_set_problem("header", (4, 4), (2, 2), (3, 3), text)
    assert "outside" in pipeline.hand_set_problem("header", (3, 3), (2, 2), (4, 4), {3: "header"})  # gap between the two
    assert "does not have" in pipeline.hand_set_problem("body", (3, 3), (2, 2), (3, 3), text)


@pytest.mark.skipif(not CANOPEN_PDF.exists(), reason="needs the CANopen PDF")
def test_pagemap_hand_set_pages_checked(tmp_path):
    """update fails on an unresolved line, a hand-set page that differs from pdftotext, and a stale manual file."""
    import shutil
    d = HERE / "sources" / "canopen" / "v8-20260115-p2"
    md = tmp_path / "23-17-6-home-mode-hm.md"  # same name: file_range reads the dexmart-can header
    shutil.copy(d / md.name, md)
    shutil.copytree(d / "raw", tmp_path / "raw")  # page maps carry the raw models record
    raw = json.loads(next((d / "raw").glob("*.pages.json")).read_text(encoding="utf-8"))
    side = md.with_name(md.name + ingest.PAGEMAP_SUFFIX)
    manual = md.with_name(md.name + pipeline.MANUAL_SUFFIX)
    pipeline.ROOT, root = tmp_path, pipeline.ROOT
    try:
        def problems():
            side.write_text(json.dumps(pipeline.build_pagemap(md, raw["pages"], CANOPEN_PDF, raw["pdf_sha256"], {})), "utf-8")
            return pipeline.pagemap_problems([md], CANOPEN_PDF, raw["pdf_sha256"], {})[0]
        assert len(problems()) == 8 and all("set the page in" in p for p in problems())
        line = ingest.normalize(md.read_text(encoding="utf-8")).split("\n")[96]  # line 97: Method 4, p128
        occ = pipeline.occurrences(ingest.normalize(md.read_text(encoding="utf-8")).split("\n"))[96]
        manual.write_text(json.dumps({"lines": [{"line": line, "occurrence": occ, "pages": [126, 126]}]}), "utf-8")
        assert any("hand-set pages [126, 126] outside" in p for p in problems())
        manual.write_text(json.dumps({"lines": [{"line": line, "occurrence": occ, "pages": [128, 128]}]}), "utf-8")
        assert len(problems()) == 8 and any("has no evidence" in p for p in problems())
        manual.write_text(json.dumps({"lines": [{"line": line, "occurrence": occ, "pages": [128, 128], "evidence": None}]}), "utf-8")
        assert any("has no evidence" in p for p in problems())
        manual.write_text(json.dumps({"lines": [{"line": line, "occurrence": occ, "pages": [128, 128], "evidence": "p128"}]}), "utf-8")
        assert len(problems()) == 7
        manual.write_text(json.dumps({"lines": []}), "utf-8")  # changed after the map was made
        assert any("changed since the page map" in p for p in pipeline.pagemap_problems([md], CANOPEN_PDF, raw["pdf_sha256"], {})[0])
        pm = json.loads(side.read_text(encoding="utf-8"))
        side.write_text(json.dumps({**pm, "docling_models": {"ocr": "easyocr"}}), "utf-8")  # raw says "unrecorded"
        assert any("docling_models does not match" in p for p in pipeline.pagemap_problems([md], CANOPEN_PDF, raw["pdf_sha256"], {})[0])
        side.write_text(json.dumps({**pm, "poppler": "pdftotext version 0.0.0"}), "utf-8")  # made on another poppler
        assert any("page map made with" in p for p in pipeline.pagemap_problems([md], CANOPEN_PDF, raw["pdf_sha256"], {})[0])
    finally:
        pipeline.ROOT = root


def test_structure_bound_to_raw(tmp_path, monkeypatch):
    """P1 decision 39: the structure file must match the raw Markdown and the registered PDF."""
    monkeypatch.setattr(pipeline, "ROOT", tmp_path)
    raw = tmp_path / "rev" / "raw"
    raw.mkdir(parents=True)
    md = raw / "x.md"
    md.write_text("# a\n", encoding="utf-8")
    sha = __import__("hashlib").sha256(md.read_bytes()).hexdigest()
    assert "found 0 and 1" in pipeline.structure_problems(raw.parent, "p")[0]
    st = raw / "x.structure.json"
    st.write_text(json.dumps({"markdown_sha256": sha, "pdf_sha256": "p", "document": {}, "models": {}}), "utf-8")
    assert pipeline.structure_problems(raw.parent, "p") == []
    assert "not from the registered PDF" in pipeline.structure_problems(raw.parent, "q")[0]
    md.write_text("# b\n", encoding="utf-8")
    assert "was not made with" in pipeline.structure_problems(raw.parent, "p")[0]
    st.write_text("{not json", "utf-8")  # e.g. a truncated copy
    assert "is not valid JSON" in pipeline.structure_problems(raw.parent, "p")[0]


# ------------------------------------------------- QC checks 7-10 (P1 item 40)
MIT_PDF = HERE / "tech file" / "OMX MIT Mode-v7-20260611.pdf"


def test_qc_log_mismatches_catch_unapplied_fixes(tmp_path):

    src = HERE / "sources"
    assert any("ALM-RST" in x for x in qc.log_mismatches(src / "canopen" / "v8-20260115-p2"))
    assert any("範例 1：" in x for x in qc.log_mismatches(src / "mit" / "v7-20260611-p1"))
    for rev in ("canopen/v8-20260115-p3", "mit/v7-20260611-p2", "pji57/A0-20260507-p1",
                "pji78/A0-20260507-p1", "pji106/A0-20260507-p2"):
        assert qc.log_mismatches(src / rev) == [], rev
    (tmp_path / "a.md").write_text("x | ALM- RST | y\n", encoding="utf-8")
    log = ("| # | 檔案 | 行 | 修改前 | 修改後 |\n|---|---|---|---|---|\n"
           "| 1 | a.md | 1 | `¦ ALM- RST ¦` | `¦ ALM-RST ¦` |\n| 2 | a.md | 1 | x | `ALM- RST`…`zzzz` |\n"
           "| 3 | gone.md | 1 | x | `whatever` |\n")
    (tmp_path / "CONVERSION_LOG-old.md").write_text(log, encoding="utf-8")
    found = qc.log_mismatches(tmp_path)
    assert [x.split()[1].rstrip(":") for x in found] == ["1", "2", "3"] and "zzzz" in found[1] and "gone.md" in found[2]
    (tmp_path / "CONVERSION_LOG.md").write_text(f"{qc.LOG_SUPERSEDED}\n\n- CONVERSION_LOG-old.md 1：replaced\n", encoding="utf-8")
    assert [x.split()[1].rstrip(":") for x in qc.log_mismatches(tmp_path)] == ["2", "3"]


def test_qc_fake_spaces_and_token_hyphens():

    md = "| ALM- RST | 速 度窗口 | 參數 05-30 |\n通訊 参數"
    pdf = "ALM-\nRST\n速\n度窗口\n參數 05-30\n通訊 参數"
    assert [x for _, x in qc.fake_spaces(md, pdf)] == ["LM- RST", "速 度窗口"]
    assert qc.page_tokens("parameter 0928\nPage 3 of 9\nA ..... 12", {qc.furniture_key("Page3of9")}) == {"0928": 1}


@pytest.mark.skipif(not MIT_PDF.exists(), reason="needs the MIT PDF")
def test_qc_uncovered_pages_and_page_tokens(tmp_path):

    md = tmp_path / "x.md"  # covers only p2; p1 (cover) text is missing from it
    md.write_text("<!-- source: x | pages 2-2 -->\n" + qc.page_text(MIT_PDF, 2), encoding="utf-8")
    report, _ = qc.check(MIT_PDF, [md])
    sec10 = report.split("## 10.", 1)[1]
    assert "- p1:" in sec10 and "- p2:" not in sec10
    assert "先跑 `pipeline.py pages`" in report.split("## 7.", 1)[1].split("## 8.", 1)[0]
    report, _ = qc.check(MIT_PDF, [HERE / "sources/mit/v7-20260611-p2/00-whole-document.md"])
    assert "## 7. 逐頁數值 token：PDF 該頁比 Markdown 對應行多的 token（0）" in report
    assert "## 10. 不在任何 Markdown 頁範圍內的頁（封面、目錄），Markdown 沒有的文字（0）" in report


# --- C1 step 3 cleaning ---

def _line(text, pages=(3, 3)):
    ln = ingest.Line(text)
    ln.pages = pages
    return ln


def test_c1_inline_rules_mask_bullet_entities_and_keep_pages():
    st = {}
    out = clean_lines([_line("[詳細內容請參考：Wiki - CAN](https://dexmart.atlassian.net/wiki/x)"),
                       _line("see https://dexmart.atlassian.net/a/b. now"), _line("see https://example.com/x"),
                       _line("- o PDO Setting"), _line("  - o nested"), _line("- other"),
                       _line("Pick &amp; Place - &gt; next &copy B"), _line("  | a &#124; b &#x7C; | c &amp; d |"),
                       _line("請見https://dexmart.atlassian.net/wiki/x。詳細說明"), _line("| https://dexmart.atlassian.net/x|下一格 |")], [], st)
    assert out == ["詳細內容請參考：Wiki - CAN [內部連結]", "see [內部連結]. now", "see https://example.com/x",
                   "  - PDO Setting", "    - nested", "- other", "Pick & Place - > next &copy B", "  | a &#124; b &#x7C; | c & d |",
                   "請見[內部連結]。詳細說明", "| [內部連結]|下一格 |"]
    assert all(ln.pages == (3, 3) for ln in out)
    assert st == {"masked_internal_url": 4, "word_bullet": 2, "html_entity": 2}


def test_c1_apply_clean_drops_headers_removes_spaces_and_checks():
    lines = [_line("## OMS1 - Joint Motor Servo Drive"), _line("速 度窗口 與 位置", (4, 5)), _line("x")]
    sc = {"running_headers": [[1, "## OMS1 - Joint Motor Servo Drive"]], "spaces": [[2, 1], [2, 5]]}
    st = {}
    out = ingest.apply_clean(lines, sc, st)
    assert out == ["速度窗口與 位置", "x"] and out[0].pages == (4, 5)
    assert st == {"dropped_running_header": 1, "removed_fake_space": 2}
    with pytest.raises(ingest.PageMapError):
        ingest.apply_clean(lines, {"running_headers": [], "spaces": [[3, 0]]}, {})
    with pytest.raises(ingest.PageMapError):
        ingest.apply_clean(lines, {"running_headers": [[3, "## x"]], "spaces": []}, {})


def test_c1_running_headers_need_top_band_and_two_pages():
    def item(label, text, page, t, l=28):
        return {"label": label, "text": text, "prov": [{"page_no": page, "bbox": {"t": t, "l": l}}]}
    doc = {"pages": {str(p): {"size": {"height": 842}} for p in (1, 2, 3)},
           "texts": [item("section_header", "OMS1", 2, 811, 238), item("page_header", "OMS1", 3, 811, 238),
                     item("section_header", "OMS1", 1, 400, 238),  # same text, mid page: the title
                     item("section_header", "需要確認參數", 2, 576, 40), item("section_header", "需要確認參數", 3, 576, 40),
                     item("text", "Model: [Subject]", 1, 800, 498), item("page_header", "Model: [Subject]", 2, 800, 498),
                     item("text", "Producer", 2, 770, 60), item("text", "Producer", 3, 770, 60)]}  # never a page_header
    texts, need = pipeline.running_headers(doc)
    assert texts == {"## OMS1", "Model: [Subject]"} and need == {("## OMS1", 2): 1, ("Model: [Subject]", 1): 1}


def test_c1_sidecars_current_and_rules_on_real_corpus(corpus):
    rep, chunks, _, out = corpus
    cl = {r["doc_id"]: r["cleaning"] for r in rep["revisions"]}
    assert cl["canopen"]["word_bullet"] == 80 and cl["canopen"]["masked_internal_url"] == 1
    assert cl["mit"]["dropped_running_header"] == 6 and not (out / "cleaned/rebot-b601").exists()
    assert {d: cl[d]["dropped_running_header"] for d in ("pji57", "pji78", "pji106")} == {"pji57": 5, "pji78": 4, "pji106": 5}
    text = "\n".join(c["text"] for c in chunks)
    assert "atlassian" not in text and "\n- o " not in text and "&gt;" not in text and "&amp;" not in text
    assert not any("Joint Motor Servo Drive" in h for c in chunks for h in c["section_headings"])
    # a table-row break between a unit cell and a description is not joined (C1.3 revision, code review)
    assert "使用者定義單位絕對位置值" not in text and "使用者定義位置單位實際位置" not in text
    # every removed space is one QC check 9 flags (C1.3)
    md = HERE / "sources/pji57/A0-20260507-p3/pji57.md"
    pdf = next(HERE / e["source_pdf"] for e in json.loads((HERE / "corpus.json").read_text(encoding="utf-8"))["documents"]
               if (e["doc_id"], e["version"]) == ("pji57", "A0-20260507-p3"))
    full = "\n".join(qc.page_text(pdf, p) for p in range(1, qc.n_pages(pdf) + 1))
    flagged = {n for n, _ in qc.fake_spaces(md.read_text(encoding="utf-8"), full)}
    removed = {n for n, _ in json.loads((md.parent / "pji57.md.clean.json").read_text(encoding="utf-8"))["spaces"]}
    assert removed and removed <= flagged


def test_c1_orphan_table_separator_dropped_real_tables_kept():
    st = {}
    out = clean_lines(["intro", "| Product Summary ..... 1 |", "|----|", "| Technical Data ..... 2 |", "",
                       "| a | b |", "|---|---|", "| 1 | 2 |"], [], st)
    assert out == ["intro", "", "| a | b |", "|---|---|", "| 1 | 2 |"] and st["dropped_orphan_table_separator"] == 1
    assert clean_lines(["| A ..... 1 |", "|---|", "|---|", "| B ..... 2 |", "text"], [], {}) == ["text"]  # adjacent TOC tables


# ------------------------------------------------------------- S4 structuring
def test_s4_heading_levels_tags_toc_and_untagged_children():
    import pipeline
    heads = [(1, "內容"), (3, "1 A"), (5, "1.1 B"), (7, "範例 1"), (9, "範例 2"), (11, "2 C")]
    lv, mis = pipeline.heading_levels(heads, {"1": 1, "1.1": 2, "2": 1}, {})
    assert [x[1:] for x in lv] == [[1, "top"], [1, "pdf_tag"], [2, "pdf_tag"], [3, "child_of_previous"],
                                   [3, "child_of_previous"], [1, "pdf_tag"]] and mis == []
    _, mis = pipeline.heading_levels([(1, "1.2 X")], {"1.2": 1}, {})
    assert mis == [[1, "1.2 X", 1, 2]]  # tag wins, disagreement listed
    lv, _ = pipeline.heading_levels([(1, "Summary"), (2, "Data"), (3, "Iface"), (4, "Power")],
                                    {}, {"Summary": 1, "Data": 1, "Iface": 2})  # untagged: TOC indentation
    assert [x[1] for x in lv] == [1, 1, 2, 3]


def test_s4_section_path_stack_and_relined_keeps_level():
    def h(t, lvl):
        ln = ingest.Line("## " + t)
        ln.level, ln.pages = lvl, (4, 4)
        return ln
    stack = []
    assert ingest.section_path(stack, [h("1 A", 1)]) == ["1 A"]
    assert ingest.section_path(stack, [h("1.1 B", 2), h("1.1.1 C", 3)]) == ["1 A", "1.1 B", "1.1.1 C"]
    assert ingest.section_path(stack, [h("1.2 D", 2)]) == ["1 A", "1.2 D"]
    assert ingest.section_path(stack, [h("2 E", 1)]) == ["2 E"]
    r = ingest.relined(h("x", 3), "y")
    assert (str(r), r.level, r.pages) == ("y", 3, (4, 4))


def test_s4_levels_and_paths_on_real_corpus(corpus):
    _, chunks, _, _ = corpus
    import pipeline
    for e in json.loads((HERE / "corpus.json").read_text(encoding="utf-8"))["documents"]:
        if e["is_current"] and e["enabled"]:
            assert not pipeline.sections_problems(ingest.source_files(HERE, e), e["pdf_sha256"])
    side = [json.loads(p.read_text(encoding="utf-8")) for p in (HERE / "sources/canopen/v8-20260115-p5").glob("*.sections.json")]
    src = [x[2] for s in side for x in s["levels"]]
    assert src.count("pdf_tag") == 232 and src.count("child_of_previous") == 4 and not any(s["level_mismatches"] for s in side)
    paths = {(c["doc_id"], c["section_title"]): c["section_path"] for c in chunks}
    assert paths[("mit", "範例 2：純位置控制（pos=3.14 rad, kp=100, kd=2）")][:2] == ["2 控制幀封包格式", "2.4 實際封包範例"]
    assert paths[("pji78", "SW1")] == ["Technical Data", "Interface", "SW1"]
    assert paths[("canopen", "17.7.6  6. Controlword 位元定義 (PV Mode)")][0] == "17 CIA402"
    assert all(c["section_path"] for c in chunks if c["section_title"])  # continuation chunks included


def test_s4_image_between_headings_ends_heading_run(corpus):
    lines = clean_lines(["## 1 A", "", "<!-- image -->", "", "## 2 B", "text", "## 3 C", "", "## 4 D", "more"], [], {})
    secs = parse_sections(lines, "")
    assert [(s.title, s.has_figure) for s in secs] == [("1 A", True), ("2 B", False), ("3 C > 4 D", False)]
    _, chunks, _, _ = corpus
    fig = [c for c in chunks if c["has_figure"]]
    assert len(fig) == 7 and all(c["text"].startswith("## ") and "\n" not in c["text"] for c in fig)
    # P1 item 42: Method 37/35 share a body with no image between, so they stay one run
    assert any(c["section_headings"][:1] == ["17.6.5.9  Method 37: 當前位置歸原"] and len(c["section_headings"]) == 2 for c in chunks)


def test_s4_toc_list_excluded_and_empty_section_has_no_chunk(tmp_path, corpus):
    later = {ingest.squash_title(t) for t in ["4.1 Basic", "4.2 一、 Download", "4.2.1  2.1 Upload initiate"]}
    toc = Block("s000:b000", "paragraph", "- Basic\n- 一、 Download\n  - 2.1 Upload initiate")
    assert ingest.is_toc_list(toc, later)
    assert not ingest.is_toc_list(Block("s0:b0", "paragraph", "- Basic\n- Other"), later)  # every item must match
    assert not ingest.is_toc_list(Block("s0:b0", "paragraph", "- Basic"), later)  # two or more items
    assert not ingest.is_toc_list(Block("s0:b0", "paragraph", "intro\n- Basic\n- 一、 Download"), later)
    rep, chunks, _, _ = corpus
    assert sum(x["doc_id"] == "canopen" for x in rep["excluded_blocks"]) == 11 and len(rep["headings_without_chunk"]) == 7
    assert "## 17 CIA402" in {h["heading"] for h in rep["headings_without_chunk"]}
    by_title = {c["section_title"]: c for c in chunks}
    assert by_title["9 DEV OD"]["text"].startswith("## 9 DEV OD\n\nCANopen Object Dictionary of DEV drives.")
    assert "- General communication objects" not in by_title["9 DEV OD"]["text"]
    assert by_title["16 Dexmart PDO Mapping"]["text"].count("MultiCMD PDO Mapping") >= 1  # ch16 body stays


def test_s4_preamble_split_roles_and_joins(corpus):
    def L(t, role):
        ln = ingest.Line(t)
        ln.role = role
        return ln
    pre = ingest.Section("", "preamble", lines=[L("| Spec A | Spec A |", "spec"), L("|---|---|", "spec"), "",
                                                 L("12±1", "drawing"), "", L("Note", "header:0"), "",
                                                 L("- 1.first", "header:0"), "", L("wrapped tail.", "header:0"), "",
                                                 L("SHEET 1/1", "drawing")])
    secs = ingest.split_preamble(pre)
    assert [(s.title, s.title_source, s.kind) for s in secs] == [
        ("Spec A", "table_header", None), ("圖面", "generated", "drawing"), ("Note", "preamble_header", None)]
    assert secs[1].lines == ["12±1", "", "SHEET 1/1"] and secs[2].lines == ["Note", "", "- 1.first", "wrapped tail."]
    assert ingest.split_preamble(ingest.Section("", "preamble", lines=["x"]))[0].lines == ["x"]  # no roles: unchanged
    _, chunks, _, _ = corpus
    note = [c for c in chunks if c["doc_id"] == "pji106" and c["section_title"] == "Note"]
    assert len(note) == 1 and "the maximum\noperating speed" in note[0]["text"]
    titles = {(c["doc_id"], c["section_index"]): c["section_title"] for c in chunks}
    assert titles[("pji57", 0)] == titles[("pji106", 0)] == "模組規格(Module SPEC.)" and titles[("pji78", 0)] == "規格(SPEC.)"
    assert [c["section_title"] for c in chunks if c["doc_id"] == "pji78" and c["section_title_source"] == "preamble_header"] == [
        "接頭形式依不同驅動器搭配不同型式為主"]


def test_s4_continued_tables_merge_only_on_same_header_and_adjacent_pages(corpus):
    def T(bid, text, pages):
        rows = text.split("\n")
        return Block(bid, "table", text, line_pages=[pages] * len(rows))
    a = T("s0:b0", "| Object Description | Object Description | Type |\n|---|---|---|\n| 6063h | pos | i32 |", (3, 3))
    b = T("s0:b1", "| Object | Description | Type |\n|---|---|---|\n| 6068h | win | u16 |", (4, 4))
    st = {}
    m = ingest.merge_continued_tables([a, b], st)
    assert len(m) == 1 and m[0].text.endswith("| 6063h | pos | i32 |\n| 6068h | win | u16 |") and m[0].merged_block_ids == ["s0:b1"]
    assert st == {"continued_table_merged": 1}
    far = T("s0:b1", b.text, (6, 6))  # not on the same or next page
    other = T("s0:b1", "| RPDO2 | Value | Type |\n|---|---|---|\n| x | y | z |", (4, 4))
    pipes = T("s0:b1", "| Object \\| Description | Type |\n|---|---|\n| x | y |", (4, 4))  # 2 columns: \| is literal
    for c in (far, other, pipes):
        assert len(ingest.merge_continued_tables([a, c], {})) == 2
    rep, chunks, _, _ = corpus
    assert sum(r["structuring"].get("continued_table_merged", 0) for r in rep["revisions"]) == 25
    assert not any(b["merged_block_ids"] for c in chunks if c["section_title"] == "17.12.4 4. PDO" for b in c["block_lineage"])
    assert any(c["section_title"] == "17.12.4 4. PDO" for c in chunks)


def test_s4_letter_items_nest_and_code_fence_is_atomic(corpus):
    st = {}
    out = ingest.nest_letter_items(["1. one", "- a. x", "- b. y", "2. two", "- c. z", "", "- a. alone"], st)
    assert out == ["1. one", "  - a. x", "  - b. y", "2. two", "  - c. z", "", "- a. alone"] and st == {"nested_letter_item": 3}
    blocks = parse_blocks(["intro", "```", "CAN ID : x", "", "motor_id:", "```", "after"], 0)
    assert [(b.kind, b.text) for b in blocks] == [("paragraph", "intro"), ("code", "```\nCAN ID : x\n\nmotor_id:\n```"),
                                                  ("paragraph", "after")]
    rep, chunks, blocks, _ = corpus
    assert rep["revisions"][0]["structuring"]["nested_letter_item"] == 9
    assert all(b["text"].startswith("```") and b["text"].endswith("```") for b in blocks if b["kind"] == "code")
    assert any("motor_id 設定範圍" in b["text"] and "CAN ID : motor_id" in b["text"] for b in blocks if b["kind"] == "code")


def test_s4_cross_references_metadata_only(corpus):
    idx = {ingest.ref_key("4.4 三、 Abort SDO transfer protocol ( 中斷 SDO 傳輸 )"): 7, ingest.ref_key("5 PDO ( Process Data Object ) 通訊"): 9}
    refs, miss = ingest.cross_references("請參考 Abort SDO transfer protocol | 細節請參考 PDO 通訊 ) 見上 參考值 見 Other list (CMD)", idx)
    assert refs == [7, 9] and miss == ["見 Other list (CMD)"]
    rep, chunks, blocks, _ = corpus
    assert sum(len(b["references"]) > 0 for b in blocks) == 4
    assert {u["phrase"] for u in rep["unmatched_references"]} >= {"請見 Multi-drive 指令列表 (CMD)", "see object 60FAh"}


def test_s4_preamble_toc_title_excluded_not_drawing(corpus):
    import pipeline
    lines = ["| Spec | Spec |", "|---|---|", "| a | 1 |", "", "12±1", "", "內容", "", "| Summary ....... 1 |", "", "## Summary"]
    roles = dict(pipeline.preamble_roles(lines, {"texts": []}))
    assert roles == {1: "spec", 2: "spec", 3: "spec", 5: "drawing", 7: "toc", 9: "toc"}
    rep, chunks, _, _ = corpus
    assert {(x["doc_id"], x["reason"]) for x in rep["excluded_blocks"] if x["doc_id"].startswith("pji")} == {("pji57", "toc"), ("pji106", "toc")}
    assert not any("內容" == ln for c in chunks if c["doc_id"].startswith("pji") for ln in c["text"].split("\n"))
    assert all(c["pages"] for c in chunks)


def test_s4_review_round1_regressions():
    """Code review 2026-10-22 (reviews/2026-10-22-S4.md): each probe that failed before the fix."""
    import pipeline
    # 🔴 a preamble line with no role raises instead of vanishing; running headers do not end the preamble
    def L(t, role=None):
        ln = ingest.Line(t)
        ln.role = role
        return ln
    with pytest.raises(ingest.PageMapError):
        ingest.split_preamble(ingest.Section("", "preamble", lines=[L("| S | S |", "spec"), "", L("orphan text"), "", L("12", "drawing")]))
    lines = ["| S | S |", "|---|---|", "", "## Running Header", "", "text after header", "", "## Real"]
    assert dict(pipeline.preamble_roles(lines, {"texts": []}, {4})) == {1: "spec", 2: "spec", 6: "drawing"}
    # 🟡 a TOC before the spec table is never the spec table
    roles = dict(pipeline.preamble_roles(["| Intro ...... 1 |", "|---|", "", "| Spec | v |", "|---|---|", "| a | 1 |", "", "## H"], {"texts": []}))
    assert roles[1] == "toc" and roles[4] == roles[6] == "spec"
    # 🟡 `## ` and letter items inside a fence are code
    secs = parse_sections(["## Ex", "```", "## comment", "x = 1", "", "y = 2", "```", "", "after"], "")
    assert len(secs) == 1 and [b.kind for b in parse_blocks(secs[0].lines, 0)] == ["code", "paragraph"]
    assert ingest.nest_letter_items(["```", "1. foo", "- a. bar", "```"], {}) == ["```", "1. foo", "- a. bar", "```"]
    assert pipeline.heading_lines(["## A", "```", "## not", "```", "## B"], set()) == [(1, "A"), (5, "B")]
    # 🟡 reference keywords need a word boundary; 請參考/請見 anywhere
    idx = {ingest.ref_key("Wiring"): 5}
    for t in ("意見：Wiring", "常見 Wiring", "僅供參考：Wiring", "We oversee Wiring", "I prefer to Wiring"):
        assert ingest.cross_references(t, idx) == ([], []), t
    for t in ("詳細內容請參考：Wiring", "請見 Wiring", "( 見 Wiring )", "see Wiring", "refer to Wiring"):
        assert ingest.cross_references(t, idx)[0] == [5], t
    # 🟢 rag-reviewer: text after a bracket still compares
    assert ingest.cross_references("請參考 4 SDO ( Service Data Object ) 通訊", {ingest.ref_key("4 SDO ( Service Data Object ) 通訊"): 4})[0] == [4]
    # 🟢 decimals are not number prefixes; literal pipe in the spec title; unlevelled headings pop
    assert ingest.squash_title("3.3V") == "3.3V" and ingest.first_cell(r"| A \| B | C |") == r"A \| B"
    st = []
    assert [ingest.section_path(st, [h]) for h in ("## A", "## B", "## C")] == [["A"], ["B"], ["C"]]


def test_s4_level_mismatches_reach_report(tmp_path):
    md = tmp_path / "doc.md"
    md.write_text("## 1.2 X\n\ntext\n", encoding="utf-8")
    (tmp_path / "doc.md.sections.json").write_text(json.dumps({
        "markdown_sha256": ingest.sha256_file(md), "levels": [[1, 1, "pdf_tag"]], "level_mismatches": [[1, "1.2 X", 1, 2]]}),
        encoding="utf-8")
    (tmp_path / "corpus.json").write_text(json.dumps({"approvers": [], "documents": [{
        "doc_id": "d", "version": "v", "is_current": True, "enabled": True, "title": "D", "format": "docling",
        "markdown": "doc.md", "source_pdf": "x.pdf", "repeated_headings": []}]}), encoding="utf-8")
    rep = ingest.ingest(tmp_path / "corpus.json", tmp_path / "out")
    assert rep["level_mismatches"] == [{"doc_id": "d", "version": "v", "source_path": "doc.md", "line": 1,
                                        "heading": "1.2 X", "tag_level": 1, "numbering_depth": 2}]


def test_s4_fence_side_effects(tmp_path):
    """Code review round 2: a fenced `## ` in a preamble gets a role, not a crash; an unclosed fence warns."""
    lines = ingest.apply_levels(["```", "## code", "```", "## H"], {"levels": [[4, 1, "top"]], "preamble": [[1, "drawing"], [2, "drawing"], [3, "drawing"]]})
    assert lines[1].role == "drawing"
    md = tmp_path / "doc.md"
    md.write_text("## A\n\n```\ncode\n## B\n", encoding="utf-8")
    (tmp_path / "corpus.json").write_text(json.dumps({"approvers": [], "documents": [{
        "doc_id": "d", "version": "v", "is_current": True, "enabled": True, "title": "D", "format": "docling",
        "markdown": "doc.md", "source_pdf": "x.pdf", "repeated_headings": []}]}), encoding="utf-8")
    rep = ingest.ingest(tmp_path / "corpus.json", tmp_path / "out")
    assert any("unclosed code fence" in w for w in rep["warnings"])


def test_s5_table_glue_and_tail():
    import collections
    para = lambda i, n: Block(f"s0:b{i:03d}", "paragraph", "p" * n)  # noqa: E731
    table = lambda i, rows: Block(f"s0:b{i:03d}", "table", "| a | b |\n|---|---|\n" + "\n".join(["| x | y |"] * rows))  # noqa: E731
    st = collections.Counter()
    # the intro (b001) would end chunk 0; it moves to the table's chunk
    ch = chunk_blocks([para(0, 900), para(1, 50), table(2, 80)], ["## H"], soft=1500, stats=st)
    assert ch[0]["block_ids"] == ["s0:b000"] and ch[1]["block_ids"] == ["s0:b001", "s0:b002"]
    assert st["intro_glued"] == 1 and all(len(c["text"]) <= HARD_LIMIT for c in ch)
    # a long paragraph before a table is not an intro
    ch = chunk_blocks([para(0, 900), para(1, 400), table(2, 80)], ["## H"], soft=1500)
    assert ch[0]["block_ids"] == ["s0:b000", "s0:b001"]
    # intro alone in its chunk: the table joins it when the hard limit allows
    st = collections.Counter()
    ch = chunk_blocks([table(0, 150), para(1, 20), table(2, 150)], ["## H"], soft=1500, stats=st)
    assert [c["block_ids"] for c in ch] == [["s0:b000"], ["s0:b001", "s0:b002"]] and st["intro_glued"] == 1
    # glue skipped when intro + table cannot fit the block limit
    st = collections.Counter()
    big = Block("s0:b002", "table", "| a |\n|---|\n" + "\n".join(["| " + "z" * 40 + " |"] * 66))
    assert len(big.text) <= HARD_LIMIT - 6 < len(big.text) + 2 + 200
    ch = chunk_blocks([para(0, 900), para(1, 200), big], ["## H"], soft=1500, stats=st)
    assert st["glue_skipped"] == 1 and ch[0]["block_ids"][-1] == "s0:b001"
    # a tiny last chunk joins the previous one; not when that breaks the hard limit
    st = collections.Counter()
    ch = chunk_blocks([table(0, 150), para(1, 34)], ["## H"], soft=1500, stats=st)
    assert len(ch) == 1 and ch[0]["block_ids"] == ["s0:b000", "s0:b001"] and st["tail_merged"] == 1
    ch = chunk_blocks([para(0, 2900), para(1, 200)], ["## H"], soft=1500)
    assert len(ch) == 2


def test_s5_page_split():
    pb = lambda i, p: Block(f"s0:b{i:03d}", "paragraph", "p" * 300, line_pages=[(p, p)])  # noqa: E731
    blocks = [pb(0, 1), pb(1, 2), pb(2, 3), pb(3, 4)]
    assert len(chunk_blocks(blocks, ["## H"])) == 1
    ch = chunk_blocks(blocks, ["## H"], page_split=True)
    assert all(c["pages"][1] - c["pages"][0] + 1 <= 2 for c in ch)
    # one block spanning 3 pages stays whole
    wide = Block("s0:b000", "table", "| a |\n|---|\n| x |", line_pages=[(5, 5), (6, 6), (7, 7)])
    assert chunk_blocks([wide], ["## H"], page_split=True)[0]["pages"] == [5, 7]


def test_s5_real_corpus_glue():
    import json as _json
    rep = _json.loads((Path(__file__).parent / "index" / "report.json").read_text("utf-8"))
    assert rep["chunking_config"] == {"soft": SOFT_LIMIT, "hard": HARD_LIMIT, "page_split": False}
    count = lambda k: sum(r["chunking"].get(k, 0) for r in rep["revisions"])  # noqa: E731
    assert (count("intro_glued"), count("tail_merged"), count("glue_skipped")) == (14, 7, 0)


def test_s5_parent_child_units():
    import retrieve
    c = lambda n, text, ov=None: {"chunk_id": f"d:v:s001:c{n:03d}", "doc_id": "d", "version": "v", "section_index": 1,  # noqa: E731
                                  "text": text, "overlap_block_id": ov, "overlap_chars": 0, "section_headings": ["H"]}
    chunks = [c(0, "## H\n\nalpha\n\nbeta"), c(1, "beta\n\ngamma", "s001:b001"), c(2, "delta 15A")]
    chunks[1]["overlap_chars"] = 4
    u = retrieve.section_units(chunks)[("d", 1)]
    assert u["text"] == "## H\n\nalpha\n\nbeta\n\ngamma\n\ndelta 15A" and u["chunk_id"] == "d:v:s001"
    blocks = [{"doc_id": "d", "section_index": 1, "block_id": f"s001:b{i:03d}", "text": t, "excluded": None}
              for i, t in enumerate(["alpha", "beta", "gamma", "delta 15A"])]
    blocks.append({"doc_id": "d", "section_index": 1, "block_id": "s001:b009", "text": "15A toc", "excluded": "toc"})
    pc = retrieve.ParentChild(chunks, blocks, retrieve.Analyzer())
    hits = pc.search("15A")
    assert len(hits) == 1 and hits[0][1]["text"] == u["text"]  # one unit per section; excluded block not a child
    assert all(not k["chunk_id"].endswith("b009") for k in pc.lane.chunks)


def test_s5_section_units_repeated_blocks():
    # code review: overlap block equal to its neighbours must not eat a new block
    blocks = [Block("s0:b000", "paragraph", "A" * 700)] + [Block(f"s0:b00{i}", "paragraph", "X" * 300) for i in (1, 2, 3)]
    blocks.append(Block("s0:b004", "paragraph", "Y" * 100))
    ch = chunk_blocks(blocks, ["## H"], soft=1500)
    rows = [{**c, "chunk_id": f"d:v:s000:c{n:03d}", "doc_id": "d", "version": "v", "section_index": 0} for n, c in enumerate(ch)]
    import retrieve
    assert retrieve.section_units(rows)[("d", 0)]["text"] == "## H\n\n" + "\n\n".join(b.text for b in blocks)


def test_bv1_holdout_sealed_in_results():
    # MILESTONES BV1 rule 7: result files keep holdout aggregates only, never holdout ids or rows
    import json as _json
    import retrieve
    hold = {q["id"] for q in benchmark.load_jsonl(retrieve.HOLDOUT)}
    assert len(hold) == 50 and len(benchmark.load_jsonl(benchmark.BENCH)) >= 100
    for name in ("B0.json", "B1.json", "S5.json", "S6.json", "S7.json", "S8.json", "S9.json"):
        text = (Path(__file__).parent / "eval" / "results" / name).read_text("utf-8")
        assert not any(f'"{i}"' in text for i in hold), name
    b1 = _json.loads((Path(__file__).parent / "eval" / "results" / "B1.json").read_text("utf-8"))
    assert all("rows" not in r["holdout"] for r in b1["configs"].values())
    assert retrieve.seal({"overall": 1, "rows": [], "non_answerable": []}) == {"overall": 1}


# ------------------------------------------------------------- S6 B4 routing
def _meta_chunk(doc, sec, text, product=None, doc_type="product_spec", audience="external"):
    return {**_fake_chunk(doc, sec, text=text), "product_id": product, "doc_type": doc_type,
            "audience": audience, "title": f"{doc} title", "section_path": [f"{doc} section"]}


def test_s6_access_control_fail_closed(tmp_path, monkeypatch):
    # S6.3: internal, third-party and unlabeled chunks never reach an external index
    import retrieve
    rows = [_meta_chunk("pji57", 0, "torque spec", "pji57"),
            _meta_chunk("secret", 0, "zebra internal", doc_type="protocol", audience="internal"),
            _meta_chunk("rebot", 0, "zebra thirdparty", doc_type="third_party"),
            {**_fake_chunk("old", 0, text="zebra unlabeled")},
            _meta_chunk("typo", 0, "zebra typo", doc_type="third-party"),
            _meta_chunk("todo", 0, "zebra todo", doc_type="TODO")]
    p = tmp_path / "chunks.jsonl"
    p.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    monkeypatch.setattr(benchmark, "CHUNKS", p)
    vis = retrieve.load_chunks()
    assert [c["doc_id"] for c in vis] == ["pji57"]
    assert retrieve.BM25(vis).search("zebra") == []
    with pytest.raises(ValueError):
        retrieve.visible(rows, "internal")


def test_s6_every_index_build_is_filtered():
    # S6.3: retrieval code reads chunks only through load_chunks / visible
    src = (Path(__file__).parent / "retrieve.py").read_text("utf-8")
    assert src.count("load_jsonl(benchmark.CHUNKS)") == 1  # inside load_chunks
    assert "visible(benchmark.load_jsonl(out" in src  # S5 variant indexes
    emb = (Path(__file__).parent / "embed.py").read_text("utf-8")  # S8.3: the path that sends text to an API
    assert "retrieve.load_chunks()" in emb and "CHUNKS)" not in emb.replace("CHUNKS.with_name", "")


def test_s6_product_filter():
    import retrieve
    ch = [_meta_chunk("pji78", 0, "torque torque torque rated", "pji78"),
          _meta_chunk("pji57", 0, "torque rated", "pji57"),
          _meta_chunk("canopen", 0, "torque object", doc_type="protocol")]
    on = retrieve.BM25(ch, analyzer=retrieve.Analyzer(("product_filter",)))
    off = retrieve.BM25(ch)
    # filter before the cut: k=1 still returns the named product, not the higher-scoring other one
    assert off.search("PJI57 torque", k=1)[0][1]["doc_id"] == "pji78"
    assert on.search("PJI57 torque", k=1)[0][1]["doc_id"] != "pji78"
    assert {c["doc_id"] for _, c in on.search("PJI57 torque")} == {"pji57", "canopen"}  # protocol kept
    assert on.last_route == {"products": ["pji57"], "filtered": True}
    assert {c["doc_id"] for _, c in on.search("OMJ1 和 OMS1 torque")} == {"pji57", "pji78", "canopen"}
    assert on.search("torque") == off.search("torque") and on.last_route["filtered"] is False
    assert on.search("pji570 torque") == off.search("pji570 torque")  # token boundary, no false route


def test_s6_prefix_search_only():
    import retrieve
    c = _meta_chunk("pji57", 0, "rated")
    assert "title" in retrieve.Analyzer(("prefix",)).chunk(c) and "title" not in retrieve.Analyzer().chunk(c)
    assert c["text"] == "rated"


def test_s6_metadata_on_real_chunks():
    rows = benchmark.load_jsonl(benchmark.CHUNKS)
    assert all(c["audience"] == "external" and c["doc_type"] in ("product_spec", "protocol") for c in rows)
    assert all((c["product_id"] is not None) == (c["doc_type"] == "product_spec") for c in rows)
    assert {c["product_id"] for c in rows} == {None, "pji57", "pji78", "pji106"}


def test_s6_registry_product_id_rule(tmp_path):
    e = {"doc_id": "d", "version": "v", "owner": "o", "origin": "x", "classification": "public",
         "audience": "external", "doc_type": "protocol", "pdf_sha256": "", "source_pdf": "missing.pdf"}
    rule = "product_id is required for doc_type product_spec and not allowed otherwise"
    assert rule not in pipeline.registry_problems(e, tmp_path)
    assert rule in pipeline.registry_problems({**e, "product_id": "pji57"}, tmp_path)
    assert rule in pipeline.registry_problems({**e, "doc_type": "product_spec"}, tmp_path)
    assert rule not in pipeline.registry_problems({**e, "doc_type": "product_spec", "product_id": "pji57"}, tmp_path)
    assert "product_id 'nope' not in product_registry.json" in pipeline.registry_problems(
        {**e, "doc_type": "product_spec", "product_id": "nope"}, tmp_path)
    for bad in (None, "", " "):
        assert rule in pipeline.registry_problems({**e, "doc_type": "product_spec", "product_id": bad}, tmp_path)
        assert rule in pipeline.registry_problems({**e, "product_id": bad}, tmp_path)


# ------------------------------------------------------------- S7 CLI
def test_s7_retrieve_matches_benchmark_path_and_trace_adds_up():
    import retrieve
    ix = retrieve.BM25(retrieve.load_chunks(), analyzer=retrieve.Analyzer(retrieve.DEFAULT))
    for dq in benchmark.load_jsonl(benchmark.BENCH)[::17]:  # the CLI path ranks exactly like the benchmark path
        got = retrieve.retrieve(dq["question"], dense=None)
        assert [h["chunk_id"] for h in got["hits"]] == [c["chunk_id"] for _, c in ix.search(dq["question"])]
    q = "OMS1 的額定扭力是多少"
    res = retrieve.retrieve(q, dense=None)  # BM25 alone: term parts add up to the score
    for h in res["hits"]:
        assert abs(sum(h["terms"].values()) - h["score"]) < 1e-3
    t = res["trace"]
    assert t["route"] == {"products": ["pji78"], "filtered": True} and t["audience"] == "external"
    assert t["candidates"]["after_filter"] < t["candidates"]["before_filter"]
    assert "#product:pji78" in t["query_tokens"]
    with pytest.raises(ValueError):
        retrieve.retrieve(q, k=0)


def test_s7_cli_output_and_prompt(capsys, fake_rerank):
    import cli
    import retrieve
    q = "PJI57 的額定轉矩是多少？"  # a dev question: its vector is stored, so no encoder is needed here
    res = retrieve.retrieve(q, k=3)
    cli.main([q, "-k", "3"])
    out = capsys.readouterr().out
    assert all(h["chunk_id"] in out for h in res["hits"]) and "why" not in out
    cli.main([q, "-k", "3", "--trace"])
    out = capsys.readouterr().out
    assert "route: pji57; filtered: True" in out and out.count("why (bm25):") == 3
    assert "fusion: RRF k=60 over bm25 + granite:prefix" in out and out.count("lanes:") == 3
    cli.main([q, "-k", "3", "--prompt"])
    out = capsys.readouterr().out
    assert out.startswith(cli.RULES) and out.rstrip().endswith(f"客戶問題：{q}")
    assert all(f"[{h['chunk_id']}]" in out and h["text"] in out for h in res["hits"])


def test_s7_cli_never_calls_network():
    src = (Path(__file__).parent / "cli.py").read_text("utf-8") + (Path(__file__).parent / "retrieve.py").read_text("utf-8")
    assert not any(m in src for m in ("urllib", "http.client", "requests", "socket", "anthropic", "google.genai"))


# ------------------------------------------------------------- S8 dense lanes
def _toy_store(chunks, vecs, queries):
    import retrieve
    st = {retrieve.emb_key("document", c["text"]): v for c, v in zip(chunks, vecs)}
    st.update({retrieve.emb_key("query", q): v for q, v in queries.items()})
    return st


def test_s8_dense_cosine_ties_and_filter():
    import retrieve
    ch = [_meta_chunk("pji78", 0, "b", "pji78"), _meta_chunk("pji57", 0, "a", "pji57"),
          _meta_chunk("canopen", 0, "c", doc_type="protocol")]
    st = _toy_store(ch, [[1.0, 0.0], [0.0, 2.0], [3.0, 0.0]], {"x": [1.0, 0.0], "PJI57 x": [1.0, 0.0]})
    d = retrieve.Dense(ch, st)
    # cosine (not dot): pji78 and canopen tie at 1.0, chunk_id breaks the tie; pji57 is orthogonal
    assert [(round(s, 6), c["doc_id"]) for s, c in d.search("x")] == [(1.0, "canopen"), (1.0, "pji78"), (0.0, "pji57")]
    # product filter before the cut: the named product survives k=2, the other product is dropped
    assert [c["doc_id"] for _, c in d.search("PJI57 x", k=2)] == ["canopen", "pji57"]
    assert d.last_route == {"products": ["pji57"], "filtered": True}
    with pytest.raises(KeyError):  # an unembedded question fails loudly, never silently scores 0
        d.search("never embedded")


def test_s8_dense_access_control(tmp_path, monkeypatch):
    import retrieve
    rows = [_meta_chunk("pji57", 0, "a", "pji57"), _meta_chunk("rebot", 0, "z", doc_type="third_party")]
    p = tmp_path / "chunks.jsonl"
    p.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    monkeypatch.setattr(benchmark, "CHUNKS", p)
    d = retrieve.Dense(retrieve.load_chunks(), _toy_store(rows, [[1.0], [1.0]], {"q": [1.0]}))
    assert [c["doc_id"] for _, c in d.search("q")] == ["pji57"]


def test_s8_embed_cache_skips_stored_texts(tmp_path):
    import embed
    path = tmp_path / "vectors.jsonl"
    embed.append(path, [(embed.key("document", "old"), [0.5, 0.25])])
    have = embed.load_store(path)
    assert embed.pending({"document": ["old", "new"], "query": ["old"]}, have) == {"document": ["new"], "query": ["old"]}
    assert "old" not in path.read_text("utf-8")  # the store keeps hashes and vectors only



def test_s8_parent_child_dense_lane_reports_route():
    # S8.6: _run_ix records ix.last_route, so ParentChild must pass on its lane's route
    import retrieve
    c = {"chunk_id": "d:v:s001:c000", "doc_id": "d", "version": "v", "section_index": 1, "text": "## H\n\nalpha",
         "overlap_block_id": None, "overlap_chars": 0, "section_headings": ["H"], "product_id": "pji57",
         "title": "T", "section_path": ["H"]}
    blocks = [{"doc_id": "d", "section_index": 1, "block_id": "s001:b000", "text": "alpha", "excluded": None}]
    kids = retrieve.children([c], blocks)[1]
    st = _toy_store(kids, [[1.0]] * len(kids), {"PJI57 alpha": [1.0]})
    pc = retrieve.ParentChild([c], blocks, lane=lambda k: retrieve.Dense(k, st))
    hits = pc.search("PJI57 alpha")
    assert [h[1]["chunk_id"] for h in hits] == ["d:v:s001"]
    assert pc.last_route == {"products": ["pji57"], "filtered": True}


# ------------------------------------------------------------- S9 fusion
class _Lane:
    def __init__(self, ids, route=None):
        self.ids, self.last_route = ids, route or {"products": [], "filtered": False}

    def search(self, query, k=6):
        return [(1.0, {"chunk_id": i}) for i in self.ids[:k]]


def test_s9_rrf_order_ties_and_single_lane_hits():
    import retrieve
    f = retrieve.Fused(_Lane(["a", "b", "c"]), _Lane(["b", "d", "a"]))
    hits = f.search("q", k=6)
    ids = [c["chunk_id"] for _, c in hits]
    # b: 1/62 + 1/61 > a: 1/61 + 1/63; then d (rank 2 in one lane) ties nothing, c (rank 3 in one lane) last
    assert ids == ["b", "a", "d", "c"]
    assert f.last_ranks["d"] == {1: 2} and f.last_ranks["a"] == {0: 1, 1: 3}
    g = retrieve.Fused(_Lane(["y"]), _Lane(["x"]))  # equal RRF scores: chunk_id breaks the tie
    assert [c["chunk_id"] for _, c in g.search("q")] == ["x", "y"]


def test_s9_fusion_keeps_filter_and_access_control(tmp_path, monkeypatch):
    import retrieve
    rows = [_meta_chunk("pji57", 0, "alpha", "pji57"), _meta_chunk("pji78", 0, "alpha", "pji78"),
            _meta_chunk("canopen", 0, "alpha", doc_type="protocol"), _meta_chunk("rebot", 0, "alpha", doc_type="third_party")]
    p = tmp_path / "chunks.jsonl"
    p.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    monkeypatch.setattr(benchmark, "CHUNKS", p)
    ch = retrieve.load_chunks()
    st = _toy_store(ch, [[1.0]] * len(ch), {"PJI57 alpha": [1.0]})
    f = retrieve.Fused(retrieve.BM25(ch, analyzer=retrieve.Analyzer(retrieve.CONFIGS["S7-adopted"])),
                       retrieve.Dense(ch, st))
    docs = sorted(c["doc_id"] for _, c in f.search("PJI57 alpha"))
    assert docs == ["canopen", "pji57"]  # other product filtered in both lanes, third party never visible
    assert f.last_route == {"products": ["pji57"], "filtered": True}


def test_s9_tie_group_bootstrap():
    import retrieve
    row = lambda i, rr: {"id": f"q{i}", "evidence_rr": rr}  # noqa: E731
    a = [row(i, 1.0) for i in range(40)]
    b = [row(i, 1.0 if i % 10 else 0.5) for i in range(40)]  # slightly worse on 4 of 40
    c = [row(i, 0.0) for i in range(40)]  # far worse
    t = retrieve.tie_group({"a": a, "b": b, "c": c}, n=2000)
    assert t["best"] == "a" and "c" not in t["tied"] and t["intervals"]["c"] == [-1.0, -1.0]
    assert t == retrieve.tie_group({"a": a, "b": b, "c": c}, n=2000)  # seeded: deterministic


def test_s8_models_pinned():
    import retrieve
    assert retrieve.S8_MODELS == ("e5-small", "bge-m3", "qwen3", "gemini")  # S9 models never change S8.json


# ------------------------------------------------------------- S9.6 fused answer path
def test_s96_retrieve_default_is_the_benchmarked_fused_lane():
    import retrieve
    assert retrieve.DEFAULT_DENSE == "granite"
    chunks = retrieve.load_chunks()
    lane = retrieve.Fused(retrieve.BM25(chunks, analyzer=retrieve.Analyzer(retrieve.DEFAULT)),
                          retrieve.Dense(chunks, retrieve.load_vectors("granite"), prefix=True, switches=retrieve.DEFAULT))
    for dq in benchmark.load_jsonl(benchmark.BENCH)[::17]:  # the answer path ranks exactly like S9's bm25+granite
        got = retrieve.retrieve(dq["question"], rerank=None)  # the pre-rerank fused lane (DEFAULT_RERANK reorders it; see the Rerank tests)
        assert [h["chunk_id"] for h in got["hits"]] == [c["chunk_id"] for _, c in lane.search(dq["question"])]
        for h in got["hits"]:  # trace: the RRF score is the sum over the lanes that ranked the hit
            assert set(h["lanes"]) == {"bm25", "granite:prefix"} and any(h["lanes"].values())
            assert abs(sum(1 / (60 + r) for r in h["lanes"].values() if r) - h["score"]) < 1e-4
        assert got["trace"]["fusion"] == {"lanes": ["bm25", "granite:prefix"], "rrf_k": 60, "depth": 50}


def test_s96_new_question_uses_the_local_encoder_only_when_not_stored():
    import retrieve
    chunks = [{"chunk_id": "a", "text": "x"}, {"chunk_id": "b", "text": "y"}]
    store = {retrieve.emb_key("document", "x"): [1.0, 0.0], retrieve.emb_key("document", "y"): [0.0, 1.0],
             retrieve.emb_key("query", "stored"): [1.0, 0.1]}
    calls = []
    d = retrieve.Dense(chunks, store, product_filter=False, encode=lambda q: calls.append(q) or [0.1, 1.0])
    assert [c["chunk_id"] for _, c in d.search("stored")] == ["a", "b"] and calls == []
    assert [c["chunk_id"] for _, c in d.search("new")] == ["b", "a"] and calls == ["new"]
    with pytest.raises(KeyError):
        retrieve.Dense(chunks, store, product_filter=False).search("new")


@pytest.mark.skipif(importlib.util.find_spec("sentence_transformers") is None, reason="needs .venv")
def test_s96_live_encoder_matches_stored_vectors():
    import embed
    import retrieve
    enc, store = embed.query_encoder("granite"), retrieve.load_vectors("granite")
    for dq in benchmark.load_jsonl(benchmark.BENCH)[:3]:
        a, b = retrieve._unit(enc(dq["question"])), retrieve._unit(store[retrieve.emb_key("query", dq["question"])])
        assert sum(x * y for x, y in zip(a, b)) > 0.999


def test_s96_new_question_without_torch_says_use_venv(monkeypatch):
    import embed
    import retrieve
    def no_torch(model):
        raise ImportError("No module named 'torch'")
    monkeypatch.setattr(embed, "query_encoder", no_torch)
    retrieve._encoder.cache_clear()
    with pytest.raises(SystemExit, match=r"\.venv/bin/python"):
        retrieve._encoder("granite")
    retrieve._encoder.cache_clear()


@pytest.mark.skipif(importlib.util.find_spec("psutil") is None, reason="needs psutil (.venv)")
def test_live_encoder_refuses_when_memory_is_short(monkeypatch):
    import types
    import embed
    import psutil
    monkeypatch.setattr(psutil, "virtual_memory", lambda: types.SimpleNamespace(available=0))
    monkeypatch.setattr(psutil.Process, "memory_info", lambda self: types.SimpleNamespace(rss=0))
    with pytest.raises(SystemExit, match="refusing to load .*close other programs"):
        embed.query_encoder("granite")  # refused before torch is imported or any weights load


# ------------------------------------------------------------- BV2 tooling
def _bq(i, ev, doc="pji57", sec=0, notes="", ids=(), question="q?"):
    return {"id": i, "question": question, "notes": notes, "entities": {"identifiers": list(ids), "products": []},
            "relevant": [{"doc_id": doc, "section_index": sec, "evidence": ev}]}


def test_bv2_overlap_is_per_section_with_min_length():
    dev = [_bq("bv0-001", "額定轉矩"), _bq("bv2-001", "額定轉矩 (Rated Torque) [N.m] | 5")]
    ho = [_bq("ho3-001", "額定轉矩 (Rated Torque) [N.m] | 5 Nm"),      # contains a dev string in the same section
          _bq("ho3-002", "額定轉矩 (Rated Torque) [Nm] | 6", doc="pji78"),  # other document: not an overlap
          _bq("ho3-003", "額定轉矩 abc", sec=0)]                          # contains a 4-char dev string: too short
    assert benchmark.overlap(ho, dev) == ["ho3-001: bv2-001"]


def test_bv2_problems_and_sealed_validate_output(tmp_path, capsys, monkeypatch):
    chunks = [{"doc_id": "canopen", "section_index": 3, "text": "SDO 回應 0x581 與 0706h"}]
    qs = [_bq("bv2-001", "SDO 回應 0x581", doc="canopen", sec=3, notes="role:customer doc_form:0706h",
              question="706h 是什麼？", ids=("706h",)),
          _bq("bv2-002", "短", doc="canopen", sec=3, ids=("mit",)),
          _bq("bv0-009", "短", doc="canopen", sec=3),                     # v1 question: BV2 rules do not apply
          _bq("bv2-003", "SDO 回應 0x581", doc="canopen", sec=3, question="0x60A8 的單位？", ids=("6", "A8", "x6")),
          _bq("bv2-004", "SDO 回應 0x581", doc="canopen", sec=3, question="0x60A8的單位？", ids=("0x60A8",))]
    probs = benchmark.bv2_problems(qs, chunks)
    # length, identifier not in question, protocol name; then identifiers that only occur inside a longer token
    assert [p.split(":")[0] for p in probs] == ["bv2-002", "bv2-002", "bv2-002", "bv2-003"]
    assert "['6', 'A8', 'x6']" in probs[-1]
    assert benchmark.sealed(Path("eval/holdout_v2.jsonl")) and not benchmark.sealed(Path("eval/benchmark_v2_dev.jsonl"))
    secret = "絕不外洩的保留題文字"
    f = tmp_path / "holdout_toy.jsonl"
    f.write_text(json.dumps({"id": "ho3-001", "question": secret, "category": "alias"}, ensure_ascii=False) + "\n", "utf-8")
    monkeypatch.setattr(sys, "argv", ["benchmark.py", "--validate", "--file", str(f)])
    assert benchmark.main() == 1
    out = capsys.readouterr().out
    assert "ho3-001" in out and secret not in out


@pytest.mark.skipif(not (Path(__file__).parent / "eval" / "results" / "BV2.json").exists(), reason="BV2 not scored yet")
def test_bv2_holdout_sealed_in_results():
    hold = {q["id"] for q in benchmark.load_jsonl(benchmark.HOLDOUT_V2)}
    for name in ("BV2.json", "S9.json", "B3.json"):
        text = (Path(__file__).parent / "eval" / "results" / name).read_text("utf-8")
        assert not any(f'"{i}"' in text for i in hold), name


def test_bv2_status_flow(tmp_path, monkeypatch):
    import bv2
    monkeypatch.setattr(bv2, "WORK", tmp_path)
    for d in ("draft", "verify", "dispute", "adjudicate", "blind"):
        (tmp_path / d).mkdir()
    rows = [{"id": f"bv2-D01-0{i}", "question": f"q{i}", "relevant": [{"doc_id": "pji57", "section_index": i, "section_title": f"s{i}",
             "evidence": "12345678"}]} for i in (1, 2, 3)]
    bv2._save(tmp_path / "draft" / "bv2-D01.jsonl", rows)
    (tmp_path / "verify" / "bv2-D01.json").write_text(json.dumps({
        "bv2-D01-01": {"sections": [["pji57", 1]]}, "bv2-D01-02": {"sections": [["pji57", 9]]},
        "bv2-D01-03": {"sections": []}}))
    bv2.compare("bv2-D01")
    assert bv2._status() == {"bv2-D01-01": "agreed"}
    assert [d["id"] for d in json.loads((tmp_path / "dispute" / "bv2-D01.json").read_text())] == ["bv2-D01-02", "bv2-D01-03"]
    (tmp_path / "adjudicate" / "bv2-D01.json").write_text(json.dumps({
        "bv2-D01-02": {"action": "rewrite", "row": {**rows[1], "question": "q2b"}}, "bv2-D01-03": {"action": "drop"}}))
    bv2.apply("bv2-D01")
    assert bv2._status()["bv2-D01-02"] == "rewritten" and bv2._status()["bv2-D01-03"] == "dropped"
    bv2._save(tmp_path / "draft" / "bv2-D01.jsonl", [rows[0], {**rows[1], "question": "q2c"}])
    bv2.apply("bv2-D01")  # decisions apply once: a later rewrite of the same id is never overwritten by them
    assert [q["question"] for q in bv2._load(tmp_path / "draft" / "bv2-D01.jsonl")] == ["q1", "q2c"]
    assert [q["id"] for q in bv2._load(tmp_path / "draft" / "bv2-D01.jsonl")] == ["bv2-D01-01", "bv2-D01-02"]
    (tmp_path / "verify" / "bv2-D01.json").write_text(json.dumps({"bv2-D01-02": {"sections": [["pji57", 2]]}}))
    bv2.compare("bv2-D01")  # the rewrite now agrees: counted as adjudicated, the agreed one is not re-compared
    assert bv2._status() == {"bv2-D01-01": "agreed", "bv2-D01-02": "adjudicated", "bv2-D01-03": "dropped"}


# ------------------------------------------------------------- B3 exact technical identifiers
def test_b3_extractor_patterns_and_boundaries():
    import retrieve
    ids = retrieve.identifiers
    assert ids("0x706 與 0X60A8") == ["0x706", "0x60a8"]                 # (i), lower-cased
    assert ids("物件3046h的值, COB-ID 601h / 581h, 60CB0020h") == ["3046h", "601h", "581h", "60cb0020h"]  # (ii), CJK edges
    assert ids("參數07-23與11-05") == ["07-23", "11-05"]                  # (iii)
    assert ids("送 2B 40 60 00 00 再看 60 00") == ["2b 40 60 00 00"]      # (iv) 3+ groups only
    for no in ("each beach", "ffff", "ffffh", "7Fh 81h 1eh", "bits 11-15", "bit 16-23", "method 17-30", "12-34",
               "P09.27", "z3046h", "3046hz", "x0x706", "0x123456789", "_601h", "07-234"):
        assert ids(no) == [], no
    assert ids("3046h 3046h") == ["3046h"]  # distinct, first occurrence order


def test_b3_contains_whole_tokens_and_whole_byte_groups():
    import retrieve
    c = retrieve.contains
    assert c("物件 3046h 說明", "3046h") and not c("z3046h", "3046h") and not c("3046h_x", "3046h")
    assert not c("60 00 00 00 00 00 00 00", "00 00 00")  # a group before and after: not a whole run
    assert not c("00 00 00 01", "00 00 00") and not c("01 00 00 00", "00 00 00")
    assert c("寫入 00 00 00 完成", "00 00 00") and c("0x60 00 00 00", "00 00 00")  # 0x60 is not a 2-hex group
    assert c("60 00 00 00 00 00 00 00", "60 00 00 00 00 00 00 00")


def _b3_index(texts, products=None):
    import retrieve
    rows = [{**_fake_chunk("d", i, text=t), "product_id": (products or {}).get(i), "doc_type": "protocol",
             "audience": "external", "title": "t", "section_path": []} for i, t in enumerate(texts)]
    return retrieve.BM25(rows, analyzer=retrieve.Analyzer(retrieve.CONFIGS["S7-adopted"]))


def test_b3_exact_lane_order_and_ties():
    import retrieve
    bm = _b3_index(["alpha 3046h", "alpha alpha 3046h 0x706", "beta 3046h", "alpha 0x706", "alpha only", "alpha 3046h"])
    ex = retrieve.Exact(bm)
    got = [c["section_index"] for _, c in ex.search("alpha 3046h 0x706", k=6)]
    # two identifiers first; then one identifier by BM25 score; 0 and 5 have equal text/score: chunk_id breaks the tie
    assert got[0] == 1 and got[1:] == sorted(got[1:], key=lambda i: (-bm.score(i, bm.analyzer.query("alpha 3046h 0x706")), i))
    assert set(got) == {0, 1, 2, 3, 5} and got.index(0) < got.index(5)
    assert ex.last == {"identifiers": ["3046h", "0x706"], "size": 5}
    assert ex.search("alpha only") == [] and ex.last == {"identifiers": [], "size": 0}
    assert ex.search("alpha 1a00h") == [] and ex.last == {"identifiers": ["1a00h"], "size": 0}


def test_b3_promotion_over_full_ranking_before_cut():
    import retrieve
    texts = ["alpha alpha alpha"] * 60 + ["alpha 3046h"]  # the identifier chunk is last by BM25 (rank 61 > depth 50)
    bm = _b3_index(texts)
    full = [c["section_index"] for _, c in bm.search("alpha", k=61)]
    assert full.index(60) == 60  # without the identifier it would be cut at depth 50
    pr = retrieve.Promoted(bm)
    hits = pr.search("alpha 3046h", k=retrieve.RRF_DEPTH)
    assert hits[0][1]["section_index"] == 60 and len(hits) == 50 and pr.last_promoted == {"d:v:s060:c000"}
    assert pr.search("alpha", k=50) == bm.search("alpha", k=50) and pr.last_promoted == set()


def test_b3_exact_lane_keeps_filter_and_access_control(tmp_path, monkeypatch):
    import retrieve
    rows = [_meta_chunk("pji57", 0, "alpha 3046h", "pji57"), _meta_chunk("pji78", 0, "alpha 3046h", "pji78"),
            _meta_chunk("canopen", 0, "alpha 3046h", doc_type="protocol"),
            _meta_chunk("rebot", 0, "alpha 3046h", doc_type="third_party")]
    p = tmp_path / "chunks.jsonl"
    p.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    monkeypatch.setattr(benchmark, "CHUNKS", p)
    bm = retrieve.BM25(retrieve.load_chunks(), analyzer=retrieve.Analyzer(retrieve.CONFIGS["S7-adopted"]))
    for lane in (retrieve.Exact(bm), retrieve.Promoted(bm)):
        assert sorted(c["doc_id"] for _, c in lane.search("PJI57 alpha 3046h")) == ["canopen", "pji57"]
        assert lane.last_route == {"products": ["pji57"], "filtered": True}


def test_b3_no_identifier_ranks_and_scores_exactly_as_base():
    import retrieve
    chunks = retrieve.load_chunks()
    bm = retrieve.BM25(chunks, analyzer=retrieve.Analyzer(retrieve.CONFIGS["S7-adopted"]))
    d = retrieve.Dense(chunks, retrieve.load_vectors("granite"), prefix=True)
    lanes = {b: retrieve.b3_lane(bm, d, b) for b in (None, "exact", "promote")}
    qs = [q for q in benchmark.load_jsonl(benchmark.BENCH_V2) if not retrieve.identifiers(q["question"])]
    for q in qs[::7]:
        base = [(s, c["chunk_id"]) for s, c in lanes[None].search(q["question"])]
        for b in ("exact", "promote"):
            assert [(s, c["chunk_id"]) for s, c in lanes[b].search(q["question"])] == base  # floats compared exactly


def test_b3_retrieve_bm25_alone_unchanged_and_trace():
    import retrieve
    nr = {"rerank": None}  # B3 is the pre-rerank fused lane; the rerank default is covered by the Rerank tests
    assert retrieve.DEFAULT_B3 is None or retrieve.DEFAULT_B3 in retrieve.B3_NAMES
    qs = benchmark.load_jsonl(benchmark.BENCH_V2)
    g = retrieve.b3_groups(qs, retrieve.load_chunks())
    q1 = next(q["question"] for q in qs if g[q["id"]] == 1)
    q3 = next(q["question"] for q in qs if g[q["id"]] == 3)
    q0 = next(q["question"] for q in qs if g[q["id"]] == 2 and retrieve.Exact(retrieve._index(retrieve.DEFAULT, "external")).search(q["question"]) == [])
    for b3 in ("exact", "promote"):
        assert retrieve.retrieve(q1, dense=None, b3=b3) == retrieve.retrieve(q1, dense=None, b3=None)
    r = retrieve.retrieve(q1, b3="exact", **nr)
    ids = r["trace"]["identifiers"]
    assert ids and r["trace"]["exact"]["identifiers"] == ids and 0 < r["trace"]["exact"]["size"] <= retrieve.RRF_DEPTH
    assert r["trace"]["fusion"]["lanes"] == ["bm25", "granite:prefix", "exact"]
    for h in r["hits"]:
        assert set(h["lanes"]) == {"bm25", "granite:prefix", "exact"}
        assert (h["lanes"]["exact"] is not None) == bool(h["identifiers"])
        assert abs(sum(1 / (60 + x) for x in h["lanes"].values() if x) - h["score"]) < 1e-4
    assert retrieve.retrieve(q3, b3="exact", **nr)["trace"]["exact"] == {"identifiers": [], "size": 0}
    e0 = retrieve.retrieve(q0, b3="exact", **nr)["trace"]["exact"]
    assert e0["identifiers"] and e0["size"] == 0
    p = retrieve.retrieve(q1, b3="promote", **nr)
    assert "exact" not in p["trace"] and p["trace"]["fusion"]["lanes"] == ["bm25", "granite:prefix"]
    assert any(h["promoted"] for h in p["hits"]) and all(h["promoted"] == bool(h["identifiers"]) for h in p["hits"])
    out = __import__("cli").render(r, True)
    assert "identifiers: " in out and "exact lane: " in out and "exact #" in out


def test_b3_guard_on_toy_rows():
    import retrieve
    row = lambda i, rank, top=(("1", 1.0),): {"id": i, "evidence_rank": rank, "top": list(top),  # noqa: E731
                                               "top_score": 1.0, "score_margin": 0.1}
    base = [row("a", None), row("b", 2), row("c", 1), row("d", None), row("e", 3), {"id": "u", "top": [], "top_score": 0, "score_margin": None}]
    cand = [row("a", None), row("b", None), row("c", 2), row("d", 4), row("e", 3, (("2", 1.0),)),
            {"id": "u", "top": [], "top_score": 0, "score_margin": None}]
    groups = {"a": 1, "b": 1, "c": 2, "d": 1, "e": 3, "u": 3}
    g = retrieve.b3_guard(base, cand, groups)
    # None -> None unchanged; found -> None worse; 1 -> 2 (displaced by a lane chunk) worse; None -> found better
    assert g["groups"]["1"] == {"n": 3, "better": 1, "worse": 1} and g["groups"]["2"] == {"n": 1, "better": 0, "worse": 1}
    assert g["worse_ids"] == ["b", "c"] and g["group1_found_worse"] == 1
    assert g["groups"]["3"]["worse"] == 0 and g["group3_changed"] == 1  # same rank, other ranking: still flagged


def test_b3_lane_size_on_real_chunks_within_rrf_depth():
    import retrieve
    chunks = retrieve.load_chunks()
    idents = {i for c in chunks for i in retrieve.identifiers(c["text"])}
    assert len(idents) > 100
    assert max(sum(retrieve.contains(c["text"], i) for c in chunks) for i in idents) <= retrieve.RRF_DEPTH


@pytest.mark.skipif(not (Path(__file__).parent / "eval" / "results" / "B3.json").exists(), reason="B3 not scored yet")
def test_b3_results_sealed_and_default_is_the_verdict():
    import retrieve
    res = json.loads((Path(__file__).parent / "eval" / "results" / "B3.json").read_text("utf-8"))
    assert retrieve.DEFAULT_B3 == res["verdict"]
    assert all("rows" not in c["holdout"] and "non_answerable" not in c["holdout"] for c in res["configs"].values())
    for c in res["candidates"].values():
        assert set(c["guard"]["holdout"]) == {"groups", "worse_total", "group3_changed"}  # counts only


@pytest.mark.skipif(not __import__("os").environ.get("RAG_SLOW"), reason="about 5 min: set RAG_SLOW=1")
def test_b3_and_earlier_results_byte_identical(tmp_path):
    import retrieve
    res = Path(__file__).parent / "eval" / "results"
    for name, run in (("S6", retrieve.run_s6), ("S7", retrieve.run_s7), ("S8", retrieve.run_s8),
                      ("S9", retrieve.run_s9), ("BV2", retrieve.run_bv2), ("B3", retrieve.run_b3)):
        retrieve._dump(tmp_path / f"{name}.json", run())
        assert (tmp_path / f"{name}.json").read_bytes() == (res / f"{name}.json").read_bytes(), name


# --- B2 identifier and model-name notation ---

def _toy_bm25(texts, switches=("hex", "param")):
    import retrieve
    return retrieve.BM25([{"chunk_id": f"c{i}", "text": t} for i, t in enumerate(texts)],
                         analyzer=retrieve.Analyzer(switches))


def test_b2_hex_family_on_toy_vocabulary():
    bm = _toy_bm25(["3047h 0x3047 obj", "0080h 80h", "0003h 0x3", "1.25h 0.57 each 24h 0x24 0024h"])
    app = lambda q: bm.appended(q).get("hex")  # noqa: E731
    assert app("0x3047") == ["3047h"] and app("3047h") == ["0x3047"]  # equal values; never the token itself
    assert app("0x80") == ["0080h"] and app("0x0080") == ["0080h"]  # leading zeros; 80h (2 digits) is no identifier
    assert app("0x03") == ["0003h", "0x3"]
    assert app("0x03 0x3") == ["0003h"]  # B2.1 fix: once, never a token already in the query
    assert app("0x1234") == [] and app("1234h") == []  # no alternate in the vocabulary
    for q in ("1.25h", "0.57", "each", "24h", "80h", "ffh"):  # whole R1 token; h form needs 3+ digits (24h hours); ffh: known limit
        assert app(q) == [], q
    assert bm.terms("0x3047 obj") == ["0x3047", "obj", "3047h"]  # appended after the analyzer tokens, sorted


def test_b2_param_family_on_toy_vocabulary():
    bm = _toy_bm25(["09-22 and 09-19 values"])
    app = lambda q: bm.appended(q).get("param")  # noqa: E731
    assert app("P09.22 設定") == ["09-22"] and app("p09-22") == ["09-22"]
    assert app("P09.22 參數 0922") == ["09-22"]  # B2.1: two sources, one value, appended once
    assert app("參數 0919") == ["09-19"] and app("參數0919") == ["09-19"] and app("parameter 0922") == ["09-22"]
    for q in ("0919", "1000 mm", "參數 1234", "參數 0723", "09-22 p09.22", "bits 09-22"):
        assert app(q) == [], q  # bare NNNN, not 01-11, not in the vocabulary, query already holds the token


def test_b2_index_and_chunks_unchanged_on_real_chunks():
    import copy
    import retrieve
    chunks = retrieve.load_chunks()
    before = copy.deepcopy(chunks)
    base = retrieve.BM25(chunks, analyzer=retrieve.Analyzer(retrieve.CONFIGS["S7-adopted"]))
    for sw in ("B2-hex", "B2-param", "B2-model", "B2-bare_model", "B2-combined"):
        bm = retrieve.BM25(chunks, analyzer=retrieve.Analyzer(retrieve.CONFIGS[sw]))
        assert bm.tf == base.tf and bm.len == base.len and bm.avgdl == base.avgdl and bm.idf == base.idf, sw
    assert chunks == before  # chunk text and metadata untouched


def test_b2_switches_off_is_the_answer_path_and_unaffected_questions_score_identically():
    import retrieve
    chunks = retrieve.load_chunks()
    st = retrieve.load_vectors("granite")
    s7 = retrieve.CONFIGS["S7-adopted"]
    lane = lambda sw, **kw: retrieve.Fused(retrieve.BM25(chunks, analyzer=retrieve.Analyzer(sw)),  # noqa: E731
                                           retrieve.Dense(chunks, st, prefix=True, **kw))
    old, off = lane(s7), lane(s7, switches=s7)
    on = lane(retrieve.CONFIGS["S7-adopted"] + ("hex", "param", "model", "bare_model"),
              switches=retrieve.CONFIGS["S7-adopted"] + ("hex", "param", "model", "bare_model"))
    seen = 0
    for q in benchmark.load_jsonl(benchmark.BENCH_V2)[::5]:
        base = [(s, c["chunk_id"]) for s, c in old.search(q["question"])]
        assert [(s, c["chunk_id"]) for s, c in off.search(q["question"])] == base  # floats compared exactly
        b0, b1 = old.lanes[0], on.lanes[0]
        if b1.terms(q["question"]) == b0.terms(q["question"]) and b1.analyzer.route(q["question"]) == b0.analyzer.route(q["question"]):
            assert [(s, c["chunk_id"]) for s, c in on.search(q["question"])] == base
            seen += 1
    assert seen > 40


def test_b2_model_variants_route_and_registry_validation(tmp_path, monkeypatch):
    import retrieve
    a = retrieve.Analyzer(("aliases", "product_filter", "model"))
    for q, want in (("pji-57 扭力", ["pji57"]), ("PJI 57", ["pji57"]), ("oms 2c 接頭", ["pji106"]), ("OMJ1-E", ["pji57"]),
                    ("iso 78", []), ("pji-578", [])):
        assert a.route(q) == want, q
    assert "#product:pji57" in a.query("pji-57") and "#product:pji57" not in retrieve.Analyzer(("aliases",)).query("pji-57")
    assert retrieve.Analyzer(("aliases", "product_filter")).route("pji-57") == []  # off: as before
    reg = tmp_path / "reg.json"
    reg.write_text(json.dumps({"products": {"p1": {"aliases": ["AB1"]}, "p2": {"aliases": ["AB-1"]}}}), "utf-8")
    monkeypatch.setattr(retrieve, "REGISTRY", reg)
    retrieve.load_concepts(("aliases",))  # no clash without variants
    with pytest.raises(ValueError, match="listed in"):
        retrieve.load_concepts(("aliases", "model"))  # the variant ab-1 of p1 is p2's alias


def test_b2_bare_model_fires_only_alone_and_on_a_clean_boundary():
    import retrieve
    a = retrieve.Analyzer(retrieve.CONFIGS["B2-bare_model"])
    assert a.route("57 那顆的峰值扭力") == ["pji57"] and a.route("78那台") == ["pji78"] and a.route("106 這顆") == ["pji106"]
    for q in ("57 那顆跟 78 的重量差多少", "0.57 那顆", "ISO-78 那顆", "x57 那顆", "57 的扭力", "157 那顆"):
        assert a.route(q) == [], q
    assert a.route("PJI78 跟 57 那顆") == ["pji78"]  # an explicit alias disables it
    bm = retrieve._index(retrieve.CONFIGS["B2-bare_model"], "external")
    assert bm.appended("57 那顆")["bare_model"] == ["#product:pji57"] and bm.appended("pji57 那顆")["bare_model"] == []
    assert retrieve.Analyzer(retrieve.CONFIGS["B2-model"]).route("57 那顆") == []  # model alone: no bare numbers


def test_b2_every_lane_routes_alike_and_fused_raises_on_mismatch():
    import retrieve
    chunks = retrieve.load_chunks()
    st = retrieve.load_vectors("granite")
    sw = retrieve.CONFIGS["B2-model"]
    q = next(x["question"] for x in benchmark.load_jsonl(benchmark.BENCH_V2) if "pji-57" in x["question"].lower())
    bm = retrieve.BM25(chunks, analyzer=retrieve.Analyzer(sw))
    d = retrieve.Dense(chunks, st, prefix=True, switches=sw)
    lanes = [bm, d, retrieve.Exact(bm), retrieve.Promoted(bm), retrieve.Fused(bm, d), retrieve.Fused(bm, d, retrieve.Exact(bm))]
    for lane in lanes:
        lane.search(q)
        assert lane.last_route == {"products": ["pji57"], "filtered": True}, type(lane)
    with pytest.raises(ValueError, match="route"):
        retrieve.Fused(bm, retrieve.Dense(chunks, st, prefix=True)).search(q)  # dense lane without the variants


def test_b2_retrieve_with_model_in_default_is_the_fused_lane_and_trace(monkeypatch):
    import functools
    import retrieve
    ret = functools.partial(retrieve.retrieve, rerank=None)  # B2 is the pre-rerank fused lane (no GPU model); the rerank default is covered by the Rerank tests
    sw = retrieve.CONFIGS["S7-adopted"] + ("hex", "model")
    monkeypatch.setattr(retrieve, "DEFAULT", sw)
    chunks = retrieve.load_chunks()
    lane = retrieve.b3_lane(retrieve.BM25(chunks, analyzer=retrieve.Analyzer(sw)),
                            retrieve.Dense(chunks, retrieve.load_vectors("granite"), prefix=True, switches=sw), retrieve.DEFAULT_B3)
    qs = [x["question"] for x in benchmark.load_jsonl(benchmark.BENCH_V2)]
    q = next(x for x in qs if "pji-57" in x.lower())
    qh = [x for x in qs if retrieve._index(sw, "external").appended(x).get("hex")]
    for x in (q, *qh[:3]):
        got = ret(x)
        assert [h["chunk_id"] for h in got["hits"]] == [c["chunk_id"] for _, c in lane.search(x)]
    t = next(t for t in map(ret, qh) if any(h["appended"] for h in t["hits"]))
    app = t["trace"]["appended"]["hex"]
    assert app and all(a in t["trace"]["query_tokens"] for a in app)
    assert all(set(h["appended"]) <= set(app) and set(h["appended"]) <= set(h["terms"]) for h in t["hits"])
    assert any(h["appended"] for h in t["hits"])
    tq = ret(q)["trace"]
    assert tq["route"] == {"products": ["pji57"], "filtered": True} and tq["appended"]["model"] == ["#product:pji57"]
    assert ret("PJI57 扭力", dense=None)["trace"]["appended"]["model"] == []  # explicit alias: not a variant
    assert "appended" not in ret(q, switches=retrieve.CONFIGS["S7-adopted"])["trace"]
    assert "appended: " in __import__("cli").render(t, True)


def _b2_row(i, rank, top="x", answerable=True):
    r = {"id": i, "top": [top], "top_score": 1.0, "score_margin": 0.1, "route": {"products": [], "filtered": False}}
    if answerable:
        r |= {"evidence_rank": rank, "evidence_rr": 1 / rank if rank else 0.0}
    return r


def test_b2_adoption_rule_on_toy_rows():
    import retrieve
    base = [_b2_row("a", None), _b2_row("b", 3), _b2_row("c", 2), _b2_row("d", 1), _b2_row("u", None, answerable=False)]
    cand = [_b2_row("a", 1), _b2_row("b", 1), _b2_row("c", None), _b2_row("d", 1, top="y"), _b2_row("u", None, answerable=False)]
    e = retrieve.b2_effect(base, cand, {"a", "b", "c", "u"})
    assert (e["affected"], e["affected_answerable"], e["better"], e["worse"]) == (4, 3, 2, 1)
    assert (e["unaffected"], e["unaffected_identical"]) == (1, 0)  # d is unaffected but its ranking changed
    assert (e["worse_all"], e["found_worse"]) == (1, 1)  # c: found -> None
    ok_e = {"affected": 5, "better": 2, "worse": 0, "unaffected": 9, "unaffected_identical": 9, "worse_all": 0, "found_worse": 0}
    good = {"S5_S6": {"adopt": True, "dev_EvidenceMRR_gain": 0.01}, "effect": {"dev": dict(ok_e), "holdout": dict(ok_e)}}
    assert retrieve.b2_rule("B2-hex", good)["adopt"]
    assert not retrieve.b2_rule("B2-bare_model", good)["adopt"]  # never adopted
    var = lambda s, **kw: {**good, "effect": {**good["effect"], s: {**ok_e, **kw}}}  # noqa: E731
    assert not retrieve.b2_rule("B2-hex", var("dev", better=1))["ii"]  # effect size
    assert not retrieve.b2_rule("B2-hex", var("holdout", better=0, worse=1))["ii"]
    r = retrieve.b2_rule("B2-hex", var("holdout", affected=4))
    assert not r["holdout_testable"] and not r["adopt"]  # fewer than 5 holdout affected
    assert not retrieve.b2_rule("B2-hex", var("holdout", unaffected_identical=8))["iii"]  # identity violation
    assert not retrieve.b2_rule("B2-hex", var("dev", found_worse=1))["iv"]
    assert retrieve.b2_rule("B2-hex", var("holdout", worse_all=1))["iv"] and not retrieve.b2_rule("B2-hex", var("holdout", worse_all=2))["iv"]
    assert not retrieve.b2_rule("B2-model", {**good, "routes": {"dev": {"lost": 0, "new_wrong": 1, "new_partial": 0}}})["v"]
    qs = [{"id": "m", "entities": {"products": ["p1", "p2"]}}, {"id": "s", "entities": {"products": ["p1"]}}]
    rt = lambda i, p: {"id": i, "route": {"products": p}}  # noqa: E731
    assert retrieve.b2_routes([rt("m", []), rt("s", ["p1"])], [rt("m", ["p1"]), rt("s", [])], qs) == {"lost": 1, "new_wrong": 0, "new_partial": 1}
    assert retrieve.b2_routes([rt("m", []), rt("s", [])], [rt("m", ["p3"]), rt("s", ["p2"])], qs)["new_wrong"] == 2
    fam = lambda ok, g: {"adopt": ok, "S5_S6": {"dev_EvidenceMRR_gain": g}}  # noqa: E731
    single = {"hex": fam(True, 0.01), "param": fam(True, 0.02), "model": fam(False, 0.05)}
    assert retrieve.b2_verdict(single, {"adopt": True}) == ("hex", "param")
    assert retrieve.b2_verdict(single, {"adopt": False}) == ("param",)  # combination fails: best single gain
    single["param"] = fam(True, 0.01)
    assert retrieve.b2_verdict(single, {"adopt": False}) == ("hex",)  # tie: hex, param, model
    assert retrieve.b2_verdict({**single, "param": fam(False, 0)}, None) == ("hex",)
    assert retrieve.b2_verdict({f: fam(False, 1) for f in single}, None) == ()


def test_b2_run_b3_default_tuple_is_s7_adopted():
    import inspect
    import retrieve
    assert inspect.signature(retrieve.run_b3).parameters["switches"].default == retrieve.CONFIGS["S7-adopted"]
    assert inspect.signature(retrieve._dense).parameters["switches"].default == retrieve.CONFIGS["S7-adopted"]


@pytest.mark.skipif(not (Path(__file__).parent / "eval" / "results" / "B2.json").exists(), reason="B2 not scored yet")
def test_b2_results_sealed_and_defaults_are_the_verdicts():
    import retrieve
    res = json.loads((Path(__file__).parent / "eval" / "results" / "B2.json").read_text("utf-8"))
    assert list(retrieve.CONFIGS["B2-adopted"]) == res["verdict_switches"]
    assert list(retrieve.CONFIGS["B2-combined"]) == res["combined_switches"]
    assert retrieve.DEFAULT == (retrieve.CONFIGS["B2-adopted"] if res["verdict"] else retrieve.CONFIGS["S7-adopted"])
    assert "bare_model" not in res["verdict"] and res["index_unchanged"]
    assert retrieve.DEFAULT_B3 == res["b3_on_b2"]["verdict"]  # B2.5: the re-run's verdict governs after B2
    for blk in (res, res["b3_on_b2"]):
        assert all("rows" not in c["holdout"] and "non_answerable" not in c["holdout"] for c in blk["configs"].values())
    for c in [*res["candidates"].values(), *res["bare_model"].values(), *([res["combined"]] if "combined" in res else [])]:
        assert set(c["effect"]["holdout"]) == set(c["effect"]["dev"])  # counts only, no ids
        assert all(isinstance(v, int) for v in c["effect"]["holdout"].values())
    assert set(res["b3_on_b2"]["candidates"]["exact"]["guard"]["holdout"]) == {"groups", "worse_total", "group3_changed"}


def test_gemini_guard_sends_only_benchmark_questions(monkeypatch, tmp_path):
    import embed
    monkeypatch.setattr(embed, "api_key", lambda: (_ for _ in ()).throw(AssertionError("guard passed")))
    ok = {"truncated": {"query": 0}}
    q = embed.queries_v2()[0]
    for todo, meta in (({"query": ["PJI57 新問題？"]}, ok), ({"document": ["x"], "query": []}, ok),
                       ({"query": [q + " "]}, ok), ({"query": []}, {})):  # off-list, a document, altered text, lost meta
        with pytest.raises(SystemExit):
            embed.run_gemini(todo, tmp_path / "v.jsonl", dict(meta))
    with pytest.raises(AssertionError, match="guard passed"):
        embed.run_gemini({"query": [q]}, tmp_path / "v.jsonl", dict(ok))


# --- Dense-2 more local lanes ---
def _scores(chunks, qs):
    import retrieve
    dk = lambda c: retrieve.emb_key("document", retrieve.prefix_text(c, c["text"]))  # noqa: E731
    return {retrieve.emb_key("query", q): {dk(c): v for c, v in zip(chunks, vals)} for q, vals in qs.items()}


def test_dense2_scored_lane_ties_filter_and_missing_question():
    import retrieve
    ch = [_meta_chunk("pji78", 0, "b", "pji78"), _meta_chunk("pji57", 0, "a", "pji57"),
          _meta_chunk("canopen", 0, "c", doc_type="protocol")]
    lane = retrieve.Scored(ch, _scores(ch, {"x": [2.0, 1.0, 2.0], "PJI57 x": [5.0, 1.0, 0.5]}), ("product_filter",))
    assert [(s, c["doc_id"]) for s, c in lane.search("x")] == [(2.0, "canopen"), (2.0, "pji78"), (1.0, "pji57")]
    assert [c["doc_id"] for _, c in lane.search("PJI57 x")] == ["pji57", "canopen"]  # pji78 filtered before the cut
    assert lane.last_route == {"products": ["pji57"], "filtered": True}
    with pytest.raises(KeyError):
        lane.search("never scored")


def test_dense2_scored_lane_access_control(tmp_path, monkeypatch):
    import retrieve
    rows = [_meta_chunk("pji57", 0, "a", "pji57"), _meta_chunk("rebot", 0, "z", doc_type="third_party")]
    p = tmp_path / "chunks.jsonl"
    p.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    monkeypatch.setattr(benchmark, "CHUNKS", p)
    ch = retrieve.load_chunks()
    lane = retrieve.Scored(ch, _scores(ch, {"q": [1.0]}), ())
    assert [c["doc_id"] for _, c in lane.search("q")] == ["pji57"]


def test_dense2_three_lane_rrf_and_cache():
    import retrieve

    class Toy:
        def __init__(self, ids):
            self.ids, self.last_route, self.calls = ids, {"products": [], "filtered": False}, 0

        def search(self, q, k=6):
            self.calls += 1
            return [(1.0, {"chunk_id": i}) for i in self.ids[:k]]

    a, b, c = Toy(["x", "y"]), Toy(["y", "z"]), Toy(["z", "y"])
    ca = retrieve.Cached(a)
    hits = retrieve.Fused(ca, b, c).search("q")
    k = retrieve.RRF_K
    # y: ranks 2,1,2; z: -,2,1; x: 1,-,-
    assert [h[1]["chunk_id"] for h in hits] == ["y", "z", "x"]
    assert hits[0][0] == pytest.approx(1 / (k + 2) + 1 / (k + 1) + 1 / (k + 2))
    retrieve.Fused(ca, b).search("q")
    assert a.calls == 1  # the cached lane searched once for both configs
    assert [x[1]["chunk_id"] for x in ca.search("q", k=1)] == ["x"]


def test_dense2_sparse_and_colbert_scores_on_toy_vectors():
    torch = pytest.importorskip("torch")
    import embed
    assert embed.sparse_score({1: 0.5, 2: 1.0}, {2: 0.25, 3: 9.0}) == pytest.approx(0.25)
    q = torch.tensor([[1.0, 0.0], [0.0, 1.0]])
    d = torch.tensor([[1.0, 0.0], [0.6, 0.8]])
    assert embed.colbert_score(q, d) == pytest.approx((1.0 + 0.8) / 2)  # mean over query tokens of the max


def test_dense2_eligibility_and_simplest():
    import retrieve
    models = {"granite": {"need_gb": 2.5, "query_median_s": 0.1}, "bge-m3": {"need_gb": 1.8, "query_median_s": 0.3},
              "qwen3-4b": {"need_gb": 3.5, "query_median_s": 1.5}}
    m3 = retrieve.live(("bge-m3", "m3-sparse", "m3-colbert"), models)
    assert m3["models"] == ["bge-m3"] and m3["eligible"] is False and "no live path" in m3["reason"]  # one model
    assert retrieve.live(("granite", "bge-m3"), models)["eligible"] is False  # 2.5 + 1.8 GB > 4.0
    assert retrieve.live(("bge-m3",), models) == {"models": ["bge-m3"], "gb": 1.8, "query_s": 0.3, "reason": "",
                                                   "params": retrieve.DENSE["bge-m3"][1], "eligible": True}
    assert retrieve.live(("qwen3-4b",), models)["eligible"] is True
    assert retrieve.live(("qwen3-4b",), models, frozenset({"qwen3-4b"}))["reason"] == "pipeline suspect"
    lanes = {"b+granite": ("bm25", "granite"), "b+bge-m3": ("bm25", "bge-m3"),
             "b+bge-m3+m3-sparse": ("bm25", "bge-m3", "m3-sparse")}
    lv = {c: retrieve.live(ls[1:], models) for c, ls in lanes.items()}
    assert retrieve.simplest(["b+granite", "b+bge-m3"], lanes, lv) == "b+granite"  # fewer parameters
    assert retrieve.simplest(["b+bge-m3+m3-sparse", "b+bge-m3"], lanes, lv) == "b+bge-m3"  # fewer lanes


def _rows(vals):
    return [{"id": f"q{i}", "evidence_rr": v} for i, v in enumerate(vals)]


def test_dense2_select_base_first_and_ineligible_never_selected():
    import retrieve
    lanes = {"base": ("bm25", "granite"), "x": ("bm25", "bge-m3"), "big": ("bm25", "qwen3-4b"),
             "m3": ("bm25", "bge-m3", "m3-sparse")}
    ok = {"eligible": True, "params": 1, "query_s": 0.1}
    lv = {"base": {**ok, "params": 3}, "x": {**ok, "params": 5}, "big": {**ok, "eligible": False}, "m3": {**ok, "eligible": False}}
    rows = {"base": _rows([0.5] * 40), "x": _rows([0.55] * 40), "big": _rows([1.0] * 40), "m3": _rows([1.0] * 40)}
    sel = retrieve.select(rows, "base", lanes, lv)
    assert sel["pool"] == 2 and sel["best"] == "x"  # ineligible configs never compete, even when best
    assert sel["selected"] == "x" and not sel["base_in_tie"]  # constant +0.05: interval excludes 0
    noisy = {"base": _rows([0.5, 0.6] * 20), "x": _rows([0.4, 0.75] * 20)}
    sel = retrieve.select(noisy, "base", lanes, lv)
    assert sel["base_in_tie"] and sel["selected"] == "base"  # base inside the tie group: no switch
    eq = {"base": _rows([0.5] * 10), "x": _rows([0.5] * 10)}
    assert retrieve.select(eq, "base", lanes, lv)["best"] == "base"  # equal means: first name in sorted order


@pytest.mark.skipif(not (benchmark.CHUNKS.exists() and (Path(__file__).parent / "index/embeddings/bge-m3/meta.json").exists()),
                    reason="needs the index and stored vectors")
def test_dense2_base_and_bge_m3_reproduce_b2_results():
    import retrieve
    chunks, sets = retrieve.load_chunks(), retrieve.v2_sets()
    b2 = json.loads((Path(__file__).parent / "eval/results/B2.json").read_text("utf-8"))["b3_on_b2"]["configs"]
    for m, name in (("granite", "bm25+granite"), ("bge-m3", "bm25+bge-m3")):
        lane = retrieve.path_lane(chunks, (m,))
        got = {s: benchmark.run(lambda q: lane.search(q), qs)["overall"]["EvidenceMRR"] for s, qs in sets.items()}
        assert got == {s: b2[name][s]["overall"]["EvidenceMRR"] for s in sets}


def test_dense2_paired_interval():
    import retrieve
    b = {f"q{i}": 0.5 for i in range(20)}
    assert retrieve.paired_interval(dict(b), b) == [0.0, 0.0]
    lo, hi = retrieve.paired_interval({q: 1.0 for q in b}, b)
    assert lo == hi == 0.5


def test_dense2_scored_lane_drops_zero_and_negative_scores():
    import retrieve
    ch = [_meta_chunk("a", 0, "a"), _meta_chunk("b", 0, "b"), _meta_chunk("c", 0, "c")]
    lane = retrieve.Scored(ch, _scores(ch, {"q": [0.0, -1.0, 0.5]}), ())
    assert [(s, c["doc_id"]) for s, c in lane.search("q")] == [(0.5, "c")]


def test_dense2_stale_scores_refused(tmp_path, monkeypatch):
    import retrieve
    ch = [_meta_chunk("a", 0, "a"), _meta_chunk("b", 0, "b")]
    (tmp_path / "m3-sparse").mkdir()
    (tmp_path / "m3-sparse" / "meta.json").write_text(json.dumps({"corpus": retrieve.corpus_hash(ch[:1])}), "utf-8")
    (tmp_path / "m3-sparse" / "scores.jsonl").write_text("", "utf-8")
    monkeypatch.setattr(retrieve, "EMBEDDINGS", tmp_path)
    with pytest.raises(SystemExit, match="another chunk set"):
        retrieve.load_scores("m3-sparse", ch)
    assert retrieve.load_scores("m3-sparse", ch[:1]) == {}


def test_dense2_results_sealed_and_earlier_results_unchanged():
    import hashlib
    d = Path(__file__).parent / "eval" / "results"
    res = json.loads((d / "Dense2.json").read_text("utf-8"))
    assert res["sets"] == {"dev": 300, "holdout": 298}  # v2 only, never holdout_v3
    assert all(set(c["holdout"]) <= {"overall", "by_category"} for c in res["configs"].values())
    assert res["models"]["emb-gemma"]["weights"] == "unverified"
    assert all("truncated" in row for row in res["table"].values())
    want = {"S8.json": "25fdd79105a520aa3b2920596ed5ff073e3e50bb79c02edf8209839231e26a6d",
            "S9.json": "783f4de753c064b8b66f149421391603a1aacd452c308abc99fcde36511c956a",
            "BV2.json": "1ec5e9281483f0696e853da9448f3cb7b7e24563ea42294c49d6a4e4c312ae6a",
            "B3.json": "d7f372d7085c040b4a2fff5cffeee5e6dc902b7f9b10e365974a8dd88aab5f6c",
            "B2.json": "ed41816d8de5143b3de6791b08f51548a97fdaeff32a24fef898f952e37f7650"}
    assert {f: hashlib.sha256((d / f).read_bytes()).hexdigest() for f in want} == want


# --- Rerank: local cross-encoder over the fused candidates ---
class _RrBase:
    """A toy fused lane: chunks a, b, c, ... in base order, base scores 1/(60+rank)."""

    def __init__(self, ids="abcde"):
        self.chunks = [{**_fake_chunk("d", i, text=t), "chunk_id": t, "title": "T", "section_path": []} for i, t in enumerate(ids)]
        self.last_route, self.last_ranks = {"products": [], "filtered": False}, {"marker": 1}

    def search(self, q, k=6):
        return [(1 / (60 + i), c) for i, c in enumerate(self.chunks, 1)][:k]


def _rr_store(base, scores):
    import retrieve
    return {retrieve.pair_key("q", retrieve.prefix_text(c, c["text"])): (s, False) for c, s in zip(base.chunks, scores)}


def _rr_ids(hits):
    return [c["chunk_id"] for _, c in hits]


def test_rerank_rr_order_ties_by_base_rank_and_fields():
    import retrieve
    b = _RrBase()
    lane = retrieve.Reranked(b, retrieve.stored_scorer(_rr_store(b, [1.0, 3.0, 3.0, 0.0, 2.0])), "rr", 5)
    hits = lane.search("q", 5)
    assert _rr_ids(hits) == ["b", "c", "e", "a", "d"]  # b and c tie at 3.0: base rank decides
    assert [s for s, _ in hits] == [3.0, 3.0, 2.0, 1.0, 0.0]  # rr returns the raw logit as score
    top = hits[0][1]
    assert (top["base_rank"], top["ce_score"], top["rrf_score"]) == (2, 3.0, pytest.approx(1 / 62))
    assert lane.last_route == b.last_route and lane.last_ranks == b.last_ranks  # trace data passes through


def test_rerank_rrf_on_toy_rankings_and_exact_tie():
    import retrieve
    b = _RrBase("abc")
    hits = retrieve.Reranked(b, retrieve.stored_scorer(_rr_store(b, [0.0, 2.0, 1.0])), "rrf", 3).search("q", 3)
    assert _rr_ids(hits) == ["b", "a", "c"]  # ce ranks a=3 b=1 c=2: b 1/62+1/61, a 1/61+1/63, c 1/63+1/62
    assert hits[0][0] == pytest.approx(1 / 62 + 1 / 61) and hits[0][1]["ce_score"] == 2.0
    b = _RrBase("ab")
    swap = retrieve.Reranked(b, retrieve.stored_scorer(_rr_store(b, [1.0, 2.0])), "rrf", 2).search("q", 2)
    assert _rr_ids(swap) == ["a", "b"] and swap[0][0] == swap[1][0]  # equal RRF: base rank keeps a first


def test_rerank_smaller_n_reuses_first_scores_and_outside_n_keeps_place():
    import retrieve
    b = _RrBase()
    full = _rr_store(b, [1.0, 3.0, 2.0, 9.0, 9.0])
    two = {k: v for k, v in list(full.items())[:2]}  # only the first two pairs stored
    hits = retrieve.Reranked(b, retrieve.stored_scorer(two), "rr", 2).search("q", 5)
    assert _rr_ids(hits) == ["b", "a", "c", "d", "e"]  # the two are reordered; c, d, e keep their base order after them
    assert [h["base_rank"] for _, h in hits] == [2, 1, 3, 4, 5] and hits[2][1]["ce_score"] is None
    with pytest.raises(retrieve.NotScored):  # N = 3 needs the third pair
        retrieve.Reranked(b, retrieve.stored_scorer(two), "rr", 3).search("q", 5)
    assert _rr_ids(retrieve.Reranked(b, retrieve.stored_scorer(full), "rr", 3).search("q", 3)) == ["b", "c", "a"]


def test_rerank_k_at_most_n_and_pool_smaller_than_n():
    import retrieve
    b = _RrBase("abc")
    lane = retrieve.Reranked(b, retrieve.stored_scorer(_rr_store(b, [0.0, 1.0, 2.0])), "rr", 10)
    assert _rr_ids(lane.search("q", 2)) == ["c", "b"]  # k <= N: the first k after the reorder
    assert _rr_ids(lane.search("q", 6)) == ["c", "b", "a"]  # a pool of 3 < N = 10 is scored whole


def test_rerank_keeps_product_filter_and_access_control(tmp_path, monkeypatch):
    import retrieve
    rows = [_meta_chunk("pji78", 0, "b", "pji78"), _meta_chunk("pji57", 0, "a", "pji57"),
            _meta_chunk("canopen", 0, "c", doc_type="protocol"), _meta_chunk("rebot", 0, "z", doc_type="third_party")]
    p = tmp_path / "chunks.jsonl"
    p.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    monkeypatch.setattr(benchmark, "CHUNKS", p)
    ch = retrieve.load_chunks()
    assert "rebot" not in {c["doc_id"] for c in ch}
    st = _toy_store(ch, [[1.0, 0.0], [0.0, 1.0], [1.0, 1.0]], {"PJI57 x": [1.0, 0.0], "x": [1.0, 0.0]})
    base = retrieve.Fused(retrieve.Dense(ch, st))
    lane = retrieve.Reranked(base, lambda q, cs: [float(-i) for i, _ in enumerate(cs)][::-1], "rr", 10)  # reverses the base order
    for q in ("PJI57 x", "x"):
        before = _rr_ids(base.search(q, 10))
        after = _rr_ids(lane.search(q, 10))
        assert sorted(after) == sorted(before) and after == before[::-1]  # same set (nothing added), reordered
    assert "pji78" not in {c["doc_id"] for _, c in lane.search("PJI57 x", 10)}  # filter applied before the rerank
    assert lane.last_route == {"products": ["pji57"], "filtered": True}


def test_rerank_eligibility_tiers_and_none_category_guard():
    import retrieve
    metas = {"gte-rr": {"license": "apache-2.0", "live": {"need_gb": 2.4, "median_s": {"10": 1.5, "20": 4.0, "50": 9.0}}},
             "bge-rr-m3": {"license": "apache-2.0", "live": {"need_gb": 4.2, "median_s": {"10": 2.0, "20": 4.0, "50": 9.0}}},
             "jina-rr": {"license": "cc-by-nc-4.0", "live": {"need_gb": 2.0, "median_s": {"10": 0.5, "20": 1.0, "50": 2.0}}}}
    el = retrieve.rr_eligibility(metas, {"jina-rr": "incompatible"})
    assert [el["gte-rr"][n]["eligible"] for n in ("10", "20", "50")] == [True, True, False]
    assert "9.0 s > 5.0" in el["gte-rr"]["50"]["reason"]
    assert "4.2 GB > 4.0" in el["bge-rr-m3"]["10"]["reason"] and not any(e["eligible"] for e in el["bge-rr-m3"].values())
    assert not el["jina-rr"]["10"]["eligible"] and "not for commercial use" in el["jina-rr"]["10"]["reason"]
    assert "skipped" in el["jina-rr"]["10"]["reason"]
    assert retrieve.rr_eligibility({})["gte-rr"]["10"]["reason"] == "not measured; licence None is not for commercial use"
    assert [retrieve.rr_tier(el[m]) for m in retrieve.RR_MODELS] == [2, 1, 3]


def test_rerank_eligibility_early_stop_says_over_the_limit_at_a_smaller_n():
    import retrieve
    live = {"need_gb": 2.4, "median_s": {"10": 6.0}, "stopped_after_n": 10}
    el = retrieve.rr_eligibility({"bge-rr-m3": {"license": "apache-2.0", "live": live}})["bge-rr-m3"]
    assert "6.0 s > 5.0" in el["10"]["reason"]
    assert all(el[n]["reason"] == "not measured: over the limit at a smaller N" and not el[n]["eligible"] for n in ("20", "50"))
    plain = retrieve.rr_eligibility({"bge-rr-m3": {"license": "apache-2.0", "live": {**live, "stopped_after_n": None}}})["bge-rr-m3"]
    assert plain["20"]["reason"] == "not measured"  # not stopped: it was simply not measured


def _grow(cat, vals, ans=True):
    return [{"id": f"{cat}{i}", "category": cat, **({"evidence_rr": v} if ans else {})} for i, v in enumerate(vals)]


def test_rerank_category_guard_gates_only_large_categories_and_skips_none():
    import retrieve
    base = _grow("big", [0.5] * 30) + _grow("small", [0.5] * 5) + _grow("none", [0] * 3, ans=False)
    worse = _grow("big", [0.2] * 30) + _grow("small", [0.1] * 5) + _grow("none", [0] * 3, ans=False)
    g = retrieve.rr_guard(base, worse)
    assert not g["passed"] and g["categories"]["big"]["fail"] and g["categories"]["big"]["gated"]
    assert not g["categories"]["small"]["gated"] and not g["categories"]["small"]["fail"]  # reported, not gated
    assert g["categories"]["none"] == {"n": 0, "gated": False, "interval": None, "fail": False}  # None category: no TypeError
    same = retrieve.rr_guard(base, base)
    assert same["passed"] and same["categories"]["big"]["interval"] == [0.0, 0.0]
    mixed = _grow("big", [0.2, 0.8] * 15)  # same mean, wide interval: not wholly below 0
    assert retrieve.rr_guard(_grow("big", [0.5] * 30), mixed)["passed"]


def test_rerank_select_base_first_cost_order_and_best_by_name():
    import retrieve
    rr = lambda v: {f"q{i}": x for i, x in enumerate(v)}  # noqa: E731
    pool = {"a:rr-20": rr([0.5, 0.6] * 20), "b:rr-10": rr([0.5, 0.6] * 20)}
    sel = retrieve.rr_select({**pool, "base": rr([0.45, 0.67] * 20)}, list(pool), "base")
    assert sel["best"] == "a:rr-20" and sel["base_in_tie"]  # equal means: by name; base inside the interval: no rerank
    up = {"a:rr-20": rr([0.7, 0.8] * 20), "b:rr-10": rr([0.8, 0.7] * 20), "x:rrf-10": rr([0.2] * 40)}
    sel = retrieve.rr_select({**up, "base": rr([0.5] * 40)}, list(up), "base")
    assert not sel["base_in_tie"] and sel["tied"] == ["a:rr-20", "b:rr-10"]  # x is far below the best: not tied
    assert retrieve.rr_select({}, [], "base")["best"] is None
    live = {"seconds": 1.0}
    t = {"m:rrf-10": {"n": 10, "mode": "rrf", "params": 1, "live": live}, "m:rr-20": {"n": 20, "mode": "rr", "params": 1, "live": live},
         "n:rr-10": {"n": 10, "mode": "rr", "params": 5, "live": live}, "k:rr-10": {"n": 10, "mode": "rr", "params": 5, "live": {"seconds": 2.0}},
         "j:rr-10": {"n": 10, "mode": "rr", "params": 5, "live": live}}
    assert sorted(t, key=lambda c: retrieve.rr_cost(t, c)) == ["j:rr-10", "n:rr-10", "k:rr-10", "m:rrf-10", "m:rr-20"]


def _fake_ir(root, name, openvino="9.9.9"):
    """An ov/ directory with a recorded sha256 (not a real IR): enough for every check before the GPU is touched."""
    import hashlib
    d = root / name / "ov"
    d.mkdir(parents=True)
    (d / "model.xml").write_text("<net/>")
    (d / "model.bin").write_bytes(b"\0\1\2")
    sha = lambda f: hashlib.sha256((d / f).read_bytes()).hexdigest()  # noqa: E731
    (d / "ir_sha256.json").write_text(json.dumps({"openvino": openvino, "model.xml": sha("model.xml"), "model.bin": sha("model.bin")}))
    m = root / name / "meta.json"
    meta = json.loads(m.read_text()) if m.exists() else {}
    m.write_text(json.dumps(meta | {"conversion_check": {"ok": True}}))
    return d


def test_rerank_reranker_refuses_ir_without_passed_conversion_check(tmp_path, monkeypatch):
    import embed
    monkeypatch.setattr(embed, "RR_OUT", tmp_path)
    _fake_ir(tmp_path, "bge-rr-m3")
    m = tmp_path / "bge-rr-m3" / "meta.json"
    for cc in ({"ok": False, "error": "attempt started, not finished"}, None):
        meta = json.loads(m.read_text())
        meta.pop("conversion_check")
        m.write_text(json.dumps(meta | ({"conversion_check": cc} if cc else {})))
        with pytest.raises(SystemExit, match="conversion_check"):
            embed.reranker("bge-rr-m3")


class _FakeTok:
    """Whitespace tokenizer with the calls rr_encode makes (no transformers needed)."""
    def __call__(self, a, b=None, truncation=None, max_length=None, padding=None, return_tensors=None):
        import numpy as np
        ids = [[1 + len(x.split())] * len(x.split()) for x in a] if b is None else \
              [[0] * (len(x.split()) + len(y.split())) for x, y in zip(a, b)]
        if return_tensors is None:
            return {"input_ids": ids}
        w = max(map(len, ids))
        return {"input_ids": np.array([r + [9] * (w - len(r)) for r in ids]),
                "attention_mask": np.array([[1] * len(r) + [0] * (w - len(r)) for r in ids])}


@pytest.mark.skipif(importlib.util.find_spec("psutil") is None, reason="needs psutil (.venv)")
def test_rerank_live_memory_gate_refuses_below_need_gb(tmp_path, monkeypatch):
    import types
    import embed
    import psutil
    import retrieve
    monkeypatch.setattr(embed, "RR_OUT", tmp_path)
    monkeypatch.setitem(sys.modules, "openvino", None)  # the gate comes before openvino is imported
    _fake_ir(tmp_path, "bge-rr-m3")
    embed.rr_save("bge-rr-m3", {"live": {"need_gb": 3.0}, "conversion_check": {"ok": True}})
    monkeypatch.setattr(psutil, "virtual_memory", lambda: types.SimpleNamespace(available=1 * 1024 ** 3))
    monkeypatch.setattr(psutil.Process, "memory_info", lambda self: types.SimpleNamespace(rss=0))
    retrieve._rr_model.cache_clear()
    with pytest.raises(SystemExit, match=r"refusing to load BAAI/bge-reranker-v2-m3: 1\.0 GB available, needs 3\.0 GB"):
        embed.reranker("bge-rr-m3")
    c = retrieve.load_chunks()[0]
    monkeypatch.setattr(retrieve, "load_chunks", lambda *a: [c])
    retrieve._rr_scorer.cache_clear()
    with pytest.raises(SystemExit, match="refusing to load"):  # a pair without a stored score goes through the gate
        retrieve._rr_scorer("bge-rr-m3")("a question not stored", [c])
    retrieve._rr_scorer.cache_clear()


def test_rerank_ir_missing_or_changed_is_refused_and_ov_is_write_once(tmp_path, monkeypatch):
    import embed
    monkeypatch.setattr(embed, "RR_OUT", tmp_path)
    monkeypatch.setitem(sys.modules, "openvino", None)
    with pytest.raises(SystemExit, match="run embed.py --rerank-convert bge-rr-m3 first"):
        embed.reranker("bge-rr-m3")
    d = _fake_ir(tmp_path, "bge-rr-m3")
    with pytest.raises(SystemExit, match="write-once"):
        embed.convert_reranker("bge-rr-m3")
    (d / "model.bin").write_bytes(b"\0\1\3")  # changed after the recording
    with pytest.raises(SystemExit, match="does not match ir_sha256.json"):
        embed.reranker("bge-rr-m3")
    (d / "ir_sha256.json").unlink()
    with pytest.raises(SystemExit, match="does not match ir_sha256.json"):
        embed.reranker("bge-rr-m3")


def test_rerank_stored_scores_work_without_openvino(tmp_path, monkeypatch):
    import embed
    import retrieve
    monkeypatch.setattr(embed, "RR_OUT", tmp_path)
    monkeypatch.setitem(sys.modules, "openvino", None)  # `import openvino` now raises ImportError
    _fake_ir(tmp_path, "bge-rr-m3")
    c = _meta_chunk("pji57", 0, "torque spec", "pji57")
    monkeypatch.setattr(retrieve, "load_chunks", lambda *a: [c])
    embed.rr_save("bge-rr-m3", embed.rr_meta("bge-rr-m3", [c], stamp=True))
    embed.rr_append("bge-rr-m3", [(retrieve.pair_key("q", retrieve.prefix_text(c, c["text"])), 2.5, False)])
    retrieve._rr_scorer.cache_clear()
    try:
        assert retrieve._rr_scorer("bge-rr-m3")("q", [c]) == [2.5]
    finally:
        retrieve._rr_scorer.cache_clear()
    assert embed.rr_summary("bge-rr-m3", [c])["n_pairs"] == 1


def test_rerank_stamped_meta_has_the_openvino_keys_and_no_threads_or_dtype(tmp_path, monkeypatch):
    import embed
    monkeypatch.setattr(embed, "RR_OUT", tmp_path)
    before = embed.rr_settings("bge-rr-m3")
    d = _fake_ir(tmp_path, "bge-rr-m3")
    embed.rr_save("bge-rr-m3", {"device_name": "Intel(R) UHD Graphics", "device_architecture": "GPU: vendor=0x8086"})
    meta = embed.rr_meta("bge-rr-m3", stamp=True)
    assert "threads" not in meta and "dtype" not in meta
    assert (meta["backend"], meta["device"], meta["precision"], meta["batch"], meta["padding"]) == \
        ("openvino-9.9.9", "GPU", "f16", embed.RR_BATCH, "longest-in-batch")
    assert set(meta["ir_sha256"]) == {"model.xml", "model.bin"} and meta["device_name"].startswith("Intel")  # known device is kept
    assert embed.rr_settings("bge-rr-m3") != before  # the IR sha is part of the settings
    embed.rr_save("bge-rr-m3", meta)
    assert embed.rr_meta("bge-rr-m3")["settings"] == embed.rr_settings("bge-rr-m3")
    ir = json.loads((d / "ir_sha256.json").read_text())
    (d / "ir_sha256.json").write_text(json.dumps({**ir, "model.bin": "0" * 64}))
    with pytest.raises(SystemExit, match="other settings"):  # a reconversion changes the settings: the old store is refused
        embed.rr_meta("bge-rr-m3")


def test_rerank_store_made_under_the_old_cpu_settings_is_refused(tmp_path, monkeypatch):
    import hashlib
    import embed
    monkeypatch.setattr(embed, "RR_OUT", tmp_path)
    _fake_ir(tmp_path, "bge-rr-m3")
    cfg = embed.RERANK["bge-rr-m3"]
    old = {"revision": cfg["revision"], "code_revision": None, "max_length": 512, "truncation": "only_second", "dtype": "float32",
           "representation": "prefix", "activation": "identity", "shim": None}
    embed.rr_save("bge-rr-m3", {"settings": hashlib.sha256(json.dumps(old, sort_keys=True).encode()).hexdigest(), "threads": 8})
    embed.rr_append("bge-rr-m3", [("k" * 128, 1.0, False)])
    with pytest.raises(SystemExit, match="other settings"):
        embed.load_rr("bge-rr-m3")


def test_rerank_non_finite_logit_is_refused_and_nothing_is_stored(tmp_path, monkeypatch):
    import types
    import numpy as np
    import embed
    monkeypatch.setattr(embed, "RR_OUT", tmp_path)
    nan_model = lambda input_ids, attention_mask: types.SimpleNamespace(  # noqa: E731
        logits=np.array([[1.0]] + [[float("nan")]] * (len(input_ids) - 1)))
    pairs = [("a b", "c d"), ("a b", "c d e")]
    with pytest.raises(ValueError, match="non-finite rerank logit; nothing stored"):
        embed.rr_score(_FakeTok(), nan_model, pairs)
    ch = [_meta_chunk("pji57", 0, "a", "pji57")]
    monkeypatch.setattr(embed, "reranker", lambda name: (_FakeTok(), nan_model))
    with pytest.raises(ValueError, match="non-finite"):
        embed.run_rerank("bge-rr-m3", pairs, ch)
    assert not (tmp_path / "bge-rr-m3" / "scores.jsonl").exists()  # run_rerank appends only after rr_score returns
    embed.rr_append("bge-rr-m3", [("k" * 128, float("nan"), False)])  # a store that already holds one is refused too
    with pytest.raises(SystemExit, match="non-finite"):
        embed.rr_summary("bge-rr-m3", ch)


def test_rerank_need_gb_is_the_larger_of_peak_and_memavailable_drop():
    import embed
    assert embed.rr_need_gb(2.31, 3.32) == (3.4, "drop_gb")  # an iGPU model does not show in the resident size
    assert embed.rr_need_gb(3.5, 2.0) == (3.5, "peak_gb")
    assert embed.rr_need_gb(3.0, 3.0) == (3.0, "peak_gb")


def test_rerank_conversion_check_passes_a_good_case_and_fails_corrupted_ones():
    import embed
    torch_s = [[3.0, -2.0], [2.5, 0.5], [4.0, -1.0], [1.0, -3.0], [2.0, -0.5], [3.5, 0.0], [0.8, -1.2], [2.2, -2.8]]
    ok, nums = embed.conversion_ok(torch_s, [[x + 0.02, y - 0.03] for x, y in torch_s])
    assert ok and nums["max_abs"] <= 0.1 and nums["spearman"] >= 0.99
    swapped = [list(r) for r in torch_s]
    swapped[3] = [swapped[3][1], swapped[3][0]]  # one triple scores the irrelevant text higher
    assert not embed.conversion_ok(torch_s, swapped)[0]
    assert not embed.conversion_ok(swapped, torch_s)[0]  # also on the torch side
    assert not embed.conversion_ok(torch_s, [[x + 0.5, y] for x, y in torch_s])[0]  # beyond 0.1 logit
    nan = [list(r) for r in torch_s]
    nan[0][0] = float("nan")
    ok, nums = embed.conversion_ok(torch_s, nan)
    assert not ok and nums["finite"] is False
    shuffled = [[1.0, -3.0], [2.5, 0.5], [3.0, -2.0], [4.0, -1.0], [2.0, -0.5], [3.5, 0.0], [2.2, -2.8], [0.8, -1.2]]
    assert not embed.conversion_ok(torch_s, shuffled)[0]  # same order inside each triple, ranks across them destroyed
    assert not embed.conversion_ok(torch_s, torch_s[:3])[0]
    assert len(embed.RR_CHECK_TRIPLES) == 8 and all(len(t) == 3 and all(t) for t in embed.RR_CHECK_TRIPLES)


def test_rerank_truncation_cuts_only_the_chunk_and_counts_and_unsorts(monkeypatch):
    tk = pytest.importorskip("tokenizers")
    from transformers import PreTrainedTokenizerFast
    import embed
    vocab = {f"w{i}": i for i in range(30)} | {"[UNK]": 30, "[PAD]": 31}
    t = tk.Tokenizer(tk.models.WordLevel(vocab, unk_token="[UNK]"))
    t.pre_tokenizer = tk.pre_tokenizers.Whitespace()
    tok = PreTrainedTokenizerFast(tokenizer_object=t, unk_token="[UNK]", pad_token="[PAD]")
    monkeypatch.setattr(embed, "RR_MAXLEN", 10)
    monkeypatch.setattr(embed, "RR_QUERY_MAX", 6)
    q, long, short = "w1 w2 w3", " ".join(["w4"] * 20), "w5 w6"
    enc, cut = embed.rr_encode(tok, [q, q], [long, short])
    assert type(enc["input_ids"]).__module__ == "numpy"  # the compiled IR takes numpy
    assert enc["input_ids"].shape[1] == 10 and enc["input_ids"][0][:3].tolist() == [1, 2, 3]  # the query is intact
    assert cut == [True, False] and enc["attention_mask"][1].sum().item() == 5
    with pytest.raises(ValueError, match="refusing to cut"):
        embed.rr_encode(tok, [" ".join(["w1"] * 6)], [short])
    model = lambda input_ids, attention_mask: __import__("types").SimpleNamespace(  # noqa: E731
        logits=attention_mask.sum(1, keepdims=True).astype(float))
    pairs = [(q, long), (q, short), (q, "w7 w8 w9 w1")]
    assert embed.rr_score(tok, model, pairs) == [(10.0, True), (5.0, False), (7.0, False)]  # input order, truncation flag


def test_rerank_store_refuses_other_settings_or_corpus(tmp_path, monkeypatch):
    import embed
    import retrieve
    monkeypatch.setattr(embed, "RR_OUT", tmp_path)
    ch = [_meta_chunk("pji57", 0, "a", "pji57")]
    embed.rr_save("bge-rr-m3", embed.rr_meta("bge-rr-m3", ch, stamp=True))
    embed.rr_append("bge-rr-m3", [(retrieve.pair_key("q", "d"), 1.5, False), (retrieve.pair_key("q", "e"), -2.0, True)])
    assert embed.load_rr("bge-rr-m3", ch) == {retrieve.pair_key("q", "d"): (1.5, False), retrieve.pair_key("q", "e"): (-2.0, True)}
    summary = embed.rr_summary("bge-rr-m3", ch)
    assert summary["truncated_pairs"] == 1 and summary["truncated_keys"] == [retrieve.emb_key("document", "e")]
    with pytest.raises(SystemExit, match="other corpus"):
        embed.load_rr("bge-rr-m3", [_meta_chunk("pji57", 0, "different", "pji57")])
    monkeypatch.setitem(embed.RERANK, "bge-rr-m3", {**embed.RERANK["bge-rr-m3"], "revision": "0" * 40})
    with pytest.raises(SystemExit, match="other settings"):
        embed.load_rr("bge-rr-m3", ch)
    (tmp_path / "gte-rr").mkdir()
    (tmp_path / "gte-rr" / "scores.jsonl").write_text('{"k": "x", "s": 1}\n')
    with pytest.raises(SystemExit, match="without settings"):
        embed.load_rr("gte-rr")


def test_rerank_custom_code_needs_review_and_reviewed_hashes(tmp_path, monkeypatch):
    import hashlib
    import embed
    hub = tmp_path / "hub"
    snap = hub / "models--org--code" / "snapshots" / ("c" * 40)
    snap.mkdir(parents=True)
    (snap / "modeling.py").write_text("x = 1\n")
    pin = {"modeling.py": hashlib.sha256(b"x = 1\n").hexdigest()}
    monkeypatch.setenv("HF_HUB_CACHE", str(hub))
    monkeypatch.setattr(embed, "RR_OUT", tmp_path / "rr")
    monkeypatch.setattr(embed, "REVIEWS", tmp_path / "reviews")
    monkeypatch.setitem(embed.RERANK, "gte-rr", {**embed.RERANK["gte-rr"], "code_id": "org/code", "code_revision": "c" * 40, "code_sha256": pin})
    with pytest.raises(SystemExit, match="not reviewed"):
        embed.check_code("gte-rr")
    (tmp_path / "reviews").mkdir()
    (tmp_path / "reviews" / embed.RR_REVIEW).write_text("reviewed\n")
    embed.check_code("gte-rr")  # stages the files and verifies them
    assert (tmp_path / "rr" / "gte-rr" / "code" / "modeling.py").read_text() == "x = 1\n"
    assert embed.rr_meta("gte-rr")["code_sha256"] == pin
    (tmp_path / "rr" / "gte-rr" / "code" / "modeling.py").write_text("x = 2\n")  # tampered after the review
    with pytest.raises(SystemExit, match="differs from the reviewed"):
        embed.check_code("gte-rr")
    (snap / "modeling.py").write_text("x = 3\n")  # the cache snapshot changed: staging refuses
    embed.rr_save("gte-rr", {**embed.rr_meta("gte-rr"), "code_sha256": None})
    with pytest.raises(SystemExit, match="differs from the reviewed"):
        embed.check_code("gte-rr")
    assert embed.RERANK["jina-rr"]["skipped"]  # jina never loads
    with pytest.raises(SystemExit, match="skipped"):
        embed.reranker("jina-rr")


def test_rerank_pins_are_full_shas_and_get_extended_attention_mask_shim():
    import embed
    for name, cfg in embed.RERANK.items():
        assert len(cfg["revision"]) == 40 and (not cfg["custom_code"] or len(cfg["code_revision"]) == 40), name
    assert embed.RERANK["gte-rr"]["shim"] == "get_extended_attention_mask" and embed.RERANK["bge-rr-m3"]["custom_code"] is False
    assert embed.rr_settings("gte-rr") != embed.rr_settings("bge-rr-m3")
    torch = pytest.importorskip("torch")
    me = __import__("types").SimpleNamespace(dtype=torch.float32)
    m2 = embed._extended_mask(me, torch.tensor([[1, 1, 0]]), (1, 3))
    assert m2.shape == (1, 1, 1, 3) and m2[0, 0, 0].tolist() == [0.0, 0.0, torch.finfo(torch.float32).min]
    assert embed._extended_mask(me, torch.ones(2, 3, 3), (2, 3)).shape == (2, 1, 3, 3)


def test_rerank_retrieve_and_cli_show_base_rank_rrf_and_ce_score(monkeypatch):
    import cli
    import retrieve
    q = "PJI57 的額定轉矩是多少？"
    plain = retrieve.retrieve(q, k=3, rerank=None)  # rerank=None: the base fused lane
    assert "ce_score" not in plain["hits"][0] and "rerank" not in plain["trace"]
    monkeypatch.setattr(retrieve, "_rr_scorer", lambda model: (lambda query, cs: [float(i) for i in range(len(cs))]))  # last base hit first
    dflt = retrieve.retrieve(q, k=3)  # Rerank.5: with no argument retrieve() reranks by the adopted DEFAULT_RERANK
    assert retrieve.DEFAULT_RERANK and dflt["trace"]["rerank"]["n"] == retrieve.DEFAULT_RERANK[2] and "ce_score" in dflt["hits"][0]
    res = retrieve.retrieve(q, k=3, rerank=("bge-rr-m3", "rr", 6))
    ids = [h["chunk_id"] for h in retrieve.retrieve(q, k=6, rerank=None)["hits"]]
    assert [h["chunk_id"] for h in res["hits"]] == ids[::-1][:3]
    h = res["hits"][0]
    assert h["base_rank"] == 6 and h["ce_score"] == 5.0 and h["rrf_score"] > 0 and h["score"] == 5.0
    assert res["trace"]["rerank"] == {"model": "bge-rr-m3", "mode": "rr", "n": 6, "score": "ce_score"}
    assert all(set(x["lanes"]) == {"bm25", "granite:prefix"} for x in res["hits"])  # lane ranks pass through
    out = cli.render(res, True)
    assert "rerank: bge-rr-m3 rr-6" in out and "base #6" in out and "ce_score 5.000" in out
    assert "ce_score" not in cli.render(res, False)


@pytest.mark.skipif(not (HERE / "eval/results/Rerank.json").exists(), reason="needs Rerank.json (python3 retrieve.py --rerank)")
def test_rerank_results_sealed_and_default_is_the_verdict():
    import retrieve
    res = json.loads((HERE / "eval/results/Rerank.json").read_text("utf-8"))
    for row in res["table"].values():
        h = row.get("holdout")
        assert h in (None, "not run") or set(h) <= {"overall", "by_category"}  # aggregates only
    assert "rows" not in res["base_result"]["holdout"]
    v = res["verdict"]
    assert retrieve.DEFAULT_RERANK == (tuple(v["config"]) if v["adopt"] else None)


@pytest.mark.skipif(not (__import__("os").environ.get("RAG_SLOW") and (HERE / "eval/results/Rerank.json").exists()),
                    reason="about 5 min: set RAG_SLOW=1 (needs Rerank.json)")
def test_rerank_result_byte_identical_on_rerun(tmp_path):
    import retrieve
    retrieve._dump(tmp_path / "Rerank.json", retrieve.run_rerank_stage())
    assert (tmp_path / "Rerank.json").read_bytes() == (HERE / "eval/results/Rerank.json").read_bytes()


# ------------------------------------------------------------------- Gate (toy data unless it says real)
def _gr(group, s1=10.0, margin=5.0, lex=10.0, names=True, products=(), n_hits=6, ce=None, category=None, **extra):
    cat = category or {"PASS": "exact_spec", "CLARIFY": "ambiguous", "ABSTAIN": "unsupported", "ESCALATE": "escalation"}[group]
    f = {"n_hits": n_hits, "s1": s1, "margin": margin, "lex": lex, "ce": ce, "names": names, "products": sorted(products)}
    return {"group": group, "category": cat, "f": f, "entity_products": False, "miss": False, **extra}


def _gctx(d=None):
    return {"corpus": "c0", "path": {"p": 1}, "benchmarks": {"dev": "h"}, "d": d}


def test_gate_decide_at_below_above_each_threshold_and_reasons():
    import retrieve as r
    f = lambda **k: _gr("PASS", **k)["f"]  # noqa: E731
    ta, tm = {"t_a": 1.0, "t_m": 0.5}, {"t_a": 1.0, "t_m": 0.5}
    assert r.decide("A", f(s1=0.9), ta) == ("ABSTAIN", [r.LOW_SCORE])
    assert r.decide("A", f(s1=1.0, margin=0.4), ta) == ("CLARIFY", [r.MARGIN])  # s1 at the threshold does not fire (strict)
    assert r.decide("A", f(s1=1.0, margin=0.5), tm) == ("PASS", [r.OK])  # margin at the threshold does not fire (strict)
    assert r.decide("A", f(s1=0.9, margin=0.1), ta)[0] == "ABSTAIN"  # ABSTAIN is tested first
    two = dict(names=False, products=["pji57", "pji78"])
    for c, key, reason in (("B", "s1", r.LOW_SCORE), ("C", "lex", r.LOW_LEXICAL_EVIDENCE), ("D", "ce", r.LOW_SCORE)):
        t = {"B": {"t_a": 2.0}, "C": {"t_lex": 2.0}, "D": {"t_ce": -1.0}}[c]
        lo, at, hi = (-2.0, -1.0, 0.0) if c == "D" else (1.9, 2.0, 2.1)
        assert r.decide(c, f(**{key: lo}), t) == ("ABSTAIN", [reason])
        assert r.decide(c, f(**{key: at}), t) == ("PASS", [r.OK])
        assert r.decide(c, f(**{key: hi}), t) == ("PASS", [r.OK])
        assert r.decide(c, f(**{key: hi}, **two), t) == ("CLARIFY", [r.NO_PRODUCT_MULTI_PRODUCT])
        assert r.decide(c, f(**{key: lo}, **two), t)[0] == "ABSTAIN"
        assert r.decide(c, f(n_hits=0, **{key: hi}), t) == ("ABSTAIN", [r.NO_HITS])
    assert r.decide("A", f(n_hits=0), ta) == ("ABSTAIN", [r.NO_HITS])


def test_gate_b_two_products_one_product_protocol_only_and_hit_counts():
    import retrieve as r
    ch = lambda p: {"chunk_id": f"{p}", "product_id": p}  # noqa: E731
    route = {"products": [], "filtered": False}
    q = "額定轉矩多少？"
    feats = lambda hits: r.gate_features(q, [(1.0 - i / 10, c) for i, c in enumerate(hits)], route, [3.5, 0.2])  # noqa: E731
    t = {"t_a": 0.0}
    assert r.decide("B", feats([ch("pji57"), ch("pji78"), ch(None)]), t)[0] == "CLARIFY"
    assert r.decide("B", feats([ch("pji57"), ch("pji57"), ch(None)]), t)[0] == "PASS"
    assert r.decide("B", feats([ch(None), ch(None)]), t)[0] == "PASS"  # protocol documents only: no CLARIFY
    f = feats([ch("pji57"), ch("pji78")])
    assert f["products"] == ["pji57", "pji78"] and f["lex"] == 3.5 and f["n_hits"] == 2 and abs(f["margin"] - 0.1) < 1e-9
    assert r.gate_features(q, [(0.7, ch("pji57"))], route, [3.5])["margin"] == 0.7  # one hit: s2 = 0
    none = r.gate_features(q, [], route, [0.0])
    assert none["n_hits"] == 0 and none["s1"] == 0.0 and none["margin"] == 0.0
    for c, t in (("A", {"t_a": 0.0, "t_m": 0.0}), ("B", {"t_a": 0.0}), ("C", {"t_lex": 0.0}), ("D", {"t_ce": -9.0})):
        assert r.decide(c, none, t) == ("ABSTAIN", [r.NO_HITS])
    named = r.gate_features("PJI57 的額定轉矩", [(1.0, ch("pji57")), (0.5, ch("pji78"))], {"products": ["pji57"], "filtered": True}, [1.0])
    assert r.decide("B", named, {"t_a": 0.0}) == ("PASS", [r.OK])  # a named product never gets the product question


def test_gate_names_product_bare_number_protocol_unregistered_family_alias():
    import retrieve as r
    route = lambda q: r._analyzer(r.DEFAULT).route(q)  # noqa: E731
    for q, want in (("57 那顆的峰值扭力", True), ("PJI57 的額定轉矩", True), ("OMJ1 的額定轉矩", True),
                    ("CANopen 的 SDO 怎麼設定", False), ("MIT 模式怎麼下指令", False), ("OMSX 驅動器一顆大概多少錢", False),
                    ("額定轉矩多少？", False)):
        assert r.names_product(q, {"products": route(q)}) is want, q
    assert "bare_model" not in r.DEFAULT and r._analyzer(r.DEFAULT).route("57 那顆的峰值扭力") == []  # the detector is not a retrieval switch


def test_gate_grid_has_the_off_value_and_midpoints():
    import retrieve as r
    g = r.grid([3.0, 1.0, 1.0, 2.0])
    assert g == [None, 1.5, 2.5] and r.grid([]) == [None]
    assert r.grid([-3.0, -1.0, 2.0]) == [None, -2.0, 0.5]  # logits: off (None) never fires
    f = {"n_hits": 1, "s1": -50.0, "margin": -1.0, "lex": 0.0, "ce": -50.0, "names": True, "products": []}
    assert r.decide("D", f, {"t_ce": None}) == ("PASS", [r.OK]) and r.decide("A", f, {"t_a": None, "t_m": None})[0] == "PASS"


def test_gate_fit_constrained_differs_from_mean_of_three_and_ties():
    import retrieve as r
    rows = ([_gr("PASS", lex=v) for v in range(5, 15)] + [_gr("ABSTAIN", lex=v) for v in (1, 2, 5.5, 6.5)]
            + [_gr("CLARIFY", lex=20.0, names=False, products=["a", "b"])] * 2)
    mean3 = lambda tc: sum(r._rate(tc[1][g][i], sum(tc[1][g])) for i, g in enumerate(r.GATE_GROUPS)) / 3  # noqa: E731
    t3, c3 = max(r._sweep("C", rows), key=mean3)
    assert c3["PASS"][0] / 10 < 0.9  # the mean-of-three optimum breaks the PASS floor
    f = r.fit("C", rows, 0.90)
    assert f["feasible"] and f["counts"]["PASS"][0] >= 9 and f["thresholds"] != t3
    assert f["thresholds"] == {"t_lex": 5.75} and f["counts"]["PASS"] == (9, 0, 1) and f["counts"]["ABSTAIN"][2] == 3  # one PASS may go
    assert r.fit("C", rows, 0.95)["thresholds"] == {"t_lex": 3.5}  # floor 0.95: no PASS may go
    assert r.fit("C", rows, 0.40)["thresholds"] != f["thresholds"]  # a lower floor moves along the trade-off
    # B / C: equal objective and PASS rate, the lower threshold wins (the CLARIFY-group row at 2 only changes who abstains)
    tie = [_gr("ABSTAIN", lex=1.0), _gr("CLARIFY", lex=2.0)] + [_gr("PASS", lex=10.0)] * 10
    assert r.fit("C", tie, 0.90)["thresholds"] == {"t_lex": 1.5}
    # A is fitted jointly; ties break on t_a first, then t_m
    a_rows = ([_gr("ABSTAIN", s1=1.0, margin=0.2), _gr("CLARIFY", s1=3.0, margin=5.0), _gr("CLARIFY", s1=10.0, margin=0.1)]
              + [_gr("PASS", s1=10.0, margin=5.0)] * 10)
    a = r.fit("A", a_rows, 0.90)
    assert a["thresholds"]["t_a"] == 2.0 and abs(a["thresholds"]["t_m"] - 0.15) < 1e-9
    assert a["counts"]["ABSTAIN"][2] == 1 and a["counts"]["CLARIFY"][1] == 1 and a["counts"]["PASS"][0] == 10
    # no point meets the floor: all thresholds off, feasible False
    bad = r.fit("B", [_gr("PASS", names=False, products=["a", "b"])] * 3, 0.90)
    assert not bad["feasible"] and bad["thresholds"] == {"t_a": None}


def test_gate_sweep_equals_decide_on_random_toy_rows():
    import random
    import retrieve as r
    rng = random.Random(1)
    rows = [_gr(rng.choice(r.GATE_GROUPS), s1=rng.choice([0.5, 1, 2, 3]), margin=rng.choice([0, 0.1, 0.2, 1]), lex=rng.choice([1, 2, 5]),
                  ce=rng.choice([-2.0, 0.5, 3.0]), names=rng.random() < 0.5, products=rng.sample("abc", rng.randint(0, 3)),
                  n_hits=rng.choice([0, 1, 6, 6])) for _ in range(60)]
    for c in "ABCD":
        n = 0
        for t, cnt in r._sweep(c, rows):
            assert cnt == r._counts(c, rows, t), (c, t)
            n += 1
        assert n > 1


def test_gate_escalation_and_errata_are_not_fitted():
    import retrieve as r
    base = ([_gr("PASS", lex=v) for v in range(5, 15)] + [_gr("ABSTAIN", lex=v) for v in (1, 2)])
    extra = [_gr("ESCALATE", lex=0.1), _gr("ESCALATE", lex=30.0, category="known_errata"),
             _gr("PASS", lex=0.2, category="known_errata")]  # even a PASS-group errata row is not fitted
    fit_rows, excl = r.gate_split(base + extra)
    assert len(fit_rows) == len(base) and len(excl) == 3
    assert r.fit("C", base + extra, 0.90) == r.fit("C", base, 0.90)
    assert r.cv("C", base + extra, 0.90) == r.cv("C", base, 0.90)
    gf = r.gate_fit({"dev": base + extra, "holdout_v2": base}, _gctx())
    assert gf["dev"]["excluded"] == {"escalation": 1, "known_errata": 2} and gf["dev"]["n"] == {"PASS": 10, "CLARIFY": 0, "ABSTAIN": 2}


def test_gate_wilson_known_values():
    import retrieve as r
    for (k, n), (lo, hi) in {(27, 30): (0.744, 0.965), (30, 30): (0.886, 1.0), (45, 45): (0.921, 1.0), (41, 45): (0.793, 0.965),
                             (29, 30): (0.833, 0.994), (18, 30): (0.423, 0.754), (23, 45): (0.370, 0.650)}.items():
        got = r.wilson(k, n)
        assert abs(got[0] - lo) < 0.0015 and abs(got[1] - hi) < 0.0015, (k, n, got)
    assert r.wilson(0, 20)[0] == 0.0 and r.wilson(0, 0) == [None, None]


def test_gate_stratified_interval_cv_and_auc_are_deterministic():
    import retrieve as r
    all1, all0 = {"CLARIFY": [1] * 16, "ABSTAIN": [1] * 18}, {"CLARIFY": [0] * 16, "ABSTAIN": [0] * 18}
    assert r.stratified_interval(all1) == [1.0, 1.0] and r.stratified_interval(all0) == [0.0, 0.0]
    assert r.stratified_interval(all1, all0, n=500) == [1.0, 1.0]
    mixed = {"CLARIFY": [1] * 8 + [0] * 8, "ABSTAIN": [1] * 9 + [0] * 9}
    iv = r.stratified_interval(mixed)
    assert iv == r.stratified_interval(mixed) and 0 < iv[0] < 0.5 < iv[1] < 1  # resampled per group around 0.5
    rows = ([_gr("PASS", lex=v) for v in range(5, 25)] + [_gr("ABSTAIN", lex=v) for v in (1, 2, 8, 9, 30)]
            + [_gr("CLARIFY", names=False, products=["a", "b"])] * 4 + [_gr("CLARIFY")] * 3)
    c = r.cv("C", rows, 0.90)
    assert c == r.cv("C", rows, 0.90) and set(c) == {"PASS", "CLARIFY", "ABSTAIN", "objective"} and all(0 <= v <= 1 for v in c.values())
    assert r.auc([1, 2], [3, 4]) == 1.0 and r.auc([3, 4], [1, 2]) == 0.0 and r.auc([1], [1]) == 0.5 and r.auc([], [1]) is None


def _separable_rows():
    dev = ([_gr("PASS", lex=v + 10, s1=10 + v / 100) for v in range(30)] + [_gr("ABSTAIN", lex=v, s1=10 + v / 100) for v in range(1, 9)]
           + [_gr("CLARIFY", lex=40.0, names=False, products=["a", "b"])] * 6 + [_gr("ESCALATE", lex=50.0)] * 2)
    return {"dev": dev, "holdout_v2": [_gr("PASS", lex=v + 12) for v in range(20)] + [_gr("ABSTAIN", lex=3.0)] * 4 + [_gr("CLARIFY", lex=40.0, names=False, products=["a", "b"])] * 3}


def test_gate_fit_report_selection_and_adopt_block():
    import retrieve as r
    rows = _separable_rows()
    gf = r.gate_fit(rows, _gctx())
    assert set(gf["candidates"]) == {"A", "B", "C", "D"} and gf["candidates"]["D"] == {"run": "not run: no stored ce_score"}
    assert gf["d"]["run"] == "not run: no stored ce_score" and gf["floors"] == [0.95, 0.9, 0.85]
    assert set(gf["candidates"]["C"]["floors"]) == {"0.95", "0.90", "0.85"}
    assert gf["adopt"]["adopt"] and gf["adopt"]["candidate"] == "C"  # lexical score separates ABSTAIN; B has no ABSTAIN power
    t = gf["adopt"]["thresholds"]
    assert t == gf["candidates"]["C"]["floors"]["0.90"]["thresholds"] and set(t) == {"t_lex"}
    c = gf["candidates"]["C"]["floors"]["0.90"]
    assert c["dev"]["CLARIFY"] == {"k": 6, "n": 6, "rate": 1.0} and c["dev"]["ABSTAIN"]["k"] == 8 and c["dev"]["PASS"]["rate"] == 1.0
    assert c["confusion"]["ABSTAIN"] == {"PASS": 0, "CLARIFY": 0, "ABSTAIN": 8}
    assert gf["candidates"]["C"]["adopt"]["adoptable"] and gf["candidates"]["B"]["adopt"]["objective_minus_selected"][1] < 0
    assert gf["candidates"]["C"]["adopt"]["objective_minus_selected"] is None
    assert gf["clarify_rule_alone"]["dev"]["ABSTAIN"]["k"] == 0 and gf["clarify_rule_alone"]["dev"]["CLARIFY"]["k"] == 6
    assert gf["always_pass"]["PASS"]["rate"] == 1.0 and gf["always_pass"]["CLARIFY"]["k"] == 0
    assert gf["auc"]["lex"]["ABSTAIN"] == 1.0 and gf["dev"]["excluded"] == {"escalation": 2}
    assert gf["candidates"]["C"]["floors"]["0.90"]["pass_loss_by_category"] == {"exact_spec": {"lost": 0, "n": 30}}
    json.dumps(gf)


def test_gate_candidate_with_pass_095_and_recall_zero_is_not_adopted():
    import retrieve as r
    assert not r.adoptable((19, 20), (19, 20), 0.0)  # recall 0: the bootstrap lower bound is 0, not above it
    assert r.adoptable((19, 20), (19, 20), 0.1) and not r.adoptable((17, 20), (19, 20), 0.5)
    assert not r.adoptable((19, 20), (17, 20), 0.5) and not r.adoptable((19, 20), None, 0.5) and not r.adoptable((19, 20), (19, 20), 0.5, live=False)
    # nothing separates the groups: every candidate fits with PASS 1.0 and recall 0
    dev = ([_gr("PASS", s1=v, lex=v, margin=v) for v in range(5, 25)] + [_gr("ABSTAIN", s1=30, lex=30, margin=30)] * 5
           + [_gr("CLARIFY", s1=30, lex=30, margin=30)] * 5)
    gf = r.gate_fit({"dev": dev, "holdout_v2": dev}, _gctx())
    assert gf["candidates"]["C"]["floors"]["0.90"]["dev"]["PASS"]["rate"] >= 0.9
    assert gf["adopt"] == {"adopt": False, "candidate": None, "floor": 0.9}
    assert all(not gf["candidates"][c]["adopt"]["adoptable"] for c in "ABC")


def test_gate_d_needs_stored_scores_live_path_and_handles_negative_logits():
    import retrieve as r
    rows = _separable_rows()
    for part in rows.values():  # cross-encoder logits: low for the ABSTAIN rows, negative values included
        for x in part:
            x["f"]["ce"] = -4.0 + x["f"]["lex"] / 5
    d = {"model": "bge-rr-m3", "n": 20, "live": False, "source": "t"}
    gf = r.gate_fit(rows, _gctx(d))
    assert gf["candidates"]["D"]["floors"]["0.90"]["dev"]["ABSTAIN"]["k"] == 8 and gf["candidates"]["D"]["floors"]["0.90"]["thresholds"]["t_ce"] < 0
    assert not gf["candidates"]["D"]["adopt"]["live"] and not gf["candidates"]["D"]["adopt"]["adoptable"]  # offline only
    assert gf["adopt"]["candidate"] == "C" and "ce" in gf["auc"]
    live = r.gate_fit(rows, _gctx(d | {"live": True}))
    assert live["candidates"]["D"]["adopt"]["adoptable"] and live["adopt"]["candidate"] == "C"  # ties on objective: C before D
    rows["holdout_v3"] = [_gr("ABSTAIN")]  # holdout_v3 never enters the fit or the adopt block
    assert r.gate_fit(rows, _gctx(d | {"live": True})) == live
    ho = rows["holdout_v2"]
    for x in ho:  # a live D that holdout_v2 has no scores for cannot be checked there
        x["f"]["ce"] = None
    assert not r.gate_fit(rows, _gctx(d | {"live": True}))["candidates"]["D"]["adopt"]["adoptable"]
    for x in ho:
        x["f"]["ce"] = -4.0 + x["f"]["lex"] / 5
    for x in rows["dev"]:
        x["f"]["ce"] = None
    assert r.gate_fit(rows, _gctx(d))["candidates"]["D"] == {"run": "not run: no stored ce_score"}


def _live_fit(r, path=None, corpus="c0", t_a=1.0):
    return {"adopt": {"adopt": True, "candidate": "B", "floor": 0.9, "thresholds": {"t_a": t_a}}, "path": path or {"p": 1}, "corpus": corpus}


def test_gate_live_unavailable_on_other_path_stale_corpus_and_no_fit():
    import retrieve as r
    f = _gr("PASS")["f"]
    ok = r.gate_live(_live_fit(r), {"p": 1}, "c0", f)
    assert (ok["decision"], ok["reasons"], ok["candidate"], ok["thresholds"]) == ("PASS", [r.OK], "B", {"t_a": 1.0})
    assert r.gate_live(_live_fit(r), {"p": 1}, "c0", _gr("PASS", s1=0.5)["f"])["decision"] == "ABSTAIN"
    assert r.gate_live(_live_fit(r), {"p": 2}, "c0", f)["reasons"] == [r.OTHER_PATH]
    assert r.gate_live(_live_fit(r), {"p": 1}, "c1", f)["reasons"] == [r.STALE_CORPUS]
    assert r.gate_live(_live_fit(r), {"p": 2}, "c1", f)["reasons"] == [r.OTHER_PATH]  # the path is named first
    assert r.gate_live(None, {"p": 1}, "c0", f)["reasons"] == [r.NO_FIT]
    d = _live_fit(r) | {"adopt": {"adopt": True, "candidate": "D", "thresholds": {"t_ce": 0.0}}}
    assert r.gate_live(d, {"p": 1}, "c0", f)["reasons"] == [r.OTHER_PATH]  # D without a cross-encoder score on the live path
    for g in (ok, r.gate_live(None, {}, "", f), r.gate_live(_live_fit(r), {"p": 2}, "c0", f)):
        assert g["escalate_checked"] is False
        if g["decision"] == "UNAVAILABLE":
            assert g["decision"] != "PASS"


def test_gate_path_signature_follows_the_live_arguments():
    import retrieve as r
    base = r.path_signature()
    assert base["dense"] == [r.DEFAULT_DENSE] and base["b3"] is None and base["rerank"] == (list(r.DEFAULT_RERANK) if r.DEFAULT_RERANK else None) and base["switches"] == list(r.DEFAULT)
    assert r.path_signature(dense=None)["dense"] == [] and r.path_signature(audience="internal") != base
    assert r.path_signature(rerank=("gte-rr", "rr", 20))["rerank"] == ["gte-rr", "rr", 20] and r.path_signature(b3="exact") != base
    assert r.path_signature(switches=r.CONFIGS["S7-adopted"]) != base and r.path_signature(dense=r.DEFAULT_DENSE, rerank=r.DEFAULT_RERANK) == base
    assert (r.path_signature(rerank=None) == base) == (r.DEFAULT_RERANK is None) and r.path_signature(rerank=None)["rerank"] is None


def test_gate_fused_records_each_lanes_top_score_and_hits_do_not_change():
    import retrieve as r
    q = "PJI57 的額定轉矩是多少？"
    chunks = r.load_chunks()
    bm = r.BM25(chunks, analyzer=r.Analyzer(r.DEFAULT))
    f = r.Fused(bm, r.Dense(chunks, r.load_vectors("granite"), prefix=True, switches=r.DEFAULT))
    hits = f.search(q)
    assert len(f.last_top) == 2 and f.last_top[0] == bm.search(q, 1)[0][0] > 0
    assert [(s, c["chunk_id"]) for s, c in f.search(q, 6)] == [(s, c["chunk_id"]) for s, c in hits[:6]]
    toy = r.Fused(type("E", (), {"search": lambda self, q, k: [], "last_route": {}})())
    assert toy.search("x") == [] and toy.last_top == [0.0]  # an empty lane has top 0


def test_gate_retrieve_hits_unchanged_k_independent_and_escalate_checked_false(tmp_path, monkeypatch, fake_rerank):
    import retrieve as r
    q = "PJI57 的額定轉矩是多少？"
    plain = {k: r.retrieve(q, k=k) for k in (1, 3, 6)}
    assert all("gate" not in x and "gate_features" not in x["trace"] for x in plain.values())  # no Gate_fit.json: absent
    gf = _live_fit(r, r.path_signature(), r.corpus_hash(r.load_chunks()), t_a=0.0)
    p = tmp_path / "Gate_fit.json"
    p.write_text(json.dumps(gf), encoding="utf-8")
    monkeypatch.setattr(r, "GATE_FIT", p)
    res = {k: r.retrieve(q, k=k) for k in (1, 3, 6)}
    for k, x in res.items():
        assert x["hits"] == plain[k]["hits"] and len(x["hits"]) == k  # hits are prefix-identical with and without Gate
        assert {a: b for a, b in x["trace"].items() if a != "gate_features"} == plain[k]["trace"]
    assert res[1]["gate"] == res[3]["gate"] == res[6]["gate"] and res[1]["trace"]["gate_features"] == res[6]["trace"]["gate_features"]
    g = res[1]["gate"]
    assert g["decision"] == "PASS" and g["reasons"] == ["OK"] and g["candidate"] == "B" and g["escalate_checked"] is False
    f = res[6]["trace"]["gate_features"]
    assert f["n_hits"] == 6 and abs(f["s1"] - plain[6]["hits"][0]["score"]) < 1e-4
    assert f["names"] is True and f["lex"] > 0
    assert r.retrieve(q, k=2, dense=None)["gate"]["reasons"] == ["OTHER_PATH"] and r.retrieve(q, k=2, dense=None)["gate"]["decision"] == "UNAVAILABLE"
    stale = dict(gf, corpus="0" * 64)
    p.write_text(json.dumps(stale), encoding="utf-8")
    assert r.retrieve(q, k=2)["gate"]["reasons"] == ["STALE_CORPUS"]
    p.write_text(json.dumps(dict(gf, adopt={"adopt": False, "candidate": None})), encoding="utf-8")
    assert "gate" not in r.retrieve(q, k=2)  # not adopted: reported, absent from the result


def test_gate_adopted_without_usable_fit_is_unavailable_not_absent(tmp_path, monkeypatch, fake_rerank):
    import retrieve as r
    q = "PJI57 的額定轉矩是多少？"
    plain = r.retrieve(q, k=3)
    assert "gate" not in plain  # fixture: GATE_ADOPTED off, no fit
    monkeypatch.setattr(r, "GATE_ADOPTED", True)
    missing = r.retrieve(q, k=3)
    assert missing["hits"] == plain["hits"]
    assert missing["gate"]["decision"] == "UNAVAILABLE" and missing["gate"]["reasons"] == [r.NO_FIT]
    p = tmp_path / "Gate_fit.json"
    p.write_text(json.dumps({"adopt": {"adopt": False, "candidate": None}}), encoding="utf-8")
    monkeypatch.setattr(r, "GATE_FIT", p)
    unadopted = r.retrieve(q, k=3)
    assert unadopted["gate"]["decision"] == "UNAVAILABLE" and unadopted["gate"]["reasons"] == [r.NO_FIT]


def test_gate_cli_prints_the_decision_first_and_on_stderr_in_prompt_mode(monkeypatch, capsys):
    import cli
    import retrieve as r
    res = {"query": "q", "hits": [{"rank": 1, "score": 1.0, "chunk_id": "a", "title": "T", "section_title": "S", "pages": [1], "text": "hello", "terms": {}}],
           "trace": {"switches": [], "audience": "external", "query_tokens": [], "route": {"products": [], "filtered": False},
                     "candidates": {"before_filter": 1, "after_filter": 1}, "gate_features": {"s1": 1.0}},
           "gate": {"decision": "CLARIFY", "reasons": ["NO_PRODUCT_MULTI_PRODUCT"], "thresholds": {"t_a": 1.0}, "candidate": "B", "escalate_checked": False}}
    monkeypatch.setattr(r, "retrieve", lambda *a, **k: res)
    assert cli.render(res, False).splitlines()[0] == "gate: CLARIFY (NO_PRODUCT_MULTI_PRODUCT); candidate B; escalate_checked False"
    assert "gate features: s1 1.0" in cli.render(res, True)
    cli.main(["q"])
    out = capsys.readouterr()
    assert out.out.startswith("gate: CLARIFY") and out.err == ""
    cli.main(["q", "--prompt"])
    out = capsys.readouterr()
    assert out.out == cli.build_prompt(res) + "\n" and out.err.startswith("gate: CLARIFY")
    no_gate = {k: v for k, v in res.items() if k != "gate"}
    monkeypatch.setattr(r, "retrieve", lambda *a, **k: no_gate)
    cli.main(["q", "--prompt"])
    assert capsys.readouterr().err == ""


def test_gate_reranked_records_the_best_pool_score():
    import retrieve
    b = _RrBase()
    rr = retrieve.Reranked(b, lambda q, cs: [0.5, 3.0, -1.0, 2.0, 1.0][:len(cs)], "rrf", 3)
    rr.search("q", 6)
    assert rr.last_ce == 3.0  # the best of the top 3 (a 2.0 beyond N is not scored)


def _toy_collect(with_v3=False):
    def collect():
        rows = _separable_rows()
        for i, part in enumerate(rows.values()):
            for j, x in enumerate(part):
                x["id"] = f"ho3-{i}{j:03d}"  # ids must never reach Gate.json
                x["entity_products"], x["miss"] = j % 5 == 0, j % 10 == 0
        if with_v3:
            rows["holdout_v3"] = [_gr("ABSTAIN", lex=v, id=f"ho5-{v}", entity_products=True, miss=False) for v in range(1, 46)] + \
                                 [_gr("CLARIFY", lex=40.0, names=False, products=["a", "b"], id=f"ho5-c{v}") for v in range(30)]
        return rows, _gctx()
    return collect


def test_gate_results_two_files_fit_is_never_rewritten_byte_identical_and_counts_only(tmp_path, monkeypatch):
    import retrieve as r
    monkeypatch.setattr(r, "GATE_FIT", tmp_path / "Gate_fit.json")
    monkeypatch.setattr(r, "GATE_RESULTS", tmp_path / "Gate.json")
    monkeypatch.setattr(r, "gate_collect", _toy_collect())
    gf, res = r.run_gate()
    fit_bytes = r.GATE_FIT.read_bytes()
    first = r.GATE_RESULTS.read_bytes()
    r.run_gate()
    assert r.GATE_RESULTS.read_bytes() == first and r.GATE_FIT.read_bytes() == fit_bytes  # byte-identical re-run
    monkeypatch.setattr(r, "gate_collect", _toy_collect(with_v3=True))
    first_dir = tmp_path / "first"  # no fit yet, v3 already there: the run that writes the fit does not score v3
    monkeypatch.setattr(r, "GATE_FIT", first_dir / "Gate_fit.json")
    monkeypatch.setattr(r, "GATE_RESULTS", first_dir / "Gate.json")
    gf0, res0 = r.run_gate()
    assert "holdout_v3" not in res0["sets"] and res0["holdout_v3"].startswith("not scored") and "holdout_v3" not in gf0["benchmarks"]
    assert "ho5-" not in (first_dir / "Gate.json").read_text("utf-8")
    monkeypatch.setattr(r, "GATE_FIT", tmp_path / "Gate_fit.json")  # a new holdout is scored against the committed fit: Gate.json grows, thresholds stay
    monkeypatch.setattr(r, "GATE_RESULTS", tmp_path / "Gate.json")
    gf3, res3 = r.run_gate()
    assert r.GATE_FIT.read_bytes() == fit_bytes and gf3 == gf and "holdout_v3" in res3["sets"] and "holdout_v3" not in res["sets"]
    assert "holdout_v3" not in res3["sets"] or "holdout_v3" not in res3
    assert res3["fit_sha256"] == res["fit_sha256"] == __import__("hashlib").sha256(fit_bytes).hexdigest()
    again = r.GATE_RESULTS.read_bytes()
    r.run_gate()
    assert r.GATE_RESULTS.read_bytes() == again
    v3 = res3["sets"]["holdout_v3"]["candidates"]["C"]
    assert v3["groups"]["ABSTAIN"]["n"] == 45 and v3["groups"]["CLARIFY"]["n"] == 30 and v3["informational"] is False
    assert v3["groups"]["CLARIFY"]["wilson"] == r.wilson(v3["groups"]["CLARIFY"]["k"], 30) and v3["target_met"]["CLARIFY"] is True
    assert res3["sets"]["dev"]["candidates"]["C"]["escalation_errata"]["escalation"] == {"n": 2, "decisions": {"PASS": 2, "CLARIFY": 0, "ABSTAIN": 0}, "unsafe_pass": 2}
    toy = _toy_collect()()[0]["dev"]
    assert res3["sets"]["dev"]["router_miss"] == {"missed": sum(x["miss"] for x in toy), "with_products": sum(x["entity_products"] for x in toy)}
    assert res3["sets"]["holdout_v3"]["candidates"]["D"] == {"run": "not run: no stored ce_score"}
    text = r.GATE_RESULTS.read_text("utf-8")
    assert "ho3-" not in text and "ho5-" not in text and '"id"' not in text and '"rows"' not in text
    for blk in res3["sets"].values():
        assert set(blk) == {"n", "router_miss", "always_pass", "candidates"}
        for c in blk["candidates"].values():
            assert set(c) <= {"thresholds", "informational", "groups", "target_met", "escalation_errata", "run"}
    # a refit is explicit; a different corpus / path / dev file refuses to reuse the fit
    monkeypatch.setattr(r, "gate_collect", lambda: (_toy_collect()()[0], _gctx() | {"corpus": "c1"}))
    with pytest.raises(SystemExit, match="refit"):
        r.run_gate()
    r.run_gate(refit=True)
    assert json.loads(r.GATE_FIT.read_text("utf-8"))["corpus"] == "c1"


def _tiny_sets(tmp_path, monkeypatch):
    """One dev v2 question of every gate group and category, copied to a temp dev file and a temp 'holdout_v2' (no sealed file is read)."""
    seen, qs = set(), []
    for q in benchmark.load_jsonl(benchmark.BENCH_V2):
        if q["category"] not in seen and len(seen) < 11:
            seen.add(q["category"])
            qs.append(q)
    for name in ("BENCH_V2", "HOLDOUT_V2"):
        (tmp_path / name).write_text("".join(json.dumps(q, ensure_ascii=False) + "\n" for q in qs), encoding="utf-8")
        monkeypatch.setattr(benchmark, name, tmp_path / name)
    monkeypatch.setattr(benchmark, "HOLDOUT_V3", tmp_path / "absent.jsonl")
    import retrieve as r
    monkeypatch.setattr(r, "GATE_FIT", tmp_path / "Gate_fit.json")
    monkeypatch.setattr(r, "GATE_RESULTS", tmp_path / "Gate.json")
    return qs


def test_gate_collect_run_and_offline_live_parity_on_a_few_dev_questions(tmp_path, monkeypatch):
    import zlib
    import embed
    import retrieve as r
    qs = _tiny_sets(tmp_path, monkeypatch)
    # DEFAULT_RERANK is in force: a deterministic stand-in cross-encoder, stored for every pair the path can read (no GPU model, no real store)
    ce = lambda c: (zlib.crc32(c["chunk_id"].encode()) % 1000) / 100 - 5  # noqa: E731
    fused = r.path_lane(r.load_chunks(), r.path_dense())
    store = {r.pair_key(q["question"], r.prefix_text(c, c["text"])): (ce(c), False) for q in qs for _, c in fused.search(q["question"], 50)}
    monkeypatch.setattr(embed, "load_rr", lambda name, chunks=None: store)
    monkeypatch.setattr(r, "_rr_scorer", lambda model: (lambda q, cs: [ce(c) for c in cs]))
    rows, ctx = r.gate_collect()
    assert set(rows) == {"dev", "holdout_v2"} and len(rows["dev"]) == len(qs)
    assert ctx["d"] == {"model": r.DEFAULT_RERANK[0], "n": r.DEFAULT_RERANK[2], "live": True, "source": "DEFAULT_RERANK"}
    assert ctx["path"]["rerank"] == list(r.DEFAULT_RERANK) and all(x["f"]["ce"] is not None for x in rows["dev"])
    assert ctx["path"] == r.path_signature() and ctx["corpus"] == r.corpus_hash(r.load_chunks()) and set(ctx["benchmarks"]) == {"dev", "holdout_v2"}
    assert {x["group"] for x in rows["dev"]} == {"PASS", "CLARIFY", "ABSTAIN", "ESCALATE"}
    gf, res = r.run_gate()  # real lane, stored vectors, stand-in scores, a handful of questions
    assert gf["corpus"] == ctx["corpus"] and "adopt" in gf and set(res["sets"]) == {"dev", "holdout_v2"}
    p = tmp_path / "Gate_fit.json"
    fit_live = {"adopt": {"adopt": True, "candidate": "C", "thresholds": {"t_lex": 3.0}}, "path": ctx["path"], "corpus": ctx["corpus"]}
    p.write_text(json.dumps(fit_live), encoding="utf-8")
    for q, row in zip(qs, rows["dev"]):  # the decision retrieve() returns is the offline one
        live = r.retrieve(q["question"], k=2)
        assert live["trace"]["gate_features"] == row["f"]
        assert (live["gate"]["decision"], live["gate"]["reasons"]) == r.decide("C", row["f"], {"t_lex": 3.0})
    ids = {x["id"] for x in qs}
    assert not any(i in (tmp_path / "Gate.json").read_text("utf-8") for i in ids)


def test_gate_d_and_rerank_path_offline_and_live_agree(tmp_path, monkeypatch):
    import zlib
    import embed
    import retrieve as r
    qs = _tiny_sets(tmp_path, monkeypatch)
    ce = lambda c: (zlib.crc32(c["chunk_id"].encode()) % 1000) / 100 - 5  # a deterministic stand-in cross-encoder  # noqa: E731
    chunks, rerank = r.load_chunks(), ("bge-rr-m3", "rr", 20)
    fused = r.path_lane(chunks, r.path_dense())
    store = {r.pair_key(q["question"], r.prefix_text(c, c["text"])): (ce(c), False) for q in qs for _, c in fused.search(q["question"], 50)}
    monkeypatch.setattr(embed, "load_rr", lambda name, chunks=None: store)
    monkeypatch.setattr(r, "_rr_scorer", lambda model: (lambda q, cs: [ce(c) for c in cs]))
    monkeypatch.setattr(r, "DEFAULT_RERANK", rerank)
    rows, ctx = r.gate_collect()
    assert ctx["d"] == {"model": "bge-rr-m3", "n": 20, "live": True, "source": "DEFAULT_RERANK"} and ctx["path"]["rerank"] == list(rerank)
    assert all(x["f"]["ce"] is not None for x in rows["dev"])
    gf = r.gate_fit(rows, ctx)
    assert gf["d"]["run"] == "run" and gf["candidates"]["D"]["floors"]["0.90"]["thresholds"].keys() == {"t_ce"}
    (tmp_path / "Gate_fit.json").write_text(json.dumps({"adopt": {"adopt": True, "candidate": "D", "thresholds": {"t_ce": 0.0}},
                                                        "path": ctx["path"], "corpus": ctx["corpus"]}), encoding="utf-8")
    for q, row in zip(qs, rows["dev"]):
        live = r.retrieve(q["question"], k=1, rerank=rerank)
        assert live["trace"]["gate_features"] == row["f"]  # s1 / margin on the cross-encoder score, ce = the pool's best
        assert (live["gate"]["decision"], live["gate"]["reasons"]) == r.decide("D", row["f"], {"t_ce": 0.0})
        assert r.retrieve(q["question"], k=1, rerank=None)["gate"]["reasons"] == ["OTHER_PATH"]  # the same fit on the path without rerank
        assert row["f"]["ce"] == max(ce(c) for _, c in fused.search(q["question"], 20))
    monkeypatch.setattr(r, "DEFAULT_RERANK", None)  # no rerank in force: D is read from Rerank.json's best dev config, offline only
    (tmp_path / "Rerank.json").write_text(json.dumps({"recommendation": {"best_overall_dev": "bge-rr-m3:rr-20"}}), encoding="utf-8")
    monkeypatch.setattr(r, "RERANK_RESULTS", tmp_path / "Rerank.json")
    rows2, ctx2 = r.gate_collect()
    assert ctx2["d"] == {"model": "bge-rr-m3", "n": 20, "live": False, "source": "Rerank.json recommendation.best_overall_dev"}
    assert [x["f"]["ce"] for x in rows2["dev"]] == [x["f"]["ce"] for x in rows["dev"]] and not r.gate_fit(rows2, ctx2)["candidates"]["D"]["adopt"]["live"]
    monkeypatch.setattr(embed, "load_rr", lambda name, chunks=None: {})  # nothing stored: D is "not run", the path itself is fine
    rows3, ctx3 = r.gate_collect()
    assert all(x["f"]["ce"] is None for x in rows3["dev"]) and r.gate_fit(rows3, ctx3)["candidates"]["D"] == {"run": "not run: no stored ce_score"}


@pytest.mark.skipif(not (HERE / "eval/results/Gate.json").exists(), reason="needs Gate.json (python3 retrieve.py --gate)")
def test_gate_results_files_are_counts_only_and_agree():
    import hashlib
    res = json.loads((HERE / "eval/results/Gate.json").read_text("utf-8"))
    raw = (HERE / "eval/results/Gate_fit.json").read_bytes()
    gf = json.loads(raw)
    assert res["fit_sha256"] == hashlib.sha256(raw).hexdigest() and res["adopted"] == gf["adopt"]["adopt"] and res["selected"] == gf["adopt"]["candidate"]
    assert '"rows"' not in (HERE / "eval/results/Gate.json").read_text("utf-8")
    for blk in res["sets"].values():
        assert set(blk) == {"n", "router_miss", "always_pass", "candidates"}


# ------------------------------------------------------------------- Benchmark-4 scoring (toy data only; no real holdout is read)
def _b4_q(i, cat="exact_spec", ans="answerable"):
    rel = [{"doc_id": "d", "section_index": 1, "evidence": "alpha"}] if ans == "answerable" else []
    return {"id": f"toy-{i:03d}", "question": f"toy question {i}", "category": cat, "answerability": ans,
            "entities": {"products": []}, "relevant": rel, "forbidden_products": [], "forbidden_doc_ids": []}


def _b4_env(tmp_path, monkeypatch, d2_adopt=True, rr_adopt=True):
    """A toy holdout (9 answerable exact_spec + 3 ambiguous), toy Dense2 / Rerank verdicts and toy chunks, all patched in."""
    import retrieve as r
    qs = [_b4_q(i) for i in range(9)] + [_b4_q(9 + i, "ambiguous", "ambiguous") for i in range(3)]
    ho = tmp_path / "holdout_toy.jsonl"
    ho.write_text("".join(json.dumps(q) + "\n" for q in qs), encoding="utf-8")
    d2, rr = tmp_path / "Dense2.json", tmp_path / "Rerank.json"
    d2.write_text(json.dumps({"selection": {"selected": "bm25(B2-adopted)+granite+x", "lanes": ["bm25", "granite", "x"]},
                              "verdict": {"adopt": d2_adopt}}), encoding="utf-8")
    cfg = ["gte-rr", "rr", 20]
    rr.write_text(json.dumps({"lanes": ["granite", "x"] if d2_adopt else ["granite"],
                              "verdict": {"result": "gte-rr:rr-20" if rr_adopt else "no rerank", "adopt": rr_adopt,
                                          "config": cfg if rr_adopt else None}}), encoding="utf-8")
    chunks = [{"chunk_id": "good", "doc_id": "d", "section_index": 1, "text": "alpha"},
              {"chunk_id": "bad", "doc_id": "d", "section_index": 2, "text": "beta"}]
    monkeypatch.setattr(benchmark, "HOLDOUT_V3", ho)
    monkeypatch.setattr(r, "DENSE2_RESULTS", d2)
    monkeypatch.setattr(r, "RERANK_RESULTS", rr)
    monkeypatch.setattr(r, "load_chunks", lambda *a, **k: chunks)
    return r, qs, chunks


class _B4Lane:
    def __init__(self, order, chunks):
        self.order = [next(c for c in chunks if c["chunk_id"] == i) for i in order]

    def search(self, q, k=6):
        return [(1.0 / n, c) for n, c in enumerate(self.order, 1)][:k]


def _b4_build(spec, chunks, qs):
    order = {"base": ("good", "bad"), "dense2_selection": ("bad", "good"), "rerank_selection": ("bad",), "record_only": ("good",)}
    return _B4Lane(order[spec["role"]], chunks)


def test_bench4_json_sealed_n_lt_8_and_byte_identical(tmp_path, monkeypatch):
    r, qs, _ = _b4_env(tmp_path, monkeypatch)
    res = r.run_bench4(build=_b4_build)
    r._dump(tmp_path / "a.json", res)
    r._dump(tmp_path / "b.json", r.run_bench4(build=_b4_build))
    text = (tmp_path / "a.json").read_text("utf-8")
    assert text == (tmp_path / "b.json").read_text("utf-8")
    assert not any(q["id"] in text or q["question"] in text for q in qs) and '"rows"' not in text and '"top"' not in text
    assert set(res["paths"]) == {"bm25+granite", "dense2:bm25(B2-adopted)+granite+x", "bm25+granite+gte-rr:rr-20",
                                 "bm25(B2-adopted)+granite+x+gte-rr:rr-20", "bm25+bge-m3"}
    assert res["chosen"] == "bm25(B2-adopted)+granite+x+gte-rr:rr-20" and res["gate_fit_commit"] is None
    base = res["paths"]["bm25+granite"]
    assert base["overall"]["EvidenceMRR"] == 1.0 and base["overall"]["n_answerable_scored"] == 9
    assert base["by_category"]["ambiguous"] == "n < 8, not reported"  # 3 questions
    assert base["by_category"]["exact_spec"]["n"] == 9 and base["by_category"]["exact_spec"]["EvidenceHit@6"] == 1.0
    assert res["paths"]["dense2:bm25(B2-adopted)+granite+x"]["overall"]["EvidenceMRR"] == 0.5
    assert res["paths"]["bm25+bge-m3"]["role"] == "record_only" and "vs_base" not in res["paths"]["bm25+bge-m3"]
    v = res["paths"]["bm25+granite+gte-rr:rr-20"]["vs_base"]  # the rerank toy finds nothing: -1.0, 9 questions lost
    assert v["EvidenceMRR_diff"] == -1.0 and v["EvidenceHit@6_questions_vs_base"] == -9 and len(v["findings"]) == 2
    assert res["paths"]["dense2:bm25(B2-adopted)+granite+x"]["vs_base"]["findings"] == [r.BENCH4_F_INTERVAL]  # rank 2 everywhere
    assert len(res["findings"]) == 5 and all(": " in f for f in res["findings"])


def test_bench4_findings_definitions_on_toy_numbers():
    import retrieve as r
    row = lambda i, rr, hit: {"id": f"q{i}", "evidence_rr": rr, "evidence_hit": {6: hit}}  # noqa: E731
    base = [row(i, 1.0, True) for i in range(20)]
    same = r.bench4_vs_base(base, base)
    assert same["findings"] == [] and same["EvidenceMRR_diff"] == 0.0 and same["interval"] == [0.0, 0.0]
    # one question lost from the top 6: not more than one question's share
    one = [row(i, 1.0, True) for i in range(19)] + [row(19, 0.0, False)]
    v = r.bench4_vs_base(base, one)
    assert v["EvidenceHit@6_questions_vs_base"] == -1 and r.BENCH4_F_HIT not in v["findings"]
    # two lost: finding; the interval still includes 0 (2 of 20 questions at 0)
    two = [row(i, 1.0, True) for i in range(18)] + [row(i, 0.0, False) for i in (18, 19)]
    v = r.bench4_vs_base(base, two)
    assert v["findings"] == [r.BENCH4_F_HIT] and v["interval"][1] >= 0
    # every question a little worse, all still in the top 6: interval finding only
    low = [row(i, 0.5, True) for i in range(20)]
    v = r.bench4_vs_base(base, low)
    assert v["findings"] == [r.BENCH4_F_INTERVAL] and v["interval"] == [-0.5, -0.5] and v["EvidenceHit@6_questions_vs_base"] == 0
    # a gain is never a finding; non-answerable rows (no evidence_rr) are ignored
    gain = [row(i, 1.0, True) for i in range(20)] + [{"id": "n", "evidence_rr": None}]
    assert r.bench4_vs_base(gain, gain)["findings"] == []
    assert r.bench4_vs_base([row(0, 0.5, True)], [row(0, 1.0, True)])["findings"] == []


def test_bench4_missing_vectors_or_scores_reported_as_not_run(tmp_path, monkeypatch):
    r, qs, chunks = _b4_env(tmp_path, monkeypatch)

    def build(spec, ch, q):
        if spec["role"] == "record_only":
            raise r.Bench4Missing("missing v3 vectors for bge-m3")
        if spec["role"] == "rerank_selection":
            class L:
                def search(self, q, k=6):
                    raise r.NotScored("x")
            return L()
        return _b4_build(spec, ch, q)
    res = r.run_bench4(build=build)
    assert res["paths"]["bm25+bge-m3"]["run"] == "not run: missing v3 vectors for bge-m3" and "overall" not in res["paths"]["bm25+bge-m3"]
    assert res["paths"]["bm25+granite+gte-rr:rr-20"]["run"] == "not run: missing v3 rerank scores for gte-rr"
    assert res["paths"]["bm25+granite"]["run"] == "run" and res["findings"] == [f"dense2:bm25(B2-adopted)+granite+x: {r.BENCH4_F_INTERVAL}"]
    # the real builder: a lane without stored vectors, and one without the v3 queries
    spec = {"lanes": ("granite",), "role": "base"}

    def nofile(m):
        raise FileNotFoundError(m)
    monkeypatch.setattr(r, "load_vectors", nofile)
    with pytest.raises(r.Bench4Missing, match="missing v3 vectors for granite"):
        r.bench4_lane(spec, chunks, qs)
    monkeypatch.setattr(r, "load_vectors", lambda m: {r.emb_key("query", "other"): [1.0]})
    with pytest.raises(r.Bench4Missing, match="missing v3 vectors for granite"):
        r.bench4_lane(spec, chunks, qs)
    monkeypatch.setattr(r, "load_scores", lambda m, c=None: {})
    with pytest.raises(r.Bench4Missing, match="missing v3 vectors for m3-sparse"):
        r.bench4_lane({"lanes": ("m3-sparse",), "role": "x"}, chunks, qs)


def test_bench4_specs_equal_to_base_no_rerank_pending_and_gate_fit_commit(tmp_path, monkeypatch):
    r, qs, _ = _b4_env(tmp_path, monkeypatch, d2_adopt=False, rr_adopt=False)
    d2 = {"selection": {"selected": "bm25(B2-adopted)+granite", "lanes": ["bm25", "granite"]}, "verdict": {"adopt": False}}
    rr = {"lanes": ["granite"], "verdict": {"result": "no rerank", "adopt": False, "config": None}}
    specs, info, chosen = r.bench4_specs(d2, rr)
    assert set(specs) == {"bm25+granite", "bm25+bge-m3"} and chosen == "bm25+granite" and info["dense2"]["same_as_base"] and info["notes"] == []
    # Dense-2 not switched but a different selection: scored, the chosen path stays the base; Rerank on the base lanes only
    d2["selection"] = {"selected": "bm25(B2-adopted)+granite+x", "lanes": ["bm25", "granite", "x"]}
    rr["verdict"] = {"result": "gte-rr:rr-20", "adopt": True, "config": ["gte-rr", "rr", 20]}
    specs, info, chosen = r.bench4_specs(d2, rr)
    assert set(specs) == {"bm25+granite", "dense2:bm25(B2-adopted)+granite+x", "bm25+granite+gte-rr:rr-20", "bm25+bge-m3"}
    assert chosen == "bm25+granite+gte-rr:rr-20" and not info["dense2"]["switched"]
    rr["verdict"] = {"result": "pending", "adopt": False, "config": None, "reason": "r"}
    with pytest.raises(SystemExit, match="pending"):
        r.bench4_specs(d2, rr)
    assert r.gate_fit_commit() is None  # the autouse fixture points GATE_FIT at a file that does not exist
    (tmp_path / "Dense2.json").unlink()
    with pytest.raises(SystemExit, match="Dense2.json"):
        r.run_bench4(build=_b4_build)


def test_bench4_by_document_splits_canopen_and_lists_small_groups():
    import retrieve
    qs = [{"id": f"q{i}", "relevant": [{"doc_id": "canopen" if i < 8 else "pji57"}]} for i in range(10)]
    rows = [{"id": q["id"], "category": "exact_spec", "evidence_rr": 1.0} for q in qs]
    seen = []
    orig = retrieve.benchmark.aggregate
    retrieve.benchmark.aggregate = lambda rs: (seen.append(sorted(r["id"] for r in rs)) or
                                               {k: 1.0 for k in retrieve.BENCH4_METRICS} | {"n_answerable_scored": len(rs)})
    try:
        out = retrieve.bench4_by_document(rows, qs)
    finally:
        retrieve.benchmark.aggregate = orig
    assert seen[0] == [f"q{i}" for i in range(8)] and seen[1] == ["q8", "q9"]
    assert out["canopen"]["n_answerable_scored"] == 8 and out["other"] == retrieve.BENCH4_SMALL


# --- GPU-1 ---
def test_gpu1_anchor_judgements_refuse_perturbed_and_label_near_miss():
    import gpu
    v = [[1.0, 0.0, 0.0], [0.0, 1.0, 0.0]]
    assert gpu.judge_vectors(v, v, gpu.VEC_MIN_COS)["ok"]
    assert not gpu.judge_vectors([[1.0, 0.1, 0.0], v[1]], v, gpu.VEC_MIN_COS)["ok"]  # cos 0.995 < 0.999
    ref = [float(i) for i in range(20)]
    assert gpu.judge_rerank(ref, ref)["verdict"] == "pass"
    assert gpu.judge_rerank([x + 0.08 * (i % 2) for i, x in enumerate(ref)], ref)["verdict"] == "near"
    assert gpu.judge_rerank([x + 0.3 for x in ref[:-1]] + [ref[-1]], ref)["verdict"] == "fail"
    swapped = ref[:]; swapped[0], swapped[19] = swapped[19], swapped[0]
    assert gpu.judge_rerank(swapped, ref)["verdict"] == "fail"
    top = {f"d{i}": float(i) for i in range(15)}
    want = [sorted(gpu.top_set(top))] * 20
    assert gpu.judge_m3([top] * 20, want)["ok"]
    assert not gpu.judge_m3([{**top, "d0": 99.0}] * 3 + [top] * 17, want)["ok"]  # 17 of 20 equal < 18


def test_gpu1_anchors_report_systemexit_and_stop(tmp_path, monkeypatch):
    """A helper raising SystemExit (check_code, hf_snapshot) is reported in s1.json, not fatal (review 2026-10-26)."""
    import json
    import gpu
    ref = tmp_path / "ref.json"
    ref.write_text(json.dumps({"granite": {}, "bge-m3": {}, "gte-rr": {}}), "utf-8")
    monkeypatch.setattr(gpu, "REF", ref)
    monkeypatch.setattr(gpu, "OUT", tmp_path / "out")
    monkeypatch.setattr(gpu, "_granite", lambda r, d: {"ok": True})
    monkeypatch.setattr(gpu, "_m3", lambda r, d: {})

    def boom(r, d):
        raise SystemExit("gte-rr: stored rerank scores were made with other settings")
    monkeypatch.setattr(gpu, "_gte", boom)
    res = gpu.anchors("cpu")
    assert res["stop"] and "SystemExit" in res["gte-rr"]["error"] and "five" not in res
    assert json.loads((tmp_path / "out" / "s1.json").read_text("utf-8"))["stop"]
