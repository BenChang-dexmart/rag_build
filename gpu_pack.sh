#!/usr/bin/env bash
# GPU-1: pack a session job for the host (code, chunks, inputs). ./gpu_pack.sh [s1|s2|s3|s4]  (default s1)
# No holdout_v4 before the freeze: question texts travel only in gpu_job/queries.json, written by gpu.py --s2-inputs
# from embed.queries(), which adds holdout_v4 only once eval/results/GPU1_freeze.json exists.
set -euo pipefail
cd "$(dirname "$0")"
S=${1:-s1}
BASE=(*.py eval/*.py corpus.json product_registry.json terminology.json requirements-gpu.txt gpu_boot.sh
  index/chunks.jsonl index/blocks.jsonl index/report.json index/rerank/gte-rr/meta.json index/rerank/gte-rr/ov/ir_sha256.json
  index/rerank/gte-rr/code reviews/2026-10-25-Rerank-code-review.md)
case "$S" in
  s1) [ -f gpu_job/anchor_ref.json ] || { echo "run: python gpu.py --anchor-ref"; exit 1; }
      EXTRA=(gpu_s1.sh index/embeddings/granite/meta.json index/embeddings/bge-m3/meta.json gpu_job/anchor_ref.json) ;;
  s2) for f in gpu_job/queries.json gpu_job/timing.json; do [ -f "$f" ] || { echo "run: python gpu.py --s2-inputs"; exit 1; }; done
      EXTRA=(gpu_s2.sh index/embeddings/*/meta.json gpu_job/queries.json gpu_job/timing.json) ;;
  s3) for f in gpu_job/queries.json gpu_job/pairs.json gpu_job/out/s2.json; do [ -f "$f" ] || { echo "missing $f (S2 result, then python gpu.py --pairs)"; exit 1; }; done
      EXTRA=(gpu_s3.sh index/embeddings/*/meta.json gpu_job/queries.json gpu_job/pairs.json gpu_job/out/s2.json)
      [ -f gpu_job/pairs_extra.json ] && EXTRA+=(gpu_job/pairs_extra.json) ;;
  s4) for f in gpu_job/queries.json gpu_job/timing.json gpu_job/s4_queries.json gpu_job/s4_pairs.json gpu_job/out/s2.json; do [ -f "$f" ] || { echo "missing $f (python gpu.py --s4-pairs)"; exit 1; }; done
      EXTRA=(gpu_s4.sh index/embeddings/*/meta.json gpu_job/queries.json gpu_job/timing.json gpu_job/s4_queries.json gpu_job/s4_pairs.json gpu_job/out/s2.json) ;;
  *) echo "usage: $0 [s1|s2|s3|s4]"; exit 1 ;;
esac
OUTF=gpu_job/${S}_job.tgz
tar czf "$OUTF" "${BASE[@]}" "${EXTRA[@]}"
if tar tzf "$OUTF" | grep -E 'holdout_v[34]|dexmart-rag-sealed|\.jsonl?$' | grep -vE '^(index/(chunks|blocks)\.jsonl|index/report\.json|index/embeddings/[^/]+/meta\.json|index/rerank/gte-rr/(meta|ov/ir_sha256)\.json|gpu_job/[a-z0-9_/]+\.json|corpus\.json|product_registry\.json|terminology\.json)$'; then
  echo "UNEXPECTED DATA FILE IN JOB"; exit 1
fi
if [ "$S" = s4 ]; then  # S4 carries holdout_v4 texts: only with the freeze file committed
  env -u PYTHONPATH .venv/bin/python -c "import sys; sys.path.insert(0, '.'); from retrieve import benchmark; sys.exit(0 if benchmark.freeze_committed() else 1)"     || { echo "S4 NEEDS THE COMMITTED FREEZE FILE"; exit 1; }
fi
if [ "$S" != s1 ]; then  # holdout_v4 questions only after the freeze file is committed
  env -u PYTHONPATH .venv/bin/python -c "
import json, sys; sys.path.insert(0, '.')
from retrieve import benchmark
v4 = {q['question'] for q in benchmark.load_jsonl(benchmark.HOLDOUT_V4)} if benchmark.HOLDOUT_V4.exists() else set()
sys.exit(0 if benchmark.freeze_committed() else 1 if v4 & set(json.load(open('gpu_job/queries.json'))) else 0)" || { echo "HOLDOUT_V4 QUESTION IN JOB BEFORE THE FREEZE"; exit 1; }
fi
ls -la "$OUTF"; sha256sum "$OUTF"
