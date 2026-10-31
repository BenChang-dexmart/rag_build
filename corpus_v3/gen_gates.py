#!/usr/bin/env python3
"""corpus_v3 gate generator (decision 22). Claude-owned; Codex never edits this or its output.

For every PDF of docs.json, serially, writes gates/<doc_id>/:
  docling.json   cache of the docling layout (pictures, tables, top-level text items; boxes in pt, top-left origin)
  layout.json    body crop [y_top, y_bottom] from lines repeated at the same height on most pages, and those lines
  figures.json   kept docling picture boxes per page: id pN-fK (sorted by y0, x0), bbox, raster flag (raster images
                 cover >= 50 % of the box), the PDF words inside, plus per page the exclusion boxes (docling tables and
                 top-level text items over a figure
                 that hold no drawing-colour run: their words stay body text)
  tables.json    docling tables per page with column counts; "check": false where the count is not trustworthy
  headings.json  expected headings: PDF outline, else TOC page(s), else empty with a reason
and crops every kept figure to figs/<doc_id>/<id>.png (vector 150 dpi, raster 300 dpi).
Docling runs in a child process per PDF (one at a time, page batches, no OCR) and is cached by PDF sha, so a re-run
only re-derives the gates. Run with the venv:  .venv/bin/python corpus_v3/gen_gates.py [doc_id ...]
  [--docs FILE --out GATES_DIR --figs FIGS_DIR]   (regression gates for other PDFs)
"""
import argparse
import collections
import hashlib
import json
import math
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import verify as V  # noqa: E402

MIN_AREA = 0.015   # figure boxes below 1.5 % of the page are logos/icons
REPEAT = 0.5       # a box or line at the same place on >= half the pages is header/footer furniture
RASTER = 0.5       # raster images covering >= half the box: a raster figure
COLOUR_GAP = 100   # pt between drawing-colour runs of one drawing
FIG_COLOURS = {"#221815", "#231915", "#181823", "#156dab", "#156eab", "#2973ac", "#2973ad"}
BATCH = 15         # docling pages per convert call (keeps memory flat on the 170-page manuals)
GEN_SHA = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()[:16]


def sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def run_docling(pdf: Path, out: Path) -> None:
    """Child process: docling layout of pdf -> out (json). Only geometry and table grids are kept."""
    from importlib.metadata import version
    from docling.datamodel.base_models import InputFormat
    from docling.datamodel.pipeline_options import PdfPipelineOptions
    from docling.document_converter import DocumentConverter, PdfFormatOption
    conv = DocumentConverter(format_options={InputFormat.PDF: PdfFormatOption(
        pipeline_options=PdfPipelineOptions(do_ocr=False))})
    n, pages = V.n_pages(pdf), {}
    for a in range(1, n + 1, BATCH):
        d = conv.convert(str(pdf), page_range=(a, min(n, a + BATCH - 1))).document
        def box(it):
            pr = it.prov[0]
            b = pr.bbox.to_top_left_origin(d.pages[pr.page_no].size.height)
            return str(pr.page_no), [round(b.l, 1), round(b.t, 1), round(b.r, 1), round(b.b, 1)]
        for no, pg in d.pages.items():
            pages[str(no)] = {"size": [pg.size.width, pg.size.height], "pictures": [], "tables": [], "texts": []}
        under, stack = set(), [c for p in d.pictures for c in p.children]  # everything nested in a picture
        while stack:
            r = stack.pop()
            if r.cref not in under:
                under.add(r.cref)
                stack += list(r.resolve(d).children)
        for it in d.pictures:
            if it.prov:
                no, b = box(it)
                kids = [r.resolve(d) for r in it.children]
                pages[no]["pictures"].append({"bbox": b, "children": len(it.children), "texts": [
                    {"bbox": box(k)[1], "label": str(k.label), "text": k.text} for k in kids
                    if getattr(k, "text", None) and getattr(k, "prov", None)]})
        for it in d.tables:
            if it.prov:
                no, b = box(it)
                pages[no]["tables"].append({"bbox": b, "rows": it.data.num_rows, "cols": it.data.num_cols,
                                            "grid": [[c.text for c in row] for row in it.data.grid]})
        for it in d.texts:
            if it.prov and it.self_ref not in under:
                no, b = box(it)
                pages[no]["texts"].append({"bbox": b, "label": str(it.label)})
        print(f"  docling {pdf.name} pages {a}-{min(n, a + BATCH - 1)}", flush=True)
    out.write_text(json.dumps({"pdf_sha256": sha256(pdf), "docling": version("docling"), "pages": pages},
                              ensure_ascii=False) + "\n", encoding="utf-8")


