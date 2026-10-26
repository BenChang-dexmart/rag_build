# GPU-1 host bootstrap (MILESTONES GPU-1 item 10), sourced by gpu_s1.sh / gpu_s2.sh / gpu_s3.sh: uv, Python 3.12 venv,
# pinned packages, CUDA check. Expects $LOG set and the job directory as the current directory.
mkdir -p gpu_job/out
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
