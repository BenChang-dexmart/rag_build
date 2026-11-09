#!/usr/bin/env bash
# LLM-1 session on the host (MILESTONES LLM-1 items 5, 8, 11). Counts only.
#   id       LLM-ID requests (gpu_job/llm1_id_requests.jsonl), every model in turn, one process per model
#   ans      rerank pairs (gpu_job/llm1_pairs.json, .venv-gpu, as S5a) if shipped, then LLM-ANS requests if shipped
#   latency  item 8: one process per model holding the T48 models and the LLM, gpu_job/llm1_lat.json
#   v6-id, v6-ans  holdout session (item 7): as id / ans on the llm1_v6_* files; LLM outputs in gpu_job/llm1_out_v6, scores
#            in index/gpu-sealed-v6 (back as gpu_job/llm1_gpu_v6; llm1.py --v6-requests merges them)
# Run from the unpacked job directory: bash gpu_llm1.sh <id|ans|latency|v6-id|v6-ans> <deadline, e.g. 2026-10-29T21:30+08:00>
set -uo pipefail
cd "$(dirname "$0")"
PHASE=${1:?give the phase: id, ans, latency, v6-id or v6-ans}
DEADLINE=${2:?give the deadline, e.g. 2026-10-29T21:30+08:00}
case "$PHASE" in id|ans|latency|v6-id|v6-ans) ;; *) echo "usage: $0 <id|ans|latency|v6-id|v6-ans> <deadline>"; exit 1 ;; esac
V=; RR=index/gpu; [ "${PHASE#v6-}" != "$PHASE" ] && { V=_v6; RR=index/gpu-sealed-v6; }  # v6: llm1_v6_* in, *_v6 out
LOG=gpu_job/out/llm1_$PHASE.log
RES=gpu_job/llm1${V}_${PHASE#v6-}_result.tgz; RES=${RES/latency/lat}
FULL=gpu_job/out/llm1_${PHASE}_full.log
export VLLM_NO_USAGE_STATS=1 DO_NOT_TRACK=1 HF_HUB_DISABLE_TELEMETRY=1  # no usage stats or telemetry (also set in llm1_host.py)
# The host has no CUDA toolkit: flashinfer's sampler JIT needs nvcc and fails at vLLM warm-up (2026-10-28 session).
# Decoding is greedy (temperature 0), so the PyTorch sampler gives the same tokens.
export VLLM_USE_FLASHINFER_SAMPLER=0
source ./gpu_boot.sh  # .venv-gpu (reranker), CUDA check
# triton compiles a C helper against Python.h at first use (missing on the host 2026-10-28)
[ -f /usr/include/python3.12/Python.h ] || { sudo apt-get update -qq && sudo DEBIAN_FRONTEND=noninteractive apt-get install -y -qq python3.12-dev >/dev/null; } \
  || { echo "PYTHON3.12-DEV INSTALL FAILED"; exit 1; }
echo "== llm venv"
uv venv -q --allow-existing --python 3.12 .venv-llm || { echo "VENV FAILED"; exit 1; }
uv pip install -q --python .venv-llm -r requirements-llm.txt --torch-backend auto || { echo "INSTALL FAILED"; exit 1; }
.venv-llm/bin/python -c "import vllm, torch, transformers; print('vllm', vllm.__version__, 'torch', torch.__version__, 'cuda', torch.version.cuda, 'transformers', transformers.__version__)" \
  || { echo "VLLM IMPORT FAILED"; exit 1; }
echo "== llm1 $PHASE (until $DEADLINE)"
FAIL=0
run_llm() {  # $1 request file: one process per model (unloaded at exit)
  for m in $(.venv-llm/bin/python llm1_host.py models "$1"); do
    .venv-llm/bin/python llm1_host.py requests --file "$1" --model "$m" --out-dir "gpu_job/llm1_out$V" --deadline "$DEADLINE" </dev/null 2>&1 \
      | tee -a "$FULL" | grep --line-buffered -E '^llm1 '
    [ "${PIPESTATUS[0]}" = 0 ] || { echo "llm1 $m FAILED: see $FULL"; FAIL=1; }
  done
}
case "$PHASE" in
  id|v6-id) run_llm gpu_job/llm1${V}_id_requests.jsonl
      tar czf "$RES" "gpu_job/llm1_out$V" "$LOG" "$FULL" ;;
  ans|v6-ans) if [ -f gpu_job/llm1${V}_pairs.json ]; then
         .venv-gpu/bin/python llm1_host.py rerank ${V:+--v6} --deadline "$DEADLINE" </dev/null 2>&1 | tee -a "$FULL" \
           | grep --line-buffered -E '^(Llm1|[a-z0-9.-]+: [0-9]+/|[a-z0-9.-]+ \{)'
         [ "${PIPESTATUS[0]}" = 0 ] || { echo "llm1 rerank FAILED: see $FULL"; FAIL=1; }
       fi
       [ -f gpu_job/llm1${V}_ans_requests.jsonl ] && run_llm gpu_job/llm1${V}_ans_requests.jsonl
       mkdir -p "gpu_job/llm1_out$V" "$RR"
       tar czf "$RES" --transform "s,^$RR,gpu_job/llm1_gpu$V," "gpu_job/llm1_out$V" "$RR" \
         $(ls gpu_job/out/llm1$V.json 2>/dev/null) "$LOG" "$FULL" ;;
  latency) for m in $(.venv-llm/bin/python -c "import llm1_host; print(' '.join(llm1_host.MODELS))"); do
             [ "$(date +%s)" -lt "$(date -d "$DEADLINE" +%s)" ] || { echo "llm1 latency $m: not run (deadline)"; continue; }
             .venv-llm/bin/python llm1_host.py latency --model "$m" </dev/null 2>&1 | tee -a "$FULL" | grep --line-buffered -E '^llm1 '
             [ "${PIPESTATUS[0]}" = 0 ] || { echo "llm1 latency $m FAILED: see $FULL"; FAIL=1; }
           done
           tar czf "$RES" $(ls gpu_job/out/llm1_lat_*.json 2>/dev/null) "$LOG" "$FULL" ;;
esac
[ "$FAIL" = 0 ] || echo "LLM1 $PHASE HAD ERRORS"
echo "== done: bring back $RES"
