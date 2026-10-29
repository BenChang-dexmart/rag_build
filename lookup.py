"""Lookup-1 (MILESTONES): deterministic exact lookup over the identifier-keyed tables the manuals define (D8), a separate,
authoritative evidence kind for the version 2 Evidence Package (package2.py). No LLM, no ranking, never fused with RRF.

Reads only index/chunks.jsonl (retrieve.load_chunks), llm1.dev_sets() and user questions (item 20). Two read-only extras,
reported in the Result: corpus.json (the PDF file name on the spot-check sheet, item 9) and the dexmart-can skill's
data/*.json (cross-check 8d only; no value is copied).

  python3 lookup.py --build          -> index/lookup.jsonl + index/lookup.meta.json (validated before writing, item 7)
  python3 lookup.py --validate       item 7 (a)-(g) on the stored index
  python3 lookup.py --eligible       item 17: eval/results/Lookup1_eligible.json (ids and keys; independent of detect())
  python3 lookup.py --spot-sample    item 9: reviews/YYYY-MM-DD-Lookup1-spotcheck.md (after package2.py --replay-dev --lookup)
  python3 lookup.py --show <key>     records for one key (keys only, e.g. 3046h:01h, 07-23, 0x2, "0503 0000h")

record_id = <chunk_id>#t<n>r<m>: n counts every pipe table in the chunk (1-based, in text order, in scope or not), m the
body rows of that table (1-based). Detection offsets are character offsets in retrieve.normalize(question).
"""
from __future__ import annotations

import argparse
import collections
import datetime
import functools
import hashlib
import json
import re
import sys
from pathlib import Path

import retrieve as r

ROOT = r.ROOT
INDEX = ROOT / "index" / "lookup.jsonl"  # gitignored, rebuilt deterministically (item 4)
META = ROOT / "index" / "lookup.meta.json"  # lookup_source_sha256 (7g), lookup_jsonl_sha256, build report
ELIGIBLE = ROOT / "eval" / "results" / "Lookup1_eligible.json"  # item 17
DEV_ON = ROOT / "eval" / "results" / "Lookup1_dev.json"  # item 21 (package2.py --replay-dev --lookup)
SKILL_DATA = Path.home() / ".claude" / "skills" / "dexmart-can" / "data"  # cross-check 8d only
SEALED = ("holdout_v3", "holdout_v4", "holdout_v6", "holdout_v7", "gpu-sealed", "dexmart-rag-sealed")  # item 20
UNRESOLVED = "手冊未標示適用機種"  # item 3: the manual does not specify; never "all products"
FAMILY = {"9": "DEV", "12": "M0X", "13": "BVP", "14": "OMSX"}  # item 3: drive_family only from the chapter heading
KINDS = ("parameter", "mit_error", "can_id", "sdo_abort", "emcy_code", "object")
KEY_TYPES = ("param", "obj", "emcy", "abort", "can_id", "mit_err")

# Item 1 allow-list: (table id, kind, key type, doc_id, section numbers (any element of the chunk's section path),
# key-column headers). The key column is the first column of every in-scope table.
ALLOW = (
    ("T1", "parameter", "param", "mit", ("6",), ("參數",)),
    ("T2", "mit_error", "mit_err", "mit", ("3.2",), ("值",)),
    ("T3", "can_id", "can_id", "canopen", ("3",), ("CAN-ID",)),
    ("T4", "sdo_abort", "abort", "canopen", ("4.4",), ("Abort code",)),
    ("T5", "emcy_code", "emcy", "canopen", ("6",), ("Error code",)),
    ("T6", "object", "obj", "canopen", ("8.1.1", "8.1.2", "8.1.3", "8.2"), ("Index Range",)),
    ("T7", "object", "obj", "canopen", ("9", "12", "13", "14"), ("Index",)),
    ("T8", "object", "obj", "canopen", ("5.1", "5.4"), ("Index",)),
    ("T9", "object", "obj", "canopen", ("16.1", "16.2", "16.3"), ("Index",)),
    ("T10", "object", "obj", "canopen", ("17.2.7", "17.3.9", "17.4.6", "17.5.2", "17.6.6", "17.7.8", "17.8.8", "17.9.8",
                                         "17.10.7", "17.12.5"), ("Object", "Object Description", "值")),
)
AREA = ("8.1.1", "8.1.2")  # item 1 / 11: area rows, kept, never matched
CONTEXT_ONLY = ("T10", "17.10.7", "值")  # the §17.10.7 值 / 限制行為 sub-table: rows without an identifier key

# Item 7 (e): per-table counts, committed before any dev scoring (equal to the spec's item 1 table).
LOOKUP_EXPECT = {
    "T1": {"tables": 1, "rows": 9}, "T2": {"tables": 1, "rows": 16}, "T3": {"tables": 1, "rows": 19},
    "T4": {"tables": 2, "rows": 31}, "T5": {"tables": 1, "rows": 35}, "T6": {"tables": 4, "rows": 64, "area_rows": 17},
    "T7/DEV": {"tables": 15, "rows": 239}, "T7/M0X": {"tables": 6, "rows": 88}, "T7/BVP": {"tables": 13, "rows": 239},
    "T7/OMSX": {"tables": 12, "rows": 232}, "T8": {"tables": 2, "rows": 16}, "T9": {"tables": 12, "rows": 288},
    "T10": {"tables": 20, "rows": 120, "context_rows": 5},
    "total": {"tables": 90, "rows": 1396},
}

CAP_KEY, CAP_PACKAGE = 8, 24  # item 11 / C7
GROUP_ORDER = ("T10", "T6", "T7/OMSX", "T7/DEV", "T7/M0X", "T7/BVP")  # item 11: CiA 402 and overview first, then the families


def _sha(obj) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()


def _line(obj) -> str:
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def _sealed(p: str) -> bool:
    return any(s in p for s in SEALED)


# --- pipe tables (item 6) ---------------------------------------------------------------------------------------------
_SEP = re.compile(r"^\|[\s:\-|]+\|\s*$")
_SPLIT = re.compile(r"(?<!\\)\|")  # an escaped \| is cell content, never a separator (FF14)


def split_row(line: str) -> list[str]:
    """Cells of a pipe-table line, verbatim (escapes kept), stripped of the padding spaces."""
    parts = _SPLIT.split(line.rstrip())
    if parts and parts[0].strip() == "":
        parts = parts[1:]
    if parts and parts[-1].strip() == "":
        parts = parts[:-1]
    return [p.strip() for p in parts]


