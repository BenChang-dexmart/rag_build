"""What a customer's further message asks, read from the whole recent chat by the model in one call (DEXRAG_TURN=1;
docs/briefs/2026-12-24/turn-spec.md). It takes the place of the rules that join a message to the question before it.

chat(...): in the web process, what the worker is given of the conversation, from its own records. Loads no engine module.
read(...): in the worker, the one model call, then the question to look up, or the ask-back that waits once more, or neither.
check(...): what the model may not guess. Its question is looked up as it is or not at all: the program never writes into it.
Whatever is not used, for any reason, goes the way it goes without the switch (deploy/worker.py)."""
from __future__ import annotations

import json
import re
import time
from pathlib import Path
from typing import NamedTuple

import asked
import desk

PROMPT = Path(__file__).resolve().parent / "llm1_prompts" / "flow" / "turn_system.txt"
SCHEMA = {"type": "object", "additionalProperties": False, "required": ["understood", "question", "other"],
          "properties": {"understood": {"type": "boolean"}, "question": {"type": "string"}, "other": {"type": "string"}}}
ROUNDS, REPLY_MAX = 3, 300  # rounds of the chat the model reads; characters of a reply of ours
TIMEOUT_S, MAX_TOKENS = 10, 300
CUSTOMER, SERVICE = "Customer", "Service"
LINE = {"zh": "您要查的是：", "en": "Looking up: "}
_ADDED = re.compile(r"（[A-Za-z0-9]+(?:、[A-Za-z0-9]+)*） ")  # the models of a series, put in by demo/server.py _resolve and with_series


class Read(NamedTuple):
    question: str | None = None  # what is asked of the engine
    reply: dict | None = None  # or the ask-back that waits, once more
    state: dict | None = None  # the ask-back this question belongs to; None after a change of subject
    note: dict | None = None  # for the record's trace; None: no chat was given


# --- the chat (web process) -------------------------------------------------------------------------------------------
def _one_line(text: str) -> str:
    return " ".join(text.split())


def _models_put_in(question: str, typed: str) -> set[str]:
    """（OMS1、OMS2） where the program wrote it and not the customer."""
    return {x for x in _ADDED.findall(question) if x.strip() not in typed}


def _customer(question: str, typed: str) -> list[str]:
    """What a question says without the words the program put in (_as_before gives them back): the language of the reply, the
    models of a series, and the question before it, which gets a line of its own."""
    for added in _models_put_in(question, typed):
        question = question.replace(added, " ")
    later = asked.about(question)
    return [_one_line(x) for x in ((later[1], later[0]) if later else (asked.plain(question),))]


def _service(rec: dict) -> str:
    """The reply as the model reads it: its first section, with the options where it asked back; no notes, sources or next step, and
    not the lines that say how the customer's own words were read."""
    if rec.get("status") != "ok":
        return "(no answer)"
    body, trace = rec["view"]["body"], rec.get("trace") or {}
    text = "\n".join(a["text"] for a in body["sections"]["answer"])
    for line in ((trace.get("turn") or {}).get("line"), (trace.get("corrected") or {}).get("lead")):
        if line:
            text = text.replace(line, "", 1)
    if _asks(rec) and body.get("options"):
        text += " " + "、".join(body["options"])
    return _one_line(text)[:REPLY_MAX]


def _asks(rec: dict) -> bool:
    """The reply was an ask-back. An answer for every series leaves a question in the state too and is none."""
    return rec.get("status") == "ok" and rec["view"]["body"].get("desk") in ("model", "detail")


def chat(records: list[dict], last: str | None, state: dict | None, typed: str) -> dict:
    """`records`: the last rounds, the oldest first; `last`: the question looked up last; `state`: as the page sent it;
    `typed`: the new message. A question that is still open and in none of these rounds goes before them. `series`: whether the
    program had put the models of a series into the question looked up last."""
    said = "\n".join([*(r["question"] for r in records), typed])
    rows = []
    for r in records:
        rows += [[CUSTOMER, x] for x in _customer(r.get("question_asked") or r["question"], said)] + [[SERVICE, _service(r)]]
    for open_ in filter(None, ((state or {}).get("pending"), last)):
        own = _customer(open_, said)
        if [CUSTOMER, own[-1]] not in rows:
            rows[:0] = [[CUSTOMER, x] for x in own]
    before = last or (state or {}).get("pending") or ""
    return {"rows": rows, "last": last, "state": state, "asks": _asks(records[-1]), "series": bool(_models_put_in(before, said))}


