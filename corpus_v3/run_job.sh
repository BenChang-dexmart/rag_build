#!/bin/bash
# Usage: corpus_v3/run_job.sh <doc_id> [extra instruction]   (Claude runs this; one Codex job per document)
set -u
d=$1; extra=${2:-}
V3=/data/Dexmart/rag/corpus_v3; J=$V3/jobs/$d
mkdir -p "$J" "$V3/src"; touch "$J/src.md" "$J/notes.md"; ln -sfn "../jobs/$d/src.md" "$V3/src/$d.md"
cd "$J" && exec codex exec -m gpt-6-luna -c model_reasoning_effort='"max"' -c service_tier='"priority"' \
  -s workspace-write --skip-git-repo-check -o "$J/final.md" \
  "Read /data/Dexmart/rag/corpus_v3/BRIEF.md and follow it exactly. Your document: doc_id=$d. Working directory: $J. $extra" \
  > "$J/run.log" 2>&1