def docling_cache(pdf: Path, out: Path, sha: str) -> dict:
    """The docling layout for pdf, from out, from another cache of the same PDF, or by running docling."""
    def ok(f):
        try:
            return json.loads(f.read_text(encoding="utf-8")).get("pdf_sha256") == sha
        except (OSError, ValueError):
            return False
    if not ok(out):
        twin = next((f for f in HERE.rglob("docling.json") if f != out and ok(f)), None)
        if twin:
            shutil.copy(twin, out)
        else:
            subprocess.run([sys.executable, __file__, "--docling", str(pdf), str(out)], check=True)
    return json.loads(out.read_text(encoding="utf-8"))


def overlap(a, b) -> float:
    return max(0, min(a[2], b[2]) - max(a[0], b[0])) * max(0, min(a[3], b[3]) - max(a[1], b[1]))


def area(b) -> float:
    return max(0, b[2] - b[0]) * max(0, b[3] - b[1])


def lines_of(words) -> list:
    """(text, y0, y1) per PDF text line."""
    by = collections.defaultdict(list)
    for w in words:
        by[w[5]].append(w)
    return [(" ".join(w[0] for w in ws), min(w[2] for w in ws), max(w[4] for w in ws)) for ws in by.values()]


def derive_layout(words: dict, height: float, heads: collections.Counter) -> dict:
    """Body crop from text lines repeated (digits ignored) at the same height on >= half the pages, in the top or
    bottom 15 % of the page. No repeated top line (chapter-name headers): the most common bottom of the docling
    page_header boxes in the top 15 %."""
    n = len(words)
    seen = collections.defaultdict(set)
    for p, ws in words.items():
        for t, y0, y1 in lines_of(ws):
            if y1 < 0.15 * height or y0 > 0.85 * height:
                seen[(round(y0 / 3), re.sub(r"\d+", "#", V.squash(V.clean(t))))].add(p)
    rep = {k for k, ps in seen.items() if n >= 2 and len(ps) >= max(2, math.ceil(REPEAT * n))}
    top = [y1 for p, ws in words.items() for t, y0, y1 in lines_of(ws) if y1 < 0.15 * height
           and (round(y0 / 3), re.sub(r"\d+", "#", V.squash(V.clean(t)))) in rep]
    bot = [y0 for p, ws in words.items() for t, y0, y1 in lines_of(ws) if y0 > 0.85 * height
           and (round(y0 / 3), re.sub(r"\d+", "#", V.squash(V.clean(t)))) in rep]
    if not top and heads:  # header text differs per chapter: the most common docling page_header bottom
        top = [heads.most_common(1)[0][0]]
    return {"crop": [math.ceil(max(top)) + 1 if top else 0, math.floor(min(bot)) - 1 if bot else math.ceil(height)],
            "lines": sorted({k[1] for k in rep}), "rule": "crop = band outside lines repeated at the same height on "
            ">= half the pages (top/bottom 15 %); lines = those texts, whitespace removed, digits as #"}


