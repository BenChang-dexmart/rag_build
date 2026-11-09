"""Benchmark-5 tooling (MILESTONES Benchmark-5 item 6): bv5 plan, same-fact reference split, lexical overlap, merge,
validate, embed. Toy data and a temporary work directory only; the sealed directory and holdout files are never read.
Run: pytest test_bv5.py
"""
import json
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE / "eval"))
import benchmark  # noqa: E402
import bv2  # noqa: E402

CHUNK_TEXT = {0: "The abort code is 0x06020000 when the object does not exist. Node ID defaults to 1.",
              1: "對照表 節點編號 預設值為 1，可由參數改變。 Heartbeat time is set by 0x1017."}


def _row(i, question, ev, lang, sec=0, cat="technical_identifier", notes=""):
    return {"id": i, "question": question, "category": cat, "answerability": "answerable",
            "entities": {"identifiers": [], "products": []},
            "relevant": [{"doc_id": "canopen", "section_index": sec, "section_title": f"T{sec}", "evidence": ev}],
            "relevant_chunk_ids": [], "forbidden_products": [], "forbidden_doc_ids": [], "expected_gate": "PASS",
            "answer_key": "a", "notes": f"role:x lang:{lang} {notes}".strip()}


def _write(path, rows, fill=None):
    for q in rows if fill else []:
        q["relevant_chunk_ids"] = benchmark.resolve_chunk_ids(q, fill)
    path.write_text("".join(json.dumps(q, ensure_ascii=False) + "\n" for q in rows), "utf-8")
    return path


@pytest.fixture
def toy(tmp_path, monkeypatch):
    """bv2 in bv5 mode with a temporary work directory, toy chunks and empty v2 dev / en dev / holdout_v4 files."""
    monkeypatch.setattr(bv2, "STAGE", "bv2")
    monkeypatch.setattr(bv2, "WORK", tmp_path / "bv2")
    for k, v in (("dev", "bv2"), ("holdout", "ho3")):
        monkeypatch.setitem(bv2.PREFIX, k, v)
    bv2.configure("bv5")
    chunks = [{"chunk_id": f"canopen:v:s{s:03d}:c001", "doc_id": "canopen", "section_index": s, "section_title": f"T{s}",
               "text": t} for s, t in CHUNK_TEXT.items()]
    _write(tmp_path / "chunks.jsonl", chunks)
    for name, fname in (("CHUNKS", "chunks.jsonl"), ("BENCH_V2", "v2.jsonl"), ("BENCH_EN", "benchmark_v2_dev_en.jsonl"),
                        ("HOLDOUT_V4", "holdout_v4.jsonl")):
        monkeypatch.setattr(benchmark, name, tmp_path / fname)
    _write(tmp_path / "v2.jsonl", [])
    return tmp_path


# ------------------------------------------------------------------ plan
def _plan(which):
    return [b for b in json.loads((bv2.WORK / "plan.json").read_text("utf-8")) if b["set"] == which]


def test_bv5_dev_plan_quotas_prefix_and_refusal(tmp_path, monkeypatch):
    monkeypatch.setattr(bv2, "STAGE", "bv2")
    monkeypatch.setattr(bv2, "WORK", tmp_path / "bv2")
    for k, v in (("dev", "bv2"), ("holdout", "ho3")):
        monkeypatch.setitem(bv2.PREFIX, k, v)
    bv2.configure("bv5")
    assert bv2.WORK == tmp_path / "bv5" and bv2.PREFIX == {"dev": "en", "holdout": "ho5"}
    with pytest.raises(SystemExit, match="needs the set"):
        bv2.plan("")
    bv2.plan("dev")
    dev = _plan("dev")
    v2_used = {(r["doc_id"], r["section_index"]) for q in benchmark.load_jsonl(benchmark.BENCH_V2) for r in q["relevant"]}
    can_secs = {tuple(k) for b in dev if b["kind"] == "canopen" for k in b["sections"]}
    assert can_secs and can_secs <= v2_used  # en dev CANopen sections are ones v2 dev already uses (the fresh pool stays whole)
    cats = {}
    for b in dev:
        for c, n in b["quotas"].items():
            cats[c] = cats.get(c, 0) + n
    assert sum(cats.values()) == bv2.BV5_DEV_N and not {"ambiguous", "unsupported", "escalation", "known_errata"} & set(cats)
    # proportional to the v2 dev answerable PASS questions (largest remainder)
    ref = [q for q in benchmark.load_jsonl(benchmark.BENCH_V2) if q["answerability"] == "answerable" and q["expected_gate"] == "PASS"]
    for c, n in cats.items():
        assert abs(n - bv2.BV5_DEV_N * sum(q["category"] == c for q in ref) / len(ref)) < 1
    assert all(b["lang"] == "en" and b["batch"].startswith("en-D") and "English" in b["phrasing"] and "lang:en" in b["phrasing"] for b in dev)
    assert all(b["kind"] != "cross" or set(b["quotas"]) == {"cross_product_disambiguation"} for b in dev)
    assert (bv2.WORK / "src" / "en-D01.txt").exists() and not _plan("holdout")
    (bv2.WORK / "draft" / "en-D01.jsonl").write_text("", "utf-8")
    with pytest.raises(SystemExit, match="drafts exist"):
        bv2.plan("dev")
    monkeypatch.setattr(benchmark, "BENCH_EN", tmp_path / "absent_en.jsonl")
    with pytest.raises(SystemExit, match="merged English dev file first"):
        bv2.plan("holdout")  # the English dev set is planned and merged first (item 3)


