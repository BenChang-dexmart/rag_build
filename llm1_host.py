"""LLM-1 (MILESTONES): the GPU-host side. Prompts, routing and scoring live in llm1.py (local).

Host (.venv-llm, vLLM; see gpu_llm1.sh):
  python llm1_host.py models <requests.jsonl>                       model names in the file, in MODELS order
  python llm1_host.py requests --file <requests.jsonl> --model <m>  every request of one model -> gpu_job/llm1_out/<m>.jsonl
                                    [--out-dir gpu_job/llm1_out_v6]  holdout_v6 session (gpu_llm1.sh v6-id / v6-ans)
  python llm1_host.py requests ... --tier 24 --bench 20               HW-1: vLLM pool of a 24 GB card, then latency sample
  python llm1_host.py latency --model <m>                           item 8: one process, live T48 path + LLM -> out/llm1_lat_<m>.json
Host (.venv-gpu):
  python llm1_host.py rerank --deadline <iso>                       gpu_job/llm1_pairs.json scored by gpu.py (as S5a)
  python llm1_host.py rerank --v6 --deadline <iso>                  gpu_job/llm1_v6_pairs.json into index/gpu-sealed-v6/ (as S5b)
Local:
  python3 llm1_host.py estimate [--v6]                              item 11: requests, token upper bound, hours, download
  python3 llm1_host.py lat-file <ids.json>                          {"warmup": [ids], "measure": [ids]} -> gpu_job/llm1_lat.json
  python3 llm1_host.py pack-check <phase> <tarball>                 gpu_pack.sh: refuse anything but dev texts (llm1-v6-*:
                                                                    exactly the holdout_v6 texts the job needs, after the freeze)

Request line: {"key", "model", "messages", "schema", "max_tokens"}; key "<model>|<dev qid>|<step>|r<rev>" (llm1.key).
Output line: {"key", "text", "tokens_in", "tokens_out", "seconds"}. Prints counts only, never question text.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import re
import subprocess
import sys
import time
from pathlib import Path

NO_TELEMETRY = {"VLLM_NO_USAGE_STATS": "1", "DO_NOT_TRACK": "1", "HF_HUB_DISABLE_TELEMETRY": "1"}
os.environ.update(NO_TELEMETRY)  # before vllm / huggingface_hub are imported (gpu_llm1.sh exports them too)

ROOT = Path(__file__).resolve().parent
JOB = ROOT / "gpu_job"
OUT = JOB / "out"
LLM_OUT = JOB / "llm1_out"
ID_REQ, ANS_REQ = JOB / "llm1_id_requests.jsonl", JOB / "llm1_ans_requests.jsonl"
RR_QUERIES, RR_PAIRS = JOB / "llm1_queries.json", JOB / "llm1_pairs.json"  # S5a format; back as gpu_job/llm1_gpu (llm1.py --merge)
LAT = JOB / "llm1_lat.json"
V6_QUERIES, V6_PAIRS = JOB / "llm1_v6_queries.json", JOB / "llm1_v6_pairs.json"  # llm1.V6; back as gpu_job/llm1_gpu_v6
V6_ID, V6_ANS = JOB / "llm1_v6_id_requests.jsonl", JOB / "llm1_v6_ans_requests.jsonl"  # llm1.V6 (estimate --v6)
SEALED_V6 = ROOT / "index" / "gpu-sealed-v6"  # llm1.SEALED_V6: the host's v6 rerank store (never index/gpu/)
SEED, MAX_LEN, BATCH = 0, 16384, 1  # item 5
# vLLM's pool as a share of the device total (L40S: about 45 GiB). Requests mode holds the LLM alone; latency mode leaves
# room for the T48 models (S4 one process: 8.24 GB) + the colbert chunk tensor (~1 GB) + ~1 GB margin.
GPU_UTIL = {"requests": 0.90, "latency": 0.77}
VLLM = "0.32.0"  # requirements-llm.txt; pins torch 2.13.0, so it lives in .venv-llm, never in .venv-gpu (torch 2.14.1)

# Item 9, checked 2026-10-28 on the Hugging Face pages (docs/LLM1-models.md). All apache-2.0, none gated.
# rates: claude_2's assumption for the estimate only (batch 1, L40S), replace with the first session's measurement.
MODELS = {
    "qwen3-14b": {"repo": "Qwen/Qwen3-14B-FP8", "revision": "9a283b4a5efbc09ce247e0ae5b02b744739e525a",
                  "base": "Qwen/Qwen3-14B", "licence": "apache-2.0", "quant": "FP8 (official)", "gb": 16.33,
                  "template": {"enable_thinking": False}, "engine": {}, "prefill_tok_s": 4000, "decode_tok_s": 40},
    "qwen3.6-27b": {"repo": "Qwen/Qwen3.6-27B-FP8", "revision": "e89b16ebf1988b3d6befa7de50abc2d76f26eb09",
                    "base": "Qwen/Qwen3.6-27B", "licence": "apache-2.0", "quant": "FP8 (official)", "gb": 30.87,
                    "template": {"enable_thinking": False}, "engine": {"language_model_only": True},
                    "prefill_tok_s": 2000, "decode_tok_s": 20},
    "gemma4-26b-moe": {"repo": "RedHatAI/gemma-4-26B-A4B-it-FP8-dynamic", "revision": "ed35d7abe5d940da41b4ff06eb482feb0be8cb44",
                       "base": "google/gemma-4-26B-A4B-it", "licence": "apache-2.0", "quant": "FP8-dynamic (RedHatAI)",
                       "gb": 28.64, "template": {"enable_thinking": False}, "engine": {"language_model_only": True},
                       "prefill_tok_s": 6000, "decode_tok_s": 60},
    # HW-1 4-bit candidates, checked 2026-11-03 on the Hugging Face API (licence apache-2.0, not gated); gb = safetensors.
    "qwen3.6-27b-int4": {"repo": "Lorbus/Qwen3.6-27B-int4-AutoRound", "revision": "c3aea2d531678621989e5e2db034e32b22536e79",
                         "base": "Qwen/Qwen3.6-27B", "licence": "apache-2.0", "quant": "int4 AutoRound (Lorbus)", "gb": 19.0,
                         "template": {"enable_thinking": False}, "engine": {"language_model_only": True}},
    # the reader every figure since 2026-12-17 was measured on (gpu_e1.sh); gb: docs/briefs/2026-12-17/model_candidates.md
    "qwen3.8-27b-fp8": {"repo": "Qwen/Qwen3.8-27B-FP8", "revision": "c3a462cc3d38cf351f3b26cbd763469eeb74ef81",
                        "base": "Qwen/Qwen3.8-27B", "licence": "apache-2.0", "quant": "FP8 (official)", "gb": 30.9,
                        "template": {"enable_thinking": False}, "engine": {"language_model_only": True}},
    # the service's reader since 2026-12-20 (docs/briefs/2026-12-20/model-value-verdict.md), as eval/replay/reader.py VALUE["v1"] ran it.
    # gb, licence, quant: docs/briefs/2026-12-19/model-value.md (vLLM loads 16.5 GiB). Its config asks for an 8-bit KV cache, which rules out FlashAttention,
    # and the host has no nvcc for FlashInfer: vLLM does not start without kv_cache_dtype.
    "qwen3.8-27b-int4": {"repo": "RedHatAI/Qwen3.8-27B-INT4", "revision": "23af0959d2c3a48290e57392f450dfcdce98246f",
                         "base": "Qwen/Qwen3.8-27B", "licence": "apache-2.0", "quant": "int4 W4A16 (RedHatAI)", "gb": 19.48,
                         "template": {"enable_thinking": False},
                         "engine": {"language_model_only": True, "kv_cache_dtype": "bfloat16"}},
    "qwen3.6-35b-a3b-awq": {"repo": "QuantTrio/Qwen3.6-35B-A3B-AWQ", "revision": "119886a1072372348f73ef0df2d801cdcc0f455b",
                            "base": "Qwen/Qwen3.6-35B-A3B", "licence": "apache-2.0", "quant": "AWQ 4-bit (QuantTrio)", "gb": 25.46,
                            "template": {"enable_thinking": False}, "engine": {"language_model_only": True}},
    "qwen3-14b-awq": {"repo": "Qwen/Qwen3-14B-AWQ", "revision": "31c69efc29464b6bb0aee1398b5a7b50a99340c3",
                      "base": "Qwen/Qwen3-14B", "licence": "apache-2.0", "quant": "AWQ 4-bit (official)", "gb": 9.98,
                      "template": {"enable_thinking": False}, "engine": {}},
    "qwen3-8b-awq": {"repo": "Qwen/Qwen3-8B-AWQ", "revision": "4da05a8edb55c6046cce958586c33b61da07bb79",
                     "base": "Qwen/Qwen3-8B", "licence": "apache-2.0", "quant": "AWQ 4-bit (official)", "gb": 6.1,
                     "template": {"enable_thinking": False}, "engine": {}},
}
# HW-1 item 1: a card of TIER GB holds the LLM plus the resident retrieval models. vLLM's pool for a tier =
# card GiB - DRIVER_GIB - RETRIEVAL_GIB (live T48 path, LLM-1 latency r2: 6.4 GiB resident + about 2.3 GiB peak work).
TIERS, DRIVER_GIB, RETRIEVAL_GIB = (12, 16, 24, 32, 40, 48), 0.5, 9.0


def tier_util(tier: int, total_gib: float) -> float:
    """gpu_memory_utilization that leaves vLLM the pool of a `tier` GB card on a device of `total_gib`."""
    return round((min(tier * 1e9 / 2 ** 30, total_gib) - DRIVER_GIB - RETRIEVAL_GIB) / total_gib, 4)


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def load_requests(path: Path) -> list[dict]:
    reqs = [json.loads(x) for x in path.read_text("utf-8").splitlines() if x.strip()]
    keys = [(r["model"], r["key"]) for r in reqs]
    if len(set(keys)) != len(keys):
        raise SystemExit(f"{path.name}: duplicate (model, key)")
    bad = {r["model"] for r in reqs} - set(MODELS)
    if bad:
        raise SystemExit(f"{path.name}: unknown models {sorted(bad)}")
    return reqs


def done_keys(path: Path) -> set[str]:
    """Keys already written (resumable); a half-written last line after a stop is dropped and its request run again."""
    if not path.exists():
        return set()
    lines = path.read_text("utf-8").splitlines()
    out = set()
    for i, x in enumerate(lines):
        try:
            out.add(json.loads(x)["key"])
        except json.JSONDecodeError:
            if i != len(lines) - 1:
                raise
            path.write_text("".join(y + "\n" for y in lines[:-1]), "utf-8")
    return out


def run_requests(reqs: list[dict], generate, out: Path, batch: int = BATCH, end: float = math.inf) -> dict:
    """Every request not yet in `out`, in file order, `batch` at a time. generate(list[req]) -> [(text, tokens_in,
    tokens_out)] in input order. seconds = the batch's wall time / its size (exact at batch 1)."""
    have = done_keys(out)
    todo = [r for r in reqs if r["key"] not in have]
    out.parent.mkdir(parents=True, exist_ok=True)
    n = 0
    for s in range(0, len(todo), batch):
        if time.time() > end:
            break
        b = todo[s:s + batch]
        t = time.perf_counter()
        got = generate(b)
        dt = (time.perf_counter() - t) / len(b)
        if len(got) != len(b):
            raise RuntimeError("backend returned a different number of outputs")
        with out.open("a", encoding="utf-8", newline="\n") as f:
            for r, (text, tin, tout) in zip(b, got):
                f.write(json.dumps({"key": r["key"], "text": text, "tokens_in": tin, "tokens_out": tout,
                                    "seconds": round(dt, 4)}, ensure_ascii=False) + "\n")
        n += len(b)
    left = len(todo) - n
    return {"requests": len(reqs), "stored_before": len(reqs) - len(todo), "run": n, "left": left,
            "status": "run" if not left else "not run: stopped (deadline)"}


