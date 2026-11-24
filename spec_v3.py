"""Reason-1 item 1: typed spec table from the drive spec sheets (corpus_v3).

  DEXRAG_MVP=3 python3 spec_v3.py --build   eval/reason1/spec_parts/*.jsonl -> index/spec_v3.jsonl (+ dropped report)
  DEXRAG_MVP=3 python3 spec_v3.py --test    self-check

The parts are drafted by an LLM from the Markdown manuals. Nothing in them is trusted: a record is kept only when its
quote is on that page (mvp4.has, the claim check's rule) and its min/max numbers are printed in the quote.
select() answers "which model meets X" and says when the comparison is incomplete (Codex review finding 2).
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

import mvp4
import mvp_index

ROOT = Path(__file__).resolve().parent
SRC, PARTS, OUT = ROOT / "corpus_v3/src", ROOT / "eval/reason1/spec_parts", ROOT / "index/spec_v3.jsonl"
FIELDS = {"supply_voltage": "V", "rated_current": "A", "peak_current": "A", "rated_power": "W",
          "operating_temp": "°C", "storage_temp": "°C", "ip_rating": None, "feedback": None, "interfaces": None,
          # Select-3: attributes from eval/reason1/spec_attrs.py (spec-sheet lines only; a model without one is unknown)
          "sto": None, "position_control": None, "dual_encoder": None, "dual_motor": None,
          "speed_range": "r/min", "size_mm": "mm"}
# A printed yes/no attribute: a record whose value lacks the tag is a printed "no" (AFS 「Position Control | X」), and
# a model whose records disagree (AFS U500RA: X on p1, "Simple Position Control" on p2) is not judged.
BOOL_FIELDS = ("sto", "position_control", "dual_encoder", "dual_motor")
# A default range the sheet says can be changed by parameter (AFS *1, EV *3): not covering the asked value is not a
# printed "does not meet", so the model is not judged.
ADJUSTABLE_FIELDS = ("speed_range",)
PAGE_RX = re.compile(r"<!-- page (\d+) -->")
# Value words printed in spec_parts, with the spellings customers type for them. The question and the record go
# through the same value_tags(), so "CANBUS" and "CANOpen" meet on one tag. Most specific alias first: its matched
# text is the value shown in replies, so "絕對型編碼器" stays whole instead of becoming "編碼器".
VALUE_TAGS = {
    "interfaces": (
        ("CAN", r"CAN[\s-]?BUS|CAN[\s-]?open|(?-i:(?<![A-Za-z])CAN(?![A-Za-z]))"),  # bare "can" is an English verb
        ("RS485", r"RS[\s-]?485|EIA[\s-]?485"),
        ("RS232", r"RS[\s-]?232"),
        ("EtherCAT", r"Ether[\s-]?CAT|(?<![A-Za-z])ECAT(?![A-Za-z])"),
        ("Modbus", r"Modbus"),
        ("UART", r"(?<![A-Za-z])UART(?![A-Za-z])"),
    ),
    "feedback": (
        ("ABS_ENC", r"absolute[\s-]+encoders?|絕對[型式]?編碼器"),
        ("INC_ENC", r"incremental[\s-]+encoders?|增量(?:差分|型|式)?編碼器|相對型簡線式編碼器|相對[型式]編碼器"),
        ("MAG_ENC", r"magnetic[\s-]+encoders?|磁[性式]?編碼器"),
        ("HALL", r"(?<![A-Za-z])Halls?(?![A-Za-z])|霍爾"),
        ("ENC", r"encoders?|編碼器"),
    ),
    "supply_voltage": (
        ("1PH", r"單相|單/三相|single[\s-]*(?:/\s*three[\s-]*)?phase|(?<![\d.])1[\s-]*phase"),
        ("3PH", r"三相|three[\s-]*phase|(?<![\d.])3[\s-]*phase"),
        ("AC", r"(?<![A-Za-z])VAC(?![A-Za-z])|交流|(?<![A-Za-z])AC(?![A-Za-z])"),
        ("DC", r"(?<![A-Za-z])VDC(?![A-Za-z])|直流|(?<![A-Za-z])DC(?![A-Za-z])"),  # "24VDC", or the unit in a cell of its own
    ),
    "sto": (("STO", r"(?<![A-Za-z])STO\d?(?![A-Za-z])|safe\s+torque\s+off|安全(?:轉矩|扭矩)(?:關閉)?"),),
    # The OMS/OMJ1E/RMS1 sheets list modes ("Duty, Speed, Position, Torque limit"): a bare "Position" counts only in such
    # a list, so "home position" in a question is not a position-control condition.
    "position_control": (("POS", r"位置控制|位置模式|position[\s-]+(?:control|mode)|(?<![A-Za-z])Position(?=\s*,)"),),
    "dual_encoder": (("DUAL_ENC", r"雙編碼器|dual[\s-]+encoders?|(?:兩|二|2)\s*(?:個|組)\s*編碼器|two\s+encoders"),),
    "dual_motor": (("DUAL_MOTOR", r"雙驅|雙軸|兩軸|二軸|dual[\s-]+(?:axis|axes|motors?|drive)|two[\s-]+(?:axis|axes|motors?)|"
                                  r"(?:兩|二|2)\s*(?:顆|個|台|組)\s*馬達"),),
}
CURRENT_KIND = {"AC", "DC"}


def value_tags(text: str, field: str) -> list[tuple[str, str]]:
    """(tag, matched text) for each value word of field in text, in VALUE_TAGS order; a phase implies AC."""
    out = []
    for tag, rx in VALUE_TAGS.get(field, ()):
        m = re.search(rx, text or "", re.I)
        if m:
            out.append((tag, m.group()))
    if field == "supply_voltage" and {"1PH", "3PH"} & {t for t, _ in out} and all(t != "AC" for t, _ in out):
        out.append(("AC", ""))
    return out


def record_tags(r: dict) -> set[str]:
    """Tags a spec record states, read from its value. An interface quote's first cell may add the port it names
    ("| RS232 | 115200 bps"), but only when it names one port: DEV's "RS485 or CAN BUS* (擇一使用)" is a choice,
    not both. A feedback quote can span several models' columns, so feedback reads value only. conditions is
    drafted text (the M1 notes name both C and E ports), so only AC/DC may fall back to it."""
    field = r.get("field", "")
    text = r.get("value", "") + (" " + r.get("quote", "") if field == "supply_voltage" else "")
    tags = {t for t, _ in value_tags(text, field)}
    if field == "interfaces":
        cells = [c for c in r.get("quote", "").split("|") if c.strip()]
        head = {t for t, _ in value_tags(cells[0], field)} if cells else set()
        if len(head) == 1:
            tags |= head
    if field == "supply_voltage" and not tags & CURRENT_KIND:
        tags |= {t for t, _ in value_tags(r.get("conditions", ""), "supply_voltage") if t in CURRENT_KIND}
    return tags


def pages(doc_id: str, _cache: dict = {}) -> dict[int, str]:
    if doc_id not in _cache:
        parts = PAGE_RX.split((SRC / f"{doc_id}.md").read_text(encoding="utf-8"))
        _cache[doc_id] = {int(parts[i]): mvp_index.ws(parts[i + 1]) for i in range(1, len(parts) - 1, 2)}
    return _cache[doc_id]


# Corpus notes ([手冊不一致：…], [原印 …], [判讀] …): a line carrying one is not quoted for a Select-3 field, even when the
# quote stops before the note (eval/sel/README: annotated text is not evidence).
ANNOTATION = re.compile(r"\[(?:手冊|中英版|原印|判讀|待確認|來源遮擋|截圖印|依新版規格書)")


def raw_lines(doc_id: str, page: int, _cache: dict = {}) -> list[str]:
    if doc_id not in _cache:
        parts = PAGE_RX.split((SRC / f"{doc_id}.md").read_text(encoding="utf-8"))
        _cache[doc_id] = {int(parts[i]): parts[i + 1].splitlines() for i in range(1, len(parts) - 1, 2)}
    return _cache[doc_id].get(page, [])


def annotated(r: dict) -> bool:
    """The page line holding the record's quote carries a corpus note."""
    q = mvp_index.ws(r.get("quote", ""))
    return any(ANNOTATION.search(line) for line in raw_lines(r["doc_id"], r["page"]) if mvp4.has(q, mvp_index.ws(line)))


