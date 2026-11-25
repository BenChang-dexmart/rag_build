"""What-if (in memory): FT-3a also reads PDO labels in the question as object keys -- TPDOn mapping -> 1A0(n-1)h,
RPDOn mapping -> 160(n-1)h (n = 1..4); a question naming 'communication'/'通訊參數'/COB-ID/transmission type maps to
180(n-1)h / 140(n-1)h instead. Condition as today: question names no family and no series (scope.named on the
recorded route). Every recorded pre1 row (dev_sel / ai_dev out) whose verdict would newly say 'differs' is listed with
its judges and expected_gate. Variant S: when the question names a sub-index, only that sub-index is compared.
Run: DEXRAG_MVP=3 DEXRAG_ROUTE=rule DEXRAG_TWIN=0 python3 eval/diag_pre1/whatif_pdolabel.py"""
import collections, re, sys
from pathlib import Path
sys.path[:0] = [str(Path(__file__).resolve().parents[2]), str(Path(__file__).parent)]
import series_check, lookup_v3, scope
from extract import qs, judges, outs
from whatif_subindex import named_subs, differs_restricted

PDO = re.compile(r"(?<![A-Za-z])([TR])PDO\s*([1-4])(?!\d)", re.I)
COMM = re.compile(r"communication|通訊參數|cob-?id|transmission\s*type|傳輸類型|inhibit|event\s*timer", re.I)

def pdo_keys(q):
    out = []
    for m in PDO.finditer(q):
        t, n = m[1].upper(), int(m[2]) - 1
        if COMM.search(q):
            out.append(f"{'18' if t == 'T' else '14'}0{n}h")
        else:
            out.append(f"{'1A' if t == 'T' else '16'}0{n}h")
    return list(dict.fromkeys(out))

if __name__ == "__main__":
    c = collections.Counter()
    for i, o in sorted(outs.items()):
        if o.get("set") in ("dev_sel", "ai_dev"):
            continue
        q = qs[i]["question"]
        route = ((o.get("fact") or {}).get("trace") or {}).get("route") or []
        if scope.named(q, route):
            continue
        old = series_check.verdict(q)
        if old and old["differs"]:
            continue  # already asks today
        new = [k for k in pdo_keys(q) if k not in lookup_v3.keys(q) and series_check.compare(k)["same"] is False]
        if not new:
            continue
        subs = named_subs(q)
        s_new = [k for k in new if not subs or differs_restricted(k, subs)]
        lab = tuple(sorted(x["label"] for x in judges.get(i, {}).values()))
        c[f"flip {lab}"] += 1
        c[f"flip(S) {lab}"] += bool(s_new)
        print(f"{i} [{o['set']}] keys {new} subs {sorted(subs)} S-still {s_new} | final {o['reply'].get('status')} | "
              f"expected_gate {qs[i].get('expected_gate')} | judges {lab} | {q[:70]}")
    print(dict(c))
