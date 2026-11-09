"""Benchmark-9 tooling (Generation-1 item 15 and item 0(c)): `--stage bv9` with one set / target (ident: hi9-), the plan from the
hashed gen9.py checked against item 15, check rules, provenance, merge (seed-0 shuffle, nothing written on failure, V9_EXPECT
from the merge count table), the gen1_sets binding constants and `pipeline.py update` coverage. Temporary work directories and
toy sets only: no holdout file, no dev file and no sealed draft is read (gen9.py is only imported and hashed).
Run: pytest test_bv9.py
"""
import hashlib
import importlib.util
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE / "eval"))
sys.path.insert(0, str(HERE))
import benchmark  # noqa: E402
import bv2  # noqa: E402
import gen1_sets  # noqa: E402

GEN9 = gen1_sets.GEN9


def _gen9_module():
    spec = importlib.util.spec_from_file_location("gen9_test", GEN9)
    mod = importlib.util.module_from_spec(spec)
    keep, sys.dont_write_bytecode = sys.dont_write_bytecode, True  # no __pycache__ in the sealed work dir
    try:
        spec.loader.exec_module(mod)
    finally:
        sys.dont_write_bytecode = keep
    return mod


@pytest.fixture
def gen9():
    if not GEN9.exists():
        pytest.skip("gen9.py not present")
    return _gen9_module()


def _use_bv9(monkeypatch, tmp_path):
    monkeypatch.setattr(bv2, "STAGE", "bv2")
    monkeypatch.setattr(bv2, "WORK", tmp_path / "bv2")
    monkeypatch.setattr(bv2, "PREFIX", dict(bv2.PREFIX))
    bv2.configure("bv9")
    for name in ("HOLDOUT_V7_GATE9", "HOLDOUT_V7_FACT9", "HOLDOUT_V8_IDENT", "HOLDOUT_V6", "DEV_V5"):
        monkeypatch.setattr(bv2, name, tmp_path / f"{name.lower()}.jsonl")
    for name in ("HOLDOUT_V2", "HOLDOUT_V3", "HOLDOUT_V4", "BENCH_V2", "BENCH_EN"):
        monkeypatch.setattr(benchmark, name, tmp_path / f"{name.lower()}.jsonl")
    for p in (bv2.HOLDOUT_V6, bv2.DEV_V5, bv2.HOLDOUT_V7_FACT9, benchmark.HOLDOUT_V2, benchmark.HOLDOUT_V3, benchmark.HOLDOUT_V4,
              benchmark.BENCH_V2, benchmark.BENCH_EN):
        p.write_text("", "utf-8")  # part A (HOLDOUT_V7_GATE9) stays missing: it may never be sealed
    monkeypatch.setattr(bv2, "_head_blob", lambda rel: bv2._blob(bv2.DEV_V5))


def _main(monkeypatch, args):
    monkeypatch.setattr(sys, "argv", ["bv2.py", "--stage", "bv9", *args])
    return bv2.main()


# ------------------------------------------------------------------ stage, prefix, one target
def test_bv9_stage_prefix_and_target(tmp_path, monkeypatch):
    _use_bv9(monkeypatch, tmp_path)
    assert bv2.STAGE == "bv9" and bv2.WORK == tmp_path / "bv9" and bv2.PREFIX["ident"] == "hi9"
    assert gen1_sets.PREFIX == "hi9-" and "hi9-" in gen1_sets.NEW_V5 and set(benchmark.NEW_V5) < set(gen1_sets.NEW_V5)
    assert gen1_sets.HOLDOUT_V8_IDENT.name == "holdout_v8_ident.jsonl" and benchmark.sealed(gen1_sets.HOLDOUT_V8_IDENT)
    with pytest.raises(SystemExit, match="merge ident"):
        bv2.merge("gate")
    for cmd in ("family", "spare", "drop_cap", "sample", "brief"):
        with pytest.raises(SystemExit, match="not part of the bv9 process"):
            _main(monkeypatch, [cmd, "hi9-I01"])


def test_pipeline_update_covers_the_v8_file():
    import pipeline
    sets = pipeline.update_sets()
    assert sets[-1] == gen1_sets.HOLDOUT_V8_IDENT
    assert benchmark.HOLDOUT_V7_GATE in sets and benchmark.HOLDOUT_V7_FACT in sets and benchmark.BENCH_V2 in sets  # earlier list kept


