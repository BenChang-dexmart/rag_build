# Lookup-1 — Codex review B (implementation)

- Date: 2026-10-29; model gpt-6-sol, effort high; repo commit 5f514b2

Raw output, unedited:

## VERDICT

**FAIL as implemented at commit `5f514b2`.** The lookup results support keeping the feature off, but the version 2 package verifier does not protect the fields that make lookup claims safe. This is a required fix before the package is used for lookup based claims. Lookup-1 remains **not DEV ACCEPTED**, with `LOOKUP_DEFAULT = False` and G0.

## ACCEPT

- The separate table lane, provenance bound index, full ANS input binding, and document only reuse of stored verdicts follow the approved design. Lookup does not alter the frozen Gate decision. [Spec](/data/Dexmart/rag/docs/MILESTONES.md:1481), [package2.py](/data/Dexmart/rag/package2.py:100)
- Rulings 1–3 and 5–7 are reasonable for this stage. In particular, retaining the registered detector and reporting uncertain coverage avoids tuning on dev results.

## RISKS

- **Ruling 4 understates the cue defect.** I found three values shared by EMCY and object tables. An in-memory probe using the 「緊急停止」 cue returned an EMCY row for an object shaped request. The possible effect includes a semantically wrong row, not only a missed row. The current default off and document scoped decision limit immediate exposure. [Ruling](/data/Dexmart/rag/docs/MILESTONES.md:1897), [detector](/data/Dexmart/rag/lookup.py:520)
- The colon form is parsed as `obj` before cue priority runs. An EMCY cue with an index and sub-index therefore bypasses the stated cue order. Record this as a detector limitation; any detector revision needs a new evaluation version. [lookup.py](/data/Dexmart/rag/lookup.py:538)

## REQUIRED CHANGES

1. **Verify the complete lookup view.** [package2.py](/data/Dexmart/rag/package2.py:151) checks row text and some provenance, but accepts changes to `claim_restrictions`, `match`, `requested_key`, and `applicability_resolved`. I reproduced all four in memory; a package with removed restrictions also passed `accept_verdict`. A later claim checker could then treat a broad or unresolved row as safe. Recompute the lookup lane from the question and current index during verification, and compare the complete ordered lookup view, including its restriction codes. Add a mutation test for those fields.
2. **Preserve the stale index guard in a long lived consumer.** `lookup.load()` checks the source digest, but [package2.index()](/data/Dexmart/rag/package2.py:44) caches its result without another check. After a corpus update, that process can continue serving old row citations. Recheck the source digest before using the cached index, or invalidate and reload it when the source changes.
3. **Correct the recorded effect of ruling 4** before relying on its safety claim. Keep this scored detector frozen; document possible wrong type returns and assess them in the planned blind diagnostics.

## OPTIONAL EXPERIMENTS

Report false type triggers separately from missed triggers on the blind lookup slice. This can guide a later detector version without changing Lookup-1’s dev result.

## DO NOT CHANGE

Keep the eligible set, detector cues, G0 decisions, document retrieval, and current default off for this evaluation. A post-score detector edit would invalidate the comparison.

## METRIC / BENCHMARK REVIEW

The recorded parity is 0 differences across 547 packages, and the reviewer audited 0 wrong records among 171 returned rows under the stated record checks. Coverage is **64/66**, Wilson 95% **[0.8961, 0.9917]**: uncertain against 0.90, so it does not meet DEV ACCEPTED. The dev detector was designed with dev cases visible; blind results must be labelled accordingly. Before blind scoring, specify how a Lookup-1 “re-judgement” would be decided; the current ruling names that route without a numerical acceptance rule. [Result](/data/Dexmart/rag/docs/MILESTONES.md:1880)

I found no evidence of sealed reads in the reviewed code and audit test. I did not open sealed material, dev question text, or manual text, and made no file changes.

## OPERATOR DECISIONS

OA-1’s 10-row PDF check remains outstanding. The implementation fixes and blind re-judgement rule can be handled under the recorded delegation; neither changes today’s not DEV ACCEPTED status.

## NEXT RECOMMENDED STEP

Fix the package integrity checks and stale cache guard, rerun the focused review, then proceed with the frozen blind diagnostics while lookup remains off by default.
