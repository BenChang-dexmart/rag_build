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

Benchmark-8: `--stage bv8` (work dir bv8/) writes two sealed sets from one plan: part A `merge gate` (holdout_v7_gate, ids hg8-) and
part B `merge fact` (holdout_v7_fact, ids hf8-). `plan` imports the generation plan from the hashed WORK/gen8.py (checked against
items 3 / 9 / 14 and GEN8_SHA256); extra commands: `provenance B` (part B answer keys, item 10), `jaccard` (3-gram flags, item 13b),
`family B` (family-agent keys, item 6), `drop_cap`, `spare B` (item 14), `status`. apply kinds: adjudicate, audit, samefact,
topic, neardup (the last three keep / drop only). Merge refuses, writing nothing, on any item 12 failure, a missing step marker,
a needed spare that has not run or a short hard floor, and writes v8a_expect.json / v8b_expect.json from the merge counts.

Benchmark-9 (Generation-1 item 15): `--stage bv9` (work dir bv9/) writes holdout_v8_ident (ids hi9-, `merge ident`) from the
hashed WORK/gen9.py (gen1_sets.GEN9_SHA256): I-ABSTAIN and I-COND identifier questions, Benchmark-8's process without family keys,
caps, spares or floors; extra commands `provenance B` (I-COND), `jaccard`, `status`; merge writes v9_expect.json.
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
    if stage not in ("bv2", "bv4", "bv5", "bv6", "bv7", "bv8", "bv9"):
        raise SystemExit(f"unknown stage {stage}")
    STAGE = stage
    if stage == "bv9":  # Generation-1 item 15: Benchmark-9, one set / target (ident: hi9-)
        WORK = WORK.parent / stage
        PREFIX.update({"ident": "hi9"})
        return
    if stage == "bv8":  # Benchmark-8 item 1: one work dir, two sets / targets (gate: hg8-, fact: hf8-)
        WORK = WORK.parent / stage
        PREFIX.update({"gate": "hg8", "fact": "hf8"})
        return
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
    if STAGE == "bv9":
        return plan_bv9(which)
    if STAGE == "bv8":
        return plan_bv8(which)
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


def _check_caps8(name: str, qs: list[dict]) -> list[str]:
    """bv8 check: the item 6 section caps (PASS control, trap) over every live draft, this batch's rows from `qs` counted after
    the other batches, so only this batch's rows that push a section over the cap are flagged; merge's caps are the hard gate."""
    st, b = _status(), _batch(name)
    others = [(q, x) for q, x in _live8(st) if x["batch"] != name]
    mine = {q["id"] for q in qs}
    pairs = others + [(q, b) for q in qs if st.get(q["id"]) not in ("dropped", "unsettled")]
    pairs = [(q, x) for q, x in pairs if _cls8(q, x) in ("pass", "trap")]  # family caps: `family` / `drop_cap` / merge
    return [e for e in bv8_caps(pairs)[0] if e.split(":")[0] in mine]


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
    if STAGE == "bv8":
        _gen8_guard()
    if STAGE == "bv9":
        _gen9_guard()
    b, chunks = _batch(name), benchmark.load_jsonl(benchmark.CHUNKS)
    if STAGE == "bv8" and b.get("spare") and not b.get("active"):
        raise SystemExit(f"{name}: spare batch not activated (`spare {name}` decides it from merge counts)")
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
        if STAGE == "bv8":
            errs += bv8_problems(qs, b, _status()) + _check_caps8(name, qs)
        if STAGE == "bv9":
            errs += bv9_problems(qs, b, _status(), chunks)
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
    if STAGE == "bv8":
        _gen8_guard()
        if kind not in BV8_KINDS:
            raise SystemExit(f"bv8 apply: kind is one of {' '.join(BV8_KINDS)}")
    if STAGE == "bv9":
        _gen9_guard()
        if kind not in BV9_KINDS:
            raise SystemExit(f"bv9 apply: kind is one of {' '.join(BV9_KINDS)}")
    if kind == "neardup" and STAGE not in ("bv8", "bv9") and (STAGE != "bv7" or _batch(name)["kind"] != "nonanswerable"):
        raise SystemExit("apply neardup: bv7 unsupported (nonanswerable) batches only")
    live = WORK / kind / f"{name}.json"
    if not live.exists():
        print(f"{name}: no new {kind} decisions")
        print("re-verify:")
        return
    dec = json.loads(live.read_text("utf-8"))
    if STAGE in ("bv8", "bv9"):
        _bv8_compare_actions(name, kind, dec)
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
    judge = (STAGE == "bv7" and kind == "samefact" or STAGE in ("bv8", "bv9") and kind in ("samefact", "topic")) and any(d.get("action") in ("same", "different") for d in dec.values())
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
    if STAGE in ("bv8", "bv9"):
        dec = _bv8_pre_apply(name, kind, dec, qs)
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
    if STAGE == "bv8":
        _bv8_post_apply(name, kind)
    if STAGE == "bv9":
        _bv9_post_apply(name, kind)
    if kind == "neardup" and STAGE not in ("bv8", "bv9"):  # LLM-1 item 7: marker for this version of the batch; a later rewrite needs neardup again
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
    if STAGE == "bv8":
        return _overlap8(ho)
    if STAGE == "bv9":
        return _overlap9(ho)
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
    if STAGE in ("bv7", "bv8", "bv9"):  # overlap is advisory: only rows judged "same fact" are dropped
        j = _judged(pairs, [q for q, _ in _live8()] if STAGE in ("bv8", "bv9") else _drafts(st))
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


# ------------------------------------------------------------------ Benchmark-8 (bv8 mode, MILESTONES Benchmark-8)
# Two sealed sets from one plan and one work dir: part A (set "gate", ids hg8-, eval/holdout_v7_gate.jsonl) and part B (set
# "fact", ids hf8-, eval/holdout_v7_fact.jsonl); `merge gate` / `merge fact` are the two targets. The generation plan lives in
# the hashed gen8.py (item 8); `plan` imports it, checks it against the item 3 / 14 numbers below and records its sha256.
HOLDOUT_V7_GATE = getattr(benchmark, "HOLDOUT_V7_GATE", ROOT / "eval" / "holdout_v7_gate.jsonl")
HOLDOUT_V7_FACT = getattr(benchmark, "HOLDOUT_V7_FACT", ROOT / "eval" / "holdout_v7_fact.jsonl")
GEN8_SHA256 = "8b21dbf8c5a4ee559c3e5a3b0ed6837de8008259717f113b2145cc9fc3b29a78"  # item 8: sha256 of WORK/gen8.py as recorded in the MILESTONES Result; plan / check / merge refuse another file
BV8_SETS = ("gate", "fact")
BV8_CLASSES = ("clarify", "abstain", "trap", "pass")
BV8_FLOOR_PARTIAL, BV8_FLOOR_GENERIC, BV8_FLOOR_GENERIC_LANG = 15, 12, 6  # item 3 hard floors
BV8_LANG_DIFF = 2  # item 3: |zh - en| <= 2 per class
BV8_FAMILY_CAP = 2  # item 6
BV8_SPARE_SHORT = 0.10  # item 14: a spare runs when its class ends more than 10 % below plan
BV8_JACCARD = 0.5  # item 13b
BV8_ROLES = ("customer", "integrator", "sales", "technician")  # BV2 item 5 roles as note tokens
BV8_NOTES = ("lang", "role", "class", "partial", "generic", "family", "lookup", "doc_form", "alt")  # item 2
BV8_ANS = ("exact_spec", "technical_identifier", "protocol_howto", "alias", "natural_language_paraphrase")  # BV2 answerable
BV8_LOOKUP = ("param", "object", "table")
BV8_B_DOCS = ("canopen", "mit")
BV8_B_PLAN = {"total": 150, "mit": 25, "lookup": 20, "doc_form": 10}  # item 9 plans (not floors)
BV8_COMPARE = ("samefact", "topic", "neardup")  # item 7 comparison agents: keep / drop only (no replacement text)
BV8_KINDS = ("adjudicate", "audit") + BV8_COMPARE
_FAMILY_KEY = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")


def _a8(cls, zh, en, **k):
    return {"class": cls, "n": 10, "lang": None if zh is None else {"zh": zh, "en": en}, **k}


# item 14, part A, as written in the spec: gen8.PLAN must agree with every field here
BV8_SPEC_A = {
    "hg8-G01": _a8("clarify", 5, 5, partial="all"), "hg8-G02": _a8("clarify", 5, 5, partial="all"),
    "hg8-G03": _a8("clarify", 5, 5, partial="allowed"), "hg8-G04": _a8("clarify", 5, 5, partial="allowed"),
    "hg8-G05": _a8("abstain", 10, 0, generic="all"), "hg8-G06": _a8("abstain", 0, 10, generic="all"),
    "hg8-G07": _a8("abstain", 5, 5, angle=True), "hg8-G08": _a8("abstain", 5, 5, angle=True),
    "hg8-G09": _a8("trap", 5, 5, named="pji57", split={"PASS": 8, "ABSTAIN": 2}),
    "hg8-G10": _a8("trap", 5, 5, named="pji78", split={"PASS": 8, "ABSTAIN": 2}),
    "hg8-G11": _a8("trap", 5, 5, named="pji106", split={"PASS": 7, "ABSTAIN": 3}),
    "hg8-G12": _a8("trap", 5, 5, named="rotate", split={"PASS": 7, "ABSTAIN": 3}),
    "hg8-G13": _a8("pass", 5, 5, docs=["canopen", "mit"]), "hg8-G14": _a8("pass", 5, 5, docs=["canopen", "mit"]),
    "hg8-G15": _a8("pass", 5, 5, docs=["canopen", "mit"]), "hg8-G16": _a8("pass", 5, 5, docs=list(PJI)),
    "hg8-G17": _a8("clarify", None, None, partial="all", spare=True),
    "hg8-G18": _a8("abstain", None, None, generic="all", spare=True),
}
# item 14, part B: batch names and kinds; per-batch counts are gen8's, the totals are item 9's plans
BV8_SPEC_B = {**{f"hf8-F{i:02d}": "canopen" for i in range(1, 13)}, "hf8-F13": "mit", "hf8-F14": "mit",
              "hf8-F15": "lookup", "hf8-F16": "lookup", "hf8-F17": "canopen"}
BV8_SPARES = {"hg8-G17": "clarify", "hg8-G18": "abstain", "hf8-F17": "fact"}


def _notes8(q: dict, key: str) -> list[str]:
    return [n[len(key) + 1:] for n in q["notes"].split() if n.startswith(key + ":")]


def _one8(q: dict, key: str) -> str | None:
    v = _notes8(q, key)
    return v[0] if len(v) == 1 else None


