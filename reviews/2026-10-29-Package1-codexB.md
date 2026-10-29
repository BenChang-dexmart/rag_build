# Package-1 — Codex review B

- Stage: Package-1; review type: B (after implementation, tests, rag-reviewer)
- Model / effort: gpt-6-astra (Codex CLI 0.158.0), high; read-only
- Date: 2026-10-29; repository commit: 2112b16

## Handoff (verbatim)

You are the read-only Architecture & Evaluation Adviser defined in docs/ADVISER.md (read it and docs/COLLABORATION.md first). Do not edit, write, or commit anything. Do not open eval/holdout_v3.jsonl, eval/holdout_v4.jsonl, eval/holdout_v6.jsonl, index/gpu-sealed*, or /home/ben/dexmart-rag-sealed/. Do not print dev question texts. Answer in COLLABORATION §4 format.

## GPT HANDOFF

Stage: Package-1 (Codex review B: after implementation, tests, rag-reviewer)

Objective: as approved in docs/MILESTONES.md section "## Package-1（證據包）" (line ~898); your review A is reviews/2026-10-29-Package1-codexA.md.

Approved requirements: that MILESTONES section (operator 2026-10-29, OD-1 reconstructed binding accepted, OD-2 no numeric confidence).

Changes: package.py, test_package.py, eval/results/Package1_dev.json (commits 224d269, 2112b16). No file in llm1.CODE edited.

Experiment: local replay, 547 dev questions (dev 300, dev_en 79, dev_v5 168), stored T48 scores and gemma r2 LLM-ID/ANS outputs.

Results:
- Parity 13(a) independent anchors (LLM1.json per-set gate_confusion, pass_clarified_ids, d_abstain counts): 0 differences. 13(b) self-consistency vs llm1.collect / _decision: 0 of 547.
- Gate-2 on (same packages): ABSTAIN-labelled 28→31/32 (ho6-020, ho6-110, ho6-135), CLARIFY→ABSTAIN 1 (ho6-064), additional PASS-labelled→ABSTAIN 0 (baseline 10).
- Replay output byte-identical on re-run. test_package 18 passed; other suites pass except 4 torch-dependent tests that cannot run locally (unchanged files).

Known failures / limits: LLM1.json has no per-id d_abstain list (spec wording error; counts compared); 22 ESCALATE/known_errata have only aggregate anchors; binding is reconstructed (OD-1); backend contract in code also needs thresholds, ans_free, normalized (not in spec item 4).

rag-reviewer result: PASS WITH CONDITIONS — reviews/2026-10-29-Package1-review.md (two minor findings fixed in 2112b16; three items recorded, not spec changes).

Potential operator decisions: accept Package-1 as PASSED.

Questions for GPT:
1. Does the implementation actually bind Gate decision, ANS verdict and generator evidence (answer_view) as review A required, and are the tamper/binding tests meaningful rather than tautological?
2. Any way the answer_view leaks retrieval internals or omits something generation needs?
3. Is anything in package.py going to make the Generation-1 live backend silently diverge from replay (e.g. ans_free, normalized, thresholds on the backend)?
4. Is the reported Gate-2 block worded honestly (dev reproduction, not adoption evidence)?

Repository commit: 2112b16

## Codex output (verbatim, progress lines removed)

## ACCEPT

**Verdict: FAIL for Package-1 acceptance at `2112b16`.** The replay results are credible, but three enforcement gaps should be corrected before marking PASSED. These are advisory recommendations for the operator.

- The builder computes Gate features and `answer_view` from the same ordered hits. ANS receives its projection from that view. This satisfies the intended construction path.
- The `answer_view` separates generation inputs from retrieval diagnostics. It preserves product association, revision, page ranges, canonical text, and citation IDs. I found no missing field that blocks the approved document-only interface.
- Gate-2 remains off by default. Its report honestly says **dev reproduction, not adoption evidence**, includes 「未經人工核對」, and acknowledges that +3 gained / −1 lost does not satisfy gain ≥ loss + 3.
- OD-1’s reconstructed historical binding remains accepted. The findings below concern current enforcement, not reopening OD-1.

I independently checked the stored matrices and PASS→CLARIFY ID lists against `LLM1.json`, package counts, citation ordering, and the manifest’s code blob. Nine selected synthetic tests passed. Additional synthetic probes exposed the failures below. I did not rerun the full replay or write-producing tests. No files were changed; no question sets, sealed material, network, or hardware were accessed.

## RISKS

**The binding tests are useful but incomplete.** [The current test](/data/Dexmart/rag/test_package.py:185) changes inputs, rebuilds the package, and checks that the resulting digest differs. That meaningfully tests digest coverage. It does not test whether a consumer detects altered package contents carrying the original digest.

