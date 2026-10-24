Triage: Sonnet 5.5 (high), 2026-10-25, of reviews/2026-10-25-Gate-spec.md.

Spec: scratchpad `gate-spec.md` (items cited as "item N"). Checked against `CLAUDE.md`, `docs/PROJECT_CONTEXT.md` (Evidence Gate), `docs/MILESTONES.md` (Planned order 14 and the 2026-10-25 decision 1-5), `docs/RETRIEVAL_ROADMAP.md` (row 8, cautions 5 and 7), the Rerank and Benchmark-4 triages (raw logits stored; v3 = ambiguous 30, unsupported 45, no escalation; target = point estimate >= 90 % with k/n and Wilson; thresholds committed before the first v3 score; aggregates only; no retuning on v3), `bench4-spec.md` item 5, and the code (`retrieve.py`: `Analyzer.route`, `bare_product`, `BM25.search`, `Fused.search`, `path_lane`, `retrieve()`, `corpus_hash`, `paired_interval`; `eval/benchmark.py`: `score_question`, `evidence_rank`; `cli.py`; `pipeline.py` `stale_report`). Data read: `eval/benchmark_v2_dev.jsonl` only. No `holdout_*.jsonl`, no sealed directory. No wilson function exists in the repo (grep).

Constraints used: hand-in deadline in about two days; operator wording beats statistics (roadmap row 8: 「各 >= 90 %」, decision 5: options side by side); Gate must not change hits; no LLM; no external data; ESCALATE deferred (decision 3).

## Numbers I re-ran (dev v2, base path `bm25(B2-adopted)+granite`, k = 6; 244 PASS, 16 CLARIFY, 18 ABSTAIN, 22 ESCALATE)

Scripts are in the scratchpad (`gt_collect.py`, `gt_an.py`, `gt_norm.py`, `gt_cv.py`); they are not repo files.

- Reviewer's headline numbers reproduce. The spec's own objective (mean of three rates) fitted exactly as items 3 gives C: PASS 0.836 / CLARIFY 0.500 / ABSTAIN 0.611 (B 0.770 / 0.5 / 0.444); with the bare-number detector C is 0.852 / 0.5 / 0.611. All below the 0.90 floor of item 6.
- AUC (low score => group, versus PASS): s1 CLARIFY 0.694 / ABSTAIN 0.661; margin 0.686 / 0.492; BM25 lane top-1 0.523 / 0.730. Distinct s1 values: 34 over 300 questions.
- Names a product: `route.products` empty for 153 of 244 PASS questions. Under rule B/C (no product named, >= 2 distinct non-None `product_id` in the top 6) PASS questions wrongly sent to CLARIFY: 9 with `route.products` alone, 3 with `route.products` OR `bare_product`. CLARIFY recall: 9/16 with the top-hit clause, 11/16 without it, in both cases. Five of the 16 dev CLARIFY questions have 0 or 1 product ids in the top 6 (bv0-036, bv0-037, bv2-119, bv2-121, bv2-125), so 11/16 = 0.6875 is the ceiling of any rule built on product ids.
- Constrained fit (maximise (CLARIFY recall + ABSTAIN recall) / 2 subject to PASS >= floor; grid = [0] + midpoints; names = route OR bare; no top-hit clause), dev fitted: B floor 0.95 -> 0.959 / 0.688 / 0.111; floor 0.90 -> 0.943 / 0.688 / 0.167. C floor 0.95 -> 0.955 / 0.625 / 0.389 (t = 10.75); floor 0.90 -> 0.939 / 0.625 / 0.500 (t = 11.49); floor 0.85 -> 0.852 / 0.625 / 0.611 (t = 14.03). So a feasible, useful candidate exists once the floor is inside the search.
- 5-fold CV x 20 repeats, same constrained fit at floor 0.90, mean on held-out folds: B 0.937 / 0.653 / 0.111; C 0.936 / 0.627 / 0.420.
- Stratified bootstrap (10 000, seed 0, resampling within CLARIFY and ABSTAIN) of the constrained objective at floor 0.90, thresholds fixed from the full-dev fit: B 0.43 (0.28-0.57), C 0.56 (0.39-0.72), C - B (0.017, 0.250). C beats B on dev on the metric that matches the objective, so the tie rule would not even be reached.
- The review's proposed normalisation (top-1 BM25 divided by the sum of idf of the query terms) does not work: AUC vs ABSTAIN 0.338 (without the `#product` token 0.319); ABSTAIN recall at PASS >= 0.90 is 0.056. The raw lane score has AUC 0.730 and recall 0.50.
- Wilson 95 % for the v3 sizes (30 ambiguous, 45 unsupported): 30/30 (0.886, 1.0); 29/30 (0.833, 0.994); 27/30 (0.744, 0.965); 45/45 (0.921, 1.0); 41/45 (0.793, 0.965); 18/30 (0.423, 0.754); 23/45 (0.370, 0.650).
- Unregistered families: ho2-021 (OMSX, ABSTAIN), ho2-005 (M0X), bv2-146 (OMSX) have 0 product ids in their top 6, so the CLARIFY rule cannot fire on them.

