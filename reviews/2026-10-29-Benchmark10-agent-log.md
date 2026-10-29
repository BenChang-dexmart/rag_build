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
