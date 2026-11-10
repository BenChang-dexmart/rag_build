#!/usr/bin/env bash
# Run locally using systemd-run --user; every external command is literal.
set -euo pipefail
cd /data/Dexmart/rag-post
umask 077
if [ "${1:-}" = --dry-run ]; then
  echo 'Poll ssh -p 2222 -i ~/.ssh/isaac_gpu ubuntu@127.0.0.1 every 120s for /home/ubuntu/fact4/gpu_job/fact4/DONE'
  echo 'Fetch f3 + index diagnostics -> /data/mvp9-sealed/fact4/; f2 -> /data/mvp8-sealed/fact4/; hw1 -> /data/hw1-sealed/fact4/'
  echo 'Fetch dev + counts/summary/logs -> /data/Dexmart/rag-post/gpu_job/fact4/'
  echo '/home/ben/.local/bin/aws --profile isaac --region ap-northeast-1 ec2 stop-instances --instance-ids i-0c69a8517c63b94f1'
  echo '/home/ben/.local/bin/aws --profile isaac --region ap-northeast-1 ec2 wait instance-stopped --instance-ids i-0c69a8517c63b94f1'
  echo 'On 1200s continuous SSH failure: stop anyway; write local WATCH_DONE with UTC times'
  exit
fi
[ "$#" = 0 ] || { echo 'usage: fact4_watch.sh [--dry-run]'; exit 2; }
mkdir -p gpu_job/fact4
[ ! -e gpu_job/fact4/WATCH_DONE ] && [ ! -e gpu_job/fact4/WATCH_FAILED ] || { echo 'fact4 watcher already finished'; exit 1; }
mkdir gpu_job/fact4/.watch-lock || { echo 'fact4 watcher already running'; exit 1; }
trap 'rmdir gpu_job/fact4/.watch-lock' EXIT
exec </dev/null >>gpu_job/fact4/watch.log 2>&1
started=$(date -u +%FT%TZ)
failure_since=0
reason=unknown
fetch_status=not_attempted
remote_done=unknown
# Each AWS operation gets at most 30 attempts, 120 seconds between failures.
# Preserve its last diagnostic even when no stop confirmation can be obtained.
aws_retry() {
  local attempt output
  for ((attempt=1; attempt<=30; attempt++)); do
    if output=$(/home/ben/.local/bin/aws --profile isaac --region ap-northeast-1 ec2 "$@" 2>&1); then
      printf '%s\n' "$output"
      return 0
    fi
    printf '%s\n' "$output"
    last_error=$(printf '%s\n' "$output" | tail -n 1)
    last_error=${last_error:-aws failed without diagnostic}
    if [ "$attempt" -lt 30 ]; then sleep 120; fi
  done
  return 1
}
# stop/wait also run after an unexpected local failure or termination. A failed
# fetch must never skip stop. Failure to confirm stopped never writes WATCH_DONE.
stop_host() {
  status=$?
  trap - EXIT INT TERM
  set +e
  stop_requested=$(date -u +%FT%TZ)
  if ! aws_retry stop-instances --instance-ids i-0c69a8517c63b94f1 ||
      ! aws_retry wait instance-stopped --instance-ids i-0c69a8517c63b94f1; then
    printf 'started_utc=%s\nfailed_utc=%s\nreason=aws_retry_exhausted\nlast_error=%s\nexit_status=1\n' \
      "$started" "$(date -u +%FT%TZ)" "$last_error" >gpu_job/fact4/WATCH_FAILED.tmp
    mv gpu_job/fact4/WATCH_FAILED.tmp gpu_job/fact4/WATCH_FAILED
    rmdir gpu_job/fact4/.watch-lock
    exit 1
  fi
  printf 'started_utc=%s\nremote_done_utc=%s\nfetch_status=%s\nreason=%s\nstop_requested_utc=%s\nstopped_utc=%s\nexit_status=%s\n' \
    "$started" "$remote_done" "$fetch_status" "$reason" "$stop_requested" "$(date -u +%FT%TZ)" "$status" \
    >gpu_job/fact4/WATCH_DONE.tmp
  mv gpu_job/fact4/WATCH_DONE.tmp gpu_job/fact4/WATCH_DONE
  rmdir gpu_job/fact4/.watch-lock
  exit "$status"
}
trap stop_host EXIT
trap 'reason=terminated; exit 143' TERM
trap 'reason=interrupted; exit 130' INT
while true; do
  if state=$(ssh -p 2222 -i ~/.ssh/isaac_gpu -o BatchMode=yes -o ConnectTimeout=10 \
      -o ServerAliveInterval=15 -o ServerAliveCountMax=2 ubuntu@127.0.0.1 \
      'if test -f /home/ubuntu/fact4/gpu_job/fact4/DONE; then echo DONE; else echo RUNNING; fi'); then
    failure_since=0
    if [ "$state" = DONE ]; then
      remote_done=$(date -u +%FT%TZ)
      reason=remote_done
      break
    fi
  else
    now=$(date +%s)
    if [ "$failure_since" = 0 ]; then failure_since=$now; fi
    if [ "$((now - failure_since))" -ge 1200 ]; then
      reason=ssh_unavailable_20min
      exit 1
    fi
  fi
  sleep 120
