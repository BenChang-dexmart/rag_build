"""Lookup-1 (MILESTONES) Evidence Package version 2: wraps package.build() unchanged and attaches the lookup rows from
lookup.py as a separate, authoritative evidence kind (never ranked, never fused, never displacing document evidence).

package.py stays byte-unchanged; version 1 consumers there reject version 2 by their schema_version check. The Gate stays
G0: lookup never changes pre_ans, base or final; a package with rows is labelled scope "documents" (item 16).
  python3 package2.py --replay-dev            -> eval/results/Lookup1_off_dev.json (lookup off)
  python3 package2.py --replay-dev --lookup   -> eval/results/Lookup1_dev.json (lookup on; also computes lookup off)
Both are byte-identical on re-run; no question text is stored.
"""
from __future__ import annotations

import argparse
import collections
import json
import re
import sys
from pathlib import Path

import gpu
import llm1
import lookup as L
import package as P
import retrieve as r

ROOT = r.ROOT
SCHEMA_VERSION = 2
OUT_OFF = ROOT / "eval" / "results" / "Lookup1_off_dev.json"
OUT_ON = L.DEV_ON
LOOKUP_DEFAULT = False  # item 18 (g): DEV ACCEPTED keeps lookup off; ADOPTED needs item 9 at 10 / 10 plus claude_2's decision
LOOKUP_VIEW_KEYS = ("record_id", "kind", "matched_key", "requested_key", "match", "table_header", "row_text", "section_path",
                    "title", "version", "applicability", "applicability_resolved", "chunk_id", "pages", "page_granularity",
                    "claim_restrictions")  # item 13: allow-listed fields only (no typed views, scores or trigger internals)
LOOKUP_WARNINGS = ("LOOKUP_NO_RECORD", "LOOKUP_MULTI_FAMILY", "LOOKUP_CONTEXT_VARIANTS", "LOOKUP_VALUE_CONFLICT",
                   "LOOKUP_TRUNCATED", "ANS_BINDING_STALE")  # item 13, appended after the version 1 warnings in this order
CODE_WARNING = {"MULTI_FAMILY": "LOOKUP_MULTI_FAMILY", "CONTEXT_VARIANTS": "LOOKUP_CONTEXT_VARIANTS",
                "VALUE_CONFLICT": "LOOKUP_VALUE_CONFLICT", "TRUNCATED": "LOOKUP_TRUNCATED"}
TRACE_V2 = ("lookup", "lookup_binding_sha256", "full_binding_sha256", "full_ans_input_sha256")  # trace fields version 2 adds
DISCLOSURE = ("dev numbers are optimistic: the detector gates (item 10) were designed with the dev identifier questions visible "
              "and adjusted after the fault-finder pointed at dev cases; 未經人工核對 (apart from the 10 spot-checked rows)")
C2_KNOWN = ("bv2-045", "bv2-060", "ho2-007")  # item 18 (f): packed-value misses (choice C2)


_CACHE: dict = {"ix": None, "files": None}


def _files() -> tuple:
    return tuple((q.stat().st_mtime_ns, q.stat().st_size) if q.exists() else None for q in (L.INDEX, L.META))


def index() -> L.Index:
    """The lookup index for this process. Before every use the source digest of the current chunks is recomputed (Codex
    review B 2): a cached index is served only while it equals the chunks and index files it was loaded from; otherwise it
    is reloaded through lookup.load(), which refuses a stale index ("stale lookup index: rebuild")."""
    ix, files = _CACHE["ix"], _files()
    if ix is None or files != _CACHE["files"] or L.source_digest(r.load_chunks()) != ix.meta["lookup_source_sha256"]:
        _CACHE["ix"], _CACHE["files"] = None, None
        ix = L.load()
        _CACHE["ix"], _CACHE["files"] = ix, files
    return ix


def _current(ix: "L.Index | None") -> L.Index:
    """The index to use for one build / verify. A supplied index is checked against the current chunks' source digest
    before each use and refused on a mismatch (Codex review B2); no index supplied → index()."""
    if ix is None:
        return index()
    if L.source_digest(r.load_chunks()) != ix.meta["lookup_source_sha256"]:
        raise SystemExit("stale lookup index: rebuild")
    return ix


# --- binding and the full ANS input (item 15) -------------------------------------------------------------------------
def lookup_binding(rows: list[dict]) -> str:
    """sha256 of the ordered [record_id, record_sha256, chunk_id, source_sha256, pages]."""
    return P._sha([[x["record_id"], x["record_sha256"], x["chunk_id"], x["source_sha256"], x["pages"]] for x in rows])


