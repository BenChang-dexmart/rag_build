# Code review only, round 2: DEMO page fixes (commit 1251f43 in /data/Dexmart/rag-post)

Review only. Do not edit, create or delete any file. Same brief and context as
/data/Dexmart/rag-post/docs/briefs/2026-11-08/demo_ui_review.md; your round-1 findings are in demo_ui_review.final in the same folder.
Check `git -C /data/Dexmart/rag-post show 1251f43`: are the round-1 must-fix items fixed, and did the fix introduce any new defect?
Note: for row 17 of gpu_job/demo_2997be4/answers.jsonl the backend reply itself cites dev-ss p.7 for [2] while the only claim with
that text is dev-um-zh p.28. The page now shows [2] with the reply's citation and no quote, and lists the dev-um-zh p.28 claim with
its quote as a separate entry. Judge whether that is correct (no mis-attribution, nothing lost).
Output: one line per finding `path:line: severity: problem. fix.` then `VERDICT: PASS` or `VERDICT: FAIL`.
