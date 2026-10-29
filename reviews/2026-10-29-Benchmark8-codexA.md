# Benchmark-8 spec draft rev 1 — Codex review A

- Stage: Benchmark-8; review type: A (spec draft, before freeze)
- Model / effort: gpt-6-astra (Codex CLI 0.158.0), high; read-only
- Date: 2026-10-29; repository commit: f902f65

## Handoff (verbatim)

You are the read-only Architecture & Evaluation Adviser defined in docs/ADVISER.md (read it and docs/COLLABORATION.md first). Do not edit, write, or commit anything. Do not open eval/holdout_v3.jsonl, eval/holdout_v4.jsonl, eval/holdout_v6.jsonl, index/gpu-sealed*, or /home/ben/dexmart-rag-sealed/. Do not print dev question texts. Answer in COLLABORATION §4 format.

## GPT HANDOFF

Stage: Benchmark-8 (Codex review A: spec draft, before freeze)

Objective: two sealed blind sets written by document-only agents: (A) a Gate behavioural set (~160, four classes) that judges Gate-2 adoption and Gate behaviour; (B) a CANopen/MIT factual set (~150, ~20 lookup-style) for Generation-1 GEN-1..4.

Approved requirements: docs/PIPELINE.md §八 items 6–17 and 10a (operator 2026-10-29), §三 「操作員 2026-10-29 追加」 1–4, §七 D2/D3; docs/PROCESS-ISSUES.md §六 #1 (B1); docs/COLLABORATION.md §6, decisions 5, 7, 8; precedent specs in docs/MILESTONES.md Benchmark-3/4/5 sections.

Spec draft: /data/tmp/claude-1000/-data-Dexmart-rag/df4e50a7-2a0f-426c-ae92-5a8d78e39878/scratchpad/benchmark8-spec.md (read in full). Drafted by a Claude subagent; not yet reviewed.

Known discrepancies flagged by the drafter (unresolved): D-a PIPELINE 追加 3 says Gate behaviour questions are exempt from the same-fact check, §八 10a says they must not repeat facts dev/old holdouts asked. D-b PIPELINE §五 table and MILESTONES LLM-1 acceptance note (line ~857) name the chat-bot head-to-head set as Gate-2's final judge; §八 3/12–16 make Benchmark-8 part A the judge.

Drafter's open operator decisions O1–O8 and own numeric choices P1–P8 are listed in the draft.

Questions for GPT:
1. Can part A, as specified, actually decide the Gate-2 rule (loss ≤2 CLARIFY→ABSTAIN, 0 new PASS→ABSTAIN, gain ≥ loss+3) — i.e. will enough ABSTAIN-labelled questions plausibly reach base CLARIFY for the gain to be measurable, without the spec being tuned to Gate-2 (writers never see outputs)?
2. Leakage / independence risks in the writing and sealing process, including that the main thread designed Gate-2 knowing the generic "the drive" failure pattern and then imposed an ABSTAIN floor of ≥12 generic questions.
3. Are minimum n, Wilson usage, and the factual-error target (≤0.5 % unprovable at n≈150) handled honestly?
4. Which of O1–O8 / P1–P8 are genuine operator decisions versus technical choices claude_2 should settle?

Repository commit: f902f65

## Codex output (verbatim, progress lines removed)

## ACCEPT

- Separate behavioural and factual sets serve different evaluation purposes.
- Gate-2 adoption uses **paired counts**, not Wilson intervals. Grouping by gold label correctly includes ABSTAIN-labelled traps.
- The proposed incremental loss definition is appropriate. Existing baseline errors remain visible in the confusion matrix.
- Writers do not need to see system outputs. Document-grounded questions, independent verification, fixed quotas and a committed brief are a sound basis for a targeted blind test.
- No supplementation after scoring, Gate-2 remaining off when evidence is insufficient, and operator approval before adoption match the approved policy.
- The factual-error limitation is correctly disclosed: **0/150 errors has a two-sided 95% Wilson upper bound of approximately 2.50%, not 0.5%.**
- Human-label limitations and deferred ESCALATE coverage are accepted constraints, not reasons to reopen settled decisions.

## RISKS

**1. Enough ABSTAIN questions does not imply enough gain opportunities.**

The actual Gate requires no recognised product and at least two product identities among the retrieved top six before `_multi` produces CLARIFY. LLM-ANS is considered afterward. See [retrieve.py](/data/Dexmart/rag/retrieve.py:1885).

For gold ABSTAIN questions, define:

- `E`: baseline CLARIFY.
- `B`: those same questions with a valid ANS verdict of `no`, which Gate-2 converts to ABSTAIN.

Then `B ≤ E`. Adoption needs at least **3, 4 or 5 gains**, for losses of 0, 1 or 2 respectively.

A generic unsupported question can retrieve only protocol material and already become ABSTAIN. A correctly recognised named-product trap normally cannot trigger `_multi`. Neither contributes a gain.

