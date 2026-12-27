"""DEXRAG_SHOWLINE=1 (docs/briefs/2026-12-27/swarm15-spec.md, part S): under a reply stands what the manual prints and the reply leaves out, in the
manual's words, with its page. No model is asked and no sentence of the model's is changed. Three cases:
(a) `lines`: the place a kept sentence quotes prints a condition of its value, or a second rating beside it (60 VDC, 100 mA), and the reply has it
nowhere; (b) `lines`: a sentence whose quote is printed was taken out for a number, and others stayed; (c) `about`: the customer says what he does to
the machine, the model says the passages have no answer, and the first of them has a part headed by the function he names.
What is said is compared by numbers and words, so a line in the other language is shown for its numbers or a ban alone."""
from __future__ import annotations

import functools
import json
import os
import re
import unicodedata

import lookup_v3
import mvp4
import retrieve
import show_row

MOST = 3  # lines under one reply
LONG = 160  # characters of one line; a longer place is left out, or (about) cut to its nearest lines
SAYS = {"zh": "手冊這一處印的原文：{text}（{at}）", "en": "The manual prints here: {text} ({at})"}
ws = mvp4.mvp_index.ws


def on() -> bool:
    return os.environ.get("DEXRAG_SHOWLINE") == "1"


# --- what a text says -------------------------------------------------------------------------------------------------------------

_KIND = {"v": r"m?V(?:DC|AC|rms)?|伏特?", "a": r"[mµμ]?A(?:rms|dc)?|安培?|毫安", "w": r"k?W|瓦特?", "ohm": r"[kKM]?(?:Ω|ohms?)|歐姆?", "hz": r"[kKM]?Hz",
         "s": r"[mµμ]?s(?:ec)?|毫?秒", "c": r"°C|℃", "rpm": r"r/min|rpm"}
_QUANTITY = re.compile(r"(?<![A-Za-z0-9_.])(\d[\d,]*(?:\.\d+)?)\s?(?:" + "|".join(f"(?P<{k}>{u})" for k, u in _KIND.items()) + r")(?![A-Za-z0-9])", re.I)
_UNIT = re.compile(r"(?<![A-Za-z])(?:" + "|".join(f"(?P<{k}>{u})" for k, u in _KIND.items()) + r")(?![A-Za-z0-9])")
_CODE = re.compile(r"(?<![A-Za-z0-9])(?:0x[0-9A-Fa-f]+|[0-9][0-9A-Fa-f]*h)(?![A-Za-z0-9])")
_NUMBER = re.compile(r"(?<![A-Za-z0-9_.])\d[\d,]*(?:\.\d+)?")
_WHEN = re.compile(r"時(?![間脈鐘刻])|若|如果|\b(?:when|if|while)\b", re.I)
_BAN = re.compile(r"請勿|切勿|不可|不得|不要(?!求)|勿|(?<![一-鿿])禁止|\b(?:do not|don't|must not|never|not allowed|prohibited)\b", re.I)
_ONLY = re.compile(r"僅|只[有能可在適限]|限(?=於|用)|除非|(?<!read )(?<!write )\bonly\b|\b(?:unless|except)\b", re.I)
_MUST = re.compile(r"必[須需]|須|請(?!勿)|至少|\b(?:must|should|please|required|at least)\b", re.I)
_SEE = re.compile(r"參[閱考照見]|\b(?:refer|see)\b", re.I)
_NO = re.compile(r"不|勿|禁|無法|\b(?:not?|never|cannot)\b|n't", re.I)
_NOTE = re.compile(r"注意|\bnote\b", re.I)  # a remark: what it says is the line, not the words up to the comma
_LIMITS = ((_BAN, _NO), (_ONLY, re.compile(_ONLY.pattern + r"|限|只|唯", re.I)),  # each with how a reply says it
           (_MUST, re.compile(_MUST.pattern + r"|需|應|\bneeds?\b", re.I)), (_NOTE, _NOTE))
_BRACKET = re.compile(r"[(（]([^()（）]*)[)）]")
_OPTION = re.compile(r"\s*\*?\s*(\d+)\s*[:：=]")  # 7: only in speed mode, one choice of a list
_ORDER = re.compile(r"(?<![A-Za-z0-9])[A-Z]{2,}[A-Z0-9]*-[A-Z][A-Z0-9]+")  # EVDR-N045CQ: the order code of one variant
_CHINESE = re.compile(r"[一-鿿]")