def num_in(x: float, text: str) -> bool:
    """x is printed in text as a whole number (40 not in 400; 40 matches 40.0, -40 matches −40)."""
    t = text.replace("−", "-").replace("－", "-").replace("～", "~")
    s = f"{x:g}"
    return re.search(rf"(?<![\d.]){re.escape(s.lstrip('-'))}(?:\.0+)?(?![\d.])", t) is not None


def why_bad(r: dict) -> str:
    """'' if the record holds; else the reason it is dropped."""
    try:
        text = pages(r["doc_id"]).get(r["page"])
    except FileNotFoundError:
        return "no such doc"
    if text is None:
        return "no such page"
    if not mvp4.has(mvp_index.ws(r.get("quote", "")), text):
        return "quote not on page"
    if r["kind"] == "universe":
        return "" if r.get("model") else "no model"
    if r.get("field") not in FIELDS:
        return "unknown field"
    if list(FIELDS).index(r["field"]) >= list(FIELDS).index("sto") and annotated(r):
        return "annotated line"
    for k in ("min", "max"):
        v = r.get(k)
        if v is not None and not num_in(float(v), mvp_index.ws(r["quote"])):
            return f"{k} {v} not in quote"
    if FIELDS[r["field"]] and r.get("min") is None and r.get("max") is None:
        return "numeric field without a number"
    return ""