def test_bv5_holdout_plan_shares_english_and_fresh_canopen_pool(tmp_path, monkeypatch):
    monkeypatch.setattr(bv2, "STAGE", "bv2")
    monkeypatch.setattr(bv2, "WORK", tmp_path / "bv2")
    for k, v in (("dev", "bv2"), ("holdout", "ho3")):
        monkeypatch.setitem(bv2.PREFIX, k, v)
    bv2.configure("bv5")
    chunks, v2 = bv2.retrieve.load_chunks(), benchmark.load_jsonl(benchmark.BENCH_V2)
    used = {(r["doc_id"], r["section_index"]) for q in v2 for r in q["relevant"]}
    fresh = sorted({(c["doc_id"], c["section_index"]) for c in chunks if c["doc_id"] == "canopen"} - used)
    en_used = fresh[0]  # a merged en dev question that sits on a section v2 dev does not use
    ch = next(c for c in chunks if (c["doc_id"], c["section_index"]) == en_used)
    en_file = _write(tmp_path / "en.jsonl", [_row("en-001", "q", ch["text"][:20], "en", sec=en_used[1])])
    monkeypatch.setattr(benchmark, "BENCH_EN", en_file)
    bv2.plan("holdout")
    ho = _plan("holdout")
    tot = lambda f: sum(sum(b["quotas"].values()) for b in ho if f(b))  # noqa: E731
    assert tot(lambda b: True) == 240 and tot(lambda b: b["lang"] == "en") == 84  # 35 %
    assert [tot(lambda b, d=d: b["doc"] == d) for d in ("canopen", "mit", "pji57", "pji78", "pji106", "cross")] == [120, 24, 24, 24, 24, 24]
    assert all(b["batch"].startswith("ho5-H") and b["set"] == "holdout" for b in ho)
    assert all(f"lang:{b['lang']}" in b["phrasing"] and ("English-speaking" in b["phrasing"]) == (b["lang"] == "en") for b in ho)
    assert sum(b["doc_form"] for b in ho) >= 24  # at least 10 % of 240 asked in another notation
    assert tot(lambda b: True) - tot(lambda b: "cross_product_disambiguation" not in b["quotas"]) == 24
    can = [b for b in ho if b["kind"] == "canopen"]
    secs = [tuple(k) for b in can for k in b["sections"]]
    assert len(secs) == len(set(secs)) == len(fresh) - 1  # every fresh section dealt once; the en dev section is out
    assert set(secs) <= set(fresh) - {en_used} and all(d == "canopen" for d, _ in secs)
    assert max(len(b["sections"]) for b in can) - min(len(b["sections"]) for b in can) <= 1  # dealt by size, stride as Benchmark-4
    (bv2.WORK / "draft" / f"{ho[0]['batch']}.jsonl").write_text("", "utf-8")
    with pytest.raises(SystemExit, match="drafts exist for the holdout"):
        bv2.plan("holdout")
    bv2.plan("dev")  # the other set can still be planned; the holdout batches stay
    assert len(_plan("holdout")) == len(ho)


