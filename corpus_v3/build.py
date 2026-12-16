#!/usr/bin/env python3
"""corpus_v3 build step (decision 22; corpus_v2/build.py plus fig blocks).

Reads every cleaned source file corpus_v3/src/<doc_id>.md (page markers `<!-- page N -->`, headings `##`..`#####`)
and writes, next to this script, the files ingest.py reads:
  <doc_id>.md                 same text, page markers turned into blank lines, every heading written as `## `
  <doc_id>.md.pagemap.json    PDF page of every line (ingest.load_pagemap)
  <doc_id>.md.sections.json   heading level of every heading line (ingest.load_sections)
  <doc_id>.md.figs.json       fig blocks: id, page, kind, output lines, crop image (figs/<doc_id>/<id>.png)
Fig block markers (`<!-- fig ... -->`, `<!-- /fig -->`) are dropped; the caption and extracted lines stay as text.
Generated files are never edited by hand; edit src/ and re-run.
Usage: python3 corpus_v3/build.py
"""
import hashlib
import json
import re
import sys
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import ingest  # noqa: E402
from verify import FIG_CLOSE, FIG_OPEN  # noqa: E402

MARK = re.compile(r"^<!-- page (\d+) -->$")
HEAD = re.compile(r"^(#{2,5}) (\S.*)$")  # ## = level 1 ... ##### = level 4


def join_continuations(rows):
    """Keep per-page transcription for verification, index one row with both pages."""
    spans = {}
    drop = set()
    last = {}
    for i, (line, page, _, fig) in enumerate(rows):
        if fig or not line.startswith("|") or line.count("|") not in (8, 9):
            continue
        cells = [v.strip() for v in line[1:-1].split("|")]
        desc = len(cells) - 4
        if not any(cells[-3:]) and page - 1 in last:
            end = last[page - 1]
            for j in range(end, -1, -1):
                text, start, level, block = rows[j]
                if start != page - 1 or not text.startswith("|") or text.count("|") != len(cells) + 1 or block:
                    break
                head = [v.strip() for v in text[1:-1].split("|")]
                if desc == 4 and not re.match(r"^\d\d-\d\d", head[0]):
                    break
                if not cells[desc]:
                    # The ID, EEP and RAM ranges may all break at the page boundary.
                    keys = (0, 2, 3)
                    if desc != 4 or any(cells[k] for k in (1, 4)) or not all(cells[k] for k in keys):
                        continue
                    if (j == end and all(head[k].endswith("~") for k in keys)
                            and re.fullmatch(r"\d{2}-\d{2}", cells[0])
                            and all(re.fullmatch(r"[0-9A-Fa-f]{4}h", cells[k]) for k in (2, 3))):
                        for k in keys:
                            head[k] += "<br>" + cells[k]
                        rows[j] = ("| " + " | ".join(head) + " |", start, level, block)
                    elif not all(head[k].split("[")[0].strip().endswith("~ " + cells[k]) for k in keys):
                        continue
                else:
                    if desc == 3:
                        if cells[:3] != head[:3] or not all(cells[:3]):
                            continue
                    elif cells[0] == head[0] and cells[2:4] == head[2:4] and cells[1].startswith(head[1]):
                        head[1] = cells[1]
                    elif any(cells[:4]) or j != end:
                        continue
                    head[desc] += "<br>" + cells[desc]
                    rows[j] = ("| " + " | ".join(head) + " |", start, level, block)
                spans[j] = page
                drop.add(i)
                break
        last[page] = i
    for i in sorted(drop, reverse=True):
        # Drop the repeated header only when the continuation was its entire body.
        if (i + 1 == len(rows) or not rows[i+1][0].startswith("|") or i+1 in drop):
            if rows[i-1][0].startswith("|---"):
                drop.update((i-2, i-1))
    return [(row, spans.get(i, row[1])) for i, row in enumerate(rows) if i not in drop]


