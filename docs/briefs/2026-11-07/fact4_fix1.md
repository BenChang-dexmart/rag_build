# Codex task: Fact-4 fix round 1 (items A0 + B) — branch post-demo

Role: developer. Work only in /data/Dexmart/rag-post. No git commit. Do not touch demo/, reason.py, graph*.py, corpus_v3/src, corpus_v3/dimlabels/*.json, gpu_fact4.sh, fact4_watch.sh, any index dir.
Reviews: reviews/2026-11-07-Fact4-B.md and reviews/2026-11-07-Fact4-A0.md. PM decisions (claude_2, 2026-11-07, safer option each time):
1. mvp4.py heading_numbers(): strip ALL leading section-number tokens (repeated `4 4.`, `3.4.6 3.4.6`); test with the review's 「supports up to 4 drives」 case → dropped.
2. Rule (i): digits that are part of an identifier (letters+digits token like CN3, RS485, M5, X5) are not heading numbers. Test: claim 「3 V」 against heading 「CN3 pin assignment」 → dropped.
3. Rule (ii): the pair must appear in the quote or the question; section_headings only counts if the quote does NOT contain the same word with a different number (e.g. claim Method 1, quote Method 2, heading Method 1 → dropped). Test that case. Check q8h9-026 still gains (offline recheck on /data/mvp8-sealed/fact2_c1/twin0/f2 as before, ids/counts only).
4. eval/fact4/dim_questions.py: rows without `evidence` → error (exit non-zero, name the count), not silent 0. Test.
Re-run: pytest test_mvp4.py eval/fact3/test_fact3.py eval/fact4/test_tools.py; the full Fact-4 B recheck (gpu_job/fact4_b/recheck_runs.py) on all 5 runs; report per run/rule changed/gained/lost ids (sealed: ids and counts only). Write results under the same folders with suffix _fix1.

Also (review reviews/2026-11-07-Fact4-D.md and PM decisions, same session):
5. gpu_fact4.sh driver: write the full Python traceback of ingest/embed/rerank/prepare/render failures into that stage's stderr.log; the public log keeps the fixed message plus the exception class name.
6. fact4_watch.sh: aws calls retry at most 30 times (2 min apart); then write WATCH_FAILED with the time and the last error line, and exit non-zero (the host's own `shutdown -h +15` still stops it; InstanceInitiatedShutdownBehavior = stop was observed on 2026-11-07, the host shut itself down and showed state=stopped).
7. eval/fact4/merge_labels.py: optional `--tiebreak read3.json`: for rows where read1 and read2 differ (or one is null), keep the label when read3 equals read1's or read2's non-null label (two agreeing independent reads); otherwise empty. Counts printed per path (agree12 / tiebreak / empty). Tests. Do not run --write.
Re-run test_fact4_gpu.py and eval/fact4/test_tools.py as well.
