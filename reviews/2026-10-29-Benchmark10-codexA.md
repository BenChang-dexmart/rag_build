# Benchmark-10 — Codex review A (spec rev 1)

- Date: 2026-10-29; model gpt-6-sol, effort high; draft reviews/drafts/2026-10-29-Benchmark10-spec-rev1.md

Raw output, unedited:

## VERDICT

**FAIL for freeze of rev 1.** The inventory and assigned fact approach is sound for building a fresh *manual long-tail* test. Several rules need correction before it can support the stated Generation-1 and Lookup-1 conclusions. This is a review of the draft at commit `727ece5`, not a review of an implemented set.

## ACCEPT

- Marking facts USED or UNUSED before writing addresses the demonstrated Benchmark-8 exhaustion. Assigning only UNUSED facts, keeping writers away from reference questions, and checking novelty again after writing are sensible controls.
- Keeping the 12 sealed factual rows unopened, and pooling them only after the new checks, preserves their blind status.
- Count reconciliation, matched reference IDs, canaries, a pilot, and a tooling lock address the observed Benchmark-8 failures.

## RISKS

- **Representativeness:** UNUSED facts will favor obscure attributes and table rows. No weight derived from manual size, inventory counts, or the existing dev set can turn this into a customer-traffic estimate. Report dev and long-tail results separately; the planned real-customer acceptance set remains the place to estimate traffic performance. The draft’s disclosure recognizes this, but its proposed absolute verdict still needs narrowing. [Draft items 8 and 19](/data/Dexmart/rag/reviews/drafts/2026-10-29-Benchmark10-spec-rev1.md:251)
- The proposed “recall” of prose extraction is agreement between two extractors over their union. Both can omit the same fact. Call it extraction agreement, and report inventory completeness as unknown unless independently audited. [Draft item 3(c)](/data/Dexmart/rag/reviews/drafts/2026-10-29-Benchmark10-spec-rev1.md:118)
- Ensure the reply scanner sits **before** any agent response reaches the main thread or its logs. Redacting a response after exposure cannot restore blindness. Include error and exception output in that boundary. [Draft item 6(g)](/data/Dexmart/rag/reviews/drafts/2026-10-29-Benchmark10-spec-rev1.md:205)

## REQUIRED CHANGES

These are recommendations for claude_2’s rev 2 under operator decision 16; they are not silently approved requirements.

1. **Separate the factual target from the traffic target.** Generation-1 currently assigns its ≥95% answered and ≤0.5% factual-error verdicts to the blind factual set. On this selected long-tail set, those verdicts describe long-tail performance only. A configuration could miss common customer questions while passing it, or fail obscure rows while serving common questions well. Label every such verdict by population and denominator; do not pool dev and blind results or present either as customer-traffic performance. State that the ≤0.5% target cannot be established at the planned size. [Generation-1 item 14](/data/Dexmart/rag/docs/MILESTONES.md:2192)

2. **Keep Lookup-1’s eligibility denominator in scope.** The draft places `in_lookup: false` facts from tables outside Lookup-1’s allow list into its blind coverage stratum. Lookup-1 can correctly return no row for one of these and be scored as a coverage miss. Keep those facts in F as a separately reported manual-coverage slice; calculate Lookup-1 ruling 8 and G1a positive-use floors on eligible, row-backed questions only. [Draft item 22](/data/Dexmart/rag/reviews/drafts/2026-10-29-Benchmark10-spec-rev1.md:453)

3. **Reconcile against the frozen assignments, not the ledger alone.** A missing writer slot can vanish before its first ledger entry while `rows in = kept + dropped + flagged` still balances. Require exactly one traceable terminal disposition for every H2 assigned slot and every reserve replacement; compare those IDs and counts independently with the draft files and final merge manifest. [Draft items 6(e) and 8](/data/Dexmart/rag/reviews/drafts/2026-10-29-Benchmark10-spec-rev1.md:198)

4. **Preserve applicability when lookup values coincide.** Item 3(a) removes the condition whenever rows for a key share a value. If the key exists only for some families, that would turn a limited fact into an apparently universal one and mislabel a condition probe. Retain the applicability scope even when values match, and make the gold answer qualify that scope. [Draft item 3(a)](/data/Dexmart/rag/reviews/drafts/2026-10-29-Benchmark10-spec-rev1.md:105)

5. **Do not recommend Gate-2 from three eligible cases.** `E = 3`, `B = 3`, `L = 0`, `N13 = 0` currently yields “met.” That is a valid count calculation but very thin evidence for adoption. Pre-register a meaningful minimum eligible denominator for a *recommendation*, or label a count-rule pass below it “uncertain” and leave Gate-2 off. Keep the paired calculation and the no-top-up rule. [Draft item 17](/data/Dexmart/rag/reviews/drafts/2026-10-29-Benchmark10-spec-rev1.md:371)

## OPTIONAL EXPERIMENTS

On a seeded sample of sections, have an independent auditor look specifically for checkable facts absent from the inventory. This tests shared extractor omissions; it need not become another writing round.

## DO NOT CHANGE

Keep the old sealed files unopened and unchanged, the no-system-output selection rule, the single blind scoring pass, and the existing frozen pipeline and prompts until the Generation-1 freeze permits scoring.

## METRIC / BENCHMARK REVIEW

F ≥100 is a reasonable minimum for detecting a large answered-rate miss, but it cannot establish ≤0.5% factual error: even 0/100 has a two-sided Wilson upper bound near 3.7%. The small Gate class minima support descriptive counts, not precise class rates. Clarify that “report-only below minimum n” **never waives the zero-tolerance response to an observed severe error**, at any denominator. Report numerator, denominator, nominal interval, class, language, and source stratum. [Draft item 7](/data/Dexmart/rag/reviews/drafts/2026-10-29-Benchmark10-spec-rev1.md:209)

## OPERATOR DECISIONS

None needed to revise this draft under [decision 16](/data/Dexmart/rag/docs/COLLABORATION.md:190). Final acceptance and any actual deployment remain with the operator.

## NEXT RECOMMENDED STEP

Have claude_2 revise the five rules above and run the planned fault-finder review **before H1 or any extraction run**.
