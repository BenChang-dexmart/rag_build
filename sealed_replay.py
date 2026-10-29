"""Generation-1 items 16, 17, 26 (MILESTONES): replay backend over the sealed stores the boot-1 host job writes.

package.ReplayBackend refuses non-dev questions and package.py stays byte-unchanged, so this module serves package.build /
package2.build from a records store. One store per call, chosen by its key:
  v7a  index/gpu-sealed-v7a/  Benchmark-8 part A   needs Gate2_freeze.json committed AND Gen1_freeze.json part 2
  v7b  index/gpu-sealed-v7b/  Benchmark-8 part B   needs Gen1_freeze.json part 2
  v8   index/gpu-sealed-v8/   Benchmark-9          needs Gen1_freeze.json part 2
A store holds records.jsonl, one line per question, written on the host by gen1_host.py p3 / p7a from the live T48 path
(live_backend): LLM-ID raw output, route, ordered top-6 hits (chunk_id, base_rank, rrf_score, ce_score, score), last_route,
last_top, lane ranks, the raw LLM-ANS output of every question with hits and the sha256 of the ANS messages submitted. The
ANS binding is therefore checked, not reconstructed: ans() refuses unless the messages it would submit hash to the stored
digest. The same RecordsBackend replays dev records (item 10 parity, p5), with no sealed guard.

Part A may never be sealed (Benchmark-8 dated note 2026-10-29): every function treats a missing question file as
"not sealed" and reports it; nothing fails. Prints counts only, never question text, decisions or verdicts.
  python3 sealed_replay.py --status                 which stores / question files exist (stat only), which guards hold
  python3 sealed_replay.py --diagnostics v7a|v7b|v8 guard check for the Lookup-1 item 19 diagnostics (refuses before part 2)
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import llm1
import package as P
import retrieve as r
from retrieve import benchmark

ROOT = r.ROOT
GATE2_FREEZE = ROOT / "eval" / "results" / "Gate2_freeze.json"
GEN1_FREEZE = ROOT / "eval" / "results" / "Gen1_freeze.json"
HOLDOUT_V8_IDENT = ROOT / "eval" / "holdout_v8_ident.jsonl"  # Benchmark-9 (gen1_sets.HOLDOUT_V8_IDENT when that exists)
STORES = {
    "v7a": {"dir": "gpu-sealed-v7a", "questions": benchmark.HOLDOUT_V7_GATE, "set": "part A", "needs_gate2": True},
    "v7b": {"dir": "gpu-sealed-v7b", "questions": benchmark.HOLDOUT_V7_FACT, "set": "part B", "needs_gate2": False},
    "v8": {"dir": "gpu-sealed-v8", "questions": HOLDOUT_V8_IDENT, "set": "Benchmark-9", "needs_gate2": False},
}
NOT_SEALED = "not run: {set} not sealed"
RECORD_KEYS = ("id", "route", "id_output", "top6", "last_route", "last_top", "lane_ranks", "ans_output", "ans_messages_sha256")


def _questions_path(key: str) -> Path:
    try:
        import gen1_sets  # FORK-BV9: the Benchmark-9 constant, when it exists
        if key == "v8" and getattr(gen1_sets, "HOLDOUT_V8_IDENT", None):
            return Path(gen1_sets.HOLDOUT_V8_IDENT)
    except ImportError:
        pass
    return STORES[key]["questions"]


def guard(key: str, *, gen1_freeze: Path | None = None, gate2_freeze: Path | None = None, root: Path = ROOT) -> None:
    """Items 16, 17, 21: v7b / v8 need Gen1 freeze part 2 committed; v7a needs the Gate-2 freeze committed AND part 2."""
    if key not in STORES:
        raise SystemExit(f"unknown sealed store {key!r}; one of {sorted(STORES)}")
    g1, g2 = gen1_freeze or GEN1_FREEZE, gate2_freeze or GATE2_FREEZE
    if STORES[key]["needs_gate2"] and not benchmark.freeze_committed(g2, root):
        raise SystemExit(f"{key} refused: the Gate-2 freeze (Gate2_freeze.json) is not committed")
    if not benchmark.freeze_committed(g1, root, keys=("part1", "part2")):
        raise SystemExit(f"{key} refused: Generation-1 freeze part 2 (Gen1_freeze.json) is not committed")


def store_dir(key: str, root: Path = ROOT) -> Path:
    return root / "index" / STORES[key]["dir"]


def records_path(key: str, build: str = "gemma-fp8", root: Path = ROOT) -> Path:
    """FP8 (boot-1 p3) records at the store root; an E2E build's own sealed ID / ANS records (p7a) under <build>/."""
    d = store_dir(key, root)
    return d / "records.jsonl" if build == "gemma-fp8" else d / build / "records.jsonl"