# ------------------------------------------------------------------ same-fact reference split
def test_bv5_reference_split_en_against_v2_dev_holdout_against_both(toy):
    e1, e2 = "The abort code is 0x06020000", "Node ID defaults to 1."
    _write(benchmark.BENCH_V2, [_row("bv2-001", "x?", e1, "zh")])
    with pytest.raises(SystemExit, match="merge the English dev set first"):
        bv2._ref("holdout")
    _write(benchmark.BENCH_EN, [_row("en-001", "y?", e2, "en")])
    assert [q["id"] for q in bv2._ref("dev")] == ["bv2-001"]
    assert [q["id"] for q in bv2._ref("holdout")] == ["bv2-001", "en-001"]
    new_en = [_row("en-D01-01", "a?", e1, "en"), _row("en-D01-02", "b?", e2, "en"), _row("en-D01-03", "c?", "Heartbeat time is set", "en", sec=1)]
    assert bv2._overlap_pairs(new_en, "dev") == ["en-D01-01: bv2-001"]  # en dev ignores itself in the reference, not en dev rows
    new_ho = [_row("ho5-H01-01", "a?", e1, "zh"), _row("ho5-H01-02", "b?", e2, "zh"), _row("ho5-H01-03", "c?", "Heartbeat time is set", "zh", sec=1)]
    assert bv2._overlap_pairs(new_ho, "holdout") == ["ho5-H01-01: bv2-001", "ho5-H01-02: en-001"]
    # Benchmark-4 item 2: an ambiguous reference question is not a fact test; the new questions are answerable only
    amb = {**_row("bv2-009", "z?", "Heartbeat time is set", "zh", sec=1), "category": "ambiguous", "answerability": "ambiguous"}
    _write(benchmark.BENCH_V2, [_row("bv2-001", "x?", e1, "zh"), amb])
    assert bv2._overlap_pairs(new_ho, "holdout") == ["ho5-H01-01: bv2-001", "ho5-H01-02: en-001"]  # ho5-H01-03 not flagged
    assert bv2._overlap_pairs(new_en, "dev") == ["en-D01-01: bv2-001"]


# ------------------------------------------------------------------ lexical overlap
def test_lexical_overlap_per_language_on_a_toy():
    chunks = [{"chunk_id": "c1", "text": "alpha beta gamma"}, {"chunk_id": "c2", "text": "你好 beta"}]
    qs = [{**_row("en-001", "alpha beta delta epsilon", "alpha", "en"), "relevant_chunk_ids": ["c1"]},  # 2 of 4
          {**_row("en-002", "alpha", "alpha", "en"), "relevant_chunk_ids": ["c1"]},                       # 1 of 1
          {**_row("ho5-001", "你好 alpha", "你好", "zh"), "relevant_chunk_ids": ["c2"]}]                 # 1 of 2
    assert bv2.lexical_overlap(qs, chunks) == {"en": {"n": 2, "mean": 0.75}, "zh": {"n": 1, "mean": 0.5}}


# ------------------------------------------------------------------ merge
def _toy_plan(toy):
    def b(name, st, lang, n, kind="canopen"):
        return {"batch": name, "set": st, "kind": kind, "doc": "canopen", "lang": lang, "quotas": {"technical_identifier": n},
                "sections": [], "phrasing": "", "doc_form": 0, "roles": []}
    (bv2.WORK / "draft").mkdir(parents=True)
    plan = [b("en-D01", "dev", "en", 4), b("ho5-H01", "holdout", "zh", 5), b("ho5-H02", "holdout", "en", 3)]
    (bv2.WORK / "plan.json").write_text(json.dumps(plan), "utf-8")
    ev = ["The abort code is 0x06020000", "when the object does not exist", "Node ID defaults to 1.", "節點編號 預設值為 1", "Heartbeat time is set"]
    secs = [0, 0, 0, 1, 1]
    en_q = ["What abort code do I get for a missing object", "What is the default node ID of the drive", "How is the heartbeat set",
            "Which index sets the heartbeat time", "Is the node ID default 1"]
    zh_q = ["物件不存在時會回什麼 abort code", "節點編號預設是多少", "心跳時間怎麼設定", "預設節點號是幾號", "改節點編號要重開機嗎"]
    bv2._save(bv2.WORK / "draft" / "en-D01.jsonl", [_row(f"en-D01-0{i}", en_q[i], ev[i], "en", secs[i]) for i in range(3)])
    # H01: four good rows and one whose language note does not match the question (an error that must print as an id only)
    ho1 = [_row(f"ho5-H01-0{i + 1}", zh_q[i], ev[i], "zh", secs[i]) for i in range(4)] + [_row("ho5-H01-05", en_q[3], ev[3], "zh", 1)]
    bv2._save(bv2.WORK / "draft" / "ho5-H01.jsonl", ho1)
    bv2._save(bv2.WORK / "draft" / "ho5-H02.jsonl", [_row(f"ho5-H02-0{i + 1}", en_q[i], ev[(i + 1) % 5], "en", secs[(i + 1) % 5]) for i in range(3)])
    bv2._set_status({q["id"]: "agreed" for f in ("en-D01", "ho5-H01", "ho5-H02") for q in bv2._load(bv2.WORK / "draft" / f"{f}.jsonl")})
    return ho1


