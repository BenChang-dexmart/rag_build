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

Benchmark-10 (MILESTONES Benchmark-10 items 1, 14, 16, 22; 2026-10-29) folds Benchmark-9 in and rebinds item 0(c):
- the I set is renamed `holdout_v7_ident.jsonl` (`HOLDOUT_V7_IDENT`; ids `hi9-` and `V9_EXPECT` kept, store `v8` kept) so
  that every path guard (lookup.SEALED and deploy/config.SEALED included) already matches it; the new factual rows go to
  `holdout_v7_fact10.jsonl` (`HOLDOUT_V7_FACT10`, ids `hf10-`, store `v7c`); G reuses `holdout_v7_gate.jsonl` (ids `hg10-`);
- `SEALED_STORES` is the single source of the sealed store keys (dir, question file, set label, needs_gate2);
  sealed_replay.STORES, gen1_host (SEALED_KEYS / SEALED_SET / QFILE_SEALED / SEALED_RE) and gen1.SEALED derive from it;
- item 0(c) is bound by the gen10 H1 / H2 hashes (`GEN10_SHA256`, `PLAN10_SHA256`; `bv10_bound()`), not GEN9_SHA256;
- `HF8_SHA256` binds the 12 sealed hf8 rows (Benchmark-8 Result); pooling (bv10 pool), the v7b loader and the Generation-1
  freeze part 2 refuse a file with another digest (Benchmark-10 item 14, Codex A2 change 2).
The Benchmark-9 constants above (HOLDOUT_V8_IDENT, GEN9 / PLAN9, bv9_bound) are archived, unused (item 16): no set is ever
written to holdout_v8_ident.jsonl; they stay only so the frozen bv9 tooling and its tests keep importing.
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

HOLDOUT_V8_IDENT = ROOT / "eval" / "holdout_v8_ident.jsonl"  # ARCHIVED (Benchmark-10 item 16): planned Benchmark-9 name, never written
PREFIX = "hi9-"
NEW_V5 = tuple(benchmark.NEW_V5) + (PREFIX,)  # ids that carry a lang:zh / lang:en note (benchmark.NEW_V5 plus hi9-)
PREFIXES10 = (PREFIX, "hf10-", "hg10-")  # Benchmark-10 item 1: lang-note check in bv10 merge and here, not in benchmark.NEW_V5
BV9_DIR = Path("/home/ben/dexmart-rag-sealed/bv9")
GEN9 = BV9_DIR / "gen9.py"
PLAN9 = BV9_DIR / "plan.json"
GEN9_SHA256 = "a37e413cf5a9f8960595458810bdee7a548d568bf95f6d0a36f7b24fab471425"  # sha256 of bv9/gen9.py (briefs + plan, no question), recorded 2026-10-29 for item 0(c)
PLAN9_SHA256 = "319ab00b090aed704094ba4e7e6730b27e791af8e12f9dc904e8a4895b8df906"  # sha256 of bv9/plan.json from `bv2.py --stage bv9 plan` (2026-10-29)
V9_EXPECT = None  # {"total": n, "cells": {...}} from v9_expect.json after `merge ident`; None until then
DISCLOSURE = "fresh, unseen questions from a failure-informed design"  # item 15: carried in every report on Benchmark-9

# --- Benchmark-10 (MILESTONES Benchmark-10 items 1, 8, 14, 16, 18, 22) --------------------------------------------------
HOLDOUT_V7_GATE = benchmark.HOLDOUT_V7_GATE  # G (hg10-): Benchmark-8's reserved, never-written part A name (item 1)
HOLDOUT_V7_FACT = benchmark.HOLDOUT_V7_FACT  # the 12 sealed hf8 rows (unchanged; pooled ids in Bench10_pool.json)
HOLDOUT_V7_FACT10 = ROOT / "eval" / "holdout_v7_fact10.jsonl"  # F new rows (hf10-)
HOLDOUT_V7_IDENT = ROOT / "eval" / "holdout_v7_ident.jsonl"  # I (hi9-), renamed from holdout_v8_ident (item 1, FF1)
BENCH10_POOL = ROOT / "eval" / "results" / "Bench10_pool.json"  # item 14: eligible hf8 ids + counts + the hf8 digest
SEALED_STORES = {  # item 1: the single source of the sealed store keys
    "v7a": {"dir": "gpu-sealed-v7a", "questions": (HOLDOUT_V7_GATE,), "set": "part A", "label": "Benchmark-10 G",
            "needs_gate2": True},
    "v7b": {"dir": "gpu-sealed-v7b", "questions": (HOLDOUT_V7_FACT,), "set": "part B", "label": "Benchmark-10 F (hf8 pool)",
            "needs_gate2": False},
    "v7c": {"dir": "gpu-sealed-v7c", "questions": (HOLDOUT_V7_FACT10,), "set": "Benchmark-10 F", "label": "Benchmark-10 F",
            "needs_gate2": False},
    "v8": {"dir": "gpu-sealed-v8", "questions": (HOLDOUT_V7_IDENT,), "set": "Benchmark-10 I", "label": "Benchmark-10 I",
           "needs_gate2": False},
}
# "set" is the short name used in "not run: <set> not sealed" (v7a / v7b keep their Generation-1 wording); "label" names the
# Benchmark-10 set. Gate-2 scoring reads v7a + v7c + the eligible v7b ids behind the Gate-2 freeze AND part 2 (item 22): that
# is a scoring-time check; only v7a's loader carries needs_gate2.
BV10_DIR = Path("/home/ben/dexmart-rag-sealed/bv10")
GEN10 = BV10_DIR / "gen10.py"
PLAN10 = BV10_DIR / "plan.json"
GEN10_SHA256: str | None = "65d34a07b482643ef72a5eb1abf96051b81d444d8e8542963242db1404bb1226"  # H1 (item 8): sha256 of bv10/gen10.py (briefs, rules, formulas; no question, no fact)
PLAN10_SHA256: str | None = None  # H2: sha256 of bv10/plan.json from `bv10.py assign` (after S1); None until then
ASSIGN10_SHA256: str | None = None  # H2: sha256 of bv10/assign.jsonl, committed with plan.json and the S1 counts
V10F_EXPECT: dict | None = None  # item 18: F (hf10-) count table from `bv10.py merge` (fact10_expect.json); None until sealed
V10G_EXPECT: dict | None = None  # item 18: G (hg10-) count table; the Gate-2 freeze (Generation-1 0(e)) needs it
HF8_SHA256 = "abee848d9474b7508dcfbd656afc5812cf4e8ef31639af423e69c8d61e3c5445"  # item 14: Benchmark-8 Result digest
DISCLOSURE10 = ("fresh questions from a corpus fact inventory; long-tail population of the manuals by construction; not customer "
                "traffic; dev covers the common facts")  # item 8: carried in every report


