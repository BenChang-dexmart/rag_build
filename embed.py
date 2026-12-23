#!/usr/bin/env python3
"""Compute embedding vectors for the S8 dense lanes (MILESTONES S8). Runs in .venv:

  env -u PYTHONPATH .venv/bin/python embed.py --model bge-m3      # or qwen3, e5-small, gemini
  DEXRAG_MVP=1 ... embed.py --model bge-m3 / --model m3           # MVP: index_mvp/, eval/mvp_dev.jsonl questions only

Embeds every visible chunk (retrieve.load_chunks, so access control applies) in two representations
(text; title + section path + text) and every dev / holdout question. Vectors go to
index/embeddings/<model>/vectors.jsonl keyed by sha256(kind + text); the store never holds text.
Prints counts only (holdout question text must never reach the terminal or index/).

Rerank (cross-encoders, offline at pinned revisions; scores go to index/rerank/<model>/):
  env -u PYTHONPATH .venv/bin/python embed.py --rerank-measure gte-rr                  # Rerank.0, machine quiet
  env -u PYTHONPATH .venv/bin/python embed.py --rerank-score gte-rr --n 20 --sets dev  # or dev,holdout_v2 / holdout_v3
"""
from __future__ import annotations

import argparse
import fnmatch
import hashlib
import math
import os
import json
import shutil
import sys
import threading
import time
import types
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import retrieve  # noqa: E402
from retrieve import benchmark  # noqa: E402

OUT = retrieve.EMBEDDINGS  # DEXRAG_MVP=1: index_mvp/embeddings
GB = 1024 ** 3
DEVICE = os.environ.get("DEXRAG_DEVICE", "cpu")  # decision 22.7: "cuda" on the GPU host (gpu_mvp3.sh); the laptop stays on cpu
# S8.1: precision fixed per model; max_seq_length covers the 3000-char hard limit plus the prefix.
LOCAL = {
    "bge-m3": {"id": "BAAI/bge-m3", "dtype": "bfloat16", "max_seq_length": 4096, "need_gb": 1.8,
               "prompts": {}},
    "qwen3": {"id": "Qwen/Qwen3-Embedding-0.6B", "dtype": "bfloat16", "max_seq_length": 4096, "need_gb": 1.8,
              "prompts": None},  # None: use the model's own sentence-transformers prompts
    "e5-small": {"id": "intfloat/multilingual-e5-small", "dtype": "float32", "max_seq_length": 512, "need_gb": 0.8,
                 "prompts": {"query": "query: ", "document": "passage: "}},  # e5 model card prefixes
    # S9.1-2: fp32 measured 3-4x faster than bf16 on this CPU (no bf16 hardware) and fits in memory
    "harrier": {"id": "microsoft/harrier-oss-v1-0.6b", "dtype": "float32", "max_seq_length": 4096, "need_gb": 4.0,
                "prompts": {"query": "Instruct: Given a web search query, retrieve relevant passages that answer the "
                                     "query\nQuery: ", "document": ""}},  # card: web_search_query on queries only
    "granite": {"id": "ibm-granite/granite-embedding-311m-multilingual-r2", "dtype": "float32",
                "max_seq_length": 4096, "need_gb": 2.5, "prompts": None},  # card sets both prompts empty
    # Dense-2.1: prefix representation only; fp32 (S9.2 rule); need_gb is a first guess, the measured peak is in meta
    "emb-gemma": {"id": "unsloth/embeddinggemma-300m", "dtype": "float32", "max_seq_length": 2048, "need_gb": 2.0,
                  "prompts": None, "reps": ("prefix",),  # ungated mirror of google/embeddinggemma-300m (gated)
                  "weights": "unverified"},  # Dense-2.1: the official file list is not exposed (gated), so no sha256 comparison
    "arctic-l2": {"id": "Snowflake/snowflake-arctic-embed-l-v2.0", "dtype": "float32", "max_seq_length": 4096,
                  "need_gb": 3.5, "prompts": {"query": "query: ", "document": ""}, "reps": ("prefix",)},
    "e5-large-i": {"id": "intfloat/multilingual-e5-large-instruct", "dtype": "float32", "max_seq_length": 512,
                   "need_gb": 3.0, "reps": ("prefix",),
                   "prompts": {"query": "Instruct: Given a web search query, retrieve relevant passages that answer the "
                                        "query\nQuery: ", "document": ""}},
}
if retrieve.MVP:  # decision 21 (CPU only): fp32 is 3-4x faster here (S9.1-2); the T48 path searches the prefix representation only
    LOCAL["bge-m3"] = LOCAL["bge-m3"] | {"dtype": "float32", "reps": ("prefix",)}
# Dense-2.1: Qwen3-Embedding-4B quantized, run by llama.cpp (last-token pooling, L2-normalized)
LLAMA = {"qwen3-4b": {"id": "Qwen/Qwen3-Embedding-4B-GGUF", "file": "Qwen3-Embedding-4B-Q4_K_M.gguf", "n_ctx": 4096,
                      "need_gb": 3.5, "query": "Instruct: Given a web search query, retrieve relevant passages that "
                                                "answer the query\nQuery:", "document": ""}}
# Dense-2.1: bge-m3 sparse and multi-vector heads (stored per-question chunk scores, no live path yet)
M3 = {"id": "BAAI/bge-m3", "revision": "5617a9f61b028005a4858fdac845db406aefb181", "max_seq_length": 4096,
      "need_gb": 3.5}
M3_LANES = ("m3-sparse", "m3-colbert")
GEMINI = {"id": "gemini-embedding-2", "query": "task: search result | query: ", "document": "title: none | text: ",
          "batch": 50}  # task format from the Gemini embeddings guide (task_type is not supported by this model)


key = retrieve.emb_key


def inputs(with_children: bool = False, reps: tuple = ("text", "prefix")) -> dict[str, list[str]]:
    """kind -> texts. doc texts are the S8.2 representations in reps (of chunks, and with --children of the
    S8.6 parent/child children too); query texts are dev + holdout questions."""
    chunks = retrieve.load_chunks()
    units = list(chunks)
    if with_children:
        units += retrieve.children(chunks, benchmark.load_jsonl(benchmark.CHUNKS.with_name("blocks.jsonl")))[1]
    docs = ([c["text"] for c in units] if "text" in reps else []) + \
        ([retrieve.prefix_text(c, c["text"]) for c in units] if "prefix" in reps else [])
    return {"document": sorted(set(docs)), "query": sorted(set(queries()))}


def queries_v1() -> list[str]:
    if retrieve.MVP:  # decision 21: the MVP dev questions only; no PJI set and never a holdout file
        return [q["question"] for q in benchmark.load_jsonl(retrieve.MVP_DEV)]
    return [q["question"] for q in benchmark.load_jsonl(benchmark.BENCH) + benchmark.load_jsonl(retrieve.HOLDOUT)]


def queries_v2() -> list[str]:
    """BV2 item 11: the v2 questions (v1 questions are part of v2 dev, so most are cached already)."""
    if retrieve.MVP:
        return []
    return [q["question"] for f in (benchmark.BENCH_V2, benchmark.HOLDOUT_V2) if f.exists() for q in benchmark.load_jsonl(f)]


def queries_v3() -> list[str]:
    """Benchmark-4: the fresh holdout (kept apart so v2 truncation counts in meta.json stay as they were)."""
    f = benchmark.HOLDOUT_V3
    return [q["question"] for q in benchmark.load_jsonl(f)] if f.exists() else []


def queries_v4() -> list[str]:
    """Benchmark-5: the English dev slice when present; holdout_v4 only once eval/results/GPU1_freeze.json is committed (GPU-1
    items 6/8: its vectors are made after the selections are frozen). Kept apart like v3."""
    files = (benchmark.BENCH_EN, *((benchmark.HOLDOUT_V4,) if benchmark.freeze_committed() else ()))
    return [q["question"] for f in files if f.exists() for q in benchmark.load_jsonl(f)]


def queries_v5(model: str) -> list[str]:
    """Filter-2 item 7 (S5b): the holdout_v5 questions, for a first-stage lane of a dev-met path only (freeze part 2);
    refused unless both freeze parts are committed. Never part of queries(): other lanes never see v5."""
    import gpu
    lanes = gpu.v5_lanes()
    if not set(M3_LANES if model == "m3" else (model,)) & lanes:
        raise SystemExit(f"{model}: not a first-stage lane of a dev-met path {sorted(lanes)}; holdout_v5 is not embedded for it")
    return [q["question"] for q in gpu.v5_questions()]


def queries_v6(model: str) -> list[str]:
    """LLM-1 item 7: the holdout_v6 questions, for a T48 first-stage lane only, refused unless both LLM1_freeze.json parts
    are committed and a config is picked. Stored under llm1.V6_EMB (sealed), never in index/embeddings/."""
    import llm1
    llm1._v6_guard()
    lanes = llm1.v6_lanes()
    if not set(M3_LANES if model == "m3" else (model,)) & lanes:
        raise SystemExit(f"{model}: not a T48 first-stage lane {sorted(lanes)}; holdout_v6 is not embedded for it")
    return [q["question"] for q in llm1.v6_questions()]


def queries() -> list[str]:
    if retrieve.MVP:
        return queries_v1()
    return queries_v1() + queries_v2() + queries_v3() + queries_v4()


def pending(want: dict[str, list[str]], have: dict) -> dict[str, list[str]]:
    """S8.3 cache: only texts whose hash is not stored yet."""
    return {kind: [t for t in texts if key(kind, t) not in have] for kind, texts in want.items()}


def load_store(path: Path) -> dict[str, list[float]]:
    if not path.exists():
        return {}
    return {r["sha"]: r["v"] for r in map(json.loads, path.read_text("utf-8").splitlines()) if r}


def append(path: Path, rows: list[tuple[str, list[float]]]) -> None:
    with path.open("a", encoding="utf-8", newline="\n") as f:
        for sha, v in rows:
            f.write(json.dumps({"sha": sha, "v": [round(float(x), 7) for x in v]}) + "\n")


def check_memory(name: str) -> None:
    """Refuse to load a model when memory is short instead of swapping (S8.1; live encoder: operator 2026-10-24).
    need_gb is the measured peak of the whole process (S9.2), so memory this process already holds counts too."""
    import psutil
    cfg = LOCAL.get(name) or LLAMA.get(name) or M3
    avail = (psutil.virtual_memory().available + psutil.Process().memory_info().rss) / GB
    if avail < cfg["need_gb"]:
        raise SystemExit(f"refusing to load {cfg['id']}: {avail:.1f} GB available to this process, "
                         f"needs {cfg['need_gb']} GB (close other programs and ask again)")


