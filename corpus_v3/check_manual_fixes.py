"""Cross-check docs/manual-fixes-*.json against corpus_v3/src (operator 2026-11-23 rule, PROJECT_CONTEXT principle 5 exception).

Each list entry must be in effect on its (doc, page): a line holding a `[原印 …]` note whose text without notes holds the
corrected tokens and whose note (with the line) holds the printed tokens; a `kind: ruling` entry needs a ruling note
(`[截圖印 …]` or `[依新版規格書 …]`) instead. Every such note in all src files must be claimed by a list entry.
Tokens are counted as multisets (ASCII words/numbers, single CJK characters), so 0403h/4004h split across cells and
repeated cells (ms ms oms oms) are both checked. Usage: python3 corpus_v3/check_manual_fixes.py [fixes.json ...]   (default: every docs/manual-fixes-*.json)
"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
# every list (PROJECT_CONTEXT principle 5: docs/manual-fixes-*.json; Data-Fix-1 adds manual-fixes-2026-11-24.json)
FIXES = [Path(a) for a in sys.argv[1:]] or sorted((HERE.parent / "docs").glob("manual-fixes-*.json"))
PAGE = re.compile(r"<!-- page (\d+) -->")
ORIG = re.compile(r"\[原印 [^\]]*\]")
SHOT = re.compile(r"\[(?:截圖印 |依新版規格書 )[^\]]*\]")  # ruling notes: no 3 (rms1-cal), R3 (DEV regen resistor)
ANY_NOTE = re.compile(r"\[(?:(?:待確認|來源遮擋|手冊不一致|手冊疑似錯誤|中英版不一致)[:：]|原印 |截圖印 |依新版規格書 )[^\]]*\]")


def tok(s):
    return Counter(re.findall(r"[A-Za-z0-9.]+|[一-鿿]", s))


def le(a, b):
    return all(b[k] >= v for k, v in a.items())


def notes_by_page(doc):
    page, out, prev = 0, [], ""
    for i, ln in enumerate((HERE / "src" / f"{doc}.md").read_text(encoding="utf-8").split("\n"), 1):
        if m := PAGE.search(ln):
            page = int(m[1])
        for rx, kind in ((ORIG, "fix"), (SHOT, "ruling")):
            for m in rx.finditer(ln):
                alone = ln.strip() == m[0]  # a note on its own line (inside a fig block) annotates the line above
                out.append({"doc": doc, "page": page, "line": i, "kind": kind, "note": m[0],
                            "text": prev + " " + ln if alone else ln, "at": m.start() + (len(prev) + 1 if alone else 0)})
        prev = ln if ln.strip() else prev
    return out


def matches(e, n):
    if n["doc"] != e["doc_id"] or n["page"] != e["page"] or n["kind"] != e.get("kind", "fix"):
        return False
    line = tok(ANY_NOTE.sub(" ", n["text"]))
    note = tok(n["note"])
    printed, correct = tok(e["printed"]), tok(e["correct"])
    if n["kind"] == "ruling":  # body keeps the printed value; the note or body gives the ruled one
        return le(printed, line + note) and le(correct, line + note)
    if not le(correct, line):
        return False
    cell = n["text"][:n["at"]]
    cell = cell[max(cell.rfind("|"), cell.rfind("\n")) + 1:]
    if le(printed, note + tok(ANY_NOTE.sub(" ", cell))):  # the note (plus its own cell) restates the printed value
        return True
    diff = printed - correct  # e.g. 0403h 4004h: 0403h is in the EEP cell, 4004h must be in the note
    return bool(diff) and le(diff, note) and le(printed, note + line)


def main():
    fixes = [e for f in FIXES for e in json.loads(f.read_text(encoding="utf-8"))]
    notes = [n for p in sorted((HERE / "src").glob("*.md")) for n in notes_by_page(p.stem)]
    bad, claimed = [], set()
    for e in fixes:
        hit = [n for n in notes if matches(e, n)]
        tag = f"no {e['no']} {e['doc_id']} p{e['page']} {e['printed']!r} -> {e['correct']!r}"
        print(("OK   " if hit else "MISS ") + tag + "".join(f"  [src line {n['line']}]" for n in hit))
        if not hit:
            bad.append(tag)
        claimed |= {(n["doc"], n["line"], n["at"]) for n in hit}
    for n in notes:
        if (n["doc"], n["line"], n["at"]) not in claimed:
            bad.append(f"note not on the list: {n['doc']} p{n['page']} line {n['line']}: {n['note']}")
            print("EXTRA", bad[-1])
    for n in notes:
        if re.search(r"InhibitTime|0\.1us", n["text"]) and n["kind"] == "fix":
            bad.append(f"InhibitTime correction left (no 7 removed from the list): {n['doc']} line {n['line']}")
            print("EXTRA", bad[-1])
    shots = [n for n in notes if n["kind"] == "ruling"]
    print(f"{len(fixes)} list entries, {len(notes)} notes in src ({len(shots)} ruling), {len(claimed)} claimed;"
          f" {'PASS' if not bad else 'FAIL: ' + str(len(bad))}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