# --- the check (worker) -----------------------------------------------------------------------------------------------
def _products(text: str) -> set[str]:
    return {m[0].casefold() for m in asked._models().finditer(asked.corrected(asked.half(text)))}


def _named(words: str, rows: list, state: dict) -> tuple[set[str], bool]:
    """(the products of the customer's last line that names any, whether that line is this message); the one name we offered counts
    as named by this message where it accepts it."""
    taken = desk.accepts(words, state) and not re.match(r"\W*(?:no\b|不)", words, re.I)
    for text in (words, *(state["candidates"] if taken else ())):
        if got := _products(text):
            return got, True
    return next((got for who, x in reversed(rows) if who == CUSTOMER and (got := _products(x))), set()), False


_WORD = re.compile(r"[A-Za-z0-9]+(?:[-._][A-Za-z0-9]+)*")
_DIGITS = str.maketrans("二三四五六七八九", "23456789")
_UNIT = re.compile(asked._UNIT, re.I)


def _pieces(text: str) -> tuple[list[tuple[str, str, str]], list[str]]:
    """(each number with its unit and the word behind it, every other word or code as written)."""
    text = asked.half(text).translate(_DIGITS)
    numbers, words, end = [], [], 0
    for m in _WORD.finditer(text):
        if m.start() < end:  # the unit of the number before it
            continue
        n = re.fullmatch(r"(\d+(?:\.\d+)?)([A-Za-z]*)", m[0])
        if not n:
            words.append(m[0])
            continue
        unit = _UNIT.match(text, m.end()) if not n[2] else None
        end = unit.end() if unit else m.end()
        behind = re.match(r"\s*([A-Za-z]*)", text[end:])
        numbers.append((n[1], (n[2] or (unit[0] if unit else "")).strip().casefold(), behind[1].casefold()))
    return numbers, words


def _not_said(question: str, rows: list) -> str | None:
    """The first number, unit, code or Latin word of the question that stands nowhere in the chat. A number the customer gave without a
    unit may take one the chat asks for (閃幾下: 3). Of an English question only what is written as a code counts, not its words."""
    texts = [x for _, x in rows] + [asked.corrected(x) for who, x in rows if who == CUSTOMER]
    whole = "\n".join(texts).casefold()
    numbers, words = _pieces("\n".join(texts))
    there, known = {(n, u) for n, u, _ in numbers}, {w.casefold() for w in words} | {u for _, u, _ in numbers}
    mine, codes = _pieces(question)
    for n, unit, behind in mine:
        if not ((n, unit) in there or not unit and (n, behind) in there
                or unit and (n, "") in there and (unit in known or not unit.isascii() and unit in whole)):
            return n + unit
    english = not re.search(r"[\u3400-\u9fff]", question)
    return next((w for w in codes if w.casefold() not in known and (not english or re.search(r"\d|(?<=.)[A-Z]", w))), None)


def _asks_the_same_name(question: str, state: dict) -> bool:
    """The question would bring 您是指 DEV 嗎 about the same word again, after the customer has replied to it."""
    waits = asked.spelling(state["pending"]) if desk.asks_made(state) else None
    again = asked.spelling(question) if waits and waits.ask else None
    return bool(again and again.ask and {w.casefold() for w in again.typed} & {w.casefold() for w in waits.typed})


def check(question: str, other: str, words: str, rows: list, state: dict, before: str) -> str | None:
    """Why the model's question may not be looked up, or None. `rows`: the chat without this message, `words`; `before`: the
    question that waits, or the last one."""
    if not question or len(question) > asked.LONGEST:
        return "empty" if not question else "too long"
    if other == "new" and desk._bare(question) != desk._bare(words) and desk._bare(question) in {desk._bare(x) for who, x in rows if who == CUSTOMER}:
        return "an old question called new"
    if desk.lang(question) != desk.lang(asked.plain(before) if asked.codes_only(words) else words):
        return "another language"
    got, (named, now) = _products(question), _named(words, rows, state)
    if got != named and not (now and got and got < named):  # which of two is meant only this message can say (不是 EV，是 DEV)
        return f"product: {', '.join(sorted(got)) or 'none'}, not {', '.join(sorted(named)) or 'none'}"
    if left := _not_said(question, [*rows, [CUSTOMER, words]]):
        return f"not in the chat: {left}"
    return "the same name asked for again" if _asks_the_same_name(question, state) else None


