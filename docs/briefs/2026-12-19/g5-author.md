# Work order for a G5 question author (one of four, 100 slots each)

GOAL: write one customer question with its answer key for every slot in your file. This is a sealed, single-use acceptance set: a wrong key costs the product its exam, and a leak spoils it.

READ: `/data/Dexmart/rag/docs/briefs/2026-12-19/g5-set.md` (composition and the question rules under 「題目規則」; binding). Your slots: `/data/gate5-sealed/slots/slots_N.json`.
ALLOWED SOURCES: `/data/tmp/dx/h1/corpus_v3/src/*.md` and the manual PDFs in `/data/Dexmart/rag/驅動器手冊2/` (look at the page image when a table is unclear). Read nothing else: no other file under `/data/*-sealed`, no `eval/**/dev_*`, no `gpu_job`, no reviews or reports, no other author's file. Do not run or look at the RAG system.

TOOLS (run in `/data/tmp/dx/h1`; change nothing there):
- `DEXRAG_MVP=3 /data/Dexmart/rag/.venv/bin/python -m eval.g5set.show /data/gate5-sealed/slots/slots_N.json G5f-001` prints the slot's table or text with pages, and tables with the same header elsewhere; add an index to see a spare.
- `... -m eval.g5set.show --grep 'REGEX' [doc_id]` searches all manuals. Use it on EVERY question: does another manual, series, section or language print a different value for what you ask? Then name the series or model in the question so the answer is unique, and say so in `expected`. For `abstain` it is the proof that nothing answers it (search Chinese and English terms).
- `... -m eval.g5set.check /data/gate5-sealed/slots /data/gate5-sealed/authors/author_N.jsonl` checks your file; it must end with 0 errors.

OUTPUT: `/data/gate5-sealed/authors/author_N.jsonl`, one JSON object per line, exactly these keys:
`id` (slot), `lang`, `cat`, `answer_type` (`answer`, or `abstain`/`clarify` for those two categories), `question`, `products` (series named in the question, may be []), `expected`, `gold` ([{`doc_id`,`page`,`quote`}], the whole table row copied verbatim from the source line; [] only for abstain), `source` (the slot's `source` object, or the spare's when you used a spare).
Append as you go, in batches of about 10, so nothing is lost if the machine stops; if the file already has lines, continue after them.

QUALITY
- Write like a customer or field engineer, varied wording, one fact per question. Not the table title, not a page number, not a copied header.
- The question must have exactly one right answer from the manuals (except clarify). Include units, axis, version and model limits in `expected`.
- dip, pdo, note: the gold row must sit in the slot's table. All other categories: gold must not touch a table marked `[hand-off list]` (the checker reports HR_CLASS_UNWANTED); if the same fact is printed there, leave that place out of gold, and if the question is really about DIP switches, node-ID setting or PDO mapping, ask something else of the table.
- A spare only when the table holds no fact a customer could ask, never because it is hard. Take spares in order.
- Re-read each finished batch against the source lines before going on.

FINAL MESSAGE: counts per category, the checker's last line, the slot ids that used a spare with a 3-word reason each. NEVER any question, answer or quote text, here or in any progress message.
