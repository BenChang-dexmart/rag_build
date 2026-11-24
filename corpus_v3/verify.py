#!/usr/bin/env python3
"""corpus_v3 checks (decision 22: engineering's 27 drive manuals, zh + en, figures to text). Exit 1 on any FAIL.

Extends corpus_v2/verify.py. Compares every cleaned source corpus_v3/src/<doc_id>.md page by page with the PDF text
layer (poppler), using the per-document gate files that gen_gates.py writes to gates/<doc_id>/:
  layout.json    body crop (running header/footer band) and the header/footer lines
  figures.json   figure boxes per page (docling pictures), raster flag, the PDF words in each box, exclusion boxes
  tables.json    tables per page with column counts; C8 enforces the number of "check": true tables per page
  headings.json  expected headings (PDF outline, else TOC pages, else none with a reason)
plus waivers/<doc_id>.json (Claude-owned): [{"check": "C3", "page": 12, "match": "<substring>", "reason": "..."}];
a failure matching a waiver prints WAIVED and does not fail.

Figures (decision 22 item 3): body text excludes figure text (a word whose centre lies in a figure box and in none of
the page's exclusion boxes); figure output lives in tagged blocks

  <!-- fig doc_id=<doc> page=<N> id=pN-fK kind=dimension|wiring|waveform|other -->
  [圖] <caption>
  (optional table / lines extracted from the figure)
  <!-- /fig -->

Body checks C3/C4/C7(body)/C9/C10 skip block content. C11: every number, ASCII token (len >= 2) and CJK label (table
header rows: numbers only) of a vector figure block must be printed inside that figure's box (same page; whole
numbers/tokens, split label fragments joined); raster figure blocks must carry the same multiset of
numbers as figs/<doc>/<id>.read2.json (an independent second read). C12: every gate figure has a block.
Fact-4: a dimension table's `[判讀]` first cell is exempt from label provenance;
all numbers, including numbers in that cell, still undergo the original C11 check.
Data-Fix-1 (2026-11-24): C13 cleaning (raw layout text, split values, continued cells as paragraphs), per doc;
C14 manual pairs (zh/en addresses, synced 原印 corrections, defaults across manuals), in the all-docs run or --pairs.
Usage: python3 corpus_v3/verify.py [doc_id ...]  |  python3 corpus_v3/verify.py --show <doc_id> <page>
       python3 corpus_v3/verify.py --pairs
"""
import collections
import functools
import html
import itertools
import json
import re
import subprocess
import sys
import tempfile
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAG = HERE.parent
sys.path.insert(0, str(RAG))

DOCS = json.loads((HERE / "docs.json").read_text(encoding="utf-8"))["docs"]
DOCS_BASE = HERE  # docs.json paths are relative to this
SRC, GATES, WAIVERS, FIGS = HERE / "src", HERE / "gates", HERE / "waivers", HERE / "figs"  # tests may repoint these

