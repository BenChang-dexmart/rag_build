"""Fact-Table-1 FT-2 (docs/briefs/2026-11-24/spec_facttable1.md, Fable 2026-11-24), NOT in the service: CPU rule C2 failed
(eval/facttable1/replay.out: 8 correct sentences dropped, 3 answers to abstain; with the spec's fallback, the column match
on default columns only, still 5 and 2: replay_default_only.out), so by the spec FT-2 is not merged and goes back to the
planner. Kept here so the measurement can be rerun: column_check(text, quote, cite) is what mvp4.check would have
called after its number check.

A sentence that names a column of the table row it quotes must take its row values from that column; a sentence that
says "default" needs the default column, or a row with one candidate value. Readings of the spec are recorded in
docs/briefs/2026-11-24/facttable1.result.md."""
from __future__ import annotations

import re
import sys
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import lookup_v3  # noqa: E402
import mvp4  # noqa: E402  (exits without DEXRAG_MVP=3)
import mvp_index  # noqa: E402
import retrieve  # noqa: E402

DEFAULT_SAID = re.compile(r"預設|出廠|初始|default|factory", re.I)
DEFAULT_HEAD = re.compile(r"default|預設|參考值|初始值|def\.|reference|出廠|factory", re.I)
COLUMN_WORD_MAX = 24  # a header cell longer than this is a description, not a column word
FT2_DEFAULT_ONLY = False  # C2's fallback (spec section 6): the column match looks at default columns only
PARAM_RX = re.compile(r"(?<![0-9.\-])\d{2}-\d{2}(?![0-9])")


def column_words(head: str) -> list[str]:
    """The column words of one header cell: a word with a digit (CN2, M1, RS-485, ID1), an upper-case abbreviation (EEP,
    RAM, CAN-ID), Min / Max, a default word (Default, 預設, 參考值, 初始值, Def., Reference), or the whole cell when it is
    a parameter number with a name (09-17 Setting). A word needs a letter: "Data / 0" names no column."""
    h = mvp_index.ws(head)
    if len(h) > COLUMN_WORD_MAX:
        return []
    out = [m[0] for m in DEFAULT_HEAD.finditer(h)] + re.findall(r"(?<![A-Za-z])(?:Min|Max)(?![A-Za-z])", h, re.I)
    out += [m[0] for m in mvp4.IDENTIFIER_RX.finditer(h) if re.search(r"\d", m[0]) or re.fullmatch(r"[A-Z]{2,}(?:-[A-Z]{2,})*", m[0])]
    if PARAM_RX.search(h) and re.search(r"[A-Za-z\u4e00-\u9fff]", h):
        out.append(h)
    return list(dict.fromkeys(out))


def _said(word: str, text: str) -> bool:
    """The sentence names the word: whole word, case and full / half width ignored (a CJK word: anywhere)."""
    w, t = unicodedata.normalize("NFKC", word).casefold(), unicodedata.normalize("NFKC", text).casefold()
    if re.search(r"[\u3000-\u9fff]", w):
        return w in t
    return re.search(r"(?<![a-z0-9])" + re.escape(w) + r"(?![a-z0-9])", t) is not None


def _values(text: str) -> set:
    """The values a sentence or cell prints: numbers and hex values, after taking out the identifiers that hold digits
    (SW2-1, RS-485, M1, RPDO3) and parameter numbers (09-20), which name things and are not values. Hex as its number."""
    ids = mvp4.identifiers(text)
    text = PARAM_RX.sub(" ", mvp4.IDENTIFIER_RX.sub(lambda m: " " if m[0].lower() in ids else m[0], text.replace("<br>", " ")))
    out = set()
    for t in mvp4.NUM_RX.findall(text) + [m[0] for m in mvp4.HEX_RX.finditer(text)]:
        if t.lower().startswith("0x") or t.lower().endswith("h"):
            out.add(("hex", int(t[2:] if t.lower().startswith("0x") else t[:-1], 16)))
        else:
            out.add(("num", t.lstrip("0") or "0"))
    return out


def _row_of(doc: str, a: int, b: int, quote: str) -> list[tuple[list[str], list[str]]]:
    """(header cells, row cells) of each data row on pages a..b that holds the quote; [] when the quote is not one
    table data row or the table's header is not found (table_rows: page breaks may continue a table)."""
    rows, out = mvp4.table_rows(doc), []  # [] for a manual not in corpus_v3/src (test fixtures)
    sl = mvp4.src_lines(doc) if rows else []
    for n, (j, page, tid, is_head, text) in enumerate(rows):
        if is_head or not a <= page <= b or not mvp4.has(quote, text):
            continue
        head = next((r for r in reversed(rows[:n]) if r[2] == tid and r[3]), None)
        if head:
            out.append(([mvp_index.ws(x) for x in lookup_v3.cells(sl[head[0]][2])],
                        [mvp_index.ws(x) for x in lookup_v3.cells(sl[j][2])]))
    return out


def _row_reason(text: str, head: list[str], row: list[str]) -> str | None:
    words = {j: [w for w in column_words(h) if not FT2_DEFAULT_ONLY or DEFAULT_HEAD.fullmatch(w)] for j, h in enumerate(head) if j}
    # key cells: the first cell, and the identifier columns lookup_v3 keys rows by (Sub-Index, Register ...) unless the
    # column is one a sentence can name (EEP, RAM): naming one of those must not be satisfied by the other
    keys = {0} | {j for j, h in enumerate(head) if j and not words.get(j) and any(w in h for w in lookup_v3.KEY_HEAD)}
    cells = {j: _values(row[j]) for j in range(len(row))}
    key_vals = set().union(*(cells[j] for j in keys if j in cells))
    in_row = set().union(*cells.values()) if cells else set()
    said = _values(text) & in_row
    named = [(j, w) for j, ws_ in words.items() if j < len(row) for w in ws_ if _said(w, text)]
    if named:  # column match
        allowed = key_vals.union(*(cells[j] for j, _ in named))
        if said - allowed:
            return f"column mismatch: {named[0][1]}"
    if DEFAULT_SAID.search(text):  # default stated
        dcols = [j for j, h in enumerate(head) if j and j < len(row) and DEFAULT_HEAD.search(h)]
        if dcols:
            values = said - key_vals
            if values and not values & set().union(*(cells[j] for j in dcols)):
                return "default not stated"
        else:
            sent = _values(text)
            candidates = set().union(*(cells[j] for j in cells if j not in keys)) if cells else set()
            if len(sent) == 1 and sent <= candidates and len({v for v in candidates if v[0] == next(iter(sent))[0]}) >= 2:
                return "default not stated"
    return None


def column_check(text: str, quote: str, cite: tuple[str, int, int]) -> str | None:
    """FT-2 on a claim that passed the number check: None to keep it, else the reason it is dropped. Only a quote that
    is a table data row whose header is found; a quote on several such rows is dropped only when every row drops it."""
    q = mvp_index.ws(retrieve.opened(quote).replace("\\n", " "))
    found = _row_of(cite[0], cite[1], cite[2], q) if q else []
    reasons = [_row_reason(text, h, r) for h, r in found]
    return reasons[0] if reasons and all(reasons) else None


def check(claim: dict, chunks: list[dict], question: str = "") -> tuple[str, int, int] | str:
    """mvp4.check, then FT-2 on a claim that passed it: what the service would have run."""
    r = mvp4.check(claim, chunks, question)
    if isinstance(r, tuple) and (why := column_check(claim["text"], claim["quote"], r)):
        return why
    return r
