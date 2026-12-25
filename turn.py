"""What a customer's further message asks, read from the whole chat by the model (DEXRAG_TURN=1;
docs/briefs/2026-12-24/turn-spec.md). It takes the place of the rules that join a message to the question before it.

chat(...): in the web process, what the worker is given of the conversation, from its own records. Loads no engine module.
_put_in(...): in the worker, first of all: a message that carries on the models of a series is not read here at all.
read(...): in the worker, the model call, then the question to look up, or the reply to a message that asks nothing, or neither.
check(...): what the model may not guess. A question that does not pass goes back to the model once, with the reason; it is looked up
as the model writes it or not at all: the program never writes into it.
Whatever is not used, for any reason, goes the way it goes without the switch (deploy/worker.py)."""
from __future__ import annotations

import functools
import json
import re
import time
from pathlib import Path
from typing import NamedTuple

import asked
import desk

PROMPT = Path(__file__).resolve().parent / "llm1_prompts" / "flow" / "turn_system.txt"
SCHEMA = {"type": "object", "additionalProperties": False, "required": ["other", "understood", "question"],  # written in this order
          "properties": {"other": {"type": "string", "enum": ["same", "new", "none"]}, "understood": {"type": "boolean"}, "question": {"type": "string"}}}
CHARS = 16000  # of the chat the model reads (deploy/config.py MAX_MODEL_LEN); the oldest messages go first, whole
TIMEOUT_S, MAX_TOKENS = 20, 300  # of one call; there are two at most
CUSTOMER, SERVICE = "Customer", "Service"
LINE = {"zh": "您要查的是：", "en": "Looking up: "}


class Read(NamedTuple):
    question: str | None = None  # what is asked of the engine
    reply: dict | None = None  # or the ask-back that waits, once more, or the short reply to a message that asks nothing
    state: dict | None = None  # the ask-back this question belongs to; None after a change of subject
    note: dict | None = None  # for the record's trace; None: no chat was given


# --- the chat (web process) -------------------------------------------------------------------------------------------
def _one_line(text: str) -> str:
    return " ".join(text.split())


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
    return _one_line(text)


def _asks(rec: dict) -> bool:
    """The reply was an ask-back. An answer for every series leaves a question in the state too and is none."""
    return rec.get("status") == "ok" and rec["view"]["body"].get("desk") in ("model", "detail")


def chat(records: list[dict], last: str | None, state: dict | None) -> dict:
    """`records`: the conversation's, the oldest first; `last`: the question looked up last; `state`: as the page sent it.
    `rows`: what the model reads, the customer's lines as typed. For the program alone: `latest`, our latest reply, passing over those
    of the front desk (你好, 謝謝, nothing to look up), which leave what is spoken of as it is; a confirmed fact is an answer. And
    `subjects`, the latest first: what was looked up for each message (it has the product the customer agreed to or corrected; of a
    short one with the question beside it, first the short one), then the message."""
    rows, subjects, latest = [], [], ""
    for r in records:
        looked, route = r.get("question_asked") or "", r.get("route_kind") or ""
        rows += [[CUSTOMER, _one_line(r["question"])], [SERVICE, _service(r)]]
        subjects[:0] = [*(asked.about(looked) or [looked]), r["question"]]
        if route == "desk_confirmed" or not route.startswith("desk_"):  # as deploy/conversations.py
            latest = rows[-1][1]
    while sum(len(text) for _, text in rows) > CHARS:
        del rows[0]
    return {"rows": rows, "latest": latest, "subjects": subjects, "last": last, "state": state, "asks": _asks(records[-1])}


# --- what this step leaves to the rules (worker) ------------------------------------------------------------------------
@functools.cache
def _models_beside() -> re.Pattern:
    """（OMS1、OMS2）: product names alone in brackets, as demo/server.py _resolve puts in the models of a series."""
    name = asked._models().pattern
    return re.compile(rf"（{name}(?:、{name})*）", re.I)


def _put_in(texts: tuple[str, ...], typed: str, state) -> str | None:
    """The models of a series, which the program puts into a question beside the customer's own words. With them in one of `texts` (the
    question that waits, the last one, this message), or where the rules would put them into this message (`state`: the one they
    get), the message is theirs: they carry them on, and the model neither reads it nor can lose them. Decided on the texts alone."""
    import scope
    from demo import server
    if any(_models_beside().search(x) for x in texts):
        return "left to the rules: the models of a series"
    if server._series_followup(state) and scope.series_named(asked.names(asked.corrected(typed))):
        return "left to the rules: a series is chosen"
    return None


