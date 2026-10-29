# Generation-1 — Codex review A2 (spec rev 3)

- Date: 2026-10-29; model gpt-6-sol, effort high; draft reviews/drafts/2026-10-29-Generation1-spec-rev3.md

Raw output, unedited:

## VERDICT — FAIL for freeze

Rev 3 closes the early blind-result exposure, but three review A changes remain partial. The corrections below are small and can be made before freeze part 1; no sealed scoring is needed.

| Review A change | Status | Reason |
|---|---|---|
| 1. Common dev denominator and fair comparison | **PARTIAL** | S1 now uses the same 469 gold-PASS questions and counts nonanswers as failures. S2 still excludes errors on questions answered by only one configuration. A cheaper build could add incorrect, non-severe answers on questions REF leaves unanswered and pass S2. |
| 2. Severe errors independent of REF | **RESOLVED** | S3 and the later recommendation gate require zero confirmed customer-visible H1–H3 regardless of REF’s count. Disputed severe labels remain a risk, noted below. |
| 3. Claim support | **PARTIAL** | Citations and body quotes are required, but one shared attribute term and numeric-only condition checks do not establish that the row supports the claimed attribute or qualification. The default template copies the model’s `claim.text`, which can contain unchecked prose. |
| 4. Blind-set openings and G1a feasibility | **PARTIAL** | Part A stays hidden until freeze part 2; Benchmark-9’s brief and plan are committed before boot 1; p3 exposes completion counts only. The I-COND floor, however, requires only rows to exist. Those questions could all fail to reach `final PASS`, leaving G1a’s qualification behavior untested. |

## ACCEPT

The G0 headline correctly keeps lookup rows out while Lookup-1 is not DEV ACCEPTED. The fixed dev denominator, REF anchor, explicit exploratory label, separate Gate and customer-safety measures, and delayed reveal of part A are sound.

## RISKS

- **Cheapest-first screen:** It is a reasonable cost-oriented *exploratory* rule, not evidence of simultaneous statistical non-inferiority. The allowed S1 loss is two percentage points, about nine of 469 questions. Report that trade-off beside the pick.
- **Template default:** It avoids a second rendering call, but copying `claim.text` does not make the output deterministic in its factual content.
- **Judge reuse:** Item 13 shares labels for identical reply text across configurations. If their claims or cited evidence differ, faithfulness and citation correctness can differ too. A disputed H label also currently drops out of the “confirmed H” gate without expert resolution.
- **Lookup adoption:** [Lookup-1 item 18(g)](/data/Dexmart/rag/docs/MILESTONES.md:1790) makes DEV ACCEPTED a distinct step. The recorded result is 64/66, Wilson [0.8961, 0.9917], **uncertain** against 0.90; its result section is still pending. Rev 3 should not silently turn a successful G1a experiment into deployment of an unaccepted lookup path.
- **Part A timing:** Keeping it hidden preserves the blind check. It delays the Gate-2 recommendation, which is an operational cost rather than a validity defect.

## REQUIRED CHANGES

1. **Count asymmetric factual errors in S2.** A candidate that answers incorrectly where REF abstains must not escape the comparison. Compare erroneous-answer counts on the common 469 questions, showing answered-by-both and one-sided answers separately; retain S1 for coverage.

2. **Constrain text that the template emits.** A row about one attribute could pass the current shared-term check for a different attribute, and an unsupported verbal condition could pass its numeric-only check. Require the attribute and applicable condition to be supported by the cited body row or span, and build R5 from those checked fields. Permit free `claim.text` only where its assertions receive a support check.

3. **Make G1a condition probes executable.** Require the I-COND floor to consist of `final PASS` cases with G1a-authorized lookup claims; otherwise return **uncertain**, not “met.” Reconcile any proposed deployment with Lookup-1’s still-uncertain DEV ACCEPTED status and the D8 spot check.

4. **Preserve judge context and unresolved severe flags.** Reuse a label only when question, reply, claims, and cited evidence are identical. Treat a disputed H1–H3 flag as unresolved for recommendation until the specified expert audit resolves it; report both judge counts.

## OPTIONAL EXPERIMENTS

Keep the planned template-versus-model comparison on identical verified claims. Report whether either adds unsupported prose and its measured latency; do not use that dev comparison as independent release evidence.

## DO NOT CHANGE

Keep retrieval, Gate fit, Package-1 bindings, Lookup-1 records, and sealed questions frozen. Reveal part A, part B, and Benchmark-9 only after freeze part 2. Do not revise prompts or re-pick from their results.

## METRIC / BENCHMARK REVIEW

The 469-question dev comparison and 452/469 upstream PASS ceiling are stated clearly. About 150 factual blind questions cannot establish a ≤0.5% error rate; roughly 765 error-free **answered** cases are needed for the specified two-sided Wilson rule. Zero observed severe errors is a count gate, not proof of zero underlying risk. Benchmark-9’s failure-informed design is disclosed.

The handoff names commit `09e467e`; the inspected working HEAD is `84f860b`, which adds the rev 3 draft. This review is of that draft, not an implemented Generation-1 result.

## OPERATOR DECISIONS

The existing H-5 expert audit and H-6 decision on whether ≤0.5% is a release gate remain open. Until then, the evidence supports an internal, staff-reviewed candidate only.

## NEXT RECOMMENDED STEP

Make the four targeted spec corrections, then freeze part 1 and proceed with implementation review.
