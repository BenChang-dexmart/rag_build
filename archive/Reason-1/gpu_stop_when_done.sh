#!/usr/bin/env bash
# Stop the GPU host once the host-side chain writes ~/chain.done (or the host is already down),
# then wait until EC2 reports "stopped" and print the stop time in Taiwan time.
# Run in the background on the laptop: bash gpu_stop_when_done.sh
set -uo pipefail
ID=i-0c69a8517c63b94f1
state() { /home/ben/.local/bin/aws --profile isaac --region ap-northeast-1 ec2 describe-instances --instance-ids "$ID" --query 'Reservations[0].Instances[0].State.Name' --output text; }
while true; do
  s=$(state)
  [ "$s" = stopped ] && break
  if ssh -p 2222 -i ~/.ssh/isaac_gpu -o ConnectTimeout=10 ubuntu@localhost 'test -e ~/chain.done' 2>/dev/null; then break; fi
  sleep 60
done
# Fetch results first (the host is unreachable once stopped). Sealed-set outputs stay outside the repo.
O=/data/Dexmart/rag/gpu_job/reason1_out/night_2026-11-05
mkdir -p "$O" /data/graph1-sealed/runs /data/graph2-sealed/runs /data/graph4-sealed/runs
scp -q -P 2222 -i ~/.ssh/isaac_gpu "ubuntu@localhost:rag/gpu_job/reason1_out/ai_dev_off_*_g*" "$O"/ 2>/dev/null
scp -q -P 2222 -i ~/.ssh/isaac_gpu "ubuntu@localhost:rag/gpu_job/reason1_out/dev_g3_off_*" "$O"/ 2>/dev/null
scp -q -P 2222 -i ~/.ssh/isaac_gpu "ubuntu@localhost:rag/gpu_job/reason1_out/sealed_g1_*" /data/graph1-sealed/runs/ 2>/dev/null
scp -q -P 2222 -i ~/.ssh/isaac_gpu "ubuntu@localhost:rag/gpu_job/reason1_out/sealed_g2_*" /data/graph2-sealed/runs/ 2>/dev/null
scp -q -P 2222 -i ~/.ssh/isaac_gpu "ubuntu@localhost:rag/gpu_job/reason1_out/sealed_g4_*" /data/graph4-sealed/runs/ 2>/dev/null
scp -q -P 2222 -i ~/.ssh/isaac_gpu "ubuntu@localhost:run_*.log" "ubuntu@localhost:chain*.log" "$O"/ 2>/dev/null
/home/ben/.local/bin/aws --profile isaac --region ap-northeast-1 ec2 stop-instances --instance-ids "$ID" >/dev/null
/home/ben/.local/bin/aws --profile isaac --region ap-northeast-1 ec2 wait instance-stopped --instance-ids "$ID"
echo "state=$(state) at $(TZ=Asia/Taipei date '+%Y-%m-%d %H:%M') 台灣時間"
