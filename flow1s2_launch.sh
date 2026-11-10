#!/usr/bin/env bash
# Flow-1 step 2 item 18, local launcher (the PM runs it from the flow1 worktree; the instance is freshly booted and the
# SSM tunnel is on 127.0.0.1:2222).
#   bash flow1s2_launch.sh --dry-run
#   bash flow1s2_launch.sh --local          pack + engine archive + matrix.py verify against an unpacked copy here; no host
#   bash flow1s2_launch.sh [HH:MM deadline, 21:15] [cap minutes, 150]
# The engine of this session is the flow1 commit itself, unpacked on the host beside the job (/home/ubuntu/flow1s2/engine)
# with the index directories of the restored 2997be4 tree linked in; the installed tree /home/ubuntu/rag is not changed
# (its venv runs the job). gpu_flow1.sh runs with FLOW1_ROOT / FLOW1_ENGINE / FLOW1_FLOW=1: only the single entry
# (matrix.py run --flow: v1 over all questions, then v2 on v1's fact replies). The job shuts the host down itself.
set -euo pipefail
cd /data/Dexmart/rag-flow1
TMPD=/data/tmp/flow1s2
if [ "${1:-}" = --dry-run ]; then
  echo "pack: matrix.py pack -> $TMPD/flow1_job.tgz (+ manifest); git archive HEAD -> $TMPD/engine.tgz"
  echo 'local check: engine.tgz unpacked, index_mvp3 and index linked, matrix.py verify against the manifest'
  echo 'host (ssh -p 2222 ubuntu@127.0.0.1): venv, index_mvp3/chunks.jsonl and index/ of /home/ubuntu/rag present; no'
  echo '  job lock held; no dexmart-rag-vllm / dexmart-demo unit active (they hold the GPU and port 8000)'
  echo 'host: /home/ubuntu/flow1s2/{job,engine} replaced; engine/index_mvp3 and engine/index -> /home/ubuntu/rag/...'
  echo 'host: FLOW1_ROOT=/home/ubuntu/flow1s2 FLOW1_ENGINE=/home/ubuntu/flow1s2/engine FLOW1_FLOW=1 setsid nohup bash gpu_flow1.sh <deadline> <cap>'
  echo 'local: FLOW1_LOCAL=gpu_job/flow1s2 FLOW1_HOST_OUT=/home/ubuntu/flow1s2/out bash flow1_watch.sh (fetch only; results under /data/Dexmart/rag/gpu_job/flow1s2/)'
  exit 0
fi
if [ -n "$(git status --porcelain --untracked-files=no)" ]; then
  echo 'flow1s2 launch refused: uncommitted changes (the session must be one recorded commit)'
  exit 1
fi
COMMIT=$(git rev-parse HEAD)
mkdir -p "$TMPD"
DEXRAG_MVP=3 /data/Dexmart/rag/.venv/bin/python eval/flow1/matrix.py pack --out "$TMPD/flow1_job.tgz"
git archive --format=tar.gz -o "$TMPD/engine.tgz" "$COMMIT"
grep -q "\"commit\": \"$COMMIT\"" "$TMPD/flow1_job.manifest.json" || { echo 'flow1s2 launch refused: the pack is not HEAD'; exit 1; }
# local proof that an engine directory built this way passes the job's own check (what the host will run first)
rm -rf "$TMPD/check" && mkdir -p "$TMPD/check/engine" "$TMPD/check/out"
tar xzf "$TMPD/engine.tgz" -C "$TMPD/check/engine"
ln -s /data/Dexmart/rag/index_mvp3 "$TMPD/check/engine/index_mvp3"
ln -s /data/Dexmart/rag/index "$TMPD/check/engine/index"
DEXRAG_MVP=3 /data/Dexmart/rag/.venv/bin/python eval/flow1/matrix.py verify --engine "$TMPD/check/engine" \
  --manifest "$TMPD/flow1_job.manifest.json" --out "$TMPD/check/out" --allow-diff index_mvp3/chunks.jsonl
