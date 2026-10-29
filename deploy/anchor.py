"""Deploy-1 item 16: the anchor. Runs as `dexrag-anchor` (systemd timer); reads ONLY the handoff directory and appends
new digest lines to <anchor>/anchors.jsonl, which it owns (dexrag cannot write it). It never reads <state root>.

  python3 -m deploy.anchor [--handoff DIR] [--anchor DIR]
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from deploy.config import Config, canon, iso, utcnow


def run(handoff: Path, anchor_file: Path, clock=utcnow) -> int:
    """Copy every digest line of a handoff file not yet anchored (by handoff file name) into anchors.jsonl; returns the
    number of lines added. anchors.jsonl: mode 0644 (the operator and the verifier read it)."""
    anchor_file.parent.mkdir(parents=True, exist_ok=True)
    done = set()
    if anchor_file.exists():
        done = {json.loads(x)["handoff"] for x in anchor_file.read_text("utf-8").splitlines() if x.strip()}
    new = []
    for p in sorted(handoff.glob("*.json")) if handoff.exists() else []:
        if p.name in done:
            continue
        for x in p.read_text("utf-8").splitlines():
            if x.strip():
                new.append(json.loads(x) | {"handoff": p.name, "anchored_at": iso(clock())})
    if new:
        fd = os.open(anchor_file, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o644)
        try:
            os.write(fd, b"".join(canon(x) + b"\n" for x in new))
            os.fsync(fd)
        finally:
            os.close(fd)
    return len(new)


def summary_line(anchor_file: Path) -> str:
    """Item 25: the anchor line of the daily summary (hashes and counts only)."""
    if not anchor_file.exists():
        return "anchors: none"
    rows = [json.loads(x) for x in anchor_file.read_text("utf-8").splitlines() if x.strip()]
    last = rows[-1]
    return f"anchors: {len(rows)} lines; last {last.get('kind')} {last.get('segment')} seq {last.get('seq')} sha256 {str(last.get('sha256') or last.get('file_sha256'))[:16]} at {last.get('anchored_at')}"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--handoff", type=Path)
    ap.add_argument("--anchor", type=Path)
    a = ap.parse_args()
    cfg = Config.from_env()
    n = run(a.handoff or cfg.handoff, (a.anchor or cfg.anchor) / "anchors.jsonl")
    print(json.dumps({"anchored": n}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
