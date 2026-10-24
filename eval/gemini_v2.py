"""Gemini reference line on the v2 benchmark (operator 2026-10-24, S9 decision 11 amended): reference only,
never a selection candidate. Holdout: overall aggregates only. Run: python3 eval/gemini_v2.py"""
import json, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "eval"))
import retrieve as R
import benchmark

chunks = R.load_chunks()
sets = {"dev": benchmark.load_jsonl(benchmark.BENCH_V2), "holdout": benchmark.load_jsonl(benchmark.HOLDOUT_V2)}
res = {}
for base in ("S7-adopted", "B2-adopted"):
    for m in ("gemini", *R.S9_LOCAL):
        vec = R.load_vectors(m)
        lane = R.Dense(chunks, vec, prefix=True)  # dense alone: S7-adopted routing, as in BV2
        fl = R.Dense(chunks, vec, prefix=True, switches=R.CONFIGS[base])  # fused: routes like its BM25 lane
        for name, ix in ((f"{m}:prefix", lane), (f"bm25({base})+{m}", R.Fused(R.BM25(chunks, analyzer=R.Analyzer(R.CONFIGS[base])), fl))):
            if name in res:
                continue
            r = R._run_ix(ix, sets)
            res[name] = {s: {k: r[s]["overall"][k] for k in ("EvidenceMRR", "MRR")} for s in sets}
out = {"note": "reference only; Gemini is not a candidate (S9 decision 11 amended 2026-10-24)", "configs": res}
p = ROOT / "eval" / "results" / "gemini_v2.json"
p.write_text(json.dumps(out, ensure_ascii=False, sort_keys=True, indent=1) + "\n", "utf-8")
for k, v in sorted(res.items()):
    print(f"{k:28s} dev {v['dev']['EvidenceMRR']:.4f}/{v['dev']['MRR']:.4f}  holdout {v['holdout']['EvidenceMRR']:.4f}/{v['holdout']['MRR']:.4f}")
