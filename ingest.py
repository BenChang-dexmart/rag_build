#!/usr/bin/env python3
"""Ingest Dexmart technical markdown into a chunk index (Milestone 1).

Pipeline per enabled, current revision in corpus.json:
  load physical markdown files -> normalize (NFC, newlines) -> conservative
  line cleaning -> sections (## headings) -> atomic blocks (paragraph / table)
  -> chunks (blocks packed to SOFT_LIMIT, never above HARD_LIMIT) -> JSONL.

Outputs under --out (default: index/):
  chunks.jsonl   one chunk per line (canonical evidence text, NFC)
  blocks.jsonl   every source block (before oversized splitting), for tests
  report.json    counts and warnings
  cleaned/{doc_id}/{version}/{file}.md   cleaned text per physical file

Everything is deterministic: manifest order, sorted globs, sort_keys JSON.
"""
from __future__ import annotations

import argparse
import collections
import glob
import hashlib
import html
import json
import re
import shutil
import sys
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path

SOFT_LIMIT = 1500  # chars: target chunk size
HARD_LIMIT = 3000  # chars: no emitted chunk may exceed this
DROP_LINES = ("<!-- image -->", "[圖]")  # exact-line placeholders with no content
TOC_ROW = re.compile(r"^\|.*\.{5,}.*\|$")  # docling table-of-contents rows
SOURCE_HEADER = re.compile(
    r"^<!-- source: (?P<pdf>.+?) \(sha256 [0-9a-f]+\) \| (?P<section>.+?)"
    r" \| pages (?P<a>\d+)-(?P<b>\d+) \|.*-->$"
)
TABLE_SEP = re.compile(r"^\|[\s:|-]+\|$")
PAGEMAP_SUFFIX = ".pagemap.json"  # sidecar: page interval per normalized line (MILESTONES P1 decisions 24-28)
CLEAN_SUFFIX = ".clean.json"  # sidecar: running-header lines and fake spaces verified against the PDF (MILESTONES C1)
SECTIONS_SUFFIX = ".sections.json"  # sidecar: heading levels from PDF tags / TOC (MILESTONES S4)
INTERNAL_HOSTS = ("dexmart.atlassian.net",)  # C1.4: links that must not reach a customer
_HOSTS = "|".join(re.escape(h) for h in INTERNAL_HOSTS)
INTERNAL_LINK = re.compile(rf"\[([^\]]*)\]\(https?://(?:{_HOSTS})[^)]*\)")
INTERNAL_URL = re.compile(rf"https?://(?:{_HOSTS})[!-~]*?(?=[.,;:]?(?:[\s|)\]>]|[^!-~]|$))")  # ASCII URL chars only
URL_MASK = "[內部連結]"
ENTITY = re.compile(r"&(?:[A-Za-z][A-Za-z0-9]*|#[0-9]+|#[xX][0-9A-Fa-f]+);")  # C1.6: only entities with ";"
WORD_BULLET = re.compile(r"^(\s*)- o (?=\S)")  # C1.5: Word level-2 bullet glyph exported as text


class PageMapError(ValueError):
    pass


class Line(str):
    """A source line carrying its PDF page interval `pages` = (lo, hi), or None.
    Being a str, it passes unchanged through cleaning, sectioning and blocking.
    A heading line also carries its `level` (S4.2), None when unknown, and `figure_before` (S4.6):
    an image placeholder that cleaning dropped sat between it and the previous kept line."""
    pages: tuple[int, int] | None = None
    level: int | None = None
    figure_before: bool = False
    role: str | None = None  # S4.3: preamble role from the structure sidecar ("spec", "header:<k>", "drawing")


def relined(old: str, text: str) -> str:
    """`text` carrying every attribute of `old` (str methods return plain str and drop them)."""
    if not isinstance(old, Line):
        return text
    ln = Line(text)
    ln.__dict__.update(old.__dict__)
    return ln


def load_sections(path: Path) -> dict | None:
    """The structure sidecar `<path>.sections.json` (S4.1), None if absent; a stale one raises."""
    side = path.with_name(path.name + SECTIONS_SUFFIX)
    if not side.exists():
        return None
    sd = json.loads(side.read_text(encoding="utf-8"))
    if sd.get("markdown_sha256") != sha256_file(path):
        raise PageMapError(f"{side.name} does not match {path.name}; run `pipeline.py sections {path.parent}`")
    return sd


def apply_levels(lines: list[str], sd: dict) -> list[str]:
    """Set `level` on the sidecar's heading lines and `role` on its preamble lines (numbers refer to the
    normalized source lines)."""
    out = list(lines)

    def tag(n: int, **kw) -> None:
        ln = out[n - 1] if isinstance(out[n - 1], Line) else Line(out[n - 1])
        ln = relined(ln, str(ln))
        ln.__dict__.update(kw)
        out[n - 1] = ln

    for n, lvl, _src in sd["levels"]:
        if not out[n - 1].startswith("## "):
            raise PageMapError(f"structure sidecar line {n} is not a heading")
        tag(n, level=lvl)
    for n, role in sd.get("preamble", []):
        if not out[n - 1].strip():  # a `## ` line here is code inside a fence (pipeline.heading_lines)
            raise PageMapError(f"structure sidecar preamble line {n} is blank")
        tag(n, role=role)
    return out


