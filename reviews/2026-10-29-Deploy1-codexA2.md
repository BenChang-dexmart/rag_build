# Deploy-1 — Codex review A2 (spec rev 3)

- Date: 2026-10-29; model gpt-6-sol, effort high; draft reviews/drafts/2026-10-29-Deploy1-spec-rev3.md

Raw output, unedited:

## VERDICT — FAIL for spec freeze

Rev 3 makes substantial progress, but three of the four prior required changes remain partial. These are specification contradictions, not observed implementation failures. They need small corrections before freezing the spec and building 1a.

| Review A change | Status | Reason |
|---|---|---|
| RC1 — AI-facing report boundary | **PARTIAL** | The allowlist and OS boundary are useful. But the export’s bucket rules do not prevent a new row or a count crossing a bucket boundary from revealing one request. Item 36 also puts exact `k / n` sample results into an export that item 21b permits to contain bucketed counts only. |
| RC2 — tier isolation claim | **RESOLVED** | Rev 3 approves only L3 for real serving, explicitly leaves lower-tier isolation unproven, and lists prerequisites before another tier can be enabled. |
| RC3 — log integrity and deletion | **PARTIAL** | The detection window and O2 gate are clear. As written, `dexrag-anchor` cannot read logs inside a `dexrag`-owned 0700 state root. The redaction verifier accepts a changed record whenever a redaction record names it, without specifying how unchanged fields are verified; the procedure also does not cover an active day or all retained text stores. |
| RC4 — meaningful 1b decision | **PARTIAL** | The human sample and search-only acceptance label address the main concern. But attempted requests can be counted twice, and the spec both forbids logging outside the service window and requires `outside_hours` records and counts. |

## ACCEPT

The L3-only serving boundary, separate answer-mode acceptance, human review of search results, and O2 decision before real-name logging are sound. The revised pilot can support a **search-mode local operations** decision once its counting rules are consistent.

## RISKS

- Linux user separation can protect raw logs from agents running as `ben` **if** the services actually run as `dexrag` and `ben` has no sudo, group, credential, or service path that exposes them. An EACCES check alone does not establish all of that. O7 remains a prerequisite for real data. [Spec items 2, 22 and 33](</data/Dexmart/rag/reviews/drafts/2026-10-29-Deploy1-spec-rev3.md:79>).
- The synthetic tier test forbids a higher-tier string in a user’s own history even when the user typed that string in the question. Test server-supplied content separately from the user’s input. [Spec item 32](</data/Dexmart/rag/reviews/drafts/2026-10-29-Deploy1-spec-rev3.md:354>).
- “Differencing-safe” is stronger than the deterministic bucket scheme demonstrates. A three-month canary fixture cannot prove that all row-creation and bucket-boundary cases are hidden. [Spec items 21b and 33(g2)](</data/Dexmart/rag/reviews/drafts/2026-10-29-Deploy1-spec-rev3.md:264>).

## REQUIRED CHANGES

1. **Make the AI export contract consistent.** A lone request can create a section row or change `&lt;5` to `5–9`; exact pilot sample counts also conflict with the export allowlist. Define when rows are omitted, test zero-to-one and bucket-boundary changes, and specify where the exact pilot review counts go. Narrow the “differencing-safe” claim to what those rules establish. [Spec items 21b, 33(g2), 36](</data/Dexmart/rag/reviews/drafts/2026-10-29-Deploy1-spec-rev3.md:264>).

2. **Make anchoring and redaction executable and verifiable.** Specify a read-only digest handoff or narrowly scoped access for `dexrag-anchor`; test it under the stated OS permissions. During redaction, require a field-by-field check that only approved fields changed before the old file is removed, and define handling for active files and the other retained text stores. Describe day closure as crash-recoverable rather than atomic across five operations. O2 may remain an operator decision before 1b. [Spec items 16 and 20](</data/Dexmart/rag/reviews/drafts/2026-10-29-Deploy1-spec-rev3.md:182>).

3. **Use one request-counting rule.** Count each `request_id` once as an attempt. Decide whether an outside-hours request produces a minimal outcome record or is excluded, then align items 2, 33 and 36. This is necessary for the 1b reliability denominator and status report. [Spec items 33 and 36](</data/Dexmart/rag/reviews/drafts/2026-10-29-Deploy1-spec-rev3.md:369>).

4. **Correct the synthetic tier assertion.** Exclude user-supplied question bytes when checking whether the system disclosed higher-tier content in history or a response. Keep the check on server-added content and observable status. [Spec item 32](</data/Dexmart/rag/reviews/drafts/2026-10-29-Deploy1-spec-rev3.md:354>).

## OPTIONAL EXPERIMENTS

None needed for spec freeze.

## DO NOT CHANGE

Keep the frozen retrieval and Gate settings, the L3-only real-serving limit, and answer mode’s separate Generation-1 acceptance.

## METRIC / BENCHMARK REVIEW

The 50-request human sample is useful diagnostic evidence, not proof of search quality at the proposed thresholds. Even with zero wrong-product results in 50 cases, the two-sided 95% Wilson upper bound is about 7.1%, above the 5% reference. Reporting “uncertain” and limiting acceptance to local search operations is appropriate. The attempted-request denominator must be fixed before its error rate is meaningful.

## OPERATOR DECISIONS

O2 retention and erasure, O6 human reviewer, and O7 agent deny rule remain prerequisites for the real-data pilot. None blocks synthetic 1a work after the spec corrections.

## NEXT RECOMMENDED STEP

Make the four targeted edits above, freeze rev 4, then build and test 1a with synthetic data.