def run_local(name: str, todo: dict[str, list[str]], path: Path, meta: dict, probe: Path | None = None) -> None:
    import torch
    from sentence_transformers import SentenceTransformer
    cfg = LOCAL[name]
    check_memory(name)
    rev, lic = pinned(cfg["id"], meta)
    model = SentenceTransformer(cfg["id"], device=DEVICE, revision=rev,
                                model_kwargs={"torch_dtype": getattr(torch, cfg["dtype"])})
    model.max_seq_length = cfg["max_seq_length"]
    if cfg["prompts"] is not None:
        model.prompts = dict(cfg["prompts"])
    drift_check(name, probe or path, lambda ts: model.encode_query(ts, normalize_embeddings=True, show_progress_bar=False))
    meta.update({"model_id": cfg["id"], "revision": rev, "license": lic,
                 "dtype": cfg["dtype"], "max_seq_length": cfg["max_seq_length"],
                 "prompt_names": sorted(model.prompts), "dim": model.get_embedding_dimension()})
    print("prompts in use:", sorted(model.prompts))
    # S8.2: chunks (per representation) and questions longer than max_seq_length, counted over the full set
    chunks, tok, n = retrieve.load_chunks(), model.tokenizer, cfg["max_seq_length"]
    over = lambda kind, ts: sum(len(tok(model.prompts.get(kind, "") + t)["input_ids"]) > n for t in ts)  # noqa: E731
    meta["truncated_keys"] = sorted(key("document", t) for t in (retrieve.prefix_text(c, c["text"]) for c in chunks)
                                    if len(tok(model.prompts.get("document", "") + t)["input_ids"]) > n)
    meta["truncated"] = {"text": over("document", [c["text"] for c in chunks]),
                         "prefix": over("document", [retrieve.prefix_text(c, c["text"]) for c in chunks]),
                         "query": over("query", queries_v1())}  # S8.2 definition; S8/S9 results read it
    if queries_v2():
        meta["truncated_v2"] = {"query": over("query", queries_v2())}
    for kind, texts in todo.items():
        order = sorted(range(len(texts)), key=lambda i: len(texts[i]))  # similar lengths per batch
        for start in range(0, len(order), 8):
            idx = order[start:start + 8]
            batch = [texts[i] for i in idx]
            enc = model.encode_query if kind == "query" else model.encode_document
            vecs = enc(batch, batch_size=1 if len(batch[-1]) > 1500 else 8, normalize_embeddings=True,
                       show_progress_bar=False)
            append(path, [(key(kind, t), v) for t, v in zip(batch, vecs)])
            print(f"{kind}: {min(start + 8, len(order))}/{len(order)}", flush=True)


def peak_gb() -> float:
    """Dense-2.5: measured peak resident memory of this process."""
    if os.name == "nt":
        import psutil
        return round(psutil.Process().memory_info().peak_wset / 1024 ** 3, 2)
    import resource
    return round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024 ** 2, 2)


def gguf_path(name: str, revision: str | None = None) -> str:
    from huggingface_hub import hf_hub_download
    cfg = LLAMA[name]
    return hf_hub_download(cfg["id"], cfg["file"], revision=revision)


def pinned(repo: str, meta: dict) -> tuple[str, str | None]:
    """(revision, licence): a stored lane keeps the revision in its meta.json (GPU-1 item 3: new question files are
    embedded with the lane's recorded model); only a new lane asks the hub for its current commit."""
    if meta.get("revision"):
        return meta["revision"], meta.get("license")
    from huggingface_hub import model_info
    info = model_info(repo)
    return info.sha, (info.card_data or {}).get("license")


DRIFT_N, DRIFT_MIN_COS = 5, 0.9999


def drift_check(name: str, path: Path, encode) -> None:
    """GPU-1 item 3: before new questions are appended to a stored lane, re-embed DRIFT_N stored dev questions with
    this environment and refuse when a vector moved (packages may have changed since the lane was made)."""
    have = load_store(path)
    probe = [q for q in sorted(queries_v2()) if key("query", q) in have][:DRIFT_N]
    if not probe:
        return
    got = [list(map(float, v)) for v in encode(probe)]
    cos = lambda a, b: sum(x * y for x, y in zip(a, b)) / math.sqrt(sum(x * x for x in a) * sum(y * y for y in b))  # noqa: E731
    m = min(cos(g, have[key("query", q)]) for g, q in zip(got, probe))
    print(f"{name}: drift check min cosine {m:.6f} over {len(probe)} stored questions", flush=True)
    if m < DRIFT_MIN_COS:
        raise SystemExit(f"{name}: this environment does not reproduce the stored question vectors (min cosine {m:.6f})")


def llama_model(name: str, path: str):
    from llama_cpp import LLAMA_POOLING_TYPE_LAST, Llama
    cfg = LLAMA[name]
    return Llama(model_path=path, embedding=True, n_ctx=cfg["n_ctx"], n_batch=cfg["n_ctx"], n_ubatch=cfg["n_ctx"],
                 pooling_type=LLAMA_POOLING_TYPE_LAST, n_threads=8, verbose=False)  # 8: torch default here (S9.7)


def llama_embed(llm, text: str) -> list[float]:
    """One text, last-token pooling. The end-of-text token must be last (the HF Qwen3-Embedding tokenizer
    appends it); tokenize() does not add it, so it is appended here. Mirrors Llama.embed() otherwise."""
    import llama_cpp
    toks = llm.tokenize(text.encode("utf-8"), special=False)[: llm.n_batch - 1]
    if not toks or toks[-1] != llm.token_eos():
        toks.append(llm.token_eos())
    llama_cpp.llama_kv_self_clear(llm._ctx.ctx)
    llm._batch.reset()
    llm._batch.add_sequence(toks, 0, False)
    llm._ctx.decode(llm._batch)
    llm._batch.reset()
    v = llama_cpp.llama_get_embeddings_seq(llm._ctx.ctx, 0)[: llm.n_embd()]
    n = math.sqrt(sum(x * x for x in v))
    return [x / n for x in v]


def run_llama(name: str, todo: dict[str, list[str]], path: Path, meta: dict) -> None:
    cfg = LLAMA[name]
    check_memory(name)
    rev, lic = pinned(cfg["id"], meta)
    llm = llama_model(name, gguf_path(name, rev))
    drift_check(name, path, lambda ts: [llama_embed(llm, cfg["query"] + t) for t in ts])
    meta.update({"model_id": f"{cfg['id']}/{cfg['file']}", "revision": rev,
                 "license": lic, "dtype": "Q4_K_M", "max_seq_length": cfg["n_ctx"],
                 "prompt_names": ["query"], "dim": llm.n_embd(), "backend": "llama-cpp-python"})
    n = cfg["n_ctx"] - 1
    over = lambda kind, ts: sum(len(llm.tokenize((cfg[kind] + t).encode("utf-8"), add_bos=False)) > n for t in ts)  # noqa: E731
    chunks = retrieve.load_chunks()
    meta["truncated"] = {"prefix": over("document", [retrieve.prefix_text(c, c["text"]) for c in chunks]),
                         "query": over("query", queries_v1())}
    meta["truncated_v2"] = {"query": over("query", queries_v2())}
    meta["truncated_keys"] = sorted(key("document", t) for t in (retrieve.prefix_text(c, c["text"]) for c in chunks)
                                    if len(llm.tokenize(t.encode("utf-8"), add_bos=False)) > n)
    for kind, texts in todo.items():
        for i, t in enumerate(sorted(texts, key=len)):
            append(path, [(key(kind, t), llama_embed(llm, cfg[kind] + t))])
            if i % 25 == 0 or i == len(texts) - 1:
                print(f"{kind}: {i + 1}/{len(texts)}", flush=True)


def m3_parts(tok, model, heads, text: str):
    """Dense-2.1: bge-m3 sparse weights {token id: weight} and normalized multi-vectors (FlagEmbedding method)."""
    import torch
    enc = tok(text, return_tensors="pt", truncation=True, max_length=M3["max_seq_length"]).to(model.device)
    with torch.inference_mode():
        h = model(**enc).last_hidden_state[0]
        w = torch.relu(heads["sparse"](h)).squeeze(-1)
        cv = torch.nn.functional.normalize(heads["colbert"](h[1:]), dim=-1)
        dense = torch.nn.functional.normalize(h[0], dim=-1)
    skip = {tok.cls_token_id, tok.eos_token_id, tok.pad_token_id, tok.unk_token_id}
    sparse: dict[int, float] = {}
    for i, x in zip(enc["input_ids"][0].tolist(), w.tolist()):
        if i not in skip and x > 0:
            sparse[i] = max(sparse.get(i, 0.0), x)
    return sparse, cv.half().cpu(), dense.cpu()


def sparse_score(q: dict, d: dict) -> float:
    return sum(w * d[t] for t, w in q.items() if t in d)


def colbert_score(q, d) -> float:
    return float((q.float() @ d.float().T).max(dim=1).values.mean())


