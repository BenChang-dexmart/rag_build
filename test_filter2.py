"""Filter-2 items 1, 2, 6, 9 (pure parts): short-reference detector, routing union, names_product, PATHS, freeze part 1."""
import hashlib
import inspect
import json
import os
import subprocess

import pytest

import gpu
import retrieve as r
from retrieve import benchmark

F2 = r.Analyzer(r.F2_SWITCHES)
REF = r.Analyzer(r.CONFIGS["B2-adopted"])


@pytest.mark.parametrize("q, want", [
    ("57 那顆", ["pji57"]), ("78 的驅動板", ["pji78"]), ("the 106 drive", ["pji106"]),
    ("the 78 and 57 joint modules", ["pji57", "pji78"]), ("the 78 and 57 drives", ["pji57", "pji78"]),
    ("PJI78 跟 57 那顆", ["pji57", "pji78"]),  # union with the alias route
    ("我想外接電磁煞車，57 那顆的煞車線", ["pji57"]),  # NFKC turns 「，」 into ','; no digit before it (ho2-035)
    ("57, 78 馬達", ["pji57", "pji78"]),
])
def test_positives(q, want):
    assert F2.route(q) == want


@pytest.mark.parametrize("q, status", [
    ("57 mm", None), ("0x57", None), ("ISO-78", None), ("57", None), ("Node ID 設成 57 的時候", None), ("1 到 106 的範圍", None),
    ("57的話", None), ("the 57 drivers", None),
    ("0.57 那顆", "abandoned"), ("0x57 的", "abandoned"), ("15,106 的", "abandoned"),  # a word follows a non-standalone number
    ("1,57 那顆", "abandoned"), ("57，78 馬達", "abandoned"),  # a digit before the comma still blocks
])
def test_negatives(q, status):
    assert F2.route(q) == [] and F2.short_ref(q)["status"] == status


@pytest.mark.parametrize("q, route, words", [
    ("How does the 78 differ from the 57 joint?", [], ["joint"]), ("the 78 and 0x57 drive", [], ["drive"]),
    ("57 和 PJI78 那顆", ["pji78"], []), ("57 and pji78 joint", ["pji78"], []),  # 57 reaches the alias, not a firing number
])
def test_abandoned(q, route, words):
    assert F2.short_ref(q) == {"products": [], "status": "abandoned", "words": words}
    assert F2.route(q) == route  # alias routes kept, short reference dropped


def test_abandoned_keeps_alias_routes_and_closure_chains():
    assert F2.route("OMS1 跟 57 比，78 那顆呢") == ["pji78"]  # 57 does not fire: short ref dropped, alias kept
    assert F2.route("57、78 和 106 馬達") == ["pji106", "pji57", "pji78"]
    assert F2.route("pji-57 那顆") == ["pji57"]  # the number inside an alias variant belongs to the alias


def test_alias_routes_unchanged_without_a_firing_short_ref():
    for q in ("PJI57 的額定轉矩", "OMS2 的峰值扭力", "PJI 78 怎麼接線", "CANopen 的 SDO 怎麼設定", "Node ID 設成 57 的時候"):
        assert F2.route(q) == REF.route(q), q
    chunks = r.load_chunks()
    new, ref = r.BM25(chunks, analyzer=F2), r.BM25(chunks, analyzer=REF)
    for q in ("PJI57 的額定轉矩", "OMS2 的峰值扭力"):
        assert [c["chunk_id"] for _, c in new.search(q)] == [c["chunk_id"] for _, c in ref.search(q)]
        assert new.terms(q) == ref.terms(q)
    assert new.terms("57 那顆的峰值扭力") == ref.terms("57 那顆的峰值扭力")  # 2(c): no #product: term is added


def test_names_product_depends_on_the_switch():
    for q in ("the 106 drive", "57 的峰值扭力"):
        route = {"products": F2.route(q)}
        assert r.names_product(q, route, r.F2_SWITCHES) is True
        assert r.names_product(q, {"products": REF.route(q)}) is False  # default path: bare_model detector, unchanged
    assert r.names_product("57 那顆", {"products": []}, r.F2_SWITCHES) is False  # only the route counts with short_ref
    assert r.names_product("57 那顆", {"products": []}) is True


def test_paths_outside_configs():
    fz = json.loads(benchmark.GPU1_FREEZE.read_text("utf-8"))["tiers"]
    assert r.PATHS == {"GPU1-TMAX": fz["TMAX"]["verdict"], "GPU1-T48": fz["T48"]["verdict"]}
    assert all("(B2-adopted)" in v for v in r.PATHS.values())
    assert not set(r.PATHS) & set(r.CONFIGS) and not any("short_ref" in sw for sw in r.CONFIGS.values())
    assert "PATHS" not in inspect.getsource(r.run_ablation) and "F2_SWITCHES" not in inspect.getsource(r.run_ablation)
    assert r.F2_SWITCHES == r.CONFIGS["B2-adopted"] + ("short_ref",) and "short_ref" in r.ROUTE_SWITCHES
    assert r.DEFAULT == r.CONFIGS["B2-adopted"]
    for f in (gpu.build_pairs, gpu.build_pairs_extra, gpu.run_gpu1, gpu.tigpu_pairs, gpu.s4_need, gpu.run_v4):
        assert inspect.signature(f).parameters["sw"].default == r.DEFAULT


