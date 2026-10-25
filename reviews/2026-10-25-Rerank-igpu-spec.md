# Rerank iGPU amendment: spec fault-finder (Sonnet 5.5, high), 2026-10-25, verbatim

Amendment draft reviewed: scratchpad rerank-igpu-amendment.md (as later committed into docs/MILESTONES.md after triage).

Fault list for the Rerank iGPU amendment (all file:line refs are in /data/Dexmart/rag; amendment lines are those of rerank-igpu-amendment.md). I opened neither a holdout file nor the sealed directory, and ran no model or scoring. `openvino` 2026.4.1 imports in `.venv`. The machine has MemTotal 7.0 GB, 12 cores, and an i5-12450H.

## Blocking

**F1. The converter's correctness checks (amendment B, line 6) can pass a wrong model, and nothing bounds the f16 error.**
- Text: "checks every buffer is finite and every `position_ids` buffer equals `arange` … a fixed relevant pair … scores above a fixed irrelevant pair".
- What is wrong:
  - The bug being fixed is uninitialised non-persistent buffers. Uninitialised memory is usually finite, and `inv_freq` or cos/sin caches are not `position_ids`, so "finite" does not catch them.
  - One pair-order check passes a broken model about half the time.
  - Amendment F quotes "up to about 0.02 logit" from 20 pairs on one model. It is a claim, not a gate.
- Fix:
  - At conversion, score at least 50 fixed pairs with the rebuilt torch fp32 model on CPU and with the compiled GPU IR.
  - Require max |Δ| ≤ a constant (for example 0.1 logit), Spearman ≥ 0.99, and no non-finite value.
  - Record the numbers in `meta.json` as `conversion_check`.
  - Recompute analytic buffers (rotary `inv_freq`, `position_ids`, token-type buffers) from the config and compare them exactly.
  - Make both fixed pairs' texts constants in `embed.py`, never read from the benchmarks.
  - A failed check means the model is skipped, not tuned (see F10).

**F2. Non-finite or garbage f16 logits can be stored and silently reorder results.**
- Where: `embed.py:482-495` (`rr_score`) → `rr_append` (`embed.py:371`) → `retrieve.py:1517` (`Reranked`: `sorted(key=(-ce[i], i))`).
- What is wrong:
  - f16 on a 24-layer XLM-R can overflow to inf or NaN.
  - `round(float(nan), 6)` is written by `json.dumps` as `NaN`.
  - Sorting with NaN keys gives an unspecified order, so ranks change silently.
  - The amendment has no finite-score rule.
- Fix: refuse (SystemExit) in `rr_score` on any non-finite logit, and do not append that batch. Add a test. Add "all stored scores finite" to the `rr_summary` check.

**F3. The "stored equals live up to the last digits" claim (amendment F, line 10) is untested, and GPU f16 makes it probably false.**
- Where: amendment F; `embed.py:498-510` (`run_rerank`); `retrieve.py:1501-1514` (`_rr_scorer`).
- What is wrong:
  - Stored scores are made in global length-sorted 16-pair batches that mix questions (`run_rerank` sorts `todo` across questions).
  - Item 0 (`measure_rerank`) batches per question, and a live call scores one question's misses only.
  - Padding length and batch composition therefore differ between the three paths. On f16 kernels that is a numeric difference, and the amendment says nothing about its size.
  - `_rr_scorer` also mixes stored and live scores inside one question's ranking.
  - Gate D thresholds (`t_ce`) are fitted on stored scores and applied live. Gate item 8's parity test has no tolerance.
- Fix:
  - Add to item 0 a parity measurement on the 50-question sample. Score the same pairs (a) alone per question as live does, (b) in the global-batch way of `run_rerank`, and (c) twice for run-to-run noise.
  - Record max |Δ| and the count of rank flips among the top N in `meta.json`.
  - State that F means "within the recorded bound", not "last digits".
  - Make the Gate live/offline parity test tolerance-aware using that bound.

## Should-fix

**F4. The timing is not warm for GPU dynamic shapes, and the order of N biases it.**
- Where: amendment A ("one warm-up batch … padding to the longest pair of the batch"); `embed.py:520-545`.
- What is wrong:
  - With dynamic sequence length the GPU plugin may JIT or recompile per new shape. One warm-up batch of one question warms one shape.
  - N = 10 is timed first and pays the compiles, so N = 20 and N = 50 get cheaper.
  - Live `retrieve()` in a fresh process pays them too, and item 0 never records that cost.
  - The kernel cache (`CACHE_DIR` / the NEO cache) changes first-run time and the memory peak, and the amendment does not state it.
- Fix:
  - Before timing, do an untimed pass over the sample at N = 50 (or fix shape buckets and say so).
  - Time N = 10, 20, 50 in a fixed order after that.
  - Record `cold_first_query_s` and the number of distinct shapes.
  - State the cache setting (`CACHE_DIR`, `PERFORMANCE_HINT`, `NUM_STREAMS`) as constants. Put the constants that change scores into `rr_settings`.

