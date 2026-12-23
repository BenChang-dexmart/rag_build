"""Fact-Table-1 FT-3a (docs/briefs/2026-11-24/spec_facttable1.md section 3 as amended by
docs/briefs/2026-11-24/fable-facttable1-decision.md section 3.2, Fable 2026-11-24): a question that names no product
family and no series of the shared manual (scope.named empty) but names a CANopen object (lookup_v3.keys) is first looked
up in the series chapters of the shared manual. When every key is printed the same in >= 2 series, the fact route
answers as before and those Lookup rows are labelled 各系列相同; when a key differs between >= 2 series, the reply asks
for the model and lists the series, without calling the model.

Rows: the Lookup-2 rows (kind table) of the key whose scope.passage_scope holds a series (series:<name>); product
manuals and the general chapters are not compared (a product manual's parameter numbers are that family's own names). A
key with series rows in fewer than 2 groups is not compared (None). Same value (review 2026-11-25-FactTable1-FT3 🟡: rows joined across a page break, one object's line taken out of
a row printed for several objects, then matched by language and sub-index, the key cell left out), on every
(language, sub-index) of the languages two series both print,
  - the value cells (a header naming Reference / 參考值 / Default / 預設 / Example, Data Type,
    Read or Write, Sub-Index) are equal letter for letter, spaces dropped and <br> read as a space;
  - the other cells together print the same set of numbers, numbers with their unit (PM 2026-11-25), hex values,
    parameter numbers and identifiers.
Reading of the spec, recorded in docs/briefs/2026-11-24/facttable1.result.md:
  - Reference / 參考值 / Default / 預設 / Example are one value class (the BVP chapter's header says Example Value where
    the other chapters say Reference Value / 參考值); Data Type, Read or Write and Sub-Index are each their own class.
  - an identifier counts only when it holds a digit or an underscore (error_reg_m0, M2, RPDO3): plain words are the
    manual's language. An identifier is first cut at a lower-to-upper case change and a parameter number is taken out
    of it (canopen-en glues words: "MappingData1" for "Data1", "toParameter01-01")."""
from __future__ import annotations

import collections
import functools
import json
import re

import asked
import lookup_v3
import mvp4
import retrieve
import scope

VALUE_HEAD = (("value", re.compile(r"reference|參考值|default|預設|example", re.I)),
              ("type", re.compile(r"data\s*type", re.I)),
              ("rw", re.compile(r"read\s*or\s*write", re.I)),
              ("sub", re.compile(r"sub-?index", re.I)))
PARAM_RX = re.compile(lookup_v3.PARAM)


def _exact(cell: str) -> str:
    return re.sub(r"\s+", "", cell.replace("<br>", " "))


# PM 2026-11-25 (operator: accurate facts, ask rather than guess): a number printed with a different unit is a different
# value (Inhibit time 0.1us in one series, 0.1ms in another), so a number with its unit is a token too
UNIT_RX = re.compile(r"(\d+(?:\.\d+)?)\s*(us|μs|ms|sec|s|mA|A|V|VDC|kHz|Hz|rpm|r/min|kbps|bps|mm|W|%)(?![A-Za-z])", re.I)


def tokens(text: str) -> frozenset[str]:
    """Numbers, numbers with their unit, hex values, parameter numbers and identifiers with a digit or an underscore."""
    text = text.replace("<br>", " ")
    out = set(mvp4.NUM_RX.findall(text)) | {m[0].lower() for m in mvp4.HEX_RX.finditer(text)}
    out |= {m[1] + m[2].lower() for m in UNIT_RX.finditer(text)}
    out |= {m[0] for m in PARAM_RX.finditer(text)}
    text = PARAM_RX.sub(" ", text)  # counted above; en glues it to a word ("toParameter01-01")
    # a word glued to the identifier by the text extraction (en "MappingData1" where another chapter prints "Data1")
    # is cut off at a lower-to-upper case change
    out |= {part for m in mvp4.IDENTIFIER_RX.finditer(text) for part in re.split(r"(?<=[a-z])(?=[A-Z])", m[0])
            if re.search(r"[\d_]", part)}
    return frozenset(out)


NOTE_RX = re.compile(r"\[(?:原印|手冊疑似錯誤|中英版不一致|手冊不一致|來源遮擋)[：: ][^\]]*\]")  # the cleaner's notes, not print


def _parts(cell: str) -> list[str]:
    return [x.strip() for x in NOTE_RX.sub("", cell).split("<br>")]


def _classes(head: list[str]) -> list[str | None]:
    return [next((c for c, rx in VALUE_HEAD if rx.search(h)), None) for h in head]


