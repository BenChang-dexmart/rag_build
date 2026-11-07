#!/usr/bin/env python3
"""Decision 22.7: the corpus_v3 MVP index on the GPU host (T48: bge-m3 + m3-colbert, mxbai-rr-large, gemma product ID).

Laptop:  DEXRAG_MVP=3 python3 mvp3_gpu.py pack       index_mvp3/ chunks (built locally) + dev questions -> gpu_job/mvp3_job.tgz
Host:    bash gpu_mvp3.sh <deadline>                  (runs embed.py, then `mvp3_gpu.py rerank`, then llm1_host.py requests)
Laptop:  DEXRAG_MVP=3 python3 mvp3_gpu.py merge       unpack gpu_job/mvp3_result.tgz into index_mvp3/ and gpu_job/mvp3_out/
Laptop:  DEXRAG_MVP=3 python3 mvp3_gpu.py eval        T48 on the dev questions -> eval/results/MVP3_T48_dev.json

Only eval/mvp3_dev.jsonl question texts travel; the sealed half lives outside the repository and is never packed.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import tarfile
import time
from pathlib import Path

if os.environ.get("DEXRAG_MVP") != "3":
    sys.exit("run with DEXRAG_MVP=3")
ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import retrieve  # noqa: E402

JOB = ROOT / "gpu_job"
TGZ, RESULT = JOB / "mvp3_job.tgz", JOB / "mvp3_result.tgz"
ID_REQ, LLM_OUT = JOB / "mvp3_id_requests.jsonl", JOB / "mvp3_out"
RR, N, ID_MODEL = "mxbai-rr-large", 50, "gemma4-26b-moe"  # T48 verdict (eval/results/GPU1_freeze.json): rr-50
LANES = ("bge-m3", "m3-colbert")
GPU_STORE = retrieve.INDEX / "gpu"
PROMPT = ROOT / "llm1_prompts" / "mvp3" / "id_system.txt"
CODE = ["*.py", "eval/*.py", "eval/reason1/*.py", "gpu_boot.sh", "gpu_mvp3.sh", "gpu_mvp4.sh", "gpu_mvp4_sealed.sh", "gpu_hw1.sh", "gpu_demo.sh", "gpu_fact2.sh", "gpu_reason1.sh", "demo/*.py", "demo/*.sh", "demo/static/*.html", "demo/questions.json", "mvp4_prompts/*.txt", "requirements-gpu.txt", "requirements-llm.txt", "terminology.json",
        "short_refs.json", "product_registry.json", "corpus.json", "eval/results/GPU1_freeze.json"]
DATA = ["corpus_v3/corpus.json", "corpus_v3/product_registry.json", "corpus_v3/docs.json", "corpus_v3/*.md.figs.json",
        "corpus_v3/figs/*/*.png", "index_mvp3/chunks.jsonl", "index_mvp3/blocks.jsonl", "index_mvp3/report.json",
        "index_mvp3/embeddings/bge-m3/meta.json", "eval/mvp3_dev.jsonl", "gpu_job/mvp3_id_requests.jsonl",
        "eval/results/MVP4_dev_run12_answers.jsonl", "eval/results/MVP4_dev_hw1_answers.jsonl",
        "gpu_job/mvp4_out_run12/qwen3.6-27b.jsonl",
        "index/lookup_v3.jsonl", "index/spec_v3.jsonl", "index/graph1.jsonl", "index/cases.jsonl", "eval/reason1/cases_seed.jsonl",
        "eval/reason1/sheet_dev.jsonl", "eval/reason1/ai_dev.jsonl", "corpus_v3/src/*.md",
        "gpu_job/mvp4_requests_run12.jsonl"]  # PH-11 lookup rows and the claim check need these on the host  # DEMO-1 parity (dev only)
SEALED_RX = re.compile(r"holdout|sealed|mvp_dev\.jsonl|benchmark_v|dev_v5")


def fact2_names() -> list[str]:
    """C1 manifest: fact path assets only; no reasoning question files are opened."""
    skip = {"index/graph1.jsonl", "index/cases.jsonl", "gpu_reason1.sh", "gpu_job/mvp3_id_requests.jsonl",
            "eval/results/MVP4_dev_run12_answers.jsonl", "eval/results/MVP4_dev_hw1_answers.jsonl",
            "gpu_job/mvp4_out_run12/qwen3.6-27b.jsonl", "gpu_job/mvp4_requests_run12.jsonl"}
    patterns = [g for g in CODE + DATA + ["corpus_v3/ai_rulings.json"]
                if not (g.startswith("eval/reason1/") or g in skip)]
    names = sorted({str(p.relative_to(ROOT)) for g in patterns for p in ROOT.glob(g)})
    if bad := [n for n in names if n.endswith((".json", ".jsonl")) and SEALED_RX.search(n)]:
        sys.exit(f"REFUSED: sealed / old question files in the job: {bad[:5]}")
    return names


def pack_fact2(out: Path | None, hw1: Path, f2: Path, list_only: bool = False) -> None:
    """Explicit sealed additions, as mvp4.pack_sealed; listing never reads sealed inputs.

    Only the operator runs the real pack. The archive stays outside the repository and
    dereferences this worktree's per-file links so it is self-contained on the host.
    """
    import io
    names = fact2_names()
    extra = {"sealed/questions.jsonl": hw1, "sealed/mvp8_questions.jsonl": f2,
             "baseline/dev_hw1_int4_answers.jsonl": ROOT / "gpu_job/fact2_recheck/dev_hw1_int4_source.jsonl"}
    if list_only:
        for n in names + list(extra):
            print(n)
        print(f"fact2 pack listing: {len(names) + len(extra)} files; sealed inputs not opened")
        return
    if out is None or out.resolve().is_relative_to(ROOT.resolve()):
        sys.exit("REFUSED: --out must be outside the repository")
    # Validate counts without exposing ids or texts. Never silently accept the wrong set.
    sizes = []
    for p, count in ((hw1, 206), (f2, None)):
        qs = [json.loads(x) for x in p.read_text("utf-8").splitlines() if x.strip()]
        if (count is not None and len(qs) != count or count is None and len(qs) < 200
                or len({q["id"] for q in qs}) != len(qs)):
            sys.exit("REFUSED: invalid C1 question counts / duplicate ids")
        sizes.append(len(qs))
    with out.open("xb") as stream:
        out.chmod(0o600)
        with tarfile.open(fileobj=stream, mode="w:gz", dereference=True) as t:
            for n in names:
                t.add(ROOT / n, arcname=n)
            for n, p in extra.items():
                b = p.read_bytes()
                ti = tarfile.TarInfo(n)
                ti.size, ti.mode = len(b), 0o600
                t.addfile(ti, io.BytesIO(b))
    print(f"fact2 packed: {len(names) + len(extra)} files; hw1={sizes[0]}; F2={sizes[1]}")


def dev() -> list[dict]:
    return [json.loads(x) for x in retrieve.MVP_DEV.read_text("utf-8").splitlines() if x.strip()]


def id_schema() -> dict:
    ids = sorted(json.loads(retrieve.REGISTRY.read_text("utf-8"))["products"])
    return {"type": "object", "additionalProperties": False, "required": ["status", "products"],
            "properties": {"status": {"type": "string", "enum": ["named", "none", "unsure"]},
                           "products": {"type": "array", "maxItems": 3, "items": {"type": "string", "enum": ids}}}}


def id_messages(question: str) -> list[dict]:
    reg = json.loads(retrieve.REGISTRY.read_text("utf-8"))["products"]
    products = "\n".join(f"- {p}: {', '.join(v['aliases'])}" for p, v in sorted(reg.items()))
    return [{"role": "system", "content": PROMPT.read_text("utf-8").replace("{{PRODUCTS}}", products)},
            {"role": "user", "content": question}]


def id_requests() -> int:
    rows = [{"key": f"{ID_MODEL}|{q['id']}|id", "model": ID_MODEL, "messages": id_messages(q["question"]),
             "schema": id_schema(), "max_tokens": 96} for q in dev()]
    ID_REQ.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), "utf-8")
    return len(rows)


def pack_check(names: list[str]) -> None:
    """Refuse a job with a sealed or old question file, or a question text that is not an mvp3 dev question."""
    bad = [n for n in names if n.endswith((".json", ".jsonl")) and SEALED_RX.search(n)]  # data files; code names may say "sealed"
    if bad:
        sys.exit(f"REFUSED: sealed / old question files in the job: {bad[:5]}")
    allowed = {q["question"] for q in dev()}
    sent = {m["content"] for r in map(json.loads, ID_REQ.read_text("utf-8").splitlines()) for m in r["messages"] if m["role"] == "user"}
    if not sent <= allowed:
        sys.exit("REFUSED: an ID request holds a text that is not an mvp3 dev question")


def pack() -> None:
    import embed
    chunks = retrieve.load_chunks()
    meta = retrieve.EMBEDDINGS / "bge-m3" / "meta.json"  # pinned revision, as mvp_index.build (no hub call on the host)
    meta.parent.mkdir(parents=True, exist_ok=True)
    meta.write_text(json.dumps({"revision": embed.M3["revision"], "license": "mit"}) + "\n", "utf-8")
    print("chunks:", len(chunks), "dev questions:", len(dev()), "id requests:", id_requests())
    names = sorted({str(p.relative_to(ROOT)) for g in CODE + DATA for p in ROOT.glob(g)})
    pack_check(names)
    with tarfile.open(TGZ, "w:gz") as t:
        for n in names:
            t.add(ROOT / n, arcname=n)
    print(TGZ.name, len(names), "files,", round(TGZ.stat().st_size / 2**20, 1), "MB")
    print(subprocess.run(["sha256sum", str(TGZ)], capture_output=True, text=True).stdout.strip())


def gemma_routes() -> dict[str, list[str]]:
    """Question id -> products from the gemma ID outputs ([] when none / unsure / unparsable / missing)."""
    f = LLM_OUT / f"{ID_MODEL}.jsonl"
    out = {}
    for r in (map(json.loads, f.read_text("utf-8").splitlines()) if f.exists() else ()):
        try:
            v = json.loads(r["text"])
            out[r["key"].split("|")[1]] = sorted(v["products"]) if v.get("status") == "named" else []
        except (ValueError, KeyError, TypeError, AttributeError):
            out[r["key"].split("|")[1]] = []
    return out


def candidates(chunks: list[dict]) -> list[tuple[str, list[dict]]]:
    """Per dev question, the T48 first stage top N under the rule route and under the gemma route (union): the T48
    path filters by gemma's products, so both candidate lists need mxbai scores."""
    sw = retrieve.DEFAULT
    inner = [retrieve.BM25(chunks, analyzer=retrieve.Analyzer(sw)),
             retrieve.Dense(chunks, retrieve.load_vectors("bge-m3"), prefix=True, switches=sw),
             retrieve.Scored(chunks, retrieve.load_scores("m3-colbert", chunks), sw)]
    forced: list = [None]
    for lane in inner:
        orig = lane.analyzer.route
        lane.analyzer.route = lambda text, orig=orig: list(forced[0]) if forced[0] is not None else orig(text)
    fused = retrieve.Fused(*inner)
    gem = gemma_routes()
    print(f"mvp3 rerank: gemma routes for {len(gem)} of {len(dev())} questions", flush=True)
    out = []
    for q in dev():
        seen = {}
        for route in (None, gem.get(q["id"])):
            if route is None and seen:
                continue
            forced[0] = route
            for _, c in fused.search(q["question"], N):
                seen.setdefault(c["chunk_id"], c)
        forced[0] = None
        out.append((q["question"], list(seen.values())))
    return out


