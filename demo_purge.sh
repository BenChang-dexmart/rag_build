#!/usr/bin/env bash
# DEMO-1 final cleanup (laptop), after the demo is over: remove the boot service, delete company data on the host (keeps .venv-gpu, .venv-llm and the model cache),
# close the tunnels, stop the instance. Boots the host first when it is already stopped, so the data is always deleted.
# Does not stop the instance when the deletion could not be confirmed (the SSO role cannot use ssm:SendCommand).
set -uo pipefail
cd "$(dirname "$0")"
. ./demo_lib.sh
CLEAN='sudo systemctl disable --now dexmart-demo 2>/dev/null; sudo rm -f /etc/systemd/system/dexmart-demo.service; sudo systemctl daemon-reload; pkill -f "[g]pu_demo.sh"; pkill -f "[v]llm serve"; pkill -f "[d]emo/server.py"; sleep 3;
  find /home/ubuntu/rag -mindepth 1 -maxdepth 1 ! -name .venv-gpu ! -name .venv-llm -exec rm -rf {} + ;
  rm -f /home/ubuntu/mvp3_job.tgz /home/ubuntu/demo.log;
  [ -z "$(ls -A /home/ubuntu/rag | grep -v "^.venv-")" ] && [ ! -e /home/ubuntu/mvp3_job.tgz ] && echo CLEAN-OK'

login || { say "!! AWS 登入失敗：主機狀態未知，請聯絡 claude_2"; exit 1; }

say "== 1/3 移除 DEMO 並刪除主機上的公司資料"
[ "$(state)" = running ] || { say "   主機沒開，先開機刪資料（約 3 分鐘）"; boot || { say "!! 開機失敗：資料未刪，請聯絡 claude_2"; exit 1; }; }
"${SSH[@]}" true 2>/dev/null || tunnel22
if "${SSH[@]}" "$CLEAN" 2>/dev/null | grep -q CLEAN-OK; then
  say "   已刪除"
else
  stop_tunnels
  say "!! 無法確認資料已刪除，所以沒有關機：主機仍在計費。"
  say "!! 請重按「DEMO 結束刪資料」；仍失敗就聯絡 claude_2（SSM shell 手動刪 ~/rag 後再關機）。"
  exit 1
fi

say "== 2/3 關閉本機通道"
stop_tunnels

say "== 3/3 關機"
if "${AWS[@]}" ec2 stop-instances --instance-ids "$ID" >/dev/null && "${AWS[@]}" ec2 wait instance-stopped --instance-ids "$ID"; then
  say "== 已關機（stopped），停止計費"
else
  say "!! 關機失敗，主機仍在計費，請聯絡 claude_2"; exit 1
fi
