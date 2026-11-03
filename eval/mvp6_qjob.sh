#!/bin/bash
# Usage: eval/mvp6_qjob.sh <h3|h4>  or  eval/mvp6_qjob.sh <h5|h6> mvp7   (Claude runs this; PH-7 / PH-9 sealed holdouts, outside the repository)
set -u
b=$1 S=${2:-mvp6}
J=/data/$S-sealed/jobs/$b
mkdir -p "$J" && chmod 700 /data/$S-sealed
cd "$J" && exec codex exec -m gpt-6-luna -c model_reasoning_effort='"max"' \
  -s workspace-write --skip-git-repo-check -o "$J/final.md" \
  "Read /data/Dexmart/rag/eval/${S}_QBRIEF.md and follow it exactly. Your batch: $b. Working directory: $J." \
  > "$J/run.log" 2>&1
