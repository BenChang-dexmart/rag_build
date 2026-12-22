"""Answer-1 A3 (docs/briefs/2026-11-23/spec_answer1.md; PM 2026-11-23): where the fact route searches when the question
names no product. One search across every family; the top five passages decide:
  - one product family with >= 2 of them            -> answer from that family, the reply led by an "inferred" line;
  - no product family with >= 2, the protocol families present are exactly canopen and cia402, >= 2 of them together
                                                      -> answer from both manuals as one scope (Batch-1 a3, Fable
                                                         2026-11-24: the CANopen manual holds the CiA 402 chapters;
                                                         omx stays apart);
  - no product family with >= 2, one protocol manual  -> answer from that manual (CANopen / CiA 402 / MIT mode);
    (canopen, cia402, omx) with >= 2
  - otherwise                                         -> no scope: the fact route asks back as before.
The product branch is off unless DEXRAG_INFER_PRODUCT=1 (PM 2026-11-23, "不講錯" first: none of the eight target
questions needs it, and on 11-11 the same rule inferred the wrong family for dev mvp3-252 / mvp3-264); off, a single
product family is an ask-back (gate product_off). The protocol branch is always on.
Every reply still goes through mvp4.answer's claim check; this module only picks the passages."""
from __future__ import annotations

import copy
import functools
import json
import os
import re

import asked
import mvp4
import reason
import retrieve
import scope
import series_check

PROTOCOL = {"canopen": ("CANopen", "CANopen"), "cia402": ("CiA 402", "CiA 402"), "omx": ("MIT 模式（OMX）", "MIT mode (OMX)")}
MERGED = ("canopen", "cia402")  # Batch-1 a3: one protocol scope
LABEL = {**PROTOCOL, "+".join(MERGED): ("CANopen／CiA 402", "CANopen / CiA 402")}


# W2 (docs/briefs/2026-12-15/fable-gate3-pivot.md 三; operator 2026-12-15, replacing the 11-24 rule (3) for this case
# only): a question that names no product, whose parameter numbers / object indices (lookup_v3.keys) are printed in
# the manuals of exactly one product family, is answered from that family's manuals and the reply says only that
# series' manuals have the number. Uniqueness is decided on every chunk of the corpus, not on the retrieved passages;
# a key any protocol manual prints (the shared CANopen manual and its series chapters, CiA 402, MIT mode) is not
# unique. Two or more families, a key printed nowhere, or keys of different families: nothing changes. On unless
# DEXRAG_ONESERIES is set to something else than 1 (the shipped default since Gate-4 prep, 2026-12-16;
# DEXRAG_ONESERIES=0 is the path before W2; separate from DEXRAG_ROWPRINT).
def one_series_on() -> bool:
    """Read at call time, as mvp4.rowprint_on()."""
    return os.environ.get("DEXRAG_ONESERIES", "1") == "1"


_KEY_FAMILIES: dict[int, tuple[list, dict]] = {}
SHORT_HEX_RX = re.compile(r"(?<![0-9A-Za-z])[0-9A-Fa-f]{3}[hH](?![0-9A-Za-z])")  # a 3-digit h form: not read as a key


def key_families(chunks: list[dict]) -> dict[str, frozenset[str]]:
    """lookup_v3.keys (ranges expanded, 0x0800 read as 0800h) of every chunk -> the families of the manuals printing
    it; a manual with no family in the manifest counts as family ''. Built once per chunk list (the engine's)."""
    import lookup_v3
    hit = _KEY_FAMILIES.get(id(chunks))
    if hit is None or hit[0] is not chunks:
        mapping, out = retrieve.doc_products(), {}
        for c in chunks:
            fam = (mapping.get(c.get("doc_id")) or "").casefold()
            for k in lookup_v3.keys(c.get("text") or ""):
                out.setdefault(k, set()).add(fam)
        hit = _KEY_FAMILIES[id(chunks)] = (chunks, {k: frozenset(v) for k, v in out.items()})
    return hit[1]


