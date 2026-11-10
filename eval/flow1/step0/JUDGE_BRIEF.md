# Flow-1 step 0 — judge stored dev150 replies of the reasoning entry (run g2i)

You are an independent judge. You did not write the system and you do not improve it. You read manuals and replies and write verdicts. CPU only; no GPU, AWS, ssh or network. Do not read anything under `/data/*-sealed`. Do not edit any file outside your own output path. A second judge works in parallel on the same replies: never open another judge's output file.

## Read first
- `docs/MILESTONES.md` section `## Flow-1`, the "Step 0" item and operator item 1 (two scorings of a no-product question).
- `docs/COLLABORATION.md` decision 23 (what counts as an error: wrong value, wrong meaning, wrong cited page; an incomplete answer is not an error; a correct "ask for the product" on a question without a product, and a correct "not in the manual, hand off" both count as answered).
- The existing judge material for dev150 in `eval/mvp4_judge/` (use its rubric and verdict vocabulary) and `eval/mvp4_score.py` (the strict scoring: an answer to a question labelled CLARIFY or ABSTAIN is an error).

## Inputs
- Replies to judge: `gpu_job/reason1_out/night_2026-11-06c/dev150_off_qwen3.6-27b-int4_g2i.jsonl` (150 fact questions sent through the reasoning entry `reason.ask_live`; each row has the route the classifier chose).
- Reference replies: `eval/results/MVP4_dev_hw1_answers.jsonl` (use only the int4 model's 150 rows) — the direct fact path, already judged 150/150 with 0 errors.
- Questions, labels and gold evidence: `eval/mvp3_dev.jsonl`.
- Manuals: `corpus_v3/src/<doc_id>.md` (page markers inside); PDFs under `驅動器手冊/` when the markdown is unclear (`pdftotext -f N -l N`).

## What to judge
Every g2i row whose status or claims differ from the int4 reference row of the same id (about 43 rows; compute the list yourself and write the rule you used at the top of your output's sidecar notes), and in any case all rows routed to `reasoning` (16) and `selection` (5). Rows identical in status and claims to the reference keep the reference verdict; list their count only.

For each judged row, check every stated value, cause, setting, model mapping and cited page against the manual page itself, not against the reference reply. A reasoning-route reply may add "手冊依據", advice or inference lines: judge those too — an invented fact, a rule applied to the wrong alarm or product, or a cited page that does not contain the claim is a factual error; advice clearly marked as a possibility is not.

## Output
Write one JSON line per judged row to the output path given in your task message:
`{"id", "route", "ref_status", "status", "verdict": "correct|partial|wrong|no_answer_ok|no_answer_bad", "factual_error": true|false, "fe_type": "manual_fact|model_mapping|routing|principle|inference_as_fact|wrong_page|none", "strict_score": "pass|fail", "nov05_score": "pass|fail", "why": "<= 40 words, with doc and page"}`
- `strict_score`: the `mvp4_score.py` rule (answering a CLARIFY or ABSTAIN question fails).
- `nov05_score`: the operator's 2026-11-05 behaviour rule — when no product is named and the reply names the product it inferred and is correct for that product, it counts as answered; everything else as strict.
Then a short summary as your final message (under 250 words): rows judged; counts by verdict; factual errors with ids and one line each; strict vs nov05 totals for dev150 (answered, errors) next to the reference 150/150, 0; rows where you were unsure and why.
