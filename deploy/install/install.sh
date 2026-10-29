#!/usr/bin/env bash
# Deploy-1 1b preparation (MILESTONES items 2, 9, 10, 16, 21b, 26, 27, 28, 29): run ONCE by the operator as root.
# Not run by any AI agent. Idempotent: re-running checks and repairs ownership / modes, never deletes data.
#
#   sudo deploy/install/install.sh --host <LAN hostname> --ip <LAN IP> --subnet <office LAN CIDR> [--src /data/Dexmart/rag]
#
set -euo pipefail

SRC=/data/Dexmart/rag
HOST=""; IP=""; SUBNET=""
while [[ $# -gt 0 ]]; do
  case "$1" in
    --host) HOST="$2"; shift 2;;
    --ip) IP="$2"; shift 2;;
    --subnet) SUBNET="$2"; shift 2;;
    --src) SRC="$2"; shift 2;;
    *) echo "unknown argument $1" >&2; exit 2;;
  esac
done

step() { echo; echo "== $*"; }
die() { echo "REFUSED: $*" >&2; exit 1; }

[[ $EUID -eq 0 ]] || die "run as root"
[[ -n "$HOST" && -n "$IP" && -n "$SUBNET" ]] || die "--host, --ip and --subnet (office LAN CIDR, e.g. 192.168.1.0/24) are required"
[[ -f "$SRC/deploy/config.py" ]] || die "$SRC is not the rag repo"

STATE=/var/lib/dexmart-rag
HANDOFF=/var/lib/dexmart-rag-handoff
ANCHOR=/var/lib/dexmart-rag-anchor
EXPORT=/var/lib/dexmart-rag-export/ai
BACKUP=/data/backup/dexmart-rag
OPT=/opt/dexmart-rag
APP=$OPT/app
RELEASES=$OPT/releases
VENV=$OPT/venv
VENV_BASE=$OPT/venv-base
OPERATOR=ben
PY=$VENV/bin/python
asd() { runuser -u dexrag -- env $(grep -v '^#' /etc/dexmart-rag.env | xargs) "$@"; }

step "1. system users (no login shell)"
getent group dexrag >/dev/null || groupadd --system dexrag
getent group dexrag-anchor >/dev/null || groupadd --system dexrag-anchor
id dexrag >/dev/null 2>&1 || useradd --system --gid dexrag --home-dir "$STATE" --no-create-home --shell /usr/sbin/nologin dexrag
id dexrag-anchor >/dev/null 2>&1 || useradd --system --gid dexrag-anchor --home-dir "$ANCHOR" --no-create-home --shell /usr/sbin/nologin dexrag-anchor
# iGPU for the reranker (R1): group render only. Never dialout / can / sudo / plugdev (bench machine, item 9).
getent group render >/dev/null && usermod -aG render dexrag
for g in dialout can sudo plugdev adm; do
  if id -nG dexrag | tr ' ' '\n' | grep -qx "$g"; then die "dexrag is in group $g; remove it (item 9)"; fi
done
if id -nG dexrag-anchor | tr ' ' '\n' | grep -qx dexrag; then die "dexrag-anchor must not be in group dexrag"; fi
if id "$OPERATOR" >/dev/null 2>&1; then
  for g in dexrag dexrag-anchor; do
    if id -nG "$OPERATOR" | tr ' ' '\n' | grep -qx "$g"; then die "$OPERATOR (every AI agent runs as it) must not be in group $g (item 2)"; fi
  done
fi

step "2. directories and modes"
install -d -o dexrag -g dexrag -m 0700 "$STATE" "$STATE/hf-cache" "$BACKUP"
install -d -o dexrag -g dexrag-anchor -m 2750 "$HANDOFF"
install -d -o dexrag-anchor -g dexrag-anchor -m 0755 "$ANCHOR"
[[ -e "$ANCHOR/anchors.jsonl" ]] || install -o dexrag-anchor -g dexrag-anchor -m 0644 /dev/null "$ANCHOR/anchors.jsonl"
chown dexrag-anchor:dexrag-anchor "$ANCHOR/anchors.jsonl"; chmod 0644 "$ANCHOR/anchors.jsonl"
install -d -o root -g root -m 0755 /var/lib/dexmart-rag-export
install -d -o dexrag -g dexrag -m 0755 "$EXPORT"   # item 21b: the only log-derived path ben may read
install -d -o root -g root -m 0755 "$OPT"
install -d -o dexrag -g dexrag -m 0755 "$RELEASES" # dexrag builds releases; each release dir is made read-only (0555/0444)

step "3. code copy at $APP (sealed sets, reviews, PDFs, git history excluded)"
rsync -a --delete \
  --exclude '.git' --exclude 'eval/holdout*' --exclude 'reviews/' --exclude 'tech file/' --exclude 'spike/' \
  --exclude '.venv/' --exclude 'deploy/.venv/' --exclude 'gpu_job/' --exclude '__pycache__/' --exclude 'index/gpu-sealed*' \
  "$SRC/" "$APP/"
chown -R root:root "$APP"; chmod -R go-w "$APP"
# deploy/release.py reads the git commit; record it in the copy since .git is excluded
git -C "$SRC" rev-parse HEAD > "$APP/deploy/.source_commit" 2>/dev/null || true

