## Benchmark-10（事實清單重建盲測題）— rebuild the blind evaluation sets from a corpus fact inventory: factual set, Gate behaviour set and identifier set (Benchmark-9 folded in) (DRAFT rev 1, 2026-10-29, claude_2 under COLLABORATION decisions 12, 13 and 16; not yet reviewed: fault-finder and Codex review A pending)

Sources (binding):
- COLLABORATION §6, operator decisions 2, 5, 7, 8, 11, 12, 13 and 16. Decision 16 hands the evaluation rules to claude_2: the Gate-2 rule (§八 12–17), the blind-set floors and novelty rules (10a–10e), the set sizes and the acceptance numbers. The integrity floors stay: blind sets never tune; raw data and review texts are kept; what cannot be proven is reported as not proven; zero tolerance for severe errors.
- PIPELINE §三 「追加」 1–6; §八 3, 6–17 with 10a–10e (restated in item 17 below).
- MILESTONES Benchmark-8 (whole section, including every dated note in its Result), Benchmark-7 (LLM-1 item 7 and its Result), Lookup-1 (Result, rulings 1, 8 and 9), Generation-1 (items 0, 12–17 and 21, and its Result).
- `reviews/2026-10-29-Benchmark8-agent-log.md` (counts per step).

### Why

1. **Benchmark-8 collapsed.**
   - Part B (factual) planned 150 questions. 147 survived every step before same-fact. Same-fact dropped about 136. F17 ran once and lost 9 of 10. **12 were sealed** (`eval/holdout_v7_fact.jsonl`, commit 89ef9f0).
   - Part A (Gate behaviour) planned 160 and holds 19: CLARIFY 10, ABSTAIN 4 (generic 2), trap 4, PASS control 1. It is short of its hard floors and was never merged.
2. **The audit found real exhaustion.**
   - 28 of 30 sampled part B drops were the SAME fact, and 0 of 30 were wrong drops (Wilson 95 % [0, 11.4 %]).
   - Writers who cannot see dev pick the salient facts, and dev plus the old holdouts already ask most of them.
   - So the fix is how facts are **chosen**, not the same-fact rule.
3. **The tooling had defects.** These must be fixed before any rebuild:
   - `apply` deleted dropped rows (`del qs[i]`, `eval/bv2.py` line 893). One wrongly dropped row (hg8-G02-01) could not be restored.
   - No drop recorded a matched reference id (0 of 217).
   - The drop counts did not reconcile: the samefact files hold 148 part B drops, but 136 were reported.
   - Shared tooling (`eval/bv2.py`) was edited by another workstream while a run was live.
4. **Generation-1 cannot run its blind scoring.**
   - Its precondition 0(b) is "not met" (Result, commit 26c2af7).
   - The Gate-2 freeze 0(e) waits for part A.
   - The G1a rule needs F15–F16 lookup questions, and only 3 of 20 survived.

This stage builds and seals the sets. It runs no pipeline, produces no system output and scores nothing.

### Repository facts this spec depends on (computed 2026-10-29 by claude_2 from files the main thread may read; no question text read or printed)

| Quantity | Value |
|---|---|
| Corpus | 311 chunks |
| `canopen` | 192 sections, 257,929 chars, 97 sections with ≥ 300 chars |
| `mit` | 18 sections, 7,159 chars (7 with ≥ 300) |
| `pji57` | 13 sections, 8,114 chars |
| `pji78` | 13 sections, 8,139 chars |
| `pji106` | 15 sections, 9,148 chars |
| Dev-used sections (`llm1.dev_sets()`) | canopen 141 / 192 (the unused ones hold 7,196 chars); mit 17 / 18; pji57 13 / 13; pji78 13 / 13; pji106 14 / 15 |
| Lookup-1 (`index/lookup.jsonl`) | 1,396 rows in 90 tables; by table T1 9, T2 16, T3 19, T4 31, T5 35, T6 64, **T7 798**, T8 16, T9 288, T10 120; by kind object 1,286, emcy_code 35, sdo_abort 31, can_id 19, mit_error 16, parameter 9; by document canopen 1,371, mit 25 |
| Lookup keys | 410 distinct keys (5 T10 rows have no key); 160 distinct object indices, 300 object keys counting sub-indices |
| Lookup atomic facts (key × non-empty typed attribute) | **952**: name 361, data_type 233, access 182, reference_value 167, default 9. **195** of them differ between rows of the same key (drive family or context): these are the I-COND candidates |
| Rows by drive family | DEV 239, BVP 239, OMSX 232, M0X 88, none 598 |
| Not in Lookup-1 | 31 tables outside the allow list (not extracted, Lookup-1 Result); 5 keyless T10 rows |
| Object indices named in question identifiers | dev 53 / 160; dev + holdout_v1 + holdout_v2 88 / 160. holdout_v3 / v4 / v6 cannot be counted by the main thread. Naming an index does not use all of its attributes |
| Dev (547) | v2 dev 300 (PASS 244, CLARIFY 16, ABSTAIN 18, ESCALATE 22); dev_en 79 (PASS 79); dev_v5 168 (PASS 146, CLARIFY 8, ABSTAIN 14). By evidence document: canopen 122 + 34 + 45 = 201; mit 31 + 10 + 10 = 51; the rest are PJI or have no evidence |
| `benchmark_v1_dev.jsonl` | its 102 ids are all inside v2 dev, so it is covered |
| holdout_v1 | 50 questions (ids `ho2-`; canopen 19, mit 7). None are in v2 dev or holdout_v2. **gen8 `OLDS` omitted it, a Benchmark-8 reference gap** |
| holdout_v2 | 298 questions (canopen 163, mit 20, CLARIFY 15, ABSTAIN 16, ESCALATE 21) |
| holdout_v3 / v4 / v6 (from MILESTONES Results; not opened) | v3 185 (111 answerable: CANopen 51, MIT 15; CLARIFY 19, ABSTAIN 55); v4 204 (canopen 107, mit 23); v6 113 (mostly PJI; ABSTAIN 38, CLARIFY 5) |
| Reference questions in total (item 4) | 547 + 50 + 298 + 185 + 204 + 113 + 12 (hf8) + 19 (held part A) = **1,428** |
| References per manual | CANopen ≈ 541 answerable; **MIT ≈ 116 questions on a 7,159-character manual** |
| Benchmark-8 survival | non-novelty steps 147 / 150 (0.98); same-fact 12 / 147; lookup batches 3 / 20; MIT 1 / 25 |
| Benchmark-9 state | `bv9/` holds batch records and `src/` only. The draft, verify, adjudicate, samefact, topic, neardup and audit folders are empty, so **no question has been written**. `GEN9_SHA256` is committed in `gen1_sets.py` (36e2c88); Generation-1 0(c) is marked met by that commit |