def build() -> None:
    keep, drop = [], []
    for f in sorted(PARTS.glob("*.jsonl")):
        for line in f.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            r = json.loads(line)
            (drop if (w := why_bad(r)) else keep).append({**r, "why": w} if w else r)
    seen, out = set(), []
    for r in keep:  # the en and zh sheets often print the same row; keep one per (model, field, value, doc)
        k = (r["kind"], r["product"], r["model"], r.get("field"), r.get("min"), r.get("max"), r.get("value"), r["doc_id"])
        if k not in seen:
            seen.add(k)
            out.append(r)
    OUT.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in out), encoding="utf-8")
    (OUT.with_suffix(".dropped.jsonl")).write_text(
        "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in drop), encoding="utf-8")
    print(f"kept {len(out)} (universe {sum(r['kind'] == 'universe' for r in out)}), dropped {len(drop)}")
    old = [r for r in out if r["kind"] == "spec" and r["field"] not in BOOL_FIELDS + ("speed_range", "size_mm")]
    print(f"report only: {sum(annotated(r) for r in old)} earlier records quote an annotated line (kept as before)")
    for r in drop:
        print("  drop", r["product"], r.get("model"), r.get("field"), r["doc_id"], r["page"], "-", r["why"])


def load(path: Path = OUT) -> list[dict]:
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]


def covers(rec: dict, model: str) -> bool:
    return rec["model"] == model or rec["model"] == "all"


# A rating printed with its condition: cooling, a time limit, a supply line, a channel (Select-2 s4/s5).
RATING_FIELDS = ("rated_current", "peak_current", "rated_power")
# Fields where any printed value may meet (a rating under a condition; a speed range per feedback type, Select-3).
MULTI_FIELDS = RATING_FIELDS + ("speed_range",)
QUALIFIER = re.compile(r"with|for\s+\d|cooling|\bsec|秒|散熱|phase|相|VAC|VDC|單路|per\s+channel|Hall|Encoder|霍爾|編碼器", re.I)


def cell(r: dict) -> str:
    """The printed text of a rating: the quote's table cell holding the record's number when that cell carries a
    condition the drafted value leaves out ("30A (with extra cooling)", "45 for 10 sec"); otherwise the value.
    The quote is verified on its page, so the condition shown is printed text, not the drafted conditions field."""
    value = r.get("value", "")
    if r.get("field") not in MULTI_FIELDS or r.get("min") is None:
        return value
    for c in re.split(r"\||<br>", r.get("quote", "")):
        c = c.strip()
        if num_in(float(r["min"]), mvp_index.ws(c)):
            return c if QUALIFIER.search(c) and not QUALIFIER.search(value) else value
    return value


def supply_matches(r: dict, supply: dict) -> bool:
    """A power rating printed for a supply line ("400 (220VAC)", "1000 (3 Phase 220VAC)") applies to the asked AC
    supply when its voltage is the asked one and its phase, if printed, is an asked phase. A rating printed without a
    line voltage is not evidence for an AC condition (the AFS sheet rates each model per line voltage and phase)."""
    text = r.get("value", "") + " " + r.get("quote", "")
    volts = {float(v) for v in re.findall(r"(?<![\d.])(\d+(?:\.\d+)?)\s*V(?:AC)?(?![A-Za-z])", text, re.I)}
    if not volts & set(supply.get("volts") or ()):
        return False
    phases = {t for t, _ in value_tags(text, "supply_voltage")} & {"1PH", "3PH"}
    asked = set(supply.get("phases") or ())
    return not (phases and asked and not phases & asked)


