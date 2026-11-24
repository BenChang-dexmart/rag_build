#!/usr/bin/env python3
"""Data-Fix-1 GPU session (--data1, 2026-11-25): the refusal check of the upload list, run by flow1s2_launch.sh on
the exact list it hands to scp (in --dry-run and --local too, so the list is proven before any host exists).

  python3 eval/flow1/upload_check.py --commit SHA --host /home/ubuntu/data1 -- FILE ...

Refused (exit 1, the reason on stderr; nothing names a question):
  - a file under /data/<name>-sealed/ (the sealed sets live there), or whose path says gate2 / gate3 / sealed
  - a .json / .jsonl member of a .tgz whose name says holdout / sealed / gate2 / gate3 / benchmark_v / dev_v5 /
    mvp_dev.jsonl, except in engine.tgz, which must be `git archive` of the commit: every member there must be a file
    the commit tracks (its few historical holdout files are tracked repository files, not sealed sets)
  - a sets file (*.json outside a .tgz) that is not [["name", "<host>/engine/eval/..."], ...]
Prints one line per file (name, bytes) and `upload check passed` at the end.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import tarfile
from pathlib import Path

SEALED_DIR = re.compile(r"^/data/[^/]+-sealed(/|$)")
NAME_RX = re.compile(r"gate2|gate3|sealed", re.I)
MEMBER_RX = re.compile(r"holdout|sealed|gate2|gate3|benchmark_v|dev_v5|mvp_dev\.jsonl", re.I)
ARCHIVES = ("flow1_job.tgz", "engine.tgz", "upd1_index.tgz")


def tracked(commit: str, repo: Path) -> set[str]:
    out = subprocess.check_output(["git", "ls-tree", "-r", "-z", "--name-only", commit], cwd=repo)  # -z: names unquoted
    return {n.decode("utf-8", "surrogateescape") for n in out.split(b"\0") if n}


def check(files: list[Path], commit: str, host: str, repo: Path) -> list[str]:
    bad = []
    names = [f.name for f in files]
    if missing := [a for a in ARCHIVES if a not in names]:
        bad.append(f"archives missing from the list: {missing}")
    for f in files:
        real = str(f.resolve())
        if SEALED_DIR.match(real) or SEALED_DIR.match(str(f)):
            bad.append(f"{f}: under a /data/*-sealed folder")
            continue
        if NAME_RX.search(real):
            bad.append(f"{f}: the path names gate2 / gate3 / sealed")
            continue
        if not f.is_file():
            bad.append(f"{f}: not a file")
            continue
        if f.suffix == ".tgz":
            with tarfile.open(f, "r:gz") as t:
                members = [m.name.removeprefix("./") for m in t.getmembers() if m.isfile()]
            if f.name == "engine.tgz":
                if extra := sorted(set(members) - tracked(commit, repo)):
                    bad.append(f"{f}: {len(extra)} members the commit does not track, e.g. {extra[:3]}")
            elif hit := [m for m in members if m.endswith((".json", ".jsonl")) and MEMBER_RX.search(m)]:
                bad.append(f"{f}: members named like a sealed or holdout set: {hit[:5]}")
        elif f.suffix == ".json":
            try:
                rows = json.loads(f.read_text("utf-8"))
                ok = isinstance(rows, list) and rows and all(
                    isinstance(r, list) and len(r) == 2 and r[1].startswith(f"{host}/engine/eval/") and ".." not in r[1]
                    for r in rows)
            except (OSError, ValueError, AttributeError):
                ok = False
            if not ok:
                bad.append(f"{f}: not a sets file pointing into {host}/engine/eval/")
        elif f.suffix != ".sha256":
            bad.append(f"{f}: not an archive, sets file or checksum list")
    return bad


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--commit", required=True)
    ap.add_argument("--host", required=True, help="the session's host root, e.g. /home/ubuntu/data1")
    ap.add_argument("--repo", type=Path, default=Path.cwd())
    ap.add_argument("files", nargs="+", type=Path)
    a = ap.parse_args()
    if bad := check(a.files, a.commit, a.host.rstrip("/"), a.repo):
        print("upload refused:\n  " + "\n  ".join(bad), file=sys.stderr)
        return 1
    for f in a.files:
        print(f"upload: {f} ({f.stat().st_size} bytes)")
    print(f"upload check passed: {len(a.files)} files, no /data/*-sealed path, no gate2 / gate3, no sealed member")
    return 0


if __name__ == "__main__":
    sys.exit(main())
