"""What a message that names a language wishes for our replies (DEXRAG_LANG=1; docs/briefs/2026-12-27/swarm15-spec.md, part L). One short model call
in the web process, beside the one that asks what the message is (door.py) and with none of its words; most messages name no language and have
none. reply_language.decide adds the labels up. Loads no engine module."""
from __future__ import annotations

import concurrent.futures
import json
import re
import time
from pathlib import Path

import asked
import door
import reply_language as rl
import turn

PROMPT = Path(__file__).resolve().parent / "llm1_prompts" / "flow" / "wish_system.txt"
WAIT_S = door.CALM_S  # as the call beside it; an accident waits for neither
CHARS, MAX_TOKENS = 1500, 24  # of each message shown
SCHEMA = {"type": "object", "additionalProperties": False, "required": ["wish"], "properties": {"wish": {"type": "string", "enum": list(rl.LABELS)}}}
# the names of languages, in Chinese and in English: only a message with one of them is asked about
_NAMES = re.compile(
    r"[中英日韓德法俄泰越西葡]文|[英日韓德法俄泰越西葡華國台粵]語|義大利[文語]|西班牙[文語]|葡萄牙[文語]|荷蘭[文語]|波蘭[文語]|捷克[文語]|土耳其[文語]|阿拉伯[文語]|印尼[文語]|馬來[文語]|越南[文語]|"
    r"普通話|廣東話|\b(?:English|Chinese|Mandarin|Cantonese|Taiwanese|Japanese|Korean|German|French|Spanish|Italian|Portuguese|Dutch|Polish|Czech|Turkish|"
    r"Russian|Ukrainian|Arabic|Hebrew|Hindi|Thai|Vietnamese|Indonesian|Malay|Swedish|Danish|Norwegian|Finnish|Greek|Hungarian|Romanian)\b", re.I)


_CALLS = concurrent.futures.ThreadPoolExecutor(door._CALLS._max_workers, thread_name_prefix="wish")  # its own: none of these keeps an accident's call waiting


def names_one(text: str) -> bool:
    return bool(_NAMES.search(asked.half(text)))


def by_rule(text: str) -> str:
    """The label by the sentence patterns of asked.py, where the model gives none: what they do not know is no wish."""
    text = asked.half(text)
    want = asked.language(text)[0] or asked.language_alone(text)
    once = turn._for_one_question(text)
    return {None: rl.NONE, "en": rl.ENGLISH_ONCE if once else rl.ENGLISH, "zh": rl.CHINESE_ONCE if once else rl.CHINESE}[want]


def given(records: list[dict], latest: str) -> list[dict]:
    """The message, with the one before it and our reply: English alone may answer what we asked."""
    before = [f"Customer: {turn._one_line(r['question'])[:CHARS]}\nService: {turn._service(r)[:CHARS]}" for r in records[-1:]]
    return [{"role": "system", "content": PROMPT.read_text("utf-8")},
            {"role": "user", "content": "\n".join(["Before it:", *(before or ["(none)"]), "", "The customer's LAST message:", turn._one_line(latest)[:CHARS]])}]


def call(model: str, messages: list[dict], timeout: float) -> str:
    return door.call(model, messages, timeout, SCHEMA, MAX_TOKENS)


def ask(model: str, records: list[dict], latest: str) -> concurrent.futures.Future:
    """The call, begun, as door.ask."""
    t0 = time.perf_counter()

    def run() -> dict:
        note = {"wish": None}
        try:
            left = WAIT_S - (time.perf_counter() - t0)
            if left <= 0:
                raise TimeoutError("no place in time")
            said = json.loads(call(model, given(records, latest), left))["wish"]
            note = {"wish": rl.LABELS[rl.LABELS.index(said)]}
        except Exception as e:  # noqa: BLE001 — whatever fails, the rules read the message
            note["why"] = type(e).__name__
        return note | {"s": round(time.perf_counter() - t0, 3)}
    return _CALLS.submit(run)


def read(job: concurrent.futures.Future | None, latest: str, seconds: float) -> dict:
    """For the record: {"wish": the label, "by": "model" or "rule", "s", `why` the model gave none}. `job`: None where nothing was asked."""
    if job is None:
        return {"wish": by_rule(latest), "by": "rule"} if names_one(latest) else {"wish": rl.NONE}
    note = door.read(job, max(0, seconds)) or {"wish": None, "why": "TimeoutError", "s": WAIT_S}
    return note | {"by": "model"} if note["wish"] else note | {"wish": by_rule(latest), "by": "rule"}