def _plain(text: str) -> str:
    return unicodedata.normalize("NFKC", text)


def _numbers(text: str) -> set[float]:
    return {round(float(m[0].replace(",", "")), 9) for m in _NUMBER.finditer(_CODE.sub(" ", _plain(text)))}


def _value(quantity: re.Match) -> float:
    return float(quantity[1].replace(",", ""))


def _has(number: float, said: set[float]) -> bool:
    """1000 ms is 1 s, 2 kHz is 2000 Hz."""
    return any(round(number * k, 9) in said for k in (1, 1000, .001))


def _words(text: str) -> set[str]:
    text = _plain(text)
    return {x.casefold() for x in re.findall(r"[A-Za-z]{3,}", text)} | {text[i:i + 2] for i in range(len(text) - 1) if re.fullmatch(r"[一-鿿]{2}", text[i:i + 2])}


def _variant(text: str, said: str) -> bool:
    """`text` is printed for a variant, and `said` is about another one."""
    codes, asked = (set(_ORDER.findall(_plain(x))) for x in (text, said))
    return bool(codes and asked) and not codes & asked


def _comparable(text: str, said: str) -> bool:
    return bool(_CHINESE.search(text)) == bool(_CHINESE.search(said))


def _unsaid(text: str, said: str) -> bool:
    """Less than two in five of the words of `text` stand in `said`. Never for a text in the other language, whose words cannot be compared."""
    words = _words(text)
    return bool(words) and _comparable(text, said) and 5 * len(words & _words(said)) < 2 * len(words)


def _condition(part: str, sentence: str, said: str) -> bool:
    """`part`, a line of the place `sentence` rests on, limits what the sentence says, and `said`, the reply with the question, does not say so."""
    part, sentence = _plain(part), _plain(sentence)
    values = [m for m in _QUANTITY.finditer(part) if any(m.lastgroup == x.lastgroup and _has(_value(m), {_value(x)}) for x in _QUANTITY.finditer(sentence))]
    if values:
        kinds = {m.lastgroup for m in _UNIT.finditer(sentence)} | {m.lastgroup for m in _QUANTITY.finditer(sentence)}
        if kinds and any(m.lastgroup not in kinds and not _has(_value(m), _numbers(said)) for m in _QUANTITY.finditer(part)):
            return True
        before = part[:values[0].start()]
        if any(_WHEN.search(x) and _unsaid(x, said) for x in re.split(r"[，,；;：:]", before)):
            return True
        if any(len(_words(m[1])) > 1 and _unsaid(m[1], said) for m in _BRACKET.finditer(part) if not _SEE.search(m[1])):
            return True
    if _SEE.search(part) or (code := _OPTION.match(part)) and not _has(float(code[1]), _numbers(sentence)):
        return False
    if _BAN.search(part) and not _NO.search(said):
        return True
    return any(rx.search(x) and _unsaid(x, said) for rx, there in _LIMITS if not there.search(sentence)
               for x in ([part] if rx is _NOTE else re.split(r"[，,。；;：:()（）]", part)))


# --- the place ---------------------------------------------------------------------------------------------------------------------

def _cells(c: dict, k: int) -> list[list[str]]:
    """The cells of a table row, each in its lines; a row that goes on over the page is put together, the line the page break cuts too."""
    at = mvp4._line_rows(c)[k] or ()
    rows = [mvp4.src_lines(c["doc_id"])[i][2] for i in at] if len(at) > 1 else [c["text"].split("\n")[k]]
    halves = [[x.split("<br>") for x in lookup_v3.cells(row)] for row in rows]
    return [functools.reduce(lambda a, b: a if b == a or b == [""] else a[:-1] + [a[-1] + b[0]] + b[1:], cell) for cell in zip(*halves)]


