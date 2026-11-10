#!/usr/bin/env python3
"""Document intake pipeline (MILESTONES P1). Pure stdlib; only the PDF
conversion step runs docling, through rag/.venv.

New or revised document:

  1. python3 pipeline.py convert --doc-id pji78 --version A0-20260507-p1 \\
         --pdf "tech file/PJI78-....pdf" --title "PJI78 ... 規格" [--sections REGEX]
     docling -> sources/{doc_id}/{version}/raw/ (untouched output),
     working Markdown next to it, QC_REPORT.md, CONVERSION_LOG.md template, and a
     page map per Markdown file (`<file>.pagemap.json`, P1 decisions 24-28).
     Never overwrites an existing revision directory.
     --sections splits at Markdown lines matching REGEX into chapter files with a
     `<!-- source: ... pages N-M -->` header (page provenance kept, P1 item 8);
     --sections '' writes one file headed "whole document".
  2. A human (or agent) reviews QC_REPORT.md against the PDF, fixes the working
     Markdown, logs each fix with its PDF page in CONVERSION_LOG.md, re-runs
     `python3 qc.py <pdf> <markdown>... --out <dir>/QC_REPORT.md` on the final text
     (update refuses a report older than the Markdown), re-runs
     `python3 pipeline.py pages <dir>` (update refuses a page map older than the Markdown), and adds
     `Approved: YYYY-MM-DD <name>` (P1 item 6); <name> must be listed in
     corpus.json "approvers" (people only; agents never sign).
  3. python3 pipeline.py update
     validates every active revision (manifest, source registry fields, source PDF
     sha256, page maps checked against the PDF text layer), prints the corpus.json entry for approved
     revisions not yet registered (a human pastes it; P1 item 9), then runs
     ingest, benchmark remap + validate, and tests. Stops at the first failure.
     Then runs the BM25 benchmark and B1 ablation (retrieve.py) and writes
     eval/results/B0.json and B1.json; scores are reported, a low score never fails the run.

Later milestones (B1, ...) add their steps to `update`.
"""
from __future__ import annotations

import argparse
import collections
import difflib
import functools
import hashlib
import html
import json
import os
import re
import shutil
import subprocess
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "eval"))
import benchmark  # noqa: E402
import gen1_sets  # noqa: E402  (Generation-1 item 15: Benchmark-9 path; eval/benchmark.py is in llm1.CODE)
import ingest  # noqa: E402
import qc  # noqa: E402
import retrieve  # noqa: E402

VENV_PY = ROOT / ".venv" / "bin" / "python"
MANIFEST = ROOT / "corpus.json"
APPROVED = re.compile(r"^Approved:\s*\d{4}-\d{2}-\d{2}\s+(\S+)", re.M)
# Source registry fields every active revision must carry (P1 follow-up, operator 2026-10-21).
# None = free text; a tuple = allowed values. doc_type/audience use the B4 vocabulary; B4 does the filtering.
REGISTRY_FIELDS = {"owner": None, "origin": None, "classification": ("public", "internal", "confidential"),
                   "audience": ("external", "internal"), "doc_type": ("product_spec", "protocol", "third_party"),
                   "pdf_sha256": None}
TODO = "TODO"  # placeholder written by convert; update rejects it until a person fills the field
LOG_TEMPLATE = """# Conversion log: {doc_id} / {version}

PDF: {pdf} (sha256 {sha})
Converter: docling {docling} via pipeline.py convert
QC report: QC_REPORT.md

Approved: (pending; replace with `Approved: YYYY-MM-DD <name>` after review)

## 修正紀錄

| # | 檔案 | 新行號 | 修改前 | 修改後 | PDF 頁 | 原因 |
|---|---|---|---|---|---|---|

## PDF 原文疑點（未修改）

| PDF 頁 | 原文 | 疑點 |
|---|---|---|
"""


def die(msg: str) -> None:
    print(f"FAIL {msg}")
    raise SystemExit(1)


def split_sections(pages: dict[int, str], pattern: re.Pattern | None) -> list[tuple[str, int, int, str]]:
    """Split per-page Markdown at lines matching `pattern` -> (title, first page,
    last page, text). Pages are joined with a blank line, exactly as docling
    joins them. Text before the first match is 'front matter'; with no
    pattern the whole document is one section."""
    secs: list[list] = []
    for n in sorted(pages):
        for line in pages[n].split("\n"):
            starts = bool(pattern and pattern.match(line))
            if starts or not secs:
                title = line[3:].strip() if starts else ("front matter" if pattern else "whole document")
                secs.append([title, n, n, []])
            secs[-1][2] = n
            secs[-1][3].append(line)
        secs[-1][3].append("")
    return [(t, a, b, "\n".join(ls).strip("\n") + "\n") for t, a, b, ls in secs]


def slug(title: str) -> str:
    s = re.sub(r"[^0-9a-z]+", "-", title.lower()).strip("-")[:40].strip("-")
    return s or "section"


