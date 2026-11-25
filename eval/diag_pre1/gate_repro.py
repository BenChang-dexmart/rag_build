"""Deterministic reproduction of infer_scope.infer's gate from the recorded pre1 trace.searched ids (the retrieval
itself is not re-run: it needs the encoders). For each non-answer row: top-5 doc ids -> families -> the gate the
code would pick, compared with the recorded gate; plus where the gold doc ids sit in the searched list.
Run: DEXRAG_MVP=3 python3 eval/diag_pre1/gate_repro.py [ids...]"""
import json, os, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(Path(__file__).parent)]
import retrieve, reason, infer_scope
from extract import outs, qs

def chunk_doc():
    m = {}
    for c in retrieve.load_chunks():
        m[c["chunk_id"]] = c["doc_id"]
    return m

def repro(searched, cd):
    mapping = retrieve.doc_products()
    ps = [{"chunk_id": c, "doc_id": cd.get(c)} for c in searched]
    top = [(mapping.get(p["doc_id"]) or "").casefold() for p in ps[:5]]
    products = reason._products_from_passages(ps)
    protocols = sorted({f for f in top if f in infer_scope.PROTOCOL and top.count(f) >= 2})
    present = {f for f in top if f in infer_scope.PROTOCOL}
    if len(products) == 1 and os.environ.get("DEXRAG_INFER_PRODUCT") != "1":
        g = "product_off"
    elif len(products) == 1:
        g = "product"
    elif not products and present == set(infer_scope.MERGED) and sum(top.count(f) for f in infer_scope.MERGED) >= 2:
        g = "protocol"
    elif not products and len(protocols) == 1:
        g = "protocol"
    else:
        g = "multi_product" if products else "weak_evidence"
    return g, [p["doc_id"] for p in ps[:5]], top, products

if __name__ == "__main__":
    cd = chunk_doc()
    ids = sys.argv[1:]
    for i in ids:
        o = outs[i]; ft = (o.get("fact") or {}).get("trace") or {}
        s = ft.get("searched")
        if not s:
            print(i, "no searched list; recorded gate", ft.get("gate")); continue
        g, docs, top, products = repro(s, cd)
        gold = [x["doc_id"] for x in (qs[i].get("gold") or [])]
        rank = {d: next((k for k, c in enumerate(s) if cd.get(c) == d), None) for d in dict.fromkeys(gold)}
        print(json.dumps({"id": i, "recorded": ft.get("gate"), "repro": g, "top5_docs": docs, "top5_fam": top,
                          "products>=2": products, "gold_doc_first_rank": rank, "n_searched": len(s)}, ensure_ascii=False))
