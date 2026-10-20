"""Ingestion invariants for Milestone 1. Run: pytest test_rag.py

Unit tests use small synthetic inputs; corpus tests run the real manifest
into a temp dir once per session.
"""
import filecmp
import json
from pathlib import Path

import pytest

import ingest
from ingest import HARD_LIMIT, SOFT_LIMIT, Block, ManifestError, chunk_blocks, clean_lines, parse_blocks, parse_sections, split_oversized

HERE = Path(__file__).parent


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
    _, chunks, blocks, _ = corpus
    covered = {(c["doc_id"], c["version"], sid) for c in chunks for sid in c["source_block_ids"]}
    missing = [(b["doc_id"], b["block_id"]) for b in blocks if (b["doc_id"], b["version"], b["block_id"]) not in covered]
    assert not missing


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
    for b in blocks:  # atomic tables: every row appears in a chunk of that doc verbatim
        if b["kind"] == "table" and b["n_chars"] <= 1000:
            assert any(b["text"] in c["text"] for c in chunks if c["doc_id"] == b["doc_id"])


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
        assert c["page_granularity"] in ("chapter_range", "document_range", "unknown")
        assert (c["pages"] is None) == (c["page_granularity"] == "unknown")
    pji_pre = [c for c in chunks if c["doc_id"] == "pji57" and c["section_key"] == "preamble"]
    assert pji_pre and all(c["section_title"] is None for c in pji_pre)  # no fabricated title
    assert {c["page_granularity"] for c in chunks if c["doc_id"] == "mit"} == {"document_range"}
    assert {c["page_granularity"] for c in chunks if c["doc_id"] == "canopen"} == {"chapter_range"}
    assert {c["page_granularity"] for c in chunks if c["doc_id"].startswith("pji")} == {"unknown"}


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


def test_corpus_every_heading_line_exactly_once_and_none_synthesized(corpus):
    _, chunks, _, out = corpus
    by_source: dict = {}
    for c in chunks:
        by_source.setdefault((c["doc_id"], c["version"], Path(c["source_path"]).stem), []).append(c)
    for (doc_id, version, stem), cs in by_source.items():
        cleaned = (out / "cleaned" / doc_id / version / f"{stem}.md").read_text(encoding="utf-8")
        src = [l for l in cleaned.split("\n") if l.startswith("## ")]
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


def _fake_chunk(doc, sec, n=0):
    return {"chunk_id": f"{doc}:v:s{sec:03d}:c{n:03d}", "doc_id": doc, "section_index": sec}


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
