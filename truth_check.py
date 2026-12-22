"""Truth-1 (spec docs/briefs/2026-11-23/spec_truth1.md as amended by reviews/2026-11-23-fable-Truth1-spec.md):
a meaning check after the fact route's quote and number checks (mvp4.check checks no meaning).

T2 `verify`: one LLM call per reply; every claim of the reply, with the question, gets yes / partial / no.
T3 `apply`: yes stays; no moves to `dropped` (reason `truth: no`); partial stays as `inferred: true`, printed on a line of
its own after the fact lines, labelled as an inference. The reply stays an answer when (strict) one claim is yes, or
(lenient) one claim is yes or partial; otherwise it abstains. A failed check keeps the reply as it was.

Switches, read at call time: DEXRAG_TRUTH1=1 turns the check on (off otherwise; on by default only after T8);
DEXRAG_TRUTH1_RULE=strict|lenient (T7's written rule picks it; anything else is strict). The LLM is injected: this
module loads no model.
"""
from __future__ import annotations

import json
import os
import time
from pathlib import Path

import mvp4

PROMPT = Path(__file__).resolve().parent / "llm1_prompts" / "truth" / "verify.txt"
SCHEMA = {"type": "object", "additionalProperties": False, "required": ["verdicts"],
          "properties": {"verdicts": {"type": "array", "items": {
              "type": "object", "additionalProperties": False, "required": ["index", "verdict"],
              "properties": {"index": {"type": "integer"}, "verdict": {"type": "string", "enum": ["yes", "partial", "no"]}}}}}}
LABEL = {"zh": "推論（手冊未直接寫明）：", "en": "Inference (not stated in the manual): "}
RULES = ("strict", "lenient")


class Failed(Exception):
    """The check gave no usable verdicts; `kind` is the category reported (call, parse, count)."""

    def __init__(self, kind: str, detail: str = ""):
        super().__init__(f"{kind}: {detail}" if detail else kind)
        self.kind = kind


def enabled() -> bool:
    return os.environ.get("DEXRAG_TRUTH1") == "1"


def rule() -> str:
    value = os.environ.get("DEXRAG_TRUTH1_RULE", "strict")
    return value if value in RULES else "strict"


def lang_pair(claim: dict) -> str:
    """claim language / quote language (T2: the cross-language claims are reported apart)."""
    return f"{mvp4.written(claim.get('text', ''))}/{mvp4.written(claim.get('quote', ''))}"


def messages(question: str, claims: list[dict]) -> list[dict]:
    items = [{"index": i, "statement": cl.get("text", ""),
              "quote": cl.get("quote", "") + ("\n" + cl["quote_extra"] if cl.get("quote_extra") else "")}
             for i, cl in enumerate(claims, 1)]
    return [{"role": "system", "content": PROMPT.read_text("utf-8")},
            {"role": "user", "content": json.dumps({"question": question, "statements": items}, ensure_ascii=False)}]


def verify(llm, question: str, claims: list[dict]) -> list[str]:
    """One verdict per claim, in order. `llm(messages, schema) -> str`. Raises Failed."""
    try:
        raw = llm(messages(question, claims), SCHEMA)
    except Exception as exc:  # noqa: BLE001 — endpoint down, timeout, a cut body: the reply stands (T2)
        raise Failed("call", type(exc).__name__) from exc
    try:
        rows = json.loads(raw)["verdicts"]
        got = {int(r["index"]): r["verdict"] for r in rows}
    except (ValueError, KeyError, TypeError) as exc:
        raise Failed("parse", type(exc).__name__) from exc
    if len(rows) != len(claims) or sorted(got) != list(range(1, len(claims) + 1)) or \
            any(v not in ("yes", "partial", "no") for v in got.values()):
        raise Failed("count", f"{len(rows)} verdicts for {len(claims)} claims")
    return [got[i] for i in range(1, len(claims) + 1)]


def inference_lines(lg: str, inferred: list[dict], seen: set) -> list[str]:
    lines = []
    for cl in inferred:
        lines.append(f"{LABEL[lg]}{cl['text']}（{mvp4.where(lg, *cl['cite'])}）")
        for key, n in mvp4.claim_notices(lg, cl):
            if key not in seen:
                seen.add(key)
                lines.append(n)
    return lines


def apply(question: str, ans: dict, llm, how: str | None = None) -> dict:
    """T3 on an `answer` of mvp4.answer. Adds `truth` {status, rule, verdicts, lang_pairs, truth_s[, error]}."""
    how = how or rule()
    lg = mvp4.lang(question)
    claims = ans["claims"]
    t0 = time.perf_counter()
    try:
        verdicts = verify(llm, question, claims)
    except Failed as exc:
        return {**ans, "truth": {"status": "failed", "error": exc.kind, "rule": how,
                                 "truth_s": round(time.perf_counter() - t0, 4)}}
    truth = {"status": "ok", "rule": how, "verdicts": verdicts, "lang_pairs": [lang_pair(c) for c in claims],
             "truth_s": round(time.perf_counter() - t0, 4)}
    if all(v == "yes" for v in verdicts):
        return {**ans, "truth": truth}  # nothing changes: the reply is the one without the check
    facts = [cl for cl, v in zip(claims, verdicts) if v == "yes"]
    inferred = [cl | {"inferred": True} for cl, v in zip(claims, verdicts) if v == "partial"]
    dropped = list(ans.get("dropped") or []) + [cl | {"reason": "truth: no"} for cl, v in zip(claims, verdicts) if v == "no"]
    if not facts and not (how == "lenient" and inferred):
        return {"status": "abstain", "reply": mvp4.ABSTAIN[lg], "claims": [],
                "dropped": dropped + [cl | {"reason": "truth: partial"} for cl in inferred], "truth": truth}
    seen: set = set()
    body = []
    if facts:
        body.append(mvp4.render(lg, facts, "concise" if len(facts) == 1 else "detailed"))
        seen = {key for cl in facts for key, _ in mvp4.claim_notices(lg, cl)}
    body += inference_lines(lg, inferred, seen)
    return {**ans, "reply": "\n".join(body), "claims": facts + inferred, "dropped": dropped,
            "layout": "concise" if len(facts) <= 1 else "detailed", "truth": truth}


def endpoint(engine):
    """The live check's LLM: the engine's own endpoint and model, temperature 0, seed 0, thinking off (as
    flow.control calls it; DemoEngine.call_llm cannot be used, it pins mvp4.SCHEMA)."""
    import llm1_host
    import reason
    template = llm1_host.MODELS.get(engine.model_name, {}).get("template", {"enable_thinking": False})
    return lambda msgs, schema: reason.endpoint_llm(msgs, schema, engine.llm_url, engine.llm_model, template)


def gate(engine, question: str, ans: dict) -> dict:
    """The hook in DemoEngine._ask_fact: off, not an answer, or a replay engine without an injected checker -> as is."""
    if not enabled() or ans.get("status") != "answer":
        return ans
    llm = getattr(engine, "truth_llm", None)
    if llm is None:
        if engine.replay is not None:  # the replay engine has no model (T3)
            return ans
        llm = endpoint(engine)
    return apply(question, ans, llm)
