#!/usr/bin/env python3
"""Reason-1 opt-in routing, selection, and evidence-checked engineering advice."""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
import contextvars
import json
import math
import os
import re
import time
from pathlib import Path
from urllib.request import Request, urlopen

import asked
import cases
import mvp4
import retrieve
import scope
import spec_v3

ROOT = Path(__file__).resolve().parent
ROUTING_REPLY = "價格、交期與保固請洽業務窗口確認。"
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
    "principles": {"type": "array", "items": {"type": "string"}},
    "calc": {"type": ["object", "null"], "properties": {"fn": {"type": "string"},
        "inputs": {"type": "object", "properties": {"mass_kg": {"type": "number"}, "arm_m": {"type": "number"}},
        "required": ["mass_kg", "arm_m"]}}, "required": ["fn", "inputs"]}},
    "required": ["facts", "advice", "calc"]}
VERDICT_SCHEMA = {"type": "object", "properties": {"verdict": {"type": "string", "enum": ["yes", "no", "partial"]}},
                  "required": ["verdict"]}
REWRITE_SCHEMA = {"type": "object", "properties": {
    "verdict": {"type": "string", "enum": ["yes", "no", "partial"]},
    "high_risk": {"type": "boolean"},
    "rationale": {"type": "string"},
    "support": {"type": "array", "items": {"type": "object", "properties": {
        "part": {"type": "string"}, "premises": {"type": "array", "items": {"type": "integer"}},
        "supported": {"type": "boolean"}}, "required": ["part", "premises", "supported"]}},
    "rewrite": {"type": "string"}}, "required": ["verdict", "support", "rewrite", "rationale"]}
VOTE_SCHEMA = {"type": "object", "properties": {"matches": {"type": "array", "items": {"type": "integer"}}},
               "required": ["matches"]}
TRANSLATE_SCHEMA = {"type": "object", "properties": {"text": {"type": "string"}}, "required": ["text"]}
SUBQUERY_SCHEMA = {"type": "object", "properties": {"queries": {"type": "array", "items": {"type": "string"}}},
                   "required": ["queries"]}
PRINCIPLE_SCHEMA = {"type": "object", "properties": {"valid": {"type": "boolean"}}, "required": ["valid"]}
BUSINESS = re.compile(r"價格|價位|單價|報價|多少錢|交期|交貨|保固|免費|樣品|warranty|price|quote|lead\s*time|delivery\s+(?:date|time)|free\s+sample", re.I)
ENGINEERING = re.compile(r"保證.*相容|互通性測試報告|guarantee.*compatib|interoperability.*report", re.I)
SELECT_WORD = re.compile(r"哪款|哪些|哪個|所有型號|推薦|which|recommend|符合|適合|meet|suitable|可否說|\b(?:all|every|any)\s+(?:listed\s+)?models?\b", re.I)
SUPPORT_WORD = re.compile(r"支援|支持|support|具備|配備|搭載|提供|相容|compatible|offer|\bha(?:s|ve)\b|"
                          r"(?:可|能)(?:以|不能|否)?\s*(?:用|走|接|跑)|\bcan\s+(?:use|run|take)\b|"
                          r"有.{0,16}(?:介面|接口|通訊|功能|版|回授|編碼器)|有\s*(?:CAN|RS|Ether|ECAT|Modbus|UART|Hall|霍爾)|"
                          r"需要|\brequires?\b|\bneeds?\b", re.I)
PART_WORD = re.compile(r"\bD[IO]\d*\b|數位|類比|輸入|輸出|digital|analog|input|output|\bI/?O\b|煞車|剎車|brake|編碼器|encoder|霍爾|hall|"
                       r"控制電源|control\s+power|邏輯|logic|訊號|信號|signal|腳|\bpins?\b|風扇|\bfan\b|多久|how\s+long", re.I)
PROTOCOL_DETAIL = re.compile(r"物件|object|\bSDO\b|\bPDO\b|\bNMT\b|EMCY|COB|模式|\bmodes?\b|0x[0-9a-f]+|\b[0-9a-f]{4}h\b|index|"
                             r"參數|parameter|功能碼|function\s+code|\b(?:CSP|CSV|CST|PP|PV|PT|HM)\b|報文|封包|frame|\bID\b", re.I)
PHASE_WORD = r"單相|三相|single[\s-]*phase|three[\s-]*phase|(?<![\d.])[13][\s-]*phase"
YES_NO = re.compile(r"能不能|可不可以|可以嗎|可以用嗎|可以接|可否|能否|行不行|能接|可接|支援嗎|有沒有支援|是否支援|"
                    r"\b(?:can|does|will|is)\b.*\b(?:take|accept|support|use|run|work|compatible)", re.I)
FIELD_WORD = re.compile(r"溫度|極冷|極熱|\d+\s*度|temperature|temp\b|耐振|振動|震動|衝擊|震動試驗|振動試驗|vibration|shock|耐衝擊|測試|試驗|test(?:ing)?|電壓|電源|供電|voltage|supply|電流|current|功率|power|\bIP\s*\d*|防護|feedback|回授|通訊|interface|儲存|存放|倉庫|CANopen|EtherCAT|Modbus|RS-485|Encoder|Hall|編碼器", re.I)
ADVICE_HEDGE = re.compile(r"可能|或許|疑似|可能性|may\b|might\b|could\b|possible|possibly|potential(?:ly)?", re.I)
CAUSE_ASSERTION = re.compile(r"(?:原因(?:是|為)|(?:是|乃)(?:造成|導致)|造成|導致|因為.{0,24}(?:所以|而)|(?:cause[sd]?|due to|results? in|leads? to|because))", re.I)
CHECK_WORDING = re.compile(r"檢查|檢視|核對|確認|量測|測量|測試|觀察|查驗|check|inspect|verify|measure|test|monitor|examine", re.I)
MASS = re.compile(r"(?<![A-Za-z0-9_.,+-])(\d+(?:\.\d+)?)\s*(?:kg|公斤|千克)(?![A-Za-z0-9])", re.I)
# A unit-bearing length needs an arm label within 30 characters on either side.
# An unknown-word (未知, 還沒, unknown, ?) in the gap or within 8 characters
# after the label means the customer did not give the arm length.
_ARM_LABEL = r"(?:離關節|臂長|力臂|臂|半徑|(?<![螺間])距離?|(?<![A-Za-z])(?:from\s+the\s+joint|arm|lever|radius|distance)\b)"
_ARM_UNK = r"(?:未知|不知|還沒|尚未|多少|待定|unknown|tbd|\?|？)"
_ARM_GAP = rf"(?:(?!{_ARM_UNK})[^\d,，。;；!?！？\n]){{0,30}}?"
_ARM_AFTER = rf"(?![^\d,，。;；!?！？\n]{{0,8}}{_ARM_UNK})"
_ARM_LENGTH = (r"(?<![A-Za-z0-9_.,+-])\d+(?:\.\d+)?\s*"
               r"(?:mm|cm|公分|m|公尺|米)(?![A-Za-z0-9²³/])")
ARM = re.compile(
    rf"(?:{_ARM_LABEL}{_ARM_AFTER}{_ARM_GAP}|(?={_ARM_LENGTH}{_ARM_GAP}{_ARM_LABEL}{_ARM_AFTER}))"
    r"(?<![A-Za-z0-9_.,+-])(\d+(?:\.\d+)?)\s*"
    r"(mm|cm|公分|m|公尺|米)(?![A-Za-z0-9²³/])", re.I)
HIGH_RISK = re.compile(
    r"(?:提高|調高|增加|放寬|取消|關閉|禁用|解除|升高|raise|increase|disable|bypass|remove).{0,25}"
    r"(?:保護|閾值|門檻|限流|電流限制|轉矩限制|OC|OV|UV|overload|stall|protection|threshold|current limit|torque limit)"
    r"|(?:保護|閾值|門檻|限流|電流限制|轉矩限制|OC|OV|UV|overload|stall|protection|threshold|current limit|torque limit).{0,25}"
    r"(?:提高|調高|增加|放寬|取消|關閉|禁用|解除|升高|raise|increase|disable|bypass|remove)"
    r"|超規格|超出.{0,8}(?:額定|規格)|exceed.{0,15}rat(?:ing|ed)|(?:改|更改|變更|調整|重接|改接|拆除|更換).{0,12}(?:線|接線|供電|電源|電池|wiring|power|supply)"
    r"|(?:rewire|change wiring|change power|change supply)", re.I)


def parse(raw: str) -> dict:
    try:
        obj = json.loads(re.sub(r"<think>.*?</think>", "", raw, flags=re.S).strip())
        return obj if isinstance(obj, dict) else {}
    except (TypeError, ValueError):
        return {}


def handoff(question: str) -> str:
    return mvp4.ABSTAIN[mvp4.lang(question)]  # Flow-1 item 17: one hand-off wording on every path


def _manual(cl: dict) -> bool:
    """The claim cites a page of a corpus manual (not an engineering case)."""
    return bool(cl.get("cite")) and (mvp4.ROOT / "corpus_v3" / "src" / f"{cl['cite'][0]}.md").exists()


def _supersede(claims: list[dict], lg: str) -> tuple[list[dict], list[dict]]:
    """Decision 25 on a further step's claims: mvp4.filter_revisions over the manual ones.
    Returns the claims without the superseded ones (same objects, same order) and the superseded ones."""
    manual = [cl for cl in claims if _manual(cl)]
    survivors, superseded = mvp4.filter_revisions(manual, lg)
    gone = {id(cl) for cl in manual} - {id(cl) for cl in survivors}
    return [cl for cl in claims if id(cl) not in gone], superseded


def _notice_lines(lg: str, cl: dict, seen: set) -> list[str]:
    """The notices of one manual claim not yet printed in this reply (mvp4.render's de-duplication key)."""
    out = []
    for key, text in mvp4.claim_notices(lg, cl) if _manual(cl) else []:
        if key not in seen:
            seen.add(key)
            out.append(text)
    return out


def route(question: str, llm) -> tuple[str, bool]:
    business = bool(BUSINESS.search(question))
    mixed = business and bool(FIELD_WORD.search(question))
    if mixed:
        return "fact", True
    if business:
        return "business", False
    if SELECT_WORD.search(question) and selection_params(question, lambda *_: "{}"):
        return "selection", False
    if YES_NO.search(question) and _single_spec_check(question):
        return "selection", False
    try:
        o = parse(llm([{"role": "system", "content": "Classify the user's request as fact, selection, reasoning, or business. Use fact if uncertain. Return JSON only."},
                       {"role": "user", "content": question}], TYPE_SCHEMA))
        label = o.get("route")
        # The classifier cannot turn an engineering question into a sales request.
        if label == "business" and not business:
            label = "fact"
        if label == "selection" and not selection_params(question, lambda *_: "{}"):
            label = "fact"
        return (label if label in LABELS else "fact"), False
    except Exception:
        return "fact", False


def _single_spec_check(question: str) -> bool:
    """A yes/no question on one named product's supply, interface or feedback (「DEV 能不能接 48V」) is a table check."""
    p = selection_params(question, lambda *_: "{}")
    if not p or p["field"] not in ("supply_voltage", "interfaces", "feedback") or not resolve_products(question):
        return False
    # The table holds the main supply only: 「M1 的 DI 可以接 24V 嗎」 asks about an input, not the drive's supply.
    if p["field"] == "supply_voltage" and PART_WORD.search(question):
        return False
    return p["mode"] == "has_field" and bool(p.get("tags")) or p["mode"] == "contains" and p["lo"] == p["hi"]


def _product_ids(products) -> list[str]:
    """Normalize product-family identifiers at system boundaries."""
    return sorted({str(product).casefold() for product in products if product})


def _product_clarification(question: str) -> dict:
    reply = ("Which product's manual should I use?" if mvp4.lang(question) == "en"
             else "請問您使用哪一個產品？")
    return {"status": "clarify", "reply": reply, "claims": []}


def _selection_no_match(answer: dict) -> bool:
    """Identify a selection result that found no qualifying model."""
    if answer.get("status") != "answer":
        return not answer.get("claims")
    reply = answer.get("reply", "").casefold()
    no_match = ("no listed model meets" in reply or "已列型號沒有符合" in reply or
                "已列且欄位完整的型號中沒有符合" in reply or
                "did not match any listed model" in reply or "規格表沒有比對到符合" in reply or
                UNCONFIRMED[False] in reply or UNCONFIRMED[True].casefold() in reply)
    return no_match or answer.get("coverage", {}).get("candidate_n") == 0