def tables(text: str) -> list[dict]:
    """Every pipe table of a chunk text in order: header line, separator, body lines starting with '|'."""
    lines, out, i = text.split("\n"), [], 0
    while i < len(lines):
        if lines[i].startswith("|") and i + 1 < len(lines) and _SEP.match(lines[i + 1]):
            j = i + 2
            while j < len(lines) and lines[j].startswith("|"):
                j += 1
            out.append({"n": len(out) + 1, "header": lines[i], "rows": lines[i + 2:j]})
            i = j
        else:
            i += 1
    return out


def section_numbers(path: list[str]) -> list[str]:
    return [m.group() for p in path if (m := re.match(r"\d+(?:\.\d+)*", p))]


def allowed(chunk: dict, header_line: str) -> tuple | None:
    """Item 1: the allow-list entry for a table, or None."""
    nums, first = section_numbers(chunk["section_path"]), (split_row(header_line) or [""])[0]
    for a in ALLOW:
        tid, _, _, doc, secs, heads = a
        if chunk["doc_id"] != doc or first not in heads:
            continue
        if tid == "T7" and nums and nums[0] in secs:
            return a
        if tid != "T7" and any(n in secs for n in nums):
            if first == "值" and tid == "T10" and "17.10.7" not in nums:
                continue
            return a
    return None


# --- key forms (item 5) -----------------------------------------------------------------------------------------------
def n(text: str) -> str:
    """The one normaliser (retrieve.normalize: NFKC, ASCII lower case, markdown escapes removed)."""
    return r.normalize(text)


def render(t: str, v: int) -> str:
    """Canonical (normalised) written form of a key value."""
    if t == "param":
        return f"{v // 100:02d}-{v % 100:02d}"
    if t == "mit_err":
        return f"0x{v:x}"
    if t == "can_id":
        return f"{v:03x}h"
    if t == "abort":
        return f"{v >> 16:04x} {v & 0xFFFF:04x}h"
    return f"{v:04x}h"


def render_key(k: dict) -> str:
    """matched_key: the record's key, e.g. 3043h:01h~20h, 3001h~3009h, 07-23."""
    s = render(k["type"], k["lo"]) + ("" if k["hi"] == k["lo"] else "~" + render(k["type"], k["hi"]))
    if k.get("sub_lo") is not None:
        s += f":{k['sub_lo']:02x}h" + ("" if k["sub_hi"] == k["sub_lo"] else f"~{k['sub_hi']:02x}h")
    return s


def render_req(q: dict) -> str:
    """requested_key: the detected key with the sub-index when asked."""
    return render(q["type"], q["value"]) + ("" if q.get("sub") is None else f":{q['sub']:02x}h")


def _k(t, lo, hi=None, sub=None) -> dict:
    sub = sub or (None, None)
    return {"type": t, "lo": lo, "hi": lo if hi is None else hi, "sub_lo": sub[0], "sub_hi": sub[1]}


_P = re.compile(r"(0[1-9]|1[01])-([0-9]{2})(?![0-9])")
_H4 = r"([0-9a-f]{4})h"


def parse_key_cell(t: str, cell: str, tid: str = "", header: str = "") -> list[dict] | None:
    """Item 4 keys from a key cell (no sub-index yet). [] = a context row without an identifier key; None = unparsable."""
    c = n(cell).strip()
    if tid == "T10" and header == "值":
        return [] if re.fullmatch(r"[0-9]+", c) else None
    if t == "param":
        m = _P.match(c)
        return [_k(t, int(m[1]) * 100 + int(m[2]))] if m and (len(c) == 5 or c[5] == ":") else None
    if t == "mit_err":
        m = re.fullmatch(r"0x([0-9a-f])", c)
        return [_k(t, int(m[1], 16))] if m else None
    if t == "can_id":  # 071h~076h; "081h~0FFh (080h+Node ID)": the parenthetical is never a key
        m = re.fullmatch(r"([0-9a-f]{3})h(?:\s*~\s*([0-9a-f]{3})h)?(?:\s*\([^)]*\))?", c)
        return [_k(t, int(m[1], 16), int(m[2] or m[1], 16))] if m else None
    if t == "abort":  # the inner space: 0503 0000h
        m = re.fullmatch(r"([0-9a-f]{4}) ([0-9a-f]{4})h", c)
        return [_k(t, int(m[1] + m[2], 16))] if m else None
    if t == "emcy":
        m = re.fullmatch(_H4, c)
        return [_k(t, int(m[1], 16))] if m else None
    if m := re.fullmatch(_H4, c):
        return [_k(t, int(m[1], 16))]
    if m := re.fullmatch(_H4 + r" to " + _H4, c):
        return [_k(t, int(m[1], 16), int(m[2], 16))]
    if re.fullmatch(_H4 + r"(?: " + _H4 + r")+", c):  # merged multi-index cell: one key per listed index
        return [_k(t, int(x, 16)) for x in re.findall(_H4, c)]
    if "…" in c or "..." in c:  # the T8 ellipsis row: listed indices only, never expanded
        xs = re.findall(r"(?<![0-9a-z])" + _H4, c)
        return [_k(t, int(x, 16)) for x in dict.fromkeys(xs)] or None
    return None


def parse_sub(cell: str) -> tuple | None:
    """A Sub-Index cell: 00h, 01h ~ 20h, 01 ~ 10h (the h applies to both ends). None when it is not one."""
    c = n(cell).strip()
    if m := re.fullmatch(r"([0-9a-f]{1,2})h", c):
        return int(m[1], 16), int(m[1], 16)
    if m := re.fullmatch(r"([0-9a-f]{1,2})h?\s*~\s*([0-9a-f]{1,2})h", c):
        return int(m[1], 16), int(m[2], 16)
    return None


# --- records (items 3, 4, 6) ------------------------------------------------------------------------------------------
TYPED_HEAD = {"name": ("Description", "Error code Description"), "sub_index": ("Sub-Index",), "access": ("Read or Write", "R/W"),
              "data_type": ("Data Type",), "default": ("預設值", "Default"), "reference_value": ("參考值", "Example Value"),
              "unit": ("Unit", "單位"), "range": ("Range", "範圍")}
NOTE_HEAD = ("備註", "Remark", "Note", "描述", "說明", "功能說明", "重要注意事項", "限制行為", "Specification", "DEXMART驅動器 是否支援")
ACCESS = {"read only": "ro", "r": "ro", "read/write": "rw", "rw": "rw", "write only": "wo", "w": "wo"}
CAUTION = ("依機種不同預設值也會不一樣", "設定為 0 時效果", "可依不同機種自行設定")  # item 4: the row qualifies the value


# Lookup-1.1 (2026-10-29, Lookup-1 Result ruling 9): in three T10 tables (17.5.2.1, 17.6.6.2, 17.7.8.1) docling merged the
# header cells `Object` | `Description` into one cell spanning both columns, so the pipe header repeats `Object Description`.
# The PDF header is the same as every other T10 table (`reviews/2026-10-29-Lookup1-pdfcheck.md`). Only the labels used for
# `cells` / `typed` are split; `table_header` and every cell value stay verbatim. Exact whole-header match, T10 only.
MERGED_HEAD = ("T10", ["Object Description", "Object Description", "Data Type", "功能說明", "重要注意事項"],
               ["Object", "Description", "Data Type", "功能說明", "重要注意事項"])


