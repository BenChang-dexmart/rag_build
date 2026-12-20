#!/usr/bin/env bash
# DEMO-1 (MILESTONES ## DEMO-1): launch vLLM + demo/server.py on the GPU host.
# Run from the unpacked job directory (/workspace/job):
#   bash gpu_demo.sh [model name] [tier GB]      defaults: SERVICE_MODEL of deploy/config.py and its tier there
set -euo pipefail
export PATH="$HOME/.local/bin:$PATH" VLLM_NO_USAGE_STATS=1 DO_NOT_TRACK=1 HF_HUB_DISABLE_TELEMETRY=1 DEXRAG_MVP=3 \
  VLLM_USE_FLASHINFER_SAMPLER=0  # as gpu_hw1.sh: the host has no nvcc for the flashinfer JIT sampler
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True  # demo/server.py: less fragmentation beside vLLM

model="${1:-}"
tier="${2:-}"
vllm_port="${DEMO_VLLM_PORT:-8000}"
demo_host="${DEMO_HOST:-127.0.0.1}"
demo_port="${DEMO_PORT:-8800}"

[ -d .venv-llm ] && [ -f demo/server.py ] && [ -f llm1_host.py ] || {
    echo "run from the unpacked job directory (/workspace/job) after gpu_setup.sh" >&2
    exit 1
}

read -r model repo rev util maxlen seqs flags < <(.venv-llm/bin/python - "$model" "$tier" <<'PY'
import sys
sys.path.insert(0, "")
import llm1_host
from deploy import config
name = sys.argv[1] or config.SERVICE_MODEL
tier = sys.argv[2] or config.TIER_GB.get(name, config.SERVICE_TIER_GB)
if name not in llm1_host.MODELS:
    sys.exit(f"unknown model {name!r}; expected one of {sorted(llm1_host.MODELS)}")
cfg = llm1_host.MODELS[name]
u = llm1_host.tier_util(float(tier), llm1_host.device_gb()["total"])
flags = [x for kv in config.serve_flags(cfg["engine"]).items() for x in kv if x]
print(name, cfg["repo"], cfg["revision"], u, config.MAX_MODEL_LEN, config.MAX_NUM_SEQS, *flags)
PY
)

read -ra extra_args <<<"${flags:-}"  # the model's own vLLM arguments, one word each

echo "starting vllm serve $repo (revision $rev, gpu-memory-utilization $util) on port $vllm_port ..."
.venv-llm/bin/vllm serve "$repo" \
    --revision "$rev" \
    --tokenizer-revision "$rev" \
    --seed 0 \
    --generation-config vllm \
    --port "$vllm_port" \
    --max-model-len "$maxlen" \
    --max-num-seqs "$seqs" \
    --gpu-memory-utilization "$util" \
    "${extra_args[@]}" &
vllm_pid=$!

cleanup() {
    if kill -0 "$vllm_pid" 2>/dev/null; then
        kill "$vllm_pid" 2>/dev/null || true
        wait "$vllm_pid" 2>/dev/null || true
    fi
}
trap cleanup EXIT INT TERM

echo "waiting for http://127.0.0.1:${vllm_port}/v1/models ..."
until .venv-llm/bin/python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:${vllm_port}/v1/models', timeout=2).read()" >/dev/null 2>&1; do
    if ! kill -0 "$vllm_pid" 2>/dev/null; then
        echo "vllm exited before becoming ready" >&2
        exit 1
    fi
    sleep 2
done

echo "vllm ready; starting demo/server.py on ${demo_host}:${demo_port} ..."
DEMO_LLM_URL="http://127.0.0.1:${vllm_port}" \
DEMO_LLM_MODEL="$repo" \
DEMO_MODEL_NAME="$model" \
.venv-llm/bin/python demo/server.py --host "$demo_host" --port "$demo_port" --device cuda
