#!/usr/bin/env python3
"""Flow-1: the single entry (MILESTONES ## Flow-1, step 2).

The fact route runs first. One controller call then reads the question, the fact reply and its verified claims and
picks at most one further step from a closed list (the release, DEXRAG_HR=1, runs none: lookup_only). The default is
the chosen version (Fable 11-11, item 16 (c)):
controller v2 (PROMPT_V2 + the alarm_lookup rule) with item 13's non-answer rule; v1 (PROMPT, candidate B as step 1
measured it) stays callable as the reference (`reference=True`). Anything that goes wrong in the controller keeps the
fact route's reply: the approved path is the fallback, never the further step.
"""
from __future__ import annotations

import os

if os.getenv("DEXRAG_HR") == "1":
    import hr
    hr.load()

import time
import re
from pathlib import Path

import asked
import desk
import mvp4
import reason

CHOICES = ("finish", "selection", "sizing", "diagnosis", "ask_product", "handoff", "business")
# The route of reason.ask_live each choice runs. sizing and diagnosis are both its reasoning route (it calculates when
# sizing_inputs finds a mass and an arm).
FURTHER = {"selection": "selection", "sizing": "reasoning", "diagnosis": "reasoning"}
PROMPT = Path(__file__).resolve().parent / "llm1_prompts" / "flow" / "controller.txt"  # v1: the reference, as step 1 measured it
# v2, the chosen version (item 16, tuned on dev): selection and sizing need no product; with it goes alarm_lookup.
PROMPT_V2 = PROMPT.with_name("controller_v2.txt")
SCHEMA = {"type": "object", "additionalProperties": False,
          "properties": {"reason": {"type": "string"}, "next": {"type": "string", "enum": list(CHOICES)}},
          "required": ["reason", "next"]}
# DEXRAG_DETAIL=1 (docs/briefs/2026-12-24/ask-detail-spec.md): a question that names one product and nothing to look up is asked
# for one detail. needs_detail picks the questions, `missing` of the same controller call says what is missing, desk.py asks.
PROMPT_DETAIL = PROMPT.with_name("controller_detail.txt")
SCHEMA_DETAIL = {**SCHEMA, "properties": {**SCHEMA["properties"], "missing": {"type": "string", "enum": ["none", "trouble", "item"]}},
                 "required": ["reason", "next", "missing"]}
_HOW = re.compile(r"怎麼|如何|[?？]|\bhow (?:do|can|should|to)\b|\b(?:can|should|do|does)\b", re.I)
_CODE = re.compile(r"(?<![A-Za-z])[A-Z][A-Z0-9_+-]+(?![a-z])")
# business holds only for a question that writes one of these (demo 2026-12-21: 'OMS1 整顆多重' was called business)
_SPEC = r"torque|current|voltage|power|weigh\w*|weight|mass|speed|inertia|resistance|load|heat|force|time|memory|space|clearance|gap"
SALES_WORD = re.compile(
    reason.BUSINESS.pattern + r"|價錢|售價|費用|詢價|折扣|優惠|購買|採購|訂購|下單|訂單|買|賣|經銷|代理商|庫存|現貨|缺貨|出貨|到貨|有貨|退貨|運費|發票|保修|過保"
    r"|价格|价位|单价|报价|多少钱|价钱|售价|费用|询价|优惠|购买|采购|订购|下单|订单|买|卖|经销|库存|现货|缺货|出货|到货|有货|交货|退货|运费|发票|过保|免费|样品"
    r"|[一每這这那][顆颗台臺個个組组支套](?:要|是)?多少\s*(?:[元塊块啊呢]|[^\w\s]|$)|[訂订]\s*(?:\d+|[一二兩两三四五六七八九十幾几]+)\s*[顆颗台臺個个組组支套]"
    r"|\bcosts?\b|\bquotation|\bdiscount|\b(?:buy|buying|purchas\w*)\b|\bsell(?:s|ing)?\b|\bplace an order\b|\bto order\b|\bstock\b|\bdelivery\b"
    r"|\bshipping\b|\binvoice|\brefund|\bMOQ\b|\bdistributor|\bhow much (?:is|are|for)\b(?![^?]*\b(?:" + _SPEC + r")\b)", re.I)