def test_route_counts_on_a_toy():
    q = lambda i, text, rel, ents=(), forb=(): {"id": i, "question": text, "relevant": [{"doc_id": d} for d in rel],  # noqa: E731
                                                "entities": {"products": list(ents)}, "forbidden_products": list(forb), "forbidden_doc_ids": []}
    sets = {"dev": [q("a", "57 那顆的額定轉矩", ["pji57"], ["pji57"], ["pji78"]),  # good new route
                    q("b", "57 那顆的額定轉矩", ["pji78"], ["pji78"], ["pji57"]),  # harmful + off-label + partial
                    q("c", "PJI78 跟 57 那顆比", ["pji78", "pji57"], ["pji78", "pji57"]),  # routed before: superset
                    q("d", "How does the 78 differ from the 57 joint?", ["canopen"])],
            "dev_en": [q("e", "the 106 drive", ["mit"])]}  # label gap
    res = r.filter2_routes(sets, fused=False)
    assert [x["id"] for x in res["harmful"]] == ["b"] and res["harmful"][0]["left_out"] == ["pji78"]
    assert [x["id"] for x in res["off_label"]] == ["b"] and [x["id"] for x in res["partial"]] == ["b"]
    assert res["rerouted"] == [{"id": "c", "set": "dev", "reference": ["pji78"], "new": ["pji57", "pji78"], "words": ["那顆"], "superset": True}]
    assert res["abandoned_ids"] == [{"id": "d", "words": ["joint"]}] and res["abandoned"]["zh"]["words"]["joint"] == 1
    assert res["label_gaps"] == [{"id": "e", "route": ["pji106"], "new_route": True, "words": ["drive"]}]
    assert res["fired"]["zh"]["questions"] == 3 and res["fired"]["zh"]["words"]["那顆"] == 3 and res["fired"]["en"]["words"]["drive"] == 1
    assert r.filter2_routes(sets, fused=False) == res


def _git(d, *a):
    subprocess.run(["git", *a], cwd=d, check=True, capture_output=True)


def test_freeze_committed_keys(tmp_path):
    _git(tmp_path, "init", "-q")
    _git(tmp_path, "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-q", "--allow-empty", "-m", "0")
    f = tmp_path / "f.json"
    f.write_text(json.dumps({"part1": {}}))
    assert not benchmark.freeze_committed(f, tmp_path)  # untracked
    _git(tmp_path, "add", "f.json")
    _git(tmp_path, "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-q", "-m", "1")
    assert benchmark.freeze_committed(f, tmp_path) and benchmark.freeze_committed(f, tmp_path, keys=("part1",))
    assert not benchmark.freeze_committed(f, tmp_path, keys=("part1", "part2"))
    f.write_text("not json")
    _git(tmp_path, "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-q", "-am", "2")
    assert benchmark.freeze_committed(f, tmp_path) and not benchmark.freeze_committed(f, tmp_path, keys=("part1",))


def test_freeze_part1(tmp_path, monkeypatch):
    f = tmp_path / "Filter2_freeze.json"
    real = subprocess.run
    monkeypatch.setattr(subprocess, "run", lambda a, **k: real(a, **k) if "status" not in a else subprocess.CompletedProcess(a, 0, " M gpu.py\n", ""))
    with pytest.raises(SystemExit, match="commit the Filter-2 code first"):
        gpu.write_f2_freeze1(f)  # dirty tree: the recorded commit would not hold the detector
    assert not f.exists()
    monkeypatch.setattr(subprocess, "run", lambda a, **k: real(a, **k) if "status" not in a else subprocess.CompletedProcess(a, 0, "", ""))
    out = gpu.write_f2_freeze1(f)
    p1 = json.loads(f.read_text("utf-8"))["part1"]
    assert p1 == out["part1"] and p1["paths"] == r.PATHS and len(p1["commit"]) == 40
    assert p1["short_refs_sha256"] == gpu._hash(json.loads(r.SHORT_REFS.read_text("utf-8")))
    with pytest.raises(SystemExit):
        gpu.write_f2_freeze1(f)  # written once
    h = gpu.detector_hash()
    monkeypatch.setattr(r, "_SR_SEP", "(?:x)")
    assert gpu.detector_hash() != h


SLOW = pytest.mark.skipif(not os.environ.get("RAG_SLOW"), reason="slow: set RAG_SLOW=1 (re-runs --bench / --gate / --gpu1)")


@SLOW
def test_b1_byte_identical(tmp_path):
    out = tmp_path / "B1.json"
    r._dump(out, r.run_ablation())
    assert out.read_bytes() == r.RESULTS_B1.read_bytes()


@SLOW
def test_gate_byte_identical(tmp_path, monkeypatch):
    committed = {p.name: p.read_bytes() for p in (r.GATE_FIT, r.GATE_RESULTS)}
    monkeypatch.setattr(r, "GATE_FIT", tmp_path / "Gate_fit.json")
    monkeypatch.setattr(r, "GATE_RESULTS", tmp_path / "Gate.json")
    rows, ctx = r.gate_collect()  # what run_gate does, collected once: the refit without holdout_v3, then the report
    fit_rows = {k: v for k, v in rows.items() if k != "holdout_v3"}
    fit_ctx = ctx | {"benchmarks": {k: v for k, v in ctx["benchmarks"].items() if k != "holdout_v3"}}
    r._dump(r.GATE_FIT, r.gate_fit(fit_rows, fit_ctx))
    assert r.GATE_FIT.read_bytes() == committed["Gate_fit.json"]
    res = r.gate_report(json.loads(r.GATE_FIT.read_text("utf-8")), rows, ctx, hashlib.sha256(r.GATE_FIT.read_bytes()).hexdigest())
    if ctx.get("v3_missing"):
        res["holdout_v3"] = "not scored: " + ctx["v3_missing"]
    r._dump(r.GATE_RESULTS, res)
    assert r.GATE_RESULTS.read_bytes() == committed["Gate.json"]


