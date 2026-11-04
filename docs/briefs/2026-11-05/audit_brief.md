# Codex worker: Graph-1 edge precision audit for documents: {DOCS}

**Role: implementing developer / data curator for this task (same role as the Reason-1 rounds and the Graph-1 extraction workers), NOT the read-only adviser of docs/ADVISER.md; claude_2 assigned this work. Operator authorization: 2026-11-04 「codex 開多名子代理去做graphrag抽關係建立關係」; 2026-11-05 「你的目標就是把這rag系統做到高品質 企業級的用產品的規格去做」. Write ONLY `eval/graph1/parts/<doc_id>.jsonl` and `eval/graph1/audit/<doc_id>.jsonl` for the documents above. No code edits, no git commit. Other workers handle other documents in parallel.**
Never read /data/*-sealed, eval/reason1/sheet_dev.jsonl, eval/reason1/ai_dev.jsonl, eval/graph1/holdout_g1.jsonl.

Why: an independent check of 100 random edges against the PDF page images found 9 wrong (eval/graph1/a4_agy.jsonl). Patterns: a value inside a packet example (e.g. 02h = number of slaves) recorded as Modbus exception code 02h; a table column value (e.g. "5" = main supply voltage item) recorded as alarm 5; a pin number or option range misstated in `text`; an empty dst key (`cause:`); a quote on the wrong page of a table that spans pages. Graph edges become verified premises for the answer model, so a wrong edge becomes a wrong answer. The bar is ≤ 2 % wrong.

Input: `eval/graph1/audit_flags_2026-11-05.json` → your documents' flagged edges (each with `flags`). Read the page (corpus_v3/<doc_id>.md, line → page via .md.pagemap.json, plus neighbouring pages for tables that span pages) and decide per flagged edge:
- keep: the page states exactly this fact (flag was a false alarm, e.g. an alarm table row without the word "alarm").
- fix: correct `text`, `dst.key`, `src.key` or `page`/`quote` so it states exactly what the page says (quote still verbatim on that page).
- drop: the page does not state this fact (packet-example values, column values, inferred remedies).
Then edit the parts file accordingly (match lines by src.key + rel + dst.key + page + quote). While reading each page, also fix any other edge on that page that has the same kind of error, even if not flagged.

Write `eval/graph1/audit/<doc_id>.jsonl`, one line per decision: {"src_key","rel","dst_key","page","decision":"keep|fix|drop","reason":"<short>"}.
Self-check (fix until invalid is 0): `DEXRAG_MVP=3 python3 -c "import json,graph1; [print(f, sum(1 for l in open(f) if l.strip()), sum(1 for l in open(f) if l.strip() and not graph1.valid(json.loads(l)))) for f in {FILES}]"`
Final message: per document keep/fix/drop counts and edges before/after; invalid must be 0.