def header_labels(tid: str, head: list[str]) -> list[str]:
    """Header labels of an in-scope table; the Lookup-1.1 merged-header split, or the verbatim labels."""
    t, merged_head, split_head = MERGED_HEAD
    return list(split_head) if tid == t and head == merged_head else head


def typed(cells: list[list[str]], row_text: str) -> dict:
    """Item 4 typed view (trace only): filled only from a header that states the field."""
    out = {k: None for k in ("name", "sub_index", "access", "data_type", "default", "reference_value", "unit", "range")}
    for field, heads in TYPED_HEAD.items():
        v = next((c for h, c in cells[1:] if h in heads), None)  # never the key column
        out[field] = v if v else None
    if out["access"] is not None:
        out["access"] = {"verbatim": out["access"], "code": ACCESS.get(n(out["access"]).strip())}
    out["notes"] = [[h, c] for h, c in cells[1:] if h in NOTE_HEAD and c] or None
    out["typed_caution"] = [c for c in CAUTION if c in row_text] or None
    return out


def chunk_records(c: dict, report: dict | None = None) -> list[dict]:
    """Item 6: the in-scope rows of one chunk as item 4 records (before dedupe)."""
    out = []
    for tb in tables(c["text"]):
        a = allowed(c, tb["header"])
        if a is None:
            if report is not None:
                _report_outside(c, tb, report)
            continue
        tid, kind, kt = a[0], a[1], a[2]
        nums = section_numbers(c["section_path"])
        fam = FAMILY.get(nums[0]) if tid == "T7" else None
        head = header_labels(tid, split_row(tb["header"]))
        si = head.index("Sub-Index") if "Sub-Index" in head else None
        for m, line in enumerate(tb["rows"], 1):
            cells = split_row(line)
            rid = f"{c['chunk_id']}#t{tb['n']}r{m}"
            if len(cells) != len(head):
                if report is not None:
                    report["unparsable"].append({"record_id": rid, "why": f"{len(cells)} cells under {len(head)} headers"})
                continue
            keys = parse_key_cell(kt, cells[0], tid, head[0])
            if keys is None:
                if report is not None:
                    report["unparsable"].append({"record_id": rid, "why": "key cell", "cell": cells[0]})
                continue
            if si is not None and keys:
                sub = parse_sub(cells[si])
                if sub is None and cells[si] and report is not None:
                    report["unparsable_sub"].append({"record_id": rid, "cell": cells[si]})
                keys = [k | {"sub_lo": sub[0], "sub_hi": sub[1]} if sub else k for k in keys]
            pairs = [[h, x] for h, x in zip(head, cells)]
            rec = {"record_id": rid, "kind": kind, "table_id": tid, "area_row": tid == "T6" and any(x in AREA for x in nums),
                   "keys": keys, "cells": pairs, "table_header": tb["header"], "row_text": line,
                   "section_path": list(c["section_path"]),
                   "applicability": {"doc_id": c["doc_id"], "drive_family": fam, "products": None, "label": fam or UNRESOLVED},
                   "source": {k: c[k] for k in ("chunk_id", "doc_id", "title", "version", "source_sha256", "pages",
                                                "page_granularity", "section_title")},
                   "typed": typed(pairs, line)}
            rec["record_sha256"] = _sha(rec)
            out.append(rec)
    return out


def _report_outside(c: dict, tb: dict, report: dict) -> None:
    """Item 6: a pipe table outside the allow-list whose key column parses as identifiers is reported, not extracted."""
    firsts = [split_row(x)[:1] for x in tb["rows"]]
    firsts = [f[0] for f in firsts if f]
    for t in KEY_TYPES:
        ok = [f for f in firsts if f and parse_key_cell(t, f)]
        if firsts and len(ok) == len(firsts):
            report["outside_allow_list"].append({"chunk_id": c["chunk_id"], "table": tb["n"], "header": split_row(tb["header"])[:1],
                                                 "rows": len(firsts), "parses_as": t})
            return


def source_digest(chunks: list[dict]) -> str:
    """Item 7 (g): sha256 of every chunk the build read, in order (text, source, version, pages, granularity, path)."""
    return _sha([[c["chunk_id"], hashlib.sha256(c["text"].encode()).hexdigest(), c["source_sha256"], c["version"], c["pages"],
                  c["page_granularity"], c["section_path"]] for c in chunks])


def extract(chunks: list[dict]) -> tuple[list[dict], dict]:
    """Item 6: all records, deduplicated by (source_path, table, row_text) keeping the first chunk; build report. A table is
    identified by (section_path, header line): a source file holds a whole chapter, so the header alone would merge distinct
    tables (e.g. 13.2.2.1 / 13.2.2.2) and drop legitimate rows."""
    report = {"unparsable": [], "unparsable_sub": [], "outside_allow_list": [], "dedupe": []}
    seen, out = {}, []
    for c in chunks:
        for rec in chunk_records(c, report):
            dk = (c["source_path"], tuple(c["section_path"]), rec["table_header"], rec["row_text"])
            if dk in seen:
                report["dedupe"].append({"record_id": rec["record_id"], "kept": seen[dk]})
                continue
            seen[dk] = rec["record_id"]
            out.append(rec)
    return out, report


def counts(records: list[dict]) -> dict:
    """Per-table counts in the LOOKUP_EXPECT form (T7 by family)."""
    out = collections.defaultdict(lambda: {"tables": set(), "rows": 0})
    for x in records:
        g = x["table_id"] + (f"/{x['applicability']['drive_family']}" if x["table_id"] == "T7" else "")
        t = x["record_id"].rsplit("r", 1)[0]
        for key in (g, "total"):
            out[key]["tables"].add(t)
            out[key]["rows"] += 1
        if x["area_row"]:
            out[g]["area_rows"] = out[g].get("area_rows", 0) + 1
        if x["table_id"] == "T10" and not x["keys"]:
            out[g]["context_rows"] = out[g].get("context_rows", 0) + 1
    return {k: {**v, "tables": len(v["tables"])} for k, v in sorted(out.items())}


# --- validation (item 7) ----------------------------------------------------------------------------------------------
def _sub_in(cell: str, s: int) -> bool:
    return re.search(rf"(?<![0-9a-f]){s:02x}h?(?![0-9a-z])", n(cell)) is not None


def _key_cell_norm(cell: str) -> str:
    return n(cell)


