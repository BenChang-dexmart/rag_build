# Milestones — approved requirements

Source of truth for `rag-reviewer`. Read `docs/PROJECT_CONTEXT.md` first for principles and approved decisions. Each entry records what the operator approved, in the operator's terms. Implementers update this file only when the operator approves a change, and note the date.

Global constraints (2026-10-20):

- No Anthropic API key. No LLM API, Anthropic SDK, embedding, vector DB, reranker, LangChain, LangGraph until the operator lifts this.
- Pure stdlib Python; no new dependencies.
- Customers never receive source files; documents are used only to answer.
- Byte-for-byte reproducible outputs.
- Long-term target architecture: query pipeline stages 0–11 (request context → evidence gate). Stages are added one milestone at a time; each must be measurable on the benchmark.

## M1-ING — Repository skeleton + ingestion (PASSED 2026-10-20)

Deliverables: `corpus.json`, `ingest.py`, `test_rag.py`, `README.md`, `.gitignore`, `index/chunks.jsonl`.

1. `corpus.json` is configuration; `ingest.py` never writes it. `doc_id` = logical document; `(doc_id, version)` = revision; explicit `is_current` / `enabled`; no lexical version sorting.
2. Manifest validation fails fast for active revisions: `documents` is a list; required fields present; `(doc_id, version)` unique; at most one active revision per `doc_id`; supported format; every non-glob path exists; globs resolve to ≥1 file; one physical path may not belong to two active revisions. Same sha256 at different paths is only a warning. Disabled revisions may be skipped.
3. Conservative cleaning only: `<!-- image -->` (and equivalent placeholders), known repeated headers (keep first occurrence, drop later identical ones, count them), known TOC artifacts, whitespace normalization. Never drop a line for being short. Technical values (`15A`, `45A`, `24VDC`, `CANopen`, `3009h`, `E07`, `UVW`) survive.
4. Canonical text is NFC (not NFKC). Cleaned debug output at `index/cleaned/{doc_id}/{version}/…`, never overwriting other revisions.
5. Sections from `## ` headings; atomic source blocks (paragraph / table) with deterministic block IDs; chunks are composed of blocks.
6. Hard size limit applies to every block type and to every emitted chunk, counting heading + overlap block + new blocks. Oversized tables split by rows with the header repeated. Oversized paragraphs use a deterministic fallback. An individually oversized table row is not cut into windows that pretend to be valid rows; a marked fallback is used. Derived blocks keep `parent_block_id` lineage visible in chunk output.
7. Chunk ID `{doc_id}:{version}:s{section_index}:c{chunk_index}`; human-readable section title stored separately.
8. `source_path` / `source_sha256` are per physical markdown file (for section-file formats, the actual section file).
9. No removal of chunks because text hashes match: duplicate content is a warning, provenance kept. Only accidental duplicate ingestion of the same physical source is prevented.
10. Deterministic manifest traversal, source sorting, section/chunk order, JSON serialization, Unicode/newline handling.
11. Tests: cleaning preserves technical values; every source block appears in ≥1 chunk; tables keep header and rows; chunk IDs deterministic; identical `chunks.jsonl` across runs.

Amendment (2026-10-20, non-blocking):

12. Preamble identity explicit: `section_key="preamble"`, `section_title` null/empty; no fabricated semantic titles. Ground truth uses `doc_id + section_index` (optionally `chunk_id`), never `section_title`.
13. Page provenance granularity recorded (section/chapter range, document range, unknown). MIT v7 pages [1,11] must be marked document-level, not section-level.

Decision (2026-10-20, PROJECT_CONTEXT §四 and §一.6), resolving review `reviews/2026-10-20-R1.md`:

14. `page_granularity` values: CANopen `chapter_range`, MIT `document_range`, PJI / reBot `unknown`. (Amended 2026-10-21, operator, P1 decisions 24–29: every current revision has a page map, so chunks carry `page_granularity = "page"`; the old values remain only for a file without a page map, which `update` refuses.)
15. A dexmart-can file-header title may be stored as metadata (`section_title`, `section_title_source="file_header"`), but must not be injected into canonical chunk text when the source body has no such heading line. Search metadata != evidence text.

Decision (2026-10-20, operator: 「三處標題問題都修」):

16. Preamble chunks never carry a synthesized heading line; a file-header title lives only in metadata.
17. A source heading line appears in canonical chunk text exactly once: at the start of the first chunk of its section. Later chunks of the same section do not repeat it; the title is in metadata (`section_title`, `section_headings`).
18. No source heading line may be lost. Consecutive headings with no body between them form one heading run belonging to the following section; a trailing heading with no body becomes a heading-only chunk.

Decision (2026-10-20, operator grilling session):

