#!/usr/bin/env bash
# One command for a live demo on the GPU host (Windows Git Bash only):
#   demo_up.sh COMMIT --until HH:MM [--set DEXRAG_X=V ...] [--host-up] [--dry-run]    start; page http://127.0.0.1:8810
#   demo_up.sh --redeploy COMMIT [--set ...] [--dry-run]     another commit on the running demo; vLLM keeps running, users log in again
#   demo_up.sh --extend HH:MM                                move the host's shutdown (at least 5 minutes before it: then ssh logins close)
#   demo_up.sh --down                                        fetch the records, stop the host now and wait for `stopped`
#   demo_up.sh --tunnel                                      reopen the page's tunnel window (2223, 8810, and 8812 with the mail); the host is not touched
#   demo_up.sh --tunnel-close                                close both tunnel windows (also 2222); the host is not touched
# Windows laptop, Git Bash: each tunnel is a console window (laptop_win.sh). A window titled DOWN is a dead tunnel: it does not
# restart by itself, it shows the command that reopens it.
# Records (service journals and the request log since the host's boot): gpu_job/sys1/demo/records-<time>/. Only --down fetches
# them; after a stop at --until they are still on the host's disk.
# HH:MM is the next time the clock in Taiwan shows it: at most 6 hours ahead, and not across 22:00, when an outside schedule stops
# the host. So 21:50 is the latest before 22:00; from 22:00 on the time may lie past midnight. (Same rule: suite_host.sh, accept.py.)
# Logins, one per person (demo, demo1 to demo6): /data/Dexmart/rag/gpu_job/sys1/demo/login.txt. Times are Taiwan times.
# Stopping: the host carries its own `shutdown -h` for --until from the first minute, so it also stops without this laptop.
# A failure before the service is ready stops a host this run started. Once it is ready, only --down or --until stops it.
# --host-up: the host is already running and yours (a failure then leaves it on, with the --until shutdown set).
# If the host stops during a show: python3 eval/sys1/fallback.py RECORDS (plays recorded questions on this laptop, http://127.0.0.1:8813).
# --set DEXRAG_DESK=1 --set DEXRAG_HUMAN_MAIL=1: a case handed to a person is mailed to a server on the host that delivers nothing;
#   its page (這封信會長這樣) is http://127.0.0.1:8812. Port 8812 is used only then. $OUT/mail-page is this laptop's note that the
#   running demo has it: written before the tunnel opens, removed by a start without it and by a --redeploy without it once that has ended the mail, ready or failed; --tunnel reads it.
# --set is not remembered: give it again with --redeploy.  DEMO_INDEX: the folder with index/ and index_mvp3/ (default: this repository).
set -euo pipefail
umask 077
PATH="$PATH:$HOME/AppData/Local/Programs/SessionManagerPlugin/bin"
ID=i-0c69a8517c63b94f1
AWS=(--profile isaac --region ap-northeast-1)
SSHO=(-i "$HOME/.ssh/isaac_gpu" -o BatchMode=yes -o StrictHostKeyChecking=accept-new -o ConnectTimeout=15 -o ServerAliveInterval=15 -o ServerAliveCountMax=4)
HOST=/home/ubuntu/sys1demo
OUT=/data/Dexmart/rag/gpu_job/sys1/demo
PORT=8810 MAILPORT=8812 SSHPORT=2223 UNIT=dexmart-demo-tunnel
ports() { echo "$PORT" "$SSHPORT"; if [ -e "$OUT/mail-page" ]; then echo "$MAILPORT"; fi; }  # what the tunnel window holds
on_host() { ssh -p "$SSHPORT" "${SSHO[@]}" ubuntu@127.0.0.1 "$@"; }
# the line to the host was lost while a start waits: a new window in place of the dead or hung one; the host works on by itself
new_line() {
  echo "$(date +%H:%M:%S) demo: the line to the host was lost: opening it again"
  tunnel_open "$UNIT" "$SELF" $(ports) || true
  for _ in $(seq 1 15); do on_host true 2>/dev/null && break; sleep 2; done  # a slow new line is not a lost one
}
SELF=$(readlink -f "$0")
helper_loaded=1
source /data/Dexmart/rag/laptop_win.sh || helper_loaded=0
if [ "$helper_loaded" = 0 ] && [ "${1:-}" != --down ]; then exit 1; fi
close_tunnels() { local rc=0; tunnel_close "$UNIT" $(ports) || rc=1; tunnel_close dexmart-ssh22 2222 || rc=1; return "$rc"; }

