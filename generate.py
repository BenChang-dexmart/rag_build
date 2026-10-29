"""Generation-1 items 1-5 and 7 (MILESTONES): structured-claim generation from a frozen Evidence Package v2.

The generator reads only `answer_view` of a schema_version 2 package (fixed rule 6) and is called only when
decision.final == PASS (C6, asserted). Step 1 writes claims (constrained JSON, temperature 0); answer_check.py checks them;
a failure is rewritten once, a second failure is ABSTAIN `ANSWER_CHECK_FAILED` (D9); `status: insufficient` is ABSTAIN
`GEN_INSUFFICIENT`. Only verified claims are rendered: the deployed renderer is the R5 template (replies.py); `render: model`
is a report-only comparison whose output falls back to R5 when the render check fails.

Callers: run(package, call, setting=..., render=...) with call(step, messages, schema, max_tokens) ->
{"text", "tokens_in", "tokens_out", "seconds"}; the host passes a model caller (gen1_host.py), local replays pass
ReplayCaller(stored calls), local dry runs pass StubCaller.
  python3 generate.py --dry-run-dev [--setting G0|rows-context] [--stub good|insufficient|bad]   (no model; ids and counts only)
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import re
import sys
from pathlib import Path

import answer_check as AC
import replies

ROOT = Path(__file__).resolve().parent
REV = 1  # item 4: prompt revision (at most 3; r1 counts as one)
PROMPTS = ROOT / "gen1_prompts"
CLAIMS_MAX_TOKENS, RENDER_MAX_TOKENS = 768, 512  # item 5
SETTINGS, RENDERS = AC.SETTINGS, ("template", "model")
FEW_SHOT = ()  # item 4: none in r1 (listed)
DETERMINISM = {"temperature": 0, "seed": 0, "batch": 1, "thinking": "off", "claims": "JSON-schema constrained"}  # item 5
CONTEXT_HEADER = {"zh": "僅供參考，不可引用", "en": "context only — not citable"}  # item 1 rows-context
_S = {"type": "string", "maxLength": 400}
_N = {"anyOf": [{"type": "string", "maxLength": 400}, {"type": "null"}]}
CLAIMS_SCHEMA = {
    "type": "object", "additionalProperties": False, "required": ["status", "lang", "claims"],
    "properties": {
        "status": {"type": "string", "enum": ["answer", "insufficient"]},
        "lang": {"type": "string", "enum": ["zh", "en"]},
        "claims": {"type": "array", "maxItems": 8, "items": {
            "type": "object", "additionalProperties": False,
            "required": ["id", "kind", "product", "attribute", "value", "unit", "condition", "evidence", "support", "lookup_field",
                         "qualified", "text"],
            "properties": {
                "id": {"type": "string", "pattern": "^c[0-9]{1,2}$"}, "kind": {"type": "string", "enum": ["value", "statement"]},
                "product": {"anyOf": [{"type": "string", "enum": ["pji57", "pji78", "pji106"]}, {"type": "null"}]},
                "attribute": _S, "value": _N, "unit": _N, "condition": _N,
                "evidence": {"type": "array", "minItems": 1, "maxItems": 6, "items": {"type": "string", "maxLength": 120}},
                "support": {"type": "array", "minItems": 1, "maxItems": 4, "items": {
                    "type": "object", "additionalProperties": False, "required": ["id", "quote"],
                    "properties": {"id": {"type": "string", "maxLength": 120}, "quote": {"type": "string", "maxLength": 300}}}},
                "lookup_field": {"anyOf": [{"type": "null"}, {"type": "object", "additionalProperties": False,
                                                               "required": ["header", "index"],
                                                               "properties": {"header": {"type": "string", "maxLength": 120},
                                                                              "index": {"type": "integer", "minimum": 0, "maximum": 20}}}]},
                "qualified": {"type": "boolean"}, "text": _S}}}}}
_HAN = re.compile(r"[㐀-䶿一-鿿豈-﫿]")


def prompt(name: str) -> str:
    return (PROMPTS / f"r{REV}" / f"{name}.txt").read_text("utf-8")


def prompts_sha256() -> dict[str, str]:
    """Freeze part 1: every prompt file of this revision (claims, render, G1a)."""
    return {f.name: hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted((PROMPTS / f"r{REV}").glob("*.txt"))}


def schemas_sha256() -> str:
    import g1a
    return hashlib.sha256(json.dumps([CLAIMS_SCHEMA, g1a.G1A_SCHEMA], sort_keys=True).encode()).hexdigest()


def _sha(obj) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()


def lang_of(question: str) -> str:
    """Item 2: zh if the question has >= 2 Han characters, otherwise en."""
    return "zh" if len(_HAN.findall(question)) >= 2 else "en"


# --- input (item 1) ---------------------------------------------------------------------------------------------------------
def generator_input(package: dict, setting: str = "G0") -> dict:
    """The allow-listed projection of answer_view the generator sees: question, products, the 6 chunks in rank order
    (untruncated; no score, rank field, trace, provenance or manifest), and lookup rows only under rows-context / G1a."""
    if package.get("schema_version") != 2:
        raise ValueError("Generation-1 reads schema_version 2 packages only")
    if setting not in SETTINGS:
        raise ValueError(setting)
    v = package["answer_view"]
    if setting == "G0" and v.get("lookup"):
        raise SystemExit("G0 packages are built with lookup=False: this package carries lookup rows")
    ev = [{"id": e["chunk_id"], "document": e["title"], "section": " > ".join(e.get("section_path") or []),
           "product": e.get("product_id"), "pages": e["pages"], "text": e["text"]} for e in v["evidence"]]
    out = {"question": v["question"], "lang": lang_of(v["question"]), "products": list(v["products"]), "evidence": ev,
           "lookup": [], "setting": setting}
    if setting != "G0":
        out["lookup"] = [{"id": x["record_id"], "document": x["title"], "section": " > ".join(x["section_path"]),
                          "applicability": x["applicability"]["label"], "table_header": x["table_header"],
                          "row_text": x["row_text"], "pages": x["pages"], "match": x["match"],
                          "claim_restrictions": x["claim_restrictions"]} for x in v.get("lookup", [])]
    return out


def _pages(p) -> str:
    return f"p. {p[0]}" if p[0] == p[1] else f"pp. {p[0]}-{p[1]}"


def claims_messages(package: dict, setting: str = "G0", g1a_record: dict | None = None) -> list[dict]:
    gi = generator_input(package, setting)
    prods = ", ".join(f"{p}: {replies.FIRST_ALIAS[p]}" for p in gi["products"]) or "(none named)"
    ev = "\n\n".join(f"[{e['id']}] {e['document']} | {e['section']} | product: {e['product'] or 'null (protocol manual)'} | "
                     f"{_pages(e['pages'])}\n{e['text']}" for e in gi["evidence"])
    rules, lk = prompt("lookup_none"), ""
    if setting == "rows-context" and gi["lookup"]:
        rules = prompt("lookup_rules_context")
        lk = f"\nLookup rows ({CONTEXT_HEADER[gi['lang']]}):\n" + "\n\n".join(_row(x) for x in gi["lookup"])
    elif setting == "G1a" and gi["lookup"]:
        rules = prompt("lookup_rules_g1a")
        auth = sorted(g1a_record["record_ids"]) if g1a_record and g1a_record.get("verdict") == "answers" else []
        lk = (f"\nLookup rows (citable only if authorised; authorised ids: {', '.join(auth) or 'none'}):\n"
              + "\n\n".join(_row(x) for x in gi["lookup"]))
    system = prompt("claims_system").replace("{{LANG}}", gi["lang"]).replace("{{LOOKUP_RULES}}", rules.rstrip("\n"))
    user = prompt("claims_user").replace("{{QUESTION}}", gi["question"]).replace("{{PRODUCTS}}", prods) \
        .replace("{{EVIDENCE}}", ev).replace("{{LOOKUP}}", lk)
    return [{"role": "system", "content": system}, {"role": "user", "content": user}]


def _row(x: dict) -> str:
    return (f"[{x['id']}] {x['document']} | {x['section']} | {x['applicability']} | match: {x['match']} | "
            f"restrictions: {', '.join(x['claim_restrictions'])} | {_pages(x['pages'])}\n{x['table_header']}\n{x['row_text']}")


def rewrite_messages(first: list[dict], previous_text: str, failures: list[dict]) -> list[dict]:
    """Item 7: the same input plus the failure codes and the failing tokens (the previous output as the assistant turn)."""
    lines = "\n".join(f"- {f['code']} | {f['claim'] or '-'} | {f['detail'] or '-'}" for f in failures)
    return first + [{"role": "assistant", "content": previous_text},
                    {"role": "user", "content": prompt("claims_rewrite").replace("{{FAILURES}}", lines)}]


def render_messages(question: str, lang: str, claims: list[dict], quals: dict) -> list[dict]:
    """Item 3 render: model: the question, lang and the verified claims only (with record-derived qualifications)."""
    cl = [{k: c.get(k) for k in ("id", "kind", "product", "attribute", "value", "unit", "condition")}
          | {"quotes": [s["quote"] for s in c["support"]]} | ({"qualification": quals[c["id"]]} if c["id"] in quals else {})
          for c in claims]
    system = prompt("render_system").replace("{{LANG_NAME}}", "Traditional Chinese" if lang == "zh" else "English")
    user = prompt("render_user").replace("{{QUESTION}}", question).replace("{{CLAIMS}}", json.dumps(cl, ensure_ascii=False))
    return [{"role": "system", "content": system}, {"role": "user", "content": user}]


# --- the run (items 2, 3, 6, 7) ---------------------------------------------------------------------------------------------
class ContextOverflow(Exception):
    """Raised by a caller when the input does not fit the context: a recorded error, never a silent truncation (item 1)."""


def qualifications(claims: list[dict], package: dict, lookup_index=None) -> dict:
    """C4: the record-derived qualification text per lookup claim (verbatim next to the value in R5 and the render input)."""
    rows = {x["record_id"]: x for x in package["answer_view"].get("lookup", [])}
    out = {}
    for c in claims:
        recs = [e for e in c["evidence"] if AC.is_lookup_id(e)]
        if recs:
            ix = AC._index(package, lookup_index)
            out[c["id"]] = " / ".join(AC.qualification(ix.by_id[e], rows[e]["match"]) for e in recs)
    return out


def run(package: dict, call, *, setting: str = "G0", render: str = "template", lookup_index=None) -> dict:
    """One package -> one reply. Never calls the generator unless final == PASS (C6)."""
    if render not in RENDERS:
        raise ValueError(render)
    v = package["answer_view"]
    lang = lang_of(v["question"])
    res = {"setting": setting, "render": render, "lang": lang, "decision": v["decision"]["final"], "reply_type": None,
           "reason": None, "text": None, "footer": replies.FOOTER[lang], "claims": [], "citations": [],
           "check": {"first": None, "rewrite": False, "second": None}, "render_fallback": None, "calls": [], "g1a": None,
           "error": None, "template_text": None}
    generator_input(package, setting)  # allow-list / setting checks before anything
    if v["decision"]["final"] != "PASS":
        res["reply_type"], res["text"] = replies.non_pass(v, lang)
        res["reason"] = (v["decision"].get("reasons") or [None])[0]
        return res

    def do(step, msgs, schema, max_tokens):
        out = call(step, msgs, schema, max_tokens)
        res["calls"].append({"step": step, "messages_sha256": _sha(msgs), "text": out["text"], "tokens_in": out.get("tokens_in"),
                             "tokens_out": out.get("tokens_out"), "seconds": out.get("seconds"),
                             "hit_max": out.get("tokens_out") is not None and out["tokens_out"] >= max_tokens})
        return out["text"]

    def abstain(reason):
        res["reply_type"], res["reason"], res["text"] = "R1", reason, replies.TEMPLATES["R1"][lang]
        return res
    try:
        g1a_rec = None
        if setting == "G1a":
            import g1a
            if g1a.needed(package):
                g1a_rec = g1a.record(do("g1a", g1a.messages(package), g1a.G1A_SCHEMA, g1a.G1A_MAX_TOKENS), package)
            res["g1a"] = g1a_rec
        first = claims_messages(package, setting, g1a_rec)
        text = do("claims1", first, CLAIMS_SCHEMA, CLAIMS_MAX_TOKENS)
        chk = AC.check(text, package, setting=setting, g1a_record=g1a_rec, lookup_index=lookup_index)
        res["check"]["first"] = chk["codes"]
        if not chk["ok"]:
            res["check"]["rewrite"] = True
            text = do("claims2", rewrite_messages(first, text, chk["failures"]), CLAIMS_SCHEMA, CLAIMS_MAX_TOKENS)
            chk = AC.check(text, package, setting=setting, g1a_record=g1a_rec, lookup_index=lookup_index)
            res["check"]["second"] = chk["codes"]
            if not chk["ok"]:
                return abstain("ANSWER_CHECK_FAILED")
        o = chk["parsed"]
        if o["status"] == "insufficient":
            return abstain("GEN_INSUFFICIENT")
        claims = o["claims"]
        quals = qualifications(claims, package, lookup_index)
        res["claims"] = claims
        res["citations"] = sorted({replies.citation_text(e, v) for c in claims for e in c["evidence"]})
        res["reply_type"] = "answer"
        tmpl = replies.template_reply(claims, v, lang, quals)
        res["template_text"] = tmpl  # the deployed R5 text, kept beside a model render (same verified claims, item 3)
        if render == "template":
            res["text"] = tmpl
        else:
            txt = do("render", render_messages(v["question"], lang, claims, quals), None, RENDER_MAX_TOKENS)
            bad = replies.render_check(txt, claims)
            res["render_fallback"] = bool(bad)
            res["render_problems"] = bad
            res["text"] = tmpl if bad else replies.tags_to_citations(txt, claims, v, lang)
        return res
    except ContextOverflow as e:
        res["error"] = f"CONTEXT_OVERFLOW: {e}"
        return abstain("CONTEXT_OVERFLOW")


# --- callers ---------------------------------------------------------------------------------------------------------------
class ReplayCaller:
    """Replays stored call texts in order (host output `calls`), verifying each messages_sha256: a local re-run of run()
    reproduces the host result exactly or refuses."""

    def __init__(self, calls: list[dict]):
        self.calls, self.i = list(calls), 0

    def __call__(self, step, messages, schema, max_tokens):
        if self.i >= len(self.calls):
            raise SystemExit("replay: more calls than stored")
        c = self.calls[self.i]
        self.i += 1
        if c["step"] != step or c["messages_sha256"] != _sha(messages):
            raise SystemExit(f"replay: stored call {self.i} differs (step / messages_sha256)")
        return {k: c[k] for k in ("text", "tokens_in", "tokens_out", "seconds")}


class StubCaller:
    """No model: canned outputs for local dry runs and tests. mode good: one statement claim quoting the first line of the
    top passage; insufficient; bad: an uncited value claim (exercises D9); bad-then-good."""

    def __init__(self, package: dict, mode: str = "good"):
        self.p, self.mode, self.n = package, mode, 0

    def claims(self, ok: bool) -> str:
        v = self.p["answer_view"]
        if not ok:
            return json.dumps({"status": "answer", "lang": lang_of(v["question"]), "claims": [
                {"id": "c1", "kind": "value", "product": None, "attribute": "x", "value": "99999", "unit": None, "condition": None,
                 "evidence": [], "support": [], "lookup_field": None, "qualified": False, "text": "x"}]})
        # first whole quotable segment (decision 16: line / sentence / row / long-sentence clause, <= 300 characters)
        pick = next(((e, seg["text"]) for e in v["evidence"] for seg in AC.segments(e["text"])
                     if len(seg["text"]) <= 300 and seg["text"].strip()), None)
        if pick is None:
            return json.dumps({"status": "insufficient", "lang": lang_of(v["question"]), "claims": []})
        e, line = pick
        prod = e["product_id"] if e.get("product_id") in v["products"] else None
        claim = {"id": "c1", "kind": "statement", "product": prod, "attribute": "document text", "value": None, "unit": None,
                 "condition": None, "evidence": [e["chunk_id"]], "support": [{"id": e["chunk_id"], "quote": line}],
                 "lookup_field": None, "qualified": False, "text": line}
        return json.dumps({"status": "answer", "lang": lang_of(v["question"]), "claims": [claim]}, ensure_ascii=False)

    def __call__(self, step, messages, schema, max_tokens):
        self.n += 1
        if step == "render":
            text = "stub render [c1]"
        elif step == "g1a":
            text = json.dumps({"verdict": "no", "attribute": "", "condition": None, "record_ids": []})
        elif self.mode == "insufficient":
            text = json.dumps({"status": "insufficient", "lang": lang_of(self.p["answer_view"]["question"]), "claims": []})
        elif self.mode == "bad":
            text = self.claims(False)
        elif self.mode == "bad-then-good":
            text = self.claims(step == "claims2")
        else:
            text = self.claims(True)
        return {"text": text, "tokens_in": sum(len(m["content"]) for m in messages), "tokens_out": len(text), "seconds": 0.0}


# --- local dry run (dev only; no model) --------------------------------------------------------------------------------------
def dry_run_dev(setting: str = "G0", mode: str = "good", limit: int | None = None) -> dict:
    """Every dev question through package2 replay (lookup=False for G0, True for rows-context) and run() with StubCaller:
    exercises allow-list, C6, checks, D9, R5 and templates end to end. Counts and ids only; nothing written."""
    import llm1
    import package as P
    import package2 as P2
    sets = llm1.dev_sets()
    be = P.ReplayBackend(sets)
    out = collections.Counter()
    first = collections.Counter()
    gen_calls_non_pass = 0
    tin = []
    n = 0
    for s, qs in sets.items():
        for q in qs:
            if limit is not None and n >= limit:
                break
            n += 1
            pk = P2.build(q["question"], be, lookup=setting != "G0")
            st = StubCaller(pk, mode)
            res = run(pk, st, setting=setting)
            out[f"{res['decision']}->{res['reply_type']}:{res['reason']}"] += 1
            for c in res["check"]["first"] or []:
                first[c] += 1
            if res["decision"] != "PASS" and st.n:
                gen_calls_non_pass += 1
            tin += [c["tokens_in"] for c in res["calls"] if c["step"] == "claims1"]
            if res["reply_type"] == "answer":
                assert "stub render" not in res["text"]
    return {"n": n, "setting": setting, "stub": mode, "outcomes": dict(sorted(out.items())), "first_pass_codes": dict(sorted(first.items())),
            "generator_called_on_non_pass": gen_calls_non_pass,
            "claims_prompt_chars": {"max": max(tin, default=None), "n": len(tin)},
            "note": "stub caller (no model): checks the plumbing, not answer quality; 未經人工核對"}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dry-run-dev", action="store_true")
    ap.add_argument("--setting", default="G0", choices=("G0", "rows-context"))
    ap.add_argument("--stub", default="good", choices=("good", "insufficient", "bad", "bad-then-good"))
    ap.add_argument("--limit", type=int)
    a = ap.parse_args()
    if not a.dry_run_dev:
        ap.error("pick --dry-run-dev")
    print(json.dumps(dry_run_dev(a.setting, a.stub, a.limit), ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.modules["generate"] = sys.modules["__main__"]
    sys.exit(main())
