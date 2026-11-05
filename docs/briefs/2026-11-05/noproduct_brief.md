# Codex task: answer when no product is named (evidence → one product), and cite the premise table page

**Role: implementing developer (same role as the Reason-1 rounds), NOT the read-only adviser of docs/ADVISER.md; claude_2 assigned this work. Operator authorization 2026-11-05: 「證據指向一個就直接答」, 「有引用跟差不多不要亂講就好」, 「你自己當PM把事情做好」. Spec: docs/MILESTONES.md "## Graph-1" item 5 amendment (2026-11-05). No git commit. Do not edit eval/graph1/parts/* or docs/MILESTONES.md. Never read /data/*-sealed, eval/reason1/sheet_dev.jsonl, eval/graph1/holdout_g1.jsonl.**

Evidence (visible): eval/graph1/dev_g3.jsonl run gpu_job/reason1_out/night_2026-11-05/dev_g3_off_qwen3.6-27b-int4_g2d.jsonl — g3d-011 and g3d-020 got a clarify ("which product model…") although the scenario fits one product's manual (gold dev-um-zh p13, dev-um-en p28). On a sealed set (counts only) 5 of 30 were clarify and 2 abstain, the largest loss. ai_dev runs in the same folder (…_g2d.jsonl) for regression.

## A. No product named
When resolve_products/named_products finds no product and the route would clarify:
1. Retrieve across all products (the existing retrieval without a product filter, plus graph1 only if products can be inferred — keep graph1's routed-products-only rule: graph1 may be called with the inferred product, never with []).
2. Infer the product from the evidence: if the top retrieved passages (e.g. top 5 after rerank) come from documents of ONE product family (doc_id → product via the existing registry/route tables), treat that product as routed and answer normally, and the reply must start with a one-line scope statement: 「以下依 <product> 手冊；若您使用其他型號請告知。」 / "Based on the <product> manual; tell me if you use another model."
3. Two or three products with matching evidence and the answers do not conflict → answer per product (short, one block each, each cited). More than three, or the answers conflict → keep the clarify.
4. Never invent: all existing claim/quote checks and the risk gate unchanged.
Apply on the fact and reasoning routes (selection already handles candidate-wide questions). DEXRAG_GRAPH2_FACT stays off and unchanged.

## B. Cite the table page of a verified premise
When the reasoning step has graph chain premises (DEXRAG_GRAPH2=1), and a claim's statement is supported by a chain premise, cite the premise's doc_id/page/quote (the table row) rather than a page that only mentions the topic. Do not drop other valid citations.

Tests (synthetic, no GPU) in test_reason1.py for A1–A3 (one product, two products non-conflicting, conflict → clarify) and B. Keep flags-off byte-identical behaviour for questions that name a product. Offline: report for dev_g3 and ai_dev which ids change route/status in the router path you can run without the GPU model.

Done: `DEXRAG_MVP=3 python3 -m pytest -q test_graph1.py test_reason1.py` passes. Final message: files changed, rules, tests, offline changes per id.