@SLOW
def test_gpu1_hash_equals_freeze():
    fz = json.loads(benchmark.GPU1_FREEZE.read_text("utf-8"))
    assert gpu._hash(gpu.run_gpu1()) == fz["results_sha256"]


@SLOW
def test_gpu1_v4_byte_identical(tmp_path, monkeypatch, capsys):
    """Filter-2.1: run_v4 re-reads the already-scored sealed holdout_v4 (S4 review: deterministic); bytes compared only,
    nothing from the file is printed (no assert rewrite of the contents)."""
    committed = gpu.GPU1_V4.read_bytes()
    monkeypatch.setattr(gpu, "GPU1_V4", tmp_path / "GPU1_v4.json")
    gpu.run_v4()
    capsys.readouterr()
    same = (tmp_path / "GPU1_v4.json").read_bytes() == committed
    assert same, "GPU1_v4.json differs"


def test_registry_product_without_alias_fails_the_index_build(tmp_path):
    """Filter-2.10: every registry product with a current document has an alias; the index build (validate_manifest,
    used by ingest.py and pipeline.py update) fails otherwise. A product without a current document is not checked."""
    import ingest
    (tmp_path / "a.md").write_text("## A\n\ntext\n", encoding="utf-8")
    d = {"doc_id": "a", "version": "v1", "is_current": True, "enabled": True, "title": "a", "format": "docling",
         "markdown": "a.md", "repeated_headings": [], "product_id": "p1"}
    reg = lambda **p: (tmp_path / "product_registry.json").write_text(json.dumps({"products": p}), "utf-8")  # noqa: E731
    reg(p1={"aliases": ["P1"]}, p2={"aliases": []})
    assert len(ingest.validate_manifest({"documents": [d]}, tmp_path)) == 1  # p2 has no document
    for bad in ({"aliases": []}, {"aliases": [" "]}, {}):
        reg(p1=bad)
        with pytest.raises(ingest.ManifestError, match="p1 has a current document but no alias"):
            ingest.validate_manifest({"documents": [d]}, tmp_path)
    assert len(ingest.validate_manifest({"documents": [d | {"is_current": False}]}, tmp_path)) == 0
    assert len(ingest.validate_manifest(json.loads(r.MANIFEST.read_text("utf-8")), r.ROOT)) >= 1  # the real registry passes


