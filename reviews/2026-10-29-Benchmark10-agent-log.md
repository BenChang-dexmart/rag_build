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
