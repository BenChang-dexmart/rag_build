"""Simplify-1 S1 (docs/briefs/2026-11-24/spec_simplify1.md, Fable 2026-11-24): which products a passage belongs to. The
named-product fact route (S2, demo/server.py retrieve_chunks) keeps only passages in the named scope. The top-passage
gate for a question that names nothing (S3) was withdrawn after CPU-3 (reviews/2026-11-24-fable-Simplify1-cpu3.md);
that path is Batch-1's infer_scope.py again.

The shared CANopen manual holds chapters of product series (registry canopen.product_chapters: series name -> its
families). That registry entry is the one place the series membership lives; a series with no family (none since the
operator confirmed M0X on 2026-12-21) is used only when the question writes its name. A protocol manual written for some
products only (registry applies_to: omx, the MIT manual, OMS1 and OMS2) is kept from the other named products."""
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
    return tuple((name, re.compile(rf"(?<![0-9A-Za-z]){re.escape(name)}(?![0-9A-Za-z])", re.I), frozenset(f.casefold() for f in fams))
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
    """The route's product families plus the series names the question writes; beside a product, also a manual with
    applies_to that the question writes by its own name ('RMS1 用 OMX 校正工具': OMX, not only MIT)."""
    out = {f.casefold() for f in route if f.casefold() not in PROTOCOL_FAMILIES}
    out |= {f for f in route if out and applies_to(f)
            and re.search(rf"(?<![0-9A-Za-z]){re.escape(_registry()[f]['aliases'][0])}(?![0-9A-Za-z])", question, re.I)}
    return frozenset(out | {f"series:{name}" for name, rx, _ in _chapters() if rx.search(question)})


def series_named(text: str) -> tuple[tuple[str, tuple[str, ...]], ...]:
    """The shared manual's series the text writes, each with the first registry alias of its families ('OMSX' ->
    ('OMS1',)); a series with no family yet (M0X) has none."""
    return tuple((name, tuple(_registry()[f]["aliases"][0] for f in sorted(fams))) for name, rx, fams in _chapters()
                 if rx.search(text))


def applies_to(fam: str) -> frozenset[str]:
    """Registry applies_to: the only products a protocol manual is written for; empty = it names none."""
    return frozenset(_registry().get(fam, {}).get("applies_to", []))


def manuals_for(route: list[str]) -> list[str]:
    """The protocol manuals whose applies_to holds a routed product."""
    return [f for f in _registry() if applies_to(f) & set(route)]


def shared_covers(route: list[str]) -> bool:
    """Whether the registry lists a routed product for the shared manual: under a series (product_chapters) or with a
    spec sheet that prints what a chapter describes (spec_sheet_chapters)."""
    spec = _registry()[SHARED]
    listed = {f for fams in spec["product_chapters"].values() for f in fams}
    listed |= {x["product"] for ch in spec["spec_sheet_chapters"].values() for x in ch["spec_sheets"]}
    return bool(listed & set(route))


def in_scope(passage: dict, names: frozenset[str]) -> bool:
    fam = family(passage)
    if names and (only := applies_to(fam)):
        return bool(names & (only | {fam}))
    s = passage_scope(passage)
    return not s or bool(s & names)


def _chapter(title: str) -> str:
    """'9 9 DEV OD' (the chunker repeats the chapter number) -> '第 9 章 DEV OD'."""
    m = re.match(r"^(\d+)\s+(?:\1\s+)?(.+)$", title.strip())
    return f"第 {m[1]} 章 {m[2]}" if m else title.strip()


def spec_sheet_chapter(passage: dict) -> str:
    """The name of the registry's spec_sheet_chapters entry a shared-manual passage lies in ('CiA 402'), else '': a
    chapter that names no series itself (DA-03). A chunk: its chapter or section number (section_path[0], [1]); a
    Lookup row: the number of its section heading."""
    if family(passage) != SHARED:
        return ""
    titles = ([passage.get("section_title") or ""] if str(passage.get("chunk_id") or "").startswith("L")
              else (passage.get("section_path") or [""])[:2])
    nums = [m[1] for t in titles if (m := re.match(r"\s*(\d+(?:\.\d+)*)", t))]
    return next((name for name, x in _registry()[SHARED].get("spec_sheet_chapters", {}).items() for n in nums
                 for ch in x["chapters"] if n == ch or n.startswith(ch + ".")), "")


def _spec_sheets(name: str) -> str:
    """'M1 p1 EtherCAT、…、OMS2 p2 CANBUS／EtherCAT': the spec sheets that print `name`, with page and bus."""
    return "、".join(f"{x['product'].upper()} p{x['page']} {'／'.join(x['bus'])}"
                    for x in _registry()[SHARED]["spec_sheet_chapters"][name]["spec_sheets"])


def label(passage: dict, chapter: bool = False) -> str:
    """Fact-Table-1 FT-1: whom a passage applies to, as the model sees it next to the passage. From passage_scope and
    the registry only: a series chapter -> 'DEV 系列' (a series named otherwise than its families:
    'OMSX 系列（OMS1、OMS2）'; one with no family yet: '…（對應型號待確認）'), with chapter=True also its chapter
    ('DEV 系列｜第 9 章 DEV OD'); a product manual -> 'BVP 產品手冊'; "" when the passage's manual is not in the corpus. A general passage (Fable 2026-11-24, decision
    section 3.4: never 全部系列): the shared manual -> 'CANopen 手冊通用章（DEV、BVP、M0X、OMSX）' (the series of
    product_chapters); a protocol manual -> 'CiA 402 協定手冊' (its first alias); another manual -> its family's
    product manual ('OMX 產品手冊（適用 OMS1、OMS2）' with applies_to), else its title. A shared-manual chapter in the
    registry's spec_sheet_chapters (CiA 402: 16.2, 16.3, 17) -> 'CANopen 手冊 CiA 402 章（規格書列有 CiA 402：M1 p1
    EtherCAT、…；其他系列規格書未列）' (operator 2026-12-21; 未列 is not 不支援)."""
    sc = passage_scope(passage)
    if not sc:
        fam = family(passage)
        spec = _registry().get(fam) or {}
        if fam == SHARED:
            if u := spec_sheet_chapter(passage):
                return f"{shared_name()} 手冊 {u} 章（規格書列有 {u}：{_spec_sheets(u)}；其他系列規格書未列）"
            return f"{shared_name()} 手冊通用章（{'、'.join(name for name, _, _ in _chapters())}）"
        if spec.get("kind") == "protocol":
            return f"{spec['aliases'][0]} 協定手冊"
        only = f"（適用 {'、'.join(sorted(f.upper() for f in applies_to(fam)))}）" if applies_to(fam) else ""
        return f"{fam.upper()} 產品手冊{only}" if fam else (passage.get("title") or "")
    if "" in sc:
        return ""
    parts = []
    for name, _, fams in _chapters():
        if f"series:{name}" not in sc:
            continue
        models = "、".join(sorted(f.upper() for f in fams)) or "對應型號待確認"
        text = f"{name} 系列" + ("" if models == name else f"（{models}）")
        if chapter:  # a Lookup row has no section_path: the chapter of a chunk on its page in that series
            src = (_pages().get((passage.get("doc_id"), passage["pages"][0]), ())
                   if str(passage.get("chunk_id") or "").startswith("L") else (passage,))
            title = next(((c.get("section_path") or [""])[0] for c in src if f"series:{name}" in passage_scope(c)), "")
            text += f"｜{_chapter(title)}" if title else ""
        parts.append(text)
    return "；".join(parts) if parts else "、".join(sorted(f.upper() for f in sc)) + " 產品手冊"


def _group(fam: str) -> tuple[str, ...] | None:
    return next((g for g in GROUPS if fam in g), None)