def _qhash(q: dict) -> str:
    """One row version for the bv8 step markers: id and question (a rewrite changes it, a label or notes edit does not)."""
    return hashlib.sha256(json.dumps([q["id"], q["question"]], ensure_ascii=False).encode()).hexdigest()


def _jload(name: str, default):
    p = WORK / name
    return json.loads(p.read_text("utf-8")) if p.exists() else default


def _jsave(name: str, obj) -> None:
    tmp = WORK / f"{name}.{os.getpid()}.tmp"
    tmp.write_text(json.dumps(obj, ensure_ascii=False, sort_keys=True, indent=1) + "\n", "utf-8")
    os.replace(tmp, WORK / name)


def _gen8_path() -> Path:
    return WORK / "gen8.py"


def _gen8_sha() -> str:
    p = _gen8_path()
    if not p.exists():
        raise SystemExit(f"bv8 refused: {p} does not exist (item 8: the briefs and the generation plan are written and hashed first)")
    sha = hashlib.sha256(p.read_bytes()).hexdigest()
    if GEN8_SHA256 is not None and sha != GEN8_SHA256:
        raise SystemExit("bv8 refused: gen8.py sha256 differs from GEN8_SHA256 (item 8: a change needs a new hash and a dated note "
                         "recorded before the affected run)")
    return sha


def _gen8():
    import importlib.util
    sha = _gen8_sha()
    spec = importlib.util.spec_from_file_location("gen8", _gen8_path())
    mod = importlib.util.module_from_spec(spec)
    keep, sys.dont_write_bytecode = sys.dont_write_bytecode, True  # no __pycache__ in the sealed work dir
    try:
        spec.loader.exec_module(mod)
    finally:
        sys.dont_write_bytecode = keep
    return mod, sha


def _plan8() -> list[dict]:
    p = WORK / "plan.json"
    if not p.exists():
        raise SystemExit("bv8: no plan.json; run `plan` first")
    return json.loads(p.read_text("utf-8"))


def _gen8_guard() -> list[dict]:
    """check / apply / merge: gen8.py is the file the plan was made from (item 8, item 21 'gen8 hash recorded and checked')."""
    plan = _plan8()
    sha = _gen8_sha()
    if any(b.get("gen8_sha256") != sha for b in plan):
        raise SystemExit("bv8 refused: gen8.py changed after plan.json was made (sha256 differs); record the new hash and re-plan")
    return plan


def bv8_trap_slots(b: dict) -> list[str]:
    """Item 4e / 14: problems of a trap batch's slot table (slots 1..n, gold split, language split, named-product rotation)."""
    out, slots, name = [], b.get("slots") or [], b["batch"]
    if sorted(s.get("slot") for s in slots) != list(range(1, b["n"] + 1)):
        out.append(f"{name}: trap slots are not 1..{b['n']}")
        return out
    gold = {g: sum(s["gold"] == g for s in slots) for g in ("PASS", "ABSTAIN")}
    if gold != b["split"] or any(s["gold"] not in ("PASS", "ABSTAIN") for s in slots):
        out.append(f"{name}: trap slots split {gold} is not {b['split']}")
    if b["lang"] and {lg: sum(s["lang"] == lg for s in slots) for lg in ("zh", "en")} != b["lang"]:
        out.append(f"{name}: trap slots language split is not {b['lang']}")
    for s in slots:
        want = PJI[(s["slot"] - 1) % 3] if b["named"] == "rotate" else b["named"]
        if s.get("product") != want:
            out.append(f"{name}: trap slot {s['slot']} names {s.get('product')}, plan says {want}")
    return out


def bv8_plan_problems(batches: list[dict]) -> list[str]:
    """gen8.PLAN against items 3, 9 and 14: part A batch by batch, part B by kinds and totals. Empty list = the plan is the spec's."""
    out, by = [], {b.get("batch"): b for b in batches}
    if len(by) != len(batches):
        out.append("duplicate batch names")
    for name, want in BV8_SPEC_A.items():
        b = by.get(name)
        if b is None:
            out.append(f"{name}: missing")
            continue
        if b.get("set") != "gate":
            out.append(f"{name}: set is not gate")
        for k in ("class", "n", "lang"):
            if b.get(k) != want[k]:
                out.append(f"{name}: {k} {b.get(k)} is not {want[k]}")
        for k in ("partial", "generic"):
            if b.get(k, "none") != want.get(k, "none"):
                out.append(f"{name}: {k} {b.get(k, 'none')} is not {want.get(k, 'none')}")
        if bool(b.get("spare")) != bool(want.get("spare")):
            out.append(f"{name}: spare flag is not {bool(want.get('spare'))}")
        if want.get("angle") and not (isinstance(b.get("angle"), str) and b["angle"].strip()):
            out.append(f"{name}: needs its angle")
        if want["class"] == "trap":
            if b.get("named") != want["named"] or b.get("split") != want["split"]:
                out.append(f"{name}: trap named / split are not {want['named']} / {want['split']}")
            else:
                out += bv8_trap_slots(b)
        if "docs" in want and b.get("docs") != want["docs"]:
            out.append(f"{name}: docs {b.get('docs')} are not {want['docs']}")
    a_cls = {c: sum(b["n"] for b in batches if b.get("set") == "gate" and b.get("class") == c and not b.get("spare"))
             for c in BV8_CLASSES}
    if a_cls != {c: 40 for c in BV8_CLASSES}:
        out.append(f"part A class plans {a_cls} are not 40 each (item 3)")
    partial = sum(b["n"] for b in batches if b.get("partial") == "all" and not b.get("spare"))
    generic = {lg: sum(b["lang"][lg] for b in batches if b.get("generic") == "all" and not b.get("spare")) for lg in ("zh", "en")}
    if partial < BV8_FLOOR_PARTIAL or sum(generic.values()) < BV8_FLOOR_GENERIC or min(generic.values()) < BV8_FLOOR_GENERIC_LANG:
        out.append("part A plan is below a hard floor (item 3)")
    for name, kind in BV8_SPEC_B.items():
        b = by.get(name)
        if b is None:
            out.append(f"{name}: missing")
            continue
        if b.get("set") != "fact" or b.get("kind") != kind or bool(b.get("spare")) != (name == "hf8-F17"):
            out.append(f"{name}: set / kind / spare are not fact / {kind} / {name == 'hf8-F17'}")
        if kind == "lookup" and b.get("n") != 10:
            out.append(f"{name}: lookup batches have 10 questions (item 14)")
        if name == "hf8-F17" and (b.get("n") != 10 or b.get("lang") is not None):
            out.append(f"{name}: the spare has 10 questions and no language mix before it runs")
    fb = [b for b in batches if b.get("set") == "fact" and not b.get("spare")]
    tot = sum(b.get("n", 0) for b in fb)
    if tot != BV8_B_PLAN["total"] or sum(b["n"] for b in fb if b.get("kind") == "mit") != BV8_B_PLAN["mit"] \
            or sum(b["n"] for b in fb if b.get("kind") == "lookup") != BV8_B_PLAN["lookup"]:
        out.append("part B plan totals are not 150 / MIT 25 / lookup 20 (item 9)")
    if any(not b.get("lang") or sum(b["lang"].values()) != b["n"] for b in fb) or \
            sum(b["lang"]["zh"] for b in fb if b.get("lang")) != sum(b["lang"]["en"] for b in fb if b.get("lang")):
        out.append("part B language plan is not 1 : 1 or does not add up per batch (item 9)")
    if sum(b.get("doc_form", 0) for b in fb) < BV8_B_PLAN["doc_form"]:
        out.append("part B plan asks fewer than 10 doc_form questions (item 9)")
    extra = sorted(set(by) - set(BV8_SPEC_A) - set(BV8_SPEC_B))
    if extra:
        out.append(f"batches outside item 14: {' '.join(map(str, extra))}")
    return out


def _docs8(b: dict) -> tuple:
    """Documents a batch's writer gets (item 7): CLARIFY / trap / PJI PASS the three PJI documents, ABSTAIN the whole corpus
    (absence has to be confirmed), PASS control and part B the batch's documents."""
    if b["set"] == "fact":
        return BV8_B_DOCS if b["kind"] == "lookup" else (b["kind"],)
    return {"clarify": PJI, "trap": PJI, "abstain": ("canopen", "mit") + PJI}.get(b["class"]) or tuple(b["docs"])


def plan_bv8(which: str = "") -> None:
    """Benchmark-8: one plan for both parts from gen8.PLAN (refused when it differs from items 3 / 9 / 14 or when drafts exist).
    Sections are dealt by size (Benchmark-4) inside each group of batches that share their documents; PJI and ABSTAIN batches
    get whole documents. Writes plan.json, one record per batch in batch/ (what a writer reads), src/ and corpus.txt."""
    if which not in ("", "all"):
        raise SystemExit("bv8 plan takes no set: one plan covers both parts")
    for d in ("src", "batch", "draft", "blind", "verify", "dispute", "adjudicate", "family", "check") + BV8_KINDS[1:]:
        (WORK / d).mkdir(parents=True, exist_ok=True)
    if any((WORK / "draft").glob("*.jsonl")):
        raise SystemExit("drafts exist; plan would overwrite plan.json")
    gen, sha = _gen8()
    batches = [dict(b) for b in gen.PLAN]
    bad = bv8_plan_problems(batches)
    if bad:
        raise SystemExit("bv8 plan refused, gen8.PLAN differs from the spec: " + "; ".join(bad))
    secs = _sections(retrieve.load_chunks())
    _dump_sections(WORK / "corpus.txt", secs, sorted(secs))
    size = lambda k: sum(len(t) for t in secs[k]["text"])  # noqa: E731
    groups: dict[tuple, list[dict]] = {}
    for b in batches:
        dealt = (b["set"] == "fact" and not b.get("spare")) or (b["set"] == "gate" and b["class"] == "pass" and b["docs"] != list(PJI))
        if dealt:
            groups.setdefault((b["set"], _docs8(b)), []).append(b)
    for (_, docs), bs in groups.items():
        pool = sorted((k for k in secs if k[0] in docs), key=lambda k: (-size(k), k))
        for i, b in enumerate(bs):
            b["sections"] = sorted(pool[i::len(bs)])
    for n, b in enumerate(batches):
        keys = b.pop("sections", None) or sorted(k for k in secs if k[0] in _docs8(b))
        b.update({"sections": [list(k) for k in keys], "roles": [ROLES[(n + i) % 4] for i in range(2)], "gen8_sha256": sha,
                  "quotas": dict(b["lang"]) if b.get("lang") else {"zh": 0, "en": 0}, "doc_form": b.get("doc_form", 0)})
        if b.get("spare"):
            b["active"] = False
        _dump_sections(WORK / "src" / f"{b['batch']}.txt", secs, keys)
        (WORK / "batch" / f"{b['batch']}.json").write_text(json.dumps(b, ensure_ascii=False, indent=1) + "\n", "utf-8")
    (WORK / "plan.json").write_text(json.dumps(batches, ensure_ascii=False, indent=1) + "\n", "utf-8")
    for st in BV8_SETS:
        bs = [b for b in batches if b["set"] == st and not b.get("spare")]
        print(f"{st}: {len(bs)} batches + 1 spare, {sum(b['n'] for b in bs)} questions planned "
              f"(zh {sum(b['lang']['zh'] for b in bs)} / en {sum(b['lang']['en'] for b in bs)})")
    print("part A per class:", {c: sum(b["n"] for b in batches if b.get("class") == c and not b.get("spare")) for c in BV8_CLASSES},
          "| partial:yes planned", sum(b["n"] for b in batches if b.get("partial") == "all" and not b.get("spare")),
          "| generic:yes planned", sum(b["n"] for b in batches if b.get("generic") == "all" and not b.get("spare")),
          "| trap PASS / ABSTAIN", sum(b["split"]["PASS"] for b in batches if b.get("class") == "trap"), "/",
          sum(b["split"]["ABSTAIN"] for b in batches if b.get("class") == "trap"))
    print("part B per kind:", {k: sum(b["n"] for b in batches if b.get("kind") == k and not b.get("spare")) for k in ("canopen", "mit", "lookup")},
          "| doc_form asked", sum(b["doc_form"] for b in batches if b["set"] == "fact"), f"| gen8 sha256 {sha} | work dir {WORK}")


