# Complete-1 step 1 — find where the evidence was lost (Codex dev, diagnosis only)

Read first: /data/Dexmart/rag/docs/TASKS.md entry "完整性-1", docs/PROJECT_CONTEXT.md (decision 23: an incomplete answer is not a factual error), docs/FILEMAP.md (where the DEMO pipeline lives after the tidy).

Work in /data/Dexmart/rag (branch master; post-demo and tidy were merged today as 7d6e79e). Do not commit. Do not change pipeline behaviour: this step only measures. New scripts and outputs go under eval/complete1/. Do not touch /data/*-sealed.

## Background
On the 11/9 DEMO (pipeline = 2997be4 pack, index_mvp3, Qwen3.6-27B int4 on the AWS host, now stopped) the operator asked two questions written by GPT. Both replies were factually right but incomplete:

- Q1 (enumeration): roughly 「CANopen 6041h Statusword 的 bit 0～6 各代表什麼？」 The reply covered bit 0–3 only (rtso, so, oe, f). Missing: bit 4 ve (voltage enabled), bit 5 qs (quick stop), bit 6 sod (switch on disabled).
- Q2 (paired languages): roughly 「EVDR 預設的轉速命令來源是什麼？請比較中英文手冊。」 The reply cited only ev-ss-zh p2. Expected evidence: ev-ss-en p13 says Internal Potentiometer VR (Default); ev-ss-zh p9 says 外部類比 A1 預設. corpus_v3/src/ev-ss-zh.md (around lines 110, 124, 612) and ev-ss-en.md (around line 683) carry the `[中英版不一致]` mark and a zh footnote: default changed to A1 from firmware C.02; en shows the older VR value.

The exact operator wording is unknown. Use the wording above plus 2 close paraphrases each (6 runs total), so the result does not hang on one phrasing.

## Tasks
1. For each run, trace the DEMO pipeline stage by stage on CPU (retrieval models on CPU are fine; no GPU, no LLM call needed unless you find a CPU-only way that already exists): BM25 hits, dense hits, ColBERT hits, fused candidates, reranker top 50 → final top 6, any structural / twin / sibling expansion, and the final context text the generator would see. Use the same code path and settings the DEMO host ran (check demo/ and the pack manifest); if a setting differs on CPU, say which.
2. Target evidence: Q1 = the chunk(s) holding bit 4, 5, 6 of 6041h in each CANopen manual in the corpus; Q2 = ev-ss-en p13 VR row and ev-ss-zh p9 A1 row (plus the footnote). For each target chunk report: chunk_id, and its rank at each stage (or "absent"). State the first stage where it drops out.
3. If a target chunk reaches the final context, say so: then the loss is in generation (or the claim check / older-claim drop removed it — check mvp4 claim-check and revision_pairs on the stored DEMO reply shape if possible, and say whether that path could drop bit 4–6 or the en VR claim).
4. Check whether one chunk holds all of bit 0–6 or the table is split across chunks (chunking boundary cause).
5. Write eval/complete1/diag.md: one table per question (target chunk × stage → rank), the drop-out stage, and a one-paragraph cause per question with evidence. Keep claims backed by the printed numbers; mark guesses as guesses. Also list the commands to reproduce.

Final message: per question, the stage where evidence was lost and the cause in 2–3 lines, plus paths written.
