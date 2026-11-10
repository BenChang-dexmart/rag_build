#!/usr/bin/env bash
# HW-1 on the GPU host: retrieval as gpu_mvp3.sh (rule route, no gemma), the dev answer requests (k 10), then each model at
# the smallest card tier it fits (vLLM pool capped, llm1_host.py --tier), with a 20-question latency sample. Counts only.
# Run from the unpacked job directory: bash gpu_hw1.sh <deadline, e.g. 2026-11-04T18:00+08:00>
set -uo pipefail
cd "$(dirname "$0")"
DEADLINE=${1:?give the deadline, e.g. 2026-11-04T18:00+08:00}
mkdir -p gpu_job/out
LOG=gpu_job/out/hw1.log
FULL=gpu_job/out/hw1_full.log
exec > >(tee "$LOG") 2>&1
dl() {  # the five LLMs, pinned revisions
.venv-llm/bin/python - $MODELS <<'PY'
import sys
from huggingface_hub import snapshot_download
import llm1_host as h
for m in sys.argv[1:]:
    snapshot_download(h.MODELS[m]["repo"], revision=h.MODELS[m]["revision"]); print("ok", m, flush=True)
PY
}
MODELS=${MODELS:-qwen3.6-27b qwen3.6-27b-int4 qwen3.6-35b-a3b-awq qwen3-14b-awq qwen3-8b-awq}
DL=""  # downloads overlap the retrieval part when .venv-llm is already on the host (kept by the cleanup step)
[ -x .venv-llm/bin/python ] && { dl > gpu_job/out/hw1_download.log 2>&1 & DL=$!; }
if [ "${RESUME:-0}" = 1 ]; then echo "== RESUME=1: retrieval kept from the earlier run"; else  # after a host stop: outputs are resumable
SKIP_ID=1 bash gpu_mvp3.sh "$DEADLINE" | tee gpu_job/out/mvp3_outer.log
fi
grep -q "== MVP3 OK" gpu_job/out/mvp3_outer.log || { echo "== HW1 STOPPED: the retrieval part had errors"; exit 1; }
export PATH="$HOME/.local/bin:$PATH" VLLM_NO_USAGE_STATS=1 DO_NOT_TRACK=1 HF_HUB_DISABLE_TELEMETRY=1 VLLM_USE_FLASHINFER_SAMPLER=0
echo "== downloads (pinned revisions)"
if [ -n "$DL" ]; then wait "$DL"; else dl >> gpu_job/out/hw1_download.log 2>&1; fi || { echo "DOWNLOAD FAILED: see gpu_job/out/hw1_download.log"; exit 1; }
grep -c '^ok ' gpu_job/out/hw1_download.log
echo "== answer requests (rule route, k 10)"
DEXRAG_MVP=3 DEXRAG_ROUTE=rule HF_HUB_OFFLINE=1 .venv-gpu/bin/python mvp4.py requests --models $MODELS --ks 10 </dev/null 2>&1 \
  | tee -a "$FULL" | grep --line-buffered -E '^mvp4 '
[ "${PIPESTATUS[0]}" = 0 ] || { echo "== HW1 STOPPED: requests failed, see $FULL"; exit 1; }
FAIL=0
for m in $MODELS; do
  for t in 12 16 24 32 48; do  # smallest tier first; exit 3 = weights alone exceed the pool (no load)
    [ "$(date +%s)" -ge "$(date -d "$DEADLINE" +%s)" ] && { echo "== deadline reached before $m tier $t GB"; FAIL=1; break 2; }
    echo "== answers $m tier $t GB"
    env -u DEXRAG_MVP .venv-llm/bin/python llm1_host.py requests --file gpu_job/mvp4_requests.jsonl --model "$m" \
      --out-dir gpu_job/mvp4_out --max-len 24576 --batch 8 --tier "$t" --bench 20 --deadline "$DEADLINE" </dev/null 2>&1 \
      | tee -a "$FULL" | grep --line-buffered -E '^llm1 '
    rc=${PIPESTATUS[0]}
    [ "$rc" = 0 ] && break
    [ "$rc" = 3 ] && continue  # too small, nothing loaded (outputs of an earlier stopped run may exist)
    grep -q '"tier_gb"' "gpu_job/mvp4_out/$m.meta.json" 2>/dev/null && { echo "ANSWERS $m FAILED after loading: see $FULL"; FAIL=1; break; }
    echo "tier $t GB: did not load (see $FULL), next tier"
    [ "$t" = 48 ] && { echo "ANSWERS $m: no tier fits"; FAIL=1; }
  done
done
echo "== DEMO-1 parity (live T48 on the GPU, replay of dev run12)"
env DEXRAG_MVP=3 HF_HUB_OFFLINE=1 .venv-llm/bin/python demo/parity.py --device cuda --replay gpu_job/mvp4_out_run12/qwen3.6-27b.jsonl \
  </dev/null 2>&1 | tee -a "$FULL" | grep --line-buffered -E '^parity'
cp demo/parity_result.json gpu_job/out/demo_parity.json 2>/dev/null || echo "DEMO PARITY FAILED: see $FULL"
tar czf gpu_job/mvp4_result.tgz index_mvp3/embeddings index_mvp3/gpu gpu_job/mvp3_out gpu_job/mvp4_out gpu_job/mvp4_requests.jsonl gpu_job/out
[ "$FAIL" = 0 ] && echo "== HW1 OK" || echo "== HW1 HAD ERRORS"
echo "== done: bring back gpu_job/mvp4_result.tgz"