Reading:
- MIT and the three PJI manuals are expected to have almost no unused facts.
- The lookup tables, mainly the per-family T7 rows and T9 / T10, are the largest likely pool of unused atomic facts.
- The inventory measures all of this. This spec does not assume the numbers.

### Items

**General**

0. **Scope and the fate of Benchmark-8.**
   - Benchmark-10 writes three sealed sets: factual (F), Gate behaviour (G) and identifier (I, the former Benchmark-9). It also decides whether the 12 sealed hf8 rows are pooled.
   - Benchmark-8 part A is **superseded**. `holdout_v7_gate.jsonl` is never written. Spares G17 / G18 are cancelled. The 19 held rows are candidates under item 13.
   - The `bv8/` work dir stays read-only for audit. When this section is approved, Benchmark-8's Result gets one dated line: "superseded by Benchmark-10; the 12 sealed rows are pooled only under item 14".

1. **Files, ids, stores.**

   | Set | File | Ids | Expect | Store (Generation-1 boot) |
   |---|---|---|---|---|
   | F factual | `eval/holdout_v9_fact.jsonl` | `hf10-NNN` | `V10F_EXPECT` | `index/gpu-sealed-v9f/` |
   | G Gate behaviour | `eval/holdout_v9_gate.jsonl` | `hg10-NNN` | `V10G_EXPECT` | `index/gpu-sealed-v9g/` |
   | I identifier | `eval/holdout_v8_ident.jsonl` (name kept) | `hi9-NNN` (kept) | `V9_EXPECT` (kept) | `index/gpu-sealed-v8/` (kept) |
   | hf8 pool | `eval/holdout_v7_fact.jsonl` (unchanged, sealed) | `hf8-` | `Bench10_pool.json` lists the eligible ids | `index/gpu-sealed-v7b/` |

   - The I set keeps Benchmark-9's consumer names, because `gen1_sets.py` and `gen1_sealed.py` already load them (item 16 justifies the fold).
   - Every file name starts with `holdout`, so `sealed()` prints ids only.
   - **Where the set constants live.** `HOLDOUT_V9_FACT`, `HOLDOUT_V9_GATE`, the `hf10-` / `hg10-` prefixes and their language-note entries go in `gen1_sets.py` (or `bv10.py`), **not** `eval/benchmark.py`. `pipeline.py update_sets()` adds F and G; `pipeline.py` is in no freeze list.
   - **Doc / code discrepancy, reported and not resolved here.** `eval/benchmark.py` is in `llm1.CODE` (`llm1.py` line 63) and in `gpu.F2_CODE` (`gpu.py` line 1258). Generation-1 ruling 5 follows that. Benchmark-8's phase-1 Result says neither freeze hashes it, yet it edited the file (`HOLDOUT_V7_*`, `NEW_V5`).
     - Before implementation, `llm1.freeze_part1_status()` and `gpu.f2_check_part1()` are re-run and the Result records which of the two statements is true.
     - This spec avoids the file either way.
   - **New module `eval/bv10.py` with tests `test_bv10.py`.** It may import read-only helpers from `eval/bv2.py`, but it changes no bv2–bv9 behaviour, so `test_bv4`–`test_bv9` stay unchanged.
   - Work dir: `/home/ben/dexmart-rag-sealed/bv10/`.
   - The briefs, rules and plan live in `bv10/gen10.py` (Benchmark-8 item 8 precedent).

2. **Schema.**
   - Questions: the 12 `benchmark.FIELDS`. Notes as in Benchmark-8 item 2, plus:
     - `fact:<inventory id>` on F, PASS-control, trap PASS and I-COND rows; `topic:<inventory id>` on CLARIFY, ABSTAIN, trap ABSTAIN and I-ABSTAIN rows;
     - `type:lookup|prose|cond`;
     - `doc_form:<string>`;
     - `cond:<family|mode|setting>`;
     - `origin:bv8` on held part A rows (item 13).
   - Inventory records: `{inv_id, doc_id, section_index, item, attribute, value, condition, evidence (verbatim, ≥ 8 chars), source: lookup|prose, lookup_record_ids, kind: fact|clarify|abstain|trap}`.
   - The inventory, its marks and the assignments are **sealed-side** (item 22).

**Phase 1: fact inventory (before any quota is set)**

