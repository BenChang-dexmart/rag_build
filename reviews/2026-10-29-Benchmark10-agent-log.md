# Benchmark-10 agent log (2026-10-29)

Orchestrator for claude_2. Counts, ids, hashes and reason codes only (item 18; relay grammar, item 6g). Not committed.

## Tool steps (relayed `bv10.py` output, verbatim)

- lock: `locked: 1, files: 17, absent: 2`
- prep: `sections: 251, files: 4`
- sections: `batches: 46, sections: 249, chars: 290340`
- inv-lookup: `keys: 356, facts: 890, icond: 141, scope_limited: 7, sections: 29`
- status: `ledger: 0, dropped: 0, unaskable: 0, withheld: 0`

## Agents

- briefs sent: 0
- agent calls: 0
- relayed returns: none
- reconcile: not run (no slots)
- canaries: pass 0, void 0
- withheld replies: 0

## STOP (orchestrator, 2026-10-29): `pilot-brief-paths`, before any agent call

- reason code `pilot-brief-paths`: gen10 brief paths and commands cannot reach the pilot directory. `W` is taken from `BV10_DIR` only, and `RUN` has no `BV10_PILOT=1`. Checked by rendering `marker M001 A` with `BV10_PILOT=1`: every path is under `bv10/`, never `bv10/pilot/`, and the command runs in full mode. Under that brief, pilot agents would write into the full-run `marks.json`, `canaries.json` and the append-only `ledger.jsonl`, and that cannot be undone. Item 6d puts the pilot before any fan-out, so no full extraction was started either.
- Further gaps, listed for the same fix round:
  - `order`: the run brief puts the pilot after assign. Spec item 8 has it at timeline step 2, and item 3e sizes the full ABSTAIN proposal round from the pilot's yield.
  - `target-s-undefined`: the per-scope ABSTAIN target `target_s` is not defined in the spec, in gen10 `PROPOSAL_VOLUME` or in bv10. Nothing in bv10 calls `proposal_volume`.
  - `pilot-inv-merge`: `agreement` and `inv-merge` iterate over every batch in `sections.json`. With 1 pilot extraction batch both refuse, so pilot prose cannot enter the pilot inventory.
  - `pilot-used-topics`: `used-topics` refuses before a pilot `inventory.jsonl` exists, but the proposal brief reads `used_topics.json`.
  - `agreement-rule`: the run brief says stop below 0.80, while spec item 3c says extract every batch twice. Which one governs?
  - `pdf-volume`: `mark-batches` admits only facts that passed PDF verification, so every lookup value fact needs verifying. That is 57 PDF batches of 20, against the spec estimate of ≈ 10–15.
  - `refs-sealed-read`: `refs` (item 4) has the tool copy holdout_v3 / v4 / v6 into the bundle. The run brief forbids touching those files. Confirm that the tool-side copy is allowed.
- Work dir state: `lock.json` recorded (17 files; `inventory.jsonl` and `plan.json` absent). `corpus.txt`, `src_pji.txt`, `products.txt`, `completeness_sections.json`, `sections.json`, `src/X01–X46` and `inv/lookup.jsonl` were written. A fix to `gen10.py` or `bv10.py` needs a dated `unlock` and a new H1.
- H2: none (assign not run).

## Orchestrator run 3 (pilot only, `BV10_PILOT=1`, 2026-10-29 21:24–21:41)

Pilot dir started empty (wiped after run 2). Full dir untouched: full `ledger.jsonl` absent (0), no full marks / canaries.

### Tool steps (relayed `bv10.py` output)

- lock check: ok (`lock_check()` against `bv10/lock.json`)
- sections: `batches: 46, sections: 249, chars: 290340`
- prep: `sections: 251, files: 4`
- inv-lookup: `keys: 356, facts: 890, icond: 141, scope_limited: 7, sections: 29`
- refs: `bundle: 1347, hf8: 12, held: 19`
- pdf-batches: `batches: 57, facts: 1121` (pilot ran P01, P02 only: the batches holding pilot-batch facts, 15 + 16)
- pilot extraction batch: X04 (orchestrator choice: a batch with ≥ 10 lookup keys so the 10 pilot lookup slots can exist)
- pdf-apply P01: `gold: 15, excluded_wrong_value: 5`; P02: `gold: 18, excluded_wrong_value: 2` (re-applied once each by the orchestrator after both agents ended, against the concurrent-write race; idempotent). Pilot-batch lookup facts: 31 / 31 gold
- agreement: `matched: 68, union: 176, agreement: 0.3864, lower: 0.3176, upper: 0.4600, rule: double_all` (below 0.80: item 3c / ruling 5; X04 already has both runs; not a stop)
- inv-merge: `tuples: 244, facts: 143, table_gap: 61`
- used-topics: `keys: 0` (no marks yet; ruling 4)
- gate-add abstain: generic `accepted: 17, rejected: 3`; pji57 `18 / 2`; pji78 `20 / 0`; pji106 `17 / 3`; canopen `12 / 8`; mit `14 / 6` (unresolved 0 each)
- inv-hash (pilot): `inventory: 272, sha256: 169072283776904598db1661b371d3dfa1f64b674d9fa9bb08477edeba907d40`; canopen abstain 12, canopen fact 174, generic abstain 17, mit abstain 14, pji106 abstain 17, pji57 abstain 18, pji78 abstain 20
- completeness: not run (not in item 6d; 0 of the 5 seeded sections lie in X04)
- mark-batches: `batches: 7, items: 272` (M001–M007)
- mark results applied: M002 A (run 2) used 5 / unused 35; M005 A (run 2) used 15 / unused 25; M007 A used 18 / unused 13 / reserved 1. No B marks applied.
- status: `ledger: 0, dropped: 0, unaskable: 0, withheld: 2`
- reconcile: `refused: no_assignment` (assign not reached)

