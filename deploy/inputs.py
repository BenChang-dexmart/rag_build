"""Deploy-1 items 6 and 20: question normalization, the length / token checks, the PII flag.

Runs in the web process: token counts use the `tokenizers` library on the pinned revisions' tokenizer.json files in the
local Hugging Face cache (no transformers, no torch, no network).

Interpretation (reported): the checks run on the NFKC form (item 6). The text sent to search is the question with control
characters removed but NOT NFKC-folded, because every frozen measurement and the parity reference (retrieve()) use the
question as typed; the rerank token check therefore runs on both forms, so R7's ValueError cannot be reached.
"""
from __future__ import annotations

import functools
import re
import unicodedata
from pathlib import Path

import embed

GRANITE = embed.LOCAL["granite"]
RR = embed.RERANK["gte-rr"]
_EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
_PHONE = re.compile(r"(?<!\d)(?:\+?886[-\s]?)?(?:0?9\d{2}[-\s]?\d{3}[-\s]?\d{3}|0\d{1,2}[-\s]?\d{3,4}[-\s]?\d{4})(?!\d)")
_TWID = re.compile(r"(?<![A-Za-z0-9])[A-Z][12]\d{8}(?![A-Za-z0-9])")


def clean(text: str) -> str:
    """Control characters stripped (tab / newline / CR become a space), ends trimmed."""
    out = []
    for ch in text:
        if ch in "\t\n\r":
            out.append(" ")
        elif unicodedata.category(ch) != "Cc":
            out.append(ch)
    return "".join(out).strip()


def utf8_ok(obj) -> bool:
    """Every string in obj (dict keys and values, lists) encodes as UTF-8: JSON may carry lone surrogates ("\\ud800"),
    which the log cannot store (Prod-1 review fix 2; the trust-boundary check of both backends)."""
    if isinstance(obj, str):
        try:
            obj.encode("utf-8")
            return True
        except UnicodeEncodeError:
            return False
    if isinstance(obj, dict):
        return all(utf8_ok(k) and utf8_ok(v) for k, v in obj.items())
    if isinstance(obj, list):
        return all(utf8_ok(v) for v in obj)
    return True


def utf8_safe(text: str) -> str:
    """Text that can be logged: characters UTF-8 cannot encode become '?'."""
    return text.encode("utf-8", "replace").decode("utf-8")


def is_empty(text: str) -> bool:
    """Empty after removing format characters (Cf, e.g. U+200B) and whitespace (decision 16)."""
    return not any(not ch.isspace() and unicodedata.category(ch) != "Cf" for ch in text)


def nfkc(text: str) -> str:
    return unicodedata.normalize("NFKC", text)


def _snapshot(cache: Path, repo: str, rev: str) -> Path:
    return cache / ("models--" + repo.replace("/", "--")) / "snapshots" / rev


@functools.lru_cache(maxsize=4)
def _tok(path: str):
    from tokenizers import Tokenizer
    t = Tokenizer.from_file(path)
    t.no_padding()
    t.no_truncation()
    return t


class Checker:
    def __init__(self, hf_cache: Path, max_chars: int = 1000, rr_cap: int = 256):
        import json
        self.max_chars, self.rr_cap = max_chars, rr_cap
        self.rr = _tok(str(_snapshot(hf_cache, RR["id"], RR["revision"]) / "tokenizer.json"))
        rev = json.loads((embed.OUT / "granite" / "meta.json").read_text("utf-8"))["revision"]
        self.granite = _tok(str(_snapshot(hf_cache, GRANITE["id"], rev) / "tokenizer.json"))
        self.granite_cap = GRANITE["max_seq_length"]

    def rr_tokens(self, text: str) -> int:
        """gte-rr token count with special tokens, as embed.rr_encode counts `tok([q])["input_ids"]`."""
        return len(self.rr.encode(text).ids)

    def check(self, raw: str) -> dict:
        """{ok, question (cleaned, sent to search), question_nfkc, n_tokens_rr, reason}."""
        q = clean(raw)
        n = nfkc(q)
        nt = self.rr_tokens(n)
        out = {"question": q, "question_nfkc": n, "n_tokens_rr": nt, "ok": True, "reason": None}
        if is_empty(n):
            out |= {"ok": False, "reason": "empty"}
        elif len(n) > self.max_chars:
            out |= {"ok": False, "reason": "chars"}
        elif nt >= self.rr_cap or self.rr_tokens(q) >= self.rr_cap:
            out |= {"ok": False, "reason": "rr_tokens"}
        elif len(self.granite.encode(q).ids) > self.granite_cap:
            out |= {"ok": False, "reason": "granite_tokens"}
        return out


def pii_flag(text: str) -> bool:
    """Item 20: report-only flag for an e-mail address, phone number or Taiwan ID number pattern."""
    return bool(_EMAIL.search(text) or _PHONE.search(text) or _TWID.search(text))
