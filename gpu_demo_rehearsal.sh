#!/usr/bin/env bash
# Host parent: owns DONE and power-off even if switch/client fails or times out.
set -euo pipefail
if [ "${1:-}" = --dry-run ]; then
  echo 'Host: reserve disk; verify 2997be4 pack + Fact-4 chunks/keys; retain ~/rag_c4ee2ec; build/reuse live cache; install demo'
  echo 'Independent UTC systemd deadline <= 21:30 Taiwan; job timeout leaves 140s; every exit -> DONE + shutdown -h +2 (now near deadline)'
  echo 'Start dexmart-demo; page <=15min; HTTP: general10, think8 sequential, clarify2; is-enabled (reboot skipped); no 206'
  exit
fi
[ "$HOME" = /home/ubuntu ] || exit 1
umask 077
mkdir /home/ubuntu/demo_2997be4
results=/home/ubuntu/demo_2997be4
started=$(date -u +%FT%TZ)
end=0
finish() {
  status=$?
  trap - EXIT INT TERM
  set +e
  rollback=not_needed
  # The switch child handles its own errors. Handle later start/page/client
  # failures here as well, including the outer timeout, before publishing DONE.
  if [ "$status" -ne 0 ] && [ ! -f "$results/rollback.txt" ] && [ -d /home/ubuntu/rag_c4ee2ec ]; then
    if bash /home/ubuntu/demo_2997be4_upload/demo_switch_host.sh --rollback >"$results/rollback.log" 2>&1; then
      echo 'rollback=done' >"$results/rollback.txt"
    else
      echo 'rollback=failed' >"$results/rollback.txt"
    fi
  fi
  if [ -f "$results/rollback.txt" ]; then
    rollback=$(cut -d= -f2 "$results/rollback.txt")
  fi
  sudo systemctl status dexmart-demo --no-pager >"$results/service-status.txt" 2>&1
  sudo journalctl -u dexmart-demo -n 80 --no-pager >"$results/service-journal.txt" 2>&1
  cp /home/ubuntu/demo.log "$results/demo.log" 2>/dev/null
  printf '{"started_utc":"%s","ended_utc":"%s","exit_status":%s,"rollback":"%s"}\n' \
    "$started" "$(date -u +%FT%TZ)" "$status" "$rollback" >"$results/DONE.tmp"
  mv "$results/DONE.tmp" "$results/DONE"
  if [ "$((end - $(date +%s)))" -gt 120 ]; then
    sudo shutdown -h +2 >>"$results/shutdown.log" 2>&1 || sudo shutdown -h now
  else
    sudo shutdown -h now >>"$results/shutdown.log" 2>&1
  fi
  exit "$status"
}
trap finish EXIT
trap 'exit 143' TERM
trap 'exit 130' INT
end=$(python3 /home/ubuntu/demo_2997be4_upload/demo_switch.py deadline "${1:?ISO deadline with timezone required}")
remaining=$((end - $(date +%s) - 140))
[ "$remaining" -gt 0 ] || { echo 'too close to shutdown deadline'; exit 1; }
calendar=$(date -u -d "@$end" '+%Y-%m-%d %H:%M:%S UTC')
# Independent of this shell/SSH/timeout; rehearsal intentionally skips reboot.
sudo systemd-run --unit=dexmart-demo-deadline --on-calendar="$calendar" /usr/sbin/shutdown -h now
export results end
job() {
  set -euo pipefail
  bash /home/ubuntu/demo_2997be4_upload/demo_switch_host.sh "$results"
  sudo systemctl start dexmart-demo
  systemctl is-enabled dexmart-demo >"$results/service-enabled.txt"
  # Use the uploaded client so helper fixes do not require a runtime repack.
  python3 /home/ubuntu/demo_2997be4_upload/demo_switch.py rehearse /home/ubuntu/rag "$results" "$end"
  echo 'not attempted: minimum is-enabled check; independent shutdown timer retained' >"$results/reboot.txt"
}
export -f job
timeout --signal=TERM --kill-after=10s "${remaining}s" bash -c job >"$results/job.log" 2>&1
