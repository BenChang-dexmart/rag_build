#!/bin/bash
# Usage: eval/mvp5_qjob.sh <h1|h2>   (Claude runs this; PH-4 high-risk holdout, sealed: drafts live outside the repository)
set -u
b=$1
J=/data/mvp5-sealed/jobs/$b
mkdir -p "$J" && chmod 700 /data/mvp5-sealed
cd "$J" && exec codex exec -m gpt-6-luna -c model_reasoning_effort='"max"' \
  -s workspace-write --skip-git-repo-check -o "$J/final.md" \
  "Read /data/Dexmart/rag/eval/mvp5_QBRIEF.md and follow it exactly. Your batch: $b. Working directory: $J." \
  > "$J/run.log" 2>&1
