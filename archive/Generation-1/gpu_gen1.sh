#!/usr/bin/env bash
# Generation-1 host job (MILESTONES Generation-1 items 22, 24, 25). Started by gen1_session.sh under systemd-run --user (nohup
# fallback), so an SSM drop does not kill it. Phases p0-p7 (gen1_host.PHASES); each writes gpu_job/done/<phase> and its own
# tarball gpu_job/gen1_<phase>_result.tgz; a rerun skips done phases; a phase does not start if its estimate passes the
# deadline; requests checkpoint by key and a running phase stops cleanly at the deadline. Output: counts only.
#   bash gpu_gen1.sh <boot1|dev2|dev3|cpu|l4|sealed> <group 0|1> <deadline, e.g. 2026-10-30T21:30+08:00>
set -uo pipefail
cd "$(dirname "$0")"
S=${1:?session}; G=${2:?group}; DEADLINE=${3:?deadline}
LOG=gpu_job/out/gen1_${S}_g${G}.log
FULL=gpu_job/out/gen1_${S}_g${G}_full.log
export VLLM_NO_USAGE_STATS=1 DO_NOT_TRACK=1 HF_HUB_DISABLE_TELEMETRY=1 VLLM_USE_FLASHINFER_SAMPLER=0  # as gpu_llm1.sh
source ./gpu_boot.sh  # .venv-gpu (reranker, torch-only tests), CUDA check; output to $LOG
PY=.venv-gpu/bin/python
H() { $PY gen1_host.py "$@" --session "$S"; }
PHASES=$($PY -c "import gen1_host as h; print(' '.join(h.SESSIONS['$S']['groups'][$G]))")
BUILDS=$($PY -c "import gen1_host as h; print(' '.join(h.SESSIONS['$S']['builds']))")
CONFIGS=$($PY -c "import gen1_host as h; print(' '.join(h.SESSIONS['$S']['configs']))")
FAIL=0

llm_venv() {
  [ -f /usr/include/python3.12/Python.h ] || { sudo apt-get update -qq && sudo DEBIAN_FRONTEND=noninteractive apt-get install -y -qq python3.12-dev >/dev/null; } \
    || { echo "PYTHON3.12-DEV INSTALL FAILED"; return 1; }
  uv venv -q --allow-existing --python 3.12 .venv-llm && uv pip install -q --python .venv-llm -r requirements-llm.txt --torch-backend auto \
    && .venv-llm/bin/python -c "import vllm, torch; print('vllm', vllm.__version__, 'torch', torch.__version__)"
}
LPY() { .venv-llm/bin/python "$@" </dev/null 2>&1 | tee -a "$FULL" | grep --line-buffered -E '^(gen1|llm1) '; return "${PIPESTATUS[0]}"; }

start_llama() {  # $1 build (GGUF): pinned llama.cpp server on :8088, temperature 0 / seed 0 per request
  read -r REPO FILE REV SHA < <($PY gen1_host.py gguf-path "$1") || return 1
  M=$(.venv-llm/bin/python -c "from huggingface_hub import hf_hub_download as d; print(d('$REPO', '$FILE', revision='$REV'))") || return 1
  if [ "$SHA" != "-" ] && [ "$(sha256sum "$M" | cut -d' ' -f1)" != "$SHA" ]; then echo "gen1 $1: GGUF sha256 differs"; return 1; fi
  llama.cpp/build/bin/llama-server -m "$M" --port 8088 --seed 0 -c 16384 -np 1 --jinja >>"$FULL" 2>&1 &
  LLAMA_PID=$!
  for _ in $(seq 120); do curl -sf localhost:8088/health >/dev/null && return 0; sleep 2; done
  return 1
}
stop_llama() { [ -n "${LLAMA_PID:-}" ] && kill "$LLAMA_PID" 2>/dev/null; LLAMA_PID=; }
is_gguf() { $PY -c "import gen1_host as h, sys; sys.exit(0 if h.BUILDS['$1']['engine'] == 'llamacpp' else 1)"; }

