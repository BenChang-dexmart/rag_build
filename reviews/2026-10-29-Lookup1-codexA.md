# Lookup-1 spec draft rev 1 — Codex review A

- Stage: Lookup-1; review type: A (spec draft, before freeze)
- Model / effort: gpt-6-sol (Codex CLI 0.158.0), high; read-only
- Date: 2026-10-29; repository commit: d7d2bee+

## Handoff (verbatim)

You are the read-only Architecture & Evaluation Adviser defined in docs/ADVISER.md (read it and docs/COLLABORATION.md first). Do not edit, write, or commit anything. Do not open eval/holdout_v3.jsonl, eval/holdout_v4.jsonl, eval/holdout_v6.jsonl, eval/holdout_v7*.jsonl, index/gpu-sealed*, or /home/ben/dexmart-rag-sealed/. Do not print dev question texts. Answer in COLLABORATION §4 format.

## GPT HANDOFF

Stage: Lookup-1 (Codex review A: spec draft, before freeze)

Objective: an authoritative exact-lookup lane for manual-defined identifier tables (parameters, object indices, EMCY / SDO abort / error codes), kept separate from RRF retrieval as a new Evidence Package evidence kind (schema_version 2), so a modest generator can copy exact values.

Approved requirements: docs/PIPELINE.md rows 3 and 12, §七 D8 (only manual-defined tables; operator spot-checks 10), §八; docs/PROJECT_CONTEXT.md §七 (~line 422); docs/MILESTONES.md Package-1 (PASSED; lookup bumps schema_version, lookup evidence never inherits a document-only verdict) and Benchmark-8 (part B lookup batches judge it blind later); COLLABORATION decision 12 (operator delegated spec details to claude_2, results-only).

Spec draft: /data/tmp/claude-1000/-data-Dexmart-rag/df4e50a7-2a0f-426c-ae92-5a8d78e39878/scratchpad/lookup1-spec.md (read in full). Drafted by a Claude subagent; not reviewed yet.

Results (prototype sizing on dev, gates designed with dev visible): 96/547 questions contain an identifier, 84 trigger, 76 get a record, ~65 have a gold chunk with a matching row; 12 gain a row missing from the document top-6. Gate proposal G0 (lookup never changes a decision) now; G1 later needs fresh host ANS runs.

Known issues: manual inconsistency 01-11 default 5 (17.11 bullets) vs 6 (MIT §6 table); family→product mapping (OMSX = OMS1/OMS2?) not stated in corpus (C4).

Questions for GPT:
1. Is the lane design (deterministic extraction, authoritative, unfused, separate evidence kind, dual binding) sound, and is G0 the right first step?
2. Are acceptance metrics (exact-hit ≥0.90 Wilson lower, wrong-record 0, zero changes elsewhere) measurable and not tuned to dev, given the detector was designed with dev visible?
3. Risks for customer answers: wrong-product applicability, conflicting table values, stale or ambiguous keys — what must the package carry so generation cannot misuse a record?
4. Which open choices C1–C8 matter most for answer correctness?

Repository commit: e344d1a

## Codex output (verbatim, progress lines removed)

## VERDICT

**PASS WITH CONDITIONS.** The separate, deterministic lookup lane is sound, and **G0 is the right first step**. Rev 1 should be corrected before freeze so that a valid table row cannot be mistaken for an applicable answer, and so that the acceptance result measures detector misses.

## ACCEPT

- Extracting only manual-defined identifier tables, preserving rows and provenance, and keeping lookup outside RRF addresses the observed failure: 12 prototype questions gained a row absent from the document top six.
- Schema version 2 and the separate lookup binding are appropriate. A document-only ANS verdict must not authorize use of newly added rows.
- G0 correctly leaves existing Gate decisions unchanged. A lookup hit alone does not establish that the row answers the question.

## RISKS