def test_bv5_merge_shuffle_shortfall_lexical_and_sealed_output(toy, capsys):
    ho1 = _toy_plan(toy)
    assert bv2.merge("dev") == 0
    out = capsys.readouterr().out
    assert "benchmark_v2_dev_en.jsonl: 3 questions (planned 4), 0 errors" in out and "canopen/technical_identifier" in out and "3/4" in out
    assert sorted(q["id"] for q in benchmark.load_jsonl(benchmark.BENCH_EN)) == ["en-001", "en-002", "en-003"]
    assert bv2.merge("holdout") == 1  # the mismatching language note is an error
    out = capsys.readouterr().out
    first = benchmark.HOLDOUT_V4.read_bytes()
    assert "holdout_v4.jsonl: 8 questions (planned 8), 1 errors" in out
    assert "lexical overlap" in out and "'en'" in out and "'zh'" in out and "English share: 0.375" in out
    assert [l for l in out.splitlines() if l.startswith("  ")] == ["  ho5-001"]  # error lines print the id only
    assert not any(w in out for w in ("abort code", "節點編號預設", "heartbeat"))  # no question text from the sealed set
    # deterministic, and the final ids do not follow batch order (seed-0 shuffle)
    assert bv2.merge("holdout") == 1 and benchmark.HOLDOUT_V4.read_bytes() == first
    capsys.readouterr()
    idmap = json.loads((bv2.WORK / "idmap.json").read_text("utf-8"))
    batch_order = [q["id"] for f in ("ho5-H01", "ho5-H02") for q in bv2._load(bv2.WORK / "draft" / f"{f}.jsonl")]
    nums = [idmap[i] for i in batch_order]
    assert sorted(nums) == [f"ho5-{n:03d}" for n in range(1, 9)] and nums != sorted(nums)
    assert {q["id"] for q in ho1} <= set(idmap) and "en-D01-01" in idmap  # the dev ids stay in the shared id map


def test_bv5_brief_prints_the_language_rule(toy, capsys):
    _toy_plan(toy)
    plan = json.loads((bv2.WORK / "plan.json").read_text("utf-8"))
    plan[2]["phrasing"], plan[2]["roles"] = bv2.PHRASING["en"], ["customer new to the product", "maintenance technician"]
    (bv2.WORK / "plan.json").write_text(json.dumps(plan), "utf-8")
    bv2.brief("ho5-H02")
    out = capsys.readouterr().out
    assert "English-speaking" in out and "not a translation" in out and "model names" in out and "lang:en" in out