WORD = re.compile(r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">(.*?)</word>')
GLYPHS = set("①②③④⑤⑥○×□◇")  # what the glyph table maps PUA characters to: always allowed in cleaned text
SYMBOLS = set("℃°Ωμµ±~～×≦≧≤≥²³¼½①②③④⑤⑥⑦⑧⑨⑩□◇○●■→−%％")
MARK = re.compile(r"^<!-- page (\d+) -->$")
FIG_OPEN = re.compile(r"^<!-- fig doc_id=(\S+) page=(\d+) id=(p\d+-f\d+) kind=(dimension|wiring|waveform|other) -->$")
FIG_CLOSE = "<!-- /fig -->"
# one TOC line: title, a dot (or ellipsis) leader, the printed page number
TOC_LINE = re.compile(r"^(?P<title>\S.*?)\s*(?:\.{3,}|…{2,}|\. ?\. ?\.(?: ?\.)*)\s*(?P<page>\d+)\s*$")
TOC_WORDS = {"目次", "目錄", "目录", "contents", "tableofcontents", "tableofcontent"}
# on TOC pages only: a numbered entry ending in its page number with short or no leader (`4.3.1 Title (DATAn)33`)
TOC_ENTRY = re.compile(r"^\d+(?:\.\d+)*\.?\s+\S.*?\D\s*(?:\.\s?)*\s*\d{1,3}$")
NUM_HEAD = re.compile(r"^(\d+(?:\.\d+)*)\.?(?:\s|$)")
UNCERTAIN = re.compile(r"\[(?:(?:待確認|來源遮擋|手冊不一致|手冊疑似錯誤|中英版不一致)[:：]|原印 |截圖印 |依新版規格書 )[^\]]*\]")  # CONFIRM pass 1 (2026-11-01): obscured source, in-manual inconsistency; operator 2026-11-23: "[原印 …，依 … 修正]" marks a corrected misprint; "[截圖印 …]" / "[依新版規格書 …]" are operator rulings (e8c6c8e, same alternatives as retrieve.NOTE_RX)
NUMBER = re.compile(r"\d+(?:[.,]\d+)*")
SEP = re.compile(r"^\|(\s*:?-{3,}:?\s*\|)+$")
FORBIDDEN = [re.compile(p) for p in (r"Page \d+ of \d+", r"\.{4,}", r"[-]", r"<!--(?! page \d+ -->)", r"\t")]
LIGATURES = str.maketrans({"ﬀ": "ff", "ﬁ": "fi", "ﬂ": "fl", "ﬃ": "ffi", "ﬄ": "ffl", "ﬅ": "st", "ﬆ": "st"})
QUOTES = str.maketrans({"‘": "'", "’": "'", "‚": "'", "‛": "'", "“": '"', "”": '"', "„": '"', "′": "'", "″": '"'})


def clean(t: str) -> str:
    """PUA glyphs out, NFC, ligatures spelled out (never blanket NFKC: it would turn ① into 1 and ℃ into °C)."""
    return unicodedata.normalize("NFC", re.sub(r"[-]", "", t)).translate(LIGATURES)


def fold(s: str) -> str:
    """Word compare form (C9, C11 only): straight quotes, case-insensitive."""
    return s.translate(QUOTES).casefold()


def squash(s: str) -> str:
    return re.sub(r"\s", "", s)


def pools(text: str) -> tuple[str, str]:
    """Flat compare pools of a PDF text: as printed, and with line-end hyphenation joined (`commu-\\nnication`)."""
    return squash(fold(text)), squash(fold(re.sub(r"(?<=[A-Za-z])-[ \t]*\n\s*(?=[a-z])", "", text)))


def found(x: str, pool: tuple[str, str]) -> bool:
    x = squash(fold(x))
    return x in pool[0] or x in pool[1]


def pdf_path(doc: str) -> Path:
    return (DOCS_BASE / DOCS[doc]["source_pdf"]).resolve()


@functools.lru_cache(maxsize=None)
def gate(doc: str, name: str) -> dict:
    return json.loads((GATES / doc / name).read_text(encoding="utf-8"))


@functools.lru_cache(maxsize=4096)
def bbox_words(pdf: Path, p: int) -> tuple:
    """((text, x0, y0, x1, y1, line_no), ...) of page p in reading order (pdftotext -bbox-layout, pt, top-left)."""
    xml = subprocess.run(["pdftotext", "-bbox-layout", "-enc", "UTF-8", "-f", str(p), "-l", str(p), str(pdf), "-"],
                         capture_output=True, text=True, check=True).stdout
    out = []
    for n, line in enumerate(re.findall(r"<line [^>]*>(.*?)</line>", xml, re.S)):
        for x0, y0, x1, y1, w in WORD.findall(line):
            out.append((unicodedata.normalize("NFC", html.unescape(w)), float(x0), float(y0), float(x1), float(y1), n))
    return tuple(out)


def raw_text(pdf: Path, p: int, crop=None) -> str:
    """pdftotext -raw keeps each TOC entry on its own line (-bbox-layout joins TOC columns)."""
    cmd = ["pdftotext", "-raw", "-enc", "UTF-8", "-f", str(p), "-l", str(p)]
    if crop:
        cmd += ["-x", "0", "-y", str(crop[0]), "-W", "1000", "-H", str(crop[1] - crop[0])]
    return clean(subprocess.run(cmd + [str(pdf), "-"], capture_output=True, text=True, check=True).stdout)


def inside(cx: float, cy: float, b) -> bool:
    return b[0] <= cx <= b[2] and b[1] <= cy <= b[3]


def figure_boxes(doc: str, p: int) -> tuple[list, list]:
    """(figure boxes, exclusion boxes) of page p. A word is figure text when it lies wholly in a figure box (a word on
    the box edge, e.g. a heading the box clips, stays body text) and its centre is in no exclusion box (docling table
    boxes and top-level text items that docling did not put inside the picture)."""
    pg = gate(doc, "figures.json")["pages"].get(str(p), {})
    return [f["bbox"] for f in pg.get("figures", [])], pg.get("exclude", [])


def is_fig(w, boxes) -> bool:
    cx, cy = (w[1] + w[3]) / 2, (w[2] + w[4]) / 2
    within = lambda b: b[0] - .5 <= w[1] and w[3] <= b[2] + .5 and b[1] - .5 <= w[2] and w[4] <= b[3] + .5
    return any(map(within, boxes[0])) and not any(inside(cx, cy, b) for b in boxes[1])


def page_text(pdf: Path, p: int, boxes, crop=None) -> tuple[str, str]:
    """(text outside figures, text inside figures) of page p, one PDF text line per line; with crop, only words whose
    centre y is in the body band."""
    out, fig = collections.defaultdict(list), collections.defaultdict(list)
    for w in bbox_words(pdf, p):
        if crop and not crop[0] <= (w[2] + w[4]) / 2 <= crop[1]:
            continue
        (fig if is_fig(w, boxes) else out)[w[5]].append(w[0])
    lines = sorted(set(out) | set(fig))
    return clean("\n".join(" ".join(out[n]) for n in lines)), clean("\n".join(" ".join(fig[n]) for n in lines))


def page_words(pdf: Path, p: int, boxes, crop=None) -> list:
    """Words outside figures as (text, x0, y0, x1, y1); PUA glyphs kept (C10 maps ○/× to them)."""
    return [w[:5] for w in bbox_words(pdf, p)
            if not (crop and not crop[0] <= (w[2] + w[4]) / 2 <= crop[1]) and not is_fig(w, boxes)]


TOKEN = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9.\-_+/:]*[A-Za-z0-9])?")
CJK = re.compile(r"[㐀-鿿]{2,}")
ALT = {"○": ("O", ""), "×": ("X", "")}  # cleaned glyph -> what the text layer prints


def cjk_ok(run: str, pool: str) -> bool:
    """True if the CJK run splits into pieces printed in pool; inner pieces need >= 2 chars (a cell wrapped onto
    several PDF lines reads as several pieces), the first and last piece may be 1 char."""
    n, ok = len(run), [True] + [False] * len(run)
    for j in range(1, n + 1):
        ok[j] = any(ok[i] and run[i:j] in pool and (j - i >= 2 or i == 0 or j == n) for i in range(j))
    return ok[n]


