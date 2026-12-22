#!/usr/bin/env python3
"""Writes typo.json, what asked.likely knows besides the manuals (run again when the manuals change; test_typo.py says when):
sounds: Mandarin reading -> the common Traditional characters read so (Unicode Unihan_Readings, Big5 level 1).
words: English words one slip away from a word of the manuals; written, they are meant.

  DEXRAG_MVP=3 python build_typo.py Unihan_Readings.txt.bz2
The dictionaries are the system's (wamerican, hunspell-en-us)."""
import bz2
import json
import re
import sys
from pathlib import Path

import asked

OUT = Path(__file__).resolve().parent / "typo.json"
DICTIONARIES = (Path("/usr/share/dict/american-english"), Path("/usr/share/hunspell/en_US.dic"))


def common(c: str) -> bool:
    try:
        return 0xA440 <= int.from_bytes(c.encode("big5"), "big") <= 0xC67E
    except UnicodeEncodeError:
        return False


def sounds(path: str) -> dict[str, str]:
    out: dict[str, set] = {}
    with bz2.open(path, "rt", encoding="utf-8") as f:
        for line in f:
            if line.startswith("U+") and (row := line.rstrip("\n").split("\t"))[1] in ("kMandarin", "kHanyuPinlu"):
                c = chr(int(row[0][2:], 16))
                for r in (re.sub(r"\(.*", "", x) for x in row[2].split()) if common(c) else ():
                    out.setdefault(r, set()).add(c)
    return {r: "".join(sorted(out[r])) for r in sorted(out)}


def dictionary() -> set[str]:
    return {w.split("/")[0].strip().casefold() for f in DICTIONARIES for w in f.read_text("utf-8", "replace").splitlines()}


def words() -> list[str]:
    known = asked._english_words()
    return sorted(w for w in dictionary() if re.fullmatch("[a-z]{5,}", w) and w not in known and asked._one_slip(w, known))


if __name__ == "__main__":
    OUT.write_text(json.dumps({"sounds": sounds(sys.argv[1]), "words": " ".join(words())}, ensure_ascii=False, indent=0) + "\n", "utf-8")