# handoff chosen while the fact route answered: appended to the answer, as business appends the sales line
HANDOFF_LINE = {"zh": "這部分需要工程部確認，建議轉給工程部。", "en": "This part needs confirmation from our engineering team."}


def messages(question: str, fact: dict, prompt: Path = PROMPT, chat: str | None = None) -> list[dict]:
    """The controller's single request: the question, or the chat the answer was written from (DEXRAG_CHATWRITE), the fact reply (without
    mvp4.CAPPED, for the customer only) and its claims."""
    reply = fact.get("reply") or ""
    for line in mvp4.CAPPED.values():
        reply = reply.replace("\n" + line, "")
    claims = "\n".join(
        f"{i}. {c.get('text', '')} [{c.get('title') or c.get('doc_id') or ''} p.{'-'.join(map(str, c.get('pages') or []))}]"
        for i, c in enumerate(fact.get("claims") or [], 1)) or "(none)"
    user = ((f"Question: {asked.plain(question)}{mvp4.likely(question)}" if chat is None else chat) + f"\nFact route status: {fact.get('status')}\n"
            f"Fact route reply:\n{reply[:1500]}\nVerified claims:\n{claims}")
    return [{"role": "system", "content": prompt.read_text("utf-8")}, {"role": "user", "content": user}]


def needs_detail(question: str, fact: dict) -> bool:
    """The fact route found nothing for the one product the question names, and the question writes no number, code, value
    or other thing to look up."""
    trace, text = fact.get("trace") or {}, asked.reading(asked.plain(question))
    if (os.environ.get("DEXRAG_DETAIL") != "1" or fact.get("status") != "abstain" or trace.get("gate") or trace.get("dropped")
            or len(set(trace.get("route") or []) - set(desk.PROTOCOLS)) != 1 or not asked._models().search(text)):
        return False
    rest = asked._models().sub(" ", text)
    return not (asked.keys(question) or re.search(r"\d", rest) or _CODE.search(rest) and re.search(r"[a-z\u3400-\u9fff]", rest)
                or desk.VALUE.search(rest) or desk.ASKS.search(_HOW.sub(" ", rest)) or SALES_WORD.search(rest) or desk.danger(question))


def blinks(fact: dict) -> bool:
    """The fault graph has blink counts for the product of the fact reply."""
    try:
        import graph1
        return any(e["src"].get("product") in fact["trace"]["route"] and "blink" in (e["src"]["kind"], e["dst"]["kind"]) for e in graph1.load())
    except Exception:  # noqa: BLE001 — not readable: the blinks are not asked for
        return False


def parse(raw: str) -> dict:
    """An unreadable or out-of-list reply keeps the fact reply (finish) and says so."""
    o = reason.parse(raw)
    if o.get("next") not in CHOICES:
        return {"next": "finish", "reason": "parse_failed", "raw": raw}
    return {"next": o["next"], "reason": str(o.get("reason", ""))} | ({"missing": o["missing"]} if o.get("missing") in ("trouble", "item") else {})


def fixed(choice: str, question: str, fact: dict) -> dict:
    """business / ask_product / handoff run no engine step: the fact route's own wordings and reason.routing_reply.
    A non-answer the fact route already gave is kept. A fact answer is never replaced (item 13, Fable 11-11): business
    adds the sales line as ask_live does, handoff adds HANDOFF_LINE, ask_product keeps it as it is."""
    if choice == "business":
        line = reason.routing_reply(question)
        if fact.get("status") == "answer":
            return {**fact, "reply": fact["reply"] + "\n" + line}
        return {"status": "answer", "route": "business", "reply": line, "claims": []}
    if fact.get("status") == "answer":
        return fact if choice == "ask_product" else {**fact, "reply": fact["reply"] + "\n" + HANDOFF_LINE[mvp4.lang(question)]}
    if choice == "ask_product" and fact.get("status") == "abstain" and mvp4.s1_on():
        return fact  # S1 F1 (spec_s1_gate.md; DEXRAG_S1=0 turns it off): the fact route abstained; asking for a model adds no data
    status, wording = ("clarify", mvp4.CLARIFY) if choice == "ask_product" else ("abstain", mvp4.ABSTAIN)
    return fact if fact.get("status") == status else {"status": status, "reply": wording[mvp4.lang(question)], "claims": []}