The generic floor makes gains **plausible**, but supplies no defensible estimate of `E` or `B`. As an illustration only, if each of 12 independent questions had a 20% chance of producing a gain, the probability of at least three gains would be about 44%, even before losses. That probability is not an estimate for this benchmark.

**Recommendation:** retain the approved design and accept possible uncertainty. Do not select, replace or retain questions based on baseline CLARIFY or ANS outputs.

**2. Part A is blind at the question level, but its sampling design is informed by known failures.**

The main thread knew the generic-drive failure pattern before the ≥12 quota was imposed. Hiding that history from writers does not erase it.

This is legitimate for an explicitly targeted behavioural test. Describe it as **fresh, unseen questions drawn from a failure-informed design**. It is not a representative sample of customer traffic, and its aggregate gain cannot estimate production benefit.

The approved floor need not change. However, the actual retained generic count matters: item 14 plans more than the minimum, and absolute gain counts depend on that allocation.

**3. Wilson calculations are correct; “minimum n” is easy to overinterpret.**

P7 gives an **arithmetic feasibility floor**, not a power calculation or assurance of adequate precision. Under the stated Wilson rule:

| Target | Denominator | Successes needed |
|---|---:|---:|
| CLARIFY recall ≥90% | 40 | 40 |
| ABSTAIN recall ≥80% | 50 | 46 |
| Recall ≥80% | 20 | 20 |
| Answered ≥95% | 110 | 109 |
| Answered ≥95% | 150 | 148 |

Thus an optional 90% CLARIFY acceptance gate would reject confident attainment after just one miss, although Gate-2’s approved count rule permits two incremental losses. These are different decisions and must not silently become one combined adoption rule.

Questions sharing sections, attributes or writing templates also have correlated errors. Wilson intervals should remain the approved calculation, but be described as nominal intervals for this constructed sample—not proof of customer-population performance.

**4. Gate risk is not an observed customer-facing factual error.**

Item 18 can identify unsafe Gate permissions and forbidden-product evidence exposure. It cannot establish that a generated answer actually used the wrong product or fabricated a value. Conversely, valid citation IDs and matching numeric tokens do not prove factual correctness: a value can belong to the wrong attribute, condition or table row.

## REQUIRED CHANGES

These are recommendations to block **spec freeze** until addressed; they are not approved requirements.

**R1 — Resolve the governing policies and make novelty checks match them.**

- **Issue:** D-a and D-b remain contradictory. Further, item 5’s comparison classes can miss repeated facts across gold labels.
- **Failure scenario:** a new product-unspecified CLARIFY question relies on an attribute already tested by an answerable dev question. Comparing CLARIFY only against ambiguous questions misses it.
- **Smallest correction:** record the operator’s reconciliation of D-a/D-b and the old-set inventory. If §八.10a governs, check the underlying facts across labels; changing answerability must not automatically establish novelty. Retain distinct rules for behavioural topic repetition and factual repetition.
- Any substantive rewrite after the same-fact pass must go through novelty and duplicate checks again. Blind re-verification alone does not preserve those properties.

**R2 — Define the lifetime of part A before promising it as GEN-4 evidence.**

- **Issue:** O7 proposes using A for generation policy after its Gate scoring, without controlling intervening development.
- **Failure scenario:** Gate results reveal weak partial-product handling; generation policy is adjusted; the same A questions then appear in a supposedly independent GEN-4 result.
- **Smallest correction:** either freeze the generation policy, prompts, scoring rubric and intended A endpoints before A’s first result is revealed, or explicitly treat subsequent A use as regression evidence. A later independent GEN-4 claim would need fresh behavioural questions.
- The approved Lookup-1 recheck is a compatibility/regression check. It must not become another opportunity to retune Gate-2 and reclaim blind adoption evidence.

**R3 — Make paired execution and outcome classification explicit.**

- **Issue:** “Same frozen pipeline” does not explicitly require identical inference artifacts, and the uncertainty condition lacks precedence over hard failures.
- **Failure scenario:** separate off/on inference calls change ANS outputs, falsely attributing a difference to Gate-2; or `L > 2` is obscured by simultaneously insufficient opportunities.
- **Smallest correction:** carry forward the already-approved [Package-1 contract](/data/Dexmart/rag/docs/MILESTONES.md:952): produce ANS outputs for every question with hits, then derive both configurations from the **same routing, ordered evidence and stored outputs**.
- Define results in this order: hard loss/PASS-regression violation → rule not met; otherwise insufficient opportunities → uncertain; otherwise apply `B ≥ L+3`.
- Preserve `N13` as **gold PASS, baseline not ABSTAIN, final ABSTAIN**. Restricting it to baseline PASS would miss the relevant gold-PASS/baseline-CLARIFY regressions.
- Spell out the inherited answered numerator: gold PASS predicted PASS **plus** gold CLARIFY predicted CLARIFY, divided by those two gold populations. It is not simply “any non-abstention.”

