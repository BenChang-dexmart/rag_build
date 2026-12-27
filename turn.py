"""What a customer's further message asks, read from the whole chat by the model (DEXRAG_TURN=1;
docs/briefs/2026-12-24/turn-spec.md). It takes the place of the rules that join a message to the question before it.

chat(...): in the web process, what the worker is given of the conversation, from its own records. Loads no engine module.
_put_in(...): in the worker, first of all: a message that carries on the models of a series is not read here at all.
read(...): in the worker, the model call, then the question to look up, or the reply to a message that asks nothing, or neither.
Talk: with DEXRAG_CHATWRITE=1 the writing step reads the chat itself, as the customer saw it; the question made here is searched with, and stands
under the chat as our reading of it. With DEXRAG_OWNWORDS=1 the model first says which message of the customer the last one goes on from
(_carried): what is asked there is searched with too, as the customer wrote it, and stands beside our reading.
take(...): one reply of the model, read and checked: what it may not guess. A question that does not pass goes back to the model once,
with the reason; it is looked up as the model writes it or not at all. Only the names of the products it says the message is about are
put behind it by the program, where the model left them out.
With DEXRAG_HELD=1 (docs/briefs/2026-12-26/followups-spec.md; `held` in the chat) what is read here is the one record of the conversation: the steps behind it go
by it (the language, the question of a reply that calls itself not understood, small talk after an ask-back, the product, a wish for a person).
With DEXRAG_LANG=1 (reply_language.ANSWER_IN is set) the language of the reply is decided beside this step: no reading is refused for its language, and
a message that only wishes for one (`wish` in the chat) has the question before it answered again.
Three trials of part 乙, each by itself: DEXRAG_READSEARCH (READING_SEARCH: our reading is only what was searched with), DEXRAG_BACKCHECK (_gone_back:
the model reads once more where its question goes back) and DEXRAG_NOWABOUT (`now` in the chat: the model is told what is spoken of).
With DEXRAG_KEEP=1 (docs/briefs/2026-12-27/swarm15-spec.md, K; `keep` in the chat) a message that goes on has what the last answer was cited from beside
its own search (Talk.cited), and where no product is spoken of the protocol manual the customer named (_under).
Whatever is not used, for any reason, goes the way it goes without the switch (deploy/worker.py)."""
from __future__ import annotations

import functools
import json
import os
import re
import time
from pathlib import Path
from typing import NamedTuple

import asked
import desk
import reply_language
from deploy.config import MAX_MODEL_LEN

PROMPT = Path(__file__).resolve().parent / "llm1_prompts" / "flow" / "turn_system.txt"
PROMPT_OWN = PROMPT.with_name("turn_own.txt")  # DEXRAG_OWNWORDS: one decision more, before the question
KINDS = ["asks", "answers the service", "corrects something", "tells what the machine does", desk.DOES, "thanks, waits or small talk"]
SMALL_TALK, REPLIES, NO_PRODUCT = KINDS[-1], KINDS[1], "no product"
CHARS = 16000  # of the chat the model reads (deploy/config.py MAX_MODEL_LEN); the oldest messages go first, whole
TIMEOUT_S, MAX_TOKENS = 45, 500  # of one call; there are two at most. Beside other work: 10 s at the median, 24 s at 90 %, 45 s at most (227 calls, 2026-12-25)
OWN_TOKENS = 200  # more, for the words that are copied with DEXRAG_OWNWORDS; the longest of the 484 replies of host run 8 has about 270 in all
ANSWER_S = 175  # kept free for the answer: 171 s at most, 114 s at 99 % (4,293 replies of host run 7, without this step)
CUSTOMER, SERVICE = "Customer", "Service"
LINE = {"zh": "您要查的是：", "en": "Looking up: "}
READING = ("Our reading of this message, made from the whole chat (our words, not the customer's): {}\n"
           "Answer the question as this reading has it. Where it contradicts what the customer has typed, what the customer typed counts.")
READING_SEARCH = READING.replace("Answer the question as this reading has it. ", (  # DEXRAG_READSEARCH
    "The manuals were searched with it; it may have lost something of the chat or added a condition. What the customer asks goes by the customer's own "
    "words: a mode or a condition that only we have named is not the customer's. "))