Tally: ACCEPT F1, F6, F13. ACCEPT-PARTLY F2, F3, F4, F5, F7, F8, F9, F10, F11, F12, F14, F15. REJECT none outright; rejected parts are named inside the findings (the "simplest wins A, B, C" tie rule, the idf normalisation, a Wilson lower bound as pass / fail, the "named but not in corpus" class, a prompt banner).

Triage additions (not in the review, in the ordered list): split `Gate_fit.json` (thresholds, committed before v3) from `Gate.json` (final report); `Fused` records each lane's top-1 raw score instead of a second BM25 search; the BM25 lane's own top-1 is the lexical signal; the "dev labels may be wrong" point is only a note, no dev label is edited.

---

## F1. Objective guarantees non-adoption (blocking)

Decision: ACCEPT.

Evidence: item 3 gives one CLARIFY question the weight 244/16 = 15.25 PASS questions and one ABSTAIN question 13.6. Reproduced: the spec-fitted PASS rates are 0.77 (B), 0.836 (C), below the 0.90 of item 6. The floor is checked only after selection, so item 6 and item 3 cannot both hold. The constrained fit above shows a feasible point exists for B and C.

Spec change: replace item 3's objective with: "Objective: maximise (CLARIFY recall + ABSTAIN recall) / 2 on dev subject to answerable -> PASS >= floor, the floor applied inside the grid search; 'off' (a threshold that never fires) is on every grid. Each candidate is fitted at three floors, 0.95, 0.90, 0.85; the 0.90 fit is the one used for selection and adoption, the other two are shown so the operator can move along the trade-off at acceptance (the floor values are claude_2's, not the operator's). Ties: higher answerable -> PASS rate, then the lower threshold; for (A) the pair is fitted jointly and ties break on t_a, then t_m." Add to the operator list: a wrong CLARIFY costs the customer one extra question and a wrong PASS on an ambiguous question is a silent wrong-product answer; this asymmetry is the reason for a floor instead of equal group weights, and it is claude_2's assumption.

Not accepted from the review: nothing in this finding; the proposed objective is adopted as written.

Code consequence: `fit(cand, rows, floor)` replaces any mean-of-three code; `grid(values)` returns `[0.0] + midpoints`. Tests: grid contains the off value; a toy case where the mean-of-three optimum violates the floor and the constrained optimum does not; the tie rule on toy numbers.

---

## F2. Selection metric differs from the objective; tie rule picks the weakest signal (blocking)

Decision: ACCEPT-PARTLY.

Accepted: one metric for objective and test (the F1 metric); group-stratified resampling; always-PASS ("no gate") as a row; pooled accuracy never shown as a success measure (always-PASS has pooled accuracy 0.878 and beats every candidate on it, so showing it would mislead).

Rejected: keeping a tie group with "simplest wins (A), then (B), then (C)". The candidates cost the same at run time (all read values `retrieve()` has already computed), so simplicity is not a cost argument; and the order would pick the control with the least information. With the constrained metric on dev the interval for C - B is (0.017, 0.250) (C wins), so the tie rule would rarely apply; when it does, a point estimate with a higher PASS rate is the neutral choice. The base-first idea of Dense-2 has its analogue here in the gain test of F13: the base is "no gate", and a candidate must beat it.

