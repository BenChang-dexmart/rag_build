#!/usr/bin/env bash
# Restore and verify the 2997be4 DEMO engine tree on the GPU host (shared by the Prod-1 and Flow-1 jobs).
#   bash gpu_restore_2997be4.sh <pack tgz> <install dir>
#   e.g. bash gpu_restore_2997be4.sh /home/ubuntu/demo_2997be4_upload/mvp3_job_demo_2997be4.tgz /home/ubuntu/rag
# Unpacks the pack (demo_switch.py pack(): engine code, corpus_v3, index_mvp3 without the encode cache, index/,
# demo_manifest.json) into <install dir> unless an earlier run completed there; .venv-llm, .venv-gpu and any TOP-LEVEL
# name the pack does not hold are never touched. A top-level directory the pack holds (index_mvp3/, index/, eval/,
# demo/, corpus_v3/) is replaced whole: files inside it that the pack lacks are removed, the 1.8 GB encode cache
# index_mvp3/demo_m3_chunks.pt included (the engine rebuilds it at its next load on CUDA, about a minute). Then, restored or present, verifies index_mvp3/chunks.jsonl (the Fact-4 index
# proof) and every file demo_manifest.json lists. Creates no unit, starts nothing, needs no root.
# Exit 0: one line "restore 2997be4: restored|present, <n> files verified, chunks 66c766a7…". Any other outcome:
# exit 1 (2: usage) with "restore refused: <fixed reason>" on stderr. A failed or interrupted unpack leaves no
# completion mark, so the next run unpacks again.
set -euo pipefail
# the jobs run under umask 077; the tree must stay readable for the service user that installs from it (host-fix review)
umask 022
[ "$#" = 2 ] || { echo 'usage: gpu_restore_2997be4.sh <pack tgz> <install dir>' >&2; exit 2; }
TGZ=$1
DEST=$2
refuse() { echo "restore refused: $1" >&2; exit 1; }
[ -d "$DEST" ] || refuse 'the install directory does not exist'
MARK="$DEST/.restore-2997be4.done"
TMP="$DEST/.restore-2997be4.tmp"
exec 7>"$DEST/.restore-2997be4.lock"
flock -w 900 7 || refuse 'another restore holds the lock'

# verify <root>: the proven chunks and every file of the pack's manifest
verify() {
  python3 - "$1" <<'PY'
import hashlib, json, sys
from pathlib import Path
REV, CHUNKS = "2997be499f93630fe8fa299d5debad9505664e12", "66c766a754e3247299ac50f0a4b1406a10bb2c492fa1c76e0485286a0a0d7d68"
root = Path(sys.argv[1]).resolve()
def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()
def refuse(why):
    sys.exit(f"restore refused: {why}")
try:
    m = json.loads((root / "demo_manifest.json").read_text())
except (OSError, ValueError):
    refuse("demo_manifest.json missing or unreadable")
if m.get("revision") != REV:
    refuse("demo_manifest.json is not the 2997be4 pack")
if not (root / "index_mvp3/chunks.jsonl").is_file() or sha(root / "index_mvp3/chunks.jsonl") != CHUNKS:
    refuse("index_mvp3/chunks.jsonl is missing or not the proven index")
files = m.get("files") or {}
for name, digest in files.items():
    p = root / name
    if root not in p.resolve().parents or not p.is_file() or sha(p) != digest:
        refuse("a file differs from demo_manifest.json")
print(len(files))
PY
}

state=present
if [ ! -e "$MARK" ] || [ ! -e "$DEST/index_mvp3/chunks.jsonl" ]; then
  [ -s "$TGZ" ] || refuse 'the 2997be4 pack is missing or empty'
  rm -rf "$TMP"
  mkdir "$TMP"
  # regular files only, relative, no '..', never a name of the venvs or of this script's own files
  python3 - "$TGZ" <<'PY' || refuse 'the pack is unreadable or holds an unsafe member'
import sys, tarfile
from pathlib import PurePosixPath
try:
    with tarfile.open(sys.argv[1]) as t:
        for m in t:
            p = PurePosixPath(m.name)
            if not m.isfile() or p.is_absolute() or ".." in p.parts or p.parts[0].startswith((".venv", ".restore-2997be4")):
                sys.exit(1)
except (OSError, EOFError, tarfile.TarError):
    sys.exit(1)
PY
  tar xzf "$TGZ" -C "$TMP" || refuse 'unpacking the pack failed'
  verify "$TMP" >/dev/null || refuse 'the unpacked pack does not verify'
  rm -f "$MARK"
  for p in "$TMP"/* "$TMP"/.[!.]*; do
    [ -e "$p" ] || continue
    rm -rf "$DEST/${p##*/}"
    mv "$p" "$DEST/"
  done
  rmdir "$TMP"
  echo 2997be499f93630fe8fa299d5debad9505664e12 >"$MARK"
  state=restored
fi
n=$(verify "$DEST")
echo "restore 2997be4: $state, $n files verified, chunks 66c766a754e3247299ac50f0a4b1406a10bb2c492fa1c76e0485286a0a0d7d68"
