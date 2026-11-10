#!/usr/bin/env bash
# MVP-4 on the GPU host (decision 23): gpu_mvp3.sh (embed, gemma product ID, mxbai rerank), then the answer requests
# (mvp4.py: T48 top 6 and top 10) and the three candidate LLMs. Counts only on screen.
# Run from the unpacked job directory: bash gpu_mvp4.sh <deadline, e.g. 2026-11-03T13:00+08:00>
set -uo pipefail
cd "$(dirname "$0")"
DEADLINE=${1:?give the deadline, e.g. 2026-11-03T13:00+08:00}
mkdir -p gpu_job/out
LOG=gpu_job/out/mvp4.log
FULL=gpu_job/out/mvp4_full.log
exec > >(tee "$LOG") 2>&1
bash gpu_mvp3.sh "$DEADLINE" | tee gpu_job/out/mvp3_outer.log  # the pipe waits for the child's tee; mvp3.log may lag
grep -q "== MVP3 OK" gpu_job/out/mvp3_outer.log || { echo "== MVP4 STOPPED: the retrieval part had errors"; exit 1; }
export PATH="$HOME/.local/bin:$PATH" VLLM_NO_USAGE_STATS=1 DO_NOT_TRACK=1 HF_HUB_DISABLE_TELEMETRY=1 VLLM_USE_FLASHINFER_SAMPLER=0
echo "== answer requests"
MODELS=${MODELS:-gemma4-26b-moe qwen3-14b qwen3.6-27b} KS=${KS:-6 10}  # e.g. MODELS=qwen3.6-27b KS=10 for the pick only
DEXRAG_MVP=3 HF_HUB_OFFLINE=1 .venv-gpu/bin/python mvp4.py requests --models $MODELS --ks $KS </dev/null 2>&1 | tee -a "$FULL" | grep --line-buffered -E '^mvp4 '
[ "${PIPESTATUS[0]}" = 0 ] || { echo "== MVP4 STOPPED: requests failed, see $FULL"; exit 1; }
FAIL=0
for m in $MODELS; do
  echo "== answers $m"
  env -u DEXRAG_MVP .venv-llm/bin/python llm1_host.py requests --file gpu_job/mvp4_requests.jsonl --model "$m" \
    --out-dir gpu_job/mvp4_out --max-len 32768 --batch 8 --deadline "$DEADLINE" </dev/null 2>&1 | tee -a "$FULL" | grep --line-buffered -E '^llm1 '
  [ "${PIPESTATUS[0]}" = 0 ] || { echo "ANSWERS $m FAILED: see $FULL"; FAIL=1; }
done
tar czf gpu_job/mvp4_result.tgz index_mvp3/embeddings index_mvp3/gpu gpu_job/mvp3_out gpu_job/mvp4_out gpu_job/mvp4_requests.jsonl gpu_job/out
[ "$FAIL" = 0 ] && echo "== MVP4 OK" || echo "== MVP4 HAD ERRORS"
echo "== done: bring back gpu_job/mvp4_result.tgz"
