#!/usr/bin/env python3
"""Compute embedding vectors for the S8 dense lanes (MILESTONES S8). Runs in .venv:

  env -u PYTHONPATH .venv/bin/python embed.py --model bge-m3      # or qwen3, e5-small, gemini

Embeds every visible chunk (retrieve.load_chunks, so access control applies) in two representations
(text; title + section path + text) and every dev / holdout question. Vectors go to
index/embeddings/<model>/vectors.jsonl keyed by sha256(kind + text); the store never holds text.
Prints counts only (holdout question text must never reach the terminal or index/).
"""
from __future__ import annotations

import argparse
import math
import os
import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import retrieve  # noqa: E402
from retrieve import benchmark  # noqa: E402

OUT = ROOT / "index" / "embeddings"
GB = 1024 ** 3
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
                  "prompts": None, "reps": ("prefix",)},  # ungated mirror of google/embeddinggemma-300m (gated)
    "arctic-l2": {"id": "Snowflake/snowflake-arctic-embed-l-v2.0", "dtype": "float32", "max_seq_length": 4096,
                  "need_gb": 3.5, "prompts": {"query": "query: ", "document": ""}, "reps": ("prefix",)},
    "e5-large-i": {"id": "intfloat/multilingual-e5-large-instruct", "dtype": "float32", "max_seq_length": 512,
                   "need_gb": 3.0, "reps": ("prefix",),
                   "prompts": {"query": "Instruct: Given a web search query, retrieve relevant passages that answer the "
                                        "query\nQuery: ", "document": ""}},
}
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
    return [q["question"] for q in benchmark.load_jsonl(benchmark.BENCH) + benchmark.load_jsonl(retrieve.HOLDOUT)]


def queries_v2() -> list[str]:
    """BV2 item 11: the v2 questions (v1 questions are part of v2 dev, so most are cached already)."""
    return [q["question"] for f in (benchmark.BENCH_V2, benchmark.HOLDOUT_V2) if f.exists() for q in benchmark.load_jsonl(f)]


def queries_v3() -> list[str]:
    """Benchmark-4: the fresh holdout (kept apart so v2 truncation counts in meta.json stay as they were)."""
    f = benchmark.HOLDOUT_V3
    return [q["question"] for q in benchmark.load_jsonl(f)] if f.exists() else []


def queries() -> list[str]:
    return queries_v1() + queries_v2() + queries_v3()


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


