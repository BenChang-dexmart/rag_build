#!/usr/bin/env bash
# Host only. Invoked inside the self-stopping rehearsal parent.
set -euo pipefail
[ "$HOME" = /home/ubuntu ] || { echo 'host switch requires /home/ubuntu'; exit 1; }
if [ "${1:-}" = --rollback ]; then
  [ -d /home/ubuntu/rag_c4ee2ec ] && [ ! -e /home/ubuntu/rag_2997be4_rollback ]
  sudo systemctl stop dexmart-demo || true
  if [ -e /home/ubuntu/rag ]; then
    mv /home/ubuntu/rag /home/ubuntu/rag_2997be4_rollback
  fi
  mv /home/ubuntu/rag_c4ee2ec /home/ubuntu/rag
  sudo rm -f /etc/systemd/system/dexmart-demo.service.d/demo2997.conf
  bash /home/ubuntu/rag/demo/install.sh "$(cat /home/ubuntu/rag/.demo_pack)" qwen3.6-27b-int4 40
  sudo systemctl reset-failed dexmart-demo
  sudo systemctl start dexmart-demo
  exit
fi
[ "$#" = 1 ] || { echo 'usage: demo_switch_host.sh <results-directory> | --rollback'; exit 2; }
results=$1
[ -d "$results" ]
script_path=$(realpath "$0")
switched=0
finish_switch() {
  status=$?
  trap - EXIT INT TERM
  if [ "$status" -ne 0 ] && [ "$switched" = 1 ]; then
    # A separate invocation preserves errexit inside the rollback path.
    if bash "$script_path" --rollback >"$results/rollback.log" 2>&1; then
      echo 'rollback=done' >"$results/rollback.txt"
    else
      echo 'rollback=failed' >"$results/rollback.txt"
    fi
  fi
  exit "$status"
}
trap finish_switch EXIT
trap 'exit 143' TERM
trap 'exit 130' INT
[ -d /home/ubuntu/rag ] && [ ! -L /home/ubuntu/rag ]
[ ! -e /home/ubuntu/rag_c4ee2ec ] && [ ! -e /home/ubuntu/rag_2997be4_new ]
[ -f /home/ubuntu/demo_2997be4_upload/mvp3_job_demo_2997be4.tgz ]
[ -x /home/ubuntu/rag/.venv-llm/bin/python ] && [ -d /home/ubuntu/rag/.venv-gpu ]
[ -f /home/ubuntu/fact4/index_fact4/chunks.jsonl ]
case "$(cat /home/ubuntu/rag/.demo_pack)" in
  ae2582fa*) ;;
  *) echo 'unexpected installed rollback pack; refusing switch'; exit 1 ;;
esac
# Check before extraction, preserving rollback/Fact-4 and allowing 8 GiB for
# the one-time live cache. No venv or embedding tree is duplicated.
free_bytes=$(df -B1 --output=avail /home/ubuntu | tail -n 1 | tr -d ' ')
unpacked_bytes=$(python3 - <<'PY'
import tarfile
with tarfile.open('/home/ubuntu/demo_2997be4_upload/mvp3_job_demo_2997be4.tgz') as t:
    print(sum(m.size for m in t))
PY
)
need_bytes=$((unpacked_bytes + 8 * 1024 * 1024 * 1024))
printf 'free_bytes=%s\nunpacked_bytes=%s\ncache_reserve_bytes=8589934592\nrequired_bytes=%s\n' \
  "$free_bytes" "$unpacked_bytes" "$need_bytes" >"$results/disk.txt"
[ "$free_bytes" -ge "$need_bytes" ] || { echo 'insufficient free disk; rollback retained'; exit 1; }
# Reject traversal, links and special files before extraction.
python3 - <<'PY'
from pathlib import PurePosixPath
import tarfile
with tarfile.open('/home/ubuntu/demo_2997be4_upload/mvp3_job_demo_2997be4.tgz') as t:
    names = set()
    for m in t:
        p = PurePosixPath(m.name)
        if not m.isfile() or p.is_absolute() or '..' in p.parts or m.name in names:
            raise ValueError('unsafe pack member')
        names.add(m.name)
PY
mkdir /home/ubuntu/rag_2997be4_new
tar xzf /home/ubuntu/demo_2997be4_upload/mvp3_job_demo_2997be4.tgz -C /home/ubuntu/rag_2997be4_new
python3 - <<'PY'
import sys
sys.path.insert(0, '/home/ubuntu/demo_2997be4_upload')
import demo_switch
demo_switch.verify_pack('/home/ubuntu/rag_2997be4_new')
PY
# Stop the boot service before allocating the encoder; clear failed state.
sudo systemctl stop dexmart-demo
sudo systemctl reset-failed dexmart-demo
# Existing virtual environments may have absolute shebangs pointing at ~/rag.
# Move the directory intact and link to it from the new installation.
mv /home/ubuntu/rag /home/ubuntu/rag_c4ee2ec
switched=1
mv /home/ubuntu/rag_2997be4_new /home/ubuntu/rag
ln -s /home/ubuntu/rag_c4ee2ec/.venv-llm /home/ubuntu/rag/.venv-llm
ln -s /home/ubuntu/rag_c4ee2ec/.venv-gpu /home/ubuntu/rag/.venv-gpu
cd /home/ubuntu/rag
unset PYTHONPATH PYTHONHOME DEXRAG_QFILE DEXRAG_REASON DEXRAG_GRAPH DEXRAG_GRAPH2 DEXRAG_GRAPH2_FACT DEXRAG_REASON_THINK
export DEXRAG_MVP=3 HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 PYTHONDONTWRITEBYTECODE=1
export DEXRAG_ROUTE=rule DEXRAG_TWIN=0
.venv-llm/bin/python demo_switch.py prepare-index /home/ubuntu/rag /home/ubuntu/fact4/index_fact4 "$results/index_proof.json"
pack_sha=$(sha256sum /home/ubuntu/demo_2997be4_upload/mvp3_job_demo_2997be4.tgz | cut -d' ' -f1)
bash demo/install.sh "$pack_sha qwen3.6-27b-int4 40" qwen3.6-27b-int4 40
# 2997be4 defaults TWIN to 1, but the measured Fact-4 run used TWIN=0.
# Keep that setting across boot without editing the pinned runtime files.
sudo mkdir -p /etc/systemd/system/dexmart-demo.service.d
sudo tee /etc/systemd/system/dexmart-demo.service.d/demo2997.conf >/dev/null <<'UNIT'
[Service]
Environment=DEXRAG_TWIN=0 DEXRAG_ROUTE=rule HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
UnsetEnvironment=DEXRAG_REASON DEXRAG_GRAPH DEXRAG_GRAPH2 DEXRAG_GRAPH2_FACT DEXRAG_REASON_THINK DEXRAG_QFILE DEMO_REPLAY PYTHONPATH PYTHONHOME
UNIT
sudo systemctl daemon-reload
sudo systemctl reset-failed dexmart-demo
systemctl is-enabled dexmart-demo >"$results/service-enabled.txt"
systemctl show dexmart-demo -p Environment -p UnsetEnvironment -p FragmentPath -p DropInPaths >"$results/service-environment.txt"
# Preserve disk numbers after cache preparation as well.
df -B1 /home/ubuntu >>"$results/disk.txt"
