#!/usr/bin/env python3
"""Check eval/proto/dev_neg.jsonl. Exit 1 on any error; prints tallies.

usage: python3 eval/proto/check_dev_neg.py [FILE]

Copied from check_dev_proto.py and extended:
- every gold quote is verbatim on its page (same normalisation as eval/check_mvp_questions.py)
- ids dn-NNN unique and consecutive; lang matches CJK presence; page within the manual
- counts: 16 CLARIFY, 14 ABSTAIN, 10 PASS
- every item's notes start with `draw=<pick>`; each pick of sample_neg.py is used exactly once;
  for OD picks the first gold entry is a row of the drawn group / index (CLARIFY: canopen-zh or -en
  series chapter or ch16.1; PASS: a series chapter)
- CLARIFY: products empty, >= 2 gold pages and >= 2 different quotes
- PASS: products empty, gold not empty (any doc; dev_proto restricted PASS gold to protocol manuals)
- `coverage` (product items): every corpus_v3/src/*.md doc whose text matches the regex (case-insensitive, ^ = line start)
  is cited in gold, so the key lists every product that prints the item
- ABSTAIN: no gold, type no_data, no abstain term occurs (case-insensitive) in any corpus_v3/src/*.md
- protocol-name tally uses dev_proto's PROTO_NAME plus RPDO/TPDO/SYNC/EMCY (dev_proto's regex misses
  "RPDO2" because of the letter in front of PDO)
"""
import json, re, sys, subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent)); sys.path.insert(0, str(HERE))
from check_mvp_questions import DOCS, ROOT, page, ws  # noqa: E402
from check_dev_proto import CJK, PROTO_NAME, _REG  # noqa: E402
import sample_neg  # noqa: E402

PROTO_NAME_EXT = re.compile(PROTO_NAME.pattern[:-len(r")(?![0-9A-Za-z])")] + r"|RPDO\d?|TPDO\d?|SYNC|EMCY)(?![0-9A-Za-z])", re.I)
KEYS = {"id", "question", "lang", "type", "products", "gold", "expected", "expected_gate", "notes"}
WANT = {"CLARIFY": 16, "ABSTAIN": 14, "PASS": 10}


