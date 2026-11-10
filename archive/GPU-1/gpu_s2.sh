#!/usr/bin/env bash
# GPU-1 session S2 on the host (MILESTONES GPU-1 items 3, 4, 7, 10): new-lane vectors, measurements of every dense
# model and reranker, smoke checks. Run from the unpacked job directory: bash gpu_s2.sh
set -uo pipefail
cd "$(dirname "$0")"
LOG=gpu_job/out/s2.log
source ./gpu_boot.sh
echo "== downloads (pinned revisions)"
.venv-gpu/bin/python - <<'PY'
import embed, gpu, json
from huggingface_hub import snapshot_download
reps = [(embed.LOCAL[m]["id"], json.load(open(f"index/embeddings/{m}/meta.json"))["revision"]) for m in gpu.STORED_DENSE]
reps += [(c["id"], c["revision"]) for c in embed.GPU_DENSE.values()] + [(c["id"], c["revision"]) for c in embed.CAUSAL.values()]
reps += [(embed.RERANK[m]["id"], embed.RERANK[m]["revision"]) for m in ("gte-rr", "bge-rr-m3")]
reps += [(embed.RERANK["gte-rr"]["code_id"], embed.RERANK["gte-rr"]["code_revision"])]
for repo, sha in reps:
    snapshot_download(repo, revision=sha); print("ok", repo, flush=True)
PY
echo "== s2"
.venv-gpu/bin/python gpu.py --s2 --device cuda </dev/null 2>&1 | tee gpu_job/out/s2_full.log | grep --line-buffered -E '^(embed|dense|rerank|S2|qwen3)'
rc=${PIPESTATUS[0]}; [ "$rc" = 0 ] || echo "S2 HAD ERRORS (exit $rc): see gpu_job/out/s2_full.log"
tar czf gpu_job/s2_result.tgz gpu_job/out index/gpu
echo "== done: bring back gpu_job/s2_result.tgz"
