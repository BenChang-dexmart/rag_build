# Package-1 — proposed MILESTONES section (DRAFT rev 2, not approved)

Status: draft by claude_2, 2026-10-29. It becomes spec text only once the operator approves it into `docs/MILESTONES.md` with a date.

Basis:
- `docs/PIPELINE.md` row 12, §八 items 1–5 and 12–17
- PROJECT_CONTEXT §九, §十四
- `docs/COLLABORATION.md` decisions 5, 7, 8
- deliberation 1

Rev 2 applies the fault-finder findings (`reviews/2026-10-29-Package1-spec.md`, 12 items, all accepted) and Codex review A (`reviews/2026-10-29-Package1-codexA.md`, gpt-6-astra high, 5 required changes, all accepted). The change list is at the end.

## Goal

One function turns a question into an **Evidence Package**, the only interface between retrieval and generation. The Gate decision and the LLM-ANS verdict are bound to exactly the evidence the generator will receive.

Package-1 changes no retrieval result, threshold, prompt, stored output or frozen LLM-1 decision. On dev, replay must reproduce the frozen decisions exactly. Gate-2 ships as a post-decision transform, off by default, with DEV CANDIDATE status.

## Items

1. **Module.** New `package.py`. It imports `retrieve`, `gpu` and `llm1` and edits no file in `llm1.CODE`, because `LLM1_freeze.json` part 1 and the holdout_v6 guard depend on them. If an edit turns out unavoidable, stop and report it. Do not re-record the freeze.
   - `package.py` does not call `llm1.collect` or `retrieve.f2_row`. It builds its own rows from the backend.
   - It may call the frozen primitives: `llm1.route`, `llm1.routes_of`, `llm1.Routed`, `llm1.ans_messages`, `llm1.parse_ans`, `retrieve.gate_features`, `retrieve.decide`.

2. **Configuration under test (frozen).**
   - Path: T48 (`llm1.T48`).
   - Routes: `llm1.route` over the stored gemma4-26b-moe r2 LLM-ID outputs.
   - LLM-ANS: gemma4-26b-moe r2, read through `llm1._ans_parsed`.
   - Gate candidate: `retrieve.F2_CAND` ("C").
   - Thresholds: `eval/results/LLM1.json` `configs["gemma4-26b-moe"]["gate_fit"]["thresholds"]` (currently `{"t_lex": null}`).
   - Gate features: `gate_features(q, top6, last_route, last_top, None, retrieve.F2_SWITCHES)`, the same arguments `f2_row` uses.
   - **Discrepancy, reported but not resolved here:** `retrieve.gate_live` reads `Gate_fit.json` (the older BM25-path fit), and `llm1_host.latency` takes `Gate_fit_T48.json`. Package-1 uses only the LLM-1 fit above and touches neither reader.

3. **Refusal guards.** The builder refuses to run unless all of the following hold:
   - (a) `llm1.freeze_part1_status() == "ok"`.
   - (b) `gpu._hash(LLM1.json configs[gemma]["gate_fit"]) == part2.gate_fit_sha256[gemma]` and `gpu._hash(LLM1.json) == part2.llm1_sha256`, as `llm1.py` ~940 does.
   - (c) `llm1.output_sha() == part2.dev_outputs_sha256`.
   - (d) `gate_fit["corpus"] == retrieve.corpus_hash(load_chunks())`, the stale-corpus check `gate_live` does.

4. **Builder and backend contract.** `build(question, backend, *, gate2=False) -> dict`. A backend provides:
   - `route(question)`: the `llm1.route` dict.
   - `top6(question, products)`: (score, chunk) pairs, plus the `last_route` and lexical `last_top` it used. On `Routed` these come from the side-effect attributes `path.ix.last_route` and `path.fused.last_top`, and the contract makes them explicit return values.
   - `lane_ranks()`: per-lane ranks from `Fused.last_ranks`.
   - `ans(question, evidence_projection)`: `{verdict, parse_failed, source}`, where `source` is `stored` or `model`.

   Package-1 implements only `ReplayBackend` (stored scores via `llm1.Routed(T48, gpu.load_gpu_scores)` and stored outputs). The live backend is an interface only. It is implemented and checked at the Generation-1 boot (PIPELINE §八 item 4) and must call the same `build`. `llm1_host.latency` is not a reference implementation, because it discards the ANS verdict.