def _view(key: str, row: dict) -> tuple[int, list[str]]:
    """(the key's column, the row's cells for this key alone, the cleaner's notes taken out). A row printed for n
    objects at once (key cell '1400h<br>1401h<br>1402h<br>1403h') gives the key's part of each cell: a cell with one
    line per object gives the key's line; a cell that prints every object's label in order (RPDO1 … RPDO4, the labels
    from the cell that names one object per line) gives the text from the key's label to the next one; other cells
    stay whole."""
    cells = ["<br>".join(_parts(c)) for c in row["row"]]
    kc = next((j for j, c in enumerate(cells) if key in _parts(c)), 0)
    ks = _parts(cells[kc])
    if len(ks) < 2 or key not in ks:
        return kc, cells
    i, n = ks.index(key), len(ks)
    labels = next(([m[0] for m in ms] for j, c in enumerate(cells) if j != kc and len(p := _parts(c)) == n
                   and all(ms := [mvp4.IDENTIFIER_RX.search(x) for x in p]) and len({m[0] for m in ms}) == n), None)
    out = []
    for c in cells:
        p = _parts(c)
        if len(p) == n:
            out.append(p[i])
            continue
        flat, at = " ".join(p), []
        for lb in labels or []:
            m = re.search(rf"(?<![0-9A-Za-z]){re.escape(lb)}(?![0-9A-Za-z])", flat[at[-1] + 1 if at else 0:])
            if not m:
                break
            at.append((at[-1] + 1 if at else 0) + m.start())
        out.append(flat[at[i]:at[i + 1] if i + 1 < n else None].strip() if labels and len(at) == n else c)
    return kc, out


def aligned(key: str, rows: list[dict]) -> dict[tuple[str, str], dict]:
    """The rows of one series group for one key, as {(language, sub-index): {class or column: content}}: a row
    continued on the next page (same manual and header, same sub-index, next page) is joined to the row before it;
    rows are then matched by language and sub-index, not by their order (a row without a sub-index column: its place
    among that language's rows). The key cell is left out: it is the key, printed one object or several per row.
    Value cells (VALUE_HEAD classes) are kept letter for letter, the other cells as their token set."""
    merged: list[dict] = []
    for r in rows:  # join a row continued on the next page to the row before it, on the printed cells
        cls = _classes(r["header"])
        sub = next((j for j, c in enumerate(cls) if c == "sub"), None)
        if merged:
            p = merged[-1]
            if (p["doc_id"] == r["doc_id"] and p["header"] == r["header"] and sub is not None
                    and _exact(p["row"][sub]) == _exact(r["row"][sub]) and r["page"] == (p.get("pages") or [p["page"]])[-1] + 1):
                n = len(_parts(p["row"][0]))  # a cell with one line per object in both rows is the object column
                merged[-1] = {**p, "pages": [p["page"], r["page"]],  # printed again on the next page: kept once
                              "row": [a if _exact(b) in _exact(a) or (n > 1 and len(_parts(a)) == len(_parts(b)) == n)
                                      else f"{a}<br>{b}" for a, b in zip(p["row"], r["row"])]}
                continue
        merged.append(r)
    merged = [(r, *_view(key, r)) for r in merged]
    out: dict[tuple[str, str], dict] = {}
    seen: collections.Counter = collections.Counter()
    for r, kc, cells in merged:
        lang = r["doc_id"].rsplit("-", 1)[-1]
        cls = _classes(r["header"])
        sub = next((j for j, c in enumerate(cls) if c == "sub"), None)
        where = _exact(cells[sub]) if sub is not None and sub < len(cells) else f"#{seen[lang]}"
        seen[lang] += 1
        sig: dict = {}
        for j, cell in enumerate(cells):
            if j == kc or j == sub:
                continue
            c = cls[j] if j < len(cls) else None
            if c:
                sig[c] = sig.get(c, "") + _exact(cell)
            else:
                sig["tokens"] = sig.get("tokens", frozenset()) | tokens(cell)
        out[(lang, where)] = sig
    return out


def _differences(a: dict, b: dict) -> list[str]:
    """What two aligned groups print differently, on the languages both print."""
    langs = {k[0] for k in a} & {k[0] for k in b}
    out = []
    for k in sorted({k for k in a if k[0] in langs} | {k for k in b if k[0] in langs}):
        if k not in a or k not in b:
            out.append(f"{k[0]} {k[1]}: only one series prints it")
            continue
        for c in sorted(set(a[k]) | set(b[k])):
            if a[k].get(c) != b[k].get(c):
                x, y = a[k].get(c), b[k].get(c)
                if c == "tokens":
                    x, y = sorted((x or set()) - (y or set())), sorted((y or set()) - (x or set()))
                out.append(f"{k[0]} {k[1]} {c}: {x} / {y}")
    return out


