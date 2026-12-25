"""DEXRAG_SHOWROW=1 (docs/briefs/2026-12-26/showrow-spec.md): the model answered from the manual and the check took every sentence away.
Where a sentence's quote is printed in the passage it names, the reply is the place itself, in the manual's words and none of the model's: the
title, each cell of the row under its column name, the page, and the notices any answer on that row has. A quote that is only a title stands for
the table under it. No check is relaxed and no model is asked; without a quote that can be placed the reply stays "not found".
The DEV drives two motors: where the customer means one of them, a place printed for the other one is not shown (axis_meant, _for_axis)."""
from __future__ import annotations

import collections
import functools
import json
import os
import re

import asked
import hr
import lookup_v3
import mvp4
import retrieve
import strict_check
import turn

ROWS = 3  # shown in one reply
WINDOW = 8  # the most lines a quote runs over
ABOVE = 3  # lines of the paragraph over a quoted line or over the table, printed too: the connector, the mode, what an example holds for
LINE = {"zh": "這是手冊印的內容，請對照；還是不確定，再找真人。", "en": hr.PRINTED["en"][0]}
IN_CHINESE = "The manual prints it in Chinese."
# a sentence taken out for what its quote stands under, and not for the numbers it adds, does not say where the answer is
NOT_FROM = re.compile(r"strict: |superseded |passage out of range|listed beside |row tag |key is not ")
ws = mvp4.mvp_index.ws


def on() -> bool:
    return os.environ.get("DEXRAG_SHOWROW") == "1"


# --- where a quote stands -----------------------------------------------------------------------------------------------------------

def _heads(c: dict) -> dict[int, int]:
    """Line of a table's row in the passage -> the line of its header; of a table without one, the row itself."""
    lines, out, head = c["text"].split("\n"), {}, None
    if c["chunk_id"].startswith("L"):  # mvp4.passage: the header, a second one of some, the row, the notes; no line of dashes
        rows = [k for k, x in enumerate(lines) if x.startswith("|")]
        return {rows[-1]: rows[0]}
    for k, line in enumerate(lines):
        if not line.startswith("|"):
            head = None
        elif mvp4.TABLE_SEPARATOR.match(line):
            continue
        elif k + 1 < len(lines) and mvp4.TABLE_SEPARATOR.match(lines[k + 1]):
            head = k
        else:
            out[k] = k if head is None else head
    return out


def _same_row(part: str, names: str, line: str) -> bool:
    """The quote gives cells of this one row, in any order: as they stand between bars, or as name=value, the way mvp4.block shows them."""
    head = lookup_v3.cells(names)
    for reading in retrieve.with_printed(line).split(retrieve.READING_SEP):
        cells = [ws(x) for x in lookup_v3.cells(reading)]
        named = {ws(f"{h}={v}") for hs in (head, lookup_v3.numbered(head)) for h, v in zip(hs, cells) if h}
        pieces = [x for x in map(ws, part.replace(r"\|", " ").split("|" if "|" in part else "；")) if x]
        if len(pieces) > 1 and all(p in named or any(mvp4._bounded(p, x) for x in cells) for p in pieces):
            return True
    return False


def found(quote: str, c: dict) -> list[tuple[int, int]]:
    """The places of the passage (first line, last line) that print the quote whole, or each of its lines; [] when one of them is printed
    nowhere, or in too many places to tell which is meant."""
    lines, heads = c["text"].split("\n"), _heads(c)
    readings = [[ws(x) for x in t.split("\n")] for t in retrieve.with_printed(c["text"]).split(retrieve.READING_SEP)]

    def places(text: str, longest: int) -> list[tuple[int, int]]:
        q = ws(retrieve.opened(text))
        for n in range(1, longest + 1):
            hits = {(k, k + n - 1) for r in readings for k in range(len(r) - n + 1) if q and r[k] and mvp4._bounded(q, " ".join(filter(None, r[k:k + n])))}
            if hits:
                return sorted(hits) if len({tuple(lines[a:b + 1]) for a, b in hits}) <= ROWS else []
        return []
    if got := places(quote.replace("\\n", " "), WINDOW):
        return got
    out = []
    for part in (x for x in re.split(r"\n|\\n", quote) if x.strip() and not mvp4.TABLE_SEPARATOR.match(x.strip())):
        got = places(part, 1)
        if not got:
            got = [(k, k) for k, h in heads.items() if _same_row(retrieve.opened(part), lines[h], lines[k])]
            got = got if len({lines[k] for k, _ in got}) == 1 else []
        if not got:
            return []
        out += [x for x in got if x not in out]
    for i in range(len(out) - 1, 0, -1):  # lines that follow each other are one place
        if out[i][0] == out[i - 1][1] + 1:
            out[i - 1:i + 1] = [(out[i - 1][0], out[i][1])]
    return out


