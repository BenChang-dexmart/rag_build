"""PM 2026-12-08 family merge: on eval/s1_gate/groups_k234.json (k=2, passages sent), the item-2 questions where a
shared-manual series chapter and the product manual of the same family are both sent -- the only rows where counting
groups by family (infer_scope.s1_group) can change the decision (two groups -> one). Which decision each row gets
needs the model; this lists where the merge can act. Series chapters with no single family stay their own group.

  DEXRAG_MVP=3 python3 eval/s1_gate/family_merge.py > eval/s1_gate/family_merge.out"""
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[1]), str(HERE)]
os.environ.setdefault("DEXRAG_MVP", "3")
import qs  # noqa: E402
import scope  # noqa: E402

fam_of = {name: sorted(f) for name, _, f in scope._chapters()}
print("series -> family:", {n: (f[0] if len(f) == 1 else "own group (unmapped)") for n, f in fam_of.items()})
rows = json.loads((HERE / "groups_k234.json").read_text("utf-8"))
hit = []
for r in rows:
    sent = {p["group"] for p in r["k"]["2"]["passages"] if p["sent"]}
    both = [n for n, f in fam_of.items() if len(f) == 1 and f"{n} 系列（CANopen 手冊）" in sent and f[0].upper() in sent]
    before = len(sent)
    after = len({(fam_of[g.split(" ")[0]][0].upper() if g.endswith("系列（CANopen 手冊）") and len(fam_of.get(g.split(" ")[0], [])) == 1 else g)
                 for g in sent})
    if both:
        hit.append(r["id"])
    print(f"{r['id']}: groups sent {before} -> {after}; series+own manual both sent {both}")
print(f"\nrows where the merge can change the decision: {len(hit)}/{len(rows)} {hit}")
