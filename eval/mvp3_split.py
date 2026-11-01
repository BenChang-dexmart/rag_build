#!/usr/bin/env python3
"""Decision 22.6: merge the Codex batches, number them mvp3-NNN, split half dev / half sealed. Prints counts only.

usage: python3 eval/mvp3_split.py [--force]     reads /data/mvp3-sealed/jobs/b*/questions.jsonl
writes eval/mvp3_dev.jsonl (dev) and /data/mvp3-sealed/mvp3_holdout.jsonl (sealed, outside the repository)
Within each (lang, category) cell, rows are ordered by product, then a seeded shuffle within product, then dealt
alternately, so the halves' (lang, category) counts differ by at most 1, and the product mix is near-equal.
"""
import collections
import json
import random
import sys
from pathlib import Path

JOBS, SEALED = Path("/data/mvp3-sealed/jobs"), Path("/data/mvp3-sealed/mvp3_holdout.jsonl")
DEV = Path(__file__).resolve().parent / "mvp3_dev.jsonl"


def split(rows: list[dict], seed: int = 22) -> tuple[list[dict], list[dict]]:
    rng, dev, hold, odd = random.Random(seed), [], [], 0
    cells = collections.defaultdict(list)
    for r in rows:
        cells[(r["lang"], r["category"])].append(r)
    for cell in sorted(cells):
        by = collections.defaultdict(list)
        for r in cells[cell]:
            by[str(r["product"])].append(r)
        order = []
        for p in sorted(by):
            rng.shuffle(by[p])
            order += by[p]
        flip = odd % 2 == 1  # a cell with an odd count gives its extra row to dev and sealed in turn: 150 / 150
        odd += len(order) % 2
        for i, r in enumerate(order):
            (dev if (i % 2 == 0) != flip else hold).append(r)
    return dev, hold


def main() -> int:
    if SEALED.exists() and "--force" not in sys.argv:  # a re-deal can move dev rows (seen with results) into the sealed half
        sys.exit(f"{SEALED} exists; re-split only before any dev result exists (--force)")
    files = sorted(JOBS.glob("b*/questions.jsonl"))
    rows = [json.loads(x) for f in files for x in f.read_text("utf-8").splitlines() if x.strip()]
    rows.sort(key=lambda r: r["id"])
    for i, r in enumerate(rows, 1):
        r["notes"] = f"{r['id']}; {r['notes']}"  # keep the draft id for fixes in the batch file
        r["id"] = f"mvp3-{i:03d}"
    dev, hold = split(rows)
    for path, part in ((DEV, dev), (SEALED, hold)):
        part.sort(key=lambda r: r["id"])
        path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in part), "utf-8")
    c = lambda part: dict(sorted(collections.Counter(f"{r['lang']}/{r['category']}" for r in part).items()))  # noqa: E731
    print(len(files), "batches", len(rows), "rows; dev", len(dev), c(dev), "; sealed", len(hold), c(hold))
    return 0


if __name__ == "__main__":
    sys.exit(main())
