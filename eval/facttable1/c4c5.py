"""Fact-Table-1 C4 and C5 as amended by docs/briefs/2026-11-24/fable-facttable1-decision.md section 4 (Fable
2026-11-24), for the FT-3a comparator series_check.py (series chapters of the shared manual only), CPU, no model.

  DEXRAG_MVP=3 python3 eval/facttable1/c4c5.py > eval/facttable1/c4c5_v2.out

C4: OD_SAME / OD_DIFF of eval/proto/sample_neg.py (pools: eval/facttable1/sample_neg_pools.json), the dev_proto keys,
100Ch / 1010h / 1011h same, 04-01 / 02-01 / 0011h / 09-26 not compared (no series-chapter rows), dn-023 no key.
C5: on the dev_proto / dev_neg questions whose scope.named is empty, which ones FT-3a asks back (series_check.verdict
differs), plus do-026 (names M0X). dev150 CLARIFY / ABSTAIN are measured on the pipeline (eval/facttable1/c6.py)."""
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

DP_DIFF = ["1008h", "1002h", "1003h", "100Ah", "1601h", "1A03h"]  # different
SAME = ["100Ch", "1010h", "1011h"]  # dn-017 / 018 / 019: same
NOT_COMPARED = ["04-01", "02-01", "0011h", "09-26"]  # dn-020 / 021, dp-004, dp-024: no series-chapter rows
ASK = {"dev_proto": ["dp-074", "dp-075", "dp-076", "dp-077", "dp-078"],
       "dev_neg": ["dn-001", "dn-002", "dn-003", "dn-004", "dn-005", "dn-006", "dn-007"]}


def qs(f: str) -> dict[str, dict]:
    return {q["id"]: q for q in map(json.loads, (ROOT / f).read_text("utf-8").splitlines())}


def show(key: str) -> str:
    c = series_check.compare(key)
    return f"{key}: { {True: 'same', False: 'DIFFERENT', None: 'not compared'}[c['same']] } groups={c['groups']}"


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
        print(f"C4 dev_proto {show(k)} (rule: DIFFERENT)")
        bad += [k] if series_check.compare(k)["same"] is not False else []
    for k in SAME:
        print(f"C4 {show(k)} (rule: same)")
        bad += [k] if series_check.compare(k)["same"] is not True else []
    for k in NOT_COMPARED:
        print(f"C4 {show(k)} (rule: not compared)")
        bad += [k] if series_check.compare(k)["same"] is not None else []
    neg = qs("eval/proto/dev_neg.jsonl")
    print(f"C4 dn-023 keys {lookup_v3.keys(neg['dn-023']['question'])} (rule: no key)")
    bad += ["dn-023"] if lookup_v3.keys(neg["dn-023"]["question"]) else []
    print(f"C4 {'PASS' if not bad else 'NOT MET'}: {bad}")

    rule = retrieve.Analyzer(retrieve.DEFAULT)
    bad5 = []
    print("C5:")
    for f in ("eval/proto/dev_proto.jsonl", "eval/proto/dev_neg.jsonl"):
        name = Path(f).stem
        for gate in ("CLARIFY", "PASS", "ABSTAIN"):
            rows = [q for q in qs(f).values() if q["expected_gate"] == gate and not scope.named(q["question"], rule.route(q["question"]))]
            asked = [q["id"] for q in rows if (v := series_check.verdict(q["question"])) and v["differs"]]
            print(f"   {name} {gate}: scope.named empty {len(rows)}, with a key {sum(bool(lookup_v3.keys(q['question'])) for q in rows)}, "
                  f"asked back {len(asked)} {asked}")
            if gate == "CLARIFY":
                miss = [i for i in ASK[name] if i not in asked]
                print(f"      rule: {ASK[name]} all asked; not asked {miss}; others asked {[i for i in asked if i not in ASK[name]]}")
                bad5 += miss
            if gate == "PASS":
                bad5 += asked
    ov = qs("eval/overlap/dev_overlap.jsonl")["do-026"]["question"]
    named = scope.named(ov, rule.route(ov))
    asked26 = not named and bool((v := series_check.verdict(ov)) and v["differs"])
    print(f"   do-026 scope.named {sorted(named)}: asked back {asked26} (rule: not)")
    bad5 += ["do-026"] if asked26 else []
    print(f"C5 (dev_proto / dev_neg / do-026 part) {'PASS' if not bad5 else 'NOT MET'}: {bad5}")

if __name__ == "__main__":
    main()
