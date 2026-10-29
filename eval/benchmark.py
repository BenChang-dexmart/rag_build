#!/usr/bin/env python3
"""Benchmark V0: schema validation, ground-truth chunk resolution, metrics.

No retriever lives here. A retriever is any callable
    retriever(question: str) -> list[tuple[float, dict]]   # (score, chunk row), best first
and `run(retriever)` scores it. B0 (plain BM25) plugs in next milestone.

Ground truth is section-level: (doc_id, section_index). `relevant_chunk_ids`
is derived: chunks of that section whose text contains the authored
`evidence` substring. Run --fill after ingestion changes; --validate fails on
drift.

  python3 eval/benchmark.py --validate
  python3 eval/benchmark.py --fill        # rewrite relevant_chunk_ids
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BENCH = ROOT / "eval" / "benchmark_v1_dev.jsonl"  # BV1 dev: BV0 + holdout_b1 + new dev (MILESTONES BV1)
CHUNKS = ROOT / "index" / "chunks.jsonl"
BENCH_V2 = ROOT / "eval" / "benchmark_v2_dev.jsonl"  # BV2 item 2; v1 stays frozen for S6-S9
HOLDOUT_V2 = ROOT / "eval" / "holdout_v2.jsonl"
HOLDOUT_V3 = ROOT / "eval" / "holdout_v3.jsonl"  # Benchmark-4: fresh sealed holdout
BENCH_EN = ROOT / "eval" / "benchmark_v2_dev_en.jsonl"  # Benchmark-5 item 1: English dev slice (answerable only)
HOLDOUT_V4 = ROOT / "eval" / "holdout_v4.jsonl"  # Benchmark-5 item 1: sealed, about 35 % English
HOLDOUT_V5 = ROOT / "eval" / "holdout_v5.jsonl"  # Filter-2.5 (Benchmark-6): sealed; read only with Filter2_freeze.json parts 1 and 2 committed
HOLDOUT_V7_GATE = ROOT / "eval" / "holdout_v7_gate.jsonl"  # Benchmark-8 part A (hg8-): sealed Gate behaviour set
HOLDOUT_V7_FACT = ROOT / "eval" / "holdout_v7_fact.jsonl"  # Benchmark-8 part B (hf8-): sealed CANopen / MIT factual set
GPU1_FREEZE = ROOT / "eval" / "results" / "GPU1_freeze.json"  # holdout_v4 is scored and embedded only after this is committed


def freeze_committed(path: Path | None = None, root: Path = ROOT, keys: tuple = ()) -> bool:
    """GPU-1 items 6 / 8: the freeze file exists, is tracked by git and has no uncommitted change.
    Filter-2.6: with `keys`, it is also a JSON object holding every key (e.g. both freeze parts)."""
    import subprocess
    p = path or GPU1_FREEZE
    if not p.exists():
        return False
    if keys:
        try:
            obj = json.loads(p.read_text("utf-8"))
        except ValueError:
            return False
        if not isinstance(obj, dict) or not all(k in obj for k in keys):
            return False
    run = lambda *a: subprocess.run(["git", *a], cwd=root, capture_output=True).returncode  # noqa: E731
    return run("ls-files", "--error-unmatch", str(p)) == 0 and run("diff", "--quiet", "HEAD", "--", str(p)) == 0
NEW_V2 = ("bv2-", "ho3-", "ho4-")  # ids of questions written in BV2 (new dev, new holdout)
NEW_V5 = ("en-", "ho5-", "ho6-", "ho7-", "hg8-", "hf8-")  # Benchmark-5, -6, -7 and -8 ids; they also carry a lang:zh / lang:en note
MIN_EVIDENCE = 8  # BV2 item 5

CATEGORIES = {
    "exact_spec", "technical_identifier", "protocol_howto", "alias", "natural_language_paraphrase",
    "cross_product_disambiguation", "ambiguous", "unsupported", "third_party_contamination", "known_errata",
    "escalation",
}
# §十一 list + escalation (operator 2026-10-20). third_party_contamination is optional since the corpus has no
# third-party document (reBot removed, operator 2026-10-21); BV1 adds questions if one is added again.
REQUIRED_CATEGORIES = CATEGORIES - {"third_party_contamination"}
ANSWERABILITY = {"answerable", "ambiguous", "unanswerable"}
GATES = {"PASS", "CLARIFY", "ABSTAIN", "ESCALATE"}
FIELDS = {"id", "question", "category", "answerability", "entities", "relevant", "relevant_chunk_ids",
          "forbidden_products", "forbidden_doc_ids", "expected_gate", "answer_key", "notes"}
KS = (1, 3, 6)
# product_id -> doc_id of the current revision, from corpus.json product_id (MILESTONES B1)
PRODUCT_DOCS = {e["product_id"]: e["doc_id"] for e in json.loads((ROOT / "corpus.json").read_text("utf-8"))["documents"]
                if e.get("is_current") and e.get("enabled", True) and "product_id" in e}


def load_jsonl(path: Path) -> list[dict]:
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]


def resolve_chunk_ids(q: dict, chunks: list[dict]) -> list[str]:
    out = []
    for r in q["relevant"]:
        out += [c["chunk_id"] for c in chunks
                if c["doc_id"] == r["doc_id"] and c["section_index"] == r["section_index"] and r["evidence"] in c["text"]]
    return sorted(set(out))


def remap(qs: list[dict], chunks: list[dict]) -> list[str]:
    """Move ground truth to new section indexes after re-ingestion, using each
    entry's evidence string and section_title. An entry stays only if its
    section still has the evidence and the same title (evidence alone can match
    a different section after a shift). Entries of one question sharing
    (doc_id, evidence, section_title) move together: if exactly as many sections
    have both the evidence and the title, they are reassigned in order;
    otherwise the question is reported for a human and left unchanged (the
    human sets section_index and section_title). Returns the problems."""
    text: dict[tuple[str, int], str] = {}
    title: dict[tuple[str, int], str | None] = {}
    for c in chunks:
        text[section_of(c)] = text.get(section_of(c), "") + c["text"] + "\n"
        title.setdefault(section_of(c), c.get("section_title"))
    problems = []
    for q in qs:
        if any("section_title" not in r for r in q["relevant"]):
            problems.append(f"{q['id']}: entry without section_title (set it by hand)")
            continue
        groups: dict[tuple, list[dict]] = {}
        for r in q["relevant"]:
            groups.setdefault((r["doc_id"], r["evidence"], r.get("section_title")), []).append(r)
        for (doc, ev, ttl), rs in groups.items():
            if all(ev in text.get((doc, r["section_index"]), "") and title.get((doc, r["section_index"])) == ttl
                   for r in rs):
                continue
            cand = sorted(s for (d, s), t in text.items() if d == doc and ev in t and title[(d, s)] == ttl)
            if len(cand) == len(rs):
                for r, s in zip(sorted(rs, key=lambda r: r["section_index"]), cand):
                    r["section_index"] = s
            else:
                olds = sorted(r["section_index"] for r in rs)
                near = sorted({min(cand, key=lambda s: (abs(s - o), s)) for o in olds}) if cand else []
                problems.append(f"{q['id']}: evidence {ev!r} with section_title {ttl!r} in {doc} sections {cand}, "
                                f"question has {len(rs)} entr{'y' if len(rs) == 1 else 'ies'} at {olds}"
                                + (f"; nearest {near}" if near else ""))
    return problems


def validate(qs: list[dict], chunks: list[dict], full_set: bool = True) -> list[str]:
    """full_set=False skips the BV0 set-level checks (category coverage, must-include); used for held-out sets."""
    errs: list[str] = []
    ids = [q.get("id") for q in qs]
    if len(ids) != len(set(ids)):
        errs.append("duplicate ids")
    sections = {(c["doc_id"], c["section_index"]) for c in chunks}
    chunk_ids = {c["chunk_id"] for c in chunks}
    for q in qs:
        i = q.get("id")
        if set(q) != FIELDS:
            errs.append(f"{i}: fields {sorted(set(q) ^ FIELDS)}")
            continue
        if q["category"] not in CATEGORIES:
            errs.append(f"{i}: category {q['category']}")
        if q["answerability"] not in ANSWERABILITY:
            errs.append(f"{i}: answerability {q['answerability']}")
        if q["expected_gate"] not in GATES:
            errs.append(f"{i}: expected_gate {q['expected_gate']}")
        if q["answerability"] == "unanswerable" and q["expected_gate"] == "PASS":
            errs.append(f"{i}: unanswerable cannot expect PASS")
        if q["answerability"] == "ambiguous" and q["expected_gate"] != "CLARIFY":
            errs.append(f"{i}: ambiguous must expect CLARIFY")
        if q["answerability"] == "answerable" and q["expected_gate"] == "PASS" and not q["relevant"]:
            errs.append(f"{i}: PASS needs relevant sections")
        for r in q["relevant"]:
            if (r["doc_id"], r["section_index"]) not in sections:
                errs.append(f"{i}: no section {r['doc_id']} s{r['section_index']}")
            elif r.get("section_title", "MISSING") != next(c.get("section_title") for c in chunks
                                                            if (c["doc_id"], c["section_index"]) == (r["doc_id"], r["section_index"])):
                errs.append(f"{i}: section_title {r.get('section_title', 'MISSING')!r} does not match {r['doc_id']} s{r['section_index']}")
            elif not any(r["evidence"] in c["text"] for c in chunks
                         if c["doc_id"] == r["doc_id"] and c["section_index"] == r["section_index"]):
                errs.append(f"{i}: evidence {r['evidence']!r} not in {r['doc_id']} s{r['section_index']}")
        if set(q["relevant_chunk_ids"]) - chunk_ids:
            errs.append(f"{i}: unknown chunk ids")
        if q["relevant_chunk_ids"] != resolve_chunk_ids(q, chunks):
            errs.append(f"{i}: relevant_chunk_ids stale (run --fill)")
        for p in q["forbidden_products"] + q["entities"]["products"]:
            if p not in PRODUCT_DOCS:
                errs.append(f"{i}: unknown product {p}")
    if not full_set:
        return errs
    missing = REQUIRED_CATEGORIES - {q.get("category") for q in qs}
    if missing:
        errs.append(f"missing categories {sorted(missing)}")
    if not any(q.get("question") == "額定轉矩多少？" and q.get("expected_gate") == "CLARIFY" for q in qs):
        errs.append("missing must-include: 額定轉矩多少？ -> CLARIFY")
    return errs


# ------------------------------------------------------------------ metrics
def sealed(path: Path) -> bool:
    """BV1 rule 7 / BV2 item 2: any holdout file prints question ids only, never question text or evidence."""
    return path.name.startswith("holdout")


def full_set(path: Path) -> bool:
    """Set-level validate checks (category coverage, must-include) apply to the dev files that carry all categories;
    not to sealed holdouts and not to the answerable-only English dev slice (Benchmark-5 item 1)."""
    return not sealed(path) and path.name != BENCH_EN.name


def bv2_problems(qs: list[dict], chunks: list[dict]) -> list[str]:
    """BV2 items 4-5 on new questions: evidence length, doc_form in the evidence section but not in the question,
    identifiers never protocol names. Each problem starts with the question id."""
    text = {}
    for c in chunks:
        text[(c["doc_id"], c["section_index"])] = text.get((c["doc_id"], c["section_index"]), "") + c["text"]
    out = []
    for q in qs:
        if not q["id"].startswith(NEW_V2 + NEW_V5):
            continue
        if q["id"].startswith(NEW_V5):  # Benchmark-5 item 2: language note matches the script of the question
            lang = [n[5:] for n in q["notes"].split() if n.startswith("lang:")]
            cjk = bool(re.search(r"[\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff]", q["question"]))
            if lang not in (["zh"], ["en"]) or (lang == ["en"]) == cjk or (q["id"].startswith("en-") and lang != ["en"]):
                out.append(f"{q['id']}: lang note {lang} does not match the question")
        for r in q["relevant"]:
            if len(r["evidence"]) < MIN_EVIDENCE:
                out.append(f"{q['id']}: evidence shorter than {MIN_EVIDENCE}: {r['evidence']!r}")
        for n in q["notes"].split():
            if n.startswith("doc_form:"):
                form = n[len("doc_form:"):]
                if form in q["question"] or not any(form in text.get((r["doc_id"], r["section_index"]), "")
                                                    for r in q["relevant"]):
                    out.append(f"{q['id']}: doc_form {form!r} in the question or not in its evidence section")
        # whole token only: "6" inside "0x60A8" does not count (BV2 round 2); CJK and "-" act as boundaries
        missing = [x for x in q["entities"]["identifiers"]
                   if not re.search(rf"(?<![0-9a-z_]){re.escape(x.lower())}(?![0-9a-z_])", q["question"].lower())]
        if missing:
            out.append(f"{q['id']}: identifiers not written in the question: {missing}")
        bad = {"mit", "sdo", "pdo", "canopen", "nmt", "can", "uart", "ethercat"} & {x.lower() for x in q["entities"]["identifiers"]}
        if bad:
            out.append(f"{q['id']}: protocol names in entities.identifiers: {sorted(bad)}")
    return out


def overlap(holdout: list[dict], dev: list[dict]) -> list[str]:
    """BV2 item 6: within one (doc_id, section_index), a holdout evidence string equal to, containing or contained in
    a dev evidence string or another holdout question's (containment only when the shorter has MIN_EVIDENCE chars).
    Returns 'holdout id: other id' pairs."""
    ev = [(q["id"], r["doc_id"], r["section_index"], r["evidence"]) for q in dev + holdout for r in q["relevant"]]
    out = []
    for q in holdout:
        for r in q["relevant"]:
            a = r["evidence"]
            for oid, d, si, b in ev:
                if oid == q["id"] or (d, si) != (r["doc_id"], r["section_index"]):
                    continue
                short, long_ = sorted((a, b), key=len)
                if a == b or (len(short) >= MIN_EVIDENCE and short in long_):
                    out.append(f"{q['id']}: {oid}")
    return sorted(set(out))


def section_of(c: dict) -> tuple[str, int]:
    return (c["doc_id"], c["section_index"])


def first_rank(ranked: list[dict], relevant: set) -> int | None:
    """1-based rank of the first chunk whose section is relevant."""
    for n, c in enumerate(ranked, 1):
        if section_of(c) in relevant:
            return n
    return None


def evidence_rank(ranked: list[dict], relevant: list[dict]) -> int | None:
    """1-based rank of the first unit whose section is relevant and whose text
    holds that entry's evidence string (MILESTONES S5 rule 2)."""
    for n, c in enumerate(ranked, 1):
        if any(section_of(c) == (r["doc_id"], r["section_index"]) and r["evidence"] in c["text"] for r in relevant):
            return n
    return None


