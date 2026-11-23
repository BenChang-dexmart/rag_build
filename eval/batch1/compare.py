"""Batch-1: before/after table of two gate_probe.py runs (same questions).

  python3 eval/batch1/compare.py BEFORE.json AFTER.json [--group FIELD]

Per expected gate: scoped (the fact route reached the model with passages) and answer page in context, before -> after;
the questions whose gate, route or answer-page result changed are listed by id.
"""
from __future__ import annotations

import collections
import json
import sys


def main(before: str, after: str, group: str = "expected_gate") -> None:
    b = {(r["set"], r["id"]): r for r in json.load(open(before, encoding="utf-8"))}
    a = {(r["set"], r["id"]): r for r in json.load(open(after, encoding="utf-8"))}
    assert b.keys() == a.keys(), "different question lists"
    rows = collections.defaultdict(lambda: collections.Counter())
    changed = []
    for k in b:
        x, y = b[k], a[k]
        g = x.get(group) or "-"
        c = rows[(k[0], str(g))]
        c["n"] += 1
        c["scoped_before"] += x["scoped"]
        c["scoped_after"] += y["scoped"]
        c["routed"] += bool(x["rule_route"])
        if x["evidence"]:
            c["with_page"] += 1
            c["page_before"] += bool(x["evidence_in_context"])
            c["page_after"] += bool(y["evidence_in_context"])
        if (x["gate"], x["route"], x["evidence_in_context"], x["rule_route"]) != (y["gate"], y["route"], y["evidence_in_context"], y["rule_route"]):
            changed.append((k[0], k[1], g, x["rule_route"], y["rule_route"], x["gate"], y["gate"], x["route"], y["route"],
                            x["evidence_in_context"], y["evidence_in_context"]))
        c["context_changed"] += x["context"] != y["context"]
        c["abstain_terms_before"] += bool(x.get("abstain_terms_in_context"))
        c["abstain_terms_after"] += bool(y.get("abstain_terms_in_context"))
    print("| set | group | n | routed | scoped before→after | answer page in context before→after | context changed | abstain term in context before→after |")
    print("|---|---|---|---|---|---|---|---|")
    for (s, g), c in sorted(rows.items()):
        page = f"{c['page_before']}→{c['page_after']} / {c['with_page']}" if c["with_page"] else "—"
        print(f"| {s} | {g} | {c['n']} | {c['routed']} | {c['scoped_before']}→{c['scoped_after']} | {page} | {c['context_changed']} | {c['abstain_terms_before']}→{c['abstain_terms_after']} |")
    print("\nchanged (set, id, group, rule_route b/a, gate b/a, route b/a, page b/a):")
    for row in changed:
        print(" ", row)


if __name__ == "__main__":
    args = [x for x in sys.argv[1:] if not x.startswith("--")]
    grp = next((x.split("=", 1)[1] for x in sys.argv[1:] if x.startswith("--group=")), "expected_gate")
    main(args[0], args[1], grp)
