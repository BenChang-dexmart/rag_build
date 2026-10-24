Triage: Sonnet 5.5 (high), 2026-10-25, of reviews/2026-10-25-Dense2-spec.md.

Spec: scratchpad `dense2-spec.md` (items cited as "item N"). Checked against `docs/MILESTONES.md` (S8, S9, BV2, B3, B2, Planned order incl. the 2026-10-25 decision), `retrieve.py` / `embed.py` working tree (Dense-2 code is already there), `eval/results/B2.json`, `gemini_v2.json`, `index/embeddings/*/meta.json`, the HF cache. Holdout files and the sealed directory were not read.

Constraints used: deadline (next Tuesday), the operator's own wording beats statistics, Benchmark-4 holdout is the blind confirmation before any answer-path change is final, no external data, 6.9 GB RAM / no GPU.

Tally: ACCEPT 2, 8, 9, 14, 15, 16, 17, 18. ACCEPT-PARTLY 1, 3, 4, 5, 6, 7, 10, 11, 12, 13. No finding is rejected whole; finding 1's factual claim is wrong (the 2026-10-25 decision is committed), and parts of 3, 4, 5, 11, 12, 13 are rejected inside the finding.

---

## 1. Operator decisions not in MILESTONES; "Benchmark-4" undefined (blocking)

Decision: ACCEPT-PARTLY (the factual claim is wrong; one wording change kept).

Reason:
- The claim "MILESTONES.md has no 2026-10-25 entry" is false in the current file. Commit `fbab530` put "Decision (2026-10-25, operator, answers 「1B 2好 3好 4好」)" into the Planned order (`docs/MILESTONES.md` lines 624-629). Item 1 of it says Dense-2, Rerank, Benchmark-4 and Gate run in one go with one combined acceptance, and "supersedes BV2 acceptance decision 5 and the 2026-10-24 per-stage acceptance, 「我希望是每個Section驗收」". Item 2 defines Benchmark-4 as a fresh sealed holdout before Gate; item 5 says candidates are compared side by side. The reviewer read an older copy (its line numbers 608-635 do not match the committed file). The spec's "Planned order decision 2026-10-25 (2)" citation is correct.
- What stays valid: Benchmark-4 has no stage section in MILESTONES yet (only the draft `bench4-spec.md`), so item 6(iii) is a forward reference. That is fine only if Dense-2 does not depend on it.
- Not a spec change but a gap to fix: `rag/CLAUDE.md` still says "每個階段做完就停下來交操作員驗收 ... 取代先前的『可以連跑多階段』". The MILESTONES decision overrides it by its own words, but a future session reading CLAUDE.md first will stop after Dense-2. Add one line to `rag/CLAUDE.md` pointing at the 2026-10-25 decision (operator decision is already on record; claude_2 can make the edit).

Spec change: replace item 6(iii) with:
"(iii) `holdout_v2` has been scored by BV2, B3 and B2 and is not blind any more (Planned order decision 2026-10-25 (2)); here it is only the S5 guard. The blind check of the chosen end-to-end path is Benchmark-4 item 5 (a separate stage in the same run); Dense-2 does not depend on it and does not read `holdout_v3`."

---

## 2. m3-sparse / m3-colbert ineligible by construction; config (d) undefined (blocking)

Decision: ACCEPT, option "score-only this stage".

Reason: confirmed. Item 2 says these lanes have no live path; item 5(iii) says eligibility "needs their live path"; item 2 also allows "build it afterwards if selected", which makes eligibility depend on a build inside the stage and breaks "fixed before any run". A ColBERT live path cannot be stdlib (about 150 k document vectors x 1024 dims) and a sparse live path needs the 3.5 GB fp32 bge-m3 pass per query. Neither fits the deadline. Scoring them still delivers what the operator asked for (「bge-m3 的 sparse 和多向量」 compared side by side). The dense bge-m3 part of (d) is the stored S8 bf16 vector, while the m3 outputs come from an fp32 pass (code in `embed.run_m3` already checks that pass against the stored vectors, min cosine 0.99); record both.

