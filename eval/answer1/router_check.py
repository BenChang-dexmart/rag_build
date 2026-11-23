"""Answer-1 A1/A2 (CPU, no model): product-alias generation and the rule-router check.

  DEXRAG_MVP=3 python3 eval/answer1/router_check.py snapshot OUT.json   routes of the dev sets and the probes
  DEXRAG_MVP=3 python3 eval/answer1/router_check.py gen [--write]       A1: aliases from the spec-table model list
  DEXRAG_MVP=3 python3 eval/answer1/router_check.py check [BEFORE.json] acceptance (i), (ii), A2 probes; diff vs BEFORE

The router is built as DemoEngine builds self.rule: retrieve.Analyzer(retrieve.DEFAULT).
gen rules (spec_answer1 A1, PM 2026-11-23): per spec_v3 model (not 'all', not a '□' placeholder) the full model and
its series prefix (the part before the first '-'); skipped when already routed to that product, when the prefix
belongs to two products, or when a new prefix has no digit (a bare word such as EVER also reads as English). Every
added string must appear in corpus_v3/*.md (a prefix counts as found inside a printed model code). REMOVE lists the
aliases the PM ordered out (M1A / M1B are pin names, m1-ss and dev-ss print M1A- / M1B+).
"""
from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

os.environ.setdefault("DEXRAG_MVP", "3")
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import retrieve  # noqa: E402
import spec_v3  # noqa: E402

SETS = (("dev150", "eval/mvp3_dev.jsonl"), ("ai_dev", "eval/reason1/ai_dev.jsonl"),
        ("dev_g3", "eval/graph1/dev_g3.jsonl"), ("dev_g4", "eval/graph1/dev_g4.jsonl"),
        ("dev_g5", "eval/graph1/dev_g5.jsonl"))  # as eval/flow1/matrix.py SETS
REMOVE = {"m1": ["M1A", "M1B"]}
# (probe, expected route): spec draft section 2 strings plus the A2 spacing cases
PROBES = [("OMS2C 的額定電流是多少？", ["oms2"]), ("OMS2E 支援 EtherCAT 嗎？", ["oms2"]),
          ("OMS1C 額定電壓？", ["oms1"]), ("RMS1E 的工作溫度？", ["rms1"]), ("M1E 用什麼編碼器？", ["m1"]),
          ("OMJ1E 的峰值電流？", ["omj1e"]), ("EVER-N045CQE 的介面？", ["ev"]), ("M1C 額定電流？", ["m1"]),
          ("What is the rated current of OMS2C?", ["oms2"]), ("MIT模式的位置範圍是多少？", ["omx"]),
          ("MIT 模式的位置範圍是多少？", ["omx"]), ("CiA402模式下 controlword 怎麼設？", ["cia402"]),
          ("CANopen模式怎麼設定？", ["canopen"]),
          ("Have you ever seen this alarm?", []), ("M1A 接腳怎麼接？", [])]


def router() -> retrieve.Analyzer:
    return retrieve.Analyzer(retrieve.DEFAULT)


def questions() -> list[dict]:
    out = []
    for name, rel in SETS:
        for line in (ROOT / rel).read_text("utf-8").splitlines():
            if line.strip():
                q = json.loads(line)
                out.append({"set": name, "id": q["id"], "question": q["question"], "gate": q.get("expected_gate"),
                            "product": q.get("product") or q.get("products")})
    return out


def snapshot(path: Path) -> None:
    r = router()
    rows = {f"{q['set']}/{q['id']}": r.route(q["question"]) for q in questions()}
    rows |= {f"probe/{p}": r.route(p) for p, _ in PROBES}
    path.write_text(json.dumps(rows, ensure_ascii=False, indent=0) + "\n", "utf-8")
    print(f"wrote {len(rows)} routes to {path}")


def _sources() -> dict[str, str]:
    return {p.name: p.read_text("utf-8") for p in sorted((ROOT / "corpus_v3").glob("*.md")) if p.name.islower()}


def where(alias: str, texts: dict[str, str]) -> str | None:
    """file:line of the first place corpus_v3 prints alias (case folded, not inside a longer alnum token on the left)."""
    rx = re.compile(r"(?<![0-9A-Za-z])" + re.escape(alias), re.I)
    for name, text in texts.items():
        for i, line in enumerate(text.splitlines(), 1):
            if rx.search(line):
                return f"corpus_v3/{name}:{i}"
    return None