Spec change: replace item 4 with: "Selection: among the candidates that pass the adoption conditions (item 6), the highest dev objective at floor 0.90 (a candidate is any of A, B, C and, if its inputs exist, D); equal: higher answerable -> PASS rate, then the order C, D, B, A. The selection is frozen from dev before any holdout is scored. The report also shows, per other candidate, the stratified bootstrap 95 % interval (10 000 resamples, seed 0) of its objective minus the selected one's, for information. Always-PASS is a row in every table; pooled accuracy is not reported."

Code consequence: `stratified_interval(a_rows, b_rows, n=10000, seed=0)` next to `paired_interval` (resample CLARIFY and ABSTAIN rows separately; PASS rows enter only the floor). Test: interval on a toy where one candidate dominates.

---

## F3. Candidate A: RRF `s1` and margin are lane-agreement bits (blocking in the review)

Decision: ACCEPT-PARTLY.

Evidence: `Fused.search` returns `1/(60+r1) + 1/(60+r2)` for the top chunk; 34 distinct s1 values in 300 questions. Dev medians of s1: 0.0325 PASS, 0.0321 CLARIFY, 0.0323 ABSTAIN. Margin AUC against ABSTAIN is 0.492 (no signal). The review is right on the mechanism.

Why not drop A: roadmap row 8 names "top score, margin" as Gate inputs, and the operator asked for an honest measurement with options side by side. A is the row-8 candidate in its literal form; leaving it out would hide that it does not work on an RRF path. Cost of keeping it is a few lines.

Spec change: item 1 add: "On an RRF path `s1` and `margin` are functions of the lane ranks only (a lane-agreement signal, not a content signal). (A) is therefore kept as the named control that implements roadmap row 8 literally; it is expected to add little and is reported as such. If Rerank adopts a cross-encoder path, the same (A) is fitted on the cross-encoder score and is then a real score." Item 2 (A): ABSTAIN if s1 < t_a; CLARIFY if margin < t_m (strict); else PASS.

Code consequence: none beyond the candidate itself. The evidence-bearing signals are C (native BM25 lane score, F5) and D (F7).

---

## F4. "Names no product" is undefined; the router misses bare numbers (blocking)

Decision: ACCEPT-PARTLY.

Evidence: reproduced 9 false CLARIFY with `route.products` alone and 3 with `route.products` OR `bare_product`. `bare_product` needs the `bare_model` switch: `Analyzer(CONFIGS["B2-adopted"] + ("bare_model",))` builds it; B2 measured `bare_model` and did not adopt it (`retrieve.py:50`, `adopt = "bare_model" not in name`), so Gate must use it as a detector only and must not turn the switch on in the retrieval path (that would change hits).

Accepted: define `names_product` once: `route.products` non-empty OR `Analyzer(...).bare_product(query)` not None, using a Gate-only analyzer (cached through `_analyzer`). Protocol names (CANopen, MIT, CiA 402) are not products; registry aliases and models are. Report the router's miss count (questions where `entities.products` is non-empty and `names_product` is false), dev only.

Rejected: a "named but not in corpus" class that decides ABSTAIN. The review feared "OMSX 驅動器一顆大概多少錢" would get CLARIFY. On dev, ho2-021, ho2-005 and bv2-146 have no product id in their top 6 (protocol documents only), and the CLARIFY rule needs >= 2 distinct product ids, so it cannot fire; the question is left to the ABSTAIN score. Building a registry of unregistered families is new scope (and new dev-fitting). State it as a known miss instead.

Also not done: widening `bare_product` to catch the 3 remaining false CLARIFY (bv1-024, bv2-016, bv2-019, all "78 的" / "這顆 78 的"). The pattern is frozen from B2; changing it on dev findings is re-tuning and v3 will show whether it generalises. They are reported as the measured cost.

