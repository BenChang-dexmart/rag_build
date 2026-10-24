Triage: Sonnet 5.5 (high), 2026-10-25, of reviews/2026-10-25-Benchmark4-spec.md.

Scope: I read CLAUDE.md, MILESTONES (BV1 rules by reference, BV2 in full, Planned order incl. the 2026-10-25 decision), RETRIEVAL_ROADMAP row 8, the spec draft, the review, and the code (eval/bv2.py, eval/benchmark.py, eval/bv2_workflow.js, pipeline.py update path, retrieve.seal, embed.py question list, test_rag.py grep). I read only index/chunks.jsonl and eval/benchmark_v2_dev.jsonl as data; no holdout file, no sealed directory, no `plan` run.

Numbers I re-checked myself (dev file and chunks only): v2 dev has 16 ambiguous, 18 unsupported, 14 escalation (9 unanswerable, 5 answerable); CANopen has 192 sections, 91 not used by dev evidence, only 26 of them have 300 characters or more (40063 characters in the 91); dev ambiguous questions carry 2-6 relevant sections each; the plan totals 161 with 51 CANopen; `sample()` prints `pick['dev']`, which is a KeyError in bv4; test_rag.py has no bv4/ho4/HOLDOUT_V3 test; `holdout_v2.jsonl` is tracked in git. The Wilson and exact-binomial numbers in review item 4 are correct (0 misses needs n >= 29, 1 miss n >= 46, one-sided 95 %).

Summary: all four red items stand (1, 2, 3 and 4 in part). Of the yellow items I accept 5, 7, 9, 10, 11 and 12 with smaller fixes than the review proposes, accept 6 and 8 in part, and reject two proposals inside items 3 and 6. Net effect on the plan: escalation questions dropped, ambiguous 20 to 30, unsupported 20 to 45 (about 186 questions, still about 111 answerable), a spare non-answerable batch, ids shuffled before numbering, a stricter Gate-scoring paragraph. No new agent role except one audit agent for the two Gate categories.

========== Finding 1. Workflow not covered, would damage BV2 files ==========

Verdict: ACCEPT. Translate "workflow" into "agent briefs and commands".

Evidence: eval/bv2_workflow.js:13-14 sets `W=.../bv2` and `T='python3 eval/bv2.py'` (no `--stage bv4`); :145 runs `merge`, which in bv2 mode rewrites eval/benchmark_v2_dev.jsonl and eval/holdout_v2.jsonl from the old sealed bv2 work dir; :135 reads holdout_v1, benchmark_v1_dev, `bv2-*` and `ho3-*` drafts only; the writer brief cites "MILESTONES BV2 items 3-6" and has dev, errata and `canopen doc_form >= 5` rules. The main thread has no Workflow tool, so the file is not run as is; but the same strings will be copied into the individual Agent briefs, so every one of them has to change.

Spec change (add to item 3): "Every writer, verifier, adjudicator, same-fact and audit brief uses `W=/home/ben/dexmart-rag-sealed/bv4` and the command prefix `env -u PYTHONPATH python3 eval/bv2.py --stage bv4`. The main thread never runs a bv2.py command without `--stage bv4`. The same-fact brief reads only `eval/benchmark_v2_dev.jsonl` (dev questions) and the bv4 drafts and `overlap.json`; it does not open holdout_v1, holdout_v2 or any other eval file. Briefs are self-contained: they quote the rules they need (no pointer to MILESTONES), contain no errata kind and no dev batches. The reviewer checks the saved briefs (see list at the end)."

