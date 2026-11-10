# Flow-1 step 1 — fix round after the two reviews (Claude developer agent)

Same developer and rules as `flow1_step1.md`. Reviews: `reviews/2026-11-10-Flow1-step1.md` (stage review: 有條件通過, 2 🟡) and `reviews/2026-11-10-Flow1-step1-code.md` (code review: 5 🟡, 2 🟢, host notes). Fix every item below, each with a test that fails without the fix; shell defects are tested by running the real script lines with PATH stubs.

1. A half-written last JSONL line (the job killed mid-write) must not break a resume, the summary or the composer: on open, a file that does not end in a newline is cut back to the last complete line and that is logged; the next row never joins a broken line.
2. One failing question in the Complete-1 measurement must not end the session: each of the six is tried on its own, a failure writes an error record that a resume redoes, and the matrix then runs.
3. The wait for vLLM is bounded by the absolute end time, not only by a retry count; and after "ready" the job checks that the vLLM process it started is alive (a foreign service on the port must not pass for it).
4. "The LLM is dead" (the rule that cuts the run; it is not in the spec, so it must be narrow): a step counts toward it only when no LLM request in the step succeeded because the endpoint was unreachable; before cutting, the job probes `/v1/models` once, and cuts only if that fails too; the reason is written to the summary. A step in which the engine produced a reply is a row with its reply, with the failed sub-requests recorded in their own field — it is never discarded and never counts toward the cut. (Both reviews raise this.)
5. The tables state their denominators: hazard as answered / run / n, the dev150 table with a not-run column for every candidate, so a cut or capped candidate cannot read as "0 lost".
6. B0's and C's choices as computed on the host are stored with the session (summary or rows) and the composer uses those; it refuses, with a clear message, to recompute them from a local engine or index whose hashes differ from the session's provenance.
7. B's unparseable controller replies are counted in the tables next to B's results.
8. Complete-1 provenance: chunk ids in the reranker pool are taken from the hits themselves, not looked up by text (three groups of chunks have identical text).
9. Time on the host must not depend on tzdata: use a fixed offset (`TZ=UTC-8`) wherever Taiwan time is computed in the job; say whether the launcher and watcher (local machine) need the same.

Not changed (PM decisions, 2026-11-10): the twin fact runs cover all 28 questions for which `ask_live` infers a product (the spec's 19 was an undercount); the hand-off wording used when composing B offline stays as it is (one wording for all paths is step 2).

Candidate B's prompt, schema and request parameters must not change in this round. If any fix would touch them, stop and report.

Machine rule: 6 GB of RAM; do not load the real engine; use the fake-engine dry run. The PM will rerun the real-engine dry run. No AWS / ssh / sudo / systemctl / network command, no sealed files, no commit; do not edit engine files, demo/, deploy/, gpu_prod1.*, prod1_*.sh, eval/complete1/, eval/flow1/step0/.

Report: one line per item (how fixed, which test), test numbers, the result of reverting each fix (which test goes red), the sha256 of `controller_b.txt` (must still be `6d3499ba…`), and the launch sequence if it changed.