def split_preamble(sec: "Section") -> list["Section"]:
    """S4.3: a preamble whose lines carry roles becomes one section per role, ordered by first line.
    Lines keep their source order; lines that were not adjacent in the source stay separate paragraphs,
    except the text docling stacks under a preamble header, which joins into one paragraph."""
    roles = [getattr(ln, "role", None) for ln in sec.lines]
    if not any(roles):
        return [sec]
    out: dict[str, Section] = {}
    last: dict[str, int] = {}
    for i, (ln, role) in enumerate(zip(sec.lines, roles)):
        if not role:
            if ln.strip():
                raise PageMapError(f"preamble line without a role in the structure sidecar: {str(ln)[:60]!r}")
            continue
        if role not in out:
            if role == "spec":
                title, src = first_cell(ln), "table_header"
            elif role == "drawing":
                title, src = "圖面", "generated"
            elif role == "toc":
                title, src = None, None
            else:
                title, src = ln.strip(), "preamble_header"
            out[role] = Section(title or "", "preamble", title_source=src, kind=role if role in ("drawing", "toc") else None)
        elif last[role] != i - 1 and not (role.startswith("header:") and len(out[role].lines) > 1):
            out[role].lines.append("")
        out[role].lines.append(ln)
        if role.startswith("header:") and len(out[role].lines) == 1:
            out[role].lines.append("")  # the header line is its own paragraph
        last[role] = i
    return list(out.values())


def section_path(stack: list[tuple[int, str, bool]], heading_lines: list[str]) -> list[str]:
    """S4.2: update the open-heading stack with a heading run and return the path of titles. A heading
    closes every open heading at its level or deeper; a heading without a level only extends the run."""
    for h in heading_lines:
        lvl = getattr(h, "level", None)
        if lvl is None:  # no sidecar: one level below the last levelled heading still open
            lvl = next((l for l, _, levelled in reversed(stack) if levelled), 0) + 1
            levelled = False
        else:
            levelled = True
        while stack and stack[-1][0] >= lvl:
            stack.pop()
        stack.append((lvl, h[3:].strip(), levelled))
    return [t for _, t, _ in stack]


def load_clean(path: Path) -> dict | None:
    """The cleaning sidecar `<path>.clean.json` (C1.1), None if absent; a stale one raises."""
    side = path.with_name(path.name + CLEAN_SUFFIX)
    if not side.exists():
        return None
    sc = json.loads(side.read_text(encoding="utf-8"))
    if sc.get("markdown_sha256") != sha256_file(path):
        raise PageMapError(f"{side.name} does not match {path.name}; run `pipeline.py clean {path.parent}`")
    return sc


def apply_clean(lines: list[str], sc: dict, stats: dict) -> list[str]:
    """Drop the sidecar's running-header lines and remove its verified fake spaces (C1.2-3).
    Line numbers and columns refer to the normalized source lines; each is checked before use."""
    drop = {n for n, _ in sc["running_headers"]}
    cols: dict[int, list[int]] = {}
    for n, c in sc["spaces"]:
        cols.setdefault(n, []).append(c)
    out = []
    for n, ln in enumerate(lines, 1):
        if n in drop:
            if dict(sc["running_headers"])[n] != (("## " + ln[3:].strip()) if ln.startswith("## ") else ln.strip()):
                raise PageMapError(f"clean sidecar line {n} is not the recorded running header")
            stats["dropped_running_header"] = stats.get("dropped_running_header", 0) + 1
            continue
        if n in cols:
            s = str(ln)
            for c in sorted(cols[n], reverse=True):
                if s[c] != " ":
                    raise PageMapError(f"clean sidecar line {n} col {c} is not a space")
                s = s[:c] + s[c + 1:]
            stats["removed_fake_space"] = stats.get("removed_fake_space", 0) + len(cols[n])
            ln = relined(ln, s)
        out.append(ln)
    return out


def clean_text(ln: str, stats: dict) -> str:
    """In-line rules that need no PDF (C1.4-6). Returns the line with its page interval."""
    s = str(ln)
    s2 = INTERNAL_URL.sub(URL_MASK, INTERNAL_LINK.sub(lambda m: f"{m[1]} {URL_MASK}", s))
    if s2 != s:
        stats["masked_internal_url"] = stats.get("masked_internal_url", 0) + 1
    s3 = WORD_BULLET.sub(lambda m: m[1] + "  - ", s2)
    if s3 != s2:
        stats["word_bullet"] = stats.get("word_bullet", 0) + 1
    if "&" in s3:
        keep = s3.lstrip().startswith("|")  # C1.6: `&#124;` is a literal | inside a table cell
        s4 = ENTITY.sub(lambda m: m[0] if keep and html.unescape(m[0]) == "|" else html.unescape(m[0]), s3)
        if s4 != s3:
            stats["html_entity"] = stats.get("html_entity", 0) + 1
        s3 = s4
    return ln if s3 == s else relined(ln, s3)


def span(intervals) -> list[int] | None:
    """[min lo, max hi] over the known intervals, None if there are none."""
    known = [iv for iv in intervals if iv]
    return [min(iv[0] for iv in known), max(iv[1] for iv in known)] if known else None


def load_pagemap(path: Path, lines: list[str]) -> list[Line] | None:
    """Tag lines with pages from `<path>.pagemap.json`; None without a page map.
    A page map that does not belong to these bytes raises: wrong pages are never shipped."""
    side = path.with_name(path.name + PAGEMAP_SUFFIX)
    if not side.exists():
        return None
    pm = json.loads(side.read_text(encoding="utf-8"))
    if pm.get("markdown_sha256") != sha256_file(path) or pm.get("n_lines") != len(lines):
        raise PageMapError(f"{side.name} does not match {path.name}; run `pipeline.py pages {path.parent}`")
    out = []
    for (start, lo, hi), nxt in zip(pm["runs"], [r[0] for r in pm["runs"][1:]] + [len(lines) + 1]):
        for i in range(start, nxt):
            ln = Line(lines[i - 1])
            ln.pages = (lo, hi)
            out.append(ln)
    if len(out) != len(lines):
        raise PageMapError(f"{side.name}: runs cover {len(out)} of {len(lines)} lines")
    return out


