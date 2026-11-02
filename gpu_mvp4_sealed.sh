#!/usr/bin/env bash
# MVP-4 item 5 on the GPU host: the sealed 150 on the dev pick (qwen3.6-27b, top 10). gpu_mvp3.sh (embed, gemma product
# ID, mxbai rerank) on sealed/questions.jsonl, then requests, the LLM and the answers on the host. Counts only on screen.
# Run from the unpacked job directory: bash gpu_mvp4_sealed.sh <deadline, e.g. 2026-11-02T23:00+08:00>
set -uo pipefail
cd "$(dirname "$0")"
DEADLINE=${1:?give the deadline, e.g. 2026-11-02T23:00+08:00}
MODEL=qwen3.6-27b K=10  # MVP-4 item 4 pick on dev (eval/results/MVP4_dev_score.json)
mkdir -p gpu_job/out
LOG=gpu_job/out/mvp4_sealed.log
FULL=gpu_job/out/mvp4_sealed_full.log
exec > >(tee "$LOG") 2>&1
export DEXRAG_QFILE="$PWD/sealed/questions.jsonl"
[ -s "$DEXRAG_QFILE" ] || { echo "== STOPPED: no sealed/questions.jsonl"; exit 1; }
bash gpu_mvp3.sh "$DEADLINE" | tee gpu_job/out/mvp3_outer.log
grep -q "== MVP3 OK" gpu_job/out/mvp3_outer.log || { echo "== SEALED STOPPED: the retrieval part had errors"; exit 1; }
export PATH="$HOME/.local/bin:$PATH" VLLM_NO_USAGE_STATS=1 DO_NOT_TRACK=1 HF_HUB_DISABLE_TELEMETRY=1 VLLM_USE_FLASHINFER_SAMPLER=0
echo "== answer requests"
DEXRAG_MVP=3 HF_HUB_OFFLINE=1 .venv-gpu/bin/python mvp4.py requests --models "$MODEL" --ks "$K" </dev/null 2>&1 | tee -a "$FULL" | grep --line-buffered -E '^mvp4 '
[ "${PIPESTATUS[0]}" = 0 ] || { echo "== SEALED STOPPED: requests failed"; exit 1; }
echo "== answers $MODEL"
env -u DEXRAG_MVP .venv-llm/bin/python llm1_host.py requests --file gpu_job/mvp4_requests.jsonl --model "$MODEL" \
  --out-dir gpu_job/mvp4_out --max-len 32768 --batch 8 --deadline "$DEADLINE" </dev/null 2>&1 | tee -a "$FULL" | grep --line-buffered -E '^llm1 '
[ "${PIPESTATUS[0]}" = 0 ] || { echo "== SEALED STOPPED: answers failed"; exit 1; }
DEXRAG_MVP=3 HF_HUB_OFFLINE=1 .venv-gpu/bin/python mvp4.py answers </dev/null 2>&1 | tee -a "$FULL" | grep --line-buffered -E '^mvp4 '
[ "${PIPESTATUS[0]}" = 0 ] || { echo "== SEALED STOPPED: answers build failed"; exit 1; }
tar czf gpu_job/mvp4_sealed_result.tgz eval/results/MVP4_sealed_answers.jsonl gpu_job/mvp3_out gpu_job/out
echo "== SEALED OK"
echo "== done: bring back gpu_job/mvp4_sealed_result.tgz"