def validate(records: list[dict], chunks: list[dict]) -> list[dict]:
    """Item 7 (a)-(f); (g) is checked at every load. Returns the failures (empty = pass)."""
    by = {c["chunk_id"]: c for c in chunks}
    fails, reparsed = [], {}
    for x in records:
        rid, cid = x["record_id"], x["source"]["chunk_id"]
        c = by.get(cid)
        if c is None or _sealed(c.get("source_path", "")) or _sealed(cid):  # (f)
            fails.append({"record_id": rid, "check": "f", "why": "not from retrieve.load_chunks() or from a sealed path"})
            continue
        if x["table_id"] not in {a[0] for a in ALLOW} or x["applicability"]["products"] is not None:
            fails.append({"record_id": rid, "check": "f", "why": "outside T1-T10 or carries products"})
        t = c["text"]
        if x["row_text"] not in t.split("\n") or x["table_header"] not in t.split("\n"):  # (a) verbatim lines
            fails.append({"record_id": rid, "check": "a", "why": "row_text / table_header not verbatim in the chunk"})
        if any(cell not in x["row_text"] for _, cell in x["cells"]):
            fails.append({"record_id": rid, "check": "a", "why": "a cell is not in row_text (escaped form)"})
        if cid not in reparsed:  # (b) re-parse the cited chunk
            reparsed[cid] = {y["record_id"]: y for y in chunk_records(c)}
        y = reparsed[cid].get(rid)
        if y is None or _line(y) != _line(x) or _sha({k: v for k, v in x.items() if k != "record_sha256"}) != x["record_sha256"]:
            fails.append({"record_id": rid, "check": "b", "why": "re-parse does not reproduce the record byte for byte"})
        kc = _key_cell_norm(x["cells"][0][1])  # (c)
        sub_cell = next((cell for h, cell in x["cells"] if h == "Sub-Index"), None)
        for k in x["keys"]:
            lo_s, hi_s = render(k["type"], k["lo"]), render(k["type"], k["hi"])
            if lo_s not in kc or hi_s not in kc:
                fails.append({"record_id": rid, "check": "c", "why": f"key {render_key(k)} not in the key cell"})
            if k["sub_lo"] is not None and not (sub_cell and _sub_in(sub_cell, k["sub_lo"]) and _sub_in(sub_cell, k["sub_hi"])):
                fails.append({"record_id": rid, "check": "c", "why": f"sub-index of {render_key(k)} not in the Sub-Index cell"})
        s = x["source"]  # (d)
        if (s["pages"], s["version"], s["source_sha256"], x["section_path"], s["page_granularity"]) != \
                (c["pages"], c["version"], c["source_sha256"], c["section_path"], c["page_granularity"]):
            fails.append({"record_id": rid, "check": "d", "why": "pages / version / source_sha256 / section_path differ from the chunk"})
        nums = section_numbers(c["section_path"])
        fam = FAMILY.get(nums[0]) if x["table_id"] == "T7" else None
        if x["applicability"]["drive_family"] != fam or x["applicability"]["label"] != (fam or UNRESOLVED):
            fails.append({"record_id": rid, "check": "d", "why": "family label differs from the chapter"})
    got = counts(records)  # (e)
    for k, want in LOOKUP_EXPECT.items():
        if got.get(k) != want:
            fails.append({"record_id": None, "check": "e", "why": f"{k}: {got.get(k)} != LOOKUP_EXPECT {want}"})
    for k in got:
        if k not in LOOKUP_EXPECT:
            fails.append({"record_id": None, "check": "e", "why": f"{k}: not in LOOKUP_EXPECT"})
    if len({x["record_id"] for x in records}) != len(records):
        fails.append({"record_id": None, "check": "b", "why": "duplicate record_id"})
    return fails


# --- build and load ---------------------------------------------------------------------------------------------------
def jsonl_text(records: list[dict]) -> str:
    return "".join(_line(x) + "\n" for x in records)


def build(write: bool = True) -> dict:
    """Item 6 / 7: extract, validate (any failure stops the build: nothing is written), write index and meta."""
    chunks = r.load_chunks()
    records, report = extract(chunks)
    fails = validate(records, chunks)
    text = jsonl_text(records)
    meta = {"lookup_source_sha256": source_digest(chunks), "lookup_jsonl_sha256": hashlib.sha256(text.encode()).hexdigest(),
            "LOOKUP_EXPECT": LOOKUP_EXPECT, "counts": counts(records), "n_chunks_read": len(chunks),
            "report": report | {"n_unparsable": len(report["unparsable"]), "n_dedupe": len(report["dedupe"])},
            "cross_checks": cross_checks(records, chunks)}
    if fails:
        print(json.dumps({"validation_failures": fails[:50], "n": len(fails)}, ensure_ascii=False, indent=1))
        raise SystemExit("Lookup-1 build stopped: item 7 validation failed; index not written")
    if write:
        INDEX.parent.mkdir(parents=True, exist_ok=True)
        INDEX.write_text(text, encoding="utf-8", newline="\n")
        r._dump(META, meta)
    return meta


class Index:
    """The loaded lookup index. Refuses a stale index at every load (7g)."""

    def __init__(self, records: list[dict], meta: dict):
        self.records, self.meta = records, meta
        self.by_id = {x["record_id"]: x for x in records}
        self.pos = {x["record_id"]: i for i, x in enumerate(records)}  # document order
        self.by_type = collections.defaultdict(list)
        for x in records:
            for k in x["keys"]:
                self.by_type[k["type"]].append((k, x))


def load(index: Path = INDEX, meta: Path = META, chunks: list[dict] | None = None) -> Index:
    """Item 7 (g): recompute lookup_source_sha256 from the current chunks; refuse on a mismatch."""
    if not index.exists() or not meta.exists():
        raise SystemExit("no lookup index: python3 lookup.py --build")
    m = json.loads(meta.read_text("utf-8"))
    chunks = r.load_chunks() if chunks is None else chunks
    if source_digest(chunks) != m["lookup_source_sha256"]:
        raise SystemExit("stale lookup index: rebuild")
    raw = index.read_bytes()
    if hashlib.sha256(raw).hexdigest() != m["lookup_jsonl_sha256"]:
        raise SystemExit("stale lookup index: rebuild (lookup.jsonl differs from its meta)")
    return Index([json.loads(x) for x in raw.decode("utf-8").splitlines()], m)


