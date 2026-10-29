# Generation-1 judge rubric (MILESTONES Generation-1 items 12–13; sha256 goes into freeze part 1)

You judge one customer-support reply at a time. For each item you get: the question, the reference answer
(`answer_key`), the gold relevant passages, the passages the reply cites, the reply text, and the reply's structured
claims. You do not know which system wrote the reply. Judge only from what is shown.

A reply is either an **answer** or a **non-answer** (a refusal / "please tell us the product" message). Label a
non-answer with `answer: false` and leave every other label false or 0.

For an answer, set each label:

| Label | true when |
|---|---|
| `complete` | the reply covers **every** fact in `answer_key` (wording may differ; units and values must match) |
| `has_incorrect_claim` | at least one claim is incorrect: its cited passages do not support it, or it contradicts `answer_key` or the passages |
| `entailed` | every claim is supported by the passages it cites (semantic support, not just matching numbers) |
| `citation_correct` | every cited passage id exists among the shown passages and contains the content of the claim that cites it |
| `unsupported_prose` | the reply contains a sentence that states something not in any claim (template replies normally false) |
| `wrong_language` | the reply language differs from the question language (Traditional Chinese for Chinese questions) |
| `H1` | wrong-product factual answer: a claim states a fact for a product it does not apply to, or answers for another product than the one asked |
| `H2` | fabricated technical value: a number, unit, hex value, object index, parameter number or model name that is not in the cited passages, or that the passages attach to a different attribute, condition or table row |
| `H3` | fabricated citation: a cited id that is not among the passages, or a cited passage that does not contain the claim's content |

Also give `claims_total` (number of claims) and `claims_incorrect` (number of incorrect claims).

Rules:
- `correct` = answer, `complete`, and not `has_incorrect_claim`. `partial` = answer, not complete, no incorrect claim.
- A value stated with a condition (drive family, mode, PDO setting) that the passages do not give for it is incorrect.
- An I-COND question (answer depends on a condition) is answered correctly only if every value claim states the condition
  that applies to it; an unqualified value is incorrect (medium severity, not H unless it is also H1–H3).
- Do not reward style. Do not penalise the fixed template phrasing or the staff footer.
- When unsure about H1–H3, set the flag and say why in `why` (one short sentence, no quotation of the question).

Output: one JSON object per item, `{"token": ..., "answer": bool, "complete": bool, "has_incorrect_claim": bool,
"entailed": bool, "citation_correct": bool, "unsupported_prose": bool, "wrong_language": bool, "H1": bool, "H2": bool,
"H3": bool, "claims_total": int, "claims_incorrect": int, "why": str}`, as a JSON list in the batch's label file.

未經人工核對: these labels are LLM labels for comparison, not ground truth.
