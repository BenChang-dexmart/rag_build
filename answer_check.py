"""Generation-1 items 6-8 (MILESTONES): deterministic answer checks on step-1 claims. No LLM, no network.

check(claims, package, setting=..., g1a_record=..., lookup_index=...) -> {"ok", "codes", "failures", "parsed"}
  C1 citation, C2 support span, C3 product, C4 lookup restrictions, C5 lookup authorisation, C6 policy, C7 form.
Any failed claim fails the whole answer (no partial answers, G-3). Failure details carry codes, claim ids and the failing
tokens (for the one D9 rewrite); never question text.

What these checks cannot catch (item 8, stated in every report): co-location in one span does not prove the value answers
the asked attribute or condition; negation and unsupported paraphrase without numbers or identifiers can pass; D9 helps
only when a check fires; semantic faithfulness is judge-assessed; the judges are not independent ground truth.
"""
from __future__ import annotations

import json
import re
import sys
import unicodedata
from pathlib import Path

import retrieve as r
import tokenizer

sys.path.insert(0, str(Path(__file__).resolve().parent / "eval"))
import bv2  # noqa: E402  Benchmark-8 item 10 normaliser (_prov_forms, _alias_re): the same value forms the answer keys use

ROOT = Path(__file__).resolve().parent
SETTINGS = ("G0", "rows-context", "G1a")
KINDS = ("value", "statement")
LIMITS = ("co-location in one span does not prove that the value answers the asked attribute or condition",
          "negation and unsupported paraphrase without numbers or identifiers can pass",
          "D9 helps only when a check fires",
          "semantic faithfulness is judge-assessed, not deterministically proven",
          "the judges are useful for comparison but are not independent ground truth")  # item 8
QUOTE_MAX = 300  # item 2
# The "frozen generic-term list" of item 6 C2. BM25-5 adopted nothing, so no generic_terms.json exists; the only frozen list
# is BM25-5 item 1(b) `function_words` as written in eval/g_measure.py FW (test_answer_check pins it to that file).
# Discrepancy reported; English function words below are claude_2-side additions (grammar words only), listed as such.
GENERIC_ZH = frozenset("""什麼 甚麼 怎麼 怎樣 如何 為何 為什 哪個 哪些 哪一 哪裡 多少 幾個 是否 是不
這個 那個 這些 那些 這樣 那樣 這邊 那邊
如果 假如 要是 但是 可是 而且 或是 還是 然後 因為 所以
可以 能不 是不 請問 想問 我想 我要 我們 你們 一下 一個
的 了 嗎 呢 吧 啊""".split())
GENERIC_EN = frozenset("a an the of for to in on at by with and or is are was be its it this that what which how does do".split())
DEFAULT_WORDS = ("預設", "預設值", "出廠", "初始值", "default", "factory", "initial value")  # item 6 C4
DEFAULT_HEADERS = ("預設值", "default")
REFERENCE_HEADERS = ("參考值", "reference value")
FAMILIES = ("DEV", "M0X", "BVP", "OMSX")
REG = json.loads((ROOT / "product_registry.json").read_text("utf-8"))["products"]
ALIAS_RE = [bv2._alias_re(a) for e in REG.values() for a in e["aliases"]]
_HEXTOK = re.compile(r"(?<![0-9a-z])(?:0x([0-9a-f]{1,8})|((?=[0-9a-f]*[0-9])[0-9a-f]{3,8})h)(?![0-9a-z])")  # frozen B2 _HEX, any position
_PARAMTOK = re.compile(r"(?<![0-9a-z])p(0[1-9]|1[01])[.-]([0-9]{2})(?![0-9a-z])")
_CLAUSE = re.compile(r"(?<=[，；：、。,;:])")  # decision 16: clause bounds inside a sentence > QUOTE_MAX
_SENT = re.compile(r"(?<=[。．!?！？；;])|(?<=\.)(?=\s|$)")  # item 2: split at 。．.!?； ('.' only before space/end: keeps 0.1)


