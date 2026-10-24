Fault-finder: Sonnet 5.5 (high), 2026-10-25, on the Rerank draft spec. Verbatim.

REVIEW RECORD: spec fault-finding of `rerank-spec.md` (Rerank, planned order 13), 2026-10-25
Reviewer: Sonnet 5.5 spec fault-finder. Read: rag/CLAUDE.md, MILESTONES (S5, S6, S8, S9, BV2, B3, B2, Planned order), RETRIEVAL_ROADMAP, `dense2-spec.md`, `rerank-spec.md`. Checked against `retrieve.py`, `eval/benchmark.py`, `embed.py`, `index/chunks.jsonl`, `eval/benchmark_v2_dev.jsonl`. I did not read the holdout files or the sealed directory.

Verdict: do not run as written. 4 blocking faults (F1–F4), 7 should-fix (F5–F11), 4 minor (F12–F15). Most are cheap to fix in the text before any run.

Measured here (dev file and corpus only):
- Chunk length by the XLM-R tokenizer (the pinned bge-m3 snapshot's tokenizer; bge-reranker-v2-m3 uses the same tokenizer, and gte and jina are XLM-R based): median 201 tokens, p75 538, p90 1252, max 1580, on the prefix representation of the 311 visible chunks.
- 80 of 311 chunks (25.7 %) exceed 512 tokens.
- Mean pair length is 292 tokens with the 512 cap and 427 without it.
- Dev v2 has 300 questions, 257 answerable. Answerable per category: exact_spec 25, technical_identifier 71, protocol_howto 50, alias 21, natural_language_paraphrase 51, cross_product_disambiguation 26, known_errata 8, escalation 5. `ambiguous` (16) and `unsupported` (18) have no answerable questions.
- Product-count groups on dev: 126 single, 2 multi, 172 none.
- Hub API (live, today): licences and parameter counts match the spec. bge-rr-m3 is apache-2.0, 567.8 M, F32. gte-rr is apache-2.0, 306.0 M, F16 weights. jina-rr is cc-by-nc-4.0, 278.4 M, BF16.

---------------------------------------------------------------
🔴 F1. Compute and eligibility cannot pass, and the order of work wastes the hours
Spec text: item 2 "scores computed once per (model, question, chunk) for N = 50" (all questions, three models); item 4 "median added time … at most 5.0 s … measured once on 50 dev questions"; "the reranker's measured peak plus the answer path's encoders at most 4.0 GB".

Why it is wrong:
- The offline cost is about 600 questions × 50 pairs × 3 models = 90 000 pairs. Reference: S9 item 2 measured granite fp32 (311 M) at 11.9 s for 8 chunks of roughly 540 tokens on average, about 360 tokens/s. Even at twice that rate, a 292-token pair costs 0.4–0.8 s.
  - 50 pairs cost about 20–40 s for a base-size model, and N = 20 about 8–16 s. That is above the 5.0 s limit for every N. bge-rr-m3 (24 layers, 1024 hidden) is about 3× worse.
  - The total is about 3–7 CPU-hours per base-size model and about 10–20 for bge-rr-m3, which makes 12–30 hours for three models.
  - This is my estimate, not a measurement. I did not time the models, because `embed.py --model emb-gemma` is using all 12 cores right now.
- Memory: `embed.py:41-42` has granite `need_gb` 2.5. The 4.0 GB cap then leaves 1.5 GB for the reranker.
  - fp32 weights alone are 2.27 GB for bge-rr-m3, 1.22 GB for gte-rr and 1.11 GB for jina-rr.
  - bf16 is 3–4× slower on this CPU (S9 item 2), so it fails the speed limit instead.
  - bge-rr-m3 is therefore certainly ineligible. gte-rr is very likely ineligible. If Dense-2 selects a two-encoder path, nothing fits.
- Hand-in is next Tuesday (Planned order 2026-10-25, decision 5), two days from today. Dense-2 is still computing.
- Item 4 is measured after the scoring is done. The expensive step would be run first and the cheap eligibility check last.

Fix:
1. Reorder the stage.
   - Step A: measure speed and peak on 50 named dev questions, separately for N = 20 and N = 50, for each model, in a quiet window. About 2 500 pairs per model, or 1 000 for N = 20.
   - Step B: score the full dev set only for models that can pass item 4 as measured.
   - Step C: holdout only for the selected config and the base.
2. Models that fail step A are reported as "measured ineligible". Give them their dev quality on the 50-question sample only, labelled reference. That keeps the operator's side-by-side comparison without 10+ hours of CPU.
3. Separate "quality verdict" from "live on this box". Production generation is planned for a GPU server (Planned order 2026-10-22), so a reranker that fails 5 s on this CPU may be fine there. Report the quality winner among all licence-eligible configs, and the live-eligible winner on this machine separately, for the operator to decide.
4. Fix the batch size, thread count (S9 speed used 8 threads) and "no other heavy process running" for the timing. Measurements taken under load are meaningless; the Dense-2 job is exactly such load today.

---------------------------------------------------------------
🔴 F2. The 512-token cap hides the evidence in a quarter of the chunks and handicaps the rule
Spec text: "`max_length` 512 tokens for query + chunk, truncation counted".

Why it is wrong (my measurement on dev v2, prefix representation):
- 25.7 % of chunks (80 of 311) exceed 512 tokens.
- In 55 of 433 (question, evidence chunk) pairs (12.7 %), the evidence string ends beyond about 500 tokens, so it is cut off.
- In 12 of 257 answerable dev questions, every evidence chunk has the evidence beyond about 480 tokens. These are 8 technical_identifier, 2 protocol_howto and 2 known_errata. For those questions the cross-encoder cannot see the answer at all.
- Models support longer input: gte-rr and bge-rr-m3 8192 (gte card: max input 8192), jina-rr 1024 (its card also describes a sliding window).
- A uniform 512 is "fair" between models but tests truncation as much as reranking quality. It pushes down exactly the identifier-heavy long tables where the roadmap warns rerankers hurt. A "no rerank" verdict would then say little about rerankers.
- "Truncation counted" only counts. The spec does not say which side is cut (it must be only the chunk, never the question), nor whether the evidence-lost count is reported.

Fix:
- Pre-register one long-chunk rule for all models, for example: a chunk over 512 tokens (query + prefix) is scored in 512-token windows with 128-token overlap and takes the maximum window score. Only 26 % of chunks need more than one window, so the cost is about +40 %.
- Alternative: keep the cap, but then report per model the number of candidate pairs truncated and the dev answerable questions whose evidence was cut in every evidence chunk (12 with the XLM-R count above), and evaluate technical_identifier separately.
- State `truncation='only_second'` (cut the chunk, never the query).

---------------------------------------------------------------
🔴 F3. The per-category guard is ill-defined, and the S6 (b)/(c) checks are structurally biased against any rerank
Spec text (item 5): "also no question category on dev may lose more than 0.02 EvidenceMRR"; "judged … with the S5 rule plus the S6 checks (a)–(c)".

Why it is wrong:
- `benchmark.aggregate` (`benchmark.py:~222`) returns None for EvidenceMRR when a category has no answerable questions. `ambiguous` and `unsupported` have none. The subtraction in the guard raises TypeError, or the categories are silently skipped. Neither is written down.
- One question that moves from rank 1 to rank 2 costs 0.5/n. For known_errata (n = 8) that is 0.0625, for escalation (n = 5) 0.10, for alias (n = 21) 0.024, for exact_spec (n = 25) exactly 0.020. That last one sits on the float boundary of "more than 0.02".
  - For every category with n ≤ 25 the guard means "no rank-1 question may lose a single place".
  - Standard error of a category mean at n = 26 is about 0.07, so the guard fires on noise.
- The guard is checked only after the selection, with "Fail: no rerank". A config that would pass is never tried.
- S6 (b) (`retrieve.py` `safety`: `multi_worse == 0`) is a zero-tolerance rule. Dev has only 2 multi-product questions (holdout size unknown to me), so it is nearly vacuous on dev but binary on a handful of holdout questions. (c) (`none_EvidenceMRR >= base − 1e-4`) is a zero-tolerance rule over 172 dev questions. A reranker that reorders everything will almost surely fall by more than 1e-4 somewhere. S9 passed these because fusion had a +0.063 gain; a rerank gain is likely much smaller.
- The `safety()` function reads `r["route"]["products"]`. A rerank lane must expose `last_route` and the rows must carry `route`, or (a) crashes.

Fix:
- Replace the 0.02 rule with a defined one:
  - Evaluated per category with at least 20 answerable dev questions (technical_identifier, protocol_howto, natural_language_paraphrase, exact_spec, alias, cross_product_disambiguation).
  - The statistic is the paired-bootstrap 95 % lower bound of (candidate − base) EvidenceRR. It fails when the upper bound is below −0.02, or, simpler, when more than a stated number of questions in that category drop by 2 or more ranks.
  - Categories with n < 20 are reported, not gated. Say that None is skipped.
- Fold the guard into eligibility (before item 5 selection) so a failing config does not end the stage with "no rerank" while a passing config exists.
- State that (b) and (c) are applied as in S6, and state in advance that the rule is conservative: a neutral reranker will fail it often. Print which check failed in `Rerank.json`.
- Require that the rerank lane provides `last_route` and keeps `route` in rows.

---------------------------------------------------------------
🔴 F4. Remote-code pinning is wrong, and jina also needs remote code
Spec text: "gte-rr … needs `trust_remote_code`, the remote code is pinned by the revision of `Alibaba-NLP/new-impl` and recorded"; jina listed with no code note.

Why it is wrong:
- The gte config has `auto_map` pointing to `Alibaba-NLP/new-impl--modeling.NewForSequenceClassification`, a different repo.
- In installed transformers 5.20.2, `dynamic_module_utils.py:576` documents `code_revision` as "defaults to main", and lines 608-609 copy `revision` into `code_revision` only when the code lives in the same repo as the weights.
- So pinning the gte model revision does NOT pin `new-impl`. Without `code_revision=<sha>` the code is fetched from `main`. Current `new-impl` sha is 40ced75c3017eb27626c9d4ea981bde21a2662f4 (last modified 2024-08-11); gte-rr sha is 8215cf04918ba6f7b6a62bb44238ce2953d8831c.
- jina-rr is tagged `custom_code` (`modeling_xlm_roberta.py`, flash-attention path; its card says to pass `use_flash_attn=False` without a GPU). It needs `trust_remote_code=True` too. Its sha is 9cfeff2df7d40d1b78e75e5e9cebec92a99813c9. The spec says nothing.
- This is arbitrary code running in the same process as the confidential PJI chunks and benchmark questions. The "no external data" rule is about network sends, but unpinned remote code is a supply-chain hole, and it breaks the byte-identical reproducibility claim.
- Both remote codes were written for transformers 4.39 and a flash-attn setup. The venv has transformers 5.20.2 on Python 3.14. I could not test loading (CPU busy), so a load failure is plausible. "A model that cannot load is skipped" covers it, but the stage should not plan around two models that may both be skipped.

Fix:
- Require `revision=<sha>` and `code_revision=<sha>` for every model that has custom code, with offline loading (`HF_HUB_OFFLINE=1`) after download.
- Download the code files and have them read once by a person or reviewer before the first run. Prefer to copy the reviewed `modeling.py` / `configuration.py` into the repository or the model directory at the pinned sha.
- Record both shas and the code file sha256 in `meta.json`.
- Add jina to the remote-code list, with `use_flash_attn=False`.

---------------------------------------------------------------
🟡 F5. The base ("no rerank") has no position in the tie rule
Spec text: item 3 "Plus the base without rerank"; item 5 "among eligible configs, best dev EvidenceMRR … From the tied group the cheapest wins: smaller N, then rr before rrf …"; "If the selected config is not 'no rerank'".
Problem: nothing says whether the base is in the tie pool, and where it ranks in the cheapness order. As written, "no rerank" can never be selected by item 5, so the later "not no rerank" branch is dead text, or the base is silently in the pool and wins every tie (the sensible behaviour, but unwritten).
Fix: put the base in the pool as the cheapest option (N = 0). Add the cascade: if the base is tied with the best, no rerank. Otherwise the cheapest member of the tied group that passes the S5 rule, the S6 checks and the F3 guard (so one failing cheap config does not hide a passing one).

🟡 F6. `score` is undefined after reranking; Gate's score scale
Spec text: item 5 "trace shows the base rank and the reranker score per hit"; item 3 configs `rr-N` / `rrf-N`.
Evidence:
- `benchmark.py:score_question` records `top_score = scores[0]` and `score_margin = scores[0] − scores[1]` from whatever the retriever returns, and `run()` stores them for all ambiguous / unanswerable questions (`non_answerable`). B5 Gate thresholds come from these (BV2 item 4, roadmap risk 5).
- The scores can be the fused score (RRF, a pure function of ranks, about 0.033 maximum), the raw cross-encoder score (unbounded logits for bge-rr, a different scale for gte / jina), or an RRF of two rankings (which depends on N). The spec does not say which.
- RRF scores carry no relevance information beyond lane agreement. The cross-encoder score is the only content-aware relevance signal in the stack, which is exactly what Gate needs for the ambiguous / unsupported / escalation questions (16 / 18 / 14 on dev).
Fix:
- State the returned `score` for each config (suggested: rr-N → cross-encoder score; rrf-N → the RRF-of-two score), and always keep both the cross-encoder score and the base RRF score in the row and the trace.
- Say that Gate derives its thresholds after Rerank is decided, from the adopted path's score, and that nothing is hard-coded here.
- Consider an explicit, pre-registered output "cross-encoder score of the top 6 for Gate, even when the order is not changed", so a rejected reorder does not discard the Gate signal. Ask the operator.
- Fix the scale statement: sigmoid or raw logit, one choice per model, recorded.

🟡 F7. Holdout reuse and selection bias
Spec text: "Scored on v2", "scored on dev and holdout", "holdout aggregates", S5 rule with "holdout … at most one question lower".
Problem:
- `holdout_v2` is not blind (Planned order decision 2). The holdout aggregates of all 12 configs are looked at, in addition to the dozens of Dense-2 configs. Adoption needs dev gain > 0, but the selected config is the dev maximum of 12 correlated configs, so dev gain is positive by construction (selection bias). The only guard is "holdout at most one question lower" (about 0.004 of 250), which a neutral reranker passes about half the time.
- The Dense-2 spec has the final end-to-end check on Benchmark-4 (Dense-2 item 6 (iii)); this spec has none.
Fix:
- Report holdout only for the selected config and the base (also helps F1).
- Add one sentence: the adopted rerank is confirmed once on Benchmark-4 with the same rule, and a rerank that fails there is reverted before Gate.
- Say in item 5 that the dev gain is optimistic by construction.

🟡 F8. Eligibility measurement protocol is incomplete
Spec text: item 4.
Missing:
- Which 50 questions (suggest the first 50 by id order or a seeded draw).
- Timing for N = 20 separately from N = 50 (the N = 20 configs only re-use scores, not the timing).
- Thread count, batch size and length-sorted batching.
- The definition of "peak" (process peak RSS during scoring of 50 pairs at the full length, as `embed.py` need_gb) and that fp32 weights from F16 / BF16 checkpoints (gte, jina) are upcast.
- Batch size also changes tiny float results, so fix it (stored scores make Rerank.json stable, but live `retrieve()` scores will differ in the last digits).
Fix: add these to item 4 in one sentence each.

🟡 F9. Required behaviours with no test or text
- Item 7 lists no test for: the live memory gate (BV2 acceptance decision 4: refuse with a message when available memory is below need), which the rerank live path needs the same as the encoder; truncation / windowing (F2); `retrieve()` and `cli.py` integration (item 5 says "the CLI and `retrieve()` rerank"); `retrieve(k)` with k ≤ N (candidates must come from `Fused.search(query, N)`, not from the top-k cut); skipped-model reporting; a model with missing stored scores raising.
- `Fused.search` (`retrieve.py:715-731`) returns the ranked union cut at the requested k. Say that the N candidates are the top N of that fused ranking, and that when the product-filtered pool has fewer than N chunks, all of them are scored.
- `retrieve()` builds `h["lanes"]` from `lane.last_ranks` (`retrieve.py:1411-1413`); the rerank wrapper must pass it through.
Fix: add these to item 7.

🟡 F10. Tie-group member may be worse than the base, and jina's place
Spec text: item 5 "tied group … cheapest wins".
Problem: the bootstrap tie is against the best config. The cheapest tied config can have a lower dev EvidenceMRR than the base, then fails the S5 rule, and the stage ends at "no rerank" although a tied config passes. Covered by the F5 cascade. Also confirm in text that jina is excluded from "best" (item 4 licence rule does this implicitly; say so, otherwise an ineligible best could define the tie group).

🟡 F11. Excluding Qwen3-Reranker rests on a misreading
Spec text: "Qwen3-Reranker and other LLM-based rerankers are out of scope (Planned order 2026-10-21: LLM-based ranking waits until the retrieval stack is done)".
Problem: the 2026-10-21 line defers answer generation and LLM-based ranking "until the whole retrieval stack (embedding, fusion, rerank, Gate) is done", and the operator's own quote is about feeding the LLM. Rerank is part of that stack, so the citation does not clearly cover a 0.6 B cross-encoder reranker. Dense-2 already admits a 4B embedding LLM. Not a blocker, since it is a scope choice, but the stated reason is shaky.
Fix: say "out of scope by claude_2's choice (CPU cost, 28 layers), operator may add `Qwen/Qwen3-Reranker-0.6B`", or ask the operator one question.

---------------------------------------------------------------
🟢 F12. `rrf-N` tie-break and the `rr-N` stable order are not stated. Name them: ties by base rank, then chunk_id, as `Fused`.
🟢 F13. Score store key: the key "(model, question, chunk)" must also include the model revision, `max_length`/window rule and the prefix representation text, otherwise a changed rule silently re-uses old scores. Use `emb_key`-style hashes under a per-revision directory and write the settings to `meta.json`.
🟢 F14. Grid fairness: 3 models × {rr, rrf} × N ∈ {20, 50} with RRF k 60 and equal weights is a fair, untuned grid; uniform truncation is fair across models but see F2. The tie-break "smaller N, then rr before rrf" favours the lower-variance-cost option, not the safer one (rrf is the dampened variant). Acceptable if stated as a cost rule; say so.
🟢 F15. `requirements-embed.txt` is not mentioned for the reranker dependencies (none expected beyond transformers, but flash-attn must not be required). The "jina-rr … Measured as a reference only" label should carry the licence string in `Rerank.json`.

---------------------------------------------------------------
Checked and found correct
- Licences and parameter counts on the Hub cards match item 1 (apache-2.0 / apache-2.0 / cc-by-nc-4.0; 568 M / 306 M / 278 M). gte-rr and jina-rr are `custom_code`, bge-rr-m3 is not.
- Candidates come from the filtered, access-controlled lanes, so reranking cannot reintroduce excluded documents (item 7 tests it).
- RRF k 60 and equal weights are the S9 published defaults, not tuned.
- `adoption()` (`retrieve.py:439`) and `tie_group()` (`retrieve.py:741`) can be reused; `tie_group` takes only dev EvidenceRR, as item 5 assumes.
- Sealing: scores keyed by hashes, never text; holdout aggregates only.

Could not check
- Real speed and memory of the three models (CPU busy with the Dense-2 embedding job), and whether the gte / jina remote code loads under transformers 5.20.2 on Python 3.14. All time and memory figures above are estimates from the S9 item 2 numbers.
- The holdout's size per product group (not read), so I can only say dev has 2 multi-product questions.
- What Dense-2 will select as the base answer path (changes the memory budget in F1).
- Whether `bge-reranker-v2-m3` needs a pad / BOS variant in the tokenizer (standard XLM-R pair encoding is assumed).
