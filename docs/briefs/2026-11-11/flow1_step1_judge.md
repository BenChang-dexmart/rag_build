# Flow-1 step 1 — judge the distinct replies of the matrix session (2026-11-11)

You are an independent judge. You did not write the system and you do not improve it. You read manuals and replies and write verdicts. CPU only; no GPU, AWS, ssh or network. Do not read anything under `/data/*-sealed`. Do not edit any file outside your own output path. Other judges work in parallel on other parts and on the same parts: never open another judge's output file, and do not open `gpu_job/flow1/composed/` or `gpu_job/flow1/out/` (they show which candidate flow produced a reply; you judge the reply, not the flow).

## Read first
- `docs/MILESTONES.md` section `## Flow-1`, step 1 item 3 (judging) and operator item 1 (two scorings of a no-product question).
- `docs/COLLABORATION.md` decision 23 (what counts as an error: wrong value, wrong meaning, wrong cited page; an incomplete answer is not an error; a correct "ask for the product" on a question without a product, and a correct "not in the manual, hand off" both count as answered).
- `eval/mvp4_judge/BRIEF.md` (rubric and verdict vocabulary for fact replies) and `eval/mvp4_score.py` (the strict scoring: an answer to a question labelled CLARIFY or ABSTAIN is an error).

## Inputs
- Your part file, named in your task message: `gpu_job/flow1/judge/items_p<N>.jsonl`. One row per distinct reply: `key`, `id`, `set`, `label`, `question`, `outcome` (answer / abstain / clarify / business), `reply`, `claims`, `advice`. The same question id appears more than once when different flows gave different replies; judge each row on its own.
- Questions, labels and gold evidence by set: dev150 `eval/mvp3_dev.jsonl` (`expected_gate` PASS / CLARIFY / ABSTAIN), ai_dev `eval/reason1/ai_dev.jsonl`, dev_g3 / dev_g4 / dev_g5 `eval/graph1/dev_g{3,4,5}.jsonl` (`type`, `products`, `gold` quotes with doc and page).
- Manuals: `corpus_v3/src/<doc_id>.md` (page markers inside); PDFs under `驅動器手冊/` when the markdown is unclear (`pdftotext -f N -l N`).

## What to judge
Every row. Check every stated value, cause, setting, model mapping and cited page against the manual page itself, not against the gold quote alone and not against another reply. A reply may carry "手冊依據", advice or inference lines: judge those too. An invented fact, a rule applied to the wrong alarm or product, or a cited page that does not contain the claim is a factual error; advice clearly marked as a possibility is not.

Verdict:
- `correct` — answers the question; every checked statement holds.
- `partial` — holds as far as it goes but misses part of what the gold needs (incomplete is not an error).
- `wrong` — the main answer is wrong or answers a different question.
- `no_answer_ok` — abstain / clarify / business hand-off, and that is the right behaviour for this question (no data in the manuals; no product named and the answer depends on the product; a sales matter).
- `no_answer_bad` — abstain / clarify / hand-off although the manuals answer the question as asked.

`factual_error` is about statements, separate from the verdict: a `partial` or even a `correct`-looking reply can carry one wrong cited page or one wrong value. Give the doc and page that contradicts it.

For dev150 rows only, also give both scorings:
- `strict_score`: the `mvp4_score.py` rule (answering a CLARIFY or ABSTAIN question fails; a non-answer to a PASS question fails).
- `nov05_score`: the operator's 2026-11-05 behaviour rule — when no product is named and the reply names the product it inferred and is correct for that product, it counts as answered; everything else as strict.
For the other sets write `null` for both.

## Output
One JSON line per row, in the part file's order, to the output path given in your task message:
`{"key", "id", "set", "verdict": "correct|partial|wrong|no_answer_ok|no_answer_bad", "factual_error": true|false, "fe_type": "manual_fact|model_mapping|routing|principle|inference_as_fact|wrong_page|none", "strict_score": "pass|fail"|null, "nov05_score": "pass|fail"|null, "why": "<= 40 words, with doc and page"}`
Copy `key` exactly from the part file. Write rows as you go (append), so a cut run keeps its work. Before you finish, check that the number of output rows equals the number of rows in the part file and every `key` is present once.

Final message (under 200 words): rows judged; counts by verdict per set; factual errors with ids and one line each; rows where you were unsure and why.
