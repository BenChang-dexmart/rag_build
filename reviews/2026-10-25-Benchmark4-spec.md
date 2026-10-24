Fault-finder: Sonnet 5.5 (high), 2026-10-25, on the Benchmark-4 draft spec. Verbatim.

REVIEW RECORD: spec fault-finding of the Benchmark-4 draft (Sonnet 5.5, adversarial)

Draft: /data/tmp/claude-1000/-data-Dexmart-rag/1fade3ae-b7eb-4b99-9ef9-290206c58d4c/scratchpad/bench4-spec.md (called "spec" below, cited as spec item N).
Read: CLAUDE.md, BV1 and BV2 in full, the Planned order paragraph of 2026-10-25, roadmap row 8, eval/bv2.py, eval/benchmark.py, eval/bv2_workflow.js, the pipeline.py update path, and retrieve.seal.
Data I looked at: only index/chunks.jsonl and eval/benchmark_v2_dev.jsonl. I did not open any holdout file or the sealed directory, and I did not run `plan`. I also did not run the bv4 code paths (`sample` and `sheet` need the sealed work files), so the `sample` crash below comes from reading the code.

Verdict: do not start the pipeline until 🔴 1-4 are fixed. Items 5-9 are spec text for the operator to decide.

========== 🔴 Must fix before any run ==========

🔴 1. The workflow is not covered and would damage BV2 files.
- Where: eval/bv2_workflow.js:13-14 (`W` = `.../bv2`, `T = 'python3 eval/bv2.py'` with no `--stage bv4`), :135 and :145. Spec item 3 only says "bv2.py gains a --stage bv4 mode".
- Why: if the file is reused as it is, `merge` (:145) runs the BV2 merge. That regenerates eval/benchmark_v2_dev.jsonl and eval/holdout_v2.jsonl from the old sealed bv2 work dir. Every `run()` call also writes to the bv2 work dir. Even with `W` and `T` fixed, the same-fact prompt (:135) reads holdout_v1/benchmark_v1_dev plus `bv2-*` and `ho3-*` drafts. It therefore never sees the 148 new bv2 dev questions, which breaks spec item 2. The prompt also compares against "earlier holdout questions", a rule spec item 2 does not mention. Writer rules ("MILESTONES BV2 items 3-6", a CANopen doc_form minimum of 5 per batch, errata and dev/holdout branches) are out of date for bv4.
- Fix: add to the spec "eval/bv4_workflow.js (or a stage parameter): W = .../bv4, T = `python3 eval/bv2.py --stage bv4`, no dev batches, no errata kind." The same-fact brief reads only eval/benchmark_v2_dev.jsonl plus the bv4 drafts, with an explicit within-v3 duplicate rule. The brief is added to the reviewer's check list. Pass `args.batches` by name only (see item 11).

🔴 2. `bv2.py sample` crashes in bv4 mode.
- Where: eval/bv2.py:391, `print(f"sample: dev {len(pick['dev'])}, ...")`. In bv4 `pick` has only the key "holdout", so this raises KeyError. `sample.json` is already written at that point, but the exit code is non-zero and the `sample` output is lost.
- Impact: spec item 4 (operator sample) cannot be produced cleanly, and the workflow's `run()` reports code ≠ 0.
- Fix: print `{s: len(v) for s, v in pick.items()}`. Add a bv4 test (item 12 below) that runs plan, merge, sample and sheet on a toy work dir. Without a test of `sample`, this bug is invisible.

🔴 3. The ESCALATE target of roadmap row 8 can never be shown on a blind set, and the spec does not say so.
- Where: spec item 1 ("No known_errata ... every entry already used once") together with item 5 ("Gate then reports its held-out targets on holdout_v3"). Roadmap row 8 lists three targets: ambiguous → CLARIFY, unsupported → ABSTAIN, errata → ESCALATE, each ≥ 90 %.
- Why: v3 has 0 errata questions, the errata registry is unconfirmed, and decision 3 of 2026-10-25 defers ESCALATE. The 10 `escalation` questions are not errata, and 10 questions cannot support a 90 % claim anyway. The Gate acceptance report would silently claim a row-8 target it cannot show.
- Fix (choose one and write it into spec item 5):
  (a) State that ESCALATE targets are out of scope for v3. Escalation questions (and any known_errata) are excluded from the Gate-now denominators. Say how Gate scores an escalation question until ESCALATE exists (excluded, not counted as an ABSTAIN failure).
  (b) Ask the operator for an exception to BV2 item 5 ("each erratum once", 「每個錯誤只出一題」). The exception would be a different question on the other value of an already used entry, for about 10 known_errata questions.
