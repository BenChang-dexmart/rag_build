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
}
GEMINI = {"id": "gemini-embedding-2", "query": "task: search result | query: ", "document": "title: none | text: ",
          "batch": 50}  # task format from the Gemini embeddings guide (task_type is not supported by this model)


key = retrieve.emb_key


def inputs(with_children: bool = False) -> dict[str, list[str]]:
    """kind -> texts. doc texts are the two S8.2 representations (of chunks, and with --children of the
    S8.6 parent/child children too); query texts are dev + holdout questions."""
    chunks = retrieve.load_chunks()
    units = list(chunks)
    if with_children:
        units += retrieve.children(chunks, benchmark.load_jsonl(benchmark.CHUNKS.with_name("blocks.jsonl")))[1]
    docs = [c["text"] for c in units] + [retrieve.prefix_text(c, c["text"]) for c in units]
    return {"document": sorted(set(docs)), "query": sorted(set(queries()))}


def queries_v1() -> list[str]:
    return [q["question"] for q in benchmark.load_jsonl(benchmark.BENCH) + benchmark.load_jsonl(retrieve.HOLDOUT)]


def queries_v2() -> list[str]:
    """BV2 item 11: the v2 questions (v1 questions are part of v2 dev, so most are cached already)."""
    return [q["question"] for f in (benchmark.BENCH_V2, benchmark.HOLDOUT_V2) if f.exists() for q in benchmark.load_jsonl(f)]


def queries() -> list[str]:
    return queries_v1() + queries_v2()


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
    cfg = LOCAL[name]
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


def gemini_truncated(k: str) -> tuple[int, dict]:
    """S8.2 for the API lane (operator 2026-10-23: measure once): the model's input limit from the API and the
    count of texts over it, per representation, with the same task prefix that was embedded."""
    limit = _gemini(k, "")["inputTokenLimit"]
    count = lambda kind, ts: sum(  # noqa: E731
        _gemini(k, ":countTokens", {"contents": [{"parts": [{"text": GEMINI[kind] + t}]}]})["totalTokens"] > limit
        for t in ts)
    chunks = retrieve.load_chunks()
    return limit, {"text": count("document", [c["text"] for c in chunks]),
                   "prefix": count("document", [retrieve.prefix_text(c, c["text"]) for c in chunks]),
                   "query": count("query", queries())}


def run_gemini(todo: dict[str, list[str]], path: Path, meta: dict) -> None:
    allowed = set(queries_v1()) | set(queries_v2())  # S9 decision 11, amended 2026-10-24: v2 benchmark questions only
    if any(t not in allowed for t in todo.get("query", [])) or todo.get("document"):
        raise SystemExit("refusing: Gemini gets only v1/v2 benchmark questions, no documents (MILESTONES S9 decision 11)")
    k = api_key()
    meta.update({"model_id": GEMINI["id"], "license": "Gemini API terms (paid tier, approved 2026-10-21)",
                 "dim": 3072, "prompt_names": ["document", "query"]})
    if not isinstance(meta.get("truncated"), dict):
        meta["input_token_limit"], meta["truncated"] = gemini_truncated(k)
    for kind, texts in todo.items():
        for start in range(0, len(texts), GEMINI["batch"]):
            batch = texts[start:start + GEMINI["batch"]]
            out = _gemini(k, ":batchEmbedContents", {"requests": [
                {"model": f"models/{GEMINI['id']}", "content": {"parts": [{"text": GEMINI[kind] + t}]}} for t in batch]})
            append(path, [(key(kind, t), e["values"]) for t, e in zip(batch, out["embeddings"])])
            print(f"{kind}: {min(start + len(batch), len(texts))}/{len(texts)}", flush=True)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--model", required=True, choices=[*LOCAL, "gemini"])
    ap.add_argument("--children", action="store_true", help="also embed the S8.6 parent/child children")
    ap.add_argument("--speed", action="store_true", help="S9.7: measure fp32 load and query time into meta.json")
    a = ap.parse_args()
    d = OUT / a.model
    d.mkdir(parents=True, exist_ok=True)
    path, meta_path = d / "vectors.jsonl", d / "meta.json"
    have = load_store(path)
    todo = pending(inputs(a.children), have)
    print("to embed:", {k: len(v) for k, v in todo.items()}, "cached:", len(have))
    meta = json.loads(meta_path.read_text("utf-8")) if meta_path.exists() else {}
    if any(todo.values()) or not isinstance(meta.get("truncated"), dict):  # S8.2: truncation counted for every model
        run_local(a.model, todo, path, meta) if a.model in LOCAL else run_gemini(todo, path, meta)
    if a.speed and a.model in LOCAL:
        measure_speed(a.model, meta)
    meta["children"] = meta.get("children", False) or a.children
    meta_path.write_text(json.dumps(meta, ensure_ascii=False, sort_keys=True, indent=1) + "\n", "utf-8")
    print("stored:", len(load_store(path)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
