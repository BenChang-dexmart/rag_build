#!/usr/bin/env bash
# bank.sh UNTIL: 400 facts in everyday wording, 4 at once; what is not answered is reworded by the host's model and asked again
set -uo pipefail; source /data/tmp/dx/sys1/tmp-pm24/env.sh; U=$1
"$PY" eval/sys1/accept.py run --out "$OUT-bank" --parts four --probe $TW/bank-1.jsonl --until "$U" | tail -n 1
"$PY" $TW/bank_prep.py in; tar cf - -C $T4 rw_real.py bk-in.jsonl rewrite_system.txt | "${H[@]}" 'mkdir -p /home/ubuntu/und && tar xf - -C /home/ubuntu/und && cd /home/ubuntu/und && PYTHONUTF8=1 timeout 400 python3 rw_real.py bk-in.jsonl bk-out.jsonl rewrite_system.txt'
"${H[@]}" 'cat /home/ubuntu/und/bk-out.jsonl' >$T4/bk-out.jsonl; "$PY" $TW/bank_prep.py two
"$PY" eval/sys1/accept.py run --out "$OUT-bank-rw" --parts four --probe $TW/bank-2.jsonl --until "$U" | tail -n 1
"$PY" $TW/bank_prep.py show