### Agents

- briefs written: 44 (extraction 2, pdfverify 2, proposal 6, absence 6, canary 14, marker 14; the 12 reruns reused their brief files)
- agent calls: 50 (extraction 2, pdfverify 2, proposal 6, absence 6, mark canary 14 + 6 reruns, marker A 7 + 6 reruns, marker B 1)
- relayed returns: extraction `rows 119 / 125, accepted 119 / 125`; pdfverify `records 20, found 20` ×2; proposal `proposed 20` ×6; absence `checked 20`, absent 17 / 18 / 20 / 17 / 12 / 14; canary pos / neg 2–4 each; marker A replies M001–M007 (first runs) items 46 / 46 / 46 / 46 / 46 / 48 / 38; marker A reruns (M001–M006) items 46 / 46 / 46 / 46 / 48 / 46 (M003, M006 re-relayed after their agents ended); marker B M007 items 18
- canaries (mark): pass 3 (M002 A run 2, M005 A run 2, M007 A), void 11 (A first runs M001–M006: 6; A reruns M001, M003, M004, M006: 4; B M007: 1)
- void causes (canary type × judgement counts): negative canary marked USED (M001 A ×2, M002 A, M003 A ×2, M004 A ×2, M005 A); positive canary marked UNUSED (M006 A ×2, M007 B)
- batches stopped by the tool (second void): mark:M001:A, mark:M003:A, mark:M004:A, mark:M006:A
- withheld replies: 2 (relay counter)

### STOP (orchestrator, 21:40): `canary-failed-twice`

- 4 marking batches (M001 A, M003 A, M004 A, M006 A) misjudged a canary twice; the tool set them `stopped`. The run brief makes a twice-failed canary a stop. No workaround was tried.
- Steps not reached: marker B (6 batches), proposal-volume, pilot assign, writers, checks, comparisons, `merge --pilot`.
- Note: mark:M001:A holds 3 canary runs (the rerun canary agent registered twice). Its second void was judged against the last run, which the marker's input carried (6 / 6 present); the cause is a negative marked USED, not an id mismatch.
- Not a time stop.
- Void classification (ids and `expected_gate` only, no text): negative canary marked USED, 10 cases: 3 with the paired positive's reference among `matched_refs`, 7 matched only to other candidate references (`canary_judge` fails a negative matched to any reference; the canary brief only makes it differ from its paired reference). Positive canary marked UNUSED, 9 cases, all with an ABSTAIN (4) or CLARIFY (5) reference: the canary brief lets a positive paraphrase any reference, while the marker brief counts a fact item as USED only against a reference that has an answer (reason code `canary-brief-ref-class`, a gen10 brief conflict). Writer vs marker error is not separable without content; the item 5d canary spot-check is the spec's tool for it.
- Full dir check after the stop: `bv10/` holds only its run-1 files plus `pilot/` (no `ledger.jsonl`, `marks.json`, `canaries.json`, `mark/`, `void/`).
- Deviations from the bare briefs: every agent prompt pointed to its gen10 brief file; the 6 canary reruns and 6 marker reruns added one sentence "overwrite any existing file named in the brief" (no wider file access).
- The 2 withheld lines came from tool output inside agent runs; every orchestrator `relay` call passed its lines.

## Orchestrator run 4 (pilot only, `BV10_PILOT=1`, 2026-10-29 from 21:52)

Pilot dir started absent (wiped after run 3). Full dir untouched (ledger 0). gen10 sha256 4dcddc41dad41510519bf93de8cac12445ff1640ec14d78685235db5c44742b6.

### Tool steps (relayed `bv10.py` output)

- lock check: ok
- sections: `batches: 46, sections: 249, chars: 290340`
- prep: `sections: 251, files: 4`
- inv-lookup: `keys: 356, facts: 890, icond: 141, scope_limited: 7, sections: 29`
- refs: `bundle: 1347, hf8: 12, held: 19`
- pdf-batches: `batches: 57, facts: 1121` (pilot ran P01, P02)
- extraction X04 runs 1 / 2 relayed: `rows: 107, accepted: 107`; `rows: 103, accepted: 103`
- pdfverify P01 / P02 relayed: `records: 20, found: 20` ×2
- pdf-apply P01: `gold: 15, excluded_wrong_value: 5`; P02: `gold: 18, excluded_wrong_value: 2` (re-applied once by the orchestrator after both agents ended)
- agreement: `matched: 40, union: 170, agreement: 0.2353, lower: 0.1778, upper: 0.3045, rule: double_all` (below 0.5: run 3 ruling 3 → claude_2 reviews the extraction brief before the full run; not a stop)
- inv-merge: `tuples: 210, facts: 138, table_gap: 88`
- used-topics: `keys: 0`
- proposal relayed: `proposed: 20` ×6 (generic, pji57, pji78, pji106, canopen, mit)
- absence relayed / gate-add abstain (literal `gate/abstain.<scope>.jsonl`): generic `checked 20, absent 19` → `accepted: 19, rejected: 1`; pji57 `20 / 19` → `19 / 1`; pji78 `20 / 20` → `accepted: 0, rejected: 20`; pji106 `20 / 17` → `17 / 3`; canopen `20 / 15` → `15 / 5`; mit `20 / 15` → `15 / 5` (unresolved 0 each)
  - pji78 reason code `absence-brief-scope` (structure counts only): absent_true 20, forms ≥ 3 20, zh+en 20, documents ⊇ all five 0 (each audit row lists 1 document). The gen10 absence brief says a product scope searches only that product's manual; `absence_ok` requires all five documents. Not a listed stop; recorded for claude_2. pji78 yield is 0 because of it, not because of exhaustion.
