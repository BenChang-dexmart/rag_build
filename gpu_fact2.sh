#!/usr/bin/env bash
# C1 job only: twin0 dev -> hw1 -> F2 -> live, then twin1 dev -> hw1 -> F2.
# bash gpu_fact2.sh 2026-11-07T21:30+08:00
set -euo pipefail
cd "$(dirname "$0")"
DEADLINE=${1:?give an ISO deadline with timezone}
END=$(date -d "$DEADLINE" +%s)
REMAIN=$((END - $(date +%s)))
[ "$REMAIN" -gt 0 ] || { echo 'fact2 stopped: deadline'; exit 1; }
if [ "${FACT2_DEADLINE_CHILD:-0}" != 1 ]; then
  # timeout owns the process group, including servers and model workers.
  exec timeout --signal=TERM --kill-after=20s "${REMAIN}s" env FACT2_DEADLINE_CHILD=1 bash "$0" "$DEADLINE"
fi
# Fail closed if systemd cannot report the DEMO state. Never install/change its unit.
DEMO_STATE=$(systemctl is-active dexmart-demo 2>/dev/null || true)
case "$DEMO_STATE" in
  inactive|failed) ;;
  *) echo 'fact2 refused: dexmart-demo is active or its state is unavailable; run sudo systemctl stop dexmart-demo, then retry'; exit 1 ;;
esac
export PYTHONDONTWRITEBYTECODE=1
VLLM_PORT=${FACT2_VLLM_PORT:-8001}
LIVE_PORT=${FACT2_LIVE_PORT:-8801}
python3 fact2_gpu.py preflight --port "$LIVE_PORT" --vllm-port "$VLLM_PORT"
# Shared DEMO environments are executable dependencies only. No gpu_boot.sh, uv,
# pip, downloads, symlinking or venv deletion/recreation in this job.
for executable in /home/ubuntu/rag/.venv-llm/bin/python /home/ubuntu/rag/.venv-llm/bin/vllm /home/ubuntu/rag/.venv-gpu/bin/python; do
  [ -x "$executable" ] || { echo 'fact2 refused: existing DEMO venv executable missing; provision separately'; exit 1; }
done
unset DEXRAG_REASON DEXRAG_QFILE DEMO_REPLAY
export DEXRAG_MVP=3 DEXRAG_ROUTE=rule DEXRAG_DEVICE=cuda SKIP_ID=1
export VLLM_NO_USAGE_STATS=1 DO_NOT_TRACK=1 HF_HUB_DISABLE_TELEMETRY=1 VLLM_USE_FLASHINFER_SAMPLER=0
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
MODEL=qwen3.6-27b-int4
WORK=gpu_job/fact2_c1
umask 077
mkdir -p gpu_job
mkdir "$WORK" || { echo 'fact2 refused: prior C1 directory exists; keep the first pass'; exit 1; }
exec </dev/null > >(tee "$WORK/fact2.log") 2>&1
trap 'echo "fact2 stopped: job incomplete; keep completed stages and partial first passes"' ERR
run() { "$@" >>"$part/stderr.log" 2>&1; }
for file in eval/mvp3_dev.jsonl sealed/questions.jsonl sealed/mvp8_questions.jsonl; do
  [ -s "$file" ] || { echo 'fact2 stopped: missing input'; exit 1; }
