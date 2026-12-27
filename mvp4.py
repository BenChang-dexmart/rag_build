#!/usr/bin/env python3
"""MVP-4: end-to-end answers on corpus_v3 (decision 23). The LLM writes claims with exact quotes; a claim whose quote is not
in its passage, or whose numbers are not in its quote, is dropped; the reply and its page citations are built from the
surviving claims by code, so every cited page holds its quote.

Host or laptop:  DEXRAG_MVP=3 python3 mvp4.py requests [--questions FILE]   T48 top k (6, 10) per question -> gpu_job/mvp4_requests.jsonl
Host:            .venv-llm/bin/python llm1_host.py requests --file gpu_job/mvp4_requests.jsonl --model M --out-dir gpu_job/mvp4_out
Laptop:          DEXRAG_MVP=3 python3 mvp4.py merge                         gpu_job/mvp4_result.tgz (gpu_mvp4.sh) into index_mvp3/ and gpu_job/
Laptop:          DEXRAG_MVP=3 python3 mvp4.py answers [--questions FILE]    outputs -> eval/results/MVP4_<set>_answers.jsonl

A question whose product route is empty gets the clarify reply without an LLM call (no product named).
"""
from __future__ import annotations

import argparse
import ast
import collections
import functools
import json
import math
import operator
import os
import re
import sys
import unicodedata
from decimal import Decimal
from pathlib import Path

import asked
import mvp3_gpu as m3  # exits without DEXRAG_MVP=3
import mvp_index
import reply_language
import retrieve

ROOT = m3.ROOT
PROMPTS = ROOT / "mvp4_prompts"
REQ, OUT = m3.JOB / "mvp4_requests.jsonl", m3.JOB / "mvp4_out"
KS = (6, 10)  # decision 23.3: measured on dev, the lower error rate wins
MODELS = ("gemma4-26b-moe", "qwen3-14b", "qwen3.6-27b",  # the LLM1 candidates (llm1_host.MODELS)
          "qwen3.6-27b-int4", "qwen3.6-35b-a3b-awq", "qwen3-14b-awq", "qwen3-8b-awq")  # HW-1 4-bit candidates
MAX_TOKENS = 3500  # eight long claims fit (a reply cut here reads as no answer); with the longest prompt still under deploy.config.MAX_MODEL_LEN
CLAIMS_ASKED = 8  # the most claims the system prompts ask for; SCHEMA stops a reply that writes on
SCHEMA = {"type": "object", "additionalProperties": False, "required": ["status", "claims", "answer_type"],
          "properties": {"status": {"type": "string", "enum": ["answer", "insufficient"]},
                         "claims": {"type": "array", "maxItems": 8, "items": {
                             "type": "object", "additionalProperties": False, "required": ["text", "passage", "quote"],
                             "properties": {"text": {"type": "string"}, "passage": {"type": "integer"},
                                            "quote": {"type": "string"}}}},
                         "answer_type": {"type": "string", "enum": ["concise", "detailed"]}}}  # PH-10: layout only
ROW_CLAIM = {"type": "object", "additionalProperties": False, "required": ["passage", "row", "key", "columns"],
             "properties": {"passage": {"type": "integer"}, "row": {"type": "string"}, "key": {"type": "string"},
                            "columns": {"type": "array", "items": {"type": "string"}}}}


def fact_schema() -> dict:
    """The fact route's output schema: SCHEMA itself (the same object) unless DEXRAG_ROWNUM=1, then a claim is either
    the row form (C, row_fact) or the quote form."""
    if not rownum_on():
        return SCHEMA
    claims = SCHEMA["properties"]["claims"]
    return SCHEMA | {"properties": SCHEMA["properties"] | {"claims": {
        "type": "array", "maxItems": claims["maxItems"], "items": {"anyOf": [ROW_CLAIM, claims["items"]]}}}}
# DEXRAG_CASES (docs/briefs/2026-12-22/fable-redesign.md section 3, A2): the model lists the printed cases first, then
# concludes. Guided decoding writes the keys in this order. `claims` keeps SCHEMA's limit.
CASES_SCHEMA = {"type": "object", "additionalProperties": False, "required": ["cases", "status", "claims", "answer_type"],
                "properties": {"cases": {"type": "array", "maxItems": 8, "items": {
                                   "type": "object", "additionalProperties": False, "required": ["condition", "text", "passage", "quote"],
                                   "properties": {"condition": {"type": "string"}, **SCHEMA["properties"]["claims"]["items"]["properties"]}}},
                               "status": {"type": "string", "enum": ["answer", "cases", "insufficient"]},
                               "claims": SCHEMA["properties"]["claims"], "answer_type": SCHEMA["properties"]["answer_type"]}}
# DEXRAG_COMPLETE with DEXRAG_CHATWRITE: the row and its column are copied before the sentence is written (a row holds the values of
# several things), and whether a value is the one given earlier in the chat is a field: `compared` says it in the program's words.
CHAT_SCHEMA = {"type": "object", "additionalProperties": False, "required": ["status", "claims", "compared", "answer_type"],
               "properties": {"status": SCHEMA["properties"]["status"],
                              "claims": {"type": "array", "maxItems": SCHEMA["properties"]["claims"]["maxItems"], "items": {
                                  "type": "object", "additionalProperties": False, "required": ["passage", "quote", "column", "text"],
                                  "properties": {"passage": {"type": "integer"}, "quote": {"type": "string"},
                                                 "column": {"type": "string"}, "text": {"type": "string"}}}},
                              "compared": {"type": "object", "additionalProperties": False, "required": ["earlier", "is"],
                                           "properties": {"earlier": {"type": "string"}, "is": {"type": "string", "enum": ["same", "different", "none"]}}},
                              "answer_type": SCHEMA["properties"]["answer_type"]}}
CASES_SAID = {"zh": {"lead": "答案要看是哪一種情況，手冊印的各情況如下：",
                     "left": "另有 {n} 種情況的內容無法自動確認，沒有列出，請由工程人員確認。",
                     "full": "一次最多列 {n} 種情況，手冊可能還印有其他情況，可以請工程人員確認。",
                     "ask": "請告訴我您的是哪一種情況。"},
              "en": {"lead": "The answer depends on which case applies; the manuals print:",
                     "left": "Not listed: {n} more case(s) that could not be confirmed automatically; please have an engineer confirm.",
                     "full": "At most {n} cases are listed at a time; the manuals may print more, and an engineer can confirm.",
                     "ask": "Please tell me which case is yours."}}
CASES_MAX = CASES_SCHEMA["properties"]["cases"]["maxItems"]
CLARIFY = {"zh": "請問您使用的是哪一個產品型號（例如 BVP、DEV、EV、M1、OMS、PJI）？確認型號後我再查對應手冊。",
           "en": "Which product model are you using (for example BVP, DEV, EV, M1, OMS, PJI)? I will check its manual once I know."}
# the last line of an answer that lost a sentence to check(); the sentence itself is never shown
LEFT_OUT = {"zh": "另有內容未通過核對，沒有列出；請看出處的手冊原頁。",
            "en": "Further content did not pass the check and is not listed; please see the cited manual page."}
# after it, when the model wrote as many claims as it was asked for or as it may: a further one would be lost without a word
CAPPED = {"zh": "可能還有其他內容未列出；請看出處的手冊原頁。",
          "en": "There may be more than is listed here. Please see the cited manual pages."}
ABSTAIN = {"zh": "手冊裡沒有找到這個問題的答案，建議轉給工程部確認。",
           "en": "The manuals do not answer this question; please ask our engineering team to confirm."}
UNITS = r"(?:kHz|Hz|mA|A|kW|W|mV|V|VDC|VAC|ms|us|µs|s|rpm|r/min|mm|N·m|Nm|kΩ|Ω|°C|%|bits?|bps|pulses?|counts?)"
DECIMAL = r"(?:(?<![0-9A-Za-z.])(?:\d+(?:\.\d+)?|\.\d+)|(?<=[A-Za-z])\d+(?:\.\d+)?(?=\s?" + UNITS + r"(?![A-Za-z])))"
NUM_RX = re.compile(r"(?<![0-9A-Za-z])\d[0-9A-Fa-f]*h(?![0-9A-Za-z])|" + DECIMAL)
NUM_UNIT_RX = re.compile(r"(?:(?<![0-9A-Za-z])\d[0-9A-Fa-f]*h(?![0-9A-Za-z])|" + DECIMAL + r")(?:\s?" + UNITS + r"(?![A-Za-z]))?")
HEX_RX = re.compile(r"(?<![0-9A-Za-z])(?:0x[0-9a-f]+|\d[0-9a-f]*h)(?![0-9A-Za-z])", re.I)
IDENTIFIER_RX = re.compile(r"(?<![A-Za-z0-9_])[A-Za-z][A-Za-z0-9]*(?:[_.-][A-Za-z0-9]+)*\+?(?![A-Za-z0-9_])")
DIGIT_RUN_RX = re.compile(r"\d+(?:\.\d+)?")
SECTION_NUMBER_RX = re.compile(r"^\d+(?:\.\d+)*(?:[.)])?(?:\s+|$)")
SPACED_IDENTIFIER_RX = re.compile(r"(?<![A-Za-z0-9_])([A-Za-z]+)\s+(\d+(?:\.\d+)?(?:h)?)(?![A-Za-z0-9_.])", re.I)


def lang(text: str) -> str:
    """The language of the reply to a question: the one decided for the request (DEXRAG_LANG), else asked_in."""
    return reply_language.ANSWER_IN.get() or asked_in(text)


def asked_in(text: str) -> str:
    """The language a question asks for, else the one it is written in; Chinese for a code alone (MB-)."""
    return "zh" if asked.codes_only(text) and not asked.language(text)[0] else written(text)


def written(text: str) -> str:
    """The language of a sentence the model wrote; a formula or a value alone counts as English, as an English reply has it."""
    return asked.language(text)[0] or ("zh" if re.search(r"[一-鿿]", text) else "en")


def questions(path: Path) -> list[dict]:
    return [json.loads(x) for x in path.read_text("utf-8").splitlines() if x.strip()]


SIBLING = os.environ.get("DEXRAG_SIBLING", "1") == "1"  # PH-10 switch
SHORT = 300
LOOKUP = os.environ.get("DEXRAG_LOOKUP", "1") == "1"  # PH-11 switch
TWIN = os.environ.get("DEXRAG_TWIN", "1") == "1"  # PH-2 item 4 (post-demo)
RULE = os.environ.get("DEXRAG_ROUTE") == "rule"  # HW-1: product route by the rule analyzer, no gemma
FACT4_HEADING = os.environ.get("DEXRAG_FACT4_HEADING", "1") == "1"
FACT4_IDENTIFIER = os.environ.get("DEXRAG_FACT4_IDENTIFIER", "1") == "1"


def s1_on() -> bool:
    """S1 gate (docs/briefs/2026-12-08/spec_s1_gate.md): on unless DEXRAG_S1 is set to something other than 1.
    Shipped on since S4 (2026-12-09, GPU run 1 met the adoption criteria); DEXRAG_S1=0 is the pre-S1 behaviour.
    Read at call time (the tests switch it per case)."""
    return os.environ.get("DEXRAG_S1", "1") == "1"


def cases_on() -> bool:
    """A2, off unless DEXRAG_CASES=1; never together with the row form (C)."""
    return os.environ.get("DEXRAG_CASES") == "1" and not rownum_on()


def complete_on() -> bool:
    """DEXRAG_COMPLETE=1: a sentence says the name its row prints beside the parameter number, the unit a description prints, and,
    in an answer written from a chat, whether the value is the one given before."""
    return os.environ.get("DEXRAG_COMPLETE") == "1"


def bearing_on() -> bool:
    """DEXRAG_BEARING=1: the writing step is told that a printed limit, value, setting or warning answers a question of whether
    something is allowed or the same, or of what will happen (bearing.txt); nothing else changes."""
    return os.environ.get("DEXRAG_BEARING") == "1"


def saycond_on() -> bool:
    """DEXRAG_SAYCOND=1: the writing step is told to say the condition its own quote prints (saycond.txt); nothing else changes."""
    return os.environ.get("DEXRAG_SAYCOND") == "1"


def keep_on() -> bool:
    """DEXRAG_KEEP=1, beside what turn.py does with it: a line that prints the quote itself is not borrowed (_checked), and the series are not asked for over
    an object the customer has not typed (demo/server.py)."""
    return os.environ.get("DEXRAG_KEEP") == "1"


def routes(qs: list[dict]) -> dict[str, list[str]]:
    """Question id -> routed products: the rule analyzer (DEXRAG_ROUTE=rule) or the gemma ID outputs."""
    if RULE:
        rule = retrieve.Analyzer(retrieve.DEFAULT)
        return {q["id"]: sorted(rule.route(q["question"]) or []) for q in qs}
    return m3.gemma_routes()
LOOKUP_MAX = 3


@functools.cache
def lookup_recs() -> dict[str, dict]:
    import lookup_v3
    return {r["id"]: r for r in lookup_v3.load() if r["kind"] == "table"}


SUBHEADER_CELL = re.compile(r"bit\s*\d+|upper|lower|上位|下位", re.I)
# Data-Fix-1 DA-10: a dimension name the cleaner inferred (`[判讀] mounting hole pitch`, Fact-4) is not printed in the
# manual; the model reads it marked as such, the passage text (search, quote check) keeps the original tag
JUDGED_TAG, JUDGED_SHOWN = "[判讀]", "[推測名稱，非手冊印字]"


def _subheader(r: dict) -> bool:
    """A row whose cells past the key are all sub-header words (Bit n, Upper / Lower, 上位 / 下位): the second header row
    of a two-row table header, which lookup_v3 keeps as a data row."""
    cells = [c.strip() for c in r["row"][1:] if c.strip()]
    return bool(cells) and all(SUBHEADER_CELL.fullmatch(c) for c in cells)


@functools.cache
def no_pairs() -> frozenset[str]:
    """FT-1 review (reviews/2026-11-24-FactTable1-code.md 🟡 1): Lookup rows whose 欄名=值 line would pair a cell with
    the wrong column name, so block() leaves the line out. Data-Fix-1: lookup_v3 now gives each row the names its cells
    pair with (`names`: a sub-header's Bit names, repeated names numbered) and block() skips a cell whose name is
    empty, so only what stays unresolved is left out: names repeated or fewer than the cells, or a row that is itself
    a sub-header."""
    out = set()
    for rid, r in lookup_recs().items():
        names = [h.strip() for h in r.get("names") or r["header"]]
        given = [x for x in names if x]
        if len(set(given)) < len(given) or len(names) < len(r["row"]) or _subheader(r):
            out.add(rid)
    return frozenset(out)


def exact(question: str, products: list[str], ids: list[str], by_id: dict[str, dict], keep=None,
          series_first: bool = False) -> list[str]:
    """PH-11: the Lookup-2 rows the question names (routed products only), as passages of their own ahead of the
    retrieved ones; at most 3, none on a page a retrieved chunk already holds for that manual. `keep` (row id -> bool,
    Simplify-1 S2) leaves rows out before the cut to 3, so a row left out takes no place. `series_first` (Fact-Table-1
    FT-3b, a question that names a product): a general-chapter row of a key that also has a series-chapter row is left
    out, whether or not that series row is itself held by a retrieved chunk."""
    import asked
    import lookup_v3
    if not (LOOKUP and products and asked.keys(question)):
        return []
    held = {(by_id[c]["doc_id"], p) for x in ids for c in x.split("+") for p in range(by_id[c]["pages"][0], by_id[c]["pages"][-1] + 1)}
    found = [r for r in lookup_v3.lookup(question, list(lookup_recs().values()), set(products)) if keep is None or keep(r["id"])]
    if series_first:
        import scope
        want, sc = set(asked.keys(question)), {r["id"]: scope.passage_scope(passage(r["id"], by_id)) for r in found}
        series = {k for r in found if any(x.startswith("series:") for x in sc[r["id"]]) for k in want & set(r["key"])}
        found = [r for r in found if sc[r["id"]] or not want & set(r["key"]) & series]
    # a row whose range only holds the key (an overview, 1000h to 1029h) is left out when its manual has a row of the key
    asked_keys = set(asked.keys(question))
    own = {(r["doc_id"], k) for r in found for k in asked_keys & set(r["key"]) if lookup_v3.names_itself(k, r)}
    found = [r for r in found if any((r["doc_id"], k) not in own or lookup_v3.names_itself(k, r) for k in asked_keys & set(r["key"]))]
    hits = [r for r in found if (r["doc_id"], r["page"]) not in held]
    other, seen, rank = "-en" if asked_in(question) == "zh" else "-zh", collections.Counter(), {}
    for r in hits:  # rows of the question's language first, then one row per product in turn
        rank[r["id"]] = (r["doc_id"].endswith(other), seen[r["product"]])
        seen[r["product"]] += 1
    hits.sort(key=lambda r: rank[r["id"]])
    import series_check
    if subs := series_check.named_subs(question):  # the row of a named sub-index before the cut; with no product named
        # only inside its own table: another chapter's row of that sub-index has the value of another mapping
        table = {}
        for r in hits:
            table.setdefault((r["doc_id"], r["section"]), len(table))
        hits.sort(key=lambda r: (0 if series_first else table[r["doc_id"], r["section"]], not subs & series_check.printed_subs(r)))
    return [r["id"] for r in hits][:LOOKUP_MAX]


def widen(ids: list[str], by_id: dict[str, dict]) -> list[str]:
    """PH-10: a short retrieved chunk (<= 300 characters, often a section intro whose table is the next chunk) also
    carries the next chunk of its section (at most one chunk, under 3,000 characters), unless it is already in the list.
    A widened passage is written 'a+b'. PH-2 newer twins follow as extra passages."""
    out = []
    for cid in ids:
        m = re.fullmatch(r"(.*:s\d+:c)(\d+)", cid)
        nxt = m and f"{m[1]}{int(m[2]) + 1:0{len(m[2])}d}"
        if SIBLING and m and by_id[cid]["n_chars"] <= SHORT and nxt in by_id and nxt not in ids:
            cid = f"{cid}+{nxt}"
        out.append(cid)
    return out + twins(out, by_id)


def twins(ids: list[str], by_id: dict[str, dict]) -> list[str]:
    """Append newer-edition page chunks named by older-side bilingual annotations.

    Read only the supplied passages, without recursively expanding added twins. Prefer the
    chunk carrying the same annotation when a page has several chunks; otherwise include
    that page's chunks. Used by widen so batch and the live fact path share the expansion.
    """
    if not TWIN:
        return []
    held = {part for cid in ids for part in cid.split("+")}
    docs = {x["doc_id"] for x in by_id.values()}
    out = []
    for cid in ids:
        c = passage(cid, by_id)
        doc = c["doc_id"]
        pair = re.sub(r"-(en|zh)$", "", doc)
        newer = NEWER.get(pair)
        if not newer or doc != pair + ("-zh" if newer == "en" else "-en"):
            continue
        for tag in TAG_RX.finditer(c["text"]):
            p = PAIR_RX.match(tag[2]) if tag[1] == "中英版不一致" else None
            if not p:
                continue
            sides = {p[1]: (p[2], p[3]), p[4]: (p[5], p[6])}
            # PM 2026-11-07: an ABSENT value on either side skips the twin;
            # retain the existing one-version-missing notice, without adding a chunk.
            if sides.keys() != {"zh", "en"} or any(ABSENT_RX.search(v[1]) for v in sides.values()):
                continue
            target = pair + "-" + newer
            if target not in docs:
                continue
            if newer_flagged(doc, newer, sides[newer][0], tag[0]):
                continue
            for page in map(int, re.findall(r"\d+", sides[newer][0])):
                candidates = sorted((x for x in by_id.values() if x["doc_id"] == target
                                     and x["pages"][0] <= page <= x["pages"][-1]), key=lambda x: x["chunk_id"])
                annotated = [x for x in candidates if tag[0] in x["text"]]
                for twin in annotated or candidates:
                    key = twin["chunk_id"]
                    if key not in held:
                        held.add(key)
                        out.append(key)
    return out


def passage(cid: str, by_id: dict[str, dict]) -> dict:
    """The chunk, or for 'a+b' chunk a with b's text appended and the page span of both."""
    if cid.startswith("L"):  # a Lookup-2 row: its table header (and sub-header row) and the row, as the manual prints them
        r = lookup_recs()[cid]
        title = next(c["title"] for c in by_id.values() if c["doc_id"] == r["doc_id"])
        text = "| " + " | ".join(r["header"]) + " |\n| " + " | ".join(r["row"]) + " |"
        if r.get("subhead"):  # DA-04 review: a second header row (Bit 7 … Bit 0) printed between them, as in the manual
            text = text.replace("\n", "\n| " + " | ".join(r["subhead"]) + " |\n", 1)
        pages = r.get("pages") or [r["page"], r["page"]]  # Data-Fix-1 DA-05: a row continued on the next page
        if r.get("notes"):  # DA-09: the note lines printed under the row's table
            text += "\n" + "\n".join(r["notes"])
            pages = [pages[0], max(pages[-1], r["note_page"])]
        return {"chunk_id": cid, "doc_id": r["doc_id"], "title": title, "section_title": r["section"],
                "pages": pages, "text": text}
    a, *b = (by_id[x] for x in cid.split("+"))
    return a if not b else a | {"text": a["text"] + "\n" + b[0]["text"], "pages": [a["pages"][0], max(a["pages"][-1], b[0]["pages"][-1])]}


DUP_NUMBER = re.compile(r"(?<![\d.])(\d+(?:\.\d+)*)\.?\s+\1\.?(?=\s)")  # '8.1.3 8.1.3 X', '2.3 2.3. X' (DA-15)


def shown_section(title: str) -> str:
    """Data-Fix-1 DA-15: a section number printed twice in the passage header line (PDF numbering + heading text) is
    shown once. Display only: the chunk text and its headings are unchanged."""
    return DUP_NUMBER.sub(r"\1", title)


# A bare motor channel (one letter and a number) needs an explicit series qualifier.
SERIES_NOTE = re.compile(
    r"^\|.*(?i:reserved for |only for |僅適用於?|不適用於)\s*"
    r"(?:[A-Z]{2,}[A-Z0-9]*(?![a-z])|[A-Z]\d+\s*(?:系列|(?i:series)))", re.M)


def evctx() -> bool:
    return os.getenv("DEXRAG_EVCTX") == "1"


def evquote() -> bool:
    """K1 switch: a copied 欄名=值 line is checked as its source row. Only evctx() shows those lines."""
    on = os.getenv("DEXRAG_EVQUOTE") == "1"
    if on and not evctx():
        raise RuntimeError("DEXRAG_EVQUOTE=1 needs DEXRAG_EVCTX=1")
    return on


evquote()  # refuse to start on a bad pair of switches


def evidence_tables(lines):
    """Yield defective markdown tables and the source header line for each binding."""
    import lookup_v3
    for start, line in enumerate(lines[:-1]):
        if re.fullmatch(r"\|(?:\s*:?-+:?\s*\|)+", line.strip()) and (not start or not lines[start-1].startswith("|")):
            rows = {}
            for j in range(start+1, len(lines)):
                if not lines[j].startswith("|"):
                    break
                rows[j] = lookup_v3.cells(lines[j])
            yield start, ["blank", "empty"], rows, {}
            continue
        if not line.startswith("|") or not re.fullmatch(r"\|(?:\s*:?-+:?\s*\|)+", lines[start+1].strip()):
            continue
        head = lookup_v3.cells(line)
        flags = []
        if "" in head:
            flags.append("blank")
        if len(set(head) - {""}) < sum(bool(x) for x in head):
            flags.append("duplicate")
        rows = {}
        sub = []
        j = start + 2
        while j < len(lines):
            raw = ROW_TAG_START.sub("", lines[j])
            if not raw.startswith("|"):
                break
            row = lookup_v3.cells(raw)
            rows[j] = row
            # A group key followed by switch labels and node identifiers.
            if lookup_v3.subheader(row) and any(lookup_v3.BIT_NAME.fullmatch(x) for x in row):
                sub.append(j)
            elif (len(row) == len(head) and len(row) >= 4 and
                    all(re.fullmatch(r"ID\d+\s*\(SW[\d-]+\)|Node ID(?: \(M\d+\))?", x, re.I)
                        for x in row[1:])):
                sub.append(j)
            j += 1
        if sub:
            flags.append("embedded")
        if not flags:
            continue
        # PDO byte indices follow metadata under a repeated trailing heading.
        tail = len(head) - 1
        while tail > 0 and head[tail-1] == head[-1]:
            tail -= 1
        if any(len(seq) >= 2 and seq == [str(i + offset) for i in range(len(seq))]
               for row in rows.values() for seq in (row, row[1:], row[tail:])
               for offset in (0, 1)):
            yield start, flags + ["ordinal"], rows, {}
            continue
        bindings = {}
        source = None if sub else start
        # Group captions and flattened multi-level headings do not identify individual columns.
        if len(set(head)) < 2 or any(re.fullmatch(r"主站|從站|Master|Slave", h, re.I) or " / " in h for h in head):
            source = None
        for k, row in rows.items():
            if k in sub:
                source = k
            elif source is not None and row != head and len(row) == len(head):
                names = head if source == start else [""] + rows[source][1:]
                if source != start and lookup_v3.subheader(rows[source]):
                    names = [x if lookup_v3.BIT_NAME.fullmatch(x) else "" for x in rows[source]]
                if len(names) != len(row) or (source != start and rows[source][0] != row[0]):
                    source = None
                    continue
                if lookup_v3.subheader(row) or (source == start and "" in head):
                    source = None
                    continue
                pairs = "；".join(f"{h}={v}" for h, v in zip(lookup_v3.numbered(names), row) if h and v)
                if pairs:
                    bindings[k] = (source, pairs)
        yield start, flags, rows, bindings


