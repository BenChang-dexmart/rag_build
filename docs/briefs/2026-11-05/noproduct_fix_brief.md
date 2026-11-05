# Codex task: fix review findings on the uncommitted no-product change (reason.py, demo/server.py, test_reason1.py)

**Role: implementing developer (same as noproduct_brief.md), NOT the read-only adviser of docs/ADVISER.md; claude_2 assigned this work. Operator authorization 2026-11-05: 「證據指向一個就直接答」, 「你自己當PM把事情做好」. No git commit. Never read /data/*-sealed, eval/reason1/sheet_dev.jsonl, eval/graph1/holdout_g1.jsonl.**

Code review of your uncommitted change (verbatim summary of findings):

1. 🔴 The inference never runs on DemoEngine. `_retrieve_all_products` sets `engine.forced[0]`, which only the lane analyzer (server.py:176-177) reads; `retrieve_chunks` first uses `self.rule` (another Analyzer); when `self.rule.route(...)` returns [] it returns [], [], []. No engine implements `retrieve_chunks_for_products`. So "How do I reset the alarm?" / 「電流環增益怎麼調」 with DEXRAG_REASON=1 still clarify. Fix: add `DemoEngine.retrieve_chunks_for_products(question, products)` that skips rule.route and searches with the given products (thread-safe: do not mutate shared `forced`; pass products down instead). Add ask_live-level tests with a fake engine implementing the hook for A1 (one product), A2 (two products), A3 (>3 products → clarify).
2. 🔴 Fact path with ONE inferred product adds no scope line (`_scope_reply` only in the multi-product and reasoning branches). Apply it after `_ask_fact` when status == answer and the product was inferred. Use the product's display name (registry/series name, e.g. "DEV 系列"), not the raw id.
3. 🟡 Reasoning path with ≥ 4 inferred products: clears `inferred` but keeps all products and mixed passages. Must clarify (set products and manual empty / return clarify).
4. 🟡 Protocol questions (canopen/cia402/omx): named_products [] but rule.route has results → enters the multi-product branch, splits answers, and clarifies on different numbers; previously answered directly. Infer ONLY when `rule.route(question)` is empty AND named_products is empty; never treat protocol ids as inferred products.
5. 🟡 Fact path mutates `engine.forced[0]` outside `engine.lock` (ThreadingHTTPServer) → cross-request contamination. Solved by 1 (no shared-state mutation).
6. 🟢 Multi-product fact branch returns early: skips the `mixed` routing_reply and the `model` field. Rejoin the normal tail.
7. 🟢 Check `len(inferred) > 3` before any per-product LLM call.
8. 🟢 `DEXRAG_GRAPH2_FACT=1` + gold mode: keep previous behaviour (products from rule.route) — only the `gold is None` path gets the new `and products` condition.

Conflict rule change (claude_2 decision): numeric differences between products are NOT a conflict — products have different specs and each block is labelled with its product. 2–3 inferred products → per-product answers (each with its own citations and product label); > 3 → clarify. Remove the numeric-conflict clarify.

Also: inference needs a minimum evidence bar — the inferred product's passages must include at least 2 of the top 5 (or the top-1 passage and one more); otherwise clarify as before. Report what threshold you chose.

DEMO default path (no DEXRAG_* flags): must stay byte-identical for every question that names a product; state whether no-product questions change on the default path and keep them unchanged unless DEXRAG_REASON=1 (the measured path).

Done: `DEXRAG_MVP=3 python3 -m pytest -q test_graph1.py test_reason1.py` passes incl. the new ask_live tests. Final message: per finding what changed, threshold, tests.
