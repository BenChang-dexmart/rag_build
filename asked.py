"""How a customer's question is read when it is matched: one place for spellings the manuals do not use.

names(question): spellings of characters and products. reading(question): names, then parameter and object numbers.
Both return text for matching only (routes, lookup keys, BM25 terms). The model, the vectors, the reranker, the stored
replays and the log get the question as typed; the manuals' text never passes through here. A question already written as
the manuals write it comes back unchanged. Each rule is one function, applied in the order written here."""
from __future__ import annotations

import functools
import json
import re

NAMES: list = []
NUMBERS: list = []


@functools.lru_cache(maxsize=4096)
def names(question: str) -> str:
    for rule in NAMES:
        question = rule(question)
    return question


@functools.lru_cache(maxsize=4096)
def reading(question: str) -> str:
    question = names(question)
    for rule in NUMBERS:
        question = rule(question)
    return question


def keys(question: str) -> list[str]:
    """The parameter numbers, objects and codes the question names, as lookup_v3.keys writes them."""
    import lookup_v3
    return lookup_v3.keys(reading(question))


# --- shared by the rules below ---
# a number followed by one of these is a quantity, not a parameter or an object
_QUANTITY = (r"(?!\s*(?:rpm|r/min|k?hz|[kmu]?s(?:ec)?\b|m?a\b|m?v(?:dc|ac)?\b|k?w\b|mm|m\b|k?bps|kbit|bits?\b|%|pulses?|ppr|counts?|"
             r"個|筆|次|組|台|顆|條|秒|年|版|伏|安|瓦|公尺|轉))")
_DASH = "\\-‐‑‒–—―−﹣－_＿"  # what stands for a hyphen
_WIDE = {c + 0xFEE0: c for c in (*range(0x30, 0x3A), *range(0x41, 0x5B), *range(0x61, 0x7B))} | {0x3000: 0x20}


@NAMES.append
def _wide(q: str) -> str:
    return q.translate(_WIDE)


@functools.cache
def _printed() -> dict[str, frozenset[str]]:
    """Every key of the lookup table -> the product families whose manuals print it."""
    import lookup_v3
    out: dict[str, set] = {}
    for r in lookup_v3.load():
        for k in r["key"]:
            out.setdefault(k, set()).add(r["product"])
    return {k: frozenset(v) for k, v in out.items()}


@functools.cache
def _products() -> dict:
    import retrieve
    return json.loads(retrieve.REGISTRY.read_text("utf-8"))["products"]


@functools.cache
def _router():
    import retrieve
    return retrieve.Analyzer(retrieve.DEFAULT)


# --- item 14: other dashes, joined digits ---


# --- item 10: 0X6040, and 6040 next to a word that says it is an object ---


# --- item 12: 1400h:03h, 1400h:0x03, 1400h sub 03h ---


# --- item 15: CiA 402 next to Chinese, CAN-open ---


# --- item 17: can, the bus ---


# --- item 5: D-EV is DEV, not EV ---


# --- item 16: a whole new question while another one waits for the model ---