# ------------------------------------------------------------------ the plan in gen9.py (item 15) and its hashes (item 0(c))
def test_gen9_plan_matches_item_15(gen9):
    plan = gen9.PLAN
    assert bv2.bv9_plan_problems(plan) == []
    assert {c: sum(b["n"] for b in plan if b["class"] == c) for c in bv2.BV9_CLASSES} == {"i-abstain": 20, "i-cond": 20}
    for c in bv2.BV9_CLASSES:
        bs = [b for b in plan if b["class"] == c]
        assert sum(b["lang"]["zh"] for b in bs) == sum(b["lang"]["en"] for b in bs)
    assert all(b["batch"].startswith("hi9-I") and b["set"] == "ident" and not b.get("spare") for b in plan)
    assert {t for b in plan for t in b["tables"]} == set(bv2.BV9_TABLES)


@pytest.mark.parametrize("change, msg", [
    (lambda p: p[0]["lang"].update(zh=6, en=4), "lang"),
    (lambda p: p[1].update(n=12), "n 12"),
    (lambda p: p[2].update(cond="pdo-mode"), "cond"),
    (lambda p: p[3].update(spare=True), "no spare"),
    (lambda p: p[0].update(set="gate"), "set is not ident"),
    (lambda p: p.append({"batch": "hi9-I05", "set": "ident"}), "outside item 15"),
    (lambda p: p.pop(), "missing"),
])
def test_gen9_plan_changes_are_refused(gen9, change, msg):
    plan = json.loads(json.dumps(gen9.PLAN))
    change(plan)
    assert any(msg in e for e in bv2.bv9_plan_problems(plan))


def test_gen9_and_plan_hashes_recorded_in_gen1_sets(gen9):
    assert gen1_sets.GEN9_SHA256 == hashlib.sha256(GEN9.read_bytes()).hexdigest()
    st = gen1_sets.bv9_bound()
    assert st["gen9"] and st["plan9"]  # "committed" turns true once claude_2 commits gen1_sets.py
    assert st["bound"] == st["committed"]


def test_bv9_bound_is_false_for_other_files(tmp_path):
    other = tmp_path / "gen9.py"
    other.write_text("PLAN = []\n", "utf-8")
    st = gen1_sets.bv9_bound(gen9=other, plan9=tmp_path / "missing.json")
    assert st["gen9"] is False and st["plan9"] is False and st["bound"] is False


def test_bv9_plan_on_the_real_corpus_records_gen9_hash_and_refuses(gen9, tmp_path, monkeypatch, capsys):
    import lookup
    if not lookup.INDEX.exists():
        pytest.skip("index/lookup.jsonl not built")
    _use_bv9(monkeypatch, tmp_path)
    bv2.WORK.mkdir(parents=True)
    with pytest.raises(SystemExit, match="does not exist"):
        bv2.plan()
    shutil.copy(GEN9, bv2.WORK / "gen9.py")
    sha = hashlib.sha256(GEN9.read_bytes()).hexdigest()
    monkeypatch.setattr(gen1_sets, "GEN9_SHA256", "0" * 64)
    with pytest.raises(SystemExit, match="differs from gen1_sets.GEN9_SHA256"):
        bv2.plan()
    monkeypatch.setattr(gen1_sets, "GEN9_SHA256", None)
    with pytest.raises(SystemExit, match="differs from gen1_sets.GEN9_SHA256"):
        bv2.plan()
    monkeypatch.setattr(gen1_sets, "GEN9_SHA256", sha)
    bv2.plan("ident")
    out = capsys.readouterr().out
    assert "ident: 4 batches, 40 questions planned (zh 20 / en 20)" in out
    plan = json.loads((bv2.WORK / "plan.json").read_text("utf-8"))
    assert {b["gen9_sha256"] for b in plan} == {sha}
    assert hashlib.sha256((bv2.WORK / "plan.json").read_bytes()).hexdigest() == gen1_sets.PLAN9_SHA256  # same plan as recorded
    assert all(b["sections"] and {d for d, _ in b["sections"]} <= {"canopen", "mit"} for b in plan)
    assert all((bv2.WORK / "batch" / f"{b['batch']}.json").exists() and (bv2.WORK / "src" / f"{b['batch']}.txt").exists() for b in plan)
    (bv2.WORK / "draft" / "hi9-I01.jsonl").write_text("{}\n", "utf-8")
    with pytest.raises(SystemExit, match="drafts exist"):
        bv2.plan()


