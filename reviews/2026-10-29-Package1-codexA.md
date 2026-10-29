# Package-1 spec draft rev 1 — Codex review A

- Stage: Package-1; review type: A (spec draft, before freeze)
- Model / effort: gpt-6-astra (Codex CLI 0.158.0), high; read-only
- Date: 2026-10-29; repository commit: e13fd82
- Handoff: below; spec reviewed: Package-1 draft rev 1 (scratchpad, superseded by rev 2)

## Handoff (verbatim)

You are the read-only Architecture & Evaluation Adviser defined in docs/ADVISER.md (read it and docs/COLLABORATION.md first). Do not edit, write, or commit anything. Do not open eval/holdout_v3.jsonl, eval/holdout_v4.jsonl, eval/holdout_v6.jsonl, index/gpu-sealed*, or /home/ben/dexmart-rag-sealed/. Answer in the section format of COLLABORATION §4 (ACCEPT / RISKS / REQUIRED CHANGES / OPTIONAL EXPERIMENTS / DO NOT CHANGE / OPERATOR DECISIONS / NEXT RECOMMENDED STEP).

## GPT HANDOFF

Stage: Package-1 (Codex review A: spec draft, before freeze)

Objective: one builder turns a question into an Evidence Package, the sole retrieval→generation interface; the Gate decision and LLM-ANS verdict are bound to exactly the evidence the generator receives; no retrieval/threshold/prompt/decision change; Gate-2 as an off-by-default post-decision transform (DEV CANDIDATE).

Approved requirements: docs/PIPELINE.md row 12 and §八 (operator decisions 2026-10-29: items 1–5 order, 12–17 Gate-2 adoption rule); docs/PROJECT_CONTEXT.md lines 490–530 (§九) and 706–742 (§十四); docs/COLLABORATION.md decisions 5, 7, 8. The draft below is NOT yet approved spec text; MILESTONES.md has no Package-1 section yet.

Changes (planned): new package.py, test_package.py, eval/results/Package1_dev.json. No edits to files in llm1.CODE (llm1.py line 63).

Spec draft: /data/tmp/claude-1000/-data-Dexmart-rag/df4e50a7-2a0f-426c-ae92-5a8d78e39878/scratchpad/package1-spec.md (read it in full).

Experiment: local replay only; frozen T48 path, gemma4-26b-moe LLM-ID/ANS r2 stored outputs (547 dev questions, ANS stored for all 547), frozen gate fit eval/results/LLM1.json configs["gemma4-26b-moe"]["gate_fit"] (t_lex None), sha matches LLM1_freeze.json part2.

Results: none yet (pre-implementation). Expected Gate-2 numbers on dev (computed earlier from stored outputs): ABSTAIN-labelled 28→31/32, CLARIFY→ABSTAIN 1, PASS-labelled→ABSTAIN 0.

Known failures / discrepancies: retrieve.gate_live reads Gate_fit.json (older BM25-path fit); llm1_host.latency takes Gate_fit_T48.json; PIPELINE says LLM-1 frozen gemma fit. Spec uses only the LLM-1 fit and reports the others.

rag-reviewer result: n/a (pre-implementation). Claude fault-finder runs in parallel.

Potential operator decisions: approve the spec into MILESTONES.

Questions for GPT:
1. Does the schema and the answer_view / trace split meet "generation needs no knowledge of BM25/vector/RRF" without hiding something the generator legitimately needs (e.g. route products, page ranges)?
2. Is the parity acceptance (item 11: 0 differences vs llm1.collect / llm1._decision) sufficient evidence that the Gate is bound to the exact evidence view, or is a different check needed?
3. Is there anything the package should freeze or record now so that the later live backend (Generation-1 boot) and Lookup-1 cannot silently diverge from replay?
4. Is anything here premature (should wait for a later milestone) or missing for Gate-2's blind evaluation (ANS call policy, item 5)?

Repository commit: 8c185ec

## Codex output (verbatim, progress lines removed)

## ACCEPT

**PASS WITH CONDITIONS for the design direction. Rev 1 needs corrections before spec freeze.** These are advisory recommendations until the operator approves them.

