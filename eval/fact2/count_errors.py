#!/usr/bin/env python3
"""Offline Fact-2 2b/2c audit. No retrieval, generation, or production edits.

Quantity correspondence in 2b needs analyst review; numeric differences alone
are not contradictions. --review supplies the reviewed partition of twin IDs.
Sealed runs emit counts and question IDs only, including on stdout.
"""
from __future__ import annotations

import argparse
import ast
import copy
import hashlib
import inspect
import itertools
import json
import os
from pathlib import Path
import re
import sys
import unicodedata

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
os.environ["DEXRAG_MVP"] = "3"
sys.path.insert(0, str(ROOT))
import mvp4 as M  # noqa: E402


def without_neighbouring_line():
    """Compile check() with only its PH-6 fallback removed, in a private namespace.

    Retain that branch's existing failure return. Fail closed if its AST changes.
    All quote, question-restatement, header, hex, and citation logic stays intact.
    """
    tree = ast.parse(inspect.getsource(M.check))
    branches = [n for n in tree.body[0].body if isinstance(n, ast.If)
                and isinstance(n.test, ast.Name) and n.test.id == "missing"]
    assert len(branches) == 2, "Unexpected checker structure"
    branch = branches[-1]
    assert isinstance(branch.body[-1], ast.Return)
    calls = [n for n in ast.walk(branch) if isinstance(n, ast.Call)]
    assert any(isinstance(n.func, ast.Name) and n.func.id == "cite_of" for n in calls)
    assert any(isinstance(n, ast.Constant) and n.value == "quote_extra" for n in ast.walk(branch))
    branch.body = branch.body[-1:]
    namespace = dict(M.__dict__)
    exec(compile(ast.fix_missing_locations(tree), "<check-without-ph6>", "exec"), namespace)
    return namespace["check"], ast.unparse(tree)


NUMBER = re.compile(r"(?<![A-Za-z0-9])(?:0x[0-9a-f]+|\d[0-9a-f]*h)(?![A-Za-z0-9])"
                    r"|(?<![A-Za-z0-9])[-+]?\d+(?:\.\d+)?", re.I)


def numbers(text):
    """Candidate screening only: preserve signs; equate leading-zero hex values."""
    from decimal import Decimal
    out = set()
    for match in NUMBER.finditer(unicodedata.normalize("NFKC", text)):
        token = match[0].lower()
        value = (int(token[:-1] if token.endswith("h") else token[2:], 16)
                 if token.endswith("h") or token.startswith("0x") else Decimal(token))
        out.add(str(Decimal(value).normalize()))
    return out


def twin_pairs(claims, metadata):
    return [(i, j) for i, j in itertools.combinations(range(len(claims)), 2)
            if metadata[claims[i]["cite"][0]]["product_id"] == metadata[claims[j]["cite"][0]]["product_id"]
            and {metadata[claims[k]["cite"][0]]["language"] for k in (i, j)} == {"zh", "en"}]


def different_table_row(checked, chunks):
    """Inspect the actual fallback line, allowing a canonical split-row continuation.

    A heading/prose supplement is not a different table row. Equal row keys alone
    do not establish a continuation: split_row() must identify both physical rows
    as the same logical row spanning the same two pages.
    """
    c = chunks[checked["passage"] - 1]
    quote, extra = M.mvp_index.ws(checked["quote"]), checked["quote_extra"]
    original = [line for line in c["text"].splitlines()
                if line.startswith("|") and M.has(quote, M.mvp_index.ws(line))]
    qcite = M.cite_of(c, quote, checked["text"])
    order = [checked["passage"] - 1] + [i for i in range(len(chunks)) if i != checked["passage"] - 1]
    selected = None
    for i in order:
        other = chunks[i]
        if other["doc_id"] != c["doc_id"]:
            continue
        for line in other["text"].splitlines():
            if M.mvp_index.ws(line) != extra:
                continue
            ecite = M.cite_of(other, extra, checked["text"])
            if max(qcite[1], ecite[1]) - min(qcite[2], ecite[2]) <= 1:
                selected = line, ecite
                break
        if selected:
            break
    assert selected is not None, "Cannot locate PH-6 supplement"
    line, ecite = selected
    if not original or not line.startswith("|"):
        return False, "heading_or_prose_supplement", original, line
    if any(M.mvp_index.ws(row) == extra for row in original):
        return False, "same_physical_row", original, line
    key = line.split("|")[1].strip()
    if (qcite == ecite and qcite[1] < qcite[2] and key
            and any(row.split("|")[1].strip() == key for row in original)):
        return False, "same_logical_row_across_page_break", original, line
    return True, "different_table_row", original, line


