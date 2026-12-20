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
#   Dev session 2 (--upd1 --gpu1 --dev2, 2026-11-24): as --gpu1, but dev sets only: no sealed file travels or is read
#   (--gate2, --sealed and TRUTH1_SEALED are refused); sealed/ holds the sets files only. Root /home/ubuntu/dev2, fetched
#   to /data/Dexmart/rag/gpu_job/dev2/; thinking off; rows dev_sel, dev_overlap, dev_proto, dev_neg (each must be
#   tracked in HEAD), then dev (the five dev sets + Complete-1). The S3b session was removed (Fact-Table-1, 2026-11-24).
#     bash flow1s2_launch.sh --upd1 --gpu1 --dev2 --dry-run | --local | [HH:MM deadline, 21:15] [cap minutes, 180]
#   Data-Fix-1 session (--upd1 --gpu1 --data1, 2026-11-25): as --dev2 (no sealed file; --gate2, --sealed, TRUTH1_SEALED
#   refused), on the Data-Fix-1 index: the local index must equal eval/flow1/data1_index.json (the 00227ab build), the
#   pack pins its chunks, and every travelling index file is checked again on the host (sha256sum -c) before the job
#   starts; the host's index_src is new, so the first row encodes all chunks (gpu_flow1.sh FLOW1_DATA1 refuses a vector
#   cache that is already there). Root /home/ubuntu/data1, fetched to gpu_job/data1/; rows dev, dev_proto, dev_neg,
#   dev_overlap, dev_table, dev_sel. Day window only: deadline 21:00 at the latest (the host is stopped by 21:30),
#   refused when the dev2-measured estimate (9 s a question + 20 min) does not fit before it. --dry-run builds
#   everything --local does and prints the upload list; eval/flow1/upload_check.py refuses it (and the real one, again
#   just before scp) on any /data/*-sealed path, gate2 / gate3, or a sealed-named member. --dry-run [HH:MM] [cap] also
#   checks the estimate (+ 10 min for the boot and the tunnel) against the deadline: run it BEFORE the host is started.
#   Review 2026-11-25: the PM starts the host before the launch, so in the launch every refusal stops the host (ssh
#   `sudo shutdown -h now`, and the stop-instances command is printed), except "a job is running" (exit 3: that job shuts
#   the host down itself); on the host a failed unpack / index / commit check shuts it down too; the estimate is checked
#   again just before scp, and the job refuses (and shuts down) when its hard stop is below it (FLOW1_NEED_MIN).
#     bash flow1s2_launch.sh --upd1 --gpu1 --data1 --dry-run [HH:MM, 21:00] [cap, 150] | --local | [HH:MM deadline, 21:00] [cap minutes, 150]
#   Final regression (--upd1 --gpu1 --final1, 2026-11-26): --data1 with every check above, plus the old sealed pair
#   (FACT, SCEN below; Gate-2 and Gate-3 files are refused) as row old_off (thinking off, second, after dev): the two
#   files are allowed by their exact path AND their pinned sha256 (the ones gpu1's old_off ran; never read here, only
#   hashed and counted) and travel to $HOST/sealed/ (700, files 600). Root /home/ubuntu/final1, fetched to
#   /data/final1-sealed/run/ (700, outside the repository: it holds sealed replies); cap default 180. The night is
#   run after midnight (operator: never span 22:00), so the day-window rules hold as they are: deadline 21:00 at the
#   latest. FLOW1_INDEX_PROOF: another proof than eval/flow1/data1_index.json (only when the frozen commit's index
#   differs; eval/flow1/data1_index_check.py --write makes one).
#     bash flow1s2_launch.sh --upd1 --gpu1 --final1 --dry-run [HH:MM] [cap, 180] | --local | [HH:MM deadline] [cap minutes, 180]
#   Review 2026-11-25 (final1): the pair is pinned here (path and sha256): --final1 refuses FLOW1_FACT, FLOW1_SCENARIO,
#   FLOW1_FACT_SHA or FLOW1_SCENARIO_SHA other than the built-ins unless FLOW1_TMP (the CPU tests' marker) is set, and
#   prints the effective path=sha; the index proof must be tracked at HEAD; the estimate is the larger of 9 s a question
#   and matrix.py's chosen-version estimate (no reference runs: FLOW1_NO_REF); cap up to 240 (FLOW1_FINAL1 on the host).
#   Dev-only pretest (--upd1 --gpu1 --pre1, 2026-11-25, reviews/2026-11-25-fable-post-final2.md): --data1 with every
#   check, no sealed file at all (the sealed whitelist stays off; --gate2, --sealed, TRUTH1_SEALED refused), the index
#   proof tracked at HEAD, the larger estimate as --final1; rows dev, then the three new sets dev_sibling,
#   dev_unstated, dev_layout, then data1's five. Root /home/ubuntu/pre1 (a host dir of its own: no earlier out/),
#   fetched to gpu_job/pre1/; deadline 21:00 at the latest, cap 180 by default.
#     bash flow1s2_launch.sh --upd1 --gpu1 --pre1 --dry-run [HH:MM, 21:00] [cap, 180] | --local | [HH:MM deadline, 21:00] [cap minutes, 180]
#   GPU run 1 (--upd1 --gpu1 --run1, 2026-12-08, docs/briefs/2026-12-08/gpu_run1.plan.md): --pre1 with every check, no
#   sealed file; rows (gpu_flow1.sh FLOW1_RUN1, mode in the fourth field): R1 pre1's nine rows with DEXRAG_S1=1 (dev
#   first: it encodes the chunks), R2 sib2_off (eval/sibling2/dev_sibling2.jsonl, S1 off), R3 cpu_ret_t32 and R4
#   cpu_ret_t24 (dev150 + dev_table, S1 off, bge-m3 on the CPU; vLLM restarted with the pool of a 32 GB card that also
#   holds the reranker, then of a 24 GB card that holds the LLM only). Root /home/ubuntu/run1, fetched to gpu_job/run1/;
#   deadline 21:00 at the latest, cap 270 by default (300 at most). The launch needs the R1 + R2 estimate; R3 and R4
#   start on the host only with their own estimate left (FLOW1_TIER_NEED_MIN; R4 is cut first). --dry-run prints the
#   latest boot for all four rows and for R1 + R2 only.
#     bash flow1s2_launch.sh --upd1 --gpu1 --run1 --dry-run [HH:MM, 21:00] [cap, 270] | --local | [HH:MM deadline, 21:00] [cap minutes, 270]
#   Gate-3 acceptance (--upd1 --gpu1 --gate3, S4, 2026-12-09, docs/briefs/2026-12-09/gpu_gate3.plan.md; run ONCE): --final1
#   with every check (index proof tracked at HEAD, default eval/flow1/s4_index.json; host sha256sum -c; the old pair pinned
#   by path and sha256; upload_check before the host and again before scp; refusals stop the host; FLOW1_NEED_MIN), but
#   no dev row: rows g3_facts (/data/gate3-sealed/facts.jsonl, by its exact path; simple / advanced never travel), then
#   old_off (mvp10 + flow1 scenario: guards only); thinking off; no row mode (S1 as shipped: DEXRAG_S1 absent = on);
#   model and the 48 GB pool as run1 R1. Root /home/ubuntu/gate3, fetched to /data/Dexmart/rag/gpu_job/gate3/ (gitignored,
#   700). Host window: a day start ends by the deadline (21:00 at the latest); a start at or after 22:30 Taiwan runs
#   against the next day's deadline (FLOW1_GATE3 on the host); 21:30-22:30 is refused. Before the upload it also copies
#   /home/ubuntu/run1_gpumem.csv into gpu_job/run1/ (GPU run 1 left it on the host; a failure is only noted).
#     bash flow1s2_launch.sh --upd1 --gpu1 --gate3 --dry-run [HH:MM, 21:00] [cap, 180] | --local | [HH:MM deadline, 21:00] [cap minutes, 180]
#   GPU run 2 (--upd1 --gpu1 --run2, PLAN 九-14, 2026-12-16, docs/briefs/2026-12-16/run2_prep-claude.md): --pre1 with every
#   check (no sealed file; index proof eval/flow1/cand2_index.json tracked at HEAD; host sha256sum -c; upload_check before
#   the host and again before scp; refusals stop the host; FLOW1_NEED_MIN), on the dev sets only, one pass: row s1pop
#   (dev150 + dev_g3/g4/g5: with the next seven rows the S1 population of 511), dev_sibling, dev_unstated, dev_layout,
#   dev_proto, dev_neg, dev_overlap, dev_table, dev_sibling2, dev_cond, dev_default, dev_scope, dev_rowq, dev_list,
#   dev_noprod (729 questions); no row mode (S1 as shipped); gpu_flow1.sh FLOW1_RUN2: DEXRAG_ROWPRINT unset (the W0
#   trace lets eval/run2/assemble.py build OFF and ON on CPU), DEXRAG_ONESERIES=1, then eval/run2/s5.py (the S5 checks,
#   PLAN 九-6) on the time left; out/gpumem/ gets this boot's /home/ubuntu/gpumem_*.csv. The estimate is --pre1's (the
#   larger of 9 s a question and matrix.py's) + RUN2_S5_MIN (46, s5.py plan) for S5. Root /home/ubuntu/run2, fetched to
#   gpu_job/run2/ (gitignored); before the upload the earlier boots' /home/ubuntu/gpumem_*.csv are copied into
#   gpu_job/run2/gpumem_before/ (a failure is only noted). Deadline 21:00 at the latest, cap 235 by default and at most (PM 2026-12-16).
#     bash flow1s2_launch.sh --upd1 --gpu1 --run2 --dry-run [HH:MM, 21:00] [cap, 235] | --local | [HH:MM deadline, 21:00] [cap minutes, 235]
#   GPU run 3 (--upd1 --gpu1 --run3, C row numbers, docs/briefs/2026-12-16/C-rownumber-spec.md): --run2 with every check and
#   the same sets, S5 stage and W0 trace (gpu_flow1.sh FLOW1_RUN2 + FLOW1_RUN3): <set>_rn rows run with DEXRAG_ROWNUM=1
#   (gpu_flow1.sh row mode rn) for s1pop and all 14 sets (729 questions), the new sets dev_rowq, dev_list, dev_noprod
#   first; the OFF baseline is run 2's stored replies (another boot; same index, model, temperature 0: the CPU replay
#   eval/c_rownum/offcheck.py shows this tree's OFF equals them, docs/briefs/2026-12-16/c_rownum-claude.md; coordinator
#   2026-12-16: ON only). Rows named <set> with it unset (OFF) run only for sets named in RUN3_OFF (default none), each
#   just before its ON row. The estimate is run 2's measured minutes per row (job.log 2026-12-16,
#   RUN2_MIN below) x 1.1 for an ON row, x 1 for an OFF row, + 5 (vLLM load) + 10 (margin) + RUN2_S5_MIN for S5. Root
#   /home/ubuntu/run3, fetched to gpu_job/run3/ (gitignored). Deadline 21:00 at the latest, cap 240 by default and at most.
#     [RUN3_OFF="dev_rowq …"] bash flow1s2_launch.sh --upd1 --gpu1 --run3 --dry-run [HH:MM, 21:00] [cap, 240] | --local | [HH:MM, 21:00] [cap, 240]
#   Gate-4 internal baseline (PLAN 九-17): --gate3 checks, cand2_index.json, W2 on, W1 and C off.
#   Run S5 after the rows. Dry runs use published counts without opening sealed inputs.
#   Rows: g4_facts (/data/gate4-sealed/facts.jsonl, the baseline; also encodes every chunk), then
#   the no-regression guards g3_facts (/data/gate3-sealed/facts.jsonl) and old_off (mvp10 + flow1 scenario). Each sealed
#   file by its exact path only (upload_check --gate4-facts / --gate3-facts); never read here (matrix.py sets: counts);
#   the Gate-4 file travels by a scp of its own to /home/ubuntu/g4_facts.jsonl (two facts.jsonl in one scp would
#   overwrite each other) and lands in $HOST/sealed/g4_facts.jsonl (700, files 600). Root /home/ubuntu/gate4, fetched
#   to /data/gate4-sealed/run/ (outside the repository; a FLOW1_FETCH inside /data/Dexmart or relative is refused); no
#   run1 gpumem fetch. Deadline 21:00 at the latest, cap 240 by default and at most.
#     bash flow1s2_launch.sh --upd1 --gpu1 --gate4 --dry-run [HH:MM, 21:00] [cap, 240] | --local | [HH:MM deadline, 21:00] [cap minutes, 240]
#   End to end on the service's model (--upd1 --gpu1 --e2e | --g5, release-fp8, 2026-12-19, eval/g5/README.md): --pre1 with
#   every check, on cand2_index.json. Both run the row preflight first (eval/g5/preflight.jsonl, 67 dev questions) and
#   stop and shut down unless its three lines hold; the host refuses before vLLM when the model or a DEXRAG_ switch is not
#   the T48 service's (deploy/config.py; the environment is also checked here, before the host is contacted).
#     --e2e  dev only: then eval/g5/e2e.jsonl (113 questions), then S5 with a single-user load step. Root /home/ubuntu/e2e,
#            fetched to gpu_job/e2e/.
#     --g5   then /data/gate5-sealed/facts.jsonl, the one sealed file (exact path; never opened here: a fixed count of 400
#            for the estimate). Root /home/ubuntu/g5, fetched to /data/gate5-sealed/run/ only.
#     bash flow1s2_launch.sh --upd1 --gpu1 --e2e|--g5 --dry-run [HH:MM, 21:00] [cap, 240] | --local | [HH:MM, 21:00] [cap, 240]
# FLOW1_TMP / FLOW1_FACT / FLOW1_SCENARIO / FLOW1_FACT_SHA / FLOW1_SCENARIO_SHA / FLOW1_GATE2_DIR / FLOW1_GATE3_DIR /
# FLOW1_GATE4_DIR / FLOW1_GATE5_DIR / FLOW1_RUN1_DIR are for the CPU tests only. FLOW1_FETCH is for the tests, and for --gate3 the PM may also set it to keep
# the sealed replies outside the repository as the earlier sealed sessions did (FLOW1_FETCH=/data/gate3-sealed/run).
set -euo pipefail
if [[ ${1:-} == --reader ]]; then
  shift
  exec bash "$(dirname "$0")/gpu_reader.sh" "$@"