def _home(c: dict, k: int, i: int) -> bool:
    """Line i of the manual stands under the heading that line k of the passage stands under."""
    near = next((x for x in reversed(c["text"].split("\n")[:k]) if x.startswith("#")), (c["section_title"] or "").split(" > ")[-1])
    return hr.heading_path(mvp4.src_lines(c["doc_id"]), i)[-1:] == [mvp4.shown_section(ws(near.lstrip("# ")))]


def _source(c: dict, k: int) -> int | None:
    """The line of the manual that line k of the passage is: of several with the same words the one under the passage's heading, then the one whose
    neighbours agree the furthest."""
    sl, lines = mvp4.src_lines(c["doc_id"]), [(ws(x), x.startswith("|")) for x in c["text"].split("\n")]
    same = lambda kk, i: lines[kk] == (sl[i][1], sl[i][2].startswith("|"))  # noqa: E731

    def run(i: int) -> int:
        n = 0
        for d in (1, -1):
            kk, ii = k + d, i + d
            while 0 <= kk < len(lines) and 0 <= ii < len(sl) and same(kk, ii):
                n, kk, ii = n + 1, kk + d, ii + d
        return n
    hits = {i: (_home(c, k, i), run(i)) for i, x in enumerate(sl) if c["pages"][0] <= x[0] <= c["pages"][-1] and same(k, i)}
    best = [i for i, n in hits.items() if n == max(hits.values())]
    return best[0] if len(best) == 1 else None


# --- which of the two motors ---------------------------------------------------------------------------------------------------------

_AXIS = re.compile(
    r"(?<![A-Za-z0-9_])M([12])(?![A-Za-z0-9_]|\.\d|\s*(?:[x×*]\s*\d|螺))"
    r"|第\s*([12一二])\s*(?:[個顆支隻台組]\s*)?(?:軸|馬達|電機|通道|axis|motor)|第\s*([12一二])\s*顆(?!\s*(?:LED|燈|螺|按|電[阻容池]))"
    r"|(?<!\d)([12一二])\s*號\s*(?:軸|馬達|電機)"
    r"|(?:軸|馬達|電機|通道)\s*([12])(?!\.?\d|\s*(?:[顆台個支隻組對極段圈次秒分度%]|k?[WVA](?![A-Za-z])|rpm|r/min))"
    r"|(?:軸|馬達|電機|通道)\s*([一二])(?=$|[\s的呢嗎是跟和與、，。？?/])"
    r"|(?<![A-Za-z])(?:axis|motor|channel|ch)\s*(?:no\.?\s*|#\s*)?([12]|one|two)(?![A-Za-z0-9]|\.\d|\s*(?:k?[WVA]|poles?|rpm)(?![A-Za-z]))"
    r"|(?<![A-Za-z0-9])(first|second|1st|2nd)\s+(?:axis|motor|channel)(?![A-Za-z])", re.I)
_OTHER = re.compile(r"另外?一?(?:[個顆支隻]|台(?=馬達|電機))?(?:軸|馬達|電機)|另外?一?顆|\bother (?:axis|motor|channel)\b", re.I)
_AND = r"\s*(?:跟|和|與|及|或|還是|、|/|and|or|vs\.?|than)\s*"
_M1_DRIVE = re.compile(rf"DEV{_AND}M1(?![A-Za-z0-9])|(?<![A-Za-z0-9])M1(?:{_AND}DEV|\s*(?:系列|驅動器|[這那]台|series|drives?\b(?!\s*enable)))|[這那]一?台\s*的?\s*M1", re.I)
UNSURE = frozenset({0})  # one of the two is meant and nothing says which: a place that names one is not shown


