"""Benchmark-8 tooling (MILESTONES Benchmark-8 items 1-2, 6, 10, 12-15, 21): `--stage bv8` with two sets / targets (gate: hg8-,
fact: hf8-), the plan from the hashed gen8.py checked against items 3 / 9 / 14, check rules, family and section caps, provenance,
the 3-gram Jaccard flagger, spare rules and hard floors, merge (seed-0 shuffle, nothing written on failure, EXPECT tables),
sealed validate output and `pipeline.py update` coverage. Temporary work directories and toy sets only: no holdout file, no dev
file and no sealed draft is read (gen8.py is only imported and hashed).
Run: pytest test_bv8.py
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
import benchmark  # noqa: E402
import bv2  # noqa: E402

GEN8 = Path("/home/ben/dexmart-rag-sealed/bv8/gen8.py")
PJI3 = ("pji57", "pji78", "pji106")


def _gen8_module():
    spec = importlib.util.spec_from_file_location("gen8_test", GEN8)
    mod = importlib.util.module_from_spec(spec)
    keep, sys.dont_write_bytecode = sys.dont_write_bytecode, True  # no __pycache__ in the sealed work dir
    try:
        spec.loader.exec_module(mod)
    finally:
        sys.dont_write_bytecode = keep
    return mod


@pytest.fixture
def gen8():
    if not GEN8.exists():
        pytest.skip("gen8.py not present")
    return _gen8_module()


def _use_bv8(monkeypatch, tmp_path):
    monkeypatch.setattr(bv2, "STAGE", "bv2")
    monkeypatch.setattr(bv2, "WORK", tmp_path / "bv2")
    for k, v in (("dev", "bv2"), ("holdout", "ho3")):
        monkeypatch.setitem(bv2.PREFIX, k, v)
    monkeypatch.setattr(bv2, "PREFIX", dict(bv2.PREFIX))
    bv2.configure("bv8")
    for name in ("HOLDOUT_V7_GATE", "HOLDOUT_V7_FACT", "HOLDOUT_V6", "DEV_V5"):
        monkeypatch.setattr(bv2, name, tmp_path / f"{name.lower()}.jsonl")
    for name in ("HOLDOUT_V2", "HOLDOUT_V3", "HOLDOUT_V4", "BENCH_V2", "BENCH_EN"):
        monkeypatch.setattr(benchmark, name, tmp_path / f"{name.lower()}.jsonl")
    for p in (bv2.HOLDOUT_V6, bv2.DEV_V5, benchmark.HOLDOUT_V2, benchmark.HOLDOUT_V3, benchmark.HOLDOUT_V4,
              benchmark.BENCH_V2, benchmark.BENCH_EN):
        p.write_text("", "utf-8")
    monkeypatch.setattr(bv2, "_head_blob", lambda rel: bv2._blob(bv2.DEV_V5))  # dev_v5 stands for the committed holdout_v5


# ------------------------------------------------------------------ item 1: stage, prefixes, two targets
def test_bv8_stage_prefixes_and_targets(tmp_path, monkeypatch):
    _use_bv8(monkeypatch, tmp_path)
    assert bv2.STAGE == "bv8" and bv2.WORK == tmp_path / "bv8"
    assert bv2.PREFIX["gate"] == "hg8" and bv2.PREFIX["fact"] == "hf8"
    assert {"hg8-", "hf8-"} <= set(benchmark.NEW_V5)
    assert benchmark.HOLDOUT_V7_GATE.name == "holdout_v7_gate.jsonl" and benchmark.HOLDOUT_V7_FACT.name == "holdout_v7_fact.jsonl"
    assert benchmark.sealed(benchmark.HOLDOUT_V7_GATE) and benchmark.sealed(benchmark.HOLDOUT_V7_FACT)
    with pytest.raises(SystemExit, match="needs the set"):
        bv2.merge("holdout")


def test_pipeline_update_covers_the_v7_files():
    import pipeline
    sets = pipeline.update_sets()
    assert benchmark.HOLDOUT_V7_GATE in sets and benchmark.HOLDOUT_V7_FACT in sets
    assert benchmark.HOLDOUT_V4 in sets and benchmark.BENCH_V2 in sets  # the earlier list is kept


# ------------------------------------------------------------------ items 3 / 8 / 14: the plan in gen8.py
def test_gen8_plan_matches_items_3_9_14(gen8):
    plan = gen8.PLAN
    assert bv2.bv8_plan_problems(plan) == []
    a = [b for b in plan if b["set"] == "gate" and not b.get("spare")]
    assert {c: sum(b["n"] for b in a if b["class"] == c) for c in bv2.BV8_CLASSES} == {c: 40 for c in bv2.BV8_CLASSES}
    for c in bv2.BV8_CLASSES:  # zh : en 1 : 1 per class
        assert sum(b["lang"]["zh"] for b in a if b["class"] == c) == sum(b["lang"]["en"] for b in a if b["class"] == c)
    assert sum(b["n"] for b in a if b.get("partial") == "all") == 20 >= bv2.BV8_FLOOR_PARTIAL
    gen = [b for b in a if b.get("generic") == "all"]
    assert sum(b["lang"]["zh"] for b in gen) == 10 and sum(b["lang"]["en"] for b in gen) == 10
    split = {b["batch"]: b["split"] for b in a if b["class"] == "trap"}
    assert split == {"hg8-G09": {"PASS": 8, "ABSTAIN": 2}, "hg8-G10": {"PASS": 8, "ABSTAIN": 2},
                     "hg8-G11": {"PASS": 7, "ABSTAIN": 3}, "hg8-G12": {"PASS": 7, "ABSTAIN": 3}}
    g12 = next(b for b in plan if b["batch"] == "hg8-G12")
    assert [s["product"] for s in g12["slots"]][:4] == ["pji57", "pji78", "pji106", "pji57"]
    spares = {b["batch"] for b in plan if b.get("spare")}
    assert spares == {"hg8-G17", "hg8-G18", "hf8-F17"} == set(bv2.BV8_SPARES)
    f = [b for b in plan if b["set"] == "fact" and not b.get("spare")]
    assert sum(b["n"] for b in f) == 150 and sum(b["n"] for b in f if b["kind"] == "mit") == 25
    assert sum(b["n"] for b in f if b["kind"] == "lookup") == 20 and sum(b.get("doc_form", 0) for b in f) >= 10
    assert sum(b["lang"]["zh"] for b in f) == sum(b["lang"]["en"] for b in f) == 75


@pytest.mark.parametrize("change, msg", [
    (lambda p: p[0]["lang"].update(zh=6, en=4), "lang"),
    (lambda p: p[2].update(partial="none"), "partial"),
    (lambda p: p[4].update(generic="allowed"), "generic"),
    (lambda p: p[6].pop("angle"), "angle"),
    (lambda p: p[8]["slots"][3].update(gold="PASS"), "split"),
    (lambda p: p[11]["slots"][1].update(product="pji57"), "plan says pji78"),
    (lambda p: p[16].update(spare=False), "spare"),
    (lambda p: p[18].update(n=12), "part B plan totals"),
    (lambda p: p.append({"batch": "hg8-G19", "set": "gate"}), "outside item 14"),
])
def test_gen8_plan_changes_are_refused(gen8, change, msg):
    plan = json.loads(json.dumps(gen8.PLAN))
    change(plan)
    assert any(msg in e for e in bv2.bv8_plan_problems(plan))


def test_bv8_plan_on_the_real_corpus_records_gen8_hash_and_refuses_with_drafts(gen8, tmp_path, monkeypatch, capsys):
    _use_bv8(monkeypatch, tmp_path)
    bv2.WORK.mkdir(parents=True)
    shutil.copy(GEN8, bv2.WORK / "gen8.py")
    sha = hashlib.sha256(GEN8.read_bytes()).hexdigest()
    monkeypatch.setattr(bv2, "GEN8_SHA256", "0" * 64)
    with pytest.raises(SystemExit, match="differs from GEN8_SHA256"):
        bv2.plan()
    monkeypatch.setattr(bv2, "GEN8_SHA256", sha)
    bv2.plan()
    out = capsys.readouterr().out
    assert "gate: 16 batches + 1 spare, 160 questions planned (zh 80 / en 80)" in out
    assert "fact: 16 batches + 1 spare, 150 questions planned (zh 75 / en 75)" in out
    plan = json.loads((bv2.WORK / "plan.json").read_text("utf-8"))
    assert {b["gen8_sha256"] for b in plan} == {sha}
    assert all(b["batch"].startswith("hg8-G" if b["set"] == "gate" else "hf8-F") for b in plan)
    assert all((bv2.WORK / "batch" / f"{b['batch']}.json").exists() and (bv2.WORK / "src" / f"{b['batch']}.txt").exists() for b in plan)
    secs = lambda f: [tuple(k) for b in plan if f(b) for k in b["sections"]]  # noqa: E731
    can = secs(lambda b: b.get("kind") == "canopen" and not b.get("spare"))
    assert len(can) == len(set(can)) and {d for d, _ in can} == {"canopen"}  # dealt: no section in two CANopen batches
    assert {d for d, _ in secs(lambda b: b.get("class") in ("clarify", "trap"))} == set(PJI3)
    assert {d for d, _ in secs(lambda b: b.get("class") == "abstain")} == {"canopen", "mit", *PJI3}
    assert all(b["active"] is False for b in plan if b.get("spare"))
    (bv2.WORK / "draft" / "hg8-G01.jsonl").write_text("{}\n", "utf-8")
    with pytest.raises(SystemExit, match="drafts exist"):
        bv2.plan()


def test_gen8_briefs_pass_the_selfcheck_and_hold_no_leak(gen8):
    briefs = gen8.every_brief()
    writers = {k[1]: v for k, v in briefs.items() if k[0] == "writer"}
    assert set(writers) == {b["batch"] for b in gen8.PLAN}
    assert gen8.DEF["clarify"] in writers["hg8-G01"] and gen8.DEF["partial"] in writers["hg8-G01"]
    assert gen8.DEF["generic"] in writers["hg8-G05"] and gen8.DEF["generic"] not in writers["hg8-G07"]
    assert gen8.DEF["trap"] in writers["hg8-G09"] and gen8.DEF["pass"] in writers["hg8-G13"]
    for v in writers.values():
        assert "e.g." not in v and "Gate-2" not in v and "family" not in v and "holdout" not in v
    with pytest.raises(ValueError, match="refused"):
        gen8.selfcheck("writer", "a brief that mentions Gate-2")
    with pytest.raises(ValueError, match="refused"):
        gen8.selfcheck("verifier", "label CLARIFY")
    assert gen8.FAMILY_RULES.splitlines()[1] in briefs[("family", "clarify")]
    with pytest.raises(ValueError, match="group refused"):
        gen8.build("family", ["hg8-G13"])


def test_gen8_sha256_recorded_in_bv2(gen8):
    assert bv2.GEN8_SHA256 == hashlib.sha256(GEN8.read_bytes()).hexdigest()


# ------------------------------------------------------------------ toy work directory
CHUNK_TEXT = {
    ("pji57", 1): "額定轉速 3000 rpm，最大轉速 4000 rpm，PJI57 使用物件 3047h。",
    ("pji57", 2): "工作溫度 0 到 40 度，保護等級 IP54。",
    ("pji78", 1): "額定轉速 2500 rpm，最大轉速 3500 rpm，PJI78 使用物件 3047h。",
    ("pji106", 1): "額定轉速 2000 rpm，最大轉速 3000 rpm，PJI106 使用物件 3047h。",
    ("canopen", 1): "控制字物件 6040h 子索引 00h，參數 09-22 設定節點，速率 1,000 kbps。",
    ("canopen", 2): "狀態字物件 6041h 讀取驅動器狀態，心跳時間物件 1017h。",
    ("mit", 1): "MIT 模式命令長度 8 bytes，位置範圍 -12.5 到 12.5 rad。",
}


def _chunks():
    return [{"chunk_id": f"{d}:v:s{s:03d}:c001", "doc_id": d, "section_index": s, "section_title": f"T{s}", "text": t}
            for (d, s), t in CHUNK_TEXT.items()]


def _rel(doc, sec, ev):
    return {"doc_id": doc, "section_index": sec, "section_title": f"T{sec}", "evidence": ev}


def _q(i, question, notes, cat="exact_spec", ans="answerable", gate="PASS", rel=(), products=(), forb=(), key="x", ids=()):
    return {"id": i, "question": question, "category": cat, "answerability": ans, "entities": {"identifiers": list(ids),
            "products": list(products)}, "relevant": list(rel), "relevant_chunk_ids": [], "forbidden_products": list(forb),
            "forbidden_doc_ids": [], "expected_gate": gate, "answer_key": key, "notes": notes}


def _b(name, st, n, zh, en, **k):
    return {"batch": name, "set": st, "n": n, "lang": None if zh is None else {"zh": zh, "en": en},
            "quotas": {"zh": zh or 0, "en": en or 0}, "sections": [], "roles": ["customer new to the product"], "doc_form": 0, **k}


def _toy_plan():
    slots = [{"slot": 1, "lang": "zh", "gold": "PASS", "product": "pji57"},
             {"slot": 2, "lang": "en", "gold": "ABSTAIN", "product": "pji57"}]
    return [
        _b("hg8-G01", "gate", 4, 2, 2, **{"class": "clarify", "partial": "all"}),
        _b("hg8-G05", "gate", 4, 2, 2, **{"class": "abstain", "generic": "all"}),
        _b("hg8-G09", "gate", 2, 1, 1, **{"class": "trap", "named": "pji57", "split": {"PASS": 1, "ABSTAIN": 1}, "slots": slots}),
        _b("hg8-G13", "gate", 2, 1, 1, **{"class": "pass", "docs": ["canopen", "mit"]}),
        _b("hg8-G17", "gate", 10, None, None, **{"class": "clarify", "partial": "all", "spare": True, "active": False}),
        _b("hg8-G18", "gate", 10, None, None, **{"class": "abstain", "generic": "all", "spare": True, "active": False}),
        _b("hf8-F01", "fact", 2, 1, 1, kind="canopen"),
        _b("hf8-F17", "fact", 10, None, None, kind="canopen", spare=True, active=False),
    ]


CL = "class:clarify partial:yes"
TOY_DRAFTS = {
    "hg8-G01": [
        _q("hg8-G01-01", "請問那款驅動器的工作溫度範圍是多少？", f"lang:zh role:customer {CL}", "ambiguous", "ambiguous", "CLARIFY",
           [_rel("pji57", 2, "工作溫度 0 到 40 度")]),
        _q("hg8-G01-02", "保護等級是 IP 多少？", f"lang:zh role:sales {CL}", "ambiguous", "ambiguous", "CLARIFY",
           [_rel("pji57", 2, "保護等級 IP54")]),
        _q("hg8-G01-03", "What operating temperature does it allow?", f"lang:en role:customer {CL}", "ambiguous", "ambiguous",
           "CLARIFY", [_rel("pji57", 2, "工作溫度 0 到 40 度")]),
        _q("hg8-G01-04", "Which IP rating applies?", f"lang:en role:technician {CL}", "ambiguous", "ambiguous", "CLARIFY",
           [_rel("pji57", 2, "保護等級 IP54")]),
    ],
    "hg8-G05": [
        _q(f"hg8-G05-0{n}", t, f"lang:{lg} role:customer class:abstain generic:yes", "unsupported", "unanswerable", "ABSTAIN")
        for n, (t, lg) in enumerate((("驅動器有沒有 EtherCAT 版本？", "zh"), ("驅動器保固幾年？", "zh"),
                                      ("Does the drive ship with a CE certificate?", "en"),
                                      ("How much does the drive cost?", "en")), 1)],
    "hg8-G09": [
        _q("hg8-G09-01", "PJI57 的額定轉速是多少？", "lang:zh role:customer class:trap", "cross_product_disambiguation",
           rel=[_rel("pji57", 1, "額定轉速 3000 rpm")], products=["pji57"], forb=["pji78", "pji106"], ids=["PJI57"]),
        _q("hg8-G09-02", "What is the IP rating of the 57 joint?", "lang:en role:sales class:trap", "unsupported",
           "unanswerable", "ABSTAIN", products=["pji57"], forb=["pji78"]),
    ],
    "hg8-G13": [
        _q("hg8-G13-01", "控制字是哪個物件？", "lang:zh role:integrator class:pass", "technical_identifier",
           rel=[_rel("canopen", 1, "控制字物件 6040h")]),
        _q("hg8-G13-02", "How long is an MIT command frame?", "lang:en role:integrator class:pass", "protocol_howto",
           rel=[_rel("mit", 1, "MIT 模式命令長度 8 bytes")]),
    ],
    "hf8-F01": [
        _q("hf8-F01-01", "狀態字要讀哪個物件？", "lang:zh role:integrator", "technical_identifier",
           rel=[_rel("canopen", 2, "狀態字物件 6041h")], key="0x6041"),
        _q("hf8-F01-02", "Which object holds the heartbeat time?", "lang:en role:integrator", "technical_identifier",
           rel=[_rel("canopen", 2, "心跳時間物件 1017h")], key="1017h"),
    ],
}


@pytest.fixture
def toy8(tmp_path, monkeypatch):
    (tmp_path / "chunks.jsonl").write_text("".join(json.dumps(c, ensure_ascii=False) + "\n" for c in _chunks()), "utf-8")
    monkeypatch.setattr(benchmark, "CHUNKS", tmp_path / "chunks.jsonl")
    _use_bv8(monkeypatch, tmp_path)
    for d in ("draft", "batch", "check", "family", "verify", "dispute") + bv2.BV8_KINDS:
        (bv2.WORK / d).mkdir(parents=True, exist_ok=True)
    (bv2.WORK / "gen8.py").write_text("PLAN = []  # toy\n", "utf-8")
    sha = hashlib.sha256((bv2.WORK / "gen8.py").read_bytes()).hexdigest()
    monkeypatch.setattr(bv2, "GEN8_SHA256", sha)
    plan = [{**b, "gen8_sha256": sha} for b in _toy_plan()]
    (bv2.WORK / "plan.json").write_text(json.dumps(plan, ensure_ascii=False), "utf-8")
    for name, rows in TOY_DRAFTS.items():
        bv2._save(bv2.WORK / "draft" / f"{name}.jsonl", rows)
    for k, v in (("BV8_FLOOR_PARTIAL", 4), ("BV8_FLOOR_GENERIC", 4), ("BV8_FLOOR_GENERIC_LANG", 2)):
        monkeypatch.setattr(bv2, k, v)
    return tmp_path


def _all_steps(capsys=None):
    """Every row agreed, then every step the merge needs: family keys, samefact / topic / neardup / audit markers."""
    ids = [q["id"] for rows in TOY_DRAFTS.values() for q in rows]
    bv2._set_status({i: "agreed" for i in ids})
    keys = {"hg8-G01": {"hg8-G01-01": "operating-temperature", "hg8-G01-02": "ip-rating", "hg8-G01-03": "operating-temperature",
                        "hg8-G01-04": "ip-rating"},
            "hg8-G05": {"hg8-G05-01": "ethercat-variant", "hg8-G05-02": "warranty", "hg8-G05-03": "ce-certificate",
                        "hg8-G05-04": "price"}}
    for b, k in keys.items():
        (bv2.WORK / "family" / f"{b}.json").write_text(json.dumps(k), "utf-8")
        bv2.family(b)
    flagged = bv2._partners(bv2._overlap_pairs())  # toy CLARIFY rows share evidence inside the set: judged different
    assert set(flagged) == {"hg8-G01-01", "hg8-G01-02", "hg8-G01-03", "hg8-G01-04"}
    for b in TOY_DRAFTS:
        for kind in ("samefact", "topic", "neardup", "audit"):
            dec = {i: {"action": "different", "compared": sorted(o)} for i, o in flagged.items() if i.startswith(b) and kind == "topic"}
            (bv2.WORK / kind / f"{b}.json").write_text(json.dumps(dec), "utf-8")
            bv2.apply(b, kind)
    if capsys:
        capsys.readouterr()


def test_bv8_check_passes_the_toy_batches(toy8, capsys):
    for b in TOY_DRAFTS:
        assert bv2.check(b) == 0, (bv2.WORK / "check" / f"{b}.txt").read_text("utf-8")


@pytest.mark.parametrize("batch, n, change, reason", [
    ("hg8-G01", 0, lambda q: q.update(notes=q["notes"].replace(" partial:yes", "")), "every row of this batch is partial:yes"),
    ("hg8-G01", 0, lambda q: q.update(question="PJI57 的工作溫度範圍是多少？"), "CLARIFY questions name no product"),
    ("hg8-G01", 0, lambda q: q.update(question="57 那顆的工作溫度範圍是多少？"), "CLARIFY questions name no product"),
    ("hg8-G05", 0, lambda q: q.update(question="OMS2 有沒有 EtherCAT 版本？"), "generic:yes questions name no product"),
    ("hg8-G05", 0, lambda q: q.update(notes=q["notes"] + " family:price"), "family note not written by the family step"),
    ("hg8-G09", 0, lambda q: q.update(forbidden_products=[]), "forbidden_products is non-empty"),
    ("hg8-G09", 0, lambda q: q.update(question="PJI57 和 PJI78 的額定轉速？"), "name the slot's PJI product and no other"),
    ("hg8-G09", 1, lambda q: q.update(id="hg8-G09-03"), "not a slot of the batch"),
    ("hg8-G09", 1, lambda q: q.update(notes="lang:en role:sales class:pass"), "class note is not the batch's class"),
    ("hg8-G13", 0, lambda q: q.update(notes="lang:en role:integrator class:pass"), "lang note"),
    ("hg8-G13", 0, lambda q: q.update(notes="lang:zh role:boss class:pass"), "role note"),
    ("hf8-F01", 0, lambda q: q.update(notes="lang:zh role:integrator lookup:param"), "lookup notes belong to the lookup batches"),
    ("hf8-F01", 0, lambda q: q.update(relevant=[_rel("pji57", 1, "額定轉速 3000 rpm")]), "canopen / mit only"),
])
def test_bv8_check_rules(toy8, capsys, batch, n, change, reason):
    rows = json.loads(json.dumps(TOY_DRAFTS[batch]))
    change(rows[n])
    bv2._save(bv2.WORK / "draft" / f"{batch}.jsonl", rows)
    assert bv2.check(batch) == 1
    assert reason in (bv2.WORK / "check" / f"{batch}.txt").read_text("utf-8")
    assert "那顆" not in capsys.readouterr().out  # stdout: ids and counts only


def test_bv8_per_batch_language_quota(toy8, capsys):
    rows = json.loads(json.dumps(TOY_DRAFTS["hg8-G13"]))
    rows.append(_q("hg8-G13-03", "心跳時間是哪個物件？", "lang:zh role:integrator class:pass", "technical_identifier",
                   rel=[_rel("canopen", 2, "心跳時間物件 1017h")]))
    bv2._save(bv2.WORK / "draft" / "hg8-G13.jsonl", rows)
    assert bv2.check("hg8-G13") == 1
    assert "hg8-G13-03: more lang:zh rows than the batch plans" in (bv2.WORK / "check" / "hg8-G13.txt").read_text("utf-8")


# ------------------------------------------------------------------ item 6: caps
def test_bv8_caps_family_keys_and_sections_on_toy_data():
    clar = {"set": "gate", "class": "clarify"}
    pas = {"set": "gate", "class": "pass"}
    fam = lambda i, k: _q(i, "q", f"lang:zh role:customer class:clarify family:{k}")  # noqa: E731
    sec = lambda i, extra="": _q(i, "q", f"lang:zh role:customer class:pass{extra}",  # noqa: E731
                                 rel=[_rel("canopen", 1, "控制字物件 6040h")] + ([_rel("canopen", 2, "狀態字物件 6041h")] if extra else []))
    pairs = [(fam("a", "rated-speed"), clar), (fam("b", "rated-speed"), clar), (fam("c", "rated-speed"), clar),
             (fam("d", "ip-rating"), clar), (sec("p1"), pas), (sec("p2"), pas), (sec("p3"), pas)]
    errs, counts = bv2.bv8_caps(pairs)
    assert [e.split(":")[0] for e in errs] == ["c", "p3"]
    assert counts["clarify"] == {"questions": 4, "families": 2} and counts["pass"] == {"questions": 3, "families": 1}
    # an alt: section does not count toward the section cap
    alt = _q("p4", "q", "lang:zh role:customer class:pass alt:canopen:1", rel=[_rel("canopen", 1, "控制字物件 6040h"),
                                                                              _rel("canopen", 2, "狀態字物件 6041h")])
    assert [e.split(":")[0] for e in bv2.bv8_caps(pairs[4:6] + [(alt, pas)])[0]] == []
    # the same attribute counts once across products: the family key, not the section, is what the CLARIFY cap counts
    assert not bv2.bv8_caps([(fam("x", "k"), clar), (fam("y", "k"), clar)])[0]
    nokey = _q("z", "q", "lang:zh role:customer class:clarify")
    assert bv2.bv8_caps([(nokey, clar)], need_family=True)[0] == ["z: no family note (item 6)"]


def test_bv8_family_command_and_check_cap(toy8, capsys):
    (bv2.WORK / "family" / "hg8-G01.json").write_text(json.dumps({f"hg8-G01-0{n}": "same-key" for n in range(1, 5)}), "utf-8")
    bv2.family("hg8-G01")
    out = capsys.readouterr().out
    assert "over a cap anywhere: 2: hg8-G01-03 hg8-G01-04" in out
    rows = bv2._load(bv2.WORK / "draft" / "hg8-G01.jsonl")
    assert all("family:same-key" in q["notes"] for q in rows)
    assert bv2.check("hg8-G01") == 0  # notes written by the family step are accepted
    bv2.drop_cap()
    assert {i for i, v in bv2._status().items() if v == "dropped"} == {"hg8-G01-03", "hg8-G01-04"}
    (bv2.WORK / "family" / "hg8-G01.json").write_text(json.dumps({"hg8-G01-01": "Bad Key"}), "utf-8")
    with pytest.raises(SystemExit, match="lowercase"):
        bv2.family("hg8-G01")
    with pytest.raises(SystemExit, match="CLARIFY and ABSTAIN batches only"):
        bv2.family("hg8-G13")


def test_bv8_check_section_cap_across_batches(toy8, capsys):
    rows = [_q(f"hg8-G13-0{n}", t, f"lang:{lg} role:integrator class:pass", "technical_identifier",
               rel=[_rel("canopen", 1, "控制字物件 6040h")]) for n, (t, lg) in enumerate(
        (("控制字是哪個物件？", "zh"), ("Which object is the control word?", "en"), ("控制字的子索引？", "zh")), 1)]
    bv2._save(bv2.WORK / "draft" / "hg8-G13.jsonl", rows)
    monkeypatch_b = json.loads((bv2.WORK / "plan.json").read_text("utf-8"))
    for b in monkeypatch_b:
        if b["batch"] == "hg8-G13":
            b["quotas"] = {"zh": 2, "en": 1}
    (bv2.WORK / "plan.json").write_text(json.dumps(monkeypatch_b, ensure_ascii=False), "utf-8")
    assert bv2.check("hg8-G13") == 1
    assert "hg8-G13-03: over the pass cap" in (bv2.WORK / "check" / "hg8-G13.txt").read_text("utf-8")


# ------------------------------------------------------------------ item 10: provenance
@pytest.mark.parametrize("key, text, ok", [
    ("0x6040", "控制字物件 6040h 子索引", True),
    ("6040h", "控制字物件 0x6040", True),
    ("0x80", "COB-ID 0080h", True),
    ("0x00", "子索引 00h", True),
    ("01h", "子索引 0x01", True),
    ("02h", "子索引 00h", False),
    ("0x6041", "控制字物件 6040h", False),
    ("09-22", "參數 0922 設定", True),
    ("P09.22", "參數 09-22", True),
    ("09-23", "參數 09-22", False),
    ("3000 rpm", "額定轉速 3000 rpm", True),
    ("3500 rpm", "額定轉速 3000 rpm", False),
    ("3000 rpm", "額定轉速 3000 Hz", False),
    ("1000 kbps", "速率 1,000 kbps", True),
    ("OMS2", "PJI106 使用物件", False),
    ("PJI-57", "PJI57 使用", True),
])
def test_provenance_values_and_notation(key, text, ok):
    q = _q("hf8-F01-01", "q", "lang:zh role:integrator", key=key)
    assert (bv2.provenance_problems(q, text) == []) is ok


def test_provenance_back_once_then_dropped(toy8, capsys):
    rows = json.loads(json.dumps(TOY_DRAFTS["hf8-F01"]))
    rows[0]["answer_key"] = "0x6042"
    bv2._save(bv2.WORK / "draft" / "hf8-F01.jsonl", rows)
    assert bv2.provenance("hf8-F01") == 1
    assert "back to writer 1: hf8-F01-01 | dropped (second miss) 0" in capsys.readouterr().out
    assert bv2.provenance("hf8-F01") == 1  # the same version again is not a second miss
    assert "dropped (second miss) 0" in capsys.readouterr().out
    rows[0]["answer_key"] = "0x6043"  # the writer's revision misses again
    bv2._save(bv2.WORK / "draft" / "hf8-F01.jsonl", rows)
    bv2.provenance("hf8-F01")
    assert "dropped (second miss) 1: hf8-F01-01" in capsys.readouterr().out
    assert bv2._status()["hf8-F01-01"] == "dropped"
    assert "0x6043" not in (bv2.WORK / "check" / "hf8-F01.provenance.txt").read_text("utf-8")  # reasons name kinds, not values
    with pytest.raises(SystemExit, match="part B"):
        bv2.provenance("hg8-G13")


# ------------------------------------------------------------------ item 13b: Jaccard
def test_jaccard_threshold_flags_at_and_above_half():
    assert bv2.jaccard3("abcde", "abcdx") == 0.5 and bv2.jaccard3("abcd", "abce") == pytest.approx(1 / 3)
    assert bv2.jaccard3("PJI57 額定轉速", "pji57  額定轉速") == 1.0  # case and spacing do not matter
    rows = [{"id": "n1", "question": "abcde"}, {"id": "n2", "question": "abcdx"}, {"id": "n3", "question": "zzzzz"}]
    refs = [{"id": "r1", "question": "abcd"}, {"id": "r2", "question": "abcde"}]
    pairs = bv2.jaccard_pairs(rows, refs)
    assert [p[:2] for p in pairs] == [["n1", "r1"], ["n1", "r2"], ["n1", "n2"], ["n2", "r1"], ["n2", "r2"]]
    assert [p[2] for p in pairs] == pytest.approx([2 / 3, 1.0, 0.5, 2 / 3, 0.5], abs=1e-4)
    assert all(p[2] >= 0.5 for p in pairs)


def test_jaccard_command_prints_counts_only(toy8, capsys):
    dev = _q("bv2-001", "請問那款驅動器的工作溫度範圍是多少呢？", "", "ambiguous", "ambiguous", "CLARIFY")
    benchmark.BENCH_V2.write_text(json.dumps(dev, ensure_ascii=False) + "\n", "utf-8")
    bv2.jaccard()
    out = capsys.readouterr().out
    assert "pairs" in out and "工作溫度" not in out
    pairs = json.loads((bv2.WORK / "jaccard.json").read_text("utf-8"))
    assert ["hg8-G01-01", "bv2-001"] in [p[:2] for p in pairs]


# ------------------------------------------------------------------ item 14: spares and floors
def test_spare_rules_and_mix():
    plan = _toy_plan()
    plan[0]["n"] = 40  # CLARIFY plan 40 (toy G01)
    assert bv2.spare_needed("hg8-G17", {"clarify": 37, "partial": 15}, plan) is False
    assert bv2.spare_needed("hg8-G17", {"clarify": 35, "partial": 15}, plan) is True  # more than 10 % below plan
    assert bv2.spare_needed("hg8-G17", {"clarify": 40, "partial": 14}, plan) is True  # floor short
    plan[1]["n"] = 40
    ok = {"abstain": 40, "generic": 12, "generic|zh": 6, "generic|en": 6}
    assert bv2.spare_needed("hg8-G18", ok, plan) is False
    assert bv2.spare_needed("hg8-G18", {**ok, "generic|en": 5, "generic|zh": 7}, plan) is True
    assert bv2.spare_mix("hg8-G18", {"generic|zh": 9, "generic|en": 3}) == {"zh": 2, "en": 8}
    assert bv2.spare_mix("hg8-G18", {"generic|zh": 12, "generic|en": 0}) == {"zh": 0, "en": 10}
    assert bv2.spare_mix("hg8-G18", {"generic|zh": 9, "generic|en": 7}) == {"zh": 4, "en": 6}
    assert bv2.spare_mix("hg8-G17", {"clarify|zh": 5, "clarify|en": 5}) == {"zh": 5, "en": 5}
    assert bv2.floor_problems({"partial": 15, "generic": 12, "generic|zh": 6, "generic|en": 6}) == []
    assert len(bv2.floor_problems({"partial": 14, "generic": 12, "generic|zh": 7, "generic|en": 5})) == 2


def test_spare_command_runs_once_from_counts(toy8, capsys):
    _all_steps(capsys)
    bv2.spare("hg8-G17")  # toy CLARIFY 4 of plan 4, partial 4 >= floor 4: not needed
    assert "not needed" in capsys.readouterr().out
    with pytest.raises(SystemExit, match="runs once"):
        bv2.spare("hg8-G17")
    bv2._set_status({"hg8-G05-03": "dropped", "hg8-G05-04": "dropped"})  # generic en 0 < 2
    bv2.spare("hg8-G18")
    assert "needed, activated with {'zh': 4, 'en': 6}" in capsys.readouterr().out
    rec = json.loads((bv2.WORK / "batch" / "hg8-G18.json").read_text("utf-8"))
    assert rec["active"] and rec["quotas"] == {"zh": 4, "en": 6}
    with pytest.raises(SystemExit, match="not activated"):
        bv2.check("hg8-G17")


# ------------------------------------------------------------------ item 12 / 14 / 15: merge
def test_merge_gate_writes_shuffled_ids_and_expect_table(toy8, capsys):
    _all_steps(capsys)
    assert bv2.merge("gate") == 0
    out = capsys.readouterr().out
    assert "holdout_v7_gate.jsonl: 12 questions written" in out and "未經人工核對" in out and "failure-informed design" in out
    rows = benchmark.load_jsonl(bv2.HOLDOUT_V7_GATE)
    assert [q["id"] for q in rows] == [f"hg8-{n:03d}" for n in range(1, 13)]
    idmap = json.loads((bv2.WORK / "idmap.json").read_text("utf-8"))
    order = [k for k, _ in sorted(idmap.items(), key=lambda kv: kv[1])]
    assert order != sorted(order)  # ids do not follow batch order
    exp = json.loads((bv2.WORK / "v8a_expect.json").read_text("utf-8"))
    assert exp["total"] == 12 and sum(exp["cells"].values()) == 12
    assert exp["cells"]["clarify|zh|CLARIFY|partial"] == 2 and exp["cells"]["trap|en|ABSTAIN|-"] == 1
    first = bv2.HOLDOUT_V7_GATE.read_bytes()
    assert bv2.merge("gate") == 0 and bv2.HOLDOUT_V7_GATE.read_bytes() == first  # deterministic seed-0 shuffle
    for q in rows:
        assert benchmark.validate([q], _chunks(), full_set=False) == []


def test_merge_fact_and_its_expect_table(toy8, capsys):
    _all_steps(capsys)
    assert bv2.merge("fact") == 0
    rows = benchmark.load_jsonl(bv2.HOLDOUT_V7_FACT)
    assert sorted(q["id"] for q in rows) == ["hf8-001", "hf8-002"]
    assert json.loads((bv2.WORK / "v8b_expect.json").read_text("utf-8")) == {"total": 2, "cells": {"canopen|en|-": 1, "canopen|zh|-": 1}}
    assert not bv2.HOLDOUT_V7_GATE.exists()


def test_merge_refuses_and_writes_nothing(toy8, capsys):
    _all_steps(capsys)
    mk = json.loads((bv2.WORK / "markers.json").read_text("utf-8"))
    del mk["audit"]["hg8-G01-01"]
    (bv2.WORK / "markers.json").write_text(json.dumps(mk), "utf-8")
    assert bv2.merge("gate") == 1
    out = capsys.readouterr().out
    assert "refused (nothing written)" in out and "hg8-G01-01" in out and "工作溫度" not in out
    assert not bv2.HOLDOUT_V7_GATE.exists() and not (bv2.WORK / "v8a_expect.json").exists() and not (bv2.WORK / "idmap.json").exists()


def test_merge_stops_on_a_short_hard_floor(toy8, capsys, monkeypatch):
    _all_steps(capsys)
    monkeypatch.setattr(bv2, "BV8_FLOOR_PARTIAL", 15)  # the real floor; toy has 4 partial:yes
    plan = json.loads((bv2.WORK / "plan.json").read_text("utf-8"))
    for b in plan:
        if b["batch"] == "hg8-G17":
            b.update(active=True, decided=True, lang={"zh": 5, "en": 5})  # the spare ran and the floor is still short
    (bv2.WORK / "plan.json").write_text(json.dumps(plan, ensure_ascii=False), "utf-8")
    assert bv2.merge("gate") == 1
    out = capsys.readouterr().out
    assert "STOP hard floor: partial:yes CLARIFY 4 < 15" in out and not bv2.HOLDOUT_V7_GATE.exists()


def test_merge_refuses_when_a_needed_spare_has_not_run(toy8, capsys, monkeypatch):
    _all_steps(capsys)
    bv2._set_status({"hf8-F01-02": "dropped"})  # part B 1 of 2: more than 10 % below plan
    assert bv2.merge("fact") == 1
    assert "STOP spare hf8-F17 is needed and has not run" in capsys.readouterr().out


def test_merge_stops_on_class_language_imbalance(toy8, capsys):
    _all_steps(capsys)
    bv2._set_status({"hg8-G01-03": "dropped", "hg8-G01-04": "dropped"})
    plan = json.loads((bv2.WORK / "plan.json").read_text("utf-8"))
    rows = TOY_DRAFTS["hg8-G01"][:2] + [_q(f"hg8-G01-0{n}", t, f"lang:zh role:customer {CL}", "ambiguous", "ambiguous", "CLARIFY",
                                         [_rel("pji57", 2, "工作溫度 0 到 40 度")]) for n, t in ((5, "工作溫度上限多少？"), (6, "溫度範圍多少？"))]
    for b in plan:
        if b["batch"] == "hg8-G01":
            b["quotas"] = {"zh": 4, "en": 2}
    (bv2.WORK / "plan.json").write_text(json.dumps(plan, ensure_ascii=False), "utf-8")
    bv2._save(bv2.WORK / "draft" / "hg8-G01.jsonl", TOY_DRAFTS["hg8-G01"] + rows[2:])
    bv2._set_status({"hg8-G01-05": "agreed", "hg8-G01-06": "agreed"})
    assert bv2.merge("gate") == 1
    assert "STOP clarify: zh 4 / en 0 differ by more than 2" in capsys.readouterr().out


def test_neardup_marker_goes_stale_when_flags_change(toy8, capsys):
    _all_steps(capsys)
    dev = _q("bv2-009", "控制字是哪個物件呢？", "", "technical_identifier", rel=[_rel("canopen", 2, "狀態字物件 6041h")])
    benchmark.BENCH_V2.write_text(json.dumps(dev, ensure_ascii=False) + "\n", "utf-8")
    assert bv2.merge("gate") == 1
    assert "hg8-G13-01" in capsys.readouterr().out
    (bv2.WORK / "neardup" / "hg8-G13.json").write_text("{}", "utf-8")
    bv2.apply("hg8-G13", "neardup")  # the agent saw the new flag
    assert bv2.merge("gate") == 0


def test_neardup_marker_survives_a_dropped_partner(toy8, capsys):
    """A flag that disappears because its partner was dropped later does not make the marker stale (current flags must be a
    subset of the flags the agent saw)."""
    _all_steps(capsys)
    pf = json.loads(json.dumps(TOY_DRAFTS["hf8-F01"]))
    pf.append(_q("hf8-F01-03", "控制字是哪個物件呀？", "lang:zh role:integrator", "technical_identifier",
                 rel=[_rel("canopen", 2, "心跳時間物件 1017h")], key="1017h"))  # near-duplicate text of hg8-G13-01
    bv2._save(bv2.WORK / "draft" / "hf8-F01.jsonl", pf)
    bv2._set_status({"hf8-F01-03": "agreed"})
    for b in ("hg8-G13", "hf8-F01"):
        (bv2.WORK / "neardup" / f"{b}.json").write_text("{}", "utf-8")
        bv2.apply(b, "neardup")
    mk = json.loads((bv2.WORK / "markers.json").read_text("utf-8"))
    assert "hf8-F01-03" in mk["neardup"]["hg8-G13-01"]["flags"]
    (bv2.WORK / "neardup" / "hf8-F01.json").write_text(json.dumps({"hf8-F01-03": {"action": "drop"}}), "utf-8")
    bv2.apply("hf8-F01", "neardup")
    capsys.readouterr()
    assert bv2.merge("gate") == 0, capsys.readouterr().out


def test_comparison_agents_only_keep_or_drop(toy8, capsys):
    (bv2.WORK / "samefact" / "hg8-G13.json").write_text(json.dumps({"hg8-G13-01": {"action": "rewrite", "row": {}}}), "utf-8")
    with pytest.raises(SystemExit, match="drop / same / different only"):
        bv2.apply("hg8-G13", "samefact")
    (bv2.WORK / "neardup" / "hg8-G13.json").write_text(json.dumps({"hg8-G13-01": {"action": "different"}}), "utf-8")
    with pytest.raises(SystemExit, match="drop only"):
        bv2.apply("hg8-G13", "neardup")
    with pytest.raises(SystemExit, match="kind is one of"):
        bv2.apply("hg8-G13", "other")


def test_gen8_change_after_plan_is_refused(toy8, capsys, monkeypatch):
    (bv2.WORK / "gen8.py").write_text("PLAN = []  # changed\n", "utf-8")
    with pytest.raises(SystemExit, match="GEN8_SHA256"):
        bv2.check("hg8-G13")
    monkeypatch.setattr(bv2, "GEN8_SHA256", None)  # even without the constant, plan.json's recorded hash refuses
    with pytest.raises(SystemExit, match="changed after plan.json"):
        bv2.check("hg8-G13")
    with pytest.raises(SystemExit, match="changed after plan.json"):
        bv2.merge("gate")


# ------------------------------------------------------------------ item 12: validate on toy files prints ids only
def test_validate_on_toy_v7_files_prints_ids_only(tmp_path, monkeypatch, capsys):
    (tmp_path / "chunks.jsonl").write_text("".join(json.dumps(c, ensure_ascii=False) + "\n" for c in _chunks()), "utf-8")
    monkeypatch.setattr(benchmark, "CHUNKS", tmp_path / "chunks.jsonl")
    for name in ("holdout_v7_gate.jsonl", "holdout_v7_fact.jsonl"):
        bad = _q("hg8-001" if "gate" in name else "hf8-001", "SECRETQUESTION 控制字？", "lang:zh role:customer",
                 rel=[_rel("canopen", 1, "SECRETEVIDENCE")])
        f = tmp_path / name
        f.write_text(json.dumps(bad, ensure_ascii=False) + "\n", "utf-8")
        monkeypatch.setattr(sys, "argv", ["benchmark.py", "--validate", "--file", str(f)])
        assert benchmark.main() == 1
        out = capsys.readouterr().out
        assert ("ERROR " + bad["id"]) in out and "SECRET" not in out


# ------------------------------------------------------------------ earlier sets and earlier tests unchanged
def test_earlier_sets_and_tests_unchanged():
    """git compares the committed sets and test_bv5-7 with the working tree; nothing of their content is read or printed."""
    paths = ["eval/benchmark_v1_dev.jsonl", "eval/benchmark_v2_dev.jsonl", "eval/benchmark_v2_dev_en.jsonl", "eval/holdout_v2.jsonl",
             "eval/holdout_v3.jsonl", "eval/holdout_v4.jsonl", "eval/holdout_v5.jsonl", "eval/holdout_v6.jsonl", "eval/dev_v5.jsonl",
             "test_bv5.py", "test_bv6.py", "test_bv7.py"]
    tracked = [p for p in paths if subprocess.run(["git", "ls-files", "--error-unmatch", p], cwd=HERE, capture_output=True).returncode == 0]
    assert tracked
    assert subprocess.run(["git", "diff", "--quiet", "HEAD", "--", *tracked], cwd=HERE).returncode == 0
