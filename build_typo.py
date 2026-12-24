#!/usr/bin/env python3
"""Writes typo.json, what asked.likely knows besides the manuals (run again when the manuals change; test_typo.py says when):
sounds: Mandarin reading -> the common Traditional characters read so (Unicode Unihan_Readings, Big5 level 1).
common: Chinese words of two characters in everyday use; written, they are meant. From the word list of libchewing 0.11 (LGPL-2.1-or-later,
  Copyright 2025 libchewing Core Team), those it counts COMMON times or more: 技術 2458, 未知 524; below it are words that are rather a
  typing error in a question about drives (街角 39 for 接腳).
technical: the common words that belong to the manuals' subject: printed there often beside how common they are (電阻 89 times, 984).
others: words of two characters that are right as typed though neither the manuals nor common have them: rare words of the list that
  only nearly sound like a term (反例), and those found PROSE times or more in technical documents (致動, 顯式).
simplified: Simplified character and its Traditional one, two by two (Windows' own table).
looks: a character and one of a technical word it looks like, two by two (輪輸): the nearest five by their picture in two fonts.
words: English words one slip away from a word of the manuals; written, they are meant.

  DEXRAG_MVP=3 python build_typo.py [Unihan_Readings.txt.bz2] [--counts words.json] [--prose folder ...]
A part whose source is not on the machine stays as typo.json has it: the dictionaries and the word list are the system's (wamerican,
hunspell-en-us, libchewing; --counts is the list as {word: count}), the Simplified characters and the fonts those of Windows."""
import argparse
import bz2
import collections
import json
import re
import sys
from pathlib import Path

import asked

OUT = Path(__file__).resolve().parent / "typo.json"
DICTIONARIES = (Path("/usr/share/dict/american-english"), Path("/usr/share/hunspell/en_US.dic"))
KEYS = ("sounds", "common", "technical", "others", "simplified", "looks", "words")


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


def counted() -> dict[str, int]:
    """Each entry of the file is a DER sequence: the word as a UTF8String, how often it was counted as an INTEGER."""
    raw, out = CHEWING.read_bytes(), {}
    for m in re.finditer(rb"\x30[\x0b-\x7f]\x0c\x06((?:[\xe3-\xe9][\x80-\xbf]{2}){2})\x02([\x01-\x04])", raw):
        w = m[1].decode("utf-8")
        out[w] = max(out.get(w, 0), int.from_bytes(raw[m.end():m.end() + m[2][0]], "big"))
    return out


def common_words() -> str:
    return "".join(sorted(w for w, n in counted().items() if n >= COMMON))


PRINTED, SHARE = 10, 0.05  # 電阻 .09, 加速 .07, 轉向 .08 of how often the list counts them; 環境 .001, 工作 .001


def technical(counts: dict[str, int]) -> str:
    """Without the pairs that are mostly a part of other words (能說, from 功能說明; 器使, from 驅動器使用)."""
    import retrieve
    pairs, beside = collections.Counter(), collections.defaultdict(collections.Counter)
    for c in retrieve.load_chunks():
        for run in re.findall("[\u3400-\u9fff]+", "\n".join([c["text"], *(c.get("section_path") or [])])):
            for i in range(len(run) - 1):
                pairs[run[i:i + 2]] += 1
                beside[run[i:i + 2], 0][run[max(0, i - 1):i + 1]] += 1
                beside[run[i:i + 2], 1][run[i + 1:i + 3]] += 1
    everyday = set(asked._two("common"))

    def part(w: str) -> bool:
        return any(sum(n for o, n in beside[w, side].items() if len(o) == 2 and (o in everyday and pairs[o] > pairs[w] or pairs[o] >= 5 * pairs[w]))
                   >= .8 * pairs[w] for side in (0, 1))
    return "".join(w for w in asked._two("common") if pairs[w] >= PRINTED and w in counts and pairs[w] / (counts[w] + 20) >= SHARE
                   and not asked._SMALL_WORDS & set(w) and not part(w))


PROSE = 3