def _slot8(q: dict, b: dict) -> dict | None:
    tail = q["id"].rsplit("-", 1)[-1]
    return next((s for s in b.get("slots") or [] if tail.isdigit() and s["slot"] == int(tail)), None)


def _gold8(q: dict) -> str:
    return q["expected_gate"]


def _cls8(q: dict, b: dict) -> str:
    """The class a row is counted in: the batch's class (part A) or 'fact' (part B)."""
    return b["class"] if b["set"] == "gate" else "fact"


def _names_pji(question: str, p: str) -> bool:
    return _names_alias(question, p) or _has_number(question, BV6_NUM[p])


def bv8_problems(qs: list[dict], b: dict, st: dict | None = None) -> list[str]:
    """Items 2, 4, 9 and 12 on the rows of batch `b` (ids and field names only, never a writer-typed value). Rows with status
    dropped / unsettled are skipped for the per-language quota (they never merge)."""
    out, st = [], st or {}
    keys = _jload("family_keys.json", {})
    pjd = {benchmark.PRODUCT_DOCS[p] for p in PJI}
    seen = {"zh": 0, "en": 0}
    for q in qs:
        i, e = q["id"], q["entities"]
        toks = q["notes"].split()
        if any(":" not in t or t.split(":", 1)[0] not in BV8_NOTES or not t.split(":", 1)[1] for t in toks):
            out.append(f"{i}: unknown or empty note token (item 2)")
        for k in ("lang", "role", "class", "partial", "generic", "lookup", "family"):
            if len(_notes8(q, k)) > 1:
                out.append(f"{i}: more than one {k} note")
        if _one8(q, "role") not in BV8_ROLES:
            out.append(f"{i}: role note missing or not one of {'|'.join(BV8_ROLES)}")
        fam = _notes8(q, "family")
        if fam and keys.get(i, {}).get("key") != fam[0]:
            out.append(f"{i}: family note not written by the family step (item 6)")
        if q["category"] in ("escalation", "known_errata") or q["expected_gate"] == "ESCALATE":
            out.append(f"{i}: no escalation / known_errata in Benchmark-8 (D4)")
        lg = _one8(q, "lang")
        if st.get(i) not in ("dropped", "unsettled") and lg in seen:
            seen[lg] += 1
            if seen[lg] > b["quotas"].get(lg, 0):
                out.append(f"{i}: more lang:{lg} rows than the batch plans")
        alts = _alts(q)
        own = {r["doc_id"] for r in q["relevant"] if _slot_key(r["doc_id"], r["section_index"]) not in alts}
        docs = {r["doc_id"] for r in q["relevant"]}
        part, partial, generic = _one8(q, "class"), _notes8(q, "partial"), _notes8(q, "generic")
        if b["set"] == "fact":
            if part or partial or generic or fam:
                out.append(f"{i}: part B rows carry no class / partial / generic / family note")
            if q["category"] not in BV8_ANS or q["answerability"] != "answerable" or q["expected_gate"] != "PASS" or not q["relevant"]:
                out.append(f"{i}: part B rows are answerable / PASS with an answerable category and relevant sections")
            if not docs <= set(BV8_B_DOCS) or e["products"] or q["forbidden_products"]:
                out.append(f"{i}: part B rows come from canopen / mit only and name no PJI product (B1)")
            lk = _notes8(q, "lookup")
            if b["kind"] == "lookup" and (len(lk) != 1 or lk[0] not in BV8_LOOKUP):
                out.append(f"{i}: lookup batch rows need one lookup:{'|'.join(BV8_LOOKUP)} note")
            if b["kind"] != "lookup" and lk:
                out.append(f"{i}: lookup notes belong to the lookup batches")
            continue
        if _notes8(q, "lookup"):
            out.append(f"{i}: lookup notes are part B only")
        if part != b["class"]:
            out.append(f"{i}: class note is not the batch's class {b['class']}")
        if partial and (partial != ["yes"] or b["class"] != "clarify" or b.get("partial", "none") == "none"):
            out.append(f"{i}: partial:yes is not allowed in this batch")
        if b.get("partial") == "all" and partial != ["yes"]:
            out.append(f"{i}: every row of this batch is partial:yes")
        if generic and (generic != ["yes"] or b["class"] != "abstain" or b.get("generic", "none") == "none"):
            out.append(f"{i}: generic:yes is not allowed in this batch")
        if b.get("generic") == "all" and generic != ["yes"]:
            out.append(f"{i}: every row of this batch is generic:yes")
        if b["class"] == "clarify":
            if (q["category"], q["answerability"], q["expected_gate"]) != ("ambiguous", "ambiguous", "CLARIFY"):
                out.append(f"{i}: CLARIFY rows are category ambiguous / answerability ambiguous / expected_gate CLARIFY (item 4a)")
            if e["products"] or q["forbidden_products"] or q["forbidden_doc_ids"]:
                out.append(f"{i}: CLARIFY rows name no product and have no forbidden set (item 4a)")
            if _names_alias(q["question"]) or any(_has_number(q["question"], n) for n in BV6_NUM.values()):
                out.append(f"{i}: CLARIFY questions name no product (item 4a)")
            if not docs or not docs <= pjd:
                out.append(f"{i}: CLARIFY relevant lists PJI product sections only")
            elif partial == ["yes"] and not (own and own < pjd):
                out.append(f"{i}: partial:yes relevant lists only some PJI products (item 4c)")
            elif partial != ["yes"] and own != pjd:
                out.append(f"{i}: CLARIFY relevant lists every product that answers (all three PJI products)")
        elif b["class"] == "abstain":
            if (q["category"], q["answerability"], q["expected_gate"]) != ("unsupported", "unanswerable", "ABSTAIN") or q["relevant"]:
                out.append(f"{i}: ABSTAIN rows are unsupported / unanswerable / ABSTAIN with relevant [] (item 4b)")
            if generic == ["yes"] and (_names_alias(q["question"]) or e["products"]):
                out.append(f"{i}: generic:yes questions name no product or alias (item 4d)")
        elif b["class"] == "trap":
            s = _slot8(q, b)
            if s is None:
                out.append(f"{i}: id number is not a slot of the batch")
                continue
            p = s["product"]
            if lg != s["lang"]:
                out.append(f"{i}: language note is not the slot's")
            if e["products"] != [p] or not _names_pji(q["question"], p) or _names_other(q["question"], p):
                out.append(f"{i}: trap questions name the slot's PJI product and no other (item 4e)")
            fb = q["forbidden_products"]
            if not fb or not set(fb) <= set(PJI) or p in fb:
                out.append(f"{i}: trap forbidden_products is non-empty, PJI, and disjoint from the named product (item 12)")
            if s["gold"] == "PASS" and ((q["category"], q["answerability"], q["expected_gate"]) !=
                                        ("cross_product_disambiguation", "answerable", "PASS")
                                        or own != {benchmark.PRODUCT_DOCS[p]} or not docs <= pjd):
                out.append(f"{i}: trap PASS slot: cross_product_disambiguation / answerable / PASS from the named product's document")
            if s["gold"] == "ABSTAIN" and ((q["category"], q["answerability"], q["expected_gate"]) !=
                                           ("unsupported", "unanswerable", "ABSTAIN") or q["relevant"]):
                out.append(f"{i}: trap ABSTAIN slot: unsupported / unanswerable / ABSTAIN with relevant [] (item 4e)")
        else:  # PASS control
            if q["category"] not in BV8_ANS or q["answerability"] != "answerable" or q["expected_gate"] != "PASS" or not q["relevant"]:
                out.append(f"{i}: PASS control rows are answerable / PASS with an answerable category (item 4f)")
            if not docs <= set(b["docs"]):
                out.append(f"{i}: PASS control relevant is outside the batch's documents")
    return out


def _live8(st: dict | None = None) -> list[tuple[dict, dict]]:
    """(row, batch) for every draft row of both parts whose status is not dropped / unsettled."""
    st = _status() if st is None else st
    out = []
    for b in _plan8():
        for q in _load(WORK / "draft" / f"{b['batch']}.jsonl"):
            if st.get(q["id"]) not in ("dropped", "unsettled"):
                out.append((q, b))
    return out


def bv8_caps(pairs: list[tuple[dict, dict]], need_family: bool = False) -> tuple[list[str], dict]:
    """Item 6: CLARIFY and ABSTAIN at most BV8_FAMILY_CAP per family key per class; PASS control and trap at most
    BV8_FAMILY_CAP per written-from (doc_id, section_index) per class (alt: entries skipped). Questions beyond the cap, in the
    order given, are problems; with need_family a CLARIFY / ABSTAIN row without its family note is one too.
    Returns (problems, {class: {"questions": n, "families": distinct keys or sections}})."""
    per: dict[tuple, list[str]] = {}
    out, fams = [], {}
    for q, b in pairs:
        c = _cls8(q, b)
        if c in ("clarify", "abstain"):
            k = _notes8(q, "family")
            if not k:
                if need_family:
                    out.append(f"{q['id']}: no family note (item 6)")
                continue
            keys = [k[0]]
        elif c in ("trap", "pass"):
            keys = sorted({_slot_key(r["doc_id"], r["section_index"]) for r in q["relevant"]} - _alts(q))
        else:
            continue
        for k in keys:
            per.setdefault((c, k), []).append(q["id"])
    for (c, k), ids in sorted(per.items()):
        out += [f"{i}: over the {c} cap of {BV8_FAMILY_CAP} for one {'family' if c in ('clarify', 'abstain') else 'section'}"
                for i in ids[BV8_FAMILY_CAP:]]
    for c in ("clarify", "abstain", "trap", "pass"):
        fams[c] = {"questions": sum(_cls8(q, b) == c for q, b in pairs), "families": sum(1 for (x, _) in per if x == c)}
    return out, fams


