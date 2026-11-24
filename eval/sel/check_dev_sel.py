#!/usr/bin/env python3
"""Check eval/sel/dev_sel.jsonl. Exit 1 on any error; prints tallies.

usage: python3 eval/sel/check_dev_sel.py [FILE]

- every gold quote is verbatim on its page (same normalisation as eval/check_mvp_questions.py, as in
  eval/proto/check_dev_proto.py) and contains no corpus annotation marker ([手冊…, [中英版…, [原印…, [判讀]…)
- schema: ids ds-NNN consecutive; lang matches CJK presence; required keys; count == len(models);
  models unique and inside the model universe; per-type counts 10/10/5/5/5/5
- every model in `models` has, for every non-exclusion condition tag of the item, a gold quote with role "qualifies"
  tagged with that model and tag; near-miss models are not in `models`
- the qualifying set recomputed from the property table in build_dev_sel.py equals `models`
- conditional notes (cooling, duration, supply) appear in `expected`
- negated items contain a negation word; no-match items: models [] and count 0, expected says the spec
  table has no match and hands off, and contains no negative-fact wording; abstain terms occur in no src/*.md
"""
import json, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
from check_mvp_questions import DOCS, ROOT, page, ws  # noqa: E402
import build_dev_sel as B  # noqa: E402

CJK = re.compile(r"[㐀-鿿豈-﫿]")
MARKERS = ("[手冊", "[中英版", "[原印", "[判讀]", "[依")
KEYS = {"id", "question", "lang", "type", "sel_type", "products", "conditions", "models", "count",
        "model_conditions", "gold", "expected", "expected_gate", "notes"}
QUOTA = {"single": 10, "multi": 10, "negated": 5, "conditional": 5, "range": 5, "no_match": 5}
NEG = re.compile(r"不要|不能|不需要|不可|don't|do not|cannot|without", re.I)
NEG_FACT = re.compile(r"不支援|沒有提供|未提供|手冊未列|手冊沒有|不存在|unsupported(?! \))|not supported|does not support")
_REG = json.loads((ROOT / "product_registry.json").read_text(encoding="utf-8"))["products"]