def build(src: Path) -> tuple[int, int, int]:
    rows = []  # (text, page, level, fig id)
    page, fence, fig = 0, False, None
    for n, raw in enumerate(src.read_text(encoding="utf-8").replace("\r\n", "\n").split("\n"), 1):
        ln = unicodedata.normalize("NFC", raw).rstrip()
        m = MARK.match(ln)
        if m:
            if int(m[1]) != page + 1:
                sys.exit(f"{src}:{n}: page marker {m[1]} after page {page}")
            page = int(m[1])
            rows.append(("", page, None, None))
            continue
        f = FIG_OPEN.match(ln.strip())
        if f or ln.strip() == FIG_CLOSE:
            if bool(f) == bool(fig):
                sys.exit(f"{src}:{n}: fig markers not paired")
            fig = f.group(3, 2, 4) if f else None  # (id, page, kind)
            rows.append(("", page, None, None))
            continue
        if ln.strip() and page == 0:
            sys.exit(f"{src}:{n}: text before <!-- page 1 -->")
        if ln.startswith("```"):
            fence = not fence
        h = None if fence else HEAD.match(ln)
        if ln.startswith("#") and not fence and not h:
            sys.exit(f"{src}:{n}: heading must be ## to ##### followed by one space: {ln[:40]!r}")
        rows.append((f"## {h[2]}", page, len(h[1]) - 1, fig) if h else (ln, page, None, fig))
    if fence or fig:
        sys.exit(f"{src}: unclosed code fence or fig block")
    out = []  # same blank-line rules as ingest.normalize
    runs = []
    for r, end in join_continuations(rows):
        if r[0] == "" and (not out or out[-1][0] == ""):
            continue
        if not runs or runs[-1][1:] != [r[1], end]:
            runs.append([len(out) + 1, r[1], end])
        out.append(r)
    while out and out[-1][0] == "":
        if runs[-1][0] == len(out):
            runs.pop()
        out.pop()
    lines = [r[0] for r in out]
    text = "\n".join(lines) + "\n"
    assert ingest.normalize(text) == "\n".join(lines), "build output is not ingest-normalized"
    md = HERE / src.name
    md.write_text(text, encoding="utf-8", newline="\n")
    sha = hashlib.sha256(text.encode("utf-8")).hexdigest()
    side = {"markdown": md.name, "markdown_sha256": sha, "n_lines": len(lines), "page_range": [1, page],
            "generator": "corpus_v3/build.py (page markers, fig blocks)", "runs": runs}
    md.with_name(md.name + ingest.PAGEMAP_SUFFIX).write_text(json.dumps(side, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    levels = [[i + 1, lvl, "markdown"] for i, (_, _, lvl, _) in enumerate(out) if lvl]
    md.with_name(md.name + ingest.SECTIONS_SUFFIX).write_text(
        json.dumps({"markdown_sha256": sha, "levels": levels, "preamble": []}, ensure_ascii=False, indent=1) + "\n",
        encoding="utf-8", newline="\n")
    figs = {}
    for i, (_, _, _, f) in enumerate(out):
        if f:
            e = figs.setdefault(f[0], {"id": f[0], "page": int(f[1]), "kind": f[2], "lines": [i + 1, i + 1],
                                       "image": f"figs/{src.stem}/{f[0]}.png"})
            e["lines"][1] = i + 1
    md.with_name(md.name + ".figs.json").write_text(
        json.dumps({"markdown_sha256": sha, "figures": list(figs.values())}, ensure_ascii=False, indent=1) + "\n",
        encoding="utf-8", newline="\n")
    return len(lines), page, len(levels)


if __name__ == "__main__":
    srcs = sorted((HERE / "src").glob("*.md"))
    if not srcs:
        sys.exit("no corpus_v3/src/*.md")
    for s in srcs:
        n, p, h = build(s)
        print(f"{s.name}: {n} lines, {p} pages, {h} headings")