- inv-hash (pilot): `inventory: 254, sha256: 3ca7377301e6e8fbf4ce6c58ff630ea3658333c040f94b4ef60835532d2b4914`; canopen abstain 15, canopen fact 169, generic abstain 19, mit abstain 15, pji106 abstain 17, pji57 abstain 19
- mark-batches: `batches: 7, items: 254`
- canary mark A relayed: M001 `pos 2, neg 2`; M002 `2 / 2`; M003 `1 / 1`; M004 `2 / 2`; M005 `1 / 1`; M006 `pos 0, neg 2`; M007 `pos 0, neg 2`
- canaries.json: mark_M001_A … mark_M005_A registered (runs 1, voids 0 each); mark_M006_A, mark_M007_A not registered (canary files hold pos 0 / neg 2 each)
- marker A relayed: M001 `items 44, used 5, unused 39`; M002 `44 / 8 / 36`; M003 `40 / 5 / 35`; M004 `44 / 7 / 37`; M005 `42 / 23 / 19` (all five applied: `mark/out/M00{1..5}.A.applied.json`)
- marker A M006, M007: `mark-input` refused (`refused: no_canaries`, withheld at the relay as `withheld: 1`; the `batch: mark_M00x_A` token fails the grammar); no marks written
- mark batch composition (counts only): M001–M004 fact 40 each, candidate refs 15, answered 14; M005 fact 9 + abstain 31, refs 230, answered 7; M006 abstain 40, refs 222, answered 0; M007 abstain 14, refs 222, answered 0
- status: `ledger: 0, dropped: 0, unaskable: 0, withheld: 3`

### Agents

- briefs written: 33 (extraction 2, pdfverify 2, proposal 6, absence 6, canary 7, marker 7)
- agent calls: 30 (extraction 2, pdfverify 2, proposal 6, absence 6, mark canary A 7, marker A 7)
- canaries (mark A): pass 5 (M001–M005), void 0; M006 / M007 not registered. Void attribution (ruling 2): not needed (0 voids); `audit-sample voided` not run.
- withheld: 3 (relay counter; 2 from the M006 / M007 marker agents' `mark-input`, 1 from the orchestrator's diagnostic reproduction of M006)

### STOP (orchestrator, 22:09): `canary-no-answered-ref` (tool refusal `no_canaries`)

- mark:M006:A and mark:M007:A are abstain-only batches; their candidate lists hold 0 answered refs. The fixed canary brief (gen10 4dcddc41…42b6) allows a positive only on an answered PASS ref of kind fact, so no positive is possible; the canary writers produced pos 0 and registration did not happen; `mark-input` then refuses `no_canaries`. The brief fix covers fact batches only; Gate (abstain) batches have no valid positive under it. A gen10 / bv10 conflict for claude_2; no workaround tried.
- Steps not reached: marker A M006 / M007, marker B, proposal-volume, pilot assign, writers, checks, comparisons, `merge --pilot`.
- Not a time stop (stopped 22:09).
- Full dir check: untouched (no `ledger.jsonl`, `marks.json`, `canaries.json` in `bv10/`).

## Orchestrator run 5 (pilot only, `BV10_PILOT=1`, 2026-10-30 from 14:06)

Pilot dir started absent (wiped after run 4 ruling analysis). Full dir untouched (ledger 0). gen10 sha256 0e940bbccba0de585b72ac9d06407e2ab8a22754577538106fc5d126709ed660 (= `gen1_sets.GEN10_SHA256`). Lock: `unlocked: False`, 17 files, last event lock 2026-10-30T14:02:05.

### Tool steps (relayed `bv10.py` output)

