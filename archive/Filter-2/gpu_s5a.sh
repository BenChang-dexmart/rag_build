#!/usr/bin/env bash
# Filter-2 session S5a on the host (MILESTONES Filter-2 item 7, dev only): the two paths' rerank pairs (qwen3-rr-8b for
# TMAX, mxbai-rr-large for T48) into index/gpu/. The scores come back as gpu_job/s5a_gpu/ (never over the local
# index/gpu/ stores); merge locally with python3 gpu.py --s5a-merge. Counts only.
# Run from the unpacked job directory: bash gpu_s5a.sh <deadline, e.g. 2026-10-28T21:30+08:00>
set -uo pipefail
cd "$(dirname "$0")"
DEADLINE=${1:?give the deadline, e.g. 2026-10-28T21:30+08:00}
LOG=gpu_job/out/s5a.log
source ./gpu_boot.sh
echo "== s5a (until $DEADLINE)"
.venv-gpu/bin/python gpu.py --s5a --device cuda --deadline "$DEADLINE" </dev/null 2>&1 | tee gpu_job/out/s5a_full.log | grep --line-buffered -E '^(S5a|[a-z0-9.-]+: [0-9]+/|[a-z0-9.-]+ \{)'
rc=${PIPESTATUS[0]}; [ "$rc" = 0 ] || echo "S5a FAILED (exit $rc): see gpu_job/out/s5a_full.log"
tar czf gpu_job/s5a_result.tgz --transform 's,^index/gpu,gpu_job/s5a_gpu,' gpu_job/out/s5a.json gpu_job/out/s5a.log gpu_job/out/s5a_full.log index/gpu
echo "== done: bring back gpu_job/s5a_result.tgz"
