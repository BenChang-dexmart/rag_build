"""LLM-1 host side: requests mode with a stub backend, output format, resume, estimate, pack refusals (no model loads)."""
import json
import subprocess
import tarfile
from pathlib import Path

import pytest

import llm1_host as h

ROOT = Path(__file__).resolve().parent


IDS = {"dev one": "d1", "dev two": "d2"}


def req(q, model="qwen3-14b", kind="id"):
    return {"key": f"{model}|{IDS.get(q, 'x-' + q)}|{kind}|r1", "model": model, "messages": [{"role": "user", "content": f"Q: {q}"}],
            "schema": {"type": "object"}, "max_tokens": 32}


def stub(calls):
    def gen(b):
        calls.append(len(b))
        return [(json.dumps({"status": "none"}), 10 + i, 3) for i, _ in enumerate(b)]
    return gen


def test_requests_output_format_and_resume(tmp_path):
    reqs = [req(f"q{i}") for i in range(5)]
    out, calls = tmp_path / "qwen3-14b.jsonl", []
    st = h.run_requests(reqs, stub(calls), out, batch=2)
    assert st == {"requests": 5, "stored_before": 0, "run": 5, "left": 0, "status": "run"} and calls == [2, 2, 1]
    rows = [json.loads(x) for x in out.read_text().splitlines()]
    assert [r["key"] for r in rows] == [r["key"] for r in reqs]
    assert all(set(r) == {"key", "text", "tokens_in", "tokens_out", "seconds"} for r in rows)
    with out.open("a") as f:
        f.write('{"key": "half')  # a half line after a stop is dropped; every key is stored, so nothing runs
    assert h.run_requests(reqs, stub(calls), out)["run"] == 0 and len(out.read_text().splitlines()) == 5


def test_rerun_keys_run_like_any_other(tmp_path):
    """id-rerun / ans-rerun keys repeat an earlier prompt on purpose: resume-by-key never treats them as done."""
    first = req("dev one")
    rerun = first | {"key": first["key"].replace("|id|", "|id-rerun|")}
    p = tmp_path / "r.jsonl"
    p.write_text(json.dumps(first) + "\n" + json.dumps(rerun) + "\n")
    reqs, out, calls = h.load_requests(p), tmp_path / "m.jsonl", []
    h.run_requests(reqs[:1], stub(calls), out)
    assert h.run_requests(reqs, stub(calls), out)["run"] == 1 and calls == [1, 1]
    assert [json.loads(x)["key"] for x in out.read_text().splitlines()] == [first["key"], rerun["key"]]


def test_telemetry_off():
    import os
    assert all(os.environ[k] == "1" for k in ("VLLM_NO_USAGE_STATS", "DO_NOT_TRACK", "HF_HUB_DISABLE_TELEMETRY"))
    assert "VLLM_NO_USAGE_STATS=1 DO_NOT_TRACK=1 HF_HUB_DISABLE_TELEMETRY=1" in (ROOT / "archive/LLM-1/gpu_llm1.sh").read_text()


def test_runtime_meta_hub_failure_keeps_pinned_revision(monkeypatch):
    import sys
    from types import SimpleNamespace

    class OfflineModeIsEnabled(Exception):
        pass

    class HfApi:
        def model_info(self, *args, **kwargs):
            raise OfflineModeIsEnabled("offline")

    for name, module in {
        "torch": SimpleNamespace(__version__="stub", version=SimpleNamespace(cuda="stub")),
        "transformers": SimpleNamespace(__version__="stub"),
        "vllm": SimpleNamespace(__version__="stub"),
        "huggingface_hub": SimpleNamespace(HfApi=HfApi),
    }.items():
        monkeypatch.setitem(sys.modules, name, module)
    monkeypatch.setattr(h.subprocess, "run", lambda *args, **kwargs: SimpleNamespace(stdout="stub"))
    llm = SimpleNamespace(get_tokenizer=lambda: SimpleNamespace(chat_template="template"))
    meta = h.runtime_meta("qwen3-14b", llm, 0.9, 4096, 1)
    assert meta["revision"] == h.MODELS["qwen3-14b"]["revision"]
    assert meta["file_sha256"] == {}
    assert meta["hub_check"] == "skipped: OfflineModeIsEnabled"
    assert meta["chat_template_sha256"] == h.sha(b"template")


def test_requests_deadline_stops_and_resumes(tmp_path):
    reqs, out = [req(f"q{i}") for i in range(3)], tmp_path / "m.jsonl"
    assert h.run_requests(reqs, stub([]), out, end=0)["status"].startswith("not run")
    h.run_requests(reqs[:1], stub([]), out)
    assert h.run_requests(reqs, stub([]), out)["stored_before"] == 1