def rerank(deadline: float) -> dict:
    """Host: the T48 first stage (bm25 + bge-m3 + m3-colbert, RRF) top N per dev question, every pair scored by mxbai."""
    import embed
    import gpu
    chunks = retrieve.load_chunks()
    pairs = [(q, retrieve.prefix_text(c, c["text"])) for q, cs in candidates(chunks) for c in cs]
    d = gpu.gpu_dir(RR, root=GPU_STORE)
    have = gpu.load_gpu_scores(RR, chunks, d=d)
    todo = sorted({embed.pair_key(*p): p for p in pairs if embed.pair_key(*p) not in have}.items(), key=lambda kv: len(kv[1][1]))
    print(f"mvp3 rerank: {len(todo)} of {len(set(pairs))} pairs to score", flush=True)
    if todo:
        gpu.save_meta(d, gpu.store_meta(d, gpu.rr_gpu_settings(RR), chunks) | {"license": embed.CAUSAL[RR]["license"]})
        sc = gpu.scorer(RR, "cuda")
        smoke = gpu.smoke(sc)
        print("mvp3 rerank smoke:", smoke, flush=True)
        if not smoke["ok"]:
            sys.exit("mvp3 rerank: smoke check failed, nothing scored")
        step = gpu.RR_GPU_BATCH * 8
        for s in range(0, len(todo), step):
            if time.time() > deadline:
                break
            part = todo[s:s + step]
            gpu.gpu_append(d, [(k, *v) for (k, _), v in zip(part, sc([p for _, p in part]))])
            print(f"mvp3 rerank: {s + len(part)}/{len(todo)}", flush=True)
    done = len(set(gpu.load_gpu_scores(RR, chunks, d=d)) & {embed.pair_key(*p) for p in pairs})
    out = {"pairs": len(set(pairs)), "scored": done, "status": "run" if done == len(set(pairs)) else "not run: stopped (deadline)"}
    print("mvp3 rerank:", out, flush=True)
    return out