def full_binding(binding_sha256: str, lookup_binding_sha256: str | None) -> str:
    """binding_sha256 when lookup is empty, else sha256 of {binding_sha256, lookup_binding_sha256}."""
    if lookup_binding_sha256 is None:
        return binding_sha256
    return P._sha({"binding_sha256": binding_sha256, "lookup_binding_sha256": lookup_binding_sha256})


def pages_text(p: list[int]) -> str:
    return f"p. {p[0]}" if p[0] == p[1] else f"pp. {p[0]}-{p[1]}"


def lookup_passage(i: int, row: dict) -> str:
    """One passage per lookup row: title and version; section_path; applicability label; table_header; row_text; pages."""
    return (f"[{i}] {row['title']} {row['version']}\n{' > '.join(row['section_path'])}\n{row['applicability']['label']}\n"
            f"{row['table_header']}\n{row['row_text']}\n{pages_text(row['pages'])}")


def full_ans_messages(question: str, evidence: list[dict], lookup_rows: list[dict]) -> list[dict]:
    """Item 15 (FF8): the LLM-1 ANS template with {{PASSAGES}} = the 6 document passages (byte-equal to ans_input) followed
    by one passage per lookup row. With no rows it is exactly llm1.ans_messages."""
    proj = P.projection(evidence)
    if not lookup_rows:
        return llm1.ans_messages(question, proj)
    docs = [f"[{i}] {c['title']} / {c.get('section_title') or ''}\n{c['text']}" for i, c in enumerate(proj[:r.GATE_N], 1)]
    tail = [lookup_passage(i, x) for i, x in enumerate(lookup_rows, len(docs) + 1)]
    user = llm1._prompt("ans_user").replace("{{QUESTION}}", question).replace("{{PASSAGES}}", "\n\n".join(docs + tail))
    return [{"role": "system", "content": llm1._prompt("ans_system")}, {"role": "user", "content": user}]


def view_row(x: dict) -> dict:
    rec = x["record"]
    return {"record_id": rec["record_id"], "kind": rec["kind"], "matched_key": x["matched_key"], "requested_key": x["requested_key"],
            "match": x["match"], "table_header": rec["table_header"], "row_text": rec["row_text"],
            "section_path": rec["section_path"], "title": rec["source"]["title"], "version": rec["source"]["version"],
            "applicability": {"label": rec["applicability"]["label"]}, "applicability_resolved": False,
            "chunk_id": rec["source"]["chunk_id"], "pages": rec["source"]["pages"],
            "page_granularity": rec["source"]["page_granularity"], "claim_restrictions": x["claim_restrictions"]}


def lookup_warnings(no_record: bool, stale: bool, vrows: list[dict]) -> list[str]:
    """The version 2 warnings, in LOOKUP_WARNINGS order."""
    codes = {c for x in vrows for c in x["claim_restrictions"]}
    on = {"LOOKUP_NO_RECORD": no_record, "ANS_BINDING_STALE": stale} | {w: c in codes for c, w in CODE_WARNING.items()}
    return [w for w in LOOKUP_WARNINGS if on.get(w)]


def _verdict_reusable(verdict: dict | None, trace: dict) -> bool:
    return bool(verdict) and verdict.get("binding_sha256") == trace["full_binding_sha256"] and \
        verdict.get("messages_sha256") == trace["full_ans_input_sha256"]