def axes(text: str) -> frozenset[int]:
    """The motors a text names: 1, 2 (M1, 軸 1, 馬達 1, 第一顆馬達, channel 1, the first motor)."""
    return frozenset(1 if next(filter(None, m.groups())).casefold() in ("1", "一", "one", "first", "1st") else 2 for m in _AXIS.finditer(asked.half(text)))


def _read(text: str, dev: bool | None) -> tuple[frozenset[str], frozenset[int], bool]:
    """(the products a text of the customer names, the motors, whether an M1 in it may be either). The M1 is a product too, with one motor: it is
    a motor of the DEV beside the DEV's name or an M2; alone, after the DEV was named (`dev`), nobody can tell."""
    names = turn._products(text)
    names = turn._meant(names) | turn._wholes(names)
    if "m1" not in names:
        return names, axes(text), False
    if not _M1_DRIVE.search(text) and ("dev" in names or 2 in axes(text)):
        return names - {"m1"}, axes(text), False
    return names, axes(re.sub(r"(?<![A-Za-z0-9])M1(?![A-Za-z0-9])", " ", text, flags=re.I)), bool(dev) and names == {"m1"} and not _M1_DRIVE.search(text)


def axis_meant(question: str, said: list[str]) -> frozenset[int]:
    """The motor of the DEV that is asked about, or nothing: neither is named, both are, or the question is about another product. `said`: the
    customer's messages, the present one last. The last one that names a motor of the DEV holds; what is said of another product in
    between is not about the DEV, and does not take its motor away when the chat comes back to it. Then the question as understood."""
    asks, own, _ = _read(question, True)
    dev, got, now = None, frozenset(), frozenset()
    for n, text in enumerate(said, 1):
        names, now, either = _read(text, dev)
        if either and n == len(said):  # the understanding step has read this one
            names, now = (frozenset(), frozenset({1})) if "dev" in asks else (names, now)
        elif either:
            names, now = frozenset(), UNSURE
        if names := names or (asks if n == len(said) else names):
            dev = "dev" in names
        if dev is False:
            now = frozenset()
        elif not now and len(got) == 1 and _OTHER.search(text):
            now = frozenset(3 - x if x else x for x in got)
        got = now or got
    if dev is False or len(now) == 1:
        return now
    if len(own) == 1:
        return UNSURE if len(got) == 1 and got not in (own, UNSURE) and not now else own
    return got if len(got) == 1 else frozenset()


def _printed_for(text: str) -> frozenset[int]:
    """The motors a text of the manual names, without the editors' marks. "M1/M2" is each of them alike (條件 (參數 M1/M2)) and names none."""
    return axes(re.sub(r"M1\s*/\s*M2(?![A-Za-z0-9])", " ", hr.unmarked(text, "zh")))


def _apart(cells: list[str]) -> bool:
    """A row for both motors, its column names among `cells`, says which is whose: a cell or a column for each, or a line for each in the cell
    that names them and then in every cell with a parameter number or an address too."""
    cells = [hr.unmarked(x, "zh") for x in cells]
    whole, lines = {_printed_for(x) for x in cells}, [[_printed_for(y) for y in x.split("<br>")] for x in cells]
    if {len(a) for a in whole} <= {0, 1}:
        return len(whole - {frozenset()}) == 2
    return (any({len(a) for a in cell} == {1} and len(set(cell)) == 2 for cell in lines)
            and all("<br>" in x for x in cells if mvp4.HEX_RX.search(x) or re.search(r"(?<![\d-])\d\d-\d\d(?![\d-])", x)))


def _for_axis(x: dict, want: frozenset[int]) -> bool:
    """The place is printed for this motor, or names none and holds for both. The nearest words that name one say it: the row with its columns,
    the lines over the table from the last one up, the headings from the inner one out."""
    if not want or retrieve.doc_products().get(x["cite"][0]) not in ("dev", "canopen"):
        return True
    for r in x.get("rows") or [x]:
        named = next(filter(None, map(_printed_for, r["near"])), want)
        if named != want and not r.get("apart"):
            return False
    return True


# --- what is printed ---------------------------------------------------------------------------------------------------------------

def _clean(text: str, lg: str) -> str:
    """The manual's words without the editors' marks; a line break in a cell is one here too."""
    return "\n".join(filter(None, (" ".join(x.split()) for x in re.sub(r"\\([-+*|_#])", r"\1", hr.unmarked(text, lg).replace("[圖]", "")).split("<br>"))))


