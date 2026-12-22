# S5 `start` phase failure (GPU run 2, 2026-12-16): diagnosis

Read-only. Evidence: `gpu_job/run2/out/{s5,log,gpumem,job.log}`, code in `/data/tmp/dx/cand2`. Times are Taiwan time unless marked UTC.

## 1. Facts (from the evidence)

- `out/s5/job.log`: preflight 14:05:20-25, install 14:05:25-14:10:02 (4.6 min), then `s5 start: start` and `s5 start: failed (RuntimeError)`, both stamped 14:10:02. Every later phase: "not run: an earlier phase failed".
- The failure is immediate: the whole `start` phase lasts under 1 s. A readiness timeout (`wait_ready(1200)`, `TimeoutError`) is ruled out, since it would be a different class and take minutes.
- `failed()` (`gpu_prod1.py:338-342`) prints only the class name for non-`Refused` errors. The traceback goes to `<work>/private/driver.err` and the command output to `private/commands.log`. Neither is published, so the message is not in `out/`.
- `install.sh` step 10 (`deploy/install/install.sh:283-297`, `systemctl start` of the t48 units) is the LAST step of install. The vLLM unit therefore started only about 1-2 s before `start` began.
- `gpumem_20261216_1150.csv` (UTC): the pipeline's vLLM left the GPU at 06:05:13 (1141 MiB, = 14:05 Taiwan). A rise to 8.7 GB at 06:06:28-06:06:58 is install step 9 (the cache rebuild, `cache_rebuilt_sha256`; the "Loading weights 391/338" lines are the embedder and reranker). At 06:10:13 the GPU shows 5066 MiB, which is the new vLLM unit beginning its CUDA load 11 s after the units started. So the unit was alive and loading, not crash-looping.
- Port clash with the pipeline's vLLM, and GPU memory still held by it, are both ruled out. `vllm.log` ends with a clean shutdown at 06:05:08 UTC, and memory was freed 5 s later.

## 2. Where RuntimeError is raised

`S5.p_start` (`eval/run2/s5.py:120`) calls `super().p_start()`, which is `gpu_prod1.py:502-511`. There are only two ways to raise a plain `RuntimeError` in that path.

| Site | Reason | Verdict |
|---|---|---|
| `gpu_prod1.py:393` `raise RuntimeError("vLLM keeps restarting")` inside `wait_ready` (reached via line 511) | Needs `NRestarts` > 3. The unit started about 1-2 s earlier, so NRestarts is 0. | Ruled out by timing and GPU data. |
| `gpu_prod1.py:211` `raise RuntimeError("command failed (rc): sudo runuser")`, from `self.h.asd("-m","deploy.auth","add",...)` at line 507 (S5's own copy at `s5.py:123`) | The auth CLI exits non-zero. | Most likely. |

**Most likely cause (inferred, strong):** `deploy.auth add` fails with `AuthError("user exists")` (`deploy/auth.py:88-89`, uncaught, so exit 1).

Why:
1. The S5 work dir `$ROOT/s5` is new, so `private/creds.json` is absent. Line 503 therefore starts with `cr = {}` and tries to `add` all 11 users in `USERS` (`gpu_prod1.py:71`: `regress`, `redacttest`, `think0`, `load0-7`).
2. The user store lives in the state root `/var/lib/dexmart-rag`. `install.sh` creates directories but never resets users (grep: no reset).
3. The GPU host disk persists across jobs. The 12-15 `gpumem` file was still in `/home/ubuntu` on 12-16, and the install is a re-install ("stop services before re-install", commit a0c5b90).
4. The Prod-1 11-11 sessions already created those same names in that store. Prod-1's second session survived only because its `creds.json` persisted in the same work dir.

The first `add` (`regress`) fails in well under a second, which matches the 14:10:02 to 14:10:02 stamps.

This is not directly proven. `driver.err` and `commands.log` are the proof, and they stayed on the host. The host's `/var/lib/dexmart-rag/users*.json` was not seen either.

## 3. Missing evidence

- `private/driver.err` (traceback with the file:line)
- `private/commands.log` (the `$ sudo runuser ... deploy.auth add regress` line and its stderr, "user exists")
- `systemctl show -p NRestarts dexmart-rag-vllm.service`
- `journalctl -u dexmart-rag-vllm` / `dexmart-rag-web`
- the host's users file

## 4. Minimal logging change

1. `gpu_prod1.py:342` `failed()`: for a `RuntimeError` raised by our own code (not `OSError` or subprocess output), include the fixed-text message, as already done for `Refused`: `f"failed ({type(e).__name__}: {e})"`. The messages at lines 211 and 393 are fixed text with no secrets and no customer data. That alone would have shown `command failed (1): sudo runuser`, or "vLLM keeps restarting".
2. In `run()` (`gpu_prod1.py:211`), when a command fails, append the last 5 lines of its stderr/stdout (log file tail) to a published `<pub>/<phase>/error.txt`. For `deploy.auth` and `systemctl` these contain no secrets. Passwords go to stdin, not argv.
3. On any `start` failure, also publish `systemctl show -p NRestarts,ActiveState,Result dexmart-rag-vllm.service` and `journalctl -u dexmart-rag-vllm -n 60 --no-pager` (vLLM log lines only).

## 5. Fix (proposed; no code changed)

`gpu_prod1.py:503-511` (`p_start`; `s5.py:120-127` inherits it, and has the same pattern for `RD_USER`). Make user creation idempotent across the persisted store:

- Per user not in `cr`: read the store first (`self.h.asd("-c", "import json,deploy.config as c; ...")`, or a small `deploy.auth exists USER` subcommand), then `add` if absent, else `set-password USER --actor s5` with the new password on stdin (`deploy/auth.py:~238` already has `set-password`). The result: `creds.json` always holds the password that the store holds.
- Alternative with less code: give the session users a per-session suffix (for example the work-dir name) so names never collide with the Prod-1 or older sessions. This is probably the smaller change, but it touches every `USERS` reference.

Do not add a retry or "ignore on failure". The design point is one owner for the credentials: `creds.json` is the only record of the passwords, and the store may outlive it.

## 6. CPU test that would have caught it

In `deploy/tests/test_prod1_job.py` (or `eval/run2/test_s5.py`): build a temporary state root with `deploy.auth.Auth(cfg)`, pre-create `regress`, `redacttest`, `think0`, `load0-7` and `s5rd` via `add_user`, with a fresh work dir (no `creds.json`). Run `Session.p_start` with the `asd` stub routed to `deploy.auth.main` (or the real `-m deploy.auth` via subprocess) and `wait_ready` stubbed. Assert: no exception; `creds.json` has all names; each password logs in (`Auth.login`).
Today this raises `RuntimeError("command failed (1)")` at the first `add`.
Also add a unit test on `failed()` that the message appears for `RuntimeError`.

## 7. Status

- Which `RuntimeError` site: confirmed to be one of two; the `wait_ready` site is ruled out by timing and GPU memory data.
- Cause "user exists" at `gpu_prod1.py:507`: inferred, not confirmed (needs `driver.err` or `commands.log` from the host).
- All later S5 checks (access, handoff, isolation, log, rate_rollback, drills, load) stay UNTESTED until a new host run.
