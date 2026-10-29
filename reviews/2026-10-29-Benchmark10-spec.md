# Benchmark-10 spec review: fault-finder (DRAFT rev 1)

- Date: 2026-10-29
- Reviewer: fault-finder agent (Claude, fresh context, read-only). The only file written is this one.
- Draft: `/data/tmp/claude-1000/-data-Dexmart-rag/df4e50a7-2a0f-426c-ae92-5a8d78e39878/scratchpad/benchmark10-spec.md`
- Draft sha256: `e8be535d9ba5a93218593fab44d387f49e5399350485428e807816411a383f52`
- Read: rag/CLAUDE.md; COLLABORATION decisions 1–16; PIPELINE §三 and §八; MILESTONES Benchmark-8 (whole section, including every Result note), Lookup-1 Result (rulings 1–9), Generation-1 items 0, 12–17 and 21 and its Result; `eval/bv2.py` (bv8 `apply`, bv9 block); `llm1.py` (`CODE`, `_part1_now`, `code_sha`); `gpu.py` (`F2_CODE`, `f2_check_part1`); `gen1_sealed.py`, `gen1_sets.py`, `sealed_replay.py`, `gen1_host.py`, `package.py`, `lookup.py`, `deploy/config.py`; `index/lookup.jsonl`; `reviews/2026-10-29-Benchmark8-agent-log.md`; and the id fields of holdout_v1, holdout_v2 and the dev sets.
- Not opened: holdout_v3, v4, v6 and v7*; `index/gpu-sealed*`; `/home/ben/dexmart-rag-sealed/`, apart from grepping `OLDS` in `bv8/gen8.py`. No question text was printed.

**Wilson numbers: verified correct, not a finding.** Recomputed with the two-sided 95 % Wilson interval:
- n ≈ 900 for "met" at 0.964;
- lower bound 0.936 at n = 300;
- upper bound 0.945 for 90 / 100;
- 0-error upper bounds of 3.7 % (n = 100), 2.5 % (n = 150) and 1.3 % (n = 300);
- "met" reachable from n = 73;
- 765 error-free answers for ≤ 0.5 %;
- all-correct lower bounds of 0.84 at n = 20 and 0.72 at n = 10.

---

## BLOCKER

### 1. The new set and store names fall outside every sealed-path guard except `benchmark.sealed()`

**Evidence**
- Item 1 relies on "every file name starts with `holdout`, so `sealed()` prints ids only". That covers printing only. The guards that stop **code from opening** sealed files do not match the new names:
  - `gen1_sealed.py:13` `PATTERN = holdout_v(3|4|6|7[^/]*|8[^/]*)\.jsonl|gpu-sealed|dexmart-rag-sealed`. `holdout_v9_fact.jsonl` and `holdout_v9_gate.jsonl` do not match, so Generation-1's audit-hook test (`watch()`) would not flag a CLI that opens them.
  - `lookup.py:37` and `deploy/config.py:18` `SEALED` stop at `holdout_v7`. `package.py:36` `SEALED` lacks even v7.
  - `gen1_host.py:844` `SEALED_RE` routes only `records_(v7a|v7b|v8)`, so result-tarball members for `v9f` / `v9g` would not be routed to `index/gpu-sealed-*`.
  - `sealed_replay.py:36–38` has keys v7a / v7b / v8 only.
  - `gen1_sealed.ALLOWED` exempts `bv9/gen9.py|plan.json`. Item 16 re-binds 0(c) to the gen10 hashes, so the exemption must move to `bv10/gen10.py` and the bv10 `plan.json`.
- Item 22 mentions the store renames and "p3 refusal tests", but names none of the guards above. Item 20 tests none of them.

**Fix:** list every guard in items 1 and 22: `gen1_sealed.PATTERN` / `ALLOWED`, `gen1_host.SEALED_RE`, `sealed_replay` keys, `lookup.SEALED` and `deploy/config.SEALED`. For `package.SEALED`, either extend it or record why not, because `package.py` is a frozen blob. Add a test that opens each new path under `gen1_sealed.watch()` and expects a hit. Alternatively, keep the new names inside the existing patterns (`holdout_v8_*`, `holdout_v7_*`), which needs no guard change.

---

