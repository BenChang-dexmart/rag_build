"""A setting code is never shown with the name of another code (docs/TASKS.md 2026-12-21, M1 X2: the user manual prints
the default 8 = ALM-RST, the spec sheet 5 = FREE, and the model gave each manual the other's name).

No model. The code and the name a checked claim puts together are compared with the options the cited row prints
(0: NC, 5: FREE, 8: ALM-RST ...), or with the rows of its table when the table is the list (| 5 | FREE |). "The default is
<name>" is compared with the code in the row's default column. On a mismatch the model's sentence is not kept: the row's
own code and name are printed, the code alone when the manual prints several names or none for it. Anything the program cannot
read as a pair (a name the manual does not print, a translated name) is left as it was."""
from __future__ import annotations

import re

import lookup_v3
import mvp4
import mvp_index
import retrieve

DIFFER = "setting code and name differ"
SAME_WIDTH = str.maketrans("（）：，；＝「」『』", "():,;=\"\"\"\"")  # one character for one
ITEM = re.compile(r"(?:^|(?<=<br>)|(?<=[\s,;]))(\d+(?:\s*,\s*\d+)*)\s*[:=]\s*")
DEFAULT_HEAD = re.compile(r"default|\bdef\.|預設|初始值|出廠", re.I)
OFFSET = re.compile(r"\+\s*(\d+)\s*:")  # Function value + 200: affects channel M2 only

# a number that is no setting code: part of an identifier (06-03, X2), of a range, a value with its unit, a bit, an axis
CODE = re.compile(r"(?<![A-Za-z0-9_.+~\-軸第])(?<!bit )(?<!axis )(?<!channel )(\d+)(?![0-9A-Za-z_%]|[.\-~]\d|\s*~|\s?(?:[kMG]?(?:bps|baud|Hz)|"
                  + mvp4.UNITS + r")(?![A-Za-z]))", re.I)
_OPEN = r"[\s:=(\"'\-–→]"
_SAYS = (r"(?:對應|相當於|代表|表示|意思|意為|也就是|亦即|即|功能|名稱|選項|執行|稱為|時|則|為|是|的|指|"
         r"\b(?:which|that|it|is|are|means?|meaning|correspond(?:s|ing)?\s+to|refers?\s+to|mapped\s+to|stands\s+for|the|an?|"
         r"function|option|setting|mode|named?|called|selects?|sets?|enables?|performs?|by\s+default|represents?|indicates?|i\.e\.)(?![A-Za-z]))")
_GLOSS = r"(?:(?:(?![不非改若可無])[一-鿿]){1,10}\s*\()?"  # a name explained first: 自由停車（FREE）
CODE_NAME = re.compile(rf"(?:{_OPEN}|{_SAYS})*(?:,\s*{_SAYS}(?:{_OPEN}|{_SAYS})*)?{_GLOSS}")
_NUMBER = (r"(?:即|其|對應|的|設定值|設定編號|設定|編號|代碼|功能碼|選項|值|為|是|"
           r"\b(?:which|with|function|code|value|option|setting|number|the|its|is|no\.?)(?![A-Za-z]))")
NAME_CODE = re.compile(rf"(?:{_OPEN}|{_NUMBER})*(?:,\s*{_NUMBER}(?:{_OPEN}|{_NUMBER})*)?")
DENIED = re.compile(r"(?:不是|並非|而非|非|不為|\bnot|\binstead of|\brather than|\bthan|\bunlike)[\s\"(]*$", re.I)

DEFAULT = re.compile(r"(?<!non-)(?<!非)預設|出廠|初始值|默認|(?<!non-)\bdefaults?\b|\bfactory\b", re.I)
_BREAK = re.compile(r"[,;。\n]|(?<!\bno)\.\s|[改若可不非]|如果|切換[為成到至]|\b(?:change[ds]?|if|when|unless|not|(?-i:can|may)|from)\b|\d\D*\bto\b", re.I)
_AWAY = re.compile(r"(?:從|\b(?:from|no longer|not)\b)[^,;.。]{0,30}$", re.I)  # from the default to FREE
_LINK = re.compile(r"(?:^|值|功能|標示|設定|是|為|:|=|\d|\b(?:is|are|to|as|function|setting|value))[\s\"'(]*(?:the\s+)?"
                   + _GLOSS + "$", re.I)
