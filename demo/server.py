#!/usr/bin/env python3
"""DEMO-1 HTTP server for the Dexmart customer-support RAG (MILESTONES ## DEMO-1)."""
from __future__ import annotations

import argparse
import contextlib
import json
import os
import re
import sys
import threading
import time
import types
import urllib.error
import urllib.request
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

os.environ.setdefault("DEXRAG_MVP", "3")
os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("VLLM_NO_USAGE_STATS", "1")
os.environ.setdefault("DO_NOT_TRACK", "1")
os.environ.setdefault("HF_HUB_DISABLE_TELEMETRY", "1")

try:
    import torch  # noqa: F401
except ImportError:
    for venv_dir in (".venv", ".venv-llm", ".venv-gpu"):
        for sp in sorted((ROOT / venv_dir / "lib").glob("python*/site-packages")):
            if sp.is_dir() and str(sp) not in sys.path:
                sys.path.append(str(sp))
    import torch  # noqa: F401

import asked  # noqa: E402
import desk  # noqa: E402
import gpu  # noqa: E402
import llm1_host  # noqa: E402
import look_again  # noqa: E402
import show_line  # noqa: E402
import show_row  # noqa: E402
import mvp3_gpu  # noqa: E402
import mvp4  # noqa: E402
import retrieve  # noqa: E402
import scope  # noqa: E402
import truth_check  # noqa: E402

DEMO_DIR = Path(__file__).resolve().parent
STATIC_INDEX = DEMO_DIR / "static" / "index.html"
QUESTIONS_FILE = DEMO_DIR / "questions.json"
MAX_QUESTION_CHARS = 500
RRONCE_PAIRS = 4 * gpu.RR_GPU_BATCH  # rerank_once: pairs per hold of the engine lock
TOKENS_RX = re.compile(r"[A-Za-z]+|[^A-Za-z\s]")  # rerank_once: about how many tokens a text has, for the length order
INSUFFICIENT_JSON = '{"status":"insufficient","claims":[],"answer_type":"concise"}'


def _desk_on() -> bool:
    return os.environ.get("DEXRAG_DESK") == "1"


def _product_only_turn(turn: str, products: list[str], reason) -> bool:
    """Whether a named product plus conversational filler is the whole turn."""
    aliases = {product for product in products if isinstance(product, str) and product}
    product_ids = {product.casefold() for product in aliases}
    try:
        for row in reason.spec_v3.load():
            product = row.get("product")
            if isinstance(product, str) and product.casefold() in product_ids:
                model = row.get("model")
                if isinstance(model, str) and model and model.casefold() != "all" and "□" not in model:
                    aliases.add(model)
    except (AttributeError, OSError, ValueError):
        pass

    rest = turn
    for alias in sorted(aliases, key=len, reverse=True):
        rest = re.sub(rf"(?<![A-Za-z0-9]){re.escape(alias)}(?![A-Za-z0-9])", "", rest, flags=re.I)
    import mvp_answer
    rest = re.sub(
        r"\b(?:i\s+use|we\s+use|i\s+am\s+using|we\s+are\s+using|i'm\s+using|we're\s+using|"
        r"our\s+(?:model|unit)\s+is|the\s+model\s+is|model|series|motor|drive|driver|unit)\b",
        "",
        rest,
        flags=re.I,
    )
    rest = mvp_answer._FILLER.sub("", rest)
    return not rest.strip()


def resolve_followup_question(question: str, state, engine) -> str:
    """The question a turn asks in its conversation (_resolve), with mistyped product names read first (asked.spelling):
    那 DVE 呢 after an EV question is about the DEV. The customer's spelling stays in the result, for DemoEngine.ask to say
    how it was read; where it cannot stay in the merged question, the turn is asked beside the pending one, or alone."""
    if not isinstance(state, dict):
        return question
    state = {k: asked.corrected(v) if k in ("pending", "last") and isinstance(v, str) else v for k, v in state.items()}
    if now := _reply_to_offer(question, state):
        return now if isinstance(now, str) else state["pending"]
    got = asked.spelling(question)
    if got is None:
        if isinstance(last := state.get("last"), str) and asked._models().search(question):
            if (old := asked.spelling(last)) and old.ask:
                state = dict(state, last=asked._put(old.text, old.typed[0], "").strip())
            for name in desk.unlisted(last) if _desk_on() else ():  # PJI78, then OMS2: the question is about the OMS2 alone
                state = dict(state, last=asked.half(state["last"]).replace(name, "").strip())
        return _with_language(_resolve(question, state, engine), question, state)
    question = asked.half(question)
    if not got.ask:
        beside = f"{question} {state['pending']}" if isinstance(state.get("pending"), str) else question
        return asked.as_typed(_with_language(_resolve(got.text, state, engine), got.text, state), got) or (beside if asked.spelling(beside) else question)
    import reason
    pending = state.get("pending")
    alone = isinstance(pending, str) and _product_only_turn(question.replace(got.typed[0], ""), [], reason)
    merged = f"{question} {pending}" if alone else _resolve(question, state, engine)
    if isinstance(last := state.get("last"), str) and not pending and asked.about(last) and asked.about(merged):
        # Keep the immediate subject until the model is confirmed.
        merged = f"{question}（上一題：{last}）" if mvp4.lang(question) == "zh" else f"{question} (previous question: {last})"
        if len(merged) > asked.LONGEST:
            merged = question
    merged = _with_language(merged, question, state)
    # asked back, never answered for the product of the question before it
    return merged if (again := asked.spelling(merged)) and again.ask else question


def _reply_to_offer(question: str, state):
    """asked.chosen for the state of an ask-back about a mistyped name (您是指 DEV 嗎), else None."""
    if not isinstance(state, dict) or not isinstance(state.get("pending"), str) or state.get("inferred") is True:
        return None
    names = [c for c in state.get("candidates") or [] if isinstance(c, str)]
    return asked.chosen(question, asked.corrected(state["pending"].strip()), names)


def _with_language(question: str, turn: str, state: dict) -> str:
    """A code alone (MB-) has no language of its own: the reply keeps the conversation's."""
    before = state.get("last") or state.get("pending")
    if question == turn and isinstance(before, str) and asked.codes_only(turn) and mvp4.lang(before) == "en" and not asked.codes_only(before):
        return f"{turn}（以英文回答）"
    return question


def _says_nothing(turn: str) -> bool:
    """A reply to the ask-back for one detail with nothing in it to search for: its option, 都不是, 沒有, 不知道."""
    import mvp_answer
    text = asked.plain(turn).strip(" 。.!！,，")
    if (text in (*asked.NO_BLINK.values(), *asked.NOT_SURE.values(), *asked.NONE_OF.values())
            or re.fullmatch(r"都?沒有?|無|都不是|no(?:ne)?(?: of these)?|not? (?:sure|idea)|i don'?t know", text, re.I)):
        return True
    text = asked.reading(text)
    return not (asked.language_alone(turn) or asked._models().search(text) or asked.keys(text) or re.search(r"\d", text)
                or re.sub(r"[\W_]+", "", asked._NOT_SUBJECT.sub(" ", mvp_answer._FILLER.sub(" ", text))))


def _word_agreed(turn: str, state: dict) -> bool | None:
    """The reply to 您是指「電壓」嗎: True, that word; False, a no or nothing to search for; None, it says something else."""
    word = state["candidates"][0].removeprefix(asked.WORD_YES)
    rest = turn.replace(word, " ")
    said = asked.read_reply(rest)
    if asked.agrees(rest):
        return True
    if said.no and not said.more:
        return False
    return word in turn if _says_nothing(rest) else None