## MAJOR

### 2. The "holdout_v1 gap" is false; holdout_v1 is already inside v2 dev

**Evidence**
- All 50 ids of `eval/holdout_v1.jsonl` (`ho2-`) are in `eval/benchmark_v2_dev.jsonl`, whose prefix counts include `ho2: 50`. The `question` field is identical for all 50. This was checked by ids and field equality; no text was printed.
- The Benchmark-8 topic agent even cited `ho2-051` (agent log line 379), which it read through v2 dev.
- The draft's table says "None are in v2 dev or holdout_v2. **gen8 `OLDS` omitted it, a Benchmark-8 reference gap**". Item 4 calls it "added: the Benchmark-8 gap", item 14 says it "closes the holdout_v1 gap", and Choice 6 relies on it.

**Consequences**
- The reference total 1,428 double-counts 50 rows. The correct figure is **1,378** (1,347 references + 31 reserved candidates).
- "CANopen ≈ 541" and "MIT ≈ 116" are inflated by 19 and 7.
- The hf8 rows have no unchecked-reference gap, so item 14's recheck against holdout_v1 adds nothing.

**Fix:** correct the table, items 4 and 14, and Choice 6. Keep holdout_v1 in the bundle only if deduplicated by id; otherwise drop it. Recompute every count derived from 1,428.

### 3. The caps make the lookup pool far smaller than the draft assumes

**Evidence** (from `index/lookup.jsonl`)
- All 1,396 lookup rows sit in **55 sections**:

  | Table | Sections | Keys |
  |---|---|---|
  | T1 | 1 | 9 |
  | T2 | 1 | 16 |
  | T3 | 1 | 19 |
  | T4 (SDO abort) | 1 | 31 |
  | T5 (EMCY) | 1 | 35 |
  | T6 | 4 | 64 |
  | T7 | 22 | 55 (index-level) |
  | T8 | 2 | 2 |
  | T9 | 4 | 8 |
  | T10 | 18 | 66 |

- T7's 798 rows are 55 objects × drive families × sub-indices, not 798 independent facts. The Reading line "the lookup tables, mainly the per-family T7 rows … are the largest likely pool" misreads this.
- Item 7c allows at most 3 facts per `(doc_id, section_index)` and at most 1 per lookup key. That bounds lookup-derived assignable items at about **3 × 55 ≈ 165 before any USED marking**:
  - T1–T5 give at most 3 each, so 15 in total, of which the 66 SDO-abort and EMCY keys give at most 6;
  - T6 gives at most 12, T7 at most 66 and T10 at most 54.
- Against that, the formula draws on lookup facts for I-COND 30, I-ABSTAIN 30 (identifier-based), F lookup 60 and part of the trap and condition strata.
- **Condition-dependent facts span only 155 distinct keys** (my recompute; see finding 11). With 1 fact per key and the per-section cap, I-COND plus F `type:cond` share a small, section-concentrated pool.
- The draft does not say whether the section and key caps apply per set or across F, G and I together.

**Fix**
- State the cap-implied ceiling per stratum in the S1 report.
- Decide now whether the caps apply across sets.
- Consider a per-(table, key) cap for lookup facts, with a section cap on table sections of about 6, rather than the prose cap of 3. That is a correlation trade-off and should be disclosed.
- Pre-register what happens when F lookup ends below 30. The G1a positive-use floor of ≥ 8 rows reaching `final` PASS and the ruling 8 k / n both depend on it.

### 4. The F lookup stratum changes Lookup-1 ruling 8 and G1a, while claiming neither changes

**Evidence**
- Item 22 makes "the F lookup stratum (new rows plus eligible hf8 lookup rows)" the population for ruling 8 and says it "includes `in_lookup: false` table facts … Its rule is unchanged".
- Ruling 8(b) is pre-registered coverage, pooled with dev 64 / 66. Coverage is defined on questions with an eligible Lookup-1 record (Lookup-1 18(e); the "single value" eligibility excludes merged-cell and range rows). An `in_lookup: false` fact has no record, so it is a guaranteed miss. Adding such facts changes the denominator of a rule pre-registered with dev results known.
- G1a positive use counts "F questions reaching `final` PASS **with lookup rows**". `in_lookup: false` facts can never count, so they dilute the 30-question stratum sized for G1a.
- `source: lookup` enumerates only typed `name / data_type / access / reference_value / default`. The kinds `can_id` (19 rows) and `mit_error` (16 rows) are notes-only, and 40 rows have no typed scalar at all. So MIT error codes, the kind behind both Lookup-1 dev coverage misses (bv2-031 / bv2-032), become `prose` facts and never enter the lookup stratum.

