"""What-if (in memory; series_check.py unchanged): FT-3a compares only the sub-index(es) the question names, when it
names any. Run over every dev question (all SETS incl. sibling/unstated/layout; dev_sel/ai_dev included for the gate
count): which questions whose verdict 'differs' today would pass, and their pre1 judge labels.
Run: DEXRAG_MVP=3 DEXRAG_ROUTE=rule DEXRAG_TWIN=0 python3 eval/diag_pre1/whatif_subindex.py"""
import re, sys
from pathlib import Path
sys.path[:0] = [str(Path(__file__).resolve().parents[2]), str(Path(__file__).parent)]
import series_check, lookup_v3
from extract import qs, judges, outs

SUB_RX = re.compile(r"(?:sub-?index|子索引|sub-?idx)\s*[:：]?\s*(?:0x)?([0-9A-Fa-f]{1,2})h?", re.I)

def named_subs(q):
    return {f"{int(m[1], 16):02X}h" for m in SUB_RX.finditer(q)}

def differs_restricted(key, subs):
    gs = [(series_check.name(sc), series_check.aligned(key, rows)) for sc, rows in series_check._groups(key).items()]
    if len(gs) < 2:
        return None
    keep = lambda a: {k: v for k, v in a.items() if k[1].lower() in {s.lower() for s in subs}}
    return any(series_check._differences(keep(gs[0][1]), keep(y)) for _, y in gs[1:])

if __name__ == "__main__":
    n_named = 0
    for i, q in sorted(qs.items()):
        v = series_check.verdict(q["question"])
        if not v or not v["differs"]:
            continue
        subs = named_subs(q["question"])
        gate = ((outs.get(i) or {}).get("fact") or {}).get("trace", {}) or {}
        lab = tuple(sorted(x["label"] for x in judges.get(i, {}).values()))
        if not subs:
            print(f"{i}: differs {v['differs']}, no sub-index named -> unchanged | pre1 gate {gate.get('gate')} | judges {lab}")
            continue
        n_named += 1
        still = [k for k in v["differs"] if differs_restricted(k, subs)]
        print(f"{i}: differs {v['differs']}, named sub {sorted(subs)} -> still differs {still} | pre1 gate {gate.get('gate')} | judges {lab}")
    print("questions with differs and a named sub-index:", n_named)
