#!/usr/bin/env python3
"""Flow-1: the single entry (MILESTONES ## Flow-1, step 2).

The fact route runs first. One controller call then reads the question, the fact reply and its verified claims and
picks at most one further step from a closed list (the release, DEXRAG_HR=1, runs none: lookup_only). The default is
the chosen version (Fable 11-11, item 16 (c)):
controller v3 (PROMPT_V3: v2, tuned on dev, plus ask_condition; and the alarm_lookup rule) with item 13's non-answer
rule; v2 (PROMPT_V2) stays for the comparison of the two (eval/fixround/controller.py); v1 (PROMPT, candidate B as step 1
measured it) stays callable as the reference (`reference=True`). Anything that goes wrong in the controller keeps the
fact route's reply: the approved path is the fallback, never the further step.
"""
from __future__ import annotations

import os

if os.getenv("DEXRAG_HR") == "1":
    import hr
    hr.load()

import time
from pathlib import Path

import mvp4
import reason

CHOICES = ("finish", "selection", "sizing", "diagnosis", "ask_product", "handoff", "business")
# The route of reason.ask_live each choice runs. sizing and diagnosis are both its reasoning route (it calculates when
# sizing_inputs finds a mass and an arm).
FURTHER = {"selection": "selection", "sizing": "reasoning", "diagnosis": "reasoning"}
PROMPT = Path(__file__).resolve().parent / "llm1_prompts" / "flow" / "controller.txt"  # v1: the reference, as step 1 measured it
# v2 (item 16, tuned on dev): selection and sizing need no product; with it goes alarm_lookup.
PROMPT_V2 = PROMPT.with_name("controller_v2.txt")
# v3 (fix round after G5, item 甲): v2 with one more choice, for a fact answer that holds only for a model, interface,
# connector or mode the question does not name.
PROMPT_V3 = PROMPT.with_name("controller_v3.txt")
CHOICES_V3 = (*CHOICES, "ask_condition")


def schema_of(choices: tuple[str, ...]) -> dict:
    return {"type": "object", "additionalProperties": False,
            "properties": {"reason": {"type": "string"}, "next": {"type": "string", "enum": list(choices)}},
            "required": ["reason", "next"]}


SCHEMA, SCHEMA_V3 = schema_of(CHOICES), schema_of(CHOICES_V3)
# handoff chosen while the fact route answered: appended to the answer, as business appends the sales line
HANDOFF_LINE = {"zh": "這部分需要工程部確認，建議轉給工程部。", "en": "This part needs confirmation from our engineering team."}
# ask_condition: appended to the fact answer, which is not changed; no value, no model name
CONDITION_LINE = {"zh": "以上內容只適用於文中所寫的型號、介面、接頭或模式，請問您使用的是哪一種？",
                  "en": "The above applies only to the model, interface, connector or mode it names; which one are you using?"}


def messages(question: str, fact: dict, prompt: Path = PROMPT) -> list[dict]:
    """The controller's single request: the question, the fact reply and its claims."""
    claims = "\n".join(
        f"{i}. {c.get('text', '')} [{c.get('title') or c.get('doc_id') or ''} p.{'-'.join(map(str, c.get('pages') or []))}]"
        for i, c in enumerate(fact.get("claims") or [], 1)) or "(none)"
    user = (f"Question: {question}\nFact route status: {fact.get('status')}\n"
            f"Fact route reply:\n{(fact.get('reply') or '')[:1500]}\nVerified claims:\n{claims}")
    return [{"role": "system", "content": prompt.read_text("utf-8")}, {"role": "user", "content": user}]


def parse(raw: str, choices: tuple[str, ...] = CHOICES) -> dict:
    """An unreadable or out-of-list reply keeps the fact reply (finish) and says so."""
    o = reason.parse(raw)
    if o.get("next") not in choices:
        return {"next": "finish", "reason": "parse_failed", "raw": raw}
    return {"next": o["next"], "reason": str(o.get("reason", ""))}


