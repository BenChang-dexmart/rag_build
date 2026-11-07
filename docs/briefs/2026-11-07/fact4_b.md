# Codex task: Fact-4 item B — two claim-check rules (branch post-demo)

Role: developer. Work only in /data/Dexmart/rag-post. No git commit. Do not touch demo/, reason.py, graph*.py, corpus_v3/, eval/fact4/ (another developer is working there now), or any index directory.
Spec: /data/Dexmart/rag/docs/MILESTONES.md "## Fact-4" item B (with the Fable 11-07 notes — they are binding: digit runs `\d+(?:\.\d+)?` excluding leading section numbering; identifier pair must appear in quote, question or section_headings, spaces ignored, case-insensitive). Earlier rules: Fact-2 item 2, Fact-3 2(a) in mvp4.py.
Do:
1. Implement rules (i) and (ii) in mvp4.py with the named negative tests plus positive tests (`180x77x22mm` heading; `CiA 402`, `FC 03`). Run test_mvp4.py and eval/fact3/test_fact3.py.
2. Offline `mvp4.py recheck --full` (as in Fact-3) on: dev run12 (eval/results/MVP4_dev_answers… as used before), HW-1 int4 dev, rag-post/gpu_job/fact2_c1/twin0/dev, and the sealed runs /data/hw1-sealed/fact2_c1/twin0/hw1/ and /data/mvp8-sealed/fact2_c1/twin0/f2/ (requests/llm outputs are in those dirs). You may read and write ONLY those two sealed dirs, writing outputs into new subfolders `fact4_b/` there; never print sealed question/reply text — counts and ids only.
3. Report per run and per rule: replies changed, claims gained, claims lost (must be 0), ids. Output: dev results under rag-post/gpu_job/fact4_b/.