**R4 — Close the information-boundary gaps in the writing specification.**

- **Issue:** file-reading restrictions alone do not specify what agents inherit, and a template hash does not bind all effective writing instructions.
- **Failure scenario:** a writer inherits the main thread’s failure analysis; a verifier receives class-revealing batch instructions; or a replacement writer sees old questions through duplicate-check feedback.
- **Smallest correction:** specify fresh writer/verifier contexts, permitted inputs by role, and no inherited implementation conversation. Verifiers receive the question and corpus without proposed labels, answers or class quotas. Old-set access belongs to isolated comparison agents, not writers.
- Bind the effective briefs and generation plan, including changes, before their corresponding writing runs. Keep content-bearing artifacts sealed and expose only safe templates, hashes and counts to the implementing thread.
- Extend 「未經人工核對」 to part A reports as well as part B.

## OPTIONAL EXPERIMENTS

- Before scoring, calculate gain feasibility over several **assumed** eligibility and ANS-success rates. This illustrates uncertainty without inspecting or selecting sealed questions.
- Report distinct attribute/fact families alongside question counts. For generic questions, normalize families across documents so changing an arbitrary `doc_id` does not disguise repeated topics.
- Treat the Jaccard threshold as a flagging aid only. Semantic and cross-language duplicate checks remain necessary.

None requires enlarging the benchmark or changing Gate-2.

## DO NOT CHANGE

- Gate-2’s approved `L ≤ 2`, `N13 = 0`, `B ≥ L+3` rule or default-off status.
- The ≥15 partial-product CLARIFY and ≥12 generic ABSTAIN floors without operator approval.
- Retrieval, routing, prompts, thresholds, corpus and evidence within the paired experiment.
- CANopen/MIT-only factual scope, canonical evidence, or the human-review waiver.
- Questions after observing performance; no outcome-driven top-up.
- The distinction between this stage and final customer-based acceptance.

## OPERATOR DECISIONS

| Item | Who should settle it? |
|---|---|
| **O1** | **Operator reconciliation.** Recommend §八.10a governs, with an explicit definition of repeated facts versus behavioural topics. Do not silently weaken it because quotas become difficult. |
| **O2** | **Ratify the documented supersession.** §八 already identifies A as the judge. This is documentation reconciliation, not a fresh choice between two experiments. |
| **O3** | **Operator:** old-set coverage and permission for isolated comparison agents. Part B’s old-holdout policy is genuinely unresolved. |
| **O4** | **Operator:** these are additional acceptance criteria. Recommend descriptive reporting unless separately adopted; they must not silently override the Gate-2 count rule. |
| **O5** | **Operator only for waiving hard floors.** Ordinary shortfalls from approximate plans can follow the approved technical procedure. Current items 12 and 14 disagree on whether a floor shortfall blocks sealing. |
| **O6** | **Already settled:** no available human checking; apply D3 and disclose it. Do not reopen a mandatory 30-question review without new grounds. |
| **O7** | **Operator:** whether independent non-PASS generation-policy evidence is required and how it is supplied. Resolve R2 before approving reuse of A. |
| **O8** | **Mostly settled by D2.** At this size the target cannot be established. Funding a larger future set or relaxing acceptance is an operator decision; the arithmetic is not. |

For the numerical proposals:

| Proposal | Disposition |
|---|---|
| **P1** | Claude technical choice for approximate class balance; preserve explicit subgroup floors. |
| **P2** | Claude technical allocation, fixed before writing/scoring. Report retained gold-label counts. |
| **P3** | Claude technical choice; normalize unsupported-topic families rather than relying on arbitrary document labels. |
| **P4** | Claude technical allocation, including the additional `doc_form` quota; disclose shortages. |
| **P5** | Claude technical flagging threshold; not the sole duplicate criterion. |
| **P6** | Claude technical batching and spare implementation. Waiving operator floors belongs to O5. |
| **P7** | Claude calculates feasibility floors. A desired power/precision guarantee would require a separately approved objective. |
| **P8** | Claude should use the proposed paired, incremental definition. An absolute cap on all final CLARIFY→ABSTAIN errors would be a different acceptance policy. |

For O8, keep two statements separate: **“report-only because below the prespecified minimum”** and **“the interval does not establish ≤0.5%.”** Neither permits declaring the target met. Define the factual-error denominator in Generation-1 before scoring; abstentions must not dilute an error rate described as being “among answers.”

## NEXT RECOMMENDED STEP

Claude should produce rev 2 addressing R1–R4 and submit the compact policy decisions above for operator resolution. Then freeze the writing plan and briefs and generate the sets.

An inconclusive Gate-2 result is an allowed outcome. The specification should preserve that possibility, not engineer it away.
exit 0
