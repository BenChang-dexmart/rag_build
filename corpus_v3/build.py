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
    for r in rows:
        if r[0] == "" and (not out or out[-1][0] == ""):
            continue
        out.append(r)
    while out and out[-1][0] == "":
        out.pop()
    lines = [r[0] for r in out]
    text = "\n".join(lines) + "\n"
    assert ingest.normalize(text) == "\n".join(lines), "build output is not ingest-normalized"
    md = HERE / src.name
    md.write_text(text, encoding="utf-8", newline="\n")
    sha = hashlib.sha256(text.encode("utf-8")).hexdigest()
    runs = [[i + 1, p, p] for i, (_, p, _, _) in enumerate(out) if i == 0 or out[i - 1][1] != p]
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
