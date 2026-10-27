#!/usr/bin/env bash
# GPU-1 session S3 on the host (MILESTONES GPU-1 items 4, 5, 10): every reranker scores the pair list once.
# Run from the unpacked job directory: bash gpu_s3.sh <deadline, e.g. 2026-10-28T21:30+08:00> [hours, default 6: total, counted from the first start in out/s3.json]
set -uo pipefail
cd "$(dirname "$0")"
DEADLINE=${1:?give the deadline, e.g. 2026-10-28T21:30+08:00}
LOG=gpu_job/out/s3.log
source ./gpu_boot.sh
echo "== s3 (until $DEADLINE or 6 h)"
.venv-gpu/bin/python gpu.py --s3 --device cuda --deadline "$DEADLINE" ${2:+--hours "$2"} </dev/null 2>&1 | tee gpu_job/out/s3_full.log | grep --line-buffered -E '^(S3|[a-z0-9.-]+: [0-9]+/|[a-z0-9.-]+ \{)'
rc=${PIPESTATUS[0]}; [ "$rc" = 0 ] || echo "S3 FAILED (exit $rc): see gpu_job/out/s3_full.log"
tar czf gpu_job/s3_result.tgz gpu_job/out/s3.json gpu_job/out/s3.log gpu_job/out/s3_full.log index/gpu
echo "== done: bring back gpu_job/s3_result.tgz"
