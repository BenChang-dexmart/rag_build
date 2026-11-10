#!/usr/bin/env bash
# GPU-1 session S4 on the host (MILESTONES GPU-1 items 7, 8): the frozen configs' holdout_v4 pairs into index/gpu-sealed/,
# then the one-process check of the T48 / T24 verdicts. Counts only.
# Run from the unpacked job directory: bash gpu_s4.sh <deadline, e.g. 2026-10-28T21:30+08:00>
set -uo pipefail
cd "$(dirname "$0")"
DEADLINE=${1:?give the deadline, e.g. 2026-10-28T21:30+08:00}
LOG=gpu_job/out/s4.log
source ./gpu_boot.sh
echo "== s4 (until $DEADLINE)"
.venv-gpu/bin/python gpu.py --s4 --device cuda --deadline "$DEADLINE" </dev/null 2>&1 | tee gpu_job/out/s4_full.log | grep --line-buffered -E '^(S4|one_process|[a-z0-9.-]+: [0-9]+/|[a-z0-9.-]+ \{)'
rc=${PIPESTATUS[0]}; [ "$rc" = 0 ] || echo "S4 FAILED (exit $rc): see gpu_job/out/s4_full.log"
tar czf gpu_job/s4_result.tgz gpu_job/out/s4.json gpu_job/out/s4.log gpu_job/out/s4_full.log index/gpu-sealed
echo "== done: bring back gpu_job/s4_result.tgz"