# --- the step (worker) ------------------------------------------------------------------------------------------------
def call(engine, rows: list, words: str) -> str:
    text = "\n".join(f"{who}: {said}" for who, said in [*rows, [CUSTOMER, words]])
    return engine.call_llm(words, [{"role": "system", "content": PROMPT.read_text("utf-8")}, {"role": "user", "content": text}],
                           schema=SCHEMA, max_tokens=MAX_TOKENS, timeout=TIMEOUT_S)


def _as_before(question: str, words: str, want: str | None, other: str, chat_: dict, engine) -> str:
    """The question with what the program adds to it. What it had added to the question looked up before goes on with the same matter:
    the wish for a language, unless this message asks for one (`want`), and the models of a series, unless the question names
    another product. A new question gets neither. A code alone has no language and keeps the one before it, as in demo/server.py."""
    state, by = chat_["state"] or {}, "請用"
    if want is None:
        before = chat_["last"] or state.get("pending") or ""
        ours = bool(asked._OUR_CHOICE.search(before)) or other == "new"  # not the customer's wish: it holds for a code alone
        if not ours or asked.codes_only(words):
            want, by = asked.language(before)[0], "以" if ours else "請用"
    if want and (by == "請用" or desk.lang(question) != want):  # a wish stays written, also where the question has that language already
        question = f"{question}（{by}{asked._IN[want]}回答）"
    if other == "new":
        return question
    from demo import server
    return server.with_series(question, state, chat_["series"], engine)


def read(req: dict, engine) -> Read:
    """`note` says what happened: used, or `why` not (a check in words, or the class of an exception)."""
    if not req.get("chat"):
        return Read()
    note = {"used": False}
    try:
        return _read(req["question"].strip(), req["chat"], engine, note)
    except Exception as e:  # noqa: BLE001 — whatever fails, the turn is read by the rules
        return Read(note=note | {"why": type(e).__name__})


def _read(typed: str, chat_: dict, engine, note: dict) -> Read:
    state, rows = chat_["state"] or {}, chat_["rows"]
    waiting, last = state.get("pending") or "", chat_["last"] or ""
    before = waiting or last
    if want := asked.language_alone(asked.half(typed)):  # English please: the open question in that language, no model
        words, other, question = "", "same", asked.plain(before)
        why = "the same name asked for again" if _asks_the_same_name(question, state) else None
    else:
        want, words = asked.language(typed)
        words = _one_line(words or typed)
        t0 = time.perf_counter()
        try:
            note["said"] = call(engine, rows, words)
        finally:
            note["s"] = round(time.perf_counter() - t0, 3)
        got = json.loads(note["said"])
        other, question = got["other"], _one_line(got["question"])
        if other not in ("same", "new") or not isinstance(got["understood"], bool):
            raise ValueError("not the form asked for")
        if not got["understood"]:
            if other == "same" and chat_["asks"] and desk.asks_made(state):
                from demo import server
                return Read(reply=server.asked_again(state, engine), note=note | {"used": True, "other": other})
            why = "not understood"
        else:
            why = check(question, other, words, rows, state, before)
    if why:
        return Read(note=note | {"why": why})
    shown = _one_line(_ADDED.sub(" ", question))
    question = _as_before(question, words, want, other, chat_, engine)
    heard = [x for x in (typed, waiting, last if other == "same" else "", question) if x]  # what the safety sentence is decided on (desk.warned)
    note = note | {"used": True, "other": other, "heard": list(dict.fromkeys(heard))}
    if desk._bare(shown) != desk._bare(words):
        note["line"] = LINE[desk.lang(question)] + shown
    return Read(question=question, state=state if other == "same" and state else None, note=note)