def main(path):
    rows = [json.loads(l) for l in open(path, encoding="utf-8")]
    corpus = {p.stem: p.read_text(encoding="utf-8").lower() for p in (ROOT / "src").glob("*.md")}
    err = []
    if len(rows) != len(B.ITEMS): err.append(("-", f"ROWS {len(rows)} != ITEMS {len(B.ITEMS)}"))
    for i, r in enumerate(rows, 1):
        rid = r.get("id")
        if rid != f"ds-{i:03d}": err.append((rid, "BAD_ID"))
        if not KEYS <= set(r): err.append((rid, f"MISSING {sorted(KEYS - set(r))}")); continue
        if bool(CJK.search(r["question"])) != (r["lang"] == "zh"): err.append((rid, "LANG_MISMATCH"))
        st, models = r["sel_type"], r["models"]
        if st not in QUOTA: err.append((rid, f"BAD_SEL_TYPE {st}"))
        if r["count"] != len(models): err.append((rid, "COUNT_MISMATCH"))
        if len(set(models)) != len(models): err.append((rid, "DUP_MODEL"))
        if set(models) - set(B.UNIVERSE): err.append((rid, f"OUTSIDE_UNIVERSE {sorted(set(models) - set(B.UNIVERSE))}"))
        for p in r["products"]:
            if not any(p.lower() == a.lower() for v in _REG.values() for a in v["aliases"]):
                err.append((rid, f"PRODUCT_NOT_IN_REGISTRY {p}"))
        # gold quotes
        for g in r["gold"]:
            d, p, q = g["doc_id"], g["page"], g["quote"]
            if d not in DOCS or not 1 <= p <= DOCS[d]["pages"]: err.append((rid, f"BAD_PAGE {d} {p}")); continue
            if ws(q) not in page(d, p): err.append((rid, f"NOT_VERBATIM {d} p{p} {q[:40]!r}"))
            if any(m in q for m in MARKERS): err.append((rid, f"ANNOTATED_QUOTE {d} p{p}"))
            if g.get("role") not in ("qualifies", "near_miss"): err.append((rid, "BAD_ROLE"))
            if set(g.get("models", [])) - set(B.UNIVERSE): err.append((rid, "GOLD_MODEL_OUTSIDE_UNIVERSE"))
            if g["role"] == "near_miss" and set(g["models"]) & set(models): err.append((rid, f"NEAR_MISS_IN_MODELS {g['models']}"))
        tags = [c["tag"] for c in r["conditions"] if not c.get("exclude")]
        if any(c.get("exclude") for c in r["conditions"]) and not any(g["role"] == "near_miss" for g in r["gold"]):
            err.append((rid, "EXCLUSION_WITHOUT_NEAR_MISS"))
        for m in models:
            for t in tags:
                if not any(g["role"] == "qualifies" and m in g["models"] and g["cond"] == t for g in r["gold"]):
                    err.append((rid, f"NO_GOLD {m} cond={t}"))
            if not any(g["role"] == "qualifies" and m in g["models"] for g in r["gold"]):
                err.append((rid, f"NO_GOLD {m}"))
        # conditional notes must be spelled out
        for m, note in r["model_conditions"].items():
            if m not in models: err.append((rid, f"CONDITION_FOR_UNLISTED {m}"))
            if note not in r["expected"]: err.append((rid, f"CONDITION_NOT_IN_EXPECTED {m}"))
        for m in models:
            if m not in r["expected"]: err.append((rid, f"MODEL_NOT_IN_EXPECTED {m}"))
        # recompute from the property table
        conds = B.ITEMS[i - 1][4]
        if B.ITEMS[i - 1][2] != r["question"]: err.append((rid, "ITEM_ORDER_MISMATCH"))
        if conds:
            got, notes, _, unk = B.evaluate([(t, f) for t, f, _ in conds], allow_unk=(st == "no_match"))
            if sorted(got) != sorted(models): err.append((rid, f"TABLE_MISMATCH table={got}"))
            if sorted(unk) != sorted(r.get("unlisted_models", [])): err.append((rid, "UNLISTED_MISMATCH"))
        elif models:
            err.append((rid, "MODELS_WITHOUT_CONDITIONS"))
        # type-specific
        if st == "negated" and not NEG.search(r["question"]): err.append((rid, "NEGATED_WITHOUT_NEGATION"))
        if st == "no_match":
            if models or r["count"] != 0 or r["expected_gate"] != "ABSTAIN": err.append((rid, "NO_MATCH_SHAPE"))
            if not (("規格表沒有比對到" in r["expected"] and "轉人工" in r["expected"]) or
                    ("No model in the spec tables matches" in r["expected"] and "hand off" in r["expected"])):
                err.append((rid, "NO_MATCH_EXPECTED_WORDING"))
            if not r.get("abstain_terms") and not r["conditions"]: err.append((rid, "NO_MATCH_WITHOUT_BASIS"))
        else:
            if not models or r["expected_gate"] != "PASS": err.append((rid, "POSITIVE_SHAPE"))
        bad = NEG_FACT.search(r["expected"].replace("不要回答成「不支援」或「手冊未列」", "").replace("do not state that the product is unsupported", ""))
        if bad: err.append((rid, f"NEGATIVE_FACT_WORDING {bad.group()!r}"))
        for t in r.get("abstain_terms", []):
            hit = [d for d, s in corpus.items() if t.lower() in s]
            if hit: err.append((rid, f"ABSTAIN_TERM_FOUND {t!r} in {hit}"))
    by = {k: sum(r.get("sel_type") == k for r in rows) for k in QUOTA}
    for k, n in QUOTA.items():
        if by[k] != n: err.append(("-", f"QUOTA {k} {by[k]} != {n}"))
    tally = {
        "rows": len(rows), "by_sel_type": by, "english": sum(r["lang"] == "en" for r in rows),
        "universe": len(B.UNIVERSE), "models_listed": sum(r["count"] for r in rows),
        "count_hist": {n: sum(r["count"] == n for r in rows) for n in sorted({r["count"] for r in rows})},
        "with_model_conditions": sum(bool(r["model_conditions"]) for r in rows),
        "gold_quotes": sum(len(r["gold"]) for r in rows),
        "near_miss_quotes": sum(g["role"] == "near_miss" for r in rows for g in r["gold"]),
        "docs_cited": sorted({g["doc_id"] for r in rows for g in r["gold"]}),
    }
    print(json.dumps(tally, ensure_ascii=False))
    for e in err: print("ERROR", *e)
    print("OK" if not err else f"{len(err)} errors")
    return 1 if err else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else HERE / "dev_sel.jsonl"))