# --- normalisation ------------------------------------------------------------------------------------------------------
def norm(s: str) -> str:
    """Whitespace and B2 notation normalisation for verbatim matching: R1 normalize (NFKC, ASCII lower, markdown unescape,
    'cia 402'), hex forms -> one canonical form (0x6071 == 6071h), pNN.NN / pNN-NN -> NN-NN, whitespace runs -> one space."""
    t = tokenizer.normalize(s)
    t = _HEXTOK.sub(lambda m: f"0x{int(m[1] or m[2], 16):x}", t)
    t = _PARAMTOK.sub(lambda m: f"{m[1]}-{m[2]}", t)
    return re.sub(r"\s+", " ", t).strip()


def forms(text: str) -> dict:
    """Value forms (Benchmark-8 item 10 normaliser) plus model names (registry aliases)."""
    f = bv2._prov_forms(text or "")
    f["hex"] |= {int(m[1], 16) for m in bv2._HEX2.finditer(tokenizer.normalize(text or ""))}
    f["model"] = {i for i, rx in enumerate(ALIAS_RE) if rx.search(text or "")}
    return f


def missing_forms(need: dict, have: dict) -> list[str]:
    return [f"{k}:{v}" for k in ("hex", "param", "num", "unit", "model") for v in sorted(need[k] - have[k], key=str)]


def canon(t: str) -> str:
    """One R1 token in B2 canonical form (hex forms -> 0x..., pNN.NN -> NN-NN)."""
    if (v := r._hexval(t)) is not None:
        return f"0x{v:x}"
    if m := r._PARAM_TOK.fullmatch(t):
        return f"{m[1]}-{m[2]}"
    return t


def toks(text: str) -> set[str]:
    return {canon(t) for t in tokenizer.tokenize(text or "")}


def content_terms(text: str) -> list[str]:
    """R1 tokens (B2 canonical) minus the generic-term list (zh: BM25-5 function words; en: grammar words), in order, unique."""
    out = []
    for t in map(canon, tokenizer.tokenize(text or "")):
        if t not in GENERIC_ZH and t not in GENERIC_EN and t not in out:
            out.append(t)
    return out


def has_value(text: str, value: str) -> bool:
    """`value` is stated in `text`: every value form it has occurs there; a value with no numeric / identifier form must
    occur as a normalised substring."""
    v = forms(value)
    if any(v[k] for k in ("hex", "param", "num", "model")) or v["unit"]:
        return not missing_forms(v, forms(text))
    return bool(norm(value)) and norm(value) in norm(text)


def cell_value(cell: str, value: str, unit: str | None) -> bool:
    """Decision 16: `value` (with or without its unit) is the whole content of the table cell."""
    c = _whole(cell)
    want = {_whole(value)} | ({_whole(f"{value}{unit}"), _whole(f"{value} {unit}")} if unit else set())
    return bool(c) and c in want


# --- bodies (item 2 / C2): chunk text segments, lookup row_text -----------------------------------------------------------
def segments(body: str) -> list[dict]:
    """Decision 16 (2026-10-29): the quotable units are one whole line, one whole sentence, one whole markdown table row,
    and - only inside a sentence longer than QUOTE_MAX characters - one whole clause bounded by ，；：、。,;: or the sentence
    ends. Table rows carry their table's header cells and own cells."""
    out, tabs = [], {}
    import lookup as L
    for tb in L.tables(body):
        head = L.split_row(tb["header"])
        for row in tb["rows"]:
            tabs[row] = head
    for line in body.split("\n"):
        if not line.strip():
            continue
        if line.startswith("|"):
            if line in tabs:
                out.append({"kind": "row", "text": line, "header": tabs[line], "cells": L.split_row(line)})
            elif not re.match(r"^\|[\s:\-|]+\|\s*$", line):
                out.append({"kind": "line", "text": line})
            continue
        out.append({"kind": "line", "text": line})
        sents = [x for x in _SENT.split(line) if x.strip()]
        out += [{"kind": "sentence", "text": x} for x in sents if x.strip() != line.strip()]
        for x in sents:
            if len(x.strip()) > QUOTE_MAX:
                out += [{"kind": "clause", "text": k} for k in _CLAUSE.split(x) if k.strip()]
    return out