NAME_DEFAULT = re.compile(r"[\s\"]*\(?\s*(?:(?:是|為|\bis\b)[^,;。\n]{0,30}?|as|by)?\s*(?:the\s+)?(?:factory\s+)?(?:預設|出廠|defaults?\b)"
                          r"(?!\s*(?:值|功能|設定|value|setting|function)*\s*(?:為|是|is|of|:|=|\d))", re.I)
# a simple sentence that opens with the default: By default, X2 is set to FREE / 預設情況下，X2 為 FREE (opening_default)
PARAMETER = re.compile(r"(?<![A-Za-z0-9\-])(?:\d\d-\d\d|\d{4}h|[XY]H?\d+)(?![A-Za-z0-9\-])", re.I)
INPUT = re.compile(r"\binput\s+(?=\d+\b)", re.I)  # input 2 is X2
_UNSURE = re.compile(r"[改若可不非當後除只與和及或而]|如果|\b(?:change[ds]?|if|when|unless|not|no|can|may|from|after|before|until|once|"
                     r"only|except|while|and|or|but)\b", re.I)
_OPENS = [re.compile(
    r"(?:^|[,;:。]|\.\s|\b(?:is|are)\s)\s*(?:(?:by|as|in|at|with|under)\s+)?(?:(?:the|an?)\s+)?(?:factory\s+)?defaults?\b"
    r"(?:\s+(?:settings?|configuration|state|conditions?|function|value)\b)?\s*,?(?P<what>[^,;:.。]{0,60}?)[,\s]"
    r"(?:is|are|(?:(?:is|are)\s+)?(?:set|configured|assigned|mapped|programmed)\s+(?:to|as))\s+(?:the\s+)?[\"'(]*$", re.I), re.compile(
    r"(?:^|[,;:。])(?:[\w\s()\-](?<![一-鿿])|驅動器|系列|參數|的|在|於|依照?|按照?)*(?:預設|出廠|初始值|默認)"
    r"(?:的|之|預設|設定|設置|配置|狀態|狀況|情況|情形|條件|值)*[下時中]?\s*,?(?P<what>[^,;:。]{0,40}?)"
    r"(?:為|是|成|執行|:|=)[\s\"'(]*" + _GLOSS + "$")]
_ENDS = re.compile(r"[\"')]*\s*(?:\([^()]*\))?\s*(?:function|功能)?[\s\"')]*(?:$|[,;。]|\.(?!\d))"
                   r"(?!.*(?:[若當後除只]|如果|\b(?:if|when|unless|after|before|until|once|only|except|while)\b))", re.I | re.S)


def _clean(cell: str) -> str:
    return retrieve.NOTE_RX.sub("", cell).translate(SAME_WIDTH)


def options(cell: str) -> dict[int, list[str]]:
    """Code -> the names a cell prints for it: '0: NC<br>1: START/STOP (FWD)', '0=100K, 1=125K'. Fewer than two: no list.
    A range (1 ~ 10: ...) and an addition (value + 100: ...) are no code."""
    cell, out = _clean(cell), {}
    hits = list(ITEM.finditer(cell))
    for m, after in zip(hits, [*hits[1:], None]):
        if re.search(r"[~+\-–]\s*$", cell[:m.start()]):
            continue
        name = " ".join(cell[m.end():after.start() if after else None].split("<br>")[0].split()).strip(" ,;。*")
        for code in re.findall(r"\d+", m[1]) if name else ():
            if name not in out.setdefault(int(code), []):
                out[int(code)].append(name)
    return out if len(out) > 1 else {}


def _names(opts: dict[int, list[str]]) -> dict[str, set[int]]:
    """Every way to write a name -> its codes: as printed, and without what follows in brackets."""
    out: dict[str, set[int]] = {}
    for code, names in opts.items():
        for name in names:
            for x in {name, name.split("(")[0].strip()}:
                if len(x) > 1:
                    out.setdefault(x.casefold(), set()).add(code)
    return out