def run_local(name: str, todo: dict[str, list[str]], path: Path, meta: dict) -> None:
    import torch
    from huggingface_hub import model_info
    from sentence_transformers import SentenceTransformer
    cfg = LOCAL[name]
    check_memory(name)
    info = model_info(cfg["id"])
    model = SentenceTransformer(cfg["id"], device="cpu", revision=info.sha,
                                model_kwargs={"torch_dtype": getattr(torch, cfg["dtype"])})
    model.max_seq_length = cfg["max_seq_length"]
    if cfg["prompts"] is not None:
        model.prompts = dict(cfg["prompts"])
    meta.update({"model_id": cfg["id"], "revision": info.sha, "license": (info.card_data or {}).get("license"),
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
    import resource
    return round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024 ** 2, 2)


def gguf_path(name: str) -> str:
    from huggingface_hub import hf_hub_download
    cfg = LLAMA[name]
    return hf_hub_download(cfg["id"], cfg["file"])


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
    from huggingface_hub import model_info
    cfg = LLAMA[name]
    check_memory(name)
    info = model_info(cfg["id"])
    llm = llama_model(name, gguf_path(name))
    meta.update({"model_id": f"{cfg['id']}/{cfg['file']}", "revision": info.sha,
                 "license": (info.card_data or {}).get("license"), "dtype": "Q4_K_M", "max_seq_length": cfg["n_ctx"],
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
    enc = tok(text, return_tensors="pt", truncation=True, max_length=M3["max_seq_length"])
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
    return sparse, cv.half(), dense


def sparse_score(q: dict, d: dict) -> float:
    return sum(w * d[t] for t, w in q.items() if t in d)


def colbert_score(q, d) -> float:
    return float((q.float() @ d.float().T).max(dim=1).values.mean())


def run_m3(todo_q: list[str], meta: dict) -> None:
    """Dense-2.2: per question, the score of every visible chunk (prefix) for both lanes; text never stored."""
    import torch
    from huggingface_hub import hf_hub_download
    from transformers import AutoModel, AutoTokenizer
    check_memory("m3")
    tok = AutoTokenizer.from_pretrained(M3["id"], revision=M3["revision"])
    model = AutoModel.from_pretrained(M3["id"], revision=M3["revision"], torch_dtype=torch.float32).eval()
    heads = {}
    for name, out in (("sparse", 1), ("colbert", 1024)):
        lin = torch.nn.Linear(1024, out)
        lin.load_state_dict(torch.load(hf_hub_download(M3["id"], f"{name}_linear.pt", revision=M3["revision"]),
                                       map_location="cpu"))
        heads[name] = lin.eval()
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
    n = M3["max_seq_length"]
    meta.update({"corpus": retrieve.corpus_hash(chunks), "model_id": M3["id"], "revision": M3["revision"], "license": "mit", "dtype": "float32",
                 "max_seq_length": n, "heads": ["sparse_linear.pt", "colbert_linear.pt"],
                 "truncated": {"prefix": sum(len(tok(retrieve.prefix_text(c, c["text"]))["input_ids"]) > n for c in chunks)}})
    files = {lane: (OUT / lane / "scores.jsonl").open("a", encoding="utf-8", newline="\n") for lane in M3_LANES}
    for i, q in enumerate(todo_q):
        sq, cq, _ = m3_parts(tok, model, heads, q)
        qk = key("query", q)
        files["m3-sparse"].write(json.dumps({"sha": qk, "s": {d: round(sparse_score(sq, s), 6) for d, (s, _) in docs.items()}}) + "\n")
        files["m3-colbert"].write(json.dumps({"sha": qk, "s": {d: round(colbert_score(cq, c), 6) for d, (_, c) in docs.items()}}) + "\n")
        if i % 50 == 0 or i == len(todo_q) - 1:
            print(f"query: {i + 1}/{len(todo_q)}", flush=True)
    for f in files.values():
        f.close()


# Rerank.1: local cross-encoders; scores per (question, chunk) pair are cached by hash, never text
RERANK = {"bge-rr-m3": {"id": "BAAI/bge-reranker-v2-m3", "remote": False, "need_gb": 3.5},
          "gte-rr": {"id": "Alibaba-NLP/gte-multilingual-reranker-base", "remote": True, "need_gb": 2.5},
          "jina-rr": {"id": "jinaai/jina-reranker-v2-base-multilingual", "remote": True, "need_gb": 2.5}}
RR_OUT = ROOT / "index" / "rerank"
RR_MAXLEN = 512


def pair_key(q: str, doc: str) -> str:
    return key("query", q) + key("document", doc)


def load_rr(name: str) -> dict[str, float]:
    path = RR_OUT / name / "scores.jsonl"
    if not path.exists():
        return {}
    return {r["k"]: r["s"] for r in map(json.loads, path.read_text("utf-8").splitlines()) if r}


def reranker(name: str):
    import torch
    from huggingface_hub import model_info
    from sentence_transformers import CrossEncoder
    cfg = RERANK[name]
    info = model_info(cfg["id"])
    m = CrossEncoder(cfg["id"], device="cpu", max_length=RR_MAXLEN, revision=info.sha,
                     trust_remote_code=cfg["remote"], model_kwargs={"torch_dtype": torch.float32})
    return m, info


def run_rerank(name: str, pairs: list[tuple[str, str]]) -> dict:
    """Score the (question, prefix text) pairs not cached yet; returns meta (revision, licence, truncation, peak)."""
    have = load_rr(name)
    todo = sorted({p for p in pairs if pair_key(*p) not in have}, key=lambda p: len(p[1]))
    print(f"{name}: to score {len(todo)}, cached {len(have)}", flush=True)
    cfg = RERANK[name]
    (RR_OUT / name).mkdir(parents=True, exist_ok=True)
    meta_p = RR_OUT / name / "meta.json"
    meta = json.loads(meta_p.read_text("utf-8")) if meta_p.exists() else {}
    if todo or "revision" not in meta:
        check_memory_gb(cfg["id"], cfg["need_gb"])
        m, info = reranker(name)
        tok = m.tokenizer
        meta.update({"model_id": cfg["id"], "revision": info.sha, "license": (info.card_data or {}).get("license"),
                     "max_length": RR_MAXLEN, "dtype": "float32", "trust_remote_code": cfg["remote"]})
        with (RR_OUT / name / "scores.jsonl").open("a", encoding="utf-8", newline="\n") as f:
            for start in range(0, len(todo), 16):
                batch = todo[start:start + 16]
                sc = m.predict([list(p) for p in batch], batch_size=16, show_progress_bar=False)
                for p, x in zip(batch, sc):
                    f.write(json.dumps({"k": pair_key(*p), "s": round(float(x), 6)}) + "\n")
                f.flush()
                if start % 800 == 0:
                    print(f"{name}: {min(start + 16, len(todo))}/{len(todo)}", flush=True)
        uniq = sorted(set(pairs))
        meta["truncated_pairs"] = sum(len(tok(q, d)["input_ids"]) > RR_MAXLEN for q, d in uniq)
        meta["n_pairs"] = len(uniq)
        meta["peak_gb"] = peak_gb()
        meta_p.write_text(json.dumps(meta, ensure_ascii=False, sort_keys=True, indent=1) + "\n", "utf-8")
    return meta


def rr_speed(name: str, groups: list[list[tuple[str, str]]]) -> None:
    """Rerank.4: median added time per question to score its N pairs (50 dev questions), stored in meta."""
    import statistics
    m, _ = reranker(name)
    m.predict([list(groups[0][0])])  # warm-up
    t = []
    for g in groups:
        t0 = time.perf_counter()
        m.predict([list(p) for p in g], batch_size=16, show_progress_bar=False)
        t.append(time.perf_counter() - t0)
    meta_p = RR_OUT / name / "meta.json"
    meta = json.loads(meta_p.read_text("utf-8"))
    meta.setdefault("speed", {})[str(len(groups[0]))] = {"median_s": round(statistics.median(t), 3), "n": len(groups),
                                                          "threads": __import__("torch").get_num_threads()}
    meta_p.write_text(json.dumps(meta, ensure_ascii=False, sort_keys=True, indent=1) + "\n", "utf-8")
    print(name, meta["speed"])


def check_memory_gb(model_id: str, need: float) -> None:
    import psutil
    avail = (psutil.virtual_memory().available + psutil.Process().memory_info().rss) / GB
    if avail < need:
        raise SystemExit(f"refusing to load {model_id}: {avail:.1f} GB available, needs {need} GB")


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
    ap.add_argument("--model", required=True, choices=[*LOCAL, *LLAMA, "m3", *RERANK, "gemini"])
    ap.add_argument("--children", action="store_true", help="also embed the S8.6 parent/child children")
    ap.add_argument("--speed", action="store_true", help="S9.7: measure fp32 load and query time into meta.json")
    ap.add_argument("--lanes", default="granite", help="Rerank: dense lanes of the answer path, comma-separated")
    ap.add_argument("--live", action="store_true", help="Dense-2.0: live-dtype peak memory and query time only")
    a = ap.parse_args()
    if a.live:
        measure_live(a.model)
        return 0
    if a.model in RERANK:  # Rerank.2: score the top-50 pairs of the answer path, then the speed sample
        cand = retrieve.candidates(tuple(a.lanes.split(",")))
        pairs = [(q, retrieve.prefix_text(c, c["text"])) for rows in cand.values() for q, cs in rows for c in cs]
        run_rerank(a.model, pairs)
        if a.speed:
            dev = cand["dev"][:50]
            for n in retrieve.RERANK_N:
                rr_speed(a.model, [[(q, retrieve.prefix_text(c, c["text"])) for c in cs[:n]] for q, cs in dev])
        return 0
    if a.model == "m3":  # Dense-2.2: both bge-m3 head lanes from one pass
        for lane in M3_LANES:
            (OUT / lane).mkdir(parents=True, exist_ok=True)
        have = {r["sha"] for r in map(json.loads, (OUT / "m3-sparse" / "scores.jsonl").read_text("utf-8").splitlines())} \
            if (OUT / "m3-sparse" / "scores.jsonl").exists() else set()
        todo_q = [q for q in sorted(set(queries())) if key("query", q) not in have]
        print("to score:", len(todo_q), "cached:", len(have))
        meta = {}
        if todo_q:
            run_m3(todo_q, meta)
            meta["peak_gb"] = peak_gb()
            for lane in M3_LANES:
                (OUT / lane / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, sort_keys=True, indent=1) + "\n", "utf-8")
        return 0
    d = OUT / a.model
    d.mkdir(parents=True, exist_ok=True)
    path, meta_path = d / "vectors.jsonl", d / "meta.json"
    have = load_store(path)
    todo = pending(inputs(a.children, (LOCAL.get(a.model) or {}).get("reps", ("prefix",) if a.model in LLAMA else ("text", "prefix"))), have)
    print("to embed:", {k: len(v) for k, v in todo.items()}, "cached:", len(have))
    meta = json.loads(meta_path.read_text("utf-8")) if meta_path.exists() else {}
    dense2 = a.model in LLAMA or "reps" in LOCAL.get(a.model, {})
    if any(todo.values()) or not isinstance(meta.get("truncated"), dict) or (dense2 and "truncated_keys" not in meta):  # S8.2 / Dense-2.1
        if a.model in LOCAL:
            run_local(a.model, todo, path, meta)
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
    meta["children"] = meta.get("children", False) or a.children
    meta_path.write_text(json.dumps(meta, ensure_ascii=False, sort_keys=True, indent=1) + "\n", "utf-8")
    print("stored:", len(load_store(path)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
