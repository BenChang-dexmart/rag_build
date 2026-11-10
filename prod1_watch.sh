#!/usr/bin/env bash
# Prod-1 item 9, local watcher: fetch only. Every 60 s it copies the host's public results to gpu_job/prod1/ and the
# 206 per-id replies to /data/hw1-sealed/prod1/; it reconnects after failures and never stops or changes the host (the
# job shuts the host down itself; the 22:00 Taiwan schedule is the backstop). Killing it loses nothing: start it again.
#   bash prod1_watch.sh [--dry-run]
# PROD1_LOCAL and PROD1_SEALED_OUT are for the CPU tests only.
set -euo pipefail
cd /data/Dexmart/rag
OUT=${PROD1_LOCAL:-gpu_job/prod1}
SOUT=${PROD1_SEALED_OUT:-/data/hw1-sealed/prod1}
if [ "${1:-}" = --dry-run ]; then
  echo "every 60 s: rsync ubuntu@127.0.0.1:2222 /home/ubuntu/prod1/out/public/ -> $OUT/"
  echo "            rsync /home/ubuntu/prod1/out/sealed/ -> $SOUT/ (private/ and the request log stay on the host)"
  echo 'ends after the fetch that brings the DONE of the session named in STARTED, or after 30 min without a connection, or at 22:05 Taiwan'
  exit 0
fi
mkdir -p "$OUT" "$SOUT"
# review fix 10: a kernel lock, released when the process dies (kill -9, reboot); the fetches do not inherit it (8>&-)
exec 8>"$OUT/.watch.lock"
flock -n 8 || { echo 'prod1 watcher already running'; exit 1; }
exec </dev/null >>"$OUT/watch.log" 2>&1
fail_since=0
while true; do
  ok=1
  rsync -a --timeout=60 -e 'ssh -p 2222 -i /home/ben/.ssh/isaac_gpu -o BatchMode=yes -o ConnectTimeout=10' \
    ubuntu@127.0.0.1:/home/ubuntu/prod1/out/public/ "$OUT/" 8>&- || ok=0
  rsync -a --timeout=60 -e 'ssh -p 2222 -i /home/ben/.ssh/isaac_gpu -o BatchMode=yes -o ConnectTimeout=10' \
    ubuntu@127.0.0.1:/home/ubuntu/prod1/out/sealed/ "$SOUT/" 8>&- || ok=0
  now=$(date +%s)
  if [ "$ok" = 1 ]; then
    fail_since=0
    # review fix 6: rsync has no --delete, so a DONE of an earlier session stays here; only this session's counts
    if [ -s "$OUT/STARTED" ] && [ -e "$OUT/DONE" ] && grep -qF "\"session\":\"$(cat "$OUT/STARTED")\"" "$OUT/DONE"; then
      echo "$(TZ=Asia/Taipei date +%T) DONE fetched"
      exit 0
    fi
  else
    [ "$fail_since" != 0 ] || fail_since=$now
    if [ $((now - fail_since)) -ge 1800 ]; then
      echo "$(TZ=Asia/Taipei date +%T) no connection for 30 min; stopping (results so far are kept)"
      exit 1
    fi
  fi
  if [ "$(TZ=Asia/Taipei date +%H%M)" -ge 2205 ]; then
    echo "$(TZ=Asia/Taipei date +%T) past 22:05 Taiwan; the host is stopped by its schedule"
    exit 1
  fi
  sleep 60 8>&-
done