run_gen() {  # $1 request file, $2 build
  if is_gguf "$2"; then start_llama "$2" || { echo "gen1 $2: llama.cpp server not started"; FAIL=1; return; }; fi
  LPY gen1_host.py generate --file "$1" --build "$2" --deadline "$DEADLINE" || FAIL=1
  stop_llama
}

phase() {
  case "$1" in
    p0) echo "== model cache (before)"; du -sh ~/.cache/huggingface/hub/models--* 2>/dev/null | sort -h; df -h / | tail -1
        KEEP='^models--(RedHatAI--gemma-4-26B-A4B-it-FP8-dynamic|BAAI--bge-m3|mixedbread-ai--mxbai-rerank-large-v2|unsloth--embeddinggemma-300m|Qwen--Qwen3-Reranker-8B'
        for b in $BUILDS; do R=$($PY -c "import gen1_host as h
try: print(h.build_spec('$b')['repo'].replace('/', '--'))
except SystemExit: pass"); [ -n "$R" ] && KEEP="$KEEP|$R"; done
        (cd ~/.cache/huggingface/hub 2>/dev/null && ls -d models--* 2>/dev/null | grep -v -E "$KEEP)\$" | xargs -r rm -rf)
        echo "== model cache (after)"; du -sh ~/.cache/huggingface/hub 2>/dev/null; df -h / | tail -1
        llm_venv || return 1
        if $PY -c "import gen1_host as h, sys; sys.exit(0 if any(h.BUILDS[b]['engine'] == 'llamacpp' for b in h.SESSIONS['$S']['builds']) else 1)"; then
          C=$($PY -c "import gen1_host as h; print(h.LLAMA_CPP_COMMIT or '')")
          if [ -z "$C" ]; then echo "gen1 p0: llama.cpp commit not pinned: GGUF builds not run"
          elif [ ! -x llama.cpp/build/bin/llama-server ]; then
            git clone -q https://github.com/ggml-org/llama.cpp && git -C llama.cpp checkout -q "$C" \
              && cmake -S llama.cpp -B llama.cpp/build -DGGML_CUDA=ON >/dev/null && cmake --build llama.cpp/build -j --target llama-server >/dev/null \
              || { echo "gen1 p0: llama.cpp build FAILED"; FAIL=1; }
          fi
        fi
        uv pip install -q --python .venv-gpu pytest && $PY -m pytest -q test_gpu1.py test_filter2.py 2>&1 | tail -3 ;;  # torch-only tests (Package-1 Result)
    p1) [ -f gpu_job/llm1_pairs.json ] || { echo "gen1 p1: no TMAX pairs shipped"; return 0; }
        $PY llm1_host.py rerank --deadline "$DEADLINE" </dev/null 2>&1 | tee -a "$FULL" | grep --line-buffered -E '^(Llm1|[a-z0-9.-]+ \{)'
        mkdir -p index/gpu; tar czf gpu_job/gen1_p1_result.tgz --transform "s,^index/gpu,gpu_job/llm1_gpu," index/gpu "$LOG" ;;
    p1b) [ -f gpu_job/llm1_ans_requests.jsonl ] || { echo "gen1 p1b: no ans-tmax requests shipped"; return 0; }
        LPY llm1_host.py requests --file gpu_job/llm1_ans_requests.jsonl --model gemma4-26b-moe --deadline "$DEADLINE" || FAIL=1 ;;
    p2) LPY gen1_host.py live-check --deadline "$DEADLINE" || FAIL=1 ;;
    p3) for k in v7a v7b v7c v8; do LPY gen1_host.py records --set "$k" --build gemma-fp8 --session "$S" --deadline "$DEADLINE" || FAIL=1; done ;;
    p4) for f in gpu_job/gen1_gen_*.jsonl gpu_job/gen1_agree_*.jsonl; do
          [ -f "$f" ] || continue
          for b in $($PY -c "import json,sys; print(' '.join(sorted({json.loads(x)['build'] for x in open('$f') if x.strip()})))"); do run_gen "$f" "$b"; done
        done ;;
    p5) for b in $BUILDS; do
          $PY -c "import gen1_host as h, sys; sys.exit(0 if any(c['e2e'] and c['id_ans'] == '$b' for c in h.CONFIGS.values()) else 1)" || continue
          if is_gguf "$b"; then start_llama "$b" || { FAIL=1; continue; }; fi
          LPY gen1_host.py records --set dev --build "$b" --session "$S" --deadline "$DEADLINE" || FAIL=1; stop_llama
        done ;;
    p6) for c in $CONFIGS; do
          for pol in production scoring; do
            PX=$($PY -c "import gen1_host as h; print(h.CONFIGS['$c'].get('proxy') or '')")
            case "$PX" in
              d) WRAP=(systemd-run --user --scope -q -p MemoryMax=32G taskset -c 0-3) ;;
              cpu) WRAP=(env CUDA_VISIBLE_DEVICES= systemd-run --user --scope -q -p MemoryMax="${CPU_MEM_GIB:-32}G" taskset -c 0-$(( ${CPU_VCPUS:-8} - 1 ))) ;;
              *) WRAP=() ;;
            esac
            G_ID=$($PY -c "import gen1_host as h; print(h.CONFIGS['$c']['id_ans'])")
            if is_gguf "$G_ID"; then start_llama "$G_ID" || { FAIL=1; continue; }; fi
            "${WRAP[@]}" .venv-llm/bin/python gen1_host.py latency --config "$c" ${PX:+--proxy "$PX"} --ans-policy "$pol" </dev/null 2>&1 \
              | tee -a "$FULL" | grep --line-buffered -E '^gen1 ' || FAIL=1
            stop_llama
          done
        done ;;
    p7a) [ -f gpu_job/gen1_p7_builds.txt ] || { echo "gen1 p7a: no E2E build shipped"; return 0; }
        for b in $(cat gpu_job/gen1_p7_builds.txt); do
          if is_gguf "$b"; then start_llama "$b" || { FAIL=1; continue; }; fi
          for k in v7a v7b v7c v8; do LPY gen1_host.py records --set "$k" --build "$b" --session "$S" --deadline "$DEADLINE" || FAIL=1; done
          stop_llama
        done ;;
    p7b) for f in gpu_job/gen1_p7_v7a_*.jsonl gpu_job/gen1_p7_v7b_*.jsonl gpu_job/gen1_p7_v7c_*.jsonl gpu_job/gen1_p7_v8_*.jsonl; do
          [ -f "$f" ] || continue
          for b in $($PY -c "import json; print(' '.join(sorted({json.loads(x)['build'] for x in open('$f') if x.strip()})))"); do run_gen "$f" "$b"; done
        done ;;
  esac
}