Spec change:
- Item 2, replace the last sentence ("If one of them is selected ... item 6") with: "In this stage `m3-sparse` and `m3-colbert`, and every config that contains one (pairs with them, and config (d)), are score-only: scored and reported, marked `eligible: false (no live path)` in the eligibility table, never selected. If such a config would have won, item 7 reports it as the best ineligible config; a live path is then a follow-up decision for the operator and is not built here."
- Item 5(iii), replace with: "(iii) `m3-sparse` and `m3-colbert` have no live path; a config containing one is ineligible."
- Item 1, `m3-sparse` / `m3-colbert` paragraph, append: "One fp32 pass per text, `max_length` 4096. Sparse: ids of cls, eos, pad and unk are dropped, only weights > 0 are kept. Multi-vector: every token after the first (the end-of-sequence vector is kept); texts are encoded one at a time, so there is no padding to mask. Fidelity check before any score is written: the normalized first-token vector of this pass has cosine >= 0.99 with the stored S8 bge-m3 dense vector for 8 chunks, otherwise the run stops (bf16 stored vs fp32 explains the gap). The bge-m3 dense vector in config (d) is the stored S8 bf16 vector; the two precisions are recorded in `Dense2.json`."
- Out of scope, add: "a live query path for `m3-sparse` / `m3-colbert`".

(This also covers finding 14.)

---

## 3. Selection rule does not protect the base; multiplicity (blocking)

Decision: ACCEPT-PARTLY.

