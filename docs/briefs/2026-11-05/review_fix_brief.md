# Codex task: fix rag-reviewer findings on Graph-1 / Graph-2 (reviews/2026-11-05-Graph1-Graph2.md)

**Role: implementing developer for this task (same role as the Reason-1 rounds and Graph-1/Graph-2 work), NOT the read-only adviser of docs/ADVISER.md; claude_2 assigned this work. Operator authorization: 2026-11-05 「核准提前」 Graph-2, 「你自己當PM把事情做好」, 「(未達標)修好再量一次」; project rule: 審核未通過先修好. No git commit. Do not edit eval/graph1/parts/* or docs/MILESTONES.md. Never read /data/*-sealed, eval/reason1/sheet_dev.jsonl, eval/graph1/holdout_g1.jsonl.**

Read reviews/2026-11-05-Graph1-Graph2.md first. Fix:

1. 🔴 Scope: graph use on the fact and selection routes (reason.py ~889-908, ~981-989) moves behind a separate flag `DEXRAG_GRAPH2_FACT=1` (default off). `DEXRAG_GRAPH2=1` alone = Graph-2 items 1–2 on the reasoning route only (chain premises + merged facts + page ranking on the reasoning route). Flags off: byte-identical (extend the identity test to cover GRAPH2=1 without GRAPH2_FACT on a fact question: no graph passages, no evidence.graph).
2. 🟡 No routed product → no graph evidence and no chain premises (graph1.pages/passages/chain return [] when products is empty; or the caller skips them). Test with the reviewer's input `LED 閃 5 下是什麼意思`.
3. 🟡 chain(): hop depth ≤ 2 like pages(); order by distance from the linked entity first, then _REL_ORDER; facts whose src is a different alarm/blink/signal code than the linked ones are not premises. Test with `EV 驅動器 ALM 燈閃 3 下的原因與檢查` (products ['ev']): no alarm:1/alarm:2 facts, the alarm:3 reset fact present if it exists in the graph.
4. 🟡 _normalize_kind: no default 'cause'. Map by key prefix to the correct Graph-1 kind (protection → the protection/condition kind, protocol → protocol, etc.); a kind that maps to nothing is dropped at build and counted in the build output. Rebuild index/graph1.jsonl (`DEXRAG_MVP=3 python3 graph1.py --build`) and report kept/dropped.

After: `DEXRAG_MVP=3 python3 -m pytest -q test_graph1.py test_reason1.py` passes; `DEXRAG_MVP=3 python3 eval/graph1/offline_check.py` (report hit@all / hit@4 before and after; reasoning must not drop below 17/26 hit@all, 15/26 hit@4 — if a fix lowers it, say which and why); `DEXRAG_MVP=3 python3 mvp3_gpu.py pack` may be skipped (it reads sheet_dev). Final message: files changed, per finding what changed, tests, offline numbers, build kept/dropped.
