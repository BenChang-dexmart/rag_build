#!/usr/bin/env bash
# The whole test suite on the GPU host beside the demo; suite_pack.py makes what it needs.
#   suite_host.sh start --until HH:MM [--jobs N]    Taiwan time; detached. Results: out/result.json, out/suite.log, out/pytest.log
#   suite_host.sh status | stop
# It runs in a systemd unit of its own that sees this folder's data/ as /data (run_tests.py and some tests name
# /data/Dexmart/rag), has a loopback of its own (no port of the demo, no internet), no GPU, no sudo, a read-only home without
# the other folders in it, at most 4 cores and 16 GB, and is killed as a whole at --until. No package is installed; what the
# host lacks is printed first.
set -euo pipefail
S=$(dirname "$(readlink -f "$0")")
UNIT=dexrag-suite.service
VENV=${SUITE_VENV:-/home/ubuntu/rag/.venv-llm}  # the service's own: Python 3.12 with torch, fastapi, transformers

if [ "${1:-}" = inside ]; then  # in the unit, as ubuntu
  export HOME=$S/home PYTHONUTF8=1
  R=/data/suite/rag M=/data/Dexmart/rag
  # everything below writes under /data: only when that is this folder's data/
  [ "$S/data" -ef /data ] || { echo 'suite: /data is not the copy; nothing done'; exit 1; }
  git -C "$R" checkout -q -f HEAD
  [ "$(git -C "$R" rev-parse HEAD)" = "$(cat "$S/COMMIT")" ] || { echo 'suite: not the packed commit'; exit 1; }
  # as install.sh makes the web process's venv: no pip, the packages through a .pth; pylib last, so the host's own win
  for v in "$M/.venv" "$M/deploy/.venv"; do
    "$VENV/bin/python" -m venv --without-pip --clear "$v"
    { "$VENV/bin/python" -c 'import sysconfig; print(sysconfig.get_paths()["purelib"])'; echo "$S/pylib"; } \
      >"$("$v/bin/python" -c 'import sysconfig; print(sysconfig.get_paths()["purelib"])')/_suite.pth"
  done
  mkdir -p /data/tmp/dx "$HOME/.cache/huggingface/hub"
  ln -sfn "$R/docs" "$M/docs"       # eval/e1/measure.py reads its labels there
  ln -sfn "$R" /data/tmp/dx/cand3   # the same index
  for d in /home/ubuntu/.cache/huggingface/hub/models--*; do
    [ ! -d "$d" ] || [ -e "$HOME/.cache/huggingface/hub/$(basename "$d")" ] || ln -s "$d" "$HOME/.cache/huggingface/hub/"
  done
  cd "$R"
  P=$M/.venv/bin/python
  "$P" -c 'import sys, torch, pytest, transformers; print("suite: python", sys.version.split()[0], "torch", torch.__version__, "cuda", torch.cuda.is_available(), "pytest", pytest.__version__)'
  for m in fastapi httpx jinja2 psutil numpy tokenizers openpyxl jsonschema sentence_transformers openvino; do
    "$P" -c "import importlib.util, sys; sys.exit(importlib.util.find_spec('$m') is None)" || echo "suite: the host has no Python package $m"
  done
  for t in node google-chrome openssl pdftotext rsync; do [ -n "$(PATH=/usr/local/bin:/usr/bin:/bin command -v "$t")" ] || echo "suite: the host has no $t"; done
  rc=0
  "$P" run_tests.py --compare docs/testing/baseline.json --jobs "$2" --timeout 420 --out "$S/out/result.json" --log "$S/out/pytest.log" || rc=$?
  echo "suite: exit $rc"
  exit 0
fi

case "${1:-}" in
  status)
    systemctl is-active "$UNIT" || true
    grep -c '^\[' "$S/out/suite.log" || true
    tail -n 5 "$S/out/suite.log"
    exit 0 ;;
  stop) sudo systemctl stop "$UNIT"; exit ;;
  start) shift ;;
  *) sed -n '3,4p' "$0"; exit 2 ;;
