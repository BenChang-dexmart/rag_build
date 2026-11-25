"""What-if (in memory): FT-3a extended to product-manual parameter numbers (NN-NN). series_check.compare skips them
by design (series_check.py:8-9, a product manual's parameter numbers are that family's own names). Here the Lookup rows
of a parameter are grouped by product family (retrieve.doc_products) and compared with series_check.aligned /
_differences, same rules. Shown for the parameters behind dn-009 (09-22 / 09-20), dn-015 (07-03), dn-023 (09-29).
Run: DEXRAG_MVP=3 DEXRAG_ROUTE=rule DEXRAG_TWIN=0 python3 eval/diag_pre1/whatif_param.py [param ...]"""
import sys
from pathlib import Path
sys.path[:0] = [str(Path(__file__).resolve().parents[2]), str(Path(__file__).parent)]
import series_check, retrieve

def by_family(key):
    fam = retrieve.doc_products()
    g = {}
    for r in series_check._by_key().get(key, ()):
        f = fam.get(r["doc_id"])
        if f and f not in ("canopen", "cia402", "omx"):
            g.setdefault(f, []).append(r)
    return g

def compare_param(key):
    g = by_family(key)
    sigs = {f: series_check.aligned(key, rows) for f, rows in g.items()}
    fams = list(sigs)
    diffs = {f"{a}/{b}": d for n, a in enumerate(fams) for b in fams[n + 1:] if (d := series_check._differences(sigs[a], sigs[b]))}
    return {"families": fams, "same": not diffs if len(fams) >= 2 else None, "diffs": {k: v[:3] for k, v in list(diffs.items())[:4]}}

if __name__ == "__main__":
    for k in [a for a in sys.argv[1:] if not a.startswith("-")] or ["09-22", "09-20", "07-03", "09-29"]:
        r = compare_param(k)
        print(k, r["families"], "same:", r["same"])
        for p, d in r["diffs"].items():
            print("   ", p, d)


def sweep():
    """Every recorded pre1 row (dev_sel / ai_dev out) whose question names no family/series: parameter numbers in the
    question (variant Q, before the model) or in the kept claims' quotes (variant C, after it) that differ across
    product manuals -> the row would turn into the ask-back. Prints flips with judge labels."""
    import collections, re, scope, lookup_v3
    from extract import qs, judges, outs
    P = re.compile(lookup_v3.PARAM)
    c = collections.Counter()
    for i, o in sorted(outs.items()):
        if o.get("set") in ("dev_sel", "ai_dev"):
            continue
        fact = o.get("fact") or {}
        route = (fact.get("trace") or {}).get("route") or []
        if scope.named(qs[i]["question"], route):
            continue
        lab = tuple(sorted(x["label"] for x in judges.get(i, {}).values()))
        qp = [m[0] for m in P.finditer(qs[i]["question"])]
        cp = [m[0] for cl in fact.get("claims") or [] for m in P.finditer(cl.get("quote") or "")] if fact.get("status") == "answer" else []
        for v, ps in (("Q", qp), ("C", cp)):
            d = [p for p in dict.fromkeys(ps) if compare_param(p)["same"] is False]
            if d:
                c[f"{v} flip {lab}"] += 1
                print(f"  {v} {i} [{o['set']}] params={list(dict.fromkeys(ps))} differ={d} fact={fact.get('status')} "
                      f"final={o['reply'].get('status')} expected_gate={qs[i].get('expected_gate')} judges={lab}")
    print(dict(c))


if __name__ == "__main__" and "--sweep" in sys.argv:
    sweep()