# --- vLLM backend (host only) ---------------------------------------------------------------------------------
def vllm_backend(name: str, util: float, max_len: int, batch: int):
    """Item 5: temperature 0, fixed seed, JSON-schema constrained decoding, thinking off in the chat template, HF
    generation_config ignored, engine in this process. Returns (llm, generate)."""
    os.environ["VLLM_ENABLE_V1_MULTIPROCESSING"] = "0"  # one process (item 8); also lets requests mode unload by exit
    from vllm import LLM, SamplingParams
    from vllm.sampling_params import StructuredOutputsParams
    m = MODELS[name]
    llm = LLM(model=m["repo"], revision=m["revision"], tokenizer_revision=m["revision"], seed=SEED,
              gpu_memory_utilization=util, max_model_len=max_len, max_num_seqs=batch, generation_config="vllm",
              enable_prefix_caching=True, **m["engine"])

    def generate(b: list[dict]) -> list[tuple[str, int, int]]:
        sps = [SamplingParams(temperature=0.0, seed=SEED, max_tokens=r["max_tokens"],
                              structured_outputs=StructuredOutputsParams(json=r["schema"])) for r in b]
        outs = llm.chat([r["messages"] for r in b], sampling_params=sps, use_tqdm=False,
                        chat_template_kwargs=m["template"])
        return [(o.outputs[0].text, len(o.prompt_token_ids), len(o.outputs[0].token_ids)) for o in outs]
    return llm, generate