esac
UNTIL='' JOBS=4
while [ $# -gt 0 ]; do
  case "$1" in
    --until) UNTIL=${2:?HH:MM}; shift ;;
    --jobs) JOBS=${2:?N}; shift ;;
    *) echo "suite: unknown option $1"; exit 2 ;;
  esac
  shift
done
[[ "$UNTIL" =~ ^([01][0-9]|2[0-3]):[0-5][0-9]$ ]] || { echo 'suite: --until HH:MM (Taiwan time) is needed'; exit 2; }
[[ "$JOBS" =~ ^[1-8]$ ]] || { echo 'suite: --jobs 1 to 8'; exit 2; }
# the next $UNTIL in Taiwan (UTC+8), as minutes_left in demo_up.sh: at most 6 hours ahead, not across the host's stop at 22:00
NOW=$(( ($(date +%s) + 8*3600) % 86400 ))
SEC=$(( (10#${UNTIL%:*}*3600 + 10#${UNTIL#*:}*60 - NOW + 86400) % 86400 ))
[ "$SEC" -le $(( 6*3600 )) ] || { echo "suite: the next $UNTIL in Taiwan is more than 6 hours away (a time already past counts as tomorrow's); not started"; exit 1; }
[ "$SEC" -le $(( (22*3600 - NOW + 86399) % 86400 + 1 - 600 )) ] || { echo "suite: $UNTIL is after 21:50, and the host's schedule stops it at 22:00; not started"; exit 1; }
[ "$SEC" -ge 480 ] || { echo "suite: --until $UNTIL leaves under 8 minutes; not started"; exit 1; }
[ "$(systemctl is-active "$UNIT" || true)" != active ] || { echo 'suite: it is running'; exit 1; }
[ -x "$VENV/bin/python" ] || { echo "suite: no $VENV"; exit 1; }
[ -d /data ] || { echo 'suite: no /data to put this folder on (install.sh makes it)'; exit 1; }
command -v git >/dev/null || { echo 'suite: the host has no git, and run_tests.py lists the test files with it'; exit 1; }
FREE=$(( $(sed -n 's/^MemAvailable: *\([0-9]*\) kB/\1/p' /proc/meminfo) / 1048576 ))
[ "$FREE" -ge 20 ] || { echo "suite: $FREE GB of memory free, 20 are needed (16 at most for the suite)"; exit 1; }
HIDE=() REAL=$(dirname "$(readlink -f "$VENV")")  # the venv is a link into an older checkout: of that folder only the venv shows
for p in /home/ubuntu/* /home/ubuntu/.ssh /home/ubuntu/.aws; do  # the demo's passwords, question sets of earlier runs
  case "$p" in
    "$S"|/home/ubuntu/rag) ;;
    "$REAL") for q in "$p"/* "$p"/.[!.]*; do [ "$q" = "$p/${VENV##*/}" ] || HIDE+=(-p "InaccessiblePaths=-\"$q\""); done ;;
    *) HIDE+=(-p "InaccessiblePaths=-\"$p\"") ;;
  esac
done
mkdir -p "$S/out" "$S/data/Dexmart/rag/deploy"
rm -f "$S/out/"*
sudo systemd-run --quiet --collect --unit="$UNIT" --uid=ubuntu -p "RuntimeMaxSec=$SEC" -p TimeoutStopSec=10 \
  -p "BindPaths=$S/data:/data" -p PrivateTmp=yes -p PrivateNetwork=yes -p PrivateDevices=yes -p NoNewPrivileges=yes \
  -p ProtectSystem=full -p ProtectHome=read-only -p "ReadWritePaths=$S" "${HIDE[@]}" \
  -p CPUQuota=400% -p Nice=15 -p MemoryMax=16G -p MemorySwapMax=0 -p IOSchedulingClass=idle \
  -p "StandardOutput=append:$S/out/suite.log" -p "StandardError=append:$S/out/suite.log" \
  --setenv="SUITE_VENV=$VENV" /bin/bash "$S/suite_host.sh" inside "$JOBS"
sleep 3
[ "$(systemctl is-active "$UNIT" || true)" = active ] || { echo 'suite: it ended at once:'; cat "$S/out/suite.log" || true; exit 1; }
echo "suite: started, ends by itself at $UNTIL; bash $S/suite_host.sh status"
