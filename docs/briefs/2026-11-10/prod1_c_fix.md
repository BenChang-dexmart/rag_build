# Prod-1 step (c) — fix round after the two reviews (Claude developer agent)

Same developer and rules as `prod1_c.md`. Reviews: `reviews/2026-11-10-Prod1-c.md` (stage review: 不通過, 1 🔴, 1 🟡) and `reviews/2026-11-10-Prod1-c-code.md` (code review: 1 🔴 — the same one — 5 🟡, 3 🟢). Fix every finding below, each with a test that fails without the fix. Where a shell behaviour is the bug, the test runs the real shell line against a temporary directory, not a re-implementation of it.

1. 🔴 `.source_commit` is truncated when the pack has no `.git` (`install.sh:121`). Write it only from a real checkout; keep the pack's file otherwise; refuse the install when the file is missing or empty. Test: an install-step run from a copy without `.git` leaves a non-empty `.source_commit` equal to the pack's, and a release built from it starts.
   Then look for the same class of mistake everywhere in the new scripts: a redirect, `|| true`, or `2>/dev/null` that can turn a failed command into an empty file or a silent success (`install.sh`, `gpu_prod1.sh`, `prod1_launch.sh`, `prod1_watch.sh`). List what you checked.
2. 🟡 Results after DONE must reach the watcher: no scheduled shutdown that blocks logins while files are still to be fetched. After DONE the job waits long enough for at least two watcher rounds, then shuts down at once.
3. 🟡 Resume across a reboot: the service units are started and readiness is waited for on every run when the install is already complete, and the preflight checks that guard the shared host (DEMO state, GPU free) run on every run.
4. 🟡 No path that leaves the host running: the shutdown trap is set before any argument, path or lock check in `gpu_prod1.sh`; the launcher verifies the sealed file exists on the host and uploads and unpacks successfully before it stops the DEMO service, and a launcher failure after the DEMO was stopped restores it or shuts the host down — say which, and why.
5. 🟡 Time limits: a hung child is killed as a process group; the redaction and wait loops are bounded by the time left; the shell time cap is the smaller of the job cap and the time to the absolute deadline, so nothing can run past 21:30 Taiwan time whatever the start time. State in the report the latest start time for the full plan and what is cut for a later start.
6. 🟡 A DONE marker left locally from an earlier session must not end a new watcher run.
7. 🟡 (stage review) The host redaction check of 9e must be item 5's test, not a weaker one: after the redaction, the redacted record's own entries in every service store carry none of its schema-2 text fields, and the question's text is absent from every store. Reply text that legitimately remains in other records is not a failure; say how you tell the two apart.
8. 🟢 `load.py`: a simulated user that dies is counted and makes the run fail its required check.
9. 🟢 The drill release is always switched back (try / finally), and load and soak refuse to run when `current` is not the session's release.
10. 🟢 The watcher lock survives a kill or a reboot without blocking the next start.
11. PM decision on the encode cache: every file under `index_mvp3/`, including `demo_m3_chunks.pt`, is hashed fully at every start, as item 8 says. The size-plus-edges check is for model weight files only.

Also add to the job's preflight, as checks that stop the session early and cheaply (before the install) with a clear message, the host facts the code review lists under 「需上機確認」 that can be tested in seconds: free disk for the model copies, `nft` present, the NVIDIA device nodes the unit allows exist, `.pth` or editable installs in the venv pointing under `/home`, `pam_nologin` irrelevant after fix 2. Those that cannot be checked in seconds stay as reported results of the phases.

Machine rule unchanged: 6 GB of RAM, one engine-loading run at a time; run the deploy suite once at the end in the foreground (`DEXRAG_TEST_TMP=/data/tmp/dx`). `install.sh --dry-run` is rejected by this machine's guard hook when run directly; test it through the suite as before.

Report: one line per item (how fixed, which test), full-suite numbers, the updated launch sequence and latest start time.