**The live contract has consequential undocumented requirements.** `thresholds`, `ans_free`, and `normalized()` are required by [build()](/data/Dexmart/rag/package.py:135). Missing members generally cause explicit errors. Incorrect thresholds can silently change decisions; `ans_free=True` on a live backend can cause unnecessary ANS calls. `normalized()` affects diagnostics rather than decisions.

The recorded `ans_input_sha256` describes the builder’s expected messages. A future backend could render different messages or truncate passages. Generation-1 must compare the actual submitted messages with that digest. Also, changing a title changes `ans_input_sha256` without changing `binding_sha256`; validating only the latter is insufficient.

**The metric population is correctly separable:**

| Expected class | Count | Gate-2 off → on |
|---|---:|---|
| ABSTAIN | 32 | Correct ABSTAIN: 28 → 31 |
| CLARIFY | 24 | Correct CLARIFY: 21 → 20; ABSTAIN: 0 → 1 |
| PASS | 469 | ABSTAIN: 10 → 10; additional: 0 |

These total 525. The remaining 22 escalation/known-errata cases are reported separately: 12 PASS and 10 ABSTAIN. This measures reproduced Gate behavior, not generated-answer safety or independent generalization. The three gains are English; the one CLARIFY loss is Chinese.

## REQUIRED CHANGES

**1. Validate current contents before reusing a verdict.**

- **Issue:** [accept_verdict()](/data/Dexmart/rag/package.py:112) compares two stored digest strings. It never recomputes the package’s binding. `check()` validates only the schema version, and `transform()` also reuses the stored verdict without checking current evidence.
- **Why it matters:** The claimed binding is not enforced at reuse.
- **Concrete failure:** I built a synthetic package, then separately changed its text, pages, question, products, or evidence order while preserving its trace. **All five altered packages accepted the old verdict.**
- **Smallest correction:** Recompute the binding from the current question, products, ordered evidence, and provenance before reuse. Check the current ANS-input digest as well. Invoke validation in verdict reuse and transformation paths. Add tests that mutate an already-built package while retaining its original verdict and hashes.

This is an accidental-mutation safeguard; it does not require a security signing system.

**2. Enforce the frozen configuration at the public builder boundary.**

- **Issue:** `guard()` runs in `replay_dev()` and `show()`, but neither `build()` nor `ReplayBackend` enforces it. `build()` also accepts an unrestricted threshold override.
- **Why it matters:** Generation-1 is explicitly supposed to call this same builder.
- **Concrete failure:** With `freeze_part1_status()` mocked to return `"stale"`, direct `build()` still returned PASS. On identical synthetic evidence, changing `t_lex` from `None` to `1.0` changed PASS to ABSTAIN without refusal.
- **Smallest correction:** Require validated initialization for the public build path and verify that the thresholds actually used match the approved fit. Validation can happen once per initialized run. Keep synthetic test injection explicit. Test refusal through `build()`, not only by calling `guard()` directly.

**3. Stop replay when independent parity fails.**

- **Issue:** [replay_dev()](/data/Dexmart/rag/package.py:319) records `parity.differences` and proceeds to the output writer. The CLI then returns success.
- **Why it matters:** Acceptance item 13 explicitly requires any difference to stop.
- **Concrete failure:** Injecting a parity result with one difference still invoked the output writer and returned normally.
- **Smallest correction:** Report the differences and exit unsuccessfully before writing the normal result artifact. Add a synthetic failure-path test. The current zero-difference artifact does not need its metrics adjusted.

## OPTIONAL EXPERIMENTS

Use a recording fake live backend to check actual ANS messages, call counts, and scheduling for PASS, CLARIFY, and no-hit cases. This needs no GPU and would strengthen the Generation-1 contract.

## DO NOT CHANGE

Keep retrieval, routing, corpus, prompts, thresholds, frozen outputs, `_sweep`, and `decide` unchanged. Do not re-record the LLM-1 freeze.

Keep Gate-2 disabled by default. Preserve OD-1, OD-2, the parse-failure fallback, and deferred Lookup/QC/generation scope.

## OPERATOR DECISIONS

- Defer Package-1 PASSED until the three corrections are verified.
- Explicitly acknowledge the item 13(a) limitation: `d_abstain` has aggregate anchors, not historical per-ID lists. The report discloses this correctly; self-consistency cannot replace an independent per-ID anchor.
- Gate-2 adoption remains a separate blind-evaluation and operator decision.

## NEXT RECOMMENDED STEP

Claude should make the narrow enforcement fixes and regression tests, rerun the existing parity and reproducibility checks, then obtain a focused reviewer follow-up. No new retrieval experiment or GPU run is needed to resolve these findings.
exit 0
