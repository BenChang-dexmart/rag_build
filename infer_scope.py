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
    return hr.apply(probe, mvp4.lang(question)) is not probe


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
# chapter and 1 in the Multi-drive Lite one): the two are no conflict. The chapter's own heading says which it is.
VARIANT_RX = re.compile(r"multi-?\s?drive(?:\s*-?\s*(lite|2\.0))?", re.I)


def _variant(text: str) -> str:
    """'Multi-drive', 'Multi-drive Lite' or 'Multi-drive 2.0' when the text names exactly one of them, else ''."""
    kinds = {(m[1] or "").casefold() for m in VARIANT_RX.finditer(text)}
    return f"Multi-drive {next(iter(kinds)).capitalize()}".strip() if len(kinds) == 1 else ""


def _claim_variant(cl: dict, passage: dict) -> tuple[str, str]:
    """(the protocol the claim is about, the name to print before it when its sentence leaves out Lite or 2.0)."""
    said = _variant(cl["text"])
    head = _variant(" / ".join([*(passage.get("section_path") or []), passage.get("section_title") or ""]))
    return (head, head) if head not in ("", "Multi-drive", said) else (said or head, "")


def _without_series(text: str, fams: frozenset) -> str | None:
    """The sentence without the series it opens with ('在 DEV 系列中，', 'For the DEV series, '); None when it names a
    product anywhere else, so that it cannot be said of another series."""
    name = _names_rx().pattern
    rest = re.sub(rf"^\s*(?:在|對於|(?:for|in|on)\s+)?\s*(?:the\s+)?{name}(?:\s*(?:系列|series))?(?:\s*[(（][A-Z]\d+[)）])?\s*(?:中的|中|的)?(?:\s*drives?(?=\s*,)|驅動器中(?=[，,]))?\s*[，,：:]?\s*",
                  "", text, count=1, flags=re.I)
    return None if not rest or _names_rx().search(rest) else rest[0].upper() + rest[1:]


def _reserved(question: str, passages: list[dict]) -> bool:
    """Every table row of the passages that prints a key of the question says reserved."""
    import lookup_v3
    keys = set(asked.keys(question))
    rows = [ln for p in passages for ln in (p.get("text") or "").split("\n") if ln.count("|") >= 2 and keys & set(lookup_v3.keys(ln))]
    return bool(rows) and all(re.search(r"保留|reserved", ln, re.I) for ln in rows)