- lock check: ok (`lock_check()` + `gen10()` sha / SPEC)
- sections: `batches: 46, sections: 249, chars: 290340`
- prep: `sections: 251, files: 4`
- inv-lookup: `keys: 356, facts: 890, icond: 141, scope_limited: 7, sections: 29`
- refs: `bundle: 1347, hf8: 12, held: 19`
- pdf-batches: `batches: 57, facts: 1121` (pilot runs P01 15 / P02 16 X04 facts; X04 lookup facts 31, 2 sections)
- extraction X04 runs 1 / 2 relayed: `rows: 65, accepted: 65`; `rows: 127, accepted: 127` (extract_ok entries 2)
- pdfverify P01 / P02 relayed: `records: 20, found: 20` ×2
- pdf-apply P01: `gold: 15, excluded_wrong_value: 5`; P02: `gold: 18, excluded_wrong_value: 2` (re-applied once by the orchestrator after all four agents ended). X04 lookup facts: 31 / 31 gold
- agreement: `matched: 40, union: 144, agreement: 0.2778, lower: 0.2111, upper: 0.3560, rule: double_all` (same-fact rule c9753b7; below 0.80 → item 3c `double_all`, not a stop; still below 0.5)
- inv-merge: `tuples: 144, facts: 113, table_gap: 65`
- used-topics: `keys: 0`
- proposal relayed: `proposed: 20` ×6 (generic, pji57, pji78, pji106, canopen, mit)
- absence relayed / gate-add abstain (literal `gate/abstain.<scope>.jsonl`): generic `checked 20, absent 19` → `accepted: 19, rejected: 1`; pji57 `20 / 17` → `17 / 3`; pji78 `20 / 16` → `16 / 4`; pji106 `20 / 17` → `17 / 3`; canopen `20 / 16` → `16 / 4`; mit `20 / 12` → `12 / 8` (unresolved 0 each; pji78 now accepted after the all-five-documents brief fix)
- inv-hash (pilot): `inventory: 241, sha256: c89a91bb99386c0ef8211aa3cdae63b0acf8abd0a460fcb9b40803412d9b2fd1`; canopen abstain 16, canopen fact 144, generic abstain 19, mit abstain 12, pji106 abstain 17, pji57 abstain 17, pji78 abstain 16
- mark-batches: `batches: 7, items: 241`
- mark batch composition (counts only): M001–M003 fact 40 each, refs 15, answered 14; M004 fact 24 + abstain 16, refs 230, answered 7, gate refs 222 (mixed); M005, M006 abstain 40, refs 222, answered 0; M007 abstain 1, refs 222. Canary A briefs checked: fact wording M001–M003, mixed M004, gate M005–M007; all carry `BV10_PILOT=1`
- canary mark A relayed: M001 `pos 1, neg 1`; M002 `1 / 1`; M003 `2 / 2`; M004 `3 / 2`; M005 `1 / 1`; M006 `1 / 1`; M007 `2 / 2`; canaries.json: all 7 keys registered (runs 1 each)
- marker A relayed: M001 `items 42, used 4, unused 38`; M002 `42 / 5 / 37`; M003 `44 / 6 / 38`; M004 `45 / 18 / 27`; M005 `42 / 32 / 10`; M006 `42 / 36 / 6`; M007 `5 / 3 / 2` (relayed counts include canaries); all 7 applied (`mark/out/M00{1..7}.A.applied.json`), voids 0. A marks on real items: M001 used 3 / unused 37; M002 4 / 36; M003 4 / 36; M004 15 / 25; M005 31 / 9; M006 35 / 5; M007 1 / 0 (marks.json complete for every batch)
- canary mark B relayed: M001 `pos 1, neg 1`; M002 `1 / 1`; M003 `2 / 2`; M004 `2 / 2`; M005 `1 / 1`; M006 `3 / 3`; all 6 keys registered (B briefs: fact M001–M003, mixed M004, gate M005–M006). M007 B not run: 0 A-UNUSED items
- marker B relayed: M001 `items 39, used 1, unused 38`; M002 `38 / 2 / 36`; M003 `40 / 4 / 36`; M004 `29 / 3 / 26`; M005 `11 / 3 / 8`; M006 `11 / 3 / 8`; all 6 applied, voids 0. B marks on real items: M001 unused 37; M002 used 1 / unused 35; M003 2 / 34; M004 1 / 24; M005 2 / 7; M006 0 / 5
- canaries total (mark): pass 13 (A 7, B 6), void 0 → `audit-sample voided` not needed, no void attribution
- proposal-volume: abstain canopen `target 4, assignable 6, proposed 20, count 16`; generic `20 / 2 / 20, count 200` (cap 10 × target); mit `4 / 7 / 20, count 14`; pji106, pji57, pji78 `target 4, assignable 0, proposed 20, exhausted 1`
- s1 (pilot, counts): canopen abstain used 10 / assignable 6; canopen fact used 17 / assignable 127; generic abstain 17 / 2; mit abstain 5 / 7; pji106 abstain used 17; pji57 used 17; pji78 used 16; `pdf_gold: 31, pdf_excluded: 0, pdf_unchecked: 0`
- assign (pilot): `slots: 10, reserve: 132, plan_sha256: 1faa44f2a46e9720e37ee7063265317a7d5d922a717df28ca5504357e6a91793, assign_sha256: f0885529e304fc0b8ceee9664ca82986411441ffaf4feda225a214cbb093017e`; lookup 10
- deal: `batches: 1, slots: 10` (W001)
- writer W001 relayed: `rows: 10, unaskable: 0`
- check W001 (orchestrator rerun): `batch: W001, rows: 10, problems: 10, ids: [P0001 … P0010], retyped: 0`; reason class (counted, no text): `category` 10 / 10 (benchmark.validate: value not in `benchmark.CATEGORIES`)
- status: `ledger: 0, dropped: 0, unaskable: 0, withheld: 0`
- reconcile (pilot): `reconcile: fail, problems: 10` (the 10 P slots have no disposition: the run stopped before any step marker; expected at this point, not a separate finding)