done

# Empty stage directories exist even if the host stopped before that stage.
# Keep each sealed stage's stderr/requests/partial generations with its answers.
mkdir -p /data/mvp9-sealed/fact4 /data/mvp8-sealed/fact4 /data/hw1-sealed/fact4
fetch_status=complete
# Bound transfers so stop cannot be held up by a hung tunnel or an SSH prompt.
# The host's shutdown remains scheduled throughout; do not cancel it.
if ! timeout --kill-after=10s 120s scp -r -P 2222 -i ~/.ssh/isaac_gpu -o BatchMode=yes -o ConnectTimeout=10 \
    -o ServerAliveInterval=15 -o ServerAliveCountMax=2 \
    ubuntu@127.0.0.1:/home/ubuntu/fact4/gpu_job/fact4/f3 \
    ubuntu@127.0.0.1:/home/ubuntu/fact4/gpu_job/fact4/index /data/mvp9-sealed/fact4/; then fetch_status=partial; fi
if ! timeout --kill-after=10s 120s scp -r -P 2222 -i ~/.ssh/isaac_gpu -o BatchMode=yes -o ConnectTimeout=10 \
    -o ServerAliveInterval=15 -o ServerAliveCountMax=2 \
    ubuntu@127.0.0.1:/home/ubuntu/fact4/gpu_job/fact4/f2 /data/mvp8-sealed/fact4/; then fetch_status=partial; fi
if ! timeout --kill-after=10s 120s scp -r -P 2222 -i ~/.ssh/isaac_gpu -o BatchMode=yes -o ConnectTimeout=10 \
    -o ServerAliveInterval=15 -o ServerAliveCountMax=2 \
    ubuntu@127.0.0.1:/home/ubuntu/fact4/gpu_job/fact4/hw1 /data/hw1-sealed/fact4/; then fetch_status=partial; fi
if ! timeout --kill-after=10s 120s scp -r -P 2222 -i ~/.ssh/isaac_gpu -o BatchMode=yes -o ConnectTimeout=10 \
    -o ServerAliveInterval=15 -o ServerAliveCountMax=2 \
    ubuntu@127.0.0.1:/home/ubuntu/fact4/gpu_job/fact4/dev \
    ubuntu@127.0.0.1:/home/ubuntu/fact4/gpu_job/fact4/summary.json \
    ubuntu@127.0.0.1:/home/ubuntu/fact4/gpu_job/fact4/fact4.log \
    ubuntu@127.0.0.1:/home/ubuntu/fact4/gpu_job/fact4/DONE \
    ubuntu@127.0.0.1:/home/ubuntu/fact4/gpu_job/fact4/shutdown.log gpu_job/fact4/; then fetch_status=partial; fi
# Finalization diagnostics contain no question texts, but leave their errors on
# host: only the counts-only summary and public job/shutdown logs are fetched here.
[ "$fetch_status" = complete ] || exit 1
