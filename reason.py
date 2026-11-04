#!/usr/bin/env python3
"""Reason-1 opt-in routing, selection, and evidence-checked engineering advice."""
from __future__ import annotations

import argparse
import json
import os
import re
import time
from pathlib import Path
from urllib.request import Request, urlopen

import cases
import mvp4
import retrieve
import spec_v3

ROOT = Path(__file__).resolve().parent
ROUTING_REPLY = "價格、交期與保固請洽業務窗口確認。"
HANDOFF = "手冊與案例查無資料，建議轉工程師"
LABELS = ("fact", "selection", "reasoning", "business")
TYPE_SCHEMA = {"type": "object", "properties": {"route": {"type": "string", "enum": list(LABELS)}}, "required": ["route"]}
SELECT_SCHEMA = {"type": "object", "properties": {"field": {"type": "string", "enum": list(spec_v3.FIELDS)},
               "lo": {"type": ["number", "null"]}, "hi": {"type": ["number", "null"]}}, "required": ["field", "lo", "hi"]}
CLAIM_SCHEMA = {"type": "object", "properties": {
    "facts": {"type": "array", "items": {"type": "object", "properties": {
        "text": {"type": "string"}, "passage": {"type": "integer"}, "quote": {"type": "string"}},
        "required": ["text", "passage", "quote"]}},
    "advice": {"type": "array", "items": {"type": "object", "properties": {
        "text": {"type": "string"}, "premises": {"type": "array", "items": {"type": ["integer", "string"]}},
        "product": {"type": ["string", "null"]}, "conditions": {"type": "string"},
        "kind": {"type": "string", "enum": ["check_item", "possible_cause", "action"]}},
        "required": ["text", "premises", "product", "conditions", "kind"]}},
    "calc": {"type": ["object", "null"], "properties": {"fn": {"type": "string"},
        "inputs": {"type": "object", "properties": {"mass_kg": {"type": "number"}, "arm_m": {"type": "number"}},
        "required": ["mass_kg", "arm_m"]}}, "required": ["fn", "inputs"]}},
    "required": ["facts", "advice", "calc"]}
VERDICT_SCHEMA = {"type": "object", "properties": {"verdict": {"type": "string", "enum": ["yes", "no", "partial"]}},
                  "required": ["verdict"]}
BUSINESS = re.compile(r"價格|價位|報價|多少錢|交期|保固|warranty|price|lead\s*time", re.I)
SELECT_WORD = re.compile(r"哪款|哪些|推薦|which|recommend|符合|適合|meet|suitable", re.I)
FIELD_WORD = re.compile(r"溫度|極冷|極熱|\d+\s*度|temperature|電壓|voltage|電流|current|功率|power|IP|防護|feedback|回授|通訊|interface|儲存|CANopen|EtherCAT|Modbus|RS-485|Encoder|Hall|編碼器", re.I)
NAMED_VALUE = re.compile(r"CANopen|EtherCAT|Modbus|RS-485|Encoder|Hall|編碼器", re.I)
MASS = re.compile(r"(?<![\d.])(\d+(?:\.\d+)?)\s*(?:kg|公斤|千克)(?![A-Za-z0-9])", re.I)
ARM = re.compile(r"(?<![\d.])(\d+(?:\.\d+)?)\s*(cm|公分|m|公尺|米)(?![A-Za-z0-9])", re.I)


def parse(raw: str) -> dict:
    try:
        obj = json.loads(re.sub(r"<think>.*?</think>", "", raw, flags=re.S).strip())
        return obj if isinstance(obj, dict) else {}
    except (TypeError, ValueError):
        return {}


def route(question: str, llm) -> tuple[str, bool]:
    business = bool(BUSINESS.search(question))
    mixed = business and bool(FIELD_WORD.search(question))
    if mixed:
        return "fact", True
    if business:
        return "business", False
    if SELECT_WORD.search(question) and selection_params(question, lambda *_: "{}"):
        return "selection", False
    try:
        o = parse(llm([{"role": "system", "content": "Classify the user's request as fact, selection, reasoning, or business. Use fact if uncertain. Return JSON only."},
                       {"role": "user", "content": question}], TYPE_SCHEMA))
        label = o.get("route")
        if label == "selection" and not selection_params(question, lambda *_: "{}"):
            label = "fact"
        return (label if label in LABELS else "fact"), False
    except Exception:
        return "fact", False


