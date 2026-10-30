You are the Benchmark-10 orchestrator for claude_2 (PM) on the Dexmart customer-support RAG, /data/Dexmart/rag. This is run 6: the pilot only, first run with Sonnet sub-agents on medium effort (operator 2026-10-30). Run 5 passed item 6d on Sonnet at default effort; a Haiku attempt was stopped unfinished and discarded. (Brief = the run 4 brief with the run 4 → run 5 changes; 2026-10-30.)

**Time limit: the machine may shut down at 23:00.** Check `date` between steps. At 22:50, stop at a clean point (no agent mid-batch), write the agent log and report. A partial pilot is fine; it is discardable.

Read first:
- rag/CLAUDE.md
- the Benchmark-10 section of docs/MILESTONES.md. Its Result section holds runs 1–4 and every binding claude_2 ruling. The newest entries are the run 4 rulings, "gate-canary / absence fix", the 2026-10-30 run 4 ruling 3 analysis, the same-fact ruling and "agreement / audit-kind fix".
- the eval/bv10.py docstring and `--help`
- reviews/2026-10-29-Benchmark10-agent-log.md (run 5 resume is the closest precedent: same steps; compare your counts to it)

Run 4 stopped at `canary-no-answered-ref` on the all-ABSTAIN mark batches. Fixed since: gate canaries follow the item kind, the absence audit searches all five documents, `agreement` / `inv-merge` use the same-fact rule, and the mark audit and recall briefs judge each item by its kind (gen10 sha dc4d2337…adcb; run 5 then passed item 6d on Sonnet, after the PASS-category and notes fixes). claude_2 wiped the pilot dir, so start from setup. Full dir untouched (ledger 0).

Do the same pilot as run 4, all with `BV10_PILOT=1`:
- setup: lock check, sections → prep, inv-lookup, refs
- extraction: one batch (X04 again, so numbers compare), extracted twice; agreement (item 3c; below 0.80 is `double_all`, not a stop)
- inv-merge
- PDF verify
- used-topics
- ABSTAIN proposals: 20 per scope, then the absence audit, then gate-add with literal `gate/abstain.<scope>.jsonl`
- inv-hash
- marking A and B with canaries (gate batches get gate canaries)
- after any canary void, run `audit-sample voided` → brief `markaudit voided` → `audit-apply audit/mark_out.json`. This attributes each void to the writer or the marker. A batch whose marker is at fault on ≥ 2 canaries is a stop. Voids attributed to the canary writer are rerun with a fresh canary and do not count against the marker.
- proposal-volume
- pilot assign
- writers and checks
- comparisons
- `merge --pilot`

Rules:
- Sub-agents: model "sonnet", effort "medium" on every Agent call (operator 2026-10-30), fresh context, only what their brief allows. Run independent agents in parallel.
- Only `bv10.py relay` output passes upward. Your report contains only ids, counts, hashes, reason codes and step names.
- STOP and report, with no workaround, when any of these happens:
  - the tool refuses
  - a tripwire fires
  - a canary stop (marker at fault ≥ 2, per the rule above)
  - reconcile mismatches
  - a write outside the pilot dir would be needed
  - pilot recheck drops exceed item 6d's limit
- Never open holdout files or index/gpu-sealed*. Never edit gen10.py or bv10.py.
- Append counts to the agent log (new "run 6 (Sonnet medium)" section). Do not commit.

Final report in Traditional Chinese, same structure as run 4:
- steps with counts, including agreement
- canary pass / void, and the void attribution (writer vs marker)
- pilot slots written / passed / dropped by reason, with recheck drops vs the limit
- the merge --pilot result
- proposal-volume per scope
- withheld count
- any stop with its reason
- whether it stopped for time
- agent calls used
- the full-run needs by the item 21 formulas
