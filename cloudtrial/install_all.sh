#!/usr/bin/env bash
# Cloud-Trial-1 CT-2 (+ CT-3): install the service on a fresh Ubuntu GPU host from one pack made by cloudtrial/pack.sh.
# Run by the operator as root. Not run by any AI agent. Idempotent: a second run extracts nothing again, downloads no
# weight again, builds no venv again, and re-runs deploy/install/install.sh (which repairs, never deletes data).
#
#   sudo bash install_all.sh --pack cloudtrial-<commit>.tgz --host <name> --ip <IP> --subnet <office CIDR> \
#        [--t48-config FILE] [--web-port N] [--llm-venv DIR] [--freeze FILE] [--hf-from DIR] \
#        [--pip-extra-index-url URL] [--min-gpu-gib N] [--dry-run]
#
# Needs next to it: pack.py, fetch_models.py (this directory of the repo, or `tar xzf <pack> cloudtrial/`).
# Steps: 1 verify the pack (sha256 of every file, deny list); 2 NVIDIA driver and GPU memory (the driver is NOT installed
# here); 3 system packages; 4 extract the pack to $OPT/packs/<commit>; 5 vLLM venv (the given one, the existing one, or built
# from the frozen package list in the pack); 6 the three pinned models into the download cache (revision pinned, sha
# verified by huggingface_hub); 7 install.sh --backend t48 --enable-at-boot; 8 check that every unit is enabled.
# UNVERIFIED on a bare host until the first GPU session (docs/briefs/2026-12-09/s5_pack.result.md).
#
# Test hook: DEXRAG_IA_OPT=<dir> replaces /opt/dexmart-rag and lifts the root check (the offline tests use it with stub
# commands on PATH); unset in production.
set -euo pipefail

OPT=${DEXRAG_IA_OPT:-/opt/dexmart-rag}
HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
PACK=""; HOST=""; IP=""; SUBNET=""; CONF=""; WEBPORT=""; LLMV=""; FREEZE=""; HFFROM=""; EXTRA_IDX=""; MIN_GIB=44; DRY=0
while [[ $# -gt 0 ]]; do
  case "$1" in
    --pack) PACK="$2"; shift 2;;
    --host) HOST="$2"; shift 2;;
    --ip) IP="$2"; shift 2;;
    --subnet) SUBNET="$2"; shift 2;;
    --t48-config) CONF="$2"; shift 2;;
    --web-port) WEBPORT="$2"; shift 2;;
    --llm-venv) LLMV="$2"; shift 2;;
    --freeze) FREEZE="$2"; shift 2;;
    --hf-from) HFFROM="$2"; shift 2;;
    --pip-extra-index-url) EXTRA_IDX="$2"; shift 2;;
    --min-gpu-gib) MIN_GIB="$2"; shift 2;;
    --dry-run) DRY=1; shift;;
    *) echo "unknown argument $1" >&2; exit 2;;
  esac
done
step() { echo; echo "== $*"; }
die() { echo "REFUSED: $*" >&2; exit 1; }

[[ -n "$PACK" && -f "$PACK" ]] || die "--pack <cloudtrial-<commit>.tgz> is required"
[[ -n "$HOST" && -n "$IP" && -n "$SUBNET" ]] || die "--host, --ip and --subnet (office CIDR) are required"
[[ -z "$WEBPORT" || "$WEBPORT" =~ ^[0-9]+$ ]] || die "--web-port is a number"
[[ -z "${DEXRAG_IA_OPT:-}" && $EUID -ne 0 && $DRY -eq 0 ]] && die "run as root"
T0=$(date +%s)

step "1. verify the pack"
python3 -B "$HERE/pack.py" check "$PACK" || die "the pack fails its check; nothing was changed"
read -r COMMIT < <(python3 -B -c 'import json, sys, tarfile; print(json.load(tarfile.open(sys.argv[1]).extractfile("manifest.json"))["commit"])' "$PACK")
[[ "$COMMIT" =~ ^[0-9a-f]{40}$ ]] || die "the manifest has no commit"
STAGE=$OPT/packs/${COMMIT:0:12}
PACK_SHA=$(sha256sum "$PACK" | cut -d' ' -f1)
if [[ $DRY -eq 1 ]]; then
  cat <<PLAN
