# Codex task: Reason-1 round 7 fixes (reason.py only)

**Role: implementing developer (same role as rounds 1–6), NOT the read-only adviser of docs/ADVISER.md. Work is on branch wip/graph1-round7; reason.py already holds a partial round-7 edit (one failing test: test_full_model_code_does_not_expand_shared_suffix) — finish it. Edit reason.py and test_reason1.py only (another worker edits graph1.py in parallel; do not touch it). Run tests. No git commit.** Never read /data/*-sealed, /data/graph1-sealed, eval/reason1/sheet_dev.jsonl.

Evidence: gpu_job/reason1_out/r6/ai_dev_off_qwen3.6-27b-int4.jsonl and its .codex_verdicts.jsonl (calibrated judge). Also r5b verdicts for rd-004/rd-023.
1. rd-029 model mapping: question names an EVDR model; reply listed EVER-N045CQE as a second model and missed comparing K045 (24 V). Find why resolve_products / selection widened the model family (EVDR vs EVER are different products sharing a suffix) and fix so a full model code maps only to its own series; a bare suffix (N045CQE) may stay ambiguous → clarify.
2. rd-037 routing: a question about vibration/shock test resistance went to the business route (price/lead time/warranty). Business route must require business intent words (價格, 報價, 交期, 保固, price, quote, lead time, warranty…); engineering test/spec terms (耐振, 振動, 衝擊, vibration, shock, IP, 溫度…) must not route to business.
3. Inference stated as fact (r5b rd-004, rd-023): advice lines that assert a cause or a comparison not in the premises. In the rewrite / premise-check path, a possible_cause must keep a hedge (可能／possible) and a check_item must be phrased as a check, not a conclusion; add a code guard that rejects advice text asserting certainty without a hedge for kind possible_cause.
Add fake-LLM tests for each. `DEXRAG_MVP=3 python3 -m pytest -q test_reason1.py` passes.
Report: /data/tmp/claude-1000/-data-Dexmart-rag/db5f6176-db32-48f9-b137-b96ef6262211/work/fix8_report.md
