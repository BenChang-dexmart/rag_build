"""PH-10 item 4, offline: gold evidence text inside the k10 context before vs after sibling widening (counts only)."""
import json, sys
sys.argv = ["x"]
import mvp4, mvp_index, retrieve
by = {c["chunk_id"]: c for c in retrieve.load_chunks()}
def ev(qf, af):
    qs = {json.loads(l)["id"]: json.loads(l) for l in open(qf)}
    n = before = after = gained = widened = 0; added_chars = []
    for r in map(json.loads, open(af)):
        if r.get("k") != 10 or r.get("model") != "qwen3.6-27b" or not r.get("chunk_ids"): continue
        q = qs[r["id"]]
        if q.get("expected_gate", "PASS") != "PASS": continue
        ids = [c.split("+")[0] for c in r["chunk_ids"]]
        w = mvp4.widen(ids, by)
        gold = [mvp_index.ws(e["text"]) for e in q.get("evidence") or [] if e.get("text")]
        if not gold: continue
        t0 = mvp_index.ws(" ".join(by[c]["text"] for c in ids))
        t1 = mvp_index.ws(" ".join(mvp4.passage(c, by)["text"] for c in w))
        n += 1; b = any(g[:60] in t0 for g in gold); a = any(g[:60] in t1 for g in gold)
        before += b; after += a; gained += a and not b
        widened += sum("+" in c for c in w); added_chars.append(len(t1) - len(t0))
    print(af.split("/")[-4] if "sealed" in af else "dev", f"PASS {n}: gold text in context {before} -> {after} (+{gained}); widened passages {widened}; added chars mean {sum(added_chars)/max(n,1):.0f} max {max(added_chars or [0])}")
for qf, af in [("eval/mvp3_dev.jsonl", "eval/results/MVP4_dev_run8_answers.jsonl"),
               ("/data/mvp3-sealed/mvp3_holdout.jsonl", "/data/mvp3-sealed/run7/eval/results/MVP4_sealed_answers.jsonl"),
               ("/data/mvp5-sealed/mvp5_holdout.jsonl", "/data/mvp5-sealed/run5/eval/results/MVP4_sealed_answers.jsonl"),
               ("/data/mvp6-sealed/mvp6_holdout.jsonl", "/data/mvp6-sealed/run2/eval/results/MVP4_sealed_answers.jsonl")]:
    ev(qf, af)
