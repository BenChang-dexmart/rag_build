#!/usr/bin/env bash
# Codex implementation job (operator 2026-11-05: Codex = primary developer, fast tier).
# Usage: codex_run.sh BRIEF.md LAST.txt [dev|hard|bulk]  (final message in LAST.txt, full log in LAST.txt.log)
# Tiers: dev = gpt-6.1-sol high (default), hard = gpt-6-astra high, bulk = gpt-6-luna max. The PM picks the tier per task (operator 2026-11-05).
set -uo pipefail
tier=${3:-dev}
case "$tier" in
  dev)  model=gpt-6.1-sol; effort=high ;;
  hard) model=gpt-6-astra; effort=high ;;
  bulk) model=gpt-6-luna;  effort=max ;;
  *) echo "unknown tier: $tier (dev|hard|bulk)" >&2; exit 2 ;;
esac
cd /data/Dexmart/rag && codex exec -m "$model" -c model_reasoning_effort="\"$effort\"" -c service_tier='"fast"' -s workspace-write -C /data/Dexmart/rag -o "$2" "$(cat "$1")" < /dev/null > "$2.log" 2>&1