# --- the check (worker) -----------------------------------------------------------------------------------------------
@functools.cache
def _whole() -> dict[str, frozenset[str]]:
    """The names that stand for a whole product, by the registry: its first one, and those of the series (M0X: the M1; OMSX: the OMS1 and
    the OMS2). Any other name is a model of its own (M1C is not every M1)."""
    import scope
    first = {k: v["aliases"][0].casefold() for k, v in asked._products().items() if k not in scope.PROTOCOL_FAMILIES}
    return {name: frozenset({name}) for name in first.values()} | {
        name.casefold(): frozenset(first[f] for f in families) for name, _, families in scope._chapters() if families}


def _products(text: str) -> dict[str, frozenset[str]]:
    """The product names of the text, as written -> what each stands for."""
    found = (m[0] for m in asked._models().finditer(asked.corrected(asked.half(text))))
    return {name: _whole().get(name.casefold(), frozenset({name.casefold()})) for name in found}


def _meant(names: dict[str, frozenset[str]]) -> frozenset[str]:
    return frozenset().union(*names.values())


def _compared(before: str) -> frozenset[str]:
    """What a question that names several products leaves to compare another one with (那 OMS1 呢): each of them, and of a single
    model its whole product too (of the OMS2E the OMS2). Empty for a question about one product."""
    before = asked.corrected(asked.half(before))
    if not asked.compares(before):
        return frozenset()
    family = {name.casefold(): f for name, f in asked._offerable().items()}
    products = asked._products()
    whole = {products[f]["aliases"][0].casefold() for name in _products(before) if (f := family.get(name.casefold())) in products}
    return _meant(_products(before)) | whole


def _named(words: str, subjects: list[str], state: dict) -> tuple[dict[str, frozenset[str]], bool]:
    """(the products of the customer's last message that names any, whether that is this one); the one name we offered counts
    as named by this message where it accepts it."""
    taken = desk.accepts(words, state) and not re.match(r"\W*(?:no\b|不)", words, re.I)
    for text in (words, *(state["candidates"] if taken else ())):
        if got := _products(text):
            return got, True
    return next((got for x in subjects if (got := _products(x))), {}), False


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


def _not_said(question: str, customer: list[str], latest: str) -> str | None:
    """The first number, unit, code or Latin word of the question that stands in no message of the customer and not in our `latest`
    reply: a value of an older one may be another product's. A number the customer gave without a unit may take one these ask for
    (閃幾下: 3). Of an English question only what is written as a code counts, not its words."""
    texts = [*customer, latest, *map(asked.corrected, customer)]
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


def _wished(words: str, rows: list) -> str | None:
    """The language the customer asked to be answered in last."""
    typed = (words, *(x for who, x in reversed(rows) if who == CUSTOMER))
    return next((want for x in typed if (want := asked.language(x)[0] or asked.language_alone(asked.half(x)))), None)


NO_PRODUCT, NOT_WISHED = "product: none", "not the language asked for"


def check(question: str, other: str, words: str, rows: list, latest: str, subjects: list[str], state: dict, before: str) -> str | None:
    """Why the model's question may not be looked up, or None. `rows`, `latest`, `subjects`: the chat without this message, `words`;
    `before`: the question that waits, or the last one. The last two, a product only left out and then a language other than the one the
    customer asked for, are given when everything else is in order: _read may use such a question after all."""
    customer = [x for who, x in rows if who == CUSTOMER]
    if not question or len(question) > asked.LONGEST:
        return "empty" if not question else "too long"
    if other == "new" and desk._bare(question) != desk._bare(words) and desk._bare(question) in map(desk._bare, [*subjects, *customer]):
        return "an old question called new"
    wished = _wished(words, rows)
    if desk.lang(question) not in (wished, desk.lang(before if asked.codes_only(words) else words)):
        return "another language"
    got, (named, now) = _products(question), _named(words, subjects, state)
    # which of two is meant only this message can say (不是 EV，是 DEV)
    chosen = _meant({name: what for name, what in named.items() if what <= _meant(got)}) if now else _meant(named)
    beside = _compared(before) if now and other == "same" and _meant(named) <= _meant(got) else None
    if got and _meant(got) not in (_meant(named), chosen) and not (beside and _meant(got) <= _meant(named) | beside):
        return f"product: {', '.join(sorted(got))}, not {', '.join(sorted(named)) or 'none'}"
    if left := _not_said(asked._models().sub(" ", asked.half(question)), [*customer, words], latest):
        return f"not in the chat: {left}"
    if _asks_the_same_name(question, state):
        return "the same name asked for again"
    if named and not got:
        return f"{NO_PRODUCT}, not {', '.join(sorted(named))}"
    return NOT_WISHED if wished and desk.lang(question) != wished else None


def _something_to_look_up(words: str) -> bool:
    """The message has a product, a number or a code in it: never one that asks nothing."""
    return bool(_products(words) or re.search(r"\d", asked.half(words))
                or any(len(w) > 1 and w.isupper() and w.casefold() not in asked._GREETING for w in _pieces(words)[1]))


