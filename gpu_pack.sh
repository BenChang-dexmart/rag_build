#!/usr/bin/env bash
# GPU-1: pack a session job for the host (code, chunks, inputs). ./gpu_pack.sh [s1|s2|s3|s4|s5a|s5b|llm1-id|llm1-ans|llm1-lat|llm1-v6-id|llm1-v6-ans]  (default s1)
# LLM-1: dev question texts only (llm1_host.py pack-check: v2 dev, en dev, eval/dev_v5.jsonl; no holdout file or text).
# C1: ./gpu_pack.sh fact2 --list (no sealed reads), or fact2 --out <private archive> [--hw1 FILE --f2 FILE].
# llm1-v6-*: only after both LLM1_freeze.json parts are committed; exactly the holdout_v6 texts of the picked model's job.
# No holdout_v4 before the freeze: question texts travel only in gpu_job/queries.json, written by gpu.py --s2-inputs
# from embed.queries(), which adds holdout_v4 only once eval/results/GPU1_freeze.json exists.
set -euo pipefail
cd "$(dirname "$0")"
S=${1:-s1}
if [ "$S" = fact4 ]; then
  shift
  exec bash gpu_fact4.sh --pack "$@"
fi
if [ "$S" = fact2 ]; then
  shift
  exec env DEXRAG_MVP=3 python3 mvp3_gpu.py pack-fact2 "$@"
