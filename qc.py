#!/usr/bin/env python3
"""Conversion QC gate: compare converted Markdown against its original PDF.

The PDF is canonical evidence (MILESTONES decision 20). This program only
flags; a human (or agent) reviews the report, fixes the Markdown, logs each
fix in CONVERSION_LOG.md and adds an `Approved:` line (P1 item 6).

Checks per Markdown file (page range from its `<!-- source: ... pages N-M -->`
header, else the whole PDF):
  1. numeric / hex / parameter tokens in the Markdown that the PDF pages lack
  2. PDF text-layer cells (layout runs) whose text is missing from the Markdown
  3. CJK characters in the Markdown that the PDF pages lack
     (catches simplified-character substitution without flagging simplified
     characters that the PDF itself contains)
Plus two mandatory human-review lists, because column misalignment keeps
every token and slips past checks 1-3:
  4. table pages (text layer laid out in columns)
  5. image pages (embedded images; text inside them is not in the text layer)
Plus one program check for column misalignment (operator 2026-10-20):
  6. table rows: each Markdown table row is aligned left to right with the
     PDF layout line holding most of its text; flags a short value cell
     spread over neighbouring PDF columns ("5 6"), a cell found left of an
     earlier cell (shifted row), and a row whose cells sit on distant lines.
     It narrows the human review of check 4; it does not replace it.

Usage: python3 qc.py <pdf> <markdown>... [--out QC_REPORT.md]
Needs poppler-utils (pdftotext, pdfinfo, pdfimages).
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import html
import re
import subprocess
import sys
import unicodedata
from pathlib import Path

HEADER = re.compile(r"<!--\s*source:.*?pages\s+(\d+)\s*-\s*(\d+)")
TOKEN = re.compile(r"(?<![0-9A-Za-z])(?:0x[0-9A-Fa-f]+|[0-9A-Fa-f]{2,8}h|\d{2}-\d{2}|\d+(?:\.\d+)?)(?![0-9A-Za-z])")
CJK = re.compile(r"[㐀-鿿豈-﫿]")
MIN_LINE = 8  # normalized chars; shorter PDF lines are too ambiguous to look up


def run(*cmd: str) -> str:
    return subprocess.run(cmd, capture_output=True, text=True, check=True).stdout


def n_pages(pdf: Path) -> int:
    return int(re.search(r"^Pages:\s+(\d+)", run("pdfinfo", str(pdf)), re.M)[1])


def page_text(pdf: Path, page: int, layout: bool = False) -> str:
    args = ["pdftotext", "-f", str(page), "-l", str(page)] + (["-layout"] if layout else []) + [str(pdf), "-"]
    return unicodedata.normalize("NFKC", run(*args))


def squash(s: str) -> str:
    """Comparison form: NFKC, entities decoded, Markdown markup and all whitespace removed."""
    s = unicodedata.normalize("NFKC", html.unescape(s)).replace("\\", "")
    s = re.sub(r"[\u2010-\u2015\u2212]", "-", s)  # dash variants
    return re.sub(r"[\s|#*`>]+|-{3,}", "", s)


def md_range(md: str, total: int) -> tuple[int, int]:
    m = HEADER.search(md.split("\n", 1)[0])
    return (int(m[1]), int(m[2])) if m else (1, total)


def is_table_page(layout_text: str) -> bool:
    rows = [l for l in layout_text.splitlines() if re.search(r"\S {3,}\S", l.strip())]
    return len(rows) >= 5


MIN_IMAGE_SQIN = 3.0  # placed size; skips logos and icons (company logo is ~0.7 sq in)


def image_pages(pdf: Path) -> set[int]:
    pages = set()
    for line in run("pdfimages", "-list", str(pdf)).splitlines()[2:]:
        f = line.split()
        if len(f) > 13 and f[2] == "image" and int(f[3]) / int(f[12]) * int(f[4]) / int(f[13]) >= MIN_IMAGE_SQIN:
            pages.add(int(f[0]))
    return pages


def furniture_key(squashed: str) -> str:
    return re.sub(r"\d+", "#", squashed)  # "Page 12 of 173" and "Page 13 of 173" are the same footer


def furniture(texts: dict[int, str]) -> set[str]:
    """Lines repeated on at least half the pages (>= 3): headers, footers, notices."""
    seen = collections.Counter(k for t in texts.values() for k in {furniture_key(squash(l)) for l in t.splitlines()} if k)
    return {s for s, n in seen.items() if n >= 3 and n >= len(texts) / 2}


ROW_TOKEN = re.compile(r"[0-9A-Za-z][0-9A-Za-z_~.\-]*")
ROW_WINDOW = 4  # non-blank PDF lines; tuned on CANopen v8 (pre-fix vs conv2), see MILESTONES P1 item 5


def row_tokens(s: str) -> list[str]:
    return [t.lower().rstrip(".-") for t in ROW_TOKEN.findall(unicodedata.normalize("NFKC", html.unescape(s)))]


def table_cells(line: str) -> list[str]:
    if not line.startswith("|") or re.fullmatch(r"[|\s:-]+", line):
        return []
    return [c.strip() for c in line.strip().strip("|").split("|")]


def layout_lines(layouts: dict[int, str], a: int, b: int) -> list[list[list[str]]]:
    """Non-blank PDF layout lines of pages a..b, each as cells (text runs split on 2+ spaces) of tokens."""
    return [[row_tokens(m.group()) for m in re.finditer(r"\S+(?: \S+)*", l)]
            for p in range(a, b + 1) for l in layouts[p].splitlines() if l.strip()]


def check_rows(md: str, lines: list[list[list[str]]]) -> list[tuple[int, str, str]]:
    """Check 6: (Markdown line, kind, cell) for table rows that do not line up with the PDF."""
    occ = collections.defaultdict(set)
    for i, cells in enumerate(lines):
        for c in cells:
            for t in c:
                occ[t].add(i)
    rows = md.splitlines()
    parsed = [table_cells(r) for r in rows]
    out = []
    for n, cells in enumerate(parsed):
        if not cells:
            continue
        # a cell equal to the same column one row up or down is a merged cell repeated over its
        # rows (decision 26); its PDF text sits once, maybe on another line
        nb = [x for x in (parsed[n - 1] if n else [], parsed[n + 1] if n + 1 < len(parsed) else []) if x]
        vert = {ci for ci, c in enumerate(cells) if c and any(ci < len(x) and x[ci] == c for x in nb)}
        known = {t for c in cells for t in row_tokens(c) if t in occ}
        if len(known) < 2:
            continue
        own = {t for ci, c in enumerate(cells) if ci not in vert for t in row_tokens(c) if t in occ}
        anchor = own if len(own) >= 2 else known
        votes = collections.Counter(i for t in anchor for i in occ[t])
        L = max(votes, key=lambda i: (votes[i], -i))
        far = [c for ci, c in enumerate(cells) if ci not in vert and (ts := set(row_tokens(c)) & known)
               and not any(abs(i - L) <= ROW_WINDOW for t in ts for i in occ[t])]
        if far:
            out.append((n + 1, "列內容散在不同行", " / ".join(far)))
            continue
        pc, ptr, prev, last, flag = lines[L], 0, None, None, None
        for ci, c in enumerate(cells):
            if ci in vert:  # merged over rows: its text sits on another PDF line
                continue
            if not c or c == last:  # empty, or merged across columns
                last = c or last
                continue
            last = c
            ts = row_tokens(c)
            hit, strong, behind = [], [], False
            for t in ts:
                k = next((k for k in range(ptr, len(pc)) if t in pc[k]), None)
                if k is None:  # one- and two-character tokens are too common to place
                    behind |= len(t) >= 3 and any(t in pc[j] for j in range(ptr))
                    continue
                hit.append(k)
                if len(t) >= 3 and sum(t in x for x in pc) == 1:
                    strong.append(k)
            short = len(ts) <= 3  # long prose repeats words from other columns; only short cells are judged
            if short and len(set(hit)) > 1 and all(re.search(r"\d", t) for t in ts) \
                    and max(hit) - min(hit) == len(set(hit)) - 1:
                flag = flag or ("一格含多欄的值", c)
            # sharing a PDF cell with the previous md cell is fine (pdftotext joins close columns);
            # with filled md cells between them the row is shifted
            if short and strong and min(strong) == ptr and prev is not None and any(cells[j] for j in range(prev + 1, ci)):
                flag = flag or ("欄位順序與 PDF 不同", c)
            if hit:
                ptr, prev = max(hit), ci
            elif short and behind:
                flag = flag or ("欄位順序與 PDF 不同", c)
        if flag:
            out.append((n + 1, *flag))
    return out


def check(pdf: Path, md_paths: list[Path]) -> tuple[str, int]:
    total = n_pages(pdf)
    imgs = image_pages(pdf)
    texts = {p: page_text(pdf, p) for p in range(1, total + 1)}
    layouts = {p: page_text(pdf, p, layout=True) for p in range(1, total + 1)}
    furn = furniture(texts)
    out, findings = [f"# QC report: {pdf.name}", ""], 0
    covered: set[int] = set()
    bodies, rows = [], []
    for mp in md_paths:
        md = mp.read_text(encoding="utf-8")
        a, b = md_range(md, total)
        covered |= set(range(a, b + 1))
        body = md.split("\n", 1)[1] if HEADER.search(md.split("\n", 1)[0]) else md
        bodies.append(body)
        md_n = unicodedata.normalize("NFKC", html.unescape(body))
        pdf_n = "\n".join(texts[p] for p in range(a, b + 1))
        extra_tok = sorted(set(TOKEN.findall(md_n)) - set(TOKEN.findall(pdf_n)))
        extra_cjk = sorted(set(CJK.findall(md_n)) - set(CJK.findall(pdf_n)))
        findings += len(extra_tok) + len(extra_cjk)
        rows += [(mp.name, *r) for r in check_rows(md, layout_lines(layouts, a, b))]
        out += [f"## {mp.name} (PDF p{a}-{b}, sha256 {hashlib.sha256(md.encode()).hexdigest()[:16]})", "",
                f"- 1. Markdown 有、PDF 沒有的數值 token（{len(extra_tok)}）：" + (" ".join(f"`{t}`" for t in extra_tok) or "無"),
                f"- 3. Markdown 有、PDF 沒有的中日韓字元（{len(extra_cjk)}）：" + ("".join(extra_cjk) or "無"), ""]
    # missing content is checked against the whole document, so chapter files with
    # overlapping page ranges do not report each other's text as missing
    sq = squash("\n".join(bodies))
    missing, table_pages, review_imgs, reflowed = [], [], {}, 0
    for p in sorted(covered):
        if is_table_page(layouts[p]):
            table_pages.append(p)
        if p in imgs:
            review_imgs[p] = len(squash(texts[p]))
        # layout cells (text runs split on 2+ spaces): line wrapping and column order do not matter
        for line in layouts[p].splitlines():
            for cell in re.split(r" {2,}", line.strip()):
                c = squash(cell)
                if len(c) < MIN_LINE or c in sq or furniture_key(c) in furn:
                    continue
                # every word present: same text, different wrapping/column order (table pages, check 4)
                if all(squash(w) in sq for w in cell.split() if len(squash(w)) >= 3):
                    reflowed += 1
                else:
                    missing.append((p, cell))
    findings += len(missing)
    out += [f"## 2. PDF 有、Markdown 沒有的文字片段（{len(missing)}）", ""]
    out += [f"- p{p}: {c}" for p, c in missing] or ["無"]
    out += ["", f"另有 {reflowed} 個片段的每個詞都在 Markdown 裡、只是換行或欄位順序不同（多半是窄欄表格），由第 4 節人工核對涵蓋。"]
    out += ["", "## 4. 必須人工核對的表格頁（欄位錯位不會被 1–3 抓到）", "",
            ", ".join(f"p{p}" for p in table_pages) or "無", ""]
    out += ["## 5. 必須人工核對的圖片頁（圖內文字不在文字層；括號內為該頁文字層字數）", "",
            ", ".join(f"p{p}({n})" for p, n in sorted(review_imgs.items())) or "無", ""]
    findings += len(rows)
    out += [f"## 6. 表格列與 PDF 對不上（{len(rows)}；疑似欄位錯位，逐列對 PDF）", ""]
    out += [f"- {f}:{n} {kind}：`{c[:80]}`" for f, n, kind, c in rows] or ["無"]
    out += ["", f"自動檢查項目數：{findings}。不論是否為 0，第 4、5 節都要人工核對後才能核准。", ""]
    return "\n".join(out), findings


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("pdf", type=Path)
    ap.add_argument("markdown", type=Path, nargs="+")
    ap.add_argument("--out", type=Path)
    a = ap.parse_args()
    report, _ = check(a.pdf, sorted(a.markdown))
    if a.out:
        a.out.write_text(report, encoding="utf-8", newline="\n")
    else:
        sys.stdout.write(report)
    return 0


if __name__ == "__main__":
    sys.exit(main())
