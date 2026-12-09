#!/usr/bin/env python3
"""Cloud-Trial-1 CT-2 step 4: put the pinned model snapshots of a t48 config into a Hugging Face hub cache directory.

  python fetch_models.py --config t48-config.json --dest DIR

Run with the vLLM venv's python (it has huggingface_hub). For every entry of config["models"]: when
DIR/models--<org>--<name>/snapshots/<revision>/ holds files and the marker snapshots/<revision>.complete exists
(written only after a finished download), nothing is downloaded (idempotent, no second download of the weights);
otherwise `snapshot_download(id, revision=<revision>)` fetches exactly that revision (an interrupted earlier download
is resumed: huggingface_hub skips the files it already finished) and verifies the LFS sha256 of every file it writes. A snapshot that is empty afterwards is an error.
Prints one line per role: `<role> present|downloaded <path>`.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def snapshot_dir(dest: Path, repo: str, revision: str) -> Path:
    return dest / ("models--" + repo.replace("/", "--")) / "snapshots" / revision


def has_files(d: Path) -> bool:
    return d.is_dir() and any(d.iterdir())


def fetch(config: dict, dest: Path, downloader=None) -> list[tuple[str, str, Path]]:
    out = []
    for m in config["models"]:
        snap = snapshot_dir(dest, m["id"], m["revision"])
        done = snap.parent / (m["revision"] + ".complete")  # written only after a finished download
        if has_files(snap) and done.is_file():
            out.append((m["role"], "present", snap))
            continue
        if downloader is None:
            from huggingface_hub import snapshot_download as downloader
        downloader(repo_id=m["id"], revision=m["revision"], cache_dir=str(dest))
        if not has_files(snap):
            raise SystemExit(f"fetch_models: {m['id']}@{m['revision']} is not in {snap} after the download")
        done.write_text("ok\n")
        out.append((m["role"], "downloaded", snap))
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", required=True)
    ap.add_argument("--dest", required=True)
    a = ap.parse_args(argv)
    for role, state, path in fetch(json.loads(Path(a.config).read_text("utf-8")), Path(a.dest)):
        print(role, state, path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
