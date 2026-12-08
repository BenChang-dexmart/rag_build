"""S1 C3 (spec_s1_gate.md, F11) on eval/s1_gate/groups_k234.json (probe.py groups: CPU proxy ranking, bge-m3 + BM25,
no reranker -- an ESTIMATE of the host's passages). A gold family is covered when one of its gold pages (question file
`gold`, doc_id + page) lies in a passage of that family's own group: the family's product group, or for a protocol
manual (canopen, cia402, omx) any group of the protocol search (general or a series chapter of the shared manual).
Only passages actually sent (the character cap applied) count.

  A3a (10): literal rule = >= 2 gold families covered, need >= 9/10.
            The rule cannot hold for a question whose gold lists one family (6 of the 10); reported separately:
            >= min(2, gold families) covered.
  dn-010 / dn-012 / dn-016: every family whose value differs (eval/diag_pre1/whatif_infer.py MINORITY) covered, 3/3.

  python3 eval/s1_gate/c3_coverage.py [groups.json] > eval/s1_gate/c3_coverage.out"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[1]), str(HERE)]
os.environ.setdefault("DEXRAG_MVP", "3")
import qs  # noqa: E402
import retrieve  # noqa: E402
import scope  # noqa: E402

A3A = "dn-022 dn-024 dn-025 dn-026 g5d-019 g5d-020 dp-050 g3d-011 g3d-020 g5d-021".split()
MINORITY = {"dn-010": ["omj1e", "rms1"], "dn-012": ["bvp"], "dn-016": ["oms1", "oms2", "omj1e", "rms1"]}


def covered(q: dict, row: dict, k: int) -> dict[str, bool]:
    fam = {d: (f or "").casefold() for d, f in retrieve.doc_products().items()}
    gold: dict[str, set] = {}
    for g in q.get("gold") or []:
        gold.setdefault(fam.get(g["doc_id"], ""), set()).add((g["doc_id"], g["page"]))
    sent = [p for p in row["k"][str(k)]["passages"] if p["sent"]]
    out = {}
    for f, pages in gold.items():
        own = (lambda p: p["group"] not in {x.upper() for x in fam.values() if x not in scope.PROTOCOL_FAMILIES}
               ) if f in scope.PROTOCOL_FAMILIES else (lambda p, f=f: p["group"] == f.upper())
        out[f] = any(own(p) and (p["doc_id"], pg) in pages for p in sent for pg in p["pages"])
    return out


def main(path: Path) -> None:
    rows = {r["id"]: r for r in json.loads(path.read_text("utf-8"))}
    questions = {q["id"]: q for q in qs.questions()}
    for k in sorted({int(x) for r in rows.values() for x in r["k"]}):
        print(f"## k = {k}")
        lit = rel = 0
        for i in A3A:
            c = covered(questions[i], rows[i], k)
            n = sum(c.values())
            lit += n >= 2
            rel += n >= min(2, len(c))
            print(f"  {i}: gold families {len(c)}, covered {n} {sorted(f for f, v in c.items() if v)}"
                  f" missing {sorted(f for f, v in c.items() if not v)}")
        print(f"  A3a literal (>= 2 families): {lit}/10 {'PASS' if lit >= 9 else 'FAIL'}")
        print(f"  A3a >= min(2, gold families): {rel}/10 {'PASS' if rel >= 9 else 'FAIL'}")
        ok = 0
        for i, fams in MINORITY.items():
            c = covered(questions[i], rows[i], k)
            hit = all(c.get(f) for f in fams)
            ok += hit
            print(f"  {i}: differing families {fams} covered {[f for f in fams if c.get(f)]}")
        print(f"  dn-010/012/016: {ok}/3 {'PASS' if ok == 3 else 'FAIL'}")
        sizes = sorted(r["k"][str(k)]["block_chars_capped"] for r in rows.values())
        req = sorted(r["k"][str(k)]["request_chars"] for r in rows.values())
        cut = sum(len(r["k"][str(k)]["dropped_by_cap"]) > 0 for r in rows.values())
        print(f"  passage blocks sent (chars) min {sizes[0]} median {sizes[len(sizes) // 2]} max {sizes[-1]};"
              f" request max {req[-1]}; questions cut by the cap {cut}/{len(rows)}")


if __name__ == "__main__":
    main(Path(sys.argv[1]) if sys.argv[1:] else HERE / "groups_k234.json")
