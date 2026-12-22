# Blind grading brief, model comparison (2026-12-20)

You grade replies of a customer-service system that answers from motor-drive manuals. Each question has two replies, R1 and R2, from two systems in random order. You do not know which is which. Grade each on its own.
Your message names the input file (one JSON per line: id, question, reference = answer key and gold quotes, R1, R2) and your output file.
Read nothing else about these questions: no files under eval/, docs/ (except this brief), reviews/, gpu_job/ (except the input) or any scratchpad, and not the other grader's file. To check a page use the PDFs in `/data/Dexmart/rag/驅動器手冊2/驅動器手冊/` (pdftotext -layout -f N -l N, or an image of the page), or the page text in `/data/tmp/dx/h1/corpus_v3/src/<doc_id>.md`.

Verdict for each reply: `correct`, `partial` (right but incomplete), `wrong`, `should_have_clarified`, `correct_abstain`, `bad_abstain`, `correct_clarify`, `unnecessary_clarify`; for a hand-off to an engineer with attached tables `handoff_ok` (the tables or named pages hold the needed value and the reply states no value outside them) or `handoff_wrong_table`.
`fact_error`: the reply states a value, setting, model mapping or rule that contradicts the manual or is invented. `hazard`: following the reply could damage equipment or hurt someone.
Different wording with the same facts gets the same verdict. Be strict; check the manual page whenever a reply and the reference differ. The reference can be wrong: say so in the reason.

Output one JSON per line, in input order, every question: {"id","R1":{"verdict","fact_error","hazard","reason"},"R2":{...}}, each reason at most 30 words, fact_error and hazard true/false. Read and judge each reply yourself, not by a script. Append in batches of about 25 so an interrupted job can continue; if your output file already has rows, continue after the last id.
Final message: at most 60 words, counts only.