def one_series(question: str, chunks: list[dict]) -> str | None:
    """The one product family whose manuals print every key the question writes, else None (no key, a key printed
    nowhere, in >= 2 families, in a protocol manual or a manual with no family, or a 3-digit h form in the question,
    which lookup_v3.keys reads as a register but may be hours: '運轉 410h')."""
    keys = asked.keys(question)
    if not keys or SHORT_HEX_RX.search(question):  # review 🟢: '410h' may be hours, not register 0410h
        return None
    index = key_families(chunks)
    fams = frozenset().union(*(index.get(k, frozenset()) for k in keys))
    if len(fams) != 1 or not all(index.get(k) for k in keys):
        return None
    fam = next(iter(fams))
    return fam if fam and fam not in scope.PROTOCOL_FAMILIES else None


def one_series_lead(family: str, question: str, lang: str) -> str:
    """The first line of a W2 reply: what the manuals print, not an inference from the search."""
    name = json.loads(retrieve.REGISTRY.read_text("utf-8"))["products"][family]["aliases"][0]
    keys = asked.keys(question)
    return (f"No model was named; among our manuals only the {name} series manuals list {', '.join(keys)}, so this "
            f"follows the {name} manual. Tell me if you use another model." if lang == "en" else
            f"您未寫明型號；手冊中只有 {name} 系列的手冊有 {'、'.join(keys)} 這個編號，以下依 {name} 系列手冊回答；"
            "若您使用其他型號請告知。")


# PM 2026-12-22 (13-four-fixes.md, 1): words that point at the customer's own drive without naming it. 'it' counts only
# beside a drive, driver or unit of the question; 這台電腦 and 這台 PLC are other devices.
_THIS_DRIVE = re.compile(
    r"[這这那此本]\s*一?\s*[台臺款顆颗](?!\s*(?:電腦|电脑|筆電|主機|伺服器|機器(?!人)|設備|儀器|示波器|電源供應器|PLC|HMI|PC(?![A-Za-z])))|"
    r"[這这那此](?:一)?[個个]?\s*(?:驅動器|驱动器|馬達|马达|電機|电机|機種|机种|型號|型号)|"
    r"\bthis\s+(?:(?:motor|servo|brushless|BLDC|dual|joint|Dexmart)\s+)*(?:drive|driver|unit|motor|model|device|product)s?\b(?!\s*['’]s\s+unit)", re.I)
_IT = re.compile(r"\bit\b", re.I)
_A_DRIVE = re.compile(r"\b(?:a|an|the|my|our|one)\s+(?:[A-Za-z]+\s+)?(?:drive|driver|unit)\b(?!\s+(?:of|for)\b)", re.I)
# letters and digits written like a model (EC550): the question names one, even if no manual has it
_MODEL_CODE = re.compile(r"(?<![A-Za-z0-9])(?!(?:RS|CIA|DS|DC|AC|IP|IEC|UL|EN|FC|ID|SW|CN|TB|FF|CAT|PIN|BIT|MODE|METHOD)[ -]?\d)[A-Z]{2,}-?\d{2,}[A-Z0-9]*(?![A-Za-z0-9])")


def asks_for_the_model(question: str, route: list[str], raw: str | None) -> bool:
    """The model found no answer in the passages (its own `insufficient`, not a sentence the check dropped) to a question
    about 'this drive' that names no product: which one it is may settle it, so 'not in the manuals' is not said yet."""
    try:
        if json.loads(raw).get("status") != "insufficient":
            return False
    except (TypeError, ValueError, AttributeError):
        return False
    text = asked.names(asked.plain(question))
    return (all(f in scope.PROTOCOL_FAMILIES for f in route) and not _MODEL_CODE.search(text)
            and bool(_THIS_DRIVE.search(text) or _IT.search(text) and _A_DRIVE.search(text)))