# ---------------------------------------------------------------- S5a (item 7), toy data only
def test_s5a_pairs_toy(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(gpu, "S5A_QUERIES", tmp_path / "q.json")
    monkeypatch.setattr(gpu, "S5A_PAIRS", tmp_path / "p.json")
    monkeypatch.setattr(gpu, "f2_committed", lambda *p, **k: False)
    with pytest.raises(SystemExit, match="part 1 committed"):
        gpu.s5a_pairs()
    assert not (tmp_path / "p.json").exists()
    monkeypatch.setattr(gpu, "f2_committed", lambda *p, **k: p == ("part1",))
    monkeypatch.setattr(gpu, "f2_check_part1", lambda *a: None)
    qs = [{"question": "x 那顆"}, {"question": "y"}]
    monkeypatch.setattr(gpu, "s5a_questions", lambda: qs)
    calls = []

    def need(tiers, got, sw):
        (name, x), = tiers.items()
        calls.append((name, x["verdict"], sw, got))
        m = gpu.parse_config(x["verdict"])[1][0]
        return {m: {("q" * 64, ("on" + "c" * 62) if "short_ref" in sw else "offccc" + "c" * 59), ("q" * 64, "s" * 64)}}
    monkeypatch.setattr(gpu, "s4_need", need)
    monkeypatch.setattr(gpu, "load_gpu_scores", lambda m, ch, **k: {"q" * 64 + "s" * 64: (1.0, False)})  # already stored
    out = gpu.s5a_pairs()
    assert sorted((n, v, sw) for n, v, sw, _ in calls) == sorted(
        (n, v, sw) for n, v in r.PATHS.items() for sw in (r.F2_SWITCHES, r.CONFIGS["B2-adopted"]))
    assert all(got is qs for *_, got in calls)  # every v2 dev + en dev question, answerable or not
    want = sorted([["q" * 64, "offccc" + "c" * 59], ["q" * 64, "on" + "c" * 62]])  # both routings, minus the stored pair
    assert out["pairs"] == {"mxbai-rr-large": want, "qwen3-rr-8b": want}
    assert json.loads((tmp_path / "p.json").read_text())["pairs"] == out["pairs"]
    assert json.loads((tmp_path / "q.json").read_text()) == ["x 那顆", "y"]
    printed = capsys.readouterr().out
    assert "to score" in printed and "那顆" not in printed  # counts only


def test_s5a_merge_toy(tmp_path, monkeypatch):
    """Returned scores are appended to the local store (never overwriting it), planned keys only, keys recorded."""
    monkeypatch.setattr(gpu, "GPU_OUT", tmp_path / "gpu")
    monkeypatch.setattr(r, "load_chunks", lambda *a, **k: [])
    m = "mxbai-rr-large"
    k = lambda c: "q" * 64 + c * 64  # noqa: E731
    meta = {"settings": gpu._hash(gpu.rr_gpu_settings(m)), "corpus": r.corpus_hash([])}
    for d in (tmp_path / "gpu" / m, tmp_path / "back" / m):
        gpu.save_meta(d, meta)
    gpu.gpu_append(tmp_path / "gpu" / m, [(k("a"), 1.0, False)])
    gpu.gpu_append(tmp_path / "back" / m, [(k("a"), 9.0, False), (k("b"), 2.0, True), (k("c"), 3.0, False)])
    monkeypatch.setattr(gpu, "S5A_PAIRS", tmp_path / "p.json")
    (tmp_path / "p.json").write_text(json.dumps({"pairs": {m: [["q" * 64, x * 64] for x in "abd"]}}))
    assert gpu.s5a_merge(tmp_path / "back") == {m: {"planned": 3, "appended": 1, "missing": 1}}
    assert gpu.load_gpu_scores(m, []) == {k("a"): (1.0, False), k("b"): (2.0, True)}
    assert gpu.s5a_keys(m) == {k("b")}
    assert gpu.s5a_merge(tmp_path / "back")[m]["appended"] == 0
    gpu.save_meta(tmp_path / "back" / m, meta | {"corpus": "other"})
    with pytest.raises(SystemExit, match="other corpus"):
        gpu.s5a_merge(tmp_path / "back")


def test_v5_sealed_guard(tmp_path, monkeypatch):
    monkeypatch.setattr(gpu, "F2_FREEZE", tmp_path / "Filter2_freeze.json")
    for f in (gpu.v5_questions, lambda: gpu.load_v5_scores("qwen3-rr-8b", [])):
        with pytest.raises(SystemExit, match="both parts"):
            f()
    assert benchmark.HOLDOUT_V5 == benchmark.ROOT / "eval" / "holdout_v5.jsonl"


# ---------------------------------------------------------------- S5b (item 7), toy data only; holdout_v5 never opened
def _s5b_env(tmp_path, monkeypatch, parts=("part1", "part2"), met=("GPU1-TMAX",)):
    """Toy freeze (part 2 verdicts), toy stores and host files under tmp_path; v5_questions never opens the real file."""
    for a, sub in (("GPU_OUT", "gpu"), ("GPU_SEALED", "gpu-sealed"), ("GPU_SEALED_V5", "gpu-sealed-v5"), ("OUT", "out")):
        monkeypatch.setattr(gpu, a, tmp_path / sub)
    for a in ("S5B_QUERIES", "S5B_PAIRS"):
        monkeypatch.setattr(gpu, a, tmp_path / f"{a}.json")
    monkeypatch.setattr(gpu, "F2_FREEZE", tmp_path / "Filter2_freeze.json")
    gpu.F2_FREEZE.write_text(json.dumps({"part1": {}, "part2": {"dev_verdict": {n: "dev met" if n in met else "not met" for n in r.PATHS}}}))
    monkeypatch.setattr(gpu, "f2_committed", lambda *p, **k: set(p) <= set(parts))
    monkeypatch.setattr(gpu, "f2_check_part1", lambda *a: None)
    monkeypatch.setattr(r, "load_chunks", lambda *a, **k: [])
    qs = [{"question": "toy 57 那顆"}, {"question": "toy two"}, {"question": "toy three"}]
    monkeypatch.setattr(gpu, "v5_questions", lambda: qs if set(parts) >= {"part1", "part2"} else pytest.fail("holdout_v5 read"))
    (tmp_path / "out").mkdir()
    (tmp_path / "out" / "s2.json").write_text(json.dumps({"rerank": {"qwen3-rr-8b": {"s_per_pair": 0.01}, "mxbai-rr-large": {"s_per_pair": 0.01}}}))
    return qs


def test_s5b_refuses_before_part2(tmp_path, monkeypatch):
    import embed
    _s5b_env(tmp_path, monkeypatch, parts=("part1",))
    (tmp_path / "back").mkdir()
    for f in (gpu.s5b_pairs, gpu.dev_met, gpu.v5_lanes, gpu.s5b_merge, lambda: embed.queries_v5("bge-m3")):
        with pytest.raises(SystemExit, match="both parts"):
            f()
    assert not gpu.S5B_PAIRS.exists() and not gpu.S5B_QUERIES.exists() and not gpu.GPU_SEALED_V5.exists()
    (tmp_path / "p1").mkdir()
    _s5b_env(tmp_path / "p1", monkeypatch)  # both parts committed, another detector in use
    monkeypatch.setattr(gpu, "f2_check_part1", lambda *a: (_ for _ in ()).throw(SystemExit("the detector is frozen")))
    for f in (gpu.s5b_pairs, lambda: embed.queries_v5("bge-m3")):
        with pytest.raises(SystemExit, match="detector is frozen"):
            f()
    assert not gpu.S5B_PAIRS.exists()


def test_s5b_embed_only_dev_met_lanes(tmp_path, monkeypatch):
    """TMAX met (bm25 + bge-m3 + emb-gemma), T48 not (its m3-colbert lane): m3 and other lanes are refused."""
    import embed
    qs = _s5b_env(tmp_path, monkeypatch)
    assert gpu.v5_lanes() == {"bge-m3", "emb-gemma"}
    for m in ("bge-m3", "emb-gemma"):
        assert embed.queries_v5(m) == [q["question"] for q in qs]
    for m in ("m3", "granite", "gemini"):
        with pytest.raises(SystemExit, match="not a first-stage lane"):
            embed.queries_v5(m)
    monkeypatch.setattr(gpu, "F2_FREEZE", tmp_path / "both.json")
    gpu.F2_FREEZE.write_text(json.dumps({"part1": {}, "part2": {"dev_verdict": {n: "dev met" for n in r.PATHS}}}))
    assert gpu.v5_lanes() == {"bge-m3", "emb-gemma", "m3-colbert"} and embed.queries_v5("m3")
    assert "v5" not in inspect.getsource(embed.queries)  # plain embed.py runs never add holdout_v5
    monkeypatch.setattr(embed, "load_store", lambda *a: pytest.fail("store read"))
    monkeypatch.setattr(embed, "run_local", lambda *a: pytest.fail("model loaded"))
    monkeypatch.setattr(gpu, "F2_FREEZE", tmp_path / "Filter2_freeze.json")  # TMAX met only
    for m in ("m3", "granite"):
        monkeypatch.setattr("sys.argv", ["embed.py", "--model", m, "--v5"])
        with pytest.raises(SystemExit, match="not a first-stage lane"):
            embed.main()


def test_s5b_pairs_toy(tmp_path, monkeypatch, capsys):
    """Dev-met path only (the not-met path gets no pairs), both routings, every v5 question, minus the stored v5 pairs;
    only the texts the pairs need go to the host; counts only on screen."""
    import embed
    qs = _s5b_env(tmp_path, monkeypatch)
    qk = [embed.key("query", q["question"]) for q in qs]
    calls = []

    def need(tiers, got, sw):
        (name, x), = tiers.items()
        calls.append((name, sw, got))
        m = gpu.parse_config(x["verdict"])[1][0]
        return {m: {(qk[0], ("on" if "short_ref" in sw else "of") + "c" * 62), (qk[1], "s" * 64)}}
    monkeypatch.setattr(gpu, "s4_need", need)
    m = "qwen3-rr-8b"
    gpu.save_meta(gpu.GPU_SEALED_V5 / m, {"settings": gpu._hash(gpu.rr_gpu_settings(m)), "corpus": r.corpus_hash([])})
    gpu.gpu_append(gpu.GPU_SEALED_V5 / m, [(qk[1] + "s" * 64, 1.0, False)])  # already in the v5 store
    out = gpu.s5b_pairs()
    assert sorted((n, sw) for n, sw, _ in calls) == sorted(("GPU1-TMAX", sw) for sw in (r.F2_SWITCHES, r.CONFIGS["B2-adopted"]))
    assert all(got is qs for *_, got in calls)
    assert out["pairs"] == {m: sorted([[qk[0], "of" + "c" * 62], [qk[0], "on" + "c" * 62]])}  # no mxbai-rr-large (T48 not met)
    assert json.loads(gpu.S5B_PAIRS.read_text())["pairs"] == out["pairs"]
    assert json.loads(gpu.S5B_QUERIES.read_text()) == ["toy 57 那顆"]  # only the texts the pairs need
    printed = capsys.readouterr().out
    assert "to score" in printed and "toy" not in printed and not any(k in printed for k in (*qk, "c" * 62))  # counts only
    (tmp_path / "none").mkdir()
    _s5b_env(tmp_path / "none", monkeypatch, met=())
    with pytest.raises(SystemExit, match="stays sealed"):
        gpu.s5b_pairs()


def test_s5b_host_and_merge_target_gpu_sealed_v5(tmp_path, monkeypatch):
    """Host: s3_model gets root index/gpu-sealed-v5/. Merge: into index/gpu-sealed-v5/ only (index/gpu/ and
    index/gpu-sealed/ untouched), planned keys only, keys file written before the scores."""
    _s5b_env(tmp_path, monkeypatch)
    m = "qwen3-rr-8b"
    seen = []
    monkeypatch.setattr(gpu, "s3_model", lambda name, *a, sealed=False, root=None: seen.append((name, sealed, root)) or {"run": "run"})
    gpu.S5B_QUERIES.write_text("[]")
    gpu.S5B_PAIRS.write_text(json.dumps({"pairs": {m: [["q" * 64, x * 64] for x in "abd"]}}))
    gpu.s5b("cpu", None)
    assert seen == [(m, False, gpu.GPU_SEALED_V5)] and (gpu.OUT / "s5b.json").exists()
    k = lambda c: "q" * 64 + c * 64  # noqa: E731
    meta = {"settings": gpu._hash(gpu.rr_gpu_settings(m)), "corpus": r.corpus_hash([])}
    back = tmp_path / "back"
    gpu.save_meta(back / m, meta)
    gpu.gpu_append(back / m, [(k("a"), 1.0, False), (k("b"), 2.0, True), (k("c"), 3.0, False)])
    real = gpu.gpu_append
    with monkeypatch.context() as mp:  # interrupted before the scores: the keys are already recorded
        mp.setattr(gpu, "gpu_append", lambda d, rows: (_ for _ in ()).throw(KeyboardInterrupt()))
        with pytest.raises(KeyboardInterrupt):
            gpu.s5b_merge(back)
    v5 = gpu.GPU_SEALED_V5 / m
    assert set((v5 / gpu.S5B_KEYS).read_text().split()) == {k("a"), k("b")} and not (v5 / "scores.jsonl").exists()
    (v5 / gpu.S5B_KEYS).unlink()
    assert gpu.gpu_append is real
    assert gpu.s5b_merge(back) == {m: {"planned": 3, "appended": 2, "missing": 1}}
    assert gpu.load_v5_scores(m, []) == {k("a"): (1.0, False), k("b"): (2.0, True)}
    assert json.loads((v5 / "meta.json").read_text())["settings"] == meta["settings"]
    assert not gpu.GPU_OUT.exists() and not gpu.GPU_SEALED.exists()
    assert gpu.s5b_merge(back)[m]["appended"] == 0


# ---------------------------------------------------------------- Gate refit, targets, stop rule, v5 (items 0, 3, 4, 6, 8)
def _row(i, group="PASS", lex=10.0, names=True, prods=("pji57",), c6=0.0, cpos=0, eh6=1.0, lang="zh", cat="spec", ref=None):
    f = {"n_hits": 6, "s1": 1.0, "margin": 0.1, "lex": lex, "ce": None, "names": names, "products": sorted(prods)}
    ans = group == "PASS"
    return {"id": i, "group": group, "category": cat, "lang": lang, "ref": ref, "f": f, "entity_products": names, "miss": False,
            "eh6": eh6 if ans else None, "emrr": eh6 if ans else None, "c6": c6, "cpos": cpos, "named": None, "named_prop": None,
            "eh6_fresh": None}


def _toy_rows(contaminated: int, set_name="dev"):
    def rows(dirty):
        out = [_row(f"p{i}", c6=0.5 if i < dirty else 0.0, cpos=3 if i < dirty else 0) for i in range(40)]
        out += [_row(f"c{i}", "CLARIFY", names=False, prods=("pji57", "pji78"), c6=None) for i in range(4)]
        out += [_row(f"a{i}", "ABSTAIN", lex=1.0, names=False, c6=None) for i in range(4)]
        return out
    rs = {set_name: rows(contaminated)}
    if set_name == "dev":
        rs["dev_en"] = [_row(f"e{i}", lang="en") for i in range(4)] + [_row("e4", lang="en", names=False, prods=("pji57", "pji78"))]
    return {"new": rs, "ref": {s: [dict(x) for x in v] for s, v in rs.items()}}


def _toy_env(tmp_path, monkeypatch):
    monkeypatch.setattr(r, "FILTER2", tmp_path / "Filter2.json")
    monkeypatch.setattr(r, "FILTER2_V5", tmp_path / "Filter2_v5.json")
    monkeypatch.setattr(r, "GATE_FIT_PATH", {n: tmp_path / f"fit_{n}.json" for n in r.PATHS})
    monkeypatch.setattr(gpu, "F2_FREEZE", tmp_path / "Filter2_freeze.json")
    monkeypatch.setattr(gpu, "f2_check_part1", lambda *a: None)
    bad = {r.PATHS["GPU1-T48"]}  # T48 contaminated: not met
    return lambda cfg, sets: _toy_rows(10 if cfg in bad else 0, next(iter(sets)) if "holdout_v5" in sets else "dev")


def test_filter2_targets_and_stop_rule_toy(tmp_path, monkeypatch):
    collect = _toy_env(tmp_path, monkeypatch)
    monkeypatch.setattr(gpu, "f2_committed", lambda *p, **k: False)
    with pytest.raises(SystemExit, match="part 1"):
        r.run_filter2(collect)
    monkeypatch.setattr(gpu, "f2_committed", lambda *p, **k: p == ("part1",))
    res = r.run_filter2(collect)
    tm, t48 = res["paths"]["GPU1-TMAX"], res["paths"]["GPU1-T48"]
    assert tm["dev_verdict"] == "dev met" and t48["dev_verdict"] == "not met"
    assert [x["row"].split()[0] for x in tm["rows"]] == ["reference", "short_ref"]  # reference row first
    new = t48["rows"][1]
    assert new["a_contamination"]["gate_passed"] | {"interval": None, "upper": None} == \
        {"n": 44, "mean": round(5 / 44, 4), "positions": 30, "questions": 10, "interval": None, "upper": None}
    assert not new["a_contamination"]["met"] and new["b_evidence"]["met"] and new["c_answered"]["met"]
    assert new["misses_by_category"]["spec"]["contaminated_questions"] == 10
    assert tm["rows"][1]["c_answered"]["judged"] == 1.0 and "b_evidence" not in tm["rows"][0]
    assert tm["rows"][1]["c_answered"]["pass_clarified_ids"] == {"dev": [], "dev_en": ["e4"]}  # en dev listed apart
    assert tm["rows"][1]["c_answered"]["apart"] == {"dev_en": 0.8}
    fit = json.loads(r.GATE_FIT_PATH["GPU1-TMAX"].read_text("utf-8"))
    assert list(fit["fits"]) == ["0.90", "0.95", "0.97"] and "adopt" not in fit and "holdout_v2" not in json.dumps(fit)
    assert fit["thresholds"] == {"t_lex": 5.5} and fit["answered"] == {"fitted": 1.0, "cv": 1.0}
    assert res["stop_rule"]["dev_met"] == ["GPU1-TMAX"]
    first = {p: p.read_bytes() for p in (r.FILTER2, *r.GATE_FIT_PATH.values())}
    r.run_filter2(collect)
    assert {p: p.read_bytes() for p in first} == first  # byte-identical on re-run
    r.GATE_FIT_PATH["GPU1-T48"].write_text(first[r.GATE_FIT_PATH["GPU1-T48"]].decode().replace("5.5", "6.5"), "utf-8")
    with pytest.raises(SystemExit, match="differs from a fresh fit"):
        r.run_filter2(collect)  # a threshold never moves silently
    r.GATE_FIT_PATH["GPU1-T48"].write_bytes(first[r.GATE_FIT_PATH["GPU1-T48"]])
    neither = lambda cfg, sets: _toy_rows(10)  # noqa: E731
    assert r.run_filter2(neither)["stop_rule"] == {"dev_met": [], "holdout": "stop: no path meets dev; holdout_v5 stays sealed"}


def test_freeze_part2_and_v5_toy(tmp_path, monkeypatch):
    collect = _toy_env(tmp_path, monkeypatch)
    monkeypatch.setattr(gpu, "f2_committed", lambda *p, **k: p == ("part1",))
    r.run_filter2(collect)
    gpu.F2_FREEZE.write_text(json.dumps({"part1": {"x": 1}}))
    monkeypatch.setattr(gpu, "f2_committed", lambda *p, **k: False)
    with pytest.raises(SystemExit, match="commit freeze part 1"):
        gpu.write_f2_freeze2()
    monkeypatch.setattr(gpu, "f2_committed", lambda *p, **k: p == ("part1",))
    fz = gpu.write_f2_freeze2()
    assert fz["part2"]["dev_verdict"] == {"GPU1-TMAX": "dev met", "GPU1-T48": "not met"}
    assert fz["part2"]["gate_fit_sha256"]["GPU1-TMAX"] == gpu._hash(json.loads(r.GATE_FIT_PATH["GPU1-TMAX"].read_text("utf-8")))
    with pytest.raises(SystemExit, match="written once"):
        gpu.write_f2_freeze2()
    # v5: V5_EXPECT stops before any metric
    monkeypatch.setattr(gpu, "f2_committed", lambda *p, **k: True)  # both parts committed
    qs = [{"id": f"ho6-{i:03d}", "question": f"57 那顆 q{i}", "notes": "lang:zh ref:short", "expected_gate": "PASS", "category": "spec",
           "answerability": "answerable", "relevant": [{"doc_id": "pji57", "section_index": 0}],
           "entities": {"products": ["pji57"]}, "forbidden_products": [], "forbidden_doc_ids": []} for i in range(3)]
    monkeypatch.setattr(gpu, "v5_questions", lambda: [dict(q) for q in qs])
    seen = []
    spy = lambda cfg, sets: (seen.append(cfg), _toy_rows(0, "holdout_v5"))[1]  # noqa: E731
    boom = lambda *a, **k: (_ for _ in ()).throw(AssertionError("a metric was computed"))  # noqa: E731
    with monkeypatch.context() as mp:
        mp.setattr(r, "f2_targets", boom)
        mp.setattr(r, "f2_detector", boom)
        for exp in (None, {"total": 2, "cells": {}}):
            mp.setattr(r, "V5_EXPECT", exp)
            with pytest.raises(SystemExit, match="V5_EXPECT"):
                r.run_filter2_v5(spy)
    assert not seen and not r.FILTER2_V5.exists()
    monkeypatch.setattr(r, "V5_EXPECT", {"total": 3, "cells": {"short|zh|PASS": 3}})
    res = r.run_filter2_v5(spy)
    assert seen == [r.PATHS["GPU1-TMAX"]]  # the not-met path's rows (and its sealed store) are never read
    assert res["paths"]["GPU1-T48"] == {"config": r.PATHS["GPU1-T48"], "scored": False, "reason": "dev not met"}
    assert "pass_clarified_ids" not in json.dumps(res) and "p0" not in json.dumps(res)  # aggregates only
    assert res["detector"]["recall"]["short|zh"] == {"n": 3, "reported": False}  # n < 8
    with pytest.raises(SystemExit, match="exists"):
        r.run_filter2_v5(spy)


def test_v5_neither_met_stays_sealed(tmp_path, monkeypatch):
    """Round 3: no dev-met path in part 2 -> refused before holdout_v5 is read; no file written."""
    _toy_env(tmp_path, monkeypatch)
    monkeypatch.setattr(gpu, "f2_committed", lambda *p, **k: True)
    gpu.F2_FREEZE.write_text(json.dumps({"part1": {}, "part2": {"dev_verdict": {n: "not met" for n in r.PATHS}, "gate_fit_sha256": {}}}))
    monkeypatch.setattr(gpu, "v5_questions", lambda: (_ for _ in ()).throw(AssertionError("holdout_v5 read")))
    with pytest.raises(SystemExit, match="stays sealed"):
        r.run_filter2_v5(lambda *a: (_ for _ in ()).throw(AssertionError("rows read")))
    assert not r.FILTER2_V5.exists()


def test_named_share_judged_on_every_named_product():
    """Round 3 (claude_2 2026-10-28: the spec text): judged = every named product has evidence (0/1); the proportion is
    reported only. Q2 ref [A+, B+] new [A+, B-]; Q3 ref [-, -] new [A+, B-]: proportion 1 worse / 1 better (met), all-named
    1 worse / 0 better (not met)."""
    def rr(i, named, prop):
        return _row(i) | {"named": named, "named_prop": prop}
    new = {"dev": [rr("q2", 0.0, 0.5), rr("q3", 0.0, 0.5)]}
    ref = {"dev": [rr("q2", 1.0, 1.0), rr("q3", 0.0, 0.0)]}
    b = r.f2_targets(new, {"t_lex": None}, "dev", ref=ref)["b_evidence"]
    assert (b["named_proportion"]["worse"], b["named_proportion"]["better"]) == (1, 1)
    assert (b["named_all"]["worse"], b["named_all"]["better"]) == (1, 0) and b["met"] is False
    q = {"id": "x", "question": "q", "expected_gate": "PASS", "category": "c", "answerability": "answerable", "notes": "",
         "entities": {"products": ["pji57", "pji78"]}, "forbidden_products": [], "forbidden_doc_ids": [],
         "relevant": [{"doc_id": benchmark.PRODUCT_DOCS[p], "section_index": 0, "evidence": "zz"} for p in ("pji57", "pji78")]}
    hit = lambda d: (1.0, {"chunk_id": d, "doc_id": benchmark.PRODUCT_DOCS[d], "section_index": 0, "text": "zz", "product_id": d})  # noqa: E731
    row = r.f2_row(q, [hit("pji57")], {"products": []}, [1.0], r.F2_SWITCHES, "zh")
    assert (row["named"], row["named_prop"]) == (0.0, 0.5)
    row = r.f2_row(q, [hit("pji57"), hit("pji78")], {"products": []}, [1.0], r.F2_SWITCHES, "zh")
    assert (row["named"], row["named_prop"]) == (1.0, 1.0)


def test_part1_check_refuses_another_detector(tmp_path, monkeypatch):
    f = tmp_path / "Filter2_freeze.json"
    p1 = {"paths": dict(r.PATHS), "short_refs_sha256": gpu._hash(json.loads(r.SHORT_REFS.read_text("utf-8"))),
          "detector_sha256": gpu.detector_hash(), "commit": "0" * 40}
    f.write_text(json.dumps({"part1": p1}))
    gpu.f2_check_part1(f)
    for k in ("short_refs_sha256", "detector_sha256"):
        f.write_text(json.dumps({"part1": p1 | {k: "x"}}))
        with pytest.raises(SystemExit, match=k):
            gpu.f2_check_part1(f)
    f.write_text(json.dumps({"part1": p1}))
    monkeypatch.setattr(r, "_SR_SEP", "(?:x)")
    with pytest.raises(SystemExit, match="detector_sha256"):
        gpu.f2_check_part1(f)
    for call in (lambda: r.run_filter2(lambda *a: {}), gpu.write_f2_freeze2, gpu.s5a_pairs):  # the three callers check it
        monkeypatch.setattr(gpu, "F2_FREEZE", f)
        monkeypatch.setattr(gpu, "f2_committed", lambda *p, **k: p == ("part1",))
        with pytest.raises(SystemExit, match="detector is frozen"):
            call()


def test_s5a_merge_interrupted_records_keys(tmp_path, monkeypatch):
    monkeypatch.setattr(gpu, "GPU_OUT", tmp_path / "gpu")
    monkeypatch.setattr(r, "load_chunks", lambda *a, **k: [])
    m = "mxbai-rr-large"
    meta = {"settings": gpu._hash(gpu.rr_gpu_settings(m)), "corpus": r.corpus_hash([])}
    for d in (tmp_path / "gpu" / m, tmp_path / "back" / m):
        gpu.save_meta(d, meta)
    gpu.gpu_append(tmp_path / "back" / m, [("q" * 64 + "b" * 64, 2.0, True)])
    monkeypatch.setattr(gpu, "S5A_PAIRS", tmp_path / "p.json")
    (tmp_path / "p.json").write_text(json.dumps({"pairs": {m: [["q" * 64, "b" * 64]]}}))
    real = gpu.gpu_append

    def cut(d, rows):  # interrupted after the first row is written
        real(d, rows[:1])
        raise KeyboardInterrupt
    monkeypatch.setattr(gpu, "gpu_append", cut)
    with pytest.raises(KeyboardInterrupt):
        gpu.s5a_merge(tmp_path / "back")
    assert set(gpu.load_gpu_scores(m, [])) <= gpu.s5a_keys(m)  # every stored S5a pair is recorded
    monkeypatch.setattr(gpu, "gpu_append", real)
    assert gpu.s5a_merge(tmp_path / "back")[m] == {"planned": 1, "appended": 0, "missing": 0}


def test_detector_recall_only_on_bare_numbers():
    q = lambda i, text, ents, ref: {"id": i, "question": text, "notes": f"lang:zh ref:{ref}", "entities": {"products": ents}}  # noqa: E731
    qs = [q(f"s{i}", "57 那顆的額定轉矩", ["pji57"], "short") for i in range(8)]
    qs += [q(f"c{i}", "PJI57 跟 PJI78 差在哪", ["pji57", "pji78"], "compare") for i in range(8)]
    qs += [q(f"d{i}", "57 和 78 馬達差在哪", ["pji57", "pji78"], "compare") for i in range(8)]
    d = r.f2_detector(qs)
    assert d["recall"]["short|zh"] == {"n": 8, "recall": 1.0} and d["recall"]["compare|zh"] == {"n": 8, "recall": 1.0}
    assert d["compare_alias_only"]["compare|zh"] == {"n": 8, "route_covers": 1.0}
