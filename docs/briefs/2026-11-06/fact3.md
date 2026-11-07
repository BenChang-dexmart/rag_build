# Codex task: Fact-3 items 4, then 1–3 and 5 (branch post-demo)

Role: developer. Work only in /data/Dexmart/rag-post. No git commit. Do not touch demo/, reason.py, graph*.py, index/ (read only).
Spec: /data/Dexmart/rag/docs/MILESTONES.md section "## Fact-3" (rev after Fable). Negative test cases: /data/Dexmart/rag/reviews/2026-11-06-fable-Fact3.md. Prior counts: gpu_job/fact2_recheck/error_class_counts.md and eval/fact2/count_errors.py.

Step 1 (item 4): count 2b on doc pairs only (same doc kind, zh/en twins) per set; classify mvp3-138 (HW-1 int4 dev) and sealed q3h2-039, q6h3-030, q6h4-002 as same-table / other-table borrow. If all four are other-table, skip item 3 and say so.
Step 2: implement items 1, 2(a), 2(b), 3 (unless skipped) in mvp4.py, and item 5 `recheck --full`. Tests with the negative cases.
Step 3: run `recheck --full` on dev run12, HW-1 int4 dev (gpu_job/fact2_recheck/dev_hw1_int4_answers.jsonl) and the sealed 206 after Fact-2 item 2 (/data/hw1-sealed/run1/fact2_recheck/int4_answers.jsonl). Per set: replies changed, ids, claims gained / lost per item ((a) and (b) separately). Check every item 1 survivor is the winning-revision value.

Sealed rules: for the sealed set report counts and ids only; never print or copy question text, reply text, quotes or passages from /data/*-sealed into your report or any file outside /data/hw1-sealed/run1/fact3/. Write sealed outputs to /data/hw1-sealed/run1/fact3/, dev outputs to gpu_job/fact3/.
Report: step 1 table, diff summary, test counts, step 3 tables with ids, direction-change checks from the spec (item 2(b) dropping > 3 correct dev claims; any non-winner survivor).
