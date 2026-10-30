#!/usr/bin/env python3
"""corpus_v2 checks (firmware-support MVP, decision 21). Exit 1 on any FAIL.

Compares every cleaned source corpus_v2/src/<doc_id>.md page by page with the PDF text layer (poppler pdftotext),
then builds and ingests the corpus. Text inside figures is not transcribed (operator 2026-10-30): a word is figure text when its centre lies in a
text run drawn in one of the figure colours of figures.json, or in a box listed there; figure text is left out of
what the page must contain, and must not appear in the cleaned page.
Usage: python3 corpus_v2/verify.py [doc_id ...]  |  python3 corpus_v2/verify.py --show <doc_id> <page>
"""
import collections
import html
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
import ingest  # noqa: E402

PDF_DIR = RAG / "tech file"
# doc_id: (pdf, body crop y_top..y_bottom in pt, TOC pages)
DOCS = {
    "afs-enc": ("AFS-ENC-SpecSheet_SS-01-S0201.pdf", (62, 790), []),
    "bvp": ("BVP-SpecSheet_SS-01-S0595.pdf", (62, 790), []),
    "dev": ("DEV-SpecSheet_SS-01-S0571.pdf", (62, 790), []),
    "elv": ("ELV-UserManual_UM-01-S0177.pdf", (40, 795), [1]),
    "ev": ("EV-UserManual_UM-01-S0271.pdf", (40, 795), [1, 2]),
}
# Spec sheets have no TOC: expected headings (level, page, title) in order. Filled from the plan, section 4.
EXPECTED = json.loads((HERE / "expected_headings.json").read_text(encoding="utf-8"))
# Tables each page must contain: column counts (after rule R6) per doc and page, checked against the page images.
TABLES = json.loads((HERE / "tables.json").read_text(encoding="utf-8"))["docs"]
# Figure boxes per page, [x0, y0, x1, y1] in pt from the top-left corner (as pdftotext -bbox); see the plan, section 1.4.
_FIG = json.loads((HERE / "figures.json").read_text(encoding="utf-8"))
FIG_COLOURS, FIGURES = set(_FIG["colours"]), _FIG["docs"]  # see figures.json "rule" and the plan, section 1.4
RUN = re.compile(r'<text top="(-?\d+)" left="(-?\d+)" width="(\d+)" height="(\d+)" font="(\d+)"')
WORD = re.compile(r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">(.*?)</word>')
# Private-use (Wingdings/Symbol) glyphs mean different things in different fonts (U+F081 is ① in model-code legends
# but ○ in ELV pp37/39), so they are not counted here; the brief's glyph table and the page image decide.
GLYPHS = set("①②③④⑤⑥○×□◇")  # what the glyph table maps PUA characters to: always allowed in cleaned text
SYMBOLS = set("℃°Ωμµ±~～×≦≧≤≥²³¼½①②③④⑤⑥⑦⑧⑨⑩□◇○●■→−%％")
MARK = re.compile(r"^<!-- page (\d+) -->$")
TOC = re.compile(r"^(?P<num>\d+(?:\.\d+)*)\.?\s*(?P<title>.*?)\s*\.{3,}\s*(?P<page>\d+)\s*$|^(?P<app>附錄.*?)\s*\.{3,}\s*(?P<apage>\d+)\s*$")
NUM_HEAD = re.compile(r"^(\d+(?:\.\d+)*)\.?(?:\s|$)")
UNCERTAIN = re.compile(r"\[待確認[:：][^\]]*\]")
NUMBER = re.compile(r"\d+(?:[.,]\d+)*")
SEP = re.compile(r"^\|(\s*:?-{3,}:?\s*\|)+$")
FORBIDDEN = [re.compile(p) for p in (r"Page \d+ of \d+", r"TRUMMAN TECHNOLOGY CORP", r"Release Date:", r"motors / drivers",
                                     r"\.{4,}", r"[-]", r"<!--(?! page \d+ -->)", r"\t")]


def clean(t: str) -> str:
    return unicodedata.normalize("NFC", re.sub(r"[\ue000-\uf8ff]", "", t))


def raw_text(pdf: Path, p: int, crop=None) -> str:
    """pdftotext -raw keeps each TOC entry on its own line (-bbox-layout joins the two TOC columns)."""
    cmd = ["pdftotext", "-raw", "-enc", "UTF-8", "-f", str(p), "-l", str(p)]
    if crop:
        cmd += ["-x", "0", "-y", str(crop[0]), "-W", "600", "-H", str(crop[1] - crop[0])]
    return clean(subprocess.run(cmd + [str(pdf), "-"], capture_output=True, text=True, check=True).stdout)


def figure_boxes(doc: str, p: int) -> list:
    """Figure areas of page p: every text run drawn in a figure colour (pdftohtml, pt) plus the hand-listed boxes."""
    xml = subprocess.run(["pdftohtml", "-xml", "-i", "-zoom", "1", "-stdout", "-f", str(p), "-l", str(p),
                          str(PDF_DIR / DOCS[doc][0])], capture_output=True, text=True, check=True).stdout
    col = dict(re.findall(r'fontspec id="(\d+)"[^>]*color="([^"]+)"', xml))
    runs = [[int(x), int(y), int(x) + int(w), int(y) + int(h)]  # unpadded: a few labels overprint body lines
            for y, x, w, h, f in RUN.findall(xml) if col[f] in FIG_COLOURS]
    return runs + FIGURES.get(doc, {}).get(str(p), [])


def page_text(pdf: Path, p: int, boxes: list, crop=None) -> tuple[str, str]:
    """(text outside figures, text inside figures) of page p, one PDF text line per line. A word belongs to a
    figure when its centre lies in one of the page's boxes; with crop, only words whose centre y is in the body."""
    xml = subprocess.run(["pdftotext", "-bbox-layout", "-enc", "UTF-8", "-f", str(p), "-l", str(p), str(pdf), "-"],
                         capture_output=True, text=True, check=True).stdout
    out, fig = [], []
    for line in re.findall(r"<line [^>]*>(.*?)</line>", xml, re.S):
        keep, inside = [], []
        for x0, y0, x1, y1, w in WORD.findall(line):
            cx, cy = (float(x0) + float(x1)) / 2, (float(y0) + float(y1)) / 2
            if crop and not crop[0] <= cy <= crop[1]:
                continue
            (inside if any(b[0] <= cx <= b[2] and b[1] <= cy <= b[3] for b in boxes) else keep).append(html.unescape(w))
        out.append(" ".join(keep))
        fig.append(" ".join(inside))
    return clean("\n".join(out)), clean("\n".join(fig))


def page_words(pdf: Path, p: int, boxes: list, crop=None) -> list:
    """Words outside figures as (text, x0, y0, x1, y1); PUA glyphs kept (C10 maps ○/× to them)."""
    xml = subprocess.run(["pdftotext", "-bbox-layout", "-enc", "UTF-8", "-f", str(p), "-l", str(p), str(pdf), "-"],
                         capture_output=True, text=True, check=True).stdout
    out = []
    for x0, y0, x1, y1, w in WORD.findall(xml):
        x0, y0, x1, y1 = float(x0), float(y0), float(x1), float(y1)
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        if crop and not crop[0] <= cy <= crop[1]:
            continue
        if not any(b[0] <= cx <= b[2] and b[1] <= cy <= b[3] for b in boxes):
            out.append((unicodedata.normalize("NFC", html.unescape(w)), x0, y0, x1, y1))
    return out


TOKEN = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9.\-_+/:]*[A-Za-z0-9])?")
CJK = re.compile(r"[\u3400-\u9fff]{2,}")
ALT = {"○": ("O", "\uf081"), "×": ("X", "\uf0ce")}  # cleaned glyph -> what the text layer prints


