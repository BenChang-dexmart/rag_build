# GPU-1 / Benchmark-5 spec triage (Sonnet 5.5), 2026-10-26, verbatim

Revision under review: `902e546` against the findings in `reviews/2026-10-26-GPU1-spec.md`.

## Triage of the GPU-1 / Benchmark-5 spec revision (902e546 vs the 21 findings)

Read: the 21 findings, the diff, the revised sections, Dense-2, Rerank, Benchmark-4 and Gate, the 目標收斂 block, and code (`benchmark.KS`, `score_question`, `Cached`, `paired_interval`, embed/meta files). I did not open holdout_v3 or the sealed dir.

### 1. Findings table

| # | Orig. sev | Status | Reason (revised text) |
|---|---|---|---|
| 1 | blocking | Resolved | Item 10 now has S1 bootstrap, S2 embed+measure, local freeze+pair list ("question hash, chunk id; count written"), S3 scoring. Item 5: "a coverage check on the real data … a missing pair stops `--gpu1`". Item 12 tests it. |
| 2 | blocking | Partly | Split into TIGPU and TCPU ("pure CPU … no reranker"), and TIGPU is limited to `gte-rr` plus stored lanes. But "TIGPU and TCPU are scored locally from stored scores and need no GPU time" is false for gte-rr (see issue 1). |
| 3 | should | Partly | 8B reranker moved to "quality ceiling only, last … eligible in no tier". T48 stays at 16 GB, so 4B+4B is correctly ineligible. The T24 quantized route is rejected only by the out-of-scope line ("quantized variants of the 4B / 8B models"). That is a scope choice that should be on an operator list. |
| 4 | should | Resolved | Priority order, "S3 ends after 6 hours (about US$20) or at the 22:00 auto-stop", "pairs sorted globally by length", throughput from S2 sets the estimate. Gaps remain (issues 6, 7). |
| 5 | should | Mostly resolved | Base named (`bm25+granite+gte-rr:rr-10`). Guards are paired intervals. The verdict is the point-estimate argmax, and `recommendation` is the tie-group simplification. Pooled set about 700. Optimism uses 200 bootstrap resamples. Exact better/worse/same counts. Intervals only for the top 20 and the base. Residuals are in issues 9 and 10. |
| 6 | should | Resolved | "EvidenceHit@k … k ∈ {8,10,12} and the first-stage recall at 50, computed by a new function that does not change `benchmark.KS` or any earlier result file". Item 12 tests it. |
| 7 | should | Resolved | "One `max_length` for every model: 2048 tokens … only the chunk is cut; truncation counted". |
| 8 | should | Mostly resolved | Anchor pairs are now specified (stored top-20 of 10 dev questions, 200 pairs), fp32, transformers 5.20.2, the amendment B rebuild, and a near-miss band. But the anchor runs fp32 while production cross-encoders run fp16 (issue 8). |
| 9 | should | Resolved | `index/gpu-sealed/` plus a freeze file that must be committed first (code guard and test). Benchmark-5 item 5 now says "GPU-1 item 8". Scoring v4 in the same run as everything else is still wasteful (issue 3). |
| 10 | should | Resolved | "a finding = the paired interval of (selection − base) EvidenceHit@6 wholly below 0", Chinese and English apart, n < 8 not reported, "does not change the selection". |
| 11 | should | Resolved | Item 7: per-model measurement, fixed batch, `sdpa`, warm-up, `max_memory_reserved` + 0.5 GB, sums over distinct models, the three selections re-measured as one process. Small residuals are in issue 11. |
| 12 | should | Resolved | T24 is now "0.4 s on the L40S (derate for cards such as L4 / A10G)". |
| 13 | should | Partly | Stored score is "logit(yes) − logit(no) in fp32 for every causal reranker", with instruction strings fixed before any run. But the yes/no tokens are not defined per model (issue 5). |
| 14 | should | Resolved | Lexical-overlap report per language (Benchmark-5 item 2), English guard on en dev (item 8). |
| 15 | should | Resolved | Item 9: union recall at 50, oracle Hit@6, AUC per reranker, gap report. Item 1 stores non-answerable pairs. Candidate set for the AUC is unstated (minor, issue 12). |
| 16 | should | Resolved | "These are plans, not minimums … every shortfall … is accepted and listed". |
| 17 | minor | Resolved | Union wording fixed ("fewer when a lane returns fewer"). The toy-ranking test is replaced by the real-data coverage check. |
| 18 | minor | Resolved | `qwen3-4b-bf16` and the GGUF `qwen3-4b` are both named. |
| 19 | minor | Resolved | Gemma terms flagged. mxbai is implemented in `embed.py` ("no `mxbai-rerank` package"). Loaders are listed. Remote code follows Rerank item 1. |
| 20 | minor | Partly | GPU-1 now says "This lifts, for GPU-1, the Rerank exclusion … and the 2026-10-21 Planned-order rule". The lift is asserted by claude_2, not attributed to an operator statement. The Planned-order and Rerank out-of-scope text is unchanged. GPU-1 and Benchmark-5 have no "Operator list" paragraph, though Dense-2, Rerank and Gate do. |
| 21 | minor | Resolved | torch for driver 580 and the transformers pin are in item 10. LLM contention is stated. New sealing code and tests are in items 11-12. en dev spread is stated. Benchmark-4's CANopen-section rule is restated. |

