# Codex task: reviewer findings on Graph-R audit fix (graph_r.py, test_graph_r.py; rebuild index/graph_r.jsonl)
Role: developer. No git commit. Never read /data/*-sealed, eval/reason1/sheet_dev.jsonl. Do not touch reason.py, demo/, graph1.py, graph_r2.py, parts_r2, eval/graph1/r_audit*.

Review: reviews/2026-11-05-GraphR-audit-fix.md.
1. 🟡 `_parameter_addresses` (graph_r.py:350-352): strip corpus editorial notes `[...]` (e.g. `[手冊疑似錯誤：…]`, `[中英版不一致：…]`) from each cell before HEX_RX; 14 maps_to edges currently come only from hex inside notes (bvp-com-en 8, bvp-com-zh 6). Add test: address cell containing `[… 021Dh …]` must not yield 021Dh. Apply the same note-stripping anywhere else hex/param ids are taken from cells in graph_r.py.
2. 🟢 assigned_by: when the "signal" equals the parameter name but starts with `NET-X\d+` (e.g. `NET-X3 輸入功能` → 09-03), keep the edge with signal key `NET-Xn` (≈44 edges in bvp-com-zh p27-28, dev-com-zh p28, lc1-com p20-21). Add test.
3. 🟢 protocol node key collision (CANopen 1400h vs Modbus 1400h): do not change now; leave a `ponytail:`-style comment where the protocol key is built noting the upgrade (add protocol prefix when graph walk arrives).
Report: per-relation counts before/after, offline (`graph_r.py --offline --combined`, `graph_r2.py --offline`) per set with IDs lost/gained (no losses vs ai_dev 19/18, dev_g3 20/19, dev_g4 16/13 with r2), pytest test_graph1.py test_graph_r.py test_graph_r2.py, and confirm 0 maps_to edges whose hex appears only inside a note.
