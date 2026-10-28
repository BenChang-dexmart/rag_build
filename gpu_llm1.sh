#!/usr/bin/env bash
# LLM-1 session on the host (MILESTONES LLM-1 items 5, 8, 11). Counts only.
#   id       LLM-ID requests (gpu_job/llm1_id_requests.jsonl), every model in turn, one process per model
#   ans      rerank pairs (gpu_job/llm1_pairs.json, .venv-gpu, as S5a) if shipped, then LLM-ANS requests if shipped
#   latency  item 8: one process per model holding the T48 models and the LLM, gpu_job/llm1_lat.json
# Run from the unpacked job directory: bash gpu_llm1.sh <id|ans|latency> <deadline, e.g. 2026-10-29T21:30+08:00>
set -uo pipefail
cd "$(dirname "$0")"
PHASE=${1:?give the phase: id, ans or latency}
DEADLINE=${2:?give the deadline, e.g. 2026-10-29T21:30+08:00}
case "$PHASE" in id|ans|latency) ;; *) echo "usage: $0 <id|ans|latency> <deadline>"; exit 1 ;; esac
LOG=gpu_job/out/llm1_$PHASE.log
FULL=gpu_job/out/llm1_${PHASE}_full.log
export VLLM_NO_USAGE_STATS=1 DO_NOT_TRACK=1 HF_HUB_DISABLE_TELEMETRY=1  # no usage stats or telemetry (also set in llm1_host.py)
source ./gpu_boot.sh  # .venv-gpu (reranker), CUDA check
echo "== llm venv"
uv venv -q --allow-existing --python 3.12 .venv-llm || { echo "VENV FAILED"; exit 1; }
uv pip install -q --python .venv-llm -r requirements-llm.txt --torch-backend auto || { echo "INSTALL FAILED"; exit 1; }
.venv-llm/bin/python -c "import vllm, torch, transformers; print('vllm', vllm.__version__, 'torch', torch.__version__, 'cuda', torch.version.cuda, 'transformers', transformers.__version__)" \
  || { echo "VLLM IMPORT FAILED"; exit 1; }
echo "== llm1 $PHASE (until $DEADLINE)"
FAIL=0
run_llm() {  # $1 request file: one process per model (unloaded at exit)
  for m in $(.venv-llm/bin/python llm1_host.py models "$1"); do
    .venv-llm/bin/python llm1_host.py requests --file "$1" --model "$m" --deadline "$DEADLINE" </dev/null 2>&1 \
      | tee -a "$FULL" | grep --line-buffered -E '^llm1 '
    [ "${PIPESTATUS[0]}" = 0 ] || { echo "llm1 $m FAILED: see $FULL"; FAIL=1; }
  done
}
case "$PHASE" in
  id) run_llm gpu_job/llm1_id_requests.jsonl
      tar czf gpu_job/llm1_id_result.tgz gpu_job/llm1_out gpu_job/out/llm1_id.log "$FULL" ;;
  ans) if [ -f gpu_job/llm1_pairs.json ]; then
         .venv-gpu/bin/python llm1_host.py rerank --deadline "$DEADLINE" </dev/null 2>&1 | tee -a "$FULL" \
           | grep --line-buffered -E '^(Llm1|[a-z0-9.-]+: [0-9]+/|[a-z0-9.-]+ \{)'
         [ "${PIPESTATUS[0]}" = 0 ] || { echo "llm1 rerank FAILED: see $FULL"; FAIL=1; }
       fi
       [ -f gpu_job/llm1_ans_requests.jsonl ] && run_llm gpu_job/llm1_ans_requests.jsonl
       mkdir -p gpu_job/llm1_out index/gpu
       tar czf gpu_job/llm1_ans_result.tgz --transform 's,^index/gpu,gpu_job/llm1_gpu,' gpu_job/llm1_out index/gpu \
         $(ls gpu_job/out/llm1.json 2>/dev/null) gpu_job/out/llm1_ans.log "$FULL" ;;
  latency) for m in $(.venv-llm/bin/python -c "import llm1_host; print(' '.join(llm1_host.MODELS))"); do
             [ "$(date +%s)" -lt "$(date -d "$DEADLINE" +%s)" ] || { echo "llm1 latency $m: not run (deadline)"; continue; }
             .venv-llm/bin/python llm1_host.py latency --model "$m" </dev/null 2>&1 | tee -a "$FULL" | grep --line-buffered -E '^llm1 '
             [ "${PIPESTATUS[0]}" = 0 ] || { echo "llm1 latency $m FAILED: see $FULL"; FAIL=1; }
           done
           tar czf gpu_job/llm1_lat_result.tgz $(ls gpu_job/out/llm1_lat_*.json 2>/dev/null) gpu_job/out/llm1_latency.log "$FULL" ;;
esac
[ "$FAIL" = 0 ] || echo "LLM1 $PHASE HAD ERRORS"
echo "== done: bring back gpu_job/llm1_${PHASE/latency/lat}_result.tgz"