# --- the step (worker) ------------------------------------------------------------------------------------------------
AGAIN = {  # what the model is told when its reply is not used, by the reason before the colon
    "empty": "Write the question.", "too long": "Write one short question.",
    "an old question called new": "It is an older question of the customer. Write what the last message asks.",
    "another language": "Write it in the language the customer asked to be answered in, or else in that of the last message.",
    NOT_WISHED: "The customer has asked to be answered in the other language. Write the question in that one, unless the customer has taken this back.",
    "product": "Name the product the customer is speaking of, as the customer wrote it, all of them when there are several, and no other product or model. "
               "Name none only when the last message asks about no particular product.",
    "not in the chat": "Write each number, unit, code and name exactly as it stands in the customer's messages or in the latest reply of the service, and add none.",
    "the same name asked for again": "The customer has replied about that name. Write the question as this reply leaves it.",
    "not understood": "Read the whole chat once more: a short message usually leaves out what was spoken of just before.",
    "none": "The last message has a product, a number or a code in it: there is something to look up."}


def call(engine, words: str, messages: list[dict]) -> str:
    return engine.call_llm(words, messages, schema=SCHEMA, max_tokens=MAX_TOKENS, timeout=TIMEOUT_S)


def read(req: dict, engine) -> Read:
    """`note` says what happened: used, or `why` not (a check in words, or the class of an exception); `first`: the reply of the
    model that did not pass, where it was asked twice; `second`: why the second was not used, where the first one was."""
    if not req.get("chat"):
        return Read()
    note = {"used": False}
    try:
        return _read(req["question"].strip(), req["chat"], req.get("state"), engine, note)
    except Exception as e:  # noqa: BLE001 — whatever fails, the turn is read by the rules
        return Read(note=note | {"why": type(e).__name__})


def _read(typed: str, chat_: dict, sent: dict | None, engine, note: dict) -> Read:
    from demo import server
    state, rows, words = chat_["state"] or {}, chat_["rows"], _one_line(typed)
    waiting, last = state.get("pending") or "", chat_["last"] or ""
    if why := _put_in((waiting, last, typed), typed, sent):
        return Read(note=note | {"why": why})
    waits = chat_["asks"] and desk.asks_made(state)
    messages = [{"role": "system", "content": PROMPT.read_text("utf-8")},
                {"role": "user", "content": "\n".join(f"{who}: {said}" for who, said in [*rows, [CUSTOMER, words]])}]

    def reply(first: str | None, wrote: str) -> tuple[str, str, str | None]:
        """One reply of the model: (other, its question or "", why it is not used). `first`: why the one before it was not, which had
        the question `wrote`."""
        t0 = time.perf_counter()
        try:
            note["said"] = call(engine, words, messages)
        finally:
            note["s"] = round(note.get("s", 0) + time.perf_counter() - t0, 3)
        got = json.loads(note["said"])
        other, question = got["other"], _one_line(got["question"])
        if other not in ("same", "new", "none") or not isinstance(got["understood"], bool):
            raise ValueError("not the form asked for")
        if other == "none":  # not of a message it has just written a question for
            return other, "", "none: there is something to look up" if wrote or _something_to_look_up(words) else None
        if not got["understood"]:
            return other, "", None if waits and other == "same" and first != NOT_WISHED else "not understood"
        why = check(question, other, words, rows, chat_["latest"], chat_["subjects"], state, waiting or last)
        # the model, told of it, still names no product: used where the rules would look up none either
        if why and why == first and why.startswith(NO_PRODUCT) and not _products(server.resolve_followup_question(typed, sent, engine)):
            why = None
        return other, question, None if first and why == NOT_WISHED else why  # it was told, or is right in all else

    other, question, why = reply(None, "")
    if why:
        note["first"] = {"said": note["said"], "why": why}
        messages += [{"role": "assistant", "content": note["said"]},
                     {"role": "user", "content": f"This cannot be used ({why}). {AGAIN[why.split(':')[0]]} Output the JSON object again."}]
        try:
            again = reply(why, question)
        except Exception as e:  # noqa: BLE001 — only a first question that can be used outlives it
            if why != NOT_WISHED:
                raise
            again = "", "", type(e).__name__
        if not again[2]:
            other, question, _ = again
        elif why == NOT_WISHED:  # the language was all that was wrong with the first: it is used
            note["second"] = again[2]
        else:
            return Read(note=note | {"why": again[2]})
    note |= {"used": True, "other": other}
    if not question:
        return Read(reply=server.asked_again(state, engine) if waits else desk.front_reply("nothing", words, None, {"last": last}), note=note)
    heard = [x for x in (typed, waiting, last if other == "same" else "", question) if x]  # what the safety sentence is decided on (desk.warned)
    note["heard"] = list(dict.fromkeys(heard))
    if desk._bare(question) != desk._bare(words):
        note["line"] = LINE[desk.lang(question)] + question
    return Read(question=question, state=state if other == "same" and state else None, note=note)
