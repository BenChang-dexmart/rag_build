"""S1 CPU probe (spec_s1_gate.md C1, C3, C6). Engine as eval/batch1/gate_probe.py: BM25 + bge-m3 dense (stored vectors,
the missing query vectors encoded here on CPU), no colbert lane, NO reranker (the fused order is kept), fake LLM that
returns `insufficient`. NOT the host ranking: every passage list below is a CPU proxy, an estimate.

  python3 eval/s1_gate/probe.py encode --enc ENC.json                 bge-m3 on CPU: vectors of the 599 dev questions
  python3 eval/s1_gate/probe.py run --root DIR --enc ENC --out OUT [--s1] [--ids ID ...]
        DemoEngine._ask_fact of the code in DIR on the 599 dev questions (or the ids): rule route, search filters,
        trace gate / route / chunk_ids / status, and a sha256 of every request sent to the LLM (messages, schema,
        max_tokens). C1 runs it on HEAD (git archive 6114835) and on this branch, both with DEXRAG_S1 unset.
  python3 eval/s1_gate/probe.py groups --root DIR --enc ENC --out OUT --k 2 3 4 [--ids ID ...]
        infer_scope.s1_passages of the code in DIR for each k: the pages of every group, the characters of the passage
        blocks and the request (C3, C6).

One process loads the engine at a time (this machine has 6 GB)."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import qs  # noqa: E402  (pure: reads question files only)

ENV = {"DEXRAG_MVP": "3", "DEXRAG_ROUTE": "rule", "DEXRAG_TWIN": "0"}


def _gate_probe(root: Path, enc: Path):
    sys.path.insert(0, str(root / "eval" / "batch1"))
    import gate_probe  # clears DEXRAG_* / DEMO_* at import
    os.environ.update(ENV)
    gate_probe.ENC = enc
    return gate_probe


def encode(enc: Path) -> None:
    sys.path.insert(0, str(HERE.parents[1]))
    os.environ.update(ENV, HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1", CUDA_VISIBLE_DEVICES="")
    import torch
    torch.set_num_threads(6)
    import llm1_host
    import retrieve
    store = json.loads(enc.read_text("utf-8")) if enc.exists() else {}
    todo = {retrieve.emb_key("query", q["question"]): q["question"] for q in qs.questions()}
    todo = {k: t for k, t in todo.items() if k not in store}
    print("to encode", len(todo), flush=True)
    if not todo:
        return
    m3 = llm1_host.m3_live("cpu")
    for i, (k, t) in enumerate(todo.items(), 1):
        store[k] = [round(x, 7) for x in m3(t)[0]]
        if i % 25 == 0:
            print(i, flush=True)
            enc.write_text(json.dumps(store), "utf-8")
    enc.write_text(json.dumps(store), "utf-8")


def _own_query_vectors(e) -> None:
    """gate_probe's enc reads the same dict Dense uses as its store, and _retrieve_routed_chunks pops the query key from
    that store after each search: a question searched twice (infer, then one search per group) would lose its vector.
    The engine encodes live on the host; here enc reads a copy."""
    import retrieve
    store = dict(e.dense.store)
    e.enc = lambda text: (store[retrieve.emb_key("query", text)], None)


def _sha(obj) -> str:
    return hashlib.sha256(json.dumps(obj, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()[:16]


def _pick(ids: list[str] | None) -> list[dict]:
    pool = qs.questions()
    return [q for q in pool if q["id"] in set(ids)] if ids else pool


def run(root: Path, enc: Path, out: Path, s1: bool, ids: list[str] | None) -> None:
    gp = _gate_probe(root, enc)
    if s1:
        os.environ["DEXRAG_S1"] = "1"
    e, seen, _cache, _mvp4 = gp.engine_for(root)
    _own_query_vectors(e)
    filters, requests = [], []
    search = e.ix.search

    def logged(q, k=10):
        filters.append(sorted(getattr(e._route_local, "products", None) or e.forced[0] or []))
        return search(q, k)
    e.ix.search = logged

    def call_llm(question, messages, schema=None, max_tokens=None):
        requests.append({"messages": messages, "schema": schema, "max_tokens": max_tokens})
        return '{"status":"insufficient","claims":[],"answer_type":"concise"}'
    e.call_llm = call_llm
    rows, t0 = [], time.time()
    for q in _pick(ids):
        filters.clear()
        requests.clear()
        r = e._ask_fact(q["question"])
        t = r["trace"]
        rows.append({"set": q["_set"], "id": q["id"], "rule_route": e.rule.route(q["question"]), "filters": list(filters),
                     "gate": t["gate"], "route": t["route"], "chunk_ids": t["chunk_ids"], "status": r["status"],
                     "reply_sha": _sha(r["reply"]), "requests": [_sha(x) for x in requests],
                     "prompt_chars": [sum(len(m["content"]) for m in x["messages"]) for x in requests],
                     **({"s1": t["s1"]} if "s1" in t else {})})
        print(q["id"], t["gate"], t["route"], len(t["chunk_ids"]), flush=True)
    out.write_text(json.dumps(rows, ensure_ascii=False, indent=0), "utf-8")
    import infer_scope
    from demo import server
    print("code", server.__file__, infer_scope.__file__, "S1 symbols", hasattr(infer_scope, "decide"))
    print("rows", len(rows), "seconds", round(time.time() - t0))


def groups(root: Path, enc: Path, out: Path, ks: list[int], ids: list[str] | None) -> None:
    gp = _gate_probe(root, enc)
    os.environ["DEXRAG_S1"] = "1"
    e, _seen, _cache, _mvp4 = gp.engine_for(root)
    _own_query_vectors(e)
    import infer_scope
    import mvp4
    import scope
    rows = []
    for q in _pick(ids):
        per_k = {}
        inf = infer_scope.infer(e, q["question"])
        for k in ks:
            ps, gs = infer_scope.s1_passages(e, q["question"], k=k, max_chars=10 ** 9)  # uncapped: the cap is C6's
            capped, _ = infer_scope.s1_passages(e, q["question"], k=k)
            msgs = infer_scope.s1_messages(q["question"], capped)
            capped_ids = {p["chunk_id"] for p in capped}
            per_k[k] = {"groups": [infer_scope.s1_group_name(g, "zh") for g in gs],
                        "passages": [{"group": infer_scope.s1_group_name(scope.passage_scope(p), "zh"), "chunk_id": p["chunk_id"],
                                      "doc_id": p["doc_id"], "pages": list(range(p["pages"][0], p["pages"][-1] + 1)),
                                      "sent": p["chunk_id"] in capped_ids} for p in ps],
                        "n_passages": len(ps), "n_capped": len(capped),
                        "dropped_by_cap": [p["chunk_id"] for p in ps if p["chunk_id"] not in capped_ids],
                        "block_chars": sum(len(mvp4.block(i, p)) for i, p in enumerate(ps, 1)),
                        "block_chars_capped": sum(len(mvp4.block(i, p)) for i, p in enumerate(capped, 1)),
                        "request_chars": sum(len(m["content"]) for m in msgs), "request_text": msgs}
        rows.append({"id": q["id"], "set": q["_set"], "gate": inf["gate"], "scope": inf["scope"], "k": per_k})
        print(q["id"], inf["gate"], {k: (v["n_passages"], v["block_chars"]) for k, v in per_k.items()}, flush=True)
    out.write_text(json.dumps(rows, ensure_ascii=False, indent=0), "utf-8")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=("encode", "run", "groups"))
    ap.add_argument("--root", default=str(HERE.parents[1]))
    ap.add_argument("--enc", required=True)
    ap.add_argument("--out")
    ap.add_argument("--s1", action="store_true")
    ap.add_argument("--k", type=int, nargs="+", default=[2, 3, 4])
    ap.add_argument("--ids", nargs="+")
    a = ap.parse_args()
    if a.cmd == "encode":
        encode(Path(a.enc))
    elif a.cmd == "run":
        run(Path(a.root).resolve(), Path(a.enc), Path(a.out), a.s1, a.ids)
    else:
        groups(Path(a.root).resolve(), Path(a.enc), Path(a.out), a.k, a.ids)
