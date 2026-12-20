#!/usr/bin/env bash
# The price-performance replay (docs/briefs/2026-12-19/model-value-spec.md), made from gpu_e1.sh: groups v1, v2 of
# reader.py --value on the dev rows of run 2. No sealed file is sent, read or written without --g3.
# --g3 (docs/briefs/2026-12-20/g3-int4-tripwire.md): the sealed g3 set instead of the dev rows, once. Replies and all
# logs go to reader.py's G3_OUT; only counts, timings, GPU memory and provenance go to gpu_job/value-g3.
# --controller (docs/briefs/2026-12-21/fix-round.md, 甲): the two controller prompts on the stored fact replies instead of the
# reader (eval/fixround/controller.py). Rows and logs go to reader.py's CONTROLLER_OUT; only counts, GPU memory and
# provenance go to gpu_job/fix-round/controller.
#   bash gpu_value.sh [--dry-run] [--only v1 [--g3 | --controller]] [HH:MM, 21:00] [cap minutes, 300]
set -euo pipefail
umask 077
cd "$(dirname "$0")"
host=ubuntu@127.0.0.1
root=/home/ubuntu/value
dev=/data/Dexmart/rag/gpu_job/value/
remote() {
  ssh -p 2222 -i ~/.ssh/isaac_gpu -o BatchMode=yes -o ConnectTimeout=15 -o ServerAliveInterval=15 "$host" "$@"
}
if [[ ${1:-} == --host ]]; then
  [[ $PWD == "$root" ]] || exit 2
  finish() {
    local status=$?
    trap - EXIT
    set +e
    echo "$status" >dev/DONE
    for ((i=0; i<75 && EPOCHSECONDS<$2-5; i++)); do
      [[ ! -e FETCHED ]] || break
      sleep 2
    done
    sudo shutdown -h now || sudo poweroff
  }
  trap 'finish "$@"' EXIT
  trap 'exit 1' TERM INT HUP
  mkdir -p dev logs ${4:+"${4#--}"}
  sha256sum -c inputs.sha256
  tar xzf engine.tgz
  tar xzf data.tgz
  sha256sum -c index.sha256
  cp commit inputs.sha256 index.sha256 dev/
  (( EPOCHSECONDS < $2 - 75 ))
  if systemctl cat dexmart-demo >/dev/null 2>&1; then timeout 120 sudo systemctl stop dexmart-demo; fi
  export DEXRAG_MVP=3 DEXRAG_ROUTE=rule DEXRAG_TWIN=0
  export VLLM_NO_USAGE_STATS=1 DO_NOT_TRACK=1 HF_HUB_DISABLE_TELEMETRY=1 HF_HUB_OFFLINE=1
  export VLLM_USE_FLASHINFER_SAMPLER=0 PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
  unset DEXRAG_REASON DEXRAG_REASON_THINK DEXRAG_GRAPH DEXRAG_GRAPH2 DEXRAG_GRAPH2_FACT
  timeout -k 5 "$(( $2 - EPOCHSECONDS - 35 ))" /home/ubuntu/rag/.venv-llm/bin/python -m eval.replay.reader "$(($2-75))" --value ${3:+"$3"} ${4:+"$4"}
  exit
fi

dry=0
if [[ ${1:-} == --dry-run ]]; then
  dry=1
  shift
else
  trap 'remote "sudo shutdown -h now || sudo poweroff" || echo "SSH shutdown failed" >&2' EXIT
fi
only=
g3=
controller=
private=
logs=logs  # the host folder with the logs; with --g3 and --controller also the replies
disk="v1 25 GiB, v2 45 GiB"
if [[ ${1:-} == --only ]]; then
  [[ ${2:-} == v1 ]] || { echo "--only takes v1" >&2; exit 2; }
  only=v1
  disk="v1 25 GiB"
  dev=/data/Dexmart/rag/gpu_job/value-v1b/
  shift 2
  if [[ ${1:-} == --g3 ]]; then
    g3=--g3
    logs=g3
    dev=/data/Dexmart/rag/gpu_job/value-g3/
    private=$(/data/Dexmart/rag/.venv/bin/python -m eval.replay.reader g3-out)
    shift
  elif [[ ${1:-} == --controller ]]; then
    controller=--controller
    logs=controller
    dev=/data/Dexmart/rag/gpu_job/fix-round/controller/
    private=$(/data/Dexmart/rag/.venv/bin/python -m eval.replay.reader controller-out)
    shift
  fi
