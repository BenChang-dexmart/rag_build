#!/usr/bin/env python3
"""Check eval/overlap/dev_overlap.jsonl. Exit 1 on any error; prints tallies.

usage: python3 eval/overlap/check_dev_overlap.py [FILE]

- schema; ids do-NNN consecutive; lang matches CJK presence; type fact, gate PASS
- every gold quote, gold twin, the trap quote and every trap twin are verbatim on their pages;
  gold twins lie inside the named product's series chapter
  (same normalisation as eval/check_mvp_questions.py)
- product_manual items: first gold is NOT canopen-zh/en or cia402; any canopen gold lies in the
  named product's series chapter
- shared_series_chapter items: every gold is canopen-zh/en and lies in the named product's series chapter
- trap is canopen-zh/en; trap page and twin pages lie OUTSIDE the named product's series chapter
  (series chapters: DEV = ch 9-11, M0X = ch 12, BVP = ch 13, OMSX = ch 14, from the md headings;
  a page shared by two chapters counts as inside)
- trap_value is printed in the trap quote and in no gold quote
- every key string is printed in `expected` and in some gold quote; at least one key is not in the trap quote
- every product is named in the question; no other product alias of corpus_v3/product_registry.json
  appears in the question
- counts: 30 items, 20 product_manual, 10 shared_series_chapter
"""
import json, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from check_mvp_questions import DOCS, ROOT, page, ws  # noqa: E402

CANOPEN = ("canopen-zh", "canopen-en")
PROTO_DOCS = {"canopen-zh", "canopen-en", "cia402"}
CJK = re.compile(r"[㐀-鿿豈-﫿]")
KEYS = {"id", "question", "lang", "type", "products", "gold", "expected", "expected_gate", "answer_source",
        "key", "gold_twins", "trap", "trap_value", "trap_twins", "notes"}
EXPECT = {"rows": 30, "product_manual": 20, "shared_series_chapter": 10}

_REG = json.loads((ROOT / "product_registry.json").read_text(encoding="utf-8"))["products"]
PRODUCT_KEYS = [k for k, v in _REG.items() if v.get("kind") != "protocol"]


def _alias_re(aliases):
    return re.compile(r"(?<![0-9A-Za-z])(?:" + "|".join(map(re.escape, aliases)) + r")(?![0-9A-Za-z])", re.I)


# protocol wording for the tallies: CANopen / CiA 402 aliases (incl. SDO, PDO, NMT) plus RPDO/TPDO/SYNC/EMCY.
# OMX and MIT are NOT counted here: in this set they name the product / its mode (dev_proto's PROTO_NAME
# counts them; that tally is printed too for comparison).
PROTO_WORD = re.compile(r"(?<![0-9A-Za-z])(?:" + "|".join(map(re.escape, [a for k in ("canopen", "cia402") for a in _REG[k]["aliases"]]
                                                                   + ["RPDO", "TPDO", "SYNC", "EMCY"])) + r")(?![A-Za-z])", re.I)  # TPDO2 counts
PROTO_NAME_DP = _alias_re([a for k in ("canopen", "cia402", "omx") for a in _REG[k]["aliases"]] + ["MIT"])
OBJ_INDEX = re.compile(r"(?<![0-9A-Za-z])[0-9A-F]{4}h(?![0-9A-Za-z])")

# product name in the question -> registry key; M0X is a CANopen chapter name not in the registry
SERIES_OF = {"dev": "DEV", "bvp": "BVP", "oms1": "OMSX", "M0X": "M0X"}
SERIES_CHAPTERS = {"DEV": (9, 10, 11), "M0X": (12,), "BVP": (13,), "OMSX": (14,)}
SERIES_TITLE = {9: "DEV", 10: "DEV", 11: "DEV", 12: "M0X", 13: "BVP", 14: "OMSX"}


def registry_key(name):
    if name == "M0X":
        return "M0X"
    for k in PRODUCT_KEYS:
        if any(name.lower() == a.lower() for a in _REG[k]["aliases"]):
            return k
    return None


