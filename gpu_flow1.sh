#!/usr/bin/env bash
# Flow-1 step 1 (MILESTONES ## Flow-1 items 2, 5, 6): the host side of the one GPU session. flow1_launch.sh starts it
# detached from the unpacked job archive:
#   cd /home/ubuntu/flow1/job && setsid nohup bash gpu_flow1.sh [HH:MM deadline, 21:15] [cap minutes, 195] \
#       [engine file allowed to differ ...] </dev/null >/dev/null 2>&1 &
# It survives the tunnel or the local machine going away. Every run: checks the installed engine against the packed
# commit, stops the DEMO service, starts vLLM, runs eval/flow1/matrix.py (rows are appended to out/matrix.jsonl, a
# row that exists is skipped). On success, error, refusal or deadline: stops vLLM, writes out/summary.json, packs
# out/flow1_result.tgz, writes out/DONE, waits up to 150 s (two watcher rounds, while logins still work) and shuts the
# host down at once. Nothing runs past 21:30 Taiwan time. The host clock may be UTC and the host may have no tzdata
# (glibc then reads a zone name as UTC without a word): every time below is computed with the fixed offset TZ=UTC-8.
# FLOW1_ROOT and FLOW1_ENGINE are for the CPU tests, and for step 2 (item 18): there the engine is the flow1 commit
# unpacked beside the job (FLOW1_ENGINE), the results go to a root of their own (FLOW1_ROOT), and FLOW1_FLOW=1 runs
# only the single entry (matrix.py run --flow). FLOW1_SETS (the sealed session): the question-set file, passed as --sets
# to matrix.py run and summary; the job is refused before anything starts when it is not there.
# FLOW1_DATA1=1 (Data-Fix-1 session, 2026-11-25; with FLOW1_GATE2 rows): the engine's index must hold no chunk vector
# cache (index_mvp3/demo_m3_chunks.pt) before the first row, so the first row encodes every chunk anew; the log then
# records the cache the first row wrote. FLOW1_NEED_MIN: refused when the hard stop is shorter. Nothing else changes.
# GPU run 1 (FLOW1_RUN1=1, 2026-12-08; with FLOW1_GATE2 rows): cap up to 300 min, and a row's fourth field is its mode:
#   s1      the row runs with DEXRAG_S1=1 (verify, run and summary); every other row of a run1 session runs with
#           DEXRAG_S1=0 (S4, 2026-12-09: unset is now the shipped S1 on, so run1's 'S1 off' rows say it);
#   tNN[rr] S3: vLLM is stopped and started again with the pool of an NN GB card (matrix.py pool: bge-m3 on the CPU,
#           the reranker on the card and counted in it with rr, outside the pool without), and the row runs with
#           FLOW1_ENC_DEVICE=cpu FLOW1_RR_DEVICE=cuda. A tier row starts only with FLOW1_TIER_NEED_MIN (default 45)
#           left; a pool vLLM cannot load in is "did not load" (out/<row>/tier.json, the vLLM log tail) and the job
#           goes on. vLLM's other settings (max-model-len 24576, max-num-seqs 8) do not change.
# Gate-3 (FLOW1_GATE3=1, S4 2026-12-09; with FLOW1_GATE2 rows): a start at or after 22:30 Taiwan takes the deadline as the
# next day's (the 22:00 auto-stop is then 23.5 h away); the rows carry no mode (S1 as shipped).
# GPU run 2 (FLOW1_RUN2=1, PLAN 九-14, 2026-12-16; with FLOW1_GATE2 rows): cap up to 235 min (PM 2026-12-16); rows carry no mode (S1 as
# shipped); DEXRAG_ROWPRINT is unset (W1 off: eval/run2/assemble.py builds both versions from the W0 trace on CPU) and
# DEXRAG_ONESERIES=1 (W2, operator Q1 2026-12-15; on the cand2 index it routes only 19 dev_noprod questions). After the
# rows: vLLM down, then eval/run2/s5.py (the S5 checks of PLAN 九-6 on the installed deploy shell) with the time left
# less 5 min for the finish, results in out/s5/. finish copies /home/ubuntu/gpumem_*.csv into out/gpumem/.
# GPU run 3 (FLOW1_RUN3=1 with FLOW1_RUN2=1, docs/briefs/2026-12-16/C-rownumber-spec.md): everything run 2 does, cap up to
# 240 min, and a row's fourth field may be `rn`: that row runs with DEXRAG_ROWNUM=1 (C row numbers on; the other rows
# leave it unset = off, as cand2). DEXRAG_ROWPRINT=0 (W1 off) and DEXRAG_ONESERIES=1 (W2) in both. Before the rows,
# eval/run3/probe.py sends one C fact request; a failure refuses the session (no row, DONE, shutdown).
# --e2e / --g5 (FLOW1_E2E=dev | g5, release-fp8 2026-12-19; with FLOW1_GATE2 rows): the launcher passes the service's
# DEXRAG_ switches; before vLLM starts eval/g5/session.py parity refuses a session whose model or environment is not the
# T48 service's. The row `preflight` comes first; unless its three lines hold (session.py preflight) no other row is run:
# refused, DONE, shutdown. Then out/latency.json; dev: S5 after the rows, with one single-user load step. Cap up to 240.
# The model, the tier and vLLM's lengths are those of deploy/config.py in the engine, for every mode.
set -euo pipefail
ROOT=${FLOW1_ROOT:-/home/ubuntu/flow1}
export FLOW1_ENGINE=${FLOW1_ENGINE:-/home/ubuntu/rag}
OUT=$ROOT/out
if [ "${1:-}" = --dry-run ]; then
  echo "Flow-1 step 1 from $ROOT/job; engine $FLOW1_ENGINE (verified against flow1_manifest.json); results in $OUT"
  echo 'stops dexmart-demo, starts vLLM with the model, tier and max-model-len of deploy/config.py (SERVICE_MODEL), then matrix.py run'
  echo 'hard stop: the smaller of the cap (195 min default) and the time to the deadline (21:15 Taiwan default, never later)'
  echo 'matrix.py starts no step in the last 180 s before the hard stop'
  echo 'on exit / error / refusal / deadline: vLLM group killed, summary.json, flow1_result.tgz, DONE,'
  echo '  sleep 150 (less when 21:30 is nearer), then sudo shutdown -h now'
  exit 0