Spec change: item 2 add: "`names_product` = `route.products` non-empty or the `bare_model` detector `Analyzer.bare_product` fires. The detector is used for this test only; the retrieval switches are not changed. CANopen / MIT / CiA 402 do not count as a product; unregistered families (OMSX, DEV, M0X, BVP) count as 'no product named' and are a documented miss: they can get CLARIFY only if >= 2 product ids appear in the top 6, otherwise the ABSTAIN score decides." Add to the operator list: Gate uses a detector B2 did not adopt for retrieval.

Code consequence: `names_product(query, route)` in `retrieve.py`; tests: bare number ("57 那顆") names a product, a protocol name does not, an unregistered family does not, an alias does. Gate.json: `router_miss` count on dev and holdout_v2 (count only).

---

## F5. Candidate C: absolute BM25 score versus roadmap caution 5; no staleness guard (blocking)

Decision: ACCEPT-PARTLY.

Evidence: caution 5 says gate thresholds must not be hard-coded on absolute scores and must be re-derived at every `update` with the held-out re-run. C uses an absolute lane score, and it is the only candidate with ABSTAIN power (recall 0.50 at PASS 0.94; CV 0.42). A staleness guard is cheap: `retrieve.corpus_hash(chunks)` already exists for the stored-score lanes.

Accepted: `Gate_fit.json` stores `corpus` (`corpus_hash`), the path signature (F7) and the benchmark file hashes; `retrieve()` returns decision `UNAVAILABLE` with reason `STALE_CORPUS` when the corpus hash differs, so a re-ingest cannot silently reuse old thresholds. Define the signal once: "the BM25 lane's own top-1 score for the question (not the BM25 score of the fused top hit); dev AUC is 0.730 either way". Test: a changed corpus hash gives UNAVAILABLE.

Rejected: the review's remedy of keeping C only with a normalised score (top-1 / sum of idf of query terms). I tried it: AUC 0.338 against ABSTAIN, recall 0.056 at PASS >= 0.90, no signal. The other relative signal in the roadmap's wording, margin, has AUC 0.49. Also rejected: a change to `pipeline.py update`; the existing guard is at load time, the Result states "after any corpus update run `python3 retrieve.py --gate`; until then Gate says UNAVAILABLE", and that is enough for the deadline.

Spec change: item 2 (C): "ABSTAIN if the BM25 lane's top-1 score < t_a". Item 6: "thresholds are derived from stored dev scores, stamped with the corpus hash, and never hard-coded; roadmap caution 5 is met in the sense 're-derive at every update', not in the sense 'relative score': the only dev signal with ABSTAIN power is an absolute score." Put on the operator list as a conflict with the text of caution 5. The roadmap's "re-run the held-out at every update" cannot be done on `holdout_v3` once it is spent (item 5 of the Benchmark-4 spec); the next re-derivation needs a rotated holdout (MILESTONES 16), one line for the operator.

Code consequence: `Fused.search` records `self.last_top = [first score of each lane's list]` (one line; hits unchanged) so Gate does not run a second BM25 search; `retrieve()` reads `lane.last_top[0]`. Test: `last_top[0]` equals `bm25.search(q, 1)[0][0]` and hits are identical with and without it.

---

## F6. Candidate B's CLARIFY clause (top hit is a product document)

Decision: ACCEPT.

Evidence: dropping the clause raises dev CLARIFY recall from 9/16 to 11/16 with the PASS false-CLARIFY count unchanged at 3 (reproduced). 7 of the dev CLARIFY questions have a protocol document at rank 1. Five of the 16 cannot be reached by any product-id rule (ceiling 11/16).

Spec change: item 2 (B): "CLARIFY if the question names no product (F4) and at least two distinct non-None `product_id` values appear among the top 6 hits". Delete the `doc_type` clause. State "B's ceiling on dev is 11/16 because 5 ambiguous questions have no product document in the top 6". `None` is not a product id.

Code consequence: none beyond the rule. Tests: two-product toy; one-product toy; protocol-only toy (no CLARIFY).

Not done: reporting the "names two products" branch separately; dev has 2 such questions, which carries no information. The toy tests cover the branch.

---

## F7. Rerank interplay: scale, an unused signal, path identity

Decision: ACCEPT-PARTLY.

