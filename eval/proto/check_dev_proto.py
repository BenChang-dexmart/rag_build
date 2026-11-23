#!/usr/bin/env python3
"""Check eval/proto/dev_proto.jsonl. Exit 1 on any error; prints tallies.

usage: python3 eval/proto/check_dev_proto.py [FILE]

- every gold quote is verbatim on its page (same normalisation as eval/check_mvp_questions.py)
- ids dp-NNN unique and consecutive; lang matches CJK presence; page within the manual
- PASS items cite canopen-zh / canopen-en / cia402 only; the first gold page is a sampled page
- ABSTAIN items: no gold, and no abstain term occurs (case-insensitive) in any corpus_v3/src/*.md
- CLARIFY items: products empty, >= 2 gold quotes from >= 2 different pages with different text
"""
import json, re, sys, subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from check_mvp_questions import DOCS, ROOT, page, ws  # noqa: E402

PROTO = {"canopen-zh", "canopen-en", "cia402"}
CJK = re.compile(r"[㐀-鿿豈-﫿]")
_REG = json.loads((ROOT / "product_registry.json").read_text(encoding="utf-8"))["products"]
_PROTO_ALIASES = [a for k in ("canopen", "cia402", "omx") for a in _REG[k]["aliases"]]  # incl. SDO/PDO/NMT
PROTO_NAME = re.compile(r"(?<![0-9A-Za-z])(?:" + "|".join(map(re.escape, _PROTO_ALIASES)) + r"|MIT)(?![0-9A-Za-z])", re.I)
KEYS = {"id", "question", "lang", "type", "products", "gold", "expected", "expected_gate", "notes"}


def main(path):
    rows = [json.loads(l) for l in open(path, encoding="utf-8")]
    sampled = json.loads(subprocess.check_output([sys.executable, str(HERE / "sample_pages.py")]))["pages"]
    corpus = {p.stem: p.read_text(encoding="utf-8").lower() for p in (ROOT / "src").glob("*.md")}
    err = []
    for i, r in enumerate(rows, 1):
        rid = r.get("id")
        if rid != f"dp-{i:03d}": err.append((rid, "BAD_ID"))
        if not KEYS <= set(r): err.append((rid, f"MISSING {sorted(KEYS - set(r))}"))
        if bool(CJK.search(r["question"])) != (r["lang"] == "zh"): err.append((rid, "LANG_MISMATCH"))
        for g in r["gold"]:
            d, p, q = g["doc_id"], g["page"], g["quote"]
            if d not in DOCS or not 1 <= p <= DOCS[d]["pages"]: err.append((rid, f"BAD_PAGE {d} {p}")); continue
            if ws(q) not in page(d, p): err.append((rid, f"NOT_VERBATIM {d} p{p}"))
        gate = r["expected_gate"]
        if gate == "PASS":
            g0 = r["gold"][0] if r["gold"] else None
            if not g0 or any(g["doc_id"] not in PROTO for g in r["gold"]): err.append((rid, "PASS_GOLD_NOT_PROTO"))
            elif g0["page"] not in sampled.get(g0["doc_id"], []): err.append((rid, "NOT_SAMPLED_PAGE"))
        elif gate == "ABSTAIN":
            if r["gold"] or r["type"] != "no_data": err.append((rid, "ABSTAIN_SHAPE"))
            for t in r.get("abstain_terms", []):
                hit = [d for d, s in corpus.items() if t.lower() in s]
                if hit: err.append((rid, f"ABSTAIN_TERM_FOUND {t!r} in {hit}"))
            if not r.get("abstain_terms"): err.append((rid, "NO_ABSTAIN_TERMS"))
        elif gate == "CLARIFY":
            pages = {(g["doc_id"], g["page"]) for g in r["gold"]}
            texts = {ws(g["quote"]) for g in r["gold"]}
            if r["products"] or len(pages) < 2 or len(texts) < 2: err.append((rid, "CLARIFY_SHAPE"))
        else:
            err.append((rid, "BAD_GATE"))
    pos = [r for r in rows if r["expected_gate"] == "PASS"]
    tally = {
        "rows": len(rows), "PASS": len(pos),
        "ABSTAIN": sum(r["expected_gate"] == "ABSTAIN" for r in rows),
        "CLARIFY": sum(r["expected_gate"] == "CLARIFY" for r in rows),
        "english": sum(r["lang"] == "en" for r in rows),
        "pass_by_doc": {d: sum(r["gold"][0]["doc_id"] == d for r in pos) for d in sorted(PROTO)},
        "pass_with_product": sum(bool(r["products"]) for r in pos),
        "pass_no_product_no_protocol_name": sum(not r["products"] and not PROTO_NAME.search(r["question"]) for r in pos),
        "pass_no_product_with_protocol_name": sum(not r["products"] and bool(PROTO_NAME.search(r["question"])) for r in pos),
        "products_not_in_registry": sorted({p for r in rows for p in r["products"]
                                            if not any(p.lower() == a.lower() for v in _REG.values() for a in v["aliases"])}),
        "gold_quotes": sum(len(r["gold"]) for r in rows),
        "twin_gold_added": sum(1 for r in pos for g in r["gold"][1:] if g["doc_id"] != r["gold"][0]["doc_id"]),
    }
    print(json.dumps(tally, ensure_ascii=False))
    for e in err: print("ERROR", *e)
    print("OK" if not err else f"{len(err)} errors")
    return 1 if err else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else HERE / "dev_proto.jsonl"))
