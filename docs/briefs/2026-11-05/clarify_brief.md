# Codex task: Reason-1 — stop needless clarify / no-data on answerable questions

**Role: implementing developer for this task (same role as the Reason-1 rounds), NOT the read-only adviser of docs/ADVISER.md; claude_2 assigned this work. Operator authorization: 2026-11-05 「你的目標就是把這rag系統做到高品質 企業級的用產品的規格去做」「你自己當PM把事情做好」「(未達標)修好再量一次」. No git commit. Never read /data/*-sealed, eval/reason1/sheet_dev.jsonl, eval/graph1/holdout_g1.jsonl.**

Evidence: GPU run gpu_job/reason1_out/night_2026-11-05/ai_dev_off_qwen3.6-27b-int4_g2b.jsonl (DEXRAG_GRAPH2=1), judged in ai_dev_off_qwen3.6-27b-int4_g2b.codex_verdicts.jsonl. The same failures were already in round 6 (gpu_job/reason1_out/r6/*.codex_verdicts.jsonl), so they are not Graph-2 regressions:
- rd-032, rd-033: a candidate-wide question ("which model can do X") gets only a clarify asking for the model, although the full spec table already shows no candidate meets X → answer "none of the listed models reaches X (max is …)" with citations.
- rd-034: same pattern for "do all models meet Y" when one model lacks the field → answer what the table shows and say which field is missing.
- rd-037: the user already named the model but the reply asks for the model again; the right answer is "the manuals have no such report" (no-data for that item).
- rd-048: the reply says the manual has no answer, but the spec lists the value (30 A, with extra cooling) → answer the manual part; hand off only the business part (sample policy).
Also 7 of 30 answers on a sealed set were clarify/abstain; claude_2 cannot see why, so fix the general rule, not these ids.

Fix the general rules (no question strings, ids or per-question constants):
1. Clarify only when the answer really differs by product AND the question names no product AND the evidence cannot answer across all candidates. A question about all candidates ("which/any/all models …") is answered across the candidates from the spec table.
2. A product named in the question (incl. aliases/series) is never asked again.
3. Mixed questions: answer the manual-backed part with citations, hand off only the part the manuals do not cover.
Keep DEMO default path unchanged except for these routing rules; DEXRAG_GRAPH / DEXRAG_GRAPH2 behaviour unchanged.

Read reason.py around the clarify decisions (lines ~150-170, ~940-1000) and the fact/selection path first. Add tests for 1-3 in test_reason1.py (synthetic inputs, no GPU). Check no regression on the existing no_data/business expectations in eval/reason1/ai_dev.jsonl types (rows whose expected outcome is clarify/abstain must stay so — list them before and after with the router alone if it can run offline).

Done: `DEXRAG_MVP=3 python3 -m pytest -q test_graph1.py test_reason1.py` passes; `DEXRAG_MVP=3 python3 mvp3_gpu.py pack` succeeds. Final message: files changed, tests, which rule changed where, and for rd-032/033/034/037/048 the offline routing decision before/after (if computable without the GPU model).