def lookup_only(question: str, fact: dict, ctl: dict) -> tuple[dict, dict]:
    """The release (DEXRAG_HR=1) looks up only (PLAN 9.20, PM 2026-12-20): a choice that would infer, calculate or select
    runs no further step. The fact route's ask-back stands; its answer gets HANDOFF_LINE and, like its abstain, goes to a
    person. Returns (the reply, the choice carried out); the reason still names what the controller chose."""
    done = "ask_product" if fact.get("status") == "clarify" else "handoff"
    return dict(fixed(done, question, fact)), {**ctl, "next": done, "reason": f"{ctl['reason']} | {ctl['next']} not run: lookup only"}


def control(engine, question: str, fact: dict, prompt: Path = PROMPT, detail: bool = False, chat=None) -> dict:
    """{"next", "reason"}: temperature 0, thinking off, as the measurement ran it. A failed call is finish. detail: the
    request also asks what is missing (PROMPT_DETAIL); "missing" is there when something is."""
    import llm1_host
    template = llm1_host.MODELS.get(engine.model_name, {}).get("template", {"enable_thinking": False})
    try:
        def request(text=None):
            system, user = messages(question, fact, prompt, text)
            return [system | {"content": system["content"] + "\n" + PROMPT_DETAIL.read_text("utf-8")} if detail else system, user]
        return parse(reason.endpoint_llm(chat.put_in(request, 0, reading=False)[0] if chat else request(), SCHEMA_DETAIL if detail else SCHEMA,
                                         engine.llm_url, engine.llm_model, template))
    except Exception as exc:  # noqa: BLE001 — endpoint down, timeout, a body cut short, a reply that is no completion:
        # whatever it is, the fact reply stands (review 2026-11-11: http.client errors and TypeError are not OSError)
        return {"next": "finish", "reason": "controller_failed", "error": type(exc).__name__}


def alarm_lookup(engine, question: str, fact: dict) -> bool:
    """The fact route gave no answer, a product is named, and the question carries an alarm or blink number the fault
    graph has a row for: the graph step can look it up (step 1: g5d-017, the only question of the 279 it fires on)."""
    if fact.get("status") == "answer":
        return False
    try:
        import graph1
        named = reason.named_products(question, engine)
        return bool(named) and any(key.split(":", 1)[0] in ("alarm", "blink") for key in graph1.link(question, named))
    except Exception:  # noqa: BLE001 — a rule that cannot be evaluated does not fire; the controller's choice stands
        return False


def choose(engine, question: str, fact: dict, reference: bool = False, chat=None) -> dict:
    """The controller's choice for this fact reply: {"next", "reason", ...}. v2 with the alarm_lookup rule; reference:
    v1, the prompt step 1 measured, without the rule."""
    ctl = control(engine, question, fact, PROMPT) if reference else control(engine, question, fact, PROMPT_V2, needs_detail(_asked(question, chat), fact), chat)
    if not reference and ctl["next"] == "finish" and alarm_lookup(engine, question, fact):
        ctl = {"next": "diagnosis", "reason": ctl["reason"] + " | rule: alarm number with a graph row, fact route gave no answer"}
    return ctl


def _asked(question: str, chat) -> str:
    """What the rules on the wording of a question read: with a chat the latest message as typed too, for a word the question has lost."""
    return f"{chat.latest}\n{question}" if chat else question


