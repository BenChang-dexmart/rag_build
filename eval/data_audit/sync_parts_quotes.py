"""Data-Fix-1 (2026-11-24): re-sync eval/graph1/parts_r2 quotes after a src cleaning fix.

A parts_r2 edge quotes a src table row verbatim. When Data-Fix-1 joined a split value in src ('S /D/P' -> 'S/D/P',
'8 5' -> '85', DA-01), the quote no longer matches its page and graph_r2 drops the edge. This replaces such a quote
with the src row of the same page only when the two are equal once every whitespace character is removed, i.e. the
text is unchanged apart from the joined spaces. Second rule (listed separately): the only src row of that page with
the same first cell whose digits (notes removed) are identical and whose text is 97 % the same (the m1-um-en re-clean
restored printed words: '～', 'It'; a note reworded by the 2026-11-23 fix list). Every other off-page quote is left
alone and listed.
  DEXRAG_MVP=3 python3 eval/data_audit/sync_parts_quotes.py [--write]
"""
from __future__ import annotations

import difflib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import graph_r2  # noqa: E402
import spec_v3  # noqa: E402

PARTS = ROOT / "eval" / "graph1" / "parts_r2"
NOSPACE = re.compile(r"\s+")
NOTE = re.compile(r"\[[^\]]*\]")


def close(a: str, b: str) -> bool:
    a, b = NOSPACE.sub("", NOTE.sub("", a)), NOSPACE.sub("", NOTE.sub("", b))
    return re.findall(r"\d+", a) == re.findall(r"\d+", b) and difflib.SequenceMatcher(None, a, b).ratio() >= 0.97


def main() -> int:
    write = "--write" in sys.argv
    fixed, left, texted = 0, [], []
    for f in sorted(PARTS.glob("*.jsonl")):
        lines = f.read_text("utf-8").splitlines()
        out = []
        for ln in lines:
            if not ln.strip():
                out.append(ln)
                continue
            e = json.loads(ln)
            q, doc, page = e.get("quote", ""), e.get("doc_id"), e.get("page")
            text = graph_r2._page_text(doc, page)
            if q and text is not None and not graph_r2._on_page(q, text):
                want = NOSPACE.sub("", q)
                hit = [x.strip() for x in spec_v3.raw_lines(doc, int(page)) if NOSPACE.sub("", x) == want]
                near = [x.strip() for x in spec_v3.raw_lines(doc, int(page))
                        if x.startswith("|") and x.split("|")[1].strip() == q.split("|")[1].strip()]
                if len(hit) == 1:
                    e["quote"] = hit[0]
                    ln = json.dumps(e, ensure_ascii=False)
                    fixed += 1
                elif q.startswith("|") and len(near) == 1 and close(q, near[0]):
                    e["quote"] = near[0]
                    ln = json.dumps(e, ensure_ascii=False)
                    texted.append(f"{f.name}: {doc} p{page} {q[:60]}")
                else:
                    left.append(f"{f.name}: {doc} p{page} {q[:80]}")
            out.append(ln)
        if write and out != lines:
            f.write_text("\n".join(out) + "\n", "utf-8")
    print(f"quotes re-synced (spaces only): {fixed}; (printed words restored): {len(texted)}; left: {len(left)}")
    for x in texted:
        print("  TEXT", x)
    for x in left:
        print("  LEFT", x)
    return 0


if __name__ == "__main__":
    sys.exit(main())
