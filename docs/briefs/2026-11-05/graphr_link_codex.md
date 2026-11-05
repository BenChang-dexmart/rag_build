# Codex task: Graph-R — why dev_g4 misses (12/30 graph-only), fix linking

Role: developer. No git commit. Never read /data/*-sealed, eval/reason1/sheet_dev.jsonl. Only new files: graph_r.py, test_graph_r.py (+ generated index). Do not edit graph1.py, reason.py, demo/*, offline_check.py. Spec: docs/MILESTONES.md Graph-R; Fable rule: dev_g4 offline < ~15/30 after item 1 → fix linking before more extraction.
Current (`DEXRAG_MVP=3 python3 graph_r.py --offline --combined`): dev_g4 hit@all 12/30, hit@4 10/30; ai_dev 19/17; dev_g3 20/19.
1. For each of the 18 dev_g4 misses classify the layer: (a) product routing gives no/wrong product; (b) question does not link to any node (entity linking: parameter number, object index like 6040h/0x6040, signal name, model name, symptom words); (c) node linked but no edge to the gold page; (d) edge exists but page ranked out. Report a table id/class/one-line cause.
2. Fix (b) and (a)-in-graph-scope generally inside graph_r.py (combined loader / linking used by the offline path): e.g. object-index forms (6040h, 0x6040, 6040), parameter forms (P01-12, 01-12, Pr01.12), signal names in zh/en from the name column, model codes from spec_v3. No dev_g4 question words hard-coded; add tests with invented strings.
3. Rerun offline for all three sets (hit@all, hit@4, ids lost/gained). Nothing may drop on ai_dev or dev_g3.
Done: `DEXRAG_MVP=3 python3 -m pytest -q test_graph1.py test_graph_r.py` passes. Final message: miss table, changes, numbers before/after.
