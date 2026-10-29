"""Generation-1 item 15: the Benchmark-9 set (holdout_v8_ident, ids hi9-) and its binding constants.

Spec item 26 asks for `HOLDOUT_V8_IDENT` and `hi9-` in `eval/benchmark.py`. That file is in `llm1.CODE` (LLM-1 freeze part 1
commit list), which this stage may not edit, so the entries live here instead (reported discrepancy, Generation-1 local
readiness). `eval/bv2.py --stage bv9` and `pipeline.py update_sets()` read them from here.

Item 0(c): the Benchmark-9 brief and plan are bound before boot 1. GEN9_SHA256 is the sha256 of
/home/ben/dexmart-rag-sealed/bv9/gen9.py (briefs + generation plan, no question) and PLAN9_SHA256 the sha256 of the plan.json
that `bv2.py --stage bv9 plan` made from it. `bv9_bound()` is true only when both files hash to these values and this file is
committed unchanged (git), so a later edit of either is visible. V9_EXPECT is set from the merge count table (v9_expect.json,
written by `merge ident`) before any scoring; `v9_expect_check` stops a scorer on a mismatch.
This module never opens the question file; `v9_cells` / `v9_expect_check` take rows a guarded caller has loaded.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "eval"))
import benchmark  # noqa: E402

HOLDOUT_V8_IDENT = ROOT / "eval" / "holdout_v8_ident.jsonl"  # Benchmark-9 (hi9-): sealed identifier set
PREFIX = "hi9-"
NEW_V5 = tuple(benchmark.NEW_V5) + (PREFIX,)  # ids that carry a lang:zh / lang:en note (benchmark.NEW_V5 plus hi9-)
BV9_DIR = Path("/home/ben/dexmart-rag-sealed/bv9")
GEN9 = BV9_DIR / "gen9.py"
PLAN9 = BV9_DIR / "plan.json"
GEN9_SHA256 = "a37e413cf5a9f8960595458810bdee7a548d568bf95f6d0a36f7b24fab471425"  # sha256 of bv9/gen9.py (briefs + plan, no question), recorded 2026-10-29 for item 0(c)
PLAN9_SHA256 = "319ab00b090aed704094ba4e7e6730b27e791af8e12f9dc904e8a4895b8df906"  # sha256 of bv9/plan.json from `bv2.py --stage bv9 plan` (2026-10-29)
V9_EXPECT = None  # {"total": n, "cells": {...}} from v9_expect.json after `merge ident`; None until then
DISCLOSURE = "fresh, unseen questions from a failure-informed design"  # item 15: carried in every report on Benchmark-9


def _sha(p: Path) -> str | None:
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.exists() else None


def _committed(p: Path, root: Path = ROOT) -> bool:
    run = lambda *a: subprocess.run(["git", *a], cwd=root, capture_output=True).returncode  # noqa: E731
    return run("ls-files", "--error-unmatch", str(p)) == 0 and run("diff", "--quiet", "HEAD", "--", str(p)) == 0


def bv9_bound(gen9: Path | None = None, plan9: Path | None = None, root: Path = ROOT) -> dict:
    """Item 0(c): {"bound": bool, "gen9": ok, "plan9": ok, "committed": ok}. Bound = gen9.py and plan.json hash to the recorded
    constants and this module (which holds them) is committed unchanged. Hashes only; neither file's content is printed."""
    g, p = gen9 or GEN9, plan9 or PLAN9
    st = {"gen9": _sha(g) == GEN9_SHA256 and GEN9_SHA256 is not None,
          "plan9": PLAN9_SHA256 is not None and _sha(p) == PLAN9_SHA256,
          "committed": _committed(Path(__file__).resolve(), root)}
    st["bound"] = all(st.values())
    return st


def _notes(q: dict, key: str) -> list[str]:
    return [n[len(key) + 1:] for n in q.get("notes", "").split() if n.startswith(key + ":")]


def v9_cells(rows: list[dict]) -> dict:
    """The merge count table: class x language x gold x condition kind ('-' for I-ABSTAIN). Counts only."""
    cells: dict[str, int] = {}
    for q in rows:
        c = (_notes(q, "class") or ["?"])[0]
        lg = (_notes(q, "lang") or ["?"])[0]
        cond = (_notes(q, "cond") or ["-"])[0]
        k = f"{c}|{lg}|{q['expected_gate']}|{cond}"
        cells[k] = cells.get(k, 0) + 1
    return {"total": len(rows), "cells": dict(sorted(cells.items()))}


def v9_expect_check(rows: list[dict], expect: dict | None = None) -> dict:
    """Item 15 'a V9_EXPECT scorer check': the loaded rows' count table must equal V9_EXPECT; a missing V9_EXPECT or any
    difference stops (no counts of the difference are printed beyond totals)."""
    want = V9_EXPECT if expect is None else expect
    got = v9_cells(rows)
    if want is None:
        raise SystemExit("Benchmark-9: V9_EXPECT is not set (copy v9_expect.json from `merge ident` and commit it before scoring)")
    if got != want:
        raise SystemExit(f"Benchmark-9 counts do not match V9_EXPECT (total {got['total']} vs {want.get('total')})")
    return got


def lang_problems(rows: list[dict]) -> list[str]:
    """The benchmark.bv2_problems language-note rule for hi9- ids (benchmark.NEW_V5 cannot carry hi9-). Ids only."""
    import re
    out = []
    for q in rows:
        if not q["id"].startswith(PREFIX):
            continue
        lang = _notes(q, "lang")
        cjk = bool(re.search(r"[㐀-䶿一-鿿豈-﫿]", q["question"]))
        if lang not in (["zh"], ["en"]) or (lang == ["en"]) == cjk:
            out.append(f"{q['id']}: lang note does not match the question")
    return out


if __name__ == "__main__":
    print(json.dumps(bv9_bound()))