Code consequence: none in bv2.py; do not edit bv2_workflow.js (BV2 is closed). The main thread writes the briefs from the same text as the workflow functions with these substitutions:
- writer: drop the errata and dev branches; keep `product`, `canopen`, `cross`, `nonanswerable` rules; remove the `escalation` clause (finding 3); canopen doc_form minimum stays 5 per batch (3 batches = 15 >= 10).
- writer, nonanswerable: add an angle word per batch (see finding 4) and tell the writer to read its batch record from `plan.json` itself (finding 11a).
- same-fact: a new brief (finding 9).
Safety guard in code: not added. A bv2-mode `merge` could be refused, but the damage is recoverable from git and the briefs are the single point of failure; one sentence in the spec is enough.

========== Finding 2. `bv2.py sample` crashes in bv4 mode ==========

Verdict: ACCEPT.

Evidence: bv2.py `sample()` last line prints `pick['dev']` while `pick` has only "holdout" in bv4. sample.json is written before the print, so the data is fine but exit code is non-zero.

Code change: last line becomes `print("sample: " + ", ".join(f"{s} {len(v)}" for s, v in pick.items()) + f"; unsettled {len(unsettled)}")`. Test: finding 12 (toy work dir runs plan, merge, sample, sheet).

========== Finding 3. ESCALATE target of roadmap row 8 cannot be shown ==========

Verdict: ACCEPT option (a); REJECT option (b) (and shrink escalation to zero, not to a few).

Reasons:
- Option (b) asks for a second question on an already used erratum entry. The operator wrote 「每個錯誤只出一題」 (BV2 acceptance decision 1). Operator wording beats statistical preference; no exception is requested.
- 10 escalation questions can never support a 90 % claim (n = 10, one miss is already 90 % with interval about 0.60-0.98), and decision 3 (2026-10-25) defers ESCALATE. The rationale in my spec item 1 ("blind set for later ESCALATE work") is claude_2's own, not an operator instruction. Later ESCALATE work will need the errata registry and errata questions that v3 does not have; a fresh small set can then be written. And after Gate has reported on v3, the file is spent for any retrieval or gate decision.
- Cost: 5 of the 10 are "answerable with spec sections" and would enter `n_answerable_scored` and need facts; the other 5 overlap in topic with `unsupported` (pricing, lead time, warranty).

Spec change: item 1 drops `escalation` (and the paragraph about "written now"); add to item 5: "Gate reports on holdout_v3 only the two targets that exist now: ambiguous -> CLARIFY and unsupported -> ABSTAIN, each as k/n with a Wilson 95 % interval, plus the PASS rate on the answerable questions (so over-abstaining is visible). The ESCALATE target of roadmap row 8 is not evaluated: decision 3 (2026-10-25) defers it, v3 has no known_errata questions (BV2 item 5), and no escalation questions. The acceptance report says so in one line."

Code consequence: remove `escalation: 5` from `BV4_NONANS`; nothing else (categories come from the quotas; Gate on dev escalation questions is a Gate-spec matter).

========== Finding 4. 90 % targets not demonstrable with 20 per category ==========

Verdict: ACCEPT-PARTLY: raise the counts where it is cheap, write the criterion honestly (option b), and add the miss rule. Do not try to reach the n needed for "two misses still proves 90 %" (n >= 61); that is out of budget.

Reasons:
- Unsupported questions need no facts; raising them costs writer tokens and one verifier grep per question. Plan 45 (3 batches x 15): zero misses proves > 90 % (n >= 29), one miss does not (n >= 46).
- Ambiguous questions are fact-limited (each needs a distinct attribute that differs by product or mode; dev already used 16). Plan 30 (3 x 10): zero misses proves it (0.9^30 = 0.042), one miss does not. Going higher would mostly produce same-fact losses (finding 9).
- Roadmap row 8 says "各 >= 90 %". The operator's wording is a threshold on the rate, so "target met" stays "point estimate >= 90 %"; the interval is information, not a new gate.
- The miss rule matters most: Gate thresholds are fitted on 16 ambiguous and 18 unsupported dev questions, so a dev-to-v3 gap above 5 points is likely. Retuning on v3 burns it.