# --- builder (item 12) ------------------------------------------------------------------------------------------------
def build(question: str, backend, *, gate2: bool = False, lookup: bool = LOOKUP_DEFAULT, ix: L.Index | None = None) -> dict:
    """Item 12: package.build(question, backend, gate2=...) unchanged, then the lookup rows, schema_version 2.
    The verdict the backend gave is document-bound (stored outputs: binding_sha256 and the reconstructed ans_input_sha256);
    item 15 accept rule: reusable only on full_binding_sha256 and full_ans_input_sha256, else ANS_BINDING_STALE."""
    p = P.build(question, backend, gate2=gate2)
    v, tr = p["answer_view"], p["trace"]
    lt: dict = {"enabled": bool(lookup)}
    rows = []
    if lookup:
        ix = _current(ix)
        ln = L.lane(ix, question)
        rows = ln["rows"]
        lt |= {"keys": [{"key": L.key_name(k["type"], k["value"]), "requested_key": L.render_req(k), "type": k["type"],
                         "rule": k["rule"], "form": k["form"], "start": k["start"], "end": k["end"]} for k in ln["keys"]],
               "per_key": ln["per_key"],
               "matches": [m | {"key": L.key_name(m["type"], int(_val(m)))} for m in ln["matches"]],
               "typed": {x["record"]["record_id"]: x["record"]["typed"] for x in rows},
               "rows": [{"record_id": x["record"]["record_id"], "record_sha256": x["record"]["record_sha256"],
                         "chunk_id": x["record"]["source"]["chunk_id"], "source_sha256": x["record"]["source"]["source_sha256"],
                         "pages": x["record"]["source"]["pages"]} for x in rows],
               "lookup_jsonl_sha256": ix.meta["lookup_jsonl_sha256"], "lookup_source_sha256": ix.meta["lookup_source_sha256"]}
    vrows = [view_row(x) for x in rows]
    v["lookup"] = vrows
    v["decision"]["scope"] = "documents" if vrows else "package"
    v["citations"] = v["citations"] + [x["record_id"] for x in vrows]
    lb = lookup_binding(lt["rows"]) if vrows else None
    tr["lookup_binding_sha256"] = lb
    tr["full_binding_sha256"] = full_binding(tr["binding_sha256"], lb)
    tr["full_ans_input_sha256"] = P._sha(full_ans_messages(question, v["evidence"], vrows))
    verdict = {"binding_sha256": tr["binding_sha256"], "messages_sha256": tr["ans_input_sha256"]} if tr["ans"]["available"] else None
    stale = verdict is not None and not _verdict_reusable(verdict, tr)
    v["warnings"] = v["warnings"] + lookup_warnings(bool(lookup) and bool(lt.get("keys")) and ln["no_record"], stale, vrows)
    lt["ans_binding"] = {"verdict_bound_to": "binding_sha256 + ans_input_sha256 (document evidence only; 重建的綁定)" if verdict else None,
                         "reusable": None if verdict is None else not stale}
    tr["lookup"] = lt
    return {"schema_version": SCHEMA_VERSION, "answer_view": v, "trace": tr, "provenance": p["provenance"]}


def _val(m: dict) -> int:
    """The requested value of a trace match entry (from its canonical requested_key)."""
    k = m["requested_key"].split(":")[0] if m["type"] != "abort" else m["requested_key"]
    if m["type"] == "param":
        return int(k[:2]) * 100 + int(k[3:])
    k = k.replace(" ", "")
    return int(k[2:], 16) if k.startswith("0x") else int(k[:-1], 16)


# --- version 2 consumers (item 12) ------------------------------------------------------------------------------------
def verify(package: dict, ix: L.Index | None = None) -> dict:
    """Recompute every digest from the package's current contents (and the current lookup index): binding_sha256,
    ans_input_sha256, lookup_binding_sha256, full_binding_sha256, full_ans_input_sha256; any mismatch refuses."""
    v, tr, prov = package["answer_view"], package["trace"], package.get("provenance") or {}
    if "question" not in v:
        raise SystemExit("a stored package has no question: put the question back before verifying or reusing its verdict")
    ev, lk = v["evidence"], v.get("lookup", [])
    ids = [e["chunk_id"] for e in ev]
    if v["citations"] != ids + [x["record_id"] for x in lk] or sorted(prov) != sorted(ids):
        raise SystemExit("Evidence Package refused: citations / provenance do not match the evidence and lookup rows")
    if P.binding(v["question"], v["products"], [e | {"source_sha256": prov[e["chunk_id"]]["source_sha256"]} for e in ev]) != tr["binding_sha256"]:
        raise SystemExit("Evidence Package refused: binding_sha256 does not match its current contents")
    if P._sha(P.ans_input(v)) != tr["ans_input_sha256"]:
        raise SystemExit("Evidence Package refused: ans_input_sha256 does not match its current evidence")
    bound = (tr.get("lookup") or {}).get("rows", [])
    if [(b["record_id"], b["chunk_id"], b["pages"]) for b in bound] != [(x["record_id"], x["chunk_id"], x["pages"]) for x in lk]:
        raise SystemExit("Evidence Package refused: lookup rows differ from their binding")
    if lk:
        ix = _current(ix)
        for x, b in zip(lk, bound):
            rec = ix.by_id.get(x["record_id"])
            if rec is None or rec["record_sha256"] != b["record_sha256"] or rec["source"]["source_sha256"] != b["source_sha256"] or \
                    any(rec[k] != x[k] for k in ("table_header", "row_text", "section_path")) or \
                    rec["applicability"]["label"] != x["applicability"]["label"]:
                raise SystemExit("Evidence Package refused: a lookup row no longer equals its record")
    lb = lookup_binding(bound) if lk else None
    if lb != tr["lookup_binding_sha256"] or full_binding(tr["binding_sha256"], lb) != tr["full_binding_sha256"]:
        raise SystemExit("Evidence Package refused: lookup / full binding does not match its current contents")
    if P._sha(full_ans_messages(v["question"], ev, lk)) != tr["full_ans_input_sha256"]:
        raise SystemExit("Evidence Package refused: full_ans_input_sha256 does not match its current contents")
    # Codex review B 1: the complete ordered lookup view (match, requested_key, claim_restrictions, applicability_resolved,
    # every field) and the version 2 warnings are recomputed from the question and the current index.
    enabled = bool((tr.get("lookup") or {}).get("enabled"))
    want, no_record = [], False
    if enabled:
        ln = L.lane(_current(ix), v["question"])
        want, no_record = [view_row(x) for x in ln["rows"]], bool(ln["keys"]) and ln["no_record"]
    if lk != want:
        raise SystemExit("Evidence Package refused: answer_view.lookup differs from the lookup lane recomputed on the current index")
    if v["decision"].get("scope") != ("documents" if want else "package"):
        raise SystemExit("Evidence Package refused: decision.scope does not match the lookup rows")
    stale = bool(tr["ans"]["available"]) and not (tr["binding_sha256"] == tr["full_binding_sha256"]
                                                  and tr["ans_input_sha256"] == tr["full_ans_input_sha256"])
    lw = lookup_warnings(no_record, stale, want)
    if [w for w in v["warnings"] if w in LOOKUP_WARNINGS] != lw or v["warnings"][len(v["warnings"]) - len(lw):] != lw:
        raise SystemExit("Evidence Package refused: lookup warnings do not match the recomputed lookup lane")
    return package