def device_gb() -> dict:
    import torch
    free, total = torch.cuda.mem_get_info()
    return {"used": round((total - free) / 1024 ** 3, 2), "total": round(total / 1024 ** 3, 2)}


def weights_gb(name: str) -> float:
    """Safetensors size of the pinned model files (decimal GB, as the HF page)."""
    from huggingface_hub import HfApi
    m = MODELS[name]
    info = HfApi().model_info(m["repo"], revision=m["revision"], files_metadata=True)
    return round(sum(s.size or 0 for s in info.siblings if s.rfilename.endswith(".safetensors")) / 1e9, 2)


def runtime_meta(name: str, llm, util: float, max_len: int, batch: int) -> dict:
    """Item 5 freeze facts of one model run."""
    import torch
    import transformers
    import vllm
    from huggingface_hub import HfApi
    m = MODELS[name]
    hub_check = {}
    try:
        info = HfApi().model_info(m["repo"], revision=m["revision"], files_metadata=True)
        revision = info.sha
        files = {s.rfilename: s.lfs.sha256 for s in info.siblings if s.lfs}  # LFS sha256 of every weight file
    except Exception as exc:
        revision, files = m["revision"], {}
        hub_check = {"hub_check": f"skipped: {type(exc).__name__}"}
    tmpl = llm.get_tokenizer().chat_template or ""
    smi = subprocess.run(["nvidia-smi", "--query-gpu=name,driver_version", "--format=csv,noheader"],
                         capture_output=True, text=True).stdout.strip()
    return {"model": name, "repo": m["repo"], "revision": revision, "base": m["base"], "licence": m["licence"],
            "quant": m["quant"], "file_sha256": files, "runtime": "vllm", "versions": {
                "vllm": vllm.__version__, "torch": torch.__version__, "cuda": torch.version.cuda,
                "transformers": transformers.__version__, "python": sys.version.split()[0]}, "gpu": smi,
            "settings": {"temperature": 0.0, "seed": SEED, "gpu_memory_utilization": util, "max_model_len": max_len,
                         "max_num_seqs": batch, "batch": batch, "generation_config": "vllm", "prefix_caching": True,
                         "chat_template_kwargs": m["template"], "engine": m["engine"],
                         "structured_outputs": "json schema (StructuredOutputsParams)"},
            "chat_template_sha256": sha(tmpl.encode())} | hub_check


