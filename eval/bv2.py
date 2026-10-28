#!/usr/bin/env python3
"""BV2 work tool (MILESTONES BV2): the deterministic steps around the writer / verifier / adjudicator agents.

Work files live outside the repository in WORK (holdout drafts are sealed, BV2 item 9). Holdout output from
every command is ids and counts only.

  python3 eval/bv2.py plan              batches, per-batch source text, corpus text for verifiers
  python3 eval/bv2.py check B           validate draft B, fill chunk ids; prints ids with problems
  python3 eval/bv2.py strip B           question-only file for the blind verifier
  python3 eval/bv2.py compare B         writer vs verifier sections: agreed ids, disputes file
  python3 eval/bv2.py apply B           apply adjudicator decisions; prints ids to re-verify
  python3 eval/bv2.py overlap           BV2 item 6 over all drafts; writes overlap.json
  python3 eval/bv2.py merge             final v2 files with final ids; validate
  python3 eval/bv2.py sample            seeded operator sample (BV2 item 10)

Benchmark-5: `--stage bv5` (work dir bv5/) writes the English dev slice (plan dev, merge dev) and then holdout_v4
(plan holdout, merge holdout); `overlap` / `drop_overlap` take the set, `brief B` prints the batch's phrasing rule.

Benchmark-6: `--stage bv6` (work dir bv6/) writes holdout_v5 (plan holdout, merge holdout): batches by `ref` (short / none /
compare / alias / probe, MILESTONES Filter-2 item 5), a per-batch section slot budget that keeps every PJI section at most
BV6_PJI_CAP short / none / compare questions (alias is general half), the extra `check` rules and merge's count table v5_expect.json.

Benchmark-7: `--stage bv7` (work dir bv7/) writes holdout_v6 (ids ho7-, MILESTONES LLM-1 item 7) with the bv6 code and the BV7
quotas; every question's same-fact reference is v2 dev + en dev + dev_v5 (PJI questions included; plan, overlap and merge
refuse while eval/dev_v5.jsonl is missing); ref:compare names at least one product by its number only; count table v6_expect.json.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import random
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import retrieve  # noqa: E402
import tokenizer  # noqa: E402
from retrieve import benchmark  # noqa: E402

WORK = Path("/home/ben/dexmart-rag-sealed/bv2")
ROOT = benchmark.ROOT
ISSUES = ROOT / "docs" / "pdf-issues-for-engineering.md"
SEED = 0
PRODUCTS = ("pji57", "pji78", "pji106", "mit")
PJI = ("pji57", "pji78", "pji106")
# errata entries already used by v1 questions: bv0-045 (B1), bv0-046 (A1), bv0-047 (A2)
ERRATA_USED = {"A1", "A2", "B1"}
ERRATA = [f"A{i}" for i in range(3, 10)] + [f"B{i}" for i in range(2, 13)]  # 18 unused entries

# answerable single-document quotas per batch (BV2 items 3-4); set -> doc kind -> quotas
PRODUCT_Q = {"dev": {"exact_spec": 3, "alias": 2, "natural_language_paraphrase": 2, "technical_identifier": 2,
                     "protocol_howto": 1},
             "holdout": {"exact_spec": 6, "alias": 4, "natural_language_paraphrase": 4, "technical_identifier": 4,
                         "protocol_howto": 2}}
MIT_Q = {"dev": {"technical_identifier": 4, "protocol_howto": 3, "natural_language_paraphrase": 2, "alias": 1},
         "holdout": {"technical_identifier": 8, "protocol_howto": 6, "natural_language_paraphrase": 4, "alias": 2}}
CANOPEN_Q = {"technical_identifier": 8, "protocol_howto": 5, "natural_language_paraphrase": 4}  # 17 per batch
CANOPEN_BATCHES = {"dev": 4, "holdout": 8}
CROSS = {"dev": [12], "holdout": [12, 12]}
NONANS = {"dev": [{"ambiguous": 10, "unsupported": 8, "escalation": 8}],
          "holdout": [{"ambiguous": 10, "unsupported": 8, "escalation": 8}] * 2}
ERRATA_N = {"dev": 4, "holdout": 8}
ROLES = ("customer new to the product", "system integrator writing CAN code", "distributor or sales contact",
         "maintenance technician")
PREFIX = {"dev": "bv2", "holdout": "ho3"}
STAGE = "bv2"
# Benchmark-4 (bv4 mode): a fresh sealed holdout only, written against v2 dev
BV4_PRODUCT_Q = {"exact_spec": 3, "alias": 2, "natural_language_paraphrase": 2, "technical_identifier": 2,
                 "protocol_howto": 1}
BV4_MIT_Q = {"technical_identifier": 5, "protocol_howto": 4, "natural_language_paraphrase": 3, "alias": 2,
             "exact_spec": 1}
BV4_CANOPEN_BATCHES, BV4_CROSS = 3, 15
BV4_NONANS = [{"ambiguous": 10, "unsupported": 15}] * 3  # Benchmark-4 triage 3-4: no escalation, 30 / 45
BV4_SPARE = {"ambiguous": 8, "unsupported": 12}  # triage 5: one top-up batch, run only on a Gate-category shortfall
BV4_ANGLES = ("mechanical and thermal limits", "electrical, communication and software setup",
              "commercial, certification and operation")  # triage 9: generic angle per non-answerable batch
# Benchmark-5 (bv5 mode): an English dev slice (en-) and a fresh sealed holdout (ho5-), answerable only (item 1)
BV5_DEV_N = 80
BV5_DEV_DOCS = {"canopen": 7, "pji57": 2, "pji78": 2, "pji106": 2, "mit": 2}  # weights, about the v2 dev document shares
BV5_HOLDOUT_DOCS = {"canopen": 120, "mit": 24, "pji57": 24, "pji78": 24, "pji106": 24}  # about 50 % / 10 % each
BV5_CROSS = 24  # about 10 %
BV5_MIX = {"canopen": CANOPEN_Q, "mit": BV4_MIT_Q, "product": BV4_PRODUCT_Q}  # category weights inside a document
BV5_EN_SHARE = 0.35
BV5_MAX_BATCH = 17  # as a CANopen batch of Benchmark-4
BV5_DOC_FORM_SHARE = 0.10  # item 1: technical_identifier questions in another notation, share of the holdout
# Benchmark-6 (bv6 mode, Filter-2 item 5): holdout_v5, written for product identification (ids ho6-)
HOLDOUT_V5 = getattr(benchmark, "HOLDOUT_V5", ROOT / "eval" / "holdout_v5.jsonl")
BV6_REFS = ("short", "alias", "compare", "none", "probe")
BV6_SHORT, BV6_NONE, BV6_COMPARE = {"zh": 35, "en": 20}, {"zh": 15, "en": 10}, {"zh": 13, "en": 7}  # per language
BV6_ALIAS_PER_DOC = 8  # ref:alias questions per PJI document
BV6_CANOPEN, BV6_MIT, BV6_CROSS, BV6_UNSUPPORTED, BV6_PROBE = 45, 10, 6, 15, 12  # probes are carved out of CANopen + MIT
BV6_LANG = {"zh": 2, "en": 1}  # general half, zh : en about 2 : 1
BV6_PJI_CAP = 4  # operator 2026-10-27: at most 4 v5 questions per PJI section (short + none + compare; ref:alias is general half, no slot)
BV6_MIN_SECTION = 100  # characters; a shorter PJI section (title line, one cell) cannot hold a question and gets no slot
BV6_SHORT_MIX = {"exact_spec": 3, "natural_language_paraphrase": 3, "technical_identifier": 2, "protocol_howto": 2}
BV6_PROBE_MIX = {"technical_identifier": 5, "protocol_howto": 3, "natural_language_paraphrase": 2}
BV6_NUM = {"pji57": "57", "pji78": "78", "pji106": "106"}  # the bare numbers the Filter-2 detector reads
# Benchmark-7 (bv7 mode, LLM-1 item 7): holdout_v6 (ids ho7-), same process and code as bv6, these quotas (claude_2's split)
HOLDOUT_V6 = ROOT / "eval" / "holdout_v6.jsonl"
DEV_V5 = ROOT / "eval" / "dev_v5.jsonl"  # unchanged copy of the spent holdout_v5 (LLM-1 item 6); part of bv7's same-fact reference
BV7 = {"short": {"zh": 38, "en": 22}, "none": {"zh": 12, "en": 8}, "compare": {"zh": 13, "en": 7}, "alias_per_doc": 5,
       "canopen": 32, "mit": 7, "cross": 6, "unsupported": 40, "probe": 15}  # 60 / 20 / 20 / 15 alias / 15 probe / 40 / 30 ordinary
BV6 = {"short": BV6_SHORT, "none": BV6_NONE, "compare": BV6_COMPARE, "alias_per_doc": BV6_ALIAS_PER_DOC, "canopen": BV6_CANOPEN,
       "mit": BV6_MIT, "cross": BV6_CROSS, "unsupported": BV6_UNSUPPORTED, "probe": BV6_PROBE}
BV6_PHRASING = {"en": "Write every question in English, as an English-speaking customer or integrator would ask it: not a "
                      "translation of a Chinese question and no sentence copied from the document. Add notes token lang:en.",
                "zh": "Write as a real customer, Traditional Chinese first, some English mixed in, colloquial; never copy a "
                      "document sentence. Add notes token lang:zh."}
PHRASING = {"en": "Write every question in English, as an English-speaking customer or integrator would ask it: not a "
                  "translation of a Chinese question, no sentence copied from the document, and vary how model names are "
                  "written (PJI57, PJI-57, the 57 drive, the drive name). Add notes token lang:en.",
            "zh": "Write as a real customer, Traditional Chinese first, some English mixed in, colloquial; vary how model "
                  "names are written (PJI57, pji-57, 57 那顆, the drive name); never copy a document sentence. "
                  "Add notes token lang:zh."}


def configure(stage: str) -> None:
    """--stage bv4 / bv5 / bv6 / bv7: work dir, id prefix and reference set (MILESTONES Benchmark-4 item 3, Benchmark-5 item 4)."""
    global STAGE, WORK
    if stage not in ("bv2", "bv4", "bv5", "bv6", "bv7"):
        raise SystemExit(f"unknown stage {stage}")
    STAGE = stage
    if stage != "bv2":
        WORK = WORK.parent / stage
        PREFIX["holdout"] = {"bv4": "ho4", "bv5": "ho5", "bv6": "ho6", "bv7": "ho7"}[stage]
    if stage == "bv5":
        PREFIX["dev"] = "en"


def _sections(chunks):
    out = {}
    for c in chunks:
        key = (c["doc_id"], c["section_index"])
        s = out.setdefault(key, {"title": c.get("section_title") or "", "text": []})
        s["text"].append(c["text"])
    return out


def _dump_sections(path: Path, secs: dict, keys) -> None:
    path.write_text("".join(f"=== {d} s{i} | {secs[(d, i)]['title']} ===\n" + "\n".join(secs[(d, i)]["text"]) + "\n\n"
                            for d, i in keys), "utf-8")


def _v1():
    """Reference questions a new question must not repeat: v1 for BV2, v2 dev for Benchmark-4 and -5."""
    if STAGE in ("bv4", "bv5", "bv6", "bv7"):
        return benchmark.load_jsonl(benchmark.BENCH_V2)
    return benchmark.load_jsonl(benchmark.BENCH) + benchmark.load_jsonl(retrieve.HOLDOUT)


def plan_bv4() -> None:
    """Benchmark-4 item 1: holdout batches only; the CANopen pool excludes every section v2 dev uses as evidence."""
    chunks = retrieve.load_chunks()
    secs = _sections(chunks)
    for d in ("src", "draft", "blind", "verify", "dispute", "adjudicate", "samefact"):
        (WORK / d).mkdir(parents=True, exist_ok=True)
    if any((WORK / "draft").glob("*.jsonl")):
        raise SystemExit("drafts exist; plan would overwrite plan.json")
    _dump_sections(WORK / "corpus.txt", secs, sorted(secs))
    used = {(r["doc_id"], r["section_index"]) for q in _v1() for r in q["relevant"]}
    size = lambda k: sum(len(t) for t in secs[k]["text"])  # noqa: E731  (triage 6: same large/small mix per batch)
    fresh = sorted((k for k in secs if k[0] == "canopen" and k not in used), key=lambda k: (-size(k), k))
    batches = []

    def add(kind, keys, quotas, **extra):
        b = {"batch": f"ho4-H{len(batches) + 1:02d}", "set": "holdout", "kind": kind,
             "sections": [list(k) for k in keys], "quotas": quotas,
             "roles": [ROLES[(len(batches) + i) % 4] for i in range(2)], **extra}
        batches.append(b)
        _dump_sections(WORK / "src" / f"{b['batch']}.txt", secs, keys)

    for d in PRODUCTS:
        add("product", sorted(k for k in secs if k[0] == d), BV4_MIT_Q if d == "mit" else BV4_PRODUCT_Q, doc=d)
    for i in range(BV4_CANOPEN_BATCHES):
        add("canopen", sorted(fresh[i::BV4_CANOPEN_BATCHES]), CANOPEN_Q, doc="canopen")
    add("cross", sorted(k for k in secs if k[0] in PJI), {"cross_product_disambiguation": BV4_CROSS})
    for q, angle in zip(BV4_NONANS, BV4_ANGLES):
        add("nonanswerable", [], q, angle=angle)
    add("nonanswerable", [], BV4_SPARE, spare=True, angle="any topic not used by the other v3 drafts")
    (WORK / "plan.json").write_text(json.dumps(batches, ensure_ascii=False, indent=1) + "\n", "utf-8")
    print(f"{len(batches)} batches (1 spare); new questions planned "
          f"{sum(sum(b['quotas'].values()) for b in batches if not b.get('spare'))}; "
          f"fresh CANopen sections {len(fresh)}; work dir {WORK}")


def _shares(n: int, weights: dict) -> dict:
    """n split in proportion to integer weights, whole numbers, largest remainder, ties by key order."""
    tot = sum(weights.values())
    out = {k: n * w // tot for k, w in weights.items()}
    for k in sorted(weights, key=lambda k: (-(n * weights[k] % tot), k))[:n - sum(out.values())]:
        out[k] += 1
    return out


def _deal(quotas: dict, k: int) -> list[dict]:
    """quotas split into k nearly equal parts; the extra question of each category rotates between parts."""
    parts, off = [{} for _ in range(k)], 0
    for c, n in sorted(quotas.items()):
        for i in range(k):
            if m := n // k + ((i - off) % k < n % k):
                parts[i][c] = m
        off += n % k
    return parts


def _dev_groups() -> list[tuple]:
    """Benchmark-5 item 1, en dev: BV5_DEV_N questions, categories in the proportion of the v2 dev answerable (PASS)
    questions, split over the documents by BV5_DEV_DOCS; cross_product_disambiguation goes to the cross batch."""
    ref = [q for q in benchmark.load_jsonl(benchmark.BENCH_V2)
           if q["answerability"] == "answerable" and q["expected_gate"] == "PASS"]
    per_cat = _shares(BV5_DEV_N, {c: sum(q["category"] == c for q in ref) for c in sorted({q["category"] for q in ref})})
    groups = {d: {} for d in (*PRODUCTS, "canopen", "cross")}
    for c, n in per_cat.items():
        if c == "cross_product_disambiguation":
            groups["cross"][c] = n
            continue
        for d, m in _shares(n, BV5_DEV_DOCS).items():
            if m:
                groups[d][c] = m
    return [(d, q) for d, q in groups.items() if q]


def _holdout_groups() -> list[tuple]:
    """Benchmark-5 item 1, holdout_v4: documents from BV5_HOLDOUT_DOCS and BV5_CROSS, categories inside a document by the
    Benchmark-4 mix of its kind."""
    mix = lambda d: BV5_MIX.get(d, BV5_MIX["product"])  # noqa: E731
    return [(d, _shares(BV5_HOLDOUT_DOCS[d], mix(d))) for d in (*PJI, "mit", "canopen")] + \
        [("cross", {"cross_product_disambiguation": BV5_CROSS})]


def plan_bv5(which: str = "") -> None:
    """Benchmark-5: `plan dev` (en dev) first, `plan holdout` after `merge dev`. Both sets share plan.json; planning one set
    keeps the other's batches and refuses when its own set already has drafts."""
    if which not in ("dev", "holdout"):
        raise SystemExit("bv5 plan needs the set: `plan dev` (English dev slice, first) or `plan holdout` (after `merge dev`)")
    secs = _sections(retrieve.load_chunks())
    for d in ("src", "draft", "blind", "verify", "dispute", "adjudicate", "samefact"):
        (WORK / d).mkdir(parents=True, exist_ok=True)
    old = json.loads((WORK / "plan.json").read_text("utf-8")) if (WORK / "plan.json").exists() else []
    if any((WORK / "draft" / f"{b['batch']}.jsonl").exists() for b in old if b["set"] == which):
        raise SystemExit(f"drafts exist for the {which} set; plan would overwrite its batches")
    _dump_sections(WORK / "corpus.txt", secs, sorted(secs))
    used = {(r["doc_id"], r["section_index"]) for q in _v1() for r in q["relevant"]}
    size = lambda k: sum(len(t) for t in secs[k]["text"])  # noqa: E731
    if which == "dev":  # CANopen sections v2 dev already uses: the fresh pool of the holdout stays whole
        pool, groups, en = sorted(k for k in used if k[0] == "canopen"), _dev_groups(), None
    else:
        if not benchmark.BENCH_EN.exists():
            raise SystemExit("holdout plan needs the merged English dev file first (Benchmark-5 item 3: `merge dev`)")
        used |= {(r["doc_id"], r["section_index"]) for q in benchmark.load_jsonl(benchmark.BENCH_EN) for r in q["relevant"]}
        pool = sorted((k for k in secs if k[0] == "canopen" and k not in used), key=lambda k: (-size(k), k))
        groups = _holdout_groups()
        cells = {(g, c): n for g, (_, qs) in enumerate(groups) for c, n in qs.items()}
        en = _shares(round(BV5_EN_SHARE * sum(cells.values())), cells)  # English share over every (document, category) cell
    batches = []
    for g, (doc, quotas) in enumerate(groups):
        e = {c: en[(g, c)] for c in quotas if en and en[(g, c)]} if en else dict(quotas)
        for lang, qs in (("zh", {c: n - e.get(c, 0) for c, n in quotas.items() if n > e.get(c, 0)}), ("en", e)):
            if qs:
                batches += [{"doc": doc, "lang": lang, "quotas": q} for q in _deal(qs, -(-sum(qs.values()) // BV5_MAX_BATCH))]
    can = [b for b in batches if b["doc"] == "canopen"]
    for i, b in enumerate(can):  # triage 6 of Benchmark-4: the pool dealt by size, the same large / small mix per batch
        b["sections"] = sorted(pool[i::len(can)])
    keep = [b for b in old if b["set"] != which]
    for n, b in enumerate(batches, 1):
        kind = b["doc"] if b["doc"] in ("canopen", "cross") else "product"
        keys = b.pop("sections", None) or sorted(k for k in secs if k[0] in (PJI if kind == "cross" else (b["doc"],)))
        b.update({"batch": f"{PREFIX[which]}-{'D' if which == 'dev' else 'H'}{n:02d}", "set": which, "kind": kind,
                  "sections": [list(k) for k in keys], "phrasing": PHRASING[b["lang"]],
                  "doc_form": -(-b["quotas"].get("technical_identifier", 0) // 2),  # ask half of the identifier questions
                  "roles": [ROLES[(len(keep) + n - 1 + i) % 4] for i in range(2)]})
        _dump_sections(WORK / "src" / f"{b['batch']}.txt", secs, keys)
    (WORK / "plan.json").write_text(json.dumps(keep + batches, ensure_ascii=False, indent=1) + "\n", "utf-8")
    tot = sum(sum(b["quotas"].values()) for b in batches)
    print(f"{which}: {len(batches)} batches, {tot} questions planned, English "
          f"{sum(sum(b['quotas'].values()) for b in batches if b['lang'] == 'en')}, doc_form asked "
          f"{sum(b['doc_form'] for b in batches)}"
          + (f" (item 1 wants {math.ceil(BV5_DOC_FORM_SHARE * tot)})" if which == "holdout" else "") + ", "
          f"CANopen sections in the pool {len(pool)}; work dir {WORK}")


def _ref_note(q: dict) -> str:
    """The `ref:` note token of a Benchmark-6 question ('' when there is none)."""
    return next((n[4:] for n in q["notes"].split() if n.startswith("ref:")), "")


def _slot_key(doc: str, idx: int) -> str:
    return f"{doc}:{idx}"


def _alts(q: dict) -> set[str]:
    """`alt:<doc_id>:<section_index>` note tokens (claude_2 2026-10-28): relevant sections that also answer the question but
    that it was not written from; the PJI cap skips them, everything else treats them as ordinary relevant entries."""
    return {n[4:] for n in q["notes"].split() if n.startswith("alt:")}


def _deal_slots(usable: dict, pji: list[dict]) -> list[dict]:
    """Benchmark-6 item 5, the PJI cap by construction: every usable section has BV6_PJI_CAP slots, dealt to the batches that
    need its document (a weighted round robin, one slot at a time, sections largest first, so a batch gets many different
    sections). A batch never writes more questions in a section than it has slots; slots of all batches add up to at most the
    cap. Each entry of `pji` is {ref, doc, n}; short needs a slot in its document, none one in each document, compare
    one in two documents. Pass 1 deals for the asked n, then none / compare are cut to what fitted so pass 2 hands the freed
    slots to short. Fills `slots` {"doc:idx": k} and `n` (cut to what fits) in each entry."""
    def want(b, d):
        if b["ref"] == "short":
            return b["n"] if b["doc"] == d else 0
        return b["n"] if b["ref"] == "none" else -(-2 * b["n"] // 3)

    def fits(b):
        per = {d: sum(v for k, v in b["slots"].items() if k.startswith(d + ":")) for d in PJI}
        if b["ref"] == "short":
            return min(b["n"], per[b["doc"]])
        if b["ref"] == "none":
            return min(b["n"], *per.values())
        tot = sum(per.values())
        return min(b["n"], tot // 2, tot - max(per.values()))  # pairs from two different documents

    for _ in range(2):
        for b in pji:
            b["slots"] = {}
        for d in PJI:
            w, got = [want(b, d) for b in pji], [0] * len(pji)
            for k in [k for _ in range(BV6_PJI_CAP) for k in usable[d]]:
                cand = [i for i in range(len(pji)) if got[i] < w[i]]
                if not cand:
                    break
                i = min(cand, key=lambda i: (got[i] / w[i], i))
                got[i] += 1
                pji[i]["slots"][_slot_key(*k)] = pji[i]["slots"].get(_slot_key(*k), 0) + 1
        for b in pji:
            if b["ref"] in ("none", "compare"):
                b["n"] = fits(b)
    for b in pji:
        b["n"] = fits(b)
    return pji


def plan_bv6(which: str = "") -> None:
    """Benchmark-6: `plan holdout` writes the ho6 batches (MILESTONES Filter-2 item 5). Product-identification half: ref:short
    55 (zh 35 / en 20, one batch per product and language), ref:none 25 (15 / 10), ref:compare 20 (13 / 7); general half:
    CANopen 45 and MIT 10 (zh : en 2 : 1, 12 of them ref:probe), ref:alias 8 per PJI document, cross 6, unsupported 15. The CANopen
    pool is the sections neither v2 dev nor en dev uses; holdout_v4 is not read. PJI sections get slots (_deal_slots): the
    quotas of the four PJI refs are cut to what the 4-per-section cap leaves, the asked numbers stay in `spec_n`."""
    if which != "holdout":
        raise SystemExit(f"{STAGE} plan needs the set: `plan holdout`")
    if not benchmark.BENCH_EN.exists():
        raise SystemExit("holdout_v5 plan needs the merged English dev file (it is part of the same-fact reference)")
    secs = _sections(retrieve.load_chunks())
    for d in ("src", "draft", "blind", "verify", "dispute", "adjudicate", "samefact") + (("neardup",) if STAGE == "bv7" else ()):
        (WORK / d).mkdir(parents=True, exist_ok=True)
    if any((WORK / "draft").glob("*.jsonl")):
        raise SystemExit("drafts exist; plan would overwrite plan.json")
    _dump_sections(WORK / "corpus.txt", secs, sorted(secs))
    used = {(r["doc_id"], r["section_index"]) for q in _ref("holdout") for r in q["relevant"]}
    size = lambda k: sum(len(t) for t in secs[k]["text"])  # noqa: E731
    pool = sorted((k for k in secs if k[0] == "canopen" and k not in used), key=lambda k: (-size(k), k))
    usable = {d: sorted((k for k in secs if k[0] == d and size(k) >= BV6_MIN_SECTION), key=lambda k: (-size(k), k)) for d in PJI}
    lang = lambda n: _shares(n, BV6_LANG)  # noqa: E731
    even = lambda n: _shares(n, {d: 1 for d in PJI})  # noqa: E731
    items, pji = [], []  # items: batch recipes in output order; pji: the slot-bearing ones, also in items

    def add(kind, doc, lg, ref, n, mix, **extra):
        if n:
            items.append({"kind": kind, "doc": doc, "lang": lg, "ref": ref, "n": n, "spec_n": n, "mix": mix, **extra})
            if ref in ("short", "none", "compare"):
                pji.append(items[-1])

    Q = BV7 if STAGE == "bv7" else BV6
    for ref, tot in (("short", Q["short"]), ("none", Q["none"]), ("compare", Q["compare"])):
        for lg, n in tot.items():
            if ref == "short":
                for d, m in even(n).items():
                    add("product", d, lg, ref, m, BV6_SHORT_MIX)
            else:
                add("product", "pji", lg, ref, n, {"ambiguous": 1} if ref == "none" else {"cross_product_disambiguation": 1})
    for d in PJI:
        for lg, n in lang(Q["alias_per_doc"]).items():
            add("product", d, lg, "alias", n, BV4_PRODUCT_Q)
    probe = _shares(Q["probe"], {"canopen": Q["canopen"], "mit": Q["mit"]})
    for doc, tot, mix in (("canopen", Q["canopen"], CANOPEN_Q), ("mit", Q["mit"], BV4_MIT_Q)):
        for lg, n in lang(tot - probe[doc]).items():
            add(doc, doc, lg, "", n, mix)
        for lg, n in lang(probe[doc]).items():
            add(doc, doc, lg, "probe", n, BV6_PROBE_MIX)
    for lg, n in lang(Q["cross"]).items():
        add("cross", "cross", lg, "", n, {"cross_product_disambiguation": 1})
    for lg, n in lang(Q["unsupported"]).items():
        add("nonanswerable", "-", lg, "", n, {"unsupported": 1})
    _deal_slots(usable, pji)
    batches = []
    for g, it in enumerate(i for i in items if i["n"]):
        qs = _shares(it["n"], it["mix"])
        k = -(-it["n"] // BV5_MAX_BATCH)
        assert k == 1 or "slots" not in it, "a PJI group above BV5_MAX_BATCH would split its slot budget"
        for part in _deal({c: n for c, n in qs.items() if n}, k):
            b = {k: v for k, v in it.items() if k not in ("mix", "n")}
            b["quotas"] = part
            if "slots" in it:  # such a group is never split (assert above)
                b["slots"] = it["slots"]
            else:
                b.pop("spec_n")
            batches.append(b)
    can = [b for b in batches if b["doc"] == "canopen"]
    for i, b in enumerate(can):  # Benchmark-4 triage 6: the pool dealt by size, the same large / small mix per batch
        b["sections"] = sorted(pool[i::len(can)])
    angle = 0
    for n, b in enumerate(batches, 1):
        keys = b.pop("sections", None) or (
            sorted((k.split(":")[0], int(k.split(":")[1])) for k in b["slots"]) if "slots" in b
            else sorted(k for k in secs if k[0] in (PJI if b["kind"] == "cross" else (b["doc"],)) and b["kind"] != "nonanswerable"))
        b.update({"batch": f"{PREFIX['holdout']}-H{n:02d}", "set": "holdout", "phrasing": BV6_PHRASING[b["lang"]], "doc_form": 0,
                  "sections": [list(k) for k in keys], "roles": [ROLES[(n - 1 + i) % 4] for i in range(2)]})
        if b["kind"] == "nonanswerable":
            b["angle"] = BV4_ANGLES[angle % len(BV4_ANGLES)]
            angle += 1
        if b["ref"] == "alias":  # general half: all sections of the document, those no dev question uses are preferred
            b["prefer"] = [list(k) for k in keys if k not in used]
        _dump_sections(WORK / "src" / f"{b['batch']}.txt", secs, keys)
    (WORK / "plan.json").write_text(json.dumps(batches, ensure_ascii=False, indent=1) + "\n", "utf-8")
    _print_plan6(batches, items, pji, pool, usable)


def _print_plan6(batches, items, pji, pool, usable) -> None:
    cnt, spec = {}, {}
    for b in batches:
        k = (b["ref"] or "-", b["lang"], _gate6(b))
        cnt[k] = cnt.get(k, 0) + sum(b["quotas"].values())
    for it in items:
        k = (it["ref"] or "-", it["lang"], "CLARIFY" if it["ref"] == "none" else "ABSTAIN" if it["kind"] == "nonanswerable" else "PASS")
        spec[k] = spec.get(k, 0) + it["spec_n"]
    print(f"{len(batches)} batches, {sum(cnt.values())} questions planned (asked {sum(spec.values())}); "
          f"CANopen sections in the pool {len(pool)}; work dir {WORK}")
    print("planned by ref x language x expected_gate (asked in brackets):")
    for k in sorted(cnt):
        print(f"  {k[0]:8} {k[1]} {k[2]:8} {cnt[k]:3} [{spec.get(k, 0)}]")
    per = {}
    for b in pji:
        for k, v in b["slots"].items():
            per[k] = per.get(k, 0) + v
    print(f"PJI cap {BV6_PJI_CAP}: max planned slots per section {max(per.values(), default=0)}; "
          f"slots dealt {sum(per.values())} of {BV6_PJI_CAP * sum(len(u) for u in usable.values())} "
          f"({sum(len(u) for u in usable.values())} sections with >= {BV6_MIN_SECTION} characters); "
          f"PJI questions planned {sum(b['n'] for b in pji)} of {sum(b['spec_n'] for b in pji)} asked")


def _gate6(b: dict) -> str:
    return "CLARIFY" if b["ref"] == "none" else "ABSTAIN" if b["kind"] == "nonanswerable" else "PASS"


def plan(which: str = "") -> None:
    if STAGE in ("bv6", "bv7"):
        return plan_bv6(which)
    if STAGE == "bv4":
        return plan_bv4()
    if STAGE == "bv5":
        return plan_bv5(which)
    chunks = retrieve.load_chunks()
    secs = _sections(chunks)
    for d in ("src", "draft", "blind", "verify", "dispute", "adjudicate", "samefact"):
        (WORK / d).mkdir(parents=True, exist_ok=True)
    _dump_sections(WORK / "corpus.txt", secs, sorted(secs))
    used = {(r["doc_id"], r["section_index"]) for q in _v1() for r in q["relevant"]}
    rng = random.Random(SEED)
    can = sorted(k for k in secs if k[0] == "canopen")
    fresh = [k for k in can if k not in used]
    rng.shuffle(fresh)
    ho_pool, dev_pool = fresh[:100], sorted(fresh[100:] + [k for k in can if k in used])
    errata = ERRATA[:]
    rng.shuffle(errata)
    batches = []

    def add(st, kind, keys, quotas, **extra):
        n = sum(1 for b in batches if b["set"] == st) + 1
        b = {"batch": f"{PREFIX[st]}-{'D' if st == 'dev' else 'H'}{n:02d}", "set": st, "kind": kind,
             "sections": [list(k) for k in keys], "quotas": quotas,
             "roles": [ROLES[(len(batches) + i) % 4] for i in range(2)], **extra}
        batches.append(b)
        _dump_sections(WORK / "src" / f"{b['batch']}.txt", secs, keys)

    for st in ("dev", "holdout"):
        for d in PRODUCTS:
            add(st, "product", sorted(k for k in secs if k[0] == d), (MIT_Q if d == "mit" else PRODUCT_Q)[st], doc=d)
        pool = ho_pool if st == "holdout" else dev_pool
        nb = CANOPEN_BATCHES[st]
        for i in range(nb):
            add(st, "canopen", sorted(pool[i::nb]), CANOPEN_Q, doc="canopen")
        for n in CROSS[st]:
            add(st, "cross", sorted(k for k in secs if k[0] in PJI), {"cross_product_disambiguation": n})
        for q in NONANS[st]:
            add(st, "nonanswerable", [], q)
        ids, errata = errata[:ERRATA_N[st]], errata[ERRATA_N[st]:]
        add(st, "errata", [], {"known_errata": len(ids)}, errata=ids)
    (WORK / "plan.json").write_text(json.dumps(batches, ensure_ascii=False, indent=1) + "\n", "utf-8")
    tot = {st: sum(sum(b["quotas"].values()) for b in batches if b["set"] == st) for st in ("dev", "holdout")}
    print(f"{len(batches)} batches; new questions planned {tot}; work dir {WORK}")


def _batch(name: str) -> dict:
    return next(b for b in json.loads((WORK / "plan.json").read_text("utf-8")) if b["batch"] == name)


def _load(path: Path) -> list[dict]:
    return benchmark.load_jsonl(path) if path.exists() else []


def _save(path: Path, rows: list[dict]) -> None:
    path.write_text("".join(json.dumps(q, ensure_ascii=False, sort_keys=True) + "\n" for q in rows), "utf-8")


def _status() -> dict:
    p = WORK / "status.json"
    return json.loads(p.read_text("utf-8")) if p.exists() else {}


def _set_status(upd: dict) -> None:
    s = _status()
    s.update(upd)
    tmp = WORK / f"status.json.{os.getpid()}.tmp"  # atomic: a parallel check never reads half a file
    tmp.write_text(json.dumps(s, sort_keys=True, indent=1) + "\n", "utf-8")
    os.replace(tmp, WORK / "status.json")


def _alias_re(alias: str) -> re.Pattern:
    """One registry alias as a pattern: case-insensitive, a hyphen / space / underscore allowed between its letters and digits
    ('PJI57' also matches 'pji-57'), not preceded by a letter or digit."""
    return re.compile(r"(?<![A-Za-z0-9])" + re.sub(r"(?<=[A-Za-z])(?=\d)", r"[\\s_-]?", re.escape(alias)), re.I)


def _names_alias(question: str, product: str | None = None) -> bool:
    """True when the question holds a product_registry.json alias (of `product`, or of any registered product)."""
    reg = json.loads((ROOT / "product_registry.json").read_text("utf-8"))["products"]
    return any(_alias_re(a).search(question) for p, e in reg.items() if product in (None, p) for a in e["aliases"])


def _names_other(question: str, product: str) -> bool:
    """True when the question names a PJI product other than `product`: one of its registry aliases or its bare number."""
    reg = json.loads((ROOT / "product_registry.json").read_text("utf-8"))["products"]
    return any(_alias_re(a).search(question) for p, e in reg.items() if p != product for a in e["aliases"]) or \
        any(_has_number(question, n) for p, n in BV6_NUM.items() if p != product)


def _has_number(question: str, number: str) -> bool:
    return bool(re.search(rf"(?<!\d){number}(?!\d)", question))


def bv6_problems(qs: list[dict], batch: dict | None = None) -> list[str]:
    """Benchmark-6 rules on ho6- questions (Filter-2 item 5); each problem starts with the question id and never quotes the
    question. With `batch` (check) the `ref:` note must be the batch's own (the PJI cap is check's global count, _global_cap); without it
    (merge) a `ref:` note is optional but, when present, one of BV6_REFS and its rules apply."""
    out, pj = [], set(PJI)
    for q in qs:
        i, e = q["id"], q["entities"]
        refs = [n[4:] for n in q["notes"].split() if n.startswith("ref:")]
        want = None if batch is None else batch.get("ref", "")
        if len(refs) > 1 or (refs and refs[0] not in BV6_REFS) or (want is not None and (refs[0] if refs else "") != want):
            out.append(f"{i}: ref note {refs} is not {want or 'one of ' + '|'.join(BV6_REFS)}")
        ref = refs[0] if refs and refs[0] in BV6_REFS else ""
        if q["category"] in ("escalation", "known_errata") or q["expected_gate"] == "ESCALATE":
            out.append(f"{i}: escalation / known_errata are not part of holdout_v5")
        prods, forb = e["products"], q["forbidden_products"]
        if ref == "short":
            if len(prods) != 1 or prods[0] not in pj or set(forb) != pj - set(prods) or len(forb) != 2:
                out.append(f"{i}: ref:short needs one PJI product and the other two forbidden")
            elif _names_alias(q["question"], prods[0]) or not _has_number(q["question"], BV6_NUM[prods[0]]):
                out.append(f"{i}: ref:short must name its product by its number and no registry alias")
            elif _names_other(q["question"], prods[0]):  # names exactly one product: no other alias, no other registry number
                out.append(f"{i}: ref:short names a second product")
        elif ref == "compare":
            if len(set(prods)) != 2 or not set(prods) <= pj or set(forb) != pj - set(prods) or len(forb) != 1:
                out.append(f"{i}: ref:compare needs two PJI products and the third forbidden")
            elif not all(_names_alias(q["question"], p) or _has_number(q["question"], BV6_NUM[p]) for p in prods):
                out.append(f"{i}: ref:compare must name each of its two products by alias or number")
            elif STAGE == "bv7" and not any(_has_number(q["question"], BV6_NUM[p]) and not _names_alias(q["question"], p) for p in prods):
                out.append(f"{i}: ref:compare must name at least one of its products by its number only")  # LLM-1 item 7
        elif ref == "none":
            if q["expected_gate"] != "CLARIFY" or q["answerability"] != "ambiguous":
                out.append(f"{i}: ref:none must be ambiguous / CLARIFY")
            if forb or q["forbidden_doc_ids"] or prods or _names_alias(q["question"]) \
                    or any(_has_number(q["question"], n) for n in BV6_NUM.values()):
                out.append(f"{i}: ref:none names no product and has no forbidden set")
            if not {benchmark.PRODUCT_DOCS[p] for p in PJI} <= {r["doc_id"] for r in q["relevant"]}:
                out.append(f"{i}: ref:none relevant must cover every product section")
        elif ref == "probe":
            if prods or not any(_has_number(q["question"], n) for n in BV6_NUM.values()) or _names_alias(q["question"]):
                out.append(f"{i}: ref:probe needs no product and 57 / 78 / 106 as a value")
        if ref == "alias" and (len(prods) != 1 or not _names_alias(q["question"], prods[0])):
            out.append(f"{i}: ref:alias needs one product and one of its registry aliases in the question")
        if ref in ("short", "compare", "alias", "probe") and (q["expected_gate"] != "PASS" or q["answerability"] != "answerable"):
            out.append(f"{i}: ref:{ref} must be answerable / PASS")
        if batch is not None and ref in ("short", "alias") and batch["doc"] in pj and prods != [batch["doc"]]:
            out.append(f"{i}: ref:{ref} product is not the batch's product")
        alts, rel = _alts(q), {_slot_key(r["doc_id"], r["section_index"]): r["doc_id"] for r in q["relevant"]}
        if alts - rel.keys():
            out.append(f"{i}: alt note names a section not in relevant")
        for d in sorted({benchmark.PRODUCT_DOCS[p] for p in (PJI if ref == "none" else prods) if p in benchmark.PRODUCT_DOCS}):
            if d in rel.values() and all(k in alts for k, v in rel.items() if v == d):
                out.append(f"{i}: all sections of {d} marked alt")
    return out


def cap_problems(qs: list[dict]) -> tuple[list[str], dict]:
    """Benchmark-6 item 5: per PJI section the number of short / none / compare questions that list it as relevant (alt: entries
    skipped: the cap counts the section a question is written from, claude_2 2026-10-28);
    problems for the questions beyond BV6_PJI_CAP, and the count per section."""
    per: dict[str, list[str]] = {}
    for q in qs:
        if _ref_note(q) in ("short", "none", "compare"):
            for k in sorted({_slot_key(r["doc_id"], r["section_index"]) for r in q["relevant"] if r["doc_id"] in PJI} - _alts(q)):
                per.setdefault(k, []).append(q["id"])
    return ([f"{i}: PJI section {k} is over the cap {BV6_PJI_CAP}" for k, ids in sorted(per.items()) for i in ids[BV6_PJI_CAP:]],
            {k: len(v) for k, v in per.items()})


def _global_cap(name: str, qs: list[dict]) -> tuple[list[str], list[str]]:
    """check's PJI cap (operator 2026-10-27): cap_problems over every holdout draft, this batch's rows from `qs`, counted after
    the other batches so only this batch's questions that push a section above BV6_PJI_CAP are flagged. Counted: every row
    except status dropped / unsettled (merge never takes them); rows still pending verification count, they may merge.
    Another batch's unreadable file, line or row is skipped and named in the second list. Parallel runs can still race past
    the cap; merge's cap_problems is the hard gate."""
    others, skipped = [], []
    for b in json.loads((WORK / "plan.json").read_text("utf-8")):
        p = WORK / "draft" / f"{b['batch']}.jsonl"
        if b["set"] != "holdout" or b["batch"] == name or not p.exists():
            continue
        try:
            lines, ok = p.read_text("utf-8").splitlines(), True
        except (OSError, UnicodeDecodeError):
            lines, ok = [], False
        for line in filter(str.strip, lines):
            try:
                q = json.loads(line)
                assert isinstance(q.get("id"), str) and isinstance(q.get("notes"), str) and isinstance(q.get("relevant"), list)
                assert all(isinstance(r, dict) and {"doc_id", "section_index"} <= set(r) for r in q["relevant"])
                others.append(q)
            except (ValueError, AssertionError, AttributeError):
                ok = False
        if not ok:
            skipped.append(f"other batch unreadable, cap not fully counted: {b['batch']}")
    st = {}
    for _ in range(2):  # _set_status is atomic now; an older writer may still leave half a file: retry once, else empty
        try:
            st = _status()
            break
        except ValueError:
            st = {}
    live = [q for q in others + qs if st.get(q["id"]) not in ("dropped", "unsettled")]
    mine = {q["id"] for q in qs}
    return [e for e in cap_problems(live)[0] if e.split(":")[0] in mine], skipped


_QUOTING = re.compile(r": (?=evidence |doc_form |section_title |identifiers not written|category |answerability |expected_gate "
                      r"|unknown product |lang note |ref note )")


def _legal(value: str, allowed) -> bool:
    """True when `value` is one allowed word, or the repr of a list of allowed words."""
    if value in allowed:
        return True
    words = re.findall(r"'([^']*)'", value)
    return value == str(words) and all(w in allowed for w in words)


def _safe(e: str) -> str:
    """An error line for WORK/check/: messages that quote a writer-typed value (evidence, doc_form, identifiers, section title,
    and category / answerability / expected_gate / product / lang / ref values outside their legal sets) keep the field name only.
    The message start is found by its known prefix, not by the first ': ' (an id may hold one)."""
    m0 = _QUOTING.search(e)
    if not m0:
        return e
    i, m = e[:m0.start()], e[m0.end():]
    if m.startswith(("evidence shorter than", "identifiers not written in the question")):
        m = m.split(":")[0]
    elif m.startswith("evidence ") and " not in " in m:
        m = "evidence" + m[m.rindex(" not in "):]
    elif m.startswith("doc_form ") and " in the question" in m:
        m = "doc_form" + m[m.rindex(" in the question"):]
    elif m.startswith("section_title ") and " does not match " in m:
        m = "section_title" + m[m.rindex(" does not match "):]
    elif m.startswith("unknown product "):
        m = "unknown product"
    else:
        for field, legal, tail in (("category ", benchmark.CATEGORIES, ""), ("answerability ", benchmark.ANSWERABILITY, ""),
                                   ("expected_gate ", benchmark.GATES, ""), ("lang note ", ("zh", "en"), " does not match"),
                                   ("ref note ", BV6_REFS, " is not ")):
            if m.startswith(field):
                v, rest = (m[len(field):m.rindex(tail)], m[m.rindex(tail):]) if tail and tail in m else (m[len(field):], "")
                if not _legal(v, legal):
                    m = field.strip() + rest
                break
    return f"{i}: {m}"


def check(name: str) -> int:
    b, chunks = _batch(name), benchmark.load_jsonl(benchmark.CHUNKS)
    path = WORK / "draft" / f"{name}.jsonl"
    qs = _load(path)
    bad = [q.get("id", "?") for q in qs if not str(q.get("id", "")).startswith(name + "-")]
    for q in qs:
        if isinstance(q.get("relevant"), list):
            q["relevant_chunk_ids"] = benchmark.resolve_chunk_ids(q, chunks)
    errs = benchmark.validate(qs, chunks, full_set=False)
    skipped = []
    if not errs:
        errs = benchmark.bv2_problems(qs, chunks) + (bv6_problems(qs, b) if STAGE in ("bv6", "bv7") else [])
        if STAGE in ("bv6", "bv7") and b["set"] == "holdout":
            capp, skipped = _global_cap(name, qs)
            errs += capp
    ids = sorted({e.split(":")[0] for e in errs} | set(bad))
    (WORK / "check").mkdir(exist_ok=True)  # the reasons for the writer / adjudicator; stdout stays ids only
    (WORK / "check" / f"{name}.txt").write_text("".join(f"{_safe(e)}\n" for e in errs) + "".join(f"{s}\n" for s in skipped) +
                                                "".join(f"{i}: id does not start with {name}-\n" for i in bad), "utf-8")
    if not errs:
        _save(path, qs)
    print(f"{name}: {len(qs)} rows (planned {sum(b['quotas'].values())}), problems in {len(ids)}: {' '.join(ids)}")
    if b["set"] == "dev":
        for e in errs:
            print("  " + e)
    return 1 if ids else 0


def strip(name: str) -> None:
    qs = _load(WORK / "draft" / f"{name}.jsonl")
    _save(WORK / "blind" / f"{name}.jsonl", [{"id": q["id"], "question": q["question"]} for q in qs])
    print(f"{name}: {len(qs)} questions stripped")


def _secs(q) -> list:
    return sorted([r["doc_id"], r["section_index"]] for r in q["relevant"])


def compare(name: str) -> None:
    qs = _load(WORK / "draft" / f"{name}.jsonl")
    ver = json.loads((WORK / "verify" / f"{name}.json").read_text("utf-8"))
    agreed, disputes, old = [], [], _status()
    for q in qs:
        if old.get(q["id"]) in ("adjudicated", "dropped", "unsettled"):
            continue  # settled already; only new and rewritten questions are compared
        v = ver.get(q["id"])
        if v is None:
            disputes.append({"id": q["id"], "writer": _secs(q), "verifier": None})
            continue
        vs = sorted([d, int(i)] for d, i in v["sections"])
        if vs == _secs(q):
            agreed.append(q["id"])
        else:
            disputes.append({"id": q["id"], "writer": _secs(q), "verifier": vs})
    (WORK / "dispute" / f"{name}.json").write_text(json.dumps(disputes, indent=1) + "\n", "utf-8")
    _set_status({i: ("adjudicated" if old.get(i) in ("adjudicated", "rewritten") else "agreed") for i in agreed})
    print(f"{name}: agreed {len(agreed)}, disputes {len(disputes)}")


def _row_hash(q: dict) -> str:
    return hashlib.sha256(json.dumps([q["question"], q["relevant"]], ensure_ascii=False, sort_keys=True).encode()).hexdigest()


def _partners(pairs: list[str]) -> dict[str, set]:
    out: dict[str, set] = {}
    for p in pairs:
        i, o = p.split(": ", 1)
        out.setdefault(i, set()).add(o)
    return out


def _judged(pairs: list[str], rows: list[dict]) -> dict:
    """bv7 (claude_2 2026-10-28, LLM-1 item 7 "same fact means the same fact"): overlap.json is advisory. Per flagged id the
    samefact verdict "same" / "different", or None when there is none, it was given for another version of the row (question
    or relevant changed) or it does not name every id the row is flagged with."""
    ver = json.loads((WORK / "overlap_verdicts.json").read_text("utf-8")) if (WORK / "overlap_verdicts.json").exists() else {}
    by = {q["id"]: q for q in rows}
    out = {}
    for i, others in _partners(pairs).items():
        v = ver.get(i)
        ok = v and i in by and v["row"] == _row_hash(by[i]) and set(v["compared"]) >= others
        out[i] = v["verdict"] if ok else None
    return out


def apply(name: str, kind: str = "adjudicate") -> None:
    """Decisions of the adjudicator (kind adjudicate) or the same-fact agent (kind samefact):
    {id: {"action": keep|rewrite|drop|unsettled, "relevant": [...], "row": {...}}}. A rewrite is blind-verified again."""
    path = WORK / "draft" / f"{name}.jsonl"
    qs = {q["id"]: q for q in _load(path)}
    if kind == "neardup" and (STAGE != "bv7" or _batch(name)["kind"] != "nonanswerable"):
        raise SystemExit("apply neardup: bv7 unsupported (nonanswerable) batches only")
    live = WORK / kind / f"{name}.json"
    if not live.exists():
        print(f"{name}: no new {kind} decisions")
        print("re-verify:")
        return
    dec = json.loads(live.read_text("utf-8"))
    def _rows_ok(rel):
        return isinstance(rel, list) and all(isinstance(r, dict) and {"doc_id", "section_index", "section_title", "evidence"} <= r.keys() for r in rel)
    def _notes_ok(i, d):  # a keep may set notes only to add / remove alt: tokens (claude_2 2026-10-28)
        if "notes" not in d:
            return True
        core = lambda t: [n for n in t.split() if not n.startswith("alt:")]  # noqa: E731
        return isinstance(d["notes"], str) and i in qs and core(d["notes"]) == core(qs[i]["notes"])
    bad = [i for i, d in dec.items()
           if (d.get("action") == "keep" and not (_rows_ok(d.get("relevant")) and _notes_ok(i, d)))
           or (d.get("action") == "rewrite" and not (isinstance(d.get("row"), dict) and _rows_ok(d["row"].get("relevant"))))]
    judge = STAGE == "bv7" and kind == "samefact" and any(d.get("action") in ("same", "different") for d in dec.values())
    if judge:  # a verdict must name every id the row is flagged with in the current overlap
        flagged = _partners(_overlap_pairs())
        for i, d in dec.items():
            if d.get("action") in ("same", "different"):
                c = [d["compared"]] if isinstance(d.get("compared"), str) else d.get("compared")
                if i not in qs or i not in flagged or not isinstance(c, list) or not set(c) >= flagged[i]:
                    bad.append(i)
                else:
                    d["compared"] = c
    if bad:  # refuse before anything is written, so a malformed decision never overwrites a draft row
        raise SystemExit(f"{name}: keep / rewrite need relevant as a list of row objects with doc_id, section_index, section_title and evidence "
                         f"(a keep's notes may differ from the row's only in alt: tokens): "
                         f"{' '.join(bad)}")
    n = len(list((WORK / kind).glob(f"{name}.applied*.json")))
    live.rename(WORK / kind / f"{name}.applied{n + 1}.json")  # applied once: a stale decision never hits a rewritten row
    redo, st, verdicts = [], {}, {}
    for i, d in dec.items():
        if i not in qs:
            continue
        a = d["action"]
        if judge and a in ("same", "different"):
            verdicts[i] = {"verdict": a, "compared": sorted(d["compared"]), "row": _row_hash(qs[i])}
        elif a == "keep":
            qs[i]["relevant"] = d["relevant"]
            qs[i]["notes"] = d.get("notes", qs[i]["notes"])
            st[i] = "adjudicated"
        elif a == "rewrite":
            qs[i] = {**d["row"], "id": i}
            redo.append(i)
            st[i] = "rewritten"
        elif a == "drop":
            del qs[i]
            st[i] = "dropped"
        else:
            st[i] = "unsettled"
    _save(path, list(qs.values()))
    _set_status(st)
    if verdicts:
        vp = WORK / "overlap_verdicts.json"
        old = json.loads(vp.read_text("utf-8")) if vp.exists() else {}
        vp.write_text(json.dumps({**old, **verdicts}, sort_keys=True, indent=1) + "\n", "utf-8")
        print(f"{name}: overlap verdicts same {sum(v['verdict'] == 'same' for v in verdicts.values())}, "
              f"different {sum(v['verdict'] == 'different' for v in verdicts.values())}")
    if kind == "neardup":  # LLM-1 item 7: marker for this version of the batch; a later rewrite needs neardup again
        mp = WORK / "neardup_done.json"
        done = json.loads(mp.read_text("utf-8")) if mp.exists() else {}
        mp.write_text(json.dumps({**done, name: _batch_hash(name)}, sort_keys=True, indent=1) + "\n", "utf-8")
    print(f"{name}: kept {sum(v == 'adjudicated' for v in st.values())}, rewritten {len(redo)}, "
          f"dropped {sum(v == 'dropped' for v in st.values())}, unsettled {sum(v == 'unsettled' for v in st.values())}")
    print("re-verify:", " ".join(redo))


def _drafts(st: str) -> list[dict]:
    return [q for b in json.loads((WORK / "plan.json").read_text("utf-8")) if b["set"] == st
            for q in _load(WORK / "draft" / f"{b['batch']}.jsonl")]


def _ref(st: str) -> list[dict]:
    """Questions a new `st` question must not repeat the fact of. Benchmark-5 item 3: en dev against v2 dev, holdout_v4
    against v2 dev and the merged en dev."""
    if STAGE not in ("bv5", "bv6", "bv7"):
        return _v1() + _drafts("dev")
    if st == "holdout" and not benchmark.BENCH_EN.exists():
        raise SystemExit("merge the English dev set first (Benchmark-5 item 3)")
    if STAGE == "bv7":  # LLM-1 item 7: v2 dev + en dev + dev_v5 for every question
        if not DEV_V5.exists():
            raise SystemExit(f"bv7 refused: {DEV_V5.name} does not exist yet; it must be the unchanged copy of the spent holdout_v5 "
                             "(LLM-1 item 6) before plan / same-fact / merge, because it is part of the same-fact reference")
        if _blob(DEV_V5) != _head_blob("eval/holdout_v5.jsonl"):
            raise SystemExit(f"bv7 refused: {DEV_V5.name} is not the unchanged copy of the committed holdout_v5 (git blob hashes differ)")
        return _v1() + benchmark.load_jsonl(benchmark.BENCH_EN) + benchmark.load_jsonl(DEV_V5)
    return _v1() + (benchmark.load_jsonl(benchmark.BENCH_EN) if st == "holdout" else [])  # bv6: v2 dev + en dev, v3 / v4 not used


def _blob(path: Path) -> str:
    """git blob hash of a file (as `git hash-object`), without printing anything of its content."""
    data = path.read_bytes()
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def _head_blob(rel: str) -> str:
    r = subprocess.run(["git", "rev-parse", f"HEAD:{rel}"], cwd=ROOT, capture_output=True, text=True)
    return r.stdout.strip() if r.returncode == 0 else ""


def _batch_hash(name: str) -> str:
    return hashlib.sha256(json.dumps(sorted([q["id"], q["question"]] for q in _load(WORK / "draft" / f"{name}.jsonl")),
                                     ensure_ascii=False).encode()).hexdigest()


def _overlap_pairs(ho: list[dict] | None = None, st: str = "holdout") -> list[str]:
    """BV2 item 6; in bv4 mode inside two classes (triage 9): ambiguous vs ambiguous, the rest vs the rest.
    Dropped questions do not count (merge passes the merged set). `st` is the set checked (bv5 also checks dev)."""
    status = _status()
    ho = [q for q in _drafts(st) if status.get(q["id"]) != "dropped"] if ho is None else ho
    ref = _ref(st)
    if STAGE == "bv5":  # Benchmark-4 item 2 reused: an ambiguous question is not a fact test; new questions are answerable only
        ref = [q for q in ref if q["category"] != "ambiguous"]
    if STAGE == "bv6":  # Filter-2 item 5: PJI product-identification questions only inside v5, the rest against dev + en dev
        pji = [q for q in ho if _ref_note(q) in ("short", "compare", "none")]  # ref:alias is general half: against dev + en dev
        rest = [q for q in ho if q not in pji]
        ref = [q for q in ref if q["category"] != "ambiguous"]
        a = lambda q: q["category"] == "ambiguous"  # noqa: E731  (ref:none is not a fact test: none against none only)
        ident = [q for q in pji if not a(q)]
        return sorted(set(benchmark.overlap(rest, ref) + benchmark.overlap([q for q in pji if a(q)], [])
                          + benchmark.overlap(ident, []) + benchmark.overlap(ident, rest)))  # v5-internal, never against dev
    if STAGE not in ("bv4", "bv7"):  # bv7 (LLM-1 item 7): every question, PJI included, as bv4: ambiguous vs ambiguous, the rest vs the rest
        return benchmark.overlap(ho, ref)
    amb = lambda q: q["category"] == "ambiguous"  # noqa: E731
    return (benchmark.overlap([q for q in ho if amb(q)], [q for q in ref if amb(q)])
            + benchmark.overlap([q for q in ho if not amb(q)], [q for q in ref if not amb(q)]))


def overlap(st: str = "holdout") -> None:
    pairs = _overlap_pairs(st=st)
    ids = sorted({p.split(":")[0] for p in pairs})
    (WORK / "overlap.json").write_text(json.dumps(pairs, indent=1) + "\n", "utf-8")
    print(f"{st} questions with evidence overlap: {len(ids)}: {' '.join(ids)}")


def reset_samefact(name: str) -> None:
    """Repair 2026-10-24: restore every same-fact replacement to the replacement row and mark it for blind
    re-verification (an old adjudication had been re-applied to some of them)."""
    path = WORK / "draft" / f"{name}.jsonl"
    qs = {q["id"]: q for q in _load(path)}
    done = []
    for f in sorted((WORK / "samefact").glob(f"{name}*.json")):
        for i, d in json.loads(f.read_text("utf-8")).items():
            if d.get("action") == "rewrite" and i in qs:
                qs[i] = {**d["row"], "id": i}
                done.append(i)
    _save(path, list(qs.values()))
    _set_status({i: "rewritten" for i in done})
    print(f"{name}: restored {len(set(done))}")


def pending(name: str) -> None:
    """Ids rewritten (adjudicator or same-fact agent) and not yet blind-verified again."""
    st = _status()
    ids = sorted(q["id"] for q in _load(WORK / "draft" / f"{name}.jsonl") if st.get(q["id"]) == "rewritten")
    print("re-verify:", " ".join(ids))


def drop_pending() -> None:
    """Questions still rewritten after two verification rounds are dropped (BV2 item 8)."""
    st = _status()
    ids = sorted(i for i, v in st.items() if v == "rewritten")
    _set_status({i: "dropped" for i in ids})
    print(f"dropped after two rounds: {len(ids)}")


def drop_overlap(st: str = "holdout") -> None:
    """After the same-fact pass: questions of set `st` that still overlap (item 6) are dropped (item 8: 2 attempts)."""
    pairs = _overlap_pairs(st=st)
    if STAGE == "bv7":  # overlap is advisory: only rows judged "same fact" are dropped
        j = _judged(pairs, _drafts(st))
        same, open_ = sorted(i for i, v in j.items() if v == "same"), sorted(i for i, v in j.items() if v is None)
        _set_status({i: "dropped" for i in same})
        print(f"dropped as same fact: {len(same)}: {' '.join(same)} | kept as different fact: "
              f"{sum(v == 'different' for v in j.values())} | flagged without a current verdict: {len(open_)}: {' '.join(open_)}")
        return
    ids = sorted({p.split(":")[0] for p in pairs})
    _set_status({i: "dropped" for i in ids})
    print(f"dropped for remaining overlap: {len(ids)}: {' '.join(ids)}")


def merge_bv4() -> int:
    chunks = benchmark.load_jsonl(benchmark.CHUNKS)
    st, idmap = _status(), {}
    new = [q for q in _drafts("holdout") if st.get(q["id"]) in ("agreed", "adjudicated")]
    random.Random(SEED).shuffle(new)  # triage 11b: final ids do not follow batch (document, category) order
    for n, q in enumerate(new, 1):
        idmap[q["id"]] = f"ho4-{n:03d}"
        q["id"] = idmap[q["id"]]
        q["relevant_chunk_ids"] = benchmark.resolve_chunk_ids(q, chunks)
    (WORK / "idmap.json").write_text(json.dumps(idmap, sort_keys=True, indent=1) + "\n", "utf-8")
    errs = benchmark.validate(new, chunks, full_set=False) + benchmark.bv2_problems(new, chunks)
    _save(benchmark.HOLDOUT_V3, new)
    cats = {}
    for q in new:
        cats[q["category"]] = cats.get(q["category"], 0) + 1
    plan_n = {}
    for b in json.loads((WORK / "plan.json").read_text("utf-8")):
        if not b.get("spare"):
            for c, n in b["quotas"].items():
                plan_n[c] = plan_n.get(c, 0) + n
    used = {(r["doc_id"], r["section_index"]) for q in _v1() for r in q["relevant"]}
    devsec = sorted(q["id"] for q in new if q["answerability"] == "answerable"
                    and any((r["doc_id"], r["section_index"]) in used for r in q["relevant"]))
    print(f"{benchmark.HOLDOUT_V3.name}: {len(new)} questions, {len(errs)} errors")
    print("per category (merged / planned):", {c: f"{cats.get(c, 0)}/{plan_n.get(c, 0)}" for c in sorted(set(cats) | set(plan_n))})
    print("evidence overlap with v2 dev:", len(_overlap_pairs(new)), "| doc_form notes:",
          sum("doc_form:" in q["notes"] for q in new), f"| answerable with a dev-used section: {len(devsec)} {' '.join(devsec)}")
    for e in errs:
        print("  " + e.split(":")[0])
    return 1 if errs else 0


def _lang(q: dict) -> str:
    return next((n[5:] for n in q["notes"].split() if n.startswith("lang:")), "?")


def lexical_overlap(qs: list[dict], chunks: list[dict]) -> dict:
    """Benchmark-5 item 2: per language the mean share of a question's retrieval tokens that occur verbatim among the tokens of
    its evidence chunks. Numbers only."""
    text = {c["chunk_id"]: set(tokenizer.tokenize(c["text"])) for c in chunks}
    by: dict[str, list[float]] = {}
    for q in qs:
        toks, ev = tokenizer.tokenize(q["question"]), set().union(*(text[i] for i in q["relevant_chunk_ids"]))
        if toks:
            by.setdefault(_lang(q), []).append(sum(t in ev for t in toks) / len(toks))
    return {lang: {"n": len(v), "mean": round(sum(v) / len(v), 3)} for lang, v in sorted(by.items())}


def merge_bv5(which: str) -> int:
    """Benchmark-5: `merge dev` writes the English dev file, `merge holdout` holdout_v4 (run dev first). Seed-0 shuffle before
    numbering. Holdout output is ids and numbers only."""
    if which not in ("dev", "holdout"):
        raise SystemExit("bv5 merge needs the set: `merge dev` first, then `merge holdout`")
    chunks, status = benchmark.load_jsonl(benchmark.CHUNKS), _status()
    batches = [b for b in json.loads((WORK / "plan.json").read_text("utf-8")) if b["set"] == which]
    doc_of = {b["batch"]: b["doc"] for b in batches}
    new = [q for q in _drafts(which) if status.get(q["id"]) in ("agreed", "adjudicated")]
    random.Random(SEED).shuffle(new)  # ids do not follow batch (document, category) order
    idmap, cell = {}, []
    for n, q in enumerate(new, 1):
        cell.append((doc_of[q["id"].rsplit("-", 1)[0]], q["category"]))
        idmap[q["id"]] = f"{PREFIX[which]}-{n:03d}"
        q["id"] = idmap[q["id"]]
        q["relevant_chunk_ids"] = benchmark.resolve_chunk_ids(q, chunks)
    old = json.loads((WORK / "idmap.json").read_text("utf-8")) if (WORK / "idmap.json").exists() else {}
    (WORK / "idmap.json").write_text(json.dumps({**old, **idmap}, sort_keys=True, indent=1) + "\n", "utf-8")
    path = benchmark.BENCH_EN if which == "dev" else benchmark.HOLDOUT_V4
    errs = benchmark.validate(new, chunks, full_set=False) + benchmark.bv2_problems(new, chunks)
    _save(path, new)
    got, want = {}, {}
    for k in cell:
        got[k] = got.get(k, 0) + 1
    for b in batches:
        for c, n in b["quotas"].items():
            want[(b["doc"], c)] = want.get((b["doc"], c), 0) + n
    short = {f"{d}/{c}": f"{got.get((d, c), 0)}/{n}" for (d, c), n in sorted(want.items()) if got.get((d, c), 0) < n}
    print(f"{path.name}: {len(new)} questions (planned {sum(want.values())}), {len(errs)} errors")
    print("shortfall by document/category (merged/planned):", short or "none")
    langs = {lang: sum(_lang(q) == lang for q in new) for lang in ("zh", "en")}
    print("per document:", {d: sum(n for (x, _), n in got.items() if x == d) for d in sorted({d for d, _ in cell})},
          "| per language:", langs, "| English share:", round(langs["en"] / max(len(new), 1), 3))
    print("lexical overlap (mean share of question tokens found verbatim in the evidence chunk):", lexical_overlap(new, chunks))
    df = sum("doc_form:" in q["notes"] for q in new)
    if which == "holdout":
        used = {(r["doc_id"], r["section_index"]) for q in _ref("holdout") for r in q["relevant"]}
        devsec = sum(any((r["doc_id"], r["section_index"]) in used for r in q["relevant"]) for q in new)
        print(f"CANopen share {round(sum(d == 'canopen' for d, _ in cell) / max(len(new), 1), 3)}, "
              f"technical_identifier {sum(c == 'technical_identifier' for _, c in cell)}, doc_form notes {df} "
              f"(share {round(df / max(len(new), 1), 3)}, item 1 wants >= {BV5_DOC_FORM_SHARE})")
        print(f"evidence overlap with v2 dev and en dev: {len(_overlap_pairs(new, 'holdout'))} | "
              f"questions with a section v2 dev or en dev uses: {devsec} (reported, not a failure)")
    else:
        print("evidence overlap with v2 dev:", len(_overlap_pairs(new, "dev")), "| doc_form notes:", df)
    for e in errs:
        print("  " + (e.split(":")[0] if which == "holdout" else e))
    return 1 if errs else 0


def merge_bv6(which: str) -> int:
    """Benchmark-6: `merge holdout` writes holdout_v5 (seed-0 shuffle before numbering, ids ho6-NNN) and the count table
    v5_expect.json in the work directory (by ref x language x expected_gate x doc; its counts only may later be copied into code
    as V5_EXPECT). Output is ids and numbers only."""
    if which != "holdout":
        raise SystemExit(f"{STAGE} merge needs the set: `merge holdout`")
    chunks, status = benchmark.load_jsonl(benchmark.CHUNKS), _status()
    plan_b = {b["batch"]: b for b in json.loads((WORK / "plan.json").read_text("utf-8")) if b["set"] == "holdout"}
    new = [q for q in _drafts("holdout") if status.get(q["id"]) in ("agreed", "adjudicated")]
    if STAGE == "bv7":  # every unsupported batch needs a neardup marker for its current rows (LLM-1 item 7)
        mp = WORK / "neardup_done.json"
        done = json.loads(mp.read_text("utf-8")) if mp.exists() else {}
        miss = sorted(b for b, r in plan_b.items() if r["kind"] == "nonanswerable" and done.get(b) != _batch_hash(b))
        if miss:
            raise SystemExit(f"bv7 merge refused: {len(miss)} unsupported batches without a current neardup check "
                             f"(`apply <batch> neardup`): {' '.join(miss)}")
    if STAGE == "bv7":  # every flagged row needs a current "different fact" verdict (same-fact rows are dropped first)
        open_ = sorted(i for i, v in _judged(_overlap_pairs(new, "holdout"), new).items() if v != "different")
        if open_:
            raise SystemExit(f"bv7 merge refused: {len(open_)} overlap-flagged rows without a current 'different fact' verdict "
                             f"(judge them in samefact, then drop_overlap): {' '.join(open_)}")
    random.Random(SEED).shuffle(new)  # ids do not follow batch (document, ref) order
    idmap, cell = {}, []
    for n, q in enumerate(new, 1):
        b = plan_b[q["id"].rsplit("-", 1)[0]]
        cell.append((b["doc"], b["ref"] or "-", q["category"]))
        idmap[q["id"]] = f"{PREFIX['holdout']}-{n:03d}"
        q["id"] = idmap[q["id"]]
        q["relevant_chunk_ids"] = benchmark.resolve_chunk_ids(q, chunks)
    old = json.loads((WORK / "idmap.json").read_text("utf-8")) if (WORK / "idmap.json").exists() else {}
    (WORK / "idmap.json").write_text(json.dumps({**old, **idmap}, sort_keys=True, indent=1) + "\n", "utf-8")
    capp, per = cap_problems(new)
    errs = benchmark.validate(new, chunks, full_set=False) + benchmark.bv2_problems(new, chunks) + bv6_problems(new) + capp
    v7 = STAGE == "bv7"
    out_path, expect = (HOLDOUT_V6, "v6_expect.json") if v7 else (HOLDOUT_V5, "v5_expect.json")
    _save(out_path, new)
    table = {}
    for q, (doc, ref, _) in zip(new, cell):
        k = f"{ref}|{_lang(q)}|{q['expected_gate']}|{doc}"
        table[k] = table.get(k, 0) + 1
    (WORK / expect).write_text(json.dumps({"total": len(new), "cells": dict(sorted(table.items()))},
                                                    ensure_ascii=False, indent=1) + "\n", "utf-8")
    got, want = {}, {}
    for k in cell:
        got[k] = got.get(k, 0) + 1
    for b in plan_b.values():
        for c, n in b["quotas"].items():
            want[(b["doc"], b["ref"] or "-", c)] = want.get((b["doc"], b["ref"] or "-", c), 0) + n
    short = {"/".join(k): f"{got.get(k, 0)}/{n}" for k, n in sorted(want.items()) if got.get(k, 0) < n}
    print(f"{out_path.name}: {len(new)} questions (planned {sum(want.values())}), {len(errs)} errors")
    print("shortfall by document/ref/category (merged/planned):", short or "none")
    by = {}
    for q, (_, ref, _) in zip(new, cell):
        k = (ref, _lang(q), q["expected_gate"])
        by[k] = by.get(k, 0) + 1
    print("by ref x language x expected_gate:", {" ".join(k): n for k, n in sorted(by.items())})
    print("per document:", {d: sum(n for (x, _, _), n in got.items() if x == d) for d in sorted({d for d, _, _ in cell})},
          "| max questions per PJI section:", max(per.values(), default=0), f"(cap {BV6_PJI_CAP}; sections at the cap "
          f"{sum(v >= BV6_PJI_CAP for v in per.values())} of {len(per)})")
    print("lexical overlap (mean share of question tokens found verbatim in the evidence chunk):", lexical_overlap(
        [q for q in new if q["relevant_chunk_ids"]], chunks))
    used = {(r["doc_id"], r["section_index"]) for q in _ref("holdout") for r in q["relevant"]}
    print(("evidence overlap (every question vs v2 dev + en dev + dev_v5 and inside v6): " if v7 else
           "evidence overlap (CANopen / MIT / cross / unsupported vs v2 dev + en dev, PJI refs inside v5): ") +
          f"{len(_overlap_pairs(new, 'holdout'))} | questions with a section {'a dev set' if v7 else 'v2 dev or en dev'} uses: "
          f"{sum(any((r['doc_id'], r['section_index']) in used for r in q['relevant']) for q in new)} (reported, not a failure)")
    for e in errs:
        print("  " + e.split(":")[0])
    return 1 if errs else 0


def brief(name: str) -> None:
    """The batch's language rule, to paste into its writer brief (Benchmark-5 item 2)."""
    b = _batch(name)
    print(f"{name}: language {b['lang']}; roles {' / '.join(b['roles'])}; doc_form asked {b['doc_form']}\n{b['phrasing']}")


def merge(which: str = "") -> int:
    if STAGE in ("bv6", "bv7"):
        return merge_bv6(which)
    if STAGE == "bv5":
        return merge_bv5(which)
    if STAGE == "bv4":
        return merge_bv4()
    chunks = benchmark.load_jsonl(benchmark.CHUNKS)
    st = _status()
    idmap, out = {}, {}
    for s in ("dev", "holdout"):
        new = [q for q in _drafts(s) if st.get(q["id"]) in ("agreed", "adjudicated")]
        for n, q in enumerate(new, 1):
            idmap[q["id"]] = f"{PREFIX[s]}-{n:03d}"
            q["id"] = idmap[q["id"]]
            q["relevant_chunk_ids"] = benchmark.resolve_chunk_ids(q, chunks)
        out[s] = (_v1() if s == "dev" else []) + new
    (WORK / "idmap.json").write_text(json.dumps(idmap, sort_keys=True, indent=1) + "\n", "utf-8")
    rc = 0
    for s, path in (("dev", benchmark.BENCH_V2), ("holdout", benchmark.HOLDOUT_V2)):
        qs = out[s]
        errs = benchmark.validate(qs, chunks, full_set=s == "dev") + benchmark.bv2_problems(qs, chunks)
        _save(path, qs)
        cats = {}
        for q in qs:
            cats[q["category"]] = cats.get(q["category"], 0) + 1
        print(f"{path.name}: {len(qs)} questions, {len(errs)} errors; {dict(sorted(cats.items()))}")
        for e in errs:
            print("  " + (e.split(":")[0] if s == "holdout" else e))
        rc |= bool(errs)
    return rc


def sample() -> None:
    st, idmap = _status(), json.loads((WORK / "idmap.json").read_text("utf-8"))
    rng = random.Random(SEED)
    pick = {}
    for s, n_agreed, n_adj in ((("holdout", 14, 6),) if STAGE == "bv4" else (("dev", 7, 3), ("holdout", 13, 7))):
        ids = sorted(i for i in idmap if i.startswith(PREFIX[s]))
        ag = [i for i in ids if st.get(i) == "agreed"]
        ad = [i for i in ids if st.get(i) == "adjudicated"]
        pick[s] = sorted(rng.sample(ag, min(n_agreed, len(ag))) + rng.sample(ad, min(n_adj, len(ad))))
        if STAGE == "bv4":  # triage 8: plus 4 ambiguous and 4 unsupported, drawn after the 20
            cat = {q["id"]: q["category"] for q in _drafts("holdout")}
            for c in ("ambiguous", "unsupported"):
                pool = sorted(i for i in ids if cat.get(i) == c and i not in pick[s] and st.get(i) in ("agreed", "adjudicated"))
                pick[s] = sorted(pick[s] + rng.sample(pool, min(4, len(pool))))
    unsettled = sorted(i for i, v in st.items() if v == "unsettled")
    (WORK / "sample.json").write_text(json.dumps({"pick": pick, "unsettled": unsettled}, indent=1) + "\n", "utf-8")
    print("sample: " + ", ".join(f"{s} {len(v)}" for s, v in pick.items()) + f"; unsettled {len(unsettled)}")


def _sheet_rows(ids: list[str], rows: dict, st: dict) -> str:
    out = []
    for i in ids:
        q = rows[i]
        out += [f"### {q['id']} ({q['category']}, {q['expected_gate']}, {st.get(i)})", "", f"問題：{q['question']}",
                f"答案：{q['answer_key']}"]
        out += [f"- 出處 {r['doc_id']} s{r['section_index']} {r.get('section_title', '')}：`{r['evidence']}`"
                for r in q["relevant"]] or ["- 出處：無（文件沒有答案）"]
        out += ["- 判定：⬜ 正確　⬜ 錯誤（原因：　　）", ""]
    return "\n".join(out)


def sheet() -> None:
    """Operator sheet for the sample: dev part in reviews/, holdout part sealed outside the repository (item 9)."""
    smp, st = json.loads((WORK / "sample.json").read_text("utf-8")), _status()
    idmap = json.loads((WORK / "idmap.json").read_text("utf-8"))
    final = {idmap[k]: k for k in idmap}
    sheets = ((("holdout", WORK.parent / "2026-10-25-Benchmark4-operator-check-holdout.md", "Benchmark-4 保留題（封存）"),)
              if STAGE == "bv4" else
              (("dev", ROOT / "reviews" / "2026-10-24-BV2-operator-check.md", "開發題"),
               ("holdout", WORK.parent / "2026-10-24-BV2-operator-check-holdout.md", "保留題（封存）")))
    for s, path, title in sheets:
        src = benchmark.HOLDOUT_V3 if STAGE == "bv4" else (benchmark.BENCH_V2 if s == "dev" else benchmark.HOLDOUT_V2)
        rows = {final[q["id"]]: q for q in benchmark.load_jsonl(src)
                if q["id"] in final}
        head = [f"# {'Benchmark-4' if STAGE == 'bv4' else 'BV2'} 抽查：{title}", "", "每題看三件事：問題看得懂、答案對、出處真的有寫這個答案。", ""]
        body = _sheet_rows(smp["pick"][s], rows, st)
        drafts = {q["id"]: q for q in _drafts(s)}  # unsettled questions are not merged; read them from the drafts
        open_ids = [i for i in smp["unsettled"] if i in drafts]
        if open_ids:
            body += "\n\n## 代理裁決不了的題目\n\n" + _sheet_rows(open_ids, drafts, st)
        path.write_text("\n".join(head) + body + "\n", "utf-8")
        print(f"{s} sheet: {len(smp['pick'][s])} questions -> {path}")


def main() -> int:
    args = sys.argv[1:]
    if args[:1] == ["--stage"]:
        configure(args[1])
        args = args[2:]
    cmd, *rest = args or ["-h"]
    fn = {"plan": plan, "check": check, "strip": strip, "compare": compare, "apply": apply, "overlap": overlap,
          "merge": merge, "sample": sample,
          "drop_overlap": drop_overlap, "sheet": sheet,
          "pending": pending, "reset_samefact": reset_samefact,
          "drop_pending": drop_pending, "brief": brief}.get(cmd)
    if STAGE == "bv5" and cmd in ("sample", "sheet"):
        raise SystemExit("Benchmark-5 item 4: the operator sample is skipped")
    if STAGE == "bv6" and cmd in ("sample", "sheet"):
        raise SystemExit("Benchmark-6: sample / sheet stay refused here (as for bv5), but Filter-2 item 5 says the operator sheet goes to "
                         "the sealed directory: spec and code differ, the operator decides (skip it, or write a bv6 sheet)")
    if STAGE == "bv7" and cmd in ("sample", "sheet"):
        raise SystemExit("Benchmark-7: no operator sample / sheet (operator judges results only, as Filter-2 acceptance point 10)")
    if fn is None:
        print(__doc__)
        return 2
    return fn(*rest) or 0


if __name__ == "__main__":
    sys.exit(main())