def t48_lanes(chunks: list[dict]) -> tuple[list, object, object]:
    """The T48 path from stored scores: (forced, first stage, reranked). Set forced[0] to a product list to override the
    route of every lane (None = the rule route); reset it after each question."""
    import gpu
    sw = retrieve.DEFAULT
    inner = [retrieve.BM25(chunks, analyzer=retrieve.Analyzer(sw)),
             retrieve.Dense(chunks, retrieve.load_vectors("bge-m3"), prefix=True, switches=sw),
             retrieve.Scored(chunks, retrieve.load_scores("m3-colbert", chunks), sw)]
    forced: list = [None]
    for lane in inner:
        orig = lane.analyzer.route
        lane.analyzer.route = lambda text, orig=orig: list(forced[0]) if forced[0] is not None else orig(text)
    fused = retrieve.Fused(*inner)
    store = gpu.load_gpu_scores(RR, chunks, d=gpu.gpu_dir(RR, root=GPU_STORE))
    return forced, fused, retrieve.Reranked(fused, retrieve.stored_scorer(store), "rr", N)


def evaluate() -> dict:
    """Laptop, after merge: the T48 path on the dev PASS questions (gemma route -> bm25 + bge-m3 + m3-colbert RRF top 50
    -> mxbai rr), against the same first stage without rerank and the rule route. Writes eval/results/MVP3_T48_dev.json."""
    import mvp_index
    chunks = retrieve.load_chunks()
    forced, fused, t48 = t48_lanes(chunks)
    rule = retrieve.Analyzer(retrieve.DEFAULT)
    gem = gemma_routes()
    if missing := [q["id"] for q in dev() if q["id"] not in gem]:
        sys.exit(f"mvp3 eval: no gemma output for {len(missing)} dev questions (e.g. {missing[:3]}); host product ID failed")
    rows, route_ok = [], {"gemma": 0, "rule": 0}
    for q in dev():
        want = [q["product"]] if q["product"] else []
        g = gem[q["id"]]
        route_ok["gemma"] += g == want
        route_ok["rule"] += rule.route(q["question"]) == want
        if q["expected_gate"] != "PASS":
            continue
        r = {"id": q["id"], "lang": q["lang"], "category": q["category"], "gemma_route_ok": g == want}
        for name, lane, route in (("first_stage_rule", fused, None), ("first_stage_gemma", fused, g), ("t48", t48, g)):
            forced[0] = route
            found = [c for _, c in lane.search(q["question"], N)]
            per = [mvp_index.first_rank(found, e) for e in q["evidence"]]
            r[name] = min((x for x in per if x), default=None)
        forced[0] = None
        rows.append(r)
    lanes = ("first_stage_rule", "first_stage_gemma", "t48")
    at = lambda rs, lane, k: sum(1 for r in rs if r[lane] is not None and r[lane] <= k)
    table = lambda rs: {lane: {f"@{k}": f"{at(rs, lane, k)}/{len(rs)}" for k in (1, 3, 6, 50)} for lane in lanes}
    out = {"_comment": "decision 22.7 T48 on eval/mvp3_dev.jsonl PASS questions; hit = an evidence item in the top k "
                       "(mvp_index.matches). Routing over all dev questions (CLARIFY wants no product).",
           "chunks": len(chunks), "routing": {k: f"{v}/{len(dev())}" for k, v in route_ok.items()},
           "overall": table(rows), "by_lang": {l: table([r for r in rows if r["lang"] == l]) for l in ("zh", "en")},
           "by_category": {c: table([r for r in rows if r["category"] == c]) for c in ("value", "meaning", "setup")},
           "t48_miss_at6": [r["id"] for r in rows if r["t48"] is None or r["t48"] > 6], "rows": rows}
    path = ROOT / "eval" / "results" / "MVP3_T48_dev.json"
    path.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", "utf-8")
    print(json.dumps({k: out[k] for k in ("routing", "overall", "by_lang")}, ensure_ascii=False, indent=1))
    return out


