#!/usr/bin/env bash
# Flow-1 step 2, local launcher (the PM runs it from the flow1 worktree; the instance is freshly booted and the
# SSM tunnel is on 127.0.0.1:2222). Two sessions, one script:
#   item 18, the dev sets (host root /home/ubuntu/flow1s2, fetched to /data/Dexmart/rag/gpu_job/flow1s2/):
#     bash flow1s2_launch.sh --dry-run | --local | [HH:MM deadline, 21:15] [cap minutes, 150]
#   the stage's sealed set (--sealed; host root /home/ubuntu/flow1s3, fetched to /data/flow1-sealed/run/, never
#   under the repository): the two question files are copied to /home/ubuntu/flow1s3/sealed/ (mode 600) with a
#   sets.json beside them, and the job runs matrix.py --flow --sets on them instead of the dev sets.
#     bash flow1s2_launch.sh --sealed --dry-run | --local | [HH:MM deadline, 21:15] [cap minutes, 195]
#   --local: pack + engine archive + matrix.py verify against an unpacked copy here, no host; with --sealed also the
#   question files: they exist, parse, ids unique across both; prints counts per set and label only, and the session
#   estimate. --sealed refuses a cap below the estimate + 15 min (matrix.py sets).
# The engine of the session is the flow1 commit itself, unpacked on the host beside the job (<root>/engine) with the
# index directories of the restored 2997be4 tree linked in; the installed tree /home/ubuntu/rag is not changed (its
# venv runs the job). gpu_flow1.sh runs with FLOW1_ROOT / FLOW1_ENGINE / FLOW1_FLOW=1 (+ FLOW1_SETS when sealed):
# only the single entry (matrix.py run --flow: the chosen version over all questions, then the reference on its fact
# replies). The job shuts the host down itself.
#   Update-1 (--upd1, 2026-11-23; the dev sets on the new corpus, from master in /data/Dexmart/rag): host root
#   /home/ubuntu/upd1, fetched to gpu_job/upd1/; the pack pins the new chunks (gpu_job/upd1/index_proof.json); the new
#   index_mvp3 (chunks, blocks, report, cleaned) and index/*.json[l] travel and are unpacked under
#   /home/ubuntu/upd1/index_src, which engine/index_mvp3 and engine/index link to (the installed /home/ubuntu/rag and its
#   index are not touched); vectors and rerank are computed live on the GPU; FLOW1_NO_REF=1: the chosen version only.
#     bash flow1s2_launch.sh --upd1 --dry-run | --local | [HH:MM deadline, 21:15] [cap minutes, 150]
#   Truth-1 T7 (--upd1 --truth1 | --upd1 --truth1-only, 2026-11-23): the same session under its own root
#   /home/ubuntu/truth1 (fetched to gpu_job/truth1/); before the matrix (or instead of it, --truth1-only) gpu_flow1.sh
#   replays the meaning check on eval/truth1/dev_input.jsonl (FLOW1_TRUTH1). TRUTH1_SEALED=FILE (a sealed input the
#   sealed-judge made with eval/truth1/replay.py prepare) travels to /home/ubuntu/truth1/sealed/ (dir 700, file 600);
#   its result holds ids and verdicts only. --local also runs the replay with a fake verdict on the unpacked engine.
#     bash flow1s2_launch.sh --upd1 --truth1[-only] --dry-run | --local | [HH:MM deadline, 21:15] [cap minutes, 150]
#   Gate-2 acceptance session (--upd1 --gate2, 2026-11-24): root /home/ubuntu/gate2, fetched to /data/gate2-sealed/run/; the
#   old sealed pair (FACT, SCEN below) and /data/gate2-sealed/{facts,simple,advanced}.jsonl go to $HOST/sealed/ (700,
#   files 600) with five sets files; gpu_flow1.sh runs FLOW1_GATE2 rows (dev, old off, Gate-2 off, then think mode:
#   old scenario, Gate-2 simple, old fact). --local also parses the sealed files (counts only).
#     bash flow1s2_launch.sh --upd1 --gate2 --dry-run | --local | [HH:MM deadline, 21:15] [cap minutes, 195]
#   GPU dev run 1 (--upd1 --gpu1, 2026-11-24, after batches 1 and 2): root /home/ubuntu/gpu1, fetched to
#   /data/gpu1-sealed/run/ (outside the repository: it holds sealed replies); rows dev, dev_proto (the engine's
#   eval/proto/dev_proto.jsonl) and old_off (mvp10 fact + flow1 scenario), thinking off only (FLOW1_ROWS). Only the old
#   sealed pair travels (sealed/, 700, files 600); no Gate-2 file. --local also parses them (counts only).
#     bash flow1s2_launch.sh --upd1 --gpu1 --dry-run | --local | [HH:MM deadline, 21:15] [cap minutes, 180]
#   S3b dev session (--upd1 --gpu1 --s3b, 2026-11-24, reviews/2026-11-24-fable-Simplify1-cpu3.md): as --gpu1 under root
#   /home/ubuntu/s3b, fetched to /data/Dexmart/rag/gpu_job/s3b/; no sealed file travels or is read; thinking off;
#   dev_proto and dev_neg (eval/proto/dev_neg.jsonl, only when HEAD tracks it: the engine is git archive HEAD) each with
#   DEXRAG_S3B off then on (row field 4), then dev_s3b once with S3b on (the five dev sets + Complete-1; Fable plan
#   2026-11-24). sealed/ holds the sets files only.
#     bash flow1s2_launch.sh --upd1 --gpu1 --s3b --dry-run | --local | [HH:MM deadline, 21:15] [cap minutes, 180]
#   Dev session 2 (--upd1 --gpu1 --dev2, 2026-11-24): as --s3b (dev sets only, no sealed file, the same refusals) under
#   root /home/ubuntu/dev2, fetched to /data/Dexmart/rag/gpu_job/dev2/; thinking off, DEXRAG_S3B unset; rows dev_sel,
#   dev_overlap, dev_proto, dev_neg (each must be tracked in HEAD), then dev (the five dev sets + Complete-1).
#     bash flow1s2_launch.sh --upd1 --gpu1 --dev2 --dry-run | --local | [HH:MM deadline, 21:15] [cap minutes, 180]
# FLOW1_TMP / FLOW1_FACT / FLOW1_SCENARIO / FLOW1_FETCH / FLOW1_GATE2_DIR are for the CPU tests only.
set -euo pipefail
UPD1=
if [ "${1:-}" = --upd1 ]; then
  UPD1=1
  shift
  cd "${FLOW1_REPO:-/data/Dexmart/rag}"  # a clean worktree of master may stand in (GPU session 3, 2026-11-23)