def test_load_requests_refuses_duplicates_and_unknown_models(tmp_path):
    p = tmp_path / "r.jsonl"
    p.write_text("\n".join(json.dumps(r) for r in (req("a"), req("a"))))
    with pytest.raises(SystemExit, match="duplicate"):
        h.load_requests(p)
    p.write_text(json.dumps(req("a", model="gpt-x")))
    with pytest.raises(SystemExit, match="unknown"):
        h.load_requests(p)
    p.write_text("\n".join(json.dumps(r) for r in (req("a"), req("a", model="gemma4-26b-moe"))))
    assert len(h.load_requests(p)) == 2  # the same key for another model is fine


def test_estimate_upper_bound(tmp_path, monkeypatch):
    p = tmp_path / "r.jsonl"
    p.write_text(json.dumps(req("問題")) + "\n")
    monkeypatch.setattr(h, "RR_PAIRS", tmp_path / "none.json")
    e = h.estimate((p,))["qwen3-14b"]
    content = json.dumps("Q: 問題", ensure_ascii=False).encode()
    assert e["requests"] == 1 and e["tokens_in_max"] == len(content) + 16 and e["tokens_out_max"] == 32


def test_estimate_bounds_from_id_requests(tmp_path, monkeypatch):
    import retrieve
    p = tmp_path / "id.jsonl"
    p.write_text("\n".join(json.dumps(req("dev one", model=m)) for m in ("qwen3-14b", "gemma4-26b-moe")) + "\n")
    monkeypatch.setattr(h, "ID_REQ", p)
    monkeypatch.setattr(h, "RR_PAIRS", tmp_path / "none.json")
    monkeypatch.setattr(h, "dev_questions", lambda: {"d1": {"question": "dev one"}})
    b = h.estimate((p,))["bounds"]
    big = sum(sorted((len(retrieve.prefix_text(c, c["text"]).encode()) for c in retrieve.load_chunks()), reverse=True)[:6])
    assert b["rerank_pairs_max"] == 50 and b["llm_ans"]["qwen3-14b"]["tokens_in_max"] == len(b"dev one") + big + 3000


def test_pct_nearest_rank():
    v = list(range(1, 101))
    assert h.pct(v, 50) == 50 and h.pct(v, 95) == 95 and h.pct([], 95) is None


DEV = {i: q for q, i in IDS.items()}


def files_of(**kw):
    return {k: (v if isinstance(v, bytes) else v.encode()) for k, v in kw.items()}


def test_pack_check_accepts_dev_only():
    jl = "\n".join(json.dumps(req(q)) for q in DEV.values())
    lat = json.dumps({"warmup": [{"id": "d1", "question": "dev one"}], "measure": [{"id": "d2", "question": "dev two"}]})
    f = {"gpu_job/llm1_id_requests.jsonl": jl.encode(), "gpu_job/llm1_lat.json": lat.encode(),
         "gpu_job/llm1_queries.json": json.dumps(["dev one"]).encode()}
    assert h.pack_check(["llm1_host.py", *f], f, DEV, {"sealed text"}) == []


@pytest.mark.parametrize("case", ["key", "text", "deny", "name", "lat", "queries"])
def test_pack_check_refuses(case):
    r = req("dev one")
    names, f = ["llm1_host.py"], {}
    if case == "key":  # a question that is not a dev question
        f["gpu_job/llm1_id_requests.jsonl"] = json.dumps(req("other question")).encode()
    elif case == "text":  # a dev key on a request that carries another question
        f["gpu_job/llm1_ans_requests.jsonl"] = json.dumps(r | {"messages": [{"role": "user", "content": "x"}]}).encode()
    elif case == "deny":  # a holdout text anywhere in a request
        f["gpu_job/llm1_ans_requests.jsonl"] = json.dumps(r | {"messages": r["messages"] + [{"role": "user", "content": "sealed text"}]}).encode()
    elif case == "name":
        names += ["eval/holdout_v5.jsonl", "index/gpu-sealed-v5/x/meta.json"]
    elif case == "lat":
        f["gpu_job/llm1_lat.json"] = json.dumps({"warmup": [], "measure": [{"id": "d9", "question": "not dev"}]}).encode()
    else:
        f["gpu_job/llm1_queries.json"] = json.dumps(["dev one", "not dev"]).encode()
    assert h.pack_check(names + list(f), f, DEV, {"sealed text"})