Accepted:
- Base protection. Confirmed in code: `simplest` and the earlier `min(ties["tied"], key=(DENSE params, speed, name))` pick the smallest model of the tied group, then `_judge` compares it with the current path. In BV2, B3 and B2 this never mattered because granite (312 M) was the smallest of the four. In Dense-2, `emb-gemma` (308 M) is smaller than granite, so any tie that contains it selects it on parameter count alone, whatever its score. The operator's BV2 acceptance decision 3 says 「繼續 granite」 and "the rule switches the model when another one wins outside the tie group"; the S9 item 5 wording ("smallest of the tied group wins") was written for choosing among candidates with no incumbent. Reading both together: with an incumbent, the incumbent stays whenever it is inside the best's tie group. This follows the operator's wording, so it is adopted even though the earlier runners coded it differently (list it for the operator, see below).
- Tie on equal dev EvidenceMRR: by name (this is what `tie_group` does: `max(sorted(...))`); say so.
- Parameter table in the spec; sum counts each distinct model once (the code's `live()` already does).
- Pool = eligible configs only (the spec's 6(i) already says "eligible"; make the pool size N explicit).

Rejected:
- Max-T / Bonferroni / Holm as the selection rule. It is not in the operator's rule, the pool is small after eligibility (item 4 finding: roughly 10 single-model configs plus a few pairs), and base-first already makes a switch require that the base is outside the best's interval. The remaining winner's curse is covered by the S5 holdout guard and the blind Benchmark-4 check, which is the better control than a corrected dev interval. Kept as an information line only (below).
- "Selecting the simplest wastes a +0.04 signal": that is the operator's rule (S9 item 5), and the signal is not lost: it is reported as the best config and as the claude_2 recommendation (finding 13), and Benchmark-4 scores the Dense-2 selection and the base. The operator decides at the combined acceptance.

Spec change: replace item 6(i) with:
"(i) The pool is the set of eligible configs in (b)-(d) (item 5); its size N is written to `Dense2.json`. Best = highest dev EvidenceMRR (equal values: by name). Tied = every pool config whose paired bootstrap 95 % interval of the per-question EvidenceRR difference against the best includes 0 (10 000 resamples, seed 0, dev answerable questions; S9 item 5). If `bm25+granite` (the answer path) is in the tied group, the rule keeps it and nothing switches (BV2 acceptance decision 3: switch only when another config wins outside the tie). Otherwise the simplest of the tied group is selected: fewer lanes (the BM25 lane counts, so the base has 2), then the smaller sum of parameters over its distinct models (each model once), then the smaller summed query time, then name. Parameters (card values, rounded): bge-m3 568 M, qwen3 596 M, harrier 596 M, granite 312 M, emb-gemma 308 M, arctic-l2 568 M, e5-large-i 560 M, qwen3-4b 4.02 B. Reported next to the verdict, not used by it: the interval of the selected config against the base at the Bonferroni level for N configs."
Add to the operator list at acceptance: "the incumbent is preferred inside the tie group (BV2 decision 3); the earlier runners (S9, BV2, B3, B2) selected the smallest model of the tie and then judged it, which gave the same answer only because granite was the smallest."

---

## 4. Eligibility not computable from the text; numbers in the wrong precision (blocking)

Decision: ACCEPT-PARTLY.

Accepted (verified):
- The `need_gb` values for the new models in `embed.py` are first guesses ("need_gb is a first guess, the measured peak is in meta"); existing meta files have `peak_gb: null`.
- `speed_fp32` was measured in fp32 for all four S9 models, but `embed.query_encoder` loads `meta["dtype"]`, which is bfloat16 for bge-m3 and qwen3. The live query time of those two is the bf16 time (S9 item 2 measured bf16 3-4x slower on this CPU). A pair containing them could pass the 2.0 s limit on a number the live path will not reach.
- llama.cpp uses `os.cpu_count()` threads; torch speeds use 8.
- The eligibility result must exist before any score is read, and the spec must say so.

Rejected:
- "free -m shows 3.4 GB available now, below the assumed 4 GB": the cap in item 5 is on a config's measured peak, not on the machine's momentary free memory, and the live memory gate (BV2 acceptance decision 4) refuses at run time by design. No spec change.
- "Almost all pairs are ineligible": a consequence of the 4.0 GB cap, not a fault. All 45 pairs are still scored because the operator wants many candidates side by side; they are marked ineligible with the reason, and the best ineligible config is reported (finding 13).

Spec change: insert before item 1 a new item "0. Dense-2.0, measurements, before any scoring":
"0. For every model in the dtype its live path uses (the `dtype` in `meta.json`: fp32 for the new sentence-transformers models; bf16 for bge-m3 and qwen3, whose stored vectors are bf16, so their query time is measured in bf16; Q4_K_M for qwen3-4b), measure (a) the peak resident memory by the S9 item 2 method (load, then 8 prefix chunks at length quantiles 10-100 % and 20 questions) and (b) the median time to embed one benchmark question, with 8 threads for every backend (llama.cpp `n_threads` = 8), and store both in `meta.json` (`need_gb` = the peak rounded up to 0.1 GB, which is also the live memory-gate value in `embed.py`; `query_median_s`). The eligibility table of item 5 is computed from `meta.json` alone, written to `Dense2.json` (`live`: per config, models, GB, seconds, parameters, `eligible`, reason) before any lane is scored, and not changed afterwards. A model whose measurement cannot be made is ineligible."

---

## 5. Adoption gate has little power; holdout burned

Decision: ACCEPT-PARTLY.

Accepted: a pooled dev + holdout paired interval of every (b)-(d) config against the base, reported and labeled "data already seen by earlier stages, not a blind test". It costs one function call per config (`paired_interval` exists) and prints an aggregate only. With the base-first rule (finding 3) the false-switch concern is mostly removed: S5 is only applied when the base is outside the best's tie group.

Rejected:
- The B3/B2-style effect guard ("no dev question with base evidence rank 6 or better gets worse"). Those guards test a narrow mechanism where unaffected questions must be identical. A different embedding model changes the ranking of many questions both ways, so the guard would reject every model change by construction; the S6 checks (a)-(c) already guard the product-filter contamination, and the fresh holdout is the proper guard.
- "Do not switch `DEFAULT_DENSE` until the fresh holdout exists." S9 decision 10 says the rule's verdict switches without a separate sign-off, and the operator's 2026-10-25 decision puts the only acceptance at the end of the run. Benchmark-4 item 5 already scores the base and the Dense-2 selection once on `holdout_v3` and reports a drop for the operator. A switch is a one-line revert. Explicit limitation recorded for the operator: Rerank is measured on the Dense-2 path, so if the operator reverts Dense-2 after Benchmark-4, Rerank's numbers were taken on the other path. Mitigation, small: if Dense-2 switched, Benchmark-4 item 5 also scores "base + the Rerank selection" (one extra config, aggregates only).

Spec change:
- Item 7, add: "the pooled (dev + holdout) paired interval of every (b)-(d) config against the base, labeled 'seen data, not a blind test'."
- Item 6(ii), append: "Benchmark-4 item 5 scores the base and this selection once on a fresh holdout; a drop there is a finding for the combined acceptance (the switch is a one-line revert)."
- Suggested companion edit to `bench4-spec.md` item 5 (not part of the Dense-2 spec): "if Dense-2 switched the path, also score the base + the Rerank selection."

---

## 6. `bm25+granite` stands for three different numbers

Decision: ACCEPT-PARTLY.

Reason: confirmed. S9 / BV2 / `B2.json` base rows use `S7-adopted` routing (dev 0.7259 / holdout 0.6707); the current answer path uses `B2-adopted` (0.7433 / 0.6982, `B2.json` `b3_on_b2`; `bm25+bge-m3` 0.7663 / 0.7362). The code already uses `B2-adopted` (`run_dense2`: `sw = CONFIGS["B2-adopted"]`), the spec only says so in its header. The repo already has a naming convention for this: `eval/results/gemini_v2.json` uses `bm25(B2-adopted)+granite` next to `bm25(S7-adopted)+granite`. Renaming everything would clash with the operator's wording `bm25+bge-m3` in BV2 decision 3, so the short names stay in prose and the full names go in the result file.

Spec change:
- Item 4, append: "In `Dense2.json` configs are named with their BM25 setting as `gemini_v2.json` does (`bm25(B2-adopted)+granite`); in this spec `bm25+X` means that. The base is `bm25(B2-adopted)+granite`, dev / holdout EvidenceMRR 0.7433 / 0.6982."
- Item 8, add the test: "the base and the `bge-m3` row reproduce `B2.json` `b3_on_b2` (0.7433 / 0.6982 and 0.7663 / 0.7362)."

---

## 7. Three-lane live path conflicts with existing interfaces

Decision: ACCEPT-PARTLY.

Reason: confirmed. `DEFAULT_DENSE = "granite"` is a string; `retrieve(dense=...)`, `_dense(model, ...)` and `b3_lane` take one name; the trace names are built from one name; `_encoder` is `lru_cache(maxsize=1)`, so two encoders in one query would reload every call; `check_memory` for the second encoder sees less free memory. Only a verdict with two dense lanes needs the new interface, and a three-lane config can win only if the base is outside the tie group and a pair fits the 4.0 GB cap (from the first-guess figures only {emb-gemma, qwen3, bge-m3} pairs fit). That is unlikely, so building the interface up front is not worth the time; but the spec must say what happens if it occurs.

Spec change: item 6(ii), append: "Switch interface: a verdict with one dense lane sets `DEFAULT_DENSE` as in S9. A verdict with two dense lanes first needs the multi-lane interface (`DEFAULT_DENSE` as a tuple, `retrieve(dense=...)` accepting it, trace lane names taken from the tuple, an encoder cache with one slot per lane, the memory gate counting memory the process already holds), built and tested in this stage; if it is not finished in this stage, the verdict is recorded as 'recommended, not switched' and the report says that Rerank and Benchmark-4 use the benchmark path (`path_lane`) while the CLI does not."

---

## 8. Stored-score lane rules incomplete

Decision: ACCEPT. The code already does most of it; the spec must say it.

Reason: `Scored.search` already drops `s <= 0`, `load_scores` refuses a chunk set whose `corpus` hash differs, and `embed.run_m3` rounds to 6 decimals. Zero scores of a sparse lane would otherwise fill the RRF depth with chunks ordered by `chunk_id` (the reviewer's point is right and matters). `Scored` inherits `last_route` from the same router code but does not set `last_ranks`; `Fused` sets `last_ranks` itself, so no problem there.

Spec change: item 2, append: "Stored-score lane rules: scores are rounded to 6 decimals; a chunk with score <= 0 is not returned (as BM25: no evidence), so zero scores never fill the depth; scores are keyed by question hash and chunk document hash; `meta.json` holds `corpus` (hash of the visible prefix texts) and loading refuses a different chunk set; the lane reports `last_route` like `Dense`, so `Fused` still checks routes; `scores.jsonl` lives in gitignored `index/` and holds hashes and numbers only (holdout question text never lands in `index/`, S8 item 3)."
Item 8 tests, add: zero-score rule, stale `scores.jsonl` refused.

---

## 9. Equal-weight RRF over three lanes changes weights

Decision: ACCEPT, as a small report-only control.

Reason: true. In `bm25+X+Y` the dense side has weight 2/3 against 1/2 in the base, and `bm25+granite+m3-sparse` gives the lexical side 2/3. A gain could come from re-weighting rather than from a new lane. `Fused(*lanes)` accepts the same lane twice, so the controls cost two scored configs and no code. Operator value: it answers "is the third lane worth anything" in one line.

Spec change: item 4, add "(e) controls, report-only and never eligible: `bm25+granite+granite` (dense weight 2/3) and `bm25+bm25+granite` (lexical weight 2/3); item 7 reports the difference between each control and the base, so a gain of a three-lane config can be compared with pure re-weighting."

---

## 10. EmbeddingGemma gated model / mirror; verification step cannot fail

Decision: ACCEPT-PARTLY.

Reason: the HF cache holds only a 44 KB `README.md` for `google/embeddinggemma-300m` and the full tree for `unsloth/embeddinggemma-300m`, so the official file list is not retrievable without an account and "where the Hub exposes it" has no outcome when it does not. The mirror is a third party; its weights can only be compared when the official hashes are visible. The licence question (Gemma terms, accepted by whom) is for the operator. The extra cross-check of the mirror's `modules.json` / prompts against the official config is only possible where that file is visible; folded into the same sentence rather than made a separate requirement.

Spec change: item 1, `emb-gemma` bullet, replace the sha256 sentence with: "weights are compared by sha256 with the official file list where the Hub exposes it; if it does not, the result records `weights: unverified` and the operator decides at acceptance whether the mirror may be used for anything beyond the comparison. Gemma terms of use apply; the licence question is on the operator list."

---

## 11. Qwen3-Embedding-4B through llama.cpp

Decision: ACCEPT-PARTLY.

Verified: `llama_cpp` does not import in `.venv`; `requirements-embed.txt` does not list `llama-cpp-python`; the 4B GGUF blob in the HF cache is a dangling symlink (download not finished); the 0.6B GGUF snapshot folder is empty, so the reviewer's cosine-vs-0.6B check would need another download. `embed.llama_embed` already appends `token_eos()` and `llama_model` sets `LLAMA_POOLING_TYPE_LAST` with `n_ctx = n_batch = n_ubatch = 4096`; the spec never says so.

Accepted: put EOS, pooling and context settings in the spec; pin the package and build flags; state that qwen3-4b is expected to be eligible only alone with BM25 (need about 3.5 GB) and is ineligible in any pair; add a time-box so a failed build cannot eat the deadline.

Rejected: the 0.6B-GGUF cosine check as a requirement (extra download, extra code, for a pipeline-plausibility goal). Replace with a check that costs nothing: the lane `qwen3-4b:prefix` alone must not score more than 0.05 dev EvidenceMRR below `qwen3:prefix` alone (a 4B model that is clearly worse than its 0.6B sibling means a pooling / EOS error); if it does, the lane is flagged "pipeline suspect" in the report and is not selectable. The 0.05 figure is a plausibility margin, not tuned.

Spec change: item 1, `qwen3-4b` bullet, append: "Token ids are the model's tokenizer output without special-token insertion plus the end-of-text token as the last token (last-token pooling needs it), pooling type last, `n_ctx = n_batch = n_ubatch = 4096`, 8 threads; `llama-cpp-python` is pinned in `requirements-embed.txt` with the build flags recorded. Plausibility check: `qwen3-4b:prefix` alone more than 0.05 dev EvidenceMRR below `qwen3:prefix` alone marks the lane 'pipeline suspect' (reported, not selectable). Expected: eligible only alone with BM25, ineligible in any pair."
Item 1, end of the memory paragraph, append: "A model that cannot be downloaded, installed, built or loaded in one retry at the pinned versions is skipped and reported; there is no debugging beyond that (deadline)."

---

## 12. e5-large at 512 tokens: heavy truncation

Decision: ACCEPT-PARTLY.

Reason: `e5-small` (same 512 limit) truncates 72 of 311 chunks (text) and 81 (prefix), so about a quarter of the corpus loses its tail. A low `e5-large-i` score may measure the limit, not the model. Report-only is enough; the window variant is a new representation and out of scope (the spec already says "truncated and counted, not split").

Spec change: item 1 (truncation counts), append: "`meta.json` also lists the keys (hashes) of the truncated prefix texts. Item 7 reports, per lane, how many dev answerable questions have an evidence chunk that is truncated for that lane, and the lane's dev EvidenceMRR on those and on the rest; a loss on the truncated ones is not evidence against the model. Splitting chunks into windows is out of scope."

---

## 13. Missing acceptance material (side-by-side comparison)

Decision: ACCEPT-PARTLY.

Accepted (this is what operator decision 5 of 2026-10-25 asks for):
1. One comparison table in `Dense2.json` (key `table`): all configs, columns dev / holdout EvidenceMRR, MRR, EvidenceHit@1 / @6, Contamination@6, paired interval vs base (dev, pooled), lanes, distinct models, parameters, peak GB, query seconds, eligibility with reason, licence, truncated counts.
2. The best ineligible config reported separately, with its interval against the best eligible one (stage 15 needs a GPU server anyway; the likely production candidate may be something this machine cannot run).
3. Per-category dev EvidenceMRR for every eligible config (not only base, best, selected).
4. The Gemini reference as a record-only row, copied from `gemini_v2.json` (`bm25(B2-adopted)+gemini`, `gemini:prefix`); nothing is recomputed or sent; never eligible.
5. Rule verdict and a separate "claude_2 recommendation" (best config overall, pooled interval) so the operator sees where the rule and the data disagree.

Rejected: a separate `Dense2.md`. The combined acceptance report is written once at the end of the run from the four `*.json` files; a second rendered file now would be thrown away. No holdout rows beyond aggregates, as in every result file.

Spec change: replace item 7 with the current list plus: "table of all configs as above; best ineligible config; per-category dev EvidenceMRR of every eligible config; Gemini row from `gemini_v2.json`; verdict (rule) and recommendation (claude_2) as two separate fields; the per-lane truncation split (item 1); the pooled interval (item 6)."

---

## 14. bge-m3 sparse / multi-vector fidelity asserted, not tested

Decision: ACCEPT.

Reason: the spec names no dropped token ids and no masking, and item 8 tests only toy vectors. `embed.run_m3` already has the integration check (first-token vector against the stored dense vector, min cosine 0.99, stops otherwise) and drops {cls, eos, pad, unk}; the spec must carry it so the reviewer can check code against spec.

Spec change: done under finding 2 (item 1 m3 paragraph). Item 8, add: "the fidelity check runs on 8 chunks and its minimum cosine is stored in `meta.json` (`dense_check_min_cos`)."

---

## 15. Undefined terms (minor)

Decision: ACCEPT.

Spec change (items 4 and 6): "the BM25 lane counts as a lane (the base has 2); pairs of two m3 outputs count as one model; `PRE_S6` (retrieve.py) is the config S6 check (a) is referenced to; equal dev EvidenceMRR is ordered by name."

---

## 16. Run time (minor)

Decision: ACCEPT (one sentence and one test).

Spec change: item 3, append: "Each lane's ranked list per question is computed once and reused by every config (`Cached`); this must not change any result (test: results with and without the cache are equal on a toy set)."

---

## 17. Missing tests (minor)

Decision: ACCEPT, those not already added above.

Spec change: item 8, add: ineligible config is never selected even when it scores best; base inside the tied group gives no switch; equal dev scores order by name; config (d) is ineligible on a toy eligibility table; a score <= 0 chunk is not returned; a stale `scores.jsonl` is refused; the cache gives the same results as no cache. (The base / `bge-m3` reproduction test is under finding 6, the fidelity check under finding 14. The reviewer's 0.6B-GGUF cosine test is not adopted, finding 11.)

---

## 18. Wording (minor)

Decision: ACCEPT.

Spec change:
- Item 1 first line: "one at a time" stays (one model per process); the bf16 fallback is recorded by `embed.py` in `meta.json` (`dtype`).
- Title gloss: add "(some new lanes are sparse or multi-vector scores, not stdlib dense vectors)".

---

## Ordered list of spec edits

1. Item 0 (new): Dense-2.0 live-dtype measurements and the frozen eligibility table written before scoring (finding 4).
2. Item 1: `emb-gemma` unverified-weights fallback (10); `qwen3-4b` EOS / pooling / context / pin / plausibility check / expected ineligible in pairs (11); m3 paragraph with dropped ids, masking, fidelity check, precisions (2, 14); truncated-key list and the e5-large report (12); one-retry skip rule for models that cannot be installed or loaded (11); `meta.json` records bf16 fallback (18).
3. Item 2: m3 lanes are score-only (2); stored-score lane rules: 6 decimals, drop <= 0, doc-hash keys, `corpus` hash, route, gitignored (8).
4. Item 3: lane lists computed once and reused (16).
5. Item 4: naming with BM25 setting and base numbers (6); controls `bm25+granite+granite`, `bm25+bm25+granite` (9).
6. Item 5: (iii) replaced, m3 configs ineligible (2); reference to item 0 as the source of the numbers (4).
7. Item 6: (i) replaced by base-first tie rule, pool N, parameter table, name tie, Bonferroni info line (3, 15); (ii) append switch-interface rule (7) and Benchmark-4 pointer (5); (iii) replaced (1).
8. Item 7: side-by-side table, best ineligible, per-category for all eligible, Gemini row, verdict vs recommendation, pooled interval, truncation split (5, 12, 13).
9. Item 8: tests added (6, 8, 14, 16, 17).
10. Out of scope: add the live path of the m3 lanes (2).
11. Operator list for the combined acceptance (new paragraph): incumbent preferred inside the tie group (3); Gemma mirror / licence and `weights: unverified` if so (10); Rerank was measured on the Dense-2 path (5).
12. Outside the spec: one line in `rag/CLAUDE.md` pointing at the 2026-10-25 combined-acceptance decision (1); optional companion edit to `bench4-spec.md` item 5 (5).

Code consequences for the implementer (not spec text): `simplest` / the selection must test "base in tied group" first; `measure_speed` must run in the live dtype and write the peak; `live()` must read the m3 exclusion; `Fused` controls with a duplicated lane.
