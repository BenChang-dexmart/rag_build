#!/bin/bash
# Cloud-Trial-1 CT-6' (Fable 11-23): one local account per person from the roster CSV.
#
#   bash make_accounts.sh <roster.csv> [out.txt]
#
# Roster: UTF-8 CSV, header `username,display_name,role` (role empty -> staff; staff|curator|rd|admin); level L3.
# Each row: a random password (openssl rand), `python -m deploy.auth add` with the password on stdin (never on argv).
# Rows that succeed go to out.txt (default accounts-<date>.txt, mode 0600: `username,password`) for the operator to hand
# out. A row that fails (an existing username: "user exists", bad role) is reported and skipped; the others go on.
# Exit 0 when every row succeeded, 1 otherwise. Run as the service user with the service environment, e.g.
#   sudo -u dexrag env $(xargs < /etc/dexmart-rag.env) PY=/opt/dexmart-rag/venv/bin/python APP=/opt/dexmart-rag/app \
#     bash make_accounts.sh roster.csv
set -uo pipefail
umask 077
ROSTER=${1:?usage: make_accounts.sh <roster.csv> [out.txt]}
OUT=${2:-accounts-$(date +%Y%m%d-%H%M%S).txt}
PY=${PY:-/opt/dexmart-rag/venv/bin/python}
APP=${APP:-/opt/dexmart-rag/app}
[[ -r "$ROSTER" ]] || { echo "roster not readable: $ROSTER" >&2; exit 2; }
[[ -e "$OUT" ]] && { echo "refusing to overwrite $OUT" >&2; exit 2; }
: > "$OUT" && chmod 600 "$OUT" || { echo "cannot write $OUT; no account created" >&2; exit 2; }
ok=0; bad=0; line=0
# the header line is skipped; CR (a CSV saved on Windows) and surrounding spaces are stripped
while IFS=, read -r user name role _rest || [[ -n "$user" ]]; do
  line=$((line + 1))
  [[ $line -eq 1 ]] && continue
  user=$(printf '%s' "$user" | tr -d '\r' | xargs); name=$(printf '%s' "$name" | tr -d '\r' | sed 's/^ *//;s/ *$//')
  role=$(printf '%s' "${role:-}" | tr -d '\r' | xargs); role=${role:-staff}
  [[ -z "$user" ]] && continue
  pw=$(openssl rand -hex 12)
  if err=$(cd "$APP" && printf '%s\n' "$pw" | "$PY" -m deploy.auth add "$user" --display-name "${name:-$user}" --role "$role" --level L3 2>&1 >/dev/null); then
    if printf '%s,%s\n' "$user" "$pw" >> "$OUT"; then
      ok=$((ok + 1))
    else  # the account exists but its password was not saved: reset it with deploy.auth set-password
      echo "row $line ($user): created, but the password could not be written to $OUT" >&2
      bad=$((bad + 1))
    fi
  else
    echo "row $line ($user): failed: $(printf '%s' "$err" | tail -n 1)" >&2
    bad=$((bad + 1))
  fi
done < "$ROSTER"
echo "accounts created: $ok, failed: $bad; passwords in $OUT (0600)"
[[ $bad -eq 0 ]]