def check(package: dict) -> dict:
    """Consumers reject an unknown schema_version (here: anything but 2) and a package whose digests no longer match."""
    if package.get("schema_version") != SCHEMA_VERSION:
        raise ValueError(f"unknown Evidence Package schema_version {package.get('schema_version')!r}")
    return verify(package)


def accept_verdict(package: dict, verdict: dict) -> dict:
    """Item 15 (CX2): reuse a verdict only if its binding equals full_binding_sha256 and the recorded sha256 of the messages
    actually submitted equals full_ans_input_sha256. A document-bound verdict never covers a package with lookup rows."""
    check(package)
    if not _verdict_reusable(verdict, package["trace"]):
        raise SystemExit("verdict bound to other evidence (full_binding_sha256 / full_ans_input_sha256 differ): not reused")
    return verdict


# --- replay over dev (items 17, 18, 21) -------------------------------------------------------------------------------
def _strip_v2(p: dict) -> dict:
    """A version 2 package reduced to its version 1 fields (lookup, decision.scope, record citations and v2 warnings out)."""
    v = {k: x for k, x in p["answer_view"].items() if k not in ("lookup", "question")}
    v["decision"] = {k: x for k, x in v["decision"].items() if k != "scope"}
    v["citations"] = [c for c in v["citations"] if "#t" not in c]
    v["warnings"] = [w for w in v["warnings"] if w not in LOOKUP_WARNINGS]
    return {"schema_version": 1, "answer_view": v, "trace": {k: x for k, x in p["trace"].items() if k not in TRACE_V2},
            "provenance": p["provenance"]}


def _diff(a: dict, b: dict, prefix: str = "") -> list[str]:
    """Field paths where two JSON values differ."""
    if isinstance(a, dict) and isinstance(b, dict):
        return [f for k in sorted(set(a) | set(b)) for f in (_diff(a.get(k), b.get(k), f"{prefix}.{k}" if prefix else k)
                                                            if k in a and k in b else [f"{prefix}.{k}" if prefix else k])]
    return [] if a == b else [prefix]


def parity_package1(off: dict) -> dict:
    """18 (a) and (b): package.py untouched (blob, --replay-dev byte-identical to the committed file, freezes ok) and lookup
    off equal to Package1_dev.json for all ids, field by field."""
    committed = P.OUT.read_text("utf-8")
    p1 = json.loads(committed)
    fz = {"freeze_part1_status": llm1.freeze_part1_status()}
    try:
        gpu.f2_check_part1()
        fz["f2_check_part1"] = "ok"
    except SystemExit as e:
        fz["f2_check_part1"] = str(e)
    blob = P.blob_sha(Path(P.__file__))
    a = {"package_py_blob": blob, "package_py_blob_equal_package1": blob == p1["manifest"]["package_py_blob"],
         "replay_dev_byte_identical": r._text(P.replay_dev(out=None)) == committed, **fz}
    a["met"] = a["package_py_blob_equal_package1"] and a["replay_dev_byte_identical"] and fz["freeze_part1_status"] == "ok" \
        and fz["f2_check_part1"] == "ok"
    diffs = []
    for qid, p in off.items():
        want = p1["packages"].get(qid)
        got = _strip_v2(p)
        if want is None:
            diffs.append({"id": qid, "fields": ["<missing in Package1_dev.json>"]})
            continue
        f = _diff(got, want)
        extra = [] if (p["answer_view"]["lookup"] == [] and p["answer_view"]["decision"]["scope"] == "package"
                       and p["trace"]["full_binding_sha256"] == p["trace"]["binding_sha256"]
                       and p["trace"]["full_ans_input_sha256"] == p["trace"]["ans_input_sha256"]) else ["lookup-off fields"]
        if f or extra:
            diffs.append({"id": qid, "fields": f + extra})
    missing = sorted(set(p1["packages"]) - set(off))
    b = {"n": len(off), "differences": len(diffs) + len(missing), "compared": "whole package minus question, lookup, decision.scope, "
         "record citations and version 2 warnings / trace fields: answer_view (incl. decision, evidence, citations, warnings), "
         "trace (incl. decision stages, binding_sha256, ans_input_sha256), provenance", "met": not diffs and not missing}
    if diffs or missing:
        b["diff"] = diffs[:50] + [{"id": i, "fields": ["<missing in replay>"]} for i in missing]
    return {"a_package1_untouched": a, "b_lookup_off_vs_package1": b}


