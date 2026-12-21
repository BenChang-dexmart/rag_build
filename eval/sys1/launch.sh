#!/usr/bin/env bash
# Sys-1 A: measures `concurrency` 1 and 4 on the GPU host, one command (laptop side; the PM runs it):
#   bash eval/sys1/launch.sh COMMIT [cap minutes, 85] [--dry-run] [--host-up]
# COMMIT is what is measured, whatever this worktree has checked out; it must hold this folder and the `concurrency` key.
# Checks and packs, gpu_up.sh, uploads, starts job.sh detached, then flow1_watch.sh (a fetch every 60 s, until the host is
# stopped) and summary.py. Results: /data/Dexmart/rag/gpu_job/sys1/run-<commit>/out. Development questions only.
# --dry-run: everything up to gpu_up.sh; no aws, ssh or scp.  --host-up: the host is already up and yours.
# Stopping: until the job runs, any failure here stops a host this run started (gpu_up.sh said `pending`); a host that was
# already running is somebody else's: refused, not stopped. From then on the host stops itself (job.sh), also without this
# laptop. SYS1_INDEX: the folder with index/ and index_mvp3/, checked against the commit's eval/flow1/cand2_index.json.
set -euo pipefail
PATH="$PATH:/home/ben/.local/bin"
CAP=85 DRY= HOSTUP= COMMIT=
for a in "$@"; do
  case "$a" in
    --dry-run) DRY=1 ;;
    --host-up) HOSTUP=1 ;;
    *) if [ -z "$COMMIT" ]; then COMMIT=$a; else CAP=$a; fi ;;
  esac
done
[ -n "$COMMIT" ] || { echo 'usage: launch.sh COMMIT [cap minutes] [--dry-run] [--host-up]'; exit 2; }
[[ "$CAP" =~ ^[1-9][0-9]{1,2}$ ]] || { echo "sys1: cap '$CAP' is not minutes"; exit 2; }
cd "$(dirname "$(readlink -f "$0")")/../.."
COMMIT=$(git rev-parse --verify -q "$COMMIT^{commit}") || { echo 'sys1 refused: no such commit'; exit 1; }
INDEX=$(readlink -f "${SYS1_INDEX:-/data/tmp/dx/cand3}")
ID=i-0c69a8517c63b94f1
AWS=(--profile isaac --region ap-northeast-1)
SSH=(-i /home/ben/.ssh/isaac_gpu -o BatchMode=yes -o ConnectTimeout=15)
HOST=/home/ubuntu/sys1
FETCH=/data/Dexmart/rag/gpu_job/sys1/run-${COMMIT:0:7}
stop_by_hand="aws ${AWS[*]} ec2 stop-instances --instance-ids $ID"
in_time() {  # the host's schedule stops it at 22:00 Taiwan
  [ $(( $(TZ=UTC-8 date +'10#%H*60+10#%M') + CAP + 20 )) -le $(( 21*60 + 30 )) ] \
    || { echo "sys1 refused: $CAP min + 20 do not fit before 21:30 Taiwan"; exit 1; }
}
[ -n "$DRY" ] || in_time

# 1. pack and check
T=$(mktemp -d "${TMPDIR:-/data/tmp}/sys1.XXXXXX")
trap 'rm -rf "$T"' EXIT
mkdir "$T/engine" "$T/up"
git archive --format=tar.gz -o "$T/up/engine.tgz" "$COMMIT"
tar xzf "$T/up/engine.tgz" -C "$T/engine"
for f in conc.py job.sh summary.py; do
  [ -s "$T/engine/eval/sys1/$f" ] || { echo "sys1 refused: the commit has no eval/sys1/$f"; exit 1; }
done
grep -q '"concurrency": 1' "$T/engine/deploy/config.py" || { echo 'sys1 refused: the commit has no `concurrency` setting'; exit 1; }
ln -s "$INDEX/index" "$T/engine/index"
ln -s "$INDEX/index_mvp3" "$T/engine/index_mvp3"
(cd "$T/engine" && python3 eval/flow1/data1_index_check.py eval/flow1/cand2_index.json) \
  || { echo "sys1 refused: $INDEX is not the index the commit pins"; exit 1; }