def raster_boxes(pdf: Path) -> dict:
    """Raster image boxes per page (pt, top-left origin), from pypdfium2 image page objects."""
    import pypdfium2 as pdfium
    import pypdfium2.raw as c
    doc, out = pdfium.PdfDocument(str(pdf)), {}
    for i in range(len(doc)):
        pg = doc[i]
        h = pg.get_height()
        out[i + 1] = [[l, h - t, r, h - b] for o in pg.get_objects(filter=(c.FPDF_PAGEOBJ_IMAGE,))
                      for l, b, r, t in [o.get_bounds()]]
    return out


def pdf_runs(pdf: Path) -> dict:
    """Text runs per page (pdftohtml -xml, pt, top-left): (box, colour, font key = size + family)."""
    xml = subprocess.run(["pdftohtml", "-xml", "-i", "-zoom", "1", "-stdout", str(pdf)], capture_output=True,
                         text=True, check=True).stdout
    spec = {i: (sz, fam, col.lower()) for i, sz, fam, col in
            re.findall(r'<fontspec id="(\d+)" size="([^"]+)" family="([^"]*)" color="([^"]+)"', xml)}
    out = collections.defaultdict(list)
    for no, body in re.findall(r'<page number="(\d+)"(.*?)</page>', xml, re.S):
        for y, x, w, h, f in re.findall(r'<text top="(-?\d+)" left="(-?\d+)" width="(\d+)" height="(\d+)" font="(\d+)"', body):
            sz, fam, col = spec.get(f, ("", "", ""))
            out[int(no)].append(([int(x), int(y), int(x) + int(w), int(y) + int(h)], col, (sz, fam)))
    return out


def clusters(runs: list, gap: float) -> list:
    """Bounding boxes of groups of runs whose boxes lie within gap of each other, with the run count."""
    parent = list(range(len(runs)))
    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    for i, a in enumerate(runs):
        for j in range(i):
            b = runs[j]
            if a[0] - gap <= b[2] and b[0] - gap <= a[2] and a[1] - gap <= b[3] and b[1] - gap <= a[3]:
                parent[root(i)] = root(j)
    groups = collections.defaultdict(list)
    for i, r in enumerate(runs):
        groups[root(i)].append(r)
    return [([min(r[0] for r in g) - 2, min(r[1] for r in g) - 2, max(r[2] for r in g) + 2, max(r[3] for r in g) + 2], len(g))
            for g in groups.values()]