Accepted:
- Path identity. `Gate_fit.json` records the path signature: switches, dense lane list, b3, rerank config (and N), Dense-2 model names. `retrieve()` compares it with the live path and returns `UNAVAILABLE` with reason `OTHER_PATH` when they differ (this also covers "Dense-2 recommended, not switched", and `retrieve(dense=None)` or `b3 != DEFAULT_B3`, which change the score scale; F15). Gate is fitted after Rerank and Dense-2 are decided, on the path `retrieve()` runs at that moment.
- Candidate D, as the Rerank triage already allowed (F6 there): ABSTAIN on the cross-encoder `ce_score` (raw logit) of the highest-scored candidate in the stored Rerank pool, computed offline even if Rerank does not reorder; CLARIFY rule as in B. Hits are never reordered by Gate.
- Parity test: the offline decision for a sample of dev questions equals the decision `retrieve()` returns (stored vectors versus live encoder); skipped with a message when the encoder is not available.

Limits, written into the spec instead of hidden: D exists only for the (model, N) sets Rerank scored. Rerank scores holdout only for the base and the tied group, and `holdout_v3` once for the Rerank selection (Rerank triage F7, bench4 item 5). If Rerank selects "no rerank", D has no `holdout_v3` scores and is reported as "dev and holdout_v2 only, not confirmed, not adoptable". D enters `retrieve()` only if the model is live-eligible and the live Rerank path computes `ce_score`; otherwise D stays offline and is an option for the GPU server. No extra scoring pass is added for D (deadline, CPU).

Spec change: item 2 add (D) and the sentence above; item 1: "Gate is fitted on the path in force when Gate runs; `Gate_fit.json` records it; a different live path gives `UNAVAILABLE`".

Code consequence: `path_signature()` in `retrieve.py` (a dict of the constants); D's fit reads `Rerank.json` / the stored scores through the same accessor Rerank uses and is skipped with "not run: no stored ce_score" when absent.

---

## F8. Targets unreachable with n around 20 per group; report text

Decision: ACCEPT-PARTLY.

Accepted: record the expectation before any holdout score. Dev CV recall is about 0.63-0.65 for CLARIFY and 0.11-0.42 for ABSTAIN at PASS 0.94, and the CLARIFY ceiling on dev is 0.6875, so a miss of the 90 % target is expected. Add the ESCALATE half of row 8 as an open exit criterion in one line. Use the real v3 sizes (30, 45), not 20: Wilson for 30/30 is (0.886, 1.0), for 27/30 (0.744, 0.965), for 45/45 (0.921, 1.0), for 41/45 (0.793, 0.965); "90 % is proven only with zero misses".

Rejected: replacing the pass / fail criterion with a Wilson lower bound. The operator's wording is 「各 >= 90 %」, a threshold on the rate, and the Benchmark-4 triage already fixed it as "point estimate >= 90 %, interval as information". Same rule here.

Spec change: item 5 add: "Expected result, recorded before any holdout is scored: the 90 % targets for ambiguous -> CLARIFY and unsupported -> ABSTAIN are not expected to be met at PASS >= 0.90 (dev CV: CLARIFY about 0.63, ABSTAIN about 0.1-0.4). They are reported as measured, each as k / n with the Wilson 95 % interval. The ESCALATE half of row 8 (errata -> ESCALATE >= 90 %) is open, deferred by decision 3."

Code consequence: `wilson(k, n, z=1.96)` in `retrieve.py` (new, ~5 lines; no existing function). Test: known values (27/30, 30/30, 0/n).

---

## F9. Grid, off option, tie rule, margin edge cases

Decision: ACCEPT-PARTLY.

Accepted: the grid contains an 'off' value (done in F1); A's two thresholds are fitted jointly with the tie order t_a then t_m (F1); `score_margin` with fewer than two hits: define `s2 = 0` when there is one hit, and zero hits give decision ABSTAIN with reason `NO_HITS`. Add a toy test for each.

Rejected: the claim that margins of exactly 0 are "noise". Two chunks with equal RRF score are, for two lanes, the symmetric case (rank 1 in one lane, rank 2 in the other and the reverse), which is exactly lane disagreement on the top hit and is deterministic (ties sort by `chunk_id`). The rule stays `margin < t_m` (strict); the effect is on the control A only.

