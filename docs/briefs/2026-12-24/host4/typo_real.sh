#!/usr/bin/env bash
# the real model reads the 649 sentences itself; straight to vLLM on the host, not through the product, nobody else asking
set -euo pipefail; source /data/tmp/dx/sys1/tmp-pm24/env.sh
tar cf - -C $T4 und_real.py und-in.jsonl understand_system.txt | "${H[@]}" 'mkdir -p /home/ubuntu/und && tar xf - -C /home/ubuntu/und && cd /home/ubuntu/und && PYTHONUTF8=1 timeout 900 python3 und_real.py und-in.jsonl und-out.jsonl understand_system.txt'
"${H[@]}" 'cat /home/ubuntu/und/und-out.jsonl' >$T4/und-out.jsonl; "$PY" $TW/und_read.py $TW/und-out.jsonl | tee $T4/und-read.txt
