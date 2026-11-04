#!/usr/bin/env bash
# DEMO-1 one-click start (laptop): boot the AWS GPU, upload the demo pack, start gpu_demo.sh, forward port 8800,
# open the page. Stop everything with demo_down.sh. Steps as docs/GPU-RUNBOOK.md "DEMO-1 當天".
set -euo pipefail
cd "$(dirname "$0")"
ID=i-0c69a8517c63b94f1
AWS=(aws --profile isaac --region ap-northeast-1)
KEY=~/.ssh/isaac_gpu
SSH=(ssh -p 2222 -i "$KEY" -o StrictHostKeyChecking=accept-new -o ServerAliveInterval=30 -o ConnectTimeout=10 ubuntu@localhost)
RUN=/tmp/dexmart-demo  # local pid and log files of the two tunnels
MODEL=${MODEL:-qwen3.6-27b-int4} TIER=${TIER:-48}
PACK=gpu_job/mvp3_job.tgz
mkdir -p "$RUN"
[ -s "$PACK" ] || { echo "沒有 $PACK：請 claude_2 先打包（DEXRAG_MVP=3 python3 mvp3_gpu.py pack）"; exit 1; }

echo "== 1/6 開機（開始計費，約 US\$3.3/小時；結束請執行 demo_down.sh）"
"${AWS[@]}" ec2 start-instances --instance-ids "$ID" >/dev/null
"${AWS[@]}" ec2 wait instance-running --instance-ids "$ID"
echo "   等主機的 SSM 上線…"
until [ "$("${AWS[@]}" ssm describe-instance-information --filters "Key=InstanceIds,Values=$ID" \
          --query 'InstanceInformationList[0].PingStatus' --output text 2>/dev/null)" = Online ]; do sleep 5; done
"${AWS[@]}" ssm send-command --instance-ids "$ID" --document-name AWS-RunShellScript \
  --parameters 'commands=["systemctl start ssh"]' >/dev/null 2>&1 || true  # ssh may be off after boot

echo "== 2/6 開 SSH 通道（本機 2222）"
if ! [ -f "$RUN/ssh22.pid" ] || ! kill -0 "$(cat "$RUN/ssh22.pid")" 2>/dev/null; then
  nohup "${AWS[@]}" ssm start-session --target "$ID" --document-name AWS-StartPortForwardingSession \
    --parameters 'portNumber=22,localPortNumber=2222' > "$RUN/ssh22.log" 2>&1 &
  echo $! > "$RUN/ssh22.pid"
fi
for i in $(seq 1 30); do "${SSH[@]}" true 2>/dev/null && break; sleep 3; done
"${SSH[@]}" true 2>/dev/null || { echo "SSH 連不上。請在 SSM shell 執行一次：sudo systemctl enable --now ssh，再重跑本腳本"; exit 1; }

echo "== 3/6 上傳 DEMO 包（主機已有相同的包就略過）"
want=$(sha256sum "$PACK" | cut -d' ' -f1)
have=$("${SSH[@]}" "sha256sum ~/mvp3_job.tgz 2>/dev/null | cut -d' ' -f1" || true)
[ "$want" = "$have" ] || scp -P 2222 -i "$KEY" -o ServerAliveInterval=30 "$PACK" ubuntu@localhost:

echo "== 4/6 啟動 $MODEL（${TIER} GB 級距）"
"${SSH[@]}" "pgrep -f '[d]emo/server.py' >/dev/null && echo '   已在執行' || { mkdir -p ~/rag && tar xzf ~/mvp3_job.tgz -C ~/rag && cd ~/rag && (nohup bash gpu_demo.sh $MODEL $TIER > ~/demo.log 2>&1 &) ; }"

echo "== 5/6 等頁面就緒（約 5–10 分鐘）"
t0=$(date +%s)
until "${SSH[@]}" "grep -q '^ready' ~/demo.log"; do
  "${SSH[@]}" "grep -qE 'exited before becoming ready|Traceback' ~/demo.log" && { echo "啟動失敗，最後幾行："; "${SSH[@]}" "tail -15 ~/demo.log"; exit 1; }
  printf '\r   已等 %d 秒' $(( $(date +%s) - t0 )); sleep 10
done
echo; "${SSH[@]}" "grep '^ready' ~/demo.log"

echo "== 6/6 開頁面通道（本機 8800）並開瀏覽器"
if ! [ -f "$RUN/web.pid" ] || ! kill -0 "$(cat "$RUN/web.pid")" 2>/dev/null; then
  nohup ssh -N -L 8800:127.0.0.1:8800 "${SSH[@]:1}" > "$RUN/web.log" 2>&1 &  # options must come before the host
  echo $! > "$RUN/web.pid"
fi
for i in $(seq 1 20); do curl -fs -o /dev/null http://localhost:8800/ && break; sleep 1; done
xdg-open http://localhost:8800 >/dev/null 2>&1 || true
echo "== 完成：http://localhost:8800 。先把 10 題範例各點一次暖機。結束請執行 demo_down.sh"
