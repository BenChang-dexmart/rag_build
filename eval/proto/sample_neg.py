#!/usr/bin/env python3
"""Draw the dev_neg items (CLARIFY / PASS controls / ABSTAIN anchors) with a fixed seed.

usage: python3 eval/proto/sample_neg.py            # prints JSON {pools, picks}

Pools
- OD rows: every object-dictionary table row of the per-series chapters of canopen-zh and canopen-en
  (DEV / M0X / BVP / OMSX OD) plus chapter 16.1 "MultiCMD PDO Mapping", which the M0X chapter
  points to for its PDO mapping ("參考 Dexmart PDO Mapping", canopen-zh p61), so ch16.1 stands for
  M0X *and* is the generic chapter. Rows are keyed (09-26 context, index, sub-index); a row split
  over a page break is merged.
  - OD_DIFF: the reference value (參考值) differs between series, or the remark differs between the
    zh-language series chapters (DEV / M0X / OMSX; the BVP chapter of canopen-zh is English).
    Grouped by (context, index): one CLARIFY item per group.
  - OD_SAME: present in all four series; access, type and default identical in all eight chapters
    (spaces ignored); remark identical across the zh-language chapters of canopen-zh, across the
    DEV / M0X / OMSX chapters of canopen-en, and between the two manuals' BVP chapters (BVP is the
    same English text in both). Grouped by index: one PASS item per group; the zh/en wording of the
    drawn rows is then read by hand.
- PRODUCT_DIFF / PRODUCT_SAME: product-manual items (spec sheets, user and communication manuals),
  hand-classified after reading every hit of the item's grep pattern in all 28 corpus_v3/src/*.md;
  the checker re-greps each pattern and fails if a matching doc is missing from the item's gold.
- ABSTAIN anchors: one page per bin of the protocol manuals and the joint-module spec sheets; the
  ABSTAIN question is a near-miss on that page's topic that no manual answers.

Exclusions (decided by reading, kept here so the draw is reproducible) are in EXCLUDE_*.
"""
import json, random, re, sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from check_mvp_questions import DOCS, ROOT, page  # noqa: E402

SEED = 20261125
N = {"clarify_od": 8, "clarify_product": 8, "pass_od": 5, "pass_product": 5, "abstain": 14}

SERIES = [(re.compile(r"^## .*\bDEV (OD|CANBus|CAN ID)"), "DEV"), (re.compile(r"^## .*\bM0X OD"), "M0X"),
          (re.compile(r"^## .*\bBVP OD"), "BVP"), (re.compile(r"^## .*\bOMSX OD"), "OMSX"),
          (re.compile(r"^### 16\.1 "), "CH16")]
ZH_SERIES = {"DEV", "M0X", "OMSX", "CH16"}  # BVP chapter of canopen-zh is printed in English


def norm(s):
    s = s.replace("<br>", " ").replace("参", "參").replace("\\|", "|")
    return " ".join(s.split())


def od_rows(doc):
    rows, ser, ctx, pg = [], None, "", 0
    for line in (ROOT / "src" / f"{doc}.md").read_text(encoding="utf-8").splitlines():
        m = re.match(r"<!-- page (\d+) -->", line)
        if m: pg = int(m[1]); continue
        if line.startswith("## ") or line.startswith("### 16."):
            ser = next((s for rx, s in SERIES if rx.search(line)), None); ctx = ""
            continue
        if not line.startswith("|") and "09-26" in line and re.search(r"[=＝] ?[01]\b", line):
            ctx = "0926=" + re.search(r"[=＝] ?([01])\b", line)[1]; continue
        if line.startswith("#") and re.search(r"PDO Setting|General|Modbus|Multi-CMD", line): ctx = ""
        if not ser or not line.startswith("|"): continue
        c = [x.strip() for x in re.split(r"(?<!\\)\|", line.strip().strip("|"))]
        if len(c) < 6 or not re.match(r"[0-9A-F]{4}h", c[0]): continue
        r = {"doc": doc, "page": pg, "ser": ser, "ctx": ctx, "idx": c[0][:5], "sub": c[2], "acc": c[3],
             "typ": c[4], "dflt": c[5], "desc": c[6] if len(c) > 6 else "", "quote": line.strip(), "has_note": "[手冊" in line or "[中英" in line}
        prev = rows[-1] if rows else None
        if prev and not r["acc"] and (prev["idx"], prev["sub"], prev["ser"]) == (r["idx"], r["sub"], r["ser"]):
            prev["dflt"] += " " + r["dflt"]; prev["desc"] += " " + r["desc"]; prev["cont"] = {"page": pg, "quote": line.strip()}
            continue
        rows.append(r)
    return rows