# ----------------------------------------------------------------- text utils
def normalize(text: str) -> str:
    """NFC, LF newlines, no trailing whitespace, blank runs collapsed to one."""
    text = unicodedata.normalize("NFC", text.replace("\r\n", "\n").replace("\r", "\n"))
    lines = [ln.rstrip() for ln in text.split("\n")]
    out: list[str] = []
    for ln in lines:
        if ln == "" and out and out[-1] == "":
            continue
        out.append(ln)
    while out and out[0] == "":
        out.pop(0)
    while out and out[-1] == "":
        out.pop()
    return "\n".join(out)


def clean_lines(lines: list[str], repeated_headings: list[str], stats: dict) -> list[str]:
    """Remove only deterministic, known-content-free lines. Counts go to stats.
    A configured repeated heading keeps its first occurrence; later identical
    occurrences (page headers) are dropped."""
    out: list[str] = []
    seen_heading: set[str] = set()
    figure = False  # S4.6: a dropped placeholder since the last kept non-blank line
    for ln in lines:
        if ln.strip() and ln not in DROP_LINES and figure and ln.startswith("## "):
            ln = relined(ln if isinstance(ln, Line) else Line(ln), str(ln))
            ln.figure_before = True
        if ln.strip():
            figure = ln in DROP_LINES
        if ln in DROP_LINES:
            stats["dropped_placeholder"] = stats.get("dropped_placeholder", 0) + 1
        elif ln in repeated_headings and ln in seen_heading:
            stats["dropped_repeated_heading"] = stats.get("dropped_repeated_heading", 0) + 1
        elif TOC_ROW.match(ln):
            stats["dropped_toc_row"] = stats.get("dropped_toc_row", 0) + 1
        elif SOURCE_HEADER.match(ln):
            stats["dropped_source_header"] = stats.get("dropped_source_header", 0) + 1
        else:
            if ln in repeated_headings:
                seen_heading.add(ln)
            out.append(clean_text(ln, stats))
    # C1 (operator 2026-10-22): a table separator left alone after its rows were dropped (e.g. TOC rows)
    is_row = [ln.lstrip().startswith("|") and not TABLE_SEP.match(ln.strip()) for ln in out]
    keep = [not (TABLE_SEP.match(ln.strip()) and not (i and is_row[i - 1]) and not (i + 1 < len(out) and is_row[i + 1]))
            for i, ln in enumerate(out)]
    if not all(keep):
        stats["dropped_orphan_table_separator"] = stats.get("dropped_orphan_table_separator", 0) + keep.count(False)
    return [ln for ln, k in zip(out, keep) if k]


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


# ------------------------------------------------------------------ structure
@dataclass
class Block:
    block_id: str
    kind: str  # "paragraph" | "table"
    text: str
    parent_block_id: str | None = None
    line_pages: list | None = None  # page interval per text line (None entries: unknown or repeated header)
    merged_block_ids: list = field(default_factory=list)  # S4.4: continued tables merged into this block


@dataclass
class Section:
    title: str  # metadata only; heading run joined with " > ", or file-header title for a preamble
    key: str  # "preamble" (text before first ## heading) | "heading"
    lines: list[str] = field(default_factory=list)
    heading_lines: list[str] = field(default_factory=list)  # verbatim source heading lines
    has_figure: bool = False  # S4.6: heading followed only by an image before the next heading
    title_source: str | None = None  # S4.3: "table_header" | "preamble_header" | "generated"; None = default
    kind: str | None = None  # S4.3: "drawing" for the PJI drawing fragments

    def has_body(self) -> bool:
        return any(l.strip() for l in self.lines)


def parse_sections(lines: list[str], preamble_title: str) -> list[Section]:
    """Split on '## ' headings. Text before the first heading becomes a
    preamble section (title from metadata only; dropped if it has no body).
    Consecutive headings with no body between them form one heading run, so
    no heading line is lost: '## 4.5 SDO 讀取 FWVersion' followed directly by
    '## 步驟如下：' becomes one section whose heading_lines hold both lines."""
    sections = [Section(preamble_title, "preamble")]
    fence = False  # S4.8: a `## ` line inside a fenced code block is code, not a heading
    for ln in lines:
        if ln.startswith("```"):
            fence = not fence
        if ln.startswith("## ") and not fence:
            cur = sections[-1]
            if cur.key == "heading" and not cur.has_body() and getattr(ln, "figure_before", False):
                cur.has_figure = True  # S4.6: an image between two headings ends the run
                sections.append(Section(ln[3:].strip(), "heading", heading_lines=[ln]))
            elif cur.key == "heading" and not cur.has_body():
                cur.heading_lines.append(ln)
                cur.title += " > " + ln[3:].strip()
            else:
                sections.append(Section(ln[3:].strip(), "heading", heading_lines=[ln]))
        else:
            sections[-1].lines.append(ln)
    return [s for s in sections if s.has_body() or s.heading_lines]