def bench(llm, gen, reqs: list[dict], n: int) -> dict:
    """HW-1 item 4: the first n requests one at a time (seconds per question) and 4 at a time (questions per second),
    prefix cache emptied before every call so repeats are not faster than a new question."""
    one, four = [], []
    for r in reqs[:n]:
        llm.reset_prefix_cache()
        t = time.perf_counter()
        gen([r])
        one.append(time.perf_counter() - t)
    sample = reqs[:n]
    for s in range(0, len(sample), 4):
        llm.reset_prefix_cache()
        t = time.perf_counter()
        gen(sample[s:s + 4])
        four.append((len(sample[s:s + 4]), time.perf_counter() - t))
    return {"n": len(one), "batch1_s": {"p50": pct(one, 50), "p95": pct(one, 95)},
            "batch4_q_per_s": round(sum(k for k, _ in four) / sum(t for _, t in four), 3)}


def cmd_requests(path: Path, name: str, util: float, max_len: int, batch: int, end: float, out_dir: Path = LLM_OUT,
                 tier: int | None = None, n_bench: int = 0) -> dict:
    reqs = [r for r in load_requests(path) if r["model"] == name]
    if tier:
        total = device_gb()["total"]
        util = tier_util(tier, total)
        if MODELS[name]["gb"] * 1e9 / 2 ** 30 >= util * total:
            print("llm1", name, json.dumps({"tier": tier, "status": "too small: weights alone exceed the pool"}), flush=True)
            return {"status": "too small"}
    llm, gen = vllm_backend(name, util, max_len, batch)
    meta = runtime_meta(name, llm, util, max_len, batch) | {"tier_gb": tier}
    out = out_dir / f"{name}.jsonl"
    t = time.time()
    st = run_requests(reqs, gen, out, batch, end)
    if n_bench and st["status"] == "run":
        meta["bench"] = bench(llm, gen, reqs, n_bench)
    mp = out_dir / f"{name}.meta.json"
    allm = json.loads(mp.read_text("utf-8")) if mp.exists() else {}
    allm[path.name] = meta | {"status": st, "seconds": round(time.time() - t, 1), "memory_gb": device_gb(),
                              "request_file_sha256": sha(path.read_bytes()),
                              "schema_sha256": sorted({sha(json.dumps(r["schema"], sort_keys=True).encode()) for r in reqs})}
    mp.write_text(json.dumps(allm, indent=1, sort_keys=True) + "\n", "utf-8")
    print("llm1", name, path.name, json.dumps(st), flush=True)
    return st


# --- item 8: latency, one process, live T48 path ---------------------------------------------------------------
def pct(v: list[float], p: float) -> float | None:
    """Nearest-rank percentile."""
    if not v:
        return None
    s = sorted(v)
    return round(s[max(0, math.ceil(p / 100 * len(s)) - 1)], 4)


def summary(rows: list[dict], steps) -> dict:
    return {s: {"p50": pct(x, 50), "p95": pct(x, 95), "n": len(x)} for s in steps
            if (x := [r["t"][s] for r in rows if s in r["t"]])}


class Timed:
    """A lane whose search time is added to t[key] (Fused reads last_route after search)."""

    def __init__(self, lane, t: dict, key: str):
        self.lane, self.t, self.key = lane, t, key

    def search(self, query: str, k: int):
        s = time.perf_counter()
        r = self.lane.search(query, k)
        self.t[self.key] = self.t.get(self.key, 0.0) + time.perf_counter() - s
        self.last_route = self.lane.last_route
        return r


def m3_live(device: str):
    """bge-m3 as embed.run_m3 (fp32, colbert head, CLS dense), on the GPU: text -> (dense list, colbert fp16 tensor)."""
    import torch
    from huggingface_hub import hf_hub_download
    from transformers import AutoModel, AutoTokenizer
    import embed
    c = embed.M3
    tok = AutoTokenizer.from_pretrained(c["id"], revision=c["revision"])
    model = AutoModel.from_pretrained(c["id"], revision=c["revision"], dtype=torch.float32).to(device).eval()
    lin = torch.nn.Linear(1024, 1024)
    lin.load_state_dict(torch.load(hf_hub_download(c["id"], "colbert_linear.pt", revision=c["revision"]), map_location="cpu"))
    lin = lin.to(device).eval()

    def enc(text: str):
        e = tok(text, return_tensors="pt", truncation=True, max_length=c["max_seq_length"]).to(device)
        with torch.inference_mode():
            h = model(**e).last_hidden_state[0]
            return torch.nn.functional.normalize(h[0], dim=-1).tolist(), torch.nn.functional.normalize(lin(h[1:]), dim=-1).half()
    return enc


