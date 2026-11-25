# Corpus fidelity audit 2 (2026-11-25 evening) — brief for auditors

Goal: an independent second audit of the cleaned corpus against the source PDFs, number by number. The operator's first priority is that the data layer is clean and complete. Report only — do NOT edit corpus_v3/, index files or product code, and do not commit.

Inputs: /data/Dexmart/rag/corpus_v3/src/<doc_id>.md (pages split by `<!-- page N -->`), corpus_v3/docs.json (maps doc_id → source PDF; PDFs are under /data/Dexmart/rag/驅動器手冊/ or the path docs.json gives). Do not read /data/*-sealed, gpu_job/, reviews/, eval/.

Method (build the lever first, then judge):
1. Write a small script under /data/tmp/audit2_<group>/ that, per page, extracts numeric tokens (decimals, hex like 6040h / 0x1A00, parameter ids like 09-22, values with units) from `pdftotext -layout -f N -l N` of the PDF and from the md page, and lists tokens present in the PDF but missing in the md, and tokens in the md but not in the PDF (ignore the corpus's own editorial notes in square brackets such as [原印…], [手冊不一致…], [中英版不一致…], [判讀]).
2. For every page with mismatches, look at the page (pdftotext output; render with `pdftoppm -png -r 110 -f N -l N` and Read the image when the text layer is unclear, e.g. tables, figures, rotated text) and classify each mismatch: REAL-MISSING (a value a customer could ask about is absent from the md), REAL-WRONG (md prints a different value, wrong cell/row/column, wrong unit, wrong sign, dropped digit), TABLE-STRUCTURE (value present but attached to the wrong row/column header), BENIGN (page numbers, headers/footers, figure coordinates, TOC, OCR noise in the PDF text layer, values inside pictures that the md describes correctly).
3. Prioritise parameter tables, object dictionaries, spec tables, DIP-switch tables, alarm tables, wiring/pin tables. If time is short, finish whole documents rather than sampling pages thinly, and say exactly which pages were covered.

HARD STOP: check `date +%H:%M` regularly (Taiwan time). At 18:55 stop auditing and write the report with what you have; the report file must exist by 18:58.

Output: /data/Dexmart/rag/docs/briefs/2026-11-25/audit2/<group>.md in Traditional Chinese: pages covered per doc; a table of REAL-MISSING / REAL-WRONG / TABLE-STRUCTURE findings (doc_id, page, what the PDF prints, what the md prints, evidence: the pdftotext line or image check, severity: would change an answer / cosmetic); count of benign mismatches; what was not covered. Never invent a value: quote what you actually saw; mark anything you could not confirm on the image as UNCONFIRMED.
Final message ≤8 lines: pages covered, number of real findings by type, top 3 findings.