**Fix**
- Define the ruling 8 / G1a stratum as facts whose evidence lies in a record that is **eligible under Lookup-1's eligibility rule**, notes-only kinds included.
- Report `in_lookup: false` table facts as a separate "extraction gap" stratum outside ruling 8, so the coverage-gap measurement is kept without changing a pre-registered rule.
- Size the eligible-record stratum, not the mixed one, against the G1a floors.

### 5. Gold values for `in_lookup: true` facts come from the parser that the set is meant to test

**Evidence**
- Item 3a builds lookup facts from Lookup-1 records. Item 3e admits a value only if it "occurs verbatim … in its section's chunk text". The records were parsed from those same chunks, so this check is nearly tautological. It cannot catch a value attached to the wrong row, column or attribute, which is exactly the wrong-record error ruling 8(a) must measure blind.
- The evidence auditor (step 11) checks "row against the evidence", but if the evidence string is the parser's `row_text`, a column-shift error passes.

**Fix**
- Admit a lookup fact as gold only when an independent prose-extraction tuple (item 3c, blind to lookup) for the same item and attribute agrees on the value.
- Exclude and count disagreements, and report them as a Lookup-1 finding.
- The auditor's brief should read the chunk text, never `row_text`.

### 6. ABSTAIN and I-ABSTAIN topic generation repeats the mechanism that collapsed in Benchmark-8

**Evidence**
- The audit's diagnosis was that writers who cannot see dev pick the salient items. The inventory fixes this for facts, which can be enumerated.
- ABSTAIN topics cannot be enumerated. Item 3d keeps "topic-proposal agents read the corpus and the product list only, without reference sets", which is the Benchmark-8 design that kept ABSTAIN 4 / 40 and generic 2 / 20.
- No proposal volume is pre-registered, so the generic PJI ABSTAIN class that E depends on (item 15) is likely to collapse again.
- Proposers are on the sealed side. Showing them the list of topics already used (reference topics, not system outputs) as negatives leaks nothing to the system. It only breaks the "no examples" rule from Benchmark-8 item 7, which decision 16 lets claude_2 change.

**Fix:** pre-register a proposal volume, for example ≥ 5× the class target per scope (generic, each PJI product, each manual). Then choose one of two remedies:
- (a) proposers see the USED-topic list as "do not propose";
- (b) generate topics systematically from the attribute schema: attributes stated for some products or objects but absent for the asked one, confirmed by the absence audit.

Record the choice under decision 16.

### 7. Representativeness: the operator's criteria end up judged on a long-tail set

**Evidence**
- Generation-1 items 12 and 14 judge "answered ≥ 0.95" and "error ≤ 0.005" on part B only. Item 22 moves that to F ∪ eligible hf8.
- By construction, F contains only facts no dev or holdout question asks. Its weights are design choices: lookup about 60 of 280, `type:cond` ≥ 10 %, per-cell caps and the priority order. They do not follow customer traffic.
- The draft discloses this (item 8), but it does not change how Generation-1 labels or reports the verdict. A "not met" on F would read as "the system fails the operator's criterion" when it measures a different population.
- hf8 rows come from a different sampling design: writer-chosen salient facts that survived same-fact. They are pooled into F without separate reporting.

**Fix:** item 22 should amend Generation-1 item 14 so that:
- every F verdict is labelled "long-tail blind estimate";
- dev (common facts, not blind) is shown beside it;
- verdicts are also reported per stratum (lookup-eligible / prose / cond / extraction-gap / hf8 / `doc:pji`);
- a report-only writer or verifier flag "plausible customer question (yes / no)" is counted, so that the skew is quantified, not only stated.

### 8. N13 over I-COND rows can trip Gate-2's hard violation on rows that are underspecified by design

