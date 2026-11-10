#!/usr/bin/env bash
# Decision 22.7 on the GPU host: corpus_v3 MVP index (T48). bge-m3 dense + m3-colbert (embed.py on CUDA), mxbai-rr-large
# gemma4-26b-moe product ID of every dev question, then mxbai-rr-large over the top 50 under the rule and gemma routes. Counts only on screen.
# Run from the unpacked job directory: bash gpu_mvp3.sh <deadline, e.g. 2026-11-02T21:30+08:00>
set -uo pipefail
cd "$(dirname "$0")"
DEADLINE=${1:?give the deadline, e.g. 2026-11-02T21:30+08:00}
LOG=gpu_job/out/mvp3.log
FULL=gpu_job/out/mvp3_full.log
source ./gpu_boot.sh
export DEXRAG_MVP=3 DEXRAG_DEVICE=cuda VLLM_NO_USAGE_STATS=1 DO_NOT_TRACK=1 HF_HUB_DISABLE_TELEMETRY=1 VLLM_USE_FLASHINFER_SAMPLER=0
FAIL=0
echo "== downloads (pinned revisions)"
.venv-gpu/bin/python - <<'PY' || { echo "DOWNLOAD FAILED"; exit 1; }
import embed
from huggingface_hub import snapshot_download
rr = embed.CAUSAL["mxbai-rr-large"]
for repo, sha in ((embed.M3["id"], embed.M3["revision"]), (rr["id"], rr["revision"])):
    snapshot_download(repo, revision=sha); print("ok", repo, flush=True)
PY
echo "== embed (bge-m3 dense, then m3 sparse + colbert)"
for m in bge-m3 m3; do
  HF_HUB_OFFLINE=1 .venv-gpu/bin/python embed.py --model "$m" </dev/null 2>&1 | tee -a "$FULL" \
    | grep --line-buffered -E '^(documents|queries|query|document|dense check|m3|prompts|stored|wrote)'
  [ "${PIPESTATUS[0]}" = 0 ] || { echo "EMBED $m FAILED: see $FULL"; FAIL=1; break; }
done
echo "== product ID (gemma4-26b-moe)"
[ -f /usr/include/python3.12/Python.h ] || { sudo apt-get update -qq && sudo DEBIAN_FRONTEND=noninteractive apt-get install -y -qq python3.12-dev >/dev/null; } \
  || { echo "PYTHON3.12-DEV INSTALL FAILED"; FAIL=1; }
uv venv -q --allow-existing --python 3.12 .venv-llm && uv pip install -q --python .venv-llm -r requirements-llm.txt --torch-backend auto \
  || { echo "LLM VENV FAILED"; FAIL=1; }
if [ "${SKIP_ID:-0}" = 1 ]; then echo "skipped (SKIP_ID=1: rule route)"; else  # HW-1: no gemma
env -u DEXRAG_MVP .venv-llm/bin/python llm1_host.py requests --file gpu_job/mvp3_id_requests.jsonl --model gemma4-26b-moe \
  --out-dir gpu_job/mvp3_out --deadline "$DEADLINE" </dev/null 2>&1 | tee -a "$FULL" | grep --line-buffered -E '^llm1 '
[ "${PIPESTATUS[0]}" = 0 ] || { echo "PRODUCT ID FAILED: see $FULL"; FAIL=1; }
fi
if [ -s index_mvp3/embeddings/m3-colbert/scores.jsonl ]; then  # gemma runs first: rerank scores the rule-route and gemma-route top 50
  echo "== rerank (mxbai-rr-large, top 50)"
  HF_HUB_OFFLINE=1 .venv-gpu/bin/python mvp3_gpu.py rerank --deadline "$DEADLINE" </dev/null 2>&1 | tee -a "$FULL" | grep --line-buffered -E '^mvp3 '
  [ "${PIPESTATUS[0]}" = 0 ] || { echo "RERANK FAILED: see $FULL"; FAIL=1; }
fi
mkdir -p index_mvp3/gpu gpu_job/mvp3_out
tar czf gpu_job/mvp3_result.tgz index_mvp3/embeddings index_mvp3/gpu gpu_job/mvp3_out gpu_job/out
[ "$FAIL" = 0 ] && echo "== MVP3 OK" || echo "== MVP3 HAD ERRORS"
echo "== done: bring back gpu_job/mvp3_result.tgz"