def fixed(choice: str, question: str, fact: dict) -> dict:
    """business / ask_product / handoff run no engine step: the fact route's own wordings and reason.routing_reply.
    A non-answer the fact route already gave is kept. A fact answer is never replaced (item 13, Fable 11-11): business
    adds the sales line as ask_live does, handoff adds HANDOFF_LINE, ask_condition adds CONDITION_LINE, ask_product
    keeps it as it is. ask_condition is for a fact answer only: any other fact reply is kept."""
    if choice == "ask_condition":
        if fact.get("status") != "answer":
            return fact
        # the question waits for the case (as infer_scope's ask-back): the service joins the next turn to it
        return {**fact, "reply": fact["reply"] + "\n" + CONDITION_LINE[mvp4.lang(question)],
                "state": {"pending": question, "candidates": [], "inferred": False}}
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


def control(engine, question: str, fact: dict, prompt: Path = PROMPT) -> dict:
    """{"next", "reason"}: temperature 0, thinking off, as the measurement ran it. A failed call is finish."""
    import llm1_host
    choices, schema = (CHOICES_V3, SCHEMA_V3) if prompt == PROMPT_V3 else (CHOICES, SCHEMA)
    template = llm1_host.MODELS.get(engine.model_name, {}).get("template", {"enable_thinking": False})
    try:
        ctl = parse(reason.endpoint_llm(messages(question, fact, prompt), schema, engine.llm_url, engine.llm_model, template), choices)
    except Exception as exc:  # noqa: BLE001 — endpoint down, timeout, a body cut short, a reply that is no completion:
        # whatever it is, the fact reply stands (review 2026-11-11: http.client errors and TypeError are not OSError)
        return {"next": "finish", "reason": "controller_failed", "error": type(exc).__name__}
    if ctl["next"] == "ask_condition" and fact.get("status") != "answer":  # nothing to add the line to
        ctl = {"next": "finish", "reason": ctl["reason"] + " | ask_condition needs a fact answer"}
    return ctl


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


def choose(engine, question: str, fact: dict, reference: bool = False) -> dict:
    """The controller's choice for this fact reply: {"next", "reason", ...}. v3 with the alarm_lookup rule; reference:
    v1, the prompt step 1 measured, without the rule."""
    ctl = control(engine, question, fact, PROMPT if reference else PROMPT_V3)
    if not reference and ctl["next"] == "finish" and alarm_lookup(engine, question, fact):
        ctl = {"next": "diagnosis", "reason": ctl["reason"] + " | rule: alarm number with a graph row, fact route gave no answer"}
    return ctl


def ask(engine, question: str, reference: bool = False, fact: dict | None = None, ctl: dict | None = None) -> dict:
    """The single entry: the chosen version (v3), or v1 with reference=True; item 13's rule holds for both. fact / ctl:
    a fact reply and a choice the caller already has (the step 2 measurement and its replay); either one absent is
    computed as the service does."""
    t0 = time.perf_counter()
    if fact is None:
        fact = engine._ask_fact(question)
    if os.getenv("DEXRAG_HR") == "1":
        import hr
        handoff = hr.apply(fact, hr.mvp4.lang(question))
        if handoff is not fact:
            return handoff
    if getattr(engine, "replay", None) is not None:  # a replay engine has stored fact replies and no model to ask
        return fact
    c0 = time.perf_counter()
    if ctl is None:
        ctl = choose(engine, question, fact, reference)
    controller_s = time.perf_counter() - c0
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
    # the last step's own timings, plus the two steps before it; total_s is the whole request
    reply["timings"] = {**reply.get("timings", {}), "fact_s": fact.get("timings", {}).get("total_s"),
                        "controller_s": round(controller_s, 4), "total_s": round(time.perf_counter() - t0, 4)}
    if os.getenv("DEXRAG_HR") == "1":  # the reply as it goes out; the fact reply was checked above
        return hr.apply(reply, hr.mvp4.lang(question))
    return reply