# --- cross-checks (item 8; reported, not gating) ----------------------------------------------------------------------
def cross_checks(records: list[dict], chunks: list[dict]) -> dict:
    by_tab = collections.defaultdict(lambda: {"rows": 0, "pages": [10 ** 6, 0]})
    for x in records:
        g = x["table_id"] + (f"/{x['applicability']['drive_family']}" if x["table_id"] == "T7" else "")
        by_tab[g]["rows"] += 1
        p = x["source"]["pages"]
        by_tab[g]["pages"] = [min(by_tab[g]["pages"][0], p[0]), max(by_tab[g]["pages"][1], p[1])]
    groups = collections.defaultdict(list)  # (b) keys whose records differ (single-valued keys, same sub-index)
    for x in records:
        if x["area_row"]:
            continue
        for k in x["keys"]:
            if k["lo"] == k["hi"]:
                groups[(k["type"], k["lo"], k["sub_lo"], k["sub_hi"])].append(x)
    differ = {}
    for (t, v, sl, sh), xs in sorted(groups.items(), key=lambda kv: (kv[0][0], kv[0][1], kv[0][2] is not None, kv[0][2] or 0)):
        if len({_sig(x) for x in xs}) > 1:
            differ[render_key(_k(t, v, sub=(sl, sh)))] = len(xs)
    in_rows = {x["source"]["chunk_id"] for x in records}
    p0111 = [c["chunk_id"] for c in chunks if c["chunk_id"] not in in_rows and r.contains(c["text"], "01-11")]
    return {"a_counts_by_table": dict(sorted(by_tab.items())), "b_keys_whose_records_differ": differ,
            "b_01_11": {"T1": [x["record_id"] for x in records if x["table_id"] == "T1" and x["keys"][0]["lo"] == 111],
                        "document_path_chunks_outside_tables": p0111,
                        "note": "T1 gives 01-11 預設值 6; the out-of-scope 17.11 TwinCAT list (canopen s191) gives 5 (item 2); not reconciled here"},
            "c_dropped_and_dedupe": "see report.unparsable / report.dedupe", "d_skill_json": skill_cross_check(records, chunks)}


def skill_cross_check(records: list[dict], chunks: list[dict]) -> dict:
    """8 (d): each skill parameter / object number is classified; no value is copied."""
    try:
        ps = [x["key"] for x in json.loads((SKILL_DATA / "parameters.json").read_text("utf-8"))["parameters"]]
        os_ = [x["index"] for x in json.loads((SKILL_DATA / "objects.json").read_text("utf-8"))["objects"]]
    except (OSError, KeyError, ValueError):
        return {"available": False}

    def cls(t: str, lo: int, hi: int, token: str) -> str:
        if any(k["type"] == t and k["lo"] <= lo and hi <= k["hi"] and not x["area_row"] for k, x in
               ((k, x) for x in records for k in x["keys"])):
            return "table record"
        if any(r.contains(c["text"], token) for c in chunks):
            return "document-path only"
        return "not in the corpus as a number"
    out = {"parameters": {}, "objects": {}}
    for p in ps:
        v = int(p[:2]) * 100 + int(p[3:])
        out["parameters"][p] = cls("param", v, v, p)
    for o in os_:
        m = re.fullmatch(r"([0-9A-Fa-f]{4})h(?:-([0-9A-Fa-f]{4})h)?", o)
        lo, hi = int(m[1], 16), int(m[2] or m[1], 16)
        out["objects"][o] = cls("obj", lo, hi, f"{lo:04x}h")
    out["n"] = {"parameters": len(ps), "objects": len(os_)}
    return out


# --- detection (item 10) ----------------------------------------------------------------------------------------------
_TB, _TE = r._TB, r._TE
_RX_HEX = re.compile(_TB + "(?:" + r._HEX.pattern + ")" + _TE)  # frozen B2 hex form, whole token
_RX_ABORT_SP = re.compile(_TB + r"([0-9a-f]{4}) ([0-9a-f]{4})h" + _TE)  # the abort inner-space form (lookup.py's own)
_RX_IDX_COLON = re.compile(_TB + r"((?=[0-9a-f]*[0-9])[0-9a-f]{4}):([0-9a-f]{1,2})h?" + _TE)  # 3046:01 (item 5)
_RX_PARAM_TOK = re.compile(_TB + r._PARAM_TOK.pattern + _TE)  # p07-23 / p07.23
_RX_BYTES = re.compile(_TB + r"(?:[0-9a-f]{2} ){2,}[0-9a-f]{2}" + _TE)  # IDENT (iv): never a key
_SUB_COLON = re.compile(r":\s?([0-9a-f]{1,2})h?" + _TE)
_SUB_WORD = re.compile(r"\s?(?:sub-index|sub index|subindex|sub|子索引)\s?:?\s?(?:0x([0-9a-f]{1,2})|([0-9a-f]{1,2})h|([0-9]{1,3}))" + _TE)
CUES = {"abort": re.compile(r"(?<![a-z])abort|中止|中斷"), "emcy": re.compile(r"(?<![a-z])(?:emcy|emergency)|緊急"),
        "can_id": re.compile(r"(?<![a-z])(?:cob|can-id|can id)"),
        "mit_err": re.compile(r"(?<![a-z])mit(?![a-z])|錯誤碼|error code|(?<![a-z])fault|故障")}


def _sub_after(t: str, end: int) -> tuple[int | None, int]:
    if m := _SUB_COLON.match(t, end):
        return int(m[1], 16), m.end()
    if m := _SUB_WORD.match(t, end):
        v = int(m[1], 16) if m[1] else int(m[2], 16) if m[2] else int(m[3])  # decimal only after sub / sub-index / 子索引
        return (v, m.end()) if v <= 0xFF else (None, end)
    return None, end