def _find(text: str, names: dict[str, set[int]]) -> list[tuple[int, int, set[int]]]:
    """(start, end, codes) of every option name in the text, the longest first; a name inside a longer word is none."""
    out: list[tuple[int, int, set[int]]] = []
    for name in sorted(names, key=len, reverse=True):
        rx = r"\s*".join(map(re.escape, re.findall(r"[^\s/()]+|[/()]", name)))
        rx = r"(?<![A-Za-z0-9_/.\-])" * name[0].isascii() + rx + r"(?![A-Za-z0-9_/]|[.\-][A-Za-z0-9])" * name[-1].isalnum() * name[-1].isascii()
        out += [(m.start(), m.end(), names[name]) for m in re.finditer(rx, text, re.I)
                if not any(m.start() < b and a < m.end() for a, b, _ in out)]
    return sorted(out, key=lambda x: x[:2])


def _ids(text: str) -> set[str]:
    """The parameters and inputs a text names: 06-03, 0602h, X2."""
    return {x.upper() for x in PARAMETER.findall(text)}


class Row:
    """One quoted row: its options, the code in its default column, and its first two cells."""

    def __init__(self, head: list[str], cells: list[str]):
        self.cells = cells
        at, self.options = next(((i, o) for i, x in enumerate(cells) if (o := options(x))), (None, {}))
        given = [_clean(x).strip() for h, x in zip(head, cells) if DEFAULT_HEAD.search(h)]
        self.default = int(given[0]) if len(given) == 1 and re.fullmatch(r"\d+", given[0]) else None
        self.label = [mvp4.row_cell(x) for i, x in enumerate(cells[:2]) if i != at]
        self.ids = _ids(" ".join(x for i, x in enumerate(cells) if i != at and (i < 2 or re.fullmatch(r"\d{4}h", x.strip()))))
        cell = _clean(cells[at]) if at is not None else ""
        self.base = self.default  # the option the default stands for: 202 is option 2 where the cell prints '+ 200:'
        if self.default is not None and self.default not in self.options:
            self.base = next((self.default - int(n) for n in OFFSET.findall(cell) if self.default - int(n) in self.options), None)
        if re.search(r"bit", cell, re.I):
            self.base = None  # a bit field: its default is no option

    def said(self, codes: list[int], default: bool, lg: str) -> str:
        """The row's own words: 06-03（輸入X2功能）：預設 8（ALM-RST）、設定 5（FREE）。"""
        def one(word: str, code: int) -> str:
            names = self.options.get(code, [])
            return f"{word} {code}" + ((f"（{names[0]}）" if lg == "zh" else f" ({names[0]})") if len(names) == 1 else "")
        label = [x for x in self.label if x and (lg == "zh" or not re.search(r"[一-鿿]", x))]
        head = "".join(label[:1] + [f"（{x}）" if lg == "zh" else f" ({x})" for x in label[1:]])
        items = [one("預設" if lg == "zh" else "default", self.default)] if default and self.default is not None else []
        items += [one("設定" if lg == "zh" else "setting", c) for c in codes if not (items and c == self.default)]
        return (head + ("：" if lg == "zh" else ": ")) * bool(head) + ("、" if lg == "zh" else ", ").join(items) + ("。" if lg == "zh" else ".")


def _tables(text: str) -> list[tuple[list[str], list[str]]]:
    """(header line, data lines) of every table of a passage; a Lookup passage has no separator line."""
    out, run = [], []
    for line in [*text.split("\n"), ""]:
        if line.lstrip().startswith("|"):
            run.append(line)
        elif run:
            out.append((run[0], [x for x in run[1:] if not mvp4.TABLE_SEPARATOR.match(x.strip())]))
            run = []
    return out