def _with_detail(turn: str, state: dict) -> str:
    """The question of a reply to the ask-back for one detail; the model of the one that waits is kept, unless the reply
    changes the subject."""
    import flow
    pending = state["pending"].strip()
    if wanted := asked.language_alone(asked.half(turn)):
        return f"{asked.plain(pending)}（請用{asked._IN[wanted]}回答）"
    if asked._models().search(asked.reading(turn)):
        return asked.follow_up(turn, pending) or turn
    if asked._SWITCH.search(turn) or flow.SALES_WORD.search(turn):
        return turn
    if state["candidates"][0] in asked.NO_BLINK.values() and (n := re.fullmatch(r"\s*(\d{1,2})\s*(?:下|次|times?)?\W*", turn, re.I)):
        turn = f"閃 {n[1]} 下" if state["candidates"][0] == asked.NO_BLINK["zh"] else f"blinks {n[1]} times"
    if asked.new_question(turn, pending):
        model = asked._models().search(asked.reading(pending))
        return f"{model[0]} {turn}" if model else turn
    return f"{turn} {pending}"


def _resolve(question: str, state, engine) -> str:
    """Apply the pending-question rule shared by clarify and inferred replies. state["last"]: the question before this
    one in the same conversation, as it was asked of the engine; a short follow-up takes it along when nothing is pending."""
    if not isinstance(state, dict):
        return question
    if not state.get("pending") and isinstance(state.get("last"), str) and state["last"].strip():
        return asked.follow_up(question, state["last"].strip()) or question
    if not isinstance(state.get("pending"), str):
        return question
    if desk.asks_word(state) and _word_agreed(question, state):
        return state["pending"].strip().replace(state["candidates"][2], state["candidates"][0].removeprefix(asked.WORD_YES))
    if desk.asks_detail(state) or desk.asks_word(state):
        return _with_detail(question, state)
    pending = state["pending"].strip()
    if not pending or (state.get("inferred") is not True and asked.new_question(question, pending)):
        return question
    if state.get("inferred") is True:
        import reason
        products = reason.named_products(question, engine)
        if products and _product_only_turn(question, products, reason):
            return f"{question} {pending}"
        return asked.follow_up(question, pending) or question
    merged = f"{question} {pending}"
    if not _series_followup(state):
        return merged
    # review 2026-11-25 (FactTable1 🟡, PM): FT-3a asks for the series (DEV, M0X, BVP, OMSX); rule.route knows product
    # aliases, not series names, so a reply naming a series gets its families' aliases from the registry (OMSX -> OMS1, OMS2).
    # A series with no family never gets here: followup_handoff answers it first.
    route = engine.rule.route(merged)
    aliases = [a for _, fams in scope.series_named(asked.names(question)) for a in fams if a.casefold() not in route]
    return f"{question}（{'、'.join(aliases)}） {pending}" if aliases else merged


def _series_followup(state) -> bool:
    """The state of FT-3a's ask-back: not inferred, its candidates are the shared manual's series names. The pages keep
    only pending / candidates / inferred (demo/static/index.html setPending, deploy/app.py state_ok)."""
    return (isinstance(state, dict) and state.get("inferred") is not True and isinstance(state.get("pending"), str)
            and bool(state["pending"].strip()) and isinstance(state.get("candidates"), list)
            and bool(scope.series_named(" ".join(c for c in state["candidates"] if isinstance(c, str)))))


# PM 2026-11-25: a series whose products the registry does not list yet -- no inference across families, hand off
SERIES_UNMAPPED = {"zh": "{series} 系列對應哪些產品型號，尚待工程部確認，手冊無法確定這一題，建議轉給工程部。",
                   "en": "Which products belong to the {series} series is still awaiting confirmation from our engineering "
                         "team, so the manuals cannot settle this question. I suggest passing it to our engineering team."}


def followup_handoff(question: str, state, engine) -> dict | None:
    """A reply answered without the engine. After 您是指 DEV 嗎, a reply that is not clear: the question is asked once more,
    with the options. PM 2026-11-25 (review FactTable1 🟡): after FT-3a's ask-back, a reply naming only series with no family and
    no product gets an engineering hand-off with no value, instead of the merged question going to infer_scope. None
    otherwise; the callers (the /ask handler, deploy/worker.py T48Pipeline) then merge and ask as before."""
    if isinstance(state, dict) and (desk.asks_detail(state) and _says_nothing(question) or
                                    desk.asks_word(state) and _word_agreed(question, state) is False):  # desk.layout asks once more, or offers a person
        return _no_detail(state["pending"].strip(), engine)
    if isinstance(options := _reply_to_offer(question, state), tuple):
        pending = state["pending"].strip()
        lang = mvp4.lang(pending)
        return _offer(pending, asked.ask_again(pending, options, lang), (*options, asked.NONE_OF[lang]), getattr(engine, "llm_model", None))
    if options or not _series_followup(state) or asked.new_question(question, state["pending"]):
        return None
    named = scope.series_named(question)
    if not named or any(fams for _, fams in named):
        return None
    if any(f not in scope.PROTOCOL_FAMILIES for f in engine.rule.route(question)):
        return None
    lang = mvp4.lang(question + " " + state["pending"])
    return {"status": "abstain", "claims": [],
            "reply": SERIES_UNMAPPED[lang].format(series="、".join(name for name, _ in named)),
            "timings": {"retrieval_s": 0.0, "llm_s": 0.0, "total_s": 0.0},
            "model": getattr(engine, "llm_model", None),
            "trace": {"route": [], "gate": "series_unmapped", "searched": None, "chunk_ids": [], "status": "abstain",
                      "dropped": []}}


def _no_detail(pending: str, engine) -> dict:
    """Not found, and the customer has not said which detail: desk.layout asks once more, or offers a person."""
    return {"question": pending, "status": "abstain", "claims": [], "reply": mvp4.ABSTAIN[mvp4.lang(pending)],
            "timings": {"retrieval_s": 0.0, "llm_s": 0.0, "total_s": 0.0}, "model": getattr(engine, "llm_model", None),
            "trace": {"route": [], "gate": None, "searched": None, "chunk_ids": [], "status": "abstain", "dropped": [],
                      "detail": {"kind": "situation", "blink": False}}}


def asked_again(state: dict, engine) -> dict:
    """The ask-back that waits, once more, for a customer who has not answered it yet (turn.read). For the model or a mistyped
    name the state goes back as it came, so this is no second ask-back; one for a detail or a word is counted as before."""
    pending = state["pending"].strip()
    if desk.asks_detail(state) or desk.asks_word(state):
        return _no_detail(pending, engine)
    lang, got = mvp4.lang(pending), asked.spelling(pending)
    line, gate = (asked.read_as(got, lang), "spelling") if got and got.ask else (mvp4.CLARIFY[lang], None)
    return _clarify(line, gate, state, getattr(engine, "llm_model", None)) | {"question": pending}


# DEXRAG_DETAIL=1 (docs/briefs/2026-12-24/ask-typo-addendum.md): the one call that is added, only where nothing was found
WORDS_PROMPT = ROOT / "llm1_prompts" / "flow" / "words_system.txt"
WORDS_SCHEMA = {"type": "object", "additionalProperties": False, "required": ["words"], "properties": {"words": {"type": "array", "maxItems": 4, "items": {
    "type": "object", "additionalProperties": False, "required": ["typed", "means"], "properties": {"typed": {"type": "string"}, "means": {"type": "string"}}}}}}
WORDS_TIMEOUT_S = 5  # measured on the host 2026-12-24: 1.02 s at p95
_KEPT_WORD = re.compile("[不無]|最大|額定|輸入|輸出")  # another word there turns the question around


def mistyped(question: str, said: str, chunks: list[dict]) -> tuple[str, str] | None:
    """The first (typed, meant) of the model's reply the manuals bear out: Chinese words of one length, the typed one in the
    question and nowhere in the manuals, the other one in them. ValueError, KeyError or TypeError: not readable."""
    printed = lambda word: any(word in c["text"] for c in chunks)  # noqa: E731
    for typed, means in ((w["typed"].strip(), w["means"].strip()) for w in json.loads(said)["words"]):
        if (len(typed) == len(means) and re.fullmatch(r"[\u3400-\u9fff]{2,} [\u3400-\u9fff]{2,}", f"{typed} {means}") and typed in question
                and not _KEPT_WORD.search(f"{typed} {means}") and not any(a != b and set(a + b) & set("一二兩三四五六七八九十百千") for a, b in zip(typed, means))
                and not printed(typed) and printed(means)):
            return typed, means
    return None


