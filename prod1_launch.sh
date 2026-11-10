#!/usr/bin/env bash
# Prod-1 item 9, local launcher (the PM runs it; the instance is already started and the SSM tunnel is on 127.0.0.1:2222).
#   bash prod1_launch.sh --dry-run
#   bash prod1_launch.sh --check <commit>                       9b precondition + time check only (no host contact)
#   bash prod1_launch.sh <commit> <host path of the 206 file> [HH:MM deadline, default 21:15]
# Refuses when fewer minutes remain before 21:30 Taiwan than the session plan (gpu_prod1.py plan), or when an engine
# file differs from the 2997be4 baseline beyond the tidy's one CODE line in mvp3_gpu.py (MILESTONES Prod-1 9b).
# Order (review fix 4): the 206 file is checked on the host, the pack uploaded, unpacked and verified, and only then the
# job starts; the job stops a DEMO unit itself (when one exists) under its shutdown trap. A failure here changes nothing
# on the host but /home/ubuntu/prod1.
# PROD1_TMP is for the CPU tests only.
set -euo pipefail
cd /data/Dexmart/rag
TMPD=${PROD1_TMP:-/data/tmp/prod1}
on_host() { ssh -p 2222 -i ~/.ssh/isaac_gpu -o BatchMode=yes -o ConnectTimeout=15 ubuntu@127.0.0.1 "$@"; }
if [ "${1:-}" = --dry-run ]; then
  echo 'check: python3 gpu_prod1.py check-launch (plan vs minutes left before 21:30 Taiwan); git diff 2997be4..<commit> on the engine files'
  echo "pack: git archive <commit> + deploy/.source_commit -> $TMPD/pack-<commit>.tar.gz"
  echo 'host (ssh -p 2222 ubuntu@127.0.0.1): test -s <206 file>; upload; unpack to /home/ubuntu/prod1/pack and verify its commit'
  echo 'host: setsid nohup bash gpu_prod1.sh <206 file> <deadline> (detached; stops a DEMO unit if any, restores the 2997be4 tree, shuts the host down itself)'
  echo 'local: setsid nohup bash prod1_watch.sh (fetch only; restart it any time)'
  exit 0
fi
check() {
  python3 gpu_prod1.py check-launch || { echo 'prod1 launch refused: not enough time before 21:30 Taiwan'; exit 1; }
  git rev-parse --verify "$1^{commit}" >/dev/null
  stat=$(git diff --numstat 2997be4.."$1" -- mvp4.py reason.py retrieve.py mvp3_gpu.py llm1_host.py gpu.py embed.py \
    mvp_index.py mvp4_prompts/ llm1_prompts/ demo/server.py)
  echo "engine diff 2997be4..$1: ${stat:-none}"
  if [ -n "$stat" ] && [ "$stat" != "$(printf '1\t1\tmvp3_gpu.py')" ]; then
    echo 'prod1 launch refused: the release commit changes the engine beyond the tidy line (9b would measure two stages)'
    exit 1
  fi
}
if [ "${1:-}" = --check ]; then
  check "${2:?commit}"
  exit 0
fi
COMMIT=$(git rev-parse --verify "${1:?usage: prod1_launch.sh <commit> <206 file on the host> [HH:MM] | --check <commit> | --dry-run}^{commit}")
SEALED=${2:?host path of the 206 question file}
DEADLINE=${3:-21:15}
[[ "$SEALED" =~ ^/home/ubuntu/[A-Za-z0-9_./-]+$ ]] || { echo 'prod1 launch refused: the 206 file path'; exit 2; }
if ! [[ "$DEADLINE" =~ ^[0-9]{2}:[0-9]{2}$ ]] || [[ "$DEADLINE" > 21:15 ]]; then
  echo 'prod1 launch refused: deadline is HH:MM, 21:15 at the latest'; exit 2
fi
check "$COMMIT"
mkdir -p "$TMPD"
PACK=$TMPD/pack-$COMMIT.tar
rm -rf "$TMPD/meta" && mkdir -p "$TMPD/meta/deploy"
echo "$COMMIT" >"$TMPD/meta/deploy/.source_commit"
git archive --format=tar -o "$PACK" "$COMMIT"
tar -rf "$PACK" -C "$TMPD/meta" deploy/.source_commit
gzip -f "$PACK"
on_host "test -s '$SEALED' && mkdir -p /home/ubuntu/prod1" || { echo 'prod1 launch refused: the 206 file is not on the host (nothing changed)'; exit 1; }
scp -P 2222 -i ~/.ssh/isaac_gpu -o BatchMode=yes -o ConnectTimeout=15 "$PACK.gz" ubuntu@127.0.0.1:/home/ubuntu/prod1/pack.tar.gz
# unpack (a pack of the same commit is reused), verify, and only then start the detached job (set -e on the host)
on_host "set -e; cd /home/ubuntu/prod1; if [ -e out/private/job.lock ] && ! flock -n out/private/job.lock true; then echo 'prod1 launch refused: a job is running'; exit 1; fi; if [ ! -e pack/deploy/.source_commit ] || [ \"\$(cat pack/deploy/.source_commit)\" != $COMMIT ]; then rm -rf pack; mkdir pack; tar xzf pack.tar.gz -C pack; fi; test \"\$(cat pack/deploy/.source_commit)\" = $COMMIT; test -s pack/gpu_prod1.sh; cd pack; setsid nohup bash gpu_prod1.sh '$SEALED' '$DEADLINE' </dev/null >/dev/null 2>&1 & sleep 5; tail -n 3 /home/ubuntu/prod1/out/public/job.log || true"
setsid nohup bash /data/Dexmart/rag/prod1_watch.sh </dev/null >/dev/null 2>&1 &
echo "prod1 launched ($COMMIT, deadline $DEADLINE Taiwan); watcher: gpu_job/prod1/watch.log"
