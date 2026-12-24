#!/usr/bin/env bash
# rewrite.sh UNTIL: do everyday questions get answered, and does saying them in the manual's words first help? Not the product: the real model rewrites,
# the unchanged service is asked with the customer's words (way), then with the model's words (way-rw; the second wording only where the first got no answer: way-rw2)
set -uo pipefail; source /data/tmp/dx/sys1/tmp-pm24/env.sh; U=$1
"$PY" eval/sys1/accept.py run --out "$OUT-way" --parts probe --probe $TW/talkway.jsonl --until "$U" | tail -n 1
"$PY" $TW/rw_prep.py in; tar cf - -C $T4 rw_real.py rw-in.jsonl rewrite_system.txt | "${H[@]}" 'mkdir -p /home/ubuntu/und && tar xf - -C /home/ubuntu/und && cd /home/ubuntu/und && PYTHONUTF8=1 timeout 300 python3 rw_real.py rw-in.jsonl rw-out.jsonl rewrite_system.txt'
"${H[@]}" 'cat /home/ubuntu/und/rw-out.jsonl' >$T4/rw-out.jsonl
"$PY" $TW/rw_prep.py one && "$PY" eval/sys1/accept.py run --out "$OUT-way-rw" --parts probe --probe $TW/rw-one.jsonl --until "$U" | tail -n 1
"$PY" $TW/rw_prep.py two && "$PY" eval/sys1/accept.py run --out "$OUT-way-rw2" --parts probe --probe $TW/rw-two.jsonl --until "$U" | tail -n 1
"$PY" $TW/rw_prep.py show