def load(path):
    return [json.loads(line) for line in path.read_text("utf-8").splitlines() if line.strip()]


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def analyse(answers, questions, review, sealed=False):
    strict, strict_source = without_neighbouring_line()
    metadata = json.loads((ROOT / "corpus_v3/docs.json").read_text("utf-8"))["docs"]
    by_id = {c["chunk_id"]: c for c in M.retrieve.load_chunks()}
    qs = {q["id"]: q["question"] for q in load(questions)}
    rows = load(answers)
    assert len({r["id"] for r in rows}) == len(rows), "Expected one reply per question"
    twins, numeric_candidates, dependent, details = [], [], [], []
    claims_count = 0
    for r in rows:
        pairs = twin_pairs(r["claims"], metadata)
        if pairs:
            twins.append(r["id"])
            if any(numbers(r["claims"][i]["text"]) and numbers(r["claims"][j]["text"])
                   and numbers(r["claims"][i]["text"]) != numbers(r["claims"][j]["text"])
                   for i, j in pairs):
                numeric_candidates.append(r["id"])
            if not sealed:
                details.append({"id": r["id"], "kind": "twins", "claims": r["claims"],
                                "cross_language_claim_pairs": [[i + 1, j + 1] for i, j in pairs]})
        chunks = [M.passage(cid, by_id) for cid in r.get("chunk_ids") or []]
        for i, claim in enumerate(r["claims"], 1):
            claims_count += 1
            raw = {k: v for k, v in claim.items() if k not in ("cite", "quote_extra", "reason")}
            on, off = copy.deepcopy(raw), copy.deepcopy(raw)
            passed = M.check(on, chunks, qs[r["id"]])
            failed = strict(off, chunks, qs[r["id"]])
            assert not isinstance(passed, str), "A stored kept claim fails the current checker"
            if not isinstance(failed, str):
                assert passed == failed, "Citation changed without PH-6"
                continue
            assert failed.startswith("numbers not in quote:"), "Unexpected ablation rejection"
            assert "quote_extra" in on, "PH-6 did not add its supporting line"
            different, basis, quoted_rows, extra_row = different_table_row(on, chunks)
            dependent.append({"id": r["id"], "claim_index": i, "different_table_row": different})
            if not sealed:
                details.append({"id": r["id"], "kind": "ph6_only", "claim_index": i,
                                "claim": on, "without_ph6": failed, "basis": basis,
                                "different_table_row": different, "quoted_rows": quoted_rows,
                                "extra_row": extra_row, "passages": chunks})
    decisions = json.loads(review.read_text("utf-8"))
    yes, no = decisions["number_disagreement_ids"], decisions["no_number_disagreement_ids"]
    assert len(set(yes)) == len(yes) and len(set(no)) == len(no), "Duplicate review IDs"
    assert not set(yes) & set(no) and set(yes) | set(no) == set(twins), "Review must partition twin replies"
    assert set(yes) <= set(numeric_candidates), "Reviewed disagreement lacks a numeric candidate"
    wrong = [r for r in dependent if r["different_table_row"]]
    summary = {
        "reply_count": len(rows), "kept_claim_count": claims_count,
        "twins_reply_count": len(twins), "twins_reply_share": len(twins) / len(rows),
        "twins_reply_ids": twins, "number_disagreement_reply_count": len(yes),
        "number_disagreement_ids": sorted(yes), "no_number_disagreement_ids": sorted(no),
        "ph6_only_claim_count": len(dependent),
        "ph6_only_reply_count": len({r["id"] for r in dependent}),
        "ph6_only_ids": sorted({r["id"] for r in dependent}),
        "different_table_row_claim_count": len(wrong),
        "different_table_row_ids": sorted({r["id"] for r in wrong}),
        "same_row_or_non_table_ids": sorted({r["id"] for r in dependent if not r["different_table_row"]}),
        "kept_claim_recheck_failure_count": 0,
    }
    provenance = {"inputs": {str(p): digest(p) for p in (answers, questions, review,
                  ROOT / "mvp4.py", ROOT / "corpus_v3/docs.json", Path(__file__))},
                  "ablated_checker_sha256": hashlib.sha256(strict_source.encode()).hexdigest()}
    return summary, details, provenance


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("answers", "questions", "review", "out"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--sealed", action="store_true")
    args = parser.parse_args()
    # Resolve links before checking the output boundary. Never write sealed details
    # to stdout, a repository artifact, a cache, or an exception message.
    sealed_dir = re.compile(r"/data/[^/]*-sealed(?:/|$)", re.I)
    sealed_input = any(sealed_dir.search(path) or sealed_dir.search(path.replace("\\", "/"))
                       for path in (str(p.resolve()) for p in (args.answers, args.questions)))
    if sealed_input and not args.sealed:
        parser.error("Sealed input requires --sealed")
    allowed = (args.answers.resolve().parent if args.sealed else ROOT / "gpu_job/fact2_recheck")
    if not args.out.resolve().is_relative_to(allowed.resolve()):
        parser.error("Output is outside the allowed analysis directory")
    try:
        summary, details, provenance = analyse(args.answers, args.questions, args.review, args.sealed)
    except Exception as exc:
        # Input-dependent tracebacks can expose sealed data (e.g. a JSON decode error).
        if args.sealed:
            raise SystemExit("Sealed analysis failed; no input content emitted (" + type(exc).__name__ + ")") from None
        raise
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", "utf-8")
    if not args.sealed:
        args.out.with_suffix(".details.json").write_text(json.dumps(details, ensure_ascii=False, indent=2) + "\n", "utf-8")
        args.out.with_suffix(".provenance.json").write_text(json.dumps(provenance, ensure_ascii=False, indent=2) + "\n", "utf-8")
    print(json.dumps(summary, ensure_ascii=False))


if __name__ == "__main__":
    main()