def parity_on_off(on: dict, off: dict) -> dict:
    """18 (c): with lookup on, document evidence, decision stages, binding_sha256, ans_input_sha256 equal lookup off;
    every non-triggered id has lookup == [] and full_binding_sha256 == binding_sha256."""
    diffs = []
    for qid in off:
        a, b = on[qid], off[qid]
        f = []
        for path in (("answer_view", "evidence"), ("answer_view", "products"), ("trace", "decision"), ("trace", "binding_sha256"),
                     ("trace", "ans_input_sha256"), ("trace", "ans"), ("trace", "gate_features"), ("provenance",)):
            x, y = a, b
            for k in path:
                x, y = x[k], y[k]
            if x != y:
                f.append(".".join(path))
        da, db = a["answer_view"]["decision"], b["answer_view"]["decision"]
        if {k: v for k, v in da.items() if k != "scope"} != {k: v for k, v in db.items() if k != "scope"}:
            f.append("answer_view.decision")
        if a["answer_view"]["warnings"][:len(b["answer_view"]["warnings"])] != b["answer_view"]["warnings"]:
            f.append("answer_view.warnings (version 1 part)")
        trig = bool(a["trace"]["lookup"]["keys"])
        if not trig and (a["answer_view"]["lookup"] or a["trace"]["full_binding_sha256"] != a["trace"]["binding_sha256"]):
            f.append("non-triggered id with lookup rows or a new binding")
        if not a["answer_view"]["lookup"] and a["trace"]["full_binding_sha256"] != a["trace"]["binding_sha256"]:
            f.append("empty lookup with full_binding_sha256 != binding_sha256")
        if f:
            diffs.append({"id": qid, "fields": f})
    return {"n": len(off), "differences": len(diffs), "met": not diffs, **({"diff": diffs[:50]} if diffs else {})}


def _three(lo: float | None, hi: float | None, target: float) -> str:
    """D2 rule C: met if the Wilson lower bound >= target, not met if the upper bound < target, otherwise uncertain."""
    if lo is None:
        return "uncertain"
    return "met" if lo >= target else "not met" if hi < target else "uncertain"


def _claim_order_ok(nq: str, k: dict) -> bool:
    """18 (d) claim order, re-derived from the token text and the question cues (independent of detect's branch order)."""
    tok = nq[k["start"]:k["end"]]
    m = re.match(r"0x([0-9a-f]+)|([0-9a-f]+)(?:\s([0-9a-f]{4}))?h", tok)
    if not m:
        return k["type"] == "param" or k["form"] == "colon"
    digits = m[1] or (m[2] + (m[3] or ""))
    nd, is0x = len(digits), m[1] is not None
    cue = {t: bool(rx.search(nq)) for t, rx in L.CUES.items()}
    earlier = [("abort", nd == 8 and cue["abort"]), ("emcy", nd == 4 and cue["emcy"]), ("can_id", nd == 3 and cue["can_id"]),
               ("mit_err", is0x and nd <= 2 and int(digits, 16) <= 0xF and cue["mit_err"])]
    want = next((t for t, ok in earlier if ok), "obj")
    return k["type"] == want


