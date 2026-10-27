#!/usr/bin/env bash
# Filter-2 session S5b on the host (MILESTONES Filter-2 item 7, dev-met paths only): the holdout_v5 rerank pairs
# (qwen3-rr-8b for TMAX, mxbai-rr-large for T48, whichever path is dev met) into index/gpu-sealed-v5/. The scores come
# back as gpu_job/s5b_gpu/; merge locally with python3 gpu.py --s5b-merge. Counts only.
# Run from the unpacked job directory: bash gpu_s5b.sh <deadline, e.g. 2026-10-29T21:30+08:00>
set -uo pipefail
cd "$(dirname "$0")"
DEADLINE=${1:?give the deadline, e.g. 2026-10-29T21:30+08:00}
LOG=gpu_job/out/s5b.log
source ./gpu_boot.sh
echo "== s5b (until $DEADLINE)"
.venv-gpu/bin/python gpu.py --s5b --device cuda --deadline "$DEADLINE" </dev/null 2>&1 | tee gpu_job/out/s5b_full.log | grep --line-buffered -E '^(S5b|[a-z0-9.-]+: [0-9]+/|[a-z0-9.-]+ \{)'
rc=${PIPESTATUS[0]}; [ "$rc" = 0 ] || echo "S5b FAILED (exit $rc): see gpu_job/out/s5b_full.log"
mkdir -p index/gpu-sealed-v5
tar czf gpu_job/s5b_result.tgz --transform 's,^index/gpu-sealed-v5,gpu_job/s5b_gpu,' gpu_job/out/s5b.json gpu_job/out/s5b.log gpu_job/out/s5b_full.log index/gpu-sealed-v5
echo "== done: bring back gpu_job/s5b_result.tgz"