def derive_figures(dl: dict, words: dict, crop: list, rasters: dict, runs: dict) -> tuple[dict, dict]:
    """(figures.json pages, counts). Docling pictures, minus tiny boxes, boxes in the header/footer band and boxes
    repeated on most pages at the same place; plus "colour" figures: clusters of >= 3 drawing-colour runs outside the
    kept docling boxes (drawings docling missed or found too small). The drawing colours are those of the Word
    drawings in the drive manuals (corpus_v2 figures.json, plan section 1.4); red is left out (body warnings).
    Exclusion boxes (their words stay body text): docling tables and top-level texts over a figure that hold no
    drawing-colour run, and every run printed in a font that docling section headers use (a heading inside a box)."""
    colours = {p: [r[0] for r in rs if r[1] in FIG_COLOURS] for p, rs in runs.items()}
    head_fonts = {r[2] for no, pg in dl["pages"].items() for t in pg["texts"] if t["label"] in ("section_header", "title")
                  for r in runs.get(int(no), []) if V.inside((r[0][0] + r[0][2]) / 2, (r[0][1] + r[0][3]) / 2, t["bbox"])}
    n = len(words)
    key = lambda b: tuple(round(v / 4) for v in b)
    where = collections.Counter(key(pic["bbox"]) for pg in dl["pages"].values() for pic in pg["pictures"])
    pages, cnt = {}, collections.Counter()
    for no, pg in sorted(dl["pages"].items(), key=lambda kv: int(kv[0])):
        p, (W, H) = int(no), pg["size"]
        kept = []
        for pic in pg["pictures"]:
            b = pic["bbox"]
            cy = (b[1] + b[3]) / 2
            if area(b) < MIN_AREA * W * H:
                cnt["dropped_tiny"] += 1
            elif not crop[0] <= cy <= crop[1]:
                cnt["dropped_header_footer"] += 1
            elif n >= 3 and where[key(b)] >= max(3, REPEAT * n):
                cnt["dropped_repeated"] += 1
            else:
                kept.append((b, "docling"))
        rest = [r for r in colours.get(p, []) if not any(V.inside((r[0] + r[2]) / 2, (r[1] + r[3]) / 2, b) for b, _ in kept)]
        kept += [(b, "colour") for b, k in clusters(rest, COLOUR_GAP) if k >= 3 and crop[0] <= (b[1] + b[3]) / 2 <= crop[1]]
        if not kept:
            continue
        figs = []
        for k, (b, src) in enumerate(sorted(kept, key=lambda x: (x[0][1], x[0][0])), 1):
            cover = min(1.0, sum(overlap(b, r) for r in rasters.get(p, [])) / max(area(b), 1))
            ws = [[w[0], round(w[1], 1), round(w[2], 1), round(w[3], 1), round(w[4], 1)] for w in words[p]
                  if V.inside((w[1] + w[3]) / 2, (w[2] + w[4]) / 2, b)]
            figs.append({"id": f"p{p}-f{k}", "bbox": b, "source": src, "raster": cover >= RASTER,
                         "raster_cover": round(cover, 2), "words": ws})
            cnt["figures"] += 1
            cnt["raster"] += cover >= RASTER
            cnt["colour"] += src == "colour"
        cr = colours.get(p, [])  # a docling text holding a drawing-colour run is a label, not an exclusion
        over = lambda x: any(overlap(x, b) > 0 for b, _ in kept)
        excl = [t["bbox"] for t in pg["tables"] + pg["texts"] if over(t["bbox"])
                and not any(V.inside((r[0] + r[2]) / 2, (r[1] + r[3]) / 2, t["bbox"]) for r in cr)]
        excl += [r[0] for r in runs.get(p, []) if r[2] in head_fonts and r[1] not in FIG_COLOURS and over(r[0])]
        pages[no] = {"figures": figs, "exclude": excl}
    return pages, cnt


