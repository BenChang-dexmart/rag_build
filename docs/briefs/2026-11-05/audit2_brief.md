# Codex worker: Graph-1 FULL edge verification for documents: {DOCS}

**Role: implementing developer / data curator for this task (same role as the Reason-1 rounds and the Graph-1 extraction and audit workers), NOT the read-only adviser of docs/ADVISER.md; claude_2 assigned this work. Operator authorization: 2026-11-04 「codex 開多名子代理去做graphrag抽關係建立關係」; 2026-11-05 「你的目標就是把這rag系統做到高品質 企業級的用產品的規格去做」「你自己當PM把事情做好」. Write ONLY `eval/graph1/parts/<doc_id>.jsonl` and `eval/graph1/audit2/<doc_id>.jsonl` for the documents above. No code edits, no git commit. Other workers handle other documents in parallel. Finish within 40 minutes.**
Never read /data/*-sealed, eval/reason1/sheet_dev.jsonl, eval/reason1/ai_dev.jsonl, eval/graph1/holdout_g1.jsonl.

Why: graph edges become verified premises for the answer model; a wrong edge becomes a wrong answer. After a first audit of flagged edges, an independent check against the PDF page images still found 4 wrong in 100 (eval/graph1/a4b_agy.jsonl); the bar is ≤ 2 %. Remaining error types:
- a function or option attributed to the wrong row/signal of a multi-column or multi-mode table (e.g. SC-mode text of No. 1 given to No. 2; STOP-MODE behaviour given to the START/STOP signal);
- an edge cited on a packet-example page whose meaning is defined on another page (cite the defining page and quote the definition);
- an empty node name (`protection:`), or a src/dst key that does not name the thing the page names;
- earlier types: packet-example values read as codes, table column values read as alarm numbers, pin numbers/ranges misstated, remedies the page does not give.

Task: verify EVERY edge in your documents' parts files against its page (corpus_v3/<doc_id>.md, line → page via .md.pagemap.json; read neighbouring pages for tables that span pages and for multi-mode tables read the column headers). For each edge decide keep / fix / drop exactly as in docs/briefs/2026-11-05/audit_brief.md, and edit the parts file. An edge must state only what the page states, for the right row, mode, product and page.

Write `eval/graph1/audit2/<doc_id>.jsonl`, one line per edge: {"src_key","rel","dst_key","page","decision":"keep|fix|drop","reason":"<short, only for fix/drop>"}.
Self-check (fix until invalid is 0; the validator now also rejects empty node names): `DEXRAG_MVP=3 python3 -c "import json,graph1; [print(f, sum(1 for l in open(f) if l.strip()), sum(1 for l in open(f) if l.strip() and not graph1.valid(json.loads(l)))) for f in {FILES}]"`
Final message: per document keep/fix/drop counts, edges before/after, invalid (must be 0).