def c10_table(t: list, words: list, repeated: bool = False) -> list:
    """Cell order: place each cell's tokens on the page; every token must sit under its own column.
    Only tokens found exactly once inside the table's area and its row band are used, so ambiguous cells are
    skipped rather than guessed. Data-row tokens that match a word in the header row's band are ignored (a vertical
    label printed as single characters would otherwise match a header cell, ELV p34). Returns problems as strings."""
    rows = [cells(r) for i, r in enumerate(t) if i != 1][1 if repeated else 0:]  # R6f repeated header: not printed here
    def toks(c):  # short cells only (values, codes, model names); long text cells and flattened headers are skipped
        xs = [x for x in re.split(r"\s+|<br>", c) if x]
        return [] if " / " in c or len(xs) > 3 else [x for x in xs if len(x) >= 2 or x in ALT]
    index = collections.defaultdict(list)
    for w in words:
        index[w[0]].append(w)
    cands = lambda tok: [w for alt in ALT.get(tok, (tok,)) for w in index.get(alt, [])]
    uniq = [cands(x)[0] for r in rows for c in r for x in toks(c) if x not in ALT and len(cands(x)) == 1]
    if len(uniq) < 3:
        return []
    x0, x1 = min(w[1] for w in uniq) - 30, max(w[3] for w in uniq) + 30
    y0, y1 = min(w[2] for w in uniq) - 40, max(w[2] for w in uniq) + 15
    inside_t = lambda w: x0 <= w[1] <= x1 and y0 <= w[2] <= y1
    heads = lambda c: {ln.split()[0] for ln in c.split("<br>") if ln.split()}  # first word of each cell line
    placed, band0 = [], None  # placed: (row, col, token x, cell)
    for ri, r in enumerate(rows):
        mine = collections.Counter(x for c in set(r) for x in set(toks(c)))
        hits = [(ci, x, w) for ci, c in enumerate(r) for x in toks(c) if mine[x] == 1
                for w in cands(x) if inside_t(w) and (x in ALT or sum(map(inside_t, cands(x))) == 1)]
        if ri and band0 is not None:
            hits = [h for h in hits if abs(h[2][2] - band0) > 11]
        if not hits:
            continue
        band = max({round(w[2]) for _, _, w in hits}, key=lambda y: len({ci for ci, _, w in hits if abs(w[2] - y) <= 11}))
        if ri == 0:
            band0 = band
        for ci, c in enumerate(r):
            for x in toks(c):
                ws = [w for cj, xx, w in hits if cj == ci and xx == x and abs(w[2] - band) <= 11]
                if len(ws) == 1 and x in heads(c):  # only the first word of each cell line marks the column
                    placed.append((ri, ci, ws[0][1], c))
    first = {}
    for ri, ci, x, c in placed:  # a cell's left edge: its leftmost placed token
        first[ri, ci] = min(x, first.get((ri, ci), x))
    seen = collections.defaultdict(list)
    for (ri, ci), x in first.items():
        seen[ci].append(x)
    cols = {ci: [x for x in v if sum(abs(x - y) <= 15 for y in v) >= 2] or v for ci, v in seen.items()}
    dist = lambda ci, x: min(abs(x - y) for y in cols[ci])
    bad = set()
    for ri, ci, x, c in placed:
        near = min(cols, key=lambda k: dist(k, x))
        same_text = c in [rows[ri][k] for k in range(len(rows[ri])) if k != ci]  # value copied across columns (R6a)
        if near != ci and dist(near, x) + 15 < dist(ci, x) and not same_text:
            bad.add(f"row {ri + 1} col {ci + 1} {c[:30]!r} printed under column {near + 1}")
    return sorted(bad)


def n_pages(pdf: Path) -> int:
    out = subprocess.run(["pdfinfo", str(pdf)], capture_output=True, text=True, check=True).stdout
    return int(re.search(r"^Pages:\s+(\d+)", out, re.M)[1])


def counted(s: str) -> collections.Counter:
    return collections.Counter(c for c in s if c.isalnum() or c in SYMBOLS)


def cells(row: str) -> list[str]:
    return [c.strip() for c in re.split(r"(?<!\\)\|", row.strip())[1:-1]]


def split_pages(src: Path) -> dict[int, list[str]]:
    pages, cur = {}, None
    for ln in clean_md(src.read_text(encoding="utf-8")).split("\n"):
        m = MARK.match(ln.strip())
        if m:
            cur = int(m[1])
            pages[cur] = []
        elif cur is not None:
            pages[cur].append(ln)
    return pages


def clean_md(t: str) -> str:
    return unicodedata.normalize("NFC", t).translate(LIGATURES)


def split_figs(lines: list[str]) -> tuple[list[str], list[dict], list[str]]:
    """(body lines, fig blocks, problems). A block: {doc, page, id, kind, lines (between the markers)}."""
    body, blocks, bad, cur = [], [], [], None
    for ln in lines:
        s = ln.strip()
        m = FIG_OPEN.match(s)
        if m:
            if cur is not None:
                bad.append(f"fig block {cur['id']} not closed before {s[:50]!r}")
            cur = {"doc": m[1], "page": int(m[2]), "id": m[3], "kind": m[4], "lines": []}
            blocks.append(cur)
        elif s == FIG_CLOSE:
            if cur is None:
                bad.append("fig close marker without an open marker")
            cur = None
        elif s.startswith("<!-- fig") or s.startswith("<!-- /fig"):
            bad.append(f"bad fig marker {s[:70]!r}")
        elif cur is not None:
            cur["lines"].append(ln)
        else:
            body.append(ln)
    if cur is not None:
        bad.append(f"fig block {cur['id']} not closed at the end of the page")
    return body, blocks, bad


def tables_of(lines: list[str]) -> list[list[str]]:
    tables, cur = [], []
    for ln in lines + [""]:
        if ln.startswith("|"):
            cur.append(ln)
        elif cur:
            tables.append(cur)
            cur = []
    return tables


RAW_LAYOUT = re.compile(r"\S {4,}\S.*?\S {4,}\S")  # pdftotext -layout columns: two runs of 4+ spaces in one line
# a table cell that is one value split by the text layer's letter spacing: 63 00, 8 5, S /D/P, 0 61 Ch
SPLIT_CELL = re.compile(r"\d{1,3} \d{1,3}|[A-Z] /[A-Z](?:/[A-Z])*|[0-9A-F]{1,3} [0-9A-F]{1,3}(?: ?[0-9A-F]{1,2})?h")
# text at the top of a page that continues the last table cell of the page before (option lists, bit lists, a lone
# header word of a two-row header); example titles ("Response", "範例 2") are not matched
CONT_TEXT = re.compile(r"^(?:\d+\s*=|bit\s*\d|.*<br>|(?:register|寄存器|暫存器)\s*\(hex\)$)", re.I)