fi
SESSION="$(date +%Y%m%dT%H%M%S)-$$"
VPID=
SETS=()
[ -z "${FLOW1_SETS:-}" ] || SETS=(--sets "$FLOW1_SETS")
tw_seconds() { echo $(( $(TZ=UTC-8 date +'10#%H*3600+10#%M*60+10#%S') )); }
log() { echo "$(TZ=UTC-8 date +%T) $1" >>"$OUT/job.log"; }
finish() {
  status=$?
  trap - EXIT INT TERM
  set +e
  if [ -n "$VPID" ]; then  # vLLM and its workers, as a process group (the bare pid: it had not started its group yet)
    kill -TERM -- "-$VPID" 2>/dev/null || kill -TERM "$VPID" 2>/dev/null
    sleep 10
    kill -KILL -- "-$VPID" 2>/dev/null || kill -KILL "$VPID" 2>/dev/null
  fi
  if [ -n "${FLOW1_RUN2:-}${FLOW1_GATE3:-}${FLOW1_E2E:-}" ]; then  # GPU run 2, Gate-3 / Gate-4 (PLAN 九-8): this boot's GPU memory log
    # (gpu_up.sh), as it stands now; FLOW1_GPUMEM_SRC is for the CPU tests
    mkdir -p "$OUT/gpumem" && cp "${FLOW1_GPUMEM_SRC:-/home/ubuntu}"/gpumem_*.csv "$OUT/gpumem/" 2>>"$OUT/log/driver.out" \
      || log 'gpumem_*.csv not copied'
  fi
  if [ -s "$OUT/matrix.jsonl" ]; then  # the run writes it itself unless it was killed
    timeout --kill-after=10s 120s /home/ubuntu/rag/.venv-llm/bin/python eval/flow1/matrix.py summary --out "$OUT" \
      --engine "$FLOW1_ENGINE" ${FLOW1_FLOW:+--flow} "${SETS[@]}" >>"$OUT/log/driver.out" 2>&1 || log 'summary.json not written (log/driver.out)'
  fi
  log "finish: exit status $status"
  # written beside out/, not inside it: tar fails on a directory that changes while it is read
  if timeout --kill-after=10s 120s tar czf "$ROOT/flow1_result.tgz.tmp" -C "$OUT" --exclude=./flow1_result.tgz \
      --exclude=./job.lock --exclude=./log --exclude=./DONE . 2>>"$OUT/log/driver.out"; then
    mv "$ROOT/flow1_result.tgz.tmp" "$OUT/flow1_result.tgz"
  else
    rm -f "$ROOT/flow1_result.tgz.tmp"
    log 'flow1_result.tgz not written; the files in out/ are the result'
  fi
  printf '{"session":"%s","ended_taiwan":"%s","exit_status":%s}\n' "$SESSION" "$(TZ=UTC-8 date +%FT%T)" "$status" \
    >"$OUT/DONE.tmp"
  mv "$OUT/DONE.tmp" "$OUT/DONE"
  # the watcher (60 s rounds) fetches DONE while logins still work; a scheduled shutdown would block them (nologin)
  wait_s=$(( 21*3600 + 30*60 - $(tw_seconds) ))
  [ "$(tw_seconds)" -lt $(( 22*3600 + 30*60 )) ] || wait_s=150  # a night session (after 22:30): the next stop is 22:00 tomorrow
  wait_s=$(( wait_s < 0 ? 0 : (wait_s > 150 ? 150 : wait_s) ))
  sleep "$wait_s"
  sudo shutdown -h now >>"$OUT/log/shutdown.log" 2>&1 || sudo poweroff >>"$OUT/log/shutdown.log" 2>&1
  exit "$status"
}
trap finish EXIT  # before every argument, path and lock check: no path below leaves the host running
trap 'exit 143' TERM
trap 'exit 130' INT
refuse() { log "refused: $1"; exit 1; }
mkdir -p "$OUT/log"
exec 9>"$OUT/job.lock"
# a running job owns the host and its shutdown: a second start only leaves (no DONE, no shutdown)
flock -n 9 || { trap - EXIT; refuse 'a job is already running'; }
DEADLINE=${1:-21:15}
CAP=${2:-195}
ALLOW=()
for path in "${@:3}"; do ALLOW+=(--allow-diff "$path"); done
[[ "$DEADLINE" =~ ^([01][0-9]|2[0-3]):[0-5][0-9]$ ]] || refuse 'deadline is HH:MM (Taiwan), 21:15 at the latest'
if [[ "$DEADLINE" > 21:15 ]]; then refuse 'deadline is HH:MM (Taiwan), 21:15 at the latest'; fi
CAPMAX=195
[ -z "${FLOW1_FINAL1:-}" ] || CAPMAX=240  # the final regression (--final1, review 2026-11-25): its estimate is 210 min
[ -z "${FLOW1_RUN1:-}" ] || CAPMAX=300  # GPU run 1 (2026-12-08): four row groups, two vLLM restarts
[ -z "${FLOW1_RUN2:-}" ] || CAPMAX=235  # GPU run 2 (2026-12-16): the rows, then S5 (46 min; PM: cap 235)
[ -z "${FLOW1_RUN3:-}" ] || CAPMAX=240  # GPU run 3 (C row numbers): ON and OFF rows, then S5 (cap <= 240, PM 2026-12-16)
[ -z "${FLOW1_E2E:-}" ] || CAPMAX=240  # --e2e: 180 questions, then S5; --g5: 467 questions
[[ "$CAP" =~ ^[0-9]{1,3}$ ]] && [ "$CAP" -ge 10 ] && [ "$CAP" -le "$CAPMAX" ] || refuse "cap is 10 to $CAPMAX minutes"
[ "$PWD" = "$ROOT/job" ] && [ -s flow1_manifest.json ] && [ -s eval/flow1/matrix.py ] || refuse "run from the unpacked job archive in $ROOT/job"
[ -z "${FLOW1_SETS:-}" ] || [ -s "$FLOW1_SETS" ] || refuse "the question-set file $FLOW1_SETS is not there"
# hard stop: the smaller of the cap and the time to the absolute deadline
LIMIT=$(( 10#${DEADLINE%:*}*3600 + 10#${DEADLINE#*:}*60 - $(tw_seconds) ))
# Gate-3 (FLOW1_GATE3=1, S4 2026-12-09): a start at or after 22:30 Taiwan runs against the next day's deadline
if [ -n "${FLOW1_GATE3:-}" ] && [ "$LIMIT" -lt 0 ] && [ "$(tw_seconds)" -ge $(( 22*3600 + 30*60 )) ]; then LIMIT=$(( LIMIT + 86400 )); fi
LIMIT=$(( LIMIT < 10#$CAP*60 ? LIMIT : 10#$CAP*60 ))
[ "$LIMIT" -ge 600 ] || refuse "less than 10 min before the $DEADLINE deadline"
# FLOW1_NEED_MIN (--data1): the launcher's estimate; a shorter hard stop would cut the last rows (refused, shut down)
if [ -n "${FLOW1_NEED_MIN:-}" ]; then
  [[ "$FLOW1_NEED_MIN" =~ ^[0-9]{1,3}$ ]] || refuse 'FLOW1_NEED_MIN is minutes'
  [ "$LIMIT" -ge $(( 10#$FLOW1_NEED_MIN * 60 )) ] || refuse "hard stop ${LIMIT}s < the estimate of $FLOW1_NEED_MIN min"
fi
END=$(( $(date +%s) + LIMIT ))
rm -f "$OUT/DONE"
echo "$SESSION" >"$OUT/STARTED"  # the watcher ends only on a DONE of this session
log "start: session $SESSION, deadline $DEADLINE, cap $CAP min, hard stop in ${LIMIT}s"
export PATH="${HOME:-/home/ubuntu}/.local/bin:$PATH" VLLM_NO_USAGE_STATS=1 DO_NOT_TRACK=1 HF_HUB_DISABLE_TELEMETRY=1 HF_HUB_OFFLINE=1 \
  VLLM_USE_FLASHINFER_SAMPLER=0 PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True \
  DEXRAG_MVP=3 DEXRAG_ROUTE=rule DEXRAG_TWIN=0 DEMO_LLM_URL=http://127.0.0.1:8000
[ -z "${FLOW1_GATE4:-}" ] || unset FLOW1_RUN3  # no C probe or rn mode in Gate-4
unset DEXRAG_REASON DEXRAG_REASON_THINK DEXRAG_GRAPH DEXRAG_GRAPH2 DEXRAG_GRAPH2_FACT DEXRAG_S1 DEXRAG_ONESERIES DEXRAG_ROWNUM \
  FLOW1_ENC_DEVICE FLOW1_RR_DEVICE  # W2 unset = on, C unset = off, as shipped (Gate-4 prep 2026-12-16; C spec)
[ -z "${FLOW1_RUN2:-}${FLOW1_GATE4:-}" ] || { unset DEXRAG_ROWPRINT DEXRAG_TRUTH1; export DEXRAG_ONESERIES=1; }  # run 2/3 and Gate-4: W1 off, W2 on
# 1. the installed engine is the packed commit (changes nothing on the host; refused before the DEMO is touched)
timeout --kill-after=10s 300s /home/ubuntu/rag/.venv-llm/bin/python eval/flow1/matrix.py verify --engine "$FLOW1_ENGINE" \
  --manifest flow1_manifest.json --out "$OUT" "${ALLOW[@]}" >>"$OUT/log/driver.out" 2>&1 \
  || refuse 'the installed engine is not the packed commit, or out/ holds rows of another version (log/driver.out)'
if [ -n "${FLOW1_DATA1:-}" ]; then  # before the DEMO and the GPU are touched
  [ ! -e "$FLOW1_ENGINE/index_mvp3/demo_m3_chunks.pt" ] \
    || refuse 'Data-Fix-1: a chunk vector cache is already in the engine index (the chunks must be encoded anew)'
  log "Data-Fix-1: $(grep -c . "$FLOW1_ENGINE/index_mvp3/chunks.jsonl") chunks, no vector cache: the first row encodes them all"
fi
# 2. a DEMO service, when installed, starts at every boot and holds the GPU and port 8000: stopped here, under the
# shutdown trap. The unit may not exist (the DEMO install was purged from the host, host_facts 2026-11-10): a failed
# stop of a unit that does not exist is nothing to stop; a failed stop of a unit that exists is a refusal.
if ! timeout --kill-after=10s 120s sudo systemctl stop dexmart-demo; then
  if systemctl cat dexmart-demo >/dev/null 2>&1; then refuse 'dexmart-demo did not stop'; fi
  log 'dexmart-demo: no such unit on this host, nothing to stop'
fi
# 3. vLLM as the DEMO starts it (gpu_demo.sh), in its own process group; started on every run
MODEL=$(cd "$FLOW1_ENGINE" && timeout --kill-after=10s 120s /home/ubuntu/rag/.venv-llm/bin/python -c '
import llm1_host as h
from deploy import config as s
c = h.MODELS[s.SERVICE_MODEL]
print(s.SERVICE_MODEL, c["repo"], c["revision"], h.tier_util(s.SERVICE_TIER_GB, h.device_gb()["total"]), s.MAX_MODEL_LEN, s.MAX_NUM_SEQS,
      *(x for kv in s.serve_flags(c["engine"]).items() for x in kv if x))' 2>>"$OUT/log/driver.out") \
  || refuse 'the model settings could not be read from llm1_host.py and deploy/config.py'
read -r MNAME REPO REV UTIL MAXLEN SEQS FLAGS <<<"$MODEL"
[ -n "$MNAME" ] && [ -n "$REPO" ] && [ -n "$REV" ] && [ -n "$UTIL" ] && [ -n "$MAXLEN" ] && [ -n "$SEQS" ] || refuse 'the model settings are incomplete'
read -ra EXTRA <<<"$FLAGS"  # the model's own vLLM arguments, one word each
export DEMO_MODEL_NAME="$MNAME" DEMO_LLM_MODEL="$REPO"
if [ -n "${FLOW1_E2E:-}" ]; then  # before vLLM and before any question
  timeout --kill-after=10s 60s /home/ubuntu/rag/.venv-llm/bin/python "$FLOW1_ENGINE/eval/g5/session.py" parity >>"$OUT/log/driver.out" 2>&1 \
    || refuse 'the model or the DEXRAG_ environment of this session is not the T48 service (log/driver.out)'
  if [ "$FLOW1_E2E" = g5 ]; then  # the sealed file parses and its ids are unique (counts only), before the GPU is used
    timeout --kill-after=10s 60s /home/ubuntu/rag/.venv-llm/bin/python eval/flow1/matrix.py sets --sets "$ROOT/sealed/g5_facts.json" \
      >>"$OUT/log/driver.out" 2>&1 || refuse 'the G5 question file does not parse (log/driver.out)'
  fi
fi
vllm_up() {  # $1 gpu_memory_utilization; 0 = ready, else a reason in VWHY (the caller refuses, or records it)
  VWHY=
  ( cd "$FLOW1_ENGINE" && exec setsid /home/ubuntu/rag/.venv-llm/bin/vllm serve "$REPO" --revision "$REV" \
      --tokenizer-revision "$REV" --seed 0 --generation-config vllm --port 8000 --max-model-len "$MAXLEN" --max-num-seqs "$SEQS" \
      --gpu-memory-utilization "$1" "${EXTRA[@]}" </dev/null >>"$OUT/log/vllm.log" 2>&1 9>&- ) &
  VPID=$!
  local ready=0
  for _ in $(seq 1 180); do  # 15 min of refused connections (the 16.5 GiB of weights load in about 135 s)
    # the wait ends 5 min before the hard stop whatever the tries took (a bound port that does not answer costs 10 s each)
    [ "$(date +%s)" -lt $(( END - 300 )) ] || { VWHY='vLLM was not ready 5 min before the hard stop (log/vllm.log)'; return 1; }
    if timeout --kill-after=5s 10s /home/ubuntu/rag/.venv-llm/bin/python -c \
        "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/v1/models', timeout=5).read()" >/dev/null 2>&1; then
      ready=1
      break
    fi
    kill -0 "$VPID" 2>/dev/null || { VWHY='vLLM exited before it was ready (log/vllm.log)'; return 1; }
    sleep 5
  done
  [ "$ready" = 1 ] || { VWHY='vLLM was not ready after 180 tries (log/vllm.log)'; return 1; }
  # port 8000 answers: it must be the vLLM this job started, not a service that was already there
  kill -0 "$VPID" 2>/dev/null || { VWHY='port 8000 answers but the vLLM this job started is not running (log/vllm.log)'; return 1; }
}
vllm_down() {  # as finish: the group gets TERM, then KILL
  [ -n "$VPID" ] || return 0
  kill -TERM -- "-$VPID" 2>/dev/null || kill -TERM "$VPID" 2>/dev/null || true
  sleep 10
  kill -KILL -- "-$VPID" 2>/dev/null || kill -KILL "$VPID" 2>/dev/null || true  # (already gone after TERM: set -e)
  for _ in $(seq 1 30); do  # review 2026-12-08: the next pool is sized only once the old group has left the GPU
    kill -0 -- "-$VPID" 2>/dev/null || break
    sleep 2
  done
  VPID=
}
vllm_up "$UTIL" || refuse "$VWHY"
# 4. the matrix; it starts no step in the last 180 s, and timeout ends it (and its children) at the hard stop
T=$(( END - $(date +%s) ))
[ "$T" -ge 300 ] || refuse 'less than 5 min left after the model load'
# Truth-1 T7 (FLOW1_TRUTH1=1, or =only for no matrix): the meaning check replayed on the stored dev fact replies of the
# engine (eval/truth1/dev_input.jsonl), and on $ROOT/sealed/truth1_input.jsonl when the launcher placed one; results
# (ids and verdicts only) in out/truth1/ and out/truth1_sealed/. At most 25 min; a failure is logged, the matrix runs.
if [ -n "${FLOW1_TRUTH1:-}" ]; then
  for side in dev sealed; do
    if [ "$side" = dev ]; then IN=$FLOW1_ENGINE/eval/truth1/dev_input.jsonl TO=$OUT/truth1; else IN=$ROOT/sealed/truth1_input.jsonl TO=$OUT/truth1_sealed; fi
    [ -s "$IN" ] || { [ "$side" = sealed ] || log 'Truth-1: no dev input in the engine'; continue; }
    TT=$(( END - $(date +%s) - 180 ))
    TT=$(( TT < 1500 ? TT : 1500 ))
    [ "$TT" -ge 60 ] || { log "Truth-1 $side: no time left"; continue; }
    log "Truth-1 T7 $side replay, ${TT}s at most"
    timeout --signal=TERM --kill-after=30s "${TT}s" /home/ubuntu/rag/.venv-llm/bin/python "$FLOW1_ENGINE/eval/truth1/replay.py" run \
      --input "$IN" --out "$TO" --url http://127.0.0.1:8000 --model "$REPO" --deadline "$(( $(date +%s) + TT - 30 ))" \
      </dev/null >>"$OUT/log/driver.out" 2>&1 || log "Truth-1 $side replay ended with an error (log/driver.out)"
  done
  if [ "$FLOW1_TRUTH1" = only ]; then log 'Truth-1 only: no matrix'; exit 0; fi
  # =t8: T8 runs only when T7 rules (i) and (ii) hold (replay.py gate); then the matrix twice, switch off (out/) and
  # on with the lenient rule (out/t8_on/), each with half of the time left at its start
  if [ "$FLOW1_TRUTH1" = t8 ]; then
    if ! timeout --kill-after=10s 120s /home/ubuntu/rag/.venv-llm/bin/python "$FLOW1_ENGINE/eval/truth1/replay.py" gate \
        --verdicts "$OUT/truth1/verdicts.jsonl" --correct "$FLOW1_ENGINE/eval/truth1/correct_ids.json" >>"$OUT/log/driver.out" 2>&1; then
      log 'Truth-1 T7 rules (i)/(ii) do not hold (log/driver.out): no T8'
      exit 0
    fi
    log 'Truth-1 T7 rules (i) and (ii) hold: T8 off, then on'
  fi
  T=$(( END - $(date +%s) ))
  [ "$T" -ge 300 ] || refuse 'less than 5 min left after the Truth-1 replay'
fi
# Gate-2 session (FLOW1_GATE2=1, 2026-11-24): rows one after the other, each in out/<row>/ (verify, then run; run writes
# its summary), all against the one hard stop; a row with less than 4 min left is logged and not started. Row = name,
# sets file under $ROOT/sealed (none: the five dev sets, with Complete-1 first), think (run --think: engine.ask(mode=
# "think")). The thinking-off rows come first: they hold the official numbers. FLOW1_ROWS (GPU dev run 1, 2026-11-24):
# the rows from a comma-separated list instead (the row named dev keeps Complete-1).
rowenv() {  # the row's own environment (ROWENV: GPU run 1 modes) for one command; none: the command as it is
  if [ "${#ROWENV[@]}" -gt 0 ]; then env "${ROWENV[@]}" "$@"; else "$@"; fi
}
ROWENV=()
if [ -n "${FLOW1_GATE2:-}" ]; then
  ROWS="dev:: old_off:old.json: g2_off:g2.json: old_scen_on:old_scen.json:think g2_simple_on:g2_simple.json:think old_fact_on:old_fact.json:think"
  [ -z "${FLOW1_ROWS:-}" ] || ROWS=${FLOW1_ROWS//,/ }
  if [ -n "${FLOW1_RUN3:-}" ]; then  # GPU run 3 fail-fast (PM 2026-12-16 round 3): one fact request with the C schema
    # (fact_schema(), anyOf) before the rows; an HTTP error or a reply outside the schema refuses (finish: DONE, shutdown)
    log 'run3 probe: one fact request with the C schema (eval/run3/probe.py)'
    ( cd "$FLOW1_ENGINE" && DEXRAG_ROWNUM=1 timeout --kill-after=10s 300s /home/ubuntu/rag/.venv-llm/bin/python \
        "$FLOW1_ENGINE/eval/run3/probe.py" --url http://127.0.0.1:8000 --model "$REPO" --out "$OUT/run3_probe.json" \
        </dev/null ) >>"$OUT/log/driver.out" 2>&1 \
      || refuse 'run3 probe: the served vLLM failed the C schema request (log/driver.out; out/run3_probe.json): no row run'
    log 'run3 probe: ok'
  fi
  if [ -n "${FLOW1_E2E:-}" ] && [ -e "$OUT/preflight" ]; then  # every boot asks its own preflight: an earlier one proves nothing
    mv "$OUT/preflight" "$ROOT/preflight-old-$(date +%s%N)" || refuse 'the earlier preflight could not be put aside'
  fi
  for row in $ROWS; do
    IFS=: read -r name sets think mode <<<"$row"
    if [ -n "${FLOW1_E2E:-}" ] && [ "$name" != preflight ] && [ -z "${PREFLIGHT_OK:-}" ]; then
      timeout --kill-after=10s 60s /home/ubuntu/rag/.venv-llm/bin/python "$FLOW1_ENGINE/eval/g5/session.py" preflight \
        --out "$OUT/preflight" >>"$OUT/log/driver.out" 2>&1 && log 'preflight: the three lines hold' \
        || { [ "$FLOW1_E2E" = dev ] && log 'preflight: the lines do not hold; development questions only, the session goes on'; } \
        || refuse 'the preflight lines do not hold (out/preflight/verdict.json): no other question is sent'
      PREFLIGHT_OK=1
    fi
    T=$(( END - $(date +%s) ))
    if [ "$T" -lt 240 ]; then log "gate2 $name: ${T}s left, not started"; continue; fi
    ROWENV=()
    if [ "$mode" = rn ]; then  # GPU run 3: C row numbers on for this row only
      if [ -z "${FLOW1_RUN3:-}" ]; then log "gate2 $name: mode rn is for GPU run 3 only, not started"; continue; fi
      ROWENV=(DEXRAG_ROWNUM=1)
    elif [ -n "$mode" ] && [ -z "${FLOW1_RUN1:-}" ]; then log "gate2 $name: mode $mode is for GPU run 1 only, not started"; continue
    elif [ "$mode" = s1 ]; then
      ROWENV=(DEXRAG_S1=1)
    elif [[ "$mode" =~ ^t(24|32)(rr)?$ ]]; then  # S3: a pool of its own; a pool vLLM cannot load in is recorded
      tier=${BASH_REMATCH[1]} rr=${BASH_REMATCH[2]}
      if [ "$T" -lt $(( 10#${FLOW1_TIER_NEED_MIN:-45} * 60 )) ]; then log "gate2 $name: ${T}s left < ${FLOW1_TIER_NEED_MIN:-45} min, not started"; continue; fi
      mkdir -p "$OUT/$name"
      POOL=$(cd "$FLOW1_ENGINE" && timeout --kill-after=10s 120s /home/ubuntu/rag/.venv-llm/bin/python "$ROOT/job/eval/flow1/matrix.py" pool \
        --tier "$tier" ${rr:+--rr-on-card} --engine "$FLOW1_ENGINE" 2>>"$OUT/log/driver.out") \
        || { log "gate2 $name: the pool of tier $tier could not be computed (log/driver.out), not started"; continue; }
      read -r TUTIL TGIB <<<"$POOL"
      [[ "$TUTIL" =~ ^0\.[0-9]+$ ]] || { log "gate2 $name: the pool of tier $tier is not a fraction ($POOL), not started"; continue; }
      vllm_down
      t0=$(date +%s)
      if ! vllm_up "$TUTIL"; then
        log "gate2 $name: did not load: vLLM at tier $tier${rr:+ (reranker on the card)}, util $TUTIL, pool $TGIB GiB: $VWHY"
        printf '{"tier": %s, "rr_on_card": %s, "util": %s, "pool_gib": %s, "loaded": false, "why": "%s", "vllm_log_tail": %s}\n' \
          "$tier" "$([ -n "$rr" ] && echo true || echo false)" "$TUTIL" "$TGIB" "$VWHY" \
          "$(tail -n 40 "$OUT/log/vllm.log" | /home/ubuntu/rag/.venv-llm/bin/python -c 'import json,sys; print(json.dumps(sys.stdin.read()))' 2>/dev/null || echo '""')" \
          >"$OUT/$name/tier.json"
        vllm_down
        continue
      fi
      printf '{"tier": %s, "rr_on_card": %s, "util": %s, "pool_gib": %s, "loaded": true, "ready_s": %s}\n' "$tier" \
        "$([ -n "$rr" ] && echo true || echo false)" "$TUTIL" "$TGIB" "$(( $(date +%s) - t0 ))" >"$OUT/$name/tier.json"
      log "gate2 $name: vLLM at tier $tier${rr:+ (reranker on the card)}, util $TUTIL, pool $TGIB GiB, ready"
      ROWENV=(FLOW1_ENC_DEVICE=cpu FLOW1_RR_DEVICE=cuda)
      T=$(( END - $(date +%s) ))
    elif [ -n "$mode" ]; then
      log "gate2 $name: unknown mode $mode, not started"; continue
    fi
    if [ -n "${FLOW1_RUN1:-}" ] && [ "$mode" != s1 ]; then ROWENV+=(DEXRAG_S1=0); fi  # run1's S1-off rows, as measured
    ARGS=(--flow)
    [ -z "$sets" ] || ARGS+=(--sets "$ROOT/sealed/$sets")
    [ -z "$think" ] || ARGS+=(--think)
    if ! rowenv timeout --kill-after=10s 300s /home/ubuntu/rag/.venv-llm/bin/python eval/flow1/matrix.py verify --engine "$FLOW1_ENGINE" \
        --manifest flow1_manifest.json --out "$OUT/$name" "${ALLOW[@]}" >>"$OUT/log/driver.out" 2>&1; then
      log "gate2 $name: verify failed (log/driver.out), not run"
      continue
    fi
    T=$(( END - $(date +%s) ))  # after the verify
    if [ "$T" -lt 240 ]; then log "gate2 $name: ${T}s left after verify, not started"; continue; fi
    log "gate2 $name: matrix.py run ${ARGS[*]} with ${T}s to the hard stop"
    FLOW1_COMPLETE1=$([ "$name" != dev ] || echo 1) rowenv timeout --signal=TERM --kill-after=60s "${T}s" \
      /home/ubuntu/rag/.venv-llm/bin/python eval/flow1/matrix.py run --out "$OUT/$name" --engine "$FLOW1_ENGINE" \
      --manifest flow1_manifest.json --deadline "$(( END - 180 ))" "${ARGS[@]}" </dev/null >>"$OUT/log/driver.out" 2>&1 \
      || log "gate2 $name: run ended with status $? (log/driver.out)"
    if [ -n "${FLOW1_DATA1:-}" ] && [ -z "${ENCODED:-}" ]; then
      ENCODED=1
      log "Data-Fix-1: vector cache after row $name: $(stat -c '%s bytes' "$FLOW1_ENGINE/index_mvp3/demo_m3_chunks.pt" 2>/dev/null || echo 'not written')"
    fi
    if [ ! "$OUT/$name/summary.json" -nt "$OUT/$name/matrix.jsonl" ]; then  # a killed run writes none
      rowenv timeout --kill-after=10s 120s /home/ubuntu/rag/.venv-llm/bin/python eval/flow1/matrix.py summary --out "$OUT/$name" \
        --engine "$FLOW1_ENGINE" "${ARGS[@]}" >>"$OUT/log/driver.out" 2>&1 || log "gate2 $name: summary.json not written"
    fi
  done
  if [ -n "${FLOW1_E2E:-}" ]; then
    timeout --kill-after=10s 60s /home/ubuntu/rag/.venv-llm/bin/python "$FLOW1_ENGINE/eval/g5/session.py" latency --out "$OUT" \
      >>"$OUT/log/driver.out" 2>&1 || log 'latency.json not written (log/driver.out)'
  fi
  SINGLE=()
  [ "${FLOW1_E2E:-}" != dev ] || SINGLE=(--single-user 4)
  if [ -n "${FLOW1_RUN2:-}${FLOW1_GATE4:-}" ] || [ "${FLOW1_E2E:-}" = dev ]; then  # S5 after the rows, on whatever time is left: 5 min kept for the finish, and
    # 6 more for s5.py's own finally after a TERM (units stop up to 300 s, results written, evidence copied)
    vllm_down
    S5MIN=$(( (END - $(date +%s)) / 60 - 5 - 6 ))
    S5MIN=$(( S5MIN < 0 ? 0 : S5MIN ))
    log "run2 S5: ${S5MIN} min (eval/run2/s5.py; the deploy shell installed from this engine)"
    COMMIT=$(timeout 30s /home/ubuntu/rag/.venv-llm/bin/python -c 'import json; print(json.load(open("flow1_manifest.json"))["commit"])')
    ( cd "$FLOW1_ENGINE" && timeout --kill-after=360s "$(( S5MIN > 0 ? S5MIN * 60 : 60 ))s" /home/ubuntu/rag/.venv-llm/bin/python eval/run2/s5.py run \
        --work "$ROOT/s5" --engine "$FLOW1_ENGINE" --commit "$COMMIT" --minutes "$S5MIN" --publish "$OUT/s5" "${SINGLE[@]}" \
        </dev/null >>"$OUT/log/s5.out" 2>&1 ) || log "run2 S5: s5.py ended with status $? (out/s5/results.md; log/s5.out)"
  fi
  exit 0
fi
STOP1=$END
[ "${FLOW1_TRUTH1:-}" != t8 ] || STOP1=$(( $(date +%s) + T / 2 ))
T=$(( STOP1 - $(date +%s) ))
log "vLLM ready; matrix.py run with ${T}s to the hard stop"
timeout --signal=TERM --kill-after=60s "${T}s" /home/ubuntu/rag/.venv-llm/bin/python eval/flow1/matrix.py run --out "$OUT" \
  --engine "$FLOW1_ENGINE" --manifest flow1_manifest.json --deadline "$(( STOP1 - 180 ))" ${FLOW1_FLOW:+--flow} "${SETS[@]}" \
  </dev/null >>"$OUT/log/driver.out" 2>&1 || RC=$?
if [ "${RC:-0}" != 0 ]; then  # as before: the run's status is the job's; in t8 the switch-on row still runs
  [ "${FLOW1_TRUTH1:-}" = t8 ] || exit "$RC"
  log "T8 off row ended with status $RC (log/driver.out)"
fi
if [ "${FLOW1_TRUTH1:-}" = t8 ]; then
  T=$(( END - $(date +%s) ))
  [ "$T" -ge 600 ] || refuse 'less than 10 min left for the T8 switch-on row'
  ON=$OUT/t8_on
  DEXRAG_TRUTH1=1 DEXRAG_TRUTH1_RULE=lenient timeout --kill-after=10s 300s /home/ubuntu/rag/.venv-llm/bin/python eval/flow1/matrix.py verify --engine "$FLOW1_ENGINE" \
    --manifest flow1_manifest.json --out "$ON" "${ALLOW[@]}" >>"$OUT/log/driver.out" 2>&1 || refuse 'T8 on: verify failed (log/driver.out)'
  log "T8 switch on (lenient): matrix.py run with ${T}s to the hard stop"
  DEXRAG_TRUTH1=1 DEXRAG_TRUTH1_RULE=lenient timeout --signal=TERM --kill-after=60s "${T}s" /home/ubuntu/rag/.venv-llm/bin/python \
    eval/flow1/matrix.py run --out "$ON" --engine "$FLOW1_ENGINE" --manifest flow1_manifest.json --deadline "$(( END - 180 ))" \
    ${FLOW1_FLOW:+--flow} "${SETS[@]}" </dev/null >>"$OUT/log/driver.out" 2>&1 || log 'T8 on row ended with an error or at the hard stop'
  timeout --kill-after=10s 120s /home/ubuntu/rag/.venv-llm/bin/python eval/flow1/matrix.py summary --out "$ON" \
    --engine "$FLOW1_ENGINE" ${FLOW1_FLOW:+--flow} "${SETS[@]}" >>"$OUT/log/driver.out" 2>&1 || log 'T8 on: summary.json not written'
fi