Reviewed the full draft, relevant code, and frozen aggregate artifacts. The checkout is `e13fd82`, one documentation-only commit after `8c185ec`; it adds the approved clarification that Gate blind questions may use PJI. No files were changed, and no question sets, source evidence, sealed material, network, or hardware were accessed.

- The `answer_view` / `trace` split is sound. Generation needs product identity, evidence, citation metadata, warnings, and the final decision. It does not need BM25, vector, or RRF details.
- Replay-only implementation, unchanged frozen components, and Gate-2 as an off-by-default transform match the approved scope.
- Keeping Lookup-1, claims, generation, context selection, and live implementation out of Package-1 is appropriate.
- Avoiding an invented numeric confidence score is sensible. Describe the decision and reasons as **diagnostics**, rather than calibrated confidence.

## RISKS

**Parity is necessary but insufficient for evidence binding.** Two paths can reproduce the same decision while both attach a stored verdict to changed evidence.

The current ANS renderer includes titles, section titles, and text, but omits chunk IDs and page metadata. Consequently, `ans_input_sha256` cannot detect every citation or identity error. See [llm1.ans_messages](/data/Dexmart/rag/llm1.py:102).

The live latency harness is also an incomplete implementation reference: it calls ANS but discards its verdict and reports the pre-ANS Gate decision. Reusing it without correcting this would silently diverge from replay. See [llm1_host.latency](/data/Dexmart/rag/llm1_host.py:329).

The reported Gate-2 expectation is development reproduction, not independent evidence. Its expected benefit is three corrected ABSTAIN cases versus one lost CLARIFY case. That does **not** meet the blind rule’s “benefit ≥ loss + 3”; Package-1 need not meet that rule, but should not imply otherwise.

## REQUIRED CHANGES

### 1. Correct the hash comparison in item 2

**Issue:** The draft compares a file SHA with the frozen SHA of a nested JSON object.

**Failure scenario:** A correct, unchanged installation refuses every build.

**Smallest correction:** Specify:

`gpu._hash(result["configs"]["gemma4-26b-moe"]["gate_fit"])`

must equal the corresponding frozen `gate_fit_sha256`. Record the result-file byte SHA separately if useful.

I verified that the nested-object hash matches and the file-byte hash does not. This follows [the freeze writer](/data/Dexmart/rag/llm1.py:828) and [gpu._hash](/data/Dexmart/rag/gpu.py:267).

### 2. Make evidence binding an independently checked invariant

**Issue:** Item 11(c) rebuilds both inputs from current retrieval. It does not establish what produced the stored ANS verdict. Stored output keys contain model, question ID, step, and revision—not an input digest. Also, `collect` rows do not retain the chunks needed by items 11(b–c). See [collect](/data/Dexmart/rag/llm1.py:363) and [f2_row](/data/Dexmart/rag/retrieve.py:2588).

**Failure scenario:** Text changes under the same chunk ID. Both replay paths reconstruct the changed text, hashes agree, and the old `answers` verdict remains attached.

**Smallest correction:**

- Capture the actual hits passed through the reference collector using a test adapter; do not modify frozen code.
- Construct the ANS evidence projection directly from the finalized `answer_view.evidence`, preserving order, titles, section titles, and text.
- Bind the decision to a separate digest covering question, routed products, ordered evidence identities, content, and citation metadata.
- Verify consumed ID/ANS output hashes against freeze part 2. Compare historical requests with reconstructed requests where retained and authenticated. If that historical link cannot be established, explicitly report **reconstructed binding**, not proven historical request identity.
- Add synthetic tests that alter text, order, identity, pages, or question while retaining an old verdict. Such reuse must be rejected.

A new hash computed today cannot, by itself, prove the input of yesterday’s inference.

### 3. Preserve evidence-level identity and provenance

**Issue:** Final route products describe the request, not the applicability of each passage. The proposed evidence fields omit explicit `product_id`, revision, and page granularity.

**Failure scenario:** An unrouted question retrieves several product specifications. The generator must infer each passage’s product from its title. Separately, a page range can be presented with unjustified precision.

**Smallest correction:** Preserve existing metadata without enrichment:

