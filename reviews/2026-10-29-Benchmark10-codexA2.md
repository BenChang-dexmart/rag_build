# Benchmark-10 — Codex review A2 (spec rev 2)

- Date: 2026-10-29; model gpt-6-sol, effort high; repo commit 5be2fa9

Raw output, unedited:

## VERDICT

**FAIL for freezing rev 2 at commit `5be2fa9`.** The design changes resolve the five findings from review A. Two small sealed-set checks remain before freeze. This is a specification review; I did not inspect sealed content or run the proposed workflow.

## ACCEPT

| Earlier finding | Status | Reason |
|---|---|---|
| A1 — factual versus traffic target | **RESOLVED** | Dev, blind long-tail, and future real-traffic results have separate verdicts and denominators. The ≤0.5% error target is stated as unestablishable at the planned size. |
| A2 — Lookup-1 denominator | **RESOLVED** | Ruling 8 and G1a use row-eligible lookup questions; table gaps have a separate slice. |
| A3 — assignment reconciliation | **RESOLVED** | Every frozen slot and reserve draw needs one terminal disposition, checked against drafts and the merge manifest. |
| A4 — coincident values | **RESOLVED** | Facts retain applicability scope even where values coincide, with a scope check on the answer. |
| A5 — Gate-2 evidence | **RESOLVED** | E must be at least 10 before a recommendation; below that, Gate-2 stays off with an uncertain result. |

These rules are in [rev 2](/data/Dexmart/rag/reviews/drafts/2026-10-29-Benchmark10-spec-rev2.md:148).

## RISKS

- **Fault-finder sealed-name BLOCKER — PARTIAL.** Reusing `holdout_v7_*` brings the new question files within the existing v7 patterns, and rev 2 specifies the new `v7c` store routing. It records the frozen `package.SEALED` exception. But [item 1](/data/Dexmart/rag/reviews/drafts/2026-10-29-Benchmark10-spec-rev2.md:87) promises pattern assertions, not the fault-finder’s requested test that actually opens each new path under `gen1_sealed.watch()`. The claim that the hook covers paths *at runtime* is inaccurate: [watch()](/data/Dexmart/rag/gen1_sealed.py:27) collects hits when enabled; it does not refuse an open.
- **Table-section cap 15:** the stated ceiling is 203 lookup keys *before* USED marking. The 60 I plus 60 F lookup plans may fall short. The S1 ceiling, one spare, and “uncertain” outcomes handle that honestly. Questions from one table remain correlated, so Wilson intervals should be described as nominal.
- **E ≥ 10:** this fixes the three-eligible-case problem, but E=10, B=3, L=0 could still recommend Gate-2. Report B/E and its interval prominently; “met” is a rule result, not strong proof of benefit.
- **I-COND outside N13:** acceptable for the defined Gate-2 loss test because these questions omit a condition. Its PASS → ABSTAIN count must remain visible beside N13, as rev 2 requires.
- **600–700 agent calls:** this is a planning estimate. The listed phase upper values already sum to about 700 before some voided batches; two working days is uncertain. Record actual calls and pilot yield before scaling.

## REQUIRED CHANGES

1. **Exercise the sealed guard, not only its pattern.** A future dev command could open `holdout_v7_fact10.jsonl` while a test using `package.SEALED` still passes. Add a test that actually attempts to open each new sealed path under `gen1_sealed.watch()` and checks the recorded hit. Test the permitted gen10 brief and plan exceptions separately. State that `watch()` is an audit test, not a runtime refusal. This closes the remaining part of the fault-finder blocker without editing frozen `package.py`.

2. **Bind the reused hf8 bytes.** [Item 14](/data/Dexmart/rag/reviews/drafts/2026-10-29-Benchmark10-spec-rev2.md:361) keeps `holdout_v7_fact.jsonl` unchanged, but `Bench10_pool.json` lists eligible IDs and counts, not a file digest. A same-ID content change could alter the pooled blind score without changing those checks. Verify its SHA-256 against the hash already recorded in the [Benchmark-8 Result](/data/Dexmart/rag/docs/MILESTONES.md:1485), and bind that digest in the pool manifest and scoring freeze.

## OPTIONAL EXPERIMENTS

Report answered-rate sensitivity by section or table alongside the nominal Wilson result if many retained questions cluster in a few table sections.

## DO NOT CHANGE

Keep the existing hf8 file, old sealed sets, frozen pipeline and prompts unchanged. Keep selection independent of system outputs and score each blind set once.

## METRIC / BENCHMARK REVIEW

The 1,347 reference count removes the duplicated holdout_v1 rows. Lookup coverage, table gaps, dev, hf8, and new F are separated. Severe observed errors retain zero tolerance at any denominator. Neither an error-free F of about 280 nor this constructed long-tail sample establishes the ≤0.5% error target or customer-traffic performance.

## OPERATOR DECISIONS

None needed for these two corrections under the recorded decision 16. Final acceptance remains with the operator.

## NEXT RECOMMENDED STEP

Add the two checks to the draft, then freeze the briefs and run the pilot.
