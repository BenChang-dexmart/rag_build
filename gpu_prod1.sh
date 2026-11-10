#!/usr/bin/env bash
# Prod-1 item 9: the host side of the one GPU session. prod1_launch.sh starts it detached from the unpacked pack:
#   cd /home/ubuntu/prod1/pack && setsid nohup bash gpu_prod1.sh <sealed 206 question file> [HH:MM deadline, 21:15] \
#       </dev/null >/dev/null 2>&1 &
# It survives the tunnel or the local machine going away, stops a DEMO service if one is installed, restores the
# 2997be4 engine tree in /home/ubuntu/rag (gpu_restore_2997be4.sh), writes results to /home/ubuntu/prod1/out as it goes, and on success, error, refusal or deadline writes public/DONE, waits 150 s (two
# watcher rounds fetch DONE and the last results while logins still work), then shuts the host down at once.
# PROD1_ROOT (default /home/ubuntu/prod1) is for the CPU tests only.
set -euo pipefail
ROOT=${PROD1_ROOT:-/home/ubuntu/prod1}
WORK=$ROOT/out
if [ "${1:-}" = --dry-run ]; then
  echo "Prod-1 9a-e from $ROOT/pack; results in $WORK/{public,sealed,private}"
  echo 'stops dexmart-demo when the unit exists; gpu_restore_2997be4.sh <2997be4 pack> /home/ubuntu/rag'
  echo 'then: /home/ubuntu/rag/.venv-llm/bin/python gpu_prod1.py run (deadline 21:15 Taiwan default, cap 180 min)'
  echo 'time limit: the smaller of 3h15m and the time to 21:30 Taiwan less 210 s (kill grace + watcher wait)'
  echo 'on exit / error / refusal / deadline: public/DONE, sleep 150 (two watcher rounds), then sudo shutdown -h now'
  /home/ubuntu/rag/.venv-llm/bin/python gpu_prod1.py plan 2>/dev/null || python3 gpu_prod1.py plan
  exit 0
fi
# review fix 4: the shutdown trap comes before every argument, path and lock check
SESSION="$(date +%Y%m%dT%H%M%S)-$$"
umask 077
mkdir -p "$WORK/public" "$WORK/sealed" "$WORK/private"
finish() {
  status=$?
  trap - EXIT INT TERM
  set +e
  printf '{"session":"%s","ended_taiwan":"%s","exit_status":%s}\n' "$SESSION" "$(TZ=Asia/Taipei date +%FT%T)" "$status" \
    >"$WORK/public/DONE.tmp"
  mv "$WORK/public/DONE.tmp" "$WORK/public/DONE"
  sleep 150  # review fix 2: the watcher (60 s rounds) fetches DONE before shutdown's nologin blocks ssh
  sudo shutdown -h now >>"$WORK/private/shutdown.log" 2>&1 || sudo poweroff >>"$WORK/private/shutdown.log" 2>&1
  exit "$status"
}
trap finish EXIT
refuse() { echo "$(TZ=Asia/Taipei date +%T) prod1 refused: $1" >>"$WORK/public/job.log"; exit 1; }  # fixed text: fetched
trap 'exit 143' TERM
trap 'exit 130' INT
exec 9>"$WORK/private/job.lock"
# first: a running job owns the host and its shutdown, so a second start only leaves (no DONE, no shutdown)
flock -n 9 || { trap - EXIT; refuse 'a job is already running'; }
SEALED=${1:?usage: gpu_prod1.sh <sealed question file> [HH:MM deadline] | --dry-run}
DEADLINE=${2:-21:15}
[[ "$DEADLINE" =~ ^[0-9]{2}:[0-9]{2}$ && ! "$DEADLINE" > 21:15 ]] || refuse 'deadline is HH:MM (Taiwan), 21:15 at the latest'
[ "$PWD" = "$ROOT/pack" ] || refuse "run from $ROOT/pack"
[ -s "$SEALED" ] || refuse 'sealed question file missing'
# review fix 5: nothing runs past 21:30 Taiwan, whatever the start time: the job's limit is the smaller of 3h15m and
# the time to 21:30 less 60 s (timeout's kill grace) and 150 s (finish's wait for the watcher)
LIMIT=$(( 21*3600 + 30*60 - ($(TZ=Asia/Taipei date +'10#%H*3600+10#%M*60+10#%S')) - 210 ))
LIMIT=$(( LIMIT < 11700 ? LIMIT : 11700 ))
[ "$LIMIT" -ge 600 ] || refuse 'less than 10 min before 21:30 Taiwan'
rm -f "$WORK/public/DONE"
echo "$SESSION" >"$WORK/public/STARTED"  # the watcher ends only on a DONE of this session (review fix 6)
# review fix 4 / host fix 3: a DEMO unit, when one exists, is stopped here under the shutdown trap; on this host it
# does not exist (host_facts 2026-11-11), and a unit that is not found counts as stopped
demo=$(systemctl show -p LoadState --value dexmart-demo)
if [ "$demo" != not-found ]; then sudo systemctl stop dexmart-demo; fi
# host fix 1-2: the engine tree, index_mvp3 and index/ the job installs from (fixed-text output, public)
# host-fix review: the restore is bounded (a hung tar or a held lock must not keep the host up), and the job's limit
# is computed again after it, so the seconds the DEMO stop and the restore took do not push the run past 21:30
timeout --signal=TERM --kill-after=30s 600s bash gpu_restore_2997be4.sh \
  /home/ubuntu/demo_2997be4_upload/mvp3_job_demo_2997be4.tgz /home/ubuntu/rag \
  >>"$WORK/public/job.log" 2>&1 || refuse 'the 2997be4 restore failed (job.log)'
LIMIT=$(( 21*3600 + 30*60 - ($(TZ=Asia/Taipei date +'10#%H*3600+10#%M*60+10#%S')) - 210 ))
LIMIT=$(( LIMIT < 11700 ? LIMIT : 11700 ))
[ "$LIMIT" -ge 600 ] || refuse 'less than 10 min before 21:30 Taiwan'
# stdout / stderr (tracebacks included) stay private; the fetched log is public/job.log (fixed text and counts)
timeout --signal=TERM --kill-after=60s "${LIMIT}s" /home/ubuntu/rag/.venv-llm/bin/python gpu_prod1.py run --work "$WORK" \
  --sealed-questions "$SEALED" --deadline "$DEADLINE" --cap-min 180 </dev/null >>"$WORK/private/driver.out" 2>&1
