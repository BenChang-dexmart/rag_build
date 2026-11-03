#!/usr/bin/env bash
# MVP-4 item 5 on the GPU host: the sealed questions on the dev pick (qwen3.6-27b, top 10). gpu_mvp3.sh (embed, gemma
# product ID, mxbai rerank) on sealed/questions.jsonl, then requests, the LLM and the answers on the host. Counts only.
# HW-1 item 3 (survivors on sealed): MODELS="a b c" ROUTE=rule TIER=48 (rule route, no gemma, vLLM pool capped).
# PARITY=1 first runs DEMO-1 item 5 on the dev questions (needs the dev job unpacked in the same directory).
# Run from the unpacked job directory: bash gpu_mvp4_sealed.sh <deadline, e.g. 2026-11-02T23:00+08:00>
set -uo pipefail
cd "$(dirname "$0")"
DEADLINE=${1:?give the deadline, e.g. 2026-11-02T23:00+08:00}
MODELS=${MODELS:-qwen3.6-27b} K=10  # MVP-4 item 4 pick on dev (eval/results/MVP4_dev_score.json)
mkdir -p gpu_job/out
LOG=gpu_job/out/mvp4_sealed.log
FULL=gpu_job/out/mvp4_sealed_full.log
exec > >(tee "$LOG") 2>&1
FAIL=0
if [ "${PARITY:-0}" = 1 ]; then  # dev questions only; runs before DEXRAG_QFILE points at the sealed file
  echo "== DEMO-1 parity (live T48 on the GPU, replay of dev run12)"
  env -u DEXRAG_QFILE DEXRAG_MVP=3 HF_HUB_OFFLINE=1 .venv-llm/bin/python demo/parity.py --device cuda \
    --replay gpu_job/mvp4_out_run12/qwen3.6-27b.jsonl --requests gpu_job/mvp4_requests_run12.jsonl \
    </dev/null 2>&1 | tee -a "$FULL" | grep --line-buffered -E '^parity'
  cp demo/parity_result.json gpu_job/out/demo_parity.json 2>/dev/null || { echo "DEMO PARITY FAILED: see $FULL"; FAIL=1; }
fi
export DEXRAG_QFILE="$PWD/sealed/questions.jsonl"
[ -s "$DEXRAG_QFILE" ] || { echo "== STOPPED: no sealed/questions.jsonl"; exit 1; }
[ "${ROUTE:-}" = rule ] && export SKIP_ID=1 DEXRAG_ROUTE=rule  # HW-1: no gemma on the host
bash gpu_mvp3.sh "$DEADLINE" | tee gpu_job/out/mvp3_outer.log
grep -q "== MVP3 OK" gpu_job/out/mvp3_outer.log || { echo "== SEALED STOPPED: the retrieval part had errors"; exit 1; }
export PATH="$HOME/.local/bin:$PATH" VLLM_NO_USAGE_STATS=1 DO_NOT_TRACK=1 HF_HUB_DISABLE_TELEMETRY=1 VLLM_USE_FLASHINFER_SAMPLER=0
echo "== answer requests"
DEXRAG_MVP=3 HF_HUB_OFFLINE=1 .venv-gpu/bin/python mvp4.py requests --models $MODELS --ks "$K" </dev/null 2>&1 | tee -a "$FULL" | grep --line-buffered -E '^mvp4 '
[ "${PIPESTATUS[0]}" = 0 ] || { echo "== SEALED STOPPED: requests failed"; exit 1; }
for m in $MODELS; do  # one model failing does not stop the others
  echo "== answers $m"
  env -u DEXRAG_MVP .venv-llm/bin/python llm1_host.py requests --file gpu_job/mvp4_requests.jsonl --model "$m" \
    --out-dir gpu_job/mvp4_out --max-len 32768 --batch 8 ${TIER:+--tier "$TIER"} --deadline "$DEADLINE" </dev/null 2>&1 \
    | tee -a "$FULL" | grep --line-buffered -E '^llm1 '
  [ "${PIPESTATUS[0]}" = 0 ] || { echo "ANSWERS $m FAILED: see $FULL"; FAIL=1; }
done
DEXRAG_MVP=3 HF_HUB_OFFLINE=1 .venv-gpu/bin/python mvp4.py answers </dev/null 2>&1 | tee -a "$FULL" | grep --line-buffered -E '^mvp4 '
[ "${PIPESTATUS[0]}" = 0 ] || { echo "== SEALED STOPPED: answers build failed"; exit 1; }
tar czf gpu_job/mvp4_sealed_result.tgz eval/results/MVP4_sealed_answers.jsonl gpu_job/mvp3_out gpu_job/out
[ "$FAIL" = 0 ] && echo "== SEALED OK" || echo "== SEALED HAD ERRORS"
echo "== done: bring back gpu_job/mvp4_sealed_result.tgz"