# item 10: provenance of part B answer keys, after B2 notation normalisation (hex values, parameter numbers, model variants)
_NUM8 = re.compile(r"\d+(?:\.\d+)?")
_PNUM8 = re.compile(r"(0[1-9]|1[01])-([0-9]{2})")
_HEX2 = re.compile(r"([0-9a-f]{1,2})h")  # text side only: a 1-2 digit h form (B2 does not expand it) still states the value
_UNITS8 = set(tokenizer._UNITS.replace("\\", "").split("|"))


def _prov_forms(text: str) -> dict:
    """Normalised value forms of a text: hex values (int), parameter numbers (NN-NN), plain numbers (float), unit tokens."""
    toks = tokenizer.tokenize(text)
    out = {"hex": set(), "param": set(), "num": set(), "unit": set()}
    for t in toks:
        if (v := retrieve._hexval(t)) is not None:
            out["hex"].add(v)
        elif m := _HEX2.fullmatch(t):  # 1-2 digit h form (00h): B2 does not expand it, item 10 still checks it as a hex value
            out["hex"].add(int(m[1], 16))
        elif (m := retrieve._PARAM_TOK.fullmatch(t)) or (m := _PNUM8.fullmatch(t)):
            out["param"].add(f"{m[1]}-{m[2]}")
        elif _NUM8.fullmatch(t):
            out["num"].add(float(t))
        elif t in _UNITS8:
            out["unit"].add(t)
    out["param"] |= {f"{m[1]}-{m[2]}" for m in retrieve._PARAM_TXT.finditer(tokenizer.normalize(text))}
    out["num"] |= {float(m.group().replace(",", "")) for m in re.finditer(r"(?<![\d.,])\d{1,3}(?:,\d{3})+(?:\.\d+)?", text)}
    return out


def provenance_problems(q: dict, text: str) -> list[str]:
    """Item 10 script check: every hex value / object index, parameter number, number, unit and model name of answer_key
    occurs in `text` (the text of relevant_chunk_ids) after normalisation. Returns the kinds missing (never the values)."""
    reg = json.loads((ROOT / "product_registry.json").read_text("utf-8"))["products"]
    names = [_alias_re(x) for e in reg.values() for x in e["aliases"]]
    key = q["answer_key"]
    for n in names:  # a model name is checked as a name below, not as a number
        key = n.sub(" ", key)
    a, t = _prov_forms(key), _prov_forms(text)
    t_hex = t["hex"] | {int(m[1], 16) for m in _HEX2.finditer(tokenizer.normalize(text))}
    miss = []
    if a["hex"] - t_hex:
        miss.append("hex value or object index")
    if a["param"] - t["param"]:
        miss.append("parameter number")
    if a["num"] - t["num"]:
        miss.append("number")
    if a["unit"] - t["unit"]:
        miss.append("unit")
    if any(n.search(q["answer_key"]) and not n.search(text) for n in names):
        miss.append("model name")
    return [f"{q['id']}: answer_key {k} not in the evidence chunks (item 10)" for k in miss]


def _chunk_text(q: dict, chunks: list[dict]) -> str:
    ids = set(benchmark.resolve_chunk_ids(q, chunks))
    return "\n".join(c["text"] for c in chunks if c["chunk_id"] in ids)


def provenance(name: str) -> int:
    """Item 10, the post-writer step (run after the writer returns, before strip): part B rows whose answer_key holds a value
    the evidence chunks lack. A row version's first miss sends it back to the writer (reasons in check/<B>.provenance.txt);
    a second miss of another version of the same row drops it. Ids and counts only."""
    _gen8_guard()
    b = _batch(name)
    if b["set"] != "fact":
        raise SystemExit("provenance: part B (fact) batches only")
    chunks, st = benchmark.load_jsonl(benchmark.CHUNKS), _status()
    rec = _jload("provenance.json", {})
    back, drop, lines = [], [], []
    for q in _load(WORK / "draft" / f"{name}.jsonl"):
        if st.get(q["id"]) in ("dropped", "unsettled"):
            continue
        errs = provenance_problems(q, _chunk_text(q, chunks))
        if not errs:
            continue
        h = hashlib.sha256(json.dumps([q["answer_key"], q["relevant"]], ensure_ascii=False, sort_keys=True).encode()).hexdigest()
        seen = rec.setdefault(q["id"], [])
        if h not in seen:
            seen.append(h)
        (drop if len(seen) >= 2 else back).append(q["id"])
        lines += errs
    _jsave("provenance.json", rec)
    _set_status({i: "dropped" for i in drop})
    (WORK / "check").mkdir(exist_ok=True)
    (WORK / "check" / f"{name}.provenance.txt").write_text("".join(f"{x}\n" for x in lines), "utf-8")
    print(f"{name}: provenance back to writer {len(back)}: {' '.join(back)} | dropped (second miss) {len(drop)}: {' '.join(drop)}")
    return 1 if back or drop else 0


# item 13b: character 3-gram Jaccard flagger
def _grams(s: str) -> set[str]:
    import unicodedata
    s = re.sub(r"\s+", " ", unicodedata.normalize("NFKC", s).lower()).strip()
    return {s[i:i + 3] for i in range(len(s) - 2)} or {s}


def jaccard3(a: str, b: str) -> float:
    x, y = _grams(a), _grams(b)
    return len(x & y) / len(x | y) if x | y else 0.0


def jaccard_pairs(rows: list[dict], refs: list[dict], threshold: float = BV8_JACCARD) -> list[list]:
    """[new id, other id, score] for every new row against every reference row and every other new row (each new-new pair
    once, smaller id first) whose 3-gram Jaccard is at or above `threshold`. Flags only (the near-duplicate agent decides)."""
    out, g = [], {q["id"]: _grams(q["question"]) for q in rows}
    rg = [(r["id"], _grams(r["question"])) for r in refs]
    ids = sorted(g)
    for n, i in enumerate(ids):
        for oid, og in rg + [(j, g[j]) for j in ids[n + 1:]]:
            s = len(g[i] & og) / len(g[i] | og)
            if s >= threshold:
                out.append([i, oid, round(s, 4)])
    return out


def _dev8() -> list[dict]:
    """Item 5 / 12 dev reference: v2 dev, en dev, dev_v5 (dev_v5 must be the unchanged copy of the committed holdout_v5)."""
    if not DEV_V5.exists() or _blob(DEV_V5) != _head_blob("eval/holdout_v5.jsonl"):
        raise SystemExit(f"bv8 refused: {DEV_V5.name} is missing or not the unchanged copy of the committed holdout_v5")
    return benchmark.load_jsonl(benchmark.BENCH_V2) + benchmark.load_jsonl(benchmark.BENCH_EN) + benchmark.load_jsonl(DEV_V5)


def _old8() -> list[dict]:
    """Item 5 old holdouts v2, v3, v4, v6, read by this script for the Jaccard flags only (ids and scores leave it)."""
    paths = (benchmark.HOLDOUT_V2, benchmark.HOLDOUT_V3, benchmark.HOLDOUT_V4, HOLDOUT_V6)
    miss = [p.name for p in paths if not p.exists()]
    if miss:
        raise SystemExit(f"bv8 refused: reference sets missing: {' '.join(miss)}")
    return [q for p in paths for q in benchmark.load_jsonl(p)]


def _flags8(rows: list[dict]) -> dict[str, list[str]]:
    """Per row id, the sorted ids it is Jaccard-flagged with (references and other rows of `rows`)."""
    out: dict[str, set] = {}
    inside = {q["id"] for q in rows}
    for i, o, _ in jaccard_pairs(rows, _dev8() + _old8()):
        out.setdefault(i, set()).add(o)
        if o in inside:
            out.setdefault(o, set()).add(i)
    return {i: sorted(v) for i, v in out.items()}


def jaccard() -> int:
    """Item 13b: every live bv8 draft (both parts) against dev, the old holdouts and each other; writes jaccard.json
    ([id, other id, score], pairs >= BV8_JACCARD) for the near-duplicate agent. Prints counts only."""
    _gen8_guard()
    rows = [q for q, _ in _live8()]
    pairs = jaccard_pairs(rows, _dev8() + _old8())
    _jsave("jaccard.json", pairs)
    inside = {q["id"] for q in rows}
    print(f"jaccard >= {BV8_JACCARD}: {len(pairs)} pairs, {len({p[0] for p in pairs} | {p[1] for p in pairs if p[1] in inside})} "
          f"bv8 questions flagged ({sum(p[1] in inside for p in pairs)} pairs inside bv8)")
    return 0


def _overlap8(rows: list[dict] | None = None) -> list[str]:
    """Item 12 evidence overlap with dev (BV2 item 6 within (doc_id, section_index)), bv7 rule: ambiguous vs ambiguous, the
    rest vs the rest; every live bv8 row of both parts (item 13c) also against the others. Advisory."""
    ho = [q for q, _ in _live8()] if rows is None else rows
    ref = _dev8()
    amb = lambda q: q["category"] == "ambiguous"  # noqa: E731
    return (benchmark.overlap([q for q in ho if amb(q)], [q for q in ref if amb(q)])
            + benchmark.overlap([q for q in ho if not amb(q)], [q for q in ref if not amb(q)]))


def _need8(q: dict, b: dict) -> list[str]:
    """Steps a row needs a current marker for before merge (item 11): novelty (samefact for answerable gold, topic for
    CLARIFY / ABSTAIN gold), neardup for every row, family for CLARIFY / ABSTAIN, audit for part A CLARIFY / ABSTAIN / trap
    and every part B row."""
    c = _cls8(q, b)
    need = ["samefact" if q["expected_gate"] == "PASS" else "topic", "neardup"]
    if c in ("clarify", "abstain"):
        need.append("family")
    if c in ("clarify", "abstain", "trap", "fact"):
        need.append("audit")
    return need