def ask_word(question: str, turn: str, state, engine, reply: dict) -> dict:
    """The reply of DemoEngine.ask to `question`, or, when nothing was found and a word looks mistyped to the model, the
    ask-back 您是指「電壓」嗎. `turn`, `state`: what the customer typed and the state it came with; a question that was asked
    back before, or that the rules have corrected, is not asked for a word."""
    trace = reply.get("trace") or {}
    if (os.environ.get("DEXRAG_DETAIL") != "1" or reply.get("status") != "abstain" or reply.get("route") == "hr_handoff" or not trace.get("route")
            or trace.get("gate") or trace.get("dropped") or trace.get("corrected") or question != turn and desk.asks_made(state)
            or mvp4.lang(question) != "zh" or asked.likely(question) or desk.danger(question)):
        return reply
    t0 = time.perf_counter()
    try:
        said = engine.call_llm(question, [{"role": "system", "content": WORDS_PROMPT.read_text("utf-8")}, {"role": "user", "content": question}],
                               schema=WORDS_SCHEMA, max_tokens=200, timeout=WORDS_TIMEOUT_S)
        found = mistyped(question, said, engine.chunks)
    except Exception:  # noqa: BLE001 — as flow.control: whatever fails, the reply stands
        found = None
    seconds = round(time.perf_counter() - t0, 4)
    timings = {**(reply.get("timings") or {}), "words_s": seconds}
    timings["total_s"] = round((timings.get("total_s") or 0) + seconds, 4)
    if not found:
        return {**reply, "timings": timings}
    typed, means = found
    return _clarify(f"手冊裡沒有「{typed}」，您是指「{means}」嗎？", "word", {"pending": question, "candidates": [asked.WORD_YES + means, asked.WORD_NO, typed]},
                    reply.get("model"), route=trace["route"], chunk_ids=trace.get("chunk_ids") or []) | {"flow": reply.get("flow"), "timings": timings}


def _offer(pending: str, line: str, names, model) -> dict:
    """The ask-back about a mistyped name: the question waits, the names are the options."""
    return _clarify(line, "spelling", {"pending": pending, "candidates": list(names)}, model)


def _clarify(line: str, gate: str, state: dict, model, seconds: float = 0.0, **trace) -> dict:
    """An ask-back the program decides, with no model call: the question waits in `state`."""
    return {"status": "clarify", "claims": [], "reply": line, "timings": {"retrieval_s": seconds, "llm_s": 0.0, "total_s": seconds}, "model": model,
            "trace": {"route": [], "gate": gate, "searched": None, "chunk_ids": [], "status": "clarify", "dropped": []} | trace,
            "state": state}


def load_replay(path: Path, model_name: str = "qwen3.6-27b") -> ReplayLLM:
    return ReplayLLM(path, model_name=model_name)


class ReplayLLM:
    """Replay LLM from a stored gpu_job/mvp4_out/<model>.jsonl file."""

    def __init__(self, path: Path, model_name: str = "qwen3.6-27b"):
        self.path = Path(path)
        self.model_name = model_name
        self.dev_id_by_q = {q["question"]: q["id"] for q in mvp3_gpu.dev()}
        self.by_key: dict[str, str] = {}
        for line in self.path.read_text("utf-8").splitlines():
            if not line.strip():
                continue
            row = json.loads(line)
            if "key" in row and "text" in row:
                self.by_key[row["key"]] = row["text"]

    def __call__(self, question: str, messages: list[dict] | None = None) -> str:
        dev_id = self.dev_id_by_q.get(question)
        if dev_id is None:
            return INSUFFICIENT_JSON
        key = f"{self.model_name}|{dev_id}|k10"
        return self.by_key.get(key, INSUFFICIENT_JSON)


# Batch-1 b1 (Fable 2026-11-24): the CANopen manual is shared by the drives (its object dictionary, PDO mapping and EMCY
# chapters apply to them), so a question naming a drive also searches it; the reranker orders the two. Only the drives
# the registry lists for it (scope.shared_covers, 2026-12-24): the manual does not speak of the others.
SHARED_MANUALS = ("canopen",)


# DEXRAG_OWNWORDS: which passages of the search with the customer's own words stand behind those of the first search. The reranker's score is
# logit("relevant") - logit("not relevant") and is above 0 for every passage of a product's manuals, so 0 is no line. Over the stored scores of 120 dev
# questions (index of November): the best passage with the answer had 9.2 or more and in 96 of 97 stood at most 1 below the question's best, where
# 430 of 4,521 others stood too. Nobody has seen the scores of customers' own words yet: the record keeps them (trace.ownwords).
OWN_MAX, OWN_LEAST, OWN_BEHIND = 4, 8.0, 1.0
KEEP_MAX = 2  # DEXRAG_KEEP: passages of the last answer beside the search of a message that goes on


def search_route(route: list[str]) -> list[str]:
    """The search filter for a routed question: the named families, plus, when one of them is a product, the protocol
    manuals written for it (registry applies_to: omx for OMS1 and OMS2, operator 2026-12-21) and SHARED_MANUALS, these
    when they cover a named product or the question names a protocol too."""
    if not any(f not in scope.PROTOCOL_FAMILIES for f in route):
        return list(route)
    shared = SHARED_MANUALS if scope.shared_covers(route) or scope.PROTOCOL_FAMILIES & set(route) else ()
    return list(route) + [f for f in (*shared, *scope.manuals_for(route)) if f not in route]


def question_search_route(route: list[str], question: str) -> list[str]:
    """search_route; with S1 on (spec_s1_gate.md section 3; DEXRAG_S1=0 turns it off) a question naming CiA 402 and writing CAN or
    CANopen also searches the CANopen manual (its chapters 16-17 are CiA 402 over CAN; dev dl-012)."""
    out = search_route(route)
    if (mvp4.s1_on() and "cia402" in out and "canopen" not in out and asked.can_bus(question)):
        out = out + ["canopen"]
    return out


def series_over_general(question: str, hits: list) -> list:
    """Fact-Table-1 FT-3b: hits (score, chunk) already in the named scope; a general passage (empty scope) that holds a
    key of the question is dropped when a series-chapter passage among the hits holds the same key. A mention counts
    (review 2026-11-25 🟢 2, a series Lookup row's key only, was tried and fails C6: the series chapters print a
    parameter such as 09-26 as a condition, not as a row key; eval/facttable1/c6_v3_rowkey.out)."""
    import lookup_v3
    want = set(asked.keys(question))
    if not want:
        return hits
    sc = [scope.passage_scope(c) for _, c in hits]
    held = [want & set(lookup_v3.keys(c["text"])) for _, c in hits]
    series = set().union(*(k for k, s in zip(held, sc) if any(x.startswith("series:") for x in s)))
    return [h for h, k, s in zip(hits, held, sc) if s or not k & series]


def own_manual_first(hits: list, route: list[str]) -> list:
    """Batch-1 b1: among hits of equal score, a named family's own manual comes before a shared manual."""
    out, i = [], 0
    while i < len(hits):
        j = i
        while j < len(hits) and hits[j][0] == hits[i][0]:
            j += 1
        out += sorted(hits[i:j], key=lambda h: h[1].get("product_id") not in route)
        i = j
    return out


