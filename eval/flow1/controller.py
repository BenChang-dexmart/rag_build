#!/usr/bin/env python3
"""Flow-1 step 1: the two controllers and how each candidate's reply is put together from matrix rows.

Eval-only (MILESTONES ## Flow-1, step 1 item 1). Nothing here edits the engine: the rules are the engine's own
lexicons (reason.BUSINESS, SELECT_WORD, selection_params, sizing_inputs, graph1.link) read from outside.
Candidates: ref (fact route only), A (classifier first), B (LLM controller), B0 (rule controller), C (escalate on
a non-answer only).
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ENGINE = Path(os.environ.get("FLOW1_ENGINE") or HERE.parent.parent)  # the host job points this at the installed engine
if str(ENGINE) not in sys.path:
    sys.path.insert(0, str(ENGINE))
os.environ.setdefault("DEXRAG_MVP", "3")

import mvp4  # noqa: E402
import reason  # noqa: E402

CHOICES = ("finish", "selection", "sizing", "diagnosis", "ask_product", "handoff", "business")  # item 1's closed list
CANDIDATES = ("ref", "A", "B0", "B", "C")
# The existing engine step each choice runs. sizing and diagnosis are both the reasoning route (it calculates when
# sizing_inputs finds a mass and an arm); A's class names map the same way.
FURTHER = {"selection": "think:selection", "sizing": "think:reasoning", "diagnosis": "think:reasoning",
           "reasoning": "think:reasoning"}
DIAG_KINDS = ("alarm", "blink", "symptom")  # graph1.link key prefixes; no symptom key exists in today's graph
B_PROMPT = HERE / "controller_b.txt"
B_SCHEMA = {"type": "object", "additionalProperties": False,
            "properties": {"reason": {"type": "string"}, "next": {"type": "string", "enum": list(CHOICES)}},
            "required": ["reason", "next"]}


def b0(question: str, fact: dict, products: list[str], link=None) -> str:
    """Candidate B0: the spec's rule list, in its order. Pure function of its arguments (link defaults to graph1.link)."""
    if reason.BUSINESS.search(question):
        return "business"
    if reason.SELECT_WORD.search(question) and reason.selection_params(question, lambda *_: "{}"):
        return "selection"
    if reason.sizing_inputs(question):
        return "sizing"
    if link is None:
        import graph1
        link = graph1.link
    if any(key.split(":", 1)[0] in DIAG_KINDS for key in link(question, products)):
        return "diagnosis"
    if fact.get("status") != "answer" and products:
        return "diagnosis"
    return "finish"


def b_messages(question: str, fact: dict) -> list[dict]:
    """Candidate B's single request: the question, the fact reply and its claims."""
    claims = "\n".join(
        f"{i}. {c.get('text', '')} [{c.get('title') or c.get('doc_id') or ''} p.{'-'.join(map(str, c.get('pages') or []))}]"
        for i, c in enumerate(fact.get("claims") or [], 1)) or "(none)"
    user = (f"Question: {question}\nFact route status: {fact.get('status')}\n"
            f"Fact route reply:\n{(fact.get('reply') or '')[:1500]}\nVerified claims:\n{claims}")
    return [{"role": "system", "content": B_PROMPT.read_text("utf-8")}, {"role": "user", "content": user}]


def b_parse(raw: str) -> dict:
    """An unreadable or out-of-list reply keeps the fact reply (finish) and says so."""
    o = reason.parse(raw)
    if o.get("next") not in CHOICES:
        return {"next": "finish", "reason": "parse_failed", "raw": raw}
    return {"next": o["next"], "reason": str(o.get("reason", ""))}


def products(rows: dict) -> list[str]:
    """Named in the question, else the 1-3 families the no-product inference of ask_live found (matrix twin row)."""
    named = rows["fact"].get("named") or []
    inferred = (rows.get("think:fact") or {}).get("inferred") or []
    return named or (inferred if 1 <= len(inferred) <= 3 else [])


def choice(cand: str, question: str, rows: dict, link=None) -> str | None:
    """What the candidate does after the fact step; None when the row it decides from is missing."""
    fact = rows["fact"]["reply"]
    if cand in ("B0", "C") and not rows["fact"].get("named") and rows["fact"].get("twin") and "think:fact" not in rows:
        return None  # no product named and the inference row was not run: the rule cannot be evaluated
    if cand == "ref":
        return "finish"
    if cand == "A":
        return (rows.get("class") or {}).get("reply", {}).get("route")
    if cand == "B":
        return (rows.get("ctrl") or {}).get("reply", {}).get("next")
    if cand == "B0":
        return b0(question, fact, products(rows), link)
    if cand == "C":
        return "diagnosis" if fact.get("status") != "answer" and products(rows) else "finish"
    raise ValueError(cand)


def steps(cand: str, ch: str, rows: dict) -> list[str]:
    """The matrix rows whose time and LLM calls the candidate pays, the last one giving its reply when it is an
    engine step. A never runs the general-mode fact step: its fact branch equals it except where ask_live infers a
    product or appends the sales line (the twin row)."""
    if cand == "A":
        last = FURTHER.get(ch) or ("think:fact" if ch == "fact" and rows["fact"].get("twin") else
                                   "fact" if ch == "fact" else None)
        return ["class"] + ([last] if last else [])
    head = ["fact", "ctrl"] if cand == "B" else ["fact"]
    return head + ([FURTHER[ch]] if ch in FURTHER else [])


def outcome(reply: dict) -> str:
    """answer / abstain / clarify, with a sales hand-off as its own value (spec item 9)."""
    return "business" if reply.get("route") == "business" else reply.get("status")


def fixed(ch: str, question: str, fact: dict) -> dict:
    """business / ask_product / handoff have no engine step: the fact route's own wordings and reason.routing_reply.
    A non-answer the fact route already gave is kept; a business line is added to a fact answer as ask_live does."""
    lg = mvp4.lang(question)
    if ch == "business":
        line = reason.routing_reply(question)
        if fact.get("status") == "answer":
            return {**fact, "reply": fact["reply"] + "\n" + line}
        return {"status": "answer", "route": "business", "reply": line, "claims": []}
    status, wording = ("clarify", mvp4.CLARIFY) if ch == "ask_product" else ("abstain", mvp4.ABSTAIN)
    return fact if fact.get("status") == status else {"status": status, "reply": wording[lg], "claims": []}


RECOMPUTE = object()


def compose(cand: str, question: str, rows: dict, link=None, stored=RECOMPUTE) -> dict:
    """The candidate's final reply for one question. reply None = a row it needs was not run. `stored` is the
    choice the session itself recorded (B0 and C, in summary.json); without it the choice is computed here."""
    ch = choice(cand, question, rows, link) if stored is RECOMPUTE else stored
    used = steps(cand, ch, rows) if ch else []
    fact = rows["fact"]["reply"]
    if not ch or any(s not in rows for s in used):
        reply = None
    elif cand == "A":  # the engine's own reply; its business branch is routing_reply and nothing else
        reply = (rows[used[-1]]["reply"] if len(used) > 1 else
                 {"status": "answer", "route": "business", "reply": reason.routing_reply(question), "claims": []})
    elif ch in FURTHER:
        reply = rows[FURTHER[ch]]["reply"]
    else:
        reply = fact if ch == "finish" else fixed(ch, question, fact)
    return {"choice": ch, "steps": used, "reply": reply, "outcome": outcome(reply) if reply else "not_run"}
