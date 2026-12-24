#!/usr/bin/env bash
# ask.sh UNTIL : the questions of version V, in the order of the brief; run again to go on where it stopped
set -uo pipefail; source /data/tmp/dx/sys1/tmp-pm24/env.sh; U=${1:?HH:MM}
echo "== $V $COMMIT $(date +%T)"
[ "$V" = a ] || "$PY" eval/sys1/accept.py run --out "$OUT-show" --parts probe --probe C:/data/tmp/dx/sys1/tmp-askseries/askseries-show.jsonl --until "$U"
"$PY" eval/sys1/accept.py run --out "$OUT" --until "$U"
[ "$V" = a ] || "$PY" eval/sys1/accept.py run --out "$OUT-named4" --parts four --probe C:/data/tmp/dx/sys1/tmp-case/host-pairs.jsonl --until "$U"
echo "== end $(date +%T)"