Spec change (items 1 and 5): "ambiguous 30, unsupported 45 (about 186 questions; answerable about 111 unchanged). Target met = point estimate >= 90 %; the report always gives k/n and the Wilson interval and states that 90 % is proven only with zero misses at these sizes. Gate thresholds are committed before the first v3 score and the commit hash is quoted in the Result. A miss is reported as a finding for the operator; thresholds are not retuned on v3."

Code consequence: `BV4_NONANS = [{"ambiguous": 10, "unsupported": 15}] * 3` (angle words in finding 9). Gate report code computes Wilson (small function, shared with any other interval printing; grep first for an existing one).

========== Finding 5. Quotas without shortfall or top-up rule ==========

Verdict: ACCEPT-PARTLY (simpler than the review).

Reasons: the yields really shrink (BV2: 251 of 450 replaced, a top-up of 2 batches). But the review's "reallocate answerable shortfall to CANopen or cross" adds a decision and more writing time; with deadline and 111 answerable, a shortfall of a few answerable questions does not change a conclusion because answerable results are reported as Hit@6/MRR with intervals anyway. Gate categories are different: they carry the 90 % claim, so one top-up is justified.

Spec change (item 1/3): "No category has a minimum except the two Gate categories. Each category count after merge is printed against its plan; a shortfall is accepted and listed in the Result. If ambiguous or unsupported ends more than 10 % below its plan, the spare non-answerable batch (below) is run once through the whole pipeline (write, verify, adjudicate, same-fact, audit); no second top-up."

Code change:
1. `plan_bv4`: add one spare batch `add("nonanswerable", [], {"ambiguous": 8, "unsupported": 12}, spare=True)`; the "planned" printout and the merge comparison exclude `spare` batches.
2. `plan_bv4`: refuse when any `draft/*.jsonl` exists (review 12): `if any((WORK / "draft").glob("*.jsonl")): raise SystemExit("drafts exist; plan would overwrite plan.json")`. (mkdir first, then check.)
3. `merge_bv4`: print per-category counts next to the plan's non-spare totals (numbers only).

========== Finding 6. CANopen 50 from dev-unused sections is tight ==========

Verdict: ACCEPT-PARTLY.

Facts confirmed: 91 fresh sections, 26 with >= 300 characters, about 40k characters; heading-only sections are useless as sources. The fear is less volume (38k characters of substantive text is plenty for 51 questions) than uneven batches and a distribution skew toward table fragments.

Decisions:
- Keep the fresh-only pool. It keeps v3 independent of the sections the dev set and its tuning looked at, and it is cheap. REJECT the review's fallback to dev-used sections: it would reopen the independence argument and the same-fact check for those, for a shortfall that has not occurred yet.
- ACCEPT the cheaper fix: deal sections to batches sorted by size so each batch gets the same large/small mix.
- ACCEPT "up to 51" and a shortfall that is accepted and listed.
- Add one sentence to the spec: CANopen questions come from sections dev does not use, so table-fragment text may be over-represented; the Bench4 table reports CANopen separately.
- Expect 30-50 % replacement in the product batches (same-fact against 51/43/54/36 dev evidence strings); accepted, covered by the shortfall rule (finding 5).

Code change: in `plan_bv4`, `fresh = sorted(k for k in secs if ...)` becomes sorted by `(-size, k)` where `size = sum(len(t) for t in secs[k]["text"])`, then `fresh[i::BV4_CANOPEN_BATCHES]` as now (the batch itself is sorted for the dump already via `_dump_sections` order of `keys`; use `sorted(fresh[i::n])` for a stable file). Spec text: "CANopen about 50 (up to 51)".

========== Finding 7. "Sections no dev question uses" holds only at writing time ==========

Verdict: ACCEPT-PARTLY: report the number, do not require 0.

