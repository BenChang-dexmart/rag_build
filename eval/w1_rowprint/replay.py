#!/usr/bin/env python3
"""W1 CPU acceptance (docs/briefs/2026-12-15/fable-gate3-pivot.md 五, checks 1-6) on GPU run 1's stored replies.

  DEXRAG_MVP=3 python3 eval/w1_rowprint/replay.py [--run1 DIR]

run1 stores each reply's kept claims (text, doc_id, pages, quote) but not the model's raw output or the dropped
quotes, so the replay re-renders the kept claims only: the fact reply is <lead lines> + render(claims); the lead lines
come from the gates and are left as stored. Outputs go to this folder (one JSON per check) and a summary to stdout.
"""
from __future__ import annotations

import argparse
import collections
import functools
import glob
import json
import os
import random
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(ROOT))
os.environ.setdefault("DEXRAG_MVP", "3")
os.environ.pop("DEXRAG_ROWPRINT", None)
os.environ.pop("DEXRAG_ONESERIES", None)  # W2 off too: check 1 replays both switches off

import mvp4  # noqa: E402
import mvp_index  # noqa: E402

SETS = ("dev", "dev_sibling", "dev_unstated", "dev_layout", "dev_proto", "dev_neg", "dev_overlap", "dev_table", "sib2_off")
SEED = 20261215
FOCUS = ("ds2-001", "ds3-018")


def switch(on: bool) -> None:
    if on:
        os.environ["DEXRAG_ROWPRINT"] = "1"
    else:
        os.environ.pop("DEXRAG_ROWPRINT", None)


def questions(ids: set[str]) -> dict[str, str]:
    """id -> question text from the eval question files; an id with two different texts stops the replay."""
    out: dict[str, set[str]] = collections.defaultdict(set)
    for f in glob.glob(str(ROOT / "eval" / "**" / "*.jsonl"), recursive=True):
        for line in Path(f).read_text("utf-8").splitlines():
            try:
                r = json.loads(line)
            except ValueError:
                continue
            if isinstance(r, dict) and r.get("id") in ids and isinstance(r.get("question"), str):
                out[r["id"]].add(r["question"])
    bad = sorted(i for i, v in out.items() if len(v) > 1) + sorted(ids - set(out))
    if bad:
        sys.exit(f"question text missing or ambiguous: {bad[:10]}")
    return {i: next(iter(v)) for i, v in out.items()}


def s1_path(r: dict) -> bool:
    """The reply came from the S1 per-group path, where answer() runs with rows=False (no row printing)."""
    tr = r["fact"].get("trace") or {}
    return "s1" in tr or str(tr.get("gate") or "").startswith("s1_")


def kept(claims: list[dict]) -> list[dict]:
    return [cl | {"cite": [cl["doc_id"], *cl["pages"]]} for cl in claims]


def kind(cls: list[dict]) -> str:
    return "concise" if len(cls) == 1 else "detailed"


def with_rows(cls: list[dict]) -> list[dict]:
    """The claims as W1's check() leaves them: a claim in scope carries its row (the same function check() calls)."""
    out = []
    for cl in cls:
        row = mvp4.claim_row(cl["cite"], cl["quote"], cl["text"])
        out.append(cl | {"row": row} if row else cl)
    return out