@functools.cache
def _by_key() -> dict[str, tuple[dict, ...]]:
    out: dict[str, list[dict]] = collections.defaultdict(list)
    for r in mvp4.lookup_recs().values():  # kind table only, corpus order
        for k in r["key"]:
            out[k].append(r)
    return {k: tuple(v) for k, v in out.items()}


def row_scope(row: dict) -> frozenset[str]:
    return scope.passage_scope({"chunk_id": row["id"], "doc_id": row["doc_id"], "pages": [row["page"], row["page"]]})


def name(sc: frozenset[str]) -> str:
    """A group's display name: its series (registry canopen.product_chapters), else its product family."""
    series = sorted(x.split(":", 1)[1] for x in sc if x.startswith("series:"))
    return "／".join(series) if series else "／".join(sorted(f.upper() for f in sc))


def _groups(key: str) -> dict[frozenset[str], list[dict]]:
    groups: dict[frozenset[str], list[dict]] = {}
    for r in _by_key().get(key, ()):
        sc = row_scope(r)
        if any(x.startswith("series:") for x in sc):
            groups.setdefault(sc, []).append(r)
    return groups


@functools.cache
def compare(key: str) -> dict:
    """{'same': True / False, or None when the key has series rows in fewer than 2 series; 'groups': the series names
    with rows, corpus order}. Same: every two series agree on every (language, sub-index) of the languages both print
    (aligned())."""
    groups = _groups(key)
    names = list(dict.fromkeys(name(sc) for sc in groups))
    if len(groups) < 2:
        return {"same": None, "groups": names}
    sigs = [aligned(key, rows) for rows in groups.values()]
    return {"same": all(not _differences(sigs[0], x) for x in sigs[1:]), "groups": names}


def explain(key: str) -> dict[str, list[str]]:
    """For a review: per series pair, what the series print differently for the key."""
    gs = [(name(sc), aligned(key, rows)) for sc, rows in _groups(key).items()]
    return {f"{a}／{b}": d for i, (a, x) in enumerate(gs) for b, y in gs[i + 1:] if (d := _differences(x, y))}


SUB_RX = re.compile(r"(?:sub-?index|子索引|sub-?idx)\s*[:：]?\s*(?:0x)?([0-9A-Fa-f]{1,2})h?(?![0-9A-Za-z])", re.I)
RANGE_RX = re.compile(r"\s*(?:[~～\-–—至到]|to\b)", re.I)
SUB_HEX_RX = re.compile(r"(?<![0-9A-Za-z])([0-9A-Fa-f]{2})[hH](?![0-9A-Za-z])")


def named_subs(question: str) -> set[str]:
    """S1 F2: the sub-indices the question names, as '02h'. Empty (nothing narrowed) when a named sub-index starts a
    range ('01h～04h'); every other two-digit hex value the question writes ('00h 和 01h') is named too."""
    question, subs = asked.reading(question), set()
    for m in SUB_RX.finditer(question):
        if RANGE_RX.match(question, m.end()):
            return set()
        subs.add(f"{int(m[1], 16):02X}h")
    return subs | {f"{m[1].upper()}h" for m in SUB_HEX_RX.finditer(question)} if subs else subs


def printed_subs(row: dict) -> set[str]:
    """The sub-indices a table row prints in its Sub-Index column, a range (01h ~ 08h) with every one in it."""
    out = set()
    for head, cell in zip(row["header"], row["row"]):
        if VALUE_HEAD[3][1].search(head):
            for a, b in re.findall(r"(?<![0-9A-Za-z])([0-9A-Fa-f]{2})h?(?:\s*[~～]\s*([0-9A-Fa-f]{2})h)?(?![0-9A-Za-z])", cell.replace("<br>", " ")):
                out |= {f"{x:02X}h" for x in range(int(a, 16), int(b or a, 16) + 1)}
    return out


def _differs_on(key: str, subs: set[str]) -> bool | None:
    """S1 F2: whether the series print the key differently on the named sub-indices only (aligned() keys are
    (language, sub-index)); None with < 2 series or when no series prints a named sub-index (the whole key decides)."""
    gs = [aligned(key, rows) for rows in _groups(key).values()]
    low = {x.lower() for x in subs}
    keep = lambda a: {k: v for k, v in a.items() if k[1].lower() in low}  # noqa: E731
    if len(gs) < 2 or not any(keep(g) for g in gs):
        return None
    return any(_differences(keep(gs[0]), keep(y)) for y in gs[1:])