def run_m3(todo_q: list[str], meta: dict, out: Path = OUT, lanes: tuple = M3_LANES) -> None:
    """Dense-2.2: per question, the score of every visible chunk (prefix) for both lanes; text never stored."""
    import torch
    from huggingface_hub import hf_hub_download
    from transformers import AutoModel, AutoTokenizer
    check_memory("m3")
    tok = AutoTokenizer.from_pretrained(M3["id"], revision=M3["revision"])
    model = AutoModel.from_pretrained(M3["id"], revision=M3["revision"], torch_dtype=torch.float32).eval().to(DEVICE)
    heads = {}
    for name, dim in (("sparse", 1), ("colbert", 1024)):  # `dim`, not `out`: `out` is the store path used below
        lin = torch.nn.Linear(1024, dim)
        lin.load_state_dict(torch.load(hf_hub_download(M3["id"], f"{name}_linear.pt", revision=M3["revision"]),
                                       map_location="cpu"))
        heads[name] = lin.eval().to(DEVICE)
    chunks = retrieve.load_chunks()
    docs = {key("document", t): m3_parts(tok, model, heads, t)
            for t in sorted({retrieve.prefix_text(c, c["text"]) for c in chunks})}
    print("documents:", len(docs), flush=True)
    # Dense-2 fidelity check: the CLS vector of this pass vs the stored S8 bge-m3 dense vector (bf16 vs fp32)
    stored = load_store(OUT / "bge-m3" / "vectors.jsonl")
    cos = [float(torch.dot(d[2], torch.tensor(stored[k]) / torch.tensor(stored[k]).norm())) for k, d in list(docs.items())[:8]]
    meta["dense_check_min_cos"] = round(min(cos), 4)
    print("dense check min cosine:", meta["dense_check_min_cos"], flush=True)
    if min(cos) < 0.99:
        raise SystemExit("bge-m3 pass does not reproduce the stored dense vectors; check revision / inputs")
    docs = {k: (sp, cv) for k, (sp, cv, _) in docs.items()}
    stored_q = retrieve.load_scores("m3-colbert") if (OUT / "m3-colbert" / "scores.jsonl").exists() else {}
    probe = [q for q in sorted(queries_v2()) if key("query", q) in stored_q][:2]  # GPU-1 item 3 drift check
    for q in probe:
        sq, cq, _ = m3_parts(tok, model, heads, q)
        d = max(abs(colbert_score(cq, c) - stored_q[key("query", q)][k]) for k, (_, c) in docs.items())
        print(f"m3: drift check max |delta| colbert {d:.6f}", flush=True)
        if d > 1e-3:
            raise SystemExit(f"m3: this environment does not reproduce the stored colbert scores (max |delta| {d:.6f})")
    n = M3["max_seq_length"]
    meta.update({"corpus": retrieve.corpus_hash(chunks), "model_id": M3["id"], "revision": M3["revision"], "license": "mit", "dtype": "float32", "colbert_dtype": "float16",
                 "max_seq_length": n, "heads": ["sparse_linear.pt", "colbert_linear.pt"],
                 "truncated": {"prefix": sum(len(tok(retrieve.prefix_text(c, c["text"]))["input_ids"]) > n for c in chunks)}})
    files = {lane: (out / lane / "scores.jsonl").open("a", encoding="utf-8", newline="\n") for lane in lanes}
    for i, q in enumerate(todo_q):
        sq, cq, _ = m3_parts(tok, model, heads, q)
        qk = key("query", q)
        for lane, f in files.items():
            f.write(json.dumps({"sha": qk, "s": {d: round(sparse_score(sq, s) if lane == "m3-sparse" else colbert_score(cq, c), 6)
                                                 for d, (s, c) in docs.items()}}) + "\n")
        if i % 50 == 0 or i == len(todo_q) - 1:
            print(f"query: {i + 1}/{len(todo_q)}", flush=True)
    for f in files.values():
        f.close()


