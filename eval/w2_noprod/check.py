#!/usr/bin/env python3
"""W2 CPU acceptance (DEXRAG_ONESERIES; docs/briefs/2026-12-15/fable-gate3-pivot.md 三 W2), no LLM, no GPU.

  DEXRAG_MVP=3 python3 eval/w2_noprod/check.py [--noprod FILE] [--run1 DIR]

Check 2: on dev_noprod, the routing decision demo/server.py _ask_fact takes before any model call, with the switch on:
  series_differs (FT-3a ask-back, before W2) -> 'clarify'; else infer_scope.one_series -> that family; else 'not routed'
  (the path before W2: infer_scope.infer / S1, unchanged). Right = a unique item routed to its key's one product
  family; a control item not routed (it stays on the clarify path it had before W2).
Re-route list: the run1 questions (583) that name no product (rule route empty) and that W2 would route.
Writes decisions.json and reroute_run1.json next to this file; prints a summary.
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "eval" / "w1_rowprint"))
os.environ.setdefault("DEXRAG_MVP", "3")

import infer_scope  # noqa: E402
import lookup_v3  # noqa: E402
import retrieve  # noqa: E402
import series_check  # noqa: E402

SETS = ("dev", "dev_sibling", "dev_unstated", "dev_layout", "dev_proto", "dev_neg", "dev_overlap", "dev_table", "sib2_off")


def decision(question: str, chunks: list[dict], rule) -> str:
    """What _ask_fact does before the model with DEXRAG_ONESERIES=1 (the order of demo/server.py)."""
    import scope
    route = rule.route(question)
    if not scope.named(question, route):
        v = series_check.verdict(question)
        if v and v["differs"]:
            return "clarify:series_differs"
    if route:
        return "named:" + "+".join(route)
    return infer_scope.one_series(question, chunks) or "not routed"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--noprod", default="/data/Dexmart/rag/eval/noprod/dev_noprod.jsonl")
    ap.add_argument("--run1", default="/data/Dexmart/rag/gpu_job/run1/out")
    a = ap.parse_args()
    chunks = retrieve.load_chunks()
    rule = retrieve.Analyzer(retrieve.DEFAULT)
    idx = infer_scope.key_families(chunks)
    out, c = [], collections.Counter()
    for line in Path(a.noprod).read_text("utf-8").splitlines():
        r = json.loads(line)
        got = decision(r["question"], chunks, rule)
        want = r["products"][0].casefold() if r["type"] == "unique" else "not routed"
        ok = got == want
        c[f"{r['type']} right" if ok else f"{r['type']} wrong"] += 1
        keys = lookup_v3.keys(r["question"])
        out.append({"id": r["id"], "type": r["type"], "keys": keys, "families": {k: sorted(idx.get(k, ())) for k in keys},
                    "decision": got, "expected": want, "right": ok})
    (HERE / "decisions.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), "utf-8")
    import replay  # the W1 harness: question texts by id
    rows = [(s, json.loads(x)) for s in SETS for x in Path(a.run1, s, "matrix.jsonl").read_text("utf-8").splitlines()]
    qs = replay.questions({r["id"] for _, r in rows})
    rer = []
    for s, r in rows:
        q = qs[r["id"]]
        got = decision(q, chunks, rule)
        if not got.startswith(("named:", "clarify:")) and got != "not routed":
            rer.append({"set": s, "id": r["id"], "family": got, "keys": lookup_v3.keys(q),
                        "run1_gate": (r["fact"].get("trace") or {}).get("gate"), "run1_status": r["fact"].get("status"),
                        "run1_reply_status": (r.get("reply") or {}).get("status")})
    (HERE / "reroute_run1.json").write_text(json.dumps(rer, ensure_ascii=False, indent=1), "utf-8")
    print(json.dumps({"noprod": dict(c), "wrong": [x for x in out if not x["right"]],
                      "run1_rows": len(rows), "run1_rerouted": len(rer),
                      "run1_rerouted_by_set": dict(collections.Counter(x["set"] for x in rer))}, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
