#!/usr/bin/env python3
"""C acceptance 4 and 6 on CPU, from the saved GPU run-2 inputs (no model):

  DEXRAG_MVP=3 python eval/c_rownum/coverage.py --run /data/Dexmart/rag/gpu_job/run2/out --out DIR [--tokenizer FILE]

1. Upper bound of C's coverage (spec rule 3: table facts printed by row number >= 95 %). The 191 kept table-row claims
   of the new sets (dev_rowq, dev_list, dev_noprod) are the ones eval/run2/assemble.py counted under W1 ON (kept, quote
   on a table row of the cited pages). For each: its target row = the row W1 bound, else the passage lines holding the
   quote; covered = that row carries a tag in the cited passage (mvp4.row_tags) and it is one row. This bounds what the
   model can name; whether it names the right tag needs the model (GPU run 3).
2. The tags the model would see: DIR/tags_new_sets.jsonl, for every passage a table claim of the new sets cited, each
   tagged line (tag, passage line).
3. Prompt length (acceptance 6): for every fact request of the run, characters and tokens (--tokenizer: a Qwen3
   tokenizer.json, a proxy for the served model's) OFF vs ON; with the run's llm_s and the model's output length a
   least-squares fit llm_s ~ a + b*input + c*output gives the input-token cost and the p95 impact.
Writes DIR/coverage.json, DIR/tags_new_sets.jsonl, DIR/uncovered.jsonl.
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "eval" / "run2"), str(ROOT / "eval" / "w1_rowprint")]
os.environ.setdefault("DEXRAG_MVP", "3")
if os.environ.get("DEXRAG_ROWNUM") or os.environ.get("DEXRAG_ROWPRINT") not in (None, "0"):
    sys.exit("refused: DEXRAG_ROWNUM must be unset and DEXRAG_ROWPRINT unset or 0")

import assemble  # noqa: E402
import mvp4  # noqa: E402
import mvp_index  # noqa: E402
import retrieve  # noqa: E402


def target(cl: dict, ps: list[dict]) -> tuple[str, list]:
    """(category, rows) of one kept table claim: the row(s) it reads and whether the cited passage tags it."""
    n = cl["passage"]
    tags = mvp4.row_tags(ps)[n - 1]
    tagged = {(d, lines[0]): t for t, (d, lines) in tags.items()}
    c = ps[n - 1]
    if cl.get("row"):
        key = (cl["row"]["doc"], cl["row"]["line"])
        return ("covered: W1 bound row is tagged" if key in tagged else "W1 bound row not tagged"), [key]
    q = mvp_index.ws(retrieve.opened(cl["quote"]).replace("\\n", " "))
    lines = c["text"].split("\n")
    rows = mvp4._line_rows(c)
    hit = [(ln, r) for ln, r in zip(lines, rows) if ln.strip().startswith("|") and mvp4.has(q, mvp_index.ws(ln))]
    keys = sorted({(c["doc_id"], r[0]) for _, r in hit if r is not None})
    if len(keys) == 1 and len({r for _, r in hit}) == 1:
        return "covered: one tagged row holds the quote", keys
    if len(keys) > 1:
        return "quote on several tagged rows (the model must pick one)", keys
    if keys:
        return "quote on a tagged row and an untagged line", keys
    if not hit:
        return "quote not on a table line of the cited passage", []
    why = collections.Counter()
    for ln, _ in hit:
        idx = [i for i in mvp4._pipe_lines(c["doc_id"]).get(
            tuple(mvp_index.ws(x) for x in __import__("lookup_v3").cells(ln)), [])
               if c["pages"][0] <= mvp4.src_lines(c["doc_id"])[i][0] <= c["pages"][-1]]
        idx = [i for i in idx if i not in mvp4._fig_lines(c["doc_id"])]
        why["source row ambiguous" if len(idx) > 1 else "source row missing" if not idx
            else mvp4.row_at(c["doc_id"], idx[0], c=True)[1]] += 1
    return "not taggable: " + "/".join(sorted(why)), []


def lstsq(xs: list[list[float]], ys: list[float]) -> list[float]:
    """Normal equations, no numpy needed (3 unknowns)."""
    k = len(xs[0])
    a = [[sum(x[i] * x[j] for x in xs) for j in range(k)] for i in range(k)]
    b = [sum(x[i] * y for x, y in zip(xs, ys)) for i in range(k)]
    for i in range(k):  # Gauss-Jordan
        p = max(range(i, k), key=lambda r: abs(a[r][i]))
        a[i], a[p], b[i], b[p] = a[p], a[i], b[p], b[i]
        for r in range(k):
            if r != i:
                f = a[r][i] / a[i][i]
                a[r] = [u - f * v for u, v in zip(a[r], a[i])]
                b[r] -= f * b[i]
    return [b[i] / a[i][i] for i in range(k)]


def pct(xs: list[float], p: float) -> float:
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(round(p * (len(xs) - 1))))]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--tokenizer", type=Path)
    a = ap.parse_args()
    tok = None
    if a.tokenizer:
        import tokenizers
        tok = tokenizers.Tokenizer.from_file(str(a.tokenizer))
    ntok = (lambda s: len(tok.encode(s).ids)) if tok else (lambda s: None)
    qs = assemble.questions([ROOT / f for f in assemble.QUESTION_FILES])
    rows = assemble.read_rows(a.run)
    by_id = {c["chunk_id"]: c for c in retrieve.load_chunks()}
    cats, per_set, unc, tag_rows = collections.Counter(), collections.defaultdict(collections.Counter), [], []
    length, fit_x, fit_y = [], [], []
    for name, r in rows:
        fact = r.get("fact") or {}
        if assemble.path_of(fact) != "fact" or "llm_raw" not in fact.get("trace", {}):
            continue
        q = qs[r["id"]]
        ps = assemble.fact_reply(q, fact, by_id, on=False)["ps"]
        off = "".join(m["content"] for m in mvp4.messages(q, ps))
        on = "".join(m["content"] for m in mvp4.messages(q, ps, rows=True))
        rec = {"id": r["id"], "set": r.get("set"), "off_chars": len(off), "on_chars": len(on),
               "tags": sum(len(t) for t in mvp4.row_tags(ps)), "wall_s": r.get("wall_s"),
               "llm_s": (fact.get("timings") or {}).get("llm_s")}
        if tok:
            rec |= {"off_tok": ntok(off), "on_tok": ntok(on), "out_tok": ntok(fact["trace"]["llm_raw"])}
            if rec["llm_s"] is not None:
                fit_x.append([1.0, rec["off_tok"], rec["out_tok"]])
                fit_y.append(rec["llm_s"])
        length.append(rec)
        if r.get("set") not in assemble.NEW_SETS:
            continue
        with assemble.rowprint(True):
            on_f = assemble.fact_reply(q, fact, by_id, on=True)
        cited = set()
        for cl in on_f.get("claims") or []:
            cite = assemble.cite_of(cl, ps)
            if not cite or not assemble.replay.table_line_hits({"quote": cl["quote"], "cite": cite}):
                continue
            cat, keys = target(cl, ps)
            cats[cat] += 1
            per_set[r["set"]][cat.split(":")[0]] += 1
            cited.add(cl["passage"])
            if not cat.startswith("covered"):
                unc.append({"id": r["id"], "set": r["set"], "passage": cl["passage"],
                            "chunk_id": ps[cl["passage"] - 1].get("chunk_id"), "category": cat,
                            "quote": cl["quote"], "rows": keys})
        tags = [[t for t, _ in lines] for lines in mvp4._tagging(ps)]
        for n in sorted(cited):
            c = ps[n - 1]
            tag_rows.append({"id": r["id"], "passage": n, "chunk_id": c.get("chunk_id"),
                             "tagged": [[t, ln] for t, ln in zip(tags[n - 1], c["text"].split("\n")) if t],
                             "untagged_table_lines": sum(1 for t, ln in zip(tags[n - 1], c["text"].split("\n"))
                                                         if not t and ln.strip().startswith("|")
                                                         and not set(ln.strip()) <= set("|-: "))})
    total = sum(cats.values())
    covered = sum(v for k, v in cats.items() if k.startswith("covered"))
    summary = {"new_sets_kept_table_claims": total, "covered_upper_bound": covered,
               "rate_upper_bound": round(covered / total, 4) if total else None,
               "categories": dict(cats.most_common()), "per_set": {k: dict(v) for k, v in per_set.items()},
               "passages_shown": len(tag_rows),
               "prompt": {"fact_requests": len(length),
                          "chars_off_mean": round(sum(x["off_chars"] for x in length) / len(length)),
                          "chars_on_mean": round(sum(x["on_chars"] for x in length) / len(length)),
                          "chars_on_max": max(x["on_chars"] for x in length),
                          "tags_mean": round(sum(x["tags"] for x in length) / len(length), 1),
                          "tags_max": max(x["tags"] for x in length)}}
    if tok:
        d = [x["on_tok"] - x["off_tok"] for x in length]
        coef = lstsq(fit_x, fit_y)
        walls = [x["wall_s"] for x in length if x["wall_s"] is not None]
        summary["prompt"] |= {"tokenizer": str(a.tokenizer), "tok_off_mean": round(sum(x["off_tok"] for x in length) / len(length)),
                              "tok_on_mean": round(sum(x["on_tok"] for x in length) / len(length)),
                              "tok_on_max": max(x["on_tok"] for x in length), "tok_delta_mean": round(sum(d) / len(d)),
                              "tok_delta_p95": pct(d, .95), "tok_delta_max": max(d),
                              "fit_llm_s": {"a": round(coef[0], 3), "s_per_input_tok": round(coef[1], 6),
                                            "s_per_output_tok": round(coef[2], 5), "n": len(fit_y)},
                              "run2_fact_wall_s_p95": pct(walls, .95),
                              "on_wall_s_p95_input_only": pct([x["wall_s"] + coef[1] * (x["on_tok"] - x["off_tok"])
                                                               for x in length if x["wall_s"] is not None], .95)}
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "coverage.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1) + "\n", "utf-8")
    dump = lambda xs: "".join(json.dumps(x, ensure_ascii=False) + "\n" for x in xs)  # noqa: E731
    (a.out / "tags_new_sets.jsonl").write_text(dump(tag_rows), "utf-8")
    (a.out / "uncovered.jsonl").write_text(dump(unc), "utf-8")
    (a.out / "prompt_lengths.jsonl").write_text(dump(length), "utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