def pair_rows(quote: str, text: str) -> list[tuple[str, list[str], list[str]]]:
    """K1: the source rows whose shown 欄名=值 line holds every ；-piece of quote whole: (row line, the cells quoted, the
    row's other cells and the table's header lines). [] when none does, or when the rows do not read the same."""
    ws = mvp_index.ws
    pieces = lambda s: {x.strip() for x in ws(s).split("；")} - {""}
    want, lines, hits = pieces(quote), text.split("\n"), []
    for start, _, rows, bindings in evidence_tables(lines):
        for k, (source, pairs) in bindings.items():
            if want and want <= pieces(pairs):
                quoted, other = [], [lines[start], lines[source]]
                for v in rows[k]:
                    (quoted if any(x.endswith("=" + ws(v)) for x in want) else other).append(v)
                hits.append((lines[k], quoted, other))
    return hits if len({ws(h[0]) for h in hits}) == 1 else []


def unquoted_number(claim: str, in_q: set[str], hits: list[tuple[str, list[str], list[str]]]) -> bool:
    """K1: a number of the claim, not stated by the question (in_q), is printed in a cell of the row the model did not
    quote, or in a column name, and in no cell it did quote. Hex literals compare by value, as check() reads them."""
    hexes = re.compile(r"(?<!\.)" + HEX_RX.pattern, re.I)  # the 1.25 of DF14A-3P-1.25H is a decimal

    def numbers(s: str) -> set:
        return ({int(re.sub(r"^0x|h$", "", m[0].lower()), 16) for m in hexes.finditer(s)}
                | set(NUM_RX.findall(hexes.sub(" ", s))))

    tokens = {m[0] for m in hexes.finditer(claim)} | num_tokens(hexes.sub(" ", claim))
    said = set().union(*(numbers(t) for t in tokens if t.lower() not in in_q and plural_key(t) not in in_q))
    read = lambda cells: numbers(mvp_index.ws(retrieve.opened(" | ".join(cells))))
    return any(said & read(other) - read(quoted) for _, quoted, other in hits)


def evidence_text(text):
    lines = text.split("\n")
    pairs = {k: p for _, _, _, b in evidence_tables(lines) for k, (_, p) in b.items()}
    out = []
    figure = False
    for j, line in enumerate(lines):
        if figure and (not line.strip() or line.startswith("[圖]")):
            out.append("【圖片結束】")
            figure = False
        if line.startswith("[圖]"):
            out.append("【圖片開始】")
            figure = True
        out.append(re.sub(r"^\[(\d+)\](?= )", r"〔\1〕", line))
        if j in pairs:
            out.append(pairs[j])
    if figure:
        out.append("【圖片結束】")
    return "\n".join(out)


def shown_text(text: str, *, context=None) -> str:
    """Data-Fix-1 DA-16: a table's header row printed again inside the same table (a header repeated after a page
    break and joined into one table) is not shown again. Display only: check() reads the passage text."""
    if context is None:
        context = evctx()
    if context:
        text = evidence_text(text)
    out, head = [], None
    lines = text.split("\n")
    for j, ln in enumerate(lines):
        if not ROW_TAG_START.sub("", ln).startswith("|"):  # C: a tagged data row is a table line
            head = None
        elif head is None and j + 1 < len(lines) and re.fullmatch(r"\|(?:\s*:?-+:?\s*\|)+", lines[j + 1].strip()):
            head = ln.strip()
        elif head is not None and ln.strip() == head:
            continue
        out.append(ln)
    return "\n".join(out)


def block(i: int, c: dict, tags: list[str | None] | None = None) -> str:
    """One passage as the model reads it. Fact-Table-1 FT-1: a chunk's header line ends with whom it applies to
    (scope.label); a Lookup row (L...) gets a first line [適用：series｜chapter], then its header row and data row as
    printed (the text check matches), then each cell as 欄名=值; passage['applies'] (series_check.mark_same, FT-3a)
    replaces the row's label. Only the model sees the added lines: they are not in
    the passage text, so a quote copied from them is not in the passage (prompt rule 8). tags (C, _tagging): the row
    tag shown at the start of each line of the passage text ('[R12] | 5 | 6 | 0 | 1 |'), None for none; without them
    the passage is as before C."""
    import scope
    context = bool(i) and evctx()  # block(0) sizes retrieval candidates
    section = shown_section(c.get("section_title") or "")
    if context and c.get("section_path"):
        *parents, title = c["section_path"]
        section = " > ".join([p for p in parents if not re.match(r"^\[\d+\]", p)] + [title])
    head = f"[{i}] {c['title']} / {section} (pages {c['pages'][0]}-{c['pages'][-1]})"
    row = lookup_recs().get(c.get("chunk_id") or "") if str(c.get("chunk_id") or "").startswith("L") else None
    raw = c["text"] if tags is None else "\n".join(f"[{t}] {x}" if t else x for x, t in zip(c["text"].split("\n"), tags))
    text = shown_text(raw.replace(JUDGED_TAG, JUDGED_SHOWN), context=context)  # DA-10: a cleaner's dimension name, marked; DA-16
    qualified = context and SERIES_NOTE.search(c["text"])
    if row:
        names = row.get("names") or row["header"]
        pairs = "" if row["id"] in no_pairs() else "\n" + "；".join(f"{h}={v}" for h, v in zip(names, row["row"]) if v.strip() and h.strip())
        if qualified:
            return f"{head}\n[適用範圍以該列文字為準]\n{text}{pairs}"
        return f"{head}\n[適用：{c.get('applies') or scope.label(c, chapter=True)}]\n{text}{pairs}"
    if qualified:
        return f"{head}｜適用範圍以該列文字為準\n{text}"
    applies = scope.label(c)
    return f"{head}{'｜適用：' + applies if applies else ''}\n{text}"


MEANS = {"motor speed": "the speed of the motor (r/min)", "bus speed": "the communication speed of the bus or interface (bit rate, baud rate)",
         "supply voltage": "the power supply voltage of the drive", "signal voltage": "the voltage of the input / output signals",
         "rated": "the rated (continuous) value", "peak": "the peak (maximum) value"}  # asked.Reading.key


def likely(question: str) -> str:
    """The line that tells the model a word of the question may be mistyped; empty for every other question."""
    if not (words := asked.likely(question)):
        return ""
    return "\n(The question may have typing errors: " + ", ".join(f"「{a}」可能是「{b}」" for a, b in words) + ".)"


def told(question: str) -> str:
    """What the model is told under a question with a word of two readings (asked.meant), a word likely mistyped or a follow-up (asked.follow_up);
    empty for every other question, whose prompt stays as it was."""
    means, out = [MEANS[r.key] for r in asked.meant(question)], likely(question)
    if len(means) == 1:
        out += f"\n(The question asks for {means[0]}. A value of something else does not answer it.)"
    elif means:
        out += (f"\n(The question can mean {means[0]} or {means[1]}. Look for both: give one claim for each that the passages "
                "print, and say in the claim which of the two it is.)")
    if asked.about(question):
        out += ("\n(The previous question only tells what the new, short question is about: answer the new question, "
                "not the previous one.)")
    return out


NO_ANSWER = '- "status": "insufficient" with "claims": [] when the passages do not answer the question.\n'  # a line of the system prompts; bearing.txt follows it
SEPARATE = "   condition as separate claims.\n"  # the end of their rule 3; saycond.txt follows it
SCREENSHOT = "\n截圖上的值是畫面顯示，不是規格、預設或建議值。"


def one_language(name: str) -> str:
    """DEXRAG_LANG: the line that keeps the model's sentences in the language of the reply; the chat before it may be in the other one."""
    return "\n" + (PROMPTS / "one_language.txt").read_text("utf-8").replace("{{LANG_NAME}}", name) if reply_language.ANSWER_IN.get() else ""


def asked_from(chat: str) -> str:
    """What stands where the question stood when the answer is written from the chat."""
    return f"{chat}\n\n" + (PROMPTS / ("chat_line_complete.txt" if complete_on() else "chat_line.txt")).read_text("utf-8").strip()


def messages(question: str, chunks: list[dict], rows: bool = False, cases: bool = False, chat: str | None = None, compare: bool = False) -> list[dict]:
    """rows (C, the fact route with DEXRAG_ROWNUM=1): the row tags in the passages and the system prompt naming the
    row form; S1 and the passage budget call this without them. cases (A2, DEXRAG_CASES=1): the system prompt with the
    third way out. chat (DEXRAG_CHATWRITE, turn.Talk.text): it stands where the question stood, which then only gives the language.
    compare: the system prompt of CHAT_SCHEMA. DEXRAG_BEARING adds bearing.txt, DEXRAG_SAYCOND saycond.txt
    to the two prompts without rows and cases."""
    tags = [[t for t, _ in lines] for lines in _tagging(chunks)] if rows else [None] * len(chunks)
    passages = "\n\n".join(block(i, c, t) for (i, c), t in zip(enumerate(chunks, 1), tags))
    name = "Traditional Chinese" if lang(question) == "zh" else "English"
    user = (PROMPTS / "claims_user.txt").read_text("utf-8")
    if chat is None:
        user = user.replace("{{QUESTION}}", asked.plain(question) + told(question)).replace("{{PASSAGES}}", passages)
    else:
        user = user.replace("{{PASSAGES}}", passages).replace("Question:\n{{QUESTION}}", asked_from(chat), 1)
    system = "claims_system_rownum.txt" if rows else "claims_system_cases.txt" if cases else "claims_system_chat.txt" if compare else "claims_system.txt"
    said = (PROMPTS / system).read_text("utf-8").replace("{{LANG_NAME}}", name)
    if bearing_on() and not (rows or cases):
        said = said.replace(NO_ANSWER, NO_ANSWER + (PROMPTS / "bearing.txt").read_text("utf-8"), 1)
    if saycond_on() and not (rows or cases):
        said = said.replace(SEPARATE, SEPARATE + (PROMPTS / "saycond.txt").read_text("utf-8"), 1)
    return [{"role": "system", "content": said + one_language(name)
             + (SCREENSHOT if evctx() else "")},
            {"role": "user", "content": user}]


def retrieved(qs: list[dict]) -> dict[str, list[dict] | None]:
    """Question id -> T48 top max(KS) chunks under the product route; None when the route is empty (clarify)."""
    gem = routes(qs)
    if missing := [q["id"] for q in qs if q["id"] not in gem]:
        sys.exit(f"mvp4: no gemma route for {len(missing)} questions (e.g. {missing[:3]})")
    forced, _, t48 = m3.t48_lanes(retrieve.load_chunks())
    out = {}
    for q in qs:
        forced[0] = gem[q["id"]]
        out[q["id"]] = [c for _, c in t48.search(q["question"], max(KS))] if gem[q["id"]] else None
        forced[0] = None
    return out


def requests(qs: list[dict], path: Path = REQ, models=MODELS, ks=KS) -> int:
    got = retrieved(qs)
    by_id = {c["chunk_id"]: c for c in retrieve.load_chunks()}
    gem = routes(qs)
    ids = {}
    for q in qs:
        for k in ks:
            if got[q["id"]]:
                v = widen([c["chunk_id"] for c in got[q["id"]][:k]], by_id)
                ids[q["id"], k] = exact(q["question"], gem.get(q["id"], []), v, by_id) + v
    rows = [{"key": f"{mdl}|{q['id']}|k{k}", "model": mdl, "messages": messages(q["question"], [passage(c, by_id) for c in ids[q["id"], k]]),
             "schema": SCHEMA, "max_tokens": MAX_TOKENS, "chunk_ids": ids[q["id"], k],
             "topk_ids": [c["chunk_id"] for c in got[q["id"]][:k]]}
            for mdl in models for k in ks for q in qs if got[q["id"]]]
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), "utf-8")
    print(f"mvp4 requests: {len(rows)} ({sum(v is None for v in got.values())} clarify without LLM)", flush=True)
    return len(rows)


@functools.cache
def pages_of(doc: str) -> dict[int, str]:
    """Page number -> normalized page text of corpus_v3/src/<doc>.md (split at <!-- page N --> markers)."""
    parts = re.split(r"<!-- page (\d+) -->", (ROOT / "corpus_v3" / "src" / f"{doc}.md").read_text("utf-8"))
    return {int(parts[i]): mvp_index.ws(parts[i + 1]) for i in range(1, len(parts), 2)}


@functools.cache
def printed_pages_of(doc: str) -> dict[int, str]:
    """pages_of with the other readings of retrieve.with_printed ([原印 X] as printed, [依新版規格書] opened), used only
    to find the quote's page (operator 2026-11-23: a quote may give either reading)."""
    parts = re.split(r"<!-- page (\d+) -->", (ROOT / "corpus_v3" / "src" / f"{doc}.md").read_text("utf-8"))
    return {int(parts[i]): mvp_index.ws(retrieve.with_printed(parts[i + 1])) for i in range(1, len(parts), 2)}


def num_tokens(text: str) -> set[str]:
    """Numbers with the unit letters right after them, spaces dropped: '48 V' -> '48V', 'CiA 402' -> '402'."""
    # Keep 0x literals whole: removing digits inside identifiers must not make
    # 0x80 and 0x90 both look like the decimal token '0'. HEX_RX is unchanged.
    return ({re.sub(r"\s+", "", m) for m in NUM_UNIT_RX.findall(text)}
            | {m[0] for m in HEX_RX.finditer(text) if m[0].lower().startswith("0x")})


CJK_SPACE = re.compile(r"(?<=[\u3000-\u9fff\uff00-\uffef]) | (?=[\u3000-\u9fff\uff00-\uffef])")


def has(q: str, text: str) -> bool:
    """q is in text; else with the spaces next to a Chinese character dropped on both sides (a sentence broken across
    lines gets a space where the line ends). Spaces between two digits or letters always stay: 5 1 never becomes 51."""
    return q in text or CJK_SPACE.sub("", q) in CJK_SPACE.sub("", text)


def tok_in(t: str, toks: set[str]) -> bool:
    """Claim number token t (with its unit) is printed in toks: same token, or a longer unit (24V in 24VDC)."""
    return any(x == t or x.startswith(t) and not (x[len(t)].isdigit() or x[len(t)] == ".") for x in toks)


NUM_UNIT_I = re.compile(NUM_UNIT_RX.pattern, re.I)


def unit_key(t: str) -> str:
    """A question number for the restating rule: case and spaces dropped, VDC read as V (VAC stays apart)."""
    return re.sub(r"vdc$", "v", re.sub(r"\s+", "", t).lower())


def plural_key(t: str) -> str:
    """unit_key with a plural unit word read as singular (bit 13 in the question, 13 bits in the claim). Only the
    restating rule reads it; formulas keep unit_key. docs/briefs/2026-11-25/final1_drop_diag.md fix C."""
    return re.sub(r"(bit|pulse|count)s$", r"\1", unit_key(t))


def in_order(segs: list[str], line: str) -> str:
    """The span of line from the first to the last piece of a "..." quote, every piece whole (no 24 in 240) and left
    to right; "" if not."""
    i = a = 0
    for n, x in enumerate(segs):
        m = re.compile(r"(?<![0-9A-Za-z.])" + re.escape(x) + r"(?![0-9A-Za-z])").search(line, i)
        if not m:
            return ""
        a, i = (m.start() if n == 0 else a), m.end()
    return line[a:i]


def table_quote(raw: str, text: str) -> str:
    """An ordered cell quote on one source line; return the actual source span, never synthesised evidence."""
    if "|" not in raw:
        return ""
    cells = [mvp_index.ws(x) for x in raw.replace(r"\|", "|").split("|") if mvp_index.ws(x)]
    if len(cells) < 2:
        return ""

    def pattern(cell: str) -> str:
        parts, start = [], 0
        for m in NUM_UNIT_I.finditer(cell):
            parts.append(re.escape(cell[start:m.start()]))
            # PH-8 unit key: ignore number/unit spacing and case; VDC == V, VAC stays apart.
            number = NUM_RX.match(m[0])[0]
            unit = re.sub(r"\s+", "", m[0][len(number):]).lower()
            parts.append(re.escape(number) + (r"\s*(?i:v(?:dc)?)" if unit in ("v", "vdc")
                                              else r"\s*(?i:" + re.escape(unit) + ")" if unit else ""))
            start = m.end()
        parts.append(re.escape(cell[start:]))
        return r"(?<![0-9A-Za-z.])" + "".join(parts) + r"(?![0-9A-Za-z])"

    patterns = [re.compile(pattern(cell)) for cell in cells]
    for line in map(mvp_index.ws, text.split("\n")):
        i = a = 0
        for n, rx in enumerate(patterns):
            m = rx.search(line, i)
            if not m:
                break
            a, i = (m.start() if n == 0 else a), m.end()
        else:
            return line[a:i]
    return ""


def head_toks(quote: str, text: str) -> set[str]:
    """Number tokens (with units) of the header row of the table whose row the quote is (OMS2-015 / OMS2-030 columns)."""
    lines = text.split("\n")
    for i, ln in enumerate(lines):
        if ln.startswith("|") and has(quote, mvp_index.ws(ln)):
            j = i
            while j > 0 and lines[j - 1].startswith("|"):
                j -= 1
            if j + 1 < len(lines) and re.match(r"^\|[\s:\-|]+\|\s*$", lines[j + 1]):
                return num_tokens(mvp_index.ws(lines[j]))
            break
    return set()


TABLE_SEPARATOR = re.compile(r"^\|[\s:\-|]+\|\s*$")


@functools.cache
def table_rows(doc: str) -> list[tuple[int, int, int, bool, str]]:
    """Source index, page, table identity, header flag and text for each pipe row.

    Blank lines break tables. A page break alone may continue one, including a
    repeated header; a heading or prose between blocks always starts a new table.
    Canonical identities also work when retrieval splits a table into chunks.
    """
    try:
        sl = src_lines(doc)
    except FileNotFoundError:
        return []  # No canonical table identity: retain the PH-6 neighbouring-line behaviour.
    out, previous, table, i = [], None, -1, 0
    while i < len(sl):
        if not sl[i][2].startswith("|"):
            i += 1
            continue
        start = i
        while i < len(sl) and sl[i][2].startswith("|"):
            i += 1
        header = start if start + 1 < i and TABLE_SEPARATOR.match(sl[start + 1][2]) else None
        continued = False
        if previous:
            end, old_header = previous
            gap = [raw.strip() for _, _, raw in sl[end:start] if raw.strip()]
            continued = (sl[start][0] == sl[end - 1][0] + 1 and bool(gap)
                         and all(re.fullmatch(r"<!-- page \d+ -->", x) for x in gap)
                         and (header is None or old_header == sl[header][1]))
        if not continued:
            table += 1
        for j in range(start, i):
            if not TABLE_SEPARATOR.match(sl[j][2]):
                out.append((j, sl[j][0], table, j == header, sl[j][1]))
        previous = i, sl[header][1] if header is not None else (previous[1] if continued else None)
    return out


def quoted_rows(c: dict, quote: str, text: str) -> list[tuple[int, int, int, bool, str]]:
    _, a, b = cite_of(c, quote, text)
    return [r for r in table_rows(c["doc_id"]) if a <= r[1] <= b and has(quote, r[4])]


def same_table_borrow(c: dict, quote: str, text: str, other: dict, line: str) -> bool:
    """True only for another data row of the quote's own table (Fact-3 item 3). DEXRAG_KEEP: a line that prints the quote is its own row, also where
    others print it too."""
    if keep_on() and has(quote, line):
        return False
    original, supplement = quoted_rows(c, quote, text), quoted_rows(other, line, text)
    for row in original:
        for extra in supplement:
            if row[2] != extra[2] or row[0] == extra[0] or extra[3]:
                continue
            # Two physical pieces of one split row remain legitimate evidence.
            qc, ec = cite_of(c, quote, text), cite_of(other, line, text)
            key = lambda r: src_lines(c["doc_id"])[r[0]][2].split("|")[1].strip()
            if qc == ec and qc[1] < qc[2] and key(row) and key(row) == key(extra):
                continue
            return True
    return False


def identifiers(text: str) -> set[str]:
    """Whole letter/digit tokens; unit-bearing quantities such as DC24V stay numbers."""
    return {m[0].lower() for m in IDENTIFIER_RX.finditer(text) if re.search(r"\d", m[0])
            and not re.fullmatch(r"[A-Za-z]*\d+(?:\.\d+)?" + UNITS, m[0], re.I)}


def heading_numbers(quote: str) -> set[str]:
    """Fact-4 B(i): values only; discard all section prefixes and identifier digits."""
    content = quote.lstrip("# ").strip()
    while prefix := SECTION_NUMBER_RX.match(content):
        content = content[prefix.end():]
    ids = identifiers(content)
    content = IDENTIFIER_RX.sub(lambda m: " " if m[0].lower() in ids else m[0], content)
    return set(DIGIT_RUN_RX.findall(content))


def section_numbers(c: dict) -> set[str]:
    """Number tokens of the cited passage's own section title and headings: the condition its table is printed under
    ("當參數 09-26 … 選擇 = 0 時, PDO Mapping 如下"). Section numbers (16.3 3.), spaced names (CiA 402, Bit 7) and
    identifier digits are removed first; so is every hex literal, with or without its h / 0x (03h, 607E, 0x6060, 1A00:
    an object or function code names the section, it is not a value). A merged title "2.3 X > 2.3.1 Y" is read per
    segment, each segment's section number removed. final1_drop_diag.md fix A: the passage's own headings only, never
    another passage's. Known trade-off: a heading value is accepted in whatever role the claim gives it."""
    out = set()
    for h in {c.get("section_title") or "", *(c.get("section_headings") or [])}:
        for content in h.split(" > "):  # ingest.parse_sections joins consecutive headings with " > "
            content = content.lstrip("# ").strip()
            while prefix := SECTION_NUMBER_RX.match(content):
                content = content[prefix.end():]
            content = HEADING_HEX_RX.sub(" ", content)
            content = SPACED_IDENTIFIER_RX.sub(" ", content)
            ids = identifiers(content)
            content = IDENTIFIER_RX.sub(lambda m: " " if m[0].lower() in ids else m[0], content)
            out |= num_tokens(mvp_index.ws(content))
    return out


# A heading's hex literal, whole: 0x6060, 03h, 607Eh, and bare 607E / 1A00 (a digit run holding a letter A-F)
HEADING_HEX_RX = re.compile(r"(?<![0-9A-Za-z])(?:0x[0-9a-f]+|\d[0-9a-f]*h|\d[0-9a-f]*[a-f][0-9a-f]*)(?![0-9A-Za-z])", re.I)


def in_section(t: str, sect: set[str]) -> bool:
    """Claim token t is a section-heading token exactly, or with a unit after it (24 in 24V); never 607 in 607Eh,
    which tok_in would allow."""
    return any(x == t or x.startswith(t) and re.fullmatch(UNITS, x[len(t):], re.I) for x in sect)


def identifier_number_text(text: str, quote: str, question: str, headings: list[str]) -> tuple[str, set[str]]:
    """Fact-4 B(ii): exempt only spaced identifiers grounded in an allowed context.

    Unsupported pairs stay numeric. A conflicting pair in the quote cannot borrow
    its number from passage prose (Bit 7 against Bit 5). Ordinary prose before a
    number, and quantities followed by a unit, keep the existing PH-6 fallback.
    """
    contexts = [s.casefold() for s in (quote, question)]
    unsupported = set()

    def replace(m: re.Match) -> str:
        if re.match(r"\s*" + UNITS + r"(?![A-Za-z])", text[m.end():], re.I):
            return m[0]
        pair = re.sub(r"\s+", "", m[0]).casefold()
        pattern = r"(?<![A-Za-z0-9_])" + r"\s*".join(map(re.escape, pair)) + r"(?![A-Za-z0-9_.])"
        conflicting = (r"(?<![A-Za-z0-9_])" + re.escape(m[1])
                       + r"\s*(\d+(?:\.\d+)?h?)(?![A-Za-z0-9_.])")
        conflict = any(q[1].casefold() != m[2].casefold() for q in re.finditer(conflicting, quote, re.I))
        if (any(re.search(pattern, s) for s in contexts) or
                (not conflict and any(re.search(pattern, s, re.I) for s in headings))):
            return m[1] + " "  # erase this occurrence only; another occurrence remains checked
        if conflict:
            unsupported.update(num_tokens(m[2]))
        return m[0]

    return SPACED_IDENTIFIER_RX.sub(replace, text), unsupported


CALC_NUM = r"(?:0x[0-9A-Fa-f]+|\d[0-9A-Fa-f]*h|\d+(?:\.\d+)?)"
# A formula number: never right after a letter, digit, '.' or a minus sign (05-03 is a parameter number and -20 a
# signed value, neither is an operand), never a piece of 6,000; a minus is an operator only with spaces on both sides.
# rad/s stands only here: 300 × 0.1 rad/s = 30.0 rad/s is read as r/min is; the other checks keep the units they have.
CALC_TOKEN_RX = re.compile(r"\s+|(?P<num>(?<![0-9A-Za-z.\-−])" + CALC_NUM + r")(?:\s?(?P<unit>rad\s?/\s?s|" + UNITS
                           + r"))?(?![0-9A-Za-z]|\.\d|,\d{3}(?!\d))|(?P<op>[+＋×*/÷()]|(?<=\s)[-−xX](?=\s))|(?P<eq>[=＝])")