def infer(engine, question: str) -> dict:
    """{'scope': family (or 'canopen+cia402') or None, 'families': the scope's families,
    'gate': product | protocol | multi_product | weak_evidence | product_off, 'passages': the scope's}."""
    mapping = retrieve.doc_products()
    _route, _ids, passages = engine.retrieve_chunks_for_products(question, sorted(set(mapping.values())))
    top = [(mapping.get(p.get("doc_id")) or "").casefold() for p in passages[:5]]
    products = reason._products_from_passages(passages)  # families other than the protocol manuals, >= 2 of the top 5
    protocols = sorted({f for f in top if f in PROTOCOL and top.count(f) >= 2})
    present = {f for f in top if f in PROTOCOL}
    majority = _protocol_majority(top) if mvp4.s1_on() else None
    if majority:  # S1 F3 (spec_s1_gate.md; DEXRAG_S1=0 turns it off): protocol manuals holding >= 3 of the top 5 go before product_off
        return {"scope": "+".join(majority), "families": majority, "gate": "protocol",
                "passages": reason._passages_for_products(passages, majority),
                "searched": [p.get("chunk_id") for p in passages]}
    if len(products) == 1 and os.environ.get("DEXRAG_INFER_PRODUCT") != "1":
        return {"scope": None, "families": [], "gate": "product_off", "passages": [], "searched": [p.get("chunk_id") for p in passages]}
    if len(products) == 1:
        families, gate = [products[0]], "product"
    elif not products and present == set(MERGED) and sum(top.count(f) for f in MERGED) >= 2:
        families, gate = list(MERGED), "protocol"
    elif not products and len(protocols) == 1:
        families, gate = protocols, "protocol"
    else:
        return {"scope": None, "families": [], "gate": "multi_product" if products else "weak_evidence", "passages": [],
                "searched": [p.get("chunk_id") for p in passages]}
    return {"scope": "+".join(families), "families": families, "gate": gate,
            "passages": reason._passages_for_products(passages, families),
            "searched": [p.get("chunk_id") for p in passages]}


def _protocol_majority(top: list) -> list | None:
    """S1 F3: canopen and cia402 together, or omx, holding >= 3 of the top 5 passages; else None."""
    if sum(top.count(f) for f in MERGED) >= 3:
        return [f for f in MERGED if f in top]
    return ["omx"] if top.count("omx") >= 3 else None


def lead(scope: str, gate: str, lang: str) -> str:
    """The first line of an inferred reply; it always says the scope is inferred (推論 / inferred, rule of 11-23)."""
    if gate == "protocol":
        zh, en = LABEL[scope]
        return (f"(Inferred) No model was named; this is answered from the {en} manual as a general protocol question. "
                "Tell me if you use a specific model." if lang == "en" else
                f"（推論）您未寫明型號，以下視為通用協定問題，依 {zh} 手冊回答；若您使用特定型號請告知。")
    name = scope.upper()
    return (f"(Inferred) No model was named; the search results point to the {name} series, so this follows its manual. "
            "Tell me if you use another model." if lang == "en" else
            f"（推論）您未寫明型號，依檢索結果推論為 {name} 系列，以下依該系列手冊回答；若您使用其他型號請告知。")


# --- S1 item 2 (spec_s1_gate.md section 2; DEXRAG_S1=0 turns it off): a question that names nothing and that infer() leaves without
# a scope is answered, asked back or abstained from by the evidence of every group, not by the top five passages.
# Group (spec F1) = a scope.passage_scope value: a product family, a series chapter of the shared manual, or the empty
# set (general chapters and protocol manuals) as one group "general". Retrieval keeps them apart (k passages each);
# the decision, maxItems and the reply count them by product family (s1_group, PM 2026-12-08).
S1_GATES = ("product_off", "multi_product", "weak_evidence")
S1_K = 2  # passages per group (spec 2(a): the developer's choice; eval/s1_gate/c3_coverage.out)
S1_MAX_CHARS = 30000  # the passage blocks sent to the model, in characters (C6: under vLLM --max-model-len 24576)
S1_MAX_TOKENS = 4000  # the reply budget on this path: one claim per group needs more than the fact route's 2000
S1_PROMPT = mvp4.PROMPTS / "s1_groups.txt"  # the one added sentence (spec 2(b))
GENERAL = frozenset()


def s1_families() -> tuple[list[str], list[str]]:
    """(product families, protocol families) of the corpus, each searched on its own (spec 2(a))."""
    fams = sorted({(f or "").casefold() for f in retrieve.doc_products().values()} - {""})
    return [f for f in fams if f not in scope.PROTOCOL_FAMILIES], [f for f in fams if f in scope.PROTOCOL_FAMILIES]


def s1_group(sc: frozenset) -> frozenset:
    """The group a passage counts for in the decision (PM 2026-12-08): by product family. A series chapter of the
    shared manual whose registry entry maps to exactly one family ({'series:DEV', 'dev'}) is that family's group
    ({'dev'}, the product manual's own); a series with no family or several (OMSX) stays its own group; general stays
    general."""
    fams = {x for x in sc if not x.startswith("series:")}
    return frozenset(fams) if len(fams) == 1 and len(sc) > len(fams) else sc