# (allowed here only: this machine's index is not the host's 2997be4 index, eval/complete1/local_index_diff.json; the
# host run has no --allow-diff, so the index there must be the proven one)
if [ "${1:-}" = --local ]; then
  echo "flow1s2 local check passed (commit $COMMIT)"
  exit 0
fi
DEADLINE=${1:-21:15}
CAP=${2:-150}
if ! [[ "$DEADLINE" =~ ^[0-9]{2}:[0-9]{2}$ ]] || [[ "$DEADLINE" > 21:15 ]]; then
  echo 'flow1s2 launch refused: deadline is HH:MM (Taiwan), 21:15 at the latest'
  exit 2
fi
if ! [[ "$CAP" =~ ^[0-9]{2,3}$ ]]; then
  echo 'flow1s2 launch refused: cap is minutes, 10 to 195'
  exit 2
fi
# read-only: what the job needs is there and nothing else holds the GPU
if ! ssh -p 2222 -i ~/.ssh/isaac_gpu -o BatchMode=yes -o ConnectTimeout=15 ubuntu@127.0.0.1 \
    'test -x /home/ubuntu/rag/.venv-llm/bin/python && test -s /home/ubuntu/rag/index_mvp3/chunks.jsonl && test -s /home/ubuntu/rag/index/graph1.jsonl && { test ! -e /home/ubuntu/flow1s2/out/job.lock || flock -n /home/ubuntu/flow1s2/out/job.lock true; } && ! systemctl is-active --quiet dexmart-rag-vllm.service && ! systemctl is-active --quiet dexmart-demo'; then
  echo 'flow1s2 launch refused: no connection, no venv or index on the host, a job is running, or a service holds the GPU (nothing changed on the host)'
  exit 1
fi
scp -P 2222 -i ~/.ssh/isaac_gpu -o BatchMode=yes -o ConnectTimeout=15 "$TMPD/flow1_job.tgz" "$TMPD/engine.tgz" ubuntu@127.0.0.1:/home/ubuntu/
# unpack, link the index, check the commit and the index, and only then start the detached job (set -e on the host)
ssh -p 2222 -i ~/.ssh/isaac_gpu -o BatchMode=yes -o ConnectTimeout=15 ubuntu@127.0.0.1 \
  "set -e; mkdir -p /home/ubuntu/flow1s2; cd /home/ubuntu/flow1s2; if [ -e out/job.lock ] && ! flock -n out/job.lock true; then echo 'flow1s2 launch refused: a job is running'; exit 1; fi; rm -rf job engine; mkdir job engine; tar xzf /home/ubuntu/flow1_job.tgz -C job; tar xzf /home/ubuntu/engine.tgz -C engine; ln -s /home/ubuntu/rag/index_mvp3 engine/index_mvp3; ln -s /home/ubuntu/rag/index engine/index; test -s engine/index_mvp3/chunks.jsonl; test -s engine/flow.py; grep -q '\"commit\": \"$COMMIT\"' job/flow1_manifest.json; test -s job/gpu_flow1.sh; cd job; FLOW1_ROOT=/home/ubuntu/flow1s2 FLOW1_ENGINE=/home/ubuntu/flow1s2/engine FLOW1_FLOW=1 setsid nohup bash gpu_flow1.sh '$DEADLINE' '$CAP' </dev/null >/dev/null 2>&1 & sleep 5; tail -n 3 /home/ubuntu/flow1s2/out/job.log || true"
FLOW1_LOCAL=gpu_job/flow1s2 FLOW1_HOST_OUT=/home/ubuntu/flow1s2/out setsid nohup bash /data/Dexmart/rag-flow1/flow1_watch.sh </dev/null >/dev/null 2>&1 &
echo "flow1s2 launched (commit $COMMIT, deadline $DEADLINE Taiwan, cap $CAP min); watcher log: /data/Dexmart/rag/gpu_job/flow1s2/watch.log"
