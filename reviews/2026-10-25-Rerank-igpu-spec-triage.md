<!-- saved verbatim by claude_2, 2026-10-25; triage agent Sonnet 5.5 high -->

# Rerank iGPU amendment: triage of fault list F1–F17 (Sonnet 5.5 triage agent, 2026-10-25)

Read-only. I opened no holdout file and not `/home/ben/dexmart-rag-sealed/`, and I did not print `.env`. The only code I ran was a read-only OpenVINO property query. Line numbers refer to `embed.py` and `retrieve.py` as they stand now.

## Totals

- Accept: F2, F9, F10, F12.
- Accept-reduced: F1, F3, F4, F6, F7, F8, F11, F13 (partly), F14, F15, F16, F17.
- Reject: F5 as proposed (the `fuser` check), F13 (the `_cpu-stopped` concern).
- Defer to the operator list: the f16-versus-fp32 loss (part of F16), and one extra item I found that is not in the fault list (see the end).

## Facts checked against the code

- **`rr_score` lets NaN through (confirmed).**
  - `embed.py:482-495` does `round(float(x), 6)` with no finiteness check.
  - `rr_append` writes it with `json.dumps`, which emits `NaN`, and `load_rr` reads it back with `json.loads`.
  - `Reranked.search` (`retrieve.py:1517`) sorts on `(-ce[i], i)`. NaN keys give an unspecified order, so the ranking changes silently.
- **`run_rerank` batches across questions (confirmed).**
  - `todo` is sorted globally by `len(p[1])`, cut into parts of 256, and `rr_score` re-sorts by chunk length and batches by 16.
  - `rr_encode` takes one query per pair, so a batch holds pairs from different questions.
  - Padding is `padding=True`, which pads to the longest pair in that batch.
  - `measure_rerank` scores one question per call. A live call scores only the store misses of one question.
  - So the three paths use different batch shapes.
- **Store provenance is already mixed (confirmed).** `run_rerank` skips pairs that are already in the store. The N=20 scores of the 50 sample questions therefore come from item 0's per-question batches, and the rest come from global batches.
- **`Reranked` ties (confirmed).** Ties are broken by base rank `i`, and this is deterministic. f16 logits are coarser, so ties will be more frequent, but they stay deterministic. The tie rule needs no change.
- **GPU refusal already fires only on a store miss (confirmed).**
  - `_rr_model` is called only inside `if miss:` in `_rr_scorer`.
  - `stored_scorer` (Benchmark-4 replays and Gate) never touches the model.
  - `torch.set_num_threads(RR_THREADS)` exists only in `reranker()`.
- **`gate_collect` and Gate D do not show "run" when v3 has no scores (the F11 claim is wrong).** `retrieve.py:2039` reports "not scored on this set", and `retrieve.py:1979` reports "not run".
- **`_cpu-stopped` is unreachable by `rr_meta`.** `rr_meta` only builds paths as `RR_OUT/<model name>`, and `_cpu-stopped/bge-rr-m3` is not a model name.
- **OpenVINO exposes no driver-version property here.** `ov.Core().get_property("GPU", ...)` gives `FULL_DEVICE_NAME` = "Intel(R) UHD Graphics (iGPU)" and `DEVICE_ARCHITECTURE`. `DRIVER_VERSION` raises an error.
- **"The goal of at least 3 models" is not in MILESTONES.md.** The source is the decision list item 5 (line 722, "several candidates side by side").

## Rulings

**F1. Accept-reduced.** The single-pair check is weak, and the f16 error is unbounded.
- Replace the single pair with 8 fixed triples (question, relevant, irrelevant), written as constants in `embed.py` and never read from the benchmarks.
- Run them on the rebuilt torch fp32 model and on the compiled IR.
- Require relevant > irrelevant on all 8 triples, for both the fp32 model and the IR.
- Require all 24 scores finite, max |IR − torch| ≤ 0.1 logit, and Spearman ≥ 0.99.
- Write the numbers to `meta.json` as `conversion_check`. On failure, the model is not converted and the failure is reported. The constants are not tuned afterwards.
- Cost is about 1 minute of CPU for bge.
- Rejected parts: recomputing `inv_freq` and similar buffers exactly would be per-architecture code. The rebuild from config already runs the real `__init__`. The finite and `position_ids == arange` checks stay as in the amendment.
- Tests: make the check a pure function, `conversion_ok(torch_scores, ir_scores)`, and unit-test it on toy numbers.

**F2. Accept.**
- In `rr_score`, after `logits.tolist()`, raise `ValueError("non-finite rerank logit; nothing stored")` if any value is not finite. The batch is not appended, because `rr_append` runs after `rr_score` returns.
- In `rr_summary`, refuse a store that holds a non-finite `s`.
- A failure means the model is skipped, not tuned. OpenVINO's `ACTIVATIONS_SCALE_FACTOR` is not to be tried.
- Add one test with a fake model that returns NaN.