### 2. Remaining and new issues

1. **Blocking: TIGPU cannot be scored "from stored scores".**
   - Stored gte-rr scores cover only the answer-path candidates: dev/v2 at N=20, v3 at N=10. Nothing exists for en dev or v4, or for any other first stage (for example `bm25+emb-gemma+gte-rr:rr-10`).
   - The item-5 coverage check would stop `--gpu1`.
   - Fix: add a local step. The pair list gains an "iGPU" list for the TIGPU-eligible configs: top-N, N ≤ 20, because N=50 is 10.57 s. Score it locally with OpenVINO f16 at 512 into `index/rerank/`, at about 0.15 s/pair, outside the 22:00-23:00 limits on this machine.
   - Give the combined-peak measurements a slot and a deadline.
   - Say which store each tier's base and guards read. T48/T24 use the CUDA store (2048, fp16). TIGPU uses the OpenVINO store (512, f16). Report both bases.

2. **Should-fix: "three GPU-tier selections" does not match the tiers.**
   - Items 6, 7 and 8 say "the three selections" and "the three GPU-tier selections".
   - Item 2 defines only T48 and T24 as GPU tiers (four tiers in all).
   - Fix: write "the four tier selections (T48, T24, TIGPU, TCPU)", or define the third.

3. **Should-fix: v4 pairs are scored for every reranker before the freeze. This leaks and wastes paid time.**
   - Items 4, 5 and 10 put v4 into the S3 pair list, so all 8 rerankers score v4 on the full lane union, before the freeze. That makes the sealed store and the guard necessary.
   - The same applies to the non-answerable questions (about 160), which are used only for the AUC.
   - Selection pairs are about 700 of about 1,100 questions, so roughly 36 % of S3 is not needed for selection.
   - Fix: pair list for selection = the 700 selection questions only. v4 is scored after the freeze, only for the frozen selections and the base (top-N of their own configs; a short S4 or the tail of S3). Non-answerable questions get only the base first stage at N=50, plus the selected configs.
   - This removes the pre-freeze v4 store, shortens S3, and keeps the code guard as a backstop.

4. **Should-fix: Benchmark-5 is a hard prerequisite of S2 and S3, but the spec does not say so.**
   - S2 embeds "all sets", and the pair list includes en dev and v4. The Benchmark-5 writer, verifier and same-fact pipeline must finish first.
   - With the Tuesday 2026-10-27 hand-in and the nightly 22:00 stop, no schedule is stated.
   - Fix: add "S2 starts only after Benchmark-5 merge". Add a fallback: if v4 is not ready, S2/S3 run on the existing sets, and v4 is scored later as the post-freeze pass in issue 3. Give a latest S3 start time (about 16:00 for the 6-hour budget).

5. **Should-fix: the causal-reranker score token pairs are not defined.**
   - "logit(yes) − logit(no)" fits Qwen3-Reranker.
   - mxbai-rerank-v2 and bge-reranker-v2-gemma use different card conventions. I believe mxbai uses "1" and "0" tokens, and bge-gemma uses the logit of "Yes" only, but I did not verify the cards.
   - Fix: write a per-model table in `embed.py` (template, positive and negative token ids), checked against each card before any run.
   - Add a per-model smoke check, since the anchors only cover gte-rr and granite. Reuse the 8 fixed (question, relevant, irrelevant) triples of Rerank amendment B: relevant must rank above irrelevant in all 8, otherwise the model is marked "pipeline suspect" and skipped. This costs seconds and protects against a wrong template silently scoring a whole 1-2 h run.

6. **Should-fix: scoring order, with gte-rr fourth.**
   - Every guard and the base need CUDA `gte-rr` scores. It is cheap (0.1-0.3 h) but fourth in the order, and the 6-hour stop could cut before it.
   - Fix: put `gte-rr` first.
   - Also, "start a model only if its S2-throughput estimate fits the remaining budget".
   - Otherwise the 3-5 h 8B ceiling starts after about 5 h and is cut off unfinished at the 6 h mark, wasting about 1 h (about US$3).
   - State that a partly scored model is wholly `not run`, and that the coverage check applies per model.