def s1_list(question: str, raw: str | None, per: dict, values: dict, passages: list[dict], dropped: list, whole: bool = False) -> dict | None:
    """Operator 2026-12-21 (「可能相關搜尋到的答案有兩個 可以兩個都描輸出來」): every series' checked sentence with its name and
    page, instead of the ask-back. Series that say the same (the same sentence but for the series) are one line naming
    them all, their pages under it; a general chapter of the shared manual whose values that line holds is named there
    too, else it is left out (it is no series). A series whose manual prints the number asked for but has no checked
    sentence is named as not confirmed, unless the manual prints it as reserved. None = the ask-back stands: fewer than
    two sources, one series has two values for one protocol without a condition of its own each, or a high-risk table
    is quoted. whole: also None when a claim would be left out."""
    lg = mvp4.lang(question)
    lines, general, left_out = [], [], False
    for g, claims in per.items():
        fams = frozenset(x for x in g if not x.startswith("series:"))
        if not fams:
            general += claims
            continue
        own = []
        for cl in claims:
            named = [f for m in _names_rx().finditer(cl["text"]) if (f := _name_families().get(m[0].casefold()))]
            if all(f & fams for f in named):
                v, label = _claim_variant(cl, passages[cl["passage"] - 1])
                own.append((cl, bool(named), v, label if VARIANT_RX.search(question + cl["text"]) else ""))
            else:
                left_out = True
        kinds = {v for _, _, v, _ in own}
        if len(kinds) > 1 and "" in kinds:
            kinds = {None}  # a sentence that does not say which protocol: compared with all of them
        for v in kinds:
            same = [cl["text"] for cl, _, w, _ in own if v is None or w == v]
            printed, stated = {s1_tokens(t) for t in same}, {_condition(t) for t in same}
            if len(printed) > 1 and (None in stated or len(stated) < len(printed)):
                return None
        for cl, named, v, label in own:
            rest = None if mvp4.claim_notices(lg, cl) else _without_series(cl["text"], fams)
            key = (v, re.sub(r"\s+", "", rest).casefold()) if rest else None
            line = next((x for x in lines if key and x["key"] == key and g not in x["groups"]), None)
            if line:
                line["groups"].append(g)
                line["claims"].append(cl)
            else:
                lines.append({"key": key, "groups": [g], "claims": [cl], "rest": rest, "named": named, "variant": v, "label": label, "shared": []})
    asked_for = s1_tokens(question)
    for cl in general:
        v, got = _claim_variant(cl, passages[cl["passage"] - 1])[0], s1_tokens(cl["text"]) - asked_for
        line = next((x for x in lines if got and x["variant"] == v and got <= s1_tokens(x["claims"][0]["text"])), None)
        if line and not high_risk(question, raw, [cl], passages):
            line["shared"].append(cl)
        else:
            left_out = True
    groups = list(dict.fromkeys(g for x in lines for g in x["groups"]))
    if not groups or len(groups) + any(x["shared"] for x in lines) < 2 or whole and left_out:
        return None
    if high_risk(question, raw, [cl for x in lines for cl in x["claims"]], passages):
        return None
    en, claims, pages = lg == "en", [], []
    for n, x in enumerate(lines, 1):
        cl, label = x["claims"][0], (f" ({x['label']})" if en else f"（{x['label']}）") if x["label"] else ""
        if len(x["groups"]) > 1:
            names = [s1_group_name(g, lg) for g in x["groups"]]
            text = f"{', '.join(names)} series{label}: {x['rest']}" if en else f"{'、'.join(names)} 系列{label}：{x['rest']}"
        elif x["named"]:
            text = (f"{x['label']}{': ' if en else '：'}" if label else "") + cl["text"]
        else:
            text = s1_group_name(x["groups"][0], lg) + label + (": " if en else "：") + cl["text"]
        claims.append({**cl, "text": text})
        if len(x["claims"]) + len(x["shared"]) > 1:
            at = [f"{s1_group_name(g, lg)}（{mvp4.where(lg, *c['cite'])}）" for g, c in zip(x["groups"], x["claims"])]
            at += list(dict.fromkeys(f"{'shared manual' if en else '共用協定手冊'}（{mvp4.where(lg, *c['cite'])}）" for c in x["shared"]))
            item = (f"item {n}, " if en else f"第 {n} 項") if len(lines) > 1 else ""
            pages.append(f"Pages by series: {item}{'; '.join(at)}." if en else f"{item}各系列頁碼：{'；'.join(at)}。")
    silent = [g for g, v in values.items() if g and not v and g not in per
              and not _reserved(question, [p for p in passages if s1_group(scope.passage_scope(p)) == g])]
    head = ("No model was named; this is what each series' manual prints, so match it to your model. "
            "Series not listed were not confirmed this time." if en else
            "您未寫明型號；以下依系列列出，請依您的型號對照。未列出的系列本次未確認。")
    if silent:
        names = [s1_group_name(g, lg) for g in silent]
        pages.append(f"The {', '.join(names)} manuals print this number too, but it could not be confirmed this time." if en else
                     f"{'、'.join(names)} 的手冊也有此編號，內容本次未能確認。")
    return {"status": "answer", "reply": "\n".join([head, mvp4.render(lg, claims), *pages]), "claims": claims, "dropped": dropped,
            "state": {"pending": question, "candidates": [s1_group_name(g, lg) for g in groups + silent], "inferred": True}}


def s1_reply(question: str, raw: str | None, ans: dict, passages: list[dict], groups: list[frozenset]) -> tuple[dict, str, dict]:
    """(the reply, its trace gate, the per-group detail for the trace) from mvp4.answer's result on this path."""
    lg = mvp4.lang(question)
    try:
        insufficient = json.loads(raw).get("status") == "insufficient"
    except (TypeError, ValueError, AttributeError):
        insufficient = False
    per: dict[frozenset, list[dict]] = {}
    for cl in ans.get("claims") or []:
        per.setdefault(s1_group(scope.passage_scope(passages[cl["passage"] - 1])), []).append(cl)
    values = s1_values(question, per, passages)
    status, gate = decide(values, insufficient, bool(ans.get("dropped")))
    detail = {"groups": {s1_group_name(g, "zh"): sorted(v) for g, v in values.items()},
              "searched_groups": [s1_group_name(g, "zh") for g in groups]}
    if status == "abstain":
        return ans, gate, detail
    both = gate in ("s1_differ", "s1_uncomparable", "s1_same") and s1_list(
        question, raw, per, values, passages, ans.get("dropped") or [], whole=gate == "s1_same")
    if both and gate != "s1_same":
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
    body = both["reply"].split("\n", 1)[1] if both else ans["reply"]  # series that say the same are one line there
    return ({**ans, **({"claims": both["claims"]} if both else {}), "reply": head + "\n" + body, "state": {"pending": question, "candidates": others}},
            gate, detail)