def gen(write: bool) -> dict:
    reg_path = retrieve.REGISTRY
    reg = json.loads(reg_path.read_text("utf-8"))
    prods = reg["products"]
    texts = _sources()
    owners: dict[str, set[str]] = {}
    wanted: dict[str, list[tuple[str, str]]] = {}
    for rec in spec_v3.load():
        model, pid = rec["model"], rec["product"].casefold()
        if model == "all" or "□" in model or pid not in prods:
            continue
        prefix = model.split("-", 1)[0]
        owners.setdefault(prefix.casefold(), set()).add(pid)
        for kind, alias in (("model", model), ("prefix", prefix)):
            if (alias, kind) not in [(a, k) for a, k in wanted.get(pid, [])] and \
                    alias.casefold() not in [a.casefold() for a, _ in wanted.get(pid, [])]:
                wanted.setdefault(pid, []).append((alias, kind))
    report = {"added": {"model": [], "prefix": []}, "removed": [], "skipped": []}
    for pid, gone in REMOVE.items():
        for a in gone:
            if a in prods[pid]["aliases"]:
                prods[pid]["aliases"].remove(a)
                report["removed"].append((pid, a))
    for pid, items in wanted.items():
        have = {retrieve.normalize(v) for a in prods[pid]["aliases"] for v in retrieve.model_variants(a)}
        for alias, kind in items:
            if retrieve.normalize(alias) in have:
                continue
            if kind == "prefix" and len(owners[alias.casefold()]) > 1:
                report["skipped"].append((pid, alias, "prefix of two products"))
                continue
            if kind == "prefix" and not re.search(r"[0-9]", alias):
                report["skipped"].append((pid, alias, "no digit: reads as an ordinary word"))
                continue
            src = where(alias, texts)
            if src is None:
                report["skipped"].append((pid, alias, "not printed in corpus_v3"))
                continue
            prods[pid]["aliases"].append(alias)
            prods[pid].setdefault("answer1_sources", {})[alias] = src
            have |= {retrieve.normalize(v) for v in retrieve.model_variants(alias)}
            report["added"][kind].append((pid, alias, src))
    for k, v in report.items():
        for row in (v.items() if isinstance(v, dict) else [(k, v)]):
            print(f"{row[0]}: {len(row[1])}")
            for x in row[1]:
                print("   ", *x)
    if write:
        reg_path.write_text(json.dumps(reg, ensure_ascii=False, indent=1) + "\n", "utf-8")
        retrieve.load_concepts(retrieve.DEFAULT)  # the existing duplicate guard: raises on a phrase of two products
        print(f"wrote {reg_path}")
    return report


def check(before: Path | None) -> int:
    r, bad = router(), []
    # (i) every spec model and its prefix route to its own product (the gen exceptions excepted, listed)
    exceptions = []
    for rec in spec_v3.load():
        model, pid = rec["model"], rec["product"].casefold()
        if model == "all":
            continue
        for s in (model, model.split("-", 1)[0]):
            got = r.route(f"{s} 的規格？")
            if got != [pid]:
                (exceptions if ("□" in s or not re.search(r"[0-9]", s)) and s.split("-")[0] == s else bad).append((s, got, pid))
    for p, want in PROBES:
        if r.route(p) != want:
            bad.append((p, r.route(p), want))
    # (ii) dev150 gates: PASS / ABSTAIN routed, CLARIFY empty
    for q in questions():
        if q["set"] != "dev150":
            continue
        got = r.route(q["question"])
        if (q["gate"] == "CLARIFY") != (not got):
            bad.append((q["id"], got, q["gate"]))
    for row in sorted(set(map(tuple, (map(str, x) for x in exceptions)))):
        print("exception (stated in gen rules):", *row)
    for row in bad:
        print("FAIL", *row)
    if before:
        old = json.loads(before.read_text("utf-8"))
        now = {f"{q['set']}/{q['id']}": r.route(q["question"]) for q in questions()}
        now |= {f"probe/{p}": r.route(p) for p, _ in PROBES}
        changed = [(k, old.get(k), v) for k, v in now.items() if old.get(k) != v]
        print(f"route changes vs {before.name}: {len(changed)}")
        for k, a, b in changed:
            print("   ", k, a, "->", b)
    print("OK" if not bad else f"{len(bad)} failures")
    return 1 if bad else 0


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "check"
    if cmd == "snapshot":
        snapshot(Path(sys.argv[2]))
    elif cmd == "gen":
        gen("--write" in sys.argv)
    else:
        sys.exit(check(Path(sys.argv[2]) if len(sys.argv) > 2 else None))
