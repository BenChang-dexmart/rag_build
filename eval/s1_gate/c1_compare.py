"""S1 C1 (spec_s1_gate.md): DEXRAG_S1 unset, HEAD (git archive 6114835) and this branch give, for all 599 development
questions, the same gate, route, passages sent (trace chunk_ids), search filters, LLM requests (sha256 of messages +
schema + max_tokens), status and reply text. Inputs: two probe.py run outputs (same CPU engine, same fake LLM).

  python3 eval/s1_gate/c1_compare.py eval/s1_gate/c1_head.json eval/s1_gate/c1_branch_off.json > eval/s1_gate/c1_compare.out"""
import json
import sys

FIELDS = ("rule_route", "filters", "gate", "route", "chunk_ids", "requests", "status", "reply_sha")


def main(a: str, b: str) -> None:
    x = {r["id"]: r for r in json.load(open(a, encoding="utf-8"))}
    y = {r["id"]: r for r in json.load(open(b, encoding="utf-8"))}
    assert x.keys() == y.keys(), "different question lists"
    diff = {i: [f for f in FIELDS if x[i][f] != y[i][f]] for i in x}
    diff = {i: f for i, f in diff.items() if f}
    print(f"questions {len(x)}; LLM requests {sum(len(r['requests']) for r in x.values())}; "
          f"gates {sorted({str(r['gate']) for r in x.values()})}")
    print(f"different: {len(diff)}")
    for i, f in sorted(diff.items()):
        print(" ", i, f)
    print("PASS" if not diff and len(x) == 599 else "FAIL")


if __name__ == "__main__":
    main(*sys.argv[1:3])
