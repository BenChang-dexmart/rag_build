"""What-if over every recorded pre1 row that went through infer_scope (fact trace has 'searched'):
  (1) protocol-majority: when >= 3 of the top 5 are one protocol manual (or canopen+cia402 together), the protocol
      branch is taken before the product_off / multi_product branch. Lists every gate that would change, with judges.
  (2) diversity proxy for a cross-family 'same value' rule: number of distinct product families in the top 10
      searched passages, for the A-class rows (answer same everywhere) and the clarify_ok rows of the same gates. A
      consensus rule can only see a difference between families that were retrieved; a clarify_ok row whose top 10
      holds one family only would be answered from that family.
Run: DEXRAG_MVP=3 DEXRAG_ROUTE=rule DEXRAG_TWIN=0 python3 eval/diag_pre1/whatif_infer.py"""
import collections, os, sys
from pathlib import Path
sys.path[:0] = [str(Path(__file__).resolve().parents[2]), str(Path(__file__).parent)]
import retrieve, reason, infer_scope
from extract import outs, qs, judges
from gate_repro import chunk_doc, repro

def alt(searched, cd):
    mapping = retrieve.doc_products()
    top = [(mapping.get(cd.get(c)) or "").casefold() for c in searched[:5]]
    merged = sum(top.count(f) for f in infer_scope.MERGED)
    single = max((top.count(f) for f in infer_scope.PROTOCOL), default=0)
    if merged >= 3 or single >= 3:
        return "protocol"
    return repro(searched, cd)[0]

if __name__ == "__main__":
    cd = chunk_doc()
    mapping = retrieve.doc_products()
    print("(1) protocol-majority gate changes")
    for i, o in sorted(outs.items()):
        if o.get("set") in ("dev_sel", "ai_dev"):
            continue
        s = ((o.get("fact") or {}).get("trace") or {}).get("searched")
        if not s:
            continue
        a, b = repro(s, cd)[0], alt(s, cd)
        if a != b:
            lab = tuple(sorted(x["label"] for x in judges.get(i, {}).values()))
            print(f"  {i} [{o['set']}] {a} -> {b} | final {o['reply'].get('status')} | expected_gate {qs[i].get('expected_gate')} | judges {lab}")
    print("(2) distinct product families in top 10 searched")
    groups = collections.defaultdict(list)
    for i, o in sorted(outs.items()):
        ft = ((o.get("fact") or {}).get("trace") or {})
        if ft.get("gate") not in ("product_off", "multi_product", "weak_evidence") or o.get("set") in ("dev_sel", "ai_dev"):
            continue
        fams = {(mapping.get(cd.get(c)) or "") for c in ft["searched"][:10]} - {"canopen", "cia402", "omx", ""}
        lab = tuple(sorted(x["label"] for x in judges.get(i, {}).values()))
        groups[lab].append((i, len(fams), sorted(fams)))
    for lab, xs in groups.items():
        print(" ", lab, [(i, n) for i, n, _ in xs])
        one = [(i, f) for i, n, f in xs if n <= 1]
        if one:
            print("    one family only:", one)


# (3) dev_neg clarify_ok rows of these gates: the family whose value differs from the others (from the question file's
# expected text, read by hand) and whether it is in the recorded top 10. Absent -> a consensus rule over the retrieved
# passages sees one value only and would answer.
MINORITY = {"dn-010": ["omj1e", "rms1"], "dn-011": ["omj1e", "rms1"], "dn-012": ["bvp"], "dn-013": None,
            "dn-014": ["lc1", "ev", "afs"], "dn-016": ["oms1", "oms2", "omj1e", "rms1"]}

def minority():
    cd = chunk_doc()
    mapping = retrieve.doc_products()
    print("(3) minority family in recorded top 10")
    for i, fams in MINORITY.items():
        top = [(mapping.get(cd.get(c)) or "") for c in outs[i]["fact"]["trace"]["searched"][:10]]
        print(f"  {i}: top10 families {sorted(set(top))} | minority {fams} present {[f for f in (fams or []) if f in top]}")


if __name__ == "__main__" and "--minority" in sys.argv:
    minority()