def _paragraph(doc: str, at) -> list[str]:
    """The last lines of `at` (source lines, in order) that follow each other; none over a line with a remark of the editors, which would need a
    notice of its own."""
    sl, out, below = mvp4.src_lines(doc), [], None
    for i in reversed(at):
        raw = sl[i][2]
        if len(out) == ABOVE or below is not None and i != below - 1 or not raw.strip() or raw.startswith(("|", "#", "<!--")) or retrieve.NOTE_RX.search(raw):
            break
        out.insert(0, raw)
        below = i
        if raw.startswith("[圖]"):  # the caption of a drawing: what stands over it is not about the drawing
            break
    return out


@functools.cache
def _alike(doc: str) -> frozenset[int]:
    """The tables of a manual that stand under the same words with the same columns and print another row for the same first cell (one
    connector in two versions, told apart by its pitch below the table): a row of one would be read as holding for the other."""
    same, sl = collections.defaultdict(list), mvp4.src_lines(doc)
    for t, e in mvp4.row_tables(doc).items():
        path, above, _ = hr.surroundings(doc, t)
        rows = collections.defaultdict(set)
        for i in e["rows"]:
            rows[ws(lookup_v3.cells(sl[i][2])[0])].add(sl[i][1])
        same[tuple(path), tuple(_paragraph(doc, above)), tuple(e["header"] or ())].append((t, rows))
    return frozenset(t for g in same.values() for t, rows in g for u, other in g if t != u and any(rows[k] != other[k] for k in rows.keys() & other.keys()))


def _cell(name: str, value: str, lg: str) -> str:
    """A cell under its column name; one of several lines below the name."""
    if not name:
        return value
    return f"{name}{'：' if lg == 'zh' else ':'}" + ("\n" + value if "\n" in value else value if lg == "zh" else " " + value).replace("\n", "\n　")


def _row(c: dict, k: int, lg: str) -> dict | None:
    """One row of a table as a claim: `text`, its cells under their column names; `title`, what stands over the table; `under`, the remarks below it
    that a mark in the row points to; `row`, for mvp4.claim_notices. None when the row cannot be told from another one of the manual, and for a table
    written out from a wiring diagram: its columns are not on the page (hr.render)."""
    doc = c["doc_id"]
    sl, tables = mvp4.src_lines(doc), {r[0]: r[2] for r in mvp4.table_rows(doc)}
    at, i = mvp4._line_rows(c)[k], _source(c, k)
    if not at or i is not None and not _home(c, k, at[0]) and _home(c, k, i) and not hr.figures(sl)[i]:  # a drawing's copy never goes before the text's
        at = (i,)
    table = tables.get(at[0])
    if table is None or table in _alike(doc) or hr.picture(doc, table) == "wiring":
        return None
    tab, (path, above, below) = mvp4.row_tables(doc)[table], hr.surroundings(doc, table)
    over = _paragraph(doc, above)
    far = [x for x in strict_check._titles(doc, table) if mvp4.connectors(x) - mvp4.connectors(" ".join([*path, *over]))]
    if len(far) > 1:  # several connectors are printed over it, and nothing says whose pins these are
        return None
    cells = [functools.reduce(lookup_v3._cell, col) for col in zip(*(lookup_v3.cells(sl[i][2]) for i in at))]
    names = lookup_v3.cells(sl[tab["head_line"]][2]) if tab["kind"] == "header" else []
    second = [x for i in tab["rows"] if i < at[0] and lookup_v3.subheader(x := lookup_v3.cells(sl[i][2]))][-1:]  # a header row inside the table
    say = lambda x: _clean(x, lg)  # noqa: E731
    named = not second and len(names) == len(cells)
    if named:
        parts = [_cell(say(h), say(v), lg) for h, v in zip(names, cells) if say(v)]
        text = ("\n" if any("\n" in x for x in parts) or sum(map(len, parts)) > 100 else "｜").join(parts)
    else:  # no one name for each cell: the lines as they stand under each other
        text = "\n".join("｜".join(filter(None, map(say, x))) for x in [names, *second, cells] if any(x))
    row = [*names, *(y for x in second for y in x), *cells]
    marks = {m[0] for x in [*names, *cells] for m in mvp4.FOOTNOTE.finditer(x)}
    own, fig, last = mvp4.connectors(" ".join([*path, *over, *far])), hr.figures(sl), hr.last_line(doc, table)
    # from the title of the next connector on, the notes are its own
    beyond = next((i for i in range(last + 1, max(below, default=last) + 1) if own and fig[i] == fig[last] and not lookup_v3.NOTE_LINE.match(sl[i][2].strip())
                   and mvp4.connectors(sl[i][2]) - own), len(sl))
    notes = [(mvp4.FOOTNOTE.match(mvp4.NOTE_LABEL.sub("", x)), x) for x in (sl[i][2].strip() for i in below if i < beyond) if lookup_v3.NOTE_LINE.match(x)]
    under = [x for m, x in notes if m and m[0] in marks]
    return {"text": text, "title": "\n".join([" > ".join(path), *(say(x.lstrip("# ")) for x in far), *map(say, over)]), "under": [say(x) for x in under], "named": named,
            "near": [" | ".join(row), *over[::-1], *far, *path[::-1]], "apart": _apart(row),
            "quote": c["text"].split("\n")[k], "cite": [doc, sl[at[0]][0], sl[at[-1]][0]], "key": (doc, at),
            "row": {"doc": doc, "table": table, "lines": list(at), "title": "", "applies": "", "markers": [], "notes": under,
                    "pairs": [["", mvp4.row_cell(x)] for x in cells], "table_notes": [x for m, x in notes if not m and mvp4.NOTE_LABEL.sub("", x)]}}