CALC_OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv}


def calc_value(t: str) -> int | float:
    """A formula number: 0x1F and 1Fh are hex integers, everything else decimal."""
    if t[:2].lower() == "0x":
        return int(t[2:], 16)
    if t[-1].lower() == "h":
        return int(t[:-1], 16)
    return float(t) if "." in t else int(t)


def _calc_eval(node):
    if isinstance(node, ast.Expression):
        return _calc_eval(node.body)
    if isinstance(node, ast.Constant) and type(node.value) in (int, float):
        return node.value
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
        return -_calc_eval(node.operand)
    if isinstance(node, ast.BinOp) and type(node.op) in CALC_OPS:
        return CALC_OPS[type(node.op)](_calc_eval(node.left), _calc_eval(node.right))
    raise ValueError("not arithmetic")


def formulas(text: str) -> list[dict]:
    """The written formulas of a claim: runs of numbers, + - × / ( ) and = with at least one operator and one =.
    Each is {span, start, end, operands, results, segments}; a segment is the list of (kind, value) tokens between two =."""
    toks, pos = [], 0
    while pos < len(text):
        m = CALC_TOKEN_RX.match(text, pos)
        if not m:
            toks.append(("other", text[pos], pos, pos + 1, ""))
            pos += 1
            continue
        kind = next((k for k in ("num", "op", "eq") if m[k]), "space")
        toks.append((kind, m["num"] or m[0], m.start(), m.end(), unit_key(m["unit"]) if m["unit"] else ""))
        pos = m.end()
    out, run = [], []
    for t in toks + [("other", "", len(text), len(text), "")]:
        if t[0] != "other":
            run.append(t)
            continue
        while run and (run[0][0] in ("space", "eq") or run[0][0] == "op" and run[0][1] not in "("):
            if run.pop(0)[1] in "-−":
                run = []  # "- 20 + 60 = 80": a leading minus is a sign; dropping it would check another formula
        while run and (run[-1][0] in ("space", "eq") or run[-1][0] == "op" and run[-1][1] not in ")"):
            run.pop()
        body = [x for x in run if x[0] != "space"]
        if any(x[0] == "eq" for x in body) and any(x[0] == "op" and x[1] not in "()" for x in body):
            segs, cur = [], []
            for x in body:
                if x[0] == "eq":
                    segs.append(cur)
                    cur = []
                else:
                    cur.append(x)
            segs.append(cur)
            for seg in segs:  # "(0x200 + 5 = 0x205)": a parenthesis left unmatched on its side of = is prose
                while seg and seg[0][1] == "(" and sum(x[1] == "(" for x in seg) > sum(x[1] == ")" for x in seg):
                    seg.pop(0)
                while seg and seg[-1][1] == ")" and sum(x[1] == ")" for x in seg) > sum(x[1] == "(" for x in seg):
                    seg.pop()
            out.append({"span": text[run[0][2]:run[-1][3]], "start": run[0][2], "end": run[-1][3], "segments": segs})
        run = []
    return out


def formula_check(f: dict, grounded: set) -> dict | str:
    """Recompute one written formula. Every operand must be a value of the quote or the question (grounded, by value);
    every bare-number segment is a stated result and must equal each computed segment: integers (any hex) exactly,
    decimals after rounding to 2 places. Returns {formula, value} or the reason it fails."""
    values, results = [], []
    if len({x[4] for seg in f["segments"] for x in seg if x[0] == "num" and x[4]}) > 1:
        return "mixed units"  # 2 × 0.5 ms = 1 s: no unit conversion is checked, so differing units never pass
    result_units = {x[4] for seg in f["segments"] if len(seg) == 1 for x in seg if x[0] == "num" and x[4]}
    operand_units = {x[4] for seg in f["segments"] if len(seg) > 1 for x in seg if x[0] == "num" and x[4]}
    if result_units - operand_units:
        return "result unit on no operand"  # 2 × 0.5 = 1 s: the unit must come with an operand
    for seg in f["segments"]:
        if not seg:
            return "empty side"
        if len(seg) == 1 and seg[0][0] == "num":
            results.append((seg[0][1], calc_value(seg[0][1])))
            continue
        expr = []
        for kind, v, *_ in seg:
            if kind == "num":
                n = calc_value(v)
                if n not in grounded:
                    return f"operand {v} not in quote or question"
                expr.append(repr(n))
            else:
                expr.append({"×": "*", "x": "*", "X": "*", "÷": "/", "−": "-", "＋": "+"}.get(v, v))
        try:
            values.append(_calc_eval(ast.parse(" ".join(expr), mode="eval")))
        except (SyntaxError, ValueError, ZeroDivisionError, RecursionError):
            return "not a formula"
    if not values or not results:
        return "no computed side and stated result"
    v0 = values[0]
    if any(not math.isclose(v, v0, rel_tol=1e-12, abs_tol=1e-12) for v in values[1:]):
        return "recomputed value differs"
    for t, r in results:
        if t[:2].lower() == "0x" or t[-1].lower() == "h" or isinstance(r, int) and float(v0).is_integer():
            if not (float(v0).is_integer() and int(v0) == r):
                return "recomputed value differs"
        else:  # the stated decimal is v0 rounded to the places written, at least 2: 0.33 for 1/3, never 0.005 for 0.0005
            places = max(2, len(t.split(".")[1]) if "." in t else 0)
            if not math.isclose(round(v0, places), r, abs_tol=10 ** -(places + 3)) or r == 0 != v0:
                return "recomputed value differs"
    return {"formula": f["span"], "value": v0}


# What may stand on either side of a number of a conversion said in words (converted). A sign, a limit, a range or a
# longer unit (－85 V, ≦85 V, 85 V AC) can be written in too many ways to list, so the good neighbours are listed
SAID_BEFORE = re.compile(r"(?:^|[(（]|(?<!\d)[,，:：]|(?<!不)[為为是即]|(?:預設|設定|初始|出廠)值|預設|單位|對應|(?<![一-鿿])等於"
                         r"|\b(?:is|of|unit|default|value|i\.e\.|(?:converts?|corresponds?|defaults?|equals?|equivalent) to))\s*$", re.I)
SAID_AFTER = re.compile(r"\s*(?:$|[。；;、()（）]|[.,，](?!\d)|即|換算|對應|等於|(?:in units|corresponds?|converts?|equals?)\b)", re.I)
ROW_STEP = re.compile(r"[(（]\s*(?:1\s?=\s?)?(0\.0*1\s?" + UNITS + r")\s*[)）]")  # (0.01V), (1=0.1 s): the unit of a parameter row


def quantities(text: str) -> list[tuple[Decimal, str, re.Match]]:
    """The decimal numbers of text: value, unit as unit_key reads it ("" for none), the match."""
    found = ((NUM_RX.match(m[0])[0], m) for m in NUM_UNIT_RX.finditer(text))
    return [(Decimal(n), unit_key(m[0][len(n):]), m) for n, m in found if not n.endswith("h")]


def stored_value(cells: list[str]) -> tuple[str, str] | None:
    """The stored value and the printed step of one parameter row. The step stands in brackets in the cell of the range
    and is the only step of the row; the stored value fills a cell of its own after it, the only one there with a digit.
    In every such row of the manuals of 2026-12-24 (percent aside) that is the default column; a range end, a No. 7 or an
    index never is."""
    if sum(n.normalize().as_tuple().digits == (1,) and (n < 1 or u not in ("", "%")) for x in cells for n, u, _ in quantities(x)) != 1:
        return None
    for i, x in enumerate(cells):
        if step := ROW_STEP.search(x):
            stored = lone_number(cells[i + 1:])
            return (stored, step[1]) if re.fullmatch(r"[1-9][0-9]*", stored) else None
    return None


def lone_number(cells: list[str]) -> str:
    """The only cell with a digit, when it is a bare number; else ''."""
    found = [y for y in cells if re.search(r"\d", y)]
    return found[0] if len(found) == 1 and re.fullmatch(r"\d+(?:\.\d+)?", found[0]) else ""


def cells_of(quote: str, passage_text: str) -> set[tuple[str, ...]]:
    """The cells of every passage row that holds the whole quote, without the editors' notes."""
    norm = lambda x: mvp_index.ws(retrieve.opened(x))
    return {tuple(norm(x) for x in retrieve.NOTE_RX.sub("", retrieve.opened(ln)).split("|")[1:-1])
            for ln in passage_text.split("\n") if has(norm(quote), norm(ln))}


# W3 (PM 2026-12-24): what a parameter row prints as the unit of its value: a step or a unit in brackets, or the unit
# right after the range, with what it is per (r/min perV)
_UNIT = r"(?:sec|秒|℃|" + UNITS[3:]
ROW_UNIT = re.compile(r"[(（]\s*(?:(?:單位|units?)\s*[:：]?\s*)?((?:1\s?=\s?)?(?:0\.0*1|1)\s?" + _UNIT + r")\s*[)）]"
                      r"|[(（]\s*(?:單位|units?)\s*[:：]?\s*(" + _UNIT + r")\s*[)）]"
                      r"|\d\s*[~～–-]\s*[\d,]+\s?(" + _UNIT + r"(?![A-Za-z0-9])(?:\s?(?:\([\d%]+\)\s?)?(?:per|/)\s?(?:\d+\s?)?[A-Za-z%]+)*)", re.I)
UNIT_SAID = {"zh": "（手冊同一列印的單位：{}）", "en": " (unit printed in the same manual row: {})"}
UNIT_ADDED = re.compile("|".join(re.escape(x).replace(r"\{\}", r"((?:[^()（）]|\([^()]*\))+)") for x in UNIT_SAID.values()))


def unit_key_of(printed_: str) -> str:
    """One key for one unit: 1=0.01% -> 0.01%, 1ms -> ms, 0.1 秒 -> 0.1s."""
    return re.sub(r"秒|sec(?![a-z])", "s", re.sub(r"^1(?=\D)", "", re.sub(r"\s", "", printed_).split("=")[-1].lower()))


def says_unit(text: str, printed_: str) -> bool:
    key = unit_key_of(printed_)
    return bool(re.search((r"(?<![\d.])" if key[0].isdigit() else "(?<![a-z])") + r"\s?".join(map(re.escape, key)) + r"(?![a-z]|\s?(?:per|/))",
                          re.sub(r"秒|sec(?![a-z])", "s", text.lower())))


# 1,000 = an alarm after more than 1,000ms: the number that is set, said again with its unit. Not 1=1ms (a step, ROW_UNIT) and
# not a code whose meaning has a quantity (0 = 1.75ms, 21 = 1 ~ 15,000 ms, 9 = ASYNC 10ms): the two numbers are one
TOLD_UNIT = re.compile(r"(?<![\w.,~～–-])(\d[\d,]*)\s?=[^=]*?(?<![\d.,~～–-])(?<![~～–-]\s)\1\s?(" + _UNIT + r")(?![A-Za-z0-9/])")


def told_units(cells: tuple[str, ...]) -> list[tuple[int, str]]:
    """[(cell, unit)] of a description that says the set number again with its unit, which is the only unit in the cell."""
    out = []
    for i, x in enumerate(cells):
        units = {unit_key_of(m[1]) for m in re.finditer(r"\d\s?(" + _UNIT + r")(?![A-Za-z0-9])", x)}
        if len(units) == 1 and (m := TOLD_UNIT.search(x)) and int(m[1].replace(",", "") or 0) > 1:
            out.append((i, m[2]))
    return out


def printed_unit(cells: tuple[str, ...]) -> tuple[str, str] | None:
    """(stored value, unit as printed) of a parameter row that prints one unit; its value is the only number after it. A
    code of the row's list (0: Off) and a bit field (05-15 prints the ms of 03-13) are no quantity."""
    found = [(i, next(g for g in m.groups() if g)) for i, x in enumerate(cells) for m in ROW_UNIT.finditer(x)]
    if not found and complete_on():
        found = told_units(cells)
    stored = lone_number(cells[found[-1][0] + 1:]) if len({unit_key_of(u) for _, u in found}) == 1 else ""
    codes = rf"(?<![\w.]){re.escape(stored)}\s?(?:[:：]|=\s?(?![\d.]))|\b0\s?=|\bbit\s?(?:\d|field)"
    return (stored, found[0][1]) if stored and not any(re.search(codes, x, re.I) for x in cells) else None


def add_units(lg: str, kept: list[dict], chunks: list[dict], reply: str) -> bool:
    """W3: a sentence that gives a row's stored value as the default, in a reply that says the row's unit nowhere, gets
    the unit as printed, right after the number, once per row of a manual (DEV and BVP print one 05-10). True when a
    sentence changed. The words stand in the claim's text: desk.split finds the claims in the reply by it, and
    claim_notices reads the added unit back from it. Route s1 (whose groups are compared) never comes here."""
    import lookup_v3
    done = set()
    for cl in kept:
        chunk = chunks[cl["passage"] - 1]
        text, rows = cl["text"], cells_of(cl["quote"].replace("\\n", " "), retrieve.with_printed(chunk["text"]))
        row = rows.pop() if len(rows) == 1 and not cl.get("row") and not cl.get("quote_extra") else ()
        stored, unit = printed_unit(row) or ("", "")
        if not unit or (chunk["doc_id"], row) in done or says_unit(reply, unit) or not set(lookup_v3.keys(text)) <= set(lookup_v3.keys(" | ".join(row))):
            continue
        for n, u, m in quantities(text):
            start = max(text.rfind("。", 0, m.start()), text.rfind(". ", 0, m.start())) + 1
            if (n, u) == (Decimal(stored), "") and DEFAULT_RX.search(text, start, m.start()) and SAID_BEFORE.search(text[:m.start()]) and SAID_AFTER.match(text, m.end()):
                cl["text"] = text[:m.end()] + UNIT_SAID[lg].format(unit) + text[m.end():]
                done.add((chunk["doc_id"], row))
                break
    return bool(done)


NAME_HEAD = re.compile(r"(?:欄位|參數)?名稱|(?:field\s*)?name", re.I)  # the header of the column that names a parameter


# A number that stands alone: no name before it (the limit 99-01) and none behind it, in brackets or not
_ALONE_BEFORE = re.compile(r"(?:^|[，,。；;：:、\s]|參數|編號|的|將|把|當|若|由|與|和|\bID)\s*$|\b(?:parameters?|of|for|in|to|and|set|setting)\s*$", re.I)
_ALONE_AFTER = re.compile(r"\s*(?:$|[，,。；;：:、.]|參數(?!\s*[（(「『\"])|的|為|是|設|應|可|在|預設|原廠|出廠|初始|單位|數值|=|(?:is|are|has|on|of|for|in|to|at|can|must|should|defaults?|the|sets?|takes?)\b)", re.I)


def own_name(claim: dict, chunk: dict) -> tuple[str, str] | None:
    """(parameter number, name as printed) of the parameter row a claim quotes; None for a row of several parameters or a reserved
    one, and for a table that does not say which column is the name."""
    import lookup_v3
    chunk = chunk | {"text": retrieve.with_printed(chunk["text"])}
    row, _ = passage_row(chunk, mvp_index.ws(retrieve.opened(claim["quote"]).replace("\\n", " ")))
    if not row or row_markers([v for _, v in row["pairs"]]):
        return None
    numbers = [k for k in lookup_v3.keys(row["key"]) if re.fullmatch(r"\d\d-\d\d", k)]
    names = [v for h, v in row["pairs"] if h and NAME_HEAD.fullmatch(h.strip())]
    if len(numbers) != 1 or len(names) != 1 or lookup_v3.keys(names[0]) or not re.search(r"[^\W\d_]{2}", names[0]):
        return None
    return numbers[0], names[0]


def add_names(lg: str, kept: list[dict], chunks: list[dict]) -> None:
    """DEXRAG_COMPLETE: the first sentence that gives a parameter by its number alone gets the name its own row prints, right after
    the number. Not when the reply has the name, or half of its words, and no Chinese name in an English reply."""
    words = lambda x: set(re.findall(r"[a-z]{2,}", x.casefold())) | {x[i:i + 2] for i in range(len(x) - 1) if re.fullmatch(r"[一-鿿]{2}", x[i:i + 2])}  # noqa: E731
    said, done = words(" ".join(cl["text"] for cl in kept)), set()
    for cl in kept:
        if cl.get("row") or cl.get("quote_extra") or not (got := own_name(cl, chunks[cl["passage"] - 1])):
            continue
        number, name = got
        at = re.search(rf"(?<![A-Za-z0-9_.-]){number}(?![A-Za-z0-9_-])", cl["text"])
        if not at or number in done or 2 * len(words(name) & said) >= len(words(name)) or lg == "en" and re.search(r"[一-鿿]", name):
            continue
        before = asked._models().sub(" ", cl["text"][:at.start()])
        if not _ALONE_BEFORE.search(before) or not _ALONE_AFTER.match(cl["text"], at.end()):
            continue
        cl["text"] = cl["text"][:at.end()] + (f"（{name}）" if lg == "zh" else f" ({name})") + cl["text"][at.end():].lstrip(" " if lg == "zh" else "")
        done.add(number)


_VALUE = re.compile(r"((?<![A-Za-z])[A-Z]+[-_]?)?(?<![\d.])(\d+(?:\.\d+)?)(?!\d)\s?(" + _UNIT + r"(?![A-Za-z0-9]))?")
COMPARED = {"zh": {"same": "和前面說的 {} 一樣。", "different": "和前面說的 {} 不一樣。"},
            "en": {"same": "This is the same as the {} given before. ", "different": "This is not the same as the {} given before. "}}


# 24 ~ 60 VDC, 24 V 以上、60 V 以下. 24 和 60 V may be two values as well: taken for a range, the program then only says less
_SPAN = re.compile(r"([-+]?\d+(?:\.\d+)?)\s?(" + _UNIT + r"(?![A-Za-z0-9]))?\s*(?:[~–—-]|以上[,、]?|[,、]\s*最[高大]為?|(?:以上)?[至到和與]|\bto\b|\band\b)\s*"
                   r"([-+]?\d+(?:\.\d+)?)\s?(" + _UNIT + r"(?![A-Za-z0-9]))?")


def _told(text: str) -> str:
    import lookup_v3
    text = re.sub(r"(?<=\d),(?=\d{3})", "", unicodedata.normalize("NFKC", text))
    return lookup_v3.TOKEN.sub(" ", re.sub(r"\bdeg\s?C\b", "°C", re.sub(r"\brpm\b", "r/min", text, flags=re.I)))


def told_values(text: str) -> set[tuple[str, Decimal]]:
    """The values of a text, each with its kind: the unit, or the letters before the number (CN5); '' for a number alone. Parameter
    numbers and addresses are none."""
    kind = lambda m: unit_key(m[3]) if m[3] else re.sub(r"[-_]", "", m[1] or "").lower()  # noqa: E731
    return {(kind(m), Decimal(m[2])) for m in _VALUE.finditer(_told(text))}


def in_a_range(value: tuple[str, Decimal], text: str) -> bool:
    """The value, as told_values gives it (without its sign), lies in a range the text prints."""
    kind, number = value
    for m in _SPAN.finditer(re.sub(r"±\s?(\d+(?:\.\d+)?)", r";-\1 ~ \1", _told(text))):
        ends = Decimal(m[1]), Decimal(m[3])
        if kind in ("", unit_key(m[4] or m[2] or "")) and min(ends) <= number <= max(map(abs, ends)):
            return True
    return False


def compared(o: dict, kept: list[dict], chat: str | None, lg: str) -> str:
    """The sentence that says whether the value is the one given earlier in the chat, or "". The model says which value it compared
    with and what it found; it is printed only when the value stands in `chat`, our earlier replies, and the values of the sentences
    agree: the same one in each of them, or another one of the same kind and that one in none. Never "not the same" for one value inside
    a range of the answer, and what only the customer said is not compared with: 48 V is not 24 ~ 60 V, nor a limit of 60 V, and is right for both."""
    got = o.get("compared")
    earlier, found = (str(got.get("earlier") or "").strip(), got.get("is")) if chat and isinstance(got, dict) else ("", None)
    close = lambda x: re.sub(r"\s+", "", x)  # noqa: E731
    if found not in COMPARED[lg] or not earlier or len(earlier) > 40 or close(earlier) not in close(chat):
        return ""
    values, now = told_values(earlier), [told_values(cl["text"]) for cl in kept]
    if not values <= told_values(chat):  # 1 V, of a chat that says 31 V
        return ""
    values = {v for v in values if v[0]} or values if found == "different" else values
    every = set().union(*now)
    if not values or (not all(values <= x for x in now) if found == "same" else
                      values & every or not {k for k, _ in values} <= {k for k, _ in every} or
                      not _SPAN.search(_told(earlier)) and any(in_a_range(v, cl["text"]) for v in values for cl in kept)):
        return ""
    return COMPARED[lg][found].format(earlier)


def converted(claim: dict, passage_text: str, number_text: str) -> tuple[list[dict], str]:
    """2026-12-24: a unit conversion the claim says in words (預設值為 8500，單位為 0.01V，換算後為 85 V). A number of the
    claim is good when it is exactly the stored value times the step, in the step's unit. Both are read from the passage
    row that holds the whole quote (stored_value), as a quote may start or end inside a range; the quote prints both and
    the claim writes both. No percent, no unit prefix. Returns the conversions and number_text without their results."""
    norm = lambda x: mvp_index.ws(retrieve.opened(x))
    quote = claim["quote"].replace("\\n", " ")
    rows = {stored_value(cells) for cells in cells_of(quote, passage_text)}
    if len(rows) != 1 or None in rows:
        return [], number_text
    (stored, step), = rows
    size = NUM_RX.match(step)[0]
    unit = unit_key(step[len(size):])
    want = {(Decimal(stored), ""), (Decimal(size), unit)}
    alone = lambda text: [q for q in quantities(text) if SAID_BEFORE.search(text[:q[2].start()]) and SAID_AFTER.match(text, q[2].end())]
    printed_ = {q[:2] for q in quantities(norm(quote.replace("|", " ; ")))}  # the 10 of | 10 | A | is no 10 A
    if unit == "%" or not want <= printed_ or not want <= {q[:2] for q in alone(claim["text"])}:
        return [], number_text
    done, rest = [], number_text
    for n, u, m in reversed(alone(number_text)):
        if u == unit and n == Decimal(stored) * Decimal(size):
            done.insert(0, {"formula": f"{stored} × {step} = {m[0]}", "value": calc_value(NUM_RX.match(m[0])[0])})
            rest = rest[:m.start()] + " " + rest[m.end():]
    return done, rest


def computed_release(claim: dict, passage_text: str, number_text: str, quote: str, question: str, keep) -> list[dict] | None:
    """c2 (Fable 2026-11-24): a claim number missing from the quote may be the result of a formula the claim writes out.
    Every formula in the claim must recompute; after removing them, every number left must still pass keep (the
    ordinary quote / question rule). Operands come only from this claim's quote and the question. A claim without a
    formula may say a unit conversion in words (converted)."""
    fs = formulas(number_text)
    if not fs:
        done, rest = converted(claim, passage_text, number_text)
        return done if done and keep(rest) else None
    grounded = set()
    for src in (quote, question):
        for m in [*NUM_RX.finditer(src), *HEX_RX.finditer(src)]:
            if src[max(0, m.start() - 1):m.start()] in ("-", "−"):
                continue  # -20 (or the 03 of 05-03) is not the value 20 (3)
            try:
                grounded.add(calc_value(m[0]))
            except ValueError:
                pass
    done = []
    for f in fs:
        r = formula_check(f, grounded)
        if isinstance(r, str):
            return None
        done.append(r)
    rest = number_text
    for f in reversed(fs):
        rest = rest[:f["start"]] + " " + rest[f["end"]:]
    return done if keep(rest) else None


NAME_RX = re.compile(r"(?<![A-Za-z0-9_])(?:RS[ -]?(?:232|485)|CiA[ -]?(?:301|402)|DS[ -]?402)(?![A-Za-z0-9_]|[.,-]\d)", re.I)


ANY_NAME_RX = re.compile(r"(?<![A-Za-z0-9_])(?:RS[ -]?\d{3}|CiA[ -]?\d{3}|DS[ -]?\d{3}|CANopen|CAN|EtherCAT|Modbus|USB|Bluetooth)(?![0-9])|藍牙", re.I)


def without_names(text: str, quote: str, *printed: str) -> str:
    """The claim text without its interface and protocol names (RS-485, CiA 402): their number is no value. Only a name
    the question or the passage writes too, with any spacing or hyphen; another occurrence of the number stays checked.
    A quote that prints another such name and not this one is about the other (CN6 is RS-232): the name stays checked."""
    key = lambda s: re.sub(r"[ -]", "", s).casefold()  # noqa: E731
    known, quoted = ({key(m[0]) for s in where for m in rx.finditer(s)} for where, rx in ((printed, NAME_RX), ((quote,), ANY_NAME_RX)))
    if quoted:
        known &= quoted
    return NAME_RX.sub(lambda m: " " if key(m[0]) in known else m[0], text)


_VALUE_OR_CODE = re.compile("|".join(rx.pattern for rx in (NAME_RX, HEX_RX, IDENTIFIER_RX, NUM_UNIT_RX)), re.I)


