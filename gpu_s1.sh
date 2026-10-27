#!/usr/bin/env bash
# GPU-1 session S1 on the host (MILESTONES GPU-1 item 10): bootstrap, anchors, report. Run from the unpacked job
# directory:  bash gpu_s1.sh   Output: about 20 lines of counts and pass / fail; details in gpu_job/out/.
set -uo pipefail
cd "$(dirname "$0")"
LOG=gpu_job/out/s1.log
source ./gpu_boot.sh
echo "== downloads (pinned revisions)"
.venv-gpu/bin/python - <<'PY'
import embed, json
from huggingface_hub import snapshot_download
rev = json.load(open("index/embeddings/granite/meta.json"))["revision"]
g, r = embed.LOCAL["granite"], embed.RERANK["gte-rr"]
for repo, sha in ((g["id"], rev), (embed.M3["id"], embed.M3["revision"]), (r["id"], r["revision"]), (r["code_id"], r["code_revision"])):
    snapshot_download(repo, revision=sha); print("ok", repo)
PY
echo "== anchors"
.venv-gpu/bin/python gpu.py --anchors --device cuda </dev/null 2>&1 | tee gpu_job/out/anchors.log | grep --line-buffered -E '^(granite|bge-m3|gte-rr|five|ANCHORS)'
rc=${PIPESTATUS[0]}; [ "$rc" = 0 ] || echo "ANCHORS FAILED (exit $rc): see gpu_job/out/anchors.log" 
tar czf gpu_job/s1_result.tgz -C gpu_job out
echo "== done: bring back gpu_job/s1_result.tgz"