# Rerank.1: local cross-encoders; scores per (question, chunk) pair are cached by hash, never text.
# Weights and custom code are pinned by sha; nothing here calls the network (HF_HUB_OFFLINE=1, local_files_only).
RR_OUT = retrieve.INDEX / "rerank"  # index/rerank unless DEXRAG_MVP (index_mvp3: the host mxbai pass)
REVIEWS = ROOT / "reviews"
RR_REVIEW = "2026-10-25-Rerank-code-review.md"  # one combined code review (gte-rr, jina-rr)
RR_MAXLEN, RR_BATCH, RR_THREADS = 512, 16, 4  # constants (Rerank.0); RR_THREADS: torch threads of the converter only
RR_GPU_NODE = "/dev/dri/renderD128"
RR_GPU_OK = ("gnome-shell", "Xwayland", "mutter*", "ibus*", "ptyxis")  # desktop processes that may hold the render node
RR_QUERY_MAX = 256  # a query of this many tokens or more is refused, never cut (only the chunk is cut)
RR_NEED_GUESS = 4.0  # memory gate before the first measurement (the live limit itself)
RERANK = {
    "bge-rr-m3": {"id": "BAAI/bge-reranker-v2-m3", "revision": "953dc6f6f85a1b2dbfca4c34a2796e7dde08d41e",
                  "custom_code": False, "license": "apache-2.0", "params": 568e6},
    "gte-rr": {"id": "Alibaba-NLP/gte-multilingual-reranker-base", "revision": "8215cf04918ba6f7b6a62bb44238ce2953d8831c",
               "custom_code": True, "code_id": "Alibaba-NLP/new-impl", "license": "apache-2.0", "params": 306e6,
               "code_revision": "40ced75c3017eb27626c9d4ea981bde21a2662f4",
               "code_sha256": {"configuration.py": "3411088045ffb8a9a0aa9936eae275896b39983a2ee5b08f091b44e6289e4fe4",
                               "modeling.py": "374670b416fcc82f081c9cd28b5fd61c2bd91bbe18eb4798fcc48a81f9c250a0"},
               "shim": "get_extended_attention_mask"},  # removed from transformers 5.20.2, called by new-impl modeling.py:917
    "jina-rr": {"id": "jinaai/jina-reranker-v2-base-multilingual", "revision": "9cfeff2df7d40d1b78e75e5e9cebec92a99813c9",
                "custom_code": True, "code_id": "jinaai/jina-reranker-v2-base-multilingual", "license": "cc-by-nc-4.0",
                "params": 278e6, "code_revision": "9cfeff2df7d40d1b78e75e5e9cebec92a99813c9",
                "kwargs": {"use_flash_attn": False, "use_safetensors": True},  # used only if the skip is ever lifted
                "skipped": "incompatible with transformers 5.20.2 (einops missing, create_position_ids_from_input_ids moved)"},
}
# Rerank.1 conversion check (triage F1): invented (question, relevant, irrelevant) triples, never read from the benchmarks or chunks.
RR_CHECK_TRIPLES = (
    ("伺服驅動器的額定扭力是多少？", "此伺服驅動器的額定扭力為 2.4 N·m，瞬間最大扭力為 7.2 N·m。", "辦公室的午餐時間是中午十二點到下午一點。"),
    ("What is the default CAN bitrate?", "The CAN bus runs at a default bitrate of 1 Mbit/s and can be lowered to 250 kbit/s.",
     "The cafeteria opens at noon and serves rice and soup."),
    ("編碼器的解析度是幾位元？", "本驅動器搭配 19 位元絕對式編碼器，每圈可分辨 524288 個位置。", "明天台北的天氣預報是多雲時晴。"),
    ("What supply voltage does the drive need?", "The drive is powered from a 48 V DC supply and tolerates 36 to 56 V.",
     "The company picnic is scheduled for the first Saturday of May."),
    ("驅動器過溫時會顯示什麼警告？", "當驅動器內部溫度超過 90 度時，會發出過溫警告並停止輸出。", "這本小說的主角是一位住在海邊的老漁夫。"),
    ("How is the node ID of the drive chosen?", "The node ID is chosen with a parameter and takes effect after the next power cycle.",
     "Parking spaces for visitors are on the second floor of the garage."),
    ("馬達的額定轉速是多少 rpm？", "馬達的額定轉速為 3000 rpm，最高轉速為 4000 rpm。", "公司的年度旅遊每年十月舉行。"),
    ("What is the maximum continuous output current?", "The maximum continuous output current is 20 A, and the peak current is 60 A for one second.",
     "Please submit your travel expense report before the end of the month."),
)
# GPU-1 item 3: new GPU lanes (sentence-transformers, prompts from the card's config: query prompt, no document prompt)
GPU_DENSE = {
 "qwen3-4b-bf16": {
  "id": "Qwen/Qwen3-Embedding-4B",
  "revision": "5cf2132abc99cad020ac570b19d031efec650f2b",
  "dtype": "bfloat16",
  "license": "apache-2.0",
  "params": 4021774336
 },
 "qwen3-8b-bf16": {
  "id": "Qwen/Qwen3-Embedding-8B",
  "revision": "1d8ad4ca9b3dd8059ad90a75d4983776a23d44af",
  "dtype": "bfloat16",
  "license": "apache-2.0",
  "params": 7567295488
 }
}
# GPU-1 item 4: causal rerankers, written from the cards and the reference code at the pinned commits (sources) before
# any run; never changed after a score is seen. A pair is the segments tokenized one by one (add_special_tokens off,
# BOS first when `bos`), `{query}` / `{doc}` / `{instruction}` filled; only segment `cut` (the chunk) is cut from its end.
# Stored score: logit(positive) - logit(negative), or logit(positive) when negative is None.
CAUSAL = {
 "qwen3-rr-0.6b": {
  "id": "Qwen/Qwen3-Reranker-0.6B",
  "revision": "e61197ed45024b0ed8a2d74b80b4d909f1255473",
  "license": "apache-2.0",
  "params": 595776512,
  "segments": [
   "<|im_start|>system\nJudge whether the Document meets the requirements based on the Query and the Instruct provided. Note that the answer can only be \"yes\" or \"no\".<|im_end|>\n<|im_start|>user\n",
   "<Instruct>: {instruction}\n<Query>: {query}\n<Document>: {doc}",
   "<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n"
  ],
  "cut": 1,
  "bos": False,
  "instruction": "Given a web search query, retrieve relevant passages that answer the query",
  "positive": "yes",
  "negative": "no",
  "card_route": "transformers snippet",
  "sources": [
   "https://huggingface.co/Qwen/Qwen3-Reranker-0.6B/raw/e61197ed45024b0ed8a2d74b80b4d909f1255473/README.md",
   "https://huggingface.co/Qwen/Qwen3-Reranker-0.6B/raw/e61197ed45024b0ed8a2d74b80b4d909f1255473/config.json",
   "https://huggingface.co/Qwen/Qwen3-Reranker-0.6B/raw/e61197ed45024b0ed8a2d74b80b4d909f1255473/chat_template.jinja",
   "https://huggingface.co/Qwen/Qwen3-Reranker-0.6B/raw/e61197ed45024b0ed8a2d74b80b4d909f1255473/1_LogitScore/config.json",
   "https://huggingface.co/Qwen/Qwen3-Reranker-0.6B/raw/e61197ed45024b0ed8a2d74b80b4d909f1255473/config_sentence_transformers.json",
   "https://huggingface.co/Qwen/Qwen3-Reranker-0.6B/raw/e61197ed45024b0ed8a2d74b80b4d909f1255473/tokenizer_config.json"
  ]
 },
 "qwen3-rr-4b": {
  "id": "Qwen/Qwen3-Reranker-4B",
  "revision": "22e683669bc0f0bd69640a1354a6d0aebcfeede5",
  "license": "apache-2.0",
  "params": 4021784576,
  "segments": [
   "<|im_start|>system\nJudge whether the Document meets the requirements based on the Query and the Instruct provided. Note that the answer can only be \"yes\" or \"no\".<|im_end|>\n<|im_start|>user\n",
   "<Instruct>: {instruction}\n<Query>: {query}\n<Document>: {doc}",
   "<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n"
  ],
  "cut": 1,
  "bos": False,
  "instruction": "Given a web search query, retrieve relevant passages that answer the query",
  "positive": "yes",
  "negative": "no",
  "card_route": "transformers snippet",
  "sources": [
   "https://huggingface.co/Qwen/Qwen3-Reranker-4B/raw/22e683669bc0f0bd69640a1354a6d0aebcfeede5/README.md",
   "https://huggingface.co/Qwen/Qwen3-Reranker-4B/raw/22e683669bc0f0bd69640a1354a6d0aebcfeede5/config.json",
   "https://huggingface.co/Qwen/Qwen3-Reranker-4B/raw/22e683669bc0f0bd69640a1354a6d0aebcfeede5/chat_template.jinja",
   "https://huggingface.co/Qwen/Qwen3-Reranker-4B/raw/22e683669bc0f0bd69640a1354a6d0aebcfeede5/1_LogitScore/config.json",
   "https://huggingface.co/Qwen/Qwen3-Reranker-4B/raw/22e683669bc0f0bd69640a1354a6d0aebcfeede5/config_sentence_transformers.json",
   "https://huggingface.co/Qwen/Qwen3-Reranker-4B/raw/22e683669bc0f0bd69640a1354a6d0aebcfeede5/tokenizer_config.json"
  ]
 },
 "qwen3-rr-8b": {
  "id": "Qwen/Qwen3-Reranker-8B",
  "revision": "77d193c791ed757ca307ee72715aa132723da912",
  "license": "apache-2.0",
  "params": 8188548096,
  "segments": [
   "<|im_start|>system\nJudge whether the Document meets the requirements based on the Query and the Instruct provided. Note that the answer can only be \"yes\" or \"no\".<|im_end|>\n<|im_start|>user\n",
   "<Instruct>: {instruction}\n<Query>: {query}\n<Document>: {doc}",
   "<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n"
  ],
  "cut": 1,
  "bos": False,
  "instruction": "Given a web search query, retrieve relevant passages that answer the query",
  "positive": "yes",
  "negative": "no",
  "card_route": "transformers snippet",
  "sources": [
   "https://huggingface.co/Qwen/Qwen3-Reranker-8B/raw/77d193c791ed757ca307ee72715aa132723da912/README.md",
   "https://huggingface.co/Qwen/Qwen3-Reranker-8B/raw/77d193c791ed757ca307ee72715aa132723da912/config.json",
   "https://huggingface.co/Qwen/Qwen3-Reranker-8B/raw/77d193c791ed757ca307ee72715aa132723da912/chat_template.jinja",
   "https://huggingface.co/Qwen/Qwen3-Reranker-8B/raw/77d193c791ed757ca307ee72715aa132723da912/1_LogitScore/config.json",
   "https://huggingface.co/Qwen/Qwen3-Reranker-8B/raw/77d193c791ed757ca307ee72715aa132723da912/config_sentence_transformers.json",
   "https://huggingface.co/Qwen/Qwen3-Reranker-8B/raw/77d193c791ed757ca307ee72715aa132723da912/tokenizer_config.json"
  ]
 },
 "mxbai-rr-base": {
  "id": "mixedbread-ai/mxbai-rerank-base-v2",
  "revision": "3ea9d4dffa7d12a4f366be8e275c349de9fc9865",
  "license": "apache-2.0",
  "params": 494032768,
  "segments": [
   "<|im_start|>system\nYou are Qwen, created by Alibaba Cloud. You are a helpful assistant.<|im_end|>\n<|im_start|>user\n",
   "query: {query}",
   "\n",
   "document: {doc}",
   "\n",
   "You are a search relevance expert who evaluates how well documents match search queries. For each query-document pair, carefully analyze the semantic relationship between them, then provide your binary relevance judgment (0 for not relevant, 1 for relevant).\nRelevance:",
   "<|im_end|>\n<|im_start|>assistant\n"
  ],
  "cut": 3,
  "bos": False,
  "instruction": None,
  "positive": "1",
  "negative": "0",
  "card_route": "mxbai-rerank package MxbaiRerankV2 (8e709dca)",
  "sources": [
   "https://huggingface.co/mixedbread-ai/mxbai-rerank-base-v2/raw/3ea9d4dffa7d12a4f366be8e275c349de9fc9865/README.md",
   "https://huggingface.co/mixedbread-ai/mxbai-rerank-base-v2/raw/3ea9d4dffa7d12a4f366be8e275c349de9fc9865/config.json",
   "https://huggingface.co/mixedbread-ai/mxbai-rerank-base-v2/raw/3ea9d4dffa7d12a4f366be8e275c349de9fc9865/chat_template.jinja",
   "https://huggingface.co/mixedbread-ai/mxbai-rerank-base-v2/raw/3ea9d4dffa7d12a4f366be8e275c349de9fc9865/1_LogitScore/config.json",
   "https://huggingface.co/mixedbread-ai/mxbai-rerank-base-v2/raw/3ea9d4dffa7d12a4f366be8e275c349de9fc9865/tokenizer_config.json",
   "https://huggingface.co/mixedbread-ai/mxbai-rerank-base-v2/resolve/3ea9d4dffa7d12a4f366be8e275c349de9fc9865/vocab.json ('1'=16,'0'=15)"
  ]
 },
 "mxbai-rr-large": {
  "id": "mixedbread-ai/mxbai-rerank-large-v2",
  "revision": "ca7e1ee484c37c0ddd8d178a9a5c33cec575c5e6",
  "license": "apache-2.0",
  "params": 1543714304,
  "segments": [
   "<|im_start|>system\nYou are Qwen, created by Alibaba Cloud. You are a helpful assistant.<|im_end|>\n<|im_start|>user\n",
   "query: {query}",
   "\n",
   "document: {doc}",
   "\n",
   "You are a search relevance expert who evaluates how well documents match search queries. For each query-document pair, carefully analyze the semantic relationship between them, then provide your binary relevance judgment (0 for not relevant, 1 for relevant).\nRelevance:",
   "<|im_end|>\n<|im_start|>assistant\n"
  ],
  "cut": 3,
  "bos": False,
  "instruction": None,
  "positive": "1",
  "negative": "0",
  "card_route": "mxbai-rerank package MxbaiRerankV2 (8e709dca)",
  "sources": [
   "https://huggingface.co/mixedbread-ai/mxbai-rerank-large-v2/raw/ca7e1ee484c37c0ddd8d178a9a5c33cec575c5e6/README.md",
   "https://huggingface.co/mixedbread-ai/mxbai-rerank-large-v2/raw/ca7e1ee484c37c0ddd8d178a9a5c33cec575c5e6/config.json",
   "https://huggingface.co/mixedbread-ai/mxbai-rerank-large-v2/raw/ca7e1ee484c37c0ddd8d178a9a5c33cec575c5e6/chat_template.jinja",
   "https://huggingface.co/mixedbread-ai/mxbai-rerank-large-v2/raw/ca7e1ee484c37c0ddd8d178a9a5c33cec575c5e6/1_LogitScore/config.json",
   "https://huggingface.co/mixedbread-ai/mxbai-rerank-large-v2/raw/ca7e1ee484c37c0ddd8d178a9a5c33cec575c5e6/tokenizer_config.json",
   "https://huggingface.co/mixedbread-ai/mxbai-rerank-large-v2/resolve/ca7e1ee484c37c0ddd8d178a9a5c33cec575c5e6/vocab.json ('1'=16,'0'=15)"
  ]
 },
 "bge-rr-gemma": {
  "id": "BAAI/bge-reranker-v2-gemma",
  "revision": "1787044f8b6fb740a9de4557c3a12377f84d9e17",
  "license": "apache-2.0",
  "params": 2506172416,
  "segments": [
   "A: {query}",
   "\n",
   "B: {doc}",
   "\n",
   "Given a query A and a passage B, determine whether the passage contains an answer to the query by providing a prediction of either 'Yes' or 'No'."
  ],
  "cut": 2,
  "bos": True,
  "instruction": None,
  "positive": "Yes",
  "negative": None,
  "card_route": "FlagEmbedding decoder_only base.py (fd1a2bdf)",
  "sources": [
   "https://huggingface.co/BAAI/bge-reranker-v2-gemma/raw/1787044f8b6fb740a9de4557c3a12377f84d9e17/README.md",
   "https://huggingface.co/BAAI/bge-reranker-v2-gemma/raw/1787044f8b6fb740a9de4557c3a12377f84d9e17/config.json",
   "https://huggingface.co/BAAI/bge-reranker-v2-gemma/raw/1787044f8b6fb740a9de4557c3a12377f84d9e17/tokenizer_config.json",
   "https://huggingface.co/BAAI/bge-reranker-v2-gemma/resolve/1787044f8b6fb740a9de4557c3a12377f84d9e17/tokenizer.json (Yes=3553, ▁Yes=6287, \\n=108, <bos>=2, <pad>=0)",
   "https://github.com/FlagOpen/FlagEmbedding/blob/fd1a2bdf69488ffebe0327999d4400d8c8058a0b/FlagEmbedding/inference/reranker/decoder_only/base.py",
   "https://github.com/FlagOpen/FlagEmbedding/blob/fd1a2bdf69488ffebe0327999d4400d8c8058a0b/FlagEmbedding/abc/inference/AbsReranker.py"
  ]
 }
}
SETS = {"dev": benchmark.BENCH_V2, "holdout_v2": benchmark.HOLDOUT_V2, "holdout_v3": benchmark.HOLDOUT_V3,
        "dev_en": benchmark.BENCH_EN, "holdout_v4": benchmark.HOLDOUT_V4}  # the last two exist after Benchmark-5
pair_key = retrieve.pair_key


def ir_info(name: str) -> dict:
    """ov/ir_sha256.json written at conversion: openvino version and the sha256 of model.xml and model.bin ({} if absent)."""
    p = RR_OUT / name / "ov" / "ir_sha256.json"
    return json.loads(p.read_text("utf-8")) if p.exists() else {}