### Agents

- briefs written: 46 (extraction 2, pdfverify 2, proposal 6, absence 6, canary mark 13, marker 13, writer 1, verifier 1 and canary recheck / neardup 2 built but not sent)
- agent calls: 43 (extraction 2, pdfverify 2, proposal 6, absence 6, canary mark A 7, marker A 7, canary mark B 6, marker B 6, writer 1)
- canaries (mark): pass 13, void 0; void attribution not needed (`audit-sample voided` not run)
- withheld: 0
- deviations: pdf-apply P01 / P02 re-applied once after all agents ended (concurrent-write guard, idempotent); `s1` run once for counts (read-only); every agent prompt pointed to its gen10 brief file, adding only "the brief is your only instruction; CLAUDE.md read-first does not apply; open nothing the brief does not name"

### STOP (orchestrator, 14:19): `writer-category-undefined` (tool refusal: `check` 10 / 10 problems)

- The writer brief (gen10 0e940bbc…d660) names the field `category` but gives no allowed value for PASS fact classes; `CLASS_DEF` for lookup / prose / cond / pji names none either (0 of 10 slot definitions mention category; only Gate classes carry "Labels: category: …"). `check` → `benchmark.validate` refuses any value outside `benchmark.CATEGORIES`, and the check reason file names only the wrong value, so the writer cannot converge within its 5 runs. All 10 rows carry the same rejected value. A gen10 brief gap for claude_2; no workaround tried (a rerun with the same brief has the same gap; telling the writer the list would change the brief).
- Steps not reached: verifier, compare, adjudicator, canary + recheck, canary + neardup, evidence, `merge F --pilot`.
- Not a time stop (stopped 14:19).
- Full dir check: untouched (no `ledger.jsonl`, `marks.json`, `canaries.json` in `bv10/`).

### run 5 (resume, 2026-10-30 14:21–14:29, gen10 dc4d2337…adcb = `gen1_sets.GEN10_SHA256`, commit 5f51d97)

Pilot dir kept as run 5 left it; no earlier step redone. Tool accepted the state under the new sha (no refusal).

- briefs rebuilt from gen10 (`BV10_PILOT=1`): writer, verifier, canary recheck:W001, canary neardup:W001, adjudicator, recheck, neardup, evidence (W001)
- writer W001 relayed: `rows: 10, unaskable: 0`; check (orchestrator rerun): `batch: W001, rows: 10, problems: 0, retyped: 0`; status `ledger: 40`
- writer side note (count only): `check` exited with a bare `AttributeError` on 2 runs when `notes` was a JSON list; passed once `notes` was a string. Brief says "notes token" without the type; for claude_2 (checker or brief)
- verifier run 1 relayed `verified: 10` but wrote no `verify/W001.json` → compare `agreed: 0, disputes: 10` (all verifier = none; ledger unchanged). Verifier rerun once (fresh agent, same brief + "write every output file the brief names"): relayed `verified: 10`; compare `agreed: 10, disputes: 0` → adjudicator not needed
- canary recheck:W001 relayed `pos: 3, neg: 3`; canary neardup:W001 `pos: 2, neg: 2` (both registered)
- recheck relayed `checked: 10, dropped: 0`; step `in 10, kept 10, dropped 0, flagged 0`; canaries pass (no void). Recheck drops 0 ≤ limit 2
- neardup reply withheld (relay grammar; `withheld: 1`); step `in 10, kept 10, dropped 0, flagged 0`; canaries pass (no void)
- evidence relayed `checked: 10, rewritten: 0, dropped: 0`; step `in 10, kept 10, dropped 0`
- `merge F --pilot`: `reconcile: ok, problems: 0` / `pilot: pass, recheck_dropped: 0` / `set: F, dry: 1, rows: 10, retyped: 0`
- standalone `reconcile` (pilot): `reconcile: fail, problems: 10`, all `no disposition`: the dry pilot merge writes no `merge/manifest.json`, so the standalone run sees no merged disposition. merge's own reconcile (with its in-memory manifest) is ok. Recorded as a reconcile mismatch for claude_2's ruling; nothing after it remained to run
- status: `ledger: 80, dropped: 0, unaskable: 0, withheld: 1`
- slots: written 10, passed 10, dropped 0 (no reason codes)
- canaries (comparison): pass 2 batches (recheck, neardup), void 0
- agent calls (resume): 8 (writer 1, verifier 2, canary 2, recheck 1, neardup 1, evidence 1); run 5 total 51
- full dir check: untouched (no `ledger.jsonl`, `marks.json`, `canaries.json` in `bv10/`). Not a time stop. Not committed

## Orchestrator run 6 (pilot only, `BV10_PILOT=1`, Sonnet medium sub-agents, 2026-10-30 15:37–15:54)

Pilot dir started absent. Full dir untouched (no `ledger.jsonl`, `marks.json`, `canaries.json` in `bv10/`). gen10 sha256 dc4d23370108083429ec753c211b5b4fed8b34b9d5c924170c9668356159adcb. Lock: `unlocked: False`, 17 files, last event lock 2026-10-30T14:29:31. Every agent call: model sonnet, effort medium.

