# fourth host run (docs/briefs/2026-12-24/host-run-4.md); source it in every step. V: a or b
source /data/Dexmart/rag/eval/sys1/host_env.sh
T4=/data/tmp/dx/sys1/tmp-pm24; TW=C:/data/tmp/dx/sys1/tmp-pm24
SETS=(--set DEXRAG_DESK=1 --set DEXRAG_HUMAN_MAIL=1)
LOG=$D/host-20261224d.log; SESSION=$D/session-20261224.txt
COMMIT=$(cat "$T4/commit-${V:?a or b}")
OUT=C:/data/Dexmart/rag/gpu_job/sys1/demo/accept-20261224d-$V
