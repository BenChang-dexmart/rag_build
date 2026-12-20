"""B7, on the GPU host: the retrieval of beb4f2a against this tree's, in one process, old first.

  python3 eval/v1fast/compare_host.py --out OUT.jsonl [--pools 12 16 24 32] [--s1-only] [--ids ID ...]
  python3 eval/v1fast/compare_host.py --dry --out OUT.jsonl      CPU, made-up models: tests this script, proves nothing

No LLM and no vLLM: the engine's encoder, index and reranker only. For every development question that names no product
(cpu_scores.unnamed): infer, and on an S1 gate s1_passages, as _ask_fact runs them. Compared byte for byte: the messages
and the schema the model would get, infer's gate and hits, the group list of s1_reply. `new` is the tree as shipped (B5);
`pool N` is the tree with only the first N fused hits of each product family reranked (B6, not in the product: no N
keeps every passage, result.md). Exit 1 when `new` differs on any question. OUT is resumable: a question already in it is not run again (the summary reads the whole file).
`deepest` is the fused rank of the deepest of the old top-10 hits of any product family: the N that keeps them all."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time
import types
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from cpu_scores import ENV, dev_questions, unnamed  # noqa: E402

if __name__ == "__main__":  # as gpu_job/e2e's provenance; test_v1fast.py imports this file and keeps its environment
    os.environ.update({"DEXRAG_HR": "1", "DEXRAG_EVCTX": "1", "DEXRAG_EVQUOTE": "1"} | ENV)
import torch  # noqa: E402

import infer_scope  # noqa: E402
import mvp4  # noqa: E402
import retrieve  # noqa: E402
from demo import server  # noqa: E402


def old_for_products(self, question, products):
    """retrieve_chunks_for_products and _retrieve_routed_chunks of beb4f2a, copied; not edited."""
    route = list(dict.fromkeys(products))
    if not route:
        return [], [], []
    previous = getattr(self._route_local, "products", None)
    self._route_local.products = route
    try:
        return old_routed(self, question, route)
    finally:
        if previous is None:
            self._route_local.__dict__.pop("products", None)
        else:
            self._route_local.products = previous


def old_routed(self, question, route):
    qk = retrieve.emb_key("query", question)
    try:
        qd, qc = self.enc(question)
        self.dense.store[qk] = qd
        if self.colb_vecs is not None:
            s = torch.stack([(qc @ v.T).float().amax(-1).mean(-1) for v in self.colb_vecs]).tolist()
            self.colb.scores[qk] = dict(zip(self.dk, (round(x, 6) for x in s)))
        elif qk in self.stored_colb:
            self.colb.scores[qk] = self.stored_colb[qk]
        else:
            self.colb.scores[qk] = dict.fromkeys(self.dk, 0.0)
        hits = self.ix.search(question, 10)
        hit_meta = {c["chunk_id"]: c.get("ce_score") for _, c in hits}
        page_scores = {}
        for score, chunk in hits:
            for page in chunk.get("pages") or []:
                page_scores.setdefault((chunk.get("doc_id"), page), chunk.get("ce_score", score))
        ids = mvp4.widen([c["chunk_id"] for _, c in hits], self.by_id)
        ids = mvp4.exact(question, route, ids, self.by_id) + ids
        products = retrieve.doc_products()
        passages = []
        for cid in ids:
            passage = dict(mvp4.passage(cid, self.by_id))
            passage["family"] = products.get(passage.get("doc_id"))
            passage["_retrieval_hit"] = cid in hit_meta
            if cid in hit_meta:
                passage["ce_score"] = hit_meta[cid]
            else:
                scores = [page_scores[(passage.get("doc_id"), page)]
                          for page in passage.get("pages", [])
                          if (passage.get("doc_id"), page) in page_scores]
                if scores:
                    passage["ce_score"] = scores[0]
            passages.append(passage)
        return route, ids, passages
    finally:
        self.dense.store.pop(qk, None)
        self.colb.scores.pop(qk, None)


def cut_pool(engine, n: int) -> None:
    """Searches of one product family rerank n hits; infer's and the protocols' stay at the service's N."""
    plain, full = engine.retrieve_chunks_for_products, engine.ix.n

    def search(question, products):
        engine.ix.n = n if len(products) == 1 else full
        try:
            return plain(question, products)
        finally:
            engine.ix.n = full
    engine.retrieve_chunks_for_products = search


def evidence(engine, question: str) -> tuple[dict, float]:
    """What _ask_fact gets from retrieval for a question with no route, and the seconds it took."""
    engine._last_lanes = None  # a new request of another question came before
    t0 = time.perf_counter()
    inferred = infer_scope.infer(engine, question)
    passages, groups = inferred["passages"], []
    s1 = not inferred["scope"] and inferred["gate"] in infer_scope.S1_GATES
    if s1:
        passages, groups = infer_scope.s1_passages(engine, question)
    seconds = time.perf_counter() - t0
    sent = None if not passages else infer_scope.s1_messages(question, passages) if s1 else mvp4.messages(question, passages, rows=mvp4.rownum_on())
    return {"s1": s1, "gate": inferred["gate"], "searched": inferred["searched"], "ids": [p["chunk_id"] for p in passages],
            "messages": sent, "schema": infer_scope.s1_schema(passages) if s1 else None,
            "groups": [sorted(g) for g in groups]}, seconds