def select(recs: list[dict], field: str, lo: float | None = None, hi: float | None = None,
           mode: str = "contains", value: str | None = None, condition: str | None = None,
           tags: list[str] | None = None, supply: dict | None = None) -> dict:
    """Filter stated specs. A missing field is never evidence that a model fails.

    contains tests an operating interval; at_least/at_most test a rated bound; between tests that a rating lies in
    [lo, hi]; has_field tests presence. A rating (RATING_FIELDS) with several printed values meets when any of them
    meets, and the row's "pass" lists the ones that do, so the reply can state their condition (Select-2 s5). Other
    fields' records must agree: when some pass and some fail, the model is "missing" (the sheets conflict), not failed.
    tags (value_tags of the question) must all be in a record's record_tags. An interface or feedback model whose
    records lack the tag is "unlisted", not a failure: the manual not printing a port is not a statement that the
    model lacks it. A supply record of the other kind (AC vs DC) fails, with "current" naming the record's kind.
    supply (an AC voltage and phases asked beside a power rating) keeps the power ratings printed for that supply.
    """
    if mode not in {"contains", "at_least", "at_most", "between", "has_field"}:
        raise ValueError(f"unknown selection mode: {mode}")
    universe = sorted({(r["product"], r["model"]) for r in recs if r["kind"] == "universe"})
    meets, fails, missing, unlisted = [], [], [], []
    want = set(tags or ())
    for prod, model in universe:
        rs = [r for r in recs if r["kind"] == "spec" and r["product"] == prod and r["field"] == field and covers(r, model)]
        if field == "rated_power" and supply:
            rs = [r for r in rs if supply_matches(r, supply)]  # another supply condition's rating is not evidence
        elif condition:
            specific = [r for r in rs if condition.casefold() in (r.get("conditions", "") + " " + r.get("value", "")).casefold()]
            if specific:
                rs = specific
            elif field == "rated_power":
                rs = []  # another supply condition's rating is not evidence for this one
        if not rs:
            missing.append((prod, model))
            continue
        if mode in ("contains", "between") and any((lo is not None and r.get("min") is None) or
                                                   (hi is not None and r.get("max") is None) for r in rs) or (
                mode == "at_least" and any(r.get("min") is None for r in rs)) or (
                mode == "at_most" and any(r.get("min" if field == "supply_voltage" else "max") is None for r in rs)):
            missing.append((prod, model))
            continue
        if field == "supply_voltage" and want & CURRENT_KIND and not any(record_tags(r) & CURRENT_KIND for r in rs):
            missing.append((prod, model))  # AC or DC not stated: cannot judge
            continue

        def passes(r: dict) -> bool:
            if want:
                if not want <= record_tags(r):
                    return False
            elif value is not None and value.casefold() not in r.get("value", "").casefold():
                return False
            if mode == "has_field":
                return True
            low, high = r.get("min"), r.get("max")
            if mode == "contains":
                return (lo is None or low is not None and low <= lo) and (hi is None or high is not None and high >= hi)
            if mode == "between":
                return low is not None and high is not None and (lo is None or low >= lo) and (hi is None or high <= hi)
            if mode == "at_least":
                return lo is not None and low is not None and low >= lo
            if field == "supply_voltage":
                return hi is not None and low is not None and low <= hi
            return hi is not None and high is not None and high <= hi
        verdicts = [passes(r) for r in rs]
        row = {"product": prod, "model": model, "evidence": rs}
        if field in MULTI_FIELDS and mode != "has_field" and any(verdicts) and not all(verdicts):
            # Any printed rating may meet only when a passing one carries its condition (「30A (with extra cooling)」);
            # an unconditioned pass beside an unconditioned fail (EV 200 W vs 350 W) is a conflict: not judged.
            qualified = lambda r: bool(QUALIFIER.search(cell(r)))
            if not any(v and qualified(r) for r, v in zip(rs, verdicts)) and \
                    any(not v and not qualified(r) for r, v in zip(rs, verdicts)):
                missing.append((prod, model))
                continue
        if field in BOOL_FIELDS and any(verdicts) and not all(verdicts):
            missing.append((prod, model))  # the sheets print yes and no: cannot judge (Select-3)
            continue
        if value is not None or want or field in MULTI_FIELDS:
            ok = any(verdicts)
            if ok and mode != "has_field" and field in MULTI_FIELDS:
                row["pass"] = [r for r, v in zip(rs, verdicts) if v]
        elif any(verdicts) and not all(verdicts):
            missing.append((prod, model))  # the printed records disagree: cannot judge
            continue
        else:
            ok = all(verdicts)
        if not ok and want and field in ("interfaces", "feedback"):
            unlisted.append(row)
            continue
        if not ok and field in ADJUSTABLE_FIELDS:
            missing.append((prod, model))  # outside the default range only; the sheet says it can be set (Select-3)
            continue
        if not ok and want & CURRENT_KIND:
            kinds = set().union(*(record_tags(r) & CURRENT_KIND for r in rs))
            if not kinds & want:
                row["current"] = "/".join(sorted(kinds))
        (meets if ok else fails).append(row)
    return {"meets": meets, "fails": fails, "missing": missing, "unlisted": unlisted, "complete": not missing}