### Tool steps (relayed `bv10.py` output)

- lock check: ok. sections `batches: 46, sections: 249, chars: 290340`; prep `sections: 251, files: 4`; inv-lookup `keys: 356, facts: 890, icond: 141, scope_limited: 7, sections: 29`; refs `bundle: 1347, hf8: 12, held: 19`; pdf-batches `batches: 57, facts: 1121` (pilot ran P01, P02)
- extraction X04 runs 1 / 2: `rows: 63, accepted: 63`; `rows: 80, accepted: 80`
- pdfverify P01 / P02: `records: 20, found: 20` x2; pdf-apply (re-applied once after all four agents ended): P01 `gold: 15, excluded_wrong_value: 5`; P02 `gold: 18, excluded_wrong_value: 2`
- agreement: `matched: 48, union: 95, agreement: 0.5053, lower: 0.4065, upper: 0.6036, rule: double_all` (below 0.80, not a stop; run 5 0.2778)
- inv-merge: `tuples: 95, facts: 63, table_gap: 4`; used-topics `keys: 0`
- proposals: `proposed: 20` x6. Absence relayed `checked 20`, absent: generic 20, pji57 15, pji78 18, pji106 18, canopen 16, mit 4. gate-add abstain (literal paths): generic `accepted 16, rejected 4`; pji57 `14 / 6`; pji78 `18 / 2`; pji106 `18 / 2`; canopen `16 / 4`; mit `4 / 16` (unresolved 0 each)
- inv-hash (pilot): `inventory: 180, sha256: 16375da247c235280337c9165e95c1d14a8e4f0d7993142b92df48e49b6ba317`; canopen abstain 16, canopen fact 94, generic abstain 16, mit abstain 4, pji106 abstain 18, pji57 abstain 14, pji78 abstain 18
- mark-batches: `batches: 5, items: 180`. Canary briefs checked by wording: A fact M001-M002, mixed M003, gate M004-M005; B the same; all carry `BV10_PILOT=1`
- canary mark A relayed pos/neg: M001 2/1, M002 2/1, M003 2/2, M004 3/2, M005 1/1. Marker A relayed items/used/unused (counts include canaries): M001 43/8/35, M002 43/11/32, M003 44/20/24, M004 45/35/10, M005 22/17/5; all five applied
- canary mark B relayed: M001 2/1, M002 2/2, M003 2/2, M004 2/2, M005 1/1. Marker B: M001 37/2/35, M002 35/3/32, M003 26/9/17, M004 12/2/10, M005 6/2/4; all five applied (B on all batches: every batch had A-UNUSED items)
- proposal-volume: canopen `target 4, assignable 9, proposed 20, count 11`; generic `target 20, assignable 0, exhausted 1`; mit `4 / 3 / 20, count 32`; pji57 `4 / 1 / 20, count 40`; pji106 and pji78 `target 4, assignable 0, exhausted 1`
- s1: canopen abstain used 7 / assignable 9; canopen fact used 17 / assignable 77; generic abstain used 16 / 0; mit abstain used 1 / 3; pji106 used 18; pji57 used 13 / 1; pji78 used 18; `pdf_gold: 31, pdf_excluded: 0, pdf_unchecked: 0`
- assign (pilot): `slots: 10, reserve: 80, plan_sha256: eca4b3d32a522daed78ebd1dd138a3647089662e7331cbcbdd5a902676d918e0, assign_sha256: c042970f587a68fbf3d7186ec4528cd4c6643f6ec585c6b0b4704fd67eec8da2`; lookup 10; deal `batches: 1, slots: 10` (W001)
- writer W001: `rows: 10, unaskable: 0`; check (orchestrator rerun) `problems: 0, retyped: 0`
- verifier run 1 relayed `verified: 10` but wrote no `verify/W001.json` (same as run 5); not compared; one fresh rerun with "write every output file the brief names": file written; compare `agreed: 10, disputes: 0`; adjudicator not needed
- canary recheck:W001 `pos: 2, neg: 2`; canary neardup:W001 `pos: 2, neg: 2`
- recheck run 1 returned `reply: written` but wrote no decisions file and no reply file (as the first verifier did); one fresh rerun: relayed `checked: 14, dropped: 2` (counts include the 4 canaries); applied, ledger 60, real rows dropped 0. Recheck drops 0 vs limit 2
- neardup run 1: relayed `checked: 10, flagged: 0, dropped: 1`; apply voided the decisions (canary misjudged): `decisions/neardup` empty, `void/W001.void1.json`, ledger unchanged at 60
- void attribution: `audit-sample voided` `canaries: 2, batches: 1`; markaudit voided relayed `canaries: 2`; `audit-apply`: `batch: W001, kind: neardup, canaries: 2, wrong: 0, markers: 2, stopped: 1` (both canaries judged correct, so the neardup agent is at fault on 2 canaries)
- status at stop: `ledger: 60, dropped: 0, unaskable: 0, withheld: 0`

### Agents