READING_OWN = ("Our reading of this message, made from the whole chat (our words, not the customer's): {}\n"
               "It goes on from this message of the customer: {}{}\n"
               "Answer the question as our reading has it. It may only fill in what the customer left out: where it asks for something else than the "
               "customer's own messages, answer what the customer asks.")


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
    `said`, for each message of the customer: as typed, then what was looked up for it (it has the product the customer agreed to;
    of a short one with the question beside it, both). `open`: how many of the last messages the ask-back that waits may be about."""
    rows, said, latest = [], [], ""
    for r in records:
        looked, route = r.get("question_asked") or "", r.get("route_kind") or ""
        rows += [[CUSTOMER, _one_line(r["question"])], [SERVICE, _service(r)]]
        said.append([_one_line(r["question"]), *(asked.about(looked) or [looked])])
        if route == "desk_confirmed" or not route.startswith("desk_"):  # as deploy/conversations.py
            latest = rows[-1][1]
    while sum(len(text) for _, text in rows) > CHARS:
        del rows[0]
    open_ = next((n for n, r in enumerate(reversed(records)) if not _asks(r) and not (r.get("route_kind") or "").startswith("desk_")), len(records))
    return {"rows": rows, "latest": latest, "said": said, "last": last, "state": state, "asks": _asks(records[-1]), "open": open_}


def whole(records: list[dict], latest: str) -> dict:
    """DEXRAG_CHATWRITE: the chat for the writing step: each message as typed with the reply as it stood on the page, then this message."""
    return {"before": [[r["question"], r["view"]["body"].get("text") or "(no answer)"] for r in records], "latest": latest}


def held(records: list[dict]) -> dict:
    """DEXRAG_HELD, DEXRAG_NOWABOUT: {"about": the products of the newest reading that was used and has one, "message": its number}; {} for none."""
    for n, r in reversed([*enumerate(records, 1)]):
        note = (r.get("trace") or {}).get("turn") or {}
        if note.get("used") and note.get("message_is") != SMALL_TALK and (about := [x for x in note.get("about") or () if x != NO_PRODUCT]):
            return {"about": about, "message": n}
    return {}


def keep(records: list[dict]) -> dict:
    """DEXRAG_KEEP: {"since": the number of the newest message that was read as a new question, or 1; "cited": the claims of the newest answer from there on}.
    Nothing older belongs to what a message goes on with."""
    read = [(r.get("trace") or {}).get("turn") or {} for r in records]
    since = max((n for n, note in enumerate(read, 1) if note.get("used") and note.get("other") == "new"), default=1)
    cited = next((r["claims"] for r in reversed(records[since - 1:]) if r.get("outcome") == "answer" and r.get("claims")), [])
    return {"since": since, "cited": [{k: c[k] for k in ("doc_id", "pages", "quote")} for c in cited]}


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


def _wholes(names: dict[str, frozenset[str]]) -> frozenset[str]:
    """The whole products the names belong to (of the OMS2E the OMS2)."""
    family, products = {name.casefold(): f for name, f in asked._offerable().items()}, asked._products()
    return frozenset(products[f]["aliases"][0].casefold() for name in names if (f := family.get(name.casefold())) in products)


def _compared(before: str) -> frozenset[str]:
    """What a question that names several products leaves to compare another one with (那 OMS1 呢): each of them, and of a single
    model its whole product too. Empty for a question about one product."""
    before = asked.corrected(asked.half(before))
    return _meant(_products(before)) | _wholes(_products(before)) if asked.compares(before) else frozenset()


class Named(NamedTuple):
    """The products the customer has named, each as written first, the one named last at the end."""
    at: dict[str, list[int]]  # -> the numbers of the messages
    holds: dict[str, frozenset[str]]  # -> what each stands for; without those the customer has taken back (不是 EV，是 DEV)
    now: dict[str, frozenset[str]]  # the same, of the last message alone


def named(said: list[list[str]], words: str, state: dict) -> Named:
    """`said`: chat(). A product the customer agreed to counts as named by the message that agreed: in this one the name we offered; in
    an earlier one the name that was looked up and that we had offered (您是指 DEV 嗎), or that no message has."""
    taken = desk.accepts(words, state) and not re.match(r"\W*(?:no\b|不)", words, re.I)
    offered, at, stands, back, now = state["candidates"] if taken else (), {}, {}, set(), {}
    asks = [None, *(asked.spelling(looked[0]) if looked else None for _, *looked in said)]  # of the question before each message
    for n, (typed, *looked) in enumerate([*said, [words, *offered]], 1):
        offers = {x.casefold() for x in (offered if n > len(said) else asks[n - 1].names if asks[n - 1] and asks[n - 1].ask else ())}
        read = asked.read_reply(typed)
        down = read.down if read.names else frozenset()  # one name put in the place of another
        now = dict(sorted(_products(typed).items(), key=lambda x: x[0].casefold() not in down))
        for text in looked:
            now |= {name: what for name, what in _products(text).items() if name.casefold() in offers or not what <= _meant(stands | now) | _wholes(stands | now)}
        first = {name.casefold(): name for name in at}
        now = {first.get(name.casefold(), name): what for name, what in now.items()}
        for name, what in now.items():
            at[name], stands[name] = [*at.pop(name, []), n], what
            (back.add if name.casefold() in down else back.discard)(name)
    return Named(at, {name: stands[name] for name in at if name not in back}, {name: what for name, what in now.items() if name not in back})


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


_ONE_QUESTION = re.compile(r"這一?題|這個問題|這則|這句|\bthis (?:question|one)\b", re.I)
_AND_ON = re.compile(r"之後|以後|接下來|後面|往後|都|一律|開始|從這|其[他它餘]|\b(?:from (?:now|here) on|from this|starting|all|always|later|rest)\b", re.I)


def _for_one_question(text: str) -> bool:
    """A message that names a language for one question and says nothing of those after it. Not where it names two languages, or one in a
    sentence of its own (為什麼這題用英文回我？請用中文回答): that may be meant for all that follows."""
    said = [(x, m) for x in re.split(r"[。！!？?；;]|\.\s", text) if (m := [*re.finditer(asked._LANGUAGE, x, re.I)])]
    return len({one.lastgroup for _, m in said for one in m}) == 1 and all(_ONE_QUESTION.search(x) for x, _ in said) and not _AND_ON.search(text)


def _of_a_language(words: str, earlier: list[str], chat_: dict) -> list[tuple[str, bool]]:
    """The messages that name a language, this one (`words`) first, then `earlier` from the newest on, each with whether it holds for this one.
    An earlier one for one question alone does not, but while our ask-back about it waits, or where this message names a language too
    (一樣用英文: the rules may not know the words)."""
    names = lambda x: re.search(asked._LANGUAGE, asked.half(x), re.I)  # noqa: E731
    open_ = len(earlier) if names(words) else chat_.get("open", len(earlier)) if desk.asks_made(chat_.get("state")) else 0
    return [(x, n <= open_ or not _for_one_question(asked.half(x))) for n, x in enumerate((words, *reversed(earlier))) if names(x)]


def _wished(named_: list[tuple[str, bool]]) -> str | None:
    """The language the customer asked to be answered in last. `named_`: _of_a_language."""
    return next((want for x, holds in named_ if holds and (want := asked.language(x)[0] or asked.language_alone(asked.half(x)))), None)


NOT_WISHED, IN_A_LANGUAGE, BACK = "not the language asked for", "a language is asked for", "goes back"


def _stands(why: str | None) -> bool:
    """The first question is in order in all else: it is used where the second reply gives none that can be."""
    return why == NOT_WISHED or (why or "").startswith(BACK)


_AXIS = re.compile(r"第\s*([一二12])\s*軸|軸\s*([一二12])(?!\d)|(?<![A-Za-z])axis\s*([12])(?!\d)|(?<![A-Za-z0-9])M([12])(?![A-Za-z0-9])", re.I)


def _marks(text: str) -> tuple[set[str], set[str], set[str]]:
    """(the products of the text, its axes: 第二軸 and M2 are one, its numbers without their units, 05-18 and 0304h too)."""
    text = asked.corrected(asked.half(text))
    names, axes = _products(text), {"axis 1" if m[m.lastindex] in "一1" else "axis 2" for m in _AXIS.finditer(text)}
    numbers, words = _pieces(asked._models().sub(" ", _AXIS.sub(" ", text)))
    return {*_meant(names), *_wholes(names)}, axes, {n for n, _, _ in numbers} | {w.casefold() for w in words if w[0].isdigit()}


def _gone_back(question: str, words: str, chat_: dict) -> list[str]:
    """DEXRAG_BACKCHECK: what the question has from a message older than the one looked up last, and neither from that one, its reply nor
    this message; a product or an axis only where these have another one, else it still holds. It may be right (回到剛剛那台); the program cannot
    tell, so the model is asked to look once more."""
    said, last = chat_["said"], chat_["last"]
    at = next((n for n in reversed(range(len(said))) if said[n][1:] == [*(asked.about(last or "") or [last])]), None)
    if at is None:
        return []
    older, since = _marks("\n".join(x for m in said[:at] for x in m)), _marks("\n".join([*(x for m in said[at:] for x in m), chat_["latest"], words]))
    return sorted(x for n, mine in enumerate(_marks(question)) if since[n] or n == 2 for x in mine & older[n] - since[n])


def _placed(question: str, other: str, about: list[str], names: Named, before: str) -> tuple[str, str | None]:
    """(the question with the products it is about, None), or (the question, why it may not be looked up). `about`: what the model says
    the message is about; it decides, whichever was named last. Every product of the question is one the customer has named and not taken back."""
    got = _products(question)
    meant, now = _meant(got), _meant(names.now)
    beside = _compared(before) if now and other == "same" and now <= meant else frozenset()
    ours = _meant({name: what for name, what in names.holds.items() if what <= meant}) | beside
    subject = {name: names.holds[name] for name in about if name in names.holds}
    if strange := [name for name, what in got.items() if not what <= ours]:
        return question, f"product: {', '.join(strange)}, not {', '.join(names.holds) or 'none'}"
    if about != [NO_PRODUCT] and not subject or now and not now & (meant | _meant(subject)):  # taken back; or not what this message names
        return question, f"product: {', '.join(about)}, not {', '.join(names.now or names.holds)}"
    if (typo := asked.spelling(question)) and typo.ask or desk.unlisted(question):
        return question, None  # it names a product that is none of ours, or may be another one: the engine says so
    wholes = _wholes(got)
    left_out = [name for name, what in subject.items() if not (what <= meant or name.casefold() in _whole() and what & wholes)]
    if left_out and got and len(left_out) == len(subject) and not meant & (now | _wholes(subject)):
        return question, f"product: {', '.join(got)}, not {', '.join(subject)}"  # of an older message, and not what this one is about
    # not in the brackets the models of a series are put in (_models_beside)
    return f"{question} ({('、' if desk.asked_in(question) == 'zh' else ', ').join(left_out)})" if left_out else question, None


def check(question: str, other: str, about: list[str], words: str, chat_: dict, names: Named, state: dict, before: str) -> tuple[str, str | None]:
    """(the question to look up, why it may not be, or None). `words`: this message; `before`: the question that waits, or the last one.
    NOT_WISHED is given when everything else is in order: _read may use such a question after all."""
    customer = [typed for typed, *_ in chat_["said"]]
    if not question or len(question) > asked.LONGEST:
        return question, "empty" if not question else "too long"
    if other == "new" and desk._bare(question) != desk._bare(words) and desk._bare(question) in (desk._bare(x) for said in chat_["said"] for x in said):
        return question, "an old question called new"
    decided = reply_language.ANSWER_IN.get()  # DEXRAG_LANG: what the question is written in binds nothing
    wished = None if decided else _wished(_of_a_language(words, [x for who, x in chat_["rows"] if who == CUSTOMER], chat_))
    searched_only = "whole" in chat_  # DEXRAG_CHATWRITE: no reply is written from the question, so its language and its numbers bind nothing
    if not searched_only and not decided and desk.lang(question) not in (wished, desk.lang(before if asked.codes_only(words) else words)):
        return question, "another language"
    full, why = _placed(question, other, about, names, before)
    if why:
        return question, why
    if not searched_only and (left := _not_said(asked._models().sub(" ", asked.half(question)), [*customer, words], chat_["latest"])):
        return question, f"not in the chat: {left}"
    if (os.environ.get("DEXRAG_COMPLETE") == "1" and other == "same" and asked.compares(before) and not asked.compares(full)
            and names.now and not _meant(names.now) <= _meant(_products(before)) and asked.follow_up(words, before)):
        return question, "comparison lost"  # and lost again, the rules put the message beside the question before it
    if _asks_the_same_name(question, state):
        return question, "the same name asked for again"
    if len(full) > asked.LONGEST:
        return question, "too long"
    return full, NOT_WISHED if wished and desk.lang(question) != wished and not searched_only else None


def _something_to_look_up(words: str, names: Named) -> bool:
    """The message has a product (or accepts the one we offered), a number or a code in it: never one that asks nothing."""
    return bool(names.now or _products(words) or re.search(r"\d", asked.half(words))
                or any(len(w) > 1 and w.isupper() and w.casefold() not in asked._GREETING for w in _pieces(words)[1]))


def own_on(chat_: dict) -> bool:
    """DEXRAG_OWNWORDS, where the writing step reads the chat."""
    return os.environ.get("DEXRAG_OWNWORDS") == "1" and "whole" in chat_


def _shown(chat_: dict) -> list[int]:
    """The numbers of the customer's messages before the last one that the model is given."""
    n = len(chat_["said"])
    return list(range(n + 1 - sum(who == CUSTOMER for who, _ in chat_["rows"]), n + 1))


