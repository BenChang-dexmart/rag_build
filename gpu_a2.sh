#!/usr/bin/env bash
# The A2 small test (eval/a2/README.md): stored evidence of 270 questions read with DEXRAG_CASES off and on, no
# retrieval. Made from gpu_value.sh, without its shutdowns: this job never starts, stops or schedules a stop of the
# host. Whoever starts it brings the host up first (gpu_up.sh) and stops it afterwards.
#   bash gpu_a2.sh [--dry-run] [cap minutes, 90]
#   bash gpu_a2.sh --fetch        the results of a run whose launcher was lost
set -euo pipefail
umask 077
cd "$(dirname "$0")"
host=ubuntu@127.0.0.1
root=/home/ubuntu/a2
dev=/data/Dexmart/rag/gpu_job/a2/
remote() {
  ssh -p 2222 -i ~/.ssh/isaac_gpu -o BatchMode=yes -o ConnectTimeout=15 -o ServerAliveInterval=15 "$host" "$@"
}
fetch() {
  rsync -az --timeout=30 -e "ssh -p 2222 -i $HOME/.ssh/isaac_gpu -o BatchMode=yes -o ConnectTimeout=10" "$host:$root/dev/" "$dev" &&
    rsync -az --timeout=30 -e "ssh -p 2222 -i $HOME/.ssh/isaac_gpu -o BatchMode=yes -o ConnectTimeout=10" "$host:$root/logs/" "${dev}logs/"
}
still_on() { echo "The host is still running and is billed; stop it when nothing else needs it." >&2; }

if [[ ${1:-} == --host ]]; then
  [[ $PWD == "$root" ]] || exit 2
  demo=0
  finish() {
    local status=$?
    trap - EXIT
    set +e
    if (( demo )); then sudo systemctl start dexmart-demo; fi
    echo "$status" >dev/DONE
  }
  trap finish EXIT
  trap 'exit 1' TERM INT HUP
  sha256sum -c inputs.sha256
  tar xzf engine.tgz
  tar xzf data.tgz
  sha256sum -c index.sha256
  cp commit inputs.sha256 index.sha256 rows.jsonl dev/
  if systemctl is-active --quiet dexmart-demo; then demo=1; timeout 120 sudo systemctl stop dexmart-demo; fi
  export DEXRAG_MVP=3 DEXRAG_ROUTE=rule DEXRAG_TWIN=0
  export VLLM_NO_USAGE_STATS=1 DO_NOT_TRACK=1 HF_HUB_DISABLE_TELEMETRY=1 HF_HUB_OFFLINE=1
  export VLLM_USE_FLASHINFER_SAMPLER=0 PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
  unset DEXRAG_CASES DEXRAG_REASON DEXRAG_REASON_THINK DEXRAG_GRAPH DEXRAG_GRAPH2 DEXRAG_GRAPH2_FACT
  timeout -k 30 "$(( $2 - EPOCHSECONDS ))" /home/ubuntu/rag/.venv-llm/bin/python -m eval.a2.run host "$(( $2 - 60 ))"
  exit
fi
if [[ ${1:-} == --fetch ]]; then
  mkdir -p "${dev}logs"
  fetch
  still_on
  exit "$(cat "${dev}DONE")"
fi

dry=0
if [[ ${1:-} == --dry-run ]]; then dry=1; shift; fi
cap=${1:-90}
[[ $# -le 1 && $cap =~ ^[1-9][0-9]{0,2}$ && $cap -le 180 ]] || exit 2
[[ -z "$(git status --porcelain --untracked-files=no)" ]] || { echo "uncommitted changes" >&2; exit 2; }
(( dry )) || [[ ! -e ${dev}DONE ]] || { echo "results exist in $dev, move them away first" >&2; exit 2; }

tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
git rev-parse HEAD >"$tmp/commit"
/data/Dexmart/rag/.venv/bin/python -m eval.a2.run rows "$tmp/rows.jsonl"
(
  cd /data/tmp/dx/cand3
  sha256sum index/lookup_v3.jsonl index/graph1.jsonl index/spec_v3.jsonl index_mvp3/chunks.jsonl >"$tmp/index.sha256"
)
grep -q '^30bfa88fed91.* index/lookup_v3.jsonl$' "$tmp/index.sha256" && grep -q '^3c1f3c6e4ac6.* index_mvp3/chunks.jsonl$' "$tmp/index.sha256" ||
  { echo "not the index the stored evidence was read from" >&2; exit 2; }
git archive --format=tar.gz -o "$tmp/engine.tgz" HEAD -- '*.py' ':(glob)*.json' 'corpus_v3/*.json' 'corpus_v3/src/*.md' \
  eval/a2 eval/results/GPU1_freeze.json llm1_prompts mvp4_prompts
tar czf "$tmp/data.tgz" -C /data/tmp/dx/cand3 index/lookup_v3.jsonl index/graph1.jsonl index/spec_v3.jsonl index_mvp3/chunks.jsonl
cp gpu_a2.sh "$tmp/"
( cd "$tmp" && sha256sum engine.tgz data.tgz rows.jsonl gpu_a2.sh commit index.sha256 >inputs.sha256 )
echo "$(wc -l <"$tmp/rows.jsonl") questions, upload $(du -ch "$tmp"/* | tail -1 | cut -f1), cap ${cap}m, results -> $dev"
if (( dry )); then
  if [[ -n ${A2_PACK:-} ]]; then mkdir "$A2_PACK"; cp "$tmp"/* "$A2_PACK/"; fi
  exit
fi

trap 'rm -rf "$tmp"; still_on' EXIT
end=$((EPOCHSECONDS + cap*60))
# A finished run on the host is kept under the time of its DONE; an unfinished one is never touched.
remote "umask 077; if test -d $root; then test -f $root/dev/DONE || { echo 'a run is still going in $root' >&2; exit 3; }; mv -T $root $root-\$(date -r $root/dev/DONE +%Y%m%dT%H%M%S) || exit 2; fi; mkdir -p $root/dev $root/logs"
( cd "$tmp" && tar cf - . ) | remote "cd $root && tar xf -"
mkdir -p "${dev}logs"
remote "cd $root && (setsid nohup bash gpu_a2.sh --host $end </dev/null >logs/driver.log 2>&1 &)"
while (( EPOCHSECONDS < end + 120 )); do
  if remote "test -f $root/dev/DONE"; then
    if fetch; then exit "$(cat "${dev}DONE")"; fi
  else
    fetch || true
  fi
  sleep 10
done
echo "Final fetch unconfirmed; results are on the host: bash gpu_a2.sh --fetch" >&2
exit 1
