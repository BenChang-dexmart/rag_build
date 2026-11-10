"""Benchmark-7 tooling (MILESTONES LLM-1 item 7): `--stage bv7` plan composition, the ho7 prefix, same-fact against v2 dev +
en dev + dev_v5 for every question (PJI not exempt) and its refusal without dev_v5, the bv7 compare rule, merge to holdout_v6
with v6_expect.json, and the gen7 writer brief = the gen6 brief plus one sentence. Temporary work directories only; the sealed
directories, holdout files and eval/dev_v5.jsonl are never read (gen6.py / gen7.py are only imported).
Run: pytest test_bv7.py
"""
import importlib.util
import json
from pathlib import Path

import pytest

import test_bv6 as t6
from test_bv6 import _q, _rel, _row, benchmark, bv2, PJI3

_REAL_HEAD = bv2._head_blob
GEN7 = Path("/home/ben/dexmart-rag-sealed/bv7/gen7.py")


def _use_bv7(monkeypatch, tmp_path, dev_v5=True):
    monkeypatch.setattr(bv2, "STAGE", "bv2")
    monkeypatch.setattr(bv2, "WORK", tmp_path / "bv2")
    for k, v in (("dev", "bv2"), ("holdout", "ho3")):
        monkeypatch.setitem(bv2.PREFIX, k, v)
    monkeypatch.setattr(bv2, "DEV_V5", tmp_path / "dev_v5.jsonl")
    monkeypatch.setattr(bv2, "HOLDOUT_V6", tmp_path / "holdout_v6.jsonl")
    monkeypatch.setattr(bv2, "HOLDOUT_V5", tmp_path / "holdout_v5.jsonl")  # bv7 must never write it
    if dev_v5:
        bv2.DEV_V5.write_text("", "utf-8")
    monkeypatch.setattr(bv2, "_head_blob", lambda rel: bv2._blob(bv2.DEV_V5))  # dev_v5 stands for the committed holdout_v5
    bv2.configure("bv7")


# ------------------------------------------------------------------ plan (real corpus, temporary work directory)
def test_bv7_plan_composition_prefix_and_dev_v5_refusal(tmp_path, monkeypatch, capsys):
    _use_bv7(monkeypatch, tmp_path, dev_v5=False)
    assert bv2.WORK == tmp_path / "bv7" and bv2.PREFIX["holdout"] == "ho7"
    with pytest.raises(SystemExit, match="dev_v5.jsonl does not exist"):
        bv2.plan("holdout")
    bv2.DEV_V5.write_text("", "utf-8")
    bv2.plan("holdout")
    assert "planned by ref x language x expected_gate" in capsys.readouterr().out
    plan = json.loads((bv2.WORK / "plan.json").read_text("utf-8"))
    assert all(b["batch"].startswith("ho7-H") for b in plan) and (bv2.WORK / "src" / "ho7-H01.txt").exists()
    n = lambda f: sum(sum(b["quotas"].values()) for b in plan if f(b))  # noqa: E731
    assert n(lambda b: b["kind"] == "nonanswerable") == 40 and n(lambda b: b["kind"] == "nonanswerable" and b["lang"] == "en") >= 8
    assert n(lambda b: b["ref"] == "probe") == 15 and n(lambda b: b["ref"] == "alias") == 15
    assert n(lambda b: b["ref"] == "" and b["kind"] != "nonanswerable") == 30  # ordinary: CANopen, MIT, cross
    asked = {}
    for b in plan:
        if b["ref"] in ("short", "none", "compare"):
            asked[b["ref"]] = asked.get(b["ref"], 0) + b["spec_n"]
    assert asked == {"short": 60, "none": 20, "compare": 20}
    for ref, floor in (("short", 30), ("compare", 10), ("none", 1)):  # cut by the 4-per-section cap, never above the ask
        assert floor <= n(lambda b: b["ref"] == ref) <= asked[ref]
    per = {}
    for b in plan:
        for k, v in b.get("slots", {}).items():
            per[k] = per.get(k, 0) + v
    assert per and max(per.values()) <= 4
    assert sum(sum(b["quotas"].values()) for b in plan) <= 200