def _text(c: dict, a: int, b: int, lg: str) -> dict | None:
    """Lines of text, with those over them in the same paragraph."""
    doc, lines, i = c["doc_id"], c["text"].split("\n")[a:b + 1], _source(c, a)
    if i is None:
        return None
    over = [] if lines[0].startswith("[圖]") else _paragraph(doc, range(max(0, i - ABOVE), i))
    sl = mvp4.src_lines(doc)
    path = hr.heading_path(sl, i)
    return {"text": "\n".join(filter(None, (_clean(x, lg) for x in [*over, *lines]))), "title": " > ".join(path), "under": [], "near": ["\n".join(lines), *over[::-1], *path[::-1]],
            "quote": "\n".join(lines), "cite": [doc, sl[i][0], sl[i][0]], "key": (doc, i)}


def _under(c: dict, k: int, lg: str) -> dict | None:
    """The first table under a title, up to the next title; of a long one (hr.render) the header only."""
    lines, heads = c["text"].split("\n"), _heads(c)
    end = next((n for n in range(k + 1, len(lines)) if lines[n].startswith("#")), len(lines))
    at = [n for n in range(k + 1, end) if n in heads]
    at = [n for n in at if heads[n] == heads[at[0]]]
    rows = [_row(c, n, lg) for n in at]
    if not rows or not all(x and x["named"] for x in rows):
        return None
    doc, table = c["doc_id"], rows[0]["row"]["table"]
    tab, sl = mvp4.row_tables(doc)[table], mvp4.src_lines(doc)
    long = hr.render({"doc_id": doc, "table": table, "header": sl[tab["head_line"]][2], "rows": len(tab["rows"]), "section": "",
                      "pages": [sl[tab["rows"][0]][0], sl[tab["rows"][-1]][0]]}, lg)["long"]
    if not long and {i for x in rows for i in x["row"]["lines"]} != set(tab["rows"]):  # the passage has a part of the table
        return None
    return {"text": "｜".join(filter(None, (_clean(x, lg) for x in lookup_v3.cells(sl[tab["head_line"]][2])))) if long else
            ("\n\n" if any("\n" in x["text"] for x in rows) else "\n").join(x["text"] for x in rows),
            "title": rows[0]["title"], "under": [] if long else [n for x in rows for n in x["under"]], "quote": "\n".join(lines[k:at[-1] + 1]),
            "cite": [doc, min(x["cite"][1] for x in rows), max(x["cite"][2] for x in rows)], "key": (doc, table, "table"), "rows": [] if long else rows, "long": long,
            "near": [sl[tab["head_line"]][2], *rows[0]["near"][1:]]}


