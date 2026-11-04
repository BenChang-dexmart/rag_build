#!/usr/bin/env bash
# DEMO-1 one-click start (laptop): boot the AWS GPU, upload the demo pack, start gpu_demo.sh, forward port 8800,
# open the page. Stop everything with demo_down.sh. Steps as docs/GPU-RUNBOOK.md "DEMO-1 當天".
set -uo pipefail
cd "$(dirname "$0")"
. ./demo_lib.sh
MODEL=${MODEL:-qwen3.6-27b-int4} TIER=${TIER:-48}
PACK=gpu_job/mvp3_job.tgz
BOOTED=0
fail() {
  say "!! $*"
  [ "$BOOTED" = 1 ] && say "!! 主機仍開著、仍在計費。不用時請按桌面「DEMO 關機」。"
  exit 1
}
[ -s "$PACK" ] || fail "沒有 $PACK：請 claude_2 先打包"
if ! systemctl --user is-active --quiet dexmart-web && ss -ltnH 'sport = :8800' | grep -q .; then fail "本機 8800 已被佔用（筆電備案伺服器還開著？）。先關掉它再重跑"; fi

say "== 1/6 開機（開始計費，約 US\$3.3/小時；結束請按「DEMO 關機」）"
login || fail "AWS 登入失敗"
BOOTED=1
boot || fail "開機失敗"

say "== 2/6 開 SSH 通道（本機 2222）"
tunnel22 || fail "SSH 通道失敗"

say "== 3/6 上傳 DEMO 包（主機已有相同的包就略過）"
want=$(sha256sum "$PACK" | cut -d' ' -f1)
have=$("${SSH[@]}" "sha256sum ~/mvp3_job.tgz 2>/dev/null | cut -d' ' -f1")
[ "$want" = "$have" ] || scp -P 2222 -i "$KEY" -o StrictHostKeyChecking=accept-new -o ServerAliveInterval=30 \
  "$PACK" ubuntu@localhost: || fail "上傳失敗"

say "== 4/6 啟動 $MODEL（${TIER} GB 級距）"
# Two calls: a check whose own command line holds the start command would match itself in pgrep.
if "${SSH[@]}" "pgrep -f '[g]pu_demo.sh' >/dev/null"; then
  say "   已在執行"
else
  "${SSH[@]}" "mkdir -p ~/rag && tar xzf ~/mvp3_job.tgz -C ~/rag && cd ~/rag && (nohup bash gpu_demo.sh $MODEL $TIER > ~/demo.log 2>&1 &)" \
    || fail "啟動失敗"
  sleep 3
fi

say "== 5/6 等頁面就緒（通常 5–10 分鐘，最多 25 分鐘）"
t0=$(date +%s) lost=0
while :; do
  st=$("${SSH[@]}" "if grep -q '^ready' ~/demo.log; then echo ready; elif pgrep -f '[g]pu_demo.sh' >/dev/null; then echo loading; else echo dead; fi")
  rc=$?
  el=$(( $(date +%s) - t0 ))
  if [ "$rc" = 255 ]; then lost=$((lost + 1)); [ "$lost" -ge 6 ] && fail "SSH 通道斷了"; else lost=0; fi
  [ "$st" = ready ] && break
  [ "$st" = dead ] && { say; say "啟動失敗，最後幾行："; "${SSH[@]}" "tail -15 ~/demo.log"; fail "DEMO 沒有啟動"; }
  [ "$el" -ge 1500 ] && fail "25 分鐘還沒就緒"
  printf '\r   已等 %d 秒' "$el"; sleep 10
done
say; "${SSH[@]}" "grep '^ready' ~/demo.log"

say "== 6/6 開頁面通道（本機 8800）並開瀏覽器"
systemctl --user reset-failed dexmart-web 2>/dev/null
systemctl --user is-active --quiet dexmart-web || systemd-run --user --quiet --unit=dexmart-web \
  /usr/bin/ssh -N -o ExitOnForwardFailure=yes -L 8800:127.0.0.1:8800 "${SSHO[@]}" ubuntu@localhost
ok=0
for i in $(seq 1 20); do curl -fs -o /dev/null http://localhost:8800/questions && { ok=1; break; }; sleep 1; done
[ "$ok" = 1 ] || fail "頁面通道沒有通（systemctl --user status dexmart-web）"
xdg-open http://localhost:8800 >/dev/null 2>&1 || true
say "== 完成：http://localhost:8800 。先把 10 題範例各點一次暖機。這個視窗可以關掉，通道會繼續開著。"
say "== 結束請按桌面「DEMO 關機」。"