# ------------------------------------------------------------------ same-fact: every question against dev + en dev + dev_v5
@pytest.fixture
def toy7(tmp_path, monkeypatch):
    chunks = [{"chunk_id": f"{d}:v:s{s:03d}:c001", "doc_id": d, "section_index": s, "section_title": f"T{s}", "text": t}
              for (d, s), t in t6.CHUNK_TEXT.items()]
    (tmp_path / "chunks.jsonl").write_text("".join(json.dumps(c) + "\n" for c in chunks), "utf-8")
    for name, fname in (("CHUNKS", "chunks.jsonl"), ("BENCH_V2", "v2.jsonl"), ("BENCH_EN", "en.jsonl")):
        monkeypatch.setattr(benchmark, name, tmp_path / fname)
        if name != "CHUNKS":
            (tmp_path / fname).write_text("", "utf-8")
    _use_bv7(monkeypatch, tmp_path)
    t6._toy_drafts()  # bv6 toy drafts, renamed to ho7 batches
    for p in [bv2.WORK / "plan.json", bv2.WORK / "status.json", *(bv2.WORK / "draft").glob("ho6-*.jsonl")]:
        p.with_name(p.name.replace("ho6-", "ho7-")).write_text(p.read_text("utf-8").replace("ho6-", "ho7-"), "utf-8")
        if "ho6-" in p.name:
            p.unlink()
    _neardup("ho7-H04")  # the toy's unsupported batch
    return tmp_path


def _neardup(b, dec=None):
    (bv2.WORK / "neardup").mkdir(exist_ok=True)
    (bv2.WORK / "neardup" / f"{b}.json").write_text(json.dumps(dec or {}), "utf-8")
    bv2.apply(b, "neardup")


def test_bv7_dev_v5_must_be_the_committed_holdout_v5(toy7, monkeypatch, tmp_path):
    monkeypatch.setattr(bv2, "_head_blob", lambda rel: "0" * 40)  # dev_v5 differs from HEAD:eval/holdout_v5.jsonl
    with pytest.raises(SystemExit, match="not the unchanged copy"):
        bv2.overlap("holdout")
    with pytest.raises(SystemExit, match="not the unchanged copy"):
        bv2.merge("holdout")
    # _blob is git's blob hash (content never printed); _head_blob reads HEAD
    import subprocess
    f = tmp_path / "blob.txt"
    f.write_bytes("x 57 那顆\n".encode())
    assert bv2._blob(f) == subprocess.run(["git", "hash-object", str(f)], capture_output=True, text=True).stdout.strip()
    assert len(_REAL_HEAD("eval/holdout_v5.jsonl")) == 40 and _REAL_HEAD("eval/no_such_file.jsonl") == ""  # object id only


def test_bv7_merge_refuses_unsupported_batch_without_neardup(toy7, capsys):
    with pytest.raises(SystemExit, match="bv7 unsupported"):
        _neardup("ho7-H01")  # not an unsupported batch
    (bv2.WORK / "neardup_done.json").unlink()
    with pytest.raises(SystemExit, match="1 unsupported batches without a current neardup check"):
        bv2.merge("holdout")
    _neardup("ho7-H04")
    assert bv2.merge("holdout") == 0
    rows = bv2._load(bv2.WORK / "draft" / "ho7-H04.jsonl")  # a later rewrite needs neardup again
    rows[0]["question"] = "有沒有 IP67 防水等級"
    bv2._save(bv2.WORK / "draft" / "ho7-H04.jsonl", rows)
    with pytest.raises(SystemExit, match="ho7-H04"):
        bv2.merge("holdout")


def test_bv7_samefact_refuses_without_dev_v5(toy7):
    bv2.DEV_V5.unlink()
    for fn in (lambda: bv2.overlap("holdout"), lambda: bv2._overlap_pairs(st="holdout"), lambda: bv2.merge("holdout")):
        with pytest.raises(SystemExit, match="dev_v5.jsonl does not exist"):
            fn()