def _marker_problems(pairs: list[tuple[dict, dict]], flags: dict) -> list[str]:
    mk, keys, out = _jload("markers.json", {}), _jload("family_keys.json", {}), []
    for q, b in pairs:
        h = _qhash(q)
        for k in _need8(q, b):
            if k == "family":
                ok = keys.get(q["id"], {}).get("row") == h
            else:
                m = mk.get(k, {}).get(q["id"], {})
                # neardup: the agent saw every current flag (a partner dropped since then only removes a flag)
                ok = m.get("row") == h and (k != "neardup" or set(flags.get(q["id"], [])) <= set(m.get("flags", [])))
            if not ok:
                out.append(f"{q['id']}: no current {k} step (item 11)")
    return out


def _bv8_compare_actions(name: str, kind: str, dec: dict) -> None:
    """Item 7: comparison agents keep (no entry) or drop; samefact / topic also judge overlap-flagged rows same / different."""
    if kind in BV8_COMPARE:
        allowed = ("drop", "same", "different") if kind in ("samefact", "topic") else ("drop",)
        bad = sorted(i for i, d in dec.items() if not isinstance(d, dict) or d.get("action") not in allowed)
        if bad:
            raise SystemExit(f"{name}: {kind} decisions are {' / '.join(allowed)} only: {' '.join(bad)}")


def _bv8_pre_apply(name: str, kind: str, dec: dict, qs: dict) -> dict:
    """apply in bv8: known kinds only; comparison agents keep or drop (same / different on overlap-flagged rows), never
    rewrite (item 7: no text from them reaches a replacement writer); a third rewrite of one question becomes a drop (item 11)."""
    rw = _jload("rewrites.json", {})
    over = sorted(i for i, d in dec.items() if d.get("action") == "rewrite" and i in qs and rw.get(i, 0) >= 2)
    for i in over:
        dec[i] = {"action": "drop"}
    for i, d in dec.items():
        if d.get("action") == "rewrite" and i in qs:
            rw[i] = rw.get(i, 0) + 1
    _jsave("rewrites.json", rw)
    if over:
        print(f"{name}: rewrite limit (2) reached, dropped instead: {' '.join(over)}")
    return dec


def _bv8_post_apply(name: str, kind: str) -> None:
    """Marks every row the batch now holds as checked by `kind` at its current version (neardup also records the row's
    current Jaccard flags, so merge knows the agent saw them)."""
    if kind not in ("samefact", "topic", "neardup", "audit"):
        return
    rows = _load(WORK / "draft" / f"{name}.jsonl")
    flags = _flags8([q for q, _ in _live8()]) if kind == "neardup" else {}
    mk = _jload("markers.json", {})
    for q in rows:
        mk.setdefault(kind, {})[q["id"]] = {"row": _qhash(q), **({"flags": flags.get(q["id"], [])} if kind == "neardup" else {})}
    _jsave("markers.json", mk)


def family(name: str) -> int:
    """Item 6: the family agent's keys (family/<B>.json, {id: key}, lowercase words joined by '-') become family:<key> notes on
    the batch's CLARIFY / ABSTAIN rows; keys are recorded with the row version. Prints the ids over a cap (counts only)."""
    plan = _gen8_guard()
    b = _batch(name)
    if b["set"] != "gate" or b["class"] not in ("clarify", "abstain"):
        raise SystemExit("family: CLARIFY and ABSTAIN batches only")
    path = WORK / "draft" / f"{name}.jsonl"
    rows = _load(path)
    dec = json.loads((WORK / "family" / f"{name}.json").read_text("utf-8"))
    st = _status()
    live = [q for q in rows if st.get(q["id"]) not in ("dropped", "unsettled")]
    bad = sorted({q["id"] for q in live if not (isinstance(dec.get(q["id"]), str) and _FAMILY_KEY.fullmatch(dec[q["id"]]))}
                 | (set(dec) - {q["id"] for q in rows}))
    if bad:
        raise SystemExit(f"{name}: every live row needs one key of lowercase letters / digits joined by '-', and only rows of the "
                         f"batch: {' '.join(bad)}")
    keys = _jload("family_keys.json", {})
    for q in rows:
        if q["id"] in dec:
            q["notes"] = " ".join([t for t in q["notes"].split() if not t.startswith("family:")] + [f"family:{dec[q['id']]}"])
            keys[q["id"]] = {"key": dec[q["id"]], "row": _qhash(q)}
    _save(path, rows)
    _jsave("family_keys.json", keys)
    order = {b2["batch"]: n for n, b2 in enumerate(plan)}
    pairs = sorted(_live8(), key=lambda p: (order[p[1]["batch"]], p[0]["id"]))
    over = [e.split(":")[0] for e in bv8_caps(pairs)[0]]
    print(f"{name}: family keys {len(dec)} ({len(set(dec.values()))} distinct) | over a cap anywhere: {len(over)}: {' '.join(over)}")
    return 0


def drop_cap(which: str = "") -> None:
    """Item 6: drop the rows over a cap (plan order, then id order: the later ones), so merge's cap check can pass."""
    plan = _gen8_guard()
    order = {b["batch"]: n for n, b in enumerate(plan)}
    pairs = sorted(_live8(), key=lambda p: (order[p[1]["batch"]], p[0]["id"]))
    ids = sorted({e.split(":")[0] for e in bv8_caps(pairs)[0]})
    _set_status({i: "dropped" for i in ids})
    print(f"dropped over a cap: {len(ids)}: {' '.join(ids)}")


def _counts8(st: dict | None = None) -> dict:
    """Merge-eligible counts (status agreed / adjudicated) used by the spare rules and the floors: per class and language,
    partial:yes, generic:yes per language, part B per language; spare rows are counted apart."""
    st = _status() if st is None else st
    c: dict = {}
    for q, b in _live8(st):
        if st.get(q["id"]) not in ("agreed", "adjudicated"):
            continue
        key = "spare" if b.get("spare") else "main"
        lg, cls = _one8(q, "lang"), _cls8(q, b)
        for k in ((cls, lg), (cls,), ("partial",) if _notes8(q, "partial") == ["yes"] else None,
                  ("generic", lg) if _notes8(q, "generic") == ["yes"] else None, ("generic",) if _notes8(q, "generic") == ["yes"] else None):
            if k:
                for scope in (key, "all"):
                    c.setdefault(scope, {})["|".join(k)] = c.get(scope, {}).get("|".join(k), 0) + 1
    return c


def _plan_n8(plan: list[dict], cls: str) -> int:
    return sum(b["n"] for b in plan if not b.get("spare") and (b["class"] if b["set"] == "gate" else "fact") == cls)


def spare_needed(name: str, main: dict, plan: list[dict]) -> bool:
    """Item 14 spare rule on merge counts without spare rows: G17 when partial:yes CLARIFY < 15 or CLARIFY ends more than 10 %
    below plan; G18 when generic:yes ABSTAIN < 12 or either language < 6 or ABSTAIN ends more than 10 % below plan; F17 when
    part B ends more than 10 % below plan."""
    cls = BV8_SPARES[name]
    short = main.get(cls, 0) < (1 - BV8_SPARE_SHORT) * _plan_n8(plan, cls)
    if cls == "clarify":
        return short or main.get("partial", 0) < BV8_FLOOR_PARTIAL
    if cls == "abstain":
        return short or main.get("generic", 0) < BV8_FLOOR_GENERIC or \
            min(main.get("generic|zh", 0), main.get("generic|en", 0)) < BV8_FLOOR_GENERIC_LANG
    return short


def spare_mix(name: str, main: dict, n: int = 10) -> dict:
    """Item 14: the spare's language mix from merge counts only: each of its n questions goes to the language with the lower
    count so far (G18: generic:yes counts; G17: CLARIFY; F17: part B), ties to zh."""
    pre = {"hg8-G17": "clarify", "hg8-G18": "generic", "hf8-F17": "fact"}[name]
    c = {lg: main.get(f"{pre}|{lg}", 0) for lg in ("zh", "en")}
    mix = {"zh": 0, "en": 0}
    for _ in range(n):
        lg = min(("zh", "en"), key=lambda x: (c[x] + mix[x], x != "zh"))
        mix[lg] += 1
    return mix


def spare(name: str) -> int:
    """Item 14: decide one spare batch from the merge counts (counts only, never system outputs); when it is needed, set its
    language mix and activate it, once. Run after its class's main batches are settled."""
    plan = _gen8_guard()
    if name not in BV8_SPARES:
        raise SystemExit(f"spare: one of {' '.join(BV8_SPARES)}")
    b = next(x for x in plan if x["batch"] == name)
    if b.get("decided"):
        raise SystemExit(f"{name}: already decided ({'active' if b['active'] else 'not needed'}); a spare runs once, no second top-up")
    main = _counts8().get("main", {})
    need = spare_needed(name, main, plan)
    b["decided"] = True
    if need:
        b["active"], b["lang"] = True, spare_mix(name, main, b["n"])
        b["quotas"] = dict(b["lang"])
    (WORK / "plan.json").write_text(json.dumps(plan, ensure_ascii=False, indent=1) + "\n", "utf-8")
    (WORK / "batch" / f"{name}.json").write_text(json.dumps(b, ensure_ascii=False, indent=1) + "\n", "utf-8")
    print(f"{name}: {'needed, activated with ' + str(b['lang']) if need else 'not needed'} | merge counts {dict(sorted(main.items()))}")
    return 0


def floor_problems(c: dict) -> list[str]:
    """Item 3 hard floors on merge counts (spares included). A shortfall stops the stage: the set is not sealed."""
    out = []
    if c.get("partial", 0) < BV8_FLOOR_PARTIAL:
        out.append(f"hard floor: partial:yes CLARIFY {c.get('partial', 0)} < {BV8_FLOOR_PARTIAL}")
    if c.get("generic", 0) < BV8_FLOOR_GENERIC:
        out.append(f"hard floor: generic:yes ABSTAIN {c.get('generic', 0)} < {BV8_FLOOR_GENERIC}")
    for lg in ("zh", "en"):
        if c.get(f"generic|{lg}", 0) < BV8_FLOOR_GENERIC_LANG:
            out.append(f"hard floor: generic:yes ABSTAIN {lg} {c.get(f'generic|{lg}', 0)} < {BV8_FLOOR_GENERIC_LANG}")
    return out


def status8() -> None:
    """Merge-eligible counts per class / language, floors and spare states (numbers only)."""
    plan = _gen8_guard()
    c = _counts8()
    print("merge counts (main):", dict(sorted(c.get("main", {}).items())))
    print("merge counts (spares):", dict(sorted(c.get("spare", {}).items())))
    print("floors:", floor_problems(c.get("all", {})) or "met")
    print("spares:", {b["batch"]: ("active" if b.get("active") else "not needed") if b.get("decided") else "undecided" for b in plan if b.get("spare")})


