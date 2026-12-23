#!/usr/bin/env python3
"""Data-Fix-1 GPU session (--data1, 2026-11-25): the refusal check of the upload list, run by flow1s2_launch.sh on
the exact list it hands to scp (in --dry-run and --local too, so the list is proven before any host exists).

  python3 eval/flow1/upload_check.py --commit SHA --host /home/ubuntu/data1 [--sealed-ok PATH=SHA256 ...] -- FILE ...

--sealed-ok (final regression --final1, 2026-11-26): this one sealed file may travel, only at exactly this resolved path,
with exactly this sha256 (hashed, never parsed), not named gate2 / gate3; a sets file may then also point at
<host>/sealed/<its name>. Every other sealed path is refused as below.

--gate3-facts (Gate-3 acceptance --gate3, S4, 2026-12-09): this one file may travel, only at exactly this resolved path,
named facts.jsonl in a folder named gate3-sealed (never read, parsed or hashed here: its size is printed); a sets file may
then point at <host>/sealed/facts.jsonl. Gate-3's simple / advanced files and every Gate-2 path stay refused.

--gate4-facts (Gate-4 acceptance --gate4, 2026-12-16): the same for <...>/gate4-sealed/facts.jsonl (never read, parsed or
hashed here); a sets file may then point at <host>/sealed/g4_facts.jsonl (the launcher sends it under that name: Gate-3's
facts.jsonl travels beside it). Every other gate4 path is refused, and neither option takes the other gate's file.

--gate5-facts (--g5, release-fp8, 2026-12-19): the same for <...>/gate5-sealed/facts.jsonl, the only sealed file of that
session; a sets file may then point at <host>/sealed/facts.jsonl.

Refused (exit 1, the reason on stderr; nothing names a question):
  - a file under /data/<name>-sealed/ (the sealed sets live there), or whose path says gate2 / gate3 / gate4 / sealed
  - a .json / .jsonl member of a .tgz whose name says holdout / sealed / gate2 / gate3 / gate4 / benchmark_v / dev_v5 /
    mvp_dev.jsonl, except in engine.tgz, which must be `git archive` of the commit: every member there must be a file
    the commit tracks (its few historical holdout files are tracked repository files, not sealed sets)
  - a sets file (*.json outside a .tgz) that is not [["name", "<host>/engine/eval/..."], ...]
Prints one line per file (name, bytes) and `upload check passed` at the end.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
import tarfile
from pathlib import Path

SEALED_DIR = re.compile(
    r"^/data/[^/]+-sealed(?:/|$)|^(?:[\\/]{2}\?[\\/])?(?:[a-z]:)?[\\/]data[\\/][^\\/]+-sealed(?:[\\/]|$)", re.I)
NAME_RX = re.compile(r"gate2|gate3|gate4|gate5|sealed", re.I)
GATE_RX = re.compile(r"gate2|gate3|gate4|gate5", re.I)
MEMBER_RX = re.compile(r"holdout|sealed|gate2|gate3|gate4|gate5|benchmark_v|dev_v5|mvp_dev\.jsonl", re.I)
ARCHIVES = ("flow1_job.tgz", "engine.tgz", "upd1_index.tgz")


def tracked(commit: str, repo: Path) -> set[str]:
    out = subprocess.check_output(["git", "ls-tree", "-r", "-z", "--name-only", commit], cwd=repo)  # -z: names unquoted
    return {n.decode("utf-8", "surrogateescape") for n in out.split(b"\0") if n}


def check(files: list[Path], commit: str, host: str, repo: Path, sealed_ok: dict[str, str] | None = None,
          gate3_facts: str | None = None, gate4_facts: str | None = None,
          gate5_facts: str | None = None) -> list[str]:
    bad = []
    sealed_ok = sealed_ok or {}
    names = [f.name for f in files]
    targets = (f"{host}/engine/eval/",)
    targets_exact = {f"{host}/sealed/{Path(p).name}" for p in sealed_ok}
    if gate3_facts:
        g3 = Path(gate3_facts)
        if g3.name != "facts.jsonl" or g3.parent.name != "gate3-sealed" or re.search(r"gate2|gate4|gate5", gate3_facts, re.I):
            bad.append(f"{gate3_facts}: --gate3-facts is <...>/gate3-sealed/facts.jsonl only")
            gate3_facts = None
        else:
            targets_exact.add(f"{host}/sealed/facts.jsonl")
    if gate4_facts:
        g4 = Path(gate4_facts)
        if g4.name != "facts.jsonl" or g4.parent.name != "gate4-sealed" or re.search(r"gate2|gate3|gate5", gate4_facts, re.I):
            bad.append(f"{gate4_facts}: --gate4-facts is <...>/gate4-sealed/facts.jsonl only")
            gate4_facts = None
        else:
            targets_exact.add(f"{host}/sealed/g4_facts.jsonl")
    if gate5_facts:
        g5 = Path(gate5_facts)
        if g5.name != "facts.jsonl" or g5.parent.name != "gate5-sealed" or re.search(r"gate[234]", gate5_facts, re.I) \
                or sealed_ok or gate3_facts or gate4_facts:
            bad.append(f"{gate5_facts}: --gate5-facts is <...>/gate5-sealed/facts.jsonl only, with no other sealed file")
            gate5_facts = None
        else:
            targets_exact.add(f"{host}/sealed/facts.jsonl")
    if missing := [a for a in ARCHIVES if a not in names]:
        bad.append(f"archives missing from the list: {missing}")
    for f in files:
        real = str(f.resolve())
        if real in {gate3_facts, gate4_facts, gate5_facts} - {None}:
            if not f.is_file():
                bad.append(f"{f}: not a file")
            continue
        if real in sealed_ok:
            if GATE_RX.search(real) or GATE_RX.search(str(f)):
                bad.append(f"{f}: the path names gate2 / gate3 / gate4")
            elif not f.is_file():
                bad.append(f"{f}: not a file")
            elif hashlib.sha256(f.read_bytes()).hexdigest() != sealed_ok[real]:
                bad.append(f"{f}: an allowed sealed file whose sha256 is not the pinned one")
            continue
        if SEALED_DIR.match(real) or SEALED_DIR.match(str(f)):
            bad.append(f"{f}: under a /data/*-sealed folder")
            continue
        if NAME_RX.search(real):
            bad.append(f"{f}: the path names gate2 / gate3 / gate4 / sealed")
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
                    isinstance(r, list) and len(r) == 2 and ".." not in r[1]
                    and (r[1].startswith(targets) or r[1] in targets_exact) for r in rows)
            except (OSError, ValueError, AttributeError):
                ok = False
            if not ok:
                bad.append(f"{f}: not a sets file pointing into {host}/engine/eval/ (or at an allowed {host}/sealed/ file)")
        elif f.suffix != ".sha256":
            bad.append(f"{f}: not an archive, sets file or checksum list")
    return bad


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--commit", required=True)
    ap.add_argument("--host", required=True, help="the session's host root, e.g. /home/ubuntu/data1")
    ap.add_argument("--repo", type=Path, default=Path.cwd())
    ap.add_argument("--sealed-ok", action="append", default=[], metavar="PATH=SHA256")
    ap.add_argument("--gate3-facts", metavar="PATH", help="--gate3: the Gate-3 facts file allowed by its exact path")
    ap.add_argument("--gate4-facts", metavar="PATH", help="--gate4: the Gate-4 facts file allowed by its exact path")
    ap.add_argument("--gate5-facts", metavar="PATH", help="--g5: the G5 facts file allowed by its exact path")
    ap.add_argument("files", nargs="+", type=Path)
    a = ap.parse_args()
    ok = {}
    for item in a.sealed_ok:
        path, _, sha = item.rpartition("=")
        if not path or not re.fullmatch(r"[0-9a-f]{64}", sha):
            ap.error(f"--sealed-ok is PATH=SHA256: {item}")
        ok[str(Path(path).resolve())] = sha
    g3 = str(Path(a.gate3_facts).resolve()) if a.gate3_facts else None
    g4 = str(Path(a.gate4_facts).resolve()) if a.gate4_facts else None
    g5 = str(Path(a.gate5_facts).resolve()) if a.gate5_facts else None
    if bad := check(a.files, a.commit, a.host.rstrip("/"), a.repo, ok, g3, g4, g5):
        print("upload refused:\n  " + "\n  ".join(bad), file=sys.stderr)
        return 1
    for f in a.files:
        print(f"upload: {f} ({f.stat().st_size} bytes)")
    listed = {str(f.resolve()) for f in a.files}
    pinned = listed.intersection(ok)
    extra = f", {len(pinned)} allowed sealed file(s) at their pinned sha256" if pinned else ""
    extra += ", the Gate-3 facts file at its exact path" if g3 in listed else ""
    extra += ", the Gate-4 facts file at its exact path" if g4 in listed else ""
    extra += ", the G5 facts file at its exact path" if g5 in listed else ""
    print(f"upload check passed: {len(a.files)} files, no other /data/*-sealed path, no other gate2 / gate3 / gate4 path, no sealed member{extra}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
