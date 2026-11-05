**Role: implementing evaluator for this task (same role as the round-6 judges), NOT the read-only adviser of docs/ADVISER.md; claude_2 assigned this work. Operator authorization: 2026-11-05 「你的目標就是把這rag系統做到高品質 企業級的用產品的規格去做」「你自己當PM把事情做好」.**

# agy task (second judge, independent of Codex): judge Reason-1 AI-dev replies (decision 23 first judge)

Repo /data/Dexmart/rag (read-only except the two output files). Inputs: /data/graph2-sealed/runs/sealed_g2_off_qwen3.6-27b-int4_g2e.jsonl.judge.jsonl (each item: question, expected, gold quotes, reply). Also /data/graph2-sealed/holdout_g2.jsonl for type, and the replies' full rows in /data/graph2-sealed/runs/sealed_g2_off_qwen3.6-27b-int4_g2e.jsonl. You may open corpus_v3/src/<doc>.md pages to verify a claim. You may read ONLY the sealed files named in this brief; never read any other /data/*-sealed file or eval/reason1/sheet_dev.jsonl.

For EVERY question id in /data/graph2-sealed/holdout_g2.jsonl, write one line to /data/graph2-sealed/runs/sealed_g2_off_qwen3.6-27b-int4_g2e.agy_verdicts.jsonl:
{"id","verdict":"correct|partial|wrong|no_answer_ok|no_answer_bad","factual_error":true|false,"over_long":true|false,"why":"<=30 words"}
- correct: answers the scenario consistently with expected/gold; partial: right but misses a key point; wrong: contradicts manual/gold or gives a wrong action.
- factual_error: any statement (value, cause, setting, model capability) that contradicts the manuals or is invented — check against the manual page when unsure. This is the most important field; be strict.
- no_answer_ok: replied no-data/handoff/routing and that is right (no_data/business types, or manual truly lacks it); no_answer_bad: replied no-data but the gold shows the manual answers it.
- over_long: the colleagues' 「回答過多」 — content not asked (promotion, unasked spec dumps).
Final reply: COUNTS AND QUESTION IDS ONLY — never quote question, reply, expected or why text (the requester must not see sealed text): counts of each verdict, factual_error count with ids and fe_type, over_long count, cited_equivalent true/false counts.

Round 2 additions: replies now show 「推論：因 [n]… → …」 inference lines built from numbered premises. For each inference line also judge whether it follows from its premises (add "inference_ok": true|false|null, null when there is none). Also flag "too_cautious": true when the reply only hands off but the gold quotes would support a grounded inference.

Round 6 calibration (do not change the bar for manual facts):
- Lines labelled 「原理 n」/"Principle n" are general engineering principles, allowed without a manual quote. Mark factual_error only if the principle is wrong or names a product-specific value/behaviour the manuals do not state.
- 「可能原因」/possible cause and 「建議檢查」/check items worded as possibilities are allowed when the premises make them plausible; factual_error only if stated as certain fact, or contradicting the manual. Unsupported-but-plausible inference → inference_ok false, not factual_error.
- Still factual_error: wrong values, wrong model mapping, wrong manual rule, missing a mandatory manual rule the question hinges on is "wrong"/"partial" (not factual_error unless something false is stated).
Also output a second field "fe_type": "manual_fact|model_mapping|routing|principle|inference_as_fact|none".

Do not read any *_verdicts.jsonl file (judge independently).


Night 2026-11-05 additions: add "cited_equivalent": true|false|null — when the reply's cited page differs from every gold page, does the cited page state the same fact that the gold page states (e.g. the same alarm table in the English twin or the spec sheet)? null when a gold page is cited.