def latency(name: str, util: float, max_len: int, gate_fit: Path, device: str = "cuda") -> dict:
    """Item 8 on the host: the LLM (vLLM, loaded first: it needs util x total free), bge-m3 and mxbai-rr-large in one
    process; chunk-side dense and colbert vectors encoded at load (no stored pairs or embeddings); per question live:
    LLM-ID when needed, bge-m3 query pass, BM25 + dense + colbert lanes, RRF top 50, rerank, Gate, LLM-ANS on every
    question with hits (ans_policy "all", an upper bound: the LLM-1 Gate refit is not on the host).
    Approximations (in the result): see `approx`."""
    import torch
    import gpu
    import llm1
    import retrieve
    from retrieve import emb_key, prefix_text
    qs = json.loads(LAT.read_text("utf-8"))
    cfg = retrieve.PATHS["GPU1-T48"]
    lanes, rr = gpu.parse_config(cfg)
    if lanes != ("bm25", "bge-m3", "m3-colbert"):
        raise SystemExit(f"latency is built for the T48 lanes, not {lanes}")
    fit = json.loads(gate_fit.read_text("utf-8"))
    sw = retrieve.F2_SWITCHES
    t0 = time.time()
    llm, gen = vllm_backend(name, util, max_len, 1)
    mem = {"after_llm": device_gb()}
    enc = m3_live(device)
    sc = gpu.scorer(rr[0], device)
    chunks = retrieve.load_chunks()
    dk = [emb_key("document", prefix_text(c, c["text"])) for c in chunks]
    docs = {k: enc(prefix_text(c, c["text"])) for k, c in zip(dk, chunks)}  # load time, excluded
    L = max(v.shape[0] for _, v in docs.values())
    D = torch.zeros(len(dk), L, 1024, dtype=torch.float16, device=device)
    mask = torch.zeros(len(dk), L, dtype=torch.bool, device=device)
    for i, k in enumerate(dk):
        v = docs[k][1]
        D[i, :len(v)], mask[i, :len(v)] = v, True
    bm = retrieve.BM25(chunks, analyzer=retrieve.Analyzer(sw))
    dense = retrieve.Dense(chunks, {k: docs[k][0] for k in dk}, prefix=True, switches=sw)
    colb = retrieve.Scored(chunks, {}, sw)  # live: its scores are set per question in encode()
    t: dict = {}
    fused = retrieve.Fused(Timed(bm, t, "bm25"), Timed(dense, t, "dense"), Timed(colb, t, "colbert_lane"))
    ix = retrieve.Reranked(fused, lambda q, cs: [s for s, _ in sc([(q, prefix_text(c, c["text"])) for c in cs])], rr[1], rr[2])
    forced: dict[str, list] = {}  # LLM-ID products per question (only with llm1.id_route)
    for a in (bm.analyzer, dense.analyzer, colb.analyzer):
        a.route = (lambda orig: lambda q: forced[q] if q in forced else orig(q))(a.route)
    id_needed = getattr(llm1, "id_needed", None)
    id_route = getattr(llm1, "id_route", None)
    rule = retrieve.Analyzer(sw)
    sync = torch.cuda.synchronize
    mem["after_load"] = device_gb()
    load_s = round(time.time() - t0, 1)

    def tick(key, fn):
        sync()
        s = time.perf_counter()
        r = fn()
        sync()
        t[key] = time.perf_counter() - s
        return r

    def one(qid: str, q: str) -> dict:
        t.clear()
        s0 = time.perf_counter()
        rp = rule.route(q)
        need = id_needed(q) if id_needed else (not rp or (rule.has_bare_number(q) and rule.short_ref(q)["status"] != "fired"))
        forced.pop(q, None)
        if need:
            req = {"messages": llm1.id_messages(q), "schema": llm1.ID_SCHEMA, "max_tokens": getattr(llm1, "ID_MAX_TOKENS", 256)}
            text = tick("llm_id", lambda: gen([req]))[0][0]
            if id_route:
                p = id_route(q, rp, llm1.parse_id(text))
                forced[q] = [] if p is None else sorted(p)
        qk = emb_key("query", q)

        def encode():
            qd, qc = enc(q)
            s = torch.einsum("qd,nld->nql", qc, D).float().masked_fill(~mask[:, None, :], -math.inf).amax(-1).mean(-1)
            dense.store, colb.scores = {qk: qd}, {qk: dict(zip(dk, (round(x, 6) for x in s.tolist())))}
        tick("encode", encode)
        s = time.perf_counter()
        hits = ix.search(q, retrieve.GATE_N)
        t["first_stage_rerank"] = time.perf_counter() - s
        f = retrieve.gate_features(q, hits, ix.last_route, fused.last_top, None, sw)
        decision = retrieve.decide(fit["candidate"], f, fit["thresholds"])[0]
        tin = None
        if hits:  # ans_policy "all": every question with hits, whatever the Gate says (upper bound: no LLM-1 refit on the host)
            req = {"messages": llm1.ans_messages(q, [c for _, c in hits]), "schema": llm1.ANS_SCHEMA,
                   "max_tokens": getattr(llm1, "ANS_MAX_TOKENS", 64)}
            tin = tick("llm_ans", lambda: gen([req]))[0][1]  # the verdict is the local side's (stored outputs); timing only
        t["total"] = time.perf_counter() - s0
        return {"id": qid, "llm_id": bool(need), "gate": decision, "ans_tokens_in": tin,
                "t": {k: round(v, 4) for k, v in t.items()}, "gb_used": device_gb()["used"]}

    for x in qs["warmup"]:
        one(x["id"], x["question"])
    rows = [one(x["id"], x["question"]) for x in qs["measure"]]
    for r in rows:  # first-stage + rerank minus the lanes = RRF, rerank, Reranked bookkeeping
        r["t"]["rrf_rerank"] = round(r["t"]["first_stage_rerank"] - sum(r["t"].get(k, 0) for k in ("bm25", "dense", "colbert_lane")), 4)
    steps = ("llm_id", "encode", "bm25", "dense", "colbert_lane", "rrf_rerank", "first_stage_rerank", "llm_ans", "total")
    tok = [r["ans_tokens_in"] for r in rows if r["ans_tokens_in"] is not None]
    over = summary(rows, ("total",))["total"]
    called = summary([r for r in rows if r["llm_id"]], ("total",)).get("total")
    m = MODELS[name]
    total = mem["after_llm"]["total"]
    peak = max(r["gb_used"] for r in rows)
    res = {"model": name, "repo": m["repo"], "config": cfg, "rev": llm1.REV, "prompt_sha": llm1.prompt_sha(), "ans_policy": "all", "card": device_gb() | {"name": torch.cuda.get_device_name()},
           "load_s": load_s, "warmup": len(qs["warmup"]), "n": len(rows), "concurrency": 1,
           "steps": summary(rows, steps), "overall": over, "llm_id_called": called,
           "judged": {"overall_p95_le_3s": over["p95"] <= 3.0, "llm_id_p95_le_3s": None if not called else called["p95"] <= 3.0},
           "llm_ans_tokens_in": {"p50": pct(tok, 50), "p95": pct(tok, 95), "max": max(tok, default=None), "n": len(tok)},
           "memory_gb": {"weights_gb": weights_gb(name), "pool_gb": round(util * total, 2),  # device figures in GiB
                         "t48_gb": round(mem["after_load"]["used"] - mem["after_llm"]["used"], 2), "peak_gb": peak,
                         "fits_48": peak <= min(48.0, total), "device": mem},
           "gate_fit": {"file": gate_fit.name, "sha256": sha(gate_fit.read_bytes())},
           "approx": [
               "Gate thresholds from " + gate_fit.name + (" (Filter-2 fit; the LLM-1 refit does not exist yet)" if gate_fit.name == "Gate_fit_T48.json" else ""),
               "LLM-ID call rule: " + ("llm1.id_needed" if id_needed else "no rule route, or a bare registry number the short_ref rule did not fire on (llm1.id_needed missing)"),
               "LLM-ID products: " + ("llm1.id_route" if id_route else "not applied, the rule route is kept (llm1.id_route missing)"),
               "colbert MaxSim in fp16 on the GPU (stored lane: fp32 on CPU); chunk vectors encoded at load, held on the GPU",
               "reranker and bge-m3 run in .venv-llm (vLLM's torch / transformers), not .venv-gpu: timing only, nothing stored"],
           "rows": rows}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"llm1_lat_{name}.json").write_text(json.dumps(res, indent=1) + "\n", "utf-8")
    print("llm1 latency", name, json.dumps({"overall": over, "llm_id_called": called, "peak_gb": res["memory_gb"]["peak_gb"]}), flush=True)
    return res