def test_bv7_pji_questions_are_not_exempt(toy7):
    ev57 = "rated current is 6 A"
    assert bv2._overlap_pairs(st="holdout") == []
    # bv6 checked ref:short / ref:none only inside v5; bv7 checks them against dev_v5 (and v2 dev, en dev) too
    bv2._save(bv2.DEV_V5, [_row("ho6-001", "x?", "exact_spec", [_rel("pji57", 1, ev57, "T1")], "role:x lang:zh ref:short",
                                products=["pji57"], forb=["pji78", "pji106"]),
                           _row("ho6-002", "y?", "ambiguous", [_rel("pji78", 1, "rated current is 10 A", "T1")], "role:x lang:zh ref:none",
                                gate="CLARIFY", ans="ambiguous")])
    pairs = bv2._overlap_pairs(st="holdout")
    assert "ho7-H01-01: ho6-001" in pairs  # ref:short vs a dev_v5 PJI question
    assert "ho7-H02-01: ho6-002" in pairs  # ref:none vs an ambiguous dev_v5 question
    assert not any(p.startswith("ho7-H01-02") for p in pairs)  # another fact of the same section is allowed
    bv2._save(bv2.DEV_V5, [])
    bv2._save(benchmark.BENCH_V2, [_row("bv2-001", "x?", "exact_spec", [_rel("pji57", 1, ev57, "T1")], "role:x")])
    assert bv2._overlap_pairs(st="holdout") == ["ho7-H01-01: bv2-001"]  # and against v2 dev (bv6 exempted this)
    bv2._save(benchmark.BENCH_V2, [])
    bv2._save(benchmark.BENCH_EN, [_row("en-001", "z?", "technical_identifier", [_rel("canopen", 1, "Heartbeat time is set by", "T1")],
                                        "role:x lang:en")])
    assert bv2._overlap_pairs(st="holdout") == ["ho7-H03-02: en-001"]


def test_bv7_merge_writes_holdout_v6_ho7_ids_and_v6_expect(toy7, capsys):
    for b in ("ho7-H01", "ho7-H02", "ho7-H03"):
        assert bv2.check(b) == 0
    assert bv2.merge("holdout") == 0
    out = capsys.readouterr().out
    assert "holdout_v6.jsonl: 7 questions (planned 7), 0 errors" in out and "額定" not in out and "abort code" not in out
    assert "vs v2 dev + en dev + dev_v5" in out
    ho = benchmark.load_jsonl(bv2.HOLDOUT_V6)
    assert sorted(q["id"] for q in ho) == [f"ho7-{n:03d}" for n in range(1, 8)]
    exp = json.loads((bv2.WORK / "v6_expect.json").read_text("utf-8"))
    assert exp["total"] == 7 and exp["cells"]["short|zh|PASS|pji57"] == 2 and not (bv2.WORK / "v5_expect.json").exists()
    assert not bv2.HOLDOUT_V5.exists()
    # ho7 ids get the Benchmark-5 lang-note check (benchmark.NEW_V5)
    assert benchmark.bv2_problems([{**ho[0], "notes": ho[0]["notes"].replace("lang:zh", "lang:en").replace("lang:en", "lang:xx")}], [])


def test_bv7_compare_needs_one_product_by_number_only(monkeypatch):
    cmp_ = _q(ref="compare", question="78 跟 106 哪個比較大", entities={"identifiers": [], "products": ["pji78", "pji106"]},
              forbidden_products=["pji57"], category="cross_product_disambiguation")
    alias_only = {**cmp_, "question": "OMS1 跟 OMS2 哪個比較大"}
    monkeypatch.setattr(bv2, "STAGE", "bv6")
    assert bv2.bv6_problems([alias_only]) == []  # bv6 unchanged
    monkeypatch.setattr(bv2, "STAGE", "bv7")
    assert bv2.bv6_problems([cmp_]) == [] and bv2.bv6_problems([{**cmp_, "question": "OMS1 跟 106 哪個電流大"}]) == []
    assert bv2.bv6_problems([alias_only]) == ["ho6-H01-01: ref:compare must name at least one of its products by its number only"]
    assert bv2.bv6_problems([{**cmp_, "question": "PJI78 (78) 跟 OMS2 哪個比較大"}]) == [  # a number beside its own alias is not "only"
        "ho6-H01-01: ref:compare must name at least one of its products by its number only"]


