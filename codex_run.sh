#!/usr/bin/env bash
# Codex implementation job (operator 2026-11-05: Codex = primary developer, gpt-6-luna high).
# Usage: codex_run.sh BRIEF.md LAST.txt  (final message in LAST.txt, full log in LAST.txt.log)
set -uo pipefail
cd /data/Dexmart/rag && codex exec -m gpt-6-luna -c model_reasoning_effort='"high"' -s workspace-write -C /data/Dexmart/rag -o "$2" "$(cat "$1")" < /dev/null > "$2.log" 2>&1
