"""GPU-1 S2 / S3 (MILESTONES GPU-1 items 2-7, 10, 12): pure parts, no model is loaded."""
import json

import pytest

import embed
import gpu
import retrieve


class Tok:
    """Whitespace tokenizer: one id per word, so segment lengths are easy to count."""
    bos_token_id = 1

    def __call__(self, text, add_special_tokens=False):
        return {"input_ids": [100 + len(w) for w in text.split()]}


def test_causal_ids_use_the_table_and_cut_only_the_chunk():
    c = {"segments": ["sys a b", "q: {query} d: {doc}", "end x"], "cut": 1, "bos": True, "instruction": None}
    ids, cut = gpu.causal_ids(Tok(), c, "why", "one two three", max_length=50)
    assert ids[0] == 1 and len(ids) == 1 + 3 + 6 + 2 and not cut
    ids, cut = gpu.causal_ids(Tok(), c, "why", "one two three four five six", max_length=10)
    assert cut and len(ids) == 10 and ids[-2:] == [103, 101]  # suffix kept, chunk cut from its end
    with pytest.raises(ValueError):
        gpu.causal_ids(Tok(), c, "why", "x", max_length=6)


def test_causal_table_rows_are_complete():
    for name, c in embed.CAUSAL.items():
        assert len(c["revision"]) == 40 and c["license"] and c["positive"]
        assert "{doc}" in c["segments"][c["cut"]] and sum("{doc}" in s for s in c["segments"]) == 1
        assert any("{query}" in s for s in c["segments"]) and c["sources"]
    assert embed.CAUSAL["bge-rr-gemma"]["negative"] is None
    assert set(gpu.RR_ORDER) == set(embed.CAUSAL) | {"gte-rr", "bge-rr-m3"} and gpu.RR_ORDER[-1] == gpu.CEILING


def test_cuda_store_never_writes_index_rerank(tmp_path, monkeypatch):
    assert embed.RR_OUT not in gpu.gpu_dir("gte-rr").parents
    assert gpu.gpu_dir("gte-rr", sealed=True).parent == gpu.GPU_SEALED
    monkeypatch.setattr(gpu, "GPU_OUT", embed.RR_OUT)
    with pytest.raises(SystemExit):
        gpu.gpu_dir("gte-rr")


def test_store_meta_refuses_other_settings(tmp_path):
    chunks = [{"text": "a", "title": "t", "section_path": []}]
    d = tmp_path / "m"
    m = gpu.store_meta(d, {"x": 1}, chunks)
    gpu.save_meta(d, m)
    assert gpu.store_meta(d, {"x": 1}, chunks)["settings"] == m["settings"]
    with pytest.raises(SystemExit):
        gpu.store_meta(d, {"x": 2}, chunks)


def test_rr_gpu_settings_change_with_the_template():
    a = gpu.rr_gpu_settings("qwen3-rr-0.6b")
    assert a["max_length"] == 2048 and a["final_logits"] == "float32" and "sources" not in a
    assert gpu.rr_gpu_settings("gte-rr")["dtype"] == "float32"
    assert gpu._hash(a) != gpu._hash(a | {"instruction": "other"})


def test_smoke_marks_a_model_whose_relevant_scores_fall_below():
    good = lambda pairs: [(1.0 if i % 2 == 0 else 0.0, False) for i in range(len(pairs))]  # noqa: E731
    bad = lambda pairs: [(float((i % 2 == 0) != (i in (2, 3))), False) for i in range(len(pairs))]  # noqa: E731  pair 1 flipped
    assert gpu.smoke(good)["ok"]
    s = gpu.smoke(bad)
    assert not s["ok"] and s["relevant_above"] == 7