def rr_config(name: str) -> dict:
    """Everything that changes a score. Imports nothing: the openvino version comes from ir_sha256.json."""
    cfg, ir = RERANK[name], ir_info(name)
    return {"revision": cfg["revision"], "code_revision": cfg.get("code_revision"), "max_length": RR_MAXLEN,
            "truncation": "only_second", "representation": "prefix", "activation": "identity", "shim": cfg.get("shim"),
            "backend": "openvino-" + ir["openvino"] if ir else None, "device": "GPU", "precision": "f16",
            "ir_sha256": {k: ir[k] for k in ("model.xml", "model.bin")} if ir else None,
            "batch": RR_BATCH, "padding": "longest-in-batch"}


def rr_settings(name: str) -> str:
    """Hash of everything that changes a score: a store made with other settings is refused."""
    return hashlib.sha256(json.dumps(rr_config(name), sort_keys=True).encode()).hexdigest()


def rr_meta(name: str, chunks: list[dict] | None = None, stamp: bool = False) -> dict:
    """meta.json of a score store; refuses other `settings` or (when chunks are given) another `corpus`."""
    p = RR_OUT / name / "meta.json"
    meta = json.loads(p.read_text("utf-8")) if p.exists() else {}
    if (RR_OUT / name / "scores.jsonl").exists() and "settings" not in meta:
        raise SystemExit(f"{name}: scores.jsonl without settings in meta.json; refusing to use it")
    want = {"settings": rr_settings(name)} | ({"corpus": retrieve.corpus_hash(chunks)} if chunks is not None else {})
    for k, v in want.items():
        if k in meta and meta[k] != v:
            raise SystemExit(f"{name}: stored rerank scores were made with other {k} ({meta[k][:8]} vs {v[:8]}); "
                             "re-score into a clean index/rerank/<model>/")
    if stamp:  # device_name / device_architecture, recorded at conversion and by item 0, stay in meta
        cfg = RERANK[name]
        meta.update(want | rr_config(name) | {"model_id": cfg["id"], "license": cfg["license"], "params": cfg["params"],
                                              "custom_code": cfg["custom_code"]})
    return meta


def rr_save(name: str, meta: dict) -> None:
    (RR_OUT / name).mkdir(parents=True, exist_ok=True)
    (RR_OUT / name / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, sort_keys=True, indent=1) + "\n", "utf-8")


def load_rr(name: str, chunks: list[dict] | None = None) -> dict[str, tuple[float, bool]]:
    """pair key -> (raw logit, truncated). Refuses a store with other settings or another chunk set."""
    rr_meta(name, chunks)
    path = RR_OUT / name / "scores.jsonl"
    if not path.exists():
        return {}
    return {r["k"]: (r["s"], bool(r.get("t"))) for r in map(json.loads, path.read_text("utf-8").splitlines()) if r}


def rr_append(name: str, rows: list[tuple[str, float, bool]]) -> None:
    (RR_OUT / name).mkdir(parents=True, exist_ok=True)
    with (RR_OUT / name / "scores.jsonl").open("a", encoding="utf-8", newline="\n") as f:
        for k, s, t in rows:
            f.write(json.dumps({"k": k, "s": s} | ({"t": 1} if t else {})) + "\n")


def rr_summary(name: str, chunks: list[dict]) -> dict:
    """Truncation counts and the keys of truncated chunks, recomputed from the store into meta.json."""
    store = load_rr(name, chunks)
    if not all(math.isfinite(x) for x, _ in store.values()):
        raise SystemExit(f"{name}: the store holds a non-finite score; refusing to use it")
    meta = rr_meta(name, chunks, stamp=True)
    meta.update(n_pairs=len(store), truncated_pairs=sum(t for _, t in store.values()),
                truncated_keys=sorted({k[64:] for k, (_, t) in store.items() if t}))  # chunk key = second half of the pair key
    rr_save(name, meta)
    return meta


def _sha(p: Path) -> str:
    with p.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def hf_snapshot(repo: str, sha: str) -> Path:
    hub = Path(os.environ.get("HF_HUB_CACHE") or Path(os.environ.get("HF_HOME") or "~/.cache/huggingface").expanduser() / "hub")
    p = hub / ("models--" + repo.replace("/", "--")) / "snapshots" / sha
    if not p.is_dir():
        raise SystemExit(f"{repo}@{sha[:8]} is not in the local Hugging Face cache (runs are offline)")
    return p


def stage_code(name: str) -> dict[str, str]:
    """Rerank.1 (1)+(3): copy the custom code files at the pinned sha to index/rerank/<model>/code/ and record their sha256."""
    cfg = RERANK[name]
    src = hf_snapshot(cfg["code_id"], cfg["code_revision"])
    sums = {f.name: _sha(f) for f in sorted(src.glob("*.py"))}
    if "code_sha256" in cfg and sums != cfg["code_sha256"]:
        raise SystemExit(f"{name}: code at {cfg['code_revision'][:8]} differs from the reviewed files; not staged")
    dst = RR_OUT / name / "code"
    dst.mkdir(parents=True, exist_ok=True)
    for f in sorted(src.glob("*.py")):
        shutil.copyfile(f, dst / f.name)
    meta = rr_meta(name)
    meta["code_sha256"] = sums
    rr_save(name, meta)
    return sums


def check_code(name: str) -> None:
    """Rerank.1 (2)+(3): custom code runs only if the review file exists and the staged files, the cache snapshot and
    meta.json all carry the reviewed sha256."""
    cfg = RERANK[name]
    if not (REVIEWS / RR_REVIEW).exists():
        raise SystemExit(f"{name}: custom code not reviewed ({REVIEWS / RR_REVIEW} missing); not loading it")
    if rr_meta(name).get("code_sha256") != cfg.get("code_sha256"):
        stage_code(name)
    staged = {f.name: _sha(f) for f in sorted((RR_OUT / name / "code").glob("*.py"))}
    snap = {f.name: _sha(f) for f in sorted(hf_snapshot(cfg["code_id"], cfg["code_revision"]).glob("*.py"))}
    if not staged or not (staged == snap == cfg["code_sha256"] == rr_meta(name).get("code_sha256")):
        raise SystemExit(f"{name}: custom code differs from the reviewed sha256; not loading it")


def _extended_mask(self, attention_mask, input_shape=None, device=None, dtype=None):
    """BERT semantics of the method transformers 5.20.2 removed (new-impl modeling.py:917 calls it)."""
    import torch
    dtype = dtype or self.dtype
    if attention_mask.dim() == 2:
        m = attention_mask[:, None, None, :]
    elif attention_mask.dim() == 3:
        m = attention_mask[:, None, :, :]
    else:
        raise ValueError(f"attention_mask must have 2 or 3 dimensions, got {attention_mask.dim()}")
    return (1.0 - m.to(dtype)) * torch.finfo(dtype).min


def shim_mask(model) -> None:
    for mod in model.modules():
        if type(mod).__name__ == "NewModel" and not hasattr(type(mod), "get_extended_attention_mask"):
            type(mod).get_extended_attention_mask = _extended_mask


def _igpu(core) -> tuple[str, str]:
    """(FULL_DEVICE_NAME, DEVICE_ARCHITECTURE) of the Intel GPU; no GPU or a non-Intel one is refused (no CPU fallback)."""
    if "GPU" not in core.available_devices:
        raise SystemExit(f"no OpenVINO GPU device (found {core.available_devices}); the reranker runs on the Intel iGPU only")
    name = core.get_property("GPU", "FULL_DEVICE_NAME")
    if "Intel" not in name:
        raise SystemExit(f"GPU device is {name!r}, not an Intel GPU; refusing")
    return name, str(core.get_property("GPU", "DEVICE_ARCHITECTURE"))


class OvModel:
    """The compiled IR called like the torch model: model(input_ids=, attention_mask=).logits as a numpy array.
    Single-threaded use only: one infer request, no lock."""

    def __init__(self, xml: Path):
        import openvino as ov
        core = ov.Core()
        self.device_name, self.device_architecture = _igpu(core)
        self.cm = core.compile_model(str(xml), "GPU", {"INFERENCE_PRECISION_HINT": "f16"})

    def __call__(self, input_ids, attention_mask):
        import numpy as np
        out = self.cm({"input_ids": input_ids, "attention_mask": attention_mask})[self.cm.output(0)]
        return types.SimpleNamespace(logits=np.array(out))


def ir_hashes(name: str) -> dict:
    return {f: _sha(RR_OUT / name / "ov" / f) for f in ("model.xml", "model.bin")}


def reranker(name: str):
    """(tokenizer, OvModel): the pinned weights' OpenVINO IR (embed.py --rerank-convert) on the Intel iGPU, f16;
    the tokenizer from the local cache at the pinned revision only. Imports openvino here, i.e. on a store miss only."""
    os.environ["HF_HUB_OFFLINE"] = "1"
    cfg = RERANK[name]
    if cfg.get("skipped"):
        raise SystemExit(f"{name} is skipped: {cfg['skipped']}")
    ir = RR_OUT / name / "ov"
    if not (ir / "model.xml").exists():
        raise SystemExit(f"{name}: no OpenVINO IR at {ir}; run embed.py --rerank-convert {name} first")
    info = ir_info(name)
    if not info or ir_hashes(name) != {k: info.get(k) for k in ("model.xml", "model.bin")}:
        raise SystemExit(f"{name}: the IR in {ir} does not match ir_sha256.json; refusing to load it")
    if (rr_meta(name).get("conversion_check") or {}).get("ok") is not True:  # fail closed: an unfinished or failed conversion
        raise SystemExit(f"{name}: the IR has no passed conversion_check in meta.json; refusing to load it")
    check_memory_gb(cfg["id"], (rr_meta(name).get("live") or {}).get("need_gb", RR_NEED_GUESS))
    from transformers import AutoTokenizer
    tok = AutoTokenizer.from_pretrained(cfg["id"], revision=cfg["revision"], local_files_only=True)
    return tok, OvModel(ir / "model.xml")


def rr_encode(tok, queries: list[str], docs: list[str], max_length: int | None = None):
    """Tokenize pairs to max_length cutting only the chunk (second sequence); returns the batch (numpy) and, per pair,
    whether the chunk was cut. A query of RR_QUERY_MAX tokens or more is refused."""
    if max(len(x) for x in tok(list(set(queries)))["input_ids"]) >= RR_QUERY_MAX:
        raise ValueError(f"a query has {RR_QUERY_MAX} tokens or more; refusing to cut it")
    max_length = max_length or RR_MAXLEN
    full = tok(queries, docs)["input_ids"]
    enc = tok(queries, docs, truncation="only_second", max_length=max_length, padding=True, return_tensors="np")
    return enc, [len(x) > max_length for x in full]


