# Codex task: Graph-2 follow-up — graph page ranking and fact-route use

**Role: implementing developer for this task (same role as the Reason-1 rounds and Graph-1 linking), NOT the read-only adviser of docs/ADVISER.md; claude_2 assigned this work (operator 2026-11-05: 「核准提前」 Graph-2, 「你自己當PM把事情做好」). No git commit. Do NOT edit eval/graph1/parts/* or eval/graph1/audit/* (other workers are auditing them now). Never read /data/*-sealed, eval/reason1/sheet_dev.jsonl, eval/graph1/holdout_g1.jsonl.**

Evidence (ai_dev think off, runs g1a/g1b in gpu_job/reason1_out/): reasoning gold page cited 15/26. Offline, graph1.pages() reaches the gold page for 10 of the 11 misses, but live:
1. graph1.passages(cap=4) keeps only the first 4 pages; for rd-002, rd-006, rd-018 graph1.pages() returns 7–11 pages and the gold page is not among the first 4.
2. rd-008, rd-025 (and rd-016) are routed to the fact / selection path, where the graph is never used.
Every fix must be generic (no question strings, ids, or per-question constants). You may read those rows and eval/reason1/ai_dev.jsonl to understand the failure.

## A. Page ranking in graph1.pages()/passages()
Rank pages by evidence strength before the cap, e.g.: pages of facts whose src matched the question entity directly (hop 0) first; then by number of distinct linked facts on the page; then hop 1, hop 2; ties by question language matching the document language; deterministic order. Keep the cap at 4 for passages (prompt size) unless a measured reason says otherwise. Add `hit@4` to the offline check: extend the offline script (docs/briefs/2026-11-04/link2_brief.md lines 12-25) into `eval/graph1/offline_check.py` printing, for the 12 targets and all 26 reasoning questions, hit@all and hit@4 (counts and ids only). Report before/after.

## B. Fact route (flag DEXRAG_GRAPH2=1 only)
When the route is fact or selection and graph1.link() finds at least one entity node for the routed products, add graph1.passages(...) to the fact path's retrieved passages (same merge as the reasoning path, appended after retrieval, de-duplicated) and log evidence.graph / evidence.chain for those rows too. Flag off: byte-identical behaviour (extend the existing identity test). DEMO default path unchanged.

## Done
`DEXRAG_MVP=3 python3 -m pytest -q test_graph1.py test_reason1.py` passes; `DEXRAG_MVP=3 python3 mvp3_gpu.py pack` succeeds (add eval/graph1/offline_check.py is fine, it is under eval/). Final message: files changed, tests, offline hit@all / hit@4 before and after (12 targets and 26), and per id rd-002/006/018 whether the gold page is now within the first 4 (yes/no).