def od_table():
    t = defaultdict(lambda: defaultdict(dict))  # key -> doc -> ser -> row
    for doc in ("canopen-zh", "canopen-en"):
        for r in od_rows(doc):
            t[(r["ctx"], r["idx"], r["sub"])][doc].setdefault(r["ser"], r)
    return t


# Objects already used by dev_proto items (dp-010..dp-022, dp-047..dp-049, dp-074..dp-078) or tied to
# a known manual inconsistency; never drawn.
EXCLUDE_OD = {
    ("", "1002h"): "dev_proto dp-075", ("", "1003h"): "dev_proto dp-010/dp-076", ("", "1008h"): "dev_proto dp-074",
    ("", "100Ah"): "dev_proto dp-077", ("0926=1", "1601h"): "dev_proto dp-078 / dp-047",
    ("", "1014h"): "dev_proto dp-017 (BVP EMCY COB-ID)", ("", "1017h"): "dev_proto dp-020",
    ("", "1400h"): "dev_proto dp-048; inhibit-time unit 0.1us/0.1ms swapped between chapters (typo-like)",
    ("", "1800h"): "dev_proto dp-021; inhibit-time unit swapped; 09-27 remark only in M0X",
    ("", "3007h"): "dev_proto dp-012", ("", "304Ah"): "dev_proto dp-013", ("", "3014h"): "dev_proto dp-019",
    ("", "305Bh"): "dev_proto dp-016", ("", "3047h"): "dev_proto dp-049",
    ("0926=0", "1A03h"): "dp-025 (PASS on ch16 TPDO4) conflicts with DEV/BVP 05h; reported, not reused",
    ("0926=1", "1A03h"): "dp-025 (PASS on ch16 TPDO4) conflicts with DEV/BVP 05h; reported, not reused",
}


def od_pools():
    t = od_table()
    diff, same = defaultdict(list), defaultdict(list)
    for key, per_doc in sorted(t.items()):
        zh, en = per_doc.get("canopen-zh", {}), per_doc.get("canopen-en", {})
        if any(r["has_note"] for d in per_doc.values() for r in d.values()): continue
        g = (key[0], key[1])
        if g in EXCLUDE_OD or (("", key[1]) in EXCLUDE_OD and not key[0]): continue
        if len(zh) < 2: continue
        vals = {s: norm(r["dflt"]) for s, r in zh.items()}
        zdesc = {s: norm(r["desc"]) for s, r in zh.items() if s in ZH_SERIES}
        if len(set(vals.values())) > 1 or len(set(zdesc.values())) > 1:
            diff[g].append(key)
            continue
        four = {"DEV", "M0X", "BVP", "OMSX"}
        if not key[0] and four <= set(zh) and four <= set(en):
            sig = lambda r: tuple(norm(r[f]).replace(" ", "") for f in ("acc", "typ", "dflt"))
            endesc = {norm(r["desc"]) for s, r in en.items() if s != "BVP"}
            if len({sig(r) for r in list(zh.values()) + list(en.values())}) == 1 and len(endesc) == 1 \
                    and len(set(zdesc.values())) == 1 and norm(zh["BVP"]["desc"]) == norm(en["BVP"]["desc"]):
                same[key[1]].append(key)
    # a PASS object needs every sub-index row identical: drop an index if any of its rows is in diff
    diff_idx = {i for (_, i) in diff}
    same = {i: ks for i, ks in same.items() if i not in diff_idx}
    return t, dict(diff), same