def _carried(got, chat_: dict) -> dict:
    """{"message": the number of the customer's message the last one goes on from, "words": what is asked there, "" where these are not words of
    that message}; {} for a new question, in `take` also when the model calls the last one new and chooses one all the same. Whatever it
    says here, its question is used or not as without it."""
    number = got.get("message") if isinstance(got, dict) else None
    if type(number) is not int or number not in _shown(chat_):
        return {}
    close = lambda text: re.sub(r"\s+", "", asked.half(text)).casefold()  # noqa: E731
    words = _one_line(str(got.get("words") or ""))
    return {"message": number, "words": words if close(words) in close(chat_["said"][number - 1][0]) else ""}


class Taken(NamedTuple):
    """One reply of the model, read."""
    kind: str
    other: str  # "none" of a message that asks nothing
    about: list[str]
    holds: list[dict]
    question: str = ""  # to look up; empty: nothing, or it is not understood
    why: str | None = None  # it is not used
    carries: dict = {}  # _carried
    understood: bool = True  # as the model says


def take(raw: str, words: str, chat_: dict, names: Named, first: Taken | None = None) -> Taken:
    """`first`: the reply before this one, which was not used."""
    got, state = json.loads(raw), chat_["state"] or {}
    kind, other, about, question = got["message_is"], got["other"], got["about"], _one_line(got["question"])
    if (kind not in KINDS or other not in ("same", "new") or not isinstance(got["understood"], bool) or not isinstance(got["holds"], list)
            or not isinstance(about, list) or not about or not set(about) <= {*names.at, NO_PRODUCT}):
        raise ValueError("not the form asked for")
    out = Taken(kind, other, about, got["holds"], carries=_carried(got.get("carries_on"), chat_) if own_on(chat_) and other == "same" else {})
    if kind == SMALL_TALK:
        why = None
        if question or first and first.question or _something_to_look_up(words, names):  # not of a message it has written a question for
            why = "none: there is something to look up"
        elif not reply_language.ANSWER_IN.get() and re.search(asked._LANGUAGE, words, re.I) and (not first or first.why != IN_A_LANGUAGE or asked.language(words)[0] or asked.language_alone(asked.half(words))):
            why = IN_A_LANGUAGE  # where no rule sees a wish, the model may stay with it
        return out._replace(other="none", why=why)
    if not got["understood"]:
        waits, out = chat_["asks"] and desk.asks_made(state), out._replace(understood=False)
        if "held" in chat_ and other == "same" and kind != REPLIES and desk._bare(question) not in ("", desk._bare(words), desk._bare(state.get("pending") or "")):
            full, left = check(question, other, about, words, chat_, names, state, state.get("pending") or chat_["last"] or "")
            if not left:  # it says what the message leaves out. A new question leaves nothing out, and is looked up as typed; what answers us is asked back again
                return out._replace(question=full)
        return out._replace(why=None if waits and other == "same" and not (first and _stands(first.why)) else "not understood")
    question, why = check(question, other, about, words, chat_, names, state, state.get("pending") or chat_["last"] or "")
    if not (first or why) and os.environ.get("DEXRAG_BACKCHECK") == "1" and (gone := _gone_back(question, words, chat_)):
        why = f"{BACK}: {', '.join(gone)}"  # said once: the second reply may keep it
    return out._replace(question=question, why=None if first and why == NOT_WISHED else why)  # it was told, or is right in all else