# --- local: estimate, latency file, pack check ----------------------------------------------------------
def token_bound(r: dict) -> int:
    """Input-token upper bound: UTF-8 bytes of every message (a byte-level BPE token covers at least one byte) plus
    16 template tokens per message."""
    return sum(len(json.dumps(m["content"], ensure_ascii=False).encode()) + 16 for m in r["messages"])


def estimate(files=(ID_REQ, ANS_REQ), pairs: Path | None = None) -> dict:
    pairs = pairs or RR_PAIRS
    out: dict = {}
    for p in files:
        if not p.exists():
            continue
        for r in load_requests(p):
            e = out.setdefault(r["model"], {"requests": 0, "tokens_in_max": 0, "tokens_out_max": 0})
            e["requests"] += 1
            e["tokens_in_max"] += token_bound(r)
            e["tokens_out_max"] += r["max_tokens"]
    for name, e in out.items():
        m = MODELS[name]
        e["hours_max"] = round((e["tokens_in_max"] / m["prefill_tok_s"] + e["tokens_out_max"] / m["decode_tok_s"]) / 3600 + 0.1, 2)
        e["download_gb"] = m["gb"]
    spp = json.loads((OUT / "s2.json").read_text("utf-8"))["rerank"]
    if ID_REQ in files and ID_REQ.exists():  # before the boot only the ID requests exist: bounds for the rest (item 11)
        out["bounds"] = ans_bounds(load_requests(ID_REQ), spp["mxbai-rr-large"]["s_per_pair"])
    if pairs.exists():
        out["rerank"] = {m: {"pairs": len(p), "hours": round(len(p) * spp[m]["s_per_pair"] / 3600, 3)}
                         for m, p in json.loads(pairs.read_text("utf-8"))["pairs"].items()}
    print("llm1 estimate (rates assumed, prefill / decode tokens per s in MODELS; +0.1 h load per model):")
    for k, v in out.items():
        print(f"  {k}: {json.dumps(v)}")
    print(f"  download if the HF cache is empty: {sum(MODELS[m]['gb'] for m in out if m in MODELS):.1f} GB (check df in the boot log)")
    return out