def _parts(quote: str, sentence: str, c: dict) -> list[tuple[str | None, str]]:
    """The place of the quote in its lines, each with what it stands under: of a table row the lines of its cells, under the row's first cells (None
    where two rows print the line, and it does not say which); of text its sentences, under nothing. Only what the quote itself has, of several rows
    those the sentence names, and no line with a remark of the editors, which would need its notice."""
    lines, out, within = c["text"].split("\n"), {}, _close(quote)
    places = show_row.found(quote, c)
    rows = [k for a, b in places for k in range(a, b + 1) if lines[k].startswith("|") and not mvp4.TABLE_SEPARATOR.match(lines[k])]
    for k in rows:
        cells = _cells(c, k)
        if len(rows) > 1 and len({lines[x] for x in rows}) > 1 and ws(" ".join(cells[0])) not in ws(sentence):
            continue
        cells = [x for x in cells if any(x)]
        for n, cell in enumerate(cells[1:], 1):
            label = " ".join(ws(x[0]) for x in cells[:min(n, 2)] if len(x) == 1)
            out |= {x: label if out.get(x, label) == label else None for x in map(str.strip, cell) if x}
    for a, b in places:
        if not lines[a].startswith(("|", "#")):
            out |= {x.strip(): "" for x in re.split(r"(?<=。)|(?<=[a-z]\.)\s+(?=[A-Z])", " ".join(lines[a:b + 1])) if x.strip()}
    return [(label, x) for x, label in out.items() if not retrieve.NOTE_RX.search(x) and (within in (y := _close(x)) or y[:12] in within or y[-12:] in within)]


def _close(text: str) -> str:
    return re.sub(r"\s|<br>", "", _plain(retrieve.opened(text)))


def _from(part: str, sentence: str, question: str, said: str) -> bool:
    """The sentence was made from this line, which has a number the question does not lend or half of its words there, and the reply does not give it."""
    words, said_ = _words(part), _numbers(said)
    return (bool(words) and (bool((_numbers(part) & _numbers(sentence)) - _numbers(question)) or len(words) > 1 and 2 * len(words & _words(sentence)) >= len(words))
            and (any(not _has(n, said_) for n in _numbers(part)) or any(x[0] not in said for x in _CODE.finditer(part)) or _unsaid(part, said)))


def _lost(d: dict, question: str, said: str, c: dict, got: list[dict]) -> list[tuple[str, str]]:
    """What a sentence that was taken out was made from: the row under its column names where that is short, else its lines. None for a pin of a
    connector, which means nothing without the drawing, nor where the editors remarked on the place: what they corrected is not what it prints."""
    if mvp4.connectors(d["text"]) or any(retrieve.NOTE_RX.search(x["quote"]) for x in got):
        return []
    parts = [(label, x) for label, x in _parts(d["quote"], d["text"], c) if label is not None and not _variant(x, d["text"]) and _from(x, d["text"], question, said)]
    if len(got) == 1 and "row" in got[0] and len(got[0]["text"]) <= LONG and _from(got[0]["text"], d["text"], question, said):
        return [("", got[0]["text"].replace("\n　", " ").replace("\n", "｜"))]
    return parts if len(parts) == 1 else []  # several: nothing says which of them the sentence was about


def _notices(text: str, got: list[dict], lg: str) -> list[str]:
    """What any answer that states `text` of these places says with it: another page prints another value. The list of these names one line of a page,
    and its notice may speak of the next one too (100 mA from outside, 25 mA from inside): then it holds for `text`,
    two values or more, all of which it gives."""
    values = lambda x: {re.sub(r"[\s,]", "", m[0]).casefold() for m in _QUANTITY.finditer(_plain(x))}  # noqa: E731
    pages = [(v.get("doc_id", e["doc_id"]), v["page"], e) for e in mvp4.page_conflicts() if "notice" in e and "about" in e for v in e["values"]]
    return ([n for x in got for row in x.get("rows", [x]) for _, n in mvp4.claim_notices(lg, row | {"text": text})]
            + [e["notice"][lg] for x in got for doc, page, e in pages if doc == x["cite"][0] and x["cite"][1] <= page <= x["cite"][2]
               and re.search(e["about"], text, re.I) and len(values(text)) > 1 and values(text) <= values(e["notice"][lg])])