def verdict(question: str) -> dict | None:
    """None when the question names no key; else {'keys', 'differs' (keys whose rows differ between series), 'series'
    (the series of the differing keys), 'same' (key -> its series, for the keys printed the same in >= 2 series)}."""
    keys = asked.keys(question)
    if not keys:
        return None
    res = {k: compare(k) for k in keys}
    differs = [k for k in keys if res[k]["same"] is False]
    subs = named_subs(question) if mvp4.s1_on() else set()
    if subs:  # S1 F2 (spec_s1_gate.md; DEXRAG_S1=0 turns it off): the question names sub-index(es); only those decide 'differs'
        differs = [k for k in differs if _differs_on(k, subs) is not False]
    series = list(dict.fromkeys(n for k in differs for n in res[k]["groups"]))
    return {"keys": keys, "differs": differs, "series": series,
            "same": {k: res[k]["groups"] for k in keys if res[k]["same"] is True}}


SECTION_NO_RX = re.compile(r"^(?:\d+(?:\.\d+)*\.?\s+|[一二三四五六七八九十]+、\s*)+")


@functools.cache
def general_sections() -> dict[str, str]:
    """Name -> text of the shared manual's sections that only its general chapters hold (no series chapter has a heading
    of that name). A name of one word (RPDO, SDO, 概述) is a term, not a section a question points at: left out."""
    general: dict[str, list[str]] = {}
    in_series = set()
    for c in retrieve.load_chunks():
        if scope.family(c) != scope.SHARED:
            continue
        for title in c.get("section_path") or []:
            n = " ".join(SECTION_NO_RX.sub("", title).split()).casefold()
            if scope.passage_scope(c):
                in_series.add(n)
            elif " " in n:
                general.setdefault(n, []).append(c["text"])
    return {n: "\n".join(t) for n, t in general.items() if n not in in_series}


def section_named(question: str, keys: list[str]) -> str | None:
    """The general section the question writes that prints every one of the keys: the question then says which print of
    the object it means, so the series need not be asked for (fix-round 2026-12-21, item 丙)."""
    q = " ".join(question.split()).casefold()
    word = lambda x, text: re.search(rf"(?<![0-9a-z]){re.escape(x.casefold())}(?![0-9a-z])", text)  # noqa: E731
    return next((n for n, text in general_sections().items()
                 if word(n, q) and all(word(k, text.casefold()) for k in keys)), None)


def ask_back(v: dict, lang: str) -> str:
    """The reply when the item differs between series: the series are named, the values are not."""
    if lang == "en":
        return (f"This item ({', '.join(v['differs'])}) has different values in the manuals of different series "
                f"({', '.join(v['series'])}). Please tell me your model.")
    return f"此項（{'、'.join(v['differs'])}）在不同系列的手冊中數值不同（{'、'.join(v['series'])}），請告知您的型號。"


def mark_same(passages: list[dict], v: dict | None) -> list[dict]:
    """The Lookup rows of a series chapter whose key is printed the same in every series it appears in get the label
    [適用：CANopen 手冊各系列相同（DEV、BVP…）] (mvp4.block reads passage['applies']); copies, the rest unchanged."""
    if not v or not v["same"]:
        return passages
    out = []
    for p in passages:
        row = mvp4.lookup_recs().get(p.get("chunk_id") or "") if str(p.get("chunk_id") or "").startswith("L") else None
        hit = [k for k in (row["key"] if row else []) if k in v["same"]]
        if hit and any(x.startswith("series:") for x in scope.passage_scope(p)):
            p = {**p, "applies": f"{scope.shared_name()} 手冊各系列相同（{'、'.join(v['same'][hit[0]])}）"}
        out.append(p)
    return out


def demo() -> None:
    v = verdict("1601h 的 Sub-Index 00h 預設值是多少？")
    assert v and v["differs"] == ["1601h"] and {"DEV", "BVP", "OMSX"} <= set(v["series"]), v
    v = verdict("Guard time（100Ch）的參考值是多少？")
    assert v and not v["differs"] and list(v["same"]) == ["100Ch"], v
    assert verdict("CANopen 心跳出廠預設是開還是關？") is None
    assert compare("04-01")["same"] is None  # product manuals only: not compared
    assert "1601h" in ask_back(verdict("1601h 是什麼"), "zh") and "DEV" in ask_back(verdict("1601h 是什麼"), "en")
    print("series_check demo ok")


if __name__ == "__main__":
    import sys
    if sys.argv[1:]:
        for q in sys.argv[1:]:
            print(json.dumps({"question": q, "verdict": verdict(q), "per_key": {k: compare(k) for k in lookup_v3.keys(q)}},
                             ensure_ascii=False))
    else:
        demo()