# --- DEXRAG_CHATWRITE: the writing step reads the chat (worker) ---------------------------------------------------------
LEAST_REPLY = 2000  # tokens kept for the reply; the longest of the 1,207 of host run 8 has about 1,611
SPARE = 1.15  # on the count of the chat: a reply that is mostly a table can have so many more tokens than counted, the passages have not
_WEIGHTS = ((re.compile(r"[A-Za-z]{1,6}"), 0.9), (re.compile(r"\d"), 1.2), (re.compile(r"[\u3400-\u9fff]"), 0.85),
            (re.compile(r"[^\sA-Za-z\d\u3400-\u9fff]"), 1.06), (re.compile(r"\n"), 0.9))


def tokens(text: str) -> float:
    """About how many tokens of the answer model a request has: 0 to 13 % more than it had in each of the 200 of the trial of 2026-12-25."""
    return sum(weight * len(rx.findall(text)) for rx, weight in _WEIGHTS)


class Talk:
    """The chat behind an answer: the model is given what the customer saw. `note`: the record's, turn.read; `asks`: the question it made
    of the chat, None where that is not used. `own`: the customer's message the latest one goes on from, "" for none (DEXRAG_OWNWORDS).
    `cited`: where the answer that this message goes on from was cited (keep), [] for a new question."""

    def __init__(self, whole_: dict, note: dict, asks: str | None = None, cited: list[dict] = ()):
        self.cited = [*cited] if asks and (note or {}).get("other") == "same" else []
        self.before = [(str(typed), str(shown)) for typed, shown in whole_["before"]]
        self.latest, self.note = str(whole_["latest"]), note
        self.reading, self.own = "\n\n" + (READING_SEARCH if os.environ.get("DEXRAG_READSEARCH") == "1" else READING).format(asks) if asks else "", ""
        if asks and (carries := (note or {}).get("carries_on")):
            self.own, words = _one_line(self.before[carries["message"] - 1][0]), carries["words"]
            self.reading = "\n\n" + READING_OWN.format(asks, self.own, f"\nWhat is asked there, and here again: {words}" if words else "")

    def own_words(self, question: str) -> str:
        """What is searched with beside `question`: the message the latest one goes on from and the latest one, as typed. Their products are those of
        `question`, which the understanding step has chosen: another one is taken out, and one that they do not name stands first."""
        text, meant = asked.corrected(asked.half(f"{self.own} {self.latest}")), _products(question)
        text = asked._models().sub(lambda m: m[0] if _meant(_products(m[0])) & _meant(meant) else " ", text)
        return _one_line(" ".join([*(name for name, what in meant.items() if not what & _meant(_products(text))), text]))

    def typed(self) -> str:
        """The customer's messages, the latest one last. Two line ends: no number takes its unit from the next message."""
        return "\n\n".join([*(typed for typed, _ in self.before), self.latest])

    def has_typed(self, objects: list[str]) -> bool:
        """Whether the customer typed one of `objects` (1601h), also by its digits alone (那 1601 呢): a number that means something else then
        counts too, and the reply is the one without DEXRAG_KEEP."""
        return any(re.search(rf"(?<!\d){k.removesuffix('h')}(?!\d)", asked.half(self.typed()), re.I) for k in objects)

    def lends(self, question: str) -> str:
        """Where a number or a name of the answer to `question` may come from beside its quote: the latest message, and the question that was
        searched with, without what the customer never typed. A number of an older message that the question has left behind belongs to
        what was asked then, another product or another item: the answer may not take it for a value of this one."""
        import mvp4
        return self.latest + "\n\n" + mvp4.also_in(question, self.typed())

    def text(self, room: float, reading: bool = True) -> tuple[str, dict]:
        """(the chat in `room` tokens, {"replies", "messages"}: how many were left out). Our own replies go first, the oldest before the others; a
        message of the customer is whole or, when all of them together are too long, left out with the older ones, and the reply says so (desk.layout)."""
        no_reply, blocks, first = "(This reply is left out here.)", [], 0
        say = lambda typed, shown: f"Customer:\n{typed}\n\nService:\n{shown}"  # noqa: E731
        last = self.latest + (self.reading if reading else "")
        room -= tokens(last) + 60  # the lines around it
        sizes = [tokens(say(typed, no_reply) + "\n\n") for typed, _ in self.before]
        while first < len(sizes) and sum(sizes[first:]) > room:
            first += 1
        room -= sum(sizes[first:])
        for typed, shown in reversed(self.before[first:]):
            fits = tokens(shown) <= room
            room = room - tokens(shown) if fits else 0  # none older than one that is left out
            blocks.insert(0, say(typed, shown if fits else no_reply))
        gone = [f"(The first {first} messages of this chat are left out here.)"] if first else []
        return ("Chat so far:\n\n" + "\n\n".join(gone + blocks) + f"\n\nQuestion (the customer's latest message):\n{last}",
                {"replies": sum(b.endswith("\n" + no_reply) for b in blocks), "messages": first})

    def put_in(self, make, limit: int, reading: bool = True) -> tuple[list[dict], int, dict]:
        """(the request `make` builds around the chat, the tokens its reply may have, what was left out), all of it within the model's window.
        `reading`: with ours under it, for whoever writes the answer."""
        room = MAX_MODEL_LEN - sum(tokens(m["content"]) for m in make(""))
        text, left = self.text((room - LEAST_REPLY) / SPARE, reading)
        return make(text), max(LEAST_REPLY, min(limit, int(room - SPARE * tokens(text)))), left