- agent calls: 45 (extraction 2, pdfverify 2, proposal 6, absence 6, mark canary A 5, marker A 5, mark canary B 5, marker B 5, writer 1, verifier 2, comparison canary 2, recheck 2, neardup 1, markaudit voided 1)
- canaries: mark pass 10 (A 5, B 5), void 0; comparison: recheck pass, neardup void 1 (writer not at fault: wrong 0; neardup agent at fault on 2 of 2)
- withheld: 0
- deviations: pdf-apply P01 / P02 re-applied once after all agents ended; every agent prompt pointed to its gen10 brief file plus "the brief is your only instruction; CLAUDE.md read-first does not apply; open nothing the brief does not name"; reruns (verifier, recheck) and the neardup / markaudit calls added "write every output file the brief names (create directories if missing), overwrite any existing file"; first-run agents that returned `reply: written` without writing (verifier, recheck) are a repeat of the run 5 verifier gap

### STOP (orchestrator, 15:53): canary stop on `neardup:W001`

- `audit-apply` reports markers 2, stopped 1: the neardup agent misjudged both canaries (writer wrong 0). The run brief makes a marker at fault on >= 2 canaries a stop. No workaround tried.
- Steps not reached: neardup rerun, evidence, `merge F --pilot`, reconcile. Item 6d verdict not reached (recheck drops 0 <= 2; reconcile not run).
- Not a time stop. Full dir untouched. Not committed.

### run 6 resumed on high (coordinator ruling, operator 2026-10-30 「還是維持sonnet high」; 15:56-15:59)

Every sub-agent call in this section: model sonnet, effort high. Resume started from the neardup step of W001, commands from `bv10.py` only; the tool accepted `compare-input` and `canary` after the stop (no refusal).

- fresh canary agent: relayed `pos: 2, neg: 2` (registered; canary file overwritten)
- neardup rerun (fresh agent, high): its reply was withheld by the relay (`withheld: 1`; my added instruction made it carry apply text); apply voided the decisions again: `void/W001.void2.json`, `decisions/neardup` empty, ledger unchanged at 60
- void attribution: `audit-sample voided` `canaries: 4, batches: 1`; markaudit voided (high) reply withheld (`withheld: 1`, second one); `audit-apply`: `batch: W001, kind: neardup, canaries: 4, wrong: 0, markers: 4, stopped: 1` (all four audited canaries correct, so the neardup agent is at fault on every canary; 2 of them the fresh ones)
- first void's relayed neardup counts (for the record): `checked 10, flagged 0, dropped 1` against 2 positive canaries (a positive canary must be dropped with its matched_ref); the second run's counts were withheld
- status at stop: `ledger: 60, dropped: 0, unaskable: 0, withheld: 2`
- agent calls in the resume: 3 (canary neardup 1, neardup 1, markaudit voided 1); run 6 total 48 (45 + 3)
- STOP (orchestrator, 15:59): second void of `neardup:W001`, tool set the batch `stopped` and the marker is at fault on all 4 audited canaries (>= 2). No workaround tried. Not reached: evidence, `merge F --pilot`, reconcile. Item 6d verdict not reached (recheck drops 0 <= 2). Not a time stop. Full dir untouched. Not committed.

## Orchestrator run 7 (pilot only, `BV10_PILOT=1`, Sonnet high, 2026-10-30 16:01-16:10)

Pilot dir absent at start and still absent (no write). Full dir untouched (ledger 0). gen10 sha256 8b0c33e2e1997f9d7a002cfa3109d0804817f06e9a7a1e0ae2d462db3d83e1e7 (= `gen1_sets.GEN10_SHA256`, = MILESTONES run 6 fix note).

- lock check: `lock_check()` refused `lock_mismatch, n: 2`; `BV10_PILOT=1 bv10.py sections` refused the same (`refused: lock_mismatch, n: 2`). Mismatched files (names only): `gen10.py`, `gen1_sets.py`. Last lock event in `lock.json` is 2026-10-30T14:29:31 (run 5 resume); the run 6 fix (commit 92e5d3d: gen10 sha dc4d2337...adcb -> 8b0c33e2...e1e7, one line in `gen1_sets.py`) was committed without a dated unlock and re-lock. `eval/bv10.py` is not mismatched. `gen10()` itself loads (sha and SPEC ok).
- STOP (16:10): `lock-not-rerecorded` (tool refusal). Re-recording needs `unlock` with a date and reason, which the run brief does not give the orchestrator. No workaround tried.
- Steps run: 0 of the pilot. Agent calls: 0. Briefs written: 0. Canaries: none. Withheld: 0. Not a time stop. Not committed.

### run 7 restarted from setup (coordinator: dated unlock and re-lock recorded; `locked: 1, files: 17, absent: 2`), 2026-10-30 16:04-16:27

Every sub-agent call: model sonnet, effort high; each prompt pointed to its gen10 brief file plus "the brief is your only instruction; CLAUDE.md read-first does not apply; open nothing the brief does not name; write every output file the brief names before you reply; never paste tool output". Lock check ok (`lock_check()` + `gen10()`), gen10 sha 8b0c33e2...e1e7. Pilot dir started absent. Full dir untouched (no `ledger.jsonl`, `marks.json`, `canaries.json` in `bv10/`).

#### Tool steps (relayed `bv10.py` output)