def rr_score(tok, model, pairs: list[tuple[str, str]], max_length: int | None = None) -> list[tuple[float, bool]]:
    """(raw logit rounded to 6 decimals, chunk truncated) per pair, in input order; batches of RR_BATCH, pairs sorted
    by chunk length. A non-finite logit raises before anything is returned (so nothing is stored)."""
    order = sorted(range(len(pairs)), key=lambda i: len(pairs[i][1]))
    out: list = [None] * len(pairs)
    for s in range(0, len(order), RR_BATCH):
        idx = order[s:s + RR_BATCH]
        enc, cut = rr_encode(tok, [pairs[i][0] for i in idx], [pairs[i][1] for i in idx], max_length)
        logits = [float(x) for x in model(input_ids=enc["input_ids"], attention_mask=enc["attention_mask"]).logits[:, 0]]
        if not all(math.isfinite(x) for x in logits):
            raise ValueError("non-finite rerank logit; nothing stored")
        for i, x, t in zip(idx, logits, cut):
            out[i] = (round(x, 6), t)
    return out


def _ranks(v) -> list[float]:
    """Average ranks (ties share the mean rank), for Spearman."""
    order = sorted(range(len(v)), key=lambda i: v[i])
    r, i = [0.0] * len(v), 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and v[order[j + 1]] == v[order[i]]:
            j += 1
        for k in range(i, j + 1):
            r[order[k]] = (i + j) / 2 + 1
        i = j + 1
    return r


def conversion_ok(torch_scores, ir_scores) -> tuple[bool, dict]:
    """Rerank.1 conversion check (triage F1). Each argument: one (relevant, irrelevant) score pair per triple. Passes when
    every value is finite, relevant > irrelevant on every triple for both, max |ir - torch| <= 0.1 and Spearman >= 0.99."""
    import numpy as np
    t, i = np.array(torch_scores, dtype=float), np.array(ir_scores, dtype=float)
    if t.shape != i.shape or t.ndim != 2 or t.shape[1] != 2 or not t.size:
        return False, {"error": f"bad shapes {t.shape} vs {i.shape}"}
    finite = bool(np.isfinite(t).all() and np.isfinite(i).all())
    ordered = lambda a: bool((a[:, 0] > a[:, 1]).all())  # noqa: E731
    max_abs = float(np.abs(i - t).max()) if finite else None
    rho = float(np.corrcoef(_ranks(t.ravel().tolist()), _ranks(i.ravel().tolist()))[0, 1]) if finite else None
    rho = None if rho is not None and math.isnan(rho) else rho  # constant scores
    ok = finite and ordered(t) and ordered(i) and max_abs <= 0.1 and rho is not None and rho >= 0.99
    return ok, {"finite": finite, "relevant_over_irrelevant_torch": ordered(t) if finite else False,
                "relevant_over_irrelevant_ir": ordered(i) if finite else False, "max_abs": max_abs, "spearman": rho,
                "n_triples": len(t)}


def convert_reranker(name: str) -> dict:
    """Rerank.1 (amendment B, own process): rebuild the model from its config with real initialisation, load the trained
    weights, check, convert to OpenVINO IR (weights f16) into index/rerank/<model>/ov/ (write-once), then check the IR on
    the Intel GPU against the torch model on the fixed triples. A failed check deletes the IR."""
    os.environ["HF_HUB_OFFLINE"] = "1"
    cfg = RERANK[name]
    if cfg.get("skipped"):
        raise SystemExit(f"{name} is skipped: {cfg['skipped']}")
    ir = RR_OUT / name / "ov"
    if (ir / "model.xml").exists():
        raise SystemExit(f"{name}: {ir / 'model.xml'} exists; the IR is write-once (a reconversion needs the operator)")
    meta = rr_meta(name)  # refuses a store made under other settings
    if "conversion_check" in meta:  # amendment B: one conversion attempt per model
        raise SystemExit(f"{name}: a conversion was already attempted ({meta['conversion_check'].get('ok')}); "
                         "another attempt needs the operator")
    meta["conversion_check"] = {"ok": False, "error": "attempt started, not finished"}  # stays if any check below exits
    rr_save(name, meta)
    if cfg["custom_code"]:
        check_code(name)
        meta = rr_meta(name) | {"conversion_check": meta["conversion_check"]}
    import importlib.metadata
    import gc
    import torch
    import openvino as ov
    from transformers import AutoModelForSequenceClassification, AutoTokenizer
    dev_name, dev_arch = _igpu(ov.Core())  # before any work
    torch.set_num_threads(RR_THREADS)
    kw = {"revision": cfg["revision"], "local_files_only": True}
    tok = AutoTokenizer.from_pretrained(cfg["id"], **kw)
    extra = {"trust_remote_code": True, "code_revision": cfg["code_revision"]} if cfg["custom_code"] else {}
    loaded = AutoModelForSequenceClassification.from_pretrained(cfg["id"], **kw, **extra, **cfg.get("kwargs", {}),
                                                                dtype=torch.float32).eval()
    model = AutoModelForSequenceClassification.from_config(loaded.config, trust_remote_code=cfg["custom_code"],
                                                           dtype=torch.float32).eval()
    miss, unexp = model.load_state_dict(loaded.state_dict(), strict=False)
    del loaded
    gc.collect()
    if miss or unexp:
        raise SystemExit(f"{name}: rebuilt model: missing {list(miss)[:5]}, unexpected {list(unexp)[:5]}")
    if cfg["custom_code"]:
        f = Path(sys.modules[type(model).__module__].__file__).resolve()
        if cfg["code_revision"] not in str(f.parent):
            raise SystemExit(f"{name}: the rebuilt class comes from {f}, not the pinned code revision")
    if cfg.get("shim"):
        shim_mask(model)
    for n, b in model.named_buffers():
        if not torch.isfinite(b.float()).all():
            raise SystemExit(f"{name}: buffer {n} is not finite")
        if n.endswith("position_ids") and not torch.equal(b.reshape(-1).long(), torch.arange(b.numel())):
            raise SystemExit(f"{name}: buffer {n} is not arange")
    q0, rel0, irr0 = RR_CHECK_TRIPLES[0]
    enc, _ = rr_encode(tok, [q0, q0], [rel0, irr0])
    example = {k: torch.from_numpy(enc[k]) for k in ("input_ids", "attention_mask")}

    def torch_model(input_ids, attention_mask):
        with torch.inference_mode():
            out = model(input_ids=torch.from_numpy(input_ids), attention_mask=torch.from_numpy(attention_mask))
        return types.SimpleNamespace(logits=out.logits.float().numpy())

    pairs = [(q, d) for q, rel, irr in RR_CHECK_TRIPLES for d in (rel, irr)]
    ok, nums = False, {}
    try:
        ir.mkdir(parents=True, exist_ok=True)
        ov.save_model(ov.convert_model(model, example_input=example), str(ir / "model.xml"))  # weights compressed to f16
        (ir / "ir_sha256.json").write_text(json.dumps({"openvino": importlib.metadata.version("openvino"), **ir_hashes(name)},
                                                      indent=1, sort_keys=True) + "\n", "utf-8")
        t_sc = [s for s, _ in rr_score(tok, torch_model, pairs)]
        i_sc = [s for s, _ in rr_score(tok, OvModel(ir / "model.xml"), pairs)]
        pair = lambda v: [v[k:k + 2] for k in range(0, len(v), 2)]  # noqa: E731
        ok, nums = conversion_ok(pair(t_sc), pair(i_sc))
        nums |= {"torch": pair(t_sc), "ir": pair(i_sc)}
    except BaseException as e:
        nums = nums or {"error": f"{type(e).__name__}: {e}"}
    meta["conversion_check"] = {"ok": ok, **nums}
    if not ok:
        shutil.rmtree(ir, ignore_errors=True)
        rr_save(name, meta)
        raise SystemExit(f"{name}: conversion check failed, IR deleted, model counts as skipped: {meta['conversion_check']}")
    meta |= {"device_name": dev_name, "device_architecture": dev_arch}
    rr_save(name, meta)
    print(name, meta["conversion_check"], dev_name, dev_arch)
    return meta["conversion_check"]


def run_rerank(name: str, pairs: list[tuple[str, str]], chunks: list[dict]) -> dict:
    """Score the (question, prefix text) pairs not stored yet; truncation summary into meta.json."""
    have = load_rr(name, chunks)
    todo = sorted({p for p in pairs if pair_key(*p) not in have}, key=lambda p: len(p[1]))
    print(f"{name}: to score {len(todo)} of {len(set(pairs))} pairs, stored {len(have)}", flush=True)
    if todo:
        tok, m = reranker(name)  # first: an unconverted model must not leave a stamped meta.json behind
        rr_save(name, rr_meta(name, chunks, stamp=True))
        for start in range(0, len(todo), 256):
            part = todo[start:start + 256]
            rr_append(name, [(pair_key(*p), s, t) for p, (s, t) in zip(part, rr_score(tok, m, part))])
            print(f"{name}: {min(start + 256, len(todo))}/{len(todo)}", flush=True)
    return rr_summary(name, chunks)


def check_memory_gb(model_id: str, need: float) -> None:
    import psutil
    avail = (psutil.virtual_memory().available + psutil.Process().memory_info().rss) / GB
    if avail < need:
        raise SystemExit(f"refusing to load {model_id}: {avail:.1f} GB available, needs {need} GB")


def mem_available_gb() -> float:
    with open("/proc/meminfo") as f:
        return next(int(x.split()[1]) for x in f if x.startswith("MemAvailable:")) / 1024 ** 2


def gpu_holders() -> list[str]:
    """comm names of the other processes holding the GPU render node open (scan of /proc/*/fd)."""
    out = set()
    for pid in filter(str.isdigit, os.listdir("/proc")):
        try:
            if int(pid) != os.getpid() and any(os.readlink(f"/proc/{pid}/fd/{fd}") == RR_GPU_NODE for fd in os.listdir(f"/proc/{pid}/fd")):
                out.add(Path(f"/proc/{pid}/comm").read_text().strip())
        except OSError:  # the process ended, or is not ours to inspect
            continue
    return sorted(out)