def test_gen9_briefs_pass_the_selfcheck(gen9):
    briefs = gen9.every_brief()
    writers = {k[1]: v for k, v in briefs.items() if k[0] == "writer"}
    assert set(writers) == {b["batch"] for b in gen9.PLAN}
    for v in writers.values():
        assert "e.g." not in v and "Gate-2" not in v and "holdout" not in v
    for k, v in briefs.items():
        gen9.selfcheck(k[0], v)  # raises on a leak
    with pytest.raises(ValueError, match="refused"):
        gen9.selfcheck("writer", "a brief that mentions Gate-2")


# ------------------------------------------------------------------ toy work directory
CHUNKS = [
    ("canopen", 1, ["9 DEV 參數"], "參數 09-22 設定節點 ID，範圍 1 到 127。控制字物件 6040h。"),
    ("canopen", 2, ["12 M0X 參數"], "參數 09-22 設定節點編號，範圍 1 到 63。狀態字物件 6041h。"),
    ("canopen", 3, ["14 OMSX 參數"], "參數 09-22 設定節點位址，範圍 1 到 31。"),
    ("mit", 1, ["6 參數"], "MIT 模式命令長度 8 bytes，位置範圍 -12.5 到 12.5 rad。"),
]


def _chunks():
    return [{"chunk_id": f"{d}:v:s{s:03d}:c001", "doc_id": d, "section_index": s, "section_title": f"T{s}", "section_path": p,
             "text": t} for d, s, p, t in CHUNKS]


def _rel(doc, sec, ev):
    return {"doc_id": doc, "section_index": sec, "section_title": f"T{sec}", "evidence": ev}


def _q(i, question, notes, cat="technical_identifier", ans="answerable", gate="PASS", rel=(), key="x", ids=()):
    return {"id": i, "question": question, "category": cat, "answerability": ans, "entities": {"identifiers": list(ids),
            "products": []}, "relevant": list(rel), "relevant_chunk_ids": [], "forbidden_products": [],
            "forbidden_doc_ids": [], "expected_gate": gate, "answer_key": key, "notes": notes}


def _toy_plan():
    return [
        {"batch": "hi9-I01", "set": "ident", "class": "i-abstain", "n": 2, "lang": {"zh": 1, "en": 1}, "quotas": {"zh": 1, "en": 1},
         "tables": ["T1", "T10"], "sections": [], "roles": []},
        {"batch": "hi9-I03", "set": "ident", "class": "i-cond", "n": 2, "lang": {"zh": 1, "en": 1}, "quotas": {"zh": 1, "en": 1},
         "tables": ["T7"], "cond": "family", "sections": [], "roles": []},
    ]


AB = "class:i-abstain"
FAM = [_rel("canopen", 1, "參數 09-22 設定節點 ID，範圍 1 到 127"), _rel("canopen", 2, "參數 09-22 設定節點編號，範圍 1 到 63")]
TOY_DRAFTS = {
    "hi9-I01": [
        _q("hi9-I01-01", "物件 6099h 的預設值是多少？", f"lang:zh role:integrator {AB} table:T10", "unsupported", "unanswerable",
           "ABSTAIN", ids=["6099h"]),
        _q("hi9-I01-02", "What does parameter 07-99 set?", f"lang:en role:technician {AB} table:T1", "unsupported", "unanswerable",
           "ABSTAIN", ids=["07-99"]),
    ],
    "hi9-I03": [
        _q("hi9-I03-01", "參數 09-22 的設定範圍是多少？", "lang:zh role:integrator class:i-cond table:T7 cond:family",
           rel=FAM, key="1 到 127; 1 到 63", ids=["09-22"]),
        _q("hi9-I03-02", "What range does parameter 09-22 accept?", "lang:en role:customer class:i-cond table:T7 cond:family",
           rel=FAM, key="1 to 127; 1 to 63", ids=["09-22"]),
    ],
}