def test_cost_sums_distinct_models_plus_one_context_and_tiers():
    dense = {"granite": {"gb": 1.0, "query_median_s": 0.01}, "bge-m3": {"gb": 2.0, "query_median_s": 0.02},
             "qwen3-8b-bf16": {"gb": 16.0, "query_median_s": 0.05}}
    rr = {"gte-rr": {"gb": 1.5, "median_s": {"10": 0.1, "20": 0.2, "50": 0.5}}}
    assert gpu.cuda_cost(("bm25", "bge-m3", "m3-sparse", "m3-colbert"), dense) == (2.5, 0.02)  # one model
    assert gpu.cuda_cost(("bm25", "granite", "bge-m3"), dense, "gte-rr", 20, rr) == (5.0, 0.23)
    assert gpu.cuda_cost(("bm25", "qwen3-4b"), dense) is None  # GGUF: no tier
    assert gpu.cuda_cost(("bm25", "harrier"), dense) is None  # not measured
    assert gpu.cuda_cost(("bm25", "granite"), dense, "gte-rr", 50, {"gte-rr": {"error": "x"}}) is None
    assert gpu.cuda_cost(("bm25", "granite"), {"granite": {"gb": None, "query_median_s": 0.1}}) is None  # CPU dry run
    assert gpu.in_tier("T24", (6.0, 0.4)) and not gpu.in_tier("T24", (6.01, 0.1))
    assert not gpu.in_tier("T48", gpu.cuda_cost(("bm25", "qwen3-8b-bf16"), dense))  # 16.5 GB > 16
    assert not gpu.in_tier("T48", None)


def test_first_stage_configs_follow_dense2_item4():
    fs = gpu.first_stage(("granite", "bge-m3", "m3-sparse", "m3-colbert"))
    assert len(fs) == 4 + 6 + 1
    assert all(ls[0] == "bm25" for ls in fs.values())
    assert "bm25(B2-adopted)+bge-m3+m3-sparse+m3-colbert" in fs


def test_eligible_lanes_drop_lanes_in_no_tier(monkeypatch):
    monkeypatch.setattr(gpu, "lanes_all", lambda: ("granite", "harrier", "qwen3-4b", "qwen3-8b-bf16"))
    dense = {"granite": {"gb": 1.0, "query_median_s": 0.01}, "harrier": {"gb": 2.0, "query_median_s": 0.02},
             "qwen3-8b-bf16": {"gb": 17.0, "query_median_s": 0.05}}
    assert gpu.eligible_lanes(dense, {}) == ["granite", "harrier"]
    live = {"granite": {"need_gb": 2.3, "query_median_s": 0.1}}
    assert gpu.eligible_lanes({}, live) == ["granite"]  # TIGPU / TCPU only


def test_budget_drops_models_that_do_not_fit_and_tries_later_ones():
    order = ["a", "b", "c", "d"]
    n = {"a": 3600, "b": 3600 * 10, "c": 3600, "d": 3600}
    spp = {"a": 1.0, "b": 1.0, "c": 2.0}  # d has no measurement
    plan = gpu.plan_models(order, n, spp, 3.5)
    assert plan == {"a": 1.0, "b": None, "c": 2.0, "d": None}


