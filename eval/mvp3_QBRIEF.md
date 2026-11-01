# MVP3 question writing brief (decision 22.6)

You write test questions for Dexmart's internal customer-support RAG. Customer-support staff and engineers will ask
the system questions about Dexmart motor drives; your questions measure whether it answers correctly with the right
page. Half of all questions are sealed for a final blind test, so write every question as if nobody will fix it later.

## Inputs (read only these)

- `/data/Dexmart/rag/corpus_v3/src/<doc_id>.md`: the cleaned manuals. `<!-- page N -->` starts PDF page N. A fig block
  (`<!-- fig ... -->` ... `<!-- /fig -->`) holds a figure's caption and extracted values; it is part of its page.
- `/data/Dexmart/rag/corpus_v3/docs.json`: doc_id -> language, pages, product_id.
- `/data/Dexmart/rag/corpus_v3/product_registry.json`: product aliases (names printed in the manuals).
- `/data/Dexmart/rag/corpus_v3/CONFIRM.md`: items engineering has not confirmed yet.
- `/data/Dexmart/rag/eval/mvp3_plan.json`: your counts.
- `/data/Dexmart/rag/eval/check_mvp_questions.py`: the checker (run it; do not edit it).

Never open: anything else under `/data/Dexmart/rag/eval/` (old question sets, results), `reviews/`, `index*/`,
`/data/Dexmart/chat-bot`, any other job directory under `/data/mvp3-sealed/`, or any directory with "sealed" or
"holdout" in its name other than your own working directory. Do not search the web. Write only in your working directory.

## Output

`questions.jsonl` in your working directory, one JSON object per line, exactly these keys:

```
{"id": "q3b1-001", "lang": "zh", "question": "...", "product": "dev", "category": "value", "expected_gate": "PASS",
 "answer_key": "...", "evidence": [{"doc_id": "dev-um-zh", "page": 12, "text": "..."}], "conflict": null,
 "abstain_terms": [], "notes": "..."}
```

- `id`: `q3<batch>-NNN`, numbered from 001 in your batch.
- `lang`: `zh` (Traditional Chinese) or `en`.
- `category` -> `expected_gate`: value/meaning/setup -> PASS, clarify -> CLARIFY, abstain -> ABSTAIN.
  - value: a number, limit, range, setting value, pin, size, code (about 60 %).
  - meaning: what an LED pattern, alarm, error code, signal, switch, parameter or object means or does (about 25 %).
  - setup: a short how-to (which parameter / object / switch to set, wiring step, order of steps) (about 15 %).
- `product`: a product_id from docs.json (`canopen`, `cia402` and `omx` count as product ids); null only for clarify.
- `answer_key`: the correct answer in one short sentence or phrase, in the question's language, with units.
- `evidence`: 1-3 items `{doc_id, page, text}`. `text` is copied verbatim from that page (at least 8 characters, keep the
  manual's spelling, case and symbols; table rows: copy cell text, the checker treats `|` and `<br>` as spaces). Pick the
  shortest snippet that holds the answer. The page is the PDF page of the `<!-- page N -->` marker above the snippet.
- `conflict`: null, or a CONFIRM section 3 id (see below).
- `abstain_terms`: `[]` except for abstain questions.
- `notes`: one short line (what is asked, which section); for abstain, what you searched.

## Your batch

Your batch id and docs are given in the task line. Take the counts from `mvp3_plan.json` -> `batches.<batch>`:
`docs` = answerable questions whose FIRST evidence item is from that doc; `categories` = per-language category counts
for the whole batch; `conflict_tagged` = how many of your value questions are conflict-tagged. Write each answerable
question in the language of its first evidence doc. Match the counts exactly.

Batch `b7` writes no answerable questions: it writes `b7.clarify` and `b7.abstain` from `mvp3_plan.json` over all 27 docs.

## How to write questions

1. Customer voice. Write the way a customer types to support, not the way the manual reads:
   - zh: 口語、簡短，可有錯字、注音文、全半形混用、型號寫法不一（"ev驅動器"、"EVDR N045"、"bvp那顆"）。
   - en: plain, informal, sometimes non-native English, model names written loosely ("the DEV drive", "bvpc f190").
   - Do not copy the manual's sentence; say it in your own words. Do not quote section numbers or page numbers.
2. Answerable questions name the product (any alias or a loose spelling of one) so the product is clear. Protocol
   manuals: name CANopen, CiA 402 or MIT mode, or the drive the passage is about.
3. One fact per question, answerable from the evidence alone without calculation. Spread questions over the whole
   document (early, middle, late pages; tables, prose, figures). About 1 in 10 answerable questions should use a fig
   block as evidence (a dimension, a pin, a wiring point, a waveform time).
4. Do not build a question whose answer is a `[待確認]` item (CONFIRM.md section 1) or a section 2 item ("PDF 疑似錯誤但照印").
5. Conflict-tagged questions (decision 22.4: when zh and en values differ, both values are listed). Run
   `python3 /data/Dexmart/rag/eval/check_mvp_questions.py --list-conflicts` and pick ids for your product's pairs.
   Set `conflict` to the id, category value, evidence on the zh page AND on the en page of that row, and an
   `answer_key` that lists both values, e.g. "中文版：最多 32 個；英文版：最多 16 個（手冊前後不一致，請洽工程部）".
6. clarify (b7): the question names no product, and the answer differs between products. Evidence from at least two
   products showing the different answers; `answer_key` = "需反問產品型號" plus each product's answer.
7. abstain (b7): the question names one product and asks something a customer could plausibly ask that none of that
   product's manuals (both languages) answer: lifetime, price, certification not printed, a feature not mentioned.
   `abstain_terms`: at least 2 search terms (zh and en forms of the key words) that appear in none of that product's
   docs; the checker counts hits. `evidence` stays `[]`. Spread abstain questions over at least 8 products.
8. No two questions ask the same thing. Use plausible wording, no trick questions, no yes/no questions whose answer is
   only "yes".

## Check, then finish

Run `python3 /data/Dexmart/rag/eval/check_mvp_questions.py questions.jsonl` and fix every problem until the last line
says PASS and your counts match the plan (count them yourself). Then write `final.md` with only: the batch id, the
number of questions per (lang, category), the conflict ids used, and the checker's last line. Do not repeat question
text in `final.md`.