def parse_blocks(lines: list[str], section_index: int) -> list[Block]:
    """Blank-line separated paragraphs; consecutive '|' lines form one table."""
    blocks: list[Block] = []
    buf: list[str] = []
    kind = ""

    def flush() -> None:
        nonlocal buf, kind
        if buf:
            bid = f"s{section_index:03d}:b{len(blocks):03d}"
            blocks.append(Block(bid, kind, "\n".join(buf), line_pages=[getattr(l, "pages", None) for l in buf]))
        buf, kind = [], ""

    fence = False  # S4.8: a fenced code block is one block, blank lines included
    for ln in lines:
        if ln.startswith("```"):
            if not fence and buf:
                flush()
            fence = not fence
            kind = "code"
            buf.append(ln)
            if not fence:
                flush()
            continue
        if fence:
            buf.append(ln)
            continue
        if ln.strip() == "":
            flush()
            continue
        is_table = ln.startswith("|")
        new_kind = "table" if is_table else "paragraph"
        if buf and new_kind != kind:
            flush()
        kind = new_kind
        buf.append(ln)
    flush()
    return blocks


LIST_ITEM = re.compile(r"^\s*-\s+")
NUM_PREFIX = re.compile(r"^(?:\d+(?:\.\d+)*\.?\s+|\d+\.(?!\d)\s*|[一二三四五六七八九十]+、\s*)*")  # not 3.3V


def squash_title(t: str) -> str:
    """S4.5 comparison form of a title or list item: number prefixes (4.3.1, 2.1, 1., 一、) and whitespace removed."""
    return re.sub(r"\s+", "", NUM_PREFIX.sub("", t.strip()))


def is_toc_list(b: Block, later_titles: set[str]) -> bool:
    """S4.5: a list of two or more items, each equal to the title of a later heading in the same document."""
    items = b.text.split("\n")
    return (b.kind == "paragraph" and len(items) >= 2 and all(LIST_ITEM.match(i) for i in items)
            and all(squash_title(LIST_ITEM.sub("", i)) in later_titles for i in items))


LITERAL_PIPE = re.compile(r"\\\||&#124;|&#[xX]7[cC];")


def first_cell(row: str) -> str:
    """S4.3: the first cell of a table row, verbatim (literal pipes kept)."""
    row = row.strip()
    masked = LITERAL_PIPE.sub(lambda m: "\0" * len(m[0]), row)
    start = 1 if masked.startswith("|") else 0
    end = masked.find("|", start)
    return row[start:end if end >= 0 else len(row)].strip()


def table_cells(row: str) -> list[str]:
    """S4.4: cells of a Markdown table row; `\\|`, `&#124;` and `&#x7C;` are literal pipes, not separators."""
    return [c.strip() for c in LITERAL_PIPE.sub("\0", row.strip()).strip("|").split("|")]


def same_header(h1: list[str], h2: list[str]) -> bool:
    """S4.4: equal after removing whitespace, or h1 repeats a merged cell whose text is two h2 cells joined."""
    sq = lambda c: re.sub(r"\s+", "", c)  # noqa: E731
    if len(h1) != len(h2):
        return False
    if [sq(c) for c in h1] == [sq(c) for c in h2]:
        return True
    i = next((i for i in range(len(h1)) if sq(h1[i]) != sq(h2[i])), None)
    return (i is not None and i + 1 < len(h1) and h1[i] == h1[i + 1] and h1[i] == f"{h2[i]} {h2[i + 1]}"
            and [sq(c) for c in h1[:i] + h1[i + 2:]] == [sq(c) for c in h2[:i] + h2[i + 2:]])


def merge_continued_tables(blocks: list[Block], stats: dict) -> list[Block]:
    """S4.4: a table block directly after another table block of the same section (only blank lines between)
    continues it when the column counts and headers match and it starts on the first table's last page or
    the next. Its header and separator are dropped; the merged block lists the source block it absorbed."""
    out: list[Block] = []
    for b in blocks:
        prev = out[-1] if out else None
        rows = b.text.split("\n")
        if (prev and prev.kind == b.kind == "table" and len(rows) >= 2 and TABLE_SEP.match(rows[1].strip())
                and same_header(table_cells(prev.text.split("\n")[0]), table_cells(rows[0]))):
            last = span((prev.line_pages or [])[-1:])
            first = span((b.line_pages or [])[:1])
            if last and first and last[1] <= first[0] <= last[1] + 1:
                out[-1] = Block(prev.block_id, "table", prev.text + "\n" + "\n".join(rows[2:]), prev.parent_block_id,
                                (prev.line_pages or []) + (b.line_pages or [None] * len(rows))[2:],
                                prev.merged_block_ids + [b.block_id])
                stats["continued_table_merged"] = stats.get("continued_table_merged", 0) + 1
                continue
        out.append(b)
    return out


XREF = re.compile(r"(?:請(?:參考|見)|(?<![^\s(（,，。:：;；|])(?:參考|見)|(?<![A-Za-z])(?:[Ss]ee|[Rr]efer to))[\s：:]+"
                  r"((?:[^()（）。，,|\n]|\([^()\n]*\)|（[^（）\n]*）)+)")  # keyword at a word boundary; X may hold (…)


PARENS = re.compile(r"\([^()]*\)|（[^（）]*）|\s*[(（][^)）]*$")  # bracketed text, or an unclosed one at the end


def ref_key(t: str) -> str:
    """S4.9 comparison form: S4.5 title form with bracketed text removed (operator 2026-10-22, 「去掉括號再比」)."""
    return squash_title(PARENS.sub("", t))


def cross_references(text: str, title_index: dict[str, int]) -> tuple[list[int], list[str]]:
    """S4.9: section indexes of the headings that `參考 X` / `見 X` / `see X` phrases name (both sides compared
    by ref_key), and the phrases that name no heading."""
    refs, unmatched = [], []
    for m in XREF.finditer(text):
        i = title_index.get(ref_key(m[1]))
        if i is None:
            unmatched.append(m[0].strip())
        elif i not in refs:
            refs.append(i)
    return refs, unmatched


LETTER_ITEM = re.compile(r"^- ([a-z])\. ")
ORDERED_ITEM = re.compile(r"^\d+\. ")