Spec change: items 2 and 3 as above.

---

## F10. Overfitting to 16 / 18 dev questions; double use of dev

Decision: ACCEPT-PARTLY.

Accepted: report the dev numbers as k / n next to the 5-fold x 20 CV (seed 0) of the same constrained fit; label the dev numbers "fitted (optimistic)". The CV numbers above (B 0.937 / 0.653 / 0.111; C 0.936 / 0.627 / 0.420) are deterministic and cheap.

Not accepted: any dev-set change or a second dev; Benchmark-4 is the independent check. CV shows the fitting is stable, not that the signal transfers to agent-written v3 questions; the spec says so.

Spec change: item 7: "per candidate: fitted dev rates with k / n, the 5-fold x 20 CV mean (seed 0), thresholds at the three floors".

Code consequence: `cv(cand, rows, floor, folds=5, reps=20, seed=0)`; the folds are stratified by group. Test: deterministic output for a fixed seed on toy rows.

---

## F11. Escalation and errata: Gate says PASS on questions that need a human

Decision: ACCEPT-PARTLY.

Evidence: on the 22 dev ESCALATE questions rule B (route OR bare, no top-hit clause) gives PASS for all 22 at t_a = 0; with a BM25 threshold some become ABSTAIN. Decision 3 (2026-10-25) defers ESCALATE until the errata registry is confirmed; roadmap caution 7 ("before the registry exists, known_errata are always ESCALATE") cannot be implemented without that registry, because the only way to know a question touches an erratum is the registry. So I read decision 3 as the later and explicit instruction; the text of caution 7 stays as a recorded difference for the operator.

Accepted: `result["gate"]["escalate_checked"] = False` so a consumer does not read PASS as "checked for errata and escalation"; Gate.json reports the decisions on the 22 dev and the `holdout_v2` escalation / errata questions as counts ("unsafe PASS" count); the roadmap caution 7 difference goes on the operator list.

Rejected: any ESCALATE logic, or editing the roadmap.

Spec change: item 7 "escalation / errata decisions as counts (unsafe-PASS count)"; item 6 `result["gate"]` adds `escalate_checked: false`. Out of scope list stays.

Code consequence: one field; counts in the report. Test: field present and false.

---

## F12. Holdout use and what the operator can check

Decision: ACCEPT-PARTLY.

Accepted: the selection is frozen from dev (F2); the two non-selected candidates on `holdout_v3` are marked "informational". If the operator later prefers another candidate after seeing v3, the report says that v3 is then a selection set for that choice and its numbers are optimistic. This keeps the operator's side-by-side comparison (decision 5) and says what it costs.

Rejected: counting how many of the 40 gate-category questions fall in the operator sample. That belongs to Benchmark-4 (its triage adds one audit agent for the two Gate categories). Also not done: editing dev labels (bv2-119 / bv2-121 are protocol-bit questions with no product named; the label is arguable). BV2 is closed; the two ids are written as a note for the operator, with the CLARIFY ceiling 11/16 "if the labels stand".

Spec change: item 5: "The selected candidate is the one frozen from dev (item 4); the others are informational. A switch of candidate after seeing `holdout_v3` makes it a selection set for that candidate." Operator list: bv2-119 / bv2-121 label note.

---

## F13. Adoption rule too weak (adopts a gate with no gain)

Decision: ACCEPT.

Spec change: item 6 replace the adoption condition: "Adopt the selected candidate into `retrieve()` only if (a) answerable -> PASS >= 0.90 on dev and on `holdout_v2`, and (b) the 95 % stratified bootstrap lower bound of its dev objective exceeds 0 (it beats always-PASS). Otherwise Gate is reported, not adopted, and `result['gate']` is absent." Condition (a) on `holdout_v2` is a safety check on seen data, not a fit. The check on A's floor-fit (CLARIFY 0.125, ABSTAIN 0.111) is the case this rule exists for.

Code consequence: the same `stratified_interval` against a constant zero row; an `adopt` block in `Gate_fit.json` with the two conditions and their values. Test: a candidate with PASS 0.95 and recall 0 is not adopted.

---