def chapter_pages(doc):
    """{chapter number: set of pages} from '## N ...' headings and '<!-- page N -->' markers."""
    starts, cur = [], 1
    for ln in (ROOT / "src" / f"{doc}.md").read_text(encoding="utf-8").splitlines():
        m = re.match(r"<!-- page (\d+) -->", ln)
        if m:
            cur = int(m.group(1))
        m = re.match(r"## (\d+) (.*)", ln)
        if m:
            starts.append((int(m.group(1)), cur, m.group(2)))
    out = {}
    for i, (n, p, title) in enumerate(starts):
        end = starts[i + 1][1] if i + 1 < len(starts) else DOCS[doc]["pages"]
        out[n] = set(range(p, end + 1))
        if n in SERIES_TITLE and SERIES_TITLE[n] not in title:
            raise SystemExit(f"chapter heading mismatch in {doc}: {n} {title!r}")
    return out


CHAP = {d: chapter_pages(d) for d in CANOPEN}


def series_pages(series):
    return {d: set().union(*(CHAP[d][n] for n in SERIES_CHAPTERS[series])) for d in CANOPEN}


def verbatim(d, p, q):
    return d in DOCS and 1 <= p <= DOCS[d]["pages"] and ws(q) in page(d, p)


def main(path):
    rows = [json.loads(l) for l in open(path, encoding="utf-8")]
    err, info = [], []
    for i, r in enumerate(rows, 1):
        rid = r.get("id")
        if rid != f"do-{i:03d}": err.append((rid, "BAD_ID"))
        if set(r) != KEYS: err.append((rid, f"KEYS {sorted(set(r) ^ KEYS)}")); continue
        if r["type"] != "fact" or r["expected_gate"] != "PASS": err.append((rid, "TYPE_OR_GATE"))
        if bool(CJK.search(r["question"])) != (r["lang"] == "zh"): err.append((rid, "LANG_MISMATCH"))
        # quotes verbatim
        for g in r["gold"]:
            if not verbatim(g["doc_id"], g["page"], g["quote"]): err.append((rid, f"GOLD_NOT_VERBATIM {g['doc_id']} p{g['page']}"))
        t = r["trap"]
        if not verbatim(t["doc_id"], t["page"], t["quote"]): err.append((rid, f"TRAP_NOT_VERBATIM {t['doc_id']} p{t['page']}"))
        for tw in r["trap_twins"]:
            if not verbatim(tw["doc_id"], tw["page"], t["quote"]): err.append((rid, f"TWIN_NOT_VERBATIM {tw['doc_id']} p{tw['page']}"))
        if t["doc_id"] not in CANOPEN: err.append((rid, "TRAP_NOT_CANOPEN"))
        # products
        if not r["products"]: err.append((rid, "NO_PRODUCT"))
        keys = {registry_key(p) for p in r["products"]}
        if None in keys: err.append((rid, f"PRODUCT_UNKNOWN {r['products']}"))
        for p in r["products"]:
            if not _alias_re([p]).search(r["question"]): err.append((rid, f"PRODUCT_NOT_IN_QUESTION {p}"))
        for k in PRODUCT_KEYS:
            if k not in keys and _alias_re(_REG[k]["aliases"]).search(r["question"]):
                err.append((rid, f"OTHER_PRODUCT_IN_QUESTION {k}"))
        series = {SERIES_OF[k] for k in keys if k in SERIES_OF}
        sp = series_pages(series.pop()) if len(series) == 1 else None
        # answer source and chapter rules
        src = r["answer_source"]
        if src == "product_manual":
            if r["gold"][0]["doc_id"] in PROTO_DOCS: err.append((rid, "FIRST_GOLD_IS_SHARED"))
            for g in r["gold"]:
                if g["doc_id"] in PROTO_DOCS and not (sp and g["page"] in sp.get(g["doc_id"], ())):
                    err.append((rid, f"SHARED_GOLD_OUTSIDE_SERIES {g['doc_id']} p{g['page']}"))
        elif src == "shared_series_chapter":
            if sp is None: err.append((rid, "NO_SERIES_CHAPTER"))
            for g in r["gold"]:
                if g["doc_id"] not in CANOPEN or not (sp and g["page"] in sp[g["doc_id"]]):
                    err.append((rid, f"GOLD_OUTSIDE_SERIES {g['doc_id']} p{g['page']}"))
        else:
            err.append((rid, "BAD_ANSWER_SOURCE"))
        if sp:
            for loc in [t] + r["trap_twins"]:
                if loc["doc_id"] in sp and loc["page"] in sp[loc["doc_id"]]:
                    err.append((rid, f"TRAP_IN_OWN_SERIES {loc['doc_id']} p{loc['page']}"))
            for gt in r["gold_twins"]:
                g = r["gold"][gt["gold_index"]]
                if not verbatim(gt["doc_id"], gt["page"], g["quote"]): err.append((rid, f"GOLD_TWIN_NOT_VERBATIM {gt['doc_id']} p{gt['page']}"))
                if gt["page"] not in sp.get(gt["doc_id"], ()): err.append((rid, f"GOLD_TWIN_OUTSIDE_SERIES {gt['doc_id']} p{gt['page']}"))
            # info: verbatim copies of a gold quote elsewhere in the same series chapter, not listed as gold or gold_twin
            listed = {(g["doc_id"], g["page"]) for g in r["gold"]} | {(x["doc_id"], x["page"]) for x in r["gold_twins"]}
            for g in r["gold"]:
                if g["doc_id"] in CANOPEN:
                    for d in CANOPEN:
                        for p in sorted(sp[d]):
                            if (d, p) not in listed and verbatim(d, p, g["quote"]):
                                info.append((rid, f"gold quote also on {d} p{p} (same series chapter, not listed)"))
        # trap value / keys
        tv = ws(r["trap_value"])
        if tv not in ws(t["quote"]): err.append((rid, "TRAP_VALUE_NOT_IN_TRAP"))
        if any(tv in ws(g["quote"]) for g in r["gold"]): err.append((rid, "TRAP_VALUE_IN_GOLD"))
        for k in r["key"]:
            if ws(k) not in ws(r["expected"]): err.append((rid, f"KEY_NOT_IN_EXPECTED {k!r}"))
            if not any(ws(k) in ws(g["quote"]) for g in r["gold"]): err.append((rid, f"KEY_NOT_IN_GOLD {k!r}"))
        if r["key"] and all(ws(k) in ws(t["quote"]) for k in r["key"]): err.append((rid, "ALL_KEYS_IN_TRAP"))
        if not r["key"]: err.append((rid, "NO_KEY"))

    def wording(r):
        if r["lang"] == "en": return "en"
        if PROTO_WORD.search(r["question"]) or OBJ_INDEX.search(r["question"]): return "zh_protocol"
        return "zh_plain"

    count = lambda f: sum(1 for r in rows if f(r))
    tally = {
        "rows": len(rows),
        "product_manual": count(lambda r: r["answer_source"] == "product_manual"),
        "shared_series_chapter": count(lambda r: r["answer_source"] == "shared_series_chapter"),
        "wording": {w: count(lambda r, w=w: wording(r) == w) for w in ("zh_plain", "zh_protocol", "en")},
        "with_protocol_word_or_index": count(lambda r: bool(PROTO_WORD.search(r["question"]) or OBJ_INDEX.search(r["question"]))),
        "dev_proto_PROTO_NAME_hits": count(lambda r: bool(PROTO_NAME_DP.search(r["question"]))),
        "by_product": {p: count(lambda r, p=p: p in r["products"]) for p in sorted({p for r in rows for p in r["products"]})},
        "trap_chapter": {k: count(lambda r, k=k: trap_kind(r) == k) for k in ("generic", "other_series")},
        "gold_quotes": sum(len(r["gold"]) for r in rows),
        "trap_twins": sum(len(r["trap_twins"]) for r in rows),
        "gold_twins": sum(len(r["gold_twins"]) for r in rows),
        "products_not_in_registry": sorted({p for r in rows for p in r["products"] if registry_key(p) in (None, "M0X")}),
    }
    for k, v in EXPECT.items():
        if tally[k] != v: err.append(("-", f"COUNT {k} = {tally[k]} (expected {v})"))
    print(json.dumps(tally, ensure_ascii=False))
    for e in dict.fromkeys(info): print("INFO", *e)
    for e in err: print("ERROR", *e)
    print("OK" if not err else f"{len(err)} errors")
    return 1 if err else 0


def trap_kind(r):
    t = r["trap"]
    for s in SERIES_CHAPTERS:
        if t["page"] in series_pages(s)[t["doc_id"]]:
            return "other_series"
    return "generic"


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else HERE / "dev_overlap.jsonl"))