def places(d: dict, chunks: list[dict], lg: str) -> list[dict]:
    """What one sentence that was taken out points to, as claims in the manual's words."""
    c, out = chunks[d["passage"] - 1], []
    lines, heads, spans = c["text"].split("\n"), _heads(c), found(d["quote"], c)
    at = [k for a, b in spans for k in range(a, b + 1) if lines[k].strip()]
    if at and all(lines[k].startswith("#") for k in at):
        return [x for x in (_under(c, k, lg) for k in at) if x]
    prose = lambda k: lines[k].strip() and not lines[k].startswith(("|", "#", "<!--"))  # noqa: E731
    for a, b in spans:
        while a <= b:
            end = a
            if a in heads:
                out.append(_row(c, a, lg))
            elif prose(a):
                while end < b and prose(end + 1):
                    end += 1
                out.append(_text(c, a, end, lg))
            a = end + 1
    return [x for x in out if x]


def _elsewhere(said: str, x: dict) -> bool:
    """`said` names a connector and the row stands under another one: strict_check's rule, which the check does not come to once a number was wrong."""
    return any(strict_check._connector({"text": said, "quote": r["quote"]}, r["row"]["doc"], [(r["row"]["table"], i) for i in r["row"]["lines"]])
               for r in x.get("rows", [x]) if "row" in r)


def _flat(x: dict) -> dict:
    """The claim with its words on one line, as the notices read a sentence."""
    return x | {"text": " ".join(x["text"].split())}


def reply(question: str, raw: str | None, ans: dict, chunks: list[dict], said: list[str] = ()) -> dict | None:
    """The answer (as mvp4.answer gives one, with `showrow`, its first line) in place of `ans`, whose sentences were all taken out; None when `ans`
    is something else, when no quote can be placed or only one for the other motor, or when a hand-over table is cited or would be shown (hr.apply sees to it then).
    `said`: the customer's messages behind the question, the present one last."""
    import infer_scope
    try:
        if ans["status"] != "abstain" or json.loads(raw)["status"] != "answer":
            return None
    except (ValueError, KeyError, TypeError):
        return None
    lg, kept, more, want = mvp4.lang(question), [], False, axis_meant(question, list(said) or [question])
    for d in ans["dropped"]:
        got = [] if NOT_FROM.match(d["reason"]) else [x for x in places(d, chunks, lg) if _for_axis(x, want) and not _elsewhere(question, x) and not _elsewhere(d.get("text") or "", x)]
        more |= not got
        for x in got:
            if all(x["key"] != k["key"] and (x["title"], x["text"]) != (k["title"], k["text"]) for k in kept):
                kept.append(x | {"passage": d["passage"]})
    more, kept = more or len(kept) > ROWS, kept[:ROWS]
    shown = [{"passage": x["passage"], "quote": q, "text": ""} for x in kept for q in x["quote"].split("\n")]
    if not kept or infer_scope.high_risk_dropped(question, [*ans["dropped"], *shown], chunks):
        return None
    title, under = None, []
    for x in kept:  # a title over the rows that follow each other under it, a remark under the first row that points to it
        new = [n for n in dict.fromkeys(x["under"]) if n not in under]
        x["text"] = "\n".join([*([x["title"]] if x["title"] != title else []), x["text"], *new])
        title, under = x["title"], under + new
    kept, _ = mvp4.filter_revisions([_flat(x) | {"shown": x["text"]} for x in kept], lg)
    notices, body = mvp4.Notices(lg), []
    for i, x in enumerate(kept, 1):
        body.append((f"{i}. " if len(kept) > 1 else "") + f"{x['shown']}（{mvp4.where(lg, *x['cite'])}）")
        for row in x.get("rows", [x]):
            body += [n for _, n in notices.of(_flat(row) | {k: x[k] for k in ("revision_notices",) if k in x})]
    line = hr.PRINTED[lg][1] if any(x.get("long") for x in kept) else LINE[lg]
    if lg == "en" and re.search("[一-鿿]", " ".join(x["text"] for x in kept)):
        line += " " + IN_CHINESE
    return ans | {"status": "answer", "reply": "\n".join([line, *body, *notices.last(), *([mvp4.LEFT_OUT[lg]] if more else [])]), "showrow": line,
                  "claims": [{"text": x["shown"]} | {k: x[k] for k in ("passage", "quote", "cite", "revision_notices") if k in x} for x in kept]}