fi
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
DEV2=  # a dev-only session (--dev2)
if [ "${1:-}" = --dev2 ]; then
  if [ -z "$GPU1" ]; then
    echo "launch refused: $1 runs with --upd1 --gpu1 only (bash flow1s2_launch.sh --upd1 --gpu1 $1 ...)"
    exit 2
  fi
  DEV2=1
  shift
fi
DATA1=  # the Data-Fix-1 session (--data1)
FINAL1=  # the final regression (--final1): --data1 + the old sealed pair
PRE1=  # the dev-only pretest (--pre1): --data1 + three new dev sets, nothing sealed
RUN1=  # GPU run 1 (--run1): --pre1's rows with S1 on, dev_sibling2, two S3 tier rows; nothing sealed
GATE3=  # Gate-3 acceptance (--gate3): --final1's checks; Gate-3 facts + the old pair, no dev row
GATE4=  # Gate-4 acceptance (--gate4): --gate3's checks; Gate-4 facts first, then Gate-3 facts + the old pair as guards
RUN2=  # GPU run 2 (--run2): --pre1's checks; the run-2 dev rows, then S5
RUN3=  # GPU run 3 (--run3): --run2, with C row-number ON rows beside the OFF rows of RUN3_OFF
E2E=  # --e2e: dev | --g5: g5; --pre1's checks, the preflight row, then the dev sample and S5, or the G5 facts
if [ "${1:-}" = --data1 ] || [ "${1:-}" = --final1 ] || [ "${1:-}" = --pre1 ] || [ "${1:-}" = --run1 ] || [ "${1:-}" = --gate3 ] \
    || [ "${1:-}" = --run2 ] || [ "${1:-}" = --run3 ] || [ "${1:-}" = --gate4 ] \
    || [ "${1:-}" = --e2e ] || [ "${1:-}" = --g5 ]; then
  if [ -z "$GPU1" ] || [ -n "$DEV2" ]; then
    echo "launch refused: $1 runs with --upd1 --gpu1 only (bash flow1s2_launch.sh --upd1 --gpu1 $1 ...)"
    exit 2
  fi
  DATA1=1
  if [ "$1" = --final1 ]; then FINAL1=1; fi
  if [ "$1" = --pre1 ]; then PRE1=1; fi
  if [ "$1" = --run1 ]; then PRE1=1 RUN1=1; fi  # --pre1 and everything it checks, plus the rows below
  if [ "$1" = --gate3 ]; then FINAL1=1 GATE3=1; fi  # --final1 and everything it checks; its own rows below
  if [ "$1" = --gate4 ]; then FINAL1=1 GATE3=1 GATE4=1; fi  # --gate3 and everything it checks; its own rows below
  if [ "$1" = --run2 ]; then PRE1=1 RUN2=1; fi  # --pre1 and everything it checks; its own rows below
  if [ "$1" = --run3 ]; then PRE1=1 RUN2=1 RUN3=1; fi  # --run2 and everything it checks; its own rows below
  if [ "$1" = --e2e ]; then PRE1=1 E2E=dev; fi  # --pre1 and everything it checks; its own rows below
  if [ "$1" = --g5 ]; then PRE1=1 E2E=g5; fi  # the same, and the one sealed file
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
if [ -n "$DEV2" ] && { [ -n "$GATE2" ] || [ -n "$SEALED" ] || [ -n "${TRUTH1_SEALED:-}" ]; }; then  # every flag is parsed
  echo "launch refused: --dev2 carries no sealed file (no --gate2, --sealed or TRUTH1_SEALED)"
  exit 2
fi
if [ -n "$DATA1" ] && { [ -n "$GATE2" ] || [ -n "$SEALED" ] || [ -n "${TRUTH1_SEALED:-}" ]; }; then  # every flag is parsed
  if [ -n "$GATE4" ]; then
    echo "launch refused: --gate4 carries the Gate-4 and Gate-3 facts and the old sealed pair only (no --gate2, --sealed or TRUTH1_SEALED)"
  elif [ -n "$GATE3" ]; then
    echo "launch refused: --gate3 carries the Gate-3 facts and the old sealed pair only (no --gate2, --sealed or TRUTH1_SEALED)"
  elif [ -n "$FINAL1" ]; then
    echo "launch refused: --final1 carries the old sealed pair only (no --gate2, --sealed or TRUTH1_SEALED)"
  elif [ "$E2E" = g5 ]; then
    echo "launch refused: --g5 carries the G5 facts only (no --gate2, --sealed or TRUTH1_SEALED)"
  elif [ "$E2E" = dev ]; then
    echo "launch refused: --e2e carries no sealed file (no --gate2, --sealed or TRUTH1_SEALED)"
  elif [ -n "$PRE1" ]; then
    echo "launch refused: --$([ -n "$RUN1" ] && echo run1 || { [ -n "$RUN3" ] && echo run3; } || { [ -n "$RUN2" ] && echo run2; } || echo pre1) carries no sealed file (no --gate2, --sealed or TRUTH1_SEALED)"
  else
    echo "launch refused: --data1 carries no sealed file (no --gate2, --sealed or TRUTH1_SEALED)"
  fi
  exit 2
