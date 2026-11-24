"""Parse markdown tables in corpus_v3/src/*.md with page numbers (shared by build/check for dev_table)."""
import re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent / "corpus_v3"
_cache = {}


def cells(line):
    s = line.strip()
    if s.startswith("|"): s = s[1:]
    if s.endswith("|"): s = s[:-1]
    return [c.strip() for c in s.split("|")]


def tables(doc):
    """list of dicts: page (of header line), header (raw line), cols, rows [(page, raw line, cells)]."""
    if doc in _cache: return _cache[doc]
    out, pg, cur = [], 0, None
    for line in (ROOT / "src" / f"{doc}.md").read_text(encoding="utf-8").split("\n"):
        m = re.match(r"<!-- page (\d+) -->", line)
        if m: pg = int(m.group(1)); continue  # a page marker does not end a table run in this scan
        if line.startswith("|"):
            if cur is None:
                cur = {"page": pg, "header": line, "cols": cells(line), "rows": []}
                out.append(cur)
            elif re.fullmatch(r"\|?(\s*:?-+:?\s*\|)+\s*:?-*:?\s*\|?", line.strip()):
                continue
            else:
                cur["rows"].append((pg, line, cells(line)))
        elif line.strip() == "" and cur is not None:
            cur = None
        elif cur is not None:
            cur = None
    _cache[doc] = out
    return out


def find(doc, page, rowkey, header_has=None):
    """the (table, row) on `page` whose row contains `rowkey` (substring of raw line); unique or raise."""
    hits = []
    for t in tables(doc):
        if header_has and not all(h in t["header"] for h in header_has): continue
        for r in t["rows"]:
            if r[0] == page and rowkey in r[1]: hits.append((t, r))
    if len(hits) > 1 and len({r[1] for _, r in hits}) == 1: hits = hits[:1]  # identical rows in repeated tables: the first
    if len(hits) != 1: raise ValueError(f"{doc} p{page} {rowkey!r}: {len(hits)} hits")
    return hits[0]


def colidx(t, column):
    norm = lambda s: " ".join(s.replace("<br>", " ").split())
    idx = [i for i, c in enumerate(t["cols"]) if norm(c) == norm(column)]
    if not idx: raise ValueError(f"column {column!r} not in {t['cols']}")
    return idx


if __name__ == "__main__":  # show tables on a page: tablelib.py DOC PAGE [width]
    doc, page = sys.argv[1], int(sys.argv[2]); w = int(sys.argv[3]) if len(sys.argv) > 3 else 30
    for k, t in enumerate(tables(doc)):
        rows = [r for r in t["rows"] if r[0] == page]
        if not rows and t["page"] != page: continue
        print(f"## table#{k} header p{t['page']}: " + " | ".join(c[:w] for c in t["cols"]))
        for r in rows: print("   " + " | ".join(c.replace("<br>", "/")[:w] for c in r[2]))