def rr_need_gb(peak: float, drop: float) -> tuple[float, str]:
    """Rerank.0 (b), amendment D: need_gb is the larger of the peak resident memory and the MemAvailable drop, rounded up to 0.1."""
    return math.ceil(round(max(peak, drop) * 10, 6)) / 10, "peak_gb" if peak >= drop else "drop_gb"


def measure_rerank(name: str) -> dict:
    """Rerank.0: on the seeded 50-question dev sample and the current answer path's candidates, the median added time
    per question for N = 10, 20, 50 (one warm-up batch; stops after the first N over retrieve.RR_LIVE_S), and the memory
    of one process that does what the live path does (loads the path's encoder(s), encodes the sample questions, loads
    the reranker IR on the iGPU, scores): peak resident memory and the drop of the system's MemAvailable (sampled every
    0.1 s from a 5 s baseline before the first encoder load); need_gb is the larger, rounded up. Also stores the sample's
    N = 20 scores when N = 20 was measured, and records the parity of per-question versus mixed batches (untimed).
    Run alone (no other GPU or model job), in a fresh process per model."""
    import statistics
    mp = RR_OUT / name / "meta.json"
    have_live = json.loads(mp.read_text("utf-8")).get("live") if mp.exists() else None
    if have_live:  # the eligibility table is frozen after the first measurement (spec item 0)
        raise SystemExit(f"{name}: live measurement already in meta.json ({have_live['median_s']}); it is frozen")
    load = os.getloadavg()[0]
    if load > 1.0:
        raise SystemExit(f"load average {load:.2f} > 1.0: a timing started on a busy machine is void; repeat when quiet")
    holders = gpu_holders()
    if [h for h in holders if not any(fnmatch.fnmatch(h, p) for p in RR_GPU_OK)]:
        raise SystemExit(f"{RR_GPU_NODE} is held by {holders}: another GPU job is running; item 0 is void until it ends")
    chunks = retrieve.load_chunks()
    rr_meta(name, chunks)  # refuses a store made under other settings; stamped after the reranker loads
    lanes = retrieve.path_dense()
    qs = [q["question"] for q in retrieve.rr_sample()]
    lane = retrieve.path_lane(chunks, lanes)
    cand = {q: [retrieve.prefix_text(c, c["text"]) for _, c in lane.search(q, max(retrieve.RERANK_N))] for q in qs}
    base = []
    for _ in range(50):  # 5 s baseline just before the first model load
        base.append(mem_available_gb())
        time.sleep(0.1)
    base_range = round(max(base) - min(base), 3)
    if base_range > 0.1:
        raise SystemExit(f"MemAvailable moved {base_range} GB during the 5 s baseline (> 0.1): the measurement is void; repeat when quiet")
    low, stop = [min(base)], threading.Event()

    def watch():
        while not stop.is_set():
            low[0] = min(low[0], mem_available_gb())
            stop.wait(0.1)

    threading.Thread(target=watch, daemon=True).start()
    encoders = [query_encoder(m) for m in lanes]
    for q in qs:
        for enc in encoders:
            enc(q)
    t0 = time.perf_counter()
    tok, model = reranker(name)
    load_s = round(time.perf_counter() - t0, 2)
    rr_save(name, rr_meta(name, chunks, stamp=True))  # before any score is appended (rr_summary needs settings)  # reranker load + IR hash check + compile
    t0 = time.perf_counter()
    rr_score(tok, model, [(qs[0], d) for d in cand[qs[0]][:RR_BATCH]])  # warm-up batch
    warmup_s = round(time.perf_counter() - t0, 2)
    secs, got, stopped = {}, {}, None
    for n in retrieve.RERANK_N:
        t = []
        got[n] = {}
        for q in qs:
            t0 = time.perf_counter()
            got[n][q] = rr_score(tok, model, [(q, d) for d in cand[q][:n]])
            t.append(time.perf_counter() - t0)
        secs[str(n)] = round(statistics.median(t), 3)
        if secs[str(n)] > retrieve.RR_LIVE_S:  # time grows with N: larger N are over the limit too, left unmeasured
            stopped = n
            break
    # parity (untimed): the first 10 questions' pairs in one mixed call, as run_rerank batches them, against the per-question scores
    pn = 20 if 20 in got else 10
    first = qs[:10]
    mixed = rr_score(tok, model, [(q, d) for q in first for d in cand[q][:pn]])
    ref, flips, k = [], 0, 0
    top = lambda v: min(range(len(v)), key=lambda i: (-v[i], i))  # noqa: E731
    for q in first:
        a, b = [s for s, _ in got[pn][q]], [s for s, _ in mixed[k:k + len(got[pn][q])]]
        k += len(a)
        ref += [abs(x - y) for x, y in zip(a, b)]
        flips += top(a) != top(b)
    parity = {"max_abs": max(ref), "top_rank_flips": flips, "n_pairs": len(ref), "n": pn}  # flips: questions whose top-1 pair differs
    stop.set()
    time.sleep(0.2)
    pk, drop = peak_gb(), round(max(max(base) - low[0], 0.0), 2)  # from the highest baseline sample: the conservative drop
    need, need_from = rr_need_gb(pk, drop)
    have = load_rr(name, chunks)
    rr_append(name, [(pair_key(q, d), s, t) for q in qs for d, (s, t) in zip(cand[q][:20], got.get(20, {}).get(q, []))
                     if pair_key(q, d) not in have])
    meta = rr_summary(name, chunks)
    meta.update(device_name=model.device_name, device_architecture=model.device_architecture, parity=parity)
    meta["live"] = {"need_gb": need, "need_gb_from": need_from, "peak_gb": pk, "drop_gb": drop,
                    "baseline_range_gb": base_range, "median_s": secs, "stopped_after_n": stopped, "load_s": load_s,
                    "warmup_s": warmup_s, "load_avg_start": round(load, 2), "n_questions": len(qs), "batch": RR_BATCH,
                    "path": list(lanes), "gpu_holders": holders}
    rr_save(name, meta)
    print(name, meta["live"], parity)
    return meta["live"]


def measure_live(name: str) -> dict:
    """Dense-2.0: in the dtype the live path uses, peak memory after loading and embedding 8 prefix chunks
    (length quantiles 10-100 %) and 20 questions, and the median time to embed one question (all v2 questions,
    8 threads). Run in a fresh process per model; stored in meta.json as `live`."""
    import statistics
    import torch
    torch.set_num_threads(8)
    meta_p = OUT / name / "meta.json"
    meta = json.loads(meta_p.read_text("utf-8"))
    chunks = sorted((retrieve.prefix_text(c, c["text"]) for c in retrieve.load_chunks()), key=len)
    sample = [chunks[min(len(chunks) - 1, int(len(chunks) * q / 100))] for q in range(30, 101, 10)]  # 8 quantiles
    qs = sorted(set(queries_v2()))
    t0 = time.perf_counter()
    if name in LLAMA:
        llm = llama_model(name, gguf_path(name))
        doc = lambda t: llama_embed(llm, t)  # noqa: E731
        qry = lambda q: llama_embed(llm, LLAMA[name]["query"] + q)  # noqa: E731
        dtype = "Q4_K_M"
    else:
        cfg = LOCAL[name]
        from sentence_transformers import SentenceTransformer
        os.environ["HF_HUB_OFFLINE"] = "1"
        m = SentenceTransformer(cfg["id"], device="cpu", revision=meta["revision"], local_files_only=True,
                                model_kwargs={"torch_dtype": getattr(torch, meta["dtype"])})
        m.max_seq_length = cfg["max_seq_length"]
        if cfg["prompts"] is not None:
            m.prompts = dict(cfg["prompts"])
        doc = lambda t: m.encode_document(t)  # noqa: E731
        qry = lambda q: m.encode_query(q)  # noqa: E731
        dtype = meta["dtype"]
    load = time.perf_counter() - t0
    for t in sample:
        doc(t)
    qry(qs[0])
    times = []
    for q in qs:
        t0 = time.perf_counter()
        qry(q)
        times.append(time.perf_counter() - t0)
    pk = peak_gb()
    meta["live"] = {"dtype": dtype, "need_gb": math.ceil(pk * 10) / 10, "peak_gb": pk, "load_s": round(load, 1),
                    "query_median_s": round(statistics.median(times), 3), "n_queries": len(qs), "threads": 8}
    meta_p.write_text(json.dumps(meta, ensure_ascii=False, sort_keys=True, indent=1) + "\n", "utf-8")
    print(name, meta["live"])
    return meta["live"]


def query_encoder(name: str):
    """S9.6: live query embedding for the answer path. Loads the revision pinned in meta.json from the local
    Hugging Face cache only (offline, no network), with the same dtype and prompts the stored vectors used."""
    import os
    check_memory(name)
    os.environ["HF_HUB_OFFLINE"] = "1"
    import torch
    from sentence_transformers import SentenceTransformer
    cfg, meta = LOCAL[name], json.loads((OUT / name / "meta.json").read_text("utf-8"))
    model = SentenceTransformer(cfg["id"], device="cpu", revision=meta["revision"], local_files_only=True,
                                model_kwargs={"torch_dtype": getattr(torch, meta["dtype"])})
    model.max_seq_length = cfg["max_seq_length"]
    if cfg["prompts"] is not None:
        model.prompts = dict(cfg["prompts"])
    return lambda q: model.encode_query(q, normalize_embeddings=True).tolist()


def measure_speed(name: str, meta: dict) -> None:
    """S9.7: fp32 load time and median time to embed one benchmark question, on this machine, model idle otherwise.
    Stored once in meta.json so results built from it stay byte-identical."""
    import statistics
    import torch
    from huggingface_hub import model_info
    from sentence_transformers import SentenceTransformer
    import psutil
    cfg = LOCAL[name]
    need = 4.0 if cfg["dtype"] != "float32" and name != "e5-small" else cfg["need_gb"]  # ~0.6B in fp32: harrier's measured peak
    avail = (psutil.virtual_memory().available + psutil.Process().memory_info().rss) / GB
    if avail < need:  # a swapping timing is not a timing
        raise SystemExit(f"refusing fp32 speed run of {cfg['id']}: {avail:.1f} GB available, needs {need} GB")
    t0 = time.perf_counter()
    model = SentenceTransformer(cfg["id"], device="cpu", revision=model_info(cfg["id"]).sha,
                                model_kwargs={"torch_dtype": torch.float32})
    load = time.perf_counter() - t0
    if cfg["prompts"] is not None:
        model.prompts = dict(cfg["prompts"])
    qs = queries()
    model.encode_query(qs[0])  # warm-up
    times = []
    for q in qs:
        t0 = time.perf_counter()
        model.encode_query(q)
        times.append(time.perf_counter() - t0)
    meta["speed_fp32"] = {"load_s": round(load, 1), "query_median_s": round(statistics.median(times), 3),
                          "n_queries": len(qs), "threads": torch.get_num_threads()}
    print("speed:", meta["speed_fp32"])