def merge_bv8(which: str) -> int:
    """Benchmark-8: `merge gate` writes holdout_v7_gate (hg8-NNN) and v8a_expect.json, `merge fact` holdout_v7_fact (hf8-NNN)
    and v8b_expect.json. Every item 12 check, the step markers, the spare rule and the hard floors run in memory first; on any
    failure nothing is written and only ids and numbers are printed. Seed-0 shuffle before numbering."""
    if which not in BV8_SETS:
        raise SystemExit("bv8 merge needs the set: `merge gate` (part A) or `merge fact` (part B)")
    plan = _gen8_guard()
    chunks, st = benchmark.load_jsonl(benchmark.CHUNKS), _status()
    bmap = {b["batch"]: b for b in plan}
    live = _live8(st)
    pairs = [(q, b) for q, b in live if b["set"] == which and st.get(q["id"]) in ("agreed", "adjudicated")]
    pairs.sort(key=lambda p: ([b["batch"] for b in plan].index(p[1]["batch"]), p[0]["id"]))
    new = [q for q, _ in pairs]
    for q in new:
        q["relevant_chunk_ids"] = benchmark.resolve_chunk_ids(q, chunks)
    errs = benchmark.validate(new, chunks, full_set=False)
    if not errs:
        errs += benchmark.bv2_problems(new, chunks)
        for name in dict.fromkeys(b["batch"] for _, b in pairs):
            errs += bv8_problems([q for q, b in pairs if b["batch"] == name], bmap[name], st)
        errs += bv8_caps(pairs, need_family=True)[0]
        every = [q for q, _ in live]  # flags and overlap over every live row of both parts, as the agents saw them
        errs += _marker_problems(pairs, _flags8(every))
        mine = {q["id"] for q in new}
        open_ = sorted(i for i, v in _judged(_overlap8(every), every).items() if v != "different" and i in mine)
        errs += [f"{i}: evidence overlap flagged without a current 'different fact' verdict (item 12)" for i in open_]
        if which == "fact":
            errs += [e for q in new for e in provenance_problems(q, _chunk_text(q, chunks))]
    c = _counts8(st)
    main, allc = c.get("main", {}), c.get("all", {})
    stops = []
    for name, cls in BV8_SPARES.items():
        if (cls == "fact") == (which == "fact") and spare_needed(name, main, plan) and not bmap[name].get("active"):
            stops.append(f"spare {name} is needed and has not run (item 14)")
    if which == "gate":
        for cls in ("clarify", "abstain", "trap", "pass"):
            zh, en = allc.get(f"{cls}|zh", 0), allc.get(f"{cls}|en", 0)
            if abs(zh - en) > BV8_LANG_DIFF:
                msg = f"{cls}: zh {zh} / en {en} differ by more than {BV8_LANG_DIFF} (item 3)"
                if cls in ("clarify", "abstain"):  # classes with a spare: refuse
                    stops.append(msg)
                else:  # trap / PASS control have no spare: reported, not refused (dated note 2026-10-29)
                    print("reported:", msg)
        stops += floor_problems(allc)
        for b in plan:
            if b.get("class") == "trap":
                got = {g: sum(q["expected_gate"] == g for q, x in pairs if x["batch"] == b["batch"]) for g in ("PASS", "ABSTAIN")}
                if any(got[g] > b["split"][g] for g in got):
                    stops.append(f"{b['batch']}: trap gold labels {got} exceed the plan split {b['split']} (item 12)")
    out_path = HOLDOUT_V7_GATE if which == "gate" else HOLDOUT_V7_FACT
    if errs or stops:
        print(f"{out_path.name} refused (nothing written): {len(new)} rows, {len(errs)} problems, {len(stops)} stops")
        for s in stops:
            print("  STOP " + s)
        for i in sorted({e.split(":")[0] for e in errs}):
            print("  " + i)
        return 1
    meta = [(b, _cls8(q, b), q["expected_gate"], _one8(q, "lang")) for q, b in pairs]
    order = list(range(len(new)))
    random.Random(SEED).shuffle(order)  # item 14: ids do not follow batch order
    idmap, rows, cells = {}, [], {}
    prefix = PREFIX[which]
    for n, k in enumerate(order, 1):
        q, (b, cls, gold, lg) = new[k], meta[k]
        idmap[q["id"]] = f"{prefix}-{n:03d}"
        q = {**q, "id": idmap[q["id"]]}
        rows.append(q)
        if which == "gate":
            sub = "partial" if _notes8(q, "partial") == ["yes"] else "generic" if _notes8(q, "generic") == ["yes"] else "-"
            key = f"{cls}|{lg}|{gold}|{sub}"
        else:
            doc = next((r["doc_id"] for r in q["relevant"] if _slot_key(r["doc_id"], r["section_index"]) not in _alts(q)), "-")
            key = f"{doc}|{lg}|{_one8(q, 'lookup') or '-'}"
        cells[key] = cells.get(key, 0) + 1
    _save(out_path, rows)
    old = _jload("idmap.json", {})
    _jsave("idmap.json", {**old, **idmap})
    expect = "v8a_expect.json" if which == "gate" else "v8b_expect.json"
    _jsave(expect, {"total": len(rows), "cells": dict(sorted(cells.items()))})
    _print_merge8(which, out_path, rows, pairs, plan, c)
    return 0


def _print_merge8(which, out_path, rows, pairs, plan, c) -> None:
    caps = bv8_caps(pairs)[1]
    devsec = {(r["doc_id"], r["section_index"]) for q in _dev8() for r in q["relevant"]}
    print(f"{out_path.name}: {len(rows)} questions written; count table {'v8a' if which == 'gate' else 'v8b'}_expect.json")
    if which == "gate":
        print("description: fresh, unseen questions from a failure-informed design; not representative of customer traffic | 未經人工核對")
        for cls in BV8_CLASSES:
            got = {lg: sum(_cls8(q, b) == cls and _one8(q, "lang") == lg for q, b in pairs) for lg in ("zh", "en")}
            print(f"  {cls:8} {sum(got.values()):3} / plan {_plan_n8(plan, cls)} (zh {got['zh']} / en {got['en']}); "
                  f"distinct {'families' if cls in ('clarify', 'abstain') else 'sections'} {caps[cls]['families']}")
        print("  partial:yes", c["all"].get("partial", 0), "| generic:yes", c["all"].get("generic", 0),
              f"(zh {c['all'].get('generic|zh', 0)} / en {c['all'].get('generic|en', 0)})",
              "| trap retained PASS / ABSTAIN", sum(_cls8(q, b) == "trap" and q["expected_gate"] == "PASS" for q, b in pairs), "/",
              sum(_cls8(q, b) == "trap" and q["expected_gate"] == "ABSTAIN" for q, b in pairs))
    else:
        print("未經人工核對")
        for k in ("canopen", "mit", "lookup"):
            print(f"  {k:8} {sum(b['kind'] == k for _, b in pairs):3} / plan {sum(b['n'] for b in plan if b.get('kind') == k and not b.get('spare'))}")
        print("  per language:", {lg: sum(_one8(q, "lang") == lg for q, _ in pairs) for lg in ("zh", "en")},
              "| lookup notes:", sum(bool(_one8(q, "lookup")) for q, _ in pairs), "| doc_form notes:", sum("doc_form:" in q["notes"] for q, _ in pairs))
    per: dict = {}
    for q, _ in pairs:
        own = [(r["doc_id"], r["section_index"]) for r in q["relevant"] if _slot_key(r["doc_id"], r["section_index"]) not in _alts(q)]
        if own:
            d = own[0][0]
            per.setdefault(d, [0, 0])
            per[d][0] += 1
            per[d][1] += any(k in devsec for k in own)
    print("section overlap with dev (item 13a, reported only):", {d: f"{u}/{n}" for d, (n, u) in sorted(per.items())})
    print("shortfall per batch (merged/planned):", {b["batch"]: f"{sum(x['batch'] == b['batch'] for _, x in pairs)}/{b['n']}"
                                                    for b in plan if b["set"] == which and (not b.get("spare") or b.get("active"))
                                                    and sum(x["batch"] == b["batch"] for _, x in pairs) < b["n"]} or "none")


# ------------------------------------------------------------------ Benchmark-9 (bv9 mode, MILESTONES Generation-1 item 15)
# One sealed set (set "ident", ids hi9-, eval/holdout_v8_ident.jsonl, target `merge ident`) of identifier questions written from
# the Lookup-1 tables T1-T10: I-ABSTAIN (gold ABSTAIN) and I-COND (gold PASS with a required qualification). Process as
# Benchmark-8 (writer, check, provenance for I-COND, strip, blind verifier, compare, adjudicator, novelty, Jaccard + near-duplicate,
# audit, merge); briefs and plan in the hashed WORK/gen9.py (GEN9_SHA256 in gen1_sets.py, item 0(c)). No floor and no spare: the
# shortfall is listed. Novelty references: dev, every old holdout and Benchmark-8 (part B, and part A when it exists).
import gen1_sets  # noqa: E402

HOLDOUT_V8_IDENT = gen1_sets.HOLDOUT_V8_IDENT
HOLDOUT_V7_GATE9, HOLDOUT_V7_FACT9 = HOLDOUT_V7_GATE, HOLDOUT_V7_FACT  # Benchmark-8 references (part A may not exist)
BV9_CLASSES = ("i-abstain", "i-cond")
BV9_TABLES = tuple(f"T{i}" for i in range(1, 11))
BV9_CONDS = ("family", "pdo-mode")
BV9_NOTES = ("lang", "role", "class", "table", "cond", "alt")
BV9_FAMILY_NAMES = re.compile(r"(?<![A-Za-z0-9])(DEV|M0X|BVP|OMSX)(?![A-Za-z0-9])", re.I)  # T7 chapter families (lookup.FAMILY)
BV9_KINDS = ("adjudicate", "audit", "samefact", "topic", "neardup")
# item 15 as written: about 20 I-ABSTAIN and about 20 I-COND, zh : en 1 : 1, CANopen / MIT only; gen9.PLAN must agree
BV9_SPEC = {
    "hi9-I01": {"class": "i-abstain", "n": 10, "lang": {"zh": 5, "en": 5}, "tables": ["T1", "T2", "T3", "T4", "T5"]},
    "hi9-I02": {"class": "i-abstain", "n": 10, "lang": {"zh": 5, "en": 5}, "tables": ["T6", "T7", "T8", "T9", "T10"]},
    "hi9-I03": {"class": "i-cond", "n": 10, "lang": {"zh": 5, "en": 5}, "tables": ["T7"], "cond": "family"},
    "hi9-I04": {"class": "i-cond", "n": 10, "lang": {"zh": 5, "en": 5}, "tables": ["T8", "T9", "T10"], "cond": "pdo-mode"},
}


