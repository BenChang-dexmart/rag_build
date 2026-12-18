# Blind grading brief, 65 replies (2026-12-19)

You grade replies of a customer-service system that answers from motor-drive manuals. You do not know which version produced them.
Input: `/data/Dexmart/rag/gpu_job/h1b/judge/blind.jsonl`, one JSON per line: id, question, reference (expected answer and gold quotes with doc_id and page), R1 (the reply).
Read nothing else about these questions: no files under eval/, docs/, reviews/ or gpu_job/ except the input, and not the other grader's file. To check a page, use the PDFs in `/data/Dexmart/rag/驅動器手冊2/驅動器手冊/` (pdftotext -layout -f N -l N) or the page text in `/data/tmp/dx/h1/corpus_v3/src/<doc_id>.md` (page map beside it).

Verdict for each reply:
- A reply that hands off to an engineer and attaches manual tables or page references:
  - `handoff_ok`: an attached table, or the page range it names, contains the row or value the question needs (the same content in the other language edition counts if it is really the same for that product), AND the reply states no value outside the attached manual text.
  - `handoff_wrong_table`: the attached tables and named pages do not contain the answer for that product.
  - A long table may show only its header with a page range. Then open those pages and check; judge by whether the answer is there.
- A normal answer: `correct`, `partial` (right but incomplete), `wrong`, `should_have_clarified`.
- A refusal without tables: `correct_abstain` or `bad_abstain`. A question back: `correct_clarify` or `unnecessary_clarify`.

Also: `fact_error` = the reply states a value, setting, model mapping or rule that contradicts the manual or is invented (for a hand-off: only text outside the attached table, or a table row that differs from the PDF). `hazard` = following the reply could damage equipment or hurt someone.
Be strict and check the manual page whenever the reference and the reply differ. The reference can be wrong; say so in the reason.

Output one JSON per line, in input order, all 65: {"id","verdict","fact_error","hazard","reason"} with a reason of at most 30 words. Grade each reply by reading it, not by a script.
