# Codex task: no-product inference never fires (dev_g3 g3d-011, g3d-020 still clarify)

Role: developer. No git commit. Never read /data/*-sealed, eval/reason1/sheet_dev.jsonl.

Evidence: GPU run g2e (DEXRAG_REASON path, `reason.py --run`) on eval/graph1/dev_g3.jsonl: g3d-011 and g3d-020 (no product named) return status clarify with reply 「請問您使用哪一個產品？」/"Which product's manual should I use?", route fact, total_s ~2.4 s, 0 scope lines. Run file: gpu_job/reason1_out/night_2026-11-05/ (dev_g3 *_g2e*).

PM hypothesis (verify, do not trust): reason.py `_inference_evidence_ok` requires EVERY product seen in the top 5 passages to have >= 2 hits (`all(count >= 2 ...)`), and `_products_from_passages` returns every product in the top 5. One stray passage from another family fails the whole question. Intended spec (MILESTONES Graph-1 item 5 amendment): a product counts as inferred only if it has >= 2 of the top 5 passages; then 1 product -> answer with scope line, 2-3 -> per-product answers, > 3 -> clarify, 0 -> clarify. Same logic is used on the reasoning path (~line 1086) — fix both via the shared helpers.

Also check: `_can_infer` false because `rule.route(question)` is non-empty for these questions; and whether passage doc_ids map in `retrieve.doc_products()` (zh/en manuals of one family must map to the same family).

Do:
1. Reproduce on CPU without the LLM if possible (retrieval only: DemoEngine retrieval or retrieve.Analyzer + the same search) for g3d-011 and g3d-020: print top-5 doc_ids, families, `_can_infer`, inferred result before/after the fix. Report these.
2. Fix at the root (shared helpers). Keep protocol-route and named-product behaviour unchanged; default DEMO path (no DEXRAG_* flags) unchanged.
3. Add unit tests: top5 = [A,A,A,B,C] -> inferred [A] (answer + scope); [A,A,B,B,C] -> [A,B]; [A,B,C,D,E] -> clarify.
Done: `DEXRAG_MVP=3 python3 -m pytest -q test_graph1.py test_reason1.py` passes. Final message: cause found, diff summary, per-question top-5 before/after, tests.