def api_key() -> str:
    for line in (ROOT / ".env").read_text("utf-8").splitlines():
        if line.startswith("GEMINI_API_KEY="):
            return line.split("=", 1)[1].strip()
    raise SystemExit("GEMINI_API_KEY missing in .env")


GEMINI_URL = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI['id']}"


def _gemini(k: str, method: str, body: dict | None = None) -> dict:
    """One Gemini API call with retries. Never prints the request (key in a header, text in the body)."""
    req = urllib.request.Request(GEMINI_URL + method, data=None if body is None else json.dumps(body).encode("utf-8"),
                                 headers={"x-goog-api-key": k, "Content-Type": "application/json"})
    for attempt in range(5):
        try:
            return json.load(urllib.request.urlopen(req, timeout=120))
        except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError) as e:
            code = getattr(e, "code", None)  # None: network error or timeout, retried like 429/5xx
            if code in (None, 429, 500, 503) and attempt < 4:
                time.sleep(10 * (attempt + 1))
                continue
            raise SystemExit(f"Gemini API {'HTTP ' + str(code) if code else type(e).__name__}") from None
    raise AssertionError("unreachable")


def run_gemini(todo: dict[str, list[str]], path: Path, meta: dict) -> None:
    allowed = set(queries_v1()) | set(queries_v2())  # S9 decision 11, amended 2026-10-24: v2 benchmark questions only
    if any(t not in allowed for t in todo.get("query", [])) or todo.get("document"):
        raise SystemExit("refusing: Gemini gets only v1/v2 benchmark questions, no documents (MILESTONES S9 decision 11)")
    if not isinstance(meta.get("truncated"), dict):  # decision 8 measured once; a lost meta never resends the corpus
        raise SystemExit("refusing: Gemini truncation already measured once; restore index/embeddings/gemini/meta.json")
    k = api_key()
    meta.update({"model_id": GEMINI["id"], "license": "Gemini API terms (paid tier, approved 2026-10-21)",
                 "dim": 3072, "prompt_names": ["document", "query"]})
    for kind, texts in todo.items():
        for start in range(0, len(texts), GEMINI["batch"]):
            batch = texts[start:start + GEMINI["batch"]]
            out = _gemini(k, ":batchEmbedContents", {"requests": [
                {"model": f"models/{GEMINI['id']}", "content": {"parts": [{"text": GEMINI[kind] + t}]}} for t in batch]})
            append(path, [(key(kind, t), e["values"]) for t, e in zip(batch, out["embeddings"])])
            print(f"{kind}: {min(start + len(batch), len(texts))}/{len(texts)}", flush=True)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--model", choices=[*LOCAL, *LLAMA, "m3", "gemini"])
    ap.add_argument("--children", action="store_true", help="also embed the S8.6 parent/child children")
    ap.add_argument("--speed", action="store_true", help="S9.7: measure fp32 load and query time into meta.json")
    ap.add_argument("--live", action="store_true", help="Dense-2.0: live-dtype peak memory and query time only")
    ap.add_argument("--rerank-measure", choices=list(RERANK), metavar="MODEL",
                    help="Rerank.0: time N = 10/20/50 on the 50-question sample, combined-process peak memory")
    ap.add_argument("--rerank-convert", choices=list(RERANK), metavar="MODEL",
                    help="Rerank.1: convert the pinned weights to OpenVINO IR (write-once) and check it against torch; run before --rerank-measure")
    ap.add_argument("--rerank-score", choices=list(RERANK), metavar="MODEL",
                    help="Rerank.2: score the stored candidate pairs of the --sets questions at --n")
    ap.add_argument("--n", type=int, choices=retrieve.RERANK_N, help="with --rerank-score: candidates per question")
    ap.add_argument("--v5", action="store_true", help="Filter-2 S5b: embed only the holdout_v5 questions (dev-met lanes, both freeze parts committed)")
    ap.add_argument("--v6", action="store_true", help="LLM-1 holdout_v6: embed only the holdout_v6 questions into index/gpu-sealed-v6/emb/ (T48 lanes, both LLM1_freeze.json parts committed)")
    ap.add_argument("--sets", default="dev", help=f"with --rerank-score: comma-separated, from {', '.join(SETS)}")
    a = ap.parse_args()
    if retrieve.MVP and (a.v5 or a.v6 or a.rerank_measure or a.rerank_score or a.rerank_convert or a.live or a.speed):
        ap.error("DEXRAG_MVP=1 embeds index_mvp with the MVP dev questions only (no holdout, rerank or PJI store flags)")
    if a.rerank_measure or a.rerank_score or a.rerank_convert:
        os.environ["HF_HUB_OFFLINE"] = "1"  # before any hub import (review 2026-10-25)
    if a.rerank_convert:
        convert_reranker(a.rerank_convert)
        return 0
    if a.rerank_measure:
        measure_rerank(a.rerank_measure)
        return 0
    if a.rerank_score:
        if not a.n or not set(a.sets.split(",")) <= set(SETS):
            ap.error(f"--rerank-score needs --n {retrieve.RERANK_N} and --sets from {list(SETS)}")
        if "holdout_v4" in a.sets.split(",") and not benchmark.freeze_committed():
            ap.error("holdout_v4 is scored only after the GPU-1 selections are frozen (eval/results/GPU1_freeze.json is missing or not committed)")
        sets = {s: benchmark.load_jsonl(SETS[s]) for s in a.sets.split(",")}
        cand = retrieve.candidates(retrieve.path_dense(), a.n, sets)  # counts only are printed (sealed questions)
        chunks = retrieve.load_chunks()
        run_rerank(a.rerank_score, [(q, retrieve.prefix_text(c, c["text"])) for rows in cand.values() for q, cs in rows for c in cs], chunks)
        return 0
    if a.v5 and a.v6:
        ap.error("--v5 and --v6 write different stores: one at a time")
    if not a.model:
        ap.error("--model (or --rerank-convert / --rerank-measure / --rerank-score) is required")
    v5 = queries_v5(a.model) if a.v5 else queries_v6(a.model) if a.v6 else None  # S5b / LLM-1 v6: refused before any store is read or model loaded
    out = OUT
    if a.v6:
        import llm1
        out = llm1.V6_EMB  # sealed; the dev store, its meta.json and its drift-check probes stay as they are
    if a.live:
        measure_live(a.model)
        return 0
    if a.model == "m3":  # Dense-2.2: both bge-m3 head lanes from one pass (holdout_v6: m3-colbert only, the T48 lane)
        lanes = ("m3-colbert",) if a.v6 else M3_LANES
        for lane in lanes:
            (out / lane).mkdir(parents=True, exist_ok=True)
        have = {r["sha"] for r in map(json.loads, (out / lanes[0] / "scores.jsonl").read_text("utf-8").splitlines())} \
            if (out / lanes[0] / "scores.jsonl").exists() else set()
        todo_q = [q for q in sorted(set(v5 if v5 is not None else queries())) if key("query", q) not in have]
        print("to score:", len(todo_q), "cached:", len(have))
        mp = OUT / "m3-sparse" / "meta.json"
        meta = json.loads(mp.read_text("utf-8")) if mp.exists() else {}  # keep recorded fields; run_m3 updates its own
        if todo_q:
            run_m3(todo_q, meta, out, lanes)
            meta["peak_gb"] = peak_gb()
            for lane in lanes:
                (out / lane / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, sort_keys=True, indent=1) + "\n", "utf-8")
        return 0
    d = out / a.model
    d.mkdir(parents=True, exist_ok=True)
    path, meta_path = d / "vectors.jsonl", d / "meta.json"
    have = load_store(path)
    todo = pending({"query": sorted(set(v5))}, have) if v5 is not None else pending(inputs(a.children, (LOCAL.get(a.model) or {}).get("reps", ("prefix",) if a.model in LLAMA else ("text", "prefix"))), have)
    print("to embed:", {k: len(v) for k, v in todo.items()}, "cached:", len(have))
    src = meta_path if meta_path.exists() else OUT / a.model / "meta.json"  # v6: the dev lane's pinned revision (no hub call)
    meta = json.loads(src.read_text("utf-8")) if src.exists() else {}
    dense2 = a.model in LLAMA or "reps" in LOCAL.get(a.model, {})
    if any(todo.values()) or not isinstance(meta.get("truncated"), dict) or (dense2 and "truncated_keys" not in meta):  # S8.2 / Dense-2.1
        if a.model in LOCAL:
            run_local(a.model, todo, path, meta, OUT / a.model / "vectors.jsonl")
        elif a.model in LLAMA:
            run_llama(a.model, todo, path, meta)
        else:
            run_gemini(todo, path, meta)
        if a.model != "gemini":
            meta["peak_gb"] = peak_gb()
    if a.speed and a.model in LOCAL:
        measure_speed(a.model, meta)
    if a.speed and a.model in LLAMA:  # Dense-2.5: same method as S9.7, llama.cpp backend
        import statistics
        t0 = time.perf_counter()
        llm = llama_model(a.model, gguf_path(a.model))
        load = time.perf_counter() - t0
        qs = queries()
        llama_embed(llm, LLAMA[a.model]["query"] + qs[0])
        times = []
        for q in qs:
            t0 = time.perf_counter()
            llama_embed(llm, LLAMA[a.model]["query"] + q)
            times.append(time.perf_counter() - t0)
        meta["speed_fp32"] = {"load_s": round(load, 1), "query_median_s": round(statistics.median(times), 3),
                              "n_queries": len(qs), "threads": 8, "backend": "llama.cpp Q4_K_M"}
        print("speed:", meta["speed_fp32"])
    if "weights" in LOCAL.get(a.model, {}):
        meta["weights"] = LOCAL[a.model]["weights"]
    meta["children"] = meta.get("children", False) or a.children
    meta_path.write_text(json.dumps(meta, ensure_ascii=False, sort_keys=True, indent=1) + "\n", "utf-8")
    print("stored:", len(load_store(path)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
