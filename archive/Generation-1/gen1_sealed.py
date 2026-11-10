"""Generation-1 item 28: the sealed paths no local Generation-1 CLI may open, and an audit-hook guard for tests.

Covers more than package.SEALED (which predates Benchmark-8 / -9): holdout_v3 / v4 / v6 / v7* / v8*, every index/gpu-sealed*
store (v7a, v7b, v7c, v8 included) and the sealed work directory. The guarded loaders (sealed_replay.py, behind the freezes) are
the only code allowed to read a sealed store, and only after the freeze keys hold; tests run every other CLI under `watch()`.
"""
from __future__ import annotations

import contextlib
import re
import sys

PATTERN = re.compile(r"holdout_v(3|4|6|7[^/]*|8[^/]*)\.jsonl|gpu-sealed|dexmart-rag-sealed")
# Readiness 0(c) hashes the Benchmark-10 briefs and plan (code + plan, no question text; Benchmark-10 items 1, 16, 22: moved
# from bv9/gen9.py); only these two are exempt. Everything else under bv10/ (inventory, marks, assignments, drafts) is sealed.
ALLOWED = re.compile(r"dexmart-rag-sealed/bv10/(gen10\.py|plan\.json)$")
_STATE = {"on": False, "hits": [], "installed": False}


def _hook(event, args):
    if _STATE["on"] and event == "open" and args and isinstance(args[0], (str, bytes)):
        p = args[0].decode() if isinstance(args[0], bytes) else args[0]
        if PATTERN.search(p) and not ALLOWED.search(p):
            _STATE["hits"].append(p)


@contextlib.contextmanager
def watch():
    """Collect every sealed path opened inside the block (paths only; never contents)."""
    if not _STATE["installed"]:
        sys.addaudithook(_hook)
        _STATE["installed"] = True
    _STATE["on"], _STATE["hits"] = True, []
    try:
        yield _STATE["hits"]
    finally:
        _STATE["on"] = False