5. **Decision stages** (named explicitly):
   - `pre_ans`: `decide` without `ans_no`.
   - `base`: the frozen LLM-1 decision, i.e. `decide` with `ans_no` = (verdict == "no") where ANS applies.
   - `final`: `base` after any enabled transforms.

   The package stores all three, plus `transforms` (list of ids applied) and `reasons`.

6. **ANS contract.**
   - ANS is required when `pre_ans` is PASS. When `gate2=True` it is also required when `pre_ans` is CLARIFY. With no hits the decision stays ABSTAIN and ANS is not used.
   - The package records three things separately:
     - `ans.available`: a stored output exists.
     - `ans.applied`: the policy used it.
     - `ans.model_executed`: a live call was made. This is always false in replay.
   - The package records the raw verdict (`answers`, `partial` or `no`) and `parse_failed`. The frozen parser's fallback to `answers` stays unchanged and stays distinguishable from a real model verdict.
   - Replay facts: stored outputs exist for all 547 dev questions, and dev has 0 no-hit questions, so the no-hit branch is covered only by the unit truth table (item 15).
   - Live cost: one extra ANS call per question whose `pre_ans` is CLARIFY when Gate-2 is on. It is reported only, under D1.
   - Carried to Benchmark-8: its host job produces ANS outputs for every question with hits, whatever the decision. Both configurations are scored from the same evidence and outputs, and the scheduling policy is recorded separately.

7. **Gate-2 transform** (PIPELINE §八; DEV CANDIDATE, off by default).
   - Rule: `base` CLARIFY with raw verdict `no` becomes `final` ABSTAIN, with reason `CLARIFY_LLM_NO`, hint `name_product`, and transform id `gate2`.
   - Nothing else changes. `partial` stays PASS, as the existing policy has it.
   - Off and on are computed from the same packages. `retrieve._sweep`, `decide` and the fit are not modified.

8. **Evidence view and binding.**
   - `answer_view.evidence` is the top `GATE_N` (6) chunks in rank order.
   - The ANS input is built from `answer_view.evidence` (a projection of title, section title and text, in order) via `llm1.ans_messages`. It is not built from a separate retrieval call.
   - "Same evidence" means the same ordered source content. ANS and generation have different task prompts and may wrap citations differently.
   - The package records `binding_sha256`, the sha256 of the canonical JSON of {question, final route products, the ordered evidence (`chunk_id`, `source_sha256`, `version`, `pages`, `page_granularity`, text)}. It also records `ans_input_sha256`.
   - **Limit, stated in the report.** Stored output keys hold model, id, step and revision, but no input digest, and the r2 ANS request file no longer exists. The binding to the historical inference is therefore **reconstructed**, not proven. What supports it:
     - the corpus hash equals the fit's corpus (3d)
     - the outputs equal the freeze (3c)
     - retrieval is deterministic over the stored scores

     The report labels it 「重建的綁定」. Whether that is enough for Package-1 is an operator decision (OD-1).
   - A later consumer that sees evidence with a different `binding_sha256` must not reuse the verdict. Lookup-added evidence (Lookup-1) gets a new binding and never inherits a document-only verdict.

