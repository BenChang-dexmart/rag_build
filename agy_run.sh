#!/usr/bin/env bash
# Headless agy job: agy_run.sh BRIEF.md OUTPUT.log
# Operator 2026-11-04 allowed agy to run unattended (--dangerously-skip-permissions) from Claude via this wrapper.
set -uo pipefail
cd /data/Dexmart/rag
agy -p "$(cat "$1")" --dangerously-skip-permissions --add-dir /data/Dexmart/rag < /dev/null > "$2" 2>&1
