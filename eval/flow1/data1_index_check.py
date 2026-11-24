#!/usr/bin/env python3
"""Data-Fix-1 GPU session (--data1, 2026-11-25): the local index must be the one eval/flow1/data1_index.json pins.

  python3 eval/flow1/data1_index_check.py [PROOF, default eval/flow1/data1_index.json]   (run in the repository)

Exit 1, naming the files that differ or are missing, when any pinned file's sha256 is not the proof's.
"""
import hashlib
import json
import sys
from pathlib import Path


def main(proof_path: Path) -> int:
    proof = json.loads(proof_path.read_text())
    bad = [f for f, h in proof["files"].items()
           if not Path(f).is_file() or hashlib.sha256(Path(f).read_bytes()).hexdigest() != h]
    if bad:
        print(f"index differs from {proof_path.name}: {bad}", file=sys.stderr)
        return 1
    print(f"index = {proof_path.name} ({len(proof['files'])} files, {proof['chunks']} chunks)")
    return 0


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1] if len(sys.argv) > 1 else "eval/flow1/data1_index.json")))
