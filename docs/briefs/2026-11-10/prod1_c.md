# Prod-1 step (c) — review fixes for step (b), then item 9's code: install, load test, GPU job (Claude developer agent)

Same developer, same rules as `docs/briefs/2026-11-10/prod1_a.md` (hard rules, forbidden files, no commit, final-report format). The requirement is `docs/MILESTONES.md` section `## Prod-1`, item 9 with its 「Fable 11-10」 lines, and the Result notes for steps (a) and (b).

Machine rule: this machine has 6 GB of RAM. Only one process may load the engine at a time. Run the deploy suite once at the end, in the foreground, and nothing else that loads a model beside it. Use `DEXRAG_TEST_TMP=/data/tmp/dx`.

## Part 0 — fixes from the step (b) reviews
Read `reviews/2026-11-10-Prod1-b.md` (1 🟡) and `reviews/2026-11-10-Prod1-b-code.md` (2 🟡, 3 🟢). Fix all six, each with a test that fails without the fix:
1. The release build for `t48` requires exactly the three model roles — answer, embedding, reranker — and refuses a list that lacks one.
2. Uncommitted engine code must not reach a running service through a copy that has no `.git`. Pin the sha256 of every code file the engine loads (the `T48_CODE` set and what your module-coverage test found) in the manifest and check them at start; and make `install.sh` refuse to install from a dirty tree for those paths.
3. The cached vector file the engine uses on CUDA (`index_mvp3/demo_m3_chunks.pt`) is part of the release: when it exists at build time it is pinned; the host procedure builds the release after the engine has written it (say how in the job script), and a start with a different file is refused.
4. Midnight day close: the date comparison and the close happen under the store lock.
5. The page: on a 403 it fetches a fresh `/api/session` once and retries once; a second failure goes to the login page.
6. Model pins are checked against what the engine really loads: resolve repository id and revision in the Hugging Face cache the service uses, compare with the configured path, and pin `HF_HOME` / `HF_HUB_CACHE` in the engine environment.

## Part 1 — item 9's code
- `deploy/install/install.sh` `t48` path and its units, as item 9 and its 「Fable 11-10」 list state. The `search` install path stays as it is.
- `deploy/load.py` `t48` mode for 9d (1, 2, 4, 8 concurrent general users; a 30-minute soak at 2; a 10-minute mixed run with 1 think user and 2 general users), against an installed service, with the reported and required values of 9d.
- The GPU job for the one session of item 9, a–e, in the order and time budget the spec gives, and a local fetch-only watcher. Same session rules as every GPU job from now on (operator 2026-11-10): the host is stopped by a schedule at 22:00 Taiwan time; the job takes an absolute deadline (default 21:15 Taiwan) besides its own time cap; it runs detached on the host, writes results incrementally, and shuts the host down itself on success, error or deadline; the launcher refuses to start when the remaining time before 21:30 is shorter than the plan. The watcher only fetches and reconnects; nothing is lost if it dies. The request log stays on the host (it holds the 206 sealed questions): the job returns per-id reply files, counts, the chain-verify result and the redaction-test result only.
- The regression inputs: dev150 is `eval/mvp3_dev.jsonl`; the 206 are sealed — the job reads the question file on the host from the path given as an argument and never prints question text to a log that is fetched. Do not open any sealed file yourself; write the code against the same row format as dev150 and say what you assumed.
- Baseline files for the verdict reuse are under `gpu_job/fact4_b/` (`recheck_runs.py`, `summary.json`, `report_fix1.md`): the job's output must be directly comparable by question id and reply text.

## Limits
- You do not run any AWS, ssh, sudo, systemctl or network command. Shell lines in scripts use literal command names (a guard hook rejects command names taken from variables). Everything that needs root or the host is listed in the report as the PM's launch sequence.
- Test on CPU what can be tested: `load.py` against the fake-engine shell, the job's phase order, deadline and resume logic with a stub, `install.sh` by `bash -n` and a dry-run mode that prints what it would do.
- Do not touch `eval/` (another developer works in `eval/flow1/`).

## Report
As in the step (a) brief, plus one line per review finding, the full-suite numbers, and the exact launch sequence for the PM with a time estimate per phase.