- Also drop or shrink the 10 escalation questions if (a) is chosen: they cost writer and verifier work and measure nothing until ESCALATE is built. The dev ratio is 14 escalation questions, of which 9 are unanswerable and 5 are answerable with spec sections.

🔴 4. The 90 % targets are not demonstrable with 20 questions per category.
- Where: spec item 1 (`ambiguous` 20, `unsupported` 20), item 5.
- Numbers (Wilson 95 % interval):
  - 18/20 = 90 % has an interval of 0.70-0.97.
  - 20/20 has a lower bound of 0.84.
  - One question is 5 points.
  - Rejecting "true rate ≤ 90 %" at 95 % needs n ≥ 29 with zero misses, n ≥ 46 with one miss, and n ≥ 61 with two misses.
  - The Gate thresholds are fitted on only 16 ambiguous and 18 unsupported dev questions, so the dev-to-v3 gap alone will exceed 5 points.
- Fix: either
  (a) raise `unsupported` to about 45 and `ambiguous` to about 30-40. Unsupported questions need no fact budget. For ambiguous, see item 6 for how many distinct ones can be written. Or
  (b) keep 20/20 and write the criterion honestly in the spec: "target met = point estimate ≥ 90 %; the report shows k/n and the Wilson interval; n = 20 cannot prove 90 %".
  Either way the spec must say what happens on a miss: thresholds are not retuned on v3 (otherwise v3 is burnt), and the miss is a finding for the operator. It must also say that Gate reports the PASS rate on the answerable questions, so over-abstaining is visible.

========== 🟡 Should fix ==========

🟡 5. Quotas without a shortfall or top-up rule.
- Where: spec item 1 and eval/bv2.py:55-60.
- Why: BV2's same-fact pass replaced 251 of 450 questions, and BV2 needed a top-up (2 batches). The spec has no minimum per category, no shortfall rule and no top-up rule, and the plan has none either. `drop_overlap` and the "2 attempts, then dropped" rule silently shrink the set.
- Fix: add "a shortfall of up to X % per category is accepted and listed. A shortfall in any Gate category (ambiguous, unsupported) of more than 10 % triggers one top-up batch. Answerable shortfall is reallocated to CANopen or cross-product."

🟡 6. CANopen 50 questions from the dev-unused sections is tight.
- Facts: of 192 sections, 101 are used by v2 dev, leaving 91 fresh ones. 28 of them have fewer than 100 characters; 17-24 characters is a heading only. Only 26 fresh sections have 300 characters or more, and these 26 hold about 38k of the 40k fresh characters. Stride assignment (`fresh[i::3]`) gives each batch about 9 substantive sections. Each batch must write 17 questions (8 technical_identifier, 5 howto, 4 paraphrase) with verbatim evidence of at least 8 characters.
- Expect shortfall. Fresh sections also mean the CANopen set skews to leftover, probably table-fragment text, which is a distribution shift from dev.
- Fix: say in the spec that the CANopen target is "up to 51" with a fallback to dev-used sections. If the fallback is used, the question must test a fact absent from dev (the same-fact rule still applies). Or sort the `fresh` pool by size before assigning, so each batch gets large and small sections together.
- The product documents are less tight than feared. Dev already has 51, 43 and 54 distinct evidence strings for PJI57, PJI78 and PJI106 (36 for MIT), but they cover only about 20 % of the PJI characters (12 % of MIT). 10 per PJI document and 15 for MIT are feasible, but expect 30-50 % replaced.

🟡 7. "Sections that no v2 dev question uses" holds only at writing time.
- Where: spec item 1; test in spec item 6 ("no section used by v2 dev evidence in the CANopen pool"). Related code: eval/bv2.py:66-72 `compare`, `apply`.
- Why: the blind verifier searches the whole corpus. If it finds the same answer in a dev-used section, the question goes to a dispute. The adjudicator "keep"s with the full relevant set, which then contains a dev-used section. The pool test passes, but the final v3 question's `relevant` can include dev-used sections.
- Fix: in `merge_bv4`, count the CANopen questions whose `relevant` has a dev-used section. Print the count and the ids (ids only), and add it to the acceptance numbers. State in the spec whether it must be 0 or only reported. The existing overlap check only compares evidence strings, not sections.