**F5. The GPU contention rule (amendment E, line 9) is a promise, not a check.**
- What is wrong:
  - The iGPU also drives the desktop.
  - The iGPU and the CPU share one package power budget and the same RAM.
  - The `getloadavg()` ≤ 1.0 check only sees CPU run-queue length. Granite encoding on the CPU in the same process, other users, and the compositor all change GPU clocks.
- Fix:
  - At the start and end of item 0, record whether any other process holds `/dev/dri/renderD128` (`fuser`), plus GPU frequency and busy from sysfs or fdinfo.
  - Void the run if any other process holds it.
  - Record the full device name (`FULL_DEVICE_NAME`).
  - Record the GPU driver / compute-runtime version.
  - Refuse unless the device is the expected "Intel UHD" iGPU. This stops `GPU` silently meaning a different device on another machine.

**F6. The memory measure (amendment D, line 8) is vulnerable to noise and double counting.**
- Where: amendment D; `check_memory_gb` (`embed.py:513`) adds the process's own RSS to the available memory.
- What is wrong:
  - System-wide `MemAvailable` moves with other processes: this Claude session, browsers, page cache. On a 7 GB box ±0.3 GB is plausible.
  - A thread in the measured process is starved while native code holds the GIL.
  - The trial's 3.32 GB drop is already close to the 4.0 GB limit.
  - RSS includes mmap'd model files that are also in page cache, so the gate's `available + rss` double counts them. The gate also compares a drop-based figure with that sum.
- Fix:
  - Prefer cgroup v2 `memory.peak` of a `systemd-run --scope` for the measuring process (GEM shmem is charged to the cgroup).
  - Otherwise use an out-of-process sampler, a 5 s pre-baseline that aborts if the range exceeds 100 MB, and the maximum of 2 runs.
  - Record both numbers and which one set `need_gb`.
  - Say in the spec how `check_memory_gb` treats the drop-based `need_gb`.

**F7. The IR is not tied to anything checked at load.**
- Where: amendment A and C (lines 5 and 7).
- What is wrong:
  - It says the sha256 goes into `meta.json`, but not who re-hashes `model.xml` and `model.bin` at load. If the settings hash reads the recorded sha, replacing the files goes undetected.
  - Reconversion changes the sha (torch or openvino versions). That invalidates stores and also the item-0 `live` numbers, and `rr_eligibility` (`retrieve.py:1548`) does not check the IR sha.
  - Nothing forbids reconverting repeatedly until the scores look better on dev.
  - The converter writes into the same directory that item 0 reads.
- Fix:
  - `ov/` is write-once (refuse to overwrite).
  - Hash the IR at compile time (cache by size and mtime if the cost matters) and refuse on a mismatch.
  - Store `ir_sha` inside `live`, and have `rr_eligibility` mark a model `not measured` if it differs.
  - Convert before item 0, and say so.
  - Reconversion after item 0 needs the operator.

**F8. The settings hash is too narrow for f16 GPU scores.**
- Where: amendment C; `embed.py:327` (`rr_settings`).
- What is wrong:
  - `RR_BATCH`, the padding rule, the OpenVINO config keys, and the device name / driver are not in the hash.
  - On f16 kernels the batch and padding rule matter.
  - A driver update can change scores with no signal.
- Fix:
  - Put `RR_BATCH`, the padding rule and the OV config into `rr_settings`.
  - Record the driver and device name in `meta.json`, and compare them on open: refuse live scoring, or warn and write the mismatch into `Rerank.json`.

**F9. The live-path refusal is over-broad, and `reranker()` is not specified.**
- Where: amendment A ("no CPU fallback … no GPU device: refuse"); `embed.py:450-469` (`reranker`: torch, `set_num_threads(RR_THREADS)`, `dtype=float32`); `retrieve.py:1495` (`_rr_model`) and `1501` (`_rr_scorer`).
- What is wrong:
  - The amendment says "the live `retrieve()` loads only the IR" but does not name the function that changes.
  - `_rr_scorer` calls the model only on a store miss. A refusal for "no GPU" must not fire when every pair is stored (offline Gate parity, Benchmark-4 replays, tests on a machine without OpenVINO).
  - `rr_encode` returns `pt` tensors, and `rr_score` uses `torch.inference_mode`; both must become numpy and OV calls. The amendment does not say so.
  - `torch.set_num_threads` currently also sets granite's thread count in the live process. Removing it is a side effect.
- Fix:
  - Say `reranker()` returns (tokenizer, compiled IR), and name the OV config constants.
  - Refuse for a missing GPU only at model load, not at `_rr_scorer` creation.
  - State the `rr_encode` output change, and what `torch.set_num_threads` does after the change.
  - Say that `check_code` and the shim run only at conversion, because the live path no longer runs the custom code.

