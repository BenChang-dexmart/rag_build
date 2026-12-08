"""S1 C2 (spec_s1_gate.md, F10): with DEXRAG_S1=1, replay the pre1 rows (gpu_job/pre1/out/*/matrix.jsonl, commit 727215a;
product code unchanged to 6114835) through THIS branch's code, CPU, no model, no encoder:
  - route: rule route -> demo.server.question_search_route, off and on, for all 599 questions;
  - F2: series_check.verdict off and on, for every question that names nothing (scope.named empty);
  - F3 / item 2: infer_scope.infer off and on on a stub engine that returns the recorded trace.searched passages
    (as eval/diag_pre1/gate_repro.py, but the real function); on-gate in S1_GATES = the row enters item 2;
  - F1: recorded fact.trace (gate protocol, status abstain) and recorded controller choice (ask_product on an abstain),
    as eval/proto_nonanswer/measure_f1.py; the CPU cannot say whether the model abstains.
Then the rule: questions that name a product or a protocol (rule route not empty), or that had a protocol scope in
pre1, change only by F1-F3 or the route. Prints every changed id.

  DEXRAG_MVP=3 DEXRAG_ROUTE=rule DEXRAG_TWIN=0 python3 eval/s1_gate/c2_replay.py > eval/s1_gate/c2_replay.out"""
from __future__ import annotations

import collections
import json
import os
import sys
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[1]), str(HERE)]
os.environ.setdefault("DEXRAG_MVP", "3")
import infer_scope  # noqa: E402
import mvp4  # noqa: E402
import qs  # noqa: E402
import retrieve  # noqa: E402
import scope  # noqa: E402
import series_check  # noqa: E402
from demo import server  # noqa: E402

ON, OFF = {"DEXRAG_S1": "1"}, {"DEXRAG_S1": ""}
RULE = retrieve.Analyzer(retrieve.DEFAULT)
DOC = {c["chunk_id"]: c["doc_id"] for c in retrieve.load_chunks()}


def doc_of(cid: str) -> str | None:
    if cid in DOC:
        return DOC[cid]
    if cid.startswith("L"):
        return (mvp4.lookup_recs().get(cid) or {}).get("doc_id")
    return DOC.get(cid.split("+")[0])


class Stub:
    """retrieve_chunks_for_products -> the recorded searched passages (doc ids only; infer reads nothing else)."""

    def __init__(self, searched):
        self.ps = [{"chunk_id": c, "doc_id": doc_of(c)} for c in searched]

    def retrieve_chunks_for_products(self, q, products):
        return products, [p["chunk_id"] for p in self.ps], self.ps


def labels(j: dict) -> tuple:
    return tuple(sorted(x.get("label") for x in j.values())) if j else ()


def main() -> None:
    questions = {q["id"]: q for q in qs.questions()}
    rows, judges = qs.pre1_rows(), qs.judges()
    assert set(rows) == set(questions), (len(rows), len(questions))
    out = collections.defaultdict(list)
    for i, q in questions.items():
        text, r = q["question"], rows[i]
        fact = r.get("fact") or r.get("reply") or {}
        ft = fact.get("trace") or {}
        route = RULE.route(text)
        named = bool(route) or ft.get("gate") == "protocol"
        changes = []
        with patch.dict(os.environ, OFF):
            s_off = server.question_search_route(route, text) if route else []
        with patch.dict(os.environ, ON):
            s_on = server.question_search_route(route, text) if route else []
        if s_off != s_on:
            changes.append("route")
            out["route"].append((i, route, s_off, s_on, labels(judges.get(i))))
        if not scope.named(text, route):
            with patch.dict(os.environ, OFF):
                v_off = series_check.verdict(text)
            with patch.dict(os.environ, ON):
                v_on = series_check.verdict(text)
            d_off, d_on = bool(v_off and v_off["differs"]), bool(v_on and v_on["differs"])
            if d_off != d_on:
                changes.append("F2")
                out["F2"].append((i, ft.get("gate"), v_off["differs"], v_on["differs"], labels(judges.get(i))))
        if ft.get("searched"):
            with patch.dict(os.environ, OFF):
                g_off = infer_scope.infer(Stub(ft["searched"]), text)
            with patch.dict(os.environ, ON):
                g_on = infer_scope.infer(Stub(ft["searched"]), text)
            if g_off["gate"] != ft.get("gate"):
                out["repro_mismatch"].append((i, ft.get("gate"), g_off["gate"]))
            if (g_off["gate"], g_off["scope"]) != (g_on["gate"], g_on["scope"]):
                changes.append("F3")
                out["F3"].append((i, g_off["gate"], g_on["gate"], g_on["scope"], labels(judges.get(i))))
            if not g_on["scope"] and g_on["gate"] in infer_scope.S1_GATES:
                changes.append("item2")
                out["item2"].append((i, q["_set"], g_on["gate"], labels(judges.get(i))))
        server_f1 = ft.get("gate") == "protocol" and ft.get("status") == "abstain" and fact.get("status") == "clarify"
        fact_abstain = server_f1 or fact.get("status") == "abstain"
        flow_f1 = fact_abstain and (r.get("reply", {}).get("flow") or {}).get("next") == "ask_product" \
            and r.get("reply", {}).get("status") == "clarify"
        if server_f1 or flow_f1:
            changes.append("F1")
            out["F1"].append((i, "server" if server_f1 else "flow", r["reply"].get("status"), "abstain", labels(judges.get(i))))
        if named and changes:
            out["named_changed"].append((i, changes))
        if named and set(changes) - {"F1", "F2", "F3", "route"}:
            out["named_other"].append((i, changes))
    print("C2 replay, DEXRAG_S1 on vs off, branch code, pre1 rows", len(rows))
    print("infer gate reproduced from recorded searched (off == recorded):",
          sum(1 for r in rows.values() if ((r.get("fact") or {}).get("trace") or {}).get("searched")) - len(out["repro_mismatch"]),
          "/", sum(1 for r in rows.values() if ((r.get("fact") or {}).get("trace") or {}).get("searched")),
          "mismatch", out["repro_mismatch"])
    for key, title in (("route", "route changes (search filter), all listed"), ("F1", "F1 path (recorded fact.status)"),
                       ("F2", "F2 FT-3a differs changes"), ("F3", "F3 infer gate changes"),
                       ("item2", "enter item 2 (no-scope gate under S1)"),
                       ("named_changed", "named / protocol-scope questions that change (all must be F1-F3 or route)"),
                       ("named_other", "named / protocol-scope questions changed by anything else (must be 0)")):
        print(f"\n## {title}: {len(out[key])}")
        for x in out[key]:
            print(" ", *x)
    by = collections.Counter(x[3] for x in out["item2"])
    print("\nitem2 by pre1 judges:", dict(by))
    print("PASS" if not out["named_other"] else "FAIL")


if __name__ == "__main__":
    main()