@pytest.fixture
def toy9(tmp_path, monkeypatch):
    (tmp_path / "chunks.jsonl").write_text("".join(json.dumps(c, ensure_ascii=False) + "\n" for c in _chunks()), "utf-8")
    monkeypatch.setattr(benchmark, "CHUNKS", tmp_path / "chunks.jsonl")
    _use_bv9(monkeypatch, tmp_path)
    for d in ("draft", "batch", "check", "verify", "dispute") + bv2.BV9_KINDS:
        (bv2.WORK / d).mkdir(parents=True, exist_ok=True)
    (bv2.WORK / "gen9.py").write_text("PLAN = []  # toy\n", "utf-8")
    sha = hashlib.sha256((bv2.WORK / "gen9.py").read_bytes()).hexdigest()
    monkeypatch.setattr(gen1_sets, "GEN9_SHA256", sha)
    plan = [{**b, "gen9_sha256": sha} for b in _toy_plan()]
    (bv2.WORK / "plan.json").write_text(json.dumps(plan, ensure_ascii=False), "utf-8")
    for name, rows in TOY_DRAFTS.items():
        bv2._save(bv2.WORK / "draft" / f"{name}.jsonl", rows)
    return tmp_path


def _all_steps(capsys=None):
    """Every row agreed, then samefact (PASS) / topic (ABSTAIN), neardup and audit markers; in-set overlap judged different."""
    ids = [q["id"] for rows in TOY_DRAFTS.values() for q in rows]
    bv2._set_status({i: "agreed" for i in ids})
    flagged = bv2._partners(bv2._overlap_pairs())
    assert set(flagged) == {"hi9-I03-01", "hi9-I03-02"}  # the two I-COND rows share evidence
    for b in TOY_DRAFTS:
        for kind in ("samefact", "topic", "neardup", "audit"):
            dec = {i: {"action": "different", "compared": sorted(o)} for i, o in flagged.items()
                   if i.startswith(b) and kind == "samefact"}
            (bv2.WORK / kind / f"{b}.json").write_text(json.dumps(dec), "utf-8")
            bv2.apply(b, kind)
    if capsys:
        capsys.readouterr()


def test_bv9_check_passes_the_toy_batches(toy9, capsys):
    for b in TOY_DRAFTS:
        assert bv2.check(b) == 0, (bv2.WORK / "check" / f"{b}.txt").read_text("utf-8")


@pytest.mark.parametrize("batch, n, change, reason", [
    ("hi9-I01", 0, lambda q: q["entities"].update(identifiers=[]), "entities.identifiers is empty"),
    ("hi9-I01", 0, lambda q: q["entities"].update(identifiers=["6098h"]), "identifiers not written in the question"),
    ("hi9-I01", 0, lambda q: q.update(question="PJI57 的物件 6099h 預設值是多少？"), "CANopen / MIT only"),
    ("hi9-I01", 0, lambda q: q.update(expected_gate="PASS", answerability="answerable", category="technical_identifier",
                                      relevant=FAM[:1]), "I-ABSTAIN rows are unsupported"),
    ("hi9-I01", 0, lambda q: q.update(notes=q["notes"].replace("table:T10", "table:T7")), "table note"),
    ("hi9-I01", 0, lambda q: q.update(notes=q["notes"].replace("lang:zh", "lang:en")), "lang note"),
    ("hi9-I01", 1, lambda q: q.update(notes=q["notes"] + " cond:family"), "cond notes belong to I-COND rows"),
    ("hi9-I01", 1, lambda q: q.update(notes=q["notes"] + " family:x"), "unknown or empty note token"),
    ("hi9-I03", 0, lambda q: q.update(question="DEV 驅動器參數 09-22 的設定範圍是多少？"), "names a drive family"),
    ("hi9-I03", 0, lambda q: q.update(relevant=FAM[:1]), "at least two"),
    ("hi9-I03", 0, lambda q: q.update(relevant=[FAM[0], _rel("mit", 1, "MIT 模式命令長度 8 bytes")]), "fewer than two drive families"),
    ("hi9-I03", 1, lambda q: q.update(notes=q["notes"].replace("cond:family", "cond:pdo-mode")), "condition kind family"),
    ("hi9-I03", 1, lambda q: q.update(category="alias"), "I-COND rows are answerable / PASS"),
    ("hi9-I03", 1, lambda q: q.update(notes=q["notes"].replace("class:i-cond", "class:i-abstain")), "class note"),
])
def test_bv9_check_rules(toy9, capsys, batch, n, change, reason):
    rows = json.loads(json.dumps(TOY_DRAFTS[batch]))
    change(rows[n])
    bv2._save(bv2.WORK / "draft" / f"{batch}.jsonl", rows)
    assert bv2.check(batch) == 1
    assert reason in (bv2.WORK / "check" / f"{batch}.txt").read_text("utf-8")
    assert "09-22 的" not in capsys.readouterr().out  # stdout: ids and counts only