def wrong_records(on: dict, qtext: dict, ix: L.Index) -> dict:
    """18 (d), the automated conditions: key range / exact label, claim order, area row, cells / page / section_path /
    family against the cited chunk and chapter, table outside T1-T10, products. The rag-reviewer audit is separate."""
    chunks = {c["chunk_id"]: c for c in r.load_chunks()}
    reparsed, bad, n = {}, [], 0
    for qid, p in on.items():
        nq = L.n(qtext[qid])
        keys = {k["requested_key"]: k for k in p["trace"]["lookup"].get("keys", [])}
        for x in p["answer_view"]["lookup"]:
            n += 1
            rec = ix.by_id[x["record_id"]]
            k = keys[x["requested_key"]]
            q = {"type": k["type"], "value": _val({"type": k["type"], "requested_key": k["requested_key"]}),
                 "sub": int(k["requested_key"].split(":")[1][:-1], 16) if ":" in k["requested_key"] else None}
            why = []
            mk = [y for y in rec["keys"] if y["type"] == q["type"] and y["lo"] <= q["value"] <= y["hi"]]
            if not mk or (q["sub"] is not None and all(y["sub_lo"] is not None and not (y["sub_lo"] <= q["sub"] <= y["sub_hi"]) for y in mk)):
                why.append("key range does not contain the requested key")
            if x["match"] == "exact" and not (len(rec["keys"]) == 1 and mk and mk[0]["lo"] == mk[0]["hi"] and
                                              (q["sub"] is None or (mk[0]["sub_lo"] == mk[0]["sub_hi"] == q["sub"]))):
                why.append("labelled exact while index-only, range or merged")
            if not _claim_order_ok(nq, k):
                why.append("claim order (item 10)")
            if rec["area_row"]:
                why.append("area row")
            cid = rec["source"]["chunk_id"]
            if cid not in reparsed:
                reparsed[cid] = {y["record_id"]: y for y in L.chunk_records(chunks[cid])} if cid in chunks else {}
            y = reparsed[cid].get(rec["record_id"])
            if y is None or L._line(y) != L._line(rec):
                why.append("record differs from the cited chunk")
            if (x["row_text"], x["table_header"], x["section_path"], x["pages"]) != (rec["row_text"], rec["table_header"],
                                                                                    rec["section_path"], chunks[cid]["pages"]):
                why.append("view row differs from the record / chunk")
            fam = L.FAMILY.get(L.section_numbers(chunks[cid]["section_path"])[0]) if rec["table_id"] == "T7" else None
            if x["applicability"]["label"] != (fam or L.UNRESOLVED):
                why.append("family label differs from the chapter")
            if rec["table_id"] not in {a[0] for a in L.ALLOW}:
                why.append("outside T1-T10")
            if rec["applicability"]["products"] is not None:
                why.append("carries products")
            if why:
                bad.append({"id": qid, "record_id": x["record_id"], "why": why})
    return {"k": len(bad), "n": n, "wrong": bad, "note": "0 次觀察到不代表真實失敗率是 0",
            "reviewer_audit": "pending: the rag-reviewer rules on every package with rows (item 18 d, last condition)"}