if [ "${1:-}" = --tunnel-run ]; then  # inside the window: one SSM session and one ssh; when either dies, both end
  set +e
  tunnel_title "$UNIT"
  aws "${AWS[@]}" ssm start-session --target "$ID" --document-name AWS-StartPortForwardingSession \
    --parameters "portNumber=22,localPortNumber=$SSHPORT" &
  for _ in $(seq 1 30); do listening "$SSHPORT" && break; sleep 1; done
  MAILFWD=()
  if [ -e "$OUT/mail-page" ]; then MAILFWD=(-L "127.0.0.1:$MAILPORT:127.0.0.1:8802"); fi
  ssh -N -o ExitOnForwardFailure=yes -L "127.0.0.1:$PORT:127.0.0.1:8801" "${MAILFWD[@]}" -p "$SSHPORT" "${SSHO[@]}" ubuntu@127.0.0.1
  tunnel_hold "$UNIT" "bash $SELF --tunnel"
  exit 1
fi
if [ "${1:-}" = --tunnel ]; then
  tunnel_open "$UNIT" "$SELF" $(ports) || exit 1
  for _ in $(seq 1 30); do listening "$PORT" && { echo "demo: 127.0.0.1:$PORT is listening"; exit 0; }; sleep 1; done
  echo "demo: 127.0.0.1:$PORT is not listening; see the $UNIT window"; exit 1
fi
if [ "${1:-}" = --tunnel-close ]; then close_tunnels; exit; fi

MODE=up COMMIT= UNTIL= DRY= HOSTUP= SETS=()
while [ $# -gt 0 ]; do
  case "$1" in
    --until) UNTIL=${2:?HH:MM}; shift ;;
    --set) SETS+=("${2:?KEY=VALUE}"); shift ;;
    --redeploy) MODE=redeploy ;;
    --extend) MODE=extend UNTIL=${2:?HH:MM}; shift ;;
    --down) MODE=down ;;
    --host-up) HOSTUP=1 ;;
    --dry-run) DRY=1 ;;
    -*) echo "demo: unknown option $1"; exit 2 ;;
    *) COMMIT=$1 ;;
  esac
  shift
done