def s1_group_name(sc: frozenset, lang: str) -> str:
    """A group's display name: 'OMS1', 'DEV 系列（CANopen 手冊）', '通用章與協定手冊'."""
    if not sc:
        return "general chapters and protocol manuals" if lang == "en" else "通用章與協定手冊"
    name = series_check.name(sc)
    if any(x.startswith("series:") for x in sc):
        return f"{name} series ({scope.shared_name()} manual)" if lang == "en" else f"{name} 系列（{scope.shared_name()} 手冊）"
    return name


def s1_passages(engine, question: str, k: int = S1_K, max_chars: int = S1_MAX_CHARS) -> tuple[list[dict], list[frozenset]]:
    """(passages for the model, the groups searched). One retrieve_chunks_for_products per product family and one over
    the protocol manuals; each call's passages are split by scope.passage_scope and the first k of each group kept;
    merged in group order, duplicates dropped. Over max_chars (scope labels included) the later ranks go first: rank 1
    of every group is kept before rank 2 of any."""
    products, protocols = s1_families()
    by_group: dict[frozenset, list[dict]] = {}
    for fams in [[f] for f in products] + [protocols]:
        _route, _ids, got = engine.retrieve_chunks_for_products(question, fams)
        for p in got:
            by_group.setdefault(scope.passage_scope(p), []).append(p)
    groups = [frozenset({f}) for f in products if frozenset({f}) in by_group]
    groups += sorted((g for g in by_group if g not in groups), key=lambda g: (not g, sorted(g)))
    seen, ranked = set(), []
    for g in groups:
        kept = []
        for p in by_group[g]:
            if p.get("chunk_id") not in seen and len(kept) < k:
                seen.add(p.get("chunk_id"))
                kept.append(p)
        ranked.append(kept)
    chosen, used = set(), 0
    for rank in range(k):
        for kept in ranked:
            if rank < len(kept):
                size = len(mvp4.block(0, kept[rank]))
                if used + size <= max_chars:
                    chosen.add(id(kept[rank]))
                    used += size
    return [p for kept in ranked for p in kept if id(p) in chosen], groups


def s1_messages(question: str, passages: list[dict]) -> list[dict]:
    """mvp4.messages with the one added sentence (spec 2(b)), the number of groups written in."""
    msgs = mvp4.messages(question, passages)
    n = len({s1_group(scope.passage_scope(p)) for p in passages})
    line = S1_PROMPT.read_text("utf-8").strip().replace("{{N}}", str(n))
    return msgs[:-1] + [{**msgs[-1], "content": msgs[-1]["content"].rstrip("\n") + "\n\n" + line + "\n"}]


def s1_schema(passages: list[dict]) -> dict:
    """mvp4.SCHEMA with claims.maxItems = the number of groups among the passages; nothing else changes."""
    schema = copy.deepcopy(mvp4.SCHEMA)
    schema["properties"]["claims"]["maxItems"] = max(1, len({s1_group(scope.passage_scope(p)) for p in passages}))
    return schema


@functools.cache
def _names_rx() -> re.Pattern:
    """Every registry alias and every shared-manual series name: a group's sentence names its own product, which is
    not a value (OMS1 / RMS1 would make two equal values differ)."""
    reg = json.loads(retrieve.REGISTRY.read_text("utf-8"))["products"]
    names = {a for spec in reg.values() for a in spec.get("aliases") or []}
    names |= {n for spec in reg.values() for n in (spec.get("product_chapters") or {})}
    alt = "|".join(re.escape(n) for n in sorted(names, key=len, reverse=True))
    return re.compile(rf"(?<![0-9A-Za-z])(?:{alt})(?![0-9A-Za-z])", re.I)


def s1_tokens(text: str) -> frozenset[str]:
    """series_check.tokens of a claim text, product and series names taken out first."""
    return series_check.tokens(_names_rx().sub(" ", text))