def lines(question: str, ans: dict, chunks: list[dict]) -> list[str]:
    """What stands under an answer: at most one line for each of its sentences, and for each that was taken out for a number alone, with the notices
    it needs; none of the latter when one of them rests on a hand-over table (hr.apply reads the sentences that stayed), and none of a place
    show_row would not show."""
    import infer_scope
    lg, out, shown = mvp4.lang(question), [], []
    said = "\n".join([question, *(x["text"] for x in ans["claims"])])
    lost = [d for d in ans["dropped"] if d["reason"].startswith("number")]
    lost = [] if infer_scope.high_risk_dropped(question, lost, chunks) else lost
    for cl in [*ans["claims"], *lost]:
        c, got = chunks[cl["passage"] - 1], show_row.places(cl, chunks, lg)
        if not got or not all(show_row._for_motor(x, question) and not show_row._elsewhere(question, x) for x in got):
            continue
        if "reason" in cl:
            parts = _lost(cl, question, said, c, got)
        else:
            parts = [(label or "", x) for label, x in _parts(cl["quote"], cl["text"], c) if not _variant(x, cl["text"]) and _condition(x, cl["text"], said)]
        parts = [(label, x) for label, x in parts if not any(_close(y) in _close(x) for y in shown)]
        if not parts:
            continue
        label = parts[-1][0]  # the longest of its row; what stands in another row would read as printed for this one
        parts = [x for x in parts if label.startswith(x[0])]
        rest = [x for _, x in parts if x not in label]
        text = show_row._clean((": " if lg == "en" else "：").join(filter(None, [label, "；".join(x.lstrip("- ").rstrip("。") for x in rest)])), lg).replace("\n", " ")
        if len(text) <= LONG and not (lg == "en" and _CHINESE.search(text)):
            shown += [x for _, x in parts]
            line = SAYS[lg].format(text=text, at=mvp4.where(lg, *(cl.get("cite") or mvp4.cite_of(c, ws(cl["quote"]), cl["text"]))))
            out.append([line, *(n for n in _notices(text, got, lg) if n not in ans["reply"])])
    return list(dict.fromkeys(x for line in out[:MOST] for x in line))


# --- what the customer does to the machine --------------------------------------------------------------------------------------------

_LABEL = re.compile(r"\s*(?:-\s*)?(?:#+\s*)?(?:[\d.]+\s+)*\[\d+\]\s*(.+)")  # [5] FREE 輸入: the part of a section that one function has
_NAME = re.compile(r"[A-Z][A-Z0-9]*(?:\s*[-_]\s*[A-Z0-9]+)*(?![a-z])")


def _names(text: str) -> set[str]:
    """The function and signal names of a text, SPD - OUT as SPD-OUT; two letters are too few."""
    return {x for m in _NAME.finditer(_plain(text)) if len(x := re.sub(r"\s", "", m[0]).replace("_", "-")) > 2}


def _block(question: str, c: dict) -> str | None:
    """The part of the passage headed by a function the question names; of a long one the line nearest to the question, and on to the remarks."""
    lines = c["text"].split("\n")
    heads = {k: _names(m[1]) if (m := _LABEL.fullmatch(x)) else set() for k, x in enumerate(lines) if _LABEL.fullmatch(x) or x.startswith("#")}
    at = [k for k, names in heads.items() if names & _names(question)]
    if len(at) != 1:
        return None
    end = min((k for k in heads if k > at[0]), default=len(lines))
    body = [k for k in range(at[0] + 1, end) if lines[k].strip()]
    if not body or any(lines[k].startswith(("|", "[圖]")) for k in body):
        return None
    if sum(len(lines[k]) for k in body) > LONG:
        asked_ = _words(question)
        near = [max(body, key=lambda k: len(_words(lines[k]) & asked_)), *(k for k in body if _NOTE.match(lines[k].strip()))]
        body = [k for k in body if min(near) <= k <= max(near)]
    return "\n".join(lines[k] for k in body)


def about(question: str, raw: str | None, ans: dict, chunks: list[dict]) -> dict | None:
    """The answer in place of "not found" where the customer says what he does to the machine and the first passage has a part about the function he
    names: that part, printed as show_row prints one. A number alone (I set it to 0) names no function: the row it hits may be of something else.
    None where the model did answer."""
    try:
        if ans["status"] != "abstain" or json.loads(raw)["status"] != "insufficient" or not chunks:
            return None
    except (ValueError, KeyError, TypeError):
        return None
    quote = _block(question, chunks[0])
    place = {"passage": 1, "quote": quote, "text": "", "reason": "about"}
    got = show_row.reply(question, '{"status": "answer"}', ans | {"dropped": [place]}, chunks) if quote else None
    return got and got | {"dropped": ans["dropped"]}
