"""Every pre1 row whose final reply is clarify (or fact route clarify/abstain): which step produced it, vs both judges.
Mechanism key: fact gate (series_differs / product_off / multi_product / weak_evidence / protocol / no_route / None)
+ fact status + controller choice. Writes crosstab.json and prints the table."""
import json, glob, collections, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from extract import load, qs, outs, judges, ROOT

def key(o):
    rep, fact = o.get("reply") or {}, o.get("fact") or {}
    ft = fact.get("trace") or {}
    return (ft.get("gate"), fact.get("status"), (rep.get("flow") or {}).get("next"), rep.get("status"))

def jl(i):
    j = judges.get(i, {})
    return tuple(sorted(x["label"] for x in j.values())) if len(j) == 2 else None

if __name__ == "__main__":
    rows = []
    for i, o in outs.items():
        s = o.get("set")
        if s in ("dev_sel", "ai_dev"):
            continue
        k = key(o)
        rows.append({"id": i, "set": s, "fact_gate": k[0], "fact_status": k[1], "flow": k[2], "status": k[3],
                     "judges": jl(i), "type": (qs.get(i) or {}).get("type"), "expected_gate": (qs.get(i) or {}).get("expected_gate")})
    (Path(__file__).parent / "crosstab.json").write_text(json.dumps(rows, ensure_ascii=False, indent=0), "utf-8")
    c = collections.Counter()
    ex = collections.defaultdict(list)
    for r in rows:
        if r["status"] == "answer" and r["fact_status"] == "answer":
            continue
        kk = (r["fact_gate"], r["fact_status"], r["flow"], r["status"], r["judges"])
        c[kk] += 1
        ex[kk].append(r["id"])
    for kk, n in sorted(c.items(), key=lambda x: str(x[0])):
        print(n, kk, ex[kk][:30])
