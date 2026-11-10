#!/usr/bin/env bash
# Flow-1 step 1, local launcher (the PM runs it; the instance is already started and the SSM tunnel is on 127.0.0.1:2222).
#   bash flow1_launch.sh --dry-run
#   bash flow1_launch.sh --check [cap minutes]                       time rule + pack only (no host contact)
#   bash flow1_launch.sh [HH:MM deadline, 21:15] [cap minutes, 195] [engine file allowed to differ ...]
# Refuses when fewer than cap + 15 minutes remain before 21:30 Taiwan (3 h 30 min for the full plan); a shorter plan
# is given explicitly as the cap. The pack (eval/flow1/matrix.py pack) refuses uncommitted job or engine files.
# Order: local checks and pack, read-only host checks, upload, and only then unpack and start the job. The job stops
# the DEMO itself under its shutdown trap; a failure here leaves the host as it was (DEMO up, nothing unpacked).
# Taiwan time is computed with the fixed offset TZ=UTC-8, as in the job (this machine has tzdata; one rule everywhere).
# FLOW1_TMP is for the CPU tests only.
set -euo pipefail
cd /data/Dexmart/rag
TMPD=${FLOW1_TMP:-/data/tmp/flow1}
PACK=$TMPD/flow1_job.tgz
if [ "${1:-}" = --dry-run ]; then
  echo 'check: minutes left before 21:30 Taiwan >= cap + 15'
  echo "pack: python3 eval/flow1/matrix.py pack --out $PACK (job code, the five question files, the six Complete-1 phrasings, the manifest of commit and engine hashes)"
  echo 'host (ssh -p 2222 ubuntu@127.0.0.1), read-only: the engine and its venv exist, no job holds /home/ubuntu/flow1/out/job.lock'
  echo 'upload: scp -> /home/ubuntu/flow1_job.tgz'
  echo 'host: unpack to /home/ubuntu/flow1/job, check the commit, setsid nohup bash gpu_flow1.sh <deadline> <cap> <allowed ...>'
  echo 'local: setsid nohup bash flow1_watch.sh (fetch only; restart it any time)'
  exit 0
fi
check() {
  if ! [[ "$1" =~ ^[0-9]{1,3}$ ]] || [ "$1" -lt 10 ] || [ "$1" -gt 195 ]; then
    echo 'flow1 launch refused: cap is 10 to 195 minutes'
    exit 2
  fi
  left=$(( (21*3600 + 30*60 - ($(TZ=UTC-8 date +'10#%H*3600+10#%M*60+10#%S'))) / 60 ))
  if [ "$left" -lt $(( 10#$1 + 15 )) ]; then
    echo "flow1 launch refused: $left min left before 21:30 Taiwan; a $1 min plan needs $(( 10#$1 + 15 )) (a shorter plan: give the cap in minutes)"
    exit 1
  fi
  mkdir -p "$TMPD"
  python3 eval/flow1/matrix.py pack --out "$PACK" --demo-manifest /data/Dexmart/rag-post/gpu_job/mvp3_job_demo_2997be4.manifest.json
  test -s "$PACK"
  test -s "$TMPD/flow1_job.manifest.json"
}
if [ "${1:-}" = --check ]; then
  check "${2:-195}"
  exit 0
fi
DEADLINE=${1:-21:15}
CAP=${2:-195}
ALLOW=("${@:3}")
if ! [[ "$DEADLINE" =~ ^[0-9]{2}:[0-9]{2}$ ]] || [[ "$DEADLINE" > 21:15 ]]; then
  echo 'flow1 launch refused: deadline is HH:MM (Taiwan), 21:15 at the latest'
  exit 2
fi
for path in "${ALLOW[@]}"; do
  if ! [[ "$path" =~ ^[A-Za-z0-9_./-]+$ ]]; then
    echo 'flow1 launch refused: an allowed-diff path'
    exit 2
  fi
done
check "$CAP"
COMMIT=$(python3 -c 'import json, sys; print(json.load(open(sys.argv[1]))["commit"])' "$TMPD/flow1_job.manifest.json")
if ! [[ "$COMMIT" =~ ^[0-9a-f]{40}$ ]]; then
  echo 'flow1 launch refused: no commit in the manifest'
  exit 1
fi
# read-only: the installed engine is there and no job holds the lock
if ! ssh -p 2222 -i ~/.ssh/isaac_gpu -o BatchMode=yes -o ConnectTimeout=15 ubuntu@127.0.0.1 \
    'test -x /home/ubuntu/rag/.venv-llm/bin/python && test -s /home/ubuntu/rag/demo_manifest.json && { test ! -e /home/ubuntu/flow1/out/job.lock || flock -n /home/ubuntu/flow1/out/job.lock true; }'; then
  echo 'flow1 launch refused: no connection, no installed engine, or a job is running (nothing changed on the host)'
  exit 1
fi
scp -P 2222 -i ~/.ssh/isaac_gpu -o BatchMode=yes -o ConnectTimeout=15 "$PACK" ubuntu@127.0.0.1:/home/ubuntu/flow1_job.tgz
# unpack, check the commit, and only then start the detached job (set -e on the host)
ssh -p 2222 -i ~/.ssh/isaac_gpu -o BatchMode=yes -o ConnectTimeout=15 ubuntu@127.0.0.1 \
  "set -e; mkdir -p /home/ubuntu/flow1; cd /home/ubuntu/flow1; if [ -e out/job.lock ] && ! flock -n out/job.lock true; then echo 'flow1 launch refused: a job is running'; exit 1; fi; rm -rf job; mkdir job; tar xzf /home/ubuntu/flow1_job.tgz -C job; grep -q '\"commit\": \"$COMMIT\"' job/flow1_manifest.json; test -s job/gpu_flow1.sh; cd job; setsid nohup bash gpu_flow1.sh '$DEADLINE' '$CAP' ${ALLOW[*]} </dev/null >/dev/null 2>&1 & sleep 5; tail -n 3 /home/ubuntu/flow1/out/job.log || true"
setsid nohup bash /data/Dexmart/rag/flow1_watch.sh </dev/null >/dev/null 2>&1 &
echo "flow1 launched (commit $COMMIT, deadline $DEADLINE Taiwan, cap $CAP min); watcher log: gpu_job/flow1/watch.log"