def nest_letter_items(lines: list[str], stats: dict) -> list[str]:
    """S4.7: `- a. …` directly after an ordered item `N. …` (or after a sibling letter item already nested)
    becomes a child item `  - a. …`; the indentation the PDF showed was lost in conversion."""
    out: list[str] = []
    fence = False  # S4.8: code is never rewritten
    for ln in lines:
        prev = out[-1] if out else ""
        if ln.startswith("```"):
            fence = not fence
        if not fence and LETTER_ITEM.match(ln) and (ORDERED_ITEM.match(prev) or prev.startswith("  - ") and LETTER_ITEM.match(prev[2:])):
            ln = relined(ln, "  " + ln)
            stats["nested_letter_item"] = stats.get("nested_letter_item", 0) + 1
        out.append(ln)
    return out


# ----------------------------------------------------------- oversized blocks
def split_oversized(block: Block, limit: int) -> list[Block]:
    """Return [block] if it fits, else deterministic derived blocks
    `{block_id}:pNNN` that each fit and carry parent_block_id.

    paragraph: packed by lines. table: packed by rows, header row(s) repeated
    in every part. A single line/row longer than the room left cannot be a
    valid row: it is emitted alone, cut into fixed character windows, with
    kind "paragraph_overflow" / "table_overflow" (header kept as context) so
    consumers never mistake the windows for intact rows.
    """
    if len(block.text) <= limit:
        return [block]
    lines = block.text.split("\n")
    header: list[str] = []
    body = lines
    if block.kind == "table" and len(lines) >= 2:
        header, body = [lines[0]], lines[1:]
        if TABLE_SEP.match(body[0]):
            header, body = header + [body[0]], body[1:]
    head_len = sum(len(h) + 1 for h in header)
    room = limit - head_len
    assert room > 0, "table header alone exceeds limit"

    body_pages = (block.line_pages or [None] * len(lines))[len(header):]
    no_head = [None] * len(header)  # a repeated header does not widen a part's pages
    parts: list[tuple[str, list[str], list]] = []  # (kind, lines, line pages)
    cur: list[str] = []
    cur_pages: list = []
    cur_len = 0
    for ln, pg in zip(body, body_pages):
        if len(ln) > room:
            if cur:
                parts.append((block.kind, header + cur, no_head + cur_pages))
                cur, cur_pages, cur_len = [], [], 0
            for i in range(0, len(ln), room):
                parts.append((block.kind + "_overflow", header + [ln[i : i + room]], no_head + [pg]))
            continue
        if cur and cur_len + len(ln) + 1 > room:
            parts.append((block.kind, header + cur, no_head + cur_pages))
            cur, cur_pages, cur_len = [], [], 0
        cur.append(ln)
        cur_pages.append(pg)
        cur_len += len(ln) + 1
    if cur:
        parts.append((block.kind, header + cur, no_head + cur_pages))
    return [
        Block(f"{block.block_id}:p{i:03d}", kind, "\n".join(p), parent_block_id=block.block_id, line_pages=pg,
              merged_block_ids=block.merged_block_ids)
        for i, (kind, p, pg) in enumerate(parts)
    ]


# ------------------------------------------------------------------- chunking
GLUE_MAX = 200  # chars: a paragraph this short directly before a table travels with it (S5 rule 1)
TAIL_MAX = 300  # chars: a section's last chunk adding this little joins the previous chunk (S5 rule 1)
PAGE_SPAN_MAX = 2  # S5 rule 3(b) switch: a chunk may span at most this many pages unless one block spans more


