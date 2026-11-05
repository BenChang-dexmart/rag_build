# agy task: factual-error check of sealed run g4 (g2e)

Run: /data/graph4-sealed/runs/sealed_g4_off_qwen3.6-27b-int4_g2e.jsonl ; questions: /data/graph4-sealed/holdout_g4.jsonl ; manuals: /data/Dexmart/rag/corpus_v3/<doc_id>.md (page map <doc_id>.md.pagemap.json).
For each question, check ONLY whether the reply states a factual error: a value, cause, setting, model mapping or rule that contradicts the manuals or is invented. Do not grade completeness or style. Clarify/no-answer replies have no factual error. Lines worded as possibilities or labelled 原理/Principle are not errors unless wrong.
Write one JSON line per question to /data/graph4-sealed/runs/sealed_g4_g2e.agy_fe.jsonl: {"id","factual_error":true|false,"why":"<= 30 words"}.
Final message: total count, factual_error count and the ids ONLY. Never quote questions or replies in the final message.