def check_clean(p: int, lines: list[str], before: list[str]) -> list[str]:
    """C13 (Data-Fix-1, audit DA-01/DA-06): body text pasted from pdftotext -layout, a table cell holding one value
    split by a space, and a cell continued at the top of page p written as a paragraph between two tables (`before`:
    the body lines of page p-1)."""
    out = []
    for ln in lines:
        if ln.startswith("|"):
            out += [f"C13 p{p}: value split by a space: {c[:40]!r}" for c in cells(ln)
                    if SPLIT_CELL.fullmatch(UNCERTAIN.sub("", c).strip())]
        elif RAW_LAYOUT.search(ln):
            out.append(f"C13 p{p}: raw layout text (2+ runs of 4+ spaces): {ln.strip()[:60]!r}")
    last = next((x for x in reversed(before) if x.strip()), "")
    top = list(itertools.takewhile(lambda x: not x.startswith(("|", "#")), lines))
    if last.startswith("|") and len(top) < len(lines) and lines[len(top)].startswith("|"):
        out += [f"C13 p{p}: cell text continued from p{p - 1} written as a paragraph: {x.strip()[:60]!r}"
                for x in top if x.strip() and CONT_TEXT.match(x.strip())]
    return out


def check_pairs() -> list[str]:
    """C14 (Data-Fix-1, audit DA-02/DA-21), over the Lookup-2 rows of manual pairs:
    (a) zh/en, same parameter key: the register addresses conflict (neither side's set holds the other's) and no
        [中英版不一致] note records it;
    (b) zh/en: one side corrects a printed address X (`Y[原印 X，…]`) and the other side, on a row with the same
        parameter key (or keyed by X when the corrected row has no parameter key), still prints X with no 原印 note;
    (c) zh/en and user manual vs communication manual: the same key has two different plain-number defaults and
        neither row carries a [手冊不一致] / [中英版不一致] note."""
    sys.path.insert(0, str(RAG))
    import lookup_v3  # noqa: E402
    note = re.compile(r"\[[^\]]*\]")
    hexa = re.compile(r"(?<![0-9A-Za-z])([0-9A-F]{4})h(?![0-9A-Za-z])")
    param = re.compile(r"^\d{2}-\d{2}$")
    lang_pairs = [("bvp-com-zh", "bvp-com-en"), ("dev-com-zh", "dev-com-en"), ("dev-um-zh", "dev-um-en"),
                  ("m1-um-zh", "m1-um-en"), ("canopen-zh", "canopen-en")]
    manual_pairs = [("dev-um-zh", "dev-com-zh"), ("dev-um-en", "dev-com-en")]
    recs = [r for r in lookup_v3.build() if r["kind"] == "table" and not r["cont"]]
    by: dict = collections.defaultdict(lambda: collections.defaultdict(list))
    for r in recs:
        for k in r["key"]:
            by[r["doc_id"]][k].append(r)
    desc = re.compile(r"description|描述|說明|內容|function|功能", re.I)
    dflt = re.compile(r"default|預設|初始|出廠", re.I)

    def addrs(r):
        return {m for j, c in enumerate(r["row"]) if j < len(r["header"]) and not desc.search(r["header"][j])
                for m in hexa.findall(note.sub("", c))}

    def default(r):
        j = next((j for j, h in enumerate(r["header"]) if dflt.search(h)), None)
        v = re.sub(r"[\s,]|<br>", "", note.sub("", r["row"][j])) if j is not None and j < len(r["row"]) else ""
        return v if re.fullmatch(r"-?\d+(?:\.\d+)?", v) else None

    def flagged(r, *kinds):
        return any(f"[{k}" in c for c in r["row"] for k in kinds)

    fails = []
    for a, b in lang_pairs:
        for k in sorted(set(by[a]) & set(by[b])):
            ra, rb = by[a][k], by[b][k]
            if not param.match(k) or len(ra) != 1 or len(rb) != 1 or k != ra[0]["key"][0] or k != rb[0]["key"][0]:
                continue
            x, y = addrs(ra[0]), addrs(rb[0])
            if x - y and y - x and not flagged(ra[0], "中英版不一致") and not flagged(rb[0], "中英版不一致"):
                fails.append(f"C14 {a} p{ra[0]['page']} / {b} p{rb[0]['page']}: {k} register addresses differ: "
                             f"{sorted(x)} vs {sorted(y)}")
        for s, o in ((a, b), (b, a)):
            for r in (r for rs in by[s].values() for r in rs):
                for c in r["row"]:
                    for m in re.finditer(r"\[原印 ([^\]，,]*)", c):
                        for x in set(hexa.findall(m[1])) - set(hexa.findall(note.sub("", c))):  # changed values only
                            pk = [k for k in r["key"] if param.match(k)]
                            others = {id(q): q for k in (pk or [f"{x}h"]) for q in by[o].get(k, [])}.values()
                            for q in others:
                                bad = [d for d in q["row"] if x in hexa.findall(note.sub("", d)) and "[原印" not in d]
                                if bad:
                                    fails.append(f"C14 {s} p{r['page']} corrects {x}h, {o} p{q['page']} still prints it: "
                                                 f"{bad[0][:50]!r}")
    for a, b in lang_pairs + manual_pairs:
        for k in sorted(set(by[a]) & set(by[b])):
            ra, rb = by[a][k], by[b][k]
            if len(ra) != 1 or len(rb) != 1 or k != ra[0]["key"][0] or k != rb[0]["key"][0]:
                continue
            x, y = default(ra[0]), default(rb[0])
            if x and y and x != y and not any(flagged(r, "手冊不一致", "中英版不一致") for r in (ra[0], rb[0])):
                fails.append(f"C14 {a} p{ra[0]['page']} / {b} p{rb[0]['page']}: {k} default {x} vs {y} with no "
                             f"[手冊不一致] note")
    return sorted(set(fails))


