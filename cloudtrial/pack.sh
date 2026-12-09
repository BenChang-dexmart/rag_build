#!/usr/bin/env bash
# Cloud-Trial-1 CT-1 (spec docs/briefs/2026-11-23/spec_cloudtrial1.md): one release tarball for the trial / production host.
#
#   bash cloudtrial/pack.sh <commit> --models FILE [--data-root DIR] [--out DIR] [--freeze FILE] [--t48-config FILE] [--proof FILE]...
#   bash cloudtrial/pack.sh --check <cloudtrial-<commit>.tgz>
#
# Build: code from `git archive <commit>` (committed files only), the index files of release.T48_DATA from --data-root,
# meta/ (models, optional frozen vLLM package list, t48 config, proof files), manifest.json with every file's sha256.
# --models: a t48 config, or the JSON of deploy.release.engine_models(<model_name>) written as {role: [id, revision]} on a
# machine that can import the engine (this script never imports it). Check: recomputes every sha, the deny list
# (sealed sets, reviews/, PDFs, eval question files, secrets) and the whitelist; exit 0 only when all hold.
set -euo pipefail
HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
if [[ "${1:-}" == "--check" ]]; then
  [[ $# -eq 2 ]] || { echo "usage: pack.sh --check <tgz>" >&2; exit 2; }
  exec python3 -B "$HERE/pack.py" check "$2"
fi
[[ $# -ge 1 && "${1:0:1}" != "-" ]] || { sed -n '2,12p' "$0" >&2; exit 2; }
exec python3 -B "$HERE/pack.py" build "$@"
