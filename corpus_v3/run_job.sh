#!/bin/bash
# Usage: corpus_v3/run_job.sh <doc_id> [extra instruction]   (Claude runs this; one Codex job per document)
set -u
d=$1; extra=${2:-}
V3=/data/Dexmart/rag/corpus_v3; J=$V3/jobs/$d
mkdir -p "$J" "$V3/src"; touch "$J/notes.md"
# a regular src file is the current text (commits edit src/ directly): it becomes the job copy, never the other way round
if [ -f "$V3/src/$d.md" ] && [ ! -L "$V3/src/$d.md" ]; then cp "$V3/src/$d.md" "$J/src.md"; else touch "$J/src.md"; fi
ln -sfn "../jobs/$d/src.md" "$V3/src/$d.md"  # run corpus_v3/unlink_src.sh before a commit
cd "$J" && exec codex exec -m gpt-6-luna -c model_reasoning_effort='"max"' \
  -s workspace-write --skip-git-repo-check -o "$J/final.md" \
  "Read /data/Dexmart/rag/corpus_v3/BRIEF.md and follow it exactly. Your document: doc_id=$d. Working directory: $J. $extra" \
  > "$J/run.log" 2>&1