def selection_params(question: str, llm, loose: bool = False) -> dict | None:
    q = question.lower()
    # An alarm threshold or fault code is a fact, not a spec-table model comparison.
    if re.search(r"警報|報警|故障|錯誤|保護|低電壓|undervoltage|alarm|fault|exception|trip timing|閾值|threshold", q, re.I):
        return None
    field = ("storage_temp" if re.search(r"儲存|存放|倉庫|storage", q) else "operating_temp") if re.search(r"溫度|極冷|極熱|\d+\s*度|temperature|storage|存放|倉庫", q) else None
    # 「三相 power」 names the supply kind; it is a power rating only when a wattage is asked.
    if not field and re.search(PHASE_WORD, q) and not re.search(r"功率|\d\s*(?:w|瓦)(?![a-z])|watt", q):
        field = "supply_voltage"
    field = field or next((f for rx, f in ((r"功率|power|\d\s*(?:w|瓦)(?![a-z])", "rated_power"),
                                       (r"峰值電流|peak.current", "peak_current"),
                                       (r"電流|current", "rated_current"),
                                       (r"電壓|電源|供電|voltage|supply|\d\s*v(?:ac|dc)?(?![a-z])|交流電|直流電|" + PHASE_WORD, "supply_voltage"),
                                       (r"IP|防護", "ip_rating"), (r"回授|feedback", "feedback"),
                                       (r"通訊|interface", "interfaces")) if re.search(rx, q, re.I)), None)
    # Interface and feedback words are case-sensitive in places (bare "CAN" vs the verb "can"): read the original text.
    if field in (None, "feedback", "interfaces"):
        field = next((f for f in ("feedback", "interfaces") if spec_v3.value_tags(question, f)), field)
    if field:
        units = {"rated_power": r"(?:w|瓦)", "rated_current": r"(?:a|安培)",
                 "peak_current": r"(?:a|安培)", "supply_voltage": r"(?:v(?:ac|dc)?|伏)",
                 "operating_temp": r"(?:°\s*c|℃|度|degrees?)", "storage_temp": r"(?:°\s*c|℃|度|degrees?)"}
        values = []
        if field in units:
            values = [float(x.replace("−", "-")) for x in re.findall(
                rf"(?<![0-9A-Za-z.])([+−-]?\d+(?:\.\d+)?)\s*{units[field]}(?![a-z])", q, re.I)]
            # A range can print the unit once: -40~70 °C.
            if len(values) < 2:
                span = re.search(r"(?<![0-9A-Za-z.])([+−-]?\d+(?:\.\d+)?)\s*(?:~|～|到|至|to)\s*([+−-]?\d+(?:\.\d+)?)\s*" + units[field], q, re.I)
                if span:
                    values = [float(x.replace("−", "-")) for x in span.groups()]
        found = spec_v3.value_tags(question, field)
        tags = {"tags": [t for t, _ in found]} if found else {}
        named = next((text for _, text in found if text), None) if field in ("interfaces", "feedback") else None
        ip = re.search(r"\bIP\s*\d{2}\b", question, re.I) if field == "ip_rating" else None
        if values:
            lower = bool(re.search(r"至少|以上|達到|不低於|>=|at\s+least|minimum", q, re.I))
            upper = bool(re.search(r"以下|不超過|<=|at\s+most|maximum|under|below", q, re.I))
            if lower and len(values) == 1:
                return {"field": field, "lo": values[0], "hi": None, "mode": "at_least", **tags}
            if upper and len(values) == 1:
                return {"field": field, "lo": None, "hi": values[0], "mode": "at_most", **tags}
            lo, hi = (min(values), max(values)) if len(values) > 1 else (values[0], values[0])
            # A rating is one printed number: 「額定電流 10 A 到 16 A 之間」 asks for a rating inside the range (s1).
            mode = "between" if len(values) > 1 and field in spec_v3.RATING_FIELDS else "contains"
            return {"field": field, "lo": lo, "hi": hi, "mode": mode, **tags}
        # A port or sensor name is a condition only when the question asks about support (「哪個支援 CAN BUS」);
        # 「CAN ID 要怎麼設」「Which UART pin」 name the port as context for a fact.
        # The support word comes before the value: 「RS485 支援哪些通訊模式」 asks about RS485 itself.
        at = question.find(named) if named else -1
        asks_support = named and (any(m.start() < at for m in SUPPORT_WORD.finditer(question)) or SELECT_WORD.search(question) and re.search(
            rf"{re.escape(named)}\s*(?:版|機種|型號|models?\b|versions?\b)|是\s*{re.escape(named)}|\bare\s+{re.escape(named)}", question, re.I))
        # One port or sensor per question; 「CANopen 的 0x6040 物件」「EtherCAT 的 CSP 模式」 ask about a protocol detail.
        specific = [t for t in tags.get("tags", ()) if t != "ENC"]
        if field in ("interfaces", "feedback") and (len(specific) > 1 or PROTOCOL_DETAIL.search(question)):
            asks_support = False
        if asks_support or ip:
            return {"field": field, "lo": None, "hi": None, "mode": "has_field", "value": named or ip.group(), **tags}
        phase = [text for tag, text in found if tag in ("1PH", "3PH")]
        if field == "supply_voltage" and phase:  # 「哪款可接三相」: the phase alone is the condition
            return {"field": field, "lo": None, "hi": None, "mode": "has_field", "value": phase[0], **tags}
        if field == "storage_temp" and re.search(r"缺欄|哪些.*列|which.*list|has.*field", q, re.I):
            return {"field": field, "lo": None, "hi": None, "mode": "has_field"}
        # Value questions count only in the mixed-question fallback, not in routing (a fact question asking "how much" stays fact).
        if loose and re.search(r"多少|是多少|幾度|what(?:'s| is)? the value|how much|what value", q, re.I):
            return {"field": field, "lo": None, "hi": None, "mode": "has_field"}
    return None  # the model must not invent a bound absent from the question


# --- Select-2: every condition of a selection question, or a hand-off (reviews/2026-11-24-fable-plan-to-1127.md B) ---
# A clause boundary; "and" before a number joins a range ("between 30 A and 50 A").
CLAUSE_SPLIT = re.compile(r"[，,；;。？?！!、\n]|而且|並且|但是|(?<!不)但|且|(?<![A-Za-z])(?:but|and)(?![A-Za-z])(?!\s*[+−-]?\d)", re.I)
_NUM = r"[+−-]?\d+(?:\.\d+)?"
# Units the spec table can compare, and units of quantities it does not hold (a number with one is a condition the
# table cannot check). Longest spellings first.
UNIT_KIND = (("supply_voltage", r"V(?:AC|DC)?|伏特?"), ("current", r"Arms|A|安培"), ("rated_power", r"kW|W|瓦"),
             ("temp", r"°\s*C|℃|度"), ("speed", r"r/min|rpm|轉/分"), ("length", r"mm|cm|公分|公釐|毫米"),  # Select-3
             ("other", r"公尺|米|kg|公斤|sec|秒|ms|毫秒|N[·.]?m|kgf|bits?|位元|kHz|Hz|bps|%"))
ATOM = re.compile(rf"(?<![0-9A-Za-z.])({_NUM})\s*(?:(?:~|～|到|至|to)\s*({_NUM})\s*)?(" +
                  "|".join(rx for _, rx in UNIT_KIND) + r")(?![A-Za-z])", re.I)
RANGE_JOIN = re.compile(r"^\s*(?:~|～|到|至|to|and|-|–)\s*$", re.I)
PEAK_WORD = re.compile(r"峰值|瞬間|最大輸出電流|(?<![A-Za-z])peak|max(?:imum|\.)?\s+(?:output\s+)?current", re.I)
# "maximum" / "minimum" bound a number only right before it ("maximum of 60 A"); "maximum peak current of 60 A" names
# the rating.
UPPER_PRE = re.compile(r"不超過|不能超過|不可超過|不得超過|不高於|不大於|最多|小於|低於|<=|≤|\bat\s+most\b|\bno\s+more\s+than\b|"
                       r"\bless\s+than\b|\bunder\b|\bbelow\b|\bup\s+to\b|\bmax(?:imum|\.)?\s*(?:of\s*)?$", re.I)
LOWER_PRE = re.compile(r"至少|最少|不低於|不小於|大於|高於|超過|>=|≥|\bat\s+least\b|\bmore\s+than\b|\bover\b|\babove\b|"
                       r"\bmin(?:imum|\.)?\s*(?:of\s*)?$", re.I)
LOWER_SUF = re.compile(r"以上|或更高|達到|達標|\bor\s+(?:more|higher|above)\b|\band\s+(?:above|up)\b", re.I)
UPPER_SUF = re.compile(r"以下|以內|\bor\s+(?:less|lower|below)\b|\band\s+below\b", re.I)
# Product attributes the spec table has no field for. Named in a clause that sets a requirement, they leave the
# question partly parsed, so the selection hands off instead of answering on the conditions it did read.
# Select-3: STO, position control, dual encoder and dual drive are spec-table fields now (spec_v3.BOOL_FIELDS, read with
# spec_v3.value_tags); a speed in r/min and an outline in mm are numeric conditions.
UNSUPPORTED_ATTR = re.compile(
    r"(?<![A-Za-z])(?:SSI|BiSS|EnDat|EMI|EMC|CISPR\d*|CE|UL)(?![A-Za-z])|"
    r"速度控制|轉矩控制|扭矩控制|速度模式|轉矩模式|(?:speed|velocity|torque)\s+(?:control|mode)|"
    r"輔助編碼器|第二編碼器|auxiliary\s+encoders?|resolver|旋轉變壓器|減速機端|reducer|"
    r"中空|環形|hollow|(?<![A-Za-z])ring(?![A-Za-z])|認證|certif|尺寸|外形|體積|安裝空間|最長邊|dimension|(?<![A-Za-z])size|footprint|"
    r"轉速|(?<![A-Za-z])(?:rpm|speed)(?![A-Za-z])|轉矩限制|扭矩限制|torque\s+limit|電位器|potentiometer|類比|analog|"
    r"(?<![A-Za-z])(?:two|dual)[\s-]+(?:motor|axis)[\s-]+(?:drive|output)s?|"
    r"煞車|剎車|brake|回生|regenerat|重量|weight|防水|waterproof|"
    r"PROFINET|PROFIBUS|EtherNet/IP|POWERLINK|SERCOS|DeviceNet|CC-?Link|MECHATROLINK", re.I)
# An unsupported word naming the same quantity as a condition the question sets elsewhere is that condition's label
# (「安裝空間有限，外形最長邊不超過 100 mm」「50 r/min 的低速下做速度控制…轉速範圍」「馬達端和減速機端都有編碼器（雙編碼器）」).
COVERED_BY = {"size_mm": re.compile(r"尺寸|外形|體積|安裝空間|最長邊|dimension|size|footprint", re.I),
              "speed_range": re.compile(r"轉速|rpm|speed|速度控制|速度模式|speed\s+control|velocity", re.I),
              "dual_encoder": re.compile(r"減速機端|reducer", re.I)}
SIZE_WORD = COVERED_BY["size_mm"]
# A clause asking for something without any value the parser read ("要能做…", "need a …") is a condition it missed.
REQUIRE_WORD = re.compile(r"要求|(?<![主重只想])要(?![是求])|需要|必須|只有|只能|支援|支持|具備|配備|搭載|相容|"
                          r"(?<![A-Za-z])(?:needs?|requires?|must|supports?|compatible|with|only)(?![A-Za-z])", re.I)
# 「要求驅動器要有 STO」: a requirement word followed only by the subject before the next one sets nothing by itself.
SUBJECT_ONLY = re.compile(r"(?:的)?(?:驅動器|型號|機種|機型|產品|drives?|models?|products?)", re.I)
QUESTION_FRAME = re.compile(r"\s*(?:有)?(?:什麼|甚麼|哪|多少|幾|怎麼|怎樣|如何)|\s*(?:what|which|how)(?![A-Za-z])",
                            re.I)  # 「要什麼條件」; 「要怎麼接線」 is the question, not a condition (Select-3 review)
# A single outline dimension (寬度不超過 80 mm) is not the longest side the table holds (Select-3 review)
ONE_DIMENSION = re.compile(r"寬|高度|厚|深度|(?<!最)長度|width|height|depth|thickness", re.I)
COOLING_WORD = re.compile(r"散熱|風扇|冷卻|cooling|(?<![A-Za-z])fans?(?![A-Za-z])|heat\s*sink", re.I)
# Negation, not a bound: 「不超過 48V」「no more than」 are upper limits; 「無刷」 is brushless.
_BOUND_AFTER_NOT = r"(?!\s*(?:超過|超出|低於|高於|大於|小於|少於|多於))"
NEGATION_WORD = re.compile(rf"不(?:要|能|可|需|用|必|想|含|帶|支援|支持){_BOUND_AFTER_NOT}|沒有|沒|無(?!刷)|別|排除|除了|"
                           r"(?<![A-Za-z])(?:not|without|except|exclude|don't|doesn't|cannot)(?![A-Za-z])"
                           r"(?!\s+(?:more|less|higher|lower|greater|exceed))|(?<![A-Za-z])no(?![A-Za-z])"
                           r"(?!\s+(?:more|less|higher|lower|greater))", re.I)
# The question asks which models (「有哪些驅動器」「Which drives」), not which parameters or steps: only then is an
# unparsed condition a final hand-off.
MODEL_ASK = re.compile(r"(?:哪|which)[^，,。？?；;]{0,12}?(?:型號|驅動器|機種|機型|款|產品|系列|drives?|models?|products?)"
                       r"(?!\s*(?:的\s*)?(?:參數|parameters?))|(?:型號|驅動器|機種|機型|產品)[^。？?]{0,12}?哪(?:些|款|幾款|個|一款)|"
                       r"(?<![A-Za-z])(?:all|every|any)\s+(?:listed\s+)?models?|所有型號", re.I)
# 「不需要 X」 is not a filter (a model with X still fits); 「不要／不能 X」 leaves X out (dev_sel README, negated items).
IGNORE_WORD = re.compile(r"不需要|不需|不用|不必|無需|無須|(?<![A-Za-z])(?:no\s+need|(?:don't|do\s+not|doesn't|does\s+not)\s+need|"
                         r"not\s+(?:required|needed|necessary))(?![A-Za-z])", re.I)
EXCLUDE_WORD = re.compile(rf"(?:不要|不能|不可|不想|不含|不帶){_BOUND_AFTER_NOT}|排除|除了|"
                          r"(?<![A-Za-z])(?:exclude|except|other\s+than|without|no)(?![A-Za-z])"
                          r"(?!\s+(?:more|less|higher|lower|greater))", re.I)
DOC_SCOPE = re.compile(r"(?:手冊|說明書|說明|規格書|文件|manual|datasheet|document)[^，,。？?]{0,10}?"
                       r"(?:支援|支持|涵蓋|適用|包含|含|covers?|supports?|appl(?:y|ies)|includes?)", re.I)
A_NOT_A = re.compile(r"(\w)不\1|有沒有|是否")  # 「能不能接」「可不可以」「有沒有」 ask yes or no; they negate nothing
ENC_QUALIFIER = re.compile(r"([A-Za-z0-9+\-]+|雙|輔助|第二|兩個|兩組|多圈|單圈|光學|光電|外接|額外)\s*(?:編碼器|encoders?)", re.I)
ENC_FILLER = {"a", "an", "the", "any", "with", "has", "have", "its", "motor", "and", "or", "of", "one", "use", "uses"}


def _atoms(text: str) -> list[dict]:
    """Numbers with units in text, a range printed with its unit twice ("36V 到 52V") joined into one atom."""
    out = []
    for m in ATOM.finditer(text):
        unit = m.group(3)
        kind = next(k for k, rx in UNIT_KIND if re.fullmatch(rx, unit, re.I))
        a, b = float(m.group(1).replace("−", "-")), m.group(2)
        atom = {"kind": kind, "lo": a, "hi": float(b.replace("−", "-")) if b else a, "range": bool(b),
                "start": m.start(), "end": m.end(), "text": m.group(), "unit": unit}
        prev = out[-1] if out else None
        if prev and prev["kind"] == kind and not prev["range"] and RANGE_JOIN.match(text[prev["end"]:m.start()]):
            prev.update(hi=atom["hi"], range=True, end=atom["end"], text=text[prev["start"]:atom["end"]])
            continue
        out.append(atom)
    return out


def _exclusion(text: str, atoms: list[dict]) -> dict | None:
    """The condition a 「不要／不能／without」 clause leaves out: one feedback or interface value word (models whose
    table row prints it are excluded), or cooling (ratings reached only with extra cooling do not count). None when
    the clause leaves out anything else: the parser cannot check it, so the question hands off."""
    if atoms or UNSUPPORTED_ATTR.search(_mask_names(text)):
        return None
    if COOLING_WORD.search(text):
        return {"field": "cooling"}
    masked = _mask_names(text)
    attrs = [(f, found) for f in spec_v3.BOOL_FIELDS if (found := spec_v3.value_tags(masked, f))]
    if attrs:  # 「不要雙驅」: a printed yes/no attribute (Select-3)
        return {"field": attrs[0][0], "tags": [attrs[0][1][0][0]], "value": attrs[0][1][0][1]} if len(attrs) == 1 else None
    for field in ("feedback", "interfaces"):
        found = spec_v3.value_tags(text, field)
        specific = [t for t, _ in found if t != "ENC"]
        if len(specific) > 1:
            return None
        if found:
            return {"field": field, "tags": specific[:1] or ["ENC"], "value": next((t for _, t in found if t), "")}
    return None


