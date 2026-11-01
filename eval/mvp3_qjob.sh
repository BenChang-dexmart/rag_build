#!/bin/bash
# Usage: eval/mvp3_qjob.sh <batch b1..b7> [extra instruction]   (Claude runs this; one Codex job per batch, decision 22.6)
# Drafts hold future sealed questions, so the working directory is outside the repository.
set -u
b=$1; extra=${2:-}
J=/data/mvp3-sealed/jobs/$b
mkdir -p "$J"
cd "$J" && exec codex exec -m gpt-6-luna -c model_reasoning_effort='"max"' \
  -s workspace-write --skip-git-repo-check -o "$J/final.md" \
  "Read /data/Dexmart/rag/eval/mvp3_QBRIEF.md and follow it exactly. Your batch: $b. Working directory: $J. $extra" \
  > "$J/run.log" 2>&1