def acceptance(on: dict, off: dict, sets: dict, ix: L.Index, par: dict, poo: dict) -> dict:
    """Items 17 and 18 on dev."""
    el_text = L.ELIGIBLE.read_text("utf-8")
    el = json.loads(el_text)["eligible"]
    qs = {q["id"]: (s, q) for s, xs in sets.items() for q in xs}
    qtext = {i: q["question"] for i, (_, q) in qs.items()}
    lang = {i: r._note(q, "lang") or ("en" if s == "dev_en" else "zh") for i, (s, q) in qs.items()}
    det = {i: {k["key"] for k in p["trace"]["lookup"]["keys"]} for i, p in on.items()}
    gold = {i: set(q.get("relevant_chunk_ids", [])) for i, (_, q) in qs.items()}
    kept = {i: [(m["key"], ix.by_id[m["record_id"]]["source"]["chunk_id"]) for m in p["trace"]["lookup"]["matches"] if m["kept"]]
            for i, p in on.items()}
    cov, rec_ = [], []
    for i, ks in el.items():
        if any(k in ks and c in gold[i] for k, c in kept[i]):
            cov.append(i)
        if det[i] & set(ks):
            rec_.append(i)
    rowrec = [i for i in rec_ if i in cov]
    trig = sorted(i for i in on if det[i])
    false = sorted(i for i in trig if not (det[i] & set(el.get(i, []))))
    with_rows = sorted(i for i in on if on[i]["answer_view"]["lookup"])
    ne = len(el)
    w = r.wilson(len(cov), ne)

    def by(ids, pool):
        out = {}
        for s in sets:
            for lg in sorted(set(lang.values())):
                pp = [i for i in pool if qs[i][0] == s and lang[i] == lg]
                if pp:
                    out[f"{s}/{lg}"] = {"k": sum(i in ids for i in pp), "n": len(pp)}
        return out
    wr = wrong_records(on, qtext, ix)
    codes = collections.Counter(c for p in on.values() for x in p["answer_view"]["lookup"] for c in x["claim_restrictions"])
    warns = collections.Counter(wn for p in on.values() for wn in p["answer_view"]["warnings"] if wn in LOOKUP_WARNINGS)
    tabs = collections.defaultdict(set)
    for i, p in on.items():
        for x in p["answer_view"]["lookup"]:
            rec = ix.by_id[x["record_id"]]
            tabs[rec["table_id"] + (f"/{rec['applicability']['drive_family']}" if rec["table_id"] == "T7" else "")].add(i)
    new_ev = sorted(i for i in with_rows if not ({x["chunk_id"] for x in on[i]["answer_view"]["lookup"]} &
                                                 {e["chunk_id"] for e in on[i]["answer_view"]["evidence"]}))
    comp = collections.Counter(f"{qs[i][1]['expected_gate']}/{on[i]['trace']['decision']['base']['decision']}" for i in with_rows)
    odd = {i: {"gold": qs[i][1]["expected_gate"], "base": on[i]["trace"]["decision"]["base"]["decision"],
               "category": qs[i][1]["category"], "reasons": on[i]["trace"]["decision"]["base"]["reasons"]}
           for i in with_rows if not (qs[i][1]["expected_gate"] == "PASS" == on[i]["trace"]["decision"]["base"]["decision"])}
    ident = {s: sum(bool(r.identifiers(q["question"])) for q in xs) for s, xs in sets.items()}
    b2 = lambda t: bool(r.identifiers(t)) or bool(r._PARAM_TXT.search(L.n(t))) or bool(L._RX_PARAM_TOK.search(L.n(t)))  # noqa: E731
    ident_b2 = {s: sum(b2(q["question"]) for q in xs) for s, xs in sets.items()}
    tech = [q for xs in sets.values() for q in xs if q["category"] == "technical_identifier"]
    gates = {
        "a_package1_untouched": par["a_package1_untouched"]["met"],
        "b_lookup_off_parity": par["b_lookup_off_vs_package1"]["met"],
        "c_lookup_on_parity": poo["met"],
        "d_wrong_records_automated_zero": wr["k"] == 0,
        "e_coverage_wilson_lower_ge_0.90": _three(w[0], w[1], 0.90),
    }
    met = all(v is True for k, v in gates.items() if k != "e_coverage_wilson_lower_ge_0.90") and gates["e_coverage_wilson_lower_ge_0.90"] == "met"
    return {
        "label": "dev only, local replay; " + DISCLOSURE,
        "eligible": {"file": "eval/results/Lookup1_eligible.json", "sha256": __import__("hashlib").sha256(el_text.encode()).hexdigest(),
                     "n": ne, "by_set": json.loads(el_text)["by_set"]},
        "coverage_end_to_end": {"k": len(cov), "n": ne, "wilson95": w, "vs_0.90": _three(w[0], w[1], 0.90),
                                "vs_0.95_reported_only": _three(w[0], w[1], 0.95), "misses": sorted(set(el) - set(cov)),
                                "by_set_language": by(set(cov), list(el))},
        "trigger_recall": {"k": len(rec_), "n": ne, "misses": sorted(set(el) - set(rec_))},
        "conditional_row_recovery": {"k": len(rowrec), "n": len(rec_), "misses": sorted(set(rec_) - set(rowrec))},
        "false_triggers": {"n": len(false), "ids": false, "without_record": sorted(i for i in false if not on[i]["answer_view"]["lookup"]),
                           "note": "triggered questions with no eligible key; the rag-reviewer rules for each returned row whether it is a wrong record"},
        "wrong_records": wr,
        "triggers": {"n": len(trig), "by_set": {s: sum(qs[i][0] == s for i in trig) for s in sets}, "with_rows": len(with_rows),
                     "without_rows": sorted(i for i in trig if not on[i]["answer_view"]["lookup"])},
        "packages_with_rows": with_rows,
        "tables_hit_questions": {k: len(v) for k, v in sorted(tabs.items())},
        "multi_family_packages": sum("LOOKUP_MULTI_FAMILY" in p["answer_view"]["warnings"] for p in on.values()),
        "new_evidence_no_lookup_chunk_in_top6": new_ev,
        "claim_restriction_rows": dict(sorted(codes.items())), "warnings_packages": dict(sorted(warns.items())),
        "ans_binding_stale": warns.get("ANS_BINDING_STALE", 0),
        "ans_binding_reusable": sum(bool(p["trace"]["lookup"]["ans_binding"]["reusable"]) for p in on.values()),
        "decision_composition_with_rows": {"gold/base": dict(sorted(comp.items())), "not_PASS_PASS": odd,
                                           "note": "G0: lookup changes no decision; frozen base kept, scope documents"},
        "c2_known_misses": {i: {"triggered": bool(det.get(i)), "rows": len(on[i]["answer_view"]["lookup"]) if i in on else None,
                                "eligible": i in el} for i in C2_KNOWN},
        "sizing": {"identifiers_retrieve": ident, "identifiers_with_b2_param_forms": ident_b2,
                   "technical_identifier_without_identifier": sum(not r.identifiers(q["question"]) for q in tech),
                   "technical_identifier_without_identifier_b2": sum(not b2(q["question"]) for q in tech),
                   "rule": "retrieve.identifiers (IDENT i-iv); with B2: plus _PARAM_TXT and P-forms on the normalised question"},
        "gates": gates,
        "status": ("DEV ACCEPTED (lookup default off) once the rag-reviewer audit of 18 (d) finds no wrong record" if met else
                   "not DEV ACCEPTED: see gates"),
        "adopted": "no: needs item 9 at 10 / 10 (operator) plus claude_2's data decision; PASSED needs the operator",
    }