def fake_models() -> dict:
    """Deterministic stand-ins per text and per pair (no batch effect): for --dry and test_v1fast.py."""
    def seed(text):
        return torch.Generator().manual_seed(int(hashlib.sha256(text.encode()).hexdigest()[:12], 16))

    def enc(text):
        enc.calls += 1
        g = seed(text)
        return (torch.nn.functional.normalize(torch.randn(16, generator=g), dim=-1).tolist(),
                torch.nn.functional.normalize(torch.randn(4, 16, generator=g), dim=-1).half())

    def sc(pairs):
        sc.sizes.append(len(pairs))
        return [(round(float(torch.rand(1, generator=seed(q + "\0" + d))), 6), False) for q, d in pairs]
    enc.calls, sc.sizes = 0, []
    torch.set_num_threads(1)  # tensors this small only lose time to threads
    return {"device": "cpu", "enc": enc, "sc": sc}


def deepest_hit(engine, question: str) -> int:
    """The largest fused rank among the old top-10 hits of the product families (runs the old searches again)."""
    ranks, search = [], engine.ix.search

    def noted(q, k, *a):
        hits = search(q, k, *a)
        ranks.extend(c["base_rank"] for _, c in hits)
        return hits
    engine.ix.search = noted
    try:
        for f in infer_scope.s1_families()[0]:
            engine.retrieve_chunks_for_products(question, [f])
    finally:
        del engine.ix.search
    return max(ranks, default=0)


def run(engine, questions: dict[str, str], out: Path, pools: list[int], s1_only: bool, deepest: bool) -> None:
    done = {json.loads(x)["id"] for x in out.read_text("utf-8").splitlines()} if out.exists() else set()
    evidence(engine, "預熱")  # the first search of a process is slower
    with out.open("a", encoding="utf-8") as f:
        for i, q in questions.items():
            if i in done:
                continue
            engine.retrieve_chunks_for_products = types.MethodType(old_for_products, engine)
            old, old_s = evidence(engine, q)
            del engine.retrieve_chunks_for_products  # back to this tree's method
            if s1_only and not old["s1"]:
                continue
            row = {"id": i, "gate": old["gate"], "s1": old["s1"], "seconds": {"old": round(old_s, 3)}, "differs": {}}
            for n in (None, *(pools if old["s1"] else ())):
                name = f"pool {n}" if n else "new"
                if n:
                    cut_pool(engine, n)
                got, s = evidence(engine, q)
                if n:
                    del engine.retrieve_chunks_for_products
                row["seconds"][name] = round(s, 3)
                if bad := [k for k in old if json.dumps(old[k], ensure_ascii=False) != json.dumps(got[k], ensure_ascii=False)]:
                    row["differs"][name] = {"fields": bad, "old": old["ids"], "new": got["ids"]}
            if deepest and old["s1"]:
                row["deepest"] = deepest_hit(engine, q)
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
            f.flush()
            print(i, row["gate"], row["seconds"], {k: v["fields"] for k, v in row["differs"].items()}, flush=True)


def summary(out: Path) -> int:
    rows = [json.loads(x) for x in out.read_text("utf-8").splitlines()]
    bad = [r["id"] for r in rows if "new" in r["differs"]]
    for s1 in (True, False):
        part = [r for r in rows if r["s1"] == s1]
        print(f"{'S1' if s1 else 'infer only'}: {len(part)} questions")
        for name in dict.fromkeys(k for r in part for k in r["seconds"]):
            s = sorted(r["seconds"][name] for r in part if name in r["seconds"])
            print(f"  {name:8s} seconds median {s[len(s) // 2]:.2f}, p95 {s[min(len(s) - 1, int(.95 * len(s)))]:.2f}, max {s[-1]:.2f}"
                  + ("" if name == "old" else f"; differs: {[r['id'] for r in part if name in r['differs']]}"))
        if depth := sorted((r["deepest"] for r in part if "deepest" in r), reverse=True):
            print("  deepest old top-10 hit per question:", depth)
    print("IDENTICAL" if not bad else f"DIFFERENT: {bad}")
    return 1 if bad else 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--pools", type=int, nargs="*", default=[])
    ap.add_argument("--s1-only", action="store_true", help="leave out the questions infer gives a scope")
    ap.add_argument("--no-deepest", action="store_true", help="skip the extra searches that find the deepest hit")
    ap.add_argument("--ids", nargs="+")
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()
    qs = unnamed(dev_questions())
    if a.ids:
        qs = {i: qs[i] for i in a.ids}
    run(server.DemoEngine(**(fake_models() if a.dry else {"device": "cuda"})), qs, a.out, a.pools, a.s1_only, not a.no_deepest)
    sys.exit(summary(a.out))
