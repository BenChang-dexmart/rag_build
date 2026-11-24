"""Fact-Table-1 C6 (docs/briefs/2026-11-24/spec_facttable1.md section 6): proxy-ranking probe of the passages the fact
route sends the model, Lookup rows included. Same engine as eval/simplify1/probe.py (eval/batch1/gate_probe.py: BM25 +
bge-m3 dense, NO reranker, fake LLM that answers `insufficient`). NOT the host ranking.

  .venv/bin/python eval/facttable1/probe.py --root DIR --out OUT.json QFILE...   the code in DIR (before: a worktree)

Per question: rule route, gate, status, and per passage its chunk id, manual, pages, scope (scope.passage_scope of the
code in DIR, or of this tree's scope.py when DIR predates it) and the question's keys the passage holds."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "batch1"))
import gate_probe  # noqa: E402  (clears DEXRAG_* / DEMO_* and sets the CPU environment)


def main(root: Path, out: Path, files: list[str], exact_only: bool = False) -> None:
    e, _seen, _cache, mvp4 = gate_probe.engine_for(root)
    if exact_only:  # C6's fallback: FT-3b in exact only, the general chunks as before
        from demo import server
        server.series_over_general = lambda question, hits: hits
    import lookup_v3
    import scope
    rows = []
    for f in files:
        for q in gate_probe.load_qs(f):
            r = e._ask_fact(q["question"])
            t = r["trace"]
            keys = set(lookup_v3.keys(q["question"]))
            passages = []
            for cid in t["chunk_ids"]:
                p = mvp4.passage(cid, e.by_id)
                held = sorted(keys & set(mvp4.lookup_recs()[cid]["key"] if cid.startswith("L") else lookup_v3.keys(p["text"])))
                passages.append({"chunk_id": cid, "doc_id": p["doc_id"], "pages": [p["pages"][0], p["pages"][-1]],
                                 "scope": sorted(scope.passage_scope(p)), "keys": held})
            rows.append({"set": Path(f).stem, "id": q["id"], "expected_gate": q.get("expected_gate"),
                         "answer_source": q.get("answer_source"), "keys": sorted(keys), "rule_route": e.rule.route(q["question"]),
                         "route": t["route"], "gate": t["gate"], "status": r["status"], "passages": passages})
            print(q["id"], t["gate"], t["route"], len(passages), flush=True)
    out.write_text(json.dumps(rows, ensure_ascii=False, indent=1), "utf-8")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="+")
    ap.add_argument("--root", default=str(HERE.parents[1]))
    ap.add_argument("--out", required=True)
    ap.add_argument("--exact-only", action="store_true", help="C6's fallback: FT-3b in exact only")
    a = ap.parse_args()
    main(Path(a.root).resolve(), Path(a.out), a.files, a.exact_only)