done
VLLM_PID= LIVE_PID=
cleanup() {
  for pid in "$LIVE_PID" "$VLLM_PID"; do
    if [ -n "$pid" ]; then kill "$pid" 2>/dev/null || true; wait "$pid" 2>/dev/null || true; fi
  done
  LIVE_PID= VLLM_PID=
}
trap cleanup EXIT
trap 'exit 143' TERM
trap 'exit 130' INT
ready() {
  until /home/ubuntu/rag/.venv-llm/bin/python - "$1" <<'PY' >/dev/null 2>&1
import sys, urllib.request
urllib.request.urlopen(sys.argv[1], timeout=2).read()
PY
  do
    kill -0 "$2" 2>/dev/null || { echo 'fact2 stopped: server startup failed'; exit 1; }
    sleep 2
  done
}
for twin in 0 1; do
  export DEXRAG_TWIN="$twin"
  mkdir "$WORK/twin$twin"
  for set_name in dev hw1 f2; do
    case "$set_name" in
      dev) qfile="$PWD/eval/mvp3_dev.jsonl" ;;
      hw1) qfile="$PWD/sealed/questions.jsonl" ;;
      f2) qfile="$PWD/sealed/mvp8_questions.jsonl" ;;
    esac
    export DEXRAG_QFILE="$qfile"
    part="$WORK/twin$twin/$set_name"
    mkdir "$part" "$part/llm"
    echo "fact2 twin$twin $set_name retrieval"
    # Stored scores are shared within this isolated job; TWIN only changes context.
    for lane in bge-m3 m3; do
      run /home/ubuntu/rag/.venv-gpu/bin/python embed.py --model "$lane"
    done
    run /home/ubuntu/rag/.venv-gpu/bin/python mvp3_gpu.py rerank --deadline "$DEADLINE"
    run /home/ubuntu/rag/.venv-gpu/bin/python fact2_gpu.py prepare --questions "$qfile" --work "$part"
    echo "fact2 twin$twin $set_name generation"
    run env -u DEXRAG_MVP /home/ubuntu/rag/.venv-llm/bin/python llm1_host.py requests --file "$part/requests.jsonl" \
      --model "$MODEL" --out-dir "$part/llm" --max-len 24576 --batch 8 --tier 40 --deadline "$DEADLINE"
    /home/ubuntu/rag/.venv-gpu/bin/python fact2_gpu.py render --questions "$qfile" --work "$part"
    touch "$part/COMPLETE"
    /home/ubuntu/rag/.venv-gpu/bin/python fact2_gpu.py summary --work "$WORK"
  done
  unset DEXRAG_QFILE
  if [ "$twin" = 0 ]; then
    part="$WORK/twin0/live"
    mkdir "$part"
    # A live startup/client failure preserves its partial first pass and must not
    # prevent twin1. Keep errexit inside the subshell; do not put it in an `if`.
    set +e
    (
    set -e
    trap cleanup EXIT
    echo 'fact2 twin0 live startup'
    read -r repo rev util < <(/home/ubuntu/rag/.venv-llm/bin/python - <<'PY'
import llm1_host as h
c = h.MODELS['qwen3.6-27b-int4']
print(c['repo'], c['revision'], h.tier_util(40, h.device_gb()['total']))
PY
)
    /home/ubuntu/rag/.venv-llm/bin/vllm serve "$repo" --revision "$rev" --tokenizer-revision "$rev" --seed 0 \
      --generation-config vllm --host 127.0.0.1 --port "$VLLM_PORT" --max-model-len 24576 --max-num-seqs 8 \
      --gpu-memory-utilization "$util" --language-model-only </dev/null >>"$part/stderr.log" 2>&1 &
    VLLM_PID=$!
    ready "http://127.0.0.1:$VLLM_PORT/v1/models" "$VLLM_PID"
    # fact2_gpu.serve imports this job's demo/server.py and creates its real engine/handler.
    DEMO_LLM_URL="http://127.0.0.1:$VLLM_PORT" DEMO_LLM_MODEL="$repo" DEMO_MODEL_NAME="$MODEL" \
      /home/ubuntu/rag/.venv-llm/bin/python fact2_gpu.py serve --port "$LIVE_PORT" </dev/null >>"$part/stderr.log" 2>&1 &
    LIVE_PID=$!
    ready "http://127.0.0.1:$LIVE_PORT/questions" "$LIVE_PID"
    /home/ubuntu/rag/.venv-llm/bin/python fact2_gpu.py live --questions sealed/mvp8_questions.jsonl --work "$part" \
      --port "$LIVE_PORT" --deadline "$DEADLINE"
    cleanup  # Release live retrieval + vLLM before twin1 batch generation.
    touch "$part/COMPLETE"
    ) 2>>"$part/stderr.log"
    live_status=$?
    set -e
    if [ "$live_status" -ne 0 ]; then
      echo 'fact2 live incomplete: retaining first pass; continuing twin1'
    fi
    /home/ubuntu/rag/.venv-gpu/bin/python fact2_gpu.py summary --work "$WORK"
  fi
done
echo 'fact2 finished: twin0 F2 is official; twin1 F2 is comparison; retain completed and partial outputs for private fetch'
