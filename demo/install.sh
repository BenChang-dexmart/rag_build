#!/usr/bin/env bash
# DEMO-1, on the GPU host (called by demo_up.sh after unpacking the pack into ~/rag):
#   bash ~/rag/demo/install.sh "<pack sha> <model> <tier>" <model> <tier>
# Stops any earlier demo, installs the boot service dexmart-demo and records the installed pack.
# A file, not an inline ssh command: pkill -f would match an inline command line that names gpu_demo.sh.
set -euo pipefail
tag=$1 model=$2 tier=$3
sudo systemctl stop dexmart-demo 2>/dev/null || true
pkill -f '[g]pu_demo.sh' || true
pkill -f '[v]llm serve' || true
pkill -f '[d]emo/server.py' || true
for i in $(seq 1 30); do pgrep -f '[v]llm serve|[d]emo/server.py' >/dev/null || break; sleep 1; done
sudo tee /etc/systemd/system/dexmart-demo.service >/dev/null <<UNIT
[Unit]
Description=Dexmart DEMO-1 (vLLM + demo/server.py on 127.0.0.1:8800)
After=network-online.target
[Service]
User=ubuntu
WorkingDirectory=/home/ubuntu/rag
ExecStart=/bin/bash gpu_demo.sh $model $tier
StandardOutput=truncate:/home/ubuntu/demo.log
StandardError=inherit
[Install]
WantedBy=multi-user.target
UNIT
sudo systemctl daemon-reload
sudo systemctl enable dexmart-demo
rm -f ~/mvp3_job.tgz
echo "$tag" > ~/rag/.demo_pack
echo "installed: $tag"