def talk(req: dict, note: dict | None, asks: str | None = None) -> Talk | None:
    try:
        return Talk(req["chat"]["whole"], note, asks, (req["chat"].get("keep") or {}).get("cited", ())) if note is not None and "whole" in req["chat"] else None
    except Exception:  # noqa: BLE001 — as read: a chat that cannot be read is none
        return None


def in_reply_language(question: str, req: dict) -> str:
    """The question to look up, marked with the language of the reply where its own is another one (as asked.follow_up): the one the customer
    asked for last, else that of this message, or of the question before it when this one is only a code or a number."""
    chat_, words = req["chat"], _one_line(req["question"])
    named_ = _of_a_language(words, [typed for typed, *_ in chat_["said"]], chat_)
    wished = _wished(named_)
    own = not asked.codes_only(words) and re.search(r"[^\W\d_]", words)
    if "held" in chat_ and not wished and not (named_ and not named_[0][1]):  # not where the newest word on a language was for one question
        typed = {desk.lang(x) for x in (words, *(said[0] for said in chat_["said"])) if not asked.codes_only(x) and re.search(r"[^\W\d_]", x)}
        if typed and desk.lang(question) not in typed:
            return question  # a language the customer has never typed can only come from a wish
    want = wished or desk.lang(words if own else (chat_["state"] or {}).get("pending") or chat_["last"] or "")
    return question if desk.lang(question) == want else f"{asked.plain(question)}（{'請用' if wished else '以'}{asked._IN[want]}回答）"