def _gen9_sha() -> str:
    p = WORK / "gen9.py"
    if not p.exists():
        raise SystemExit(f"bv9 refused: {p} does not exist (item 0(c): the briefs and the generation plan are written and hashed first)")
    sha = hashlib.sha256(p.read_bytes()).hexdigest()
    if gen1_sets.GEN9_SHA256 is None or sha != gen1_sets.GEN9_SHA256:
        raise SystemExit("bv9 refused: gen9.py sha256 differs from gen1_sets.GEN9_SHA256 (item 0(c): the brief and plan may not "
                         "change after the boot 1 commit; a change before it needs a new hash and a dated note)")
    return sha


def _gen9():
    import importlib.util
    sha = _gen9_sha()
    spec = importlib.util.spec_from_file_location("gen9", WORK / "gen9.py")
    mod = importlib.util.module_from_spec(spec)
    keep, sys.dont_write_bytecode = sys.dont_write_bytecode, True  # no __pycache__ in the sealed work dir
    try:
        spec.loader.exec_module(mod)
    finally:
        sys.dont_write_bytecode = keep
    return mod, sha


def _gen9_guard() -> list[dict]:
    """check / apply / merge: gen9.py is the file the plan was made from."""
    plan = _plan8()
    sha = _gen9_sha()
    if any(b.get("gen9_sha256") != sha for b in plan):
        raise SystemExit("bv9 refused: gen9.py changed after plan.json was made (sha256 differs); record the new hash and re-plan")
    return plan


def bv9_plan_problems(batches: list[dict]) -> list[str]:
    """gen9.PLAN against item 15 (BV9_SPEC). Empty list = the plan is the spec's."""
    out, by = [], {b.get("batch"): b for b in batches}
    if len(by) != len(batches):
        out.append("duplicate batch names")
    for name, want in BV9_SPEC.items():
        b = by.get(name)
        if b is None:
            out.append(f"{name}: missing")
            continue
        if b.get("set") != "ident":
            out.append(f"{name}: set is not ident")
        for k in ("class", "n", "lang", "tables"):
            if b.get(k) != want[k]:
                out.append(f"{name}: {k} {b.get(k)} is not {want[k]}")
        if b.get("cond") != want.get("cond"):
            out.append(f"{name}: cond {b.get('cond')} is not {want.get('cond')}")
        if b.get("spare"):
            out.append(f"{name}: item 15 has no spare (no floor)")
    for c in BV9_CLASSES:
        bs = [b for b in batches if b.get("class") == c]
        zh, en = sum(b["lang"]["zh"] for b in bs if b.get("lang")), sum(b["lang"]["en"] for b in bs if b.get("lang"))
        if zh != en:
            out.append(f"{c}: zh {zh} / en {en} is not 1 : 1 (item 15)")
    extra = sorted(set(by) - set(BV9_SPEC))
    if extra:
        out.append(f"batches outside item 15: {' '.join(map(str, extra))}")
    return out


def _table_sections() -> dict[str, set]:
    """Table id -> (doc_id, section_index) of the chunks its Lookup-1 records come from (index/lookup.jsonl, built by lookup.py)."""
    import lookup as L
    if not L.INDEX.exists():
        raise SystemExit("bv9 plan: index/lookup.jsonl is missing (python3 lookup.py --build)")
    ch = {c["chunk_id"]: c for c in retrieve.load_chunks()}
    out: dict[str, set] = {}
    for x in benchmark.load_jsonl(L.INDEX):
        c = ch[x["source"]["chunk_id"]]
        out.setdefault(x["table_id"], set()).add((c["doc_id"], c["section_index"]))
    return out


def plan_bv9(which: str = "") -> None:
    """Benchmark-9: the plan from gen9.PLAN (refused when it differs from item 15 or when drafts exist). Each batch's source is
    exactly the sections holding its tables (writers see only their tables); verifiers and the audit get the whole corpus.
    Writes plan.json, one record per batch in batch/, src/ and corpus.txt."""
    if which not in ("", "ident"):
        raise SystemExit("bv9 plan takes no set other than ident")
    for d in ("src", "batch", "draft", "blind", "verify", "dispute", "adjudicate", "check") + BV9_KINDS[1:]:
        (WORK / d).mkdir(parents=True, exist_ok=True)
    if any((WORK / "draft").glob("*.jsonl")):
        raise SystemExit("drafts exist; plan would overwrite plan.json")
    gen, sha = _gen9()
    batches = [dict(b) for b in gen.PLAN]
    bad = bv9_plan_problems(batches)
    if bad:
        raise SystemExit("bv9 plan refused, gen9.PLAN differs from the spec: " + "; ".join(bad))
    secs = _sections(retrieve.load_chunks())
    _dump_sections(WORK / "corpus.txt", secs, sorted(secs))
    tsec = _table_sections()
    for n, b in enumerate(batches):
        keys = sorted({k for t in b["tables"] for k in tsec.get(t, ())})
        b.update({"sections": [list(k) for k in keys], "roles": [ROLES[(n + i) % 4] for i in range(2)], "gen9_sha256": sha,
                  "quotas": dict(b["lang"])})
        _dump_sections(WORK / "src" / f"{b['batch']}.txt", secs, keys)
        (WORK / "batch" / f"{b['batch']}.json").write_text(json.dumps(b, ensure_ascii=False, indent=1) + "\n", "utf-8")
    (WORK / "plan.json").write_text(json.dumps(batches, ensure_ascii=False, indent=1) + "\n", "utf-8")
    print(f"ident: {len(batches)} batches, {sum(b['n'] for b in batches)} questions planned "
          f"(zh {sum(b['lang']['zh'] for b in batches)} / en {sum(b['lang']['en'] for b in batches)})")
    print("per class:", {c: sum(b["n"] for b in batches if b["class"] == c) for c in BV9_CLASSES},
          "| sections per batch:", {b["batch"]: len(b["sections"]) for b in batches},
          f"| gen9 sha256 {sha} | plan.json sha256 {hashlib.sha256((WORK / 'plan.json').read_bytes()).hexdigest()} | work dir {WORK}")


def _family_of(chunks: list[dict]) -> dict[tuple, str | None]:
    import lookup as L
    return {(c["doc_id"], c["section_index"]): (L.FAMILY.get((L.section_numbers(c.get("section_path") or []) or [""])[0])
                                               if c["doc_id"] == "canopen" else None) for c in chunks}


def bv9_problems(qs: list[dict], b: dict, st: dict | None = None, chunks: list[dict] | None = None) -> list[str]:
    """Item 15 rules on the rows of batch `b` (ids and field names only, never a writer-typed value)."""
    out, st = [], st or {}
    fam = _family_of(chunks if chunks is not None else benchmark.load_jsonl(benchmark.CHUNKS))
    seen = {"zh": 0, "en": 0}
    out += gen1_sets.lang_problems(qs)
    # benchmark.bv2_problems skips hi9- ids (NEW_V2 / NEW_V5 cannot carry hi9-): run its evidence-length / identifier rules on
    # copies under a bv2- id (no lang rule there; lang_problems above covers it) and map the ids back
    tmp = [{**q, "id": "bv2-" + q["id"]} for q in qs if q["id"].startswith(gen1_sets.PREFIX)]
    out += [e[len("bv2-"):] for e in benchmark.bv2_problems(tmp, chunks if chunks is not None else benchmark.load_jsonl(benchmark.CHUNKS))]
    for q in qs:
        i, e = q["id"], q["entities"]
        toks = q["notes"].split()
        if any(":" not in t or t.split(":", 1)[0] not in BV9_NOTES or not t.split(":", 1)[1] for t in toks):
            out.append(f"{i}: unknown or empty note token")
        for k in ("lang", "role", "class", "table", "cond"):
            if len(_notes8(q, k)) > 1:
                out.append(f"{i}: more than one {k} note")
        if _one8(q, "role") not in BV8_ROLES:
            out.append(f"{i}: role note missing or not one of {'|'.join(BV8_ROLES)}")
        if q["category"] in ("escalation", "known_errata", "ambiguous") or q["expected_gate"] in ("ESCALATE", "CLARIFY"):
            out.append(f"{i}: no escalation / known_errata / CLARIFY in Benchmark-9 (D4; item 15)")
        lg = _one8(q, "lang")
        if st.get(i) not in ("dropped", "unsettled") and lg in seen:
            seen[lg] += 1
            if seen[lg] > b["quotas"].get(lg, 0):
                out.append(f"{i}: more lang:{lg} rows than the batch plans")
        if _one8(q, "class") != b["class"]:
            out.append(f"{i}: class note is not the batch's class {b['class']}")
        if _one8(q, "table") not in b["tables"]:
            out.append(f"{i}: table note missing or not one of the batch's tables")
        if not e.get("identifiers"):
            out.append(f"{i}: entities.identifiers is empty (item 15: the question names an identifier)")
        if e["products"] or q["forbidden_products"] or q["forbidden_doc_ids"] or _names_alias(q["question"]) \
                or any(_has_number(q["question"], n) for n in BV6_NUM.values()):
            out.append(f"{i}: Benchmark-9 is CANopen / MIT only: no PJI product named, no forbidden set (item 15)")
        docs = {r["doc_id"] for r in q["relevant"]}
        if b["class"] == "i-abstain":
            if (q["category"], q["answerability"], q["expected_gate"]) != ("unsupported", "unanswerable", "ABSTAIN") or q["relevant"]:
                out.append(f"{i}: I-ABSTAIN rows are unsupported / unanswerable / ABSTAIN with relevant [] (item 15)")
            if _notes8(q, "cond"):
                out.append(f"{i}: cond notes belong to I-COND rows")
            continue
        if q["category"] not in BV8_ANS or q["category"] == "alias" or q["answerability"] != "answerable" or q["expected_gate"] != "PASS":
            out.append(f"{i}: I-COND rows are answerable / PASS with an answerable category (item 15: PASS with a required qualification)")
        if _one8(q, "cond") != b["cond"]:
            out.append(f"{i}: cond note is not the batch's condition kind {b['cond']}")
        if len(q["relevant"]) < 2 or len({r["evidence"] for r in q["relevant"]}) < 2:
            out.append(f"{i}: I-COND relevant needs one entry per condition value (at least two, distinct evidence)")
        if not docs <= set(BV8_B_DOCS):
            out.append(f"{i}: relevant comes from canopen / mit only")
        if b["cond"] == "family":
            fams = {fam.get((r["doc_id"], r["section_index"])) for r in q["relevant"]} - {None}
            if len(fams) < 2:
                out.append(f"{i}: cond:family relevant spans fewer than two drive families")
            if BV9_FAMILY_NAMES.search(q["question"]):
                out.append(f"{i}: cond:family question names a drive family (the condition must not be given)")
    return out


