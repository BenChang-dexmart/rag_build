#!/usr/bin/env bash
# DEMO-1 one-click stop (laptop): stop the demo, delete company data on the host (keeps .venv-gpu, .venv-llm and the
# model cache), close the tunnels, stop the instance.
set -uo pipefail
ID=i-0c69a8517c63b94f1
AWS=(aws --profile isaac --region ap-northeast-1)
SSH=(ssh -p 2222 -i ~/.ssh/isaac_gpu -o StrictHostKeyChecking=accept-new -o ConnectTimeout=10 ubuntu@localhost)
RUN=/tmp/dexmart-demo

echo "== 1/3 停止 DEMO 並刪除主機上的公司資料"
if "${SSH[@]}" true 2>/dev/null; then
  "${SSH[@]}" 'pkill -f "[g]pu_demo.sh"; pkill -f "[v]llm serve"; pkill -f "[d]emo/server.py"; sleep 3;
    find /home/ubuntu/rag -mindepth 1 -maxdepth 1 ! -name .venv-gpu ! -name .venv-llm -exec rm -rf {} + ;
    rm -f /home/ubuntu/mvp3_job.tgz /home/ubuntu/demo.log; ls -a /home/ubuntu/rag'
else
  echo "   SSH 連不上：跳過刪資料。下次開機請先執行 demo_down.sh，或在 SSM shell 手動刪除 ~/rag"
fi

echo "== 2/3 關閉本機通道"
for f in web ssh22; do [ -f "$RUN/$f.pid" ] && kill "$(cat "$RUN/$f.pid")" 2>/dev/null; rm -f "$RUN/$f.pid"; done

echo "== 3/3 關機"
"${AWS[@]}" ec2 stop-instances --instance-ids "$ID" >/dev/null
"${AWS[@]}" ec2 wait instance-stopped --instance-ids "$ID" && echo "== 已關機（stopped），停止計費"