def _whole(t: str) -> str:
    """Comparison form of a whole segment: norm, outer table pipes, a leading list / heading marker and trailing
    punctuation dropped (the quote may omit them; it may not cut inside the segment)."""
    t = norm(t)
    t = t.strip("|").strip() if t.startswith("|") else re.sub(r"^(#+|[-*•]|\d+[.)])\s+", "", t)
    return re.sub(r"[。．.!?！？；;，,：:、\s]+$", "", t).strip()


def find_segment(quote: str, body: str) -> dict | None:
    """The body segment the quote equals as a whole (after normalisation); a table row is preferred over a line."""
    q = _whole(quote)
    if not q:
        return None
    hits = [s for s in segments(body) if _whole(s["text"]) == q]
    return next((s for s in hits if s["kind"] == "row"), hits[0] if hits else None)


# --- lookup helpers (G1a) -----------------------------------------------------------------------------------------------
def is_lookup_id(cid: str) -> bool:
    return "#t" in cid


def qualification(rec: dict, match: str) -> str:
    """Item 6 C4: the qualification built deterministically from the record's own fields (never the model's condition)."""
    return f"{' > '.join(rec['section_path'])}；{rec['table_id']}；{rec['applicability']['label']}；{match}"


def _index(package: dict, lookup_index):
    import lookup as L
    import package2 as P2
    ix = lookup_index or P2.index()
    want = ((package.get("trace") or {}).get("lookup") or {}).get("lookup_jsonl_sha256")
    if want and ix.meta["lookup_jsonl_sha256"] != want:
        raise SystemExit("lookup.jsonl differs from the one the package was built with (lookup_jsonl_sha256)")
    return ix


# --- the check -------------------------------------------------------------------------------------------------------------
def parse(obj_or_text):
    if isinstance(obj_or_text, dict):
        return obj_or_text, None
    try:
        o = json.loads(obj_or_text)
    except (TypeError, ValueError):
        return None, "C7_PARSE"
    return (o, None) if isinstance(o, dict) else (None, "C7_PARSE")


def _shape(o: dict) -> list[str]:
    """C7: the item 2 shape (constrained decoding should guarantee it; checked anyway)."""
    bad = []
    if o.get("status") not in ("answer", "insufficient") or o.get("lang") not in ("zh", "en") or not isinstance(o.get("claims"), list):
        return ["top-level status / lang / claims"]
    for c in o["claims"]:
        if not isinstance(c, dict) or c.get("kind") not in KINDS or not isinstance(c.get("id"), str):
            bad.append("claim id / kind")
            continue
        for k in ("evidence", "support"):
            if not isinstance(c.get(k), list):
                bad.append(f"{c['id']}: {k}")
        if any(not isinstance(s, dict) or not isinstance(s.get("id"), str) or not isinstance(s.get("quote"), str)
               for s in c.get("support") or []):
            bad.append(f"{c['id']}: support entries")
        for k in ("attribute", "text"):
            if not isinstance(c.get(k), str):
                bad.append(f"{c['id']}: {k}")
        lf = c.get("lookup_field")
        if lf is not None and not (isinstance(lf, dict) and isinstance(lf.get("header"), str) and isinstance(lf.get("index"), int)):
            bad.append(f"{c['id']}: lookup_field")
    return bad


