#!/usr/bin/env bash
# Deploy-1 1b preparation (MILESTONES items 2, 9, 10, 16, 21b, 26, 27, 28, 29): run ONCE by the operator as root.
# Not run by any AI agent. Idempotent: re-running checks and repairs ownership / modes, never deletes data.
#
#   sudo deploy/install/install.sh --host <LAN hostname> --ip <LAN IP> --subnet <office LAN CIDR> [--src /data/Dexmart/rag]
#
# Prod-1 item 9, backend t48 (the GPU host; the search path above is unchanged):
#   sudo deploy/install/install.sh --backend t48 --t48-config FILE --llm-venv DIR --hf-from HUB \
#        --host <name> --ip <IP> --subnet <CIDR> --src <clean checkout, or a pack with deploy/.source_commit> [--dry-run]
#
# --enable-at-boot (CT-3, either backend): `systemctl enable` the services and timers so that they come back after a reboot
# (default on t48: started, not enabled; the search backend enables its units either way). cloudtrial/install_all.sh passes it.
#
# Cases by mail (t48, DEXRAG_HUMAN_MAIL): when /etc/dexmart-rag/mail.json is there, the sender is installed too, with an account
# of its own (dexrag-mail). Its secret_file is /etc/dexmart-rag/mail.secret. Without the file nothing of it is installed.
#
set -euo pipefail

SRC=/data/Dexmart/rag
HOST=""; IP=""; SUBNET=""; BACKEND=search; T48_CONFIG=""; LLM_VENV=""; HF_FROM=""; DRY=0; BOOT=0
while [[ $# -gt 0 ]]; do
  case "$1" in
    --host) HOST="$2"; shift 2;;
    --ip) IP="$2"; shift 2;;
    --subnet) SUBNET="$2"; shift 2;;
    --src) SRC="$2"; shift 2;;
    --backend) BACKEND="$2"; shift 2;;
    --t48-config) T48_CONFIG="$2"; shift 2;;
    --llm-venv) LLM_VENV="$2"; shift 2;;
    --hf-from) HF_FROM="$2"; shift 2;;
    --enable-at-boot) BOOT=1; shift;;
    --dry-run) DRY=1; shift;;
    *) echo "unknown argument $1" >&2; exit 2;;
  esac
done

MAIL_CONFIG=/etc/dexmart-rag/mail.json; MAIL_SECRET=/etc/dexmart-rag/mail.secret; OUTBOX=/var/lib/dexmart-rag-outbox
MAIL=0; if [[ "$BACKEND" == t48 && -e "$MAIL_CONFIG" ]]; then MAIL=1; fi

step() { echo; echo "== $*"; }
die() { echo "REFUSED: $*" >&2; exit 1; }
[[ "$BACKEND" == search || "$BACKEND" == t48 ]] || die "--backend is search or t48"
if [[ "$BACKEND" == t48 ]]; then
  [[ -f "$T48_CONFIG" && -x "$LLM_VENV/bin/python" && -d "$HF_FROM" ]] || die "t48 needs --t48-config FILE, --llm-venv DIR, --hf-from DIR"
fi
# the web port: 8443 (search); on t48 the config's web_port when it has one (Prod-1 host fix 5: 8443 is the GPU host's
# remote desktop). An assignment: a config python cannot read stops here.
PORT=8443
if [[ "$BACKEND" == t48 ]]; then
  PORT=$(python3 -c 'import json, sys; print(int(json.load(open(sys.argv[1])).get("web_port", 8443)))' "$T48_CONFIG")
fi
if [[ $DRY -eq 1 ]]; then
  if [[ "$BACKEND" == t48 ]]; then
    cat <<PLAN