🟡 8. The operator sample has no stop rule, is not stratified by category, and does not cover the Gate categories.
- Where: spec item 4.
- Why: BV2 item 10 had "more than 3 wrong of 30: redo". Spec item 4 has nothing. For 20 questions, P(≥3 wrong) is 32 % at a true error rate of 10 % and only 7.5 % at 5 %. A uniform sample of 20 from about 150 may hold 0-2 ambiguous questions. A single mislabeled ambiguous or unsupported question directly distorts the 90 % target, and the verifier cannot tell a true "absent" from a missed section.
- Fix: write a stop rule for the 20, for example "more than 2 wrong: redo the batch or category where the wrong ones concentrate, then draw again". Add the operator reading of every ambiguous and unsupported question (about 40, short) in addition to the 20, or at least one more stratum. The `unsettled` ones are already added to the sheet.

🟡 9. The definition of "same fact" does not cover non-answerable questions.
- Where: spec item 2, and the same-fact prompt (bv2_workflow.js:137 "same value of the same item of the same product").
- Why: unsupported questions have `relevant: []`, and escalation questions often do too. They have no "fact", and the evidence overlap check cannot see them. The writers for the 2 non-answerable batches get no question lists, so they will reproduce dev topics (warranty, price, lead time). That makes v3 non-independent of the dev set the Gate thresholds were fitted on.
- Also: ambiguous questions list one candidate section per product (50 relevant entries over 16 dev questions). Their evidence strings will collide with dev answerable evidence (rated torque, speed and so on) and be flagged by `overlap()` and dropped by `drop_overlap`. That cuts the quota (see item 5).
- Fix: define the same-topic rule for non-answerable questions ("same attribute or topic as a dev question of the same category"). Decide whether ambiguous questions are exempt from the evidence-overlap rule. If they are exempt, add a category filter in `overlap()`; if they are not exempt, say expected losses are accepted.

🟡 10. The Bench4.json comparison is underspecified.
- Where: spec item 5.
- Gaps:
  - "More than one question's share" is not defined for EvidenceMRR. Define it: n_answerable_scored is about 111-115, so one question is about 0.009 of EvidenceHit@6, and for MRR use a paired bootstrap interval against the base (the same rule as the dev selection).
  - Decision 3 of BV2 acceptance (2026-10-24) requires every stage to record `bm25+bge-m3`. The spec lists only three paths, so add `bm25+bge-m3` as record-only.
  - `retrieve.seal` removes `rows` and `non_answerable`, but `by_category` is kept. Any category with 1-3 questions leaks a per-question score. In v3 that applies to MIT exact_spec (1 question) and to answerable escalation (possibly 0-5). State a minimum n of 8 per reported category.
  - The 10 escalation questions that are "answerable with spec sections" would be counted in `n_answerable_scored`, so "about 110" will not equal the scored count. Say which count is reported.

🟡 11. Leaks and sealing weak spots (all procedural, same as BV2, but nothing in the spec closes them).
- a) `args.batches` is passed to the workflow by the main thread, which therefore reads plan.json. plan.json lists the exact fresh CANopen sections for each batch and the quotas. That tells the implementing side which sections hold the holdout evidence. Fix: have a Haiku agent or the script read plan.json inside the sealed dir, and pass only batch names.
- b) The final ids `ho4-NNN` follow batch order (pji57 first, then pji78, pji106, mit, CANopen, cross, non-answerable). Any "failing ids" list therefore reveals the document and category of every failure, including through Gate's id lists and `pipeline.py update` output. Fix: shuffle `new` with a fixed seed in `merge_bv4` before numbering (eval/bv2.py:334-336).
- c) Spec item 5 must state that Gate on v3 reports aggregates only: no per-question decisions, no failing-id lists for score misses, no reading of the file after the first run. Right now the roadmap rule 1 ("implementers do not read held-out failures") is not repeated.
- d) `merge_bv4` writes eval/holdout_v3.jsonl into the working tree (eval/bv2.py:341) and it is readable by anyone. The spec should restate that only `git add eval/holdout_v3.jsonl` is allowed, not a blanket add, and that rag-reviewer must not open the file (see item 13).