def recorded(note: dict, reply: dict) -> dict:
    """The note without the line 您要查的是：… where the reply gives what a manual prints: it names the question that was searched with, and the
    answer was written for the customer's own words. Without an answer it tells the customer what was looked for."""
    return {k: v for k, v in note.items() if k != "line"} if reply.get("status") == "answer" or reply.get("route") == "hr_handoff" else note


def _spoken_of(newest_read: dict, names: Named) -> list[str]:
    """The products the chat is about now: those of the newest reading (held), or one that was named after it; without a reading the one named last."""
    newest = max((names.at[name][-1] for name in names.holds), default=0)
    since = [name for name in names.holds if names.at[name][-1] == newest > newest_read.get("message", 0)]
    return since or [name for name in newest_read.get("about", ()) if name in names.holds]


# a bus that is none of the router's protocols; who types 485 alone means RS-485
_OTHER_BUS = re.compile(rf"{asked._WIRE}|(?<![A-Za-z])ECAT(?![A-Za-z])|(?<![A-Za-z0-9.])(?:485|422|232)(?![A-Za-z0-9.])", re.I)
_DENIES = re.compile(r"[不沒没無无非未別别]|\b(?:not?|never|without|instead of|rather than|cannot)\b|n['’]t\b", re.I)


def _under(question: str, about: list[str], words: str, chat_: dict, names: Named) -> str:
    """DEXRAG_KEEP: the question of a message that goes on, with the protocol manual the customer named last put behind it, where neither the question nor
    the reading has a product or a protocol. Not one named before a product, nor before the newest question that was read as a new one. The message that
    named a bus last decides: another bus, or a denial, which may be of the protocol (我們沒有用 CANopen), leaves the question as it is."""
    import scope
    route = asked._router().route
    if "keep" not in chat_ or about != [NO_PRODUCT] or route(question) or _OTHER_BUS.search(asked.half(question)):
        return question
    since = max([chat_["keep"]["since"], *(names.at[name][-1] + 1 for name in names.holds)])
    typed = [asked.half(x) for x in (*(said[0] for said in chat_["said"]), words)][since - 1:]
    last = next((x for x in reversed(typed) if _OTHER_BUS.search(x) or scope.PROTOCOL_FAMILIES & {*route(x)}), "")
    if not last or _OTHER_BUS.search(last) or _DENIES.search(last):
        return question
    names_ = [asked._products()[f]["aliases"][0] for f in route(last) if f in scope.PROTOCOL_FAMILIES]
    return f"{question} ({('、' if desk.lang(question) == 'zh' else ', ').join(names_)})"


