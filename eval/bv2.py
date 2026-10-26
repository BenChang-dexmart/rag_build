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
"""
from __future__ import annotations

import json
import math
import random
import re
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
PHRASING = {"en": "Write every question in English, as an English-speaking customer or integrator would ask it: not a "
                  "translation of a Chinese question, no sentence copied from the document, and vary how model names are "
                  "written (PJI57, PJI-57, the 57 drive, the drive name). Add notes token lang:en.",
            "zh": "Write as a real customer, Traditional Chinese first, some English mixed in, colloquial; vary how model "
                  "names are written (PJI57, pji-57, 57 那顆, the drive name); never copy a document sentence. "
                  "Add notes token lang:zh."}


def configure(stage: str) -> None:
    """--stage bv4 / bv5: work dir, id prefix and reference set (MILESTONES Benchmark-4 item 3, Benchmark-5 item 4)."""
    global STAGE, WORK
    if stage not in ("bv2", "bv4", "bv5"):
        raise SystemExit(f"unknown stage {stage}")
    STAGE = stage
    if stage != "bv2":
        WORK = WORK.parent / stage
        PREFIX["holdout"] = "ho4" if stage == "bv4" else "ho5"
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
    if STAGE in ("bv4", "bv5"):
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


def plan(which: str = "") -> None:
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
    (WORK / "status.json").write_text(json.dumps(s, sort_keys=True, indent=1) + "\n", "utf-8")


def check(name: str) -> int:
    b, chunks = _batch(name), benchmark.load_jsonl(benchmark.CHUNKS)
    path = WORK / "draft" / f"{name}.jsonl"
    qs = _load(path)
    bad = [q.get("id", "?") for q in qs if not str(q.get("id", "")).startswith(name + "-")]
    for q in qs:
        if isinstance(q.get("relevant"), list):
            q["relevant_chunk_ids"] = benchmark.resolve_chunk_ids(q, chunks)
    errs = benchmark.validate(qs, chunks, full_set=False)
    errs = errs or benchmark.bv2_problems(qs, chunks)
    ids = sorted({e.split(":")[0] for e in errs} | set(bad))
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


def apply(name: str, kind: str = "adjudicate") -> None:
    """Decisions of the adjudicator (kind adjudicate) or the same-fact agent (kind samefact):
    {id: {"action": keep|rewrite|drop|unsettled, "relevant": [...], "row": {...}}}. A rewrite is blind-verified again."""
    path = WORK / "draft" / f"{name}.jsonl"
    qs = {q["id"]: q for q in _load(path)}
    live = WORK / kind / f"{name}.json"
    if not live.exists():
        print(f"{name}: no new {kind} decisions")
        print("re-verify:")
        return
    dec = json.loads(live.read_text("utf-8"))
    n = len(list((WORK / kind).glob(f"{name}.applied*.json")))
    live.rename(WORK / kind / f"{name}.applied{n + 1}.json")  # applied once: a stale decision never hits a rewritten row
    redo, st = [], {}
    for i, d in dec.items():
        if i not in qs:
            continue
        a = d["action"]
        if a == "keep":
            qs[i]["relevant"] = d["relevant"]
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
    print(f"{name}: kept {sum(v == 'adjudicated' for v in st.values())}, rewritten {len(redo)}, "
          f"dropped {sum(v == 'dropped' for v in st.values())}, unsettled {sum(v == 'unsettled' for v in st.values())}")
    print("re-verify:", " ".join(redo))


def _drafts(st: str) -> list[dict]:
    return [q for b in json.loads((WORK / "plan.json").read_text("utf-8")) if b["set"] == st
            for q in _load(WORK / "draft" / f"{b['batch']}.jsonl")]


def _ref(st: str) -> list[dict]:
    """Questions a new `st` question must not repeat the fact of. Benchmark-5 item 3: en dev against v2 dev, holdout_v4
    against v2 dev and the merged en dev."""
    if STAGE != "bv5":
        return _v1() + _drafts("dev")
    if st == "holdout" and not benchmark.BENCH_EN.exists():
        raise SystemExit("merge the English dev set first (Benchmark-5 item 3)")
    return _v1() + (benchmark.load_jsonl(benchmark.BENCH_EN) if st == "holdout" else [])


def _overlap_pairs(ho: list[dict] | None = None, st: str = "holdout") -> list[str]:
    """BV2 item 6; in bv4 mode inside two classes (triage 9): ambiguous vs ambiguous, the rest vs the rest.
    Dropped questions do not count (merge passes the merged set). `st` is the set checked (bv5 also checks dev)."""
    status = _status()
    ho = [q for q in _drafts(st) if status.get(q["id"]) != "dropped"] if ho is None else ho
    ref = _ref(st)
    if STAGE == "bv5":  # Benchmark-4 item 2 reused: an ambiguous question is not a fact test; new questions are answerable only
        ref = [q for q in ref if q["category"] != "ambiguous"]
    if STAGE != "bv4":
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


def brief(name: str) -> None:
    """The batch's language rule, to paste into its writer brief (Benchmark-5 item 2)."""
    b = _batch(name)
    print(f"{name}: language {b['lang']}; roles {' / '.join(b['roles'])}; doc_form asked {b['doc_form']}\n{b['phrasing']}")


def merge(which: str = "") -> int:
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
    if fn is None:
        print(__doc__)
        return 2
    return fn(*rest) or 0


if __name__ == "__main__":
    sys.exit(main())
