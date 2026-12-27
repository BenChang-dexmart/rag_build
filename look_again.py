"""DEXRAG_LOOKAGAIN (docs/briefs/2026-12-25/fix14-spec.md, 乙): a reply that starts with "insufficient" is asked for once more, over the
same passages, in another form: the passages first and the question last, and in the reply the lines that speak to it, then the
sentences with their quotes, and only then whether there is an answer. The checks are those of the first reply (mvp4.answer), and a quote
must stand in one of the lines the model has just listed. The sentences that are left go out only when one more, very short call, which sees them
beside what the customer wrote, says that they answer this question (fix14c-spec.md, 乙). Else the first reply stands, whatever happened here.

on, wanted: when it is asked. run: the call. confirm: the short one. DEADLINE: the web side's for this request, set by deploy/worker.py; no call that would pass it."""
from __future__ import annotations

import contextvars
import json
import os
import time

DEADLINE: contextvars.ContextVar[float | None] = contextvars.ContextVar("look_again_deadline", default=None)  # wall clock
TIMEOUT_S = 60  # of the call; a first reply that found nothing took 5 s at the median and 23 s at most (host run 8)
LEAST_S = 15  # with less time than this it is not begun
AFTER_S = 30  # kept free for the controller, which reads the reply next
LINES = 6
CONFIRM_S, CONFIRM_TOKENS = 10, 16  # of the short call; not measured yet, the call of door.py (the same form) takes longer than 8 s in one of 156
YES = "yes"
CONFIRM = {"type": "object", "additionalProperties": False, "required": ["answered"],
           "properties": {"answered": {"type": "string", "enum": [YES, "something else", "other conditions", "not clear"]}}}


def on() -> bool:
    return os.environ.get("DEXRAG_LOOKAGAIN") == "1"


def wanted(raw: str | None) -> bool:
    """The first reply says that the passages have no answer. One that has an answer, and one that cannot be read, stays as it is."""
    try:
        return on() and json.loads(raw)["status"] == "insufficient"
    except (ValueError, KeyError, TypeError):
        return False


def schema(compare: bool = False) -> dict:
    """The form, written in this order. compare: mvp4.CHAT_SCHEMA's field, of an answer written from a chat."""
    import mvp4
    text = {"type": "string"}

    def each(n: int, **fields) -> dict:
        return {"type": "array", "maxItems": n, "items": {"type": "object", "additionalProperties": False, "required": list(fields), "properties": fields}}
    fields = {"lines": each(LINES, passage={"type": "integer"}, line=text),
              "claims": each(mvp4.SCHEMA["properties"]["claims"]["maxItems"], passage={"type": "integer"}, quote=text, text=text),
              **({"compared": mvp4.CHAT_SCHEMA["properties"]["compared"]} if compare else {}),
              "status": mvp4.SCHEMA["properties"]["status"]}
    return {"type": "object", "additionalProperties": False, "required": list(fields), "properties": fields}


def messages(question: str, chunks: list[dict], chat: str | None = None, compare: bool = False) -> list[dict]:
    """What mvp4.messages gives, the other way round: the passages, then the question or the chat."""
    import asked
    import mvp4
    name = "Traditional Chinese" if mvp4.lang(question) == "zh" else "English"
    system = (mvp4.PROMPTS / "lookagain_system.txt").read_text("utf-8").replace("{{LANG_NAME}}", name) + mvp4.one_language(name)
    if compare:
        system += "\n" + (mvp4.PROMPTS / "lookagain_compared.txt").read_text("utf-8")
    passages = "\n\n".join(mvp4.block(i, c) for i, c in enumerate(chunks, 1))
    asks = f"Question:\n{asked.plain(question)}{mvp4.told(question)}" if chat is None else mvp4.asked_from(chat)
    return [{"role": "system", "content": system + (mvp4.SCREENSHOT if mvp4.evctx() else "")},
            {"role": "user", "content": f"Evidence passages:\n{passages}\n\n{asks}\n"}]


def request(question: str, chunks: list[dict], chat=None) -> dict:
    """The call: messages, schema, max_tokens; "left_out" of turn.Talk.put_in with a chat."""
    import mvp4
    import turn
    compare = chat is not None and mvp4.complete_on()
    form, limit = schema(compare), mvp4.MAX_TOKENS
    if chat is None:
        said = messages(question, chunks)
        return {"messages": said, "schema": form, "max_tokens": min(limit, int(turn.MAX_MODEL_LEN - sum(turn.tokens(m["content"]) for m in said)))}
    said, limit, left = chat.put_in(lambda text: messages(question, chunks, text, compare), limit)
    return {"messages": said, "schema": form, "max_tokens": limit, "left_out": left}


def listed(raw: str) -> tuple[str, int]:
    """(the reply with only the claims whose quote stands in a line it has listed of the same passage, how many were left out)."""
    import mvp4
    said = json.loads(raw)
    ws = mvp4.mvp_index.ws
    own = [c for c in said["claims"] if any(x["passage"] == c["passage"] and mvp4.has(ws(c["quote"]), ws(x["line"])) for x in said["lines"])]
    gone = len(said["claims"]) - len(own)
    return (json.dumps(said | {"claims": own}, ensure_ascii=False) if gone else raw), gone


