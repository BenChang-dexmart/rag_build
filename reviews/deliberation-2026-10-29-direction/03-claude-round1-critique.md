# Deliberation 1 · Round 1 · Claude critique of Codex Round 0

stage/issue: direction after LLM-1 · role: Claude (claude_2) · review type: critique · model: claude-opus-5-5 · reasoning effort: session default · date 2026-10-29 · repository commit cd5edbf · written before reading Codex's Round 1 critique of Claude.

## Codex facts checked by Claude
- v4 metric name: Codex is right. MILESTONES:750 labels 0.868 / 0.966 as EH6 (EvidenceHit@6); the neutral handoff called them EvidenceMRR. Handoff error by Claude; the values are not MRR evidence.
- English ABSTAIN 1/4 → 4/4: confirmed. `LLM1.json` d_abstain by_language en n 4, rate 0.25; the four en ABSTAIN-labelled dev ids (ho6-020, ho6-059, ho6-110, ho6-135) all have LLM-ANS "no". All three Gate-2 gains are English.

## Findings on Codex's proposal

1. RISK — the all-English gain changes what Gate-2 is. Codex reports it as a diagnostic only. If every dev gain is English, the CLARIFY-on-unsupported pattern may be a language-specific routing or product-detection gap (English questions not naming a product, or English evidence spreading over several products), not a general property. Gate-2 would then be a patch over a root cause in routing. Failure scenario: Gate-2 is adopted, the English routing gap stays, and on English answerable questions the same gap produces CLARIFY where a PASS was possible (Gate-2 cannot fix that). Correction: before or alongside the blind set, a dev root-cause check of the English CLARIFY outcomes (route, products in top 6) — no new data needed; and the blind set must report the paired result per language (Codex's 40/40 split already allows it).

2. RISK — 240 cases sized as if independent. Codex notes correlated families but sizes by cases. The behavioural PJI cases rest on about 41 PJI sections; 80 CLARIFY and 80 ABSTAIN cases will reuse the same sections and phrasing families. Benchmark-7 asked for 190 and kept 113 (compare 1 of ~20 asked, none 5 of ~20), so large quotas on exhausted documents have produced shortfalls before. Failure scenario: writers deliver, say, 45 genuine CLARIFY families padded with near-variants; Wilson intervals look tight but the effective n is half; or the quota is missed and the test is inconclusive. Correction: cap cases per source section per class (e.g. 2), report family counts, and state the judged claim on families; set the case quota from what the cap allows rather than from the interval alone.

3. RISK — the McNemar requirement (≥ 6 improvements with no opposite changes) depends on system behaviour the writers must not see. Discordant pairs exist only where the baseline Gate says CLARIFY and LLM-ANS says "no". On dev that happened 3 times in 32 unsupported questions; on v6 17 in 38. Writers are blind to outputs, so the count is uncontrolled. Failure scenario: a sound rule yields 4 improvements and 0 losses and is declared "no benefit". Correction: pre-register the paired transitions as the primary report, with an operator-set minimum count of improvements; an underpowered result is "inconclusive", not "fail".

4. RISK (ordering) — Codex puts Lookup-1 and its freeze before the Gate blind comparison. Gate-2 acts only on multi-product CLARIFY rows (PJI product-dependent questions); Lookup-1 covers CANopen parameter / object tables. The inputs are almost disjoint. Failure scenario: Gate-2's blind decision waits for lookup extraction and the D8 operator check for no validity gain. Correction: run the Gate blind comparison after Package-1 with lookup off; pre-register an overlap check — if Lookup-1 later changes the Gate inputs of any blind case, re-score only those cases.

5. OPTIONAL — "Gate assesses the exact evidence view passed to generation" (Codex risk 3) is right, but it implies the current Gate (fitted on the top-6 retrieval view, LLM-ANS on its own chunk set) must be re-evaluated whenever context selection differs from top 6. Codex also wants Package-1 to preserve current behaviour. Both hold only if Package-1 v1 fixes the selected view = the Gate's top-6 view. State that explicitly; any later selection change is a separate measured change with a Gate re-check.

6. OPTIONAL — ABSTAIN group "supported only for another product, revision, or condition": the corpus has one current revision per document, so revision-confusion cases cannot be written truthfully. Drop "revision" or mark it not applicable.

7. Agreement noted (not findings): KEEP AS DEV CANDIDATE; Package-1 next; the 1/21 loss conflicts with the LLM-1 acceptance and needs an operator decision; PASS set identical between policies; inconclusive stays inconclusive; factual CANopen/MIT set kept separate for frozen generation/E2E.

## Where Claude's Round 0 was weaker after reading Codex
- Claude did not stratify the blind set by language; the English signal makes it necessary.
- Claude treated "≤ 2 losses" as a proposal without flagging that the approved LLM-1 acceptance says none of the 21 may be lost; Codex is right that this is an explicit operator decision.
- Claude's G2 ≥ 40 / G1 ≥ 40 sizes support only about 0.91 at all-correct; Codex's per-class reasoning is more explicit, even if Claude still prefers a family cap over a raw 80.
- Claude's handoff mislabelled the v4 metric.

## Remaining disagreements (one line each)
- Blind set size: Codex 240 by cases (80 per class); Claude about 150 with a per-section family cap, sized by families.
- Gate blind timing: Codex after Lookup-1 freeze; Claude after Package-1 with lookup off plus an overlap re-check.
- Adoption statistic: Codex requires a significant paired result (≥ 6 improvements); Claude prefers an operator-set minimum count with "inconclusive" when underpowered.