def selection_params(question: str, llm) -> dict | None:
    q = question.lower()
    field = ("storage_temp" if re.search(r"儲存|storage", q) else "operating_temp") if re.search(r"溫度|極冷|極熱|\d+\s*度|temperature|storage", q) else None
    field = field or next((f for rx, f in ((r"電壓|voltage", "supply_voltage"), (r"峰值電流|peak.current", "peak_current"),
                                       (r"電流|current", "rated_current"), (r"功率|power", "rated_power"),
                                       (r"IP|防護", "ip_rating"), (r"回授|feedback|Encoder|Hall|編碼器", "feedback"),
                                       (r"通訊|interface|CANopen|EtherCAT|Modbus|RS-485", "interfaces")) if re.search(rx, q, re.I)), None)
    nums = re.findall(r"(?<![0-9A-Za-z.])[-−]?\d+(?:\.\d+)?", q)
    lo = hi = None
    span = re.search(r"(?<![0-9A-Za-z.])([−-]?\d+(?:\.\d+)?)\s*(?:~|～|到|至|－|to)\s*([−-]?\d+(?:\.\d+)?)", q)
    if field and span:
        lo, hi = sorted(float(n.replace("−", "-")) for n in span.groups())
    elif field and len(nums) == 1:
        lo = float(nums[0].replace("−", "-")) if re.search(r"至少|以上|>=|at.least", q) else None
        hi = float(nums[0].replace("−", "-")) if re.search(r"以下|<=|at.most", q) else None
    named = field in ("interfaces", "feedback") and bool(NAMED_VALUE.search(question))
    if field and (lo is not None or hi is not None or named):
        return {"field": field, "lo": lo, "hi": hi}
    try:
        o = parse(llm([{"role": "system", "content": "Map the selection question to one typed field and an inclusive numeric interval. Never use storage temperature for operating temperature. Return JSON."},
                       {"role": "user", "content": question}], SELECT_SCHEMA))
        return o if o.get("field") in spec_v3.FIELDS and (o.get("lo") is not None or o.get("hi") is not None or
                   (o["field"] in ("interfaces", "feedback") and bool(NAMED_VALUE.search(question)))) else None
    except Exception:
        return None


def selection(question: str, llm, products: list[str], recs: list[dict] | None = None) -> dict:
    p = selection_params(question, llm)
    if not p:
        return {"status": "abstain", "reply": HANDOFF, "claims": []}
    universe = recs if recs is not None else spec_v3.load()
    if products:
        universe = [r for r in universe if r["product"] in products]
    if not any(r["kind"] == "universe" for r in universe):
        return {"status": "abstain", "route": "selection", "reply": "比較不完整；此產品未列入規格表，建議轉工程師。", "claims": []}
    result = spec_v3.select(universe, **p)
    term = None
    if p["field"] in ("interfaces", "feedback", "ip_rating"):
        term = next((t for t in ("CANopen", "EtherCAT", "RS-485", "Modbus", "Hall", "Encoder", "IP65", "IP54") if t.casefold() in question.casefold()), None)
        if term:
            yes, no = [], []
            for m in result["meets"]:
                (yes if any(term.casefold() in r.get("value", "").casefold() for r in m["evidence"]) else no).append(m)
            result["meets"], result["fails"] = yes, result["fails"] + no
    lines, claims = [], []
    for m in result["meets"]:
        e = next((r for r in m["evidence"] if term and term.casefold() in r.get("value", "").casefold()), m["evidence"][0])
        line = f"{m['model']}：{e['value']}（{mvp4.where(mvp4.lang(question), e['doc_id'], e['page'], e['page'])}；原文：{e['quote']}）"
        lines.append(line)
        claims.append({"text": line, "quote": e["quote"], "cite": [e["doc_id"], e["page"], e["page"]]})
    if not result["meets"] and result["complete"]:
        lines.append("已列且欄位完整的型號中沒有符合條件者。")
    if not result["complete"]:
        lines.append("比較不完整；缺少欄位的型號：" + "、".join(m for _, m in result["missing"]))
    return {"status": "answer", "route": "selection", "reply": "手冊依據\n" + "\n".join(lines) + "\n工程建議（依據已核對）\n請向工程部確認適用條件。",
            "claims": claims, "selection": p, "coverage": {"complete": result["complete"], "missing": result["missing"],
                                                       "candidate_n": len(result["meets"]) + len(result["fails"]) + len(result["missing"])}}


