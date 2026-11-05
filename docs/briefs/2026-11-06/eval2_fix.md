# Codex fix round: Eval-2 review findings (worktree /data/Dexmart/rag-post, branch post-demo)
Work only in /data/Dexmart/rag-post (git worktree, branch post-demo). No git commit. Never read /data/*-sealed or eval/reason1/sheet_dev.jsonl.
Same rules as eval2.md. Only eval/verdict_cache.py, eval/test_verdict_cache.py, docs/briefs/2026-11-06/sealed_judge_patch.md. Another Codex job may be editing graph1.py/reason.py — do not touch them. Read reviews/2026-11-06-eval2.md fully and fix all five rows. PM decisions:
- 🔴: legacy rows (factual_error true, no fe_pending key) become factual_error false + fe_pending true at carry time AND in counted_fe (one normalising function used by both). Test: a carried single-judge FE is never confirmed and appears in the pending list.
- 🟡 pending resolution: carry also writes `--second-todo FILE` listing ids needing a second FE judgement (carried pending + newly judged single FE). merge `--second` accepts ids from carried rows too. Test the full path: carried pending + second judgement FE → confirmed; second says no FE → cleared.
- 🟡 patch: the second judgement is started by the PM as a NEW sealed-judge run, given only ids, run path, output path; the second judge must not open this run's primary judged/verdict files; the first judge's final message lists pending ids.
- 🟢 noise band: add `--no-band`; patch states sealed sets always use `--no-band` (every sealed change counts).
- 🟢 summary: remove the `summary.json` fallback; print the summary path actually used, or "by_type: no summary".
Run `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python3 -m pytest -q eval/test_verdict_cache.py`; rerun the g2g→g2i replay and report carried / todo / second-todo / same-reply flips per set and the confirmed/pending FE lists.