def cjk_ok(run: str, pool: str) -> bool:
    """True if the CJK run splits into pieces printed in pool; inner pieces need >= 2 chars (a cell wrapped onto
    several PDF lines reads as several pieces), the first and last piece may be 1 char."""
    n, ok = len(run), [True] + [False] * len(run)
    for j in range(1, n + 1):
        ok[j] = any(ok[i] and run[i:j] in pool and (j - i >= 2 or i == 0 or j == n) for i in range(j))
    return ok[n]


def c10_table(t: list, words: list) -> list:
    """Cell order: place each cell's tokens on the page; every token must sit under its own column.
    Only tokens found exactly once inside the table's area and its row band are used, so ambiguous cells are
    skipped rather than guessed. Returns problems as strings."""
    rows = [cells(r) for i, r in enumerate(t) if i != 1]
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
    inside = lambda w: x0 <= w[1] <= x1 and y0 <= w[2] <= y1
    heads = lambda c: {ln.split()[0] for ln in c.split("<br>") if ln.split()}  # first word of each cell line
    placed = []  # (row, col, token x, cell)
    for ri, r in enumerate(rows):
        mine = collections.Counter(x for c in set(r) for x in set(toks(c)))
        hits = [(ci, x, w) for ci, c in enumerate(r) for x in toks(c) if mine[x] == 1
                for w in cands(x) if inside(w) and (x in ALT or sum(map(inside, cands(x))) == 1)]  # once in the table area
        if not hits:
            continue
        band = max({round(w[2]) for _, _, w in hits}, key=lambda y: len({ci for ci, _, w in hits if abs(w[2] - y) <= 11}))
        for ci, c in enumerate(r):
            for x in toks(c):
                ws = [w for cj, xx, w in hits if cj == ci and xx == x and abs(w[2] - band) <= 11]
                if len(ws) == 1 and x in heads(c):  # only the first word of each cell line marks the column
                    placed.append((ri, ci, ws[0][1], c))
    first = {}
    for ri, ci, x, c in placed:  # a cell's left edge: its leftmost placed token
        first[ri, ci] = min(x, first.get((ri, ci), x))
    # each column's x positions seen in at least 2 rows (side-by-side halves of one table give a column 2 positions)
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
    for ln in unicodedata.normalize("NFC", src.read_text(encoding="utf-8")).split("\n"):
        m = MARK.match(ln.strip())
        if m:
            cur = int(m[1])
            pages[cur] = []
        elif cur is not None:
            pages[cur].append(ln)
    return pages