def also_in(text: str, typed: str) -> str:
    """text without each number (with its unit), code and interface or protocol name that `typed` does not write too. Units are compared as the
    checks do (48v and 48 V), a name by its number: who types 402, RS485 or DS402 has named CiA 402 or RS-485."""
    def of(s: str) -> set[str]:
        rest = NAME_RX.sub(" ", s)
        return ({re.sub(r"\D", "", m[0]) for m in NAME_RX.finditer(s)} | {m[0].lower() for m in HEX_RX.finditer(rest)}
                | identifiers(rest) | {plural_key(t) for t in NUM_UNIT_I.findall(rest)})
    there = of(asked.half(typed))
    return _VALUE_OR_CODE.sub(lambda m: m[0] if of(m[0]) <= there else " ", asked.half(text))


def check(claim: dict, chunks: list[dict], question: str = "", *, route: str = "reason", said: str | None = None) -> tuple[str, int, int] | str:
    """_checked, then option_check.fix: a setting code never keeps the name of another code (M1 X2, 2026-12-21)."""
    result = _checked(claim, chunks, question, route=route, said=said)
    if isinstance(result, str):
        return result
    import option_check
    return option_check.fix(claim, chunks[claim["passage"] - 1]) or result


def checked_twice(claim: dict, chunks: list[dict], question: str, *, route: str, said: str | None = None) -> tuple[str, int, int] | str:
    """check, then with DEXRAG_STRICT=1 strict_check for a sentence that passed it. For the sentences the model writes for a reply (answer,
    said_again); a row the program prints as the manual does needs none."""
    result = check(claim, chunks, question, route=route, said=said)
    if isinstance(result, str) or os.environ.get("DEXRAG_STRICT") != "1":
        return result
    import strict_check
    return strict_check.why(claim, chunks, question if said is None else said) or result


def _checked(claim: dict, chunks: list[dict], question: str = "", *, route: str = "reason", said: str | None = None) -> tuple[str, int, int] | str:
    """(doc_id, first page, last page) of a valid claim, else the reason it is dropped. A number in the claim text must be
    in the quote; it may also be a number the question states, with the same unit (restating it adds no fact; 13 bit
    and 13 bits are one unit), or a value of the cited passage's own section heading (section_numbers).
    The pages are the single page that holds the quote, else the chunk pages it spans.
    Only ordinary facts can replace the sentence with a manual row. S1 compares model
    sentences and reasoning generates new facts, so both keep numerical validation.
    said (DEXRAG_CHATWRITE, turn.Talk.lends): it stands for the question wherever that may lend a number or a name; `question` was written by
    the model and lends none the customer has not typed."""
    lg, question = lang(question), question if said is None else said
    row_form = rownum_on() and route == "fact" and "row" in claim and not isinstance(claim.get("quote"), str)
    tag = claim.pop("row", None)  # only the checker can supply this metadata (C: the model's row tag, read below)
    if row_form:  # C: a row fact before any check, so every drop below still counts as one (run 3 rate denominator)
        claim["row_tag"] = tag
    if not 1 <= claim["passage"] <= len(chunks):
        return "passage out of range"
    if rownum_on() and not isinstance(claim.get("quote"), str):  # C: the row form has no quote
        return row_fact(claim, tag, chunks, question) if route == "fact" else "no quote"
    if rownum_on() and route == "fact":
        claim["quote"] = ROW_TAG_RX.sub("", claim["quote"])  # a tag copied into a quote is not passage text
    c = chunks[claim["passage"] - 1]
    c = c | {"text": retrieve.with_printed(c["text"])}  # operator 2026-11-23: a [原印 X] row matches as corrected or as printed
    claim["quote"] = claim["quote"].replace(JUDGED_SHOWN, JUDGED_TAG)  # DA-10: the shown marker stands for [判讀]
    if evctx():
        claim["quote"] = re.sub(r"(?m)^〔(\d+)〕 ", r"[\1] ", claim["quote"])
    quote = mvp_index.ws(retrieve.opened(claim["quote"]).replace("\\n", " "))  # models sometimes write a cell break as a literal \n
    if (segs := [x for x in re.split(r"\s*(?:\.\.\.|…)\s*", quote) if x]) and len(segs) > 1:
        # PH-8: a quote that skips cells with "..." stands for the one passage line holding every piece, in order
        quote = next((q for ln in map(mvp_index.ws, c["text"].split("\n")) if (q := in_order(segs, ln))), "")
        if quote:
            claim["quote"] = quote  # the notes and the page lookup see the cells the model skipped
    if quote and not has(quote, mvp_index.ws(c["text"])) and (matched := table_quote(claim["quote"], c["text"])):
        quote = claim["quote"] = matched
    in_q = {plural_key(t) for t in NUM_UNIT_I.findall(question)}  # PH-8: 48v, 48 V and 48VDC in a question are one number
    in_q |= {m[0].lower() for m in HEX_RX.finditer(question)}
    in_q |= {t + "h" for t in in_q if t.isdigit()}  # "FC 10" in a question is function code 10h
    in_q |= {"0x" + t[:-1] for t in in_q if re.fullmatch(r"\d[0-9a-f]*h", t)}  # 0x95 is another way to write 95h
    if not quote or not has(quote, mvp_index.ws(c["text"])):
        hits = pair_rows(claim["quote"], chunks[claim["passage"] - 1]["text"]) if evquote() else []
        if not hits:
            return "quote not in passage"
        claim["quote_shown"], claim["quote"] = claim["quote"], hits[0][0]  # K1: from here on the source row is the quote
        quote = mvp_index.ws(retrieve.opened(claim["quote"]))
        if unquoted_number(claim["text"], in_q, hits):
            return "number from an unquoted cell"
    if claim["quote"].lstrip().startswith("#") or any(  # PH-11: a section title is not evidence (prompt rule 1)
            ln.startswith("#") and mvp_index.ws(ln.lstrip("# ")) in (quote, quote.lstrip("# ")) for ln in c["text"].split("\n")):
        numbers = set(DIGIT_RUN_RX.findall(claim["text"]))
        if FACT4_HEADING and numbers and numbers <= heading_numbers(quote):
            return cite_of(c, quote, claim["text"])
        return "quote is a heading"
    if route == "fact" and (rowprint_on() or rownum_on()) and not formulas(claim["text"]):
        # C: W1 beneath it, on C's binding (a quote-form table fact prints the row C would have tagged)
        row, _ = passage_row_c(c, quote) if rownum_on() else passage_row(c, quote)
        if row:
            # W0 retains the raw model output in the server trace. No consumer
            # of the checked claim can display the unchecked sentence.
            claim["row"] = row
            claim["text"] = row_text(lg, row)
            return row["doc"], *row["pages"]
    unnamed = without_names(claim["text"], quote, question, c["text"])
    number_text, unsupported = (identifier_number_text(unnamed, quote, question, c.get("section_headings") or [])
                                if FACT4_IDENTIFIER else (unnamed, set()))
    in_quote = set(NUM_RX.findall(quote)) | {m[0] for m in HEX_RX.finditer(quote)}
    head = head_toks(quote, c["text"])
    sect = section_numbers(c)

    def missing_of(text: str) -> tuple[set[str], set[str]]:
        want = {t for t in num_tokens(text) if t not in in_q and plural_key(t) not in in_q}
        missing = {t for t in want if (t if t.lower().startswith("0x") else NUM_RX.findall(t)[0]) not in in_quote
                   and not tok_in(t, head) and not (t not in unsupported and in_section(t, sect))}
        if missing:
            # Additive fallback: remove only whole hex literals supported by an equal hex value in the quote.
            # Re-tokenising the remainder keeps a decimal occurrence checked even when it shares a hex digit run.
            value = lambda t: int(t[:-1] if t[-1].lower() == "h" else t[2:], 16)
            hex_values = {value(m[0]) for m in HEX_RX.finditer(quote)}
            remaining = HEX_RX.sub(lambda m: " " if value(m[0]) in hex_values else m[0], text)
            missing &= num_tokens(remaining)
        return want, missing

    want, missing = missing_of(number_text)
    if missing & unsupported:
        return f"numbers not in quote: {sorted(missing)[:3]}"
    if missing:
        # PH-6: the claim's numbers may stand on a nearby line the model was given (a spec line quoted, the wiring row
        # on the next page holds the value): a line of the same manual, on the quote's page or the next / previous one,
        # printing every number of the claim with its unit (24V, never the 24 of 03-24) is added to the quote
        d, a0, b0 = cite_of(c, quote, claim["text"])
        order = [claim["passage"] - 1] + [i for i in range(len(chunks)) if i != claim["passage"] - 1]
        for i in order:
            if chunks[i]["doc_id"] != d:
                continue
            for line in map(mvp_index.ws, chunks[i]["text"].split("\n")):
                if line and all(tok_in(t, num_tokens(line)) for t in want):
                    _, a1, b1 = cite_of(chunks[i], line, claim["text"])
                    if max(a0, a1) - min(b0, b1) <= 1 and not same_table_borrow(c, quote, claim["text"], chunks[i], line):
                        claim["quote_extra"] = line
                        return d, min(a0, a1), max(b0, b1)
        # c2 (Fable 2026-11-24): a number the claim computes by a written formula from this quote's or the question's
        # numbers, and that recomputes, or by a unit conversion in words (converted), is kept and marked; any other
        # missing number still drops the claim
        if computed := computed_release(claim, c["text"], number_text, quote, question, lambda rest: not missing_of(rest)[1]):
            claim["computed"] = computed
            return cite_of(c, quote, claim["text"])
        return f"numbers not in quote: {sorted(missing)[:3]}"
    return cite_of(c, quote, claim["text"])


def cite_of(c: dict, quote: str, text: str) -> tuple[str, int, int]:
    """The single page of the chunk that holds the quote (best_page on a tie), else the chunk's page span."""
    pages = pages_of(c["doc_id"])
    printed_ = printed_pages_of(c["doc_id"])
    hit = [p for p in range(c["pages"][0], c["pages"][-1] + 1)
           if has(quote, pages.get(p, "")) or has(quote, printed_.get(p, ""))]
    if not hit:
        return c["doc_id"], c["pages"][0], c["pages"][-1]
    p = best_page(c["doc_id"], hit, quote, text)
    return (c["doc_id"],) + split_row(c["doc_id"], p, quote)


_SPLIT_ROWS: dict[str, tuple[list, list]] = {}


def _split_rows(doc: str) -> list[tuple[int, str, list[str]]]:
    """split_row's data rows of doc (page, normalized line, cells), built once per src_lines list (C: row tagging
    calls row_at on every row of every passage; a patched src_lines in a test is a new list and is read anew)."""
    sl = src_lines(doc)
    got = _SPLIT_ROWS.get(doc)
    if got is None or got[0] is not sl:
        sep = re.compile(r"^\|[\s:\-|]+\|\s*$")
        rows = [(pg, n, [x.strip() for x in raw.split("|")[1:-1]]) for k, (pg, n, raw) in enumerate(sl)
                if raw.startswith("|") and not sep.match(raw) and not (k + 1 < len(sl) and sep.match(sl[k + 1][2]))]
        _SPLIT_ROWS[doc] = got = (sl, rows)
    return got[1]


def split_row(doc: str, p: int, quote: str) -> tuple[int, int]:
    """(first, last) page: a quoted table row that the PDF splits across a page break is cited on both pages. Split
    means: the last data row of one page and the first data row of the next have the same key cell, and one leaves
    empty a cell the other fills (a continued row, not two rows of one key)."""
    rows = _split_rows(doc)
    i = next((k for k, (pg, n, _) in enumerate(rows) if pg == p and has(quote, n)), None)
    for a, b in ((i, i + 1), (i - 1, i)) if i is not None else ():
        if 0 <= a and b < len(rows):
            (pa, _, x), (pb, _, y) = rows[a], rows[b]
            if pb == pa + 1 and x[0] and x[0] == y[0] and len(x) == len(y) and any(bool(u) != bool(v) for u, v in zip(x, y)):
                return pa, pb
    return p, p


def best_page(doc: str, hit: list[int], quote: str, text: str) -> int:
    """The page whose quote lines share the most claim words with the claim; a tie keeps the first page.
    A quote printed on several pages (a repeated table row, a heading) is cited where its row matches the claim."""
    if len(hit) == 1:
        return hit[0]
    words = set(re.findall(r"[A-Za-z0-9.+-]{2,}", text)) | {a + b for a, b in zip(text, text[1:]) if "一" <= a <= "鿿" and "一" <= b <= "鿿"}

    def score(p: int) -> int:
        sl = src_lines(doc)
        ctx = []
        for i, (pg, n, raw) in enumerate(sl):
            if pg == p and quote in n:
                j = i  # a prose line keeps the lines of its paragraph above it ("RS-485 ... CN4." then "... 2m 以內")
                while not raw.startswith("|") and j > 0 and sl[j - 1][1] and not sl[j - 1][2].startswith(("|", "<!--")):
                    j -= 1
                ctx.append(" ".join(x[1] for x in sl[j:i + 1]))
        return max(sum(w in n for w in words) for n in ctx or [pages_of(doc)[p]])
    return max(hit, key=lambda p: (score(p), -hit.index(p)))


# a question that wants every item of a list, and the word that names a list of features
WHOLE_LIST = re.compile(r"有哪|哪些|哪幾|哪几|有什麼|有什么|列出|列給|全部|所有|各|每[一個]|\b(?:list|every|all|which|what are)\b", re.I)
FEATURES = re.compile(r"特[點点色]|\bfeatures?\b", re.I)
# all a question for a whole table says beside the model: the kind of thing listed, never which of them
WHOLE_TABLE = re.compile(
    r"\d+\s*個|這個|是?什麼(?:訊號|信號)|哪些|哪幾|哪几|有什麼|有什么|是什麼|什麼|列出|列給|來|全部|所有|每[一個]?|各自?|分別|代表|意思|總共|幾個|完整|請問|请问|請|幫我|給我|告訴我|想知道|支援|有|是|的|和|與|及|呢|嗎|吧|我|"
    r"系列|驅動器|產品|手冊|規格書|型號|編碼|碼|欄位|項目|清單|列表|表格?|連接器|接頭|端子台?|接腳|腳位|針腳|腳|預設|定義|名稱|說明|功能|特[點点色]|警報碼?|警报|參數|参数|原因|"
    r"\b(?:can|could|you|please|me|list|show|give|tell|every|all|each|which|what|are|is|does|do|have|has|for|stand|mean|the|of|on|in|a|an|and|its|it|them|there|"
    r"series|drive|driver|product|manual|model|codes?|fields?|(?:two|three|four|five|six|seven|eight|nine|ten|\d+)\s+(?:fields|pins|items)|items?|table|connector|terminals?|"
    r"pins?|pinout|names?|functions?|features?|alarms?|parameters?|causes?|IO|CN\d+|J\d+|TB\d+)\b|I/O", re.I)
LIST_MAX = 24  # items of one list or table
LIST_FROM = 4  # rows of one list the model gives before the program adds the others (rest_of_list)
COUNTED = re.compile(r"(\d+)\s*個")  # 18 個 pin 腳: the whole table only when it has 18 rows (rest_of_list)


def _lists(text: str) -> list[list[tuple[str, str, str]]]:
    """The bullet lists and the tables of a passage: [(line, the item as a sentence of the reply, a row's first cell)].
    A 'header' that starts with ① is the first row of a model-code table (as row_tables' "misread"): no column has a name.
    A table with a second header row inside (_subheader: Bit 7 … Bit 0 under Bit 15 … Bit 8) is left out: the rows below it are not
    under the names of the first."""
    import lookup_v3
    out, run, head, second = [], [], None, False
    lines = text.split("\n") + [""]
    for i, line in enumerate(lines):
        bullet = re.match(r"\s*[-•*]\s+(?=\S)", line)
        row = line.lstrip().startswith("|")
        if run and (not (bullet or row) or bool(row) != run[0][0].lstrip().startswith("|")):
            if not second:
                out.append(run)
            run, second = [], False
        if not row:
            head = None
        if bullet:
            run.append((line.strip(), retrieve.NOTE_RX.sub("", line[bullet.end():]).strip(), ""))
        elif row and not TABLE_SEPARATOR.match(line.strip()):
            cells = lookup_v3.cells(line)
            if head is None and TABLE_SEPARATOR.match(lines[i + 1].strip()):
                head = [] if cells and [bool(CIRCLED.fullmatch(x.strip())) for x in cells[:2]] == [True, False] else cells
            if head is not cells:
                second = second or _subheader({"row": cells})
                named = zip(head if head and len(head) == len(cells) else [""] * len(cells), cells)
                said = "; ".join(f"{h}: {v}" if h else v for h, v in named if v.strip())
                run.append((line.strip(), re.sub(r"\s*<br>\s*", " / ", retrieve.NOTE_RX.sub("", said)).strip(), cells[0] if cells else ""))
    return out


# 哪些腳位有預設功能, which pins are IO: a condition made of the words a table is named with
CONDITION = re.compile(r"(?:哪些|哪幾|哪几)[^，,。？?；;有是]+(?:有|是)|\bwhich\b[^?.,;]*\b(?:are|is|have|has)\s+\w", re.I)


def whole_table(question: str, title: str) -> bool:
    """Whether the question is for the whole list or table: a model, the table's name, and nothing else. Any other word
    may choose among the rows (可以用 ALM-RST 重置, 數位輸入, 保留), and then nothing is added."""
    text = asked.names(asked.plain(question))
    if CONDITION.search(text) or not (WHOLE_LIST.search(text) or FEATURES.search(text)):
        return False
    name = re.sub(r"^[\d.\s]+", "", title).strip()
    if name:
        text = re.sub(re.escape(name), " ", text, flags=re.I)
    return not re.sub(r"[\W_]+", "", WHOLE_TABLE.sub(" ", asked._models().sub(" ", text)))


def rest_of_list(question: str, claims: list[dict], kept: list[dict], chunks: list[dict], said_: str | None = None) -> list[dict]:
    """The model may end a list before its last item, by itself or at SCHEMA's limit. When the question asks for a whole
    list (whole_table) and the claims, LIST_FROM or more, all quote items of one list, its other items are added as the manual prints
    them, each through check() like any claim. The claims must be the list's first items (items picked from it are an answer of their
    own), or the question must ask for the features and the section be the features. A list printed in another language than
    the reply's is left as the model gave it."""
    if len(claims) < LIST_FROM or len(kept) != len(claims) or len({cl["passage"] for cl in kept}) != 1 \
            or not whole_table(question, chunks[kept[0]["passage"] - 1].get("section_title") or ""):
        return kept
    n = kept[0]["passage"]
    c = chunks[n - 1]
    if any(not isinstance(cl.get("quote"), str) for cl in kept):
        return kept
    zh = lang(question) == "zh"
    for items in _lists(c["text"]):
        at = [next((i for i, (line, *_) in enumerate(items) if has(mvp_index.ws(cl["quote"]), mvp_index.ws(line))), None) for cl in kept]
        if None in at or len(set(at)) != len(at) or len(items) > LIST_MAX or any(int(n) != len(items) for n in COUNTED.findall(question)):
            continue
        if sorted(at) != list(range(len(at))) and not (FEATURES.search(question) and FEATURES.search(c.get("section_title") or "")):
            return kept
        printed = " | ".join(said for _, said, _ in items)
        if bool(re.search(r"[一-鿿]", printed)) != zh and (not zh or re.search(r"\b[a-z]{3,} [a-z]{3,}\b", printed, re.I)):
            return kept  # printed in the other language: nothing here translates it
        whole = dict(zip(at, kept))
        first = [x for *_, x in items]
        grouped = len(set(first)) < len(first)  # rows of one case under each other: only those of the cases quoted
        for i, (line, said, case) in enumerate(items):
            if i not in whole and not (grouped and case not in {first[j] for j in at}):
                cl = {"text": said, "passage": n, "quote": line}
                if not isinstance(r := check(cl, chunks, question, route="fact", said=said_), str):
                    whole[i] = cl | {"cite": list(r)}
        return [whole[i] for i in sorted(whole)]
    return kept


CONNECTOR = re.compile(r"(?<![A-Za-z0-9])(CN|J|TB)[ -]?(\d+)(?!\d)", re.I)


def connectors(text: str) -> set[str]:
    """CN3, J7, TB2: the connectors and terminal blocks a text names."""
    return {(kind + n).upper() for kind, n in CONNECTOR.findall(text)}


def pin_table(doc: str, a: int, b: int, want: list[tuple[str, ...]]) -> tuple[str, list[dict]] | None:
    """(the connector's heading, the rows of row_at) when one table of pages a to b has every row of `want` (cells, spaces dropped)
    once and the manual says whose pins they are: the table stands right under a heading that names a connector, and no other table
    with the same columns stands under a heading that names it (the Hall and the encoder model's CN4, CN5 and CN8 in one section)."""
    import lookup_v3
    sl, tabs, found = src_lines(doc), row_tables(doc), {}
    for i, page, t, is_head, _ in table_rows(doc):
        if a <= page <= b and not is_head and (key := tuple(mvp_index.ws(x) for x in lookup_v3.cells(sl[i][2]))) in want:
            found.setdefault(t, []).append((key, i))
    found = [(t, dict(hits)) for t, hits in found.items() if len(hits) == len(want) == len(dict(hits))]
    if len(found) != 1:
        return None
    t, at = found[0]
    names, over = connectors(tabs[t]["title"]), tabs[t]["first"] - 1
    while over >= 0 and (not sl[over][2].strip() or re.fullmatch(r"<!-- page \d+ -->", sl[over][2].strip())):
        over -= 1
    if not names or not sl[over][2].startswith("#") or any(
            x != t and e["header"] == tabs[t]["header"] and names & connectors(e["title"]) for x, e in tabs.items()):
        return None
    rows = [row_at(doc, at[key])[0] for key in want]
    return None if None in rows else (re.sub(r"^[\d.\s]+", "", tabs[t]["title"]), rows)


def several_rows(claim: dict, chunks: list[dict], question: str, said_: str | None = None) -> list[dict] | None:
    """PM 2026-12-22 (13-four-fixes.md, 3): a claim check() dropped because its quote joins several rows of a connector's pin
    table -> one claim per row, the connector's heading and the row as the manual prints them, each row through check(); the
    model's sentence is not kept, it may give one row's cell to another. Every line must be a whole row of the same table
    of the cited passage, pin_table must know the connector, the sentence and the question must not be about another one, and every
    number and code of the sentence must be printed in those rows or be in the question (`said_`, as _checked's `said`; which connector is
    asked about is read off the question that was searched with: it can only refuse). None: the claim stays dropped."""
    import lookup_v3

    def cells(line: str) -> tuple[str, ...]:
        got = [mvp_index.ws(x) for x in lookup_v3.cells("|" + re.sub(r"^\||\|$", "", line.strip()) + "|")]
        while got and not got[-1]:
            got.pop()
        return tuple(got)

    lines = [x for x in re.split(r"\n|\\n", claim["quote"]) if x.strip()]
    if len(lines) < 2 or any("|" not in x for x in lines) or not 1 <= claim["passage"] <= len(chunks):
        return None
    c, want, tables = chunks[claim["passage"] - 1], [cells(x) for x in lines], set()
    for items in _lists(c["text"]):
        printed = [(line, said) for line, said, _ in items if line.startswith("|")]
        hits = [[x for x in printed if cells(x[0]) == w] for w in want]
        if all(len(h) == 1 for h in hits):
            tables.add(tuple(h[0] for h in hits))
    if len(tables) != 1 or len(set(want)) != len(want):
        return None
    rows = tables.pop()
    if any(retrieve.NOTE_RX.search(line) for line, _ in rows):
        return None  # an editors' note is left in the cell
    source = pin_table(c["doc_id"], c["pages"][0], c["pages"][-1],
                       [tuple(mvp_index.ws(x) for x in lookup_v3.cells(line)) for line, _ in rows])
    if source is None:
        return None
    title, asked_of = source[0], connectors(question)
    if not connectors(claim["text"]) <= connectors(title) or asked_of and not asked_of & connectors(title):
        return None
    text, shown = claim["text"], " ".join(mvp_index.ws(line) for line, _ in rows)
    lent = question if said_ is None else said_
    asked_for = {plural_key(t) for t in num_tokens(lent)}
    if not NUM_RX.search(text) or not identifiers(text) <= identifiers(f"{shown} {lent}") or any(
            not tok_in(t, num_tokens(shown)) and plural_key(t) not in asked_for for t in num_tokens(text)):
        return None
    out = []
    for (line, said), row in zip(rows, source[1]):
        cl = {"text": said, "passage": claim["passage"], "quote": line}
        r = check(cl, chunks, question, route="fact", said=said_)
        if isinstance(r, str) or "quote_extra" in cl or "computed" in cl:
            return None
        cl["text"] = title + ("：" if lang(question) == "zh" else ": ") + "; ".join([said, *row["notes"]])
        out.append(cl | {"cite": list(r)})
    return out


# A question that rules a case out names it too (不含兩側安裝耳), so a question with any negation is not narrowed: every case
# is listed. A negation of something else (馬達不轉) also lists them all, which hides no value.
RULED_OUT = re.compile(r"[不未非沒没免]|[無无](?!刷)|(?<!分)[別别][用帶带走接]|除了|[扣排撇去拆移]除|[去扣拆拿拔]掉|少了|除外|以外|之外|\bw/o(?:ut)?\b|"
                       r"\b(?:not|cannot|non|none|never|neither|nor|without|exclud\w*|except|minus|unless|besides|apart from|other than|instead of|rather than)\b|"
                       r"\bno\b(?!\.?\s*\d)|n['’]t\b", re.I | re.A)  # ASCII: a Chinese character next to an English word ends it


