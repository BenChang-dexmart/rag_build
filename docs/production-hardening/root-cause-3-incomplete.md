# Root cause: the 3 incomplete replies of MVP-4 sealed run1 (2026-11-02)

Scope: the 3 replies both judges marked `incomplete` in `/data/mvp3-sealed/run1/` (qwen3.6-27b, top 10,
commit c379f4d code). Operator decision 24 (2026-11-02) allows claude_2 to read the regression benchmark.
Question text stays in `/data/mvp3-sealed/`; this file names ids and gold evidence only.

## Files inspected

- `/data/mvp3-sealed/run1/eval/results/MVP4_sealed_answers.jsonl`: reply, kept claims (passage number, quote, cite) and
  dropped claims (with reason) per question.
- `/data/mvp3-sealed/run1/judge/verdicts.jsonl`, `second_verdicts.jsonl`: both judges `incomplete` on the same 3 items.
- `index_mvp3/chunks.jsonl`: to find which chunk each quoted passage is.
- `corpus_v3/src/{canopen-en,bvp-com-en,ev-ss-en,ev-ss-zh}.md`: gold lines and their annotations.
- `mvp4.py` (`messages`, `retrieved`, `check`, `answer`), `mvp4_prompts/claims_system.txt`.

## What could not be traced (UNKNOWN)

The full top 10 per question is not stored. `requests` keeps `chunk_ids` in the request file, but that file stayed on
the GPU host and was deleted with the host data; `answers` does not copy it. The sealed query vectors exist only on the
host, so the laptop cannot rerun the lanes (`retrieve.Dense` raises "query not embedded and no encoder"). Therefore:

- Per-lane ranks (BM25, bge-m3, ColBERT), RRF ranks and rerank ranks: UNKNOWN for all 3.
- Whether bvp-com-zh p4 (REG-123) and ev-ss-zh p9 (REG-167) were in the top 10: UNKNOWN.
- Exact lookup: N/A (`lookup.py` is not in the answer path).

What is proven: a chunk is in the context when a claim quotes it by passage number and the quote passed the
"quote in passage" check.

## Findings per case

### REG-038 (mvp3-038, procedure)

- Passage 3 = `canopen-en …:s008:c000` (p13, 1424 chars, section 4.3.2 SDO Upload segment). It holds **both** gold
  sentences: A ("…SDO Upload Segment must be used…") and B ("…starting with t = 0").
- Kept claim: B only.
- The model also wrote 3 more claims, all dropped by the number check:
  - "Data 0 is 41h …" quoting a zh 41h table row. The row has no "0".
  - Two frame-layout claims with "bits 7-5". The quoted rows have no 5 or 7.
- The model never used sentence A, although A was in the same passage as B.

### REG-123 (mvp3-123, cross-language conflict)

- Passage 1 = `bvp-com-en …:s001:c001` (p3).
- Its Tb3 row carries the annotation
  `[中英版不一致：zh p4 = C3.5 + 10 ms or more；en p3 = C3.5 plus 5ms]` (checked: the chunk text contains
  `C3.5 + 10 ms or more`).
- The ZH value was in the context. The model quoted the row up to "…is required." and left the annotation out.
- The model added two Multi-drive / Multi-drive Lite Tb3 rows (p30, p37, "about 10 msec"). Each one is labelled with
  its own mode, so this is not a substitution, but it does not answer the question.
- Nothing in the pipeline shows the annotation when the model omits it.

### REG-167 (mvp3-167, conflict + version scope)

- Kept claim: passage 2 = `ev-ss-en …:s015:c001`, footnote *3 "The default speed setting method before product version
  C.2 is internal analog VR." The claim keeps the "before C.2" condition. The footnote line carries no annotation.
- Dropped claim: passage 6 = `ev-ss-en …:s039:c000` (p13–14), quote "Internal Potentiometer VR (Default)".
  - The claim text said "C.2 and later", which the quote does not support; the number check dropped it (correct).
  - That table row carries `[中英版不一致：zh p9 = external analog A1 (default); …]`.
  - So the ZH value was in the context, but only on the line of a claim that was dropped.
- The question names no version. The reply answers it with version-conditioned evidence only and says nothing about
  the ZH/EN conflict.

## Matrix