def chunk_blocks(blocks: list[Block], heading_lines: list[str], soft: int = SOFT_LIMIT, hard: int = HARD_LIMIT,
                 page_split: bool = False, stats: collections.Counter | None = None) -> list[dict]:
    """Pack blocks into chunks. The verbatim source heading lines open the
    first chunk only (canonical text is a contiguous source span; nothing is
    synthesized or repeated). Returns dicts with text, block_ids,
    overlap_block_id. Invariant: len(text) <= hard for every chunk.

    S5 rule 1: a short paragraph directly before a table is never left at the
    end of a chunk; a tiny last chunk joins the previous one when it fits.
    page_split (S5 rule 3(b)): a block that would make a chunk span more than
    PAGE_SPAN_MAX pages starts a new chunk."""
    stats = stats if stats is not None else collections.Counter()
    head_text = "\n\n".join(heading_lines)
    assert len(head_text) <= hard, "heading run alone exceeds hard limit"
    head_pages = [getattr(h, "pages", None) for h in heading_lines]
    if not blocks:  # heading run with no body (e.g. at end of file)
        return [{"text": head_text, "block_ids": [], "block_lineage": [], "source_block_ids": [], "overlap_block_id": None, "overlap_chars": 0,
                 "pages": span(head_pages)}]
    head = head_text + "\n\n" if heading_lines else ""
    block_limit = hard - len(head)
    fitted: list[Block] = []
    for b in blocks:
        fitted.extend(split_oversized(b, block_limit))

    groups: list[tuple[Block | None, list[Block]]] = []  # (overlap, new blocks) per chunk, in order
    cur: list[Block] = []
    overlap: Block | None = None

    def length(ov: Block | None, bs: list[Block], first: bool) -> int:
        parts = ([ov] if ov else []) + bs
        return (len(head) if first else 0) + sum(len(b.text) for b in parts) + 2 * max(len(parts) - 1, 0)

    def pages_of(ov: Block | None, bs: list[Block], first: bool) -> list[int] | None:
        return span((head_pages if first else []) + [pg for b in ([ov] if ov else []) + bs for pg in (b.line_pages or [])])

    def too_wide(bs: list[Block], b: Block | None = None) -> bool:
        pg = pages_of(None, bs + ([b] if b else []), False)
        return page_split and pg is not None and pg[1] - pg[0] + 1 > PAGE_SPAN_MAX

    def is_intro(a: Block, b: Block) -> bool:
        return a.kind == "paragraph" and len(a.text) <= GLUE_MAX and b.kind == "table"

    for b in fitted:
        first = not groups
        if cur and (length(overlap, cur, first) + 2 + len(b.text) > soft or too_wide(([overlap] if overlap else []) + cur, b)):
            carry: list[Block] = []
            if is_intro(cur[-1], b):
                if len(cur[-1].text) + 2 + len(b.text) > block_limit:
                    stats["glue_skipped"] += 1
                elif len(cur) > 1:
                    carry = [cur.pop()]
                    stats["intro_glued"] += 1
                elif length(None, cur, first) + 2 + len(b.text) <= hard:
                    # the intro is the chunk's only new block: keep the table with it, drop the overlap
                    overlap = None
                    cur.append(b)
                    stats["intro_glued"] += 1
                    continue
                else:
                    stats["glue_skipped"] += 1
            groups.append((overlap, cur))
            last = cur[-1]
            cur = carry
            # overlap only when it keeps the next chunk within the soft target and the page limit
            nxt = cur + [b]
            overlap = last if length(last, nxt, False) <= soft and not too_wide([last] + cur, b) else None
        cur.append(b)
    groups.append((overlap, cur))

    if len(groups) > 1:
        ov, tail = groups[-1]
        pov, prev = groups[-2]
        if (sum(len(b.text) for b in tail) <= TAIL_MAX and length(pov, prev + tail, len(groups) == 2) <= hard
                and not too_wide(([pov] if pov else []) + prev + tail)):
            groups[-2:] = [(pov, prev + tail)]
            stats["tail_merged"] += 1

    chunks: list[dict] = []
    for n, (ov, bs) in enumerate(groups):
        parts = ([ov] if ov else []) + bs
        text = (head if n == 0 else "") + "\n\n".join(b.text for b in parts)
        assert len(text) <= hard, (len(text), hard)
        chunks.append(
            {
                "text": text,
                "block_ids": [b.block_id for b in bs],
                "block_lineage": [
                    {"block_id": b.block_id, "parent_block_id": b.parent_block_id, "kind": b.kind,
                     "merged_block_ids": b.merged_block_ids} for b in bs
                ],
                "source_block_ids": sorted({x for b in bs for x in [b.parent_block_id or b.block_id, *b.merged_block_ids]}),
                "overlap_block_id": ov.block_id if ov else None,
                "overlap_chars": len(ov.text) if ov else 0,
                "pages": pages_of(ov, bs, n == 0),
            }
        )
    return chunks


# ------------------------------------------------------------------ manifest
def resolve(base: Path, p: str) -> Path:
    q = Path(p).expanduser()
    return q if q.is_absolute() else (base / q)


def source_files(base: Path, entry: dict) -> list[Path]:
    spec = entry.get("markdown")
    if not spec:
        return []
    specs = spec if isinstance(spec, list) else [spec]
    files: list[Path] = []
    for s in specs:
        p = resolve(base, s)
        if any(ch in s for ch in "*?["):
            files.extend(Path(m) for m in glob.glob(str(p)))
        else:
            files.append(p)
    return sorted(set(files), key=lambda x: str(x))


FORMATS = ("dexmart-can-sections", "docling")
REQUIRED = ("doc_id", "version", "title", "format", "markdown")


class ManifestError(ValueError):
    pass


def validate_manifest(manifest: dict, base: Path) -> list[tuple[dict, list[Path]]]:
    """Fail fast on a manifest that would yield an incomplete corpus.
    Returns [(entry, resolved files)] for active (enabled && is_current)
    revisions, in manifest order."""
    docs = manifest.get("documents")
    if not isinstance(docs, list):
        raise ManifestError("documents must be a list")
    revisions: set[tuple[str, str]] = set()
    current: dict[str, str] = {}
    path_owner: dict[str, str] = {}
    active: list[tuple[dict, list[Path]]] = []
    for e in docs:
        key = (e.get("doc_id"), e.get("version"))
        if key in revisions:
            raise ManifestError(f"duplicate revision {key}")
        revisions.add(key)
        if not e.get("enabled", True) or not e.get("is_current", False):
            continue
        tag = f"{key[0]}/{key[1]}"
        missing = [k for k in REQUIRED if not e.get(k)]
        if missing:
            raise ManifestError(f"{tag}: missing required fields {missing}")
        if e["doc_id"] in current:
            raise ManifestError(f"doc_id {e['doc_id']!r}: more than one active revision ({current[e['doc_id']]}, {e['version']})")
        current[e["doc_id"]] = e["version"]
        if e["format"] not in FORMATS:
            raise ManifestError(f"{tag}: unsupported format {e['format']!r} (supported: {FORMATS})")
        specs = e["markdown"] if isinstance(e["markdown"], list) else [e["markdown"]]
        for s in specs:
            if not any(ch in s for ch in "*?[") and not resolve(base, s).is_file():
                raise ManifestError(f"{tag}: markdown source not found: {s}")
        files = source_files(base, e)
        if not files:
            raise ManifestError(f"{tag}: no markdown sources resolved from {e['markdown']!r}")
        for f in files:
            canon = str(f.resolve())
            if canon in path_owner:
                raise ManifestError(f"{tag}: physical source {f} already used by {path_owner[canon]}")
            path_owner[canon] = tag
        active.append((e, files))
    pids = sorted({e["product_id"] for e, _ in active if e.get("product_id")})
    if pids:  # Filter-2.10: a product with a current document must be nameable (an empty alias list would match every query)
        products = json.loads((base / "product_registry.json").read_text(encoding="utf-8"))["products"]
        bare = [p for p in pids if p in products and not [a for a in products[p].get("aliases") or [] if str(a).strip()]]
        if bare:
            raise ManifestError(f"product_registry.json: {', '.join(bare)} has a current document but no alias; add one")
    return active


