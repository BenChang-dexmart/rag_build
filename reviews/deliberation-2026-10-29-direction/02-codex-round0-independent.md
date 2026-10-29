# Deliberation 1 · Round 0 · Codex (independent)

stage/issue: direction after LLM-1 (topics A, B, C) · role: Codex (Architecture and Evaluation Adviser) · review type: independent · model: gpt-6-astra (from the Codex session log) · reasoning effort: xhigh · read-only sandbox · date 2026-10-29 · handoff commit bc24694, checkout 49464f3 at run time · raw final answer below, unedited (tool-progress lines omitted; full log kept by Codex in ~/.codex/sessions).

Process note: an earlier Codex run the same day used a non-neutral handoff (it attached Claude's Gate-2 spec and leading questions; it read reviews/2026-10-29-Gate2-spec.md) and was stopped before any answer; it was discarded and not used. This run used a fresh session (--fresh).

---

**1. VERDICT — PASS WITH CONDITIONS**

Keep Gate-2 as **DEV CANDIDATE**. Make **Package-1, the Evidence Package contract**, the next milestone.

Gate-2 shows a small improvement in Gate classification. It does **not** demonstrate a reduction in high-severity factual errors. The larger unresolved risk is that generation has no fixed contract for which evidence it receives, what that evidence supports, and which Gate decision governs its use.

This is an independent Round 0 advisory, dated 2026-10-29. I used the permitted documents and aggregate fields in `eval/results/LLM1.json`. I did not open other deliberation reviews, question sets, source documents, sealed material, or files outside the repository. No files were changed.

The checkout is `49464f3`; the handoff cites `95de91e`. The permitted specifications and `LLM1.json` are unchanged between those commits.

**Label limitation: 未經人工核對 — not human-verified.** The approved D3 waiver remains in force.

**2. ACCEPT**

The following decisions are sound:

- Keep Gate correctness separate from customer-facing safety.
- Treat v6 as spent evidence for Gate-2.
- Test Gate-2 against a frozen baseline before adoption.
- Make the Evidence Package the sole interface to generation.
- Keep structured lookup separate from ranked retrieval and RRF.
- Generate structured claims, validate them, then render customer-facing text.
- Keep T48, local models, and the 15-second whole-response budget.
- Leave engineering-confirmed errata handling, ESCALATE, deployment, contextual summaries, and multi-turn work deferred.

The approved independent behavioral blind set is especially useful. It can test product ambiguity without pretending to discover new PJI facts.

**3. RISKS**

**Risk 1: Gate-2 changes the distinction between two withholding actions. It does not repair existing unsafe PASS decisions.**

The following table combines the baseline confusion matrices in [LLM1.json](/data/Dexmart/rag/eval/results/LLM1.json) with the candidate transitions stated in the neutral handoff. Columns show actual Gate outcomes.

| Expected class | Cases | Baseline: PASS / CLARIFY / ABSTAIN | Gate-2: PASS / CLARIFY / ABSTAIN |
|---|---:|---:|---:|
| PASS | 469 | 452 / 7 / 10 | 452 / 7 / 10 |
| CLARIFY | 24 | 3 / 21 / 0 | 3 / 20 / 1 |
| ABSTAIN | 32 | 1 / 3 / 28 | 1 / 0 / 31 |

The 22 ESCALATE-labelled cases are excluded from this active three-class comparison. ESCALATE remains deferred.

With fixed retrieval and LLM-ANS outputs, Gate-2 only changes final CLARIFY into ABSTAIN. Therefore:

- The set of PASS outputs stays unchanged.
- The existing **1/32 unsupported PASS** remains.
- The existing **3/24 CLARIFY-labelled cases passed by the Gate** remain.
- The existing **10/469 answerable cases rejected as ABSTAIN** remain.
- Gate-2 adds **0/469** answerable-to-ABSTAIN errors on these dev cases.

This is a useful invariant. It also limits the safety claim. Neither CLARIFY nor ABSTAIN should produce an unsupported factual answer. Moving between them cannot, by itself, demonstrate fewer fabricated values or wrong-product answers.

The rule makes withholding more final. That may improve service when clarification would be futile. It may harm service when naming the product would unlock an answer.

For the **1/21 previously correct clarifications** that becomes ABSTAIN, a product hint preserves a possible next step. It does not make the classification correct. “The documentation cannot establish this” may cause a customer or support agent to stop pursuing a question that was answerable after clarification.

The observed service benefit is plausible, but unmeasured. There is no customer interaction study here.

**Risk 2: “LLM-ANS says no” does not identify why an answer is unavailable.**

A `no` verdict can mean:

- The requested fact is absent.
- The customer has not identified the product.
- Retrieval missed relevant evidence.
- The selected context omitted a needed condition.
- The model failed to recognize sufficient evidence.

Gate-2 treats these alike when the original Gate says CLARIFY.

A concrete failure is a product-dependent question whose answer exists, but whose paraphrase or selected context causes LLM-ANS to say `no`. Gate-2 then converts a useful clarification into an unsupported assertion of insufficiency.

This does not block further experimentation. It blocks treating `no` as proof that clarification cannot help.

**Risk 3: An undefined evidence boundary can invalidate both safety checks and experimental attribution.**

A Gate might approve six chunks, while generation later receives shortened excerpts or a different selection. A removed condition can make the generated claim wrong even though its value appears somewhere in the retrieved text.

The approved design already identifies the Evidence Package as the interface, but its format remains undefined. The same document records that the host latency path uses a different Gate fit, and that ordinary code defaults still name the laptop path. These are recorded integration gaps, not evidence that the measured T48 result is invalid. They must be resolved before claiming that a new generation path implements that result. See [PIPELINE.md](/data/Dexmart/rag/docs/PIPELINE.md:28).

**4. REQUIRED CHANGES**

These are recommended blockers for the named progression points. They do not block unrelated development.

| Progression point | Issue and concrete failure | Smallest acceptable correction |
|---|---|---|
| **Gate-2 promotion** | The LLM-1 acceptance says the 21 correct dev clarifications must not be lost. Gate-2 loses 1/21. A hint could otherwise be used to relabel that failure as correct. | Record the condition as unmet. Keep the candidate experimental. Obtain an explicit operator decision before replacing the no-loss condition with a nonzero error allowance. |
| **Blind evaluation** | If thresholds, loss tolerances, or case quotas are chosen after results are seen, the blind set becomes a selection set. | Freeze the paired comparison, quotas, minimum denominators, severity rules, error allowances, and three-outcome verdict procedure before scoring. |
| **Generation evaluation** | The Gate may approve evidence that differs from the generator’s actual context. | Define and validate a versioned Evidence Package. Bind its decision to the exact evidence view passed to generation. |
| **Lookup adoption and integration** | A lookup row could supply a value without its condition or with the wrong revision. A valid citation ID alone would not catch that. | Preserve row-level provenance and applicability. Complete the approved D8 operator check of 10 entries. Define lookup/Gate integration before freezing the blind experiment. |

The first issue is a direct conflict with the recorded [LLM-1 acceptance condition](/data/Dexmart/rag/docs/MILESTONES.md:857). The later permission to distinguish safe classification errors does not itself approve a loss tolerance.

**5. OPTIONAL EXPERIMENTS**

These are useful, but are not new requirements.

- **Service wording check:** Compare fixed CLARIFY and ABSTAIN-with-hint responses on dev cases. Check whether the next action remains clear and whether the wording overstates what is known about document coverage.
- **Lookup ablation:** Compare lookup off/on with document retrieval frozen. Measure exact-fact support, scope errors, unresolved conflicts, and changes in LLM-ANS verdicts.
- **Partial-support diagnostic:** Examine aggregate outcomes for `partial`, especially unsupported questions. The present **1/32 unsupported PASS** matters more directly to factual-answer safety than the three CLARIFY-to-ABSTAIN corrections. Keep the approved `partial → PASS` policy frozen in the Gate-2 experiment.
- **Latency parity check:** Measure the intended live Gate call pattern in an already planned operator-run session. Gate-2 requires LLM-ANS on CLARIFY cases as well as PASS cases. Replaying stored verdicts does not measure that added work.

No new model, retriever, reranker, or query-rewriting component is justified by this deliberation.

**6. DO NOT CHANGE**

For the Gate-2 comparison, freeze:

- Corpus revisions, parsing, chunks, canonical text, and provenance.
- Product registry, normalization, routing, filtering, and LLM-ID behavior.
- T48 retrievers, fusion, reranker, and retrieval depths.
- LLM-ANS model, prompts, schema, runtime settings, and outputs.
- The LLM-1 Gate fit, including `t_lex: None`.
- `partial → PASS`.
- Context selection and truncation.
- Customer-facing response templates.
- Benchmark labels and scoring rules.

Both Gate policies must receive identical inputs. Only the stated CLARIFY-plus-`no` transition changes.

Package-1 should first preserve existing evidence and decisions. Lookup can then be evaluated as a separate change. Once lookup and selection are fixed for the intended path, freeze them for the Gate comparison.

For GEN-1 through GEN-4, freeze retrieval outputs and Evidence Packages. Label any experiment that changes those inputs **E2E**.

Do not reopen settled decisions about local models, deployment, engineering availability, or holdout sources.

**7. METRIC / BENCHMARK REVIEW**

**What the existing results establish**

Gate-2 changes ABSTAIN recall from **28/32 to 31/32**. It changes CLARIFY recall from **21/24 to 20/24**.

Illustrative two-sided 95% Wilson intervals are:

| Measure | Count | Observed rate | Wilson interval |
|---|---:|---:|---:|
| Baseline ABSTAIN recall | 28/32 | 88% | 72–95% |
| Candidate ABSTAIN recall | 31/32 | 97% | 84–99% |
| Baseline CLARIFY recall | 21/24 | 88% | 69–96% |
| Candidate CLARIFY recall | 20/24 | 83% | 64–93% |

These are descriptive dev intervals. They do not remove tuning bias. The comparison is paired, so the report must also retain the actual transitions.

The aggregate language counts imply that the three additional correct abstentions are English cases: English ABSTAIN recall changes from **1/4 to 4/4**. That is a useful diagnostic, but four cases cannot establish English reliability.

For v6:

- **70/70 PASS-labelled cases passed**, and **5/5 CLARIFY-labelled cases clarified**.
- The combined **75/75** result obscures the small clarification denominator. The Wilson lower bound for **5/5** is only about **57%**.
- **21/38** unsupported cases abstained; **17/38** clarified; **0/38** passed.
- These are Gate outcomes. Generation was not built, so they are not measured customer-answer factual-error rates.
- V6 motivated Gate-2 and cannot independently validate it.

The reported contamination result is conditional on **37 eligible Gate-passed questions**, not all 113 questions. It is also a retrieval contamination measure, not a customer-answer correctness measure.

**Reporting discrepancy**

The neutral handoff calls the v4 values **0.868 and 0.966 EvidenceMRR**. The [GPU-1 result in MILESTONES.md](/data/Dexmart/rag/docs/MILESTONES.md:750) labels those values **EvidenceHit@6**.

The metric name should be reconciled before reuse. I did not open additional artifacts to resolve it, and I do not use those values as MRR evidence.

**Recommended Gate behavioral blind set: 240 cases**

Use **80 PASS, 80 CLARIFY, and 80 ABSTAIN cases**. Within each class, use **40 Traditional Chinese and 40 English cases**.

These are proposed minimum completed counts for this design, not approved requirements.

| Expected class | Proposed composition | Purpose |
|---|---|---|
| **PASS: 80** | 20 explicit product/alias; 20 natural short references or exclusions; 20 explicit multi-product comparisons; 20 protocol/identifier questions with numbers that are not product references | Protect answerable questions. Distinguish a comparison from ambiguity. Detect false rejection and routing mistakes. |
| **CLARIFY: 80** | 20 missing-product questions with direct wording; 20 paraphrased supported requests; 20 questions with genuinely unresolved product scope; 20 product-dependent requests with indirect or conditional support | Test whether useful clarification survives, especially where LLM-ANS may struggle to recognize support. |
| **ABSTAIN: 80** | 20 missing-product unsupported requests; 20 missing-product requests resembling supported facts; 20 named-product unsupported requests; 20 requests supported only for another product, revision, or condition, or supported only in part | Test the candidate’s target behavior and hard negatives that could still produce unsafe PASS decisions. |

Each 20-case group should contain 10 cases per language. These groups describe case properties. Writers must not select questions because they trigger a particular model output.

Do not add an ESCALATE adoption class while its implementation and approved evidence controls remain deferred.

**Why 80 per class**

This count follows from the intended limits of the claims:

- At **30/30** successes, the Wilson lower bound is about **89%**. Thirty cases cannot establish even 90% success under the approved two-sided rule.
- At **40/40**, the lower bound is about **91%**.
- At **80/80**, it is about **95%**.
- At **78/80**, it is about **91%**.
- At **72/80**, it is about **81%**, sufficient to clear an 80% target under that rule.

Eighty also permits useful bilingual and failure-type coverage. It does not make every 10-case subgroup statistically decisive.

This is a coarse adoption experiment, not proof of a rare-error rate. Even **0/240 errors** has a two-sided Wilson upper bound of about **1.6%**, assuming independent cases. It cannot establish the project’s 0.5% factual-error objective.

**Observed zero errors do not prove that the true error rate is zero.**

**What the blind test must establish before adoption**

I recommend the following pre-registered decision framework, subject to operator approval:

1. **A real classification benefit.**  
   Compare both policies on identical evidence and LLM-ANS outputs. Report corrected and worsened cases separately. Require a positive paired result on ABSTAIN correctness. An exact paired test is suitable; with no opposite changes, six improvements are the smallest count that clears a two-sided 5% McNemar test.

2. **Bounded clarification harm.**  
   A possible operational allowance is at most **2 newly lost correct clarifications among the 80 CLARIFY-labelled cases**, with a usable product hint in every changed response. This is a proposed service error budget, not a statistically proven acceptable rate. At **2/80**, the Wilson upper bound is about **8.7%**. The operator must approve this trade-off because the existing dev condition is stricter.

3. **No hidden expansion of the rule.**  
   Require **0/80 newly induced ABSTAIN outcomes on PASS-labelled cases**. Verify that the final PASS set is identical between policies. A change there means the implementation or inputs differ from the proposed rule.

4. **Separate absolute targets from incremental benefit.**  
   Report the existing 80% ABSTAIN and 95% answered objectives under D2. For the balanced 160-case PASS-plus-CLARIFY denominator, **158/160** clears a 95% Wilson lower-bound requirement; **157/160** does not. An inconclusive absolute target must remain inconclusive, even if the paired change helps. A milestone requiring that target cannot be called passed without an explicit operator decision.

5. **Separate Gate safety from answer safety.**  
   Report unsupported or ambiguous cases passed by the Gate as evidence-admission risks. Later, generated wrong-product facts, fabricated values, and fabricated citations each retain their approved zero-observed-failure gate. Gate-2 cannot establish those answer-level results before generation exists.

The error allowance is deliberately an operator decision. Statistics cannot decide how much lost clarification is worth avoiding a futile clarification.

**Blindness and independence**

The behavioral set should be written and verified without access to either system’s outputs or failure lists. Reusing PJI facts is allowed for behavior testing, but it does not create a fresh factual holdout.

Avoid translated duplicates and large families of near-identical templates. Report independent scenario-family counts. Wilson intervals assume independent observations; related variants need a family-level sensitivity analysis.

Fix quotas and labels before scoring. A shortfall is a shortfall, not permission to reduce the minimum after viewing performance.

Keep the CANopen/MIT factual blind set separate. Reserve it for a fully frozen generation or E2E configuration. Consuming it for lookup tuning and then calling it independent generation evidence would repeat the contamination problem.

All results remain **未經人工核對** under the accepted waiver.

**8. OPERATOR DECISIONS**

The following decisions remain necessary:

- Whether to replace the current “lose none of the 21 correct clarifications” condition with a nonzero service-error allowance.
- Whether to approve the proposed 240-case composition, minimum counts, and paired adoption criteria.
- Whether to approve Package-1 first, followed by separately measured lookup integration and the Gate blind comparison.
- How an inconclusive D2 result affects feature promotion. It must not silently become a pass.

No new decision is needed about local models, deployment, the factual holdout source, or the lack of engineering answer labels.

**9. NEXT RECOMMENDED MILESTONE**

**Package-1: define and validate the Evidence Package contract.**

The approved architecture already places this interface between retrieval/augmentation and generation. It deserves a milestone because it defines what downstream components may trust.

A minimal contract should contain:

- Schema version and configuration identity.
- Query, resolved entities, product scope, routing, and applied filters.
- Selected evidence with stable IDs, canonical content, document revision, source provenance, and honest page precision.
- Evidence kind: document retrieval or structured lookup.
- Selection and truncation records.
- Gate decision, reason, policy version, and the evidence view it assessed.
- Warnings, unresolved conflicts, and explicit “not checked” states.
- Audit diagnostics, kept separate from the model’s evidence payload.

Do not describe retrieval scores as calibrated confidence.

Evidence assembly selects the content; the Gate assesses that content; the final package records the decision; generation consumes the same content. A later truncation must not silently preserve an earlier approval.

Lookup rows should fit this contract without changing generation’s API. Their citations must resolve to original source evidence. Known conflicts should prevent unsupported claims; authority must not be inferred merely from a `lookup` label.

Package-1 should initially wrap the existing path without changing its evidence or decisions. Offline replay parity and subsequent live-path parity should be explicit checks.

**Sequence comparison**

| Sequence | Advantage | Main drawback |
|---|---|---|
| **Option 1: Gate-2 → Benchmark-8 → Package → Lookup → Generation** | Quickly tests a small rule | Gate evidence and call behavior may change during package and lookup integration. Early blind findings may not validate the later path. |
| **Option 2: Package → Lookup → Benchmark-8 / Gate-2 blind → Generation** | Stabilizes the evidence boundary before testing the Gate | Benchmark design must still start early. Lookup’s effect needs its own dev ablation before the Gate comparison. |
| **Recommended refinement of Option 2** | Separates benchmark preparation, component experiments, and blind scoring | Requires explicit freezes between those steps, but avoids unnecessary retesting. |

The recommended order is:

1. Draft the Benchmark-8 protocol and adoption rules now. Keep Gate-2 experimental.
2. Complete Package-1 with unchanged retrieval and Gate behavior.
3. Integrate Lookup-1 through that contract. Evaluate it separately on dev and complete D8.
4. Freeze the intended augmentation path. Recheck Gate-2 on dev, then run the paired behavioral blind comparison.
5. Evaluate generation in GEN-1 through GEN-4 using frozen packages.
6. Use the separately reserved factual blind set after the relevant generation/E2E configuration is frozen.

Benchmark preparation can proceed independently without exposing its contents to the implementation work.

The Evidence Package and a fixed context-selection rule are direct prerequisites for controlled generation evaluation. Structured claims and validation belong in the generation milestone. Lookup is an approved producer of authoritative evidence, but it is not technically necessary for every document-based generation experiment.

Gate-2 adoption is also not a prerequisite for generation development. If it fails its blind test, the frozen baseline remains available.

**Final recommendation**

1. **Gate-2:** **KEEP AS DEV CANDIDATE.** It improves classification on dev but has not demonstrated reduced high-severity risk and loses 1/21 previously correct clarifications.
2. **Next milestone:** **Package-1**, defining the Evidence Package and context-selection contract while preserving current behavior.
3. **Architectural position:** The formal output boundary of retrieval/augmentation and the sole evidence input to generation, binding selected evidence to provenance, scope, warnings, and its Gate decision.
4. **Benchmark-8 Gate blind set:** **240 cases: 80 PASS, 80 CLARIFY, 80 ABSTAIN; 40 per language within each class.** Include cross-product ambiguity, answerable controls, unsupported-but-similar evidence, and partial-support negatives. Keep factual evaluation separate.
5. **Freeze:** Corpus, retrieval, routing, LLM-ID/ANS, Gate fit, partial policy, selected context, response templates, and scoring rules. Compare Gate policies on identical inputs. Freeze packages for generation evaluation.
6. **Largest three risks:** Misreading LLM-ANS `no` as proof that clarification cannot help; generation receiving evidence different from what the Gate approved; and overstating conclusions from tuned, small, correlated, or agent-labelled benchmarks.