PASS = proven by a quoted passage (for Rerank: no loss seen in this case; ranks are UNKNOWN). UNKNOWN = not stored.
N/A = not needed for this case.

| Case | Retrieval | Rerank | Context packing | Structural expansion | Relation expansion | Generation | Conflict handling | Scope handling | Validator |
|---|---|---|---|---|---|---|---|---|---|
| REG-038 | PASS (A+B chunk at passage 3) | PASS | PASS | N/A (A and B in one chunk) | N/A | **FAIL**: A omitted; 3 of 4 claim slots used for unsupported details | N/A | PASS | PASS (drops correct); **missing**: no coverage check, no repair after drops |
| REG-123 | PASS (EN chunk, ZH value inline) | PASS | PASS | N/A | Not needed for the value (annotation inline); ZH p4 page in top 10 UNKNOWN | **FAIL**: annotation ignored | **FAIL**: no deterministic disclosure | PARTIAL: modes labelled, but two off-scope rows added | PASS; **missing**: no conflict-disclosure check |
| REG-167 | PASS (EN p13 row, ZH value inline) | PASS | PASS | N/A | ZH p9 in top 10 UNKNOWN | **FAIL**: wrote unsupported "C.2 and later"; no ZH claim | **FAIL**: annotation only on a dropped claim's line | **FAIL**: version-conditioned evidence answers an unversioned question without a note | PASS (drop correct); **missing**: no disclosure / scope check |

Correction to the first chat report: the number check did **not** drop correct sentences. Every dropped claim stated
a number its quote does not hold. The number rule stays as it is; it is what keeps the error count at 0.

## Root causes

1. **No deterministic conflict disclosure (REG-123, REG-167).** Annotations are plain text inside chunks. Whether a
   reply shows them depends on what the model quotes. This is general:
   - 11 of 236 answered replies quote a line whose annotation the reply does not show: dev pick 7/119 (mvp3-081, 089,
     090, 124, 136, 138, 168) and run1 4/117 (mvp3-123 is one of them).
   - By tag: `中英版不一致` 14, `手冊疑似錯誤` 2.
2. **Generation coverage (REG-038, REG-167).** The model leaves out evidence it already has. Nothing recovers a reply
   after claims are dropped:
   - Replies with at least one dropped claim: dev pick 3, run1 6.
   - The prompt's 4-claim limit and the unsupported extra claims compete for the same slots.
3. **Observability gap.** `answers` rows do not keep `chunk_ids`, so the top 10 cannot be rebuilt after the host data
   is deleted.

None of the 3 cases is a retrieval, rerank or packing loss that the stored evidence can show. Structural expansion,
a relation graph and exact lookup are not supported as the first fix by this trace.

## First recommended change (PR1)

1. **Trace fields.** The `answers` rows copy `chunk_ids` from the request rows (and the request key), so every later
   run can be traced offline.
2. **Deterministic annotation notice in the renderer.**
   - For each kept claim, find the source line that holds its quote.
   - For each annotation tag on that line that the quote does not include, append one visible notice after the claim.
   - The wording depends on the tag type and follows the reply's language:
     - `中英版不一致` / `手冊不一致`: "the manuals differ", both values verbatim from the annotation.
     - `手冊疑似錯誤`: "may be a misprint (not confirmed)". Never written as a confirmed error.
     - `待確認`: "awaiting engineering confirmation".
   - Values are copied verbatim from the annotation. Known limit (code review 🟢): a value that carries an editor's
     parenthetical remark prints it too; the judged replies had none that misled.
   - The counterpart is cited on its own page. Parse `zh pN` / `en pN` from the annotation, map the doc to its
     other-language twin, and confirm the value on that page with `pages_of`. If the value cannot be confirmed there,
     no counterpart citation is printed; the notice still cites the quoted page.
3. **Measure offline first.** Re-render run1 and the dev pick from the stored claims into a new run directory
   (`run2`). run1 is never written. The changed replies get new item hashes, so both judges (Codex outside the
   repository, a fresh Sonnet) judge them again.

Why first:
- It is deterministic, needs no GPU and no LLM, and does not depend on the model remembering a prompt rule.
- It covers a general cause (11 replies across dev and run1), not one question.
- It is easy to undo (one renderer function).

What PR1 does **not** fix:
- REG-167: its kept quote line has no annotation.
- REG-038: an omission.

