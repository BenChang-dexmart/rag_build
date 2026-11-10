#!/usr/bin/env bash
# Laptop watcher: literal command names throughout (CAN guard compatible).
set -euo pipefail
cd /data/Dexmart/rag-post
if [ "${1:-}" = --dry-run ]; then
  echo 'Watcher: SSH every 15s for ~/demo_2997be4/DONE; fetch only rehearsal results -> gpu_job/demo_2997be4/'
  echo 'On DONE/error/20min continuous SSH failure/deadline: literal aws stop-instances; wait instance-stopped; WATCH_DONE only after confirmed stop'
  exit
fi
end=$(python3 demo_switch.py deadline "${1:?ISO deadline required}")
umask 077
mkdir -p gpu_job/demo_2997be4
[ ! -e gpu_job/demo_2997be4/WATCH_DONE ] && [ ! -e gpu_job/demo_2997be4/WATCH_FAILED ]
mkdir gpu_job/demo_2997be4/.watch-lock
started=$(date -u +%FT%TZ)
reason=unknown
fetch_status=not_attempted
stop_host() {
  status=$?
  trap - EXIT INT TERM
  set +e
  confirmed=0
  for attempt in $(seq 1 10); do
    if /home/ben/.local/bin/aws --profile isaac --region ap-northeast-1 ec2 stop-instances --instance-ids i-0c69a8517c63b94f1 &&
       /home/ben/.local/bin/aws --profile isaac --region ap-northeast-1 ec2 wait instance-stopped --instance-ids i-0c69a8517c63b94f1; then
      confirmed=1
      break
    fi
    sleep 30
  done
  marker=WATCH_FAILED
  [ "$confirmed" = 1 ] && marker=WATCH_DONE
  printf 'started_utc=%s\nstopped_confirmed=%s\nended_utc=%s\nreason=%s\nfetch_status=%s\nexit_status=%s\n' \
    "$started" "$confirmed" "$(date -u +%FT%TZ)" "$reason" "$fetch_status" "$status" \
    >"gpu_job/demo_2997be4/$marker.tmp"
  mv "gpu_job/demo_2997be4/$marker.tmp" "gpu_job/demo_2997be4/$marker"
  rmdir gpu_job/demo_2997be4/.watch-lock
  [ "$confirmed" = 1 ] || exit 1
  exit "$status"
}
trap stop_host EXIT
trap 'reason=terminated; exit 143' TERM
trap 'reason=interrupted; exit 130' INT
exec </dev/null >>gpu_job/demo_2997be4/watch.log 2>&1
failure_since=0
while :; do
  now=$(date +%s)
  # Leave time for the final SSH timeout and the EC2 stop request itself.
  [ "$now" -lt "$((end - 60))" ] || { reason=deadline; exit 1; }
  if state=$(ssh -p 2222 -i ~/.ssh/isaac_gpu -o BatchMode=yes -o ConnectTimeout=10 \
      -o ServerAliveInterval=5 -o ServerAliveCountMax=2 ubuntu@127.0.0.1 \
      'if test -f /home/ubuntu/demo_2997be4/DONE; then echo DONE; else echo RUNNING; fi'); then
    failure_since=0
    if [ "$state" = DONE ]; then reason=remote_done; break; fi
  else
    [ "$failure_since" != 0 ] || failure_since=$now
    if [ "$((now - failure_since))" -ge 1200 ]; then reason=ssh_unavailable_20min; exit 1; fi
  fi
  sleep 15
done
fetch_status=complete
if ! timeout --kill-after=5s 60s scp -r -P 2222 -i ~/.ssh/isaac_gpu -o BatchMode=yes -o ConnectTimeout=10 \
    -o ServerAliveInterval=5 -o ServerAliveCountMax=2 \
    ubuntu@127.0.0.1:/home/ubuntu/demo_2997be4/. gpu_job/demo_2997be4/; then
  fetch_status=partial
  exit 1
fi
# A failed host run is a failed rehearsal even if collection and shutdown work.
python3 - <<'PY'
import json
from pathlib import Path
raise SystemExit(0 if json.loads(Path('gpu_job/demo_2997be4/DONE').read_text())['exit_status'] == 0 else 1)
PY