- sections `batches: 46, sections: 249, chars: 290340`; prep `sections: 251, files: 4`; inv-lookup `keys: 356, facts: 890, icond: 141, scope_limited: 7, sections: 29`; refs `bundle: 1347, hf8: 12, held: 19`; pdf-batches `batches: 57, facts: 1121` (pilot ran P01, P02)
- extraction X04 runs 1 / 2: `rows: 86, accepted: 86`; `rows: 97, accepted: 97`
- pdfverify P01 / P02: `records: 20, found: 20` x2; pdf-apply (re-applied once after the four agents ended): P01 `gold: 15, excluded_wrong_value: 5`; P02 `gold: 18, excluded_wrong_value: 2`
- agreement: `matched: 61, union: 122, agreement: 0.5000, lower: 0.4126, upper: 0.5874, rule: double_all` (below 0.80, not a stop; run 5 0.2778, run 6 0.5053)
- inv-merge: `tuples: 122, facts: 90, table_gap: 16`; used-topics `keys: 0`
- proposals `proposed: 20` x6. Absence relayed `checked 20`, absent: generic 18, pji57 19, pji78 17, pji106 16, canopen 16, mit 17. gate-add abstain (literal `gate/abstain.<scope>.jsonl`): generic `accepted 18, rejected 2`; pji57 `19 / 1`; pji78 `17 / 3`; pji106 `16 / 4`; canopen `16 / 4`; mit `17 / 3` (unresolved 0 each)
- inv-hash (pilot): `inventory: 224, sha256: 8c8794c97fd1324c69a9cd900dd3633a29c9aa1ac4ce2b00afe1b4d37d255eb4`; canopen abstain 16, canopen fact 121, generic abstain 18, mit abstain 17, pji106 abstain 16, pji57 abstain 19, pji78 abstain 17
- mark-batches `batches: 6, items: 224`
- canary mark A relayed pos/neg: M001 2/2, M002 2/2, M003 2/2, M004 3/3, M005 1/2, M006 1/1; marker A relayed items/used/unused (counts include canaries): M001 44/7/37, M002 44/8/36, M003 44/7/37, M004 46/20/26, M005 43/17/26, M006 26/13/13; all six applied
- canary mark B: M001 2/2, M002 2/2, M003 2/2, M004 3/2, M005 2/2, M006 1/1; marker B: M001 39/2/37, M002 38/4/34, M003 39/3/36, M004 28/7/21, M005 28/12/16, M006 14/6/8; all six applied
- canaries (mark): pass 12 (A 6, B 6), void 0 -> `audit-sample voided` not needed, no void attribution (writer 0, marker 0)
- proposal-volume: canopen `target 4, assignable 9, proposed 20, count 11`; generic `20 / 4 / 20, count 118`; mit `4 / 12 / 20, count 8`; pji106 `4 / 4 / 20, count 24`; pji57 `4 / 8 / 20, count 12`; pji78 `4 / 3 / 20, count 32`; no scope exhausted
- s1: canopen abstain used 7 / assignable 9; canopen fact used 20 / assignable 101; generic abstain 14 / 4; mit 5 / 12; pji106 12 / 4; pji57 11 / 8; pji78 14 / 3; `pdf_gold: 31, pdf_excluded: 0, pdf_unchecked: 0`
- assign (pilot): `slots: 10, reserve: 131, plan_sha256: 83c3ea9821c9e38fa2ae19546f66e5e1df64a7fd79568c5f95e89b7156f501b6, assign_sha256: a499e4fb1a7cc0156f02d769017a43cb6836349759c9ce9f609c3006ec5b75c1`; lookup 10; deal `batches: 1, slots: 10` (W001)
- writer W001 `rows: 10, unaskable: 0`; check `problems: 0, retyped: 0`
- verifier `verified: 10`, wrote `verify/W001.json` first time (the "write every output file" instruction held); compare `agreed: 10, disputes: 0`; adjudicator not needed
- canary recheck:W001 `pos: 2, neg: 2`; neardup:W001 `pos: 2, neg: 2`; both registered, void 0
- recheck relayed `checked: 14, dropped: 2` (counts include the 4 canaries; real rows dropped 0); neardup relayed `checked: 14, flagged: 0, dropped: 2` (same, canaries; real rows dropped 0); neither voided (the run 6 neardup stop did not recur); evidence `checked: 10, rewritten: 0, dropped: 0`
- `merge F --pilot`: `reconcile: ok, problems: 0` / `pilot: pass, recheck_dropped: 0` / `set: F, dry: 1, rows: 10, retyped: 0`
- status: `ledger: 100, dropped: 0, unaskable: 0, withheld: 0`

#### Agents

- agent calls: 47 (extraction 2, pdfverify 2, proposal 6, absence 6, mark canary A 6, marker A 6, mark canary B 6, marker B 6, writer 1, verifier 1, comparison canary 2, recheck 1, neardup 1, evidence 1)
- slots: written 10, passed 10, dropped 0; recheck drops 0 (limit 2)
- withheld: 0; reruns: 0; stops: none; not a time stop (finished 16:27)
- deviations: pdf-apply P01 / P02 re-applied once after all agents ended; the writer prompt carried one extra sentence "the notes field must be a single JSON string, not a list" (the run 5 AttributeError note); the first relay of replies for absence mit and marker A M004 was read before those agents had fully ended, and `gate-add` mit was rerun once afterwards (identical `accepted: 17, rejected: 3`)
- standalone `reconcile` not run (ruling: a dry pilot merge writes no manifest; merge's own reconcile is the pilot's)