dry run, backend t48, source $SRC (nothing is changed)
 1. users dexrag / dexrag-anchor (no login shell); no render group
 2. state, handoff, anchor, export, backup, releases directories; /var/lib/dexmart-rag/vllm
 3. refuse a dirty tree under deploy.release.T48_CODE (git checkout) or a copy without deploy/.source_commit; rsync to /opt/dexmart-rag/app
 4. copy $LLM_VENV to /opt/dexmart-rag/venv-llm (and its interpreter when it lives under /home); web venv on it; pip freeze -> /opt/dexmart-rag/venv-llm.freeze.txt
 5. model snapshots named in $T48_CONFIG, from $HF_FROM -> /var/lib/dexmart-rag/hf-cache/hub (snapshots/<revision> only)
 6. /etc/dexmart-rag.env (+ HF_HUB_CACHE); /etc/dexmart-rag-vllm.env from llm_model + vllm_args; /opt/dexmart-rag/t48-config.json
 7. TLS for $HOST / $IP
 8. firewall: $PORT from $SUBNET; nftables: dexrag outbound loopback only (web port $PORT: DEXRAG_PORT)
 9. warm load of the engine as dexrag (writes index_mvp3/demo_m3_chunks.pt), then release build --backend t48 + switch
10. units: web, vLLM, t48 worker, uptime, anchor / backup / daily / docgap timers; started; $([[ $BOOT -eq 1 ]] && echo "enabled at boot (--enable-at-boot)" || echo "not enabled at boot (pass --enable-at-boot)")
PLAN
    if [[ $MAIL -eq 1 ]]; then
      echo "11. $MAIL_CONFIG is there: user dexrag-mail, $OUTBOX, outbound rule for the mail server only, dexmart-rag-mail.service"
    fi
  else
    echo "dry run, backend search, source $SRC: steps 1-10 as written below (nothing is changed)"
  fi
  exit 0
fi