def interpreted_labels_out(lines: list[str], kind: str) -> list[str]:
    """Fact-4 exempts only marked first cells of two-column dimension tables.

    Called for the label check only, after the unchanged number check. Markers
    in values, plain text, other tables and other figure kinds confer no waiver.
    """
    if kind != "dimension":
        return lines
    out, dimension_table = [], False
    for i, ln in enumerate(lines):
        if i + 1 < len(lines) and SEP.match(lines[i + 1].strip()):
            dimension_table = tuple(cells(ln)) in {("Dimension", "Value"), ("尺寸", "值")}
        elif not ln.startswith("|"):
            dimension_table = False
        elif dimension_table and len(cells(ln)) == 2 and cells(ln)[0].startswith("[判讀]"):
            ln = re.sub(r"^(\|)[^|]*(\|)", r"\1 \2", ln, count=1)
        out.append(ln)
    return out


def check_fig_block(doc: str, p: int, b: dict, figs: dict, here: str, heads: list, fails: list) -> None:
    """C7 (block shape, caption) and C11 (block content) for one fig block of page p."""
    content = [ln for ln in b["lines"] if ln.strip()]
    if b["doc"] != doc or b["page"] != p:
        fails.append(f"C7 p{p}: fig block {b['id']} says doc_id={b['doc']} page={b['page']}")
    if b["id"] not in figs:
        fails.append(f"C7 p{p}: fig block id {b['id']} is not a figure of this page in gates figures.json")
    if not content or not re.match(r"^\[圖\] \S", content[0]):
        fails.append(f"C7 p{p}: fig block {b['id']} must start with `[圖] <caption>`")
        return
    cap = content[0][4:].strip()
    if squash(cap) not in here and cap not in {h[2] for h in heads}:
        fails.append(f"C7 p{p}: figure caption is not printed on the page nor a heading above: {content[0][:60]!r}")
    rest = [ln for ln in content[1:] if not SEP.match(ln.strip())]
    for ln in rest:
        if ln.startswith("[圖") or ln.startswith("#"):
            fails.append(f"C7 p{p}: fig block {b['id']}: second caption or heading inside a block: {ln[:60]!r}")
    fig = figs.get(b["id"])
    if not fig:
        return
    text = UNCERTAIN.sub("", "\n".join(rest)).replace("<br>", " ").replace("\\|", " ")
    if fig["raster"]:  # no text layer: two independent reads must agree on the numbers
        r2 = FIGS / doc / f"{b['id']}.read2.json"
        want = collections.Counter(NUMBER.findall(text))
        if not r2.exists():
            if want:
                fails.append(f"C11 p{p}: raster figure {b['id']} carries values but figs/{doc}/{b['id']}.read2.json is missing")
            return
        got = collections.Counter(n for s in json.loads(r2.read_text(encoding="utf-8")) for n in NUMBER.findall(str(s)))
        if want != got:
            fails.append(f"C11 p{p}: raster figure {b['id']}: numbers differ from the second read: block only "
                         f"{sorted((want - got).elements())[:12]}, read2 only {sorted((got - want).elements())[:12]}")
        return
    nums, toks, raw = fig_vocab(fig["words"])
    r2 = FIGS / doc / f"{b['id']}.read2.json"
    if r2.exists():  # vector figure whose labels are partly outlines (no text layer): an independent read covers them
        extra = [str(s) for s in json.loads(r2.read_text(encoding="utf-8"))]
        n2, t2, raw2 = fig_vocab([[s, 0, i * 20, 1, i * 20 + 10] for i, s in enumerate(extra)])
        nums, toks, raw = nums | n2, toks | t2, raw + "\n" + raw2
    for x in sorted(set(NUMBER.findall(text))):
        if x not in nums:
            fails.append(f"C11 p{p}: number {x!r} in fig block {b['id']} is not printed in that figure")
    # labels: table header rows may name the columns (`尺寸`, `Pin`), so only the other lines' words are checked
    labelled_rest = [ln for ln in interpreted_labels_out(content[1:], b["kind"])
                     if not SEP.match(ln.strip())]
    heads = {t[0] for t in tables_of(labelled_rest + [""]) if t}
    body = UNCERTAIN.sub("", "\n".join(ln for ln in labelled_rest if ln not in heads)).replace("<br>", " ").replace("\\|", " ")
    for x in sorted({x for x in TOKEN.findall(body) if len(x) >= 2 and x.isascii() and not x.isdigit()}):
        if fold(x) not in toks:
            fails.append(f"C11 p{p}: token {x!r} in fig block {b['id']} is not printed in that figure")
    for run in sorted(set(CJK.findall(body))):
        if not cjk_ok(run, raw):
            fails.append(f"C11 p{p}: text {run!r} in fig block {b['id']} is not printed in that figure")