def decide(values: dict, insufficient: bool, dropped: bool) -> tuple[str, str]:
    """(status, trace gate) from the groups whose claims passed the check. Pure; the program decides, not the model.
    values: group -> the token set its passed claims' quotes print (s1_values), empty for a group whose passages
    print the question's key but that got no passed claim; insufficient: the model replied
    status insufficient (a reply that did not parse is not); dropped: the check dropped >= 1 claim.
      0 groups, insufficient, nothing dropped -> abstain        s1_none
      0 groups, otherwise                     -> clarify        s1_none  (status quo, spec F6)
      1 group                                 -> clarify        s1_one   (operator 2026-11-24 (3))
      >= 2, a group's set is empty            -> clarify        s1_uncomparable (s1_list as for s1_differ)
      >= 2, every set equal                   -> answer         s1_same
      >= 2, sets differ                       -> clarify        s1_differ (s1_reply lists every series' value when
                                                 the series are clear, s1_list; else it names the groups, not the values)"""
    if not values:
        return ("abstain" if insufficient and not dropped else "clarify"), "s1_none"
    if len(values) == 1:
        return "clarify", "s1_one"
    sets = list(values.values())
    if any(not x for x in sets):
        return "clarify", "s1_uncomparable"
    return ("answer", "s1_same") if all(x == sets[0] for x in sets[1:]) else ("clarify", "s1_differ")


def s1_printed(question: str, quote: str, passage_text: str = "") -> frozenset[str]:
    """What the manual prints for one passed claim (S1 same-value fix, 2026-12-16): the passage's table rows that hold
    the quote (matched as check() matches it) and print the question's key, each cut to that key (series_check._view:
    the 01-02 part of an '01-02<br>01-18' row), s1_tokens of them. Never the quote's own cells (PM round 3): a fragment
    ("100", or a cut-off '| 06-01 | Stop time |') would compare only what the model copied. No such row: the empty
    set, so decide() finds the series uncomparable. A question without a key: s1_tokens of the quote, as before.
    Not the claim's sentence: 'parameter 02-10 sets …' carries the id, not what the series prints for it."""
    import lookup_v3
    import mvp_index
    keys = asked.keys(question)
    if not keys:
        return s1_tokens(quote)

    def cut(line: str) -> frozenset[str] | None:
        cells = lookup_v3.cells(f"| {line.strip().strip('|').strip()} |")
        key = next((k for k in keys if cells and any(k in series_check._parts(c) for c in cells)), None)
        return None if key is None else s1_tokens(" | ".join(series_check._view(key, {"row": cells})[1]))

    q = mvp_index.ws(retrieve.opened(quote).replace("\\n", " "))  # as check() reads the quote
    rows = [x for ln in retrieve.with_printed(passage_text).split("\n")
            if ln.count("|") >= 2 and q and mvp4.has(q, mvp_index.ws(ln)) and (x := cut(ln)) is not None]
    return frozenset().union(*rows)


def s1_values(question: str, claims: dict, passages: list[dict]) -> dict:
    """group -> the tokens its passed claims' quotes print (s1_printed); and every group with a passage printing a key
    of the question (lookup_v3.keys) but no passed claim -> an empty set, so decide() finds the groups uncomparable
    instead of leaving that series out (np-029: EV's row was retrieved, the model wrote no EV claim)."""
    import lookup_v3
    values = {g: frozenset().union(*(s1_printed(question, cl["quote"], passages[cl["passage"] - 1].get("text") or "")
                                    for cl in cls)) for g, cls in claims.items()}
    keys = set(asked.keys(question)) if values else set()  # no passed claim at all: s1_none as before
    for p in passages:
        g = s1_group(scope.passage_scope(p))
        if g not in values and keys & set(lookup_v3.keys(p.get("text") or "")):
            values[g] = frozenset()
    return values


def high_risk(question: str, raw: str | None, claims: list[dict], passages: list[dict]) -> bool:
    """The release's hand-off (hr.apply, DEXRAG_HR=1) would take these claims: they quote a high-risk table."""
    if not hr_on():
        return False
    import hr
    probe = {"status": "answer", "trace": {"chunk_ids": [p.get("chunk_id") for p in passages], "llm_raw": raw},
             "claims": [{"text": c["text"], "quote": c["quote"], "doc_id": c["cite"][0], "pages": list(c["cite"][1:])} for c in claims]}
    return hr.apply(probe, mvp4.lang(question), question) is not probe


def hr_on() -> bool:
    return os.environ.get("DEXRAG_HR") == "1"


