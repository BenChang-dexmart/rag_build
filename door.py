"""What a message is, before anything else is decided on it: an accident, a wish for one of our people, or something for the manuals
(DEXRAG_DOOR=1; docs/briefs/2026-12-25/fix14-spec.md, part 甲). One short model call reads the whole chat, in the web process and past the
worker's queue, so a worker that is busy or down does not hold up the reply to an accident. Loads no engine module.

given(...): the request. ask(...): the call, begun. read(...): its label, when it is there; never raises. What follows from the label, from none,
and from one that comes while the message is looked up, is deploy/app.py's: with a hazard word and no label the message is an accident, as
without the switch."""
from __future__ import annotations

import concurrent.futures
import json
import os
import re
import time
import unicodedata
import urllib.request
from pathlib import Path

import desk
import turn

PROMPT = Path(__file__).resolve().parent / "llm1_prompts" / "flow" / "door_system.txt"
KINDS = ("accident", "person", "lookup")
FIXED = ("hello", "thanks", "confirmed", "translate", "about", "nomodel")  # desk.front: a whole message of such words needs no reading
HURRY_S, CALM_S = 3.5, 8  # 30 calls of host run 12: half within 0.8 s, one right "lookup" after 2.53; with a hazard word the customer waits for the safety sentence; without one, for the call to come through
LATE_S = 60  # of a call that goes on while the message is looked up; one in 156 took longer than CALM_S (host run 10)
CHARS, MAX_TOKENS = 6000, 16  # the length of what is read decides the seconds
TEMPLATE = {"enable_thinking": False}  # llm1_host.MODELS of the service's model, an engine module (test_door.py compares them)
SCHEMA = {"type": "object", "additionalProperties": False, "required": ["is"], "properties": {"is": {"type": "string", "enum": list(KINDS)}}}
_CALLS = concurrent.futures.ThreadPoolExecutor(40, thread_name_prefix="door")  # as many as the web process answers at once (starlette's threads):
# one call each, so a slow one, which keeps its place while it is waited for, takes none from another customer


def given(records: list[dict], latest: str) -> list[dict]:
    """`records`: the conversation's, the oldest first. Of a long chat our own replies go first, then the customer's messages, the oldest first."""
    latest = turn._one_line(latest)[:CHARS]
    rows = [(f"Customer: {turn._one_line(r['question'])}", f"Service: {turn._service(r)}") for r in records]
    room, typed, replies = CHARS - len(latest), [], []
    for said, into in ((0, typed), (1, replies)):
        for row in reversed(rows):
            if len(row[said]) > room:
                room = 0  # none older than one that is left out
                break
            room -= len(row[said])
            into.insert(0, row[said])
    typed, replies = [""] * (len(rows) - len(typed)) + typed, [""] * (len(rows) - len(replies)) + replies
    chat = [line for pair in zip(typed, replies) for line in pair if line] or ["(none)"]
    return [{"role": "system", "content": PROMPT.read_text("utf-8")},
            {"role": "user", "content": "\n".join(["Chat so far:", *chat, "", "The customer's LAST message:", latest])}]


def call(model: str, messages: list[dict], timeout: float, schema: dict = SCHEMA, max_tokens: int = MAX_TOKENS) -> str:
    """As DemoEngine.call_llm (demo/server.py), the same port. `schema`, `max_tokens`: of wish.py."""
    url = (os.environ.get("DEMO_LLM_URL") or "http://127.0.0.1:8000").rstrip("/")
    payload = {"model": model, "messages": messages, "temperature": 0, "seed": 0, "max_tokens": max_tokens, "chat_template_kwargs": TEMPLATE,
               "response_format": {"type": "json_schema", "json_schema": {"name": "door", "schema": schema}}}
    req = urllib.request.Request(f"{url}/v1/chat/completions", data=json.dumps(payload).encode("utf-8"), headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))["choices"][0]["message"]["content"]


def ask(model: str, records: list[dict], latest: str, limit: float) -> concurrent.futures.Future:
    """The call, begun. It belongs to the request that asks, which looks at it with read(...) as often as it wants: when the customer has waited long
    enough, and once more before the reply is sent. `limit`: the seconds it has in all, the wait for a place among them; it ends by itself."""
    t0 = time.perf_counter()

    def run() -> dict:
        note = {"said": None}
        try:
            left = limit - (time.perf_counter() - t0)
            if left <= 0:
                raise TimeoutError("no place in time")
            said = json.loads(call(model, given(records, latest), left))["is"]
            note = {"said": KINDS[KINDS.index(said)]}
        except Exception as e:  # noqa: BLE001 — whatever fails, the message goes the way it goes without the switch
            note["why"] = type(e).__name__
        return note | {"s": round(time.perf_counter() - t0, 3)}
    return _CALLS.submit(run)


def read(job: concurrent.futures.Future, seconds: float) -> dict | None:
    """{"said": the label, or None with `why`; "s"}, for the record too; None: it is still running after `seconds`. A label is never lost between
    two looks: what one of them does not see is there for the next."""
    try:
        return job.result(seconds)
    except concurrent.futures.TimeoutError:
        return None


# a day, an hour, a waiting time, a telephone number: numbers of an arrangement, not of a machine
_ARRANGED = re.compile(r"\d{1,2}\s*:\s*\d{2}(?!\d)|(?<![\d/])\d{1,2}\s*/\s*\d{1,2}(?![\d/])|"
                       r"\d+\s*(?:點|時(?!間)|天|日|個?月|[週周]|個?禮拜|個?星期|個?小時|(?:[ap]\.?m|o'?clock|(?:day|week|month|hour)s?)\b)|"
                       r"\d{1,2}\s*號(?=\s*(?:$|[^\w\s]|[早上中下晚可方來見到或和前後以]))|"
                       r"(?<![\w-])(?:\+\d{1,3}[\s-]?|0)\d[\d\s-]{6,}\d(?![\w-])|(?:分機|\bext(?:ension)?\.?)\s*\d+", re.I)


def about_a_machine(text: str) -> bool:
    """The message has a product, a number or a code in it: a manual may have the answer, whoever is asked for."""
    rest = _ARRANGED.sub(" ", unicodedata.normalize("NFKC", text))
    return bool(re.search(r"\d", rest) or desk.models(rest, listed=True))