def _read_spans(text: str) -> list[tuple[int, int]]:
    """Where text holds something the parser reads: a number with a unit, a spec-table value word, an IP code, a
    cooling word (a rating's condition), or a product or model name (the universe filter)."""
    spans = [m.span() for m in ATOM.finditer(text)]
    spans += [m.span() for rxs in spec_v3.VALUE_TAGS.values() for _, rx in rxs for m in re.finditer(rx, text, re.I)]
    spans += [m.span() for m in re.finditer(r"(?<![A-Za-z])IP\s*\d{2}(?!\d)", text, re.I)]
    spans += [m.span() for m in COOLING_WORD.finditer(text)]
    spans += [m.span() for m in _NAME_RX().finditer(text)]
    return spans


def _NAME_RX(_cache: list = []) -> re.Pattern:
    if not _cache:
        rows = [r for r in spec_v3.load() if r["kind"] == "universe"]
        names = {r["model"] for r in rows if r["model"] != "all"} | {r["product"] for r in rows}
        names |= {m.split("-", 1)[0] for m in names if "-" in m}
        _cache.append(re.compile("|".join(rf"(?<![A-Za-z0-9]){re.escape(n)}(?![A-Za-z0-9])"
                                          for n in sorted(names, key=len, reverse=True)), re.I))
    return _cache[0]


def _has_value(question: str) -> bool:
    """A value the parser reads: a number with a unit, an interface, feedback or supply word, or an IP code."""
    return bool(_atoms(question) or re.search(r"(?<![A-Za-z])IP\s*\d{2}(?!\d)", question, re.I) or
                any(spec_v3.value_tags(question, f) for f in ("interfaces", "feedback", "supply_voltage")) or
                any(spec_v3.value_tags(_mask_names(question), f) for f in spec_v3.BOOL_FIELDS))


def _mask_names(text: str) -> str:
    """The text with model, product and model-prefix names blanked (same length), so an attribute word is never read
    inside a model name."""
    return _NAME_RX().sub(lambda m: " " * len(m.group()), text)


def _clauses(question: str) -> list[tuple[int, int]]:
    spans, at = [], 0
    for m in CLAUSE_SPLIT.finditer(question):
        spans.append((at, m.start()))
        at = m.end()
    spans.append((at, len(question)))
    return [(a, b) for a, b in spans if question[a:b].strip()]


def _numeric_condition(question: str, atom: dict, clause: tuple[int, int], prev_end: int, next_start: int) -> dict:
    """One spec-table condition from a number with a unit. The direction word is read before the number in its own
    clause (至少 20 A) or after it up to the next number (20 A 以上, ...哪個電流規格達到)."""
    text = question[clause[0]:clause[1]]
    field = {"supply_voltage": "supply_voltage", "rated_power": "rated_power"}.get(atom["kind"])
    if atom["kind"] == "current":
        field = "peak_current" if PEAK_WORD.search(text) else "rated_current"
    elif atom["kind"] == "temp":
        field = "storage_temp" if re.search(r"儲存|存放|倉庫|storage", question, re.I) else "operating_temp"
    pre = question[max(clause[0], prev_end):atom["start"]]
    post = question[atom["end"]:next_start]
    if atom["kind"] == "speed":  # the default speed control range must cover the asked speed(s) (Select-3)
        return {"field": "speed_range", "lo": atom["lo"], "hi": atom["hi"], "mode": "contains"}
    if atom["kind"] == "length":  # an outline limit: the longest printed side, with a bound word (Select-3)
        scale = 10.0 if atom["unit"].lower() in ("cm", "公分") else 1.0
        if atom["range"] or not SIZE_WORD.search(text) or ONE_DIMENSION.search(question[clause[0]:atom["start"]]):
            return None
        if UPPER_PRE.search(pre) or UPPER_SUF.search(post):
            return {"field": "size_mm", "lo": None, "hi": atom["lo"] * scale, "mode": "at_most"}
        if LOWER_PRE.search(pre) or LOWER_SUF.search(post):
            return {"field": "size_mm", "lo": atom["lo"] * scale, "hi": None, "mode": "at_least"}
        return None
    if atom["range"]:  # an operating range must cover the asked one; a rating must lie inside it (s1)
        return {"field": field, "lo": atom["lo"], "hi": atom["hi"],
                "mode": "between" if field in spec_v3.RATING_FIELDS else "contains"}
    if UPPER_PRE.search(pre) or UPPER_SUF.search(post):
        return {"field": field, "lo": None, "hi": atom["lo"], "mode": "at_most"}
    if LOWER_PRE.search(pre) or LOWER_SUF.search(post):
        return {"field": field, "lo": atom["lo"], "hi": None, "mode": "at_least"}
    return {"field": field, "lo": atom["lo"], "hi": atom["lo"], "mode": "contains"}


ALARM_WORD = re.compile(r"警報|報警|故障|錯誤|保護|低電壓|undervoltage|alarm|fault|exception|trip timing|閾值|threshold", re.I)


def selection_request(question: str) -> bool:
    """The question asks which models meet conditions it sets (Select-3 A): it asks which models (MODEL_ASK), is not
    about what a manual covers (DOC_SCOPE) or an alarm, and sets a condition: one selection_params reads, an attribute
    the table has no field for (「中空」「PROFINET」), or a requirement word with a value the parser reads (Select-2's
    gate). Its answer is a model list or a hand-off; asking which product the customer uses is never the reply."""
    if not MODEL_ASK.search(question) or DOC_SCOPE.search(question) or ALARM_WORD.search(question):
        return False
    return bool(selection_params(question, None) or UNSUPPORTED_ATTR.search(_mask_names(question)) or
                REQUIRE_WORD.search(question) and _has_value(question))


def selection_conditions(question: str, loose: bool = False) -> dict | None:
    """Every condition a selection question sets, read clause by clause; None when it sets none (as selection_params).

    {"conds": [selection_params-shaped dicts], "unparsed": [text the parser could not turn into a table condition]}.
    A condition the table cannot check (an attribute it has no field for, a quantity in a unit it does not hold, a
    requirement with no value the parser read, a negated clause) goes to "unparsed": the selection then hands off
    instead of answering on the conditions it did read (Select-2 s3). One condition alone keeps selection_params'
    reading, so single-condition questions answer as before."""
    p0 = selection_params(question, None, loose)
    # A question selection_params does not read as a selection stays as before unless it asks which models: a fact
    # question naming CANopen or Hall must not become a model list when the flow controller sends it here.
    # When selection_params does not read it, the question must ask which models, say what it needs (要／需要／
    # must…) and name a value the parser reads; a question about what a manual covers (「CANopen 手冊支援哪些系列」)
    # is a fact question, not a selection (Select-2 review 2026-11-24).
    if p0 is None and not selection_request(question):
        return None
    conds, unparsed, excludes = [], [], []
    supply_tags: list[str] = []
    atoms_all = _atoms(question)
    for clause in _clauses(question):
        text = question[clause[0]:clause[1]]
        atoms = [a for a in atoms_all if clause[0] <= a["start"] < clause[1]]
        tags = {f: spec_v3.value_tags(text, f) for f in ("interfaces", "feedback", "supply_voltage")}
        ip = re.search(r"(?<![A-Za-z])IP\s*\d{2}(?!\d)", text, re.I)
        named = bool(atoms or ip or any(tags.values()))
        plain = A_NOT_A.sub("", text)
        if IGNORE_WORD.search(plain):
            continue  # 「不需要 STO」: not a filter; a model with STO still fits (Select-2 s4)
        if EXCLUDE_WORD.search(plain):
            ex = _exclusion(text, atoms)  # 「不要編碼器機種」「不能加風扇」: models with it are left out (s4)
            if ex:
                excludes.append(ex)
            else:
                unparsed.append(text.strip())
            continue
        if NEGATION_WORD.search(plain):
            unparsed.append(text.strip())  # other negations (「馬達沒有霍爾」) are not read as a condition
            continue
        masked = _mask_names(text)  # 「F190CE」 ends in CE: a model name, not the CE mark
        hits = [m.group() for m in UNSUPPORTED_ATTR.finditer(masked)]
        if hits:
            unparsed.append(hits)  # resolved after every clause is read: a word labelling a parsed condition drops out
        attrs = {f: spec_v3.value_tags(masked, f) for f in spec_v3.BOOL_FIELDS}
        # 「STO 是 5~30VDC」「STO 輸入可以用 24V」: a voltage or current in an attribute's clause belongs to that
        # attribute (an input), not the drive's supply or rating: unparsed, so a hand-off (Select-3 review)
        own = any(attrs.values())
        for a in atoms:
            i = atoms_all.index(a)
            prev_end = atoms_all[i - 1]["end"] if i else 0
            next_start = atoms_all[i + 1]["start"] if i + 1 < len(atoms_all) else len(question)
            c = None if a["kind"] == "other" or own and a["kind"] in ("supply_voltage", "current") else \
                _numeric_condition(question, a, clause, prev_end, next_start)
            if c is None:
                unparsed.append(a["text"])
            else:
                conds.append(c)
        if not own:
            supply_tags += [t for t, _ in tags["supply_voltage"]]
        for field, found in attrs.items():  # STO, position control, dual encoder, dual drive (Select-3)
            if found:
                conds.append({"field": field, "lo": None, "hi": None, "mode": "has_field", "value": found[0][1],
                              "tags": [found[0][0]]})
        for field in ("interfaces", "feedback"):
            found = tags[field]
            if not found or field == "feedback" and attrs["dual_encoder"]:  # 「雙編碼器」 is not the generic encoder tag
                continue
            specific = [t for t, _ in found if t != "ENC"]
            if field == "interfaces" and len(specific) > 1 or field == "feedback" and len(specific) > 1 and \
                    not {"ABS_ENC", "INC_ENC", "MAG_ENC"} & set(specific) or PROTOCOL_DETAIL.search(text):
                unparsed.append(text.strip())  # "RS485 或 CAN", "EtherCAT 的 CSP 模式": not one table condition
                continue
            if field == "feedback" and not specific:
                q = ENC_QUALIFIER.search(text)
                if q and q.group(1).casefold() not in ENC_FILLER:
                    unparsed.append(q.group())  # "雙編碼器", "SSI encoder": not the generic encoder tag
                    continue
            value = next((t for _, t in found if t), None)
            conds.append({"field": field, "lo": None, "hi": None, "mode": "has_field", "value": value,
                          "tags": [t for t, _ in found]})
        if ip:
            conds.append({"field": "ip_rating", "lo": None, "hi": None, "mode": "has_field", "value": ip.group()})
        # Each requirement word needs a value the parser read before the next requirement word or the clause end.
        held = _read_spans(text)
        marks = list(REQUIRE_WORD.finditer(text))
        for i, m in enumerate(marks):
            end = marks[i + 1].start() if i + 1 < len(marks) else len(text)
            if not any(a < end and b > m.end() for a, b in held) and not QUESTION_FRAME.match(text, m.end()) \
                    and SUBJECT_ONLY.sub("", text[m.end():end]).strip(" 。？?！!）)"):
                unparsed.append(text[m.start():end].strip())
    # AC / DC / phase words name the supply: they join the asked voltage, or stand as a supply condition of their own.
    tags = list(dict.fromkeys(supply_tags))
    if {"1PH", "3PH"} & set(tags) and "AC" not in tags:
        tags.append("AC")
    supply = [c for c in conds if c["field"] == "supply_voltage"]
    if tags and supply:
        for c in supply:
            c["tags"] = tags
    elif tags:
        phase = [t for t in tags if t in ("1PH", "3PH")]
        conds.append({"field": "supply_voltage", "lo": None, "hi": None, "mode": "has_field",
                      "value": phase[0] if phase else tags[0], "tags": tags})
    covered = {c["field"] for c in conds}
    unparsed = [u if isinstance(u, str) else next(
        (h for h in u if not any(f in covered and rx.search(h) for f, rx in COVERED_BY.items())), None) for u in unparsed]
    unparsed = [u for u in unparsed if u]
    conds = [c for i, c in enumerate(conds) if c not in conds[:i]]  # "最高會到 70V…涵蓋 70V": one condition
    # An AC line voltage beside a power rating is the rating's condition (the sheet rates power per line voltage and
    # phase); a rating printed for that supply also shows the model takes it, so it is not a second condition.
    power = [c for c in conds if c["field"] == "rated_power"]
    ac = [c for c in conds if c["field"] == "supply_voltage" and "AC" in c.get("tags", ()) and c["mode"] == "contains"
          and c["lo"] is not None and c["lo"] == c["hi"]]
    if power and ac:
        for c in power:
            c["supply"] = {"volts": [a["lo"] for a in ac],
                           "phases": [t for t in ac[0].get("tags", ()) if t in ("1PH", "3PH")]}
        conds = [c for c in conds if c not in ac]
    if any(e["field"] == "cooling" for e in excludes):
        rating = [c for c in conds if c["field"] in spec_v3.RATING_FIELDS]
        if rating:
            for c in rating:
                c["no_cooling"] = True  # ratings printed with extra cooling are not evidence
        else:
            unparsed.append("散熱" if mvp4.lang(question) == "zh" else "cooling")
        excludes = [e for e in excludes if e["field"] != "cooling"]
    if not conds and not unparsed and not excludes:
        return {"conds": [p0], "unparsed": [], "exclude": []} if p0 else None
    if len(conds) == 1 and not unparsed and not excludes and p0 and p0["field"] == conds[0]["field"]:
        # one condition: selection_params' reading, unchanged (plus the supply a power rating is asked under)
        conds = [{**p0, **{k: conds[0][k] for k in ("supply", "no_cooling") if k in conds[0]}}]
    unparsed = list(dict.fromkeys(unparsed))
    unparsed = [u for u in unparsed if not any(v != u and v in u for v in unparsed)]  # "EnDat" inside "EnDat 編碼器"
    return {"conds": conds, "unparsed": unparsed, "exclude": excludes}


# Select-2 s2: no model matched. Said as the spec table not matching, never as the manual lacking it.
NO_MATCH = {False: "規格表沒有比對到符合條件的型號。", True: "The spec table did not match any listed model to the condition."}
# Select-3: no model met every condition while some could not be judged: nothing is said about the unjudged ones.
UNCONFIRMED = {False: "規格表無法確認任何型號符合全部條件。",
               True: "The spec table could not confirm that any listed model meets every condition."}


def _selection_hand_off(question: str, why: str) -> dict:
    """Select-3 A: a selection request the table route cannot answer is a final hand-off in the table's words, so the
    flow never replaces it with the fact route's 「請問您使用的是哪一個產品型號」 (dev run 2: 16 of 40 dev_sel items)."""
    en = mvp4.lang(question) == "en"
    text = {"unverified": ("The spec table matched models, but their cited rows did not pass the quote check, so none is "
                           "listed; please ask our engineering team to confirm." if en else
                           "規格表比對到的型號，引文確認沒有通過，這次無法列出；請轉給工程部確認。"),
            "no_condition": ("The spec table could not read a condition it can compare in the question, so the selection "
                             "cannot be completed; please ask our engineering team to confirm." if en else
                             "規格表無法從題目讀出可比對的條件，無法完成選型比對；請轉給工程部確認。")}[why]
    return {"status": "abstain", "route": "selection", "reply": text, "claims": [], "final": True}