19. `section_title` of a heading run = all run headings joined with ` > ` (e.g. `4.5  SDO 讀取 FWVersion > 步驟如下：`). Metadata only.
20. Canonical evidence is the original PDF. A Markdown conversion error (wrong character, lost content) may be corrected, and every correction is recorded in a conversion log with PDF page. An error in the PDF itself is never edited (Evidence QC / errata data instead).
21. All Markdown sources are copied into `rag/sources/{doc_id}/{version}/` and versioned in git; corrected conversions get a new `version` switched by `is_current`, the old version kept. `rag/` no longer reads `~/.claude/skills/dexmart-can/` at ingest time.
22. PJI57 / PJI78 / PJI106: content missing from the docling conversion (dimensions, pin tables, accessories, wiring-diagram text) is added verbatim from the PDF; PJI78 simplified characters (`额定电压`, `电流`) restored to the PDF's traditional characters.
23. Suspected errors in the source PDFs (e.g. `1Mps`, duplicated J6, Kt inconsistencies) go to an engineering-confirmation list; evidence is not changed until engineering confirms.
24. CANopen v8 and MIT v7 conversions are audited against the PDF (numeric tables first) together with a full rag-reviewer re-review of M1 before B0.
25. git: code, eval, docs, reviews, config and `rag/sources/` are committed; PDFs, `index/`, `*.step`, `spike/` are not. No push.

Decision (2026-10-20, operator, resolving review `reviews/2026-10-20-M1-full.md`):

26. A PDF cell merged across rows is represented in Markdown by repeating its exact content in every spanned row; the conversion log records it.
27. `source_path` is stored relative to `corpus.json` (POSIX separators) when the source is inside the repo, so output is byte-identical regardless of checkout location.
28. The in-cell `<!-- image -->` residue in PJI78 conv2 is a conversion error, fixed in conv2 and logged (not a cleaning-rule change).

## P1 — Document intake pipeline (PASSED 2026-10-20; operator Ben signed the six -p1 revisions after a 12-item PDF spot check)

Operator requirement (2026-10-20): every RAG stage is owned by a program; when new data arrives, the pipeline updates the corpus by following the steps. Decisions: build before B0; manual trigger; docling for PDF conversion; program check first, human confirmation before a revision goes live; re-run all current documents through the new pipeline; benchmark remap automatic with ambiguous cases listed for a human.

1. One command (`python3 pipeline.py update`) runs the steps in order and stops at the first failing gate. Later milestones (B0 index, B1… ) add their steps to the same command.
2. Conversion: docling, installed only in `rag/.venv` (gitignored), version pinned in a requirements file in git. Only the conversion step uses it; ingest, tokenizer and eval stay pure stdlib. This lifts the "no new dependencies" constraint for the conversion step only. (Decision 2026-10-20, operator: the requirements file is the full freeze of the clean venv, every package pinned.)
3. Reproducibility: the committed `sources/` Markdown is the reproducible artifact; a docling re-run is not promised to be byte-identical. Ingest byte-identity is unchanged.
4. Raw docling output is kept next to the corrected Markdown; corrections are logged in CONVERSION_LOG with PDF page (decision 20).
5. QC gate (program): numeric / hex / parameter tokens compared against the PDF text layer per page range; Markdown CJK characters must be a subset of the PDF text layer's; mandatory human-review lists for table pages and for image pages without a text layer. Acceptance: on the pre-fix revisions the gate flags the known defects from `reviews/conversion-audit/` (PJI78 电/压, missing accessories sentence, PJI57 UART table and IO pin 4, CANopen §4.4 abort sentence) and lists CANopen p30, p80, p92, p146–147 for table review. (Amended 2026-10-20, operator, resolving `reviews/2026-10-20-P1.md`: PJI57 IO pins 5–9 (`5 5V` … `9 X0`) are shorter than the QC fragment threshold and are not flagged; they are covered by the mandatory table-page review, p5 is on that list.)
6. A revision becomes `is_current` only after its QC report is reviewed and its CONVERSION_LOG is written. (Amended 2026-10-20, operator: only a person signs `Approved: YYYY-MM-DD <name>`; `<name>` must be listed in `corpus.json` `"approvers"`, and `pipeline.py update` refuses any other name. Agents never sign; an agent review is recorded in the log but does not approve.)
7. `benchmark.py --remap`: evidence string with exactly one matching section updates the question; zero or several matches are listed and the command stops.
8. Page provenance kept: CANopen / MIT docling output is split by chapter using docling's per-item page provenance, each file with a `<!-- source: … pages N-M -->` header, so `page_granularity` stays `chapter_range` / `document_range` (decision 14). Feasibility of docling page data is verified first. (Decision 2026-10-20, operator: cover and table-of-contents pages are not indexed; a `front matter` file holding only them is removed and the removal logged.)
9. `corpus.json` stays operator-written (item 1): on approval the pipeline prints the new entry and the `is_current` change; a human pastes them.
5a. (operator 2026-10-20: 「要，加表格列一致性檢查」) QC check 6, table rows: each Markdown table row is aligned left to right with the PDF layout line holding most of its text; it flags a short value cell spread over neighbouring PDF columns, a cell found left of an earlier cell (shifted row), and a row whose cells sit on distant PDF lines. Acceptance: on the pre-fix CANopen revision it flags EMCY Byte header, the 10.x byte `5 6` merges, RPDO/TPDO labels (12-1, 14-1), CST bit12, the 17-03 and 17-12 column shifts (test in `test_rag.py`, skipped without the PDF). Measured: 21 of the 32 logged §10–16 table defects; 62 rows to check on the corrected conv2 (false positives: Index cells vertically centred in tall PDF rows, rows split across pages, long note cells). Not caught: tables split across pages, content moved to another row across a page break, truncated cell text such as the JG / ISTOP conditions (15-1, 15-2; check 2 does not catch these either). Check 6 narrows the human table-page review (check 4); that review stays mandatory.
10. Re-running the current documents reuses conv2: where fresh docling text matches the conv2 input, the already-verified conv2 correction is carried over; differing text is re-checked against the PDF. Hand-transcribed wiring-diagram text (PJI57 / PJI106 p6, verified by rag-reviewer) is carried over. The QC gate runs on every result.