else
  cd /data/Dexmart/rag-flow1
fi
TRUTH1=
case "${1:-}" in
  --truth1) TRUTH1=1; shift ;;
  --truth1-only) TRUTH1=only; shift ;;
  --truth1-t8) TRUTH1=t8; shift ;;  # T7, then (rules (i) and (ii) holding) the matrix switch off and on (lenient)
esac
GATE2=
if [ "${1:-}" = --gate2 ]; then
  if [ -z "$UPD1" ] || [ -n "$TRUTH1" ]; then
    echo "launch refused: --gate2 runs with --upd1 only (bash flow1s2_launch.sh --upd1 --gate2 ...)"
    exit 2
  fi
  GATE2=1
  shift
fi
GPU1=
if [ "${1:-}" = --gpu1 ]; then
  if [ -z "$UPD1" ] || [ -n "$TRUTH1" ]; then
    echo "launch refused: --gpu1 runs with --upd1 only (bash flow1s2_launch.sh --upd1 --gpu1 ...)"
    exit 2
  fi
  GPU1=1
  shift
fi
S3B= DEV2=  # S3B: a dev-only session (--s3b, or --dev2 with its own rows)
if [ "${1:-}" = --s3b ] || [ "${1:-}" = --dev2 ]; then
  if [ -z "$GPU1" ]; then
    echo "launch refused: $1 runs with --upd1 --gpu1 only (bash flow1s2_launch.sh --upd1 --gpu1 $1 ...)"
    exit 2
  fi
  S3B=1
  [ "$1" = --s3b ] || DEV2=1
  shift