def status(root: Path = ROOT, **kw) -> dict:
    """Counts only: per store, whether its question file and records exist (stat only) and whether its guard holds."""
    out = {}
    for k, s in STORES.items():
        q = _questions_path(k) if root == ROOT else root / "eval" / Path(_questions_path(k)).name
        try:
            guard(k, root=root, **kw)
            g = "ok"
        except SystemExit as e:
            g = str(e)
        out[k] = {"set": s["set"], "questions_sealed": q.exists(), "records_present": records_path(k, root=root).exists(),
                  "guard": g}
        if not q.exists():
            out[k]["note"] = NOT_SEALED.format(set=s["set"])
    return out


def load_records(path: Path) -> dict[str, dict]:
    rows = [json.loads(x) for x in path.read_text("utf-8").splitlines() if x.strip()]
    out = {}
    for x in rows:
        miss = [k for k in RECORD_KEYS if k not in x]
        if miss:
            raise SystemExit(f"records: {x.get('id')} lacks {miss}")
        if x["id"] in out:
            raise SystemExit(f"records: duplicate id {x['id']}")
        out[x["id"]] = x
    return out


class RecordsBackend:
    """package.build backend over host records (Package-1 item 4 contract). questions: {id: text}. The route is recomputed
    from the stored LLM-ID output with the frozen llm1.route and must equal the stored route; hits are the local chunks of
    the stored ids with the stored base_rank / rrf_score / ce_score; ans() checks the messages digest (real binding)."""
    name, ans_free, synthetic = "records", True, False

    def __init__(self, records: dict[str, dict], questions: dict[str, str], *, validate: bool = True, label: str = "dev"):
        if validate:
            cfg = P.guard()
            self.fit, self.thresholds, self.validated = cfg["gate_fit"], cfg["gate_fit"]["thresholds"], True
        else:
            self.fit, self.thresholds, self.validated, self.synthetic = {"path": llm1.T48, "config": "synthetic"}, {"t_lex": None}, False, True
        self.records, self.label = records, label
        self.ids = {q: i for i, q in questions.items()}
        if len(self.ids) != len(questions):
            raise SystemExit("two questions share one text: records cannot be keyed by question")
        self.chunks = {c["chunk_id"]: c for c in r.load_chunks()}
        self._last: dict = {}

    def config(self) -> dict:
        return {"name": self.name, "store": self.label, "path": self.fit.get("path"), "config": self.fit.get("config"),
                "model": P.MODEL, "revision": llm1.REV, "binding": "checked: stored ANS messages sha256"}

    def _rec(self, question: str) -> dict:
        i = self.ids.get(question)
        if i is None or i not in self.records:
            raise SystemExit(f"{self.label}: no record for this question (id {i or 'unknown'})")
        return self.records[i]

    def route(self, question: str) -> dict:
        x = self._rec(question)
        parsed = llm1.parse_id(x["id_output"]["text"]) if x["id_output"] else None
        ro = llm1.route(question, parsed) | ({"llm": parsed} if parsed else {})
        if ro["products"] != x["route"]["products"] or ro["kind"] != x["route"]["kind"]:
            raise SystemExit(f"{x['id']}: the stored route differs from the frozen llm1.route over the stored LLM-ID output")
        return ro

    def top6(self, question: str, products) -> tuple[list, dict, list]:
        x = self._rec(question)
        if list(products) != list(x["route"]["products"]):
            raise SystemExit(f"{x['id']}: top6 asked for other products than the stored route")
        hits = []
        for h in x["top6"]:
            c = self.chunks.get(h["chunk_id"])
            if c is None:
                raise SystemExit(f"{x['id']}: a stored hit is not a current chunk (corpus changed)")
            hits.append((h["score"], {**c, "base_rank": h["base_rank"], "rrf_score": h["rrf_score"], "ce_score": h["ce_score"]}))
        self._last = x
        return hits, x["last_route"], x["last_top"]

    def lane_ranks(self) -> dict:
        return self._last.get("lane_ranks", {})

    def ans(self, question: str, evidence_projection: list[dict]) -> dict | None:
        x = self._rec(question)
        if x["ans_output"] is None:
            return None
        if P._sha(llm1.ans_messages(question, evidence_projection)) != x["ans_messages_sha256"]:
            raise SystemExit(f"{x['id']}: the ANS messages differ from the ones submitted on the host (binding broken)")
        return llm1.parse_ans(x["ans_output"]["text"]) | {"source": "stored"}

    def normalized(self, question: str) -> dict:
        bm = r.BM25(list(self.chunks.values()), analyzer=r.Analyzer(r.F2_SWITCHES)) if not hasattr(self, "_bm") else self._bm
        self._bm = bm
        return {"query_tokens": bm.terms(question), "appended": bm.appended(question)}