P1 follow-up decisions (2026-10-21, operator: 「其他parsing做完美」):

11. `damiao_usb-can.pdf` is not a company document (misplaced): PDF deleted, corpus.json entry removed.
12. Conversion fixes as new revisions `canopen/v8-20260115-p2` and `pji106/A0-20260507-p2` (copied from -p1, -p1 kept): ID/RTR/DLC frame tables repeat their vertically merged cells per decision 26 (ch04, ch10); `Sub- Index` → `Sub-Index` (88 places, PDF text is Sub-Index); PJI106 Power J1/J2 labels `B` `+` `N` `D` → `B+` `GND` (PDF p5). They go live only after a listed approver signs each log.
13. Image text beyond the PJI57 / PJI106 p6 wiring diagrams: not transcribed for now.

P1 follow-up decisions, raw data (2026-10-21, operator audit of indexing step 1 「raw data」; answers 「'/data/Dexmart/tech file' 這裡面有技術文件原檔」, 「完整一組」, 「你直接核准」, 「刪除 tech file/parsed/, PJI57 PDF 改名去掉「 (1)」」):

14. Original PDFs are kept in `/data/Dexmart/tech file/` (outside `rag/`); `rag/tech file/` holds the working copies. All six current source PDFs match by sha256 (checked 2026-10-21). Both copies are on the same disk.
15. Source registry: every active corpus.json revision carries `owner`, `origin` (free text), `classification` (`public` / `internal` / `confidential`), `audience` (`external` / `internal`), `doc_type` (`product_spec` / `protocol` / `third_party`, the B4 vocabulary) and `pdf_sha256` (full 64-hex sha256 of `source_pdf`). `pipeline.py update` refuses a missing or unlisted value and a source PDF that is missing or whose sha256 differs. `convert` writes `pdf_sha256` into `raw/entry.json` and the other fields as `TODO`, which `update` refuses until a person fills them. Metadata only: no retrieval filtering (that is B4). Values are written into corpus.json by the operator (item 9).
16. Confidential use (operator approved 2026-10-21): the PJI57 / PJI78 / PJI106 specs are marked 「本文件內容涉及機密資訊，僅供收件方內部使用」. They may be used to answer customer questions; the files are never given to customers (operator: 「不會傳出去給他們檔案但可以透過檔案回答對應的問題」).
17. Clean-up: legacy `tech file/parsed/` removed (history keeps it); `tech file/PJI57-T5R10N-DE-NB-EC-A0_20260507 (1).pdf` renamed to `…_20260507.pdf` (same sha256 `8194166c…`). Signed revision records (CONVERSION_LOG, QC_REPORT, `raw/`) keep the old name as history and are not edited.
18. Known gap (operator 2026-10-21: 「記為已知缺口，之後補」): the CANopen manual names drives without a spec in the corpus (DEV, M0X, BVP, OMSX). Questions about them can only be answered from the CANopen manual; their specs go through `convert` when the operator provides the PDFs.
19. Registry values (operator 2026-10-21, written into corpus.json by claude_2 at the operator's instruction): owner 「Dexmart 工程部」 for all six documents; CANopen and MIT classification `internal` (no marking in the PDF); PJI specs `confidential`; reBot `third_party`, `internal` audience and classification (reBot removed by item 20).
20. reBot removed (operator 2026-10-21: 「rebot也不是我們公司的產品」, 「從語料移除」): both `rebot-b601` corpus.json entries, the working copy `tech file/reBot_B601-DM_規格與架構分析.pdf` and `sources/rebot-b601/` deleted (git history and `/data/Dexmart/tech file/` keep them); BV0 questions bv0-042, bv0-043, bv0-044 deleted (55 questions). `doc_type` value `third_party` stays allowed for a future third-party document. B0/B1 re-run on the new corpus and question set.
21. Field names (operator 2026-10-21): the implemented names are canonical. PROJECT_CONTEXT §六 `source_class` maps to `doc_type`, `visibility` to `audience`; `classification` is the document's own sensitivity.
22. `source_pdf` must be a relative path inside `rag/` (operator 2026-10-21); `update` refuses an absolute path or one leaving `rag/`.
23. Open, operator to-do (2026-10-21): no off-site backup yet (both PDF copies on one disk). `/data/Dexmart/tech file/` is left as it is (operator: 「不動，保持原樣」), including the old PJI57 file name, `damiao_usb-can.pdf` and `parsed/`.

P1 follow-up decisions, page numbers (2026-10-21, operator audit of indexing step 2 「parsing」; answers 「要，用新版本加頁碼標記」 then 「另存頁碼對照檔，Markdown 不動」, 「不用人簽，程式驗證就好」, 「必備：每個現行版本都要有」; image text 「維持暫不處理」; QC blind spots 「維持人工核對」; PDF issue list to engineering 「還沒，記為待辦」):

24. Page map: every Markdown source file of a current revision has a sidecar `<file>.pagemap.json` next to it: `markdown_sha256` (full sha256 of the Markdown bytes), `pdf_sha256`, `n_lines`, and per line a page interval `[lo, hi]`. Lines are those of the ingest-normalized text (`ingest.normalize`, split on `\n`), 1-based. Signed Markdown and CONVERSION_LOG are not edited.
25. Generation (`pipeline.py pages <revision dir>`; `convert` runs it), within the file's page range (dexmart-can header range, else the whole PDF): (a) the Markdown lines are aligned in order to the docling lines of `raw/*.pages.json` (page text in page order) by dynamic programming that maximizes total similarity (pairs need ≥ 0.5; the docling index never decreases; pairs are one-to-one, except that several non-table lines may share a docling line containing them, where docling joined a heading and its paragraph). Similarity: 1 for the same squashed text; for table rows, the share of each row's cell characters found in the other row (merged-cell fill, joined columns), 0 when both first cells (the Index column) are filled and unrelated, and a table row pairs with nothing but a table row; otherwise 0.8 for containment. Repeated text and duplicated tables are resolved by position. A paired line takes its docling page, `[p, p]`. (b) Any other line (hand transcription, repaired text, blank line) gets `[previous paired page, next paired page]`. (c) A line absent from the PDF text layer on every page of its interval but present one page outside gets the interval widened to that page. Lines left with a multi-page interval are listed as inferred; no single page is guessed (PROJECT_CONTEXT §四 「不要製造假精準 citation」). (Revised 2026-10-21, operator 「現在改善」 on the 2-page precision of CANopen object tables: the first generator paired by exact line diff, so merged-cell rows were unpaired and one of the two identical CANopen 14.2.2 tables was paired with the other copy's pages; the ordered similarity alignment fixes both; non-blank lines with a multi-page interval went from 706 to 255 of 5673 (286 after the decision-33 cross-check unions; 706 measured on the 86c59ca maps, corrected 2026-10-21 from 718 per review round 2).)
26. Verification (program, no signature) against the PDF text layer (`pdftotext` per page, `qc.squash` form). A line is checked when its squashed text has at least 8 characters, occurs once in its Markdown file, and occurs on exactly one page of the file's range; its interval must contain that page. Any violation fails `update`. The report lists, per file, the pages with no checked line (raster pages such as the PJI p1 spec table and screenshot pages have no usable text layer). (Amended 2026-10-21 after the first run, before the operator accepted the stage: the first rule also checked text that occurs several times. Its 59, then 40, violations were investigated line by line: they were page-repeated table headers (pdftotext reproduces the header on only one of the pages), short pin rows that occur both in a table and in a wiring diagram, and a figure label OCR'd by docling that also occurs inside other sentences. Such text has no single location a text search can confirm. The real defects found (rows moved across a page break, an alignment that forced page order) were fixed in the generator, items 25 (a) and (d).)
27. Mandatory: `update` refuses a current revision whose Markdown file has no page map, or whose page map `markdown_sha256` / `pdf_sha256` / `n_lines` do not match; the message names `pipeline.py pages`. `ingest.py` raises on a page map that does not match its Markdown (never falls back silently); a file without a page map keeps the old header-range behaviour (used by toy tests only).
28. Chunks: `pages` = `[min lo, max hi]` over the chunk's heading lines (first chunk), overlap block and blocks; `page_granularity = "page"`. Derived blocks from `split_oversized` take the pages of their own body lines (a repeated table header does not widen the range).
29. Invariant: apart from `pages` and `page_granularity`, `index/chunks.jsonl` is unchanged (chunk_id, block ids, text), and `eval/results/B0.json`, `B1.json` are byte-identical.
30. Open, operator to-do (2026-10-21): give `docs/pdf-issues-for-engineering.md` to engineering. Image text and QC blind spots (tables across pages, truncated cells) stay as they are: not transcribed, human table review.
31. Operator 2026-10-21: the amended verification rule (item 26) is accepted (「接受」); pages without a text-layer check, including the PJI p1 raster spec table, are accepted on the program result without a human spot check (「不用，接受程式結果」); chunks spanning many pages (TwinCAT screenshot pages p149–167) are left to the chunking step (step 5), where page-boundary splitting is decided by ablation (「留到 step 5 chunking 再決定」).
32. Operator 2026-10-21, page-map review (`reviews/2026-10-21-P1-pages.md`): PROJECT_CONTEXT §四 page precision rewritten for the page maps (「改寫整段」); thresholds `MIN_ANCHOR = 4` (a shorter line never pairs by containment) and `MIN_CHECK = 8` (a shorter line is neither widened by nor verified against the text layer) accepted (「接受」); the CANopen object-table precision improved now (「現在改善」, item 25 revision).
33. Cross-check (operator 2026-10-21: 「加：用 pdftotext 再對齊一次，兩邊不一致就擋」): the same ordered alignment is run a second time against the pdftotext `-layout` text (a run of 2+ spaces splits cells; a leading run is an empty cell). Generation (superseded by item 34, 2026-10-21): where the docling and the pdftotext intervals of a non-blank line do not overlap, the page map keeps their union and lists the line in `widened_by_cross_check` (no single page chosen; a block alone would leave `update` failing with no way to resolve it except hand-set pages). `update`: a stored page map whose interval does not overlap the pdftotext alignment fails (stale map or generator fault); lines ingest drops (`<!-- image -->`, `[圖]`) are not compared. First run: 110 disagreements; investigated, they exposed generator faults now fixed in item 25 (RPDO/TPDO tables with identical remark text paired across pages; layout rows like `| | Node-ID |` paired by containment). Remaining 16 are kept as unions: 8 CANopen 17.6.5.3/17.6.5.4 Home-mode lines that docling dropped and the corrected Markdown restored (4 Method 4 lines on p128, 4 Method 6 lines on p130; the docling side paired them with the identical Method 3/5 text on p127/p129), 7 PJI running page headers (`## OMx - Joint Motor Servo Drive`, printed at the top of each page), and 1 `<!-- image -->` line (pji78.md:171; counted at generation, not compared by `update`, dropped by ingest). Composition corrected 2026-10-21 per review round 3.
34. Disagreements block (current rule; operator 2026-10-21, reorganized into the final rule plus history notes: 「整理為最終規則＋歷史註記」). A non-blank line that ingest keeps (not `<!-- image -->`/`[圖]`, which are neither blocked nor compared), whose docling and pdftotext intervals do not overlap and that has no hand-set entry, is unresolved: the page map keeps the docling interval and lists the line in `unresolved_cross_check` as [line, docling lo, docling hi, pdftotext lo, pdftotext hi], and `update` fails. Hand-set entries live in `<md>.pages.manual.json` beside the Markdown (`line` = the normalized line text, `occurrence` = its 1-based count among identical lines of the file, `pages`, `evidence`); Claude writes them with PDF evidence and the operator reviews them as a diff; generation uses the entry's pages and lists the line in `manual_lines` (same 5-element form). `update` fails when: a hand-set interval is not within the union of the docling and pdftotext intervals (every page of it lies in one of the two); the PDF text layer does not hold the line on any page of the hand-set interval; `evidence` is missing, empty or not a string; an entry matches no line; the manual file changed after the page map was made (`manual_sha256`); the page map predates this format; or the page map was made with a different poppler version (`poppler` field, from `pdftotext -v`), in which case the message says to rerun `pipeline.py pages` and review the page-map diff. Hand-set intervals may span pages (operator: 「接受區間」). Inferred lines next to hand-set lines keep the item-25 interval (over-wide, not wrong; revisit at step 5). Known limit: a wrong page among pages that all print the same text (repeated headers, Method 3/4 text) passes; the `evidence` field and the operator's diff review cover it. Current entries: 15. 8 CANopen Home-mode lines in `23-17-6-home-mode-hm.md.pages.manual.json` (pdftotext p128/p130; docling had no text for those pages: 4 Method 4 lines on p128, 4 Method 6 lines on p130), and 7 PJI running page headers hand-set to the docling pages (pji57 lines 177, 212 to p2, p3; pji78 lines 118, 173 to p3, p4; pji106 lines 185, 221, 301 to p2, p3, p5); the pdftotext alignment is wrong there because every header text is identical (each docling page output holds exactly one header, and the ordered alignment takes the next page's). History: item 33 had stored a union instead of blocking; the operator, reviewing it, decided to block with hand-set pages (「直接擋，人工指定頁碼」), to keep them in a separate manual page file (「另存人工頁碼檔」), that Claude fills and the operator reads the diff (「Claude 填，你看 diff」), that a hand-set interval must equal the pdftotext page (「必須等於 pdftotext 頁碼」), and that lines ingest drops are skipped, not blocked (「不擋，略過」). First run: 15 unresolved lines; the 8 Home-mode lines were resolved by entries, and the 7 PJI headers showed the pdftotext alignment itself can be wrong, so no entry could equal it. The operator first kept the rule (「維持只接受 pdftotext」), so `update` failed on those 7 lines until step 3 (cleaning) dealt with the running headers; the same day the operator amended it (「改成以 PDF 為準」): a hand-set interval must lie within the union of the docling and pdftotext intervals (both kept in `manual_lines`) and the PDF text layer must hold the line, with no need to equal the pdftotext alignment. Review round 4: an entry with an empty or missing `evidence` also fails (「強制非空」); inferred lines next to hand-set lines keep the item-25 interval (「維持現狀」). Review round 5: hand-set intervals may span pages (「接受區間」); this item reorganized into the final rule plus history (「整理為最終規則＋歷史註記」). The poppler version check was added after the operator's risk review (「記錄版本並明確提示」; item 35).
35. Operator risk review, 2026-10-21: Claude raised five risks and the operator answered them one by one. (1) Text inside images (PJI drawing dimensions, wiring diagrams, screenshots) is not searchable and its impact on questions is unmeasured: 「維持暫不處理」 (no measurement either; known gap). (2) The benchmark questions (BV0 55 + holdout 12) are written by an agent, not real customer phrasing: 「繼續用 agent 出題」 (BV1 is also agent-written). (3) The page-map work did not change retrieval scores; whether to prioritise retrieval-affecting work in steps 3-5: 「照 pipeline 順序逐項做完」. (4) Page-map verification depends on the local poppler version: 「記錄版本並明確提示」 (implemented, see item 34). (5) The PDFs sit on a single disk, there is a single approver, and the DEV/M0X/BVP/OMSX documents are missing: 「維持現狀」 (the to-dos in items 18 and 23 are unchanged).
36. Parsing review (operator 2026-10-21, 「2.parsing我們處理完美了嗎？」; answers confirmed with 「對，開始做」). (1) docling's model weights and OCR engine were not version-locked (only the `docling` package is pinned in `requirements-convert.txt`; docling's default pipeline runs OCR, `ocr_options.kind` = `auto`): `convert_pdf.py` now writes `models` into `raw/*.pages.json` (versions of docling, docling-core, docling-ibm-models, docling-parse, rapidocr, torch; the OCR option; every cached `docling-project/*` Hugging Face snapshot) and `pipeline.py pages` copies it into each page map as `docling_models` (「轉檔時記錄模型版本」). (2) The raw output of the five current revisions was converted before this; it is recorded as `"unrecorded"`, not inferred from today's cache (「記為「未記錄」」). (3) Text OCR'd from raster regions (e.g. the PJI p1 tables) cannot be checked against the PDF text layer; it stays covered by the manual QC, with no OCR marking in the data (「維持人工 QC，不標記」). (4) PJI running page headers that docling exported as `##` headings, splitting sections, are fixed in step 3 cleaning, not by new Markdown revisions (「step 3 cleaning 修」). Known and assigned: heading levels flattened to `##` (step 4 document structuring); duplicate-content warnings between products' identical tables (step 7 dedup); image text (item 35 (1)); PDF issue list to engineering (item 30).

## R1 — Retrieval tokenizer (PASSED, frozen 2026-10-20)

Deliverables: tokenizer module + tests.

1. Retrieval normalization may use NFKC; ASCII lowercased.
2. Technical identifiers atomic: `PJI57`, `PJI106`, `3009h`, `300Ah`, `0x706`, `07-23`, `CANopen`, `SDO`, `CSP`.
3. Decimal values such as `15.5` supported.
4. Useful CJK bigrams for Chinese search.
5. Deterministic output; no external dependencies.
6. Tests cover real Dexmart-style queries and identifiers.

Out of scope for R1: BM25, boosting, CLI, benchmark.

Known and deliberately deferred (decision 2026-10-20): `Nm` / `N.m` / `N·m`, `μ` / `u`, simplified/traditional terminology, product aliases, hex notation equivalence. These belong to later normalization / expansion ablations, added only after a benchmark case shows the failure. Do not change R1 to fix them.

## BV0 — Benchmark V0 (started 2026-10-20)

Spec: PROJECT_CONTEXT §十一 (schema, categories, must-include cases) and the basic metrics of §十二 (Hit@1, Hit@3, Hit@6, MRR; for ambiguous / unsupported queries record top score, score margin, retrieved documents; no threshold invented).

1. Questions include realistic customer phrasing, not only document wording.
2. Categories at least: exact_spec, technical_identifier, protocol_howto, alias, natural_language_paraphrase, cross_product_disambiguation, ambiguous, unsupported, third_party_contamination, known_errata. (Amended 2026-10-21, operator: third_party_contamination is optional while the corpus has no third-party document; P1 decision 20.)
3. Schema at least: id, question, category, answerability (answerable | ambiguous | unanswerable), entities, relevant doc_id, relevant section_index, relevant chunk_ids, forbidden_products, expected_gate (PASS | CLARIFY | ABSTAIN | ESCALATE).
4. Must include: 「額定轉矩多少？」 → CLARIFY; a PJI57 query where retrieving PJI78 is contamination; a reBot / DM bait that an external Dexmart answer must not use (dropped 2026-10-21 with the reBot document, P1 decision 20); a no-test-data / no-certification question that must not be answered just because top-K is non-empty.
5. Ground truth uses stable identities (doc_id + section_index, optionally chunk_id), never section_title.

Decision (2026-10-20, operator):

6. Known-errata questions (bv0-045/046/047) expect ESCALATE until engineering approves an errata registry entry with the correct value.
7. bv0-048 (customization / quote, no source) is `unanswerable` + ESCALATE; bv0-049 (over-spec load, spec table exists) stays `answerable` + ESCALATE.
8. Contamination@K denominator is always K.
9. `escalation` is a required category.

Out of scope for BV0: BM25 or any retriever, boosting, normalization changes, threshold choice.

## B0 — Plain BM25 baseline (PASSED 2026-10-20; operator approved after rag-reviewer 通過)

Spec: PROJECT_CONTEXT §十 (plain BM25 → baseline), §十二 (metrics), §十三 (B0 row of the ablation table). Operator decisions 2026-10-20: reBot stays in the searched corpus (no filtering in B0, so contamination is measurable); BM25 parameters fixed at k1 = 1.2, b = 0.75, not tuned on the benchmark; the B0 run is a step of `pipeline.py update` (reports scores, never fails the run on a low score).

1. Retriever over `index/chunks.jsonl` (enabled, is_current revisions only, as ingested), R1 tokenizer unchanged, chunk `text` only (no title field, no boosts). Index built in memory per run; pure stdlib.
2. BM25 with non-negative IDF `ln(1 + (N − n + 0.5) / (n + 0.5))`; ties broken by `chunk_id` so output is deterministic.
3. Top 6 per question scored with the existing BV0 metrics: Hit@1/3/6, MRR, CorrectProduct@1, Contamination@1/3/6 overall and per category; for ambiguous / unanswerable questions, top score, score margin and retrieved documents only. No threshold.
4. Results written to `eval/results/B0.json` (byte-identical across runs) plus a failure analysis listing every answerable question not at rank 1 and every contaminated top-6, with the observed cause. Analysis only; nothing is fixed in B0.
5. Tests: BM25 scoring on a toy corpus (known ranking, IDF non-negative, tie order), determinism of the results file.

Decision (2026-10-20, operator, after the B0 review):

6. Item 3 "only" refers to the `non_answerable` block. Contamination@K is still computed for unanswerable questions that have forbidden documents (e.g. third_party_contamination), because it measures third-party contamination.
7. Benchmark fixes from the B0 analysis: bv0-057 reworded to the CST statusword (bit 12 is a Statusword bit); bv0-055 adds canopen s027 as relevant; bv0-022 unchanged. B0.json re-run on the fixed benchmark is the baseline.

Out of scope for B0: any normalization or expansion (aliases, simplified/traditional, identifier forms), boosts or penalties, routing or metadata filtering, Evidence QC / Gate, thresholds, CLI, dense retrieval, RRF, reranker, parameter tuning.

## B1 — Alias / terminology normalization (PASSED 2026-10-20; rag-reviewer 有條件通過, per-category table added, operator approved)

Spec: PROJECT_CONTEXT §五 (normalization is search representation, never source evidence), §六 (product alias = entity resolution, centralized product_registry.json, documents reference product_id), §十三 (B1 row, every feature behind a config switch). Operator decisions 2026-10-20: term lists come from document wording, not from failing benchmark questions, and are measured on new held-out questions; the document's own product is added to its chunks' search representation in B1 behind its own switch; simplified Chinese is handled only as simplified spellings of listed terms (no full simplified/traditional conversion).

1. `product_registry.json`: canonical product_id → aliases and model numbers (PJI57 ↔ OMJ1, PJI78 ↔ OMS1, PJI106 ↔ OMS2, plus full model strings in the PDFs). corpus.json entries reference `product_id`; aliases are not repeated per document. Third-party documents (reBot B601) get no product_id.
2. `terminology.json`: groups of equivalent terms (Chinese, English, simplified spellings), each group citing the document wording it targets. Built from the documents and domain knowledge, frozen (committed) before the held-out questions are written. Not derived from failing benchmark questions.
3. Mechanism: R1 tokenizer and chunk text unchanged. A listed term or alias found in a chunk or a query adds one concept token per occurrence (e.g. `#product:pji57`, `#term:torque`) to the BM25 token list on both sides. Additive only: no original token is removed or replaced.
4. Three independent switches: `aliases` (product registry), `terms` (terminology), `doc_product` (every chunk of a document with a product_id gets that product's concept token once). Ablation configs: B0, each switch alone, all three. B0 output stays byte-identical.
5. Held-out set `eval/holdout_b1.jsonl`, same schema as BV0, about 10 questions with realistic customer phrasing including 2–3 in simplified Chinese, written after item 2 is frozen by an agent that has not seen the term lists. It is validated like BV0 except category coverage, and remapped by `pipeline.py update`.
6. Results: `eval/results/B1.json` (byte-identical across runs) with every config on BV0 and on the held-out set; an ablation table (Hit@1/3/6, MRR, CorrectProduct@1, Contamination@6, overall and per category) and per-question changes vs B0, regressions listed. Which switches to keep is an operator decision on these numbers. `pipeline.py update` runs it as a report-only step.
7. Tests: concept tokens added on both sides and never replacing tokens; ASCII aliases match on token boundaries; registry/manifest validation (unknown product_id, alias claimed by two products); B0 config unchanged.

Decision (2026-10-20, operator, after the B1 review and `eval/results/B1-analysis.md`):

8. Switches kept: `aliases` + `doc_product` (no regression on BV0 or the held-out set). `terms` stays off: its BV0 gain was not confirmed on the held-out set and it raised contamination. terminology.json stays in the repo for a later ablation with a narrower list and a fresh held-out set.
9. Full model strings resolve by prefix alias on a token boundary (all 7 model strings in the corpus resolve); they are not listed as aliases.
10. The term list was written by the implementer, who had seen the B0 failure analysis; accepted because the blind held-out set is the check, and it did reject the list.
11. One document per product_id is the current assumption; `benchmark.PRODUCT_DOCS` is revisited when a second document shares a product_id.
12. The held-out set `eval/holdout_b1.jsonl` has been read for the B1 analysis and is now a dev set; the next stage needs a fresh held-out set.

Out of scope for B1: unit and hex notation (B2), boosts or penalties (B3), routing or metadata filtering (B4), Evidence QC / Gate, thresholds, CLI, full simplified/traditional conversion, dense retrieval, RRF, reranker, BM25 parameter tuning.

## Planned order (operator approved 2026-10-20, revised 2026-10-21; details in `docs/RETRIEVAL_ROADMAP.md`; each stage's spec is written here when it starts)

Decision (2026-10-21, operator, after enabling Gemini API billing):
- Generation is not connected until the whole retrieval stack (embedding, fusion, rerank, Gate) is done: 「等embedding rerank那些所有事情做完再來處理送入LLM」. Answer generation and LLM-based ranking or query rewriting stay out of scope until then.
- Embedding: try both a local model (CPU, data stays in the company) and the Gemini embedding API; keep the one the ablation supports. Sending the corpus to the Gemini embedding API under paid-tier terms is approved for this trial. Model names are checked against Google's current model list at implementation time (older ones such as text-embedding-004 are shut down).
- Rerank: local cross-encoder, kept only if the ablation supports it.
- Dense retrieval moves ahead of B3 / B2.

1. Benchmark V0 (BV0, done). 2. P1 document intake pipeline (PASSED). 3. B0 plain BM25 (PASSED). 4. B1 alias / terminology (PASSED; aliases + doc_product on).
5. BV1 benchmark expansion: real customer questions, ≥150, fixed dev / held-out split.
6. B4 routing / metadata filtering: doc_type, audience, entity-resolved product filter, third-party excluded before retrieval.
7. Retrieval CLI with `--prompt` and `--trace` (prints the evidence and the prompt; does not call any LLM).
8. Dense retrieval: local embedding model and Gemini embedding API, each as a lane with its own ablation.
9. Fusion (RRF) of the lexical and dense lanes, only with two real lanes.
10. B3 exact technical scoring and conflict penalty. 11. B2 identifier / unit normalization. 12. Query-side generic-term handling from corpus statistics.
13. Rerank: local cross-encoder over the fused candidates.
14. B5 Evidence QC / Gate (thresholds from dev score distributions; errata registry after engineering confirmation).
15. Generation (provider swappable; human-labeled answer benchmark before any LLM judge). 16. Operations: query logging, feedback into the benchmark, held-out rotation.

Each stage behind a config switch with an ablation run; reBot filtered before retrieval for external users; thresholds only from benchmark data.