def ans_bounds(id_reqs: list[dict], s_per_pair: float, n: int = 50, top: int = 6, overhead: int = 3000,
               questions: dict[str, str] | None = None) -> dict:
    """Upper bounds from the ID request set: rerank pairs = questions x top 50; LLM-ANS input tokens per question =
    question bytes + the `top` largest prefix chunks' bytes + `overhead` (instructions, template). questions: id -> text
    (default the dev sets)."""
    import retrieve
    dev = questions if questions is not None else {i: q["question"] for i, q in dev_questions().items()}
    big = sum(sorted((len(retrieve.prefix_text(c, c["text"]).encode()) for c in retrieve.load_chunks()), reverse=True)[:top])
    keys = {qid(r) for r in id_reqs}
    per = {}
    for r in id_reqs:
        per.setdefault(r["model"], set()).add(qid(r))
    ans = {}
    for m, ks in per.items():
        tin = sum(len(dev.get(k, "").encode()) + big + overhead for k in ks)
        ans[m] = {"requests": len(ks), "tokens_in_max": tin,
                  "hours_max": round(tin / MODELS[m]["prefill_tok_s"] / 3600 + len(ks) * 64 / MODELS[m]["decode_tok_s"] / 3600 + 0.1, 2)}
    return {"rerank_pairs_max": len(keys) * n, "rerank_hours_max": round(len(keys) * n * s_per_pair / 3600, 3), "llm_ans": ans}


def estimate_v6() -> dict:
    """estimate --v6 (guarded): the llm1_v6_* files as they are, plus bounds over every holdout_v6 question for the pick:
    pairs <= questions x 50 x 2 routings (LLM and rule route), LLM-ANS on every question. Counts only."""
    import llm1
    pick = llm1._v6_guard()["pick"]
    qs = {q["id"]: q["question"] for q in llm1.v6_questions()}
    out = estimate((V6_ID, V6_ANS), V6_PAIRS)
    spp = json.loads((OUT / "s2.json").read_text("utf-8"))["rerank"]["mxbai-rr-large"]["s_per_pair"]
    out["bounds"] = ans_bounds([{"key": f"{pick}|{i}|ans|r1", "model": pick} for i in qs], spp, n=100, questions=qs)
    print(f"  bounds (holdout_v6, {len(qs)} questions): {json.dumps(out['bounds'])}")
    return out


def qid(r: dict) -> str:
    return r["key"].split("|")[1] if r["key"].count("|") == 3 else ""


def dev_questions() -> dict[str, dict]:
    """id -> question of the dev sets only: v2 dev, en dev and eval/dev_v5.jsonl (item 6) when it exists."""
    from retrieve import benchmark
    files = [benchmark.BENCH_V2, benchmark.BENCH_EN, ROOT / "eval" / "dev_v5.jsonl"]
    return {q["id"]: q for f in files if f.exists() for q in benchmark.load_jsonl(f)}


def lat_file(ids: Path) -> None:
    want, dev = json.loads(ids.read_text("utf-8")), dev_questions()
    miss = [i for part in ("warmup", "measure") for i in want[part] if i not in dev]
    if miss:
        raise SystemExit(f"{len(miss)} latency ids are not dev ids")
    LAT.write_text(json.dumps({p: [{"id": i, "question": dev[i]["question"]} for i in want[p]] for p in ("warmup", "measure")},
                              ensure_ascii=False) + "\n", "utf-8")
    print("llm1 lat-file:", {p: len(want[p]) for p in ("warmup", "measure")})


DENY_NAME = re.compile(r"holdout|dexmart-rag-sealed|gpu-sealed")


def pack_check(names: list[str], files: dict[str, bytes], dev: dict[str, str], deny: set[str], v6: dict | None = None) -> list[str]:
    """Problems of an LLM-1 job (empty = ok). names: the tarball listing; files: the gpu_job/llm1_* job files;
    dev: allowed id -> question text (dev sets; holdout_v6 for a v6 phase); deny: holdout_v3 / v4 texts (never in any file).
    v6 (llm1-v6-* phases, after the freeze guard): {"model": the pick, "reranker": T48's}; then only llm1_v6_* files, every
    request of the pick and its file's step, and the query texts exactly those the pair keys need (as S5b)."""
    bad = [f"file {n}" for n in names if DENY_NAME.search(n)]
    bad += [f"file {n}: {'not a holdout_v6 job file' if v6 else 'a holdout_v6 job file in a dev job'}" for n in files
            if n.startswith("gpu_job/llm1_v6_") != bool(v6)]
    for n, b in files.items():
        txt = b.decode("utf-8")
        bad += [f"{n}: a holdout question" for q in deny if q in txt][:1]
        if n.endswith("_pairs.json"):
            continue
        if n.endswith(".jsonl"):
            for i, x in enumerate(txt.splitlines()):
                r = json.loads(x)
                if qid(r) not in dev:
                    bad.append(f"{n}:{i + 1}: key is not a {'holdout_v6' if v6 else 'dev'} question id")
                elif dev[qid(r)] not in "".join(m["content"] for m in r["messages"]):
                    bad.append(f"{n}:{i + 1}: the key's question is not in the messages")
                elif v6 and (r["model"] != v6["model"] or r["key"].split("|")[0] != r["model"]
                             or r["key"].split("|")[2] != n.rsplit("_", 2)[-2]):
                    bad.append(f"{n}:{i + 1}: not the picked model or not this file's step")
        elif n.endswith("llm1_lat.json"):
            d = json.loads(txt)
            bad += [f"{n}: {x['id']} is not that dev question" for p in ("warmup", "measure") for x in d[p]
                    if dev.get(x["id"]) != x["question"]]
        elif n.endswith("_queries.json"):
            texts = set(dev.values())
            bad += [f"{n}: a question that is not a {'holdout_v6' if v6 else 'dev'} question" for q in json.loads(txt) if q not in texts][:1]
    if v6:
        from retrieve import emb_key
        qs = json.loads(files.get("gpu_job/llm1_v6_queries.json", b"[]"))
        plan = json.loads(files.get("gpu_job/llm1_v6_pairs.json", b'{"pairs": {}}'))["pairs"]
        if {emb_key("query", q) for q in qs} != {q for ps in plan.values() for q, _ in ps}:
            bad.append("llm1_v6_queries.json: not exactly the texts the pairs need")
        bad += [f"llm1_v6_pairs.json: {m} is not the T48 reranker" for m in plan if m != v6["reranker"]]
    return bad


