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
def _registry() -> dict[str, dict]:
    return json.loads(retrieve.REGISTRY.read_text("utf-8"))["products"]


def shared_name() -> str:
    """The shared manual's name as the registry writes it first ('CANopen')."""
    return _registry()[SHARED]["aliases"][0]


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


def series_named(text: str) -> tuple[tuple[str, tuple[str, ...]], ...]:
    """The shared manual's series the text writes, each with the first registry alias of its families ('OMSX' ->
    ('OMS1',)); a series with no family yet (M0X) has none."""
    return tuple((name, tuple(_registry()[f]["aliases"][0] for f in sorted(fams))) for name, rx, fams in _chapters()
                 if rx.search(text))


def in_scope(passage: dict, names: frozenset[str]) -> bool:
    s = passage_scope(passage)
    return not s or bool(s & names)


def _chapter(title: str) -> str:
    """'9 9 DEV OD' (the chunker repeats the chapter number) -> '第 9 章 DEV OD'."""
    m = re.match(r"^(\d+)\s+(?:\1\s+)?(.+)$", title.strip())
    return f"第 {m[1]} 章 {m[2]}" if m else title.strip()


@functools.cache
def _unconfirmed_chapters() -> tuple[tuple[str, tuple[str, ...]], ...]:
    """Registry canopen.unconfirmed_chapters: (name, chapter numbers) whose series the manual never states (DA-03)."""
    spec = _registry()[SHARED].get("unconfirmed_chapters", {})
    return tuple((name, tuple(nums)) for name, nums in spec.items())


def unconfirmed(passage: dict) -> str:
    """Data-Fix-1 DA-03: the name of the unconfirmed chapter a shared-manual passage lies in ('CiA 402'), else ''.
    A chunk: its chapter or section number (section_path[0], [1]); a Lookup row: the number of its section heading."""
    if family(passage) != SHARED:
        return ""
    titles = ([passage.get("section_title") or ""] if str(passage.get("chunk_id") or "").startswith("L")
              else (passage.get("section_path") or [""])[:2])
    nums = [m[1] for t in titles if (m := re.match(r"\s*(\d+(?:\.\d+)*)", t))]
    return next((name for name, chs in _unconfirmed_chapters() for n in nums for ch in chs
                 if n == ch or n.startswith(ch + ".")), "")


def label(passage: dict, chapter: bool = False) -> str:
    """Fact-Table-1 FT-1: whom a passage applies to, as the model sees it next to the passage. From passage_scope and
    the registry's canopen.product_chapters only: a series chapter -> 'DEV 系列' (a series with no family yet:
    'M0X 系列（對應型號待確認）'), with chapter=True also its chapter ('DEV 系列｜第 9 章 DEV OD'); a product manual ->
    'BVP 產品手冊'; "" when the passage's manual is not in the corpus. A general passage (Fable 2026-11-24, decision
    section 3.4: never 全部系列): the shared manual -> 'CANopen 手冊通用章（DEV、BVP、M0X、OMSX）' (the series of
    product_chapters); a protocol manual -> 'CiA 402 協定手冊' (its first alias); another manual -> its family's
    product manual ('OMX 產品手冊'), else its title. Data-Fix-1 DA-03: a shared-manual chapter in the registry's
    unconfirmed_chapters (CiA 402: 16.2, 16.3, 17) -> 'CANopen 手冊 CiA 402 章（適用系列待確認）'."""
    sc = passage_scope(passage)
    if not sc:
        fam = family(passage)
        spec = _registry().get(fam) or {}
        if fam == SHARED:
            if u := unconfirmed(passage):  # DA-03: never a series list for a chapter that names none
                return f"{shared_name()} 手冊 {u} 章（適用系列待確認）"
            return f"{shared_name()} 手冊通用章（{'、'.join(name for name, _, _ in _chapters())}）"
        if spec.get("kind") == "protocol":
            return f"{spec['aliases'][0]} 協定手冊"
        return f"{fam.upper()} 產品手冊" if fam else (passage.get("title") or "")
    if "" in sc:
        return ""
    parts = []
    for name, _, fams in _chapters():
        if f"series:{name}" not in sc:
            continue
        text = f"{name} 系列" + ("" if fams else "（對應型號待確認）")
        if chapter:  # a Lookup row has no section_path: the chapter of a chunk on its page in that series
            src = (_pages().get((passage.get("doc_id"), passage["pages"][0]), ())
                   if str(passage.get("chunk_id") or "").startswith("L") else (passage,))
            title = next(((c.get("section_path") or [""])[0] for c in src if f"series:{name}" in passage_scope(c)), "")
            text += f"｜{_chapter(title)}" if title else ""
        parts.append(text)
    return "；".join(parts) if parts else "、".join(sorted(f.upper() for f in sc)) + " 產品手冊"


def _group(fam: str) -> tuple[str, ...] | None:
    return next((g for g in GROUPS if fam in g), None)
