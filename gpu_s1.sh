#!/usr/bin/env bash
# GPU-1 session S1 on the host (MILESTONES GPU-1 item 10): bootstrap, anchors, report. Run from the unpacked job
# directory:  bash gpu_s1.sh   Output: about 20 lines of counts and pass / fail; details in gpu_job/out/.
set -uo pipefail
cd "$(dirname "$0")"
mkdir -p gpu_job/out
LOG=gpu_job/out/s1.log
exec > >(tee "$LOG") 2>&1
echo "== host"; nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv,noheader; df -h --output=avail / | tail -1
if ! command -v uv >/dev/null 2>&1 && [ ! -x "$HOME/.local/bin/uv" ]; then
  echo "== uv"; curl -LsSf https://astral.sh/uv/install.sh | sh >/dev/null || { echo "UV FAILED"; exit 1; }
fi
export PATH="$HOME/.local/bin:$PATH"
uv --version
echo "== venv"
uv venv -q --allow-existing --python 3.12 .venv-gpu || { echo "VENV FAILED"; exit 1; }  # item 10: Python 3.12
# item 10: torch built for driver 580 / CUDA 12.x; torch 2.14.1 has cp312 wheels on cu126 (none on cu128)
uv pip install -q --python .venv-gpu -r requirements-gpu.txt --index-url https://download.pytorch.org/whl/cu126 \
  --extra-index-url https://pypi.org/simple --index-strategy unsafe-best-match || { echo "INSTALL FAILED"; exit 1; }
.venv-gpu/bin/python -c "import sys, torch; print('python', sys.version.split()[0], 'torch', torch.__version__, 'cuda', torch.version.cuda); sys.exit(0 if torch.cuda.is_available() else 1)" \
  || { echo "CUDA NOT AVAILABLE"; exit 1; }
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
.venv-gpu/bin/python gpu.py --anchors --device cuda </dev/null 2>&1 | tee gpu_job/out/anchors.log | grep -E '^(granite|bge-m3|gte-rr|five|ANCHORS)'
rc=${PIPESTATUS[0]}; [ "$rc" = 0 ] || echo "ANCHORS FAILED (exit $rc): see gpu_job/out/anchors.log" 
tar czf gpu_job/s1_result.tgz -C gpu_job out
echo "== done: bring back gpu_job/s1_result.tgz"