dry run (nothing is changed): pack ok, commit $COMMIT
 2. nvidia-smi: GPU memory >= $MIN_GIB GiB
 3. packages python3-venv rsync nftables ufw (apt, only the missing ones)
 4. extract to $STAGE (skipped when $STAGE.sha256 equals the pack's sha256)
 5. vLLM venv: ${LLMV:-$OPT/venv-llm if present, else built at $OPT/llm-venv-src from the frozen list in the pack}
 6. models of the t48 config into ${HFFROM:-$OPT/hf-download} (only the missing ones)
 7. $STAGE/deploy/install/install.sh --backend t48 --enable-at-boot --host $HOST --ip $IP --subnet $SUBNET
 8. check: vllm, web, worker@L3, uptime, the timers and the nft rule unit are enabled
PLAN
  exit 0
fi

step "2. NVIDIA driver and GPU memory (the driver is not installed here)"
if [[ "$MIN_GIB" -gt 0 ]]; then
  command -v nvidia-smi >/dev/null || die "nvidia-smi not found: install the NVIDIA driver first (not done by this script)"
  MIB=$(nvidia-smi --query-gpu=memory.total --format=csv,noheader,nounits | head -1 | tr -d ' ')
  [[ "$MIB" =~ ^[0-9]+$ ]] || die "nvidia-smi gave no GPU memory figure"
  (( MIB >= MIN_GIB * 1024 )) || die "GPU memory $MIB MiB is below $MIN_GIB GiB"
  echo "GPU memory $MIB MiB"
fi

step "3. system packages"
MISS=()
for p in python3-venv rsync nftables ufw; do dpkg -s "$p" >/dev/null 2>&1 || MISS+=("$p"); done
if [[ ${#MISS[@]} -gt 0 ]]; then
  DEBIAN_FRONTEND=noninteractive apt-get update -qq
  DEBIAN_FRONTEND=noninteractive apt-get install -y "${MISS[@]}"
fi

step "4. extract the pack to $STAGE"
install -d -m 0755 "$OPT" "$OPT/packs"
if [[ "$(cat "$STAGE.sha256" 2>/dev/null || true)" == "$PACK_SHA" && -s "$STAGE/deploy/.source_commit" ]]; then
  echo "already extracted"
else
  rm -rf "$STAGE" "$OPT/packs/.tmp-$$"
  mkdir "$OPT/packs/.tmp-$$"
  tar -xzf "$PACK" -C "$OPT/packs/.tmp-$$" --no-same-owner --no-same-permissions
  mv "$OPT/packs/.tmp-$$" "$STAGE"
  chmod -R a+rX,go-w "$STAGE"
  echo "$PACK_SHA" > "$STAGE.sha256"
fi
[[ "$(tr -d '\n' < "$STAGE/deploy/.source_commit")" == "$COMMIT" ]] || die "$STAGE/deploy/.source_commit is not $COMMIT"
CONF=${CONF:-$STAGE/meta/t48-config.json}
[[ -f "$CONF" ]] || die "no t48 config: pass --t48-config FILE (the pack has none)"
if [[ -n "$WEBPORT" ]]; then  # install.sh reads web_port from the config
  python3 -c 'import json, sys; c = json.load(open(sys.argv[1])); c["web_port"] = int(sys.argv[3]); json.dump(c, open(sys.argv[2], "w"), indent=1)' \
    "$CONF" "$OPT/t48-config.install.json" "$WEBPORT"
  CONF=$OPT/t48-config.install.json
fi

step "5. vLLM venv"
if [[ -z "$LLMV" ]]; then
  if [[ -x "$OPT/venv-llm/bin/python" ]]; then
    LLMV=$OPT/venv-llm
  else
    LLMV=$OPT/llm-venv-src
    if [[ ! -f "$LLMV/.complete" ]]; then
      FREEZE=${FREEZE:-$STAGE/meta/venv-llm.freeze.txt}
      [[ -s "$FREEZE" ]] || die "no vLLM venv and no frozen package list (--llm-venv DIR or --freeze FILE)"
      rm -rf "$LLMV"
      python3 -m venv "$LLMV"
      "$LLMV/bin/python" -m pip install --quiet ${EXTRA_IDX:+--extra-index-url "$EXTRA_IDX"} -r "$FREEZE"
      touch "$LLMV/.complete"
    else
      echo "venv already built"
    fi
  fi
fi
[[ -x "$LLMV/bin/python" ]] || die "$LLMV/bin/python is not executable"

step "6. pinned models (only the missing ones are downloaded)"
HFFROM=${HFFROM:-$OPT/hf-download}
install -d -m 0755 "$HFFROM"
"$LLMV/bin/python" "$HERE/fetch_models.py" --config "$CONF" --dest "$HFFROM"
# whatever the downloader said, install.sh copies these snapshots: each must hold files now
python3 -c 'import json, pathlib, sys
bad = []
for m in json.load(open(sys.argv[1]))["models"]:
    d = pathlib.Path(sys.argv[2]) / ("models--" + m["id"].replace("/", "--")) / "snapshots" / m["revision"]
    if not (d.is_dir() and any(d.iterdir())):
        bad.append(str(d))
sys.exit("missing snapshot: " + ", ".join(bad) if bad else 0)' "$CONF" "$HFFROM" || die "a pinned model snapshot is missing"

step "7. deploy/install/install.sh --backend t48 --enable-at-boot"
# a re-run: install.sh rebuilds the engine cache with one CUDA load (step 9) and its rsync --delete removes the old cache,
# so the services of an earlier install stop first (install.sh starts them again); a first run finds nothing to stop
systemctl stop dexmart-rag-worker@L3.service dexmart-rag-web.service dexmart-rag-vllm.service 2>/dev/null || true
bash "$STAGE/deploy/install/install.sh" --backend t48 --t48-config "$CONF" --llm-venv "$LLMV" --hf-from "$HFFROM" \
  --host "$HOST" --ip "$IP" --subnet "$SUBNET" --src "$STAGE" --enable-at-boot

step "8. every unit enabled at boot"
BAD=()
for u in dexmart-rag-vllm.service dexmart-rag-web.service dexmart-rag-worker@L3.service dexmart-rag-uptime.service dexmart-rag-nft.service \
         dexmart-rag-anchor.timer dexmart-rag-backup.timer dexmart-rag-daily.timer dexmart-rag-docgap-rd.timer \
         dexmart-rag-docgap-export.timer; do
  [[ "$(systemctl is-enabled "$u" 2>/dev/null || true)" == enabled ]] || BAD+=("$u")
done
[[ ${#BAD[@]} -eq 0 ]] || die "not enabled: ${BAD[*]}"
step "install_all done in $(( $(date +%s) - T0 )) s (commit ${COMMIT:0:12}); next: create the first admin, then reboot once and read /readyz"