def fig_vocab(words: list) -> tuple[set, set, str]:
    """(numbers, folded ASCII tokens, squashed text) printed in a figure. Drawing labels are often split into
    fragments (`C N1`, `20 . 4`, `Pow er`), so runs of up to 6 neighbouring words on one line (gap < 3 pt) are also
    joined; numbers and tokens must then match a whole printed one (`72.5` does not match `172.5`)."""
    lines = []
    for w in sorted(words, key=lambda w: (w[2], w[1])):
        ln = next((ln for ln in lines if abs(ln[0][2] - w[2]) <= 1.5), None)
        (ln.append(w) if ln is not None else lines.append([w]))
    cands = []
    for ln in lines:
        ln.sort(key=lambda w: w[1])
        for i in range(len(ln)):
            cands.append(ln[i][0])
            for j in range(i + 1, min(i + 6, len(ln))):
                if ln[j][1] - ln[j - 1][3] >= 3:
                    break
                cands.append("".join(w[0] for w in ln[i:j + 1]))
    # rotated labels (read bottom to top) come as a vertical stack of fragments sharing their right edge: `3`, `.`, `10`
    for w in words:
        stack = [w]
        while len(stack) < 4:
            nxt = next((v for v in words if v is not stack[-1] and abs(v[3] - w[3]) <= 1.5 and v[2] < stack[-1][2] and -3 < stack[-1][2] - v[4] < 3), None)
            if nxt is None:
                break
            stack.append(nxt)
            cands.append("".join(v[0] for v in stack))
    cands = [clean(c) for c in cands]
    return ({n for c in cands for n in NUMBER.findall(c)}, {fold(t) for c in cands for t in TOKEN.findall(c)},
            squash(clean("\n".join(w[0] for w in words))))