fi
if [ -n "$TRUTH1" ] && [ -z "$UPD1" ]; then
  echo "launch refused: --truth1 runs with --upd1 only (bash flow1s2_launch.sh --upd1 --truth1 ...)"
  exit 2
fi
if [ -n "$TRUTH1" ] && [ "${1:-}" = --sealed ]; then
  echo "launch refused: --truth1 has no --sealed session (the sealed replay input goes in TRUTH1_SEALED)"
  exit 2
fi
if [ -n "${TRUTH1_SEALED:-}" ] && { [ -z "$TRUTH1" ] || [ ! -s "$TRUTH1_SEALED" ]; }; then
  echo "launch refused: TRUTH1_SEALED needs --truth1 and a file that is there"
  exit 2
fi
SEALED=
if [ "${1:-}" = --sealed ]; then
  SEALED=1
  shift
fi
if [ -n "$S3B" ] && { [ -n "$GATE2" ] || [ -n "$SEALED" ] || [ -n "${TRUTH1_SEALED:-}" ]; }; then  # every flag is parsed
  echo "launch refused: $([ -n "$DEV2" ] && echo --dev2 || echo --s3b) carries no sealed file (no --gate2, --sealed or TRUTH1_SEALED)"
  exit 2
fi
# matrix.py runs under python3 by name (the CAN guard refuses a program name taken from a variable; 2026-11-23)
FACT=${FLOW1_FACT:-/data/mvp10-sealed/mvp10_holdout.jsonl}
SCEN=${FLOW1_SCENARIO:-/data/flow1-sealed/scenario/questions.jsonl}
G2=${FLOW1_GATE2_DIR:-/data/gate2-sealed}
if [ -n "$DEV2" ]; then
  NAME=dev2 FETCH=${FLOW1_FETCH:-/data/Dexmart/rag/gpu_job/dev2} CAP_DEFAULT=180  # dev sets only (gitignored gpu_job/)
elif [ -n "$S3B" ]; then
  NAME=s3b FETCH=${FLOW1_FETCH:-/data/Dexmart/rag/gpu_job/s3b} CAP_DEFAULT=180  # dev sets only (gitignored gpu_job/)
elif [ -n "$GPU1" ]; then
  NAME=gpu1 FETCH=${FLOW1_FETCH:-/data/gpu1-sealed/run} CAP_DEFAULT=180  # sealed replies: never under the repository
elif [ -n "$GATE2" ]; then
  NAME=gate2 FETCH=${FLOW1_FETCH:-/data/gate2-sealed/run} CAP_DEFAULT=195  # sealed replies: never under the repository
elif [ "$TRUTH1" = t8 ]; then  # a root of its own: no verdict or matrix row of the T7 session is resumed
  NAME=truth1t8 FETCH=gpu_job/truth1t8 CAP_DEFAULT=150
elif [ -n "$TRUTH1" ]; then
  NAME=truth1 FETCH=gpu_job/truth1 CAP_DEFAULT=150
elif [ -n "$UPD1" ]; then
  NAME=upd1 FETCH=gpu_job/upd1 CAP_DEFAULT=150
elif [ -n "$SEALED" ]; then
  NAME=flow1s3 FETCH=${FLOW1_FETCH:-/data/flow1-sealed/run} CAP_DEFAULT=195
else
  NAME=flow1s2 FETCH=gpu_job/flow1s2 CAP_DEFAULT=150  # relative: flow1_watch.sh runs in /data/Dexmart/rag
