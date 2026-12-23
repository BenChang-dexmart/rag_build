#!/usr/bin/env bash
# The A2 small test (eval/a2/README.md): stored evidence of 270 questions read with DEXRAG_CASES off and on, no
# retrieval. Made from gpu_value.sh and stops the host the same way: the job shuts it down after its results are fetched
# (or 150 s later: they stay on its disk), a timer on the host does so when the job or the tunnel is lost, and the
# launcher does so when it fails before the job runs. Whoever starts it brings the host up first (gpu_up.sh).
#   bash gpu_a2.sh [--dry-run] [cap minutes 10-180, 90]      refused when it would end after 21:55 Taiwan time
#   bash gpu_a2.sh --fetch        the results of a run whose launcher was lost; stops the host when that run has ended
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
stop_host() { remote "sudo shutdown -h now || sudo poweroff" || echo "SSH shutdown failed: check that the host stops, it is billed" >&2; }
# Exit 3 when a run started since the host booted has not ended; one cut short by a power-off is not going.
idle="test ! -d $root || test -f $root/dev/DONE || ! cat /proc/sys/kernel/random/boot_id | cmp -s - $root/BOOT || exit 3"
going() { echo "a run is still going in $root: it stops the host itself, nothing is touched" >&2; }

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
  sha256sum -c inputs.sha256
  tar xzf engine.tgz
  tar xzf data.tgz
  sha256sum -c index.sha256
  cp commit inputs.sha256 index.sha256 rows.jsonl dev/
  if systemctl cat dexmart-demo >/dev/null 2>&1; then timeout 120 sudo systemctl stop dexmart-demo; fi
  export DEXRAG_MVP=3 DEXRAG_ROUTE=rule DEXRAG_TWIN=0
  export VLLM_NO_USAGE_STATS=1 DO_NOT_TRACK=1 HF_HUB_DISABLE_TELEMETRY=1 HF_HUB_OFFLINE=1
  export VLLM_USE_FLASHINFER_SAMPLER=0 PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
  unset DEXRAG_CASES DEXRAG_REASON DEXRAG_REASON_THINK DEXRAG_GRAPH DEXRAG_GRAPH2 DEXRAG_GRAPH2_FACT
  # The run ends 3 minutes before the timer, so its results can be fetched first.
  timeout -k 20 "$(( $2 - 180 - EPOCHSECONDS ))" /home/ubuntu/rag/.venv-llm/bin/python -m eval.a2.run host "$(( $2 - 240 ))"
  exit
fi
if [[ ${1:-} == --fetch ]]; then
  mkdir -p "${dev}logs"
  remote "$idle" || {
    rc=$?
    if (( rc == 3 )); then fetch || true; going; fi
    exit "$rc"
  }
  trap stop_host EXIT
  fetch
  [[ -e ${dev}DONE ]] || { echo "that run was cut short; what it wrote is in $dev" >&2; exit 1; }
  exit "$(cat "${dev}DONE")"
fi

dry=0
if [[ ${1:-} == --dry-run ]]; then dry=1; shift; fi
tmp=
stop=0
trap '[[ -z $tmp ]] || rm -rf "$tmp"; (( ! stop )) || stop_host' EXIT
if (( ! dry )); then
  stop=1
  remote "$idle" || {
    rc=$?
    if (( rc == 3 )); then stop=0; going; fi
    exit "$rc"
  }
fi
cap=${1:-90}
[[ $# -le 1 && $cap =~ ^[1-9][0-9]{1,2}$ && $cap -le 180 ]] || { echo "cap: 10 to 180 minutes" >&2; exit 2; }
# The host is switched off every day at 22:00 Taiwan time: a run has to end by 21:55, or its results are cut off.
in_time() {
  local h m s left
  IFS=: read -r h m s <<<"$(TZ=Asia/Taipei date +%T)"
  left=$(( (22*3600 - (10#$h*3600 + 10#$m*60 + 10#$s) + 86399) % 86400 + 1 - 300 ))  # to the next 22:00, less 5 minutes
  (( cap*60 <= left )) || { echo "a run of $cap minutes from $h:$m would end after 21:55 Taiwan time" >&2; exit 2; }
}
(( dry )) || in_time
[[ -z "$(git status --porcelain --untracked-files=no)" ]] || { echo "uncommitted changes" >&2; exit 2; }
(( dry )) || [[ ! -e ${dev}DONE ]] || { echo "results exist in $dev, move them away first" >&2; exit 2; }

tmp=$(mktemp -d)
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

in_time  # again: packing took a while
end=$((EPOCHSECONDS + cap*60))
# An ended run on the host is kept under its last time; one still going is never touched.
# The timer survives loss of the tunnel or launcher, including during upload.
remote "umask 077; $idle; if test -d $root; then mv -T $root $root-\$(date -r $root/dev +%Y%m%dT%H%M%S) || exit 2; fi; mkdir -p $root/dev $root/logs && cat /proc/sys/kernel/random/boot_id >$root/BOOT || exit 2; sudo systemd-run --timer-property=AccuracySec=1s --on-active=$((end-EPOCHSECONDS))s /usr/sbin/shutdown -h now" || {
  rc=$?
  if (( rc == 3 )); then stop=0; going; fi
  exit "$rc"
}
( cd "$tmp" && tar cf - . ) | remote "cd $root && tar xf -"
mkdir -p "${dev}logs"
remote "cd $root && (setsid nohup bash gpu_a2.sh --host $end </dev/null >logs/driver.log 2>&1 &)"
stop=0  # from here the job and the timer stop the host
while (( EPOCHSECONDS < end )); do
  if remote "test -f $root/dev/DONE"; then
    if fetch; then
      remote "touch $root/FETCHED"
      echo "results in $dev; the host is shutting down: check that it reaches the state stopped"
      exit "$(cat "${dev}DONE")"
    fi
  else
    fetch || true
  fi
  sleep 10
done
echo "Final fetch unconfirmed; the host stops itself and keeps the results: bash gpu_up.sh, then bash gpu_a2.sh --fetch" >&2
exit 1
