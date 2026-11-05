# Codex task: Graph-R item 1 — program-derived edges (no LLM)

Role: developer. No git commit. Never read /data/*-sealed, eval/reason1/sheet_dev.jsonl. Spec: docs/MILESTONES.md section "Graph-R" (read it all; operator-approved 2026-11-05). Fable decision: reviews/2026-11-05-fable-GraphR.md.
Constraint until the DEMO (11/9): write ONLY new files — graph_r.py, eval/graph1/parts_r/ (or similar), test_graph_r.py. Do not edit graph1.py, reason.py, demo/*. You may import graph1 helpers.
Do:
1. From index/lookup_v3.jsonl derive edges: param mentions / depends_on param (row text names another parameter or a bit field of it), protocol object maps_to param (rows that hold both an object index and a parameter number), signal assigned_by param. From index/spec_v3.jsonl (model universe): family has_model model. Node ids reuse lookup_v3 `id` / spec_v3 model id; do not copy range/default/unit (link by id). Same edge schema as index/graph1.jsonl (src, rel, dst, text, doc_id, page, quote, aliases); every edge's quote must be found on its page (reuse the existing page check used by graph1 build / mvp4.has + mvp_index.ws).
2. Merges never cross product families (family-wide manuals excepted) — add a test.
3. Build command writes index/graph_r.jsonl and a per-manual build report (kept / dropped / reason) + CSV nodes/edges export under index/graph_r_export/; version = git hash + date in the report.
4. Offline numbers: run eval/graph1/offline_check.py style graph-only gold-page hit (hit@all and hit@4) on ai_dev reasoning and eval/graph1/dev_g3.jsonl for (a) index/graph1.jsonl alone and (b) graph1 + graph_r combined (add a combined-loading option in graph_r.py, not in graph1.py). Report both.
Done: tests pass (`DEXRAG_MVP=3 python3 -m pytest -q test_graph1.py test_reason1.py test_graph_r.py`). Final message: edge counts per relation and per manual, dropped counts with reasons, offline numbers before/after, files created.