@functools.cache
def _name_families() -> dict[str, frozenset[str]]:
    """Product alias or shared-manual series name (casefolded) -> its families."""
    reg = json.loads(retrieve.REGISTRY.read_text("utf-8"))["products"]
    out = {a.casefold(): frozenset({f}) for f, spec in reg.items() if f not in scope.PROTOCOL_FAMILIES for a in spec["aliases"]}
    return out | {n.casefold(): frozenset(fams) for n, fams in reg[scope.SHARED].get("product_chapters", {}).items()
                  if n.casefold() not in out}


CONDITION_RX = re.compile(r"[當若]|如果|時(?!間|序|脈)|情況|模式|條件|版本|型號|\b(?:when|if|with|without|in \w+ mode|(?:no-?)?echo)\b", re.I)


def _condition(text: str) -> str | None:
    """The clauses of the sentence that state a condition, without their numbers; None when there is none. Naming the series ('For the DEV series',
    '在 DEV 系列中', '當使用 DEV 系列時') is none."""
    name = _names_rx().pattern
    text = re.sub(r"(?:\b(?:for|in|on|with|if|when)\s+(?:using\s+)?(?:the\s+|an?\s+)?|[當若在]?(?:如果)?(?:使用|型號為|型號是)?\s*)"
                  rf"{name}(?:\s*(?:series|系列))?(?:\s*[(（][A-Z]\d+[)）])?\s*[時中]?", " ", text, flags=re.I)
    stated = "|".join(x for x in re.split(r"[，,；;。]", text) if CONDITION_RX.search(x))
    return re.sub(r"(?<![0-9A-Za-z-])[-+±]?\d+(?:[.,]\d+)*|\s+", "", stated) or None


# One manual prints a command or a function code once per protocol (host run 2026-12-21: JG is 10 in the Multi-drive
# chapter and 1 in the Multi-drive Lite one): the two are no conflict, and every line says which it is.
# 'MD Lite' and 'Lite' alone are Multi-drive Lite: the manuals use the word for nothing else.
VARIANT_RX = re.compile(r"(?:multi-?\s?drive|(?<![a-z])md(?=[\s-]*lite))(?:[\s\-(（]*(?:的\s*)?(lite(?![a-z])|2\.0))?"
                        r"|(?<![a-z])(lite)(?![a-z])", re.I)


def _variants(text: str) -> set[str]:
    """Which of 'Multi-drive', 'Multi-drive Lite' and 'Multi-drive 2.0' the text names."""
    return {f"Multi-drive {(m[1] or m[2] or '').capitalize()}".strip() for m in VARIANT_RX.finditer(text)}


def _variant(text: str) -> str:
    """The one the text names; '' when it names none or several."""
    kinds = _variants(text)
    return kinds.pop() if len(kinds) == 1 else ""


@functools.cache
def _section_variants() -> dict[str, tuple[str, str]]:
    """Section (a chunk id without its :cNNN) -> (the protocol its headings name, the one it is about): the same, or
    Lite when they say only Multi-drive and the text names Lite (the shared manual's 15.2 is headed like 15.1; its note
    says Lite)."""
    heads, texts = {}, {}
    for c in retrieve.load_chunks():
        key = c["chunk_id"].rsplit(":", 1)[0]
        heads[key] = " / ".join(c.get("section_path") or [])
        texts[key] = texts.get(key, "") + "\n" + c["text"]
    return {k: (v, "Multi-drive Lite" if v == "Multi-drive" and re.search(r"multi-?\s?drive\s*-?\s*lite", texts[k], re.I) else v)
            for k, v in ((k, _variant(h)) for k, h in heads.items())}


def _chapter(passage: dict) -> tuple[str, str]:
    return _section_variants().get(str(passage.get("chunk_id")).split("+")[0].rsplit(":", 1)[0], ("", ""))


def _other_protocol(cl: dict, passage: dict) -> bool:
    """The sentence quotes a chapter about one protocol and names another one, or several."""
    said, about = _variants(cl["text"]), _chapter(passage)
    return bool(about[1]) and (len(said) > 1 or not said <= set(about))