- In `answer_view.evidence`: explicit product association, document revision, and `page_granularity`, alongside the existing page range.
- In a provenance map keyed by evidence ID: source identity/hash and available section identity.

Null product association must retain its existing meaning; do not invent product applicability for protocol documents. These are legitimate generation/citation inputs, not retrieval internals.

Also clarify that “same evidence” means the same ordered source content. ANS and generation have different task prompts and may carry different citation wrappers.

### 4. Define the decision stages and ANS execution contract

**Issue:** “Base decision” means the frozen LLM-1 result in item 6, but appears to mean the decision before ANS in item 5. The frozen result already incorporates ANS.

**Failure scenario:** A live backend skips ANS because the replayed “base” result is ABSTAIN, even though ANS caused that abstention.

**Smallest correction:** Name three stages:

1. `pre_ans`: Gate decision without `ans_no`.
2. `base`: frozen LLM-1 decision after applying ANS where permitted.
3. `final`: result after optional Gate-2.

Specify that ANS is required for pre-ANS PASS, and additionally CLARIFY when Gate-2 is enabled. No hits stays ABSTAIN.

Separate **output available/read**, **required/applied**, and **model executed**. Reading stored outputs must not count as a live model call. Preserve `parse_failed`; the existing parser falls back to `answers`, which must remain distinguishable from a valid model verdict. Do not change that frozen fallback here.

For Benchmark-8, collecting outputs for every question with hits is sufficient. Both configurations should use the same evidence and stored outputs, with scheduling policy recorded separately.

### 5. Make acceptance counts unambiguous

**Issue:** Item 12’s “PASS-labelled → ABSTAIN is 0” contradicts the frozen baseline.

**Failure scenario:** Implementation either fails correct parity or changes existing decisions to satisfy the literal assertion.

**Smallest correction:**

- Require **zero additional PASS-labelled questions becoming ABSTAIN when Gate-2 is enabled**.
- Keep existing baseline errors visible.
- Specify population exclusions consistently between parity and confusion-matrix reporting.

The frozen aggregates contain:

| Measure | Frozen baseline |
|---|---:|
| PASS-labelled → ABSTAIN | 10 |
| Correctly clarified / CLARIFY-labelled | 21 / 24 |
| Correctly abstained / eligible ABSTAIN-labelled | 28 / 32 |

The 547-question total includes 22 escalation/known-errata questions excluded from the judged three-class matrices. Preserve their separate accounting.

## OPTIONAL EXPERIMENTS

- Use a recording fake live backend to verify call order, no-hit behavior, and identical ANS evidence projection without GPU execution.
- Test that changing trace-only retrieval diagnostics leaves the model input unchanged.
- Report Gate-2 transitions by language and ambiguity slice, with denominators. Treat these as diagnostics, not new adoption criteria.

## DO NOT CHANGE

Keep frozen retrieval, routing, prompts, thresholds, `_sweep`, `decide`, corpus, and stored outputs unchanged. Do not repair the older Gate readers within this milestone or re-record `LLM1_freeze.json`.

Do not add Lookup placeholders, a generic orchestration framework, generation logic, or a second Gate-2 alternative.

For later integration, record a Package-1 manifest referencing the parent freeze and identifying the new builder/transform code, schema, serialization, backend configuration, and ANS policy. Require later consumers to reject unsupported schema versions. Lookup-added evidence must receive a new binding; it cannot inherit a verdict computed on document-only evidence.

## OPERATOR DECISIONS

- Approve the corrected draft into `MILESTONES.md`.
- If historical ANS request identity cannot be established, decide whether explicitly limited reconstruction evidence is sufficient for Package-1. Do not silently weaken the binding claim.
- Gate-2 adoption remains deferred until the approved blind evaluation and operator approval.

## NEXT RECOMMENDED STEP

Claude should revise the five points above, obtain spec approval, then implement the replay builder and run full 547-question parity plus synthetic binding checks. Follow with rag-reviewer and Codex review B.

The report should state **「未經人工核對」**, distinguish reproduced results from expected Gate-2 counts, and keep Gate classification correctness separate from customer-facing safety.
exit 0
