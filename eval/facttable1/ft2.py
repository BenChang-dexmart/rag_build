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
DEFAULT_HEAD = re.compile(r"default|預設|參考值|初始值|def\.|reference|出廠|factory|example\s*value", re.I)
PARAM_RX = re.compile(r"(?<![0-9.\-])\d{2}-\d{2}(?![0-9])")
NAME_RX = re.compile(r"(?<![A-Za-z])(?:Min|Max)(?![A-Za-z])", re.I)


def names(head: str) -> list[str]:
    """The identifiers of one header cell, the words a sentence names it by: a word with a digit (CN2, M1, RS-485,
    09-17), an upper-case abbreviation (EEP, RAM), Min / Max."""
    h = mvp_index.ws(head)
    out = [m[0] for m in mvp4.IDENTIFIER_RX.finditer(h) if re.search(r"\d", m[0]) or re.fullmatch(r"[A-Z]{2,}(?:-[A-Z]{2,})*", m[0])]
    out += [m[0] for m in PARAM_RX.finditer(h)] + NAME_RX.findall(h)
    return list(dict.fromkeys(out))


def residue(head: str) -> str:
    """The header cell with its identifiers taken out: two cells with the same residue are sibling columns."""
    h = mvp_index.ws(head)
    for w in sorted(names(h), key=len, reverse=True):
        h = re.sub(r"(?<![0-9A-Za-z])" + re.escape(w) + r"(?![0-9A-Za-z])", " ", h)
    return re.sub(r"\s+", " ", h).strip().casefold()


def _said(word: str, text: str) -> bool:
    """The sentence names the word: whole word, case and full / half width ignored (a CJK word: anywhere)."""
    w, t = unicodedata.normalize("NFKC", word).casefold(), unicodedata.normalize("NFKC", text).casefold()
    if re.search(r"[\u3000-\u9fff]", w):
        return w in t
    return re.search(r"(?<![a-z0-9])" + re.escape(w) + r"(?![a-z0-9])", t) is not None


def _values(text: str) -> set:
    """The values a sentence or cell prints: numbers and hex values, after taking out the identifiers that hold digits
    (SW2-1, RS-485, M1, RPDO3) and parameter numbers (09-20), which name things and are not values. Hex as
    ("hex", number, digits printed)."""
    ids = mvp4.identifiers(text)
    text = PARAM_RX.sub(" ", mvp4.IDENTIFIER_RX.sub(lambda m: " " if m[0].lower() in ids else m[0], text.replace("<br>", " ")))
    out = set()
    for t in mvp4.NUM_RX.findall(text) + [m[0] for m in mvp4.HEX_RX.finditer(text)]:
        if t.lower().startswith("0x") or t.lower().endswith("h"):
            digits = t[2:] if t.lower().startswith("0x") else t[:-1]
            out.add(("hex", int(digits, 16), len(digits)))
        else:
            out.add(("num", t.lstrip("0") or "0", 0))
    return out


def _same(v, cell: set) -> bool:
    """v is printed in the cell: as is, or (decision 3.1) a hex value of <= 4 digits that is a byte-aligned part of an
    8-digit hex value of the cell (30140010h holds 3014h, 00h, 10h)."""
    if any(c[:2] == v[:2] for c in cell):
        return True
    if v[0] != "hex" or v[2] > 4:
        return False
    w = f"{v[1]:0{4 if v[1] > 0xFF else 2}X}"
    return any(c[0] == "hex" and c[2] == 8 and any(f"{c[1]:08X}"[i:i + len(w)] == w for i in range(0, 8, 2)) for c in cell)


def _in(v, cells: list[set]) -> bool:
    return any(_same(v, c) for c in cells)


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
    """Decision 3.1: (1) sibling column picked wrong; (2) default stated."""
    n = min(len(head), len(row))
    groups: dict[str, list[int]] = {}
    for j in range(n):
        if names(head[j]):
            groups.setdefault(residue(head[j]), []).append(j)
    sibs = [g for g in groups.values() if len(g) >= 2]
    # key cells: the first cell and the columns lookup_v3 keys rows by (Index, Register, Sub-Index ...), unless the
    # column is a sibling (decision 3.1's examples: Register (hex) / EEP + RAM, Register / M1 + M2)
    keys = ({0} | {j for j in range(1, n) if any(w in head[j] for w in lookup_v3.KEY_HEAD)}) - {j for g in sibs for j in g}
    cells = {j: _values(row[j]) for j in range(n)}
    key_cells = [cells[j] for j in keys]
    sent = _values(text)
    for g in sibs:  # (1) a proper subset of a sibling group named
        said = [j for j in g if any(_said(w, text) for w in names(head[j]))]
        if not said or len(said) == len(g):
            continue
        other = [cells[j] for j in g if j not in said]
        ok = [cells[j] for j in said] + key_cells
        if any(_in(v, other) and not _in(v, ok) for v in sent):
            return f"sibling column: {next(w for w in names(head[said[0]]) if _said(w, text))}"
    if DEFAULT_SAID.search(text):  # (2) default stated
        dcols = [j for j in range(1, n) if DEFAULT_HEAD.search(head[j])]
        rest = [cells[j] for j in range(n) if j not in keys]
        values = [v for v in sent if _in(v, rest) and not _in(v, key_cells)]
        if dcols:
            if values and not any(_in(v, [cells[j] for j in dcols]) for v in values):
                return "default not stated"
        else:
            cand = set().union(*rest) if rest else set()
            if len(sent) == 1 and _in(next(iter(sent)), rest) and len({c[:2] for c in cand if c[0] == next(iter(sent))[0]}) >= 2:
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
