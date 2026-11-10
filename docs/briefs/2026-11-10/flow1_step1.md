# Flow-1 step 1 — measurement harness, the two controllers, and the GPU job (Claude developer agent)

You are the developer for step 1 of stage Flow-1 in /data/Dexmart/rag (branch master). You write eval-only code and one GPU job. You do not judge replies and you do not choose the winning candidate.

## Read first
1. `CLAUDE.md`, then `docs/MILESTONES.md` section `## Flow-1` — all of it; step 1 items 1–6 and the choice rule are your requirement. Lines marked 「Fable 11-10」 are binding. Then `reviews/2026-11-10-fable-Flow1.md`.
2. The engine you drive, read-only: `demo/server.py` (`DemoEngine`, `ask`, `_ask_fact`), `reason.py` (`route`, `ask_live`, `selection`, `reasoning`, `endpoint_llm`, `BUSINESS`, `SELECT_WORD`, `selection_params`, `sizing_inputs`, the no-product inference), `graph1.py` (`link`), `mvp4.py` (reply shape).
3. How earlier GPU jobs were built and stopped themselves: `gpu_fact2.sh`, `fact2_gpu.py`, `gpu_fact4.sh`, `fact4_watch.sh`, `gpu_reason1.sh`, `reason1_gpu_up.sh`, `reason1_gpu_fetch.sh`, `gpu_pack.sh`, `docs/GPU-RUNBOOK.md`; `eval/complete1/diag.md` and `eval/complete1/trace.py` for item 5.

## Deliverables (all under `eval/flow1/`, plus one job script and one watcher beside the existing `gpu_*.sh` files)
1. The matrix runner: for each question of the five sets it records the steps item 2 lists, each as its own JSONL row with question id, step name, full reply JSON, wall time and the number of LLM calls made in that step (count calls by wrapping `reason.endpoint_llm` and `engine.call_llm` from outside). It forces paths by wrapping `reason.route` from outside; it never edits `reason.py`, `mvp4.py`, `demo/server.py` or any prompt file. It follows the order and the cut rule of item 6, writes rows as it goes (flush after every row), and can resume: a step whose row exists is skipped.
2. Candidate B0, the rule controller, as a pure function of (question, fact reply) built only from the rules the spec names. Unit tests on synthetic inputs.
3. Candidate B, the LLM controller: one prompt, one JSON schema with the closed list of item 1, temperature 0, thinking off, plus a short reason string. One version only. Write it from the spec's design direction and the closed list. Do not tune it on the dev sets: you may read the question files to learn their format, but do not read verdict files or the stored g2i replies while writing the prompt, and put no dev-set question into the prompt as an example. If you include examples, invent them.
4. The offline composer: from the matrix rows it builds each candidate's final reply per question (A, B, B0, C, reference), the per-candidate tables of item 4 that need no judge (questions sent past the fact route, latency and LLM-call sums by path, the controller confusion table against set labels, the ABSTAIN-hazard counts), and the list of distinct replies that need judging with the Eval-2 identical-text reuse. Unit tests with a small synthetic matrix.
5. Item 5: the Complete-1 measurement on the host for the six phrasings in `eval/complete1/queries.json` — reranker order of the top 50, the final context, and the raw model output before the claim check. Write its output under the job's result folder as `complete1/`; do not modify files in `eval/complete1/`.
6. The GPU job script and the local watcher.

## GPU session rules (operator 2026-11-10 and standing rules)
- The host is stopped by a schedule at 22:00 Taiwan time every day. The job takes an absolute deadline argument (default 21:15 Taiwan) besides the 3 h 15 min job-time cap; whichever comes first ends the run. The launcher refuses to start when fewer than 3 h 30 min remain before 21:30 unless a shorter plan is given explicitly.
- The job runs detached on the host (it must survive the tunnel or the local machine going away), writes results incrementally to the host disk, and at the end — success, error or deadline — packs the results and shuts the host down itself.
- The local watcher only fetches: it copies new result files while the job runs, tolerates a dropped tunnel by reconnecting, and after the host stops it reports the instance state. Nothing is lost if the watcher dies; a later fetch after a fresh boot must work from the files on the host disk.
- Commands that boot the host, open the tunnel or run anything on it are run by the PM, not by you. Do not run any AWS, ssh or network command. Shell lines must use literal command names (a guard hook rejects command names taken from variables).
- The host already has the DEMO pack of commit 2997be4 installed. The run uses current master; say in your report exactly what must be uploaded and how the job records the commit.

## Hard rules
- CPU only for everything you run. No GPU, AWS, ssh or network. Nothing under `/data/*-sealed`.
- Do not edit: any engine file (`mvp4.py`, `reason.py`, `mvp3_gpu.py`, `llm1_host.py`, `retrieve.py`, `embed.py`, `gpu.py`, `mvp_index.py`, `graph1.py`, prompts), `demo/`, `deploy/` (another developer is working there now), `eval/complete1/`, `eval/flow1/step0/`.
- Do not commit. Stage nothing.
- Everything that can be tested on CPU is tested on CPU with the replay LLM or a stub: a dry run of the whole matrix order on a 10-question sample with a stub LLM, proving resume, the cut rule and the row format.
- Shortest code that meets the spec. No framework, no new dependency.

## Final report (under 500 words)
- Files written, one line each.
- Tests: commands, pass / fail counts, the dry-run result.
- The exact launch sequence for the PM: what to pack and upload, the launch command on the host, the watcher command, how to confirm the host stopped, how to fetch after the fact.
- Time estimate per phase from your dry run and the spec's stored timings; what gets cut first.
- Anything in the spec you could not do without touching a forbidden file, and every choice you made that the spec left open.
- The full text of candidate B's prompt and schema.