def merge() -> None:
    """Laptop: the host's embeddings, rerank store and gemma outputs into index_mvp3/ and gpu_job/mvp3_out/."""
    with tarfile.open(RESULT) as t:
        names = t.getnames()
        bad = [n for n in names if not re.match(r"(index_mvp3/(embeddings|gpu)|gpu_job/(mvp3_out|out))(/|$)", n) or ".." in n]
        if bad:
            sys.exit(f"REFUSED: unexpected paths in the result: {bad[:5]}")
        t.extractall(ROOT, filter="data")
    print("merged", len(names), "entries")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=("pack", "pack-fact2", "rerank", "merge", "eval"))
    ap.add_argument("--list", action="store_true", help="pack-fact2: manifest only, no sealed reads")
    ap.add_argument("--out", type=Path, help="pack-fact2: new archive outside the repository")
    ap.add_argument("--hw1", type=Path, default=Path("/data/hw1-sealed/hw1_holdout.jsonl"))
    ap.add_argument("--f2", type=Path, default=Path("/data/mvp8-sealed/mvp8_holdout.jsonl"))
    ap.add_argument("--deadline", help="rerank: stop time, e.g. 2026-11-02T21:30+08:00")
    a = ap.parse_args()
    if a.cmd == "pack":
        pack()
    elif a.cmd == "pack-fact2":
        pack_fact2(a.out, a.hw1, a.f2, a.list)
    elif a.cmd == "rerank":
        from datetime import datetime
        st = rerank(datetime.fromisoformat(a.deadline).timestamp() if a.deadline else float("inf"))
        return 0 if st["status"] == "run" else 1
    elif a.cmd == "eval":
        evaluate()
    else:
        merge()
    return 0


if __name__ == "__main__":
    sys.exit(main())