# -------------------------------------------------------------------- ingest
def ingest(manifest_path: Path, out_dir: Path, soft: int = SOFT_LIMIT, page_split: bool = False) -> dict:
    """soft and page_split are the S5 rule 3 ablation switches; defaults build the adopted index."""
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    base = manifest_path.parent
    out_dir.mkdir(parents=True, exist_ok=True)
    shutil.rmtree(out_dir / "cleaned", ignore_errors=True)  # only current revisions, no stale review files
    report: dict = {"revisions": [], "warnings": [], "excluded_blocks": [], "headings_without_chunk": [],
                    "unmatched_references": [], "level_mismatches": [],
                    "chunking_config": {"soft": soft, "hard": HARD_LIMIT, "page_split": page_split}}
    warn = report["warnings"].append
    chunk_rows: list[dict] = []
    block_rows: list[dict] = []
    sha_seen: dict[str, str] = {}  # sha256 -> "doc_id/version/path"

    for entry, files in validate_manifest(manifest, base):
        doc_id, version = entry["doc_id"], entry["version"]
        rev = {
            "doc_id": doc_id, "version": version, "title": entry["title"],
            "format": entry["format"], "files": [], "sections": 0, "blocks": 0,
            "chunks": 0, "oversized_splits": 0, "cleaning": {}, "structuring": {}, "chunking": {},
        }
        chunking: collections.Counter = collections.Counter()
        section_index = 0
        stack: list[tuple[int, str, bool]] = []  # open headings (level, title, levelled) across files (S4.2)
        pending: list = []  # (spath, sha, pages, page_granularity, section) of every file, in order
        text_hashes: dict[str, str] = {}

        for path in files:
            # relative to the manifest so output does not depend on the checkout location
            try:
                spath = path.resolve().relative_to(base.resolve()).as_posix()
            except ValueError:  # source outside the repo (absolute or ~ path)
                spath = str(path)
            sha = sha256_file(path)
            if sha in sha_seen:
                warn(f"{doc_id}/{version}: {path.name} has same sha256 as {sha_seen[sha]} (kept)")
            sha_seen[sha] = f"{doc_id}/{version}/{path.name}"

            raw = normalize(path.read_text(encoding="utf-8"))
            lines = raw.split("\n")
            if sum(ln.startswith("```") for ln in lines) % 2:
                warn(f"{doc_id}/{version}: {path.name} has an unclosed code fence; every later `## ` line is read as code")
            pages = None
            page_granularity = "unknown"
            preamble_title = ""
            m = SOURCE_HEADER.match(lines[0]) if lines else None
            if entry["format"] == "dexmart-can-sections":
                if not m:
                    warn(f"{doc_id}/{version}: {path.name} lacks source header; pages unknown")
                else:
                    pages = [int(m["a"]), int(m["b"])]
                    sec = m["section"].strip()
                    whole = sec == "whole document"
                    # range of the whole file: one top-level § chapter, or the whole PDF
                    page_granularity = "document_range" if whole else "chapter_range"
                    preamble_title = "" if whole else sec.lstrip("§").strip()
            tagged = load_pagemap(path, lines)
            if tagged is not None:
                lines = tagged
                pages = span(l.pages for l in tagged)
                page_granularity = "page"
            stats: dict = {}
            sd = load_sections(path)
            if sd is not None:
                lines = apply_levels(lines, sd)
                report["level_mismatches"] += [{"doc_id": doc_id, "version": version, "source_path": spath, "line": n,
                                                "heading": t, "tag_level": tl, "numbering_depth": d}
                                               for n, t, tl, d in sd.get("level_mismatches", [])]
                for _n, _lvl, src in sd["levels"]:
                    rev["structuring"]["level_" + src] = rev["structuring"].get("level_" + src, 0) + 1
            sc = load_clean(path)
            if sc is not None:
                lines = apply_clean(lines, sc, stats)
            cleaned = clean_lines(lines, entry.get("repeated_headings", []), stats)
            for k, v in stats.items():
                rev["cleaning"][k] = rev["cleaning"].get(k, 0) + v
            cdir = out_dir / "cleaned" / doc_id / version
            cdir.mkdir(parents=True, exist_ok=True)
            (cdir / (path.stem + ".md")).write_text("\n".join(cleaned) + "\n", encoding="utf-8", newline="\n")
            rev["files"].append({"path": spath, "sha256": sha, "pages": pages, "page_granularity": page_granularity})

            structured = nest_letter_items(cleaned, rev["structuring"])
            pending.extend((spath, sha, pages, page_granularity, s) for sec in parse_sections(structured, preamble_title)
                           for s in (split_preamble(sec) if sec.key == "preamble" else [sec]))

        # S4.5: titles of every heading in the revision, for the chapter-intro TOC rule
        titles = [squash_title(h[3:]) for *_, sec in pending for h in sec.heading_lines]
        title_index: dict[str, int] = {}  # S4.9: squashed heading title -> section index (first wins)
        for i, (*_, sec) in enumerate(pending):
            for h in sec.heading_lines:
                title_index.setdefault(ref_key(h[3:]), section_index + i)
        n_seen = 0
        for spath, sha, pages, page_granularity, sec in pending:
            n_seen += len(sec.heading_lines)
            path_titles = section_path(stack, sec.heading_lines) if sec.heading_lines else ([sec.title] if sec.title else [])
            blocks = parse_blocks(sec.lines, section_index)
            later = set(titles[n_seen:])
            kept = []
            for b in blocks:
                toc = sec.kind == "toc" or is_toc_list(b, later)  # S4.3 TOC title / S4.5 TOC list
                block_rows.append({
                    "doc_id": doc_id, "version": version, "section_index": section_index,
                    "block_id": b.block_id, "kind": b.kind, "n_chars": len(b.text), "text": b.text,
                    "excluded": "toc" if toc else None,
                    "references": cross_references(b.text, title_index)[0],
                })
                for x in cross_references(b.text, title_index)[1]:
                    report["unmatched_references"].append({"doc_id": doc_id, "version": version, "block_id": b.block_id, "phrase": x})
                if toc:
                    report["excluded_blocks"].append({"doc_id": doc_id, "version": version, "block_id": b.block_id, "reason": "toc"})
                    rev["structuring"]["toc_list_excluded"] = rev["structuring"].get("toc_list_excluded", 0) + 1
                else:
                    kept.append(b)
            kept = merge_continued_tables(kept, rev["structuring"])
            chunks = chunk_blocks(kept, sec.heading_lines, soft=soft, page_split=page_split, stats=chunking) if kept or sec.has_figure else []
            if not chunks and sec.heading_lines:
                # S4.5: an empty section has no chunk; its title lives in its children's section_path
                report["headings_without_chunk"] += [{"doc_id": doc_id, "version": version, "source_path": spath,
                                                      "heading": str(h), "reason": "empty_section"} for h in sec.heading_lines]
                rev["structuring"]["empty_section"] = rev["structuring"].get("empty_section", 0) + 1
            for ci, ch in enumerate(chunks):
                derived = [bid for bid in ch["block_ids"] if ":p" in bid]
                rev["oversized_splits"] += len(derived)
                cid = f"{doc_id}:{version}:s{section_index:03d}:c{ci:03d}"
                h = hashlib.sha256(ch["text"].encode("utf-8")).hexdigest()
                if h in text_hashes:
                    warn(f"duplicate content: {cid} == {text_hashes[h]} (both kept)")
                else:
                    text_hashes[h] = cid
                chunk_rows.append({
                    "chunk_id": cid, "doc_id": doc_id, "version": version, "title": entry["title"],
                    # S6.2 metadata for routing and access control (validated by pipeline.py update)
                    "product_id": entry.get("product_id"), "doc_type": entry.get("doc_type"),
                    "audience": entry.get("audience"),
                    "section_index": section_index, "section_key": sec.key,
                    "section_headings": [h[3:].strip() for h in sec.heading_lines],
                    "section_title": sec.title or None, "section_path": path_titles, "has_figure": sec.has_figure,
                    "section_title_source": sec.title_source or (("file_header" if sec.key == "preamble" else "heading") if sec.title else None),
                    "section_kind": sec.kind,
                    "references": cross_references(ch["text"], title_index)[0],  # S4.9: metadata only, not searched
                    "pages": ch["pages"] if page_granularity == "page" else pages, "page_granularity": page_granularity,
                    "block_ids": ch["block_ids"], "block_lineage": ch["block_lineage"],
                    "source_block_ids": ch["source_block_ids"], "overlap_block_id": ch["overlap_block_id"],
                    "overlap_chars": ch["overlap_chars"],
                    "source_path": spath, "source_sha256": sha,
                    "n_chars": len(ch["text"]), "text": ch["text"],
                })
            rev["sections"] += 1
            if sec.has_figure:
                rev["structuring"]["figure_only_section"] = rev["structuring"].get("figure_only_section", 0) + 1
            rev["blocks"] += len(blocks)
            rev["chunks"] += len(chunks)
            section_index += 1
        rev["chunking"] = dict(sorted(chunking.items()))
        report["revisions"].append(rev)

    def dump(rows: list[dict], name: str) -> None:
        with (out_dir / name).open("w", encoding="utf-8", newline="\n") as f:
            for r in rows:
                f.write(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n")

    dump(chunk_rows, "chunks.jsonl")
    dump(block_rows, "blocks.jsonl")
    report["total_chunks"] = len(chunk_rows)
    report["total_blocks"] = len(block_rows)
    (out_dir / "report.json").write_text(
        json.dumps(report, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    return report


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--manifest", default=str(Path(__file__).parent / "corpus.json"))
    ap.add_argument("--out", default=str(Path(__file__).parent / "index"))
    ap.add_argument("--soft", type=int, default=SOFT_LIMIT, help="S5 ablation: soft chunk target (default adopted)")
    ap.add_argument("--page-split", action="store_true", help="S5 ablation: split chunks spanning 3+ pages")
    a = ap.parse_args(argv)
    try:
        rep = ingest(Path(a.manifest), Path(a.out), soft=a.soft, page_split=a.page_split)
    except ManifestError as e:
        print(f"MANIFEST ERROR: {e}", file=sys.stderr)
        return 2
    for r in rep["revisions"]:
        print(f"{r['doc_id']}/{r['version']}: files={len(r['files'])} sections={r['sections']} "
              f"blocks={r['blocks']} chunks={r['chunks']} oversized_splits={r['oversized_splits']} cleaning={r['cleaning']}")
    print(f"total chunks={rep['total_chunks']} blocks={rep['total_blocks']} warnings={len(rep['warnings'])}")
    for w in rep["warnings"]:
        print("WARN", w)
    return 0


if __name__ == "__main__":
    sys.exit(main())