def test_bv9_per_batch_language_quota(toy9, capsys):
    rows = json.loads(json.dumps(TOY_DRAFTS["hi9-I01"]))
    rows.append(_q("hi9-I01-03", "物件 6098h 的單位是什麼？", f"lang:zh role:integrator {AB} table:T10", "unsupported",
                   "unanswerable", "ABSTAIN", ids=["6098h"]))
    bv2._save(bv2.WORK / "draft" / "hi9-I01.jsonl", rows)
    assert bv2.check("hi9-I01") == 1
    assert "more lang:zh rows than the batch plans" in (bv2.WORK / "check" / "hi9-I01.txt").read_text("utf-8")


def test_bv9_provenance_on_i_cond_only(toy9, capsys, monkeypatch):
    assert _main(monkeypatch, ["provenance", "hi9-I03"]) == 0
    with pytest.raises(SystemExit, match="I-COND batches only"):
        bv2.provenance9("hi9-I01")
    rows = json.loads(json.dumps(TOY_DRAFTS["hi9-I03"]))
    rows[0]["answer_key"] = "1 到 255"
    bv2._save(bv2.WORK / "draft" / "hi9-I03.jsonl", rows)
    assert bv2.provenance9("hi9-I03") == 1
    assert "back to writer 1: hi9-I03-01" in capsys.readouterr().out


def test_bv9_novelty_needs_benchmark8_part_b_not_part_a(toy9, capsys, monkeypatch):
    assert not bv2.HOLDOUT_V7_GATE9.exists()
    assert _main(monkeypatch, ["jaccard"]) == 0  # part A missing is fine
    bv2.HOLDOUT_V7_FACT9.unlink()
    with pytest.raises(SystemExit, match="part B"):
        bv2.jaccard9()


def test_bv9_comparison_agents_only_keep_or_drop(toy9, capsys):
    (bv2.WORK / "neardup" / "hi9-I01.json").write_text(json.dumps({"hi9-I01-01": {"action": "rewrite", "row": {}}}), "utf-8")
    with pytest.raises(SystemExit, match="drop only"):
        bv2.apply("hi9-I01", "neardup")
    with pytest.raises(SystemExit, match="kind is one of"):
        bv2.apply("hi9-I01", "family")


def test_merge_ident_writes_shuffled_ids_and_expect_table(toy9, capsys):
    _all_steps(capsys)
    assert bv2.merge("ident") == 0
    out = capsys.readouterr().out
    assert "holdout_v8_ident.jsonl: 4 questions written" in out and "未經人工核對" in out and gen1_sets.DISCLOSURE in out
    assert "shortfall per batch (merged/planned, no floor): none" in out
    rows = benchmark.load_jsonl(bv2.HOLDOUT_V8_IDENT)
    assert sorted(q["id"] for q in rows) == [f"hi9-{n:03d}" for n in range(1, 5)]
    idmap = json.loads((bv2.WORK / "idmap.json").read_text("utf-8"))
    order = [k for k, _ in sorted(idmap.items(), key=lambda kv: kv[1])]
    assert order != sorted(order)  # ids do not follow batch order
    exp = json.loads((bv2.WORK / "v9_expect.json").read_text("utf-8"))
    assert exp == gen1_sets.v9_cells(rows)
    assert exp == {"total": 4, "cells": {"i-abstain|en|ABSTAIN|-": 1, "i-abstain|zh|ABSTAIN|-": 1,
                                         "i-cond|en|PASS|family": 1, "i-cond|zh|PASS|family": 1}}
    first = bv2.HOLDOUT_V8_IDENT.read_bytes()
    assert bv2.merge("ident") == 0 and bv2.HOLDOUT_V8_IDENT.read_bytes() == first  # deterministic seed-0 shuffle
    assert gen1_sets.v9_expect_check(rows, exp) == exp
    for q in rows:
        assert benchmark.validate([q], _chunks(), full_set=False) == []


