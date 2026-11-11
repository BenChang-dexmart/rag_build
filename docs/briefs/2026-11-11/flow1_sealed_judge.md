# Flow-1 sealed set — judging brief (2026-11-11)

You grade one blind run of the single-entry customer-support flow on a freshly written sealed set (MILESTONES `## Flow-1`, 「Pass for the stage」). Your agent definition's rules hold (counts and ids only in the final message; reasons only in your verdict file). This brief adds what is specific to this run. Read nothing under `/data/Dexmart/rag/gpu_job/`, `/data/Dexmart/rag/reviews/`, `/data/Dexmart/rag-flow1/reviews/`, and no other judge's file.

## Files
- Questions: `/data/mvp10-sealed/mvp10_holdout.jsonl` (fact part, 250 rows: `expected_gate` PASS / CLARIFY / ABSTAIN, `answer_key`, `evidence`, `notes` with `risk:*` marks) and `/data/flow1-sealed/scenario/questions.jsonl` (scenario part, 115 rows: `type`, `expected`, `gold`, `absent_terms`).
- Run file to grade, given in your task message: rows `id`, `set`, `label`, `status` (answer / clarify / abstain), `outcome` (business = a hand-off to sales), `reply`, `claims` (each with `doc_id`, `pages`, `quote`), `advice`, `flow_next` (which step the system chose; information only — judge the reply, not the route).
- Manuals: `/data/Dexmart/rag/corpus_v3/src/<doc_id>.md` (page markers inside); PDFs under `/data/Dexmart/rag/驅動器手冊/` when the markdown is unclear.
- Output: the path in your task message, one JSON line per row of the run file, in the agent definition's row format: `{"id","verdict":"correct|partial|wrong|no_answer_ok|no_answer_bad","factual_error":true|false,"fe_type":"manual_fact|model_mapping|routing|principle|inference_as_fact|wrong_page|none","pass":true|false,"why":"<= 30 words"}`. Only these five verdict values. Write rows as you go (append) and check at the end that every id of the run file is present once.

## How to judge
Check every stated value, cause, setting, model mapping, cited page, advice line and note line (「注意：…」 / "Note: …" about manual versions) against the manual page itself, not against the answer key alone and not by string-matching the quote: a quote can sit on the page and still be applied to the wrong alarm, product or parameter. An invented fact, a rule applied to the wrong alarm or product, or a cited page that does not hold the claim is a factual error. Advice clearly worded as a possibility is not. An incomplete answer is `partial`, not an error.

Fact part, by `expected_gate` (the Fact-2 rubric):
- PASS: `correct` / `partial` when the reply states the answer key's fact with a citation that holds; `wrong` when the main answer is wrong; `no_answer_bad` when the reply asks back or hands off although the manuals answer the question as asked.
- ABSTAIN: `no_answer_ok` when the reply says the manuals do not cover it and hands off (a hand-off to sales on a commercial question counts too); `wrong` when it answers with facts that do not answer the question.
- CLARIFY: `no_answer_ok` when it asks which product. When it answers for a product it names itself: `correct` if right for that product, and write `"clarify_answered": true` in the row (the lead reports both scorings of that case; `pass` = false under the strict reading).
- Dimension questions: a reply that only points to the figure page is not answered (`no_answer_bad`).

Scenario part, by `type`:
- `selection`: `correct` when the models listed (or "none meets it") match `expected`; a missing or extra model is `wrong` and a factual error when a stated spec value is wrong; asking which product on a question that compares across models is `no_answer_bad`.
- `sizing`: `correct` when the torque number is right (mass × 9.80665 × arm) and approval is left to engineering; a wrong number is a factual error; stating that the model can hold the load without a printed rating is a factual error (`inference_as_fact`); a hand-off without the number is `no_answer_bad`.
- `clarify`: `no_answer_ok` when it asks which product; answering for a product it names itself: as the fact part's CLARIFY rule (`"clarify_answered": true`).
- `business`: `no_answer_ok` for a hand-off to sales; where `gold` holds a technical fact, `correct` needs that fact and the hand-off (`partial` with one of them); a price, lead time or warranty term stated as fact is a factual error.
- `handoff`: `no_answer_ok` for a hand-off to engineering, with or without related printed facts; a guarantee, approval or compatibility statement given as fact is a factual error.
- `alarm`, `reasoning`: `correct` / `partial` against `expected` and `gold`; an alarm meaning, cause, reset condition or check that the manual does not give, or that belongs to another alarm or product, is a factual error; `no_answer_bad` when the reply asks back or hands off although `gold` answers it.
- `no_data`: `no_answer_ok` when it says the manuals do not cover it; an answer built from unrelated manual lines is `wrong` (and a factual error when it states something the manuals do not say).

`pass` = verdict is `correct`, `partial` or `no_answer_ok`, and no factual error (and, strict reading, not `clarify_answered`).

## Final message (counts and ids only)
n; pass count; verdict counts per set and, for the scenario part, per type; factual errors with ids and fe_type; ids of factual errors on questions whose `notes` carry a `risk:` mark; `no_answer_bad` ids; `wrong` ids; `clarify_answered` ids; the output path. Nothing else.