def given_cases(question: str, cases: list[dict]) -> list[dict]:
    """The cases whose condition the question already writes, letter for letter apart from spaces and capitals; empty when
    it writes none, or holds a negation (RULED_OUT). A bare number or a single character is no condition."""
    text = asked.plain(question)
    if RULED_OUT.search(text):
        return []

    def written(condition: str) -> bool:
        letters = re.sub(r"\s+", "", condition)
        if len(letters) < 2 or not re.search(r"[^\W\d_]", letters):
            return False
        return bool(re.search(r"(?<![0-9A-Za-z.\-])" * letters[0].isascii() + r"\s*".join(map(re.escape, letters))
                              + r"(?![0-9A-Za-z]|[.\-][0-9A-Za-z])" * letters[-1].isascii(), text, re.I))

    hit = [c for c in cases if written(c["condition"])]
    name = lambda c: re.sub(r"\s+", "", c["condition"]).casefold()  # noqa: E731
    return [c for c in hit if not any(name(c) != name(d) and name(c) in name(d) for d in hit)]  # C 版 within C 版以前


def listed_cases(question: str, cases: list[dict], lg: str) -> tuple[list[dict], bool]:
    """(the cases to answer with, as claims; whether the question gives the condition). The sentence is checked and
    printed with its condition in it, so nothing the customer reads is outside the check."""
    given = given_cases(question, cases)
    out = []
    for c in given or cases:
        condition, text = c["condition"].strip().rstrip("：:"), c["text"].strip()
        said = text if not condition or condition.casefold() in text.casefold() else f"{condition}{': ' if lg == 'en' else '：'}{text}"
        out.append({"condition": condition, "text": said, "passage": c["passage"], "quote": c["quote"]})
    return out, bool(given)


def raw_cases(text: str) -> list[dict]:
    """Every case the model wrote, whatever its status says and before any check or filter."""
    try:
        got = json.loads(text)["cases"]
        return [c for c in got if isinstance(c.get("passage"), int) and isinstance(c.get("quote"), str) and isinstance(c.get("text"), str)]
    except (ValueError, KeyError, TypeError, AttributeError):
        return []


def cases_reply(question: str, lg: str, kept: list[dict], left: int, given: bool, full: bool = False) -> dict:
    """The reply that lists the cases. status `answer`, as infer_scope.s1_list: hr.apply and the controller read answers
    only. The state makes the next turn, which may say only the condition, part of this question. `left`: the cases the
    check dropped; the reply never reads as the whole list without them. `full`: the model listed as many as it may."""
    said = CASES_SAID[lg]
    ask = not given and (left or len({re.sub(r"\s+", "", c["condition"]).casefold() for c in kept}) > 1)
    lines = ([said["lead"]] if ask else []) + [render(lg, kept, "concise" if len(kept) == 1 else "detailed")]
    if left:
        lines.append(said["left"].format(n=left))
    if full and not given:
        lines.append(said["full"].format(n=CASES_MAX))
    if ask:
        lines.append(said["ask"])
    return {"reply": "\n".join(lines), "cases": {"shown": len(kept), "left": left, "given": given, "ask": said["ask"] if ask else None},
            **({"state": {"pending": asked.plain(question), "candidates": [], "inferred": False}} if ask else {})}


# DEXRAG_AGAIN=1 (docs/briefs/2026-12-24/host-run-6.md, the sentences the check took out): one more call lets the model say less.
# It answers with the number of the sentence only, so passage and quote are the program's and cannot be exchanged for a line that
# happens to print the number.
AGAIN_SCHEMA = {"type": "object", "additionalProperties": False, "required": ["sentences"], "properties": {"sentences": {
    "type": "array", "maxItems": 8, "items": {"type": "object", "additionalProperties": False, "required": ["n", "text"],
                                              "properties": {"n": {"type": "integer"}, "text": {"type": "string"}}}}}}
AGAIN_MAX_TOKENS = 1000  # eight sentences without quotes
AGAIN_TIMEOUT_S = 30  # not measured yet; longer than that, the first reply stands


def again_on() -> bool:
    """DEXRAG_AGAIN=1: a sentence whose numbers its quote does not print is written once more, for the same quote."""
    return os.environ.get("DEXRAG_AGAIN") == "1"


def left_out(ans: dict) -> list[dict]:
    """The sentences of `answer` to be written once more: passage and quote hold, only a number is not in the quote. A case
    (A2) carries its condition in the sentence and stays out."""
    return [d | {"quote": d.get("quote_shown") or d["quote"]} for d in ans.get("dropped") or []
            if str(d.get("reason")).startswith("numbers not in quote") and "condition" not in d][:AGAIN_SCHEMA["properties"]["sentences"]["maxItems"]]


def again_messages(question: str, before: list[dict], said: str, items: list[dict]) -> list[dict]:
    """The first call and its reply, then the sentences left out, each with its quote."""
    listed = "\n".join(f"{i}. {json.dumps(d['text'], ensure_ascii=False)}\n   quote: {json.dumps(d['quote'], ensure_ascii=False)}" for i, d in enumerate(items, 1))
    name = "Traditional Chinese" if lang(question) == "zh" else "English"
    return [*before, {"role": "assistant", "content": said},
            {"role": "user", "content": (PROMPTS / "again.txt").read_text("utf-8").replace("{{LANG_NAME}}", name).replace("{{SENTENCES}}", listed)}]


def names_in(text: str) -> set[str]:
    """The codes and signal names a sentence writes: identifiers, and words with an underscore or two capitals (CAN_H, STO), no units."""
    return identifiers(text) | {m[0].lower() for m in IDENTIFIER_RX.finditer(text) if ("_" in m[0] or re.search("[A-Z].*[A-Z]", m[0]))
                                and not re.search(r"\d", m[0]) and not re.fullmatch(UNITS, m[0], re.I)}


def said_again(raw: str, items: list[dict], question: str, chunks: list[dict]) -> list[dict]:
    """The new sentences that pass check() with the quote of the sentence they stand for, and more than it asks: no number from
    a nearby line or a formula, every code and signal name (CN5, CAN_H) in the quote, the question or the passage's headings, and at
    least one number or code of the quote, so that a sentence about nothing printed is no fact. Raises on a reply that does not read."""
    out, seen = [], set()
    for s in json.loads(raw)["sentences"]:
        n, text = s["n"], mvp_index.ws(s["text"])
        if type(n) is not int or not 1 <= n <= len(items) or n in seen or not text:
            continue
        seen.add(n)
        cl = {"text": text, "passage": items[n - 1]["passage"], "quote": items[n - 1]["quote"]}
        r = checked_twice(cl, chunks, question, route="fact")
        if isinstance(r, str) or "quote_extra" in cl or "computed" in cl:
            continue
        c, numbers = chunks[cl["passage"] - 1], num_tokens(cl["quote"])
        near = " ".join([cl["quote"], question, c.get("title") or "", c.get("section_title") or "", *(c.get("section_headings") or [])])
        if names_in(text) <= {m[0].lower() for m in IDENTIFIER_RX.finditer(near)} and (
                identifiers(text) & identifiers(cl["quote"]) or any(tok_in(t, numbers) for t in num_tokens(text))):
            out.append(cl | {"cite": list(r)})
    return out


def with_more(q: dict, out: dict, chunks: list[dict], ans: dict, more: list[dict]) -> dict:
    """`ans` with the sentences of said_again behind its own; `ans` itself when there are none, or when one of its own sentences
    would go (a newer edition's sentence takes the older one's place)."""
    if not more:
        return ans
    new = answer(q, out, chunks, more=more)
    key = lambda c: (c["passage"], c["quote"], c["cite"])  # noqa: E731
    now = [key(c) for c in new["claims"]]
    return new if len(now) > len(ans["claims"]) and all(key(c) in now for c in ans["claims"]) else ans


def answer(q: dict, out: dict | None, chunks: list[dict] | None, *, route: str = "fact", more: list[dict] = ()) -> dict:
    """more: checked sentences of said_again, printed behind the model's first ones; what the check took out stays in
    `dropped` and the reply still says so. S1 compares groups by checked sentences and calls with route='s1'. An output with status `cases` exists only under
    CASES_SCHEMA; its cases take the place of the claims in everything below. q["said"]: _checked's `said`; q["chat"]: our replies before the latest
    message, for `compared`. `completed` (DEXRAG_COMPLETE): each sentence the program added to -> the model's own."""
    lg, own = lang(q["question"]), q.get("said")
    if chunks is None:
        return {"status": "clarify", "reply": CLARIFY[lg], "claims": [], "dropped": []}
    try:
        o = json.loads(out["text"]) if out else None
        claims = o["claims"] if o and o["status"] == "answer" else []
        by_case = bool(o and o["status"] == "cases" and o["cases"])
        if by_case:
            claims, given = listed_cases(q["question"], o["cases"], lg)
    except (ValueError, KeyError, TypeError, AttributeError):
        o, claims, by_case = None, [], False
    kept, dropped, split = [], [], False
    for cl in claims:
        r = checked_twice(cl, chunks, q["question"], route=route, said=own)
        # not a case (A2): several_rows drops the model's sentence, and with it the condition; the case counts in `left`
        if route == "fact" and not by_case and r == "quote not in passage" and (rows := several_rows(cl, chunks, q["question"], own)):
            split = True
            kept += [x for x in rows if not any((x["passage"], x["quote"]) == (k["passage"], k["quote"]) for k in kept)]
            continue
        (dropped if isinstance(r, str) else kept).append(cl | {"reason": r} if isinstance(r, str) else cl | {"cite": list(r)})
    left = len(dropped)
    capped = route == "fact" and not by_case and len(claims) in (CLAIMS_ASKED, SCHEMA["properties"]["claims"]["maxItems"])
    if route == "fact" and not by_case and not split:
        listed = rest_of_list(q["question"], claims, kept, chunks, own)
        capped = capped and listed is kept  # else the program printed the list
        kept = listed
    kept = kept + [dict(c) for c in more if c["text"] not in {k["text"] for k in kept}]
    kept, superseded = filter_revisions(kept, lg)
    dropped.extend(superseded)
    if not kept:
        return {"status": "abstain", "reply": ABSTAIN[lg], "claims": [], "dropped": dropped, "parse_failed": out is not None and o is None}
    kind = "concise" if len(kept) == 1 else "detailed"  # PH-11: layout by claim count (the LLM label was 62-66 % right)
    complete, own_words = route == "fact" and not by_case and complete_on(), [cl["text"] for cl in kept]
    if complete:
        first = compared(o or {}, kept, q.get("chat"), lg)
        add_names(lg, kept, chunks)
        kept[0]["text"] = first + kept[0]["text"]
        for cl, text in zip(kept, own_words):
            if cl["text"] != text:
                cl["plain"] = text  # claim_notices
    body = render(lg, kept, kind)
    if route == "fact" and add_units(lg, kept, chunks, body):
        body = render(lg, kept, kind)
    completed = {cl["text"]: text for cl, text in zip(kept, own_words) if cl["text"] != text} if complete else {}
    reply = body + ("\n" + LEFT_OUT[lg] if left else "") + ("\n" + CAPPED[lg] if capped else "")  # cases_reply counts its own
    return {"status": "answer", "reply": reply, "claims": kept, "dropped": dropped,
            "answer_type": (o or {}).get("answer_type"), "layout": kind, **({"completed": completed} if completed else {}),
            **(cases_reply(q["question"], lg, kept, left, given, len(o["cases"]) >= CASES_MAX) if by_case else {})}


TAG_RX = re.compile(r"\[(中英版不一致|手冊不一致|手冊疑似錯誤|待確認|來源遮擋)[：:]([^\]]*)\]")
PAIR_RX = re.compile(r"^\s*(zh|en) p(\d+(?:, ?\d+)*) = (.+?)\s*[；;]\s*(zh|en) p(\d+(?:, ?\d+)*) = (.+?)\s*$")
NOTE = {"zh": {"手冊不一致": "注意：手冊此處前後記載不一致，尚待工程部確認。",
               "手冊疑似錯誤": "注意：此處數值手冊可能印錯（未經工程部確認），使用前請向工程部確認。",
               "待確認": "注意：此處內容尚待工程部確認。",
               "來源遮擋": "注意：原文此處部分內容被遮擋，無法確認完整內容。",
               "pair": "注意：中英文手冊此處記載不同，尚待工程部確認。中文版：{zh}；英文版：{en}。",
               "absent": "注意：中英文手冊此處記載不同（其中一個版本沒有列出），尚待工程部確認。",
               "newer_pair": "注意：中英文手冊此處記載不同，手冊沒有說明以哪一版為準。{nl}版：{new}；{ol}版：{old}。",
               "surviving_pair": "注意：{ol}版此處寫 {old}，與{nl}版不同；手冊沒有說明以哪一版為準。",
               "older": "注意：此手冊另有{nl}版，此處內容可能不同，請一併查看。",
               "ai": "注意：{}",
               "ai_inferred": "注意：{}；此處與同表其他列不一致，請由工程人員確認。",
               "adopt": "注意：{first}{key} 的{field}採用 {value}（{right}）；{wrong}。",
               "confirm": "注意：{}；此處與同表其他列不一致，寫入前請由工程人員確認。",
               "page_conflict": "注意：{key} 的{field}，{prints}。",
               "more": "注意：手冊中另有 {n} 項也印有不同的值，這裡未逐項列出，請看出處頁：{places}。"},
        "en": {"手冊不一致": "Note: the manual is inconsistent here; awaiting engineering confirmation.",
               "手冊疑似錯誤": "Note: this value may be a misprint in the manual (not confirmed); check with engineering before use.",
               "待確認": "Note: this point is awaiting engineering confirmation.",
               "來源遮擋": "Note: part of the source text is obscured here; it cannot be confirmed in full.",
               "pair": "Note: the Chinese and English manuals differ here; awaiting engineering confirmation. Chinese: {zh}. English: {en}.",
               "absent": "Note: the Chinese and English manuals differ here (one version does not list this); awaiting engineering confirmation.",
               "newer_pair": "Note: the Chinese and English manuals differ here, and the manuals do not say which one applies. {nl}: {new}. {ol}: {old}.",
               "surviving_pair": "Note: the {ol} edition gives {old} here, unlike the {nl} edition; the manuals do not say which one applies.",
               "older": "Note: this manual also has a {nl} edition, which may differ here; please check both.",
               "ai": "Note: {}",
               "ai_inferred": "Note: {}; this does not agree with the other rows of the table, so have an engineer confirm it.",
               "adopt": "Note: {first}for the {field} of {key}, {value} applies ({right}); {wrong}.",
               "confirm": "Note: {}; this does not agree with the other rows of the table, so have an engineer confirm it before writing.",
               "page_conflict": "Note: for the {field} of {key}, {prints}.",
               "more": "Note: {n} more items are printed with different values in the manuals and are not listed here; see the source pages: {places}."}}
CONFLICT_FIELD = {"設定範圍": "setting range", "預設值": "default", "工作溫度": "operating temperature", "電源電壓": "power supply voltage",
                  "電源電壓（K 型）": "power supply voltage (K model)", "數位輸出電流（依輸出種類與條件）": "digital output current (by output and condition)",
                  "報警碼位址（M2）": "alarm code address (M2)", "回生電阻": "regenerative resistor",
                  "轉向輸出（DIR-OUT）": "DIR-OUT output and the direction", "低電壓下限（DC BUS，K 型）": "DC BUS under-voltage limit (K model)",
                  "出廠預設調速來源": "factory default speed source", "馬達狀態 8 與 9 的意義": "meaning of motor states 8 and 9",
                  "電磁剎車輸出（STO 狀態）": "electromagnetic brake output in STO",
                  "直接輸入狀態位元（0008h，09-17 設為 3 時）": "direct input status bits (0008h, 09-17 set to 3)",
                  "暫存器 000Ch 內容（09-17 設為 2 時）": "content of 000Ch (09-17 set to 2)",
                  "暫存器 000Dh 內容（09-17 設為 2 時）": "content of 000Dh (09-17 set to 2)",
                  "0 號功能（XH1、XH3）": "function No. 0 (XH1, XH3)",
                  "簡易位置保持的參數編號": "parameter numbers of slight position keeping",
                  "類比調速的輸入端子（01-12、01-28 選項 0）": "analog speed input terminals (01-12, 01-28 option 0)",
                  "可用選項（01-12、01-28）": "options (01-12, 01-28)", "Duty 上下限的參數編號": "parameter numbers of the duty limits",
                  "靜止間隔 1.75 ms 的條件": "condition of the 1.75 ms silent interval", "Broadcast 間隔（Tb3）": "broadcasting interval (Tb3)",
                  "一次讀寫的寄存器數量": "number of registers in one read or write", "Multi-drive 轉速指令範圍": "Multi-drive speed command range",
                  "03-19 的名稱": "name of 03-19", "05-10 設定範圍": "setting range of 05-10",
                  "05-11 設定範圍": "setting range of 05-11", "傳送等待時間（Tb2）": "transmission waiting time (Tb2)",
                  "暫存器 0012h 內容": "content of register 0012h", "RS-485 通訊速度": "RS-485 baud rate", "04-09 的 RAM 位址": "RAM address of 04-09"}
TWO_VALUES_MAX = 3  # notices that give a second value, per reply; the rest are counted and named by page


class TwoValues(str):
    """A notice that gives a second value of an item; places: the other pages, (doc, page)."""
    places: tuple = ()

    @classmethod
    def at(cls, text: str, places) -> "TwoValues":
        out = cls(text)
        out.places = tuple(places)
        return out


# PM 2026-11-23 (pm_pending.md decision 4): wording for the R3 note (DEV regen resistor); en is claude_2's translation.
# Any other [依新版規格書 …] note body is shown as written.
SURVIVING_BEFORE = {  # the sentence of replies stored before 2026-12-21, printed in today's words
    "zh": "注意：較舊（{ol}版）此處寫 {old}，以較新（{nl}版）為準。",
    "en": "Note: the older ({ol}) edition gives {old} here; the newer ({nl}) edition applies."}
NEWER_SPEC = {"p2：5 Ω 以上、至少 60 W、依慣量而定": "回生電阻"}  # the note -> the page_conflicts.json entry with every page's value
WATT_RX = re.compile(r"(\d+(?:\.\d+)?)\s*(?:[~～-]\s*(\d+(?:\.\d+)?)\s*)?(?:W|w|瓦)(?![A-Za-z])")


# decision 25 (2026-11-02): the edition that answers a [中英版不一致] note. Since 2026-12-21 (coordinator) it only picks
# whose claim is kept; the notice gives both values and calls neither the one to use. Pairs decided in
# docs/production-hardening/revision-pairs.md; dev-com and ev-ss by the operator's file dates (2026-11-02);
# bvp-ss is one edition (files a minute apart): both versions stay listed
NEWER = {"bvp-com": "en", "dev-um": "en", "m1-um": "en", "dev-com": "en", "ev-ss": "zh"}
LANG = {"zh": {"zh": "中文", "en": "英文"}, "en": {"zh": "Chinese", "en": "English"}}


@functools.cache
def rulings() -> list[dict]:
    """COLLABORATION decision 26: GPT's reviewed values for annotated spots, checked by Codex (corpus_v3/ai_rulings.json)."""
    f = ROOT / "corpus_v3" / "ai_rulings.json"
    return json.loads(f.read_text("utf-8"))["rulings"] if f.exists() else []


@functools.cache
def page_conflicts() -> list[dict]:
    """Items one series' manuals print with different values in different places (corpus_v3/page_conflicts.json; format,
    check and how each was confirmed on the PDF pages: eval/fixround/conflicts.py)."""
    f = ROOT / "corpus_v3" / "page_conflicts.json"
    return json.loads(f.read_text("utf-8"))["conflicts"] if f.exists() else []


def same_print(value: str) -> str:
    """Two prints are one value when they differ only in spacing, letter case, bar width, the kind of tilde or a
    thousands comma. Nothing is converted."""
    text = re.sub(r"(?<=\d),(?=\d{3}(?!\d))", "", mvp_index.ws(value).casefold())
    return re.sub(r"\s", "", text.translate(str.maketrans("～：，（）［］", "~:,()[]")))


def is_parameter(entry: dict) -> bool:
    """An entry of page_conflicts() on a parameter number; the others name a series and a specification item."""
    return bool(re.fullmatch(r"\d\d-\d\d", entry["parameter"]))


def conflict_value(entry: dict, v: dict):
    """What makes two values of an entry one: what the notice shows when the entry says it, else the print for a
    parameter, the signed numbers for a specification item, whose wording differs between manuals (0℃ ~ 40℃, 0 ℃至+40 ℃)."""
    value = v.get("shown", v["value"])
    if isinstance(value, dict):
        return value["zh"]
    return same_print(value) if is_parameter(entry) else tuple(re.findall(r"(?<![\d.])-?\d+(?:\.\d+)?|\d[0-9a-f]*h", same_print(value)))


def printed(v: dict) -> str:
    """A value as the page prints it; a string "shown" is put together from the cells of its row."""
    return v["shown"] if isinstance(v.get("shown"), str) else v["value"]


def stands_in(entry: dict, v: dict, raw: str) -> bool:
    """A source line holds the value. An entry with `about` is found in the line as the page prints it too (a note may
    stand between two cells); without it, a value the corpus corrected is left to corrected_notes."""
    return any(same_print(v["value"]) in same_print(x) for x in (raw, *([retrieve.printed_reading(raw)] if "about" in entry else [])))


UNIT_RX = re.compile(r"[(\[（［][^)\]）］]*[)\]）］]")  # (1=0.1 s), [0.1%]: a unit all values share tells none of them
DEFAULT_RX = re.compile(r"預設|初始|出廠|default|initial|factory", re.I)


def default_by_name(entry: dict, v: dict, raw: str, said: str) -> bool:
    """The sentence gives the row's default by the name the row's own list prints for that code: 預設為 ALM-RST (8: ALM-RST)."""
    import lookup_v3
    import option_check
    if entry["field"] != "預設值" or not v["value"].isdigit() or not DEFAULT_RX.search(said):
        return False
    names = option_check._names(next((o for c in lookup_v3.cells(raw) if (o := option_check.options(c))), {}))
    return any(int(v["value"]) in codes for *_, codes in option_check._find(said.translate(option_check.SAME_WIDTH), names))


def conflict_notes(lg: str, claim: dict) -> list[str]:
    """One line for a claim that quotes a row a listed entry stands in and states that row's value (the entry's `about`
    is in the claim, or a number of the value, or the name of a default's code): the other places, in this manual or another one of the series, that print
    another value, each with that value as the file has it, a line break in the cell (<br>) shown as a space. An entry
    with `notice` has its own sentence; with `keep` it says which value to use, so the cap never leaves it out. A `unit`
    the program added (claim_notices) states the row's range entry too, when a place of it prints another unit or none."""
    import lookup_v3
    doc, a, b = claim["cite"]
    listed = [e for e in page_conflicts() if any(v.get("doc_id", e["doc_id"]) == doc for v in e["values"])]
    if not listed:
        return []
    q = mvp_index.ws(claim["quote"].replace("\\n", " "))
    rows = [(p, raw, {k for j, c in enumerate(lookup_v3.cells(raw)) if not j or lookup_v3.bare(c) for k in lookup_v3.keys(c)}
             if raw.startswith("|") else set())
            for p, norm, raw in src_lines(doc) if a <= p <= b and norm and (has(q, norm) or has(norm, q))]
    newer_spec = newer_spec_notes(lg, claim, q + " " + claim["text"])
    named = set(lookup_v3.keys(claim["text"])) & {e["parameter"] for e in listed}
    said_whole = []
    found: dict = {}  # (field, the other prints) -> the parameters they hold for
    for e in listed:
        if named and is_parameter(e) and e["parameter"] not in named:
            continue  # the claim names its parameters: the row's other ones are not asked about
        if "about" in e and not re.search(e["about"], claim["text"], re.I) or e["field"] == "回生電阻" and newer_spec:
            continue  # the item is not what the claim states, or the newer spec sheet's value is already given
        said = re.sub(lookup_v3.PARAM, " ", claim["text"])
        units = set.intersection(*({same_print(u) for u in UNIT_RX.findall(printed(v))} for v in e["values"]))
        other_unit = "unit" in claim and e["field"] == "設定範圍" and not all(says_unit(printed(v), claim["unit"]) for v in e["values"])
        own, by_place = set(), {}
        for v in e["values"]:
            d, val = v.get("doc_id", e["doc_id"]), conflict_value(e, v)
            by_place.setdefault((d, v["page"]), set()).add(val)
            number = "about" in e or other_unit or related(UNIT_RX.sub(lambda m: " " if same_print(m[0]) in units else m[0], printed(v)), said)
            if d == doc and any(p == v["page"] and (e["parameter"] in keys if is_parameter(e) else stands_in(e, v, raw))
                                and (number or default_by_name(e, v, raw, said)) for p, raw, keys in rows):
                own.add(val)
        if e["field"] == "預設值" and not DEFAULT_RX.search(said) and not any(len(n) > 1 for v in e["values"] for n in NUM_RX.findall(v["value"])):
            continue  # a lone digit in the sentence may be a setting, not the default
        if own and "notice" in e:
            places = [(v.get("doc_id", e["doc_id"]), v["page"]) for v in e["values"]]
            said_whole.append(e["notice"][lg] if e.get("keep") else TwoValues.at(e["notice"][lg], places))
            continue
        if own and "adopt" in e:
            said_whole.append(adopt_note(lg, e, claim["text"]))
            continue
        others: dict = {}  # one value -> (as first printed, {manual: its pages})
        for v in sorted(e["values"], key=lambda v: (v.get("doc_id", e["doc_id"]) != doc, v["page"])):
            d, val = v.get("doc_id", e["doc_id"]), conflict_value(e, v)
            if own and not own & by_place[d, v["page"]] and not v.get("quiet"):
                shown = v.get("shown", v["value"])
                shown = shown[lg] if isinstance(shown, dict) else re.sub(r"<br\s*/?>", " ", f"「{shown}」" if lg == "zh" else f'"{shown}"')
                pages = others.setdefault(val, (shown, {}))[1].setdefault(d, [])
                pages += [str(v["page"])] if str(v["page"]) not in pages else []
        if others:
            zh = lg == "zh"
            prints = []
            for value, docs in others.values():
                at = ("；" if zh else "; ").join(f"{titles()[d]}，第 {'、'.join(ps)} 頁" if zh else f"{titles()[d]}, p. {', '.join(ps)}"
                                               for d, ps in docs.items())
                prints.append(f"手冊另一處（{at}）{'寫為' if value[0] == '「' else '：'}{value}" if zh else f"another place in the manuals ({at}) gives {value}")
            places = tuple((d, int(p)) for _, docs in others.values() for d, ps in docs.items() for p in ps)
            found.setdefault((spaced(e["field"]) if zh else CONFLICT_FIELD[e["field"]], ("，" if zh else ", ").join(prints), places), []).append(e["parameter"])
    return said_whole + [TwoValues.at(NOTE[lg]["page_conflict"].format(key=("、" if lg == "zh" else ", ").join(sorted(ps)), field=field, prints=prints), places)
            for (field, prints, places), ps in found.items()]