def forbidden_docs(q: dict) -> set[str]:
    return {PRODUCT_DOCS[p] for p in q["forbidden_products"]} | set(q["forbidden_doc_ids"])


def score_question(q: dict, hits: list[tuple[float, dict]], k_max: int = max(KS)) -> dict:
    hits = hits[:k_max]
    ranked = [c for _, c in hits]
    scores = [s for s, _ in hits]
    rel = {(r["doc_id"], r["section_index"]) for r in q["relevant"]}
    forb = forbidden_docs(q)
    row = {
        "id": q["id"], "category": q["category"], "answerability": q["answerability"],
        "top": [(round(s, 4), c["chunk_id"]) for s, c in hits],
        "top_score": scores[0] if scores else 0.0,
        "score_margin": (scores[0] - scores[1]) if len(scores) > 1 else None,  # undefined with <2 hits
        "retrieved_docs": sorted({c["doc_id"] for c in ranked}),
        # denominator is always k, even when fewer than k hits return (operator 2026-10-20)
        "contamination": {k: sum(c["doc_id"] in forb for c in ranked[:k]) / k for k in KS} if forb else None,
        "returned_chars": sum(len(c["text"]) for c in ranked),
    }
    if q["answerability"] == "answerable" and rel:
        r = first_rank(ranked, rel)
        row["rank"] = r
        row["hit"] = {k: r is not None and r <= k for k in KS}
        row["rr"] = 1.0 / r if r else 0.0
        e = evidence_rank(ranked, q["relevant"])
        row["evidence_rank"] = e
        row["evidence_hit"] = {k: e is not None and e <= k for k in KS}
        row["evidence_rr"] = 1.0 / e if e else 0.0
    if q["entities"]["products"] and ranked:
        row["correct_product_at_1"] = ranked[0]["doc_id"] in {PRODUCT_DOCS[p] for p in q["entities"]["products"]}
    return row


