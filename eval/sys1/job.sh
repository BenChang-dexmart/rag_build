#!/usr/bin/env bash
# Host side of eval/sys1/launch.sh, detached:  cd $SYS1_ROOT/engine && setsid nohup bash eval/sys1/job.sh COMMIT CAP_MINUTES
# gpu_flow1.sh's frame: one job at a time; whatever happens (success, error, refusal, cap) finish() stops the units, keeps
# the service logs, writes DONE, waits 150 s for the watcher's last fetch and shuts the host down. `shutdown -h +N` is
# armed first, for a job that is killed outright. SYS1_ROOT and SYS1_PY are for the CPU test.
set -euo pipefail
ROOT=${SYS1_ROOT:-/home/ubuntu/sys1}
PY=${SYS1_PY:-/home/ubuntu/rag/.venv-llm/bin/python}
OUT=$ROOT/out
SESSION="$(date +%Y%m%dT%H%M%S)-$$"
SINCE=$(date +%s)
log() { echo "$(TZ=UTC-8 date +%T) $1" >>"$OUT/job.log"; }
finish() {
  status=$?
  trap - EXIT INT TERM
  set +e
  sudo timeout --kill-after=10s 400s systemctl stop dexmart-rag-worker@L3.service dexmart-rag-web.service dexmart-rag-vllm.service \
    >>"$OUT/log/driver.out" 2>&1
  for u in vllm web worker@L3; do
    sudo timeout 60s journalctl -u "dexmart-rag-$u.service" --since "@$SINCE" --no-pager -o short-iso >"$OUT/log/$u.log" 2>/dev/null
  done
  log "finish: exit status $status"
  printf '{"session":"%s","ended_taiwan":"%s","exit_status":%s}\n' "$SESSION" "$(TZ=UTC-8 date +%FT%T)" "$status" >"$OUT/DONE.tmp"
  mv "$OUT/DONE.tmp" "$OUT/DONE"
  sleep "${SYS1_WAIT_S:-150}"  # the watcher (60 s rounds) fetches DONE while logins still work
  sudo shutdown -h now >>"$OUT/log/shutdown.log" 2>&1 || sudo poweroff >>"$OUT/log/shutdown.log" 2>&1
  exit "$status"
}
mkdir -p "$OUT/log"
exec 9>"$OUT/job.lock"
flock -n 9 || { log 'refused: a job is already running'; exit 3; }  # that job owns the host and its shutdown
trap finish EXIT
trap 'exit 143' TERM
trap 'exit 130' INT
rm -f "$OUT/DONE"
echo "$SESSION" >"$OUT/STARTED"
COMMIT=${1:?commit} CAP=${2:?cap in minutes}
[[ "$CAP" =~ ^[1-9][0-9]{1,2}$ ]] || { log "refused: cap '$CAP' is not 10 to 999 minutes"; exit 1; }
sudo shutdown -h "+$(( CAP + 20 ))" >>"$OUT/log/shutdown.log" 2>&1
log "start: session $SESSION, commit $COMMIT, cap $CAP min"
export HF_HUB_OFFLINE=1 VLLM_NO_USAGE_STATS=1 DO_NOT_TRACK=1
# the driver starts nothing it has no time for; at the cap it gets TERM, writes what it has, and 7 min later KILL
timeout --signal=TERM --kill-after=420s "$(( CAP * 60 ))s" "$PY" eval/sys1/conc.py run --work "$ROOT/work" --engine "$ROOT/engine" \
  --commit "$COMMIT" --minutes "$(( CAP - 2 ))" --publish "$OUT" </dev/null >>"$OUT/log/driver.out" 2>&1 9>&-