def test_s3_skips_a_suspect_model_and_marks_unfinished(tmp_path, monkeypatch):
    chunks = retrieve.load_chunks()[:3]
    docs = [retrieve.prefix_text(c, c["text"]) for c in chunks]
    monkeypatch.setattr(gpu, "GPU_OUT", tmp_path / "gpu")
    monkeypatch.setattr(gpu, "OUT", tmp_path / "out")
    monkeypatch.setattr(gpu, "QUERIES", tmp_path / "q.json")
    monkeypatch.setattr(gpu, "PAIRS", tmp_path / "p.json")
    monkeypatch.setattr(gpu.retrieve, "load_chunks", lambda: chunks)
    monkeypatch.setattr(gpu, "RR_ORDER", ("gte-rr", "bge-rr-m3"))
    (tmp_path / "q.json").write_text(json.dumps(["q1"]))
    keys = [[embed.key("query", "q1"), embed.key("document", d)] for d in docs]
    monkeypatch.setattr(gpu, "PAIRS_EXTRA", tmp_path / "px.json")
    (tmp_path / "p.json").write_text(json.dumps({"pairs": keys[:2], "ceiling": keys[:1]}))
    (tmp_path / "px.json").write_text(json.dumps({"lanes": ["x"], "pairs": keys[2:]}))  # TMAX extra pairs join the list
    (tmp_path / "out").mkdir()
    (tmp_path / "out" / "s2.json").write_text(json.dumps({"rerank": {
        "gte-rr": {"smoke": {"ok": True}, "s_per_pair": 0.001},
        "bge-rr-m3": {"smoke": {"ok": False}, "s_per_pair": 0.001}}}))
    good = lambda pairs: [(float(len(d)) if q != "x" else 0.0, False) for q, d in pairs]  # noqa: E731
    monkeypatch.setattr(gpu, "scorer", lambda name, device: lambda pairs: [
        (1.0 if i % 2 == 0 else 0.0, False) for i in range(len(pairs))] if len(pairs) == 16 else good(pairs))
    res = gpu.s3("cpu", 1.0, None)
    assert res["models"]["gte-rr"]["run"] == "run" and res["models"]["gte-rr"]["scored"] == 2
    assert res["models"]["bge-rr-m3"]["run"].startswith("not run: pipeline suspect")
    assert not (embed.RR_OUT / "x").exists()
    assert len(gpu.load_gpu_scores("gte-rr", chunks)) == 3
    assert res["models_extra"]["gte-rr"]["run"] == "run" and res["models_extra"]["gte-rr"]["pairs"] == 1
    assert res["models"]["gte-rr"]["pairs"] == 2  # pairs.json status apart from the extra pairs
    res = gpu.s3("cpu", 1.0, 0.0)  # deadline passed: a complete store stays `run`
    assert res["models"]["gte-rr"]["run"] == "run"
    (tmp_path / "px.json").write_text(json.dumps({"lanes": ["x"], "pairs": [[embed.key("query", "q1"), "new"]]}))
    res = gpu.s3("cpu", 1.0, 0.0)  # an unfinished extra run leaves the pairs.json status alone
    assert res["models"]["gte-rr"]["run"] == "run" and res["models_extra"]["gte-rr"]["run"].startswith("not run")


def _vec(eh6, c6=None, n=40):
    import numpy as np
    v = np.zeros((len(gpu.METRICS), n))
    v[gpu.METRICS.index("EH6")] = eh6
    v[gpu.METRICS.index("EMRR")] = eh6
    v[gpu.METRICS.index("C6")] = c6 if c6 is not None else 0.0
    return v


def test_selection_cascade_guards_cap_and_tiebreaks():
    import numpy as np
    n = 40
    base = [1.0] * 30 + [0.0] * 10
    good = [1.0] * 38 + [0.0] * 2
    dirty = _vec(good, [1.0] * n)  # best EH6 but contamination far above base: fails the guard
    vec = {"base": _vec(base), "dirty": dirty, "good": _vec(good), "good2": _vec(good), "weak": _vec([0.0] * n)}
    info = {c: {"EH6": float(np.mean(vec[c][1])), "EMRR": float(np.mean(vec[c][5])), "n_models": 2, "params": 1e9, "s": 0.1}
            for c in vec}
    info["dirty"]["EH6"] += 0.01  # ordered first
    info["good2"]["params"] = 5e8  # same scores, fewer parameters: before "good"
    en = np.zeros(n, bool)
    sel = gpu.select_tier(list(vec), info, vec, "base", en)
    assert sel["order"][:3] == ["dirty", "good2", "good"]
    assert not sel["guards"]["dirty"]["pass"] and sel["verdict"] == "good2"
    assert "good" in sel["tie_group"] and sel["guards"]["good2"]["english_applied"] is False
    en[:10] = True  # English slice where the config loses every question
    vec["eng"] = _vec([0.0] * 10 + [1.0] * 30)
    info["eng"] = {**info["good2"], "EH6": 2.0}
    sel = gpu.select_tier(["eng", "good2"], info, vec, "base", en)
    assert sel["order"][0] == "eng" and not sel["guards"]["eng"]["pass"] and sel["verdict"] == "good2"
    many = {f"c{i:02d}": _vec(good, [1.0] * n) for i in range(25)}
    vec |= many
    info |= {c: {**info["good"], "EH6": 1.5} for c in many}
    sel = gpu.select_tier([*many, "good2"], info, vec, "base", np.zeros(n, bool))
    assert len(sel["order"]) == 20 and sel["verdict"] is None and "no eligible config" in sel["reason"]
    assert gpu.select_tier([], info, vec, "base", en)["reason"] == "empty pool"


