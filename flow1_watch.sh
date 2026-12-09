#!/usr/bin/env bash
# Flow-1 step 1, local watcher: fetch only. Every 60 s it copies the host's /home/ubuntu/flow1/out/ to
# gpu_job/flow1/out/; it reconnects after failures and never stops or changes the host (the job shuts the host down
# itself; the 22:00 Taiwan schedule is the backstop). Killing it loses nothing: start it again.
#   bash flow1_watch.sh             loop until the DONE of the session named in STARTED is fetched, then report the
#                                   instance state until it is `stopped` (10 min at most)
#   bash flow1_watch.sh --once      one fetch (e.g. after a fresh boot: the results are on the host disk) and the state
#   bash flow1_watch.sh --dry-run
# FLOW1_LOCAL is for the CPU tests only.
set -euo pipefail
cd /data/Dexmart/rag
OUT=${FLOW1_LOCAL:-gpu_job/flow1}
HOST_OUT=${FLOW1_HOST_OUT:-/home/ubuntu/flow1/out}  # step 2 fetches from a root of its own
MODE=${1:-loop}
if [ "$MODE" = --dry-run ]; then
  echo "every 60 s: rsync ubuntu@127.0.0.1:2222 /home/ubuntu/flow1/out/ -> $OUT/out/ (log: $OUT/watch.log)"
  echo 'ends after the fetch that brings the DONE of the session named in STARTED, or after 30 min without a connection, or from 22:05 to 22:30 Taiwan (the auto-stop)'
  echo 'then: aws ec2 describe-instances (state only) every 30 s until stopped, 10 min at most; it never stops the host'
  exit 0
fi
if [ "$MODE" != loop ] && [ "$MODE" != --once ]; then
  echo 'usage: flow1_watch.sh [--once | --dry-run]'
  exit 2
fi
mkdir -p "$OUT/out"
# a kernel lock, released when the process dies (kill -9, reboot); the children do not inherit it (8>&-)
exec 8>"$OUT/.watch.lock"
if ! flock -n 8; then
  echo 'flow1 watcher already running'
  exit 1
fi
if [ "$MODE" = loop ]; then
  exec </dev/null >>"$OUT/watch.log" 2>&1
fi
now() { TZ=UTC-8 date +%T; }
fetch() {
  rsync -a --timeout=60 --exclude=job.lock -e 'ssh -p 2222 -i /home/ben/.ssh/isaac_gpu -o BatchMode=yes -o ConnectTimeout=10' \
    "ubuntu@127.0.0.1:$HOST_OUT/" "$OUT/out/" 8>&-
}
# the state as AWS reports it, or that it could not be read; never a guess. Returns 0 only for `stopped`.
state() {
  local s
  if s=$(aws --profile isaac --region ap-northeast-1 ec2 describe-instances --instance-ids i-0c69a8517c63b94f1 \
      --query 'Reservations[0].Instances[0].State.Name' --output text 2>&1 8>&-) && [ -n "$s" ]; then
    echo "$(now) instance state: $s"
    [ "$s" = stopped ]
  else
    echo "$(now) instance state UNKNOWN (aws failed: $(tail -n 1 <<<"$s")); check it by hand"
    return 1
  fi
}
if [ "$MODE" = --once ]; then
  rc=0
  if fetch; then
    echo "$(now) fetched to $OUT/out/"
  else
    rc=1
    echo "$(now) fetch failed (no connection?); nothing was copied this time"
  fi
  state || true  # the state line is printed either way
  exit "$rc"
fi
fail_since=0
while true; do
  t=$(date +%s)
  if fetch; then
    fail_since=0
    # rsync has no --delete, so a DONE of an earlier session stays here; only this session's counts
    if [ -s "$OUT/out/STARTED" ] && [ -e "$OUT/out/DONE" ] && grep -qF "\"session\":\"$(cat "$OUT/out/STARTED")\"" "$OUT/out/DONE"; then
      echo "$(now) DONE fetched: $(cat "$OUT/out/DONE")"
      for _ in $(seq 1 20); do
        if state; then exit 0; fi
        sleep 30 8>&-
      done
      echo "$(now) HOST NOT CONFIRMED STOPPED after 10 min: stop it by hand"
      exit 2
    fi
  else
    if [ "$fail_since" = 0 ]; then fail_since=$t; fi
    if [ $((t - fail_since)) -ge 1800 ]; then
      echo "$(now) no connection for 30 min; stopping (results so far are kept; fetch later with --once)"
      state || true
      exit 1
    fi
  fi
  hm=$(TZ=UTC-8 date +%H%M)
  if [ "$hm" -ge 2205 ] && [ "$hm" -lt 2230 ]; then  # a night session starts at or after 22:30 (S4, 2026-12-09)
    echo "$(now) past 22:05 Taiwan; the host is stopped by its schedule"
    state || true
    exit 1
  fi
  sleep 60 8>&-
done
