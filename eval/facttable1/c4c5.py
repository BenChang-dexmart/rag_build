"""Fact-Table-1 C4 and C5 (spec section 6) for the FT-3a comparator eval/facttable1/series_check.py, CPU, no model.

  DEXRAG_MVP=3 python3 eval/facttable1/c4c5.py > eval/facttable1/c4c5.out

C4: OD_SAME / OD_DIFF of eval/proto/sample_neg.py (its pools: eval/facttable1/sample_neg_pools.json), the dev_proto keys
and the dev_neg PASS keys the spec names. C5 (for the record only: FT-3a is not wired after C4): on the dev_proto /
dev_neg questions whose rule route is empty or protocols only, whether series_check.verdict would ask back."""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(Path(__file__).resolve().parent)]
os.environ.setdefault("DEXRAG_MVP", "3")
import lookup_v3  # noqa: E402
import retrieve  # noqa: E402
import scope  # noqa: E402
import series_check  # noqa: E402

DP_DIFF = ["1008h", "1002h", "1003h", "100Ah", "1601h", "1A03h"]  # spec C4: dev_proto keys judged "different"
DN_SAME = ["dn-017", "dn-018", "dn-019", "dn-020", "dn-021", "dn-023"]  # spec C4: their keys judged "same"


def qs(f: str) -> dict[str, dict]:
    return {q["id"]: q for q in map(json.loads, (ROOT / f).read_text("utf-8").splitlines())}


def show(key: str) -> str:
    c = series_check.compare(key)
    return f"{key}: {'same' if c['same'] else 'DIFFERENT'} groups={c['groups']}"


def main() -> None:
    pools = json.loads((ROOT / "eval/facttable1/sample_neg_pools.json").read_text("utf-8"))["pools"]
    bad = []
    same = pools["od_same_indices"]
    ok = [k for k in same if series_check.compare(k)["same"]]
    print(f"C4 OD_SAME {len(ok)}/{len(same)} same (rule {len(same)}/{len(same)}); not: {sorted(set(same) - set(ok))}")
    bad += sorted(set(same) - set(ok))
    diff = pools["od_diff_groups"]
    okd = [g for g in diff if not series_check.compare(g[1])["same"]]
    print(f"C4 OD_DIFF {len(okd)}/{len(diff)} different (rule {len(diff)}/{len(diff)}); not: {[g for g in diff if g not in okd]}")
    bad += [g[1] for g in diff if g not in okd]
    for k in DP_DIFF:
        c = series_check.compare(k)
        print(f"C4 dev_proto {show(k)} (rule: DIFFERENT)")
        bad += [k] if c["same"] else []
    neg = qs("eval/proto/dev_neg.jsonl")
    for i in DN_SAME:
        keys = lookup_v3.keys(neg[i]["question"])
        if not keys:
            print(f"C4 {i}: no key in the question (rule: same) :: {neg[i]['question']}")
        for k in keys:
            print(f"C4 {i} {show(k)} (rule: same)")
            bad += [f"{i}:{k}"] if not series_check.compare(k)["same"] else []
    print(f"C4 {'PASS' if not bad else 'NOT MET'}: {bad}")

    rule = retrieve.Analyzer(retrieve.DEFAULT)
    print("C5 (record only; FT-3a not wired):")
    for f in ("eval/proto/dev_proto.jsonl", "eval/proto/dev_neg.jsonl"):
        for gate in ("CLARIFY", "PASS", "ABSTAIN"):
            rows = [q for q in qs(f).values() if q["expected_gate"] == gate
                    and all(x in scope.PROTOCOL_FAMILIES for x in rule.route(q["question"]))]
            keyed = [q for q in rows if lookup_v3.keys(q["question"])]
            asked = [q["id"] for q in keyed if (v := series_check.verdict(q["question"])) and v["differs"]]
            print(f"   {Path(f).stem} {gate}: route empty/protocol {len(rows)}, with a key {len(keyed)}, would ask back {len(asked)} {asked}; "
                  f"no key: {[q['id'] for q in rows if q not in keyed]}")


if __name__ == "__main__":
    main()
