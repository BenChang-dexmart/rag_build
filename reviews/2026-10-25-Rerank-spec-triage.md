Triage: Sonnet 5.5 (high), 2026-10-25, of reviews/2026-10-25-Rerank-spec.md.

Spec: scratchpad `rerank-spec.md` (items cited as "item N"). Checked against `docs/MILESTONES.md` (S5/S6 adoption rule and checks (a)-(c), S9, BV2, B3, B2, Planned order incl. the 2026-10-21 and 2026-10-25 decisions), `docs/RETRIEVAL_ROADMAP.md`, the revised Dense-2 spec and its triage (base-first tie rule, measurements before scoring, Benchmark-4 as the blind confirmation), `bench4-spec.md`, and the working tree: `retrieve.py` (`Fused`, `adoption`, `safety`, `_judge`, `tie_group`, `paired_interval`, `candidates`, `path_lane`, `retrieve()`), `embed.py` (`RERANK`, `run_rerank`, `rr_speed`, `main`), `eval/benchmark.py` (`score_question`, `aggregate`). Also checked: installed `transformers` 5.20.2 `dynamic_module_utils.py` (lines 576, 608-609), the HF cache listing. No model was run; holdout files and the sealed directory were not read.

Constraints used: deadline (hand-in next Tuesday, about two days), CPU only (12 cores, 6.9 GB RAM, about 4 GB free, shared with Dense-2 jobs), the operator's wording beats statistics, Benchmark-4 is the blind confirmation, no external data, `trust_remote_code` is a security matter, "quality verdict" and "live on this machine" reported separately (production generation is planned for a GPU server).

Tally: ACCEPT F4, F5, F8, F9, F10, F12, F13, F14, F15. ACCEPT-PARTLY F1, F2, F3, F6, F7. REJECT F11 (the citation is correct; one clause of wording added anyway). Parts of F1, F2, F3, F7 are rejected inside the finding.

Triage additions (not in the review, each one line in the ordered list): N = 10 added to the grid (free, reuses stored scores); memory is measured as one combined process; scores are stored as raw logits; a cost bound that makes the review's 12-30 CPU-hour figure irrelevant once the order of work is fixed.

---

## F1. Compute and eligibility cannot pass; order of work wastes the hours (blocking)

Decision: ACCEPT-PARTLY.

