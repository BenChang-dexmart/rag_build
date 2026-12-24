#!/usr/bin/env bash
# Fifth host run (docs/briefs/2026-12-24/host-run-5.md), hands-free: start, install check, questions, conversations, records, stop, `stopped`.
# Whatever happens after the start, the host is stopped at the end. Log: night.log
set -uo pipefail; export V=b; source /data/tmp/dx/sys1/tmp-pm24/env.sh; PM=/c/data/tmp/dx/sys1/pm; ASK=21:05
ID=i-0c69a8517c63b94f1; state() { aws ec2 describe-instances --profile isaac --region ap-northeast-1 --instance-ids $ID --query 'Reservations[].Instances[].State.Name' --output text; }
say() { echo "## $(date +%T) $*"; }
[ "$(date +%H%M)" -lt 1930 ] || { say "after 19:30: not started"; exit 1; }
[ "$(state)" = stopped ] || { say "the host is not stopped: not started"; exit 1; }
touch $PM/HOST_ON; echo "$(date '+%F %T') start 4b $COMMIT" >>"$SESSION"; say "start $COMMIT ${SETS[*]} DEXRAG_DETAIL=1"
end() { say "down"; echo "$(date '+%F %T') down 4b" >>"$SESSION"; bash eval/sys1/demo_up.sh --down >$T4/down-b.log 2>&1; say "down rc $?"; tail -n 2 $T4/down-b.log
        for i in $(seq 1 30); do s=$(state); [ "$s" = stopped ] && break; sleep 20; done; say "host: $s"; rm -f $PM/HOST_ON $PM/PRIO; }
trap end EXIT
bash eval/sys1/demo_up.sh "$COMMIT" --until 21:30 "${SETS[@]}" --set DEXRAG_DETAIL=1 >"$LOG.b" 2>&1; rc=$?; say "start rc $rc"; tail -n 3 "$LOG.b" | cut -c1-200; [ $rc = 0 ] || exit 1
bash $T4/installed.sh || { say "installed files differ"; exit 1; }
"${H[@]}" 'for p in $(pgrep -f deploy.worker) $(pgrep -f "deploy.app|uvicorn"); do sudo cat /proc/$p/environ | tr "\0" "\n" | grep -E "^DEXRAG_(DETAIL|DESK|HR|HUMAN_MAIL|MVP|ROUTE|S1)="; done | sort | uniq -c' || say "switches could not be read"
say "50 questions, 60 lines"; "$PY" eval/sys1/accept.py run --out "$OUT" --parts probe,pairs --until $ASK | tail -n 3
say "101 conversations"; "$PY" $TW/talks.py $TW/talks-in-b.jsonl $TW/talks-out-b.jsonl $ASK 2 >$T4/talks-b.log 2>&1; tail -n 2 $T4/talks-b.log
say "everyday wording, as asked and in the words of a manual"; bash $T4/rewrite.sh $ASK 2>&1 | tail -n 12
say "50 questions, 4 at once"; "$PY" eval/sys1/accept.py run --out "$OUT" --until $ASK | tail -n 3
say "24 trouble questions"; "$PY" eval/sys1/accept.py run --out "$OUT-fault" --parts four --probe $TW/fault-1.jsonl --until $ASK | tail -n 1
say "400 everyday questions"; bash $T4/bank.sh $ASK 2>&1 | tail -n 12
say "questions end"