def others(counts: dict[str, int], folders: list[str]) -> str:
    """Needs typo.json without this part."""
    m = asked._manual_words()
    rare = {w for w, n in counts.items() if len(w) == 2 and n < COMMON and len(t := asked._alike(w)) == 1 and w not in t and t <= m.terms
            and not asked._spelled(w, m.by_sound[0], asked._readings()[0])}
    runs = {run for d in folders for f in sorted(Path(d).rglob("*.md")) for run in re.findall("[\u3400-\u9fff]{2,}", f.read_text("utf-8", "replace"))}
    read = collections.Counter(typed for run in runs for typed, _ in asked.likely(run))
    return "".join(sorted(rare | {w for w, n in read.items() if n >= PROSE and len(w) == 2 and w == w.translate(asked._scripts()[0])}))


def simplified() -> str:
    """The Traditional character Windows itself gives comes first where one Simplified character stands for several (发: 發, 髮)."""
    import ctypes

    def other(c: str, flag: int) -> str:
        out = ctypes.create_unicode_buffer(8)
        return out.value[:n] if (n := ctypes.windll.kernel32.LCMapStringEx("zh-CN", flag, c, 1, out, 8, None, None, 0)) else c
    pairs = [(other(s, 0x04000000) != t, s, t) for t in asked._readings()[0] if len(s := other(t, 0x02000000)) == 1 and s != t]
    return "".join(s + t for _, s, t in sorted(pairs))


FONTS = (Path("C:/Windows/Fonts/msjh.ttc"), Path("C:/Windows/Fonts/mingliu.ttc"))


def looks() -> str:
    import numpy as np
    from PIL import Image, ImageDraw, ImageFilter, ImageFont
    chars, seen = sorted(asked._readings()[0]), 0
    for font in (ImageFont.truetype(str(f), 48) for f in FONTS):
        rows = []
        for c in chars:
            ImageDraw.Draw(im := Image.new("L", (56, 56))).text((4, 0), c, 255, font=font)
            v = np.asarray(im.filter(ImageFilter.GaussianBlur(1.5)).resize((28, 28)), dtype="f").ravel()
            rows.append((v - v.mean()) / np.linalg.norm(v - v.mean()))
        seen = seen + np.array(rows)
    seen /= np.linalg.norm(seen, axis=1, keepdims=True)
    out = []
    for c in sorted({c for w in asked._manual_words().known for c in w} & set(chars)):
        near = seen @ seen[chars.index(c)]
        out += [chars[i] + c for i in np.argsort(-near)[1:6] if near[i] >= .8]
    return "".join(out)


def dictionary() -> set[str]:
    return {w.split("/")[0].strip().casefold() for f in DICTIONARIES for w in f.read_text("utf-8", "replace").splitlines()}


def words() -> list[str]:
    known = asked._english_words()
    return sorted(w for w in dictionary() if re.fullmatch("[a-z]{5,}", w) and w not in known and asked._one_slip(w, known))


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("readings", nargs="?")
    p.add_argument("--counts")
    p.add_argument("--prose", nargs="+")
    a = p.parse_args()
    data = {k: "" for k in KEYS} | json.loads(OUT.read_text("utf-8"))

    def put(key: str, value) -> None:
        data[key] = value
        OUT.write_text(json.dumps({k: data[k] for k in KEYS}, ensure_ascii=False, indent=0) + "\n", "utf-8", newline="\n")
        for f in vars(asked).values():
            if hasattr(f, "cache_clear"):
                f.cache_clear()
    counts = json.loads(Path(a.counts).read_text("utf-8")) if a.counts else counted() if CHEWING.exists() else None
    if a.readings:
        put("sounds", sounds(a.readings))
    if CHEWING.exists():
        put("common", common_words())
    if sys.platform == "win32":
        put("simplified", simplified())
    if counts:
        put("technical", technical(counts))
    if all(f.exists() for f in FONTS):
        put("looks", looks())
    if counts and a.prose:
        put("others", "")
        put("others", others(counts, a.prose))
    if all(f.exists() for f in DICTIONARIES):
        put("words", " ".join(words()))


if __name__ == "__main__":
    main()