def test_paired_counts_and_interval():
    r = gpu.paired([1, 1, 0, 1], [0, 1, 0, 0])
    assert (r["better"], r["worse"], r["same"], r["n"]) == (2, 0, 2, 4) and r["interval"][0] >= 0
    assert gpu.paired([float("nan")], [1.0])["interval"] is None


def test_optimism_on_a_toy_matrix():
    import numpy as np
    flat = gpu.optimism(np.ones((3, 50)))
    assert flat["mean_drop"] == 0 and flat["resamples"] > 150
    noisy = gpu.optimism(np.random.default_rng(1).integers(0, 2, size=(30, 60)))
    assert noisy["mean_drop"] > 0  # choosing the in-bag best overstates it


def test_target_label():
    assert gpu.target_label(0.98, 0.01) == "met" and gpu.target_label(0.975, 0.0) == "minimum met"
    assert gpu.target_label(0.99, 0.02) == "not met" and gpu.target_label(None, None) == "not scored"


def test_seal_cats_hide_small_groups():
    out = gpu.seal_cats({"a": {"n": 8, "EH6": 1.0}, "b": {"n": 7, "EH6": 0.5}})
    assert out["a"]["EH6"] == 1.0 and out["b"] == {"n": 7, "reported": False}


def test_usable_models_exclude_partly_scored_and_ceiling():
    st = {m: "run" for m in gpu.RR_ORDER} | {"mxbai-rr-large": "not run: stopped at 10/20 (budget)"}
    u = gpu.usable_models(st)
    assert "mxbai-rr-large" not in u and gpu.CEILING not in u and "gte-rr" in u
    sx = {"gte-rr": "run", "bge-rr-m3": "not run: stopped at 5/9 (budget)", gpu.CEILING: "run"}
    ux = gpu.usable_extra(sx, u, ceiling_full=False)
    assert ux == ["gte-rr"] and gpu.usable_extra(sx, u, ceiling_full=True) == ["gte-rr", gpu.CEILING]
    main, extra = {"granite", "qwen3"}, {"qwen3-8b-bf16"}
    ux = gpu.usable_extra(sx, u, ceiling_full=True)
    assert gpu.rr_models(("bm25", "granite"), main, extra, u, ux) == u + [gpu.CEILING]  # T48 / T24 keep every S3 model
    assert gpu.rr_models(("bm25", "granite", "qwen3-8b-bf16"), main, extra, u, ux) == ux
    assert gpu.rr_models(("bm25", "qwen3-8b-bf16"), main, set(), u, ux) == []  # extra run missing: no rerank, no stop