def sha256_file(p: Path) -> str | None:
    """sha256 of a file's bytes (nothing of the content is returned or printed); None when absent."""
    return _sha(Path(p))


def hf8_check(path: Path | None = None) -> str:
    """Item 14 / Codex A2 change 2: the sealed hf8 file must hash to HF8_SHA256 before pooling or scoring; refuses otherwise.
    Hashes bytes only (sealed-side callers: bv10 pool, sealed_replay v7b, gen1 freeze part 2)."""
    p = Path(path or HOLDOUT_V7_FACT)
    got = _sha(p)
    if got is None:
        raise SystemExit("hf8 refused: the sealed hf8 file is absent")
    if got != HF8_SHA256:
        raise SystemExit("hf8 refused: the sealed hf8 file's sha256 differs from HF8_SHA256 (Benchmark-8 Result); pooling and "
                         "scoring stop")
    return got


def pool_check(pool: Path | None = None, hf8: Path | None = None) -> dict:
    """Item 14: Bench10_pool.json exists, binds HF8_SHA256, and the hf8 file still hashes to it. Returns the manifest."""
    p = Path(pool or BENCH10_POOL)
    if not p.exists():
        raise SystemExit("Bench10_pool.json is absent (item 14: committed before Generation-1 freeze part 2)")
    m = json.loads(p.read_text("utf-8"))
    if m.get("hf8_sha256") != HF8_SHA256:
        raise SystemExit("Bench10_pool.json does not bind HF8_SHA256")
    hf8_check(hf8)
    return m


def bv10_bound(gen10: Path | None = None, plan10: Path | None = None, root: Path = ROOT) -> dict:
    """Generation-1 item 0(c) as rebound by Benchmark-10 item 22: {"bound", "h1", "h2", "committed"}. H1 = gen10.py hashes to
    GEN10_SHA256; H2 = plan.json hashes to PLAN10_SHA256 (None before `assign`, so not bound); this module committed
    unchanged. Hashes only (gen1_sealed.ALLOWED exempts exactly bv10/gen10.py and bv10/plan.json)."""
    g, p = gen10 or GEN10, plan10 or PLAN10
    st = {"h1": GEN10_SHA256 is not None and _sha(g) == GEN10_SHA256,
          "h2": PLAN10_SHA256 is not None and _sha(p) == PLAN10_SHA256,
          "committed": _committed(Path(__file__).resolve(), root)}
    st["bound"] = all(st.values())
    return st


def bench10_sealed(root: Path = ROOT) -> dict:
    """Generation-1 item 0(b) as rebound by Benchmark-10 item 22: F, G and I sealed (stat only), V10F_EXPECT, V10G_EXPECT,
    V9_EXPECT committed and Bench10_pool.json present. Never opens a question file."""
    files = {k: (root / "eval" / Path(s["questions"][0]).name).exists() for k, s in SEALED_STORES.items() if k != "v7b"}
    why = [f"{SEALED_STORES[k]['label']} not sealed" for k, ok in files.items() if not ok]
    why += [f"{n} not committed" for n, v in (("V10F_EXPECT", V10F_EXPECT), ("V10G_EXPECT", V10G_EXPECT),
                                              ("V9_EXPECT", V9_EXPECT)) if v is None]
    if not (root / "eval" / "results" / BENCH10_POOL.name).exists():
        why.append("Bench10_pool.json not committed")
    return {"sealed": not why, "why": why}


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
    """The benchmark.bv2_problems language-note rule for hi9- ids (benchmark.NEW_V5 cannot carry hi9-) and, under
    Benchmark-10 item 1, for hf10- / hg10- ids. Ids only."""
    import re
    out = []
    for q in rows:
        if not q["id"].startswith(PREFIXES10):
            continue
        lang = _notes(q, "lang")
        cjk = bool(re.search(r"[㐀-䶿一-鿿豈-﫿]", q["question"]))
        if lang not in (["zh"], ["en"]) or (lang == ["en"]) == cjk:
            out.append(f"{q['id']}: lang note does not match the question")
    return out


if __name__ == "__main__":
    print(json.dumps(bv10_bound()))