def load_torque(mass_kg: float, arm_m: float) -> float:
    if not 0 <= mass_kg <= 100000 or not 0 <= arm_m <= 1000:
        raise ValueError("invalid geometry")
    return mass_kg * 9.80665 * arm_m


def sizing_inputs(question: str) -> tuple[float, float] | None:
    if not re.search(r"力矩|轉矩|torque", question, re.I):
        return None
    mass, arm = MASS.search(question), ARM.search(question)
    if not mass or not arm:
        return None
    m, length = float(mass[1]), float(arm[1])
    if arm[2].lower() in ("cm", "公分"):
        length /= 100
    try:
        load_torque(m, length)
    except ValueError:
        return None
    return m, length


def case_passage(case: dict, fallback_doc: str) -> dict:
    return {"doc_id": fallback_doc, "title": f"工程案例 #{case['id']}", "pages": [1, 1],
            "text": case["text"], "case": case}


def evidence(question: str, manual: list[dict], products: list[str]) -> list[dict]:
    out = list(manual)
    fallback_doc = manual[0]["doc_id"] if manual else next(iter(mvp4.titles()))
    out += [case_passage(c, fallback_doc) for c in cases.search(question, products)]
    # Add only matching product and field rows; every quote is already checked during spec_v3 build.
    f = selection_params(question, lambda *_: "{}")
    field = f["field"] if f else ("supply_voltage" if re.search(r"電壓|電池|UV|voltage|battery", question, re.I) else
                                  "peak_current" if re.search(r"電流|OC|current", question, re.I) else None)
    if field:
        for r in spec_v3.load():
            if r["kind"] == "spec" and r["field"] == field and r["product"] in products:
                out.append({"doc_id": r["doc_id"], "title": mvp4.titles()[r["doc_id"]],
                            "pages": [r["page"], r["page"]], "text": r["quote"]})
                if len(out) >= len(manual) + 6:
                    break
    return out


