#!/usr/bin/env python3
"""Validate the MVP firmware question set (decision 21 item 9).

usage: check_mvp_questions.py FILE [FILE ...]      # schema + verbatim evidence only (draft batches)
       check_mvp_questions.py --final DEV HOLDOUT  # also counts (150 = 120/15/15, doc mix, 75/75 split)
Evidence text must be a substring of `pdftotext -raw -f N -l N` of the page.
"""
import json, re, subprocess, sys, collections
from pathlib import Path

PDF = {"afs-enc": "AFS-ENC-SpecSheet_SS-01-S0201.pdf", "bvp": "BVP-SpecSheet_SS-01-S0595.pdf",
       "dev": "DEV-SpecSheet_SS-01-S0571.pdf", "elv": "ELV-UserManual_UM-01-S0177.pdf",
       "ev": "EV-UserManual_UM-01-S0271.pdf"}
PAGES = {"afs-enc": 11, "bvp": 6, "dev": 8, "elv": 44, "ev": 58}
TECH = Path("/data/Dexmart/rag/tech file")
GATE = {"value": "PASS", "meaning": "PASS", "setup": "PASS", "clarify": "CLARIFY", "abstain": "ABSTAIN"}
KEYS = {"id", "question", "product", "category", "expected_gate", "answer_key", "evidence", "conflict", "notes"}
WANT_CAT = {"value": 72, "meaning": 30, "setup": 18, "clarify": 15, "abstain": 15}
WANT_DOC = {"afs-enc": 18, "bvp": 14, "dev": 18, "elv": 32, "ev": 38}
_cache = {}


def page(doc, n):
    if (doc, n) not in _cache:
        _cache[(doc, n)] = subprocess.run(
            ["pdftotext", "-raw", "-f", str(n), "-l", str(n), str(TECH / PDF[doc]), "-"],
            capture_output=True, text=True, check=True).stdout
    return _cache[(doc, n)]


def check_row(r):
    e = []
    if set(r) != KEYS:
        return [f"keys {sorted(set(r) ^ KEYS)}"]
    if not re.fullmatch(r"(mvp|w[a-z0-9]+)-\d{3}", str(r["id"])): e.append("bad id")  # w*- = draft batches
    if r["category"] not in GATE: e.append("bad category")
    elif r["expected_gate"] != GATE[r["category"]]: e.append("gate/category mismatch")
    q = r["question"]
    if not isinstance(q, str) or not q.strip(): e.append("empty question")
    elif not re.search(r"[一-鿿]", q): e.append("question not Chinese")
    if r["category"] == "clarify":
        if r["product"] is not None: e.append("product must be null")
    elif r["product"] not in PDF: e.append("bad product")  # abstain names a product too
    if not isinstance(r["answer_key"], str) or not r["answer_key"].strip(): e.append("empty answer_key")
    ev = r["evidence"]
    if not isinstance(ev, list): return e + ["evidence not list"]
    if r["category"] == "abstain" and ev: e.append("abstain must have empty evidence")
    if r["category"] in ("value", "meaning", "setup") and not ev: e.append("no evidence")
    if r["category"] == "clarify" and len({x.get("doc_id") for x in ev if isinstance(x, dict)}) < 2:
        e.append("clarify needs evidence from >=2 docs")
    for x in ev:
        if not isinstance(x, dict) or set(x) != {"doc_id", "page", "text"}: e.append("bad evidence item"); continue
        d, p, t = x["doc_id"], x["page"], x["text"]
        if d not in PDF or not isinstance(p, int) or not 1 <= p <= PAGES[d]: e.append(f"bad doc/page {d} {p}"); continue
        if len(t) < 8: e.append("evidence <8 chars")
        elif t not in page(d, p): e.append(f"NOT VERBATIM {d} p{p}: {t[:30]}")
    if r["category"] in ("value", "meaning", "setup") and not any(x.get("doc_id") == r["product"] for x in ev if isinstance(x, dict)):
        e.append("no evidence from product doc")
    c = r["conflict"]
    if c is not None and not re.fullmatch(r"A\d{2}", str(c)): e.append("bad conflict id")
    if not isinstance(r["notes"], str): e.append("notes not str")
    return e


def load(f):
    rows = []
    for i, line in enumerate(Path(f).read_text(encoding="utf-8").splitlines(), 1):
        if line.strip():
            try: rows.append(json.loads(line))
            except Exception as ex: print(f"{f}:{i} bad json {ex}"); rows.append({})
    return rows


def main(argv):
    final = "--final" in argv
    files = [a for a in argv if a != "--final"]
    bad, allrows = 0, []
    for f in files:
        rows = load(f)
        for r in rows:
            errs = check_row(r) if r else ["unparseable"]
            for m in errs: print(f"{f} {r.get('id')}: {m}"); bad += 1
        allrows.append(rows)
    flat = [r for rows in allrows for r in rows]
    ids = [r.get("id") for r in flat]
    if len(ids) != len(set(ids)): print("duplicate ids"); bad += 1
    qs = [r.get("question") for r in flat]
    if len(qs) != len(set(qs)): print("duplicate questions"); bad += 1
    if final:
        if any(not str(i).startswith("mvp-") for i in ids): print("final ids must be mvp-NNN"); bad += 1
        if len(allrows) != 2: sys.exit("--final needs DEV HOLDOUT")
        cat = collections.Counter(r["category"] for r in flat)
        if dict(cat) != WANT_CAT: print("category counts", dict(cat), "want", WANT_CAT); bad += 1
        doc = collections.Counter(r["product"] for r in flat if r["category"] in ("value", "meaning", "setup"))
        if dict(doc) != WANT_DOC: print("doc counts", dict(doc), "want", WANT_DOC); bad += 1
        if tuple(len(x) for x in allrows) != (75, 75): print("split sizes", [len(x) for x in allrows]); bad += 1
    print(f"{len(flat)} rows, {bad} problems -> {'PASS' if not bad else 'FAIL'}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