for p in $PHASES; do
  if [ -f "gpu_job/done/$p" ]; then echo "gen1 $p: done earlier (skipped)"; continue; fi
  if ! $PY gen1_host.py may-start "$p" "$DEADLINE"; then H status-set "$p" "not started (deadline)"; continue; fi
  if { [ "$p" = p7a ] || [ "$p" = p7b ]; } && [ ! -f gpu_job/gen1_p7_allowed ]; then
    echo "gen1 $p: refused (freeze part 2 not committed at pack time)"; H status-set "$p" "refused: freeze part 2"; continue
  fi
  echo "== gen1 $p (until $DEADLINE)"; H status-set "$p" "running"
  phase "$p"; RC=$?
  [ -f "gpu_job/gen1_${p}_result.tgz" ] || tar czf "gpu_job/gen1_${p}_result.tgz" $(ls -d gpu_job/gen1_out gpu_job/out/gen1_*.json gpu_job/out/gen1_*.jsonl gpu_job/llm1_out 2>/dev/null) "$LOG"
  if [ "$RC" = 0 ] && $PY -c "import datetime,sys; sys.exit(0 if datetime.datetime.now().timestamp() < datetime.datetime.fromisoformat('$DEADLINE').timestamp() else 1)"; then
    mkdir -p gpu_job/done && date -Is > "gpu_job/done/$p"; H status-set "$p" "done"
  else
    H status-set "$p" "partial (deadline or error; rerun resumes)"; FAIL=1
  fi
done
mkdir -p gpu_job/done && date -Is > "gpu_job/done/group$G"
[ "$FAIL" = 0 ] || echo "GEN1 $S GROUP $G HAD ERRORS"
echo "== done: bring back gpu_job/gen1_*_result.tgz"