9. **Package schema** (`schema_version: 1`; keys sorted on write).
   - **`answer_view`** (the only part the generator may read):
     - `question`
     - `products`: final route products
     - `decision`: `{final, reasons, hint}`
     - `evidence`: per chunk, rank, `chunk_id`, `doc_id`, title, `section_title`, `section_path`, `product_id` (null keeps its meaning: not product-specific, e.g. protocol documents; nothing is invented), `version`, `pages` as stored, `page_granularity`, text
     - `citations`: allowed ids, equal to the `chunk_id`s of `evidence`
     - `warnings`
   - **`trace`** (audit only; the generator never reads it):
     - `normalized`: query tokens and appended notation terms
     - `route`: rule route, LLM-ID called / kind / why / `excluded` / `not_products`
     - `filtered`: from `last_route`
     - `filters`: before and after counts, computed in `package.py` the way `retrieve.py` ~2316 does
     - `candidates`: per-lane ranks for the top 6 (from `Fused.last_ranks`), `base_rank`, `rrf_score`, `ce_score`
     - Gate features
     - `decision`: `{pre_ans, base, final, transforms}`
     - `ans`: item 6
     - `binding_sha256`, `ans_input_sha256`
   - **`provenance`** (per evidence id): `source_path`, `source_sha256`, `section_key`, `block_ids`.
   - **`manifest`** (per run):
     - parent freeze (`LLM1_freeze.json` part 1 commit and part 2 hashes)
     - `package.py` git blob sha
     - schema version
     - backend name and configuration (`gate_fit["path"]`, `gate_fit["config"]`)
     - ANS policy, gate2 flag
     - corpus hash
     - LLM-1 prompt sha, `llm1.code_sha()`
   - **Consumers** reject an unknown `schema_version`.
   - **Confidence:** PIPELINE row 12 lists 信心與診斷. Rev 2 proposes no numeric confidence; diagnostics are the decision stages, reasons and Gate features. This reading of the approved row is OD-2.
   - **No exact-lookup placeholders.** Lookup-1 bumps `schema_version`.

10. **Warnings** (deterministic):
    - `NO_PRODUCT_MULTI_PRODUCT` when `_multi` fires
    - `PRODUCT_EXCLUDED` when the route has `excluded`
    - `ROUTE_ABANDONED` when route kind is `abandoned`
    - `ANS_PARSE_FAILED`
    - `ERRATA_UNCHECKED`, always (D4)

11. **Sealed material.** The builder reads only `llm1.dev_sets()` and user-supplied questions. It never opens `holdout_v3`, `holdout_v4` or `holdout_v6`, `index/gpu-sealed*`, or `/home/ben/dexmart-rag-sealed/`.

12. **CLI.**
    - `python3 package.py --replay-dev` writes `eval/results/Package1_dev.json`. It is byte-identical on re-run and contains per-question packages keyed by id (question text omitted), the manifest, the parity block and the Gate-2 block.
    - `python3 package.py --show <dev id>` prints one package. Dev ids only.

## Acceptance (dev only; local replay; 547 questions = dev 300 + dev_en 79 + dev_v5 168)

13. **Parity with the frozen LLM-1 result.** 0 differences are required, and any difference is a stop: report it, do not adjust it away.
    - (a) **Independent anchors.** These are stored data that `package.py` did not produce. For each set s, with `gate2=False`:
      - the per-set three-class confusion matrix equals `LLM1.json configs[gemma].targets[s].reported.gate_confusion`
      - the id lists equal LLM1.json's per-id lists (`targets[s].c_answered.pass_clarified_ids`, the `d_abstain` lists)
      - the 22 ESCALATE / known_errata questions are compared separately, against their frozen per-id decisions where LLM1.json holds them, and otherwise reported
    - (b) **Self-consistency** (labelled as such in the report). A test adapter records the hits that `llm1.collect` passes to `f2_row` (wrapping `Routed.top6`, without modifying frozen code), and its `llm1._decision` per id. `package.py`'s evidence ids, in order, and its `base` decisions must equal these.

14. **Gate-2 reproduction** (`gate2=True`, from the same packages):
    - ABSTAIN-labelled questions decided ABSTAIN go from 28 to 31 of 32 (ho6-020, ho6-110, ho6-135).
    - Exactly 1 CLARIFY → ABSTAIN (ho6-064).
    - 0 **additional** PASS-labelled questions become ABSTAIN. The frozen baseline already has 10, and they stay visible.

    Report the confusion matrices off and on, with ESCALATE rows separate. Tag the CLARIFY → ABSTAIN row as a classification error (COLLABORATION decision 5). Report transitions by language. State that this reproduces counts already seen. It is not adoption evidence, and the dev trade-off (+3 gained, −1 lost) would not meet the blind-set rule "gain ≥ loss + 3" (PIPELINE §八 14). The report carries 「未經人工核對」.

