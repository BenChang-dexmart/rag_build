"""Simplify-1 CPU-2 (spec_simplify1 section 6): the pass rules on two probe.py runs, HEAD (before) and the change (after).

  python3 eval/simplify1/compare.py BEFORE.json AFTER.json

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


def _questions() -> dict:
    root = Path(__file__).resolve().parents[1]
    out = {}
    for f in (root / "mvp3_dev.jsonl", root / "proto" / "dev_proto.jsonl"):
        for x in f.read_text("utf-8").splitlines():
            if x.strip():
                q = json.loads(x)
                out[(f.stem, q["id"])] = q["question"]
    return out


questions = _questions()

if __name__ == "__main__":
    main(*sys.argv[1:3])