def test_cmd_pack_check_reads_the_tarball(tmp_path, monkeypatch):
    from retrieve import benchmark
    monkeypatch.setattr(h, "dev_questions", lambda: {"d1": {"question": "dev one"}})
    sealed = tmp_path / "sealed.jsonl"  # never the real holdout files in a test
    sealed.write_text(json.dumps({"question": "sealed text"}) + "\n")
    monkeypatch.setattr(benchmark, "HOLDOUT_V3", sealed)
    monkeypatch.setattr(benchmark, "HOLDOUT_V4", tmp_path / "absent.jsonl")
    src = tmp_path / "gpu_job"
    src.mkdir()
    (src / "llm1_id_requests.jsonl").write_text(json.dumps(req("not dev")) + "\n")
    tb = tmp_path / "j.tgz"
    with tarfile.open(tb, "w:gz") as tf:
        tf.add(src / "llm1_id_requests.jsonl", arcname="gpu_job/llm1_id_requests.jsonl")
    assert h.cmd_pack_check(tb) == 1
    (src / "llm1_id_requests.jsonl").write_text(json.dumps(req("dev one")) + "\n")
    with tarfile.open(tb, "w:gz") as tf:
        tf.add(src / "llm1_id_requests.jsonl", arcname="gpu_job/llm1_id_requests.jsonl")
    assert h.cmd_pack_check(tb) == 0


def test_keys_match_llm1():
    llm1 = pytest.importorskip("llm1")
    assert h.qid({"key": llm1.key("qwen3-14b", "d1", "id")}) == "d1" and set(llm1.MODELS) <= set(h.MODELS)  # HW-1 adds host-only 4-bit models


def test_shell_scripts_parse():
    for s in ("archive/LLM-1/gpu_llm1.sh", "gpu_pack.sh", "archive/HW-1/gpu_hw1.sh", "archive/MVP-3/gpu_mvp3.sh"):
        subprocess.run(["bash", "-n", str(ROOT / s)], check=True)


def test_latency_wiring_with_stubs(tmp_path, monkeypatch):
    """The live T48 path of latency mode on the CPU with stub models (bge-m3, reranker, LLM): lanes route alike, the
    Gate decides, LLM-ANS runs only on PASS, the result has every step. Nothing is loaded."""
    import hashlib
    import sys
    import types
    torch = pytest.importorskip("torch")
    import gpu
    from retrieve import benchmark

    def enc(text):
        g = torch.Generator().manual_seed(int(hashlib.sha256(text.encode()).hexdigest()[:8], 16))
        v = torch.nn.functional.normalize(torch.randn(5, 1024, generator=g), dim=-1)
        return v[0].tolist(), v[1:].half()
    calls = []
    monkeypatch.setattr(h, "vllm_backend", lambda *a: (None, lambda b: calls.append(b[0]["schema"]) or [("{}", 123, 2)]))
    monkeypatch.setattr(h, "m3_live", lambda device: enc)
    monkeypatch.setattr(h, "weights_gb", lambda name: 16.33)
    monkeypatch.setattr(gpu, "scorer", lambda name, device: lambda pairs: [(float(len(d) % 7), False) for _, d in pairs])
    monkeypatch.setattr(torch.cuda, "synchronize", lambda: None)
    monkeypatch.setattr(torch.cuda, "mem_get_info", lambda: (30 * 1024 ** 3, 48 * 1024 ** 3))
    monkeypatch.setattr(torch.cuda, "get_device_name", lambda: "stub")
    stub1 = types.SimpleNamespace(ID_SCHEMA={"id": 1}, ANS_SCHEMA={"ans": 1}, id_messages=lambda q: [{"role": "user", "content": q}],
                                  ans_messages=lambda q, cs: [{"role": "user", "content": q + "".join(c["text"] for c in cs)}],
                                  parse_id=lambda t: {}, parse_ans=lambda t: "answers", REV=1, prompt_sha=lambda: {"id_system.txt": "x"})
    monkeypatch.setitem(sys.modules, "llm1", stub1)
    qs = benchmark.load_jsonl(benchmark.BENCH_V2)[:6]
    lat = tmp_path / "lat.json"
    lat.write_text(json.dumps({"warmup": [],
                               "measure": [{"id": q["id"], "question": q["question"]} for q in qs[1:]]}))
    monkeypatch.setattr(h, "LAT", lat)
    monkeypatch.setattr(h, "OUT", tmp_path)
    res = h.latency("qwen3-14b", 0.68, 16384, ROOT / "eval" / "results" / "Gate_fit_T48.json", device="cpu")
    assert res["n"] == 5 and {"encode", "bm25", "dense", "colbert_lane", "first_stage_rerank", "total"} <= set(res["steps"])
    assert res["ans_policy"] == "all" and res["rev"] == 1 and res["prompt_sha"] == {"id_system.txt": "x"}
    assert calls.count({"ans": 1}) == 5 and calls.count({"id": 1}) == sum(r["llm_id"] for r in res["rows"])
    assert all(r["ans_tokens_in"] == 123 for r in res["rows"])  # every question with hits, whatever the Gate says
    mg = res["memory_gb"]
    assert mg["weights_gb"] == 16.33 and mg["pool_gb"] == round(0.68 * 48, 2) and mg["peak_gb"] == 18.0 and mg["fits_48"]
    assert (tmp_path / "llm1_lat_qwen3-14b.json").exists() and "question" not in json.dumps(res["rows"])