15. **Tests** (`test_package.py`, stdlib unittest, no GPU):
    - an allow-list test that `answer_view` has no score, rank-internal, BM25-term or RRF field
    - the truth table for transform and ANS policy: `pre_ans` PASS/CLARIFY/ABSTAIN × verdict answers/partial/no/parse_failed × gate2 off/on, plus no hits
    - a binding test: changing any one of evidence text, order, `chunk_id`, pages or the question changes `binding_sha256`, and a verdict carrying an old binding is rejected
    - a trace-only test: changing trace-only fields leaves `ans_input_sha256` unchanged
    - a refusal test for each guard 3(a)–(d)
    - a sealed-path test using `sys.addaudithook` on `open`, asserting no opened path matches the sealed patterns during `--replay-dev`
    - a fixed small-subset parity test

    Existing tests still pass.

16. **Reviews.**
    - Codex review A (high) on this draft before operator approval. Done for rev 1; rev 2 is sent to the operator together with both raw reviews.
    - After implementation: rag-reviewer against the approved section, then Codex review B (high).
    - Raw texts go to `reviews/YYYY-MM-DD-Package1-*.md`.

## Out of scope

- live backend implementation and host check (Generation-1 boot)
- exact lookup (Lookup-1)
- errata QC (QC-1; needs RD)
- new context selection or reordering
- generation, claims and answer checks (Generation-1)
- customer-facing wording
- changing `retrieve()`'s local path, `Gate_fit.json` or `llm1_host.latency`
- threshold refit
- adopting Gate-2
- a Gate-2 alternative
- a generic orchestration framework
- multi-turn
- latency judgement

## Operator decisions needed

- **OD-1:** Is the reconstructed binding (item 8) enough evidence for Package-1? claude_2 recommends yes, labelled as 「重建的綁定」 in the report, because the corpus and output hashes are checked against the freeze. The alternative is to wait until the Generation-1 boot, where live inference produces a recorded input digest.
- **OD-2:** For PIPELINE row 12 「信心」, use the decision stages, reasons and Gate features as diagnostics, with no numeric confidence score. claude_2 recommends yes: no calibrated score exists, and an uncalibrated number would mislead.
- Approve this section into MILESTONES.

## Rev 1 → rev 2

Every fault-finder (FF) and Codex (CX) finding was accepted.

- **Hash guard fixed** (FF1, CX1). Freeze, output and corpus guards added (FF8).
- **Parity rebuilt.**
  - `package.py` must not call `collect` or `f2_row`.
  - Independent anchors come from LLM1.json, compared per set, with ESCALATE handled separately.
  - The self-consistency check uses a recording adapter.
  - (FF2, FF4, CX2, CX5)
- **Binding.**
  - The binding digest covers content and identity.
  - The ANS input is a projection of `answer_view`.
  - Synthetic tamper tests were added.
  - The reconstructed-binding limit and OD-1 were added.
  - (CX2)
- **Evidence provenance.** Added `product_id`, `version`, `page_granularity`, `section_path` and the provenance map. Null `product_id` keeps its meaning. (CX3)
- **Decision stages** `pre_ans` / `base` / `final`, and ANS available / applied / executed with `parse_failed`. (CX4, FF10)
- **Item 14** counts *additional* PASS → ABSTAIN. The dev trade-off vs the blind rule is stated. (CX5, CX risk)
- **Fixed definitions.**
  - Gate-feature arguments fixed (FF5).
  - Filters computed or sourced (FF6).
  - Per-lane ranks added; OD-2 added (FF7).
  - Audit-hook sealed test (FF9).
  - Path from `gate_fit` (FF11).
  - Backend contract states the side-effect attributes; review file names fixed (FF12).
  - Codex A recorded (FF3).
- **Verdict values corrected** to the code's `answers`/`partial`/`no` (rev 1 wrote "yes").
- **Manifest** and the schema-version reject rule added (CX DO NOT CHANGE note).
- **`llm1_host.latency`** marked as not a reference (CX risk).