# --- the step (worker) ------------------------------------------------------------------------------------------------
AGAIN = {  # what the model is told when its reply is not used, by the reason before the colon
    "empty": "Write the question.", "too long": "Write one short question.",
    "an old question called new": "It is an older question of the customer. Write what the last message asks.",
    "another language": "Write it in the language the customer asked to be answered in, or else in that of the last message.",
    NOT_WISHED: "The customer has asked to be answered in the other language. Write the question in that one, unless the customer has taken this back.",
    "product": "Every product in \"question\" is one the customer has named and has not taken back, as the customer wrote it. "
               "\"about\" has the product the last message names, or else the one it goes on about, and \"question\" names the same.",
    "comparison lost": "The question before compared products, and the last message brings in another one: write the whole comparison again, with every product.",
    "not in the chat": "Write each number, unit, code and name exactly as it stands in the customer's messages or in the latest reply of the service, and add none.",
    "the same name asked for again": "The customer has replied about that name. Write the question as this reply leaves it.",
    "not understood": "Read the whole chat once more: a short message usually leaves out what was spoken of just before.",
    "none": "The last message has a product, a number or a code in it, or asks something: there is something to look up.",
    BACK: "It stands in an older message of the customer, and neither in the LAST message nor in the question looked up before it: {}\n"
          "When the LAST message goes back to it, in any words, keep it. Otherwise it goes on from the question before it.",
    IN_A_LANGUAGE: "The last message speaks of a language. When the customer wants the replies in it, write the open question again in that language, all of it."}


def _again(why: str, last: str) -> str:
    """What the model is told of its first reply. `last`: the question looked up last."""
    reason, more = why.split(":")[0], AGAIN[why.split(":")[0]]
    if reason == BACK:
        return f"Look at this once more before it is used ({why}). {more.format(asked.plain(last))} Output the JSON object again."
    return f"This cannot be used ({why}). {more} Output the JSON object again."


def shape(names: Named, numbers: list[int] | None = None) -> dict:
    """The form of the reply for this chat, written in this order. `numbers` (DEXRAG_OWNWORDS): the messages the last one may go on from."""
    text = {"type": "string"}
    holds = {"type": "object", "additionalProperties": False, "required": ["said", "from"], "properties": {"said": text, "from": {"type": "integer"}}}
    fields = {"message_is": text | {"enum": KINDS}, "other": text | {"enum": ["same", "new"]},
              "about": {"type": "array", "minItems": 1, "maxItems": 4, "items": text | {"enum": [*names.at, NO_PRODUCT]}},
              "holds": {"type": "array", "maxItems": 6, "items": holds}, "understood": {"type": "boolean"}, "question": text}
    if numbers is not None:
        carries = {"message": {"type": "integer", "enum": [0, *numbers]}, "words": text}
        question = fields.pop("question")
        fields |= {"carries_on": {"type": "object", "additionalProperties": False, "required": list(carries), "properties": carries}, "question": question}
    return {"type": "object", "additionalProperties": False, "required": list(fields), "properties": fields}


def given(chat_: dict, words: str, names: Named) -> list[dict]:
    """What the model is given: the messages of the customer with their numbers, and the products named in them, found by the program."""
    n = len(chat_["said"]) - sum(who == CUSTOMER for who, _ in chat_["rows"])  # those too old to be shown keep their numbers
    lines = [f"{who} {(n := n + 1)}: {said}" if who == CUSTOMER else f"{who}: {said}" for who, said in chat_["rows"]]
    products = "; ".join(f"{name} (message {', '.join(map(str, at))})" for name, at in names.at.items())
    lines += [f"{CUSTOMER} {n + 1} (the LAST message): {words}", "", "Products the customer has named: " + (f"{products}. Named last: {[*names.at][-1]}." if products else "none.")]
    if "now" in chat_ and not names.now and (about := _spoken_of(chat_["now"], names)):  # DEXRAG_NOWABOUT; not beside a product of this message
        lines.append(f"Before the LAST message the service took the chat to be about: {', '.join(about)}.")
    system = PROMPT.read_text("utf-8")
    if own_on(chat_):
        system = system.replace('\n6. "question"', "\n" + PROMPT_OWN.read_text("utf-8").strip() + '\n7. "question"')
        lines.append(f"Messages of the customer the LAST one may go on from: {', '.join(map(str, _shown(chat_))) or 'none'}; 0: it is a new question.")
    return [{"role": "system", "content": system}, {"role": "user", "content": "\n".join(lines)}]


def call(engine, words: str, messages: list[dict], schema: dict, timeout: float, max_tokens: int = MAX_TOKENS) -> str:
    if timeout <= 0:
        raise TimeoutError("no time left before the answer")
    return engine.call_llm(words, messages, schema=schema, max_tokens=max_tokens, timeout=timeout)


