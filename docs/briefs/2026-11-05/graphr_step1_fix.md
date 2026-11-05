# Codex task: Graph-R item 1 — fix the offline measurement and check maps_to volume

Role: developer. No git commit. Never read /data/*-sealed, eval/reason1/sheet_dev.jsonl. Same constraint: only new files (graph_r.py, test_graph_r.py, generated index files); do not edit graph1.py, reason.py, demo/*, eval/graph1/offline_check.py.

PM check: your "before" numbers are wrong. The project's tool `DEXRAG_MVP=3 python3 eval/graph1/offline_check.py` on index/graph1.jsonl alone gives ai_dev reasoning hit@all 17/26, hit@4 15/26 (targets 11/12, 9/12). You reported 4/26. Your harness differs (likely product routing: offline_check uses `reason.resolve_products(q) or retrieve.Analyzer(retrieve.DEFAULT).route(q)` and graph1.pages/passages).
Do:
1. Measure combined graph1 + graph_r with exactly offline_check.py's logic (import its functions or replicate them exactly in graph_r.py; for combined, load both edge sets through graph1's own pages()/passages() path). First reproduce 17/26 and 15/26 for graph1 alone, then report combined, for ai_dev reasoning, eval/graph1/dev_g3.jsonl and eval/graph1/dev_g4.jsonl (new, 30 visible questions by agy), hit@all and hit@4, with per-question hit/miss ids.
2. maps_to has 6,937 edges — explain (sample 10 with quotes) and check they are real object↔parameter mappings, not every table row pairing; drop pairings that are only co-occurrence. Also report whether adding graph_r crowds hit@4 (ids that were hit@4 before and are not after).
Done: tests pass (`DEXRAG_MVP=3 python3 -m pytest -q test_graph1.py test_reason1.py test_graph_r.py`). Final message: numbers table before/after with ids lost/gained, maps_to analysis, edge counts after any cleanup.