def aggregate(rows: list[dict]) -> dict:
    ans = [r for r in rows if "hit" in r]
    prod = [r for r in rows if "correct_product_at_1" in r]
    cont = [r for r in rows if r["contamination"] is not None]
    mean = lambda xs: round(sum(xs) / len(xs), 4) if xs else None  # noqa: E731
    out = {f"Hit@{k}": mean([r["hit"][k] for r in ans]) for k in KS}
    out["MRR"] = mean([r["rr"] for r in ans])
    out.update({f"EvidenceHit@{k}": mean([r["evidence_hit"][k] for r in ans]) for k in KS})
    out["EvidenceMRR"] = mean([r["evidence_rr"] for r in ans])
    out["ReturnedChars@6"] = mean([r["returned_chars"] for r in rows])
    out["CorrectProduct@1"] = mean([r["correct_product_at_1"] for r in prod])
    out.update({f"Contamination@{k}": mean([r["contamination"][k] for r in cont]) for k in KS})
    out["n_answerable_scored"] = len(ans)
    out["n_product"] = len(prod)
    out["n_contamination"] = len(cont)
    return out


def run(retriever, qs: list[dict] | None = None) -> dict:
    qs = qs if qs is not None else load_jsonl(BENCH)
    rows = [score_question(q, retriever(q["question"])) for q in qs]
    by_cat: dict[str, list] = {}
    for r in rows:
        by_cat.setdefault(r["category"], []).append(r)
    return {
        "overall": aggregate(rows),
        "by_category": {c: aggregate(v) for c, v in sorted(by_cat.items())},
        # §十二: for ambiguous / unanswerable, record distributions only; no threshold here
        "non_answerable": [{k: r[k] for k in ("id", "category", "top_score", "score_margin", "retrieved_docs")}
                           for r in rows if r["answerability"] != "answerable"],
        "rows": rows,
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--validate", action="store_true")
    ap.add_argument("--fill", action="store_true")
    ap.add_argument("--remap", action="store_true", help="move ground truth to new section indexes, then --fill")
    ap.add_argument("--file", type=Path, default=BENCH, help="question file (default: v1 dev)")
    a = ap.parse_args()
    path, seal = a.file, sealed(a.file)
    qs, chunks = load_jsonl(path), load_jsonl(CHUNKS)
    if a.remap:
        problems = remap(qs, chunks)
        for p in problems:
            print("REMAP", p.split(":")[0] if seal else p)
        if problems:
            print(f"{len(problems)} ground-truth entries need a human; benchmark file not changed")
            return 1
    if a.fill or a.remap:
        for q in qs:
            q["relevant_chunk_ids"] = resolve_chunk_ids(q, chunks)
        path.write_text("".join(json.dumps(q, ensure_ascii=False, sort_keys=True) + "\n" for q in qs),
                        encoding="utf-8", newline="\n")
    errs = validate(qs, chunks, full_set=full_set(path))
    errs = errs or bv2_problems(qs, chunks)  # BV2 checks need well-formed rows
    for e in errs:
        print("ERROR", e.split(":")[0] if seal else e)
    cats: dict[str, int] = {}
    for q in qs:
        cats[q["category"]] = cats.get(q["category"], 0) + 1
    print(f"{len(qs)} questions, {len(errs)} errors; categories {dict(sorted(cats.items()))}")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main())