def _source_name(g: frozenset, passage: dict, lg: str) -> str:
    """A series' display name, or the shared protocol manual with the manual's own name."""
    if g:
        return s1_group_name(g, lg)
    zh, en = PROTOCOL[(retrieve.doc_products().get(passage.get("doc_id")) or "").casefold()]
    return f"shared protocol manual ({en})" if lg == "en" else f"共用協定手冊（{zh}）"


@functools.cache
def _row_marks() -> dict[tuple[frozenset, str], bool]:
    """(series, key) -> every table row of all its manuals that prints the key is marked reserved: a cell of that word,
    or '(保留參數)' in one; the editors' notes in the text do not count. Built once."""
    import hr
    import lookup_v3
    out = {}
    for c in retrieve.load_chunks():
        g = s1_group(scope.passage_scope(c))
        for ln in c["text"].split("\n") if g else ():
            if ln.count("|") >= 2:
                mark = bool(re.search(r"\|\s*(?:保留|reserved)\s*(?=\|)|[(（]\s*(?:保留(?:參數)?|reserved)\s*[)）]", hr.MARK.sub("", ln), re.I))
                for k in lookup_v3.keys(ln):
                    out[g, k] = out.get((g, k), True) and mark
    return out


def _conflict(own: list[tuple[dict, str]]) -> bool:
    """One source gives two values for one protocol without a condition of its own each."""
    kinds = {v for _, v in own}
    for v in {None} if len(kinds) > 1 and "" in kinds else kinds:  # a sentence of no known protocol: compared with all
        same = [cl["text"] for cl, w in own if v is None or w == v]
        printed, stated = {s1_tokens(t) for t in same}, {_condition(t) for t in same}
        if len(printed) > 1 and (None in stated or len(stated) < len(printed)):
            return True
    return False


def s1_list(question: str, raw: str | None, per: dict, values: dict, passages: list[dict], dropped: list) -> dict | None:
    """Operator 2026-12-21 (「可能相關搜尋到的答案有兩個 可以兩個都描輸出來」): every checked sentence with its series and page,
    one line each, instead of the ask-back; the shared protocol manual's on lines of its own. Left out: a sentence that
    names another series than its page's, and the shared manual when it gives no value, contradicts itself or is a
    high-risk table. The series whose rows mark the number as reserved are named in one sentence. A series whose manual
    prints the number but has no checked sentence is named as not confirmed. None = the ask-back stands: fewer than two sources, a series that
    contradicts itself (_conflict), or a high-risk table quoted for a series."""
    lg, lines, sources = mvp4.lang(question), [], set()
    keys = asked.keys(question)
    reserved = [g for g in dict.fromkeys(s1_group(scope.passage_scope(p)) for p in passages)
                if g and keys and all(_row_marks().get((g, k)) for k in keys)]
    for g, claims in sorted(per.items(), key=lambda x: not x[0]):  # the shared manual last
        fams, own = frozenset(x for x in g if not x.startswith("series:")), []
        for cl in claims:
            passage = passages[cl["passage"] - 1]
            named = [f for m in _names_rx().finditer(cl["text"]) if (f := _name_families().get(m[0].casefold()))]
            if g and not all(f & fams for f in named):
                continue
            if not s1_tokens(cl["text"]) - s1_tokens(question) and (not g or g in reserved):
                continue  # no value: the shared manual has nothing to add, the series' own row says reserved
            own.append((cl, _chapter(passage)[1] or _variant(cl["text"])))
        if _conflict(own) or own and high_risk(question, raw, [cl for cl, _ in own], passages):
            if g:
                return None
            continue
        for cl, kind in own:
            sources.add(g)
            passage = passages[cl["passage"] - 1]
            label = kind if kind != _variant(cl["text"]) and VARIANT_RX.search(question + cl["text"]) else ""
            label = label and (f" ({label})" if lg == "en" else f"（{label}）")
            name = "" if g and not label and _names_rx().search(cl["text"]) else _source_name(g, passage, lg)
            lines.append({**cl, "text": f"{name}{label}{': ' if lg == 'en' else '：'}{cl['text']}" if name else cl["text"]})
    reserved = [g for g in reserved if g not in sources]
    if not lines or len(sources) + len(reserved) < 2:
        return None
    silent = [s1_group_name(g, lg) for g, v in values.items() if g and not v and g not in per and g not in reserved]
    reply = [("No model was named; this is what each series' manual prints, so match it to your model. "
              "Series not listed were not confirmed this time." if lg == "en" else
              "您未寫明型號；以下依系列列出，請依您的型號對照。未列出的系列本次未確認。"), mvp4.render(lg, lines)]
    if reserved:
        names = [s1_group_name(g, lg) for g in reserved]
        reply.append(f"The {', '.join(names)} manuals mark it as reserved." if lg == "en" else f"{'、'.join(names)} 的手冊標為保留。")
    if silent:
        reply.append(f"The {', '.join(silent)} manuals print this number too, but it could not be confirmed this time." if lg == "en" else
                     f"{'、'.join(silent)} 的手冊也有此編號，內容本次未能確認。")
    listed = [s1_group_name(g, lg) for g in per if g and g in sources]
    return {"status": "answer", "reply": "\n".join(reply), "claims": lines, "dropped": dropped,
            "state": {"pending": question, "candidates": listed + silent, "inferred": True}}


