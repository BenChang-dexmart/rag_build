# agy task: A4c — re-check 100 (after FULL verification of every edge) Graph-1 edges against the PDF page images (write only the file named below)

Repo /data/Dexmart/rag. Plan docs/GRAPH_ROADMAP.md item A4; spec docs/MILESTONES.md "## Graph-1" item 2 (agy checks a stratified sample against the PDF page images, a different model family from the drafter).
Never read /data/*-sealed, /data/graph1-sealed, eval/reason1/sheet_dev.jsonl, eval/reason1/ai_dev.jsonl, eval/graph1/holdout_g1.jsonl.

Input: eval/graph1/a4c_sample.jsonl (100 lines: i, doc_id, page, fact, text, quote). The PDF for each doc_id is listed in corpus_v3/docs.json (paths relative to corpus_v3/). Render or open that PDF page (page numbers are 1-based PDF pages) and look at the page image, not only the extracted text.

For each line decide:
- ok: the page shows the quote (or the same table row) and the fact/text says what the page says (same alarm number, blink count, signal, value, unit, cause, remedy; same product).
- wrong_fact: the page is right but the fact or text misstates it (wrong number, wrong cause paired with the alarm, wrong unit, wrong direction, a remedy the page does not give).
- wrong_page: the quoted content is not on that page.
- unclear: the page image cannot settle it.

Write eval/graph1/a4c_agy.jsonl, one line per input in order: {"i":n,"verdict":"ok|wrong_fact|wrong_page|unclear","pdf_says":"<short: what the page shows>","note":"<short>"}.
Final message: counts per verdict and the i of every non-ok line.
