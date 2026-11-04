#!/usr/bin/env bash
# DEMO-1 one-click start (laptop). The demo stays installed on the host as a boot service (dexmart-demo) until the demo
# is over (operator 2026-11-04), so a boot is all it takes: the page is up a few minutes later. The pack is uploaded and
# the service installed only when the host lacks this exact pack. Stop with demo_down.sh; delete with demo_purge.sh.
set -uo pipefail
cd "$(dirname "$0")"
. ./demo_lib.sh
MODEL=${MODEL:-qwen3.6-27b-int4}
# 40, not 48: the live server (bge-m3, mxbai, every chunk's colbert vectors on the GPU) peaks above 9.7 GiB and the
# host's DCV agent holds about 1 GiB, so the 48 tier left too little (CUDA OOM in rerank, 2026-11-04). 40 gives vLLM
# 27.7 GiB on the L40S: weights 16.7 GiB plus KV cache for about 5 full-length questions at once.
TIER=${TIER:-40}
PACK=gpu_job/mvp3_job.tgz
BOOTED=0
fail() {
  say "!! $*"
  [ "$BOOTED" = 1 ] && say "!! 主機仍開著、仍在計費。不用時請按桌面「DEMO 關機」。"
  exit 1
}
[ -s "$PACK" ] || fail "沒有 $PACK：請 claude_2 先打包"
if ! systemctl --user is-active --quiet dexmart-web && ss -ltnH 'sport = :8800' | grep -q .; then fail "本機 8800 已被佔用（筆電備案伺服器還開著？）。先關掉它再重跑"; fi

say "== 1/5 開機（開始計費，約 US\$3.3/小時；結束請按「DEMO 關機」）"
login || fail "AWS 登入失敗"
BOOTED=1
boot || fail "開機失敗"

say "== 2/5 開 SSH 通道（本機 2222）"
tunnel22 || fail "SSH 通道失敗"

say "== 3/5 檢查主機上的 DEMO（已裝好就略過）"
want="$(sha256sum "$PACK" | cut -d' ' -f1) $MODEL $TIER"
have=$("${SSH[@]}" "cat ~/rag/.demo_pack 2>/dev/null; systemctl cat dexmart-demo >/dev/null 2>&1 || echo no-service")
if [ "$have" != "$want" ]; then
  say "   安裝或更新 DEMO（上傳約 2 分鐘）"
  scp -P 2222 -i "$KEY" -o StrictHostKeyChecking=accept-new -o ServerAliveInterval=30 "$PACK" ubuntu@localhost: \
    || fail "上傳失敗"
  "${SSH[@]}" "sudo systemctl stop dexmart-demo 2>/dev/null; pkill -f '[g]pu_demo.sh'; pkill -f '[v]llm serve'; pkill -f '[d]emo/server.py'; sleep 3; mkdir -p ~/rag && tar xzf ~/mvp3_job.tgz -C ~/rag && rm -f ~/mvp3_job.tgz && echo '$want' > ~/rag/.demo_pack
sudo tee /etc/systemd/system/dexmart-demo.service >/dev/null <<UNIT
[Unit]
Description=Dexmart DEMO-1 (vLLM + demo/server.py on 127.0.0.1:8800)
After=network-online.target
[Service]
User=ubuntu
WorkingDirectory=/home/ubuntu/rag
ExecStart=/bin/bash gpu_demo.sh $MODEL $TIER
StandardOutput=truncate:/home/ubuntu/demo.log
StandardError=inherit
[Install]
WantedBy=multi-user.target
UNIT
sudo systemctl daemon-reload && sudo systemctl enable dexmart-demo" || fail "安裝失敗"
fi
"${SSH[@]}" "sudo systemctl start dexmart-demo" || fail "啟動失敗"

say "== 4/5 等頁面就緒（通常 3–5 分鐘，最多 25 分鐘）"
t0=$(date +%s) lost=0
while :; do
  st=$("${SSH[@]}" "if curl -fs -o /dev/null http://127.0.0.1:8800/questions; then echo ready;
    elif systemctl is-active --quiet dexmart-demo; then echo loading; else echo dead; fi")
  rc=$?
  el=$(( $(date +%s) - t0 ))
  if [ "$rc" = 255 ]; then lost=$((lost + 1)); [ "$lost" -ge 6 ] && fail "SSH 通道斷了"; else lost=0; fi
  [ "$st" = ready ] && break
  [ "$st" = dead ] && { say; say "啟動失敗，最後幾行："; "${SSH[@]}" "tail -15 ~/demo.log"; fail "DEMO 沒有啟動"; }
  [ "$el" -ge 1500 ] && fail "25 分鐘還沒就緒"
  printf '\r   已等 %d 秒' "$el"; sleep 5
done
say; say "   就緒，等了 $(( $(date +%s) - t0 )) 秒"

say "== 5/5 開頁面通道（本機 8800）並開瀏覽器"
systemctl --user reset-failed dexmart-web 2>/dev/null
systemctl --user is-active --quiet dexmart-web || systemd-run --user --quiet --unit=dexmart-web \
  /usr/bin/ssh -N -o ExitOnForwardFailure=yes -L 8800:127.0.0.1:8800 "${SSHO[@]}" ubuntu@localhost
ok=0
for i in $(seq 1 20); do curl -fs -o /dev/null http://localhost:8800/questions && { ok=1; break; }; sleep 1; done
[ "$ok" = 1 ] || fail "頁面通道沒有通（systemctl --user status dexmart-web）"
xdg-open http://localhost:8800 >/dev/null 2>&1 || true
say "== 完成：http://localhost:8800 。先把 10 題範例各點一次暖機。這個視窗可以關掉，通道會繼續開著。"
say "== 結束請按桌面「DEMO 關機」。"