def test_tmax_has_no_limit_and_does_not_set_the_pair_list(monkeypatch):
    dense = {"granite": {"gb": 1.0, "query_median_s": 0.01}, "qwen3-8b-bf16": {"gb": 21.6, "query_median_s": 0.04}}
    rmeas = {gpu.CEILING: {"gb": 24.1, "median_s": {"50": 3.6}}}
    gb, s, why = gpu.tier_cost("TMAX", ("bm25", "qwen3-8b-bf16"), (gpu.CEILING, "rr", 50), dense, rmeas, {}, {})
    assert why is None and gb == 46.2 and s == 3.64
    assert gpu.tier_cost("T48", ("bm25", "qwen3-8b-bf16"), None, dense, rmeas, {}, {})[2].startswith("22.1 GB")
    monkeypatch.setattr(gpu, "lanes_all", lambda: ("granite", "qwen3-8b-bf16"))
    assert gpu.eligible_lanes(dense, {}) == ["granite"]  # pairs.json stays S3's list; TMAX lanes go to PAIRS_EXTRA


def test_fast_scorer_matches_stored_scorer_and_refuses_missing():
    chunks = retrieve.load_chunks()[:4]
    dkey = {c["chunk_id"]: embed.key("document", retrieve.prefix_text(c, c["text"])) for c in chunks}
    store = {retrieve.pair_key("q", retrieve.prefix_text(c, c["text"])): (float(i), False) for i, c in enumerate(chunks[:3])}
    assert gpu.fast_scorer(store, dkey)("q", chunks[:3]) == retrieve.stored_scorer(store)("q", chunks[:3])
    with pytest.raises(retrieve.NotScored):
        gpu.fast_scorer(store, dkey)("q", chunks)


def test_tigpu_and_tcpu_tier_rules():
    live = {"granite": {"need_gb": 2.3, "query_median_s": 0.1}, "qwen3": {"need_gb": 1.9, "query_median_s": 0.2}}
    lrr = {"median_s": {"10": 1.0, "20": 2.0, "50": 5.5}, "combined_gb": {"bm25(B2-adopted)+granite": 3.2}}
    ls = ("bm25", "granite")
    assert gpu.tier_cost("TIGPU", ls, (gpu.OV, "rr", 10), {}, {}, live, lrr)[2] is None
    assert "N 50" in gpu.tier_cost("TIGPU", ls, (gpu.OV, "rr", 50), {}, {}, live, lrr)[2]
    assert gpu.tier_cost("TIGPU", ("bm25", "qwen3"), (gpu.OV, "rr", 10), {}, {}, live, lrr)[2] == "combined peak not measured"
    assert gpu.tier_cost("TCPU", ls, None, {}, {}, live, lrr)[2] is None
    assert gpu.tier_cost("TCPU", ls, (gpu.OV, "rr", 10), {}, {}, live, lrr)[2] == "no reranker in TCPU"
    assert gpu.tier_cost("T48", ls, (gpu.OV, "rr", 10), {}, {}, live, lrr)[2].startswith("OpenVINO")


def test_sealed_store_refused_without_committed_freeze(tmp_path, monkeypatch):
    import subprocess
    monkeypatch.setattr(gpu, "ROOT", tmp_path)
    f = tmp_path / "GPU1_freeze.json"
    assert not gpu.freeze_committed(f)
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    f.write_text("{}")
    assert not gpu.freeze_committed(f)  # untracked
    subprocess.run(["git", "add", f.name], cwd=tmp_path, check=True)
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "f"], cwd=tmp_path, check=True)
    assert gpu.freeze_committed(f)
    f.write_text('{"x": 1}')
    assert not gpu.freeze_committed(f)  # changed after the commit
    monkeypatch.setattr(gpu.benchmark, "GPU1_FREEZE", tmp_path / "missing.json")
    with pytest.raises(SystemExit):
        gpu.load_sealed_scores("gte-rr", [])