def check_doc(doc: str) -> tuple[list[str], dict]:
    lay = gate(doc, "layout.json")
    crop, toc_pages, hf = lay["crop"], set(gate(doc, "headings.json").get("toc_pages", [])), set(lay.get("lines", []))
    boxes = lambda p: figure_boxes(doc, p)
    pdf = pdf_path(doc)
    src = (DOCS_BASE / DOCS[doc]["src"]).resolve() if "src" in DOCS[doc] else SRC / f"{doc}.md"  # "src": tests only
    fails, info = [], collections.Counter()
    if not src.exists():
        return [f"{src.name} missing"], info
    pages = split_pages(src)
    n = n_pages(pdf)
    if sorted(pages) != list(range(1, n + 1)):
        fails.append(f"C1 page markers {sorted(pages)[:3]}..{sorted(pages)[-3:]} != 1..{n}")
    gfig, gtab = gate(doc, "figures.json")["pages"], gate(doc, "tables.json")["pages"]
    heads, seen_ids, hdr_seen = [], set(), set()  # (level, page, text); table header rows already checked
    for p, all_lines in sorted(pages.items()):
        lines, blocks, bad = split_figs(all_lines)
        fails += [f"C2 p{p}: {b}" for b in bad]
        md = "\n".join(lines)
        # C2 forbidden content and table shape (block lines too, markers excepted)
        for ln in lines + [x for b in blocks for x in b["lines"]]:
            for f in FORBIDDEN:
                if f.search(ln):
                    fails.append(f"C2 p{p}: forbidden {f.pattern!r}: {ln[:60]!r}")
            if p > 1 and ln.strip() and re.sub(r"\d+", "#", squash(ln)) in hf:
                fails.append(f"C2 p{p}: running header/footer line: {ln[:60]!r}")
        for ln in lines:
            if ln.startswith("#"):
                m = re.match(r"^(#{2,5}) (\S.*)$", ln)
                if not m:
                    fails.append(f"C2 p{p}: bad heading {ln[:60]!r}")
                else:
                    heads.append((len(m[1]) - 1, p, m[2].strip()))
        tables = tables_of(lines)
        for t in tables + [t for b in blocks for t in tables_of(b["lines"])]:
            info["tables"] += 1
            info["table_rows"] += len(t) - 2
            if len(t) < 3 or not SEP.match(t[1].strip()):
                fails.append(f"C2 p{p}: table without header + separator row: {t[0][:60]!r}")
                continue
            w = len(cells(t[0]))
            if w < 2:
                fails.append(f"C2 p{p}: table with {w} column: {t[0][:60]!r}")
            for r in t[2:]:
                if len(cells(r)) != w:
                    fails.append(f"C2 p{p}: row has {len(cells(r))} cells, header {w}: {r[:60]!r}")
                elif not any(cells(r)):
                    fails.append(f"C2 p{p}: empty row")
        fails += check_clean(p, lines, split_figs(pages.get(p - 1, []))[0])
        # C8 table reconstruction: the page has at least as many pipe tables (outside fig blocks) as checked gate
        # tables. Column counts are not enforced: docling's counts disagree with the R6 rebuild (two-level headers
        # flattened, ○/× grids, side-by-side halves) on 26 of corpus_v2 EV's 58 pages, the table count on 5.
        want_n = sum(t["check"] for t in gtab.get(str(p), []))
        if len(tables) < want_n:
            fails.append(f"C8 p{p}: tables.json lists {want_n} tables (columns "
                         f"{sorted(t['cols'] for t in gtab.get(str(p), []) if t['check'])}), page has {len(tables)} "
                         f"(columns {sorted(len(cells(t[0])) for t in tables)})")
        info["uncertain"] += len(UNCERTAIN.findall("\n".join(all_lines)))
        body, figtext = page_text(pdf, p, boxes(p), crop)
        full = page_text(pdf, p, boxes(p))[0]  # whole page outside figures (page-1 identity block uses the header)
        prev = page_text(pdf, p - 1, boxes(p - 1))[0] if p > 1 else ""  # a continued table repeats its header (R6f)
        nxt = page_text(pdf, p + 1, boxes(p + 1))[0] if p < n else ""
        # C7 figures: captions only as the first line of a fig block; C11 block content; C12 every figure has a block
        here = squash(full + prev + figtext + (page_text(pdf, p - 1, boxes(p - 1))[1] if p > 1 else ""))
        figs = {f["id"]: f for f in gfig.get(str(p), {}).get("figures", [])}
        for ln in lines:
            if "圖中文字" in ln or ln.startswith("[圖"):
                fails.append(f"C7 p{p}: figure line outside a fig block: {ln[:60]!r}")
            elif ln.startswith("#") and squash(ln.lstrip("#")) not in squash(full + prev) and squash(ln.lstrip("#")) in squash(figtext):
                fails.append(f"C7 p{p}: heading lies inside a figure box (box or heading wrong): {ln[:60]!r}")
        for b in blocks:
            if b["id"] in seen_ids:
                fails.append(f"C7 p{p}: fig block id {b['id']} used twice")
            seen_ids.add(b["id"])
            check_fig_block(doc, p, b, figs, here, heads, fails)
        info["fig_blocks"] += len(blocks)
        for fid in sorted(set(figs) - {b["id"] for b in blocks}):
            fails.append(f"C12 p{p}: figure {fid} ({'raster' if figs[fid]['raster'] else 'vector'}) has no fig block")
        info["figure_words_excluded"] += len(figtext.split())
        # C3 character coverage: body text of the page (header/footer cropped, TOC lines and figure words dropped)
        if p in toc_pages:
            body = "\n".join(ln for ln in raw_text(pdf, p, crop).split("\n")
                             if not TOC_LINE.match(ln.strip()) and not TOC_ENTRY.match(ln.strip()) and squash(ln).casefold() not in TOC_WORDS)
            for w in figtext.split():  # figure words out of the raw body, one occurrence each
                body = body.replace(w, "", 1)
        body = re.sub(r"(?m)^([ \t]*)o(?:[ \t]+(?=\S)|[ \t]*$)", r"\1", body)  # second-level bullet `o` (R3d drops bullet glyphs)
        mdc = UNCERTAIN.sub("", md).replace("<br>", " ")
        mdc = "\n".join(ln for ln in mdc.split("\n") if not SEP.match(ln.strip()))
        # R6f: a table running over several pages repeats its header; a header row checked on an earlier page is exempt
        hdrs = {UNCERTAIN.sub("", t[0]).replace("<br>", " ") for t in tables}
        repeat = hdrs & hdr_seen
        hdr_seen |= hdrs
        # case-insensitive (headings copied from an upper-case TOC); R6f repeated headers are not printed on this page
        rep = "\n".join(ln for ln in mdc.split("\n") if ln in repeat)
        want, have, allowed = counted(body.casefold()), counted(mdc.casefold()), counted((full + prev + rep).casefold())
        caps = "".join(b["lines"][0][4:] for b in blocks if b["lines"] and b["lines"][0].startswith("[圖] "))
        missing = want - have - counted(caps.casefold())  # a caption printed as body text counts here
        new = {c: k for c, k in (have - want).items() if c not in allowed and c not in GLYPHS}
        if missing:
            fails.append(f"C3 p{p}: {sum(missing.values())} chars missing: {''.join(sorted(missing.elements()))[:80]}")
        if new:
            fails.append(f"C3 p{p}: chars not on this PDF page outside figures: {''.join(sorted(new))[:80]}")
        info[f"extra_p{p}"] = sum((have - want).values())
        info["extra_chars"] += info[f"extra_p{p}"]
        # C4 numbers, both directions, whitespace-insensitive; a table row may use the neighbouring pages (continued
        # tables, same rule as C9)
        flat_pdf, flat_t = squash(full + "\n" + prev), squash(full + "\n" + prev + "\n" + nxt)
        for x in sorted({(x, ln.startswith("|")) for ln in mdc.split("\n") if ln not in repeat for x in NUMBER.findall(ln)}):
            if x[0] not in (flat_t if x[1] else flat_pdf):
                fails.append(f"C4 p{p}: number {x[0]!r} in cleaned text is not on the PDF page outside figures")
        flat_md = squash(mdc)
        for x in sorted(set(NUMBER.findall(body))):
            if x not in flat_md:
                fails.append(f"C4 p{p}: PDF number {x!r} missing from cleaned page")
        # C9 token provenance: every Latin/number token and CJK run must be printed on this page (outside figures);
        # table cells may also come from the neighbouring pages. Words compare case-insensitively, hyphenation joined.
        pool_p, pool_t = pools(full + "\n" + prev), pools(full + "\n" + prev + "\n" + nxt)
        # a table cell wrapped in a narrow column (`1000` / `h`) is split in bbox line order but contiguous in -raw order
        pool_raw = pools(raw_text(pdf, p))
        for ln in mdc.split("\n"):
            if ln in repeat:
                continue
            pool = pool_t if ln.startswith("|") else pool_p
            for x in TOKEN.findall(ln.replace("\\|", " ")):
                if not found(x, pool) and not (ln.startswith("|") and found(x, pool_raw)):
                    fails.append(f"C9 p{p}: token {x!r} is not printed on this page: {ln[:60]!r}")
            for run in CJK.findall(ln):
                if not cjk_ok(run, pool[0]):
                    fails.append(f"C9 p{p}: text {run!r} is not printed on this page: {ln[:60]!r}")
        # C10 cell order: each table cell must lie in its own column on the page
        words = page_words(pdf, p, boxes(p), crop)
        for t in tables:
            if len(t) >= 3 and SEP.match(t[1].strip()):
                for b in c10_table(t, words, UNCERTAIN.sub("", t[0]).replace("<br>", " ") in repeat):
                    fails.append(f"C10 p{p}: table {t[0][:40]!r}: {b}")
    fails += check_headings(doc, heads, info)
    info["headings"] = len(heads)
    return fails, info


