## Benchmark-10（事實清單重建盲測題）— rebuild the blind evaluation sets from a corpus fact inventory: factual set F, Gate behaviour set G, identifier set I (Benchmark-9 folded in) (DRAFT rev 2, 2026-10-29, claude_2 under COLLABORATION decisions 12, 13 and 16; rev 1 archived at `reviews/drafts/2026-10-29-Benchmark10-spec-rev1.md`; fault-finder `reviews/2026-10-29-Benchmark10-spec.md` and Codex review A (gpt-6-sol, high) `reviews/2026-10-29-Benchmark10-codexA.md` addressed in "Rev 1 → rev 2")

Sources (binding):
- COLLABORATION §6, and operator decisions 2, 5, 7, 8, 11, 12, 13 and 16.
  - Decision 16 gives claude_2 the evaluation rules: the Gate-2 rule (§八 12–17), the floors and novelty rules (10a–10e), the set sizes and the acceptance numbers.
  - The integrity floors stay: blind sets never tune; raw data and review texts are kept; whatever cannot be proven is reported as not proven; observed severe errors have zero tolerance at any denominator.
- PIPELINE §三 「追加」 1–6; PIPELINE §八 3 and 6–17, with 10a–10e (restated by items 7, 15 and 17).
- MILESTONES:
  - Benchmark-8 (whole section, including every dated note in its Result);
  - Benchmark-7 (LLM-1 item 7 and its Result);
  - Lookup-1 (item 17 eligibility, Result, rulings 1, 8 and 9);
  - Generation-1 (items 0, 12–17, 21 and its Result).
- `reviews/2026-10-29-Benchmark8-agent-log.md` (counts per step).

### Why

1. **Benchmark-8 collapsed.**
   - **Part B (facts):** planned 150. 147 questions survived the steps before same-fact; same-fact dropped about 136; F17 lost 9 of 10. 12 were sealed (`eval/holdout_v7_fact.jsonl`, commit 89ef9f0).
   - **Part A (Gate behaviour):** holds 19 (CLARIFY 10, ABSTAIN 4 with 2 generic, trap 4, PASS control 1; agent log line 493). It is short of its floors and was never merged.
2. **The audit says the facts ran out; the checks were not too strict.**
   - 28 of 30 sampled drops were the SAME fact, and 0 of 30 were wrong drops (Wilson [0, 11.4 %]).
   - Writers who cannot see dev pick the salient facts, and those are already asked.
   - So this stage changes how facts are chosen. The same-fact rule stays.
3. **Tool defects:**
   - `apply` deletes dropped rows (`del qs[i]`, `eval/bv2.py` line 893);
   - no drop names a matched reference (0 / 217);
   - drop counts do not reconcile (148 vs 136);
   - shared tooling was edited during a live run.
4. **Generation-1 waits.**
   - 0(b) is not met (Result, commit 26c2af7).
   - The Gate-2 freeze 0(e) waits for a Gate set.
   - The G1a rule needs row-backed lookup questions, and only 3 of 20 survived.

This stage builds and seals the sets. It runs no pipeline, produces no system output and scores nothing.

### Repository facts this spec depends on (claude_2, 2026-10-29; files the main thread may read; no question text read or printed)

| Quantity | Value |
|---|---|
| Corpus | 311 chunks, 290,489 chars |
| `canopen` | 192 sections, 257,929 chars (97 sections with ≥ 300 chars) |
| `mit` | 18 sections, 7,159 chars |
| `pji57` / `pji78` / `pji106` | 13 / 13 / 15 sections; 8,114 / 8,139 / 9,148 chars |
| Dev-used sections | canopen 141 / 192 (the unused ones hold 7,196 chars); mit 17 / 18; PJI 13 / 13, 13 / 13, 14 / 15 |
| Lookup-1 | 1,396 rows in 90 tables. By table T1 9, T2 16, T3 19, T4 31, T5 35, T6 64, T7 798, T8 16, T9 288, T10 120. By kind object 1,286, emcy 35, sdo_abort 31, can_id 19, mit_error 16, parameter 9. canopen 1,371 rows, mit 25 |
| Not in Lookup-1 | 31 tables outside the allow list; 5 keyless T10 rows |
| **Lookup key identity used here** | (kind, key type, lo, sub_lo) over single-value, non-area, non-merged rows. 114 rows are excluded: 72 merged, 20 range, 17 area, 5 keyless |
| Pool under that identity | **356 keys** in **29 home sections** (each key belongs to its first section). By table T7 81, T7/T9 72, T10 66, T6 41, T5 35, T4 31, T2 16, T1 9, T3 5 |
| Facts and condition dependence | 890 key × attribute facts (typed name, data_type, access, reference_value, default; 21 notes-only keys count once each). **141 keys** have values that differ between rows (family or context) |
| Scope-limited keys | 7 T7 keys exist in fewer than the 4 families |
| Fault-finder recount (other identity) | 423 keys / 985 facts / 155 differing keys, counting merged and range rows. Both identities are stated; item 3a binds the one above |
| Key pool by per-section cap (key cap 1, before USED marking) | cap 3 → 76; cap 6 → 122; cap 10 → 163; **cap 15 → 203**; no cap → 356 |
| Object indices named in question identifiers | dev 53 / 160; dev + holdout_v2 88 / 160. holdout_v3 / v4 / v6 cannot be counted by the main thread |
| Dev (547) | v2 dev 300 (PASS 244, CLARIFY 16, ABSTAIN 18, ESCALATE 22); dev_en 79 (all PASS); dev_v5 168 (PASS 146, CLARIFY 8, ABSTAIN 14). Evidence document: canopen 201, mit 51 |
| Sets already inside v2 dev | `benchmark_v1_dev.jsonl` (102 / 102 ids) and **holdout_v1** (50 / 50 ids, identical question fields; rev 1 said otherwise, see FF2) |
| holdout_v2 | 298 (canopen 163, mit 20; CLARIFY 15, ABSTAIN 16, ESCALATE 21) |
| holdout_v3 / v4 / v6 (from MILESTONES Results; not opened) | v3 185 (answerable 111: CANopen 51, MIT 15; CLARIFY 19; ABSTAIN 55); v4 204 (canopen 107, mit 23); v6 113 |
| References | 547 + 298 + 185 + 204 + 113 = **1,347**, plus 31 reserved candidates (12 hf8 + 19 held part A) = **1,378** rows in the bundle |
| References per manual | CANopen ≈ 522 answerable; MIT ≈ 109 on a 7,159-char manual |
| Benchmark-8 survival | non-novelty steps 147 / 150; same-fact 12 / 147; lookup batches 3 / 20; MIT 1 / 25 |
| Benchmark-9 | `bv9/` holds batch records and `src/` only, so no question exists. `GEN9_SHA256` is committed (36e2c88) |
| `eval/benchmark.py` freeze status | **Resolved (FF10):** it is listed in `llm1.CODE` and `gpu.F2_CODE` only for the clean-tree check when part 1 is written. Neither `freeze_part1_status()` nor `f2_check_part1()` hashes it. This spec still does not edit it, because no edit is needed (item 1) |
| Sealed-path guards (FF1) | `gen1_sealed.PATTERN` (`holdout_v(3\|4\|6\|7*\|8*)`, `gpu-sealed`, `dexmart-rag-sealed`) and `ALLOWED` (`bv9/gen9.py\|plan.json`); `lookup.SEALED` and `deploy/config.SEALED` (substring `holdout_v7`; **no `holdout_v8`**); `package.SEALED` (no v7 / v8; frozen blob, gap already recorded in `deploy/config.py`); `gen1.SEALED_PATTERNS` (v7 and v8); `benchmark.sealed()` (name prefix `holdout`); `sealed_replay.STORES` (v7a / v7b / v8); `gen1_host.SEALED_KEYS`, `QFILE_SEALED`, `SEALED_RE` (v7a / v7b / v8) |

