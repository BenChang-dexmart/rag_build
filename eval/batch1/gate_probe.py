"""Batch-1 (reviews/2026-11-24-fable-Gate2-next.md B) CPU probe: route, scope gate and model context, no LLM.

  python3 eval/batch1/gate_probe.py encode QFILE...                       bge-m3 on CPU: query vectors + the chunk
                                                                           vectors the stored index lacks
  python3 eval/batch1/gate_probe.py run --root DIR --out OUT.json QFILE... DemoEngine._ask_fact of the code in DIR

NOT the host ranking. Lanes: BM25 + bge-m3 dense (stored vectors, missing chunks encoded here); the colbert lane is
off (no chunk vectors on this machine); mxbai-rr-large weights are not on this machine, so by default there is NO
reranker: the fused BM25 + dense order is kept (strictly falling scores, no ties). BATCH1_RERANK=gte uses a substitute,
gte-multilingual-reranker-base on CPU at 512 tokens (about 1 minute per question here). Same scorer in every run. The LLM is a fake
that returns `insufficient`, so `status` says nothing; the fields that matter are route / filter / gate / context.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import threading
from pathlib import Path

HERE = Path(__file__).resolve().parent
for key in list(os.environ):
    if key.startswith(("DEXRAG_", "DEMO_")):
        del os.environ[key]
os.environ.update(DEXRAG_MVP="3", HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1", CUDA_VISIBLE_DEVICES="")
ENC = HERE / "enc.json"
RR = HERE / "rr_cache.json"
RR_MAXLEN = 512


def load_qs(path: str) -> list[dict]:
    return [json.loads(x) for x in Path(path).read_text("utf-8").splitlines() if x.strip()]


def encode(files: list[str]) -> None:
    sys.path.insert(0, str(HERE.parents[1]))
    import torch
    torch.set_num_threads(6)
    import llm1_host
    import retrieve
    store = json.loads(ENC.read_text("utf-8")) if ENC.exists() else {}
    stored = {json.loads(x)["sha"] for x in (retrieve.INDEX / "embeddings" / "bge-m3" / "vectors.jsonl").open(encoding="utf-8")}
    todo = {}
    for c in retrieve.load_chunks():
        k = retrieve.emb_key("document", retrieve.prefix_text(c, c["text"]))
        if k not in stored:
            todo[k] = retrieve.prefix_text(c, c["text"])
    for f in files:
        for q in load_qs(f):
            todo[retrieve.emb_key("query", q["question"])] = q["question"]
    todo = {k: t for k, t in todo.items() if k not in store}
    print("to encode", len(todo), flush=True)
    enc = llm1_host.m3_live("cpu")
    for i, (k, t) in enumerate(todo.items(), 1):
        store[k] = [round(x, 7) for x in enc(t)[0]]
        if i % 25 == 0:
            print(i, flush=True)
            ENC.write_text(json.dumps(store), "utf-8")
    ENC.write_text(json.dumps(store), "utf-8")


def engine_for(root: Path):
    sys.path.insert(0, str(root))
    import torch
    torch.set_num_threads(6)
    import embed
    import gpu
    import mvp3_gpu
    import mvp4
    import retrieve
    from demo import server
    vecs = dict(retrieve.load_vectors("bge-m3"))
    vecs.update(json.loads(ENC.read_text("utf-8")))
    cache = json.loads(RR.read_text("utf-8")) if RR.exists() else {}
    if os.environ.get("BATCH1_RERANK") != "gte":
        def fused_order(pairs):  # no reranker: strictly falling scores keep the fused (BM25 + dense RRF) order, no ties
            return [(float(len(pairs) - i), False) for i in range(len(pairs))]
        return _engine(root, vecs, fused_order, cache)
    tok, call = gpu.torch_reranker("gte-rr", "cpu")

    def score(pairs):
        keys = [hashlib.sha1((q + "\0" + d).encode()).hexdigest() for q, d in pairs]
        miss = [i for i, k in enumerate(keys) if k not in cache]
        if miss:
            got = embed.rr_score(tok, call, [pairs[i] for i in miss], RR_MAXLEN)
            for i, (s, _) in zip(miss, got):
                cache[keys[i]] = s
        return [(cache[k], False) for k in keys]
    return _engine(root, vecs, score, cache)


def _engine(root, vecs, score, cache):
    import mvp3_gpu
    import mvp4
    import retrieve
    from demo import server
    e = server.DemoEngine.__new__(server.DemoEngine)
    e.device, e.model_name, e.llm_model, e.replay = "cpu", "fake", "fake", None
    e.lock = threading.Lock()
    e.chunks = retrieve.load_chunks()
    e.by_id = {c["chunk_id"]: c for c in e.chunks}
    e.titles = mvp4.titles()
    e.sw = retrieve.DEFAULT
    e.rule = retrieve.Analyzer(e.sw)
    e.dk = [retrieve.emb_key("document", retrieve.prefix_text(c, c["text"])) for c in e.chunks]
    e.colb_vecs, e.stored_colb = None, {}
    e.enc = lambda text: (vecs[retrieve.emb_key("query", text)], None)
    e.sc = score
    e.bm = retrieve.BM25(e.chunks, analyzer=retrieve.Analyzer(e.sw))
    e.dense = retrieve.Dense(e.chunks, vecs, prefix=True, switches=e.sw)
    e.colb = retrieve.Scored(e.chunks, {}, e.sw)
    e.forced, e._route_local = [None], threading.local()
    for lane in (e.bm, e.dense, e.colb):
        orig = lane.analyzer.route
        lane.analyzer.route = (lambda text, orig=orig: list(getattr(e._route_local, "products", e.forced[0]))
                               if getattr(e._route_local, "products", e.forced[0]) is not None else orig(text))
    e.fused = retrieve.Fused(e.bm, e.dense, e.colb)
    e.ix = retrieve.Reranked(e.fused, lambda q, cs: [s for s, _ in e.sc([(q, retrieve.prefix_text(c, c["text"])) for c in cs])],
                             "rr", mvp3_gpu.N)
    seen = {}
    base_search = e.ix.search

    def search(q, k=10):
        seen["filter"] = list(getattr(e._route_local, "products", None) or e.forced[0] or [])
        return base_search(q, k)
    e.ix.search = search
    e.call_llm = lambda question, messages: server.INSUFFICIENT_JSON
    return e, seen, cache, mvp4


def pages_of(cid: str, by_id: dict) -> list[tuple[str, int]]:
    out = []
    for c in cid.split("+"):
        ch = by_id.get(c)
        if ch:
            out += [(ch["doc_id"], p) for p in range(ch["pages"][0], ch["pages"][-1] + 1)]
    return out


def run(root: Path, out: Path, files: list[str], shared: str | None = None) -> None:
    e, seen, cache, mvp4 = engine_for(root)
    if shared:
        from demo import server
        server.SHARED_MANUALS = tuple(shared.split(","))
    import retrieve
    retrieve_norm = retrieve.normalize
    rows = []
    for f in files:
        for q in load_qs(f):
            seen.clear()
            r = e._ask_fact(q["question"])
            t = r["trace"]
            ctx = sorted({x for cid in t["chunk_ids"] for x in pages_of(cid, e.by_id)})
            text = retrieve_norm(" ".join(e.by_id[c]["text"] for cid in t["chunk_ids"] for c in cid.split("+") if c in e.by_id))
            terms = [w for w in q.get("abstain_terms") or [] if retrieve_norm(w) in text]
            ev = [(x["doc_id"], x["page"]) for x in (q.get("evidence") or q.get("gold") or []) if x.get("doc_id") and x.get("page")]
            rows.append({"set": Path(f).stem, "id": q["id"], "expected_gate": q.get("expected_gate"),
                         "category": q.get("category") or q.get("kind") or q.get("type"),
                         "named": f'{q.get("expected_gate")}/{"product" if (q.get("product") or q.get("products")) else "none"}',
                         "rule_route": e.rule.route(q["question"]), "route": t["route"], "filter": seen.get("filter"),
                         "gate": t["gate"], "scoped": bool(t["route"]),
                         "context_docs": sorted({d for d, _ in ctx}), "context": [list(x) for x in ctx],
                         "evidence": [list(x) for x in ev], "abstain_terms_in_context": terms, "evidence_in_context": any(tuple(x) in ctx for x in ev) if ev else None})
            print(q["id"], t["gate"], t["route"], rows[-1]["evidence_in_context"], flush=True)
        RR.write_text(json.dumps(cache), "utf-8")
    RR.write_text(json.dumps(cache), "utf-8")
    out.write_text(json.dumps(rows, ensure_ascii=False, indent=1), "utf-8")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=("encode", "run"))
    ap.add_argument("files", nargs="+")
    ap.add_argument("--root", default=str(HERE.parents[1]))
    ap.add_argument("--out")
    ap.add_argument("--shared", help="override demo.server.SHARED_MANUALS (comma list), for the b1 cia402 variant")
    a = ap.parse_args()
    encode(a.files) if a.cmd == "encode" else run(Path(a.root).resolve(), Path(a.out), a.files, a.shared)
