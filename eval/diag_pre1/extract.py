"""Collect, for the pre1 diagnosis rows, question + gold + pre1 reply/trace + both judges. Writes rows.json."""
import json, glob, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
SETS = {"dev150": "eval/mvp3_dev.jsonl", "ai_dev": "eval/reason1/ai_dev.jsonl", "dev_g3": "eval/graph1/dev_g3.jsonl",
        "dev_g4": "eval/graph1/dev_g4.jsonl", "dev_g5": "eval/graph1/dev_g5.jsonl", "dev_proto": "eval/proto/dev_proto.jsonl",
        "dev_neg": "eval/proto/dev_neg.jsonl", "dev_overlap": "eval/overlap/dev_overlap.jsonl",
        "dev_table": "eval/table/dev_table.jsonl", "dev_sel": "eval/sel/dev_sel.jsonl",
        "dev_sibling": "eval/sibling/dev_sibling.jsonl", "dev_unstated": "eval/unstated/dev_unstated.jsonl",
        "dev_layout": "eval/layout/dev_layout.jsonl"}
A = "dn-022 dn-023 dn-024 dn-025 dn-026 dn-028 dn-029 dn-033 dn-034 dn-035 dn-037 dp-042 dp-050 dp-069 dp-070 dp-071 dp-073 g3d-011 g3d-020 g4d-026 g5d-019 g5d-020 g5d-021".split()
B = "mvp3-031 mvp3-098 g3d-022 dn-008 dn-015 dp-026 dp-062 dl-003 dl-007".split()
C = "dn-009 do-018 dp-063 dp-072 dt-008 du-017 ds2-001 dl-012 dp-025".split()
CLS = {**{i: "A" for i in A}, **{i: "B" for i in B}, **{i: "C" for i in C}}

def load(p):
    return [json.loads(l) for l in open(p, encoding="utf-8") if l.strip()]

qs, outs, judges = {}, {}, {}
for s, rel in SETS.items():
    for q in load(ROOT / rel):
        qs[q["id"]] = {**q, "_set": s}
for p in glob.glob(str(ROOT / "gpu_job/pre1/out/*/matrix.jsonl")):
    for r in load(p):
        outs[r["id"]] = r
for p in sorted(glob.glob(str(ROOT / "gpu_job/pre1/judge*/J[12]*.jsonl"))):
    j = Path(p).name[:2]
    for r in load(p):
        judges.setdefault(r["id"], {})[j] = r

def all_judges():
    return judges

if __name__ == "__main__":
    res = {}
    for i, c in CLS.items():
        o = outs.get(i, {})
        rep = o.get("reply", {})
        res[i] = {"class": c, "set": qs.get(i, {}).get("_set"), "q": qs.get(i), "status": rep.get("status"),
                  "reply": rep.get("reply"), "claims": rep.get("claims"), "trace": rep.get("trace"),
                  "flow": rep.get("flow"), "state": rep.get("state"),
                  "fact": {k: (o.get("fact") or {}).get(k) for k in ("status", "reply", "trace")},
                  "judges": judges.get(i)}
        if not o:
            print("missing out", i, file=sys.stderr)
        if i not in judges or len(judges[i]) < 2:
            print("missing judges", i, judges.get(i, {}).keys(), file=sys.stderr)
    (Path(__file__).parent / "rows.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), "utf-8")
    print(len(res))
