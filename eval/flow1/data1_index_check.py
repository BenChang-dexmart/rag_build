#!/usr/bin/env python3
"""Data-Fix-1 GPU session (--data1, 2026-11-25): the local index must be the one eval/flow1/data1_index.json pins.

  python3 eval/flow1/data1_index_check.py [PROOF, default eval/flow1/data1_index.json]   (run in the repository)
  python3 eval/flow1/data1_index_check.py --write NEW_PROOF COMMIT   (--final1, 2026-11-26: a proof of the index here,
      same files as data1_index.json; only after a from-scratch rebuild at COMMIT in a clean worktree; COMMIT must be HEAD)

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


def write(new: Path, commit: str) -> int:
    import subprocess
    rev = lambda c: subprocess.run(["git", "rev-parse", "--verify", "-q", f"{c}^{{commit}}"], capture_output=True,
                                   text=True).stdout.strip()
    if not rev(commit) or rev(commit) != rev("HEAD"):  # review 2026-11-25: a proof names the commit it was built at
        print(f"refused: {commit} is not HEAD ({rev('HEAD')[:7]}); build and write the proof at the commit it names",
              file=sys.stderr)
        return 1
    base = json.loads(Path("eval/flow1/data1_index.json").read_text())
    files = {f: hashlib.sha256(Path(f).read_bytes()).hexdigest() for f in base["files"]}
    lines = {f: sum(1 for s in Path(f).read_text("utf-8").splitlines() if s.strip()) for f in base["lines"]}
    proof = {"built_at_commit": commit, "candidate_chunks_sha256": files["index_mvp3/chunks.jsonl"],
             "chunks": lines["index_mvp3/chunks.jsonl"], "files": files, "lines": lines,
             "note": f"final regression (--final1): the derived index of commit {commit}, rebuilt from scratch in a clean "
                     "worktree as data1_index.json was; the launcher refuses an index that differs."}
    new.write_text(json.dumps(proof, indent=1, sort_keys=True) + "\n")
    print(f"wrote {new} ({len(files)} files, {proof['chunks']} chunks)")
    return 0


if __name__ == "__main__":
    if len(sys.argv) == 4 and sys.argv[1] == "--write":
        sys.exit(write(Path(sys.argv[2]), sys.argv[3]))
    sys.exit(main(Path(sys.argv[1] if len(sys.argv) > 1 else "eval/flow1/data1_index.json")))