Reasons: the verifier searches the whole corpus, so a legitimate second location of the same text in a dev-used section is expected for some questions; for ambiguous questions the candidate sections per product are by design in dev-used sections. What the independence claim needs is that no dev fact is re-tested, and that is guarded by the evidence overlap check (re-run in `drop_overlap` after all adjudication) and the same-fact pass. A count is useful information for the operator; a hard 0 would drop good questions.

Code change in `merge_bv4`: count answerable questions (`answerability == "answerable"`) whose `relevant` contains a section in the dev evidence set (`{(r["doc_id"], r["section_index"]) for q in _v1() for r in q["relevant"]}`), print the number and the ids (final ids; with the shuffle of finding 11b these ids reveal nothing about document or category). Spec: "reported, not a failure". Add to the acceptance numbers.

========== Finding 8. Operator sample: no stop rule, not stratified, no Gate coverage ==========

Verdict: ACCEPT-PARTLY.

Reasons:
- A stop rule is operator-approved practice (BV2 item 10: more than 3 wrong of 30, redo). Accept for v3: "more than 3 wrong of the sampled questions: redo the batch or category where the wrong ones concentrate and re-score". Re-scoring is cheap and honest because thresholds were committed before (finding 4) and no one on the implementing side has seen the questions; redoing is therefore allowed even after the first run. This differs from the review's "more than 2 of 20" only by the sample size (below).
- Operator reading all ~75 Gate questions: REJECT as a requirement. The operator accepts only at the end and has a deadline; reading 75 items is a heavy ask and the operator's own wording was 「隨機 30 題」. Instead, add one automatic independent audit of every ambiguous and unsupported question by a fresh Sonnet agent (same role as the BV2 "independent audit", which corrected 46 questions of 450, so a second look at the Gate labels is worth about one agent call). The audit checks the label (is it really unsupported: search the corpus again with at least three different keyword forms incl. English and Chinese; is it really ambiguous: does the answer differ by product or mode; is the relevant set complete), writes keep/rewrite/drop decisions in the existing `samefact/` decision format (so `apply <batch> samefact` handles them; rewrites go through blind re-verification), and returns counts only.
- Stratify cheaply: the operator sample = the 20 of the spec (14 agreed / 6 adjudicated, seed 0) + 4 ambiguous + 4 unsupported (seed 0) + every unsettled one, 28 + unsettled.

Spec change (item 4): sample of 28 as above, stop rule "more than 3 wrong: redo and re-score", plus the audit step in item 3 (before merge).

Code change: `sample()` bv4 branch adds the 4+4: use `_drafts("holdout")` to look up the category of agreed/adjudicated ids and draw with the same `rng`. About 6 lines; drawn after the 20 so the 20 do not change.

========== Finding 9. "Same fact" undefined for non-answerable questions; ambiguous evidence collides with dev ==========

Verdict: ACCEPT. Real and more serious than the review says.

Evidence: `unsupported` has `relevant: []`, so `benchmark.overlap` sees nothing; nonanswerable writers get no dev list (correct per BV2 item 5), so they will repeat dev topics (price, warranty, lead time). Ambiguous questions list a candidate section per product (2-6 sections each in dev) and their evidence strings are typically the same rated-torque or speed lines that dev answerable questions test, so `overlap()` flags them and `drop_overlap` drops them: a large silent loss in a Gate category.

Spec change (item 2): "Non-answerable questions: the same-fact rule is 'same attribute or topic as a dev question of the same category' (an unsupported question about warranty repeats a dev unsupported question about warranty). The evidence-overlap check (BV2 item 6) is applied inside two classes: ambiguous against ambiguous, everything else against everything else. An ambiguous question is not a fact test and does not collide with an answerable question that happens to cite the same section."

Code change: `overlap()` and `drop_overlap()` in bv2.py (both build `benchmark.overlap(_drafts("holdout"), _v1() + _drafts("dev"))`) go through one helper `_overlap_pairs()` that calls `benchmark.overlap` once per class, splitting both the holdout list and the reference list by `q["category"] == "ambiguous"` (bv4 only; in bv2 mode keep the old behaviour so BV2 tests stay valid). About 6 lines.