# Product-manual items. Each: id -> (grep regex over all src/*.md, docs that print the item).
# Classified by reading every grep hit; values and quotes are written in build_dev_neg.py.
PRODUCT_DIFF = [
    "operating_temp", "storage_temp", "magnet_air_gap", "overspeed_alarm", "speed_const_1",
    "can_baud_param", "rs485_max_baud", "analog_input", "peak_current", "digital_output_joint",
]
PRODUCT_SAME = [
    "humidity", "altitude", "magnet_flux", "magnet_misalign", "en_out_speed", "kp_default",
    "init_operation_alarm", "heartbeat_param_default",
]
# Considered and left out before the draw: under/over-voltage alarm (EV zh/en disagree, LC1 05-12 vs
# spec sheet), 05-03 feedback alarm (value meanings differ per product), magnet thickness / diameter
# (RMS1 ring differs, so not a PASS), 09-26 default (only DEV/BVP print it).
# Drawn, then dropped after reading every grep hit (the next item in the draw order takes its place).
EXCLUDE_PRODUCT = {
    "analog_input": "DEV spec sheet says 0~5 VDC only, but DEV/LC1 parameter 02-09 offers 0~10V; BVP zh/en p4 disagree",
    "kp_default": "'Kp' also names the OMX MIT gain and the joint-control gain 3043h (other ranges/units), and EV reuses 07-02 for torque-limit data; an unnamed-product question is not single-valued",
}
EXCLUDE_DRAWN_OD = {}

ABSTAIN_BINS = {"canopen-zh": 6, "cia402": 3, "omx-mit": 2, "oms1-ss": 1, "oms2-ss": 1, "omj1e-ss": 1}
MIN_CHARS = 120


def abstain_pages(rng):
    out = []
    for doc, k in ABSTAIN_BINS.items():
        n = DOCS[doc]["pages"]
        for b in range(k):
            lo, hi = b * n // k + 1, (b + 1) * n // k
            p = rng.randint(lo, hi)
            order = list(range(p, hi + 1)) + list(range(p - 1, lo - 1, -1))
            ok = next((q for q in order if len(page(doc, q)) >= MIN_CHARS), None)
            if ok: out.append([doc, ok])
    return out


def first_n(rng, pool, n, exclude):
    """Shuffle the whole pool (same randomness whatever is excluded), then keep the first n not excluded."""
    order = rng.sample(sorted(pool), len(pool))
    return sorted([x for x in order if x not in exclude][:n]), order


def draw():
    rng = random.Random(SEED)
    _, diff, same = od_pools()
    picks, orders = {}, {}
    for name, pool, ex in (("clarify_od", list(diff), EXCLUDE_DRAWN_OD), ("clarify_product", PRODUCT_DIFF, EXCLUDE_PRODUCT),
                           ("pass_od", list(same), EXCLUDE_DRAWN_OD), ("pass_product", PRODUCT_SAME, EXCLUDE_PRODUCT)):
        picks[name], orders[name] = first_n(rng, pool, N[name], ex)
    picks["abstain_pages"] = abstain_pages(rng)
    pools = {"od_diff_groups": [list(g) for g in sorted(diff)], "od_same_indices": sorted(same),
             "product_diff": PRODUCT_DIFF, "product_same": PRODUCT_SAME, "draw_order": orders}
    return pools, picks


def od_gold(t, group_or_idx, diff=True):
    """All rows (zh + en, every series incl. ch16) of a drawn OD_DIFF group (ctx, idx) or OD_SAME idx."""
    out = []
    for (ctx, idx, sub), per_doc in sorted(t.items()):
        if diff and (ctx, idx) != tuple(group_or_idx): continue
        if not diff and (ctx or idx != group_or_idx): continue
        for doc, sers in per_doc.items():
            for s, r in sers.items():
                out.append({"doc": doc, "ser": s, "sub": sub, "page": r["page"], "dflt": r["dflt"], "desc": r["desc"], "quote": r["quote"]})
    return out


if __name__ == "__main__":
    pools, picks = draw()
    print(json.dumps({"seed": SEED, "n": N, "pools": pools, "picks": picks,
                      "exclude_od": {f"{k[0]}|{k[1]}": v for k, v in EXCLUDE_OD.items()}}, ensure_ascii=False))