# ---------------------------------------------------------------- holdout_v6 phases (llm1-v6-*): toy texts only
V6Q = {"ho7-001": "toy v6 one", "ho7-002": "toy v6 two"}
PICK = {"model": "qwen3-14b", "reranker": "mxbai-rr-large"}


def v6req(i, model="qwen3-14b", step="id"):
    return {"key": f"{model}|{i}|{step}|r1", "model": model, "messages": [{"role": "user", "content": f"Q: {V6Q.get(i, 'dev one')}"}],
            "schema": {"type": "object"}, "max_tokens": 32}


def v6_files(qs=("toy v6 one",), pairs_q=("toy v6 one",), rr="mxbai-rr-large", ans=None):
    from retrieve import emb_key
    f = {"gpu_job/llm1_v6_queries.json": json.dumps(list(qs)).encode(),
         "gpu_job/llm1_v6_pairs.json": json.dumps({"pairs": {rr: [[emb_key("query", q), "c"] for q in pairs_q]}}).encode(),
         "gpu_job/llm1_v6_ans_requests.jsonl": "\n".join(json.dumps(r) for r in (ans or [v6req("ho7-001", step="ans")])).encode()}
    return f


def test_pack_check_v6_accepts_the_needed_v6_texts():
    f = v6_files()
    assert h.pack_check(["llm1_host.py", *f], f, V6Q, {"sealed text"}, PICK) == []
    f = {"gpu_job/llm1_v6_id_requests.jsonl": "\n".join(json.dumps(v6req(i)) for i in V6Q).encode()}
    assert h.pack_check(list(f), f, V6Q, {"sealed text"}, PICK) == []


@pytest.mark.parametrize("case", ["dev_text", "model", "step", "extra_text", "missing_text", "reranker", "dev_file", "deny", "name"])
def test_pack_check_v6_refuses(case):
    names, f = ["llm1_host.py"], v6_files()
    if case == "dev_text":  # a dev question in a v6 job
        f = v6_files(ans=[v6req("d1", step="ans")])
    elif case == "model":
        f = v6_files(ans=[v6req("ho7-001", model="gemma4-26b-moe", step="ans")])
    elif case == "step":  # a re-run step (not asked on the holdout) or an id request in the ans file
        f = v6_files(ans=[v6req("ho7-001", step="ans-rerun")])
    elif case == "extra_text":  # a v6 text the pairs do not need
        f = v6_files(qs=("toy v6 one", "toy v6 two"))
    elif case == "missing_text":
        f = v6_files(qs=(), pairs_q=("toy v6 one",))
    elif case == "reranker":
        f = v6_files(rr="qwen3-rr-8b")
    elif case == "dev_file":  # a dev request file in a v6 job
        f["gpu_job/llm1_id_requests.jsonl"] = json.dumps(req("dev one")).encode()
    elif case == "deny":
        f = v6_files(ans=[v6req("ho7-001", step="ans") | {"messages": [{"role": "user", "content": "toy v6 one sealed text"}]}])
    else:
        names += ["eval/holdout_v6.jsonl"]
    assert h.pack_check(names + list(f), f, V6Q, {"sealed text"}, PICK)


def test_pack_check_dev_phase_refuses_v6():
    f = {"gpu_job/llm1_v6_id_requests.jsonl": json.dumps(req("dev one")).encode()}
    assert h.pack_check(list(f), f, DEV, set())  # a v6 file name in a dev job
    f = {"gpu_job/llm1_queries.json": json.dumps(["dev one", "toy v6 one"]).encode()}
    assert h.pack_check(list(f), f, DEV, set())  # a holdout_v6 text is not in the dev allow-list


