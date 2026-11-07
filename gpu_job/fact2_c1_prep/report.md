# C1 fix round — 2026-11-07, post-demo

Implemented for today's ~17:00 Taiwan GPU session; no commit. Deadline in the runbook: **2026-11-07T21:30+08:00**, before the host's 22:00 auto-stop. No sealed inputs, network, GPU host, AWS or hardware commands were used in this fix round. `demo/`, `reason.py`, `graph*.py` and all index data are unchanged.

## Diff summary

- `gpu_fact2.sh`: runs **7 sequential stages**, in the approved order: **dev150 twin0 → HW1 206 twin0 → F2 batch twin0 → F2 live twin0 → dev150 twin1 → HW1 206 twin1 → F2 batch twin1**. Each mode has its own directory. **twin0/F2 is the official first score; twin1/F2 is comparison.** Any prior C1 output directory refuses a restart, including partial runs. Every completed stage writes answers, then a `COMPLETE` marker and updated counts summary before the next stage starts. Live and batch requests stay in general/fact mode, with `DEXRAG_REASON` unset.
- `fact2_gpu.py`: adds host isolation/port preflight; defaults live port to 8801; reports both modes and completed/incomplete/not-started stages; updates `summary.json` atomically after each stage. Top-10 comparisons remain raw pre-expansion retrieval: each mode's dev versus public HW1 dev baseline, plus twin0 live F2 versus twin0 batch F2. Removes the unused download command; the runner uses the existing model cache offline.
- `mvp4.py`: documents the PM's ABSENT and notice-language decisions. Existing `answer()` already chooses `lang(question)` and `notes()` uses `NOTE[lg]`, so no rendering behavior change was necessary: **zh question → zh notice; en question → en notice; values stay exactly as printed**. Tests exercise the actual answer/render/notice chain in both languages. **ABSENT on either side adds no twin chunk**, including an older absent side with an available newer chunk; explicit tests and code comment added.
- `test_fact2_gpu.py`: adds notice-language, both ABSENT sides, preflight, incremental summary, seven-stage execution, active/unavailable-service refusal, late-stage failure, and real shell deadline/process cleanup regressions. All data/models/services are synthetic or mocked.
- `gpu_job/fact2_c1_prep/RUNBOOK.md`: exact literal `bash`, `ssh`, `scp`, `nohup`, progress and split-fetch commands. No variables holding command names. `gpu_pack.sh`, `mvp3_gpu.py` and `llm1_host.py` retain their existing preparation changes; they were inspected, not edited in this fix round.

## Model settings and comparison limit

All six batch generations and the live vLLM use **qwen3.6-27b-int4, tier 40, max_model_len 24576**, matching the running DEMO configuration. `gpu_demo.sh` sets `--max-model-len 24576`; its omitted-tier fallback is 48, but **MILESTONES HW-1 Result explicitly records that the live DEMO runs at tier 40**, and `demo/install.sh` passes the service's tier argument.

**HW-1's sealed 206 baseline used tier 48 / max_model_len 32768. C1 uses 40 / 24576.** The 206 comparison therefore includes this settings difference; it is not a settings-matched ablation against HW-1. No prompt truncation, setting fallback or automatic retry is added: an overlong prompt/runtime error stops a batch stage and preserves earlier completed stages. Live request failures are recorded individually as described in fix 2 below. Correctness/error counts require the host run and independent judges (未經人工核對); status counts alone are not accuracy scores.

## Host safety checks (decision 5)

Confirmed from `demo/install.sh`: installed DEMO directory **/home/ubuntu/rag**, systemd unit **dexmart-demo**, DEMO port **8800**.

- Before creating C1 outputs or loading any model, the runner queries **`systemctl is-active dexmart-demo`**. Active, transitional or unavailable states refuse the run and print **`sudo systemctl stop dexmart-demo`**. Only inactive/failed is accepted. The runner never stops, installs, enables, reloads or modifies the service itself.
- Preflight rejects a job in the DEMO directory, below it, or above it; rejects symlinks anywhere in the unpacked job; and checks distinct, free, unprivileged ports other than 8800. Use a fresh **/home/ubuntu/fact2-c1**. This keeps code, indexes, retrieval caches, requests and outputs inside the C1 job; no DEMO-directory output or shared index link is used.
- Inspected `gpu_boot.sh`: it can install uv, create/reuse `.venv-gpu` with Python 3.12, and install `requirements-gpu.txt` (PyTorch cu126/PyPI). The previous C1 runner also created `.venv-llm` and installed `requirements-llm.txt`. **All such setup calls were removed.** Like `gpu_mvp4_sealed.sh` and `gpu_reason1.sh`, runtime dependencies are the existing GPU/LLM environments; C1 now invokes them by fixed absolute paths **/home/ubuntu/rag/.venv-gpu/bin/python**, **/home/ubuntu/rag/.venv-llm/bin/python**, and **/home/ubuntu/rag/.venv-llm/bin/vllm**. Missing executables refuse the run. No venv is created, deleted, rebuilt or installed into. `PYTHONDONTWRITEBYTECODE=1` prevents imported-package bytecode writes. Model cache access is offline; missing cached weights stop the run and require separate provisioning.
- Live F2 uses the **job's `demo/server.py` DemoEngine/create_server**, via `fact2_gpu.py serve`, with explicit `mode=general`; it runs on **127.0.0.1:8801**, with C1 vLLM on **8001**. Both processes are stopped and waited for before twin1. Exit/TERM/INT cleanup and the outer timeout cover startup, HTTP and model workers; no broad `pkill` is used.
- A real process-group timeout against CPU stubs stops a hung live stage, preserves the official F2 batch and partial live file, and terminates both server stubs. Active-service tests refuse before creating any output directory. No real systemd command, service process, HTTP request or GPU was invoked by the tests.