# ------------------------------------------------------------------ gen7 briefs
def _load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture
def gens(tmp_path, monkeypatch):
    if not (GEN7.exists() and t6.GEN6.exists()):
        pytest.skip("sealed gen6.py / gen7.py not present")
    g6, g7 = _load(t6.GEN6, "gen6"), _load(GEN7, "gen7")
    repo = tmp_path / "repo"
    (repo / "eval").mkdir(parents=True)
    (repo / "product_registry.json").write_bytes((t6.HERE / "product_registry.json").read_bytes())
    for m in (g6, g7):
        monkeypatch.setattr(m, "W", str(tmp_path))
        monkeypatch.setattr(m, "R", str(repo))
    monkeypatch.setattr(g7, "_head_blob", lambda rel: g7._blob(f"{repo}/eval/dev_v5.jsonl"))
    plan = [{"batch": "ho7-H01", "set": "holdout", "kind": "product", "doc": "pji57", "lang": "zh", "ref": "short",
             "quotas": {"exact_spec": 1}, "slots": {"pji57:1": 1}, "phrasing": bv2.BV6_PHRASING["zh"], "roles": ["a", "b"], "angle": "x"}]
    for ref, kind, doc in (("compare", "product", "pji"), ("none", "product", "pji"), ("alias", "product", "pji78"),
                           ("probe", "canopen", "canopen"), ("", "cross", "cross"), ("", "mit", "mit"), ("", "nonanswerable", "-"),
                           ("", "canopen", "canopen")):
        plan.append({**plan[0], "batch": f"ho7-H{len(plan) + 1:02d}", "kind": kind, "doc": doc, "ref": ref})
    (tmp_path / "plan.json").write_text(json.dumps(plan), "utf-8")
    return g6, g7, plan, repo


def test_gen7_writer_brief_is_gen6_plus_one_compare_sentence(gens):
    g6, g7, plan, _ = gens
    s = "Refer to at least one product by its model number only."  # LLM-1 item 7 wording
    assert g7.COMPARE_SENTENCE == s
    for r in plan:
        old = g6.build("writer", [r["batch"]]).replace("--stage bv6", "--stage bv7")
        new = g7.build("writer", [r["batch"]])
        if r["ref"] == "compare":
            assert new.count(s) == 1 and new.replace(" " + s, "", 1) == old
        else:
            assert s not in new and new == old
    for role, args in (("verifier", ["ho7-H01"]), ("adjud", ["ho7-H01", "1"]), ("audit", ["ho7-H08"])):
        assert "bv6" not in g7.build(role, args)
    assert "--stage bv7" in g7.build("adjud", ["ho7-H01", "1"]) and "--stage bv7" in g7.build("audit", ["ho7-H08"])


