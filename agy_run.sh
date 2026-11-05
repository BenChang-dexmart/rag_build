#!/usr/bin/env bash
# Headless agy job: agy_run.sh BRIEF.md OUTPUT.log
# Operator 2026-11-04 allowed agy to run unattended (--dangerously-skip-permissions) from Claude via this wrapper.
# Models per operator 2026-11-05 (docs/COLLABORATION.md 現行分工).
set -uo pipefail
cd /data/Dexmart/rag
case "${3-text}" in
  image) model=gemini-4-argon-high ;;
  text)  model=gemini-3.8-flash-high ;;
  code)  model=claude-opus-5-5-high ;;
  *) echo "agy_run.sh: unknown mode '$3' (expected image|text|code)" >&2; exit 2 ;;
esac
agy -p "$(cat "$1")" --dangerously-skip-permissions --add-dir /data/Dexmart/rag --model "$model" < /dev/null > "$2" 2>&1