def detect(question: str) -> list[dict]:
    """Item 10: keys in order of first occurrence; each hex token claimed by at most one type (abort, emcy, can_id,
    mit_err, then obj only if no cue claimed it); param from IDENT (iii), the B2 text forms and P-forms.
    Returns [{type, value, sub, rule, form, start, end}] (offsets in the normalised question)."""
    t = n(question)
    cue = {k: bool(rx.search(t)) for k, rx in CUES.items()}
    found, taken = [], []

    def free(a: int, b: int) -> bool:
        return all(b <= x or a >= y for x, y in taken)
    for m in _RX_BYTES.finditer(t):
        taken.append(m.span())
    for m in _RX_ABORT_SP.finditer(t):
        if not free(*m.span()):
            continue
        taken.append(m.span())
        if cue["abort"]:
            found.append({"type": "abort", "value": int(m[1] + m[2], 16), "sub": None, "rule": "abort: 8 hex digits + cue",
                          "form": "spaced", "start": m.start(), "end": m.end()})
    for m in _RX_IDX_COLON.finditer(t):
        if not free(*m.span()):
            continue
        v = int(m[1], 16)
        taken.append(m.span())
        if 0x1000 <= v <= 0x6FFF:
            found.append({"type": "obj", "value": v, "sub": int(m[2], 16), "rule": "obj: index:sub", "form": "colon",
                          "start": m.start(), "end": m.end()})
    for m in _RX_HEX.finditer(t):
        if not free(*m.span()):
            continue
        digits, form = (m[1], "0x") if m[1] is not None else (m[2], "h")
        v, nd = int(digits, 16), len(digits)
        taken.append(m.span())
        k = None
        if nd == 8 and cue["abort"]:
            k = ("abort", "abort: 8 hex digits + cue")
        elif nd == 4 and cue["emcy"]:
            k = ("emcy", "emcy: 4 hex digits + cue")
        elif nd == 3 and cue["can_id"]:
            k = ("can_id", "can_id: 3 hex digits + cue")
        elif form == "0x" and nd <= 2 and v <= 0xF and cue["mit_err"]:
            k = ("mit_err", "mit_err: 0x 1-2 digits <= 0xF + cue")
        elif nd == 4 and 0x1000 <= v <= 0x6FFF:
            k = ("obj", "obj: 4 hex digits 1000h-6FFFh, no cue claim")
        if k is None:
            continue
        sub, end = _sub_after(t, m.end()) if k[0] == "obj" else (None, m.end())
        found.append({"type": k[0], "value": v, "sub": sub, "rule": k[1], "form": form, "start": m.start(), "end": end})
    for m in r.IDENT.finditer(t):  # IDENT (iii) NN-NN: bit ranges and `method 11-14` already excluded
        if re.fullmatch(r"[0-9]{2}-[0-9]{2}", m.group()) and free(*m.span()):
            taken.append(m.span())
            g, x = m.group().split("-")
            found.append({"type": "param", "value": int(g) * 100 + int(x), "sub": None, "rule": "param: IDENT (iii)",
                          "form": "NN-NN", "start": m.start(), "end": m.end()})
    for rx, name in ((_RX_PARAM_TOK, "param: P-form"), (r._PARAM_TXT, "param: B2 text form")):
        for m in rx.finditer(t):
            if free(*m.span()):
                taken.append(m.span())
                found.append({"type": "param", "value": int(m[1]) * 100 + int(m[2]), "sub": None, "rule": name,
                              "form": "P" if rx is _RX_PARAM_TOK else "text", "start": m.start(), "end": m.end()})
    out, seen = [], set()
    for k in sorted(found, key=lambda k: (k["start"], k["end"])):
        if (k["type"], k["value"], k["sub"]) not in seen:
            seen.add((k["type"], k["value"], k["sub"]))
            out.append(k)
    return out


# --- the lookup lane (item 11) ----------------------------------------------------------------------------------------
def match_type(q: dict, k: dict, x: dict) -> str | None:
    """exact / range / broad for a requested key against one record key; None when it does not match."""
    if k["type"] != q["type"] or not (k["lo"] <= q["value"] <= k["hi"]):
        return None
    merged = sum(1 for y in x["keys"] if y["type"] == k["type"]) > 1
    s, sl, sh = q.get("sub"), k["sub_lo"], k["sub_hi"]
    if s is not None and sl is not None and not (sl <= s <= sh):
        return None
    if merged:
        return "broad"
    if k["lo"] != k["hi"]:
        return "range"
    if s is None:
        return "exact"
    if sl is None:
        return "broad"
    return "exact" if sl == sh else "range"


def group_of(x: dict) -> tuple:
    return (x["table_id"], x["applicability"]["drive_family"], tuple(x["section_path"]))


def _group_rank(g: tuple, first_pos: int) -> tuple:
    name = g[0] + (f"/{g[1]}" if g[0] == "T7" else "")
    return (GROUP_ORDER.index(name) if name in GROUP_ORDER else len(GROUP_ORDER), first_pos)


def matches(ix: Index, q: dict) -> list[dict]:
    """All matches of one key (area rows never; range rows only when no exact record exists), in item 11 order."""
    ms = []
    for k, x in ix.by_type.get(q["type"], ()):
        if x["area_row"]:
            continue
        mt = match_type(q, k, x)
        if mt:
            ms.append({"record_id": x["record_id"], "match": mt, "matched_key": render_key(k)})
    best = {}
    for m in ms:  # one entry per record (a record listing the index twice keeps its first key)
        best.setdefault(m["record_id"], m)
    ms = list(best.values())
    if any(m["match"] == "exact" for m in ms):
        ms = [m for m in ms if m["match"] != "range"]
    groups = collections.OrderedDict()
    for m in sorted(ms, key=lambda m: ix.pos[m["record_id"]]):
        groups.setdefault(group_of(ix.by_id[m["record_id"]]), []).append(m)
    order = sorted(groups, key=lambda g: _group_rank(g, ix.pos[groups[g][0]["record_id"]]))
    out, i = [], 0
    while any(i < len(groups[g]) for g in order):  # round robin across groups (FF7)
        out += [groups[g][i] for g in order if i < len(groups[g])]
        i += 1
    return out


def _sig(x: dict) -> tuple:
    """Non-key cells (neither the key column nor Sub-Index), whitespace collapsed."""
    return tuple(" ".join(c.split()) for h, c in x["cells"][1:] if h != "Sub-Index")


def restrictions(ix: Index, ms: list[dict], truncated: bool) -> list[str]:
    """Item 14 key-level codes over all matches of the key (before the cap)."""
    xs = [ix.by_id[m["record_id"]] for m in ms]
    fams = {x["applicability"]["drive_family"] for x in xs} - {None}
    ctx = {tuple(x["section_path"]) for x in xs}
    by_sub = collections.defaultdict(set)
    for m, x in zip(ms, xs):
        k = next(k for k in x["keys"] if render_key(k) == m["matched_key"])
        by_sub[(k["sub_lo"], k["sub_hi"])].add(_sig(x))
    out = []
    if len(fams) > 1:
        out.append("MULTI_FAMILY")
    if len(ctx) > 1:
        out.append("CONTEXT_VARIANTS")
    if any(len(v) > 1 for v in by_sub.values()):
        out.append("VALUE_CONFLICT")
    if truncated:
        out.append("TRUNCATED")
    return out


CODES = ("BROAD_MATCH", "RANGE_MATCH", "APPLICABILITY_UNRESOLVED", "MULTI_FAMILY", "CONTEXT_VARIANTS", "VALUE_CONFLICT",
         "TRUNCATED", "SCOPE_DOCUMENTS")


