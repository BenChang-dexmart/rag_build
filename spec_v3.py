"""Reason-1 item 1: typed spec table from the drive spec sheets (corpus_v3).

  DEXRAG_MVP=3 python3 spec_v3.py --build   eval/reason1/spec_parts/*.jsonl -> index/spec_v3.jsonl (+ dropped report)
  DEXRAG_MVP=3 python3 spec_v3.py --test    self-check

The parts are drafted by an LLM from the Markdown manuals. Nothing in them is trusted: a record is kept only when its
quote is on that page (mvp4.has, the claim check's rule) and its min/max numbers are printed in the quote.
select() answers "which model meets X" and says when the comparison is incomplete (Codex review finding 2).
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

import mvp4
import mvp_index

ROOT = Path(__file__).resolve().parent
SRC, PARTS, OUT = ROOT / "corpus_v3/src", ROOT / "eval/reason1/spec_parts", ROOT / "index/spec_v3.jsonl"
FIELDS = {"supply_voltage": "V", "rated_current": "A", "peak_current": "A", "rated_power": "W",
          "operating_temp": "°C", "storage_temp": "°C", "ip_rating": None, "feedback": None, "interfaces": None}
PAGE_RX = re.compile(r"<!-- page (\d+) -->")


def pages(doc_id: str, _cache: dict = {}) -> dict[int, str]:
    if doc_id not in _cache:
        parts = PAGE_RX.split((SRC / f"{doc_id}.md").read_text(encoding="utf-8"))
        _cache[doc_id] = {int(parts[i]): mvp_index.ws(parts[i + 1]) for i in range(1, len(parts) - 1, 2)}
    return _cache[doc_id]


def num_in(x: float, text: str) -> bool:
    """x is printed in text as a whole number (40 not in 400; 40 matches 40.0, -40 matches −40)."""
    t = text.replace("−", "-").replace("－", "-").replace("～", "~")
    s = f"{x:g}"
    return re.search(rf"(?<![\d.]){re.escape(s.lstrip('-'))}(?:\.0+)?(?![\d.])", t) is not None


def why_bad(r: dict) -> str:
    """'' if the record holds; else the reason it is dropped."""
    try:
        text = pages(r["doc_id"]).get(r["page"])
    except FileNotFoundError:
        return "no such doc"
    if text is None:
        return "no such page"
    if not mvp4.has(mvp_index.ws(r.get("quote", "")), text):
        return "quote not on page"
    if r["kind"] == "universe":
        return "" if r.get("model") else "no model"
    if r.get("field") not in FIELDS:
        return "unknown field"
    for k in ("min", "max"):
        v = r.get(k)
        if v is not None and not num_in(float(v), mvp_index.ws(r["quote"])):
            return f"{k} {v} not in quote"
    if FIELDS[r["field"]] and r.get("min") is None and r.get("max") is None:
        return "numeric field without a number"
    return ""


def build() -> None:
    keep, drop = [], []
    for f in sorted(PARTS.glob("*.jsonl")):
        for line in f.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            r = json.loads(line)
            (drop if (w := why_bad(r)) else keep).append({**r, "why": w} if w else r)
    seen, out = set(), []
    for r in keep:  # the en and zh sheets often print the same row; keep one per (model, field, value, doc)
        k = (r["kind"], r["product"], r["model"], r.get("field"), r.get("min"), r.get("max"), r.get("value"), r["doc_id"])
        if k not in seen:
            seen.add(k)
            out.append(r)
    OUT.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in out), encoding="utf-8")
    (OUT.with_suffix(".dropped.jsonl")).write_text(
        "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in drop), encoding="utf-8")
    print(f"kept {len(out)} (universe {sum(r['kind'] == 'universe' for r in out)}), dropped {len(drop)}")
    for r in drop:
        print("  drop", r["product"], r.get("model"), r.get("field"), r["doc_id"], r["page"], "-", r["why"])


def load(path: Path = OUT) -> list[dict]:
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]


def covers(rec: dict, model: str) -> bool:
    return rec["model"] == model or rec["model"] == "all"


def select(recs: list[dict], field: str, lo: float | None = None, hi: float | None = None,
           mode: str = "contains", value: str | None = None, condition: str | None = None) -> dict:
    """Filter stated specs. A missing field is never evidence that a model fails.

    contains tests an operating interval; at_least/at_most test a rated bound;
    has_field tests presence. Multiple applicable records must agree.
    """
    if mode not in {"contains", "at_least", "at_most", "has_field"}:
        raise ValueError(f"unknown selection mode: {mode}")
    universe = sorted({(r["product"], r["model"]) for r in recs if r["kind"] == "universe"})
    meets, fails, missing = [], [], []
    for prod, model in universe:
        rs = [r for r in recs if r["kind"] == "spec" and r["product"] == prod and r["field"] == field and covers(r, model)]
        if condition:
            specific = [r for r in rs if condition.casefold() in (r.get("conditions", "") + " " + r.get("value", "")).casefold()]
            if specific:
                rs = specific
            elif field == "rated_power":
                rs = []  # another supply condition's rating is not evidence for this one
        if not rs:
            missing.append((prod, model))
            continue
        if mode == "contains" and any((lo is not None and r.get("min") is None) or
                                      (hi is not None and r.get("max") is None) for r in rs) or (
                mode == "at_least" and any(r.get("min") is None for r in rs)) or (
                mode == "at_most" and any(r.get("min" if field == "supply_voltage" else "max") is None for r in rs)):
            missing.append((prod, model))
            continue
        def passes(r: dict) -> bool:
            if value is not None and value.casefold() not in r.get("value", "").casefold():
                return False
            if mode == "has_field":
                return True
            low, high = r.get("min"), r.get("max")
            if mode == "contains":
                return (lo is None or low is not None and low <= lo) and (hi is None or high is not None and high >= hi)
            if mode == "at_least":
                return lo is not None and low is not None and low >= lo
            if field == "supply_voltage":
                return hi is not None and low is not None and low <= hi
            return hi is not None and high is not None and high <= hi
        ok = any(passes(r) for r in rs) if value is not None else all(passes(r) for r in rs)
        (meets if ok else fails).append({"product": prod, "model": model, "evidence": rs})
    return {"meets": meets, "fails": fails, "missing": missing, "complete": not missing}


def test() -> None:
    assert num_in(40, "0 ~ 40 °C") and not num_in(40, "400 W") and num_in(-40, "−40 ~ 85") and num_in(24, "24.0V")
    assert not num_in(4, "24V")
    u = lambda p, m: {"kind": "universe", "product": p, "model": m}
    s = lambda p, m, lo, hi: {"kind": "spec", "product": p, "model": m, "field": "operating_temp", "min": lo, "max": hi}
    recs = [u("a", "A1"), u("a", "A2"), u("b", "B1"), s("a", "all", 0, 40), s("b", "B1", -40, 70)]
    r = select(recs, "operating_temp", -40, 70)
    assert [m["model"] for m in r["meets"]] == ["B1"] and r["complete"]
    recs.append(u("c", "C1"))
    r = select(recs, "operating_temp", -40, 70)
    assert not r["complete"] and r["missing"] == [("c", "C1")]
    watts = [u("a", "A1"), u("a", "A2"),
             {"kind": "spec", "product": "a", "model": "A1", "field": "rated_power", "min": 400, "max": 400, "value": "400 W"},
             {"kind": "spec", "product": "a", "model": "A2", "field": "rated_power", "min": 500, "max": 500, "value": "500 W"}]
    assert [x["model"] for x in select(watts, "rated_power", lo=450, mode="at_least")["meets"]] == ["A2"]
    assert [x["model"] for x in select(watts, "rated_power", hi=450, mode="at_most")["meets"]] == ["A1"]
    assert len(select(watts, "rated_power", mode="has_field")["meets"]) == 2
    supply = [u("a", "A1"), u("a", "A2"),
              {"kind": "spec", "product": "a", "model": "A1", "field": "supply_voltage", "min": 20, "max": 58},
              {"kind": "spec", "product": "a", "model": "A2", "field": "supply_voltage", "min": 5, "max": 24}]
    assert [x["model"] for x in select(supply, "supply_voltage", hi=10, mode="at_most")["meets"]] == ["A2"]
    unknown_min = [u("a", "A1"), {"kind": "spec", "product": "a", "model": "A1",
                                   "field": "supply_voltage", "min": None, "max": 24}]
    assert not select(unknown_min, "supply_voltage", hi=10, mode="at_most")["complete"]
    if OUT.exists():  # every kept record still passes the build check
        bad = [r for r in load() if why_bad(r)]
        assert not bad, bad[:3]
    print("ok")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--build", action="store_true")
    ap.add_argument("--test", action="store_true")
    a = ap.parse_args()
    build() if a.build else test() if a.test else ap.print_help()
    sys.exit(0)