def test_cmd_pack_check_v6_needs_the_committed_freeze(tmp_path, monkeypatch):
    llm1 = pytest.importorskip("llm1")
    from retrieve import benchmark
    monkeypatch.setattr(benchmark, "HOLDOUT_V3", tmp_path / "absent3.jsonl")
    monkeypatch.setattr(benchmark, "HOLDOUT_V4", tmp_path / "absent4.jsonl")
    monkeypatch.setattr(llm1, "FREEZE", tmp_path / "LLM1_freeze.json")
    monkeypatch.setattr(llm1, "HOLDOUT_V6", tmp_path / "holdout_v6.jsonl")
    llm1.HOLDOUT_V6.write_text("".join(json.dumps({"id": i, "question": q}) + "\n" for i, q in V6Q.items()))
    src = tmp_path / "r.jsonl"
    src.write_text(json.dumps(v6req("ho7-001")) + "\n")
    tb = tmp_path / "j.tgz"
    with tarfile.open(tb, "w:gz") as tf:
        tf.add(src, arcname="gpu_job/llm1_v6_id_requests.jsonl")
    with pytest.raises(SystemExit, match="both parts"):
        h.cmd_pack_check(tb, "llm1-v6-id")
    assert h.cmd_pack_check(tb, "llm1-id") == 1  # a dev phase never takes a v6 job
    llm1.FREEZE.write_text(json.dumps({"part1": {}, "part2": {"pick": None}}))
    monkeypatch.setattr(llm1, "committed", lambda *p, **k: True)
    with pytest.raises(SystemExit, match="stays sealed"):
        h.cmd_pack_check(tb, "llm1-v6-id")
    llm1.FREEZE.write_text(json.dumps({"part1": {}, "part2": {"pick": "qwen3-14b"}}))
    assert h.cmd_pack_check(tb, "llm1-v6-id") == 0
    llm1.FREEZE.write_text(json.dumps({"part1": {}, "part2": {"pick": "gemma4-26b-moe"}}))
    assert h.cmd_pack_check(tb, "llm1-v6-id") == 1  # not the frozen pick


def test_v6_paths_match_llm1():
    llm1 = pytest.importorskip("llm1")
    assert (h.V6_QUERIES, h.V6_PAIRS, h.SEALED_V6, h.V6_ID, h.V6_ANS) == (llm1.V6["queries"], llm1.V6["pairs"], llm1.SEALED_V6,
                                                                       llm1.V6["id"], llm1.V6["ans"])
    assert llm1.V6["llm_back"].name == "llm1_out_v6" and llm1.V6["rr_back"].name == "llm1_gpu_v6"  # gpu_llm1.sh v6-* names
    s = (ROOT / "archive/LLM-1/gpu_llm1.sh").read_text()
    assert 'V=_v6; RR=index/gpu-sealed-v6' in s and 's,^$RR,gpu_job/llm1_gpu$V,' in s and '"gpu_job/llm1_out$V"' in s


def test_estimate_v6_guarded_with_bounds(tmp_path, monkeypatch):
    llm1 = pytest.importorskip("llm1")
    monkeypatch.setattr(llm1, "FREEZE", tmp_path / "LLM1_freeze.json")
    with pytest.raises(SystemExit, match="both parts"):
        h.estimate_v6()
    llm1.FREEZE.write_text(json.dumps({"part1": {}, "part2": {"pick": "qwen3-14b"}}))
    monkeypatch.setattr(llm1, "committed", lambda *p, **k: True)
    monkeypatch.setattr(llm1, "HOLDOUT_V6", tmp_path / "holdout_v6.jsonl")
    llm1.HOLDOUT_V6.write_text("".join(json.dumps({"id": i, "question": q}) + "\n" for i, q in V6Q.items()))
    monkeypatch.setattr(h, "OUT", tmp_path)
    (tmp_path / "s2.json").write_text(json.dumps({"rerank": {"mxbai-rr-large": {"s_per_pair": 0.01}}}))
    for k in ("V6_ID", "V6_ANS", "V6_PAIRS"):
        monkeypatch.setattr(h, k, tmp_path / f"absent_{k}")
    b = h.estimate_v6()["bounds"]
    assert b["rerank_pairs_max"] == 2 * 100 and b["llm_ans"]["qwen3-14b"]["requests"] == 2


def test_hw1_tier_util():
    # HW-1: pool = card GiB - driver - retrieval; a 48 GB tier on the 44.39 GiB L40S is capped at the device
    assert h.tier_util(48, 44.39) == round((44.39 - 9.5) / 44.39, 4)
    assert round(h.tier_util(24, 44.39) * 44.39, 1) == 12.9
    assert all(h.tier_util(a, 44.39) < h.tier_util(b, 44.39) for a, b in zip(h.TIERS, h.TIERS[1:]))