**F10. It conflicts with Rerank item 1's rule "skipped … in one retry; no debugging beyond that (deadline)", and with the deferral paragraph.**
- What is wrong:
  - `gte-rr` failed to load (IndexError). By item 1 it is skipped.
  - Amendment B revives it with a rebuilt loader, which is exactly the debugging that item 1 forbids.
  - The precedence clause "where this paragraph and the deferral paragraph differ, this one applies" is positional and fragile.
  - The deferral paragraph says "the code … is not changed" and `--bench4` needs a change for a missing `Rerank.json`.
  - The 2026-10-25 Result paragraph ("not run on this machine") is a record and will read as false.
- Fix:
  - Mark the deferral paragraph "superseded 2026-10-25 by the iGPU paragraph" explicitly.
  - Append a new Result entry; do not rewrite the old one.
  - Say that item 1's one-retry rule is lifted for the converter once, and cap it: one conversion attempt per model, and a failed check means skipped.

**F11. Missing consequences for later steps.**
- What is wrong:
  - Gate D and Benchmark-4 need `holdout_v3` pair scores from the model. That is a GPU `--rerank-score --sets holdout_v3` run after v3 exists. The amendment's "Consequences" omit it, and the code only reports `not run: missing v3 rerank scores` (`retrieve.py:2367`).
  - `gate_collect` swallows `NotScored` for D (`retrieve.py:2094-2101`), so D may show as run when v3 is not scored.
  - Tier 2 and 3 GPU jobs run in the background while Benchmark-4 and Gate CPU jobs run (granite embedding of v3 questions). That is about 3 GB plus the encoder on a 7 GB machine, with the memory gate checked only at load.
- Fix:
  - Add to the order of work: v3 pair scoring for the selected and D models, after Gate_fit is committed.
  - Say that tier 2 and 3 do not run alongside other model jobs, or that the memory gate is re-checked.
  - State that D reports "not scored on v3" when it is missing.

**F12. No tests are listed.**
- What is wrong:
  - Existing tests assume torch and the old settings: `test_rag.py:2215` (the memory gate, refusal before torch import), `2235` (`rr_encode` / `rr_score` with a fake torch model), `2258` (store refusal), `2310`. They will break.
  - The amendment adds none of its own.
- Fix: extend item 7 with the following.
  - Old-settings store refused.
  - IR sha mismatch refused.
  - Non-finite score refused.
  - GPU absent: refuse only on a miss.
  - `need_gb` is the larger of the two measures.
  - No `threads` / `dtype` keys in meta.
  - The conversion check refuses a corrupted buffer (a negative case).
  - Parity bound (skipped without a GPU).
  - Rewrite the old tests for the OV backend.

## Minor

**F13. `meta.json` cleanup (amendment C) names only `bge-rr-m3`.** `gte-rr/meta.json` has only `code_sha256`, so it is compatible. State that, and that `code/` stays. Also say whether `rr_meta` is allowed to stamp a new `settings` into the moved `_cpu-stopped` directory (it must not).

**F14. The item-0 freeze is not repeatable.**
- Where: `embed.py` `measure_rerank` (the "frozen" check).
- What is wrong: spec item 0 says "void and repeated", but the code refuses once `live` exists. A GPU contention found after the fact cannot be repeated.
- Fix: write who may void a recorded `live` (the operator, with the reason saved).

**F15. The `jina-rr` skip and "the goal of at least 3" (amendment H).**
- What is wrong: no "goal of at least 3 models" is in MILESTONES.md; the only source is Planned order 5 ("several candidates side by side"). Cite that. Also say that `bge-rr-m3` is expected to be ineligible at every N: the trial's 0.71 s/pair gives N = 10 → 7.1 s > 5.0. So the "2 models compared" will mostly be gte-rr live plus bge quality-only.
- Fix: say so, and let item 0 stop at the first N that is already over 5.0 s (the time is monotone in N). That saves the ~50-minute N = 20/50 passes for `bge-rr-m3`.

**F16. Stale notes and mixed provenance.**
- `retrieve.py:1704` and the `quality_verdict` note ("for a GPU server (stage 15)") need wording: the quality verdict is now f16-iGPU, not a GPU-server fp32 verdict.
- Store provenance: the item-0 sample scores (per-question batches) and the tier scores (global batches) share one store, and the first writer wins in `measure_rerank`'s `rr_append` check.
- Fix: put "scored under f16 on the iGPU" into the operator list, with the loss versus fp32 measured at conversion (F1).

**F17. A retrieval process can have concurrent callers.** A compiled OV model's infer request is not thread-safe. Say "one request, guarded by a lock" or "single-threaded use only".
