#!/bin/bash
# Usage: eval/mvp6_qjob.sh <h3|h4>   (Claude runs this; PH-7 second high-risk holdout, sealed outside the repository)
set -u
b=$1
J=/data/mvp6-sealed/jobs/$b
mkdir -p "$J" && chmod 700 /data/mvp6-sealed
cd "$J" && exec codex exec -m gpt-6-luna -c model_reasoning_effort='"max"' \
  -s workspace-write --skip-git-repo-check -o "$J/final.md" \
  "Read /data/Dexmart/rag/eval/mvp6_QBRIEF.md and follow it exactly. Your batch: $b. Working directory: $J." \
  > "$J/run.log" 2>&1
