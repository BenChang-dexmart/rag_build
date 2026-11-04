#!/usr/bin/env bash
# DEMO-1 one-click stop (laptop): close the tunnels and stop the instance. The demo and its data stay on the host
# until the demo is over (operator 2026-11-04); then run demo_purge.sh to delete them.
set -uo pipefail
cd "$(dirname "$0")"
. ./demo_lib.sh

login || { say "!! AWS 登入失敗：主機狀態未知，請聯絡 claude_2"; exit 1; }
say "== 1/2 關閉本機通道"
stop_tunnels
say "== 2/2 關機"
if "${AWS[@]}" ec2 stop-instances --instance-ids "$ID" >/dev/null && "${AWS[@]}" ec2 wait instance-stopped --instance-ids "$ID"; then
  say "== 已關機（stopped），停止計費"
  say "   DEMO 資料仍在主機上（下次開機約 3–5 分鐘可用）。DEMO 全部結束後，請按「DEMO 結束刪資料」。"
else
  say "!! 關機失敗，主機仍在計費，請聯絡 claude_2"; exit 1
fi