# ------------------------------------------------------------------ validate
def test_bv5_files_validate_and_holdout_prints_ids_only(toy, capsys, monkeypatch):
    rows = [_row("en-001", "What abort code do I get for a missing object", "The abort code is 0x06020000", "en"),
            _row("en-002", "How is the heartbeat set", "Heartbeat time is set", "en", sec=1)]
    chunks = benchmark.load_jsonl(benchmark.CHUNKS)
    en = _write(toy / "benchmark_v2_dev_en.jsonl", rows, chunks)
    assert benchmark.full_set(en) is False and benchmark.full_set(benchmark.HOLDOUT_V4) is False
    assert benchmark.full_set(Path("eval/benchmark_v2_dev.jsonl")) is True
    monkeypatch.setattr(sys, "argv", ["benchmark.py", "--validate", "--file", str(en)])
    assert benchmark.main() == 0  # answerable-only: the set-level category checks do not apply
    capsys.readouterr()
    other = _write(toy / "benchmark_other.jsonl", rows, chunks)
    monkeypatch.setattr(sys, "argv", ["benchmark.py", "--validate", "--file", str(other)])
    assert benchmark.main() == 1  # any other dev file still needs every category
    capsys.readouterr()
    secret = "絕不外洩的保留題文字"
    bad = _row("ho5-001", secret, "The abort code is 0x06020000", "en")  # language note says en, the question is Chinese
    ho = _write(toy / "holdout_v4.jsonl", [bad, _row("ho5-002", "ok question", "Heartbeat time is set", "en", sec=1)], chunks)
    monkeypatch.setattr(sys, "argv", ["benchmark.py", "--validate", "--file", str(ho)])
    assert benchmark.main() == 1
    out = capsys.readouterr().out
    assert "ho5-001" in out and secret not in out and "lang note" not in out


def test_bv5_language_note_rule():
    chunks = [{"doc_id": "canopen", "section_index": 0, "text": "The abort code is 0x06020000 here"}]
    good = [_row("ho5-001", "What is the abort code", "The abort code is 0x06020000", "en"),
            _row("ho5-002", "abort code 是多少", "The abort code is 0x06020000", "zh")]
    assert benchmark.bv2_problems(good, chunks) == []
    bad = [_row("ho5-003", "abort code 是多少", "The abort code is 0x06020000", "en"),
           _row("ho5-004", "What is the abort code", "The abort code is 0x06020000", "zh"),
           {**_row("ho5-005", "What is the abort code", "The abort code is 0x06020000", "en"), "notes": "role:x"},
           _row("en-006", "What is the abort code", "The abort code is 0x06020000", "zh")]
    assert [p.split(":")[0] for p in benchmark.bv2_problems(bad, chunks)] == ["ho5-003", "ho5-004", "ho5-005", "en-006"]


# ------------------------------------------------------------------ embed
def test_embed_includes_new_files_when_present_and_v2_counts_unchanged(tmp_path, monkeypatch, capsys):
    import embed
    freeze = tmp_path / "GPU1_freeze.json"
    monkeypatch.setattr(benchmark, "GPU1_FREEZE", freeze)
    monkeypatch.setattr(benchmark, "BENCH_EN", tmp_path / "absent_en.jsonl")
    monkeypatch.setattr(benchmark, "HOLDOUT_V4", tmp_path / "absent_v4.jsonl")
    v2, base = embed.queries_v2(), embed.queries()
    assert embed.queries_v4() == []
    monkeypatch.setattr(benchmark, "BENCH_EN", _write(tmp_path / "en.jsonl", [_row("en-001", "english toy question one", "x" * 8, "en")]))
    monkeypatch.setattr(benchmark, "HOLDOUT_V4", _write(tmp_path / "v4.jsonl", [_row("ho5-001", "toy 保留題 two", "x" * 8, "zh")]))
    # GPU-1 items 6/8: holdout_v4 questions enter only after the selections are frozen; en dev whenever it exists
    assert embed.queries_v4() == ["english toy question one"] and "toy 保留題 two" not in embed.queries()
    monkeypatch.setenv("HF_HUB_OFFLINE", "1")
    monkeypatch.setattr(sys, "argv", ["embed.py", "--rerank-score", "gte-rr", "--n", "20", "--sets", "holdout_v4"])
    with pytest.raises(SystemExit) as e:
        embed.main()
    assert e.value.code == 2 and "GPU1_freeze.json is missing" in capsys.readouterr().err  # refused before any model or pair work
    freeze.write_text("{}", "utf-8")
    assert embed.queries_v4() == ["english toy question one"]  # present but not committed: still refused
    monkeypatch.setattr(benchmark, "freeze_committed", lambda path=None, root=None: True)
    assert embed.queries_v4() == ["english toy question one", "toy 保留題 two"]
    assert embed.queries_v2() == v2  # meta.json truncated_v2 counts read queries_v2 only
    assert embed.queries() == base + embed.queries_v4()
    assert embed.SETS["dev_en"].name == "benchmark_v2_dev_en.jsonl" and embed.SETS["holdout_v4"].name == "holdout_v4.jsonl"
