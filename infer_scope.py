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

import os

import reason
import retrieve

PROTOCOL = {"canopen": ("CANopen", "CANopen"), "cia402": ("CiA 402", "CiA 402"), "omx": ("MIT 模式（OMX）", "MIT mode (OMX)")}
MERGED = ("canopen", "cia402")  # Batch-1 a3: one protocol scope
LABEL = {**PROTOCOL, "+".join(MERGED): ("CANopen／CiA 402", "CANopen / CiA 402")}


def infer(engine, question: str) -> dict:
    """{'scope': family (or 'canopen+cia402') or None, 'families': the scope's families,
    'gate': product | protocol | multi_product | weak_evidence | product_off, 'passages': the scope's}."""
    mapping = retrieve.doc_products()
    _route, _ids, passages = engine.retrieve_chunks_for_products(question, sorted(set(mapping.values())))
    top = [(mapping.get(p.get("doc_id")) or "").casefold() for p in passages[:5]]
    products = reason._products_from_passages(passages)  # families other than the protocol manuals, >= 2 of the top 5
    protocols = sorted({f for f in top if f in PROTOCOL and top.count(f) >= 2})
    present = {f for f in top if f in PROTOCOL}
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