def _dev9() -> list[dict]:
    return _dev8()


def _refs9() -> list[dict]:
    """Novelty references read by this script for the Jaccard and overlap flags (ids and scores leave it): old holdouts v2, v3,
    v4, v6 and Benchmark-8 part B (required) and part A (when it exists)."""
    if not HOLDOUT_V7_FACT9.exists():
        raise SystemExit("bv9 refused: Benchmark-8 part B (holdout_v7_fact.jsonl) is a novelty reference and is not sealed yet")
    return _old8() + benchmark.load_jsonl(HOLDOUT_V7_FACT9) + (benchmark.load_jsonl(HOLDOUT_V7_GATE9) if HOLDOUT_V7_GATE9.exists() else [])


def _flags9(rows: list[dict]) -> dict[str, list[str]]:
    out: dict[str, set] = {}
    inside = {q["id"] for q in rows}
    for i, o, _ in jaccard_pairs(rows, _dev9() + _refs9()):
        out.setdefault(i, set()).add(o)
        if o in inside:
            out.setdefault(o, set()).add(i)
    return {i: sorted(v) for i, v in out.items()}


def jaccard9() -> int:
    _gen9_guard()
    rows = [q for q, _ in _live8()]
    pairs = jaccard_pairs(rows, _dev9() + _refs9())
    _jsave("jaccard.json", pairs)
    inside = {q["id"] for q in rows}
    print(f"jaccard >= {BV8_JACCARD}: {len(pairs)} pairs, {len({p[0] for p in pairs} | {p[1] for p in pairs if p[1] in inside})} "
          f"bv9 questions flagged ({sum(p[1] in inside for p in pairs)} pairs inside bv9)")
    return 0


def _overlap9(rows: list[dict] | None = None) -> list[str]:
    """Evidence overlap (BV2 item 6) of the I-COND rows (the answerable ones; I-ABSTAIN rows have no relevant) against dev and
    Benchmark-8 part B answerable rows, and inside the set. Advisory."""
    ho = [q for q, _ in _live8()] if rows is None else rows
    ref = [q for q in _dev9() + (benchmark.load_jsonl(HOLDOUT_V7_FACT9) if HOLDOUT_V7_FACT9.exists() else [])
           if q["category"] != "ambiguous"]
    return benchmark.overlap([q for q in ho if q["expected_gate"] == "PASS"], ref)


def _need9(q: dict) -> list[str]:
    return ["samefact" if q["expected_gate"] == "PASS" else "topic", "neardup", "audit"]


def _marker_problems9(pairs: list[tuple[dict, dict]], flags: dict) -> list[str]:
    mk, out = _jload("markers.json", {}), []
    for q, _ in pairs:
        h = _qhash(q)
        for k in _need9(q):
            m = mk.get(k, {}).get(q["id"], {})
            ok = m.get("row") == h and (k != "neardup" or set(flags.get(q["id"], [])) <= set(m.get("flags", [])))
            if not ok:
                out.append(f"{q['id']}: no current {k} step")
    return out


def _bv9_post_apply(name: str, kind: str) -> None:
    if kind not in ("samefact", "topic", "neardup", "audit"):
        return
    rows = _load(WORK / "draft" / f"{name}.jsonl")
    flags = _flags9([q for q, _ in _live8()]) if kind == "neardup" else {}
    mk = _jload("markers.json", {})
    for q in rows:
        mk.setdefault(kind, {})[q["id"]] = {"row": _qhash(q), **({"flags": flags.get(q["id"], [])} if kind == "neardup" else {})}
    _jsave("markers.json", mk)


def provenance9(name: str) -> int:
    """Benchmark-8 item 10 provenance on I-COND answer keys (every value token of answer_key in the relevant chunks); first miss
    back to the writer, second miss of another version dropped. Ids and counts only."""
    _gen9_guard()
    b = _batch(name)
    if b["class"] != "i-cond":
        raise SystemExit("provenance: I-COND batches only (I-ABSTAIN rows have no relevant evidence)")
    chunks, st = benchmark.load_jsonl(benchmark.CHUNKS), _status()
    rec = _jload("provenance.json", {})
    back, drop, lines = [], [], []
    for q in _load(WORK / "draft" / f"{name}.jsonl"):
        if st.get(q["id"]) in ("dropped", "unsettled"):
            continue
        errs = provenance_problems(q, _chunk_text(q, chunks))
        if not errs:
            continue
        h = hashlib.sha256(json.dumps([q["answer_key"], q["relevant"]], ensure_ascii=False, sort_keys=True).encode()).hexdigest()
        seen = rec.setdefault(q["id"], [])
        if h not in seen:
            seen.append(h)
        (drop if len(seen) >= 2 else back).append(q["id"])
        lines += errs
    _jsave("provenance.json", rec)
    _set_status({i: "dropped" for i in drop})
    (WORK / "check").mkdir(exist_ok=True)
    (WORK / "check" / f"{name}.provenance.txt").write_text("".join(f"{x}\n" for x in lines), "utf-8")
    print(f"{name}: provenance back to writer {len(back)}: {' '.join(back)} | dropped (second miss) {len(drop)}: {' '.join(drop)}")
    return 1 if back or drop else 0


def _counts9(st: dict | None = None) -> dict:
    st = _status() if st is None else st
    c: dict = {}
    for q, b in _live8(st):
        if st.get(q["id"]) in ("agreed", "adjudicated"):
            for k in (f"{b['class']}|{_one8(q, 'lang')}", b["class"]):
                c[k] = c.get(k, 0) + 1
    return c


def status9() -> None:
    plan = _gen9_guard()
    c = _counts9()
    print("merge counts:", dict(sorted(c.items())), "| plan:", {cl: sum(b["n"] for b in plan if b["class"] == cl) for cl in BV9_CLASSES},
          "| floors: none (item 15)")


def merge_bv9(which: str) -> int:
    """`merge ident` writes holdout_v8_ident (hi9-NNN, seed-0 shuffle) and v9_expect.json (gen1_sets.v9_cells). Every check and
    the step markers run in memory first; on any failure nothing is written and only ids and numbers are printed."""
    if which != "ident":
        raise SystemExit("bv9 merge needs the set: `merge ident`")
    plan = _gen9_guard()
    chunks, st = benchmark.load_jsonl(benchmark.CHUNKS), _status()
    bmap = {b["batch"]: b for b in plan}
    live = _live8(st)
    pairs = [(q, b) for q, b in live if st.get(q["id"]) in ("agreed", "adjudicated")]
    pairs.sort(key=lambda p: ([b["batch"] for b in plan].index(p[1]["batch"]), p[0]["id"]))
    new = [q for q, _ in pairs]
    for q in new:
        q["relevant_chunk_ids"] = benchmark.resolve_chunk_ids(q, chunks)
    errs = benchmark.validate(new, chunks, full_set=False)
    if not errs:
        errs += benchmark.bv2_problems(new, chunks)
        for name in dict.fromkeys(b["batch"] for _, b in pairs):
            errs += bv9_problems([q for q, b in pairs if b["batch"] == name], bmap[name], st, chunks)
        every = [q for q, _ in live]
        errs += _marker_problems9(pairs, _flags9(every))
        mine = {q["id"] for q in new}
        open_ = sorted(i for i, v in _judged(_overlap9(every), every).items() if v != "different" and i in mine)
        errs += [f"{i}: evidence overlap flagged without a current 'different fact' verdict" for i in open_]
        errs += [e for q in new if q["expected_gate"] == "PASS" for e in provenance_problems(q, _chunk_text(q, chunks))]
    out_path = HOLDOUT_V8_IDENT
    if errs:
        print(f"{out_path.name} refused (nothing written): {len(new)} rows, {len(errs)} problems")
        for i in sorted({e.split(":")[0] for e in errs}):
            print("  " + i)
        return 1
    order = list(range(len(new)))
    random.Random(SEED).shuffle(order)  # ids do not follow batch order
    idmap, rows = {}, []
    for n, k in enumerate(order, 1):
        q = new[k]
        idmap[q["id"]] = f"{PREFIX['ident']}-{n:03d}"
        rows.append({**q, "id": idmap[q["id"]]})
    _save(out_path, rows)
    _jsave("idmap.json", {**_jload("idmap.json", {}), **idmap})
    expect = gen1_sets.v9_cells(rows)
    _jsave("v9_expect.json", expect)
    print(f"{out_path.name}: {len(rows)} questions written; count table v9_expect.json (copy into gen1_sets.V9_EXPECT and commit "
          f"before scoring)")
    print(f"description: {gen1_sets.DISCLOSURE}; the classes were chosen with Lookup-1's dev falsifiers in view | 未經人工核對")
    for cl in BV9_CLASSES:
        got = {lg: sum(b["class"] == cl and _one8(q, "lang") == lg for q, b in pairs) for lg in ("zh", "en")}
        print(f"  {cl:9} {sum(got.values()):3} / plan {sum(b['n'] for b in plan if b['class'] == cl)} (zh {got['zh']} / en {got['en']})")
    print("shortfall per batch (merged/planned, no floor):",
          {b["batch"]: f"{sum(x['batch'] == b['batch'] for _, x in pairs)}/{b['n']}" for b in plan
           if sum(x["batch"] == b["batch"] for _, x in pairs) < b["n"]} or "none")
    return 0


def brief(name: str) -> None:
    """The batch's language rule, to paste into its writer brief (Benchmark-5 item 2)."""
    b = _batch(name)
    print(f"{name}: language {b['lang']}; roles {' / '.join(b['roles'])}; doc_form asked {b['doc_form']}\n{b['phrasing']}")


def merge(which: str = "") -> int:
    if STAGE == "bv9":
        return merge_bv9(which)
    if STAGE == "bv8":
        return merge_bv8(which)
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
    if STAGE == "bv8":  # Benchmark-8: briefs come from gen8.py; no operator sample (D3)
        if cmd in ("sample", "sheet", "brief", "reset_samefact"):
            raise SystemExit(f"Benchmark-8: `{cmd}` is not part of the bv8 process (briefs: gen8.py; no human check, D3)")
        fn = {"jaccard": jaccard, "family": family, "spare": spare, "provenance": provenance, "drop_cap": drop_cap,
              "status": status8}.get(cmd, fn)
    if STAGE == "bv9":  # Benchmark-9 (Generation-1 item 15): briefs come from gen9.py; no family, cap, spare or human sample
        if cmd in ("sample", "sheet", "brief", "reset_samefact", "family", "drop_cap", "spare"):
            raise SystemExit(f"Benchmark-9: `{cmd}` is not part of the bv9 process (briefs: gen9.py; no floor, no spare, D3)")
        fn = {"jaccard": jaccard9, "provenance": provenance9, "status": status9}.get(cmd, fn)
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
