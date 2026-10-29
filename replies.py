"""Generation-1 items 3 and 9 (MILESTONES): fixed reply templates R1-R5 (wording decided by claude_2; sha256 in freeze
part 1), the deployed template renderer (R5: only checked fields and verbatim quotes, never claim.text or model prose) and
the render check for the report-only `render: model` comparison.
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

import answer_check as AC

ROOT = Path(__file__).resolve().parent
REG = json.loads((ROOT / "product_registry.json").read_text("utf-8"))["products"]
FIRST_ALIAS = {p: e["aliases"][0] for p, e in REG.items()}  # item 9: PJI57 / PJI78 / PJI106
NO_PRODUCT = {"zh": "手冊未標示適用機種", "en": "the manual does not state the applicable model"}  # en: claude_2's rendering
FOOTER = {"zh": "內部草稿：請先核對引用再回覆客人", "en": "Internal draft: check the citations before replying"}
TEMPLATES = {  # item 9, verbatim
    "R1": {"zh": "抱歉，目前的產品文件中找不到這個問題的明確答案。若您能提供產品型號與使用情境，我們會轉請技術人員確認。",
           "en": "Sorry, our product documents do not give a clear answer to this question. If you share the product model and how "
                 "you are using it, we will pass it to our technical team."},
    "R2": {"zh": "這個問題的答案會依產品而不同。請問您使用的是哪一款產品？（例如：{products}）",
           "en": "The answer depends on the product. Which product are you using? (for example: {products})"},
    "R3": {"zh": "目前文件中找不到這個問題的答案。若您指的是特定產品，請告訴我們型號（例如：{products}），我們再為您查詢。",
           "en": "Our documents do not answer this question. If you mean a specific product, tell us the model (for example: "
                 "{products}) and we will look again."},
    "R5_head": {"zh": "根據文件：", "en": "According to our documents:"},
    "R5_value": {"zh": "{product}的{attribute}：{value_unit}{condition}〔{citation}〕",
                 "en": "{attribute} of {product}: {value_unit}{condition} [{citation}]"},
    "R5_condition": {"zh": "（條件：{condition}）", "en": " (condition: {condition})"},
    "R5_qualification": {"zh": "（表格脈絡：{qualification}）", "en": " (table context: {qualification})"},
    "R5_statement": {"zh": "文件原文：{quotes}", "en": "Document text: {quotes}"},
    "R5_quote": {"zh": "「{quote}」〔{citation}〕", "en": "\"{quote}\" [{citation}]"},
}
SEP = {"zh": "、", "en": ", "}


def templates_sha256() -> str:
    """Freeze part 1: the template table sha."""
    return hashlib.sha256(json.dumps({"TEMPLATES": TEMPLATES, "FOOTER": FOOTER, "NO_PRODUCT": NO_PRODUCT}, sort_keys=True,
                                     ensure_ascii=False).encode()).hexdigest()


def products_text(view: dict, lang: str) -> str:
    """Item 9: first alias of each distinct non-null product_id in the evidence (first-appearance order); none -> all three
    (registry order)."""
    seen = []
    for e in view.get("evidence", []):
        if e.get("product_id") and e["product_id"] not in seen:
            seen.append(e["product_id"])
    return SEP[lang].join(FIRST_ALIAS[p] for p in (seen or list(REG)))


def non_pass(view: dict, lang: str) -> tuple[str, str]:
    """Item 9 for a non-PASS `final` (and for generation-side ABSTAINs, which use R1): (reply type, text without footer).
    R3 only for reason CLARIFY_LLM_NO / hint name_product (Gate-2 on); ESCALATE is asserted unreachable (D4)."""
    d = view["decision"]
    if d["final"] == "ESCALATE":
        raise AssertionError("R4 / ESCALATE is not used (D4)")
    if d["final"] == "CLARIFY":
        return "R2", TEMPLATES["R2"][lang].format(products=products_text(view, lang))
    if d["final"] == "ABSTAIN" and ("CLARIFY_LLM_NO" in (d.get("reasons") or []) or d.get("hint") == "name_product"):
        return "R3", TEMPLATES["R3"][lang].format(products=products_text(view, lang))
    if d["final"] in ("ABSTAIN", "PASS"):  # PASS here = a generation-side ABSTAIN (GEN_INSUFFICIENT / ANSWER_CHECK_FAILED)
        return "R1", TEMPLATES["R1"][lang]
    raise AssertionError(f"unknown decision {d['final']!r}")


def citation_text(cid: str, view: dict) -> str:
    """Tags become citations: chunk id + stored pages / page range; lookup: record id + chunk id + pages."""
    import package2 as P2
    for e in view["evidence"]:
        if e["chunk_id"] == cid:
            return f"{cid} {P2.pages_text(e['pages'])}"
    for x in view.get("lookup", []):
        if x["record_id"] == cid:
            return f"{cid} ({x['chunk_id']} {P2.pages_text(x['pages'])})"
    raise KeyError(cid)


def template_reply(claims: list[dict], view: dict, lang: str, qualifications: dict | None = None) -> str:
    """R5 (deployed renderer, Codex A2 change 2): only checked fields in fixed phrasing. Value claims: product (first alias
    or 手冊未標示適用機種), attribute, value, unit, condition, citation; lookup claims plus the record-derived qualification;
    statement claims: the verbatim support quotes with their citations. claim.text is never emitted."""
    q = qualifications or {}
    lines = [TEMPLATES["R5_head"][lang]]
    for c in claims:
        if c["kind"] == "value":
            vu = " ".join(x for x in (c["value"], c.get("unit") or "") if x)
            cond = TEMPLATES["R5_condition"][lang].format(condition=c["condition"]) if c.get("condition") else ""
            if c["id"] in q:
                cond += TEMPLATES["R5_qualification"][lang].format(qualification=q[c["id"]])
            prod = FIRST_ALIAS[c["product"]] if c.get("product") else NO_PRODUCT[lang]
            cite = "；".join(citation_text(e, view) for e in c["evidence"]) if lang == "zh" else "; ".join(citation_text(e, view) for e in c["evidence"])
            lines.append(TEMPLATES["R5_value"][lang].format(product=prod, attribute=c["attribute"], value_unit=vu, condition=cond, citation=cite))
        else:
            qs = "".join(TEMPLATES["R5_quote"][lang].format(quote=s["quote"], citation=citation_text(s["id"], view)) for s in c["support"])
            if c["id"] in q:
                qs += TEMPLATES["R5_qualification"][lang].format(qualification=q[c["id"]])
            lines.append(TEMPLATES["R5_statement"][lang].format(quotes=qs))
    return "\n".join(lines)


def with_footer(text: str, lang: str) -> str:
    return f"{text}\n\n{FOOTER[lang]}"


# --- render check for `render: model` (item 3) ------------------------------------------------------------------------------
_TAG = re.compile(r"\[(c\d+)\]")
_SENT = re.compile(r"(?:[^。．!?！？；;\n.]|\.(?=\S))+(?:[。．!?！？；;.]|$)?(?:\s*\[c\d+\])*")  # a sentence plus its trailing tags


def tags_to_citations(text: str, claims: list[dict], view: dict, lang: str) -> str:
    """Item 3: after the render check passes, each [cN] becomes its claim's citations (chunk id + pages; lookup: record id +
    chunk id + pages)."""
    by = {c["id"]: c for c in claims}
    sep = "；" if lang == "zh" else "; "
    wrap = ("〔", "〕") if lang == "zh" else ("[", "]")
    return _TAG.sub(lambda m: wrap[0] + sep.join(citation_text(e, view) for e in by[m[1]]["evidence"]) + wrap[1], text)


def render_check(text: str, claims: list[dict]) -> list[str]:
    """Every [cN] names a verified claim; every sentence with a number, unit, hex value, object index, parameter number or
    model name carries a tag, and every such token occurs (B2-normalised) in the tagged claims. Limit: prose without such
    tokens is not checked (judges only)."""
    by = {c["id"]: c for c in claims}
    bad = [f"unknown tag {t}" for t in sorted(set(_TAG.findall(text))) if t not in by]
    for s in (m.group() for m in _SENT.finditer(text) if m.group().strip()):
        f = AC.forms(_TAG.sub(" ", s))
        if not any(f[k] for k in ("hex", "param", "num", "unit", "model")):
            continue
        tags = [t for t in _TAG.findall(s) if t in by]
        if not tags:
            bad.append("an untagged sentence carries a number or identifier")
            continue
        pool = " ".join(" ".join([c.get("value") or "", c.get("unit") or "", c.get("attribute") or "", c.get("condition") or "",
                                  FIRST_ALIAS.get(c.get("product") or "", ""), " ".join(x["quote"] for x in c["support"])])
                        for c in (by[t] for t in tags))
        miss = AC.missing_forms(f, AC.forms(pool))
        if miss:
            bad.append("tokens not in the tagged claims: " + ", ".join(miss))
    return bad
