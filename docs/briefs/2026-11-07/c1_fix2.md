# Codex task: C1 fix 2 (small, GPU host is ON now — finish within 20 minutes)

Role: developer. Work only in /data/Dexmart/rag-post. No git commit. Never read /data/*-sealed. Do not touch demo/, reason.py, graph*.py.
Review: reviews/2026-11-07-C1-fix.md (two 🟡). Fix both, nothing else:
1. Live F2 stage: a question that gets HTTP 500 / bad status / timeout writes a row with `status: "error"` (and the error class, no retry) and the stage continues. A failed live stage must not stop the twin1 stages. Live summary counts errors.
2. Each stage's embed / rerank / llm1_host stdout+stderr go to `$part/stderr.log` inside the host job dir (not /dev/null). fact2.log still prints counts only.
Add/adjust tests; run the full test file; bash -n; update report.md and RUNBOOK.md if needed. Report: diff summary + test count.