def _unparsed_reply(question: str, unparsed: list[str]) -> dict:
    """Select-2 s3/s2: a condition the spec table cannot check is a hand-off, said as the table not matching it."""
    what = "、".join(f"「{u}」" for u in unparsed[:3])
    reply = (f"The spec table did not match the condition{'s' if len(unparsed) > 1 else ''} {what.replace('、', ', ')}, so the selection cannot be completed; "
             "please ask our engineering team to confirm." if mvp4.lang(question) == "en" else
             f"規格表沒有比對到{what}{'這些' if len(unparsed) > 1 else '這個'}條件，無法完成選型比對；請轉給工程部確認。")
    return {"status": "abstain", "route": "selection", "reply": reply, "claims": [], "final": True,
            "unparsed": unparsed}


def _excluded(universe: list[dict], ex: dict) -> dict:
    """select()-shaped result of a 「不要 X」 condition: a model fails when a table row of the field prints X, meets
    when its rows of that field print something else, and is not judged when it has no row of that field."""
    out = {"meets": [], "fails": [], "missing": [], "unlisted": []}
    want = set(ex["tags"])
    for prod, model in sorted({(r["product"], r["model"]) for r in universe if r["kind"] == "universe"}):
        rs = [r for r in universe if r["kind"] == "spec" and r["product"] == prod and r["field"] == ex["field"]
              and spec_v3.covers(r, model)]
        hit = [r for r in rs if want <= spec_v3.record_tags(r)]
        if not rs or ex["field"] in spec_v3.BOOL_FIELDS and hit and len(hit) < len(rs):
            out["missing"].append((prod, model))  # no row, or the sheets print yes and no (Select-3)
        elif hit:
            out["fails"].append({"product": prod, "model": model, "evidence": hit})
        else:
            out["meets"].append({"product": prod, "model": model, "evidence": rs})
    return out


def _intersect(universe: list[dict], conds: list[dict], results: list[dict]) -> dict:
    """One select() result per condition -> one per model: meets only when every condition meets; fails when any
    condition fails on a printed value; otherwise missing (some condition could not be judged)."""
    models = sorted({(r["product"], r["model"]) for r in universe if r["kind"] == "universe"})
    meets, fails, missing, unlisted = [], [], [], []
    for prod, model in models:
        rows, state = [], "meets"
        for res in results:
            hit = {k: next((x for x in res[k] if (x["product"], x["model"]) == (prod, model)), None)
                   for k in ("meets", "fails", "unlisted")}
            if hit["fails"]:
                state = "fails"
                fail_row = hit["fails"]
                break
            if hit["meets"]:
                rows.append(hit["meets"])
            else:
                state = "unknown"
        if state == "fails":
            fails.append(fail_row)
        elif state == "meets":
            meets.append({"product": prod, "model": model, "rows": rows, "evidence": rows[0]["evidence"]})
        else:
            missing.append((prod, model))
    return {"meets": meets, "fails": fails, "missing": missing, "unlisted": unlisted, "complete": not missing}


def _evidence_row(row: dict, cond: dict) -> dict:
    """The record a reply cites for one model under one condition: the row that states the asked value (BVPC's first
    interface row is RS232, not its CAN BUS row)."""
    want = set(cond.get("tags", ()))
    rs = row["evidence"]
    return next((r for r in rs if want and want <= {t for t, _ in spec_v3.value_tags(r["value"], cond["field"])}),
                next((r for r in rs if want and want <= spec_v3.record_tags(r)),
                     next((r for r in rs if cond.get("value") and cond["value"].casefold() in r["value"].casefold()),
                          rs[0])))


def _evidence_rows(row: dict, cond: dict) -> list[dict]:
    """The records a reply cites for one model under one condition. A rating that meets under some printed conditions
    only cites each of those (「30A (with extra cooling)」「350 (1 Phase 110VAC)」), so the reply states the condition
    (Select-2 s5); an unconditioned passing rating is cited alone when no conditioned one passes."""
    passing = row.get("pass")
    if not passing:
        return [_evidence_row(row, cond)]
    qualified, seen = [], set()
    for r in passing:
        c = spec_v3.cell(r)
        if spec_v3.QUALIFIER.search(c) and c not in seen:
            seen.add(c)
            qualified.append(r)
    return qualified or passing[:1]


def selection(question: str, llm, products: list[str], recs: list[dict] | None = None, loose: bool = False) -> dict:
    universe = recs if recs is not None else spec_v3.load()
    # A protocol the rule router names (canopen, cia402, omx) is not a spec-table product: it must not empty the table.
    kept = [p for p in products if str(p).casefold() not in _NON_PRODUCT_FAMILIES]
    if products and not kept and selection_params(question, None, loose) is None:
        # only a protocol family was named and the question is not a selection: as before Select-2, nothing to list
        return {"status": "abstain", "route": "selection", "reply": handoff(question), "claims": []}
    products = kept
    if products:
        product_ids = set(_product_ids(products))
        universe = [r for r in universe if r["product"].casefold() in product_ids]
    model_rows = [r for r in universe if r["kind"] == "universe" and r["model"] != "all"]
    full_matches = {r["model"] for r in model_rows if re.search(
        rf"(?<![A-Za-z0-9]){re.escape(r['model'])}(?![A-Za-z0-9])", question, re.I)}
    suffix_matches = {r["model"] for r in model_rows if re.search(
        rf"(?<![A-Za-z0-9]){re.escape(r['model'].rsplit('-', 1)[-1])}(?![A-Za-z0-9])", question, re.I)}
    parsed = selection_conditions(question, loose)
    asked = selection_request(question)
    if not parsed:
        return _selection_hand_off(question, "no_condition") if asked else \
            {"status": "abstain", "route": "selection", "reply": handoff(question), "claims": []}
    if parsed["unparsed"] and not asked and (not parsed["conds"] or not MODEL_ASK.search(question)):
        # Nothing read as a table condition, or the question does not ask which models: as before Select-2, not a
        # final hand-off (a fact question routed here still reaches the fact answer in ask_live).
        return {"status": "abstain", "route": "selection", "reply": handoff(question), "claims": [],
                "unparsed": parsed["unparsed"]}
    if parsed["unparsed"]:
        return _unparsed_reply(question, parsed["unparsed"])
    conds, excludes = parsed["conds"], parsed.get("exclude", [])
    p = conds[0] if conds else {"field": excludes[0]["field"], "lo": None, "hi": None, "mode": "has_field"}
    if full_matches:
        # A full code establishes the series, so a sibling suffix can expand
        # within that series without pulling in another series sharing it.
        named_series = {model.split("-", 1)[0].casefold() for model in full_matches}
        named_models = full_matches | {model for model in suffix_matches
                                       if model.split("-", 1)[0].casefold() in named_series}
    else:
        named_models = suffix_matches
    if named_models:
        universe = [r for r in universe if r["model"] in named_models or r["model"] == "all"]
    if not any(r["kind"] == "universe" for r in universe):
        reply = ("Comparison incomplete: this product is absent from the spec table; ask engineering." if mvp4.lang(question) == "en" else
                 "比較不完整；此產品未列入規格表，建議轉工程師。")
        return {"status": "abstain", "route": "selection", "reply": reply, "claims": []}
    def lookup(c: dict) -> dict:
        c = dict(c)
        recs_c = universe
        if c.pop("no_cooling", False):  # 「不能加散熱」: a rating printed with extra cooling is not evidence (s4)
            recs_c = [r for r in universe if not (r["kind"] == "spec" and r["field"] == c["field"] and
                                                  COOLING_WORD.search(spec_v3.cell(r)))]
        return spec_v3.select(recs_c, **c)
    multi = len(conds) > 1 or bool(excludes)
    if multi:
        result = _intersect(universe, conds + excludes,
                            [lookup(c) for c in conds] + [_excluded(universe, e) for e in excludes])
    else:
        result = lookup(p)
        for m in result["meets"]:
            m["rows"] = [m]
    en = mvp4.lang(question) == "en"
    if not result["meets"] and not result["fails"] and not result.get("unlisted") and result["missing"] and \
            not any(r["kind"] == "spec" and r["field"] == c["field"] for c in conds for r in universe):
        # Select-2 s2: no model of the table prints the asked field at all (IP65): the value is not in the table.
        return _unparsed_reply(question, [c.get("value") or c["field"] for c in conds])
    supply_cond = next((c for c in conds if c["field"] == "supply_voltage"), {})
    want = set(supply_cond.get("tags", ())) if multi else set(p.get("tags", ()))
    lines, claims, line_of = [], [], []
    if result["meets"] and not multi and p["field"] == "supply_voltage" and p["mode"] == "contains" and p["lo"] == p["hi"]:
        lines.append(f"{p['lo']:g} V is within the supply range of these listed models:" if en else
                     f"所問的 {p['lo']:g} V 在下列型號的供電範圍內：")
    for m in result["meets"][:3]:
        parts = []
        for cond, row in zip(conds, m["rows"][:len(conds)]):
            for e in _evidence_rows(row, cond):
                parts.append((f"{m['model']}：{spec_v3.cell(e)}", e))
        if not all(entails(llm, e["quote"], text, question, model=m["model"]) for text, e in parts):
            continue
        lines.append(f"{m['model']}：" + "；".join(
            f"{spec_v3.cell(e)}（{mvp4.where(mvp4.lang(question), e['doc_id'], e['page'], e['page'])}）" for _, e in parts))
        for text, e in parts:
            claims.append({"text": text, "quote": e["quote"], "cite": [e["doc_id"], e["page"], e["page"]]})
            line_of.append((len(lines) - 1, len(claims) - 1))
    if result["meets"] and not claims:
        return _selection_hand_off(question, "unverified") if asked else \
            {"status": "abstain", "route": "selection", "reply": handoff(question), "claims": []}
    # AC/DC differs: the reason is the supply kind, not a distance to the asked number.
    kind_fails = [f for f in result["fails"] if f.get("current")]
    asked = "/".join(sorted(want & spec_v3.CURRENT_KIND))
    by_row: dict[tuple, list[str]] = {}
    for f in kind_fails:
        e = f["evidence"][0]
        by_row.setdefault((f["current"], e["value"], e["doc_id"], e["page"]), []).append(f["model"])
    for (current, value, doc_id, page), models in by_row.items():
        where = mvp4.where(mvp4.lang(question), doc_id, page, page)
        names = "、".join(models)
        lines.append(f"{names}: does not meet the condition; the manual lists {current} supply ({value}, {where}), the question asks for {asked}." if en else
                     f"{names} 不符合：手冊列為 {current} 供電（{value}，{where}），所問的是 {asked}。")
    fails = [f for f in result["fails"] if not f.get("current")]
    if result["meets"] and fails:
        lines.append(("Listed models that do not meet the condition: " if en else
                      "不符合條件的已列型號：") + "、".join(f["model"] for f in fails))
    if result.get("unlisted"):
        # Select-2 s2: the table not printing a port is a non-match of the table, not a fact about the model.
        lines.append((f"The spec table did not match {p['value']} for: " if en else f"規格表沒有比對到下列型號支援 {p['value']}：") +
                     "、".join(f["model"] for f in result["unlisted"]))
    if not result["meets"] and result["complete"] and fails and not multi:
        best = None
        for failure in fails:
            for e in failure["evidence"]:
                if p["mode"] == "at_least":
                    observed = e.get("min")
                    gap = p["lo"] - observed if observed is not None else None
                elif p["mode"] == "at_most":
                    observed = e.get("min" if p["field"] == "supply_voltage" else "max")
                    gap = observed - p["hi"] if observed is not None else None
                elif p["mode"] == "contains":
                    observed = e.get("value")
                    low, high = e.get("min"), e.get("max")
                    if low is not None and high is not None and p.get("lo") is not None and p.get("hi") is not None:
                        gap = max(low - p["lo"], 0) + max(p["hi"] - high, 0)
                    else:
                        gap = None
                else:
                    observed, gap = None, None
                if gap is not None and (best is None or gap < best[0]):
                    best = (gap, failure["model"], e, observed)
        if best:
            _, model, e, observed = best
            value = e.get("value") or (f"{observed:g} {spec_v3.FIELDS[p['field']]}" if observed is not None else "")
            claim_text = (f"Closest listed model is {model}: {value}" if mvp4.lang(question) == "en" else
                          f"最接近條件的已列型號為 {model}：{value}")
            if entails(llm, e["quote"], claim_text, question, model=model):
                where = mvp4.where(mvp4.lang(question), e["doc_id"], e["page"], e["page"])
                lines.append(("The spec table did not match any listed model to the condition; " if en else
                              "規格表沒有比對到符合條件的型號；") + f"{claim_text}（{where}）")
                claims.append({"text": claim_text, "quote": e["quote"], "cite": [e["doc_id"], e["page"], e["page"]]})
                line_of.append((len(lines) - 1, len(claims) - 1))
            else:
                lines.append(NO_MATCH[en])
        else:
            lines.append(NO_MATCH[en])
    elif not result["meets"]:
        lines.append(NO_MATCH[en] if result["complete"] else UNCONFIRMED[en])
    if not result["complete"]:
        lines.append(("Comparison incomplete; models without this field: " if mvp4.lang(question) == "en" else
                      "比較不完整；缺少欄位的型號：") + "、".join(m for _, m in result["missing"]) if not multi else
                     ("Comparison incomplete; the spec table could not check every condition for: " if en else
                      "比較不完整；規格表無法比對全部條件的型號：") + "、".join(m for _, m in result["missing"]))
    if len(result["meets"]) > 3:
        # A total is stated only when every model was judged on every condition (Select-2 s3).
        lines.append((f"Showing 3 of {len(result['meets'])} matching models; narrow the requirement to compare the rest." if en else
                      f"共有 {len(result['meets'])} 款符合，僅列前 3 款；請縮小條件以比較其餘型號。") if result["complete"] else
                     ("Showing 3 matching models; the comparison is incomplete, narrow the requirement to compare the rest." if en else
                      "僅列 3 款符合的型號；比較不完整，請縮小條件以比較其餘型號。"))
    # Flow-1 item 17: decision 25 notices follow each claim's line. No revision filter: the claims are one per model,
    # so two claims on one quantity from both editions are two models and a "winner" would be another model's row.
    at: dict[int, list[dict]] = {}
    for i, j in line_of:
        at.setdefault(i, []).append(claims[j])
    seen, shown = set(), []
    for i, line in enumerate(lines):
        shown += [line, *(n for cl in at.get(i, []) for n in _notice_lines(mvp4.lang(question), cl, seen))]
    lines = shown
    incomplete = not result["complete"] or not claims and bool(result["meets"])
    if not lines:
        return _selection_hand_off(question, "no_condition") if asked else \
            {"status": "abstain", "route": "selection", "reply": handoff(question), "claims": []}
    head = "Manual evidence" if mvp4.lang(question) == "en" else "手冊依據"
    closing = ("\nThe comparison is incomplete; please confirm with engineering." if mvp4.lang(question) == "en" else
               "\n比較不完整，請向工程部確認。") if incomplete else (
        "\nPlease ask our engineering team to confirm." if en else "\n請轉給工程部確認。") if not result["meets"] else ""
    return {"status": "answer", "route": "selection", "reply": head + "\n" + "\n".join(lines) + closing,
            "claims": claims, "selection": p, "conditions": conds,
            "coverage": {"complete": result["complete"], "missing": result["missing"],
                         "unlisted": [f["model"] for f in result.get("unlisted", [])],
                         "candidate_n": len(result["meets"]) + len(result["fails"]) + len(result["missing"]) +
                                        len(result.get("unlisted", []))}}