fi
private=${private:-${dev}logs/}
deadline=${1:-21:00}
cap=${2:-300}
[[ $# -le 2 && $deadline =~ ^([01][0-9]|2[01]):[0-5][0-9]$ && ! $deadline > 21:00 && $cap =~ ^[1-9][0-9]{0,2}$ && $cap -le 300 ]] || exit 2
echo "Taiwan $deadline cap ${cap}m; free on /: $disk, else that group is skipped"
echo "fetch dev -> $dev ; logs -> $private ; self-stop sudo shutdown -h now"
if (( dry )); then
  /data/Dexmart/rag/.venv/bin/python -m eval.replay.reader --dry-run --value ${only:+"$only"} ${g3:+"$g3"} ${controller:+"$controller"}
  exit
fi
end=$(TZ=UTC-8 date -d "today $deadline" +%s)
(( end <= EPOCHSECONDS + cap*60 )) || end=$((EPOCHSECONDS + cap*60))
(( end > EPOCHSECONDS + 120 )) || exit 2
[[ -z "$(git status --porcelain --untracked-files=no)" ]] || { echo "uncommitted changes" >&2; exit 2; }
once=
if [[ $g3 ]]; then
  # The set is read once: any reply counts, here or still on the host. A start without a reply may be repeated.
  replies=
  [[ ! -e $private ]] || replies=$(find "$private" -name matrix.jsonl -size +0)
  [[ -z $replies ]] || { echo "g3 was already read: $private" >&2; exit 2; }
  once="test -z \"\$(find $root*/$logs -name matrix.jsonl -size +0 2>/dev/null)\" || exit 4;"
else
  [[ ! -e ${dev}DONE ]] || { echo "results exist in $dev, move them away first" >&2; exit 2; }
fi
input=
if [[ $controller ]]; then  # built before the host is touched: a stored row that does not replay stops the launch here
  mkdir -p "$private"
  rm -f "${private}controller_input.jsonl"
  /data/Dexmart/rag/.venv/bin/python -m eval.fixround.controller input "${private}controller_input.jsonl"
  input="-C $private controller_input.jsonl"
fi
# A finished run on the host is kept under the time of its DONE.
# A timer survives loss of the tunnel or launcher, including during upload.
remote "umask 077; if test -d $root; then test -f $root/dev/DONE || exit 3; fi; $once if test -d $root; then mv -T $root $root-\$(date -r $root/dev/DONE +%Y%m%dT%H%M%S) || exit 2; fi; mkdir $root || exit 2; sudo systemd-run --timer-property=AccuracySec=1s --on-active=$((end-EPOCHSECONDS))s /usr/sbin/shutdown -h now" || {
  rc=$?
  if (( rc == 3 )); then trap - EXIT; echo "value root exists, check existing job and shutdown" >&2; fi
  if (( rc == 4 )); then echo "g3 was already read: replies are on the host, below $root*" >&2; fi
  exit "$rc"
}
tmp=$(mktemp -d)
git rev-parse HEAD >"$tmp/commit"
/data/Dexmart/rag/.venv/bin/python - "$tmp" <<'PYTHON'
from pathlib import Path
import hashlib, json, subprocess, sys
from eval.run2.assemble import QUESTION_FILES
tmp = Path(sys.argv[1])
run = Path("/data/Dexmart/rag/gpu_job/run2/out")
with (tmp/"index.sha256").open("w") as manifest:
    for name in ("index/lookup_v3.jsonl", "index_mvp3/chunks.jsonl"):
        digest = hashlib.sha256((Path("/data/tmp/dx/cand3")/name).read_bytes()).hexdigest()
        for matrix in run.glob("*/matrix.jsonl"):
            if json.loads(matrix.with_name("provenance.json").read_text())["index"][name] != digest:
                sys.exit(f"run2 index mismatch: {name}")
        print(digest, name, file=manifest)
subprocess.run(["git", "archive", "--format=tar.gz", "-o", tmp/"engine.tgz", "HEAD", "--",
                "*.py", ":(glob)*.json", "corpus_v3/*.json", "corpus_v3/src/*.md",
                "eval/results/GPU1_freeze.json", "llm1_prompts", "mvp4_prompts", *QUESTION_FILES], check=True)
PYTHON
cp gpu_value.sh "$tmp/"
(
  cd /data/Dexmart/rag/gpu_job/run2/out
  matrices=(*/matrix.jsonl)
  [[ $(cat "${matrices[@]}" | wc -l) == 729 ]]
  tar czf "$tmp/data.tgz" "${matrices[@]}" -C /data/tmp/dx/cand3 index/lookup_v3.jsonl index_mvp3/chunks.jsonl $input
)
(
  cd "$tmp"
  sha256sum engine.tgz data.tgz gpu_value.sh commit index.sha256 >inputs.sha256
  tar cf - . | remote "cd $root && tar xf -"
)
rm -rf "$tmp"
mkdir -p "$dev" "$private"
remote "cd $root && mkdir dev $logs && (setsid nohup bash gpu_value.sh --host $end $only $g3$controller </dev/null >$logs/driver.log 2>&1 &)"
trap - EXIT
# Pull again after DONE.
fetch() {
  rsync -az --timeout=30 -e "ssh -p 2222 -i $HOME/.ssh/isaac_gpu -o BatchMode=yes -o ConnectTimeout=10" "$host:$root/$1/" "$2"
}
while (( EPOCHSECONDS < end )); do
  if remote "test -f $root/dev/DONE"; then
    if fetch "$logs" "$private" && fetch dev "$dev"; then
      remote "touch $root/FETCHED"
      exit "$(cat "${dev}DONE")"
    fi
  else
    fetch "$logs" "$private" && fetch dev "$dev" || true
  fi
  sleep 10
done
echo "Final fetch unconfirmed; results retained on host" >&2
exit 1