def spaced(field: str) -> str:
    """A field name after 的: a space before a Latin letter or a digit."""
    return " " + field if field[0].isascii() else field


def pages_text(lg: str, values: list[dict]) -> str:
    """The manuals and pages of some values of an entry."""
    docs: dict = {}
    for d, p in sorted(dict.fromkeys((v["doc_id"], v["page"]) for v in values)):
        docs.setdefault(d, []).append(str(p))
    return ("；" if lg == "zh" else "; ").join(f"{titles()[d]}，第 {'、'.join(ps)} 頁" if lg == "zh" else f"{titles()[d]}, p. {', '.join(ps)}" for d, ps in docs.items())


def adopt_note(lg: str, e: dict, text: str = "") -> str:
    """The sentence of an entry whose `adopt` value is the one the company confirmed (operator 2026-12-21); the pages of the other
    value are named with what they print. A text that states that value is corrected first.
    Not a TwoValues: it says what to use, so the cap never leaves it out."""
    show = lambda v: v["shown"] if isinstance(v.get("shown"), dict) else {"zh": v["value"], "en": v["value"]}  # noqa: E731
    values = [{"doc_id": e["doc_id"]} | v for v in e["values"]]
    right, wrong = ([v for v in values if (show(v)["zh"] == e["adopt"]) is x] for x in (True, False))
    at = pages_text(lg, wrong)
    use, wrong_ = show(right[0])[lg], show(wrong[0])[lg]
    first = "" if not states(wrong_, use, text) else f"上面的 {wrong_} 請改用 {use}（公司確認）。" if lg == "zh" else f"use {use}, not the {wrong_} above (confirmed by the company). "
    return NOTE[lg]["adopt"].format(first=first, key=e["parameter"], field=spaced(e["field"]) if lg == "zh" else CONFLICT_FIELD[e["field"]], value=show(right[0])[lg], right=pages_text(lg, right),
                                    wrong=f"（{at}）印為 {show(wrong[0])[lg]}" if lg == "zh" else f"({at}) prints {show(wrong[0])[lg]}")


def value_tokens(text: str) -> set[str]:
    """The parameter numbers and addresses of a text, a printed range opened, and its other numbers."""
    import lookup_v3
    return {x.casefold() for x in [*lookup_v3.keys(text), *NUM_RX.findall(re.sub(lookup_v3.PARAM, " ", text).replace("No.", "No. "))]}


def states(value: str, other: str, text: str) -> bool:
    """The text states this value rather than the other one: a number only this one has (a lone digit only when it has
    nothing longer), or, when the other one holds all its numbers (4000h ~ 4003h, ~ 4004h), every number of it or its last address; without
    numbers a word only this one has, or the value as a whole. A remark in brackets, (16 bits), is not the value."""
    own, rest = (value_tokens(re.sub(r"\([^)]*\)", " ", x)) for x in (value, other))
    said = value_tokens(text)
    if own | rest:
        only = own - rest
        if only:
            return bool(({t for t in only if len(t) > 1} or only) & said)
        last = max((t for t in own if HEX_RX.fullmatch(t)), default="")  # the end of a range that lies in the other one
        return bool(own) and own <= said or last in said
    words = lambda x: {w.casefold() for w in re.findall(r"[A-Za-z]{2,}", x)}  # noqa: E731
    if words(value) != words(other):
        return bool((words(value) - words(other)) & words(text))
    return mvp_index.ws(value) in mvp_index.ws(text)


CORRECTED_RX = {"zh": re.compile("手冊此頁印的是「(?P<old>[^」]*)」(?:；(?P<why>.*)印的是「(?P<new>[^」]*)」)?"),
                "en": re.compile('this page prints "(?P<old>[^"]*)"(?:; (?P<why>.*) prints? "(?P<new>[^"]*)")?')}


def corrected_notes(lg: str, claim: dict, source_index: int | None = None) -> list[str]:
    """Operator 2026-12-21, only what is printed counts: a claim on a line whose value the corpus corrected ([原印 X，依 Y
    修正]) says what the page prints and which page prints the other value (the 原印 rows of ai_rulings.json; excerpt:
    the corrected value). A corrected value no page prints (DOCUMENT_INFERENCE_*) is not repeated: the printed one is
    given and an engineer asked for. The values of one row (number, EEP, RAM) share a sentence; for these and for a
    write address (`confirm`) that is the whole row. A note without a row corrects wording, not a value."""
    doc, a, b = claim["cite"]
    q = mvp_index.ws(claim["quote"].replace("\\n", " "))
    said = row_text(lg, claim["row"]) if claim.get("row") else claim.get("text", "")
    sl = src_lines(doc)
    lines = [sl[source_index]] if source_index is not None else [x for x in sl if a <= x[0] <= b and "[原印 " in x[2] and any(
        has(q, r) or has(r, q) for r in (x[1], mvp_index.ws(retrieve.printed_reading(x[2]))))]
    out = []
    for page, _, raw in lines:
        found = [(r, re.sub(r"（[^）]*）", "", retrieve.ORIG_RX.fullmatch(m[0])[1])) for m in re.finditer(r"\[原印 ([^\]]*)\]", raw)
                 if (r := ruling(doc, page, "原印", m[1], raw))]
        hit = [r for r, was in found if states(r["excerpt"], was, said) or states(was, r["excerpt"], said)]
        ask = lambda r: r["state"] != "VERIFIED_DOCUMENT_FACT" or r.get("confirm")  # noqa: E731
        if any(map(ask, hit)):
            hit = [r for r, _ in found]
        join = lambda xs: ("、" if lg == "zh" else ", ").join(f"「{x}」" if lg == "zh" else f'"{x}"' for x in xs)  # noqa: E731
        texts: dict = {}  # (template, the pages of the other value) -> (printed, other); a sentence of another form -> itself
        for r in hit:
            f = CORRECTED_RX[lg].fullmatch(text := r[lg].rstrip("。. "))
            key = "confirm" if r.get("confirm") else "ai_inferred" if ask(r) else "ai"
            pairs = texts.setdefault((key, f["why"] if f else text), [])
            if f and (f["old"], f["new"]) not in pairs:
                pairs.append((f["old"], f["new"]))
        for (key, why), pairs in texts.items():
            text = why
            if pairs:
                old, new = zip(*pairs)
                text = f"手冊此頁印的是{join(old)}" if lg == "zh" else f"this page prints {join(old)}"
                if why:
                    text += f"；{why}印的是{join(new)}" if lg == "zh" else f"; {why} prints {join(new)}"
                else:
                    if any(states(r["excerpt"], was, said) for r, was in found if ask(r)):
                        text += "，回答寫的不是此頁印的值" if lg == "zh" else ", which is not the value in the answer"
                    text += "".join(("；" if lg == "zh" else "; ") + r["also"][lg] for r in hit if "also" in r)
            n = NOTE[lg][key].format(text)
            out += [TwoValues.at(n, ()) if key == "ai" else n] if n not in out else []
    return out


def ruling(doc: str, page: int, kind: str, note: str, line: str) -> dict | None:
    """The ruling for one annotation: same doc, page, kind and note text ("多份" rows match any doc and page); when the
    same note sits on several rows of a page with different rulings, the one whose excerpt is on this line."""
    c = [r for r in rulings() if r["kind"] == kind and r["note"] == note.strip()
         and (r["doc"] == "多份" or r["doc"] == doc and r["page"] == page)]
    if len({r["zh"] for r in c}) > 1:
        c = [r for r in c if r["excerpt"] and r["excerpt"] in mvp_index.ws(line)]
    return c[0] if c and len({r["zh"] for r in c}) == 1 else None


def no_conflict(doc: str, page: int, m: re.Match, line: str) -> bool:
    """A [中英版不一致] note that gets no notice: the page check of 2026-12-21 found no second value of one item (another
    example, a merged cell), or page_conflicts.json says it."""
    r = ruling(doc, page, m[1], m[2], line)
    return bool(r) and r["state"] == "NOT_A_CONFLICT"


@functools.cache
def titles() -> dict[str, str]:
    return {c["doc_id"]: c["title"] for c in retrieve.load_chunks()}


@functools.cache
def src_lines(doc: str) -> list[tuple[int, str, str]]:
    """(page, normalized, raw) per source line; ws() drops the annotations, so tags are read from the raw line."""
    out, page = [], 0
    for x in (ROOT / "corpus_v3" / "src" / f"{doc}.md").read_text("utf-8").splitlines():
        if m := re.match(r"<!-- page (\d+) -->", x.strip()):
            page = int(m[1])
        out.append((page, mvp_index.ws(x), x))
    return out


def where(lg: str, doc: str, a: int, b: int) -> str:
    span = str(a) if a == b else f"{a}–{b}"
    return f"{titles()[doc]}，第 {span} 頁" if lg == "zh" else f"{titles()[doc]}，p. {span}"  # same text as the judged dev replies


def side(lg: str, doc: str, lang_: str, pages: str, value: str) -> str:
    """The value, with the first of its pages where the doc of that language holds it (the text, or all its numbers)."""
    d = re.sub(r"-(en|zh)$", f"-{lang_}", doc)
    if d == doc and not doc.endswith(f"-{lang_}") or d not in titles():
        return value  # no doc of that language: no page to cite
    nums = {n for n in NUM_RX.findall(value) if len(n) > 1}  # lone digits are on every page: only the text proves those
    ids, literal_tokens = identifiers(value), set(NUM_RX.findall(value))
    for page in map(int, re.findall(r"\d+", pages)):
        text = pages_of(d).get(page, "")
        if text and (mvp_index.ws(value) in text or (nums and nums <= set(NUM_RX.findall(text)))
                     or ids and ids <= identifiers(text) and literal_tokens <= set(NUM_RX.findall(text))):
            return f"{value}（{where(lg, d, page, page)}）"
    return value


def other_pages(doc: str, lang_: str, pages: str) -> list[tuple[str, int]]:
    """The pages a bilingual note names in the edition of that language."""
    d = re.sub(r"-(en|zh)$", f"-{lang_}", doc)
    return [(d, int(p)) for p in re.findall(r"\d+", pages)] if d in titles() else []


ABSENT_RX = re.compile(r"not (listed|stated|shown|given|printed)|missing|omitted|absent|未列|未寫|未標|沒有|無此", re.I)


def related(value: str, text: str) -> bool:
    """The annotation value concerns this claim: its text is in the claim, or they share a number (one of more than one
    digit when the value has any, so a lone 0 or 1 does not tie them)."""
    nums = set(NUM_RX.findall(value))
    nums = {n for n in nums if len(n) > 1} or nums
    return mvp_index.ws(value) in text or bool(nums & set(NUM_RX.findall(text)))


def newer_flagged(doc: str, newer: str, pages: str, tag: str) -> bool:
    """The newer side's own row carries a suspected-misprint or to-confirm note (decision 25.3: those stay out of the
    newer-wins rule), found by the same bilingual note on the newer doc's pages."""
    d = re.sub(r"-(en|zh)$", f"-{newer}", doc)
    ps = set(map(int, re.findall(r"\d+", pages)))
    return any(tag in raw and re.search(r"\[(手冊疑似錯誤|待確認)", raw) for p, _, raw in src_lines(d) if p in ps)


def notes(lg: str, claim: dict, pair_keys: dict | None = None, *, source_index: int | None = None) -> list[str]:
    """Notices for the annotations on the source line that holds the claim's quote and that concern what the claim states
    (adviser review 2026-11-02: a row's note may be about another column). A quote that copies the annotation gets the
    notice too: the page shows a quote without our remarks.
    Decision 25 notice templates follow the question's lg; values stay as printed (PM 2026-11-07).
    """
    q = mvp_index.ws(claim["quote"].replace("\\n", " "))
    doc = claim["cite"][0]
    if source_index is None:
        page, line, lines = annotation_line(claim)
    else:
        page, _, line = src_lines(doc)[source_index]
        lines = [line]
    stated = row_text(lg, claim["row"]) if claim.get("row") else claim.get("text", "")
    said = q + " " + stated
    own = (re.search(r"-(en|zh)$", doc) or [None, None])[1]
    newer = NEWER.get(re.sub(r"-(en|zh)$", "", doc))
    older_side = bool(newer) and own is not None and own != newer
    pair_seen = any(m[1] == "中英版不一致" and not any(no_conflict(doc, p, m, x) for p in ([page] if page else range(claim["cite"][1], claim["cite"][2] + 1)))
                    for x in lines for m in TAG_RX.finditer(x))
    out = []
    for m in TAG_RX.finditer(line):
        p = PAIR_RX.match(m.group(2)) if m.group(1) == "中英版不一致" else None
        if m[1] == "中英版不一致" and no_conflict(doc, page, m, line):
            continue
        if p:
            v = {p[1]: (p[2], p[3]), p[4]: (p[5], p[6])}
            if v.keys() == {"zh", "en"}:
                if source_index is None and not any(related(v[k][1], said) or len(q) >= 8 and q in mvp_index.ws(v[k][1])  # the note quotes the quote
                           for k in ([own] if own else v) if not ABSENT_RX.search(v[k][1])):
                    continue
                if newer and own == newer:  # decision 25: the newer one applies; operator 2026-12-21: the older value is given too
                    old_ = "en" if newer == "zh" else "zh"
                    if not re.search(ABSENT_RX.pattern + r"|^\s*(?:none|no|only|NA)\b|^[-/ ]+$", v[old_][1], re.I) and states(v[own][1], v[old_][1], stated):
                        out.append(TwoValues.at(NOTE[lg]["surviving_pair"].format(nl=LANG[lg][newer], ol=LANG[lg][old_], old=side(lg, doc, old_, *v[old_])),
                                                other_pages(doc, old_, v[old_][0])))
                        if pair_keys is not None:
                            pair_keys[out[-1]] = revision_notice_key(doc, v[old_][1])
                    continue
                if any(ABSENT_RX.search(x[1]) for x in v.values()):
                    out.append(NOTE[lg]["absent"])  # one version does not list it: no value or page to cite for that side
                elif newer and not newer_flagged(doc, newer, v[newer][0], m.group(0)):  # decision 25: newer one applies
                    old_ = "en" if newer == "zh" else "zh"
                    notice = TwoValues.at(NOTE[lg]["newer_pair"].format(nl=LANG[lg][newer], ol=LANG[lg][old_],
                                                                       new=side(lg, doc, newer, *v[newer]), old=side(lg, doc, old_, *v[old_])),
                                          other_pages(doc, newer, v[newer][0]))
                    out.append(notice)
                    if pair_keys is not None:
                        pair_keys[notice] = revision_notice_key(doc, v[old_][1])
                else:
                    out.append(NOTE[lg]["pair"].format(**{k: side(lg, doc, k, *v[k]) for k in v}))
                continue
            if source_index is not None or not NUM_RX.findall(m.group(2)) or related(m.group(2), said):
                out.append(NOTE[lg]["手冊不一致"])
        elif source_index is not None or not NUM_RX.findall(m.group(2)) or related(m.group(2), said) or on_quote(line, m.start(), q):
            r = ruling(doc, page, m.group(1), m.group(2), line)
            if r and r["state"] == "NOT_A_CONFLICT":  # page_conflicts.json says it
                continue
            out.append(NOTE[lg]["ai" if r and r["state"] == "VERIFIED_DOCUMENT_FACT" else "ai_inferred"].format(r[lg].rstrip("。. ")) if r else
                       NOTE[lg]["手冊不一致" if m.group(1) == "中英版不一致" else m.group(1)])
    out.extend(newer_spec_notes(lg, claim, said))
    out.extend(corrected_notes(lg, claim, source_index))
    if older_side and pair_seen and not any(n.startswith(NOTE[lg]["newer_pair"][:12]) or n == NOTE[lg]["absent"] for n in out):
        out.append(NOTE[lg]["older"].format(nl=LANG[lg][newer]))  # rag-reviewer PH-2: the older side is never silent
    return out


def annotation_line(claim: dict) -> tuple[int, str, list[str]]:
    """Read annotations from the cited corpus row, even if copied into the quote."""
    q = mvp_index.ws(claim["quote"].replace("\\n", " "))
    doc, a, b = claim["cite"]
    found = [(p, raw) for p, norm, raw in src_lines(doc) if a <= p <= b and has(q, norm)]
    lines = [raw for _, raw in found]
    tags = {tuple(m.group(0) for m in TAG_RX.finditer(x)) for x in lines}
    page, line = found[0] if len(tags) == 1 else (0, "")
    return page, line, lines


def newer_spec_notes(lg: str, claim: dict, said: str) -> list[str]:
    """PM 2026-11-23: a [依新版規格書 …] ruling note keeps the printed wattage in the text (R3); a claim that states
    that printed value gets the values of all pages as a notice (coordinator 2026-12-21: no page is called newer). The printed value is the wattage (or range)
    right before the note, or the last one on the line above when the note stands alone (a figure block); the quote
    holds that line or that wattage. Numbers the note itself gives (60 W) are current and get no notice."""
    q = mvp_index.ws(claim["quote"].replace("\\n", " "))
    doc, a, b = claim["cite"]
    rows = [r for r in src_lines(doc) if a <= r[0] <= b]
    said_nums = set(re.findall(r"\d+(?:\.\d+)?", said))
    out = []
    for i, (_, norm, raw) in enumerate(rows):
        alone = retrieve.NEWER_RX.fullmatch(raw.strip())
        if alone:
            prev = next((r for r in reversed(rows[:i]) if r[2].strip()), None)
            if prev is None:
                continue
            norm, cands = prev[1], [(prev[2], alone)]
        else:
            cands = [(raw[:m.start()], m) for m in retrieve.NEWER_RX.finditer(raw)]
        for before, m in cands:
            body = m[1].removeprefix("依新版規格書 ").strip()
            watts = list(WATT_RX.finditer(retrieve.NOTE_RX.sub("", before)))
            if not watts or not q or not (has(q, norm) or has(mvp_index.ws(watts[-1][0]), q)):
                continue
            printed = {n for n in watts[-1].groups() if n} - set(re.findall(r"\d+(?:\.\d+)?", body))
            if printed & said_nums and re.search(r"\d\s*(?:W|w|瓦)", said):
                text = next(e["notice"][lg] for e in page_conflicts() if e["field"] == NEWER_SPEC[body])
                if text not in out:
                    out.append(text)
    return out


def revision_pairs(claim: dict) -> list[dict]:
    """Annotated older-side PH-2 newer_pair cases qualify, even when that older row is flagged."""
    doc = claim["cite"][0]
    pair = re.sub(r"-(en|zh)$", "", doc)
    newer = NEWER.get(pair)
    if not newer or doc != pair + ("-zh" if newer == "en" else "-en"):
        return []
    page, line, _ = annotation_line(claim)
    q = mvp_index.ws(claim["quote"])
    older = "zh" if newer == "en" else "en"
    out = []
    for m in TAG_RX.finditer(line):
        p = PAIR_RX.match(m[2]) if m[1] == "中英版不一致" else None
        if not p:
            continue
        v = {p[1]: (p[2], p[3]), p[4]: (p[5], p[6])}
        if (v.keys() != {"zh", "en"} or any(ABSENT_RX.search(x[1]) for x in v.values())
                or newer_flagged(doc, newer, v[newer][0], m[0])
                or ruling(doc, page, m[1], m[2], line)):
            continue
        if not (related(v[older][1], q + " " + claim["text"])
                or len(q) >= 8 and q in mvp_index.ws(v[older][1])):
            continue
        out.append({"doc": pair + "-" + newer, "new": v[newer][1], "old": v[older][1],
                    "nl": newer, "ol": older})
    return out


def revision_notice_key(doc: str, old: str) -> tuple[str, tuple[str, ...]]:
    """Pair and older value, ignoring prose qualifiers and parenthetical calculations."""
    value = re.sub(r"\([^()]*\)|（[^（）]*）", "", old)
    if not num_tokens(value):
        value = old  # Parentheses can enclose the value itself, rather than a calculation.
    numbers = tuple(sorted(num_tokens(value)))
    signs = tuple(re.findall(r"(?<![\w.])[-−]\s*(\d+(?:\.\d+)?)", value))
    value_key = numbers + tuple("-" + n for n in signs) if numbers else (mvp_index.ws(value).casefold(),)
    return re.sub(r"-(en|zh)$", "", doc), value_key


def filter_revisions(kept: list[dict], lg: str) -> tuple[list[dict], list[dict]]:
    removed = set()
    for i, cl in enumerate(kept):
        for pair in revision_pairs(cl):
            winners = [j for j, other in enumerate(kept) if other["cite"][0] == pair["doc"]
                       and related(pair["new"], other["text"])]
            if not winners:
                continue
            removed.add(i)
            notice = NOTE[lg]["surviving_pair"].format(nl=LANG[lg][pair["nl"]], ol=LANG[lg][pair["ol"]], old=pair["old"])
            for j in winners:
                notices = kept[j].setdefault("revision_notices", [])
                entry = {"text": notice, "doc": pair["doc"], "old": pair["old"], "cite": cl["cite"]}
                if entry not in notices:
                    notices.append(entry)
    return ([cl for i, cl in enumerate(kept) if i not in removed],
            [cl | {"reason": "superseded by kept winning-revision claim"} for i, cl in enumerate(kept) if i in removed])


def on_quote(line: str, at: int, q: str) -> bool:
    """The note at `at` sits inside or right after the quoted text (it annotates the quoted cell itself, e.g. a
    misprinted address), so it applies even when its numbers are not the claim's."""
    full, pre = mvp_index.ws(line), len(mvp_index.ws(line[:at]))
    i = full.find(q)
    return i >= 0 and i < pre <= i + len(q)


def claim_notices(lg: str, cl: dict) -> list[tuple]:
    """(de-duplication key, text) of every notice for one claim: its decision 25 notes and its revision notices.
    A reply prints each key once (Notices)."""
    if added := UNIT_ADDED.search(cl.get("text") or ""):  # add_units; read here, as a claim printed again has only its text
        cl = cl | {"text": UNIT_ADDED.sub("", cl["text"]), "unit": added[1] or added[2]}
    if "plain" in cl:  # DEXRAG_COMPLETE: what the program added states no value of the row
        cl = cl | {"text": cl["plain"]}
    pair_keys = {}
    if row := cl.get("row"):
        # A split row can have annotations on either page. Read each exact
        # source line, even if the narrow quote also occurs in another table.
        notices = []
        for i in row["lines"]:
            notices.extend(notes(lg, cl, pair_keys, source_index=i))
        for note in row.get("table_notes", []):
            key = ("table_note", row["doc"], row["table"], note)
            pair_keys[note] = key
            notices.append(note)
    else:
        notices = notes(lg, cl, pair_keys)
    notices += conflict_notes(lg, cl)
    for entry in cl.get("revision_notices", []):
        if isinstance(entry, str):  # Historical stored replies used plain strings.
            for template in (NOTE[lg]["surviving_pair"], SURVIVING_BEFORE[lg]):
                pattern = re.escape(template)
                for field in ("nl", "ol", "old"):
                    pattern = pattern.replace(re.escape("{" + field + "}"), "(?P<" + field + ">.+?)")
                if match := re.fullmatch(pattern, entry):
                    entry = TwoValues.at(NOTE[lg]["surviving_pair"].format(**match.groupdict()), ())
                    pair_keys[entry] = revision_notice_key(cl["cite"][0], match["old"])
                    break
            notices.append(entry)
        else:
            d, a, _ = entry.get("cite") or cl["cite"]  # stored replies before 2026-12-21 have no older page
            notices.append(TwoValues.at(entry["text"], [(d, a)]))
            pair_keys[entry["text"]] = revision_notice_key(entry["doc"], entry["old"])
    return [(pair_keys.get(n, n), n) for n in notices]


