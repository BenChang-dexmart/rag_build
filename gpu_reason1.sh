#!/usr/bin/env bash
# Reason-1 dev runs on the operator-controlled GPU host, from the unpacked job directory.
# MODEL=qwen3.6-27b-int4 TIER=40 bash gpu_reason1.sh
set -euo pipefail
cd "$(dirname "$0")"
export PATH="$HOME/.local/bin:$PATH" VLLM_NO_USAGE_STATS=1 DO_NOT_TRACK=1 HF_HUB_DISABLE_TELEMETRY=1 \
  VLLM_USE_FLASHINFER_SAMPLER=0 PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True \
  DEXRAG_MVP=3 DEXRAG_ROUTE=rule DEXRAG_REASON=1 HF_HUB_OFFLINE=1
MODEL=${MODEL:-qwen3.6-27b-int4}
[ "$MODEL" = qwen3.6-27b-int4 ] || { echo "Reason-1 round 4 requires qwen3.6-27b-int4" >&2; exit 1; }
TIER=${TIER:-40}
PORT=${DEMO_VLLM_PORT:-8000}
mkdir -p gpu_job/reason1_out
if .venv-llm/bin/python - "$PORT" <<'PY'
import socket, sys
with socket.socket() as s:
    s.settimeout(1)
    sys.exit(0 if s.connect_ex(("127.0.0.1", int(sys.argv[1]))) == 0 else 1)
PY
then
  echo "port $PORT is in use; stop the demo service before this run" >&2
  exit 1
fi
read -r repo rev util lmo < <(.venv-llm/bin/python - "$MODEL" "$TIER" <<'PY'
import sys, llm1_host
name, tier = sys.argv[1:]
cfg = llm1_host.MODELS[name]
util = llm1_host.tier_util(float(tier), llm1_host.device_gb()["total"])
lmo = "--language-model-only" if (cfg.get("engine") or {}).get("language_model_only") else ""
print(cfg["repo"], cfg["revision"], util, lmo)
PY
)
extra=()
[ -z "$lmo" ] || extra+=("$lmo")
.venv-llm/bin/vllm serve "$repo" --revision "$rev" --tokenizer-revision "$rev" \
  --seed 0 --generation-config vllm --port "$PORT" --max-model-len 24576 \
  --max-num-seqs 8 --gpu-memory-utilization "$util" "${extra[@]}" &
pid=$!
trap 'kill "$pid" 2>/dev/null || true; wait "$pid" 2>/dev/null || true' EXIT INT TERM
until .venv-llm/bin/python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:${PORT}/v1/models', timeout=2).read()" >/dev/null 2>&1; do
  kill -0 "$pid" 2>/dev/null || { echo "vLLM exited before ready" >&2; exit 1; }
  sleep 2
done
export DEMO_LLM_URL="http://127.0.0.1:${PORT}" DEMO_LLM_MODEL="$repo"
gold_arg=()
gold_suffix="${TAG:-}"
if [ "${GOLD:-0}" = 1 ]; then
  gold_arg=(--gold-evidence)
  gold_suffix="_gold${TAG:-}"
fi
DEXRAG_REASON_THINK=0 .venv-llm/bin/python reason.py --run --model "$MODEL" --qfile "${QFILE:-eval/reason1/ai_dev.jsonl}" \
  "${gold_arg[@]}" --out "gpu_job/reason1_out/${QNAME:-ai_dev}_off_${MODEL}${gold_suffix}.jsonl" || exit 1
.venv-llm/bin/python eval/reason1/score.py --gold "${QFILE:-eval/reason1/ai_dev.jsonl}" "gpu_job/reason1_out/${QNAME:-ai_dev}_off_${MODEL}${gold_suffix}.jsonl"
[ "${ONLY_OFF:-0}" = 1 ] && exit 0  # one think-off ai_dev run only
DEXRAG_REASON_THINK=1 .venv-llm/bin/python reason.py --run --model "$MODEL" --qfile "${QFILE:-eval/reason1/ai_dev.jsonl}" \
  "${gold_arg[@]}" --out "gpu_job/reason1_out/${QNAME:-ai_dev}_on_${MODEL}${gold_suffix}.jsonl" || exit 1
.venv-llm/bin/python eval/reason1/score.py --gold "${QFILE:-eval/reason1/ai_dev.jsonl}" "gpu_job/reason1_out/${QNAME:-ai_dev}_on_${MODEL}${gold_suffix}.jsonl"
if [ "${GOLD:-0}" = 1 ]; then
  exit 0
fi
DEXRAG_REASON_THINK=0 .venv-llm/bin/python reason.py --run --model "$MODEL" --qfile eval/mvp3_dev.jsonl \
  --out "gpu_job/reason1_out/dev_${MODEL}${TAG:-}.jsonl" || exit 1
sheet_arg=()
if [ "${SHEET:-0}" = 1 ]; then
  DEXRAG_REASON_THINK=0 .venv-llm/bin/python reason.py --run --model "$MODEL" --qfile eval/reason1/sheet_dev.jsonl \
    --out "gpu_job/reason1_out/sheet_${MODEL}${TAG:-}.jsonl" || exit 1
  sheet_arg=(--sheet "gpu_job/reason1_out/sheet_${MODEL}${TAG:-}.jsonl")
fi
.venv-llm/bin/python eval/reason1/compare.py --current "gpu_job/reason1_out/dev_${MODEL}${TAG:-}.jsonl" \
  "${sheet_arg[@]}" --out "gpu_job/reason1_out/compare_${MODEL}${TAG:-}.json"
