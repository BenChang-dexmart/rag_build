# Codex task: Fact-4 item A, step 0 — tooling for dimension labels (branch post-demo)

Role: developer. Work only in /data/Dexmart/rag-post (you may READ /data/Dexmart/rag/corpus_v3/figs and /data/Dexmart/rag/驅動器手冊). No git commit. Never read /data/*-sealed. Do not touch demo/, reason.py, graph*.py, and do NOT rebuild or write any index directory (index_mvp3 is a link to the frozen DEMO index).
Spec: /data/Dexmart/rag/docs/MILESTONES.md section "## Fact-4" (item A and the Fable 11-07 notes; also decision 22.3 and corpus_v3/verify.py C11). Review: /data/Dexmart/rag/reviews/2026-11-07-fable-Fact4.md.

Build, with tests:
1. `eval/fact4/dim_rows.py`: the one counting script — rows / unlabelled / per doc for the dimension tables (header `| Dimension | Value |` or `| 尺寸 | 值 |`) in corpus_v3/src/*.md fig blocks (and the same count on index_mvp3/chunks.jsonl, read only). Print current numbers.
2. `eval/fact4/dim_questions.py`: counts dimension questions in a question file by evidence page ∈ the dimension pages (ids and counts only; prints nothing else). Check dev150 gives mvp3-064/-095/-139/-148.
3. `eval/fact4/worklist.py` → `corpus_v3/dimlabels/worklist.json`: one item per dimension table: doc, page, fig id, crop path(s) (main checkout corpus_v3/figs/<doc>/<id>.png if present, else a page PNG you render with pdftoppm into corpus_v3/dimlabels/pages/), and the rows (row index, current label, value text). Plus `corpus_v3/dimlabels/VOCAB.md`: fixed label vocabulary per language (zh / en): overall width/height/depth, mounting hole pitch, hole diameter, shaft diameter/length, flange, connector position, etc. — short and closed.
4. `eval/fact4/merge_labels.py read1.json read2.json`: keeps a label only when both reads give the same vocabulary label for the same row; writes it into corpus_v3/src/<doc>.md fig table as `[判讀] <label>`; never changes any number (script asserts the numbers of every row before == after, per table); prints kept / disagreed / empty counts. Dry-run mode default; `--write` to apply.
5. corpus_v3/verify.py C11: rows whose label starts with `[判讀]` skip the label text check (reuse the UNCERTAIN strip idea); number check unchanged. Test both.
6. A reader brief template `corpus_v3/dimlabels/READ_BRIEF.md` for the two independent readers: input worklist.json + images, output `corpus_v3/dimlabels/read<N>.json` = [{doc, fig, row, label|null}], vocabulary only, null when unsure, never output numbers.
Report: files, test count, current dim_rows numbers, worklist size (tables / rows / images found vs rendered).