def test_gen7_samefact_and_neardup_need_dev_v5_and_cover_pji(gens):
    _, g7, _, repo = gens
    for role, args in (("samefact", ["ho7-H01", "ho7-H02"]), ("neardup", ["ho7-H08"])):
        with pytest.raises(ValueError, match="dev_v5.jsonl does not exist"):
            g7.build(role, args)
    (repo / "eval" / "dev_v5.jsonl").write_text("", "utf-8")
    import pytest as _p
    with _p.MonkeyPatch.context() as mp:  # present but not the committed holdout_v5: refused
        mp.setattr(g7, "_head_blob", lambda rel: "0" * 40)
        with pytest.raises(ValueError, match="not the unchanged copy"):
            g7.build("samefact", ["ho7-H01"])
    ident = g7.build("samefact", ["ho7-H01", "ho7-H02", "ho7-H03"])  # identification batches read every dev file (bv6 read none)
    for f in ("benchmark_v2_dev.jsonl", "benchmark_v2_dev_en.jsonl", "dev_v5.jsonl"):
        assert f"{repo}/eval/{f}" in ident
    assert "another fact from a section" in ident and "bv6" not in ident and "overlap.json is advisory" in ident
    assert g7.build("samefact", ["ho7-H01", "ho7-H08"])  # no identification / general group split any more
    nd = g7.build("neardup", ["ho7-H08"])
    assert "/neardup/<batch>.json" in nd and "apply <batch> neardup" in nd and "samefact/" not in nd
    assert "expected_gate ABSTAIN" in nd and f"{repo}/eval/dev_v5.jsonl" in nd and "benchmark_v2_dev_en" not in nd
    with pytest.raises(ValueError, match="unsupported"):
        g7.build("neardup", ["ho7-H01"])


# ------------------------------------------------------------------ bv7 overlap is advisory (claude_2 2026-10-28): verdicts
def _flag_h01(toy):
    """dev_v5 shares ho7-H01-01's evidence: ho7-H01-01 is flagged against ho6-001."""
    bv2._save(bv2.DEV_V5, [_row("ho6-001", "x?", "exact_spec", [_rel("pji57", 1, "rated current is 6 A", "T1")], "role:x lang:zh ref:short",
                                products=["pji57"], forb=["pji78", "pji106"])])
    (bv2.WORK / "samefact").mkdir(exist_ok=True)
    assert bv2._overlap_pairs(st="holdout") == ["ho7-H01-01: ho6-001"]


def _judge(i, action, compared):
    (bv2.WORK / "samefact" / "ho7-H01.json").write_text(json.dumps({i: {"action": action, "compared": compared}}), "utf-8")
    bv2.apply("ho7-H01", "samefact")


def test_bv7_merge_refuses_an_unjudged_flagged_row(toy7, capsys):
    _flag_h01(toy7)
    bv2.drop_overlap("holdout")
    assert "flagged without a current verdict: 1: ho7-H01-01" in capsys.readouterr().out
    assert bv2._status()["ho7-H01-01"] == "agreed"  # not dropped without a verdict
    with pytest.raises(SystemExit, match="1 overlap-flagged rows without a current 'different fact' verdict"):
        bv2.merge("holdout")
    with pytest.raises(SystemExit):  # a verdict must name every id the row is flagged with
        _judge("ho7-H01-01", "different", ["bv2-999"])


def test_bv7_flagged_but_different_fact_is_kept(toy7, capsys):
    _flag_h01(toy7)
    _judge("ho7-H01-01", "different", "ho6-001")
    assert "overlap verdicts same 0, different 1" in capsys.readouterr().out
    bv2.drop_overlap("holdout")
    assert "dropped as same fact: 0" in capsys.readouterr().out and bv2._status()["ho7-H01-01"] == "agreed"
    assert bv2.merge("holdout") == 0 and len(benchmark.load_jsonl(bv2.HOLDOUT_V6)) == 7
    # the verdict belongs to that version of the row: a later change makes it unjudged again
    rows = bv2._load(bv2.WORK / "draft" / "ho7-H01.jsonl")
    rows[0]["question"] = "57 的額定電流是幾安培"
    bv2._save(bv2.WORK / "draft" / "ho7-H01.jsonl", rows)
    with pytest.raises(SystemExit, match="verdict"):
        bv2.merge("holdout")


def test_bv7_flagged_same_fact_is_dropped(toy7, capsys):
    _flag_h01(toy7)
    _judge("ho7-H01-01", "same", ["ho6-001"])
    bv2.drop_overlap("holdout")
    assert "dropped as same fact: 1: ho7-H01-01" in capsys.readouterr().out and bv2._status()["ho7-H01-01"] == "dropped"
    assert bv2.merge("holdout") == 0 and len(benchmark.load_jsonl(bv2.HOLDOUT_V6)) == 6
