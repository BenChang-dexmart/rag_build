"""Simplify-1 CPU probe (same engine as eval/batch1/gate_probe.py: BM25 + bge-m3 dense, no reranker, fake LLM).

  python3 eval/simplify1/probe.py --root DIR --out OUT.json QFILE...

Per question: rule route, gate, the top passage of a question that names nothing (chunk id and scope; trace.top, None
before Simplify-1), the families of the top ten search hits (in order) and of the passages sent to the model, their
chunk ids, the gold evidence families and whether an answer page is in the passages. NOT the host ranking.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "batch1"))
import gate_probe  # noqa: E402  (clears DEXRAG_* / DEMO_* and sets the CPU environment)


def main(root: Path, out: Path, files: list[str]) -> None:
    e, seen, cache, mvp4 = gate_probe.engine_for(root)
    import retrieve
    fam = {d: (p or "").casefold() for d, p in retrieve.doc_products().items()}
    inner = e.ix.search

    def search(q, k=10):
        hits = inner(q, k)
        seen.setdefault("hits", [])
        seen["hits"].append([fam.get(c.get("doc_id"), "") for _, c in hits])
        return hits
    e.ix.search = search
    rows = []
    for f in files:
        for q in gate_probe.load_qs(f):
            seen.clear()
            r = e._ask_fact(q["question"])
            t = r["trace"]
            ctx = sorted({x for cid in t["chunk_ids"] for x in gate_probe.pages_of(cid, e.by_id)})
            text = retrieve.normalize(" ".join(e.by_id[c]["text"] for cid in t["chunk_ids"] for c in cid.split("+") if c in e.by_id))
            ev = [(x["doc_id"], x["page"]) for x in (q.get("evidence") or q.get("gold") or []) if x.get("doc_id") and x.get("page")]
            named = q.get("product") or q.get("products")
            rows.append({
                "set": Path(f).stem, "id": q["id"], "expected_gate": q.get("expected_gate"),
                "named": bool(named), "rule_route": e.rule.route(q["question"]), "route": t["route"], "gate": t["gate"], "top": t.get("top"),
                "status_scoped": bool(t["route"]),
                "top10": (seen.get("hits") or [[]])[-1],
                "chunk_ids": t["chunk_ids"],
                "passage_families": [fam.get(e.by_id[c.split("+")[0]]["doc_id"], "") for c in t["chunk_ids"] if c.split("+")[0] in e.by_id],
                "gold_families": sorted({fam.get(d, "") for d, _ in ev}),
                "context": [list(x) for x in ctx], "evidence": [list(x) for x in ev],
                "evidence_in_context": any(tuple(x) in ctx for x in ev) if ev else None,
                "abstain_terms_in_context": [w for w in q.get("abstain_terms") or [] if retrieve.normalize(w) in text]})
            print(q["id"], t["gate"], t["route"], rows[-1]["evidence_in_context"], flush=True)
    out.write_text(json.dumps(rows, ensure_ascii=False, indent=1), "utf-8")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="+")
    ap.add_argument("--root", default=str(HERE.parents[1]))
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    main(Path(a.root).resolve(), Path(a.out), a.files)