def check_headings(doc: str, heads: list, info: collections.Counter) -> list[str]:
    """C5: every expected heading (gates headings.json) is a heading of the cleaned file, in order, with the same
    level (and page when check_page). Match by section number when the entry has one, else by title. Extra headings
    are allowed (R5c). Title differences on a number match are NOTEs."""
    g = gate(doc, "headings.json")
    sq = lambda s: squash(fold(s))
    if not g["entries"]:
        print(f"  NOTE {doc}: no expected headings ({g.get('reason', '')}); C5 skipped")
        return []
    key = lambda t: (m[1] if (m := NUM_HEAD.match(t)) else None)
    def match(e, h):
        return key(h[2]) == e["num"] if e.get("num") else (sq(e["title"]) == sq(h[2]) or
                                                            (len(sq(e["title"])) >= 4 and sq(e["title"]) in sq(h[2])))
    fails, j = [], 0
    for e in g["entries"]:
        tag = f"{e.get('num') or ''} {e['title']}".strip()
        i = next((i for i in range(j, len(heads)) if match(e, heads[i])), None)
        if i is None:
            fails.append(f"C5 p{e['page']}: expected heading {tag!r} (level {e['level']}) "
                         + ("out of order" if any(match(e, h) for h in heads) else "missing"))
            continue
        lvl, p, t = heads[i]
        if e.get("level") and lvl != e["level"]:
            fails.append(f"C5 p{p}: heading {tag!r}: level {lvl}, expected {e['level']}")
        if g.get("check_page") and p != e["page"]:
            fails.append(f"C5 p{p}: heading {tag!r}: on page {p}, expected {e['page']}")
        if e.get("num") and sq(e["title"]) not in sq(t):
            info["heading_title_differs"] += 1
            print(f"  NOTE {doc} heading {e['num']}: body {t!r} vs {g['source']} {e['title']!r}")
        j = i + 1
    info["expected_headings"] = len(g["entries"])
    return fails


def apply_waivers(doc: str, fails: list[str]) -> tuple[list[str], list[str]]:
    """(real failures, waived lines). Waiver: {check, page (or null), match, reason}; unused waivers print a NOTE."""
    f = WAIVERS / f"{doc}.json"
    ws = json.loads(f.read_text(encoding="utf-8")) if f.exists() else []
    real, waived, used = [], [], set()
    for msg in fails:
        hit = next((i for i, w in enumerate(ws) if msg.startswith(w["check"] + " ") and w["match"] in msg
                    and (w.get("page") is None or re.match(rf"{w['check']} p{w['page']}\b", msg))), None)
        if hit is None:
            real.append(msg)
        else:
            used.add(hit)
            waived.append(f"{msg}  [{ws[hit]['reason']}]")
    for i, w in enumerate(ws):
        if i not in used:
            print(f"  NOTE {doc}: unused waiver {w}")
    return real, waived


def check_ingest(docs: list[str]) -> list[str]:
    import ingest  # noqa: E402  (only C6 needs it)
    r = subprocess.run([sys.executable, str(HERE / "build.py")], capture_output=True, text=True)
    if r.returncode:
        return [f"C6 build.py failed: {r.stdout}{r.stderr}"]
    man = json.loads((HERE / "corpus.json").read_text(encoding="utf-8"))
    man["documents"] = [e for e in man["documents"] if e["doc_id"] in docs and (HERE / e["markdown"]).exists()]
    if not man["documents"]:
        return []
    tmp = HERE / ".verify-manifest.json"  # next to product_registry.json, which ingest reads from the manifest dir
    try:
        tmp.write_text(json.dumps(man, ensure_ascii=False), encoding="utf-8")
        with tempfile.TemporaryDirectory() as out:
            rep = ingest.ingest(tmp, Path(out))
            rows = [json.loads(l) for l in open(Path(out) / "chunks.jsonl", encoding="utf-8")]
    finally:
        tmp.unlink(missing_ok=True)
    fails = [f"C6 ingest warning: {w}" for w in rep["warnings"]]
    fails += [f"C6 chunk {c['chunk_id']}: pages {c['pages']} ({c['page_granularity']})" for c in rows
              if c["page_granularity"] != "page" or not c["pages"]]
    for r_ in rep["revisions"]:
        print(f"  ingest {r_['doc_id']}: sections={r_['sections']} blocks={r_['blocks']} chunks={r_['chunks']}")
    return fails


def main() -> int:
    if sys.argv[1:2] == ["--show"]:  # --show <doc_id> <page>: body text, figure (excluded) text, the page's figures
        doc, p = sys.argv[2], int(sys.argv[3])
        body, fig = page_text(pdf_path(doc), p, figure_boxes(doc, p), gate(doc, "layout.json")["crop"])
        nb = lambda t: "\n".join(ln for ln in t.split("\n") if ln.strip())
        print(f"== body (write this)\n{nb(body)}\n== inside figure boxes (not body text; fig blocks only)\n{nb(fig)}")
        for f in gate(doc, "figures.json")["pages"].get(str(p), {}).get("figures", []):
            print(f"== figure {f['id']} {'raster' if f['raster'] else 'vector'} bbox={f['bbox']}: "
                  f"{' '.join(w[0] for w in f['words'])[:300]}")
        return 0
    if sys.argv[1:] == ["--pairs"]:
        f14 = check_pairs()
        print(("FAIL" if f14 else "PASS") + " manual pairs (C14)")
        for f in f14:
            print("  " + f)
        return 1 if f14 else 0
    docs = sys.argv[1:] or list(DOCS)
    bad = 0
    for d in docs:
        fails, info = check_doc(d)
        fails, waived = apply_waivers(d, fails)
        top = sorted(((v, k) for k, v in info.items() if k.startswith("extra_p")), reverse=True)[:5]
        summary = {k: v for k, v in info.items() if not k.startswith("extra_p")}
        print(f"{'FAIL' if fails else 'PASS'} {d}: {summary} waived={len(waived)} most extra chars: "
              f"{[(k[6:], v) for v, k in top if v]}")
        for f in fails:
            print("  " + f)
        for f in waived:
            print("  WAIVED " + f)
        bad += len(fails)
    if not sys.argv[1:]:
        f6 = check_ingest(docs)
        print(("FAIL" if f6 else "PASS") + " build + ingest")
        for f in f6:
            print("  " + f)
        bad += len(f6)
        f14 = check_pairs()
        print(("FAIL" if f14 else "PASS") + " manual pairs (C14)")
        for f in f14:
            print("  " + f)
        bad += len(f14)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