========== 🟢 Minor ==========

🟢 12. Tooling checks that came out clean, and small corrections.
- Clean:
  - The `ho4` prefix works with `check` (`startswith(name + "-")`), with `NEW_V2` in benchmark.py:30, and with `bv2_problems`.
  - The overlap reference set is v2 dev (`_v1()`), and `_drafts("dev")` is empty, so holdout_v2 is correctly not a reference.
  - `validate` and `--validate --file eval/holdout_v3.jsonl` print ids only (the file name starts with "holdout").
  - `pipeline.py update` covers `HOLDOUT_V3`, guarded by `.exists()`. Its remap/validate messages for sealed files print ids only. `remap` needs a `section_title` on every `relevant` entry, which the writer prompt supplies.
  - `merge_bv4` prints only error ids (`e.split(":")[0]`) and category counts.
  - `status` and `idmap` keys are draft ids and consistent between `sample` and `sheet`.
- Corrections:
  - Plan totals are 161 questions, 51 for CANopen (3 × 17), not "50" as in spec item 1. Either change the spec to "up to 51" or reduce the batch quota.
  - Spec item 1 says "at least 10 technical_identifier questions in a different notation (doc_form)". The writer prompt asks for at least 5 per CANopen batch (15 in total). No program checks the count of `doc_form:` notes. Add that count to `merge_bv4` output.
  - `plan_bv4` has no safety check. Re-running `plan` in an existing bv4 dir silently overwrites plan.json and the src files while the drafts remain. Add "refuse if draft/ is non-empty".
  - `merge_bv4` does not rerun `overlap` and does not check the per-category counts against the plan. Add both to its output as numbers only.
  - Existing test_rag.py has no bv4 tests (`grep bv4/v3/ho4` returns nothing in the diff). Spec item 6 should name the tests, including `sample`/`sheet`/`merge_bv4` with `WORK` and `HOLDOUT_V3` patched to a tmp path, since `merge_bv4` otherwise writes the real eval/holdout_v3.jsonl.
  - Overlap with holdout_v2 is allowed by spec item 2, but a v3 question may repeat a v2-holdout fact. This is fine if decisions on v2 holdout used aggregates only. State it in the spec so the claim "blind" is not misread.

========== What the operator needs at acceptance (not in the spec) ==========

Add to spec item 4:
- Counts per category versus plan, and the shortfall list (item 5).
- Writer/verifier agreement rate, number adjudicated, number unsettled, number replaced by the same-fact pass, number dropped.
- Evidence overlap with v2 dev (must be 0); number of CANopen questions whose relevant set includes a dev-used section (item 7); number of questions with doc_form.
- Sample of 20 plus every ambiguous and unsupported question (item 8), with the stop rule.
- The Bench4 table with interval, with `bm25+bge-m3` recorded (item 10).
- A one-line statement of what the Gate target on v3 can and cannot show (items 3 and 4).

========== What a reviewer cannot check ==========

- Question quality, correct labelling and blindness of the 160 questions: the reviewer must not open the file, so it can only check ids, counts, `--validate` output, the code and the workflow brief.
- That writers did not read eval files or the retriever, and that agents returned only ids and counts. These are procedural claims. To make them checkable, the spec should require that the workflow brief, the batch plan (names and quota only) and the returned agent summaries are saved in reviews/ and handed to the reviewer.
- That the main thread never read the sealed work dir. This remains an assertion by claude_2.
- That Gate thresholds were not tuned on v3 (item 4). Make it checkable by requiring Gate thresholds to be committed before the first v3 score, with the commit hash quoted in the Result.

Files: eval/bv2.py (lines 66-72, 331-348, 380-391), eval/bv2_workflow.js (lines 13-14, 124-145), eval/benchmark.py (lines 30, 154-186), pipeline.py (line 929), retrieve.py (line 282), spec: /data/tmp/claude-1000/-data-Dexmart-rag/1fade3ae-b7eb-4b99-9ef9-290206c58d4c/scratchpad/bench4-spec.md