def lane(ix: Index, question: str) -> dict:
    """Item 11: detected keys -> capped rows (8 per key, 24 per package), every match in the trace. Never reads or
    changes the document lanes, RRF, the reranker, the top 6 or last_route."""
    keys = detect(question)
    rows, trace_m, per_key, total = [], [], [], 0
    truncated_any, no_record = False, False
    for q in keys:
        ms = matches(ix, q)
        room = max(0, min(CAP_KEY, CAP_PACKAGE - total))
        kept, over = ms[:room], len(ms) > room
        truncated_any |= over
        no_record |= not ms
        kc = restrictions(ix, ms, over)
        total += len(kept)
        per_key.append({"requested_key": render_req(q), "type": q["type"], "n_matches": len(ms), "n_kept": len(kept),
                        "codes": kc})
        for i, m in enumerate(ms):
            trace_m.append({"requested_key": render_req(q), "type": q["type"], **m, "kept": i < len(kept)})
        for m in kept:
            x = ix.by_id[m["record_id"]]
            codes = set(kc) | {"APPLICABILITY_UNRESOLVED", "SCOPE_DOCUMENTS"}
            if m["match"] == "broad":
                codes.add("BROAD_MATCH")
            if m["match"] == "range":
                codes.add("RANGE_MATCH")
            rows.append({"record": x, "requested_key": render_req(q), "type": q["type"], "matched_key": m["matched_key"],
                         "match": m["match"], "claim_restrictions": [c for c in CODES if c in codes]})
    return {"keys": keys, "rows": rows, "matches": trace_m, "per_key": per_key, "truncated": truncated_any,
            "no_record": no_record}


# --- eligible set (item 17; independent of detect()) ------------------------------------------------------------------
def written_forms(t: str, v: int) -> re.Pattern:
    """Item 5 written forms of one key, generated from the key value (not the detector's patterns), on normalised text."""
    tb, te = r"(?<![0-9a-z_])", r"(?![0-9a-z_])"
    if t in ("obj", "emcy"):
        h = f"{v:04x}"
        alts = [f"0x{h}", f"{h}h"] + ([rf"{h}(?=:[0-9a-f]{{1,2}}h?{te})"] if t == "obj" else [])
    elif t == "can_id":
        h = f"{v:03x}"
        alts = [f"0x{h}", f"{h}h"]
    elif t == "abort":
        h = f"{v:08x}"
        alts = [f"0x{h}", f"{h}h", f"{h[:4]} {h[4:]}h"]
    elif t == "mit_err":
        alts = [f"0x0?{v:x}"]
    else:
        g, x = f"{v // 100:02d}", f"{v % 100:02d}"
        return re.compile(rf"{tb}(?:p?{g}-{x}|p{g}\.{x}){te}|(?:參數|{tb}param(?:eter)?) ?{g}{x}{te}")
    return re.compile(tb + "(?:" + "|".join(alts) + ")" + te)


def gold_keys(chunk: dict) -> set[tuple[str, int]]:
    """Single-value keys in the first cell of in-scope, non-area rows (lines starting with '|') of one chunk."""
    out = set()
    for tb in tables(chunk["text"]):
        a = allowed(chunk, tb["header"])
        if a is None or (a[0] == "T6" and any(x in AREA for x in section_numbers(chunk["section_path"]))):
            continue
        head = split_row(tb["header"])
        for line in tb["rows"]:
            cells = split_row(line)
            ks = parse_key_cell(a[2], cells[0], a[0], head[0]) if cells else None
            if ks and len(ks) == 1 and ks[0]["lo"] == ks[0]["hi"]:
                out.add((ks[0]["type"], ks[0]["lo"]))
    return out


def key_name(t: str, v: int) -> str:
    return f"{t}:{render(t, v).replace(' ', '')}"


def eligible(sets: dict | None = None, chunks: list[dict] | None = None) -> dict:
    """Item 17: a question is eligible with key k if a gold chunk holds an in-scope, non-area row whose first cell is the
    single value k and the normalised question contains k in an item 5 written form. Ids and keys only."""
    import llm1
    sets = sets or llm1.dev_sets()
    by = {c["chunk_id"]: c for c in (chunks or r.load_chunks())}
    gk = {cid: gold_keys(c) for cid, c in by.items()}
    out, by_set = {}, {}
    for s, qs in sets.items():
        by_set[s] = 0
        for q in qs:
            nq = n(q["question"])
            ks = sorted({k for cid in q.get("relevant_chunk_ids", []) for k in gk.get(cid, ())
                         if written_forms(*k).search(nq)})
            if ks:
                out[q["id"]] = [key_name(*k) for k in ks]
                by_set[s] += 1
    return {"stage": "Lookup-1", "item": 17, "rule": "eligible with key k: a relevant_chunk_ids chunk holds an in-scope non-area row "
            "(T1-T10 allow-list, line starting with '|') whose first cell is the single value k, and the normalised question "
            "contains k in an item 5 written form; independent of lookup.detect", "n_questions": sum(map(len, sets.values())),
            "n_eligible": len(out), "by_set": by_set, "eligible": dict(sorted(out.items()))}


# --- spot sample (item 9) ---------------------------------------------------------------------------------------------
STRATA = ("T1", "T2", "T3", "T4", "T5", "T6", "T7/OMSX", "T9", "T10", "T7/merged")


def merged(x: dict) -> bool:
    return sum(1 for k in x["keys"] if k["type"] == "obj") > 1


def spot_sample(ix: Index, seed: str) -> list[dict]:
    """Item 9: 10 records, order sha256(seed + record_id), one per stratum in fixed order; at least 2 merged-cell rows
    (the T9 pick, then the T6 pick, is replaced by the next merged-cell row when needed)."""
    order = lambda x: hashlib.sha256((seed + x["record_id"]).encode()).hexdigest()  # noqa: E731
    pool = {
        "T6": [x for x in ix.records if x["table_id"] == "T6" and not x["area_row"]],
        "T7/OMSX": [x for x in ix.records if x["table_id"] == "T7" and x["applicability"]["drive_family"] == "OMSX"],
        "T7/merged": [x for x in ix.records if x["table_id"] == "T7" and merged(x)],
    }
    picks = []
    for s in STRATA:
        xs = pool.get(s) or [x for x in ix.records if x["table_id"] == s and x["keys"]]
        xs = [x for x in xs if x["keys"] and x not in [p for _, p in picks]]
        picks.append((s, min(xs, key=order)))
    for s in ("T9", "T6"):
        if sum(merged(p) for _, p in picks) >= 2:
            break
        cand = sorted((x for x in ix.records if merged(x) and x not in [p for _, p in picks]), key=order)
        i = next(i for i, (st, _) in enumerate(picks) if st == s)
        picks[i] = (f"{s} replaced by a merged-cell row", cand[0])
    return [{"stratum": s, "record_id": x["record_id"], "order": order(x)} for s, x in picks]


def _pdf(doc_id: str, version: str) -> str:
    docs = json.loads(r.MANIFEST.read_text("utf-8"))["documents"]
    base = version.rsplit("-p", 1)[0] if re.search(r"-p[0-9]+$", version) else version
    d = next((d for d in docs if d["doc_id"] == doc_id and d["version"] == base), None) or \
        next((d for d in docs if d["doc_id"] == doc_id and version.startswith(d["version"])), None)
    return Path(d["source_pdf"]).name if d else "?"


