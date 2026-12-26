"""DEXRAG_STRICT=1 (docs/briefs/2026-12-24/host-run-7.md, the dangerous replies): what a sentence that passed mvp4.check says is compared
once more with the place its quote is printed in. check() finds each number and code in the quote; it does not see that the quoted pin
row belongs to another connector, that 100 is a piece of a symbol, or that a cell's values were exchanged.

No model. Every comparison can only take the sentence away, and only when the manual prints what contradicts it: where the
manual prints nothing to compare with, the sentence stays."""
from __future__ import annotations

import re

import lookup_v3
import mvp4


def why(claim: dict, chunks: list[dict], question: str) -> str | None:
    """The reason a sentence that passed mvp4.check goes, None when it stays."""
    import hr  # hr imports mvp4, which calls this
    c = chunks[claim["passage"] - 1]
    rows = hr.source_rows(c, claim["quote"], claim["text"], False)
    reason = _connector(claim, c["doc_id"], rows) or _symbol(claim, c, rows, question) or _pair(claim, question)
    return f"strict: {reason}" if reason else None


# --- the connector -----------------------------------------------------------------------------------------------------------------

_SENTENCE = re.compile(r"[，。；;]|,\s|\.\s+[^\s\d]|^\s*(?:\*|※|註|備註|note\b)", re.I)  # a remark over the table, no title


def _titles(doc: str, table: int) -> list[str]:
    """The titles printed over a table: its headings, every heading of a run that follows one another right over it, and the title
    lines without heading marks. A remark (*1. ... check that CN3 is plugged in) is no title."""
    import hr
    path, above, _ = hr.surroundings(doc, table)
    sl, i, run = mvp4.src_lines(doc), mvp4.row_tables(doc)[table]["first"] - 1, []
    while i >= 0 and not sl[i][2].startswith("|"):
        raw = sl[i][2]
        if raw.startswith("#"):
            run.append(raw)
        elif run and raw.strip() and not raw.startswith("<!--"):
            break
        i -= 1
    lines = [sl[i][2] for i in above]
    return [*path, *run, *(x for x in lines if not _SENTENCE.search(re.sub(r"^[-\s\d.]+", "", x)))]


def _connectors_over(doc: str, table: int) -> set[str]:
    return set().union(*map(mvp4.connectors, _titles(doc, table)))


def _connector(claim: dict, doc: str, rows: list[tuple[int, int]]) -> str | None:
    """The sentence names connectors and the quoted row stands under others only. Not when the row, its column names or the quote name
    the sentence's connector, or when the same row is printed under that connector too."""
    said = mvp4.connectors(claim["text"])
    if not said or not rows:
        return None
    over = set().union(*(_connectors_over(doc, t) for t in {t for t, _ in rows}))
    sl, tabs = mvp4.src_lines(doc), mvp4.row_tables(doc)
    beside = " ".join([claim["quote"], claim.get("quote_extra") or "", *(sl[i][2] for _, i in rows), *(sl[tabs[t]["first"]][2] for t, _ in rows)])
    if not over or said & (over | mvp4.connectors(beside)):
        return None
    lines = {sl[i][1] for _, i in rows}
    if any(norm in lines and said & _connectors_over(doc, t) for _, _, t, _, norm in mvp4.table_rows(doc)):
        return None
    return f"names {sorted(said)}, the quoted row stands under {sorted(over)}"


# --- a number inside a symbol ------------------------------------------------------------------------------------------------------

_SAME_UNIT = [{"v", "vdc", "vac", "伏特"}, {"a", "安培"}, {"w", "瓦特"}, {"s", "sec", "秒"}, {"ms", "毫秒"}, {"us", "微秒"}, {"°c", "℃"},
              {"ω", "歐姆", "ohm", "ohms"}, {"kω", "kohm"}, {"rpm", "r/min"}, {"nm", "n·m", "n.m", "n-m"}, {"mm", "毫米"}]
