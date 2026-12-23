# What every step of docs/briefs/2026-12-23/host-run.md needs. Source it first in each step: a new window, or a new call of the
# tool, has none of it left. COMMIT is written once, before the host starts (step 0).
cd /data/Dexmart/rag
export PYTHONUTF8=1 PYTHONDONTWRITEBYTECODE=1
PY=/data/Dexmart/rag/.venv/Scripts/python.exe
D=/data/Dexmart/rag/gpu_job/sys1/demo
OUT=C:/data/Dexmart/rag/gpu_job/sys1/demo/accept-20261224
LOG=$D/host-20261224.log
H=(ssh -p 2223 -i "$HOME/.ssh/isaac_gpu" -o BatchMode=yes ubuntu@127.0.0.1)
COMMIT=$(cat "$D/host-commit" 2>/dev/null) || echo "host_env: no $D/host-commit; do step 0 first" >&2
