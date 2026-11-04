#!/usr/bin/env bash
# Reason-1: show the host run's progress; with "get", copy gpu_job/reason1_out back.
set -uo pipefail
cd "$(dirname "$0")"
ssh -p 2222 -i ~/.ssh/isaac_gpu -o ConnectTimeout=10 ubuntu@localhost \
  "tail -3 ~/reason1.log | cut -c1-200; ls -la ~/rag/gpu_job/reason1_out/ 2>/dev/null; pgrep -f '[g]pu_reason1.sh' >/dev/null && echo RUNNING || echo FINISHED"
if [ "${1:-}" = get ]; then
  mkdir -p gpu_job/reason1_out
  scp -P 2222 -i ~/.ssh/isaac_gpu "ubuntu@localhost:rag/gpu_job/reason1_out/*" gpu_job/reason1_out/
fi
