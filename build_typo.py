#!/usr/bin/env python3
"""Writes typo.json, what asked.likely knows besides the manuals (run again when the manuals change; test_typo.py says when):
sounds: Mandarin reading -> the common Traditional characters read so (Unicode Unihan_Readings, Big5 level 1).
common: Chinese words of two characters in everyday use; written, they are meant. From the word list of libchewing 0.11 (LGPL-2.1-or-later,
  Copyright 2025 libchewing Core Team), those it counts COMMON times or more: 技術 2458, 未知 524; below it are words that are rather a
  typing error in a question about drives (街角 39 for 接腳).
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


CHEWING, COMMON = Path("/usr/share/libchewing/tsi.dat"), 50


def common_words() -> str:
    """Each entry of the file is a DER sequence: the word as a UTF8String, how often it was counted as an INTEGER."""
    raw, out = CHEWING.read_bytes(), set()
    for m in re.finditer(rb"\x30[\x0b-\x7f]\x0c\x06((?:[\xe3-\xe9][\x80-\xbf]{2}){2})\x02([\x01-\x04])", raw):
        if int.from_bytes(raw[m.end():m.end() + m[2][0]], "big") >= COMMON:
            out.add(m[1].decode("utf-8"))
    return "".join(sorted(out))


def dictionary() -> set[str]:
    return {w.split("/")[0].strip().casefold() for f in DICTIONARIES for w in f.read_text("utf-8", "replace").splitlines()}


def words() -> list[str]:
    known = asked._english_words()
    return sorted(w for w in dictionary() if re.fullmatch("[a-z]{5,}", w) and w not in known and asked._one_slip(w, known))


if __name__ == "__main__":
    OUT.write_text(json.dumps({"sounds": sounds(sys.argv[1]), "common": common_words(), "words": " ".join(words())}, ensure_ascii=False, indent=0) + "\n", "utf-8")