fi
# matrix.py runs under python3 by name (the CAN guard refuses a program name taken from a variable; 2026-11-23)
FACT0=/data/mvp10-sealed/mvp10_holdout.jsonl
SCEN0=/data/flow1-sealed/scenario/questions.jsonl
FACT=${FLOW1_FACT:-$FACT0}
SCEN=${FLOW1_SCENARIO:-$SCEN0}
G2=${FLOW1_GATE2_DIR:-/data/gate2-sealed}
G3F=${FLOW1_GATE3_DIR:-/data/gate3-sealed}/facts.jsonl  # --gate3: never read here (parsed by matrix.py sets: counts only)
G4F=${FLOW1_GATE4_DIR:-/data/gate4-sealed}/facts.jsonl  # --gate4: the same
G5F=${FLOW1_GATE5_DIR:-/data/gate5-sealed}/facts.jsonl  # --g5: never opened here
G5=; [ "$E2E" != g5 ] || G5=1
if [ -n "$G5" ] && [ -z "${FLOW1_TMP:-}" ] && { [ "$G5F" != /data/gate5-sealed/facts.jsonl ] || [ -n "${FLOW1_FETCH:-}" ]; }; then
  echo "launch refused: --g5 runs on /data/gate5-sealed/facts.jsonl and fetches to /data/gate5-sealed/run only (FLOW1_GATE5_DIR and FLOW1_FETCH are for the CPU tests)"
  exit 2
fi
# the service's switches (deploy/config.py T48 env) beside those gpu_flow1.sh sets; session.py parity compares all of them
E2EENV=(DEXRAG_EVCTX=1 DEXRAG_EVQUOTE=1 DEXRAG_HR=1 DEXRAG_DEVICE=cuda)
# --final1: the old pair as gpu1's old_off ran it (its provenance; a changed file is refused, never re-pinned silently)
FACT_SHA0=886351329edd7567e3b04aaa495cd55144918b8746c6048fac1b68f2ad5d38a3
SCEN_SHA0=c9b777266d3286f138b1600865da1b9591a8f730010b067806b47729f5364738
FACT_SHA=${FLOW1_FACT_SHA:-$FACT_SHA0}
SCEN_SHA=${FLOW1_SCENARIO_SHA:-$SCEN_SHA0}
if [ -n "$FINAL1" ]; then
  if [ -z "${FLOW1_TMP:-}" ] && { [ "$FACT" != "$FACT0" ] || [ "$SCEN" != "$SCEN0" ] || [ "$FACT_SHA" != "$FACT_SHA0" ] \
      || [ "$SCEN_SHA" != "$SCEN_SHA0" ]; }; then
    echo "launch refused: --final1 runs on the pinned old pair only, as --gate3 does (FLOW1_FACT, FLOW1_SCENARIO and their *_SHA are for the CPU tests)"
    exit 2
  fi
  if [ -n "$GATE3" ] && [ -z "${FLOW1_TMP:-}" ] && [ "$G3F" != /data/gate3-sealed/facts.jsonl ]; then
    echo "launch refused: --gate3 runs on /data/gate3-sealed/facts.jsonl only (FLOW1_GATE3_DIR is for the CPU tests)"
    exit 2
  fi
  if [ -n "$GATE4" ] && [ -z "${FLOW1_TMP:-}" ] && [ "$G4F" != /data/gate4-sealed/facts.jsonl ]; then
    echo "launch refused: --gate4 runs on /data/gate4-sealed/facts.jsonl only (FLOW1_GATE4_DIR is for the CPU tests)"
    exit 2
  fi
  M=final1; [ -z "$GATE3" ] || M=gate3; [ -z "$GATE4" ] || M=gate4
  echo "$M sealed pair: $FACT=$FACT_SHA"
  echo "$M sealed pair: $SCEN=$SCEN_SHA"
fi
IDXPROOF=eval/flow1/data1_index.json
[ -z "$GATE3" ] || IDXPROOF=eval/flow1/s4_index.json  # the index of the ev-ss-zh p7 fix (638064e)
[ -z "$RUN2" ] || IDXPROOF=eval/flow1/cand2_index.json  # cand2: W1 + W2 + data rounds 2-3c, rebuilt from its corpus
[ -z "$E2E" ] || IDXPROOF=eval/flow1/cand2_index.json  # the index of h1-freeze
[ -z "$GATE4" ] || IDXPROOF=eval/flow1/cand2_index.json  # Gate-4: the frozen candidate's index (cand2)
[ -z "$FINAL1" ] || IDXPROOF=${FLOW1_INDEX_PROOF:-$IDXPROOF}
CAPMAX=195
[ -z "$FINAL1" ] || CAPMAX=240  # review 2026-11-25: the larger estimate (210 min) must fit
[ -z "$RUN1" ] || CAPMAX=300  # GPU run 1: R1-R4 with two vLLM restarts
[ -z "$RUN2" ] || CAPMAX=235  # GPU run 2: the rows (179 by the estimate) + S5 43 (PM 2026-12-16: 210 -> 235, no S5 phase cut)
[ -z "$RUN3" ] || CAPMAX=240  # GPU run 3: the ON and OFF rows + S5 (cap <= 240 min, PM 2026-12-16)
[ -z "$E2E" ] || CAPMAX=240
E2E_Q_S=17 E2E_LOAD=20 E2E_S5_MIN=53  # eval/g5/README.md: s a question one after the other; vLLM load, encode, margin; S5 46 + 4 single user + 3
RUN2_S5_MIN=46  # GPU run 2: eval/run2/s5.py plan (every phase); the launch estimate adds them
# GPU run 3: run 2's measured minutes per row (gpu_job/run2/out/job.log, 2026-12-16: from one row's start line to the
# next; s1pop includes encoding every chunk, 3.3 min before it the vLLM load)
declare -A RUN2_MIN=([s1pop]=41.6 [dev_sibling]=5.7 [dev_unstated]=1.8 [dev_layout]=4.7 [dev_proto]=10.9 [dev_neg]=8.4
  [dev_overlap]=6.1 [dev_table]=5.4 [dev_sibling2]=3.2 [dev_cond]=4.6 [dev_default]=5.6 [dev_scope]=8.5 [dev_rowq]=6.6
  [dev_list]=5.9 [dev_noprod]=11.5)
RUN3_OFF=${RUN3_OFF-}
run3_need() {  # minutes: 5 vLLM load + every row (ON x 1.1, OFF x 1) + 10 margin + S5; prints the sum, refuses an unknown set
  local s on=0 off=0
  for s in "${!RUN2_MIN[@]}"; do on=$(python3 -c "print($on + ${RUN2_MIN[$s]})"); done
  for s in $RUN3_OFF; do
    [ -n "${RUN2_MIN[$s]:-}" ] || { echo "RUN3_OFF: unknown set $s (one of: ${!RUN2_MIN[*]})" >&2; return 1; }
    off=$(python3 -c "print($off + ${RUN2_MIN[$s]})")
  done
  python3 -c "import math; print(5 + math.ceil($on * 1.1) + math.ceil($off) + 10 + $RUN2_S5_MIN)"
}
e2e_need() {  # minutes: --e2e / --g5 with $1 questions
  echo $(( ($1 * E2E_Q_S + 59) / 60 + E2E_LOAD + ($([ "$E2E" = dev ] && echo "$E2E_S5_MIN" || echo 0)) ))
}
TIER_Q=12 TIER_LOAD=10  # GPU run 1 tier rows: s a question (bge-m3 on the CPU; pre1 dev wall p50 6.8 s) and min for vLLM + engine
need_min() {  # the hard stop (minutes) a session of $1 questions needs: dev2's measured 9 s a question + 20 min
  local n=$1 nine m
  nine=$(( (n * 9 + 59) / 60 + 20 ))
  if [ -n "$FINAL1$PRE1" ]; then  # and matrix.py estimate_min's chosen version (7.5 s, + 55 s on 10 %); no reference runs
    # shellcheck disable=SC2017  # ceil(n / 10) further steps, as estimate_min counts them
    m=$(( (n * 15 + (n + 9) / 10 * 110 + 119) / 120 + 20 ))
    if [ "$m" -gt "$nine" ]; then nine=$m; fi
  fi
  echo "$nine"
}
LATEST=21:15  # the latest deadline (Taiwan); the job then ends, packs and shuts the host down before 21:30
if [ -n "$G5" ]; then  # sealed replies: never under the repository (dir 700)
  NAME=g5 FETCH=${FLOW1_FETCH:-/data/gate5-sealed/run} CAP_DEFAULT=240 LATEST=21:00
elif [ -n "$E2E" ]; then  # dev sets only (gitignored gpu_job/)
  NAME=e2e FETCH=${FLOW1_FETCH:-/data/Dexmart/rag/gpu_job/e2e} CAP_DEFAULT=240 LATEST=21:00
elif [ -n "$RUN3" ]; then  # dev sets only (gitignored gpu_job/)
  NAME=run3 FETCH=${FLOW1_FETCH:-/data/Dexmart/rag/gpu_job/run3} CAP_DEFAULT=240 LATEST=21:00
elif [ -n "$RUN2" ]; then  # dev sets only (gitignored gpu_job/)
  NAME=run2 FETCH=${FLOW1_FETCH:-/data/Dexmart/rag/gpu_job/run2} CAP_DEFAULT=235 LATEST=21:00