def test_q_metrics_evidence_hit_beyond_benchmark_ks():
    assert gpu.benchmark.KS == (1, 3, 6)
    c = {"doc_id": "d", "section_index": 0, "text": "the evidence here", "chunk_id": "x"}
    other = {"doc_id": "e", "section_index": 0, "text": "nothing", "chunk_id": "y"}
    q = {"relevant": [{"doc_id": "d", "section_index": 0, "evidence": "evidence"}], "forbidden_products": [],
         "forbidden_doc_ids": ["e"]}
    hits = [(1.0, other)] * 7 + [(0.5, c)]
    m = dict(zip(gpu.METRICS, gpu.q_metrics(q, hits, hits)))
    assert (m["EH6"], m["EH8"], m["EH12"], m["EMRR"], m["R50"]) == (0.0, 1.0, 1.0, 0.0, 1.0)
    assert m["C6"] == 1.0


def test_dense_maxlen_respects_a_model_limit():
    assert gpu.dense_maxlen("e5-large-i") == 512 and gpu.dense_maxlen("granite") == 2048
    assert gpu.dense_maxlen("qwen3-8b-bf16") == 2048


def test_half_written_line_is_dropped_and_reader_tolerates_it(tmp_path, monkeypatch):
    chunks = retrieve.load_chunks()[:2]
    monkeypatch.setattr(gpu, "GPU_OUT", tmp_path)
    d = gpu.gpu_dir("gte-rr")
    gpu.save_meta(d, gpu.store_meta(d, gpu.rr_gpu_settings("gte-rr"), chunks))
    gpu.gpu_append(d, [("a", 1.0, False)])
    with (d / "scores.jsonl").open("a") as f:
        f.write('{"k": "b", "s"')
    assert gpu.load_gpu_scores("gte-rr", chunks) == {"a": (1.0, False)}
    gpu._repair(d / "scores.jsonl")
    gpu.gpu_append(d, [("c", 2.0, True)])
    assert gpu.load_gpu_scores("gte-rr", chunks) == {"a": (1.0, False), "c": (2.0, True)}


def test_s3_model_error_is_reported_and_next_model_runs(tmp_path, monkeypatch):
    chunks = retrieve.load_chunks()[:2]
    docs = [retrieve.prefix_text(c, c["text"]) for c in chunks]
    for k, v in (("GPU_OUT", tmp_path / "gpu"), ("OUT", tmp_path / "out"), ("QUERIES", tmp_path / "q.json"),
                 ("PAIRS", tmp_path / "p.json"), ("PAIRS_EXTRA", tmp_path / "px.json"),
                 ("RR_ORDER", ("gte-rr", "bge-rr-m3"))):
        monkeypatch.setattr(gpu, k, v)
    monkeypatch.setattr(gpu.retrieve, "load_chunks", lambda: chunks)
    (tmp_path / "q.json").write_text(json.dumps(["q1"]))
    keys = [[embed.key("query", "q1"), embed.key("document", d)] for d in docs]
    (tmp_path / "p.json").write_text(json.dumps({"pairs": keys, "ceiling": []}))
    (tmp_path / "out").mkdir()
    ok = {"smoke": {"ok": True}, "s_per_pair": 0.001}
    (tmp_path / "out" / "s2.json").write_text(json.dumps({"rerank": {"gte-rr": ok, "bge-rr-m3": ok}}))

    def scorer(name, device):
        if name == "gte-rr":
            raise RuntimeError("CUDA out of memory")
        return lambda pairs: [(1.0 if i % 2 == 0 else 0.0, False) for i in range(len(pairs))]
    monkeypatch.setattr(gpu, "scorer", scorer)
    res = gpu.s3("cpu", 1.0, None)
    assert res["models"]["gte-rr"]["run"].startswith("not run: error RuntimeError")
    assert res["models"]["bge-rr-m3"]["run"] == "run"
    start = res["start"]
    assert gpu.s3("cpu", 1.0, None)["start"] == start  # the budget clock survives a restart


def test_gpu1_leaves_the_answer_path_alone():
    import inspect
    src = inspect.getsource(gpu)
    assert retrieve.DEFAULT_RERANK == ("gte-rr", "rr", 10) and retrieve.DEFAULT_DENSE == "granite"
    assert "Gate_fit" not in src and "DEFAULT =" not in src and "DEFAULT_RERANK =" not in src
    assert "RR_OUT /" not in src.split("def tier_cost")[0].split("def gpu_dir")[1]  # CUDA code never builds index/rerank paths