class SealedReplayBackend(RecordsBackend):
    """RecordsBackend over exactly one sealed store, behind its freeze guard (items 16, 17, 21)."""
    name = "sealed_replay"

    def __init__(self, key: str, *, build: str = "gemma-fp8", root: Path = ROOT, **guard_kw):
        guard(key, root=root, **guard_kw)
        qpath = _questions_path(key) if root == ROOT else root / "eval" / Path(_questions_path(key)).name
        if not qpath.exists():
            raise SystemExit(NOT_SEALED.format(set=STORES[key]["set"]))
        rp = records_path(key, build, root)
        if not rp.exists():
            raise SystemExit(f"{key}: no records for {build} (host phase not run)")
        recs = load_records(rp)
        qs = {q["id"]: q["question"] for q in benchmark.load_jsonl(qpath)}
        if set(recs) - set(qs):
            raise SystemExit(f"{key}: records hold ids outside the sealed set")
        super().__init__(recs, qs, label=f"{key}/{build}")
        self.key, self.build = key, build


def load_part_a(key: str, **kw) -> SealedReplayBackend:
    """Item 16: the part A loader serves v7a only (it refuses the v7b / v8 keys)."""
    if key != "v7a":
        raise SystemExit(f"the part A loader refuses {key!r}: part A is v7a only")
    return SealedReplayBackend("v7a", **kw)


def load_sealed(key: str, **kw) -> SealedReplayBackend:
    return SealedReplayBackend(key, **kw)


def diagnostics_guard(key: str, **kw) -> str:
    """Lookup-1 item 19 diagnostics CLI: refuses part B (and part A, Benchmark-9) before freeze part 2."""
    guard(key, **kw)
    q = _questions_path(key)
    return "ok" if q.exists() else NOT_SEALED.format(set=STORES[key]["set"])


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--status", action="store_true")
    ap.add_argument("--diagnostics", choices=sorted(STORES))
    a = ap.parse_args()
    if a.status:
        print(json.dumps(status(), indent=1))
    elif a.diagnostics:
        print(diagnostics_guard(a.diagnostics))
    else:
        ap.error("pick --status or --diagnostics")
    return 0


if __name__ == "__main__":
    sys.modules["sealed_replay"] = sys.modules["__main__"]
    sys.exit(main())