def test() -> None:
    assert num_in(40, "0 ~ 40 °C") and not num_in(40, "400 W") and num_in(-40, "−40 ~ 85") and num_in(24, "24.0V")
    assert not num_in(4, "24V")
    u = lambda p, m: {"kind": "universe", "product": p, "model": m}
    s = lambda p, m, lo, hi: {"kind": "spec", "product": p, "model": m, "field": "operating_temp", "min": lo, "max": hi}
    recs = [u("a", "A1"), u("a", "A2"), u("b", "B1"), s("a", "all", 0, 40), s("b", "B1", -40, 70)]
    r = select(recs, "operating_temp", -40, 70)
    assert [m["model"] for m in r["meets"]] == ["B1"] and r["complete"]
    recs.append(u("c", "C1"))
    r = select(recs, "operating_temp", -40, 70)
    assert not r["complete"] and r["missing"] == [("c", "C1")]
    watts = [u("a", "A1"), u("a", "A2"),
             {"kind": "spec", "product": "a", "model": "A1", "field": "rated_power", "min": 400, "max": 400, "value": "400 W"},
             {"kind": "spec", "product": "a", "model": "A2", "field": "rated_power", "min": 500, "max": 500, "value": "500 W"}]
    assert [x["model"] for x in select(watts, "rated_power", lo=450, mode="at_least")["meets"]] == ["A2"]
    assert [x["model"] for x in select(watts, "rated_power", hi=450, mode="at_most")["meets"]] == ["A1"]
    assert len(select(watts, "rated_power", mode="has_field")["meets"]) == 2
    supply = [u("a", "A1"), u("a", "A2"),
              {"kind": "spec", "product": "a", "model": "A1", "field": "supply_voltage", "min": 20, "max": 58},
              {"kind": "spec", "product": "a", "model": "A2", "field": "supply_voltage", "min": 5, "max": 24}]
    assert [x["model"] for x in select(supply, "supply_voltage", hi=10, mode="at_most")["meets"]] == ["A2"]
    unknown_min = [u("a", "A1"), {"kind": "spec", "product": "a", "model": "A1",
                                   "field": "supply_voltage", "min": None, "max": 24}]
    assert not select(unknown_min, "supply_voltage", hi=10, mode="at_most")["complete"]
    # Select-2 s5: a rating meets when any printed value does, and the reply cites the printed condition
    cool = {"kind": "spec", "product": "a", "model": "A1", "field": "rated_current", "min": 30, "max": 30, "value": "30A",
            "quote": "| Rated output current (rms) | A | 15 | 30A (with extra cooling) |"}
    res = select([u("a", "A1"), cool], "rated_current", lo=28, mode="at_least")
    assert [m["model"] for m in res["meets"]] == ["A1"] and cell(res["meets"][0]["pass"][0]) == "30A (with extra cooling)"
    two = [u("a", "A1"), {**cool, "min": 15, "max": 15, "value": "15"}, cool]
    assert [m["model"] for m in select(two, "rated_current", lo=20, mode="at_least")["meets"]] == ["A1"]
    assert [m["model"] for m in select(two, "rated_current", lo=10, hi=16, mode="between")["meets"]] == ["A1"]
    assert not select(two, "rated_current", lo=31, hi=40, mode="between")["meets"]
    # two unconditioned ratings that disagree (200 W vs 350 W) leave the model unjudged, not met
    plain = lambda v: {"kind": "spec", "product": "a", "model": "A1", "field": "rated_power", "min": v, "max": v,
                       "value": f"{v} W", "quote": f"| Rated Output Power | {v} W |"}
    res = select([u("a", "A1"), plain(200), plain(350)], "rated_power", lo=300, mode="at_least")
    assert not res["meets"] and not res["fails"] and res["missing"] == [("a", "A1")]
    assert select([u("a", "A1"), plain(200), plain(350)], "rated_power", lo=150, mode="at_least")["meets"]
    # records of a non-rating field that disagree (en 12 V, zh 24 V) leave the model unjudged, not failed
    volts = [u("a", "A1"), {"kind": "spec", "product": "a", "model": "A1", "field": "supply_voltage", "min": 12, "max": 12},
             {"kind": "spec", "product": "a", "model": "A1", "field": "supply_voltage", "min": 24, "max": 24}]
    res = select(volts, "supply_voltage", 24, 24)
    assert not res["meets"] and not res["fails"] and res["missing"] == [("a", "A1")]
    # a power rating applies to an AC supply only when printed for that voltage and a compatible phase
    pw = lambda v: {"kind": "spec", "product": "a", "model": "A1", "field": "rated_power", "min": float(v.split()[0]),
                    "max": float(v.split()[0]), "value": v, "quote": v}
    afs = [u("a", "A1"), pw("1000 (3 Phase 220VAC)"), pw("350 (1 Phase 110VAC)")]
    assert select(afs, "rated_power", lo=300, mode="at_least", supply={"volts": [110], "phases": ["1PH"]})["meets"]
    assert select(afs, "rated_power", lo=800, mode="at_least", supply={"volts": [220], "phases": ["1PH"]})["missing"]
    assert select(afs, "rated_power", lo=800, mode="at_least", supply={"volts": [220], "phases": ["3PH"]})["meets"]
    # Select-3: a printed yes/no attribute; a printed "X" fails, yes and no on one model is not judged, no record is unknown
    pos = lambda m, v: {"kind": "spec", "product": "a", "model": m, "field": "position_control", "min": None, "max": None,
                        "value": v, "quote": v}
    yn = [u("a", "A1"), u("a", "A2"), u("a", "A3"), u("a", "A4"), pos("A1", "Duty, Speed, Position, Torque limit"),
          pos("A2", "X"), pos("A3", "X"), pos("A3", "Speed Control, Duty Control, Simple Position Control")]
    res = select(yn, "position_control", mode="has_field", tags=["POS"])
    assert [m["model"] for m in res["meets"]] == ["A1"] and [m["model"] for m in res["fails"]] == ["A2"]
    assert sorted(res["missing"]) == [("a", "A3"), ("a", "A4")] and not res["unlisted"]
    assert not value_tags("go back to the home position", "position_control")
    # a default speed range that misses the asked speed is not judged (settable by parameter); a passing one is cited
    spd = lambda m, v, lo: {"kind": "spec", "product": "a", "model": m, "field": "speed_range", "min": lo, "max": 3500,
                            "value": v, "quote": "| Hall: 100 ~ 3500 r/min | Encoder: 10 ~ 3500 r/min |"}
    res = select([u("a", "A1"), u("a", "A2"), spd("A1", "Hall: 100 ~ 3500 r/min", 100),
                  spd("A1", "Encoder: 10 ~ 3500 r/min", 10), spd("A2", "Hall: 100 ~ 3500 r/min", 100)],
                 "speed_range", lo=50, hi=50)
    assert [m["model"] for m in res["meets"]] == ["A1"] and res["missing"] == [("a", "A2")] and not res["fails"]
    assert [cell(r) for r in res["meets"][0]["pass"]] == ["Encoder: 10 ~ 3500 r/min"]
    # an outline printed as an upper bound ("< (50) * (56) * (15)") passes at_most and is unknown for at_least
    size = [u("a", "A1"), {"kind": "spec", "product": "a", "model": "A1", "field": "size_mm", "min": None, "max": 56}]
    assert select(size, "size_mm", hi=100, mode="at_most")["meets"]
    assert select(size, "size_mm", lo=40, mode="at_least")["missing"] == [("a", "A1")]
    if OUT.exists():  # every kept record still passes the build check
        bad = [r for r in load() if why_bad(r)]
        assert not bad, bad[:3]
    print("ok")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--build", action="store_true")
    ap.add_argument("--test", action="store_true")
    a = ap.parse_args()
    build() if a.build else test() if a.test else ap.print_help()
    sys.exit(0)
