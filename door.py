"""What a message is, before anything else is decided on it: an accident, a wish for one of our people, or something for the manuals
(DEXRAG_DOOR=1; docs/briefs/2026-12-25/fix14-spec.md, part 甲). One short model call reads the whole chat, in the web process and past the
worker's queue, so a worker that is busy or down does not hold up the reply to an accident. Loads no engine module.

given(...): the request. read(...): the call, within one time limit for all of it; never raises. What follows from the label, and from none,
is deploy/app.py's: with a hazard word and no label the message is an accident, as without the switch."""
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
HURRY_S, CALM_S = 2.5, 8  # with a hazard word the customer waits for the safety sentence; without one, for the call to come through
CHARS, MAX_TOKENS = 6000, 16  # the length of what is read decides the seconds
TEMPLATE = {"enable_thinking": False}  # llm1_host.MODELS of the service's model, an engine module (test_door.py compares them)
SCHEMA = {"type": "object", "additionalProperties": False, "required": ["is"], "properties": {"is": {"type": "string", "enum": list(KINDS)}}}
_CALLS = concurrent.futures.ThreadPoolExecutor(4, thread_name_prefix="door")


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


def call(model: str, messages: list[dict], timeout: float) -> str:
    """As DemoEngine.call_llm (demo/server.py), the same port."""
    url = (os.environ.get("DEMO_LLM_URL") or "http://127.0.0.1:8000").rstrip("/")
    payload = {"model": model, "messages": messages, "temperature": 0, "seed": 0, "max_tokens": MAX_TOKENS, "chat_template_kwargs": TEMPLATE,
               "response_format": {"type": "json_schema", "json_schema": {"name": "door", "schema": SCHEMA}}}
    req = urllib.request.Request(f"{url}/v1/chat/completions", data=json.dumps(payload).encode("utf-8"), headers={"Content-Type": "application/json"}, method="POST")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))["choices"][0]["message"]["content"]


def read(model: str, records: list[dict], latest: str, seconds: float) -> dict:
    """{"said": the label, or None with `why`; "s"}, for the record too. `seconds` hold for the wait for a place and the call together;
    the time limit of a socket starts again with every part that comes in."""
    t0, note = time.perf_counter(), {"said": None}
    try:
        job = _CALLS.submit(call, model, given(records, latest), seconds)
        try:
            said = json.loads(job.result(seconds))["is"]
        finally:
            job.cancel()
        note = {"said": KINDS[KINDS.index(said)]}
    except Exception as e:  # noqa: BLE001 — whatever fails, the message goes the way it goes without the switch
        note["why"] = type(e).__name__
    return note | {"s": round(time.perf_counter() - t0, 3)}


# a day, an hour, a waiting time, a telephone number: numbers of an arrangement, not of a machine
_ARRANGED = re.compile(r"\d{1,2}\s*:\s*\d{2}(?!\d)|(?<![\d/])\d{1,2}\s*/\s*\d{1,2}(?![\d/])|"
                       r"\d+\s*(?:點|時(?!間)|天|日|個?月|[週周]|個?禮拜|個?星期|個?小時|(?:[ap]\.?m|o'?clock|(?:day|week|month|hour)s?)\b)|"
                       r"\d{1,2}\s*號(?=\s*(?:$|[^\w\s]|[早上中下晚可方來見到或和前後以]))|"
                       r"(?<![\w-])(?:\+\d{1,3}[\s-]?|0)\d[\d\s-]{6,}\d(?![\w-])|(?:分機|\bext(?:ension)?\.?)\s*\d+", re.I)


def about_a_machine(text: str) -> bool:
    """The message has a product, a number or a code in it: a manual may have the answer, whoever is asked for."""
    rest = _ARRANGED.sub(" ", unicodedata.normalize("NFKC", text))
    return bool(re.search(r"\d", rest) or desk.models(rest, listed=True))