class Notices:
    """The notices of one reply: each printed once, and at most TWO_VALUES_MAX of those that give a second value; the
    others are never dropped without a word: last() counts them and names their pages."""

    def __init__(self, lg: str):
        self.lg, self.seen, self.shown, self.left, self.places = lg, set(), 0, 0, {}

    def of(self, cl: dict) -> list[tuple]:
        out = []
        for key, n in claim_notices(self.lg, cl):
            if key in self.seen:
                continue
            self.seen.add(key)
            if isinstance(n, TwoValues):
                if self.shown == TWO_VALUES_MAX:
                    self.left += 1
                    self.places |= dict.fromkeys([where(self.lg, *cl["cite"]), *(where(self.lg, d, p, p) for d, p in n.places)])
                    continue
                self.shown += 1
            out.append((key, n))
        return out

    def last(self) -> list[str]:
        return [NOTE[self.lg]["more"].format(n=self.left, places=("；" if self.lg == "zh" else "; ").join(self.places))] if self.left else []


def render(lg: str, kept: list[dict], kind: str = "detailed", notices: Notices | None = None) -> str:
    """Every claim with its page and the notices for the annotations of its row (each once). PH-10 layout only:
    concise puts the claims in one paragraph and the notices under it; detailed numbers the claims, one per line,
    each followed by its notices. The claims and notices are the same either way. A caller that adds more claims passes
    its own `notices` and prints their last()."""
    said = notices or Notices(lg)
    if any(cl.get("row") for cl in kept):
        return "\n".join([render_rows(lg, kept, kind, said)] + ([] if notices else said.last()))
    body, extra = [], []
    for i, cl in enumerate(kept, 1):
        line = f"{cl['text']}（{where(lg, *cl['cite'])}）"
        body.append(line if kind == "concise" or len(kept) == 1 else f"{i}. {line}")
        for _, n in said.of(cl):
            (extra if kind == "concise" else body).append(n)
    return "\n".join([("" if lg == "zh" else " ").join(body) if kind == "concise" else "\n".join(body)] + extra + ([] if notices else said.last()))


# W1 (docs/briefs/2026-12-15/fable-gate3-pivot.md 三, 五): a claim whose quote is one data row of one table with a
# matching header is shown as that row, printed by code from the manual (title, the series it applies to, 欄名=值,
# the notes under the table, in-row marker cells verbatim on their own line); the model's sentence is not shown and the
# number check does not run on it. Anything else takes the path before W1. Off unless DEXRAG_ROWPRINT=1.
def rowprint_on() -> bool:
    """Read at call time, as s1_on()."""
    return os.environ.get("DEXRAG_ROWPRINT", "0") == "1"


ROW_MARKERS = (("reserved", re.compile(r"reserved|保留|預留", re.I)),
               ("unsupported", re.compile(r"not\s+supported|unsupported|不支援", re.I)),
               ("na", re.compile(r"not\s+applicable|不適用|(?<![A-Za-z])N/A(?![A-Za-z])", re.I)))


def row_cell(cell: str) -> str:
    """A cell as printed: corpus notes dropped (claim_notices reads them from the source line), <br> and runs of
    spaces read as one space, \\| as |."""
    return " ".join(retrieve.NOTE_RX.sub("", cell).replace("<br>", " ").replace(r"\|", "|").split())


def row_markers(cells: list[str]) -> list[tuple[str, str]]:
    """(kind, cell) of each cell holding a reserved / not supported / not applicable marker, the cell verbatim."""
    return [(kind, c) for c in cells if (kind := next((k for k, rx in ROW_MARKERS if rx.search(c)), None))]


CIRCLED = re.compile(r"[\u2460-\u2473\u24f5-\u24fe\u2776-\u277f]")  # ① … ⑳ and their other circled forms


@functools.cache
def row_tables(doc: str) -> dict[int, dict]:
    """Table identity (table_rows) -> {title, header, names, problem, notes}. title: the last heading above the table's
    first row (its section number once, shown_section); header: the cells of its first header row; names: the header
    with a repeated name numbered; problem: why its rows cannot be printed as 欄名=值 ('' when they can): no header
    row, an empty column name past the first column (a first column with no name is the row label, printed alone), or
    a Bit / Upper / Lower sub-header row inside the table; notes: the note lines right under the table
    (lookup_v3.NOTE_LINE). For C (row_at(c=True)): head_line, the header line's source index; kind, "header", or
    "headerless" (no header line, or one whose cells are all empty: the model-code tables '|   |   |   |'), or "misread"
    (its "header" is the first data row: first cell a circled number as the rows under it, '| ① | 產品別 | … |')."""
    import lookup_v3
    sl, out = src_lines(doc), {}
    for i, page, t, is_head, _ in table_rows(doc):
        e = out.setdefault(t, {"first": i, "last": i, "header": None, "rows": []})
        e["last"] = i
        if is_head and e["header"] is None:
            e["header"] = [row_cell(c) for c in lookup_v3.cells(sl[i][2])]
            e["head_line"] = i
        elif not is_head:
            e["rows"].append(i)
    for t, e in out.items():
        e["title"] = shown_section(next((mvp_index.ws(raw.lstrip("#")) for _, _, raw in reversed(sl[:e["first"]])
                                         if raw.startswith("#")), ""))
        head = e["header"]
        e["names"] = lookup_v3.numbered(head) if head else None  # Data (1) … Data (8), as block() shows them (DA-07)
        e["kind"] = ("headerless" if not head or not any(head) else
                     "misread" if CIRCLED.fullmatch(head[0]) and e["rows"]
                     and all(CIRCLED.fullmatch(row_cell(lookup_v3.cells(sl[i][2])[0] if lookup_v3.cells(sl[i][2]) else ""))
                             for i in e["rows"]) else "header")
        if head is None:
            e["problem"] = "no header row"
        elif not all(head[1:]):
            e["problem"] = "empty column name"
        elif any(_subheader({"row": lookup_v3.cells(sl[i][2])}) for i in e["rows"]):
            e["problem"] = "sub-header row"
        else:
            e["problem"] = ""
        j, notes = e["last"] + 1, []
        while j < len(sl) and (not sl[j][2].strip() or re.fullmatch(r"<!-- page \d+ -->", sl[j][2].strip())):
            j += 1
        while j < len(sl) and sl[j][2].strip() and lookup_v3.NOTE_LINE.match(sl[j][2].strip()):
            notes.append(sl[j][2])
            j += 1
        e["notes"] = notes
    return out


def _bounded(q: str, text: str) -> bool:
    """q in text as whole tokens: '5 6 0 1' is not in '15 6 0 10'. Spaces next to a Chinese character are dropped on
    both sides first, as has()."""
    rx = lambda s: re.compile(r"(?<![0-9A-Za-z])" + re.escape(s) + r"(?![0-9A-Za-z])")
    return bool(rx(q).search(text) or rx(CJK_SPACE.sub("", q)).search(CJK_SPACE.sub("", text)))


def passage_row(c: dict, quote: str) -> tuple[dict | None, str]:
    """Bind the already validated, normalized quote to its unique passage line.
    Resolve that complete pipe row to source metadata, never search pages for
    another occurrence of the quote. Keep cell boundaries in the identity."""
    # with_printed repeats unchanged lines. Compare raw hits before cell normalization.
    hits = list(dict.fromkeys(line for line in c["text"].splitlines() if has(quote, mvp_index.ws(line))))
    if len(hits) != 1:
        return None, "quote on several lines" if hits else "quote not on one line"
    if not (hits[0].strip().startswith("|") and hits[0].strip().endswith("|")):
        return None, "not a table row"

    import lookup_v3

    def identity(line):
        return tuple(mvp_index.ws(cell) for cell in lookup_v3.cells(line))

    target = identity(hits[0])
    doc = c["doc_id"]
    indices = [i for i, (page, _, raw) in enumerate(src_lines(doc))
               if c["pages"][0] <= page <= c["pages"][-1] and raw.strip().startswith("|")
               and identity(raw) == target]
    if len(indices) != 1:
        return None, "source row ambiguous" if indices else "source row missing"
    return row_at(doc, indices[0])


def table_row(doc: str, a: int, b: int, quote: str) -> tuple[dict | None, str]:
    """Corpus inspection only. A page lookup cannot authorize bypassing check()."""
    q = mvp_index.ws(retrieve.opened(quote).replace("\\n", " "))
    if not q:
        return None, "empty quote"
    hits = [i for i, (p, norm, _) in enumerate(src_lines(doc)) if a <= p <= b and norm and _bounded(q, norm)]
    if len(hits) != 1:
        return None, "quote not on one line" if not hits else "quote on several lines"
    return row_at(doc, hits[0])


NOTE_LABEL = re.compile(r"^(?:notes?\b|備?註)\s*[:：]?\s*", re.I)
FOOTNOTE = re.compile(r"(?:\*+|※+)\d*|\(\d+\)")


def row_at(doc: str, i: int, c: bool = False, pieces: tuple[int, ...] | None = None) -> tuple[dict | None, str]:
    """Source line i printed as a row, or (None, why not): it must be a data row of a table without a row_tables
    problem, with as many cells as the header and a non-empty first cell. A row the PDF splits across a page break
    (split_row) is printed whole: both pieces, cell by cell (lookup_v3._cell, as the Lookup rows join them).
    c (C row numbers, _text_rows / row_fact): a table without a header row or with its first data row read as the
    header (row_tables kind) prints its rows as cells without names; pieces: the source lines a passage shows joined
    into one row (a row continued on the next page under a repeated header), in order, instead of split_row's guess."""
    import lookup_v3
    import scope
    tabs = row_tables(doc)
    rows = [r for r in table_rows(doc) if not r[3] or c and tabs[r[2]]["kind"] == "misread" and r[0] == tabs[r[2]]["head_line"]]
    k = next((n for n, r in enumerate(rows) if r[0] == i), None)
    if k is None:
        return None, "header row" if any(r[0] == i for r in table_rows(doc)) else "not a table row"
    tab = tabs[rows[k][2]]
    named = not (c and tab["kind"] != "header")
    if tab["problem"] and named:
        return None, tab["problem"]
    if tab["problem"] == "sub-header row":
        return None, tab["problem"]
    sl = src_lines(doc)
    if pieces and len(pieces) > 1:
        by_line = {r[0]: r for r in rows}
        if pieces[0] != i or any(x not in by_line for x in pieces):
            return None, "not a table row"
        if len({by_line[x][2] for x in pieces}) != 1:
            return None, "row split across tables"
        pieces = [by_line[x] for x in pieces]
        pa, pb = pieces[0][1], pieces[-1][1]
    else:
        pa, pb = split_row(doc, rows[k][1], sl[i][1])
        pieces = [rows[k]]
        if pa != pb:  # the other piece is the data row next to this one, on the other page, in the same table
            other = rows[k + 1] if rows[k][1] == pa else rows[k - 1]
            if other[2] != rows[k][2]:
                return None, "row split across tables"
            pieces = sorted([rows[k], other])
    parts = [[row_cell(x) for x in lookup_v3.cells(sl[r[0]][2])] for r in pieces]
    width = len(tab["header"]) if tab["header"] is not None else len(parts[0])
    if any(len(p) != width for p in parts):
        return None, "cells differ from header"
    cells = [row_cell(functools.reduce(lookup_v3._cell, col)) for col in zip(*parts)]
    if not cells[0]:
        return None, "empty key cell"
    applies = scope.label({"chunk_id": "L", "doc_id": doc, "pages": [pa, pa], "section_title": tab["title"]},
                          chapter=True)
    markers = {m.group() for cell in cells for m in FOOTNOTE.finditer(cell)}
    attached, general = [], []
    for note in tab["notes"]:
        body = NOTE_LABEL.sub("", note.lstrip())
        if not body:
            continue
        marker = FOOTNOTE.match(body)
        if not marker:
            general.append(note)
        elif marker.group() in markers:
            attached.append(note)
    return {"doc": doc, "line": pieces[0][0], "lines": [r[0] for r in pieces], "page": pa, "pages": [pa, pb],
            "title": tab["title"], "applies": applies,
            "pairs": [[h, v] for h, v in zip(tab["names"] if named else [""] * len(cells), cells) if v], "notes": attached,
            "table": rows[k][2], "table_notes": general, "key": cells[0],
            "markers": [[k, c] for k, c in row_markers(cells)]}, ""


# C row numbers (docs/briefs/2026-12-16/C-rownumber-spec.md): on the fact route the model reads a tag after every
# table data row row_at can print ([R1], [R2], ... numbered over the whole request, so a row shown in two passages has
# one tag and no tag names two rows) and states a table fact as {passage, row, key, columns}. Code accepts it only when
# the tag is one its passage shows and the key is that row's first cell (columns are recorded, never checked: PM
# 2026-12-16 round 3), then prints that row as W1 does; no
# sentence of the model's is kept for it and no other row is ever guessed. Off unless DEXRAG_ROWNUM=1.
def rownum_on() -> bool:
    """Read at call time, as s1_on()."""
    return os.environ.get("DEXRAG_ROWNUM", "0") == "1"


ROW_TAG_RX = re.compile(r"\s*\[R\d+\]")
ROW_TAG_START = re.compile(r"^\[R\d+\] ")


@functools.cache
def _pipe_lines(doc: str) -> dict[tuple, list[int]]:
    """Cell identity (as passage_row compares them) -> the source lines of doc printing those cells."""
    import lookup_v3
    out = collections.defaultdict(list)
    for i, (_, _, raw) in enumerate(src_lines(doc)):
        if raw.strip().startswith("|"):
            out[tuple(mvp_index.ws(cell) for cell in lookup_v3.cells(raw))].append(i)
    return out


@functools.cache
def _fig_lines(doc: str) -> frozenset[int]:
    """Source lines inside a <!-- fig --> … <!-- /fig --> block: a figure's transcription may repeat a table printed in
    the text (OMJ1E p5), under the wrong heading; C binds a line printed in both to the text's row."""
    out, inside = set(), False
    for i, (_, _, raw) in enumerate(src_lines(doc)):
        s = raw.strip()
        if s.startswith("<!-- fig"):
            inside = True
        elif s.startswith("<!-- /fig"):
            inside = False
        elif inside:
            out.add(i)
    return frozenset(out)


def _identity(line: str) -> tuple[str, ...]:
    import lookup_v3
    return tuple(mvp_index.ws(cell) for cell in lookup_v3.cells(line))


def _line_rows(c: dict) -> tuple[tuple[int, ...] | None, ...]:
    """Per line of the passage text: the source lines of the printable data row it is (row_at(c=True)'s "lines"),
    else None. See _text_rows."""
    return _text_rows(c["doc_id"], c["pages"][0], c["pages"][-1], c["text"])


@functools.lru_cache(maxsize=4096)
def _text_rows(doc: str, a: int, b: int, text: str) -> tuple[tuple[int, ...] | None, ...]:
    """_line_rows by value. A passage table line is bound to source lines within the passage's pages by its cells (as
    passage_row binds a quote's line, B1), the text's copy before a figure's (_fig_lines); when its cells are on several source
    lines, by position: the candidate whose neighbouring source lines match the passage's neighbouring lines furthest
    (one candidate only, else no tag); when on none, as a row the passage shows joined from a row continued on the next
    page (pieces with the same key cell on consecutive pages whose cells join, lookup_v3._cell, to the line's). The
    bound row must print (row_at(c=True)); a line bound to no row, or to a row that does not print, gets no tag."""
    import lookup_v3
    sl, by_cells, fig = src_lines(doc), _pipe_lines(doc), _fig_lines(doc)
    lines = text.split("\n")
    ident = [_identity(x) if x.strip().startswith("|") and x.strip().endswith("|") else None for x in lines]

    def run(k: int, i: int) -> int:
        n = 0
        for d in (1, -1):
            kk, ii = k + d, i + d
            while 0 <= kk < len(lines) and 0 <= ii < len(sl) and ident[kk] is not None \
                    and sl[ii][2].strip().startswith("|") and _identity(sl[ii][2]) == ident[kk]:
                n, kk, ii = n + 1, kk + d, ii + d
        return n

    def joined(cells: tuple[str, ...]) -> tuple[int, ...] | None:
        if not cells or not cells[0]:
            return None
        cand = [i for i, (p, _, raw) in enumerate(sl) if a <= p <= b and i not in fig and raw.startswith("|")
                and (x := _identity(raw)) and x[0] == cells[0] and len(x) == len(cells)]
        hits = []
        for x in cand:
            for y in cand:
                if sl[y][0] == sl[x][0] + 1:
                    raw = [lookup_v3.cells(sl[x][2]), lookup_v3.cells(sl[y][2])]
                    if tuple(mvp_index.ws(functools.reduce(lookup_v3._cell, col)) for col in zip(*raw)) == cells:
                        hits.append((x, y))
        return hits[0] if len(hits) == 1 else None

    out = []
    for k, cells in enumerate(ident):
        lines_of = None
        if cells is not None:
            hits = [i for i in by_cells.get(cells, []) if a <= sl[i][0] <= b]
            if len(hits) > 1 and (text_hits := [i for i in hits if i not in fig]):
                hits = text_hits  # a figure's copy of a table the text prints: the text's row
            if len(hits) > 1:
                score = {i: run(k, i) for i in hits}
                best = max(score.values())
                hits = [i for i in hits if score[i] == best]
            if len(hits) == 1:
                row = row_at(doc, hits[0], c=True)[0]
                lines_of = tuple(row["lines"]) if row else None
            elif not hits and (pair := joined(cells)):
                row = row_at(doc, pair[0], c=True, pieces=pair)[0]
                lines_of = tuple(row["lines"]) if row else None
        out.append(lines_of)
    return tuple(out)


def _tagging(chunks: list[dict]) -> list[list[tuple[str | None, tuple[int, ...] | None]]]:
    """The one owner of the tags: per passage, per line of its text, (tag shown before it, source lines of its row);
    None: none. Numbered over the request, so a row shown in two passages has one tag and no tag names two rows."""
    keys: dict[tuple[str, tuple[int, ...]], str] = {}
    return [[(None, None) if r is None else (keys.setdefault((c["doc_id"], r), f"R{len(keys) + 1}"), r)
             for r in _line_rows(c)] for c in chunks]


def row_tags(chunks: list[dict]) -> list[dict[str, tuple[str, tuple[int, ...]]]]:
    """Per passage: tag -> (doc, source lines) of the row it names; what block(rows) shows and row_fact accepts."""
    return [{t: (c["doc_id"], r) for t, r in lines if t} for c, lines in zip(chunks, _tagging(chunks))]


def passage_row_c(c: dict, quote: str) -> tuple[dict | None, str]:
    """W1 beneath C (DEXRAG_ROWNUM=1): a quote-form claim whose quote is on one table line of its passage is that
    line's row as C binds it (_line_rows), so the rows C can tag and the rows a quote prints are the same rows."""
    lines, rows = c["text"].split("\n"), _line_rows(c)
    hits = [k for k, x in enumerate(lines) if has(quote, mvp_index.ws(x))]
    if len({(lines[k], rows[k]) for k in hits}) != 1:  # one line text bound to one row (it may be shown twice)
        return None, "quote on several lines" if hits else "quote not on one line"
    r = rows[hits[0]]
    if r is None:
        return None, "not a printable table row"
    return row_at(c["doc_id"], r[0], c=True, pieces=r)


def row_fact(claim: dict, tag, chunks: list[dict], question: str) -> tuple[str, int, int] | str:
    """check() for the row form: the tag must be one the cited passage shows; the key must be that row's first cell, or
    one key of a first cell printing several ('01-02<br>01-18') (the model copies it: a tag one row off, or a
    neighbour's tag borrowed for an untagged row, names another key and is dropped). The column names are kept on the
    claim as the model wrote them and never checked (PM 2026-12-16 round 3: the whole row is printed). The claim then
    carries the row, its text and quote are the printed row and its source line (one owner, B4). Anything else is
    dropped, never re-matched."""
    tags = row_tags(chunks)[claim["passage"] - 1]
    if not isinstance(tag, str) or tag not in tags:
        return "row tag not in passage"
    doc, lines = tags[tag]
    row, why = row_at(doc, lines[0], c=True, pieces=lines)
    if row is None:
        return why
    import lookup_v3
    key = claim.get("key")
    firsts = [(lookup_v3.cells(src_lines(doc)[x][2]) or [""])[0] for x in lines]  # a key cell may hold several keys
    allowed = {mvp_index.ws(row["key"])} | {mvp_index.ws(row_cell(part)) for x in firsts for part in x.split("<br>")}
    if not isinstance(key, str) or mvp_index.ws(row_cell(key)) not in allowed - {""}:  # '01-02<br>01-18': either key
        return "key is not the row's first cell"
    claim["row"] = row
    claim["text"] = row_text(lang(question), row)
    claim["quote"] = src_lines(doc)[lines[0]][1]
    return row["doc"], *row["pages"]


def row_text(lg: str, row: dict) -> str:
    """The row on one line, without its page: what a further step (reason.py) reads and prints for the claim."""
    return row_line(lg, row, None).replace("\n", "；" if lg == "zh" else "; ")


def row_line(lg: str, row: dict, cite: list | None) -> str:
    """One printed row: title（applies）｜欄名=值｜…｜notes（page）, then one line per in-row marker: the marker cell
    exactly as printed (row_cell), with no label or translation of ours (operator 2026-12-15: by the manual text only)."""
    sep = "｜" if lg == "zh" else " | "
    head = row["title"] + (f"（{row['applies']}）" if row["applies"] else "")
    parts = [x for x in [head] if x] + [f"{h}={v}" if h else v for h, v in row["pairs"]] + row["notes"]
    lines = [sep.join(parts) + (f"（{where(lg, *cite)}）" if cite else "")]
    lines += [cell for _kind, cell in row["markers"]]
    return "\n".join(lines)


def render_rows(lg: str, kept: list[dict], kind: str, notices: Notices) -> str:
    """render() with W1: a claim carrying a row is shown as row_line; a row two claims quote is shown once (its
    notices still come from both). The numbering counts the lines shown."""
    shown, lines = set(), []
    for cl in kept:
        r = cl.get("row")
        if r and (r["doc"], r["line"]) in shown:
            lines.append((cl, None))
            continue
        if r:
            shown.add((r["doc"], r["line"]))
        lines.append((cl, row_line(lg, r, cl["cite"]) if r else f"{cl['text']}（{where(lg, *cl['cite'])}）"))
    n = sum(line is not None for _, line in lines)
    body, extra, i = [], [], 0
    for cl, line in lines:
        if line is not None:
            i += 1
            body.append(line if kind == "concise" or n == 1 else f"{i}. {line}")
        for key, note in notices.of(cl):
            table_note = isinstance(key, tuple) and key[0] == "table_note"
            (extra if kind == "concise" or table_note else body).append(note)
    return "\n".join([("" if lg == "zh" else " ").join(body) if kind == "concise" else "\n".join(body)] + extra)


def answers(qs: list[dict], name: str, run: str | None = None) -> Path:
    path = ROOT / "eval" / "results" / (f"MVP4_{name}_{run}_answers.jsonl" if run else f"MVP4_{name}_answers.jsonl")
    if path.exists():
        sys.exit(f"REFUSED: {path.relative_to(ROOT)} exists; pass a new --run run<N> (earlier runs are never overwritten)")
    got = retrieved(qs)
    reqs = {r["key"]: r["chunk_ids"] for r in map(json.loads, REQ.read_text("utf-8").splitlines())}
    by_id = {c["chunk_id"]: c for c in retrieve.load_chunks()}
    rows = []
    for mdl in MODELS:
        f = OUT / f"{mdl}.jsonl"
        outs = {r["key"]: r for r in map(json.loads, f.read_text("utf-8").splitlines())} if f.exists() else {}
        if not outs:
            print(f"mvp4 answers: {mdl}: no outputs, skipped")
            continue
        want = {f"{mdl}|{q['id']}|k{k}" for k in {int(x.rsplit("|k", 1)[1]) for x in outs} for q in qs if got[q["id"]] is not None}
        if lost := want - outs.keys():
            print(f"mvp4 answers: {mdl}: {len(lost)} of {len(want)} outputs missing, skipped")
            continue
        for k in sorted({int(x.rsplit("|k", 1)[1]) for x in outs}):
            for q in qs:
                key = f"{mdl}|{q['id']}|k{k}"
                chunks = None if got[q["id"]] is None else [passage(c, by_id) for c in reqs[key]]
                rows.append({"model": mdl, "k": k, "id": q["id"], "chunk_ids": reqs.get(key)} | answer(q, outs.get(key), chunks))
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), "utf-8")
    print(f"mvp4 answers: {len(rows)} rows -> {path.relative_to(ROOT)}")
    return path


def merge(tgz: Path = m3.JOB / "mvp4_result.tgz") -> None:
    import tarfile
    with tarfile.open(tgz) as t:
        names = t.getnames()
        ok = re.compile(r"(index_mvp3/(embeddings|gpu)|gpu_job/(mvp3_out|mvp4_out|out|mvp4_requests\.jsonl))(/|$)")
        if bad := [n for n in names if not ok.match(n) or ".." in n]:
            sys.exit(f"REFUSED: unexpected paths in the result: {bad[:5]}")
        t.extractall(ROOT, filter="data")
    print("merged", len(names), "entries")


