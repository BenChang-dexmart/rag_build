#!/bin/bash
# Usage: corpus_v3/run_read2.sh <doc_id>   (jobs/<doc_id>-read2/todo.txt must list the raster figure ids)
set -u
d=$1; J=/data/Dexmart/rag/corpus_v3/jobs/$d-read2
cd "$J" && exec codex exec -m gpt-6-luna -c model_reasoning_effort='"max"' -c service_tier='"priority"' \
  -s workspace-write --skip-git-repo-check -o "$J/final.md" \
  "Read /data/Dexmart/rag/corpus_v3/READ2.md and follow it exactly. doc_id=$d. Working directory: $J." > "$J/run.log" 2>&1
