# Codex task: A5 — record retrieved pages in Reason-1 output

**Role: implementing developer for this task (same role as the Reason-1 rounds), NOT the read-only adviser of docs/ADVISER.md; claude_2 assigned this work (operator 2026-11-05: 「幫我規劃一切做到最好」, plan docs/GRAPH_ROADMAP.md item A5). No git commit. Never read /data/*-sealed, /data/graph1-sealed, eval/reason1/sheet_dev.jsonl, eval/graph1/holdout_g1.jsonl.**

Goal: after a GPU run we must compute, offline, the gold page hit of retrieval alone, the graph alone, and their union. Today the per-question output (e.g. gpu_job/reason1_out/r6/*.jsonl, keys id, route, status, reply, claims, advice, dropped, principles, calc, timings) keeps only cited pages.

Change reason.py (and the runner that writes those rows, if the row is built there) so each reasoning-route row also carries:
`"evidence": {"retrieved": [[doc_id, page], ...] in rank order, "graph": [[doc_id, page], ...] added by graph1.passages (empty when DEXRAG_GRAPH is off)}`.
Rules: no behaviour change at all (same passages, same order, same prompts, same answers); DEMO default path untouched; extra field only. Add a test in test_reason1.py proving the field is present and that the passages given to the model are identical with and without the logging code path (use the existing fakes/mocks in that file). Also write `eval/graph1/hit_report.py`: given a run jsonl and a question file with gold [{doc_id,page}], print gold page hit for retrieved, graph, union (reasoning questions only). It must print only counts and ids, never question text.
Run: `DEXRAG_MVP=3 python3 -m pytest -q test_reason1.py test_graph1.py` must pass. Final message: files changed, test counts.