class DemoEngine:
    """Single-process live T48 retrieval + MVP-4 claim verification engine."""

    def __init__(
        self,
        device: str = "cuda",
        replay: Path | str | ReplayLLM | None = None,
        enc=None,
        sc=None,
        llm_url: str | None = None,
        llm_model: str | None = None,
        model_name: str | None = None,
    ):
        if os.environ.get("DEXRAG_HR") == "1":  # H1: no service without the registry that belongs to this corpus
            import hr
            hr.load()
        t0 = time.perf_counter()
        self.device = device
        self.model_name = model_name or os.environ.get("DEMO_MODEL_NAME") or "qwen3.6-27b"
        default_repo = llm1_host.MODELS.get(self.model_name, {}).get("repo", self.model_name)
        self.llm_model = llm_model or os.environ.get("DEMO_LLM_MODEL") or default_repo
        self.llm_url = (llm_url or os.environ.get("DEMO_LLM_URL") or "http://127.0.0.1:8000").rstrip("/")
        # One request at a time in the encoder, the reranker and the lanes (their models, stores, forced route and last_*
        # fields are shared); never held while the fact route waits for the LLM.
        self.lock = threading.RLock()

        if isinstance(replay, ReplayLLM):
            self.replay: ReplayLLM | None = replay
        elif replay is not None:
            self.replay = ReplayLLM(Path(replay), model_name=self.model_name)
        else:
            self.replay = None

        self.chunks = retrieve.load_chunks()
        self.by_id = {c["chunk_id"]: c for c in self.chunks}
        self.titles = mvp4.titles()
        self.sw = retrieve.DEFAULT
        self.rule = retrieve.Analyzer(self.sw)
        self.dk = [retrieve.emb_key("document", retrieve.prefix_text(c, c["text"])) for c in self.chunks]

        self.colb_vecs: list[torch.Tensor] | None = None
        self.stored_colb: dict[str, dict[str, float]] = {}

        if enc is not None:
            self.enc = enc
            docs = {k: self.enc(retrieve.prefix_text(c, c["text"])) for k, c in zip(self.dk, self.chunks)}
            dense_store = {k: docs[k][0] for k in self.dk}
            self.colb_vecs = [docs[k][1].to(device=device, dtype=torch.float16) for k in self.dk]
        else:
            self.enc = llm1_host.m3_live(device)
            cache_path = retrieve.INDEX / "demo_m3_chunks.pt"
            c_hash = retrieve.corpus_hash(self.chunks)
            loaded_cache = False
            if cache_path.exists():
                try:
                    saved = torch.load(cache_path, map_location=device, weights_only=True)
                    if saved.get("corpus_hash") == c_hash and saved.get("keys") == self.dk:
                        dense_store = dict(saved["dense"])
                        self.colb_vecs = [v.to(device=device, dtype=torch.float16) for v in saved["colbert"]]
                        loaded_cache = True
                except Exception:
                    loaded_cache = False
            if not loaded_cache:
                if device != "cpu" or os.environ.get("DEMO_ENCODE_CHUNKS") == "1":
                    docs = {k: self.enc(retrieve.prefix_text(c, c["text"])) for k, c in zip(self.dk, self.chunks)}
                    dense_store = {k: docs[k][0] for k in self.dk}
                    self.colb_vecs = [docs[k][1].to(device=device, dtype=torch.float16) for k in self.dk]
                    try:
                        tmp = cache_path.with_suffix(".pt.tmp")
                        torch.save(
                            {
                                "corpus_hash": c_hash,
                                "keys": self.dk,
                                "dense": dense_store,
                                "colbert": [v.cpu() for v in self.colb_vecs],
                            },
                            tmp,
                        )
                        tmp.replace(cache_path)
                    except OSError:
                        pass
                else:
                    dense_store = dict(retrieve.load_vectors("bge-m3"))
                    self.stored_colb = retrieve.load_scores("m3-colbert", self.chunks)

        if sc is not None:
            self.sc = sc
        elif device != "cpu":
            self.sc = gpu.scorer(mvp3_gpu.RR, device)
        else:
            try:
                self.sc = gpu.scorer(mvp3_gpu.RR, device)
            except (OSError, SystemExit):
                rr_store = gpu.load_gpu_scores(
                    mvp3_gpu.RR, self.chunks, d=gpu.gpu_dir(mvp3_gpu.RR, root=mvp3_gpu.GPU_STORE)
                )
                self.sc = lambda pairs, store=rr_store: [
                    store.get(retrieve.pair_key(q, doc), (0.0, 0.0)) for q, doc in pairs
                ]

        self.bm = retrieve.BM25(self.chunks, analyzer=retrieve.Analyzer(self.sw))
        self.dense = retrieve.Dense(self.chunks, dense_store, prefix=True, switches=self.sw)
        self.colb = retrieve.Scored(self.chunks, {}, self.sw)
        self.forced: list = [None]
        self._route_local = threading.local()
        for lane in (self.bm, self.dense, self.colb):
            orig = lane.analyzer.route
            lane.analyzer.route = lambda text, orig=orig: list(getattr(self._route_local, "products", self.forced[0])) if getattr(self._route_local, "products", self.forced[0]) is not None else orig(text)
        self.fused = retrieve.Fused(self.bm, self.dense, self.colb)
        self.ix = retrieve.Reranked(
            self.fused,
            self._ce,
            "rr",
            mvp3_gpu.N,
        )
        asked.spelling("DVE paramter"), asked.chosen("EV 的重量", "DEVX 過鴨")  # reads the manuals' words once, before the first question
        self.load_s = round(time.perf_counter() - t0, 2)

    def retrieve_chunks(self, question: str) -> tuple[list[str], list[str], list[dict]]:
        """Run rule routing, live T48 retrieval, widen, and exact prepending. The returned route is the families the
        question names; the search also covers the shared protocol manual when it names a product (Batch-1 b1), and then
        every passage, Lookup rows included, must be in the named scope (Simplify-1 S2, scope.in_scope)."""
        route = self.rule.route(question)
        if not route:
            return [], [], []
        text = asked.searched(question)
        qk = retrieve.emb_key("query", text)
        names = scope.named(asked.names(question), route)
        product = any(f not in scope.PROTOCOL_FAMILIES for f in route)
        hits = self._hits(text, question_search_route(route, question), mvp3_gpu.N if product else 10)  # only protocols named: as before, no filter
        if product:  # Simplify-1 S2: the same reranked order, cut to 10 after leaving out passages of other products;
            # Fact-Table-1 FT-3b: before the cut, a general-chapter passage holding a key of the question that a
            # series-chapter passage of the named scope also holds is left out
            hits = series_over_general(question, [h for h in hits if scope.in_scope(h[1], names)])[:10]
        hits = own_manual_first(hits, route)
        top10 = [c["chunk_id"] for _, c in hits]
        ids = mvp4.widen(top10, self.by_id)
        keep = (lambda x: scope.in_scope(mvp4.passage(x, self.by_id), names)) if product else None  # S2: Lookup rows too
        # FT-3b: a named product's Lookup rows also come from its series chapter of the shared manual (search_route
        # adds it; keep leaves out the other series), and a series row of a key replaces the general one
        ids = mvp4.exact(question, question_search_route(route, question), ids, self.by_id, keep, series_first=product) + ids
        passages = [mvp4.passage(c, self.by_id) for c in ids]
        return route, ids, passages

    def _hits(self, text: str, products: list[str], k: int) -> list[tuple[float, dict]]:
        """The first k of `text` in the manuals of `products`, reranked."""
        qk = retrieve.emb_key("query", text)
        with self.lock:
            previous_route = self.forced[0]
            self.forced[0] = products
            try:
                qd, qc = self.enc(text)
                self.dense.store[qk] = qd
                if self.colb_vecs is not None:
                    s = torch.stack([(qc @ v.T).float().amax(-1).mean(-1) for v in self.colb_vecs]).tolist()
                    self.colb.scores[qk] = dict(zip(self.dk, (round(x, 6) for x in s)))
                elif qk in self.stored_colb:
                    self.colb.scores[qk] = self.stored_colb[qk]
                else:
                    self.colb.scores[qk] = dict.fromkeys(self.dk, 0.0)
                return self.ix.search(text, k)
            finally:
                self.forced[0] = previous_route
                self.dense.store.pop(qk, None)
                self.colb.scores.pop(qk, None)

    def own_passages(self, question: str, words: str, route: list[str], have: list[dict]) -> tuple[list[dict], dict]:
        """DEXRAG_OWNWORDS: (the passages the customer's own `words` find and `have` lacks, the best first; the trace entry). The manuals and the
        products are those of the first search: of a question that names one as in retrieve_chunks, else the families of `route` as they are."""
        t0 = time.perf_counter()

        def held(cid: str) -> bool:  # by its text: a widened passage has only the id of its first chunk
            return any(self.by_id[cid]["text"] in p["text"] for p in have)
        try:
            if self.rule.route(question):
                names = scope.named(asked.names(question), route)
                product = any(f not in scope.PROTOCOL_FAMILIES for f in route)
                hits = self._hits(asked.searched(words), question_search_route(route, question), mvp3_gpu.N if product else 10)
                if product:
                    hits = series_over_general(f"{question}\n{words}", [h for h in hits if scope.in_scope(h[1], names)])[:10]
            else:
                hits = self._hits(asked.searched(words), route, 10)
            best = max((s for s, _ in hits), default=0)
            found = [(c["chunk_id"], round(s, 3)) for s, c in hits if not held(c["chunk_id"])]
            ids = [x for x, s in found if s >= max(OWN_LEAST, best - OWN_BEHIND)][:OWN_MAX]
            ids = [a if b and held(b) else x for x in mvp4.widen(ids, self.by_id)[:len(ids)] for a, _, b in [x.partition("+")]]
            return [mvp4.passage(x, self.by_id) for x in ids], {"best": round(best, 3), "found": found, "s": round(time.perf_counter() - t0, 4)}
        except Exception as exc:  # noqa: BLE001 — whatever fails, the first search stands
            return [], {"error": type(exc).__name__, "s": round(time.perf_counter() - t0, 4)}

    def cited_passages(self, question: str, cited: list[dict], route: list[str], have: list[dict]) -> list[dict]:
        """DEXRAG_KEEP: the passages the last answer was cited from (`cited`: its claims) that `have` lacks, in its order, KEEP_MAX at most. Those of another
        product than the question's are left out, as in retrieve_chunks: a message may go on and change the product."""
        names, ws, out = scope.named(asked.names(question), route), mvp4.mvp_index.ws, []
        product = any(f not in scope.PROTOCOL_FAMILIES for f in route)
        for claim in cited:
            (a, b), quote = claim["pages"], ws(retrieve.opened(claim["quote"]))
            c = next((c for c in self.chunks if c["doc_id"] == claim["doc_id"] and c["pages"][0] <= b and a <= c["pages"][-1]
                      and mvp4.has(quote, ws(retrieve.with_printed(c["text"])))), None)
            if c and (scope.in_scope(c, names) if product else scope.family(c) in route) and not any(c["text"] in p["text"] for p in [*have, *out]):
                out.append(c)
        return out[:KEEP_MAX]

    @property
    def _last_lanes(self) -> tuple | None:
        """_query_lanes: (query key, dense vector, colbert scores) of this thread's last question; per thread, so that
        questions answered at once do not take it from each other and encode again."""
        return getattr(self._route_local, "last_lanes", None)

    @_last_lanes.setter
    def _last_lanes(self, value: tuple | None) -> None:
        self._route_local.last_lanes = value

    def _query_lanes(self, qk: str, question: str) -> tuple[list[float], dict[str, float]]:
        """(dense vector, colbert score of every chunk) of a question. The last question's are kept: a question naming
        no product is searched once by infer and then once per family, and neither depends on the product filter."""
        last = self._last_lanes
        if last is not None and last[0] == qk:
            return last[1], last[2]
        qd, qc = self.enc(question)
        if self.colb_vecs is not None:
            s = torch.stack([(qc @ v.T).float().amax(-1).mean(-1) for v in self.colb_vecs]).tolist()
            scores = dict(zip(self.dk, (round(x, 6) for x in s)))
        elif qk in self.stored_colb:
            scores = self.stored_colb[qk]
        else:
            scores = dict.fromkeys(self.dk, 0.0)
        self._last_lanes = (qk, qd, scores)
        return qd, scores

    def retrieve_chunks_for_products(self, question: str, products: list[str]) -> tuple[list[str], list[str], list[dict]]:
        """Retrieve with an explicit product filter, bypassing query product routing."""
        route = list(dict.fromkeys(products))
        if not route:
            return [], [], []
        previous = getattr(self._route_local, "products", None)
        self._route_local.products = route
        try:
            return self._retrieve_routed_chunks(question, route)
        finally:
            if previous is None:
                self._route_local.__dict__.pop("products", None)
            else:
                self._route_local.products = previous

    def _ce(self, text: str, chunks: list[dict]) -> list[float]:
        """The reranker's score of each chunk. With DEXRAG_RRONCE this thread's last scores are kept for rerank_once."""
        import infer_scope
        got = [s for s, _ in self.sc([(text, retrieve.prefix_text(c, c["text"])) for c in chunks])]
        if infer_scope.rronce_on():
            self._route_local.last_ce = (text, {c["chunk_id"]: s for c, s in zip(chunks, got)})
        return got

    @contextlib.contextmanager
    def rerank_once(self, question: str, searches: list[list[str]]):
        """DEXRAG_RRONCE, infer_scope.s1_passages only: inside it, retrieve_chunks_for_products answers these product
        lists from one rerank of their distinct chunks. The chunks infer has just scored are not scored again; the
        rest go to the reranker in one order of estimated tokens, a batch of the scorer per call (it would sort a longer
        list by characters again, which pads more), RRONCE_PAIRS per hold of the lock."""
        text = asked.searched(question)
        qk = retrieve.emb_key("query", text)
        last, pools = getattr(self._route_local, "last_ce", None), {}
        ce = dict(last[1]) if last and last[0] == text else {}
        with self.lock:
            try:
                self.dense.store[qk], self.colb.scores[qk] = self._query_lanes(qk, text)
                for products in searches:
                    self._route_local.products = list(products)
                    pools[tuple(products)] = self.fused.search(text, self.ix.n), self.fused.last_route
            finally:
                self._route_local.__dict__.pop("products", None)
                self.dense.store.pop(qk, None)
                self.colb.scores.pop(qk, None)
        todo = {c["chunk_id"]: c for hits, _ in pools.values() for _, c in hits if c["chunk_id"] not in ce}
        todo = sorted(todo.values(), key=lambda c: len(TOKENS_RX.findall(retrieve.prefix_text(c, c["text"]))))
        for i in range(0, len(todo), RRONCE_PAIRS):
            with self.lock:
                for j in range(i, min(i + RRONCE_PAIRS, len(todo)), gpu.RR_GPU_BATCH):
                    part = todo[j:j + gpu.RR_GPU_BATCH]
                    ce.update(zip((c["chunk_id"] for c in part), self._ce(text, part)))
        self._route_local.once = {
            products: retrieve.Reranked(types.SimpleNamespace(search=lambda _q, _k, hits=hits: hits, last_route=route),
                                        lambda _q, cs: [ce[c["chunk_id"]] for c in cs], self.ix.mode, self.ix.n)
            for products, (hits, route) in pools.items()}
        try:
            yield
        finally:
            del self._route_local.once

    def _retrieve_routed_chunks(self, question: str, route: list[str]) -> tuple[list[str], list[str], list[dict]]:
        text = asked.searched(question)
        qk = retrieve.emb_key("query", text)
        once = getattr(self._route_local, "once", {}).get(tuple(route))
        if once is not None:  # inside rerank_once: scored already, nothing shared is touched
            hits = once.search(text, 10)
        else:
            with self.lock:
                try:
                    self.dense.store[qk], self.colb.scores[qk] = self._query_lanes(qk, text)
                    hits = self.ix.search(text, 10)
                finally:
                    self.dense.store.pop(qk, None)
                    self.colb.scores.pop(qk, None)
        hit_meta = {c["chunk_id"]: c.get("ce_score") for _, c in hits}
        page_scores = {}
        for score, chunk in hits:
            for page in chunk.get("pages") or []:
                page_scores.setdefault((chunk.get("doc_id"), page), chunk.get("ce_score", score))
        ids = mvp4.widen([c["chunk_id"] for _, c in hits], self.by_id)
        ids = mvp4.exact(question, route, ids, self.by_id) + ids
        products = retrieve.doc_products()
        passages = []
        for cid in ids:
            passage = dict(mvp4.passage(cid, self.by_id))
            passage["family"] = products.get(passage.get("doc_id"))
            passage["_retrieval_hit"] = cid in hit_meta
            if cid in hit_meta:
                passage["ce_score"] = hit_meta[cid]
            else:
                scores = [page_scores[(passage.get("doc_id"), page)]
                          for page in passage.get("pages", [])
                          if (passage.get("doc_id"), page) in page_scores]
                if scores:
                    passage["ce_score"] = scores[0]
            passages.append(passage)
        return route, ids, passages

    def call_llm(self, question: str, messages: list[dict], schema: dict | None = None, max_tokens: int | None = None,
                 timeout: float = 180) -> str:
        """schema / max_tokens: S1 item 2 (infer_scope.s1_schema, S1_MAX_TOKENS) and ask_word only; None is the fact route's own."""
        if self.replay is not None:
            return self.replay(question, messages)
        template_kwargs = llm1_host.MODELS.get(self.model_name, {}).get("template", {"enable_thinking": False})
        payload = {
            "model": self.llm_model,
            "messages": messages,
            "temperature": 0,
            "seed": 0,
            "max_tokens": max_tokens or mvp4.MAX_TOKENS,
            "response_format": {"type": "json_schema", "json_schema": {"name": "claims", "schema": schema or mvp4.SCHEMA}},
            "chat_template_kwargs": template_kwargs,
        }
        req = urllib.request.Request(
            f"{self.llm_url}/v1/chat/completions",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        return data["choices"][0]["message"]["content"]

    def say_again(self, question: str, messages: list[dict], llm_text: str, passages: list[dict], ans: dict) -> tuple[dict, dict | None]:
        """DEXRAG_AGAIN=1: (the reply, its trace entry) after one more call for the sentences whose numbers their quotes do not
        print (mvp4.left_out). No call, and None: nothing to ask, or a sentence that was taken out quotes a hand-over table,
        whose rows hold under a setting printed beside the table. Whatever fails, `ans` stands."""
        import infer_scope
        items = mvp4.left_out(ans)
        if mvp4.rownum_on() or not items or infer_scope.high_risk_dropped(question, ans["dropped"], passages):
            return ans, None
        t0, raw, more, error = time.perf_counter(), None, [], {}
        try:
            raw = self.call_llm(question, mvp4.again_messages(question, messages, llm_text, items), schema=mvp4.AGAIN_SCHEMA,
                                max_tokens=mvp4.AGAIN_MAX_TOKENS, timeout=mvp4.AGAIN_TIMEOUT_S)
            more = mvp4.said_again(raw, items, question, passages)
            new = mvp4.with_more({"id": "live", "question": question}, {"text": llm_text}, passages, ans, more)
        except Exception as exc:  # noqa: BLE001 — as ask_word: a timeout, a refused request, a reply that does not read
            new, error = ans, {"error": type(exc).__name__}
        return new, {"raw": raw, "s": round(time.perf_counter() - t0, 4), "asked": len(items),
                     "claims": [{k: c[k] for k in ("text", "passage", "quote")} for c in new["claims"][len(ans["claims"]):]] if new is not ans else []} | error

    def ask(self, question: str, mode: str | None = None, chat=None) -> dict:
        """Flow-1 item 7: without a mode the flow controller picks the path. `mode` is an evaluation switch that
        forces one: "general" = the fact route alone, "think" = the classifier-first reasoning entry. Neither passes
        the H1 exit, which is in flow.ask, so with DEXRAG_HR=1 both are refused. `chat` (turn.Talk, DEXRAG_CHATWRITE): the answer is
        written from it, for the flow entry; `question` is searched with, gives the language, and is what waits after an ask-back."""
        got = asked.spelling(question)
        lang = mvp4.lang(question)
        if got is None:
            import reason
            # no search: only other series could answer; a price or a delivery time is for sales, whatever the model
            if _desk_on() and not reason.BUSINESS.search(question) and (names := desk.unlisted(question)):
                return {"status": "abstain", "claims": [], "reply": desk.not_ours(names, lang), "timings": {"retrieval_s": 0.0, "llm_s": 0.0, "total_s": 0.0},
                        "model": self.model_name if self.replay is not None else self.llm_model, "flow": {"next": "handoff", "reason": "desk: model not in the manuals"},
                        "trace": {"route": [], "gate": "unlisted", "searched": None, "chunk_ids": [], "status": "abstain", "dropped": []}}
            return DemoEngine._ask(self, question, mode, chat)
        line = asked.read_as(got, lang)
        if got.ask:  # before the flow controller: it could turn the ask-back into "not in the manuals"
            return _offer(question, line, got.names, self.model_name if self.replay is not None else self.llm_model)
        reply = DemoEngine._ask(self, got.text, mode, chat)
        return {**reply, "reply": f"{line}\n{reply['reply']}", "trace": {**(reply.get("trace") or {}), "corrected": {
            "typed": list(got.typed), "names": list(got.names), "question": got.text, "lead": line}}}

    def _ask(self, question: str, mode: str | None = None, chat=None) -> dict:
        if os.environ.get("DEXRAG_HR") == "1" and (mode is not None or os.environ.get("DEXRAG_REASON") == "1"):
            raise ValueError("DEXRAG_HR=1 serves the flow entry only: no mode, no DEXRAG_REASON=1")
        if mode == "think":
            import reason
            return reason.ask_live(self, question, graph2_enabled=True)
        if mode not in (None, "general"):
            raise ValueError(f"unknown mode {mode!r}")
        if os.environ.get("DEXRAG_REASON") == "1":  # the evaluation environment of Reason-1, as before
            import reason
            return reason.ask_live(self, question)
        if mode == "general":
            return self._ask_fact(question)
        import flow
        return flow.ask(self, question, **({"chat": chat} if chat else {}))

    def _ask_fact(self, question: str, retrieved=None, chat=None) -> dict:
        t0 = time.perf_counter()
        r0 = time.perf_counter()
        if retrieved is None and (two := asked.either(question)):  # 'D EV': DEV, or EV after a D; the reply settles it
            total_s = round(time.perf_counter() - t0, 4)
            return {"status": "clarify", "claims": [],
                    "reply": (f"Do you mean the {two[0]} or the {two[1]} series?" if mvp4.lang(question) == "en" else
                              f"請問您指的是 {two[0]} 還是 {two[1]} 系列？"),
                    "timings": {"retrieval_s": total_s, "llm_s": 0.0, "total_s": total_s},
                    "model": self.model_name if self.replay is not None else self.llm_model,
                    "trace": {"route": [], "gate": "split_name", "searched": None, "chunk_ids": [], "status": "clarify", "dropped": []},
                    "state": {"pending": question, "candidates": list(two)}}
        route, _ids, passages = retrieved if retrieved is not None else self.retrieve_chunks(question)
        series = None
        if retrieved is None and not scope.named(asked.names(question), route):
            # Fact-Table-1 FT-3a (fable-facttable1-decision.md 3.2): nothing named, an object the series chapters of
            # the shared manual print differently -> ask for the model, no model call; not when the question writes
            # the general section it means
            import series_check
            series = series_check.verdict(question)
            if series and series["differs"] and (not (chat and mvp4.keep_on()) or chat.has_typed(series["differs"])) and not series_check.section_named(question, series["differs"]):
                total_s = round(time.perf_counter() - t0, 4)
                return {"status": "clarify", "reply": series_check.ask_back(series, mvp4.lang(question)), "claims": [],
                        "timings": {"retrieval_s": total_s, "llm_s": 0.0, "total_s": total_s},
                        "model": self.model_name if self.replay is not None else self.llm_model,
                        "trace": {"route": [], "gate": "series_differs", "searched": None, "chunk_ids": [],
                                  "status": "clarify", "dropped": []},
                        "state": {"pending": question, "candidates": list(series["series"])}}
        inferred = s1 = one = None
        if not route and retrieved is None:
            import infer_scope
            if infer_scope.one_series_on():  # W2 (DEXRAG_ONESERIES): every key printed in one family's manuals only
                one = infer_scope.one_series(question, self.chunks)
        if one:  # W2: that family as if named; the fact route below (W1 rows included) answers from it
            route, _ids, passages = self.retrieve_chunks_for_products(question, [one])
        elif not route and retrieved is None:  # Answer-1 A3: no product named -> search all, maybe one scope
            inferred = infer_scope.infer(self, question)
            if inferred["scope"]:
                route, passages = list(inferred["families"]), inferred["passages"]
            elif mvp4.s1_on() and inferred["gate"] in infer_scope.S1_GATES:
                # S1 item 2 (spec_s1_gate.md; DEXRAG_S1=0 turns it off): no ask-back before the model reads the evidence; every
                # group is searched, the model answers per group and infer_scope.decide picks the reply
                passages, s1 = infer_scope.s1_passages(self, question)
        if series:  # FT-3a: the rows of a key printed the same in every series say so
            import series_check
            passages = series_check.mark_same(passages, series)
        retrieval_s = time.perf_counter() - r0
        llm_text = again = looked = own = kept = None
        q = {"id": "live", "question": question} | ({"said": chat.lends(question)} if chat else {})
        if s1 is not None:
            l0 = time.perf_counter()
            messages, limit = infer_scope.s1_messages(question, passages), infer_scope.S1_MAX_TOKENS
            if chat:
                messages, limit, chat.note["left_out"] = chat.put_in(lambda text: infer_scope.s1_messages(question, passages, text), limit)
            try:
                llm_text = self.call_llm(question, messages, schema=infer_scope.s1_schema(passages), max_tokens=limit)
            except (OSError, ValueError):  # e.g. vLLM 400 on a request over --max-model-len (the cap is in characters):
                llm_text = None  # no reply parses -> infer_scope.decide asks back, as before S1
            llm_s = time.perf_counter() - l0
            # W1: no row printing on this path; s1_reply compares the groups by what their quotes print (S1 same-value fix)
            ans = mvp4.answer(q, {"text": llm_text}, passages, route="s1")
            ans = truth_check.gate(self, question, ans)  # Truth-1 T3: off unless DEXRAG_TRUTH1=1
        elif not route:
            llm_s = 0.0
            ans = mvp4.answer({"id": "live", "question": question}, None, None)
        else:
            # A2 (DEXRAG_CASES): only where the question names the product or protocol, not on a scope the program chose
            by_case = mvp4.cases_on() and retrieved is None and not one and not inferred
            messages = mvp4.messages(question, passages, rows=mvp4.rownum_on(), cases=by_case)  # C (DEXRAG_ROWNUM): row tags
            within = {}
            if chat:  # CASES, AGAIN and ROWNUM are not released with it (deploy/config.py)
                compare = mvp4.complete_on()

                def given(ps: list[dict]) -> tuple:
                    return chat.put_in(lambda text: mvp4.messages(question, ps, chat=text, compare=compare), mvp4.MAX_TOKENS)
                messages, *rest = given(passages)

                def put_last(more: list[dict]) -> list[str]:
                    nonlocal messages, passages
                    added = []
                    for p in more:  # one that would take room from the chat or from the reply is left out
                        longer, *left = given([*passages, p])
                        if left == rest:
                            messages, passages = longer, [*passages, p]
                            added.append(p["chunk_id"])
                    return added
                if chat.own:
                    more, own = self.own_passages(question, chat.own_words(question), route, passages)
                    own["added"] = put_last(more)
                    retrieval_s += own["s"]
                if chat.cited:
                    kept = put_last(self.cited_passages(question, chat.cited, route, passages))
                within["max_tokens"], chat.note["left_out"] = rest
                if compare:
                    within["schema"], q["chat"] = mvp4.CHAT_SCHEMA, "\n\n".join(shown for _, shown in chat.before)
            l0 = time.perf_counter()
            # C: the row form in the schema; off, the call is as before (wrappers such as matrix.py's take no schema)
            llm_text = self.call_llm(question, messages, **({"schema": mvp4.fact_schema()} if mvp4.rownum_on() else
                                                            {"schema": mvp4.CASES_SCHEMA} if by_case else {}), **within)
            llm_s = time.perf_counter() - l0
            ans = mvp4.answer(q, {"text": llm_text}, passages)
            if mvp4.again_on():
                ans, again = self.say_again(question, messages, llm_text, passages, ans)
                llm_s += again["s"] if again else 0.0
            if passages and look_again.wanted(llm_text):  # DEXRAG_LOOKAGAIN; not on route s1, where one group that answers brings an ask-back
                second, raw, looked = look_again.run(self, q, passages, chat)
                llm_s += looked.get("s", 0.0)
                if second:  # else ans, llm_text and what was dropped stay those of the first reply
                    ans, llm_text, looked["first"] = second, raw, llm_text
            if by_case and (listed := mvp4.raw_cases(llm_text)):
                # a row of a hand-over table anywhere in the model's cases, also one the check, the question's condition or the
                # older edition took out, or beside another status: hr.apply reads only the claims of an answer, or `dropped`
                import infer_scope
                if infer_scope.high_risk_dropped(question, listed, passages):
                    ans = {"status": "abstain", "reply": mvp4.ABSTAIN[mvp4.lang(question)], "claims": [],
                           "dropped": ans["dropped"] + [c | {"reason": "listed beside a case on a hand-over table"} for c in ans["claims"] + listed]}
            ans = truth_check.gate(self, question, ans)  # Truth-1 T3: off unless DEXRAG_TRUTH1=1
        # Answer-1 A4: internal only, the reply text does not change (deploy must strip it before a user sees it)
        trace = {"route": list(route), "gate": inferred["gate"] if inferred else ("one_series" if one else (None if route else "no_route")),
                 "searched": inferred["searched"] if inferred else None,
                 "chunk_ids": [p.get("chunk_id") for p in passages] if route or s1 is not None else [], "status": ans["status"],
                 "dropped": [{"reason": d.get("reason"), "passage": d.get("passage"), "cite": d.get("cite"), "text": d.get("text"),
                              "quote": d.get("quote"),  # W0 (fable-gate3-pivot.md 三): a dropped claim replays on CPU
                              **({"row_tag": d["row_tag"], "key": d.get("key"), "columns": d.get("columns")} if "row_tag" in d else {})}  # C
                             for d in ans.get("dropped") or []]}
        if ans.get("cases"):  # A2: how many cases are shown or left out, and the closing question (desk.py)
            trace["cases"] = ans["cases"]
        if llm_text is not None:  # W0: the model's raw output, so a stored run can be checked again on CPU
            trace["llm_raw"] = llm_text
        if again:  # DEXRAG_AGAIN: the second reply, its seconds and the sentences it added (hr.citations reads their passages)
            trace["again"] = again
        if looked:  # DEXRAG_LOOKAGAIN: the second reply, its seconds, and the first one where llm_raw is now the second
            trace["lookagain"] = looked
        if own:  # DEXRAG_OWNWORDS: what the search with the customer's own words found beside the first, with the scores, and what was added
            trace["ownwords"] = own
        if kept:  # DEXRAG_KEEP: the passages of the last answer that were put behind those of the search
            trace["kept"] = kept
        if ans.get("completed"):  # DEXRAG_COMPLETE: the model's own words of each sentence the program added to (hr.citations)
            trace["completed"] = ans["completed"]
        if s1 is not None:  # S1 item 2: the decision table's row is the gate (spec F7)
            ans, trace["gate"], trace["s1"] = infer_scope.s1_reply(question, llm_text, ans, passages, s1)
        if show_line.on() and s1 is None and ans["status"] == "answer" and (under := show_line.lines(question, ans, passages)):
            trace["showline"] = under  # DEXRAG_SHOWLINE: desk.layout prints them; no part of the reply, which the next steps read
        if (s1 is None and not one and retrieved is None and not (inferred and inferred["scope"] and not (mvp4.s1_on() and inferred["gate"] == "protocol"))
                and (shown := (show_row.reply(question, llm_text, ans, passages) if show_row.on() else None)  # DEXRAG_SHOWROW: only where the customer would read "not found"
                     or (show_line.about(question, llm_text, ans, passages) if show_line.on() and chat is not None and chat.note.get("message_is") == desk.DOES else None))):
            ans, trace["status"], trace["showrow"] = shown, shown["status"], shown["showrow"]
        if one:  # W2: the reply says only this family's manuals print the key; no answer -> the ask-back as before
            ans = ({**ans, "reply": infer_scope.one_series_lead(one, question, mvp4.lang(question)) + "\n" + ans["reply"],
                    "state": {"pending": question, "candidates": [one], "inferred": True}}
                   if ans["status"] == "answer" else mvp4.answer({"id": "live", "question": question}, None, None))
        if inferred and inferred["scope"]:
            if ans["status"] == "answer":
                ans = {**ans, "reply": infer_scope.lead(inferred["scope"], inferred["gate"], mvp4.lang(question))
                       + "\n" + ans["reply"],  # as reason.ask_live: a "我用 X" reply finds the question again
                       "state": {"pending": question, "candidates": list(inferred["families"]), "inferred": True}}
            elif not (mvp4.s1_on() and inferred["gate"] == "protocol" and ans["status"] == "abstain"):
                # the inferred scope gave no answer: the ask-back as before. S1 F1 (spec_s1_gate.md; DEXRAG_S1=0 turns it off): a
                # model abstain under a protocol scope stays abstain; asking for a model cannot add protocol data
                ans = mvp4.answer({"id": "live", "question": question}, None, None)
        total_s = time.perf_counter() - t0

        claims_out = []
        for cl in ans.get("claims", []):
            doc_id, page_a, page_b = cl["cite"]
            claims_out.append(
                {
                    "text": cl["text"],
                    "title": self.titles.get(doc_id, doc_id),
                    "doc_id": doc_id,
                    "pages": [page_a, page_b],
                    "quote": cl["quote"],
                    # Flow-1 item 17: a further step prints this claim again; the notice mvp4.answer attached
                    # when it dropped the older revision's claim must travel with it
                    **({"revision_notices": cl["revision_notices"]} if cl.get("revision_notices") else {}),
                    **({"inferred": True} if cl.get("inferred") else {}),  # Truth-1: printed as an inference
                    **({"computed": cl["computed"]} if cl.get("computed") else {}),  # batch 2: the recomputed formulas
                    **({"row": cl["row"]} if cl.get("row") else {}),  # W1 (DEXRAG_ROWPRINT): the manual row shown
                }
            )
        return {
            "status": ans["status"],
            "reply": ans["reply"],
            "claims": claims_out,
            "timings": {
                "retrieval_s": round(retrieval_s, 4),
                "llm_s": round(llm_s, 4),
                "total_s": round(total_s, 4),
            },
            "model": self.model_name if self.replay is not None else self.llm_model,
            "trace": trace,
            **({"truth": ans["truth"]} if ans.get("truth") else {}),
            **({"state": ans["state"]} if ans.get("state") else {}),
        }


def make_handler(engine: DemoEngine):
    class DemoHandler(BaseHTTPRequestHandler):
        def log_message(self, fmt: str, *args) -> None:
            # Never log question text; only method, path, and status code.
            pass

        def _send_json(self, status: int, obj: object) -> None:
            body = (json.dumps(obj, ensure_ascii=False) + "\n").encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self) -> None:
            path = self.path.split("?", 1)[0]
            if path == "/":
                if not STATIC_INDEX.exists():
                    self._send_json(HTTPStatus.NOT_FOUND, {"error": "index.html not found"})
                    return
                body = STATIC_INDEX.read_bytes()
                self.send_response(HTTPStatus.OK)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            elif path == "/questions":
                if QUESTIONS_FILE.exists():
                    try:
                        qs = json.loads(QUESTIONS_FILE.read_text("utf-8"))
                    except Exception:
                        qs = []
                else:
                    qs = []
                self._send_json(HTTPStatus.OK, qs)
            else:
                self._send_json(HTTPStatus.NOT_FOUND, {"error": "not found"})

        def do_POST(self) -> None:
            path = self.path.split("?", 1)[0]
            if path != "/ask":
                self._send_json(HTTPStatus.NOT_FOUND, {"error": "not found"})
                return
            try:
                length = int(self.headers.get("Content-Length") or "0")
            except ValueError:
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": "invalid Content-Length"})
                return
            if length <= 0 or length > 65536:
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": "invalid request body size"})
                return
            raw = self.rfile.read(length)
            try:
                payload = json.loads(raw.decode("utf-8"))
            except Exception:
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": "invalid JSON"})
                return
            if not isinstance(payload, dict) or not isinstance(payload.get("question"), str):
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": "question must be a string"})
                return
            question = payload["question"].strip()
            if not question:
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": "question must not be empty"})
                return
            if len(payload["question"]) > MAX_QUESTION_CHARS or len(question) > MAX_QUESTION_CHARS:
                self._send_json(
                    HTTPStatus.BAD_REQUEST,
                    {"error": f"question exceeds {MAX_QUESTION_CHARS} characters"},
                )
                return
            try:
                handoff = followup_handoff(question, payload.get("state"), engine)
                if handoff is not None:
                    self._send_json(HTTPStatus.OK, handoff)
                    return
                typed, question = question, resolve_followup_question(question, payload.get("state"), engine)
                if len(question) > MAX_QUESTION_CHARS:
                    self._send_json(
                        HTTPStatus.BAD_REQUEST,
                        {"error": f"question exceeds {MAX_QUESTION_CHARS} characters"},
                    )
                    return
                res = ask_word(question, typed, payload.get("state"), engine, engine.ask(question, mode=payload.get("mode")))
            except Exception as exc:
                self._send_json(HTTPStatus.INTERNAL_SERVER_ERROR, {"error": str(exc)})
                return
            self._send_json(HTTPStatus.OK, {**res, "question": question}
                            if res.get("status") == "clarify" and payload.get("state") or question != typed else res)

    return DemoHandler


def create_server(host: str, port: int, engine: DemoEngine) -> ThreadingHTTPServer:
    return ThreadingHTTPServer((host, port), make_handler(engine))


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description="DEMO-1 HTTP server")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8800)
    ap.add_argument("--device", choices=("cuda", "cpu"), default="cuda")
    ap.add_argument("--replay", default=None, metavar="FILE")
    args = ap.parse_args(argv)

    engine = DemoEngine(device=args.device, replay=args.replay)
    srv = create_server(args.host, args.port, engine)
    print(f"ready ({engine.load_s:.2f}s) on http://{args.host}:{args.port}", flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()


if __name__ == "__main__":
    main()