def reasoning_messages(question: str, passages: list[dict], max_chars: int | None = None) -> list[dict]:
    per_passage = max(1, max_chars // max(len(passages), 1)) if max_chars else None
    blocks = "\n\n".join(f"[{i}] {c['title']} ({c['pages'][0]}-{c['pages'][-1]})" +
                         (f"\nCase product: {c['case']['product']}; conditions: {c['case']['conditions']}" if "case" in c else "") +
                         f"\n{c['text'][:per_passage] if per_passage else c['text']}" for i, c in enumerate(passages, 1))
    return [{"role": "system", "content": "Return JSON facts, advice, calc. Each fact must cite a numbered passage and verbatim quote. Advice premises are 1-based fact indices or case passage numbers. Advice must follow only those premises; state product and conditions. Never assert a diagnosis or suitability. Optional calc only load_torque with mass_kg and arm_m; no suitability verdict."},
            {"role": "user", "content": f"Question: {question}\nPassages:\n{blocks}"}]


def _case_check(claim: dict, passages: list[dict], question: str) -> tuple | str:
    """Use mvp4.check's quote and number gate. Its page result is replaced by the case ID."""
    c = passages[claim["passage"] - 1]
    quote = mvp4.mvp_index.ws(claim.get("quote", ""))
    if not mvp4.has(quote, mvp4.mvp_index.ws(c["text"])):
        return "quote not in case"
    allowed = set(mvp4.NUM_RX.findall(quote)) | set(mvp4.NUM_RX.findall(question))
    if any(mvp4.NUM_RX.findall(t)[0] not in allowed for t in mvp4.num_tokens(claim.get("text", ""))):
        return "numbers not in case quote"
    result = mvp4.check(claim, passages, question)
    return (f"工程案例 #{c['case']['id']}", 0, 0) if not isinstance(result, str) else result


def reasoning(question: str, llm, manual: list[dict], products: list[str], thinking: bool = False) -> dict:
    passages = evidence(question, manual, products)
    try:
        obj = parse(llm(reasoning_messages(question, passages, 7000 if thinking else None), CLAIM_SCHEMA))
    except Exception:
        obj = {}
    kept, dropped, by_index = [], [], {}
    for fact_index, raw in enumerate(obj.get("facts", [])[:4], 1):
        if not isinstance(raw, dict) or not isinstance(raw.get("passage"), int) or not 1 <= raw["passage"] <= len(passages):
            dropped.append({"claim": raw, "reason": "invalid passage"}); continue
        cl = dict(raw)
        c = passages[cl["passage"] - 1]
        try:
            result = _case_check(cl, passages, question) if "case" in c else mvp4.check(cl, passages, question)
        except (KeyError, TypeError, IndexError, FileNotFoundError):
            result = "invalid claim"
        if isinstance(result, str):
            dropped.append({"claim": cl, "reason": result})
        else:
            cl["cite"] = list(result)
            kept.append(cl)
            by_index[fact_index] = cl
    calc = None
    sized = sizing_inputs(question)
    if sized:
        mass, arm = sized
        calc = {"mass_kg": mass, "arm_m": arm, "Nm": round(load_torque(mass, arm), 4)}
    c = obj.get("calc")
    if calc is None and isinstance(c, dict) and c.get("fn") == "load_torque":
        try:
            mass, arm = float(c["inputs"]["mass_kg"]), float(c["inputs"]["arm_m"])
            # Input assumptions must be supplied by the customer, never invented by the model.
            qnums = mvp4.num_tokens(question)
            mass_given = mvp4.tok_in(f"{mass:g}", qnums)
            arm_given = mvp4.tok_in(f"{arm:g}", qnums) or bool(re.search(rf"(?<!\d){arm * 100:g}\s*(?:公分|cm)(?!\w)", question, re.I))
            if mass_given and arm_given:
                calc = {"mass_kg": mass, "arm_m": arm, "Nm": round(load_torque(mass, arm), 4)}
        except (KeyError, TypeError, ValueError, OverflowError):
            pass
    advice, advice_decisions = [], []
    for raw in obj.get("advice", [])[:3]:
        if not isinstance(raw, dict) or raw.get("kind") not in ("check_item", "possible_cause", "action"):
            advice_decisions.append({"status": "dropped", "reason": "invalid advice", "claim": raw})
            continue
        if re.search(r"夠用|足夠|適用於|一定|確定|suitable|enough|guarantee", raw.get("text", ""), re.I):
            dropped.append({"claim": raw, "reason": "unsupported suitability or certainty"})
            advice_decisions.append({"status": "dropped", "reason": "unsupported suitability or certainty", "claim": raw}); continue
        refs = raw.get("premises") or []
        premises, case_refs = [], []
        for n in refs:
            if isinstance(n, int) and n in by_index:
                premises.append(by_index[n])
            elif isinstance(n, str) and re.fullmatch(r"case:\d+", n):
                ix = int(n.split(":")[1]) - 1
                if 0 <= ix < len(passages) and "case" in passages[ix]:
                    case_refs.append(passages[ix]["case"])
                    premises.append({"quote": passages[ix]["case"]["text"], "passage": ix + 1})
        if len(premises) != len(refs) or not premises:
            dropped.append({"claim": raw, "reason": "failed premise"})
            advice_decisions.append({"status": "dropped", "reason": "failed premise", "claim": raw}); continue
        quotes = [p["quote"] for p in premises]
        nums = mvp4.num_tokens(raw.get("text", ""))
        allowed = mvp4.num_tokens(" ".join(quotes)) | (mvp4.num_tokens(f"{calc['Nm']} N·m") if calc else set())
        if not all(mvp4.tok_in(n, allowed) for n in nums):
            dropped.append({"claim": raw, "reason": "unsupported number"})
            advice_decisions.append({"status": "dropped", "reason": "unsupported number", "claim": raw}); continue
        case_meta = [{"product": passages[p["passage"] - 1]["case"]["product"],
                      "conditions": passages[p["passage"] - 1]["case"]["conditions"]}
                     for p in premises if "case" in passages[p["passage"] - 1]]
        premise_input = json.dumps({"quotes": quotes, "case_context": case_meta,
                                    "advice": raw, "question": question}, ensure_ascii=False)
        try:
            v = "no" if thinking and len(premise_input) > 7000 else parse(llm([
                {"role": "system", "content": "Given ONLY these premise quotes, does the proposed advice follow and apply to the specified product and conditions? Return verdict yes, no, or partial. If unsure, no."},
                {"role": "user", "content": premise_input}], VERDICT_SCHEMA)).get("verdict")
        except Exception:
            v = "no"
        original = raw
        if v == "no":
            source_text = mvp4.mvp_index.ws(" ".join(quotes))
            check_text = mvp4.mvp_index.ws(raw["text"])
            if raw["kind"] == "check_item" and check_text and mvp4.has(check_text, source_text):
                raw = dict(raw, text="可檢查：" + raw["text"].lstrip("可檢查："))
            else:
                dropped.append({"claim": raw, "reason": "premise verdict no"})
                advice_decisions.append({"status": "dropped", "reason": "premise verdict no", "claim": raw}); continue
        elif v != "yes":
            dropped.append({"claim": raw, "reason": "premise verdict partial/invalid"})
            advice_decisions.append({"status": "dropped", "reason": "premise verdict partial/invalid", "claim": raw}); continue
        case_refs += [passages[p["passage"] - 1]["case"] for p in premises if "case" in passages[p["passage"] - 1]]
        if case_refs:
            # A symptom match alone does not prove equal operating conditions.
            raw = dict(raw, text="可能可檢查：" + raw["text"] + "；請工程師確認適用條件")
        elif raw["kind"] == "possible_cause":
            raw = dict(raw, text="可能原因（待工程師確認）：" + raw["text"])
        advice.append(dict(raw, quotes=quotes))
        advice_decisions.append({"status": "rewritten" if raw["text"] != original["text"] else "kept",
                                 "reason": "safety wording" if raw["text"] != original["text"] else "premise verified",
                                 "claim": raw, "original": original if raw["text"] != original["text"] else None})
    if not kept and not advice and not calc:
        return {"status": "abstain", "reply": HANDOFF, "claims": [], "advice": [],
                "advice_decisions": advice_decisions, "dropped": dropped}
    fact_lines = []
    for cl in kept:
        c = passages[cl["passage"] - 1]
        cite = f"工程案例 #{c['case']['id']}" if "case" in c else mvp4.where(mvp4.lang(question), *cl["cite"])
        fact_lines.append(f"{cl['text']}（{cite}）")
    advice_lines = [a["text"] + "（依據：" + "；".join(a["quotes"]) + "）" for a in advice]
    if calc:
        advice_lines.append(f"靜態負載力矩 = {calc['mass_kg']:g} kg × 9.80665 m/s² × {calc['arm_m']:g} m = {calc['Nm']:g} N·m；未計加速度、傳動比與工作週期，請工程師確認。")
    return {"status": "answer", "reply": "手冊依據\n" + ("\n".join(fact_lines) or "未找到可引用的手冊事實。") +
            "\n工程建議（依據已核對）\n" + ("\n".join(advice_lines) or "請轉工程師確認。"),
            "claims": kept, "advice": advice, "advice_decisions": advice_decisions, "calc": calc, "dropped": dropped}


def endpoint_llm(messages: list[dict], schema: dict, url: str, model: str, template: dict | None = None,
                 thinking: bool = False) -> str:
    payload = {"model": model, "messages": messages, "temperature": 0, "seed": 0,
               "max_tokens": 8192 if thinking else 2000,
               "response_format": {"type": "json_schema", "json_schema": {"name": "reason1", "schema": schema}},
               "chat_template_kwargs": {**(template or {}), "enable_thinking": thinking}}
    req = Request(url.rstrip("/") + "/v1/chat/completions", data=json.dumps(payload).encode(),
                  headers={"Content-Type": "application/json"}, method="POST")
    with urlopen(req, timeout=180) as resp:
        return json.loads(resp.read())["choices"][0]["message"]["content"]


def ask_live(engine, question: str) -> dict:
    import llm1_host
    t0 = time.perf_counter()
    template = llm1_host.MODELS.get(engine.model_name, {}).get("template", {"enable_thinking": False})
    llm = lambda messages, schema: endpoint_llm(messages, schema, engine.llm_url, engine.llm_model, template)
    think = os.environ.get("DEXRAG_REASON_THINK") == "1"
    reason_llm = lambda messages, schema: endpoint_llm(messages, schema, engine.llm_url,
                                                       engine.llm_model, template, thinking=think)
    kind, mixed = route(question, llm)
    route_s = time.perf_counter() - t0
    if kind == "fact":
        ans = engine._ask_fact(question)
        ans["route"] = "fact"
        if mixed:
            ans["reply"] += "\n" + ROUTING_REPLY
        ans.setdefault("timings", {})["route_s"] = round(route_s, 4)
        ans["timings"]["total_s"] = round(time.perf_counter() - t0, 4)
        return ans
    if kind == "business":
        return {"status": "answer", "route": kind, "reply": ROUTING_REPLY, "claims": [],
                "timings": {"route_s": round(route_s, 4), "total_s": round(time.perf_counter() - t0, 4)},
                "model": engine.model_name}
    with engine.lock:
        r0 = time.perf_counter()
        products, _ids, manual = engine.retrieve_chunks(question)
        retrieval_s = time.perf_counter() - r0
    fact = engine._ask_fact(question, retrieved=(products, _ids, manual))
    if fact["status"] == "clarify":
        ans = fact
    else:
        a0 = time.perf_counter()
        with engine.lock:
            if kind == "selection":
                ans = selection(question, llm, products)
            else:
                # The two GPU sizing rows timed out at 180 s with thinking enabled.
                # Their numeric inputs are validated and calculated in code.
                sizing = sizing_inputs(question) is not None
                sizing_llm = llm if think and sizing else reason_llm
                ans = reasoning(question, sizing_llm, manual, products, thinking=think and not sizing)
        answer_s = time.perf_counter() - a0
        meaningful = ans["status"] == "answer" and (ans.get("claims") or ans.get("advice") or ans.get("calc") or
                      (kind == "selection" and ans.get("coverage", {}).get("complete")))
        if not meaningful:
            ans = fact
        elif kind == "reasoning" and fact.get("claims"):
            seen = {(c["doc_id"], tuple(c["pages"]), c["text"]) if "doc_id" in c else
                    (c["cite"][0], tuple(c["cite"][1:]), c["text"]) for c in ans.get("claims", [])}
            extra = [c for c in fact["claims"] if (c["doc_id"], tuple(c["pages"]), c["text"]) not in seen]
            if extra:
                lines = [f"{c['text']}（{mvp4.where(mvp4.lang(question), c['doc_id'], *c['pages'])}）" for c in extra]
                ans["reply"] = ans["reply"].replace("手冊依據\n", "手冊依據\n" + "\n".join(lines) + "\n", 1)
                ans["claims"] = extra + ans["claims"]
    ans["route"] = kind
    ans["model"] = engine.model_name
    ans["timings"] = {"route_s": round(route_s, 4), "retrieval_s": round(retrieval_s, 4),
                      "answer_s": round(answer_s, 4) if fact["status"] != "clarify" else 0,
                      "total_s": round(time.perf_counter() - t0, 4)}
    ans["claims"] = [c if "doc_id" in c else
                     {"text": c["text"], "quote": c["quote"], "doc_id": c["cite"][0],
                      "title": c["cite"][0] if c["cite"][0].startswith("工程案例") else engine.titles.get(c["cite"][0], c["cite"][0]),
                      "pages": c["cite"][1:]} for c in ans.get("claims", [])]
    return ans


def run(qfile: Path, out: Path, model: str) -> None:
    from demo.server import DemoEngine
    if out.exists():
        raise SystemExit(f"REFUSED: {out} already exists")
    engine = DemoEngine(device="cuda", model_name=model)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8") as stream:
        for q in (json.loads(s) for s in qfile.read_text("utf-8").splitlines() if s.strip()):
            ans = ask_live(engine, q["question"])
            ans["advice"] = ans.pop("advice_decisions", [])
            stream.write(json.dumps({"id": q["id"], "model": model, **ans}, ensure_ascii=False) + "\n")
            stream.flush()
            print(q["id"], ans["route"], ans["status"], flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", action="store_true")
    ap.add_argument("--qfile", type=Path)
    ap.add_argument("--out", type=Path)
    ap.add_argument("--model", default="qwen3.6-27b-int4")
    a = ap.parse_args()
    if a.run:
        if not a.qfile or not a.out:
            ap.error("--run needs --qfile and --out")
        run(a.qfile, a.out, a.model)
    else:
        ap.print_help()
