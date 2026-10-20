"""Retrieval tokenizer (Milestone R1). Pure stdlib, deterministic.

Used for both chunk text and queries, so the same normalization applies to
both sides. Canonical evidence text in chunks.jsonl stays NFC; NFKC lives
only here.

tokenize(text) -> list[str], in reading order, duplicates kept (term
frequency matters for BM25).

Rules:
  1. NFKC (fullwidth -> ASCII, compatibility forms), ASCII-only lowercase.
     Markdown escapes (\\_ \\* \\#) are unescaped.
  2. "CiA 402" is joined to "cia402" so both spellings meet.
  3. ASCII runs are matched as whole technical tokens, in priority order:
       0x706, 0x0000          hex literal
       07-23, 09-26           Dexmart parameter number (NN-NN), atomic
       15.5, 0.1              decimal, atomic
       pji57-t5r10n-de-...    hyphen/underscore compound: emitted whole,
                              then each part (pji57, t5r10n, ...)
       3009h, 300ah, canopen, sdo, csp, n.m          word (a-z0-9, inner '.')
       24vdc, 15a, 0.1ms      number+known unit: whole, then number, unit
  4. CJK runs: overlapping bigrams; a one-character run is emitted as itself.
Everything else (punctuation, %, ±, spaces) separates tokens.
"""
from __future__ import annotations

import re
import unicodedata

_ASCII_LOWER = str.maketrans("ABCDEFGHIJKLMNOPQRSTUVWXYZ", "abcdefghijklmnopqrstuvwxyz")
_MD_ESCAPE = re.compile(r"\\([_*#\[\]()`|-])")
_CIA = re.compile(r"\bcia\s+(\d{3})\b")
_UNITS = "v|vdc|vac|a|ma|w|kw|nm|n\\.m|rpm|hz|khz|mhz|ms|us|s|mm|kg|g|bps|kbps|mbps"
_NUM_UNIT = re.compile(rf"(\d+(?:\.\d+)?)({_UNITS})")

_CJK = r"\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff"
_TOKEN = re.compile(
    rf"(?P<cjk>[{_CJK}]+)"
    r"|(?P<hex>0x[0-9a-f]+)(?![0-9a-z])"
    r"|(?P<param>(?<![0-9a-z.-])\d{2}-\d{2})(?![0-9a-z-])"
    r"|(?P<dec>(?<![0-9a-z.])\d+\.\d+)(?![0-9a-z.])"
    r"|(?P<word>[a-z0-9]+(?:\.[a-z0-9]+)*(?:[-_][a-z0-9]+(?:\.[a-z0-9]+)*)*)"
)


def normalize(text: str) -> str:
    text = unicodedata.normalize("NFKC", text).translate(_ASCII_LOWER)
    text = _MD_ESCAPE.sub(r"\1", text)
    return _CIA.sub(r"cia\1", text)


def tokenize(text: str) -> list[str]:
    out: list[str] = []
    for m in _TOKEN.finditer(normalize(text)):
        kind, tok = m.lastgroup, m.group()
        if kind == "cjk":
            out.extend([tok] if len(tok) == 1 else [tok[i : i + 2] for i in range(len(tok) - 1)])
        elif kind == "word" and ("-" in tok or "_" in tok):
            out.append(tok)
            out.extend(p for p in re.split(r"[-_]", tok) if p)
        elif kind == "word" and (nu := _NUM_UNIT.fullmatch(tok)):
            out.extend((tok, nu[1], nu[2]))
        else:
            out.append(tok)
    return out


if __name__ == "__main__":
    import sys

    for q in sys.argv[1:] or [sys.stdin.read()]:
        print(q, "->", tokenize(q))
