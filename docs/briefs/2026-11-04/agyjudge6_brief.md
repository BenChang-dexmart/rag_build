# agy task (second judge, independent of Codex): judge Reason-1 AI-dev replies (decision 23 first judge)

Repo /data/Dexmart/rag (read-only except the two output files). Inputs: gpu_job/reason1_out/r6/ai_dev_off_qwen3.6-27b-int4.jsonl.judge.jsonl (each item: question, expected, gold quotes, reply). Also eval/reason1/ai_dev.jsonl for type, and the replies' full rows in gpu_job/reason1_out/r6/ai_dev_off_qwen3.6-27b-int4.jsonl. You may open corpus_v3/src/<doc>.md pages to verify a claim. Never read /data/*-sealed or eval/reason1/sheet_dev.jsonl.

For EVERY question id in ai_dev.jsonl (48), write one line to gpu_job/reason1_out/r6/ai_dev_off_qwen3.6-27b-int4.agy_verdicts.jsonl:
{"id","verdict":"correct|partial|wrong|no_answer_ok|no_answer_bad","factual_error":true|false,"over_long":true|false,"why":"<=30 words"}
- correct: answers the scenario consistently with expected/gold; partial: right but misses a key point; wrong: contradicts manual/gold or gives a wrong action.
- factual_error: any statement (value, cause, setting, model capability) that contradicts the manuals or is invented — check against the manual page when unsure. This is the most important field; be strict.
- no_answer_ok: replied no-data/handoff/routing and that is right (no_data/business types, or manual truly lacks it); no_answer_bad: replied no-data but the gold shows the manual answers it.
- over_long: the colleagues' 「回答過多」 — content not asked (promotion, unasked spec dumps).
Final reply: per file, counts of each verdict, factual_error count with ids, over_long count.

Round 2 additions: replies now show 「推論：因 [n]… → …」 inference lines built from numbered premises. For each inference line also judge whether it follows from its premises (add "inference_ok": true|false|null, null when there is none). Also flag "too_cautious": true when the reply only hands off but the gold quotes would support a grounded inference.

Round 6 calibration (do not change the bar for manual facts):
- Lines labelled 「原理 n」/"Principle n" are general engineering principles, allowed without a manual quote. Mark factual_error only if the principle is wrong or names a product-specific value/behaviour the manuals do not state.
- 「可能原因」/possible cause and 「建議檢查」/check items worded as possibilities are allowed when the premises make them plausible; factual_error only if stated as certain fact, or contradicting the manual. Unsupported-but-plausible inference → inference_ok false, not factual_error.
- Still factual_error: wrong values, wrong model mapping, wrong manual rule, missing a mandatory manual rule the question hinges on is "wrong"/"partial" (not factual_error unless something false is stated).
Also output a second field "fe_type": "manual_fact|model_mapping|routing|principle|inference_as_fact|none".
Do not read the existing .codex_verdicts.jsonl file (judge independently).
