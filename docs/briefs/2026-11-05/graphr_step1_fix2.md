# Codex task: Graph-R item 1 — reviewer findings (must fix all four)

Role: developer. No git commit. Never read /data/*-sealed, eval/reason1/sheet_dev.jsonl. Only new files (graph_r.py, test_graph_r.py, generated index files); do not edit graph1.py, reason.py, demo/*, offline_check.py.

1. 🔴 graph_r.py:311-345 `offline(combined=True)` measures ai_dev before `load(combined=True)` (line 367, end of first loop) → ai_dev "after" is graph1 alone. Load combined at the start of offline() when combined. Reviewer's manual result: ai_dev combined 19/26 hit@all, 17/26 hit@4 (gained rd-020, rd-021). Add a test that offline combined differs from graph1-only when graph_r adds a hit.
2. 🟡 graph_r.py:154-170 range rows (`A ~ B`) expand into one record per parameter, so parameters in the same row mention each other (642 mentions/depends_on with range-row quotes; 607 with src id == dst id). Exclude every parameter in the source row's key / first (key/range) cell; take references only from description cells. Drop self-loops.
3. 🟡 graph_r.py:139-142,167,188 family-wide manuals (canopen/cia402) fan out by parameter number to every family without checking the target row (616 edges). Skip targets whose row is 保留/Reserved; when the quote prints a parameter name, require the target row name to match; otherwise drop.
4. 🟡 graph_r.py:109-111,195-197 signal label taken from any cell containing signal/信號/輸入功能 (often a description cell); `_slug` drops CJK → `signal:br`, `signal:signal`, `signal:offset` sink nodes, 21 slugs > 60 chars. Take label only from the name column; keep CJK in slugs or key by lookup `id`; description-only rows produce no assigned_by.
Then rebuild, rerun offline (ai_dev reasoning, dev_g3, dev_g4; hit@all and hit@4, ids lost/gained) and report edge counts per relation before/after the cleanup, plus 10 random sample edges with quotes.
Done: `DEXRAG_MVP=3 python3 -m pytest -q test_graph1.py test_reason1.py test_graph_r.py` passes.