def quoted(passage: dict, quote: str) -> tuple[list[tuple[list[str], list[str], list[list[str]]]], bool]:
    """([(header, cells, the rows of its table)] of the rows a quote holds, whether that is certain: a piece of a quote
    that stands in several rows is not)."""
    pieces = [x for x in (mvp_index.ws(p) for p in re.split(r"\n|\\n", quote)) if x]
    whole, found, sure = mvp_index.ws(quote.replace("\\n", " ")), [], True
    texts = [passage["text"]] if any(mvp4.has(p, mvp_index.ws(passage["text"])) for p in pieces) else [retrieve.with_printed(passage["text"])]
    lines = [(h, x, rows) for t in texts for h, rows in _tables(t) for x in rows]
    norm = [mvp_index.ws(x) for _, x, _ in lines]
    hit = {i for i, x in enumerate(norm) if mvp4.has(x, whole)}
    for p in pieces:
        got = {i for i, x in enumerate(norm) if mvp4.has(p, x)}
        sure = sure and len({norm[i] for i in got}) < 2
        hit |= got
    for i in sorted(hit):
        h, x, rows = lines[i]
        if norm[i] not in [norm[j] for j in hit if j < i]:
            found.append((lookup_v3.cells(h), lookup_v3.cells(x), [lookup_v3.cells(r) for r in rows]))
    return found, sure


def pairs(text: str, names: dict[str, set[int]], codes: set[int]) -> tuple[list[int], list[int]]:
    """(the codes the text puts with a name, those of them put with the name of another code). A code or a name that also
    stands beside its right partner (ALM-RST 8, FREE 5) is not wrong."""
    said = _find(text, names)
    nums = [(m.start(), m.end(), int(m[1])) for m in CODE.finditer(text) if int(m[1]) in codes
            and not any(a <= m.start() < b for a, b, _ in said) and not DENIED.search(text[:m.start()])]
    alone = len(said) == len(nums) == 1
    linked = []
    for n in said:
        left = next((c for c in reversed(nums) if c[1] <= n[0]), None)
        right = next((c for c in nums if c[0] >= n[1]), None)
        between = text[left[1]:n[0]] if left else None
        if left and (CODE_NAME.fullmatch(between) or alone and re.fullmatch(r"\s*,\s*", between)):
            linked.append((left, n))
        if right and NAME_CODE.fullmatch(text[n[1]:right[0]]) and not DENIED.search(text[:n[0]]):
            linked.append((right, n))
    good = [(c, n) for c, n in linked if c[2] in n[2]]
    bad = [(c, n) for c, n in linked if c[2] not in n[2] and not any(c == x or n == y for x, y in good)]
    return list(dict.fromkeys(c[2] for c, _ in sorted(good + bad))), list(dict.fromkeys(c[2] for c, _ in bad))


def defaults(text: str, names: dict[str, set[int]]) -> list[set[int]]:
    """The codes of every name the text gives as the default."""
    said, out, end = _find(text, names), [], None
    for a, b, codes in said:
        d = next((m for m in reversed(list(DEFAULT.finditer(text, 0, a)))), None)
        between = text[d.end():a] if d else ","
        before = (not _BREAK.search(between) and not _AWAY.search(text[:d.start()]) and len(between) <= 80 and _LINK.search(between)
                  and len(CODE.findall(between)) < 2 and not any(d.end() <= x < a for x, *_ in said))
        after = NAME_DEFAULT.match(text, b)
        listed = end is not None and re.fullmatch(r"\s*(?:[,、]|與|和|及|(?:,\s*)?and\b)\s*", text[end:a])  # X1 and X2 are CCW/CW and ALM-RST
        if before or listed or after and not _BREAK.search(after[0]) and not DENIED.search(text[:a]):
            out.append(codes)
            end = b
    return out


def opening_default(text: str, names: dict[str, set[int]], row: Row) -> list[set[int]]:
    """The codes of the name a simple sentence gives as the default of the row in words defaults() does not follow (a comma,
    'X2 is set to'). Simple: one option name in the whole text, no number but parameter and input identifiers, all of them
    the row's own, nothing conditional. Any other sentence says nothing here."""
    said = _find(text, names)
    if len(said) != 1:
        return []
    a, b, codes = said[0]
    head, tail = text[:a], text[b:]
    m = next((m for rx in _OPENS if (m := rx.search(head))), None)
    if not m or _UNSURE.search(head) or not _ENDS.match(tail) or CODE.search(head) or CODE.search(tail):
        return []
    given = _ids(f"{head} {tail}")
    what = re.sub(r"^\s*(?:(?:of|for|the)\s+|的)*", "", m["what"]).strip().casefold()
    return [codes] if given <= row.ids and (given or what in [x.split("(")[0].strip().casefold() for x in row.label if x]) else []


