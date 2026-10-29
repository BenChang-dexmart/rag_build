# Lookup-1 — Codex review B2 (focused re-review)

- Date: 2026-10-29; model gpt-6-sol, effort high; repo commit 97a67a3

Raw output, unedited:

## VERDICT

**FAIL as implemented at `97a67a3`.** Required change 2 is **PARTIAL**. The normal index path is guarded, but an index passed into `build()` or `verify()` can still be stale. Lookup-1 remains **not DEV ACCEPTED**; lookup stays off by default.

## ACCEPT

- **Change 1 — RESOLVED.** [package2.py](/data/Dexmart/rag/package2.py:198) recomputes and compares the complete ordered lookup view, including restrictions, match type, requested key, applicability, scope, and warnings. The mutation tests cover these fields.
- **Change 3 — RESOLVED.** [MILESTONES.md](/data/Dexmart/rag/docs/MILESTONES.md:1903) now records possible wrong-type rows and separate blind diagnostics. The blind re-judgement rule is specified before scoring.

## RISKS

- **Change 2 — PARTIAL; blocking.** `index()` rechecks the source digest, but [build()](/data/Dexmart/rag/package2.py:129) and [verify()](/data/Dexmart/rag/package2.py:185) accept a supplied `ix` without that check. [replay_dev()](/data/Dexmart/rag/package2.py:489) supplies one index throughout its run. In a read-only, mocked source-change probe, `index()` refused the changed source while `build(..., ix=old)` returned lookup rows and `verify(..., ix=old)` accepted them. This is the remaining stale-citation path. I found no separate new blocking defect.

## REQUIRED CHANGES

- Validate a supplied index against the current source digest before **each** use in `build()` and `verify()`, or remove the supplied-index path from consumers. Refuse a mismatch. Add a test that exercises this path.

## OPTIONAL EXPERIMENTS

None for this focused fix.

## DO NOT CHANGE

Keep the detector, eligible set, G0 decisions, document retrieval, and lookup default off.

## METRIC / BENCHMARK REVIEW

The replay artifacts differ only in `package2_py_blob`; the focused suite passed **18/18** tests. Coverage remains **64/66**, with Wilson 95% interval **[0.8961, 0.9917]**: uncertain against 0.90. The new blind rule has not been applied here. No sealed material was opened.

## OPERATOR DECISIONS

None needed for this code correction. OA-1’s 10-row check remains outstanding.

## NEXT RECOMMENDED STEP

Close the supplied-index bypass, rerun the focused tests, then repeat this narrow review.