step "4. Python environments (same layout as deploy/.venv: a base copy + a .pth + the hashed web deps)"
if [[ ! -x "$VENV_BASE/bin/python" ]]; then
  rsync -a "$SRC/.venv/" "$VENV_BASE/"       # torch CPU, sentence-transformers, transformers, openvino, tokenizers, psutil
fi
if [[ ! -x "$VENV/bin/python" ]]; then
  python3 -m venv "$VENV"
fi
SP=$("$VENV/bin/python" -c 'import sysconfig; print(sysconfig.get_paths()["purelib"])')
BSP=$(ls -d "$VENV_BASE"/lib/python3*/site-packages | head -1)
echo "$BSP" > "$SP/_rag_base.pth"
"$VENV/bin/pip" install --require-hashes -r "$APP/deploy/requirements-deploy.txt"
chown -R root:root "$VENV" "$VENV_BASE"; chmod -R go-w "$VENV" "$VENV_BASE"

step "5. pinned model snapshots for dexrag (offline cache)"
for repo in ibm-granite--granite-embedding-311m-multilingual-r2 Alibaba-NLP--gte-multilingual-reranker-base Alibaba-NLP--new-impl; do
  srcd="/home/$OPERATOR/.cache/huggingface/hub/models--$repo"
  [[ -d "$srcd" ]] || die "missing HF cache $srcd"
  rsync -aL "$srcd/" "$STATE/hf-cache/hub/models--$repo/"
done
chown -R dexrag:dexrag "$STATE/hf-cache"

step "6. environment file /etc/dexmart-rag.env"
cat > /etc/dexmart-rag.env <<EOF
DEXRAG_STATE=$STATE
DEXRAG_HANDOFF=$HANDOFF
DEXRAG_ANCHOR=$ANCHOR
DEXRAG_EXPORT=$EXPORT
DEXRAG_BACKUP=$BACKUP
DEXRAG_RELEASES=$RELEASES
DEXRAG_HF_CACHE=$STATE/hf-cache/hub
HF_HOME=$STATE/hf-cache
HF_HUB_OFFLINE=1
TRANSFORMERS_OFFLINE=1
PYTHONDONTWRITEBYTECODE=1
EOF
chmod 0644 /etc/dexmart-rag.env

step "7. TLS: local CA + server certificate for $HOST / $IP (keys 0600 under the state root)"
if [[ ! -f "$STATE/tls/server.crt" ]]; then
  (cd "$APP" && asd "$PY" -m deploy.ops tls --host "$HOST" --ip "$IP")
fi
install -m 0644 "$STATE/tls/ca.crt" "$OPT/dexmart-rag-ca.crt"   # hand this file to the pilot users (README)

step "8. firewall: 8443/tcp from $SUBNET only; dexrag outbound: loopback + replies only"
if command -v ufw >/dev/null; then
  ufw allow from "$SUBNET" to any port 8443 proto tcp
  ufw deny 8443/tcp
fi
# ufw cannot match by uid, so the outbound rule for dexrag uses nftables (item 29)
mkdir -p /etc/nftables.d
cat > /etc/nftables.d/dexmart-rag.nft <<'EOF'
table inet dexmart_rag {
  chain output {
    type filter hook output priority 0; policy accept;
    meta skuid "dexrag" oifname "lo" accept
    meta skuid "dexrag" ct state established,related accept
    meta skuid "dexrag" counter drop
  }
}
EOF
nft -f /etc/nftables.d/dexmart-rag.nft
grep -q dexmart-rag.nft /etc/nftables.conf 2>/dev/null || echo 'include "/etc/nftables.d/dexmart-rag.nft"' >> /etc/nftables.conf

step "9. tier stores, first release, current symlink"
(cd "$APP" && asd "$PY" -m deploy.tiers build)
RID=$(cd "$APP" && asd "$PY" -m deploy.release build)
(cd "$APP" && asd "$PY" -m deploy.release switch "$RID")
echo "release $RID"

step "10. systemd units and timers"
install -m 0644 "$APP"/deploy/install/*.service "$APP"/deploy/install/*.timer /etc/systemd/system/
install -m 0755 "$APP/deploy/install/dexrag-ctl" /usr/local/bin/dexrag-ctl
systemctl daemon-reload
systemctl enable --now dexmart-rag-web.service dexmart-rag-anchor.timer dexmart-rag-worker-start.timer \
  dexmart-rag-worker-stop.timer dexmart-rag-worker-kill.timer dexmart-rag-backup.timer dexmart-rag-daily.timer \
  dexmart-rag-docgap-rd.timer dexmart-rag-docgap-export.timer

step "done"
cat <<EOF
Next (operator):
  - create the first admin:  cd $APP && runuser -u dexrag -- env \$(cat /etc/dexmart-rag.env | xargs) $PY -m deploy.auth add <user> --display-name <name> --role admin
  - give $OPT/dexmart-rag-ca.crt to the pilot users (README, "給試用同仁")
  - O7: add a Claude Code deny rule for $STATE and $STATE/reports/rd (agents cannot set it themselves)
  - real-name logging stays blocked until O2 (retention) is decided
EOF