def check_doc(doc: str) -> tuple[list[str], dict]:
    pdf_name, crop, toc_pages = DOCS[doc]
    boxes = lambda p: figure_boxes(doc, p)
    pdf, src = PDF_DIR / pdf_name, HERE / "src" / f"{doc}.md"
    fails, info = [], collections.Counter()
    if not src.exists():
        return [f"{src.name} missing"], info
    pages = split_pages(src)
    n = n_pages(pdf)
    if sorted(pages) != list(range(1, n + 1)):
        fails.append(f"C1 page markers {sorted(pages)[:3]}..{sorted(pages)[-3:]} != 1..{n}")
    heads = []  # (level, page, text)
    for p, lines in sorted(pages.items()):
        md = "\n".join(lines)
        # C2 forbidden content and table shape
        for i, ln in enumerate(lines):
            for f in FORBIDDEN:
                if f.search(ln) and not (p == 1 and f.pattern in ("Release Date:", "motors / drivers")):
                    fails.append(f"C2 p{p}: forbidden {f.pattern!r}: {ln[:60]!r}")
            if ln.startswith("#"):
                m = re.match(r"^(#{2,5}) (\S.*)$", ln)
                if not m:
                    fails.append(f"C2 p{p}: bad heading {ln[:60]!r}")
                else:
                    heads.append((len(m[1]) - 1, p, m[2].strip()))
        tables, cur = [], []
        for ln in lines + [""]:
            if ln.startswith("|"):
                cur.append(ln)
            elif cur:
                tables.append(cur)
                cur = []
        for t in tables:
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
        # C8 table reconstruction: every listed table must exist on this page as a pipe table with that many columns
        want_t = collections.Counter(TABLES.get(doc, {}).get(str(p), []))
        have_t = collections.Counter(len(cells(t[0])) for t in tables)
        if want_t - have_t:
            fails.append(f"C8 p{p}: tables.json lists tables with columns {sorted(want_t.elements())}, "
                         f"page has {sorted(have_t.elements())}; missing {sorted((want_t - have_t).elements())}")
        info["uncertain"] += len(UNCERTAIN.findall(md))
        info["figures"] += sum(ln.startswith("[圖]") for ln in lines)
        # C3 character coverage: body text of the page (header/footer cropped, TOC lines and figure words dropped)
        body, figtext = page_text(pdf, p, boxes(p), crop)
        full = page_text(pdf, p, boxes(p))[0]  # whole page outside figures (page-1 identity block uses the header)
        prev = page_text(pdf, p - 1, boxes(p - 1))[0] if p > 1 else ""  # a continued table repeats its header (R6f)
        # C7 figures: one `[圖] <caption>` line each, caption printed on this or the previous page (inside or outside
        # the figure) or equal to a heading above it; no figure-internal text; headings must lie outside figures
        sq = lambda s: re.sub(r"\s", "", s)
        here = sq(full + prev + figtext + (page_text(pdf, p - 1, boxes(p - 1))[1] if p > 1 else ""))
        for ln in lines:
            if "圖中文字" in ln or (ln.startswith("[圖") and not re.match(r"^\[圖\] \S", ln)):
                fails.append(f"C7 p{p}: figure-internal text or bad figure line: {ln[:60]!r}")
            elif ln.startswith("[圖] ") and sq(ln[4:]) not in here and ln[4:].strip() not in {h[2] for h in heads}:
                fails.append(f"C7 p{p}: figure caption is not printed on the page nor a heading above: {ln[:60]!r}")
            elif ln.startswith("#") and sq(ln.lstrip("#")) not in sq(full + prev) and sq(ln.lstrip("#")) in sq(figtext):
                fails.append(f"C7 p{p}: heading lies inside a figure box (box or heading wrong): {ln[:60]!r}")
        info["figure_words_excluded"] += len(figtext.split())
        if p in toc_pages:
            body = "\n".join(ln for ln in raw_text(pdf, p, crop).split("\n") if not TOC.match(ln.strip()) and ln.strip() != "目次")
            for w in figtext.split():  # figure words out of the raw body, one occurrence each
                body = body.replace(w, "", 1)
        mdc = UNCERTAIN.sub("", md).replace("<br>", " ")  # figure lines are checked by C7, not counted here
        mdc = "\n".join(ln for ln in mdc.split("\n") if not SEP.match(ln.strip()) and not ln.startswith("[圖]"))
        want, have, allowed = counted(body), counted(mdc), counted(full + prev)
        caps = "".join(ln[4:] for ln in lines if ln.startswith("[圖] "))  # a caption printed as body text counts here
        missing = want - have - counted(caps)
        new = {c: k for c, k in (have - want).items() if c not in allowed and c not in GLYPHS}
        if missing:
            fails.append(f"C3 p{p}: {sum(missing.values())} chars missing: {''.join(sorted(missing.elements()))[:80]}")
        if new:
            fails.append(f"C3 p{p}: chars not on this PDF page outside figures: {''.join(sorted(new))[:80]}")
        info["extra_chars"] += sum((have - want).values())
        info[f"extra_p{p}"] = sum((have - want).values())
        # C4 numbers, both directions, whitespace-insensitive
        flat_pdf, flat_md = re.sub(r"\s", "", full + "\n" + prev), re.sub(r"\s", "", mdc)
        for x in sorted(set(NUMBER.findall(mdc))):
            if x not in flat_pdf:
                fails.append(f"C4 p{p}: number {x!r} in cleaned text is not on the PDF page outside figures")
        for x in sorted(set(NUMBER.findall(body))):
            if x not in flat_md:
                fails.append(f"C4 p{p}: PDF number {x!r} missing from cleaned page")
        # C9 token provenance: every Latin/number token and CJK run of the cleaned page must be printed on this page
        # (outside figures); table cells may also come from the neighbouring pages (continued tables, merged cells)
        nxt = page_text(pdf, p + 1, boxes(p + 1))[0] if p < len(pages) else ""
        flat_t = re.sub(r"\s", "", full + "\n" + prev + "\n" + nxt)
        for ln in mdc.split("\n"):
            pool = flat_t if ln.startswith("|") else flat_pdf
            for x in TOKEN.findall(ln.replace("\\|", " ")):
                if x not in pool:
                    fails.append(f"C9 p{p}: token {x!r} is not printed on this page: {ln[:60]!r}")
            for run in CJK.findall(ln):
                if not cjk_ok(run, pool):
                    fails.append(f"C9 p{p}: text {run!r} is not printed on this page: {ln[:60]!r}")
        # C10 cell order: each table cell must lie in its own column on the page
        words = page_words(pdf, p, boxes(p), crop)
        for t in tables:
            if len(t) >= 3 and SEP.match(t[1].strip()):
                for b in c10_table(t, words):
                    fails.append(f"C10 p{p}: table {t[0][:40]!r}: {b}")
    # C5 headings
    sq = lambda s: re.sub(r"\s", "", s).casefold()
    if toc_pages:
        toc = []
        for p in toc_pages:
            for ln in raw_text(pdf, p).split("\n"):
                m = TOC.match(ln.strip())
                if m:
                    toc.append((m["num"], m["title"] or m["app"], int(m["page"] or m["apage"])))
        info["toc_entries"] = len(toc)
        got = {}
        for i, (lvl, p, t) in enumerate(heads):
            m = NUM_HEAD.match(t)
            key = m[1] if m else (t.split()[0] if t.startswith("附錄") else None)
            if key:
                if key in got:
                    fails.append(f"C5 heading number {key} twice")
                got[key] = (i, lvl, p, t)
        last = -1
        for num, title, page in toc:
            key = num or "附錄"
            if key not in got:
                fails.append(f"C5 TOC entry {num or ''} {title} (p{page}) has no heading")
                continue
            i, lvl, p, t = got[key]
            want_lvl = num.count(".") + 1 if num else 1
            if lvl != want_lvl:
                fails.append(f"C5 heading {key}: level {lvl}, TOC depth {want_lvl}")
            if p != page:
                fails.append(f"C5 heading {key}: on page {p}, TOC says {page}")
            if i < last:
                fails.append(f"C5 heading {key}: out of TOC order")
            last = i
            if sq(title) not in sq(t):
                info["toc_title_differs"] += 1
                print(f"  NOTE {doc} heading {key}: body {t!r} vs TOC {title!r}")
    else:
        exp = [tuple(e) for e in EXPECTED.get(doc, [])]
        if not exp:
            fails.append(f"C5 no expected headings for {doc} in expected_headings.json")
        got = [(lvl, p, sq(t)) for lvl, p, t in heads]
        want = [(lvl, p, sq(t)) for lvl, p, t in exp]
        if got != want:
            for a, b in zip(got + [None] * len(want), want + [None] * len(got)):
                if a != b:
                    fails.append(f"C5 first heading difference: cleaned {a} vs expected {b}")
                    break
    info["headings"] = len(heads)
    return fails, info


