# Generation-1 — Codex review A (spec rev 2)

- Date: 2026-10-29; model gpt-6-sol, effort high; repo commit 7edf908; draft reviews/drafts/2026-10-29-Generation1-spec-rev2.md (sha256 5732e42e29dd6f28dbc485caa09d5d36f2032acc211835821acb9c2e5bcb9002)

Raw output, unedited:

## ACCEPT

The Evidence Package → structured claims → checks → customer text design is sound. Freezing retrieval for generator comparisons, keeping Gate-2 as a recommendation, and scoring each hardware build on its own packages are appropriate. The draft also correctly states that about 150 factual questions cannot establish a ≤0.5% error rate.

**Verdict: do not freeze rev 2 yet.** The corrections below are small enough for a rev 3 review.

## RISKS

- **The dev pick is optimistic.** Prompts are revised on dev, several configurations compete, and the cheapest passing configuration is selected. A one-sided 95% interval per configuration does not account for that selection. The four required endpoints form a joint test; the multiplicity concern is primarily across configurations. The +1 percentage point factual-error margin also permits a material loss against a ≤0.5% absolute target.
- **C1–C7 cannot establish factual faithfulness.** A token can appear in cited evidence while belonging to another attribute, row, condition, or product. Negation and unsupported prose can pass. A second rendering call can add prose that the numeric-token render check misses. Rewrite-once only helps when a check detects the error.
- **The judges are useful for comparison, but not independent ground truth.** Two Claude models and a Claude adjudicator can share the same mistake. Agreement and κ measure consistency, especially poorly for rare severe errors. The dev-only chat-bot comparison has an additional tuning advantage for the local system.

## REQUIRED CHANGES

1. **Use a common denominator for the dev pick.** Item 20 compares correctness among questions reaching `final PASS` on each configuration’s own packages. A build that withholds a difficult answer can improve that conditional rate. Compare end-to-end correctness on the same 469 gold-PASS dev questions, counting nonanswers as failures; report conditional correctness separately. For factual-error differences, preserve matched question pairs and state how differing answer denominators are handled. If “non-inferior” is an inferential claim across several candidates, use simultaneous bounds or a fixed, pre-registered testing order. Otherwise label the dev rule an exploratory screen.

2. **Do not let reference errors satisfy the severe-error gate.** Item 20 allows H1–H3 counts up to REF’s count. If REF has one fabricated value, a cheaper build with one can pass. Require zero confirmed customer-visible H1–H3 for a recommended configuration on the evaluated sets; keep REF as the comparison anchor even if it fails.

3. **Tighten claim support before relying on C1–C7.** A nonnumeric statement with an empty citation list can satisfy the stated subset check. Require at least one citation per claim. For value claims, check the value, unit, attribute, and applicable condition against one cited body span or table row; metadata headings must not supply the value. Make lookup qualifications refer to structured row context, since merely putting a section name in `condition` does not establish applicability. Continue to report semantic support as judge-assessed, not deterministically proven.

4. **Close the blind-set openings.** Part A can be scored after boot 1 while generation prompts may still change. Keep its results hidden until Generation-1 freeze part 2, or freeze the generation prompts and checks before revealing it. Commit Benchmark-9’s brief and plan before any part A result is revealed, including when Benchmark-9 is late. Restrict p3 status and failure output to completion counts; partial sealed outcomes must not guide revisions. In item 15, the G1a feasibility test uses “fewer than 5 **and** fewer than 8”: one empty safety set can therefore pass feasibility. Require adequate negative probes and positive lookup use separately, and require an actual measured benefit before adopting G1a.

## OPTIONAL EXPERIMENTS

Run the template renderer beside the second model call on the same frozen dev packages. Compare correctness, unsupported prose, D9 abstentions, and latency. Treat CPU and D-proxy latency as labelled estimates of deployment behaviour; confirm the chosen machine before a production recommendation.

## DO NOT CHANGE

Keep the existing retrieval, Gate fit, Package-1 bindings, Lookup-1 restrictions, and sealed questions frozen. Part A is used once for Gate-2, then as regression data. Do not re-pick or revise prompts from part B or Benchmark-9 outcomes. Preserve the separate Gate-correctness and customer-safety reports.

## OPERATOR DECISIONS

D3 permits this stage to proceed without human labels, with 「未經人工核對」 on every report. It does **not** make LLM judging sufficient for an external go-live recommendation. I would seek an early expert audit of at least 30 stratified answers, plus every flagged severe error and judge disagreement, to check judge calibration. That sample cannot validate ≤0.5%.

The approved final acceptance calls for at least 600 real questions checked by engineering. Even 600 error-free *answered* cases cannot meet the project’s two-sided Wilson ≤0.5% rule; that requires about 765 answered cases with zero errors. The operator must decide whether that statistical rule is a release gate or whether the target remains an aspiration supported by broader operational evidence. Until then, the stage can support an internal, staff-reviewed candidate, not an autonomous external release recommendation.

## NEXT RECOMMENDED STEP

Revise items 6, 15–17, 20–21 and the freeze schedule, then return rev 3 for the pre-freeze review. No sealed scoring is needed for those corrections.