stop_host() {
  aws "${AWS[@]}" ec2 stop-instances --instance-ids "$ID" --query 'StoppingInstances[0].CurrentState.Name' --output text \
    && aws "${AWS[@]}" ec2 wait instance-stopped --instance-ids "$ID" && echo 'demo: the host is stopped' && return
  echo "demo: HOST NOT CONFIRMED STOPPED; by hand: aws ${AWS[*]} ec2 stop-instances --instance-ids $ID"
  return 1
}
minutes_left() {  # to the next --until (HH:MM above); at least $1
  [[ "$UNTIL" =~ ^([01][0-9]|2[0-3]):[0-5][0-9]$ ]] || { echo "demo: --until HH:MM is needed, got '$UNTIL'" >&2; return 1; }
  local now s stop
  now=$(( ($(date +%s) + 8*3600) % 86400 ))  # seconds since midnight in Taiwan (UTC+8, no summer time)
  s=$(( (10#${UNTIL%:*}*3600 + 10#${UNTIL#*:}*60 - now + 86400) % 86400 ))
  stop=$(( (22*3600 - now + 86399) % 86400 + 1 ))  # to the next 22:00; at 22:00:00 that is tomorrow's
  if [ "$s" -gt $(( 6*3600 )) ]; then
    echo "demo refused: the next $UNTIL in Taiwan is $(( s/3600 )) h $(( s%3600/60 )) min away, more than 6 hours (a time already past counts as tomorrow's)" >&2; return 1
  elif [ "$s" -gt $(( stop - 600 )) ]; then
    echo "demo refused: $UNTIL is after 21:50, and the host's schedule stops it at 22:00. Give 21:50 or earlier, or start after 22:00" >&2; return 1
  elif [ "$s" -lt $(( $1*60 )) ]; then
    echo "demo refused: $UNTIL is under $1 minutes away" >&2; return 1
  fi
  echo $(( s/60 ))
}
fetch_records() {  # bounded: a dead tunnel must not hold up the stop
  local d
  d=$OUT/records-$(date +%Y%m%d-%H%M%S)
  mkdir -p "$d" && chmod 700 "$OUT" "$d" || return 1
  timeout --kill-after=10 180 ssh -p "$SSHPORT" "${SSHO[@]}" ubuntu@127.0.0.1 "set -e; t=\$(mktemp -d); trap 'sudo rm -rf \$t' EXIT; mkdir \$t/service
    for u in vllm web worker@L3 mail; do sudo journalctl -b -u dexmart-rag-\$u.service --no-pager -o short-iso >\$t/service/\$u.log; done
    cp $HOST/work/public/job.log \$t/service/ || true
    sudo find /var/lib/dexmart-rag/logs -type f -newermt \"\$(uptime -s)\" -exec cp -t \$t --parents {} +
    sudo tar cz -C \$t ." >"$d/records.tgz" && tar xzf "$d/records.tgz" -C "$d" --no-same-permissions && rm "$d/records.tgz" || return 1
  echo "demo: records in $d ($(find "$d" -type f | wc -l) files, $(find "$d/var" -type f 2>/dev/null | wc -l) of the request log)"
}
if [ "$MODE" = extend ]; then
  N=$(minutes_left 5)
  on_host "sudo shutdown -h +$N" || { echo 'demo: NOT extended, the earlier shutdown time stands'; exit 1; }
  echo "demo: the host now stops itself at $UNTIL"
  exit 0
fi
if [ "$MODE" = down ]; then
  rc=0
  fetch_records || echo 'demo: RECORDS NOT FETCHED (they stay on the host disk); stopping the host anyway'
  stop_host || rc=1
  if [ "$helper_loaded" = 0 ]; then
    echo 'demo: tunnel windows must be closed by hand' >&2
    rc=1
  else
    close_tunnels || rc=1
  fi
  exit "$rc"
fi

# 1. local checks and the pack (as launch.sh)
cd "$(dirname "$(readlink -f "$0")")/../.."
COMMIT=$(git rev-parse --verify -q "${COMMIT:-none}^{commit}") || { echo 'demo refused: no such commit'; exit 1; }
[ "$MODE" = redeploy ] || minutes_left 30 >/dev/null
MAIL=
if [[ " ${SETS[*]} " == *" DEXRAG_HUMAN_MAIL=1 "* ]]; then MAIL=1; fi
if ! tunnel_alive "$UNIT"; then
  for p in "$PORT" "$SSHPORT" ${MAIL:+"$MAILPORT"}; do
    if listening "$p"; then echo "demo refused: local port $p is in use"; exit 1; fi
  done
elif [ -n "$MAIL" ] && [ ! -e "$OUT/mail-page" ] && listening "$MAILPORT"; then
  echo "demo refused: local port $MAILPORT is in use (if by the $UNIT window: demo_up.sh --tunnel, then again)"; exit 1
fi
if git grep -lE '^(<<<<<<<|>>>>>>>) ' "$COMMIT" -- '*.py' '*.html' '*.json' '*.sh'; then echo 'demo refused: conflict markers in the commit'; exit 1; fi
INDEX=$(readlink -f "${DEMO_INDEX:-/data/Dexmart/rag}")
T=$(mktemp -d "${TMPDIR:-/data/tmp}/demo.XXXXXX")
trap 'rm -rf "$T"' EXIT
mkdir "$T/engine" "$T/up"
git archive --format=tar.gz -o "$T/up/engine.tgz" "$COMMIT"
tar xzf "$T/up/engine.tgz" -C "$T/engine"
[ -s "$T/engine/eval/sys1/demo_host.py" ] || { echo 'demo refused: the commit has no eval/sys1/demo_host.py'; exit 1; }
# index/ of the main repository also holds five files of the October index, which the demo does not use
(cd "$INDEX" && tar czf "$T/up/index.tgz" --exclude=index/{blocks,chunks,lookup}.jsonl --exclude=index/{lookup.meta,report}.json \
  index_mvp3/chunks.jsonl index_mvp3/blocks.jsonl index_mvp3/report.json index_mvp3/cleaned index/*.jsonl index/*.json)
tar xzf "$T/up/index.tgz" -C "$T/engine"  # as on the host: what is checked is what is sent
(cd "$T/engine" && python3 eval/flow1/data1_index_check.py eval/flow1/cand2_index.json) || { echo "demo refused: $INDEX is not the index the commit pins"; exit 1; }
python3 "$T/engine/eval/sys1/demo_host.py" settings "${SETS[@]}"
(cd "$T/up" && sha256sum engine.tgz index.tgz >demo.sha256)
mkdir -p "$OUT"
chmod 700 "$OUT"
echo "demo: $MODE $COMMIT, $(du -ch "$T/up"/*.tgz | tail -1 | cut -f1) to send"
if [ -n "$DRY" ]; then echo 'demo dry run passed (nothing sent, no host started)'; exit 0; fi

# 2. the host
if [ "$MODE" = up ]; then
  : >"$T/gpu_up.out"
  not_ready() {
    rc=$?
    trap - EXIT INT TERM HUP
    set +e
    if [ "$(on_host "cat $HOST/work/RESULT" 2>/dev/null)" = ok ] && [ -n "${STARTED:-}" ]; then
      echo 'demo: this script ended, but the service is ready and stays up (--down stops it)'
    elif grep -q 'gpu_up: host pending' "$T/gpu_up.out"; then
      echo "demo: failed before the service was ready (exit $rc): stopping the host"
      stop_host
      close_tunnels
    else
      echo 'demo: this run did not start a host, so it stops none; if one is running and yours: demo_up.sh --down'
    fi
    rm -rf "$T"
    exit "$rc"
  }
  trap not_ready EXIT
  trap 'exit 130' INT
  trap 'exit 143' TERM
  trap 'exit 129' HUP
  # an SSM session of an earlier boot stays `active` but leads nowhere, and gpu_up.sh would wait on it
  if ! ssh -p 2222 "${SSHO[@]}" ubuntu@127.0.0.1 true 2>/dev/null; then tunnel_close dexmart-ssh22 2222 || true; fi
  bash /data/Dexmart/rag/gpu_up.sh 2>&1 | tee "$T/gpu_up.out"
  if [ -z "$HOSTUP" ] && ! grep -q 'gpu_up: host pending' "$T/gpu_up.out"; then
    echo 'demo refused: the host was already running. The running demo: --redeploy COMMIT. Otherwise, if it is yours: --host-up'
    exit 1
  fi
  N=$(minutes_left 15)
  ssh -p 2222 "${SSHO[@]}" ubuntu@127.0.0.1 "sudo shutdown -h +$N"
fi
if [ -n "$MAIL" ]; then : >"$OUT/mail-page"; elif [ "$MODE" = up ]; then rm -f "$OUT/mail-page"; fi  # no other demo runs then
if ! tunnel_alive "$UNIT" || { [ -n "$MAIL" ] && ! listening "$MAILPORT"; }; then tunnel_open "$UNIT" "$SELF" $(ports); fi
for i in $(seq 1 30); do
  if on_host true 2>/dev/null; then break; fi
  [ "$i" -lt 30 ] || { echo 'demo: no ssh through the tunnel'; exit 1; }
  sleep 4
done

# 3. send, install (detached on the host), wait for RESULT
KEEP='rm -rf work' FLAG=
if [ "$MODE" = redeploy ]; then
  on_host "grep -qx \$(cat /proc/sys/kernel/random/boot_id) $HOST/READY" || { echo 'demo refused: no demo of this boot to redeploy'; exit 1; }
  KEEP="rm -f work/public/job.log" FLAG=--redeploy
fi
on_host "mkdir -p $HOST; rm -f $HOST/work/RESULT"
for i in 1 2 3; do
  scp -P "$SSHPORT" "${SSHO[@]}" "$T/up/engine.tgz" "$T/up/index.tgz" "$T/up/demo.sha256" "ubuntu@127.0.0.1:$HOST/" && break
  [ "$i" -lt 3 ] || { echo 'demo: the upload failed three times'; exit 1; }
  new_line
done
args=
for s in "${SETS[@]}"; do args+=" --set $(printf %q "$s")"; done
on_host "set -e; cd $HOST; exec 9>lock; flock -n 9; sha256sum --quiet -c demo.sha256; $KEEP; mkdir -p -m 700 work/private
  rm -rf engine; mkdir engine; tar xzf engine.tgz -C engine; tar xzf index.tgz -C engine
  HF_HUB_OFFLINE=1 setsid nohup /home/ubuntu/rag/.venv-llm/bin/python engine/eval/sys1/demo_host.py up --work $HOST/work --engine $HOST/engine \
    --commit $COMMIT $FLAG $args </dev/null >>driver.out 2>&1 &"
STARTED=1
end=$(( $(date +%s) + 40 * 60 )) shown=0 r= lost=0
while [ -z "$r" ]; do
  [ "$(date +%s)" -lt "$end" ] || { echo 'demo: no result after 40 minutes'; exit 1; }
  sleep 5
  if log=$(on_host "cat $HOST/work/public/job.log $HOST/work/RESULT 2>/dev/null || true" 2>/dev/null); then
    tail -n +$(( shown + 1 )) <<<"$log" | sed '/^$/d'
    shown=$(grep -c . <<<"$log" || true)
    r=$(grep -E '^(ok|failed)' <<<"$log" || true)
    lost=0
  elif [ $(( ++lost % 4 )) = 0 ]; then new_line  # up to 80 s without an answer
  fi
done
# a --redeploy without the mail, ready or failed: demo_host.py ends the mail of the earlier start just before its install
if [ -z "$MAIL" ] && grep -q ' install: start' <<<"$log"; then rm -f "$OUT/mail-page"; fi
if [ "$r" != ok ]; then
  on_host "tail -n 40 $HOST/driver.out; cat $HOST/work/public/start/evidence.txt" >"$OUT/failed.txt" 2>/dev/null || true
  echo "demo: $r (details: $OUT/failed.txt)"
  [ "$MODE" = up ] || echo 'demo: the host stays up; to go back: --redeploy with the previous commit'
  exit 1
fi

# 4. ready: from here nothing in this script stops the host
trap 'rm -rf "$T"' EXIT
trap - INT TERM HUP
set +e
on_host "cat /proc/sys/kernel/random/boot_id >$HOST/READY"
creds=$(on_host "python3 -c 'import json; [print(u, p) for u, p in json.load(open(\"$HOST/work/private/creds.json\")).items() if u[:4] == \"demo\" and u != \"democheck\"]'")
printf '網址: http://127.0.0.1:%s\n' "$PORT" >"$OUT/login.txt"
while read -r u pw; do printf '帳號: %s\n密碼: %s\n' "$u" "$pw"; done <<<"$creds" >>"$OUT/login.txt"
if [ -n "$MAIL" ]; then printf '信件: http://127.0.0.1:%s\n' "$MAILPORT" >>"$OUT/login.txt"; fi
chmod 600 "$OUT/login.txt"
for i in $(seq 1 12); do
  python3 "$T/engine/eval/sys1/demo_bridge.py" check "http://127.0.0.1:$PORT" "$OUT/login.txt" && break
  [ "$i" -lt 12 ] || { echo "demo: the service is up on the host and stays up, but the laptop cannot log in: see the $UNIT window, reopen it with demo_up.sh --tunnel"; exit 1; }
  sleep 5
done
[ "$MODE" = redeploy ] || echo "demo: the host stops itself at $UNTIL"
echo "demo: ready, http://127.0.0.1:$PORT ; login in $OUT/login.txt"
if [ -n "$MAIL" ]; then echo "demo: the mails (這封信會長這樣): http://127.0.0.1:$MAILPORT"; fi