## Tests and CPU dry-run

- `DEXRAG_MVP=3 python3 -m unittest -v test_fact2_gpu test_mvp4 eval.fact2.test_count_errors eval.fact3.test_fact3`: **73 tests, OK**, including the seven-stage shell simulation and deadline shutdown. Full result: `tests.log`.
- `DEXRAG_MVP=3 python3 mvp4.py demo`: **mvp4 demo ok**.
- `python3 -m py_compile fact2_gpu.py mvp4.py test_fact2_gpu.py`: **pass**.
- `bash -n gpu_fact2.sh gpu_pack.sh`: **pass**.
- Runbook command syntax: **4 bash blocks pass `bash -n`**; no runbook command was executed.
- `bash gpu_pack.sh fact2 --list`: **174 files; sealed inputs not opened** (`pack_listing.txt`). Includes both sealed destination names and the required lookup/spec/source files; no reasoning question/Graph data.
- Synthetic pack test: **HW1=206, F2=200**, self-contained dereferenced archive, mode 600, refuses overwrite and repository destination: **pass**. No real sealed archive was built.
- Shell dry-run: **6 batch generations, 1 live stage**, TWIN sequence **0/0/0/0/1/1/1**, tier **40** and max length **24576** on every generation. **7 incremental completion snapshots**. A synthetic failure at twin1/HW1 retains the previous **5 completed stages**; a deadline during live retains **3 completed stages** and the partial live file. Repeat run refuses. All model/systemctl/HTTP executables are CPU stubs or mocks.
- `git diff --check`: **pass**.

Prior public-dev context measurement is retained in `twin_count.json` / `twin_off_count.json`: twin1 adds **36 chunks on 24 / 150 questions** (136 routed requests); twin0 adds **0 / 0**, in both stored request sets. This is context coverage, not measured answer improvement. It was not rerun because twin selection behavior did not change in this fix round.

## Runbook and output paths

Runbook: **gpu_job/fact2_c1_prep/RUNBOOK.md**. It replaces the old /workspace and November 10 examples with the real Ubuntu job directory, existing local tunnel **2222**, identity **~/.ssh/isaac_gpu**, and today's **21:30** deadline.

Host outputs: `gpu_job/fact2_c1/twin0/{dev,hw1,f2,live}/` and `twin1/{dev,hw1,f2}/`, plus aggregate `fact2.log` and `summary.json`. Fetch HW1 outputs into **/data/hw1-sealed/fact2_c1/**, F2 batch/live into **/data/mvp8-sealed/fact2_c1/**, and dev outputs plus counts-only logs/summary into **rag-post/gpu_job/fact2_c1/**. Preserve completed and partial first-pass outputs. Real GPU results and live-vs-batch rates remain pending today's PM/operator-run session.

## C1 fix 2 — 2026-11-07

Only the two yellow findings in `reviews/2026-11-07-C1-fix.md` were addressed. Files changed in this round: `fact2_gpu.py`, `gpu_fact2.sh`, `test_fact2_gpu.py`, this report and `RUNBOOK.md`. No commit, sealed reads, network, hardware or GPU-host commands.

- Live questions now record HTTP errors, invalid statuses, timeouts and malformed responses as `status: "error"`, with only `error_class` (no exception text/body), and continue without retry. The first-pass exclusive output and global deadline remain in force. Summary status counts include errors for completed and partial stages; failed questions without retrieval are excluded from routed top-10 agreement.
- The shell isolates live startup/client execution with its own cleanup and error handling. A live-stage failure retains partial output, omits `COMPLETE`, updates the summary and proceeds through all three twin1 stages. A global deadline still stops the whole job. The final progress message no longer claims seven successful passes when live is incomplete.
- Both embedding lanes, rerank, prepare and `llm1_host` append stdout and stderr to `$part/stderr.log`. Live servers and live-stage stderr also stay in the live stage's log. Counts/fixed progress messages remain in `fact2.log`. The runbook explains private diagnostic handling; its existing directory fetch commands include these logs.
- Validation: `DEXRAG_MVP=3 python3 -m unittest -v test_fact2_gpu` — **29 tests passed**. New regressions cover six request failures followed by success (seven calls, six error rows, no retry or private text in stdout); incomplete/complete live summary error counts; live server startup and client failures followed by all twin1 completions and server cleanup; and both output streams from every embedding/rerank/generation stage retained in its private log, absent from `fact2.log`.
- `bash -n gpu_fact2.sh gpu_pack.sh`, `python3 -m py_compile fact2_gpu.py test_fact2_gpu.py`, runbook command-block syntax and `git diff --check` — **pass**. All execution tests use CPU stubs/mocks; no host session was run.