def check(obj_or_text, package: dict, *, setting: str = "G0", g1a_record: dict | None = None, lookup_index=None) -> dict:
    """Items 6 C1-C7 over a schema_version 2 package. Returns ok, sorted codes, failures, parsed object."""
    if setting not in SETTINGS:
        raise ValueError(setting)
    if package.get("schema_version") != 2:
        raise ValueError("Generation-1 reads schema_version 2 packages only")
    v = package["answer_view"]
    fails: list[dict] = []

    def fail(code, claim=None, detail=""):
        fails.append({"code": code, "claim": claim, "detail": detail})

    if v["decision"]["final"] != "PASS":  # C6: the generator is never called on a non-PASS package (asserted upstream too)
        fail("C6_NOT_PASS")
    o, perr = parse(obj_or_text)
    if perr:
        fail(perr)
        return _result(fails, None)
    for b in _shape(o):
        fail("C7_SHAPE", None, b)
    if fails:
        return _result(fails, o)
    import generate  # lang rule lives with the contract
    if o["lang"] != generate.lang_of(v["question"]):
        fail("C7_LANG", None, f"want {generate.lang_of(v['question'])}")
    ids = [c["id"] for c in o["claims"]]
    if len(set(ids)) != len(ids):
        fail("C7_DUP_ID")
    if o["status"] == "answer" and not o["claims"]:
        fail("C6_ANSWER_NO_CLAIM")
    if o["status"] == "insufficient" and o["claims"]:
        fail("C6_INSUFFICIENT_WITH_CLAIMS")
    if o["status"] == "insufficient":
        return _result(fails, o)
    ev = {e["chunk_id"]: e for e in v["evidence"]}
    rows = {x["record_id"]: x for x in v.get("lookup", [])}
    allowed = set(v["citations"])
    ix = None
    lookup_claims = []

    def ix_get():
        nonlocal ix
        if ix is None:
            ix = _index(package, lookup_index)
        return ix
    for c in o["claims"]:
        cid = c["id"]
        evid, sup = c["evidence"], c["support"]
        # C1 citation
        if not evid:
            fail("C1_NO_EVIDENCE", cid)
        if any(e not in allowed for e in evid):
            fail("C1_NOT_IN_CITATIONS", cid, ", ".join(e for e in evid if e not in allowed))
        if not sup:
            fail("C1_NO_SUPPORT", cid)
        if any(s["id"] not in evid for s in sup):
            fail("C1_SUPPORT_NOT_IN_EVIDENCE", cid)
        is_lk = any(is_lookup_id(e) for e in evid) or c.get("lookup_field") is not None
        if is_lk:
            lookup_claims.append(c)
        # C5 authorisation (before C2 / C4 so a blocked claim says why)
        if is_lk:
            if setting != "G1a":
                fail("C5_LOOKUP_NOT_ALLOWED", cid, setting)
            elif not g1a_valid(g1a_record, package):
                fail("C5_NO_VALID_G1A", cid)
            elif any(is_lookup_id(e) and e not in g1a_record["record_ids"] for e in evid):
                fail("C5_RECORD_NOT_AUTHORISED", cid)
        # C2 support spans
        quotes = []
        for s in sup:
            q = s["quote"]
            if "\n" in q or len(q) > QUOTE_MAX:
                fail("C2_QUOTE_FORM", cid, "one line / sentence / row, <= 300 characters")
                continue
            if s["id"] in ev:
                seg = find_segment(q, ev[s["id"]]["text"])
                if seg is None:
                    fail("C2_QUOTE_NOT_IN_BODY", cid, s["id"])
                    continue
                quotes.append((s, seg))
            elif s["id"] in rows:
                if norm(q) != norm(rows[s["id"]]["row_text"]):
                    fail("C2_LOOKUP_QUOTE_NOT_ROW_TEXT", cid, s["id"])
                    continue
                quotes.append((s, None))
            else:
                fail("C2_QUOTE_NOT_IN_BODY", cid, s["id"])
        if any(f["claim"] == cid and f["code"].startswith(("C1", "C2")) for f in fails):
            pass  # spans already failed: the value / statement checks need valid quotes
        elif c["kind"] == "value":
            _check_value(c, quotes, fail)
        else:
            have = {k: set() for k in ("hex", "param", "num", "unit", "model")}
            for s, seg in quotes:
                f = forms(s["quote"])
                for k in have:
                    have[k] |= f[k]
            miss = missing_forms(forms(c["text"]), have)
            if miss:
                fail("C2_STATEMENT_TOKEN", cid, ", ".join(miss))
        # C3 product
        _check_product(c, v, ev, rows, fail)
    if lookup_claims and setting == "G1a":
        _check_lookup(lookup_claims, rows, ix_get(), fail)
    return _result(fails, o)