def s1_reply(question: str, raw: str | None, ans: dict, passages: list[dict], groups: list[frozenset]) -> tuple[dict, str, dict]:
    """(the reply, its trace gate, the per-group detail for the trace) from mvp4.answer's result on this path."""
    lg = mvp4.lang(question)
    try:
        insufficient = json.loads(raw).get("status") == "insufficient"
    except (TypeError, ValueError, AttributeError):
        insufficient = False
    wrong = [cl for cl in ans.get("claims") or [] if _other_protocol(cl, passages[cl["passage"] - 1])]
    if wrong:  # before the groups are compared: the same value under the wrong protocol's name is wrong too
        kept = [cl for cl in ans["claims"] if cl not in wrong]
        kind = "concise" if len(kept) == 1 else "detailed"
        ans = {**ans, "claims": kept, "reply": mvp4.render(lg, kept, kind), "layout": kind,
               "dropped": [*(ans.get("dropped") or []), *(cl | {"reason": "another protocol than its chapter's"} for cl in wrong)]}
    per: dict[frozenset, list[dict]] = {}
    for cl in ans.get("claims") or []:
        per.setdefault(s1_group(scope.passage_scope(passages[cl["passage"] - 1])), []).append(cl)
    values = s1_values(question, per, passages)
    status, gate = decide(values, insufficient, bool(ans.get("dropped")))
    detail = {"groups": {s1_group_name(g, "zh"): sorted(v) for g, v in values.items()},
              "searched_groups": [s1_group_name(g, "zh") for g in groups]}
    if status == "abstain":
        return ans, gate, detail
    if both := gate in ("s1_differ", "s1_uncomparable") and s1_list(question, raw, per, values, passages, ans.get("dropped") or []):
        return both, gate, detail
    if status == "clarify" and gate != "s1_differ":
        return mvp4.answer({"id": "live", "question": question}, None, None), gate, detail
    names = [s1_group_name(g, lg) for g in per]
    if status == "clarify":
        reply = (f"This item has different values in the manuals of different series ({', '.join(names)}). "
                 "Please tell me your model." if lg == "en" else
                 f"此項在不同系列的手冊中數值不同（{'、'.join(names)}），請告知您的型號。")
        return ({"status": "clarify", "reply": reply, "claims": [], "dropped": ans.get("dropped") or [],
                 "state": {"pending": question, "candidates": names}}, gate, detail)
    pages = {g: sorted({cl["cite"][1] for cl in cls}) for g, cls in per.items()}
    listed = [f"{s1_group_name(g, lg)}（p.{', '.join(map(str, pages[g]))}）" if lg != "en" else
              f"{s1_group_name(g, lg)} (p. {', '.join(map(str, pages[g]))})" for g in per]
    head = (f"No model was named; these are the series whose manuals list this item with the same value: "
            f"{', '.join(listed)}. The manuals of the other series were not confirmed for this item this time; "
            "tell me if your model is not listed." if lg == "en" else
            f"您未寫明型號；以下為手冊有列此項且數值相同的系列：{'、'.join(listed)}。"
            "其他系列的手冊本次未確認此項，若您的型號不在上列請告知。")
    others = list(dict.fromkeys(s1_group_name(s1_group(g), lg) for g in groups if s1_group(g) not in per))
    return ({**ans, "reply": head + "\n" + ans["reply"], "state": {"pending": question, "candidates": others}},
            gate, detail)
