#!/usr/bin/env bash
# after every (re)deploy: the installed files against the commit, then new accounts. Exit 1 when a file differs.
set -euo pipefail; source /data/tmp/dx/sys1/tmp-pm24/env.sh
git ls-tree -r "$COMMIT" | awk '$4 !~ /^(docs|eval|reviews|gpu_job|corpus|tech)/ {print $3" "$4}' >$T4/tree-$V.txt
"${H[@]}" 'cat > /tmp/tree.txt; cd /opt/dexmart-rag/app; same=0; diff=0; absent=0; while IFS= read -r l; do h=${l%% *}; f=${l#* }; [ -f "$f" ] || { absent=$((absent+1)); continue; }; g=$( { printf "blob %d\0" "$(stat -c %s "$f")"; cat "$f"; } | sha1sum | cut -c1-40); if [ "$g" = "$h" ]; then same=$((same+1)); else diff=$((diff+1)); echo "DIFFERENT $f"; fi; done </tmp/tree.txt; rm /tmp/tree.txt; echo "installed files equal to the commit: $same, different: $diff, not installed: $absent"; [ $diff = 0 ]' <$T4/tree-$V.txt | tee $T4/installed-$V.txt
(umask 077; "${H[@]}" 'cd /home/ubuntu/sys1demo/engine && PYTHONUTF8=1 /home/ubuntu/rag/.venv-llm/bin/python eval/sys1/accept.py accounts' >"$D/accept-login.txt")
echo "accounts: $(grep -c '^帳號' "$D/accept-login.txt")"