## F14. What the operator needs at acceptance

Decision: ACCEPT-PARTLY.

Accepted (all deterministic, from stored scores): rows per candidate and per floor (0.95 / 0.90 / 0.85), an always-PASS row, a "CLARIFY rule alone" row (B with ABSTAIN off; dev PASS 0.988, CLARIFY 0.6875, ABSTAIN 0), dev confusion tables side by side, per-category answerable -> PASS loss, the unsafe-PASS count (F11), and the signal AUC table. The acceptance text turns the 0.90 rows into plain-language options from the measured k / n (for example "ask 'which product?' on 11 of 16 ambiguous dev questions at 3 of 244 answerable questions lost; refuse 9 of 18 unsupported at 15 of 244 lost"), written from the numbers, not before them.

Rejected: nothing. Not added: a new decision about which row to adopt; `Gate_fit.json` carries all rows, adoption uses the 0.90 row, the operator can select another floor by a new fit (one flag).

Spec change: item 7 lists these rows; the AUC table is in `Gate_fit.json` (dev only).

---

## F15. Implementation details

Decision: ACCEPT-PARTLY.

Accepted:
- Reason codes, an enum of strings: `OK`, `NO_HITS`, `LOW_SCORE` (A, B, D), `LOW_LEXICAL_EVIDENCE` (C), `MARGIN` (A), `NO_PRODUCT_MULTI_PRODUCT` (B, C, D), `STALE_CORPUS`, `OTHER_PATH`, `NO_FIT`. `result["gate"] = {"decision", "reasons", "thresholds", "candidate", "escalate_checked"}`; `decision` is PASS / CLARIFY / ABSTAIN / UNAVAILABLE.
- The decision always uses the top 6 hits, whatever `k` is: `retrieve()` searches `max(k, 6)` and returns the first `k`. Hits are prefix-identical (the RRF sort is deterministic), so output hits are unchanged. Test: `retrieve(q, k=1)` and `k=6` give the same decision; hits equal the pre-Gate hits.
- Non-default path (`dense=None`, `b3 != DEFAULT_B3`, non-default `switches`, `audience`): `UNAVAILABLE`, reason `OTHER_PATH`.
- `cli.py` prints the decision first. In `--prompt` mode the decision line goes to stderr, so the text the operator pastes into Claude (roadmap row 4 e2e) is unchanged and the operator still sees the decision.

Rejected: a banner inside the prompt text; the prompt is the stage-15 generator contract and adding a decision to it is a generation design choice, not Gate. Also rejected: the worry that confusion counts on `holdout_v3` identify single questions: with no ids, no rows and no per-question decisions (Bench4 aggregates-only rule), a count of decided classes is an aggregate.

Code consequence: `decide()`, `gate_features()`, `gate_for(query, hits6, lane)` in `retrieve.py`; `cli.py` print and stderr line.

---

## Ordered list of spec edits (to `gate-spec.md`)

