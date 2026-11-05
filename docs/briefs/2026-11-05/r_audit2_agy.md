# agy task: Graph-R audit — re-check 45 item-1 relation edges against the PDF page images (write only the file named below)

Repo /data/Dexmart/rag. Spec docs/MILESTONES.md "## Graph-R" pass criterion b: stratified audit of ~100 edges of the new relation types, error rate ≤ 2 %. You are a different model family from the extractor (Codex).
Never read /data/*-sealed, eval/reason1/sheet_dev.jsonl, eval/reason1/ai_dev.jsonl, eval/graph1/holdout_g1.jsonl.

Input: eval/graph1/r_audit2_sample.jsonl (45 lines: re-audit after the maps_to/assigned_by/depends_on fix: i, doc_id, page, rel, fact, product, text, quote). The PDF for each doc_id is listed in corpus_v3/docs.json (paths relative to corpus_v3/). Render or open that PDF page (1-based PDF page) and look at the page image, not only extracted text. For tables spanning pages, look at the neighbouring page too.

Relation meanings: bit_meaning = bit N of a parameter/object means X; may_indicate = blink/alarm/symptom may indicate cause; check = for symptom, check/do X; effective_when = parameter only takes effect when another parameter has given values; combined_with = parameter must be used together with another; maps_to = protocol object corresponds to parameter; depends_on / mentions = parameter description refers to another parameter; assigned_by = signal assigned by parameter; has_model = product family includes model.

For each line decide:
- ok: page shows the quote (or the same table row) and the edge's fact/text says exactly what the page says (same bit number, parameter id, object index, value set, cause, remedy, product).
- wrong_fact: page is right but fact/text misstates it (wrong bit, wrong parameter, wrong values, cause paired with wrong symptom, relation the page does not state, wrong product).
- wrong_page: quoted content is not on that page.
- unclear: page image cannot settle it.

Write eval/graph1/r_audit2_agy.jsonl, one line per input in order: {"i":n,"rel":"<rel>","verdict":"ok|wrong_fact|wrong_page|unclear","pdf_says":"<short: what the page shows>","note":"<short>"}.
Final message: counts per verdict, counts per rel of non-ok, and the i of every non-ok line.