elif [ -n "$GATE4" ]; then  # sealed replies: never under the repository (dir 700)
  NAME=gate4 FETCH=${FLOW1_FETCH:-/data/gate4-sealed/run} CAP_DEFAULT=240 LATEST=21:00
  case "$FETCH" in
    /data/Dexmart|/data/Dexmart/*|*/../*|*/..) echo "launch refused: --gate4 fetches to /data/gate4-sealed/run, never into the repository ($FETCH)"; exit 2 ;;
    /*) ;;
    *) echo "launch refused: --gate4 fetches to an absolute path outside the repository ($FETCH)"; exit 2 ;;
  esac
elif [ -n "$GATE3" ]; then  # sealed replies, fetched where the S4 brief puts them (gitignored gpu_job/, dir 700)
  NAME=gate3 FETCH=${FLOW1_FETCH:-/data/Dexmart/rag/gpu_job/gate3} CAP_DEFAULT=180 LATEST=21:00
elif [ -n "$RUN1" ]; then  # as pre1; dev sets only (gitignored gpu_job/)
  NAME=run1 FETCH=${FLOW1_FETCH:-/data/Dexmart/rag/gpu_job/run1} CAP_DEFAULT=270 LATEST=21:00
elif [ -n "$PRE1" ]; then  # as data1; dev sets only (gitignored gpu_job/)
  NAME=pre1 FETCH=${FLOW1_FETCH:-/data/Dexmart/rag/gpu_job/pre1} CAP_DEFAULT=180 LATEST=21:00
elif [ -n "$FINAL1" ]; then  # as data1; sealed replies: never under the repository
  NAME=final1 FETCH=${FLOW1_FETCH:-/data/final1-sealed/run} CAP_DEFAULT=180 LATEST=21:00
elif [ -n "$DATA1" ]; then  # 21:00: the finish (summary, pack, 150 s for the watcher) and the stop fit before 21:30
  NAME=data1 FETCH=${FLOW1_FETCH:-/data/Dexmart/rag/gpu_job/data1} CAP_DEFAULT=150 LATEST=21:00
elif [ -n "$DEV2" ]; then
  NAME=dev2 FETCH=${FLOW1_FETCH:-/data/Dexmart/rag/gpu_job/dev2} CAP_DEFAULT=180  # dev sets only (gitignored gpu_job/)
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
[ -z "$GATE3" ] || TMPD=${FLOW1_TMP:-/data/tmp/s4run}  # upload_check refuses a local path that names gate3
[ -z "$GATE4" ] || TMPD=${FLOW1_TMP:-/data/tmp/g4-scratch/g4run}  # nor one that names gate4
RUN1DIR=${FLOW1_RUN1_DIR:-/data/Dexmart/rag/gpu_job/run1}  # --gate3 copies run1_gpumem.csv here
left_min() {  # minutes from now to the deadline $1 (Taiwan); --gate3: a start at or after 22:30 runs to the next day's
  local now s
  now=$(( $(TZ=UTC-8 date +'10#%H*3600+10#%M*60+10#%S') ))
  s=$(( 10#${1%:*}*3600 + 10#${1#*:}*60 - now ))
  if [ -n "$GATE3" ] && [ "$s" -lt 0 ] && [ "$now" -ge $(( 22*3600 + 30*60 )) ]; then s=$(( s + 86400 )); fi
  echo $(( s / 60 ))
}
HOST=/home/ubuntu/$NAME
case "$FETCH" in /*) WATCHLOG=$FETCH/watch.log ;; *) WATCHLOG=/data/Dexmart/rag/$FETCH/watch.log ;; esac
DRY=
DRYARGS=()
if [ -n "$DATA1" ] && [ "${1:-}" = --dry-run ]; then  # data1: everything --local does, then the upload list
  DRY=1
  shift
  DRYARGS=("$@")
  set -- --local
fi
SSH=(-i ~/.ssh/isaac_gpu -o BatchMode=yes -o ConnectTimeout=15)
STOPCMD="AWS_PROFILE=isaac aws ec2 stop-instances --instance-ids i-0c69a8517c63b94f1 --region ap-northeast-1"
stop_host() {  # data1 launch: the PM started the host for it; a refusal must not leave it running until 22:00
  trap - EXIT
  local held=0  # review r2: a running data1 job (its lock held) owns the host and shuts it down itself
  ssh -p 2222 "${SSH[@]}" ubuntu@127.0.0.1 \
    "${FINAL1:+rm -f /home/ubuntu/mvp10_holdout.jsonl /home/ubuntu/questions.jsonl${GATE3:+ /home/ubuntu/facts.jsonl}${GATE4:+ /home/ubuntu/g4_facts.jsonl}; }${G5:+rm -f /home/ubuntu/facts.jsonl; }if [ -e $HOST/out/job.lock ] && ! flock -n $HOST/out/job.lock true; then exit 3; fi" || held=$?
  if [ "$held" = 3 ]; then
    echo "$NAME: job running: not stopped (the running job shuts the host down itself)"
    return 0
  fi
  echo "$NAME: the launch was refused with the host up: shutting it down (ssh sudo shutdown -h now)"
  ssh -p 2222 "${SSH[@]}" ubuntu@127.0.0.1 'sudo shutdown -h now' || echo "$NAME: the shutdown over ssh failed"
  echo "$NAME: confirm the host is stopped (and stop it if the line above failed): $STOPCMD"
}
if [ "${1:-}" = --dry-run ]; then
  [ -z "$SEALED" ] || echo "sealed: matrix.py sets on $FACT and $SCEN (exist, parse, ids unique; counts and estimate only; cap >= estimate + 15)"
  echo "pack: matrix.py pack -> $TMPD/flow1_job.tgz (+ manifest); git archive HEAD -> $TMPD/engine.tgz"
  echo 'local check: engine.tgz unpacked, index_mvp3 and index linked, matrix.py verify against the manifest'
  echo 'host (ssh -p 2222 ubuntu@127.0.0.1): venv, index_mvp3/chunks.jsonl and index/ of /home/ubuntu/rag present; no'
  echo '  job lock held; no dexmart-rag-vllm / dexmart-demo unit active (they hold the GPU and port 8000)'
  echo "host: $HOST/{job,engine} replaced; engine/index_mvp3 and engine/index -> /home/ubuntu/rag/..."
  [ -z "$SEALED" ] || echo "host: the two question files and sets.json -> $HOST/sealed/ (dir 700, files 600)"
  [ -z "$DEV2" ] || echo "host: rows: dev_sel, dev_overlap, dev_proto, dev_neg, dev; no sealed file"
  [ -z "$TRUTH1" ] || echo "host: FLOW1_TRUTH1=$TRUTH1: replay.py run on engine/eval/truth1/dev_input.jsonl -> out/truth1/${TRUTH1_SEALED:+; $TRUTH1_SEALED -> $HOST/sealed/truth1_input.jsonl -> out/truth1_sealed/}"
  echo "host: FLOW1_ROOT=$HOST FLOW1_ENGINE=$HOST/engine FLOW1_FLOW=1${SEALED:+ FLOW1_SETS=$HOST/sealed/sets.json} setsid nohup bash gpu_flow1.sh <deadline> <cap>"
  echo "local: FLOW1_LOCAL=$FETCH FLOW1_HOST_OUT=$HOST/out bash flow1_watch.sh (fetch only; log $WATCHLOG)"
  exit 0
fi
if [ "${1:-}" != --local ]; then
  DEADLINE=${1:-$LATEST}
  CAP=${2:-$CAP_DEFAULT}
  if ! [[ "$DEADLINE" =~ ^([01][0-9]|2[0-3]):[0-5][0-9]$ ]] || [[ "$DEADLINE" > $LATEST ]]; then
    echo "$NAME launch refused: deadline is HH:MM (Taiwan), $LATEST at the latest"
    [ -z "$DATA1" ] || echo "$NAME: nothing was sent to the host; if it was started for this launch, stop it: $STOPCMD"
    exit 2
  fi
  if ! [[ "$CAP" =~ ^[0-9]{2,3}$ ]] || [ "$((10#$CAP))" -lt 10 ] || [ "$((10#$CAP))" -gt "$CAPMAX" ]; then
    echo "$NAME launch refused: cap is minutes, 10 to $CAPMAX"
    [ -z "$DATA1" ] || echo "$NAME: nothing was sent to the host; if it was started for this launch, stop it: $STOPCMD"
    exit 2
  fi
  # the job's hard stop is the smaller of the cap and the time left to the deadline (gpu_flow1.sh, Taiwan = UTC-8)
  LEFT=$(left_min "$DEADLINE")
  STOP=$(( LEFT < 10#$CAP ? LEFT : 10#$CAP ))
  if [ "$STOP" -lt 10 ]; then
    echo "$NAME launch refused: $LEFT min left before the $DEADLINE deadline (Taiwan); the job needs 10 at least"
    [ -z "$DATA1" ] || echo "$NAME: nothing was sent to the host; if it was started for this launch, stop it: $STOPCMD"
    exit 1
  fi
fi
DATA1_FILES="eval/proto/dev_proto.jsonl eval/proto/dev_neg.jsonl eval/overlap/dev_overlap.jsonl eval/table/dev_table.jsonl eval/sel/dev_sel.jsonl eval/mvp3_dev.jsonl eval/reason1/ai_dev.jsonl eval/graph1/dev_g3.jsonl eval/graph1/dev_g4.jsonl eval/graph1/dev_g5.jsonl"
[ -z "$FINAL1" ] || DATA1_FILES="$DATA1_FILES $FACT $SCEN"  # counted (lines), never printed
PRE1_SETS="eval/sibling/dev_sibling.jsonl eval/unstated/dev_unstated.jsonl eval/layout/dev_layout.jsonl"
[ -z "$PRE1" ] || DATA1_FILES="$DATA1_FILES $PRE1_SETS"
SIB2=eval/sibling2/dev_sibling2.jsonl TIER_SETS="eval/mvp3_dev.jsonl eval/table/dev_table.jsonl"  # R2; R3 and R4
[ -z "$RUN1" ] || DATA1_FILES="$DATA1_FILES $SIB2"  # R1 + R2: the estimate the launch needs
[ -z "$GATE3" ] || DATA1_FILES="$G3F $FACT $SCEN"  # no dev row; counted (lines), never printed
[ -z "$GATE4" ] || DATA1_FILES="$G4F $G3F $FACT $SCEN"  # the same, with the Gate-4 facts
S1POP="eval/mvp3_dev.jsonl eval/graph1/dev_g3.jsonl eval/graph1/dev_g4.jsonl eval/graph1/dev_g5.jsonl"  # --run2 row s1pop
RUN2_SETS="eval/sibling/dev_sibling.jsonl eval/unstated/dev_unstated.jsonl eval/layout/dev_layout.jsonl eval/proto/dev_proto.jsonl eval/proto/dev_neg.jsonl eval/overlap/dev_overlap.jsonl eval/table/dev_table.jsonl eval/sibling2/dev_sibling2.jsonl eval/cond/dev_cond.jsonl eval/default/dev_default.jsonl eval/scope/dev_scope.jsonl eval/rowq/dev_rowq.jsonl eval/rowq/dev_list.jsonl eval/noprod/dev_noprod.jsonl"
[ -z "$RUN2" ] || DATA1_FILES="$S1POP $RUN2_SETS"  # 729 questions: the estimate
E2E_SETS="eval/g5/preflight.jsonl"
[ "$E2E" != dev ] || E2E_SETS="$E2E_SETS eval/g5/e2e.jsonl"
[ -z "$E2E" ] || DATA1_FILES=$E2E_SETS
tier_min() {  # one tier row: vLLM restart and engine load, then its questions
  # shellcheck disable=SC2086  # a list of paths without spaces
  echo $(( TIER_LOAD + ($(cat $TIER_SETS | grep -c .) * TIER_Q + 59) / 60 ))
}
if [ -n "$DATA1" ] && [ "${1:-}" != --local ]; then
  # review r2: the cheap local refusals (deadline, cap, estimate) come before any connection, so a mistyped or late
  # re-run never touches the host (a running job included); only then does a refusal stop the host
  # shellcheck disable=SC2086  # a list of paths without spaces
  NEED0=$(need_min "$(cat $DATA1_FILES | grep -c .)")
  # shellcheck disable=SC2086
  [ -z "$E2E" ] || NEED0=$(e2e_need $(( $(cat $E2E_SETS | grep -c .) + ${G5:+400 +} 0 )))
  [ -z "$GATE4" ] || NEED0=$(( NEED0 + RUN2_S5_MIN ))
  [ -z "$RUN3" ] || NEED0=$(run3_need) || exit 2  # GPU run 3: run 2's measured row minutes (the 9 s rule does not fit 240)
  if [ "$STOP" -lt "$NEED0" ]; then
    echo "$NAME launch refused: hard stop $STOP min (the smaller of cap $CAP and the $LEFT min left before $DEADLINE Taiwan) < $NEED0 min"
    echo "$NAME: nothing was sent to the host; if it was started for this launch, stop it: $STOPCMD"
    exit 1
  fi
  # every later exit but success and "a job is running" (3) stops the host (stop_host leaves a running job alone)
  trap 'rc=$?; if [ "$rc" != 0 ] && [ "$rc" != 3 ]; then stop_host; fi; exit "$rc"' EXIT
fi
# A preview can pack the working job against HEAD. Only a clean recorded commit may launch.
PREVIEW= COUNTS_ONLY=
if [ -n "$DRY" ] && [ -n "$GATE4$RUN3" ]; then
  PREVIEW=1
  echo "$NAME preview: working job and HEAD engine. A live launch requires a clean worktree."
  if [ -z "${FLOW1_TMP:-}" ]; then
    TMPD=$(mktemp -d "$PWD/.flow-preview.XXXXXXXX")
    trap 'rm -rf -- "$TMPD"' EXIT
  fi
  if [ -n "$GATE4" ]; then
    for f in "$FACT" "$SCEN" "$G3F" "$G4F"; do
      [[ "$f" =~ ^/data/[^/]+-sealed/ ]] && COUNTS_ONLY=1
    done
  fi
fi
if [ -n "$(git status --porcelain --untracked-files=no)" ] && [ -z "$PREVIEW" ]; then
  echo "$NAME launch refused: uncommitted changes (the session must be one recorded commit)"
  exit 1
fi
if [ -n "$FINAL1$PRE1" ] && ! git cat-file -e "HEAD:$IDXPROOF" 2>/dev/null; then  # review 2026-11-25: a proof of record
  echo "$NAME launch refused: the index proof $IDXPROOF is not a file HEAD tracks"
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
if [ -n "$DATA1" ]; then  # the index is the Data-Fix-1 build (eval/flow1/data1_index.json), before anything is packed
  python3 eval/flow1/data1_index_check.py "$IDXPROOF" \
    || { echo "$NAME launch refused: the local index is not the one $IDXPROOF pins (above)"; exit 1; }
fi
if [ -n "$DEV2$DATA1" ]; then  # the dev sets files (host paths: the engine's copy) and their local parse; nothing sealed
  mkdir -p "$TMPD/sets"
  rm -f "$TMPD/sets/"*.json
  ROWS= LOCAL=
  if [ -n "$DATA1" ]; then
    ROWS="dev::,"  # first: the five dev sets + Complete-1 (it also encodes the chunks)
    [ -z "$FINAL1" ] || ROWS+="old_off:old.json:,"  # then the old sealed pair, thinking off
    [ -z "$RUN1" ] || ROWS="dev:::s1,"  # R1: S1 on in every pre1 row
    DEVSETS="eval/proto/dev_proto.jsonl eval/proto/dev_neg.jsonl eval/overlap/dev_overlap.jsonl eval/table/dev_table.jsonl eval/sel/dev_sel.jsonl"
    [ -z "$PRE1" ] || DEVSETS="$PRE1_SETS $DEVSETS"  # the three new sets first: their before numbers are the point
    if [ -n "$RUN2" ]; then  # s1pop first (it also encodes the chunks), then one row per set; no mode, nothing sealed
      DEVSETS=$RUN2_SETS SP= SPL= ROWS="s1pop:s1pop.json:,"
      for f in $S1POP; do
        git cat-file -e "HEAD:$f" 2>/dev/null || { echo "$NAME launch refused: HEAD does not track $f"; exit 1; }
        git diff --quiet HEAD -- "$f" || { echo "$NAME launch refused: $f differs from HEAD"; exit 1; }
        case $f in */mvp3_dev.jsonl) s=dev150 ;; *) s=$(basename "$f" .jsonl) ;; esac  # the names matrix.py SETS gives them
        SP+="${SP:+, }[\"$s\", \"$HOST/engine/$f\"]"
        SPL+="${SPL:+, }[\"$s\", \"$PWD/$f\"]"
      done
      echo "[$SP]" >"$TMPD/sets/s1pop.json"
      # parsed on its own, as the dev row of --pre1 / --run1 is not in the dev sets' parse: matrix.py sets refuses a file
      # list whose sealed-session estimate (with reference runs) passes 195 min; the session's own estimate is need_min
      echo "[$SPL]" >"$TMPD/sets.local.s1pop.json"
      python3 eval/flow1/matrix.py sets --sets "$TMPD/sets.local.s1pop.json" || { echo "$NAME launch refused: a question file (above)"; exit 1; }
    fi
    if [ -n "$E2E" ]; then DEVSETS=$E2E_SETS ROWS=; fi  # preflight first: it also encodes the chunks
    if [ -n "$GATE3" ]; then  # the official numbers first (the row also encodes the chunks), then the guards
      ROWS="g3_facts:g3_facts.json:,old_off:old.json:," DEVSETS=
      [ "$(basename "$G3F")" = facts.jsonl ] || { echo "$NAME launch refused: the Gate-3 file is facts.jsonl"; exit 1; }
      printf '[["g3_facts", "%s"]]\n' "$HOST/sealed/facts.jsonl" >"$TMPD/sets/g3_facts.json"
      printf '[["g3_facts", "%s"]]\n' "$G3F" >"$TMPD/sets.local.g3.json"
      [ -n "$COUNTS_ONLY" ] || python3 eval/flow1/matrix.py sets --sets "$TMPD/sets.local.g3.json" || { echo "$NAME launch refused: the Gate-3 question file (above)"; exit 1; }
    fi
    if [ -n "$GATE4" ]; then  # the formal numbers first (this row encodes the chunks); Gate-3 and the old pair: guards
      ROWS="g4_facts:g4_facts.json:,$ROWS"
      [ "$(basename "$G4F")" = facts.jsonl ] || { echo "$NAME launch refused: the Gate-4 file is facts.jsonl"; exit 1; }
      printf '[["g4_facts", "%s"]]\n' "$HOST/sealed/g4_facts.jsonl" >"$TMPD/sets/g4_facts.json"
      printf '[["g4_facts", "%s"]]\n' "$G4F" >"$TMPD/sets.local.g4.json"
      [ -n "$COUNTS_ONLY" ] || python3 eval/flow1/matrix.py sets --sets "$TMPD/sets.local.g4.json" || { echo "$NAME launch refused: the Gate-4 question file (above)"; exit 1; }
    fi
  else
    DEVSETS="eval/sel/dev_sel.jsonl eval/overlap/dev_overlap.jsonl eval/proto/dev_proto.jsonl eval/proto/dev_neg.jsonl"
  fi
  for f in $DEVSETS; do
    s=$(basename "$f" .jsonl)  # every set required in HEAD (the engine is git archive HEAD)
    git cat-file -e "HEAD:$f" 2>/dev/null || { echo "$NAME launch refused: HEAD does not track $f"; exit 1; }
    git diff --quiet HEAD -- "$f" || { echo "$NAME launch refused: $f differs from HEAD"; exit 1; }
    printf '[["%s", "%s"]]\n' "$s" "$HOST/engine/$f" >"$TMPD/sets/$s.json"
    LOCAL+="${LOCAL:+, }[\"$s\", \"$PWD/$f\"]"
    ROWS+="$s:$s.json:${RUN1:+:s1},"
  done
  # shellcheck disable=SC2086  # a list of paths without spaces
  [ -z "$RUN2" ] || echo "$NAME sets: $(for f in $S1POP $RUN2_SETS; do printf '%s=%s ' "$f" "$(grep -c . "$f")"; done)"
  if [ -n "$RUN1" ]; then  # R2, then R3 and R4 (one sets file: dev150 + dev_table, the questions R1 also asks)
    for f in $SIB2 $TIER_SETS; do
      git cat-file -e "HEAD:$f" 2>/dev/null || { echo "$NAME launch refused: HEAD does not track $f"; exit 1; }
      git diff --quiet HEAD -- "$f" || { echo "$NAME launch refused: $f differs from HEAD"; exit 1; }
    done
    printf '[["dev_sibling2", "%s"]]\n' "$HOST/engine/$SIB2" >"$TMPD/sets/dev_sibling2.json"
    LOCAL+=", [\"dev_sibling2\", \"$PWD/$SIB2\"]"
    printf '[["dev150", "%s/engine/eval/mvp3_dev.jsonl"], ["dev_table", "%s/engine/eval/table/dev_table.jsonl"]]\n' "$HOST" "$HOST" \
      >"$TMPD/sets/cpu_ret.json"
    ROWS+="sib2_off:dev_sibling2.json::,cpu_ret_t32:cpu_ret.json::t32rr,cpu_ret_t24:cpu_ret.json::t24,"
  fi
  if [ -n "$RUN3" ]; then  # ON rows, the new sets first, then s1pop and the other sets; an OFF row of RUN3_OFF before its ON row
    R3=
    for s in dev_rowq dev_list dev_noprod s1pop $(for f in $RUN2_SETS; do basename "$f" .jsonl; done); do
      case ",$R3" in *",${s}_rn:"*) continue ;; esac
      case " $RUN3_OFF " in *" $s "*) R3+="$s:$s.json:," ;; esac
      R3+="${s}_rn:$s.json::rn,"
    done
    ROWS=$R3
  fi
  if [ -n "$G5" ]; then
    printf '[["g5_facts", "%s"]]\n' "$HOST/sealed/facts.jsonl" >"$TMPD/sets/g5_facts.json"
    ROWS+="g5_facts:g5_facts.json:,"
  fi
  [ -n "$DATA1" ] && ROWS=${ROWS%,} || ROWS+="dev::"  # the five dev sets + Complete-1
  if [ -z "$GATE3" ]; then  # --gate3 has no dev set
    echo "[$LOCAL]" >"$TMPD/sets.local.dev.json"
    python3 eval/flow1/matrix.py sets --sets "$TMPD/sets.local.dev.json" || { echo "$NAME launch refused: a question file (above)"; exit 1; }
  fi
  if [ -n "$FINAL1" ]; then  # the old pair: host paths under sealed/ as gpu1's old.json; the local parse prints counts only
    [ "$(basename "$FACT")" = mvp10_holdout.jsonl ] && [ "$(basename "$SCEN")" = questions.jsonl ] \
      || { echo "$NAME launch refused: the old pair is mvp10_holdout.jsonl and questions.jsonl"; exit 1; }
    printf '[["sealed_fact", "%s"], ["sealed_scenario", "%s"]]\n' "$HOST/sealed/mvp10_holdout.jsonl" "$HOST/sealed/questions.jsonl" >"$TMPD/sets/old.json"
    printf '[["sealed_fact", "%s"], ["sealed_scenario", "%s"]]\n' "$FACT" "$SCEN" >"$TMPD/sets.local.old.json"
    [ -n "$COUNTS_ONLY" ] || python3 eval/flow1/matrix.py sets --sets "$TMPD/sets.local.old.json" || { echo "$NAME launch refused: a sealed question file (above)"; exit 1; }
  fi
  echo "$NAME rows: $ROWS"
  if [ -n "$DATA1" ]; then  # dev2 measured 70 min from vLLM ready to the end for 473 questions: 9 s each, + 20 min
    # shellcheck disable=SC2086  # DEVSETS is a list of paths without spaces
    if [ -n "$COUNTS_ONLY" ]; then
      NQ=$(( 200 + 200 + 250 + 115 ))  # gate4_prep-claude.md, 2026-12-16
      echo "Gate-4 dry run uses published counts. Sealed parsing and digest checks deferred to --local or launch."
    else
      NQ=$(cat $DATA1_FILES | grep -c .)
    fi
    NEED=$(need_min "$NQ")
    if [ -n "$E2E" ]; then
      [ -z "$G5" ] || NQ=$(( NQ + 400 ))
      NEED=$(e2e_need "$NQ")
      echo "$NAME estimate: $NQ questions x $E2E_Q_S s + $E2E_LOAD min (vLLM load, encode, margin)$([ -n "$G5" ] || echo " + $E2E_S5_MIN min S5") = a hard stop of $NEED min needed"
    elif [ -n "$RUN3" ]; then  # run 2's measured minutes per row (RUN2_MIN), then S5
      NEED=$(run3_need) || exit 2
      echo "$NAME estimate: ON rows s1pop + 14 sets (729 questions) at run 2's measured minutes x 1.1, OFF rows [${RUN3_OFF:-none}] x 1, + 5 vLLM load + 10 margin + $RUN2_S5_MIN min S5 = a hard stop of $NEED min needed"
    elif [ -n "$RUN2$GATE4" ]; then  # the rows as --pre1 estimates them, then S5
      echo "$NAME estimate: $NQ questions -> $(( NEED - 20 )) min + 20 (model load, encode, rows, margin) = $NEED min for the rows (the larger of 9 s a question and the matrix.py chosen-version estimate) + $RUN2_S5_MIN min S5 = a hard stop of $(( NEED + RUN2_S5_MIN )) min needed"
      NEED=$(( NEED + RUN2_S5_MIN ))
    else
    echo "$NAME estimate: $NQ questions -> $(( NEED - 20 )) min + 20 (model load, encode, rows, margin) = a hard stop of $NEED min needed${FINAL1:+ (the larger of 9 s a question and the matrix.py chosen-version estimate)}${RUN1:+ for R1 + R2}"
    fi
    NEEDALL=$NEED
    if [ -n "$RUN1" ]; then
      TIERMIN=$(tier_min)
      NEEDALL=$(( NEED + 2 * TIERMIN ))
      echo "$NAME estimate: R3 and R4 $TIERMIN min each ($TIER_LOAD min vLLM restart and engine load + $TIER_Q s a question): all four rows $NEEDALL min"
    fi
    if [ -n "$DRY" ]; then  # before the host is started: the same rule, with 10 min more for the boot and the tunnel
      DEADLINE=${DRYARGS[0]:-$LATEST} CAP=${DRYARGS[1]:-$CAP_DEFAULT}
      if ! [[ "$DEADLINE" =~ ^([01][0-9]|2[0-3]):[0-5][0-9]$ ]] || [[ "$DEADLINE" > $LATEST ]] || ! [[ "$CAP" =~ ^[0-9]{2,3}$ ]] \
          || [ "$((10#$CAP))" -gt "$CAPMAX" ]; then
        echo "$NAME dry run refused: deadline is HH:MM (Taiwan), $LATEST at the latest; cap is minutes, 10 to $CAPMAX"
        exit 2
      fi
      LEFT=$(( $(left_min "$DEADLINE") - 10 ))
      STOP=$(( LEFT < 10#$CAP ? LEFT : 10#$CAP ))
      LATESTJOB=$(( 10#${DEADLINE%:*}*60 + 10#${DEADLINE#*:} - NEED ))
      if [ -n "$RUN1" ]; then
        ALLJOB=$(( 10#${DEADLINE%:*}*60 + 10#${DEADLINE#*:} - NEEDALL ))
        printf '%s: all four rows: the job must start by %02d:%02d Taiwan (deadline %s, %s min needed); start the host by %02d:%02d\n' \
          "$NAME" $(( ALLJOB / 60 )) $(( ALLJOB % 60 )) "$DEADLINE" "$NEEDALL" $(( (ALLJOB - 10) / 60 )) $(( (ALLJOB - 10) % 60 ))
        printf '%s: R1 + R2 only (R4, then R3 cut): ' "$NAME"
      fi
      printf '%s: the job must start by %02d:%02d Taiwan (deadline %s, %s min needed); start the host by %02d:%02d\n' "$NAME" \
        $(( LATESTJOB / 60 )) $(( LATESTJOB % 60 )) "$DEADLINE" "$NEED" $(( (LATESTJOB - 10) / 60 )) $(( (LATESTJOB - 10) % 60 ))
      if [ -n "$GATE3" ]; then  # the night window: boot at or after 22:30, the job (10 min after the boot) runs to the next day
        NIGHT=$(( 22*60 + 30 + 10 + NEED ))
        printf '%s: night: start the host at or after 22:30 Taiwan; started at 22:30 the job ends by about %02d:%02d; the latest boot of that night window is %02d:%02d the next day (deadline %s)\n' \
          "$NAME" $(( NIGHT / 60 % 24 )) $(( NIGHT % 60 )) $(( (LATESTJOB - 10) / 60 )) $(( (LATESTJOB - 10) % 60 )) "$DEADLINE"
      fi
      if [ -n "$RUN1" ] && [ "$STOP" -ge "$NEED" ]; then
        if [ "$STOP" -ge "$NEEDALL" ]; then echo "$NAME: now all four rows fit (hard stop $STOP min)"
        elif [ "$STOP" -ge $(( NEED + TIERMIN )) ]; then echo "$NAME: now R1-R3 fit (hard stop $STOP min); R4 will not start"
        else echo "$NAME: now R1 + R2 fit (hard stop $STOP min); R3 and R4 will not start"; fi
      fi
    fi
    if [ -n "${STOP:-}" ] && [ "$STOP" -lt "$NEED" ]; then
      WHAT=launch; [ -z "$DRY" ] || WHAT="dry run"
      echo "$NAME $WHAT refused: hard stop $STOP min (the smaller of cap $CAP and the $LEFT min left before $DEADLINE Taiwan${DRY:+, 10 min kept for the boot}) < $NEED min"
      exit 1
    fi
  fi
elif [ -n "$GPU1" ]; then  # the sets files (host paths) and the local parse of the sealed pair and dev_proto (counts only)
  mkdir -p "$TMPD/sets"
  printf '[["sealed_fact", "%s"], ["sealed_scenario", "%s"]]\n' "$HOST/sealed/mvp10_holdout.jsonl" "$HOST/sealed/questions.jsonl" >"$TMPD/sets/old.json"
  printf '[["dev_proto", "%s"]]\n' "$HOST/engine/eval/proto/dev_proto.jsonl" >"$TMPD/sets/dev_proto.json"
  printf '[["sealed_fact", "%s"], ["sealed_scenario", "%s"], ["dev_proto", "%s"]]\n' "$FACT" "$SCEN" "$PWD/eval/proto/dev_proto.jsonl" \
    >"$TMPD/sets.local.gpu1.json"
  python3 eval/flow1/matrix.py sets --sets "$TMPD/sets.local.gpu1.json" || { echo "$NAME launch refused: a question file (above)"; exit 1; }
fi
COMMIT=$(git rev-parse HEAD)
PROOF=gpu_job/upd1/index_proof.json
[ -z "$DATA1" ] || PROOF=$IDXPROOF
DEXRAG_MVP=3 python3 eval/flow1/matrix.py pack --out "$TMPD/flow1_job.tgz" ${PREVIEW:+--allow-dirty} ${UPD1:+--index-proof $PROOF}
git archive --format=tar.gz -o "$TMPD/engine.tgz" "$COMMIT"
grep -q "\"commit\": \"$COMMIT\"" "$TMPD/flow1_job.manifest.json" || { echo "$NAME launch refused: the pack is not HEAD"; exit 1; }
# local proof that an engine directory built this way passes the job's own check (what the host will run first)
rm -rf "$TMPD/check" && mkdir -p "$TMPD/check/engine" "$TMPD/check/out"
tar xzf "$TMPD/engine.tgz" -C "$TMPD/check/engine"
ln -s "$PWD/index_mvp3" "$TMPD/check/engine/index_mvp3"  # this worktree's index: the one the proof pins (S4: not master's)
ln -s "$PWD/index" "$TMPD/check/engine/index"
DEXRAG_MVP=3 python3 eval/flow1/matrix.py verify --engine "$TMPD/check/engine" \
  --manifest "$TMPD/flow1_job.manifest.json" --out "$TMPD/check/out" \
  $([ -n "$UPD1" ] || echo --allow-diff index_mvp3/chunks.jsonl)
if [ -n "$GATE4" ]; then
  echo "gate4 rows: DEXRAG_ROWNUM unset, DEXRAG_ROWPRINT unset, DEXRAG_ONESERIES=1; then eval/run2/s5.py"
  (cd "$TMPD/check/engine" && env -u DEXRAG_ROWPRINT -u DEXRAG_ROWNUM DEXRAG_ONESERIES=1 DEXRAG_MVP=3 python3 -c \
    'import infer_scope, mvp4, sys; sys.exit((mvp4.rowprint_on(), infer_scope.one_series_on(), mvp4.rownum_on()) != (False, True, False))') \
    || { echo "$NAME launch refused: expected W1 off, W2 on, C off"; exit 1; }
fi
if [ -n "$E2E" ]; then  # the switches this launch sends and those gpu_flow1.sh sets, against deploy/config.py; nothing inherited
  env -i PATH="$PATH" HOME="$HOME" DEXRAG_MVP=3 DEXRAG_ROUTE=rule DEXRAG_TWIN=0 "${E2EENV[@]}" \
    python3 "$TMPD/check/engine/eval/g5/session.py" parity --env-only \
    || { echo "$NAME launch refused: the session's switches are not the T48 service's (above)"; exit 1; }
fi
if [ -n "$UPD1" ]; then  # the index that travels: what the local check just proved
  tar czf "$TMPD/upd1_index.tgz" index_mvp3/chunks.jsonl index_mvp3/blocks.jsonl index_mvp3/report.json \
    index_mvp3/cleaned index/*.jsonl index/*.json
fi
if [ -n "$DATA1" ]; then  # what the host checks before the job starts; then the upload list, checked as it will be sent
  (mkdir -p "$TMPD/idx" && cd "$TMPD/idx" && rm -rf ./* && tar xzf "$TMPD/upd1_index.tgz" && find . -type f -print0 | sort -z \
    | xargs -0 -r sha256sum) >"$TMPD/data1_index.sha256"
  UP=("$TMPD/flow1_job.tgz" "$TMPD/engine.tgz" "$TMPD/upd1_index.tgz" "$TMPD/data1_index.sha256")
  for f in "$TMPD/sets/"*.json; do UP+=("$f"); done
  # --final1: the old pair, by exact path and pinned sha256 (anything else sealed is still refused)
  if [ -n "$FINAL1" ] && [ -z "$COUNTS_ONLY" ]; then UP+=("$FACT" "$SCEN"); fi
  if [ -n "$GATE3" ] && [ -z "$COUNTS_ONLY" ]; then UP+=("$G3F"); fi  # by its exact path (upload_check --gate3-facts); never hashed or printed here
  [ -z "$G5" ] || UP+=("$G5F")  # by its exact path (upload_check --gate5-facts); never opened here
  UPG4=()  # --gate4: checked with the list, sent by a scp of its own (it is a second facts.jsonl)
  if [ -n "$GATE4" ] && [ -z "$COUNTS_ONLY" ]; then UPG4=("$G4F"); fi
  OK1=$FACT=$FACT_SHA
  OK2=$SCEN=$SCEN_SHA
  python3 eval/flow1/upload_check.py --commit "$COMMIT" --host "$HOST" ${FINAL1:+--sealed-ok "$OK1" --sealed-ok "$OK2"} ${GATE3:+--gate3-facts "$G3F"} ${GATE4:+--gate4-facts "$G4F"} ${G5:+--gate5-facts "$G5F"} -- "${UP[@]}" ${UPG4[@]+"${UPG4[@]}"} \
    || { echo "$NAME launch refused: the upload list (above)"; exit 1; }
  if [ -n "$DRY" ]; then
    echo "host: $HOST/{job,engine,index_src} replaced; index_src checked against data1_index.sha256; then"
    [ -z "$GATE3" ] || [ -n "$GATE4" ] || echo "host: first (read-only): /home/ubuntu/run1_gpumem.csv -> $RUN1DIR/ (a failure is only noted)"
    [ -z "$COUNTS_ONLY" ] || echo "planned sealed inputs (not opened): $FACT $SCEN $G3F $G4F"
    [ -z "$GATE4" ] || echo "scp: the list above but $G4F; then $G4F -> /home/ubuntu/g4_facts.jsonl (a scp of its own)"
    [ -z "$RUN2" ] || echo "host: first (read-only): /home/ubuntu/gpumem_*.csv -> $FETCH/gpumem_before/ (a failure is only noted)"
    echo "  FLOW1_ROOT=$HOST FLOW1_ENGINE=$HOST/engine FLOW1_FLOW=1 FLOW1_NO_REF=1 FLOW1_GATE2=1 FLOW1_ROWS=$ROWS FLOW1_DATA1=1${FINAL1:+ FLOW1_FINAL1=1}${GATE3:+ FLOW1_GATE3=1}${GATE4:+ FLOW1_GATE4=1}${RUN1:+ FLOW1_RUN1=1 FLOW1_TIER_NEED_MIN=$TIERMIN}${RUN2:+ FLOW1_RUN2=1}${RUN3:+ FLOW1_RUN3=1}${E2E:+ FLOW1_E2E=$E2E ${E2EENV[*]}} FLOW1_NEED_MIN=$NEED setsid nohup bash gpu_flow1.sh <deadline> <cap>"
    [ -z "$RUN2" ] || echo "host: gpu_flow1.sh FLOW1_RUN2: DEXRAG_ROWPRINT unset, DEXRAG_ONESERIES=1; after the rows eval/run2/s5.py -> out/s5/results.md; out/gpumem/"
    [ -z "$RUN3" ] || echo "host: gpu_flow1.sh FLOW1_RUN3: rows *_rn with DEXRAG_ROWNUM=1, the others with it unset; afterwards locally: python eval/run3/assemble3.py --run $FETCH/out --run2 /data/Dexmart/rag/gpu_job/run2/out --out $FETCH/assembled"
    echo "local: FLOW1_LOCAL=$FETCH FLOW1_HOST_OUT=$HOST/out bash flow1_watch.sh (fetch only; log $WATCHLOG)"
    echo "$NAME dry run passed (commit $COMMIT; nothing sent)"
    exit 0
  fi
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
# read-only: what the job needs is there and nothing else holds the GPU
if [ -n "$DATA1" ]; then  # a held job lock is exit 3: that job owns the host and shuts it down itself (no stop here)
  rc=0
  ssh -p 2222 "${SSH[@]}" ubuntu@127.0.0.1 \
    "if test -e $HOST/out/job.lock && ! flock -n $HOST/out/job.lock true; then exit 3; fi; test -x /home/ubuntu/rag/.venv-llm/bin/python && test -s /home/ubuntu/rag/index_mvp3/chunks.jsonl && test -s /home/ubuntu/rag/index/graph1.jsonl && ! systemctl is-active --quiet dexmart-rag-vllm.service && ! systemctl is-active --quiet dexmart-demo" || rc=$?
  if [ "$rc" = 3 ]; then echo "$NAME launch refused: a job is running on the host (it shuts the host down itself)"; exit 3; fi
  if [ "$rc" != 0 ]; then echo "$NAME launch refused: no connection, no venv or index on the host, or a service holds the GPU"; exit 1; fi
  if [ -n "$GATE3" ] && [ -z "$GATE4" ]; then  # GPU run 1 left its GPU memory log on the host (gpu_run1.result.md S3): fetched once, here
    mkdir -p "$RUN1DIR"
    if scp -P 2222 "${SSH[@]}" ubuntu@127.0.0.1:/home/ubuntu/run1_gpumem.csv "$RUN1DIR/"; then
      echo "$NAME: run1_gpumem.csv -> $RUN1DIR/"
    else
      echo "$NAME: run1_gpumem.csv not fetched (not on the host?); the launch goes on"
    fi
  fi
  if [ -n "$RUN2" ]; then  # the GPU memory logs of earlier boots (gpu_up.sh; the Gate-3 one of 12-15 among them)
    mkdir -p "$FETCH/gpumem_before"
    if scp -P 2222 "${SSH[@]}" 'ubuntu@127.0.0.1:/home/ubuntu/gpumem_*.csv' "$FETCH/gpumem_before/"; then
      echo "$NAME: gpumem_*.csv -> $FETCH/gpumem_before/"
    else
      echo "$NAME: gpumem_*.csv not fetched (none on the host?); the launch goes on"
    fi
  fi
elif ! ssh -p 2222 "${SSH[@]}" ubuntu@127.0.0.1 \
    "test -x /home/ubuntu/rag/.venv-llm/bin/python && test -s /home/ubuntu/rag/index_mvp3/chunks.jsonl && test -s /home/ubuntu/rag/index/graph1.jsonl && { test ! -e $HOST/out/job.lock || flock -n $HOST/out/job.lock true; } && ! systemctl is-active --quiet dexmart-rag-vllm.service && ! systemctl is-active --quiet dexmart-demo"; then
  echo "$NAME launch refused: no connection, no venv or index on the host, a job is running, or a service holds the GPU (nothing changed on the host)"
  exit 1
fi
[ -n "$DATA1" ] || UP=("$TMPD/flow1_job.tgz" "$TMPD/engine.tgz")
PUT= ENVS="FLOW1_ROOT=$HOST FLOW1_ENGINE=$HOST/engine FLOW1_FLOW=1"
LINK="ln -s /home/ubuntu/rag/index_mvp3 engine/index_mvp3; ln -s /home/ubuntu/rag/index engine/index"
if [ -n "$UPD1" ]; then
  [ -n "$DATA1" ] || UP+=("$TMPD/upd1_index.tgz")
  LINK="rm -rf index_src; mkdir index_src; tar xzf /home/ubuntu/upd1_index.tgz -C index_src; ln -s $HOST/index_src/index_mvp3 engine/index_mvp3; ln -s $HOST/index_src/index engine/index; test \"\$(sha256sum < engine/index_mvp3/chunks.jsonl | cut -c1-64)\" = $(sha256sum < index_mvp3/chunks.jsonl | cut -c1-64)"
  ENVS="$ENVS FLOW1_NO_REF=1"
  [ -z "$DATA1" ] || LINK="$LINK; (cd index_src && sha256sum --quiet -c /home/ubuntu/data1_index.sha256)"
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
if [ -n "$DEV2$DATA1" ]; then  # the dev sets files only, under sealed/ where gpu_flow1.sh reads a row's sets file
  SETF=$(cd "$TMPD/sets" && echo *.json)
  [ -z "$FINAL1" ] || SETF="$SETF mvp10_holdout.jsonl questions.jsonl"  # already in UP (checked there)
  [ -z "$GATE3$G5" ] || SETF="$SETF facts.jsonl"
  [ -z "$GATE4" ] || SETF="$SETF g4_facts.jsonl"  # its own scp below
  [ -n "$DATA1" ] || for f in $SETF; do UP+=("$TMPD/sets/$f"); done
  PUT="rm -rf sealed; mkdir -m 700 sealed; cd /home/ubuntu; mv $SETF $HOST/sealed/; cd $HOST; chmod 600 sealed/*; for f in $SETF; do test -s sealed/\$f; done; "
  ENVS="$ENVS FLOW1_GATE2=1 FLOW1_ROWS=$ROWS${DATA1:+ FLOW1_DATA1=1}${FINAL1:+ FLOW1_FINAL1=1}${GATE3:+ FLOW1_GATE3=1}${GATE4:+ FLOW1_GATE4=1}${RUN1:+ FLOW1_RUN1=1 FLOW1_TIER_NEED_MIN=$TIERMIN}${RUN2:+ FLOW1_RUN2=1}${RUN3:+ FLOW1_RUN3=1}${E2E:+ FLOW1_E2E=$E2E ${E2EENV[*]}}"
  if [ -n "$DATA1" ]; then  # the list just built is the one checked in the dry run: checked again as it is sent
    python3 eval/flow1/upload_check.py --commit "$COMMIT" --host "$HOST" ${FINAL1:+--sealed-ok "$OK1" --sealed-ok "$OK2"} ${GATE3:+--gate3-facts "$G3F"} ${GATE4:+--gate4-facts "$G4F"} ${G5:+--gate5-facts "$G5F"} -- "${UP[@]}" ${UPG4[@]+"${UPG4[@]}"} >/dev/null \
      || { echo "$NAME launch refused: the upload list (above)"; exit 1; }
    ENVS="$ENVS FLOW1_NEED_MIN=$NEED"  # the job refuses (and shuts down) when its own hard stop is shorter
    LEFT=$(left_min "$DEADLINE")
    STOP=$(( LEFT < 10#$CAP ? LEFT : 10#$CAP ))  # now, after the pack and the checks
    if [ "$STOP" -lt "$NEED" ]; then
      echo "$NAME launch refused before the upload: hard stop $STOP min (cap $CAP, $LEFT min left before $DEADLINE Taiwan) < $NEED min"
      exit 1
    fi
  fi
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
if [ -n "$GATE4" ] && ! scp -P 2222 "${SSH[@]}" "$G4F" ubuntu@127.0.0.1:/home/ubuntu/g4_facts.jsonl; then
  echo "$NAME launch refused: the upload of the Gate-4 facts failed (nothing unpacked, no job started)"
  exit 1
fi
# unpack, link the index, check the commit and the index, and only then start the detached job (set -e on the host)
RMPAIR=  # --final1 (review 2026-11-25): a refusal on the host removes the pair scp left in /home/ubuntu
[ -z "$FINAL1" ] || RMPAIR="rm -f /home/ubuntu/mvp10_holdout.jsonl /home/ubuntu/questions.jsonl${GATE3:+ /home/ubuntu/facts.jsonl}${GATE4:+ /home/ubuntu/g4_facts.jsonl}; "
[ -z "$G5" ] || RMPAIR="rm -f /home/ubuntu/facts.jsonl; "
if [ -n "$DATA1" ]; then  # a failed unpack / index / commit check shuts the host down there (no job, no trap yet)
  ssh -p 2222 "${SSH[@]}" ubuntu@127.0.0.1 \
    "mkdir -p $HOST && cd $HOST || exit 1; if [ -e out/job.lock ] && ! flock -n out/job.lock true; then echo '$NAME launch refused: a job is running'; ${RMPAIR}exit 3; fi; if ! ( set -e; rm -rf job engine; mkdir job engine; ${PUT}tar xzf /home/ubuntu/flow1_job.tgz -C job; tar xzf /home/ubuntu/engine.tgz -C engine; $LINK; test -s engine/index_mvp3/chunks.jsonl; test -s engine/flow.py; grep -q '\"commit\": \"$COMMIT\"' job/flow1_manifest.json; test -s job/gpu_flow1.sh ); then echo '$NAME launch refused on the host: unpack, index or commit check failed; shutting the host down'; ${RMPAIR}${FINAL1:+rm -rf sealed; }${G5:+rm -rf sealed; }sudo shutdown -h now; exit 4; fi; cd $HOST/job; $ENVS setsid nohup bash gpu_flow1.sh '$DEADLINE' '$CAP' </dev/null >/dev/null 2>&1 & sleep 5; tail -n 3 $HOST/out/job.log || true"
else
ssh -p 2222 "${SSH[@]}" ubuntu@127.0.0.1 \
  "set -e; mkdir -p $HOST; cd $HOST; if [ -e out/job.lock ] && ! flock -n out/job.lock true; then echo '$NAME launch refused: a job is running'; exit 1; fi; rm -rf job engine; mkdir job engine; ${PUT}tar xzf /home/ubuntu/flow1_job.tgz -C job; tar xzf /home/ubuntu/engine.tgz -C engine; $LINK; test -s engine/index_mvp3/chunks.jsonl; test -s engine/flow.py; grep -q '\"commit\": \"$COMMIT\"' job/flow1_manifest.json; test -s job/gpu_flow1.sh; cd job; $ENVS setsid nohup bash gpu_flow1.sh '$DEADLINE' '$CAP' </dev/null >/dev/null 2>&1 & sleep 5; tail -n 3 $HOST/out/job.log || true"
fi
[ -z "$DATA1" ] || trap - EXIT  # the job owns the host from here (it shuts it down itself)
case "$FETCH" in /*) mkdir -p "$FETCH" && chmod 700 "$FETCH" ;; esac
FLOW1_LOCAL=$FETCH FLOW1_HOST_OUT=$HOST/out setsid nohup bash "$PWD/flow1_watch.sh" </dev/null >/dev/null 2>&1 &
echo "$NAME launched (commit $COMMIT, deadline $DEADLINE Taiwan, cap $CAP min); watcher log: $WATCHLOG"