def ask(engine, question: str, reference: bool = False, fact: dict | None = None, ctl: dict | None = None, chat=None) -> dict:
    """The single entry: the chosen version (v2), or v1 with reference=True; item 13's rule holds for both. fact / ctl:
    a fact reply and a choice the caller already has (the step 2 measurement and its replay); either one absent is
    computed as the service does. chat: DemoEngine.ask."""
    t0 = time.perf_counter()
    if fact is None:
        fact = engine._ask_fact(question, **({"chat": chat} if chat else {}))
    shown = fact
    if os.getenv("DEXRAG_HR") == "1":
        import hr
        shown = hr.apply(fact, hr.mvp4.lang(question), _asked(question, chat))
        if shown is not fact and shown["status"] != "answer":
            return shown
    if getattr(engine, "replay", None) is not None:  # a replay engine has stored fact replies and no model to ask
        return shown
    c0 = time.perf_counter()
    if ctl is None:
        ctl = choose(engine, question, fact, reference, chat)
    controller_s = time.perf_counter() - c0
    detail = ctl.get("missing") if ctl["next"] in ("finish", "diagnosis", "ask_product") else None
    if ctl["next"] == "business" and not SALES_WORD.search(_asked(question, chat)):
        ctl = {**ctl, "next": "finish", "reason": f"{ctl['reason']} | business not taken: no sales word in the question"}
    choice = ctl["next"]
    if choice in FURTHER and os.getenv("DEXRAG_HR") == "1":
        reply, ctl = lookup_only(question, fact, ctl)
    elif choice in FURTHER:
        try:
            further = reason.ask_live(engine, question, graph2_enabled=True, forced=(FURTHER[choice], False))
        except Exception as exc:  # noqa: BLE001 — its LLM calls can time out or fail: the fact route's reply stands
            further, ctl = None, {**ctl, "reason": ctl["reason"] + f" | further step failed ({type(exc).__name__}); fact reply kept"}
        if further is None:
            reply = dict(fact)
        elif further.get("status") != "answer" and (fact.get("status") == "answer" or
                                                    fact.get("status") == "clarify" and not further.get("final")):
            # item 13: a further step that found nothing changes nothing when the fact route answered (item 10: the
            # customer never loses verified facts) or asked back (Fable 11-11: the ask-back, with the fact route's state,
            # is the more useful message); after a fact abstain the further step's reply stands (it may say what is missing)
            reply, ctl = dict(fact), {**ctl, "reason": ctl["reason"] + " | further step gave no answer; fact reply kept"}
        # PM 2026-11-24 (Select-2 review; 「不講錯」 first): a selection hand-off marked final (a condition the spec table
        # cannot check) replaces the fact route's ask-back. PM 2026-11-24 (Select-3 review, operator: fact lookup first):
        # it never replaces a fact answer; a fact answer is kept whenever the further step gives none.
        else:
            reply = {**further, "fact": {k: fact.get(k) for k in ("status", "reply", "claims")}}  # item 9
    elif choice == "finish":
        reply = dict(fact)
    else:
        reply = dict(fixed(choice, question, fact))
    reply.setdefault("model", fact.get("model"))
    reply["flow"] = {"next": ctl["next"], "reason": ctl["reason"]}
    if detail and reply.get("status") == "abstain":
        reply["trace"] = {**(reply.get("trace") or {}), "detail": {"kind": detail, "blink": blinks(fact)}}
    # the last step's own timings, plus the two steps before it; total_s is the whole request
    reply["timings"] = {**reply.get("timings", {}), "fact_s": fact.get("timings", {}).get("total_s"),
                        "controller_s": round(controller_s, 4), "total_s": round(time.perf_counter() - t0, 4)}
    if os.getenv("DEXRAG_HR") == "1":  # the reply as it goes out; the fact reply was checked above; DEXRAG_HRANSWER: its tables go last
        return hr.apply(reply, hr.mvp4.lang(question), _asked(question, chat))
    return reply
