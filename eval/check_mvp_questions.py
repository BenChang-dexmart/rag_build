#!/usr/bin/env python3
"""Validate the corpus_v3 question bank (decision 22.6).

usage: check_mvp_questions.py [--quiet] FILE [FILE ...]        # schema + evidence checks (draft batches)
       check_mvp_questions.py [--quiet] --final DEV HOLDOUT    # + ids mvp3-NNN, 150/150, combined counts per lang
       check_mvp_questions.py --list-conflicts                 # every C3 id with item, zh/en doc + pages
--quiet prints only file, id and a short error code (no question/answer/notes/evidence text).
"""
import json, re, sys, unicodedata, collections
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import retrieve  # noqa: E402  NOTE_RX and the [原印 …] printed reading, shared with mvp_index.ws / mvp4

ROOT = Path(__file__).resolve().parent.parent / "corpus_v3"
DOCS = json.loads((ROOT / "docs.json").read_text(encoding="utf-8"))["docs"]
GATE = {"value": "PASS", "meaning": "PASS", "setup": "PASS", "clarify": "CLARIFY", "abstain": "ABSTAIN"}
KEYS = {"id", "lang", "question", "product", "category", "expected_gate", "answer_key", "evidence", "conflict", "abstain_terms", "notes"}
WANT = {"value": 72, "meaning": 30, "setup": 18, "clarify": 15, "abstain": 15}  # combined, per lang
CJK = re.compile(r"[㐀-鿿豈-﫿]")
QUIET = False
_pages, _src = {}, {}


def ws(s):  # same as mvp_index.ws, plus NFC
    s = retrieve.NOTE_RX.sub("", s)  # inline notes are not manual text
    return " ".join(unicodedata.normalize("NFC", s).replace("<br>", " ").replace("|", " ").split())


def src(doc):
    if doc not in _src: _src[doc] = (ROOT / "src" / f"{doc}.md").read_text(encoding="utf-8")
    return _src[doc]


def page(doc, n):  # normalised text between `<!-- page n -->` and the next page marker
    if (doc, n) not in _pages:
        m = re.search(rf"^<!-- page {n} -->\n(.*?)(?=^<!-- page \d+ -->|\Z)", src(doc), re.S | re.M)
        _pages[(doc, n)] = ws(retrieve.with_printed(m.group(1))) if m else ""  # [原印 X]: corrected or printed reading
    return _pages[(doc, n)]


def conflicts():  # {"C3-pair-NN": (item, pair, zh_pages, en_pages)} parsed from CONFIRM.md section 3
    txt = (ROOT / "CONFIRM.md").read_text(encoding="utf-8").split("## 3. 中英版數值不一致", 1)[1]
    out, pair, n = {}, None, 0
    for line in txt.splitlines():
        if line.startswith("## "): break
        m = re.match(r"### (\S+) zh/en", line)
        if m: pair, n = m[1], 0; continue
        if pair and line.startswith("|"):
            c = [x.strip() for x in line.strip().strip("|").split("|")]
            if c[0] == "item" or set(line) <= set("|-: "): continue
            n += 1
            pg = lambda s: [int(x) for x in re.findall(r"\d+", s)]
            out[f"C3-{pair}-{n:02d}"] = (c[0], pair, pg(c[1]), pg(c[3]))
    return out


