#!/usr/bin/env python3
"""Pick the dev_proto source pages: stratified uniform sampling inside each protocol manual.

usage: python3 eval/proto/sample_pages.py            # prints JSON {doc: [page, ...]}

Each manual's pages 1..N are cut into K equal bins; one page is drawn per bin with
random.Random(SEED). A drawn page that has too little text (< MIN_CHARS after the same
normalisation the gold checker uses) is replaced by the next page in the same bin, then the
previous ones; a bin with no usable page is skipped and reported.
"""
import json, random, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from check_mvp_questions import DOCS, page  # noqa: E402

SEED = 20261124
K = {"canopen-zh": 45, "canopen-en": 10, "cia402": 15}  # positives per manual (70)
MIN_CHARS = 120
# Drawn pages whose text is only a screenshot with no answerable fact; replaced by the next page
# of the same bin (decided by reading the page, recorded here so the draw stays reproducible).
MANUAL_NEXT = {("canopen-zh", 156): 157}


def sample():
    rng = random.Random(SEED)
    out, skipped = {}, []
    for doc, k in K.items():
        n = DOCS[doc]["pages"]
        picks = []
        for b in range(k):
            lo, hi = b * n // k + 1, (b + 1) * n // k  # inclusive bin
            p = rng.randint(lo, hi)
            order = list(range(p, hi + 1)) + list(range(p - 1, lo - 1, -1))
            ok = next((q for q in order if len(page(doc, q)) >= MIN_CHARS), None)
            ok = MANUAL_NEXT.get((doc, ok), ok)
            (picks.append(ok) if ok else skipped.append((doc, lo, hi)))
        out[doc] = picks
    return out, skipped


if __name__ == "__main__":
    picks, skipped = sample()
    print(json.dumps({"seed": SEED, "bins": K, "min_chars": MIN_CHARS, "manual_next": [list(k) + [v] for k, v in MANUAL_NEXT.items()], "pages": picks, "skipped_bins": skipped}))