fi
BASE=(*.py eval/*.py corpus.json product_registry.json terminology.json requirements-gpu.txt archive/GPU-1/gpu_boot.sh
  index/chunks.jsonl index/blocks.jsonl index/report.json index/rerank/gte-rr/meta.json index/rerank/gte-rr/ov/ir_sha256.json
  index/rerank/gte-rr/code reviews/2026-10-25-Rerank-code-review.md)
case "$S" in
  s1) [ -f gpu_job/anchor_ref.json ] || { echo "run: python gpu.py --anchor-ref"; exit 1; }
      EXTRA=(archive/GPU-1/gpu_s1.sh index/embeddings/granite/meta.json index/embeddings/bge-m3/meta.json gpu_job/anchor_ref.json) ;;
  s2) for f in gpu_job/queries.json gpu_job/timing.json; do [ -f "$f" ] || { echo "run: python gpu.py --s2-inputs"; exit 1; }; done
      EXTRA=(archive/GPU-1/gpu_s2.sh index/embeddings/*/meta.json gpu_job/queries.json gpu_job/timing.json) ;;
  s3) for f in gpu_job/queries.json gpu_job/pairs.json gpu_job/out/s2.json; do [ -f "$f" ] || { echo "missing $f (S2 result, then python gpu.py --pairs)"; exit 1; }; done
      EXTRA=(archive/GPU-1/gpu_s3.sh index/embeddings/*/meta.json gpu_job/queries.json gpu_job/pairs.json gpu_job/out/s2.json)
      [ -f gpu_job/pairs_extra.json ] && EXTRA+=(gpu_job/pairs_extra.json) ;;
  s4) for f in gpu_job/queries.json gpu_job/timing.json gpu_job/s4_queries.json gpu_job/s4_pairs.json gpu_job/out/s2.json; do [ -f "$f" ] || { echo "missing $f (python gpu.py --s4-pairs)"; exit 1; }; done
      EXTRA=(archive/GPU-1/gpu_s4.sh index/embeddings/*/meta.json gpu_job/queries.json gpu_job/timing.json gpu_job/s4_queries.json gpu_job/s4_pairs.json gpu_job/out/s2.json) ;;
  s5a) for f in gpu_job/s5a_queries.json gpu_job/s5a_pairs.json gpu_job/out/s2.json; do [ -f "$f" ] || { echo "missing $f (python gpu.py --s5a-pairs)"; exit 1; }; done
      EXTRA=(archive/Filter-2/gpu_s5a.sh index/embeddings/*/meta.json gpu_job/s5a_queries.json gpu_job/s5a_pairs.json gpu_job/out/s2.json
        eval/results/GPU1_freeze.json) ;;  # retrieve.PATHS reads it at import (config names and hashes only)
  s5b) for f in gpu_job/s5b_queries.json gpu_job/s5b_pairs.json gpu_job/out/s2.json; do [ -f "$f" ] || { echo "missing $f (python gpu.py --s5b-pairs)"; exit 1; }; done
      EXTRA=(archive/Filter-2/gpu_s5b.sh index/embeddings/*/meta.json gpu_job/s5b_queries.json gpu_job/s5b_pairs.json gpu_job/out/s2.json
        eval/results/GPU1_freeze.json) ;;
  llm1-id) [ -f gpu_job/llm1_id_requests.jsonl ] || { echo "missing gpu_job/llm1_id_requests.jsonl (llm1.py)"; exit 1; }
      BASE=(llm1_host.py archive/GPU-1/gpu_boot.sh requirements-gpu.txt)  # requests mode needs no corpus, no retrieval code
      EXTRA=(archive/LLM-1/gpu_llm1.sh requirements-llm.txt gpu_job/llm1_id_requests.jsonl) ;;
  llm1-ans) EXTRA=(archive/LLM-1/gpu_llm1.sh requirements-llm.txt gpu_job/out/s2.json eval/results/GPU1_freeze.json)
      [ -f gpu_job/llm1_pairs.json ] && EXTRA+=(gpu_job/llm1_pairs.json gpu_job/llm1_queries.json)
      [ -f gpu_job/llm1_ans_requests.jsonl ] && EXTRA+=(gpu_job/llm1_ans_requests.jsonl)
      [ ${#EXTRA[@]} -gt 4 ] || { echo "missing gpu_job/llm1_pairs.json and gpu_job/llm1_ans_requests.jsonl (llm1.py)"; exit 1; } ;;
  llm1-v6-id) [ -f gpu_job/llm1_v6_id_requests.jsonl ] || { echo "missing gpu_job/llm1_v6_id_requests.jsonl (llm1.py --v6-requests)"; exit 1; }
      BASE=(llm1_host.py archive/GPU-1/gpu_boot.sh requirements-gpu.txt)
      EXTRA=(archive/LLM-1/gpu_llm1.sh requirements-llm.txt gpu_job/llm1_v6_id_requests.jsonl) ;;
  llm1-v6-ans) EXTRA=(archive/LLM-1/gpu_llm1.sh requirements-llm.txt gpu_job/out/s2.json eval/results/GPU1_freeze.json)
      [ -f gpu_job/llm1_v6_pairs.json ] && EXTRA+=(gpu_job/llm1_v6_pairs.json gpu_job/llm1_v6_queries.json)
      [ -f gpu_job/llm1_v6_ans_requests.jsonl ] && EXTRA+=(gpu_job/llm1_v6_ans_requests.jsonl)
      [ ${#EXTRA[@]} -gt 4 ] || { echo "missing gpu_job/llm1_v6_pairs.json and gpu_job/llm1_v6_ans_requests.jsonl (llm1.py --v6-requests)"; exit 1; } ;;
  llm1-lat) for f in gpu_job/llm1_lat.json llm1.py eval/results/Gate_fit_T48.json; do [ -f "$f" ] || { echo "missing $f (python3 llm1_host.py lat-file <ids.json>)"; exit 1; }; done
      EXTRA=(archive/LLM-1/gpu_llm1.sh requirements-llm.txt llm1_prompts short_refs.json eval/results/GPU1_freeze.json eval/results/Gate_fit_T48.json gpu_job/llm1_lat.json) ;;
  *) echo "usage: $0 [s1|s2|s3|s4|s5a|s5b|llm1-id|llm1-ans|llm1-lat|llm1-v6-id|llm1-v6-ans]"; exit 1 ;;
