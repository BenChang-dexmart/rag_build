# Codex task: Graph-R item 2 reviewer findings (graph_r2.py, test_graph_r2.py, eval/graph1/parts_r2/ only)
Role: developer. No git commit. Never read /data/*-sealed, eval/reason1/sheet_dev.jsonl. Do not touch reason.py, demo/, graph_r.py, graph1.py.

Review: reviews/2026-11-05-GraphR-item2.md — fix all three.
1. 🟡 bit_meaning text: regenerate text for every bit_meaning edge from the single `BitN=…` cell of its own bit in the quote (118 edges carry earlier bits / lose own label; 24 mismatch; 2 contain truncated corpus note). Validator: reject text naming any Bit number other than dst's; reject text containing retrieve.NOTE_RX notes. Add tests.
2. 🟢 check split on <br>: ev-um.jsonl:10, ev-ss-zh.jsonl:10 — keep full sentence (condition + action) in one check node; scan other parts for the same split pattern.
3. 🟢 validator: dst name for cause:/check:/condition: (or its alias) must appear in the quote after fold. Add test.
4. Commit the extraction/regeneration script into repo (e.g. inside graph_r2.py or eval/graph1/extract_r2.py) so parts_r2 is reproducible.
Then rerun `python3 graph_r2.py --offline` (report before/after per set, IDs lost/gained, must have no losses vs Graph-1+Graph-R) and `DEXRAG_MVP=3 python3 -m pytest -q test_graph1.py test_graph_r.py test_graph_r2.py`. Report edge counts per relation after fix.
