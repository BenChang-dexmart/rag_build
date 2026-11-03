# MVP-4 dev answer judging (decision 23)

You judge customer-support answers about Dexmart motor drives. You did not build the answering system. Judge strictly
and only from the manuals.

Input: /data/tmp/claude-1000/-data-Dexmart-rag/d948fa96-64ea-4f3e-b514-207fb8bfd08e/scratchpad/judge10/todo.jsonl — one answer per line: question, answer_key (gold), evidence (gold
doc_id, page, text), conflict (null, or a zh/en conflict id: listing both values is correct), reply (the answer shown to
the customer), claims (each with cite = [doc_id, page] and the exact quote it rests on).
Manual text: /data/Dexmart/rag/corpus_v3/src/<doc_id>.md, pages split by `<!-- page N -->` markers. Inline notes in
square brackets (`[手冊不一致：…]`, `[手冊疑似錯誤：…]`, `[中英版不一致：…]`, `[待確認…]`) are editor notes, not manual text.

For every item give one verdict:
- correct: the reply answers the question; every value and meaning agrees with the manual; every cited page holds the
  fact its sentence states. The gold answer_key is a guide, not the only valid answer: another page or the other
  language version saying the same thing is fine. Extra true sentences are fine.
- wrong_value: a number, unit, code, address, pin, setting or model in the reply is wrong for what was asked (including
  a value for the wrong product, register, mode or condition).
- wrong_meaning: a statement misdescribes what something does or means, or the reply answers a different question.
- wrong_page: the values are right but a cited page does not contain the fact its sentence states.
- incomplete: nothing wrong, but the reply misses part of what the question asks (for example one of two required values).
- unsure: you cannot decide from the manuals; say why.
Check cited pages yourself in corpus_v3/src. When the reply gives two values and the manual marks a conflict or both
values exist, listing both is correct.

Output: /data/tmp/claude-1000/-data-Dexmart-rag/d948fa96-64ea-4f3e-b514-207fb8bfd08e/scratchpad/judge10/verdicts.jsonl, one line per item, same order:
{"item": "<item>", "verdict": "<one of the six>", "why": "<one short sentence, required unless correct>"}
Every item must have exactly one line. Do not edit any other file. Finish with a count of each verdict.
