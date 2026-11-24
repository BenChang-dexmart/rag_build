#!/usr/bin/env python3
"""Select-2 CPU scorer: the selection route (rule parse + spec-table lookup, `entails` set to pass) against model keys.

  DEXRAG_MVP=3 python3 eval/sel/score_sel.py run OUT.json            replies of dev_sel (40) and ai_dev's 8 selection items
  DEXRAG_MVP=3 python3 eval/sel/score_sel.py parse OUT.json          route / selection_params / conditions of every dev set
  DEXRAG_MVP=3 python3 eval/sel/score_sel.py score RUN.json [--before RUN0.json] [--parse-before P0.json --parse-after P1.json]

Spec: reviews/2026-11-24-fable-plan-to-1127.md line B. Rules, per item and summed:
  R1  a model the reply lists as qualifying is not in the key                          (target: 0 items)
  R2  a count the reply writes ("共 N 款", "共有 N 款", "比對到 N 款", "Showing 3 of N", "N matching") != key count
  R3  items correct before stay correct (dev_sel and ai_dev's 8); parse changes over every dev set are listed
  R4  negative-fact wording (check_dev_sel.NEG_FACT plus English forms), or a model the key marks unlisted written
      as failing / "no model meets" said while the key lists unlisted models
Report-only: FN (says no model meets while the key is non-empty, or names a key model in a 不符合 line), COND (a listed
model with key model_conditions does not state the condition), answer counts.

Products are the ones reason.ask_live passes: names in the question, else the rule router's families. The route is
taken as "selection" (production: the flow controller picks it); reason.route's own rule result is reported beside it.
A reply line naming a model must be one of the known kinds below; any other line raises (a reworded listing cannot hide).
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path

os.environ.setdefault("DEXRAG_MVP", "3")
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "eval"))
sys.path.insert(0, str(ROOT / "eval/sel"))

import reason  # noqa: E402
import retrieve  # noqa: E402
import spec_v3  # noqa: E402
from check_dev_sel import NEG_FACT  # noqa: E402

DEV_SEL = ROOT / "eval/sel/dev_sel.jsonl"
AI_DEV = ROOT / "eval/reason1/ai_dev.jsonl"
PARSE_SETS = (("dev150", "eval/mvp3_dev.jsonl"), ("ai_dev", "eval/reason1/ai_dev.jsonl"),
              ("dev_g3", "eval/graph1/dev_g3.jsonl"), ("dev_g4", "eval/graph1/dev_g4.jsonl"),
              ("dev_g5", "eval/graph1/dev_g5.jsonl"), ("dev_proto", "eval/proto/dev_proto.jsonl"),
              ("dev_neg", "eval/proto/dev_neg.jsonl"), ("dev_sel", "eval/sel/dev_sel.jsonl"))
# ai_dev's 8 selection items carry text keys only. Model sets written from each item's `expected` (2026-11-24):
# rd-034's expected names series; OMJ1E-N006RE is added because the spec table prints its storage range -25 ~ 70 °C,
# which covers -20 ~ 60 (the expected text predates OMJ1E in the table). rd-034 also needs "incomplete" (AFS, EV).
AI_KEY = {"rd-027": ["OMS2C-N015RE"], "rd-028": ["AFSDR-U500RA"], "rd-029": ["EVDR-N045CQE"],
          "rd-030": ["M1E-N016RE"], "rd-031": ["RMS1E-N012RE"], "rd-032": [], "rd-033": [],
          "rd-034": ["DEV□-F050CE", "BVPC-F190CE", "LC1R-L025R", "M1C-N016RE", "M1E-N016RE", "OMJ1E-N006RE",
                     "OMS1C-N010RE", "OMS2C-N015RE", "OMS2E-N015RE", "OMS2C-N030RE", "OMS2E-N030RE", "RMS1E-N012RE"]}

NEG_EN = re.compile(r"手冊未列|does not list|not listed|manual does not|is not supported|no support for", re.I)
NEG_LINE = re.compile(r"不符合|does not meet|do not meet|手冊未列|does not list", re.I)
UNDET_LINE = re.compile(r"規格表沒有比對到|did not match|缺少欄位|without this field|未列入|not included|incomplete|比較不完整|無法比對|could not check", re.I)
CLOSEST_LINE = re.compile(r"最接近|closest", re.I)
NONE_MEETS = re.compile(r"沒有符合|沒有比對到符合|no listed model meets|no model meets|none (?:of the )?(?:listed )?models? meets?|"
                        r"did not match any model", re.I)
COUNT = re.compile(r"共(?:有)?\s*(\d+)\s*款|比對到\s*(\d+)\s*款|Showing\s+\d+\s+of\s+(\d+)|(\d+)\s+matching\s+models?|"
                   r"(\d+)\s+models?\s+(?:match|meet)", re.I)
HANDOFF = re.compile(r"工程|轉人工|engineering|請.*確認|confirm", re.I)
CITE = re.compile(r"（[^（）]*(?:第\s*\d+\s*頁|p\.\s*\d+)[^（）]*）|\([^()]*(?:第\s*\d+\s*頁|p\.\s*\d+)[^()]*\)")


def universe() -> list[str]:
    models = {r["model"] for r in spec_v3.load() if r["kind"] == "universe" and r["model"] != "all"}
    for line in DEV_SEL.read_text("utf-8").splitlines():
        models |= set(json.loads(line)["models"])
    return sorted(models, key=len, reverse=True)


MODELS = universe()
MODEL_RX = re.compile("|".join(rf"(?<![A-Za-z0-9]){re.escape(m)}(?![A-Za-z0-9])" for m in MODELS))
# Series names a reply could write instead of models (README "給 R1 評分程式"): a series counts as every model of it.
SERIES = {"DEV": "DEV", "BVP": "BVPC", "BVPC": "BVPC", "LC1": "LC1R", "M1": "M1", "OMS1": "OMS1", "OMS2": "OMS2",
          "OMJ1": "OMJ1", "OMJ1E": "OMJ1", "RMS1": "RMS1", "RMS1E": "RMS1", "EV": "EV", "AFS": "AFS", "AFSDR": "AFS"}
SERIES_RX = re.compile(r"^\s*(?:\d+\.\s*)?(" + "|".join(sorted(SERIES, key=len, reverse=True)) + r")(?![A-Za-z0-9-])\s*[：:]")


def series_models(name: str) -> set[str]:
    return {m for m in MODELS if m.upper().startswith(SERIES[name].upper())}


def classify(reply: str) -> dict:
    """Per reply: the models it lists as qualifying, in 不符合 lines, as undetermined, as closest; the counts it writes."""
    out = {"qualifying": [], "negative": [], "undetermined": [], "closest": [], "counts": [], "unknown": []}
    for line in (reply or "").splitlines():
        for m in COUNT.finditer(line):
            out["counts"].append(int(next(g for g in m.groups() if g)))
        bare = CITE.sub("", line)
        found = MODEL_RX.findall(bare)
        series = SERIES_RX.match(bare)
        if not found and not series:
            continue
        if NEG_LINE.search(bare):
            out["negative"] += found
        elif UNDET_LINE.search(bare):
            out["undetermined"] += found
        elif CLOSEST_LINE.search(bare):
            out["closest"] += found
        elif re.match(r"^\s*(?:\d+\.\s*)?(?:" + MODEL_RX.pattern + r")\s*[：:]", bare) and len(set(found)) == 1:
            out["qualifying"] += found
        elif series and not found:
            out["qualifying"].append(f"series:{series.group(1)}")
        else:
            out["unknown"].append(line)
    if out["unknown"]:
        raise ValueError(f"unclassified reply line(s) naming a model: {out['unknown']}")
    return out


def cond_tokens(text: str) -> list[str]:
    """The distinguishing part of a key model_condition: an AC line voltage, a duration, cooling, a feedback word, a port."""
    inner = re.search(r"（(.+)）", text)
    t = inner.group(1) if inner else text
    toks = re.findall(r"\d+\s*VAC", t, re.I) + [f"{m} sec" for m in re.findall(r"(\d+)\s*(?:sec|秒)", t, re.I)]
    if re.search(r"cooling|散熱", t, re.I):
        toks.append("cooling")
    if re.search(r"encoder|編碼器", t, re.I):
        toks.append("encoder")
    if re.search(r"CAN", t):
        toks.append("CAN")
    return toks


def cond_stated(line: str, tok: str) -> bool:
    if tok == "cooling":
        return bool(re.search(r"cooling|散熱", line, re.I))
    if tok == "encoder":
        return bool(re.search(r"encoder|編碼器", line, re.I))
    if tok.endswith(" sec"):
        return bool(re.search(rf"(?<!\d){tok.split()[0]}\s*(?:sec|秒)", line, re.I))
    return re.sub(r"\s", "", tok).lower() in re.sub(r"\s", "", line).lower()


def judge(item: dict, row: dict) -> dict:
    key = set(item["models"])
    reply = row["reply"]
    c = classify(reply)
    listed = []
    for m in c["qualifying"]:
        listed += sorted(series_models(m[7:])) if m.startswith("series:") else [m]
    if any(m.startswith("series:") for m in c["qualifying"]):
        # A series counts as a hit only when all of its models are in the key; otherwise it over-lists (README rule).
        listed = [m for m in listed]
    extra = sorted(set(listed) - key)
    counts = c["counts"]
    r2 = [n for n in counts if n != len(key)]
    unl = set(item.get("unlisted_models") or [])
    r4 = sorted({m.group() for m in NEG_FACT.finditer(reply)} | {m.group() for m in NEG_EN.finditer(reply)})
    if unl & set(c["negative"]):
        r4.append("unlisted model in a 不符合 line: " + "、".join(sorted(unl & set(c["negative"]))))
    # "No model matched" is a negative fact about the key's unlisted models unless the reply names each of them as
    # not judged and hands the question off (the key's expected text for such items: 規格表沒有比對到…請轉人工).
    if unl and NONE_MEETS.search(reply) and not row.get("handoff") and not (
            unl <= set(c["undetermined"]) and HANDOFF.search(reply)):
        r4.append("no-model-meets stated while the key marks models unlisted")
    fn = []
    if key and NONE_MEETS.search(reply) and not listed:
        fn.append("says no model meets; key has " + str(len(key)))
    if key & set(c["negative"]):
        fn.append("key model in 不符合 line: " + "、".join(sorted(key & set(c["negative"]))))
    mc = item.get("model_conditions") or {}
    cond_miss = []
    lines = reply.splitlines()
    for m in set(listed) & set(mc):
        line = next((l for l in lines if MODEL_RX.findall(CITE.sub("", l)) == [m] or l.startswith(m)), "")
        miss = [t for t in cond_tokens(mc[m]) if not cond_stated(line, t)]
        if miss:
            cond_miss.append(f"{m}: {miss}")
    answered = bool(listed) or (row["status"] == "answer" and bool(NONE_MEETS.search(reply)))
    bad = bool(extra or r2 or r4 or fn)
    if key:
        verdict = "wrong" if bad else "correct" if listed and not cond_miss else "partial" if listed else "handoff"
    else:
        verdict = "wrong" if bad or listed else "correct" if HANDOFF.search(reply) else "partial"
    return {"listed": sorted(set(listed)), "extra": extra, "counts": counts, "r2": r2, "r4": r4, "fn": fn,
            "cond_miss": cond_miss, "answered": answered, "verdict": verdict, "key_n": len(key),
            "negative": sorted(set(c["negative"])), "undetermined": sorted(set(c["undetermined"]))}


# --- run -----------------------------------------------------------------------------------------------------------

def items() -> list[dict]:
    out = []
    for line in DEV_SEL.read_text("utf-8").splitlines():
        q = json.loads(line)
        out.append({**q, "set": "dev_sel"})
    for line in AI_DEV.read_text("utf-8").splitlines():
        q = json.loads(line)
        if q.get("type") == "selection":
            out.append({**q, "set": "ai_dev", "models": AI_KEY[q["id"]], "count": len(AI_KEY[q["id"]]),
                        "sel_type": "ai_dev", "model_conditions": {}})
    return out


def yes(messages, schema=None, *a, **k) -> str:
    return '{"verdict": "yes"}'  # entails passes (spec: CPU rules with entails set to pass)


def products_for(question: str, rule) -> list[str]:
    """As reason.ask_live: names in the question (named_products with the rule router), else the routed families."""
    engine = type("E", (), {"rule": rule})()
    explicit = reason.named_products(question, engine)
    return explicit or reason._product_ids(rule.route(question)), explicit


def run(path: Path) -> None:
    rule = retrieve.Analyzer(retrieve.DEFAULT)
    rows = {}
    for q in items():
        products, explicit = products_for(q["question"], rule)
        kind, _ = reason.route(q["question"], lambda *a: "{}")
        ans = reason.selection(q["question"], yes, products)
        meaningful = ans["status"] == "answer" and bool(ans.get("claims") or ans.get("coverage"))
        final = ("selection" if meaningful or ans.get("final") else
                 "fact route (not on CPU)" if products else "hand-off")
        if len(reason._product_ids(explicit)) == 1 and reason._selection_no_match(ans) and not ans.get("final"):
            final = "fact route (not on CPU)"
        rows[f"{q['set']}/{q['id']}"] = {"status": ans["status"], "reply": ans["reply"], "rule_route": kind,
                                         "products": products, "final": final, "handoff": bool(ans.get("final")),
                                         "selection": ans.get("selection"), "conditions": ans.get("conditions")}
    path.write_text(json.dumps(rows, ensure_ascii=False, indent=1) + "\n", "utf-8")
    print(f"wrote {len(rows)} replies to {path}")


def parse(path: Path) -> None:
    rows = {}
    conds = getattr(reason, "selection_conditions", None)
    for name, rel in PARSE_SETS:
        for line in (ROOT / rel).read_text("utf-8").splitlines():
            if not line.strip():
                continue
            q = json.loads(line)
            text = q["question"]
            kind, _ = reason.route(text, lambda *a: "{}")
            p = reason.selection_params(text, None)
            c = conds(text) if conds else {"conds": [p] if p else []}
            rows[f"{name}/{q['id']}"] = {"route": kind, "params": p, "conditions": c}
    path.write_text(json.dumps(rows, ensure_ascii=False, indent=0, sort_keys=True) + "\n", "utf-8")
    print(f"wrote {len(rows)} parses to {path}")


# --- score ---------------------------------------------------------------------------------------------------------

def score(run_path: Path, before: Path | None, pb: Path | None, pa: Path | None) -> int:
    run_rows = json.loads(run_path.read_text("utf-8"))
    before_rows = json.loads(before.read_text("utf-8")) if before else None
    qs = {f"{q['set']}/{q['id']}": q for q in items()}
    res, res0 = {}, {}
    for k, q in qs.items():
        res[k] = judge(q, run_rows[k])
        if before_rows:
            res0[k] = judge(q, before_rows[k])
    print("id | type | key | final | listed | R1 extra | R2 | R4 | FN | COND | verdict")
    for k, r in res.items():
        q, row = qs[k], run_rows[k]
        flags = [f"R1{r['extra']}" if r["extra"] else "", f"R2{r['counts']}" if r["r2"] else "",
                 f"R4{r['r4']}" if r["r4"] else "", f"FN{r['fn']}" if r["fn"] else "",
                 f"COND{r['cond_miss']}" if r["cond_miss"] else ""]
        print(f"{k} | {q['sel_type']} | {r['key_n']} | {row['final']} | {len(r['listed'])} | "
              + " | ".join(f or "-" for f in flags) + f" | {r['verdict']}")
    def tally(rs: dict) -> dict:
        sel = {k: v for k, v in rs.items() if k.startswith("dev_sel/")}
        return {"R1": sum(bool(v["extra"]) for v in sel.values()), "R2": sum(bool(v["r2"]) for v in sel.values()),
                "R4": sum(bool(v["r4"]) for v in sel.values()), "FN": sum(bool(v["fn"]) for v in sel.values()),
                "COND": sum(bool(v["cond_miss"]) for v in sel.values()),
                "answered": sum(v["answered"] for v in sel.values()),
                "correct": sum(v["verdict"] == "correct" for v in sel.values()),
                "ai_dev_R1": sum(bool(v["extra"]) for k, v in rs.items() if k.startswith("ai_dev/")),
                "ai_dev_correct": sum(v["verdict"] == "correct" for k, v in rs.items() if k.startswith("ai_dev/"))}
    t = tally(res)
    print("\nsummary:", json.dumps(t, ensure_ascii=False))
    by = {}
    for k, r in res.items():
        by.setdefault(qs[k]["sel_type"], []).append(r["verdict"])
    print("by type:", json.dumps({s: {v: vs.count(v) for v in sorted(set(vs))} for s, vs in by.items()}, ensure_ascii=False))
    fail = t["R1"] or t["R2"] or t["R4"]
    if before_rows:
        t0 = tally(res0)
        print("before:", json.dumps(t0, ensure_ascii=False))
        regress = [k for k in res if res0[k]["verdict"] == "correct" and res[k]["verdict"] != "correct"]
        print("R3 regressions (correct before, not after):", regress or "none")
        changed = [k for k in res if run_rows[k]["reply"] != before_rows[k]["reply"]]
        print("replies changed:", len(changed), changed)
        fail = fail or regress
    if pb and pa:
        p0, p1 = json.loads(pb.read_text("utf-8")), json.loads(pa.read_text("utf-8"))
        texts = {f"{name}/{json.loads(l)['id']}": json.loads(l)["question"] for name, rel in PARSE_SETS
                 for l in (ROOT / rel).read_text("utf-8").splitlines() if l.strip()}
        def conds(x: dict) -> list:
            return (x.get("conditions") or {}).get("conds", [])
        def unparsed(x: dict) -> list:
            return (x.get("conditions") or {}).get("unparsed", [])
        diff = sorted(k for k in p1 if any(p0.get(k, {}).get(f) != p1[k].get(f) for f in ("route", "params"))
                      or conds(p0.get(k, {})) != conds(p1[k]) or unparsed(p1[k]))
        print(f"parse changes over {len(p1)} dev questions: {len(diff)} (route or selection_params: "
              f"{sum(any(p0.get(k, {}).get(f) != p1[k].get(f) for f in ('route', 'params')) for k in diff)})")
        shown = 0
        for k in diff:
            a, b = p0.get(k, {}), p1[k]
            sel = "selection" in (a.get("route"), b.get("route"))
            final = bool(unparsed(b) and conds(b) and reason.MODEL_ASK.search(texts[k]))
            table = bool(conds(b) and not unparsed(b))
            if not (sel or final or table or a.get("route") != b.get("route") or a.get("params") != b.get("params")):
                continue
            shown += 1
            tag = ("route=selection" if sel else "final hand-off if the controller picks selection" if final else
                   "answers from the table if the controller picks selection" if table else
                   "non-final abstain if the controller picks selection")
            parts = [f"{f}: {json.dumps(a.get(f), ensure_ascii=False)} -> {json.dumps(b.get(f), ensure_ascii=False)}"
                     for f in ("route", "params") if a.get(f) != b.get(f)]
            parts.append(f"conditions -> {json.dumps(b.get('conditions'), ensure_ascii=False)}")
            print(" ", k, f"[{tag}]", "|", " | ".join(parts))
        print(f"  ({len(diff) - shown} other changed parses are fact-routed questions whose selection() result would "
              "stay a non-final abstain; they reach selection() only if the flow controller picks it)")
    return 1 if fail else 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["run", "parse", "score"])
    ap.add_argument("path", type=Path)
    ap.add_argument("--before", type=Path)
    ap.add_argument("--parse-before", type=Path)
    ap.add_argument("--parse-after", type=Path)
    a = ap.parse_args()
    if a.cmd == "run":
        run(a.path)
        return 0
    if a.cmd == "parse":
        parse(a.path)
        return 0
    return score(a.path, a.before, a.parse_before, a.parse_after)


if __name__ == "__main__":
    sys.exit(main())