def check_row(r, conf):
    e = []
    if not isinstance(r, dict) or set(r) != KEYS:
        return [f"KEYS {sorted(set(r) ^ KEYS)}" if isinstance(r, dict) else "UNPARSEABLE"]
    cat, lang, prod, ev = r["category"], r["lang"], r["product"], r["evidence"]
    if not re.fullmatch(r"q(?:[36789]|10)[a-z0-9]+-\d{3}|mvp3-\d{3}", str(r["id"])): e.append("BAD_ID")
    if lang not in ("zh", "en"): e.append("BAD_LANG")
    if cat not in GATE: e.append("BAD_CATEGORY")
    elif r["expected_gate"] != GATE[cat]: e.append("GATE_MISMATCH")
    q = r["question"]
    if not isinstance(q, str) or not q.strip(): e.append("EMPTY_QUESTION")
    elif lang in ("zh", "en") and bool(CJK.search(q)) != (lang == "zh"): e.append("LANG_MISMATCH")
    if not isinstance(r["answer_key"], str) or not r["answer_key"].strip(): e.append("EMPTY_ANSWER_KEY")
    if not isinstance(r["notes"], str): e.append("NOTES_NOT_STR")
    if cat == "clarify":
        if prod is not None: e.append("PRODUCT_NOT_NULL")
    elif cat in GATE and not any(d["product_id"] == prod for d in DOCS.values()): e.append("BAD_PRODUCT")
    if not isinstance(ev, list): return e + ["EVIDENCE_NOT_LIST"]
    ok = []  # doc ids of well-formed evidence items
    for x in ev:
        if not isinstance(x, dict) or set(x) != {"doc_id", "page", "text"}: e.append("BAD_EVIDENCE_ITEM"); continue
        d, p, t = x["doc_id"], x["page"], x["text"]
        if d not in DOCS or not isinstance(p, int) or isinstance(p, bool) or not 1 <= p <= DOCS[d]["pages"]:
            e.append(f"BAD_DOC_PAGE {d} p{p}"); continue
        if not isinstance(t, str) or len(t) < 8: e.append(f"SHORT_TEXT {d} p{p}"); continue
        ok.append(d)
        if re.search(r"(^|\n)\s*#{1,6} |<!--", t): e.append(f"MARKUP {d} p{p}")  # build.py rewrites headings and drops fig markers
        if ws(t) not in page(d, p): e.append(f"NOT_VERBATIM {d} p{p}" + ("" if QUIET else f": {t[:40]!r}"))
    pd = lambda d: DOCS[d]["product_id"]
    if cat in ("value", "meaning", "setup"):
        if not ev: e.append("NO_EVIDENCE")
        elif prod and not any(pd(d) == prod for d in ok): e.append("NO_PRODUCT_EVIDENCE")
        elif prod and any(v["product_id"] == prod and v["language"] == lang for v in DOCS.values()) \
                and not any(pd(d) == prod and DOCS[d]["language"] == lang for d in ok): e.append("NO_LANG_EVIDENCE")
    elif cat == "clarify":
        if len({pd(d) for d in ok}) < 2: e.append("CLARIFY_NEEDS_2_PRODUCTS")
    elif cat == "abstain":
        if ev: e.append("ABSTAIN_HAS_EVIDENCE")
        t = r["abstain_terms"]
        if not isinstance(t, list) or len(t) < 2 or not all(isinstance(s, str) and s.strip() for s in t): e.append("BAD_ABSTAIN_TERMS")
        else:
            docs = [d for d, v in DOCS.items() if v["product_id"] == prod]
            for i, s in enumerate(t, 1):
                n = sum(ws(src(d)).lower().count(ws(s).lower()) for d in docs)
                if n: e.append(f"ABSTAIN_HIT term#{i} n={n}" + ("" if QUIET else f" {s[:40]!r}"))
    c = r["conflict"]
    if c is not None:
        if not isinstance(c, str) or c not in conf: e.append("BAD_CONFLICT")
        else:
            _, pair, zp, ep = conf[c]
            if cat != "value": e.append("CONFLICT_NOT_VALUE")
            if not any(x["doc_id"] == f"{pair}-zh" and x["page"] in zp for x in ev if isinstance(x, dict) and "page" in x): e.append("CONFLICT_NO_ZH_EVIDENCE")
            if not any(x["doc_id"] == f"{pair}-en" and x["page"] in ep for x in ev if isinstance(x, dict) and "page" in x): e.append("CONFLICT_NO_EN_EVIDENCE")
    return e


def load(f):
    rows = []
    for i, line in enumerate(Path(f).read_text(encoding="utf-8").splitlines(), 1):
        if line.strip():
            try: rows.append(json.loads(line))
            except Exception: print(f"{f}:{i} BAD_JSON"); rows.append(None)
    return rows


def main(argv):
    global QUIET
    QUIET = "--quiet" in argv
    conf = conflicts()
    if "--list-conflicts" in argv:
        for k, (item, pair, zp, ep) in conf.items(): print(f"{k}\t{item}\tzh {pair}-zh p{zp}\ten {pair}-en p{ep}")
        return 0
    final = "--final" in argv
    files = [a for a in argv if not a.startswith("--")]
    if final and len(files) != 2: sys.exit("--final needs DEV HOLDOUT")
    bad, per = 0, []
    for f in files:
        rows = load(f); per.append(rows)
        for r in rows:
            for m in (check_row(r, conf) if r is not None else ["UNPARSEABLE"]):
                print(f"{f} {r.get('id') if r else '?'} {m}"); bad += 1
    flat = [r for rows in per for r in rows if isinstance(r, dict)]
    for key, code in (("id", "DUP_ID"), ("question", "DUP_QUESTION")):
        for v, n in collections.Counter(r.get(key) for r in flat).items():
            if n > 1: print(f"{code} {v if key == 'id' or not QUIET else '#'} x{n}"); bad += 1
    if final:
        if any(not re.fullmatch(r"mvp3-\d{3}", str(r.get("id"))) for r in flat): print("FINAL_BAD_ID"); bad += 1
        if [len(x) for x in per] != [150, 150]: print("FINAL_SIZES", [len(x) for x in per]); bad += 1
        cnt = lambda rows: collections.Counter((r.get("lang"), r.get("category")) for r in rows if isinstance(r, dict))
        both = cnt(flat)
        for lang in ("zh", "en"):
            got = {c: both[(lang, c)] for c in WANT}
            if got != WANT: print(f"FINAL_COUNTS {lang}", got, "want", WANT); bad += 1
        if any(abs(cnt(per[0])[k] - cnt(per[1])[k]) > 1 for k in set(cnt(per[0])) | set(cnt(per[1]))): print("FINAL_DEV_HOLDOUT_MISMATCH", dict(cnt(per[0])), dict(cnt(per[1]))); bad += 1
        prim = collections.Counter(r["evidence"][0]["doc_id"] for r in flat
                                   if r.get("category") in ("value", "meaning", "setup") and r.get("evidence") and isinstance(r["evidence"][0], dict))
        print("primary-evidence docs:", dict(sorted(prim.items())))
    print(f"{len(flat)} rows, {bad} problems -> {'PASS' if not bad else 'FAIL'}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