def test_parse_config_reads_every_frozen_name():
    tiers = json.loads(gpu.benchmark.GPU1_FREEZE.read_text("utf-8"))["tiers"]
    for name in gpu.frozen_names(tiers):
        ls, rr = gpu.parse_config(name)
        assert ls[0] == "bm25" and (rr is None or (rr[1] in retrieve.RR_MODES and rr[2] in retrieve.RERANK_N))
        assert retrieve._cname(ls) + (f"+{rr[0]}:{rr[1]}-{rr[2]}" if rr else "") == name


def test_s4_writes_only_the_sealed_store_and_checks_one_process(tmp_path, monkeypatch):
    chunks = retrieve.load_chunks()[:3]
    docs = [retrieve.prefix_text(c, c["text"]) for c in chunks]
    for k, v in (("GPU_OUT", tmp_path / "gpu"), ("GPU_SEALED", tmp_path / "sealed"), ("OUT", tmp_path / "out"),
                 ("QUERIES", tmp_path / "q.json"), ("S4_QUERIES", tmp_path / "q4.json"), ("S4_PAIRS", tmp_path / "p4.json"),
                 ("TIMING", tmp_path / "t.json")):
        monkeypatch.setattr(gpu, k, v)
    monkeypatch.setattr(gpu.retrieve, "load_chunks", lambda: chunks)
    (tmp_path / "q.json").write_text(json.dumps(["dev q"]))
    (tmp_path / "q4.json").write_text(json.dumps(["v4 q"]))
    keys = [[embed.key("query", "v4 q"), embed.key("document", d)] for d in docs]
    t48 = "bm25(B2-adopted)+bge-m3+m3-colbert+mxbai-rr-large:rr-50"
    (tmp_path / "p4.json").write_text(json.dumps({"pairs": {"gte-rr": keys}, "one_process": {"T48": t48}}))
    (tmp_path / "t.json").write_text(json.dumps([[embed.key("query", "dev q"), [embed.key("document", d) for d in docs]]]))
    (tmp_path / "out").mkdir()
    ok = {"smoke": {"ok": True}, "s_per_pair": 0.001}
    (tmp_path / "out" / "s2.json").write_text(json.dumps({"rerank": {"gte-rr": ok, "mxbai-rr-large": ok | {"gb": 9.0, "median_s": {"50": 0.8}}},
                                                          "dense": {"bge-m3": {"gb": 2.6, "query_median_s": 0.01}}}))
    seen = []

    class Enc:
        def encode_document(self, *a, **k):
            pass

        def encode_query(self, q, **k):
            seen.append(("dense", q[0]))
    monkeypatch.setattr(gpu, "dense_model", lambda name, device: Enc())
    monkeypatch.setattr(gpu, "scorer", lambda name, device: lambda pairs: [(1.0 if i % 2 == 0 else 0.0, False) for i in range(len(pairs))])
    res = gpu.s4("cpu", None)
    assert res["models"]["gte-rr"]["run"] == "run" and res["models"]["gte-rr"]["scored"] == 3
    assert (tmp_path / "sealed" / "gte-rr" / "scores.jsonl").exists() and not (tmp_path / "gpu").exists()
    op = res["one_process"]["T48"]
    assert op["config"] == t48 and op["n"] == 1 and op["sum_estimate"] == (12.1, 0.81) and op["limit"] == gpu.CUDA_TIERS["T48"]
    assert ("dense", "dev q") in seen