def _result(fails, o):
    codes = sorted({f["code"] for f in fails})
    return {"ok": not fails, "codes": codes, "failures": fails, "parsed": o}


def _check_value(c, quotes, fail):
    cid = c["id"]
    if c.get("value") in (None, ""):
        fail("C2_VALUE_MISSING", cid)
        return
    if len(c["support"]) != 1:
        fail("C2_VALUE_ONE_QUOTE", cid, f"{len(c['support'])} quotes")  # item 2: exactly one quote carries the value
        return
    s, seg = quotes[0]
    val_unit = f"{c['value']} {c.get('unit') or ''}".strip()
    if seg is None:  # lookup record: value in the cell at lookup_field (C4 checks the cell)
        return
    if not has_value(s["quote"], c["value"]) or (c.get("unit") and not has_value(s["quote"], c["unit"])):
        fail("C2_VALUE_SPAN", cid, f"value / unit not in one quote: {val_unit}")
        return
    terms = content_terms(c["attribute"])
    if not terms:
        fail("C2_ATTRIBUTE_EMPTY", cid)
    if seg["kind"] == "row":
        head, cells = seg["header"], seg["cells"]
        # decision 16: the value equals one whole cell (a range cell supports only the full range); the unit is in that
        # same cell, in that cell's column header, or in the row's label (first) cell, e.g. `額定轉矩 (Rated Torque) [N.m]`
        hd = lambda i: head[i] if i < len(head) else ""
        lab = cells[0] if cells else ""
        cols = [i for i, cell in enumerate(cells) if cell_value(cell, c["value"], c.get("unit"))
                and (not c.get("unit") or any(has_value(x, c["unit"]) for x in (cell, hd(i), lab)))]
        if not cols:
            fail("C2_VALUE_NOT_WHOLE_CELL", cid, val_unit)
            return
        label = toks(cells[0]) if cells else set()
        ok = any(all(t in label | toks(hd(i)) for t in terms) for i in cols)
        if not ok:
            fail("C2_ATTRIBUTE_NOT_IN_ROW", cid, ", ".join(terms))
        pool = " ".join(cells + head)
    else:
        qt = toks(s["quote"])
        miss = [t for t in terms if t not in qt]
        if miss:
            fail("C2_ATTRIBUTE_NOT_IN_QUOTE", cid, ", ".join(miss))
        pool = s["quote"]
    if c.get("condition"):
        pt = toks(pool)
        miss = [t for t in content_terms(c["condition"]) if t not in pt]
        miss += missing_forms(forms(c["condition"]), forms(pool))
        if miss:
            fail("C2_CONDITION_NOT_IN_SPAN", cid, ", ".join(miss))


def _check_product(c, v, ev, rows, fail):
    cid, prod = c["id"], c.get("product")
    if prod is not None and prod not in v["products"]:
        fail("C3_PRODUCT_NOT_IN_ROUTE", cid, str(prod))
    cited = [ev[e].get("product_id") if e in ev else None for e in c["evidence"] if e in ev or e in rows]
    named = {p for p in cited if p}
    if prod is not None:
        if any(p and p != prod for p in cited):
            fail("C3_OTHER_PRODUCT_CITED", cid)
        if cited and not named:
            fail("C3_PRODUCT_ON_PROTOCOL_ONLY", cid)  # protocol documents do not say which PJI product they apply to
    elif named and not (len(named) == 1 and set(v["products"]) == named and len(v["products"]) == 1):
        fail("C3_NULL_PRODUCT_CITES_PRODUCT", cid)