def derive_tables(dl: dict, figures: dict, crop: list, toc_pages: list) -> tuple[dict, collections.Counter]:
    pages, cnt = {}, collections.Counter()
    for no, pg in sorted(dl["pages"].items(), key=lambda kv: int(kv[0])):
        figs = [f["bbox"] for f in figures.get(no, {}).get("figures", [])]
        out = []
        for t in sorted(pg["tables"], key=lambda t: (t["bbox"][1], t["bbox"][0])):
            b, cols, why = t["bbox"], t["cols"], ""
            if not crop[0] <= (b[1] + b[3]) / 2 <= crop[1]:
                continue
            head = [V.squash(c) for c in (t["grid"][0] if t["grid"] else [])]
            cells = [c for row in t["grid"] for c in row]
            if cols % 2 == 0 and cols >= 4 and any(head) and head[:cols // 2] == head[cols // 2:]:
                cols, why = cols // 2, "side-by-side halves with the same header merged (R6e)"
            if int(no) in toc_pages:
                why = "TOC page (the TOC is dropped, R3b)"
            elif t["rows"] < 2 or cols < 2:
                why = "fewer than 2 rows or columns"
            elif any(overlap(b, f) > 0.3 * area(b) for f in figs):
                why = "overlaps a figure box"
            elif sum(not c.strip() for c in cells) > 0.5 * max(len(cells), 1):
                why = "more than half the cells empty"
            check = why in ("", "side-by-side halves with the same header merged (R6e)")
            out.append({"cols": cols, "rows": t["rows"], "bbox": b, "check": check, **({"why": why} if why else {})})
            cnt["checked" if check else "unchecked"] += 1
        if out:
            pages[no] = out
    return pages, cnt


def toc_pages_of(pdf: Path, n: int) -> list[int]:
    """The first run of pages (in the first 10) with >= 3 TOC lines."""
    hits = [p for p in range(1, min(n, 10) + 1)
            if sum(bool(V.TOC_LINE.match(ln.strip())) for ln in V.raw_text(pdf, p).split("\n")) >= 3]
    run = hits[:1]
    for p in hits[1:]:
        if p == run[-1] + 1:
            run.append(p)
    return run


def derive_headings(pdf: Path, n: int, page_texts: dict) -> dict:
    import pypdfium2 as pdfium
    toc_pages = toc_pages_of(pdf, n)
    num = re.compile(r"^(\d+(?:\.\d+)*)\.?\s+(\S.*)$")
    outline = [(b.level, b.get_title(), b.get_dest().get_index() if b.get_dest() else None)
               for b in pdfium.PdfDocument(str(pdf)).get_toc()]
    if outline:
        ents = []
        for lvl, title, idx in outline:
            m = num.match(title.strip())
            ents.append({"level": lvl + 1, "page": idx + 1 if idx is not None else None, "title": title.strip(),
                         "num": m[1] if m else None})
        return {"source": "outline", "toc_pages": toc_pages, "check_page": all(e["page"] for e in ents),
                "entries": ents}
    if not toc_pages:
        return {"source": "none", "toc_pages": [], "check_page": False, "entries": [],
                "reason": "no PDF outline and no TOC page (>= 3 dot-leader lines) in the first 10 pages"}
    raw = []  # (x0 of the entry's first word, num, title, printed page); -raw keeps two-column TOCs apart
    for p in toc_pages:
        firsts = collections.defaultdict(list)
        for w in V.bbox_words(pdf, p):
            firsts[w[5]].append(w)
        x0 = {}
        for ws in firsts.values():
            x0.setdefault(V.clean(ws[0][0]), ws[0][1])
        for ln in V.raw_text(pdf, p).split("\n"):
            m = V.TOC_LINE.match(ln.strip())
            if m:
                t = " ".join(m["title"].split())
                k = num.match(t)
                raw.append((x0.get(t.split()[0], 0), k[1] if k else None, t, int(m["page"])))
    xs = sorted({round(x / 5) for x, nm, _, _ in raw if not nm})
    ents = []
    for x, nm, t, pp in raw:  # numbered: depth of the number; unnumbered: level 1 beside numbered, else indent rank
        lvl = nm.count(".") + 1 if nm else 1 if any(r[1] for r in raw) else 1 + xs.index(round(x / 5))
        ents.append({"level": lvl, "printed_page": pp, "title": t, "num": nm})
    # printed page -> physical page: the offset under which most titles are found on their page
    votes = collections.Counter()
    for e in ents:
        rest = re.sub(r"^\d+(?:\.\d+)*\.?\s*", "", num.match(e["title"])[2]) if e["num"] else e["title"]
        key = V.squash(V.fold(rest))[:12]  # title without its number(s): `1.1 1.1 CiA 402 …` prints the number twice
        votes.update({p - e["printed_page"] for p, txt in page_texts.items() if p not in toc_pages and key in txt})
    off, v = votes.most_common(1)[0] if votes else (0, 0)
    for e in ents:
        e["page"] = e["printed_page"] + off
    return {"source": "toc", "toc_pages": toc_pages, "page_offset": off, "check_page": v >= 0.6 * len(ents),
            "offset_votes": v, "entries": ents}


def crop_png(pdf: Path, p: int, b: list, dpi: int, out: Path) -> None:
    s = dpi / 72
    x0, y0 = max(0, b[0] - 2), max(0, b[1] - 2)
    subprocess.run(["pdftoppm", "-f", str(p), "-l", str(p), "-r", str(dpi), "-x", str(int(x0 * s)), "-y",
                    str(int(y0 * s)), "-W", str(math.ceil((b[2] - x0 + 2) * s)), "-H", str(math.ceil((b[3] - y0 + 2) * s)),
                    "-png", "-singlefile", str(pdf), str(out.with_suffix(""))], check=True)


def gen(doc: str, pdf: Path, gates: Path, figs_root: Path) -> str:
    out = gates / doc
    out.mkdir(parents=True, exist_ok=True)
    sha = sha256(pdf)
    dl = docling_cache(pdf, out / "docling.json", sha)
    n = V.n_pages(pdf)
    words = {p: V.bbox_words(pdf, p) for p in range(1, n + 1)}
    height = max(pg["size"][1] for pg in dl["pages"].values())
    heads = collections.Counter(math.ceil(t["bbox"][3]) for pg in dl["pages"].values() for t in pg["texts"]
                                if t["label"] == "page_header" and t["bbox"][3] < 0.15 * height)
    layout = derive_layout(words, height, heads)
    figures, fc = derive_figures(dl, words, layout["crop"], raster_boxes(pdf), pdf_runs(pdf))
    page_texts = {p: V.squash(V.fold(V.clean(" ".join(w[0] for w in ws)))) for p, ws in words.items()}
    headings = derive_headings(pdf, n, page_texts)
    tables, tc = derive_tables(dl, figures, layout["crop"], headings["toc_pages"])
    meta = {"doc_id": doc, "pdf_sha256": sha, "gen_gates": GEN_SHA, "docling": dl["docling"]}
    for name, body in (("layout.json", layout), ("figures.json", {"pages": figures}), ("tables.json", {"pages": tables}),
                       ("headings.json", headings)):
        (out / name).write_text(json.dumps({**meta, **body}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    fd = figs_root / doc
    fd.mkdir(parents=True, exist_ok=True)
    for f in fd.glob("p*-f*.png"):
        f.unlink()
    for no, pg in figures.items():
        for f in pg["figures"]:
            crop_png(pdf, int(no), f["bbox"], 300 if f["raster"] else 150, fd / f"{f['id']}.png")
    return (f"{doc}: pages={n} crop={layout['crop']} figures={fc['figures']} raster={fc['raster']} "
            f"dropped(tiny={fc['dropped_tiny']} header/footer={fc['dropped_header_footer']} repeated={fc['dropped_repeated']}) "
            f"colour={fc['colour']} tables checked={tc['checked']} unchecked={tc['unchecked']} headings={headings['source']}:"
            f"{len(headings['entries'])} check_page={headings['check_page']} toc_pages={headings['toc_pages']}")


def main() -> int:
    if sys.argv[1:2] == ["--docling"]:
        run_docling(Path(sys.argv[2]), Path(sys.argv[3]))
        return 0
    ap = argparse.ArgumentParser()
    ap.add_argument("docs", nargs="*")
    ap.add_argument("--docs-file", default=str(HERE / "docs.json"))
    ap.add_argument("--out", default=str(HERE / "gates"))
    ap.add_argument("--figs", default=str(HERE / "figs"))
    a = ap.parse_args()
    reg = json.loads(Path(a.docs_file).read_text(encoding="utf-8"))["docs"]
    base = Path(a.docs_file).resolve().parent
    todo = a.docs or sorted(reg, key=lambda d: -reg[d]["pages"])  # big manuals first: cleaning starts there
    for d in todo:
        t = time.time()
        pdf = (base / reg[d]["source_pdf"]).resolve()
        if sha256(pdf) != reg[d]["pdf_sha256"]:
            print(f"SKIP {d}: PDF sha differs from {a.docs_file}", flush=True)
            continue
        print(gen(d, pdf, Path(a.out), Path(a.figs)) + f" ({time.time() - t:.0f}s)", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
