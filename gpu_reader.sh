#!/usr/bin/env bash
# Local launcher and detached host supervisor. Only the host runs reader.py live.
set -euo pipefail
umask 077
cd "$(dirname "$0")"
host=ubuntu@127.0.0.1
root=/home/ubuntu/reader1
dev=/data/Dexmart/rag/gpu_job/reader1/
sealed=/data/gate4-sealed/run/reader/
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
  mkdir -p dev g3
  sha256sum -c inputs.sha256
  tar xzf engine.tgz
  tar xzf data.tgz
  sha256sum -c index.sha256
  test -s /home/ubuntu/gate4/sealed/facts.jsonl
  cp commit inputs.sha256 index.sha256 dev/
  (( EPOCHSECONDS < $2 - 75 ))
  if systemctl cat dexmart-demo >/dev/null 2>&1; then timeout 120 sudo systemctl stop dexmart-demo; fi
  export DEXRAG_MVP=3 DEXRAG_ROUTE=rule DEXRAG_TWIN=0 DEMO_MODEL_NAME=qwen3.6-27b-int4
  export VLLM_NO_USAGE_STATS=1 DO_NOT_TRACK=1 HF_HUB_DISABLE_TELEMETRY=1 HF_HUB_OFFLINE=1
  export VLLM_USE_FLASHINFER_SAMPLER=0 PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
  unset DEXRAG_REASON DEXRAG_REASON_THINK DEXRAG_GRAPH DEXRAG_GRAPH2 DEXRAG_GRAPH2_FACT
  timeout -k 5 "$(( $2 - EPOCHSECONDS - 35 ))" /home/ubuntu/rag/.venv-llm/bin/python -m eval.replay.reader "$(($2-75))"
  exit
fi

dry=0
if [[ ${1:-} == --dry-run ]]; then
  dry=1
  shift
else
  trap 'remote "sudo shutdown -h now || sudo poweroff" || echo "SSH shutdown failed" >&2' EXIT
fi
deadline=${1:-21:00}
cap=${2:-300}
[[ $# -le 2 && $deadline =~ ^([01][0-9]|2[01]):[0-5][0-9]$ && ! $deadline > 21:00 && $cap =~ ^[1-9][0-9]{0,2}$ && $cap -le 300 ]] || exit 2
echo "Taiwan $deadline cap ${cap}m; df / >=40 GiB for FP8; background snapshot at a0"
echo "fetch dev -> $dev ; g3 -> $sealed ; self-stop sudo shutdown -h now"
if (( dry )); then
  /data/Dexmart/rag/.venv/bin/python -m eval.replay.reader --dry-run
  exit
fi
end=$(TZ=UTC-8 date -d "today $deadline" +%s)
(( end <= EPOCHSECONDS + cap*60 )) || end=$((EPOCHSECONDS + cap*60))
(( end > EPOCHSECONDS + 120 )) || exit 2
# A timer survives loss of the tunnel or launcher, including during upload.
remote "umask 077; if test -d $root && ! test -f $root/dev/DONE; then exit 3; fi; mkdir $root || exit 2; sudo systemd-run --timer-property=AccuracySec=1s --on-active=$((end-EPOCHSECONDS))s /usr/sbin/shutdown -h now" || {
  rc=$?
  if (( rc == 3 )); then trap - EXIT; echo "reader1 root exists, check existing job and shutdown" >&2; fi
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
cp gpu_reader.sh "$tmp/"
(
  cd /data/Dexmart/rag/gpu_job/run2/out
  matrices=(*/matrix.jsonl)
  [[ $(cat "${matrices[@]}" | wc -l) == 729 ]]
  tar czf "$tmp/data.tgz" "${matrices[@]}" -C /data/tmp/dx/cand3 index/lookup_v3.jsonl index_mvp3/chunks.jsonl \
    -C /data/tmp/dx/feas1 eval/replay/{replay,reader}.py
)
(
  cd "$tmp"
  sha256sum engine.tgz data.tgz gpu_reader.sh commit index.sha256 >inputs.sha256
  tar cf - . | remote "cd $root && tar xf -"
)
rm -rf "$tmp"
mkdir -p "$dev" "$sealed"
remote "cd $root && mkdir dev g3 && (setsid nohup bash gpu_reader.sh --host $end </dev/null >g3/driver.log 2>&1 &)"
trap - EXIT
# Only the sealed destination receives server/driver logs. Pull again after DONE.
fetch() {
  rsync -az --timeout=30 -e "ssh -p 2222 -i $HOME/.ssh/isaac_gpu -o BatchMode=yes -o ConnectTimeout=10" "$host:$root/$1/" "$2"
}
while (( EPOCHSECONDS < end )); do
  if remote "test -f $root/dev/DONE"; then
    if fetch g3 "$sealed" && fetch dev "$dev"; then
      remote "touch $root/FETCHED"
      exit "$(cat "${dev}DONE")"
    fi
  else
    fetch g3 "$sealed" && fetch dev "$dev" || true
  fi
  sleep 10
done
echo "Final fetch unconfirmed; results retained on host" >&2
exit 1