def _check_lookup(claims, rows, ix, fail):
    import lookup as L
    seen = {}
    for c in claims:
        cid = c["id"]
        recs = [e for e in c["evidence"] if is_lookup_id(e)]
        if not c.get("qualified"):
            fail("C4_UNQUALIFIED", cid)
        lf = c.get("lookup_field")
        if lf is None:
            fail("C4_NO_LOOKUP_FIELD", cid)
            continue
        codes = {k for e in recs for k in rows.get(e, {}).get("claim_restrictions", [])}
        if codes & {"VALUE_CONFLICT", "CONTEXT_VARIANTS"} and len(recs) != 1:
            fail("C4_VARIANTS_ONE_RECORD", cid)
        if "APPLICABILITY_UNRESOLVED" in codes and c.get("product") is not None:
            fail("C4_APPLICABILITY_UNRESOLVED", cid)
        for e in recs:
            rec = ix.by_id.get(e)
            if rec is None:
                fail("C4_RECORD_MISSING", cid, e)
                continue
            cells = rec["cells"]
            i = lf["index"]
            # header = the record's label at that index, or the verbatim table_header label there (Lookup-1.1 splits the
            # merged T10 `Object Description` header in record labels only; the generator may see either form)
            verbatim = L.split_row(rec["table_header"]) if rec.get("table_header") else []
            if not (0 <= i < len(cells)) or lf["header"] not in {cells[i][0], verbatim[i] if i < len(verbatim) else None}:
                fail("C4_FIELD_NOT_IN_RECORD", cid, f"{lf['header']}@{i}")
                continue
            if c["kind"] == "value" and not has_value(cells[i][1], c.get("value") or ""):
                fail("C4_VALUE_NOT_IN_CELL", cid)
            hd = unicodedata.normalize("NFKC", lf["header"]).lower()
            words = f"{c.get('attribute') or ''} {c.get('text') or ''}".lower()
            if any(w in words for w in DEFAULT_WORDS) and not any(h in hd for h in DEFAULT_HEADERS):
                fail("C4_DEFAULT_NOT_DEFAULT_COLUMN", cid, lf["header"])
            if any(h in hd for h in REFERENCE_HEADERS) and any(w in words for w in DEFAULT_WORDS):
                fail("C4_REFERENCE_AS_DEFAULT", cid)
            cond = c.get("condition") or ""
            fam = rec["applicability"]["drive_family"]
            named = {f for f in FAMILIES if re.search(rf"(?<![A-Za-z0-9]){f}(?![A-Za-z0-9])", cond, re.I)}
            if named - ({fam} if fam else set()):
                fail("C4_CONDITION_OTHER_FAMILY", cid, ", ".join(sorted(named)))
            secs = set(re.findall(r"(?<![0-9.])(\d{1,2}(?:\.\d{1,2}){1,3})(?![0-9])", cond))
            own = {".".join(p.split()[0].split(".")[:k]) for p in rec["section_path"] for k in range(1, 5)}
            if any(s not in own for s in secs if not _is_number_value(s, c)):
                fail("C4_CONDITION_OTHER_SECTION", cid, ", ".join(sorted(secs - own)))
            tids = set(re.findall(r"(?<![A-Za-z0-9])T(\d{1,2})(?![0-9])", cond))
            if tids - {rec["table_id"][1:]}:
                fail("C4_CONDITION_OTHER_TABLE", cid)
            ctx = (tuple(rec["section_path"]), rec["table_id"], rec["applicability"]["label"])
            seen.setdefault(ctx, set()).add(norm(c.get("value") or ""))
    for ctx, vals in seen.items():
        if len(vals) > 1:
            fail("C4_VARIANTS_SAME_CONTEXT", None, " > ".join(ctx[0]))


def _is_number_value(s: str, c: dict) -> bool:
    """A decimal in the condition that is the claim's own value / unit is not a section number."""
    return s in (c.get("value") or "")


def g1a_valid(rec: dict | None, package: dict) -> bool:
    import g1a
    return g1a.valid(rec, package)