fi
TMPD=${FLOW1_TMP:-/data/tmp/$NAME}  # job and engine archives and the sets files (paths only); never a question file
HOST=/home/ubuntu/$NAME
case "$FETCH" in /*) WATCHLOG=$FETCH/watch.log ;; *) WATCHLOG=/data/Dexmart/rag/$FETCH/watch.log ;; esac
if [ "${1:-}" = --dry-run ]; then
  [ -z "$SEALED" ] || echo "sealed: matrix.py sets on $FACT and $SCEN (exist, parse, ids unique; counts and estimate only; cap >= estimate + 15)"
  echo "pack: matrix.py pack -> $TMPD/flow1_job.tgz (+ manifest); git archive HEAD -> $TMPD/engine.tgz"
  echo 'local check: engine.tgz unpacked, index_mvp3 and index linked, matrix.py verify against the manifest'
  echo 'host (ssh -p 2222 ubuntu@127.0.0.1): venv, index_mvp3/chunks.jsonl and index/ of /home/ubuntu/rag present; no'
  echo '  job lock held; no dexmart-rag-vllm / dexmart-demo unit active (they hold the GPU and port 8000)'
  echo "host: $HOST/{job,engine} replaced; engine/index_mvp3 and engine/index -> /home/ubuntu/rag/..."
  [ -z "$SEALED" ] || echo "host: the two question files and sets.json -> $HOST/sealed/ (dir 700, files 600)"
  [ -z "$DEV2" ] || echo "host: rows: dev_sel, dev_overlap, dev_proto, dev_neg, dev (DEXRAG_S3B unset); no sealed file"
  [ -z "$S3B" ] || [ -n "$DEV2" ] || echo "host: rows: dev_proto, dev_proto_s3b, [dev_neg, dev_neg_s3b if HEAD tracks eval/proto/dev_neg.jsonl], dev_s3b (DEXRAG_S3B=1 on *_s3b); no sealed file"
  [ -z "$TRUTH1" ] || echo "host: FLOW1_TRUTH1=$TRUTH1: replay.py run on engine/eval/truth1/dev_input.jsonl -> out/truth1/${TRUTH1_SEALED:+; $TRUTH1_SEALED -> $HOST/sealed/truth1_input.jsonl -> out/truth1_sealed/}"
  echo "host: FLOW1_ROOT=$HOST FLOW1_ENGINE=$HOST/engine FLOW1_FLOW=1${SEALED:+ FLOW1_SETS=$HOST/sealed/sets.json} setsid nohup bash gpu_flow1.sh <deadline> <cap>"
  echo "local: FLOW1_LOCAL=$FETCH FLOW1_HOST_OUT=$HOST/out bash flow1_watch.sh (fetch only; log $WATCHLOG)"
  exit 0
fi
if [ "${1:-}" != --local ]; then
  DEADLINE=${1:-21:15}
  CAP=${2:-$CAP_DEFAULT}
  if ! [[ "$DEADLINE" =~ ^[0-9]{2}:[0-9]{2}$ ]] || [[ "$DEADLINE" > 21:15 ]]; then
    echo "$NAME launch refused: deadline is HH:MM (Taiwan), 21:15 at the latest"
    exit 2
  fi
  if ! [[ "$CAP" =~ ^[0-9]{2,3}$ ]] || [ "$((10#$CAP))" -lt 10 ] || [ "$((10#$CAP))" -gt 195 ]; then
    echo "$NAME launch refused: cap is minutes, 10 to 195"
    exit 2
  fi
  # the job's hard stop is the smaller of the cap and the time left to the deadline (gpu_flow1.sh, Taiwan = UTC-8)
  LEFT=$(( (10#${DEADLINE%:*}*3600 + 10#${DEADLINE#*:}*60 - ($(TZ=UTC-8 date +'10#%H*3600+10#%M*60+10#%S'))) / 60 ))
  STOP=$(( LEFT < 10#$CAP ? LEFT : 10#$CAP ))
  if [ "$STOP" -lt 10 ]; then
    echo "$NAME launch refused: $LEFT min left before the $DEADLINE deadline (Taiwan); the job needs 10 at least"
    exit 1
  fi
fi
if [ -n "$(git status --porcelain --untracked-files=no)" ]; then
  echo "$NAME launch refused: uncommitted changes (the session must be one recorded commit)"
  exit 1
fi
mkdir -p "$TMPD"
if [ -n "$SEALED" ]; then
  printf '[["sealed_fact", "%s"], ["sealed_scenario", "%s"]]\n' "$FACT" "$SCEN" >"$TMPD/sets.local.json"
  printf '[["sealed_fact", "%s"], ["sealed_scenario", "%s"]]\n' "$HOST/sealed/mvp10_holdout.jsonl" \
    "$HOST/sealed/questions.jsonl" >"$TMPD/sets.json"
  if ! python3 eval/flow1/matrix.py sets --sets "$TMPD/sets.local.json" ${STOP:+--cap "$STOP"}; then
    echo "$NAME launch refused: the question files (above: missing, unreadable, ids not unique) or the hard stop${STOP:+ ($STOP min = the smaller of cap $CAP and the $LEFT min left before $DEADLINE Taiwan)}"
    exit 1
  fi
fi
if [ -n "$GATE2" ]; then  # the sets files (host paths) and the local parse of every sealed file (counts only)
  mkdir -p "$TMPD/sets"
  S=$HOST/sealed
  printf '[["sealed_fact", "%s"], ["sealed_scenario", "%s"]]\n' "$S/mvp10_holdout.jsonl" "$S/questions.jsonl" >"$TMPD/sets/old.json"
  printf '[["sealed_scenario", "%s"]]\n' "$S/questions.jsonl" >"$TMPD/sets/old_scen.json"
  printf '[["sealed_fact", "%s"]]\n' "$S/mvp10_holdout.jsonl" >"$TMPD/sets/old_fact.json"
  printf '[["g2_facts", "%s"], ["g2_simple", "%s"], ["g2_advanced", "%s"]]\n' "$S/facts.jsonl" "$S/simple.jsonl" \
    "$S/advanced.jsonl" >"$TMPD/sets/g2.json"
  printf '[["g2_simple", "%s"]]\n' "$S/simple.jsonl" >"$TMPD/sets/g2_simple.json"
  printf '[["sealed_fact", "%s"], ["sealed_scenario", "%s"]]\n' "$FACT" "$SCEN" >"$TMPD/sets.local.old.json"
  printf '[["g2_facts", "%s"], ["g2_simple", "%s"], ["g2_advanced", "%s"]]\n' "$G2/facts.jsonl" "$G2/simple.jsonl" \
    "$G2/advanced.jsonl" >"$TMPD/sets.local.g2.json"
  for f in "$TMPD/sets.local.old.json" "$TMPD/sets.local.g2.json"; do
    python3 eval/flow1/matrix.py sets --sets "$f" || { echo "$NAME launch refused: a sealed question file (above)"; exit 1; }
  done
fi
if [ -n "$S3B" ]; then  # the dev sets files (host paths: the engine's copy) and their local parse; nothing sealed
  mkdir -p "$TMPD/sets"
  rm -f "$TMPD/sets/"*.json
  ROWS= LOCAL=
  if [ -n "$DEV2" ]; then  # every set required in HEAD (the engine is git archive HEAD); S3b off on every row
    for f in eval/sel/dev_sel.jsonl eval/overlap/dev_overlap.jsonl eval/proto/dev_proto.jsonl eval/proto/dev_neg.jsonl; do
      s=$(basename "$f" .jsonl)
      git cat-file -e "HEAD:$f" 2>/dev/null || { echo "$NAME launch refused: HEAD does not track $f"; exit 1; }
      git diff --quiet HEAD -- "$f" || { echo "$NAME launch refused: $f differs from HEAD"; exit 1; }
      printf '[["%s", "%s"]]\n' "$s" "$HOST/engine/$f" >"$TMPD/sets/$s.json"
      LOCAL+="${LOCAL:+, }[\"$s\", \"$PWD/$f\"]"
      ROWS+="$s:$s.json:,"
    done
    ROWS+="dev::"  # the five dev sets + Complete-1
  fi
  for s in $([ -n "$DEV2" ] || echo dev_proto dev_neg); do
    if ! git cat-file -e "HEAD:eval/proto/$s.jsonl" 2>/dev/null; then
      [ "$s" = dev_neg ] || { echo "$NAME launch refused: HEAD does not track eval/proto/$s.jsonl"; exit 1; }
      echo "$NAME: eval/proto/$s.jsonl is not in HEAD: its rows are skipped"
      continue
    fi
    git diff --quiet HEAD -- "eval/proto/$s.jsonl" || { echo "$NAME launch refused: eval/proto/$s.jsonl differs from HEAD"; exit 1; }
    printf '[["%s", "%s"]]\n' "$s" "$HOST/engine/eval/proto/$s.jsonl" >"$TMPD/sets/$s.json"
    LOCAL+="${LOCAL:+, }[\"$s\", \"$PWD/eval/proto/$s.jsonl\"]"
    ROWS+="$s:$s.json:,${s}_s3b:$s.json::s3b,"
  done
  [ -n "$DEV2" ] || ROWS+="dev_s3b:::s3b"  # the five dev sets once, S3b on
  echo "[$LOCAL]" >"$TMPD/sets.local.s3b.json"
  python3 eval/flow1/matrix.py sets --sets "$TMPD/sets.local.s3b.json" || { echo "$NAME launch refused: a question file (above)"; exit 1; }
  echo "$NAME rows: $ROWS"
elif [ -n "$GPU1" ]; then  # the sets files (host paths) and the local parse of the sealed pair and dev_proto (counts only)
  mkdir -p "$TMPD/sets"
  printf '[["sealed_fact", "%s"], ["sealed_scenario", "%s"]]\n' "$HOST/sealed/mvp10_holdout.jsonl" "$HOST/sealed/questions.jsonl" >"$TMPD/sets/old.json"
  printf '[["dev_proto", "%s"]]\n' "$HOST/engine/eval/proto/dev_proto.jsonl" >"$TMPD/sets/dev_proto.json"
  printf '[["sealed_fact", "%s"], ["sealed_scenario", "%s"], ["dev_proto", "%s"]]\n' "$FACT" "$SCEN" "$PWD/eval/proto/dev_proto.jsonl" \
    >"$TMPD/sets.local.gpu1.json"
  python3 eval/flow1/matrix.py sets --sets "$TMPD/sets.local.gpu1.json" || { echo "$NAME launch refused: a question file (above)"; exit 1; }
fi
COMMIT=$(git rev-parse HEAD)
DEXRAG_MVP=3 python3 eval/flow1/matrix.py pack --out "$TMPD/flow1_job.tgz" ${UPD1:+--index-proof gpu_job/upd1/index_proof.json}
git archive --format=tar.gz -o "$TMPD/engine.tgz" "$COMMIT"
grep -q "\"commit\": \"$COMMIT\"" "$TMPD/flow1_job.manifest.json" || { echo "$NAME launch refused: the pack is not HEAD"; exit 1; }
# local proof that an engine directory built this way passes the job's own check (what the host will run first)
rm -rf "$TMPD/check" && mkdir -p "$TMPD/check/engine" "$TMPD/check/out"
tar xzf "$TMPD/engine.tgz" -C "$TMPD/check/engine"
ln -s /data/Dexmart/rag/index_mvp3 "$TMPD/check/engine/index_mvp3"
ln -s /data/Dexmart/rag/index "$TMPD/check/engine/index"
DEXRAG_MVP=3 python3 eval/flow1/matrix.py verify --engine "$TMPD/check/engine" \
  --manifest "$TMPD/flow1_job.manifest.json" --out "$TMPD/check/out" \
  $([ -n "$UPD1" ] || echo --allow-diff index_mvp3/chunks.jsonl)
if [ -n "$UPD1" ]; then  # the index that travels: what the local check just proved
  tar czf "$TMPD/upd1_index.tgz" index_mvp3/chunks.jsonl index_mvp3/blocks.jsonl index_mvp3/report.json \
    index_mvp3/cleaned index/*.jsonl index/*.json
fi
if [ -n "$TRUTH1" ]; then  # the replay runs on the unpacked engine as on the host (a fake verdict, no endpoint)
  DEXRAG_MVP=3 python3 "$TMPD/check/engine/eval/truth1/replay.py" run --input "$TMPD/check/engine/eval/truth1/dev_input.jsonl" \
    --out "$TMPD/check/truth1" --fake yes
  [ -z "${TRUTH1_SEALED:-}" ] || DEXRAG_MVP=3 python3 "$TMPD/check/engine/eval/truth1/replay.py" run --input "$TRUTH1_SEALED" \
    --out "$TMPD/check/truth1_sealed" --fake yes >/dev/null
fi
# (allowed here only: this machine's index is not the host's 2997be4 index, eval/complete1/local_index_diff.json; the
# host run has no --allow-diff, so the index there must be the proven one)
if [ "${1:-}" = --local ]; then
  echo "$NAME local check passed (commit $COMMIT)"
  exit 0
fi
SSH=(-i ~/.ssh/isaac_gpu -o BatchMode=yes -o ConnectTimeout=15)
# read-only: what the job needs is there and nothing else holds the GPU
if ! ssh -p 2222 "${SSH[@]}" ubuntu@127.0.0.1 \
    "test -x /home/ubuntu/rag/.venv-llm/bin/python && test -s /home/ubuntu/rag/index_mvp3/chunks.jsonl && test -s /home/ubuntu/rag/index/graph1.jsonl && { test ! -e $HOST/out/job.lock || flock -n $HOST/out/job.lock true; } && ! systemctl is-active --quiet dexmart-rag-vllm.service && ! systemctl is-active --quiet dexmart-demo"; then
  echo "$NAME launch refused: no connection, no venv or index on the host, a job is running, or a service holds the GPU (nothing changed on the host)"
  exit 1
fi
UP=("$TMPD/flow1_job.tgz" "$TMPD/engine.tgz")
PUT= ENVS="FLOW1_ROOT=$HOST FLOW1_ENGINE=$HOST/engine FLOW1_FLOW=1"
LINK="ln -s /home/ubuntu/rag/index_mvp3 engine/index_mvp3; ln -s /home/ubuntu/rag/index engine/index"
if [ -n "$UPD1" ]; then
  UP+=("$TMPD/upd1_index.tgz")
  LINK="rm -rf index_src; mkdir index_src; tar xzf /home/ubuntu/upd1_index.tgz -C index_src; ln -s $HOST/index_src/index_mvp3 engine/index_mvp3; ln -s $HOST/index_src/index engine/index; test \"\$(sha256sum < engine/index_mvp3/chunks.jsonl | cut -c1-64)\" = $(sha256sum < index_mvp3/chunks.jsonl | cut -c1-64)"
  ENVS="$ENVS FLOW1_NO_REF=1"
fi
if [ -n "$TRUTH1" ]; then
  ENVS="$ENVS FLOW1_TRUTH1=$TRUTH1"
  if [ -n "${TRUTH1_SEALED:-}" ]; then  # only under sealed/ (700, file 600); the result has ids and verdicts only
    UP+=("$TRUTH1_SEALED")
    PUT="rm -rf sealed; mkdir -m 700 sealed; mv /home/ubuntu/$(basename "$TRUTH1_SEALED") sealed/truth1_input.jsonl; chmod 600 sealed/*; test -s sealed/truth1_input.jsonl; "
  fi
fi
if [ -n "$GATE2" ]; then  # as --sealed: on the host only under sealed/ (700, files 600), not in out/
  UP+=("$FACT" "$SCEN" "$G2/facts.jsonl" "$G2/simple.jsonl" "$G2/advanced.jsonl" "$TMPD/sets/old.json" "$TMPD/sets/old_scen.json"
    "$TMPD/sets/old_fact.json" "$TMPD/sets/g2.json" "$TMPD/sets/g2_simple.json")
  PUT="rm -rf sealed; mkdir -m 700 sealed; cd /home/ubuntu; mv mvp10_holdout.jsonl questions.jsonl facts.jsonl simple.jsonl advanced.jsonl old.json old_scen.json old_fact.json g2.json g2_simple.json $HOST/sealed/; cd $HOST; chmod 600 sealed/*; for f in mvp10_holdout.jsonl questions.jsonl facts.jsonl simple.jsonl advanced.jsonl old.json old_scen.json old_fact.json g2.json g2_simple.json; do test -s sealed/\$f; done; "
  ENVS="$ENVS FLOW1_GATE2=1"
fi
if [ -n "$S3B" ]; then  # the dev sets files only, under sealed/ where gpu_flow1.sh reads a row's sets file
  SETF=$(cd "$TMPD/sets" && echo *.json)
  for f in $SETF; do UP+=("$TMPD/sets/$f"); done
  PUT="rm -rf sealed; mkdir -m 700 sealed; cd /home/ubuntu; mv $SETF $HOST/sealed/; cd $HOST; chmod 600 sealed/*; for f in $SETF; do test -s sealed/\$f; done; "
  ENVS="$ENVS FLOW1_GATE2=1 FLOW1_ROWS=$ROWS"
elif [ -n "$GPU1" ]; then  # as --gate2: the old sealed pair only under sealed/ (700, files 600), not in out/
  UP+=("$FACT" "$SCEN" "$TMPD/sets/old.json" "$TMPD/sets/dev_proto.json")
  PUT="rm -rf sealed; mkdir -m 700 sealed; cd /home/ubuntu; mv mvp10_holdout.jsonl questions.jsonl old.json dev_proto.json $HOST/sealed/; cd $HOST; chmod 600 sealed/*; for f in mvp10_holdout.jsonl questions.jsonl old.json dev_proto.json; do test -s sealed/\$f; done; "
  ENVS="$ENVS FLOW1_GATE2=1 FLOW1_ROWS=dev::,dev_proto:dev_proto.json:,old_off:old.json:"
fi
if [ -n "$SEALED" ]; then  # straight from the sealed folders; on the host only under sealed/ (700, files 600), not in out/
  UP+=("$FACT" "$SCEN" "$TMPD/sets.json")
  PUT="rm -rf sealed; mkdir -m 700 sealed; mv /home/ubuntu/mvp10_holdout.jsonl /home/ubuntu/questions.jsonl /home/ubuntu/sets.json sealed/; chmod 600 sealed/*; test -s sealed/mvp10_holdout.jsonl; test -s sealed/questions.jsonl; "
  ENVS="$ENVS FLOW1_SETS=$HOST/sealed/sets.json"
fi
if ! scp -P 2222 "${SSH[@]}" "${UP[@]}" ubuntu@127.0.0.1:/home/ubuntu/; then
  echo "$NAME launch refused: the upload failed (nothing unpacked, no job started)"
  exit 1
fi
# unpack, link the index, check the commit and the index, and only then start the detached job (set -e on the host)
ssh -p 2222 "${SSH[@]}" ubuntu@127.0.0.1 \
  "set -e; mkdir -p $HOST; cd $HOST; if [ -e out/job.lock ] && ! flock -n out/job.lock true; then echo '$NAME launch refused: a job is running'; exit 1; fi; rm -rf job engine; mkdir job engine; ${PUT}tar xzf /home/ubuntu/flow1_job.tgz -C job; tar xzf /home/ubuntu/engine.tgz -C engine; $LINK; test -s engine/index_mvp3/chunks.jsonl; test -s engine/flow.py; grep -q '\"commit\": \"$COMMIT\"' job/flow1_manifest.json; test -s job/gpu_flow1.sh; cd job; $ENVS setsid nohup bash gpu_flow1.sh '$DEADLINE' '$CAP' </dev/null >/dev/null 2>&1 & sleep 5; tail -n 3 $HOST/out/job.log || true"
case "$FETCH" in /*) mkdir -p "$FETCH" && chmod 700 "$FETCH" ;; esac
FLOW1_LOCAL=$FETCH FLOW1_HOST_OUT=$HOST/out setsid nohup bash "$PWD/flow1_watch.sh" </dev/null >/dev/null 2>&1 &
echo "$NAME launched (commit $COMMIT, deadline $DEADLINE Taiwan, cap $CAP min); watcher log: $WATCHLOG"