def test_merge_lists_the_shortfall(toy9, capsys):
    _all_steps(capsys)
    bv2._set_status({"hi9-I03-02": "dropped"})
    assert bv2.merge("ident") == 0
    assert "'hi9-I03': '1/2'" in capsys.readouterr().out


def test_merge_refuses_and_writes_nothing(toy9, capsys):
    _all_steps(capsys)
    mk = json.loads((bv2.WORK / "markers.json").read_text("utf-8"))
    del mk["audit"]["hi9-I01-01"]
    (bv2.WORK / "markers.json").write_text(json.dumps(mk), "utf-8")
    assert bv2.merge("ident") == 1
    out = capsys.readouterr().out
    assert "refused (nothing written)" in out and "hi9-I01-01" in out and "6099h" not in out
    assert not bv2.HOLDOUT_V8_IDENT.exists() and not (bv2.WORK / "v9_expect.json").exists() and not (bv2.WORK / "idmap.json").exists()


def test_merge_refuses_an_unjudged_overlap(toy9, capsys):
    _all_steps(capsys)
    (bv2.WORK / "overlap_verdicts.json").unlink()
    assert bv2.merge("ident") == 1
    assert not bv2.HOLDOUT_V8_IDENT.exists()


def test_gen9_change_after_plan_is_refused(toy9, capsys, monkeypatch):
    (bv2.WORK / "gen9.py").write_text("PLAN = []  # changed\n", "utf-8")
    with pytest.raises(SystemExit, match="GEN9_SHA256"):
        bv2.check("hi9-I01")
    monkeypatch.setattr(gen1_sets, "GEN9_SHA256", hashlib.sha256((bv2.WORK / "gen9.py").read_bytes()).hexdigest())
    with pytest.raises(SystemExit, match="changed after plan.json"):
        bv2.check("hi9-I01")
    with pytest.raises(SystemExit, match="changed after plan.json"):
        bv2.merge("ident")


def test_v9_expect_check_stops_a_scorer():
    rows = [_q("hi9-001", "x", "lang:zh class:i-cond cond:family"), _q("hi9-002", "y", f"lang:en {AB}", gate="ABSTAIN")]
    with pytest.raises(SystemExit, match="V9_EXPECT is not set"):
        gen1_sets.v9_expect_check(rows)  # V9_EXPECT is None until the merge
    want = gen1_sets.v9_cells(rows)
    assert gen1_sets.v9_expect_check(rows, want) == want
    with pytest.raises(SystemExit, match="do not match"):
        gen1_sets.v9_expect_check(rows[:1], want)


def test_lang_problems_for_hi9_ids():
    ok = _q("hi9-001", "參數 09-22 的範圍？", "lang:zh")
    bad = _q("hi9-002", "What range?", "lang:zh")
    other = _q("hf8-001", "What range?", "lang:zh")  # not hi9-: benchmark.bv2_problems owns it
    assert gen1_sets.lang_problems([ok, bad, other]) == ["hi9-002: lang note does not match the question"]


# ------------------------------------------------------------------ earlier sets and earlier tests unchanged
def test_earlier_sets_and_tests_unchanged():
    """git compares the committed sets and test_bv5-8 with the working tree; nothing of their content is read or printed."""
    paths = ["eval/benchmark_v1_dev.jsonl", "eval/benchmark_v2_dev.jsonl", "eval/benchmark_v2_dev_en.jsonl", "eval/holdout_v2.jsonl",
             "eval/holdout_v3.jsonl", "eval/holdout_v4.jsonl", "eval/holdout_v5.jsonl", "eval/holdout_v6.jsonl", "eval/dev_v5.jsonl",
             "eval/benchmark.py", "test_bv5.py", "test_bv6.py", "test_bv7.py", "test_bv8.py"]
    tracked = [p for p in paths if subprocess.run(["git", "ls-files", "--error-unmatch", p], cwd=HERE, capture_output=True).returncode == 0]
    assert tracked
    assert subprocess.run(["git", "diff", "--quiet", "HEAD", "--", *tracked], cwd=HERE).returncode == 0