def load_torque(mass_kg: float, arm_m: float) -> float:
    if not 0 <= mass_kg <= 100000 or not 0 <= arm_m <= 1000:
        raise ValueError("invalid geometry")
    return mass_kg * 9.80665 * arm_m


def _arm_metres(arm: re.Match) -> float:
    return float(arm[1]) / {"cm": 100, "公分": 100, "mm": 1000}.get(arm[2].lower(), 1)


def sizing_inputs(question: str) -> tuple[float, float] | None:
    if not re.search(r"力矩|轉矩|torque|負載|載重|托住|支撐|load|hold|suitab|夠用|足夠", question, re.I):
        return None
    mass, arm = MASS.search(question), ARM.search(question)
    if not mass or not arm:
        return None
    m, length = float(mass[1]), _arm_metres(arm)
    if not (m > 0 and length > 0):
        return None
    try:
        load_torque(m, length)
    except ValueError:
        return None
    return m, length


def case_passage(case: dict, fallback_doc: str) -> dict:
    return {"doc_id": fallback_doc, "title": f"工程案例 #{case['id']}", "pages": [1, 1],
            "text": case["text"], "case": case}


def case_relevant(question: str, case: dict, products: list[str], llm, manual: list[dict] | None = None) -> bool:
    if case.get("product") is not None and case["product"].casefold() not in set(_product_ids(products)):
        return False
    payload = {"question": question, "symptom": case["symptom"], "conditions": case["conditions"],
               "manual_context": [p["text"][:600] for p in (manual or [])[:2]]}
    try:
        return parse(llm([
            {"role": "system", "content": "Do the case symptom and conditions match the customer's symptom? Compare fault type and operating event. Use manual context only to identify the customer's fault, never to invent a match. An overcurrent case does not match an overvoltage alarm. Shared product words alone are insufficient. If the fault cannot be identified, return no. JSON only."},
            {"role": "user", "content": json.dumps(payload, ensure_ascii=False)}], VERDICT_SCHEMA)).get("verdict") == "yes"
    except Exception:
        return False


def evidence(question: str, manual: list[dict], products: list[str], llm=None) -> list[dict]:
    out = list(manual)
    fallback_doc = manual[0]["doc_id"] if manual else next(iter(mvp4.titles()))
    out += [case_passage(c, fallback_doc) for c in cases.search(question, products)
            if llm is not None and case_relevant(question, c, products, llm, manual)]
    # Add only matching product and field rows; every quote is already checked during spec_v3 build.
    f = selection_params(question, lambda *_: "{}")
    field = f["field"] if f else ("supply_voltage" if re.search(r"電壓|電池|UV|voltage|battery", question, re.I) else
                                  "peak_current" if re.search(r"電流|OC|current", question, re.I) else None)
    if field:
        for r in spec_v3.load():
            if r["kind"] == "spec" and r["field"] == field and r["product"].casefold() in set(_product_ids(products)):
                out.append({"doc_id": r["doc_id"], "title": mvp4.titles()[r["doc_id"]],
                            "pages": [r["page"], r["page"]], "text": r["quote"]})
                if len(out) >= len(manual) + 6:
                    break
    return out


