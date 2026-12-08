"""The 599 development questions (13 sets, as eval/diag_pre1/extract.py) and the pre1 rows (gpu_job/pre1/out/*/matrix.jsonl,
read from the main repository when this tree has no gpu_job/pre1). No sealed file is read."""
import glob
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SETS = {"dev150": "eval/mvp3_dev.jsonl", "ai_dev": "eval/reason1/ai_dev.jsonl", "dev_g3": "eval/graph1/dev_g3.jsonl",
        "dev_g4": "eval/graph1/dev_g4.jsonl", "dev_g5": "eval/graph1/dev_g5.jsonl", "dev_proto": "eval/proto/dev_proto.jsonl",
        "dev_neg": "eval/proto/dev_neg.jsonl", "dev_overlap": "eval/overlap/dev_overlap.jsonl",
        "dev_table": "eval/table/dev_table.jsonl", "dev_sel": "eval/sel/dev_sel.jsonl",
        "dev_sibling": "eval/sibling/dev_sibling.jsonl", "dev_unstated": "eval/unstated/dev_unstated.jsonl",
        "dev_layout": "eval/layout/dev_layout.jsonl"}
PRE1 = next(p for p in (ROOT / "gpu_job" / "pre1", Path("/data/Dexmart/rag/gpu_job/pre1")) if (p / "out").exists())


def load(p):
    return [json.loads(x) for x in open(p, encoding="utf-8") if x.strip()]


def questions() -> list[dict]:
    out = []
    for s, rel in SETS.items():
        out += [{**q, "_set": s} for q in load(ROOT / rel)]
    return out


def pre1_rows() -> dict[str, dict]:
    return {r["id"]: r for p in sorted(glob.glob(str(PRE1 / "out" / "*" / "matrix.jsonl"))) for r in load(p)}


def judges() -> dict[str, dict]:
    out = {}
    for p in sorted(glob.glob(str(PRE1 / "judge*" / "J[12]*.jsonl"))):
        for r in load(p):
            out.setdefault(r["id"], {})[Path(p).name[:2]] = r
    return out