esac
OUTF=gpu_job/${S}_job.tgz
tar czf "$OUTF" "${BASE[@]}" "${EXTRA[@]}"
if tar tzf "$OUTF" | grep -E 'holdout|dexmart-rag-sealed|gpu-sealed|\.jsonl?$' | grep -vE '^(index/(chunks|blocks)\.jsonl|index/report\.json|index/embeddings/[^/]+/meta\.json|index/rerank/gte-rr/(meta|ov/ir_sha256)\.json|gpu_job/[a-z0-9_/]+\.json|gpu_job/llm1_(v6_)?[a-z_]+\.jsonl|eval/results/(GPU1_freeze|Gate_fit_T48)\.json|short_refs\.json|corpus\.json|product_registry\.json|terminology\.json)$'; then
  echo "UNEXPECTED DATA FILE IN JOB"; exit 1
fi
if [ "$S" = s4 ]; then  # S4 carries holdout_v4 texts: only with the freeze file committed
  env -u PYTHONPATH .venv/bin/python -c "import sys; sys.path.insert(0, '.'); from retrieve import benchmark; sys.exit(0 if benchmark.freeze_committed() else 1)"     || { echo "S4 NEEDS THE COMMITTED FREEZE FILE"; exit 1; }
fi
if [ "$S" = s5a ]; then  # Filter-2 S5a: freeze part 1 committed; dev texts only (no holdout question of any version)
  env -u PYTHONPATH .venv/bin/python -c "
import json, sys; sys.path.insert(0, '.')
import gpu
from retrieve import benchmark
dev = {q['question'] for f in (benchmark.BENCH_V2, benchmark.BENCH_EN) for q in benchmark.load_jsonl(f)}
sys.exit(0 if gpu.f2_committed('part1') and set(json.load(open('gpu_job/s5a_queries.json'))) <= dev else 1)" \
    || { echo "S5a NEEDS FREEZE PART 1 COMMITTED AND DEV TEXTS ONLY"; exit 1; }
fi
if [ "$S" = s5b ]; then  # Filter-2 S5b: both freeze parts committed; holdout_v5 texts only, exactly those the pairs need
  env -u PYTHONPATH .venv/bin/python -c "
import json, sys; sys.path.insert(0, '.')
import embed, gpu
v5 = {q['question'] for q in gpu.v5_questions()}  # refuses unless both parts are committed
qs, plan = json.load(open('gpu_job/s5b_queries.json')), json.load(open('gpu_job/s5b_pairs.json'))['pairs']
need = {q for ps in plan.values() for q, _ in ps}
sys.exit(0 if gpu.f2_committed('part1', 'part2') and set(qs) <= v5 and {embed.key('query', q) for q in qs} == need
         and set(plan) <= {gpu.parse_config(c)[1][0] for c in gpu.dev_met().values()} else 1)" \
    || { rm -f "$OUTF"; echo "S5b NEEDS BOTH FREEZE PARTS COMMITTED, V5 TEXTS OF THE PAIRS ONLY, DEV-MET RERANKERS ONLY"; exit 1; }
fi
if [ "${S#llm1-}" != "$S" ]; then  # LLM-1: every question text is a dev question (allow-list); llm1-v6-*: the job's holdout_v6 texts only
  env -u PYTHONPATH .venv/bin/python llm1_host.py pack-check "$S" "$OUTF" || { rm -f "$OUTF"; echo "LLM-1 JOB REFUSED: NOT DEV TEXTS ONLY (llm1-v6-*: NOT THE FROZEN PICK'S HOLDOUT_V6 JOB)"; exit 1; }
elif [ "$S" != s1 ] && [ "$S" != s5a ] && [ "$S" != s5b ]; then  # holdout_v4 questions only after the freeze file is committed
  env -u PYTHONPATH .venv/bin/python -c "
import json, sys; sys.path.insert(0, '.')
from retrieve import benchmark
v4 = {q['question'] for q in benchmark.load_jsonl(benchmark.HOLDOUT_V4)} if benchmark.HOLDOUT_V4.exists() else set()
sys.exit(0 if benchmark.freeze_committed() else 1 if v4 & set(json.load(open('gpu_job/queries.json'))) else 0)" || { echo "HOLDOUT_V4 QUESTION IN JOB BEFORE THE FREEZE"; exit 1; }
fi
ls -la "$OUTF"; sha256sum "$OUTF"