_QUANTITY = re.compile(r"(?<![0-9A-Za-z.])(\d+(?:\.\d+)?)\s?(kHz|Hz|mA|A|kW|W|mV|kV|VDC|VAC|V|ms|us|µs|s|rpm|r/min|mm|N·m|Nm|kΩ|Ω|°C|℃)(?![A-Za-z])")
_WORD_END = re.compile(r"[\s|()（）*×~～=:：,，;；<>\[\]]+")


def _low(text: str) -> str:
    return text.lower().replace("μ", "u").replace("µ", "u").replace("Ω", "ω")  # the Ohm sign and the letter, both micro signs


def _only_in_symbols(n: str, printed: str) -> bool:
    """n is printed, and only as a piece of symbols (R25/100, SW2-1): never alone, with a unit, or behind DC, AC or one sign."""
    words = [w for w in _WORD_END.split(printed) if re.search(r"(?<![0-9.])" + re.escape(n) + r"(?![0-9])", w)]
    value = re.compile(r"(?:\D|[AD]C[+\-±]?)?" + re.escape(n) + r"[A-Za-zΩ°℃%]*|[A-Za-z]+" + re.escape(n) + r"[kK]")
    return bool(words) and all(re.match("[A-Za-z]", w) and not value.fullmatch(w) for w in words)


def _symbol(claim: dict, c: dict, rows: list[tuple[int, int]], question: str) -> str | None:
    """The sentence gives a number a unit (100 °C) that is printed nowhere around the quote, and the number is only a piece of a symbol."""
    if claim.get("computed"):
        return None
    sl, tabs = mvp4.src_lines(c["doc_id"]), mvp4.row_tables(c["doc_id"])
    around = [x for t in {t for t, _ in rows} for x in (*_titles(c["doc_id"], t), sl[tabs[t]["first"]][2])]
    printed = " ".join([claim["quote"], claim.get("quote_extra") or "", question, c.get("section_title") or "", *(c.get("section_headings") or []), *around])
    for n, u in _QUANTITY.findall(claim["text"]):
        unit = _low(u)
        names = next((x for x in _SAME_UNIT if unit in x), {unit})
        if not any(re.search(r"(?<![a-z])" + re.escape(x) + r"(?![a-z])", _low(printed)) for x in names) and _only_in_symbols(n, printed):
            return f"{n} {u}: the manual prints {n} only inside a symbol"
    return None


# --- the values of one cell --------------------------------------------------------------------------------------------------------

_LABELLED = re.compile(r"\s*([A-Za-z0-9][A-Za-z0-9.+/ -]{0,14}?)\s*[:：=]\s*(\S.*)")


def _pair(claim: dict, question: str) -> str | None:
    """A quoted cell prints a value for each label (K: 20~33 V, N: 20~58 V), the sentence names one label, gives a value of another and
    leaves out one of the label's own. A bare number (0:) and a count (2 pts:) are no names. A sentence that gives all of the label's own values may go on to the next (ID 000h, 2 bytes)."""
    texts = [x for x in (claim["quote"], claim.get("quote_extra")) if x]
    for cell in (y for x in texts for y in (lookup_v3.cells(f"|{x.strip().strip('|')}|") if "|" in x else [x])):
        pairs = [m for x in re.split(r"<br>|\n|\\n", cell) if (m := _LABELLED.fullmatch(x))]
        if len(pairs) < 2 or len({m[1] for m in pairs}) != len(pairs):
            continue
        named = [m for m in pairs if not re.fullmatch(r"\d+(?: [a-z]+)?", m[1]) and re.search(r"(?<![A-Za-z0-9.])" + re.escape(m[1]) + r"(?![A-Za-z0-9.])", claim["text"])]
        if len(named) != 1:
            continue
        said, own = mvp4.num_tokens(claim["text"]), mvp4.num_tokens(named[0][2])
        elsewhere = mvp4.num_tokens(" ".join([*(x.replace(cell, " ") for x in texts), named[0][0], question]))
        others = {t for m in pairs if m is not named[0] for t in mvp4.num_tokens(m[2])}
        wrong = sorted(t for t in said if mvp4.tok_in(t, others) and not mvp4.tok_in(t, elsewhere))
        if wrong and any(not mvp4.tok_in(t, said) for t in own):
            return f"{wrong[:3]} is not the value of {named[0][1]}"
    return None