Same-fact brief for the 3 non-answerable batches (and the others): reads v2 dev, the bv4 drafts, overlap.json; rule above; replaces or drops; replacement rows blind-verified; no recheck loop (no evidence strings to recheck; the agent that writes the replacement reads the dev list and the other v3 drafts).

Angle words (reduces collisions inside v3 without topic leaks): each non-answerable writer brief gets one generic angle, set by the main thread from this fixed list by batch order: "mechanical and thermal limits", "electrical, communication and software setup", "commercial, certification and operation". These are generic and carry no holdout content; the main thread does not choose or see any question topic.

========== Finding 10. Bench4.json comparison underspecified ==========

Verdict: ACCEPT (all four points; definitions kept small).

Spec change (item 5):
1. "More than one question's share" = EvidenceHit@6 of the chosen path lower than the base by more than 1/n_answerable_scored, or the paired bootstrap 95 % interval of the EvidenceMRR difference (chosen path minus base, same bootstrap as the Dense-2 selection) entirely below 0. Either is a finding for the operator; no retrieval choice changes.
2. Candidates scored: `bm25+granite` (base), the Dense-2 selection, the Rerank selection, and `bm25+bge-m3` as record-only (BV2 acceptance decision 3, 「每階段都記錄 bge-m3」).
3. Minimum n of 8 per reported category in `Bench4.json`; `retrieve.seal` keeps `by_category`, so a category with 1-3 questions would leak a per-question score (v3 MIT exact_spec has 1 question in the plan). Categories with n < 8 are listed as "n < 8, not reported".
4. The reported count is `n_answerable_scored` as scored (not "about 110"). With escalation dropped (finding 3) the answerable and scored counts agree.

Code consequence (belongs to the Bench4 runner that does not exist yet): load `HOLDOUT_V3` as the single set; score the four paths; after `retrieve.seal`, drop `by_category` entries with `n < 8`; test the n < 8 rule on a toy result.

Gap the review missed (added): question vectors for the new file. embed.py line 87 lists only `BENCH_V2` and `HOLDOUT_V2` questions; scoring v3 needs v3 question vectors for every model the paths use (granite, bge-m3, Dense-2 selection). Spec adds: "question vectors for holdout_v3 are embedded locally, no external API, and embed prints counts only". Code: add `benchmark.HOLDOUT_V3` to that tuple (guarded by `.exists()`), and confirm the earlier result files stay byte-identical (the vector store is keyed by question text, so adding strings should not change old rows; the byte-identical test proves it). Check that no embed error message prints question text.

========== Finding 11. Leaks and sealing weak spots ==========

11a. `args.batches` makes the main thread read plan.json, which lists the fresh CANopen sections per batch.
Verdict: ACCEPT. Since there is no Workflow tool the main thread builds the briefs itself. Briefs name the batch only ("your batch is ho4-H06; read its record (kind, quotas, roles) in plan.json yourself and your sections in src/ho4-H06.txt"). The batch names and kinds are fixed by the deterministic order of `plan_bv4` (H01-H04 pji57, pji78, pji106, mit; H05-H07 CANopen; H08 cross; H09-H11 non-answerable; H12 spare), so the main thread needs no file. `plan` prints counts only (it does); the main thread does not open plan.json or the work dir. No Haiku intermediary needed.

11b. Final ids follow batch order, so an id list of failures leaks document and category.
Verdict: ACCEPT, the best single fix in the review. Code: in `merge_bv4`, before numbering: `random.Random(SEED).shuffle(new)` (deterministic, `SEED = 0`; `new` is built in plan order, so identical runs give identical files). The `idmap`, `sample` and `sheet` use draft ids as keys and are not affected.

