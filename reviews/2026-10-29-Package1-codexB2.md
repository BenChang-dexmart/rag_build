# Package-1 — Codex review B follow-up

- Stage: Package-1; review type: B follow-up (verify review B required changes)
- Model / effort: gpt-6-astra (Codex CLI 0.158.0), high; read-only
- Date: 2026-10-29; repository commit: 85312e9

## Handoff (verbatim)

You are the read-only Architecture & Evaluation Adviser defined in docs/ADVISER.md. Do not edit, write, or commit anything. Do not open eval/holdout_v3.jsonl, eval/holdout_v4.jsonl, eval/holdout_v6.jsonl, index/gpu-sealed*, or /home/ben/dexmart-rag-sealed/. Do not print dev question texts. Answer in COLLABORATION §4 format, briefly.

## GPT HANDOFF

Stage: Package-1 (Codex review B follow-up: verify your three REQUIRED CHANGES)

Your review B: reviews/2026-10-29-Package1-codexB.md (FAIL at 2112b16; required changes 1 verdict reuse validates current contents, 2 frozen config enforced at build(), 3 replay stops on parity differences).

Changes: commit 85312e9 (package.py, test_package.py, Package1_dev.json). Summary from the developer (verify against the code, do not trust it): verify(package) recomputes binding_sha256 and ans_input_sha256 and checks citation/provenance ids, called by accept_verdict, transform, check; ReplayBackend runs guard() at construction (validated=True), build() refuses unvalidated non-synthetic backends and thresholds differing from the frozen gemma gate_fit, the t= override removed, synthetic backends recorded in the manifest and refused by replay_dev; replay_dev exits non-zero before writing when parity differences > 0. New tests MutatedPackage, Boundary, ParityStop.

Results: test_package 24 passed (50 subtests); replay parity 0, Gate-2 counts unchanged (28→31/32, CLARIFY→ABSTAIN 1, additional PASS→ABSTAIN 0); Package1_dev.json byte-identical on re-run, only package_py_blob changed. Note: stored file packages omit answer_view.question, so verify() applies only to in-memory packages.

Questions for GPT: Are required changes 1–3 now satisfied? Any new defect introduced? Verdict PASS / PASS WITH CONDITIONS / FAIL for Package-1 acceptance.

Repository commit: 85312e9

## Codex output (verbatim, progress lines removed)

**ACCEPT**

**Verdict: PASS for Package-1 acceptance at `85312e9`.** All three required changes are satisfied:

1. [verify()](/data/Dexmart/rag/package.py:112) recomputes both digests and checks citation/provenance IDs. Verdict reuse, transformation, and `check()` invoke it.
2. [build()](/data/Dexmart/rag/package.py:159) rejects unvalidated non-synthetic backends and changed thresholds. Replay construction runs `guard()`; the threshold override is removed.
3. [replay_dev()](/data/Dexmart/rag/package.py:382) exits unsuccessfully on parity differences before calling the writer.

I independently ran **12 selected tests plus synthetic refusal probes**, all passing. The stored artifact differs from its predecessor only in `package_py_blob`, which matches the current code. Stored matrices and PASS→CLARIFY IDs match the independent anchors.

**RISKS**

No new blocking defect found. Stored packages omit `question`, so they cannot pass verification as-is; consumers must reconstruct the complete package before reuse.

Historical binding remains reconstructed. Generation-1 must verify the actual submitted ANS messages. I did not independently rerun the full 24-test suite or replay reproducibility check.

Stored results remain: parity **0**, correct ABSTAIN **28→31/32**, CLARIFY→ABSTAIN **1/24**, additional PASS→ABSTAIN **0/469**. These are dev reproduction results, not independent adoption or generated-answer safety evidence; **未經人工核對**.

**REQUIRED CHANGES**

None for this follow-up.

**OPTIONAL EXPERIMENTS**

Retain the recording-backend test for actual ANS messages and scheduling before live integration.

**DO NOT CHANGE**

Keep retrieval, prompts, thresholds, frozen outputs and Gate primitives frozen. Keep Gate-2 disabled by default.

**OPERATOR DECISIONS**

Package-1 can now be accepted. Gate-2 adoption remains a separate blind-evaluation decision. The previously disclosed aggregate-only anchor limitation remains unchanged.

**NEXT RECOMMENDED STEP**

Proceed with the approved document-only Gate blind evaluation; defer live-backend validation to Generation-1.