**F3. Accept-reduced.** The "last digits" claim in amendment F is untested.
- Change F's wording to "within the parity bound recorded in `meta.json`".
- At the end of `measure_rerank`, after the timing, untimed: re-score the N=20 pairs of the first 10 sample questions in the `run_rerank` way (one mixed call to `rr_score`).
- Compare against the stored per-question scores. Record `parity: {max_abs, top20_rank_flips, n_pairs}` in `meta.json`. This is a record, not a gate. Cost is about 200 pairs, which is about 2.5 minutes for bge and seconds for gte.
- Rejected: the extra noise run, and the tolerance-aware Gate parity test. That Gate test compares offline and live decisions where live hits the same store, so the bound does not enter it.
- Add "scored under f16 on the iGPU, parity bound X" to the operator list.

**F4. Accept-reduced.** The N-order bias is real, but it only inflates N=10.
- The decisions are robust. gte at N=10 (1.42 s) and N=20 (3.40 s) are well below 5.0 s, and bge at N=10 (about 7.1 s) is well above it. The bias can only make an eligible model look slower.
- Rejected: an untimed N=50 pass over the sample, which costs about 30 minutes for bge.
- Accepted: time the warm-up batch and the load plus compile step, and record `warmup_s` and `load_s` in `live`. Record the cold-first-query cost in `meta.json` so it is on file.
- State in the spec that no `CACHE_DIR` is set and `PERFORMANCE_HINT` is the default. Add the three OpenVINO config keys to `rr_settings` (see F8).

**F5. Reject the proposed fix; accept-reduced.**
- `fuser /dev/dri/renderD128` would show the desktop compositor holding the node almost always, so it would void every run.
- Accepted instead:
  - Record `FULL_DEVICE_NAME` and `DEVICE_ARCHITECTURE` in `meta.json`.
  - Refuse unless `FULL_DEVICE_NAME` contains "Intel".
  - Keep amendment E as a rule. Anyone who runs a GPU job alongside item 0 is breaking the spec.
- Rejected: sysfs frequency sampling, and a driver version (OpenVINO does not expose one).

**F6. Accept-reduced.** Cgroups and an out-of-process sampler cost more than the risk.
- The "double counting" is not one. `check_memory_gb` adds the process's own RSS (granite included) to `MemAvailable`. Item 0 (b) measures the drop from before the first encoder load, which covers the encoders and the reranker together. The two figures describe the same thing.
- Accepted:
  - Take a 5 s baseline before the first load and record its range as `baseline_range_gb`.
  - Record both `peak_gb` and `drop_gb`, and which of them set `need_gb` (`need_gb_from`).
  - Say in the spec that the live gate compares `MemAvailable + RSS` against `need_gb`.
  - If the baseline range exceeds 0.1 GB, the run is void and repeated.
- Margin: the trial's 3.32 GB drop leaves about 0.7 GB under the 4.0 GB limit.

**F7. Accept-reduced.**
- Make `ov/` write-once: the converter refuses to overwrite an existing `model.xml`.
- `reranker()` re-hashes `model.xml` and `model.bin` (about 1–2 s) and refuses on a mismatch with the recorded sha.
- `rr_settings` reads the recorded sha from a small file in `ov/` and imports nothing, so offline replays still work.
- Because the IR sha is in the settings hash (amendment C), a reconversion after item 0 changes `settings`, and `rr_meta` then refuses the old store. A reconversion therefore cannot be silent and needs the operator.
- State "convert before item 0".
- Rejected: an `ir_sha` inside `live` and an extra check in `rr_eligibility`, since `settings` already covers both.

**F8. Accept-reduced.**
- Add `RR_BATCH`, a padding-rule string, and the OpenVINO config keys (`INFERENCE_PRECISION_HINT=f16`, device `GPU`) to the dict in `rr_settings`. This is about 3 dict entries.
- Record the device name and architecture in `meta.json`. Do not compare them on open; there is no driver number to compare anyway.

**F9. Accept (spec text plus code).** State all of this in the amendment:
- `reranker()` returns the tokenizer and the compiled IR.
- `rr_encode` returns numpy arrays (`return_tensors="np"`).
- `rr_score` calls the compiled model and drops `torch.inference_mode`.
- The `torch.set_num_threads` call disappears with the torch model. The effect on granite is negligible: granite loaded before the reranker and already ran on the torch default.
- `check_code` and the shim move to the converter only.
- "No GPU: refuse" happens in `reranker()`, which is only reached on a store miss (already how the code works).

**F10. Accept.**
- In MILESTONES, mark the deferral paragraph "superseded 2026-10-25 by the iGPU paragraph". Do not use the "where they differ" wording.
- Add a sentence: "Item 1's one-retry rule is lifted once, for the converter of amendment B. One conversion attempt per model; a failed check means skipped."
- Append a new Result entry when the work finishes. Do not rewrite the 2026-10-25 "not run" Result.