def main(path):
    rows = [json.loads(l) for l in open(path, encoding="utf-8")]
    pools, picks = sample_neg.draw()
    t, _, _ = sample_neg.od_pools()
    want_draws = ([f"od:{c}|{i}" for c, i in picks["clarify_od"]] + [f"product:{p}" for p in picks["clarify_product"]]
                  + [f"od_same:{i}" for i in picks["pass_od"]] + [f"product:{p}" for p in picks["pass_product"]]
                  + [f"abstain:{d} p{p}" for d, p in picks["abstain_pages"]])
    raw = {p.stem: p.read_text(encoding="utf-8") for p in (ROOT / "src").glob("*.md")}
    corpus = {d: s.lower() for d, s in raw.items()}
    err, used = [], []
    for i, r in enumerate(rows, 1):
        rid = r.get("id")
        if rid != f"dn-{i:03d}": err.append((rid, "BAD_ID"))
        if not KEYS <= set(r): err.append((rid, f"MISSING {sorted(KEYS - set(r))}"))
        if bool(CJK.search(r["question"])) != (r["lang"] == "zh"): err.append((rid, "LANG_MISMATCH"))
        for g in r["gold"]:
            d, p, q = g["doc_id"], g["page"], g["quote"]
            if d not in DOCS or not 1 <= p <= DOCS[d]["pages"]: err.append((rid, f"BAD_PAGE {d} {p}")); continue
            if ws(q) not in page(d, p): err.append((rid, f"NOT_VERBATIM {d} p{p}"))
        m = re.match(r"draw=([^;]+?)(?:;|$)", r["notes"])
        draw = m[1] if m else None
        if not draw: err.append((rid, "NO_DRAW")); continue
        used.append(draw)
        gate = r["expected_gate"]
        if draw.startswith(("od:", "od_same:")) and gate in ("CLARIFY", "PASS"):
            if draw.startswith("od:"):
                ctx, idx = draw[3:].split("|"); rows_ok = sample_neg.od_gold(t, (ctx, idx))
            else:
                rows_ok = sample_neg.od_gold(t, draw[8:], diff=False)
            g0 = r["gold"][0] if r["gold"] else {}
            if (g0.get("doc_id"), g0.get("page"), g0.get("quote")) not in {(x["doc"], x["page"], x["quote"]) for x in rows_ok}:
                err.append((rid, "FIRST_GOLD_NOT_DRAWN_ROW"))
        if gate == "CLARIFY":
            pages = {(g["doc_id"], g["page"]) for g in r["gold"]}
            texts = {ws(g["quote"]) for g in r["gold"]}
            if r["products"] or len(pages) < 2 or len(texts) < 2 or r["type"] != "fact": err.append((rid, "CLARIFY_SHAPE"))
        elif gate == "PASS":
            if r["products"] or not r["gold"] or r["type"] != "fact": err.append((rid, "PASS_SHAPE"))
        elif gate == "ABSTAIN":
            if r["gold"] or r["type"] != "no_data": err.append((rid, "ABSTAIN_SHAPE"))
            if not r.get("abstain_terms"): err.append((rid, "NO_ABSTAIN_TERMS"))
            for term in r.get("abstain_terms", []):
                hit = [d for d, s in corpus.items() if term.lower() in s]
                if hit: err.append((rid, f"ABSTAIN_TERM_FOUND {term!r} in {hit}"))
        else:
            err.append((rid, "BAD_GATE"))
        if r.get("coverage"):
            rx = re.compile(r["coverage"], re.I | re.M)
            need = {d for d, s in raw.items() if rx.search(s)}
            have = {g["doc_id"] for g in r["gold"]}
            if need - have: err.append((rid, f"COVERAGE_MISSING {sorted(need - have)}"))
            if not need: err.append((rid, "COVERAGE_MATCHES_NOTHING"))
    if sorted(used) != sorted(want_draws):
        err.append(("*", f"DRAWS_MISMATCH missing={sorted(set(want_draws) - set(used))} extra={sorted(set(used) - set(want_draws))}"))
    for gate, n in WANT.items():
        got = sum(r["expected_gate"] == gate for r in rows)
        if got != n: err.append(("*", f"COUNT {gate} {got} != {n}"))
    cl = [r for r in rows if r["expected_gate"] == "CLARIFY"]
    tally = {
        "rows": len(rows), **{g: sum(r["expected_gate"] == g for r in rows) for g in WANT},
        "english": sum(r["lang"] == "en" for r in rows),
        "clarify_with_protocol_name": sum(bool(PROTO_NAME_EXT.search(r["question"])) for r in cl),
        "clarify_without_protocol_name": sum(not PROTO_NAME_EXT.search(r["question"]) for r in cl),
        "clarify_with_protocol_name_dev_proto_regex": sum(bool(PROTO_NAME.search(r["question"])) for r in cl),
        "clarify_from_canopen_series": sum(r["notes"].startswith("draw=od:") for r in cl),
        "clarify_from_product_manuals": sum(r["notes"].startswith("draw=product:") for r in cl),
        "pass_from_canopen_od": sum(r["notes"].startswith("draw=od_same:") for r in rows),
        "pass_from_product_manuals": sum(r["expected_gate"] == "PASS" and r["notes"].startswith("draw=product:") for r in rows),
        "products_not_in_registry": sorted({p for r in rows for p in r["products"]
                                            if not any(p.lower() == a.lower() for v in _REG.values() for a in v["aliases"])}),
        "gold_quotes": sum(len(r["gold"]) for r in rows),
        "gold_docs": len({g["doc_id"] for r in rows for g in r["gold"]}),
    }
    print(json.dumps(tally, ensure_ascii=False))
    for e in err: print("ERROR", *e)
    print("OK" if not err else f"{len(err)} errors")
    return 1 if err else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else HERE / "dev_neg.jsonl"))