# the files flow1s2_launch.sh sends: no vector cache, the host encodes the chunks itself
(cd "$INDEX" && tar czf "$T/up/index.tgz" index_mvp3/chunks.jsonl index_mvp3/blocks.jsonl index_mvp3/report.json \
  index_mvp3/cleaned index/*.jsonl index/*.json)
(cd "$T/up" && sha256sum engine.tgz index.tgz >sys1.sha256)
echo "sys1: commit $COMMIT, cap $CAP min, $(du -ch "$T/up"/*.tgz | tail -1 | cut -f1) to send, results in $FETCH/out"
if [ -n "$DRY" ]; then
  python3 "$T/engine/eval/sys1/conc.py" plan
  echo 'sys1 dry run passed (nothing sent, no host started)'
  exit 0
fi

# 2. the host
UPLOG=$T/gpu_up.out
stop_ours() {
  rc=$?
  trap - EXIT INT TERM
  set +e
  if [ -n "$HOSTUP" ] || grep -q 'gpu_up: host pending' "$UPLOG"; then
    echo "sys1: failed before the job ran (exit $rc): stopping the host"
    aws "${AWS[@]}" ec2 stop-instances --instance-ids "$ID" --query 'StoppingInstances[0].CurrentState.Name' --output text \
      && aws "${AWS[@]}" ec2 wait instance-stopped --instance-ids "$ID" && echo 'sys1: the host is stopped' \
      || echo "sys1: HOST NOT CONFIRMED STOPPED; by hand: $stop_by_hand"
  elif ! grep -q 'gave up\|login expired\|start-instances failed' "$UPLOG"; then
    echo "sys1: this run did not see the host start; it is left alone. If it is yours: $stop_by_hand"
  fi
  rm -rf "$T"
  exit "$rc"
}
: >"$UPLOG"
trap stop_ours EXIT
trap 'exit 143' TERM
trap 'exit 130' INT
bash /data/Dexmart/rag/gpu_up.sh 2>&1 | tee "$UPLOG"
if [ -z "$HOSTUP" ] && ! grep -q 'gpu_up: host pending' "$UPLOG"; then
  echo 'sys1 refused: the host was already running (somebody else may be using it); if it is yours, add --host-up'
  exit 1
fi
in_time  # gpu_up.sh may have waited for capacity
on_host() { ssh -p 2222 "${SSH[@]}" ubuntu@127.0.0.1 "$@"; }
rc=0
on_host "if test -e $HOST/out/job.lock && ! flock -n $HOST/out/job.lock true; then exit 3; fi
  test -x /home/ubuntu/rag/.venv-llm/bin/python && ! systemctl is-active --quiet dexmart-rag-vllm.service && ! systemctl is-active --quiet dexmart-demo" || rc=$?
if [ "$rc" = 3 ]; then
  trap 'rm -rf "$T"' EXIT
  echo 'sys1 refused: a sys1 job is running on the host (it shuts the host down itself)'
  exit 3
fi
[ "$rc" = 0 ] || { echo 'sys1 refused: no connection, no venv, or a service holds the GPU'; exit 1; }
on_host "sudo shutdown -h +$(( CAP + 30 ))"  # should this laptop go away before the job runs; job.sh sets its own
scp -P 2222 "${SSH[@]}" "$T/up/engine.tgz" "$T/up/index.tgz" "$T/up/sys1.sha256" ubuntu@127.0.0.1:/home/ubuntu/
on_host "set -e; cd /home/ubuntu; sha256sum --quiet -c sys1.sha256; mkdir -p $HOST; cd $HOST
  if [ -d out ]; then mv out out-old-\$(date +%s); fi
  rm -rf engine; mkdir engine; tar xzf /home/ubuntu/engine.tgz -C engine; tar xzf /home/ubuntu/index.tgz -C engine; cd engine
  setsid nohup bash eval/sys1/job.sh $COMMIT $CAP </dev/null >/dev/null 2>&1 &
  sleep 5; grep -q 'start: session' $HOST/out/job.log; cat $HOST/out/job.log"

# 3. the job owns the host from here: fetch until it is stopped, then the report
trap 'rm -rf "$T"' EXIT
trap - INT TERM
if [ -e "$FETCH" ]; then mv "$FETCH" "$FETCH-old-$(date +%s)"; fi
mkdir -p "$FETCH"
chmod 700 "$FETCH"
echo "sys1: the job runs; watcher log $FETCH/watch.log"
rc=0
FLOW1_LOCAL=$FETCH FLOW1_HOST_OUT=$HOST/out setsid --wait bash "$PWD/flow1_watch.sh" </dev/null || rc=$?
if [ "$rc" != 0 ]; then
  echo "sys1: the watcher ended with $rc ($FETCH/watch.log); stopping the host (its results stay on its disk)"
  aws "${AWS[@]}" ec2 stop-instances --instance-ids "$ID" --query 'StoppingInstances[0].CurrentState.Name' --output text \
    && aws "${AWS[@]}" ec2 wait instance-stopped --instance-ids "$ID" && echo 'sys1: the host is stopped' \
    || echo "sys1: HOST NOT CONFIRMED STOPPED; by hand: $stop_by_hand"
else
  echo 'sys1: the host is stopped'
fi
python3 "$T/engine/eval/sys1/summary.py" "$FETCH/out"