def cmd_convert(a: argparse.Namespace) -> int:
    pdf = (ROOT / a.pdf).resolve() if not Path(a.pdf).is_absolute() else Path(a.pdf)
    out = ROOT / "sources" / a.doc_id / a.version
    if out.exists():
        die(f"{out.relative_to(ROOT)} exists; a revision is never overwritten, choose a new --version")
    if not VENV_PY.exists():
        die("rag/.venv missing; create it and `pip install -r requirements-convert.txt`")
    raw = out / "raw"
    sha = hashlib.sha256(pdf.read_bytes()).hexdigest()
    if a.from_raw:  # reuse an earlier convert_pdf.py run of the same PDF (docling is slow)
        src = Path(a.from_raw)
        if json.loads((src / f"{pdf.stem}.pages.json").read_text(encoding="utf-8")).get("pdf_sha256") != sha:
            die(f"{a.from_raw} was not converted from this PDF")
        raw.mkdir(parents=True)
        for f in (src / f"{pdf.stem}.md", src / f"{pdf.stem}.pages.json", src / f"{pdf.stem}.structure.json"):
            if f.exists() or not f.name.endswith(".structure.json"):  # older runs have no structure file
                shutil.copy2(f, raw / f.name)
    else:
        env = {k: v for k, v in os.environ.items() if k != "PYTHONPATH"}  # keep system (ROS) packages out of the venv
        subprocess.run([str(VENV_PY), str(ROOT / "convert_pdf.py"), str(pdf), str(raw)], check=True, env=env)
    data = json.loads((raw / f"{pdf.stem}.pages.json").read_text(encoding="utf-8"))
    pages = {int(k): v for k, v in data["pages"].items()}
    if a.sections is None:
        fmt, md_files = "docling", [out / f"{a.doc_id}.md"]
        md_files[0].write_text("\n\n".join(pages[n] for n in sorted(pages)) + "\n", encoding="utf-8", newline="\n")
    else:
        fmt, md_files = "dexmart-can-sections", []
        pat = re.compile(a.sections) if a.sections else None
        for i, (title, p1, p2, text) in enumerate(split_sections(pages, pat)):
            label = title if title in ("whole document", "front matter") else f"§{title}"
            head = f"<!-- source: {pdf.name} (sha256 {sha[:16]}) | {label} | pages {p1}-{p2} | generated by pipeline.py convert (docling {data['docling']}) -->"
            f = out / f"{i:02d}-{slug(title)}.md"
            f.write_text(head + "\n" + text, encoding="utf-8", newline="\n")
            md_files.append(f)
    report, n = qc.check(pdf, md_files)
    (out / "QC_REPORT.md").write_text(report, encoding="utf-8", newline="\n")
    (out / "CONVERSION_LOG.md").write_text(LOG_TEMPLATE.format(
        doc_id=a.doc_id, version=a.version, pdf=pdf.name, sha=sha, docling=data["docling"]), encoding="utf-8", newline="\n")
    rel = out.relative_to(ROOT).as_posix()
    entry = {"doc_id": a.doc_id, "version": a.version, "is_current": True, "enabled": True, "title": a.title,
             "source_pdf": pdf.relative_to(ROOT).as_posix() if pdf.is_relative_to(ROOT) else str(pdf),
             "format": fmt, "markdown": f"{rel}/[0-9]*.md" if fmt == "dexmart-can-sections" else f"{rel}/{a.doc_id}.md",
             "repeated_headings": [], "pdf_sha256": sha,
             **{k: TODO for k in REGISTRY_FIELDS if k != "pdf_sha256"}}
    write_pagemaps(md_files, raw, pdf)
    (raw / "entry.json").write_text(json.dumps(entry, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(f"{rel}: {len(md_files)} Markdown file(s), QC automatic findings {n}")
    print(f"next: review {rel}/QC_REPORT.md against the PDF, fix the Markdown, log fixes and approve in {rel}/CONVERSION_LOG.md")
    return 0


def approved_by(log: Path, approvers: list[str]) -> str | None:
    """Name on the `Approved:` line if it is a listed human approver (corpus.json "approvers"), else None.
    Agents never sign: a revision goes live only after a person confirms it (operator 2026-10-20)."""
    m = log.exists() and APPROVED.search(log.read_text(encoding="utf-8"))
    return m.group(1) if m and m.group(1) in approvers else None


def stale_report(report: Path, files: list[Path]) -> bool:
    """The QC report names each Markdown file with its sha256; any mismatch means it predates the edits."""
    listed = dict(re.findall(r"^## (.+?) \(PDF p\d+-\d+, sha256 ([0-9a-f]{16})\)\s*$", report.read_text(encoding="utf-8"), re.M))
    return any(listed.get(f.name) != hashlib.sha256(f.read_bytes()).hexdigest()[:16] for f in files)


MIN_ANCHOR = 4  # squashed chars: a shorter line never pairs by containment
MIN_SIMILAR = 0.5  # minimum similarity for a pair
MIN_CHECK = 8  # squashed chars: shorter lines are not verified against the text layer (P1 decision 26)


def file_range(md: Path, n_pages: int) -> tuple[int, int]:
    """PDF page range of one Markdown file: its dexmart-can source header, else the whole PDF."""
    m = ingest.SOURCE_HEADER.match(md.read_text(encoding="utf-8").split("\n", 1)[0])
    return (int(m["a"]), int(m["b"])) if m else (1, n_pages)


def text_layer(pdf: Path, lo: int, hi: int, cache: dict) -> dict[int, str]:
    """Squashed pdftotext text per page, cached per PDF across calls."""
    pages = cache.setdefault(str(pdf), {})
    for p in range(lo, hi + 1):
        if p not in pages:
            pages[p] = qc.squash(qc.page_text(pdf, p))
    return {p: pages[p] for p in range(lo, hi + 1)}


def _cells(line: str) -> tuple[str, frozenset[str]]:
    """(first cell, all non-empty cells) of a table row, squashed."""
    parts = [qc.squash(x) for x in line.strip().strip("|").split("|")]
    return parts[0], frozenset(c for c in parts if c)


def _similar(k: str, row: tuple, rk: str, rrow: tuple) -> tuple[float, bool]:
    """(similarity, may share the docling line). 1 for the same squashed text. Table rows: share of the
    characters of each row's cells found in the other row (merged-cell fill, joined columns), one-to-one.
    Two rows whose first cells (the Index column) are both filled and unrelated never pair.
    A table row pairs with nothing else. Other lines: 0.8 when one contains the other (docling joined a heading and its paragraph), shareable."""
    if k == rk:
        return 1.0, False
    (first, cells), (rfirst, rcells) = row, rrow
    if len(cells) > 1 and len(rcells) > 1:
        if first and rfirst and first not in rfirst and rfirst not in first:
            return 0.0, False
        hit = sum(len(c) for c in cells if c in rk) + sum(len(c) for c in rcells if c in k)
        return hit / (sum(map(len, cells)) + sum(map(len, rcells))), False
    if len(cells) > 1:  # a table row pairs only with a table row
        return 0.0, False
    short, long_ = sorted((k, rk), key=len)
    return (0.8, True) if len(short) >= MIN_ANCHOR and short in long_ else (0.0, False)


def layout_rows(pdf: Path, lo: int, hi: int, cache: dict) -> dict[int, str]:
    """pdftotext -layout per page as pseudo table rows (runs of 2+ spaces split cells), for the cross-check."""
    pages = cache.setdefault("layout:" + str(pdf), {})
    for p in range(lo, hi + 1):
        if p not in pages:
            pages[p] = "\n".join("| " + " | ".join(re.split(r"\s{2,}", l.rstrip())) + " |"  # leading run = empty cell
                                 for l in qc.page_text(pdf, p, layout=True).split("\n") if l.strip())
    return {p: pages[p] for p in range(lo, hi + 1)}


def align_pages(lines: list[str], raw_pages: dict[int, str], text_pages: dict[int, str],
                lo: int, hi: int) -> tuple[list[tuple[int, int]], list[int]]:
    """Page interval per line (P1 decision 25). The corrected Markdown was edited from the docling output,
    which is page text in page order. Lines are aligned to the docling lines in order (dynamic programming,
    maximum total similarity >= MIN_SIMILAR per pair, docling index never decreasing; one-to-one, except that
    several non-table lines may share one docling line that contains them), so repeated text and duplicated tables are resolved by position.
    A paired line takes its docling page, (p, p). A line without a pair (hand transcription, repaired text,
    blank) gets (min, max) of the nearest paired lines before and after (file range ends when there is none).
    Then the PDF text layer widens: a line (>= MIN_CHECK chars) absent from the text layer of every page
    in its interval but present within one page of it gets the interval extended to those pages.
    Returns (intervals, 1-based numbers of non-blank lines left with a multi-page interval)."""
    raw = [(l, p) for p in range(lo, hi + 1) for l in raw_pages.get(p, "").split("\n") if qc.squash(l)]
    rk = [qc.squash(l) for l, _ in raw]
    rc = [_cells(l) for l, _ in raw]
    keys = [qc.squash(l) for l in lines]
    idx = [i for i, k in enumerate(keys) if k]
    m = len(raw)
    best = [0.0] * m  # best total so far with the last pair at docling index <= j
    arg: list[list[int]] = []  # per Markdown line and state j: docling index paired, -1 = unpaired
    for i in idx:
        cells = _cells(lines[i])
        new, a = [0.0] * m, [-1] * m
        run_v, run_j = -1.0, -1
        for j in range(m):
            sim, share = _similar(keys[i], cells, rk[j], rc[j])
            base = best[j] if share else (best[j - 1] if j else 0.0)  # one-to-one unless shareable
            if sim >= MIN_SIMILAR and base + sim > run_v:
                run_v, run_j = base + sim, j
            if run_v > best[j]:
                new[j], a[j] = run_v, run_j
            else:
                new[j] = best[j]
        arg.append(a)
        best = new
    page: dict[int, int] = {}
    j = m - 1
    for t in range(len(idx) - 1, -1, -1):
        if j >= 0 and arg[t][j] >= 0:
            jj = arg[t][j]
            page[idx[t]] = raw[jj][1]
            j = jj if _similar(keys[idx[t]], _cells(lines[idx[t]]), rk[jj], rc[jj])[1] else jj - 1
    prev, nxt = [lo] * len(lines), [hi] * len(lines)
    for i in range(1, len(lines)):
        prev[i] = page.get(i - 1, prev[i - 1])
    for i in range(len(lines) - 2, -1, -1):
        nxt[i] = page.get(i + 1, nxt[i + 1])
    out, inferred = [], []
    for i, line in enumerate(lines):
        a, b = (page[i], page[i]) if i in page else (min(prev[i], nxt[i]), max(prev[i], nxt[i]))
        if len(keys[i]) >= MIN_CHECK and not any(keys[i] in text_pages[p] for p in range(a, b + 1)):
            near = [p for p in (a - 1, b + 1) if p in text_pages and keys[i] in text_pages[p]]
            a, b = min([a] + near), max([b] + near)
        out.append((a, b))
        if line.strip() and a != b:
            inferred.append(i + 1)
    return out, inferred


MANUAL_SUFFIX = ".pages.manual.json"  # sidecar: hand-set pages for lines the two alignments disagree on (P1 decision 34)


@functools.cache
def poppler_version() -> str:
    """pdftotext version; page maps record it because text extraction can change between poppler releases."""
    out = subprocess.run(["pdftotext", "-v"], capture_output=True, text=True)
    return (out.stderr or out.stdout).split("\n")[0].strip()


def load_manual(md: Path) -> tuple[dict, str | None]:
    """{(normalized line, occurrence among identical lines): [lo, hi]} and the file's sha256 (None without one)."""
    side = md.with_name(md.name + MANUAL_SUFFIX)
    if not side.exists():
        return {}, None
    data = json.loads(side.read_text(encoding="utf-8"))
    return ({(e["line"], e["occurrence"]): tuple(e["pages"]) for e in data["lines"]},
            hashlib.sha256(side.read_bytes()).hexdigest())


def occurrences(lines: list[str]) -> list[int]:
    """1-based occurrence of each line among identical lines of the file."""
    seen: collections.Counter = collections.Counter()
    out = []
    for ln in lines:
        seen[ln] += 1
        out.append(seen[ln])
    return out


def resolve_crossed(lines: list[str], ivs: list, ivs2: list, manual: dict) -> tuple[list, list[int], list]:
    """P1 decision 34: a line with a hand-set entry takes it; a non-blank line ingest keeps whose docling and
    pdftotext intervals do not overlap and has no entry is unresolved (update fails; the docling interval stays).
    Returns (intervals, manual and unresolved lines, each [line, docling lo, hi, pdftotext lo, hi])."""
    ivs, used, unresolved = list(ivs), [], []
    for i, (ln, occ) in enumerate(zip(lines, occurrences(lines))):
        if (ln, occ) in manual:
            used.append([i + 1, *ivs[i], *ivs2[i]])
            ivs[i] = manual[(ln, occ)]
        elif ln.strip() and ln not in ingest.DROP_LINES and (ivs[i][1] < ivs2[i][0] or ivs2[i][1] < ivs[i][0]):
            unresolved.append([i + 1, *ivs[i], *ivs2[i]])
    return ivs, used, unresolved


def hand_set_problem(line: str, pages: tuple, docling: tuple, pdftotext: tuple, text: dict[int, str]) -> str | None:
    """P1 decision 34 (amended 2026-10-21): a hand-set interval must lie within the union of the docling and
    pdftotext intervals, and the PDF text layer must hold the line on one of its pages."""
    lo, hi = pages
    if lo > hi or any(not (docling[0] <= p <= docling[1] or pdftotext[0] <= p <= pdftotext[1]) for p in range(lo, hi + 1)):
        return f"hand-set pages {list(pages)} outside docling {list(docling)} and pdftotext {list(pdftotext)}"
    k = qc.squash(line)
    if not k or not any(k in text.get(p, "") for p in range(lo, hi + 1)):
        return f"hand-set pages {list(pages)} but the PDF text layer does not have this line there"
    return None


def build_pagemap(md: Path, raw_pages: dict, pdf: Path, pdf_sha: str, cache: dict, models="unrecorded") -> dict:
    """Sidecar content for one Markdown file (P1 decisions 24, 33, 34)."""
    lines = ingest.normalize(md.read_text(encoding="utf-8")).split("\n")
    lo, hi = file_range(md, max(int(k) for k in raw_pages))
    text = text_layer(pdf, lo, hi, cache)
    ivs, _ = align_pages(lines, {int(k): v for k, v in raw_pages.items()}, text, lo, hi)
    ivs2, _ = align_pages(lines, layout_rows(pdf, lo, hi, cache), text, lo, hi)
    manual, manual_sha = load_manual(md)
    ivs, used, unresolved = resolve_crossed(lines, ivs, ivs2, manual)
    inferred = [i + 1 for i, (a, b) in enumerate(ivs) if lines[i].strip() and a != b]
    runs = [[i + 1, a, b] for i, (a, b) in enumerate(ivs) if i == 0 or ivs[i - 1] != (a, b)]
    return {"markdown": md.name, "markdown_sha256": hashlib.sha256(md.read_bytes()).hexdigest(), "pdf_sha256": pdf_sha,
            "manual_sha256": manual_sha, "poppler": poppler_version(),
            "docling_models": models,  # P1 decision 36: "unrecorded" for raw output converted before models were recorded
            "n_lines": len(lines), "page_range": [lo, hi],
            "generator": "pipeline.py pages (docling raw/*.pages.json + pdftotext)", "inferred_lines": inferred,
            "manual_lines": used, "unresolved_cross_check": unresolved, "runs": runs}


def write_pagemaps(files: list[Path], raw_dir: Path, pdf: Path) -> None:
    raws = sorted(raw_dir.glob("*.pages.json"))
    if len(raws) != 1:
        die(f"{raw_dir}: expected one docling *.pages.json, found {len(raws)}")
    data = json.loads(raws[0].read_text(encoding="utf-8"))
    if hashlib.sha256(pdf.read_bytes()).hexdigest() != data["pdf_sha256"]:
        die(f"{pdf} is not the PDF docling converted into {raws[0]}")
    cache: dict = {}
    for f in files:
        pm = build_pagemap(f, data["pages"], pdf, data["pdf_sha256"], cache, data.get("models", "unrecorded"))
        f.with_name(f.name + ingest.PAGEMAP_SUFFIX).write_text(
            json.dumps(pm, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
        print(f"{f.relative_to(ROOT).as_posix()}: {pm['n_lines']} lines, pages {pm['page_range']}, "
              f"{len(pm['inferred_lines'])} non-blank lines inferred, "
              f"{len(pm['manual_lines'])} set by hand, {len(pm['unresolved_cross_check'])} unresolved")
        for n, a, b, c, d in pm["unresolved_cross_check"]:
            print(f"  {f.name}:{n}: docling [{a}, {b}], pdftotext [{c}, {d}]; set it in {f.name + MANUAL_SUFFIX}")


def pagemap_problems(files: list[Path], pdf: Path, pdf_sha: str, text_cache: dict) -> tuple[list[str], list[str]]:
    """Presence, binding and text-layer verification of the page maps (P1 decisions 26-27).
    Returns (problems, coverage notes)."""
    problems, notes = [], []
    for f in files:
        side = f.with_name(f.name + ingest.PAGEMAP_SUFFIX)
        rel = f.relative_to(ROOT).as_posix()
        if not side.exists():
            problems.append(f"{rel}: no page map; run `pipeline.py pages {f.parent.relative_to(ROOT).as_posix()}`")
            continue
        pm = json.loads(side.read_text(encoding="utf-8"))
        lines = ingest.normalize(f.read_text(encoding="utf-8")).split("\n")
        if pm.get("pdf_sha256") != pdf_sha:
            problems.append(f"{rel}: page map pdf_sha256 is not the registered PDF; run "
                            f"`pipeline.py pages {f.parent.relative_to(ROOT).as_posix()}`")
            continue
        try:
            tagged = ingest.load_pagemap(f, lines)
        except ingest.PageMapError as e:
            problems.append(f"{rel}: {e}")
            continue
        if "unresolved_cross_check" not in pm or any(not isinstance(m, list) for m in pm.get("manual_lines", [])):
            problems.append(f"{rel}: page map predates P1 decision 34; run "
                            f"`pipeline.py pages {f.parent.relative_to(ROOT).as_posix()}`")
            continue
        if pm.get("poppler") != poppler_version():
            problems.append(f"{rel}: page map made with {pm.get('poppler')!r}, this machine has {poppler_version()!r}; run "
                            f"`pipeline.py pages {f.parent.relative_to(ROOT).as_posix()}` and review the page-map diff")
            continue
        raws = sorted((f.parent / "raw").glob("*.pages.json"))
        if len(raws) != 1:
            problems.append(f"{rel}: {(f.parent / 'raw').relative_to(ROOT).as_posix()}: expected one docling *.pages.json, found {len(raws)}")
            continue
        raw_models = json.loads(raws[0].read_text(encoding="utf-8")).get("models", "unrecorded")
        if pm.get("docling_models") != raw_models:  # P1 decision 37 review: provenance must match the raw output
            problems.append(f"{rel}: page map docling_models does not match raw/*.pages.json models; run "
                            f"`pipeline.py pages {f.parent.relative_to(ROOT).as_posix()}`")
            continue
        manual, manual_sha = load_manual(f)
        if pm.get("manual_sha256") != manual_sha:
            problems.append(f"{rel}: {f.name + MANUAL_SUFFIX} changed since the page map was made; run "
                            f"`pipeline.py pages {f.parent.relative_to(ROOT).as_posix()}`")
            continue
        side_m = f.with_name(f.name + MANUAL_SUFFIX)
        if side_m.exists():  # P1 decision 34: every hand-set entry carries its PDF evidence
            problems += [f"{rel}: {side_m.name} entry {e.get('line')!r} has no evidence"
                         for e in json.loads(side_m.read_text(encoding="utf-8"))["lines"]
                         if not isinstance(e.get("evidence"), str) or not e["evidence"].strip()]
        for n, a, b, c, d in pm["unresolved_cross_check"]:
            problems.append(f"{rel}:{n}: docling gives [{a}, {b}], pdftotext [{c}, {d}]; set the page in "
                            f"{f.name + MANUAL_SUFFIX} (P1 decision 34)")
        lo, hi = pm["page_range"]
        text = text_layer(pdf, lo, hi, text_cache)
        keys = [qc.squash(ln) for ln in tagged]
        count = collections.Counter(keys)
        checked = dict.fromkeys(range(lo, hi + 1), 0)
        for n, (ln, k) in enumerate(zip(tagged, keys), 1):
            if len(k) < MIN_CHECK or count[k] > 1:
                continue  # repeated text has no single location to check
            occ = [p for p in range(lo, hi + 1) if k in text[p]]
            if len(occ) != 1:
                continue
            if not ln.pages[0] <= occ[0] <= ln.pages[1]:
                problems.append(f"{rel}:{n}: page map {list(ln.pages)} but the PDF text layer has this line only on p{occ[0]}")
            else:
                checked[occ[0]] += 1
        # Cross-check (P1 decision 33): the same ordered alignment against the pdftotext text instead of
        # docling; a non-blank line whose two intervals do not overlap is a contradiction. Repeated text is
        # checked by order here, which the search check above cannot do.
        ivs2, _ = align_pages(lines, layout_rows(pdf, lo, hi, text_cache), text, lo, hi)
        found = dict.fromkeys(manual, False)
        open_lines = {u[0] for u in pm["unresolved_cross_check"]}  # reported above
        docling = {m[0]: (m[1], m[2]) for m in pm["manual_lines"]}
        for n, (ln, occ, (c, d)) in enumerate(zip(tagged, occurrences(lines), ivs2), 1):
            if (str(ln), occ) in manual:  # P1 decision 34: a hand-set page must equal the pdftotext alignment
                found[(str(ln), occ)] = True
                why = hand_set_problem(ln, manual[(str(ln), occ)], docling.get(n, (c, d)), (c, d), text)
                if why:
                    problems.append(f"{rel}:{n}: {why}")
            elif n not in open_lines and ln.strip() and ln not in ingest.DROP_LINES and (ln.pages[1] < c or d < ln.pages[0]):
                problems.append(f"{rel}:{n}: page map {list(ln.pages)} but aligning to the PDF text layer gives [{c}, {d}]")
        problems += [f"{rel}: {f.name + MANUAL_SUFFIX} entry {k[0]!r} (occurrence {k[1]}) matches no line"
                     for k, ok in found.items() if not ok]
        zero = [p for p, c in checked.items() if c == 0]
        notes.append(f"{rel}: {sum(1 for c in checked.values() if c)} of {len(checked)} pages verified"
                     + (f"; no text-layer check on p{', p'.join(map(str, zero))}" if zero else "")
                     + f"; {len(pm['inferred_lines'])} lines inferred"
                     + f"; {len(pm['manual_lines'])} set by hand")
    return problems, notes


def cmd_pages(a: argparse.Namespace) -> int:
    """(Re)generate the page maps of the current corpus revision stored in each directory."""
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    for d in a.dirs:
        d = (ROOT / d).resolve()
        hits = [(e, fs) for e in manifest["documents"] if (fs := ingest.source_files(ROOT, e)) and fs[0].parent.resolve() == d]
        if not hits:
            die(f"{d}: no corpus.json revision has its Markdown here")
        write_pagemaps(hits[0][1], d / "raw", ROOT / hits[0][0]["source_pdf"])
    return 0


def structure_problems(rev_dir: Path, pdf_sha: str) -> list[str]:
    """P1 decision 39: the revision's raw/ holds one DoclingDocument structure file, bound to the raw Markdown
    and to the registered PDF."""
    raw = rev_dir / "raw"
    rel = raw.relative_to(ROOT).as_posix()
    st, mds = sorted(raw.glob("*.structure.json")), sorted(raw.glob("*.md"))
    if len(st) != 1 or len(mds) != 1:
        return [f"{rel}: expected one *.structure.json and one docling *.md, found {len(st)} and {len(mds)}"]
    try:
        data = json.loads(st[0].read_text(encoding="utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError) as e:
        return [f"{rel}: {st[0].name} is not valid JSON ({e})"]
    out = []
    if data.get("markdown_sha256") != hashlib.sha256(mds[0].read_bytes()).hexdigest():
        out.append(f"{rel}: {st[0].name} was not made with {mds[0].name}")
    if data.get("pdf_sha256") != pdf_sha:
        out.append(f"{rel}: {st[0].name} is not from the registered PDF")
    if not isinstance(data.get("document"), dict) or not isinstance(data.get("models"), dict):
        out.append(f"{rel}: {st[0].name} has no document or models record")
    return out


def registry_problems(e: dict, base: Path) -> list[str]:
    """Missing or invalid source registry fields, and a source PDF that is absent or not the registered bytes."""
    out = []
    for k, allowed in REGISTRY_FIELDS.items():
        v = e.get(k)
        if not isinstance(v, str) or v.strip() in ("", TODO):
            out.append(f"{k} missing")
        elif allowed and v not in allowed:
            out.append(f"{k} {v!r} not in {allowed}")
    pid, spec = e.get("product_id"), e.get("doc_type") == "product_spec"
    if (spec and not (isinstance(pid, str) and pid.strip())) or (not spec and "product_id" in e):
        # S6.2: the product filter keys on product_id; null or blank counts as missing
        out.append("product_id is required for doc_type product_spec and not allowed otherwise")
    elif spec and pid not in json.loads(retrieve.REGISTRY.read_text("utf-8"))["products"]:
        out.append(f"product_id {pid!r} not in product_registry.json")
    sha = e.get("pdf_sha256") or ""
    if sha not in ("", TODO) and not re.fullmatch(r"[0-9a-f]{64}", sha):
        out.append("pdf_sha256 is not 64 lowercase hex digits")
    pdf = ingest.resolve(base, e["source_pdf"]) if e.get("source_pdf") else None
    if pdf and (Path(e["source_pdf"]).expanduser().is_absolute() or not pdf.resolve().is_relative_to(base.resolve())):
        out.append(f"source_pdf must be a path inside {base.name}/ relative to corpus.json: {e['source_pdf']}")
    elif not pdf or not pdf.is_file():
        out.append(f"source_pdf not found: {e.get('source_pdf')}")
    elif re.fullmatch(r"[0-9a-f]{64}", sha) and hashlib.sha256(pdf.read_bytes()).hexdigest() != sha:
        out.append(f"source_pdf sha256 differs from pdf_sha256: {e['source_pdf']}")
    return out


def running_headers(structure: dict) -> tuple[set[str], collections.Counter]:
    """C1.2: texts docling places at one position near the top of two or more pages. Returns the Markdown
    lines they become (`## X` for a section_header, `X` for a text item; page_header items are not exported)
    and per (line, page) how many such items the page has."""
    heights = {int(k): v["size"]["height"] for k, v in structure.get("pages", {}).items()}
    where: dict = collections.defaultdict(set)
    heads: list = []
    paged: set = set()
    for t in structure["texts"]:
        if t["label"] not in ("section_header", "page_header", "text") or not t.get("prov"):
            continue
        pv = t["prov"][0]
        key = (unicodedata.normalize("NFC", t["text"]).strip(), round(pv["bbox"]["t"]), round(pv["bbox"]["l"]))
        if pv["bbox"]["t"] >= 0.9 * heights.get(pv["page_no"], float("inf")):
            where[key].add(pv["page_no"])
            if t["label"] == "page_header":
                paged.add(key)
            if t["label"] != "page_header":
                heads.append((key, pv["page_no"], ("## " if t["label"] == "section_header" else "") + key[0]))
    keys = {k for k, ps in where.items() if len(ps) >= 2}
    # a plain text item counts only where docling also labels that text a page_header on some page
    # (CANopen diagram labels such as `Producer` sit at one top position on two pages but are not headers)
    found = [(line, p) for k, p, line in heads if k in keys and (line.startswith("## ") or k in paged)]
    return {line for line, _ in found}, collections.Counter(found)


def space_context(line: str, m: re.Match) -> tuple[str, str]:
    """Same context as qc.fake_spaces: up to 3 characters each side of the space, within the cell/word."""
    left = line[:m.start()].split(" ")[-1].strip("|")[-3:]
    right = line[m.end():].split(" ")[0].strip("|")[:3]
    return (unicodedata.normalize("NFKC", html.unescape(left)), unicodedata.normalize("NFKC", html.unescape(right)))


def raw_text(pdf: Path, pages: tuple, cache: dict) -> str:
    """NFKC pdftotext text of the pages with line breaks kept (table-row check, C1.3)."""
    raw = cache.setdefault(str(pdf) + "#raw", {})
    for p in range(pages[0], pages[1] + 1):
        if p not in raw:
            raw[p] = unicodedata.normalize("NFKC", qc.page_text(pdf, p))
    return "\n".join(raw[p] for p in range(pages[0], pages[1] + 1))


def build_clean(md: Path, structure_path: Path, pdf: Path, pdf_sha: str, cache: dict) -> dict:
    """C1.1-3: the cleaning sidecar of one Markdown file. Dies on a running header without a single page."""
    lines = ingest.normalize(md.read_text(encoding="utf-8")).split("\n")
    tagged = ingest.load_pagemap(md, lines)
    if tagged is None:
        die(f"{md}: no page map; run `pipeline.py pages {md.parent}` first")
    structure = json.loads(structure_path.read_text(encoding="utf-8"))
    texts, need = running_headers(structure["document"])
    lo, hi = ingest.span(l.pages for l in tagged)
    need = collections.Counter({k: v for k, v in need.items() if lo <= k[1] <= hi})
    drops, spaces, kept = [], [], []
    pages_text = cache.setdefault(str(pdf), {})
    for n, ln in enumerate(tagged, 1):
        x = ("## " + ln[3:].strip()) if ln.startswith("## ") else ln.strip()
        if x in texts:
            if ln.pages[0] != ln.pages[1]:
                die(f"{md.name}:{n}: running header {x!r} spans pages {list(ln.pages)}; set its page in the page map")
            if need[(x, ln.pages[0])] > 0:
                need[(x, ln.pages[0])] -= 1
                drops.append([n, x])
                continue
        for m in qc.SUSPECT_SPACE.finditer(ln):
            left, right = space_context(ln, m)
            for p in range(ln.pages[0], ln.pages[1] + 1):
                if p not in pages_text:
                    pages_text[p] = unicodedata.normalize("NFKC", qc.page_text(pdf, p)).replace("\n", "")
            text = "".join(pages_text[p] for p in range(ln.pages[0], ln.pages[1] + 1))
            joined_line = any(left + right in x or (left.endswith("-") and left[:-1] + right in x)
                              for x in raw_text(pdf, ln.pages, cache).split("\n"))
            if not left or not right or not text.strip():
                kept.append([n, f"{left} {right}", "no text layer" if not text.strip() else "no context"])
            elif f"{left} {right}" in text:
                kept.append([n, f"{left} {right}", "PDF has the space"])
            elif ln.lstrip().startswith("|"):  # C1.3: a break inside a table may separate two cells or items
                if joined_line:
                    spaces.append([n, m.start()])
                else:
                    kept.append([n, f"{left} {right}", "table row: not joined on one PDF line"])
            elif left + right in text or (left.endswith("-") and left[:-1] + right in text):
                spaces.append([n, m.start()])
            else:
                kept.append([n, f"{left} {right}", "joined text not in the PDF text layer"])
    return {"markdown_sha256": ingest.sha256_file(md), "pdf_sha256": pdf_sha, "poppler": poppler_version(),
            "structure_sha256": hashlib.sha256(structure_path.read_bytes()).hexdigest(),
            "pagemap_sha256": hashlib.sha256(md.with_name(md.name + ingest.PAGEMAP_SUFFIX).read_bytes()).hexdigest(),
            "running_headers": drops, "spaces": spaces, "spaces_not_verified": kept,
            "running_headers_without_line": sorted([x, p] for (x, p), c in need.items() for _ in range(c))}


def cmd_clean(a: argparse.Namespace) -> int:
    """(Re)generate the cleaning sidecars of the current corpus revision stored in each directory (C1.1)."""
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    for d in a.dirs:
        d = (ROOT / d).resolve()
        hits = [(e, fs) for e in manifest["documents"] if (fs := ingest.source_files(ROOT, e)) and fs[0].parent.resolve() == d]
        if not hits:
            die(f"{d}: no corpus.json revision has its Markdown here")
        e, files = hits[0]
        st = sorted((d / "raw").glob("*.structure.json"))
        if len(st) != 1:
            die(f"{d}/raw: expected one *.structure.json, found {len(st)}")
        cache: dict = {}
        for f in files:
            sc = build_clean(f, st[0], ROOT / e["source_pdf"], e["pdf_sha256"], cache)
            f.with_name(f.name + ingest.CLEAN_SUFFIX).write_text(
                json.dumps(sc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
            print(f"{f.relative_to(ROOT).as_posix()}: {len(sc['running_headers'])} running headers, "
                  f"{len(sc['spaces'])} spaces removed, {len(sc['spaces_not_verified'])} kept (not verified)")
    return 0


HEAD_NUM = re.compile(r"^(\d+(?:\.\d+)*)(?:\s|$)")
TOC_LINE = re.compile(r"^(\s*)(\S.*?)\s*\.{5,}\s*\d+\s*$")


def heading_tags(pdf: Path, cache: dict) -> dict[str, int]:
    """S4.2: number prefix -> level of the PDF's H1..H6 structure tags (empty for an untagged PDF)."""
    key = "tags:" + str(pdf)
    if key not in cache:
        tree = subprocess.run(["pdfinfo", "-struct-text", str(pdf)], capture_output=True, text=True).stdout.split("\n")
        out: dict[str, int] = {}
        for i, ln in enumerate(tree):
            m = re.match(r"^(\s*)H([1-6]) \(block\)", ln)
            if not m:
                continue
            words = []
            for nxt in tree[i + 1:]:
                if len(nxt) - len(nxt.lstrip()) <= len(m[1]):
                    break
                words += re.findall(r'"(.*)"', nxt)
            n = HEAD_NUM.match(unicodedata.normalize("NFKC", " ".join(words)).strip())
            if n:
                out.setdefault(n[1], int(m[2]))
        cache[key] = out
    return cache[key]


def toc_levels(pdf: Path, cache: dict) -> dict[str, int]:
    """S4.2: squashed title -> level from the indentation of dotted-leader TOC lines (pdftotext -layout)."""
    key = "toc:" + str(pdf)
    if key not in cache:
        text = unicodedata.normalize("NFKC", qc.run("pdftotext", "-layout", str(pdf), "-"))
        found = [(len(m[1]), qc.squash(m[2])) for m in map(TOC_LINE.match, text.split("\n")) if m]
        ranks = {ind: r for r, ind in enumerate(sorted({i for i, _ in found}), 1)}
        cache[key] = {t: ranks[i] for i, t in reversed(found)}  # first occurrence wins
    return cache[key]


def heading_levels(headings: list[tuple[int, str]], tags: dict[str, int], toc: dict[str, int]) -> tuple[list, list]:
    """S4.2: [n, level, source] per heading line, plus tag/numbering disagreements. A tagged document uses
    only its tags; an untagged one its TOC. A heading with neither is a child of the previous heading that
    has one; before any such heading it is top level."""
    out, mismatches, last = [], [], 0
    for n, title in headings:
        num = HEAD_NUM.match(title)
        if tags:
            lvl, src = (tags.get(num[1]), "pdf_tag") if num else (None, "")
            if lvl and len(num[1].split(".")) != lvl:
                mismatches.append([n, title, lvl, len(num[1].split("."))])
        else:
            lvl, src = toc.get(qc.squash(title)), "toc"
        if lvl:
            last = lvl
            out.append([n, lvl, src])
        else:
            out.append([n, last + 1, "child_of_previous" if last else "top"])
    return out, mismatches


def heading_lines(lines: list[str], drop: set[int]) -> list[tuple[int, str]]:
    """(n, title) of the `## ` lines cleaning keeps, outside fenced code blocks (S4.8)."""
    out, fence = [], False
    for n, ln in enumerate(lines, 1):
        if ln.startswith("```"):
            fence = not fence
        elif not fence and ln.startswith("## ") and n not in drop:
            out.append((n, ln[3:].strip()))
    return out


def preamble_roles(lines: list[str], structure: dict, drop: set[int] = frozenset()) -> list[list]:
    """S4.3: role of every non-blank line before the first heading of a docling document, as [n, role]:
    "spec" (the first table), "header:<k>" (a docling section_header line and the text items docling stacks
    below it in the same column, each gap smaller than the line height), else "drawing"."""
    heads = heading_lines(lines, set(drop))
    first = heads[0][0] - 1 if heads else len(lines)  # running headers (drop) do not end the preamble
    items = [t for t in structure["texts"] if t.get("prov") and not t["parent"]["$ref"].startswith("#/pictures")]
    key = lambda s: qc.squash(re.sub(r"^\s*-\s+", "", s))  # noqa: E731
    stacked: dict[str, int] = {}  # squashed text -> header number
    for k, t in enumerate(x for x in items if x["label"] == "section_header" and x["prov"][0]["page_no"] == 1):
        stacked[key(t["text"])] = k
        prev = t["prov"][0]["bbox"]
        for u in items[items.index(t) + 1:]:
            b = u["prov"][0]["bbox"]
            h = prev["t"] - prev["b"]
            if u["prov"][0]["page_no"] != 1 or abs(b["l"] - prev["l"]) >= h or not 0 <= prev["b"] - b["t"] < h:
                break
            stacked[key(u["text"])] = k
            prev = b
    roles, table_seen, in_spec = [], False, False
    for n, ln in enumerate(lines[:first], 1):
        if not ln.strip() or ln.strip() in ingest.DROP_LINES or n in drop:
            in_spec = False  # the spec table ends at the first non-row line
            continue
        if ingest.TOC_ROW.match(ln.strip()) or (roles and roles[-1] == [n - 1, "toc"] and ingest.TABLE_SEP.match(ln.strip())):
            roles.append([n, "toc"])  # a TOC row (or its separator) cleaning drops; never the spec table
            in_spec = False
            continue
        if ln.lstrip().startswith("|"):
            if not table_seen or in_spec:
                table_seen = in_spec = True
                roles.append([n, "spec"])
            else:
                roles.append([n, "drawing"])
            continue
        in_spec = False
        nxt = next((x for x in lines[n:first] if x.strip()), "")
        if not ln.lstrip().startswith("|") and ingest.TOC_ROW.match(nxt.strip()):
            roles.append([n, "toc"])  # the title of a table of contents whose rows cleaning drops
            continue
        k = stacked.get(key(ln))
        roles.append([n, f"header:{k}" if k is not None else "drawing"])
    return roles


def build_sections(md: Path, structure_path: Path, pdf: Path, pdf_sha: str, cache: dict) -> dict:
    """S4.1: the structure sidecar of one Markdown file. Levels are given to the heading lines that
    cleaning keeps (running headers removed first)."""
    sc = json.loads(md.with_name(md.name + ingest.CLEAN_SUFFIX).read_text(encoding="utf-8"))
    drop = {n for n, _ in sc["running_headers"]}
    lines = ingest.normalize(md.read_text(encoding="utf-8")).split("\n")
    heads = heading_lines(lines, drop)
    levels, mismatches = heading_levels(heads, heading_tags(pdf, cache), toc_levels(pdf, cache))
    structure = json.loads(structure_path.read_text(encoding="utf-8"))["document"]
    docling_md = not ingest.SOURCE_HEADER.match(lines[0]) if lines else False
    return {"preamble": preamble_roles(lines, structure, drop) if docling_md else [], "markdown_sha256": ingest.sha256_file(md), "pdf_sha256": pdf_sha, "poppler": poppler_version(),
            "structure_sha256": hashlib.sha256(structure_path.read_bytes()).hexdigest(),
            "clean_sha256": hashlib.sha256(md.with_name(md.name + ingest.CLEAN_SUFFIX).read_bytes()).hexdigest(),
            "levels": levels, "level_mismatches": mismatches}


def revision_at(d: Path) -> tuple[dict, list[Path], Path]:
    """The corpus revision whose Markdown is in directory d, its files and its docling structure file."""
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    d = (ROOT / d).resolve()
    hits = [(e, fs) for e in manifest["documents"] if (fs := ingest.source_files(ROOT, e)) and fs[0].parent.resolve() == d]
    if not hits:
        die(f"{d}: no corpus.json revision has its Markdown here")
    st = sorted((d / "raw").glob("*.structure.json"))
    if len(st) != 1:
        die(f"{d}/raw: expected one *.structure.json, found {len(st)}")
    return hits[0][0], hits[0][1], st[0]


def cmd_sections(a: argparse.Namespace) -> int:
    """(Re)generate the structure sidecars of the revision in each directory (S4.1)."""
    for d in a.dirs:
        e, files, st = revision_at(Path(d))
        cache: dict = {}
        for f in files:
            sd = build_sections(f, st, ROOT / e["source_pdf"], e["pdf_sha256"], cache)
            f.with_name(f.name + ingest.SECTIONS_SUFFIX).write_text(
                json.dumps(sd, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
            src = collections.Counter(x[2] for x in sd["levels"])
            print(f"{f.relative_to(ROOT).as_posix()}: {len(sd['levels'])} headings {dict(src)}, "
                  f"{len(sd['level_mismatches'])} tag/numbering mismatches")
    return 0


def sections_problems(files: list[Path], pdf_sha: str) -> list[str]:
    """S4.1: every active Markdown has a structure sidecar bound to its bytes, PDF, structure file,
    cleaning sidecar and poppler."""
    out = []
    for f in files:
        rel, side = f.relative_to(ROOT).as_posix(), f.with_name(f.name + ingest.SECTIONS_SUFFIX)
        run = f"run `pipeline.py sections {f.parent.relative_to(ROOT).as_posix()}`"
        if not side.exists():
            out.append(f"{rel}: no structure sidecar; {run}")
            continue
        sd = json.loads(side.read_text(encoding="utf-8"))
        st = sorted((f.parent / "raw").glob("*.structure.json"))
        clean = f.with_name(f.name + ingest.CLEAN_SUFFIX)
        if sd.get("markdown_sha256") != ingest.sha256_file(f) or sd.get("pdf_sha256") != pdf_sha:
            out.append(f"{rel}: structure sidecar does not match the Markdown or PDF; {run}")
        elif len(st) != 1 or sd.get("structure_sha256") != hashlib.sha256(st[0].read_bytes()).hexdigest():
            out.append(f"{rel}: structure sidecar does not match raw/*.structure.json; {run}")
        elif not clean.exists() or sd.get("clean_sha256") != hashlib.sha256(clean.read_bytes()).hexdigest():
            out.append(f"{rel}: cleaning sidecar changed since the structure sidecar was made; {run}")
        elif sd.get("poppler") != poppler_version():
            out.append(f"{rel}: structure sidecar made with {sd.get('poppler')!r}, this machine has {poppler_version()!r}; {run}")
    return out


def clean_problems(files: list[Path], pdf_sha: str) -> list[str]:
    """C1.1: every active Markdown has a cleaning sidecar bound to its bytes, PDF, structure file and poppler."""
    out = []
    for f in files:
        rel, side = f.relative_to(ROOT).as_posix(), f.with_name(f.name + ingest.CLEAN_SUFFIX)
        run = f"run `pipeline.py clean {f.parent.relative_to(ROOT).as_posix()}`"
        if not side.exists():
            out.append(f"{rel}: no cleaning sidecar; {run}")
            continue
        sc = json.loads(side.read_text(encoding="utf-8"))
        st = sorted((f.parent / "raw").glob("*.structure.json"))
        if sc.get("markdown_sha256") != ingest.sha256_file(f) or sc.get("pdf_sha256") != pdf_sha:
            out.append(f"{rel}: cleaning sidecar does not match the Markdown or PDF; {run}")
        elif len(st) != 1 or sc.get("structure_sha256") != hashlib.sha256(st[0].read_bytes()).hexdigest():
            out.append(f"{rel}: cleaning sidecar does not match raw/*.structure.json; {run}")
        elif sc.get("pagemap_sha256") != hashlib.sha256(f.with_name(f.name + ingest.PAGEMAP_SUFFIX).read_bytes()).hexdigest():
            out.append(f"{rel}: page map changed since the cleaning sidecar was made; {run}")
        elif sc.get("poppler") != poppler_version():
            out.append(f"{rel}: cleaning sidecar made with {sc.get('poppler')!r}, this machine has {poppler_version()!r}; {run}")
    return out


def update_sets() -> tuple:
    """Question sets `update` remaps and validates (sealed ones print ids only). Benchmark-8 item 1 adds the two v7 files,
    Generation-1 item 15 the Benchmark-9 file, Benchmark-10 item 1 the F file (holdout_v7_fact10) and the renamed I file
    (holdout_v7_ident); the archived holdout_v8_ident name stays last (never written; a missing file is skipped);
    holdout_v5 / holdout_v6 / dev_v5 are not in this list (unchanged here, recorded as a gap)."""
    return (benchmark.BENCH, retrieve.HOLDOUT, benchmark.BENCH_V2, benchmark.HOLDOUT_V2, benchmark.HOLDOUT_V3,
            benchmark.BENCH_EN, benchmark.HOLDOUT_V4, benchmark.HOLDOUT_V7_GATE, benchmark.HOLDOUT_V7_FACT,
            gen1_sets.HOLDOUT_V7_FACT10, gen1_sets.HOLDOUT_V7_IDENT,  # Benchmark-10 item 1 (paths from gen1_sets)
            gen1_sets.HOLDOUT_V8_IDENT)  # Generation-1 item 15: Benchmark-9 (archived by Benchmark-10 item 16)


def cmd_update(a: argparse.Namespace) -> int:
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    try:
        active = ingest.validate_manifest(manifest, ROOT)
    except ingest.ManifestError as e:
        die(f"manifest: {e}")
    print(f"PASS manifest: {len(active)} active revisions")

    bad = [f"{e['doc_id']}/{e['version']}: {p}" for e, _ in active for p in registry_problems(e, ROOT)]
    if bad:
        die("source registry:\n  " + "\n  ".join(bad))
    print("PASS source registry: fields complete, every source PDF matches its pdf_sha256")

    bad = [f"{e['doc_id']}/{e['version']}: {p}" for e, files in active
           for p in structure_problems(files[0].parent, e["pdf_sha256"])]
    if bad:
        die("docling structure:\n  " + "\n  ".join(bad))
    print("PASS docling structure: every revision keeps its DoclingDocument, bound to its raw Markdown and PDF")

    if not shutil.which("pdftotext"):
        die("page maps: pdftotext not found; install poppler-utils")
    bad, notes = [], []
    for e, files in active:
        b, n = pagemap_problems(files, ROOT / e["source_pdf"], e["pdf_sha256"], {})
        bad += [f"{e['doc_id']}/{e['version']}: {x}" for x in b]
        notes += n
    if bad:
        die("page maps:\n  " + "\n  ".join(bad))
    print("PASS page maps: every Markdown line has a page interval; no line contradicts the PDF text layer")
    for n in notes:
        print("  " + n)

    bad = [f"{e['doc_id']}/{e['version']}: {x}" for e, files in active for x in clean_problems(files, e["pdf_sha256"])]
    if bad:
        die("cleaning sidecars:\n  " + "\n  ".join(bad))
    print("PASS cleaning sidecars: every active Markdown has a current cleaning sidecar")

    bad = [f"{e['doc_id']}/{e['version']}: {x}" for e, files in active for x in sections_problems(files, e["pdf_sha256"])]
    if bad:
        die("structure sidecars:\n  " + "\n  ".join(bad))
    print("PASS structure sidecars: every active Markdown has a current structure sidecar")

    approvers = manifest.get("approvers", [])
    unapproved = []
    for e, files in active:
        d = files[0].parent
        log, rep = d / "CONVERSION_LOG.md", d / "QC_REPORT.md"
        name = f"{e['doc_id']}/{e['version']} ({d.relative_to(ROOT).as_posix()})"
        if not rep.exists() or not approved_by(log, approvers):
            unapproved.append(name)
        elif stale_report(rep, files):
            unapproved.append(name + " QC_REPORT.md is older than the Markdown; re-run qc.py --out")
    if unapproved:
        die("not QC-approved (needs QC_REPORT.md and `Approved: YYYY-MM-DD <name>` in CONVERSION_LOG.md, "
            f"<name> one of corpus.json approvers {approvers}): " + ", ".join(unapproved))
    logs = [f"{e['doc_id']}/{e['version']}: {x}" for e, files in active for x in qc.log_mismatches(files[0].parent)]
    if logs:
        die("CONVERSION_LOG 修改後 text not in the Markdown (a logged fix was never applied; fix it in a new revision, "
            f"or list a row a later revision replaced under '{qc.LOG_SUPERSEDED}' in CONVERSION_LOG.md):\n  " + "\n  ".join(logs))
    print("PASS QC approval: every active revision approved; every logged fix is in its Markdown")

    registered = {(e["doc_id"], e["version"]) for e in manifest["documents"]}
    for log in sorted((ROOT / "sources").glob("*/*/CONVERSION_LOG.md")):
        entry_f = log.parent / "raw" / "entry.json"
        if entry_f.exists() and approved_by(log, approvers):
            entry = json.loads(entry_f.read_text(encoding="utf-8"))
            if (entry["doc_id"], entry["version"]) not in registered:
                print(f"NOTE approved but not in corpus.json; add this entry and set is_current=false on the old revision of {entry['doc_id']}:")
                print(json.dumps(entry, ensure_ascii=False, indent=2))

    report = ingest.ingest(MANIFEST, ROOT / "index")
    print(f"PASS ingest: {report['total_chunks']} chunks, {report['total_blocks']} blocks, {len(report['warnings'])} warnings")

    chunks = benchmark.load_jsonl(benchmark.CHUNKS)
    sets = [(pth, benchmark.full_set(pth)) for pth in update_sets() if pth.exists()]
    remapped = []
    for path, full in sets:  # validate every set before writing any
        qs = benchmark.load_jsonl(path)
        sealed = benchmark.sealed(path)  # BV1 rule 7 / BV2 item 2: print question ids only, never holdout text
        problems = benchmark.remap(qs, chunks)
        if problems:
            for p in problems:
                print("  " + (p.split(":")[0] if sealed else p))
            die(f"{path.name} remap: {len(problems)} ground-truth entries need a human (benchmark files not changed)")
        for q in qs:
            q["relevant_chunk_ids"] = benchmark.resolve_chunk_ids(q, chunks)
        errs = benchmark.validate(qs, chunks, full_set=full) + gen1_sets.lang_problems(qs)  # hi9- / hf10- / hg10- language notes
        if errs:
            for e in errs:
                print("  " + (e.split(":")[0] if sealed else e))
            die(f"{path.name} validate: {len(errs)} errors (benchmark files not changed)")
        remapped.append((path, qs))
    for path, qs in remapped:
        path.write_text("".join(json.dumps(q, ensure_ascii=False, sort_keys=True) + "\n" for q in qs),
                        encoding="utf-8", newline="\n")
        print(f"PASS benchmark: {path.name} {len(qs)} questions remapped and valid")

    r = subprocess.run([sys.executable, "-m", "pytest", "-q", str(ROOT / "test_rag.py")], cwd=ROOT,
                       capture_output=True, text=True)
    if r.returncode:
        print(r.stdout[-2000:])
        die("tests")
    print("PASS tests: " + r.stdout.strip().splitlines()[-1])

    o = retrieve.write_results()  # report only; a low score never fails the run (MILESTONES B0, B1)
    print(f"B0/B1 BM25 ablation -> {retrieve.RESULTS.relative_to(ROOT)}, {retrieve.RESULTS_B1.relative_to(ROOT)}")
    retrieve.print_table(o["ablation"])
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("convert", help="PDF -> new revision directory + QC report")
    c.add_argument("--doc-id", required=True)
    c.add_argument("--version", required=True)
    c.add_argument("--pdf", required=True)
    c.add_argument("--title", required=True)
    c.add_argument("--from-raw", help="directory with convert_pdf.py output of the same PDF (skips docling)")
    c.add_argument("--sections", help="regex of chapter heading lines; '' = one file headed 'whole document'")
    sub.add_parser("update", help="validate, ingest, remap benchmark, test")
    pg = sub.add_parser("pages", help="(re)generate the page maps of the revision in each directory")
    pg.add_argument("dirs", nargs="+")
    cl = sub.add_parser("clean", help="(re)generate the cleaning sidecars of the revision in each directory")
    cl.add_argument("dirs", nargs="+")
    se = sub.add_parser("sections", help="(re)generate the structure sidecars of the revision in each directory")
    se.add_argument("dirs", nargs="+")
    a = ap.parse_args()
    return {"convert": cmd_convert, "update": cmd_update, "pages": cmd_pages, "clean": cmd_clean,
            "sections": cmd_sections}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