def reasoning_messages(question: str, passages: list[dict], max_chars: int | None = None,
                       verified_claims: list[dict] | None = None) -> list[dict]:
    per_passage = max(1, max_chars // max(len(passages), 1)) if max_chars else None
    blocks = "\n\n".join(f"[{i}] {c['title']} ({c['pages'][0]}-{c['pages'][-1]})" +
                         (f"\nCase product: {c['case']['product']}; conditions: {c['case']['conditions']}" if "case" in c else "") +
                         f"\n{c['text'][:per_passage] if per_passage else c['text']}" for i, c in enumerate(passages, 1))
    checked = "\n".join(f"[{i}] {c.get('text', '')} (already quote-checked)" for i, c in enumerate(verified_claims or [], 1))
    return [{"role": "system", "content": "Return JSON facts, principles, advice, calc. Answer the question directly: at most 3 directly needed facts, 3 generic engineering principles, and 3 advice items, each one line. Preserve mandatory conditions and safety prerequisites before optional detail. No parameter dumps or promotion. Write in the question's language (for Traditional Chinese questions, use Traditional Chinese); quotes may stay in the manual's language. Each fact must cite a numbered passage and verbatim quote; never add an explanation absent from that quote. A principle must be a standard general electrical/mechanical/control principle, with no product-specific claim or number (symbols/formulas are fine). Advice.text must contain only the concise customer-facing advice sentence, with no schema labels, field names, premise labels, or template/example text. Advice premises may cite supplied verified facts [1..N]; number any new facts starting N+1, then use principle:<1-based index>, case:<passage number>, or calc. Advice may infer beyond a quote but must follow only those premises; state product and conditions. Diagnose only as a possible cause with a verification step. Never instruct raising/disabling protection, exceeding ratings, increasing current/torque limits, or changing wiring/power; propose checks and engineering review instead. Optional calc only load_torque with mass_kg and arm_m; no suitability verdict."},
            {"role": "user", "content": f"Question: {question}\nVerified fact premises (numbered first):\n{checked or '(none)'}\nPassages:\n{blocks}"}]


def principle_check(llm, principle: str) -> bool:
    if not principle.strip() or re.search(r"\d", principle):
        return False
    try:
        return parse(llm([
            {"role": "system", "content": "Decide if this is a standard, widely accepted generic electrical, mechanical, or control principle. It must contain no product-specific value, model capability, or Dexmart-specific claim; no numeric values except symbols/formulas. It must be appropriately qualified, never an absolute diagnosis or instruction to change hardware. Return valid=false if uncertain. JSON only."},
            {"role": "user", "content": principle}], PRINCIPLE_SCHEMA)).get("valid") is True
    except Exception:
        return False


def safe_high_risk_text(question: str, advice: str) -> str:
    zh = mvp4.lang(question) == "zh"
    if re.search(r"線|接線|供電|電源|電池|wiring|power|supply", advice, re.I):
        return ("可先量測供電並核對接線圖與額定值；此類調整需由工程師評估。" if zh else
                "First measure the supply and verify the wiring diagram and ratings; an engineer must assess such changes.")
    return ("可先量測電流、電壓及保護事件，核對手冊額定值；此類調整需由工程師評估。" if zh else
            "First measure current, voltage, and protection events, then check the manual ratings; an engineer must assess such changes.")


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


def entails(llm, quote: str, claim: str, question: str, model: str | None = None) -> bool:
    """Fail closed when a structurally valid quote does not state the whole proposed claim."""
    payload = {"quote": quote, "claim": claim, "question": question}
    if model:
        payload["model_from_verified_spec_row"] = model
    try:
        verdict = parse(llm([
            {"role": "system", "content": "Given ONLY the quote and verified spec-row model (if supplied), does the quote state the ENTIRE claim? Return yes, partial, or no. Extra explanations are partial. If unsure, no."},
            {"role": "user", "content": json.dumps(payload, ensure_ascii=False)}], VERDICT_SCHEMA)).get("verdict")
    except Exception:
        return False
    return verdict == "yes"


def generate_samples(question: str, passages: list[dict], llm, thinking: bool, sample_llm=None,
                     verified_claims: list[dict] | None = None) -> list[dict]:
    messages = reasoning_messages(question, passages, 7000 if thinking else None, verified_claims)
    def one(fn):
        try:
            return parse(fn(messages, CLAIM_SCHEMA))
        except Exception:
            return {}
    if sample_llm is None:
        return [one(llm)]
    contexts = [contextvars.copy_context() for _ in range(3)]  # what a sample retrieves is noted for this question (deploy/worker.py)
    with ThreadPoolExecutor(max_workers=3) as pool:
        return list(pool.map(lambda i: contexts[i].run(one, lambda m, s: sample_llm(m, s, i)), range(3)))


def consistent_advice(samples: list[dict], llm) -> set[int]:
    primary = samples[0].get("advice", [])[:3]
    if len(samples) < 3 or not primary:
        return set(range(1, len(primary) + 1))
    payload = {"primary": primary, "other_samples": [s.get("advice", [])[:3] for s in samples[1:]]}
    try:
        result = parse(llm([
            {"role": "system", "content": "For each numbered primary advice item, decide whether at least one of the other TWO samples proposes the same practical check, possible cause, or conclusion by meaning. Paraphrases and different languages count. Require compatible product and operating conditions, but premise index spelling and wording need not match. A shared topic alone is insufficient. Return only matching 1-based primary indices in matches. JSON only."},
            {"role": "user", "content": json.dumps(payload, ensure_ascii=False)}], VOTE_SCHEMA))
        return {n for n in result.get("matches", []) if isinstance(n, int) and 1 <= n <= len(primary)}
    except Exception:
        return set()


def premise_check(llm, premise_input: str, n_premises: int) -> dict:
    try:
        obj = parse(llm([
            {"role": "system", "content": "Judge the advice according to its kind. For check_item, yes means a relevant, safe thing to inspect or measure given the surviving premises; a check does not assert its suspected cause is true. For possible_cause, yes means plausible from the premises AND explicitly worded as possible with a verification step; certainty is not required. For action or an asserted conclusion, yes requires entailment of every assertion. Check product and conditions for every kind. For each part give the 1-based premise numbers that make it relevant, plausible, or entailed. Set high_risk=true if the advice raises/disables protection, exceeds a rating, raises a current/torque limit, changes wiring/power, or could damage hardware or injure someone. Return partial when a safe, supportable portion remains and give a concise rewrite as a possible cause or suggested check, without unsupported assertions; return no if none remains. Explain the verdict in rationale. JSON only."},
            {"role": "user", "content": premise_input}], REWRITE_SCHEMA))
    except Exception:
        return {"verdict": "no", "raw": {}, "rationale": "checker error"}
    result = {**obj, "raw": dict(obj)}
    support = obj.get("support")
    valid = isinstance(support, list) and bool(support) and all(
        isinstance(p, dict) and isinstance(p.get("part"), str) and p["part"].strip()
        and isinstance(p.get("premises"), list) and p["premises"]
        and all(isinstance(n, int) and 1 <= n <= n_premises for n in p["premises"])
        and p.get("supported") is True for p in support)
    if result.get("verdict") == "yes" and not valid:
        result["verdict"] = "partial"
        result["rationale"] = (result.get("rationale", "") + "; missing valid support map").strip("; ")
    return result


def translate_advice(llm, text: str, question: str) -> str:
    language = "Traditional Chinese" if mvp4.lang(question) == "zh" else "English"
    try:
        result = parse(llm([
            {"role": "system", "content": f"Translate this engineering advice into {language}. Preserve meaning, product, conditions, numbers, uncertainty, and check wording. Add no new instructions or facts. Return JSON text only."},
            {"role": "user", "content": text}], TRANSLATE_SCHEMA))
        translated = result.get("text", "").strip()
        if (translated and mvp4.written(translated) == mvp4.lang(question)
                and mvp4.num_tokens(translated) == mvp4.num_tokens(text)):
            return translated
    except Exception:
        pass
    return ""


def normalize_premise(ref) -> int | str | None:
    if isinstance(ref, int) and not isinstance(ref, bool):
        return ref
    if not isinstance(ref, str):
        return None
    ref = re.sub(r"\s+", "", ref).lower()
    return int(ref.split(":")[1]) if re.fullmatch(r"fact:\d+", ref) else ref


def _clean_advice_text(text: str) -> str:
    """Remove think-off models' occasional schema/template prefix from advice."""
    text = re.sub(r"^\s*(?:Fact\s*\d+\s*,\s*)?(?:Principle\s*\d+\s*,\s*)?Case\s*:\s*[^,]*,\s*Calc\s*:\s*[^,]*,\s*Premise\s*:\s*.*?,\s*Product\s*:\s*[^,]*,\s*Conditions\s*:\s*[^,]*,\s*Action\s*:\s*", "", text, flags=re.I)
    return text.strip()


def advice_wording_ok(kind: str, text: str) -> bool:
    """Enforce that diagnostic hypotheses stay hedged and checks stay checks."""
    if kind == "possible_cause":
        if not ADVICE_HEDGE.search(text):
            return False
        return True
    if kind == "check_item":
        return bool(CHECK_WORDING.search(text)) and not CAUSE_ASSERTION.search(text)
    return True


def _strip_check_prefix(text: str) -> str:
    return re.sub(r"^\s*(?:建議檢查：|Suggested check:\s*)", "", text, flags=re.I).strip()


def _advice_numbers(text: str) -> list[str]:
    # Citation / premise indices are identifiers, not technical quantities.
    text = re.sub(r"\[\s*\d+(?:\s*,\s*\d+)*\s*\]", "", text)
    text = re.sub(r"\b(?:fact|premise)\s*:?\s*\d+\b", "", text, flags=re.I)
    return mvp4.num_tokens(text)


def _same_advice_meaning(a: dict, b: dict) -> bool:
    """Cheaply suppress near-duplicate advice that cites overlapping premises."""
    ap, bp = set(a.get("premises", [])), set(b.get("premises", []))
    if not ap or not bp or not (ap <= bp or bp <= ap):
        return False
    def chars(text):
        text = re.sub(r"^(?:建議檢查|可能原因|可能可檢查|Suggested check|Possible cause):\s*", "", text, flags=re.I)
        return set(re.findall(r"[a-z0-9\u3400-\u9fff]", text.casefold()))
    ac, bc = chars(a.get("text", "")), chars(b.get("text", ""))
    return bool(ac and bc) and len(ac & bc) / len(ac | bc) >= .68


def _general_followup(question: str) -> str:
    if mvp4.lang(question) == "zh":
        if re.search(r"警報|報警|故障|錯誤|保護|alarm|fault|trip", question, re.I):
            return "請問設備型號與警報代碼是什麼？"
        return "請問設備型號或目前的警報代碼是什麼？"
    if re.search(r"alarm|fault|trip|error", question, re.I):
        return "What are the equipment model and alarm code?"
    return "What is the equipment model or current alarm code?"


def reasoning(question: str, llm, manual: list[dict], products: list[str], thinking: bool = False,
              sample_llm=None, check_llm=None, use_only_manual: bool = False,
              verified_claims: list[dict] | None = None, max_claims: int | None = None) -> dict:
    # Truth-1 T4: a fact-route claim the meaning check marked as an inference is no manual evidence and no advice
    # premise (dropped before the prompt numbers the verified premises, so the numbering stays one list)
    verified_claims = [cl for cl in verified_claims or [] if not cl.get("inferred")]
    passages = manual if use_only_manual else evidence(question, manual, products, llm)
    samples = generate_samples(question, passages, llm, thinking, sample_llm, verified_claims)
    obj = samples[0]
    votes = consistent_advice(samples, llm)
    checker = check_llm or llm
    kept, dropped, by_index = [], [], {}
    # Fact-path claims already passed the quote and evidence checks. Make them
    # the first numbered premises so advice can cite the verified answer.
    for fact_index, source in enumerate(verified_claims or [], 1):
        cl = dict(source)
        if "revision_notices" in cl:
            cl["revision_notices"] = list(cl["revision_notices"])  # filter_revisions appends; keep the fact reply's list
        if "cite" not in cl and "doc_id" in cl:
            pages = cl.get("pages", [1, 1])
            cl["cite"] = [cl["doc_id"], *pages]
        if "cite" in cl:
            kept.append(cl)
            by_index[fact_index] = cl
    remaining_claim_slots = 3 if max_claims is None else max(0, max_claims - len(verified_claims or []))
    for fact_index, raw in enumerate(obj.get("facts", [])[:min(3, remaining_claim_slots)], 1):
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
        elif mvp4.written(cl["text"]) != mvp4.lang(question):
            dropped.append({"claim": cl, "reason": "wrong answer language"})
        elif not entails(llm, cl["quote"] + ("\n" + cl["quote_extra"] if cl.get("quote_extra") else ""),
                         cl["text"], question):
            dropped.append({"claim": cl, "reason": "quote does not entail whole claim"})
        else:
            cl["cite"] = list(result)
            kept.append(cl)
            by_index[len(verified_claims or []) + fact_index] = cl
    # Flow-1 item 17 (decision 25): a manual claim superseded by a kept claim from the newer revision leaves the
    # reply; kept is final here, so this runs before the advice loop and an advice item resting on it is dropped there
    kept, superseded = _supersede(kept, mvp4.lang(question))
    live = {id(cl) for cl in kept}
    superseded_refs = {n for n, cl in by_index.items() if id(cl) not in live}
    by_index = {n: cl for n, cl in by_index.items() if id(cl) in live}
    dropped += [{"claim": cl, "reason": cl.pop("reason")} for cl in superseded]
    principles = {}
    for principle_index, item in enumerate(obj.get("principles", [])[:3], 1):
        if isinstance(item, str) and principle_check(checker, item):
            principles[principle_index] = item.strip()
        else:
            dropped.append({"claim": item, "reason": "invalid general principle"})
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
            mass_given = any(float(match[1]) == mass for match in MASS.finditer(question))
            arm_given = any(math.isclose(_arm_metres(match), arm, rel_tol=1e-9)
                            for match in ARM.finditer(question))
            if mass > 0 and arm > 0 and mass_given and arm_given:
                calc = {"mass_kg": mass, "arm_m": arm, "Nm": round(load_torque(mass, arm), 4)}
        except (KeyError, TypeError, ValueError, OverflowError):
            pass
    advice, advice_decisions = [], []
    for advice_index, raw in enumerate(obj.get("advice", [])[:3], 1):
        audit = {"raw": None, "verdict": "not_run", "rationale": "", "premises_available": [], "premises_missing": []}
        def decide(status: str, reason: str, claim: dict, original: dict | None = None) -> None:
            audit["rationale"] = audit["rationale"] or reason
            advice_decisions.append({"status": status, "reason": reason, "claim": claim,
                                     "original": original, "check": dict(audit)})
            if status == "dropped":
                dropped.append({"claim": claim, "reason": reason})
        if not isinstance(raw, dict) or raw.get("kind") not in ("check_item", "possible_cause", "action"):
            decide("dropped", "invalid advice", raw)
            continue
        if advice_index not in votes:
            decide("dropped", "inconsistent conclusion", raw); continue
        original = raw
        raw = dict(raw, text=_clean_advice_text(str(raw.get("text", ""))))
        if not raw["text"]:
            decide("dropped", "invalid advice", raw, original); continue
        if mvp4.written(raw.get("text", "")) != mvp4.lang(question):
            translated = translate_advice(checker, raw.get("text", ""), question)
            if not translated:
                decide("dropped", "wrong answer language", raw); continue
            raw = dict(raw, text=translated)
        if re.search(r"夠用|足夠|適用於|一定|確定|suitable|enough|guarantee", raw.get("text", ""), re.I):
            decide("dropped", "unsupported suitability or certainty", raw); continue
        if not advice_wording_ok(raw["kind"], raw["text"]):
            decide("dropped", "unsafe advice wording", raw); continue
        refs = raw.get("premises") if isinstance(raw.get("premises"), list) else []
        if any(normalize_premise(n) in superseded_refs for n in refs):
            decide("dropped", "premise superseded by the newer revision", raw); continue
        premises, case_refs, premise_labels, surviving_refs = [], [], [], []
        missing_refs = []
        for n in refs:
            ref = normalize_premise(n)
            if isinstance(ref, int) and ref in by_index:
                fact = by_index[ref]
                premises.append(fact)
                surviving_refs.append(ref)
                premise_labels.append(f"[{ref}] {mvp4.where(mvp4.lang(question), *fact['cite'])}" if
                                      not fact['cite'][0].startswith("工程案例") else f"[{ref}] {fact['cite'][0]}")
            elif isinstance(ref, str) and re.fullmatch(r"case:\d+", ref):
                ix = int(ref.split(":")[1]) - 1
                if 0 <= ix < len(passages) and "case" in passages[ix]:
                    case_refs.append(passages[ix]["case"])
                    premises.append({"quote": passages[ix]["case"]["text"], "passage": ix + 1})
                    premise_labels.append(f"工程案例 #{passages[ix]['case']['id']}")
                    surviving_refs.append(ref)
            elif ref == "calc" and calc:
                premises.append({"quote": f"{calc['Nm']:g} N·m", "calc": calc})
                premise_labels.append("計算")
                surviving_refs.append(ref)
            elif isinstance(ref, str) and re.fullmatch(r"principle:\d+", ref):
                principle = principles.get(int(ref.split(":")[1]))
                if principle:
                    premises.append({"quote": principle, "principle": principle})
                    premise_labels.append(f"原理 {ref.split(':')[1]}")
                    surviving_refs.append(ref)
            if ref not in surviving_refs:
                missing_refs.append(n)
        audit["premises_available"] = surviving_refs
        audit["premises_missing"] = missing_refs
        if not premises:
            decide("dropped", "failed premise", raw); continue
        raw = dict(raw, premises=surviving_refs)
        quotes = [p["quote"] for p in premises]
        nums = _advice_numbers(raw.get("text", ""))
        # c2: a premise fact's recomputed formula (mvp4.check "computed") supports its result, as sizing's calc does
        computed = " ".join(f["formula"] for p in premises for f in p.get("computed") or [])
        allowed = mvp4.num_tokens(" ".join(quotes) + " " + question + (f" {calc['Nm']:g}" if calc else "") + " " + computed)
        if not all(mvp4.tok_in(n, allowed) for n in nums):
            decide("dropped", "unsupported number", raw); continue
        case_meta = [{"product": passages[p["passage"] - 1]["case"]["product"],
                      "conditions": passages[p["passage"] - 1]["case"]["conditions"]}
                     for p in premises if "passage" in p and "case" in passages[p["passage"] - 1]]
        premise_input = json.dumps({"premises": [{"fact": p.get("text"), "quote": p["quote"],
                                                   "citation": premise_labels[i]} for i, p in enumerate(premises)],
                                    "case_context": case_meta, "advice": raw, "question": question,
                                    "routed_products": products,
                                    "missing_premises": audit["premises_missing"]}, ensure_ascii=False)
        check = ({"verdict": "no", "raw": None, "rationale": "checker input too long"} if len(premise_input) > 7000
                 else premise_check(checker, premise_input, len(premises)))
        audit.update(raw=check.get("raw"), verdict=check.get("verdict", "no"),
                     rationale=check.get("rationale") or "checker omitted rationale")
        v = check.get("verdict")
        if v == "partial":
            rewrite = check.get("rewrite", "").strip()
            prefix = ("可能原因：" if raw["kind"] == "possible_cause" else "建議檢查：") if mvp4.lang(question) == "zh" else (
                "Possible cause: " if raw["kind"] == "possible_cause" else "Suggested check: ")
            rewrite = (rewrite if rewrite.startswith(prefix) else prefix + rewrite) if rewrite else ""
            if (not rewrite or mvp4.written(rewrite) != mvp4.lang(question)
                    or re.search(r"夠用|足夠|適用於|一定|確定|suitable|enough|guarantee", rewrite, re.I)
                    or not all(mvp4.tok_in(n, allowed) for n in _advice_numbers(rewrite))):
                v = "no"
            else:
                revised = dict(raw, text=rewrite, kind="possible_cause" if raw["kind"] == "possible_cause" else "check_item")
                if advice_wording_ok(revised["kind"], revised["text"]):
                    recheck_input = json.dumps({"premises": json.loads(premise_input)["premises"],
                                                "case_context": case_meta, "advice": revised,
                                                "question": question, "routed_products": products}, ensure_ascii=False)
                    recheck = premise_check(checker, recheck_input, len(premises))
                    audit["rewrite_check"] = recheck.get("raw")
                    if recheck.get("verdict") == "yes":
                        raw = revised
                        v = "yes"
                    else:
                        v = "no"
                else:
                    v = "no"
        if v != "yes":
            why = "premise verdict no" if v == "no" else "premise verdict partial/invalid"
            decide("dropped", why, raw); continue
        if not products:
            # Without a resolved product, offer only safe checks grounded solely
            # in general principles; product facts and case analogies are not portable.
            if raw["kind"] != "check_item" or not surviving_refs or any(
                    not (isinstance(ref, str) and re.fullmatch(r"principle:\d+", ref))
                    for ref in surviving_refs):
                decide("dropped", "general question requires principle-based check", raw)
                continue
            if re.search(r"\b(?:OMS|BVP|DEV|M\d|PJI|LC\d|EV)[\w-]*\b", raw["text"], re.I):
                decide("dropped", "product-specific advice on general question", raw)
                continue
        if HIGH_RISK.search(raw["text"]) or check.get("high_risk") is True:
            raw = dict(raw, text=safe_high_risk_text(question, raw["text"]), kind="check_item")
        if not advice_wording_ok(raw["kind"], raw["text"]):
            decide("dropped", "unsafe advice wording", raw); continue
        if raw["kind"] == "check_item":
            raw = dict(raw, text=_strip_check_prefix(raw["text"]))
        if case_refs:
            # A symptom match alone does not prove equal operating conditions.
            raw = dict(raw, text=("可能可檢查：" + raw["text"] + "；請工程師確認適用條件" if mvp4.lang(question) == "zh" else
                                  "Possible check: " + raw["text"] + "; ask engineering to confirm applicability."))
        elif raw["kind"] == "possible_cause":
            cause = raw["text"]
            if not re.search(r"量測|確認|檢查|核對|測試|measure|verify|check|test", cause, re.I):
                cause += ("；可先核對現場條件與手冊記載。" if mvp4.lang(question) == "zh" else
                          "; first verify the observed conditions against the manual.")
            prefix = "可能原因：" if mvp4.lang(question) == "zh" else "Possible cause: "
            raw = dict(raw, text=cause if cause.startswith(prefix) else prefix + cause)
        candidate = dict(raw, quotes=quotes, premise_labels=premise_labels)
        duplicate = next((old for old in advice if _same_advice_meaning(old, candidate)), None)
        if duplicate:
            decide("dropped", "duplicate advice", raw)
            continue
        advice.append(candidate)
        changed = raw["text"] != original["text"]
        decide("rewritten" if changed else "kept", "safety wording" if changed else "premise verified",
               raw, original if changed else None)
    if not kept and not advice and not calc:
        reply = handoff(question)
        if not products:
            reply += "\n" + _general_followup(question)
        return {"status": "abstain", "reply": reply, "claims": [], "advice": [],
                "principles": principles, "advice_decisions": advice_decisions, "dropped": dropped}
    fact_lines, seen = [], set()
    for n, cl in by_index.items():
        c = passages[cl["passage"] - 1] if isinstance(cl.get("passage"), int) and 1 <= cl["passage"] <= len(passages) else None
        cite = (f"工程案例 #{c['case']['id']}" if c and "case" in c else
                mvp4.where(mvp4.lang(question), *cl["cite"]) if cl.get("cite") else "")
        fact_lines.append(f"[{n}] {cl['text']}（{cite}）" if cite else f"[{n}] {cl['text']}")
        fact_lines += _notice_lines(mvp4.lang(question), cl, seen)
    zh = mvp4.lang(question) == "zh"
    def short_premise(ref):
        if isinstance(ref, int):
            return f"[{ref}]"
        if isinstance(ref, str) and re.fullmatch(r"principle:\d+", ref):
            return f"原理 {ref.split(':')[1]}" if zh else f"Principle {ref.split(':')[1]}"
        if isinstance(ref, str) and re.fullmatch(r"case:\d+", ref):
            return f"工程案例 #{passages[int(ref.split(':')[1]) - 1]['case']['id']}"
        if ref == "calc":
            return "計算" if zh else "Calculation"
        return str(ref)
    advice_lines = [("推論：因 " if zh else "Inference: because ") +
                    ("＋" if zh else " + ").join(short_premise(n) for n in a["premises"]) +
                    " → " + a["text"] for a in advice]
    used_principles = {int(n.split(":")[1]) for a in advice for n in a["premises"]
                       if isinstance(n, str) and re.fullmatch(r"principle:\d+", n)}
    principle_lines = [f"原理 {i}：{p}" if zh else f"Principle {i}: {p}"
                       for i, p in principles.items() if i in used_principles]
    if calc:
        if zh:
            advice_lines.append(f"靜態負載力矩 = {calc['mass_kg']:g} kg × 9.80665 m/s² × {calc['arm_m']:g} m = {calc['Nm']:g} N·m；未計加速度、傳動比與工作週期，請工程師確認。")
        else:
            advice_lines.append(f"Static load torque = {calc['mass_kg']:g} kg × 9.80665 m/s² × {calc['arm_m']:g} m = {calc['Nm']:g} N·m. Acceleration, gearing, and duty cycle are excluded; ask engineering to confirm suitability.")
    fact_head = "手冊依據" if zh else "Manual evidence"
    advice_head = "工程建議（依據已核對）" if zh else "Engineering guidance (verified premises)"
    reply = fact_head + "\n" + ("\n".join(fact_lines) or ("未找到可引用的手冊事實。" if zh else "No citable manual fact found."))
    if principle_lines and (advice or kept):
        reply += "\n" + "\n".join(principle_lines)
    if advice_lines:
        reply += "\n" + advice_head + "\n" + "\n".join(advice_lines)
    elif kept and obj.get("advice"):
        n = next(iter(by_index))
        line = (f"建議檢查：核對現場情況是否符合 [{n}] 所述手冊條件。" if zh else
                f"Suggested check: verify whether the observed condition matches manual fact [{n}].")
        reply += "\n" + advice_head + "\n" + line
    elif not kept and not calc:
        reply += "\n" + ("請轉工程師確認。" if zh else "Please ask engineering to confirm.")
    if not products:
        reply += "\n" + _general_followup(question)
    return {"status": "answer", "reply": reply,
            "claims": kept, "principles": principles, "advice": advice, "advice_decisions": advice_decisions, "calc": calc, "dropped": dropped}


def endpoint_llm(messages: list[dict], schema: dict, url: str, model: str, template: dict | None = None,
                 thinking: bool = False, temperature: float = 0, seed: int = 0) -> str:
    payload = {"model": model, "messages": messages, "temperature": temperature, "seed": seed,
               "max_tokens": 8192 if thinking else 2000,
               "response_format": {"type": "json_schema", "json_schema": {"name": "reason1", "schema": schema}},
               "chat_template_kwargs": {**(template or {}), "enable_thinking": thinking}}
    req = Request(url.rstrip("/") + "/v1/chat/completions", data=json.dumps(payload).encode(),
                  headers={"Content-Type": "application/json"}, method="POST")
    with urlopen(req, timeout=180) as resp:
        return json.loads(resp.read())["choices"][0]["message"]["content"]


def resolve_products(question: str, recs: list[dict] | None = None) -> list[str]:
    """Resolve an explicit model or family from the verified spec universe, without editing the registry."""
    universe = recs if recs is not None else spec_v3.load()
    rows = [r for r in universe if r["kind"] == "universe" and r["model"] != "all"]
    exact = {r["product"] for r in rows if re.search(rf"(?<![A-Za-z0-9]){re.escape(r['model'])}(?![A-Za-z0-9])", question, re.I)}
    if exact:
        return _product_ids(exact)
    families = {r["product"] for r in rows if re.search(rf"(?<![A-Za-z0-9]){re.escape(r['product'])}(?![A-Za-z0-9])", question, re.I)}
    return _product_ids(families)


def named_products(question: str, engine=None) -> list[str]:
    """Resolve explicit model/family names, including configured query aliases."""
    products = resolve_products(asked.names(question))
    if products or engine is None or not hasattr(engine, "rule"):
        return products
    # Only spec products count as named; protocol ids from the rule router (canopen, cia402, omx) do not.
    spec = {r["product"].casefold(): r["product"] for r in spec_v3.load()}
    return _product_ids(spec[p.casefold()] for p in engine.rule.route(question) if p.casefold() in spec)


def _all_product_ids() -> list[str]:
    """Current product families, used only for an unfiltered evidence search."""
    return _product_ids(retrieve.doc_products().values())


# Rule-router destinations for protocol questions are not product families and
# must never be inferred as the scope of a product manual.
_NON_PRODUCT_FAMILIES = scope.PROTOCOL_FAMILIES


def _retrieve_all_products(engine, question: str):
    """Use the ordinary retriever across every registered product family."""
    products = _all_product_ids()
    if not products:
        return [], [], []
    if hasattr(engine, "retrieve_chunks_for_products"):
        return engine.retrieve_chunks_for_products(question, products)
    return [], [], []


def _products_from_passages(passages: list[dict], limit: int = 5) -> list[str]:
    """Infer only families supported by at least two of the top passages."""
    doc_products = retrieve.doc_products()
    counts: dict[str, int] = {}
    for passage in passages[:limit]:
        product = doc_products.get(passage.get("doc_id"))
        if product and product.casefold() not in _NON_PRODUCT_FAMILIES:
            product = product.casefold()
            counts[product] = counts.get(product, 0) + 1
    return [product for product, count in counts.items() if count >= 2]


def _families_in_top(passages: list[dict], limit: int = 5) -> list[str]:
    mapping = retrieve.doc_products()
    families = []
    for passage in passages[:limit]:
        family = (mapping.get(passage.get("doc_id")) or "").casefold()
        if family and family not in _NON_PRODUCT_FAMILIES and family not in families:
            families.append(family)
    return families


def _inference_evidence_ok(passages: list[dict], products: list[str]) -> bool:
    """Require at least two of the top five passages to support inferred families."""
    mapping = retrieve.doc_products()
    top = [(mapping.get(p.get("doc_id")) or "").casefold() for p in passages[:5]]
    if not products:
        return False
    counts = [top.count(product.casefold()) for product in products]
    return all(count >= 2 for count in counts)


def _product_display_name(product: str, lang: str = "zh") -> str:
    # Registry aliases mix series names and single model codes, so the family id is the stable label.
    return f"{product.upper()} series" if lang == "en" else f"{product.upper()} 系列"


def _can_infer(engine, question: str) -> bool:
    if named_products(question, engine):
        return False
    rule = getattr(engine, "rule", None)
    return not rule or not rule.route(question)


def _passages_for_products(passages: list[dict], products: list[str]) -> list[dict]:
    mapping = retrieve.doc_products()
    wanted = set(_product_ids(products))
    return [p for p in passages if (mapping.get(p.get("doc_id")) or "").casefold() in wanted]


def _scope_reply(reply: str, product: str, lang: str) -> str:
    display = _product_display_name(product, lang)
    scope = (f"Based on the {display} manual; tell me if you use another model." if lang == "en" else
             f"以下依 {display}手冊；若您使用其他型號請告知。")
    return scope + ("\n" + reply if reply else "")


def _prefer_graph_premise_citations(claims: list[dict], premises: list[dict]) -> list[dict]:
    """For exact statement matches, cite the verified table premise first and retain the passage cite."""
    by_text = {re.sub(r"\W+", "", str(p.get("text", "")).casefold()): p for p in premises}
    out = []
    for source in claims:
        claim = dict(source)
        key = re.sub(r"\W+", "", str(claim.get("text", "")).casefold())
        premise = by_text.get(key)
        premise_pages = premise.get("pages") if premise else None
        premise_cite = premise.get("cite") if premise else None
        premise_page = (premise.get("page") if premise else None)
        if premise_page is None and premise_pages:
            premise_page = premise_pages[0]
        if premise_page is None and premise_cite and len(premise_cite) >= 2:
            premise_page = premise_cite[1]
        if premise and premise.get("doc_id") and premise_page is not None:
            old = claim.get("cite") or ([claim.get("doc_id"), *(claim.get("pages") or [])]
                                          if claim.get("doc_id") else None)
            if old and (old[0] != premise["doc_id"] or old[1] != int(premise_page)):
                claim["other_citations"] = [old]
            page = int(premise_page)
            claim.update({"quote": premise.get("quote", claim.get("quote", "")),
                          "doc_id": premise["doc_id"], "pages": [page, page],
                          "cite": [premise["doc_id"], page, page]})
        out.append(claim)
    return out


def routing_reply(question: str) -> str:
    if re.search(r"免費|樣品|free\s+sample|sample\s+policy", question, re.I):
        return ("Please ask sales to confirm sample availability and policy." if mvp4.lang(question) == "en" else
                "樣品提供方式與政策請洽業務確認。")
    if ENGINEERING.search(question):
        return ("Please provide the drive and third-party controller models; engineering must confirm compatibility and test reports." if
                mvp4.lang(question) == "en" else "請提供驅動器型號與第三方主站型號；相容性保證及互通性報告須由工程部確認。")
    return "Please ask sales to confirm price, lead time, and warranty." if mvp4.lang(question) == "en" else ROUTING_REPLY


def subqueries(question: str, llm) -> list[str]:
    try:
        obj = parse(llm([
            {"role": "system", "content": "Split this engineering question into 2 or 3 short, independently verifiable manual-search subqueries. Preserve the original product and key identifiers in each. Search distinct evidence needs such as alarm threshold, acceleration current, and supply voltage drop. Do not invent facts, model names, or numbers. Return JSON only."},
            {"role": "user", "content": question}], SUBQUERY_SCHEMA))
        found = obj.get("queries")
        if isinstance(found, list) and 2 <= len(found) <= 3 and all(isinstance(q, str) and 3 <= len(q.strip()) <= 180 for q in found):
            unique = list(dict.fromkeys(q.strip() for q in found))
            if len(unique) >= 2:
                return unique
    except Exception:
        pass
    return []


def retrieve_reasoning(engine, question: str, llm, products: list[str], manual: list[dict]) -> list[dict]:
    queries = subqueries(question, llm)
    if not queries:
        return manual
    candidates = list(manual)
    seen = {p.get("chunk_id", (p["doc_id"], tuple(p["pages"]), p["text"])) for p in candidates}
    for query in queries:
        routed, _, passages = engine.retrieve_chunks(question + " " + query)
        if products and not set(_product_ids(routed)) & set(_product_ids(products)):
            continue
        for p in passages:
            key = p.get("chunk_id", (p["doc_id"], tuple(p["pages"]), p["text"]))
            if key not in seen:
                candidates.append(p)
                seen.add(key)
    if hasattr(engine, "ix") and len(candidates) > 1:
        scores = engine.ix.score(question, candidates)  # the live T48 cross encoder, on the union
        candidates = [p for _, p in sorted(zip(scores, candidates), key=lambda row: -row[0])]
    return candidates[:max(len(manual), 10)]


def gold_passages(q: dict) -> list[dict]:
    passages, seen = [], set()
    for row in q.get("gold", []):
        doc, page = row["doc_id"], row["page"]
        if (doc, page) in seen:
            continue
        seen.add((doc, page))
        passages.append({"doc_id": doc, "title": mvp4.titles()[doc], "pages": [page, page],
                         "text": mvp4.pages_of(doc)[page]})
    return passages


def _evidence_pages(passages: list[dict], page_key: str = "pages") -> list[list[object]]:
    """Flatten passage page metadata to stable, de-duplicated document/page pairs."""
    pages, seen = [], set()
    for passage in passages:
        doc = passage.get("doc_id")
        values = passage.get(page_key, passage.get("pages", []))
        if not doc or not isinstance(values, (list, tuple)) or not values:
            continue
        if len(values) == 2 and all(isinstance(page, int) for page in values):
            values = range(values[0], values[1] + 1)
        for page in values:
            if not isinstance(page, int):
                continue
            pair = (doc, page)
            if pair not in seen:
                seen.add(pair)
                pages.append([doc, page])
    return pages


def _evidence_trace(passages: list[dict]) -> list[dict]:
    """Return ranked retrieval provenance for product inference audits."""
    rows, seen = [], set()
    has_hit_markers = any("_retrieval_hit" in p for p in passages)
    for p in passages:
        if has_hit_markers and not p.get("_retrieval_hit"):
            continue
        doc = p.get("doc_id")
        pages = p.get("pages") or []
        family = p.get("family", p.get("product_id"))
        if not doc or not pages:
            continue
        for page in pages:
            key = (doc, page)
            if key in seen:
                continue
            seen.add(key)
            row = {"doc_id": doc, "page": page, "family": family}
            if p.get("ce_score") is not None:
                row["ce_score"] = p["ce_score"]
            rows.append(row)
    return rows


def _merge_graph_passages(manual: list[dict], extra: list[dict]) -> list[dict]:
    """Append unique graph passages without changing existing retrieval order."""
    combined = list(manual)
    seen = {p.get("chunk_id", (p.get("doc_id"), tuple(p.get("pages", [])), p.get("text")))
            for p in combined}
    for passage in extra:
        key = passage.get("chunk_id", (passage.get("doc_id"), tuple(passage.get("pages", [])), passage.get("text")))
        if key not in seen:
            combined.append(passage)
            seen.add(key)
    return combined


def ask_live(engine, question: str, gold: list[dict] | None = None, *,
             graph2_enabled: bool | None = None, thinking: bool | None = None,
             forced: tuple[str, bool] | None = None) -> dict:
    """forced = (route, mixed): the caller already chose the route (flow.ask), so the classifier is not asked."""
    import llm1_host
    t0 = time.perf_counter()
    template = llm1_host.MODELS.get(engine.model_name, {}).get("template", {"enable_thinking": False})
    llm = lambda messages, schema: endpoint_llm(messages, schema, engine.llm_url, engine.llm_model, template)
    think = os.environ.get("DEXRAG_REASON_THINK") == "1" if thinking is None else thinking
    if graph2_enabled is None:
        graph2_enabled = os.environ.get("DEXRAG_GRAPH2") == "1"
    # Preserve the legacy CLI check setting; an explicit request mode controls
    # the checker along with the answer-generation calls.
    check_think = True if thinking is None else think
    reason_llm = lambda messages, schema: endpoint_llm(messages, schema, engine.llm_url,
                                                       engine.llm_model, template, thinking=think)
    check_llm = lambda messages, schema: endpoint_llm(messages, schema, engine.llm_url,
                                                       engine.llm_model, template, thinking=check_think)
    kind, mixed = forced or route(question, llm)
    route_s = time.perf_counter() - t0
    if kind == "fact":
        graph_passages = []
        chain_facts = []
        graph_used = False
        explicit = named_products(question, engine)
        inferred = []
        products, ids, retrieved_passages = list(explicit), [], []
        if gold is None and _can_infer(engine, question) and hasattr(engine, "retrieve_chunks_for_products"):
            with engine.lock:  # lanes share last_route / dense state with locked requests
                products, ids, retrieved_passages = _retrieve_all_products(engine, question)
            inferred = _products_from_passages(retrieved_passages)
            if len(_families_in_top(retrieved_passages)) > 3:
                inferred = _families_in_top(retrieved_passages)
            if inferred and (len(inferred) > 3 or _inference_evidence_ok(retrieved_passages, inferred)):
                products = inferred
                retrieved_passages = _passages_for_products(retrieved_passages, inferred)
                ids = []
            else:
                products, ids, retrieved_passages = [], [], []
        if inferred and len(inferred) > 1:
            if len(inferred) > 3:
                per_product = []
                ans = {"status": "clarify", "route": "fact", "reply": "", "claims": []}
            else:
                per_product = []
                for product in inferred:
                    ps = _passages_for_products(retrieved_passages, [product])
                    if ps:
                        per_product.append((product, engine._ask_fact(question, retrieved=([product], [], ps))))
                if len(per_product) == len(inferred) and all(a.get("status") == "answer" for _, a in per_product):
                    blocks = [f"{_product_display_name(product, mvp4.lang(question))}: {a['reply']}"
                              for product, a in per_product]
                    ans = {"status": "answer", "route": "fact", "reply": "\n\n".join(
                               _scope_reply(block, product, mvp4.lang(question))
                               for (product, a), block in zip(per_product, blocks)),
                           "claims": [c for _, a in per_product for c in a.get("claims", [])]}
                else:
                    ans = {"status": "clarify", "route": "fact", "reply": "", "claims": []}
            if ans["status"] == "clarify":
                labels = [_product_display_name(p, mvp4.lang(question)) for p in inferred]
                ans["reply"] = (f"Which product's manual should I use? ({', '.join(labels)})" if mvp4.lang(question) == "en" else
                                f"請問是哪一個產品？（{'、'.join(labels)}）")
                ans["state"] = {"pending": question, "candidates": list(inferred), "inferred": False}
        else:
            if inferred and len(inferred) == 1:
                products = inferred
            if os.environ.get("DEXRAG_GRAPH2_FACT") == "1" and (gold is not None or products):
                import graph1
                if gold is None and not inferred:
                    products, ids, retrieved_passages = engine.retrieve_chunks(question)
                if gold is not None:
                    products = resolve_products(question)
                    if not products and gold and hasattr(engine, "rule"):
                        products = engine.rule.route(question)
                    ids, retrieved_passages = [], list(gold)
                if products and graph1.link(question, products):
                    chunks = retrieve.load_chunks()
                    graph_passages = graph1.passages(question, products, chunks, cap=4)
                    retrieved_passages = _merge_graph_passages(retrieved_passages, graph_passages)
                    chain_facts = graph1.chain(question, products, cap=8)
                    graph_used = True
                    ans = engine._ask_fact(question, retrieved=(products, ids, retrieved_passages))
                elif gold is None:
                    ans = engine._ask_fact(question, retrieved=(products, ids, retrieved_passages))
                else:
                    ans = engine._ask_fact(question, retrieved=(products, ids, retrieved_passages))
            elif gold is None and not inferred:
                ans = engine._ask_fact(question)
            elif gold is None:
                ans = engine._ask_fact(question, retrieved=(products, ids, retrieved_passages))
            else:
                products = resolve_products(question)
                if not products and gold and hasattr(engine, "rule"):
                    products = engine.rule.route(question)
                ans = engine._ask_fact(question, retrieved=(products, [], gold))
        ans["route"] = "fact"
        if inferred and ans.get("status") == "abstain":
            ans = _product_clarification(question)
            ans["route"] = "fact"
        if ans.get("status") == "clarify" and named_products(question, engine):
            ans = {"status": "abstain", "route": "fact", "reply": handoff(question), "claims": []}
        if mixed:
            if (ans.get("status") != "answer" or not ans.get("claims")) and selection_params(question, llm, loose=True):
                products = named_products(question, engine)
                if products:
                    table_answer = selection(question, llm, products, loose=True)
                    if table_answer.get("status") == "answer" and table_answer.get("claims"):
                        ans = table_answer
            ans["reply"] += "\n" + routing_reply(question)
        if inferred and ans.get("status") == "answer":
            if len(inferred) == 1:
                ans["reply"] = _scope_reply(ans.get("reply", ""), inferred[0], mvp4.lang(question))
            ans["state"] = {"pending": question, "candidates": list(inferred), "inferred": True}
        ans.setdefault("timings", {})["route_s"] = round(route_s, 4)
        ans["timings"]["total_s"] = round(time.perf_counter() - t0, 4)
        ans.setdefault("model", engine.model_name)
        if graph_used:
            ans["evidence"] = {
                "retrieved": _evidence_pages(retrieved_passages),
                "graph": _evidence_pages(graph_passages, "_graph_pages"),
                "chain": [[f["doc_id"], int(f["page"])] for f in chain_facts
                          if f.get("doc_id") and f.get("page") is not None],
            }
        elif inferred and ans.get("status") == "answer":
            ans["evidence"] = {"retrieved": _evidence_trace(retrieved_passages)}
        return ans
    if kind == "business":
        return {"status": "answer", "route": kind, "reply": routing_reply(question), "claims": [],
                "timings": {"route_s": round(route_s, 4), "total_s": round(time.perf_counter() - t0, 4)},
                "model": engine.model_name}
    with engine.lock:
        r0 = time.perf_counter()
        explicit = named_products(question, engine)
        inferred_reason_products = []
        inferred_reason_candidates = []
        inferred_reason_clarify = False
        graph_passages = []
        graph_passages_loaded = False
        graph_route_used = False
        chain_facts = []
        if gold is not None:
            manual, _ids = gold, []
            retrieved_passages = list(manual)
            products = explicit
            if not products and gold and hasattr(engine, "rule"):
                products = engine.rule.route(question)
        else:
            products, _ids, manual = engine.retrieve_chunks(question)
            if not explicit and kind == "reasoning" and not products and hasattr(engine, "retrieve_chunks_for_products") and _can_infer(engine, question):
                products, _ids, manual = _retrieve_all_products(engine, question)
                inferred = _products_from_passages(manual)
                if len(_families_in_top(manual)) > 3:
                    inferred = _families_in_top(manual)
                inferred_reason_candidates = list(inferred)
                if inferred and (len(inferred) > 3 or _inference_evidence_ok(manual, inferred)) and len(inferred) == 1:
                    products = inferred
                    inferred_reason_products = inferred
                    manual = _passages_for_products(manual, inferred)
                elif inferred and (len(inferred) > 3 or _inference_evidence_ok(manual, inferred)) and 2 <= len(inferred) <= 3:
                    # Reasoning answers are generated per family below so each
                    # answer remains tied to its own evidence set.
                    products = inferred
                    inferred_reason_products = inferred
                    manual = _passages_for_products(manual, inferred)
                else:
                    products, _ids, manual = [], [], []
                    inferred_reason_clarify = True
            products = _product_ids(products)
            if explicit and not set(_product_ids(explicit)) & set(products):
                routed, ids, passages = engine.retrieve_chunks(question + " " + explicit[0])
                if set(_product_ids(routed)) & set(_product_ids(explicit)):
                    products, _ids, manual = _product_ids(routed), ids, passages
                else:
                    manual, _ids = [], []
            if explicit:
                products = explicit
            if kind == "reasoning" and sizing_inputs(question) is None:
                manual = retrieve_reasoning(engine, question, llm, products, manual)
                retrieved_passages = list(manual)
                if os.environ.get("DEXRAG_GRAPH") == "1" or graph2_enabled:
                    import graph1
                    chunks = retrieve.load_chunks()
                    graph_passages = graph1.passages(question, products, chunks, cap=4)
                    manual = _merge_graph_passages(manual, graph_passages)
                    graph_passages_loaded = True
            else:
                retrieved_passages = list(manual)
        graph2_reasoning = graph2_enabled and kind == "reasoning"
        graph2_fact_enabled = os.environ.get("DEXRAG_GRAPH2_FACT") == "1"
        if graph2_fact_enabled and kind == "selection" and products:
            import graph1
            if graph1.link(question, products):
                graph_route_used = True
                chunks = retrieve.load_chunks()
                graph_passages = graph1.passages(question, products, chunks, cap=4)
                manual = _merge_graph_passages(manual, graph_passages)
                graph_passages_loaded = True
                chain_facts = graph1.chain(question, products, cap=8)
        if graph2_reasoning:
            import graph1
            chain_facts = graph1.chain(question, products, cap=8)
            if not graph_passages_loaded:
                chunks = retrieve.load_chunks()
                graph_passages = graph1.passages(question, products, chunks, cap=4)
                manual = _merge_graph_passages(manual, graph_passages)
                graph_passages_loaded = True
        chain_claims = [{"text": f["text"], "quote": f.get("quote", ""),
                         "doc_id": f["doc_id"], "pages": [int(f["page"]), int(f["page"])],
                         "cite": [f["doc_id"], int(f["page"]), int(f["page"])]}
                        for f in chain_facts if f.get("doc_id") and f.get("page") is not None]
        retrieval_s = time.perf_counter() - r0
    fact = engine._ask_fact(question, retrieved=(products, _ids, manual))
    # A cross-candidate comparison can be answered from the spec table even
    # though no single product was named. Product-specific facts still need
    # clarification when no product can be resolved.
    if fact["status"] == "clarify" and not explicit and (kind not in ("reasoning", "selection") or inferred_reason_clarify):
        ans = fact
    else:
        a0 = time.perf_counter()
        with engine.lock:
            if kind == "selection":
                selected = selection(question, llm, products)
                # Select-2: a condition the table cannot check is a final hand-off, not a cue to answer from the manual.
                if not selected.get("final") and len(_product_ids(explicit)) == 1 and _selection_no_match(selected):
                    # A family can contain several models. Keep model selection
                    # as the primary path, then use its manual only on no-match.
                    ans = dict(fact)
                    kind = "fact"
                else:
                    ans = selected
            else:
                # The two GPU sizing rows timed out at 180 s with thinking enabled.
                # Their numeric inputs are validated and calculated in code.
                sizing = sizing_inputs(question) is not None
                sizing_llm = llm if think and sizing else reason_llm
                sample_llm = lambda messages, schema, i: endpoint_llm(messages, schema, engine.llm_url,
                                                                       engine.llm_model, template,
                                                                       thinking=think and not sizing,
                                                                       temperature=.7, seed=i + 1)
                verified = (chain_claims + fact.get("claims", []))[:12] if graph2_reasoning else fact.get("claims", [])
                if len(inferred_reason_products) > 1:
                    mapping = retrieve.doc_products()
                    parts = []
                    for product in inferred_reason_products:
                        pmanual = _passages_for_products(manual, [product])
                        pverified = [c for c in verified if mapping.get(c.get("doc_id")) == product]
                        part = reasoning(question, sizing_llm, pmanual, [product], thinking=think and not sizing,
                                         sample_llm=sample_llm, check_llm=check_llm,
                                         use_only_manual=gold is not None, verified_claims=pverified,
                                         max_claims=12 if graph2_reasoning else None)
                        parts.append((product, part))
                    if all(p.get("status") == "answer" for _, p in parts):
                        ans = {"status": "answer", "reply": "\n\n".join(
                            f"{_product_display_name(product, mvp4.lang(question))}: " + (p.get("reply", ""))
                            for product, p in parts),
                               "claims": [c for _, p in parts for c in p.get("claims", [])],
                               "advice": [c for _, p in parts for c in p.get("advice", [])]}
                    else:
                        ans = {"status": "clarify", "reply": ("Which product's manual should I use?" if mvp4.lang(question) == "en" else
                               "請問您使用哪一個產品？"), "claims": []}
                else:
                    ans = reasoning(question, sizing_llm, manual, products, thinking=think and not sizing,
                                    sample_llm=sample_llm, check_llm=check_llm, use_only_manual=gold is not None,
                                    verified_claims=verified, max_claims=12 if graph2_reasoning else None)
        answer_s = time.perf_counter() - a0
        meaningful = ans["status"] == "answer" and (ans.get("claims") or ans.get("advice") or ans.get("calc") or
                      (kind == "selection" and ans.get("coverage"))) or kind == "selection" and ans.get("final")
        if not meaningful:
            decisions = ans.get("advice_decisions", [])
            reason_dropped = ans.get("dropped", [])
            if inferred_reason_products and fact.get("status") != "answer":
                ans = _product_clarification(question)
            elif fact["status"] != "clarify":
                ans = dict(fact)
            else:
                reply = handoff(question)
                if kind == "reasoning" and not explicit:
                    reply += "\n" + _general_followup(question)
                ans = {"status": "abstain", "reply": reply, "claims": []}
            if kind == "reasoning":
                ans["advice_decisions"] = decisions
                ans["reason_dropped"] = reason_dropped
    # Product identity is already present in the question. If the fact path
    # nevertheless asks for it again, preserve the no-data outcome instead.
    if ans.get("status") == "clarify" and explicit:
        ans = {"status": "abstain", "reply": handoff(question), "claims": []}
    if graph2_reasoning and ans.get("claims"):
        ans["claims"] = _prefer_graph_premise_citations(ans["claims"], chain_claims)
    if kind == "reasoning" and not explicit and len(inferred_reason_products) == 1 and ans.get("status") == "answer":
        ans["reply"] = _scope_reply(ans.get("reply", ""), inferred_reason_products[0], mvp4.lang(question))
        ans["state"] = {"pending": question, "candidates": list(inferred_reason_products), "inferred": True}
    elif ans.get("status") == "clarify" and (inferred_reason_clarify or len(inferred_reason_products) > 1):
        candidates = inferred_reason_candidates or inferred_reason_products
        labels = [_product_display_name(p, mvp4.lang(question)) for p in candidates]
        ans["reply"] = (f"Which product's manual should I use? ({', '.join(labels)})" if mvp4.lang(question) == "en" else
                        f"請問是哪一個產品？（{'、'.join(labels)}）")
        ans["state"] = {"pending": question, "candidates": list(candidates), "inferred": False}
    ans["route"] = kind
    if kind == "reasoning" or graph_route_used:
        ans["evidence"] = {"retrieved": _evidence_pages(retrieved_passages),
                            "graph": _evidence_pages(graph_passages, "_graph_pages")}
        if graph2_reasoning or (kind == "selection" and graph_route_used):
            ans["evidence"]["chain"] = [[f["doc_id"], int(f["page"])] for f in chain_facts
                                          if f.get("doc_id") and f.get("page") is not None]
    elif kind == "fact":
        ans["evidence"] = {"retrieved": _evidence_trace(retrieved_passages)}
    ans["model"] = engine.model_name
    ans["timings"] = {"route_s": round(route_s, 4), "retrieval_s": round(retrieval_s, 4),
                      "answer_s": round(answer_s, 4) if fact["status"] != "clarify" else 0,
                      "total_s": round(time.perf_counter() - t0, 4)}
    ans["claims"] = [c if "doc_id" in c else
                     {"text": c["text"], "quote": c["quote"], "doc_id": c["cite"][0],
                      "title": c["cite"][0] if c["cite"][0].startswith("工程案例") else engine.titles.get(c["cite"][0], c["cite"][0]),
                      "pages": c["cite"][1:]} for c in ans.get("claims", [])]
    return ans


def run(qfile: Path, out: Path, model: str, gold_evidence: bool = False) -> None:
    from demo.server import DemoEngine
    if gold_evidence and qfile.resolve() != (ROOT / "eval/reason1/ai_dev.jsonl").resolve():
        raise SystemExit("REFUSED: --gold-evidence is only for eval/reason1/ai_dev.jsonl")
    if out.exists():
        raise SystemExit(f"REFUSED: {out} already exists")
    engine = DemoEngine(device="cuda", model_name=model)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8") as stream:
        for q in (json.loads(s) for s in qfile.read_text("utf-8").splitlines() if s.strip()):
            ans = ask_live(engine, q["question"], gold_passages(q) if gold_evidence else None)
            if gold_evidence:
                ans["diagnostic"] = "gold_evidence"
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
    ap.add_argument("--gold-evidence", action="store_true", help="ai_dev diagnostic: replace retrieval with gold document pages")
    a = ap.parse_args()
    if a.run:
        if not a.qfile or not a.out:
            ap.error("--run needs --qfile and --out")
        run(a.qfile, a.out, a.model, a.gold_evidence)
    else:
        ap.print_help()