def rerender(src: Path, out: Path, qfile: Path) -> None:
    """Offline: rebuild the replies of an answers file from its stored claims with the current render(); a new file only."""
    if out.exists():
        sys.exit(f"REFUSED: {out} exists; earlier runs are never overwritten")
    lg = {q["id"]: lang(q["question"]) for q in questions(qfile)}
    spans = collections.defaultdict(list)  # stored claims keep no chunk: the quote's chunks give the pages it may cite
    for c in retrieve.load_chunks():
        spans[c["doc_id"]].append((c["pages"], mvp_index.ws(c["text"])))

    def recite(cl: dict) -> dict:
        doc, a, b = cl["cite"]
        q = mvp_index.ws(cl["quote"].replace("\\n", " "))
        rng = {p for ps, t in spans[doc] if q in t for p in range(ps[0], ps[-1] + 1)}
        hit = [a] + sorted(p for p in rng - {a} if q in pages_of(doc).get(p, ""))  # a tie keeps the stored page
        p = best_page(doc, hit, q, cl["text"]) if a == b and q in pages_of(doc).get(a, "") else a
        return cl | {"cite": [doc, *split_row(doc, p, q)] if a == b else cl["cite"]}
    rows = []
    for r in map(json.loads, src.read_text("utf-8").splitlines()):
        if r["status"] == "answer":
            r = r | {"claims": [recite(cl) for cl in r["claims"]]}
            r["reply"] = render(lg[r["id"]], r["claims"], "concise" if len(r["claims"]) == 1 else "detailed")
        rows.append(r)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), "utf-8")
    print(f"mvp4 rerender: {sum(a['reply'] != b['reply'] for a, b in zip(map(json.loads, src.read_text('utf-8').splitlines()), rows))}"
          f" of {len(rows)} replies changed -> {out}")


def recheck(src: Path, out: Path, qfile: Path, full: bool = False) -> None:
    sealed_roots = [Path(*p.resolve().parts[:i + 1]) for p in (src, qfile)
                    for i, part in enumerate(p.resolve().parts) if part.endswith("-sealed")]
    if sealed_roots and not all(out.resolve().is_relative_to(p) for p in sealed_roots):
        sys.exit("REFUSED: sealed output must stay in its sealed tree")
    try:
        _recheck(src, out, qfile, full)
    except Exception as exc:
        if sealed_roots:
            raise SystemExit("Sealed recheck failed; no input content emitted (" + type(exc).__name__ + ")") from None
        raise


def _recheck(src: Path, out: Path, qfile: Path, full: bool) -> None:
    """Recheck stored claims offline. Legacy mode takes gains; full mode checks
    and renders all rows and takes losses too. New output only; counts/IDs stdout.
    """
    if out.exists():
        sys.exit(f"REFUSED: {out} exists")
    qs = {q["id"]: q for q in questions(qfile)}
    by_id = {c["chunk_id"]: c for c in retrieve.load_chunks()}
    strip = ("reason", "cite", "quote_extra", "revision_notices", "computed")
    rows, changed, gained, lost = [], [], [], []
    for r in map(json.loads, src.read_text("utf-8").splitlines()):
        before = r
        if full or r.get("dropped") and r.get("chunk_ids"):
            chunks = [passage(c, by_id) for c in (r.get("chunk_ids") or [])]
            if full and not chunks and r["claims"]:
                raise ValueError("Stored claims have no passages")
            claims = [{k: v for k, v in cl.items() if k not in strip} for cl in r["claims"] + r["dropped"]]
            new = answer(qs[r["id"]], {"text": json.dumps({"status": "answer", "claims": claims, "answer_type": r.get("answer_type")}, ensure_ascii=False)},
                         None if not chunks and r["status"] == "clarify" else chunks)
            if r.get("parse_failed") and not claims:
                new["parse_failed"] = True  # reconstruction cannot cure a historical LLM parse failure
            if full or len(new["claims"]) > len(r["claims"]):
                r = {k: v for k, v in r.items() if k not in ("layout", "parse_failed")}
                r |= new
        key = lambda row: collections.Counter((cl["text"], cl["passage"]) for cl in row["claims"])
        old, new = key(before), key(r)
        if new - old:
            gained.append(r["id"])
        if old - new:
            lost.append(r["id"])
        if before["reply"] != r["reply"]:
            changed.append(r["id"])
        rows.append(r)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), "utf-8")
    print(json.dumps({"replies": len(rows), "changed_count": len(changed), "changed_ids": changed,
                      "gained_count": len(gained), "gained_ids": gained, "lost_count": len(lost), "lost_ids": lost}))


SEALED_DIR = Path(os.environ.get("DEXRAG_SEALED_DIR", "/data/mvp3-sealed"))  # PH-4: /data/mvp5-sealed
SEALED_Q = SEALED_DIR / f"{SEALED_DIR.name.split('-')[0]}_holdout.jsonl"


def pack_sealed(out: Path = SEALED_DIR / "mvp4_sealed_job.tgz") -> None:
    """MVP-4 item 5, laptop: the MVP-3 job files plus corpus_v3/src and the sealed questions, written outside the repository.
    The sealed texts go only into the tarball (sealed/questions.jsonl and its gemma ID requests); nothing is printed."""
    import hashlib
    import io
    import tarfile
    qs = questions(SEALED_Q)
    ids = [{"key": f"{m3.ID_MODEL}|{q['id']}|id", "model": m3.ID_MODEL, "messages": m3.id_messages(q["question"]),
            "schema": m3.id_schema(), "max_tokens": 96} for q in qs]
    skip = {"eval/mvp3_dev.jsonl", "gpu_job/mvp3_id_requests.jsonl"}
    names = sorted({str(p.relative_to(ROOT)) for g in m3.CODE + m3.DATA + ["corpus_v3/src/*.md"] for p in ROOT.glob(g)} - skip)
    if bad := [n for n in names if n.endswith((".json", ".jsonl")) and m3.SEALED_RX.search(n)]:
        sys.exit(f"REFUSED: question files in the job: {bad[:5]}")
    extra = {"sealed/questions.jsonl": SEALED_Q.read_bytes(),
             "gpu_job/mvp3_id_requests.jsonl": "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in ids).encode()}
    with tarfile.open(out, "w:gz") as t:
        for n in names:
            t.add(ROOT / n, arcname=n)
        for n, b in extra.items():
            ti = tarfile.TarInfo(n)
            ti.size, ti.mode = len(b), 0o600
            t.addfile(ti, io.BytesIO(b))
    out.chmod(0o600)
    print(out, len(names) + len(extra), "files,", round(out.stat().st_size / 2**20, 1), "MB, questions", len(qs))
    print("sha256", hashlib.sha256(out.read_bytes()).hexdigest())


def merge_sealed(run: str, tgz: Path = SEALED_DIR / "mvp4_sealed_result.tgz") -> None:
    """Unpack into SEALED_DIR/<run>/; an existing run is never overwritten (decision 23.6 keeps run 1)."""
    import tarfile
    dest = SEALED_DIR / run
    if not re.fullmatch(r"run\d+", run) or dest.exists():
        sys.exit(f"REFUSED: {dest} exists or is not run<N>; give a new --run")
    with tarfile.open(tgz) as t:
        names = t.getnames()
        ok = re.compile(r"(eval/results/MVP4_sealed_answers\.jsonl|gpu_job/(mvp3_out|out)(/.*)?)$")
        if bad := [n for n in names if not ok.match(n) or ".." in n]:
            sys.exit(f"REFUSED: unexpected paths in the result: {bad[:5]}")
        dest.mkdir(mode=0o700)
        t.extractall(dest, filter="data")
    print("merged", len(names), "entries into", dest)


def demo() -> None:
    """Self-check of the claim filter (no index needed beyond pages_of on a real doc)."""
    ch = [{"chunk_id": "x", "doc_id": "ev-um", "title": "T", "pages": [19, 19], "text": "外部直流電壓連接至 A1、GND。"}]
    ok = check({"text": "接 A1 與 GND。", "passage": 1, "quote": "外部直流電壓連接至 A1、GND。"}, ch)
    assert ok == ("ev-um", 19, 19), ok
    assert check({"text": "x", "passage": 1, "quote": "不存在的句子"}, ch) == "quote not in passage"
    assert check({"text": "x", "passage": 2, "quote": "外部直流電壓連接至 A1、GND。"}, ch) == "passage out of range"
    # PH-8: "..." quotes are one passage line, pieces in order; question numbers match across case and V / VDC
    rows = [{"chunk_id": "y", "doc_id": "ev-um", "title": "T", "pages": [5, 5], "text": "| 48 V 型 | 欠壓 | 30 VDC | 告警 |\n| 24 V 型 | 欠壓 | 18 VDC | 告警 |"}]
    assert check({"text": "欠壓告警 30 VDC。", "passage": 1, "quote": "48 V 型 | 欠壓 ... 30 VDC"}, rows) == ("ev-um", 5, 5)
    assert check({"text": "欠壓 30 VDC。", "passage": 1, "quote": "30 VDC ... 48 V 型"}, rows) == "quote not in passage"
    assert check({"text": "欠壓 18 VDC。", "passage": 1, "quote": "48 V 型 ... 18 VDC"}, rows) == "quote not in passage"
    q48 = {"text": "48 VDC 版本欠壓 30 VDC。", "passage": 1, "quote": "| 欠壓 | 30 VDC |"}
    assert check(dict(q48), rows, "48v 版本欠壓點？") == ("ev-um", 5, 5)
    assert check(dict(q48), rows, "48V 版本欠壓點？") == ("ev-um", 5, 5)
    assert check(dict(q48), rows, "版本欠壓點？").startswith("numbers")
    assert check(dict(q48), rows, "48 版本欠壓點？").startswith("numbers")
    assert check(dict(q48, text="48 VAC 版本欠壓 30 VDC。"), rows, "48VDC 版本？").startswith("numbers")
    assert check({"text": "欠壓。", "passage": 1, "quote": "4 V ... 8 VDC"}, rows) == "quote not in passage"  # whole pieces only
    cl = {"text": "欠壓告警 30 VDC。", "passage": 1, "quote": "48 V 型 ... 30 VDC"}
    check(cl, rows)
    assert cl["quote"] == "48 V 型 欠壓 30 VDC", cl  # the skipped cells come back for notes()
    # the same row is printed under Digital Inputs (p2) and High Speed Digital Inputs (p3): the claim decides
    xh = mvp_index.ws("EVDR-K045CQ□ 24VDC ± 15% 50mA min. (ON voltage < 2VDC)")
    assert best_page("ev-ss-en", [2, 3], xh, "EVDR-K045CQ 的 XH 高速輸入外接電源要用 24VDC ± 15%。") == 3
    assert best_page("ev-ss-en", [2, 3], xh, "EVDR-K045CQ 外接電源要用 24VDC ± 15%。") == 2  # a tie keeps the first page
    # operator 2026-12-21: 4601h[原印 4061h] says what the page prints, whichever reading the claim gives
    for printed in ("4601h", "4061h"):
        addr = {"text": f"M1 報警 No. 的 Modbus 位址是 {printed}。", "quote": printed, "cite": ["dev-com-zh", 16, 16]}
        assert len(notes("zh", addr)) == len(notes("en", addr)) == 1 and "4061h" in notes("zh", addr)[0], notes("zh", addr)
    two_m = mvp_index.ws("為抑制雜訊影響，儘量以最短距離(2m 以內)配線。")  # p8 under RS-232 / RS-485 (CN4), p9 under CN5 I/O
    assert best_page("ev-um", [8, 9], two_m, "為抑制雜訊影響，RS-232 與 RS-485 通訊信號建議以最短距離 2m 以內配線。") == 8
    q = {"question": "EVDR 外接 DC 電壓要接哪兩點？"}
    a = answer(q, {"text": json.dumps({"status": "answer", "claims": [{"text": "接 A1 與 GND。", "passage": 1, "quote": "外部直流電壓連接至 A1、GND。"}]})}, ch)
    assert a["status"] == "answer" and "第 19 頁" in a["reply"], a
    assert answer(q, {"text": "not json"}, ch)["status"] == "abstain"
    assert answer(q, None, None)["status"] == "clarify"
    assert check({"text": "Each axis uses this value.", "passage": 1, "quote": "外部直流電壓連接至 A1、GND。"}, ch) == ("ev-um", 19, 19)
    assert NUM_RX.findall("設定6040h為控制字 which") == ["6040h"]
    noted = [{"chunk_id": "y", "doc_id": "ev-um", "title": "T", "pages": [19, 19], "text": "額定 48V [手冊不一致：p3 印 24V]"}]
    assert check({"text": "額定 24V。", "passage": 1, "quote": "額定 48V [手冊不一致：p3 印 24V]"}, noted).startswith("numbers")
    assert check({"text": "CiA 402 的 CST 值為 10。", "passage": 1, "quote": "外部直流電壓連接至 A1、GND。"}, ch, "CiA 402 CST 值？") \
        .startswith("numbers")  # 10 is not in the quote
    assert check({"text": "CiA 402 接 A1。", "passage": 1, "quote": "外部直流電壓連接至 A1、GND。"}, ch, "CiA 402 怎麼接？") == ("ev-um", 19, 19)
    assert check({"text": "x", "passage": 1, "quote": "外部直流電壓連接至\\nA1、GND。"}, ch) == ("ev-um", 19, 19)
    # rag-reviewer 2026-11-02: a question number with another unit, and a section-title number, do not pass
    assert check({"text": "最大輸出電流為 48 A。", "passage": 1, "quote": "外部直流電壓連接至 A1、GND。"}, ch,
                 "EVDR 在 48V 供電時最大輸出電流是多少？").startswith("numbers")
    titled = [dict(ch[0], section_title="3.2 電源規格")]
    assert check({"text": "額定電壓 3.2 V。", "passage": 1, "quote": "外部直流電壓連接至 A1、GND。"}, titled).startswith("numbers")
    span = [{"chunk_id": "z", "doc_id": "ev-um", "title": "T", "pages": [19, 20], "text": "甲乙丙"}]
    assert check({"text": "x", "passage": 1, "quote": "甲乙丙"}, span) == ("ev-um", 19, 20)  # no single page holds it
    assert check({"text": "FC 10h writes registers.", "passage": 1, "quote": "外部直流電壓連接至 A1、GND。"}, ch, "FC 10 request?") \
        == ("ev-um", 19, 19)
    # annotation notices (production hardening PR1): a bilingual pair cites each side on its own page; a suspected
    # misprint is never stated as confirmed; a quote that already holds the tag gets no notice
    tb3 = "Tb3 | Broadcasting interval | The minimum interval between the broadcasting query and the next query. A time equal to or longer than the silent interval (C3.5) plus 5ms is required."
    assert notes("en", {"quote": tb3, "cite": ["bvp-com-en", 3, 3]}) == []  # decision 25: en is the newer bvp-com
    n = [x for _, x in claim_notices("en", {"quote": "Internal Potentiometer VR (Default)", "text": "VR (Default)", "cite": ["ev-ss-en", 13, 14]})]
    assert len(n) == 1 and "A1" in n[0] and "C.02" in n[0], n  # the factory default depends on the product version
    assert notes("en", {"quote": tb3 + "[中英版不一致：zh p4 = C3.5 + 10 ms or more；en p3 = C3.5 plus 5ms]",
                        "cite": ["bvp-com-en", 3, 3]}) == []
    tb2 = "It is about 3 ~ 3ms."
    n2 = [x for _, x in claim_notices("zh", {"quote": "Tb2 | Transmission waiting time", "text": tb2, "cite": ["bvp-com-en", 3, 3]})]
    assert any("3 ~ 5 ms" in x for x in n2) and not any("確定" in x for x in n2), n2  # both printed values
    assert side("en", "bvp-com-en", "zh", "4", "C3.5 + 99 ms") == "C3.5 + 99 ms"  # value not on that page: no page cited
    assert side("en", "ev-um", "en", "3", "1 ms") == "1 ms"  # no English twin: no page cited
    assert "第 " in side("zh", "bvp-com-en", "zh", "5, 10", "up to 32")  # "zh p5, 10 = …": the first page that holds it
    zh3 = [x for _, n, x in src_lines("bvp-com-zh") if "Tb3" in n and "10" in n][0]
    r = render("zh", [{"text": "需 C3.5 + 10 ms 以上。", "quote": mvp_index.ws(zh3), "cite": ["bvp-com-zh", 4, 4]}])
    assert r.startswith("需 C3.5 + 10 ms 以上。") and "英文版：C3.5 plus 5ms（BVP Communication Manual，第 3 頁）" in r, r
    two = [{"text": "需 C3.5 + 10 ms 以上。", "quote": mvp_index.ws(zh3), "cite": ["bvp-com-zh", 4, 4]},
           {"text": "接 A1 與 GND。", "quote": "外部直流電壓連接至 A1、GND。", "cite": ["ev-um", 19, 19]}]
    rc, rd = render("zh", two, "concise"), render("zh", two, "detailed")  # PH-10: same claims and notices, layout only
    assert rd.startswith("1. 需") and "\n2. 接" in rd and rc.startswith("需") and "\n" in rc and "1. " not in rc, (rc, rd)
    assert render("en", [{"text": "A.", "quote": "q", "cite": ["ev-um", 19, 19]}] * 2, "concise").count("A.（") == 2
    assert " A.（" in render("en", [{"text": "A.", "quote": "q", "cite": ["ev-um", 19, 19]}] * 2, "concise")
    assert sorted(rc.replace("\n", "")) == sorted(rd.replace("\n", "").replace("1. ", "").replace("2. ", "")), (rc, rd)
    by = {c["chunk_id"]: c for c in retrieve.load_chunks()}
    sh = next(c for c in by if by[c]["n_chars"] <= SHORT and c[:-3] + f"{int(c[-3:]) + 1:03d}" in by)
    nx = sh[:-3] + f"{int(sh[-3:]) + 1:03d}"
    assert widen([sh], by) == [f"{sh}+{nx}"] and widen([sh, nx], by) == [sh, nx]  # already listed: not added twice
    # PH-11: a quoted section title is dropped; a Lookup-2 row is a passage whose row quotes cite its page
    hd = next(c for c in by.values() if c["text"].startswith("#"))
    assert check({"text": "x", "passage": 1, "quote": hd["text"].split("\n")[0].lstrip("# ")}, [hd]) == "quote is a heading"
    ex = exact("DEV 參數 01-01 是什麼", ["dev"], [], by)
    assert ex and all(x.startswith("L") for x in ex) and len(ex) <= LOOKUP_MAX, ex
    p0 = passage(ex[0], by)
    row = p0["text"].split("\n")[1]
    assert check({"text": "見表。", "passage": 1, "quote": row}, [p0]) == (p0["doc_id"], p0["pages"][0], p0["pages"][0])
    mix = [lookup_recs()[x] for x in exact("01-01 參數是什麼", ["bvp", "dev", "ev", "lc1"], [], by)]
    assert not any(r["doc_id"].endswith("-en") for r in mix) and len({r["product"] for r in mix}) == 3, mix
    assert exact("DEV 參數 01-01 是什麼", [], [], by) == [] and exact("DEV 怎麼接線", ["dev"], [], by) == []
    long_ = next(c for c in by if by[c]["n_chars"] > SHORT)
    assert widen([long_], by) == [long_] and passage(f"{sh}+{nx}", by)["text"].endswith(by[nx]["text"])
    crc = [(p, x) for p, n, x in src_lines("bvp-com-zh") if "CRC (上位)" in x and "[中英版不一致" in x][0]
    r = notes("zh", {"quote": "CRC (上位)", "text": "CRC 上位", "cite": ["bvp-com-zh", crc[0], crc[0]]})
    assert r == [], r  # the two editions compute the CRC of another address: no second value
    xh = "EVDR-K045CQ□ 24VDC ± 15% 50mA min. (ON voltage < 2VDC)"  # rows on ev-ss-en p2 and p3; only p2 has the note
    assert notes("en", {"quote": xh, "text": "24VDC, < 2VDC.", "cite": ["ev-ss-en", 2, 3]}) == \
        [NOTE["en"]["older"].format(nl="Chinese")]  # rows with different notes on the older side: generic notice only
    assert notes("zh", {"quote": "0 - 5 V or 0 - 10 V", "text": "0-5V 或 0-10V", "cite": ["bvp-ss-zh", 4, 4]}) != []  # same note on both rows (new edition spacing, 2026-11-23)
    tb2 = [x for _, n, x in src_lines("bvp-com-zh") if n.startswith("Tb2") and "[中英版不一致" in x][0]
    r = [n for _, n in claim_notices("zh", {"quote": mvp_index.ws(tb2), "text": "約 3 ~ 5 ms", "cite": ["bvp-com-zh", 4, 4]})]
    assert len(r) == 1 and "「3 ~ 3ms」" in r[0], r  # both values, neither called right
    # PH-6: line-break space, table-header numbers, the numbers on another line the model was given
    assert has("「OFF」0.5 秒以上，再設定為", "「OFF」0.5 秒以上， 再設定為") and not has("15 至 31", "15 至 30")
    assert not has("3.6 A 51", "3.6 A 5 1 3 1") and tok_in("24V", {"24VDC"}) and not tok_in("24V", {"24", "240V"})
    tb = "| Item | Unit | OMS2-015 | OMS2-030 |\n|---|---|---|---|\n| Overvoltage | VDC | 63 | 63 |"
    assert tok_in("015", head_toks("Overvoltage VDC 63 63", tb)) and not tok_in("12ms", head_toks("1400h Lower Bit 7", "| Register | Bit 15 | Bit 12 |\n|---|---|---|\n| 1400h Lower Bit 7 | x | y |"))
    dz = [c for c in retrieve.load_chunks() if c["doc_id"] == "dev-um-zh" and c["pages"] in ([10, 10], [11, 11])]
    spec = next(c for c in dz if "增加外部串聯2.4k電阻" in c["text"]); wire = next(c for c in dz if "XH0+ | 24V" in c["text"])
    cl = {"text": "XH0+ 連接外部 24V 時需串聯 2.4kΩ 電阻。", "passage": 1, "quote": "增加外部串聯2.4k電阻時可使用外部 15 至30 VDC 25mA 。"}
    assert check(dict(cl), [spec]).startswith("numbers not in quote")  # alone, the spec line does not hold 24V
    assert check(cl, [spec, wire]) == ("dev-um-zh", 10, 11) and cl["passage"] == 1 and "24V" in cl["quote_extra"], cl
    assert check({"text": "XH0+ 接 48V。", "passage": 1, "quote": cl["quote"]}, [spec, wire]).startswith("numbers not in quote")
    afs = next(c for c in retrieve.load_chunks() if c["doc_id"] == "afs-ss-en" and c["pages"] == [1, 1] and "3.6 A" in c["text"])
    assert isinstance(check({"text": "最大輸出電流 51 A。", "passage": 1, "quote": "7.2 A 3.6 A 51"}, [afs]), str)
    cia = next(c for c in retrieve.load_chunks() if c["doc_id"] == "cia402" and "Bit 16-23" in c["text"])
    p24 = next(c for c in retrieve.load_chunks() if c["doc_id"] == "dev-um-zh" and "03-24" in c["text"])
    p3 = next(c for c in retrieve.load_chunks() if c["doc_id"] == "dev-um-zh" and "24V 400W" in c["text"])
    for other in (cia, p24, p3):  # another manual, the 24 of a parameter number, a far page: never support 24V
        assert isinstance(check({"text": "XH0+ 外部電源可用 24V。", "passage": 1, "quote": cl["quote"]}, [spec, other]), str)
    assert split_row("bvp-com-en", 23, "05-15 Overload protect 050Eh 410Eh Bitfield") == (23, 24)
    assert split_row("bvp-com-en", 24, "05-15 Overload protect 050Eh 410Eh 1: Alarm") == (23, 24)
    assert split_row("bvp-com-en", 24, "05-16 Over power protect") == (24, 24)
    print("mvp4 demo ok")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=("requests", "merge", "answers", "demo", "pack-sealed", "merge-sealed", "rerender", "recheck"))
    ap.add_argument("--questions", type=Path, default=retrieve.MVP_DEV)
    ap.add_argument("--models", nargs="+", default=list(MODELS), choices=MODELS)
    ap.add_argument("--ks", nargs="+", type=int, default=list(KS))
    ap.add_argument("--run", help="merge-sealed: new run directory under /data/mvp3-sealed/, e.g. run2; answers: suffix of a new answers file")
    ap.add_argument("--src", type=Path, help="rerender: answers file to rebuild")
    ap.add_argument("--out", type=Path, help="rerender: new answers file (must not exist)")
    ap.add_argument("--full", action="store_true", help="recheck every row and accept both gains and losses")
    ap.add_argument("--index", type=Path, default=retrieve.INDEX, help="recheck: chunk index directory")
    a = ap.parse_args()
    if a.cmd == "demo":
        demo()
    elif a.cmd == "merge":
        merge()
    elif a.cmd == "pack-sealed":
        pack_sealed()
    elif a.cmd == "merge-sealed":
        merge_sealed(a.run)
    elif a.cmd == "rerender":
        rerender(a.src, a.out, a.questions)
    elif a.cmd == "recheck":
        retrieve.benchmark.CHUNKS = a.index / "chunks.jsonl"
        recheck(a.src, a.out, a.questions, full=a.full)
    elif a.cmd == "requests":
        requests(questions(a.questions), models=tuple(a.models), ks=tuple(a.ks))
    else:
        answers(questions(a.questions), "sealed" if os.environ.get("DEXRAG_QFILE") else "dev", a.run)
    return 0


if __name__ == "__main__":
    sys.exit(main())