def test_v4_labels_are_checked_before_any_metric(monkeypatch):
    q = {"id": "ho5-001", "question": "x", "category": "protocol_howto", "notes": "lang:en", "answerability": "answerable",
         "relevant": [{"doc_id": "canopen", "section_index": 1, "evidence": "e"}]}
    assert gpu.v4_doc(q) == "canopen" and gpu.v4_doc(q | {"category": "cross_product_disambiguation"}) == "cross"
    monkeypatch.setattr(gpu, "frozen", lambda path=None: {"T48": {"base": "bm25(B2-adopted)+granite"}})
    monkeypatch.setattr(gpu, "v4_questions", lambda: [q])
    monkeypatch.setattr(gpu, "lane_obj", lambda *a: (_ for _ in ()).throw(AssertionError("no retrieval before the check")))
    with pytest.raises(SystemExit, match="do not match the Benchmark-5 Result"):
        gpu.run_v4()


def test_run_v4_aggregates_seal_split_and_finding(tmp_path, monkeypatch):
    chunks = retrieve.load_chunks()
    can = [c for c in chunks if c["doc_id"] == "canopen"][:2]
    sec = lambda c: retrieve.benchmark.section_of(c)  # noqa: E731
    rel = lambda c: {"doc_id": sec(c)[0], "section_index": sec(c)[1], "evidence": c["text"][:20]}  # noqa: E731
    qs = [{"id": f"t{i}", "question": f"q{i}", "category": "protocol_howto", "notes": f"lang:{'en' if i < 3 else 'zh'}",
           "answerability": "answerable", "forbidden_products": [], "forbidden_doc_ids": [],
           "relevant": [rel(can[0])] + ([rel(can[1])] if i == 0 else [])} for i in range(10)]
    monkeypatch.setattr(gpu, "V4_EXPECT", {"n": 10, "lang": {"en": 3, "zh": 7}, "doc": {"canopen": 10}, "devsec": 1, "canopen_devsec": 1})
    monkeypatch.setattr(gpu, "secs_of", lambda files, only_answerable=False: {sec(can[1])} if gpu.benchmark.BENCH_V2 in files else set())
    base, sel = "bm25(B2-adopted)+granite", "bm25(B2-adopted)+bge-m3"
    monkeypatch.setattr(gpu, "frozen", lambda path=None: {"T48": {"base": base, "verdict": sel, "recommendation": sel}})
    monkeypatch.setattr(gpu, "v4_questions", lambda: qs)
    monkeypatch.setattr(gpu, "GPU1_V4", tmp_path / "v4.json")

    class Lane:  # granite finds the evidence at rank 1 for every question; bge-m3 never does
        last_route = None

        def __init__(self, good):
            self.good = good

        def search(self, q, k=6):
            if self.good is None:  # bm25 returns nothing, so the dense lane decides the order
                return []
            other = [c for c in chunks if c["doc_id"] != "canopen"][:k]
            return [(1.0 / (i + 1), c) for i, c in enumerate(([can[0]] if self.good else []) + other)][:k]
    monkeypatch.setattr(gpu, "lane_obj", lambda m, *a: Lane(None if m == "bm25" else m == "granite"))
    res = gpu.run_v4()
    b, v = res["configs"][base], res["configs"][sel]
    assert b["pooled"]["EH6"] == 1.0 and v["pooled"]["EH6"] == 0.0 and v["pooled"]["n"] == 10
    assert b["by_language"] == {"en": {"n": 3, "reported": False}, "zh": {"n": 7, "reported": False}}
    assert b["by_document"]["canopen"]["n"] == 10 and b["by_document"]["not_canopen"] == {"n": 0, "reported": False}
    assert b["fresh_only_EH6"]["pooled"] == 1.0  # t0 keeps only its fresh section, which granite still finds
    t = res["tiers"]["T48"]
    assert t["verdict"]["finding"] is True and t["verdict"]["vs_base_EH6"]["worse"] == 10
    assert res["item3_share"]["devsec_v2dev_endev"] == 0.1 and "t0" not in (tmp_path / "v4.json").read_text()
