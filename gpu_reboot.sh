#!/usr/bin/env bash
# S5 「重開機後恢復」: proves that the installed customer-service stack comes back by itself after a host reboot, then
# stops the host. Laptop side, one command; everything is in eval/run2/reboot.py (its docstring has the steps and exit codes).
#   bash gpu_reboot.sh [--dry-run] [--out DIR, default /data/Dexmart/rag/gpu_job/reboot-int4]
set -euo pipefail
PATH="$PATH:/home/ben/.local/bin"   # aws lives here; a test puts a fake aws earlier on PATH
exec /data/Dexmart/rag/.venv/bin/python "$(dirname "$(readlink -f "$0")")/eval/run2/reboot.py" run "$@"