**F11. Accept-reduced.**
- Part 1 is valid. No document tells anyone to score v3 pairs. Add to Benchmark-4 item 5 or the Rerank consequences: "after `Gate_fit.json` is committed and `holdout_v3` exists, run `embed.py --rerank-score <selected model> --n <N> --sets holdout_v3` for the Rerank selection and for D's (model, N)". Without it Benchmark-4 reports "not run: missing v3 rerank scores".
- Part 1 also does not conflict with Gate item 2(D) ("no extra scoring pass for D"): that sentence is about the Gate code, and the v3 scoring is a Rerank-stage run.
- Part 2: add a sentence that the iGPU jobs (item 0 and tiers) never run alongside another model job (granite encoding for Benchmark-4 or Gate), and that the memory gate at load is the check.
- Part 3 is wrong: Gate D already reports "not scored" (`retrieve.py:2039`).

**F12. Accept.** Existing tests that assume torch and the old settings are rewritten for the OpenVINO backend: `test_rag.py` lines 2215, 2235, 2258 and 2310. New tests, small and with no GPU unless noted:
- a store made under the old settings is refused (a rewrite of the test at 2258)
- an IR sha mismatch is refused
- a non-finite score is refused
- GPU absent refuses only on a store miss, so the stored path works without importing openvino
- `need_gb` is the larger of the two measures
- no `threads` or `dtype` keys in the stamped meta
- `conversion_ok` fails on a corrupted toy case
- Rejected: a GPU-dependent parity test.

**F13. Reject (mostly).**
- Say in the spec that `gte-rr`'s meta.json (it holds only `code_sha256`) and its `code/` stay.
- The `rr_meta` worry is moot (see facts above).
- Move the bge `meta.json` into `index/rerank/_cpu-stopped/bge-rr-m3/` as the amendment says.

**F14. Accept-reduced (text only).** Add one sentence: "Only the operator may remove a recorded `live`, and the reason is saved in `Rerank.json`." No code change; the freeze stays.

**F15. Accept-reduced.**
- Fix the citation: "several candidates side by side" is in the decision list item 5 (line 722), not a "goal of at least 3".
- Add that `bge-rr-m3` is expected to be ineligible at every N (7.1 s at N=10 against a 5.0 s limit), so the comparison is gte live plus bge quality-only.
- In `measure_rerank`, break out of the N loop once a median exceeds `RR_LIVE_S` (time is monotone in N). This saves about 40 of bge's roughly 48 minutes. The larger N stay unmeasured and are ineligible. State in the spec that "not measured" for those N means "over the limit at a smaller N", and record `stopped_after_n`.
- `need_gb` is then measured at the point of the stop; it does not depend on N at batch 16.

**F16. Accept-reduced.**
- Change the wording at `retrieve.py:1735` ("for a GPU server (stage 15)") and the matching text in item 4 of the spec. The quality verdict is now f16 on the iGPU.
- The mixed provenance of the store is covered by the F3 parity record.
- Add "scored under f16 on the iGPU; the loss against fp32 is the `conversion_check` number" to the operator list.

**F17. Accept-reduced (spec text only).** The code is single-threaded: no thread, server or pool appears in the `.py` files. Add "single-threaded use only (one infer request, no lock)".

## Implementation order

1. Spec edit in `docs/MILESTONES.md`: F10, F9, F8, F7, F5, F3 wording, F6, F11 (sentences 1 and 2), F14, F15, F16, F17.
2. `embed.py` converter (`--rerank-convert`): the amendment B checks, then F1 (triples, `conversion_check`), F7 (write-once `ov/`, recorded sha), F5 (device name, "Intel" refusal).
3. `embed.py` backend: `reranker()` returns tokenizer plus compiled IR (F9, F7 re-hash); `rr_encode` and `rr_score` become numpy, with the finite check (F2); `rr_settings` and `rr_meta` (amendment C, F8); `rr_summary` finite check (F2).
4. `measure_rerank`: item 0 (b) as amendment D with F6, early stop (F15), `warmup_s` and `load_s` (F4), parity (F3), `need_gb_from`.
5. Tests (F12), including the rewritten ones. The full suite must pass before any GPU run.
6. Move `index/rerank/bge-rr-m3/meta.json` to `index/rerank/_cpu-stopped/bge-rr-m3/`, then convert gte-rr and bge-rr-m3, one process each.
7. Run item 0 on gte-rr, then bge-rr-m3, alone and sequentially. Then the tier runs.

## Extra finding for the operator list (not in the fault list)

- The tier runs are the largest cost against the deadline. At the trial's per-pair times, dev at N=50 is about 15 000 pairs per model (dev v2 has 300 questions). That is about 37 minutes for gte and about 3 hours for bge (an estimate from the 512-token trial; many chunks are shorter).
- The bge tier-2 scoring only feeds the `quality_verdict`, which is never applied to the answer path.
- Recommendation: score bge on dev at `--n 20` only (about 70 minutes), or skip it, and let the operator choose. This is a scope decision, so I left it for the operator list and did not change the spec.