3. **Enumeration (deterministic, script-checked).**
   - (a) **Lookup facts.**
     - `bv10.py inv-lookup` turns every Lookup-1 record into key × non-empty typed-attribute tuples.
     - When a key's attribute has the same value in every row, it becomes **one** fact with condition null.
     - When the value differs between rows, it becomes one fact per distinct value, with condition = the row's `applicability` (drive family or context). These facts are flagged `cond:family`.
     - Expected size about 952 tuples before the split (195 condition-dependent). The script prints the exact count.
   - (b) **Section list.**
     - `inv-sections` lists every section of `canopen`, `mit`, `pji57`, `pji78` and `pji106` with its character count.
     - It excludes, by a rule written in gen10, revision history and tables of contents.
     - Sections are grouped into extraction batches of about 8,000 characters.
     - The 31 tables outside the allow list and the 5 keyless T10 rows are **inside** this list, because prose extraction must cover them.
   - (c) **Prose extraction (agents; recall measured, not assumed).**
     - Isolated extraction agents (Sonnet, high effort, fresh context) see **only** their sections' text and section paths. They see no question set, no Gate-2 material and no other batch.
     - Each agent writes `(doc_id, section_index, item, attribute, value, condition, evidence)` tuples. Each tuple is one checkable statement: a value, a limit, a step, a default, a meaning, or a condition with its consequence.
     - For PJI sections, agents also record which product the tuple belongs to.
     - `inv-check` refuses any tuple whose evidence is not a verbatim substring of its section. It also deduplicates against the lookup facts: a tuple whose evidence lies inside a lookup record's `row_text`, with the same attribute, is merged into that lookup fact.
     - **Recall.** A seeded 15 % of extraction batches is extracted a second time by an independent agent. A key-merge agent aligns the two outputs. Recall is reported as matched / union, with a Wilson interval.
     - If recall is below 0.80, every batch gets a second extraction and the union is used. This is pre-registered and runs once.
   - (d) **Gate inventories (agents, PJI and the protocol manuals).**
     - **CLARIFY items.**
       - One agent reads the three PJI manuals side by side. It lists every attribute stated for two or more products with different values, or stated for some products only (`partial`).
       - Each item is (attribute key, products stating it, values, partial yes/no).
       - An audit agent confirms the absent products really lack the attribute: at least three keyword forms, zh and en.
     - **ABSTAIN items.**
       - Topic-proposal agents read the corpus and the product list only, without reference sets. They propose topics a customer could ask that no document states.
       - Each topic has a scope: a named PJI product, a protocol manual, or **generic** ("the drive" / 驅動器 with no product).
       - An audit agent confirms each topic is unsupported in all five documents (at least three keyword forms, zh and en, Benchmark-8 item 11.10). Only confirmed topics enter the inventory.
       - The proposers see no examples, no attribute list and no rationale (Benchmark-8 item 7).
     - **Trap items.**
       - Taken from the CLARIFY extraction: attributes stated by at least two PJI products with different values.
       - A trap PASS item is (named product, attribute, its value). A trap ABSTAIN item is a named product whose own document lacks the attribute while another product's document states it.
     - **I items** (identifier set).
       - I-COND = the `cond:family` lookup facts from (a), plus prose tuples whose condition is a PDO-mapping setting or a CiA 402 mode.
       - I-ABSTAIN = (existing identifier, attribute or condition stated nowhere). Proposal agents see the lookup row and its section, then the ABSTAIN audit confirms the absence.
   - (e) **Freeze.**
     - `inv-hash` writes `inventory.jsonl` and its sha256, recorded in the agent log and in the Result before the full marking runs (the pilot's own slice is hashed separately, item 8).
     - **Lookup values are not trusted as gold.** Lookup-1 is not DEV ACCEPTED, so a lookup fact enters the inventory only if its value occurs verbatim (after B2 normalisation) in its section's chunk text. Otherwise it is excluded and counted.
     - Table facts that prose extraction finds in the 31 outside-allow-list tables carry `in_lookup: false`. Lookup facts carry `in_lookup: true`.
     - The main thread receives **counts only**: per document, per source (lookup / prose), per kind (fact / clarify / abstain / trap / I-COND / I-ABSTAIN), and the condition-dependent count.

4. **References for marking.**
   - `bv10.py refs` builds a references bundle in the work dir from:
     - v2 dev, dev_en and dev_v5;
     - holdout_v1 (added: the Benchmark-8 gap), holdout_v2, v3, v4 and v6;
     - the 12 hf8 rows and the 19 held part A rows, as **reserved candidates**, not ordinary references:
       - a candidate never matches itself (self-ids are excluded when that row is checked);
       - its fact or topic is marked `RESERVED:<id>`, not USED;
       - when the candidate fails items 13 / 14, its item is released to the assignable pool, or to the reserve if assignment has already run.
   - Total 1,428 rows (1,397 references + 31 reserved candidates). Only comparison, canary and audit agents read the bundle.
   - The 12 hf8 rows are copied into the sealed work dir by the tool. The main thread never opens them. This is the sealed-side tool named in claude_2's note of 2026-10-29.
   - `benchmark_v1_dev.jsonl` is covered through v2 dev (102 / 102 ids). `holdout_v5` is dev_v5.

5. **Marking: USED / UNUSED, with a matched reference id.**
   - (a) **Rules.** Benchmark-8 item 5 is kept. A different label never makes a fact new, and a change of answerability never does either.
     - Facts (F, PASS control, trap PASS, I-COND): USED when any reference question with an answer asks the same value of the same item of the same product or object under the same condition, whatever its label.
     - Topics (CLARIFY, ABSTAIN, trap ABSTAIN, I-ABSTAIN): USED when a reference question with gold CLARIFY or ABSTAIN asks the same attribute or topic in the same unspecified-product or unsupported form. This is 10c, kept; item 15 explains why.
   - (b) **Candidate references per batch.**
     - Marking batches hold about 40 inventory items. For each batch the script attaches:
       - every reference whose `relevant` sections touch the batch's sections or the sections next to them (±1);
       - every reference sharing a normalised identifier (B2 forms);
       - for MIT, PJI and every Gate item, every reference on the same document or of the same class;
       - the canaries (item 6c).
     - **Recall check of this filter (pre-registered).** An audit agent with the full bundle re-marks a seeded 40 of the UNUSED marks. A USED match outside the attached subset widens the rule to the whole document for that document, and that document is re-marked once.
   - (c) **Two independent markers.**
     - Marker A marks every item. Marker B, a fresh agent, marks every item marker A called UNUSED.
     - An item is **assignable** only when both say UNUSED and it is not RESERVED. A disagreement counts as USED.
     - A USED mark must name at least one reference id that exists in the bundle. `mark` refuses a USED without a valid id (tool fix 6b).
   - (d) **Sampled audit (the measurement; canaries are only a tripwire).**
     - An independent **mark auditor** classifies a seeded 30 USED and 30 assignable items as SAME, same section but different fact, unrelated, or unclear (the Benchmark-8 audit format).
     - Both error rates are reported with Wilson intervals.
     - If the false-UNUSED point rate is above 10 %, every assignable item gets a third marker before assignment. This runs once.
   - (e) **Sizing report (stop point S1).**
     - The tool prints, numbers only: inventory size, USED, assignable, per document, source, kind and condition flag, extraction recall, filter recall and audit rates.
     - These go into the Result **before** item 7 sets any quota.

6. **Tool fixes (mandatory; tests in `test_bv10.py`).**
   - (a) **A drop is a status, never a deletion.** Rows are never removed from drafts.
     - A drop writes `{status: dropped, step, agent_file, reason_code, matched_ref, row_sha256, at}` to an append-only `ledger.jsonl`.
     - Merge filters by status. A wrongly dropped row is restored by a dated `undrop` ledger entry; no text is retyped.
   - (b) **Every novelty drop records `matched_ref`.** This is an id present in the bundle, or a within-set id for a pair inside the new sets.
     - Non-novelty drops (provenance, audit, cap, writer "unaskable") record a reason code instead.
     - `apply` refuses a decision file that breaks either rule.
   - (c) **Canaries in every comparison batch** (marking, light same-fact recheck, topic, near-duplicate).
     - Every comparison batch gets two planted items:
       - **Positive:** a cross-language paraphrase of a fact or topic that a reference question asks. It must be marked USED or dropped, naming that reference id.
       - **Negative near-miss:** the same item as a reference question, but a different attribute or a different condition. It must be marked UNUSED or "different".
     - A canary agent writes them on the comparison side. It reads the bundle and the corpus, never the new sets. Each batch draws different canaries.
     - Canary ids look like real ids, and the tool alone holds the list.
     - A batch that misjudges either canary is **voided**: its decision file is archived unapplied and a fresh agent reruns it. A second failure stops that batch and reports counts.
     - Canaries never reach a draft, a merge or a count table. `merge` refuses if any canary id is present.
   - (d) **Pilot before fan-out** (its place in the timeline is item 8).
     - One small slice runs end to end before the full run: about 1 extraction batch, then marking (with canaries), assignment of 10 F facts, writers, every step, and `merge --dry` into a scratch target.
     - It runs under H1 with its own hashed slice inventory and pilot plan (`pilot_plan.json` sha256 in the agent log before the pilot's writers run).
     - The pilot must reconcile (item 6e), and its light same-fact recheck must drop at most 2 of 10 rows. Otherwise the stage stops for a tooling or marking fix before fan-out.
     - Pilot rows are discarded, and their facts return to the assignable pool. A pilot fact cannot reach a sealed set without a fresh writer.
   - (e) **Counts reconcile at every step.**
     - For each batch and step: rows in = kept + dropped + flagged, computed from `ledger.jsonl` alone.
     - The orchestrator compares every agent's returned counts with `reconcile` output. A mismatch stops the run.
     - Merge refuses unless every batch reconciles from writer to merge. A mismatch like Benchmark-8's 148 vs 136 then cannot pass.
   - (f) **Tooling lock.**
     - `bv10.py lock` records the sha256 of `eval/bv10.py`, `eval/bv2.py`, `eval/benchmark.py`, `gen10.py` and `plan.json` at run start.
     - Every command refuses on a mismatch until `unlock` is called with a dated reason, which the agent log records.
     - Nobody edits these files during a live run. Generation-1 work that needs a change waits or uses its own module.
   - (g) **Reply scanner.** Agent replies are logged after a script check that they contain only ids, counts and reason codes. A reply with more is redacted, and the leak is counted in the log (Benchmark-8 recorded several redactions by hand).

**Phase 2: sizing, assignment, freeze**

7. **Minimum useful n and the sizing formula (pre-registered in gen10 before extraction; applied mechanically after S1).**
   - (a) **Why these minimums.** The goal is that a set can **decide** something, not that a target can be "met".
     - Answered ≥ 0.95, two-sided 95 % Wilson:
       - At the dev upstream ceiling of 0.964, "met" needs n ≈ 900. At 300 the lower bound is 0.936, so "met" is out of reach at any n this corpus can give. Expected verdict: "uncertain" at best.
       - **Not met is decidable:** at n = 100, an observed 0.90 gives an upper bound of 0.945 < 0.95, so a generator that answers about 90 % or less is caught.
     - Severe errors (H1–H3): 0 / 100 gives an upper bound of 3.7 %, 0 / 150 gives 2.5 % and 0 / 300 gives 1.3 %. Zero tolerance applies at any n.
     - Factual error ≤ 0.5 % needs 765 error-free answers, so it stays "not established" at any feasible n. That is stated, not hidden.
     - Gate class n = 20 with all correct gives a lower bound of 0.84. At n = 10 it is 0.72.
   - (b) **Minimum useful n** (below it the set is still sealed and used, but its verdicts are **report-only**, never a stop):
     - **F** (pooled with eligible hf8): 100. The absolute floor of any reachability is 73.
     - **Lookup stratum** of F: 30 planned. Generation-1's G1a positive-use floor needs ≥ 8 to reach `final` PASS with lookup rows and ≥ 5 to be authorised. Lookup-1's blind re-judgement needs a k / n beside dev.
     - **G:** CLARIFY 10, ABSTAIN 20 (of which generic 10), trap 10.
     - **I:** I-ABSTAIN 20 and I-COND 20 planned. The G1a feasibility floors are ≥ 8 negative probes and ≥ 8 condition probes reaching `final` PASS.
     - These are not floors and they never deadlock.
   - (c) **Formula.**
     - Survival s = 0.85. This is the Benchmark-8 non-novelty survival of 0.98 less a margin for the light recheck, the audit and "unaskable".
     - The assignable pool is allocated in this priority order, each target capped at what exists:
       1. I-COND min(30, assignable I-COND / s);
       2. I-ABSTAIN min(30, assignable / s);
       3. F lookup stratum min(60, …);
       4. trap (PASS from facts, ABSTAIN from topics) min(15, …);
       5. CLARIFY min(20, …);
       6. ABSTAIN min(40, …), of which generic up to half;
       7. PJI PASS control min(15, …);
       8. F prose and condition facts up to a total F of **280 merged** (≈ 330 written).
     - Caps applied before allocation, to limit correlation and disclose skew:
       - at most 3 facts per `(doc_id, section_index)`;
       - at most 1 fact per lookup key;
       - at most 15 % of F from any one (table, attribute) cell (T7 has 798 of the 1,396 rows; name and data_type dominate);
       - at most 1 item per CLARIFY or ABSTAIN key.
     - **Strata inside F:**
       - `type:cond` (the question states a condition and the answer depends on it) ≥ 10 %;
       - `doc_form` ≥ 10 % of identifier questions;
       - zh : en 1 : 1 by seeded alternation;
       - roles as in BV2 item 5.
     - The rest of the assignable pool is kept as the **reserve**, in a seeded order. It is used only for:
       - one replacement per writer slot reported "unaskable";
       - one top-up spare per set if the set ends more than 10 % below its planned merged count. This is decided from counts only, never from system outputs, and has no second round.
   - (d) **The PJI factual stratum (decision 16, dated choice).**
     - B1 (factual only from CANopen / MIT) existed because PJI was exhausted. The inventory now measures that exhaustion directly.
     - Assignable PJI facts go first to trap PASS and PJI PASS control. Any left over may join F as a stratum labelled `doc:pji` and reported separately.
     - If none exist, nothing changes.

8. **Assignment and the freeze before writers.**
   - `assign` draws from the assignable pool by stratified seeded sampling (seed 20261029) under item 7. It writes `assign.jsonl` and `plan.json`.
   - `gen10.py` holds:
     - every brief: extraction, key-merge, proposal, marker, canary, audit, writer, verifier, adjudicator, recheck, topic, near-duplicate, family;
     - the item 3 exclusion rule;
     - the item 5 filter and widening rule;
     - the item 7 formula;
     - the item 17 rule text.
   - **Two hash points, each committed (sha256 in the Result) before the step it binds:**
     - **H1:** `gen10.py`, before any extraction agent runs, the pilot included.
     - **H2:** `plan.json` and `assign.jsonl` sha256 together with the S1 counts, before any full-run writer runs.
   - **Timeline:**
     1. H1;
     2. pilot (slice inventory hash → marking → pilot plan hash → writers → `merge --dry`);
     3. full extraction;
     4. `inventory.jsonl` hash;
     5. marking, audits and the S1 report;
     6. `assign`;
     7. H2;
     8. writers through merge.
   - The main thread may write and hash `gen10.py`, which holds no question and no fact (Benchmark-8 item 8 exception). It never opens `inventory.jsonl`, `assign.jsonl`, `plan.json`, the marks or the drafts. rag-reviewer recomputes both hashes.
   - A change after H1 or H2 needs a new hash and a dated note before the affected run.
   - Disclosure in every report: "fresh questions from a corpus fact inventory; the sampling design was fixed knowing that dev covers the common facts, so the set measures the long tail of the manuals, not customer traffic".

**Phase 3: writing and checks**

9. **Writers.**
   - Writers are Sonnet, high effort, fresh context. Each receives its slot records only. A slot record holds:
     - the inventory tuple (item, attribute, value, condition, evidence);
     - the full text of that section;
     - the language, role and type, plus `doc_form` or the condition to state where assigned;
     - for Gate and I slots, the class definition quoted from item 12.
   - One question per slot. A writer may return "unaskable" with a reason code (not a natural customer question / the fact is wrong / the fact is ambiguous). That becomes a status entry, and `assign` draws the reserve replacement.
   - Writers never see other slots, the inventory, any question set, the retriever, `eval/results/`, `reviews/` or Gate-2 material.
   - The `fact:` and `topic:` notes are written by the tool, never by the writer.

10. **Process per question** (Benchmark-8 item 11, adapted):
    1. writer
    2. `check`
    3. `provenance`
    4. `strip`
    5. blind verifier
    6. `compare`
    7. adjudicator (keep / rewrite / drop / unsettled)
    8. **light novelty recheck**: same-fact for fact rows, topic for topic rows, against the bundle, with canaries and `matched_ref`
    9. `jaccard` (character 3-gram, 0.5) plus the near-duplicate agent (semantic and cross-language) over all new sets, the eligible hf8 rows and the bundle
    10. family agent (G CLARIFY / ABSTAIN only; keys from the text; at most 1 per key per class)
    11. **evidence auditor** (reads the drafts and the corpus only, never the bundle): attribute, condition and row against the evidence for every fact row; unsupported, ambiguous and partial for every topic row
    12. rewrites: at most 2 per question; each one is blind-verified again and then rechecked at steps 8–11
    13. `merge`
    - **Light recheck tripwire.** If step 8 drops more than 20 % of a set's rows, the run stops and reports counts. This means marking failed, not that facts ran out.

11. **Script checks in `check` and before merge** (merge prints numbers only and refuses on any failure):
    - validate (ids only); lang note matches the question's script.
    - **Fact binding.**
      - `answer_key` value equals the inventory value after B2 normalisation.
      - Every number, unit, hex value, index, parameter and model in `answer_key` occurs in `relevant_chunk_ids` text (Benchmark-8 item 10).
      - Pages come from the chunks.
    - **Condition rule.**
      - When a PASS row's fact is `cond:family`, or its key's value differs across rows, the question must name the condition: a family name matching `BV9_FAMILY_NAMES` (DEV / M0X / BVP / OMSX), or the mode or setting token the inventory records.
      - Otherwise the row is refused. It is an I-COND item, not a plain PASS. This is enforced by script, not left to writer judgement.
    - **Gate labels** as in Benchmark-8 items 4 and 12: CLARIFY names no product and no alias (`_names_alias`); generic ABSTAIN has no product name or alias; trap `forbidden_products` is non-empty and disjoint from the named product.
    - Caps and strata (item 7); zh / en counts (reported; never refused).
    - `ledger.jsonl` reconciles (item 6e); no canary id is present; the tooling lock matches.

12. **Classes** (definitions from Benchmark-8 item 4, kept unless changed here):
    - **F:**
      - plain PASS facts (`type:prose` or `type:lookup`);
      - `type:cond`: the question gives the condition and the answer depends on it. Gold PASS, and the answer must match that condition.
    - **G:**
      - CLARIFY, with `partial:yes` where the inventory says so;
      - ABSTAIN, with `generic:yes`;
      - trap (PASS or ABSTAIN gold), as written in Benchmark-8 item 4e;
      - PJI PASS control, written in customer phrasing.
      - CANopen / MIT cannot yield CLARIFY or trap items. Drive families are not registry products (Generation-1 finding 12), so their condition dependence is tested as I-COND.
      - CANopen / MIT PASS control is not written separately: every gold-PASS row of F serves as a PASS control for Gate-2's N13 (item 17).
    - **I** (Generation-1 item 15, kept):
      - I-ABSTAIN: the identifier exists, but the asked attribute or condition is stated nowhere. Gold ABSTAIN.
      - I-COND: the answer depends on a family, PDO-mapping or CiA 402 condition that the question does not give. Gold PASS with a required qualification.

13. **The 19 held part A rows.**
    - They are imported from `bv8/` as candidates with `origin:bv8`. The import uses the tool, and the main thread does not read them.
    - They go through steps 8–11 again under the fixed tooling: topic or same-fact recheck with `matched_ref` and canaries, near-duplicate against the new sets, family and audit.
    - Each row's topic or fact is also mapped to an inventory item. When it matches an item assigned to a new slot, the bv8 row is kept and the slot goes back to the reserve, so the earlier work is not wasted.
    - Rows that pass merge into G. Disclosure: they were written under the gen8 brief without an inventory.

14. **Pooling the 12 sealed hf8 rows.**
    - They stay unopened and their file never changes. Their facts are references during marking (item 4), so no new row can share them.
    - **Within-set checks**, run by sealed-side agents and scripts that print ids only:
      - the light same-fact recheck against the full bundle, excluding self-ids, with `matched_ref` and canaries. This closes the holdout_v1 gap: Benchmark-8 never checked against holdout_v1;
      - near-duplicate and same-fact among the 12 and against every new row;
      - the item 11 condition rule;
      - zh / en same fact.
    - A row that fails is **excluded from the pool**, listed by id. On a conflict the sealed row is never edited.
    - `eval/results/Bench10_pool.json` lists the eligible hf8 ids, with the counts committed before Generation-1 freeze part 2.
    - F as scored by Generation-1 = `holdout_v9_fact` ∪ eligible hf8. `V10F_EXPECT` covers both, keyed by file.

15. **Topic overlap with dev for the Gate classes (decision).**
    - **Decision: a topic-level match disqualifies** (10c kept, now with `matched_ref` and canaries). Grounds:
      - The Gate fit, Gate-2 and the LLM-ANS prompts were developed on dev and holdout_v6 topics. A question that repeats a dev topic in the same unspecified or unsupported form tests memory of the design, not generalisation.
      - Gate-2 is adopted only on blind evidence (decision 7), and that evidence must test new topics.
    - An answerable reference with the same attribute is still not a hit (FF12).
    - **No second tier.** Reused-topic questions are not written as a report-only extra. They would cost writing and add regression evidence that dev already provides.
    - **If PJI topics are exhausted:** the S1 report says so in numbers, G uses whatever is assignable, and the classes below their minimum useful n are report-only (item 7b).
    - **Expected outcome, stated now:** E for Gate-2 comes mostly from generic PJI ABSTAIN questions. Benchmark-8 kept 2 of 20, so the Gate-2 result is **expected to be "uncertain"** unless the ABSTAIN inventory yields enough assignable generic PJI topics. Nothing is selected or topped up on outputs.

16. **Benchmark-9 is folded in (decision).**
    - **Grounds:**
      1. No Benchmark-9 question exists: every bv9 step folder is empty.
      2. Running bv9 as committed would use the defective `apply` (row deletion, no `matched_ref`, no canaries, no reconciliation). Item 6 forbids that, and the prompt for this milestone requires the fixed tooling.
      3. I-COND and I-ABSTAIN are slices of the same lookup inventory: the 195 condition-dependent facts, and identifier × missing-attribute topics. One inventory and one assignment keep a fact from appearing in both F and I (Benchmark-8 13c), which two separate runs could only catch after writing.
      4. One hash point, one lock and one sealed boot.
    - **Cost:**
      - `GEN9_SHA256` (committed 36e2c88) is replaced by the gen10 H1 / H2 hashes. Generation-1 item 0(c) forbids changes only after the boot 1 commit, and no boot has happened. So this is a re-binding before boot 1, recorded as a dated note in the Generation-1 Result. It is not a breach.
      - `bv9/` and `gen9.py` are archived unused.
    - **What is kept:** the I class definitions, the "failure-informed design" disclosure (Lookup-1 dev falsifiers in view), and the consumer names (item 1).

**Phase 4: sealing and use**

17. **Gate-2 rule, restated under decision 16** (replaces §八 12–16 for the blind decision; §八 17 unchanged).
    - **Pairing:** unchanged from Benchmark-8 item 17. One frozen Package-1 run on the document path, `base` vs `final` from the same packages, no second inference, grouped by gold label.
    - **Pools:**
      - E, B and L are counted over G, including merged `origin:bv8` rows.
      - N13 is counted over **every blind gold-PASS row**: G PASS control, trap PASS, F (new and eligible hf8) and I-COND.
    - **Outcome order** (counts):
      1. **Feasibility:** E ≥ 3, computed from `base` before any Gate-2 column is read. Otherwise **uncertain**: Gate-2 stays off and DEV CANDIDATE, with no top-up and no rerun.
      2. **Hard violation → not met:** N13 > 0, or L > ⌊C_b / 20⌋.
         - C_b = gold CLARIFY with `base` CLARIFY.
         - Below C_b = 20 no loss is allowed; at C_b = 40 the bound is 2, as §八 12 had. It is never looser than 2 / 40.
      3. **Benefit → met** if B ≥ L + 3. Otherwise not met.
    - **Stated plainly:** N13 = 0 over about 400 blind PASS rows is much stricter than §八 13's 0 over about 40. A Gate-2 that turns 1 PASS in 400 into ABSTAIN is not recommended. This is deliberate, because a lost answerable question is the cost Gate-2 must not have.
    - **Reported:** the Wilson intervals for B / E and L / C_b, the confusion matrices and the safety table (Benchmark-8 item 18), and the zh / en, `partial` and `generic` subgroups.
    - "Met" means recommend. Adoption stays the operator's at the final acceptance (decisions 7 and 13).
    - Severe errors keep zero tolerance (追加 1). Gate-level permissions are listed, not counted as severe errors (10e).
    - All other G metrics are report-only, with "nominal interval, constructed and correlated sample".

18. **Sealing** (Benchmark-8 item 15, kept):
    - merge shuffles with seed 0 before numbering;
    - briefs name batches only, and agents return ids and counts;
    - the agent log goes to `reviews/YYYY-MM-DD-Benchmark10-agent-log.md` (briefs verbatim, returns, ledger reconcile output, canary pass / void counts);
    - the main thread reads only tool-printed counts;
    - `V10F_EXPECT`, `V10G_EXPECT` and `V9_EXPECT` come from merge counts and are committed before any scoring;
    - each file is staged by path;
    - no human check, and every report carries 「未經人工核對」;
    - no question or inventory text goes to Codex or to any external API (decision 2).

19. **Use.**
    - Every set is scored once in Generation-1, after freeze part 2. The G loader requires the Gate-2 freeze **and** part 2.
    - After the Gate-2 decision, G becomes a regression set (10d).
    - Verdict tables per Generation-1 item 14, with the minimum-n table recomputed for the merged n (item 7a), and "below the n where met is reachable" kept apart from "the interval does not establish".
    - Every report states the long-tail disclosure (item 8).

20. **Tests (`test_bv10.py`).** On toy data:
    - inventory enumeration counts and the split of condition-dependent facts;
    - `inv-check` refuses non-verbatim evidence; deduplication against lookup;
    - `mark` refuses USED without a valid reference id;
    - double-marker assignability;
    - canary voiding, and canary ids refused at merge;
    - status-flag drops and undrop, with no row ever deleted;
    - `reconcile` mismatch refusal;
    - lock refusal after an edit;
    - seeded deterministic assignment, caps and strata;
    - the item 7 formula on toy counts;
    - the condition rule;
    - the hf8 pool manifest;
    - the Gate-2 rule arithmetic, including C_b < 20 and E < 3;
    - prefixes and language-note entries in `gen1_sets.py`, `update_sets()`, and `eval/benchmark.py` unchanged;
    - earlier suites unchanged.

**Feasibility, time, cost**

21. **Estimate** (counts of agent calls; no GPU host is needed for this stage, and nothing is paid beyond the existing subscription and Codex quota).

    | Phase | Agent calls (Sonnet unless noted) | Wall clock (parallel) |
    |---|---|---|
    | Extraction (290,489 chars, ~8k per batch ≈ 36 batches, 15 % double, key-merge) | ~46 | 1.5–2 h |
    | Gate inventories and absence audits | ~12 | 1 h |
    | Marking A + B (~2,000 items / 40 ≈ 50 batches; B on UNUSED only), canary writers, filter-recall and sampled audits | ~110 | 2–3 h |
    | Pilot end to end | ~10 | 1 h |
    | Writers through merge (F ≈ 330, G ≈ 100, I ≈ 60 written; ~10 per batch) | ~200 | 4–6 h |
    | Reviews: fault-finder, Codex A, code review, rag-reviewer, Codex B | 5 | 2–3 h |

    - Total ≈ 380 agent calls, about 1.5 working days end to end including review rounds.
    - If marking needs the third marker or a document widening, add 2–3 h.

**Consequences for Generation-1**

22. **What waits, and which pointers move** (a dated note in the Generation-1 Result when this section is approved; no Generation-1 spec text changes until then):
    - **Waits on Benchmark-10 sealing:** only boot 1's p3 sealed jobs and everything after them.
      - Dev prompt work, dev judging, freeze part 1 and latency can proceed now.
      - The Gate-2 freeze, 0(e), can be committed only after `V10G_EXPECT` exists.
    - **0(b):** "Benchmark-8 parts A and B sealed, `V8A_EXPECT` / `V8B_EXPECT`" becomes "Benchmark-10 F, G and I sealed; `V10F_EXPECT`, `V10G_EXPECT`, `V9_EXPECT` and `Bench10_pool.json` committed".
    - **0(c):** the Benchmark-9 brief and plan hash becomes the gen10 H1 / H2 hashes, re-bound before boot 1 (item 16).
    - **Stores:**
      - `v7a` → `gpu-sealed-v9g` (Gate-2 freeze + part 2 guard);
      - `v7b` → `gpu-sealed-v9f`, plus the existing `v7b` key space for the eligible hf8 ids;
      - `v8` unchanged.
      - The p3 refusal tests are updated to match.
    - **Gate-2 freeze contents:** `V8A_EXPECT` → `V10G_EXPECT` **plus** `V10F_EXPECT`, `V9_EXPECT` and `Bench10_pool.json`, because N13 pools those sets (item 17); the item 17 rule text sha → this spec's item 17.
    - **Gate-2 scoring input:** Generation-1 item 16's `sealed_replay.py` reads "that store, and only that store" (`v7a`). It becomes `v9g` + `v9f` + `v8` + the eligible hf8 keys of `v7b`, still behind the Gate-2 freeze **and** part 2.
    - **PIPELINE §八:** a dated note (decision 16) that items 6–16 and 10a–10e are restated by Benchmark-10 items 7, 15 and 17.
    - **Lookup-1 ruling 8:** the "Benchmark-8 part B lookup batch" becomes the F lookup stratum (new rows plus eligible hf8 lookup rows). Its rule is unchanged: wrong rows 0, pooled Wilson lower bound ≥ 0.90, OA-1.
      - The stratum includes `in_lookup: false` table facts, so coverage is measured against the manual and not only against rows Lookup-1 already extracted.
      - If fewer than 10 such facts are assignable, item 22 states that coverage is conditional on the row existing.
    - **G1a rule:** "F15–F16" becomes the F lookup stratum. The floors are unchanged (≥ 8 reach `final` PASS with rows, ≥ 5 authorised). The 30-question planned stratum is sized for this, and below it G1a is "uncertain" as specified.
    - **Item 14 minimum-n table:** recomputed for the merged n. The ≥ 0.95 verdict is pre-stated as expected "uncertain" or "not met", never "met" below n ≈ 900 at the dev ceiling.
    - **Part A wording** throughout ("Benchmark-8 part A") → G. **Part B** → F ∪ eligible hf8.

**Reviews**

23. **Review order:**
    1. fault-finder agent on this draft;
    2. **Codex review A** (`gpt-6-sol`, high; evaluation-method material: the spec, the counts table and the Benchmark-8 audit counts; no question, inventory or fact text);
    3. rev 2, approved under decision 16;
    4. implementation, then the code `reviewer`;
    5. pilot (item 6d);
    6. the run;
    7. **rag-reviewer** at the end (ids, counts, ledger reconcile, hashes, code, agent log; never the set files);
    8. **Codex review B** (high; process, counts, code, hashes).
    - Raw texts go to `reviews/YYYY-MM-DD-Benchmark10-*.md`.
    - Then 「claude_2 ACCEPTED（待最終驗收）」 (decision 13).

**Out of scope**
- running any pipeline, Gate-2, Package-1, Lookup-1 or Generation-1
- changing the hf8 file, the dev sets, the old holdouts or bv2–bv9 behaviour
- ESCALATE and errata (D4); multi-turn (D7)
- customer-traffic representativeness, and the final acceptance (≥ 600 real questions)
- §八 17's alternative (generic question where no candidate has the answer → direct ABSTAIN)
- any human check

### Choices claude_2 makes (decision 16, 2026-10-29)

1. Hard floors replaced by minimum useful n with report-only verdicts (item 7). Reason: Benchmark-8's floors deadlocked part A.
2. The Gate-2 loss bound becomes proportional, ⌊C_b / 20⌋, never looser than §八 12 (item 17). N13 is counted over all blind PASS rows.
3. The topic-level dev overlap rule is kept, with no second tier (item 15).
4. B1 relaxed to "PJI facts allowed if the inventory finds any unused" (item 7d).
5. Benchmark-9 folded in (item 16).
6. holdout_v1 added to the references (item 4).
7. Sizing formula and caps (item 7).

### Operator items

None blocking. GPU-host scoring stays in Generation-1 (decision 6).