These go to PR2, decided from data. The candidates:
- Show annotations also on lines quoted by claims that were dropped only by the number check. Those quotes did pass
  the in-passage check. Measure this on dev first.
- One bounded repair pass when claims were dropped. Needs a GPU session.

## Files to modify (PR1)

- `mvp4.py`: `answer()` / reply rendering, `answers()` (copy `chunk_ids`), `demo()` asserts for the notice (EN/ZH
  conflict, suspected misprint, counterpart page check, no notice when the quote already holds the tag).
- `eval/mvp4_score.py`: unchanged (new run dir via `--run`).
- New offline re-render command (`mvp4.py rerender --run run<N>`), writing only to a new run directory.

## Tests

- `mvp4.py demo` asserts: the cases above.
- `test_sealed_guards.py`: unchanged. Regression cases reference ids in `/data/mvp3-sealed/mvp3_holdout.jsonl`. No
  question text goes into git (decision 24.3).
- Score: run2 vs run1 on the 150, and dev before and after. Pass condition:
  - error count does not rise;
  - every notice cites a page that holds its value.

## Rollback

- The renderer change is one function behind no index or corpus change. Undo it with `git revert`.
- run1 and the dev answers stay untouched. A re-render writes only `run<N>` and new dev result files.

## PR1 result (2026-11-02)

Rendering only: the same stored claims as run1 / the MVP-4 dev answers, no GPU, no LLM. run1 is untouched.

- run2 (first notice version): sealed 147 / 0 (incomplete 3 → 2; REG-123 now correct). Dev pick 148 / 1: the notice
  on mvp3-168 ("Chinese: not listed" with no page) was judged wrong_page by Codex. Kept as a record.
- Fixes after run2, from the adviser review (Codex), the code review and the judges:
  - A pair whose side only records an absence gets a short notice with no values and no page.
  - A note is shown only when it concerns the claim: a pair value, or a numbered note, must share a number or text
    with the claim. Notes without numbers are always shown; they cite no page.
  - The counterpart page needs the value's text, or its numbers of two or more digits, on that page.
  - No notice when the quote sits on two or more rows of the cited pages.
- run3 (final PR1 code; `mvp4.py rerender` on the current code reproduces it byte for byte):

| Set | Answered | Error | Incomplete | Replies with a new notice |
|---|---|---|---|---|
| sealed run1 (baseline) | 147 / 150 | 0 | 3 | — |
| sealed run3 | 147 / 150 | 0 | 2 | 3 (mvp3-072, 108, 123) |
| dev pick run1 (baseline) | 149 / 150 | 0 | 2 | — |
| dev pick run3 | 149 / 150 | 0 | 2 | dev changed replies across all configs: 25 of 900 |

- Judges on every changed reply: Codex gpt-6-luna (outside the repository) and a fresh Sonnet. One split:
  c8d65d7ea60e (mvp3-138, gemma4-26b-moe k10, not the pick). A third fresh judge ruled wrong_page: the claim about the
  XH input cites ev-ss-en p2, where the values sit only in the general Digital Inputs row (the XH row is on p3). The
  claim is unchanged since run1, where it was judged correct inside a different reply. So gemma k10 shows 2 errors
  in run3, against 1 in run1: an error that was already there and is now found, not one the notice added. General
  cause for later: `check()` cites the first page that holds the quote, even when the same text is on another row.
- These are regression results on a benchmark claude_2 has now read (decision 24), not unseen evidence.
- Still open: REG-167 (the note sits on a dropped claim's line) and REG-038 (sentence A omitted). Next:
  - PR2a, offline: notices from lines quoted by claims dropped only by the number check (fixes REG-167 if it holds).
  - PR2b, needs a GPU session: one bounded repair pass after drops. Targets: REG-038 and the 3 PASS abstains
    (mvp3-177, 190, 214), which all had dropped claims.
  - Citation page: `check()` cites the first page holding the quote. Count the claims whose quote is on more than one
    page of its chunk, and have the judges re-check them.
    Counted 2026-11-02 (pick, quote text on more than one page of the same doc): dev 13 of 158 kept claims in 11
    replies; sealed 18 of 173 in 12 replies. Until these are re-checked, the 0-error result has a known blind spot
    for a right value cited on the wrong row.