Reading:
- The 356-key lookup pool and CANopen prose are the realistic sources.
- MIT and PJI facts are expected to be near zero.
- These are hypotheses. The inventory measures them.

### Items

**General**

0. **Scope; Benchmark-8.**
   - This stage writes three sealed sets, F, G and I, and decides whether the 12 hf8 rows are pooled.
   - **Benchmark-8 part A is superseded:**
     - its file name `holdout_v7_gate.jsonl` passes to G (item 1);
     - spares G17 / G18 are cancelled;
     - the 19 held rows become candidates (item 13).
   - `bv8/` stays read-only for audit.
   - When this section is approved, Benchmark-8's Result gets one dated line:
     - "superseded by Benchmark-10";
     - two discrepancies are recorded as superseded, following the agent log (FF13):
       - ruling 2 says hg8-G02-01 was restored, but the log (lines 405, 409) says the restore was blocked;
       - "merge-eligible part A … 31" was an earlier state; the final state is 19 (line 493).

1. **Files, ids, stores (FF1 BLOCKER; ruling 1).**

   | Set | File | Ids | Expect | Store key / dir |
   |---|---|---|---|---|
   | G | `eval/holdout_v7_gate.jsonl` (Benchmark-8's reserved, never-written name) | `hg10-NNN` | `V10G_EXPECT` | `v7a` / `index/gpu-sealed-v7a/` (unchanged) |
   | F (new rows) | `eval/holdout_v7_fact10.jsonl` | `hf10-NNN` | `V10F_EXPECT` | **`v7c`** / `index/gpu-sealed-v7c/` (new key) |
   | F (hf8 pool) | `eval/holdout_v7_fact.jsonl` (unchanged, sealed) | `hf8-` | `eval/results/Bench10_pool.json` (eligible ids) | `v7b` (unchanged) |
   | I | `eval/holdout_v7_ident.jsonl` (renamed from `holdout_v8_ident`) | `hi9-NNN` (kept) | `V9_EXPECT` (kept) | `v8` / `index/gpu-sealed-v8/` (kept) |

   - **Why these names.**
     - Every file matches the guards as they stand: `gen1_sealed.PATTERN` (`7[^/]*`), `lookup.SEALED`, `deploy/config.SEALED`, `gen1.SEALED_PATTERNS` (substring `holdout_v7`) and `benchmark.sealed()` (prefix). No path pattern changes.
     - The planned `holdout_v8_ident.jsonl` is **outside** `lookup.SEALED` and `deploy/config.SEALED`. That is a Generation-1 gap found here, and the rename closes it. `lookup.py` is byte-frozen.
     - `package.SEALED` matches none of the v7 names. It is frozen, and the gap was already recorded in `deploy/config.py`. The builder reads only `llm1.dev_sets()` and supplied questions. The runtime `gen1_sealed.watch()` hook covers it.
     - The work dir and stores match `dexmart-rag-sealed` and `gpu-sealed` in every guard, `package.SEALED` included.
   - **Store keys: a single source.**
     - `gen1_sets.SEALED_STORES` defines the keys `v7a`, `v7b`, `v7c` and `v8`, each with its dir, question file(s), set label and `needs_gate2`.
     - `sealed_replay.STORES` and `gen1_host` (`SEALED_KEYS`, `SEALED_SET`, `QFILE_SEALED`, `SEALED_RE`) derive from it. None of these three files is frozen.
     - A full registry for the path guards is **not** adopted. Two of them (`lookup.py`, `package.py`) are byte-frozen and cannot import it, so it would not be a single source. The enumerating test stands in for it.
   - `gen1_sealed.ALLOWED` moves to `dexmart-rag-sealed/bv10/(gen10\.py|plan\.json)$` (item 16).
   - **Enumerating test.** New `test_sealed_guards.py` builds every new sealed path: the three files, `bv10/` and its contents, and stores `v7a`, `v7b`, `v7c`, `v8`. It asserts each one against every guard listed in the table above.
     - The test has one recorded exception, `package.SEALED` for the v7 files, with the reason given above.
     - It fails if a guard is added or renamed without being listed.
   - **Constants:**
     - `HOLDOUT_V7_FACT10` and `HOLDOUT_V7_IDENT` go in `gen1_sets.py`. `benchmark.HOLDOUT_V7_GATE` already exists.
     - The `hf10-` / `hg10-` language-note check runs in `bv10` merge and `gen1_sets`, not in `benchmark.NEW_V5`.
     - `eval/benchmark.py` is not edited.
     - `pipeline.py update_sets()` adds the two new files.
   - **Code and work dir:**
     - New module `eval/bv10.py`, tests `test_bv10.py`. bv2–bv9 behaviour is unchanged.
     - Work dir `/home/ben/dexmart-rag-sealed/bv10/`; briefs, rules and plan in `bv10/gen10.py`.

2. **Schema.**
   - Questions: the 12 `benchmark.FIELDS`, with Benchmark-8 item 2 notes plus:
     - `fact:<inv_id>` or `topic:<inv_id>` (written by the tool);
     - `type:lookup|prose|cond|table-gap`;
     - `doc_form:`;
     - `cond:<family|mode|scope|context>`;
     - `class:` for G and I rows;
     - `origin:bv8`;
     - `plausible:yes|no` (written by the blind verifier, report-only; FF7).
   - Inventory record:
     - `{inv_id, doc_id, section_index, item, attribute, value, applicability (families or products where the key exists), condition, evidence, source: lookup|prose, in_lookup, lookup_record_ids, row_eligible, kind: fact|clarify|abstain|trap|i-cond|i-abstain}`;
     - for lookup facts, also `pdf_check: {page, verdict}`.
   - The inventory, marks and assignments are sealed-side (item 8).

**Phase 1: inventory (before any quota)**

3. **Enumeration.**
   - (a) **Lookup facts (script).**
     - Key identity and attributes are as in the facts table: 356 keys and 890 facts.
     - Every fact keeps its **applicability scope** (Codex 4).
     - When values coincide across rows, the fact is one fact with `applicability` = the families or contexts where the key exists. When the key does not exist in every family of its table, the fact is `cond:scope`, and its gold answer must state that scope.
     - When values differ between rows, the result is a **key-level I-COND item** plus one value fact per distinct value, each with its condition.
     - `row_eligible` = the key passes Lookup-1 item 17's eligibility rule: an in-scope non-area row whose first cell is the single value k. Notes-only kinds are included (FF4).
   - (b) **Section list (script).**
     - All sections of the five documents, excluding revision history and tables of contents by a rule written in gen10.
     - Batches of about 8,000 chars, about 36 in total.
     - The 31 tables outside the allow list and the 5 keyless rows are included.
   - (c) **Prose extraction (agents).**
     - Fresh-context Sonnet agents see only their sections. They write `(doc, section, item, attribute, value, condition, evidence)` tuples; PJI tuples also carry the product.
     - `inv-check` refuses any evidence that is not verbatim in its section.
     - A tuple matching a lookup fact (same item and attribute) is merged into that fact. Other table facts get `in_lookup: false` and `type:table-gap`.
     - **Extraction agreement** (renamed from "recall"; Codex risk, FF18): a seeded 15 % of batches is extracted twice. Matched / union is reported with a nominal interval. Below 0.80, every batch is extracted twice and the union is used, once.
     - **Completeness is unknown unless audited.** An optional completeness audit (Codex optional experiment) is **adopted**: an independent auditor reads 5 seeded sections and lists checkable facts absent from the inventory. Found / (found + inventory facts in those sections) is reported as a nominal estimate. There is no rerun on its result.
   - (d) **Lookup gold independence (ruling 3; FF5).**
     - Every lookup fact that may be assigned is checked by a **PDF verifier**, a fresh agent, against the source PDF page (Lookup-1 pdfcheck precedent). It reads the page text (`pdftotext`) **and** the rendered page image.
     - The verifier never sees `row_text`, `typed` or the chunks. It is given only the key, the attribute and the page number from `pages`, and it reports the value with its row and column.
     - A fact is gold only when the verifier's value equals the inventory value after B2 normalisation, for the same row and attribute.
     - A disagreement excludes the fact. It is counted and reported as a Lookup-1 finding (by kind: wrong row, wrong column, wrong value, header defect). So wrong-row parser errors are caught, not baked into gold.
     - The verifier's verdict and page are stored in `pdf_check`.
   - (e) **Gate inventories.**
     - **CLARIFY:** an agent reads the three PJI manuals side by side and lists attributes stated for two or more products with different values, or stated for some products only (`partial`). An absence audit confirms the gaps with at least 3 keyword forms, zh and en.
     - **Trap:** from the same extraction. Trap PASS = (named product, attribute, its value), a fact. Trap ABSTAIN = a named product whose document lacks an attribute that another product's document states.
     - **ABSTAIN (FF6; ruling 10).** Two sources:
       1. **Systematic:** attributes stated for some products or objects but absent for the one asked, confirmed by the absence audit.
       2. **Proposals:** topic-proposal agents read the corpus and the product list. Under decision 16 they also get the **USED topic keys** (keys only, no question text) as "do not propose", so they do not regenerate what is already asked.
       - Scopes: generic ("the drive" / 驅動器), each PJI product, `canopen`, `mit`.
       - Every candidate passes the absence audit (all five documents, at least 3 keyword forms, zh and en).
       - **Volume from a pilot.** The pilot (item 6d) runs one proposal round of 20 candidates per scope through the absence audit and marking. Yield y_s = assignable / proposed. The full round proposes ⌈target_s / (y_s × 0.85)⌉ per scope, capped at 10 × target_s.
       - If y_s = 0, the scope is reported as exhausted.
       - Classes ending below their minimum useful n are report-only (item 7b).
     - **I-ABSTAIN:** (existing identifier, attribute or condition stated nowhere), proposed from the lookup row and its section, then absence-audited.
   - (f) **Freeze of the inventory.**
     - `inv-hash` writes `inventory.jsonl` and records its sha256 before full marking.
     - The main thread gets counts only. Until Generation-1 freeze part 1 is committed, those counts are **document × class totals only** (FF19). The composition by table, attribute and kind is released to the Result after part 1.

4. **References and reserved candidates.**
   - `bv10.py refs` builds the bundle: v2 dev (which includes holdout_v1 and benchmark_v1_dev), dev_en, dev_v5, holdout_v2, v3, v4 and v6. That is 1,347 rows (corrected, FF2; ruling 2).
   - It also adds the 12 hf8 rows and the 19 held part A rows as **reserved candidates** (FF12):
     - they are never compared with themselves;
     - an item they match is marked `RESERVED:<id>`;
     - **USED wins over RESERVED** when a reference also matches;
     - RESERVED items are never assigned;
     - an item whose candidate fails item 13 / 14 is appended to the end of the reserve.
   - The hf8 rows are copied by the tool. The main thread never opens them.

5. **Marking.**
   - (a) **Rules** (Benchmark-8 item 5, unchanged):
     - Facts are USED when any answered reference asks the same value of the same item under the same condition, whatever its label.
     - Topics are USED when a CLARIFY / ABSTAIN reference asks the same attribute or topic in the same form.
     - **Key-level I-COND items are USED if any of their value facts is USED** (FF9).
   - (b) **Candidate references per batch** (about 40 items per batch):
     - references whose sections touch the batch's sections ±1;
     - references sharing a normalised identifier;
     - for MIT, PJI and every Gate item, all references on that document or class;
     - the canaries.
     - **Filter recall check:** a full-bundle auditor re-marks a seeded 40 UNUSED marks. A miss outside the subset widens that document to all its references, re-marked once.
   - (c) **Two markers.** Marker A marks every item. Marker B re-marks every UNUSED from A.
     - An item is assignable only if both say UNUSED and it is not RESERVED.
     - A USED mark needs a valid `matched_ref`, otherwise `mark` refuses.
   - (d) **Mark auditor** (reads the bundle; a different role from the evidence auditor in step 11):
     - Seeded 30 USED and 30 assignable items are classified SAME, same section but different fact, unrelated, or unclear. Wilson intervals are reported.
     - A false-UNUSED rate above 10 % sends every assignable item to a third marker, once.
     - The auditor also spot-checks 10 seeded canaries for correctness (FF18).
   - (e) **S1 report** (numbers only; granularity as in 3f):
     - inventory size, USED, RESERVED, assignable;
     - extraction agreement and completeness estimate;
     - PDF-verifier exclusions;
     - filter recall and audit rates;
     - the **cap-implied ceiling per stratum** (FF3).
     - Recorded before item 7 applies.

6. **Tool fixes (mandatory).**
   - (a) **A drop is a status, never a deletion.**
     - Drops go to an append-only `ledger.jsonl` entry `{status, step, agent_file, reason_code, matched_ref, row_sha256, at}`.
     - Merge filters by status. A wrong drop is undone by a dated `undrop` entry.
   - (b) **Every novelty drop names a `matched_ref`.** It is a bundle id or a within-set id. Other drops carry a reason code. `apply` refuses a decision file that breaks this.
   - (c) **Canaries in every comparison batch.** This covers marking, recheck, topic, near-duplicate and the hf8 recheck.
     - **Positive:** a cross-language paraphrase of something a reference asks; it must be marked USED with that reference's id.
     - **Negative near-miss:** the same item with a different attribute or condition; it must be marked UNUSED / different.
     - Canaries are written by a comparison-side canary agent and are different for every batch. Only the tool holds the canary id list.
     - A batch that misjudges a canary is voided (decisions archived, not applied) and rerun by a fresh agent. A second failure stops that batch.
     - `merge` refuses any canary id.
   - (d) **Pilot before fan-out.**
     - 1 extraction batch, the ABSTAIN proposal pilot (3e), marking with canaries, 10 F slots, every step through `merge --dry`.
     - Passes only if: it reconciles under item 6e, and the light recheck drops at most 2 of 10.
     - Pilot rows are discarded, and their facts return to the pool.
   - (e) **Reconciliation against frozen assignments (Codex 3; ruling 7).**
     - Every slot id in the H2 `assign.jsonl`, and every reserve replacement drawn later, must have **exactly one terminal disposition**:
       - `merged` (with its final id in the merge manifest);
       - `dropped` (step, reason, `matched_ref`);
       - `unaskable → replaced by <slot>`;
       - `undrawn reserve`.
     - `reconcile` joins `assign.jsonl`, `ledger.jsonl`, the draft files and the merge manifest independently. It refuses a slot with no disposition, a slot with two, a draft row with no slot, and a manifest id with no slot.
     - The per-step equation rows in = kept + dropped + flagged also holds.
     - Agent-returned counts are compared with `reconcile`. A mismatch stops the run.
   - (f) **Tooling and input lock (FF16).** `lock` records sha256 of:
     - `eval/bv10.py`, `eval/bv2.py`, `eval/benchmark.py`, `gen1_sets.py`;
     - `gen10.py`, `plan.json`, `inventory.jsonl`;
     - `index/lookup.jsonl`, `index/lookup.meta.json`, `lookup.py`, `index/chunks.jsonl`, `corpus.json` and the five source PDFs.
     - Every command refuses on a mismatch until a dated `unlock` is recorded.
     - Nobody edits these files during a live run.
   - (g) **Reply boundary (Codex risk; ruling 12).**
     - Agents write their reply to a file in the sealed work dir. Only `bv10.py relay` passes it on, and only ids, counts and reason codes matching a fixed grammar.
     - The same filter applies to tool stderr and exceptions.
     - Nothing else reaches the main thread or the agent log. A reply that fails the grammar is withheld, and the withholding is counted.

**Phase 2: sizing, assignment, freeze**

7. **Minimum useful n and the formula.** Both are pre-registered in gen10 at H1 and applied mechanically after S1.
   - (a) **Basis: what the set can decide.**
     - **Answered ≥ 0.95** (two-sided 95 % Wilson):
       - "Not met" is decidable from n = 100: 90 / 100 gives an upper bound of 0.945.
       - **"Met" is expected to be out of reach** at the dev ceiling of 0.964, which needs n ≈ 900. At n = 280, 274 answered would still be "met" (FF14). So the D2 rule stays the only verdict rule; this is a prediction, not a rule.
     - **Severe errors:** zero tolerance at **any** n (Codex metric note; ruling 12). Report-only status below a minimum n never waives it. 0 / 100 gives an upper bound of 3.7 %, 0 / 280 gives 1.3 %.
     - **≤ 0.5 % factual error cannot be established at this size** (it needs 765 error-free answers).
     - **Gate classes:** n = 20 all correct gives a lower bound of 0.84; n = 10 gives 0.72. These are descriptive counts.
   - (b) **Minimum useful n.** Below it a set is still sealed and used, but its verdicts are report-only. These are never stops.
     - F: 100 (pooled with eligible hf8 for totals; strata reported apart).
     - F row-eligible lookup stratum: 30 planned (item 19).
     - G: CLARIFY 10, ABSTAIN 20 (generic 10), trap 10.
     - I: I-ABSTAIN 20, I-COND 20 planned.
   - (c) **Caps** (applied across F, G and I together, in one assignment; FF3; ruling 4):
     - at most 1 per lookup key, for F, I-COND and I-ABSTAIN alike, so **a key is exclusive to one set** (FF9);
     - prose: at most 3 per `(doc, section)`;
     - **table sections: at most 15 keys per home section.** This is relaxed from 3, because 3 gives 76 and 15 gives 203 of the 356 keys, before marking. The relaxation is disclosed as a correlation trade-off, and per-table counts are reported;
     - at most 15 % of F from one (table, attribute) cell;
     - at most 1 per CLARIFY / ABSTAIN key.
   - (d) **Allocation.** Survival s = 0.85. Priority order, each capped at what exists:
     1. I-COND min(30, ·);
     2. I-ABSTAIN min(30, ·);
     3. F row-eligible lookup min(60, ·);
     4. trap min(15, ·);
     5. CLARIFY min(20, ·);
     6. ABSTAIN min(40, ·), with generic up to half;
     7. PJI PASS control min(15, ·);
     8. F prose, cond and table-gap, up to an F total of **280 merged**.
     - Strata inside F: `type:cond` ≥ 10 %, `doc_form` ≥ 10 % of identifier rows, zh : en 1 : 1 by seeded alternation, BV2 roles.
     - **Reserve:** the remaining assignable items in seeded order. It is used only for:
       - one replacement per "unaskable" slot;
       - one spare per set if the set ends more than 10 % below plan, decided from counts only.
     - **If the row-eligible lookup stratum ends below 30**, nothing beyond the one spare is added. Lookup-1 ruling 8 reports its blind k / n as it is, and G1a stays "uncertain" when its floors are not reached, as Generation-1 specifies (FF3).
   - (e) **PJI facts (decision 16, dated choice).** B1 existed because PJI was exhausted; the inventory now measures that. Assignable PJI facts go first to trap PASS and PJI PASS control. Any remainder forms an F stratum `doc:pji`, reported separately.

8. **Assignment, hashes, timeline.**
   - `assign` draws by seeded stratified sampling (seed 20261029) under item 7. It writes `assign.jsonl` and `plan.json`.
   - `gen10.py` holds:
     - every brief: extraction, completeness audit, PDF verifier, Gate inventory, absence audit, proposal, marker, mark auditor, canary, writer, blind verifier, adjudicator, recheck, topic, near-duplicate, family, evidence auditor;
     - the exclusion rule, the filter and widening rule, the item 7 formula and caps;
     - the proposal-volume formula;
     - the item 17 rule text.
   - **Timeline:**
     1. **H1:** gen10 sha256 committed;
     2. pilot (slice inventory hash → marking → `pilot_plan.json` hash → writers → `merge --dry`);
     3. full extraction, PDF verification, Gate inventories, proposals;
     4. `inventory.jsonl` hash;
     5. marking, audits, S1;
     6. `assign`;
     7. **H2:** `plan.json` + `assign.jsonl` sha256 committed with the S1 counts;
     8. writers through merge.
   - Changes after H1 or H2 need a new hash and a dated note before the affected run.
   - The main thread writes and hashes `gen10.py`, which holds no question and no fact. It never opens `inventory.jsonl`, the marks, `assign.jsonl`, `plan.json` or the drafts. rag-reviewer recomputes the hashes.
   - **Disclosure (every report):** "fresh questions from a corpus fact inventory; long-tail population of the manuals by construction; not customer traffic; dev covers the common facts".

**Phase 3: writing and checks**

9. **Writers.**
   - Fresh-context Sonnet agents. Each slot record holds:
     - the inventory tuple;
     - the section text (and, for lookup facts, the PDF verifier's page reference);
     - language, role and type, and the `doc_form` or condition to state;
     - for G / I slots, the class definition (item 12).
   - One question per slot. "Unaskable" with a reason code becomes a disposition (6e).
   - Writers see nothing else: no inventory, no question set, no retriever, no `eval/results/`, no `reviews/`, no Gate-2 material.

10. **Process per question:**
    1. writer
    2. `check`
    3. `provenance`
    4. `strip`
    5. blind verifier (also `plausible:yes|no`)
    6. `compare`
    7. adjudicator
    8. light novelty recheck against the bundle (canaries, `matched_ref`)
    9. `jaccard` (0.5) plus the semantic and cross-language near-duplicate agent, over the new sets, the eligible hf8 rows and the bundle
    10. family agent (G CLARIFY / ABSTAIN; 1 per key)
    11. **evidence auditor**: reads drafts, chunk text and, for lookup facts, the PDF page. It never reads `row_text` or the bundle. It checks attribute, condition, scope and row for fact rows, and unsupported / ambiguous / partial for topic rows
    12. rewrites: at most 2, each re-verified and rechecked through steps 8–11
    13. `merge`
    - **Tripwire:** if step 8 drops more than 20 % of a set's rows, the run stops with counts. That means marking failed.

11. **Script checks** (refuse; merge prints numbers only):
    - validate; lang note.
    - **Fact binding:**
      - `answer_key` equals the inventory value (lookup: equal to the PDF verifier's value);
      - every value token in `answer_key` occurs in `relevant_chunk_ids` text;
      - pages come from the chunks.
    - **Condition rule** (FF9; ruling 10):
      - **F and other PASS rows** whose fact is `cond:family`, `cond:mode` or `cond:context` must contain the condition token. Families are matched by `BV9_FAMILY_NAMES` (DEV / M0X / BVP / OMSX). Modes and settings come from the CiA 402 mode and PDO-mapping token list fixed in gen10, zh and en. A context condition must appear verbatim as the inventory's condition token.
      - `cond:scope` rows must name an in-scope family, or have an `answer_key` that states the scope.
      - **`class:i-cond` rows are exempt from this rule and checked inversely:** they must **not** contain any condition token of their key. Their `answer_key` must list every value with its condition.
    - **Row eligibility:** for `type:lookup` rows, `lookup.eligible()` logic (item 17), run sealed-side with counts only, must mark the row eligible. Otherwise the row is re-typed `type:table-gap`.
    - Gate labels as in Benchmark-8 items 4 and 12.
    - Caps and strata.
    - `reconcile` passes (6e); no canary id; lock matches.

12. **Classes** (Benchmark-8 item 4, kept unless changed here):
    - **F** has five strata:
      - `type:lookup` (row-eligible lookup facts);
      - `type:table-gap`: the **manual-coverage slice** (Codex 2; ruling 6). These are table facts without an eligible Lookup-1 record. They are reported separately and never counted in Lookup-1 ruling 8 or G1a;
      - `type:prose`;
      - `type:cond`;
      - `doc:pji` if any.
    - **G:**
      - CLARIFY (`partial`), ABSTAIN (`generic`), trap PASS / ABSTAIN, PJI PASS control;
      - CANopen / MIT yield no CLARIFY or trap. Drive families are not products (Generation-1 finding 12); their condition dependence is tested by I-COND.
    - **I:**
      - I-ABSTAIN (gold ABSTAIN);
      - I-COND (gold PASS with a required qualification; key-level).

13. **The 19 held part A rows.**
    - They are imported by the tool with `origin:bv8` and rechecked at steps 8–11 under the fixed tooling: recheck against the bundle excluding self, `matched_ref`, canaries, near-duplicate against the new sets, family, evidence audit.
    - Rows that pass merge into G and are reported as a separate origin stratum. Rows that fail release their RESERVED item (item 4).

14. **The 12 hf8 rows.**
    - Unopened; their file never changes.
    - **Within-set checks**, sealed-side, ids only:
      - the light same-fact recheck against the full bundle excluding self, with canaries and `matched_ref`;
      - near-duplicate and same-fact among the 12 and against all new rows;
      - the item 11 condition rule;
      - the zh / en same-fact check.
    - Failures are excluded from the pool and listed by id. The sealed row is never edited.
    - `Bench10_pool.json` (eligible ids, counts) is committed before Generation-1 freeze part 2.
    - hf8 is always reported as its own stratum: a different sampling design, writer-chosen salient facts (FF7).

15. **Topic overlap with dev for the Gate classes (decision).**
    - A topic-level match disqualifies (10c kept, now with `matched_ref` and canaries). Reason:
      - the Gate fit, Gate-2 and the LLM-ANS prompts were developed on dev and holdout_v6 topics;
      - a blind generalisation test needs new topics.
    - An answerable same-attribute reference is still not a hit.
    - **No second tier.**
    - **If PJI topics are exhausted:** S1 says so in numbers, G uses whatever exists, and classes below their minimum are report-only.
    - **Expected:** Gate-2 "uncertain" (item 17), unless the systematic and proposal sources yield enough generic PJI topics. Nothing is selected or topped up on outputs.

16. **Benchmark-9 folded in (decision).**
    - Reasons:
      1. no Benchmark-9 question exists;
      2. bv9 as committed would run on the defective `apply`;
      3. I-COND and I-ABSTAIN are slices of the same lookup inventory, and key exclusivity across F and I (item 7c) needs one assignment;
      4. one hash, one lock, one sealed boot.
    - Cost:
      - `GEN9_SHA256` (36e2c88) is replaced by the H1 / H2 hashes. Generation-1 0(c) forbids changes only after the boot 1 commit, and no boot has happened. This is a re-binding before boot 1, recorded in the Generation-1 Result.
      - `bv9/` and `gen9.py` are archived unused.
      - The I file name changes (item 1).
    - Kept: the I class definitions, the disclosure, the `hi9-` ids, `V9_EXPECT` and store `v8`.

**Phase 4: sealing and use**

17. **Gate-2 rule, restated under decision 16** (replaces §八 12–16 for the blind decision; §八 17 unchanged).
    - **Pairing:** as in Benchmark-8 item 17. One frozen Package-1 run on the document path; `base` vs `final` from the same packages; grouped by gold label.
    - **Pools:**
      - E, B, L and C_b over G (including merged `origin:bv8` rows).
      - **N13 over unconditionally answerable gold-PASS rows only:** G PASS control, trap PASS, and F (new and eligible hf8). **I-COND rows are excluded** (FF8; ruling 10). Their PASS → ABSTAIN count is reported separately, report-only, because ABSTAIN on a question that leaves out its condition is not the lost answerable question N13 protects.
    - **Outcome order** (counts):
      1. **Feasibility:** E ≥ **10** (Codex 5; ruling 9), computed from `base` before any Gate-2 column is read.
         - Basis: at E = 10 with every case converted, the Wilson lower bound on the conversion rate is 0.72. At E = 3 it is 0.44. Ten also matches the CLARIFY minimum useful n.
         - Below 10 the result is **uncertain**: Gate-2 stays off and DEV CANDIDATE, with no top-up and no rerun. The paired counts are still reported.
      2. **Hard violation → not met:** N13 > 0, or L > min(2, ⌊C_b / 20⌋) (FF15). Below C_b = 20 no loss is allowed, and the bound is never above §八 12's 2.
      3. **Benefit → met** if B ≥ L + 3.
    - Stated plainly: N13 = 0 over about 300–400 PASS rows is much stricter than §八 13's 0 over about 40, and that is deliberate.
    - "Met" means recommend; adoption stays with the operator (decisions 7, 13).
    - Wilson intervals for B / E and L / C_b, the confusion matrices, the safety table, and the zh / en, `partial`, `generic` and origin subgroups are reported.

18. **Sealing** (Benchmark-8 item 15, kept):
    - merge shuffles with seed 0;
    - the agent log goes to `reviews/YYYY-MM-DD-Benchmark10-agent-log.md` (briefs, relayed returns, reconcile output, canary pass / void counts, withheld-reply count);
    - `V10F_EXPECT`, `V10G_EXPECT` and `V9_EXPECT` come from merge counts and are committed before any scoring;
    - each file is staged by path;
    - 「未經人工核對」;
    - no question, inventory or fact text goes to Codex or any external API.

19. **Use: separate populations, never pooled (Codex 1; ruling 5; FF7).**
    - **Three populations:**
      - **dev**: common questions, not blind, prompt-tuned;
      - **blind long-tail**: F by stratum, G and I;
      - **real traffic**: the future final-acceptance set (≥ 600 real questions), not available.
    - Every verdict and every table names its population and denominator. **Dev and blind results are never pooled**, and neither is presented as customer-traffic performance.
    - **The operator's targets are labelled by population.**
      - "Answered ≥ 95 %, long-tail blind estimate (F, n = …)" and the same target "on dev (common questions, not blind)" are separate rows.
      - **≤ 0.5 % factual error is stated as unestablishable at this size** on every population.
      - Only the real-traffic set can estimate traffic performance.
    - F is reported in total and per stratum: lookup, table-gap, prose, cond, `doc:pji`, hf8.
    - The `plausible:no` share is reported, so the long-tail skew is quantified.
    - **Lookup-1 ruling 8 and the G1a floors are computed on row-eligible `type:lookup` questions only** (new plus eligible hf8 lookup rows; ruling 6). Table-gap is reported as manual coverage.
    - Every set is scored once in Generation-1 after freeze part 2. G needs the Gate-2 freeze **and** part 2. After the Gate-2 decision, G becomes a regression set (10d).
    - Observed severe errors (H1–H3) keep zero tolerance on every set at any n.

20. **Tests** (`test_bv10.py`, plus `test_sealed_guards.py` from item 1). On toy data:
    - lookup key identity and fact counts; scope retention when values coincide; the key-level I-COND split; `row_eligible`;
    - `inv-check` verbatim refusal; the PDF-verifier mismatch excludes a fact;
    - `mark` refuses USED without a ref; USED beats RESERVED; self-exclusion;
    - double-marker assignability;
    - canary voiding, and merge refusing canaries;
    - status drops and undrop;
    - frozen-assignment reconciliation, including a slot missing before its first ledger entry, duplicate dispositions and orphan drafts;
    - lock refusal on code and on input files;
    - the relay grammar withholds text, stderr included;
    - seeded assignment, caps, key exclusivity and the formula;
    - the condition rule (F requires the token, I-COND forbids it, scope);
    - the hf8 pool manifest;
    - Gate-2 arithmetic (E < 10, C_b < 20, N13 excluding I-COND);
    - the `gen1_sets.SEALED_STORES` derivation in `sealed_replay` / `gen1_host`;
    - earlier suites unchanged.

**Feasibility, time, cost**

21. **Estimate (FF17)** as formulas of the S1 counts, with the planning value in brackets:
    - **Extraction** ≈ 36 batches + 15 % doubles + key-merge + completeness audit [≈ 45].
    - **PDF verifier:** ⌈assignable lookup facts / 20⌉ [≈ 10–15].
    - **Gate inventories, absence audits and proposals** [≈ 25, from the pilot yield].
    - **Marking:** 2 × ⌈items / 40⌉ (marker B on UNUSED only) + canary agents (1 per comparison batch) + audits [≈ 120–150].
    - **Pilot** [≈ 15].
    - **Writing through merge:** ⌈written / 10⌉ × about 8 roles (writer, verifier, adjudicator, recheck, near-duplicate, family, evidence auditor, rewrites) + canaries + voided reruns; written ≈ 330 F + 100 G + 60 I [≈ 400–450].
    - **Reviews** [5].
    - **Total ≈ 600–700 agent calls**, about 2 working days including review rounds.
    - No GPU host; no money beyond the subscription and the Codex quota.

**Consequences for Generation-1 (ruling 5: every item that changes; a dated note in the Generation-1 Result when this section is approved)**

22. **Generation-1 changes:**
    - **What waits:** only boot 1's p3 sealed jobs and what follows. Dev prompts, dev judging, freeze part 1 and latency proceed now. The Gate-2 freeze (0(e)) needs `V10G_EXPECT`.
    - **Item 0(b):** becomes "Benchmark-10 F, G and I sealed; `V10F_EXPECT`, `V10G_EXPECT`, `V9_EXPECT` and `Bench10_pool.json` committed".
    - **Item 0(c):** bound by the gen10 H1 / H2 hashes instead of `GEN9_SHA256`. `gen1_sealed.ALLOWED` follows.
    - **Item 12 (definitions):** adds the three populations. "Answerable" for part B becomes F, with strata. Answered and correct are computed per population, never pooled.
    - **Item 13 (judges):** the sealed budget is computed from the merged F + G + I + hf8 n.
    - **Item 14 (verdicts):** verdicts are given per population. The F verdict is labelled "long-tail blind estimate", with dev shown beside it as "common, not blind". ≤ 0.5 % is stated as unestablishable. The minimum-n table is recomputed for the merged n. "Met" on ≥ 0.95 is expected (not ruled) out of reach. Zero tolerance applies at any n.
    - **Item 15 (G1a / Benchmark-9):**
      - "Benchmark-9" becomes Benchmark-10 I (`holdout_v7_ident.jsonl`);
      - "F15–F16" becomes the row-eligible `type:lookup` stratum of F, with the floors unchanged (≥ 8 reaching `final` PASS with rows, ≥ 5 authorised);
      - table-gap questions are excluded.
    - **Item 16 (Gate-2):**
      - freeze contents `V8A_EXPECT` → `V10G_EXPECT`, plus `V10F_EXPECT` and `Bench10_pool.json` (the N13 pool);
      - the rule text sha → this item 17 (E ≥ 10, `min(2, ⌊C_b / 20⌋)`, N13 without I-COND);
      - the scoring input is no longer "v7a only": it is `v7a` + `v7c` + the eligible `v7b` ids, all behind the Gate-2 freeze **and** part 2.
    - **Item 17 (part B and Benchmark-9):** part B → F = `v7c` + eligible `v7b`, reported by stratum; Benchmark-9 → I; the recommendation gate counts H1–H3 across dev, F, I and G.
    - **Item 21 (freeze guards):** the guards for `v7c` and `v8` need part 2, and `v7a` also needs the Gate-2 freeze. The stores come from `gen1_sets.SEALED_STORES`.
    - **Store and guard tests:** p3 refusal tests, plus `test_sealed_guards.py`.
    - **Lookup-1 ruling 8:** "Benchmark-8 part B lookup batch" → row-eligible `type:lookup` F questions (new plus eligible hf8). The rule is unchanged. The PDF-verifier exclusions are reported as Lookup-1 findings.
    - **PIPELINE §八:** a dated note (decision 16) that items 6–16 and 10a–10e are restated by Benchmark-10 items 7, 15 and 17.

**Reviews**

23. **Review order:**
    1. fault-finder and Codex A on rev 1 (done);
    2. rev 2, then a short targeted Codex A2 on the changed rules (high);
    3. approval under decision 16;
    4. implementation, then the code `reviewer`;
    5. pilot;
    6. run;
    7. **rag-reviewer** (ids, counts, reconcile, hashes, code, agent log; never set files);
    8. **Codex B** (high).
    - Raw texts go to `reviews/YYYY-MM-DD-Benchmark10-*.md`.
    - Then 「claude_2 ACCEPTED（待最終驗收）」.

**Out of scope**
- running any pipeline or scoring
- changing the hf8 file, dev, the old holdouts, bv2–bv9 behaviour, or the frozen `package.py` / `package2.py` / `lookup.py` / `eval/benchmark.py`
- ESCALATE and errata (D4); multi-turn (D7)
- the real-traffic final acceptance
- §八 17's alternative
- any human check

### Choices claude_2 makes (decision 16, 2026-10-29)

1. Floors → minimum useful n, report-only below it; zero tolerance for observed severe errors at any n.
2. Gate-2: E ≥ 10, L ≤ min(2, ⌊C_b / 20⌋), N13 over unconditionally answerable rows.
3. Topic overlap with dev disqualifies; no second tier.
4. B1 relaxed to "unused PJI facts allowed".
5. Benchmark-9 folded in; I file renamed to close the lookup / deploy guard gap.
6. ABSTAIN proposers see the USED topic keys; systematic absence source added.
7. Table-section cap 15.
8. Lookup gold from the PDF page, not `lookup.jsonl`.

### Operator items

None blocking. GPU-host scoring stays in Generation-1 (decision 6).

### Rev 1 → rev 2

**Fault-finder (`reviews/2026-10-29-Benchmark10-spec.md`)**

| Finding | Resolution |
|---|---|
| FF1 BLOCKER: new names outside sealed guards | Item 1: names reuse patterns every path guard already matches (`holdout_v7_*`); I renamed from `holdout_v8_ident` (outside `lookup` / `deploy` guards); new store key `v7c` from the single source `gen1_sets.SEALED_STORES`, which `sealed_replay` / `gen1_host` derive from; `ALLOWED` moved to bv10; `test_sealed_guards.py` enumerates every guard × every new path; `package.SEALED` is the one recorded exception (frozen); registry not used for path guards because two of them are frozen (ruling 1) |
| FF2: holdout_v1 gap false | Corrected: holdout_v1 is in v2 dev; references 1,347, bundle 1,378; CANopen ≈ 522, MIT ≈ 109; Choice 6 of rev 1 and the item 14 holdout_v1 clause removed (ruling 2) |
| FF3: caps shrink the lookup pool | Key identity stated; pool recomputed (356 keys / 29 home sections; cap 3 → 76, 15 → 203); table-section cap 15 with disclosure; caps across sets; cap ceiling in S1; below-30 lookup outcome pre-registered (items 3a, 5e, 7c, 7d; ruling 4) |
| FF4: ruling 8 / G1a population change | `row_eligible` by Lookup-1 item 17, notes-only kinds included; table-gap is a separate manual-coverage slice outside ruling 8 / G1a (items 3a, 11, 12, 19, 22; ruling 6) |
| FF5: circular lookup gold | PDF verifier on page text and image, blind to `row_text`, `typed` and chunks; mismatches excluded and reported as Lookup-1 findings; evidence auditor never reads `row_text` (items 3d, 10.11; ruling 3) |
| FF6: ABSTAIN generation repeats Benchmark-8 | Systematic absence source plus proposers given USED keys; volume set from pilot yield; report-only below minimum (item 3e; ruling 10) |
| FF7: representativeness | Populations never pooled, targets labelled, per-stratum F, hf8 its own stratum, `plausible` flag (items 2, 14, 19, 22; ruling 5) |
| FF8: N13 over I-COND | N13 excludes I-COND; I-COND PASS → ABSTAIN report-only (item 17) |
| FF9: condition rule refuses I-COND; F / I share keys | I-COND exempt and checked inversely; key-level I-COND marked USED if any value is USED; key exclusive across sets; token lists defined (items 3a, 5a, 7c, 11) |
| FF10: benchmark.py discrepancy | Recorded as resolved: listed for clean-tree only, hashed by neither freeze (facts table; ruling 11) |
| FF11: count definitions | Key identity and attributes bound in item 3a; both recounts stated |
| FF12: reserved logic cannot fire | Rewritten: RESERVED never assigned; USED beats RESERVED; failure releases to reserve (items 4, 13) |
| FF13: Benchmark-8 doc discrepancies | Recorded in the item 0 dated line, following the log |
| FF14: "met out of reach" worded as a rule | Reworded as an expectation (items 7a, 22) |
| FF15: loss bound above 2 at large C_b | `min(2, ⌊C_b / 20⌋)` (item 17) |
| FF16: lock omits inputs | Lock includes lookup, chunks, `lookup.py`, `corpus.json`, PDFs, inventory (item 6f) |
| FF17: estimate low | Formula of S1 counts; ≈ 600–700 calls (item 21) |
| FF18: canary truth; "recall" | Mark auditor spot-checks canaries; "extraction agreement", nominal (items 3c, 5d) |
| FF19: S1 granularity during Generation-1 work | Document × class totals only until freeze part 1; composition after (item 3f) |

**Codex review A (`reviews/2026-10-29-Benchmark10-codexA.md`)**

| Finding | Resolution |
|---|---|
| Required 1: factual vs traffic target | Item 19 populations; item 22 Generation-1 items 12 / 14 / 17 changes; ≤ 0.5 % unestablishable stated (ruling 5) |
| Required 2: Lookup-1 eligibility denominator | Table-gap slice; ruling 8 and G1a on row-eligible only (items 12, 19, 22; ruling 6) |
| Required 3: reconcile against frozen assignments | Item 6e: exactly one terminal disposition per H2 slot and reserve draw, joined with drafts and the merge manifest (ruling 7) |
| Required 4: keep applicability when values coincide | Item 3a `applicability` and `cond:scope`; item 11 scope check (ruling 8) |
| Required 5: Gate-2 from 3 cases | E ≥ 10 for any recommendation; below that uncertain, off (item 17; ruling 9) |
| Risk: extraction "recall" | Renamed agreement; completeness unknown unless audited (item 3c; ruling 12) |
| Risk: reply scanner placement | `relay` boundary before the main thread and logs, stderr included (item 6g; ruling 12) |
| Optional: completeness audit | Adopted, 5 seeded sections, report-only (item 3c) |
| Metric note: zero tolerance at any n | Items 7a, 19, 22 and Choice 1 (ruling 12) |
| Do not change | Kept: sealed files unopened, no output-based selection, single blind pass, frozen pipeline |

**claude_2 rulings 1–12 (2026-10-29)**: applied as mapped above. Ruling 1 → item 1; 2 → facts table, item 4; 3 → item 3d; 4 → items 7c, facts table; 5 → items 19, 22; 6 → items 12, 19; 7 → item 6e; 8 → item 3a; 9 → item 17; 10 → items 3e, 11, 17; 11 → facts table; 12 → items 3c, 6g, 7a.