def spot_sheet(ix: Index, seed: str) -> str:
    rows = spot_sample(ix, seed)
    out = ["# Lookup-1 operator spot-check (item 9, OA-1)", "",
           f"Seed (`lookup_jsonl_sha256`, as written to `eval/results/Lookup1_dev.json`): `{seed}`",
           "Order: sha256(seed + record_id), strata T1, T2, T3, T4, T5, T6 (non-area), T7-OMSX, T9, T10, one T7 merged multi-index row; "
           "at least 2 merged-cell rows (the T9 pick, then the T6 pick, is replaced when needed).",
           "Rule: 10 / 10 required. Only the operator marks ✓ / ✗, against the PDF in `/data/Dexmart/tech file/`. "
           "Any ✗: parser fix, item 7 re-run, a new sheet (new seed), a new 10; the failed record becomes a test fixture. "
           "Ten rows meet D8's adoption step; they do not certify all rows.", "",
           "| # | stratum | record_id | PDF file | pages (granularity) | key | ✓ / ✗ |", "|---|---|---|---|---|---|---|"]
    for i, s in enumerate(rows, 1):
        x = ix.by_id[s["record_id"]]
        p = x["source"]["pages"]
        pg = f"{p[0]}" if p[0] == p[1] else f"{p[0]}–{p[1]}"
        key = ", ".join(render_key(k) for k in x["keys"])
        out.append(f"| {i} | {s['stratum']} | `{x['record_id']}` | {_pdf(x['source']['doc_id'], x['source']['version'])} | "
                   f"{pg} ({x['source']['page_granularity']}) | `{key}` |  |")
    out += ["", "Verbatim header and row of each record (as in the chunk; compare with the PDF table):", ""]
    for i, s in enumerate(rows, 1):
        x = ix.by_id[s["record_id"]]
        out += [f"## {i}. `{x['record_id']}`", "", f"- section_path: {' > '.join(x['section_path'])}",
                f"- applicability: {x['applicability']['label']}", "", "```", x["table_header"], x["row_text"], "```", ""]
    return "\n".join(out)


def write_spot_sheet() -> Path:
    """Item 9: only after item 7 passes and lookup_jsonl_sha256 is written to Lookup1_dev.json."""
    ix = load()
    if validate(ix.records, r.load_chunks()):
        raise SystemExit("item 7 validation fails: no spot sample")
    if not DEV_ON.exists():
        raise SystemExit("run python3 package2.py --replay-dev --lookup first (writes lookup_jsonl_sha256)")
    seed = json.loads(DEV_ON.read_text("utf-8"))["manifest"]["lookup_jsonl_sha256"]
    if seed != ix.meta["lookup_jsonl_sha256"]:
        raise SystemExit("Lookup1_dev.json was made with another lookup.jsonl: re-run package2.py --replay-dev --lookup")
    out = ROOT / "reviews" / f"{datetime.date.today().isoformat()}-Lookup1-spotcheck.md"
    out.write_text(spot_sheet(ix, seed) + "\n", encoding="utf-8", newline="\n")
    return out


# --- show (item 21) ---------------------------------------------------------------------------------------------------
def show(key: str) -> list[dict]:
    """Records for one key. Keys only: the whole argument must be one key form (never a question)."""
    t = n(key).strip()
    cands = []
    if m := re.fullmatch(r"([0-9a-f]{4}) ?([0-9a-f]{4})h|0x([0-9a-f]{8})|([0-9a-f]{8})h", t):
        cands.append({"type": "abort", "value": int(m[3] or m[4] or (m[1] + m[2]), 16), "sub": None})
    elif m := re.fullmatch(r"p?((?:0[1-9]|1[01]))[-.]([0-9]{2})", t):
        cands.append({"type": "param", "value": int(m[1]) * 100 + int(m[2]), "sub": None})
    elif m := re.fullmatch(r"0x([0-9a-f]{1,2})", t):
        cands.append({"type": "mit_err", "value": int(m[1], 16), "sub": None})
    elif m := re.fullmatch(r"(?:0x([0-9a-f]{3})|([0-9a-f]{3})h)", t):
        cands.append({"type": "can_id", "value": int(m[1] or m[2], 16), "sub": None})
    elif m := re.fullmatch(r"(?:0x([0-9a-f]{4})|([0-9a-f]{4})h?)(?::([0-9a-f]{1,2})h?)?", t):
        v, s = int(m[1] or m[2], 16), (int(m[3], 16) if m[3] else None)
        cands.append({"type": "obj", "value": v, "sub": s})
        if s is None:
            cands.append({"type": "emcy", "value": v, "sub": None})
    else:
        raise SystemExit("--show accepts one key only (e.g. 3046h, 3046h:01h, 07-23, 0x2, 601h, \"0503 0000h\")")
    ix = load()
    out = []
    for q in cands:
        for m in matches(ix, q):
            x = ix.by_id[m["record_id"]]
            out.append({"requested_key": render_req(q), "type": q["type"], "match": m["match"], "matched_key": m["matched_key"],
                        "record_id": x["record_id"], "table_id": x["table_id"], "section_path": x["section_path"],
                        "applicability": x["applicability"]["label"], "pages": x["source"]["pages"],
                        "table_header": x["table_header"], "row_text": x["row_text"]})
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--build", action="store_true")
    g.add_argument("--validate", action="store_true")
    g.add_argument("--eligible", action="store_true")
    g.add_argument("--spot-sample", action="store_true")
    g.add_argument("--show", metavar="KEY")
    a = ap.parse_args()
    if a.build:
        m = build()
        print(json.dumps({"counts": m["counts"], "lookup_jsonl_sha256": m["lookup_jsonl_sha256"],
                          "lookup_source_sha256": m["lookup_source_sha256"], "n_unparsable": m["report"]["n_unparsable"],
                          "n_unparsable_sub": len(m["report"]["unparsable_sub"]), "n_dedupe": m["report"]["n_dedupe"],
                          "outside_allow_list": len(m["report"]["outside_allow_list"])}, ensure_ascii=False))
    elif a.validate:
        ix = load()
        fails = validate(ix.records, r.load_chunks())
        print(json.dumps({"records": len(ix.records), "failures": fails}, ensure_ascii=False, indent=1))
        return 1 if fails else 0
    elif a.eligible:
        res = eligible()
        r._dump(ELIGIBLE, res)
        print(json.dumps({"n_eligible": res["n_eligible"], "by_set": res["by_set"]}))
    elif a.spot_sample:
        print(write_spot_sheet())
    else:
        print(json.dumps(show(a.show), ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.modules["lookup"] = sys.modules["__main__"]
    sys.exit(main())