- **Valid row, wrong application:** 14 of 76 prototype packages hit all four family ODs, while only three dev questions name a family. A row can match an index yet belong to the wrong drive family or control mode.
- **Known conflicting values:** MIT §6 gives the 01-11 default as 6; the excluded 17.11 list gives 5. A row faithful to one table is insufficient for an unqualified customer claim.
- **Stale citations:** the proposed stale guard uses `retrieve.corpus_hash()`. In [retrieve.py](/data/Dexmart/rag/retrieve.py:1337), that hash covers search text, not page or source provenance. A page-map change could leave the hash unchanged while the lookup index cites old pages.
- **Dev optimism:** detector cues were designed after viewing dev failures. The proposed 65-question hit slice cannot independently validate detection.

## REQUIRED CHANGES

These are adviser recommendations for the draft, subject to the project’s approval process.

1. **Define when a lookup row may support a claim.** The package needs an explicit distinction between *matched key* and *applicable answer*. An index-only row matching a requested sub-index must be marked broad, not exact at the requested sub-index. `drive_family: null` must mean “manual does not specify,” not “all products.” If product, mode, condition, conflict, or truncation remains unresolved, the generator must not make an unqualified value claim from that row. Keep the original row available with its context and citation.
2. **Make the binding rule enforceable by consumers.** Keep G0’s historical `final` decision for parity, but specify that `scope: documents` cannot authorize a lookup-based claim. A fresh ANS must be bound to the full package and to the messages actually submitted; later claim validation must check the cited **row and field**, including whether a value is a default or merely a reference value. A warning alone is easy for a generator to ignore.
3. **Bind the lookup build to full source provenance.** Hash the ordered source chunks including text, source hash, revision and pages, or compare those fields against current chunks at load time. The existing search-text corpus hash is insufficient to reject stale page citations.
4. **Correct the metric definition.** The draft calls the exact-hit denominator “independent of the parser” and “from gold alone,” but it requires a detector trigger and uses the detected key. Pre-register eligible gold identifier questions and keys independently of lookup output; count missed triggers as misses in an end-to-end coverage measure. Report conditional row recovery separately. Keep wrong-record counts separate from later customer-answer safety.

## OPTIONAL EXPERIMENTS

- On Benchmark-8 part B, report trigger recall, false triggers, row recovery, unresolved applicability and answer-level factual errors by identifier kind. Freeze the detector first. Twenty lookup-style questions are useful blind diagnostics, but even 20/20 has a 95% Wilson lower bound of about **0.839**, so that batch cannot establish a ≥0.90 lower-bound target.
- Before considering G1, test whether fresh ANS identifies the **asked attribute and its conditions**, not just `answers` or `partial`. A single family and context is insufficient proof of support.

## DO NOT CHANGE

Keep document retrieval, RRF, top six, frozen Gate fit and stored document-only verdicts unchanged during Lookup-1. Keep derived parameter arithmetic and unsupported family-to-product mapping out of the authoritative records.

## METRIC / BENCHMARK REVIEW

At the estimated denominator of 65, **64/65** gives a 95% Wilson lower bound of about **0.918**; **65/65** gives **0.944**. The ≥0.90 rule is measurable as a **dev acceptance** rule once its denominator is fixed independently. Zero observed wrong records is a strict count gate, not evidence that the true error rate is zero. A correct extracted row can still produce an unsafe customer answer; Generation-1 must measure that separately. The 10 operator PDF checks meet D8’s specified adoption step but do not certify all roughly 1,391 rows.

## OPERATOR DECISIONS

For answer correctness, prioritize **C4** (unresolved product applicability), **C6** (retain G0), **C7** (truncation must block unsupported claims), then **C8** (what the hit metric establishes). **C3** matters if bit or command tables are later added. Deferring **C1** and **C2** is sound for this scope; **C5** is lower priority. Decision 12 delegates these spec details to claude_2; the operator’s D8 spot-check and adoption decision remain required.

## NEXT RECOMMENDED STEP

Revise the draft’s applicability, binding, freshness and metric contracts, then freeze Lookup-1 for implementation and the planned review B.