**Evidence**
- Item 17 pools I-COND into N13: "gold PASS with base not ABSTAIN and final ABSTAIN".
- I-COND questions deliberately omit the condition. They are the rows most likely to get `base` CLARIFY with LLM-ANS "no" (several candidate rows, no stated family), which is exactly what Gate-2 turns into ABSTAIN.
- Under N13 > 0 → not met, a single such row fails Gate-2, even though ABSTAIN on an underspecified question is not the "lost answerable question" the rule protects.

**Fix:** count N13 over unconditionally answerable gold-PASS rows only: F, PASS control and trap PASS. Report I-COND PASS → ABSTAIN separately (report-only), or state explicitly that it counts and why.

### 9. Item 11's condition rule refuses every I-COND row, and I-COND / F can share a key

**Evidence**
- Item 11: "When a PASS row's fact is `cond:family` … the question must name the condition … Otherwise the row is refused." I-COND rows are gold PASS, carry `cond:family` facts, and omit the condition by definition (item 12). So the rule refuses the whole class.
- Item 3a splits a condition-dependent key into one fact per value. An I-COND question asks the key without a condition, so its unit is the **key**. Marking per value lets an I-COND item be "UNUSED" while dev already asks one family's value of the same key.
- "One inventory and one assignment keep a fact from appearing in both F and I" holds per value fact only. A DEV-value fact can go to F `type:cond` while another value of the same key goes to I-COND. The I-COND answer then contains the F answer, which is a within-set leak that the 3-gram and near-duplicate steps may not catch across languages.
- Context conditions (`CONTEXT_VARIANTS` 117 in Lookup-1) have no token list that the script can check. `BV9_FAMILY_NAMES` covers families only.

**Fix**
- Exempt `class:i-cond` from the item 11 rule.
- Make the I-COND inventory item key-level: it is USED if any of its value facts is USED.
- Assign keys exclusively across F and I.
- Define the checkable token list for mode and setting conditions, or restrict `type:cond` to families.

---

## MINOR

### 10. The `eval/benchmark.py` "doc / code discrepancy" can be resolved now, and claude_2 should resolve it
- `llm1.CODE` (llm1.py:63) and `gpu.F2_CODE` (gpu.py:1258) are used only in `git status --porcelain` clean-tree checks when part 1 is written (llm1.py:805, gpu.py:1267).
- `freeze_part1_status()` compares `_part1_now()`, which hashes `code_sha()` over named llm1 functions (llm1.py:774–778), not `eval/benchmark.py`. `f2_check_part1()` hashes paths, short refs and the detector source.
- So both statements are true: the file is listed, and it is not hashed. Re-running the two status functions, as item 1 plans, would not settle the question either way.
- Record this resolution in rev 2, not as an open item. Avoiding the file is still fine.

### 11. The lookup atomic-fact counts depend on an unstated definition
- My recompute counts typed `name / data_type / access / reference_value / default` per key, with sub-indices as part of the key:
  - 423 distinct keys, 985 facts (name 379, data_type 248, access 182, reference_value 167, default 9);
  - 170 facts that differ across rows, spread over 155 keys.
- The draft gives 410 keys, 952 facts and 195 differing.
- Item 3a should state the key identity (with or without sub-index; 160 indices vs 300 object keys) and the attribute list, and whether `notes`, `range`, `unit` and `typed_caution` count. Finding 3's "1 fact per lookup key" is ambiguous until then.

### 12. Item 13's reserved-row logic cannot fire
- The 19 held rows' items are marked `RESERVED` (item 4), and RESERVED items are not assignable (item 5c). So "when it matches an item assigned to a new slot, the bv8 row is kept and the slot goes back to the reserve" can never happen.
- Either drop the branch, or define the mapping at assignment time: a RESERVED item that is assigned gives way to the held row.
- A precedence rule is also missing: when a reference and a reserved candidate both match an item, USED should win.

### 13. Document discrepancies to record rather than resolve silently (rag/CLAUDE.md)
- **hg8-G02-01.** MILESTONES Benchmark-8 ruling 2 says "G02-01's status is restored". The agent log (lines 405 and 409) says it was blocked and not restored. The draft follows the log.
- **Part A count.** The MILESTONES note "merge-eligible part A: CLARIFY 16 … trap 10" (31 rows) is an earlier state. The draft's 19 matches the agent log's final state (line 493).
- Cite the log line and flag both MILESTONES texts as superseded in the dated line item 0 adds.