def table_line_hits(cl: dict) -> bool:
    """The claim quotes a table row: its quote is on some pipe row of the cited pages (Fable's 505-sentence count)."""
    doc, a, b = cl["cite"]
    q = mvp_index.ws(mvp4.retrieve.opened(cl["quote"]).replace("\\n", " "))
    return bool(q) and any(a <= r[1] <= b and mvp4.has(q, r[4]) for r in mvp4.table_rows(doc))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run1", default="/data/Dexmart/rag/gpu_job/run1/out")
    a = ap.parse_args()
    rows = []
    for s in SETS:
        for line in Path(a.run1, s, "matrix.jsonl").read_text("utf-8").splitlines():
            rows.append((s, json.loads(line)))
    qs = questions({r["id"] for _, r in rows})

    # check 1: switch off, every stored reply rebuilt byte for byte
    switch(False)
    c1 = collections.Counter()
    c1_bad, on_rows, changed = [], [], []
    for s, r in rows:
        lg = mvp4.lang(qs[r["id"]])
        fact, final = r["fact"], r["reply"]
        c1["rows"] += 1
        if fact.get("status") != "answer" or not fact.get("claims"):
            c1["no claims (reply is a fixed wording)"] += 1
            on_rows.append((s, r, lg, None, None))
            continue
        cls = kept(fact["claims"])
        block = mvp4.render(lg, cls, kind(cls))
        if not fact["reply"].endswith(block):
            c1_bad.append(r["id"])
            continue
        lead = fact["reply"][:len(fact["reply"]) - len(block)]
        rebuilt_fact = lead + block
        rebuilt_final = final["reply"] if final["reply"] != fact["reply"] else rebuilt_fact
        if rebuilt_fact != fact["reply"] or rebuilt_final != final["reply"]:
            c1_bad.append(r["id"])
            continue
        c1["claim block re-rendered identical"] += 1
        on_rows.append((s, r, lg, lead, block))
    c1["identical"] = c1["rows"] - len(c1_bad)

    # checks 1 (on side) and 2: switch on, rows matched, replies that change
    switch(True)
    c2 = collections.Counter()
    reasons = collections.Counter()
    for s, r, lg, lead, block in on_rows:
        if block is None:
            continue
        if s1_path(r):
            c2["S1 path replies (W1 off there, unchanged)"] += 1
            continue
        cls = kept(r["fact"]["claims"])
        for cl in cls:
            c2["kept claims"] += 1
            if not table_line_hits(cl):
                continue
            c2["table-row claims"] += 1
            row, why = mvp4.table_row(cl["cite"][0], cl["cite"][1], cl["cite"][2], cl["quote"])
            if mvp4.formulas(cl["text"]):
                why = "sentence writes a formula"
                row = None
            if row:
                c2["matched to one row with header"] += 1
            else:
                reasons[why] += 1
        new_block = mvp4.render(lg, with_rows(cls), kind(cls))
        new_fact = lead + new_block
        final = r["reply"]["reply"]
        further = final != r["fact"]["reply"]
        new_final = final.replace(block, new_block) if further else new_fact
        if new_fact != r["fact"]["reply"]:
            c2["fact replies changed"] += 1
            if further and block not in final:
                c2["further-step replies not covered (reply printed by reason.py)"] += 1
            changed.append({"set": s, "id": r["id"], "before": final, "after": new_final})
    c2["match rate"] = round(c2["matched to one row with header"] / c2["table-row claims"], 4)
    (HERE / "replay_on_changed.jsonl").write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in changed), "utf-8")

    # check 3: binding invariant over every table of the corpus
    switch(True)
    c3 = collections.Counter()
    excluded, broken = [], []
    marker_rows = []
    marker_rx_rows_skipped = 0
    for f in sorted((ROOT / "corpus_v3" / "src").glob("*.md")):
        doc = f.stem
        sl = mvp4.src_lines(doc)
        for t, tab in mvp4.row_tables(doc).items():
            c3["tables"] += 1
            if tab["problem"]:
                excluded.append({"doc": doc, "table": t, "page": sl[tab["first"]][0], "title": tab["title"],
                                 "problem": tab["problem"], "rows": len(tab["rows"])})
                marker_rx_rows_skipped += sum(any(rx.search(mvp4.row_cell(sl[i][2])) for _, rx in mvp4.ROW_MARKERS)
                                              for i in tab["rows"])
                continue
            c3["tables printable"] += 1
            for i in tab["rows"]:
                c3["data rows"] += 1
                row, why = mvp4.row_at(doc, i)
                if row is not None and row["line"] != i:
                    c3["second piece of a split row (printed with the first)"] += 1
                    continue
                if row is None:
                    c3[f"row excluded: {why}"] += 1
                    marker_rx_rows_skipped += any(rx.search(mvp4.row_cell(sl[i][2])) for _, rx in mvp4.ROW_MARKERS)
                    continue
                c3["rows printed"] += 1
                import lookup_v3
                pieces = [[mvp4.row_cell(x) for x in lookup_v3.cells(sl[j][2])] for j in row["lines"]]
                cells = [mvp4.row_cell(functools.reduce(lookup_v3._cell, col)) for col in zip(*pieces)]
                cite = [doc, *row["pages"]]
                for lg in ("zh", "en"):
                    text = mvp4.row_line(lg, row, cite)
                    first = text.split("\n")[0]
                    sep = "｜" if lg == "zh" else " | "
                    head = row["title"] + (f"（{row['applies']}）" if row["applies"] else "")
                    want = sep.join([head] + [(f"{h}={v}" if h else v) for h, v in zip(tab["names"], cells) if v]
                                    + tab["notes"]) + f"（{mvp4.where(lg, *cite)}）"
                    # the printed cells, in column order, are the source line (no value lost, added or moved), and the
                    # line is title, then each non-empty cell right after its own column name, then the table notes
                    ok = (first == want and bool(row["title"]) and first.startswith(row["title"])
                          and (len(pieces) > 1 or mvp_index.ws(" ".join(cells)) == mvp_index.ws(sl[i][2].replace(r"\|", "|")))
                          and all(not x or x in v for piece in pieces for x, v in zip(piece, cells))
                          and [h for h, _ in row["pairs"]] == [h for h, v in zip(tab["names"], cells) if v])
                    if not ok:
                        broken.append({"doc": doc, "line": i, "lg": lg, "printed": first, "want": want})
                if row["markers"]:
                    marker_rows.append({"doc": doc, "page": row["page"], "line": i + 1, "source_row": sl[i][2],
                                        "markers": row["markers"], "printed_zh": mvp4.row_line("zh", row, cite)})
    c3["printed rows breaking the invariant"] = len(broken)
    # 3b: the same rows paired by lookup_v3's own parser (its header per table block, Bit sub-header names, numbering)
    import lookup_v3
    c3b, disagree = collections.Counter(), []
    for rec in lookup_v3.load():
        if rec["kind"] != "table" or rec.get("parts") or rec.get("cont"):
            continue
        sl = mvp4.src_lines(rec["doc_id"])
        hits = [i for i, (p, _, raw) in enumerate(sl) if p == rec["page"] and raw.startswith("|")
                and lookup_v3.cells(raw) == rec["row"]]
        if len(hits) != 1:
            continue
        row, _ = mvp4.row_at(rec["doc_id"], hits[0])
        if row is None or len(row["lines"]) > 1:
            c3b["lookup row not printed by W1"] += 1
            continue
        c3b["rows compared"] += 1
        names = rec.get("names") or lookup_v3.numbered(rec["header"])
        want = [[n, mvp4.row_cell(v)] for n, v in zip(names, rec["row"]) if mvp4.row_cell(v)]
        if want == row["pairs"]:
            c3b["same pairs"] += 1
        else:
            disagree.append({"doc": rec["doc_id"], "page": rec["page"], "id": rec["id"], "lookup": want, "w1": row["pairs"]})
    c3b["different pairs"] = len(disagree)
    (HERE / "binding_vs_lookup_disagree.json").write_text(json.dumps(disagree, ensure_ascii=False, indent=1), "utf-8")
    c3["rows with a marker regex hit left on the old path (excluded tables or rows)"] = marker_rx_rows_skipped
    (HERE / "binding_excluded_tables.json").write_text(json.dumps(excluded, ensure_ascii=False, indent=1), "utf-8")
    (HERE / "binding_broken.json").write_text(json.dumps(broken, ensure_ascii=False, indent=1), "utf-8")

    # check 4: every marker row prints one marker line per marker cell; fixed-seed 40-row sample for the PDF check
    c4 = collections.Counter()
    for m in marker_rows:
        c4["marker rows"] += 1
        ok = m["printed_zh"].split("\n")[1:] == [cell for _k, cell in m["markers"]]  # one line per marker cell, the cell itself
        c4["marker lines match marker cells" if ok else "marker lines missing"] += 1
    (HERE / "marker_rows.json").write_text(json.dumps(marker_rows, ensure_ascii=False, indent=1), "utf-8")
    sample = random.Random(SEED).sample(marker_rows, 40)
    (HERE / "marker_sample40.json").write_text(json.dumps(
        {"seed": SEED, "from": "marker_rows.json", "check": "for each row, open the PDF page: is the source row the "
         "printed row, and does each marker line (the line under the row) hold the marker text the PDF prints in that row? count correct / "
         "wrongly marked / missing", "rows": sample}, ensure_ascii=False, indent=1), "utf-8")

    # check 5: neighbour-row swap on 30 kept claims in scope
    pool = []
    for s, r, lg, lead, block in on_rows:
        if block is None or s1_path(r):
            continue
        for cl in kept(r["fact"]["claims"]):
            if mvp4.claim_row(cl["cite"], cl["quote"], cl["text"]):
                pool.append((r["id"], cl))
    random.Random(SEED).shuffle(pool)
    c5, swaps = collections.Counter(), []
    for qid, cl in pool:
        if c5["pass"] + c5["fail"] == 30:
            break
        row = mvp4.claim_row(cl["cite"], cl["quote"], cl["text"])
        doc = row["doc"]
        tab_rows = next(t["rows"] for t in mvp4.row_tables(doc).values() if row["line"] in t["rows"])
        k = tab_rows.index(row["line"])
        cand = [tab_rows[j] for j in (k + 1, k - 1) if 0 <= j < len(tab_rows)]
        nb = next((i for i in cand if mvp4.row_at(doc, i)[0]), None)
        if nb is None:
            c5["no printable neighbour"] += 1
            continue
        sl = mvp4.src_lines(doc)
        nrow, _ = mvp4.row_at(doc, nb)
        # the neighbour quote takes the cells at the positions the original quote covered (a model quotes a few cells)
        import lookup_v3
        q = mvp_index.ws(mvp4.retrieve.opened(cl["quote"]))
        own = [mvp_index.ws(x) for x in lookup_v3.cells(sl[row["line"]][2])]
        theirs = [mvp_index.ws(x) for x in lookup_v3.cells(sl[nb][2])]
        cols = [j for j, x in enumerate(own) if x and mvp4._bounded(x, q)]
        nquote = " ".join(theirs[j] for j in cols if j < len(theirs) and theirs[j]) or sl[nb][1]
        swapped = mvp4.claim_row([doc, *nrow["pages"]], nquote, cl["text"])
        if swapped is None:  # the neighbour's text is on another line of those pages too: W1 leaves it to the old path
            c5["neighbour quote not unique (old path, not counted)"] += 1
            continue
        pairs_text = " ".join(f"{h}={v}" for h, v in (swapped or {}).get("pairs", []))
        values = " ".join(v for _, v in (swapped or {}).get("pairs", []))  # column names are shared by both rows
        foreign = {t for t in mvp4.num_tokens(cl["text"]) if t not in mvp4.num_tokens(sl[nb][1])
                   and not mvp4.tok_in(t, mvp4.num_tokens(sl[nb][1]))}
        leaked = sorted(t for t in foreign if t in mvp4.num_tokens(values))
        ok = bool(swapped) and swapped["line"] == nrow["line"] and swapped["pairs"] == nrow["pairs"] and not leaked
        c5["pass" if ok else "fail"] += 1
        swaps.append({"id": qid, "quote": cl["quote"], "neighbour_quote": nquote, "neighbour_line": nb + 1, "printed": pairs_text,
                      "claim_numbers_not_in_neighbour": sorted(foreign), "leaked": leaked, "ok": ok})
    (HERE / "swap30.json").write_text(json.dumps(swaps, ensure_ascii=False, indent=1), "utf-8")

    # check 6: ds2-001, ds3-018
    focus = []
    for s, r, lg, lead, block in on_rows:
        if r["id"] not in FOCUS:
            continue
        cls = with_rows(kept(r["fact"]["claims"]))
        switch(True)
        on = lead + mvp4.render(lg, cls, kind(cls))
        focus.append({"id": r["id"], "chunk_ids": r["fact"]["trace"]["chunk_ids"],
                      "claims": [{"quote": cl["quote"], "cite": cl["cite"], "row_line": cl["row"]["line"] + 1 if cl.get("row") else None,
                                  "source_row": mvp4.src_lines(cl["cite"][0])[cl["row"]["line"]][2] if cl.get("row") else None}
                                 for cl in cls],
                      "reply_off": r["fact"]["reply"], "reply_on": on})
    (HERE / "focus_ds2-001_ds3-018.json").write_text(json.dumps(focus, ensure_ascii=False, indent=1), "utf-8")
    switch(False)

    summary = {"check1_switch_off": dict(c1), "check1_mismatch_ids": c1_bad, "check2_match": dict(c2),
               "check2_unmatched_reasons": dict(reasons), "check3_binding": dict(c3),
               "check3b_vs_lookup_v3": dict(c3b),
               "check3_excluded_tables": len(excluded),
               "check3_excluded_by_problem": dict(collections.Counter(e["problem"] for e in excluded)),
               "check4_markers": dict(c4), "check5_swap": dict(c5)}
    (HERE / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1), "utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=1))
    for f in focus:
        print(f"--- {f['id']}\nOFF:\n{f['reply_off']}\nON:\n{f['reply_on']}")
    return 0 if not c1_bad and not broken else 1


if __name__ == "__main__":
    sys.exit(main())
