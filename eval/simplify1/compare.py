"""Simplify-1 CPU-2 (spec_simplify1 section 6): the pass rules on two probe.py runs, HEAD (before) and the change (after).

  python3 eval/simplify1/compare.py BEFORE.json AFTER.json            CPU-2 rules and the extra checks
  python3 eval/simplify1/compare.py --cpu2b BEFORE.json AFTER.json    CPU-2b: same passages unless product + canopen
  python3 eval/simplify1/compare.py --revert BEFORE FIXROUND NOW BEFORE2B NOW2B   S3 withdrawn: equal to HEAD / fix round

Named = the rule route is not empty (a product or a protocol). Sent = the fact route reached the model (route not
empty). Prints each rule with its value and PASS/FAIL, then the per-question lists the rules ask for.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

os.environ.setdefault("DEXRAG_MVP", "3")
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import mvp4  # noqa: E402
import retrieve  # noqa: E402
import scope  # noqa: E402


def main(before: str, after: str) -> None:
    b = {(r["set"], r["id"]): r for r in json.load(open(before, encoding="utf-8"))}
    a = {(r["set"], r["id"]): r for r in json.load(open(after, encoding="utf-8"))}
    assert b.keys() == a.keys(), "different question lists"
    by_id = {c["chunk_id"]: c for c in retrieve.load_chunks()}
    psg = lambda cid: by_id.get(cid) or mvp4.passage(cid, by_id)  # noqa: E731  (a Lookup row)
    rules = []

    def rule(name, value, ok):
        rules.append((name, value, ok))

    # 1. named questions: the same route; passages change only on product + protocol questions, only by losing
    # other series' chapters (the cut to 10 then takes the next in-scope hits)
    named = [k for k in b if b[k]["rule_route"]]
    route_diff = [k[1] for k in named if b[k]["route"] != a[k]["route"]]
    bad, mixed_changed = [], []
    for k in named:
        x, y = b[k], a[k]
        if x["chunk_ids"] == y["chunk_ids"]:
            continue
        route = x["rule_route"]
        both = any(f in scope.PROTOCOL_FAMILIES for f in route) and any(f not in scope.PROTOCOL_FAMILIES for f in route)
        names = scope.named(questions[k], route)
        lost = [c for c in x["chunk_ids"] if c not in y["chunk_ids"]]
        gained = [c for c in y["chunk_ids"] if c not in x["chunk_ids"]]
        lost_other = all(scope.passage_scope(psg(c)) and not scope.in_scope(psg(c), names) for c in lost)
        gained_ok = all(scope.in_scope(psg(c), names) for c in gained)
        if both and lost and lost_other and gained_ok:
            mixed_changed.append((k[1], lost, gained))
        else:
            bad.append((k[1], route, lost, gained))
    rule("點名題 route 逐題相同", f"{len(named) - len(route_diff)}／{len(named)}", not route_diff)
    rule("點名題段落只在「產品＋協定」題少掉別系列章節", f"變動 {len(mixed_changed)} 題合規、{len(bad)} 題不合規", not bad)

    # 2. dev150 PASS answer page in context >= 115/120 and no per-question regression; dev_proto named: no regression
    dev_pass = [k for k in a if k[0] == "mvp3_dev" and a[k]["expected_gate"] == "PASS"]
    got = sum(bool(a[k]["evidence_in_context"]) for k in dev_pass)
    reg = [k[1] for k in dev_pass if b[k]["evidence_in_context"] and not a[k]["evidence_in_context"]]
    rule("dev150 PASS 答案頁在段落內（≥115，逐題不退步）",
         f"{sum(bool(b[k]['evidence_in_context']) for k in dev_pass)}→{got}／{len(dev_pass)}，退步 {len(reg)}", got >= 115 and not reg)
    dp_named = [k for k in a if k[0] == "dev_proto" and a[k]["rule_route"] and a[k]["evidence"]]
    reg2 = [k[1] for k in dp_named if b[k]["evidence_in_context"] and not a[k]["evidence_in_context"]]
    rule("dev_proto 點名題逐題不退步", f"{len(dp_named)} 題，退步 {len(reg2)}", not reg2)

    # 3. CLARIFY gates
    for s, need in (("dev_proto", None), ("mvp3_dev", 13)):
        ks = [k for k in a if k[0] == s and a[k]["expected_gate"] == "CLARIFY"]
        top = [k for k in ks if a[k]["gate"] == "top_product"]
        others = [(k[1], a[k]["gate"], (a[k]["top"] or {}).get("chunk_id")) for k in ks if k not in top]
        ok = len(top) == len(ks) if need is None else len(top) >= need
        rule(f"{s} CLARIFY 為 top_product（{'全部' if need is None else f'≥{need}'}）", f"{len(top)}／{len(ks)}；其餘 {others}", ok)

    # 4. dev_proto unnamed PASS: sent to the model and the answer page in context >= 34; list the lost ones
    un = [k for k in a if k[0] == "dev_proto" and a[k]["expected_gate"] == "PASS" and not a[k]["rule_route"]]
    hit = lambda r: bool(r["route"]) and bool(r["evidence_in_context"])  # noqa: E731
    n_b, n_a = sum(hit(b[k]) for k in un), sum(hit(a[k]) for k in un)
    lost = [(k[1], a[k]["gate"], (a[k]["top"] or {}).get("chunk_id")) for k in un if hit(b[k]) and not hit(a[k])]
    won = [k[1] for k in un if hit(a[k]) and not hit(b[k])]
    rule(f"dev_proto 沒點名正例 {len(un)} 題：送模型且答案頁在段落內（≥34；≤32 停下）",
         f"{n_b}→{n_a}；少掉 {lost}；新增 {won}", n_a >= 34)

    # 5. ABSTAIN: abstain terms in the passages
    ab = [k for k in a if a[k]["expected_gate"] == "ABSTAIN"]
    terms = [(k[1], a[k]["abstain_terms_in_context"]) for k in ab if a[k]["abstain_terms_in_context"]]
    rule("ABSTAIN 題的拒答詞出現在段落裡＝0", f"{len(terms)}（之前 {sum(bool(b[k]['abstain_terms_in_context']) for k in ab)}）{terms}", not terms)

    extra(b, a, psg)
    print("| 規則 | 量測值 | 結果 |\n|---|---|---|")
    for name, value, ok in rules:
        print(f"| {name} | {value} | {'PASS' if ok else 'FAIL'} |")
    print("\n產品＋協定題的段落變動（id, 少掉, 補進）:")
    for row in mixed_changed:
        print(" ", row)
    if bad:
        print("\n不合規的段落變動（id, route, 少掉, 補進）:")
        for row in bad:
            print(" ", row)
    print("\n閘門分布（after，沒點名題）:")
    import collections
    print(" ", dict(collections.Counter((k[0], a[k]["expected_gate"], a[k]["gate"]) for k in a if not a[k]["rule_route"])))
    print("\n" + "\n".join(EXTRA))


EXTRA = []


def extra(b: dict, a: dict, psg) -> None:
    """Extra checks, not pass rules: the final passages (Lookup rows and twins too) of the after run."""
    named_leak, generic_leak, top_diff = [], [], []
    for k, r in a.items():
        q = questions[k]
        if any(f not in scope.PROTOCOL_FAMILIES for f in r["rule_route"]):
            n = scope.named(q, r["rule_route"])
            named_leak += [(k[1], c) for c in r["chunk_ids"] if not scope.in_scope(psg(c), n)]
        if r["gate"] == "generic":
            n = scope.named(q, [])
            if len({scope._group(scope.family(psg(c))) for c in r["chunk_ids"]}) > 1:
                generic_leak.append((k[1], "groups"))
            generic_leak += [(k[1], c) for c in r["chunk_ids"] if not scope.in_scope(psg(c), n)]
        if not r["rule_route"] and r["top10"] != b[k]["top10"]:
            top_diff.append(k[1])
    EXTRA.append(f"附加檢查（不是通過規則）：點名產品題範圍外段落 {len(named_leak)} {named_leak}；generic 題跨群組或範圍外 "
                 f"{len(generic_leak)} {generic_leak}；沒點名題 top10 前後不同 "
                 f"{len(top_diff)}／{sum(not r['rule_route'] for r in a.values())} {top_diff}")


def cpu2b(before: str, after: str) -> None:
    """CPU-2b (spec section 6, Fable 2026-11-24): a question whose route does not hold both a product and canopen keeps
    the same passages."""
    b = {(r["set"], r["id"]): r for r in json.load(open(before, encoding="utf-8"))}
    a = {(r["set"], r["id"]): r for r in json.load(open(after, encoding="utf-8"))}
    assert b.keys() == a.keys(), "different question lists"
    both = lambda rt: "canopen" in rt and any(f not in scope.PROTOCOL_FAMILIES for f in rt)  # noqa: E731
    ks = [k for k in a if not both(a[k]["rule_route"])]
    diff = [k for k in ks if (b[k]["chunk_ids"], b[k]["route"]) != (a[k]["chunk_ids"], a[k]["route"])]
    renamed = [(k[1], b[k]["gate"], a[k]["gate"]) for k in ks if k not in diff and b[k]["gate"] != a[k]["gate"]]
    import collections
    print("| 題組 | 題數 | 產品＋canopen 題 | 其他題段落不同 |\n|---|---|---|---|")
    for s in sorted({k[0] for k in a}):
        print(f"| {s} | {sum(k[0] == s for k in a)} | {sum(k[0] == s and both(a[k]['rule_route']) for k in a)} | "
              f"{sum(k[0] == s for k in diff)} |")
    print(f"\nCPU-2b：{len(ks)} 題 route 不同時含產品與 canopen，段落（與 route）不同 {len(diff)} 題 → "
          f"{'PASS' if not diff else 'FAIL'} {[k[1] for k in diff]}")
    print(f"只有 gate 名稱改變（段落、route 相同；規格第 3 節的新名稱，不是規則）{len(renamed)} 題：{renamed}")
    print("gate（after）:", dict(collections.Counter((k[0], a[k]["gate"]) for k in a)))


def revert(before: str, fix_round: str, now: str, before2b: str, now2b: str) -> None:
    """S3 withdrawn (Fable 2026-11-24, reviews/2026-11-24-fable-Simplify1-cpu3.md): the questions that name nothing match
    HEAD (Batch-1) in gate and passages, the named ones match the fix round, CPU-2b sets match HEAD except product +
    canopen questions."""
    load = lambda f: {(r["set"], r["id"]): r for r in json.load(open(f, encoding="utf-8"))}  # noqa: E731
    b, f, n, b2, n2 = load(before), load(fix_round), load(now), load(before2b), load(now2b)
    assert b.keys() == f.keys() == n.keys() and b2.keys() == n2.keys(), "different question lists"
    key = lambda r: (r["gate"], r["route"], r["chunk_ids"])  # noqa: E731
    un = [k for k in n if not n[k]["rule_route"]]
    nm = [k for k in n if n[k]["rule_route"]]
    d1 = [k[1] for k in un if key(b[k]) != key(n[k])]
    d2 = [k[1] for k in nm if key(f[k]) != key(n[k])]
    both = lambda rt: "canopen" in rt and any(x not in scope.PROTOCOL_FAMILIES for x in rt)  # noqa: E731
    d3 = [k[1] for k in n2 if not both(n2[k]["rule_route"]) and key(b2[k]) != key(n2[k])]
    print("| 條件 | 量測值 | 結果 |\n|---|---|---|")
    for name, ks, d in (("沒點名題 gate、route、段落逐題等於 before.json（HEAD）", un, d1),
                        ("點名題逐題等於修正輪 after.json", nm, d2),
                        ("CPU-2b：route 不同時含產品與 canopen 的題逐題等於 before2b.json（含 gate）",
                         [k for k in n2 if not both(n2[k]["rule_route"])], d3)):
        print(f"| {name} | 不同 {len(d)}／{len(ks)} {d} | {'PASS' if not d else 'FAIL'} |")


def _questions() -> dict:
    root = Path(__file__).resolve().parents[1]
    out = {}
    for f in (root / "mvp3_dev.jsonl", root / "proto" / "dev_proto.jsonl", root / "reason1" / "ai_dev.jsonl",
              root / "graph1" / "dev_g3.jsonl", root / "graph1" / "dev_g4.jsonl", root / "graph1" / "dev_g5.jsonl"):
        for x in f.read_text("utf-8").splitlines():
            if x.strip():
                q = json.loads(x)
                out[(f.stem, q["id"])] = q["question"]
    return out


questions = _questions()

if __name__ == "__main__":
    args = [x for x in sys.argv[1:] if not x.startswith("--")]
    if "--revert" in sys.argv:
        revert(*args[:5])
    else:
        cpu2b(*args[:2]) if "--cpu2b" in sys.argv else main(*args[:2])