1. Item 1: Gate is fitted on the path in force when it runs and records it; a different live path or a stale corpus gives UNAVAILABLE (F5, F7, F15). Add: RRF `s1` and margin are lane-agreement signals (F3). Add `names_product` definition with the `bare_model` detector (detector only), the protocol / unregistered-family boundary, and the router-miss count (F4).
2. Item 2: (A) control with strict `margin < t_m`; (B) CLARIFY = no product named AND >= 2 distinct non-None `product_id` in the top 6 (top-hit clause deleted; ceiling 11/16 stated) (F6); (C) ABSTAIN on the BM25 lane's own top-1 score; (D) ABSTAIN on the stored `ce_score` with B's CLARIFY rule, conditional on Rerank's stored scores, with the v3 limit written out (F5, F7); zero hits = ABSTAIN `NO_HITS`, one hit = `s2 = 0` (F9).
3. Item 3: constrained objective with floors 0.95 / 0.90 / 0.85, off value on every grid, A fitted jointly, tie order (F1, F9); CV 5-fold x 20 seed 0 reported (F10); escalation and errata excluded from fitting and reported as counts (unchanged).
4. Item 4: selection = highest dev objective at floor 0.90 among adoptable candidates, frozen before any holdout; stratified bootstrap shown for information; always-PASS row; no pooled accuracy (F2).
5. Item 5: expected-miss statement recorded before any holdout score; thresholds committed (hash quoted in the Result) before the first `holdout_v3` score; real sizes 30 / 45; Wilson function; target = point estimate >= 90 %; the others informational and a later switch makes v3 a selection set; ESCALATE half open (F8, F12).
6. Item 6: adoption = PASS >= 0.90 on dev and `holdout_v2` AND bootstrap lower bound of the dev objective > 0; `result["gate"]` fields, reason enum, `escalate_checked: false`; thresholds read from `Gate_fit.json`, stamped with corpus hash, path signature and benchmark hashes (F5, F7, F11, F13, F15).
7. Item 7: two files. `eval/results/Gate_fit.json` (dev fit: thresholds at three floors, dev rates with k / n, CV, AUC table, confusion tables, per-category loss, `adopt` block, hashes; committed before v3). `eval/results/Gate.json` (adds `holdout_v2` and `holdout_v3` aggregates, counts only, escalation / errata counts, router-miss counts), byte-identical, `python3 retrieve.py --gate`; `--gate` reads `Gate_fit.json` if it exists, so v3 scoring cannot change a threshold (F10, F11, F14).
8. Item 8 tests (list below).
9. Operator list for the combined acceptance (new paragraph): loss asymmetry and the 0.90 floor are claude_2's; roadmap caution 5 (absolute score) and caution 7 (ESCALATE before the registry) differences; the `bare_model` detector used for names although B2 did not adopt it for retrieval; roadmap "re-run held-out at every update" needs a rotated holdout; bv2-119 / bv2-121 label note and the 11/16 ceiling; D offline only unless live-eligible; what generation does on UNAVAILABLE (stage 15).

## Ordered list of code changes

1. `retrieve.py`, `Fused.search`: add `self.last_top` (first score of each lane's list). Hits unchanged; test that the output equals the old output on the dev set.
2. `retrieve.py`: `names_product(query, route)` (Gate-only analyzer through `_analyzer`, `bare_product`), `path_signature()`, `gate_features()`, pure `decide(candidate, features, thresholds)`, reason constants.
3. `retrieve.py`: `grid()`, `fit()` (constrained, off value, ties), `cv()`, `stratified_interval()`, `wilson()`; AUC helper for the table.
4. `retrieve.py`: `run_gate()` and `--gate`: collect dev / `holdout_v2` / `holdout_v3` features from the path lane (stored vectors / scores), fit on dev only, write `Gate_fit.json`; then holdouts, write `Gate.json` (sealed with `seal`, counts only). D only if Rerank's stored scores are present; "not run" otherwise.
5. `retrieve.py`, `retrieve()`: search `max(k, 6)`, cut to `k`; add `result["gate"]` when `Gate_fit.json` exists and its `adopt` block is true; UNAVAILABLE on corpus / path mismatch; trace carries the features.
6. `cli.py`: print the decision first (stderr in `--prompt` mode).
7. `test_rag.py` (Item 8 list): each candidate's decision at, below and above each threshold on toy inputs; grid has the off value; constrained fit beats mean-of-three on a toy where they differ; tie rule for A and for B / C; escalation and errata excluded from fitting; hits identical with and without Gate and for `k` = 1 and 6; `last_top[0]` equals a direct BM25 search; `names_product` (bare number, protocol name, unregistered family, alias); B two-product / one-product / protocol-only toys; no hits and one hit; stale corpus hash and other path give UNAVAILABLE; `escalate_checked` false; `Gate_fit.json` committed values are not changed by writing `Gate.json`; `wilson` known values; `stratified_interval` and `cv` deterministic; `Gate.json` byte-identical on a second run; no holdout row ids or per-question decisions in `Gate.json`; offline-versus-live parity on a small dev sample (skipped without the encoder).
8. Order of work: 1-3 and the toy tests first (no models needed); then `--gate` on dev and `holdout_v2` (seconds, stored scores); commit `Gate_fit.json`; quote the commit hash; then `holdout_v3` after Benchmark-4 exists; then the `rag-reviewer` milestone review.