if [[ "$BACKEND" == t48 ]]; then  # review fix 2 (Prod-1 step b): uncommitted engine code never reaches the
  # service copy (step 3); checked first, it needs no root
  if [[ -e "$SRC/.git" ]]; then
    mapfile -t CODE < <(cd "$SRC" && python3 -B -c 'from deploy.release import T48_CODE; print("\n".join(T48_CODE))')
    [[ ${#CODE[@]} -gt 0 ]] || die "cannot read deploy.release.T48_CODE from $SRC"
    # an assignment keeps git's exit status (inside [[ ]] a failed git read as clean); safe.directory: root, ben's tree
    dirty=$(git -c safe.directory="$SRC" -C "$SRC" status --porcelain -- "${CODE[@]}") || die "git status failed in $SRC"
    [[ -z "$dirty" ]] || die "uncommitted changes under deploy.release.T48_CODE in $SRC"
  else
    [[ -s "$SRC/deploy/.source_commit" ]] || die "$SRC has no .git and no deploy/.source_commit (pack it from a commit)"
  fi
fi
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
# t48: no iGPU, no render group (Prod-1 item 9)
if [[ "$BACKEND" == search ]] && getent group render >/dev/null; then usermod -aG render dexrag; fi
for g in dialout can sudo plugdev adm; do
  if id -nG dexrag | tr ' ' '\n' | grep -qx "$g"; then die "dexrag is in group $g; remove it (item 9)"; fi
done
if id -nG dexrag-anchor | tr ' ' '\n' | grep -qx dexrag; then die "dexrag-anchor must not be in group dexrag"; fi
if id "$OPERATOR" >/dev/null 2>&1; then
  for g in dexrag dexrag-anchor; do
    if id -nG "$OPERATOR" | tr ' ' '\n' | grep -qx "$g"; then die "$OPERATOR (every AI agent runs as it) must not be in group $g (item 2)"; fi
  done
fi

# mail-user begin
if [[ $MAIL -eq 1 ]]; then
  getent group dexrag-mail >/dev/null || groupadd --system dexrag-mail
  id dexrag-mail >/dev/null 2>&1 || useradd --system --gid dexrag-mail --home-dir "$OUTBOX" --no-create-home --shell /usr/sbin/nologin dexrag-mail
  usermod -aG dexrag-mail dexrag  # the web process puts the cases there and reads what became of them
  if id -nG dexrag-mail | tr ' ' '\n' | grep -qxE 'dexrag|dexrag-anchor|dialout|can|sudo|plugdev|adm'; then die "dexrag-mail must be in no other group"; fi
  if id "$OPERATOR" >/dev/null 2>&1 && id -nG "$OPERATOR" | tr ' ' '\n' | grep -qx dexrag-mail; then die "$OPERATOR must not be in group dexrag-mail"; fi
fi
# mail-user end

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
if [[ "$BACKEND" == t48 ]]; then install -d -o dexrag -g dexrag -m 0700 /var/lib/dexmart-rag/vllm /var/lib/dexmart-rag/vllm/cache; fi
# mail-files begin
if [[ $MAIL -eq 1 ]]; then
  install -d -o dexrag -g dexrag-mail -m 2770 "$OUTBOX" "$OUTBOX/results"
  if [[ -d "$STATE/outbox" && ! -L "$STATE/outbox" ]]; then rmdir "$STATE/outbox/results" "$STATE/outbox" || die "$STATE/outbox holds cases; move them to $OUTBOX"; fi
  ln -sfn "$OUTBOX" "$STATE/outbox"
  chmod 0755 "$(dirname "$MAIL_CONFIG")"; chown root:dexrag-mail "$MAIL_CONFIG"; chmod 0640 "$MAIL_CONFIG"
  if [[ -e "$MAIL_SECRET" ]]; then chown dexrag-mail:dexrag-mail "$MAIL_SECRET"; chmod 0600 "$MAIL_SECRET"; fi
fi
# mail-files end

step "3. code copy at $APP (sealed sets, reviews, PDFs, git history excluded)"
rsync -a --delete \
  --exclude '.git' --exclude 'eval/holdout*' --exclude 'reviews/' --exclude 'tech file/' --exclude 'spike/' \
  --exclude '.venv/' --exclude 'deploy/.venv/' --exclude 'gpu_job/' --exclude '__pycache__/' --exclude 'index/gpu-sealed*' \
  "$SRC/" "$APP/"
# a+rX: the pack and the staged index may arrive 700/600 (the GPU job runs under umask 077) and the services read
# $APP as dexrag and dexrag-anchor (host-fix review)
chown -R root:root "$APP"; chmod -R a+rX,go-w "$APP"
# deploy/release.py reads the git commit and .git is not copied: write it from a real checkout only (a failed git
# stops here, set -e); a pack keeps the deploy/.source_commit it came with; none or an empty one refuses (step c fix 1)
# source-commit begin
if [[ -e "$SRC/.git" ]]; then
  commit=$(git -c safe.directory="$SRC" -C "$SRC" rev-parse HEAD)
  echo "$commit" > "$APP/deploy/.source_commit"
fi
[[ -s "$APP/deploy/.source_commit" ]] || die "no commit in $APP/deploy/.source_commit"
# source-commit end

step "4. Python environments (same layout as deploy/.venv: a base copy + a .pth + the hashed web deps)"
if [[ "$BACKEND" == t48 ]]; then
  # The worker and vLLM run in a copy of the DEMO's vLLM venv (CUDA torch). The web process gets its own venv whose
  # .pth points at that copy (fastapi, uvicorn, jinja2 come with vLLM; the web imports no torch). requirements-deploy.txt
  # holds cp314 wheel hashes of the office machine, so instead the copy's exact package set is frozen and pinned.
  if [[ ! -x /opt/dexmart-rag/venv-llm/bin/python ]]; then
    PYBASE=$("$LLM_VENV/bin/python" -c 'import sys; print(sys.base_prefix)')
    rsync -a "$LLM_VENV/" /opt/dexmart-rag/venv-llm/
    if [[ "$PYBASE" == /home/* ]]; then  # an interpreter under /home is hidden by ProtectHome=yes: copy it as well
      rsync -a "$PYBASE/" /opt/dexmart-rag/python/
      sed -i "s#^home = .*#home = /opt/dexmart-rag/python/bin#" /opt/dexmart-rag/venv-llm/pyvenv.cfg
      for f in /opt/dexmart-rag/venv-llm/bin/python*; do
        if [[ -L "$f" ]]; then ln -sfn "/opt/dexmart-rag/python/bin/$(basename "$(readlink "$f")")" "$f"; fi
      done
    fi
  fi
  # Host as found 2026-11-11: the system python has no ensurepip (no python3-venv) and the vLLM venv was made by uv,
  # so it has no pip. The web venv needs no pip (its packages come through the .pth); the package list is read from
  # the installed metadata.
  [[ -x /opt/dexmart-rag/venv/bin/python ]] || /opt/dexmart-rag/venv-llm/bin/python -m venv --without-pip /opt/dexmart-rag/venv
  SP=$(/opt/dexmart-rag/venv/bin/python -c 'import sysconfig; print(sysconfig.get_paths()["purelib"])')
  /opt/dexmart-rag/venv-llm/bin/python -c 'import sysconfig; print(sysconfig.get_paths()["purelib"])' > "$SP/_rag_base.pth"
  /opt/dexmart-rag/venv-llm/bin/python -c 'import importlib.metadata as m
names = sorted({f"{d.name}=={d.version}" for d in m.distributions()}, key=str.lower)
assert len(names) > 50, "the vLLM venv lists too few packages"
print("\n".join(names))' > /opt/dexmart-rag/venv-llm.freeze.txt
  /opt/dexmart-rag/venv/bin/python -c 'import fastapi, uvicorn, jinja2' || die "the web venv cannot import fastapi / uvicorn / jinja2"
  chown -R root:root /opt/dexmart-rag/venv-llm /opt/dexmart-rag/venv; chmod -R go-w /opt/dexmart-rag/venv-llm /opt/dexmart-rag/venv
  chmod 0644 /opt/dexmart-rag/venv-llm.freeze.txt
elif [[ ! -x "$VENV_BASE/bin/python" ]]; then
  rsync -a "$SRC/.venv/" "$VENV_BASE/"       # torch CPU, sentence-transformers, transformers, openvino, tokenizers, psutil
fi
if [[ "$BACKEND" == search ]]; then
if [[ ! -x "$VENV/bin/python" ]]; then
  python3 -m venv "$VENV"
fi
SP=$("$VENV/bin/python" -c 'import sysconfig; print(sysconfig.get_paths()["purelib"])')
BSP=$(ls -d "$VENV_BASE"/lib/python3*/site-packages | head -1)
echo "$BSP" > "$SP/_rag_base.pth"
"$VENV/bin/pip" install --require-hashes -r "$APP/deploy/requirements-deploy.txt"
chown -R root:root "$VENV" "$VENV_BASE"; chmod -R go-w "$VENV" "$VENV_BASE"
fi

step "5. pinned model snapshots for dexrag (offline cache)"
if [[ "$BACKEND" == t48 ]]; then  # only snapshots/<revision>/, dereferenced (no copy of the blob store)
  # an assignment, not < <(…): a config python cannot read stops here instead of copying no model (step c fix 1 sweep)
  SNAPS=$(python3 -c 'import json, sys; [print("models--" + m["id"].replace("/", "--"), m["revision"]) for m in json.load(open(sys.argv[1]))["models"]]' "$T48_CONFIG")
  [[ $(wc -l <<<"$SNAPS") -eq 3 ]] || die "$T48_CONFIG does not name the three models"
  while read -r d rev; do
    install -d -o dexrag -g dexrag -m 0700 "$STATE/hf-cache/hub" "$STATE/hf-cache/hub/$d" "$STATE/hf-cache/hub/$d/snapshots"
    rsync -aL "$HF_FROM/$d/snapshots/$rev/" "$STATE/hf-cache/hub/$d/snapshots/$rev/"
  done <<<"$SNAPS"
  chown -R dexrag:dexrag "$STATE/hf-cache"
fi
for repo in ibm-granite--granite-embedding-311m-multilingual-r2 Alibaba-NLP--gte-multilingual-reranker-base Alibaba-NLP--new-impl; do
  [[ "$BACKEND" == search ]] || break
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
if [[ "$BACKEND" == t48 ]]; then
  echo "HF_HUB_CACHE=$STATE/hf-cache/hub" >> /etc/dexmart-rag.env
  echo "DEXRAG_PORT=$PORT" >> /etc/dexmart-rag.env
  # the vLLM unit's model id and launch arguments, from the t48 config that the release pins (vllm_args)
  python3 -c 'import json, sys; c = json.load(open(sys.argv[1])); print("VLLM_MODEL=" + c["llm_model"]); print("VLLM_ARGS=" + " ".join((k + " " + str(v)).strip() for k, v in c["vllm_args"].items()))' "$T48_CONFIG" > /etc/dexmart-rag-vllm.env
  chmod 0644 /etc/dexmart-rag-vllm.env
  install -m 0644 "$T48_CONFIG" /opt/dexmart-rag/t48-config.json
fi
chmod 0644 /etc/dexmart-rag.env

step "7. TLS: local CA + server certificate for $HOST / $IP (keys 0600 under the state root)"
if [[ ! -f "$STATE/tls/server.crt" ]]; then
  (cd "$APP" && asd "$PY" -m deploy.ops tls --host "$HOST" --ip "$IP")
fi
install -m 0644 "$STATE/tls/ca.crt" "$OPT/dexmart-rag-ca.crt"   # hand this file to the pilot users (README)

step "8. firewall: $PORT/tcp from $SUBNET only; dexrag outbound: loopback + replies only"
if command -v ufw >/dev/null; then
  ufw allow from "$SUBNET" to any port "$PORT" proto tcp
  ufw deny "$PORT/tcp"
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
# mail-nft begin
if [[ $MAIL -eq 1 ]]; then  # the sender: this machine, and the port of the mail server unless that is this machine
  read -r MAIL_HOST MAIL_PORT < <(python3 -c 'import json, sys; m = json.load(open(sys.argv[1]))["mail"]; print(m["host"], int(m["port"]))' "$MAIL_CONFIG")
  [[ -n "${MAIL_PORT:-}" ]] || die "cannot read host and port from $MAIL_CONFIG"
  {
    sed '/^  }$/,$d' /etc/nftables.d/dexmart-rag.nft
    echo '    meta skuid "dexrag-mail" oifname "lo" accept'
    if [[ "$MAIL_HOST" != 127.0.0.1 ]]; then echo "    meta skuid \"dexrag-mail\" tcp dport $MAIL_PORT accept"; fi
    printf '    meta skuid "dexrag-mail" counter drop\n  }\n}\n'
  } > /etc/nftables.d/dexmart-rag.nft.new
  mv /etc/nftables.d/dexmart-rag.nft.new /etc/nftables.d/dexmart-rag.nft
  # the whole table in one step: the rules of an earlier configuration must not stay in front of these
  { echo 'add table inet dexmart_rag'; echo 'delete table inet dexmart_rag'; cat /etc/nftables.d/dexmart-rag.nft; } | nft -f -
else
  nft -f /etc/nftables.d/dexmart-rag.nft
fi
# mail-nft end
grep -q dexmart-rag.nft /etc/nftables.conf 2>/dev/null || echo 'include "/etc/nftables.d/dexmart-rag.nft"' >> /etc/nftables.conf
# the rule is loaded at boot by dexmart-rag-nft.service (step 10, --enable-at-boot): enabling the host's nftables.service
# instead would run its `flush ruleset` in no fixed order against ufw's rules

if [[ "$BACKEND" == t48 ]]; then
step "9. warm load (the engine writes its encode cache), then the t48 release, current symlink"
# Under ProtectSystem=strict the worker cannot write $APP, so the engine's encode cache (index_mvp3/demo_m3_chunks.pt) is
# written here by one engine load, before vLLM holds the GPU; the release built next pins it (review fix 3).
CACHE="$APP/index_mvp3/demo_m3_chunks.pt"
before=$(sha256sum "$CACHE" 2>/dev/null | cut -d' ' -f1 || true)
chown -R dexrag:dexrag "$APP/index_mvp3"
(cd "$APP" && asd /opt/dexmart-rag/venv-llm/bin/python -c 'from deploy.config import T48, apply_env; apply_env(T48["env"]); from demo.server import DemoEngine; DemoEngine(device="cuda")')
chown -R root:root "$APP/index_mvp3"; chmod -R a+rX,go-w "$APP/index_mvp3"
after=$(sha256sum "$CACHE" | cut -d' ' -f1)
echo "cache before=${before:-absent} after=$after"
RID=$(cd "$APP" && asd /opt/dexmart-rag/venv/bin/python -m deploy.release build --backend t48 --t48-config /opt/dexmart-rag/t48-config.json)
(cd "$APP" && asd /opt/dexmart-rag/venv/bin/python -m deploy.release switch "$RID")
echo "release $RID"
else
step "9. tier stores, first release, current symlink"
(cd "$APP" && asd "$PY" -m deploy.tiers build)
RID=$(cd "$APP" && asd "$PY" -m deploy.release build)
(cd "$APP" && asd "$PY" -m deploy.release switch "$RID")
echo "release $RID"
fi

step "10. systemd units and timers"
if [[ "$BACKEND" == t48 ]]; then
  # No worker start / stop / kill timers (no service window); the t48 worker unit replaces the search one; vLLM added.
  # Started, not enabled unless --enable-at-boot (CT-3): the GPU host may be a shared workstation.
  for f in "$APP"/deploy/install/*.service "$APP"/deploy/install/*.timer; do
    case "$(basename "$f")" in dexmart-rag-worker-*) continue;; esac
    install -m 0644 "$f" /etc/systemd/system/
  done
  install -m 0644 "$APP"/deploy/install/t48/*.service /etc/systemd/system/
  install -m 0755 "$APP/deploy/install/dexrag-ctl" /usr/local/bin/dexrag-ctl
  systemctl daemon-reload
  T48_UNITS=(dexmart-rag-nft.service dexmart-rag-vllm.service dexmart-rag-web.service dexmart-rag-worker@L3.service dexmart-rag-anchor.timer
    dexmart-rag-backup.timer dexmart-rag-daily.timer dexmart-rag-docgap-rd.timer dexmart-rag-docgap-export.timer)
  if [[ $BOOT -eq 1 ]]; then  # CT-3: the uptime unit writes the boot / shutdown lines the trial report reads
    systemctl enable --now "${T48_UNITS[@]}" dexmart-rag-uptime.service
  else
    systemctl start "${T48_UNITS[@]}"
  fi
  # mail-unit begin
  if [[ $MAIL -eq 1 ]]; then
    (cd "$APP" && runuser -u dexrag-mail -- env PYTHONDONTWRITEBYTECODE=1 "$PY" -m deploy.mail --config "$MAIL_CONFIG" --check) || die "the mail sender does not accept $MAIL_CONFIG"
    install -m 0644 "$APP/deploy/install/mail/dexmart-rag-mail.service" /etc/systemd/system/
    systemctl daemon-reload
    if [[ $BOOT -eq 1 ]]; then systemctl enable dexmart-rag-mail.service; fi
    systemctl restart dexmart-rag-mail.service
  fi
  # mail-unit end
  step "done (t48)"
  exit 0
fi
install -m 0644 "$APP"/deploy/install/*.service "$APP"/deploy/install/*.timer /etc/systemd/system/
install -m 0755 "$APP/deploy/install/dexrag-ctl" /usr/local/bin/dexrag-ctl
systemctl daemon-reload
systemctl enable --now dexmart-rag-web.service dexmart-rag-anchor.timer dexmart-rag-worker-start.timer \
  dexmart-rag-worker-stop.timer dexmart-rag-worker-kill.timer dexmart-rag-backup.timer dexmart-rag-daily.timer \
  dexmart-rag-docgap-rd.timer dexmart-rag-docgap-export.timer
if [[ $BOOT -eq 1 ]]; then systemctl enable --now dexmart-rag-nft.service dexmart-rag-uptime.service; fi

step "done"
cat <<EOF
Next (operator):
  - create the first admin:  cd $APP && runuser -u dexrag -- env \$(cat /etc/dexmart-rag.env | xargs) $PY -m deploy.auth add <user> --display-name <name> --role admin
  - give $OPT/dexmart-rag-ca.crt to the pilot users (README, "給試用同仁")
  - O7: add a Claude Code deny rule for $STATE and $STATE/reports/rd (agents cannot set it themselves)
  - real-name logging stays blocked until O2 (retention) is decided
EOF
