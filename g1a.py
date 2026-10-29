"""Generation-1 item 15 (MILESTONES): the G1a authorisation record (experimental setting, decision 7). The package is never
mutated (package2.py stays byte-unchanged). G1a never changes a decision; G1b is out of scope.

One fresh call with the G1a prompt over the full binding passages, built as package2 builds them (the 6 document passages,
then one passage per lookup row), when a package has lookup rows and final PASS. The record
{full_binding_sha256, submitted_digest, verdict, attribute, condition, record_ids} is valid only if verdict == "answers"
(partial does not suffice), record_ids is a subset of the package rows and submitted_digest == full_ans_input_sha256.

Interpretation (reported): the G1a messages use the G1a prompt, so their own sha can never equal full_ans_input_sha256 (the
LLM-ANS messages). `submitted_digest` is therefore the sha256 of the LLM-ANS full-input messages rebuilt from exactly the
passages this call submitted; it equals full_ans_input_sha256 only when the submitted passages are the full binding. The G1a
messages' own sha is recorded beside it (`messages_sha256`).
"""
from __future__ import annotations

import hashlib
import json

import llm1
import package as P
import package2 as P2
import retrieve as r

import generate

G1A_SCHEMA = {"type": "object", "additionalProperties": False, "required": ["verdict", "attribute", "condition", "record_ids"],
              "properties": {"verdict": {"type": "string", "enum": ["answers", "partial", "no"]},
                             "attribute": {"type": "string", "maxLength": 200},
                             "condition": {"anyOf": [{"type": "string", "maxLength": 200}, {"type": "null"}]},
                             "record_ids": {"type": "array", "maxItems": 24, "items": {"type": "string"}}}}
G1A_MAX_TOKENS = 512


def needed(package: dict) -> bool:
    v = package["answer_view"]
    return bool(v.get("lookup")) and v["decision"]["final"] == "PASS"


def passages(package: dict) -> list[str]:
    """The full binding passages exactly as package2.full_ans_messages builds them."""
    v = package["answer_view"]
    proj = P.projection(v["evidence"])
    docs = [f"[{i}] {c['title']} / {c.get('section_title') or ''}\n{c['text']}" for i, c in enumerate(proj[:r.GATE_N], 1)]
    return docs + [P2.lookup_passage(i, x) for i, x in enumerate(v["lookup"], len(docs) + 1)]


def submitted_digest(question: str, parts: list[str]) -> str:
    """sha256 of the LLM-ANS full-input messages over these passages (equals full_ans_input_sha256 iff they are the binding)."""
    user = llm1._prompt("ans_user").replace("{{QUESTION}}", question).replace("{{PASSAGES}}", "\n\n".join(parts))
    return P._sha([{"role": "system", "content": llm1._prompt("ans_system")}, {"role": "user", "content": user}])


def messages(package: dict) -> list[dict]:
    v = package["answer_view"]
    ids = ", ".join(x["record_id"] for x in v["lookup"])
    user = (generate.prompt("g1a_user").replace("{{QUESTION}}", v["question"]).replace("{{PASSAGES}}", "\n\n".join(passages(package)))
            .replace("{{RECORD_IDS}}", ids))
    return [{"role": "system", "content": generate.prompt("g1a_system")}, {"role": "user", "content": user}]


def record(text: str, package: dict) -> dict:
    """Parse one G1a output into the record (a parse failure gives verdict 'no', counted by `parse_failed`)."""
    v, tr = package["answer_view"], package["trace"]
    try:
        o = json.loads(text)
        verdict, attr, cond, ids = o["verdict"], o["attribute"], o["condition"], o["record_ids"]
        if verdict not in ("answers", "partial", "no") or not isinstance(ids, list) or not isinstance(attr, str) \
                or not (cond is None or isinstance(cond, str)):
            raise ValueError
        bad = False
    except (ValueError, KeyError, TypeError):
        verdict, attr, cond, ids, bad = "no", "", None, [], True
    msgs = messages(package)
    return {"full_binding_sha256": tr["full_binding_sha256"], "submitted_digest": submitted_digest(v["question"], passages(package)),
            "messages_sha256": P._sha(msgs), "verdict": verdict, "attribute": attr, "condition": cond,
            "record_ids": [str(i) for i in ids], "parse_failed": bad}


def valid(rec: dict | None, package: dict) -> bool:
    """Valid only for this package: answers, record_ids within the package rows, digests equal to its full binding."""
    if not rec:
        return False
    v, tr = package["answer_view"], package["trace"]
    rows = {x["record_id"] for x in v.get("lookup", [])}
    return (rec.get("verdict") == "answers" and bool(rec.get("record_ids")) and set(rec["record_ids"]) <= rows
            and rec.get("full_binding_sha256") == tr["full_binding_sha256"]
            and rec.get("submitted_digest") == tr["full_ans_input_sha256"] and not rec.get("parse_failed"))


def code_sha() -> str:
    """Freeze part 1: g1a.py blob."""
    import pathlib
    return hashlib.sha1(b"blob %d\0" % len(b := pathlib.Path(__file__).read_bytes()) + b).hexdigest()