def placed(claim: dict, chunk: dict) -> list[str]:
    """What stands under a sentence: the title of its section, the header row of the table the quote is from, where its passage has them, and the
    quote, or the whole row it is a part of. A quote that stands under more than one header, or in a table and outside one, gets none."""
    import re

    import mvp4
    import retrieve
    ws, lines, head, rows = mvp4.mvp_index.ws, chunk["text"].split("\n"), [], []  # rows: (the header lines over it, the line, its readings)
    if chunk["chunk_id"].startswith("L"):  # mvp4.passage: the header, a second one of some, the row; no line of dashes
        *head, row = [x for x in lines if x.startswith("|")]
        rows = [(head, row)]
    else:
        for line, below in zip(lines, [*lines[1:], ""]):
            if not line.startswith("|"):
                head = []
            elif mvp4.TABLE_SEPARATOR.match(line):
                continue
            elif mvp4.TABLE_SEPARATOR.match(below):
                head = [line]
                continue
            rows.append((head, line))
    found = []
    for part in filter(None, map(ws, re.split(r"\n|\\n", retrieve.opened(claim["quote"])))):
        found += [x for x in rows if any(mvp4._bounded(part, ws(r)) for r in retrieve.with_printed(x[1]).split(retrieve.READING_SEP))]
    head = found[0][0] if len({tuple(h) for h, _ in found}) == 1 else []
    line = found[0][1] if head and len({x for _, x in found}) == 1 else claim["quote"]
    title = mvp4.shown_section(chunk.get("section_title") or "")
    return [*([f"Section of the manual: {title}"] if title else []), *(f"Column names: {h}" for h in head), f"The manual's line: {line}"]


def confirm_request(question: str, claims: list[dict], chunks: list[dict], chat=None) -> dict:
    """The short call: what the customer wrote (the chat without our reading of it), and the sentences as they would go out, with their quotes and
    where these stand."""
    import asked
    import mvp4
    system = (mvp4.PROMPTS / "lookagain_confirm.txt").read_text("utf-8")
    sentences = "\n\n".join("\n   ".join([f"{i}. {c['text']}", *placed(c, chunks[c["passage"] - 1])]) for i, c in enumerate(claims, 1))

    def make(asks: str) -> list[dict]:
        return [{"role": "system", "content": system}, {"role": "user", "content": f"{asks}\n\nSentences of the reply:\n{sentences}\n"}]
    return {"messages": make(f"Question:\n{asked.plain(question)}") if chat is None else chat.put_in(make, 0, reading=False)[0],
            "schema": CONFIRM, "max_tokens": CONFIRM_TOKENS}


def confirm(engine, question: str, claims: list[dict], chunks: list[dict], chat=None) -> dict:
    """{"said": the choice of the model, or None with `why`; "s"}, for the record."""
    t0, end, note = time.perf_counter(), DEADLINE.get(), {"said": None}
    try:
        timeout = CONFIRM_S if end is None else min(CONFIRM_S, end - time.time() - AFTER_S)
        if timeout <= 0:
            raise TimeoutError("no time left")
        note["said"] = json.loads(engine.call_llm(question, **confirm_request(question, claims, chunks, chat), timeout=timeout))["answered"]
    except Exception as exc:  # noqa: BLE001 — not confirmed
        note["why"] = type(exc).__name__
    return note | {"s": round(time.perf_counter() - t0, 4)}


def run(engine, q: dict, chunks: list[dict], chat=None) -> tuple[dict | None, str | None, dict]:
    """(the answer of the second reply or None, the reply it was read from, the trace entry)."""
    import mvp4
    import turn
    t0, note, ans, raw = time.perf_counter(), {"used": False}, None, None
    try:
        call = request(q["question"], chunks, chat)
        left_out, end = call.pop("left_out", None), DEADLINE.get()
        timeout = TIMEOUT_S if end is None else min(TIMEOUT_S, end - time.time() - AFTER_S - CONFIRM_S)
        if timeout < LEAST_S or call["max_tokens"] < turn.LEAST_REPLY:
            return None, None, note | {"why": "no time left" if timeout < LEAST_S else "too long"}
        note["raw"] = engine.call_llm(q["question"], **call, timeout=timeout)
        raw, gone = listed(note["raw"])
        if gone:
            note["not in its lines"] = gone
        ans = mvp4.answer(q, {"text": raw}, chunks)
        if ans["status"] == "answer":
            note["confirm"] = confirm(engine, q["question"], ans["claims"], chunks, chat)
            note["used"] = note["confirm"]["said"] == YES
            if note["used"] and chat is not None:
                chat.note["left_out"] = left_out
        else:
            note["dropped"] = [{k: d.get(k) for k in ("reason", "passage", "text", "quote")} for d in ans["dropped"]]
    except Exception as exc:  # noqa: BLE001 — a timeout, a refused request, a reply that does not read: the first reply stands
        note["error"] = type(exc).__name__
    note["s"] = round(time.perf_counter() - t0, 4)
    return (ans if note["used"] else None), raw, note