def cmd_pack_check(tarball: Path, phase: str = "llm1-id") -> int:
    import tarfile
    from retrieve import benchmark
    with tarfile.open(tarball) as tf:
        names = tf.getnames()
        files = {n: tf.extractfile(n).read() for n in names
                 if re.fullmatch(r"gpu_job/llm1_[a-z0-9_]+\.(jsonl|json)", n) and not n.endswith("gpu_job/llm1_pairs.json")}
    deny = {q["question"] for f in (benchmark.HOLDOUT_V3, benchmark.HOLDOUT_V4)  # in code, counts only (as the v4 check);
            if f.exists() for q in benchmark.load_jsonl(f)}
    v6 = None
    if phase.startswith("llm1-v6-"):  # item 7: holdout_v6 is read only after both freeze parts are committed (_v6_guard)
        import gpu
        import llm1
        v6 = {"model": llm1._v6_guard()["pick"], "reranker": gpu.parse_config(llm1.T48)[1][0]}
        allow = {q["id"]: q["question"] for q in llm1.v6_questions()}
    else:  # never holdout_v6 in a dev phase (the allow-list refuses it; v6 file names are refused too)
        allow = {i: q["question"] for i, q in dev_questions().items()}
    bad = pack_check(names, files, allow, deny, v6)
    print("llm1 pack check:", {"files": len(names), "question files": len(files), "problems": len(bad)})
    for b in bad[:10]:
        print("  ", b)  # positions and file names only, never text
    return 1 if bad else 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=("models", "requests", "latency", "rerank", "estimate", "lat-file", "pack-check"))
    ap.add_argument("args", nargs="*")
    ap.add_argument("--file", type=Path)
    ap.add_argument("--model")
    ap.add_argument("--gpu-util", type=float, help=f"vLLM pool share, default {GPU_UTIL}")
    ap.add_argument("--max-len", type=int, default=MAX_LEN)
    ap.add_argument("--batch", type=int, default=BATCH)
    ap.add_argument("--tier", type=int, choices=TIERS, help="HW-1: cap vLLM at the pool of a card of this many GB")
    ap.add_argument("--bench", type=int, default=0, help="HW-1: after the run, time the first N requests at batch 1 and 4")
    ap.add_argument("--gate-fit", type=Path, default=ROOT / "eval" / "results" / "Gate_fit_T48.json")
    ap.add_argument("--out-dir", type=Path, default=LLM_OUT, help="requests: output directory (holdout_v6: gpu_job/llm1_out_v6)")
    ap.add_argument("--v6", action="store_true", help="rerank: the holdout_v6 pairs into index/gpu-sealed-v6/; estimate: the llm1_v6_* files")
    ap.add_argument("--deadline", help="ISO time with zone, e.g. 2026-10-28T21:30+08:00")
    a = ap.parse_args()
    import datetime
    end = datetime.datetime.fromisoformat(a.deadline).timestamp() if a.deadline else math.inf
    if a.cmd == "models":
        have = {r["model"] for r in load_requests(Path(a.args[0]))}
        print(" ".join(m for m in MODELS if m in have))
    elif a.cmd == "requests":
        st = cmd_requests(a.file, a.model, a.gpu_util or GPU_UTIL["requests"], a.max_len, a.batch, end, a.out_dir,
                          a.tier, a.bench)
        return 0 if st["status"] == "run" else 3 if st["status"] == "too small" else 1
    elif a.cmd == "latency":
        latency(a.model, a.gpu_util or GPU_UTIL["latency"], a.max_len, a.gate_fit)
    elif a.cmd == "rerank":
        import gpu
        res = (gpu.s5_host("llm1_v6", V6_QUERIES, V6_PAIRS, SEALED_V6, "cuda", end) if a.v6
               else gpu.s5_host("llm1", RR_QUERIES, RR_PAIRS, None, "cuda", end))
        return 0 if all(x["run"] == "run" for x in res["models"].values()) else 1
    elif a.cmd == "estimate":
        estimate_v6() if a.v6 else estimate()
    elif a.cmd == "lat-file":
        lat_file(Path(a.args[0]))
    elif a.cmd == "pack-check":
        return cmd_pack_check(Path(a.args[1]), a.args[0])
    return 0


if __name__ == "__main__":
    sys.exit(main())