11c. Gate and Bench4 on v3 must report aggregates only.
Verdict: ACCEPT. Spec item 5: "Bench4 and Gate on holdout_v3 print and store aggregates only: no per-question decisions, no failing-id lists, no `rows`/`non_answerable` (retrieve.seal), no re-run after a look at a result to change anything; roadmap rule 1 applies." Gate code on v3 must not write `non_answerable` rows (the existing `benchmark.run` returns them; seal drops them).

11d. `holdout_v3.jsonl` sits in the working tree.
Verdict: ACCEPT as a spec sentence (no code). It is tracked in git like holdout_v2; CLAUDE.md already says only explicit paths. Spec: "stage only `eval/holdout_v3.jsonl` by path; rag-reviewer is told not to open `eval/holdout_v3.jsonl` or the sealed directory and reviews ids, counts, `--validate` output, code and briefs." (The review's reference to "item 13" points to nothing in the spec; the sentence goes into item 4.)

========== Finding 12. Minor items ==========

Clean items: noted, nothing to do.

Corrections:
- Plan totals 161 / 51: ACCEPT. Item 1 now says "CANopen up to 51" and the new total about 186 (finding 4).
- doc_form count: ACCEPT. `merge_bv4` prints the number of questions whose notes carry `doc_form:` (numbers only); spec: "at least 10, shortfall listed". Plan keeps 5 per CANopen batch, so 15 are asked.
- `plan_bv4` re-run overwrite guard: ACCEPT (finding 5, change 2).
- `merge_bv4` should print the overlap count and compare category counts with the plan: ACCEPT, numbers only (overlap must be 0; category counts in finding 5).
- Tests: ACCEPT. Spec item 6 now names them: bv4 plan (quotas, spare flag, no section used by dev evidence in the CANopen pool, prefix, size-sorted dealing, refuses with drafts present); `overlap` class split (an ambiguous question and an answerable question on the same evidence do not collide; two ambiguous ones do); a toy run of `plan`, `merge`, `sample`, `sheet` with `bv2.WORK` patched to a tmp `.../bv4` (so `WORK.parent` sheet output stays in tmp) and `benchmark.HOLDOUT_V3` patched to a tmp file (else `merge_bv4` writes the real file); merge shuffles deterministically (same input twice gives the same order, ids do not follow batch order); validate on a toy holdout prints ids only; Bench4.json sealing incl. the n < 8 rule; embed includes v3 questions when the file exists.
- Overlap with holdout_v2 allowed: ACCEPT as a spec sentence. Decisions on holdout_v2 saw aggregates only (BV2 item 9), so a repeated v2-holdout fact does not leak a question, but it also means v3 is not independent of facts that gated earlier stages on aggregate level; state it so "blind" is not read as stronger than it is.

========== What the operator needs at acceptance ==========

Verdict: ACCEPT, all six lines, added to item 4 as the acceptance numbers: category counts vs plan and the shortfall list; writer/verifier agreement rate, number adjudicated, unsettled, replaced by the same-fact pass, dropped, corrected by the Gate-category audit; evidence overlap (must be 0), answerable questions with a dev-used section (reported), number with doc_form; the 28 sample questions with the stop rule; the Bench4 table with intervals and `bm25+bge-m3` recorded; one line on what the Gate target on v3 can and cannot show (finding 3 and 4). Counts and the table only; no question text enters the report.

========== What a reviewer cannot check ==========

- Procedural claims (writers did not read eval files or the retriever; agents returned only ids and counts): ACCEPT the review's fix, in a cheaper form. The main thread saves the agent briefs it sent and the counts the agents returned (no question text, they return none) in `reviews/2026-10-25-Benchmark4-agent-log.md` and hands the file to rag-reviewer. Nothing more is checkable.
- Main thread never read the sealed work dir: remains an assertion by claude_2; no file permission can stop a same-user process. The spec says so in one line.
- Gate thresholds not tuned on v3: ACCEPT, make checkable by committing the thresholds before the first v3 score and quoting the commit hash in the Result (finding 4).

========== Ordered spec edits (MILESTONES Benchmark-4 section) ==========

1. Item 1: remove `escalation` and its explanation; ambiguous 30, unsupported 45; CANopen "about 50 (up to 51)"; total about 186; one spare non-answerable batch; no `known_errata` as before.
2. Item 2: same-topic rule for non-answerable questions; evidence overlap runs inside two classes (ambiguous / the rest); sentence on holdout_v2 overlap and what "blind" means.
3. Item 3: all briefs and commands use the bv4 work dir and `--stage bv4`; briefs are self-contained, same-fact brief reads only v2 dev and bv4 drafts; writers read batch records from plan.json themselves; generic angle words for the 3 non-answerable batches; added step: one Gate-category audit agent after the same-fact pass, before merge; shortfall rule and the single spare-batch top-up; briefs and returned counts saved to `reviews/2026-10-25-Benchmark4-agent-log.md`; the main thread does not open plan.json or the work dir.
4. Item 4: operator sample 20 + 4 ambiguous + 4 unsupported + unsettled, stop rule "more than 3 wrong: redo the concentrated batch or category and re-score"; the acceptance numbers list; `git add eval/holdout_v3.jsonl` by path only; rag-reviewer does not open the file or the sealed dir; question vectors embedded locally.
5. Item 5: scored once after Dense-2 and Rerank, paths `bm25+granite`, Dense-2 selection, Rerank selection, `bm25+bge-m3` record-only; the definition of a finding (finding 10); aggregates only, no failing ids, categories with n < 8 not reported; the target criterion (point estimate >= 90 %, k/n and Wilson interval, PASS rate on answerable, ESCALATE not evaluated); thresholds committed before the first v3 score with the hash quoted; a miss is a finding and thresholds are not retuned on v3.
6. Item 6: the test list of finding 12.
7. Result (when done): the acceptance numbers.

Operator decisions needed: none. Everything above stays inside the delegated spec details. The two things that touch operator wording are handled by keeping it: no second question per erratum (finding 3), and the "each >= 90 %" threshold stays a point-estimate criterion (finding 4).

========== Ordered code changes (eval/bv2.py unless stated) ==========

1. `sample()`: fix the final print (finding 2); bv4 branch adds 4 ambiguous + 4 unsupported draws after the existing 20 (finding 8).
2. `plan_bv4()`: refuse when drafts exist; CANopen pool sorted by size before dealing; `BV4_NONANS = [{"ambiguous": 10, "unsupported": 15}] * 3` and no escalation; spare batch flagged `spare=True`; planned totals exclude spare.
3. `overlap()` / `drop_overlap()` via one `_overlap_pairs()` helper that splits by class in bv4 mode.
4. `merge_bv4()`: deterministic shuffle before numbering; print per-category counts against the plan (non-spare), overlap count (must be 0), doc_form count, answerable questions with a dev-used section (count and final ids). Still prints only error ids.
5. embed.py: include `benchmark.HOLDOUT_V3` when it exists in the question list (line 87); check old results stay byte-identical.
6. Bench4 runner (new, with Dense-2/Rerank code): four paths, seal, drop categories with n < 8, paired bootstrap against the base, finding flag as defined; no rows or failing ids.
7. Gate report on v3: Wilson interval helper, PASS rate on answerable, ESCALATE line, aggregates only.
8. test_rag.py: the tests in finding 12.
9. Not changed: eval/bv2_workflow.js, benchmark.py (the `ho4-` prefix and sealed-name checks already work), pipeline.py (update already covers HOLDOUT_V3), retrieve.seal.

Cost note: about 12 writer batches, 12 verifiers, 1-3 adjudicators, 3 same-fact agents, 1 audit, and at most 1 spare batch run; about the BV2 scale, and the code is under 40 lines.
