#!/usr/bin/env python3
"""Flow-1: the single entry (MILESTONES ## Flow-1, step 2).

The fact route runs first. One controller call then reads the question, the fact reply and its verified claims and
picks at most one further step from a closed list (candidate B, measured 2026-11-11: on dev150 it changed no fact
answer and turned no correct non-answer into an answer). Anything that goes wrong in the controller keeps the fact
route's reply: the approved path is the fallback, never the further step.
"""
from __future__ import annotations

import time
from pathlib import Path

import mvp4
import reason

CHOICES = ("finish", "selection", "sizing", "diagnosis", "ask_product", "handoff", "business")
# The route of reason.ask_live each choice runs. sizing and diagnosis are both its reasoning route (it calculates when
# sizing_inputs finds a mass and an arm).
FURTHER = {"selection": "selection", "sizing": "reasoning", "diagnosis": "reasoning"}
PROMPT = Path(__file__).resolve().parent / "llm1_prompts" / "flow" / "controller.txt"  # the version step 1 measured
# Step 2 item 16, tuned on dev and measured beside PROMPT before it may replace it: selection and sizing need no
# product. With it goes one rule (alarm_lookup). Whichever version loses the measurement is deleted.
PROMPT_V2 = PROMPT.with_name("controller_v2.txt")
SCHEMA = {"type": "object", "additionalProperties": False,
          "properties": {"reason": {"type": "string"}, "next": {"type": "string", "enum": list(CHOICES)}},
          "required": ["reason", "next"]}


def messages(question: str, fact: dict, prompt: Path = PROMPT) -> list[dict]:
    """The controller's single request: the question, the fact reply and its claims."""
    claims = "\n".join(
        f"{i}. {c.get('text', '')} [{c.get('title') or c.get('doc_id') or ''} p.{'-'.join(map(str, c.get('pages') or []))}]"
        for i, c in enumerate(fact.get("claims") or [], 1)) or "(none)"
    user = (f"Question: {question}\nFact route status: {fact.get('status')}\n"
            f"Fact route reply:\n{(fact.get('reply') or '')[:1500]}\nVerified claims:\n{claims}")
    return [{"role": "system", "content": prompt.read_text("utf-8")}, {"role": "user", "content": user}]


def parse(raw: str) -> dict:
    """An unreadable or out-of-list reply keeps the fact reply (finish) and says so."""
    o = reason.parse(raw)
    if o.get("next") not in CHOICES:
        return {"next": "finish", "reason": "parse_failed", "raw": raw}
    return {"next": o["next"], "reason": str(o.get("reason", ""))}


def fixed(choice: str, question: str, fact: dict) -> dict:
    """business / ask_product / handoff run no engine step: the fact route's own wordings and reason.routing_reply.
    A non-answer the fact route already gave is kept; a sales line is added to a fact answer as ask_live does."""
    if choice == "business":
        line = reason.routing_reply(question)
        if fact.get("status") == "answer":
            return {**fact, "reply": fact["reply"] + "\n" + line}
        return {"status": "answer", "route": "business", "reply": line, "claims": []}
    status, wording = ("clarify", mvp4.CLARIFY) if choice == "ask_product" else ("abstain", mvp4.ABSTAIN)
    return fact if fact.get("status") == status else {"status": status, "reply": wording[mvp4.lang(question)], "claims": []}


def control(engine, question: str, fact: dict, prompt: Path = PROMPT) -> dict:
    """{"next", "reason"}: temperature 0, thinking off, as the measurement ran it. A failed call is finish."""
    import llm1_host
    template = llm1_host.MODELS.get(engine.model_name, {}).get("template", {"enable_thinking": False})
    try:
        return parse(reason.endpoint_llm(messages(question, fact, prompt), SCHEMA, engine.llm_url, engine.llm_model, template))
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


def ask(engine, question: str, v2: bool = False) -> dict:
    t0 = time.perf_counter()
    fact = engine._ask_fact(question)
    if getattr(engine, "replay", None) is not None:  # a replay engine has stored fact replies and no model to ask
        return fact
    c0 = time.perf_counter()
    ctl = control(engine, question, fact, PROMPT_V2 if v2 else PROMPT)
    if v2 and ctl["next"] == "finish" and alarm_lookup(engine, question, fact):
        ctl = {"next": "diagnosis", "reason": ctl["reason"] + " | rule: alarm number with a graph row, fact route gave no answer"}
    controller_s = time.perf_counter() - c0
    choice = ctl["next"]
    if choice in FURTHER:
        try:
            further = reason.ask_live(engine, question, graph2_enabled=True, forced=(FURTHER[choice], False))
        except Exception as exc:  # noqa: BLE001 — its LLM calls can time out or fail: the fact route's reply stands
            further, ctl = None, {**ctl, "reason": ctl["reason"] + f" | further step failed ({type(exc).__name__}); fact reply kept"}
        if further is None:
            reply = dict(fact)
        elif further.get("status") != "answer" and fact.get("status") == "answer":
            # item 10: a further step that found nothing never costs the customer the facts already verified
            reply, ctl = dict(fact), {**ctl, "reason": ctl["reason"] + " | further step gave no answer; fact reply kept"}
        else:
            reply = {**further, "fact": {k: fact.get(k) for k in ("status", "reply", "claims")}}  # item 9
    elif choice == "finish":
        reply = dict(fact)
    else:
        reply = dict(fixed(choice, question, fact))
    reply.setdefault("model", fact.get("model"))
    reply["flow"] = {"next": choice, "reason": ctl["reason"]}
    # the last step's own timings, plus the two steps before it; total_s is the whole request
    reply["timings"] = {**reply.get("timings", {}), "fact_s": fact.get("timings", {}).get("total_s"),
                        "controller_s": round(controller_s, 4), "total_s": round(time.perf_counter() - t0, 4)}
    return reply
