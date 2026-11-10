# Codex task: Fact-2 items 2b and 2c — two error-class counts (no fix), branch post-demo

Role: developer/analyst. Work only in /data/Dexmart/rag-post. No git commit. No change to mvp4.py, retrieve.py, demo/, reason.py, graph*.py, index/. A small analysis script under eval/fact2/ is fine.
Spec: /data/Dexmart/rag/docs/MILESTONES.md section "## Fact-2", items 2b and 2c.

Sets: (1) dev run12 (eval/results/MVP4_dev_run12_answers.jsonl), (2) HW-1 int4 dev (gpu_job/fact2_recheck/dev_hw1_int4_answers.jsonl), (3) HW-1 int4 sealed 206 after item 2 (/data/hw1-sealed/run1/fact2_recheck/int4_answers.jsonl).

2b. Replies whose kept claims cite both language twins of one product (same product_id in corpus_v3/docs.json, one zh doc and one en doc). Report per set: count and share of replies; of those, how many have a number in one twin's claim that differs from the matching number in the other twin's claim (same quantity); ids.
2c. Kept claims that pass the claim check only through the PH-6 neighbouring-line rule (find it in mvp4.py; instrument by re-running the check with that rule switched off in your script, not in mvp4.py). Report per set: count of such claims and ids; for each, whether the claim's number comes from a different table row than the quoted row (check the passage text). 

Sealed rules: for set 3 report counts and question ids only; never print or copy question text, reply text, quotes or passages from /data/*-sealed into your report or any file outside /data/hw1-sealed/run1/fact2_recheck/. Dev sets may be quoted.
Outputs: dev under gpu_job/fact2_recheck/, sealed under /data/hw1-sealed/run1/fact2_recheck/. Report: the two tables, method, ids, and for dev the wrong-row examples.
