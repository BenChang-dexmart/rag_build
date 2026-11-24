"""Simplify-1 S1 (docs/briefs/2026-11-24/spec_simplify1.md, Fable 2026-11-24): which products a passage belongs to. The
named-product fact route (S2, demo/server.py retrieve_chunks) keeps only passages in the named scope. The top-passage
gate for a question that names nothing (S3) was withdrawn after CPU-3 (reviews/2026-11-24-fable-Simplify1-cpu3.md);
that path is Batch-1's infer_scope.py again.

The shared CANopen manual holds chapters of product series (registry canopen.product_chapters: series name -> its
families). That registry entry is the one place the series membership lives; a series with no family (M0X while its
products are UNKNOWN) is used only when the question writes its name."""
from __future__ import annotations

import functools
import json
import re

import retrieve

PROTOCOL_FAMILIES = frozenset({"canopen", "cia402", "omx"})  # rule-route destinations that are not products
GROUPS = (("canopen", "cia402"), ("omx",))  # the CANopen manual holds the CiA 402 chapters; the MIT manual stands apart
SHARED = "canopen"  # the protocol manual with product chapters


@functools.cache
def _chapters() -> tuple[tuple[str, re.Pattern, frozenset[str]], ...]:
    """Registry canopen.product_chapters as (series name, its pattern, its families)."""
    spec = json.loads(retrieve.REGISTRY.read_text("utf-8"))["products"][SHARED].get("product_chapters", {})
    return tuple((name, re.compile(rf"(?<![0-9A-Za-z]){re.escape(name)}(?![0-9A-Za-z])"), frozenset(f.casefold() for f in fams))
                 for name, fams in spec.items())


@functools.cache
def _families() -> dict[str, str]:
    return {d: (f or "").casefold() for d, f in retrieve.doc_products().items()}


def family(passage: dict) -> str:
    return _families().get(passage.get("doc_id"), "") or (passage.get("product_id") or "").casefold()


@functools.cache
def _pages() -> dict[tuple[str, int], tuple[dict, ...]]:
    """(doc_id, page) -> the chunks printed on that page, for the Lookup rows."""
    out: dict[tuple[str, int], list[dict]] = {}
    for c in retrieve.load_chunks():
        for p in range(c["pages"][0], c["pages"][-1] + 1):
            out.setdefault((c["doc_id"], p), []).append(c)
    return {k: tuple(v) for k, v in out.items()}


def passage_scope(passage: dict) -> frozenset[str]:
    """The products a passage belongs to; empty = general. A product manual: {family}. A product chapter of the shared
    manual: {'series:<name>'} plus the series' families. Any other protocol passage: empty. A Lookup row (L…, no
    section_path): the union over the chunks on its manual page."""
    if str(passage.get("chunk_id") or "").startswith("L"):  # as mvp4.passage
        return frozenset().union(*(passage_scope(c) for c in _pages().get((passage["doc_id"], passage["pages"][0]), ())))
    fam = family(passage)
    if fam not in PROTOCOL_FAMILIES:
        return frozenset({fam})
    if fam != SHARED:
        return frozenset()
    top = (passage.get("section_path") or [""])[0]
    return frozenset(x for name, rx, fams in _chapters() if rx.search(top) for x in (f"series:{name}", *fams))


def named(question: str, route: list[str]) -> frozenset[str]:
    """The route's product families plus the series names the question writes."""
    out = {f.casefold() for f in route if f.casefold() not in PROTOCOL_FAMILIES}
    return frozenset(out | {f"series:{name}" for name, rx, _ in _chapters() if rx.search(question)})


def in_scope(passage: dict, names: frozenset[str]) -> bool:
    s = passage_scope(passage)
    return not s or bool(s & names)


def _group(fam: str) -> tuple[str, ...] | None:
    return next((g for g in GROUPS if fam in g), None)
