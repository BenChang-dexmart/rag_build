"""PH-11, offline (counts and ids only): (1) stored kept claims the heading rule would drop, per answers file;
(2) the Lookup-2 rows exact() adds per question, and whether one is on a gold evidence page.
    DEXRAG_MVP=3 python3 eval/ph11_offline.py"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import mvp4  # noqa: E402
import retrieve  # noqa: E402

by = {c["chunk_id"]: c for c in retrieve.load_chunks()}
SETS = [("dev", "eval/mvp3_dev.jsonl", "eval/results/MVP4_dev_run11_answers.jsonl", None),
        ("PH-4", "/data/mvp5-sealed/mvp5_holdout.jsonl", "/data/mvp5-sealed/run6/eval/results/MVP4_sealed_answers.jsonl", None),
        ("PH-7", "/data/mvp6-sealed/mvp6_holdout.jsonl", "/data/mvp6-sealed/run3/eval/results/MVP4_sealed_answers.jsonl", None),
        ("PH-9", "/data/mvp7-sealed/mvp7_holdout.jsonl", "/data/mvp7-sealed/run1/eval/results/MVP4_sealed_answers.jsonl", None)]
ROUTES = {}
for f in [Path("gpu_job/mvp3_out/gemma4-26b-moe.jsonl"), Path("/data/ph10-sealed/run1/gpu_job/mvp3_out/gemma4-26b-moe.jsonl")]:
    for r in map(json.loads, f.read_text("utf-8").splitlines()):
        try:
            v = json.loads(r["text"])
            ROUTES[r["key"].split("|")[1]] = sorted(v["products"]) if v.get("status") == "named" else []
        except (ValueError, KeyError, TypeError, AttributeError):
            ROUTES[r["key"].split("|")[1]] = []
for name, qf, af, _ in SETS:
    qs = {q["id"]: q for q in map(json.loads, Path(qf).read_text("utf-8").splitlines())}
    rows = [json.loads(x) for x in Path(af).read_text("utf-8").splitlines()]
    drop, abst, n_ex, gold_ex, ex_ids = [], [], 0, 0, []
    for r in rows:
        if not r.get("chunk_ids"):
            continue
        ch = [mvp4.passage(c, by) for c in r["chunk_ids"]]
        bad = [cl for cl in r["claims"] if mvp4.check({k: cl[k] for k in ("text", "passage", "quote")}, ch, qs[r["id"]]["question"]) == "quote is a heading"]
        if bad:
            drop.append(r["id"])
            if len(bad) == len(r["claims"]):
                abst.append(r["id"])
        ids = [c for c in r["chunk_ids"] if not c.startswith("L")]
        ex = mvp4.exact(qs[r["id"]]["question"], ROUTES.get(r["id"], []), ids, by)
        if ex:
            n_ex += 1
            ex_ids.append(r["id"])
            gold = {(e["doc_id"], e["page"]) for e in qs[r["id"]].get("evidence") or []}
            gold_ex += any((mvp4.lookup_recs()[x]["doc_id"], mvp4.lookup_recs()[x]["page"]) in gold for x in ex)
    print(f"{name}: heading rule drops claims in {len(drop)} replies {drop}, {len(abst)} become abstain {abst}; "
          f"lookup rows added for {n_ex} questions {ex_ids}, a gold-page row among them for {gold_ex}")
