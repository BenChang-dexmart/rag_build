# Brainstorm: retrieval gaps (ranking, cross-product contamination)
Date: 2026-10-30 14:45
Technique(s) used: Free Association

## [MAIN] Retrieval gaps
### Batch 1: never show another product's chunk
- Idea: hard product partition — one index per product; a question that names a product never touches the others
- Idea: product label as a must-match field, not a soft score (filter before ranking, not after)
- Idea: "product fingerprint" in every chunk: model numbers, torque, dimensions → refuse a chunk whose numbers belong to another product's table
- Idea: query-side "which product?" from the numbers in the question (e.g. 78 mm, 6:7 ratio) when no name is given
- Idea: second-pass contamination guard after rerank: drop any top-6 chunk from a forbidden doc, refill from rank 7+
- Idea: ask first — CLARIFY whenever the product signal is weak instead of guessing
- Idea: answer per product side by side when the customer really asks a comparison
- Idea: give the generator a "product lock": evidence package carries one product; generator refuses a value without that product tag

### Batch 2: short codes / product identification
- Idea: build the alias list from every way the manuals write the product (PJI-78, PJI78, 78 號, OMS1, joint 78…)
- Idea: mine aliases from old chat-bot logs / sales emails (how customers really say it)
- Idea: fuzzy match on digits: "78" near "joint/關節/模組" = PJI78
- Idea: let the LLM-ID see the product catalogue card (one line per product) instead of guessing cold
- Idea: confidence score on product ID → low confidence becomes CLARIFY, not a filter
- Idea: separate detectors for zh and en (zh recall is the weak one)

### Batch 3: ranking (EH6 0.966 → 0.98)
- Idea: rerank with the question + product name prepended, so the reranker knows the target
- Idea: two rerankers vote (mxbai + qwen3) and keep the union top 6
- Idea: let top-8 or top-10 go to the generator instead of top-6
- Idea: chunk neighbours: when a table row wins, pull its header and section title along
- Idea: per-category routing: spec-value questions to lookup/table first, how-to questions to prose first
- Idea: query rewrite into document language (customer slang → manual term) before search
- Idea: HyDE: generate a fake manual sentence, search with it
- Idea: learn from misses: every blind miss becomes a synonym / alias entry (dev only)

## Provocative Questions Explored
- What if the system never needed to guess the product?
- What if contamination is a chunking problem, not a ranking problem?
- What if top-6 is the wrong number?

## [MAIN] Evaluation (asked by operator)
Key fact: product filter exists (Filter-2; dev contamination 0 when product identified). Blind contamination comes from unidentified products (zh short-ref recall 0.625). Lever = identification, not filtering.
- Tier 1: (1) alias list from manuals + dev only; (2) low product-ID confidence → CLARIFY; (3) evidence package product lock + answer check rejects other-product values; (4) table rows carry header + section title; (5) measure top-8 / top-10 to generator from stored scores (pair with 3)
- Tier 2: (6) product name prepended for rerank (needs GPU); (7) category routing = Lookup-1, judged by Benchmark-10 I
- Tier 3 (not now): two-reranker vote, HyDE, query rewrite, per-product index, number fingerprint, chat-bot log mining
- Pick: 1 + 2 + 3 (three layers against wrong-product answers, no GPU); 4 + 5 alongside

## Final Summary
- Ideas: 22 (product isolation 8, short-code identification 6, ranking 8); forks: 0; technique: Free Association
- Themes: identification is the lever (filter already works when product is known); refuse to guess (CLARIFY on weak product signal); last-line product lock in the evidence package / answer check; cheap ranking aids (table headers, top-8/10)
- Picked in evaluation: 9 + 13/6 + 8 (three layers), with 18 and 17