def check_ingest() -> list[str]:
    fails = []
    r = subprocess.run([sys.executable, str(HERE / "build.py")], capture_output=True, text=True)
    if r.returncode:
        return [f"C6 build.py failed: {r.stdout}{r.stderr}"]
    with tempfile.TemporaryDirectory() as out:
        rep = ingest.ingest(HERE / "corpus.json", Path(out))
        rows = [json.loads(l) for l in open(Path(out) / "chunks.jsonl", encoding="utf-8")]
    fails += [f"C6 ingest warning: {w}" for w in rep["warnings"]]
    fails += [f"C6 chunk {c['chunk_id']}: pages {c['pages']} ({c['page_granularity']})" for c in rows
              if c["page_granularity"] != "page" or not c["pages"]]
    for r_ in rep["revisions"]:
        print(f"  ingest {r_['doc_id']}: sections={r_['sections']} blocks={r_['blocks']} chunks={r_['chunks']} "
              f"structuring={r_['structuring']} cleaning={r_['cleaning']}")
    return fails


def main() -> int:
    if sys.argv[1:2] == ["--show"]:  # --show <doc_id> <page>: the page's body text and its figure (excluded) text
        doc, p = sys.argv[2], int(sys.argv[3])
        body, fig = page_text(PDF_DIR / DOCS[doc][0], p, figure_boxes(doc, p), DOCS[doc][1])
        nb = lambda t: "\n".join(ln for ln in t.split("\n") if ln.strip())
        print(f"== body (write this)\n{nb(body)}\n== inside figure boxes (do not write)\n{nb(fig)}")
        return 0
    docs = sys.argv[1:] or list(DOCS)
    bad = 0
    for d in docs:
        fails, info = check_doc(d)
        top = sorted(((v, k) for k, v in info.items() if k.startswith("extra_p")), reverse=True)[:5]
        summary = {k: v for k, v in info.items() if not k.startswith("extra_p")}
        print(f"{'FAIL' if fails else 'PASS'} {d}: {summary} most extra chars: {[(k[6:], v) for v, k in top if v]}")
        for f in fails:
            print("  " + f)
        bad += len(fails)
    if not sys.argv[1:]:
        f6 = check_ingest()
        print(("FAIL" if f6 else "PASS") + " build + ingest")
        for f in f6:
            print("  " + f)
        bad += len(f6)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