def fix(claim: dict, passage: dict) -> str | None:
    """Corrects claim['text'] when it puts a code or the default with another code's name (its quote becomes the whole row).
    A reason to drop the claim when the quote does not say which row it is from; None otherwise. A claim that takes its
    numbers from another line (quote_extra) and does not name the quoted row is left as it was."""
    if not isinstance(claim.get("quote"), str) or claim.get("row"):
        return None
    text = INPUT.sub("X", claim["text"].translate(SAME_WIDTH))
    found, sure = quoted(passage, claim["quote"])
    if extra := claim.get("quote_extra"):  # a line with the claim's numbers: check the quoted row when it is that line, or the claim names it
        found, sure = [f for f in found if mvp_index.ws(" ".join(f[1])) == extra
                       or (own := mvp4.row_cell("".join(f[1][:1])).split(" ")[0]) and own in text], True
    rows = [r for h, x, _ in found if (r := Row(h, x)).options]
    lg = mvp4.written(claim["text"])
    if not rows:
        return _table_list(claim, text, found) if sure else None
    if not sure and len(named := [r for r in rows if r.label and r.label[0].split(" ")[0] in text]) == 1:
        rows, sure = named, True
    results = []
    for r in rows:
        names = _names(r.options)
        put, bad = pairs(text, names, set(r.options))
        stated = defaults(text, names) or opening_default(text, names, r) if r.base is not None else []
        wrong = bool(stated) and not any(r.base in codes for codes in stated)
        if r.base is not None and (more := _ids(text) - r.ids):  # another parameter is named too: its default is not this row's to judge
            own = any(r.base in codes for *_, codes in _find(text, names))
            wrong = wrong and not own and str(r.default) not in CODE.findall(text)
            if bad and own:  # nor is its setting, unless its own row, on the same page, prints another name as well
                rest = [o for h, xs in _tables(passage["text"]) for x in xs if (o := Row(lookup_v3.cells(h), lookup_v3.cells(x))).options and o.ids & more]
                bad = bad if rest and all(pairs(text, _names(o.options), set(o.options))[1] for o in rest) else []
        results.append((r, put, bool(bad) or wrong, wrong))
    if not all(bad for _, _, bad, _ in results):  # one of the quoted rows prints what the claim says
        return None
    if not sure:
        return DIFFER
    said = [r.said(put, wrong or bool(DEFAULT.search(text)), lg) for r, put, _, wrong in results]
    condition = claim.get("condition") or ""
    claim["text"] = (condition + ("：" if lg == "zh" else ": ")) * bool(condition) + ("" if lg == "zh" else " ").join(said)
    if len(rows) == 1:  # the evidence shown must hold the code now given
        claim["quote"] = "| " + " | ".join(rows[0].cells) + " |"
        claim.pop("quote_extra", None)
    return None


def _table_list(claim: dict, text: str, found: list) -> str | None:
    """The table is the list: | 5 | FREE | ... under | 1 | START/STOP |. The claim gives a quoted row's code the name of
    another row -> that row's code and name as printed."""
    for head, cells, table in found:
        listed = [x for x in table if len(x) > 1 and re.fullmatch(r"\d+", x[0]) and re.search(r"[^\W\d_]", x[1])]
        if len(listed) < 2 or cells not in listed:
            continue
        opts: dict[int, list[str]] = {}
        for x in listed:
            opts.setdefault(int(x[0]), []).append(" ".join(_clean(x[1]).replace("<br>", " ").split()))
        own = " ".join(map(_clean, cells)).casefold()
        names = {n: c for n, c in _names(opts).items() if int(cells[0]) in c or n not in own}
        if int(cells[0]) in pairs(text, names, set(opts))[1]:
            lg = mvp4.written(claim["text"])
            claim["text"] = "; ".join(f"{h}: {mvp4.row_cell(x)}" if h else mvp4.row_cell(x) for h, x in zip(head[:2], cells[:2])) + ("。" if lg == "zh" else ".")
            return None
    return None