def read(req: dict, engine) -> Read:
    """`note` says what happened: used, or `why` not (a check in words, or the class of an exception); `first`: the reply of the
    model that did not pass, where it was asked twice; `second`: why the second was not used, where the first one was."""
    if not req.get("chat"):
        return Read()
    note = {"used": False}
    try:
        got = _read(req["question"].strip(), req["chat"], req.get("state"), engine, note, req.get("deadline"))
    except Exception as e:  # noqa: BLE001 — whatever fails, the turn is read by the rules
        got = Read(note=note | {"why": type(e).__name__})
    if not got.question and isinstance(req["chat"], dict) and req["chat"].get("person"):  # DEXRAG_HELD: the web process hands it to one
        return got._replace(reply={"status": "person"})
    return got


def _of_the_same(first: Taken, again: Taken, words: str, chat_: dict, names: Named, state: dict, before: str) -> Taken | None:
    """DEXRAG_HELD: the message as typed, about the product spoken of, where the model twice says that it understands nothing and that there is no
    product, and the chat has one: a message without a model is about the one before (operator 2026-12-25). None: not so, or it does not pass.
    DEXRAG_KEEP: or about the protocol manual spoken of; and the message goes on, whatever the model called it."""
    lost = all(x.why == "not understood" and x.about == [NO_PRODUCT] for x in (first, again))
    if "held" not in chat_ or not lost or names.now:
        return None
    asks = _under(words, [NO_PRODUCT], words, chat_, names)
    about = [NO_PRODUCT] if asks != words else _spoken_of(chat_["held"], names)
    if not about:
        return None
    question, why = check(asks, "same", about, words, chat_, names, state, before)
    return None if why else again._replace(about=about, question=question, **({"other": "same"} if "keep" in chat_ else {}))


def _read(typed: str, chat_: dict, sent: dict | None, engine, note: dict, deadline: float | None = None) -> Read:
    """`deadline`: the web side's, wall clock. Two whole calls and the longest answer do not fit in it (deploy/config.py budget_s),
    so the second call has the time that is left."""
    from demo import server
    state, words = chat_["state"] or {}, _one_line(typed)
    waiting, last = state.get("pending") or "", chat_["last"] or ""
    if why := _put_in((waiting, last, typed), typed, sent):
        return Read(note=note | {"why": why})
    names = named(chat_["said"], words, state)
    if chat_.get("person") and not names.holds:
        return Read(note=note | {"why": "a person"})
    messages, schema = given(chat_, words, names), shape(names, _shown(chat_) if own_on(chat_) else None)
    more = {"max_tokens": MAX_TOKENS + OWN_TOKENS} if own_on(chat_) else {}

    def reply(first: Taken | None = None) -> Taken:
        t0 = time.perf_counter()
        left = deadline - time.time() - ANSWER_S if first and deadline is not None else TIMEOUT_S
        try:
            note["said"] = call(engine, words, messages, schema, min(TIMEOUT_S, left), **more)
        finally:
            note["s"] = round(note.get("s", 0) + time.perf_counter() - t0, 3)
        return take(note["said"], words, chat_, names, first)

    got = reply()
    if why := got.why:
        note["first"] = {"said": note["said"], "why": why}
        messages += [{"role": "assistant", "content": note["said"]},
                     {"role": "user", "content": _again(why, last)}]
        try:
            again = reply(got)
        except Exception as e:  # noqa: BLE001 — only a first question that can be used outlives it
            if not _stands(why):
                raise
            again = got._replace(why=type(e).__name__)
        if not again.why:
            got = again
        elif _stands(why):  # that was all there was to say of the first: it is used
            note["second"] = again.why
        elif (same := _of_the_same(got, again, words, chat_, names, state, waiting or last)):
            got = same
        else:
            return Read(note=note | {"why": again.why})
    question = _under(got.question, got.about, words, chat_, names) if got.question and got.other == "same" else got.question
    if chat_.get("person") and not (question and got.kind == "asks" and got.understood and {*got.about} - {NO_PRODUCT}):
        return Read(note=note | {"why": "a person", "message_is": got.kind})
    note |= {"used": True, "other": got.other, "message_is": got.kind, "about": got.about, "holds": got.holds} | ({"carries_on": got.carries} if got.carries else {})
    if not question:
        waits = chat_["asks"] and desk.asks_made(state)
        if chat_.get("wish") and got.kind == SMALL_TALK and not waits:  # DEXRAG_LANG
            question = asked.plain(last)
            return Read(question=question, note=note | {"heard": [typed, question]}) if last else Read(reply=desk.front_reply("language", words), note=note)
        if waits and not chat_.get("wish") and "held" in chat_ and got.kind == SMALL_TALK and (says := asked.read_reply(words)).clear and not says.no:  # not 不知道, 沒有
            return Read(reply=desk.front_reply("nothing", words, None, {"last": last}) | {"state": state}, note=note)  # it waits on
        return Read(reply=server.asked_again(state, engine) if waits else desk.front_reply("nothing", words, None, {"last": last}), note=note)
    heard = [x for x in (typed, waiting, last if got.other == "same" else "", question) if x]  # what the safety sentence is decided on (desk.warned)
    note["heard"] = list(dict.fromkeys(heard))
    if desk._bare(question) != desk._bare(words) and reply_language.ANSWER_IN.get() in (None, desk.asked_in(question)):
        note["line"] = LINE[desk.lang(question)] + question
    return Read(question=question, state=state if got.other == "same" and state else None, note=note)