7. **Should-fix: cross-encoder precision does not match the anchor.**
   - Item 4 runs cross-encoders in fp16, but the item-6 anchor is fp32 and the earlier bge-rr-m3 failure was an f16 resolution cluster (irrelevant pairs near −11.03).
   - Fix: run `gte-rr` and `bge-rr-m3` in fp32. They are small and the L40S makes it nearly free.
   - If fp16 stays, anchor in fp16.

8. **Should-fix: Benchmark-5 item 3 same-fact rule is stale.**
   - Overlap with holdout_v2 and holdout_v3 is allowed "(they gated choices at aggregate level only)". GPU-1 now selects directly on their per-question results (item 1).
   - So v4 is not fact-independent of the selection set, especially for PJI/MIT, whose 13-18 chunks are almost covered.
   - Fix: either run the same-fact pass against v2 and v3 too, or keep the overlap and report v4 by document (CANopen apart from the rest, as Bench4 did). Say the choice in the spec.

9. **Should-fix: en dev ambiguity in Benchmark-5.**
   - Item 1's "CANopen about 50 %, from sections no v2 dev or en dev question uses" is a "plan per file" and so applies to en dev. That contradicts "categories in the same proportions as v2 dev answerable".
   - Nothing says whether en dev may test the same fact as a v2 dev question. The pooled set would then count that fact twice.
   - Fix: decide both explicitly.

10. **Should-fix: undefined cost and behaviour in item 8.**
    - It is not stated whether the 200-resample optimism loop applies the guards.
    - `paired_interval` is a pure-Python loop (about 7M `choice` calls per 10,000 resamples at n≈700).
    - Fix: the optimism loop is argmax-only on a configs×questions matrix with integer resample weights. Define "next one" if all 20 top configs fail a guard (report "no eligible config").
    - Say that the 8B and other `not run` models are excluded from "any config needs".

11. **Minor: item 7 and the lane backends.**
    - The "+0.5 GB context" is per model, but the sum over distinct models counts it per model. A single process has one CUDA context. State per config.
    - qwen3-4b is GGUF/CPU (no CUDA path) and m3 lanes have no stated GPU precision, so "max_memory_reserved on the L40S" is undefined for them.
    - Fix: GGUF `qwen3-4b` is ineligible in the GPU tiers, and so reported (CPU lane, Dense-2 meta: 5.5 GB). Fix the m3 GPU precision to fp32.
    - Add an m3 anchor, because dev/v2/v3 m3 scores are stored from CPU fp32 while en dev and v4 come from the GPU. A min-cosine check against the stored first-token vector as in Dense-2 `dense_check_min_cos`, plus a Spearman check of 20 stored question score vectors.

12. **Minor: definitions that need one line.**
    - "first-stage recall at 50" (item 0) is per config, "union recall at 50" (item 9) is over all lanes. Name both.
    - The AUC candidate set (item 9) is unspecified; suggest the base first stage at N=20.
    - The 8B ceiling "dev and v4 at N = 20": say which questions and which first stage.
    - "Top 20 configs" is by what order?
    - New lanes' representation (prefix, as Dense-2 item 2) is not stated; stored `qwen3` has children: true.

13. **Minor: the Contamination target.**
    - The target line "Contamination@6 ≤ 0.01" is a claude_2 number with no baseline. The base is 0.036 (dev overall) and 0.018 (holdout), so "not met" is nearly certain.
    - Fix: print the base value next to the target and say it is claude_2's choice.

14. **Minor: AWS handling.**
    - No instruction to stop the instance between sessions (billing about US$3.25/h while the pair list is built).
    - The 60-minute idle auto-stop could kill a background S3 if idle means "no DCV client". The scripts show only the reminder text.
    - Large model downloads (4B/8B embedding and reranker, gemma) fall inside the S1 "under 30 min" target.
    - Transfer is still untested (the memory notes SSH over SSM as a candidate).
    - Fix: S1 pre-downloads in the background and verifies transfer and the idle rule. `isaac --stop` between sessions.

15. **Minor: operator list.**
    - Add an "Operator list for the combined acceptance" paragraph to GPU-1. Include: the lift of the LLM-reranker exclusion (name the operator statement or ask), Gemma terms, T24 without quantized models, the tier limits and 0.98 target as claude_2's numbers, the US$20 budget, sealed v4 on AWS, and agent-checked-only labels.

**Verdict: needs another revision.** One blocking item (1) and about nine should-fix edits (2-10). All are targeted text changes, not a redesign.