def manifest(be, lookup: bool, ix: L.Index) -> dict:
    return P.manifest(be, False) | {
        "schema_version": SCHEMA_VERSION, "package2_py_blob": P.blob_sha(Path(__file__)), "lookup_py_blob": P.blob_sha(Path(L.__file__)),
        "lookup_jsonl_sha256": ix.meta["lookup_jsonl_sha256"], "lookup_source_sha256": ix.meta["lookup_source_sha256"],
        "LOOKUP_EXPECT": L.LOOKUP_EXPECT, "lookup": lookup}


def replay_dev(lookup: bool = False, out: Path | None = None, sets: dict | None = None) -> dict:
    """Item 21: every dev question -> version 2 packages keyed by id (no question text), with the parity, eligible-set,
    acceptance and spot-sample blocks. With --lookup the lookup-off packages are built too (18 b, c)."""
    sets = sets or llm1.dev_sets()
    be = P.ReplayBackend(sets)
    ix = index()
    off, on = {}, {}
    for qs in sets.values():
        for q in qs:
            off[q["id"]] = build(q["question"], be, lookup=False)
            if lookup:
                on[q["id"]] = build(q["question"], be, lookup=True, ix=ix)
    par = parity_package1(off)
    strip = lambda d: {i: p | {"answer_view": {k: v for k, v in p["answer_view"].items() if k != "question"}} for i, p in d.items()}  # noqa: E731
    seed = ix.meta["lookup_jsonl_sha256"]
    res = {"stage": "Lookup-1", "label": "local replay, dev only; schema_version 2; " + DISCLOSURE,
           "n": {s: len(qs) for s, qs in sets.items()}, "manifest": manifest(be, lookup, ix), "parity": par,
           "spot_sample": {"seed": seed, "picks": L.spot_sample(ix, seed),
                           "sheet": "reviews/YYYY-MM-DD-Lookup1-spotcheck.md (python3 lookup.py --spot-sample)"}}
    if lookup:
        poo = parity_on_off(on, off)
        res["parity"]["c_lookup_on_vs_off"] = poo
        res["acceptance"] = acceptance(on, off, sets, ix, par, poo)
        res["eligible_set"] = res["acceptance"]["eligible"]
        res["packages"] = strip(on)
    else:
        el = json.loads(L.ELIGIBLE.read_text("utf-8")) if L.ELIGIBLE.exists() else None
        res["eligible_set"] = {"n": el["n_eligible"], "by_set": el["by_set"]} if el else None
        res["acceptance"] = {"note": "lookup off: 18 (a) and (b) only; coverage and the rest are in Lookup1_dev.json",
                             "gates": {"a_package1_untouched": par["a_package1_untouched"]["met"],
                                       "b_lookup_off_parity": par["b_lookup_off_vs_package1"]["met"]}}
        res["packages"] = strip(off)
    if out is not None:
        r._dump(out, res)
    return res


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--replay-dev", action="store_true")
    ap.add_argument("--lookup", action="store_true")
    a = ap.parse_args()
    if not a.replay_dev:
        ap.error("pick --replay-dev [--lookup]")
    res = replay_dev(lookup=a.lookup, out=OUT_ON if a.lookup else OUT_OFF)
    acc = res["acceptance"]
    summary = {"n": res["n"], "parity_a": res["parity"]["a_package1_untouched"]["met"],
               "parity_b_differences": res["parity"]["b_lookup_off_vs_package1"]["differences"]}
    if a.lookup:
        summary |= {"parity_c_differences": res["parity"]["c_lookup_on_vs_off"]["differences"],
                    "coverage": acc["coverage_end_to_end"], "trigger_recall": acc["trigger_recall"],
                    "row_recovery": acc["conditional_row_recovery"], "false_triggers": acc["false_triggers"]["n"],
                    "wrong_records": {"k": acc["wrong_records"]["k"], "n": acc["wrong_records"]["n"]}, "gates": acc["gates"],
                    "status": acc["status"]}
    print(json.dumps(summary, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.modules["package2"] = sys.modules["__main__"]
    sys.exit(main())