### 14. "Met is out of reach" is a prediction, not a rule
- Item 7a's "'met' is out of reach at any n this corpus can give" and item 22's "never 'met' below n ≈ 900" hold only if the observed rate is 0.964.
- At n = 280, 274 answered (0.979) gives "met"; at n = 300 it takes 293.
- F's upstream ceiling is unknown, because long-tail retrieval can differ from dev. Word both statements as expectations, so the D2 rule stays the only verdict rule.

### 15. The Gate-2 loss bound is not "never looser than §八 12" in absolute terms
- ⌊C_b / 20⌋ = 3 at C_b ≥ 60, which is more than §八 12's absolute 2. In practice C_b ≤ about 36, but Choice 2's wording is wrong.
- Use `min(2, ⌊C_b / 20⌋)`, or reword to "never looser than 2 / 40 as a rate".

### 16. The tooling lock omits the inputs the inventory is derived from
- Item 6f locks code and the plan, but not `index/lookup.jsonl` (gitignored), the chunk file or `lookup.py`.
- Lookup-1.1 has landed (72c9c7a). Any later Lookup patch or re-chunk mid-run would silently shift the inventory and the item 11 provenance checks.
- Add their sha256 to `lock`.

### 17. The agent-call estimate is low and the inventory size is assumed
- "~2,000 items" is not derived.
- The phase-3 count of about 200 calls covers roughly 49 ten-row batches × 7 to 8 agent roles: writer, verifier, adjudicator, recheck, near-duplicate, family, auditor and rewrites. That alone is about 350 or more.
- Item 6c also needs a fresh canary set for every comparison batch in phases 2 and 3, plus reruns of voided batches.
- Expect 500–650 calls. Give the estimate as a formula of the S1 counts.

### 18. The canary and recall measurements rest on unverified LLM judgements
- The negative near-miss canary's truth ("different attribute or condition") is itself one agent's output. Have the auditor spot-check a sample of canaries.
- Extraction "recall" is agreement between two extractions (matched / union) over about 5 batches of correlated tuples. Call it agreement, and report it as a nominal interval.

### 19. S1 granularity versus Generation-1 work running in parallel
- Item 22 lets Generation-1 dev prompt work proceed during this stage. The S1 report gives the main thread composition by table, attribute and kind, so it knows the blind set's emphasis while prompts can still change.
- This does not tune on outcomes, but it should be disclosed. Alternatively, give the main thread document × class totals only, until Generation-1 freeze part 1 is committed.

---

## Decision 16 boundary check (no finding)
- Nothing operator-reserved is decided:
  - no GPU or host command;
  - no new external service (Codex A gets the spec, counts and audit counts, which decision 2 allows);
  - no budget, IT or go-live item.
- Replacing the floors, relaxing B1, restating the Gate-2 rule, changing novelty and sizes, and folding in Benchmark-9 (re-binding 0(c) before boot 1) are within decisions 12, 13 and 16, and each is dated.
- Nothing is pushed to the operator that claude_2 should decide. The only deferred item is finding 10, which claude_2 can close now.
- The integrity floors hold in the design: no outputs are used for selection, raw data is kept, "not established" is stated, and zero tolerance for severe errors is kept.

## Verdict

**Not ready for Codex review A. Revise to rev 2 first.**
- 1 BLOCKER (sealed-path guards, finding 1).
- 8 MAJOR:
  - one false repository fact (holdout_v1, finding 2);
  - lookup-pool feasibility under the caps (finding 3);
  - ruling 8 / G1a population change (finding 4);
  - circular lookup gold (finding 5);
  - ABSTAIN topic generation unchanged (finding 6);
  - representativeness reporting (finding 7);
  - N13 over I-COND (finding 8);
  - the condition rule refusing I-COND and the F / I key overlap (finding 9).
- 10 MINOR.

The fact-inventory approach, the tool fixes (drop as status, `matched_ref`, canaries, pilot, reconciliation, lock) and the statistics are sound in design. The defects above are fixable in the spec without re-planning the stage.
