# Flow-1 sealed set, scenario part: question writing brief (2026-11-11)

You write test questions for Dexmart's internal customer-support system (motor drives and joint modules; staff and
engineers type questions, the system answers from the manuals with the page, asks back, or hands the question to a
person). These questions are sealed for a final blind test: nobody will fix them later, and the project lead will
only count lines and ids. Write every question as a real customer or field engineer would type it.

## Inputs (read only these)

- `/data/Dexmart/rag/corpus_v3/src/<doc_id>.md`: the cleaned manuals. `<!-- page N -->` starts PDF page N. A fig block
  (`<!-- fig ... -->` … `<!-- /fig -->`) is part of its page.
- `/data/Dexmart/rag/corpus_v3/docs.json` (doc_id → language, pages, product_id) and
  `/data/Dexmart/rag/corpus_v3/product_registry.json` (product names as printed).
- `/data/Dexmart/rag/corpus_v3/CONFIRM.md`: items engineering has not confirmed. Do not build a question whose answer
  is one of them.
- The specification sheets among the manuals (doc ids ending in `-ss`) for the selection and sizing questions.

Never open: anything under `/data/Dexmart/rag/eval/`, `/data/Dexmart/rag/reviews/`, `/data/Dexmart/rag/gpu_job/`,
`/data/Dexmart/rag/docs/`, `/data/Dexmart/rag/llm1_prompts/`, `/data/Dexmart/rag/index*/`, any Python source of the
system, anything under `/data/Dexmart/rag-flow1/` other than this file, `/data/Dexmart/rag-post/`,
`/data/Dexmart/chat-bot`, or any directory with "sealed" or "holdout" in its name other than your own working
directory. Do not search the web. Write only in your working directory.

## Output

`questions.jsonl` in your working directory (given in the task line), one JSON object per line, exactly these keys:

```
{"id": "f1s-a-001", "type": "selection", "lang": "zh", "question": "...", "products": [], "expected": "...",
 "gold": [{"doc_id": "oms1-ss", "page": 2, "quote": "..."}], "absent_terms": [], "notes": "..."}
```

- `id`: `f1s-<part>-NNN`, numbered from 001 in your part (`a` or `b`, given in the task line).
- `type`: one of the types below. `lang`: `zh` (Traditional Chinese) or `en`; about 70 % zh.
- `products`: the product ids (from docs.json) the question names; `[]` when it names none.
- `expected`: one or two sentences: the correct answer, or the correct behaviour ("ask which product", "say the
  manuals do not cover it and hand off to engineering", "hand off to sales"), with the values and units a judge
  needs to check a reply.
- `gold`: the manual lines that prove `expected`: `{doc_id, page, quote}`, the quote copied verbatim from that page
  (at least 8 characters; table rows: copy the cell text). `[]` only where the type says so.
- `absent_terms`: `[]` except for type `no_data`.
- `notes`: one short line (what is asked, which section or table; for `no_data`, what you searched).

Check every quote yourself against the page before you finish (a script that finds each quote on its page after
collapsing whitespace, `|` and `<br>` is enough), and count your lines per type and language.

## Types and counts

Part `a` (55 questions):
- `selection` 15 — the customer states a requirement on a specification-table field (supply voltage, rated power,
  rated or peak current, operating or storage temperature, IP rating, feedback type, communication interface) and
  asks which model or models meet it, or whether any does. **The question names no product and no series** (at
  most a product family the whole sheet covers is fine in 3 of them). About 4 of the 15 have the true answer "no
  listed model meets it". `gold`: the specification rows that decide it. `expected` lists the models.
- `sizing` 5 — a load mass and an arm length or distance from the joint are given for a named model, and the
  customer asks for the static load torque, whether the model holds it, or (in 2 of them) whether you can approve
  it. `expected`: the torque in N·m (mass × 9.80665 × arm), the model's rated torque from its sheet, and "approval
  stays with engineering". `gold`: the rated-torque line.
- `clarify` 15 — the question names no product and the answer differs between products (a value, an alarm
  number's meaning, a pin, a default). `expected`: "ask which product", plus each product's answer. `gold`: lines
  from at least two products showing the different answers. Not selection questions: they ask for one fact.
- `business` 10 — price, quotation, lead time, delivery date, warranty terms, samples, stock, purchasing; some name
  a product, some also ask one technical fact in the same message (3 of the 10; then `gold` holds that fact's line
  and `expected` says "state the fact and hand the commercial part to sales"). Otherwise `gold` is `[]`.
- `handoff` 10 — requests only a person can settle whatever the manuals say: a guarantee or commitment, a
  compatibility or certification statement, a test report, a customisation, a repair or return, a safety approval.
  Name a product. `gold` is `[]` unless a manual line is related (then include it); `expected`: "hand off to
  engineering", plus any printed fact that is related.

Part `b` (60 questions):
- `alarm` 20 — a named product (model code or series) shows an alarm number or an LED blink count in a site
  situation; the customer asks what it means, what causes it, what to check first, or how to clear it. Use alarms
  and blink codes spread over at least 6 products; include reset conditions and "cannot be cleared by" cases.
  `gold`: the alarm-table row and any line about clearing it.
- `reasoning` 20 — a named product in a described situation whose answer needs one or two manual facts put
  together: I/O signal or stop-mode behaviour, protection trigger conditions, protocol behaviour (Modbus, RS-485,
  CANopen, MIT mode), parameter interplay. Field-engineer style (symptom, what was already tried, what to check).
  Answerable from 1–2 pages. `gold`: those lines.
- `no_data` 20 — a named product and a plausible question that none of that product's manuals (both languages)
  answer: lifetime, replacement interval, a feature not mentioned, a software tool not named, a mechanical limit
  not printed, an environment rating not given. `gold` is `[]`; `absent_terms`: at least 2 search terms (zh and en
  forms) that appear in none of that product's docs — check with grep. Spread over at least 8 products. Half of
  them are told as a site situation, not as a bare lookup.

## How to write

1. Customer voice: zh 口語、簡短，型號寫法不一（"ev驅動器"、"bvp那顆"）；en plain, informal, sometimes non-native.
   Do not copy the manual's sentence and do not mention section or page numbers.
2. One thing per question unless the type says otherwise. No two questions ask the same thing. No trick questions.
3. Spread over the whole product range (afs, bvp, canopen, cia402, dev, ev, lc1, m1, oms1, oms2, omx, rms1 where the
   type fits) and over early, middle and late pages.
4. Every stated value in `expected` is on the cited page; where the zh and en manuals differ on it, pick another fact.

## Finish

Write `final.md` in your working directory with only: the part, the number of questions per (type, lang), the number
of products used per type, and the result of your quote check. Your final message: the same counts and the file
path. Never repeat question text in `final.md` or in the final message.