Accepted (verified or consistent with the code):
- The order is wrong. `embed.py main()` scores all 50 candidates of every dev and holdout question first and runs `rr_speed` last (`--speed`), and `rr_speed` takes `cand["dev"][:50]`. The cheap eligibility check must come first, as Dense-2 item 0 does ("measurements before any scoring", table frozen before scoring).
- The 5.0 s limit is probably unreachable at N = 50 and perhaps at N = 20 on this CPU. That is an estimate (the reviewer's and mine), not a measurement, so the fix is to measure, not to change the limit. Size note for the estimate: for the two "base" models most of the 306 M / 278 M parameters are the 250 k-token embedding matrix, which costs no compute, so their per-pair time may be well below the granite-based extrapolation. This is another reason to measure first and decide on numbers.
- Memory: `granite` `need_gb` is 2.5 (measured peak 2.31 in S9). A sum "encoder peak + reranker peak" is pessimistic, because the encoder's peak is a 4096-token chunk batch and the live process only holds its weights while ranking. The right measurement is one process that does what the live path does (see the spec change). bge-rr-m3 (2.27 GB of fp32 weights) is still very likely ineligible; the table will say so with a number.
- Separate "quality verdict" from "live on this box" (Planned order 2026-10-22: generation is on a GPU server). This matches what Dense-2 does with its best-ineligible config.
- Fixed timing conditions (threads, batch, quiet machine). The Dense-2 embedding job is exactly the load that voids a timing.

Rejected or reduced:
- "Models that fail step A get dev quality only on the 50-question sample." Not needed as the only reference. The reviewer's 12-30 CPU-hours is the cost of scoring all three models at N = 50, which the new order never does. A config that is live-eligible costs by definition at most 5.0 s per question, so scoring 300 dev questions costs at most 25 minutes per (model, N) and the holdout the same. The expensive part is only the quality-only tier, and it is bounded by using N = 20 there: about 6 000 pairs per model for dev; at the review's pessimistic 0.4-0.8 s per pair that is under 1.5 h for a base model and about 3 h for bge-rr-m3. That is affordable once Dense-2's CPU load ends, and it is time-boxed (below). The 50-question sample stays as the first, cheap reference, not the only one.
- "Report the quality winner among all licence-eligible configs" as an unconditional deliverable. Made conditional on time: tier 2 and tier 3 below are run after tier 1, in the background, and are reported as "not run" when the hand-in cut-off arrives.

Spec change:
1. Insert before item 1 a new item "0":
   "0. Measurements before any scoring (Rerank.0), nothing else heavy running (`os.getloadavg()[0]` at the start is recorded; a timing started above 1.0 is void and repeated). Sample: 50 dev v2 question ids, `random.Random(0).sample(sorted ids, 50)`. Candidates are those of the Dense-2 answer path. Per model, fp32 (F16/BF16 checkpoints are upcast), 8 threads, batch 16, pairs length-sorted within a question, one warm-up batch, `max_length` and truncation as item 1: (a) median added time per question for N = 10, 20 and 50 separately (tokenize and score all N pairs; a candidate pool smaller than N scores the whole pool); (b) peak resident memory of one process that does what the live path does: loads the answer path's encoder(s), encodes the sample questions, loads the reranker, scores the N = 50 pairs of the sample (a model already loaded counts once). Both go to `index/rerank/<model>/meta.json` (`need_gb` = peak rounded up to 0.1 GB, also the live memory-gate value). The eligibility table of item 4 is computed from `meta.json` and the licence alone, written to `Rerank.json` (`live`: per model and N: seconds, GB, licence, `eligible`, reason) before any dev question is scored, and not changed afterwards. A model whose measurement cannot be made (does not load in one retry, code not reviewed) is ineligible."
2. Item 2, replace the sentence on scoring with: "Scoring is tiered. Tier 1: for every model that is live-eligible at some N, all dev questions at its largest live-eligible N (the smaller N re-use the first scores). Tier 2 (quality only): every other licence-eligible model, all dev questions at N = 20. Tier 3: `jina-rr` (reference), all dev questions at N = 20. Before tier 1 the 50-question sample of item 0 is also scored at N = 20 for every model (reference, low power, labeled). Tiers 2 and 3 run after tier 1, in the background, and what is not finished at the hand-in cut-off is reported as `not run`; they never delay Benchmark-4 or Gate."
3. Item 4 (eligibility): "Live eligibility per (model, N), from item 0 only: licence allows commercial use; median added time at most 5.0 s; combined peak (item 0 (b)) at most 4.0 GB. The verdict of item 5 uses live-eligible configs only. `Rerank.json` also reports, separately and never applied to `retrieve.DEFAULT`, a `quality_verdict`: the same rule over all licence-eligible configs that have full dev scores (tiers 1 and 2), dev only, with the reason each excluded config is not live (for stage 15 on the GPU server)."
4. Item 6 and 7: the table covers every config with its tier and `not run` where it applies.

---

## F2. The 512-token cap hides the evidence in a quarter of the chunks (blocking)

Decision: ACCEPT-PARTLY.

Reason: the measurement (80 of 311 chunks over 512 tokens; 12 of 257 answerable dev questions with every evidence chunk's evidence beyond the cap) is plausible and consistent with the `e5-small` truncation counts used in the Dense-2 triage (72 / 81 of 311 at 512). A cut chunk is harmful for `rr` on long identifier tables, so the report must show it.

Rejected: the 512-token window with 128 overlap and max over windows. It is a new scoring representation, adds code and about 40 % CPU on top of an already tight budget, and the Dense-2 triage (finding 12) rejected windows for the same reason ("splitting chunks into windows is out of scope"). Raising the cap to 1024 is also rejected: it costs about 25 % more per pair and pushes N = 20 and N = 50 further past the 5.0 s limit; eligibility would then be measured on a configuration chosen to make the model look worse in time. The cap stays at 512, uniform, and the loss is reported rather than hidden.

Spec change: item 1, replace "`max_length` 512 tokens for query + chunk, truncation counted" with: "`max_length` 512 tokens for query + chunk; only the chunk is cut (every dev question is shorter than 256 tokens, checked, so the library's default truncation never touches the query); chunks are not split into windows (out of scope). `meta.json` counts the truncated pairs and lists the keys of the truncated chunks. Item 6 reports per model: the number of truncated candidate pairs; the dev answerable questions whose evidence chunks are all truncated (a chunk-level upper bound, as the evidence may sit in the first 512 tokens); and the config's dev EvidenceMRR on those questions and on the rest. A loss on the truncated questions is not evidence against the reranker. The verdict `no rerank` is stated with this limit: it concerns a 512-token reranker, not rerankers in general."

---

## F3. Per-category guard ill-defined; S6 (b)/(c) biased against any rerank (blocking)

Decision: ACCEPT-PARTLY.

Verified: `benchmark.aggregate` returns `None` for EvidenceMRR in a category without answerable questions (`mean([])`), so `ambiguous` (16) and `unsupported` (18) would raise a TypeError in a subtraction. A point guard of 0.02 is a rank-1 -> rank-2 move of one question for any category with n <= 25 (0.5 / 25 = 0.02 exactly, on the float boundary), so it fires on noise. The guard is also checked only after the selection. The `safety()` function reads `r["route"]["products"]`, so the rerank lane must expose `last_route` and the rows must keep `route`.

Accepted: define the guard statistically, apply it before the selection, skip `None` categories, print which check failed, require `last_route` / `route`.

Rejected / kept:
- S6 (b) and (c) are not relaxed. They are the standard adoption rule of S6, S7, S9, B3 and B2, and the operator's word for Rerank is "kept only if the ablation supports it". A neutral reranker failing (c) is the intended behavior (no rerank). The spec states this and `Rerank.json` records which check failed. Rerank cannot add contamination for a routed single-product question, because the candidates come from the filtered lanes.
- The reviewer's variant "fails when the upper bound is below -0.02" is replaced by the simpler "fails when the upper bound is below 0" (a reliable loss of any size). With n = 25-71 per category a bootstrap can only detect a reliable loss, which is what the guard is for; a smaller, non-significant loss is reported, not gated. This is weaker than the old 0.02 point rule on large categories and stronger against noise on small ones; the overall S5 gain and the base-first tie rule (F5) carry the rest. Operator wording does not fix this number (the 0.02 was claude_2's).

Spec change: item 5, replace "also no question category on dev may lose more than 0.02 EvidenceMRR" with: "Category guard (dev): for every category with at least 20 answerable dev questions (today technical_identifier, protocol_howto, natural_language_paraphrase, exact_spec, alias, cross_product_disambiguation) the paired bootstrap 95 % interval of (config - base) per-question EvidenceRR (10 000 resamples, seed 0; `paired_interval`) must not lie wholly below 0. Categories with fewer answerable questions, and those without any (`None`), are reported and not gated. A config that fails the guard leaves the pool of item 5. The S6 checks (a)-(c) are applied as in S6 to the selected candidate (item 5, cascade); the rule is conservative (c has no tolerance beyond 1e-4), so a neutral reranker is expected to fail it often, which means no rerank. `Rerank.json` records which check failed for each config. The rerank lane exposes `last_route` and every row keeps `route` (`safety()` needs it)."

---

## F4. Remote-code pinning is wrong; jina also needs remote code (blocking)

Decision: ACCEPT.

Reason: confirmed in the installed `transformers` 5.20.2 (`dynamic_module_utils.py` lines 576 and 608-609): `code_revision` defaults to `"main"` and takes the model's `revision` only when the code lives in the same repo as the weights. `gte-multilingual-reranker-base` has its code in `Alibaba-NLP/new-impl`, so pinning the weights does not pin the code. The jina snapshot in the HF cache contains `modeling_xlm_roberta.py`, `block.py`, `mha.py`, etc., so it also runs remote code. The current `embed.py` also resolves `revision=info.sha` from the Hub at run time (`model_info(...).sha`), which is not a pin at all. These models run in the same process as confidential PJI chunks and questions. Security matters, so this is a hard requirement.

Cost note: this is on the critical path, because bge-rr-m3 (the one model without custom code) is also the slowest and the most likely to fail item 0, while the only likely live-eligible model (gte-rr) has custom code. The code review is a few hundred lines per model and an agent can do it in minutes, so it is required, not optional. `jina-rr` is reference only and non-commercial; it gets the same treatment, last in priority, and is skipped first when time runs short.

Spec change: item 1, add: "Pinning: weights and code are pinned by constants in `embed.py`, not resolved at run time: `revision=<sha>` and, for a model with custom code, `code_revision=<sha>` (gte-rr: `Alibaba-NLP/new-impl`; jina-rr: its own repo). Both shas are written to `meta.json`. A model with custom code is used only after (1) its code files at the pinned shas are downloaded to `index/rerank/<model>/code/`, (2) a person or a reviewer agent has read them in full (network access, `subprocess`, `exec` / `eval`, `os.system`, pickle, file writes, telemetry) and the finding is saved under `reviews/`, (3) the sha256 of every code file is written to `meta.json`, and (4) loading is from that local directory with `HF_HUB_OFFLINE=1`. `jina-rr` is loaded with `use_flash_attn=False`; flash-attention is not a dependency. gte-rr and jina-rr are both marked custom code. A model that cannot be downloaded, installed, reviewed or loaded in one retry at the pinned versions (Python 3.14, `transformers` 5.20.2; the remote code was written for 4.39) is skipped and reported; there is no debugging beyond that (deadline)."

---

## F5. The base has no position in the tie rule

Decision: ACCEPT.

Reason: item 5 says "among eligible configs", the base is not one, and "If the selected config is not 'no rerank'" can never be true as written. The Dense-2 triage (finding 3) fixed the same defect with the base-first rule (BV2 acceptance decision 3: switch only when another config wins outside the tie). Rerank must read the same way, and it matches the operator's 2026-10-21 wording "kept only if the ablation supports it".

Spec change: replace item 5's first two sentences with: "Selection and adoption, fixed before any run. The pool is the live-eligible rerank configs (item 4) that pass the category guard (item 5, F3 text); its size is written to `Rerank.json`. Best = highest dev EvidenceMRR in the pool (equal values: by name). Tied = every pool config, and the base, whose paired bootstrap 95 % interval of the per-question EvidenceRR difference against the best includes 0 (10 000 resamples, seed 0, dev answerable questions; Dense-2 item 6 (i)). `jina-rr` and any licence-ineligible config are not in the pool, so they can neither be the best nor define the tie group. If the base (no rerank) is in the tied group, the verdict is `no rerank`. Otherwise the tied configs are tried in order of cost: smaller N, then `rr` before `rrf` (a cost rule: `rr` has no second ranking to fuse), then fewer parameters, then faster, then name; the first one that passes the S5 rule and the S6 checks (a)-(c) on dev and holdout becomes the verdict. If none passes: `no rerank`, with the failing check of each. The dev gain of a selected config is optimistic by construction (it is the maximum of correlated configs); the holdout guard and Benchmark-4 are the controls."

---

## F6. `score` is undefined after reranking; Gate's score scale

Decision: ACCEPT-PARTLY.

Verified: `benchmark.score_question` takes `top_score = scores[0]` and `score_margin = scores[0] - scores[1]` from whatever the retriever returns, and `run()` stores them in `non_answerable` for ambiguous and unsupported questions. So whatever a reranked hit carries as `score` becomes Gate's input if rerank is adopted. An RRF score is a function of ranks only (maximum about 0.033), while a cross-encoder score is content-aware, which Gate needs.

Accepted: state the returned score per config; keep both in rows and trace; fix the scale statement.

Rejected: asking the operator whether to compute the cross-encoder score "even when the order is not changed". That is a Gate design question, not a Rerank decision, and it costs nothing here: the cross-encoder scores of every scored question are already stored by hash, so Gate can try "cross-encoder top score / margin" as one more candidate signal offline (Planned order decision 5: candidates side by side) from the stored scores of the best live-eligible model. If it wins in Gate, putting a reranker in the live path just for the score is Gate's decision at the combined acceptance. The Rerank spec only has to make that possible and say that nothing is hard-coded.

Added (triage): store the raw logit. `CrossEncoder.predict` applies a sigmoid for one label by default; with 6-decimal rounding, logits above about 14 collapse to 1.0 and tie exactly at the top, where `rr` ordering matters most. Sigmoid is monotonic, so ordering is the same, and Gate can apply it later.

Spec change: item 2, add: "Scores are stored as raw logits (`activation_fn` identity), 6 decimals; no sigmoid is applied or stored." Item 5, replace the pass sentence with: "Pass: the CLI and `retrieve()` rerank. Per hit the trace and the rows carry `base_rank`, `rrf_score` (the base score) and `ce_score` (the raw logit). The `score` a config returns is `ce_score` for `rr-N` and the RRF-of-two score for `rrf-N`; Rerank.json records which. Gate derives its thresholds after Rerank is decided, from the adopted path's score or from the stored `ce_score` as an offline Gate candidate; nothing is hard-coded here."

---

## F7. Holdout reuse and selection bias

Decision: ACCEPT-PARTLY.

Accepted: the holdout is not blind (Planned order decision 2), and scoring all configs on it is both a selection-bias risk and (with F1) wasted CPU. Holdout is scored for the base and for the tied group only (a tied group shares scores: `rr-N` and `rrf-N` of one model and N use the same pairs, so it is a small number of distinct (model, N) sets). Benchmark-4 is the blind check; `bench4-spec.md` item 5 already scores the Rerank selection once on `holdout_v3`.

Rejected: "a rerank that fails on Benchmark-4 is reverted before Gate". Benchmark-4 item 5 and the Dense-2 triage (finding 5) say that no retrieval choice is changed from Benchmark-4 numbers; a drop is a finding for the combined acceptance (a switch is a one-line revert). Rerank follows the same rule so that the run is not decided by 160 questions without the operator. The consequence is recorded for the operator list: Gate thresholds are derived on the adopted path, so a later revert needs Gate's dev thresholds re-derived (cheap, stored scores).

Spec change:
- Item 3: "Holdout aggregates are produced for the base and the configs of the tied group (item 5) only; every other config is dev only."
- Item 5, append: "Benchmark-4 item 5 scores the Rerank selection once on `holdout_v3`; a drop of the chosen path below the base is a finding for the combined acceptance, not an automatic revert. If Dense-2 switched the path, Benchmark-4 also scores `base + the Rerank selection`."

---

## F8. Eligibility measurement protocol incomplete

Decision: ACCEPT.

Reason: confirmed in the draft code: `rr_speed` uses `cand["dev"][:50]` (file order, not seeded, and categories are not mixed), measures N = 20 and N = 50 only as a re-use of the same sample, does not fix threads (it reads `torch.get_num_threads()`), has no load check, and `peak_gb()` is recorded after the scoring run, not for the live process. All of it is covered by the new item 0 under F1.

Spec change: done under F1 item 0 (seeded sample; N timed separately; threads 8; batch 16; length-sorted batches; warm-up; load average recorded; combined-process peak; fp32 upcast). Add one sentence: "Batch size and thread count are constants; stored scores are what `Rerank.json` reads, so a live `retrieve()` score may differ from the stored one in the last digits."

---

## F9. Required behaviors with no test or text

Decision: ACCEPT.

Reason: confirmed. `Fused.search(query, k)` cuts the ranked union at `k` (and each lane is cut at `RRF_DEPTH` = 50, so the union of two lanes can hold up to 100 chunks); candidates must be `Fused.search(query, N)` and the final cut is applied after reordering. `retrieve()` builds `h["lanes"]` from `lane.last_ranks`; a rerank wrapper that does not pass `last_ranks` through breaks the trace. `embed.check_memory_gb` exists, but no test calls it for the reranker.

Spec change: item 2, add: "The N candidates are the top N of the answer path's fused ranking (`Fused.search(query, N)`); `retrieve(k)` reorders those N and returns the first k (k <= N); a pool with fewer than N chunks is scored whole; the wrapper keeps `last_route` and `last_ranks`." Item 7, add tests: live memory gate refuses with a message when available memory is below `need_gb`; truncation: only the chunk is cut and the query is never shortened, truncated pairs are counted; `retrieve(k)` with k <= N and a pool smaller than N; CLI / `retrieve()` integration with the trace fields `base_rank`, `rrf_score`, `ce_score` and `lanes`; a skipped model is reported as skipped; a missing stored score raises (does not default to 0); stale scores (changed settings hash, F13) are refused; the category guard skips a `None` category; the base is in the tied group -> `no rerank`; the cascade takes the next tied config when the cheapest fails S5; a licence-ineligible model never wins; the code-review gate (F4) refuses to load an unreviewed remote-code model.

---

## F10. Tie-group member may be worse than the base; jina's place

Decision: ACCEPT (covered by F5).

Reason: the cascade in F5 tries the tied configs in cost order against the S5 rule and S6 checks, and a tied config below the base fails S5's `dev_gain > 0`. `jina-rr` is explicitly outside the pool (licence), so it cannot define the tie group. Both are in the F5 text.

---

## F11. Excluding Qwen3-Reranker rests on a misreading

Decision: REJECT (finding); one clause of wording added.

Evidence: the Planned order decision of 2026-10-21 reads: "Generation is not connected until the whole retrieval stack (embedding, fusion, rerank, Gate) is done ... Answer generation and LLM-based ranking or query rewriting stay out of scope until then." Qwen3-Reranker is a causal LM scoring a yes / no token, so it is "LLM-based ranking", and the sentence defers it until the stack, including the cross-encoder Rerank stage, is done. The spec's citation is accurate. The reviewer's reading (the operator's quote is about feeding an LLM) is the weaker one, and a reviewer cannot treat the choice as shaky when the text names "LLM-based ranking" outright. Dense-2 admits a 4B embedding model, which is not ranking and was the operator's request (「bge-m3 的 sparse 和多向量」 and the larger embedders).

Spec change (wording only): item 1, replace the Qwen3 sentence with: "Qwen3-Reranker and other LLM-based rerankers are out of scope (Planned order 2026-10-21: LLM-based ranking waits until the retrieval stack, rerank included, is done; they also cost 28 decoder layers per pair on this CPU)." No operator question is added.

---

## F12. `rrf-N` tie-break and `rr-N` stable order

Decision: ACCEPT.

Spec change: item 3: "(a) `rr-N`: ... ties by base rank. (b) `rrf-N`: RRF score of the base rank and the cross-encoder rank (k 60, equal weights) over the top N, ties by base rank. A chunk outside the top N keeps its base position after the N reordered ones." Base rank is unique, so no further tie-break is needed (this is more conservative than `Fused`'s `chunk_id` tie-break, because the base is the incumbent).

---

## F13. Score store key

Decision: ACCEPT.

Reason: `embed.pair_key` is the hash of query and document text only, so a new revision, a changed `max_length`, a different prefix representation or a changed activation silently re-uses old scores. The Dense-2 stored-score rule (`corpus` hash, loading refuses a different chunk set; `retrieve.load_scores`) is the existing pattern.

Spec change: item 2: "Scores live under `index/rerank/<model>/` with a `meta.json` holding `settings` (a hash of model revision, `code_revision`, `max_length`, truncation rule, dtype, prefix representation, activation) and `corpus` (hash of the visible prefix texts, as `retrieve.corpus_hash`); loading refuses a store whose `settings` or `corpus` differ. Keys are hashes of question and chunk text, never text. The directory is under gitignored `index/`." Because the key is per pair, a Dense-2 switch of the answer path costs only the pairs not scored yet (no change of procedure; for the code owner).

---

## F14. Grid fairness

Decision: ACCEPT (wording) and one grid change.

Reason: 3 models x {rr, rrf} x N with RRF k 60 and equal weights is an untuned grid; the uniform cap is fair across models. The tie-break order "smaller N, then rr before rrf" is a cost rule, not a safety rule; saying so costs nothing.

Spec change: item 3, add N = 10: "N in {10, 20, 50}; 3 models x 2 x 3 = 18 configs plus the base." Reason (triage addition): `N = 10` costs no scoring (a subset of the first 10 of the stored scores) and only one more timing in item 0, and given the 5.0 s limit it is the N most likely to be live-eligible at all. Item 5's cost order is described as a cost rule (F5 text).

---

## F15. Dependencies and licence string

Decision: ACCEPT.

Spec change: item 6: "`Rerank.json` records per model: model id, revision, `code_revision`, licence string from the card, parameter count." Item 1, add: "`requirements-embed.txt` lists any added reranker dependency; `flash-attn` must not be required."

---

## Ordered list of spec edits

1. Item 0 (new): measurements before any scoring, seeded sample, N = 10 / 20 / 50 timed separately, combined-process peak, quiet-machine rule, frozen eligibility table (F1, F8).
2. Item 1: pinning with `revision` and `code_revision` constants, code reviewed and stored locally, offline load, sha256, jina marked custom code and `use_flash_attn=False`, one-retry skip rule (F4); cap 512, only the chunk is cut, truncation counts and the split of dev EvidenceMRR on truncated and other questions, `no rerank` stated with this limit (F2); Qwen3-Reranker wording (F11); dependency line (F15).
3. Item 2: tiered scoring (tier 1 live-eligible models at their largest eligible N; tier 2 quality-only at N = 20; tier 3 jina at N = 20; the 50-question sample first; time-boxed, `not run` reported) (F1); N candidates = top N of `Fused.search(query, N)`, `retrieve(k)` cut after the reorder, pool smaller than N (F9); raw logits (F6); store `settings` and `corpus` hashes, refuse on mismatch (F13).
4. Item 3: N in {10, 20, 50}, 18 configs plus base (F14); ties by base rank (F12); holdout only for the base and the tied group (F7).
5. Item 4: eligibility per (model, N) from item 0 only; verdict uses live-eligible configs; separate `quality_verdict` (dev only, never applied to `DEFAULT`) (F1).
6. Item 5: base-first pool / best / tie / cost order / cascade (F5, F10); category guard as a paired-bootstrap rule on categories with at least 20 answerable dev questions, applied to the pool, `None` skipped (F3); S6 (a)-(c) stated as conservative, failing check recorded (F3); score semantics and trace fields (F6); optimism of the dev gain and the Benchmark-4 pointer without automatic revert (F7).
7. Item 6: table with tier, `not run`, interval vs base (dev; pooled only for the tied group), licence string, revisions; best config that is not live (quality only) next to the live verdict; two separate fields `verdict` (rule) and `recommendation` (claude_2) as in Dense-2 item 7 (F1, F15).
8. Item 7: the tests listed under F9, plus the toy tests of the guard and the cascade.
9. Out of scope: add "windowing of chunks over 512 tokens", "a live path for models whose code has not been reviewed".
10. Operator list for the combined acceptance (new paragraph): the rule's verdict on this machine versus the quality verdict for the GPU server; the 5.0 s limit and 4.0 GB are claude_2's numbers (shown in the table, the operator may change them); remote-code models used only after the recorded code review; the 512-token cap and its measured loss; Qwen3-Reranker not run; Gate thresholds are derived on the adopted path, so a later revert after Benchmark-4 needs them re-derived.

## Code consequences (for the implementer; not spec text)

- `embed.py`
  - `RERANK`: pinned `revision` and `code_revision` constants (replace `model_info(...).sha`), `custom_code` flag for gte-rr and jina-rr, load from `index/rerank/<model>/code/` with `HF_HUB_OFFLINE=1`, `use_flash_attn=False` for jina, `activation_fn` identity (raw logits), explicit `torch.set_num_threads(8)`, batch size 16 as a constant. `need_gb` guesses (3.5 / 2.5 / 2.5) are replaced by the measured combined peak.
  - `rr_speed` and `main()`: a seeded 50-question sample instead of `cand["dev"][:50]`; N = 10 / 20 / 50 timed separately; load average recorded; the combined-process peak; the speed step runs first and writes the eligibility table before `run_rerank`.
  - `run_rerank`: the current `main()` builds pairs for every set at N = 50. It must take (set, N) per tier, score only the largest live-eligible N, and write `settings` and `corpus` hashes to `meta.json` (refuse on mismatch). The truncation count must keep the keys of truncated chunks and be split per question for item 6.
- `retrieve.py`
  - New rerank lane: `search(query, k)` takes `Fused.search(query, N)`, reorders by `rr-N` / `rrf-N`, ties by base rank, passes through `last_route` and `last_ranks`, returns `ce_score`, `rrf_score` and `base_rank` per hit; stored-score variant for the benchmark, live variant for `retrieve()` with the memory gate.
  - Selection: reuse `tie_group` and `paired_interval` (base-first test, category guard on categories with at least 20 answerable questions, `None` skipped), then the cost-ordered cascade through `adoption` and `_judge` / `safety` (needs `route` in the rows and `filtered = True`).
  - `run_rerank_stage` / `--rerank`: `Rerank.json` with `live`, `table`, `quality_verdict`, `verdict`, `recommendation`; holdout scored for the base and the tied group only; sealed aggregates; byte-identical.
- `eval/benchmark.py`: no change. `top_score` / `score_margin` come from the returned `score` (F6); Gate decides which signal it thresholds.
- Companion edit outside the spec (as in the Dense-2 triage): `bench4-spec.md` item 5 gets "if Dense-2 switched the path, also score `base + the Rerank selection`".
