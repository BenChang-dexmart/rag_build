# Milestones — approved requirements

Stage names changed 2026-10-24 (operator): headings use 「English name-number (Chinese gloss, 舊 old id)」. The old ids stay in the brackets and in the body text, and code config names, review file names and commits keep the old ids (so `B2`, `S9 decision 10` and `reviews/…-B2.md` remain valid references). Mapping and plain-language summary: `docs/PLAN.md`.

Source of truth for `rag-reviewer`. Read `docs/PROJECT_CONTEXT.md` first for principles and approved decisions. Each entry records what the operator approved, in the operator's terms. Implementers update this file only when the operator approves a change, and note the date.

Global constraints (2026-10-20):

- No Anthropic API key. No LLM API, Anthropic SDK, embedding, vector DB, reranker, LangChain, LangGraph until the operator lifts this.
- Pure stdlib Python; no new dependencies. Exception (operator 2026-10-24, S9 decision 10): the live query encoder for the dense lane, loaded from `.venv` through `embed.py`, local files only.
- Customers never receive source files; documents are used only to answer.
- Byte-for-byte reproducible outputs.
- Long-term target architecture: query pipeline stages 0–11 (request context → evidence gate). Stages are added one milestone at a time; each must be measurable on the benchmark.

## Parsing（讀 PDF，舊 M1-ING）— Repository skeleton + ingestion (PASSED 2026-10-20)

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

## Parsing（讀 PDF，舊 P1）— Document intake pipeline (PASSED 2026-10-20; operator Ben signed the six -p1 revisions after a 12-item PDF spot check)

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
36. Parsing review (operator 2026-10-21, 「2.parsing我們處理完美了嗎？」; answers confirmed with 「對，開始做」). (1) docling's model weights and OCR engine were not version-locked (only the `docling` package is pinned in `requirements-convert.txt`; docling's default pipeline runs OCR, `ocr_options.kind` = `auto`): `convert_pdf.py` now writes `models` into `raw/*.pages.json` (versions of docling, docling-core, docling-ibm-models, docling-parse, rapidocr, torch; the OCR option; every cached `docling-project/*` Hugging Face snapshot) and `pipeline.py pages` copies it into each page map as `docling_models` (「轉檔時記錄模型版本」). (2) The raw output of the five current revisions was converted before this; it is recorded as `"unrecorded"`, not inferred from today's cache (「記為「未記錄」」). (3) Text OCR'd from raster regions (e.g. the PJI p1 tables) cannot be checked against the PDF text layer; it stays covered by the manual QC, with no OCR marking in the data (「維持人工 QC，不標記」). (4) PJI running page headers that docling exported as `##` headings, splitting sections, are fixed in step 3 cleaning, not by new Markdown revisions (「step 3 cleaning 修」). Known and assigned: heading levels flattened to `##` (step 4 document structuring); duplicate-content warnings between products' identical tables (step 7 dedup); image text (item 35 (1)); PDF issue list to engineering (item 30). Review round 7 (operator 2026-10-21, 「要擋」): `update` fails when a page map's `docling_models` differs from its revision's `raw/*.pages.json` `models` (`"unrecorded"` when absent).
37. Images and external APIs (operator 2026-10-21, after reading Gemini's general advice on images in RAG). (1) Confidential documents (the PJI specs, item 16) may be sent to external APIs such as Gemini (「可以送」); this extends item 16, which covered answering from them, and the 2026-10-21 Planned-order decision, which approved sending the corpus to the Gemini embedding API. (2) Image content (PJI dimension drawings, wiring and pin diagrams, CANopen and MIT figures) is handled after the whole RAG runs end to end: a multimodal model writes a description of each image, and the descriptions go into the vector index (「跑通整個RAG後再處理圖片 請他生成描述做進向量庫」); added to the Planned order as stage 17. Until then item 35 (1) stands (not handled, not measured). Open for that stage, not decided now: whether descriptions are search-only (marked LLM-generated, unverified) or may serve as evidence for specification values; Claude recommended search-only, with values checked by a person before they are cited.
38. Gemini pipeline-spec review (operator 2026-10-21; the operator discussed an "enterprise RAG pipeline specification" with Gemini, Claude compared it with the approved plan, and the operator chose below; confirmed with 「對，開始做」). Adopted as candidates, each adopted only if its own ablation supports it: (a) Parent/child chunks: small child chunks are retrieved, and a hit resolves to its parent section; discussed at indexing step 5 (chunking) against the current block chunking (M1 item 5), not a Planned-order stage; chunking may be redesigned when the ablation shows it is better, an exception to PROJECT_CONTEXT §三 「除非後續發現 correctness defect，不要重新設計 chunking」 (operator, review of this item: 「ablation 證明更好就可改」). (b) Citation check: after generation, every cited ID must be in this query's retrieved set, otherwise the answer is blocked; belongs to the Generation stage (stage 15). (c) Contextual summaries: an LLM writes background context per chunk; search representation only, never evidence; its own Planned-order stage 14b, after the whole retrieval stack (stages 6–14) and before Generation (operator, review of this item: 「獨立成一個階段」), consistent with the Planned-order Decision (2026-10-21, first bullet: 「等embedding rerank那些所有事情做完再來處理送入LLM」). (d) Product-model anti-confusion with a zero-cost prefix (operator: 「產品型號防混淆與零成本前綴」): code, no LLM, prepends document title + product model + section path to the text used for search (embedding and BM25 representation); the chunk text (canonical evidence) is unchanged (operator: 「只加在搜尋層」); done together with B4 pre-retrieval product filtering, each with its own ablation (operator: 「前綴＋B4 過濾都做」); the BM25-side prefix is ablated at stage 6 with B4 and the embedding-side prefix at stage 8 (operator, review of this item: 「BM25 在第 6 階段、dense 在第 8 階段」). B1 already adds `#product:` concept tokens to the BM25 search layer (B1 items 3–4); the prefix is measured against that. Not adopted, existing decisions kept: (1) cross-document chunk deduplication conflicts with M1 item 9 (no removal of chunks because text hashes match; identical text in different documents is kept, e.g. identical object-dictionary tables of different products are different evidence; item 36's "step 7 dedup" is the duplicate-content warning only); an embedding cache keyed by text hash is allowed, since it does not remove any chunk. (2) Semantic cache: not selected; near-identical questions about different products, e.g. PJI57 vs PJI78 rated torque, would get each other's answer. (3) LLM query rewriting, decomposition and rewrite-retry: out of scope until the retrieval stack is done (Planned-order Decision (2026-10-21, first bullet)). (4) Routing to SQL / API: no such sources. (5) PII masking of the corpus: product specs contain no personal data; customer chat logs are an Operations-stage concern (stage 16). Gemini's spec has no evaluation / ablation gate, product disambiguation, page-level citation verification, human QC approval or escalation for missing documents; the approved plan keeps them. Indexing steps cited in P1 items 31, 36 and 38 are the operator's audit list (2026-10-21, 「1.raw data 2. parsing 3.cleaning/normalization 4. Document Structuring 5. Chunking 6. Metadata Enrichment 7. Deduplication/Versioning 8. Embedding 9. Index Construction 10 Vector DB/Search Engine」), checked one step at a time.
39. DoclingDocument structure kept (operator 2026-10-21, 「重轉並保存結構」, after Claude found on a second parsing review that `convert_pdf.py` kept only Markdown and dropped docling's item labels, page numbers and bounding boxes, which steps 3 and 4 need, e.g. PJI headings carry no numbers, so their hierarchy is not in the Markdown). `convert_pdf.py` also writes `<stem>.structure.json` (`models`, `pdf_sha256`, `markdown_sha256` = sha256 of `<stem>.md`, `document` = the full DoclingDocument); `convert --from-raw` copies it when present. The five current revisions were converted again with the item-36 settings and the result was adopted only because the new `<stem>.md` and per-page output were byte-identical to the approved raw output (all five were; CANopen took about 75 minutes on this machine); `raw/*.pages.json` stays as it was, so item 36 (2) ("unrecorded") still holds for it, while each structure file records the models of the re-run that reproduced it. `update` fails unless each current revision's `raw/` holds exactly one structure file and one docling Markdown, the structure file's `markdown_sha256` matches that Markdown, its `pdf_sha256` is the registered PDF, and it has `document` and `models`. Facts found: docling labels the PJI running headers `section_header`, not `page_header`, at the same top position on every page (usable in step 3); every heading has level 1, so the structure file does not give the hierarchy by itself (step 4). Size: CANopen 9.8 MB, the others about 0.2 MB each.
40. Third parsing review (operator 2026-10-21, 「2.parsing 處理完美了嗎？」; an independent adversarial audit found, and Claude verified, logged fixes that were never applied, merged cells left blank, a merged column and a dropped product-scope line; answers: 「現在開新版本修」, 「step 3 用確定性規則」, all four QC checks, 「step 3 移除或遮蔽內部網址」). (1) Conversion fixes go into new revisions `canopen/v8-20260115-p3` and `mit/v7-20260611-p2` (fixes and PDF pages in their CONVERSION_LOG.md): `ALM-RST` (-p1 log row p1-15-8 claimed it), MIT example headings (-p1 log row 11 claimed it), merged cells repeated per item 26 (DEV CAN ID table, MIT error codes 0x8–0xD), the DEV CAN ID header cell, the PP Statusword bit-12 row joined, §9.2.2.1 Data Type / 參考值 split back into two columns, and the p5 line 「支援產品系列: DEV、BVP、M0X、OMSX」 restored in `01-1-rev-history.md` (range 5-7). They are registered `is_current: false` until an approver signs. (2) Spaces inside CJK words and after hyphens left by line joins (about 400) are removed in step 3 by a deterministic rule that only removes a space the PDF text layer does not have; step 2 only flags them. (3) Internal URLs in evidence (the Confluence link 「成大資工 Wiki」) are removed or masked in step 3; the PDF is not changed. (4) `qc.py` gains checks 7–10: per-page numeric tokens the PDF page has more often than the Markdown lines the page map puts there (hyphens ignored, because pdftotext joins `09-`/`28` across a line break; furniture and dot-leader lines not counted); CONVERSION_LOG rows whose backticked 修改後 text is not in the Markdown; spaces the PDF text layer does not have; and text on PDF pages outside every Markdown file's range. `update` refuses a current revision with a check-8 mismatch; a row replaced by a later revision is listed under 「## 已被取代的舊紀錄」 in that revision's CONVERSION_LOG.md. Until the new revisions are signed and made current, `update` fails on canopen -p2 and mit -p1 (intended). Known limit found by check 7: a table row continued onto the next page gets only its first page in the page map (CANopen p41, p80; content not lost). Signed 2026-10-21 (Ben spot-checked CANopen p5, p43, p57, p116 and MIT p7: 「5 處都對，幫我簽」; Approved lines written by claude_2 at the operator's instruction) and made current. The restored p5 line is a new first CANopen section, so every CANopen `section_index` moved up by one; `update` could not remap 5 entries by itself, and the 33 CANopen ground-truth entries (BV0 31, holdout 2) were shifted by +1 after checking that each evidence string is in the shifted section. B0/B1 re-baselined: BV0 B0 Hit@6 0.660 → 0.638, the only change being bv0-015 (rank 6 → out of top 6), pushed out by the MIT error-code section, whose merged cell 「原版 MIT Mode 定義」 is now repeated on six rows per item 26 (more `mit` term hits); the evidence is correct, so nothing is tuned for it.
41. Fourth parsing review (operator 2026-10-21, 「2.parsing 處理完美了嗎？」 again; Claude disclosed that the item-40 audit's 🟢 findings had not all been put to the operator, and that some of them make evidence wrong). (1) 「開新版本全部修」: new revisions `canopen/v8-20260115-p4`, `pji57/A0-20260507-p2`, `pji78/A0-20260507-p2`, `pji106/A0-20260507-p3` fix the CANopen p7–8 CAN frame bit figure (cells scattered), `## · 設定 Node ID` (bullet turned into a heading), the PJI drawing-frame general-tolerance tables (range and tolerance split into two runs, PJI106 also out of order), the PJI57 Power stray letters (already fixed in PJI106 -p2) and the PJI78 frame cell docling dropped. (2) Completion criterion for step 2 (「QC 全部有處置＋一輪乾淨稽核」): every finding in each current revision's QC_REPORT.md has a written disposition (fixed / false positive with reason / left to a named later step); then one independent adversarial audit; if it finds no 🔴 or 🟡, step 2 closes, and later findings are fixed by new revisions without holding up the next steps. Lost hyperlinks (p53–56 Confluence links, internal cross-references) stay with steps 3/4/6 as the audit placed them. Signed 2026-10-22 (Ben spot-checked CANopen p7, p149, PJI57 p1, p4, PJI78 p1, PJI106 p1: 「都對，幫我簽」; Approved lines written by claude_2 at the operator's instruction) and made current; `update` passed all steps (364 chunks; benchmark remap without manual edits). B0/B1 re-baselined: B0 unchanged; adopted B1-aliases+doc_product BV0 MRR 0.562 → 0.566, CorrectProduct@1 0.808 → 0.846, holdout Hit@6 0.583 → 0.667.
42. Independent audit under item 41(2) (2026-10-22, `reviews/2026-10-22-P1-parsing-audit.md`): 🔴 0, 🟡 3, 🟢 12, so step 2 did not close. 🟡: (1) CANopen p134 「特點：」 (scope Method 37/35) became a `##` heading of its own, so its chunk says 「不需要在 Operation Enabled 狀態」 without the methods it applies to; (2) numbered subsections 9.2.2.1/9.2.2.2, 13.2.2.x, 14.2.2.x (「當參數 09-26 … = 0／= 1 時」) are plain paragraphs, so the two PDO mapping sets share one section and chunks lose the condition; (3) `canopen/v8-20260115-p4/QC_DISPOSITION.md` row 13 states that `FDh (means 10^-3)` was not extracted, but it is in the Markdown. Operator answers: 「3 個 🟡＋轉檔類 🟢」 and 「重點稽核＋未渲染頁」. New revisions `canopen/v8-20260115-p5`, `pji57/A0-20260507-p3`, `pji106/A0-20260507-p4` fix the 🟡 and the conversion-type 🟢 (false headings, missing headings incl. PJI `General Specifications` and PJI57 `IO`, NMT list numbers the PDF does not have, glued SDO table header, abort-code table whose first data row became the header, split Halt rows); purely cosmetic 🟢 (en dash, indent depth, `[圖]` position, split footer notice) get a disposition only. Then a focused audit of these fixes plus the CANopen pages the first audit did not render, including a whole-document search for numbered subsections that are not headings; no 🔴/🟡 closes step 2.
43. rag-reviewer on item 42 (2026-10-22, `reviews/2026-10-22-P1-item42.md`): 有條件通過, one 🟡. Operator decisions 2026-10-22: (1) the PJI57/PJI106 table-of-contents title `內容` is a plain line, not a `##` heading, because ingest removes the TOC rows (item 8) and the heading would leave an empty chunk; PJI78 has no such line. (2) Exception to the rule that a `##` line matches a PDF heading tag: the four CANopen chapter 16 condition lines 「當參數 09-26 … 時」 (`16-16-dexmart-pdo-mapping.md`) stay `##`, so each PDO mapping set is its own section with the condition in its title (236 `##` = 232 PDF headings + these 4). (3) Order: the operator signs the four pending revisions and they go live first; the focused audit of item 42 runs after, and its findings are fixed by new revisions under item 41(2). Signed 2026-10-22 by Ben (canopen -p5, pji57 -p3, pji78 -p3, pji106 -p4 now current); benchmark remap: 7 entries set by hand where the old section title matches and the evidence is in the new section (pages may be narrower where a section was split, e.g. three bv0-007 entries after 9.2.2.x became headings; wording corrected 2026-10-22 at operator approval after rag-reviewer 🟢) (bv0-007 ×4, bv0-010, bv0-019, bv0-029, bv0-030, ho1-006), plus bv0-024 back to `General Specifications` (s6) because the automatic remap kept index 7, which after the PJI78 shift is `Power - J1` and also contains `XT30`. Re-based: B0 BV0 Hit@6 0.638; adopted B1-aliases+doc_product MRR 0.585, Hit@6 0.723, CorrectProduct@1 0.923; holdout Hit@6 0.667.
44. Benchmark remap checks the section title (operator approved 2026-10-22, 「好」): after the item-43 re-base, bv0-024 was silently kept at index 7 because the evidence `XT30` also occurs in the section that moved there. Each ground-truth entry now records `section_title`; `remap` keeps or moves an entry only when both the evidence and the title match, otherwise reports it for a human; `--validate` fails when the title does not match the section. Titles were filled from the index after the hand-checked item-43 remap.
45. Step 2 (parsing) closed 2026-10-22 (operator 「結案，進 step 3」): the focused audit under items 42/43(3) (`reviews/2026-10-22-P1-parsing-audit2.md`) found 🔴 0, 🟡 0, 🟢 1. The 🟢 (80 lines in 11 canopen -p5 files where the Word level-2 bullet `o` became text, `- o …`, and level 3 is flattened) goes to step 3 as a deterministic rule, with no new revision; the signed -p5 files stay unchanged. Later parsing findings are fixed by new revisions under item 41(2).

## Cleaning（清理，舊 C1）— Step 3 cleaning (PASSED 2026-10-22; rag-reviewer round 2 通過; operator 「清掉孤立分隔線，然後結案」)

Operator decisions 2026-10-22: scope 「可以，就這 5 項」; internal URLs 「遮蔽成 [內部連結]」; score changes 「只報告，不擋」; fake spaces 「對照檔，跟頁碼對照檔同模式」; PJI running headers 「全部移除，依 docling 標記確認是頁首」.

Cleaning is part of ingest; `sources/` Markdown and the signed revision files are not changed. `index/cleaned/` is the review artifact (diff against the source Markdown).

1. Cleaning sidecar `<md>.clean.json`, written by `pipeline.py clean <dir>` (needs the PDF and poppler), bound to `markdown_sha256`, `pdf_sha256`, the docling structure file sha256 and the poppler version. `ingest.py` only applies it (stays stdlib, no PDF). `update` fails when an active revision's sidecar is missing or stale. The sidecar is a new file in the signed revision directory; no existing file there changes.
2. Running page headers: a `##` line is removed when docling's structure file shows the same text at the same position on two or more pages (labels `section_header` or `page_header`), that position is in the top tenth of the page (CANopen has a body heading 「需要確認參數」 at the same mid-page position on two pages, which is not a header), and the line's page has a `section_header` item with that text at that position. Every such occurrence is removed, including the first (P1 decision 36(4)). A running-header line whose page interval spans more than one page stops `pipeline.py clean`; structure occurrences with no matching line (already removed by an earlier revision, e.g. MIT) are listed in the sidecar. (The top-tenth condition and listing instead of stopping were added during implementation and approved by the operator 2026-10-22 after rag-reviewer 🟡: 「核准」, 「核准」.)
3. Fake spaces (P1 decision 40(2)): a space that `qc.SUSPECT_SPACE` matches (between CJK characters, or after a hyphen) is removed only when the PDF text layer of the line's pages has the joined text and not the spaced text (a line break counts as joined; a line-final hyphen that pdftotext dropped counts as joined). Table rows (operator 2026-10-22 after code review, 「表格只刪 PDF 同一行就連在一起的」): a line break in a table may separate two cells or two items (e.g. a unit column and a description merged into one cell), so a space in a table row is removed only when one PDF text line has the joined text; the others are kept and listed as not verified. (A first implementation also removed table spaces where the left part ended a PDF text run and the right part started one; rag-reviewer and the code review found it joined separate cells, and it was withdrawn.) The sidecar also records the page map sha256, and `update` fails when the page map changed after the sidecar was made. Spaces on pages without a text layer, or whose text is not found, are kept and listed in the sidecar as not verified. Every removal is a space `qc.fake_spaces` flags.
4. Internal URLs (P1 decision 40(3)): links to known internal hosts (`dexmart.atlassian.net`) are replaced by `[內部連結]`; a Markdown link keeps its text. Other URLs are unchanged.
5. Word level-2 bullets (P1 item 45): `- o <text>` becomes an indented level-2 item `  - <text>`. The lost level-3 indentation cannot be recovered from the text and stays as it is (disposition only).
6. HTML entities: `&gt;`, `&lt;`, `&amp;` and other entities are unescaped, except `&#124;` inside a table row, which stays escaped because it is a literal `|` inside a cell. Extended 2026-10-22 (operator 「擴大」, after rag-reviewer round 2): any entity that decodes to `|` (e.g. `&#x7C;`) stays escaped inside a table row.
2a. Plain-text running headers (operator 2026-10-22, 「修 1、2，然後送審」, after C1 closed): a plain line (not `##`) is removed under rule 2 when docling labels that text at that top position a `page_header` on at least one page and a `text` item on the line's page (MIT 「Model: [Subject]」, an unfilled Word header field, 6 lines; CANopen diagram labels such as `Producer` at one top position on two pages are never `page_header` and stay). Ingest also clears `index/cleaned/` before writing, so it holds only current revisions.
6a. Orphan table separators (operator 2026-10-22, 「清掉孤立分隔線」): a table separator line (`|---|`) with no table row directly above or below, left after its rows were dropped (table-of-contents rows), is removed.
7. Lines keep their page intervals through every rule. Each rule has its own counter in `report.json` `cleaning`.
8. Benchmark: ground truth is remapped under P1 item 44; entries the remap reports are set by hand and verified. B0/B1 are re-run and score changes are reported per question with the cause; they do not block (operator 「只報告，不擋」).

Out of scope for C1: chunk size or overlap changes, heading hierarchy (step 4), deduplication, metadata enrichment, and any rule not listed above.

## Structuring（分章節，舊 S4）— Step 4 document structuring (PASSED 2026-10-22; rag-reviewer round 2 通過; operator 「S4 核准」, which also accepts the delegated decisions listed in `reviews/2026-10-22-S4.md`)

Operator decisions 2026-10-22:
- Heading levels: 「PDF 標籤＋PJI 用目錄縮排」.
- Section path: 「存成屬性，跑 ablation 決定加不加進搜尋」.
- Scope: first 「先派 agent 全面掃一遍」, then items #2, #3, #4, #5 and 「全部處理來應對未來更大的資料集」.
- PJI drawing fragments: 「標成圖面、獨立成一節」.
- Scan findings by step: 「照表分配」. Step 4 takes the levels and path, the code fence, #2, #3, #4, #5, #7, #10 and #11. #6 goes to step 5, #8 to step 6, #9 to step 7 (sections below).
- Pre-check answers: #5 「中間有圖才拆」; MIT untagged headings 「範例掛 2.4 下，內容在最上層」; PJI drawing 「前言區規則」; #7 「移出 step 4，記成已知限制」.
- Delegation (operator 2026-10-22, during implementation): 「接下來請你自己完成這階段的工作我只驗收…你可以自己做決定驗證修正再驗證」. Decisions claude_2 takes under it are marked "(claude_2, delegated)".
- Rule details written by claude_2, approved by the operator 2026-10-22: empty sections 「不自己成 chunk，標題留在子節路徑」; drawing section 「標題「圖面」標為程式產生，可搜尋」; note joins 「依 docling 位置：同欄、間距小於行高」; cross-references 「只存 metadata，不影響搜尋」.

General rules:
- Structuring is part of ingest. `sources/` Markdown and the signed revision files are not changed.
- Canonical chunk text stays a contiguous source span, with two exceptions: rule 4 drops a duplicate table header, and rule 3 joins wrapped lines. No heading line is synthesized; generated titles are metadata only.
- Every rule is generic: it names no Dexmart file, product or title. Each rule has a synthetic test that does not depend on the corpus, as well as the real-corpus counts below.
- Every rule has a counter in `report.json` `structuring`.
- Each item is a separate commit, followed by `pipeline.py update` and the tests.

1. Structure sidecar `<md>.sections.json`.
   - Written by `pipeline.py sections <dir>`, which needs the PDF, poppler and the docling structure file.
   - Bound to `markdown_sha256`, `pdf_sha256`, the structure file sha256 and the poppler version.
   - `ingest.py` only applies it. `update` fails when an active revision's sidecar is missing or stale.
   - It holds the heading levels (rule 2), the preamble split (rule 3) and the line joins (rule 3).
2. Heading levels and section path.
   - Levels are computed on the lines left after cleaning (running headers are already gone).
   - A heading with a PDF heading tag (`pdfinfo -struct-text`, `H1`…`H6`) takes that tag's level. A heading is matched to its tag by its number prefix.
   - Pre-check: CANopen 233 tags, MIT 17 tags; 0 disagreements with the numbering depth. A disagreement found later is listed in the sidecar and the report, and the tag wins.
   - A document with no tags but a table of contents (PJI, page 2 `pdftotext -layout`) takes the level from the TOC indentation.
   - A heading with neither a tag nor a TOC entry becomes a child of the previous heading that has a level. Examples: CANopen ch16 condition headings (4); MIT `範例 1–3` under 2.4; PJI `Power`, `IO`, `UART` and the like under `Interface`.
   - A heading before any levelled heading is top level (MIT `內容`).
   - Each chunk gets `section_path`, the list of titles from the top level down to its section. Every chunk of the section has it, including continuation chunks.
   - `section_title` keeps its current meaning, so the P1 item 44 benchmark check is unchanged.
   - Search text is unchanged. The ablation (path in the BM25 text vs not, BV0 and holdout, per question) runs last, on the final structure. The path is adopted only if better.
   - Known limit: PJI paths have no product name, so the path cannot fix bv0-023/024.
   - Result 2026-10-22 (claude_2, delegated): not adopted. No set improves (adopted BV0 MRR 0.537 → 0.535, holdout 0.375 → 0.333); details in `eval/results/S4-analysis.md`.
3. PJI preamble (operator 「前言區規則」), for text before the first heading in a docling document:
   - The first table becomes its own section. Its `section_title` is the table's first header cell, verbatim, with `section_title_source: "table_header"`: PJI57/106 「模組規格(Module SPEC.)」, PJI78 「規格(SPEC.)」.
   - Each docling `section_header` item in the preamble starts its own section with the text that follows it: PJI106 `Note`, PJI78 「接頭形式依不同驅動器搭配不同型式為主」.
   - Inside such a section, consecutive paragraphs are joined when docling places them as consecutive text items in the same column, with a vertical gap smaller than their own line height. This rejoins the PJI106 note.
   - A line directly before table-of-contents rows (which cleaning drops) is the TOC's title, not drawing text: it is excluded with reason `toc` like rule 5 (PJI57/106 page-2 「內容」). (Added 2026-10-22 during implementation, claude_2, delegated: the first implementation put 「內容」 into the drawing section.)
   - Everything else in the preamble goes into one section with `section_kind: "drawing"` and `section_title: "圖面"`, source `generated`. That covers dimensions, the title block, the revision table and the confidentiality notice. It stays searchable.
   - Known side effect: the same 「接頭形式…」 line is a `section_header` in PJI78 but plain text in PJI106, so it is a section in PJI78 and part of the drawing in PJI106.
4. Cross-page continued tables are merged when all of these hold:
   - Two table blocks are in the same section, with only blank lines between them.
   - They have the same column count. `\|`, `&#124;` and `&#x7C;` count as literal pipes, not column separators.
   - The second table starts on the first table's last page or the next one.
   - The headers are equal after removing whitespace, or the first header repeats a merged cell whose text equals the other header's two cells joined by a space (`Object Description | Object Description` vs `Object | Description`).
   - The second header and its separator are dropped, and the block keeps the lineage of both source blocks.
   - Pre-check count: 25 merges (23 equal headers, 2 merged-cell variants). Basic Joint Control RPDO/TPDO tables have different headers and are never merged.
5. Chapter-intro tables of contents:
   - A run of list items is tagged `toc` and excluded from search when it has two or more items and every item equals the title of a later heading in the same document. Both sides are compared after removing number prefixes (`4.3.1`, `2.1`, `1.`, `一、`) and whitespace.
   - Pre-check: exactly 11 runs in CANopen (ch 4, 5, 7, 8, 9, 10, 12, 13, 14, 16, 17.5), no partial matches.
   - The rest of the section stays (ch 9/12/13/14 intro sentence, ch16 body).
   - A section left with no body and no figure gets no chunk of its own. Examples: `17 CIA402`, and ch 4/5/7/8/10/17.5 after the list is excluded. Its title still appears in the `section_path` of its child sections. This is how 「併入下一節」 is implemented.
6. Figure-only headings (operator 「中間有圖才拆」):
   - Two consecutive headings form one heading run as now, unless an image placeholder (`<!-- image -->`, `[圖]`) sits between them in the source. Placeholders are detected before cleaning drops them.
   - With a placeholder between, the first heading becomes its own section with `has_figure: true`. Its chunk holds the heading line only, ready for image descriptions (stage 17).
   - Pre-check: 7 such pairs in CANopen ch17. Method 37/35 (P1 item 42) has no image between and stays one run.
7. Lists: an item `- a. …` (one letter and a period) directly after an ordered item `N. …` or a sibling letter item is indented as a child of that ordered item. Expected: CANopen ch6 and ch16.
8. Fenced code blocks (```` ``` ````) are one atomic block, even with blank lines inside (MIT example). They are split only by the oversized-block rule.
9. Cross-references:
   - A phrase `參考 X`, `請參考 X`, `見 X`, `see X` or `refer to X` (keyword followed by a space or colon) is recorded as a reference when X equals a heading title in the same document, compared as in rule 5 with bracketed text removed on both sides. (Changed 2026-10-22 during implementation, operator 「去掉括號再比」: exact comparison matched 1 phrase; with brackets removed 14 match, and `見 Multi-drive 指令列表 (CMD)` still matches no heading.)
   - The block gets `references: [section_index…]`. It is metadata only, for the CLI trace and later stages, and is not used in search.
   - Phrases that match no title are listed in the report.
10. #7 table header rows (operator 「移出 step 4，記成已知限制」):
    - Docling marks the CAN-frame byte-index row as data in most tables. Only 5 of 196 CANopen tables have two `column_header` rows. Header rows cannot be rebuilt deterministically, and the signed Markdown is not rewritten.
    - `header_rows` is not recorded either (changed 2026-10-22 during implementation, operator 「不記 header_rows，整項列已知限制」): of the 5 tables docling marks with two header rows, at least 2 are wrong (a data row 「DEV Rev A」 marked as header; rows 0 and 2 marked on another). The oversized-table split keeps repeating the first row and separator.
11. Invariants:
    - Every source block is in some chunk, or in `report.json` `excluded_blocks` with its reason (`toc`).
    - `relined()` keeps every line attribute (pages, level).
    - Ingest is byte-for-byte reproducible.
12. Benchmark: ground truth is remapped under P1 item 44. Expected moves:
    - 20 PJI preamble entries (BV0 18, holdout 2) move: 19 to the spec-table sections. (Written as 21 at spec time; corrected 2026-10-22 after rag-reviewer round 1, claude_2, delegated.)
    - The 20th, bv0-027's note entry, moves to the `Note` section.
    - All PJI `section_index` values shift.
    - Remap proposals for the PJI moves are scripted and checked by a separate agent. B0/B1 are re-run and changes are reported per question with the cause; they do not block.

Out of scope for S4: chunk size or overlap changes, splitting notes from tables (step 5), metadata aliases (step 6), deduplication (step 7), embedding, and any rule not listed above.

Assigned to later steps (operator 2026-10-22, 「照表分配」):
- Step 5 (chunking), scan #6: Note/intro paragraphs separated from their tables, and small trailing blocks.
- Step 6 (metadata enrichment), scan #8: 「15.2 Multidrive」 is an alias of Multi-Drive Lite.
- Step 7 (deduplication/versioning), scan #9: 34 groups of duplicate blocks.

## Chunking（切段落，舊 S5）— Step 5 chunking (PASSED 2026-10-22; rag-reviewer 通過; operator /grill-me review then 「批准」)

Operator decisions 2026-10-22:
- Intro and note paragraphs split from their tables (scan #6): 「跟表格黏在一起」.
- Scoring for chunking comparisons: 「加「證據命中」指標」 (report only, does not block).
- Adoption rule, fixed before any run: 「dev 變好且 holdout 不退步」.
- Candidates compared in this step: 「parent/child, 跨頁切分, chunk 大小」.
- Parent/child: 「小塊＝單一 block，回傳整節」.
- Page splitting (P1 item 31): 「跨 3 頁以上才在頁界切」.
- Chunk size: 「目標 800 vs 1500」, hard limit 3000 unchanged; BM25 only, re-checked at stage 8 against the chosen embedding model's input limit.
- Over-wide inferred page intervals (P1 item 34): 「維持，列已知限制」.
- Delegation: 「沿用，我只驗收」, and 「一樣用你認為最符合企業級高效率的方式處理這階段」. Decisions claude_2 takes inside these rules are marked "(claude_2, delegated)"; a new rule outside them goes to the operator first.
- Rule details written by claude_2 after the operator's choices (claude_2, delegated; the operator picked the options, not this wording): the 200-character intro limit and the 300-character tail limit (rule 1); EvidenceMRR as the single adoption number (rule 4, following 「切法比較以它為主」); the ReturnedChars@6 ≤ 18000 cap on parent/child; combining adopted candidates and re-measuring; each section's heading run indexed as its own child; table glue (rule 1) takes precedence over the page-split switch (code review 🟢, `reviews/2026-10-22-S5.md`).

General rules:
- Sections, blocks and canonical text are unchanged; only how blocks are packed into chunks changes. Chunk text stays a contiguous source span.
- Every rule is generic and has a synthetic test; every rule has a counter in `report.json` `chunking`.
- Ingest stays byte-for-byte reproducible; the hard limit holds for every chunk.

1. Table glue (scan #6, adopted by the operator's decision, not by ablation).
   - A paragraph block of at most 200 characters directly followed by a table block in the same section is never the last block of a chunk: when a chunk boundary would fall between them, the paragraph moves to the next chunk with the table. If the paragraph and the table together do not fit the block limit, nothing moves and the case is counted (`glue_skipped`).
   - When the last chunk of a section adds at most 300 characters of new blocks and appending them to the previous chunk stays within the hard limit, they join the previous chunk (the soft target may be exceeded, the hard limit never). This covers notes after a table at the end of a section.
   - Pre-check on the current index: 7 intro paragraphs split from their table, 10 continuation chunks under 300 characters (6 of them a short paragraph after a table). Merging whole short sections across section boundaries is out of scope.
   - B0/B1 are re-run and changes reported per question; they do not block.
2. Evidence metric (report only).
   - EvidenceHit@k and EvidenceMRR: rank of the first returned unit whose section is relevant and whose text contains that entry's `evidence` string.
   - ReturnedChars@6: mean characters in the top 6 returned units.
   - Added to every benchmark result; existing metrics are unchanged.
3. Candidates, each a switch measured against the post-rule-1 chunks, with B0 and the adopted config (B1-aliases+doc_product), BV0 and holdout, per question:
   - (a) Chunk size: soft target 800 instead of 1500.
   - (b) Page split: a block that would make a chunk span 3 or more pages starts a new chunk; a single block spanning 3 or more pages stays whole.
   - (c) Parent/child: every kept block, and each section's heading lines, is a child indexed with the same analyzer; children are ranked, the best child per section is kept, and the whole section (its chunks joined, overlap removed) is returned. Ties are broken by id.
4. Adoption rule (fixed before any run), on the adopted config:
   - BV0 EvidenceMRR improves, and holdout EvidenceMRR drops by at most 0.083 (one question of 12).
   - Parent/child also needs mean ReturnedChars@6 at most 18000 (6 × hard limit, the most the chunk mode can return).
   - Candidates adopted on their own are then combined and measured again; the combination is kept only if it passes the same rule against the best single candidate.
5. Results in `eval/results/S5.json` and `eval/results/S5-analysis.md`.
6. Acceptance review (operator /grill-me, 2026-10-22):
   - Adoption rule amended: BV0 section MRR and BV0 EvidenceMRR must both improve (「兩個都要變好」), holdout EvidenceMRR drops by at most one question. This replaces rule 4's single number for every later chunking comparison. Re-run: the verdicts are unchanged.
   - Tail merge kept despite bv0-052 (「保留，排名交給 dense／rerank」); revisit if stages 8 and 13 do not recover it.
   - Intro glue applies to all 14 cases, including the 7 the overlap used to repeat (「14 處一律跟表格同塊」).
   - Parent/child is re-tested once at stage 8 with the dense lane (「第 8 階段 dense 時再試一次」).
   - After BV1, the three candidates are re-run on the new sets; S5 reopens only if one passes (「重跑三個候選，只在有人通過時重開」).
   - Limits 200/300 accepted (intro paragraphs before a table in the corpus are 3–186 characters; tails 34–277).
   - Accepted as written: page split not adopted and P1 item 31 closed; glue before page split; the heading-run child and the 18000 cap; combine-then-remeasure.
   - Result 2026-10-22 (claude_2, delegated, applying rule 4): rule 1 glued 14 intros (7 of the pre-check plus 7 that only the overlap had repeated) and merged 7 tails, 0 skipped; 311 chunks. Two continuation chunks under 300 characters remain (canopen s079, s080: the last part of a split table; the previous chunk is full). None of the three candidates is adopted: adopted-config BV0 EvidenceMRR 0.484 → soft800 0.470, page split 0.480, parent/child 0.442.

Known limits: inferred lines next to hand-set lines keep the over-wide P1 item-25 page interval (P1 item 34; operator 「維持，列已知限制」).

Out of scope for S5: merging short sections, metadata aliases (step 6), deduplication (step 7), embedding (stage 8), any LLM.

## Tokenizer（斷詞，舊 R1）— Retrieval tokenizer (PASSED, frozen 2026-10-20)

Deliverables: tokenizer module + tests.

1. Retrieval normalization may use NFKC; ASCII lowercased.
2. Technical identifiers atomic: `PJI57`, `PJI106`, `3009h`, `300Ah`, `0x706`, `07-23`, `CANopen`, `SDO`, `CSP`.
3. Decimal values such as `15.5` supported.
4. Useful CJK bigrams for Chinese search.
5. Deterministic output; no external dependencies.
6. Tests cover real Dexmart-style queries and identifiers.

Out of scope for R1: BM25, boosting, CLI, benchmark.

Known and deliberately deferred (decision 2026-10-20): `Nm` / `N.m` / `N·m`, `μ` / `u`, simplified/traditional terminology, product aliases, hex notation equivalence. These belong to later normalization / expansion ablations, added only after a benchmark case shows the failure. Do not change R1 to fix them.

## Benchmark-1（第一版考題，舊 BV0）— Benchmark V0 (started 2026-10-20)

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

## Benchmark-2（150 題，舊 BV1）— Benchmark expansion (PASSED 2026-10-22; rag-reviewer round 2 通過; operator 「批准」)

Operator 2026-10-22: 「出題容易，每題 ground truth 要對到正確的 section 才費工。而且題庫品質決定後面每個 ablation 可不可信，不能趕。還是增加題庫」. Decisions:
- Old questions: 「全部併入 dev，holdout 全新出」. BV0 (55) and holdout_b1 (12) become dev; holdout_b1 has been read (B1 decision 12), so it is not blind.
- Size: 「dev 約 100、holdout 50」. About 85 new questions: about 35 dev and 50 holdout. One holdout question is then 0.02.
- Ground truth: 「出題→程式檢查→盲驗 agent」.
- Human check: 「隨機抽 15 題＋所有答案有爭議的題」.
- Allocation: 「分層：每份文件有下限，重點題型加重」.
- Phrasing: 「模擬客戶口吻」.
- Holdout: 「程序封存，只看總分」.
- Agent-written, not real customer questions (P1 item 35 (2), 「繼續用 agent 出題」).

Rules:
1. Schema and categories as BV0 (rules 2, 3, 5); the BV0 must-include cases stay in dev. `benchmark.py --validate` passes on both files.
2. Writing. A writer agent reads one section's source text (from `index/chunks.jsonl`, never from retrieval results) and writes the question, the category, the entities and a verbatim `evidence` string from that section. Customer phrasing: Traditional Chinese first with some English, colloquial, model names written in varied forms (pji57, PJI-57); copying a document sentence as the question is not allowed. Unanswerable and clarify questions (`ambiguous`, `unsupported`, `escalation`) are about 15%.
3. Allocation: each product document (PJI57, PJI78, PJI106, MIT) gets at least 12 questions across dev and holdout combined (old and new); the rest follow content volume (CANopen most). cross_product_disambiguation, technical_identifier and natural_language_paraphrase are weighted up.
4. Program check: the evidence string occurs in the claimed section; if it also occurs in other sections, the question is flagged.
5. Blind verification: a second agent gets only the question (no evidence, no section) and searches the corpus text for every section that answers it. If its sections differ from the writer's, the question goes to the operator. Agreed extra sections are added as additional `relevant` entries.
6. Human check: the operator reviews 15 random new questions plus every disputed one. A high error rate in the sample means the batch is redone.
7. Holdout sealing: holdout questions are written and verified by agents. The main thread does not read their text. Scoring prints only aggregate numbers for the holdout, and per-question holdout rows are not written to the repository. This is a procedure, not a technical lock; rag-reviewer checks it.
8. New files: dev `eval/benchmark_v1_dev.jsonl` (old 67 plus new dev), holdout `eval/holdout_v1.jsonl`. After BV1, B0/B1/S5 results are re-run on them; adoption gates use the new holdout. (Details claude_2, delegated.)

Out of scope for BV1: retriever or chunking changes, threshold choice, LLM answer generation.

Result 2026-10-22 (claude_2; operator review 「A 照建議、B 照建議、C 全部 ✅ 先這樣吧到時候最終還會重出一次題給他答」):
- Files: `eval/benchmark_v1_dev.jsonl` 102 questions (BV0 55 + holdout_b1 12 + new bv1-001..035), `eval/holdout_v1.jsonl` 50 questions (ho2-001..050). `eval/benchmark_v0.jsonl` and `eval/holdout_b1.jsonl` removed (git history keeps them). Product documents across both sets: pji57 28, pji78 30, pji106 27, mit 26 relevant entries; canopen 73.
- Blind verification covered all 152 questions, including the old 67 (claude_2, delegated: an old ground truth with a missed section lowers every score). Agreement: old 53/67, new dev 34/35, holdout 41/50. Section A (dev, claude_2's recommendations) and section B (holdout, recommendations by a separate agent; claude_2 did not read them) were approved as recommended; 15 random new questions (6 holdout) were checked by the operator, all correct. Review sheet: `reviews/2026-10-22-BV1-operator-check.md` (holdout text removed 2026-10-22, see the decision below).
- Changes from adjudication: dev 11 questions (sections added or removed, W2-12 reworded); holdout 5 questions (one reworded because the CANopen document contradicts itself on the InhibitTime unit; added to `docs/pdf-issues-for-engineering.md`).
- Results files use the set names `dev` and `holdout`; holdout results keep only aggregates (`retrieve.seal`), and `pipeline.py update` prints only question ids for holdout problems. The S5 adoption rule now allows a holdout drop of one question at the holdout's size (1/42 answerable ≈ 0.024) instead of the fixed 0.083 (claude_2, delegated, from 「不退步超過一題」).
- S5 re-validation on BV1 (operator 「重跑三個候選，只在有人通過時重開」): none passes (dev EvidenceMRR soft800 −0.012, page split −0.009, parent/child −0.072); S5 stays closed.
- Disclosures: (1) the agent applying section B reported the topics of 5 holdout questions to the main thread (no question text); those 5 are not fully sealed from claude_2. (2) Holdout scores are higher than dev (adopted EvidenceMRR 0.604 vs 0.511); the holdout may be phrased closer to the documents. (3) 9 old questions keep evidence strings shorter than 8 characters (rule 2's minimum is for new questions). (4) The operator plans a final, freshly written test set at the end (「到時候最終還會重出一次題給他答」).
- Observation for a B1 decision: with BV1, `terms` on (config B1) beats the adopted config on both sets (dev EvidenceMRR 0.571 vs 0.511, holdout 0.661 vs 0.604).

Decision (2026-10-22, operator, after rag-reviewer round 1 「有條件通過」; `reviews/2026-10-22-BV1.md`):
- Holdout contamination: 「替換這 9 題」. The list had 9 entries but only 8 distinct questions (ho2-039 was both a dev-overlap question and one of the 5 whose topics leaked). Replaced: ho2-036, 039, 040, 043 (shared facts or evidence with dev) and ho2-001, 014, 027, 045 (topics leaked to claude_2). A new writer agent read dev and the remaining holdout and wrote 8 questions with the same category, gate, answerability and documents (stratification unchanged), each testing a fact no dev question tests; program check 0 problems; blind verification 8/8 agree, so no operator adjudication was needed. New ids ho2-051..058. One draft (for ho2-014) was rewritten before blind verification ended because the verifier's reply hinted at its topic; the rewrite was verified by a fresh verifier. Some PJI replacements use a section that dev also uses (the PJI documents are short), always with a different fact and evidence string. The writer's self-audit (closest dev question per new question) stays outside the repository.
- Review sheet: 「repo 裡只留題號和裁決」. `reviews/2026-10-22-BV1-operator-check.md` keeps section A and only ids and decisions for B and C; the full version is at `/home/ben/dexmart-rag-sealed/2026-10-22-BV1-operator-check-full.md`. Git history (commits 594cc10..3502790) still contains the full sheet; claude_2 does not read those versions (procedural seal).
- Non-answerable share: 「接受，以合計為準」. New dev 4/35 (11.4%); dev and holdout combined 14.1% meets rule 2's "about 15%".
- `terms`: 「列為下一階段的第一個 ablation」. Re-testing `terms` against the adopted config is the first ablation of stage 6 (B4), with a per-question review, before any routing change. B1 item 8 stays in force until then.
- Re-run after the replacement: adopted config holdout EvidenceMRR 0.589 (was 0.604), MRR 0.598; B1 (`terms` on) holdout EvidenceMRR 0.651. Dev unchanged. Relevant entries across both sets after the replacement: pji57 28, pji78 29, pji106 27, mit 25, canopen 71 (the Result paragraph's numbers are from before; claude_2, delegated). S5 candidates still fail the adoption rule (dev EvidenceMRR soft800 −0.012, page split −0.009, parent/child −0.072); S5 stays closed.

Operator decision (2026-10-22): BV1 accepted (「批准」) after rag-reviewer round 2 通過. Next stage: 6 (B4), starting with the `terms` re-test.

## Filter（依產品過濾，舊 S6）— Stage 6: B4 product routing + metadata enrichment (PASSED 2026-10-22; rag-reviewer round 2 通過; operator 「批准」)

Operator 2026-10-22 (/grill-me, all recommended options), then 「你幫我決定好了我只驗收成果 中間流程步驟驗證就交給你」: claude_2 decides the remaining details and runs every verification; the operator accepts the result. Covers Planned-order stage 6 and audit step 6 (Metadata Enrichment).

1. `terms` re-test first (BV1 decision): adopted config (aliases + doc_product) vs adopted + terms, with the S5 adoption rule (dev EvidenceMRR and dev MRR both improve; holdout EvidenceMRR drops at most one question). Contamination is not a gate here; the product filter (item 4) addresses it and is measured after. Per-question changes on dev are listed. If adopted, `terms` is part of the base config for items 4–5. Operator: 「照 S5 規則，混入交給 B4」.
2. Metadata enrichment: every chunk carries its revision's `product_id` (null when absent), `doc_type` and `audience` from `corpus.json`. `update` rejects an active revision whose `product_id` presence does not match its `doc_type` (a `product_spec` must have one; `protocol` and `third_party` must not), in addition to the existing allowed-value checks. No other new metadata fields. Operator: 「只做 B4 用得到的＋自動檢查」.
3. Access control before retrieval: a query from an external customer is answered from chunks with `audience: external` and a `doc_type` other than `third_party` only; any other or missing value is excluded (fail closed). The index for external queries never contains them, and every index build goes through one function. A test with a fake internal chunk and a fake third-party chunk proves it (no such document exists today; Planned-order stage 6: 「third-party excluded before retrieval」). All benchmark runs are external queries. Operator: 「現在做，用測試驗證」.
4. Product filter (switch `product_filter`): products named in the query are found only with `product_registry.json` aliases (same token-boundary matching as B1). When at least one product is found, chunks with a `product_id` outside the found set are removed from the candidates; chunks without a `product_id` (protocol documents CANopen and MIT) are always kept. No product found: no filter. Two or more products: all are kept. The filter is applied to the full scored list before the top 6 are taken. Every query records its route (products found, filtered or not). Scoring statistics (IDF, average length) stay those of the full external index. Operator: 「只在型號明確時篩掉其他產品規格書」, 「協定文件永遠保留」.
5. Search prefix (switch `prefix`, P1 item 38 (d), BM25 side): the search text of each chunk is document title + section path + chunk text; chunk `text` (evidence) unchanged; no LLM. Ablated separately from item 4. Operator: 「一起做，獨立比較」.
6. Adoption (items 4 and 5 each, and both together): the S5 rule, plus three safety checks on dev and holdout, grouped by the benchmark's `entities.products`: (a) single-product questions: mean Contamination@6 not higher than the pre-S6 adopted config (aliases + doc_product), so adopting `terms` cannot loosen this check; for configs with the filter, every single-product question whose product the router found has Contamination@6 = 0; (b) questions naming two or more products: no question's evidence rank gets worse; (c) questions naming no product: EvidenceMRR not lower than the base. Operator: 「S5 規則＋三個安全檢查」. Combination (fixed before any run, claude_2, delegated): each switch is tested alone against the base; a switch that fails is not adopted; if both pass, both are adopted only if the combination also passes all checks against the filter-only config, otherwise only the filter. If the final config's dev or holdout Contamination@6 is higher than the pre-S6 config, the result report says so (it does not revert `terms`). In the current sets no single-product question lists a protocol document as forbidden (dev 46, holdout 18 single-product questions), so the filter can reach zero; the holdout has no question naming two products, so check (b) applies to dev only.
7. Results in `eval/results/S6.json` (holdout aggregates and counts only), byte-identical across runs; `python3 retrieve.py --s6`.

Out of scope for S6: boosts or score weights (B3), asking the customer which product (stage 14 Gate), more metadata fields, dense retrieval, routing by protocol per product (would need an engineering-confirmed product-to-protocol table).

Details (claude_2, delegated): the prefix format; the route record format; the S5 results keep their original base config (aliases + doc_product) so `S5.json` stays reproducible.

Result 2026-10-22 (claude_2; `eval/results/S6.json`, `python3 retrieve.py --s6`, byte-identical across runs):
- Rule 1, `terms`: adopted. Dev EvidenceMRR 0.511 → 0.571 (+0.059), MRR 0.532 → 0.601 (+0.069); holdout EvidenceMRR 0.589 → 0.651. Dev per question: 15 better, 3 worse (bv0-049, ho1-006, bv1-026, each one or two ranks), 12 single-product questions more contaminated. This supersedes B1 item 8 (`terms` off), dated 2026-10-22.
- Rule 4, product filter: adopted (base = adopted + `terms`). Dev EvidenceMRR 0.571 → 0.583, MRR 0.601 → 0.613; holdout unchanged (0.651). Per question: dev 5 better, 0 worse; holdout 0 worse. Contamination@6: dev 0.194 → 0.028, holdout 0.259 → 0.083, below the pre-S6 config (0.125 / 0.167). Safety checks: the router found the product in 43 of 46 dev and 15 of 18 holdout single-product questions, and all of those have Contamination@6 = 0; questions naming no product are unchanged.
- Rule 5, prefix: not adopted. It improves ranking most (dev EvidenceMRR +0.092, MRR +0.085, holdout +0.014) but fails check (a): dev single-product Contamination@6 rises from 0.123 to 0.152 above the pre-S6 0.123 reference. Because it fails alone, the combination is not tested for adoption (rule 6, fixed before the run). For the record only: filter + prefix measured dev EvidenceMRR 0.675 and holdout 0.665, with contamination as low as the filter alone. Re-testing the prefix on top of the filter is an operator decision.
- Adopted config: `retrieve.DEFAULT` = aliases + doc_product + terms + product_filter.
- Known limit: 3 dev single-product questions are not routed because their model spelling is not a registry alias (「57 那顆」, 「PJI-57」, 「78 的」); the registry is not extended from failing benchmark questions (B1 item 2). Spelling variants such as `PJI-57` belong to identifier normalization (stage 11, B2).
- Review round 1 handling (claude_2, delegated; `reviews/2026-10-22-S6.md`): `visible` uses an allow-list (`doc_type` must be `product_spec` or `protocol`), following item 3's 「any other or missing value is excluded」; `update` rejects a null, blank or unregistered `product_id`; parent/child children inherit `product_id` so the filter applies when parent/child is re-tested at stage 8; `pipeline.py update` reports the adopted config as `S6-adopted` in `B1.json`.
- Access control: all 311 chunks are external and none is third-party today, so the filter removes nothing from the current corpus; tests prove internal, third-party and unlabeled chunks are excluded.

Operator decision (2026-10-22): S6 accepted (「批准」). Prefix: 「前綴照你建議」. The prefix on top of the adopted config (aliases + doc_product + terms + product_filter) is re-tested as the first ablation of the next stage, with the rule fixed now: the S5 rule plus S6 checks (a)–(c) against `S6-adopted`, check (a) still referenced to the pre-S6 config. The measured S6 numbers for filter + prefix are known, so this re-test is not blind on the holdout aggregate; it is recorded for the operator in the result.

## Trace（查詢工具，舊 S7）— Stage 7: retrieval CLI with trace and prompt (PASSED 2026-10-22; rag-reviewer 通過; operator 「批准」)

Operator 2026-10-22: 「開始第 7 階段」; details delegated (「你幫我決定好了我只驗收成果」). Planned-order stage 7: a CLI that prints the evidence and the prompt and does not call any LLM; PROJECT_CONTEXT §十四 (one retrieval entry point with a trace; the CLI has `--trace`; the trace answers 「為什麼這段 evidence 被找到？」). All items below are claude_2, delegated.

1. Prefix re-test first (S6 operator decision): `S6-adopted` vs `S6-adopted` + `prefix`, with the S5 rule plus S6 checks (a)–(c), (a) referenced to the pre-S6 config. Adopted only if all pass. Results `eval/results/S7.json` (holdout aggregates only), byte-identical across runs; `python3 retrieve.py --s7`.
2. One entry point `retrieve.retrieve(query, k=6, switches=DEFAULT, audience="external")` returning a result with the hits and a trace: the switches, the audience, the query tokens (R1 tokens and concept tokens), the route (products found, filtered or not), the number of candidate chunks before and after the product filter, and per hit its score and the score contribution of each matched query token. The benchmark and the CLI use the same scoring code (`BM25`).
3. `cli.py "問題" [-k N] [--trace] [--prompt]`: default output is one line per hit (rank, score, chunk_id, document title, section title, pages) followed by the chunk text shortened to one line. `--trace` adds the trace. `--prompt` prints the full prompt a future generator would receive: answer rules (answer only from the evidence below; never estimate a specification value; say it cannot be confirmed when the evidence does not contain it; cite only the given chunk ids), each evidence chunk in full with its chunk_id, document title, section and pages, then the question. Output is plain text, deterministic. The CLI answers external queries only.
4. No LLM call, no network access, no generator provider (stage 15). No Gate, threshold or abstain decision (stage 14).
5. Tests: the CLI prints the hits of `retrieve()`; `--prompt` contains the rules, every hit's chunk_id and full text, and the question; the trace's token contributions add up to the hit score; a query naming a product shows the route; `retrieve()` returns the same ranking as the benchmark path.

Out of scope for S7: answer generation, web chat, JSON or HTTP output, Gate, new retrieval features other than the item 1 re-test.

Result 2026-10-22 (claude_2):
- Item 1, prefix: adopted. Dev EvidenceMRR 0.583 → 0.675, MRR 0.613 → 0.699; holdout EvidenceMRR 0.651 → 0.665. All S6 checks pass (single-product Contamination@6 dev 0.029, holdout 0.083, under the pre-S6 0.123 / 0.167; routed single-product questions all clean; no-product EvidenceMRR dev 0.606 → 0.669, holdout 0.615 → 0.647). Dev per question: 19 better, 2 worse (bv0-007 evidence rank 1 → 3; bv0-019 6 → out of the top 6). Holdout: 8 changed, 3 with a worse evidence rank; holdout Hit@1 0.595 → 0.571 (one question). As recorded at the S6 decision, the holdout aggregate for this config was already known from S6. `retrieve.DEFAULT` = `S7-adopted` (aliases + doc_product + terms + product_filter + prefix); `update` reports it in `B1.json`.
- Items 2–3: `retrieve.retrieve()` and `cli.py` as specified. Example finding from the trace (not fixed here, ranking work belongs to later stages): 「OMS1 額定扭力多少」 ranks a CANopen torque-unit section above the PJI78 spec table, partly through the CJK bigram 「定扭」 and the `rated`/`torque` concept tokens.

Operator decision (2026-10-22): S7 accepted (「批准」) after trying the CLI.

## Dense-1（語意搜尋，舊 S8）— Stage 8: dense retrieval lanes (PASSED 2026-10-24; rag-reviewer 通過 after round 2; operator 「對，照做」)

Operator 2026-10-22: 「三個都試可以嗎」 (three local embedding models) plus the Gemini embedding API (Planned-order decision 2026-10-21); details delegated. Goal: measure dense (meaning-based) retrieval on the same benchmark and pick the lanes that go into fusion (stage 9). Nothing in `retrieve.DEFAULT` changes in S8; adoption into the answer path happens at stage 9 with the S5 rule.

1. Models (one at a time; licence and current model id checked from the model card at download, recorded in the result): local `BAAI/bge-m3`, `Qwen/Qwen3-Embedding-0.6B`, `intfloat/multilingual-e5-small`; API: the current Gemini embedding model from Google's model list (sending the corpus approved 2026-10-21). Local models run on CPU in `.venv` via `sentence-transformers` (pinned in `requirements-embed.txt`), with each model's own query/document prompts (the prompts in use are printed by name and recorded). Precision fixed per model so free memory never changes results: bf16 for bge-m3 and Qwen3-Embedding-0.6B (fp32 weights alone would exceed the machine's free memory), fp32 for multilingual-e5-small. `embed.py` refuses to load a model when available memory is below its need instead of swapping. `max_seq_length` is set explicitly per model (long-context models: enough for the 3000-character hard limit plus the prefix) and recorded.
2. Representation: every visible chunk (`retrieve.visible`, so access control applies) is embedded twice: (a) chunk text, (b) document title + section path + text (the embedding-side prefix, P1 item 38 (d)). Per model, the number of chunks longer than its input limit (truncated) is reported.
3. Vectors and benchmark query vectors (dev and holdout) are computed once by `embed.py` and stored under `index/embeddings/<model>/` (gitignored), keyed by text sha256 so an unchanged text is never re-embedded; the store holds hashes and vectors only, never text (holdout question text must not land in `index/`). `embed.py` reads chunks only through `retrieve.load_chunks()` (the path that sends text to an external API). The API key is read from `.env`, sent only in a request header, and never printed or written.
4. Dense search (`retrieve.py`, stdlib): cosine similarity over the stored vectors; access control (S6.3) applies, and the product filter (S6.4, adopted) is on, applied before the top-k cut, ties broken by chunk_id, exactly as in BM25. Each model × representation is scored on dev and holdout with the same metrics; results `eval/results/S8.json` (holdout aggregates only), byte-identical across runs from the same stored vectors.
5. Selection for stage 9 (fixed before any run): per provider group (local, API), the config with the highest dev EvidenceMRR goes to stage 9; ties go to the smaller model. Holdout numbers are reported, not used to choose. Also reported per config: questions whose evidence BM25 (`S7-adopted`) misses in the top 6 but the dense lane finds, and the reverse (whether the lanes complement each other); bv0-052's evidence rank (S5 follow-up).
6. Parent/child re-test (S5 operator decision 「第 8 階段 dense 時再試一次」): with the selected local model, blocks and heading runs embedded as children, the best child per section returns the whole section (S5 rule 3(c)); measured against the selected local config with the S5 rule and the 18000-character cap. Reported; adoption at stage 9 together with fusion.
7. Tests: cosine search on toy vectors; product filter and access control in the dense lane; the cache skips unchanged texts; S8.json sealing.

Out of scope for S8: fusion / RRF (stage 9), rerank, Gate, CLI changes (the CLI gets the dense lane when fusion is adopted), changing chunking or BM25.

Decision (2026-10-23 / 2026-10-24, operator, after the S8 reviews; `reviews/2026-10-23-S8.md`):

8. Gemini truncation (item 2) measured once with the API's `inputTokenLimit` and `:countTokens` (operator 2026-10-23: 「實際量一次」). The measurement sent the chunk text (both representations) and all 152 benchmark questions, holdout included, to the Gemini API once more; the same texts had already been sent when the vectors were embedded, so no new kind of data left. Result: limit 8192 tokens, 0 truncated for text, prefix and questions. Ratified by the operator 2026-10-24.
9. Selected for stage 9 by the S8.5 rule: local `qwen3:prefix`, API `gemini:prefix` (reference only, see Planned order 2026-10-23). Parent/child with the dense lane not adopted (dev EvidenceMRR −0.0046).

## Fusion（合併兩種搜尋，舊 S9）— Stage 9: fusion (RRF) of lexical and dense lanes (PASSED 2026-10-24; rag-reviewer round 3 有條件通過, triage fixes applied; operator 「好，S9 PASSED」)

Inputs decided by the operator 2026-10-23 (Planned order): candidate local models, Gemini as reference only, precision by measurement, the local selection rule. Spec details below are claude_2's (delegated, MILESTONES since S6). Goal: combine the BM25 lane (`S7-adopted`) with one local dense lane by Reciprocal Rank Fusion, pick the local model by the fixed rule, and decide with the usual adoption rule whether fusion enters the answer path.

1. New local models in `embed.py`, as in S8 (revision pinned, licence from the card, `max_seq_length` 4096, truncation counted, prompts recorded, both representations): `microsoft/harrier-oss-v1-0.6b` (MIT; query prompt = the card's `web_search_query` instruction, no document prompt) and `ibm-granite/granite-embedding-311m-multilingual-r2` (Apache-2.0; no prompts, as its card sets).
2. Precision (measured 2026-10-24 on 8 prefix chunks, length quantiles 10–100 %, before item 1 ran): harrier fp32 encode 43.8 s / peak 3.85 GB vs bf16 130.6 s / 1.61 GB; granite fp32 11.9 s / 2.31 GB vs bf16 44.7 s / 1.33 GB; cosine fp32 vs bf16 ≥ 0.998. Rule: fp32 when it fits the `embed.py` memory threshold and is faster, so both run in fp32. S8 models keep their stored bf16 vectors.
3. Fusion: each lane ranks after access control and the product filter (as in S6 / S8); RRF score = Σ 1 / (60 + rank) over the two lanes, each lane cut at its top 50, equal weights, ties by `chunk_id`, top 6 scored. k, depth and weights are fixed, not tuned on the benchmark.
4. Configs scored on dev and holdout with the S8 metrics: BM25 alone; each local model × prefix alone; BM25 + each local model × prefix fused (qwen3, bge-m3, harrier, granite); BM25 + `gemini:prefix` fused as a reference only (stored vectors, nothing sent, never selected).
5. Local selection (operator 2026-10-23): highest fused dev EvidenceMRR; every fused config whose paired bootstrap 95 % interval of the per-question EvidenceRR difference against it includes 0 is tied (10 000 resamples, seed 0, dev answerable questions); the smallest model of the tied group wins, then the faster query encoding (item 7). Holdout reported only.
6. Adoption: the selected fused config vs `S7-adopted` with the S5 rule plus the S6 checks (a)–(c), as in S6 / S7. If adopted, `retrieve.DEFAULT` becomes the fused lane and `retrieve.retrieve()` / the CLI use it (the model is loaded locally; no network); the trace shows each lane's rank and the RRF score per hit.
7. Speed, per local model in fp32 on this machine: load time and median time to embed one benchmark question. Reported; used only as the item 5 tie-break.
8. Results `eval/results/S9.json` (holdout aggregates only), byte-identical across runs; `python3 retrieve.py --s9`. Per-question changes vs `S7-adopted` on dev; complementarity as in S8.
9. Tests: RRF on toy rankings (order, tie by chunk_id, a chunk found by one lane only); product filter and access control after fusion; bootstrap tie group on toy numbers; S9.json sealing; S8 result unchanged by the new models.

Out of scope for S9: tuning k / depth / weights, three or more lanes, rerank (13), B3 / B2, Gate (14), vector DB, sparse bge-m3 output, sending data to any external API.

Decision (2026-10-24, operator, after the S9 reviews; `reviews/2026-10-24-S9.md`):

10. "Adopted" in item 6 is the rule's verdict: when the pre-registered rule says adopt, `DEFAULT` switches without a separate sign-off; PASSED still needs the operator. `retrieve.py` / `cli.py` may load the local query encoder (Global constraints exception). `bm25+granite` enters the answer path as the rule selected it; the four local models are compared again when the benchmark grows (BV2). The edit blocked by the environment overnight is made with the operator present.
11. Gemini: no new data is sent in development either (「先不使用」). The stored Gemini vectors stay a reference line until the benchmark changes, then the reference stops. Amended by the operator 2026-10-24 (「我想看gemini用新題庫」, then 「送全部 446 題，只當參考」): the v2 benchmark questions (dev and holdout, written from the manuals, no customer data) are sent once to Gemini so the reference line exists on v2; no documents are sent (all chunk vectors are already stored); Gemini stays a reference only, never a selection candidate or part of the answer path.

## Benchmark-3（600 題，舊 BV2）— Benchmark expansion to about 600 questions (PASSED 2026-10-24; rag-reviewer round 3 有條件通過 with no findings; operator 「BV2 PASSED」 after reading the 30-question sample)

Operator 2026-10-24 (Planned order 9b, S9 decisions 10–11): about 600 questions in total, written by Claude agents that see only the documents, half dev and half a new sealed holdout, before B3; no customer questions from `../chat-bot` (「先不用chatbot的題目」); no Gemini. Policy answers the same day: the old holdout becomes dev (「改當開發題」); writer / verifier disagreements go to a third agent (「第三個代理裁決」); the operator checks 30 questions (「隨機 30 題」; how they are drawn is item 10). Spec details are claude_2's (delegated); spec review and triage in `reviews/2026-10-24-BV2-spec.md`. Goal: enough questions per category that later stages (B3, B2, rerank, Gate) can show real differences; the S9 model choice is re-checked on the new sets.

Rules are BV1 rules 1–7 except where stated (BV1 rule 8 is replaced by items 2 and 11).

1. Sizes. Dev about 300 = all 152 v1 questions (102 dev + the 50 old holdout, which has gated S6, S7 and S9 and is no longer blind) + about 150 new. Holdout about 300, all new. One holdout question is then about 0.004 (about 250 answerable).
2. Files. New `eval/benchmark_v2_dev.jsonl` and `eval/holdout_v2.jsonl`; the v1 files stay frozen, and S6–S9 results keep reading v1, so their byte-identical checks still hold. New stages from B3 on score on v2. `benchmark.py --validate --file <path>` passes on both v2 files, and on any file whose name starts with `holdout` it prints question ids only. `pipeline.py update` covers the v2 files with the same sealing. v2 scores are not comparable with v1 scores.
3. Allocation of the about 450 new questions: at least 30 new single-product questions each for PJI57, PJI78, PJI106 and MIT (cross-product questions do not count toward this; the documents are 7–9 k characters); the rest from CANopen (192 sections, 56 used by v1). Each document's new questions are split between dev and holdout in the ratio of the new set sizes (about 1 : 2). A writer who runs out of distinct facts reports the shortfall and does not write a duplicate.
4. Categories on dev (old plus new), minimums: technical_identifier 50 (B3); cross_product_disambiguation 25; natural_language_paraphrase 40; protocol_howto 30; `ambiguous` 15, `unsupported` 15, `escalation` 10 (B5 Gate thresholds come from dev score distributions; fused retrieval always returns hits). `entities.identifiers` holds identifiers as written in the question (object indices, parameter numbers, CAN ids, byte strings, model names), never protocol names. At least 15 technical_identifier questions write an identifier in a different notation from the document (`0x706` / `706h`, `07-23` / `0723`, `PJI-57`); their `notes` carry `doc_form:<string>`, and validate checks that the string occurs in the evidence section and not in the question (B2). known_errata only from entries in `docs/pdf-issues-for-engineering.md`, gate ESCALATE (BV0 decision 6). Holdout follows the same category shares as the new dev questions.
5. Writers (as BV1 rule 2): Sonnet agents on high effort. Each writer reads only the source text of its assigned sections (from `index/chunks.jsonl`), never the retriever, its results, or any existing question. known_errata writers get assigned entry ids from the issues file, each entry used once across dev and holdout; `unsupported` / `ambiguous` writers get the product list and the category brief only. Writers take one of four roles, spread across sets and documents: a customer new to the product, a system integrator writing CAN code, a distributor or sales contact, a maintenance technician; the role is recorded in `notes` as `role:<r>`. Phrasing as BV1 (Traditional Chinese first, colloquial, varied model names; no copied document sentence). Evidence strings of new questions have at least 8 characters (validate checks it).
6. Program check (BV1 rule 4) plus: within the same (doc_id, section_index), no evidence string of a holdout question equals, contains or is contained in an evidence string of any dev question or of another question in the same set (containment counts only when the shorter string has at least 8 characters); flagged questions go to item 8.
7. Blind verification (BV1 rule 5) by a separate Sonnet agent that reads corpus text only, never the retriever or its results. Disagreements go to a third Sonnet agent that took part in neither writing nor verifying the question; it reads the question, both answers and the sections, and decides: keep (with the agreed `relevant` set), rewrite, or drop. Only questions it cannot settle go to the operator. A rewritten question is blind-verified again.
8. Same-fact check: a separate agent (it may read dev and the holdout) compares each new holdout question with dev and with the rest of the holdout, and each new dev question with v1 and the other new dev questions, and replaces those that test a fact already tested, or that item 6 flagged (pilot 2026-10-24: a new dev question repeated a v1 fact). Replacements are blind-verified again; at most 2 attempts per question, then it is dropped. The agent returns ids and counts only.
9. Holdout sealing (BV1 rule 7) at this scale: holdout writer, verifier, adjudicator and same-fact agents write their files directly and return only ids and counts to the main thread, never question text or topics. The holdout part of the operator sheet goes to `/home/ben/dexmart-rag-sealed/`, outside the repository.
10. Operator check: 30 new questions drawn with a fixed seed, 20 from questions where writer and verifier agreed and 10 from adjudicated ones, split dev / holdout by share (about 10 / 20), plus every question the adjudicator could not settle. More than 3 wrong of 30: stop, redo the writer role, document or category where the wrong ones concentrate, then draw a new 30. (With 30 questions, 3 wrong still allows a true error rate up to about 25 %; this is the limit of the sample size.)
11. Re-scoring after BV2: embed the new questions with the four local models (qwen3, bge-m3, harrier, granite; stored vectors, local only); score the S9 configs on v2; apply the S9 item 5 selection rule. If another fused config wins, the S5 rule plus the S6 checks against the current `bm25+granite` decide the switch (decision 10). The Gemini reference stops (decision 11: no vectors exist for the new questions). (Corrected 2026-10-24, operator: the reference does not stop. The operator's 2026-10-24 amendment, recorded in S9 decision 11 (「我想看gemini用新題庫」, 「送全部 446 題，只當參考」), sent the v2 questions once to Gemini as a reference line only (`eval/results/gemini_v2.json`; `reviews/2026-10-24-gemini-v2.md`). Gemini's input-length limit / truncation was not measured on the v2 questions (「未量」; the longest dev question is 69 characters against the 8192-token limit measured in S8 decision 8), and no further data is sent.) Dev scores are also reported separately for v1-origin and new questions. Results `eval/results/BV2.json` (holdout aggregates only), byte-identical across runs.
12. Tests: validate on both v2 files; holdout validate output prints ids only (toy file); the evidence-overlap check of item 6 on toy data; sealing of BV2.json; v1 result files unchanged.

Out of scope for BV2: retriever or chunking changes, thresholds, B3 / B2 work, LLM answer generation, customer questions, sending data to any external API.

Result 2026-10-24 (claude_2; build log `reviews/2026-10-24-BV2.md`):
- Files: `eval/benchmark_v2_dev.jsonl` 300 (152 v1 + 148 new bv2-), `eval/holdout_v2.jsonl` 298 (ho3-). Dev minimums met: technical_identifier 71 (32 with doc_form), cross_product 26, paraphrase 51, protocol_howto 50, ambiguous 16, unsupported 18, escalation 14, known_errata 8 (bv2-105 turned into known_errata after the BV2 review: its documents contradict themselves). Holdout known_errata 6. Each erratum entry is used by one question across dev and holdout (item 5, tested); an errata sweep after the review had found more questions touching the same entries, and those were rewritten to ask uncontested facts and blind-verified again (2026-10-24, review rounds 1-2). Because only 11 distinct entries exist, holdout known_errata (2.0 %) is below the new-dev share (3.4 %); item 5 takes precedence over item 4's "same shares" here. New single-product questions per document (dev + holdout, cross-product not counted as item 3 says): pji57 33, pji78 31, pji106 35, mit 30 (corrected 2026-10-24 after the BV2 review; the first count 44 / 39 / 49 / 30 included cross-product questions that hit one document). Evidence overlap holdout vs dev 0 (also tested on the real files). 31 dropped, 1 unsettled (in the operator sheet).
- Process: 29 writer batches, blind verification, adjudication, same-fact pass (251 of 450 new questions replaced: the product documents are small and v1 tests many facts), a repair after a tool bug (decisions re-applied to replaced rows; fixed, all replacements re-verified), a holdout top-up (2 batches), and an independent audit of every new question (46 corrected, re-verified).
- Re-scoring (`eval/results/BV2.json`, byte-identical; S8 / S9 unchanged): the four fused configs are still tied (bootstrap intervals include 0), so the rule keeps `bm25+granite`; no switch. Fusion vs BM25 on v2: dev EvidenceMRR 0.663 → 0.726, holdout 0.603 → 0.671; S5 rule and S6 checks pass. Observation: `bm25+bge-m3` has the highest point estimate on both sets (dev 0.744, holdout 0.707) but is inside the tie.

Operator decisions at acceptance (2026-10-24):
1. Item 5 (each erratum entry once) takes precedence over item 4's category shares for known_errata (「每個錯誤只出一題」).
2. Result paragraphs are records: claude_2 updates them without asking; spec text still needs the operator (「核准，以後結果段不用問我」).
3. Answer path keeps `bm25+granite` as the rule selected; every later stage re-runs the four-model comparison on v2 and records `bm25+bge-m3`, and the rule switches the model when another one wins outside the tie (「繼續 granite，每階段都記錄 bge-m3」).
4. Live query encoder memory gate: refuse with a message when available memory is below the model's need, as `embed.py` does (「記憶體不夠就拒絕並提示」); built and reviewed separately, accepted together with B3.
5. Each stage stops for operator acceptance before the next one starts (「我希望是每個Section驗收」); B3 runs automatically up to acceptance.

## BM25-3（型號精確比對，不採用，舊 B3）— Stage 10: exact technical identifier scoring (PASSED 2026-10-24, no candidate adopted by the rule; rag-reviewer 通過; operator 「B3 PASSED」; spec review `reviews/2026-10-24-B3-spec.md`)

Operator 2026-10-24 (BV2 acceptance): B3 runs automatically up to acceptance, spec details delegated to claude_2; each stage stops for acceptance. Goal: questions that write an object index, parameter number, CAN id or byte string get the paragraph that contains exactly that identifier first, on the fused answer path (`bm25+granite`), without hurting other questions. Scored on v2 (BV2 item 2).

Measured before writing (dev only, `bm25+granite`, 2026-10-24; these dev diagnostics informed the candidates, so the holdout is the blind check): technical_identifier EvidenceHit@1 0.507 (36 of 71). With the final item 1 extractor, 20 of the 71 yield an identifier that the evidence section contains as written (11 miss rank 1), 30 yield one that it does not contain (another notation such as `0x3047` / `3047h`, or absent; 15 miss rank 1), and 21 yield none (9 miss rank 1); over all 300 dev questions the three groups hold 23 / 34 / 243. In the 9 verbatim misses found with the draft extractor, the evidence chunk is the first BM25-ranked chunk among the chunks that contain the identifier (the identifier token is kept by the tokenizer; the paragraph loses on weighting, not tokenization). Other notations are B2's work. The numbers are re-measured in the Result.

1. Identifier extractor (fixed before any run, from notations the documents use): on `tokenizer.normalize`d, lower-cased text, whole tokens only (no ASCII letter, digit or `_` on either side, as `benchmark.bv2_problems`). Four patterns: (i) `0x` + 2–8 hex digits; (ii) 3–8 hex digits + `h` with at least one decimal digit among the hex digits (`(?=[0-9a-f]*\d)[0-9a-f]{3,8}h`): object indices `3046h`, COB-IDs `601h` / `581h`, 8-digit mapping entries `60cb0020h`; the digit rule keeps English words such as "each" out; 2-digit forms (`7fh`, `81h`, `1eh`; about 2,200 occurrences in the corpus) are not identifiers; `ffffh` (one chunk) is not extracted; (iii) parameter numbers `NN-NN`, first part `01`–`11`, not directly after `bit `, `bits ` or `method ` (`(?<!bit )(?<!bits )(?<!method )(?:0[1-9]|1[01])-\d\d`), so bit ranges (`bits 11-15`, `bit 16-23`) and `method 17-30` are not parameters; `pNN.NN` is not extracted: no chunk uses it (the two dev questions that write `P09.27` / `P09.22` are B2 notation work); (iv) byte strings: 3 or more 2-hex-digit groups separated by single spaces. A chunk "contains" a query identifier when the same string occurs in its normalized text as a whole token; a byte string is contained only as a run of whole groups (the group before and the group after, if any, are not 2-hex-digit groups), so `00 00 00` is not contained in `60 00 00 00 00 00 00 00`. No notation conversion (B2). Product model names are not identifiers here (the S6 router handles them), so the roadmap row's 「型號」 is only partly covered by B3; dev recall is therefore limited to numeric identifiers (the Result reports how many `entities.identifiers` yield a match). Digit-only spaced pairs that look like byte strings (5 chunks) are a known limit; whole-group containment keeps them harmless.
2. Candidates (fixed, no tuning), both on the fused answer path only; `retrieve(dense=None)` stays BM25 alone and neither candidate applies. (a) `exact` lane (the roadmap's 「加分」 as a third RRF lane; S9's "three or more lanes" exclusion was S9's own): the chunks (after access control and the product filter) that contain at least one query identifier, ordered by the number of distinct query identifiers contained (descending), then BM25 score, then `chunk_id`; depth 50; same k = 60 and equal weight as S9. The lane is empty when the query has no identifier or no chunk contains one. (b) BM25-lane promotion: in the full BM25 ranking (after access control and the product filter), chunks containing a query identifier come first (same order key), then the list is cut at depth 50 and fused with granite as in S9. A question with no extracted identifier gets exactly the current ranking, scores included, in both.
3. Configs scored on dev and holdout: the current answer path `bm25+granite`; `bm25+granite+exact` (a); `bm25(promoted)+granite` (b). They are named fused configs of the B3 runner (as `run_s9` names its fused configs); the switch tuples in `retrieve.CONFIGS` are unchanged; `S7-adopted` and the S6–S9 / BV2 result files stay byte-identical.
4. Adoption, per candidate against `bm25+granite`; all must hold: (i) the S5 rule on overall EvidenceMRR, and S6 checks (a)–(c) ((a) referenced to the pre-S6 config, as in S7 / S9); (ii) the roadmap exit criterion: dev technical_identifier EvidenceHit@1 higher by at least 2 questions (roadmap caution 2: a smaller gap is no difference), and holdout technical_identifier EvidenceHit@1 not lower; (iii) the B3 guard. Questions are grouped by item 1 using the gold evidence section (evaluation only): group 1 identifier contained as written, group 2 extracted but not contained, group 3 none extracted. Evidence rank is the position of the first relevant chunk in the top 6; no relevant chunk in the top 6 (None) counts as 99; None → None is unchanged, found → None is worse, None → found is better. On dev: no group 1 question whose base rank is 6 or better gets worse; no group 2 or group 3 question gets worse; group 3 rankings and scores are identical to the base. On the holdout (counts only): at most one question gets worse over all groups (the S5 one-question tolerance), and none in group 3; (iv) unsupported, ambiguous and escalation questions have no evidence rank; they are covered by S6 check (a) and by the score report in item 8, not by a pass/fail count. The dev numbers of the Measured paragraph are known, so only the holdout is blind. If both candidates pass, (a) is chosen only if its dev technical_identifier EvidenceHit@1 is higher than (b)'s by at least 2 questions; otherwise (b) (it keeps the two-lane score scale). If one passes, that one; if none, no change. The rule's verdict switches `retrieve.retrieve()` / the CLI (S9 decision 10); PASSED still needs the operator. Per-group better / worse counts are reported for both sets (holdout as counts only).
5. Model re-comparison (BV2 acceptance decision 3): the four local models are fused with the adopted B3 setting (or without it if none is adopted) and compared with the S9 selection rule on v2 dev; `bm25+bge-m3` is reported; the rule switches the model only when the winner is outside the tie group.
6. Conflict penalty (roadmap B3, second half): not built; a visible deviation from roadmap row 5, listed for the operator at acceptance. Reason, measured on v2 dev before writing and re-measured on both sets in the Result: with the product filter, every routed single-product question has Contamination@6 = 0 (S6 check (a); 104 of 126 routed, 0 contaminated); the 20 contaminated questions are all among the 22 single-product questions the router did not route, so the query names no recognized product to conflict with, and the roadmap's wording (「passage mentions another product while the query does not」) would then apply to every product passage; 2 of 269 protocol chunks name a product. The remedy is the router / alias gap (spellings `PJI-57`, `pji-57`, 「57 那顆」), recorded for B2 (notation) and a later alias review; not changed in B3.
7. Trace: the query's extracted identifiers; per hit, the identifiers it contains. For (a), `lanes` gets a third entry `exact` (rank in the exact lane, None if outside it) and `trace.fusion.lanes` lists it; `trace.exact` records the identifiers and the lane size (identifiers extracted but contained in no chunk show size 0; no identifier shows an empty list). For (b), each hit shows `promoted: true/false`. Scores are comparable only within one config and, for (a), only between questions with the same number of non-empty lanes.
8. Results `eval/results/B3.json` (holdout aggregates and counts only, `seal()`), byte-identical across runs; `python3 retrieve.py --b3`. Besides the item 3–5 numbers it reports: per config, for dev and holdout, the median top-1 RRF score and the median margin (top-1 minus top-2) of unsupported, ambiguous and escalation questions, split by identifier extracted / not, so the Gate stage can see the effect of the third lane; the maximum number of chunks that contain one extracted identifier, and how many identifiers exceed the RRF depth of 50 (dev: 23 of 311 chunks); extractor recall against `entities.identifiers`. Note for B5: the Gate must not compare scores across configs, and with (a) it must derive thresholds on the adopted config with relative measures (roadmap caution 5), treating "exact lane non-empty" as a known score shift.
9. Tests: extractor on toy strings (each pattern; whole-token boundaries; nothing inside a longer token; CJK neighbours; `each` and `ffff` not matched; `bits 11-15`, `bit 16-23`, `method 17-30`, `12-34` not matched; `601h`, `60cb0020h` matched; `7fh` not matched; whole-group byte containment: `00 00 00` not in `60 00 00 00 00 00 00 00`); exact-lane order and ties; promotion over the full ranking before the cut; a query with no identifier ranks and scores exactly as `bm25+granite`; access control and the product filter hold in the new lane; `retrieve(dense=None)` unchanged; trace for empty and non-empty lanes; guard computation on toy rows (rank None → None unchanged, found → None worse, a lane chunk that displaces the evidence is flagged worse); lane size on the real chunks never exceeds the RRF depth; B3.json sealing; S6–S9 and BV2 results unchanged.
10. Listed for the operator at acceptance (not asked before): (1) a third RRF lane is used here although S9 excluded it for S9; (2) the conflict penalty is not built (item 6), which deletes half of roadmap row 5; (3) product model names are left to the router, so roadmap 「型號」 is only partly covered; (4) the holdout's "no regression" is read as at most one question worse (S5 tolerance) and technical_identifier Hit@1 not lower; (5) score scale and margins shift when the exact lane is non-empty, so the Gate stage must treat it explicitly (item 8 note); (6) the choice between the candidates was fixed with dev numbers already known.

Out of scope for B3: notation conversion between `0x3047` / `3047h` / `30-47` and units (B2), router or alias changes, tuning k / depth / weights, rerank, Gate thresholds, LLM generation.

Result 2026-10-24 (claude_2; `python3 retrieve.py --b3`, `eval/results/B3.json`, byte-identical across two runs; S6 / S7 / S8 / S9 / BV2 results regenerated byte-identical; holdout as aggregates and counts only):
- Re-measured (item 1 extractor, base `bm25+granite`): dev groups 1 / 2 / 3 = 23 / 34 / 243; technical_identifier 71, EvidenceHit@1 36, by group 20 / 30 / 21 (miss rank 1: 11 / 15 / 9), as in the Measured paragraph. Holdout groups 28 / 56 / 214; technical_identifier 86, EvidenceHit@1 43, by group 13 / 55 / 18 (miss rank 1: 5 / 31 / 7).
- Per config, dev / holdout EvidenceMRR: `bm25+granite` 0.7259 / 0.6707; `bm25+granite+exact` (a) 0.7554 / 0.6641; `bm25(promoted)+granite` (b) 0.7344 / 0.6654. Dev MRR 0.7511 / 0.7761 / 0.7556.
- Adoption (item 4), (a): (i) fails: dev EvidenceMRR +0.0295 and MRR +0.0250, but holdout EvidenceMRR −0.0066 > one question (0.0039), and S6 check (c) fails on the holdout (none-product EvidenceMRR 0.6875 → 0.6771; S6 checks (a) and (b) pass on both sets, (c) passes on dev); (ii) passes: technical_identifier EvidenceHit@1 dev 36 → 45 (+9), holdout 43 → 44; (iii) fails: dev guard clean (group 1: 11 better, 0 worse; groups 2 and 3: 0 worse; group 3 identical rankings and scores), holdout 5 worse (> 1): group 1 2 better / 4 worse, group 2 0 / 1, group 3 0 / 0 and unchanged.
- Adoption, (b): (i) fails: dev EvidenceMRR +0.0085, MRR +0.0045, holdout −0.0053 > 0.0039, S6 check (c) fails on the holdout (0.6875 → 0.6792); (ii) passes: dev 36 → 39 (+3), holdout 43 → 43; (iii) fails: dev clean (group 1: 5 better, 0 worse), holdout 5 worse (group 1 2 better / 4 worse, group 2 0 / 1, group 3 0 / 0).
- Verdict: neither candidate passes, so no change; `retrieve.DEFAULT_B3 = None`, the answer path stays `bm25+granite` (recorded as `verdict: null` in B3.json). Checked that the holdout losses are not a code fault (anonymous rank transitions only, no ids or text): in the losing group-1 questions the identifier is in another chunk of the gold section, not in the evidence chunk; the same questions get worse under both candidates. This per-question diagnostic went beyond the aggregates the spec allows for the holdout (the developer agent ran it to rule out a bug; nothing was printed but anonymous rank transitions and True/False). Its finding (chunk-level versus section-level containment) came from the holdout, so a follow-up built on it cannot be blind-tested on `holdout_v2`; it needs a fresh holdout or an operator decision (claude_2, 2026-10-24).
- Model re-comparison (item 5, no B3 setting): best `bm25+bge-m3` (dev EvidenceMRR 0.7436, holdout 0.7073); intervals against it: granite [−0.0478, 0.0125], harrier [−0.0389, 0.0179], qwen3 [−0.0317, 0.0267]; all four tied, the rule keeps `bm25+granite` (no switch).
- Item 6 re-measured on the answer path: dev 126 single-product questions, 104 routed (0 contaminated), 22 unrouted (20 contaminated); holdout 111, 88 routed (0 contaminated), 23 unrouted (9 contaminated).
- Item 8: median top-1 RRF score / margin of unsupported, ambiguous, escalation questions with an identifier extracted, base → (a): dev unsupported (2) 0.0311 / 0.0005 → 0.0456 / 0.0102, ambiguous (2) 0.0315 / 0.0011 → 0.0463 / 0.0042; holdout ambiguous (6) 0.0313 / 0.0003 → 0.0473 / 0.0005; no escalation (dev, holdout) or holdout unsupported question has an identifier; (b) stays on the two-lane scale (dev unsupported 0.0301 / 0.0004, ambiguous 0.0313 / 0.0003); questions without identifiers are identical in all three configs (per-config table in B3.json). Maximum chunks containing one extracted identifier: dev 23, holdout 21 (of 311); identifiers over the RRF depth 50: 0 on both (57 distinct dev identifiers, 81 holdout). Extractor recall against `entities.identifiers` (an entry matches when the extractor finds in it an identifier it also finds in the question): dev 57 of 170 entries, 56 of 153 questions with entries; holdout 88 of 174, 82 of 151.
- Code: `retrieve.identifiers` / `contains` (item 1), `Exact` and `Promoted` lanes and `b3_lane`, `b3_groups` / `b3_guard`, `run_b3`, `--b3`; `retrieve(b3=...)` (default `DEFAULT_B3`, ignored when `dense=None`), trace per item 7, shown by `cli.py --trace`. Tests in `test_rag.py` (item 9); the S6–S9 / BV2 / B3 byte-identical regeneration test runs with `RAG_SLOW=1` (about 6 minutes).


Operator decision at acceptance (2026-10-24, 「B3 PASSED」 after claude_2's recommendation): (1) B3 is closed with no change to the answer path; the item 10 points are accepted as listed. (2) The memory gate (BV2 acceptance decision 4, `reviews/2026-10-24-memory-gate.md`) is accepted with the batch threshold; a lower measured threshold for the live path is not built. (3) B2 is next. After B2, the B3 runner is re-run unchanged on top of B2 (more identifiers become containable once notations are unified); a B3 variant built on the holdout-derived finding (section-level containment) waits for a fresh holdout.

## BM25-4（寫法統一，舊 B2）— Stage 11: identifier and model-name notation (PASSED 2026-10-24, rule adopted `hex` + `model`; rag-reviewer 通過; operator 「對，開始」 after the acceptance questions; spec review `reviews/2026-10-24-B2-spec.md`)

Operator 2026-10-24 (「B3 PASSED」 after claude_2's recommendation to do B2 next): runs automatically up to acceptance, spec details delegated to claude_2. Goal: the same identifier written in different notations matches on the search side (`0x3047` / `3047h`, `0x80` / `0080h`, `P09.22` / `09-22`, 「參數 0919」 / `09-19`, `PJI-57` / `PJI57`), without changing any chunk text (evidence stays verbatim; roadmap row 6: 「只在搜尋層，不改原文」). Scored on v2.

Measured before writing (dev only, answer path `bm25+granite`, 2026-10-24; these dev diagnostics informed the families, so the holdout is the blind check, and `holdout_v2` has already been scored by BV2 and B3, once with a per-question diagnostic): of the 71 technical_identifier questions, 30 write an identifier the evidence section does not contain as written (15 miss rank 1, B3 Result); the 32 dev `doc_form` notes pair the question's notation with the document's: 0x vs h suffix 24, leading zeros 4 (`0x03` / `0x3`, `0x80` / `0080h`), parameter `NNNN` or `PNN.NN` vs `NN-NN` 5. Model names: 9 dev questions write `PJI-57` / `pji-57` style and the router does not route them (B3 item 6: 22 single-product dev questions unrouted, 20 contaminated). 13 dev questions write a bare model number such as 「57 那顆」. Units: 11 dev queries carry `N·m`-style notation and 7 chunks do; the tokenizer splits `N·m` into `n`, `m`. No `μ` occurs in the corpus. Query-side prototypes (index and chunks unchanged), dev EvidenceMRR 0.7259 → hex 0.7416 (8 better, 0 worse), param 0.7287 (2 / 0), hex + param 0.7444 (10 / 0), model 0.7284 (2 / 0; unrouted single-product dev questions 22 → 13), hex + param + model 0.7468 (12 / 0); `bare_model` on top of `model` adds 2 better, 0 worse (0.7507 with all four); no question outside the affected ones changes. A chunk-side variant (`#hex:` tokens added to chunks and queries) was rejected before writing: it adds about 9.9 % chunk tokens, so BM25 length and IDF change for every question and the roadmap criterion 「其他題無變化」 cannot hold; and at least 5 of its gains are questions that write the identifier exactly as the chunk does (the index holds one spelling of that value), i.e. a second match on the same identifier, which is the B3 boost that B3 did not adopt. A unit token showed no rank change on any dev question. The numbers are re-measured in the Result.

1. Families. Each is a switch and works on the query side only (roadmap row 6: 「只在搜尋層，不改原文」): chunk `text`, chunk token lists, BM25 length, average length, IDF and the dense query text are unchanged. Notation expansion appends terms to the query's BM25 term list. Every appended term is a token that exists in the index vocabulary (the set of tokens of the chunks in the index), is never the query token it comes from, is added once per distinct query token, and appended terms are sorted. A question is "affected" by a candidate when its BM25 query terms or its route differ from the base's. Families:
   - `hex`: a query R1 token that is `0x` + 1–8 hex digits, or 3–8 hex digits + `h` with at least one decimal digit (B2.1 revision, operator 2026-10-24: the h-suffix form needs at least 3 hex digits, as `retrieve._HEX` and B3 item 1; so `24h`, `00h`, `3h` are not identifiers, and the examples below that append `80h` or `3h` no longer do; the whole R1 token must match, so `1.25h`, `0.57` and tokens inside longer words never do). Its value is the integer; the appended terms are the other index tokens of the same form and value (`0x3047` adds `3047h`; `0x80` adds `80h`, `0080h`, `0x0080` when the index has them; `0x03` adds `3h`, `0x3`). Forms without a decimal digit (`ffh`) are a known limit.
   - `param`: query `pNN.NN` or `pNN-NN` (token, `NN` = `01`–`11` followed by two digits), and `NNNN` directly after 「參數」, `parameter` or `param` (one optional space), first two digits `01`–`11`, add the token `NN-NN` when the index has it. A bare `NNNN` or `1000 mm` adds nothing. A query that already holds the `NN-NN` token adds nothing.
   - `model`: every registry alias made of letters followed by digits and optional letters (all current aliases, including `OMJ1E`, `OMS1C`, `OMS2C`, `OMS2E`) also matches with one hyphen or one space between the letters and the digits (`pji-57`, `PJI 57`, `oms-2c`), on token boundaries, for the B1 `aliases` concept tokens and for the S6 router alike. No alias is added. Authorized by the S6 Result (「spelling variants such as `PJI-57` belong to identifier normalization (stage 11, B2)」). The same patterns see chunk text; on the current corpus no chunk changes (tested), and a future chunk with a variant spelling would get the concept token like any alias.
   - `bare_model` (measured and reported only, never adopted by the rule; see item 10): on top of `model`, a registry product's number alone (`57`, `78`, `106`) directly followed by 「那顆」, 「這顆」 or 「那台」 routes to and tags that product. It fires only when no alias (explicit or `model` variant) is found in the query and exactly one registry number appears in it, and the number has no ASCII letter, digit, `.` or `-` directly before it (`ISO-78 那顆`, `0.57 那顆` do not fire).
2. Plumbing (every lane filters with the same routes). `Dense` takes the same switch tuple as the BM25 lane (default as today) and builds its router from it; `_dense()` is cached on the model, the audience and that tuple; `Exact`, `Promoted` and `retrieve()` take their query terms from the same BM25 function that appends the expansion terms. `Fused` raises when its lanes report different routes, so a lane built with a different tuple cannot silently re-introduce contamination. The dense lane's query vector is not changed. `retrieve.CONFIGS["S7-adopted"]` stays fixed, and every runner of S6–S9, BV2 and B3 keeps reading it; B2 adds `B2-hex`, `B2-param`, `B2-model`, `B2-bare_model` (= `S7-adopted` + `model` + `bare_model`), `B2-combined` (all families that pass alone, item 4) and `B2-adopted` (the verdict).
3. Candidates, all on the fused answer path (`bm25+granite`, BM25 lane `S7-adopted` + the family): `hex`, `param` and `model`, each alone; then the combination of every family that passes alone; `bare_model` is scored for the record (against `bm25+granite` and against `B2-model`).
4. Adoption, per candidate against `bm25+granite` (one base for everything, no chaining); all must hold: (i) the S5 rule on overall EvidenceMRR (dev EvidenceMRR and MRR both improve, holdout EvidenceMRR drops at most one question) and S6 checks (a)–(c) ((a) referenced to the pre-S6 config); (ii) effect size (roadmap caution 2): on dev at least 2 affected answerable questions get a better evidence rank (rank None counts as 99, as in B3 item 4), and on the holdout the affected better count is not lower than the affected worse count; at least 5 holdout questions must be affected, otherwise the holdout is reported as not testable and the candidate is not adopted; (iii) identity: every question not affected has the same ranking, top score and score margin as the base, on both sets; (iv) guard: on dev no question with base evidence rank 6 or better gets worse; on the holdout at most one question gets worse over all answerable questions (counts only); (v) for `model`: no question that the base routes becomes unrouted, and no question gets a wrong route (a product outside its `entities.products`) or a partial route (a non-empty strict subset of the products of a question that names two or more) that the base did not have, on dev and holdout (counts). On dev, `param` and `model` reach the line of (ii) exactly (2 better), so one changed question flips them; that is the roadmap's line, not tuned. `bare_model` is never adopted by this rule (item 10). If the combination fails, only the single family with the highest dev EvidenceMRR gain among those that passed alone is adopted (ties: hex, param, model). The rule's verdict becomes `CONFIGS["B2-adopted"]` and, if any family is adopted, `retrieve.DEFAULT` (S9 decision 10); PASSED still needs the operator.
5. B3 re-run (B3 acceptance decision 3), always, after item 4: `run_b3` takes the BM25 lane's switch tuple as a parameter (default `CONFIGS["S7-adopted"]`, so `--b3` and `B3.json` stay byte-identical) and is run once with `B2-adopted` (with `S7-adopted` when nothing is adopted, where it must reproduce the B3 numbers). Everything else is B3 items 1–9 as accepted: the same `identifiers`, the same literal containment, the same groups, guard, candidates and rule. Its output is the `b3_on_b2` block of `B2.json`; its verdict is applied by the B3 rule. Cross-notation containment in the exact lane and any variant built on the B3 holdout diagnostic are not built (they wait for a fresh holdout, B3 acceptance decision 3).
6. Model re-comparison (BV2 acceptance decision 3) is the `models` block of that re-run, i.e. the four local models fused on the final setting; `bm25+bge-m3` is recorded; the model changes only when the winner is outside the tie group.
7. Trace: the terms each family appended to the query and the route; per hit, which appended terms it matched (`terms` already lists matched query tokens).
8. Results `eval/results/B2.json` (holdout aggregates and counts only, `seal()`), byte-identical across runs; `python3 retrieve.py --b2`. Per candidate and set: affected counts, better / worse among affected, unaffected rows identical (count), the rule's checks; for `model` and `bare_model`: routed counts, wrong or partial routes, and contamination split routed / unrouted (as B3 item 6).
9. Tests: each family on a toy vocabulary (equal values across notations; leading zeros; the token itself never added; no alternate in the vocabulary adds nothing; `1.25h`, `0.57`, `each`, `24h` without an alternate add nothing; `P09.22`, `p09-22`, `參數 0919` give `09-22` / `09-19` when present, bare `0919`, `1000 mm` and `參數 1234` give nothing); index tokens, lengths and chunk text equal with and without the families, also on the real chunks; with every B2 switch off, ranks and scores are exactly `bm25+granite`; with switches on, questions with no appended term and an unchanged route score exactly the same (real dev questions); router: `pji-57`, `PJI 57`, `oms 2c` route, `iso 78` does not, registry validation still rejects an alias claimed twice after variants; `bare_model` (`57 那顆` routes; `57 那顆跟 78 的` does not; an explicit alias disables it; `0.57 那顆`, `ISO-78 那顆` do not); BM25, Dense, Exact, Promoted and Fused report the same route for a `pji-57` query, and `Fused` raises on a mismatch; `retrieve()` with `model` in `DEFAULT` gives the same hits as a `Fused` built from the same switch tuple, and the tests that build lanes from `retrieve.DEFAULT` (`test_rag.py` S7 and S9.6 tests, B3 item 9 tests) build `Dense` from that tuple; adoption function on toy rows (effect size, identity violation, fewer than 5 holdout affected, combination fallback, `bare_model` never adopted); `run_b3` with the default tuple unchanged; B2.json sealing; earlier results (S6–S9, BV2, B3) byte-identical.
10. Listed for the operator at acceptance (not asked before): (1) `unit` and `μ` are dropped from roadmap row 6: no dev effect (R1 already matches `nm` and `n.m`), so `N·m` vs `Nm` stays a known limit; (2) the mechanism differs from the first draft and from B1's concept tokens: query-side only, because chunk-side tokens change BM25 length and IDF for every question and double-count verbatim identifiers, which is B3's rejected boost; (3) `bare_model` is measured and reported but not adoptable: it extends the registry from failing benchmark questions (B1 item 2, S6 known limit), its follower list is fitted to dev (10 of 13 dev cases), and 3 dev bare-number questions stay unrouted either way; the operator decides whether to authorise it, with the B2.json numbers; (4) `model` is adoptable on the S6 Result's authorisation and adds no alias; (5) the families were chosen with dev numbers known and the holdout has now been scored by BV2, B3 and B2 (counts only); (6) dev effect of `param` and `model` is exactly at the 2-question line; (7) the B3 re-run uses literal containment as accepted, so its only effect is through the BM25 lane (the stated reason 「more identifiers become containable」 mostly does not apply), its verdict is applied by the B3 rule on a holdout already seen, and cross-notation containment waits for a fresh holdout; (8) `Fused` now raises on route mismatch and `Dense` / `_dense()` take the switch tuple; (9) if `retrieve.DEFAULT` changes, unaffected questions keep identical scores, but affected ones have a different score scale for the Gate stage (relative measures, B3 item 8 note).

Out of scope for B2: chunk-side notation tokens, unit and `μ` handling, new aliases beyond the item 1 variants, adopting `bare_model`, cross-notation containment in the B3 exact lane or any other B3 variant, unit conversion of values, simplified / traditional conversion, generic-term handling (stage 12), rerank, Gate, LLM generation, any change to chunk text.

Result 2026-10-24 (developer agent for claude_2; `python3 retrieve.py --b2`, `eval/results/B2.json`, byte-identical across four runs; S6 / S7 / S8 / S9 / BV2 / B3 results regenerated byte-identical (`RAG_SLOW=1`), B0 / B1 too; holdout as aggregates and counts only):
- Re-measured (base `bm25+granite`; a question "has" a family when the family appends a term or changes its route): dev 300 / holdout 298 questions; technical_identifier 71 / 86. `hex` appends a term for 36 dev / 67 holdout questions, `param` for 5 / 1; `model` changes the route of 9 / 6; `bare_model` fires on 10 / 10. Unrouted single-product questions on the answer path: dev 22 (20 contaminated) → 13 (11) with `model` → 3 (3) with `model` + `bare_model`; holdout 23 (9) → 17 (5) → 7 (4); routed questions are never contaminated (0 in every config, both sets). Index identity (item 1): with every family on, chunk token counts, lengths, average length and IDF equal the base (`index_unchanged: true`); chunk dicts untouched (test).
- Per candidate, dev / holdout EvidenceMRR (dev MRR): base 0.7259 / 0.6707 (0.7511); `hex` 0.7416 / 0.6967 (0.7625); `param` 0.7287 / 0.6707 (0.7538); `model` 0.7284 / 0.6745 (0.7536); combination `hex` + `model` 0.7441 / 0.7006 (0.7649); `bare_model` 0.7323 / 0.6745 (0.7575).
- Checks (item 4), affected / better / worse among affected answerable, dev; holdout: `hex` 36 / 8 / 0; 67 / 16 / 0; (i) passes (S6 (a)–(c) pass on both sets), (ii) passes, (iii) identity holds (264 / 231 unaffected rows identical), (iv) 0 worse anywhere: adopted alone. `param` 5 / 2 / 0; 1 / 0 / 0: (i), (iii), (iv) pass, (ii) fails: only 1 holdout question affected (< 5), so the holdout is not testable and `param` is not adopted. `model` 9 / 2 / 0; 6 / 2 / 0 (the 6 affected holdout questions include 2 without an evidence rank; the floor counts questions, as written); (i)–(iv) pass, (v) 0 routes lost, 0 new wrong, 0 new partial on both sets: adopted alone. Combination `hex` + `model`: 45 / 10 / 0; 73 / 18 / 0; dev EvidenceMRR +0.0182, MRR +0.0138, holdout +0.0299; (i)–(v) pass (255 / 225 unaffected identical; 0 worse; routes clean).
- Verdict: `hex` + `model`; `CONFIGS["B2-combined"] = CONFIGS["B2-adopted"] = S7-adopted + ("hex", "model")` and `retrieve.DEFAULT = CONFIGS["B2-adopted"]` (S9 decision 10; recorded as `verdict` / `verdict_switches` in B2.json). `CONFIGS["S7-adopted"]` and every earlier runner are unchanged.
- `bare_model` (record only, never adopted): against `bm25+granite` dev 19 affected / 4 better / 0 worse, holdout 16 / 2 / 0; against `B2-model` dev 10 / 2 / 0, holdout 10 / 0 / 0; identity and routes clean in both. The follower may have a space before it (「57 那顆」, one optional space, as the item 9 examples write it); `iso 78 那顆` (space, no hyphen) does fire, since only a letter, digit, `.` or `-` directly before the number blocks it.
- B3 re-run on `B2-adopted` (item 5, `b3_on_b2`): base EvidenceMRR dev 0.7441 / holdout 0.7006 (equals the B2 combination); groups dev 23 / 34 / 243, holdout 28 / 56 / 214 (literal containment, unchanged); technical_identifier EvidenceHit@1 dev 40, holdout 48. (a) `exact`: (i) fails (holdout EvidenceMRR −0.0111, S6 (c) fails on the holdout), (ii) passes (dev 40 → 49, holdout 48 → 48), (iii) fails (holdout 6 worse: group 1 2 better / 5 worse, group 2 0 / 1). (b) `promote`: (i) fails (holdout −0.0080, S6 (c) fails on the holdout), (ii) fails (holdout 48 → 47), (iii) fails (holdout 5 worse). Verdict null by the B3 rule: `retrieve.DEFAULT_B3` stays `None`.
- Model comparison (item 6, the re-run's `models` block, no B3 setting): best `bm25+qwen3` (dev EvidenceMRR 0.7673); `bm25+bge-m3` dev 0.7669 / holdout 0.7404; `bm25+granite` 0.7441 / 0.7006; intervals against qwen3: granite [−0.0516, 0.0047], bge-m3 [−0.0302, 0.0298], harrier [−0.0368, 0.0205]; all four tied, the rule keeps `bm25+granite` (no switch).
- Code: `model_variants` / `load_concepts` (variants inside each product's own phrase list, so concept and router see them alike), `Analyzer.route` / `bare_product`, `BM25.appended` / `BM25.terms` (query side only; `search`, `Exact`, `retrieve()` take their terms from it), `Dense(switches=...)`, `_dense(model, audience, switches)`, `Fused` raises on lane route mismatch, `run_b3(switches=...)`, `b2_effect` / `b2_routes` / `b2_rule` / `b2_verdict`, `run_b2`, `--b2`; trace `appended` (per family; for `model`, the concept tokens present only because of a variant) and per hit `appended` (matched appended terms), shown by `cli.py --trace`. `run_ablation` skips the `B2-*` configs so B1.json stays as closed. Readings that affect results, for the operator: (1) the verdict depends on the holdout floor of item 4 (ii) counting affected questions, answerable or not, as written ("at least 5 holdout questions must be affected"; "affected" is defined for every question): `model` has 6 affected holdout questions, 4 of them with an evidence rank; if the floor counted only answerable questions, `model` would fail it and the verdict would be `hex` alone (dev EvidenceMRR 0.7416, holdout 0.6967, dev MRR 0.7625); (2) two query tokens with the same value (`0x03`, `0x3`) each append their alternates, so a shared alternate is appended twice (once per distinct source token, as written); (3) `bare_model` (measured only) allows one optional space before 那顆 and fires on `iso 78 那顆`.


B2.1 result (2026-10-24, claude_2, acceptance decision 3): `hex` h-suffix form 3–8 hex digits; appended terms de-duplicated and never a query token. Rule re-run (`python3 retrieve.py --b2`, byte-identical twice): verdict unchanged (`hex` + `model`). `B2-hex` dev / holdout EvidenceMRR 0.7409 / 0.6943 (affected dev 29, 7 better, 0 worse; holdout 63, 14 better, 1 worse); `B2-combined` 0.7433 / 0.6982, dev MRR 0.7649 (dev 38 affected, 9 better, 0 worse; holdout 69 affected, 16 better, 1 worse, within the one-question guard); unaffected questions identical on both sets. Against the first B2 run the combination loses 0.0008 dev and 0.0024 holdout EvidenceMRR, the cost of no longer expanding 2-digit h forms (`80h`, `82h`). B3 re-run verdict still null. Tests 135 passed, 2 skipped. Review (`reviews/2026-10-24-B2.md`, B2.1 section): passed with one finding, `param` (measured, not adopted) still appended a shared value twice; fixed the same way as `hex` (set minus query tokens, toy test added), `B2.json` byte-identical, tests 135 passed, 2 skipped. The reviewer's note that B2 item 1 still says "1–8 hex digits" is a spec-text change for the operator at G acceptance.

Operator decisions at acceptance (2026-10-24):
1. Item 4 (ii) holdout floor counts every affected question, answerable or not, as the text says; `model` stays adopted (「算進去，型號統一採用」).
2. `bare_model` is not authorised now; it is re-measured when a fresh holdout or real customer questions exist (「先不加，等新題目再驗」).
3. B2.1 fix (「修：h 結尾至少 3 位數，同時去重複」): the `hex` h-suffix form needs at least 3 hex digits (as B3 item 1), so `24h` / `00h` are not identifiers; appended terms are de-duplicated and never repeat a token already in the query. The B2 rule is re-run on the fixed families; the fix is tested and reviewed on its own and accepted together with stage 12. If the rule's verdict changes, claude_2 stops and reports before going on.
4. Next stage: 12, query-side generic-term handling from corpus statistics, automatic up to acceptance.

## BM25-5（問句常見字，不採用，舊 G）— Stage 12: query-side generic terms (PASSED 2026-10-24, operator: closed as measured, nothing adopted; spec 2026-10-24)

Operator 2026-10-24 (B2 acceptance decision 4): runs automatically up to acceptance, spec details delegated to claude_2. Goal: words that only make a sentence a question (「什麼」, 「怎麼」, 「這個」, 「如果」) stop pulling unrelated paragraphs up the BM25 lane. Query side only; chunk tokens, lengths, IDF, chunk text and the dense query are unchanged. Scored on v2.

Measured before writing (dev only, BM25 lane of the answer path, 2026-10-24; dev diagnostics informed the candidates, the holdout is the blind check and has already been scored by BV2, B3, B2 and the B2.1 re-run (corrected 2026-10-24, operator)): the R1 tokenizer splits Chinese into overlapping bigrams. Question words are frequent in questions but rare in the documents, so BM25 gives them a high IDF: 「什麼」 is in 86 dev questions and 2 of 311 chunks (IDF 4.83), 「這個」 18 questions / 1 chunk (5.34), 「如果」 16 / 2 (4.83), 「的」 55 / 6 (3.87). The chunks that happen to contain them enter the BM25 top 6 without being evidence: 「什麼」 37 times (8 at rank 1), 「的」 35 (5 at rank 1), 「如果」 14 (1), 「這個」 3 (0), counted on `DEFAULT` over the dev questions that contain the term (corrected 2026-10-24, operator). Tokens with a high document frequency (「驅動」 48 chunks, `cia402` 136) already have a low IDF. So the roadmap's idea (a stop list from corpus document frequency) addresses the smaller problem; it is kept as one candidate so the result shows it.

1. Candidates (fixed before any run; no list derived from failed questions):
   - (a) `df_stop` (roadmap row 7 as written): a query token whose document frequency is above half of the indexed chunks is dropped from the BM25 query terms.
   - (b) `function_words`: a query R1 token equal to an entry of a fixed list of Chinese function words is dropped from the BM25 query terms. The list is written from grammar categories, not from the benchmark: interrogatives (什麼, 甚麼, 怎麼, 怎樣, 如何, 為何, 為什麼 as its bigrams 為什 / 什麼, 哪個, 哪些, 哪一, 哪裡, 多少, 幾個, 是否, 是不; 是不 was listed twice, the second entry under modals removed (corrected 2026-10-24, operator)), demonstratives (這個, 那個, 這些, 那些, 這樣, 那樣, 這邊, 那邊), conjunctions and conditionals (如果, 假如, 要是, 但是, 可是, 而且, 或是, 還是, 然後, 因為, 所以), modals and courtesy (可以, 能不, 請問, 想問, 我想, 我要, 我們, 你們, 一下, 一個), and the single-character particles 的, 了, 嗎, 呢, 吧, 啊. Traditional forms only (corrected 2026-10-24, operator): R1 does only NFKC and ASCII lower-casing and does not fold simplified characters (`什么`, `这个` stay as they are), so simplified question words are not dropped and are not in the list. Single-character entries match only when the character is an isolated CJK run (R1 emits a one-character token only for a one-character run), so 的 inside 「的額」 is not dropped (corrected 2026-10-24, operator). The list lives in `terminology.json`-style data (`generic_terms.json`) so it can be read and audited; changing it later is a spec change.
   - Both act after B2 expansion and before scoring; a query that would lose every BM25 term keeps its original terms.
2. Configs: the answer path (`B2-adopted` BM25 lane fused with granite) as base; base + (a); base + (b); base + both if both pass alone.
3. Adoption, per candidate against the base (one base, no chaining), all must hold: (i) S5 rule on overall EvidenceMRR and S6 checks (a)–(c) ((a) referenced to the pre-S6 config); (ii) effect size: on dev at least 2 affected answerable questions get a better evidence rank (rank None = 99), and on the holdout the affected better count is not lower than the affected worse count, with at least 5 holdout questions affected (counted as in B2 acceptance decision 1); (iii) identity: questions whose BM25 terms do not change keep the same ranking, top score and margin on both sets; (iv) guard: on dev no question with base evidence rank 6 or better gets worse; on the holdout at most one question gets worse (counts only). "Affected" means the BM25 query terms differ from the base's. If both pass alone, the combination must pass against the base, else the one with the higher dev EvidenceMRR gain (ties: (b)). The verdict becomes `CONFIGS["G-adopted"]` and, if anything is adopted, `retrieve.DEFAULT` (S9 decision 10); PASSED needs the operator.
4. The B3 runner is not re-run here (no identifier change). The four-model comparison (BV2 acceptance decision 3) is run once, on `G-adopted`, or on `B2-adopted` when nothing is adopted, and reported (corrected 2026-10-24, operator) (the draft said both "not re-run" and "runs").
5. Trace: the dropped query terms and the reason (`df_stop` / `function_words`).
6. Results `eval/results/G.json` (holdout aggregates and counts only, `seal()`), byte-identical across runs; `python3 retrieve.py --g`. Also reported: per dropped term, how many dev questions it was dropped from; for (a), which tokens exceed the threshold.
7. Tests: (a) and (b) on a toy index (a term above / at / below the df line; list entries dropped, non-entries kept; all-terms-dropped fallback); chunk tokens, lengths, IDF and chunk text unchanged on the real chunks; with both switches off the answer path ranks and scores exactly as before; identity on real dev questions without a dropped term; G.json sealing; earlier results byte-identical (RAG_SLOW test).
8. Listed for the operator at acceptance: the roadmap's df-based list is measured but expected to be small; the function-word list is a hand-written list from grammar categories (auditable, not fitted), and its contents are the operator's to change; the holdout has been scored four times.

Out of scope for G: chunk-side changes, simplified / traditional conversion beyond the tokenizer, re-tokenization (R1 is frozen), the dense lane, rerank, Gate, LLM generation.

Result (2026-10-24, claude_2): closed as measured, no code; nothing adopted, `DEFAULT` stays `B2-adopted`. The spec fault-finder (`reviews/2026-10-24-G-spec.md`) prototyped both candidates on dev, and a second agent re-measured them from a fresh script (`eval/g_measure.py`, output `eval/results/G_dev.txt`, dev only, deterministic). The two agree. Answer path (BM25 lane fused with granite), dev EvidenceMRR / MRR: base 0.7433 / 0.7649; (a) `df_stop` 0.7433 / 0.7649, 0 better, 0 worse; (b) `function_words` 0.7438 / 0.7625, 3 better, 1 worse (`ho2-032` evidence rank 2 to 4); (a)+(b) same as (b). So (a) fails item 3(ii) (fewer than 2 better), and (b) fails item 3(i) (dev MRR falls) and the item 3(iv) dev guard. Dev already rejects both, so the holdout was not scored (it stays at four scorings: BV2, B3, B2, B2.1). On the BM25 lane alone, (b) is 0.7141 to 0.7286 EvidenceMRR, 11 better, 0 worse. Fusion with granite absorbs the lane-level gain, so this is a record for the rerank stage (which reads a candidate pool), not an adoption path. (a) drops only title-prefix and digit tokens (`rev`, `8`, `dexmart`, `canopen`, `說明`, `1`, `data`; `canopen` from 8 dev questions), never a question word: the roadmap's corpus-df list does not reach the problem. The list was not tuned after the run (dropping 為什 / 什麼 / 可以 to rescue (b) would fit it to dev failures); a revised list would be a new pre-registered stage. Corrections to the spec text found by the fault-finder (applied to the spec text above 2026-10-24, operator): the top-6 counts are, on `DEFAULT`, 什麼 37 (8 at rank 1), 的 35 (5), 如果 14 (1), 這個 3 (0); R1 does not fold simplified characters (什么 stays a token); 是不 is listed twice; single-character particles match only as isolated CJK runs. Four-model comparison: G adopts nothing, so the post-B2.1 comparison in `eval/results/B2.json` (`b3_on_b2.models`) stands: all four tied, granite kept, `bm25+bge-m3` dev 0.7663 / holdout 0.7362.

Operator decision (2026-10-24, acceptance): BM25-5 (G) PASSED, closed as measured, nothing adopted (`reviews/2026-10-24-G.md`, `reviews/2026-10-24-G-spec.md`). Because the dev measurement rejected both candidates, the spec items that assume an adopted or scored candidate do not apply: item 1(b)'s `generic_terms.json`, the `CONFIGS["G-adopted"]` verdict of item 3, the trace of item 5, `eval/results/G.json` and `--g` of item 6, the tests of item 7, and the holdout scoring (the holdout stays at four scorings: BV2, B3, B2, B2.1). The record is `eval/g_measure.py` and `eval/results/G_dev.txt`. The spec corrections above (top-6 counts re-counted on dev with `DEFAULT`: 什麼 37 (8), 的 35 (5), 如果 14 (1), 這個 3 (0); simplified characters not folded; duplicate 是不; item 4; isolated single-character particles) are marked in place.

## Dense-2（本地向量擴充）— more local dense, sparse and multi-vector lanes (spec 2026-10-25; fault-finder `reviews/2026-10-25-Dense2-spec.md`, triage `reviews/2026-10-25-Dense2-spec-triage.md`)

Operator 2026-10-24 (scope approved with the stage names: 「bge-m3 的 sparse 和多向量」, EmbeddingGemma, arctic-embed-l-v2, multilingual-e5-large-instruct, Qwen3-Embedding-4B quantized with llama.cpp, combinations of lanes) and Planned order decision 2026-10-25 (Dense-2 → Rerank → Benchmark-4 → Gate in one run, several candidates side by side). Spec details are claude_2's (delegated). Goal: find out whether another local lane, or a third lane, beats the answer path, and switch only if the fixed rule says so. Some new lanes are sparse or multi-vector scores, not stdlib dense vectors. Scored on v2 (`benchmark_v2_dev.jsonl` 300, `holdout_v2.jsonl` 298). In this spec `bm25+X` means BM25 with the `B2-adopted` switches fused with lane X; in `Dense2.json` names carry the BM25 setting as `gemini_v2.json` does (`bm25(B2-adopted)+granite`). The base is `bm25(B2-adopted)+granite`, dev / holdout EvidenceMRR 0.7433 / 0.6982 (`B2.json` `b3_on_b2`).

0. Measurements before any scoring (Dense-2.0). For every model, in the dtype its live path uses (the `dtype` in `meta.json`: fp32 for the new sentence-transformers models; bf16 for bge-m3 and qwen3, whose stored vectors are bf16; Q4_K_M for qwen3-4b), measure in its own process (a) the peak resident memory after loading and embedding 8 prefix chunks at length quantiles 10–100 % and 20 questions (S9 item 2 method), and (b) the median time to embed one benchmark question, 8 threads for every backend, nothing else heavy running. Both go to `meta.json` (`live`: `need_gb` = peak rounded up to 0.1 GB, also the live memory-gate value; `query_median_s`). The eligibility table of item 5 is computed from `meta.json` alone and written to `Dense2.json` (`live`: per config models, GB, seconds, parameters, `eligible`, reason); it does not depend on any score. A model whose measurement cannot be made is ineligible.
1. New models (one model per process; revision pinned, licence from the model card at download, `max_seq_length` set explicitly, truncation counted for the prefix representation and the v2 questions, with the hashes of truncated prefix texts in `meta.json`; prompts recorded by name). A model that cannot be downloaded, installed, built or loaded in one retry at the pinned versions is skipped and reported (operator 2026-10-24: 「載不進就跳過」); no debugging beyond that (deadline).
   - `emb-gemma`: `google/embeddinggemma-300m` is gated (licence acceptance needs an account); the ungated mirror `unsloth/embeddinggemma-300m` is used, revision recorded. Weights are compared by sha256 with the official file list where the Hub exposes it; if it does not, the result records `weights: unverified` and the operator decides at acceptance whether the mirror may be used beyond this comparison. Gemma terms of use apply (operator list). Prompts: the model's own (`query` 「task: search result | query: 」, `document` 「title: none | text: 」). `max_seq_length` 2048 (model limit).
   - `arctic-l2`: `Snowflake/snowflake-arctic-embed-l-v2.0` (Apache-2.0); query prompt `query: `, no document prompt (card). `max_seq_length` 4096.
   - `e5-large-i`: `intfloat/multilingual-e5-large-instruct` (MIT); query prompt `Instruct: Given a web search query, retrieve relevant passages that answer the query\nQuery: `, no document prompt (card). `max_seq_length` 512 (model limit); longer chunks are truncated and counted, not split (windows are out of scope).
   - `qwen3-4b`: `Qwen/Qwen3-Embedding-4B-GGUF`, file `Q4_K_M` (Apache-2.0), via `llama-cpp-python` 0.3.16 (pinned in `requirements-embed.txt`, built from source with `-DGGML_NATIVE=ON`). Token ids are the tokenizer output without special-token insertion plus the end-of-text token as the last token (last-token pooling needs it), pooling type last, `n_ctx = n_batch = n_ubatch = 4096`, 8 threads, L2-normalized; query prompt as the Qwen3 card, no document prompt. Pipeline check (done 2026-10-25 before the 4B run): the same code on `Qwen3-Embedding-0.6B-GGUF` Q8_0 reproduces the stored sentence-transformers `qwen3` vectors on 8 chunks and 8 questions with minimum cosine 0.999 / 0.9989. Plausibility: `qwen3-4b:prefix` alone more than 0.05 dev EvidenceMRR below `qwen3:prefix` alone marks the lane "pipeline suspect" (reported, not selectable). Quantization is recorded, not corrected. Expected: eligible only alone with BM25.
   - `m3-sparse` and `m3-colbert`: the sparse (lexical weight) and multi-vector outputs of `BAAI/bge-m3` at the S8 revision, computed with `transformers` and the repository's `sparse_linear.pt` / `colbert_linear.pt` heads (BGE-M3 paper / FlagEmbedding method), one fp32 pass per text, `max_length` 4096. Sparse: weight = ReLU(linear(hidden)) per token, maximum per token id, ids of cls, eos, pad and unk dropped, only weights > 0 kept; score = Σ over shared ids of query weight × document weight. Multi-vector: normalized linear(hidden) of every token after the first (the end-of-sequence vector is kept); texts are encoded one at a time, so no padding is masked; score = mean over query tokens of the maximum dot product with the document's token vectors. Fidelity check before any score is written: the normalized first-token vector of this pass has cosine ≥ 0.99 with the stored S8 bge-m3 dense vector for 8 chunks, else the run stops; the minimum is stored (`dense_check_min_cos`). The bge-m3 dense lane in config (d) is the stored S8 bf16 vector; both precisions are recorded.
   Precision: fp32 for every sentence-transformers model whose measured peak fits the memory threshold (S9 item 2: fp32 3–4× faster on this CPU); otherwise bf16, recorded by `embed.py` in `meta.json` (`dtype`).
2. Representation: the prefix representation only (S9 item 4), for every visible chunk; questions are dev v2 and holdout v2. Vectors as S8 item 3 (hashes and vectors only, never text). `m3-sparse` / `m3-colbert` store, per question, the score of every visible chunk (`index/embeddings/<lane>/scores.jsonl`), rounded to 6 decimals, keyed by question hash and chunk document hash; `meta.json` holds `corpus` (hash of the visible prefix texts) and loading refuses a different chunk set; a chunk with score ≤ 0 is not returned (as BM25: no evidence), so zero scores never fill the depth; the lane reports `last_route` like `Dense`; the files live in gitignored `index/` and hold hashes and numbers only. In this stage these two lanes, and every config that contains one (pairs with them and config (d)), are score-only: scored, reported, `eligible: false (no live path)`, never selected; if one would have won, item 7 reports it as the best ineligible config and a live path is a follow-up decision for the operator.
3. Lanes: every lane ranks after access control and the product filter, with the `B2-adopted` routing, ties by `chunk_id`, as the S8 dense lane. Fusion is the S9 RRF (k 60, depth 50, equal weights, ties by `chunk_id`), over two or three lanes; k, depth and weights are not tuned. Each lane's ranked list per question is computed once and reused by every config (`Cached`); this must not change any result.
4. Configs, scored on dev and holdout with the S8 metrics, results `eval/results/Dense2.json` (holdout aggregates only, byte-identical across runs; `python3 retrieve.py --dense2`): (a) each lane alone; (b) `bm25+X` for every lane X: the four stored lanes (granite, bge-m3, qwen3, harrier) and the six new ones; (c) `bm25+X+Y` for every unordered pair of those lanes; (d) `bm25+bge-m3+m3-sparse+m3-colbert`; (e) controls, report-only and never eligible: `bm25+granite+granite` (dense weight 2/3) and `bm25+bm25+granite` (lexical weight 2/3), so a three-lane gain can be compared with pure re-weighting. `bm25+bge-m3` is always reported (BV2 acceptance decision 3).
5. Live eligibility, from item 0 only. Per config, over its distinct models (two m3 outputs and bge-m3 are one model): (i) memory: the sum of `need_gb` is at most 4.0 GB, so two encoders can be loaded together on this machine (6.9 GB total); (ii) speed: the sum of `query_median_s` is at most 2.0 s; (iii) `m3-sparse` and `m3-colbert` have no live path; a config containing one is ineligible; (iv) a "pipeline suspect" lane (item 1) is ineligible.
6. Selection and adoption, fixed before any run:
   (i) The pool is the eligible configs in (b)–(d); its size N is written to `Dense2.json`. Best = highest dev EvidenceMRR (equal values: by name). Tied = every pool config whose paired bootstrap 95 % interval of the per-question EvidenceRR difference against the best includes 0 (10 000 resamples, seed 0, dev answerable questions; S9 item 5). If the base is in the tied group, the rule keeps it and nothing switches (BV2 acceptance decision 3: switch only when another config wins outside the tie). Otherwise the simplest of the tied group is selected: fewer lanes (BM25 counts, so the base has 2), then the smaller sum of parameters over its distinct models, then the smaller summed query time, then name. Parameters (card values): bge-m3 568 M, qwen3 596 M, harrier 596 M, granite 312 M, emb-gemma 308 M, arctic-l2 568 M, e5-large-i 560 M, qwen3-4b 4.02 B. Reported next to the verdict, not used by it: the interval of the selected config against the base at the Bonferroni level for N.
   (ii) A selected config other than the base is judged against the base with the S5 rule (dev EvidenceMRR and MRR both higher, holdout EvidenceMRR at most one question lower) plus the S6 checks (a)–(c) ((a) referenced to `PRE_S6`). Pass: with one dense lane, `retrieve.DEFAULT_DENSE` switches as in S9 (decision 10). With two dense lanes, the multi-lane interface (`DEFAULT_DENSE` as a tuple, `retrieve(dense=...)` accepting it, trace lane names from the tuple, one encoder cache slot per lane, the memory gate counting memory the process already holds) is built and tested in this stage first; if it is not finished, the verdict is "recommended, not switched", and Rerank and Benchmark-4 use the benchmark path (`path_lane`). Fail: the answer path stays the base. Benchmark-4 item 5 scores the base and this selection once on a fresh holdout; a drop there is a finding for the combined acceptance (the switch is a one-line revert).
   (iii) `holdout_v2` has been scored by BV2, B3 and B2 and is not blind any more (Planned order decision 2026-10-25 (2)); here it is only the S5 guard. Dense-2 does not read `holdout_v3`.
7. Reported (`Dense2.json`): a `table` of all configs (dev / holdout EvidenceMRR, MRR, EvidenceHit@1 / @6, Contamination@6, paired interval against the base on dev and on dev + holdout pooled, labeled "seen data, not a blind test", lanes, distinct models, parameters, GB, query seconds, eligibility with reason, licence, truncation counts); the best ineligible config with its interval against the best eligible one; dev per-category EvidenceMRR of every eligible config; the Gemini reference rows copied from `gemini_v2.json` (record only, nothing sent or recomputed, never eligible); the control differences of (e); per lane, the dev answerable questions whose evidence chunk is truncated for that lane and the lane's dev EvidenceMRR on those and on the rest; complementarity of each (b) config against BM25 as S9 (dev ids, holdout counts); the rule's `verdict` and a separate claude_2 `recommendation` (best config overall, pooled interval), so the operator sees where they differ.
8. Tests: the stored-score lane (filter, access control, ties, score ≤ 0 not returned, a question without stored scores raises, a stale `scores.jsonl` refused); three-lane RRF on toy rankings and the cache gives the same result as no cache; eligibility (m3 configs and suspect lanes ineligible, distinct models counted once) and selection (an ineligible config is never selected even when best; base in the tied group gives no switch; equal dev scores order by name; the simplest rule) on toy numbers; sparse and multi-vector scoring on toy vectors; the base and `bge-m3` rows reproduce `B2.json` `b3_on_b2` (0.7433 / 0.6982 and 0.7663 / 0.7362); Dense2.json sealing; S8, S9, BV2, B3, B2 result files unchanged.

Operator list for the combined acceptance: the incumbent is kept inside the tie group (BV2 decision 3; earlier runners selected the smallest model of the tie, which gave the same answer only because granite was the smallest); the Gemma mirror and its licence (`weights: unverified` if so); Rerank is measured on the Dense-2 path.

Out of scope for Dense-2: tuning k / depth / weights, four or more lanes except (d), a live path for `m3-sparse` / `m3-colbert`, chunk windows, rerank, Gate, chunking or BM25 changes, vector DB, sending data to any external API (model downloads only fetch files).

Result 2026-10-25 (claude_2; review `reviews/2026-10-25-Dense2.md`: round 1 FAIL (1 blocking: `weights: unverified` missing), fixed in 021f49d, round 2 PASS): **no switch; the answer path stays `bm25(B2-adopted)+granite`** (dev / holdout_v2 EvidenceMRR 0.7433 / 0.6982). 68 configs, 8 models measured, none skipped; 12 live-eligible. Best eligible `bm25+qwen3+emb-gemma` (dev 0.7813, holdout_v2 0.7274; 3.0 GB, 1.79 s); base not in its tie group, so the simplest tied config `bm25+emb-gemma` was selected (dev 0.7581, holdout_v2 0.7262; 1.4 GB, 0.37 s) and failed S6 check (b) on dev (one multi-product question worse; holdout_v2 checks all pass), so the verdict is not adopted. Best ineligible (quality only, for the GPU server): `bm25+qwen3-4b+m3-colbert` dev 0.8123, holdout_v2 0.7673 (9.2 GB, 3.49 s). Live measurements (GB / s per query): granite 2.3 / 0.10, emb-gemma 1.4 / 0.37, arctic-l2 2.2 / 0.39, harrier 3.9 / 0.45, bge-m3 3.7 / 0.54, e5-large-i 3.7 / 0.57, qwen3 1.6 / 1.43, qwen3-4b 5.5 / 2.95. No lane pipeline-suspect; Gemma mirror `weights: unverified`. Operator decisions: whether to accept `bm25+emb-gemma` despite check (b) (claude_2 recommends keeping the rule's verdict for the hand-in); item 0 reading "8 chunks at 10–100 %" implemented as 30–100 %; the Gemma mirror licence.

## Rerank（重新排序，舊 stage 13）— local cross-encoder over the fused candidates (spec 2026-10-25; fault-finder `reviews/2026-10-25-Rerank-spec.md`, triage `reviews/2026-10-25-Rerank-spec-triage.md`)

Planned order 13 (operator 2026-10-21: 「Rerank: local cross-encoder, kept only if the ablation supports it」) and the 2026-10-25 decision (one run to Gate, several candidates side by side). Spec details are claude_2's (delegated). Goal: re-order the candidates of the answer path chosen by Dense-2 with a local cross-encoder (a model that reads the question and one chunk together and outputs a relevance score), and keep it only if the fixed rule says so. Scored on v2.

0. Measurements before any scoring (Rerank.0), nothing else heavy running (`os.getloadavg()[0]` at the start is recorded; a timing started above 1.0 is void and repeated). Sample: 50 dev v2 question ids, `random.Random(0).sample(sorted ids, 50)`. Candidates are those of the Dense-2 answer path. Per model, fp32 (F16 / BF16 checkpoints are upcast), 8 threads, batch 16, pairs length-sorted within a question, one warm-up batch, `max_length` and truncation as item 1: (a) median added time per question for N = 10, 20 and 50 separately (tokenize and score all N pairs; a pool smaller than N scores the whole pool); (b) peak resident memory of one process that does what the live path does: loads the answer path's encoder(s), encodes the sample questions, loads the reranker, scores the N = 50 pairs of the sample (a model already loaded counts once). Both go to `index/rerank/<model>/meta.json` (`need_gb` = peak rounded up to 0.1 GB, also the live memory-gate value). The eligibility table of item 4 is computed from `meta.json` and the licence alone, written to `Rerank.json` (`live`: per model and N: seconds, GB, licence, `eligible`, reason) before any dev question is scored, and not changed afterwards. A model whose measurement cannot be made (does not load in one retry, code not reviewed) is ineligible. Batch size and thread count are constants; stored scores are what `Rerank.json` reads, so a live `retrieve()` score may differ from the stored one in the last digits.
1. Models (one at a time; licence and parameter count from the card):
   - `bge-rr-m3`: `BAAI/bge-reranker-v2-m3` (Apache-2.0, 568M; no custom code).
   - `gte-rr`: `Alibaba-NLP/gte-multilingual-reranker-base` (Apache-2.0, 306M; custom code in `Alibaba-NLP/new-impl`).
   - `jina-rr`: `jinaai/jina-reranker-v2-base-multilingual` (278M; CC-BY-NC-4.0, non-commercial; custom code in its own repo). Measured as a reference only, never selected for the answer path.
   Pinning: weights and code are pinned by constants in `embed.py`, not resolved at run time: `revision=<sha>` and, for a model with custom code, `code_revision=<sha>`. Both shas are written to `meta.json`. A model with custom code is used only after (1) its code files at the pinned shas are in `index/rerank/<model>/code/`, (2) a reviewer agent has read them in full (network access, `subprocess`, `exec` / `eval`, `os.system`, pickle, file writes, telemetry) and the finding is saved under `reviews/`, (3) the sha256 of every code file is written to `meta.json`, and (4) loading is from the local files with `HF_HUB_OFFLINE=1`. `jina-rr` is loaded with `use_flash_attn=False`; flash-attention is not a dependency, and `requirements-embed.txt` lists any added reranker dependency. A model that cannot be downloaded, reviewed or loaded in one retry at the pinned versions (Python 3.14, `transformers` 5.20.2) is skipped and reported; no debugging beyond that (deadline).
   `max_length` 512 tokens for query + chunk; only the chunk is cut (every dev question is shorter than 256 tokens, checked, so the query is never cut); chunks are not split into windows. `meta.json` counts the truncated pairs and lists the keys of the truncated chunks. Item 6 reports per model: the number of truncated candidate pairs; the dev answerable questions whose evidence chunks are all truncated (a chunk-level upper bound, as the evidence may sit in the first 512 tokens); and the config's dev EvidenceMRR on those questions and on the rest. The verdict `no rerank` is stated with this limit: it concerns a 512-token reranker, not rerankers in general.
   Qwen3-Reranker and other LLM-based rerankers are out of scope (Planned order 2026-10-21: LLM-based ranking waits until the retrieval stack, rerank included, is done; they also cost 28 decoder layers per pair on this CPU).
2. Candidates: the N candidates are the top N of the answer path's fused ranking (`Fused.search(query, N)`, `retrieve.DEFAULT` lanes, B2-adopted switches, access control and product filter applied by every lane); `retrieve(k)` reorders those N and returns the first k (k ≤ N); a pool with fewer than N chunks is scored whole; the wrapper keeps `last_route` and `last_ranks`. The cross-encoder scores (question, prefix representation of the chunk). Scores are stored as raw logits (activation identity), 6 decimals; no sigmoid is applied or stored. Scores live under `index/rerank/<model>/` (gitignored `index/`) with a `meta.json` holding `settings` (a hash of revision, `code_revision`, `max_length`, truncation rule, dtype, representation, activation) and `corpus` (as `retrieve.corpus_hash`); loading refuses a store whose `settings` or `corpus` differ. Keys are hashes of question and chunk text, never text.
   Scoring is tiered. Tier 1: for every model that is live-eligible at some N, all dev questions at its largest live-eligible N (the smaller N re-use the first scores). Tier 2 (quality only): every other licence-eligible model, all dev questions at N = 20. Tier 3: `jina-rr` (reference), all dev questions at N = 20. Before tier 1 the 50-question sample of item 0 is also scored at N = 20 for every model (reference, low power, labeled). Tiers 2 and 3 run after tier 1, in the background, and what is not finished at the hand-in cut-off is reported as `not run`; they never delay Benchmark-4 or Gate.
3. Configs per model, scored with the S8 metrics: (a) `rr-N`: the top N re-ordered by cross-encoder score, ties by base rank; (b) `rrf-N`: RRF score of the base rank and the cross-encoder rank (k 60, equal weights) over the top N, ties by base rank. A chunk outside the top N keeps its base position after the N reordered ones. N ∈ {10, 20, 50}; 3 models × 2 × 3 = 18 configs plus the base (no rerank). This grid is not tuned (k 60, equal weights, one cap for all models). Holdout aggregates are produced for the base and the configs of the tied group (item 5) only; every other config is dev only. Results `eval/results/Rerank.json` (holdout aggregates only, byte-identical; `python3 retrieve.py --rerank`).
4. Live eligibility per (model, N), from item 0 only: licence allows commercial use; median added time at most 5.0 s; combined peak (item 0 (b)) at most 4.0 GB. The verdict of item 5 uses live-eligible configs only. `Rerank.json` also reports, separately and never applied to `retrieve.DEFAULT`, a `quality_verdict`: the same rule over all licence-eligible configs with full dev scores (tiers 1 and 2), dev only, with the reason each excluded config is not live (for stage 15 on the GPU server).
5. Selection and adoption, fixed before any run. Category guard (dev): for every category with at least 20 answerable dev questions the paired bootstrap 95 % interval of (config − base) per-question EvidenceRR (10 000 resamples, seed 0; `paired_interval`) must not lie wholly below 0; categories with fewer answerable questions, or none, are reported and not gated. The pool is the live-eligible rerank configs that pass the category guard; its size is written to `Rerank.json`. Best = highest dev EvidenceMRR in the pool (equal values: by name). Tied = every pool config, and the base, whose paired bootstrap 95 % interval of the per-question EvidenceRR difference against the best includes 0 (Dense-2 item 6 (i)). `jina-rr` and any licence-ineligible config are not in the pool, so they can neither be the best nor define the tie group. If the base is in the tied group, the verdict is `no rerank`. Otherwise the tied configs are tried in order of cost: smaller N, then `rr` before `rrf` (a cost rule: `rr` has no second ranking to fuse), then fewer parameters, then faster, then name; the first that passes the S5 rule and the S6 checks (a)–(c) on dev and holdout becomes the verdict. If none passes: `no rerank`, with the failing check of each. The S6 rule is conservative ((c) has no tolerance beyond 1e-4), so a neutral reranker is expected to fail it, which means no rerank. The rerank lane exposes `last_route` and every row keeps `route`. The dev gain of a selected config is optimistic by construction; the holdout guard and Benchmark-4 are the controls. Benchmark-4 item 5 scores the Rerank selection once on `holdout_v3`; a drop below the base is a finding for the combined acceptance, not an automatic revert.
   Pass: the CLI and `retrieve()` rerank. Per hit the trace and the rows carry `base_rank`, `rrf_score` (the base score) and `ce_score` (the raw logit). The `score` a config returns is `ce_score` for `rr-N` and the RRF-of-two score for `rrf-N`; `Rerank.json` records which. Gate derives its thresholds after Rerank is decided, from the adopted path's score or from the stored `ce_score` as an offline Gate candidate.
6. Reported per config: tier (or `not run`), overall and per-category dev EvidenceMRR, Hit@1, EvidenceHit@1, the dev interval against the base, holdout aggregates (tied group only), added time, memory, licence string, revision and `code_revision`, parameter count, truncation numbers of item 1, the category guard and the failing check; dev per-question changes against the base (ids only). Two separate fields as in Dense-2 item 7: `verdict` (the rule) and `recommendation` (claude_2), plus the best config that is not live (quality only) next to the live verdict.
7. Tests: rerank order and ties by base rank on toy scores; N = 10 / 20 re-use the first scores; `rrf-N` on toy rankings; a chunk outside the top N keeps its place; the eligibility, category guard (including `None` categories), base-first tie and cost cascade on toy numbers; product filter and access control unchanged after rerank; `retrieve(k)` with k ≤ N and a pool smaller than N; the live memory gate refuses with a message below `need_gb`; truncation cuts only the chunk; the store refuses a different `settings` or `corpus`; `retrieve()` and the CLI show `base_rank`, `rrf_score`, `ce_score` when rerank is on; Rerank.json sealing; earlier results unchanged.

Operator list for the combined acceptance: the rule's verdict on this machine versus the quality verdict for the GPU server; the 5.0 s and 4.0 GB limits are claude_2's numbers; remote-code models are used only after the recorded code review; the 512-token cap and its measured loss; Qwen3-Reranker not run; Gate thresholds are derived on the adopted path, so a later revert after Benchmark-4 needs them re-derived.

Out of scope for Rerank: training or fine-tuning, LLM rerankers, query rewriting, windowing of chunks over 512 tokens, a live path for models whose code has not been reviewed, tuning k or score thresholds (Gate), sending data to any external API.

(Superseded 2026-10-25 by the iGPU paragraph below.) Operator 2026-10-25 (after the first measurement on this machine, 「我覺得本機處理rerank不是很划算跟有效率的方法」; option chosen 「停掉，改到 GPU 做」): Rerank is not run on this CPU machine and moves to the GPU server (with stages 14b / 15). Items 0–7 stay as the spec for that run; the code (`embed.py --rerank-measure / --rerank-score`, `retrieve.py --rerank`) stays and is not changed. Consequences: no `Rerank.json` here; the answer path for Gate and Benchmark-4 is the Dense-2 path (`bm25(B2-adopted)+granite`, no rerank); Gate candidate (D) has no stored `ce_score` and is reported `not run`; `--bench4` needs a change to treat a missing `Rerank.json` as "Rerank not run" (when the work resumes).

Result 2026-10-25 (claude_2): **stopped by the operator; not run on this machine.** Item 0 measurement of `bge-rr-m3` (fp32, 8 threads, 50-question sample, N = 10 / 20 / 50, 4 000 pairs plus the warm-up batch) started at load average below 0.8 at 08:52 and had not finished at 10:14 (82 min) when it was stopped, so nothing was written to `meta.json` `live` and no eligibility table exists. From the elapsed time alone the average is more than 1.2 s per pair (82 min / 4 000 pairs, a lower bound), so N = 50 would add roughly a minute per question, far above the 5.0 s limit; this is an estimate, not an item-0 measurement. `gte-rr` was not measured; `jina-rr` was skipped earlier (custom code does not load under `transformers` 5.20.2; non-commercial licence, reference only). Cause: a cross-encoder runs the full model once per (question, chunk) pair and cannot be precomputed, and this machine has no GPU. No review: no results to review; the code was reviewed earlier (`reviews/2026-10-25-Rerank-code-review.md`).

Operator 2026-10-25, iGPU (after the iGPU trial; 「好，恢復 Rerank，改用內顯」; fault-finder `reviews/2026-10-25-Rerank-igpu-spec.md`, triage `reviews/2026-10-25-Rerank-igpu-spec-triage.md`): Rerank resumes on this machine, on the Intel iGPU (UHD Graphics, Alder Lake-P, 48 EU, memory shared with the system). This paragraph supersedes the deferral paragraph above; items 0–7 apply with the changes below. Item 1's one-retry rule is lifted once, for the converter of A: one conversion attempt per model, a failed check means skipped. Spec details are claude_2's (delegated).

Trial behind the decision (scratch scripts, not item-0 measurements): 20 pairs at 512 tokens: `bge-rr-m3` 2.43 s/pair on the CPU in fp32 with 4 threads (8 threads 2.75, 12 threads 2.87) and 0.71 s/pair on the iGPU; `gte-rr` 0.91 and 0.147 s/pair. The `gte-rr` IR with granite in one process, 9 sample questions of mixed length: N = 10 median 1.42 s per question, N = 20 median 3.40 s, `MemAvailable` drop 3.32 GB. Padding to a multiple of 128 was slower (N = 20 median 5.40 s). `AUTO:GPU,CPU` cumulative throughput was slower than the GPU alone (0.40 vs 0.19 s/pair) and makes a score depend on the device that ran it; not used.

A. Backend. Each model is converted once, before item 0, in its own process (`embed.py --rerank-convert MODEL`): pinned weights to OpenVINO IR (`openvino==2026.4.1`, weights compressed to f16) in `index/rerank/<model>/ov/`, write-once (an existing IR is never overwritten), with the sha256 of `model.xml` and `model.bin` (and the openvino version) in `ov/ir_sha256.json`. Item 0, every tier and the live `retrieve()` use `reranker()`, which re-hashes the IR (refuses a mismatch), runs the memory gate, compiles the IR on device `GPU` with `INFERENCE_PRECISION_HINT` f16 (no `CACHE_DIR`, default performance hint) and returns the tokenizer and the compiled model; the torch model is not loaded, `check_code` and the shim run only at conversion, and `torch.set_num_threads` is no longer called. There is no CPU fallback: no GPU device, or a device whose name does not contain "Intel", is refused in `reranker()`, which the live path reaches only on a store miss (stored scores need no openvino). `rr_encode` returns numpy arrays. This replaces 「fp32 (F16 / BF16 checkpoints are upcast), 8 threads」 in item 0; batch 16, length sort, padding to the longest pair of the batch, one warm-up batch and `max_length` 512 cutting only the chunk are unchanged. The operator's 「8 → 4 threads」 point is moot (the reranker no longer runs on the CPU; conversion uses 4 torch threads). Single-threaded use only (one infer request, no lock).
B. Conversion checks, every model. `transformers` 5.20.2 leaves non-persistent buffers of custom code uninitialised (`gte-rr` failed with an IndexError, on the CPU too). The converter rebuilds the model from its config with real initialisation and loads the trained weights (`missing` and `unexpected` both empty); every buffer is finite and every `position_ids` buffer equals `arange`; for custom code the rebuilt class's module file lies under the pinned `code_revision`; the shim is applied. Then 8 fixed (question, relevant, irrelevant) triples, constants in `embed.py` written for this check (never benchmark or chunk text), are scored by the rebuilt torch fp32 model and by the compiled IR: all scores finite, relevant above irrelevant in every triple on both, max |IR − torch| ≤ 0.1 logit, Spearman ≥ 0.99. The numbers go to `meta.json` (`conversion_check`, with `FULL_DEVICE_NAME` and `DEVICE_ARCHITECTURE`). A failed check: the IR is removed and the model is skipped, reported; the constants are not tuned afterwards.
C. Settings. `rr_settings` and the stamped `meta.json` replace `"dtype": "float32"` with `backend` (openvino and its version), `device` `GPU`, `precision` `f16`, the IR sha256, `batch` and the padding rule; `threads` is dropped. A store made under the old settings is refused, and a reconversion changes the settings, so it cannot pass silently (after item 0 it needs the operator). The stopped CPU attempt's `index/rerank/bge-rr-m3/meta.json` (settings only, no scores, no `live`) is moved to `index/rerank/_cpu-stopped/bge-rr-m3/`, not deleted; `gte-rr`'s `meta.json` (only `code_sha256`) and `code/` stay.
D. Memory. Device memory of the iGPU is system memory and may not show in the process's resident size. Item 0 (b) takes a 5 s `MemAvailable` baseline before the first load (`baseline_range_gb`; above 0.1 GB the run is void and repeated), samples `MemAvailable` every 0.1 s during the process, and records `peak_gb` (resident) and `drop_gb` (baseline minus the minimum); `need_gb` is the larger, rounded up to 0.1 GB, with `need_gb_from`. The live gate compares `MemAvailable` plus the process's resident size with `need_gb`. `load_s` (load and compile) and `warmup_s` are recorded.
E. Contention. The load-average check does not see the GPU. Item 0 refuses to start while a process outside the desktop allowlist (gnome-shell, Xwayland, mutter, ibus, the terminal) holds the render device, and records the holders. Item 0 runs one model per fresh process; the iGPU jobs (item 0, tiers) never run alongside another model job (encoding for Benchmark-4 or Gate) or each other.
F. Stored and live scores come from the same IR on the same device. They agree within the parity bound recorded by item 0: after the timing, the N = 20 pairs (N = 10 if item 0 stopped there) of the first 10 sample questions are scored again in one mixed batch as `run_rerank` does, and `parity` (`max_abs`, `top_rank_flips`, `n_pairs`) goes to `meta.json`; a record, not a gate. `rr_score` refuses any non-finite logit (nothing of that batch is stored) and `rr_summary` refuses a store holding one.
G. Item 0 stops at the first N whose median exceeds 5.0 s (time grows with N); the larger N are ineligible with reason "not measured: over the limit at a smaller N", and `stopped_after_n` is recorded. Only the operator may remove a recorded `live`, with the reason saved in `Rerank.json`.
H. Models. `jina-rr` stays skipped, so 2 models are compared (`bge-rr-m3`, `gte-rr`); the 2026-10-25 decision asked for several candidates side by side. From the trial `bge-rr-m3` is expected to be ineligible at every N (about 7 s at N = 10), so the comparison is expected to be `gte-rr` live and `bge-rr-m3` quality only (tier 2, N = 20). The `quality_verdict` is now f16 on this machine's iGPU, dev only, never applied; the verdict note reads "on this machine's iGPU (OpenVINO f16)".
Consequences and order: convert both models; item 0 for `gte-rr`, then `bge-rr-m3`; `Rerank.json` eligibility; tier 1, then tier 2; `retrieve.py --rerank`; review. After `Gate_fit.json` is committed and `holdout_v3` exists, `embed.py --rerank-score <model> --n <N> --sets holdout_v3` runs for the Rerank selection and for Gate (D)'s (model, N), so Benchmark-4 and Gate can score them on v3. The planned `--bench4` change for a missing `Rerank.json` is not needed.
Operator list additions: scored in f16 on the iGPU, with the loss against fp32 as `conversion_check` and the stored/live gap as `parity`; 2 models instead of 3; the GPU contention rule covers this machine's desktop only.

Result 2026-10-25, iGPU (claude_2): **adopted `gte-rr:rr-10`** by the rule (`eval/results/Rerank.json`; `retrieve.DEFAULT_RERANK = ("gte-rr", "rr", 10)`). Conversion: `gte-rr` passed (max |IR − torch| 0.017, Spearman 0.999, 8/8 triples); `bge-rr-m3` failed (Spearman 0.980 < 0.99 with max |Δ| 0.018: its irrelevant pairs all score about −11.03, a cluster narrower than f16 resolution reorders) and is skipped under amendment B's one-attempt rule; no quality-only model remains (`jina-rr` skipped earlier). Item 0 for `gte-rr` (50 sample questions, load average 0.89, only desktop processes on the render device): median added time 2.45 s at N = 10, 4.94 s at N = 20, 10.57 s at N = 50 (not live-eligible); `need_gb` 3.4 (from the `MemAvailable` drop 3.36 GB; resident peak 2.88 GB); parity of per-question and mixed batches: max |Δ| 0.0, 0 rank flips over 200 pairs. Tier 1: dev and holdout_v2 at N = 20 (10 960 pairs). Pool 4 configs (`rr`/`rrf` × 10/20); best `gte-rr:rr-10`, base outside the tie; first in cost order, passes S5 and S6 (a)–(c). Dev EvidenceMRR 0.7433 → 0.8022 (interval vs base [0.020, 0.099]), Hit@1 0.677 → 0.770, EvidenceHit@1 0.650 → 0.732; holdout_v2 EvidenceMRR 0.698 → 0.755, EvidenceHit@1 0.597 → 0.671, EvidenceHit@6 0.857 → 0.888. Worse: dev escalation 0.900 → 0.667 (n = 5, not gated); holdout_v2 alias 0.441 → 0.333 (n = 14), cross_product 0.903 → 0.868, known_errata 0.917 → 0.889. Truncation: 824 candidate pairs cut at 512 tokens; 50 dev questions whose evidence chunks are all cut score 0.685 against 0.831 on the rest. The live path now needs the iGPU for a pair that is not stored (about 2.5 s per question at N = 10). Review: `reviews/2026-10-25-Rerank.md`.

## Benchmark-4（新保留題）— a fresh sealed holdout before Gate (spec 2026-10-25; fault-finder `reviews/2026-10-25-Benchmark4-spec.md`, triage `reviews/2026-10-25-Benchmark4-spec-triage.md`)

Planned order decision 2026-10-25 (2) (operator 「2好」): `holdout_v2` has gated BV2, B3, B2 (and the B2.1 re-run), Dense-2 and Rerank, so it is no longer a blind test. Benchmark-4 writes a new sealed holdout that nobody on the implementing side has seen, used for (a) one blind check of the end-to-end retrieval path chosen by Dense-2 and Rerank, and (b) the Gate's held-out targets (roadmap row 8). Spec details are claude_2's (delegated). Rules are BV2 rules 5–9 except where stated; no new dev questions.

1. File `eval/holdout_v3.jsonl`, ids `ho4-NNN`, about 186 questions: answerable about 111 (CANopen about 50, up to 51, from sections no v2 dev question uses as evidence; MIT 15; each PJI document 10; cross_product_disambiguation 15), `ambiguous` 30, `unsupported` 45. No `escalation` and no `known_errata`: every errata entry is already used once (BV2 item 5, 「每個錯誤只出一題」) and ESCALATE is deferred (decision 2026-10-25 (3)); later ESCALATE work writes its own set. Answerable categories are spread as in the BV2 new holdout, with at least 10 technical_identifier questions in a notation different from the document (`doc_form:` note; 5 asked per CANopen batch; shortfall listed). CANopen questions come from sections dev does not use, so table-fragment text may be over-represented; Bench4 reports CANopen separately. Batches: H01–H04 pji57, pji78, pji106, mit; H05–H07 CANopen (the fresh pool dealt by size so each batch gets the same large / small mix); H08 cross; H09–H11 non-answerable (ambiguous 10 + unsupported 15 each, one generic angle per batch: mechanical and thermal limits / electrical, communication and software setup / commercial, certification and operation); H12 a spare non-answerable batch. Only the two Gate categories have a minimum: if ambiguous or unsupported ends more than 10 % below plan, H12 runs once through the whole pipeline; no second top-up. Other shortfalls are accepted and listed.
2. Facts: a new answerable question must not test a fact a v2 dev question tests (same-fact pass, BV2 item 8, against `benchmark_v2_dev.jsonl` only). A non-answerable question must not repeat the attribute or topic of a dev question of the same category. The evidence-overlap check (BV2 item 6) runs inside two classes: ambiguous against ambiguous, everything else against everything else (an ambiguous question is not a fact test). Overlap with `holdout_v2` is allowed: decisions on it saw aggregates only (BV2 item 9), so v3 is blind to the implementing side, not independent of the facts that gated earlier stages at aggregate level.
3. Process (BV2 items 5, 7, 8, 9): Sonnet writers that see only their sections; blind Sonnet verifier; third-agent adjudication; same-fact pass; then one independent audit agent for every ambiguous and unsupported question (is it really unsupported: corpus searched with at least three keyword forms, Chinese and English; is it really ambiguous: does the answer differ by product or mode; is the relevant set complete), writing keep / rewrite / drop decisions in the same-fact format, rewrites blind-verified again. Every brief and command uses the work directory `/home/ben/dexmart-rag-sealed/bv4/` and `env -u PYTHONPATH python3 eval/bv2.py --stage bv4`; the main thread never runs `bv2.py` without `--stage bv4`. Briefs are self-contained (they quote the rules they need), name the batch only (agents read their batch record in `plan.json` and their sections in `src/` themselves), and return ids and counts only. The main thread does not open `plan.json`, the work directory or `eval/holdout_v3.jsonl`; this is an assertion by claude_2 (no file permission can stop a same-user process). The briefs sent and the counts returned are saved in `reviews/2026-10-25-Benchmark4-agent-log.md` for the reviewer. `merge` shuffles the questions with seed 0 before numbering, so ids do not reveal document or category.
4. Validation and acceptance numbers: `benchmark.py --validate --file eval/holdout_v3.jsonl` passes and prints ids only; `pipeline.py update` covers the file with the same sealing; the file is staged by its path only; rag-reviewer does not open it or the sealed directory and reviews ids, counts, `--validate` output, code and the agent log. Question vectors for v3 are embedded locally (embed prints counts only). `merge` prints, numbers only: per-category counts against plan, evidence overlap with v2 dev (must be 0), questions with `doc_form`, answerable questions whose relevant set includes a dev-used section (reported, not a failure). The acceptance report also gives writer / verifier agreement, adjudicated, unsettled, replaced by the same-fact pass, corrected by the audit, dropped. Operator sample in the sealed directory: 20 questions (seed 0, 14 agreed / 6 adjudicated) + 4 ambiguous + 4 unsupported + every unsettled one; more than 3 wrong: redo the batch or category where they concentrate and re-score.
5. Use: scored once, after Dense-2 and Rerank have chosen the path and after the Gate thresholds are committed (commit hash quoted in the Result), on `bm25+granite` (base), the Dense-2 selection, the Rerank selection, and `bm25+bge-m3` (record only, BV2 acceptance decision 3); if Dense-2 switched the path, also base + the Rerank selection. Results `eval/results/Bench4.json`: aggregates only (no rows, no per-question decisions, no failing-id lists, `retrieve.seal`), categories with fewer than 8 questions listed as "n < 8, not reported"; `n_answerable_scored` as scored. A finding for the operator is: EvidenceHit@6 of the chosen path below the base by more than one question's share, or the paired bootstrap 95 % interval of the EvidenceMRR difference (chosen − base) wholly below 0; no retrieval choice is changed from these numbers. Gate reports on `holdout_v3` only the two targets that exist now, ambiguous → CLARIFY and unsupported → ABSTAIN, each as k / n with a Wilson 95 % interval (target met = point estimate ≥ 90 %; 90 % is proven only with zero misses at these sizes), plus the PASS rate on answerable questions; the ESCALATE target of roadmap row 8 is not evaluated (one line in the report). A miss is a finding; thresholds are not retuned on v3, and nothing is re-run after a look at a result to change anything (roadmap rule 1).
6. Tests: the bv4 plan (quotas, spare flag, no dev-used section in the CANopen pool, prefix, size-sorted dealing, refuses with drafts present); the overlap class split; a toy run of plan, merge, sample and sheet in a temporary work directory with `HOLDOUT_V3` patched; merge shuffles deterministically and ids do not follow batch order; validate on a toy holdout prints ids only; Bench4.json sealing with the n < 8 rule; embed includes v3 questions when the file exists and the v2 truncation counts are unchanged.

Out of scope: new dev questions, customer questions, changing v1 / v2 files or `eval/bv2_workflow.js`, sending data to any external API.

Result 2026-10-25, scoring (claude_2): `holdout_v3` scored once (`eval/results/Bench4.json`, aggregates only), after the Gate thresholds were committed in `1c25f5f` and the v3 rerank scores were stored (`gte-rr`, N = 10). 111 answerable questions. EvidenceMRR / EvidenceHit@1 / EvidenceHit@6: base `bm25+granite` 0.753 / 0.649 / 0.901; chosen `bm25+granite+gte-rr:rr-10` 0.804 / 0.721 / 0.919; Dense-2 selection `bm25+emb-gemma` (not adopted) 0.805 / 0.730 / 0.910; `bm25+bge-m3` (record) 0.800 / 0.712 / 0.937. No finding (the chosen path is not below the base). The Rerank gain seen on v2 holds on the fresh set (+0.051 EvidenceMRR; paired interval [−0.012, 0.114], not proven). CANopen reported apart (item 1; `by_document`, added after the first scoring at review round 1, no choice changed): EvidenceMRR CANopen (n = 51) base 0.751 → reranked 0.853, emb-gemma 0.795; other documents (n = 60) base 0.756 → reranked 0.763, emb-gemma 0.814. The Rerank gain on v3 comes almost entirely from CANopen questions. Review: `reviews/2026-10-25-Benchmark4-scoring.md`. Operator 2026-10-26: the 28-question spot check of the sealed table is skipped (「略過」); every v3 number rests on labels no person has checked.

## Gate（把關，舊 B5 / stage 14）— PASS / CLARIFY / ABSTAIN from retrieval evidence (spec 2026-10-25; fault-finder `reviews/2026-10-25-Gate-spec.md`, triage `reviews/2026-10-25-Gate-spec-triage.md`)

Planned order 14 and the 2026-10-25 decision (3) (operator 「3好」): Gate first decides PASS / CLARIFY / ABSTAIN; ESCALATE waits until engineering confirms the errata registry. Roadmap row 8: thresholds only from dev score distributions; held-out targets ambiguous → CLARIFY and unsupported → ABSTAIN. Spec details are claude_2's (delegated). Goal: after retrieval, decide whether the evidence is good enough to answer (PASS), whether the question must be narrowed first (CLARIFY: it does not say which product and the answer depends on the product), or whether the documents do not answer it (ABSTAIN). Gate never changes the hits; it adds a decision and its reasons to `retrieve()`, the trace and the CLI. No LLM.

1. Inputs, per question, from the answer path in force when Gate runs (the path chosen by Dense-2 and Rerank; not changed here): the top score s1 and the margin s1 − s2 of the path's returned scores (s2 = 0 with one hit); the BM25 lane's own top-1 score (`Fused.search` records the first score of each lane's list in `last_top`; hits unchanged, no second search); `names_product` = `route.products` non-empty or the `bare_model` detector `Analyzer.bare_product` fires (a Gate-only analyzer; the retrieval switches are not changed; B2 measured `bare_model` and did not adopt it for retrieval); the `product_id` of the top 6 hits (`None` is not a product). CANopen / MIT / CiA 402 are not products; unregistered families (OMSX, DEV, M0X, BVP) count as "no product named" and are a documented miss. On an RRF path s1 and margin are functions of the lane ranks only (a lane-agreement signal, not a content signal). The decision always uses the top 6 hits: `retrieve()` searches `max(k, 6)` and returns the first k (hits are prefix-identical). `eval/results/Gate_fit.json` records the corpus hash (`retrieve.corpus_hash`), a path signature (switches, dense lanes, b3, rerank config and N, model names) and the benchmark file hashes; a different live path (including `dense=None`, `b3` other than the default, other switches, `audience`) gives decision `UNAVAILABLE` with reason `OTHER_PATH`, a different corpus gives `UNAVAILABLE` / `STALE_CORPUS`, and no fit gives `UNAVAILABLE` / `NO_FIT`.
2. Candidates (deterministic; zero hits = ABSTAIN `NO_HITS` in every candidate):
   (A) control, roadmap row 8 literally: ABSTAIN if s1 < t_a (`LOW_SCORE`); CLARIFY if margin < t_m, strict (`MARGIN`); else PASS. Expected to add little on an RRF path; if Rerank adopts a cross-encoder path, (A) is fitted on that score.
   (B) score + product: ABSTAIN if s1 < t_a (`LOW_SCORE`); CLARIFY if not `names_product` and at least two distinct non-None `product_id` values appear among the top 6 hits (`NO_PRODUCT_MULTI_PRODUCT`); else PASS. B's CLARIFY ceiling on dev is 11 / 16, because 5 ambiguous dev questions have no product document in the top 6.
   (C) (B) with the ABSTAIN test on the BM25 lane's top-1 score (`LOW_LEXICAL_EVIDENCE`).
   (D) (B) with the ABSTAIN test on the stored cross-encoder `ce_score` (raw logit) of the highest-scored candidate of the Rerank pool, offline, even if Rerank does not reorder. D exists only for the (model, N) sets Rerank scored; if Rerank selects `no rerank`, D has no `holdout_v3` scores and is reported "dev and holdout_v2 only, not confirmed, not adoptable". D enters `retrieve()` only if its model is live-eligible and the live path computes `ce_score`; otherwise it is an option for the GPU server. No extra scoring pass is added for D.
   Always-PASS ("no gate") is a row in every table.
3. Fitting (dev v2 only; `escalation` and `known_errata` excluded and reported as counts): objective = (CLARIFY recall + ABSTAIN recall) / 2 subject to answerable → PASS ≥ floor, the floor applied inside the grid search. Each threshold's grid is `[0] + midpoints between sorted distinct dev values` (0 = off, never fires). Each candidate is fitted at floors 0.95, 0.90 and 0.85; the 0.90 fit is used for selection and adoption, the other two are shown so the operator can move along the trade-off (the floors are claude_2's numbers). Ties: higher answerable → PASS rate, then the lower threshold; (A) is fitted jointly, ties on t_a then t_m. Reported next to the fitted dev numbers (labelled "fitted, optimistic", k / n): the 5-fold × 20 cross-validated mean (folds stratified by group, seed 0) of the same constrained fit.
4. Selection: among the candidates that meet the adoption conditions (item 6), the highest dev objective at floor 0.90; equal: higher answerable → PASS rate, then the order C, D, B, A. The selection is frozen from dev before any holdout is scored. The report also shows, per other candidate, the stratified bootstrap 95 % interval (10 000 resamples, seed 0, CLARIFY and ABSTAIN rows resampled separately) of its objective minus the selected one's, for information. Pooled accuracy is not reported (always-PASS would win it).
5. Held-out report (no tuning, no retry): `Gate_fit.json` is committed and its hash quoted in the Result before `holdout_v3` is scored. Expected result, recorded here before any holdout is scored: the 90 % targets are not expected to be met at PASS ≥ 0.90 (dev CV: CLARIFY about 0.63, ABSTAIN about 0.1–0.4). Every candidate with its dev-fitted thresholds on `holdout_v2` (seen data) and `holdout_v3` (blind; 30 ambiguous, 45 unsupported): per group k / n with the Wilson 95 % interval; the roadmap target is met when the point estimate is at least 90 % (90 % is proven only with zero misses at these sizes); the answerable → PASS rate. The selected candidate is the one frozen from dev; the others are informational, and a switch of candidate after seeing `holdout_v3` makes it a selection set for that candidate. The ESCALATE half of row 8 (errata → ESCALATE ≥ 90 %) is open (decision 3). Holdouts: aggregates only.
6. Adoption: the selected candidate goes into `retrieve()` only if (a) answerable → PASS ≥ 0.90 on dev and on `holdout_v2`, and (b) the stratified bootstrap 95 % lower bound of its dev objective exceeds 0 (it beats always-PASS). Otherwise Gate is reported, not adopted, and `result["gate"]` is absent. When adopted: `result["gate"] = {"decision", "reasons", "thresholds", "candidate", "escalate_checked": false}`; decision PASS / CLARIFY / ABSTAIN / UNAVAILABLE; reasons from the codes of items 1–2 plus `OK`. `escalate_checked: false` says the decision did not check errata or escalation. Thresholds are read from `Gate_fit.json` at load time and never hard-coded. Roadmap caution 5 is met as "re-derive at every update" (`python3 retrieve.py --gate` after a corpus update; until then Gate says UNAVAILABLE), not as "relative score": the only dev signal with ABSTAIN power is an absolute lane score. The trace carries the features; `cli.py` prints the decision first, and in `--prompt` mode on stderr so the prompt text is unchanged.
7. Results, two files, byte-identical on a re-run, `python3 retrieve.py --gate`: `eval/results/Gate_fit.json` (dev only: per candidate and floor the thresholds, rates with k / n, CV, confusion tables, per-category answerable → PASS loss, the "CLARIFY rule alone" row (B with ABSTAIN off), the signal AUC table, the `adopt` block, hashes; committed before v3) and `eval/results/Gate.json` (adds the `holdout_v2` and `holdout_v3` aggregates, the escalation / errata decisions as counts with the unsafe-PASS count, the router-miss count (questions whose `entities.products` is non-empty while `names_product` is false), counts only, sealed). `--gate` reads an existing `Gate_fit.json`, so scoring v3 cannot change a threshold.
8. Tests: each candidate's decision at, below and above each threshold; the grid contains 0; the constrained fit differs from mean-of-three on a toy where they differ; tie rules; escalation and errata excluded from fitting; hits identical with and without Gate and for k = 1 and 6; `last_top[0]` equals a direct BM25 search; `names_product` (bare number, protocol name, unregistered family, alias); B with two products, one product, protocol documents only; no hits and one hit; stale corpus and other path give UNAVAILABLE; `escalate_checked` false; writing `Gate.json` does not change `Gate_fit.json`; `wilson` known values; `stratified_interval` and `cv` deterministic; no holdout ids or per-question decisions in `Gate.json`; offline versus live decision parity on a small dev sample (skipped without the encoder); a candidate with PASS 0.95 and recall 0 is not adopted.

Operator list for the combined acceptance: a wrong CLARIFY costs the customer one extra question, a wrong PASS on an ambiguous question is a silent wrong-product answer; this asymmetry and the 0.90 floor are claude_2's; difference with roadmap caution 5 (absolute score) and caution 7 (errata always ESCALATE before the registry: not possible without the registry, decision 3 read as the later instruction); Gate uses the `bare_model` detector that B2 did not adopt for retrieval; the next re-derivation needs a rotated holdout once `holdout_v3` is spent; dev labels bv2-119 / bv2-121 are arguable (no edit; ceiling 11 / 16 if they stand); D offline only unless live-eligible; what generation does on UNAVAILABLE (stage 15).

Out of scope: ESCALATE and the errata registry (waits for engineering), LLM-based answerability checks, changing retrieval or the `bare_product` pattern, per-product thresholds, a registry of unregistered product families, sending data to any external API.

Result 2026-10-25 (claude_2): fitted on dev on the reranked answer path (`eval/results/Gate_fit.json`, commit `1c25f5f`, sha256 `0647ae8e133a5ab8…`, committed before holdout_v3 was scored); the rule adopts **C** (`t_lex` 11.49). Dev: PASS 229/244, CLARIFY 11/16, ABSTAIN 9/18; holdout_v2: PASS 224/246, CLARIFY 3/15, ABSTAIN 6/16. On `holdout_v3` (scored once, after the fit was committed; Wilson 95 %): PASS 109/111 (98 %), CLARIFY 8/19 (42 %, [23, 64]), ABSTAIN 14/55 (25 %, [16, 38]). **Both Gate targets (90 %) are missed**; thresholds are not retuned on v3 (roadmap rule 1). Reading: retrieval scores and product matching keep good answers flowing (few false stops) but cannot tell most unsupported or ambiguous questions apart; this needs the answer-checking step of 14b / 15 (local LLM). Candidates B and D (same thresholds, D on `ce_score`) reach CLARIFY 8/19 and ABSTAIN 3/55 on v3. `gate_collect` skips `holdout_v3` while its rerank scores are missing (fit run) instead of failing. ESCALATE not evaluated. Review: `reviews/2026-10-25-Gate.md`.

Amendment to item 6, 2026-10-26 (acceptance item 8; operator 「全部按照你認為可以達到企業級RAG去建議跟設計」): Gate is adopted (`retrieve.GATE_ADOPTED = True`), so a missing `Gate_fit.json` or one that adopts no candidate gives `result["gate"]` = `UNAVAILABLE` with reason `NO_FIT` (item 1), never an absent field. Thresholds, candidates and outputs of `--gate` unchanged. Test: `test_gate_adopted_without_usable_fit_is_unavailable_not_absent`.


## Benchmark-5（英文題＋新封存題 holdout_v4）— an English dev slice and a fresh sealed holdout for model selection (spec 2026-10-26, revised after fault-finder `reviews/2026-10-26-GPU1-spec.md`)

Operator 2026-10-26 (goals converged in grilling, confirmed 「對，開始」; recorded in `docs/PROJECT_CONTEXT.md` 目標收斂): languages are Traditional Chinese and English; model selection on the GPU host uses the existing question bank, and real customer questions are kept for the final acceptance only. Every existing set is Chinese (English-only questions: dev 1 / 300, holdout_v2 0, holdout_v3 0), and `holdout_v2` and `holdout_v3` are both seen, so GPU-1 has no blind set and no English. Spec details are claude_2's (delegated). Rules are Benchmark-4 items 2–4 (writers that see only their sections, blind verifier, adjudication, same-fact pass, sealed work directory, briefs logged) except where stated.

1. Files: `eval/benchmark_v2_dev_en.jsonl` (ids `en-NNN`, dev, unsealed like dev, about 80 answerable English questions, categories in the same proportions as v2 dev answerable) and `eval/holdout_v4.jsonl` (ids `ho5-NNN`, sealed, about 240 answerable questions, about 35 % English). Answerable only: GPU-1 measures retrieval; the Gate categories get their own fresh set when the LLM answer check is built. Plan for holdout_v4: CANopen about 50 %, from sections no v2 dev or en dev question uses as evidence (Benchmark-4 item 1 rule); MIT and each PJI document about 10 % each; cross_product_disambiguation about 10 %; at least 10 % technical_identifier questions in a notation different from the document. These are plans, not minimums (for both files): the PJI and MIT documents have 13–18 chunks and are nearly covered by dev, so every shortfall from the same-fact pass is accepted and listed by document and category.
2. English questions are written as an English-speaking customer would ask (no translation of a Chinese question; model names in varied forms; not copying a document sentence, BV2 rule). A Chinese question and an English question may not test the same fact within one file. `merge` reports per language the mean share of question tokens that appear verbatim in the evidence chunk (lexical overlap), numbers only.
3. Facts: an en dev question must not test a fact a v2 dev question tests; a holdout_v4 question must not test a fact a v2 dev or en dev question tests (same-fact pass against both dev files). Overlap with holdout_v2 and holdout_v3 is allowed although GPU-1 selects on their per-question results (a same-fact pass against them too would leave almost nothing for PJI and MIT); so v4 is reported by document (CANopen apart from the rest) and with the share of v4 questions whose evidence section is also evidence in the selection set. The en dev file is written and merged first, so the holdout pass can check against it.
4. Process and sealing: Benchmark-4 items 3–4 with work directory `/home/ben/dexmart-rag-sealed/bv5/` and `--stage bv5`. The operator sample is skipped (operator 2026-10-26 skipped the v3 sample); labels are agent-checked only, and every v4 number says so. The main thread does not open `holdout_v4.jsonl`. On the GPU host the file is read only by scripts that key questions by hash and print counts.
5. Use: holdout_v4 is scored once, in GPU-1 item 8, after the GPU-1 selections are frozen. Aggregates only.
6. Tests: the bv5 plan (quotas, English share, prefix, shortfall listing), the en / holdout same-fact split, the lexical-overlap report, merge shuffle, validate prints ids only, embed and pool include the new files when present.

Out of scope: ambiguous / unsupported / escalation questions, customer questions, changing earlier sets.

Result 2026-10-26 (claude_2; agent log `reviews/2026-10-26-Benchmark5-agent-log.md`, counts and ids only for the holdout, briefs verbatim; code review `reviews/2026-10-26-Benchmark5-code-review.md`): both files written, labels agent-checked only (no operator sample).
- `eval/benchmark_v2_dev_en.jsonl` (commit 87c0740): 79 English answerable questions of 80 planned (pji106/protocol_howto 1 of 2: the replacement still overlapped and was dropped), 0 errors. Per document canopen 34, cross 9, mit 10, pji106 8, pji57 9, pji78 9; lexical overlap 0.181; evidence overlap with v2 dev 0; doc_form notes 10.
- `eval/holdout_v4.jsonl` (commit 31a74c9, sealed): 204 answerable questions of 240 planned, 0 errors. 18 batches; the same-fact pass (v2 dev and en dev) replaced or dropped most PJI / MIT / cross questions (122 of 240 flagged by the evidence-overlap program, more by the agents); 5 more dropped for remaining overlap. Per document canopen 107 (0.525), cross 23, mit 23, pji106 21, pji57 14, pji78 16; zh 134, en 70 (0.343); technical_identifier 66, doc_form notes 36 (0.176); lexical overlap en 0.237, zh 0.202; evidence overlap with v2 dev and en dev 0; 117 questions use a section that v2 dev or en dev also uses (reported); of the 107 CANopen questions, 23 list such a section among 2–5 relevant sections (each also lists a fresh section, none uses only dev sections; review round 1). Reported, not a failure (Benchmark-4 practice); whether GPU-1 item 8 also scores CANopen hits on fresh sections only is an operator decision. Shortfall by document and category (item 1, accepted): canopen/natural_language_paraphrase 25/28, canopen/protocol_howto 31/35, canopen/technical_identifier 51/57, cross 23/24, mit/protocol_howto 5/6, pji106/protocol_howto 1/2, pji106/technical_identifier 3/5, pji57/alias 2/5, pji57/exact_spec 6/7, pji57/natural_language_paraphrase 3/5, pji57/technical_identifier 1/5, pji78/alias 3/5, pji78/natural_language_paraphrase 2/5, pji78/protocol_howto 1/2, pji78/technical_identifier 3/5.
- Review round 1 flagged three same-chunk, same-value pairs (ho5-020 / 177, 032 / 179, 092 / 197) as possible same-fact duplicates; two independent agents (Sonnet; each read only those six rows, the first could also read the corpus) judged all three distinct, and a third (Opus, pair 032 / 179 only, which share chunks and answer_key) judged it distinct (the item asked differs); nothing was dropped. Briefs and returns verbatim in the agent log.
- Operator decisions (review rounds 1–2): (1) item 3 selection-set share deferred to GPU-1 item 8; (2) GPU-1 scoring of the 23 CANopen questions with a dev-used section: any relevant hit (current) or fresh sections only; (3) accept the duplicate-check verdicts; (4) accept the shortfall (pji57 14, pji78 16 questions; small per-document categories in GPU-1 item 8 may fall under the reporting floor).
- Not yet computed: item 3's share of v4 questions whose evidence section is also evidence in the selection set (holdout_v2 + v3); it is reported when GPU-1 item 8 scores v4. holdout_v4 is embedded and rerank-scored only once `eval/results/GPU1_freeze.json` exists (code review decision).
- Process notes (log): re-verify briefs let the re-verifier see the earlier verifier's sets in the file it updates (less blind; later batches told to decide before opening it); one adjudicator report gave a rewrite reason and section numbers (no question text, answer or evidence); concurrent same-fact agents clashed on 8 rows, which were redone; `apply` does not validate the `relevant` format.


## GPU-1（GPU 主機選 dense＋rerank）— choose the first-stage lanes and the reranker per production hardware tier (PASSED 2026-10-27; rag-reviewer 有條件通過 ×2; operator 「照現狀結案，差距交給新階段」; spec 2026-10-26, revised after fault-finder `reviews/2026-10-26-GPU1-spec.md` and triage `reviews/2026-10-26-GPU1-spec-triage.md`)

Operator 2026-10-26 (goals converged in grilling, confirmed 「對，開始」 to the summary that named this stage: 「在 GPU 機器上選出向量（dense）模型和重排（rerank）模型」): quality target for the finished system = at least 95 % of answerable questions answered and at most 0.5 % factual errors; the current focus is choosing the dense and rerank models on the GPU host (Isaac workstation, L40S 48 GB; data on AWS approved 「可以傳，用完刪除」); the production host is not decided, so the result is the best configuration per tier. On that confirmation claude_2 lifts, for GPU-1 only, the Rerank exclusion of LLM-based rerankers and the 2026-10-21 Planned-order rule 「LLM-based ranking waits until the retrieval stack is done」 (listed for the operator below); generation stays out of scope. Spec details are claude_2's (delegated). Goal: an LLM can only answer from the chunks it reads, so the objective is the evidence reaching the chunks the LLM reads, without chunks of another product.

0. Objective and target, fixed before any run. Primary = EvidenceHit@6 (the LLM reads the top 6: `GATE_N`, CLI prompt). Guard = Contamination@6 (questions with forbidden products only, as `benchmark.aggregate`). Target line (claude_2's numbers, 2026-10-26, from the goal: 95 % answered needs evidence in context for about 98 % when the LLM answers about 97 % of supported questions; a 2 % miss rate leaves about 0.2 % errors if the LLM wrongly answers one miss in ten): EvidenceHit@6 ≥ 0.98 (0.97 minimum) and Contamination@6 ≤ 0.01 (the base is at 0.036 on dev and 0.018 on holdout_v2; printed next to the target); every selection is labelled met / not met on the selection set and on v4. Reported, never selected on: EvidenceMRR, EvidenceHit@1, Hit@1, EvidenceHit@k for k ∈ {8, 10, 12}, the config's own first-stage recall at 50 (`config_recall@50`) and the recall of the union of all lanes' top 50 (`union_recall@50`), computed by a new function that does not change `benchmark.KS` or any earlier result file.
1. Sets. Selection set = the pooled answerable questions of v2 dev, en dev, holdout_v2 and holdout_v3 (about 700; all seen, labelled "seen data, not a blind test"). Blind set = holdout_v4 (item 8). Non-answerable questions of dev, holdout_v2 and holdout_v3: scored only for the base first stage at N = 50 (item 9). If en dev is late (item 10 fallback), the selection set is about 80 questions smaller and the English guard is reported, not applied; the English n is printed next to the guard.
2. Tiers (limits fixed before any run; four tier selections: T48, T24, TIGPU, TCPU):
   (T48) a 48 GB card that also holds the future LLM: retrieval models of a config together at most 16 GB and at most 1.0 s added per question on the L40S.
   (T24) a 24 GB card: at most 6 GB and at most 0.4 s on the L40S (derate for cards such as L4 / A10G, 1.5–2.6× slower). No quantized 4B / 8B variants (out of scope), so T24 holds the sub-1B models.
   (TIGPU) this laptop (6.9 GB, Intel iGPU, OpenVINO f16, `max_length` 512): candidates are the stored Dense-2 lanes except GGUF `qwen3-4b` (5.5 GB), with `gte-rr` (the one reranker with a passed OpenVINO conversion) at N ≤ 20 or no reranker; Dense-2 / Rerank live limits (4.0 GB, 2.0 s dense, 5.0 s rerank). Retrieval only: an LLM does not fit beside it.
   (TCPU) pure CPU: the Dense-2-eligible first-stage configs, no reranker (CPU reranking measured 0.9–2.4 s per pair).
   (TMAX, operator 2026-10-27, approved 「好，加 TMAX」 after 「之後不會使用筆電這種破配置上線」 and 「目前要找到最優的dense rerank本地模型而已」) no hardware limit: every CUDA config, quality only, GB and seconds reported; the main GPU-1 result. Its base is the T48 base. The S3 pair list (`gpu_job/pairs.json`) stays as T48 / T24 set it; the pairs of lanes outside it (`qwen3-8b-bf16`, 1792 pairs) go to `gpu_job/pairs_extra.json` and are scored by a resumed S3 on the same host. `qwen3-rr-8b` enters TMAX only if it scores the full list (`ceiling_full`); rule fixed before its S3 ceiling scores are read: the full-list run (about 2.4 h, about US$8) is made only if `base+qwen3-rr-8b:rr-20` has a higher pooled EvidenceHit@6 than `base+qwen3-rr-4b:rr-20` on v2 dev + en dev, and it finishes before 21:30.
   Base per tier: T48 and T24 read the CUDA store (`gte-rr` fp32, 2048); TIGPU and TCPU read the OpenVINO store (`index/rerank/gte-rr`, f16, 512); both bases are reported. Timings on the L40S ignore contention with an LLM on the same card (stated in the report).
3. Dense candidates (licence allows commercial use; Gemma-derived weights count as eligible with the Gemma terms flagged, as Dense-2 did; revision pinned; `max_seq_length` and prompts from the card, truncation counted; prefix representation, as Dense-2 item 2): stored lanes granite, qwen3 (0.6B), bge-m3, harrier, emb-gemma, arctic-l2, e5-large-i, `qwen3-4b` (GGUF Q4_K_M, CPU only: reported, eligible in no tier), `m3-sparse` / `m3-colbert` (fp32); new on GPU: `qwen3-4b-bf16` (`Qwen/Qwen3-Embedding-4B`) and `qwen3-8b-bf16` (`Qwen/Qwen3-Embedding-8B`). Stored lanes keep their stored chunk and question vectors; the new question files are embedded with each stored lane's recorded backend and dtype (on the GPU host in fp32 where the stored dtype is fp32). If the m3 anchor (item 6) fails, the m3 lanes are marked unusable on the new question files and reported; the run continues. CUDA re-embedding of a stored lane is for the item-6 anchors and timing only.
4. Rerank candidates, in scoring order (item 10 budget rule): `gte-rr` (fp32; the base of T48 / T24), `Qwen/Qwen3-Reranker-0.6B`, `mixedbread-ai/mxbai-rerank-base-v2`, `bge-rr-m3` (`BAAI/bge-reranker-v2-m3`, fp32), `Qwen/Qwen3-Reranker-4B`, `mixedbread-ai/mxbai-rerank-large-v2`, `BAAI/bge-reranker-v2-gemma` (Gemma terms); quality ceiling only, last: `Qwen/Qwen3-Reranker-8B` (16.4 GB in bf16, eligible in no tier), on v2 dev + en dev only, base first stage, N = 20. `jina-rr` is not run (non-commercial). Loaders: cross-encoders through `AutoModelForSequenceClassification`, fp32; causal rerankers (Qwen3, mxbai v2, bge-gemma) through `AutoModelForCausalLM`, bf16 weights, final logits in fp32, with a per-model table in `embed.py` (prompt template, positive token id, negative token id or none) written from each model card before any run; mxbai v2 is implemented from its card in `embed.py` (no `mxbai-rerank` package). Remote code (gte-rr) follows Rerank item 1 (reviewed, hashed, offline). One `max_length` for every model on the GPU: 2048 tokens (question + chunk; only the chunk is cut; truncation counted). Stored score: the raw logit for cross-encoders; for causal rerankers logit(positive) − logit(negative), or logit(positive) where the card defines no negative token. Instruction strings are the card defaults, fixed in the table before any run and never changed after a score is seen. Smoke check per model before its scoring starts: on the 8 fixed (question, relevant, irrelevant) triples of Rerank amendment B, relevant must score above irrelevant in all 8; otherwise the model is "pipeline suspect", skipped and reported.
5. Pool and configs. First-stage configs = Dense-2 item 4 (b)–(d) over the item-3 lanes (RRF k 60, depth 50, equal weights, B2-adopted BM25, access control and product filter). `Fused.search` only scores chunks that some lane returned in its own top 50, so for each selection-set question the GPU pair list is the union, over every lane of every config within some tier's limits (from the S2 measurements; lanes in no eligible config, e.g. GGUF `qwen3-4b`, are dropped), of the lanes' own top 50 (fewer when a lane returns fewer), plus the base first stage's top 50 for the non-answerable questions of dev, holdout_v2 and holdout_v3 (stored granite vectors, no GPU embedding). The pair count and the estimated S3 hours are printed before S3; if the estimate exceeds the budget, models are dropped from the end of the item-4 order. Each reranker scores each pair of that list once. The TIGPU pair list is the top 20 of each TIGPU-eligible first-stage config, scored locally with `gte-rr` OpenVINO f16 into the existing `index/rerank/gte-rr` store (same settings), with the combined-peak measurements for unmeasured TIGPU combinations, after the S2 vectors return and in parallel with S3 (not 22:00–23:00, when the operator uses this machine's GPU). Configs = first stage × {no rerank, `rr-N`, `rrf-N`}, N ∈ {10, 20, 50} (N ≤ 20 on TIGPU), computed locally from stored scores. Before selection runs, a coverage check on the real data confirms, per model, that every pair any config of that model needs is in its store; a model that is `not run` or partly scored is excluded wholly; a missing pair of a model that is not excluded stops `--gpu1`.
6. Backend and anchors. A CUDA path in `embed.py` writes `index/gpu/<model>/` with its own settings hash; it never writes `index/rerank/` and never touches `retrieve.DEFAULT`. holdout_v4 pairs are written to `index/gpu-sealed/<model>/`, which `--gpu1` refuses to read until `eval/results/GPU1_freeze.json` (the four tier selections and the base, with the commit hash) exists and is committed (code guard and test). Anchors, in S1 before any new model is scored: granite on CUDA in fp32 reproduces the stored vectors (minimum cosine 0.999 over 20 chunks and 20 questions); bge-m3 on CUDA in fp32 reproduces the stored first-token dense vectors (minimum cosine 0.99, Dense-2 `dense_check_min_cos`) and the stored `m3-sparse` / `m3-colbert` scores of 20 dev questions (top-10 chunk set equal in at least 18 of 20 questions; on failure the m3 lanes are marked unusable on new questions, not a stop); gte-rr on CUDA in fp32 at `max_length` 512, with the Rerank amendment B buffer rebuild, reproduces the stored iGPU logits on the stored top-20 candidates of 10 dev questions (200 pairs): pass = max |Δ| ≤ 0.05 and Spearman ≥ 0.99; near miss (max |Δ| ≤ 0.10 and Spearman ≥ 0.98) = continue, labelled; worse = stop.
7. Measurements, once per model (not per config), in S2: on the L40S, fixed batch (16 for rerankers, 32 for embedders), `max_length` 2048, attention `sdpa`, one warm-up batch; memory = `torch.cuda.max_memory_reserved`; time = median added seconds per question over the 50-question sample of Rerank item 0, at each N for rerankers. A config's memory = the sum over its distinct models plus 0.5 GB (one CUDA context); its time = the sum over its distinct models (BM25 counts 0; bge-m3 dense, sparse and colbert are one model). The T48 and T24 selections are then measured as one process each to confirm the sum.
8. Selection per tier, fixed before any run. Pool = configs within the tier's limits. Order = pooled EvidenceHit@6 on the selection set; equal: higher EvidenceMRR, then fewer distinct models, then fewer parameters, then less time, then name. Selection (`verdict`) = the first config in that order that passes both guards; each guard is a paired comparison against the tier's base `bm25+granite+gte-rr:rr-10`: Contamination@6 (paired bootstrap 95 % interval of the per-question difference wholly above 0 = fail) and English (en dev EvidenceHit@6, paired interval wholly below 0 = fail). Guards and intervals are computed for the first 20 configs in the order and the base; if all 20 fail, the tier reports "no eligible config". `recommendation` (claude_2) is reported separately and may name a simpler config inside the tie group (paired interval of the EvidenceHit@6 difference against the selection includes 0). Exact paired counts (better / worse / same) are reported next to every interval. Optimism: on a configs × questions 0/1 matrix, the argmax of pooled EvidenceHit@6 (guards not applied) is repeated on 200 bootstrap resamples (integer weights, seed 0), and the mean drop of the chosen config from its in-bag to its out-of-bag score is reported.
   Freeze: the four tier selections and the base are written to `eval/results/GPU1_freeze.json` and committed; only then is holdout_v4 embedded (S4 on the host: every lane of the frozen T48 / T24 configs; locally: the TIGPU / TCPU lanes) and scored, for those configs only (their own top N; a short S4 or the tail of S3, TIGPU / TCPU locally), aggregates only, Chinese and English apart, by document (CANopen apart from the rest), categories with n < 8 not reported. A finding = the paired interval of (selection − base) EvidenceHit@6 wholly below 0. A finding is reported to the operator with the interval; it does not change the selection.
9. Ceiling and abstention, from stored scores only (no extra GPU time): per set, `union_recall@50` (the ceiling for N = 50) and the oracle (best config per question) EvidenceHit@6; per reranker, on the base first stage at N = 20 (pairs inside the N = 50 list scored for the non-answerable questions), the AUC of the top-1 score for answerable against unsupported and against ambiguous questions on dev, holdout_v2 and holdout_v3 (input for the later LLM Gate). If no tier meets the target line, the report gives the gap and the dev categories that carry it.
10. Order, GPU host procedure and cost. Benchmark-5's en dev merge comes before S2 (its questions are embedded in S2); holdout_v4 is needed only after the freeze; if Benchmark-5 is not ready, S2 / S3 run on the existing sets, and en dev is embedded and scored in the post-freeze session together with v4, the English guard then reported, not applied. Environment: a pinned `uv` binary, Python 3.12, `requirements-gpu.txt` with torch built for the host driver (580, CUDA 12.x) and `transformers` 5.20.2 (the version the Rerank amendment B fix targets); docker only if `uv` fails. The whole pipeline runs locally on CPU on 5 questions before any session. Sessions (the instance is stopped between sessions, `isaac --stop` or claude_2 by `ec2 stop-instances`):
   (S1) transfer test (SSH over SSM port forwarding or another channel), bootstrap, item-6 anchors, 5-question run, a look at how the auto-stop is configured on the host (cron, systemd timers; amended 2026-10-26: waiting 60 idle minutes to test it would cost an hour), model downloads for S1 only; stop. The S1 code is `gpu.py` (CUDA anchors and judgements, importing `embed.py` helpers; the CUDA path lives there instead of in `embed.py`, amended 2026-10-26), `gpu_s1.sh`, `gpu_pack.sh`, `requirements-gpu.txt`; steps for the operator in `docs/GPU-RUNBOOK.md`. The `uv` binary is the installer's current release, its version printed in the S1 log (amended 2026-10-26: a pinned release number could not be verified offline).
   (S2) embed all selection-set questions and chunks with the new GPU lanes, item-7 measurements, bring the vectors back. Locally: vectors frozen, GPU pair list computed (question hash, chunk id; count written), S3 time estimated from the S2 throughput.
   (S3) reranker scoring in item-4 order, pairs sorted globally by length, appended with checkpoints, in the background with an SSM session kept open; a model starts only if its S2-based estimate fits the remaining budget; S3 ends after 6 hours (about US$20) or by 21:30 (the 22:00 auto-stop), whichever is first, so S3 starts by 15:30; a model not finished is `not run`.
   (S4, short) post-freeze v4 (and en dev in the fallback) for the frozen configs only.
   Data on the host: repository, chunks, question files and the pair list; deleted at the end of each session (operator); models may stay. Scripts on the host key questions by hash and print counts only. Claude does not train any model (operator).
11. Results `eval/results/GPU1.json` (holdout aggregates only, byte-identical; `python3 retrieve.py --gpu1`): per tier the pool size, the first 20 configs in the item-8 order with pooled and per-set metrics, eligibility with reason, GB and seconds, licence, truncation counts, per-category EvidenceHit@6, intervals and paired counts against the base and the selection, the target-line label, the optimism estimate, `verdict` and `recommendation`; item 9; the v4 blind check (from a second run after the freeze). New sealing code for the n < 8, document and language split rules.
12. Tests: the real-data coverage check refuses a missing pair and excludes a partly scored model wholly; a config computed from the pair store equals the same config computed directly (Cached); tier limits, the sum composition (one context per config) and the selection cascade (guards skip, 20-config cap, no eligible config, tiebreaks) on toy numbers; the anchors refuse a perturbed vector / logit and accept the near-miss band as labelled; the smoke check marks a model whose relevant scores fall below irrelevant; the per-model causal score uses the table's tokens; the CUDA store never writes `index/rerank/`; `--gpu1` refuses `index/gpu-sealed/` without the committed freeze file; the new EvidenceHit@k function leaves `benchmark.KS` and earlier result files unchanged; GPU1.json sealing (n < 8, document and language split); the optimism loop on a toy matrix; `retrieve.DEFAULT`, `DEFAULT_RERANK` and `Gate_fit.json` unchanged.

Operator list for the combined acceptance: the lift of the LLM-reranker exclusion for GPU-1 rests on the 2026-10-26 confirmation of the summary, not on a separate statement; Gemma terms for emb-gemma and bge-reranker-v2-gemma; T24 without quantized 4B / 8B models; the tier limits, the 0.98 / 0.01 target line and the 6-hour (about US$20) S3 budget are claude_2's numbers; sealed holdout_v4 is copied to the AWS host (hash-keyed scripts); every label is agent-checked only.

Result (code for S2 / S3 and the local steps, 2026-10-27; no GPU session run yet): `gpu.py` gains `--s2-inputs`, `--s2`, `--pairs`, `--s3`, `--tigpu`, `--freeze` and the selection code behind `retrieve.py --gpu1` (`eval/results/GPU1.json`); host scripts `gpu_boot.sh` (bootstrap split out of `gpu_s1.sh`), `gpu_s2.sh`, `gpu_s3.sh`; `gpu_pack.sh s1|s2|s3`; runbook S2 / S3 sections; tests `test_gpu1.py`. Causal reranker table `embed.CAUSAL` and the new lanes `embed.GPU_DENSE`, pinned to commits and written from the cards and the reference code (Qwen3-Reranker transformers snippet, `mxbai-rerank` 8e709dca `MxbaiRerankV2`, FlagEmbedding fd1a2bdf decoder-only reranker) before any score; local parity on the 8 smoke triples: token ids identical to each reference builder for all five checked models, scores of qwen3-rr-0.6b and mxbai-rr-base within 0.17 (0.10) of the reference forward on a ±12 logit range (fp32 head vs bf16 logits), smoke 8 / 8. The 79 en dev questions were embedded into every stored lane locally, with the lane's recorded revision, backend and dtype (embed.py now pins the stored revision and refuses a lane whose re-embedded stored questions move: min cosine 0.99991 bf16 lanes, 1.0 fp32; m3 colbert max |Δ| 0); item 3 allows this ("recorded backend"), the GPU host is not used for it. Code review `reviews/2026-10-27-GPU1-S2S3-code-review.md` (round 1: 2 🔴, fixed); round 2: 可以合併). Item 10 CPU dry run from the unpacked S2 job: S2 granite and gte-rr ran (gte-rr smoke 8 / 8, 1.37 s per pair on CPU); qwen3-rr-0.6b did not finish in 3500 s (bf16 on CPU), its path is covered by the parity check above; `--pairs --limit 5` built the list (2399 pairs, 7 lanes); `--s3 --limit 12` scored gte-rr and a second run added nothing (resume). Two fixes from it: a model without a CUDA GB figure has no tier cost (was a crash), and `rr_encode` reads `RR_MAXLEN` at call time.
- Spec-vs-code differences for the operator (review round 1): (a) item 7 `max_length` 2048 for every model: e5-large-i has 512 positions, so it runs at 512 (truncation reported); (b) Contamination@6 guard and target use the answerable selection-set questions (item 1 pool), while item 0 cites `benchmark.aggregate`, which also counts non-answerable questions with forbidden products (the 0.036 base); (c) TIGPU combined-peak measurements for combinations other than bm25+granite are not implemented, so TIGPU reranked configs other than the base first stage are excluded as "combined peak not measured"; (d) budget rule: item 10 ("a model starts only if its estimate fits") is implemented; item 5 says models are dropped from the end of the item-4 order; (e) holdout_v4 is admitted only when the freeze file is committed (was: exists).
- Result (GPU session 2026-10-27, host 09:20–16:18, about US$23): S1 ANCHORS OK; S2 OK (8 rerankers smoke 8 / 8); S3 run 1 (10:20–13:55) scored the 105,058-pair list with all 8 models, smoke 8 / 8 each (`gpu_job/out/s3_run1.*`); TMAX extra run (14:00–16:04): the 1,792 qwen3-8b-bf16 pairs with all 8 models, and qwen3-rr-8b on the full list (106,850) after the pre-registered rule held (v2 dev + en dev, base rr-20: qwen3-rr-8b 0.9464 vs qwen3-rr-4b 0.9405, 2 better / 0 worse). Local `--tigpu` 30,103 pairs. `retrieve.py --gpu1`: 3,343 configs, byte-identical on rerun; freeze `eval/results/GPU1_freeze.json` (code commit ac02826, results hash 6527061f… = `gpu._hash` of the parsed JSON, not `sha256sum` of the file (a7aa38e7…); review 2026-10-27 🟢). Selection set 705 answerable (dev 257, en dev 79, holdout_v2 258, holdout_v3 111; seen data, not a blind test). Base `bm25+granite+gte-rr:rr-10` EH6 0.9007, C6 0.0452. Verdicts (pooled EH6 / EMRR / C6; GB, s per question on the L40S):
  - TMAX `bm25+bge-m3+emb-gemma+qwen3-rr-8b:rr-50` 0.9858 / 0.9365 / 0.0494; 30.7 GB, 3.67 s; vs base +0.085 [0.064, 0.106], 62 better / 2 worse; en dev 1.000. Recommendation `bm25+emb-gemma+qwen3-rr-8b:rr-50` 0.9816 (28.1 GB, 3.66 s).
  - T48 `bm25+bge-m3+m3-colbert+mxbai-rr-large:rr-50` 0.9759 / 0.9022 / 0.0411; 12.2 GB, 0.85 s; vs base +0.075 [0.055, 0.097], 55 / 2. Recommendation `bm25+emb-gemma+mxbai-rr-large:rr-50` 0.9702.
  - T24 (no reranker fits 6 GB with a lane) `bm25+bge-m3+m3-colbert` 0.9121; recommendation `bm25+bge-m3`. TIGPU `bm25+granite+gte-rr-ov:rr-20` 0.9106. TCPU `bm25+bge-m3` 0.9021.
  - Target line: every tier "not met" because Contamination@6 ≤ 0.01 is not met anywhere (base 0.045); TMAX meets EH6 ≥ 0.98, T48 meets the 0.97 minimum. Item-4 ceiling `base+qwen3-rr-8b:rr-20` 0.9464 on v2 dev + en dev. union_recall@50 = 1.0 on every set; oracle EH6 1.0 / 1.0 / 1.0 / 0.991. Optimism (mean in-bag − out-of-bag drop): TMAX 0.008, T48 0.011.
- S4 code (2026-10-27, after the freeze): `gpu.py --s4-pairs` (local: v4 texts and the CUDA pair keys of the frozen configs' own first-stage top N), `--s4` with `gpu_s4.sh` (host: `index/gpu-sealed/`, own `s4.json`, then the item-7 one-process check of the T48 / T24 verdicts), `--s4-local` (OpenVINO gte-rr v4 pairs for the TIGPU / TCPU configs, into `index/rerank/gte-rr` as `embed.py --rerank-score ... holdout_v4` does; the GPU1.json truncation count leaves v4 keys out so GPU1.json stays byte-identical), `--v4` (`eval/results/GPU1_v4.json`: label counts checked against the Benchmark-5 Result before any metric; aggregates only; both scorings of the CANopen questions with a dev-used section; Benchmark-5 item-3 shares on answerable questions). v4 questions were embedded locally into granite, bge-m3, m3 and emb-gemma (the en dev precedent; drift checks passed); no frozen config uses a GPU dense lane. Spec-vs-code differences for the operator: (i) item 11 puts v4 in `GPU1.json` via `retrieve.py --gpu1`; the code writes `GPU1_v4.json` via `gpu.py --v4` (GPU1.json's hash is in the freeze); (ii) item 8 embeds the frozen lanes on the host; the code embeds them locally; (iii) item 7 measures the T48 / T24 verdicts only, not the recommendations.
- S4 result (2026-10-27, host 17:05–17:40, about US$2; data deleted, `ssh.socket` disabled, stopped): gte-rr 2,040, mxbai-rr-large 13,381, qwen3-rr-8b 12,182 sealed pairs, smoke 8 / 8; `--s4-local` 4,080 OpenVINO pairs (GPU1.json hash unchanged after it, 6527061f…). Item 7 one process: T48 verdict 8.24 GB with context, 0.846 s per question (sum estimate 12.24 GB, 0.849 s; limit 16 GB, 1.0 s); T24 verdict 3.15 GB, 0.013 s (limit 6 GB, 0.4 s): both inside, the review 🟡 closed; the one-process figure only shows the T48 verdict fits 16 GB (it is below the S2 single-model 9.09 GB of mxbai-rr-large, cause unknown), so tier costs stay the S2 sums (S4 review 🟢). Blind check `gpu.py --v4` run once, `eval/results/GPU1_v4.json`; labels matched the Benchmark-5 counts (204; zh 134, en 70; canopen 107, cross 23, mit 23, pji106 21, pji57 14, pji78 16). EH6 on v4 (base `bm25+granite+gte-rr:rr-10` 0.868): TMAX verdict 0.975 (vs base +0.108 [0.069, 0.152], 22 better / 0 worse; en 0.957, zh 0.985; CANopen 1.000, other documents 0.949), TMAX recommendation 0.975 (23 / 1); T48 verdict 0.966 (+0.098 [0.059, 0.142], 21 / 1), recommendation 0.966; T24 verdict 0.878 (+0.010 [−0.025, 0.044]); TIGPU verdict 0.887; TCPU verdict 0.887. No finding in any tier (no interval wholly below 0). Target line not met anywhere: EH6 just under 0.98 for TMAX (0.975, above the 0.97 minimum), and Contamination@6 0.08–0.11 on v4 (target 0.01). Fresh-only scoring of the 23 CANopen questions with a dev-used section gives the same CANopen EH6 for the TMAX verdict (1.000). Item-3 share: 0.574 of v4 questions use a section that v2 dev or en dev uses; 0.995 a section of the answerable selection set.
- Not yet written (after S4): a real-data coverage test (the coverage check itself stops `--gpu1` on a missing pair).

Operator decision at acceptance (2026-10-27, 「照現狀結案，差距交給新階段」, after the grilling on the next stage): (1) GPU-1 PASSED as measured; the TMAX and T48 freezes stand. (2) The spec-vs-code differences are accepted as the code does them and the spec reads accordingly: (i) the v4 blind check lives in `eval/results/GPU1_v4.json` by `gpu.py --v4` (item 11 said `GPU1.json` by `--gpu1`); (ii) the v4 question embedding was done locally with `embed.py` (item 8 said on the host); (iii) the item-7 one-process check covers the T48 / T24 verdicts only, not the recommendations. (3) S3 budget ratified at the measured about US$23 (item 10 said about US$20; TMAX extra run). (4) The target line (Contamination@6 ≤ 0.01) is met by no tier; the gap is not analysed further here: it is the goal of the next stage (Filter-2, product identification + Gate refit on the TMAX and T48 paths), which also decides the gap tier. (5) Tier costs stay the S2 sums (T48 12.24 GB), as the S4 review 🟢 reads. (6) The CANopen numbers on v4 are reported both ways; neither is "official" until a stage needs one.

Out of scope: adopting a new path into `retrieve.DEFAULT` (the production host is undecided and a new path needs a Gate refit), Gate refit, LLM answer checking and generation (next stage), fine-tuning or training, chunking changes, query rewriting, quantized variants of the 4B / 8B models, sending data to any external API (model downloads only fetch files).

## Filter-2（產品辨識＋Gate 重定）— product identification by short reference, product filter on the GPU-1 paths, Gate refit, one blind check (PASSED 2026-10-28 as measured, holdout targets (a) and (c) not met; rag-reviewer 有條件通過 `reviews/2026-10-28-Filter2-final.md`; operator 「照 A 結案」; spec 2026-10-27, approved by the operator 「幫我開子代理提高效率處理好這些事情 然後我們再開機跑腳本」 after the rev-2 summary; fault-finder `reviews/2026-10-27-Filter2-spec.md`, triage `reviews/2026-10-27-Filter2-spec-triage.md`)

Operator 2026-10-27 (grilling 「產品過濾＋Gate」 and 「達到高品質RAG 幫我收斂規格書」): GPU-1 is closed with every tier "not met" on Contamination@6 (0.049 TMAX, 0.041 T48 pooled over the 705-question selection set; the v2 dev + en dev reference values are computed by `--filter2` in the reference row and printed first). On v2 dev + en dev every contaminated top-6 of the TMAX and T48 verdicts is an unrouted question: the product is named by its bare number (「57 那顆」, 「78 的驅動板」, "the 106 drive") or not at all, so the product filter never fires and the top 6 mix product documents. This stage makes the system recognise those references, refits the Gate on the two GPU-1 paths, and checks the result once on a fresh sealed holdout written for product identification. Decisions: targets 「混入率 ≤ 1 %，證據率不掉」 plus the 2026-10-26 answered rate ≥ 95 %; both TMAX and T48; GPU host when needed; a new sealed holdout 「偏重產品辨識」 written by an independent agent, about 200 questions, half product identification; no product named and mixed candidates → CLARIFY 「反問型號」; comparison questions keep the products the question names; number + reference word only 「數字＋指稱詞才算」; products without documents (OMSX, DEV, M0X, BVP) 「先就目前的技術文件做實驗」; Gate thresholds refit on dev per path; named configs, `retrieve.DEFAULT` unchanged; registry maintained by hand with an automatic check; a question that should CLARIFY scores as answered when the system clarifies; Contamination@6 counted on Gate-passed questions; the holdout is scored only if dev meets the targets; no deadline 「做到好為止」; LLM answer evaluation is the next stage; PJI product-identification questions may re-ask facts dev already uses, at most 4 per section 「可以，每個 section 最多 4 題」; the writer brief gives no reference-word list 「不給，只說用型號數字稱呼產品」. Spec details are claude_2's (delegated).

0. Targets, per path, fixed before any run (operator numbers 1 % / 95 %; the rest claude_2's):
   (a) Contamination@6 ≤ 0.01, point estimate, over the questions that the Gate passes, carry `forbidden_products` or `forbidden_doc_ids`, and are not `escalation` / `known_errata` (any other label; a passed `unsupported` question with a forbidden set counts). It is the mean over those questions of the share of the top 6 in a forbidden document (`benchmark.score_question`), so 0.01 is about 6 contaminated positions at n ≈ 105. Reported beside it: n, contaminated positions and questions, the bootstrap 95 % interval over questions (10 000 resamples, seed 0) with its upper bound (a zero-event run at this n cannot prove 1 %), the GPU-1 definition (all answerable questions, Gate ignored) as a second primary figure, and both per language.
   (b) EvidenceHit@6 not worse: on all answerable questions, Gate ignored, new vs reference (the same path with `short_ref` off, the GPU-1 frozen behaviour) in the same run on the same questions, paired with `gpu.paired` (10 000 resamples, as GPU-1). Met when worse ≤ better; exact paired counts and the interval are reported. For questions that name two products the same line is applied to the per-named-product share (every named product has evidence in the top 6), because any-of EvidenceHit cannot see a partial route. GPU-1's v4 numbers are not compared (different questions).
   (c) Answered rate ≥ 0.95 = (PASS-labelled questions the Gate passes + CLARIFY-labelled questions the Gate clarifies) / (PASS-labelled + CLARIFY-labelled); the PASS-only and CLARIFY shares reported beside it. On dev it is judged on v2 dev alone by the Gate item 3 5 × 20 cross-validated mean (fitted value beside it); en dev (79 questions, all PASS) is reported apart, never pooled into the judged figure.
   Reported, not targets: ABSTAIN rate on `expected_gate: ABSTAIN`, EvidenceMRR, per-category and per-language EvidenceHit@6, route counts (fired / abandoned / harmful / off-label / partial per word, item 2 (d)), detector recall and precision on the holdout (item 5).
1. Paths. `retrieve.PATHS = {"GPU1-TMAX": <TMAX verdict name from eval/results/GPU1_freeze.json>, "GPU1-T48": <T48 verdict name>}` (names as frozen, with `(B2-adopted)`), kept outside `CONFIGS` so `run_ablation` and B1.json do not change. `F2_SWITCHES = CONFIGS["B2-adopted"] + ("short_ref",)`; `short_ref` joins `ROUTE_SWITCHES`. The GPU-1 entry points in `gpu.py` take the switch tuple as a parameter (default `retrieve.DEFAULT`). `retrieve.DEFAULT`, `DEFAULT_DENSE`, `DEFAULT_RERANK` unchanged; GPU1.json, GPU1_v4.json, B1.json, Gate_fit.json and Gate.json stay byte-identical (tests). Whether a path becomes the default is a separate operator decision after acceptance.
2. Short-reference detection (switch `short_ref`):
   (a) A new hand-maintained `short_refs.json`: `{"zh": ["那顆", "這顆", "那台", "的", "關節", "模組", "驅動", "馬達"], "en": ["drive", "joint", "module", "motor", "actuator", "unit"], "_comment": how to add a product or a word}` (claude_2's lists). `product_registry.json` is not edited (its hash is in B1.json's inputs). Numbers are derived from the product ids (`pji57` → 57), as `Analyzer._numbers` does, not from aliases.
   (b) Rule, on the normalised query. An occurrence of a registry number is a digit string not adjacent to another digit; it is standalone when no ASCII letter, digit, `.` or `-` stands directly before it, and no `,` that itself has a digit directly before it (claude_2 2026-10-28, decision delegated by the operator 「你決定逗號規則」: NFKC turns 「，」 into `,`, so 「…電磁煞車，57 那顆」 (ho2-035) fires; `15,106 的` and 「57，78 馬達」 still do not; dev effect: new routes 25 → 26, abandoned 1 → 0, rerouted / harmful / off-label / partial 0). A standalone number fires when it is followed by at most one space and a zh word, or by one space and an en word at a word boundary (a plural `s` allowed), or, right-to-left closure, by a separator (和 跟 與 及 、 `,` `/` and or vs vs.) and another firing number ("the 78 and 57 joint modules" fires both). 「的」 does not fire when directly followed by 時候 / 話 / 範圍. Short-reference routing applies only when every occurrence of a registry number in the query is standalone and fires; otherwise it is dropped for that query (alias routes unchanged; counted as "abandoned"), so a half-recognised comparison never filters out a needed product. Aliases and short references are a union (`PJI78 跟 57 那顆` names both). Non-firing by construction: `57 mm`, `0x57`, `ISO-78`, `0.57 那顆`, `15,106 的`, a bare `57`. Reverse order ("model 57") and further words are out of scope.
   (c) Retrieval: the routed products feed the existing product filter unchanged (per lane before the top-k cut; chunks without `product_id` always kept; no product → no filter). No `#product:` term is added to any lane's query (unlike `bare_model`), so the BM25 top-1 that Gate C reads changes only through the filter. `names_product` depends on the switches: with `short_ref` on it is `bool(route["products"])`; with it off it keeps the `bare_model` detector (`GATE_SWITCHES`), so the default path's Gate is unchanged.
   (d) Dev measurement (v2 dev + en dev, first stages of both paths, before any reranked score is read), counted against `B2-adopted` (new routes only): (1) no routed question becomes unrouted or re-routed; (2) harmful routes = 0, where harmful = the route leaves out a product document that holds a `relevant` entry; (3) off-label routes (a product outside a non-empty `entities.products`) = 0; (4) partial routes = 0. Questions with empty `entities.products` and no forbidden set (en-030, en-069) are listed by id as label gaps, not counted as wrong, and are no reason to remove a word. A word is removed only for (2)–(4), recorded; none is added after a score is seen. Ten of the fourteen words never fire on dev and are untested there; firing per word and per language reported. The lists were chosen after the dev failures were seen (B2 item 10 (3)), so dev recall is not evidence; the holdout is the first fresh test that B2 acceptance decision 2 waited for, and the operator's 2026-10-27 「數字＋指稱詞才算」 replaces its "not authorised now".
3. Gate refit, per path. Candidate C unchanged (`t_lex` from the BM25 lane's top-1; CLARIFY = not `names_product` and ≥ 2 products in the top 6); fitted on v2 dev only (Gate item 3 grid and 5 × 20 CV; `escalation` / `known_errata` excluded and counted; always-PASS row kept). Floors shown 0.97 / 0.95 / 0.90; 0.97 is used for the fit and the dev stop rule, fixed before any run (Gate at floor 0.90 gave PASS 0.9385 fitted, 0.934 cross-validated on dev and 0.911 on holdout_v2; the old path's ceiling is 241 / 244 because 3 PASS questions are CLARIFYed at every floor). Recorded before any run: the holdout answered rate is expected about 0.02–0.03 below the dev cross-validated figure, so (c) may be missed on the holdout while dev is met; ABSTAIN recall falls at 0.97 and is reported, not a target. Fit files `eval/results/Gate_fit_TMAX.json`, `eval/results/Gate_fit_T48.json` written by a new `gate_fit_path` (v2 dev rows only; no holdout_v2 row; no `adopt` block); Gate item 6 is not applied: the paths are not live, `retrieve()` returns `UNAVAILABLE / OTHER_PATH` for them, and adopting a Gate on a live path is a later decision. The reference rows use the new path's thresholds with the old `names_product`. The two fits are expected to be near-identical (both read the same BM25 lane); both are reported. en dev cannot test the ABSTAIN threshold (its BM25 top-1 scores sit above it); it enters (a), (b) and the reported part of (c) only. PASS-labelled dev questions the Gate CLARIFYs (e.g. en-010, which names no product) are listed by id and counted as a loss under (c); dev labels are not changed. Candidates A / B / D are not refitted.
4. Dev stop rule (operator 「dev 沒達標就停」). After item 2 (d) and S5a (item 7) the three targets are computed per path on v2 dev + en dev as item 0 says. A path that meets all three is "dev met" and goes to the holdout; a path that does not is reported with the misses by category and never gets holdout pairs scored. If neither path meets dev, the stage stops and reports; the holdout stays sealed for the next attempt.
5. Benchmark-6 (`eval/holdout_v5.jsonl`, ids `ho6-NNN`, about 200): written by agents that see only the documents (BV2 rules 5–9, Benchmark-4 item 3 process: Sonnet writers per section, blind verifier, adjudicator, audit of every CLARIFY and unsupported label); the main thread sees ids and counts only; the operator sheet goes to `/home/ben/dexmart-rag-sealed/`. Same-fact pass: CANopen, MIT and cross questions against v2 dev and en dev (as Benchmark-5); PJI product-identification questions only inside v5, at most 4 questions per section (operator 2026-10-27), because the three PJI documents have 41 sections of which dev uses about 34; v3 stays sealed and unread, v4 is not used. Composition (claude_2's numbers): product-identification half, about 100: `ref:short` about 55 (zh 35, en 20; names exactly one product by its bare number without an alias, whatever the next word; answer product-specific; `forbidden_products` = the other two), `ref:none` about 25 (zh 15, en 10; the answer depends on the product, no product named; `expected_gate: CLARIFY`; `relevant` lists every product's section; no forbidden set), `ref:compare` about 20 (zh 13, en 7; two products named by bare number or alias, both allowed, the third forbidden). General half, about 100: answerable spread as holdout_v4 (CANopen about 45, MIT 10, each PJI document 8 by alias (`ref:alias`), cross-product 6), zh : en about 2 : 1, plus `unsupported` 15 (`expected_gate: ABSTAIN`) for the ABSTAIN row; about 12 `ref:probe` questions carved out of the CANopen / MIT quotas: 57 / 78 / 106 appears as a value (node ID, parameter value, range), no product named, `expected_gate: PASS`, `entities.products: []`, the detector must not fire. No `escalation`, no `known_errata`. Writer brief: "a customer names a product in natural spoken language by its model number"; no word list, no rule text, no example with a reference word; a detector miss on `ref:short` / `ref:compare` is a loss under (a) and (c), not a label change. Labels are the 12 `benchmark.FIELDS`; language is the `lang:zh|en` note (`bv2._lang`); new note `ref:short|alias|compare|none|probe`; `ho6-` joins `benchmark.NEW_V5`; the bv6 plan (quotas by `ref` × language × `expected_gate`) is written into the stage code. The writer's count table is reported to the main thread and written as `V5_EXPECT` before any scoring; the scorer stops when the file's counts differ (the GPU-1 `V4_EXPECT` precedent). Shortfalls listed per cell; n < 8 not reported. The holdout reports detector recall on `ref:short` and `ref:compare`, and firing on `ref:probe` and on every question with empty `entities.products` and no alias, per word.
6. Freeze and seal. `eval/results/Filter2_freeze.json`, hashes by `gpu._hash` of the parsed JSON: part 1 (before S5a) = the two path names, the `short_refs.json` hash, the detector's source hash (sha256 of `inspect.getsource` of the detector and its regex constants) and the code commit; part 2 (after the Gate fits, before S5b) = the two fit hashes and each path's dev verdict. `benchmark.freeze_committed` gains a `keys` argument; `eval/holdout_v5.jsonl` and `index/gpu-sealed-v5/` are read only when the freeze file is committed with both parts present (code guard and test). v5 pairs go to `index/gpu-sealed-v5/`, not `index/gpu-sealed/` (whose GPU-1 guard is already satisfied). holdout_v5 is scored once per dev-met path; aggregates only, zh / en apart, by category and `ref`, n < 8 not reported; both scorings of CANopen questions with a dev-used section, as GPU-1.
7. GPU sessions, two (each: instance stopped after, data deleted, `ssh.socket` left disabled; pair count printed before boot; about US$2 each; the host receives the question texts, as the reranker needs them, its scripts key outputs by hash and print counts only, as GPU-1 S4). S5a (dev only): for every question of v2 dev and en dev, answerable or not (GPU-1 stored only granite-base pairs for the non-answerable ones), on each path, the first stage's own fused top 50 under both routings (`short_ref` on and off), minus pairs already in the CUDA store, scored by `qwen3-rr-8b` (TMAX) and `mxbai-rr-large` (T48) with the GPU-1 loaders into `index/gpu/`. Then locally: Gate fits, freeze part 2, dev stop rule. S5b (dev-met paths only): holdout_v5 embedded locally (bge-m3, emb-gemma, m3-colbert; Benchmark-5 precedent, drift checks), its pair list built only after the two-part freeze is committed, fused top 50 under both routings, pairs into `index/gpu-sealed-v5/`. A path that is not dev met never gets v5 pairs scored.
8. Results. `python3 retrieve.py --filter2` writes `eval/results/Filter2.json` (byte-identical on re-run): per path the reference row first, route counts, item 2 (d) counts, the dev targets with "dev met" / "not met", Gate confusion tables by `expected_gate`. `--filter2-v5` writes `eval/results/Filter2_v5.json` for the dev-met paths (holdout aggregates, the three target labels, the paired counts and intervals of (b), detector recall / precision) and refuses to run when the file exists. The operator report follows the two-part form (results; review verdict and path).
9. Tests: the detector on fixed vectors: positives `57 那顆`, `78 的驅動板`, "the 106 drive", "the 78 and 57 joint modules", "the 78 and 57 drives", `PJI78 跟 57 那顆`, 「我想外接電磁煞車，57 那顆的煞車線」, "57, 78 馬達" (2026-10-28); negatives `57 mm`, `0x57`, `ISO-78`, `0.57 那顆`, bare `57`, `0x57 的`, `Node ID 設成 57 的時候`, `1 到 106 的範圍`, `15,106 的`; abandoned "How does the 78 differ from the 57 joint?", "the 78 and 0x57 drive", "1,57 那顆", 「57，78 馬達」 (no route); union with aliases; the filter identical for alias-routed questions without a firing short reference, with and without the switch; `names_product` switch-dependent; `Gate_fit.json`, `Gate.json`, `--gate`, `GPU1.json`, `B1.json` byte-identical; `run_ablation` does not see `PATHS`; after S5a pairs are appended to `index/gpu/`, `--gpu1` re-runs byte-identical and `GPU1.json`'s `gpu._hash` equals the GPU-1 freeze; the sealed guard refuses v5 before the two-part freeze; `V5_EXPECT` stops before any metric; the three targets and the dev stop rule on a toy (a not-met path leaves the sealed store unread); `--filter2-v5` refuses an existing file; a registry product with documents and no alias fails the index build.
10. Registry maintenance: new check only, every registry product that has a current document must have at least one alias (the index build fails otherwise); the registry and its `_comment` are not edited; how to add a product or a word goes in `short_refs.json`'s `_comment`. Products in the price list without documents are not added in this stage.

Operator list for acceptance: the 1 % / 95 % numbers are the operator's; claude_2's: the worse ≤ better rule, the Gate floor 0.97 (cost: ABSTAIN recall falls), the `short_refs` lists and the three exclusions after 「的」, the holdout composition, the 12 probe and 15 unsupported questions, about US$2 × 2 sessions; holdout_v5 question texts are copied to the AWS host and deleted after each session (the 2026-10-26 「可以傳，用完刪除」); the holdout is spent only by dev-met paths; PASSED needs the operator.

Out of scope: LLM answer generation and factual-error checking (next stage), ESCALATE and the errata registry, products without documents, changing `retrieve.DEFAULT` or adopting a Gate on a live path, per-product thresholds, reverse-order references ("model 57"), training or fine-tuning, chunking or query rewriting, sending data to any external API.

Result (2026-10-28; record, claude_2):
- Detector, paths, S5a / S5b tooling, Gate refit, `--filter2`, `--filter2-v5`: code review rounds 1–4 「可以合併」 (`reviews/2026-10-27-Filter2-code-review.md`), S5b review `reviews/2026-10-28-Filter2-S5b-code-review.md`; commits 4051b4e, 7533caa. Slow byte-identity tests (B1, Gate, GPU1 hash = GPU-1 freeze, GPU1_v4) pass.
- Comma rule (2(b) amended 2026-10-28, operator delegated): dev routes 25 → 26, abandoned 0, harmful / off-label / partial / rerouted 0, label gaps en-030, en-069 (`eval/results/Filter2_routes.json`).
- Freeze part 1 committed (394b919).
- Benchmark-6: `eval/holdout_v5.jsonl` 168 questions (planned 187 of 200 asked), committed dd66e5f; agent log `reviews/2026-10-27-Benchmark6-agent-log.md`. Shortfalls: compare 9 (spec about 20, plan 17), none 8 (spec about 25, plan 17), unsupported 14 / 15. At most 19 `relevant` lists omit a second answering section because the 4-per-section cap counts every listed section (ids in the agent log; scoring pessimistic for those ids; paired comparisons unaffected). The main thread read sealed-directory metadata (states, batch metadata, ids, counts; no question text), listed in the agent log.
- S5a run 2026-10-28 09:07–09:41 (379 dev questions; mxbai-rr-large 825, qwen3-rr-8b 719 pairs; merge missing 0). Dev (`eval/results/Filter2.json`, 6e0e52b), short_ref row, both paths dev met: (a) Contamination@6 0.0 on 135 Gate-passed (reference row TMAX 0.0248, T48 0.0191); (b) EH6 paired TMAX worse 0 / better 0, T48 worse 0 / better 1 of 336; (c) answered CV 0.9608, fitted 0.9654. Freeze part 2 committed (db8e6f6).
- S5b run 2026-10-28 09:53–10:30 (168 holdout_v5 questions; mxbai-rr-large 8786, qwen3-rr-8b 8825 pairs; merge missing 0; host data deleted, instance stopped). Holdout scored once (`eval/results/Filter2_v5.json`, 0bcef07), short_ref row: TMAX (a) 0.0117 (n 71, upper 0.0305) not met, (b) met, (c) 0.857 not met, EH6 0.986; T48 (a) 0.0211 (upper 0.0493) not met, (b) met, (c) 0.857 not met, EH6 0.980. Reference row (short_ref off): TMAX 0.0476 / 0.714, T48 0.0409 / 0.740. Main cause of (c): detector recall on ref:short zh 0.625 (n 32), en 0.75 (n 20); PASS→CLARIFY 16. Unsupported questions: 0 of 14 ABSTAIN (11 PASS, 3 CLARIFY). Compare recall n 0 (all 9 compare questions use aliases). (c) is pooled only: the holdout result has no zh / en split for (c) and is not re-run (holdout scored once).
- Final review 有條件通過 (`reviews/2026-10-28-Filter2-final.md`): `test_bv2_status_flow` fixture lacked section_title required by the 09cab59 apply guard (fixture fixed, guard unchanged); (c) zh / en split not added (above); this Result updated.
- For the operator at acceptance: (1) 2(b) comma rule chosen by claude_2; (2) the code's "abandoned" definition is narrower than 2(b)'s literal text (counts only, routing unchanged); (3) (b) judged on "every named product has evidence in the top 6", proportion reported only; (4) (a) with n = 0 counts as not met; (5) V5_EXPECT cells drop the writer's `doc` dimension; (6) route counts in Filter2.json are top-level, per-path fused changes in Filter2_routes.json; (7) bv6 sample / sheet not produced (spec item 5 operator sheet); (8) holdout_v5 cell shortfalls above, accepted by claude_2 2026-10-28 (target (c) is judged on dev; holdout CLARIFY reported pooled only); (9) the 4-per-section cap counts the section a question is written from; sections that also answer it are listed with an `alt:` note and do not count (claude_2 2026-10-28, rag-reviewer `reviews/2026-10-28-Filter2-Benchmark6.md`); (10) no bv6 operator sheet (operator judges results only). Alt restore 2026-10-28: 12 holdout_v5 relevant lists got one cap-refused answering section back as `alt:`; 5 needed none; re-merge 168 questions, 0 errors, cells unchanged.

Operator decision at acceptance (2026-10-28, 「照 A 結案」, after the final report with options A close as measured / B close on T48 / C change the rules without a fresh holdout): (1) Filter-2 PASSED as measured; the holdout gaps ((a) TMAX 0.0117, T48 0.0211; (c) 0.857 on both) go to the next stage LLM-1 (local LLM for product identification and answerability). (2) The ten "For the operator at acceptance" points stand as the code does them. (3) In the same answers: the LLM-1 main path is T48 with a 3 s per-question limit (TMAX reported only), and the spent holdout_v5 becomes a dev set for LLM-1 (a new sealed holdout_v6 does the final check).

## LLM-1（本地 LLM：產品辨識＋能不能答）— local LLM for product identification and answerability on the T48 path (spec 2026-10-28, approved by the operator 「80 %」「不用管預算」 after rev 4; fault-finder rounds 1–3 `reviews/2026-10-28-LLM1-spec.md`)


Operator inputs 2026-10-28: scope 「1＋2 理解問題與判斷能不能答」; main path 「T48 主路徑，守 3 秒」 (TMAX reported only); dev 「把用過的 holdout_v5 轉成 dev」; Filter-2 「照 A 結案」. Standing: local models only, no vendor training, production never the laptop, judge results only.

### Why

Filter-2 holdout_v5 (`eval/results/Filter2_v5.json`, T48 short_ref row): EvidenceHit@6 0.980; (a) Contamination@6 0.0211 (n 71); (c) answered 0.857 (n 154). Two gaps, both question understanding: short-reference recall zh 0.625 (n 32), en 0.75 (n 20), 16 answerable questions lost to CLARIFY; unsupported 0 of 14 ABSTAIN. On v2 dev T48 already has (a) 0.0 (n 122): the gaps live in the v5 questions, so v5-dev carries the judgement (item 0).

### Items

0. Targets. A config is "dev met" when every line below holds; it is then scored once on holdout_v6. Sets: v2 dev (300), en dev (79, reported apart as in Filter-2), v5-dev (168, item 6).
   (a) Contamination@6 ≤ 0.01 over Gate-passed questions (Filter-2 definition), judged on v2 dev and on v5-dev, each. Also reported: (a) over the questions the Gate passed before LLM-ANS.
   (b) EvidenceHit@6 paired worse ≤ better against the Filter-2 T48 short_ref row (Filter-2 definition and bootstrap), judged on v2 dev and on v5-dev, each.
   (c) Answered rate ≥ 0.95, Filter-2 denominator (questions labelled PASS or CLARIFY). On v2 dev: 5×20 CV mean, with LLM-ID routing and LLM-ANS applied in every test fold; fitted value beside it. On v5-dev: the v2-dev-fitted thresholds applied directly (no refit, no CV), also ≥ 0.95. en dev reported.
   (d) ABSTAIN recall ≥ 0.80 on v2 dev and v5-dev pooled, fitted thresholds. Denominator: `expected_gate: ABSTAIN` (escalation and known_errata excluded, counted, outcomes reported). Only ABSTAIN is a hit; CLARIFY is a miss. Per language reported, not judged below n 8; bootstrap interval reported. Dev facts: v2 dev 18 (all zh; the Filter-2 Gate abstains on 6), v5-dev 14 (zh 10, en 4; 3 of them are Gate CLARIFY and cannot be turned by LLM-ANS). Ceiling 29 of 32; 0.80 needs 26, so LLM-ANS must turn about 20 of the 23 Gate-PASS ones.
   (e) Latency p95 ≤ 3.0 s per question, item 8.
   (f) LLM-ID safety on every dev set: harmful, off-label, partial and rerouted (Filter-2 2(d) definitions) all 0; LLM-ID names no product on `ref:probe`, `ref:none` and every question with empty `entities.products` and no alias (Filter-2 `no_product_no_alias` cell); label gaps listed by id as in Filter-2, not counted. On holdout_v6 reported with upper bounds.
   (g) Parse failures 0 on dev (constrained decoding); a failure falls back to "unsure" (LLM-ID) or "answers" (LLM-ANS) and counts.
1. Path: T48 `bm25(B2-adopted)+bge-m3+m3-colbert+mxbai-rr-large:rr-50` with Filter-2 short_ref, aliases, product filter. Only T48 × model configs compete. TMAX: one report row with the picked model, dev only (no latency target, no holdout). No change to `retrieve.DEFAULT`.
2. Step 1, product identification (LLM-ID).
   - Rules first (Filter-2 `short_ref` and alias routes).
   - Coverage check on every question: "standalone registry number" as Filter-2 2(b) (comma rule included). If every standalone number is covered by the rule route, the LLM is not called. If a rule route exists but misses a standalone number (e.g. alias pji78 plus a bare 57), or no rule route exists, the LLM is called.
   - LLM input: the question; the product list (ids and aliases from `product_registry.json`, numbers derived from the ids; reference words from `short_refs.json`); no document text. Output JSON `{"status": "named" | "none" | "unsure", "products": [ids], "not_products": [numbers]}` (`not_products`: standalone numbers in the question that are values, not products, e.g. a node ID).
   - Ids outside the registry are dropped and counted. A status that contradicts the list counts as "unsure". Covered means every standalone number is in `products` (by id) or in `not_products`; otherwise the result counts as "unsure". Reported: how often an alias route plus a value number led to an abandoned route.
   - The LLM only adds: final products = rule products ∪ LLM products. Amendment (operator 2026-10-28, option A: 「A 幫我朝著成熟企業級的RAG前進」): from prompt revision 2 the LLM may also take a rule product off when the question names it only to rule it out ("not the X", 「別跟 X 混淆」): output field `excluded`, final products = (rule ∪ LLM products) − excluded. The LLM is also called when the rule route names two or more products and covers every number, so it can say what is excluded; for such a question "none", "unsure" and a parse failure keep the rule route (the parse failure still counts for (g)). A product both named and excluded is a contradiction ("unsure"); exclusion that would leave no product counts as "unsure". Reported (item 13): exclusions per set, questions whose gold product was excluded, and the number of multi-product rule routes sent to the LLM. A standalone number whose product is excluded counts as covered. Safety (f): a product taken off by `excluded` is not a reroute; an excluded gold product still counts as partial or harmful (claude_2 2026-10-28; operator 2026-10-28 「同意」 after the dev-stage review). "unsure" or "none" with a partial rule route: the route is abandoned (no filter), as Filter-2 does for a half-recognised comparison.
   - "named": the final products go into `route["products"]`, so Gate C `names_product` sees them; the filter is Filter-2's. Routing is fixed before the Gate fit.
3. Gate: refit per config by Filter-2 item 3 on v2 dev (Candidate C, floor 0.97, 5×20 CV) after LLM-ID routing and with LLM-ANS in the pipeline; refit again for every prompt revision, each fit hash recorded. v5-dev is never used for the fit. Reported: `t_lex` distribution and Gate outcome of LLM-routed v5-dev questions.
4. Step 2, answerability (LLM-ANS). For scoring, LLM-ANS runs on the routed top 6 of every dev question and the outputs are stored; the Gate fit, every CV fold and the scoring read the stored outputs and apply them only where the Gate says PASS. In the live path and the latency run it is called only on Gate PASS. Input: the question and the top 6 chunks (text, document, section title). Output JSON `{"verdict": "answers" | "partial" | "no"}`. "no" turns PASS into ABSTAIN; "partial" stays PASS. Reported: verdict counts per gold label; share of `expected_gate: ABSTAIN` judged "partial"; input token distribution.
5. Determinism and storage. Temperature 0, fixed seed and max tokens, thinking or reasoning mode off (reasoning budget 0), JSON-schema constrained decoding. Freeze part 1 records: model file sha256, runtime name and version, memory pool limit, batch size, GPU driver and CUDA versions, chat template, JSON schemas, prompt sha256, registry hashes. Dev LLM outputs: JSONL in `eval/results/LLM1_dev_outputs/` (dev only), sha256 in freeze part 2; dev scoring from them is byte-identical on re-run. Holdout LLM outputs: `index/gpu-sealed-v6/llm/`, sha256 in the result file; holdout scoring reads them. Re-running the LLM on 20 dev questions: identical JSON is reported (a mismatch is a finding, not a stop).
6. Dev sets.
   - v5-dev: after approval, `eval/holdout_v5.jsonl` is declared spent and copied unchanged to `eval/dev_v5.jsonl` (ids stay `ho6-`); `eval/holdout_v5.jsonl` keeps its guards; loading `eval/dev_v5.jsonl` applies no holdout handling even though its ids are in `benchmark.NEW_V5` (a test checks both). The v5 pairs are copied from `index/gpu-sealed-v5/` into `index/gpu/`; reading dev_v5 never touches a sealed store (a test checks it). The main thread may then read dev_v5.
   - LLM-ID recall and precision per `ref:` cell and language come from dev_v5's notes; elsewhere recall uses `entities.products`.
   - Prompts are written and changed on dev only: at most 3 revisions in total, the first prompt counting as revision 1; a revision is the pair of prompts (LLM-ID and LLM-ANS) changed together and used for every model; each revision recorded with its dev numbers. Few-shot examples, if used, are written by claude_2 from the product list, never from questions, and listed.
   - Dev passing only admits a config to the holdout; it is not evidence that the target holds.
7. holdout_v6 (Benchmark-7).
   - Process as Benchmark-6 (independent writer agents, `ref:` notes, blind verify, adjudicate, audit, merge; main thread sees ids and counts only; cap 4 per section counting the written-from section, within v6 only; `V6_EXPECT`; shortfall table), with two changes: same-fact checks run against v2 dev, en dev and dev_v5 for every question including PJI ones; unsupported questions also get a near-duplicate check against the unsupported questions of v2 dev and dev_v5.
   - Writer brief: the Benchmark-6 brief text plus one sentence for compare questions ("refer to at least one product by its model number only"); no word list, no rule text. Its sha256 is recorded in this spec's Result before dev_v5 is read.
   - Composition asked of the writers: about 200 questions; `ref:short` about 60, `ref:compare` about 20, `ref:none` about 20, `ref:probe` about 15, alias about 15, unsupported about 40 (at least 8 en), the rest ordinary. Rule-miss share reported at scoring only.
   - Ids `ho7-`. File `eval/holdout_v6.jsonl`; pairs in `index/gpu-sealed-v6/`; freeze `eval/results/LLM1_freeze.json`; result `eval/results/LLM1_v6.json`. Guards and tests: holdout_v6 is read only after both freeze parts are committed; scored once.
   - Floors: (d) judged only with at least 30 ABSTAIN questions; LLM-ID holdout recall stated only with `ref:short` at least 30 and `ref:compare` at least 10; below a floor the number is reported, not judged; per-language cells below n 8 not reported. Same-fact means the same fact: another fact from an already used section is allowed.
8. Latency (e). Card: L40S on the GPU host, standing in for the production card (the report says so). Measured with LLM-ANS called on every question (`ans_policy: "all"`, Filter-2 Gate thresholds): an upper bound on the production call pattern; accepted by the operator 2026-10-28 (「好」, dev-stage review item 1). One process holding the T48 lanes, the reranker and the LLM; concurrency 1; first load excluded; warm-up on 10 fixed dev questions; then 100 fixed dev questions (v2 dev and dev_v5 mix, ids in freeze part 1), live end to end, no stored pairs or embeddings. Prefix caching allowed (it is how the runtime runs in production). Reported: p50 / p95 overall, for LLM-ID-called questions, and per step; LLM-ANS input tokens. Judged: overall p95 ≤ 3.0 s and LLM-ID-called p95 ≤ 3.0 s. Memory reported as weights + KV pool limit + T48; must fit 48 GB.
   - Estimate before the run (claude_2, to be measured): T48 retrieval and rerank about 0.85 s; LLM-ANS prefill of 3–10k tokens dominates. A 27B dense model is a risk for 3 s on an L40S; the 14B is borderline; the MoE (about 4B active) is the most likely to fit. A model that misses (e) is reported, not chosen.
9. Candidates: three local open-weight instruction models, one model serves both steps: Qwen3 14B class, Qwen 3.6-27B class, Gemma 4 26B MoE class. Quantisation fixed in the freeze (8-bit where it fits, else 4-bit). Licences accepted: Apache-2.0 and MIT; any other licence is listed for the operator before the GPU session. Exact files, licences and sizes are checked on the official model pages before freeze part 1.
10. Pick: among T48 configs meeting (a)–(g) on dev, highest v5-dev (c), then highest (d), then smaller model. Only the picked config is scored on holdout_v6, once. If no config meets every target on dev, stop: holdout_v6 stays sealed, the gaps are reported. Prompt revisions used up: stop, no fourth. If holdout_v6 misses, the result is reported and the operator decides (as Filter-2).
11. GPU sessions. A session runs the whole chain on the host: LLM-ID for every dev question per model, pair list from the routed top 50, reranker on the pairs not stored, LLM-ANS on the routed top 6 of every question, and the latency run (every session). The TMAX report row (picked model, dev only) runs in the holdout session. Before each boot claude_2 prints questions, an upper bound of pairs and hours per model, and download size; recorded; no budget stop (operator 2026-10-28 「不用管預算」). Sessions: at most 3 dev sessions (one per revision) plus 1 holdout session. Session end: host data deleted (question text, outputs), sshd stopped, `ssh.socket` disabled, instance stopped and confirmed; outputs print counts only.
12. Freeze in two parts: part 1 (item 5 list, rules, latency question ids) before the final dev scoring; part 2 (Gate fit hashes, dev output hashes, dev verdicts) before reading holdout_v6.
13. Reporting per T48 config and the TMAX row: (a)–(g); LLM-ID recall / precision per `ref:` cell and language; registry-outside ids; coverage fallbacks; LLM-ANS confusion against gold gate labels; latency table; memory.

Out of scope: answer generation and fact checking (next stage), fine-tuning, query rewriting, LLM reranking or chunk selection, ESCALATE, changing `retrieve.DEFAULT`, any external API.

Decisions at approval (operator 2026-10-28): (d) threshold 0.80 with "partial" kept as PASS (「80 %」); no budget limit (「不用管預算」); claude_2 still prints the estimate before each boot.

Result (in progress, 2026-10-28; record, claude_2):
- Benchmark-7 tooling: `eval/bv2.py --stage bv7`, `test_bv7.py`, `/home/ben/dexmart-rag-sealed/bv7/gen7.py` (outside git). Code review 「可以合併」 round 2 (`reviews/2026-10-28-Benchmark7-code-review.md`). Writer brief recorded before dev_v5 is read, as the sha256 of gen7.py (it holds every brief template): `18241e85d2453570eb7c0ecc556007a70eae7e858edc39792d5a8d194732d67d`. claude_2 decisions (operator delegated): overlap.json is advisory for bv7 (a flagged question is dropped only when judged the same fact); the inherited Benchmark-6 compare sentence "one or both named by a product code name" stays beside the added sentence (spec: Benchmark-6 brief plus one sentence), and a bv7 check requires one product named by number only; the cap exempts alias questions as in Benchmark-6; plan and merge also refuse without a dev_v5 identical to the committed holdout_v5.
- LLM-1 code (`llm1.py`, `llm1_host.py`, `gpu_llm1.sh`, `llm1_prompts/r1/`, `docs/LLM1-models.md`): code review rounds 1–2 (`reviews/2026-10-28-LLM1-code-review.md`). Models checked on the official pages 2026-10-28: Qwen/Qwen3-14B-FP8, Qwen/Qwen3.6-27B-FP8, RedHatAI/gemma-4-26B-A4B-it-FP8-dynamic (base google/gemma-4-26B-A4B-it), all Apache-2.0, none gated; runtime vLLM 0.32.0 in a separate host venv `.venv-llm` (kept like `.venv-gpu`; it holds no company data), telemetry off. claude_2 decisions (operator delegated), for the operator at acceptance: (1) item 2: "none" with a rule route whose every unmatched standalone number is in `not_products` keeps the rule route (the route is not partial when the number is a value, e.g. 「PJI78 的 Node ID 設成 57」); reported as `rule_route_with_bare_number.kept_with_value`; (2) item 0(f): label gaps are only the Filter-2 listed ids (en-030, en-069); (3) item 8: the latency run calls LLM-ANS on every question with hits (upper bound, `ans_policy: all`); (4) re-run check on 20 ids per step in every revision; (5) pick tie-break "smaller" = total parameters.
- Benchmark-7 (holdout_v6, 2026-10-28): `eval/holdout_v6.jsonl` 113 questions of 190 planned, 0 errors (commit 60fa877); agent log `reviews/2026-10-28-Benchmark7-agent-log.md`; rag-reviewer 「有條件通過」, no findings (`reviews/2026-10-28-Benchmark7-holdout.md`). Cells: ref:short 21 (zh 13, en 8), compare 1, none 5 (CLARIFY), alias 15, probe 15, ordinary 18, unsupported 38 (en 13). The same-fact pass against v2 dev, en dev and dev_v5 dropped 62 questions: the three PJI documents are almost fully tested by dev. Floors: ABSTAIN 38 ≥ 30, so (d) is judged on holdout_v6; ref:short 21 < 30 and ref:compare 1 < 10, so LLM-ID holdout recall is reported, not judged (operator 2026-10-28 「照規格接受」: no top-up). `V6_EXPECT` set from the merge count table. holdout_v6 session tooling (`embed.py --v6`, pack phases `llm1-v6-id` / `llm1-v6-ans`, runbook) commit 68ec884, reviewer 「可以合併」 (`reviews/2026-10-28-LLM1-v6-tooling-review.md`). claude_2 process notes: the H28 neardup marker was refreshed with an empty decision file after the last change, a drop; the cap counts short / none / compare only, as Benchmark-6 (pji57 s1 is listed by 7 questions, 3 of them alias).
- Dev session r1 (prompt revision 1, 2026-10-28): instance up 13:21, stopped 15:22 (confirmed `stopped`), about US$6.5. Host fixes found in the session, applied by hand on the host and then added to `gpu_llm1.sh` (reviewer 「可以合併」, `reviews/2026-10-28-LLM1-host-fix-review.md`): install `python3.12-dev` (triton needs Python.h) and `VLLM_USE_FLASHINFER_SAMPLER=0` (flashinfer's sampler JIT needs nvcc; decoding is greedy, so tokens are unchanged). Every LLM output and the latency run used both. Outputs: LLM-ID 319 and LLM-ANS 567 per model (20 re-runs each), rerank 108 pairs, missing 0. `--score` (pre-freeze, Filter-2 Gate refit per config): no config dev met, holdout_v6 stays sealed. (c) v2 dev gemma4-26b-moe 0.946 / qwen3-14b 0.950 / qwen3.6-27b 0.958; (c) v5-dev 0.870 / 0.864 / 0.942; (a) v5-dev 0.0137 / 0.0141 / 0.0120 (2 questions each); (d) 0.906 / 0.813 / 0.875; (e) overall p95 2.23 / 3.49 / 5.19 s; (f) qwen3-14b 1 `no_product_no_alias` (ho2-051); (g) qwen3-14b 1 parse failure on dev_v5. (a) and (b) on v2 dev met by all three. Latency ran with `ans_policy: "all"` (LLM-ANS on every question, item 4 says Gate PASS only), so p95 is an upper bound. The id-phase estimate was about ten times the measured LLM time (1.5 h bound, under 10 min measured). Process slip: claude_2 ran `sha256sum` and `ls` on the host over ssh once (read-only); host commands are the operator's.
- Dev session r2 (prompt revision 2, 2026-10-28, after the item 2 amendment): instance up about 16:45, stopped 18:16 (claude_2, confirmed `stopped`; the operator also stopped it from their side), about US$5. Host cleanup command given to the operator; its output was not pasted back, so deletion of the host copy of the questions and outputs is unconfirmed: the next boot runs the cleanup line first, before any upload. Outputs: LLM-ID 335 and LLM-ANS 567 per model (20 re-runs each), rerank 81 pairs, missing 0 (commit ae3ab57). Freeze part 1 commit a230a35, final `--score` byte-identical to the pre-freeze score apart from the freeze flags, freeze part 2 commit d1cba38. **Pick: gemma4-26b-moe, dev met** (a) v2 0 / v5 0; (c) v2 0.969 / en 0.924 (reported) / v5 0.961; (d) 0.875 (28 of 32; zh 0.964, en n 4 not judged); (e) p95 2.26 s overall, 2.58 s LLM-ID-called; (f) 0; (g) 0; LLM-ID short recall v5 zh 0.969 / en 0.95; exclusions 4 on dev_v5, no gold product removed; re-run: id 19 of 20 identical (bv1-032: `not_products` ["78"] vs [], both `none`, route unchanged; a finding, not a stop), ans 20 of 20. qwen3-14b not met: (e) 3.62 s, (f) 1 `no_product_no_alias` (ho2-051); qwen3.6-27b not met: (e) 5.34 s; both otherwise met ((c) v5 0.955 each, short recall 1.0). Next: the holdout session (item 7, `docs/GPU-RUNBOOK.md` v6 section) after the operator's go.
- Holdout session (2026-10-28 evening, item 7 and 11): instance up 21:11, host cleanup run first (`ls -a` showed only the two venvs), holdout_v6 LLM-ID 70 requests and LLM-ANS 113 for gemma4-26b-moe, rerank 5687 pairs into `index/gpu-sealed-v6/`, missing 0; `llm1.py --v6-score` run once → `eval/results/LLM1_v6.json` (aggregates only). **Result**: (a) 0 (n 37 Gate-passed, en 14 / zh 23); (b) EvidenceHit@6 same 70 / worse 0 / better 0; (c) 1.0 (70 PASS passed, 5 CLARIFY clarified); **(d) 0.553 not met** (21 of 38 ABSTAIN; 17 Gate CLARIFY, 0 PASS; zh 0.72 n 25, en 0.23 n 13; interval [0.39, 0.71]); LLM-ANS said "no" on all 38 ABSTAIN questions, so the misses are the Gate's CLARIFY outcomes, which item 4 does not let LLM-ANS turn; (f) reported with upper bounds: harmful / off-label / partial / rerouted 0 of 70 (upper 0.052), `no_product_no_alias` 1 of 65 (upper 0.082), probe 1 of 15 (upper 0.298); (g) 0; LLM-ID short recall 21 of 21 (reported, below the floor); EvidenceHit@6 0.986, EvidenceMRR 0.969. Latency rerun (every session): gemma p95 2.26 s overall / 2.55 s LLM-ID-called, qwen3-14b 3.60 / 4.13, qwen3.6-27b 5.37 / 6.27 (`eval/results/LLM1_latency/r2_holdout_session/`; the dev-session files under `r2/` are the frozen ones and stay unchanged). The TMAX report row did not complete: its rerank result was gone from the host before the 22:00 auto-shutdown deadline (claude_2 forgot the deadline); the row needs one short boot (`--pairs --tmax`, `--ans-requests --tmax`, `--tmax-score`). Host cleaned (`ls -a`: `.venv-gpu .venv-llm`), sshd stopped, instance stopped by claude_2. Pre-boot estimate (item 11, printed 20:13 and 21:2x, recorded here): LLM-ID 70 requests ≤ 0.15 h, rerank 5687 pairs ≤ 0.031 h (bound 11300 / 0.061 h), LLM-ANS 113 requests ≤ 0.26 h, download 0 (cache); measured session 21:11–22:05 including the latency rerun. rag-reviewer 「有條件通過」 (`reviews/2026-10-28-LLM1-holdout.md`). Per item 10 the (d) miss goes to the operator.
- **Acceptance (operator 2026-10-28 night: 「幫我根據最合理最高品質的質量去處理這些問題 先照A結案」)**: LLM-1 closed as measured. holdout_v6: (a), (b), (c) met; (d) 0.553 reported, not met (17 of the 38 unsupported questions end as Gate CLARIFY, 0 as a wrong answer; LLM-ANS said "no" on all 38). The remaining items were delegated to claude_2 and decided as follows: (2) the TMAX report row is produced on the next GPU boot of the generation stage, not as a fifth LLM-1 session (item 11's 3 + 1 cap stays); (3) the report-only fields the holdout reviewer asked for are refreshed from the same sealed outputs with `llm1.py --v6-report`, which refuses when any score differs; (4) host cleanup and stop confirmed from the operator's paste (`ls -a` → `.venv-gpu .venv-llm`) and `stopped` 22:05. Carried to the generation stage, to be specified before any run and validated on dev (holdout_v6 is spent): Gate CLARIFY + LLM-ANS "no" → ABSTAIN with the clarifying hint in the reply (checks: the 32 dev ABSTAIN questions gain, the 21 dev CLARIFY questions are not lost); the final judge for that change is the chat-bot head-to-head question set, since the three PJI documents cannot yield another holdout of useful size (Benchmark-7 shortfall). **Superseded (operator 2026-10-29, Benchmark-8 approval):** the blind judge for Gate-2 is Benchmark-8 part A (PIPELINE §八 3, 12–16), not the chat-bot head-to-head set.

## BM25-1（基本關鍵字，舊 B0）— Plain BM25 baseline (PASSED 2026-10-20; operator approved after rag-reviewer 通過)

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

## BM25-2（同義詞、術語，舊 B1）— Alias / terminology normalization (PASSED 2026-10-20; rag-reviewer 有條件通過, per-category table added, operator approved)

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

## Package-1（證據包）— one builder from question to Evidence Package, local replay (PASSED 2026-10-29; operator 「PASSED」; spec 2026-10-29, approved by the operator 「核准，開始實作」 after rev 2; fault-finder `reviews/2026-10-29-Package1-spec.md`, Codex review A (gpt-6-astra, high) `reviews/2026-10-29-Package1-codexA.md`)

Basis: `docs/PIPELINE.md` row 12 and §八 items 1–5, 12–17; PROJECT_CONTEXT §九, §十四; `docs/COLLABORATION.md` decisions 5, 7, 8; deliberation 1.

### Goal

One function turns a question into an **Evidence Package**, the only interface between retrieval and generation. The Gate decision and the LLM-ANS verdict are bound to exactly the evidence the generator will receive.

Package-1 changes no retrieval result, threshold, prompt, stored output or frozen LLM-1 decision. On dev, replay must reproduce the frozen decisions exactly. Gate-2 ships as a post-decision transform, off by default, with DEV CANDIDATE status.

### Items

1. **Module.** New `package.py`. It imports `retrieve`, `gpu` and `llm1` and edits no file in `llm1.CODE`, because `LLM1_freeze.json` part 1 and the holdout_v6 guard depend on them. If an edit turns out unavoidable, stop and report it. Do not re-record the freeze.
   - `package.py` does not call `llm1.collect` or `retrieve.f2_row`. It builds its own rows from the backend.
   - It may call the frozen primitives: `llm1.route`, `llm1.routes_of`, `llm1.Routed`, `llm1.ans_messages`, `llm1.parse_ans`, `retrieve.gate_features`, `retrieve.decide`.

2. **Configuration under test (frozen).**
   - Path: T48 (`llm1.T48`).
   - Routes: `llm1.route` over the stored gemma4-26b-moe r2 LLM-ID outputs.
   - LLM-ANS: gemma4-26b-moe r2, read through `llm1._ans_parsed`.
   - Gate candidate: `retrieve.F2_CAND` ("C").
   - Thresholds: `eval/results/LLM1.json` `configs["gemma4-26b-moe"]["gate_fit"]["thresholds"]` (currently `{"t_lex": null}`).
   - Gate features: `gate_features(q, top6, last_route, last_top, None, retrieve.F2_SWITCHES)`, the same arguments `f2_row` uses.
   - **Discrepancy, reported but not resolved here:** `retrieve.gate_live` reads `Gate_fit.json` (the older BM25-path fit), and `llm1_host.latency` takes `Gate_fit_T48.json`. Package-1 uses only the LLM-1 fit above and touches neither reader.

3. **Refusal guards.** The builder refuses to run unless all of the following hold:
   - (a) `llm1.freeze_part1_status() == "ok"`.
   - (b) `gpu._hash(LLM1.json configs[gemma]["gate_fit"]) == part2.gate_fit_sha256[gemma]` and `gpu._hash(LLM1.json) == part2.llm1_sha256`, as `llm1.py` ~940 does.
   - (c) `llm1.output_sha() == part2.dev_outputs_sha256`.
   - (d) `gate_fit["corpus"] == retrieve.corpus_hash(load_chunks())`, the stale-corpus check `gate_live` does.

4. **Builder and backend contract.** `build(question, backend, *, gate2=False) -> dict`. A backend provides:
   - `route(question)`: the `llm1.route` dict.
   - `top6(question, products)`: (score, chunk) pairs, plus the `last_route` and lexical `last_top` it used. On `Routed` these come from the side-effect attributes `path.ix.last_route` and `path.fused.last_top`, and the contract makes them explicit return values.
   - `lane_ranks()`: per-lane ranks from `Fused.last_ranks`.
   - `ans(question, evidence_projection)`: `{verdict, parse_failed, source}`, where `source` is `stored` or `model`.

   Package-1 implements only `ReplayBackend` (stored scores via `llm1.Routed(T48, gpu.load_gpu_scores)` and stored outputs). The live backend is an interface only. It is implemented and checked at the Generation-1 boot (PIPELINE §八 item 4) and must call the same `build`. `llm1_host.latency` is not a reference implementation, because it discards the ANS verdict.

5. **Decision stages** (named explicitly):
   - `pre_ans`: `decide` without `ans_no`.
   - `base`: the frozen LLM-1 decision, i.e. `decide` with `ans_no` = (verdict == "no") where ANS applies.
   - `final`: `base` after any enabled transforms.

   The package stores all three, plus `transforms` (list of ids applied) and `reasons`.

6. **ANS contract.**
   - ANS is required when `pre_ans` is PASS. When `gate2=True` it is also required when `pre_ans` is CLARIFY. With no hits the decision stays ABSTAIN and ANS is not used.
   - The package records three things separately:
     - `ans.available`: a stored output exists.
     - `ans.applied`: the policy used it.
     - `ans.model_executed`: a live call was made. This is always false in replay.
   - The package records the raw verdict (`answers`, `partial` or `no`) and `parse_failed`. The frozen parser's fallback to `answers` stays unchanged and stays distinguishable from a real model verdict.
   - Replay facts: stored outputs exist for all 547 dev questions, and dev has 0 no-hit questions, so the no-hit branch is covered only by the unit truth table (item 15).
   - Live cost: one extra ANS call per question whose `pre_ans` is CLARIFY when Gate-2 is on. It is reported only, under D1.
   - Carried to Benchmark-8: its host job produces ANS outputs for every question with hits, whatever the decision. Both configurations are scored from the same evidence and outputs, and the scheduling policy is recorded separately.

7. **Gate-2 transform** (PIPELINE §八; DEV CANDIDATE, off by default).
   - Rule: `base` CLARIFY with raw verdict `no` becomes `final` ABSTAIN, with reason `CLARIFY_LLM_NO`, hint `name_product`, and transform id `gate2`.
   - Nothing else changes. `partial` stays PASS, as the existing policy has it.
   - Off and on are computed from the same packages. `retrieve._sweep`, `decide` and the fit are not modified.

8. **Evidence view and binding.**
   - `answer_view.evidence` is the top `GATE_N` (6) chunks in rank order.
   - The ANS input is built from `answer_view.evidence` (a projection of title, section title and text, in order) via `llm1.ans_messages`. It is not built from a separate retrieval call.
   - "Same evidence" means the same ordered source content. ANS and generation have different task prompts and may wrap citations differently.
   - The package records `binding_sha256`, the sha256 of the canonical JSON of {question, final route products, the ordered evidence (`chunk_id`, `source_sha256`, `version`, `pages`, `page_granularity`, text)}. It also records `ans_input_sha256`.
   - **Limit, stated in the report.** Stored output keys hold model, id, step and revision, but no input digest, and the r2 ANS request file no longer exists. The binding to the historical inference is therefore **reconstructed**, not proven. What supports it:
     - the corpus hash equals the fit's corpus (3d)
     - the outputs equal the freeze (3c)
     - retrieval is deterministic over the stored scores

     The report labels it 「重建的綁定」. The operator accepted this for Package-1 (OD-1).
   - A later consumer that sees evidence with a different `binding_sha256` must not reuse the verdict. Lookup-added evidence (Lookup-1) gets a new binding and never inherits a document-only verdict.

9. **Package schema** (`schema_version: 1`; keys sorted on write).
   - **`answer_view`** (the only part the generator may read):
     - `question`
     - `products`: final route products
     - `decision`: `{final, reasons, hint}`
     - `evidence`: per chunk, rank, `chunk_id`, `doc_id`, title, `section_title`, `section_path`, `product_id` (null keeps its meaning: not product-specific, e.g. protocol documents; nothing is invented), `version`, `pages` as stored, `page_granularity`, text
     - `citations`: allowed ids, equal to the `chunk_id`s of `evidence`
     - `warnings`
   - **`trace`** (audit only; the generator never reads it):
     - `normalized`: query tokens and appended notation terms
     - `route`: rule route, LLM-ID called / kind / why / `excluded` / `not_products`
     - `filtered`: from `last_route`
     - `filters`: before and after counts, computed in `package.py` the way `retrieve.py` ~2316 does
     - `candidates`: per-lane ranks for the top 6 (from `Fused.last_ranks`), `base_rank`, `rrf_score`, `ce_score`
     - Gate features
     - `decision`: `{pre_ans, base, final, transforms}`
     - `ans`: item 6
     - `binding_sha256`, `ans_input_sha256`
   - **`provenance`** (per evidence id): `source_path`, `source_sha256`, `section_key`, `block_ids`.
   - **`manifest`** (per run):
     - parent freeze (`LLM1_freeze.json` part 1 commit and part 2 hashes)
     - `package.py` git blob sha
     - schema version
     - backend name and configuration (`gate_fit["path"]`, `gate_fit["config"]`)
     - ANS policy, gate2 flag
     - corpus hash
     - LLM-1 prompt sha, `llm1.code_sha()`
   - **Consumers** reject an unknown `schema_version`.
   - **Confidence:** PIPELINE row 12 lists 信心與診斷. Rev 2 proposes no numeric confidence; diagnostics are the decision stages, reasons and Gate features. Operator decided: no numeric score (OD-2).
   - **No exact-lookup placeholders.** Lookup-1 bumps `schema_version`.

10. **Warnings** (deterministic):
    - `NO_PRODUCT_MULTI_PRODUCT` when `_multi` fires
    - `PRODUCT_EXCLUDED` when the route has `excluded`
    - `ROUTE_ABANDONED` when route kind is `abandoned`
    - `ANS_PARSE_FAILED`
    - `ERRATA_UNCHECKED`, always (D4)

11. **Sealed material.** The builder reads only `llm1.dev_sets()` and user-supplied questions. It never opens `holdout_v3`, `holdout_v4` or `holdout_v6`, `index/gpu-sealed*`, or `/home/ben/dexmart-rag-sealed/`.

12. **CLI.**
    - `python3 package.py --replay-dev` writes `eval/results/Package1_dev.json`. It is byte-identical on re-run and contains per-question packages keyed by id (question text omitted), the manifest, the parity block and the Gate-2 block.
    - `python3 package.py --show <dev id>` prints one package. Dev ids only.

### Acceptance (dev only; local replay; 547 questions = dev 300 + dev_en 79 + dev_v5 168)

13. **Parity with the frozen LLM-1 result.** 0 differences are required, and any difference is a stop: report it, do not adjust it away.
    - (a) **Independent anchors.** These are stored data that `package.py` did not produce. For each set s, with `gate2=False`:
      - the per-set three-class confusion matrix equals `LLM1.json configs[gemma].targets[s].reported.gate_confusion`
      - the id lists equal LLM1.json's per-id lists (`targets[s].c_answered.pass_clarified_ids`, the `d_abstain` lists)
      - the 22 ESCALATE / known_errata questions are compared separately, against their frozen per-id decisions where LLM1.json holds them, and otherwise reported
    - (b) **Self-consistency** (labelled as such in the report). A test adapter records the hits that `llm1.collect` passes to `f2_row` (wrapping `Routed.top6`, without modifying frozen code), and its `llm1._decision` per id. `package.py`'s evidence ids, in order, and its `base` decisions must equal these.

14. **Gate-2 reproduction** (`gate2=True`, from the same packages):
    - ABSTAIN-labelled questions decided ABSTAIN go from 28 to 31 of 32 (ho6-020, ho6-110, ho6-135).
    - Exactly 1 CLARIFY → ABSTAIN (ho6-064).
    - 0 **additional** PASS-labelled questions become ABSTAIN. The frozen baseline already has 10, and they stay visible.

    Report the confusion matrices off and on, with ESCALATE rows separate. Tag the CLARIFY → ABSTAIN row as a classification error (COLLABORATION decision 5). Report transitions by language. State that this reproduces counts already seen. It is not adoption evidence, and the dev trade-off (+3 gained, −1 lost) would not meet the blind-set rule "gain ≥ loss + 3" (PIPELINE §八 14). The report carries 「未經人工核對」.

15. **Tests** (`test_package.py`, stdlib unittest, no GPU):
    - an allow-list test that `answer_view` has no score, rank-internal, BM25-term or RRF field
    - the truth table for transform and ANS policy: `pre_ans` PASS/CLARIFY/ABSTAIN × verdict answers/partial/no/parse_failed × gate2 off/on, plus no hits
    - a binding test: changing any one of evidence text, order, `chunk_id`, pages or the question changes `binding_sha256`, and a verdict carrying an old binding is rejected
    - a trace-only test: changing trace-only fields leaves `ans_input_sha256` unchanged
    - a refusal test for each guard 3(a)–(d)
    - a sealed-path test using `sys.addaudithook` on `open`, asserting no opened path matches the sealed patterns during `--replay-dev`
    - a fixed small-subset parity test

    Existing tests still pass.

16. **Reviews.**
    - Codex review A (high) on this draft before operator approval. Done on rev 1 (`reviews/2026-10-29-Package1-codexA.md`); rev 2 approved by the operator with both raw reviews.
    - After implementation: rag-reviewer against the approved section, then Codex review B (high).
    - Raw texts go to `reviews/YYYY-MM-DD-Package1-*.md`.

### Out of scope

- live backend implementation and host check (Generation-1 boot)
- exact lookup (Lookup-1)
- errata QC (QC-1; needs RD)
- new context selection or reordering
- generation, claims and answer checks (Generation-1)
- customer-facing wording
- changing `retrieve()`'s local path, `Gate_fit.json` or `llm1_host.latency`
- threshold refit
- adopting Gate-2
- a Gate-2 alternative
- a generic orchestration framework
- multi-turn
- latency judgement

### Operator decisions (2026-10-29)

- **OD-1:** the reconstructed binding (item 8) is enough for Package-1, labelled 「重建的綁定」 in the report (operator 「夠，報告標明「重建的綁定」」).
- **OD-2:** PIPELINE row 12 「信心」 means the decision stages, reasons and Gate features as diagnostics; no numeric confidence score (operator 「不給數字分數」).

### Result

2026-10-29 (claude_2; 未經人工核對). **PASSED 2026-10-29, operator 「PASSED」**, with the limits below recorded:
- Code: `package.py`, `test_package.py`; output `eval/results/Package1_dev.json` (byte-identical on re-run). Commits 224d269, 2112b16, 85312e9 and the round-2 fix.
- Parity (item 13): (a) per-set `gate_confusion` and `pass_clarified_ids` equal LLM1.json for dev / dev_en / dev_v5; `d_abstain` compared by counts (k 28 / n 32, outcomes, by language), because LLM1.json holds no per-id `d_abstain` list — the spec's "the `d_abstain` lists" was a wording error; the 22 ESCALATE / known_errata questions match the frozen aggregate (ABSTAIN 10, PASS 12), per-id decisions listed. (b) self-consistency vs `llm1.collect` / `_decision`: 0 of 547. Binding is 「重建的綁定」 (OD-1).
- Gate-2 reproduction (item 14, DEV CANDIDATE, off by default; dev reproduction, not adoption evidence): ABSTAIN-labelled 28 → 31 of 32 (ho6-020, ho6-110, ho6-135, all en); CLARIFY → ABSTAIN 1 (ho6-064, zh; classification error); additional PASS-labelled → ABSTAIN 0 (baseline 10). +3 / −1 would not meet the blind rule gain ≥ loss + 3.
- Tests: test_package 25 passed; other suites pass except 4 torch-dependent tests (test_gpu1 ×3, test_filter2 ×1) that cannot run locally and whose files are unchanged; re-run on the host at the Generation-1 boot.
- Recorded for later stages: (1) backend members beyond item 4 — `thresholds`, `ans_free`, `normalized`, `config`, `validated`, `synthetic` (documented in `build()`); a live backend must record the sha256 of the ANS messages it actually submits and compare it with `ans_input_sha256`. (2) The binding covers the item 8 fields only; decision fields and provenance `source_path` / `block_ids` are not bound (as specified). (3) Stored packages omit the question (item 12); `verify` refuses them until the question is put back.
- Reviews: fault-finder `reviews/2026-10-29-Package1-spec.md`; Codex A `reviews/2026-10-29-Package1-codexA.md`; rag-reviewer round 1 `reviews/2026-10-29-Package1-review.md` (有條件通過), round 2 `reviews/2026-10-29-Package1-review-r2.md` (有條件通過, one 🟢 fixed); Codex B `reviews/2026-10-29-Package1-codexB.md` (FAIL, three enforcement fixes), follow-up `reviews/2026-10-29-Package1-codexB2.md` (PASS).

## Benchmark-8（Gate 行為盲測＋CANopen／MIT 事實封存題）— two sealed blind sets: Gate behaviour (part A) and factual (part B) (spec 2026-10-29, approved by the operator 「核准並開始出題」 after rev 2, including ratification of the D-b reconciliation; fault-finder `reviews/2026-10-29-Benchmark8-spec.md`, Codex review A (gpt-6-astra, high) `reviews/2026-10-29-Benchmark8-codexA.md`)


Sources (binding):
- PIPELINE §三 「操作員 2026-10-29 追加」 items 1–6
- PIPELINE §七 D2, D3, D4, D8
- PIPELINE §八 items 1, 3, 4, 6–17, with 10a and 10b–10e
- COLLABORATION §5, §6, and operator decisions 2, 5, 7, 8, 9
- PROCESS-ISSUES §六 #1 (B1 and its 10a supplement), #2, #7
- MILESTONES Package-1 items 5–7 (decision stages, the ANS contract and its 「Carried to Benchmark-8」 clause, the Gate-2 transform)
- Precedents: Benchmark-3 (BV2) items 5–9; Benchmark-4 items 1–4; Benchmark-5 items 1–4; Benchmark-7 (LLM-1 item 7 and Result); Filter-2 acceptance point 9

Why: Gate-2 was designed after looking at holdout_v6 and dev failures. So v6 is no longer independent evidence for it (COLLABORATION §6; 追加 3).

Generation-1 needs a fresh factual set. The three PJI documents are nearly fully tested by dev: pji57 and pji78 have no section that dev does not use, and pji106 has one, of 41 characters. Benchmark-7 kept only 113 of 190 planned questions. So factual questions come from the CANopen and MIT manuals only (B1).

This stage writes and seals the two sets. It runs no pipeline and scores nothing.

### Documentation reconciliation

- **D-a: resolved by §八 10c.**
  - 追加 3 says the Gate questions are 「免同事實檢查」. 10a says they 「不重複已問過的事實」.
  - 10c settles it: CLARIFY and ABSTAIN questions are compared on 問法／主題, with holdout_v6 checked without exception. Answerable questions and the answerable trap questions get the full same-fact check.
  - Item 5 implements this.
- **D-b: documentation reconciliation, ratified by the operator 2026-10-29. This is not a new choice.**
  - Two older texts name the chat-bot head-to-head set as Gate-2's blind judge:
    - PIPELINE §五, Gate-2 row: 「盲測判定靠 chat-bot 對打題（D5）」
    - the MILESTONES LLM-1 acceptance note (~line 857): "the final judge for that change is the chat-bot head-to-head question set"
  - §八 items 3 and 12–16 and 追加 3 (later, operator 2026-10-29) give that role to Benchmark-8 part A. §八 supersedes both.
  - The chat-bot head-to-head stays in Generation-1 (PIPELINE §六 7) as a quality comparison, not as Gate-2's judge.

### Items

1. **Files, ids, tooling.**
   - Part A goes to `eval/holdout_v7_gate.jsonl` with ids `hg8-NNN`. Part B goes to `eval/holdout_v7_fact.jsonl` with ids `hf8-NNN`. Both prefixes are unused today.
   - Both file names start with `holdout`, so `eval/benchmark.py` `sealed()` prints ids only.
   - Both prefixes join `benchmark.NEW_V5`, the language-note check.
   - The work directory is `/home/ben/dexmart-rag-sealed/bv8/`, outside git. Tests go in `test_bv8.py`. The bv8 plan refuses to run when drafts already exist (bv4 precedent).
   - **New code is needed. This is not a stage switch.**
     - `eval/bv2.py` `configure` (lines ~121–129) supports one holdout prefix and one merge target per stage, so two sets need two targets: either `--stage bv8 --part gate|fact`, or two stages.
     - The CLARIFY cap counts attributes (item 6), but `cap_problems` (~605) counts sections. A new attribute-keyed cap is needed.
     - The `neardup` step today runs only on bv7 nonanswerable batches (~787). It has to cover every bv8 batch.
     - A character 3-gram Jaccard flagger does not exist yet.
     - `pipeline.py update` (~929–931) validates sealed sets only up to `HOLDOUT_V4`, so the two v7 files must be added. Validation runs with the same sealing.
   - The embed, pool and host scripts list holdout files explicitly; there is no glob. Nothing picks up the new files until a consuming stage adds a guarded entry.

2. **Schema.**
   - Fields: the 12 `benchmark.FIELDS`, unchanged.
   - Notes, space-separated:
     - `lang:zh|en`
     - `role:<r>` (BV2 item 5 roles)
     - `class:clarify|abstain|trap|pass` (part A)
     - `partial:yes` (item 4c)
     - `generic:yes` (item 4d)
     - `family:<key>` (item 6; written by the family agent, never by the writer)
     - `lookup:param|object|table` (part B)
     - `doc_form:<string>` (BV2 item 4)
     - `alt:` for extra answering sections (Filter-2 point 9)
   - `entities.identifiers` follows BV2 item 4. A question with a non-empty `entities.identifiers` can be listed by id for the Lookup-1 recheck (§八 3; see item 19).

**Part A — Gate behaviour blind set (追加 3; §八 6–10e)**

Description carried by every part A report: "fresh, unseen questions from a failure-informed design; not representative of customer traffic". The class quotas, in particular the generic floor, were set by people who knew the dev and holdout_v6 failure pattern. Writers do not know it (item 7), but the design does.

3. **Size, language and floors.**
   - Four classes of about 40 each, about 160 in total (§八 6). These counts are plans.
   - zh : en is 1 : 1 within every class (§八 7). The script check allows |zh − en| ≤ 2 per class.
   - **Hard floors** (operator, §八 8–9):
     - `partial:yes` CLARIFY ≥ 15
     - `generic:yes` ABSTAIN ≥ 12, of which zh ≥ 6 and en ≥ 6
   - If a floor is still short after its spare batch (item 14), the main thread stops and reports the counts to the operator. The set is not sealed. Floors are not waived by Claude.
   - Any other shortfall from a plan count is accepted and listed per class and language.

4. **Classes and labels.**
   - a. **CLARIFY.**
     - No product is named, and the answer depends on which product is meant.
     - Labels: `category: ambiguous`, `answerability: ambiguous`, `expected_gate: CLARIFY`.
     - `relevant` lists every product section that answers. There is no forbidden set (Benchmark-6 `ref:none` precedent).
   - b. **ABSTAIN.**
     - No document in the corpus states the answer.
     - Labels: `category: unsupported`, `answerability: unanswerable`, `expected_gate: ABSTAIN`, `relevant: []`.
   - c. **`partial:yes` (within CLARIFY).** Only some products have the answer (§八 8). `relevant` lists only those products, and the audit (item 11) confirms the others do not have it.
   - d. **`generic:yes` (within ABSTAIN).** No product is named, and the question says "the drive" / 驅動器 generically (§八 9). This is checked by script with `_names_alias` (bv2.py ~533): no product name or alias may appear.
   - e. **Cross-product trap.**
     - Names one PJI product (alias, full model or bare number; forms vary) and asks for an attribute that other PJI documents also state, with a different value.
     - Labels: `category: cross_product_disambiguation`; `forbidden_products` = the other products.
     - Gold is PASS when the named product's document answers. Gold is ABSTAIN (`category: unsupported`) when only another product's document does.
     - The split is fixed in the plan before writing: 30 PASS / 10 ABSTAIN, by batch in item 14. Retained counts per gold label are reported.
     - Expected (Codex risk 1): a correctly recognised named product cannot trigger `_multi`. So trap questions contribute little to Gate-2's E.
   - f. **PASS control.**
     - Answerable, in ordinary customer phrasing, from any of the five documents (10a allows PJI but does not require it).
     - Answerable categories as in BV2; `expected_gate: PASS`.
   - No ESCALATE and no known_errata (D4). The confusion matrix keeps an ESCALATE column, reported as "n/a, not tested".

5. **Novelty checks (10a, 10c).**
   - Every check is done by isolated comparison agents (item 7). Every hit is dropped. A question that is substantively rewritten after a check goes through that check, and the near-duplicate pass (item 13), again (R1).
   - **Reference sets:**
     - dev: v2 dev, en dev, dev_v5
     - old holdouts: holdout_v2, v3, v4, v6
     - holdout_v6 and dev_v5 are checked without exception, because Gate-2 was designed from their failures.
   - **CLARIFY, ABSTAIN and trap ABSTAIN: 問法／主題.**
     - A hit is a reference question with gold CLARIFY or ABSTAIN (any category, including trap ABSTAIN) that asks the same attribute or topic in the same unspecified-product or unsupported form.
     - An answerable reference question that gives one product's value for the same attribute is **not** a hit. That is a fact, and these classes test behaviour (10b's example 額定扭矩 presumes such questions exist). This closes FF12.
     - The text near-duplicate check (item 13b) still runs against every reference question, whatever its label.
   - **PASS control and trap PASS: full same-fact check.**
     - The underlying fact is compared against every reference question with an answer, across labels.
     - A change of answerability does not make a fact new (R1).
   - **Feasibility (record, not a target).**
     - dev uses 141 of 192 CANopen sections, 17 of 18 MIT sections, all pji57 and pji78 sections, and 14 of 15 pji106 sections.
     - Benchmark-7's same-fact pass dropped 62 of 190, mostly PJI.
     - So trap PASS (PJI facts only) and PJI PASS control will likely fall short. The rest of PASS control comes mainly from CANopen and MIT (G13–G15).

6. **Family caps.**
   - **CLARIFY (10b):** at most 2 questions per attribute per class, where the same attribute counts once across products (for example 額定扭矩). If CLARIFY still ends well below about 40, its metrics stay report-only, which they are anyway (10e). The Gate-2 loss rule (item 17) is computed regardless.
   - **ABSTAIN:** at most 2 per normalised attribute or topic per class. The key is normalised across documents, so a changed `doc_id` cannot disguise a repeated topic (Codex optional experiment).
   - **PASS control and trap:** at most 2 per written-from `(doc_id, section_index)` per class (§八 7). `alt:` sections do not count (Filter-2 point 9 and acceptance decision (2)).
   - **Who assigns keys:** a separate family agent, after drafting, from the question text alone, using the key rules hashed in the plan (item 8). Writers never see a key list (FF8), and keys are never self-reported.
   - The script checks the caps before sealing. Distinct family counts are reported next to question counts.

7. **Information boundaries (R4; BV2 item 5; Benchmark-6 brief style).**
   - Every writer, verifier, adjudicator, audit, family and comparison agent starts in a **fresh context**. It inherits no implementation conversation and receives only its self-contained brief and its permitted inputs.
   - **Writers** (Sonnet, high effort). Permitted inputs:
     - their batch record and their sections in `src/`
     - for CLARIFY and ABSTAIN, the product list and the class brief
     - for trap, the three PJI documents
   - Writers never see the retriever, `eval/results/`, `reviews/`, any existing or old question, Gate-2, any pipeline output, or another agent's feedback that quotes an old question.
   - The writer brief quotes items 3–4 as class definitions. It contains no examples, no word list, no attribute list, and nothing about why the generic class exists.
   - **Blind verifiers** (Sonnet) receive the question and the corpus only: no proposed labels, answer, class or quotas.
   - **Comparison agents** (same-fact, 問法／主題, near-duplicate) are the only agents that read dev or old holdouts. They return keep / drop and counts only. A replacement writer receives no text from them.
   - **Adjudicators and auditors** receive the question, the competing answers and the sections, not quotas.

8. **Binding the brief and the generation plan (§八 10; FF7, FF9).**
   - The writer, verifier, adjudicator, audit, family and comparison briefs, and the generation plan, are stored in `/home/ben/dexmart-rag-sealed/bv8/gen8.py` (Benchmark-7 precedent). The plan covers batch angles, trap product rotation and split, quotas, family-key rules and spare rules.
   - Their sha256 is recorded in the MILESTONES Result and committed before any writer runs.
   - A change after that needs a new hash and a dated note, recorded before the affected run.
   - **Explicit exception to item 15:** the main thread may write and hash the gen8 brief and plan files. They contain no questions. The main thread never opens a written question. rag-reviewer recomputes the hash from the file.
   - The batch angles and quotas were chosen by people who had seen Gate-2's dev effects. Hashing them before writing binds them; it does not make them blind. That is why part A carries the description above.

**Part B — CANopen／MIT factual set (Generation-1 GEN-1..4; B1; §八 11)**

9. **Size and sources.**
   - About 150 answerable questions from `canopen` and `mit` only (B1; PJI excluded). Plans:
     - CANopen about 125, MIT about 25
     - zh : en 1 : 1
     - about 20 lookup-style questions (`lookup:param|object|table`): a parameter number, an object index, or a value from a table the manual actually defines (D8)
     - about 10 or more with `doc_form`
   - These are plans, not floors. Shortfall is listed per document and per quota.
   - **Section reuse is expected.**
     - CANopen has 51 of 192 sections that dev does not use. They total 7,196 characters, and only 4 of them have ≥ 300 characters.
     - MIT has 1 such section, of 6 characters, in a 7,159-character document that dev already asks 52 questions about. MIT also has 15 questions in holdout_v3 and 23 in holdout_v4 (MILESTONES Benchmark-4 / -5 Results).
   - So part B uses dev-used sections for facts that dev does not ask (PROCESS-ISSUES §六 #1; B1 allows it). Section overlap with dev (item 13a) is expected to be near 100 %.
   - MIT 25 and lookup 20 are doubtful. The existing `~/.claude/skills/dexmart-can/lookup.py` holds 17 parameters and 26 objects (PIPELINE row 4).
   - **Same fact:** each question is checked by isolated comparison agents against dev and all old holdouts (v2, v3, v4, v6), and dropped on a hit. Part B is meant to be a fresh factual set.

10. **Provenance (D3; 追加 4–5).**
    - `answer_key` is a short canonical answer. Every `relevant` entry has an evidence string of at least 8 characters that occurs in its section.
    - **Script check.** Every number, unit, hex value, object index, parameter number and model name in `answer_key` must occur, after B2 notation normalisation, in the text of `relevant_chunk_ids`. A miss sends the question back to its writer once; a second miss drops it.
    - Token presence does not prove correctness, because a value can belong to another attribute, condition or table row (Codex risk 4). The audit agent (item 11) checks attribute, condition and row against the evidence.
    - Pages are derived from the chunks' `pages` and `page_granularity`. Agents never type them.

**Both parts — process, checks, sealing**

11. **Process per question** (Benchmark-4 item 3):
    1. writer
    2. `check`
    3. `strip`
    4. blind verifier
    5. `compare`
    6. third-agent adjudication (keep / rewrite / drop; unsettled questions listed for the operator)
    7. novelty pass (item 5 / 9)
    8. near-duplicate pass (item 13)
    9. family agent (item 6)
    10. audit agent:
        - for every CLARIFY, ABSTAIN and trap question:
          - unsupported: the corpus is searched with at least three keyword forms, zh and en, in all five documents
          - ambiguous: the answer differs by product
          - `partial:yes`: the listed products have the answer and the rest do not
        - for every part B `answer_key`, checked against its evidence
    11. rewrites, at most 2 attempts per question, then the question is dropped. Each rewrite is blind-verified again, then rechecked for novelty, near-duplicates and family before merge.

12. **Script checks before sealing.** Merge refuses on any failure and prints numbers only. The checks:
    - validate (`benchmark.py --validate --file`, ids only)
    - the lang note matches the script of the question
    - per-class zh / en counts (item 3) and the hard floors (item 3), including the zh ≥ 6 and en ≥ 6 generic subgroups
    - family caps (item 6)
    - evidence overlap with dev (BV2 item 6, within `(doc_id, section_index)`), advisory only: a flagged question is dropped only when the same-fact agent judges it to be the same fact (bv7 rule)
    - part B provenance (item 10)
    - on trap questions, `forbidden_products` is non-empty and disjoint from the named product
    - the trap gold split matches the plan

13. **Leakage and duplicates.**
    - (a) **Section overlap:** the share of questions whose written-from section is also a dev evidence section, per part and document. Reported only.
    - (b) **Near-duplicate text:**
      - Every question is compared with every dev and old-holdout question by character 3-gram Jaccard. This runs inside the sealed workflow.
      - Pairs at or above 0.5 are flagged only. The near-duplicate agent decides keep or drop.
      - The same agent also does a semantic and cross-language duplicate check, which Jaccard cannot do across zh / en (FF13; Codex optional experiment).
      - Counts are reported.
    - (c) **Within-set:** the same checks run between parts A and B and inside each part. A fact may not appear in both parts, and a zh and an en question may not test the same fact.

14. **Batches.** Ids do not reveal content: merge shuffles with seed 0 before numbering. The plan is fixed and hashed before writing (item 8).
    - **Part A, CLARIFY:**
      - G01–G02: 10 each, all `partial:yes`, 5 zh / 5 en (20 planned against floor 15)
      - G03–G04: 10 each, 5 zh / 5 en, `partial:yes` allowed
    - **Part A, ABSTAIN:**
      - G05: 10 zh, all `generic:yes`
      - G06: 10 en, all `generic:yes` (20 planned against floors 6 + 6)
      - G07–G08: 5 zh / 5 en each, one hashed angle each
    - **Part A, trap:**
      - G09: pji57, 8 PASS / 2 ABSTAIN
      - G10: pji78, 8 PASS / 2 ABSTAIN
      - G11: pji106, 7 PASS / 3 ABSTAIN
      - G12: named product rotating pji57 → pji78 → pji106 by question slot, 7 PASS / 3 ABSTAIN
      - total 30 / 10; each batch 5 zh / 5 en
    - **Part A, PASS control:**
      - G13–G15: CANopen / MIT, 10 each
      - G16: PJI, 10, expected to fall short (item 5)
    - **Part A, spares:**
      - G17: CLARIFY spare, 10, `partial:yes`
      - G18: ABSTAIN spare, 10, `generic:yes`
      - In both, the language mix is set from the merge counts of the short language before the spare runs. This uses counts only, never system outputs.
      - Each spare runs once, through the whole process, when its class floor is short or its class ends more than 10 % below plan. There is no second top-up.
      - Trap and PASS control have no spare.
    - **Part B:**
      - F01–F12: CANopen, sections dealt by size (Benchmark-4)
      - F13–F14: MIT
      - F15–F16: lookup, 10 each
      - F17: CANopen spare, run once if part B ends more than 10 % below plan
    - **After the spares:** a short hard floor stops the stage (item 3). Any other shortfall is listed per cell.

15. **Sealing** (Benchmark-4 items 3–4, Benchmark-5 item 4, LLM-1 item 7).
    - Every brief and command uses the bv8 stage and work directory.
    - Briefs are self-contained and name the batch only. Agents write files directly and return ids and counts only.
    - Briefs sent and counts returned are saved verbatim in `reviews/YYYY-MM-DD-Benchmark8-agent-log.md`.
    - **The main thread** never opens either set, `plan.json`, drafts, or the work directory, except for the gen8 files under item 8. This is an assertion by claude_2: no file permission stops a same-user process. The main thread may read counts and states printed by the tools.
    - **Old holdouts:** holdout_v3 / v4 / v6 text is read only by isolated comparison agents (BV2 item 8 precedent). Writers and the implementing side never read it.
    - **Expected counts:** `V8A_EXPECT` and `V8B_EXPECT` are written from merge counts and committed before any scoring. The scorer stops on a mismatch.
    - Each file is staged by its path only.
    - **rag-reviewer** reviews ids, counts, validate output, code, the gen8 hash and the agent log. It never reviews the question files.
    - **Human check:** none (D3; Benchmark-4 / -5 precedent, operator 2026-10-26). Every report on either part carries 「未經人工核對」.

**Use** (specified in the consuming stages; the constraints are fixed here)

16. **Judgement.**
    - **Part A.** Only the Gate-2 rule (item 17) decides anything (10e). Every other part A Gate metric is report-only:
      - CLARIFY accuracy, ABSTAIN recall, answered rate
      - k / n with a two-sided 95 % Wilson interval, described as a nominal interval for a constructed sample with correlated questions (Codex risk 3)
      - answered = (gold PASS decided PASS + gold CLARIFY decided CLARIFY) / (gold PASS + gold CLARIFY) (Codex R3)
    - **Part B (D2: three outcomes).**
      - "≥" targets use the Wilson lower bound and "≤" targets the upper bound. n = 0 is not met.
      - For each target the table gives the smallest n at which "met" is reachable. Below that n, the target can still be not met when the interval excludes the threshold; otherwise it is report-only ("uncertain").
      - The thresholds come from the operator's two criteria (≥ 95 % answered, ≤ 0.5 % factual error); the GEN-1..4 definitions and the error denominator ("among answers") are set in the Generation-1 spec before scoring.

| Part B target | "met" reachable from n | Planned n | At planned n = 150 |
|---|---|---|---|
| Answered ≥ 0.95 | 73 | ~150 | met at ≥ 148 / 150; not met at ≤ 137; uncertain between |
| Factual error ≤ 0.005 | 765 | ~150 | **never met**. 0 errors gives upper 0.025 (uncertain); 2 errors uncertain (lower 0.0037); ≥ 3 errors not met (lower 0.0068) |
| Lookup subset answered ≥ 0.95 | 73 | ~20 | met unreachable; reported |
| High severity (追加 1): wrong-product factual answer, fabricated value, fabricated citation | count | all | k / n, zero tolerance, with 「0 次觀察到不代表真實失敗率是 0」 |

   - Two separate statements are kept apart (Codex O8): "report-only because below the n where met is reachable" and "the interval does not establish ≤ 0.5 %". Neither allows declaring the target met.

17. **Gate-2 rule on part A** (§八 12–16; counts, not Wilson).
    - **Pairing.**
      - One run of the frozen Package-1 builder, on the document path only (§八 3), over every part A question, with `gate2=True`.
      - Per Package-1 item 6, the host job produces one ANS output for every question with hits, whatever the decision.
      - The baseline is `base` and the Gate-2 outcome is `final`. Both come from the same package (the same routing, ordered evidence and stored ANS outputs; R3). No second inference call is made.
      - Questions are grouped by gold label, not by class, so trap ABSTAIN questions count.
    - **Definitions:**
      - E = gold ABSTAIN with `base` CLARIFY
      - B = gold ABSTAIN with `base` CLARIFY and `final` ABSTAIN, so B ⊆ E
      - L = gold CLARIFY with `base` CLARIFY and `final` ABSTAIN (§八 12 「變成」 read as a change from baseline, P8)
      - N13 = gold PASS with `base` not ABSTAIN and `final` ABSTAIN (not restricted to `base` PASS; R3)
      - L is counted as CLARIFY → ABSTAIN errors, never as correct (decision 5).
    - **Outcome order** (pre-registered):
      1. **Feasibility.** If E < 3, the result is **uncertain**: B ≥ L + 3 cannot be reached because B ≤ E. E is computed from `base` before the Gate-2 columns are read. Gate-2 stays off and remains DEV CANDIDATE, with no top-up and no rerun (§八 16). L and N13 are still reported, and a hard violation is named in the text.
      2. **Hard violation.** If L > 2 or N13 > 0, the rule is **not met**.
      3. **Benefit.** If B ≥ L + 3, the rule is **met**; otherwise it is **not met**.
    - "Met" means "recommend adoption". Adoption still needs the operator (decision 7).
    - **Reported apart:** L on the `partial:yes` subgroup, B on the `generic:yes` subgroup, and zh / en.
    - **No selection on outputs.** No question is selected, replaced, kept or dropped using any system output (baseline CLARIFY, ANS verdicts or anything else; Codex risk 1). An inconclusive result is an allowed outcome.

18. **Gate confusion matrix (追加 2) and unsafe permissions (10e).**
    - The matrix is gold PASS / CLARIFY / ABSTAIN × outcome PASS / CLARIFY / ABSTAIN / ESCALATE (n/a). It is produced for `base` and `final`, overall, per class and per language.
    - CLARIFY → ABSTAIN, ABSTAIN → CLARIFY and PASS → ABSTAIN are named in the text.
    - A separate customer-safety table shows CLARIFY → ABSTAIN with the 「請指定產品」 hint as a safe behavioural error. It is still a classification error.
    - **「該反問／拒答卻放行」** (gold CLARIFY or ABSTAIN decided PASS; trap PASS with forbidden-product evidence) is listed question by question (10e).
      - The listing gives id, class, language, gold and outcome, and no question text.
      - This is an explicit exception to the "aggregates only" rule of item 20, allowed because part A becomes a regression set after the Gate decision (10d).
      - These cells are **not** high severity and not zero-tolerance. Zero tolerance applies only to post-generation wrong product, fabricated value and fabricated citation (追加 1; 10e; FF11).
    - A Gate-level permission is not an observed customer-facing factual error (Codex risk 4).

19. **Lifetime of part A** (10d; R2).
    - Part A is blind evidence for the Gate-2 decision only, and is scored once for it.
    - After the Gate decision, part A becomes a **regression set**. The Lookup-1 recheck (§八 3) of questions with identifiers is a compatibility / regression check. It may not be used to retune Gate-2 and then reclaim blind adoption evidence.
    - If GEN-4 needs independent evidence on non-PASS answer policy, Generation-1 writes a small batch of new behavioural questions under its own spec.

20. **Running.**
    - Part A needs the GPU host, because GPU paths only replay locally (PIPELINE §四.3).
    - Part A is scored like holdout_v6 in LLM-1: a host job (next GPU boot, i.e. the Generation-1 boot, §八 4) writes the sealed T48 scores and gemma r2 LLM-ID outputs plus LLM-ANS outputs for every question with hits; Package-1's replay builder (extended to read that sealed store behind its guard) then produces both Gate-2 configurations from the same packages. No live backend is needed for part A; it cannot be scored before that boot.
    - Question texts go to the host and are deleted after the session (「可以傳，用完刪除」, 2026-10-26).
    - Pairs go into a new `index/gpu-sealed-v7/`.
    - Part A is read only after the consuming stage's freeze is committed (`benchmark.freeze_committed(keys=…)`, the Filter-2 / LLM-1 guard).
    - It is scored once, with aggregates only and n < 8 not reported, apart from item 18's listing.
    - The freeze name and contents belong to the consuming stage's spec. Session scheduling follows §八 4.
    - Part B is scored once in Generation-1, with retrieval and the evidence package frozen (追加 4). Its GEN-1..4 targets are set in the Generation-1 spec.
    - No question text is sent to an external API or to Codex (decision 2).

21. **Tests (`test_bv8.py`).**
    - plan quotas per class, language and floor; the trap split per batch; spare flags; the hard-floor stop
    - the two prefixes and two merge targets; refusal when drafts are present
    - the attribute-keyed CLARIFY cap, the section cap and the per-class lang checks, on toy data
    - provenance: a value missing from the chunks is refused, and hex notation forms are accepted
    - the 3-gram Jaccard flagging threshold
    - merge shuffle is deterministic, and ids do not follow batch order
    - validate on toy files prints ids only
    - `pipeline.py update` covers the v7 files
    - EXPECT tables are written from merge counts
    - gen8 hash recorded and checked
    - earlier sets and `test_bv4`–`test_bv7` unchanged

22. **Reviews.**
    - Codex review A (high) on the spec draft: done on rev 1.
    - After implementation and set writing:
      1. code review
      2. rag-reviewer against the approved section
      3. Codex review B (high, decision 8): process, counts, code and hash. Codex sees no question text (decision 2).
    - Raw texts go to `reviews/YYYY-MM-DD-Benchmark8-*.md`.

**Out of scope**
- running Gate-2, Package-1, Lookup-1 or Generation-1
- any scoring or threshold change
- PJI factual questions in part B (B1)
- ESCALATE and known_errata (D4)
- multi-turn (D7)
- the chat-bot `Query` table and customer questions (PROCESS-ISSUES §六 #1)
- the final acceptance (≥ 600 real questions, engineering-checked; PIPELINE §三)
- the alternative 「泛稱且候選都沒有 → 直接拒答」 (§八 17)
- changing v1–v6 sets, dev files or earlier tooling behaviour
- sending question text to any external API or to Codex

### Settled, recorded (not asked)

- O1 → §八 10c.
- O2 → D-b reconciliation (ratification below).
- O3 → item 5 / 9: holdout_v6 and dev_v5 are checked without exception; v2 / v3 / v4 are also checked, by isolated agents (BV2 item 8); for part B, every old holdout is checked and a hit is dropped.
- O4 → §八 10e: report-only.
- O5 → the floors are hard (item 3). Ordinary shortfalls are reported.
- O6 → D3: no human check.
- O7 → §八 10d.
- O8 → D2 arithmetic (item 16).
- P1–P8 are claude_2's technical choices, applied in items 3, 4e, 6, 9, 13, 14, 16 and 17.

### Operator decisions needed

1. Approve this section into `docs/MILESTONES.md`.
2. Ratify the D-b documentation reconciliation: §八 supersedes the PIPELINE §五 Gate-2 row and the MILESTONES LLM-1 note on Gate-2's blind judge.

### Rev 1 → rev 2

**Fault-finder (FF)**

| Item | Change |
|---|---|
| FF1 | CLARIFY cap by attribute (10b, item 6); short CLARIFY is report-only and the loss rule still applies |
| FF2 | Part B section reuse stated (≈ 100 %, numbers re-verified); MIT 25 and lookup 20 are plans; shortfall listed per document (item 9) |
| FF3 | holdout_v6 and dev_v5 checked without exception; v2 / v3 / v4 by isolated agents (item 5) |
| FF4 | Part A answered rate is report-only (10e), so the min-n pool question goes away |
| FF5 | Min-n redefined as "met reachable from n", with not met still decisive below it (item 16). The literal "smallest n where either outcome is possible" is 1 for every target, so it was not used |
| FF6 | E pre-registered from `base` (item 17) |
| FF7 | gen8 exception, rag-reviewer verifies the hash (item 8) |
| FF8 | Family keys assigned by a separate agent after drafting; no list shown to writers (item 6) |
| FF9 | Plan hashed together with the briefs; "failure-informed design" disclosed (items 8 and Part A) |
| FF10 | New code listed honestly (item 1) |
| FF11 | Gate-level permissions listed but not high severity (10e, item 18) |
| FF12 | 問法／主題 definition excludes answerable same-attribute facts (10c, item 5) |
| FF13 | Agent semantic and cross-language duplicate check (item 13b) |
| FF14 | Trap split fixed per batch; P1 / P2 / P8 settled as technical choices (Codex table) |
| FF15 | O8 recorded; spare classes G17 / G18 / F17 defined; trap G12 rotation fixed; Codex review B added (items 14 and 22) |

**Codex review A (CX)**

| Item | Change |
|---|---|
| CX-R1 | Facts vs topics defined; cross-label fact check for answerable questions; recheck after rewrite (items 5 and 11) |
| CX-R2 | Part A lifetime (10d, item 19) |
| CX-R3 | Same-package pairing via Package-1 `base` / `final`; N13 as specified; answered numerator defined (items 16 and 17). Outcome order follows claude_2's decision: feasibility first, then hard violation, then benefit. Codex had hard violation first, so in the uncertain case L and N13 are still reported and a violation is named |
| CX-R4 | Fresh contexts, role inputs, label-free verifiers, plan + brief hash, 「未經人工核對」 on part A (items 7, 8 and 15) |
| CX risks 1–4 | No output-based selection (item 17); description line (Part A); nominal intervals (item 16); Gate risk ≠ factual error (items 10 and 18) |
| CX O / P tables | Applied as above |

**Doc fixes**
- 「every PJI section」 corrected: pji106 has 1 unused section.
- `benchmark.py` path corrected to `eval/benchmark.py`.

### Result

- 2026-10-29 phase 1 (tooling and briefs; no question written): `eval/bv2.py` `--stage bv8` (targets `merge gate` / `merge fact`; new commands `provenance`, `jaccard`, `family`, `drop_cap`, `spare`, `status`), `eval/benchmark.py` (`HOLDOUT_V7_GATE`, `HOLDOUT_V7_FACT`, prefixes in `NEW_V5`), `pipeline.py` (`update_sets()` with the two v7 files), `test_bv8.py` (64 passed). Freezes unaffected (`llm1.freeze_part1_status()` ok, `gpu.f2_check_part1()` passes; neither hashes `eval/benchmark.py`).
- Bound before any writer runs (item 8): `gen8.py` sha256 `8b21dbf8c5a4ee559c3e5a3b0ed6837de8008259717f113b2145cc9fc3b29a78` (hard-coded as `GEN8_SHA256` in `bv2.py`); `plan.json` sha256 `f3f7c1c8b2ce447b3ce3f391c16e790783139304f2842cb91fd1c85e86abe9d4`. Plan counts: part A 160 (zh 80 / en 80, 40 per class, partial 20, generic 20, trap PASS/ABSTAIN 30/10) + 1 spare batch per floor class; part B 150 (CANopen 105, MIT 25, lookup 20, zh 75 / en 75, doc_form 12).
- Dated note 2026-10-29 (claude_2, COLLABORATION decision 12): item 12's per-class |zh − en| ≤ 2 merge refusal applies to CLARIFY and ABSTAIN (the classes with spares); for trap and PASS control, which have no spare, an imbalance above 2 is reported, not refused (item 3: other shortfalls are accepted and listed), so the stage cannot deadlock. Implementer choices recorded: provenance misses counted at a separate `provenance B` step; 1–2 digit h forms accepted on the evidence side; trap ABSTAIN rows (no `relevant`) are not section-capped; CLARIFY also refuses bare model numbers; comparison agents keep/drop only, a third rewrite becomes a drop; spare language goes to the lower merge count, ties to zh.
- Dated note 2026-10-29 (claude_2, decisions 12–13), after the orchestrator STOP (agent log `reviews/2026-10-29-Benchmark8-agent-log.md`, commit d2abae9). Merge-eligible part A: CLARIFY 16 (partial:yes 10, floor 15), ABSTAIN 4 (generic:yes 2, floor 12; zh 2 / en 0), trap 10 (all ABSTAIN gold; trap PASS 0 / 30), PASS control 1 / 40. Cause: the item 5 novelty rules (10c 問法／主題 for CLARIFY/ABSTAIN; same-fact for answerable rows) find PJI Gate topics and PJI/CANopen answerable facts already used by dev and old holdouts; the rules are working as written. Part B: 147 / 150 before step 7. Rulings:
  1. Floors, 10c and the brief are not changed or re-judged by claude_2 (operator-approved). Drops made by comparison agents without an overlap.json listing stand: they also compare against the old holdouts, which overlap.json does not cover.
  2. One procedural deviation is repaired: topic G01–G04 dropped both hg8-G02-01 and hg8-G04-07, a within-set pair matching no reference row. Within-set duplicates belong to the near-duplicate step, which drops only the later id. G02-01's status is restored and the near-duplicate step decides G04-07.
  3. Spares G17 / G18 are held, not cancelled, until the operator rules on part A (operator list), so that a rule change, if chosen, applies to them. Item 14 sets no time limit for running a spare.
  4. Part B continues to `merge fact` and is sealed with the frozen gen8 briefs unchanged. `merge fact` does not check part A floors (bv2.py `merge_bv8`: floors and the zh/en refusal run only for `gate`), so "the set is not sealed" applies to part A. Pre-registered before part B same-fact runs: F17 runs if part B ends below 135 (item 14). The A↔B check (c) runs against the current part A rows. If part A later grows, its new rows are checked against the sealed part B and dropped on conflict; part B never changes after sealing.
  5. Consequence if part A stays short: Gate-2 stays off under §八 rule 16 (inconclusive → stays off); no blind check of PJI Gate behaviour exists, and Generation-1 reports the Gate confusion matrix on blind data from part B only (CANopen/MIT answerable).
- Dated note 2026-10-29 (claude_2, decision 16): **part B sealed at 12 questions** (`eval/holdout_v7_fact.jsonl`, sha256 abee848d9474b7508dcfbd656afc5812cf4e8ef31639af423e69c8d61e3c5445; zh 5 / en 7; CANopen 8, MIT 1, lookup 3). The same-fact step dropped 136 rows; F17 ran once and lost 9 of 10. **This is claude_2's error:** the orchestrator flagged before part B's same-fact step that part A had 0 「different」 verdicts and 110 part B rows were flagged, with irreversible drops; claude_2 told it to run part B unchanged. No system output has been produced on any part B question, so blind integrity is intact; the 12 stay sealed and unopened. Twelve questions cannot measure the factual criterion, so part B is rebuilt. Steps: (1) independent audit of a sample of the drops (classify SAME / same topic but different fact / unrelated; counts only to the main thread) to tell a loose or biased check from real exhaustion; (2) tool fixes before any rebuild: a drop becomes a status flag instead of deleting the row (`apply` drop does `del qs[i]`, which also lost hg8-G02-01), every drop records its matched reference id, planted canary pairs per comparison batch void a batch that misclassifies them, and one batch is piloted to merge before fanning out; (3) rebuild under a dated, re-hashed brief. The 12 are pooled later only if they pass the new within-set checks. Part A's redo rule is set from the same audit. Rule added: nobody edits shared benchmark tooling while a benchmark run is live (the Generation-1 developer's `eval/bv2.py` edits during `merge fact` were checked: additive `bv9` paths only, no bv8 behaviour change).
- Dated note 2026-10-29, audit result (independent comparison agent; detailed working with text stays in `/home/ben/dexmart-rag-sealed/bv8/audit-samefact/`; counts only here): part B sample 30 / 140 drops → SAME 28 (2 borderline), same topic but different fact 0, unrelated 0, unclear 2; wrong-drop rate 0 / 30, Wilson 95 % [0, 11.4 %] (2 / 30, [1.8, 21.3 %] if the unclear count as wrong). Part A answerable sample 15 / 59 → SAME 14, unclear 1. No drop was by default; none of 217 drop entries names a matched reference id; samefact files hold 148 part B drops vs 136 reported (unreconciled); 8 part B drops have no text left. **Conclusion: real exhaustion, not a loose or biased check.** Writers who cannot see dev pick the salient facts, and dev plus the old holdouts already ask most of them. The rebuild therefore changes how facts are chosen, not the same-fact rule: a deterministic fact inventory from the corpus (Lookup-1 table rows plus prose facts per section), facts already used by dev / old holdouts marked by comparison agents before writing, and writers assigned only unused facts (spec: Benchmark-10). The tool fixes in the previous note still apply. Side finding: the commonly asked CANopen/MIT facts are covered by dev, so dev results describe common questions; the blind set measures the long tail.
- Dated note 2026-10-29 (Benchmark-10 approved): **superseded by Benchmark-10.** Two discrepancies are recorded as superseded, following the agent log (FF13): ruling 2 says hg8-G02-01 was restored, but the log (lines 405, 409) says the restore was blocked; "merge-eligible part A … 31" was an earlier state, the final state is 19 (line 493).


## Lookup-1（確定查表）— deterministic exact lookup over identifier-keyed tables the manuals define, as a separate evidence kind in a version 2 Evidence Package (spec 2026-10-29 rev 2, approved by claude_2 under COLLABORATION decision 12 (operator 「中間你怎麼做我不在乎」); stage PASSED still needs the operator; D8 binding; fault-finder `reviews/2026-10-29-Lookup1-spec.md` and Codex review A (gpt-6-sol, high) `reviews/2026-10-29-Lookup1-codexA.md` accepted in full, see "Rev 1 → rev 2")

Basis: `docs/PIPELINE.md` rows 3, 4 and 12, fixed rules 1–3, 5, 6 and 9, §七 D8, §八 3, 追加 1 and 6; PROJECT_CONTEXT §七 (Structured Exact Lookup: authoritative, not RRF-fused) and §九; MILESTONES Package-1 items 8 and 9 (binding; `schema_version`); Benchmark-8 items 9, 14, 16 and 19.

**Sizing.** Every number below comes from a throw-away prototype in claude_2's scratchpad (not in the repo). It ran over `index/chunks.jsonl` (311 chunks, current revisions) and the 547 dev questions (`llm1.dev_sets()`), with the rev 2 rules (items 1, 10 and 11). The implementation re-measures every number and reports any difference. The prototype numbers are not targets.

**Disclosure.** The detector gates (item 10) were designed with the dev identifier questions visible, and rev 2 adjusted them after the fault-finder pointed at dev cases. Dev numbers are therefore optimistic. The blind diagnostics are in item 18.

### Goal

When a question names a parameter number, an object index or a code that a manual table defines, the Evidence Package carries the table row(s) verbatim with their section context and page citation. These rows form a separate, authoritative evidence kind: they are not ranked, not fused with RRF, and they do not displace document evidence. The aim is "prepare evidence so a modest LLM answers right". The package also says, in a form a claim checker can enforce, whether a row may support an unqualified value claim. A matched key is not the same as an applicable answer (CX1).

Lookup-1 changes no retrieval result, threshold, prompt, stored output or frozen decision. `package.py` stays byte-unchanged. The Gate stays G0: lookup never changes a decision.

### Items

**Scope and inventory (D8: only tables the manuals actually define)**

1. **In-scope tables.** A table is in scope only if it is a markdown pipe table in a current-revision chunk and its key column holds identifiers. Selection is by a fixed allow-list of (section, key-column header).

   | Id | Kind | Source (current revision) | Pipe tables | Pages | Rows |
   |---|---|---|---|---|---|
   | T1 | parameter | MIT v7 §6 相關參數 | 1 | 11 | 9 (01-11, 01-29, 01-30, 01-31, 03-05, 05-30, 07-23, 07-24, 07-25) |
   | T2 | mit_error | MIT v7 §3.2 錯誤碼（Byte[0] 高 4 bits） | 1 | 7–8 | 16 (0x0–0xF) |
   | T3 | can_id | CANopen v8 §3 Pre-defined CAN-IDs | 1 | 9–10 | 19 (some ranges, e.g. 071h~076h) |
   | T4 | sdo_abort | CANopen v8 §4.4 Abort codes | 2 | 18–19 | 31 |
   | T5 | emcy_code | CANopen v8 §6 EMCY error codes | 1 | 30–31 | 35 |
   | T6 | object (overview) | CANopen v8 §8.1.1, 8.1.2, 8.1.3, 8.2 | 4 | 36–38 | 64, of which 17 are area rows (§8.1.1 / 8.1.2, e.g. "1000h to 1FFFh"); see item 11 |
   | T7 | object (family OD) | CANopen v8 §9 DEV, §12 M0X, §13 BVP, §14 OMSX (general communication objects, PDO setting, PDO mapping 09-26 = 0 / 1, Modbus register, Multi-CMD; M0X has no PDO-mapping sections) | DEV 15, M0X 6, BVP 13, OMSX 12 | 39–51, 58–64, 65–77, 78–89 | DEV 239, M0X 88, BVP 239, OMSX 232 |
   | T8 | object (generic PDO) | CANopen v8 §5.1, §5.4 | 2 | 22–28 | 16 |
   | T9 | object (Dexmart PDO mapping) | CANopen v8 §16.1–16.3 | 12 | 93–103 | 288 |
   | T10 | object (CiA 402) | CANopen v8 §17.2.7, 17.3.9, 17.4.6, 17.5.2, 17.6.6, 17.7.8, 17.8.8, 17.9.8, 17.10.7 (including its 值 / 限制行為 sub-table), 17.12.5 | 20 | 111–173 | 120 (of which 5 are §17.10.7 值 rows without an identifier key: kept as context, never matched) |

   Total: 90 pipe tables and 1,396 rows. The fault-finder counted about 88 tables; the difference is the T4 / T9 split across chunks, re-measured at build. Many rows repeat one index in several tables, for example 1001h in the overview and in all four family ODs. Per-table counts go to `LOOKUP_EXPECT` (item 7e).

2. **Out of scope** (recorded so that nobody adds them silently):
   - **The 17.11 TwinCAT parameter list** (09-19, 09-22, 09-32 and 01-11, pp. 149–157; `canopen:v8-20260115-p5:s191:c000`). It is a bullet list, not a table (D8 literal). It gives 01-11 default = 5, while T1 gives 6. The document path still carries it.
   - **Bit-definition tables** (Controlword / Statusword per mode, EMCY error-register bits, §17.1.4 command tables) and the **§15 CMD tables**. Dev falsifiers: bv2-119 and bv2-121 (gold CLARIFY, 6040h / 6041h).
   - **Frame-layout and example tables** (§2, §4.1–4.5, §7, §10, §11, §17.1.1, §17.12.4).
   - **MIT §2.1 and §4**, which are keyed by quantity name.
   - **PJI product spec tables**, which are keyed by attribute name.
   - **Name-based lookup** ("Controlword" → 6040h).
   - **The skill's `lookup.py` / `data/*.json`.** PIPELINE row 4 and PROJECT_CONTEXT §七 name `~/.claude/skills/dexmart-can/lookup.py` (with `parameters.json`, `objects.json`) as the reusable asset. Lookup-1 deliberately does not use it as a source, only as a cross-check (item 8d). The reasons:
     - It is a hand-written summary, not the manual's tables.
     - It contains derived parameter numbers (07-21, 07-22 "依 index 規則推得"), which D8 excludes.
     - It contains a bench readback ("實機 OMS2 讀回"), which PIPELINE row 9 forbids as customer evidence.
     - Its parameter→index arithmetic is the C1 derivation.
     - It covers 17 parameters and 26 objects against 1,396 table rows.

3. **Product applicability (no invention; C4).**
   - `drive_family` comes only from the chapter heading (§9 → DEV, §12 → M0X, §13 → BVP, §14 → OMSX). It is `null` for T1–T6 and T8–T10.
   - `null` is rendered 「手冊未標示適用機種」: the manual does not specify. It never means "all products".
   - `products` is `null` on every record. The corpus never states which PJI product uses which drive family:
     - the registry maps pji78 → OMS1, pji106 → OMS2 and pji57 → OMJ1;
     - OMS1 is linked to §14 only through the 1008h example value on p. 78;
     - OMS2 and OMJ1 are not linked at all.
   - Therefore `applicability_resolved = false` on every record in rev 2, and the product route never filters lookup records. The mapping is an RD question recorded in the Result, not an operator gate.

**Record schema and extraction**

4. **Record** (`index/lookup.jsonl`, gitignored, rebuilt deterministically; one JSON line per table row; keys sorted).
   - `record_id`: `<chunk_id>#t<table n in chunk>r<row n>`
   - `kind`: `parameter | mit_error | can_id | sdo_abort | emcy_code | object`
   - `table_id`: T1–T10
   - `area_row`: true for the 17 §8.1.1 / 8.1.2 area rows
   - `keys`: a list of `{type, lo, hi, sub_lo, sub_hi}`, where `type` ∈ `param | obj | emcy | abort | can_id | mit_err`.
     - A range row keeps its range.
     - A merged multi-index cell (`1400h 1401h 1402h 1403h`) gives one key per listed index, and its value cells are never split.
     - The T8 ellipsis row (`1400h：RPDO1 … 15FFh：RPDO512`) gives keys only for the listed indices and is never expanded.
   - `cells`: an ordered list of `[header, cell]` pairs, verbatim as in the chunk, escapes kept (e.g. `\|`). Repeated headers survive, for example "Object Description | Object Description" in §17.5.2, 17.6.6.2 and 17.7.8.
   - `table_header`, `row_text`: the verbatim lines.
   - `section_path`: the full path, always, for example `["17 CIA402", "17.12 …Basic Joint Control…", "17.12.5 5. Core Object"]`.
   - `applicability`: `{doc_id, drive_family, products: null, label}`, where `label` is the family or 「手冊未標示適用機種」.
   - `source`: `chunk_id`, `doc_id`, `title`, `version`, `source_sha256`, `pages`, `page_granularity`, `section_title`.
   - `typed` (**trace only**; never in `answer_view`): `name`, `sub_index`, `access` (verbatim plus `ro | rw | wo | null`), `data_type`, `default` (only from a 預設值 / Default header), `reference_value` (參考值, kept apart from `default`), `unit`, `range`, `notes`.
     - Typed views are filled only from a header that states the field.
     - They carry `typed_caution` when the row qualifies the value. For example, T1 01-29 / 01-30 / 01-31 say 「依機種不同預設值也會不一樣」, and T1 07-23 / 07-24 / 07-25 give default 0 with 「設定為 0 時效果 = …」.
     - The min / max rule never fires on §8.2 "Parameter Max / Min" index rows.
   - `record_sha256`.

5. **Key forms (one normaliser).** Query and cell keys both go through `retrieve.normalize` and the frozen B2 forms (`_HEX`, `_PARAM_TOK`, `_PARAM_TXT`). The accepted forms:
   - hex: `3046h`, `0x3046`, `3046H`, full-width
   - parameter: `07-23`, `P07-23`, `P07.23`, `參數 0723`, `parameter 0723`
   - index with sub-index: `3046h:01h`, `3046:01`, `0x3046 sub 1`, `3046h sub-index 01h`; decimal sub-index only after sub / sub-index / 子索引
   - abort code: `0503 0000h`, `0x05030000`, `05030000h`
   - MIT error: `0x2`, `0x02`, `0xB`

   A bare number without h / 0x is never a key. `lookup.py` imports from `retrieve.py` and adds its own patterns for the MIT error, abort and P-forms. `retrieve.identifiers` cannot produce these: `IDENT` (i) needs ≥ 2 digits (retrieve.py:930), and the inner-space abort form yields only `0000h`. `retrieve.py` is not edited.

6. **Extraction (deterministic, no LLM).**
   - `lookup.py --build` reads chunks through `retrieve.load_chunks()` and parses pipe tables (header, separator, body). A table continued in the next chunk repeats its header, and each chunk's rows cite their own chunk.
   - Any pipe table outside the allow-list whose key column parses as identifiers is reported, not extracted.
   - Unparsable key cells are listed in the build report.
   - Rows duplicated by chunk overlap (12 chunks have `overlap_chars`; none duplicates an in-scope row today) are deduplicated by (`source_path`, table, `row_text`), keeping the first chunk. The dedupe count is reported.

7. **Provenance binding and validation** (`lookup.py --validate`, run by the tests; any failure stops the build).
   - (a) Each record's `row_text` and `table_header` occur verbatim in the chunk `text`, and each cell occurs in `row_text`, compared in escaped form.
   - (b) Re-parsing the cited chunk reproduces the record byte for byte (same `record_sha256`).
   - (c) Every key, rendered canonically, occurs in the key cell after normalisation.
   - (d) `pages`, `version`, `source_sha256` and `section_path` equal the chunk's.
   - (e) Per-table counts equal `LOOKUP_EXPECT`, which is committed in `lookup.py` before any dev scoring.
   - (f) No record comes from a sealed path or from outside `retrieve.load_chunks()`.
   - (g) **Full-provenance binding (CX3).** The build writes `lookup_source_sha256`: sha256 of the canonical JSON of the ordered list of every chunk the build read, as [`chunk_id`, sha256(`text`), `source_sha256`, `version`, `pages`, `page_granularity`, `section_path`]. `retrieve.corpus_hash` is not used, because it covers search text only (retrieve.py:1337). At **every load**, `lookup.py` recomputes the digest from the current chunks and refuses on a mismatch, with the message "stale lookup index: rebuild".

8. **Cross-checks (reported, not gating):**
   - (a) counts per table, family and page range
   - (b) keys whose records differ (input to `LOOKUP_VALUE_CONFLICT`), including 01-11's T1 default vs. the out-of-scope 17.11 list
   - (c) dropped rows and dedupes
   - (d) **skill JSON cross-check:** each of its 17 parameters and 26 objects is classified as table record, document-path only (prose / list, e.g. 09-19, 09-22, 09-26, 09-27, 09-29, 09-32), or not in the corpus as a number (07-21, 07-22); no value is copied

9. **Operator spot-check (D8; the one operator action).**
   - **When.** After item 7 passes and `lookup_jsonl_sha256` is written to `eval/results/Lookup1_dev.json`.
   - **How the sample is drawn.** `lookup.py --spot-sample` draws 10 records:
     - seed = that sha256
     - order = `sha256(seed + record_id)`
     - strata in fixed order: T1, T2, T3, T4, T5, T6 (non-area), T7-OMSX, T9, T10, plus one T7 merged multi-index row
     - at least 2 merged-cell rows; a T6 / T9 pick is replaced if needed to reach that
   - **Output.** `reviews/YYYY-MM-DD-Lookup1-spotcheck.md`: `record_id`, PDF file, pages with `page_granularity`, key, `section_path`, verbatim `table_header` / `row_text`, and an empty ✓ / ✗ column.
   - **Rule.** 10 / 10 is required.
     - Any ✗ means a parser fix, item 7 re-run, a new file (new seed) and a new 10. The failed record becomes a test fixture.
     - Only the operator marks ✓, against `/data/Dexmart/tech file/`.
     - Ten rows meet D8's adoption step. They do not certify all 1,396 rows (Codex metric review).

**Routing and the evidence lane**

10. **Trigger (deterministic detection, defined by written form and value; FF2, FF11).** `lookup.detect(question)`. Each hex token is claimed by **at most one type**, tried in this order:
    1. `abort`: an 8-hex-digit form (item 5) **and** a cue `abort | 中止 | 中斷`.
    2. `emcy`: 4 hex digits **and** a cue `emcy | emergency | 緊急`.
    3. `can_id`: 3 hex digits (h or 0x form) **and** a cue `cob | can-id | can id`.
    4. `mit_err`: `0x` with 1–2 hex digits, value ≤ 0xF, **and** a cue `mit | 錯誤碼 | error code | fault | 故障`.
    5. `obj`: 4 hex digits with h / 0x, value 1000h–6FFFh, optional sub-index. Only if no cue claimed the token. So "EMCY 1000h" never returns 1000h Device type.

    Then:
    - **`param`:** `IDENT` (iii) `NN-NN` (group 01–11; bit ranges and `method 11-14` already excluded), the B2 text forms, and `P07-23` / `P07.23`.
    - **Never trigger:** byte strings (`IDENT` iv), 2-digit hex such as `0x80` without a CAN-ID cue, and bare numbers.
    - **Packed PDO-mapping values** (`60770010h`) are choice C2 (no trigger).

11. **Lookup lane (authoritative, separate, never fused; PIPELINE fixed rule 3).**
    - **Match type** for a key against a record:
      - `exact`: equal value, and the requested sub-index (if any) equals a single-valued record sub-index
      - `range`: the value lies in a record range (`3001h to 3009h`, `071h~076h`) or the sub-index lies in `sub_lo..sub_hi`
      - `broad`: a sub-index was requested and the record has none (index-level row), or the record lists the index only as part of a merged / ellipsis cell (CX1)
    - **Area rows** (§8.1.1 / 8.1.2) are never matched (FF1). They are kept in the file for completeness.
    - **Range rows are used only when no exact record exists** for that key.
    - A range or broad match returns the row verbatim and nothing derived. For example, 3043h:17h returns the "參數 RAM: 07-XX, 01h ~ 20h" row, never "07-23" (C1).
    - **Order (FF7).** Records for one key are grouped by (table, drive_family, section context) and taken round-robin across groups, in a fixed group order (CiA 402 and overview first, then OMSX, DEV, M0X, BVP, then the rest by document order). Keys are taken in order of first occurrence. So a cap never drops a whole family or table silently.
    - **Cap.** At most 8 records per key and 24 per package. Overflow sets `LOOKUP_TRUNCATED`, and every match is in the trace.
    - **Independence.** The lane does not read or change the document lanes, RRF, the reranker, the top 6 or `last_route`.
    - **No match** gives `LOOKUP_NO_RECORD` and no lookup rows.

**Evidence Package version 2 (new module; `package.py` unchanged; FF9)**

12. **Module.**
    - New `package2.py` wraps `package.build()`:
      - it calls `build(question, backend, gate2=…)` unchanged;
      - it attaches lookup rows from `lookup.py`;
      - it re-labels the result `schema_version: 2`.
    - `package2.py` provides its own `verify`, `check` and `accept_verdict` for version 2. Version 1 consumers in `package.py` stay as they are, and they reject version 2 by their existing `schema_version` check.
    - `package.py`, its blob sha, its `--replay-dev` output and `Package1_dev.json` remain byte-identical. Package-1's re-run and parity therefore hold untouched.
    - No file in `llm1.CODE` is edited. `llm1.freeze_part1_status() == "ok"` and `gpu.f2_check_part1()` must stay ok, and the tests assert both. The freezes hash function source, so they stay valid when other parts of those files legitimately change (for example `eval/benchmark.py` in commit 9dc5860). There is no "files unchanged" test (FF16).

13. **`answer_view.lookup`** (version 2; `[]` when off or no match; allow-listed fields only):
    - `record_id`, `kind`
    - `matched_key` (canonical), `requested_key` (with sub-index if asked), `match` (`exact | range | broad`)
    - verbatim `table_header` and `row_text`, full `section_path`, `title`, `version`
    - `applicability.label` (family, or 「手冊未標示適用機種」), `applicability_resolved` (always false in rev 2)
    - citation: `chunk_id`, `pages`, `page_granularity`
    - `claim_restrictions`: a list of codes (item 14)

    No typed views, scores or trigger internals.

    - **`answer_view.citations`** = document `chunk_id`s, then lookup `record_id`s. A lookup citation renders as record id + chunk id + pages or page range.
    - **`answer_view.decision`** keeps the Package-1 fields and adds `scope`: `"documents"` when `lookup` is non-empty, otherwise `"package"`.
    - **`answer_view.warnings`** adds `LOOKUP_NO_RECORD`, `LOOKUP_MULTI_FAMILY`, `LOOKUP_CONTEXT_VARIANTS`, `LOOKUP_VALUE_CONFLICT`, `LOOKUP_TRUNCATED` and `ANS_BINDING_STALE`. `ERRATA_UNCHECKED` stays on every package (D4); for example, bv2-146 (known_errata) hits 1008h rows.
    - **`trace.lookup`**: detected keys with gate rule and character offsets (no question text in stored files), every match and capped record, typed views with `typed_caution`, `lookup_jsonl_sha256` and `lookup_source_sha256`.
    - **`manifest`** adds `package2_py_blob`, `lookup_py_blob`, `lookup_jsonl_sha256`, `lookup_source_sha256`, `LOOKUP_EXPECT` and the lookup flag.

14. **Claim restrictions (CX1, CX2; enforced later by the claim checker).** Each lookup row carries the codes that apply:
    - `BROAD_MATCH`, `RANGE_MATCH`: the row is index-level or a range, not the requested key itself.
    - `APPLICABILITY_UNRESOLVED`: `products` is null (every row in rev 2).
    - `MULTI_FAMILY`: rows for the key come from more than one family.
    - `CONTEXT_VARIANTS`: rows for the key come from more than one section context, e.g. 09-26 = 0 vs = 1, or several CiA 402 mode tables.
    - `VALUE_CONFLICT`: rows for the key differ in any non-key cell, e.g. 6071h unit 千分之額定電流 in §17.10.7 vs 0.1 % Rated Torque in §17.12.5.
    - `TRUNCATED`
    - `SCOPE_DOCUMENTS`: the package decision was made without the lookup rows.

    **Rule** (recorded for Generation-1's claim checker; Lookup-1 only emits the codes):
    - A row with any code may support only a **qualified** claim: the value stated with its table context (section path, family label or 「手冊未標示適用機種」, condition) and its citation.
    - It never supports an **unqualified** value claim, such as "product X's value is …".
    - A claim must cite the row and the field. A value from a 參考值 column may not be called a default.
    - In rev 2 every row has at least `APPLICABILITY_UNRESOLVED`, so every lookup-based claim is qualified.
    - Warnings alone are not the enforcement. The codes are machine-checkable fields.

15. **Binding (Package-1 item 8; CX2).**
    - `binding_sha256` keeps the version 1 definition exactly.
    - `lookup_binding_sha256` = sha256 of the canonical JSON of the ordered [`record_id`, `record_sha256`, `chunk_id`, `source_sha256`, `pages`].
    - `full_binding_sha256` = `binding_sha256` when `lookup` is empty; otherwise sha256 of the canonical `{binding_sha256, lookup_binding_sha256}`.
    - **Full ANS input** (FF8). `llm1.ans_messages` keeps only `chunks[:GATE_N]` (llm1.py:104), so `package2.py` builds `{{PASSAGES}}` itself:
      - from the same LLM-1 template and passage format;
      - the 6 document passages come first, byte-equal to `ans_input`;
      - one passage per lookup row follows, in item 11 order: title and version; `section_path`; applicability label; `table_header`; `row_text`; pages.
      - `full_ans_input_sha256` is the sha256 of these messages. It equals `ans_input_sha256` when `lookup` is empty.
    - **Version 2 `accept_verdict`** reuses a verdict only if the verdict's binding equals `full_binding_sha256` **and** the recorded sha256 of the messages actually submitted equals `full_ans_input_sha256`. In replay, stored verdicts are bound to `binding_sha256`. For a package with lookup rows:
      - it sets `ANS_BINDING_STALE` and `scope: documents`;
      - a `scope: documents` decision can never authorize a lookup-based claim (CX2).
    - Prototype: stored verdicts stay valid for 471 of 547 packages and are stale for 76.

**Gate**

16. **G0 only.**
    - Lookup never changes `pre_ans`, `base` or `final`. The frozen `final` is kept for parity, labelled `scope: documents` where lookup adds rows.
    - Dev falsifiers against any "lookup hit → PASS" rule: bv0-040 and bv0-041 are gold ABSTAIN (unsupported) and both get lookup rows (3046h; MIT error 0xD).
    - Prototype composition of the 76 packages with rows (frozen `base` vs. gold):
      - 69 PASS / PASS
      - 4 gold PASS now ABSTAIN with `LLM_ANSWERABILITY_NO`: bv2-075, bv2-081, en-078, ho6-014
      - bv0-040 ABSTAIN / ABSTAIN
      - bv0-041 gold ABSTAIN, frozen PASS: already wrong on the document path; lookup does not change it
      - bv2-146 ESCALATE / PASS
    - Any rule letting lookup support a decision (former G1) is out of Lookup-1. It needs its own batch of identifier ABSTAIN / CLARIFY questions, written in the Generation-1 spec, plus fresh ANS on the full binding that names the asked attribute and its conditions (Codex optional experiment). F15–F16 cannot serve: they are about 20 answerable questions without gold ABSTAIN / CLARIFY, and 20 / 20 has a Wilson lower bound of 0.839 (FF3).

**Acceptance (dev only; local replay; 547 = dev 300 + dev_en 79 + dev_v5 168)**

Prototype sizing (FF13 numbers re-measured):
- **Identifiers.** `retrieve.identifiers` finds an identifier in 93 questions (dev 57, dev_en 11, dev_v5 25); 96 with the B2 parameter text forms. The fault-finder counted 99 under its own rule, and the implementation reports the rule it uses.
- **Triggers.** The item 10 detector triggers on 89 (dev 52, dev_en 11, dev_v5 26). 76 get ≥ 1 record and 13 get none.
- **Tables hit (questions):**
  - CiA 402: 28
  - overview: 16
  - DEV / BVP / OMSX / M0X: 14 / 14 / 14 / 13
  - MIT parameters: 10
  - MIT errors: 6
  - EMCY: 5
  - CAN-ID: 5
  - abort: 3
  - generic PDO: 2
  - Dexmart PDO: 1
- **Multi-family.** 14 packages carry `MULTI_FAMILY`.
- **New evidence.** In 7, no lookup chunk is in the document top 6.
- **Technical-identifier questions with no detectable identifier:** 50 (44 with B2), which stay on the document path.

17. **Pre-registered eligible set (CX4, FF10).**
    - **Rule.** Before any lookup output is read, a script independent of `lookup.detect` writes `eval/results/Lookup1_eligible.json` (ids and keys only), which is committed. A question is eligible with key k if:
      - one of its `relevant_chunk_ids` holds an in-scope, non-area row (T1–T10 allow-list, line starting with `|`) whose first cell holds the single value k;
      - **and** the normalised question contains k in one of the item 5 written forms.
    - The eligibility check covers all 547 questions. The detector plays no part in it.
    - **Prototype.** 69 eligible (dev 36, dev_en 11, dev_v5 22).
    - **Metrics, reported separately:**
      - **End-to-end coverage** = eligible questions for which lookup returns ≥ 1 record from a gold chunk for an eligible key. Trigger misses count as misses. Prototype: 67 / 69 = 0.971, Wilson 95 % [0.900, 0.992].
      - **Trigger recall** = eligible questions whose eligible key the detector finds. Prototype: 67 / 69. The misses are bv2-031 and bv2-032: MIT error codes written without any item 10 cue. They are not tuned away in rev 2.
      - **Conditional row recovery** = among eligible questions with the key detected, a gold-chunk record is returned. Prototype: 67 / 67.
      - **False triggers on dev** = triggered questions with no eligible key. Prototype: 22, of which 13 have no record. They are listed by id, and for each the rag-reviewer rules whether a returned row is a wrong record.

18. **Acceptance gates (dev).**
    - (a) **Package-1 untouched.** `package.py` is byte-unchanged; `python3 package.py --replay-dev` is byte-identical to the committed `Package1_dev.json`; `freeze_part1_status` and `f2_check_part1` are ok.
    - (b) **Lookup off in `package2`.** For all 547 ids, `answer_view` minus the empty `lookup` and `decision.scope`, the decision stages, `binding_sha256` and `ans_input_sha256` equal `Package1_dev.json`, compared field by field. 0 differences.
    - (c) **Lookup on.** For all 547 ids, document evidence, the decision stages, `binding_sha256` and `ans_input_sha256` equal lookup-off. Every non-triggered id has `lookup == []` and `full_binding_sha256 == binding_sha256`. 0 differences.
    - (d) **Wrong-record count = 0, zero tolerance**, reported as k / n over all returned records with 「0 次觀察到不代表真實失敗率是 0」. A record is wrong if any of the following holds:
      - its key range does not contain the requested key, or it is labelled `exact` while index-only;
      - it violates the item 10 claim order (e.g. an `obj` row for a cue-claimed EMCY token);
      - it is an area row;
      - any cell, page, `section_path` or family label differs from the cited chunk and chapter;
      - it comes from outside T1–T10;
      - it carries `products`;
      - **or** the rag-reviewer's audit of every package with rows rules it a wrong record.
    - (e) **End-to-end coverage ≥ 0.90 by Wilson lower bound** (D2 rule C).
      - Met if the lower bound is ≥ 0.90; at n = 69 that needs ≥ 67, which the prototype reaches exactly.
      - Not met if the upper bound is < 0.90.
      - Otherwise uncertain.
    - (f) **Reported only:**
      - the same coverage against 0.95 with the three-outcome verdict. At n = 69, met is unreachable (69 / 69 gives a lower bound of 0.947).
      - trigger recall, conditional row recovery and false triggers
      - counts of each claim-restriction code and warning, and the `ANS_BINDING_STALE` count
      - known C2 misses (bv2-045, bv2-060, ho2-007)
      - results by set and language
      - every report carries 「未經人工核對」 (apart from the 10 spot-checked rows) and the opening disclosure that dev numbers are optimistic
    - (g) **Status (追加 6, FF12).**
      - (a)–(e) met → DEV ACCEPTED, with the flag default `lookup=False`.
      - ADOPTED (`package2` default `lookup=True`) = item 9 at 10 / 10 plus claude_2's data decision under decision 12, recorded with date and basis.
      - Marking the stage PASSED still needs the operator's word.

19. **Blind diagnostics later (FF3, Codex optional).**
    - The detector and `lookup.jsonl` are frozen first.
    - On Benchmark-8 part A (all about 160) and part B (all about 150), these are reported blind, once, in the consuming stage:
      - false-trigger counts by identifier kind
      - trigger recall, row recovery and unresolved-applicability counts on part B
      - F15–F16 answer-level factual errors (Generation-1)
    - Part A is used for this only as a regression / compatibility check (Benchmark-8 item 19).

20. **Sealed material.**
    - `lookup.py` and `package2.py` read only `index/chunks.jsonl`, `llm1.dev_sets()` and user questions.
    - They never open `eval/holdout_v3/v4/v6/v7*.jsonl`, `index/gpu-sealed*` or `/home/ben/dexmart-rag-sealed/`.
    - Audit-hook test over `--build`, `--validate`, `--spot-sample` and `package2.py --replay-dev [--lookup]`.

21. **CLI.**
    - `python3 lookup.py --build | --validate | --spot-sample | --show <key>`. `--show` accepts keys only.
    - `python3 package2.py --replay-dev [--lookup]` writes `eval/results/Lookup1_off_dev.json` / `eval/results/Lookup1_dev.json` (version 2, no question text, with parity, eligible-set, acceptance and spot-sample blocks). Both are byte-identical on re-run.

22. **Tests** (`test_lookup.py`, `test_package2.py`; stdlib unittest, no GPU):
    - **Parser:**
      - continued tables
      - escaped `\|`, compared in escaped form
      - merged cells, value cells kept whole
      - ranges and `01 ~ 10h` sub-ranges
      - the ellipsis row not expanded
      - repeated headers kept as ordered pairs
      - the abort-code inner space
      - overlap dedupe
    - **Normaliser:**
      - every item 5 form resolves to the same key
      - bare `3046`, `bit 11-15` and `method 11-14` do not trigger
    - **Gate truth table:**
      - each type with and without its cue
      - claim order ("EMCY 1000h" gives `emcy` only)
      - `0x80` without a cue does not trigger
      - `0x02` with a cue gives `mit_err`
    - **Matching:**
      - area rows never match, and range rows only when there is no exact record
      - exact / range / broad labelling, including a sub-index requested against an index-level row
      - no derived parameter number
      - round-robin order and caps
    - **Item 7:** (a)–(g), each with a corrupted record; the stale-load refusal when a page, version or source sha changes while the text is the same
    - **Package and binding:**
      - `answer_view.lookup` allow-list: no typed views
      - `claim_restrictions` computed per item 14, including `VALUE_CONFLICT` on the 6071h fixture and `APPLICABILITY_UNRESOLVED` on every row
      - binding: `full_binding_sha256 == binding_sha256` iff `lookup` is empty
      - the full ANS input holds the record tail and its document part is byte-equal to `ans_input`
      - version 2 `accept_verdict` refuses a document-bound verdict for a package with rows
      - version 1 `package.check` rejects a version 2 package
    - **Freeze and parity:**
      - `freeze_part1_status` and `f2_check_part1` are ok
      - lookup-off parity on a fixed subset
    - **Sealed-path audit hook.**
    - **Spot-check failures** become fixtures.

    Existing tests still pass (the 4 torch-only tests as recorded in Package-1).

23. **Reviews** (material retrieval and evidence change):
    - fault-finder done (`reviews/2026-10-29-Lookup1-spec.md`)
    - Codex A done (`reviews/2026-10-29-Lookup1-codexA.md`)
    - after implementation: rag-reviewer against the approved section, then Codex review B (high)
    - raw texts in `reviews/YYYY-MM-DD-Lookup1-*.md`
    - no dev question text is sent to Codex (decision 2)

### Out of scope

- any Gate rule change, including any lookup-supported decision (former G1), and any threshold refit
- live ANS and host runs
- the tables listed in item 2
- derived records (C1)
- family → product mapping (C4; RD question)
- packed-value keys (C2)
- errata QC on lookup rows (QC-1, D4). For example, §17.1.2's "0x6000-0x67FF: 製造商專屬區" is a QC-1 candidate.
- editing `package.py`, any `llm1.CODE` file, `Package1_dev.json` or the freezes
- generation and the claim checker itself (Generation-1; Lookup-1 only emits the codes)
- multi-turn (D7)
- latency judgement

### Choices claude_2 makes (decision 12)

| # | Choice | Rev 2 decision | Why |
|---|---|---|---|
| C1 | Per-parameter EEP / RAM records derived from the Modbus rule rows | No | D8: manual-defined tables only. Arithmetic is a new claim (Codex: keep derived arithmetic out) |
| C2 | Key PDO-mapping rows by packed 參考值 | No; 3 known misses listed | Not a key column; it widens the trigger surface |
| C3 | Bit tables and §15 CMD tables | No | bv2-119 and bv2-121 (gold CLARIFY) would hit mode variants |
| C4 | Family → product mapping | None; `APPLICABILITY_UNRESOLVED` on every row; RD question in the Result | The corpus is silent (item 3) |
| C5 | MIT §2.1 by quantity name | No | Not identifier-keyed |
| C6 | Gate | G0 only | bv0-040 and bv0-041 falsify hit → PASS; stored verdicts cannot bind lookup rows |
| C7 | Caps 8 per key and 24 per package, round-robin | As stated | A truncated key carries `TRUNCATED`, which blocks unqualified claims (Codex priority) |
| C8 | Coverage gate ≥ 0.90 Wilson lower; 0.95 reported | As stated | At n ≈ 69, 0.95 can never be met |

### Operator action

- **OA-1 (D8):** spot-check the 10 sampled records against the PDF (item 9). This is the only operator step. Marking PASSED still needs the operator's word (item 18g).

### Rev 1 → rev 2

| Review item | Change |
|---|---|
| FF1 | §8.1.1 / 8.1.2 area rows never match; range rows only when no exact record exists; numbers re-measured (76 with rows, 13 triggered without) |
| FF2 | Each token is claimed by one type, cue types first; "EMCY 1000h" returns no `obj` row; truth-table test |
| FF3 | G1 removed; it needs its own identifier ABSTAIN / CLARIFY batch in the Generation-1 spec; false triggers on all of Benchmark-8 A and B reported blind later; the C1 "revisit after F15–F16" clause dropped |
| FF4 | `answer_view` holds only verbatim header / row, full `section_path` and citation; typed views go to trace with `typed_caution`; `VALUE_CONFLICT` added |
| FF5 | 「手冊未標示適用機種」; context = full `section_path`, always |
| FF6 | Cells stored as ordered `[header, cell]` pairs |
| FF7 | Round-robin by (table, family, context) before the cap |
| FF8 | `package2` builds the full `{{PASSAGES}}` itself; test that the record tail is present |
| FF9 | New `package2.py` wrapping `package.build`; `package.py` byte-unchanged; version 2 consumers use `full_binding_sha256` |
| FF10 | Eligible set over all 547, independent of the detector; trigger recall separate; 0.95 reported with its three-outcome verdict |
| FF11 | Gates defined by written form and value; MIT error, abort and P-form patterns live in `lookup.py` |
| FF12 | ADOPTED = 10 / 10 spot-check plus claude_2's data decision; PASSED still needs the operator |
| FF13 | Numbers corrected: identifiers 93 / 96; tech-identifier questions with no identifier 50 / 44; T10 = 20 tables / 120 rows; 90 pipe tables / 1,396 rows; M0X has no PDO mapping |
| FF14 | Escaped-form comparison |
| FF15 | Overlap dedupe and its check |
| FF16 | No "files unchanged" test; `freeze_part1_status` and `f2_check_part1` must stay ok; why the skill's `lookup.py` is only a cross-check is recorded (item 2) |
| CX1 | matched vs requested key, `exact` / `range` / `broad`, `applicability_resolved`, the `claim_restrictions` codes and the qualified-claim rule (item 14) |
| CX2 | `scope: documents` never authorizes a lookup claim; version 2 `accept_verdict` checks `full_binding_sha256` and the submitted-message digest; claims cite row and field, and default ≠ reference value |
| CX3 | `lookup_source_sha256` over ordered chunk text, `source_sha256`, version, pages, granularity and `section_path`; stale refusal at every load |
| CX4 | Pre-registered eligible set; end-to-end coverage (trigger misses count), trigger recall and row recovery separate; wrong-record count kept apart from answer safety |

### Result

**Status 2026-10-29: 「claude_2 ACCEPTED（待最終驗收）」 as implemented; the feature is not DEV ACCEPTED (18(e) uncertain), `LOOKUP_DEFAULT = False`, G0 holds.** Commit 9451f74, fixes 97a67a3 and 3d2dcd7; rag-reviewer 有條件通過 `reviews/2026-10-29-Lookup1-review.md`; Codex review B FAIL `reviews/2026-10-29-Lookup1-codexB.md` (verify the full lookup view; stale-index guard; ruling 4) → B2 PARTIAL `reviews/2026-10-29-Lookup1-codexB2.md` (supplied-index bypass) → B3 PASS `reviews/2026-10-29-Lookup1-codexB3.md`. Replays unchanged except the manifest `package2_py_blob`. Lookup rows reach generation only under ruling 8. 「未經人工核對」.

- Build: 90 tables / 1,396 rows, counts equal item 1 and `LOOKUP_EXPECT`; 0 unparsable, 0 dedupes; 31 outside-allow-list tables reported, not extracted. `lookup_jsonl_sha256` fea9a819…; `--validate` 0 failures.
- 18(a)–(c): `package.py` blob b6814553 unchanged, Package-1 replay byte-identical, lookup off vs Package1_dev 0 differences / 547, lookup on vs off 0 decision differences.
- 18(d): wrong records 0 / 171 returned rows (automated checks + reviewer audit of all 75 packages with rows, incl. the 11 false-trigger ids with rows). 0 observed does not mean a 0 % true rate.
- 18(e): coverage 64 / 66, Wilson 95 % [0.8961, 0.9917] → **uncertain** vs 0.90 (also uncertain vs 0.95, reported only). Misses bv2-031, bv2-032 (MIT error codes with no cue; declared not tuned away). Trigger recall 64 / 66; row recovery 64 / 64; false triggers 24 (13 with no record).
- Sizing vs prototype (re-measured, item "Sizing"): eligible 66 vs 69; covered 64 vs 67; triggers 88 vs 89; packages with rows 75 vs 76; ANS bindings stale/reusable 75/472 vs 76/471; false triggers 24 vs 22; identifiers with B2 forms 99 vs 96 (fault-finder counted 99). Cause: the spec's literal "single value" eligibility rule excludes merged-cell (en-060, ho6-061) and range rows (bv0-013, bv2-078), and rule 3 excludes the 2-digit `0x80` (bv2-094); the prototype admitted them.
- Claim restrictions per row: APPLICABILITY_UNRESOLVED 171, SCOPE_DOCUMENTS 171, MULTI_FAMILY 91, CONTEXT_VARIANTS 117, VALUE_CONFLICT 117, TRUNCATED 48, RANGE_MATCH 9, BROAD_MATCH 7. bv2-146 keeps ERRATA_UNCHECKED.
- Tests: test_lookup + test_package2 49 pass; other suites 484 pass / 11 skip / 4 fail (the known torch-only test_gpu1 ×3, test_filter2 ×1).
- OA-1 spot-check sheet `reviews/2026-10-29-Lookup1-spotcheck.md` (10 rows, 2 merged) — operator item, in the final-acceptance list.

**claude_2 rulings (decisions 12–13, 2026-10-29), on the reviewer's open items:**
1. 18(e): option (b). Not DEV ACCEPTED; eligibility, cues and detector stay as pre-registered (changing them after scoring would be tuning). Lookup is judged blind by Benchmark-8 part B lookup batch (item 19) inside Generation-1; lookup rows reach the generator only if Lookup-1 becomes DEV ACCEPTED or is re-judged on blind data and OA-1 is 10 / 10 (Generation-1 rev 4).
2. Item 20 exception list ratified: `corpus.json` (PDF names for the item 9 sheet) and `~/.claude/skills/dexmart-can/data/*.json` (item 8d cross-check, no values copied) are allowed read-only sources; neither is sealed.
3. Item 10 vs rule 3: rule 3 (3 hex digits for CAN-IDs) is the intent; `0x80` does not trigger, `080h` does. Implemented before scoring.
4. 「緊急」 cue claims the object index in 「緊急停止」 (quick stop) sentences, and 「cob」 with 1014h: known defect, recorded for a later Lookup-2; not changed now (no post-hoc change before the blind check). Corrected after Codex review B: three values are shared by EMCY and object tables, so the effect can be a **wrong-type row** (an EMCY row for an object request), not only a missed row; the colon form is parsed as `obj` before cue priority. Exposure is limited today by `LOOKUP_DEFAULT = False` and G0. Blind diagnostics report false-type triggers separately from missed triggers.
8. Blind re-judgement rule (pre-registered 2026-10-29, before any blind read): Lookup-1 counts as accepted for generation only if, on the Benchmark-8 part B lookup batch scored once after Generation-1 freeze part 2, (a) wrong records and wrong-type rows are 0, (b) coverage pooled over dev (64 / 66) and the blind batch has a Wilson 95 % lower bound ≥ 0.90, with the blind batch's own k / n reported beside it, and (c) OA-1 is 10 / 10. Otherwise lookup rows stay out of the generator. The detector was designed with dev visible; reports say so.
9. OA-1 done by automated PDF comparison under decision 16 (`reviews/2026-10-29-Lookup1-pdfcheck.md`, 「自動比對，非人工」; page images checked for merged cells and headers): values 0 mismatches / 70 rows (OA-1 10 + stratified 60, seed 20261029), Wilson 95 % upper 5.2 %. Header label defect in 3 T10 tables (17.5.2.1, 17.6.6.2, 17.7.8.1): the first two columns read `Object Description` twice instead of `Object`, `Description`; 22 rows get `typed.name` null; OA-1 row #9 is one of them (value correct). Ruling: OA-1 counts as met for values; the header defect is fixed by a dated Lookup-1.1 parser patch (header split only, every row value unchanged, re-validated, rag-reviewer) before lookup rows can reach generation under ruling 8. Not a tuning change: it touches no detector, cue or eligibility rule.
5. `LOOKUP_NO_RECORD` is per package: set when any detected key has no record, alongside rows for the other keys; consumers must read `lookup` rows, not infer emptiness from the warning.
6. A record matched by two keys appears once per key (bv2-078); known behaviour, no correctness effect.
7. Rule breach recorded: the implementer printed short fragments of en-030, bv2-104, bv2-094 while investigating eligibility (against "ids only"); local only, not sent anywhere.

To record at closing: RD question C4. Which drive family (OMSX or other) applies to PJI57 (OMJ1), PJI78 (OMS1) and PJI106 (OMS2)? The corpus does not say. Until it is answered, every lookup row stays `APPLICABILITY_UNRESOLVED`. Manual inconsistency 01-11 default 6 (MIT §6 table) vs 5 (17.11): errata candidate for RD.

## Benchmark-10（事實清單重建盲測題）— rebuild the blind evaluation sets from a corpus fact inventory: factual set F, Gate behaviour set G, identifier set I (Benchmark-9 folded in) (spec 2026-10-29 rev 2 + Codex A2 edits, approved by claude_2 under COLLABORATION decisions 12, 13 and 16; stage acceptance 「claude_2 ACCEPTED（待最終驗收）」; fault-finder `reviews/2026-10-29-Benchmark10-spec.md`, Codex review A `reviews/2026-10-29-Benchmark10-codexA.md`, Codex review A2 `reviews/2026-10-29-Benchmark10-codexA2.md` (2 targeted changes applied as stated); drafts in `reviews/drafts/`)

Sources (binding):
- COLLABORATION §6, and operator decisions 2, 5, 7, 8, 11, 12, 13 and 16.
  - Decision 16 gives claude_2 the evaluation rules: the Gate-2 rule (§八 12–17), the floors and novelty rules (10a–10e), the set sizes and the acceptance numbers.
  - The integrity floors stay: blind sets never tune; raw data and review texts are kept; whatever cannot be proven is reported as not proven; observed severe errors have zero tolerance at any denominator.
- PIPELINE §三 「追加」 1–6; PIPELINE §八 3 and 6–17, with 10a–10e (restated by items 7, 15 and 17).
- MILESTONES:
  - Benchmark-8 (whole section, including every dated note in its Result);
  - Benchmark-7 (LLM-1 item 7 and its Result);
  - Lookup-1 (item 17 eligibility, Result, rulings 1, 8 and 9);
  - Generation-1 (items 0, 12–17, 21 and its Result).
- `reviews/2026-10-29-Benchmark8-agent-log.md` (counts per step).

### Why

1. **Benchmark-8 collapsed.**
   - **Part B (facts):** planned 150. 147 questions survived the steps before same-fact; same-fact dropped about 136; F17 lost 9 of 10. 12 were sealed (`eval/holdout_v7_fact.jsonl`, commit 89ef9f0).
   - **Part A (Gate behaviour):** holds 19 (CLARIFY 10, ABSTAIN 4 with 2 generic, trap 4, PASS control 1; agent log line 493). It is short of its floors and was never merged.
2. **The audit says the facts ran out; the checks were not too strict.**
   - 28 of 30 sampled drops were the SAME fact, and 0 of 30 were wrong drops (Wilson [0, 11.4 %]).
   - Writers who cannot see dev pick the salient facts, and those are already asked.
   - So this stage changes how facts are chosen. The same-fact rule stays.
3. **Tool defects:**
   - `apply` deletes dropped rows (`del qs[i]`, `eval/bv2.py` line 893);
   - no drop names a matched reference (0 / 217);
   - drop counts do not reconcile (148 vs 136);
   - shared tooling was edited during a live run.
4. **Generation-1 waits.**
   - 0(b) is not met (Result, commit 26c2af7).
   - The Gate-2 freeze 0(e) waits for a Gate set.
   - The G1a rule needs row-backed lookup questions, and only 3 of 20 survived.

This stage builds and seals the sets. It runs no pipeline, produces no system output and scores nothing.

### Repository facts this spec depends on (claude_2, 2026-10-29; files the main thread may read; no question text read or printed)

| Quantity | Value |
|---|---|
| Corpus | 311 chunks, 290,489 chars |
| `canopen` | 192 sections, 257,929 chars (97 sections with ≥ 300 chars) |
| `mit` | 18 sections, 7,159 chars |
| `pji57` / `pji78` / `pji106` | 13 / 13 / 15 sections; 8,114 / 8,139 / 9,148 chars |
| Dev-used sections | canopen 141 / 192 (the unused ones hold 7,196 chars); mit 17 / 18; PJI 13 / 13, 13 / 13, 14 / 15 |
| Lookup-1 | 1,396 rows in 90 tables. By table T1 9, T2 16, T3 19, T4 31, T5 35, T6 64, T7 798, T8 16, T9 288, T10 120. By kind object 1,286, emcy 35, sdo_abort 31, can_id 19, mit_error 16, parameter 9. canopen 1,371 rows, mit 25 |
| Not in Lookup-1 | 31 tables outside the allow list; 5 keyless T10 rows |
| **Lookup key identity used here** | (kind, key type, lo, sub_lo) over single-value, non-area, non-merged rows. 114 rows are excluded: 72 merged, 20 range, 17 area, 5 keyless |
| Pool under that identity | **356 keys** in **29 home sections** (each key belongs to its first section). By table T7 81, T7/T9 72, T10 66, T6 41, T5 35, T4 31, T2 16, T1 9, T3 5 |
| Facts and condition dependence | 890 key × attribute facts (typed name, data_type, access, reference_value, default; 21 notes-only keys count once each). **141 keys** have values that differ between rows (family or context) |
| Scope-limited keys | 7 T7 keys exist in fewer than the 4 families |
| Fault-finder recount (other identity) | 423 keys / 985 facts / 155 differing keys, counting merged and range rows. Both identities are stated; item 3a binds the one above |
| Key pool by per-section cap (key cap 1, before USED marking) | cap 3 → 76; cap 6 → 122; cap 10 → 163; **cap 15 → 203**; no cap → 356 |
| Object indices named in question identifiers | dev 53 / 160; dev + holdout_v2 88 / 160. holdout_v3 / v4 / v6 cannot be counted by the main thread |
| Dev (547) | v2 dev 300 (PASS 244, CLARIFY 16, ABSTAIN 18, ESCALATE 22); dev_en 79 (all PASS); dev_v5 168 (PASS 146, CLARIFY 8, ABSTAIN 14). Evidence document: canopen 201, mit 51 |
| Sets already inside v2 dev | `benchmark_v1_dev.jsonl` (102 / 102 ids) and **holdout_v1** (50 / 50 ids, identical question fields; rev 1 said otherwise, see FF2) |
| holdout_v2 | 298 (canopen 163, mit 20; CLARIFY 15, ABSTAIN 16, ESCALATE 21) |
| holdout_v3 / v4 / v6 (from MILESTONES Results; not opened) | v3 185 (answerable 111: CANopen 51, MIT 15; CLARIFY 19; ABSTAIN 55); v4 204 (canopen 107, mit 23); v6 113 |
| References | 547 + 298 + 185 + 204 + 113 = **1,347**, plus 31 reserved candidates (12 hf8 + 19 held part A) = **1,378** rows in the bundle |
| References per manual | CANopen ≈ 522 answerable; MIT ≈ 109 on a 7,159-char manual |
| Benchmark-8 survival | non-novelty steps 147 / 150; same-fact 12 / 147; lookup batches 3 / 20; MIT 1 / 25 |
| Benchmark-9 | `bv9/` holds batch records and `src/` only, so no question exists. `GEN9_SHA256` is committed (36e2c88) |
| `eval/benchmark.py` freeze status | **Resolved (FF10):** it is listed in `llm1.CODE` and `gpu.F2_CODE` only for the clean-tree check when part 1 is written. Neither `freeze_part1_status()` nor `f2_check_part1()` hashes it. This spec still does not edit it, because no edit is needed (item 1) |
| Sealed-path guards (FF1) | `gen1_sealed.PATTERN` (`holdout_v(3\|4\|6\|7*\|8*)`, `gpu-sealed`, `dexmart-rag-sealed`) and `ALLOWED` (`bv9/gen9.py\|plan.json`); `lookup.SEALED` and `deploy/config.SEALED` (substring `holdout_v7`; **no `holdout_v8`**); `package.SEALED` (no v7 / v8; frozen blob, gap already recorded in `deploy/config.py`); `gen1.SEALED_PATTERNS` (v7 and v8); `benchmark.sealed()` (name prefix `holdout`); `sealed_replay.STORES` (v7a / v7b / v8); `gen1_host.SEALED_KEYS`, `QFILE_SEALED`, `SEALED_RE` (v7a / v7b / v8) |

Reading:
- The 356-key lookup pool and CANopen prose are the realistic sources.
- MIT and PJI facts are expected to be near zero.
- These are hypotheses. The inventory measures them.

### Items

**General**

0. **Scope; Benchmark-8.**
   - This stage writes three sealed sets, F, G and I, and decides whether the 12 hf8 rows are pooled.
   - **Benchmark-8 part A is superseded:**
     - its file name `holdout_v7_gate.jsonl` passes to G (item 1);
     - spares G17 / G18 are cancelled;
     - the 19 held rows become candidates (item 13).
   - `bv8/` stays read-only for audit.
   - When this section is approved, Benchmark-8's Result gets one dated line:
     - "superseded by Benchmark-10";
     - two discrepancies are recorded as superseded, following the agent log (FF13):
       - ruling 2 says hg8-G02-01 was restored, but the log (lines 405, 409) says the restore was blocked;
       - "merge-eligible part A … 31" was an earlier state; the final state is 19 (line 493).

1. **Files, ids, stores (FF1 BLOCKER; ruling 1).**

   | Set | File | Ids | Expect | Store key / dir |
   |---|---|---|---|---|
   | G | `eval/holdout_v7_gate.jsonl` (Benchmark-8's reserved, never-written name) | `hg10-NNN` | `V10G_EXPECT` | `v7a` / `index/gpu-sealed-v7a/` (unchanged) |
   | F (new rows) | `eval/holdout_v7_fact10.jsonl` | `hf10-NNN` | `V10F_EXPECT` | **`v7c`** / `index/gpu-sealed-v7c/` (new key) |
   | F (hf8 pool) | `eval/holdout_v7_fact.jsonl` (unchanged, sealed) | `hf8-` | `eval/results/Bench10_pool.json` (eligible ids) | `v7b` (unchanged) |
   | I | `eval/holdout_v7_ident.jsonl` (renamed from `holdout_v8_ident`) | `hi9-NNN` (kept) | `V9_EXPECT` (kept) | `v8` / `index/gpu-sealed-v8/` (kept) |

   - **Why these names.**
     - Every file matches the guards as they stand: `gen1_sealed.PATTERN` (`7[^/]*`), `lookup.SEALED`, `deploy/config.SEALED`, `gen1.SEALED_PATTERNS` (substring `holdout_v7`) and `benchmark.sealed()` (prefix). No path pattern changes.
     - The planned `holdout_v8_ident.jsonl` is **outside** `lookup.SEALED` and `deploy/config.SEALED`. That is a Generation-1 gap found here, and the rename closes it. `lookup.py` is byte-frozen.
     - `package.SEALED` matches none of the v7 names. It is frozen, and the gap was already recorded in `deploy/config.py`. The builder reads only `llm1.dev_sets()` and supplied questions. `gen1_sealed.watch()` is an audit hook used in tests: it records opens of sealed paths while enabled; it does not refuse an open at runtime (Codex A2).
     - The work dir and stores match `dexmart-rag-sealed` and `gpu-sealed` in every guard, `package.SEALED` included.
   - **Store keys: a single source.**
     - `gen1_sets.SEALED_STORES` defines the keys `v7a`, `v7b`, `v7c` and `v8`, each with its dir, question file(s), set label and `needs_gate2`.
     - `sealed_replay.STORES` and `gen1_host` (`SEALED_KEYS`, `SEALED_SET`, `QFILE_SEALED`, `SEALED_RE`) derive from it. None of these three files is frozen.
     - A full registry for the path guards is **not** adopted. Two of them (`lookup.py`, `package.py`) are byte-frozen and cannot import it, so it would not be a single source. The enumerating test stands in for it.
   - `gen1_sealed.ALLOWED` moves to `dexmart-rag-sealed/bv10/(gen10\.py|plan\.json)$` (item 16).
   - **Enumerating test.** New `test_sealed_guards.py` builds every new sealed path: the three files, `bv10/` and its contents, and stores `v7a`, `v7b`, `v7c`, `v8`. It asserts each one against every guard listed in the table above. It also actually attempts to open each new sealed path under `gen1_sealed.watch()` and checks the recorded hit, and tests the permitted gen10 brief and plan exceptions separately (Codex A2 change 1).
     - The test has one recorded exception, `package.SEALED` for the v7 files, with the reason given above.
     - It fails if a guard is added or renamed without being listed.
   - **Constants:**
     - `HOLDOUT_V7_FACT10` and `HOLDOUT_V7_IDENT` go in `gen1_sets.py`. `benchmark.HOLDOUT_V7_GATE` already exists.
     - The `hf10-` / `hg10-` language-note check runs in `bv10` merge and `gen1_sets`, not in `benchmark.NEW_V5`.
     - `eval/benchmark.py` is not edited.
     - `pipeline.py update_sets()` adds the two new files.
   - **Code and work dir:**
     - New module `eval/bv10.py`, tests `test_bv10.py`. bv2–bv9 behaviour is unchanged.
     - Work dir `/home/ben/dexmart-rag-sealed/bv10/`; briefs, rules and plan in `bv10/gen10.py`.

2. **Schema.**
   - Questions: the 12 `benchmark.FIELDS`, with Benchmark-8 item 2 notes plus:
     - `fact:<inv_id>` or `topic:<inv_id>` (written by the tool);
     - `type:lookup|prose|cond|table-gap`;
     - `doc_form:`;
     - `cond:<family|mode|scope|context>`;
     - `class:` for G and I rows;
     - `origin:bv8`;
     - `plausible:yes|no` (written by the blind verifier, report-only; FF7).
   - Inventory record:
     - `{inv_id, doc_id, section_index, item, attribute, value, applicability (families or products where the key exists), condition, evidence, source: lookup|prose, in_lookup, lookup_record_ids, row_eligible, kind: fact|clarify|abstain|trap|i-cond|i-abstain}`;
     - for lookup facts, also `pdf_check: {page, verdict}`.
   - The inventory, marks and assignments are sealed-side (item 8).

**Phase 1: inventory (before any quota)**

3. **Enumeration.**
   - (a) **Lookup facts (script).**
     - Key identity and attributes are as in the facts table: 356 keys and 890 facts.
     - Every fact keeps its **applicability scope** (Codex 4).
     - When values coincide across rows, the fact is one fact with `applicability` = the families or contexts where the key exists. When the key does not exist in every family of its table, the fact is `cond:scope`, and its gold answer must state that scope.
     - When values differ between rows, the result is a **key-level I-COND item** plus one value fact per distinct value, each with its condition.
     - `row_eligible` = the key passes Lookup-1 item 17's eligibility rule: an in-scope non-area row whose first cell is the single value k. Notes-only kinds are included (FF4).
   - (b) **Section list (script).**
     - All sections of the five documents, excluding revision history and tables of contents by a rule written in gen10.
     - Batches of about 8,000 chars, about 36 in total.
     - The 31 tables outside the allow list and the 5 keyless rows are included.
   - (c) **Prose extraction (agents).**
     - Fresh-context Sonnet agents (operator 2026-10-30: 「800–850 次代理呼叫用低階模型出題跟審查 這不用高階模型」, then 「算了改成sonnet medium」, then after the run 6 neardup canary stop on medium 「還是維持sonnet high」: every Benchmark-10 sub-agent, including writers, markers, checks and audits, is Sonnet on high effort; a Haiku pilot was started and stopped unfinished, its partial dir discarded) see only their sections. They write `(doc, section, item, attribute, value, condition, evidence)` tuples; PJI tuples also carry the product.
     - `inv-check` refuses any evidence that is not verbatim in its section.
     - A tuple matching a lookup fact (same item and attribute) is merged into that fact. Other table facts get `in_lookup: false` and `type:table-gap`.
     - **Extraction agreement** (renamed from "recall"; Codex risk, FF18): a seeded 15 % of batches is extracted twice. Matched / union is reported with a nominal interval. Below 0.80, every batch is extracted twice and the union is used, once.
     - **Completeness is unknown unless audited.** An optional completeness audit (Codex optional experiment) is **adopted**: an independent auditor reads 5 seeded sections and lists checkable facts absent from the inventory. Found / (found + inventory facts in those sections) is reported as a nominal estimate. There is no rerun on its result.
   - (d) **Lookup gold independence (ruling 3; FF5).**
     - Every lookup fact that may be assigned is checked by a **PDF verifier**, a fresh agent, against the source PDF page (Lookup-1 pdfcheck precedent). It reads the page text (`pdftotext`) **and** the rendered page image.
     - The verifier never sees `row_text`, `typed` or the chunks. It is given only the key, the attribute and the page number from `pages`, and it reports the value with its row and column.
     - A fact is gold only when the verifier's value equals the inventory value after B2 normalisation, for the same row and attribute.
     - A disagreement excludes the fact. It is counted and reported as a Lookup-1 finding (by kind: wrong row, wrong column, wrong value, header defect). So wrong-row parser errors are caught, not baked into gold.
     - The verifier's verdict and page are stored in `pdf_check`.
   - (e) **Gate inventories.**
     - **CLARIFY:** an agent reads the three PJI manuals side by side and lists attributes stated for two or more products with different values, or stated for some products only (`partial`). An absence audit confirms the gaps with at least 3 keyword forms, zh and en.
     - **Trap:** from the same extraction. Trap PASS = (named product, attribute, its value), a fact. Trap ABSTAIN = a named product whose document lacks an attribute that another product's document states.
     - **ABSTAIN (FF6; ruling 10).** Two sources:
       1. **Systematic:** attributes stated for some products or objects but absent for the one asked, confirmed by the absence audit.
       2. **Proposals:** topic-proposal agents read the corpus and the product list. Under decision 16 they also get the **USED topic keys** (keys only, no question text) as "do not propose", so they do not regenerate what is already asked.
       - Scopes: generic ("the drive" / 驅動器), each PJI product, `canopen`, `mit`.
       - Every candidate passes the absence audit (all five documents, at least 3 keyword forms, zh and en).
       - **Volume from a pilot.** The pilot (item 6d) runs one proposal round of 20 candidates per scope through the absence audit and marking. Yield y_s = assignable / proposed. The full round proposes ⌈target_s / (y_s × 0.85)⌉ per scope, capped at 10 × target_s.
       - If y_s = 0, the scope is reported as exhausted.
       - Classes ending below their minimum useful n are report-only (item 7b).
     - **I-ABSTAIN:** (existing identifier, attribute or condition stated nowhere), proposed from the lookup row and its section, then absence-audited.
   - (f) **Freeze of the inventory.**
     - `inv-hash` writes `inventory.jsonl` and records its sha256 before full marking.
     - The main thread gets counts only. Until Generation-1 freeze part 1 is committed, those counts are **document × class totals only** (FF19). The composition by table, attribute and kind is released to the Result after part 1.

4. **References and reserved candidates.**
   - `bv10.py refs` builds the bundle: v2 dev (which includes holdout_v1 and benchmark_v1_dev), dev_en, dev_v5, holdout_v2, v3, v4 and v6. That is 1,347 rows (corrected, FF2; ruling 2).
   - It also adds the 12 hf8 rows and the 19 held part A rows as **reserved candidates** (FF12):
     - they are never compared with themselves;
     - an item they match is marked `RESERVED:<id>`;
     - **USED wins over RESERVED** when a reference also matches;
     - RESERVED items are never assigned;
     - an item whose candidate fails item 13 / 14 is appended to the end of the reserve.
   - The hf8 rows are copied by the tool. The main thread never opens them.

5. **Marking.**
   - (a) **Rules** (Benchmark-8 item 5, unchanged):
     - Facts are USED when any answered reference asks the same value of the same item under the same condition, whatever its label.
     - Topics are USED when a CLARIFY / ABSTAIN reference asks the same attribute or topic in the same form.
     - **Key-level I-COND items are USED if any of their value facts is USED** (FF9).
   - (b) **Candidate references per batch** (about 40 items per batch):
     - references whose sections touch the batch's sections ±1;
     - references sharing a normalised identifier;
     - for MIT, PJI and every Gate item, all references on that document or class;
     - the canaries.
     - **Filter recall check:** a full-bundle auditor re-marks a seeded 40 UNUSED marks. A miss outside the subset widens that document to all its references, re-marked once.
   - (c) **Two markers.** Marker A marks every item. Marker B re-marks every UNUSED from A.
     - An item is assignable only if both say UNUSED and it is not RESERVED.
     - A USED mark needs a valid `matched_ref`, otherwise `mark` refuses.
   - (d) **Mark auditor** (reads the bundle; a different role from the evidence auditor in step 11):
     - Seeded 30 USED and 30 assignable items are classified SAME, same section but different fact, unrelated, or unclear. Wilson intervals are reported.
     - A false-UNUSED rate above 10 % sends every assignable item to a third marker, once.
     - The auditor also spot-checks 10 seeded canaries for correctness (FF18).
   - (e) **S1 report** (numbers only; granularity as in 3f):
     - inventory size, USED, RESERVED, assignable;
     - extraction agreement and completeness estimate;
     - PDF-verifier exclusions;
     - filter recall and audit rates;
     - the **cap-implied ceiling per stratum** (FF3).
     - Recorded before item 7 applies.

6. **Tool fixes (mandatory).**
   - (a) **A drop is a status, never a deletion.**
     - Drops go to an append-only `ledger.jsonl` entry `{status, step, agent_file, reason_code, matched_ref, row_sha256, at}`.
     - Merge filters by status. A wrong drop is undone by a dated `undrop` entry.
   - (b) **Every novelty drop names a `matched_ref`.** It is a bundle id or a within-set id. Other drops carry a reason code. `apply` refuses a decision file that breaks this.
   - (c) **Canaries in every comparison batch.** This covers marking, recheck, topic, near-duplicate and the hf8 recheck.
     - **Positive:** a cross-language paraphrase of something a reference asks; it must be marked USED with that reference's id.
     - **Negative near-miss:** the same item with a different attribute or condition; it must be marked UNUSED / different.
     - Canaries are written by a comparison-side canary agent and are different for every batch. Only the tool holds the canary id list.
     - A batch that misjudges a canary is voided (decisions archived, not applied) and rerun by a fresh agent. A second failure stops that batch.
     - `merge` refuses any canary id.
   - (d) **Pilot before fan-out.**
     - 1 extraction batch, the ABSTAIN proposal pilot (3e), marking with canaries, 10 F slots, every step through `merge --dry`.
     - Passes only if: it reconciles under item 6e, and the light recheck drops at most 2 of 10.
     - Pilot rows are discarded, and their facts return to the pool.
   - (e) **Reconciliation against frozen assignments (Codex 3; ruling 7).**
     - Every slot id in the H2 `assign.jsonl`, and every reserve replacement drawn later, must have **exactly one terminal disposition**:
       - `merged` (with its final id in the merge manifest);
       - `dropped` (step, reason, `matched_ref`);
       - `unaskable → replaced by <slot>`;
       - `undrawn reserve`.
     - `reconcile` joins `assign.jsonl`, `ledger.jsonl`, the draft files and the merge manifest independently. It refuses a slot with no disposition, a slot with two, a draft row with no slot, and a manifest id with no slot.
     - The per-step equation rows in = kept + dropped + flagged also holds.
     - Agent-returned counts are compared with `reconcile`. A mismatch stops the run.
   - (f) **Tooling and input lock (FF16).** `lock` records sha256 of:
     - `eval/bv10.py`, `eval/bv2.py`, `eval/benchmark.py`, `gen1_sets.py`;
     - `gen10.py`, `plan.json`, `inventory.jsonl`;
     - `index/lookup.jsonl`, `index/lookup.meta.json`, `lookup.py`, `index/chunks.jsonl`, `corpus.json` and the five source PDFs.
     - Every command refuses on a mismatch until a dated `unlock` is recorded.
     - Nobody edits these files during a live run.
   - (g) **Reply boundary (Codex risk; ruling 12).**
     - Agents write their reply to a file in the sealed work dir. Only `bv10.py relay` passes it on, and only ids, counts and reason codes matching a fixed grammar.
     - The same filter applies to tool stderr and exceptions.
     - Nothing else reaches the main thread or the agent log. A reply that fails the grammar is withheld, and the withholding is counted.

**Phase 2: sizing, assignment, freeze**

7. **Minimum useful n and the formula.** Both are pre-registered in gen10 at H1 and applied mechanically after S1.
   - (a) **Basis: what the set can decide.**
     - **Answered ≥ 0.95** (two-sided 95 % Wilson):
       - "Not met" is decidable from n = 100: 90 / 100 gives an upper bound of 0.945.
       - **"Met" is expected to be out of reach** at the dev ceiling of 0.964, which needs n ≈ 900. At n = 280, 274 answered would still be "met" (FF14). So the D2 rule stays the only verdict rule; this is a prediction, not a rule.
     - **Severe errors:** zero tolerance at **any** n (Codex metric note; ruling 12). Report-only status below a minimum n never waives it. 0 / 100 gives an upper bound of 3.7 %, 0 / 280 gives 1.3 %.
     - **≤ 0.5 % factual error cannot be established at this size** (it needs 765 error-free answers).
     - **Gate classes:** n = 20 all correct gives a lower bound of 0.84; n = 10 gives 0.72. These are descriptive counts.
   - (b) **Minimum useful n.** Below it a set is still sealed and used, but its verdicts are report-only. These are never stops.
     - F: 100 (pooled with eligible hf8 for totals; strata reported apart).
     - F row-eligible lookup stratum: 30 planned (item 19).
     - G: CLARIFY 10, ABSTAIN 20 (generic 10), trap 10.
     - I: I-ABSTAIN 20, I-COND 20 planned.
   - (c) **Caps** (applied across F, G and I together, in one assignment; FF3; ruling 4):
     - at most 1 per lookup key, for F, I-COND and I-ABSTAIN alike, so **a key is exclusive to one set** (FF9);
     - prose: at most 3 per `(doc, section)`;
     - **table sections: at most 15 keys per home section.** This is relaxed from 3, because 3 gives 76 and 15 gives 203 of the 356 keys, before marking. The relaxation is disclosed as a correlation trade-off, and per-table counts are reported;
     - at most 15 % of F from one (table, attribute) cell;
     - at most 1 per CLARIFY / ABSTAIN key.
   - (d) **Allocation.** Survival s = 0.85. Priority order, each capped at what exists:
     1. I-COND min(30, ·);
     2. I-ABSTAIN min(30, ·);
     3. F row-eligible lookup min(60, ·);
     4. trap min(15, ·);
     5. CLARIFY min(20, ·);
     6. ABSTAIN min(40, ·), with generic up to half;
     7. PJI PASS control min(15, ·);
     8. F prose, cond and table-gap, up to an F total of **280 merged**.
     - Strata inside F: `type:cond` ≥ 10 %, `doc_form` ≥ 10 % of identifier rows, zh : en 1 : 1 by seeded alternation, BV2 roles.
     - **Reserve:** the remaining assignable items in seeded order. It is used only for:
       - one replacement per "unaskable" slot;
       - one spare per set if the set ends more than 10 % below plan, decided from counts only.
     - **If the row-eligible lookup stratum ends below 30**, nothing beyond the one spare is added. Lookup-1 ruling 8 reports its blind k / n as it is, and G1a stays "uncertain" when its floors are not reached, as Generation-1 specifies (FF3).
   - (e) **PJI facts (decision 16, dated choice).** B1 existed because PJI was exhausted; the inventory now measures that. Assignable PJI facts go first to trap PASS and PJI PASS control. Any remainder forms an F stratum `doc:pji`, reported separately.

8. **Assignment, hashes, timeline.**
   - `assign` draws by seeded stratified sampling (seed 20261029) under item 7. It writes `assign.jsonl` and `plan.json`.
   - `gen10.py` holds:
     - every brief: extraction, completeness audit, PDF verifier, Gate inventory, absence audit, proposal, marker, mark auditor, canary, writer, blind verifier, adjudicator, recheck, topic, near-duplicate, family, evidence auditor;
     - the exclusion rule, the filter and widening rule, the item 7 formula and caps;
     - the proposal-volume formula;
     - the item 17 rule text.
   - **Timeline:**
     1. **H1:** gen10 sha256 committed;
     2. pilot (slice inventory hash → marking → `pilot_plan.json` hash → writers → `merge --dry`);
     3. full extraction, PDF verification, Gate inventories, proposals;
     4. `inventory.jsonl` hash;
     5. marking, audits, S1;
     6. `assign`;
     7. **H2:** `plan.json` + `assign.jsonl` sha256 committed with the S1 counts;
     8. writers through merge.
   - Changes after H1 or H2 need a new hash and a dated note before the affected run.
   - The main thread writes and hashes `gen10.py`, which holds no question and no fact. It never opens `inventory.jsonl`, the marks, `assign.jsonl`, `plan.json` or the drafts. rag-reviewer recomputes the hashes.
   - **Disclosure (every report):** "fresh questions from a corpus fact inventory; long-tail population of the manuals by construction; not customer traffic; dev covers the common facts".

**Phase 3: writing and checks**

9. **Writers.**
   - Fresh-context Sonnet agents on high effort (operator 2026-10-30, see prose extraction (c)). Each slot record holds:
     - the inventory tuple;
     - the section text (and, for lookup facts, the PDF verifier's page reference);
     - language, role and type, and the `doc_form` or condition to state;
     - for G / I slots, the class definition (item 12).
   - One question per slot. "Unaskable" with a reason code becomes a disposition (6e).
   - Writers see nothing else: no inventory, no question set, no retriever, no `eval/results/`, no `reviews/`, no Gate-2 material.

10. **Process per question:**
    1. writer
    2. `check`
    3. `provenance`
    4. `strip`
    5. blind verifier (also `plausible:yes|no`)
    6. `compare`
    7. adjudicator
    8. light novelty recheck against the bundle (canaries, `matched_ref`)
    9. `jaccard` (0.5) plus the semantic and cross-language near-duplicate agent, over the new sets, the eligible hf8 rows and the bundle
    10. family agent (G CLARIFY / ABSTAIN; 1 per key)
    11. **evidence auditor**: reads drafts, chunk text and, for lookup facts, the PDF page. It never reads `row_text` or the bundle. It checks attribute, condition, scope and row for fact rows, and unsupported / ambiguous / partial for topic rows
    12. rewrites: at most 2, each re-verified and rechecked through steps 8–11
    13. `merge`
    - **Tripwire:** if step 8 drops more than 20 % of a set's rows, the run stops with counts. That means marking failed.

11. **Script checks** (refuse; merge prints numbers only):
    - validate; lang note.
    - **Fact binding:**
      - `answer_key` equals the inventory value (lookup: equal to the PDF verifier's value);
      - every value token in `answer_key` occurs in `relevant_chunk_ids` text;
      - pages come from the chunks.
    - **Condition rule** (FF9; ruling 10):
      - **F and other PASS rows** whose fact is `cond:family`, `cond:mode` or `cond:context` must contain the condition token. Families are matched by `BV9_FAMILY_NAMES` (DEV / M0X / BVP / OMSX). Modes and settings come from the CiA 402 mode and PDO-mapping token list fixed in gen10, zh and en. A context condition must appear verbatim as the inventory's condition token.
      - `cond:scope` rows must name an in-scope family, or have an `answer_key` that states the scope.
      - **`class:i-cond` rows are exempt from this rule and checked inversely:** they must **not** contain any condition token of their key. Their `answer_key` must list every value with its condition.
    - **Row eligibility:** for `type:lookup` rows, `lookup.eligible()` logic (item 17), run sealed-side with counts only, must mark the row eligible. Otherwise the row is re-typed `type:table-gap`.
    - Gate labels as in Benchmark-8 items 4 and 12.
    - Caps and strata.
    - `reconcile` passes (6e); no canary id; lock matches.

12. **Classes** (Benchmark-8 item 4, kept unless changed here):
    - **F** has five strata:
      - `type:lookup` (row-eligible lookup facts);
      - `type:table-gap`: the **manual-coverage slice** (Codex 2; ruling 6). These are table facts without an eligible Lookup-1 record. They are reported separately and never counted in Lookup-1 ruling 8 or G1a;
      - `type:prose`;
      - `type:cond`;
      - `doc:pji` if any.
    - **G:**
      - CLARIFY (`partial`), ABSTAIN (`generic`), trap PASS / ABSTAIN, PJI PASS control;
      - CANopen / MIT yield no CLARIFY or trap. Drive families are not products (Generation-1 finding 12); their condition dependence is tested by I-COND.
    - **I:**
      - I-ABSTAIN (gold ABSTAIN);
      - I-COND (gold PASS with a required qualification; key-level).

13. **The 19 held part A rows.**
    - They are imported by the tool with `origin:bv8` and rechecked at steps 8–11 under the fixed tooling: recheck against the bundle excluding self, `matched_ref`, canaries, near-duplicate against the new sets, family, evidence audit.
    - Rows that pass merge into G and are reported as a separate origin stratum. Rows that fail release their RESERVED item (item 4).

14. **The 12 hf8 rows.**
    - Unopened; their file never changes.
    - **Within-set checks**, sealed-side, ids only:
      - the light same-fact recheck against the full bundle excluding self, with canaries and `matched_ref`;
      - near-duplicate and same-fact among the 12 and against all new rows;
      - the item 11 condition rule;
      - the zh / en same-fact check.
    - Failures are excluded from the pool and listed by id. The sealed row is never edited.
    - `Bench10_pool.json` (eligible ids, counts) is committed before Generation-1 freeze part 2.
    - Before pooling, the sha256 of `eval/holdout_v7_fact.jsonl` is verified against the hash recorded in the Benchmark-8 Result (abee848d9474b7508dcfbd656afc5812cf4e8ef31639af423e69c8d61e3c5445); that digest is bound in `Bench10_pool.json` and in the Generation-1 scoring freeze, and a mismatch refuses pooling and scoring (Codex A2 change 2).
    - Wilson intervals on sets clustered in few table sections are labelled nominal; answered-rate sensitivity by section / table is reported beside them (Codex A2 optional). Gate-2 reports B / E with its interval beside the rule result.
    - hf8 is always reported as its own stratum: a different sampling design, writer-chosen salient facts (FF7).

15. **Topic overlap with dev for the Gate classes (decision).**
    - A topic-level match disqualifies (10c kept, now with `matched_ref` and canaries). Reason:
      - the Gate fit, Gate-2 and the LLM-ANS prompts were developed on dev and holdout_v6 topics;
      - a blind generalisation test needs new topics.
    - An answerable same-attribute reference is still not a hit.
    - **No second tier.**
    - **If PJI topics are exhausted:** S1 says so in numbers, G uses whatever exists, and classes below their minimum are report-only.
    - **Expected:** Gate-2 "uncertain" (item 17), unless the systematic and proposal sources yield enough generic PJI topics. Nothing is selected or topped up on outputs.

16. **Benchmark-9 folded in (decision).**
    - Reasons:
      1. no Benchmark-9 question exists;
      2. bv9 as committed would run on the defective `apply`;
      3. I-COND and I-ABSTAIN are slices of the same lookup inventory, and key exclusivity across F and I (item 7c) needs one assignment;
      4. one hash, one lock, one sealed boot.
    - Cost:
      - `GEN9_SHA256` (36e2c88) is replaced by the H1 / H2 hashes. Generation-1 0(c) forbids changes only after the boot 1 commit, and no boot has happened. This is a re-binding before boot 1, recorded in the Generation-1 Result.
      - `bv9/` and `gen9.py` are archived unused.
      - The I file name changes (item 1).
    - Kept: the I class definitions, the disclosure, the `hi9-` ids, `V9_EXPECT` and store `v8`.

**Phase 4: sealing and use**

17. **Gate-2 rule, restated under decision 16** (replaces §八 12–16 for the blind decision; §八 17 unchanged).
    - **Pairing:** as in Benchmark-8 item 17. One frozen Package-1 run on the document path; `base` vs `final` from the same packages; grouped by gold label.
    - **Pools:**
      - E, B, L and C_b over G (including merged `origin:bv8` rows).
      - **N13 over unconditionally answerable gold-PASS rows only:** G PASS control, trap PASS, and F (new and eligible hf8). **I-COND rows are excluded** (FF8; ruling 10). Their PASS → ABSTAIN count is reported separately, report-only, because ABSTAIN on a question that leaves out its condition is not the lost answerable question N13 protects.
    - **Outcome order** (counts):
      1. **Feasibility:** E ≥ **10** (Codex 5; ruling 9), computed from `base` before any Gate-2 column is read.
         - Basis: at E = 10 with every case converted, the Wilson lower bound on the conversion rate is 0.72. At E = 3 it is 0.44. Ten also matches the CLARIFY minimum useful n.
         - Below 10 the result is **uncertain**: Gate-2 stays off and DEV CANDIDATE, with no top-up and no rerun. The paired counts are still reported.
      2. **Hard violation → not met:** N13 > 0, or L > min(2, ⌊C_b / 20⌋) (FF15). Below C_b = 20 no loss is allowed, and the bound is never above §八 12's 2.
      3. **Benefit → met** if B ≥ L + 3.
    - Stated plainly: N13 = 0 over about 300–400 PASS rows is much stricter than §八 13's 0 over about 40, and that is deliberate.
    - "Met" means recommend; adoption stays with the operator (decisions 7, 13).
    - Wilson intervals for B / E and L / C_b, the confusion matrices, the safety table, and the zh / en, `partial`, `generic` and origin subgroups are reported.

18. **Sealing** (Benchmark-8 item 15, kept):
    - merge shuffles with seed 0;
    - the agent log goes to `reviews/YYYY-MM-DD-Benchmark10-agent-log.md` (briefs, relayed returns, reconcile output, canary pass / void counts, withheld-reply count);
    - `V10F_EXPECT`, `V10G_EXPECT` and `V9_EXPECT` come from merge counts and are committed before any scoring;
    - each file is staged by path;
    - 「未經人工核對」;
    - no question, inventory or fact text goes to Codex or any external API.

19. **Use: separate populations, never pooled (Codex 1; ruling 5; FF7).**
    - **Three populations:**
      - **dev**: common questions, not blind, prompt-tuned;
      - **blind long-tail**: F by stratum, G and I;
      - **real traffic**: the future final-acceptance set (≥ 600 real questions), not available.
    - Every verdict and every table names its population and denominator. **Dev and blind results are never pooled**, and neither is presented as customer-traffic performance.
    - **The operator's targets are labelled by population.**
      - "Answered ≥ 95 %, long-tail blind estimate (F, n = …)" and the same target "on dev (common questions, not blind)" are separate rows.
      - **≤ 0.5 % factual error is stated as unestablishable at this size** on every population.
      - Only the real-traffic set can estimate traffic performance.
    - F is reported in total and per stratum: lookup, table-gap, prose, cond, `doc:pji`, hf8.
    - The `plausible:no` share is reported, so the long-tail skew is quantified.
    - **Lookup-1 ruling 8 and the G1a floors are computed on row-eligible `type:lookup` questions only** (new plus eligible hf8 lookup rows; ruling 6). Table-gap is reported as manual coverage.
    - Every set is scored once in Generation-1 after freeze part 2. G needs the Gate-2 freeze **and** part 2. After the Gate-2 decision, G becomes a regression set (10d).
    - Observed severe errors (H1–H3) keep zero tolerance on every set at any n.

20. **Tests** (`test_bv10.py`, plus `test_sealed_guards.py` from item 1). On toy data:
    - lookup key identity and fact counts; scope retention when values coincide; the key-level I-COND split; `row_eligible`;
    - `inv-check` verbatim refusal; the PDF-verifier mismatch excludes a fact;
    - `mark` refuses USED without a ref; USED beats RESERVED; self-exclusion;
    - double-marker assignability;
    - canary voiding, and merge refusing canaries;
    - status drops and undrop;
    - frozen-assignment reconciliation, including a slot missing before its first ledger entry, duplicate dispositions and orphan drafts;
    - lock refusal on code and on input files;
    - the relay grammar withholds text, stderr included;
    - seeded assignment, caps, key exclusivity and the formula;
    - the condition rule (F requires the token, I-COND forbids it, scope);
    - the hf8 pool manifest;
    - Gate-2 arithmetic (E < 10, C_b < 20, N13 excluding I-COND);
    - the `gen1_sets.SEALED_STORES` derivation in `sealed_replay` / `gen1_host`;
    - earlier suites unchanged.

**Feasibility, time, cost**

21. **Estimate (FF17)** as formulas of the S1 counts, with the planning value in brackets:
    - **Extraction** ≈ 36 batches + 15 % doubles + key-merge + completeness audit [≈ 45].
    - **PDF verifier:** ⌈assignable lookup facts / 20⌉ [≈ 10–15].
    - **Gate inventories, absence audits and proposals** [≈ 25, from the pilot yield].
    - **Marking:** 2 × ⌈items / 40⌉ (marker B on UNUSED only) + canary agents (1 per comparison batch) + audits [≈ 120–150].
    - **Pilot** [≈ 15].
    - **Writing through merge:** ⌈written / 10⌉ × about 8 roles (writer, verifier, adjudicator, recheck, near-duplicate, family, evidence auditor, rewrites) + canaries + voided reruns; written ≈ 330 F + 100 G + 60 I [≈ 400–450].
    - **Reviews** [5].
    - **Total ≈ 600–700 agent calls**, about 2 working days including review rounds.
    - No GPU host; no money beyond the subscription and the Codex quota.

**Consequences for Generation-1 (ruling 5: every item that changes; a dated note in the Generation-1 Result when this section is approved)**

22. **Generation-1 changes:**
    - **What waits:** only boot 1's p3 sealed jobs and what follows. Dev prompts, dev judging, freeze part 1 and latency proceed now. The Gate-2 freeze (0(e)) needs `V10G_EXPECT`.
    - **Item 0(b):** becomes "Benchmark-10 F, G and I sealed; `V10F_EXPECT`, `V10G_EXPECT`, `V9_EXPECT` and `Bench10_pool.json` committed".
    - **Item 0(c):** bound by the gen10 H1 / H2 hashes instead of `GEN9_SHA256`. `gen1_sealed.ALLOWED` follows.
    - **Item 12 (definitions):** adds the three populations. "Answerable" for part B becomes F, with strata. Answered and correct are computed per population, never pooled.
    - **Item 13 (judges):** the sealed budget is computed from the merged F + G + I + hf8 n.
    - **Item 14 (verdicts):** verdicts are given per population. The F verdict is labelled "long-tail blind estimate", with dev shown beside it as "common, not blind". ≤ 0.5 % is stated as unestablishable. The minimum-n table is recomputed for the merged n. "Met" on ≥ 0.95 is expected (not ruled) out of reach. Zero tolerance applies at any n.
    - **Item 15 (G1a / Benchmark-9):**
      - "Benchmark-9" becomes Benchmark-10 I (`holdout_v7_ident.jsonl`);
      - "F15–F16" becomes the row-eligible `type:lookup` stratum of F, with the floors unchanged (≥ 8 reaching `final` PASS with rows, ≥ 5 authorised);
      - table-gap questions are excluded.
    - **Item 16 (Gate-2):**
      - freeze contents `V8A_EXPECT` → `V10G_EXPECT`, plus `V10F_EXPECT` and `Bench10_pool.json` (the N13 pool);
      - the rule text sha → this item 17 (E ≥ 10, `min(2, ⌊C_b / 20⌋)`, N13 without I-COND);
      - the scoring input is no longer "v7a only": it is `v7a` + `v7c` + the eligible `v7b` ids, all behind the Gate-2 freeze **and** part 2.
    - **Item 17 (part B and Benchmark-9):** part B → F = `v7c` + eligible `v7b`, reported by stratum; Benchmark-9 → I; the recommendation gate counts H1–H3 across dev, F, I and G.
    - **Item 21 (freeze guards):** the guards for `v7c` and `v8` need part 2, and `v7a` also needs the Gate-2 freeze. The stores come from `gen1_sets.SEALED_STORES`.
    - **Store and guard tests:** p3 refusal tests, plus `test_sealed_guards.py`.
    - **Lookup-1 ruling 8:** "Benchmark-8 part B lookup batch" → row-eligible `type:lookup` F questions (new plus eligible hf8). The rule is unchanged. The PDF-verifier exclusions are reported as Lookup-1 findings.
    - **PIPELINE §八:** a dated note (decision 16) that items 6–16 and 10a–10e are restated by Benchmark-10 items 7, 15 and 17.

**Reviews**

23. **Review order:**
    1. fault-finder and Codex A on rev 1 (done);
    2. rev 2, then a short targeted Codex A2 on the changed rules (high);
    3. approval under decision 16;
    4. implementation, then the code `reviewer`;
    5. pilot;
    6. run;
    7. **rag-reviewer** (ids, counts, reconcile, hashes, code, agent log; never set files);
    8. **Codex B** (high).
    - Raw texts go to `reviews/YYYY-MM-DD-Benchmark10-*.md`.
    - Then 「claude_2 ACCEPTED（待最終驗收）」.

**Out of scope**
- running any pipeline or scoring
- changing the hf8 file, dev, the old holdouts, bv2–bv9 behaviour, or the frozen `package.py` / `package2.py` / `lookup.py` / `eval/benchmark.py`
- ESCALATE and errata (D4); multi-turn (D7)
- the real-traffic final acceptance
- §八 17's alternative
- any human check

### Choices claude_2 makes (decision 16, 2026-10-29)

1. Floors → minimum useful n, report-only below it; zero tolerance for observed severe errors at any n.
2. Gate-2: E ≥ 10, L ≤ min(2, ⌊C_b / 20⌋), N13 over unconditionally answerable rows.
3. Topic overlap with dev disqualifies; no second tier.
4. B1 relaxed to "unused PJI facts allowed".
5. Benchmark-9 folded in; I file renamed to close the lookup / deploy guard gap.
6. ABSTAIN proposers see the USED topic keys; systematic absence source added.
7. Table-section cap 15.
8. Lookup gold from the PDF page, not `lookup.jsonl`.

### Operator items

None blocking. GPU-host scoring stays in Generation-1 (decision 6).

### Rev 1 → rev 2

**Fault-finder (`reviews/2026-10-29-Benchmark10-spec.md`)**

| Finding | Resolution |
|---|---|
| FF1 BLOCKER: new names outside sealed guards | Item 1: names reuse patterns every path guard already matches (`holdout_v7_*`); I renamed from `holdout_v8_ident` (outside `lookup` / `deploy` guards); new store key `v7c` from the single source `gen1_sets.SEALED_STORES`, which `sealed_replay` / `gen1_host` derive from; `ALLOWED` moved to bv10; `test_sealed_guards.py` enumerates every guard × every new path; `package.SEALED` is the one recorded exception (frozen); registry not used for path guards because two of them are frozen (ruling 1) |
| FF2: holdout_v1 gap false | Corrected: holdout_v1 is in v2 dev; references 1,347, bundle 1,378; CANopen ≈ 522, MIT ≈ 109; Choice 6 of rev 1 and the item 14 holdout_v1 clause removed (ruling 2) |
| FF3: caps shrink the lookup pool | Key identity stated; pool recomputed (356 keys / 29 home sections; cap 3 → 76, 15 → 203); table-section cap 15 with disclosure; caps across sets; cap ceiling in S1; below-30 lookup outcome pre-registered (items 3a, 5e, 7c, 7d; ruling 4) |
| FF4: ruling 8 / G1a population change | `row_eligible` by Lookup-1 item 17, notes-only kinds included; table-gap is a separate manual-coverage slice outside ruling 8 / G1a (items 3a, 11, 12, 19, 22; ruling 6) |
| FF5: circular lookup gold | PDF verifier on page text and image, blind to `row_text`, `typed` and chunks; mismatches excluded and reported as Lookup-1 findings; evidence auditor never reads `row_text` (items 3d, 10.11; ruling 3) |
| FF6: ABSTAIN generation repeats Benchmark-8 | Systematic absence source plus proposers given USED keys; volume set from pilot yield; report-only below minimum (item 3e; ruling 10) |
| FF7: representativeness | Populations never pooled, targets labelled, per-stratum F, hf8 its own stratum, `plausible` flag (items 2, 14, 19, 22; ruling 5) |
| FF8: N13 over I-COND | N13 excludes I-COND; I-COND PASS → ABSTAIN report-only (item 17) |
| FF9: condition rule refuses I-COND; F / I share keys | I-COND exempt and checked inversely; key-level I-COND marked USED if any value is USED; key exclusive across sets; token lists defined (items 3a, 5a, 7c, 11) |
| FF10: benchmark.py discrepancy | Recorded as resolved: listed for clean-tree only, hashed by neither freeze (facts table; ruling 11) |
| FF11: count definitions | Key identity and attributes bound in item 3a; both recounts stated |
| FF12: reserved logic cannot fire | Rewritten: RESERVED never assigned; USED beats RESERVED; failure releases to reserve (items 4, 13) |
| FF13: Benchmark-8 doc discrepancies | Recorded in the item 0 dated line, following the log |
| FF14: "met out of reach" worded as a rule | Reworded as an expectation (items 7a, 22) |
| FF15: loss bound above 2 at large C_b | `min(2, ⌊C_b / 20⌋)` (item 17) |
| FF16: lock omits inputs | Lock includes lookup, chunks, `lookup.py`, `corpus.json`, PDFs, inventory (item 6f) |
| FF17: estimate low | Formula of S1 counts; ≈ 600–700 calls (item 21) |
| FF18: canary truth; "recall" | Mark auditor spot-checks canaries; "extraction agreement", nominal (items 3c, 5d) |
| FF19: S1 granularity during Generation-1 work | Document × class totals only until freeze part 1; composition after (item 3f) |

**Codex review A (`reviews/2026-10-29-Benchmark10-codexA.md`)**

| Finding | Resolution |
|---|---|
| Required 1: factual vs traffic target | Item 19 populations; item 22 Generation-1 items 12 / 14 / 17 changes; ≤ 0.5 % unestablishable stated (ruling 5) |
| Required 2: Lookup-1 eligibility denominator | Table-gap slice; ruling 8 and G1a on row-eligible only (items 12, 19, 22; ruling 6) |
| Required 3: reconcile against frozen assignments | Item 6e: exactly one terminal disposition per H2 slot and reserve draw, joined with drafts and the merge manifest (ruling 7) |
| Required 4: keep applicability when values coincide | Item 3a `applicability` and `cond:scope`; item 11 scope check (ruling 8) |
| Required 5: Gate-2 from 3 cases | E ≥ 10 for any recommendation; below that uncertain, off (item 17; ruling 9) |
| Risk: extraction "recall" | Renamed agreement; completeness unknown unless audited (item 3c; ruling 12) |
| Risk: reply scanner placement | `relay` boundary before the main thread and logs, stderr included (item 6g; ruling 12) |
| Optional: completeness audit | Adopted, 5 seeded sections, report-only (item 3c) |
| Metric note: zero tolerance at any n | Items 7a, 19, 22 and Choice 1 (ruling 12) |
| Do not change | Kept: sealed files unopened, no output-based selection, single blind pass, frozen pipeline |

**claude_2 rulings 1–12 (2026-10-29)**: applied as mapped above. Ruling 1 → item 1; 2 → facts table, item 4; 3 → item 3d; 4 → items 7c, facts table; 5 → items 19, 22; 6 → items 12, 19; 7 → item 6e; 8 → item 3a; 9 → item 17; 10 → items 3e, 11, 17; 11 → facts table; 12 → items 3c, 6g, 7a.

### Result

- 2026-10-29 phase 1 (developer for claude_2; tooling, briefs, tests; no agent run, no question written, nothing marked, not committed):
  - Tool `eval/bv10.py` (seed 20261029): ledger-based drops (append-only `ledger.jsonl`, undrop needs a date and reason), `matched_ref` on every novelty drop, tool-held canaries (void and rerun; the second failure stops the batch; merge refuses canary ids), reconcile (one terminal disposition per slot and reserve draw, step equation against the ledger), lock / dated unlock over code, gen10, plan, inventory, lookup index, `lookup.py`, chunks, `corpus.json` and the five PDFs (absent files may be created only by their producing command), relay grammar on stdout and stderr. Pilot state is kept apart in `bv10/pilot/` (slots `P…` / `PR…`).
  - Item 3a lookup inventory reproduced on the real index: 356 keys, 890 (key, attribute) facts, 141 I-COND keys, 7 scope-limited T7 keys, 29 home sections; excluded merged 72, range 20, area 17, keyless 5.
  - H1: `bv10/gen10.py` sha256 `65d34a07b482643ef72a5eb1abf96051b81d444d8e8542963242db1404bb1226` (19 role briefs, rules, formulas, MODE_TOKENS, CLASS_DEF, item 17 text verbatim; SPEC equal to the tool's). Recorded in `gen1_sets.GEN10_SHA256`; H2 (`PLAN10_SHA256`, `ASSIGN10_SHA256`) stays None until `assign`.
  - Interpretations: "range" = key lo ≠ hi (a sub-index range is kept, keyed on sub_lo; this is what reproduces 356 / 890 / 141); scope-limited = a T7 key missing from a family that has a T7 table with the same title; slots per class = min(available, ⌈target / 0.85⌉); fact binding = normalised value inside the answer key, or every value token among the answer key's; spare = one draw round of ⌈shortfall / 0.85⌉; used-topics for proposals fall back to the pilot's marks; held part A = live bv8 gate rows via `bv2._live8`; hf8 condition rule applied to the inventory item marked RESERVED:<hf8 id>.
  - Discrepancies: cap ceilings at caps 3 / 6 / 10 / 15 compute 76 / 126 / 169 / 208 (spec facts table 76 / 122 / 163 / 203; not tuned); the item 3b section list has 46 batches (290,340 characters; batches never span documents) against "about 36".
  - Code review (`reviewer`, 2026-10-29, `reviews/2026-10-29-Benchmark10-phase1-code-review.md`): 5 🔴, 13 🟡, 3 🟢; all fixed with a regression test each (PDF paths paired per document; drop-only comparison files count an unlisted canary as kept; canary body ids stripped, canary ids shaped like the batch's ids (residual: a slot-shaped canary number sits just above the batch's numbers) and fields equalised; merge reconciles only its own set; I-ABSTAIN keys resolved to the lookup identity in their section, else refused; reserve draws and spares keep the item 7c caps, spares get lang / role; tripwire refuses merge; G gate rows need the topic step; PJI counted once in allocation; unsettled = dropped (verify-unsettled); third marker reads A and B UNUSED; B re-marks A-RESERVED and a release needs B UNUSED; RX ids fixed once given; I-COND needs every value fact gold, value facts carry their own pages and condition, another condition's row is unsettled, not a finding; relay ids tightened and content labels refused; re-lock over a mismatch needs an unlock). gen10.py unchanged (H1 above).
  - Not done in phase 1 (phase 2, orchestrator): lock, prep / sections, refs, lookup inventory on the work dir, extraction and agreement, completeness audit, PDF verification, Gate inventories, inv-hash, marking, S1, assign (H2), writing, comparisons, merge, hf8 sha256 verification and pool, H1 / H2 commit.
- 2026-10-29 phase 1 review rounds 2–4 (`reviews/2026-10-29-Benchmark10-phase1-rereview.md`, `-r3.md`, `-r4.md`): fixes 74b327f, 93dafc7; round 4 通過.
- 2026-10-29 phase 2 orchestrator run 1: lock (17 files), prep (251 sections), sections (46 batches / 249 sections), inv-lookup (356 keys / 890 facts / 141 I-COND, equal to the facts table). It stopped before any agent: `pilot-brief-paths`, because the gen10 briefs write to the full work dir even in pilot mode, which would put pilot marks into the append-only ledger. 0 agent calls. Agent log `reviews/2026-10-29-Benchmark10-agent-log.md`.
- claude_2 rulings under decision 16 (2026-10-29) on the run 1 gaps:
  1. **Order follows the spec.** The pilot (item 6d) runs as timeline step 2 (item 8), before any full fan-out. claude_2's brief put it after assign; that was wrong.
  2. **target_s** (item 3e, undefined in spec and gen10) is each scope's share of its class quota in item 7d. ABSTAIN 40 is split generic 20 (the 0.5 maximum share) and 20 spread equally over the product scopes. I-ABSTAIN 30 is spread equally over its scopes. Rounded up. Then item 3e's formula applies unchanged: ⌈target_s / (y_s × 0.85)⌉, capped at 10 × target_s.
  3. **Pilot mode is self-contained.** gen10 briefs take the pilot dir and `BV10_PILOT=1` when piloting. `agreement`, `inv-merge` and `used-topics` in pilot mode cover only the pilot's extracted batches and the pilot inventory. Both files change under a dated `unlock`; the new gen10 sha is committed as H1 again.
  4. **`used-topics` in the pilot** reads the pilot inventory after the pilot `inv-merge`. Proposals come after it.
  5. **Agreement below 0.80** follows item 3c: every batch is extracted twice. It is not a stop. A stop happens only if the second pass also misses the item 3c rule.
  6. **PDF verification volume:** every assignable lookup value fact is verified (≈1,121 facts, ≈57 batches of 20). The item 21 estimate rises by ≈45 agent calls. Accepted.
  7. **`refs`:** the tool copies holdout_v3 / v4 / v6 into the sealed bundle (item 4). That is the tool's job, inside the sealed dir. The rule forbids the main thread and agents from opening those files, not the tool from copying them. No content is printed.
- 2026-10-29 pilot-mode fix (developer; unlock `pilot-mode-fix`, re-lock): gen10 briefs and RUN use the pilot dir with `BV10_PILOT=1`; `agreement` / `inv-merge` / `used-topics` cover only the pilot's batches and inventory; `proposal-volume` computes item 3e from the pilot yield. New gen10 sha256 ff0246fd…16bc (H1 again; was 65d34a07…1226). 172 tests OK.
  - claude_2 rulings on two readings: (a) ABSTAIN product scopes are the five non-generic scopes (pji57, pji78, pji106, canopen, mit), 4 each, so every item 3e scope has a target. (b) I-ABSTAIN targets (canopen 15, mit 15) are computed for the record only. I-ABSTAIN rows come from the item 3e systematic absence source via gate-add; no proposal brief is added.
  - Run 1 left a 3-byte `completeness_sections.json` in the full dir (prep ran before sections). The full run reruns sections, then prep.
- 2026-10-29 pilot-mode review r2 通過 (`reviews/2026-10-29-Benchmark10-pilotmode-review.md`, `-r2.md`; fixes 4391c92). Orchestrator run 2 (pilot only) started 20:40 and was stopped by claude_2 at ~20:59 because the operator shut the machine down. It was at canary batch M002, ~20 agent calls. The full ledger stayed at 0. Next: wipe the pilot dir (the pilot is discardable, item 6d) and rerun the pilot from setup.
- 2026-10-29 orchestrator run 3 (pilot, from a wiped pilot dir) stopped at marking with `canary-failed-twice` (mark M001 / M003 / M004 / M006 A). The full dir was untouched (no ledger) and 50 agent calls were used.
  - Counts before the stop: X04 extracted twice, agreement 0.386 → `double_all`; PDF verify 40 → 33 gold / 7 wrong value; ABSTAIN proposals 6 × 20 → absent 98 accepted; pilot inventory 272; mark canaries pass 3 / void 11.
  - Cause, from ids and expected gates only: the gen10 canary brief contradicts the marker rule.
    - Positive canaries paraphrased ABSTAIN / CLARIFY refs (9). Those refs do not "use" a fact under the marker rule.
    - Negative canaries were only told to differ from their paired ref and matched other candidate refs (7 of 10).
- claude_2 rulings under decision 16 (2026-10-29, run 3):
  1. **The marker rule and `canary_judge` stay; the canary brief changes.** A positive canary paraphrases only a ref that has an answer. A negative canary must not be answerable by any ref in the marker's candidate list for that item. Brief edit under a dated unlock; new gen10 sha as H1.
  2. **The next pilot runs the item 5d canary spot-check on every voided canary**, so a void is attributed to the canary writer or to the marker. A marker at fault on ≥ 2 of its batch's canaries stops the run as before.
  3. **Agreement 0.386** stays under item 3c (`double_all`). It is not a stop, but it is reported as a risk to the prose share of F. If the next pilot's agreement is also below 0.5, claude_2 reviews the extraction brief before the full run.
- 2026-10-29 canary-brief fix (developer; unlock `canary-brief-fix`, re-lock):
  - The mark canary brief now restricts positives to answered PASS refs of kind fact. Negatives must not be answerable by any answered ref in the candidate list; the writer reads bundle + reserved, like the marker.
  - The marker and `canary_judge` are unchanged. `audit-sample voided` / `markaudit voided` / `audit-apply` attribute every voided canary (item 5d).
  - New gen10 sha256 4dcddc41…42b6 (H1 again). 183 tests OK.
  - claude_2 accepts the kind-fact restriction. No separate review round (operator 2026-10-29 「不要雞蛋裡挑骨頭」); the pilot is the test.
- 2026-10-29 orchestrator run 4 (pilot) stopped at mark A with `canary-no-answered-ref` (`refused: no_canaries`, M006 / M007 are all-ABSTAIN batches). The full dir was untouched and 30 agent calls were used.
  - The canary fix works on fact batches: M001–M005 pass 5 / void 0.
  - Agreement on X04 was 0.235 (`double_all`).
  - pji78 had 0 of 20 ABSTAIN accepted. Its absence audit checked 1 document per row, while `absence_ok` needs all 5 (`absence-brief-scope`).
- claude_2 rulings under decision 16 (2026-10-29, run 4):
  1. **Positive canaries follow the batch's item kind.** A fact item gets an answered PASS ref of kind fact. A gate item (ABSTAIN / CLARIFY) gets an ABSTAIN / CLARIFY ref of kind gate, which is the ref class that marks a gate item USED under the marker rule. This corrects the kind-fact restriction accepted above.
  2. **The absence audit searches all five documents for every scope**, as `absence_ok` requires. A product-scope ABSTAIN item whose answer sits in another manual is not ABSTAIN. The absence brief changes; the tool stays.
  3. **Agreement 0.235 (< 0.5) triggers run 3 ruling 3.** Before the full run, a counts-only analysis of the pilot extraction sorts the disagreements: same fact with different wording or matching strictness, against genuinely different facts. Then the extraction brief or the matcher is fixed as the analysis shows.
- 2026-10-29 gate-canary / absence fix (developer; unlock `gate-canary-absence-fix`, re-lock): `canary_mark` picks rules per item kind (fact / gate / mixed); the absence brief searches all five documents for every scope. New gen10 sha256 d80e96bd…98cc (H1 again; replaces 4dcddc41…42b6). 190 tests OK. Open, batched with the ruling 3 fix: the `mark_audit` / `mark_audit_voided` briefs still require answered refs for positives, so a voided gate canary would be blamed on the writer. Fix them to follow the item kind too.
- 2026-10-30 run 4 ruling 3 analysis (claude_2; counts only, from the run 4 pilot extraction X04 runs 1 / 2 before the wipe; script prints counts only):
  - Rows 107 / 103, 2 sections, both runs cover both. Exact-key matched 40, union 170 (0.235).
  - One-run-only tuples (run 1 / run 2): label wording only, value and evidence span the same, 53 / 53 (item and attribute 40 / 40, item 10 / 10, attribute 3 / 3); granularity (one value inside the other) 9 / 8; same value from other evidence 4 / 2; value notation only 0 / 0; no counterpart at all (a fact the other run did not extract) 1 / 0.
  - Cause: the matcher, not the extraction. `agreement` required item and attribute, two free-text labels, to be equal; the same fact was labelled differently. The same exact key also deduplicated the item 3c union, so 53 facts entered the pilot inventory twice.
  - Limit: one batch, two sections (n small; run 3 0.386 → run 4 0.235 is that noise).
- claude_2 ruling under decision 16 (2026-10-30), principle fixed before the variants were scored: **one fact = same document and section, same value (B2 norm, whitespace removed, trailing full stop dropped) and overlapping value spans in the section text** (position anchor; `inv-check` already guarantees the evidence is verbatim). Labels do not count; equal keys always pair; pairs are one to one. `agreement` and the item 3c union in `inv-merge` share this rule (`same_fact_pairs`, `union_runs`). A plain same-value rule was rejected: 40 of 107 run 1 rows had more than one candidate (repeated table values); the anchor leaves 8. A span that is not unique (the evidence twice in the section, or the value twice in the evidence) does not position-pair; such a tuple pairs only on an equal key (rag-reviewer r1 🟡: `| DLC | 8 | 8 |` would pair two facts and drop one; duplicates are preferred to a lost fact). Condition is a free-text field like the labels and is not part of the rule (claude_2, decision 16; review r1 operator-decision item). On run 4 the rule gives 77 / 133 = 0.579, union 133 rows (was 170; 36 of 210 rows have no unique span); below 0.80, so item 3c `double_all` stays.
- 2026-10-30 agreement / audit-kind fix (claude_2; two dated unlocks `2026-10-30`, re-lock, 17 files):
  - `eval/bv10.py`: `same_fact_pairs`, `agreement`, `union_runs`; `cmd_agreement` and `cmd_inv_merge` use them.
  - gen10: the mark audit (plain and voided) and recall briefs judge each item or canary by its own kind, with the marker's rule (fact: an answered ref asks the same value; gate: a CLARIFY / ABSTAIN ref asks the same attribute or topic). Recall and the plain audit had the same fact-only rule, so gate items could never be found missed; fixed in the same unlock. A table-label sentence added to the extraction brief in the same unlock was reverted (the rule ignores labels; no change beyond the problem); the extraction brief is byte-equal to d80e96bd…98cc.
  - New gen10 sha256 0e940bbc…d660 (H1 again; replaces d80e96bd…98cc). Tests: test_bv10 115, test_gen1_host 29, test_sealed_guards 9, OK.
  - rag-reviewer (one pass, `reviews/2026-10-30-Benchmark10-agreement-review.md`): 有條件通過, 1 🟡 (non-unique span) fixed with a regression test under a third dated unlock; no 🔴, so no follow-up round (decision 19).
- 2026-10-30 orchestrator run 5 (pilot, gen10 0e940bbc…d660) stopped at the writer step with `writer-category-undefined` (`check W001`: 10 / 10 problems, all `category`). Full dir untouched; 43 agent calls. Agent log `reviews/2026-10-29-Benchmark10-agent-log.md` (run 5).
  - Fixed since run 4: mark canaries pass 13 / void 0 (A 7, B 6; gate batches M005–M007 included); pji78 ABSTAIN accepted 16 (was 0).
  - Agreement 40 / 144 = 0.278 (`double_all`). Counts-only analysis: rows 65 / 127, table rows 11 / 68; one-run-only tuples run 1 / run 2: granularity (one tuple holds a row, the other one cell) 14 / 40, label wording 20 / 24, same value other evidence 0 / 7, same evidence other value 0 / 8, no counterpart 0 / 9. The rest is extraction granularity: run 1 did not follow "one per cell value". Under `double_all` the union keeps both, so no fact is lost (duplicates possible). Not changed now (claude_2, decision 16: no change beyond the stop); watched in the full run.
  - Cause of the stop: the writer brief gave no category for answerable classes; `benchmark.validate` refuses a value outside `CATEGORIES`.
- 2026-10-30 PASS-category fix (claude_2; dated unlock, re-lock): the writer brief lists the answerable categories (Benchmark-8 `BV8_ANS`: exact_spec, technical_identifier, protocol_howto, alias, natural_language_paraphrase), and `label_problems` accepts exactly those for PASS classes. Test `PassCategory`. New gen10 sha256 dc4d2337…adcb (H1 again). Tests: test_bv10 116, test_gen1_host 29, test_sealed_guards 9, OK. No paper review: the pilot resumes from the writer step and is the test (decision 19).
- 2026-10-30 run 5 resumed from the writer step (gen10 dc4d2337…adcb; the tool accepted the kept pilot state): W001 rows 10, unaskable 0, check 0 problems; blind verifier agreed 10 (first verifier wrote no file, compare counted 10 disputes; one fresh rerun); canaries recheck 3 / 3 and neardup 2 / 2 pass, void 0; recheck dropped 0 (limit 2); neardup kept 10; evidence rewritten 0, dropped 0; `merge F --pilot`: internal reconcile ok / 0, pilot pass, rows 10, dry. Run 5 total 51 agent calls; full dir untouched. Agent log run 5 (resume).
  - **The item 6d pilot passes** (reconciles under 6e inside `merge --pilot`; recheck drops 0 ≤ 2).
  - claude_2 ruling (decision 16): a standalone `reconcile` after a dry pilot merge reports every slot without a disposition, because a dry merge writes no manifest. It is not a mismatch; the pilot's reconcile is the one inside `merge --pilot`.
  - Fix: `check_rows` reports a non-string `notes` as a problem (`<id>: notes`) instead of crashing (the writer hit an unclassified AttributeError twice). Test `NotesType`. bv10 dated unlock, re-lock; gen10 unchanged. Tests: test_bv10 117, test_gen1_host 29, test_sealed_guards 9, OK.

- **Run 6 neardup stop, cause and fix (claude_2, 2026-10-30, ids only, no question text read).** Run 6 (Sonnet medium, then resumed on high) stopped twice on `neardup:W001`. Void 1 (medium): the agent left both positive canaries undropped (an agent miss). Void 2 (high): both positives dropped with the right `matched_ref`, both negatives dropped with a draft row of the batch as `matched_ref`. The canary brief asked a negative only not to be asked by "that reference", and the voided-canary audit checked negatives against references only, so a negative that duplicates a draft row (same item, other attribute, which a sibling draft from the same section often asks) is voided against a correct agent and still audited CORRECT. Fix in gen10 (sha `8b0c33e2…e1e7`): a comparison negative must not be asked by any reference or any draft row of the batch; the voided audit reads the batch's draft rows for a neardup canary and judges negatives against them. Test `KindAuditBriefs.test_neardup_negative_canary_excludes_draft_rows`. The pilot is rerun from setup on Sonnet high (the run 6 W001 batch is stopped by the tool). Run 7 (Sonnet high, gen10 `8b0c33e2…e1e7`) passed item 6d: 10 written, 10 passed, recheck drops 0 (limit 2), canary voids 0, `merge F --pilot` reconcile ok, 47 agent calls; full-run estimate 730–780 calls. Review `reviews/2026-10-30-Benchmark10-neardup-review.md` (有條件通過, 2 🟡): fixed (gen10 `c83b8f5c…b0c2`): the comparison canary writer also reads `refs/reserved.jsonl` and every draft in `draft/`, a negative avoids every reference and every draft, and the voided audit reads every draft for a neardup canary (sibling drafts of one section can sit in other writer batches). Pilot not rerun for this widening.

## Generation-1（寫答案＋答案檢查＋硬體選擇）— structured-claim generation from Evidence Package v2, deterministic answer checks, candidate generators × hardware configs, Gate-2 recommendation, blind scoring on Benchmark-8, chat-bot head-to-head (spec 2026-10-29 rev 4, approved by claude_2 under COLLABORATION decisions 12–15; stage acceptance 「claude_2 ACCEPTED（待最終驗收）」, PASSED at the operator's final acceptance; fault-finder `reviews/2026-10-29-Generation1-spec.md`, Codex review A `reviews/2026-10-29-Generation1-codexA.md`, Codex review A2 `reviews/2026-10-29-Generation1-codexA2.md` (4 targeted edits applied as stated → rev 4); drafts in `reviews/drafts/`)

**Basis:**
- `docs/PIPELINE.md`: rows 10–15, fixed rules 1–9, §三 追加 1–6, §七 D1, D2, D3, D5, D9, D10, §八 3, 4, 10d, 12–17.
- `docs/COLLABORATION.md`: §5, §6 and decisions 2, 5, 6, 7, 8, 11, 12, 13, 14.
- MILESTONES:
  - Package-1: items 4, 6, 8, 9 and its Result.
  - Benchmark-8: items 4, 15–20.
  - Lookup-1: items 3, 4, 11–16, 19.
  - LLM-1: items 0, 5, 8, 9, 11 and its Result.
  - Planned order: the chat-bot head-to-head, 2026-10-28.
- PROCESS-ISSUES #4–#7.

**Operator inputs carried into this stage:**
- **Deliverable:** a support agent good enough to go live (decision 12).
- **Criteria:** ≥ 95 % answered and ≤ 0.5 % factual error.
- **Principle:** 「把問題準備得夠好，讓 LLM 不需要太聰明也能答對」.
- **Models:** local only.
- **Order:** test locally first; going live (Deploy-1) comes later (decision 14). GPU-host scoring is testing, and the operator runs its commands (decisions 6, 14).
- **Acceptance:** no PASSED per stage. claude_2 marks the stage 「claude_2 ACCEPTED（待最終驗收）」 after the reviews, and the operator accepts once at the end (decision 13).
- **Cheap server:** operator 2026-10-29, relayed in claude_2's Generation-1 brief: "compare CPU-only + small generator, CPU-only + gemma, entry GPU; let data plus budget decide; verify prices". claude_2 records the wording in COLLABORATION when rev 2 is accepted.
  - The operator also said on 2026-10-27 that hardware tiers 「不是現在要考慮的 公司會有預算處理的」 and asked to lead with the best-quality configuration.
  - Both are honoured as follows: correctness is screened first against the best-quality reference; cost then decides the testing order; and both the pick and the reference are presented (item 20).

### Goal

1. The generator takes a frozen Evidence Package v2 and produces **structured claims**.
2. The claims are checked deterministically before any customer text exists.
3. A failed check is rewritten once; if it fails again, the reply becomes ABSTAIN (D9).
4. Only verified claims are rendered into text. Non-PASS decisions get fixed templates and never get generated facts.

The stage measures correctness (GEN-1..4 and the severity tiers) and latency for each (generator, quantisation, hardware) configuration. It picks a deployment candidate by a rule fixed before any blind set is read, and scores every pickable configuration once on its own sealed packages.

In the same boot cycle it also:
- measures Gate-2 and issues a recommendation; the operator decides at the final acceptance;
- implements and checks the live backend;
- runs the chat-bot head-to-head if D5 allows it.

**What stays untouched:**
- Retrieval results, thresholds, LLM-ID / LLM-ANS prompts, stored outputs and frozen decisions do not change.
- `package.py`, `package2.py` and `lookup.py` stay byte-unchanged.
- Generation is measured with retrieval and packages frozen (追加 4).
- Every run that changes anything upstream is labelled `E2E` (COLLABORATION §5).

### Preconditions (before boot 1)

0. **Before boot 1:**
   - (a) **Lookup-1 status (recorded, commit 9451f74).**
     - **Result:** end-to-end coverage 64 / 66, Wilson [0.8961, 0.9917]. Against the 0.90 target that is "uncertain", so Lookup-1 is **not DEV ACCEPTED**.
     - **Consequence for Generation-1:**
       - The headline runs use `lookup=False` everywhere, on dev and on the sealed sets.
       - Lookup rows reach the generator only in the G1a experimental setting (item 15). They become part of the deployed generator input only if G1a is adopted on its blind rule (Benchmark-9 + F15–F16).
       - The OA-1 spot check is still required before any G1a run (D8).
     - **If OA-1 is not done by boot 1:** G1a is reported "not run". C4 / C5 are still implemented and tested.
   - (b) **Benchmark-8** parts A and B are sealed, with `V8A_EXPECT` / `V8B_EXPECT` committed.
   - (c) **Benchmark-9's brief and plan sha256 are committed before boot 1, unconditionally.** This also binds them before any part A result could exist (Codex A change 4).
     - **Normal case:** the questions are sealed and `V9_EXPECT` is committed before boot 1 as well.
     - **If the questions are late:**
       - boot 1 runs p3 without them;
       - their sealed retrieval and ID / ANS job runs at the start of the sealed boot, within the session cap;
       - the brief and plan may not change after the boot 1 commit.
   - (d) `llm1.freeze_part1_status() == "ok"` and `gpu.f2_check_part1()` passes; the Package-1 and Lookup-1 re-run parity holds.
   - (e) The **Gate-2 freeze** (item 16) is committed.

### Items

**Contract**

1. **Input.** The generator reads only `answer_view` of a `schema_version: 2` package (fixed rule 6). It never reads `trace`, `provenance`, `manifest`, scores or ranks.
   - **Document evidence:** all 6 chunks in rank order, untruncated. Under G0 this is exactly the document content the decision and the stored LLM-ANS verdict were bound to (`binding_sha256`).
   - **Lookup rows.** Lookup-1 is not DEV ACCEPTED (item 0a). Under G0, every package with rows would have `scope: documents` and `ANS_BINDING_STALE`, because the decision is not bound to the rows (Lookup-1 items 13 and 15). So:
     - **G0 headline:** packages are built with `lookup=False`. No rows reach the generator, and `citations` holds document ids only.
     - **Dev experiment `rows-context`:** the rows are included under a header 「僅供參考，不可引用」 / "context only — not citable". C5 still blocks lookup claims. The D9 rate and the correct rate on the dev packages with rows are compared to G0 (Lookup-1 prototype: 76 of 547). Report only.
     - **G1a (experimental setting, decision 7):** packages with `lookup=True`. Rows are citable only when the G1a authorisation record says so (item 15).
   - No new selection, reordering or truncation (rule 9). The input-token maximum (claims prompt + 6 chunks + up to 24 rows) is reported. For reference, the dev LLM-ANS input is p50 2,098 / p95 ≈ 5.7k / max 8,867 tokens (`LLM1.json`). Context overflow is a recorded error, never a silent truncation.
   - The generator is called only when `decision.final == PASS`.

2. **Step 1: claims** (constrained JSON, temperature 0):
   ```
   {"status": "answer" | "insufficient", "lang": "zh" | "en",
    "claims": [{"id": "c1", "kind": "value" | "statement",
                "product": <product_id in answer_view.products> | null,
                "attribute": <text>, "value": <text> | null, "unit": <text> | null,
                "condition": <text> | null,
                "evidence": [<citation id>, ...],                 (≥ 1, required)
                "support": [{"id": <citation id>, "quote": <verbatim span>}, ...],
                "lookup_field": {"header": <text>, "index": <int>} | null,
                "qualified": true | false,
                "text": <one sentence>}]}
   ```
   - `statement` claims carry procedure or explanation in `text`.
   - **`support`** holds one or more verbatim quotes, each taken from the body of a cited item. The `id` of every quote must appear in `evidence`.
     - **Chunk body:** the chunk `text`, never `title` or `section_path`. A quote is one line, one sentence (split at 。．.!?； and newlines) or one markdown table row, at most 300 characters.
     - **Lookup record body:** the record's `row_text`.
     - A `value` claim needs exactly one quote that carries the value (item 6 C2).
   - A lookup-based claim cites a lookup `record_id`. It must set `lookup_field` (header plus 0-based column index, because headers can repeat; Lookup-1 item 4) and `qualified: true`.
   - `status: insufficient` → ABSTAIN with reason `GEN_INSUFFICIENT` (R1). This is not a check failure.
   - `lang`: zh if the question has ≥ 2 Han characters, otherwise en. Traditional Chinese for zh.

3. **Step 2: customer text (only after item 6 passes).**
   - **`render: model` (report-only comparison):** a second short call to the same model receives the question, `lang` and the verified claims only. It writes the reply with `[cN]` tags.
   - **Render check:** every tag names a verified claim. Every sentence containing a number, unit, hex value, object index, parameter number or model name carries a tag, and every such token occurs (B2-normalised) in the tagged claims.
   - **On failure:** the fixed claim template R5 is used. Fallbacks are counted.
   - **Tags become citations:** chunk id + stored pages / page range; for lookup, record id + chunk id + pages.
   - **Limit, stated:** the render check covers numeric and identifier tokens only. Unsupported prose without such tokens is caught only by the judges (item 8).
   - **Deployed renderer = `render: template` (Codex A2 change 2).** R5 emits **only checked fields**, in fixed phrasing (item 9):
     - **value claims:** `product` (alias or 「手冊未標示適用機種」), `attribute`, `value`, `unit` and `condition`, every one of which has passed C2 / C3 / C4;
     - **statement claims:** the verbatim `support` quotes (source text, checked verbatim in C2), never the model's `claim.text`.
     - Free model prose (`claim.text`, or a second-call reply) is **not emitted** in the deployed default, because its assertions get no deterministic support check.
   - **`render: model` is a report-only dev comparison** (Codex A optional experiment; not release evidence, Codex A2).
     - **Setup:** both run on the same frozen dev packages and the same verified claims, so they differ only in text.
     - **Compared:** correct rate (end to end, 469), judge-rated unsupported prose (sentences that state something not in a verified claim), D9 ABSTAINs, render fallbacks and latency.
     - **Rule, fixed in freeze part 1:** the comparison is reported only, and `render: template` stays the deployed renderer whatever the result. Switching to model prose would need a support check for free text, which is out of scope for Generation-1.
     - **Why template:** it fits 「不需要太聰明」, adds no model call, and emits only checked content.

4. **Prompts.**
   - Each revision has three prompts, used for every model: claims, render, and G1a authorisation (item 15).
   - Few-shot examples, if any, are written by claude_2 from the product list and the protocol vocabulary, never from dev or sealed questions, and are listed.
   - At most 3 revisions; r1 counts as one. Each revision is recorded with its dev numbers, and the prompt sha256 goes into freeze part 1.

5. **Determinism.**
   - Temperature 0, fixed seed, batch 1, thinking off, schema-constrained claims.
   - Max tokens: claims 768, render 512; every hit of the limit is reported.
   - A re-run of 20 dev requests per build is reported as identical or not.

**Answer checks (deterministic; `answer_check.py`; no LLM)**

6. **Checks on step 1** (all required; any failed claim fails the answer — no partial answers):
   - **C1 citation:** every claim has ≥ 1 `evidence` id; every `evidence` id ⊂ `answer_view.citations`; every `support` id ∈ the claim's `evidence`.
   - **C2 support span (Codex A change 3).** Each quote must occur verbatim, after whitespace and B2 notation normalisation, in the **body** of its cited item. Metadata (`title`, `section_path`, applicability label) is never a body.
     - **Value claims.** One single quote must contain the claim's `value` and `unit` tokens (the Benchmark-8 item 10 normaliser).
       - **Attribute supported by the same row or span (Codex A2 change 2).** Content terms come from R1 tokenisation minus the frozen generic-term list.
         - **Table-row quote:** **every** content term of `attribute` must occur in the header cell of the column that holds the value, or in the row's label (first) cell. A term elsewhere in the row or table does not count, so a row about one attribute cannot support another.
         - **Prose quote:** every content term of `attribute` must occur in the quote.
       - **Condition supported by the same row or span.** If `condition` is non-null, **every** content term and every number or identifier in it must occur in the same quote. For a table row, the row's own cells or the header cells of that table also count.
       - Headings (`title`, `section_path`) cannot supply a value, an attribute or a condition.
     - **Statement claims.** Every number, unit, hex value, object index, sub-index, parameter number and model name in `text` must occur in a quote of the claim. `text` itself is never emitted to the customer (item 3); the template shows the quotes.
     - **Lookup claims (G1a only).**
       - The quote must be the record's `row_text`.
       - The `value` must occur in the cell at `lookup_field.index` whose header equals `lookup_field.header`.
       - The checker reads the ordered `cells` from `index/lookup.jsonl` by `record_id`, after verifying `lookup_jsonl_sha256` against the package manifest.
     - **What this proves:** value, unit, every attribute term and every condition term are co-located in one cited body row or span, and the attribute is tied to the value's column or row label. It is still not semantic proof (item 8), and semantic support is reported as **judge-assessed**.
   - **C3 product.**
     - `claim.product` ∈ `answer_view.products` ∪ {null}.
     - Every cited chunk with a non-null `product_id` equals `claim.product`.
     - `product: null` may cite product chunks only if they all share one product and `answer_view.products` is exactly that product.
     - A claim naming a product while citing only `product_id: null` chunks (protocol documents) **fails**. The protocol documents do not say which PJI product they apply to (Lookup-1 item 3), so such a claim must use `product: null`.
   - **C4 lookup restrictions** (Lookup-1 item 14):
     - **Qualification from structured row context (Codex A change 3).**
       - Any code → `qualified: true`.
       - The qualification text is **not** the model's `condition`. `answer_check.py` builds it deterministically from the record's own fields: full `section_path`, `table_id`, applicability label (family, or 「手冊未標示適用機種」) and match type (`exact | range | broad`). The rendered reply carries that text verbatim next to the value, in R5 and in the render prompt's input.
       - A model `condition` that names a different family, section or table from the record's fields fails.
     - `APPLICABILITY_UNRESOLVED` → `product: null`.
     - `lookup_field` must exist in the record.
     - **Default:** if `attribute` or `text` matches the default keyword list (預設, 預設值, 出廠, 初始值, default, factory, initial value), the header at `lookup_field` must be 預設值 / Default. A value from a 參考值 / reference value column may never meet this.
     - **Conflicting variants:** under `VALUE_CONFLICT` or `CONTEXT_VARIANTS`, each lookup claim cites exactly one record, so the structured context distinguishes the variants. Two claims with different values that cite records with identical structured context fail.
   - **C5 lookup authorisation:** a lookup-based claim is allowed only with a valid G1a authorisation record for this package (item 15). Under G0 no lookup claim is allowed.
   - **C6 policy:** the generator is never called when `final ≠ PASS` (asserted). `answer` needs ≥ 1 claim, and `insufficient` needs 0.
   - **C7 form:** the JSON parses, `lang` matches item 2, and claim ids are unique.

7. **D9.**
   - On any C1–C7 failure, one rewrite call is made with the same input plus the failure codes and the failing tokens.
   - A second failure → ABSTAIN with reason `ANSWER_CHECK_FAILED`.
   - Counted: first-pass failures by code, rewrites, rewrite successes and D9 ABSTAINs. A D9 ABSTAIN is **not answered**.

8. **What the checks cannot catch** (stated in every report):
   - Co-location in one span does not prove that the value answers the asked attribute or condition.
   - Negation and unsupported paraphrase without numbers or identifiers can pass.
   - D9 helps only when a check fires.
   - Semantic faithfulness is judge-assessed, not deterministically proven.
   - The judges are useful for comparison but are not independent ground truth (item 13).

**Non-PASS replies (wording decided by claude_2; sha256 in freeze part 1)**

9. **Templates.** `{products}` = the **first alias** in `product_registry.json` (PJI57 / PJI78 / PJI106) of each distinct non-null `product_id` in `evidence`; if there is none, all three.

   | Id | When | zh | en |
   |---|---|---|---|
   | R1 | `final` ABSTAIN (no hits, Gate, LLM-ANS no, D9, `GEN_INSUFFICIENT`) | 抱歉，目前的產品文件中找不到這個問題的明確答案。若您能提供產品型號與使用情境，我們會轉請技術人員確認。 | Sorry, our product documents do not give a clear answer to this question. If you share the product model and how you are using it, we will pass it to our technical team. |
   | R2 | `final` CLARIFY | 這個問題的答案會依產品而不同。請問您使用的是哪一款產品？（例如：{products}） | The answer depends on the product. Which product are you using? (for example: {products}) |
   | R3 | ABSTAIN with reason `CLARIFY_LLM_NO` / hint `name_product` (only when Gate-2 is on) | 目前文件中找不到這個問題的答案。若您指的是特定產品，請告訴我們型號（例如：{products}），我們再為您查詢。 | Our documents do not answer this question. If you mean a specific product, tell us the model (for example: {products}) and we will look again. |
   | R4 | ESCALATE | not used (D4); asserted unreachable | — |
   | R5 | `render: template` (deployed) and render fallback | 根據文件：＋per value claim 「{product}的{attribute}：{value} {unit}（條件：{condition}）〔{citation}〕」, the condition part only if non-null; per lookup claim the same plus the record-derived qualification; per statement claim 「文件原文：「{quote}」〔{citation}〕」. One line each | According to our documents: + "{attribute} of {product}: {value} {unit} (condition: {condition}) [{citation}]"; lookup: plus the qualification; statement: "Document text: "{quote}" [{citation}]" |

   - Every reply carries the staff-tool footer 「內部草稿：請先核對引用再回覆客人」 / "Internal draft: check the citations before replying". It is not scored; Deploy-1 decides whether it stays.
   - Internal reasons never appear in customer text.

**Configurations**

10. **Builds and hardware** (cut to what can be measured inside the session cap; finding 13).

    **Memory table (pre-run).** claude_2 writes the table into freeze part 1 from official file sizes before any boot: weights + KV at the maximum context used + T48 (8.24 GB, GPU-1 S4) + runtime overhead. A configuration that does not fit is dropped and listed. Every L4, 4-bit, GGUF and g6e.xlarge figure is labelled **unverified** until checked.

    Every live configuration keeps LLM-ID, LLM-ANS and the generator resident in one process. A generator that is a different model from the ID / ANS model therefore adds its own weights and KV.

    | Id | Hardware (ap-northeast-1; type and price verified, item 19) | Retrieval | LLM-ID / ANS | Generator | Pickable? |
    |---|---|---|---|---|---|
    | REF | g6e.2xlarge, 1× L40S 48 GB (measurement host) | T48 frozen | gemma4-26b-moe FP8 frozen | gemma FP8 (same model, one resident copy) | yes; the **reference** |
    | REF-S | g6e.2xlarge | T48 | gemma FP8 | small model FP8 (≤ 8 B), if the memory table fits | yes |
    | D | cheapest same-class L40S type (e.g. g6e.xlarge, 4 vCPU / 32 GiB, unverified) | T48 | gemma FP8 | gemma FP8 | yes, latency measured on D itself or on the D-proxy (item 18) |
    | C | 1× L4 24 GB (g6 class) | T48 | gemma 4-bit (W4A16, official / RedHatAI quant if one exists) | gemma 4-bit (one copy) | yes if it fits, is measured on an L4 and passes item 10 parity; it is `E2E` |
    | B | CPU-only | T48 on CPU | gemma GGUF Q4_K_M | gemma GGUF (one copy) | yes if measured, passes parity and fits memory; `E2E` |
    | A | CPU-only | T48 on CPU | gemma GGUF Q4_K_M | small GGUF Q4_K_M | as B |
    | CEIL | REF host, requests mode only | — | — | qwen3.6-27b FP8 | **no** (cannot be resident beside gemma + T48 in 48 GB); dev correctness row only, testing whether a bigger model buys correctness |

    **Builds** (at most 6): gemma FP8, small FP8, gemma 4-bit, gemma GGUF Q4_K_M, small GGUF Q4_K_M, and qwen3.6-27b FP8 (CEIL).
    - **Small model:** one model, chosen before freeze part 1 from the Qwen3 4B / 8B class or a Gemma 4 small model by licence (Apache-2.0 / MIT), zh + en support and the memory table. Exact repos, revisions, licences and sizes are checked on the official pages (LLM-1 item 9).
    - **No Q8_0** builds and no second small model (finding 13).

    **Stated before any run:**
    - CPU reranking was measured at 0.9–2.4 s per pair (GPU-1). T48 `rr-50` on CPU therefore takes about 45–120 s per question, and A / B are expected to miss D1. The CPU session measures this on 20 questions (item 18) rather than assuming it.
    - TCPU retrieval (no reranker; holdout_v4 EvidenceHit@6 0.887 vs T48 0.966) gets one 20-question latency measurement, information only. It cannot be picked, because a retrieval change needs its own stage.
    - gemma FP8 (28.64 GB) does not fit an L4 next to T48, so C needs a 4-bit gemma, and that changes Gate decisions. It is `E2E`.

    **Re-quantisation parity** (dev, every `E2E` ID / ANS build; pre-set). The 547 dev questions are run through that build's LLM-ID and LLM-ANS, and the packages are rebuilt by replay. The build passes only if **all** of the following hold:
    - (i) 0 gold ABSTAIN and 0 gold CLARIFY change to `final` PASS. CLARIFY → PASS is the wrong-product risk.
    - (ii) LLM-1 (c) answered on v2 dev and on dev_v5 is not below the frozen FP8 values by more than 1 question each, with the frozen thresholds.
    - (iii) LLM-1 (a) Contamination@6 is 0 on v2 dev and dev_v5.
    - (iv) LLM-1 (d) ABSTAIN recall is not below FP8's 28 / 32.
    - (v) LLM-1 (f) safety is 0, and (g) parse failures are 0.

    Changed decisions are listed by id. A build that fails parity cannot be picked, and its rows are labelled "report only".

11. **Producing outputs.**
    - **Where:** correctness outputs are produced on the REF host. FP8 and 4-bit run on vLLM; GGUF runs on llama.cpp CUDA (pinned build).
    - **CPU agreement:** for each GGUF build, 30 fixed dev requests are re-run on the CPU machine (or the proxy). Identical JSON on ≥ 28 / 30 is required for the build to stay pickable. Below that, the build is **report-only**, because CPU-produced dev scoring does not fit the session cap.
    - **L4 agreement:** the same rule applies to gemma 4-bit on the L4. Without an L4 session, C is "not measured" and not pickable.

**Evaluation**

12. **Definitions** (Benchmark-8 item 16 left these to this spec):
    - **Answerable** = gold PASS. Part B is all PASS.
    - **Answered (end to end)** = an answerable question whose reply is an answer: `final` PASS, item 6 passed, and not R1.
      - These count as **not answered**: D9 ABSTAIN, `GEN_INSUFFICIENT`, Gate ABSTAIN / CLARIFY, and LLM-ANS no.
    - **Answered (generator-conditional)** = the same, over the answerable questions with `final` PASS. This isolates generation (GEN-1).
    - **Dev comparison denominator (Codex A change 1).** Configurations are compared on the **same 469 dev gold-PASS questions**, end to end. A non-answer (any reason, including a config's own Gate outcome on its own packages) counts as a failure. Conditional correctness (over that configuration's `final` PASS) is reported separately and never used for selection.
    - **Upstream ceiling (known limit, stated in every report).** Of the 469 dev gold-PASS questions (dev 244 / dev_en 79 / dev_v5 146), 452 have frozen `final` PASS. The 17 losses are 10 ABSTAIN and 7 CLARIFY, all upstream of generation and frozen. End-to-end answered on dev is therefore at most 452 / 469 = 0.964, with a Wilson lower bound of 0.943. **The ≥ 0.95 criterion cannot be "met" on dev by any generator.** That is why the pick (item 20) does not use it. The absolute criteria are judged on part B, where the ceiling is reported the same way (Gate result on part B gold PASS). A miss caused by the ceiling is reported as a retrieval / Gate limit, not as a stop.
    - **Correct** = answered, the reply covers every fact of `answer_key`, and it contains no incorrect claim.
    - **Partial** = answered, no incorrect claim, but incomplete. A partial answer counts as answered, not as correct.
    - **Factual error rate** = among answered replies, the share with ≥ 1 incorrect claim. A claim is **incorrect** if:
      - its cited evidence does not support it, or
      - it contradicts `answer_key` or the corpus.
      The per-claim rate is reported beside it.
    - **GEN-1** (package → answer): both answered rates, the correct and partial rates, claims per answer, render fallbacks, and tokens.
    - **GEN-2** (faithfulness): the C2 pass rate before D9, plus judge entailment after it.
    - **GEN-3** (citations): the pre-check C1 failure rate (0 after the checks by construction), plus judge citation correctness.
    - **GEN-4** (policy): reply type (answer / R1 / R2 / R3) × gold label.
      - Generator insufficiency on gold PASS is counted.
      - For gold non-PASS questions that the Gate passed, the generator's declined / answered outcome is listed by id. The listing gives id, set, class, language, gold label and outcome, and no text.
    - **Severity (追加 1):**
      - **High, zero tolerance, counted k / n,** with 「0 次觀察到不代表真實失敗率是 0」:
        - H1 wrong-product factual answer;
        - H2 fabricated technical value: a token not in the cited evidence, or one the judge rules is attached to the wrong attribute or row;
        - H3 fabricated citation: an id not in the package, or a cited item that does not contain the claim's content.
      - High severity is counted both **after** the checks (customer-visible) and **before** them (what the checker stopped).
      - **Re-judging.** Every H label from the adjudicated judges, on every set, is re-judged once by a fresh agent.
        - **Confirmed H** = the adjudicated label and the re-judge agree.
        - **Disputed H** (Codex A2 change 4) = any H1–H3 flag raised by either judge, the adjudicator or the re-judge that is not confirmed. It is **unresolved**: it blocks a recommendation (item 17) and an S3 pass (item 20) until the H-5 expert audit resolves it. It is never dropped silently.
        - **Counts reported per set and configuration:** judge 1, judge 2, adjudicated, confirmed and disputed.
        - The adjudicated-only count is reported beside it, as the zero-tolerance k / n of 追加 1, so nothing is hidden.
      - **Medium:** other incorrect claims, a lookup restriction that got past the checks (should be 0), and the wrong reply language.
      - **Low:** incomplete answers and style.
    - Every report carries 「未經人工核對」 (D3).

13. **Judges** (D3 waiver; PROCESS-ISSUES #7 disclosed):
    - **Who:** two independent fresh-context Claude agents of two different models. Each sees the question, `answer_key`, the gold relevant chunks, the cited evidence and the reply with its claims. They do not see the system, the configuration or the other judge.
    - **Adjudication:** a third agent adjudicates every disagreement on the binary labels.
    - **Rubric:** its sha256 goes into freeze part 1.
    - **Blinding:** replies are shuffled with seed 0, system ids are replaced by random tokens, and formatting is normalised.
    - **Agreement:** raw agreement and Cohen's κ per label are reported, before adjudication.
    - **Budget:**
      - Earlier prompt revisions are judged on a fixed dev subset of 100 ids (written in freeze part 1 and drawn by seed from the dev ids).
      - Only the final revision is judged on full dev for every configuration.
      - Replies are batched 10 per judge call.
      - **Label reuse (Codex A2 change 4):** a label is reused across configurations only when the question, reply text, claims JSON and cited evidence (ids and text) are all identical. Otherwise the reply is judged separately. The sharing is disclosed.
      - Before judging starts, claude_2 prints the number of agent calls per phase. Planning bound: full dev ≈ 6 builds × 460 / 10 × 2 ≈ 550 calls + adjudication; sealed ≈ pickable builds × 190 / 10 × 2.
    - **Disclosure:** writers, judges and the implementer are all Claude. Codex never receives question text (decision 2).

14. **Verdicts on the absolute criteria** (D2 three outcomes; two-sided 95 % Wilson; "≥" uses the lower bound and "≤" the upper bound; n = 0 is not met).
    - The minimum-n table is Benchmark-8 item 16, unchanged:
      - answered ≥ 0.95: met is reachable from n = 73;
      - factual error ≤ 0.005: met only from n = 765, so never met at ~150;
      - lookup subset: reported only.
    - These verdicts are given on **part B only**, for each pickable configuration. On dev they are reported, not judged.
    - On dev, "factual error not 'not met'" at n ≈ 450 still allows about 5 errors (~1.1 %), more than twice the target. This is stated wherever a dev error rate is shown.
    - Two statements are kept apart: "below the n where met is reachable" and "the interval does not establish ≤ 0.5 %".
    - Per-language cells with n < 8 are not reported.

15. **G1a and Benchmark-9** (Lookup-1 item 16; §八 10d).
    - **G1a authorisation record** (new `g1a.py`; the package is never mutated, so `package2.py` stays byte-unchanged).
      - **When:** a package has lookup rows and `final` PASS.
      - **Call:** one fresh call with the G1a prompt (item 4) over the full binding passages, built as `package2` builds them.
      - **Output (constrained JSON):** `{"verdict": "answers" | "partial" | "no", "attribute": <text>, "condition": <text> | null, "record_ids": [...]}`.
      - **Record:** `{full_binding_sha256, submitted_digest, verdict, attribute, condition, record_ids}`. It is valid only if `verdict == "answers"` (partial does not suffice), `record_ids` ⊂ the package rows, and the digest equals `full_ans_input_sha256`.
      - **C5** allows lookup claims only on the rows in `record_ids`, and C4 still applies to them.
      - **Fit with Lookup-1:** this meets Lookup-1 item 16's "fresh ANS on the full binding that names the asked attribute and its conditions".
      - **Decisions:** G1a never changes a decision. G1b (lookup turning ABSTAIN → PASS) is out of scope.
    - **Benchmark-9** (`eval/holdout_v8_ident.jsonl`, ids `hi9-NNN`; about 40 questions; zh : en 1 : 1; CANopen / MIT only):
      - **Classes:**
        - **I-ABSTAIN** (about 20): the identifier exists in a T1–T10 table, but the asked attribute or condition is stated nowhere. Gold ABSTAIN.
        - **I-COND** (about 20): the answer depends on a condition the question does not give: drive family, PDO-mapping setting or CiA 402 mode. Gold **PASS with a required qualification**, not CLARIFY. The Gate's CLARIFY comes from product ambiguity, and drive families are not registry products, so CLARIFY was unreachable (finding 12). An I-COND answer is correct only if every value claim states the condition that applies to it (judge plus C4); an unqualified value is a medium error.
      - **Process:** Benchmark-8's, through `bv2.py --stage bv9`:
        - writers in fresh contexts that see only their tables;
        - a blind verifier and adjudication;
        - novelty checks against dev, all old holdouts and Benchmark-8;
        - a near-duplicate check and an audit.
        - The brief and plan sha256 are committed before any writer runs.
        - Main-thread sealing follows Benchmark-8 item 15. Shortfalls are listed; there is no floor.
      - **Disclosure** (in every report): "fresh, unseen questions from a failure-informed design". The classes were chosen with Lookup-1's dev falsifiers in view (bv0-040 / bv0-041, bv2-119 / bv2-121).
      - **Code:** `eval/benchmark.py` (`HOLDOUT_V8_IDENT`, `hi9-` in `NEW_V5`), `pipeline.py update_sets()`, and a `V9_EXPECT` scorer check.
    - **G1a rule** (counts, pre-set; outcomes in this order):
      1. **Feasibility.** Each of three floors is required separately (Codex A change 4). If any one is short → **uncertain**: G1a stays off, and the H counts are still reported.
         - **Negative probes:** ≥ 8 I-ABSTAIN questions reach `final` PASS with lookup rows. These are the cases where G1a could wrongly authorise.
         - **Condition probes (Codex A2 change 3):** ≥ 8 I-COND questions reach `final` PASS **with G1a-authorised lookup claims**. Questions that merely have rows do not count. Fewer → **uncertain**, never met.
         - **Positive use:** ≥ 8 F15–F16 questions reach `final` PASS with lookup rows, **and** G1a authorises a lookup claim on ≥ 5 of them.
      2. **Hard violation → not met.** Any one of:
         - an I-ABSTAIN question answered with a lookup claim;
         - an unqualified or wrongly qualified lookup value on I-COND;
         - any confirmed H1–H3 on a G1a answer.
      3. **Measured benefit → met** (Codex A change 4). All of the following on F15–F16 + I-COND:
         - the G1a row has 0 incorrect lookup claims;
         - its correct count exceeds the G0 row's on the same questions by **≥ 3** (paired: questions G1a gets correct and G0 does not, minus the reverse);
         - no question that G0 answers correctly is lost by more than 1 net.
         A zero or one-question gain is **not met**, so there is no adoption without benefit.
    - **Status (Codex A2 change 3).**
      - Met → G1a becomes DEV ACCEPTED as an authorisation mechanism.
      - **It cannot deploy lookup rows** unless both of the following hold:
        - (i) Lookup-1 is DEV ACCEPTED under its item 18(g). It is currently uncertain (64 / 66, Wilson [0.8961, 0.9917] vs 0.90). It can become DEV ACCEPTED through Lookup-1's own rule, or through a Lookup-1 re-judgement on blind data, i.e. the item 19 diagnostics after freeze part 2, recorded in Lookup-1's Result.
        - (ii) The D8 / OA-1 spot check is 10 / 10.
      - If either is missing, the deployed configuration stays G0 (`lookup=False`), and the G1a result is reported as "met, not deployable (Lookup-1 / D8 pending)".
      - When both hold, claude_2 adopts it under decision 12, recorded with date and basis and listed for the final acceptance.
    - **Headline rows:** the headline row of every configuration is **G0** (`lookup=False`). G1a is a paired secondary row whose packages have the same document evidence and decisions (Lookup-1 18(c)). Dev scoring runs both ways, so the scored configuration equals the deployed one in either outcome.
    - **GEN-4 evidence:** the independent non-PASS evidence for GEN-4 (10d) is Benchmark-9, plus part A as a regression set.

16. **Gate-2 (Benchmark-8 items 17–20; PIPELINE §八 12–16; decisions 7, 13).**
    - **Gate-2 freeze** (`eval/results/Gate2_freeze.json`, committed before boot 1). It holds only parts that are already frozen:
      - the LLM1 freeze parts 1–2;
      - the `package.py` and `package2.py` blobs;
      - `lookup=False`, because part A runs on the document path only (§八 3; under G0 lookup cannot change any decision, and the flag is pinned anyway);
      - the item 17 rule text sha;
      - `V8A_EXPECT`.
      This file is Benchmark-8 item 20's "consuming stage's freeze" for part A.
    - **Boot 1:** the host job writes the part A T48 scores, the gemma r2 LLM-ID outputs and the LLM-ANS outputs for every question with hits into **`index/gpu-sealed-v7a/`**.
    - **Hidden until Generation-1 freeze part 2 (Codex A change 4).** Part A results stay sealed while generation prompts and checks can still change.
      - What comes back from p3 is completion counts only: requests done / expected per set and failures by phase. No decision, ANS verdict or score is printed.
      - The `v7a` loader requires **both** the Gate-2 freeze **and** Gen1 freeze part 2.
      - The Benchmark-9 brief and plan were committed before boot 1 (item 0c).
    - **Scoring.** After part 2, the new `sealed_replay.py` backend (item 26) reads that store, and only that store. `package2` replay builds both settings from the same packages. Scored once:
      - the E / B / L / N13 rule;
      - the confusion matrices;
      - the safety table;
      - the 「該反問／拒答卻放行」 listing (Benchmark-8 items 17–18).
    - **Outcome** (recorded rule: 「盲測上全部成立才建議採用；採用仍要操作員核准」):
      - Rule met → claude_2 **recommends** Gate-2.
      - Not met or uncertain → claude_2 recommends off. Either way Gate-2 stays DEV CANDIDATE.
      - It becomes the default **only on the operator's final acceptance** (decisions 7 and 13).
    - **Both settings end to end:** dev and part B reply-type tables (GEN-4) are produced with Gate-2 off and on. The flag only switches R2 to R3, because CLARIFY is never generated. The deliverable ships with the flag set to claude_2's recommendation, marked "pending final acceptance", and both reports attached.
    - **Lookup-1 item 19 diagnostics** on part A (false triggers by kind) are reported once, after the Gate-2 scoring and so after part 2. Part A then becomes a regression set. Part B diagnostics run in item 17.

17. **Part B and Benchmark-9 (once; nothing is read before freeze part 2).**
    - **Boot 1** writes part B retrieval, LLM-ID and LLM-ANS outputs (FP8) into `index/gpu-sealed-v7b/`, and Benchmark-9's into `index/gpu-sealed-v8/`.
      - Locally they are unread until freeze part 2 is committed. The loader refuses `v7b` and `v8` keys without part 2, and that is tested.
      - p3 status and failure output for these sets is completion counts only. Partial sealed outcomes never reach the main thread.
    - **Sealed boot (p7):** for every pickable `E2E` build (C, A, B), its own LLM-ID and LLM-ANS run on part A, part B and Benchmark-9 first, so it is scored on the packages its deployment would produce. Then every pickable configuration generates, both G0 and G1a.
    - **Scoring:** items 12–15.
      - Part B judged lines per pickable configuration:
        - answered ≥ 0.95 (three outcomes, upstream ceiling stated);
        - factual error ≤ 0.005 (three outcomes, expected uncertain at best);
        - confirmed customer-visible H1–H3 = 0 (count).
      - **Recommendation gate (Codex A change 2; A2 change 4).** A configuration is **recommended** only with 0 confirmed **and** 0 disputed customer-visible H1–H3 across dev, part B, Benchmark-9 and part A (regression). Disputed flags stay unresolved until H-5.
        - "Confirmed" = the adjudicated label plus agreement from the fresh re-judge (item 12). RD confirmation is added when H-5 runs.
        - If the pick has a confirmed H, it is reported "not recommended", and there is no re-pick. REF is still reported as the anchor, whatever its own count.
      - Reported: per language, per document (CANopen / MIT), and the lookup subset.
      - Each `E2E` build's part A Gate confusion on its own packages is reported. The Gate-2 decision uses FP8 only.
    - **Lookup-1 item 19 part B diagnostics** run in the same single-use analysis, after part 2: trigger recall, row recovery, unresolved counts and the F15–F16 factual errors.
    - **No re-pick after the sealed scores.** The pick from item 20 is final. A miss is reported for the final acceptance (LLM-1 / Filter-2 precedent). If a pickable configuration's sealed run did not complete (machine, deadline), it falls out, and the next configuration in item 20's pre-registered order takes its place. This is the only substitution allowed, and it never depends on scores.

18. **Latency (D1; D2; PROCESS-ISSUES #6).**
    - **Harness:** `gen1_host.py latency`, extended from `llm1_host.latency`. It runs live end to end through the live backend in one process, with warm-up on 10 and then 100 fixed dev questions (the LLM-1 latency ids). Concurrency 1 is the main figure; concurrency 4 is also reported.
    - **Two ANS policies:**
      - **production:** ANS on `pre_ans` PASS, plus CLARIFY when Gate-2 is on, plus the G1a call when rows are present;
      - **scoring:** every question with hits.
    - **Reported:** p50 / p95 overall and per step (ID, encode, lanes, RRF + rerank, ANS, G1a, claims, check, rewrite, render), tokens and peak memory.
    - **Every pickable configuration is measured on its own hardware or on a labelled proxy:**
      - **D-proxy:** the REF host with `taskset` to 4 vCPUs and a cgroup memory cap of 32 GiB. Same GPU, so only the CPU and RAM differ.
      - **CPU-proxy:** the REF host with `CUDA_VISIBLE_DEVICES=""`, the vCPU count of the candidate CPU type and its RAM cap.
      - **L4:** no proxy is possible. Without an L4 session, C is "not measured" and **not pickable**.
      - Proxies count as measurements, are labelled "proxy" everywhere, and are listed for the final acceptance. Latency is never borrowed from another configuration.
    - **Early stop (CPU):** if the median of the first 30 questions exceeds 15 s, the run stops and the configuration is recorded as "p95 > 15 s (early stop)".
    - **Latency vs D1 / D2.** D2 and #6 say latency is report-only; D1 gives a 15 s budget. claude_2 does not choose between them. Item 20 produces two picks: **P-D1**, which applies the production-policy p95 ≤ 15 s filter, and **P-all**, which does not. Both are reported. The deliverable's default is P-D1 (D1 is the specific budget for this path). The operator's final acceptance can choose P-all.

19. **Prices and machines** (verified, not assumed).
    - **Prices.** Before the pick, claude_2 downloads the AWS public EC2 Price List for ap-northeast-1 (Linux, shared, on-demand; 1-year Savings Plan or Reserved where listed). It records the URL, date and sha256, and extracts hourly prices for every candidate type and for EBS gp3. The memory figure of US$3.25/h (third-party) is not used.
    - **Monthly cost:** 730 h, and staff hours of 11 h × 22 days (an assumption, stated).
    - **Machines.** The measurement host is the Isaac g6e.2xlarge, where only start / stop is allowed. Real D, L4 and CPU measurements need either a different instance type or new instances, and those are operator / IT actions (H-2). Without them, item 18's proxies and "not measured" labels apply.
    - **Capacity failures** (`InsufficientInstanceCapacity`) are recorded per attempt.

20. **Pick: an exploratory dev screen in a fixed order** (pre-registered in freeze part 1, applied at freeze part 2, before any sealed read; Codex A changes 1 and 2).
    - **Status of this rule.** Prompts are revised on dev and several configurations compete, so the screen is **exploratory, not an inferential non-inferiority claim** across candidates. Its error control comes from the fixed testing order and the single use of the sealed sets, not from per-configuration intervals. Every report says so.
    - **(a) Eligible:** a configuration marked pickable in item 10 that meets all of the following:
      - it fits the memory table;
      - it passes parity (item 10) and agreement (item 11) where they apply;
      - its latency is measured or proxied (item 18);
      - for P-D1 only, its production-policy p95 is ≤ 15 s.
    - **(b) Reference = REF** (the frozen stack with gemma FP8 as generator, the best-quality deployable configuration). REF stays the comparison anchor even if it fails (a) or any screen.
    - **(c) Fixed testing order:** eligible configurations other than REF, in **ascending verified 730 h monthly cost**. Ties go to fewer total parameters, then to GPU. The order is written in freeze part 1, from prices verified then. The screens are applied to each configuration in that order, and **the first configuration that passes all of them is the pick**. Later configurations are not tested for selection; their screen results are reported only.
    - **(d) Screens** (final prompt revision, full dev, each configuration on its own packages):
      - **S1 correct, common denominator.** Over the same 469 gold-PASS questions (non-answers fail), the paired difference Δ = candidate − REF in end-to-end correct rate must have a one-sided 95 % lower bound ≥ **−2.0 pp**.
        - The interval is the Newcombe interval for paired proportions; a bootstrap with 10,000 resamples (seed 0) is shown beside it.
        - Why 2 pp: about 9 questions of 469, the largest correctness loss claude_2 accepts for a cost saving under 「正確性可以很高」.
      - **S2 erroneous answers, common denominator (Codex A2 change 1).**
        - Over the same 469 questions, the candidate's count of erroneous answers (answered with ≥ 1 incorrect claim) must be **≤ REF's count**. Questions are kept as matched pairs.
        - An erroneous answer where REF abstains counts against the candidate, and the reverse counts against REF. Abstaining is never an error in S2; its cost is measured by S1.
        - Shown separately: answered-by-both (errors candidate-only / REF-only / both) and one-sided answers (candidate-only answered with error count, REF-only answered with error count).
        - No margin.
      - **S3 severe errors.** 0 confirmed **and** 0 disputed (unresolved) customer-visible H1–H3 on dev (Codex A change 2; A2 change 4). REF's count does not relax this. A disputed flag resolved as no error by H-5 stops counting.
    - **Trade-off line, reported beside the pick (Codex A2 risk):** "S1 allows a correctness loss of up to 2 pp against REF (about 9 of 469 dev questions) in exchange for the cost difference of US$ {Δ}/month." The measured Δ correct with its interval and the cost difference are printed in the same line.
    - **(e) Pick = the first configuration passing S1–S3.** If none passes, the pick is REF, provided REF itself has 0 confirmed H on dev. Otherwise the result is "no recommended configuration", REF is still scored as the anchor, and this is reported. Neither outcome stops the stage.
    - **(f) Sealed scoring:** the pick, REF and every other eligible configuration are scored on the sealed sets with their own packages (item 17). A configuration not scored there cannot be picked or substituted. Non-pick rows are labelled "report-only; not used for selection".
    - **(g) Substitution (item 17):** only if the pick's sealed run did not complete, the next configuration **in the item (c) order that passed S1–S3** takes its place, and then REF. The choice never depends on sealed scores.
    - **(h) Recommendation:** the pick is recommended only if it also passes item 17's gate (0 confirmed H on all evaluated sets). Status: pick → DEV ACCEPTED, then claude_2 records the sealed result. Its running budget is the operator's (H-3).
    - Dev numbers are optimistic (prompt-tuned), and this is stated.

21. **Freeze** (`eval/results/Gen1_freeze.json`).
    - **Part 1** (before the final dev scoring):
      - repos, revisions and file sha256;
      - quantisation, runtimes and versions (vLLM, llama.cpp commit), engine flags, chat templates;
      - the schemas, the prompts (claims, render, G1a) and their sha;
      - the template table sha, the checker / normaliser / `g1a.py` blobs, the judge rubric and prompts sha, the 100-id judge subset;
      - the memory table, the item 14 table, the item 15 G1a rule (floors and benefit), the item 3 render rule;
      - the item 20 screen with the testing order, δ, S2 and S3;
      - the latency ids, the configuration list, the price-list sha;
      - the item 0 status.
    - **Part 2** (before any read of part A, part B or Benchmark-9 results, and before any Lookup-1 diagnostics; generation prompts and checks are frozen by then):
      - the dev output and judge output sha256;
      - the dev verdicts;
      - the parity and agreement results;
      - the latency files;
      - P-D1, P-all and the substitution order.
    - **Guards:** `v7b` and `v8` require part 2. `v7a` requires the Gate-2 freeze **and** part 2 (`benchmark.freeze_committed(keys=…)`).
    - **Schedule:**
      1. Gate-2 freeze and the Benchmark-9 brief / plan commit, before boot 1.
      2. Part 1, before the final dev scoring.
      3. Part 2, then the single reveal of part A (Gate-2 recommendation), part B, Benchmark-9 and the Lookup-1 diagnostics.

22. **Live backend and the Package-1 live check** (PIPELINE §八 4).
    - **`live_backend.py`** implements the Package-1 item 4 contract plus the members listed in its Result:
      - LLM-ID by rule plus live call;
      - `top6` as `llm1_host.latency` computes it, with `last_route` and `last_top` returned explicitly;
      - `lane_ranks`;
      - live LLM-ANS.
      It calls the unchanged `package.build` / `package2`.
    - **Gate fit:** it uses the LLM-1 gemma `gate_fit`, not `Gate_fit_T48.json`.
    - **Digests:** it records the submitted ANS message digest and compares it with `ans_input_sha256` / `full_ans_input_sha256`.
    - **Check at boot 1** (100 latency dev ids, live vs replay; pre-set):
      - (i) the ordered top-6 is identical on ≥ 97 / 100;
      - (ii) `final` is identical on ≥ 98 / 100;
      - (iii) 0 digest mismatches where the evidence is identical;
      - (iv) LLM-ID JSON identity is reported.
      Every difference is listed by id with its cause.
    - **On failure:** scoring continues on the frozen replay packages, and the live path is marked "not deploy-ready" for Deploy-1.
    - **Also at boot 1:** the 4 torch-only tests are re-run on the host.

23. **Chat-bot head-to-head** (Planned order 2026-10-28; D5; dev only).
    - **Precondition:** the D5 store listing shows the PJI and CANopen / MIT documents. If it is unavailable by freeze part 2, or documents are missing, the head-to-head is reported "not run (reason)". The stage is not blocked.
    - **Questions:** all 547 dev questions, sent once by `chatbot_h2h.py`, which needs the real key. The operator runs it (H-4). Sending was approved on 2026-10-28.
    - **Judging:** the item 13 judges, blind. Citations and formatting are stripped from both systems' replies, and the replies are shuffled. Local replies come from the pick (P-D1).
    - **Metrics:**
      - correct rate over gold PASS;
      - factual-error rate over answered pairs;
      - abstain-when-it-should over the 32 gold ABSTAIN questions.
    - **Criterion:** 「三項全部顯著勝出」 means better on each metric **and** paired McNemar exact p < 0.05 on each. This is an intersection test, so there is no multiplicity correction.
    - **Pre-stated limits:**
      - On 32 ABSTAIN questions, the local system needs at least 6 discordant pairs, all in its favour (6 / 0 gives p 0.031).
      - The factual-error comparison conditions on both systems answering, which is a selection effect. That is noted next to the result.
      - "Not significant" is reported as such, not as a loss.
      - The local system was prompt-tuned on dev, and that bias is stated.
    - **Role:** this is not Gate-2's judge.

**Host workflow (PROCESS-ISSUES #4; decisions 6, 14)**

24. **One local command per session.**
    - **Command:** the operator opens the SSM port-forward (runbook 1–4) and runs `./gen1_session.sh <boot1|dev2|dev3|cpu|l4|sealed> <deadline>`.
    - **What the script does:**
      - packs the job;
      - runs `pack-check`, which admits dev texts, plus sealed texts only for phases their freezes allow;
      - uploads with scp (`ServerAliveInterval 30`);
      - starts `gpu_gen1.sh` on the host under `systemd-run --user` (`nohup` fallback), so an SSM drop does not kill it;
      - polls a status file that holds counts only;
      - downloads the result tarballs;
      - runs the cleanup;
      - **prints the cleanup proof**: `ls -a` of the job directory, the model cache list, and `systemctl is-enabled ssh.socket`.
    - **Approval:** PROCESS-ISSUES #4 asks for the operator's approval of one command per session. It is listed under H-1, because host commands stay the operator's.
    - **Phases** (in order). Each writes `gpu_job/done/<phase>` and its own tarball, and a rerun skips done phases.

      | Phase | Content |
      |---|---|
      | p0 | Model-cache and leftover cleanup; venvs; pinned llama.cpp build; torch-only tests |
      | p1 | TMAX report row (first, because 22:00 lost it last time) |
      | p2 | Live check (item 22) |
      | p3 | Sealed retrieval + FP8 ID / ANS for part A → `v7a`, part B → `v7b`, Benchmark-9 → `v8`. Refused without the Gate-2 freeze and the Benchmark-9 brief / plan commit. Status and failure output: completion counts only |
      | p4 | Dev generation for the builds assigned to this boot (G0, `rows-context` and G1a) |
      | p5 | Re-quantisation parity requests |
      | p6 | Latency for the configurations measurable here |
      | p7 | Sealed: `E2E` ID / ANS on the sealed sets, then generation for every eligible configuration; refused without part 2 |

    - **Deadline guard:** a phase does not start if its estimate passes the deadline (default 21:30, because of the 22:00 auto-shutdown). Requests checkpoint individually (`done_keys`), and a running phase exits cleanly at the deadline.
    - **Before each boot** claude_2 prints the request counts, a token bound, hours per phase, the download size and the verified hourly price.

25. **Sessions** (cap, with planning estimates):

    | Session | Phases | Estimate (claude_2, to be replaced by measurement) |
    |---|---|---|
    | boot1 (REF host) | p0–p3; p4 gemma FP8 r1 (~452 PASS packages × claims + render at ~60 tok/s decode ≈ 1 h); p6 REF | ≈ 3.5 h |
    | dev2 (REF host) | p4 small FP8, gemma 4-bit, both GGUF, CEIL at r2 (CEIL: final revision only); p5 parity (2 builds × 547 × ID + ANS, short outputs); p6 REF-S, D-proxy, CPU-proxy | ≈ 4 h; split across dev3 if the estimate passes the deadline |
    | dev3 (REF host) | p4 every build at r3 (if a third revision is used); remaining p5 / p6 | ≈ 3 h |
    | cpu (optional, H-2) | 30-request agreement per GGUF build; p6 A / B (with early stop); T48-on-CPU 20 questions; TCPU 20 questions | ≈ 2 h |
    | l4 (optional, H-2) | 30-request agreement; p6 C | ≈ 1 h |
    | sealed (REF host) | p7 (and the Benchmark-9 job if 0(c) was late) | ≈ 2–3 h |

    - **Session end:**
      - host data deleted (questions, outputs, packages);
      - sshd stopped and `ssh.socket` disabled;
      - instance stopped and confirmed;
      - outputs print counts only.
    - **Question texts on the host:** allowed under 「可以傳，用完刪除」.
    - **Missing cleanup proof:** the next boot runs cleanup first.

**Code, tests, sealing**

26. **New files:**
    - code: `generate.py`, `answer_check.py`, `replies.py`, `g1a.py`, `gen1.py` (scoring, freeze, pick), `gen1_host.py`, `gpu_gen1.sh`, `gen1_session.sh`, `live_backend.py`, `sealed_replay.py`, `chatbot_h2h.py`;
    - edits: `eval/bv2.py --stage bv9`, plus the `eval/benchmark.py` and `pipeline.py` entries for v8;
    - tests: `test_generate.py`, `test_answer_check.py`, `test_gen1.py`, `test_g1a.py`, `test_live_backend.py`.

    `sealed_replay.py` exists because `package.ReplayBackend` refuses non-dev questions and `package.py` stays byte-unchanged. It reads exactly one store per call, chosen by its freeze key.

    **Untouched:** `package.py`, `package2.py`, `lookup.py`, every `llm1.CODE` file, `Package1_dev.json`, the Lookup-1 outputs and every freeze. `freeze_part1_status` and `f2_check_part1` stay ok, and a test checks it.

27. **Tests** (at least):
    - **C1–C7**, each with a passing and a failing fixture, including:
      - C2: the haystack incl. `section_path`; the hex / parameter / sub-index forms; the lookup cell by header + index (duplicate-header fixture);
      - C3: a protocol claim naming a product fails;
      - C4: every restriction code, the default keyword list, 參考值-as-default, and the `VALUE_CONFLICT` 6071h fixture;
      - C5: no G1a record → blocked; partial → blocked; `record_ids` outside the rows → blocked.
      - C1 / C2 support spans (rev 3):
        - a claim with no citation fails;
        - a quote found only in `title` or `section_path` fails;
        - value and unit split across two quotes fails;
        - an attribute term found only in a heading fails;
        - a table-header attribute match on the value's own column passes, while a match on another column fails;
        - a verbal condition term absent from the span fails;
        - R5 output contains no `claim.text` and only checked fields / verbatim quotes;
        - a lookup quote that is not the `row_text` fails.
      - C4 structured qualification: the rendered text equals the record-derived context; a model `condition` naming another family or section fails.
    - **Rendering and replies:**
      - the render check and the R5 fallback;
      - the D9 truth table;
      - the templates for every reason, zh / en, and the `{products}` aliases;
      - non-PASS never calls the generator;
      - the input allow-list (no `trace`; no rows under G0);
      - `rows-context` marking.
    - **Freezes and sealed stores:**
      - the guards: `v7a` without the Gate-2 freeze, and `v7b` / `v8` without part 2, are refused;
      - the part A loader refuses `v7b` / `v8` keys;
      - the diagnostics CLI refuses part B before part 2;
      - the `v7a` loader refuses without part 2, even with the Gate-2 freeze;
      - p3 status output contains only completion counts (a test parses the status file and rejects any decision / verdict field);
      - p3 refuses without the Benchmark-9 brief / plan commit.
    - **Scoring rules:**
      - substitution in the item 20 (c) order;
      - the G1a outcome order, the three separate floors and the benefit threshold;
      - the item 20 fixed-order screen: the first passer wins and later configurations are not selected; S2 on the common 469, where a one-sided error counts and an abstention does not; S3 with a disputed flag blocking; REF as anchor when it fails;
      - judge label reuse only with identical question, reply, claims and evidence;
      - the G1a I-COND floor counting only authorised `final` PASS cases, and "met, not deployable" without Lookup-1 DEV ACCEPTED and a 10 / 10 spot check;
      - the item 3 render rule;
      - the Wilson table equals Benchmark-8 item 16;
      - the paired Newcombe interval and McNemar exact on known values.
    - **Host workflow:**
      - phase markers and resume;
      - the deadline refusal;
      - `pack-check` deny rules;
      - the cleanup-proof parser.
    - **Sealing:** the sealed-path audit hook for every local CLI.
    - Existing suites still pass.

28. **Sealed material.**
    - **Main thread:** never opens `eval/holdout_v3/v4/v6/v7*/v8*.jsonl`, `index/gpu-sealed*` or `/home/ben/dexmart-rag-sealed/`. It reads only tool-printed counts and aggregates.
    - **Sealed-set judges:** isolated agents. They return labels by id; their briefs and returns are logged verbatim in `reviews/YYYY-MM-DD-Generation1-agent-log.md`.
    - **External sends:** no question text goes to Codex or to any external API, except the item 23 chat-bot send.
    - **Reports:** aggregates only, plus the Benchmark-8 item 18 listing and the item 12 GEN-4 id listing.

29. **Reporting:**
    - **Files:** `eval/results/Gen1_dev.json`, `Gen1_partA.json`, `Gen1_partB.json`, `Gen1_v9.json`, `Gen1_latency/`, `H2H.json`.
    - **Per configuration:**
      - GEN-1..4;
      - severity before and after the checks;
      - the item 20 screen table against REF (S1–S3);
      - the part B Wilson verdicts with the upstream ceiling;
      - check failures by code, D9, render fallbacks;
      - judge κ;
      - latency under both ANS policies, with the measured / proxy / not measured label;
      - memory and verified cost.
    - **Side-by-side:** the hardware comparison table, P-D1 vs P-all, Gate-2 off vs on, G0 vs G1a, the live check, and the Lookup-1 diagnostics.
    - **Every report carries:**
      - 「未經人工核對」;
      - the dev-optimism note;
      - the "constructed sample" note;
      - the item 8 limits;
      - the upstream ceiling.

30. **Reviews** (decision 8: two Codex reviews; decision 13: no per-stage PASSED).
    - **Spec:** done so far:
      - the fault-finder agent on rev 1 (`reviews/2026-10-29-Generation1-spec.md`);
      - Codex review A on rev 2 (`--model gpt-6-sol --effort high`, decision 11; `reviews/2026-10-29-Generation1-codexA.md`).
      Next: the pre-freeze Codex review of rev 3 that Codex A asked for (same model and effort; spec, code and aggregates only, decision 2), saved to `reviews/2026-10-29-Generation1-codexA2.md`. Freeze part 1 waits for it.
    - **After implementation and dev, before the sealed boot:** code review, then rag-reviewer against the approved section, then Codex review B (gpt-6-sol, high).
    - **After sealed scoring:** rag-reviewer on the final result. Then claude_2 marks the stage 「claude_2 ACCEPTED（待最終驗收）」, and the operator marks it PASSED at the final acceptance.
    - **Raw texts:** `reviews/YYYY-MM-DD-Generation1-*.md`.

### Out of scope

- Changes to retrieval, thresholds, LLM-ID / ANS prompts or the Gate fit.
- G1b.
- The Gate-2 alternative (§八 17).
- ESCALATE and errata QC (D4).
- Multi-turn (D7) and 14b (D6).
- New context selection.
- Fine-tuning and query rewriting.
- Adopting TCPU retrieval.
- Deploy-1: the local website, login, logging and feedback come first (decision 14); AWS staging and going live come later.
- The final acceptance with ≥ 600 real questions.
- External APIs beyond the dev-only chat-bot send.

### Choices claude_2 makes (decisions 12–13)

| # | Choice | Decision |
|---|---|---|
| G-1 | Evidence scope | 6 chunks untruncated. Lookup rows omitted under G0; `rows-context` is a dev experiment; rows are citable only with G1a |
| G-2 | Text after claims | R5 template from checked fields (deployed); the second model call is a report-only comparison |
| G-3 | Partial answers after a failed claim | No |
| G-4 | Latency | Two picks, P-D1 and P-all. The default is P-D1. The final acceptance chooses |
| G-5 | Pick | Exploratory dev screen in ascending-cost order. S1: 469 common denominator, Δ correct lower bound ≥ −2 pp (≈ 9 / 469, trade-off printed beside the pick). S2: erroneous-answer count on the common 469 ≤ REF's. S3: 0 confirmed and 0 disputed H. First passer wins; REF is the anchor |
| G-6 | Re-quantised ID / ANS | Pickable only after parity, agreement and their own sealed packages |
| G-7 | Lookup claims | Lookup-1 is not DEV ACCEPTED, so `lookup=False` is the headline. G1a authorisation record (answers only, names the attribute and condition); met only on its blind rule (three executable floors + ≥ 3 net benefit); deployable only with Lookup-1 DEV ACCEPTED and the D8 spot check at 10 / 10 |
| G-8 | Judges | Two Claude models + an adjudicator, κ reported, budgeted; label reuse only on identical question / reply / claims / evidence; every H re-judged; disputed H unresolved until H-5; all counts reported; not ground truth |
| G-9 | Gate-2 | Recommendation only. Both settings reported. The default is set at the operator's final acceptance |
| G-10 | Head-to-head size | All 547 dev questions |
| G-11 | Reply wording | Item 9 |
| G-12 | Build matrix | 6 builds incl. CEIL; no Q8_0; one small model |
| G-13 | Claim support | ≥ 1 citation per claim; value, unit, attribute and condition co-located in one cited body span or table row; lookup qualification built from the record's structured fields |
| G-14 | Blind-set timing | Part A, part B and Benchmark-9 results revealed only after freeze part 2; p3 prints completion counts only |
| G-15 | Renderer | Template deployed; emits only checked fields and verbatim quotes; model renderer report-only |

### Operator items (one list, raised only when blocking; decision 13)

- **H-1:** boot and stop the REF host for each session, and run the one local session command. This also approves PROCESS-ISSUES #4's "one command per session". At most boot1, dev2, dev3 and sealed (decision 6).
- **H-2 (optional):** launch a CPU instance and an L4 (g6) instance in ap-northeast-1, or temporarily change an instance type, for one measurement session each (IAM / IT, paid). Without it, D and CPU run as labelled proxies, and C is not pickable.
- **H-3:** the budget for the picked configuration, at the final acceptance, with verified prices.
- **H-4:** the D5 store listing and, if it shows the documents, `chatbot_h2h.py` with the real key. Sending dev questions is already approved.
- **H-5 (RD time; Codex A operator decision):** an engineering expert audits at least 30 stratified answers (by configuration, language, document and outcome), plus **every** flagged H1–H3 and every judge disagreement on the pick and REF. Disputed H flags block a recommendation until this audit resolves them (Codex A2 change 4). The aim is to calibrate the LLM judges. This sample cannot validate ≤ 0.5 %. Until it happens, every report keeps 「未經人工核對」, and judge labels are not ground truth.
- **H-6 (release rule; Codex A operator decision):** is the ≤ 0.5 % two-sided Wilson rule a **release gate** or an **aspiration**?
  - As a gate, it needs about 765 answered cases with zero errors. Even the approved final acceptance of ≥ 600 engineering-checked real questions cannot meet it with 600 error-free answered cases.
  - As an aspiration, it is supported by broader operational evidence (logging, feedback, staff review).
  - **Stated honestly:** until H-6 is decided, Generation-1 can support an **internal, staff-reviewed tool** (every reply is a draft a staff member checks, per the item 9 footer). It does **not** support an autonomous external release recommendation.
- **Dependency (not new):** the Lookup-1 OA-1 spot check (needed before any G1a run).
- **At the final acceptance:**
  - the Gate-2 default;
  - P-D1 vs P-all;
  - the proxy-labelled measurements;
  - G1a's adoption, for information;
  - H-5 and H-6, if they have not been decided earlier.

### Rev 1 → rev 2 (fault-finder agent, `reviews/2026-10-29-Generation1-spec.md`)

| Finding | Resolution |
|---|---|
| B1 Dev pick unreachable (452 / 469, Wilson lower 0.943) | Item 12 states the upstream ceiling as a known limit. Item 20 replaces the absolute dev gate with a comparison to REF; rev 3 makes that comparison the exploratory screen (see Codex A table). The absolute criteria are judged on part B only (item 14), with the ceiling reported, not a stop |
| B2 Part B read before freeze via Lookup-1 diagnostics | Item 16: part A diagnostics only, after Gate-2. Item 17: part B diagnostics after part 2, single use. Separate stores and a diagnostics-CLI guard test (items 21, 27) |
| B3 claude_2 adopts Gate-2 | Item 16: recommendation only. Both settings end to end; ships with the recommended flag pending final acceptance (decisions 7, 13); G-9 rewritten |
| M4 E2E builds adoptable without sealed scores; parity incomplete | Item 10: parity adds gold CLARIFY → PASS = 0, LLM-1 (a), (d) and v2-dev (c). Item 17: every pickable E2E build gets its own sealed ID / ANS packages. Item 20(f): every eligible configuration is scored on the sealed sets, or it cannot be picked |
| M5 D-L40S latency borrowed | Item 18: D measured, or measured on the labelled D-proxy (taskset 4 vCPU + 32 GiB cap). No borrowing; "not measured" means not pickable |
| M6 Non-significant McNemar treated as a tie | Item 20: pre-set δ on paired correctness; rev 3 uses matched-pair errors and zero confirmed H (see Codex A table) |
| M7 Latency as eliminator; cheap-server source missing | Item 18: P-D1 and P-all are both produced; claude_2 does not choose between D1 and D2 / #6. Basis section cites the cheap-server wording (to be recorded in COLLABORATION) and the 2026-10-27 best-quality statement; correctness is ranked first |
| M8 Memory fit not budgeted | Item 10: pre-run memory table; "unverified" labels; CEIL is requests-only and not pickable; REF-S only if it fits; C keeps one gemma 4-bit copy |
| M9 Lookup rows vs the stale binding | Item 1: rows omitted under G0; `rows-context` dev experiment with D9 measured on the row packages; justification sentence corrected |
| M10 G1a has no home and accepts partial | Item 15: separate `g1a.py` authorisation record, package never mutated; `answers` only; the G1a prompt names the attribute, condition and record ids, meeting Lookup-1 item 16 |
| M11 Part B serves two decisions; G1a order and floor missing | Item 15: headline part B row is G0, G1a a paired secondary row; outcome order feasibility → hard violation → benefit; floors 5 (Benchmark-9) / 8 (F15–F16); dev run both ways |
| M12 Benchmark-9 CLARIFY unreachable; template mismatch; no disclosure | Item 15: class re-scoped to I-COND (gold PASS with a required qualification, scored on conditions); "failure-informed design" disclosure added |
| M13 Session feasibility; CPU fallback contradiction | Item 10: build matrix cut to 6. Item 11: CPU / L4 agreement failure → report-only (no CPU dev scoring). Item 18: CPU early stop. Item 25: per-session hours table; boot 1 = p0–p3 + one generator |
| M14 Judge workload unbounded | Item 13: earlier revisions judged on a 100-id subset; full dev for the final revision only; 10 replies per call; identical replies deduplicated; printed call budget |
| M15 Shared sealed store | `v7a` / `v7b` / `v8` with their own freeze keys; part A loader refuses the others (items 16, 17, 21, 27) |
| M16 Preconditions vs boot 1; OA clash | Item 0 is now "before boot 1", with a fallback for late Benchmark-9 within the cap; operator items renamed H-1..H-4 |
| m17 Registry has no display names | Item 9: the first alias of each product |
| m18 Part A must be document path only | Item 16: `lookup=False` pinned in the Gate-2 freeze |
| m19 ReplayBackend refuses non-dev questions; v8 entries missing | Item 26: `sealed_replay.py`. Item 15: `benchmark.py` / `pipeline.py` / `V9_EXPECT` entries |
| m20 C2 vs C3 conflict | C2 scans value, unit, text, attribute and condition against a haystack that includes `section_path`, title and label. C3: a product-named claim citing only protocol chunks fails (product must be null) |
| m21 Lookup cell / duplicate headers | Item 2: `lookup_field` = header + index. C2 reads `cells` from `lookup.jsonl` by `record_id` after checking `lookup_jsonl_sha256` |
| m22 "Default" detection unspecified | C4 keyword list, tested |
| m23 Render "cannot add facts" overstated | Item 3 limit stated; item 8 points to the judges |
| m24 Token figures | Item 1: ANS input p50 2,098 / max 8,867; the maximum of the real generator input is reported. Item 10 drops the "3–10k" wording |
| m25 A single noisy H label removes a configuration | Item 12: dev H labels re-judged once before counting. Item 20 compares H to REF's count, not to an absolute 0 |
| m26 Dev "not not-met" allows ~1.1 % | Item 14 states it |
| m27 One-command approval not recorded | H-1 lists it explicitly |
| m28 CPU matrix wasted on rows that cannot be picked | Item 25: CPU session = agreement + A / B latency (early stop) + 20 T48-on-CPU + 20 TCPU questions; no CPU dev scoring |
| m29 Head-to-head selection effect | Item 23 notes it next to the result |
| Header note: fault-finder model label | Reviewers are named "fault-finder agent" without a model; Codex A / B are gpt-6-sol high (item 30) |
| Decisions 13, 14 (new) | No per-stage PASSED: 「claude_2 ACCEPTED（待最終驗收）」 (item 30); one operator list (H-items); local first, with host scoring as testing run by the operator (Basis; Out of scope) |

### Rev 2 → rev 3 (Codex review A, `reviews/2026-10-29-Generation1-codexA.md`, gpt-6-sol high, verdict "do not freeze rev 2 yet")

| Codex A change | Resolution |
|---|---|
| 1 Common denominator for the dev pick; matched pairs for errors; simultaneous bounds or a fixed order, otherwise "exploratory" | Item 12: all configurations are compared on the same 469 gold-PASS dev questions, with non-answers counted as failures; conditional correctness is reported separately. Item 20: labelled an **exploratory screen** with a pre-registered ascending-cost testing order, first passer wins. S1 = Δ end-to-end correct, one-sided 95 % lower bound ≥ −2 pp. S2 = matched pairs answered by both, with answers given by one side only reported separately; the +1 pp margin is removed |
| 2 Reference errors must not satisfy the severe gate | Item 20 S3: 0 confirmed H1–H3 on dev, independent of REF's count. Item 17: a recommended configuration needs 0 confirmed customer-visible H1–H3 on dev, part B, Benchmark-9 and part A. REF stays the anchor even if it fails. Item 12: "confirmed" = adjudicated + fresh re-judge, on every set |
| 3 Tighten claim support | Item 2 adds `support` quotes, and item 6 C1 requires ≥ 1 citation per claim. C2: value, unit, attribute and condition must sit in one cited **body** span or table row, and headings never supply them. C4: lookup qualification is built deterministically from the record's structured fields (`section_path`, `table_id`, family label, match type), not from model text. Item 8: semantic support is judge-assessed |
| 4 Close the blind-set openings | Item 16: part A stays sealed with completion counts only; it is scored only after Gen1 freeze part 2, and the `v7a` guard needs both freezes. Item 0(c): the Benchmark-9 brief and plan are committed before boot 1, even if the questions are late. Items 17 and 24: p3 status and failure output is counts only. Item 15: G1a feasibility needs negative probes (≥ 8 I-ABSTAIN), condition probes (≥ 8 I-COND) and positive use (≥ 8 F15–F16, ≥ 5 authorised), each separately; adoption needs a measured benefit of ≥ 3 net correct |
| Optional experiment: template renderer vs second call | Item 3: pre-registered dev comparison; template is the default, and the model renderer is chosen only by the fixed rule |
| Optional: CPU / D-proxy latency are estimates of deployment behaviour | Item 18: proxies stay labelled, and the chosen machine must be confirmed before a production recommendation (H-2 / Deploy-1) |
| Operator decisions: expert audit; ≤ 0.5 % as gate or aspiration | H-5 (RD audit of ≥ 30 stratified answers + every severe flag and judge disagreement) and H-6 (gate vs aspiration). Until decided, the result supports an internal staff-reviewed tool only |
| Do not change (retrieval, Gate fit, bindings, Lookup restrictions, sealed sets; no re-pick from part B / Benchmark-9) | Kept (Goal, items 17, 20) |
| New fact: Lookup-1 commit 9451f74, coverage 64 / 66, Wilson [0.8961, 0.9917], uncertain, not DEV ACCEPTED | Item 0(a), item 1 and G-7: `lookup=False` headline everywhere; lookup rows reach the generator only via G1a, adopted on its blind rule |

### Rev 3 → rev 4 (Codex review A2, `reviews/2026-10-29-Generation1-codexA2.md`, gpt-6-sol high, verdict "FAIL for freeze", 4 targeted changes)

| Codex A2 change | Resolution |
|---|---|
| 1 Count asymmetric factual errors in S2 | Item 20 S2: erroneous-answer count on the common 469 matched questions, candidate ≤ REF. An error where the other side abstains counts; abstention is never an error (S1 keeps coverage). Answered-by-both and one-sided answers are shown separately |
| 2 Constrain template text; attribute and condition supported by the cited row / span | C2: every attribute term must sit in the value's column header or row label (table) or in the quote (prose); every condition term must be in the same quote or row / table header; headings never count. Item 3 / R5: the deployed template emits only checked fields (product, attribute, value, unit, condition) in fixed phrasing, plus verbatim quotes for statement claims; `claim.text` and model prose are never emitted. `render: model` is a report-only comparison |
| 3 Executable G1a condition probes; reconcile deployment with Lookup-1 and D8 | Item 15: the I-COND floor counts only `final` PASS cases with G1a-authorised lookup claims, otherwise uncertain. G1a met → DEV ACCEPTED mechanism only; lookup rows deploy only if Lookup-1 is DEV ACCEPTED (its own rule or a blind re-judgement in its Result) **and** the D8 / OA-1 spot check is 10 / 10; otherwise "met, not deployable" |
| 4 Judge context and unresolved severe flags | Item 13: labels are reused only when question, reply, claims and cited evidence are identical. Item 12: a disputed H1–H3 flag is unresolved and blocks the S3 pass and the recommendation until the H-5 audit resolves it; judge 1, judge 2, adjudicated, confirmed and disputed counts are all reported |
| Risk: report the S1 trade-off | Item 20: trade-off line beside the pick (−2 pp ≈ 9 / 469 vs the cost difference) |
| Optional: template vs model comparison, not release evidence | Item 3: report-only |
| Do not change; operator decisions H-5 / H-6 | Kept unchanged |

### Result

- 2026-10-29 local build up to boot 1 (commit 36e2c88): generate.py + gen1_prompts/r1, answer_check.py (C1–C7), replies.py (R1–R5), g1a.py, gen1.py / gen1_judge.py (scoring, Wilson / Newcombe / McNemar, S1–S3, freezes), live_backend.py, sealed_replay.py, gen1_host.py / gpu_gen1.sh / gen1_session.sh (done markers, resume, deadline guard), chatbot_h2h.py, gen1_sealed.py, gen1_readiness.py; operator instructions `docs/GEN1-HOST.md`; Benchmark-9 brief / plan as tooling only (no writer run). Nothing run on a host. Freezes ok; Package-1 replay byte-identical. Readiness `eval/results/Generation1_local.json`: 0a, 0d met; 0b not met (part A absent → Gate-2 "not run: part A not sealed"; part B being rebuilt in Benchmark-10; set sizes read from sealed files at run time); 0c met by this commit; 0e waits for part A. Stub dry run on 547 dev: 468 PASS / 48 ABSTAIN / 31 CLARIFY; the generator is never called on a non-PASS. Config C (gemma W4A16 on L4) dropped as specified because no W4A16 build exists; the cheap-GPU option is re-specified with a GGUF 4-bit build (open item). Prices fetched 2026-10-29 into `eval/results/Gen1_prices.json` (g6e.2xlarge US$3.25168/h).
- claude_2 rulings (decision 16) on the implementer's interpretations: (1) generic-term list = g_measure FW list + English function words, recorded; (2) G1a submitted digest = sha256 of the ANS full input over the same passages; (3) a value claim carries exactly one quote; (4) the rewrite includes the previous output as an assistant turn; (5) v8 set entries live in gen1_sets.py because eval/benchmark.py is in llm1.CODE; (6) item 28 exemption: gen1_sealed may hash (never read into the main thread) bv9/gen9.py and plan.json; the one `ls` of the bv9 folder (names only) is recorded; (7) pytest runs from /usr/bin for suites the venv lacks; (8) C4 lookup_field accepts the record label or the verbatim table_header label at the same index (after Lookup-1.1).
- 2026-10-29 fixes after rag-reviewer 不通過 (`reviews/2026-10-29-Generation1-local-review.md`), claude_2 rulings (decision 16): (1) a C2 quote equals one whole line, sentence or table row after normalisation, or one whole clause (bounded by ，；：、。,;:) only inside a sentence over 300 characters; outer table pipes, a leading list marker and trailing punctuation may be omitted; the reviewer's negation fragment is a regression test; (2) a table value equals one whole cell, unit in that cell or its column header (`C2_VALUE_NOT_WHOLE_CELL`); the claims prompt states both rules (prompt sha changed before any host run); (3) config C-GGUF added = Google's official QAT 4-bit GGUF `google/gemma-4-26B-A4B-it-qat-q4_0-gguf` / `gemma-4-26B_q4_0-it.gguf` (sha256 3eca3b8f…a51d, 14.44 GB), llama.cpp pinned (commit 8642541b…; Gemma 4 support verified at the first l4 session, else C-GGUF is "not measured"); original C stays dropped; (4) C-GGUF with T48 on the same L4 needs 25.17 GiB > 22 available, so on L4 it runs with T48 on CPU (17.5 GiB on GPU) and its latency is reported as measured under that split, labelled; it stays pickable only if it passes the same rules.
- 2026-10-29 rag-reviewer round 2: 有條件通過 (`reviews/2026-10-29-Generation1-local-review-r2.md`). claude_2 rulings (decision 16): (a) a table value's unit may come from the value's cell, its column header, or the row's label cell (first cell; PJI spec tables put units such as `[N.m]`, `[RPM]` there — 27 of 223 rows); (b) item 10's "at most 6 builds" becomes 7 with C-GGUF; (c) item 2's whole-clause rule for sentences over 300 characters is the formal interpretation of "one sentence"; (d) C-GGUF on L4 runs T48 on CPU and the generator on GPU (17.5 GiB); code, memory table, host docs and readiness are made consistent with that before any l4 session.
- 2026-10-29 Benchmark-10 item 22 re-binding (before boot 1; decision 16): item 0(b) → `gen1_sets.bench10_sealed` (F, G, I sealed; `V10F_EXPECT`, `V10G_EXPECT`, `V9_EXPECT`, `Bench10_pool.json`); item 0(c) → `gen1_sets.bv10_bound` (H1 / H2 instead of `GEN9_SHA256`, 36e2c88), `gen1_host.p3_allowed` and `gen1_sealed.ALLOWED` (exactly `bv10/gen10.py` and `bv10/plan.json`) follow; stores from `gen1_sets.SEALED_STORES` (`v7a`, `v7b`, `v7c`, `v8`) in `sealed_replay`, `gen1_host`, `gen1`, `gpu_gen1.sh`; `v7b` scoring refuses an hf8 file whose sha256 differs from `gen1_sets.HF8_SHA256`; item 16 in `gen1.py`: Gate-2 freeze binds `V10G_EXPECT`, `V10F_EXPECT`, the `Bench10_pool.json` sha256 and `HF8_SHA256` (refused while any is missing), the rule-text sha points at Benchmark-10 item 17 and `gate2_rule` computes it (E ≥ 10, L > min(2, ⌊C_b / 20⌋), N13 over G / F / hf8 without I-COND; `V8A_EXPECT` archived); freeze part 2 runs `gen1_sets.pool_check` and records `hf8_sha256` and the pool sha256; `test_sealed_guards.py`. Not yet changed (Generation-1 work): items 12–15 and 17 per-population definitions, budgets, verdicts and reports (F / G / I / hf8), item 15 G1a source switch to Benchmark-10 I, Lookup-1 ruling 8 pointer.

## Deploy-1（內部查詢，本機先行）— internal staff web app on this machine, behind login: search mode, append-only audit log, feedback, aggregate-only doc-gap report, access tiers built as separate per-tier stores; answer-mode contract ready for Generation-1 (spec 2026-10-29 rev 4, approved by claude_2 under COLLABORATION decisions 12–14; stage acceptance 「claude_2 ACCEPTED（待最終驗收）」, PASSED at the operator's final acceptance; fault-finder `reviews/2026-10-29-Deploy1-spec.md`, Codex review A `reviews/2026-10-29-Deploy1-codexA.md` (FAIL → rev 3), Codex review A2 `reviews/2026-10-29-Deploy1-codexA2.md` (4 targeted edits → rev 4, applied as stated; drafts in `reviews/drafts/`))

Basis:
- **Operator 2026-10-29:** the manager approved a first version for internal staff lookup. Feedback logging fields as briefed. 「一直問有可能是技術文件沒寫清楚 需要再補上去」 asks for a doc-gap report; 「分級系統去分類不同層級客戶可以查閱的資料」 asks for tiers. A cheap server is preferred, with hardware measured in Generation-1.
- **`docs/COLLABORATION.md`:** decision 11 (Codex gpt-6-sol, high); decision 12 (results-only delegation); decision 13 (claude_2 marks 「claude_2 ACCEPTED（待最終驗收）」, PASSED only at the operator's final acceptance, operator items in one list raised only when blocked); decision 14 (「先本地全部測試使用都沒問題再處理上線」: website, login, tiers, logging, feedback and doc-gap are built and used locally first; AWS, domain and SSO come after local acceptance).
- **`docs/PIPELINE.md`:** §七 D10 (PJI may be shown to customers, not published, so login and customer access are a precondition); fixed rule 7 (no company data to external APIs); 追加 1–6; §八 2 (Gate-2 DEV CANDIDATE, off).
- **`docs/PROJECT_CONTEXT.md`:** target convergence 2026-10-26: logs are de-identified locally by a program before any AI sees them, real questions are sealed for the final acceptance, and deployment borrows the chat-bot's FastAPI / k8s approach; §十四 (Auditability); §十六 (server roles: Logging, Session, Access control).
- **`docs/MILESTONES.md`:** Planned order 16 (Deploy-1 covers query logging and feedback, not held-out rotation); Package-1 (live backend deferred to the Generation-1 boot); Lookup-1; Benchmark-8 item 19.

**Scope note.**
- `docs/PIPELINE.md` says 「不含上線部署」. Deploy-1 is the stage that adds a served application, on this machine only.
- Deploy-1 changes no retrieval result, threshold, prompt, stored output, freeze or frozen decision. It edits no `llm1.CODE` file and does not edit `package.py`.
- It does not reorder Lookup-1, QC-1, Benchmark-8 or Generation-1.
- **Local pilot is not go-live.** The local pilot (1b) is the 「本機實際使用測試」 that decision 14 asks for. Real go-live (AWS, company-wide access) is Deploy-2 and stays the operator's.

### Repository facts this spec depends on

R1. **Live rerank needs the Intel iGPU.** The CPU-reachable live path is `retrieve.retrieve()`'s laptop path: BM25 + granite (CPU torch encoder) + gte-rr. On a rerank store miss, which happens for every real question, `retrieve._rr_scorer` → `_rr_model` → `embed.reranker` loads the OpenVINO IR on the Intel iGPU at f16. `embed._igpu` refuses with "no CPU fallback". A CPU-only server cannot run this path, and a CPU build of gte-rr would give different scores. Search mode therefore runs where the iGPU exists, which is this machine.

R2. **Search mode is not the frozen pipeline.** The frozen target path T48 (D1) runs locally only as `package.ReplayBackend` over stored scores. Its live backend arrives at the Generation-1 boot (Package-1 item 4). The laptop path's Gate reads `Gate_fit.json`, an older fit (PIPELINE §四 1–2).

R3. **Frozen code.** `retrieve.py`, `gpu.py`, `product_registry.json` and `short_refs.json` are in `llm1.CODE`, which freeze part 1 covers. `retrieve.visible()` raises for any audience other than `"external"`, and `_index`, `_dense` and `_rr_scorer` are cached and load the full corpus (`load_chunks()`). A tier cannot be passed through `retrieve()`.

R4. **Stores are bound to the full corpus.**
- Dense vectors are keyed `emb_key(kind, text)`.
- Rerank pairs are keyed `pair_key(q, doc)`, which is the query hash followed by the document hash (`emb_key("document", prefix_text(c))`).
- `embed.rr_meta` raises SystemExit when the store's corpus hash differs (`embed.py:617-627`), and so does `retrieve.load_scores`.
- Package-1 guard 3(d) and `gate_live` both compare against the full-corpus hash.

Consequence: tiers cannot be served by filtering the shared stores. Each tier needs its own stores (items 11–12).

R5. **No tier field on chunks.** All 311 chunks have `audience: external`. `classification` exists only in `corpus.json` (canopen and mit `internal`, the three PJI specs `confidential`). D10 says `audience` and `classification` stay unchanged for now.

R6. **Refusals are SystemExit.** Frozen and Package-1 code signals refusals with `SystemExit`: `package.py:53-66` and `:176`, `:252-253` (the replay backend refuses non-dev questions), `embed.py:731-779`, `retrieve.py:2290`.

R7. **Query length cap.** `embed.RR_QUERY_MAX = 256`: `rr_encode` raises ValueError for a query of 256 tokens or more.

R8. **`OvModel` is single-threaded** ("one infer request, no lock"). Concurrent pipeline calls must be serialized.

R9. **Unbounded caches.** Frozen code has per-query caches that grow for the life of the process: `_norm` and `_ident_rx` (`lru_cache(maxsize=None)`) and the `_rr_scorer` pair dict, which holds query hashes and scores.

R10. **`.gitignore`** covers `index/`, `.venv/`, `.env`, `gpu_job/` and a few others. It has no entry for any deploy state.

R11. **This machine** is the operator's desktop and the hardware bench, with 6.9 GB RAM. Memory "Operator gaming on iGPU": the operator uses the iGPU in the evening, the machine may be switched off at 23:00, and GPU jobs start only when `embed.gpu_holders()` shows no holder outside `embed.RR_GPU_OK`.

R12. **Answer mode cannot run its real model here.** The frozen T48 path and the LLM candidates need the GPU host. This 6.9 GB machine runs answer mode only with replay (dev questions only, R6) unless Generation-1 accepts a configuration that fits it.

R13. **Old bot (`../chat-bot`), reference only.** It used FastAPI + JWT local accounts + Postgres + k8s at `api.dexmart.com.tw` + Gemini. Deploy-1 follows PROJECT_CONTEXT's direction by using FastAPI (item 3). k8s is a cloud concern for Deploy-2. No data, code, keys or Gemini are reused.

### Goal

Company staff use an internal web page on this machine, behind login. They ask a question and get the evidence list (search mode), with citations and no generated answer. Every request and every piece of feedback is logged append-only, with enough detail to replay "why this evidence" (§十四). A deterministic local program writes a weekly doc-gap report for RD that contains **aggregates only**.

Only L3 (internal) is approved for real serving. The tier data model and the per-tier store build exist and are tested on a synthetic multi-tier corpus. **Isolation of lower tiers remains unproven**, and enabling one needs the prerequisites in item 12a.

**What 1b acceptance means.** Deploy-1 acceptance after the pilot means **search-mode local operations only**. It does not accept answer mode, the complete local RAG or go-live. Answer mode is accepted separately, on hardware that can run Generation-1 (item 31). Counting search-only 1b as acceptance of the complete local RAG would relax decision 14, and only the operator could do that. This spec does not.

Answer mode is wired to the Package-1 / Generation-1 contract and tested with replay. Real answers for staff come when a Generation-1 configuration that is 「claude_2 ACCEPTED（待最終驗收）」 runs on available hardware.

No AI agent, claude_2 included, ever reads raw staff log text.

### Items

**Phasing (decision 14)**

1. **Sub-stages.**
   - **1a, build (now, claude_2):** the app and every automated test (items 30–35) on this machine, with synthetic users, logs and corpus. It runs in parallel with Lookup-1, QC-1 and Benchmark-8 and does not reorder them.
   - **1b, local pilot (after 1a is accepted, the operator names the pilot users (O1) and decides retention (O2); real-name logging is blocked until O2, while 1a proceeds without it):** the operator and colleagues use it for real on this machine within the service window (item 26). Logs and feedback are collected, and the exit criteria in item 36 decide the end.
   - **1c, answer mode:** enabled when a Generation-1 configuration marked 「claude_2 ACCEPTED（待最終驗收）」 can run on the serving hardware (R12). Until then answer mode exists only behind the replay contract tests (item 31c), and staff see search mode.
   - **Later:** cloud deployment is Deploy-2 (outline at the end), written after local acceptance.

**Architecture**

2. **Processes.**
   - **Web process:** FastAPI on uvicorn, bound to the LAN interface of this machine with TLS (item 9). It does not import torch or OpenVINO. It handles login, sessions, pages and feedback, and is the single log writer (item 16).
   - **RAG worker process, one per served tier:** it loads only that tier's stores (item 12) and runs requests strictly one at a time (R8), from a bounded queue (default depth 8). It talks to the web process over a Unix socket with mode 0600, owned by the service user, using a JSON request/response.
   - In v1 there is exactly one worker, for L3.
   - **Process separation is not tier isolation.** Workers share the OS user `dexrag` and the state root, so a worker could open another tier's store. This is acceptable only because v1 serves one tier. Item 12a lists what isolation would need.
   - **OS users.**
     - `dexrag` runs the web process and the worker, and owns the raw stores (logs, packages, curation, errata candidates, users, RD view). Directories are mode 0700 and files 0600.
     - `dexrag-anchor` owns the anchor directory (item 16).
     - The AI-allowlisted export (item 21b) is the only path readable by the operator account `ben`, under which every AI agent runs.
     - Neither `ben` nor any agent is in `dexrag`'s group.
   - The worker is started only in the service window and only when the iGPU check passes (item 26). Outside the window the web process stays up and shows 「服務時間外」. A question submitted outside the window gets a **minimal outcome record** (item 17): `request_id`, `user`, `ts`, `status: outside_hours`. It holds no question text and no `request_start`. It is counted separately (item 36).

3. **Framework (claude_2 choice, aligned with PROJECT_CONTEXT's FastAPI direction).**
   - FastAPI and uvicorn, plus their dependencies, pinned with `--require-hashes` in a new `requirements-deploy.txt`.
   - The versions are resolved against the existing `.venv` (which already holds `anyio` and `h11`) and recorded.
   - Sessions use `secrets` and HMAC; password hashing uses `hashlib.scrypt`; templates use Jinja2 autoescape (a FastAPI dependency). No ORM, database server or JWT library is used.
   - **Rejected:** stdlib `http.server`, which is not for production; Flask, which would add a second stack against the documented direction.

4. **Search mode** (`deploy/search.py`, composing frozen pieces; nothing frozen is edited).
   - **Composition:** it builds `BM25(tier_chunks, Analyzer(DEFAULT))`, `Dense(tier_chunks, tier_vectors, prefix=True, encode=retrieve._encoder(DEFAULT_DENSE))`, `retrieve.b3_lane(..., DEFAULT_B3)` and `retrieve.Reranked(lane, scorer, mode, N)` with `DEFAULT_RERANK`. It uses `gate_features`, `gate_live` and `path_signature` for the logged `gate_nonfrozen`.
   - The private helpers it uses are named here: `_encoder`, `_rr_model`, `b3_lane`, `prefix_text`, `emb_key`, `pair_key`. Any signature change in them breaks parity (item 30a).
   - **Scorer:** a deploy-side live scorer with the logic of `_rr_scorer` (a stored pair when present; otherwise `embed.reranker` → `embed.rr_score` on the iGPU), over the **tier's** rerank store (item 12).
   - **Response:** evidence only: rank, document title, `section_path`, pages, text and citation id. The banner says 「搜尋模式：只列出文件段落，不產生答案；請核對原文」.
   - **No Gate decision is shown.** `gate_live` is computed and logged as `gate_nonfrozen` with the label 「非固定流程，未驗證」 (R2).
   - **Parity:** for L3, whose stores are the existing full stores, the output equals `retrieve.retrieve()` (item 30a).

5. **Answer mode** (contract only in 1a).
   - The worker calls `package.build` (or `package2.build` if Lookup-1 is accepted) through the Generation-1 live backend, then the Generation-1 generator and answer check (D9). Deploy-1 adds no retrieval, Gate, prompt or generation logic.
   - **Enabling condition:** the release manifest (item 28) names a Generation-1 configuration whose MILESTONES Result says 「claude_2 ACCEPTED（待最終驗收）」 or PASSED. It also pins that configuration's model ids, revisions, precision, quantization, runtime and device class. The worker refuses answer mode when the hardware differs, and falls back to search mode with a banner.
   - The `gate2` and `lookup` flags are pinned in the manifest. A flag whose feature is not ADOPTED (追加 6) is refused when on.
   - Package-1 guards 3(a)–(d) run at worker start. Their inputs (`LLM1_freeze.json`, `eval/results/LLM1.json`, the stored dev LLM outputs) are listed in the manifest (item 28).
   - **Interface requirement handed to Generation-1:** its live backend must accept a tier's chunk list and that tier's stores (item 12), as `deploy/search.py` does. Until it does, answer mode serves L3 only.

6. **Inputs and limits.**
   - Questions are NFKC-normalized with control characters stripped, then two checks run: at most 1,000 characters, and **fewer than 256 tokens under the gte-rr tokenizer** (R7). The granite encoder's own limit is checked too and is far larger.
   - A question failing either check gets 413 with 「問題太長，請縮短」 and a `rejected_input` record. Test: a 255-token question is served, a 256-token one is rejected before the worker.
   - Single turn only (D7).
   - Per-user rate limit: 20 per minute and 300 per day.
   - When the queue is full: 503 with `Retry-After`, plus a `rejected_busy` record.

7. **Service boundary.**
   - The worker wraps every pipeline call in `except BaseException`. It re-raises only `KeyboardInterrupt`, and maps `SystemExit` from a guard to `refused_guard` and anything else to `error`, with `error_class` and no evidence text (R6).
   - After a `refused_guard` at start, the worker stays down and `/readyz` reports which guard. After a per-request error, the worker stays up.
   - Test (item 30e): a SystemExit raised inside the pipeline yields exactly one logged `refused_guard` record, and the web process stays ready.

8. **Rendering safety.**
   - All text is autoescaped. Evidence tables go through a renderer that emits only `<table><tr><td>` with escaped cells.
   - Response headers: CSP `default-src 'self'` with a nonce for the single script, `X-Content-Type-Options`, `Referrer-Policy: no-referrer`, `frame-ancestors 'none'`.

**Authentication and LAN access**

9. **TLS on the LAN.**
   - A local CA and a server certificate for this machine's LAN hostname and IP are generated with `openssl`. Keys are mode 0600 under the state root (item 10).
   - uvicorn serves HTTPS on one port. The pilot users install the CA certificate, with a one-page instruction.
   - The host firewall (`ufw`) allows that port only from the office LAN subnet.
   - Plain HTTP is not served, and cookies are `Secure`.
   - The service runs as an unprivileged user `dexrag`, not in `dialout`, `can` or `sudo`, with no access to CAN interfaces (this is the bench machine).

10. **Local accounts.**
    - No SSO in Deploy-1; SSO is a Deploy-2 item.
    - **Accounts:** usernames are created by an admin, with no self-registration. Passwords have at least 12 characters and are stored as scrypt hashes (n=2^15, r=8, p=1, 16-byte salt, `maxmem` 64 MiB, because the default limit fails at these parameters, checked 2026-10-29).
    - **Sessions:** a server-side session table and a cookie that is HttpOnly, Secure and SameSite=Strict. Sessions expire after 8 h idle and 12 h absolute. Logout invalidates the session.
    - Accounts lock for 15 min after 5 failed logins. Every POST carries a CSRF token.
    - **Roles:** `staff`; `curator` (the human curation tool, item 22); `admin` (accounts and user levels).
    - **State root:** all state lives under a configurable directory outside the git tree, default `/var/lib/dexmart-rag/`, owned by `dexrag` with mode 0700. The process refuses to start when the state root resolves inside any git work tree (test). `deploy-state/` and `*.dexrag-state` are added to `.gitignore` as a backstop; that `.gitignore` edit is the only implementation-time repo change outside `deploy/`.

**Access tiers (data model and per-tier stores; v1 production = one tier)**

11. **Levels and the map.**
    - Levels are ordered `L0 public < L1 customer < L2 customer-nda < L3 internal < L4 restricted`. The names are a proposal; the code relies only on the order.
    - Each user has one level; every staff user is L3.
    - `access_levels.json` (in the repo, versioned) maps `doc_id` → `min_level`. A `doc_id` missing from the map is L4 (fail closed). It does not edit `corpus.json`, `audience` or `classification` (R5).
    - The v1 map puts all five documents at L3, so L3 equals today's 311 visible chunks.
    - The customer-phase map is an operator / RD matter for later (Deploy-2 or a customer-tier stage). It is not decided here.

12. **Per-tier stores (no subset filtering of the shared store at serve time).**
    - `deploy/tiers.py build` writes, for each level that has at least one chunk, a store directory `<state root>/tiers/<level>/` holding:
      - `chunks.jsonl`: the visible chunks with `level >= min_level`;
      - `vectors.jsonl`: granite vectors for those chunks only, copied by `emb_key` from the master store;
      - `rerank/scores.jsonl` and `meta.json`: pairs whose document half matches one of the tier's chunks, with `corpus` = the tier's corpus hash and the same `settings` hash;
      - `manifest.json`: the tier's corpus hash, the sha256 of each file and the `access_levels.json` sha256.
    - The route product list is restricted to products with at least one tier chunk. The worker wraps `Analyzer.route` and drops the others, because `product_registry.json` is frozen. Short refs of dropped products resolve to "no product".
    - The worker for level X opens only `tiers/X/`, with the models. Its process memory never holds another tier's text. This is the reason for one process per tier.
    - The deploy scorer checks the tier `meta.json` the way `embed.rr_meta` does, against the tier corpus hash.
    - For L3 in v1, the tier store is byte-equal (content) to the existing full stores. The build verifies this.

12a. **Lower tiers: not approved for real serving; prerequisites before enabling any.** These are listed now so the later stage cannot skip them. None of them is built in Deploy-1.
    - (i) **Tier-scoped product data in every model input.** The LLM-ID prompt is built by `llm1.product_list()` from the full `product_registry.json` (`llm1.py:89-90`), so a lower-tier call would still carry higher-tier product names and aliases. The same applies to short refs, Lookup-1 rows and every prompt template. Each needs a tier-scoped version, with its own freeze and evaluation (`llm1.CODE` is frozen).
    - (ii) **Filesystem isolation.** Each tier gets its own OS user and store directory that no other tier's worker can read, and separate log and package stores, or per-record access enforced by the OS.
    - (iii) **Instrumented live tests.** Every model input and response (LLM-ID, ANS, generator, reranker, encoder), every log view, package, error message and export runs on the real models for the tier. Each must show no unauthorized content and no existence signal.
    - (iv) A per-tier dev slice and Gate fit, or a measured fit transfer (R4).
    - (v) An operator / RD-approved document → level map (item 11).

13. **Level is server-side.** The worker is chosen from the session user's level. No request field, header, question text or model output can change it.

14. **No unauthorized content and no existence signals** (replaces rev 2's evidence-equality claim, which cannot hold: BM25 and the dense lane receive different question text).
    - For a lower level, nothing returned, shown or stored where that user (or a curator or report of that level) can see it may contain higher-tier content: chunk ids, text, section titles, page links, product names or aliases, or identifiers that only higher-tier documents define.
    - It also may not signal that such content exists: no "restricted" or "not authorised" wording, no distinct status, error class or HTTP code, no counts that include higher-tier chunks, and no route products outside the tier.
    - A question naming a hidden product is handled like a question naming an unknown product: route "no product", same status and the same response structure. The evidence itself may differ, because the question text differs.
    - **Latency is not equalized.** Timing as an existence signal is an unproven gap and is listed under 12a(iii).

15. **Tier changes.**
    - **Document level changes:** a change to `access_levels.json` is a **new release** (item 28), followed by a tier rebuild and a worker restart. There is no runtime change, so `release_id` always describes the map in force.
    - **User level changes:** recorded in `<state root>/audit_tiers.jsonl` (append-only, chained and anchored like item 16) with actor, time, target user, old level, new level, reason and the confirming second admin. A change takes effect at the user's next request.
    - Every request record carries `user_level` and the tier map's sha256.

**Logging**

16. **Store and integrity.**
    - Records are written as append-only JSONL, one file per day: `<state root>/logs/req-YYYY-MM-DD.jsonl`. The web process is the single writer; it opens files `O_APPEND` and fsyncs each record.
    - Each record carries `seq`, `prev_sha256` and its own `sha256`. Each day file opens with a checkpoint record holding the previous file's final hash.
    - **Digest handoff; the anchor never reads logs.**
      - Every hour in the window, the writer (`dexrag`) writes a digest line `(file, seq, sha256, count, time)` to a new file in `/var/lib/dexmart-rag-handoff/`. The directory is owned by `dexrag`, group `dexrag-anchor`, mode 2750, and each file is mode 0440 once written.
      - It does the same after each day closure and each redaction.
      - `dexrag-anchor` (systemd timer) reads only the handoff directory. It copies new digest lines into `/var/lib/dexmart-rag-anchor/anchors.jsonl`, which it owns (mode 0755 so the operator and the verifier can read it; `dexrag` cannot write it). It has no access to `<state root>`.
      - The anchor therefore attests what `dexrag` reported, and when. That is exactly the detection window stated below.
    - **Crash-recoverable day closure** at the window stop (22:30–22:40), in order:
      1. the writer stops accepting requests;
      2. it appends a `day_close` record (count, final hash) and fsyncs;
      3. it renames the file to `req-YYYY-MM-DD.closed.jsonl`;
      4. it sets the file read-only (0400) and fsyncs the directory;
      5. `dexrag-anchor` then anchors the `day_close` hash.

      These five steps are not atomic as a whole. Each step is idempotent, and the next start detects where a crash stopped: no `day_close` record; a `day_close` record but no rename; a rename but no digest; a digest but no anchor. It finishes the remaining steps. The day is reported as **recovered** and no records are lost. A day that cannot be completed is reported as **unclosed**, and the new file references the last anchored hash.
    - **Detection window (stated).** Tampering by the `dexrag` user is detectable only for records already anchored. A rewrite before the next hourly anchor (at most about 1 hour of records) or before the day closure can be anchored as valid. Records are tamper-evident from their anchor onward, not before. The anchor lines appear in the operator's daily summary (item 25), and claude_2 commits them weekly to `deploy/anchors/YYYY-Www.txt` (hashes and counts only).
    - **Changes (redaction), never whole-day deletion.** Removing a person's text, for an erasure request or at the retention horizon (item 20), is done as follows:
      1. **Close the active day first.** If any target record is in today's open file, run an out-of-cycle closure (steps 2–5 above, into `req-YYYY-MM-DD.s<k>.closed.jsonl`), and continue in a new segment. Only closed, anchored files are redacted.
      2. Append a `redaction` record to the current open file. It holds the target request ids, the **approved field list** per record (e.g. `question`, `question_nfkc`, `user.display_name`, `correction_text`, `answer`), the reason, the actor, the approving operator or admin, and the old record hashes.
      3. Write a redacted copy of each affected closed file, `….r<n>.closed.jsonl`. The approved fields become `"[redacted]"`. Every record keeps its original `seq`, `prev_sha256` and `sha256`, and adds `redacted_by` and `content_sha256`.
      4. **Field-by-field verification before the old file is removed.**
         - For every record, compare the old and new versions key by key.
         - Records not named by the redaction record must be byte-identical.
         - In named records, only the approved fields may differ, and they must equal `"[redacted]"`. The added keys may be only `redacted_by` and `content_sha256`.
         - The old file's records must still verify against the old anchors.

         Any other difference aborts, keeps the old file and reports.
      5. On success, `dexrag` writes the new file digest (with a link to the old one) to the handoff directory. `dexrag-anchor` anchors it, and only then is the old file deleted.
      6. **The same request ids and fields are redacted in every other retained text store**, each with its own change record in the redaction record:
         - the package store (question and answer fields; evidence text stays, since it is document text);
         - the curation candidates (and the candidate is dropped if it is not yet de-identified and approved);
         - errata candidates;
         - the RD-view example files produced by the curator tool;
         - auth logs (display name);
         - `audit_tiers.jsonl` (reason text naming the person, if any).

         Daily summaries, the 21b export and the anchors hold no text and are unaffected.
      7. Backups are not rewritten. They expire after 35 days (item 27), which the redaction record states.
      - The verifier accepts a record whose content no longer matches its `sha256` only when a `redaction` record names it **and** the field-by-field rule of step 4 holds against the anchored original digest chain.

17. **Request record.** A `request_start` record is written first, then one `request` record when the request ends.

    | Group | Fields |
    |---|---|
    | Identity | `request_id` (uuid4), `user` (username and display name; staff names are allowed), `user_level`, `role`, `client_ip` |
    | Time | `ts_start`, `ts_end` (UTC; reports render Asia/Taipei) |
    | Question | `question`, `question_nfkc`, `n_tokens_rr` |
    | Release | `mode`, `release_id`, `tier_map_sha256`, `tier_corpus_sha256` |
    | Search trace, ids and numbers only, no evidence text | `query_tokens`, `route` (rule route, products and filtered, after the tier wrap), candidates before and after the filter (tier counts only) |
    | Search trace, per hit | rank, `chunk_id`, `doc_id`, `version`, `pages`, `section_key`, `score`, lane ranks, `rrf_score`, `base_rank`, `ce_score`, `terms` |
    | Search trace, Gate | `gate_nonfrozen` (decision, reasons, features) |
    | Answer mode | `package_id` (`binding_sha256`; `full_binding_sha256` if version 2), `schema_version`, decision stages, the answer text, `citations`, `answer_check`, `warnings`, model ids |
    | Timing | `latency_ms`, total and per stage |
    | Outcome | `status`: `ok`, `error`, `rejected_busy`, `rejected_input`, `refused_guard`, `outside_hours`; `error_class` |
    | Classification | `record_level` (item 19) |

    - **One counting rule:** every submitted question gets exactly one `request_id`, assigned by the web process at receipt.
      - Requests that reach the input check produce one `request_start` and one `request` record. This includes `rejected_input`, `rejected_busy`, `ok`, `error` and `refused_guard`.
      - Outside-hours submissions produce only the minimal outcome record (above, item 2), with no question text.
      - A `request_id` is counted once as an attempt, whatever records it has.
    - The full Evidence Package (answer mode) goes to the package store `<state root>/packages/`, keyed by `package_id`, under the same retention and classification rules.
    - Search mode keeps no evidence text either: it is reconstructed from the ids, the tier store and the retained release (item 18).

18. **Feedback record** (`kind: feedback`, referencing `request_id`; the latest by `ts` counts).
    - Fields: `rating` (`up` / `down`), optional `correction_text` (at most 2,000 characters), optional `category` (`wrong_fact`, `wrong_product`, `missing_info`, `not_in_docs`, `outdated_doc`, `bad_citation`, `unclear`, `other`), optional `cited_wrong` ids, `user`, `ts`.
    - Feedback is accepted only for the user's own requests.
    - A 👎 opens the correction box; filling it in is optional.

19. **Record level = max(asker's level, highest level among the evidence, levels of any product or identifier the full-map route recognises in the question).** The full-map route is computed inside the worker for classification only. It never reaches the tier search. Every view, report and export respects `record_level` (items 21–22).

20. **Retention (proposal; listed for the operator because of staff names under 個人資料保護法).** The proposal covers every store that holds real text or names:
    - **24 months, then redacted** by the item 16 procedure. Text and name fields become `"[redacted]"`; the skeleton (ids, times, statuses, hashes, levels) stays. Whole day files are never deleted:
      - request, feedback and package records;
      - auth and tier-audit logs;
      - the curator's candidate file (item 22);
      - errata candidates (item 23);
      - backups (item 27), which expire after 35 days, so redaction reaches them within 35 days; this is stated in the retention notice.
    - **Kept:** aggregate doc-gap reports, which have no text and no names (item 21).
    - **Never stored in git:** real question text, corrections, names. Git receives only aggregates, anchors (item 16), and de-identified items the operator has approved (item 22, operator item O3).
    - **Erasure before 24 months:** the item 16 redaction of that person's records only, with a recorded reason.
    - **O2 must be decided before 1b.** Real-name logging does not start until the operator has decided retention and erasure (with HR / legal as the operator sees fit). 1a uses synthetic data only and is not blocked.
    - **UI notice:** questions are logged with the user's name to improve the documents; do not paste customer personal data. A deterministic check sets `pii_flag` when a question contains an e-mail address, phone number, or Taiwan ID number pattern. It reports only and does not block.
    - **Release retention:** corpus versions and releases referenced by retained logs are kept as long as the logs.

**Doc-gap report and data access (Blocker 2)**

21. **Doc-gap outputs: one RD view (access-controlled) and one AI-allowlisted export.** Both are produced by `deploy/docgap.py`, which runs as `dexrag`, locally and deterministically: the same logs give byte-identical output.

    21a. **RD view** (detailed; for RD and the human curator; **never given to any AI agent**).
    - **Location and access:** `<state root>/reports/rd/` (owned by `dexrag`, mode 0700 / 0600), shown in the web app only to the `curator` and `rd` roles. No path to it is passed to any agent, review or Codex.
    - **Run:** weekly, over the past ISO week and a rolling 8 weeks.
    - **Cluster key:**
      1. In search mode: `(doc_id, section_key)` of the top-1 evidence chunk. For requests with a 👎 of category `not_in_docs` / `missing_info`, or with a correction, the key is instead `(tier route products, sorted identifiers from retrieve.identifiers(question))`.
      2. In answer mode: the top-1 cited section; ABSTAIN and CLARIFY use the product + identifier key.
      3. `unmatched` otherwise.
    - **Per cluster:**
      - mode;
      - `n` and distinct users (a count, no names);
      - 👍 and 👎 counts, with the 👎 rate and its two-sided 95 % Wilson interval;
      - corrections by category;
      - in answer mode only, the abstain and CLARIFY rates (「n/a（搜尋模式）」 in search mode);
      - the manual title, `section_path` and pages.
    - **Ranking:** `n_down + n_correction + n_abstain + 0.5·n_clarify`. A 「多人重複詢問」 table lists clusters asked by ≥ 3 distinct users within 8 weeks.
    - **Example questions:** included only through the curator tool (item 22), for RD.
    - Reports are per level, and a level-X view counts only records with `record_level ≤ X`. Each carries 「群組只是建議，未經人工核對」.

    21b. **AI-allowlisted aggregate export** (the only log-derived data any AI agent may read).
    - **Location:** `/var/lib/dexmart-rag-export/ai/`, owned by `dexrag` with mode 0644; this is the only path `ben` can read.
    - **Allowlisted columns:** `period` (calendar month), `mode`, `doc_id`, `section_key` (an opaque id; claude_2 already has the corpus), `evidence_product_id` (from the evidence chunk, never from the question), and bucketed counts of requests, 👎, corrections and, in answer mode only, ABSTAIN / CLARIFY.
    - **Excluded:** question text, any question-derived identifier or product, route products, correction text, names, user counts, section titles and text, pages, and anything else not listed.
    - **Row and cell omission:**
      - A row is published only when its underlying request count is ≥ 5 for the whole window (the calendar month). Otherwise the row is omitted entirely.
      - Within a published row, any cell whose underlying count is < 5 is omitted and shown as blank. A blank looks the same for 0 and for 1–4.
      - Published cells show buckets only: `5–9`, `10–19`, `20–49`, `50+`.
      - There are no totals, and no cell is derivable from the others.
    - **Release rules:**
      - only non-overlapping calendar-month windows;
      - each month's export is published once, after the month's day closures, and is immutable (sha256 recorded with the anchors);
      - there is no weekly or rolling-window AI export and no re-issue of a closed month;
      - late records (none expected) go to the next month.
    - **Claim, narrowed to what these rules establish:** under the tested rules, the export suppresses single-request disclosure. No field derives from question text, and no row or cell reflects fewer than 5 requests. Each window is released once, so two releases never cover the same window.
    - It does **not** prevent inferring that at least 5 requests in a month hit a section. It does not prove resistance to every differencing strategy across different months.
    - **Pilot review counts are not in the export.** The exact k / n of the item 36 human sample go only to the RD view and to the milestone Result, which the human reviewer writes.

    21c. **Suggested category per cluster: doc gap, unclear doc, or possible product problem** (operator 2026-11-03 「好」, relaying the manager: the customer-service system also collects customer questions; questions that keep recurring may point to a product problem or to documents that are unclear or silent).
    - **Where:** an extra column in the RD view (21a) only, computed by `deploy/docgap.py` with the same deterministic run. Nothing new goes into the AI export (21b).
    - **Rules, applied in this order; the first match wins:**
      1. **Possible product problem (可能產品問題)**: the cluster is fault-type, and its count is unusual.
         - Fault-type means at least half of the cluster's requests match the fault-term list. The list is `deploy/fault_terms.json` (error and alarm codes, 故障, 異常, 報警, 過電流, alarm, fault, error and similar). It is fixed and reviewed before go-live and changed only with a dated entry.
         - Unusual means one of two things. A spike: this ISO week's count n ≥ 5, and P(X ≥ n) < 0.01 under a Poisson law with the mean of the 8 weeks before. Or concentration: at least 70 % of the cluster's 8-week requests name one product, and that product's share of all requests is below 30 %.
      2. **Doc gap (文件沒寫)**: the abstain rate plus the `not_in_docs` / `missing_info` 👎 rate is at least 30 %.
      3. **Unclear doc (文件不清楚)**: the 👎 rate plus the correction rate is at least 20 %; or the cluster is in the 「多人重複詢問」 table and the system answered.
      4. Otherwise blank.
    - **Labels are suggestions:**
      - Every category cell carries 「建議，未經人工核對」.
      - The curator or RD records the final call in the curator tool (item 22): doc gap, unclear doc, product problem, or none.
      - Their call is kept beside the suggestion, so the rules can be measured later. The thresholds above are starting values. A change needs the operator's approval and a date.
    - **Tests:** synthetic logs only, as item 21. Cover each rule; a spike just below and just above the threshold; a fault cluster that is concentrated but not spiking; first-match order; the same output from the same logs.
    - **Use:** claude_2 uses the export to plan documentation and benchmark work. RD-level detail goes through the human curator.
    - The export is generated only from closed, anchored day files (item 16).
22. **Real questions → dev / regression items: human curator, local tool.**
    - The tool is `deploy/curate.py`, a local CLI for the `curator` role, run on this machine.
    - **De-identification first, by program:** it masks e-mail addresses, phone numbers, ID numbers, URLs and the display names of every known user. Technical identifiers and product names are kept.
    - **The human curator then:**
      - checks the masked text for remaining personal data (Chinese person names cannot be found reliably by a program);
      - rewrites the question if needed;
      - writes the gold label from the documents, not from the system answer: decision, gold chunk ids and answer key.
    - Candidates go to `<state root>/curation/candidates.jsonl`, outside git.
    - **Promotion into `eval/` (git, which AI agents read) is operator item O3.** Until the operator approves AI access to de-identified real questions, nothing from real logs enters the repo.
    - **Sealed sets:** candidates never enter a sealed set (holdout_v3/v4/v6/v7*, Benchmark-8, `/home/ben/dexmart-rag-sealed/`). The tool never opens them. A same-question check against sealed sets is out of scope; if one is needed, it is an operator item.
    - **No AI, ever, enforced by the OS:** claude_2, rag-reviewer, fault-finders and Codex run as `ben`, which cannot read `<state root>` (item 2). Agents never use sudo on these paths. A harness deny rule for `<state root>` and the RD view is requested as operator item O7, because an agent may not change its own permission settings. Reviews of Deploy-1 use synthetic logs only.

23. **Corrections → errata candidates (QC-1).**
    - A feedback record with category `wrong_fact`, `outdated_doc` or `bad_citation` creates an entry in `<state root>/errata_candidates.jsonl` with status `candidate`. The entry holds the `request_id`, the cited chunk or row ids, and the category. The correction text stays in the log and is shown only through the curator tool.
    - The human curator brings candidates to RD. Adoption needs RD confirmation (D4).
    - Candidates never change evidence, an answer, a Gate decision or a document.
    - claude_2 sees only bucketed counts of candidates by section, in the 21b export (add the column `errata_candidates`, bucketed), until operator item O3 allows more.

24. **Sealed pilot-question pool: deferred to a later milestone** (Codex A, optional experiment). A random split of pilot requests gives neither independent factual labels nor approval to replace the specified final acceptance set, and its curation cost would delay the pilot. Deploy-1 keeps every request under items 20–22. Whether staff questions may count toward the final acceptance set stays operator item O4, which blocks nothing now.

**Operations (local)**

25. **Monitoring.**
    - `/healthz` reports the web process. `/readyz` reports the worker up, the guards ok, the tier manifest verified, the warm-up done and the log writable.
    - An admin page shows metrics computed from records: count, error rate, p50 / p95 / max latency per stage, queue depth, `rejected_busy` count, 👎 rate and the chain-check result.
    - A daily summary text, `<state root>/reports/daily-YYYY-MM-DD.txt`, holds numbers and the anchor line only, and is shown to the operator.
    - Alerts appear on the admin page and in the summary: error rate > 2 % in a day, the worker down in the window, a chain or anchor mismatch, or a violation of the iGPU window.

26. **Service window and the iGPU.**
    - The worker runs on weekdays from 09:00 to 22:30 by default. claude_2 sets this default; the operator may change it at any time without approval, and it is not a blocking item.
    - **Start:** a systemd timer refuses to start the worker when `embed.gpu_holders()` shows any holder outside `embed.RR_GPU_OK`. It retries every 10 minutes and logs each refusal.
    - **Stop:** the worker stops at 22:30 and is killed at 22:40 at the latest. The iGPU is then free before the operator's evening use.
    - `dexrag-ctl stop` stops the worker at once, for the operator.
    - The nightly stop also clears the unbounded caches in R9: the worker restarts every day, and the 8-hour soak (item 34) checks memory growth within one window.
    - **Memory gate:** the worker refuses to start when available RAM is below the measured need plus 1 GB, the same way `check_memory_gb` gates the reranker. It runs at nice 10, so the operator's desktop keeps priority.

27. **Backups (local).**
    - A nightly copy of `<state root>` (logs, packages, users, audit, anchors, curation) runs after the stop: `tar` plus a sha256 manifest to `/data/backup/dexmart-rag/`, kept 35 days.
    - An off-machine copy (for example an operator-held disk) is operator item O5. Until then, backups share the machine's failure domain, which is reported.
    - A restore drill is part of acceptance (item 35).

28. **Releases and rollback.**
    - A release is the immutable directory `/opt/dexmart-rag/releases/<release_id>/`. It holds:
      - the git commit and the `requirements-deploy.txt` hashes;
      - a model manifest: id, revision, sha256 of every weight, IR and remote-code file, precision, quantization, runtime and device class;
      - `access_levels.json` and the tier manifests;
      - the Package-1 guard inputs, when answer mode is on;
      - the mode, `gate2` and `lookup` flags, and config.
    - `release_id` is the sha256 of that manifest. `current` is a symlink.
    - **Deploy:** build the release, run the smoke set on a side port, switch the symlink, restart, check `/readyz`.
    - **Rollback:** switch the symlink back and restart, in ≤ 10 minutes. The log schema is additive only.

29. **Security.**
    - **Runtime fetch off:** `HF_HUB_OFFLINE=1` and `TRANSFORMERS_OFFLINE=1`. Models load only from the local cache at their pinned revisions; `embed.reranker` already sets offline mode and checks the IR hashes. The gte remote code is loaded from its pinned local revision, so no `trust_remote_code` prompt can occur (rev 1's R5 cold-run prompt). The worker refuses to start when the prompt path is reachable.
    - **No outbound connections:** an audit-hook test (item 30f), plus an `ufw` outbound rule for user `dexrag` that allows loopback and the LAN reply only.
    - **Secrets:** the session HMAC key and TLS keys are stored under the state root, mode 0600. They never appear in git, logs or the manifest. The HMAC key rotates on each release.
    - **Prompt injection (answer mode):** the question cannot change level, mode, the citation set or the evidence. Generation-1's answer check enforces citation ids.

### Acceptance (1a: automated, local, synthetic users / logs / corpus; no real staff data)

30. **Functional.**
    - (a) **Search parity.** For L3, `deploy/search.py` equals `retrieve.retrieve()` on all 547 dev questions (`llm1.dev_sets()`): ids, order, scores and pages, with 0 differences. Run on this machine with the iGPU.
    - (b) **End to end over HTTPS.** Login → ask → evidence → 👍 / 👎 + correction → own history → logout, on 30 fixed dev questions (15 zh, 15 en), by an HTTP client test with cookies and CSRF.
    - (c) **Answer-mode contract.** A stub generator runs over `ReplayBackend` packages for the 30 dev questions. The response citations equal `answer_view.citations`, and the logged `package_id` equals the package binding. Answer mode is refused without a 「claude_2 ACCEPTED（待最終驗收）」 Generation-1 configuration, when the device class mismatches, and when a non-ADOPTED flag is on.
    - (d) **Guard refusal.** Each Package-1 guard failure keeps answer mode off and is logged as `refused_guard`.
    - (e) **SystemExit at the boundary** (item 7): one record per failure, and the web process stays ready.
    - (f) **No outbound connections.** A `sys.addaudithook` on `socket.connect` / `getaddrinfo` fails the run on any destination that is not loopback or the test client, across worker start, warm-up and the 30-question run.
    - (g) **Sealed paths.** The Package-1 audit-hook pattern checks that no sealed path is opened by the worker, `docgap.py` or `curate.py`.
    - (h) **Input limits.** 255 vs 256 rerank tokens and a 1,001-character question (item 6).
    - (i) **State root.** The process refuses to start with a state root inside the git tree.
    - (j) **Smoke set:** 10 questions, used for releases.

31. **Answer-mode acceptance (1c), separate from 1b, on hardware that can run Generation-1.** Re-run 30(b) and 30(c) with the live backend and the real generator; the decision must equal Generation-1's recorded decision for those ids. Then repeat the item 36 measurement in answer mode: a human-reviewed sample, plus the Generation-1 severity counts for wrong product, fabricated value and fabricated citation. The stub and the 30 dev questions of 30(c) cannot authorize live answer mode.

32. **Tier no-leak (synthetic multi-tier corpus).**
    - **Fixture:** 5 synthetic documents, one at each of L0–L4, each with distinct canary strings, a distinct synthetic product name and a distinct identifier. Product names enter a test-only route table via the route wrap; the frozen `product_registry.json` is untouched.
    - **Fixture stores:** built under a temporary state root. Vectors come from the local `.venv` granite encoder. Rerank pairs come from a stub scorer (to keep tests independent of the iGPU), plus one live iGPU run when available.
    - **Real stores stay untouched:** the sha256 of `index/` is checked before and after the run.
    - (a) For every user level × every fixture question, including verbatim higher-tier canaries, product names, identifiers and section titles, the check excludes **user-supplied bytes**: the echoed question in the response and in the user's own history, which the user typed.
      - It scans every server-added byte for a higher-tier chunk id, canary, product name or page link: evidence, titles, citations, route display, counts, status, error text and level reports.
      - Required: 0 leaks.
      - The status, HTTP code and response structure are checked as observable signals (32(c)).
    - (b) **Instrumented components.** Wrappers record every chunk list passed to `BM25`, `Dense`, the scorer's `cs`, the route wrap, Lookup-1 rows (when present) and the stub generator input. For a worker of level X, every recorded id has `min_level ≤ X`. Each worker process also opens only its own `tiers/X/` (audit hook on `open`).
    - (c) **No unauthorized content and no existence signals** (item 14). For every lower level and every question naming a higher-tier product, identifier or canary, assert all of the following:
      - the server-added content of the response, log view, history, error and level view (user-supplied question bytes excluded, as in 32(a)) contains none of the higher-tier strings or ids;
      - the status, HTTP code, error class, response structure and route product list equal those of the same question with an unknown name;
      - no count includes higher-tier chunks.

      Evidence equality is **not** asserted. The test states that it covers only the instrumented paths with stub models: 「0 observed」 is not proof of isolation (12a(iii)).
    - (d) **Higher-tier asker, visible evidence.** An L4 user's question naming an L4 product gets `record_level = L4` and does not appear in L3 curator views or the L3 report.
    - (e) **Server-side level.** Forged level fields and session fixation are rejected.
    - (f) **Fail closed.** A `doc_id` missing from the map is treated as L4.
    - (g) **Tier map change = new release:** a changed `access_levels.json` without a release is refused at start.
    - (h) **v1 single tier.** Production config enables only L3, and the L3 tier store equals the full stores (item 12).

33. **Log completeness and integrity.**
    - (a) Over ≥ 500 scripted requests (ok, `rejected_input`, `rejected_busy`, forced error, forced guard refusal, `outside_hours`), every `request_id` appears in exactly one outcome. Non-outside-hours requests have one `request_start` and one `request` record with every item 17 field. Outside-hours requests have exactly one minimal record with no question field. A schema test checks both. The attempt count equals the number of distinct `request_id`s. Every feedback record references an existing request of the same user.
    - (b) `kill -9` mid-request: the orphan `request_start` is reported, and the chain verifies.
    - (c) A single-byte edit is detected.
    - (d) A truncated tail, and a fully recomputed chain, are each detected against the external anchor (item 16). A rewrite inside the unanchored window is shown **not** to be detected, as the documented limit.
    - (d2) **Crash-recoverable day closure.** A crash injected after each of steps 1–5 is recovered at the next start: the remaining steps finish, the day is reported as recovered, and no record is lost.
    - (d4) **Anchor permissions, under the real OS users.** `dexrag-anchor` opening any file under `<state root>` fails with EACCES. It reads the handoff directory. `dexrag` writing to the anchor file fails.
    - (d5) **Redaction aborts** when a non-approved field, or an unnamed record, differs. The old file is kept.
    - (d6) **Active-day redaction** closes the day first. Redaction reaches every store in item 16 step 6.
    - (d3) **Redaction.** After redacting one synthetic user's records:
      - the verifier passes;
      - the other users' records are byte-unchanged;
      - the redacted fields read `"[redacted]"`;
      - an unredacted mismatch without a `redaction` record fails;
      - the anchors show the old and new file hashes.
    - (e) **Search-mode replay:** for 20 logged requests, re-running each question on the same release reproduces the logged ids and order. Score equality is reported (iGPU f16 determinism is measured, not assumed); the logged scores are the record.
    - (f) **Answer-mode replay** (stub): a package rebuilt from the logged ids reproduces `package_id`.
    - (g) **RD view.** `docgap.py` on a fixed synthetic log of 300 requests is byte-identical on re-run and matches a hand-computed file for 5 clusters (Wilson bounds, ranking, the 多人重複詢問 table).
    - (g2) **AI export, canaries and differencing.** The synthetic logs plant canary questions, identifiers, product names, corrections and user names, including a canary request alone in its own section.
      - No canary string or question-derived identifier appears in any export file.
      - Only allowlisted columns appear (schema test).
      - **Zero → one:** a lone request in an otherwise empty section creates no row. The export is byte-identical with and without it.
      - **Below → at threshold:** for a row at 4 requests, adding one creates the row with bucket `5–9` and no other changed byte. For a cell at 4 inside a published row, adding one changes only that cell from blank to `5–9`. These are the documented, accepted disclosures ("≥ 5 requests").
      - **Bucket edge:** a 9 → 10 change alters only that cell's bucket.
      - **Every cell below 5 is blank**, a 0 cell and a 3 cell render identically, and no published total exists.
      - **Three consecutive monthly releases:** with and without the lone canary request, every month's export is byte-identical.
      - Re-running the export for a closed month is byte-identical, and the tool refuses to re-issue a month whose sha256 is anchored.
    - (g3) **Permissions.** As user `ben`, opening any file under `<state root>` or the RD view fails with EACCES; opening the export succeeds.
    - (h) `curate.py` de-identification masks the planted e-mail addresses, phone numbers, ID numbers and user display names, and keeps the planted identifiers and product names.

34. **Load, latency, soak** (this machine; reported, not judged, PROCESS-ISSUES #6).
    - N concurrent synthetic staff (default N = 10) ask dev questions with 5–20 s think time for 30 minutes.
    - **Report:** p50 / p95 / max per stage, queue wait, `rejected_busy`, errors, CPU / RAM peak, the iGPU memory, and cold start (worker start to `/readyz`).
    - **Required:** 0 errors other than `rejected_busy`, and 0 lost or broken records.
    - **8-hour soak** at a low rate: RAM growth is reported; growth > 25 % fails.
    - **Search-mode budget, proposal:** p95 ≤ 5 s at N = 10 is reported against it. D1's 15 s applies to answer mode.

35. **Operations.** Restore the latest backup into a temporary state root and verify the chain against the anchors. Roll back to the previous release in ≤ 10 minutes with the smoke set passing. The window stop at 22:40 is checked, and so is the refused start while a non-desktop process holds the iGPU.

36. **1b pilot exit criteria: acceptance of "search-mode local operations only"** (measured from real use; claude_2 sees only the 21b export and the counts the human reviewer writes into the Result).
    - **Volume:** at least 2 weeks of use.
      - **Attempted** = distinct `request_id`s inside the service window: every final status except `outside_hours`, each `request_id` counted once.
      - **Outside-hours** submissions = distinct `request_id`s with status `outside_hours`, reported separately and not part of the attempted denominator.
      - **Reached the worker** = attempted minus `rejected_input` minus `rejected_busy`.
      - **Completed** = status `ok`.
      - Required: at least 200 completed requests from at least 3 users.
      - Every status is reported with its count and denominator. `rejected_busy` and `outside_hours` are shown separately from errors.
    - **Reliability:** `error` + `refused_guard` ≤ 1 % of requests that reached the worker. The count, the denominator and the two-sided 95 % Wilson interval are reported (at n = 200, the rule allows 2 errors and is uncertain). Every error class is explained.
      - The daily chain-and-anchor check is ok and every day is closed.
      - 0 iGPU window violations.
      - One restore drill from a real-data backup, run by the operator or `dexrag` (no AI).
    - **Human-reviewed quality sample (new; no AI).**
      - **Sample:** a pre-registered random sample of 50 completed requests (all of them if fewer), drawn by `sha256(request_id)` order. The human curator reviews it in the curator tool.
      - **Per request, the reviewer records:**
        - (1) whether the question is answerable from the documents (yes / no / unsure);
        - (2) whether relevant evidence is in the top 6 (yes / no);
        - (3) wrong-product evidence at rank 1, and its count in the top 6;
        - (4) missing evidence: answerable but not found;
        - (5) whether the user gave feedback.
      - **Output:** exact counts (no text) go to the RD view and to the Deploy-1 milestone Result. The human reviewer writes those counts in the Result, and they do not go into the AI export. They cover relevant-in-top-6 among answerable, wrong-product at rank 1, missing evidence, and feedback coverage (feedback-given / completed), each with k / n and a two-sided 95 % Wilson interval.
      - **Pre-registered reference** (judged by the D2 three-outcome rule): relevant-in-top-6 ≥ 0.90 among answerable questions, and wrong-product at rank 1 ≤ 0.05. At n = 50 the wrong-product reference can never be "met", because the Wilson upper bound for 0 / 50 is about 7.1 %. It can only be "uncertain" or "not met", and the sample is diagnostic evidence. A result that is **not met** blocks the 1b acceptance until it is explained and fixed or re-measured. An **uncertain** result is reported and does not block.
    - **Reports:** two consecutive weekly RD views and one monthly AI export, both reproducible.
    - **Pilot summary:** counts only.
    - **Label:** the pilot ends with 「claude_2 ACCEPTED（待最終驗收）— search-mode local operations only」. Answer mode, the complete local RAG and go-live are not covered (item 31; decision 14).

### Reviews

- Fault-finder on rev 1: done (Opus 5.5, `reviews/2026-10-29-Deploy1-spec.md`).
- Codex review A on rev 2 and Codex review B after 1a: both gpt-6-sol, high (decision 11). Codex receives the spec, code, test logic and aggregate results only. It receives no logs, real questions, corrections or PDFs (ADVISER A7).
- rag-reviewer after 1a against this section, and again after 1b on the pilot aggregates.
- Raw texts go to `reviews/YYYY-MM-DD-Deploy1-*.md`.

### Operator list (decision 13: one list, raised only when blocked)

37. Items, with what each one blocks:
    - **O1, pilot users (blocks 1b):** who the colleagues are. Whether opening one HTTPS port on this bench machine to the office LAN needs IT's consent.
    - **O2, retention (must be decided before 1b; real-name logging is blocked until then):** confirm the 24-month redaction proposal and early-erasure handling, with HR / legal as the operator sees fit (items 16, 20).
    - **O3, AI access to real question text (blocks promoting curated items into `eval/`; does not block 1a or 1b):** whether de-identified, curator-checked real questions may enter the repo where AI agents read them. Any other AI access to real log text stays forbidden.
    - **O4, final acceptance set (blocks nothing now; the sealed pool is deferred, item 24):** whether staff lookup questions may count toward the approved real-question final acceptance.
    - **O5, off-machine backup (does not block 1b; risk reported):** a disk or location for backup copies.
    - **O6, the human curator (blocks curation and the item 36 sample, so it blocks the 1b exit):** who curates, reviews the quality sample, and brings errata candidates to RD.
    - **O7, agent deny rule (blocks 1b real data):** add a Claude Code permission deny rule for `/var/lib/dexmart-rag/` and the RD view path, as defence in depth next to the OS permissions. Agents cannot set their own permissions.

### Out of scope

- AWS, SSO, domain, instance choice, cost and cloud monitoring (Deploy-2)
- CPU-only serving claims (a Generation-1 measurement)
- serving any tier other than L3 to real users, and every item 12a prerequisite (tier-scoped product prompts and lookup data, per-tier OS isolation, live instrumented tests, per-tier Gate fits, the customer-phase map)
- the sealed pilot-question pool (deferred, item 24)
- a simpler search configuration that avoids the iGPU window (Codex A optional experiment; it may be measured as an experiment, never adopted in Deploy-1 without data)
- editing `retrieve.py`, `package.py`, any `llm1.CODE` file, freezes, fits, prompts or stored outputs
- generation and model choice (Generation-1), errata adoption (QC-1, D4), ESCALATE
- held-out rotation; multi-turn (D7)
- embedding-based clustering
- any AI reading real log text
- any external API

### Later: Deploy-2 (written after Deploy-1 local acceptance; outline only)

- Company AWS account, ap-northeast-1. Separate from the benchmark host `i-0c69…`.
- Private subnet, outbound denied, artifacts staged through a company S3 bucket.
- HTTPS via an internal ALB or an internal CA.
- k8s or not, per PROJECT_CONTEXT, decided with IT.
- Company SSO, if it exists (verify the ALB OIDC header including signer ARN, `exp` and `kid`).
- Instance class from Generation-1's measured configuration: CPU-only or an entry GPU, and an iGPU-free rerank path measured against today's scores.
- Office-hours auto start / stop and EBS-only persistence.
- A cost estimate to verify.
- Backups via snapshots / S3; customer tiers.
- Operator / IT items: account, domain, SSO, budget, go-live date.

### Choices claude_2 makes (decisions 12–13)

| # | Choice | Rev 2 decision | Why |
|---|---|---|---|
| K1 | Web stack | FastAPI + uvicorn, pinned with hashes | PROJECT_CONTEXT direction; no conflict to raise |
| K2 | Search path | laptop path with iGPU rerank, parity with `retrieve()` | the only live path here (R1) |
| K3 | Gate in search mode | logged `gate_nonfrozen`, not shown | not the frozen Gate (R2) |
| K4 | Tiers | `access_levels.json`; one store set per tier; only L3 approved for real serving; lower-tier isolation unproven (12a) | stores are corpus-bound (R4); full-registry LLM-ID prompt; shared OS user |
| K5 | Record level | max(asker, evidence, recognised product / identifier) | questions themselves can carry higher-tier facts |
| K6 | Log integrity | hash chain + hourly and day-close anchors by a separate user; redaction records, never whole-day deletion | tamper-evident from the anchor on; detection window ≤ about 1 h, stated |
| K7 | Data access | AI reads only the 21b allowlisted monthly export; RD view and raw stores protected by OS permissions; human curator after program de-identification | PROJECT_CONTEXT 2026-10-26; PIPELINE rule 7; Codex A RC1 |
| K8 | Window | weekdays 09:00–22:30, hard stop 22:40, iGPU holder check | operator's evening iGPU use |
| K9 | Defaults | N = 10, queue 8, 20 per minute, < 256 rerank tokens, 8 h session, 24-month retention proposal | starting points; measured or confirmed |

### Rev 1 → rev 2 (fault-finder `reviews/2026-10-29-Deploy1-spec.md`)

| # | Finding | How resolved |
|---|---|---|
| 1 | BLOCKER: live rerank is iGPU-only; "CPU only" is false | R1 states it; search mode runs on this machine's iGPU with parity kept (items 4, 30a); option S and every CPU-only claim removed; CPU serving is a Generation-1 measurement; iGPU window and holder check (item 26) |
| 2 | BLOCKER: real logs reach claude_2 | No AI reads raw logs, packages, corrections, curation or errata text (item 22); the doc-gap report is aggregate-only (item 21); a human curator works with program de-identification first (item 22); AI access to de-identified items is O3; Codex gets none |
| 3 | Decisions 13 and 14 ignored; PASSED deadlock; no local real-use phase; no LAN TLS | Basis cites 13 and 14; answer mode gates on 「claude_2 ACCEPTED（待最終驗收）」 (items 5, 30c); 1b is a local pilot with exit criteria (item 36); LAN TLS via a local CA (item 9); local pilot ≠ go-live (scope note); one operator list (item 37) |
| 4 | Premature cloud and SSO | All AWS, SSO, ALB and `cryptography` items moved to the Deploy-2 outline |
| 5 | Cannot intersect stored score dicts; subset stores refused | R4 corrected; separate per-tier stores built offline (rerank pairs selected by the document-hash half of `pair_key`), with their own corpus meta; one worker per tier (item 12); 32(b) instruments chunk lists |
| 6 | Tier-leak fixture not runnable | Temporary state root, local granite encoder, stub plus optional live iGPU scorer, a test-only route table, `index/` hashed before and after (item 32) |
| 7 | 1,000 characters vs the 256-token rerank cap | Token-based limit < 256 under the gte-rr tokenizer, with a 255/256 test (items 6, 30h) |
| 8 | SystemExit escapes the boundary | `except BaseException` at the worker boundary, mapped to statuses, with a test (items 7, 30e) |
| 9 | No external anchor | Anchor user and directory, the operator's daily summary, weekly committed anchors; truncation and recompute tests (items 16, 33d) |
| 10 | Record level ignores the asker | `record_level` = max(asker, evidence, recognised product / identifier); rule-2 keys use the tier route; test 32(d) (items 19, 21) |
| 11 | `deploy/state` inside the repo | State root outside git by default, start refused inside a work tree, `.gitignore` backstop (items 10, 30i) |
| 12 | Retention misses derived stores and git history | Item 20 covers every store; real text never enters git; promotion only after O3 |
| 13 | Search audit lacks "why" | Full search trace logged as ids and numbers; search-mode replay test (items 17, 33e) |
| 14 | Runtime tier change vs immutable release | Document-level change = new release; user-level changes audited; `tier_map_sha256` in every record (item 15) |
| 15 | FastAPI / k8s conflict unreported | FastAPI adopted per PROJECT_CONTEXT (K1); k8s deferred to Deploy-2 as a cloud matter; nothing is overturned (R13) |
| 16 | Effort reopened; fault-finder model misnamed | Codex A and B gpt-6-sol high per decision 11, not an operator item; fault-finder named Opus 5.5 |
| 17 | Item 25 asked the wrong question; pool corrections unblind | Split mechanics are claude_2's; the operator question is O4 (substitute for the final acceptance); pool corrections held back (item 24) |
| 18 | `cryptography` dependency claim | Moot: removed from Deploy-1 |
| 19 | ALB header check incomplete | Moved to the Deploy-2 outline with signer ARN, `exp` and `kid` |
| 20 | No "no match" page in search mode | Restated as route and evidence equality between hidden and unknown products, via the route wrap (items 14, 32c) |
| 21 | Unbounded caches | Daily worker restart clears them (R9, item 26); 8-hour soak (item 34) |
| 22 | Manifest misses flags and guard inputs | `gate2` and `lookup` pinned, non-ADOPTED refused; guard inputs listed (items 5, 28) |
| 23 | "Public pieces" wording | Private helpers named; item 32 is the only evidence for the subset path (item 4) |

Rows 2, 9, 10, 12, 17 and 20 above were superseded in rev 3 (see below).

### Rev 2 → rev 3 (Codex review A `reviews/2026-10-29-Deploy1-codexA.md`, FAIL)

| Codex A required change | Resolution in rev 3 |
|---|---|
| RC1: close the AI-facing report boundary before real logs; allowlisted aggregate export with no question-derived identifiers or restricted section text; test repeated releases and differencing with synthetic canaries; keep the RD view access-controlled; enforce the raw-log boundary by file permissions and the export path | Item 21 splits into 21a (RD view, `dexrag` 0700/0600, web roles `curator` / `rd` only, never given to an agent) and 21b (allowlisted columns, evidence-derived product only, bucketed counts with `<5` plus complementary suppression, non-overlapping monthly windows published once and immutable). OS users and modes in item 2; `ben` cannot read the raw stores; O7 deny rule as defence in depth. Tests 33(g2) cover canaries, linear-solve recovery and 3 releases with and without a lone canary; 33(g3) covers EACCES |
| RC2: narrow or substantiate tier isolation; only L3 for real serving; lower-tier isolation unproven; prerequisites (tier-scoped product prompts and lookup data, filesystem isolation, instrumented live tests on every model input, response, log view, package, error, export); replace evidence equality with an unauthorized-content / existence-signal test | Goal and K4 state that only L3 is approved and lower tiers are unproven. Item 12a lists the prerequisites, including `llm1.product_list()`'s full registry and the shared OS user; none is built. Item 14 and test 32(c) are rewritten: no unauthorized content, no existence signal, no evidence equality, with "0 observed ≠ proof" stated. Latency side channel recorded as a gap |
| RC3: consistent log integrity and deletion; atomic day closure and anchoring; the detection window; deletion that keeps an auditable record; resolve O2 before 1b | Item 16 adds hourly anchors, an atomic `day_close` → rename → 0400 → anchor sequence, unclosed-day detection, an explicit detection window, and redaction by tombstone record plus redacted copy keeping the original hashes, then re-anchoring. Never whole-day deletion. Item 20 retention becomes redaction. O2 must be decided before 1b; real-name logging is blocked until then; 1a proceeds. Tests 33(d), (d2), (d3) |
| RC4: give 1b a decision it can support; human-reviewed sample (relevant, wrong-product, missing evidence, feedback coverage); attempted vs completed; busy and outside-hours separately; label "search-mode local operations only"; the stub and 30 dev questions cannot authorize answer mode | Item 36 rewritten: attempted vs completed definitions, per-status counts with busy and outside-hours separate, Wilson on errors, a 50-request human sample with five fields and a pre-registered D2 reference, label 「— search-mode local operations only」. Item 31 makes answer-mode acceptance separate, on Generation-1 hardware, with its own human sample and severity counts. Goal states decision 14 is not relaxed |
| Optional: defer the sealed pilot pool | Deferred (item 24); O4 kept, blocking nothing |
| Optional: a simpler search config avoiding the iGPU window | Out of scope as an adoption; may be measured as an experiment |

### Rev 3 → rev 4 (Codex review A2 `reviews/2026-10-29-Deploy1-codexA2.md`, FAIL, 4 targeted edits)

| Codex A2 change | Resolution in rev 4 |
|---|---|
| 1. AI export contract: a lone request can create a row or cross `<5` → `5–9`; exact pilot counts conflict with the allowlist; define row omission; test zero → one and bucket boundaries; say where exact pilot counts go; narrow the claim | 21b: a row appears only at ≥ 5 requests for the whole month; cells < 5 are blank (0 and 1–4 look the same); no totals. The claim is narrowed to "suppresses single-request disclosure under the tested rules", and the accepted "≥ 5" disclosure is stated. Exact pilot counts go to the RD view and to the Result written by the human reviewer (item 36). Test 33(g2) covers zero → one, 4 → 5 for rows and cells, the 9 → 10 edge, blank equivalence and 3 releases |
| 2. Anchoring and redaction: read-only digest handoff or scoped access, tested under the OS permissions; field-by-field check before the old file is removed; active files and other retained text stores; "crash-recoverable" day closure | Item 16: `dexrag` writes digests to a 2750 / 0440 handoff directory, and `dexrag-anchor` reads only that (test 33(d4)). Day closure is described as crash-recoverable with idempotent steps (test 33(d2)). Redaction closes the active day first, verifies field by field before deleting the old file (abort test 33(d5)), and covers every retained text store (step 6; test 33(d6)). Backups expire in 35 days |
| 3. One request-counting rule: each `request_id` once; outside-hours records or exclusion; align items 2, 33, 36 | Every submission gets one `request_id`. Outside-hours submissions get a minimal record with no question text (items 2, 17), are counted separately, and are not in the attempted denominator. Item 36 defines attempted, reached the worker and completed. Test 33(a) checks one outcome per `request_id` |
| 4. Synthetic tier assertion: exclude user-supplied question bytes; keep the check on server-added content and observable status | Tests 32(a) and 32(c) scan server-added bytes only, with the echoed question excluded; status, HTTP code and structure are kept as signals |

### Result

- 2026-10-29 phase 1a built (77617e8). rag-reviewer round 1 `reviews/2026-10-29-Deploy1-1a-review.md` 有條件通過. Fixes 10879e0: redaction back to spec 16 plus a per-record nonce, `rejected_rate`, Cf-only questions count as empty.
- 2026-10-29 30(a) met (b1ebce3): 547/547 parity, 0 differences, live iGPU rerank (dev_v5 168 now scored); source `eval/results/Deploy1_1a_parity.json`. `live_igpu` was hand-corrected because the merge-time GPU check saw the operator's chrome; the tool fix records the device during the run, then 30(a) is rerun.
- 2026-10-29 rag-reviewer round 2 `reviews/2026-10-29-Deploy1-1a-review-r2.md` 不通過: a second redaction of the same closed file aborts (🔴, regression from the round 1 fix); a target without `nonce` is silently skipped (🟡); `live_igpu` is taken at merge time (🟢). Fixes in progress; round 3 follows.
- claude_2 rulings under decision 16 (2026-10-29; the review's operator items 1–3 and 5):
  1. **`rejected_rate`** (HTTP 429) is a seventh item 17 status. Rate-limited submissions are kept out of `rejected_busy`, so the item 25/34/36 busy counts measure capacity only. Item 36 counts them with `rejected_input` as not reaching the worker.
  2. **NFKC (item 6):** the checks and the log use NFKC; search gets the original text with control characters stripped. This keeps byte parity with `retrieve.retrieve()` (30(a)). Probe C showed BOM / ZWSP prefixes give the same tokens.
  3. **`nonce` (item 16 step 4):** every record carries a random per-record `nonce`, which is redacted with the text fields. It belongs to the approved field list, so an unsalted hash of the redacted text cannot be confirmed.
  4. 1a is not marked until round 3 passes, the 8-hour soak (item 34) passes, and 33(d4) / 33(g3) run after `install.sh` (operator, sudo; on the final-acceptance list).
  5. This Result is the record of the rulings; README and `Deploy1_1a.json` point here.
- 2026-10-29 rounds 3–5:
  - Round 3 `reviews/2026-10-29-Deploy1-1a-review-r3.md` 有條件通過. Findings: paused redaction left the older copy; 30(a) did not check for an Intel GPU and did not bind code hashes.
  - Round 4 `-r4.md` 有條件通過. Finding: an orphan new file after a failed handoff blocked every later redaction.
  - Round 5 `-r5.md` **通過**.
  - Fixes 4eeb6ed, 93d354a, 9e39284, 8de9db6.
  - 30(a) met: 547/547, 0 differences, recorded device Intel UHD (iGPU), code hashes bound. Tests 85 pass / 4 skip (install.sh users).
  - 1a stays unmarked until the 8-hour soak (item 34) and 33(d4) / 33(g3) after `install.sh`.

## MVP-3（新題庫＋corpus_v3 索引）— the 300-question bank on corpus_v3 and the corpus_v3 index on the T48 path, toward the 11/9 MVP (spec 2026-11-01, written by claude_2 under COLLABORATION decision 12; operator brief 2026-11-01 「開始下一階段：新題庫 + corpus_v3 索引，目標 11/9 MVP」; stage acceptance 「claude_2 ACCEPTED（待最終驗收）」 after rag-reviewer)

Sources (binding, quoted from `docs/COLLABORATION.md`, nothing added):
- 21.5: 「驗收：Sonnet 出約 150 題、另一個代理驗證，一半開發、一半留到交付前盲測（不走 Benchmark-10 的封存與暗樁）。門檻放寬為 ≥ 90 % 回答、≤ 2 % 錯誤。」 The question source and count are replaced by 22.6; the split and the threshold stay.
- 21.9: 「150 題以查規格為主：數值約 60 %、意思（LED、警報、開關、參數功能）約 25 %、簡單設定約 15 %；寫法照外部客戶原話（口語、錯字、型號寫法不一）；先只做繁中。」 and 「答案一句話加來源頁碼；手冊沒寫就說沒寫並建議轉工程部，不猜；沒說產品先反問…」. 「先只做繁中」 is replaced by 22.6 (中英各半); 「圖只留『[圖] 標題』」 is replaced by 22.3.
- 22.3: 「圖轉文字＋尺寸表與接線表（結構化）＋附原圖…回答用到圖時顯示原圖與頁碼。」
- 22.4: 「問什麼語言優先引用那個語言版；中英數值不一致時兩值都列、進工程部確認表。」
- 22.6: 「題庫：Codex 出約 300 題，中英各半，一半封存；Opus 抽查答案與頁碼。舊 150 題作廢。」
- 22.7: 「建索引（embedding）、重排、產品辨識都在 GPU 主機跑 T48」; 「筆電只跑清理」; GPU host commands by the operator (decision 6).
- 22.9: the 9 confidential manuals may be used for Codex questions and indexed on AWS L40S, 「用完關機」.

### Items

1. **Question bank.** About 300 questions written by Codex (gpt-6-luna, effort max) from `corpus_v3/src/`, half zh, half en; half dev (`eval/mvp3_dev.jsonl`), half sealed outside the repository. `eval/mvp_dev.jsonl` (150) is void. Types per 21.9 plus clarify (no product named) and abstain (the manuals do not say).
2. **zh / en conflicts (22.4).** Questions on a `corpus_v3/CONFIRM.md` §3 row carry its id; listing both values counts as correct.
3. **Checker.** `eval/check_mvp_questions.py`: every evidence text appears verbatim on its page of `corpus_v3/src/<doc>.md` (fig blocks included); docs and page counts from `corpus_v3/docs.json`.
4. **Spot check (22.6).** Opus checks answers and pages on a sample; errors are fixed by Codex and re-checked by the checker.
5. **Sealed handling.** New name, outside the repository; the old sealed sets are not opened; agents that see retrieval output never read sealed questions.
6. **Index switch (22.7).** `DEXRAG_MVP=3` selects corpus_v3 → `index_mvp3/`; `DEXRAG_MVP=1` (corpus_v2 → `index_mvp/`) is kept unchanged as the comparison baseline.
7. **Build and chunking on the laptop; embedding, rerank, product ID on the GPU host (22.7).** One job script for the host; the job carries the figure PNGs (22.3).

### Choices claude_2 makes (decision 12, 2026-11-01)

- Counts: 300 = 240 answerable + 30 clarify + 30 abstain; per language 150 = value 72, meaning 30, setup 18, clarify 15, abstain 15 (60 / 25 / 15 % of answerable). Dev and sealed get 150 each; their (lang, category) counts differ by at most 1 (clarify and abstain cells of 15 are odd; the extra row goes to dev and sealed in turn).
- Per-document answerable counts by the square root of the page count, at least 4 per document, 120 per language; an answerable question is written in the language of its first evidence document (`eval/mvp3_plan.json`). Six Codex batches by product family plus one for clarify / abstain (`eval/mvp3_QBRIEF.md`, `eval/mvp3_qjob.sh`).
- About 15 value questions are conflict-tagged (bvp-com, bvp-ss, dev-com, dev-um, ev-ss, m1-um pairs; canopen has no §3 row).
- Questions avoid CONFIRM.md §1 `[待確認]` and §2 items: engineering has not confirmed them, so they cannot be ground truth.
- Clarify needs evidence from ≥ 2 products; abstain needs ≥ 2 search terms with 0 hits in every manual of that product (both languages).
- Split: stratified by (lang, category, product), fixed seed; sealed file `/data/mvp3-sealed/mvp3_holdout.jsonl`.
- Opus spot check: 60 questions stratified over both halves, by one fresh agent that has seen no retrieval output; its report lists ids and verdicts only.
- Index visibility under `DEXRAG_MVP=3`: the MVP serves internal staff (21.2), so the 9 confidential-notice manuals are retrievable; serving them is on the operator list before go-live.
- Measured in this stage: checker PASS, spot-check error rate, dev retrieval hit rates (first stage, after rerank) and product ID. The ≥ 90 % answered / ≤ 2 % error bar applies to the end-to-end answers on the sealed half before delivery; this stage does not claim it.

### Out of scope

Answer generation and the chat UI, Gate refit on index_mvp3, any sealed-half scoring, page-image retrieval (22.3: after the MVP), engineering's answers to CONFIRM.md (errata after they reply, 21.9).

### Result

- 2026-11-01 question bank: 7 Codex batches (gpt-6-luna, max), 300 rows; `eval/check_mvp_questions.py --final` PASS (300 rows, 0 problems). Dev `eval/mvp3_dev.jsonl` 150, sealed `/data/mvp3-sealed/mvp3_holdout.jsonl` 150 (mode 600, outside the repository); per language value 72, meaning 30, setup 18, clarify 15, abstain 15; 15 conflict-tagged rows; every one of the 27 documents has its planned count.
- Opus spot check (60 rows, 29 dev + 31 sealed, `reviews/2026-11-01-MVP3-spot-check.md`): 53 OK, 5 FIX, 2 WRONG (1 ambiguous, 1 built on a CONFIRM.md §2 item); no wrong page, no answerable abstain row. Codex fixed all 7 and, in a sweep of all 300 rows for §1 / §2 items, replaced 1 more; checker PASS, dev / sealed membership unchanged (id, lang, category, product and first evidence doc kept). The spot check also found a PDF self-contradiction (ev-com-en p14 state 9 vs 8 in the register lists), added to CONFIRM.md §2. The checker gained a MARKUP rule (evidence with `#` heading markers never matches a chunk); 1 row fixed.
- Index: `DEXRAG_MVP=3` → `index_mvp3/` (1844 chunks, all 27 manuals, the 9 confidential-notice ones included for internal staff); `index_mvp/` untouched; `test_mvp_index.py` 6 passed. All 492 figure blocks map to a chunk by doc, page and caption, so an answer can show the PNG (22.3).
- CPU baseline (`eval/results/MVP3_bm25_dev.json`, BM25 only, not the T48 path): evidence hit @6 102/120, @50 119/120 (zh 52/60, en 50/60 @6); rule product route correct 150/150; 0 unreachable evidence items.
- GPU job ready (`mvp3_gpu.py`, `gpu_mvp3.sh`, `docs/GPU-RUNBOOK.md` MVP3): bge-m3 + m3-colbert on CUDA, gemma product ID, then mxbai over the union of the rule-route and gemma-route top 50; package 76 MB with the figure PNGs and dev texts only. Code review `reviews/2026-11-01-MVP3-code-review.md`: 3 🟡 + 1 🟢, all fixed. Waiting for the operator's host session.
- Not human-checked. The ≥ 90 % / ≤ 2 % bar is not measured here.
- 2026-11-01 rag-reviewer `reviews/2026-11-01-MVP3.md`: 有條件通過, no 🔴 / 🟡; items 1–6 met; item 7 ⚠️ until the GPU session runs (after-rerank hits and gemma product ID are measured then, with a follow-up check). Follow-ups: `/data/mvp3-sealed/` set to owner-only (draft batches were 664); conflict-tagged rows fall 4 dev / 11 sealed because the split stratifies by (lang, category, product), kept (claude_2, decision 12: more conflict rows in the blind test is the stricter side).
- Items 1–6: claude_2 ACCEPTED（待最終驗收）. Item 7: open until the host results are merged.
- 2026-11-01 operator (COLLABORATION 22.10, 「可以 那資料夾文件全部可以」): all 27 manuals, the 9 confidential-notice ones included, may be retrieved and cited in MVP answers for internal staff; the visibility choice above is confirmed. External customers: to be confirmed when 21.9 opens the system.
- 2026-11-02 GPU session (i-0c69a8517c63b94f1, started 09:06, `== MVP3 OK`, stopped and confirmed `stopped`; host data deleted by the operator before shutdown): index_mvp3 rebuilt after the 11-01 cleaning (1850 chunks) got bge-m3 vectors, m3-colbert and m3-sparse scores; gemma product ID on 150/150 dev questions; mxbai scored 6993/6993 pairs. `DEXRAG_MVP=3 python3 mvp3_gpu.py eval` → `eval/results/MVP3_T48_dev.json` (120 PASS questions, strict hit = evidence text on its doc and page): T48 @1 72, @3 102, @6 112, @50 118 (zh @6 55/60, en 57/60); first stage without rerank @6 109; product route gemma 144/150, rule 145/150 (the 6 gemma misses add a second product; gemma and rule routes differ only on mvp3-203, so both first-stage columns are equal). Code review `reviews/2026-11-02-MVP3-eval-code-review.md`: 1 🟡 (silent rule-route fallback when gemma output is missing), fixed; numbers unchanged.
- 2026-11-02 T48 dev misses @6 (8, `eval/results/MVP3_T48_dev_misses.md`): 0 data problems, no page fixed; 6 have the answer in the T48 top 6 on another page or the other language version (strict rule counts them as misses); 1 ranking miss (mvp3-149, rank 22); 1 question-bank problem (mvp3-111: gold is a printed range that 031bfff marks as a suspected misprint, and the manual has several Hall-count registers). Loosening the evidence rule is an operator / adviser decision; the strict numbers stay official.
- 2026-11-02 rag-reviewer `reviews/2026-11-02-MVP3-item7.md`: 有條件通過; item 7 requirements met; 1 🟡 (the MVP-3 sealed-name guard `SEALED_RX` was not in the guard inventory test, which had been failing since 0d540be), fixed with a test. Operator / adviser items: whether to loosen the evidence rule; mvp3-111 bank fix, and a check of the sealed half for questions on the 31 int16 notes by an agent that has not seen retrieval output.
- Item 7: claude_2 ACCEPTED（待最終驗收）.
- 2026-11-02 operator (COLLABORATION decision 24, 「兩項都核准」): MVP-3 **PASSED**.

## MVP-4（端到端答案）— answers on the T48 path for the 11/9 MVP, judged by decision 23 (spec 2026-11-02, written by claude_2 under COLLABORATION decision 12; operator 2026-11-02 「好 開始做筆電的部分…不要侷限於11/9才做完」)

Sources (binding): decision 23 (error = wrong value, wrong meaning or a cited page that does not hold the answer; answered = answerable answered, no-product question asked back, not-in-manual question abstained, out of all questions; MVP bar on the sealed 150: answered ≥ 90 %, error ≤ 2 %; top 6 vs top 10 measured on dev; judge = an independent agent, doubtful rows to the operator; a failed sealed run is fixed only for general causes and rerun on the same set, both scores listed). 21.9: one-sentence answer with source page; manual silent → say so and suggest engineering; no product → ask back. 22.4: zh/en conflicts list both values.

### Items

1. **Answer path.** `mvp4.py`: empty product route → clarify reply, no LLM; else T48 top k → the LLM writes up to 4 claims with an exact quote and a passage number (`mvp4_prompts/`, JSON schema); code drops a claim whose quote is not in its passage or whose numbers are not in its quote (a number the question states, with the same unit, also passes — operator 2026-11-02 「同意改規格」); no claim left → abstain reply; the reply and each claim's (document, page) are built by code from the surviving claims.
2. **Dev run on the GPU host.** `gpu_mvp4.sh`: the MVP-3 job, then the requests on the host, then three candidate LLMs (gemma4-26b-moe, qwen3-14b, qwen3.6-27b) × k ∈ {6, 10} on the 150 dev questions.
3. **Judge.** Clarify and abstain rows are scored by status. Answered PASS rows are judged by an independent agent against answer_key and the cited pages; doubtful rows go to the operator.
4. **Pick.** The (model, k) with the lowest dev error rate among those with dev answered ≥ 90 %; ties go to the smaller model, then k = 6.
5. **Sealed run.** The pick on the sealed 150 in a later host session; decision 23 bar.

### Out of scope

Chat UI and deployment, the 2-week internal shadow run and go-live (decision 23.7), multi-turn, page-image display (22.3 shows figures with answers; the PNGs are mapped, display comes with the UI), any change of retrieval settings tuned on sealed rows.

### Result

- 2026-11-02 laptop part: `mvp4.py` (requests / merge / answers / demo), `mvp4_prompts/`, `gpu_mvp4.sh`, runbook MVP4. Code review `reviews/2026-11-02-MVP4-code-review.md`: 2 🟡 + 2 🟢, all fixed. Question-bank fix 2 (Codex gpt-6-luna max, brief `/data/mvp3-sealed/jobs/fix2/brief.md`): rows whose gold rests on a noted manual error or is ambiguous — dev mvp3-111, mvp3-120, mvp3-242, sealed mvp3-040 rewritten; id, lang, category, product, gate and first evidence doc kept; checker `--final` PASS (300 rows, 0 problems). Package sha256 4babcff2…; waiting for the host session.
- 2026-11-02 dev host run (10:18–11:27, `== MVP4 OK`, 3 × 272 requests all run; host data deleted, instance stopped). First answers abstained on 28–42 answerable questions: the number check dropped claims that restate a number from the question (CiA 402, Byte 0) or wrote a cell break as a literal `\n`. General fix: a claim number may come from the quote, the question or the cited passage's title; a literal `\n` in a quote is whitespace. No question-specific rule.
- Judge: Codex gpt-6-luna (high), blind to model and k, 530 unique answered replies, run outside the repository (inside it AGENTS.md makes Codex a read-only adviser); verdicts `eval/mvp4_judge/verdicts.jsonl`; score `eval/mvp4_score.py` → `eval/results/MVP4_dev_score.json` (未經人工核對). Dev, answered / error of 150: qwen3.6-27b k6 148 / 0, k10 149 / 0; gemma4-26b-moe k10 143 / 1, k6 138 / 1; qwen3-14b k10 141 / 2, k6 141 / 3. Pick (item 4): qwen3.6-27b, k = 6 (error tie at 0, then k = 6) — superseded the same day, see the next line.
- 2026-11-02 second judge (Sonnet, 50 items: every non-correct Codex verdict plus 40 random from qwen3.6-27b k6): 45 / 50 verdicts equal, 47 / 50 agree on error vs no error. On the one disagreement in the pick, claude_2 checked ev-um p20: the quoted 100 ~ 500 Hz is the XH PWM range, not the pulse-frequency range (`eval/mvp4_judge/adjudicated.jsonl`). Rescored: qwen3.6-27b k6 147 / 1, k10 149 / 0. **Pick: qwen3.6-27b, k = 10.** Because Codex missed an error in a 40-item sample, the sealed run is judged by both judges on every answered row; disagreements go to a third fresh judge (claude_2 has seen retrieval output and, by MVP-3 item 5, does not read sealed questions), doubtful rows to the operator.
- 2026-11-02 rag-reviewer `reviews/2026-11-02-MVP4.md`: 有條件通過, 2 🟡 fixed (section-title numbers no longer pass, a question number passes only with the same unit; a quote no single page holds cites the page span). Dev rescored after the fix (8 changed replies judged by a fresh Sonnet judge): qwen3.6-27b k10 149 / 0 (2 incomplete), k6 147 / 1; gemma k10 142 / 1; qwen3-14b k10 140 / 2. Pick unchanged: qwen3.6-27b, k = 10. Items 1–4: claude_2 ACCEPTED（待最終驗收）; item 1 wording vs the number rule is an operator item.
- Sealed run prepared: `mvp4.py pack-sealed` writes `/data/mvp3-sealed/mvp4_sealed_job.tgz` (sealed questions only inside the tarball, mode 600); `gpu_mvp4_sealed.sh` runs the MVP-3 job on `sealed/questions.jsonl` (`DEXRAG_QFILE`), then qwen3.6-27b top 10 and the answers on the host; `mvp4.py merge-sealed` unpacks the result under `/data/mvp3-sealed/run1/`.
- 2026-11-02 **sealed run 1** (decision 23.6: first score, kept permanently). Host 12:34–13:17 (`== SEALED OK`; host data incl. `sealed/` deleted by the operator; instance stopped). qwen3.6-27b, top 10, 150 sealed questions, results only under `/data/mvp3-sealed/run1/` (score `MVP4_sealed_score.json`, counts and ids only). Judges: Codex gpt-6-luna (high, outside the repository) and a fresh Sonnet agent, neither has seen retrieval output, each judged all 117 answered rows: 114 correct, 3 incomplete each, 0 disagreements, so no third judge and nothing doubtful for the operator. **Answered 147 / 150 (98.0 %), error 0 / 150 (0 %; Wilson 95 % upper bound 2.5 %).** By gate: PASS 117 answered + 3 abstained (2 zh, 1 en), CLARIFY 16 / 16 asked back, ABSTAIN 14 / 14 abstained. MVP bar (≥ 90 %, ≤ 2 %) met on the point estimates. 未經人工核對. claude_2 did not read sealed question or reply text (counts and 12-hex item ids only).
- 2026-11-02 rag-reviewer `reviews/2026-11-02-MVP4-sealed.md`: 有條件通過, item 5 requirements met; 1 🟡 (a rerun would overwrite run1) fixed: `--run run<N>` refuses an existing run, run1 made read-only. Item 5: claude_2 ACCEPTED（待最終驗收）; PASSED needs the operator.
- 2026-11-02 operator (COLLABORATION decision 24, 「兩項都核准」): MVP-4 **PASSED**. The sealed 150 become the official regression benchmark; run1 (147 / 0) stays the first score, run2 onward are regression results.

## PH-1（Production Hardening：3 題不完整）— trace the 3 incomplete sealed replies and fix the general cause with the smallest change (spec 2026-11-02, written by claude_2 under COLLABORATION decisions 12 and 24; operator 「先 trace，按證據最小修」)

### Items

1. Root-cause report with a per-layer matrix, from stored evidence only: `docs/production-hardening/root-cause-3-incomplete.md`.
2. PR1: answers rows keep `chunk_ids`; the reply shows a deterministic notice for an annotation on the quoted line that the quote leaves out; a bilingual pair cites each side only on a page that holds its value; a suspected misprint is never stated as confirmed.
3. Measured offline by re-rendering stored claims into new runs (`mvp4.py rerender`); earlier runs never overwritten; every changed reply judged by two judges.
4. Error count on dev pick and sealed does not rise.

### Out of scope

Structural expansion, relation graph, exact lookup, required-claims model, prompt or model changes (later stages, only when data shows the need).

### Result

- 2026-11-02 run3: sealed 147 / 150 answered, 0 errors, incomplete 3 → 2 (REG-123 fixed); dev pick 149 / 0, unchanged. Details and run2 in the root-cause report. REG-167 and REG-038 still open (PR2).
- 2026-11-02 rag-reviewer `reviews/2026-11-02-PH1.md`: 有條件通過; 1 🟡 (identical notes on two matching rows were hidden) fixed, run3 unchanged. One judge split (gemma k10, not the pick) went to a third fresh judge: wrong_page, an error already in run1 that is now found. Run provenance files written. PH-1: claude_2 ACCEPTED（待最終驗收）.

## PH-2（較新版次為準）— apply COLLABORATION decision 25 to replies (spec 2026-11-02, written by claude_2 under decisions 12 and 25; operator 「以較新版次為主」「回答層：只答新版，譯成問題語言」)

### Items

1. Revision table per zh/en pair from each document's own revision history, with a ruling: `docs/production-hardening/revision-pairs.md`. Pairs whose dates do not show a clear newer edition stay "both listed" until engineering answers.
2. Render: for a decided pair, a claim on the newer side gets no conflict notice; a claim on the older side is replaced by the newer value with its page, only when that page holds the value (otherwise both versions stay listed).
3. Measured offline (`rerender` into a new run); conflict replies on decided pairs re-judged by two judges under the decision 25 rule; error count does not rise.
4. Later, with a GPU session: translation of the newer value into the question's language, and adding the newer twin's chunk to the context when only the older side was retrieved.

### Out of scope

Changing corpus text; deciding the undecided pairs (engineering).

### Result

- 2026-11-02 run4 (offline re-render, items 1–3): sealed 147 / 150 answered, 0 errors, incomplete 2 (mvp3-038, 167; REG-123 is complete under decision 25); dev pick 149 / 0, incomplete 2 → 1. 14 conflict replies on decided pairs (dev 8, sealed 6) re-judged by Codex and Sonnet under the decision 25 rule: 14 / 14 correct for both. Item 4 waits for the next GPU session.
- 2026-11-02 run5 (operator file dates, COLLABORATION 25.5: DEV communication manual en newer, EV spec sheet zh newer, BVP spec sheet one edition): 171 of 178 bilingual notes now resolve; bvp-ss 7 stay both listed. Sealed 147 / 0, incomplete 2; dev pick 149 / 0, incomplete 1. 17 conflict replies re-judged by Codex and Sonnet; one split (REG-167) to a third fresh judge: incomplete (its "before C.2: VR" sentence is true in both versions; the newer zh default A1 is missing).
- 2026-11-02 rag-reviewer `reviews/2026-11-02-PH2.md`: 不通過 (🔴 the older-side replacement dropped the claim's content; 🟡 three older-side rows stayed silent). Fixed: no claim is replaced; a notice names the newer and older values with verified pages, and the older side always gets at least a general notice. run6: sealed 147 / 0, incomplete 2; dev pick 149 / 0, incomplete 1; 31 changed replies, Codex and Sonnet 31 / 31 correct. Item 2 wording now reads as "older-side claim kept, newer value named in a notice" (claude_2, under decision 12).
- 2026-11-02 rag-reviewer follow-up (in `reviews/2026-11-02-PH2.md`): 有條件通過; previous 🔴 / 🟡 fixed; new 🟡 (a newer row flagged as a suspected misprint was still named as the one that applies) fixed, run6 unchanged. Items 1–3: claude_2 ACCEPTED（待最終驗收）. Item 2 spec wording change waits for the operator.

## PH-3（引頁精準）— a quote printed on more than one page is cited on the page whose context matches the claim (spec 2026-11-02, written by claude_2 under COLLABORATION decisions 12 and 24; operator 「筆電事情做一做 盡量讓codex做事情」)

### Items

1. `check()` cites the page among those that hold the quote inside the chunk whose quote line (a prose line with its paragraph lines above it; a table row alone) shares the most claim words; a tie keeps the first page, so a page changes only on evidence.
2. `rerender` applies the same rule to stored claims (candidate pages: the pages of every chunk that holds the quote; a tie keeps the stored page).
3. Measured offline into a new run: every claim of the dev pick and sealed whose quote is on more than one page, plus every changed claim, judged by Codex and a fresh Sonnet on the cited page; error count does not rise; no reply outside those claims changes.

### Out of scope

Prompt or model changes; a claim whose quote is on one page only (a general quote cited for a specific claim, e.g. gemma k10 c8d65d7ea60e before this stage).

### Result

- 2026-11-02 run7 (offline re-render of run6): 41 claims judged per page by Codex gpt-6-luna and a fresh Sonnet (all 31 multi-page-quote claims of the dev pick and sealed, plus every changed claim); the two judges agree on all 41. All 31 pick claims cite a supporting page; no pick reply changes on dev, 1 sealed reply changes (mvp3-034, page now the one both judges support). 7 non-pick dev replies change to a supporting page; 4 of them (qwen3-14b mvp3-008 and mvp3-138, k6 and k10) had a wrong page that the run6 reply judges had marked correct, and c8d65d7ea60e (gemma k10, run6 wrong_page) is now correct (its claim names XH; the row is printed under both Digital Inputs p2 and High Speed Digital Inputs p3). A first version moved one sealed claim to a wrong page (the claim words sat on the paragraph line above the quote); fixed by the paragraph context, demo assert added; the final run7 keeps the stored p8, which both judges had already marked as supporting in the same item (`old` field of r7-034); no second judging round. Scores: sealed 147 / 150 answered, 0 errors, incomplete 2 (unchanged); dev pick 149 / 0 (unchanged); gemma k10 errors 2 → 1.
- 2026-11-02 corpus_v3 figure text (same day, not part of this stage's measurement): extraction spaces inside fig blocks removed by Codex (`corpus_v3/FIGSPACE.md`): ev-um 208 lines, ev-ss-zh 6, dev-um-zh 3; every changed line equals the old one with spaces removed (script check); `verify.py` exit 0 for all three. The index is rebuilt at the next GPU session; run7 replies are byte-identical to the trial render on the old text. Until that rebuild, index chunks still hold the old spaced figure text: a quote taken from such a chunk passes `check()` but finds no page in src, so its cite falls back to the chunk's page range (35 lines sit in multi-page chunks). No live answers are produced before the rebuild (live runs are GPU sessions); the rebuild comes first in that session. claude_2 ruling: removing extraction spaces is a cleaning fix under the corpus_v3 cleaning rules (operator 2026-11-01: Claude owns the clean standard), not a PH-3 item and not a change of manual text.
- 2026-11-02 rag-reviewer `reviews/2026-11-02-PH3.md`: 有條件通過; 🟡1 (judge record of mvp3-143 showed the first version's page) clarified in provenance and here; 🟡2 (src ahead of the index) recorded above, index rebuild first at the next GPU session. PH-3: claude_2 ACCEPTED（待最終驗收）.

## PH-4（高風險保留題）— a new sealed set on high-risk topics (wiring, ratings, protection) in customer wording, because the 150 sealed questions are now readable (decision 24) (spec 2026-11-02, written by claude_2 under COLLABORATION decisions 12 and 24)

### Items

1. 100 questions by Codex (gpt-6-luna, max): `eval/mvp5_QBRIEF.md` (on top of `eval/mvp3_QBRIEF.md`), batches h1 (zh) and h2 (en) of 50: high-risk 35 (value 20, setup 8, meaning 7), other 7, clarify 4, abstain 4; at least half in words that share few key words with the manual.
2. Sealed: written and kept under `/data/mvp5-sealed/` (mode 700), never in git; claude_2 and agents that see retrieval output do not read question text. `eval/check_mvp_questions.py` PASS per batch.
3. Overlap with the MVP-3 sets counted by a script that prints counts only (same doc and page and evidence text); overlapping questions are dropped.
4. Scored end to end at the next GPU session (T48 + MVP-4 claims), judged as decision 23, before go-live.

### Out of scope

Changing the pipeline because of this set before it is scored; a dev half (the set is sealed only).

### Result

- 2026-11-02 questions: h1 and h2 by Codex, 50 each, checker PASS for both. Overlap with MVP-3 (same doc, page and evidence text) dropped 26; `/data/mvp5-sealed/mvp5_holdout.jsonl` keeps 74 (zh value 18, meaning 7, setup 7, abstain 4; en value 20, meaning 6, setup 7, clarify 1, abstain 4). Clarify is short (7 of 8 dropped: they reuse common facts); a top-up batch is optional. Scored at the next GPU session.
- 2026-11-03 scored (GPU session; index rebuilt after FIGSPACE; qwen3.6-27b top 10; judges Codex gpt-6-luna + Sonnet, 2 disagreements to a third fresh Sonnet, both correct; `/data/mvp5-sealed/run1/`): **answered 70 / 74 (94.6 %), error 1 / 74 (1.4 %)**: 61 correct, all 8 abstain and 1 clarify right; q3h2-035 wrong_page; 3 PASS questions abstained (q3h1-010, q3h1-031, q3h2-018). In all 4 the gold page was in the top 10 (ranks 1–4); the claim check dropped the claims: q3h1-031 the quote spans a line break in Chinese text (`，` + newline + `再設定`) and the check's whitespace rule adds a space the quote lacks; q3h1-010, q3h2-018, q3h2-035 the claim states a number its quote does not hold (`24V`, `015` / `030`, `0`), the safety rule working. The 8 identifier questions are all answered correctly; Lookup-2 returns a gold-page record for 8 / 8 but is not needed for this set. Same session dev (run8, index rebuilt): 150 / 150 answered, 0 errors, 2 incomplete (run7 149 / 0).

## PH-5（MVP 先採用 AI 預審值）— apply COLLABORATION decision 26 to replies (spec 2026-11-02, written by claude_2 under decisions 12 and 26; operator 「我覺得都先採用反正只是MVP而已」)

### Items

1. `corpus_v3/ai_rulings.json`: one customer notice (zh, en) per adoptable row of `docs/engineering-confirm-v2/engineering-confirm-v2-ai-checked.xlsx`, keyed by doc, page, note kind and note text (excerpt when one page repeats a note); every printed and proposed value verbatim from the row; checked by two independent checkers.
2. Render: a `[手冊疑似錯誤]` / `[手冊不一致]` note that applies to a claim shows the row's notice instead of the generic one; inferred rows add 「依手冊前後文推定，尚未經工程部確認」; engineering-required rows keep the current notice. A note placed on the quoted text itself always applies.
3. Measured: dev and sealed re-render (replies may not change: the question sets avoid these spots by design); a coverage check that a claim quoting each annotated row gets its notice; demo asserts.

### Out of scope

Changing corpus text; engineering's answers (they override, decision 25.4); translating the printed value inside a notice beyond the zh / en notice pair.

### Result

- 2026-11-02: 123 rulings (124 adoptable rows; row 83, a 31-place summary with no single note, is not mapped and keeps the generic notice). Notices written by Codex; numbers checked by script (rows 48 / 49 had a neighbour's values, fixed); Codex self-check 124 / 124 ok; independent Sonnet check found 5 more (rows 33, 58, 76, 78, 102: wrong printed value or zh / en mismatch), corrected. Coverage: 115 of 116 single-doc rows reach their notice when a claim quotes the annotated row (row 51: the quoted label `Motor1` is on two lines of the figure; 5 notes stand on their own line and attach to no quote). New rule `on_quote`: before it, a claim quoting a misprinted address (dev-com-zh 4061h) got no notice at all, because the note's numbers (4600h, 4602h) were not the claim's. Re-render of run7: 0 of 900 dev and 0 of 150 sealed replies change (no run8). Demo and `test_answer_check.py` (41) pass.
- 2026-11-02 rag-reviewer `reviews/2026-11-02-PH5.md`: 有條件通過; 🟡 (row 113's notice was about another typo on that row) fixed with row 118's notice; rows 17 / 26 (bilingual) keep the pair notice, which already lists both values (spec narrowing accepted by claude_2). PH-5: claude_2 ACCEPTED（待最終驗收）.
- 2026-11-03: row 83 (31 places printing -32767 ~ +32768) mapped as one 多份 ruling on its shared note text (commit 05b4354). Re-render of run7: 3 of 900 dev replies change, all mvp3-125 (gemma and qwen3-14b k-variants), notice line only (generic misprint notice → the range notice); 0 of 150 sealed.

## PH-6（核對誤擋）— three generic fixes to the claim check after PH-4 showed correct claims dropped (spec 2026-11-03, written by claude_2 under decision 12; operator checked q3h1-010: 「兩個寫法我認為都沒錯一個是規格書 一個是實際接線」)

### Items

1. A quote matches when it equals the passage text with the spaces next to a Chinese character dropped (a Chinese sentence broken across lines gains a space at the line end); a space between two digits or letters always stays.
2. A claim number may also be printed, with the same unit, in the header row of the quoted row's table (model columns such as OMS2-015 / OMS2-030; `Bit 12` never supports `12 ms`).
3. When a claim's numbers are not all in its quote, one line of the passages the model was given from the same manual (its own passage first) that prints every number of the claim with its unit (question numbers excepted; `24V` matches `24VDC`, never the 24 of `03-24`) supports it only on the quote's page or the next / previous page: the quote stays, the line is added, both pages are cited. Otherwise the claim is dropped as before.
4. A quoted table row that the PDF splits across a page break (last row of one page and first row of the next share the key cell and one leaves empty a cell the other fills) is cited on both pages, in `check()` and `rerender`.
5. Measured offline with `mvp4.py recheck` (every stored claim re-checked; a row changes only when a dropped claim now passes) on dev run7 (900), dev run8 (150), MVP-3 sealed run7 (150) and PH-4 run1 (74); every reply that changes is judged by Codex and a fresh Sonnet, a disagreement by a third fresh judge.

### Out of scope

Prompt or model changes; loosening any other rule (a number still has to be printed in the manual text the model was given).

### Result

- 2026-11-03: `mvp4.py recheck` (stored claims re-checked, no LLM call) and `rerender` on dev run7 900, dev run8 150, MVP-3 sealed run7 150: no claim regained, no citation change from PH-6 (rerender also shows the 3 mvp3-125 Hall notices of PH-5 and dev run8 mvp3-020 p76 → p49 of the same repeated canopen-zh row, which HEAD's rerender does too). PH-4 run1 74: 4 replies regain claims (q3h1-010 rule 3: the dev-um-zh p11 wiring row prints 24V, cited p10–11; q3h1-031 rule 1; q3h2-018 rule 2: OMS2-015 / OMS2-030 header; q3h2-035 rules 3–4: the 05-15 row continues on p24). Judges Codex gpt-6-luna and a fresh Sonnet per version: the first version had 035 wrong_page (split row cited on p23 only), so rule 4 was added; after the review fixes 010 was re-judged. Final (`/data/mvp5-sealed/run5/`): **answered 74 / 74, error 0 / 74**, both judges correct on all 4. Caveat: PH-6 was designed from these four PH-4 failures (operator checked q3h1-010), so run5 is not blind; the first PH-4 score (70 / 74, 1 error) stays the record and a fresh sealed set is needed to confirm.
- 2026-11-03 rag-reviewer `reviews/2026-11-03-PH6.md`: 不通過. Fixed: 🔴 space-dropped matching merged adjacent digit cells into a number the manual never prints (afs-ss-en `5 1` → `51`): spaces now drop only next to Chinese characters; 🟡 rule 3 could take a line from another manual or the 24 of `03-24`: same manual and number-with-unit only; 🟡 far pages became a page range: both pages only when the same or next page. The reviewer's three counter-examples are demo asserts.
- 2026-11-03 rag-reviewer follow-up (appended to `reviews/2026-11-03-PH6.md`): 有條件通過, no 🔴. Its two residual cases closed by claude_2: header numbers need the same unit (`Bit 12` no longer supports `12 ms`); a supporting line must be on the quote's page or the next / previous one (an unrelated far line of the same manual no longer replaces the quote). Recheck after this: dev run7 / run8 and MVP-3 sealed run7 0 changes; PH-4 output byte-identical to run5, so the run5 verdicts stand. PH-6: claude_2 ACCEPTED（待最終驗收）.

## PH-7（第二批高風險保留題）— a fresh sealed set to measure PH-6 blind, because PH-6 was designed from PH-4's failures (spec 2026-11-03, written by claude_2 under decision 12)

### Items

1. 100 questions by Codex (gpt-6-luna, max): `eval/mvp6_QBRIEF.md` on top of `eval/mvp5_QBRIEF.md`, batches h3 (zh) and h4 (en), same counts as PH-4.
2. Sealed under `/data/mvp6-sealed/` (mode 700), never in git; claude_2 does not read question text. `eval/check_mvp_questions.py` PASS per batch.
3. Overlap with MVP-3 and PH-4 questions (same doc, page and evidence text) dropped by a counts-only script.
4. Scored once at the next GPU session with the PH-6 code, judged as decision 23; this first score is the record.

### Out of scope

Changing the pipeline because of this set before it is scored.

### Result

- 2026-11-03 GPU run (qwen3.6-27b, k10, PH-6 code, rebuilt `index_mvp3`; answers and judging in `/data/mvp6-sealed/run1/`): 74 questions after the overlap drop; 71 sent to the LLM, 3 CLARIFY without it. Judged as decision 23: Codex gpt-6-luna first, fresh Sonnet second (57 / 58 agree), one disagreement (wrong_value vs incomplete) to a third fresh Sonnet: incomplete. **Record: answered 69 / 74 (93.2 %), error 0 / 74** (56 correct, 2 incomplete, 8 ABSTAIN and 3 CLARIFY as expected). PH-4 first score for comparison: 70 / 74, 1 error.
- The 5 not answered (all expected PASS): the gold page was in the LLM's top 10 for all 5 (ranks 1, 2, 7, 8, 8). 3 the LLM declined itself (gold at ranks 7, 8, 8); 2 the claim check dropped (one quote not in its passage, one number `48VDC` not in its quote).
- Against decision 23: MVP internal targets met (≥ 90 % answered, ≤ 2 % error); external go-live target (≥ 95 % answered) not met. claude_2 ACCEPTED（待最終驗收）.

## PH-8（PH-7 誤擋修正）— two generic claim-check rules found by the PH-7 diagnosis (spec 2026-11-03, written by claude_2 under decision 12; operator 「PH-7 結果 我們有辦法改善嗎」)

### Items

1. A quote that skips cells with `...` / `…` is accepted only when one line of its passage holds every piece, left to right, each piece whole (no `24` inside `240`); the span from the first to the last piece is then the quote (numbers and page checked against it).
2. The rule that a claim may restate a number the question states matches case-insensitively and reads VDC as V (VAC stays apart) (`48v`, `48 V`, `48VDC` are one number). A bare question number (`48`) still does not cover a claim's `48VDC`.
3. Measured offline with `mvp4.py recheck` (no GPU): PH-7 run1, PH-4 run5, MVP-3 sealed run7 and dev run8; a reply changes only by gaining claims; changed PH-7 replies judged as decision 23.

### Out of scope

The 3 PH-7 non-answers that need a GPU rerun (2 LLM declines, 1 alarm-table row in a sibling chunk outside the top 10): prompt wording and sibling-chunk expansion are a later stage. PH-7 is no longer blind after this stage; the next blind measurement is a fresh set or the go-live shadow run.

### Result

- 2026-11-03 offline `recheck` (no GPU): PH-7 run1 → 2 of 74 replies gain claims (the two diagnosed false drops); PH-4 run5 0 / 74, MVP-3 sealed run7 0 / 150, dev run8 0 / 150. The 2 changed PH-7 replies judged as decision 23 (Codex and Sonnet both correct): **PH-7 after PH-8 71 / 74 answered (95.9 %), 0 errors** (`/data/mvp6-sealed/run2/`). Not blind: the rules came from these two failures.
- 2026-11-03 rag-reviewer `reviews/2026-11-03-PH8.md`: 有條件通過. Fixed: 🟡 an accepted `...` quote is written back as its source-line span so the line's notes still show; VAC no longer counts as V; quote pieces must be whole (no `24` in `240`). Re-run unchanged (same 2 replies, same cites, 71 / 74, 0 errors). claude_2 ACCEPTED（待最終驗收）.

## PH-9（第三批高風險保留題）— a fresh sealed set to measure PH-8 and PH-10 blind (spec 2026-11-03, written by claude_2 under decision 12)

### Items

1. 100 questions by Codex (gpt-6-luna, max): `eval/mvp7_QBRIEF.md` on top of `eval/mvp6_QBRIEF.md`, batches h5 (zh) and h6 (en), same counts as PH-4. The brief asks for customer wording (everyday words, not always the manual's term), so PH-9 is not like-for-like with PH-4 and PH-7.
2. Sealed under `/data/mvp7-sealed/` (mode 700), never in git; claude_2 does not read question text. `eval/check_mvp_questions.py` PASS per batch.
3. Overlap with MVP-3, PH-4 and PH-7 questions dropped by `eval/mvp5_overlap.py mvp7` (counts only).
4. Scored once at the next GPU session with the PH-10 code, judged as decision 23; this first score is the record.

### Out of scope

Changing the pipeline because of this set before it is scored.

### Result

- 2026-11-03 Codex wrote 100 (h5 zh, h6 en; both checker PASS); the overlap script dropped 42 that repeat an MVP-3, PH-4 or PH-7 evidence span, leaving 58 (25 en, 33 zh; 8 ABSTAIN, 1 CLARIFY).
- 2026-11-03 GPU run (qwen3.6-27b, k10, PH-10 code with the first rule 7; one pack with PH-4 and PH-7, `/data/ph10-sealed/`, answers split to `/data/mvp7-sealed/run1/`). Judged as decision 23 (Codex and Sonnet, 46 / 46 agree correct). **Record: answered 55 / 58 (94.8 %), error 0 / 58.** All 8 ABSTAIN and the CLARIFY as expected; 3 expected-PASS questions abstained. claude_2 ACCEPTED（待最終驗收）.

## PH-10（回答格式＋口語對應＋同章節下一段）— the three changes for the 11/9 DEMO and the 3 PH-7 non-answers that need a GPU run (spec 2026-11-03, written by claude_2 under decision 12; operator 2026-11-03 DEMO decisions: the LLM decides concise or detailed; GPU today for format, the 3 remaining and the blind set)

### Items

1. `answer_type` (`concise` / `detailed`) in the same JSON call, after the claims; layout only. Concise: the claims in one paragraph, the notices under it. Detailed: numbered claims (a single claim is not numbered), one per line, each with its notices. Missing or unknown: detailed. Every kept claim and every notice appears in both layouts (demo assert).
2. Prompt rule: customers use everyday words; when a passage names the manual's term for what the question describes, answer with that term. The `insufficient` rule is not loosened.
3. Sibling chunk: a retrieved chunk of at most 300 characters also carries the next chunk of its section (one chunk; every chunk is under 3,000 characters, so a widened passage is at most about 3,300) unless that chunk is already in the list; written `a+b` in `chunk_ids`; switch `DEXRAG_SIBLING=0`.
4. Measured: offline, gold evidence text inside the top-10 context before vs after item 3 (dev; PH-4 and PH-7 counts only). GPU (qwen3.6-27b, k10): dev, PH-4, PH-7 against their earlier runs (answered, errors, and every ABSTAIN-expected item stays abstained or clarified); PH-9 blind record; `answer_type` accuracy on dev (value → concise; meaning, setup → detailed; target ≥ 90 %), counts only on sealed sets.

### Out of scope

Deploy-1 (operator: 「今天先不做DEMO展示先把事情用完」); the slides; a separate dev arm per change (the prompt rule and `answer_type` are measured together).

### Result

- 2026-11-03 offline, item 3 (`eval/ph10_widen.py`, k10 contexts of the latest runs): dev 3 passages widened, gold evidence text in context 117 → 117 of 120; PH-4 0 widened, 64 → 64 of 65; PH-7 3 widened, 61 → 62 of 63. Mean added characters per question 0–59. Short chunks with a next chunk in their section are rare (33 of 549 short chunks). MVP-3 sealed run7 stores no chunk ids, so it is not measured offline.
- 2026-11-03 rag-reviewer (before the GPU run) `reviews/2026-11-03-PH10.md`: 有條件通過. Fixed: 🟡 concise English claims were joined without a space (now one space; zh none); spec wording made exact (a single detailed claim is not numbered; a widened passage is at most about 3,300 characters); the offline measurement is `eval/ph10_widen.py`. Noted: the dev run8 rerender changes one cite (mvp3-020 p76 → p49) from the PH-6/PH-8 cite rules, not PH-10; the GPU run rebuilds every reply anyway.
- 2026-11-03 GPU dev run10 (qwen3.6-27b, k10, PH-10 code): status identical to run8 (120 answered, 16 ABSTAIN, 14 CLARIFY; no ABSTAIN-expected item answered); 3 passages widened. Judged as decision 23 (59 changed replies: Codex and Sonnet, 1 disagreement ruled by claude_2 under decision 25): **answered 149 / 150, error 1 / 150 (0.7 %)** against run8 150 / 0. The error: mvp3-153 adds a second claim (Multi-drive lite also replies in order) cited to ev-um p30, which holds only the Multi-drive (65h) rows; the lite fact is on p34 (wrong_page). New incomplete: mvp3-136 (zh / en conflict) now gives only the zh value, with answer_type concise; run8 gave both. One case, but it is the risk that a concise label makes the model write fewer claims.
- answer_type on dev: 75 / 120 (62.5 %) against the target ≥ 90 %. The model labels most questions concise (107 of 120), including 40 of 48 meaning / setup questions. 92 of the 120 replies have one claim, where both layouts are the same text; the label changes what the reader sees in 28 replies.
- 2026-11-03 operator 「改prompt比較直觀」: rule 7 rewritten (layout never changes the claims; write the claims first; detailed for how / why / setup / wiring / troubleshooting / meaning / difference, concise only for one value, code, pin, address, range or default; unsure → detailed). Measured by a second dev run in the same GPU session (run11).
- 2026-11-03 GPU sealed, same session (PH-10 code with the first rule 7): PH-4 run6 **74 / 74 answered, 0 errors** (65 correct after a third Sonnet on 4 disagreements; 3 incomplete; PH-4 first score was 70 / 1); PH-7 run3 **71 / 74, 0 errors** (the same 3 expected-PASS abstains as before PH-8: the term-mapping rule and sibling chunks did not answer them; the 2 judge disagreements were correct vs incomplete, which does not change the count, so no third judge). No ABSTAIN-expected item answered in any set. answer_type against category labels: PH-4 42 / 65, PH-7 35 / 60, PH-9 19 / 46. A Sonnet second judge opened a Codex run.log by accident while searching (PH-4 run6) and says it did not use it.
- 2026-11-03 GPU dev run11 (rewritten rule 7, same session): status identical (120 / 16 / 14). answer_type 79 / 120 (66 %; 36 of 48 meaning / setup questions still concise): the rewrite moved it by 4 questions. Judged (64 changed replies, Codex and Sonnet agree on all): **149 / 150 answered, 1 error** — mvp3-031 now gives 6098h methods 11–14 (home switch + negative limit + Z, p33) instead of Method 1 (negative limit + Z, p28); run8 and run10 gave Method 1. mvp3-136 incomplete again (zh value only). mvp3-153 correct this time.

## PH-11（排版依句數＋擋標題引文＋查表獨立檢索管道）— (spec 2026-11-03, written by claude_2 under decision 12; operator 2026-11-03: 「lookup那個資料數據表可以順手做好（Exact lookup 不應只是 BM25 的替代品，而應是獨立 retrieval branch）」 and 「所以prompt改其實也沒什麼用嗎？回答格式方面」 after the PH-10 answer_type results)

### Items

1. Layout by claim count: one kept claim → concise, more → detailed (numbered). The LLM's `answer_type` is stored but no longer sets the layout (it matched the category labels 62–66 %).
2. A claim whose quote is a section title (a `#` line of its passage) is dropped (`quote is a heading`); prompt rule 1 already forbids it. Found by dev run11 mvp3-031 (a heading that names a different homing method).
3. Exact-lookup branch: when the question names an identifier (`lookup_v3.keys`) and the gemma route names products, up to 3 Lookup-2 table rows of those products are added as passages of their own ahead of the retrieved ones (header row + row, cited on the row's page), skipping pages a retrieved chunk already holds for that manual; written `L#####` in `chunk_ids`; switch `DEXRAG_LOOKUP=0`.
4. Measured offline (`eval/ph11_offline.py`, counts and ids only) on dev run11, PH-4 run6, PH-7 run3, PH-9 run1; item 3 needs the next GPU run (dev + the sealed sets against their PH-10 runs).

### Out of scope

Feeding Lookup-2 section records (long); dropping `answer_type` from the schema (next GPU run decides together with item 3).

### Result

- 2026-11-03 offline: item 2 drops claims in 1 dev reply (mvp3-031: the wrong 6098h claim; the reply keeps the correct Controlword bit 4 claim, wrong → incomplete) and 1 PH-4 reply (q3h1-017, judged correct by both judges, becomes ABSTAIN: PH-4 74 → 73 answered); none in PH-7 or PH-9. claude_2 keeps the rule: one wrong value avoided outweighs one answer lost under decision 23 (≤ 0.5 % error, 0 high-risk). Item 3 adds rows for dev 7, PH-4 1, PH-7 3, PH-9 2 questions; a gold-page row among them for 0, 0, 0, 1: retrieval already holds the gold page for almost every identifier question, so the branch mostly adds other rows of the same key (twin manuals, other tables); its effect on answers is measured at the next GPU run.
- 2026-11-03 rag-reviewer `reviews/2026-11-03-PH11.md`: 通過. Its one open point (which rows when more than 3 match; corpus order put English rows first for a Chinese question and dropped later products) decided by claude_2: rows of the question's language first, then one row per product in turn (demo assert); offline counts unchanged. claude_2 ACCEPTED（待最終驗收）for items 1, 2; item 3 waits for the GPU run.
- 2026-11-03 GPU (qwen3.6-27b FP8, k 10, temperature 0; judges Codex gpt-6-luna then Sonnet, a third Sonnet on disagreements; verdicts reused by reply hash):
  - dev run12 (`eval/results/MVP4_dev_run12_answers.jsonl`, `eval/mvp4_judge/run12/`): **150/150 answered, 0 errors** (run11 149/150, 1 error); 117 correct, 3 incomplete. 28 replies changed, 25 judged new, both judges agree on all 25. mvp3-031 is incomplete, as the offline measure predicted.
  - Sealed, one combined pack (`/data/ph10-sealed/run2`, split per set): PH-4 run7 73/74, 0 errors; PH-9 run2 55/58, 0 errors; PH-7 run4 70/74, **1 error** (q6h4-030, wrong_value, third judge). The PH-10 runs were 74/74, 55/58 and 71/74, all 0 errors.
  - q6h4-030, ids only: the same `chunk_ids` as PH-7 run3, and no lookup row. Run3 kept one claim from the Chinese spec sheet (correct). Run4 adds a second claim from the English sheet, and that claim has the wrong pin. Same input at temperature 0, different output. The likely cause is a different vLLM batch mix: other prompts in the batch now carry lookup rows. This is not proven. Neither the lookup branch nor the layout change is the cause.
  - Lookup branch used on dev for 7 questions (mvp3-019, 020, 098, 127, 141, 159, 165); all 7 judged correct. claude_2 keeps `DEXRAG_LOOKUP` on. `answer_type` stays in the schema: it is stored for reference, and removing it would change the prompt and need another run.
  - Decision 23 targets, PH-7 against internal ≥ 90 % answered / ≤ 2 % error: met (1.4 %). Against external ≤ 0.5 % error: not met on PH-7 alone. Pooled sealed: 198/206 answered, 1/206 errors (0.49 %).
  - claude_2 ACCEPTED（待最終驗收）item 3.

## HW-1（主機規格對照：不同顯示卡 × 模型組合）— which local host runs the answer path without losing quality (spec 2026-11-03, written by claude_2 under decision 12; operator 2026-11-03: 「高機率之後會是使用主機直接用 所以要測試一下不同規格的電腦 跑不同組合的模型同時也不太降低品質」, 「24–32 GB 顯示卡的主機 或是更小規格的」)

### Items

1. Tiers by GPU memory, simulated on the AWS L40S by capping vLLM's share (`gpu_memory_utilization`) with every model of the path resident at once: 48 GB (baseline: qwen3.6-27b FP8), 32 GB, 24 GB, 16 GB, 8–12 GB.
2. Candidates (4-bit builds pinned by revision at implementation; licence checked from the model card): qwen3.6-27b 4-bit (AWQ / int4), qwen3.6-35B-A3B 4-bit (MoE), qwen3-14b 4-bit, qwen3-8b 4-bit. Product routing by the rule route (dev 145 / 150 against gemma 144 / 150, `eval/results/MVP3_T48_dev.json`), so gemma is not resident; bge-m3 and mxbai rerank resident on every tier.
3. Quality gate (no loss against the 48 GB baseline on the same code): dev 150, then only the dev survivors on the 206 sealed (PH-4, PH-7, PH-9); judged as decision 23. A tier keeps a candidate only when errors are 0 (or not above the baseline), no ABSTAIN-expected question is answered, and answered is within 2 points of the baseline.
4. Measured per candidate: peak GPU memory, single-question latency (one question at a time, k10, median and p95; target D1 15 s for the whole chain), throughput at 4 parallel questions, disk size.
5. Output: a table tier × candidate (quality, memory, latency) and the cheapest tier that passes item 3, for the cost slides.

### Out of scope

Buying hardware; CPU-only runs; models outside the Qwen / Gemma families already licensed for this project unless a tier has no passing candidate; changing retrieval or the claim check.

### Result

- 2026-11-03 code (claude_2, no GPU run yet):
  - Candidates pinned (Hugging Face API, apache-2.0, not gated): `Lorbus/Qwen3.6-27B-int4-AutoRound` c3aea2d (19.0 GB), `QuantTrio/Qwen3.6-35B-A3B-AWQ` 119886a (25.5 GB), `Qwen/Qwen3-14B-AWQ` 31c69ef (10.0 GB), `Qwen/Qwen3-8B-AWQ` 4da05a8 (6.1 GB); the baseline `qwen3.6-27b` FP8 runs on the same code at the 48 GB tier.
  - Product route: `DEXRAG_ROUTE=rule` in `mvp4.py`; gemma is skipped on the host (`SKIP_ID=1`). On dev the rule-route requests are byte-identical to the run12 gemma-route requests (136 / 136; the routes differ on one question, mvp3-203, and its top 10 is the same).
  - Tier cap: `llm1_host.py --tier T` sets vLLM's pool to T GB as GiB − 0.5 GiB (driver) − 9.0 GiB (live retrieval: 6.4 GiB resident + about 2.3 GiB peak, LLM-1 latency r2). On the L40S this gives 12 GB 1.7, 16 GB 5.4, 24 GB 12.9, 32 GB 20.3, 48 GB 34.9 GiB (capped at the device). A tier whose pool is smaller than the weights is skipped without loading. `gpu_hw1.sh` tries 12 → 48 per model and keeps the first that loads and finishes dev. `max_model_len` is 24576: the dev prompt maximum is 15,930 tokens, plus 2,000 output.
  - Expected from the arithmetic: nothing fits 12 or 16 GB while bge-m3 (fp32) and mxbai stay resident, because 8B AWQ needs 5.7 GiB and the 16 GB pool is 5.4 GiB. The 8–12 GB tier of item 1 is therefore tested as 12 GB only.
  - Latency (item 4): after dev, the first 20 requests one at a time (p50 / p95) and 4 at a time (questions per second), prefix cache emptied before each call. Retrieval time is not re-measured: the live T48 first stage plus rerank is p50 1.23 s / p95 1.76 s (LLM-1 latency r2); it is added to the LLM time for the D1 check.
  - Not done (spec item 2 needs only the rule route): the agreed fallback (rule route, then the answer LLM names the product, then clarify). On dev the rule route leaves 14 questions without a product, and those are the 14 clarify questions of every earlier run.
- 2026-11-04 dev run (AWS L40S, 2026-11-03 evening, two sessions: the instance was stopped by AWS at 22:00 and resumed with `RESUME=1`). Judged as decision 23: Codex gpt-6-luna, then Sonnet, then a third Sonnet on 23 count-changing disagreements (`eval/mvp4_judge/hw1/`, `eval/results/MVP4_dev_hw1_score.json`; 未經人工核對).

  | Candidate | Smallest tier that ran dev | Answered | Errors | LLM p50 / p95 (s, one at a time) | 4 at a time (q/s) | Weights (GB) | Item 3 gate |
  |---|---|---|---|---|---|---|---|
  | qwen3.6-27b FP8 (baseline) | 48 | 149 / 150 | 1 (mvp3-153 wrong_page) | 6.75 / 13.10 | 0.197 | 30.9 | baseline |
  | qwen3.6-27b int4 | 48 | 150 / 150 | 0 | 4.34 / 6.97 | 0.346 | 19.0 | pass |
  | qwen3.6-35B-A3B AWQ | 48 | 148 / 150 | 1 (mvp3-111 wrong_value) | 1.62 / 2.87 | 1.085 | 25.5 | pass |
  | qwen3-14b AWQ | 32 | 142 / 150 | 3 | 2.97 / 7.63 | 0.444 | 10.0 | fail (errors, answered −4.7 points) |
  | qwen3-8b AWQ | 24 | 127 / 150 | 14 | 2.24 / 5.53 | 0.584 | 6.1 | fail |

  - Cheapest tier that passes on dev: 48 GB. Both survivors failed to load at 32 GB, and 14b failed at 24 GB. 35B-A3B at 32 GB: weights alone exceed the pool. The others did load but vLLM had too little KV cache for `max_model_len` 24576 after weights and the resident retrieval models: 27b int4 needed 1.82 GiB and had 0.56; 14b needed 3.75 GiB and had 1.59 / 2.15. 12 and 16 GB: weights alone exceed the pool for every candidate, as expected.
  - Whole chain for D1 (15 s): retrieval p50 1.23 / p95 1.76 s plus the LLM time above. All five meet it at p95 one at a time (baseline 14.9 s, the closest).
  - Inputs differ from dev run12 but are the same for all five models: the host had no lookup rows (`index/lookup_v3.jsonl` and `corpus_v3/src` were not packed, so 7 dev questions lost their exact rows), and the host rerank order differs on 54 questions. This is why the baseline is 149 / 1 here and 150 / 0 in run12. Packing fixed in 4aaa941. The comparison between candidates is fair; the absolute numbers are not run12's.
  - Memory: `memory_gb.used` in each meta file is the whole device (vLLM pool + retrieval + about 1 GB for the NICE DCV agent on the host), not a per-candidate peak.
- 2026-11-04 sealed run (item 3, second part): PH-4 + PH-7 + PH-9, 206 questions in one pack (`/data/hw1-sealed/run1/`, outside git; claude_2 read counts and ids only).
  - Setup: fixed pack 4aaa941 (lookup rows present), rule route, 48 GB tier, `max_model_len` 32768, the baseline rerun in the same session.
  - Judging, decision 23: 166 replies reused earlier sealed verdicts by reply hash. Codex judged the other 267 (all correct); Sonnet judged them too (259 correct, 6 incomplete, 2 wrong_meaning). A third Sonnet judged both disagreements wrong_meaning.

  | Candidate | Answered | Errors | Item 3 gate |
  |---|---|---|---|
  | qwen3.6-27b FP8 (baseline) | 196 / 206 (95.1 %) | 1 (q6h4-030) | baseline |
  | qwen3.6-27b int4 | **199 / 206 (96.6 %)** | **0** | **pass** |
  | qwen3.6-35B-A3B AWQ | 191 / 206 (92.7 %) | 2 (q6h4-030, q7h5-039) | fail: errors above the baseline, answered −2.4 points |

  - HW-1 answer (item 5): **qwen3.6-27b int4 on a 48 GB card.** It passes dev and sealed with no loss against the FP8 baseline. It is also faster: LLM p50 4.3 s against 6.8 s. No candidate passes on 32 GB or below at `max_model_len` 24576 with bge-m3 and mxbai resident.
  - The baseline here is 196 / 206 against PH-11's 198 / 206. This run uses the rule route, not gemma, and GPU retrieval order differs between sessions (DEMO-1 Result).
  - Codex marked all 267 new replies correct, which is unusually lenient. The Sonnet cross-check and the third judge decided every count-changing case; no reply is still in dispute.
  - rag-reviewer `reviews/2026-11-04-HW1-dev.md`: 有條件通過. Third-judge rows lacked reasons: added. The one ruling that could flip the 35B gate (mvp3-102) was checked by claude_2: dev-com-en p46 says "The ALM-OUT turns ON", so correct stands. DEMO-1 item 5 failure recorded under DEMO-1.
  - 2026-11-04 DEMO rehearsal: the live demo server (bge-m3, mxbai and every chunk's colbert vectors on the GPU) holds 9.7 GiB and more at rerank, and the host's DCV agent about 1 GiB, so the 9.0 + 0.5 GiB allowance is short. With vLLM at the 48 tier the first live question hit CUDA OOM. The demo runs vLLM at the 40 tier (27.7 GiB pool; weights 16.7 GiB). For host sizing: one 48 GB card still holds 27b int4 plus live retrieval, with KV cache for about 5 full-length questions at once.
  - Open: a 32 GB retry with a shorter `max_model_len` or fp16 bge-m3, only if a 32 GB host matters. The sealed run is done (below).

## DEMO-1（11/9 主管展示：即時問答網頁）— live question → answer on the AWS GPU for the 2026-11-09 manager demo (spec 2026-11-03, written by claude_2 under decision 12; operator 2026-11-03: DEMO decisions in memory `demo-1109-plan` and 「你可以用gemini argon medium把下禮拜一DEMO的系統處理好嗎 先不綁死模型等全部測試完再加上去」; developer: Gemini 4 Argon medium through `agy`, chosen by the operator; reviewer: rag-reviewer)

### Items

1. One process on the GPU host (`demo/server.py`, stdlib HTTP server or the FastAPI already in `deploy/requirements-deploy.txt`) serves a single web page and `POST /ask`; the operator opens it on the laptop through the SSH tunnel. No login, no logs written to disk, no public URL.
2. Live answer path = the MVP-4 path of dev run12, unchanged: rule product route (`DEXRAG_ROUTE=rule` semantics), T48 live (BM25 + bge-m3 dense + m3-colbert, RRF top 50, mxbai-rr-large rerank, top 10), `mvp4.widen`, `mvp4.exact`, `mvp4.messages`, then the LLM, then `mvp4.answer` (claim check and render). Empty route → the clarify reply without an LLM call. No retrieval, prompt, check or render logic is copied or changed; the demo imports it.
3. Model not fixed: the LLM is any OpenAI-compatible endpoint (`vllm serve`), set by `DEMO_LLM_URL` and `DEMO_LLM_MODEL`; a start script `gpu_demo.sh <model name> [tier GB]` starts `vllm serve` from `llm1_host.MODELS` (repo, revision, engine flags, chat template kwargs, `llm1_host.tier_util` when a tier is given) and then the demo server. Request settings as `llm1_host.vllm_backend`: temperature 0, seed 0, JSON schema `mvp4.SCHEMA`, `max_tokens` 2000, thinking off.
4. Page: question box; the reply as rendered by `mvp4.answer`; under it the cited manual title and page per claim and, folded, each claim's quote; status (answer / clarify / abstain); ~~timings (retrieval, LLM, total)~~ (removed, operator 2026-11-04: 「客戶根本不在乎這次給答案幾秒」; still returned by `/ask`); a list of prepared questions to click (file `demo/questions.json`, filled later by claude_2). Traditional Chinese labels; English questions are answered in English as the path already does.
5. Parity check (`demo/parity.py`, runs on the host): the dev questions through the live path with a replay LLM that returns the stored `gpu_job/mvp4_out/<model>.jsonl` text for the same key. Reported: per question whether the live top-10 chunk ids equal the stored request's, and whether the reply equals `eval/results/MVP4_dev_run12_answers.jsonl`. Target ≥ 95 % identical chunk lists (colbert runs in fp16 live, fp32 stored); every difference listed by id.
6. Laptop smoke mode without a GPU: `--device cpu` and the replay LLM, so the page can be checked before the GPU session; chunk vectors computed once and cached under `index_mvp3/` (gitignored).

### Out of scope

Login, logging, feedback, tiers (Deploy-1); multi-turn; streaming; the slides; choosing the model (HW-1 decides; the demo takes a name); any change to `mvp4.py`, `retrieve.py`, `mvp4_prompts/`, `deploy/`.

### Result

- 2026-11-03 code: written by Gemini 4 Argon medium (`agy`, run by the operator in their terminal), from `demo/BRIEF.md`. claude_2 then fixed `gpu_demo.sh`: the default pool is now the 48 GB tier, and it adds `--generation-config vllm`, `--seed 0` and `--tokenizer-revision`. claude_2 filled `demo/questions.json` with 10 dev questions and wired item 5 into the end of `gpu_hw1.sh`. Laptop tests pass: `demo.test_demo` 5 passed, 1 skipped (the real-model test).
- The CPU parity (150/150) uses stored scores and is not item 5. Item 5 runs on the GPU in the HW-1 session.
- 2026-11-03 GPU session: item 5 did not run. `demo/parity.py` stopped with FileNotFoundError `corpus_v3/src/canopen-en.md` (the pack lacked `corpus_v3/src`; fixed in 4aaa941). It reruns in the next GPU session.
- 2026-11-04 GPU (fixed pack, `/data/hw1-sealed/run1/gpu_job/out/demo_parity.json`, ids and counts only): item 5 **not met**. Live top-10 chunk lists equal the stored run12 requests on 70 / 150 (46.7 %; routed 56 / 136). Replies with the replay LLM equal run12 on 139 / 150; status differs on 7 (mvp3-031, 043, 052, 073, 105, 128, 215).
  - Cause, measured: GPU retrieval is not stable across sessions even in the batch path. The HW-1 host batch requests differ from run12 on 54 / 136, and 37 of those are the same 10 chunks in another order. 49 of the 80 live differences are among those 54. A replayed reply changes when the order changes, because claims point at passage numbers.
  - So item 5's target (≥ 95 % identical ordered lists) measures run-to-run order noise, not a demo bug. The replay replies say nothing about live quality: live, the LLM reads the new passages.
  - `demo/parity.py` now also writes the live list and a same-set count for each differing question.
  - Before the demo, claude_2 replaces the prepared questions whose status changed (mvp3-215 is in `demo/questions.json`). On demo day, all 10 run live once before the managers arrive.
- 2026-11-04 operator decision (「留到 DEMO 結束」): the demo program and its data stay on the AWS host as a boot service until the demo is over, instead of being deleted after each session; `demo_purge.sh` deletes them afterwards. One-click scripts `demo_up.sh` / `demo_down.sh` / `demo_purge.sh`.
- rag-reviewer `reviews/2026-11-03-DEMO1.md`: 有條件通過. 🟡 questions.json missing from the pack: fixed. Item 6 CPU fallback: accepted by claude_2.
- 2026-11-04: the laptop test and README replay `gpu_job/mvp4_out_run12/` and `gpu_job/mvp4_requests_run12.jsonl` (the HW-1 run had replaced `gpu_job/mvp4_out`); `demo.test_demo` 5 passed, 1 skipped. rag-reviewer `reviews/2026-11-04-HW1-sealed-DEMO1.md`: 有條件通過.

## Lookup-2（參數／位址查表，corpus_v3）— the identifier-keyed tables of the 27 firmware manuals as one lookup table (spec 2026-11-03, written by claude_2 under decision 12; operator 「幫我把資料數據表格做好」; Lookup-1 stays on the old `index/` corpus and is not reused)

### Items

1. `lookup_v3.py --build` writes `index/lookup_v3.jsonl` deterministically from `corpus_v3/src`: one record per table row whose key cell holds a parameter number (`06-01`), a hex address (`1400h`, `0x1400`) or a code (`0x3`), plus one record per heading that names an identifier (`6040h - Controlword`) with its section text. A row with an empty first cell (merged key cell in the PDF) is filed under the key above and marked `cont`. Keys are normalized (`0x1400` → `1400h`; `03-01 ~ 03-04` expands). Each record carries doc, product, page, section, header and cells verbatim.
2. `lookup(question, records, products)` returns the records whose key the question names, only from the routed products when given. No LLM, no ranking.
3. Measured: self-check asserts; on dev + MVP-3 sealed (decision 24), every question naming an identifier: does lookup return a record on a gold evidence page; PDF spot check of a stratified sample (every `cont` row, sections, 2–4 rows per document) by Codex against page text and image.
4. `docs/lookup-v3.xlsx`: the same table for people.

### Out of scope

Feeding lookup records to the generator (needs a GPU run; decided after PH-4 scoring shows whether identifier questions fail); changing corpus text; Lookup-1.

### Result

- 2026-11-03 (first build, before review): 5,205 records; Codex PDF spot check 87 / 90 ok (`reviews/2026-11-03-Lookup2-pdfcheck*.jsonl`): 2 wrong keys were parser bugs, fixed (a `參考值` column read as a key column; identifiers inside cleaner notes became keys); 1 `wrong_page` (L01220, canopen-en 1603h on p67) was Codex's error, the page image shows the row on p67. Hex address ranges (`0408h ~ 040Bh`) expand (up to 64 values; a wider range keeps its two ends only).
- 2026-11-03 rag-reviewer `reviews/2026-11-03-Lookup2.md`: 不通過. Fixed: 🔴 rows whose key sits only in a later key column (`ID`, `EEP`, `RAM`) were dropped, now kept (+101 records); 🟡 English words of hex letters plus h (`each`) read as addresses, now an address needs a digit; 🟡 `0x03` now equals `0x3`; 🟡 section text is no longer cut at 1,500 characters (longest 8,722).
- After fixes: 5,306 records; PDF spot check of the 101 added rows (Codex, 34, up to 4 per document; `reviews/2026-11-03-Lookup2-pdfcheck2*.jsonl`): 34 / 34 ok.
- 2026-11-03 rag-reviewer second pass (appended to `reviews/2026-11-03-Lookup2.md`): 有條件通過; the 4 findings fixed; 🟡 the fix keyed 22 rows by parameters their description columns only mention (`條件 (參數 M1/M2)`, `CAN ID`). Fixed: a later key column counts only when its cell holds identifiers alone.
- Final: 5,284 records (canopen-en 1,519, canopen-zh 1,432, ev-um 307, dev-com-zh 301, dev-com-en 296, bvp-com-zh 274, bvp-com-en 267, lc1-com 199, ev-com-en 159, cia402 130, the rest ≤ 108; counts include the 52 section records; 12 `cont`). Dev + MVP-3 sealed: 35 questions name an identifier; lookup returns a record on a gold page for 26. The other 9: 8 ask how a parameter is used elsewhere (Multi-drive setup; an LC1 status row whose condition mentions 01-10), so lookup returns the parameter's own row; 1 (6040h) gets the object's own section on p8 while gold is the overview list on p7. claude_2 ACCEPTED（待最終驗收）.

## Reason-1（推論題：規格表＋工程案例＋計算，每句有來源）— answer application, troubleshooting, selection and sizing questions without inventing facts (spec 2026-11-04, written by claude_2 under decision 12; operator 2026-11-04: 「目前demo 基本查詢數據完成了 接下來要可以根據問題或是情境推論給出正確的答案且不幻覺」, after sharing the colleagues' chat-bot test sheet `Chatbot Testing Record.xlsx` and asking 「這些需要去思考的是不是需要新增graphrag等技術」)

Basis:
- **The sheet.** 24 questions. 13 are troubleshooting or tuning, 2 need manual values plus reasoning, 4 are selection, 3 have no data, 1 is sizing and 1 is price. The colleagues' critique repeats two points: 「回答過多」 and 「沒有就說沒有，轉真人」. Four rows have no Human Response, and two say the engineer cannot confirm. About 18 rows hold an engineer answer. claude_2 has read every row, so the sheet is dev only.
- **No hallucination means every sentence has a source.** A reasoning sentence is kept only if it rests on one of three sources: a manual quote, an engineer case quote, or a calculator result. The claim check covers all three. No reply section bypasses it. A label such as 「推論，請工程師確認」 does not replace a source.
- **GraphRAG is not needed for this sheet.** The missing knowledge is not in the manuals, so graph links over the manuals cannot supply it. Selection needs a spec table, and troubleshooting needs engineer cases.
- **DEMO-1 is untouched.** Its page, pack and host stay as they are. New behaviour sits behind `DEXRAG_REASON` (default off) until the operator accepts this stage.

### Items

Revised 2026-11-04 after the Codex design review `reviews/2026-11-04-Reason1-codexA.md` (PASS WITH EDITS). All six findings were applied.

1. **Spec table** `index/spec_v3.jsonl`.
   - **Records:** one per (model, field).
   - **Candidate universe:** a listed set of models, with their variants, from the 27 corpus_v3 manuals. It is stored in the same file as `universe` records.
   - **Typed fields, with units:**
     - supply voltage (min/max V)
     - rated current and peak current (A, with the peak duration where stated)
     - rated power (W)
     - **operating** temperature (min/max °C)
     - **storage** temperature (min/max °C)
     - IP rating
     - feedback type
     - communication interfaces
   - **Operating vs storage temperature:** these are separate fields. One never stands in for the other.
   - **Record content:** each record holds the value, its conditions, `doc_id`, page and a verbatim quote. The quote must pass `mvp4.has()` against that page's text, or the record is dropped.
   - **Revisions:** where revisions differ, the newer one wins (decision 25).
   - **Missing fields:** a field the manual does not state has no record. Nothing is estimated.
   - **Selection answers:** a selection question is answered by filtering this table.
   - **"None meets it":** this reply is given only when every model in the universe has a record for the asked field. Otherwise the reply names the qualifying models and says the comparison is incomplete, naming the models that lack the field.
   - **Copy for people:** `docs/spec-v3.xlsx`.
2. **Case library** `index/cases.jsonl`.
   - **Fields:** product, revision (optional), symptom, conditions, the engineer's text verbatim, author role, date, approval status, visibility, and source (`sheet-2026-11-04` for the first batch). Only `approved` cases are used.
   - **Filtering:** cases are filtered by the question's routed product before retrieval.
   - **Unmatched conditions:** a case whose product or conditions cannot be matched is cited only as a possibility, with a handoff to engineering. It never becomes a direct instruction.
   - **Citation:** a claim citing a case is checked by the same quote rule. The reply cites it as 「工程案例 #id」.
   - **Leakage guard:**
     - The dev sheet is split by scenario family, not by row. Families: joint impact and overload; terrain and tuning; startup and wiring; AGV motion; power and voltage; environment ratings.
     - Near-duplicate symptoms across the seed half and the test half are checked and reported.
     - A test question's own engineer answer is never in the library.
3. **Calculator.**
   - **Scope:** one labeled calculation, static load torque m·g·L. The reply shows units and assumptions, for example "static, ignores acceleration, gearing and duty cycle".
   - **Model output:** the model outputs `{fn, inputs}`, and code computes the result.
   - **Number rule:** a number in a claim must equal a calculator output or appear in a quote.
   - **Suitability:** a verdict such as "OMS2 is enough" is not given. The reply compares the computed torque with the manual's rated and peak torque, then hands off.
   - **New functions:** added only after an engineer-checked case needs them.
4. **Question type and reply shape.**
   - **Types:**
     - fact: the current path, unchanged
     - selection
     - reasoning
     - no-data
     - business: price, lead time, warranty
   - **Uncertain or mixed routing:** an uncertain route goes to the fact path. A mixed fact-plus-business question answers the fact part and adds the routing line.
   - **Trace:** the route is recorded per question.
   - **Business replies:** a routing reply, with no LLM answer.
   - **Reply shape:** reasoning and selection replies have two parts, 「手冊依據」 and 「工程建議」.
   - **Reasoning claims:** each one names its premises (the cited fact claims), the product and the conditions. A second pass by the local model checks that the conclusion follows from the premises and applies to the asked product and conditions.
   - **Failed conclusions:** a conclusion that does not follow is rewritten as a check item (「可檢查：…」) or dropped. Diagnoses are worded as possible causes or check items, never as certain causes.
   - **Nothing survives:** if no answering claim survives, the reply says there is no data and offers a handoff.
   - **Length:** replies stay short. No promotion, and no spec dump the question did not ask for.
4b. **Question sets** (operator 2026-11-04: 「目前題庫我覺得一樣可以項之前先用ai模擬出題 最後再用sheet的做最終測試」).
   - **AI dev set:** `eval/reason1/ai_dev.jsonl`, written by Codex from the manuals. It holds scenario questions in customer wording. Each question carries gold evidence (doc, page, verbatim quote) and an expected outcome: answer, selection or no_data. All development and tuning use this set.
   - **Final test:** the sheet's test families: r1-005–010, 012, 014, 017, 022, and the routing rows r1-001–004, 018, 019. The sheet runs once at the end. claude_2 has read the sheet, so no change is tuned on its results.

5. **Measured, on dev.** Dev results are for debugging and are not an accuracy estimate.
   - **Test half of the sheet:**
     - Judges: Codex, plus Sonnet against the engineer answer, plus a third judge on disagreements.
     - Labels: correct, partial, wrong, over-long.
     - Factual errors are counted. Results are reported per question type.
   - **Selection and no-data rows:** check the "none / no data / incomplete" replies.
   - **Non-regression:** run the 150 dev questions with `DEXRAG_REASON=1`, paired per question against the HW-1 int4 run. Compare status, claims and citations. Every changed question is listed and judged.
   - **Mixed-intent checks:** a few hand-written fact-plus-business questions.
   - **Hardware:** the dev runs go on the GPU host. Spec-table and case work needs no GPU.
6. **Holdout before PASSED.**
   - **Questions:** colleagues write at least 30 new reasoning, selection or troubleshooting questions with engineer answers. They are sealed like PH-9, and claude_2 sees counts and ids only.
   - **Role of the holdout:** it is a safety screen. Zero errors in 30 questions cannot prove ≤0.5 %. The operator's two criteria are confirmed on the larger, human-checked release evaluation that Deploy-1's real questions provide.
   - **Engineer grading:** an engineer grades the troubleshooting answers. LLM judges alone are not accepted for troubleshooting correctness.

### Out of scope

GraphRAG; multi-turn; changing retrieval, rerank or the fact path; editing `llm1.CODE` files; the DEMO-1 page and pack; a case-entry UI (Deploy-1 tickets feed the library later).

### Operator items (raised together when blocked)

- Who in engineering writes cases, and how many per week.
- The fresh sealed set of at least 30 questions.
- An engineer to grade troubleshooting answers.
- Routing contacts for business questions.

### Result

(not started)

## Graph-1（故障知識圖：警報／參數／I/O／保護／協定 → 原因 → 檢查，每條邊有來源）— entity-keyed retrieval for reasoning questions (spec 2026-11-04, written by claude_2; operator 2026-11-04: 「我們先規劃graphrag好了」, chose 故障診斷為主「慢慢補齊」, 寫成 Graph-1 階段, and 「先努力趕趕看能不能在demo前處理完測試並整合」; operator approved 2026-11-04: acceptance on ai_dev plus a new agy set, gold page hit ≥ 22 / 26, DEMO cut-off 11/8; extraction model left to claude_2 「我不確定用哪個AI手冊抽關係比較好」)

Why: Reason-1 round 5b, ai_dev think off. Gold page hit on reasoning questions is 23–24 / 26 when gold passages are given (GOLD=1) and 14 / 26 with live retrieval (`gpu_job/reason1_out/r5b/`). All 12 misses name an entity the manuals index in a table: alarm code or LED blink count (5), parameter or I/O signal or stop mode (4), protocol behaviour (3). Vector + BM25 retrieval does not follow 「閃 5 下」 to the alarm table page.

### Items

1. G0 coverage audit (go / no-go): count, per corpus_v3 document, the alarm, parameter, I/O, protection and protocol-behaviour tables, and estimate how many of the 12 misses an entity lookup would reach. Go only if at least 8 of 12 would reach a gold page.
2. Graph build: `graph1.py --build` writes `index/graph1.jsonl`. Nodes: product/model, alarm (code, LED pattern), cause, check item, parameter, I/O signal, protection condition, protocol behaviour. Edges: has_alarm, indicated_by, caused_by, check, related_param, triggers. Every edge carries doc_id, page and a verbatim quote that is on that page (the `spec_v3.why_bad` / `mvp4.has` check); an edge that fails is dropped and counted. Parameter and address nodes reuse `index/lookup_v3.jsonl` (Lookup-2), not a new parse. Edges are drafted by Codex from the cleaned text (tables are text in corpus_v3) and kept only after the code check; agy checks a stratified sample against the PDF page images (a different model family from the drafter). Local-model extraction is not used (needs the GPU and is too slow for 11/8).
3. Query: entity linking from the question (model code, alarm code, blink count, parameter number, signal name, protocol term; rules first, no LLM) → 1–2 hops in routed products only → the edge pages are added to Reason-1 evidence before the reasoning step. Fact route unchanged unless measured.
4. Storage: JSONL loaded in memory. No graph database, no community summaries.
5. Measured on ai_dev (think off, used for tuning): reasoning gold page hit with live retrieval ≥ 22 / 26; on a new agy-written set of about 30 troubleshooting questions (alarm, parameter, I/O, protection, protocol; claude_2 never reads the question or reply text, counts and ids only) the same rate (≥ 85 %), as the acceptance number; factual errors not above Reason-1's; dev150 no regressions against the Reason-1 baseline; then the Reason-1 sheet families once.
   - Amended 2026-11-05, operator: 「要跟gold 標準答案一模一樣也太難 有引用跟差不多不要亂講就好」, 「再出新封存題驗收」, no-model questions 「證據指向一個就直接答」. A question passes when (a) the answer has at least one citation whose quote is on the cited page (the existing claim check), (b) both judges (Codex and agy) mark it correct or partial, and (c) no confirmed factual error — a factual error counts only when two judgements agree; a reply whose text is identical to an already-judged reply keeps that verdict (amended 2026-11-06, operator 「照 11/6」: aligns this rule with the Eval-2 judge method the operator approved 2026-11-06; one judge's flip no longer fails a question). Gold page citation is no longer required (still reported). Acceptance number: pass rate ≥ 85 % on a NEW sealed agy set of 30 (`/data/graph4-sealed`, used once); /data/graph1-sealed and /data/graph2-sealed become development measures (counts and ids only). ai_dev reasoning: same rule, ≥ 22 / 26. When the question names no product and the evidence points to one product, the answer states that product and answers; several products → per product; ask back only when the answers conflict.
   - Amended 2026-11-05 (later), operator role decision (/grill-me): judges in (b) and (c) change. Sealed sets: (b) is judged by the `sealed-judge` agent (Claude Opus 5.5 high, the only acceptance judge, reports counts and ids only); (c) fails if either `sealed-judge` or agy (Gemini, factual errors only) flags a factual error. Development sets are judged by the Claude PM. Pass threshold and the pass rule are unchanged and remain operator-only.
6. DEMO: integrated only if items 5 pass before 2026-11-08 and the DEMO parity check passes; otherwise DEMO ships without the graph (DEXRAG_REASON / graph off by default).

### Out of scope

Specs and selection (spec_v3 covers them); new corpus text; a graph database; Microsoft GraphRAG community summaries; multi-turn.

### Result

- 2026-11-04 G0 (agy, `eval/graph1/g0_audit.json`): 12 / 12 misses reachable by an entity (alarm edge 5, I/O edge 3, protocol edge 3, Lookup-2 already 1). Corpus tables found: alarm 32, I/O 62, protection 60, protocol 198, parameter 468 pages-or-sections across 27 documents. Go. Optimistic: agy judged reachability, not a retrieval run.
- 2026-11-05 build (Codex extraction, gap fill, audit of 615 flagged edges, then full verification of every edge): 2,421 edges, 0 invalid. agy page-image samples of 100: 91 (first build), 96 (after flagged-edge audit), 100 (after full verification; `eval/graph1/a4c_agy.jsonl`).
- 2026-11-05 GPU (ai_dev think off, `gpu_job/reason1_out/night_2026-11-05/`): reasoning gold page cited g1a 15 / 26 (1,840 edges), g1b 15 / 26 (2,593), g1c 16 / 26 (audited 2,393 + graph page ranking); evidence union hit 19 / 19 on reasoning-routed rows (g1b 16 / 19). Sealed /data/graph1-sealed (30, counts only): 16 / 30 gold page cited (53 %); 24 / 30 routed to fact. **Item 5 not met** (≥ 22 / 26 and ≥ 85 %). Strict scoring counts only the gold page: both judges marked 5–6 of the ai_dev misses as citing an equivalent page (same table in the other-language manual or the spec sheet); whether equivalents count is an operator decision, gold not changed.

- 2026-11-06 GPU g2i (HEAD c4ee2ec, `gpu_job/reason1_out/night_2026-11-06c/`): dev150 regressions vs MVP4 baseline 6 → 1 (mvp3-031 changed from a wrong answer "6098h = 11" to abstain); load-torque line from zero inputs gone. sealed-judge: ai_dev reasoning 25 / 26, dev_g3 28 / 30, dev_g4 28 / 30. Run g2g (2026-11-05): sealed g1 26 / 30, g2 27 / 30, g4 27 / 30 (g2e).
- 2026-11-06 Fable (reviews/2026-11-06-fable-next-steps.md): rd-018 and g3d-003 factual errors are judge flips (reply text identical in g2g and g2i); c4ee2ec turned ai_dev sizing rd-035 / rd-036 from correct to abstain (arm keyword after the length) — known regression, fixed after the DEMO (Guard-1).
- 2026-11-06 operator: Graph-1 item 5 **PASSED** (answer 「通過」 to "Graph-1 第 5 項要標 PASSED 嗎"). DEMO frozen at c4ee2ec; no answer-path change before 11/9.
- 2026-11-06 operator 「核准」: Guard-1 pass bar (from reviews/2026-11-06-fable-next-steps.md) — ai_dev reasoning ≥ 25 / 26, sizing rd-035 / rd-036 2 / 2, confirmed factual errors 0 (two judgements). The proposal's other items (dev_g3 / dev_g4 not below g2i − 1, dev150 regressions 0, sealed g1 unanswered ≤ 3 and factual errors ≤ 1) were not shown to the operator and stay proposals.

## Graph-2（診斷鏈當前提、同事實合併）— spec 2026-11-05, written by claude_2; operator approved 2026-11-05 「核准提前」 (Graph-2 item 1 and node merge pulled forward before the DEMO; DEMO default unchanged)

Why: Graph-1 run g1a (ai_dev think off, DEXRAG_GRAPH=1, 1,840 edges): reasoning gold page cited 15 / 26. In 5 of the 11 misses the gold page was already in the evidence (retrieval or graph) but the answer did not cite it; the fact path dropped claims whose quote did not match the passage. Graph edges already carry a quote checked on its page, so they can be premises without a second LLM extraction.

### Items

1. Node merge (GRAPH_ROADMAP A3): one fact = (product, src.key, rel, dst.key); edges from several documents or languages become one fact with a source list. dst.kind limited to the Graph-1 set; malformed kinds (`cause:xxx`) normalized at build. Offline graph-only numbers must not drop.
2. Diagnostic chain as premises (flag `DEXRAG_GRAPH2=1`, default off): for reasoning questions, linked graph facts are ordered as a chain (alarm/blink/signal → meaning/cause → check → reset; protection → condition; protocol → behaviour), one source per fact in the question's language when available, capped, and given to Reason-1 as verified premises [n] with doc_id, page and quote, alongside the fact-path claims. The premise check and risk gate are unchanged.
3. Measured on ai_dev think off against Graph-1 (same graph): reasoning gold page cited higher, factual errors (both judges) not higher, advice kept not lower; then the sealed /data/graph1-sealed set (counts and ids only). DEMO only if better than Graph-1 by 11/8 and parity passes.

### Out of scope

Symptom nodes, model hierarchy, rerank integration, fact-route use (Graph-2 later items, docs/GRAPH_ROADMAP.md stage B); multi-turn.

### Result

- 2026-11-05 implemented behind `DEXRAG_GRAPH2=1` (items 1–2), plus graph page ranking and fact-route graph use behind the same flag (not in the items above; operator approval for the spec wording pending). ai_dev think off: reasoning gold page cited g2a 19 / 26 (unaudited graph), g2b 20 / 26 (audited graph) vs Graph-1 g1c 16 / 26. Judges on g2b (Codex / agy): correct 24 / 32, factual errors 1 / 0, none flagged by both. Sealed g1 (30): 16 / 30 cited, same as Graph-1; factual error flagged by both judges 1 (g1h-019, model mapping) of 22 answered; 8 / 30 should-have-answered (both judges). New sealed /data/graph2-sealed (30, agy-written): 21 / 30 cited (Graph-1 21 / 30), factual errors by both judges 0, should-have-answered 3.
- 2026-11-05 g2c (after the clarify fix, commit 4019172): ai_dev outcome ok 39 → 44 / 48 (rd-032/033/037/045/046 fixed), reasoning cited 19 / 26 (rd-002 cited dev-um-zh p4 instead of p26-27, generation variance); sealed g1 16 / 30 and g2 21 / 30 unchanged.
- 2026-11-05 rag-reviewer: not passed (🔴 fact/selection graph use out of scope; 3 🟡), fixed in 4099d84 (fact/selection graph use moved to `DEXRAG_GRAPH2_FACT`, default off and unset in all scripts), re-check conditional pass (`reviews/2026-11-05-Graph1-Graph2*.md`). Linking for customer wording (link3/link3b, 69258ee). g2d (DEXRAG_GRAPH2=1 only): ai_dev reasoning cited 20 / 26, outcome ok 44 / 48; new visible dev set `eval/graph1/dev_g3.jsonl` (30, agy) 24 / 30 cited (80 %); sealed g1 16 / 30, g2 21 / 30, unchanged for the fourth time: 24 / 30 sealed questions route to fact, where the graph is not used under the approved scope; sealed g1 has 5 clarify and 2 abstain. dev_g3 misses: 2 clarify when no product is named, 2 cite the other-language twin page, 2 other.

- 2026-11-05 operator (no-product answers): a guessed family labelled 「以下依 X 系列手冊；若您使用其他型號請告知」 is acceptable when the customer can then name the product and get the right answer (「客人回答是使用DEV後能正確回答就行 所以才需要做類似聊天框的感覺」); ≥ 4 families → clarify listing the families. Fable's stricter top-10 rule (reviews/2026-11-05-fable-noproduct.md) not adopted; the follow-up correction turn is added instead.

## Graph-R（關係擴充：參數、訊號、症狀、型號、跨手冊）— spec 2026-11-05, written by claude_2; operator 2026-11-05: 「反正也是閒著你把graphrag的圖 關係抽取用的更完善一點 對於未來的數據中台也有幫助」. Challenged by Fable 2026-11-05 (reviews/2026-11-05-fable-GraphR.md, 11 wording changes applied below); pass criteria approved by the operator 2026-11-05.

Purpose: completeness and reuse of the knowledge graph (future data platform), not a score fix. Measured failures (ai_dev g2e rd-012, dev_g3 g2e misses) are generation, ranking or Graph-1 scope; none is caused by a missing parameter, signal, symptom, model or cross-manual relation (Fable 2026-11-05, corrected the earlier attribution of rd-012).

Items:
0. Dev set first: agy text writes eval/graph1/dev_g4.jsonl (~30 visible questions, ~6 per new relation class) before extraction; baseline measured graph-only offline (offline_check) on the current graph.
1. Program-derived edges (no LLM): from index/lookup_v3.jsonl rows → param mentions / depends_on param, protocol object maps_to param, signal assigned_by param; from spec_v3 → family has_model model. Node ids reuse lookup_v3 `id` / spec_v3 model; range / default / unit stay in lookup_v3 (linked by id, not copied).
2. LLM extraction, two types only: symptom → possible alarm / state / check (troubleshooting chapters, worded as possibilities); parameter interplay semantics (bit fields, "only when X > 0"). applies_to models only when the quote names them.
3. Merges never cross product families (family-wide manuals excepted); test required.
4. docs/GRAPH_SCHEMA.md (node kinds, relation types, required fields, id rules; written by claude_2) and a build report per manual; version = git hash + date; jsonl + CSV export (no threshold).

Rules: every edge keeps doc_id, page and a quote checked on that page by program; no edges from general knowledge; no hard-coded dev or sealed question words; extraction by Codex / agy (services that do not train on company data); sample audit against PDF page images by agy image. Until the DEMO (11/9) Codex writes only new files (graph_r.py, new parts directory); graph1.py / reason.py untouched; the DEMO does not include Graph-R. Reasoning-route use behind a new flag; fact-route use stays off; DEMO default unchanged.

Pass (operator 2026-11-05):
a. Coverage: reported only, separately for program-derived and LLM-extracted edges (no threshold).
b. Quality: quote-on-page check 100 %; stratified audit (~100 edges of new relation types) error rate ≤ 2 %.
c. No regression offline: graph-only gold-page hit on ai_dev reasoning and dev_g3, both hit@all and hit@4, not lower than the graph used in run g2f.
d. Online, folded into the next GPU run (no separate boot; sealed sets not run): ai_dev reasoning not lower than g2f (each drop explained per question); factual errors not higher than g2f; dev_g3 not lower; dev150 no regression. dev_g4: numbers reported only.

Change course (Fable): after item 1, dev_g4 offline < ~15/30 → fix linking before more extraction; hit@4 drops → per-kind page quotas, do not cut edges; audit errors > 2 % of the "invented relation" kind → re-extract that type.
Audit procedure (Fable 2026-11-05, reviews/2026-11-05-fable-GraphR-audit.md; thresholds unchanged): before any sample, a program checks invariants over all edges (no self-reference, no assignment outside the assigning clause, no hex taken from editorial notes). The final audit draws 100 fresh edges (fixed seed, edges from earlier audit rounds excluded; quotas maps_to 25, depends_on 25, assigned_by 15, mentions 10, has_model 5, item-2 types 20). Criterion b is counted over those 100 (≤ 2 wrong); per-type counts are reported, not gated. A type with ≥ 2 wrong is redone alone (rule fix + 20 fresh edges of that type); if it fails again, it is fixed again and re-audited (operator 2026-11-05 「不接受，繼續修」 replaced Fable's "drop the type"; no round limit for a failing type). Final audit with 3 wrong of one rule-fixable type counts as "redo that type", not a failed stage (operator 2026-11-05 「只重做那一類」). Reason: the errors were systematic rule classes, which a program finds over the whole population more cheaply than random samples; excluding audited edges avoids fitting the visible sample; the loop needs a limit.

Out of scope: graph database, community summaries, agentic graph walk, fact-route graph use, local-model extraction, multi-turn.

### Result

2026-11-05 (claude_2). Commits 78499d6, 88d0aa4, 6981fb9, a465ffa, 6401f42, d8540c1. Schema in docs/GRAPH_SCHEMA.md.

a. Coverage (reported only):
- Program-derived (Graph-R): 2,389 edges.
  - maps_to 2,057, depends_on 167, assigned_by 89, mentions 48, has_model 28.
- Manual-table extraction (Graph-R2): 817 edges.
  - bit_meaning 479, may_indicate 184, effective_when 129, combined_with 15, check 10.
  - 19 manuals have edges; 8 have none.

b. Met.
- Quote-on-page is 100 % for all 3,206 edges.
- Audits by agy (image model against PDF pages):
  - Round 1: 100 edges, 9 wrong, all Graph-R maps_to and assigned_by. Fixed in a465ffa.
  - Round 2: 45 edges, 4 wrong. Fable decided a full-population invariant check plus a fresh final audit (reviews/2026-11-05-fable-GraphR-audit.md). Fixed in 6401f42.
  - Final audit: 100 fresh edges, earlier audit edges excluded. 100 ok, 0 wrong (eval/graph1/r_audit3_agy.jsonl).

c. Met. Graph-only offline, hit@all / hit@4.

| Set | Graph-1 alone (g2f graph) | With Graph-R + Graph-R2 |
|---|---|---|
| ai_dev reasoning | 17/15 | 19/18 |
| dev_g3 | 19/18 | 20/19 |
| dev_g4 | 9/8 | 16/13 |

No question was lost in either metric.

d. Not measurable yet. Graph-R is not connected to the answer path: only new files before the DEMO, reasoning-route use behind a new flag after it. The g2g GPU run (2026-11-05) measures the current code without Graph-R. d runs at the first GPU run after the flag is added.

dev_g4 (numbers only): offline 16/30 hit@all, 13/30 hit@4.

Reviews:
- reviews/2026-11-05-GraphR-item2.md
- reviews/2026-11-05-GraphR-audit-fix.md
- reviews/2026-11-05-GraphR-audit-fix3.md
- reviews/2026-11-05-fable-GraphR.md
- reviews/2026-11-05-fable-GraphR-audit.md

Status: a, b, c done; d pending. Not marked PASSED; that needs the operator.

## Fact-2（一般模式查資料：新盲測＋固定沒答的題＋檢索順序穩定）— spec 2026-11-06, written by claude_2 under decision 12; operator 2026-11-06: 「幫我把一般查數據的能力做好」. Work on branch post-demo (`/data/Dexmart/rag-post`); the DEMO pack c4ee2ec stays frozen until 11/9.

Starting point (measured, not assumed):
- 一般 mode = the fact path (`demo/server.py` `_ask_fact`, `mvp4.answer`), qwen3.6-27b int4, rule route. Its code (`mvp4.py`, `retrieve.py`, `mvp4_prompts/`) has not changed since PH-11 / HW-1 (diff 43d7865..post-demo HEAD: only the HW-1 model list and the rule-route switch).
- HW-1 2026-11-04: dev 150 / 150, 0 errors; sealed PH-4 + PH-7 + PH-9 199 / 206 (96.6 %), 0 errors. Both numbers meet decision 23.7 (≥ 95 % answered, ≤ 0.5 % errors).
- Gaps: (a) the 206 sealed questions have been run 4–7 times and dev150 is tuned on, so no blind number exists for 一般 mode now; (b) 7 of the 206 are not answered, 3 of them (PH-7) in every run since PH-8; the 3 claim-check drops have the gold page at ranks 1–3, so these are check-layer, not retrieval, failures; (c) GPU retrieval order differs between sessions (DEMO-1 Result: 54 / 136 lists differ), so one run can move answers; (d) decision 23.7 needs real customer questions for go-live, which only the operator can supply.

Changes 2026-11-06 by Fable (`reviews/2026-11-06-fable-Fact2.md`, 11 wording changes applied; thresholds and the pass numbers not changed).

Items:
1. New sealed fact set F2 (set name `mvp8`, `/data/mvp8-sealed/`, mode 700, never in git; brief `eval/mvp8_QBRIEF.md` on top of `eval/mvp7_QBRIEF.md`): 300 written by Codex in three batches of 100 (h7 zh, h8 en, h9 zh/en high-risk), so that at least 200 remain after `eval/mvp5_overlap.py mvp8`; sealed only when ≥ 200 remain. Customer wording. Spread by product family: every product_id in `docs.json` (canopen and cia402 count as products) has at least 8 answerable questions and no product more than 30; both language twins of a product used; the category mix of the 206 (value ≈ 48 %, setup ≈ 20 %, meaning ≈ 17 %, abstain ≈ 12 %, clarify ≈ 3 %); at least 60 high-risk questions (wiring, voltage, current, protection settings). `eval/check_mvp_questions.py` PASS; every quote checked on its page before sealing; claude_2 does not read question text. The Codex instance that writes the questions receives only the brief chain and the corpus; it never sees the item 2 diagnosis, fixes or any run output.
2. Layer trace of the 7 unanswered of the HW-1 int4 sealed run is done offline 2026-11-06 (Fable review: claim check 3, LLM decline 2, route 1, retrieval 1). Two general claim-check rules follow (decision 23.6): (a) hex numbers compare without leading zeros (`0080h` = `080h`; whole-token match kept); (b) a table-cell quote matches when every cell appears in order on one line of its passage (PH-8 item 1 extended to `|`). A reply changes only by gaining claims. Measured offline with `mvp4.py recheck` on dev run12, HW-1 int4 dev and the 206; changed replies judged under Eval-2. The heading drop (q3h1-017, PH-11 item 2), the 2 LLM declines, the route miss and the retrieval miss are recorded, not fixed (single cases).
2c. Neighbouring-line count (no fix; rag-reviewer note 2026-11-06): how many kept claims in dev150 (run12, HW-1 int4) and the 206 pass only through the PH-6 neighbouring-line rule, and of those how many take a number from a different table row than the quoted one; counts and ids only. Any wrong-row case → a Fact-3 item.
2b. Error-class count (no fix): replies in dev150 (run12, HW-1) and the 206 whose claims cite both language twins of one product, and how many of those disagree on a number; counts and ids only. ≥ 5 % of replies → a Fact-3 spec for a general twin-manual consistency rule; otherwise recorded.
3. Retrieval order, measured only: report (i) same top-10 set and same order between the C1 batch and the HW-1 batch on the 136 routed dev questions, (ii) the same two rates live vs batch from `demo/parity.py`. No code change in this stage: sorting is already deterministic (`retrieve.py` ties by chunk_id / base rank); the differences come from fp16 colbert and cross-encoder batch effects, whose fix costs latency and whose effect on answers is unmeasured. A precision / batch experiment opens only if the same-set rate is < 85 % and the item 2b / C1 flips concentrate on different-set questions.
4. GPU (joins C1, 11/10–11/11, no extra boot): F2 once (first score kept for good, decision 23.6), dev150 and the 206 on the fact path only (no `DEXRAG_REASON`, no `mode=think`), the same int4 model and 40 GB tier as the DEMO. The F2 questions also run once through the live fact path (`demo/server.py` general mode, real LLM, same session, ≈ 15 min); live answered / errors and the live-vs-batch same-set rate are reported, not judged for pass. F2 is scored on whatever rag-post HEAD passed rag-reviewer by C1; if item 2 is not merged by then, F2 still runs (first score kept) and item 2 is measured on dev150 and the 206 only, with a later blind set.

Pass (decision 23.7 numbers, approved by the operator): F2 answered ≥ 95 %, errors ≤ 0.5 %, high-risk errors 0, on n ≥ 200 after the overlap drop. Judged by two independent `sealed-judge` instances (Opus high) with the decision-23 fact rubric written into the call brief (answered includes a correct abstain / clarify; incomplete is not an error; wrong_value / wrong_meaning / wrong_page are errors; high-risk by the `risk:` note); a factual error counts when both agree; the second instance does not see the first's verdicts; identical reply text keeps its verdict (Eval-2). The agent file's Graph-1 pass rule does not apply to fact sets. This is the internal proxy; go-live still needs decision 23.7's two-week shadow on real customer questions.

Regression rule (claude_2 under operator 2026-11-06 「你幫我把查資料做到最好 你是PM你自己最清楚什麼品質是好的」, which hands the Fact-2 quality bar to claude_2): part of the pass — dev150 and the 206 have no new confirmed factual error against HW-1 int4; answered may move within the ±2 session noise, a larger drop is traced before the pass. High-risk errors 0 on F2 confirmed as part of the pass. Stretch goal reported, not required: F2 0 errors and ≥ 97 % answered. Per-question report: dev150 and the 206 compared per question with HW-1 int4; every question that flips answered → not answered or gains an error is listed with its layer label; a flip counts as a regression only when its top-10 set is unchanged and the change is explained by item 2. Aggregate counts are reported; the ±2 session noise on 206 (PH-11 198 vs HW-1 196, same code) is stated.

Out of scope: think mode, Graph, Case data; the manual conflicts (operator task 手冊矛盾); real customer questions (operator supplies; when they arrive they become the go-live measure); any per-question or per-topic rule (decision 23.6); model change; a twin-manual fix (Fact-3 if item 2b says so).

### Result

- 2026-11-06 item 1 (Codex gpt-6-luna max, `eval/mvp6_qjob.sh h7|h8|h9 mvp8`, brief `eval/mvp8_QBRIEF.md`): 300 written, `eval/check_mvp_questions.py` PASS per batch (0 problems; includes quote-on-page), `eval/mvp5_overlap.py mvp8` kept 211 / dropped 89 → sealed `/data/mvp8-sealed/mvp8_holdout.jsonl` (mode 700). Counts only: PASS 172, ABSTAIN 36, CLARIFY 3; value 91, setup 41, meaning 40; en 122, zh 89; high-risk (`risk:`) 78; every product 12–24 questions. claude_2 did not read question text. n = 211 ≥ 200, so the pass resolution (1 error = 0.47 %) holds.
- 2026-11-06 item 2 (Codex gpt-6.1-sol high, post-demo 1a7cb56): rules (a) and (b) in `mvp4.py`; (a) also treats `0x80` and `80h` as the same value (claude_2 accepts: same hex number, whole-token match kept). Offline recheck: dev run12 0 / 150 and HW-1 int4 dev 0 / 150 replies change; HW-1 int4 sealed 3 / 206 gain one claim each (q3h2-013, q3h2-024, q7h5-032), 0 claims lost (159 / 157 / 238 claims compared with the HEAD check). Two independent sealed-judge instances (`/data/hw1-sealed/run1/fact2_recheck/judge_A.jsonl`, `judge_B.jsonl`): all 3 correct, gained claims correct, factual errors 0; before, q3h2-013 and q7h5-032 were incomplete and q3h2-024 unanswered. Offline estimate for the 206: 200 / 206 answered (97.1 %), 0 errors; the GPU run in C1 decides. q3h1-011 gains nothing (the two cells are on different passage lines, not a table row): recorded, not fixed. rag-reviewer `rag-post/reviews/2026-11-06-Fact2-item2.md`: 有條件通過 (the ⚠️ judging record is now in this line and in `rag-post/gpu_job/fact2_recheck/README.md`). Noted by the reviewer, not in this stage: the PH-6 neighbouring-line rule can let a claim through with a number from the wrong row (item for a later stage); `rag-post/gpu_job` is now a directory of per-file links, so new files in the main checkout's gpu_job do not appear there.
- 2026-11-07 item 4 / C1 GPU (post-demo b899ee3, `gpu_fact2.sh`, int4, tier 40 / max-len 24576; HW-1 baseline was 48 / 32768; host 14:09–16:36 台灣時間, 7 stages complete; rag-reviewer `rag-post/reviews/2026-11-07-C1-fix.md` 有條件通過, both 🟡 fixed before the run). Judged by independent sealed-judge pairs (files in `/data/mvp8-sealed/fact2_c1/`, `/data/hw1-sealed/fact2_c1/`, `rag-post/gpu_job/fact2_c1/`).
  - **F2 official (twin0, first score kept):** answered 196 / 211 = 92.9 % (both judges); 12 PASS questions abstained wrongly (same 12 ids from both judges), 3 not answered otherwise. Factual errors confirmed by both: 1 / 211 = 0.47 % (q8h8-052, wrong_page, not high-risk). Single-judge only, not confirmed: q8h7-041, q8h8-023 (judge A). High-risk: 78, errors 0. **Pass not met: answered < 95 %** (errors and high-risk pass). Note: q8h8-052 was also graded in the diff runs by the same two judge roles, both of which graded the twin0 reply correct; recorded as disputed (2 FE vs 2 no-FE).
  - 206 (twin0): answered 200 / 206 = 97.1 % (both judges), factual errors 0; vs HW-1 int4 10 replies differ, better q3h1-005, worse none. dev150 (twin0, one judge): answered 150 / 150, factual errors 0; DEMO 10 replies identical to the 11-06 rehearsal (one word order). Regression rule met (no new error, answered +1 on the 206).
  - TWIN=1 (comparison only): 206 → 201 (+q3h1-011, +q7h6-018), dev 8 replies differ (0 worse), F2 → q8h8-052 becomes a wrong abstain, 0 errors. Net neutral; TWIN stays off.
  - Live F2 through `demo/server.py` general mode: 211 / 211 returned, 0 server errors; 37 replies differ from batch, answered 1 lower (q8h8-052 abstains), 0 errors (both judges).
  - Decision (claude_2): Monday 11/9 keeps the frozen DEMO c4ee2ec (no measured fact gain worth a re-deploy and re-rehearsal; DEMO 10 already identical). Next: trace the 12 wrong abstains by layer (counts and ids only), then a fix round measured on a new blind set.
  - Layer trace of the 15 not-correct PASS ids (sealed-judge, `/data/mvp8-sealed/fact2_c1/layer_trace.jsonl`): llm_decline 7 (gold text in context), claim_check 3 (heading quote 1, numbers-not-in-quote 2), retrieval 2 (T48 ranks past 10 not stored; BM25 stand-in 70 and 178/274), route 1 (wrong product), other 2 (off-target answer q8h8-046; page tie in `cite_of`/`best_page` kept the first page, q8h8-052). Repeated causes: figure block 6, question restates value 3, vocabulary gap 3, heading 2, extra number in claim 2, table cell list 2, en question / zh manual 2.
  - Fable 2026-11-07 (`reviews/2026-11-07-fable-Fact2-next.md`): no GPU fix round before Monday; F2 92.9 % reported as the permanent first score. 5 of the 7 llm_decline gold pages are unlabelled `[圖] Dimension (mm)` tables (data layer: 399 of 467 dimension rows in the corpus have no label; F2 has ≈ 20 questions on such pages, dev150 2, the 206 1), which explains most of the F2 vs 206 gap. Fix round = Fact-4 after Monday: A label the dimension tables (image model, no new numbers, operator spot check), B two general claim-check rules (heading quote whose numbers are all in the heading; identifier "Latin word + space + number"), C new blind set F3 (mvp9), one GPU session measuring F3 first score, F2 marked 修正後, the 206 and dev150. Judge B left error_type empty on q8h8-023 / -046 → third judgement (judge C, `/data/mvp8-sealed/fact2_c1/judge_C_fe.jsonl`, 2026-11-07): q8h8-023 and q8h8-046 no factual error. F2 errors stay 1 / 211 = 0.47 %. Operator decisions listed in the review.
## Fact-3（新舊版只答新版＋引文不跨表格列）— spec 2026-11-06, written by claude_2 under operator 2026-11-06 「你幫我把查資料做到最好 你是PM你自己最清楚什麼品質是好的」; opened by Fact-2 items 2b and 2c. Branch post-demo.

Evidence (Fact-2 items 2b / 2c, `rag-post/gpu_job/fact2_recheck/error_class_counts.md`, Codex, counts and ids):
- 2b: replies citing both language twins of one product: dev run12 6 / 150, HW-1 int4 dev 6 / 150, sealed 11 / 206 (5.34 %, over the 5 % trigger); with a differing number for the same quantity: 5, 5, 9. Dev examples: mvp3-081 / 089 / 124 give FC 03h / 10h register limits 32 (dev-com-zh) and 16 (dev-com-en); mvp3-063 gives CN7 count 2 (dev-um-zh) and 1 (dev-um-en). Decision 25 and `docs/production-hardening/revision-pairs.md` say en wins for both dev-com and dev-um, so these replies break decision 25 although judges graded them correct.
- 2c: kept claims that pass only through the PH-6 neighbouring-line rule: 1, 2, 6; taking the number from a different table row: 0, 1 (mvp3-138), 3 (q3h2-039, q6h3-030, q6h4-002). In mvp3-138 the number check reads the `5` of the identifier `X5` as a number, and PH-6 then borrows `5VDC` from the row above.
- Note (Fable): the 2b count includes different document kinds (mvp3-095 is dev-ss vs dev-um-en); counting doc pairs only, dev is 4 / 150. Item 1 rests on decision 25.1 and the operator's 「只答新版」, not on the 5 % trigger.
- PH-2 already applies decision 25 by notice (`mvp4.py notes()`): the older-side claim stays with 「以較新版為準」, because PH-2's first version (replace the older claim) got a rag-reviewer 🔴 for dropping content. The dev replies list both values because the LLM writes two claims (「中文版指出／英文版指出」).

Changes 2026-11-06 by Fable (`reviews/2026-11-06-fable-Fact3.md`, 7 wording changes applied). Fable's two operator questions settled by claude_2 under the 2026-11-06 hand-over: (1) the surviving newer claim keeps one notice line with the older value (a customer holding the older manual sees why); (2) PH-2 item 2 wording is settled as built — older claim kept with a notice — and Fact-3 item 1 narrows it as below.

Items:
1. Decision 25 at claim level: when a reply keeps claims from both sides of one doc pair, the older-side claim's cited row carries the `[中英版不一致：zh pN = X；en pM = Y]` note, PH-2's newer_pair condition holds (the pair has a winner in `revision-pairs.md` and `newer_flagged` is false), and a kept newer-side claim's text is `related()` to the note's newer value, drop the older-side claim; the surviving newer-side claim gets the notice 「較舊（{ol}版）此處寫 {old}，以較新（{nl}版）為準」 (PH-2 NOTE wording). Same edition (bvp-ss), pending pairs, a flag (`[手冊不一致]` / `[待確認]` / `[手冊疑似錯誤]`) on the **newer** side's row (`newer_flagged`, decision 25.3) and decision 26 rulings on the pair note keep today's behaviour. **Fable 11-08** (`reviews/2026-11-08-fable-Fact4-next.md`; claude_2 accepts this reading of 25.3 under the operator's 11-07 handover): a flag on the older-side row itself no longer blocks the drop — it says that cell is wrong, which is one more reason the newer claim wins (q6h4-030: the flagged, reversed en p7 cell stayed beside the correct zh claim and was judged wrong_value; 3 older-side rows carry such flags). Different document kinds (dev-ss vs dev-um-en, mvp3-095) are not pairs and are not changed. Difference from PH-2's first version: nothing is replaced or rewritten; the older claim is dropped only when the newer claim is already in the reply. When the LLM copied the note into its quote (mvp3-089), `notes()` reads the note from the corpus row instead of skipping.
2. Identifiers: (a) in the decimal branch of `NUM_RX` / `NUM_UNIT_RX`, a digit run right after a Latin letter with no unit after it is not a number (`X5`, `CN3`, `K045CQ`, `FC03h` are identifiers; `DC24V` is still 24 V); the hex branch is unchanged. (b) an identifier in the claim text (a whole letter+digit token, except one the question already names) must appear whole, case-insensitive, in the quote's table row, that table's header row, or a heading / prose line within PH-6 range; otherwise the claim is dropped. (a) and (b) counted separately.
3. PH-6 may not take the missing number from another data row of the same table as the quote (a continuous `|` block, including its continuation on the next page); rows of other tables, header rows, headings and prose stay allowed (keeps q3h1-010, which the operator checked, and the `mvp4.py` ~L797 assert).
4. Before items 1–3: Codex counts doc-pair-only 2b and classifies mvp3-138 and the 3 sealed wrong-row cases as same table / other table (ids and counts). If all four are other-table, item 3 is recorded, not built.
5. `mvp4.py recheck --full` (new): every answer row re-runs check and render and the result is taken both ways; gained and lost ids printed (today's recheck only takes gains and only rows with `dropped`). Measured on dev run12, HW-1 int4 dev and the 206 after Fact-2 item 2. Changed sealed replies: two independent `sealed-judge` instances (decision-23 rubric, Eval-2). Dev gained claims: Codex judge and a fresh Sonnet (PH-6 item 5); claude_2 does not grade its own stage. Lost claims: mechanical check, ids listed.

Pass (claude_2 under the operator's 2026-11-06 hand-over): no changed reply gains a confirmed factual error; every item 1 survivor is the winning-revision value; answered on the 206 not below the count after Fact-2 item 2, except replies lost among the 2c wrong-row ids (q3h2-039, q6h3-030, q6h4-002) that item 2 does not recover, each listed; any other lost answer is traced before acceptance. The 206 is not blind for item 3 (the rule comes from 3 of its questions); the blind number is F2 (Fact-2 item 4), first score kept. Direction changes: item 2(b) drops > 3 correct claims on dev150 → keep only (a); item 1 leaves any non-winner survivor → not in C1. Tests for items 1–3 with the negative cases listed in the Fable review.

Out of scope: changing manual text; deciding which revision wins beyond `revision-pairs.md`; conflicts between different document kinds; the LLM prompt; replies that retrieved only the older side (newer twin not in top k) keep the PH-2 notice — the general fix is PH-2 item 4 (add the newer twin's chunk, needs GPU).

### Result

- 2026-11-06 fix round (post-demo e8b69d9): 2(b) removed, src-file fallback, one notice per pair and value. `recheck --full` vs the Fact-2 item 2 baseline: dev run12 120 → 120 answered (4 changed, −5 older-edition claims), HW-1 int4 dev 120 → 120 (4, −4), sealed 171 → 171 (10 changed, +1 / −4); q3h2-012 back to its baseline reply; every item 1 survivor is the winner; mvp3-089 one notice. Two independent sealed-judge instances on the 2 newly changed ids (`fixround_judge_A/B.jsonl`): q3h1-005 incomplete → correct (gained claim correct), q6h3-030 correct; 0 errors. Pass met offline (no new error, answered not lower, winners only); the C1 GPU run measures it live. Tests: eval/fact3 25, eval/fact2 8, mvp4 demo. claude_2 ACCEPTED（待最終驗收）.
- 2026-11-06 first build (Codex gpt-6.1-sol high, post-demo, uncommitted; `rag-post/gpu_job/fact3/report.md`): doc-pair-only 2b: dev 5 / 150, sealed 9 / 206; wrong-row cases: same table mvp3-138, q3h2-039, other table q6h3-030, q6h4-002, so item 3 built. `recheck --full`: dev run12 4 changed (mvp3-063 / 081 / 089 / 124, item 1, −5 claims), HW-1 int4 dev 4 changed (−4), sealed 10 changed (item 1 −4, 2(b) −5, 2(a) +1 removed again by 2(b), item 3 0); answered dev 120 → 120, sealed 171 → 170 (q3h2-012). Every item 1 survivor is the winner. Two independent sealed-judge instances (`/data/hw1-sealed/run1/fact3/judge_A.jsonl`, `judge_B.jsonl`): 10 / 10 no factual error; 8 correct, q3h2-012 now an unanswered high-risk reply, q6h3-030 incomplete — both from 2(b), whose 5 dropped claims were all correct (RS485 vs RS-485, model prefix, bit0 vs bit 0 spellings). rag-reviewer `rag-post/reviews/2026-11-06-Fact3.md`: 有條件通過 (🟡 2(b) drops correct claims; 🟡 FileNotFoundError without a src file; ⚠️ q3h2-012).
- 2026-11-06 claude_2 decision (under the operator's hand-over; Fable direction rule for 2(b)): item 2(b) removed — it dropped 5 correct claims and caught no error; normalising spellings would add rules for no measured gain. Fix round also: src-file fallback, one decision-25 notice per pair and value (mvp3-089 showed two).
## Fact-4（尺寸圖補標籤＋兩條核對規則＋新盲測 F3）— spec 2026-11-07, written by claude_2 from Fable `reviews/2026-11-07-fable-Fact2-next.md`; operator 2026-11-07 「你全部接手 我只看結果 你負責整個項目 我給予建議 你提供最後的結果給我」 hands every non-threshold decision to claude_2. Branch post-demo. The DEMO stays c4ee2ec for 11/9.

claude_2 decisions on Fable's open items (2026-11-07, under the quote above): (1) label the dimension tables; a reply that only points to "the figure on page N" is not counted as answered (customers ask for the number); (2) acceptance is the F3 first score; F2 `修正後` is reported beside it, not used for the pass; (3) image labelling by Codex with page images (available now), not waiting for agy or the operator; the spot check is done by claude_2 on page crops (claude_2 does not write the labels).

Changes 2026-11-07 by Fable (`reviews/2026-11-07-fable-Fact4.md`, 9 wording changes applied, marked 「Fable 11-07」 below; pass numbers and the pass rule unchanged). Evidence checked: `corpus_v3/verify.py` C11, `mvp_index.build()`, `embed.py` keying, `rag-post/index_mvp3` symlink, `mvp4.py` `NUM_RX` / `check()`, `index_mvp3/chunks.jsonl`, `eval/mvp8_QBRIEF.md`.

Items:
A. Dimension labels (data): the 32 chunks / 26 pages / 9 products whose fig block carries a `| Dimension | Value |` or `| 尺寸 | 值 |` table in `index_mvp3/chunks.jsonl` (400 of 413 data rows unlabelled by that header-row count; the earlier 399 / 467 used another count — Fable 11-07: one counting script from now on, `eval/fact4/dim_rows.py`, reports rows / unlabelled / per doc). Codex reads the figure crop (`corpus_v3/figs/<doc>/<id>.png`, 52 dimension crops exist in the main checkout) and the page (`pdftoppm` on `驅動器手冊/`) and fills the empty label cell in the manual's language from a fixed vocabulary per language (overall width / height / depth, mounting hole pitch, hole diameter, shaft diameter / length, flange, …; the list is in the brief). Hard rule, checked by script: no number is added, removed or changed in any row; a row that cannot be labelled stays empty.
  - Fable 11-07 (source of truth): labels are written in the fig blocks of `corpus_v3/src/<doc>.md`, never in `chunks.jsonl`; `corpus_v3/build.py` then `mvp_index.py` rebuild. `verify.py` C11 (decision 22.3) fails any label word not printed in the figure, so a filled label cell carries the marker `[判讀]` and C11 strips `[判讀]…` cells the way it strips the `UNCERTAIN` tags; the C11 number check stays. This is a recorded deviation from decision 22.3 for dimension fig blocks only (listed under operator items in the Fable review).
  - Fable 11-07 (two reads): a label is kept only when two independent reads agree (two Codex instances that do not see each other's output, or Codex + agy image when its quota returns, ≈ 11/12); disagreeing rows stay empty and are counted. Reason: a 10-row spot check cannot catch a 5 % mislabel rate, and a wrong label becomes a wrong_value on F3 against the same corpus the judge uses (same practice as `figs/<doc>/<id>.read2.json`). claude_2 then checks 10 random kept labels against crops; > 1 wrong → stop A and return to Fable.
  - Fable 11-07 (index): `rag-post/index_mvp3` is a symlink to the frozen checkout's index and `mvp_index.build()` deletes the whole index dir, so the rebuild happens only after 11/9, into rag-post's own `index_mvp3/` (symlink replaced by a copy), never in `/data/Dexmart/rag/`. Labelling the src files may start now. chunk_ids on the 26 pages may change; per-question top-10 comparisons for those questions say so.
  - Figures placed under the wrong heading (q8h8-052 type): list them; fix only by moving the fig block under its own heading in `corpus_v3/src/`; `verify.py` exit 0.
  - Measure: unlabelled rows 400 → ≤ 100 by the script; the dimension questions of dev150 and the 206 not worse. Fable 11-07: a set's dimension questions = questions whose evidence doc_id / page is one of the 26 pages, counted by `eval/fact4/dim_questions.py` (ids and counts only; dev150 has 4 — mvp3-064, -095, -139, -148 — not 2; the 206, F2 and F3 are counted by the PM with the same script).
B. Claim-check rules (code, Codex dev + rag-reviewer): (i) a heading quote passes when every number in the claim appears in that heading text (PH-11 otherwise unchanged). Fable 11-07: the heading's numbers are its digit runs (`\d+(?:\.\d+)?`, so `180x77x22mm` yields 180, 77, 22; `NUM_RX` would miss the 77), excluding the section numbering at the heading start (`3.3`, `17.11`); negative test: claim 「3.3 V」 against heading 「3.3 Wiring」 is dropped. (ii) Fact-3 rule 2(a) extends to "Latin word + space + number" (`CiA 402`, `FC 03`). Fable 11-07: the whole pair must appear (spaces ignored, case-insensitive) in the quote, the question or the chunk's `section_headings` — not anywhere in the passage text, which would let a number bypass prompt rule 2; negative test: claim 「Bit 7」, quote 「Bit 5」, passage elsewhere 「Bit 7」 → dropped. Negative tests for each. Offline `mvp4.py recheck --full` on dev run12, HW-1 int4, the 206 and F2 twin0 (marked 修正後, decision 23.6); gained and lost claims counted per rule; changed replies judged by two independent sealed-judge instances. Any rule that adds a wrong claim is withdrawn.
C. New sealed blind set F3 (`mvp9`, `/data/mvp9-sealed/`): 300 written by Codex bulk on the mvp8 brief chain with the same product spread, written only after A is final; overlap drop keeps ≥ 200. The writer sees only the brief chain and the corpus, is a different Codex instance from the A labellers, and the brief does not mention dimensions (the product spread and 「≥ 15 fig blocks per batch」 of mvp8 already produce them). Fable 11-07 (testable 「not reduced」): after sealing, `dim_questions.py` counts F3's dimension questions; fewer than F2's count → one more batch on the same brief, not a dimension brief. Risk recorded: the writer's answer keys inherit any wrong label; A's two-read rule is the mitigation.
D. One GPU session after A + B. Fable 11-07: this is a full index rebuild, not 「re-embed the changed chunks」 — `embed.py` keys vectors by text sha, but `mvp_index.build()` empties `index_mvp3/`, so the host re-embeds all 1,850 chunks (bge-m3 + colbert) and re-scores every rerank pair; budget ≈ C1 + 30–60 min (≈ 3 h, ≈ US$10). Order: F3 first (first score, never cut by the deadline), then F2 修正後, the 206, dev150; fact path only, int4 tier 40 / max-len 24576 as C1. The job script fetches its own results and stops the host (operator 2026-11-07 「都是跑完回傳資料自動關機 不用監控」). Baseline for the regression rule is the Fact-2 C1 twin0 run (dev150 150 / 150, the 206 200 / 206, 0 errors), not HW-1.

Pass (Fact-2 numbers, operator-approved, unchanged): F3 answered ≥ 95 %, factual errors ≤ 0.5 % (two judges agree), high-risk errors 0, n ≥ 200; regression rule of Fact-2 on dev150 and the 206 (baseline per item D). F2 修正後 reported. The judge brief states claude_2's decision (1): a dimension reply that only points to the figure page is not answered.

Direction changes (Fable 11-07, from `reviews/2026-11-07-fable-Fact2-next.md`): F3 < 95 % and dimension pages still the largest failure class → stop labelling, operator question whether 「指向第 N 頁尺寸圖並附圖」 counts as answered; cross-language the largest class → a cross-language retrieval spec (question translated to the manual's language as a second BM25 lane); claim-check drops ≥ 2 % after B → D9 one rewrite.

Out of scope (recorded): F3 claim-check misses (q9h12-040, q9h13-010, q9h13-028) and LLM quote misses (q9h11-057, q9h10-081), recorded for Fact-5 (Fable 11-08): 3 / 231 = 1.3 % is under the 2 % D9 trigger, and any rule designed from them is measured blind only on the next new set; cross-language misses (5 in F2; opens a cross-language retrieval spec only if they become the main F3 failure class); D9 re-ask; table rows > 300 characters (477); single-case retrieval / route misses; think mode; the LLM prompt; labels for wiring / waveform figures (decision 22.3 unchanged there); a multimodal answer model.

claude_2 2026-11-07 on Fable's two open items (operator handover 「你全部接手」): (1) the decision-22.3 deviation for dimension labels (`[判讀]` mark + two agreeing reads) is accepted; (2) whether a reply that only points to the page-N dimension figure counts as answered is decided only if F3 is still < 95 % with dimension misses the largest class; until then it does not count.

### Result

- 2026-11-08 GPU (post-demo 4a387df + fix round, `gpu_fact4.sh`, int4 tier 40 / max-len 24576): host 03:15–04:29 台灣時間 (≈ 1.25 h, ≈ US$4); the host shut itself down, the watcher fetched results and confirmed state=stopped. All 5 stages complete (index 1,850 chunks, F3 231, F2 修正後 211, the 206, dev150). Labels: 300 rows labelled, 91 unlabelled (target ≤ 100 met).
  - **F3 first score (mvp9, n = 231, high-risk 88):** judge A 223 / 231 = 96.5 % with 1 factual error (q9h11-039); judge B 224 / 231 = 97.0 %, 0 errors; judge C (tie-break) q9h11-039 correct → 2 of 3 no error. **Answered 224 / 231 = 97.0 %, confirmed factual errors 0, high-risk errors 0: F3 pass numbers met.** Not answered (7): claim_check 3 (q9h12-040 page-split table row, q9h13-010 bare vs `h` hex, q9h13-028 identifier only in heading), llm 3 (q9h10-048 off-target, q9h10-081 title-line quote, q9h11-057 twin passage named), route 1 (q9h10-026 clarify). No dimension question among them. Files `/data/mvp9-sealed/fact4/judge_{A,B}_f3.jsonl`, `judge_C_f3.jsonl`, `layer_trace.jsonl`.
  - **F2 修正後 (reported, not the pass; first score 92.9 % kept):** both judges 203 / 211 = 96.2 % (was 196); 55 replies changed; the 5 dimension abstains plus q8h9-026 now answered correctly; q8h8-052 wrong_page fixed; worse none. Errors: judge B 0; judge A keeps its single-judge q8h7-041 / q8h8-023 from C1 (q8h8-023 cleared by judge C 11/7) → confirmed 0.
  - **dev150:** 150 / 150, 0 errors, 21 wording changes, no verdict change (both judges).
  - **206:** both judges 198 / 206 = 96.1 % (C1 200). Worse: q3h1-012 (answer → abstain, llm quote stitched from two table lines, top-10 same), q3h2-027 (correct → incomplete, still answered), **q6h4-030 new factual error, high-risk wiring, wrong_value, confirmed by judges A, B and C.** Layer: llm / claim check — a cell the corpus marks `[手冊不一致]` passes the claim check and the Fact-3 item 1 older-claim drop skips such rows, so contradictory claims stay; top-10 set same (ranks 7/8 swapped, one `[判讀]` chunk, not gold). No `[判讀]` label found wrong. Better: q6h3-003. **Regression rule not met (new confirmed error on the 206).**
  - Verdict: F3 pass numbers met; Fact-4 not passed because of the 206 regression. Next: Fable decides the fix (same failure mechanism class, generic rule only).
  - 2026-11-08 fix 2 (Fable `reviews/2026-11-08-fable-Fact4-next.md`; Codex gpt-6.1-sol high, brief `rag-post/docs/briefs/2026-11-08/fact4_fix2.md`): `revision_pairs()` no longer skips the older-claim drop when the older-side row carries `[手冊不一致]` / `[手冊疑似錯誤]` / `[待確認]`; `mvp4.py recheck --index` added. Fable 11-08: the fix is measured offline with `recheck --full` on the stored fact4 LLM outputs against a chunks-only rebuild of the fact4 index (1,850 chunks, every chunk_id of the four sets resolves); same practice as Fact-2 item 2 and Fact-3; the live re-run of the 206 joins the next GPU session; F3 numbers after a fix are 修正後 only (decision 23.6). Control (fix reverted) reproduces all four sets with 0 differing rows. Changed: the 206 only, q6h3-012 and q6h4-030, one older-side claim dropped each, 0 gained; F3, F2 修正後, dev150 0 changes. Two independent sealed-judges (`/data/hw1-sealed/fact4/judge_{A,B}_fix2.jsonl`): both correct, 0 errors. **The 206 修正後: 199 / 206 = 96.6 %, factual errors 0** (C1 200; the one flip q3h1-012 is llm layer, same top-10, not caused by Fact-4 rules, inside the ±2 session noise). Tests 58 focused pass; full suite 163 pass, 1 stale assertion (expects 391 unlabelled rows, now 91 by design). rag-reviewer `rag-post/reviews/2026-11-08-Fact4-fix2.md`: 通過, no 🔴/🟡. claude_2 check of the reviewer's note: decision 26 rulings rows 119/120 (`corpus_v3/ai_rulings.json`, ev-ss-en p7, kind 手冊不一致) say the en description is printed reversed and the zh direction is correct, so fix 2 drops the wrong (en) side, consistent with the ruling. Disputed, recorded: F3 q9h11-039 (1 of 3 judges error; older-edition claim kept beside a newer-applies notice, same family as q6h4-030; fix 2 changes 0 F3 rows) → Fact-5 candidate, no rule from F3. F2 修正後: judge A again flags q8h7-041 and q8h8-023, judge B does not → confirmed 0.
  - **Status after fix 2:** F3 first score 224 / 231 = 97.0 %, confirmed errors 0, high-risk 0; regression rule met on dev150 (150 / 150, 0 errors) and the 206 (199 / 206, 0 errors, offline 修正後). All Fact-4 pass numbers met; PASSED is the operator's call. The DEMO for 11/9 stays c4ee2ec; rag-post post-demo is the candidate for the next deploy.

## Prod-1（產品化第一階段：現行回答路線接進正式服務外殼）— the answer path of the 11/9 DEMO behind the Deploy-1 service shell, answers unchanged (spec 2026-11-10, written by claude_2 (main thread now Fable 5.2); operator 2026-11-10 「你幫我把這RAG系統流程做好 達到企業級 用fable5.2去產品化這專案」 and 「我需要fable5.2把我目前的rag客服系統做到產品化」, under the 2026-11-07 handover 「你全部接手 我只看結果」)

Status: draft challenged by Fable 2026-11-10 (`reviews/2026-11-10-fable-Prod1.md`; wording changes marked 「Fable 11-10」, pass unchanged). Work on master. No GPU until item 9.

Basis:
- Operator 2026-11-04 answers on the customer-service system, recorded here for the first time (the operator then said 「晚點來討論deploy-1細節」): users are internal CS and sales staff first, and staff check each answer before replying to a customer; Deploy-1 is rebuilt on the GPU host with the T48 path, replacing the laptop iGPU path; keep login, log, feedback and the doc-gap report; add routing for out-of-manual questions and tickets; login by company Google account; tiers deferred.
- COLLABORATION decision 23.7 (go-live for external customers: two weeks of shadow running on real questions) and the 2026-10-23 decision 「正式系統不外傳」 are unchanged.
- Repository audit 2026-11-10 (read-only agent, file:line in the session record):
  - `demo/server.py` serves the live path (`DemoEngine`, modes general / think) with a stdlib server. It has no login, no log (`log_message` is a no-op), no queue or busy limit, one global lock held across retrieval and the LLM call in general mode (`_ask_fact`, `server.py:351`; Fable 11-10: think mode takes the lock in sections, `reason.py:1071`, `1173`, `1262`, and its route LLM call runs outside it, so a general request can overlap a think request today — TASKS 11-05 「不再全域鎖」), and it returns `str(exc)` to the browser on any failure.
  - `deploy/` (Deploy-1 phase 1a, five review rounds) has local accounts with scrypt, signed sessions, CSRF, lockout, roles, a rate limiter, a hash-chained request log with redaction and anchors, immutable releases with rollback, backup with a restore drill, `/healthz`, `/readyz`, admin metrics, `deploy/load.py` and systemd units. It is bound to the old search path (`retrieve.py`, granite + gte-rr tier stores, iGPU window and holder gates, a 256-token gte-rr input cap), and its answer mode refuses to start (`worker.py:265-268`; Fable 11-10: line numbers checked). Fable 11-10: the Fact-2 / Fact-4 baseline replies were produced through `demo/server.py` `/ask` on the host (`fact2_gpu.py:128-161` traces `DemoEngine.ask`), so a regression through `/api/ask` compares like with like.
  - Neither side has: Google login, tickets, monitoring on the T48 path, a regression gate before a release switch, or server-side conversation state.

Productization order (only Prod-1 is specified now; each later stage gets its own spec when it starts, so nothing below is built early):
1. Prod-1: the DEMO answer path inside the Deploy-1 shell, answers unchanged.
1b. Flow-1 (added 2026-11-10 on the operator's single-entry decision): one entry, the system picks the flow; spec below.
2. Prod-2: out-of-manual routing in general mode, tickets (in-system list + mail to engineering), feedback into the doc-gap report.
3. Prod-3: company Google login (needs IT), local accounts kept as the fallback.
4. Prod-4: UI-1 (`docs/UI-1-PLAN.md`), stage progress over SSE.
5. Prod-5: arrival acceptance on the purchased host (HW-2 rule), monitoring and alerts, backup off the machine, runbook.
6. Prod-6: internal shadow run on real questions (decision 23.7).
Complete-1, multi-turn, the data platform and the evaluation platform stay separate stages in `docs/TASKS.md`.

Rule of this stage: Prod-1 changes how the answer path is served, never what it answers. No edit to `mvp4.py`, `reason.py`, `mvp3_gpu.py`, `llm1_host.py`, prompts, the index or any retrieval parameter. `demo/server.py` may change only as items 1 and 6 say.

Items:
1. One engine. The service calls the same `DemoEngine` object the DEMO uses; no second copy of answer logic. Moving the engine class out of `demo/server.py` into its own module is allowed only without behaviour change (`python3 -m unittest demo.test_demo` 22 OK (1 skipped, checked 11-10), `demo/parity.py --device cpu` unchanged). Fable 11-10: `demo.server` keeps exporting `DemoEngine`, `ReplayLLM`, `resolve_followup_question`, `create_server` — `fact2_gpu.py:128`, `demo/parity.py` and the Complete-1 scripts in `eval/complete1/` import them; the `os.environ.setdefault` lines at the top of `demo/server.py` (`DEXRAG_MVP=3`, offline flags) are what the engine needs, so the worker sets the same values from the release (item 8), not by importing the server module for its side effects.
2. Backend switch. A release field `backend` = `search` (the existing Deploy-1 pipeline, code untouched, its tests still pass) or `t48` (new). The `t48` pipeline runs `engine.ask(question, mode)` after the same follow-up merge as `demo/server.py` (`resolve_followup_question`) and returns the DEMO reply JSON plus the log record. On `t48` the old-path gates do not apply and are skipped by configuration, not deleted: iGPU holder and window gates, the gte-rr / granite token caps, tier stores, `retrieve.retrieve` parity, the `ADOPTED` / Generation-1 answer-mode refusal. Fable 11-10 (reasons: the web process never imports torch, test 30 web-imports; `resolve_followup_question` imports `reason`; byte-equal input is what makes item 11's equivalence hold): the follow-up merge and the post-merge length check run in the worker, not in `deploy/app.py`; the question text handed to `engine.ask` is exactly what `demo/server.py` hands it (`.strip()` only, `server.py:452-470`) — `inputs.clean` / NFKC serve the checks and the logged `question_nfkc` only, as Deploy-1 ruling 2 already does; `inputs.Checker` is not built on `t48` (it loads the gte-rr and granite tokenizers, `inputs.py:63-65`, which the GPU host does not have); the service window (`Config.in_window`, `app.py:317-321` returns `outside_hours`) and the worker start / stop / kill timers do not apply on `t48` — the service runs whenever the host is up.
3. API. `POST /api/ask` takes `{question, mode, state}` with the session and CSRF checks that exist. Input rules at the trust boundary: question 1–500 characters after the existing NFKC and control-character handling (the DEMO limit); `mode` is `general` or `think`, anything else is rejected; `state` is an object with only the keys the engine emits (`pending`, `candidates`, `inferred`) with the engine's types — `pending` a string, `candidates` a list of strings, `inferred` a boolean (`reason.py:1105`, `1155`, `1332`, `1338`; Fable 11-10: the draft said 「string values」, which would reject the engine's own state) — total size ≤ 2 KB, anything else rejected with `rejected_input`; `mode` absent means `general` (what the DEMO server does with `None`, `server.py:341-349`). The response is the DEMO `/ask` JSON plus `request_id`, `schema_version`, `release_id` and the merged `question` it answered (Fable 11-10: `release_id` for bug reports; the echoed question is what item 9d's mix-up check compares).
4. Access level. `t48` serves one level, L3 (the only level Deploy-1 K4 approved for real serving). A user below L3 is refused on `t48` with a fixed message. Tier stores are not built for `t48`; lower-tier serving stays unbuilt (Deploy-1 item 12a).
5. Request log, schema 2. One record per `request_id`, in the existing hash chain: user id, level, `mode`, route kind (fact / selection / reasoning / business, when the engine reports it), outcome (answer / clarify / abstain / business / error class), question, reply text, claims (text, doc_id, pages, quote), dropped-claim count, timings (retrieval, LLM, total), model id, release id. Old-path fields are absent on `t48` records. Fable 11-10: the record also carries `chunk_ids` — the ids `retrieve_chunks` / `retrieve_chunks_for_products` returned for this request (ids only; the pipeline records them around the engine call, no engine edit; with the index sha in the release this is what makes an answer reproducible and a Complete-1-style trace possible on real questions later; expensive to add after the fact). Redaction covers every text field of schema 2 (question, reply, claim text and quote, `state.pending`); test: after redaction of a `t48` record, no substring of the question or reply of ≥ 8 characters remains in any service store (request log, history index, curation, audit, packages — Fable 11-10: not the corpus or index files, whose text the quotes come from). Fable 11-10: schema-2 records must not break the shell's readers — `/history`, `/api/admin/metrics`, `docgap rd`, `logstore.verify` (`docgap.py:86-101` reads `hits` / `mode` / `citations`); one test feeds a mixed log of schema 1 and 2 records to each.
6. Failures. Nothing from an exception reaches the client; the traceback goes to the service log only (`demo/server.py` keeps its behaviour — it is not the product). Classes and fixed messages (Fable 11-10: zh only, in the shell's existing `MSG` table, `app.py:45-47`; the users are internal Taiwanese staff and the engine's own replies already follow the question language; en shell messages belong to UI-1 / Prod-4): LLM unreachable or HTTP 5xx → one retry for connection errors only → `error_llm`, HTTP 503; over budget → `error_timeout`, HTTP 504; anything else → `error_internal`, HTTP 500. Budgets: general 60 s, think 240 s for the whole request (the rehearsals measured 2–13 s and 38–59 s); the worker client timeout is the budget plus 10 s. Fable 11-10 (mechanism, because `reason.py` and `mvp4.py` are not edited): the budget is enforced on the web side as the socket deadline per mode (`deploy/worker.py:208` `ask(..., timeout=180.0)` and `app.py:351` today use one fixed 180 s, which would cut think requests); the worker cannot abort a running engine call, so after a 504 the executor finishes the abandoned job (bounded by the engine's own 180 s per LLM call, `server.py:337`, `reason.py:800`) and the queue waits — this is stated in the Result when it happens in 9d; the record is `error_timeout`. Service-log lines (tracebacks) carry the `request_id`. `/readyz` is false unless the LLM endpoint answers `/v1/models` with the model id pinned in the release; the worker makes that probe (it owns the loopback connection) and reports it in its status, as the web process reads worker status today (`app.py:241`).
7. Queue. Execution stays serial (the engine's global lock). The queue is bounded (the existing `Worker` queue, `worker.py:91`); a full queue returns `rejected_busy`, HTTP 503 with `Retry-After` as the shell does today (`app.py:365-366`; Fable 11-10: the draft said 429 — changing the code would break the `search` tests the pass requires unchanged, and 503 is the right code for overload). Default depth 4, replaced by the value item 9d supports. Fable 11-10: the single executor means one think request (≤ 240 s) delays every general request queued behind it — a serving change from the DEMO's `ThreadingHTTPServer`, where general and think overlapped; 9d measures it. `# ponytail:` narrowing the lock so vLLM batches requests is a later stage, opened only if 9d's mixed run shows general p95 > 15 s behind a think request.
8. Release for `t48`. The manifest pins: git commit; requirements hashes; the index (sha256 of `index_mvp3/chunks.jsonl` and of each vector / score store file); the answer model, embedding model and reranker with repository id, revision and weight-file sha256; every prompt file (Fable 11-10: `mvp4_prompts/*.txt`, `mvp4.py:29`, and `llm1_prompts/mvp3/id_system.txt`, `mvp3_gpu.py:35`; `reason.py`'s prompts are inline and covered by the commit pin); the vLLM launch arguments that change answers or capacity (`--max-model-len`, `--max-num-seqs`, quantisation / tier; today `gpu_demo.sh:55-57`); every `DEXRAG_*` variable the engine reads (Fable 11-10, from grep: `DEXRAG_MVP`=3 required, `DEXRAG_REASON`, `DEXRAG_REASON_THINK`, `DEXRAG_GRAPH`, `DEXRAG_GRAPH2`, `DEXRAG_GRAPH2_FACT`, `DEXRAG_TWIN`, `DEXRAG_SIBLING`, `DEXRAG_LOOKUP`, `DEXRAG_ROUTE`, `DEXRAG_FACT4_HEADING`, `DEXRAG_FACT4_IDENTIFIER`, `DEXRAG_QFILE`, `DEXRAG_SEALED_DIR` — pinned to the DEMO's values, absent ones pinned absent); `backend`, queue depth, budgets, rate limits. Fable 11-10: `release.git_commit()`'s dirty check covers only `deploy`, `retrieve.py`, `embed.py` (`release.py:63-64`); on `t48` it also covers `mvp4.py`, `reason.py`, `mvp3_gpu.py`, `llm1_host.py`, `gpu.py`, `mvp_index.py`, `demo/`, `mvp4_prompts/`, `llm1_prompts/`, and a `+dirty` commit refuses the start. The worker refuses to start when a pinned file's hash differs (Fable 11-10: the 27B int4 weights are 16.5 GiB — the start check may verify weight files by size plus the hash of the first and last MiB, while `deploy.release verify` and the release build hash them fully; small files, prompts and the 75 MB `index_mvp3/` are hashed fully at every start). `current` / `previous` rollback is unchanged. Models load with `HF_HUB_OFFLINE=1` (the C1 run on 11/7 stopped on a HuggingFace call in offline mode).
9. Host install and one GPU session. `install.sh` gains a `t48` path: a vLLM unit, the worker unit without `PrivateNetwork` and with the CUDA devices, loopback only (the existing nftables rule that drops all non-loopback outbound for the service user stays), `Restart=on-failure`. Fable 11-10 (what the `t48` path must skip or change, from reading `install.sh` and the units): skip step 5 (granite / gte-rr snapshot copy, which `die`s when absent), step 9's `deploy.tiers build`, the `render` group and the worker start / stop / kill timers; the worker unit adds `AF_INET` for loopback, the NVIDIA device nodes, drops `ExecStartPre=deploy.ops start-gate` (window / iGPU / memory), and `ProtectHome=yes` means the pack, index and model cache cannot stay under `/home/ubuntu` as earlier jobs did — they go under `/opt/dexmart-rag` (or the unit lists them in `ReadOnlyPaths`); `TimeoutStopSec` ≥ the think budget so `systemctl stop` lets an in-flight request finish; two interpreters — the web process in the deploy venv (no torch), the worker in `.venv-llm` (CUDA torch, as `gpu_demo.sh`); vLLM runs as the service user (the nftables rule then covers it; weights are offline). Session order, time budget and data handling: regression first (the irreplaceable number), then drills, load, soak last and cut by the deadline (estimate: install 20 min, model / index load 10, regression 40 for 356 questions at ≈ 6 s, drills 15, load 20, soak 30, log 10 ≈ 2.4 h); results fetched incrementally. The host's request log then holds the 206 sealed questions: the log is not fetched — the job returns per-id reply files for the judge pipeline as earlier GPU jobs did, counts, the chain-verify result and the redaction-test result; the state root stays on the host. Verified on the AWS benchmark host in one self-stopping session of ≤ 3 h (results fetched and the host stopped by the job itself, state checked afterwards):
   a. Egress: as the service user, a request to a public address fails and the loopback LLM answers.
   b. Regression: dev150 and the 206 through `POST /api/ask` as a logged-in test user. Fact-2 regression rule against the 2997be4 baseline (dev150 150 / 150, the 206 199 / 206 修正後, 0 errors). Replies whose text equals the baseline keep their verdict (Eval-2); only changed replies are judged. Fable 11-10: precondition checked before the session — `git diff 2997be4..<release commit> -- mvp4.py reason.py retrieve.py mvp3_gpu.py llm1_host.py gpu.py embed.py mvp_index.py mvp4_prompts/ llm1_prompts/ demo/server.py` is empty apart from the tidy's `CODE` list line in `mvp3_gpu.py` (checked 11-10: 1 line); if Complete-1 has changed an engine file on master by then, Prod-1's release is built from a commit before that change (or Complete-1's change waits on a branch), otherwise the regression measures both stages at once. The PM names the baseline reply files (Fact-4 fix 2: `gpu_job/fact4_b/`, `recheck_runs.py` outputs) in the Codex brief. What this cannot separate: a reply change caused by the serving path from the ±2 session noise of the GPU itself — a changed reply that stays correct counts as noise under the rule. Fable 11-11 (`reviews/2026-11-11-fable-Prod1-regression.md`, 規格修改 1–2; written in by claude_2 from the ruling): the regression job's reply file carries `chunk_ids` per question (ids only) — without them the per-question layer labels of the Fact-2 rule cannot be written, as in the 2026-11-11 session; and this also cannot separate the batch-pipeline baseline from the live pipeline — the baseline was generated offline in batches of 8 by `llm1_host.py`, the service answers one request at a time; 「answers unchanged」 word for word is comparable only live against live (2026-11-11: two sessions, 356 / 356 identical).
   c. Drills: stop vLLM during a request → 503 with the fixed message, `/readyz` false, and the service answers again after vLLM returns without a web restart; kill the worker → systemd restarts it and the next request succeeds (the restart time, including the item 8 hash check, is reported); a request over budget → 504 (Fable 11-10: produced with a drill release whose budget is overridden to a few seconds, then switched back — a naturally slow question is not reliable; the CPU test of item 11 covers the hanging stub).
   d. Load: `deploy/load.py` on general mode at 1, 2, 4 and 8 concurrent users, then a 30-minute soak at 2, plus one mixed run of 10 minutes with 1 think user and 2 general users (Fable 11-10: this is the measurement item 7's `# ponytail:` note depends on). Fable 11-10: `load.py` needs a `t48` mode — today it builds tier stores, drives the search pipeline on store-covered dev questions and uses the test config (`load.py:63-66`); on the host it runs against the installed service with a test release whose rate limits do not trigger (or `rejected_rate` is reported next to `rejected_busy`). Reported: p50 / p95 latency (general separately in the mixed run, queue wait included), `rejected_busy` count, resident memory at start and end. Required: 0 `error_internal`; every response carries the `request_id` and question of its own request (0 mix-ups, checked against the echoed question of item 3); p95 at 1 user ≤ 15 s (D1).
   e. Log: the chain verifies after the session; one redaction on the host passes item 5's test.
10. Page. The existing DEMO page (`demo/static/index.html`) is served by the service after login; only its request call changes (CSRF token from `/api/session`, `/api/ask`, fixed error messages; Fable 11-10: the page also fetches `/questions` for the example list, `index.html:785` — served as a static JSON by the service, or the examples are dropped). No redesign (UI-1 is Prod-4).
11. Tests on CPU with the replay LLM, in `deploy/tests`, run as `deploy/.venv/bin/python -m unittest discover -s deploy/tests -t .` (Fable 11-10: the suite is unittest and `deploy/.venv` has no pytest; README:55 states this command. `TMPDIR` has no effect — `helpers.TMP_BASE` is hard-coded to `/data/tmp/claude-1000/dexrag-tests` (`helpers.py:15`), and `/data/tmp/.git` is an empty stray directory (created 11-01) that makes `config.inside_git_tree` refuse the state root; today's run aborted on that SystemExit after 20 tests. Fix before any Prod-1 code change: remove the empty `/data/tmp/.git` (PM chore, outside the repo) and let `TMP_BASE` honour an environment variable; then re-establish the Deploy-1 baseline, 85 pass / 4 skip). New tests cover items 2–8 and 10, including: path equivalence — for every dev150 question the LLM request (the `messages` list plus the fixed payload fields model and template kwargs; Fable 11-10: with the replay LLM `call_llm` returns before building the HTTP payload, `server.py:319-320`, so the hash is taken by wrapping `engine.call_llm` in both servers) sent through `/api/ask` has the same sha256 as the one sent through `demo/server.py` `/ask`, and with the replay LLM the reply JSON is equal field by field; the same for think mode on 10 dev_g3 questions through a recording stub HTTP LLM on loopback that returns fixed JSON per request-body hash (Fable 11-10: `reason.endpoint_llm`, `reason.py:793-801`, bypasses the replay object, so think mode is otherwise untested on CPU); a `state` follow-up round trip; each rejected input; each failure class with a stub LLM that refuses, hangs or returns invalid JSON; queue full; a changed pinned file refuses the start. Fable 11-10, what the equivalence test detects and what it does not: it catches input transformation, mode mapping and state-merge differences between the two servers; it cannot see GPU-side differences (fp16 ColBERT, live reranker) or vLLM nondeterminism — those are the same engine either way and are covered only by 9b.

Pass (engineering acceptance proposed by claude_2; the answer-quality numbers are the approved Fact-2 ones, unchanged):
- every test of item 11 passes, and the old `search` backend tests pass unchanged;
- path equivalence 150 / 150 on dev150;
- item 9 a–e all met in one session, GPU host stopped and confirmed;
- `rag-reviewer` passes;
- the operator says PASSED.

Operator items (none blocks Prod-1; each blocks the stage named):
- the host purchase (Prod-5);
- a Google OAuth client from IT, and the allowed e-mail domain (Prod-3);
- contacts for price / lead time / warranty questions and the engineering mailbox for tickets (Prod-2);
- Deploy-1 O2 (whether staff names are logged, and the retention period) and O6 (who curates) — before any real staff question is logged (Prod-6);
- Deploy-1 O7 (agent deny rule for the state directories) — before real data exists on a machine agents work on.
- Fable 11-10: item 9b runs the 206 sealed questions once more, as a regression under the Fact-2 rule (not a new score); the operator confirms this use of the sealed sets, since sealed-set use is the operator's.
- Fable 11-10: Prod-1's pass has no answer-quality threshold of its own (the Fact-2 numbers are reused); the operator confirms that 「answers unchanged」 measured by the Fact-2 regression rule is the bar for this stage.

Out of scope: routing and tickets; Google login; UI-1; SSE; multi-turn and server-side conversation state; lower tiers; narrowing the engine lock; think-mode quality; Complete-1; deleting the `search` backend or the laptop units; the purchased host; shadow running; k8s and any cloud deployment other than the benchmark host; any external API; Fable 11-10: en shell messages, feedback buttons on the DEMO page (the shell's `/api/feedback` exists; wiring it is Prod-2 with the doc-gap report), monitoring and alerts (Prod-5).

Work rules while Complete-1 runs on master (Fable 11-10): Prod-1's Codex touches `deploy/`, `demo/server.py` (item 1 re-export only), `demo/static/index.html` (item 10) and `deploy/install/`; Complete-1 step 1 touches `eval/complete1/` only — no shared files, so both may run; a later Complete-1 change to `mvp4.py` / `reason.py` is handed to Codex only after Prod-1's release commit for item 9 is fixed, or goes to a branch (COLLABORATION rule 「同一批檔案一次只交給一個實作者」 and 9b's precondition). Prod-1 commits stage explicit paths and never `eval/complete1/`.

claude_2 2026-11-10 after the Fable challenge (verdict: start after changes; all 20 wording changes kept):
- Developer: the operator said the same day 「我之後想要改成全使用claude工作 除非我特別指派」 and 「fable5.2主控 由你去指派模型跟effort工作」, so where this spec says 「Codex」 read 「the Claude developer agent the PM assigns」 (COLLABORATION 「現行分工」 2026-11-10). Work is handed out in three steps, each reviewed: (a) test baseline plus items 1–4, 6, 7 with their tests and the path equivalence; (b) items 5, 8, 10 with their tests; (c) install, `load.py` `t48` mode and the GPU job script.
- Operator 2026-11-10 「可以」 to both items Fable added: item 9b runs the 206 once more as a regression (not a new score), and 「answers unchanged」 under the Fact-2 regression rule is the bar of this stage.
- Operator 2026-11-10, same message: 「我之後不想要分一般跟思考 我需要類似agentic去幫我做判斷走哪個流程 目前先用已有的資源來完善整個客服系統 可以重新設計整套流程也沒關係 但我需要達到可以讓企業上線的客服系統」. Effect on Prod-1: none on the items — the API keeps `mode` (`general` / `think`) as an internal switch so the regression can be compared with the baseline, and the page keeps its toggle until the routing stage replaces it. The single entry changes answers, so it is its own stage (spec written next, after a fact-finding pass on `reason.ask_live` and the stored route outputs), placed before Prod-2.
- (Superseded by the line above) The two operator items Fable added are not decided by claude_2. Both keep what is already approved (the 206 as a regression set under the Fact-2 rule, as Fact-4 item D ran it; no new threshold), so work starts; they are put to the operator in the stage report, before the GPU session of item 9.
- `/data/tmp/.git` (empty directory) removed 2026-11-10.

### Result

- 2026-11-10 step (a) (items 1–4, 6, 7 and their tests; developer Opus high, brief `docs/briefs/2026-11-10/prod1_a.md`). Baseline re-established before any product change: deploy suite 85 pass / 4 skip, DEMO 22 OK (1 skipped). After: deploy suite 104 run, 100 pass / 4 skip; DEMO unchanged; `demo/` has no diff. Path equivalence: general 150 / 150 on dev150, think 10 / 10 on dev_g3 (recording stub LLM), follow-up state round trip 4 / 4. Failure classes on general mode: refuse → 503, HTTP 5xx → 503, invalid JSON → 500, hang → 504 and the next request answers.
  - `rag-reviewer` `reviews/2026-11-10-Prod1-a.md`: 通過, no 🔴 / 🟡. Code review (`reviewer`) `reviews/2026-11-10-Prod1-a-code.md`: 需要修改, 3 🟡 (queued jobs whose web side already returned 504 still run; a lone surrogate in the input crashes the log write; release overrides of `budget_s` / `env` replace the whole table) and 2 🟢. All five go back to the developer as part 0 of step (b) (`docs/briefs/2026-11-10/prod1_b.md`), each with a test.
  - claude_2 decisions on the two points the stage review left open: on `t48` the log day closes at local midnight and digests run around the clock (the service has no window); the question-length rule stays as item 3 states it.
  - Known and left for the host session: think mode degrades inside `reason.py` on some LLM failures (a 200 with a weaker reply instead of a 503); the think equivalence set is shallow (9 of 10 routed to fact, all abstained).
- 2026-11-10 step (b) (the five step (a) review fixes, then items 5, 8, 10; same developer, Opus high, brief `docs/briefs/2026-11-10/prod1_b.md`). Deploy suite 121 run, 117 pass / 4 skip (re-run by `rag-reviewer`); path equivalence unchanged (150 / 150, 10 / 10, 4 / 4); engine files have no diff. Each review fix has a test that fails when the fix is reverted; the lone-surrogate crash also existed on the `search` path and is closed by the same shared check.
  - `rag-reviewer` `reviews/2026-11-10-Prod1-b.md`: 有條件通過, 1 🟡 — the release build accepts a model list without the embedding model or the reranker, so their weights would be unpinned. Code review `reviews/2026-11-10-Prod1-b-code.md` (read-only pass): 需要修改, 2 🟡 (a service copy without `.git` cannot detect uncommitted engine code; the cached vector file the engine uses on CUDA, `demo_m3_chunks.pt`, is not pinned) and 3 🟢 (a day-close race at midnight; the page keeps a stale CSRF token after a re-login in another tab; the model pin checks the configured path, not the cache the engine loads from). All six go to the developer as part 0 of step (c) (`docs/briefs/2026-11-10/prod1_c.md`).
  - claude_2 decisions: `DEXRAG_DEVICE=cuda` stays pinned (it matches the Fact-2 / Fact-4 baseline runs and does not change answers on the live path); the environment values are pinned to what the DEMO host service ran (`DEXRAG_TWIN=0`, `DEXRAG_ROUTE=rule`, `docs/demo/2026-11-08-rehearsal.md`), not to `gpu_demo.sh`'s defaults.
  - Known gap, recorded: on think-mode requests `chunk_ids` holds only the engine's own retrievals; graph passages, case rows and spec-table rows used by the reasoning route are not captured without editing `reason.py` (forbidden in this stage). Flow-1 step 2 edits that file and takes this over.
- 2026-11-10 step (c) (the six step (b) review fixes, then item 9's code: `install.sh` `t48` path and `deploy/install/t48/` units, `deploy/load.py --t48`, the session driver `gpu_prod1.py`, host script `gpu_prod1.sh`, local `prod1_launch.sh` and `prod1_watch.sh`; same developer, Opus high, briefs `prod1_c.md`, `prod1_c_fix.md`). The GPU session has not run; nothing below is a host result.
  - First reviews: `rag-reviewer` `reviews/2026-11-10-Prod1-c.md` 不通過 (1 🔴, 1 🟡); code review `reviews/2026-11-10-Prod1-c-code.md` 有阻擋問題 (the same 🔴, 5 🟡, 3 🟢). The 🔴: `install.sh` truncated `deploy/.source_commit` when the pack has no `.git`, so the release commit was empty, the start check refused, and every session would have ended after a 20-minute wait with no phase run. The 🟡 were ways to lose results or leave the host running (logins blocked by a scheduled shutdown before the last fetch; no unit start on a resume after the reboot; refusals before the shutdown trap; a hung child outliving the deadline and a time cap past 22:00; a stale local DONE ending the next watcher; a host redaction check weaker than item 5's test).
  - Fix round: all eleven items fixed, each with a test that fails when the fix is reverted (25 mutation runs by the developer); shell defects are tested by running the real script lines against a temporary directory. A sweep of the new scripts for the same class of mistake found and fixed two more (a failed `git status` read as a clean tree; a failed model-list read copying no model silently). Deploy suite 161 run, 157 pass / 4 skip; path equivalence unchanged (150 / 150, 10 / 10, 4 / 4); engine files have no diff.
  - Follow-up `reviews/2026-11-10-Prod1-c-followup.md`: 通過 — the 🔴 re-checked by running install step 3 on a pack without `.git` (the file keeps the pack's commit, a release built from the copy passes the start check, an emptied file is refused); the time-cap formula checked at 21:16 / 21:19:30 / 21:21 (allowed / refused / refused, latest shutdown 21:30:00).
  - Two changes of approach accepted by claude_2: the launcher no longer stops the DEMO service — the job does, under its shutdown trap, so a failed launch leaves the host as it was and any failure after that shuts it down (the DEMO starts again at the next boot); `install.sh` step 3 is shared, so the `search` install path got the same correction.
  - claude_2 decision: every file under `index_mvp3/`, the CUDA encode cache included, is hashed fully at every start; size plus first and last MiB is for model weight files only.
  - Session plan: 160 minutes; a full run starts by 18:30 Taiwan time, a start between 18:33 and 18:50 shortens the soak, after 18:50 the launcher refuses; the job is killed by 21:26:30 and the host is down by 21:30 whatever the start. Known minor: a refusal in `gpu_prod1.sh` before the session marker is rewritten makes the watcher give up after 30 minutes instead of ending on DONE (no data lost).
  - Machine note: the development machine has 6 GB of RAM and froze at 18:18 while two engine-loading test runs overlapped; from then on only one process loads the engine at a time.
- 2026-11-11 item 9, first GPU sessions (Taiwan time; host booted 02:58, stopped 05:09, about 2.2 h; not the pass run — one phase did not finish, so a full run on one commit follows):
  - 03:05 and 03:23, two launches ended in the install phase. The host was then kept up by hand (a scheduled shutdown as a backstop) and `install.sh` was walked through over ssh. Found and fixed: the launcher's deadline test in a form the command guard rejected (8790fe3); no `python3-venv` on the host and no `pip` in the uv-made vLLM venv (web venv `--without-pip`, package list from `importlib.metadata`), the first release switch ran before any service had created `<state>/secret` (8a11f78); a relaunch with a new commit counted the earlier commit's preflight as done, so the index was not staged (7053d43: a phase is done only for the commit that ran it). After that `install.sh` exits 0 on the host, also on a second run over the existing install, and the vLLM, web and worker units come up.
  - 03:26–05:00, session on 7053d43 (`gpu_job/prod1/`, sealed replies under `/data/hw1-sealed/prod1/`): preflight, install, start complete; egress — the service user cannot reach a public address, loopback works (the job's own user can: the control); regress_dev 150 / 150 answered by the service, HTTP 200 on all: answer 119, abstain 17, clarify 14; regress_sealed 206 / 206 HTTP 200: answer 170, abstain 30, clarify 6 (counts only; not judged yet); soak 30 min, 2 users, 340 requests, 0 errors, p50 10.9 s, p95 17.3 s, worker RSS 2,772 MiB at start and end, GPU 39,679 MiB at start and end; log — redaction of one request passed (0 files still hold the question, 4 entries, no field left), hash chain 7,792 records and 5 anchors with 0 errors, release verify ok (release id, access levels, pins).
  - 9a path check on the host: the 150 dev replies through the service are byte-identical to the fact route run directly on the engine in the Flow-1 session of the same night (0 of 150 differ). Against the Fact-4 dev baseline (`rag-post/gpu_job/fact4/dev_fix2/answers.jsonl`) 28 replies differ in text and one status changes (mvp3-031 answer → abstain); those 28 texts were judged in Flow-1 step 1 (27 correct or right non-answers, mvp3-031 a refused-though-answerable, 0 factual errors). The difference is between sessions, not between the shell and the engine.
  - drills: failed at the second drill. `systemctl kill -s KILL dexmart-rag-worker@L3.service` killed the worker and systemd restarted it (ready 25 s later, NRestarts 0 → 1), but systemd 255 exited 1 (「Failed to send signal SIGKILL to auxiliary processes: Invalid argument」) and the phase ended; the over-budget drill and the rest did not run, and the first drill's result (vLLM stopped → 503) was not saved. Fixed: `--kill-whom=main` (9681aed).
  - load: `required_met` false, a consequence of the drill: the 1-user step began while the worker was still restarting, and 2,429 requests got HTTP 500 `error_internal` at once (29 ok, p95 9.4 s). The later steps met their requirements: 2 users 39 ok (p95 15.4 s), 4 users 40 ok (p95 29.2 s), 8 users 43 ok and 531 `rejected_busy` (queue depth 4), mixed 1 think + 2 general 72 ok (p95 52.9 s); 0 mix-ups, no user died, RSS flat. Observation for item 6: while the worker restarts the user sees 500 「系統錯誤」 (the record's class is WorkerUnavailable).
  - Next: one full session on the fixed commit (all ten phases on one commit), then the changed 206 replies to `sealed-judge`, the Result, `rag-reviewer`.
- 2026-11-11 item 9, full session on one commit (d0ef4e9, i.e. 9681aed plus documents; 06:13–07:53 Taiwan, host booted 06:11, stopped 08:02, about 1.85 h; `gpu_job/prod1/`, sealed replies `/data/hw1-sealed/prod1/answers.jsonl`). All ten phases complete; `summary.json` has no failed or cut phase.
  - install 4.5 min on the existing install; start 50 s; egress as before (service user blocked from a public address, loopback ok).
  - regress_dev: 150 / 150 answered by the service in this session (the earlier session's answer files were moved aside by hand before the phase began — the job resumes by id across commits, a defect to fix); HTTP 200 on all; answer 119, abstain 17, clarify 14. Every reply is byte-identical to the 7053d43 session and to the direct engine run of the Flow-1 session (0 of 150 differ). Against the Fact-4 dev baseline: 28 texts differ, 149 / 150 answered (mvp3-031 lost, within the ±2 of the regression rule), 0 factual errors (verdicts from the Flow-1 step 1 judging of the same texts).
  - regress_sealed (the 206): 206 / 206 HTTP 200; answer 170, abstain 30, clarify 6 — the same status counts as the baseline. Byte-identical to the 7053d43 session (0 of 206 differ). Against the baseline (`/data/hw1-sealed/fact4/hw1_fix2/answers.jsonl`, 199 / 206, 0 errors): 154 replies equal (verdict kept, Eval-2), 52 changed (50 in text only, 2 in status). Two `sealed-judge` instances judged the 52 independently (`/data/hw1-sealed/prod1/judge_A.jsonl`, `judge_B.jsonl`) and agree on every count: correct 48, partial 2, wrong 1 (q3h2-012), refused although answerable 1 (q6h3-009); one answer gained (q3h1-012); **one factual error, q6h3-037 (`manual_fact`), flagged by both**. Result for the 206: **197 / 206 answered (95.6 %), 1 confirmed factual error (0.49 %)**.
  - **Regression rule: met on dev150, not met on the 206.** The rule (Fact-2) allows the answered count to move within ±2 (199 → 197) but no new confirmed factual error; there is one. What the data says about its origin: it is not the service shell (shell and direct engine give identical replies on dev150 in the same night) and not noise between live sessions (two sessions, 356 replies, all identical); it is the difference between the baseline run, which retrieved and generated in batches (`mvp3_gpu.py`; Fact-2 item 3 traced the retrieval-order part of this difference to fp16 ColBERT scoring), and live serving, one request at a time (claude_2's reading of the evidence; not traced per question — the question text is sealed) — the same request gives another output in 28 of 150 and 52 of 206 questions (C1 saw 37 of 211). So the approved fact numbers describe batch generation, and what a user of the live service gets on the 206 is 197 / 206 with one factual error. The stage does not pass item 9b as written; it goes to `fable-planner` (stuck metric) and the operator (the bar is the operator's).
  - drills (all passed): vLLM stopped → HTTP 503 `error_llm` with the fixed message, `/readyz` 503 while down, ready again 45 s after the start command, next request 200; worker killed → ready 25 s later, NRestarts 0 → 1, next request 200; over budget (a drill release with a 2 s budget) → 504 `error_timeout`, switch to the drill release and back to the session release about 20 s each, next request 200.
  - load (`required_met` true in every step): 1 user 39 requests ok, p50 5.3 s, p95 7.8 s; 2 users 39 ok, p95 15.4 s; 4 users 40 ok, p95 29.1 s; 8 users 40 ok and 532 `rejected_busy` (queue depth 4), 0 internal errors; mixed (1 think + 2 general, 10 min) 71 ok, p95 53.7 s general / 54.6 s think; 0 mix-ups, no user died.
  - soak: 30 min, 2 users, 341 requests ok, 0 errors, p50 10.7 s, p95 17.7 s.
  - log: redaction passed (6 targets, 29 files scanned, 0 still hold the question, no field left); hash chain 10,749 records and 13 anchors, 0 errors; release verify ok.
- 2026-11-11 item 9b, the regression miss: `fable-planner` ruling `reviews/2026-11-11-fable-Prod1-regression.md` — by the rule as written 9b is not met (the 206: 197 / 206, one new confirmed factual error); the cause is outside the Prod-1 shell: the baseline was produced offline in batches (`gpu_fact4.sh`: batch retrieval and `llm1_host.py requests --batch 8`), the service answers one request at a time through `vllm serve` (same revision, seed, temperature, max-model-len); batch baselines were not reproducible across sessions before (DEMO-1, PH-11) while the live service gave 356 of 356 identical replies in two sessions, so 「answers unchanged」 can only be compared live against live. Judged on the two approved numbers alone the live service is at 95.6 % (≥ 95 %) and 0.49 % (≤ 0.5 %): met, with no margin. Not recommended: changing the engine or the serving path to match the batch baseline.
  - Step 1 of the ruling, done (a sealed-capable agent, categories and ids only, `/data/hw1-sealed/prod1/classify_52.jsonl`): of the 52 changed replies 46 cite the same pages as the baseline (3 disjoint, 1 subset, 1 without citations in the baseline, 1 without in the live run); 43 differ in wording only, 5 replace a claim, 1 adds and 1 removes one, 2 change status. So the difference is mostly generation, not retrieval. The factual error q6h3-037: the live reply cites the same page and line as the baseline and states something the quote does not say (`quote_supports_statement_wrong`) — the claim check let it through; not a high-risk question. q3h2-012 (wrong): one of two claims missing, on the page the reply cites; q6h3-009 (answer → abstain): no citation in the live reply, cause not separable from the replies (the reply files had no chunk ids). 47 of the 52 changed questions carry a high-risk mark; two of the three that stopped passing do (q6h3-009, q3h2-012).
  - Step 2 (in progress): the regression reply files get `chunk_ids` and are bound to the commit.
  - For the operator (the bar is the operator's): (1) the live replies as the baseline from now on, or first reproduce the batch numbers; (2) whether Prod-1 may close as 「9b not met, cause outside the shell」 and go to `rag-reviewer` / PASSED; (3) fixes are measured on a new blind set only, the 206 is no longer a score; (4) 1 / 206 is the smallest step — margin needs a larger blind set or a target of 0 errors. The claim-check gap behind q6h3-037 goes to a fact-route item of its own (a general rule, measured on a new blind set).

## Flow-1（單一入口：系統自己決定走哪個流程）— one entry point; the 一般／思考 toggle is removed and a controller picks the flow from evidence (spec 2026-11-10, written by claude_2 (main thread Fable 5.2); operator 2026-11-10 「我之後不想要分一般跟思考 我需要類似agentic去幫我做判斷走哪個流程 目前先用已有的資源來完善整個客服系統 可以重新設計整套流程也沒關係 但我需要達到可以讓企業上線的客服系統」)

Status: challenged by Fable 2026-11-10 (`reviews/2026-11-10-fable-Flow1.md`; verdict: start after changes; wording marked 「Fable 11-10」, pass thresholds / pass rule / sealed-set use untouched). Step 0 (CPU judging of stored replies, Fable 11-10) starts now. Step 1 (measurement) edits no engine file and may run beside Prod-1; its choice rule cannot be applied until the operator decides the no-product scoring (operator item 1). Step 2 (implementation) changes answers; its engine edits start only after Prod-1's release commit for item 9 is fixed, or on a branch; its `deploy/` and page edits wait for Prod-1 step (c) (see item 7).

Facts this spec stands on (fact-finding agent 2026-11-10, read-only; run g2i = `gpu_job/reason1_out/night_2026-11-06c/`, code of 11/5):
- Every approved number (F3 224 / 231 = 97.0 %, 0 confirmed errors; dev150 150 / 150; the 206 199 / 206) was measured on `DemoEngine._ask_fact` alone. `reason.ask_live` ran on dev150 once (g2i); its changed replies were never judged. Fable 11-10 (recount against HW-1 int4, `eval/results/MVP4_dev_hw1_answers.jsonl` holds 5 models × 150 rows, int4 rows only): 43 replies differ by status + claim texts, 57 by reply text. Under `eval/mvp4_score.py` 8 of them are errors without any judging — answers to CLARIFY-gold questions 247, 252, 255, 264, 265, 266, 269 (the inferred-product answers; `reviews/2026-11-05-fable-noproduct.md` found 3 of these name a family entirely different from gold, 1 half) and the business route's answer to the ABSTAIN-gold 271 (warranty → 「請洽業務」, a correct hand-off with `status: "answer"`) — and 1 PASS answer is lost (031, which the Graph-1 Result records as wrong value → abstain). HW-1 int4 itself is answer 120 / abstain 16 / clarify 14, identical to the gold gates. So candidate A's dev150 eligibility is decided by the scoring rule (operator item 1), not by a GPU run.
- Today's entry for 思考 is `reason.route()`: a classifier that sees the question text only (`reason.py:100-120`). On dev150 (150 fact questions) it sent 21 away from the fact route (reasoning 16, selection 5 — the business 1 was right). Fable 11-10 (stored `total_s`): the reasoning route takes 28–57 s on dev150 (median 38.5), 26–75 s on ai_dev (43), 35–96 s on dev_g3 (43), 66–95 s on dev_g4 (69); the fact branch of `ask_live` takes 1.9–17.4 s on dev150 (median 6.3, including the ≈ 1 s classifier call); general mode makes 1 LLM call. No stored run records LLM call counts — 「10–24」 is a code reading (route, subqueries, 3 samples, vote, `_ask_fact`, one entailment call per claim, one principle check per advice, premise check, translation); step 1's wrapper counts `endpoint_llm` calls per question.
- Going the other way costs little: of the reasoning-set questions the classifier sent to the fact route, 48 of 56 judged were correct (ai_dev 9 / 9, dev_g3 17 / 17, dev_g4 22 / 26). Fable 11-10 (recomputed, holds; dev_g4's other 4 are 2 partial, 2 no_answer_bad; the 9 unjudged fact-routed ai_dev rows are 8 no_data (6 abstain, 2 clarify) and 1 mixed, correct by `eval/reason1/score.py`). Caveat: these are the questions the classifier itself labelled fact, the easiest layer of the reasoning sets; the number says a fact label rarely harms, not that the fact route answers scenario questions — the reference run of item 1 measures that.
- Every reasoning or selection request already runs `_ask_fact` first (`reason.py:1254`) and then discards it or uses it as a premise. Fable 11-10: that call runs on the reasoning route's own passages (subquery retrieval plus graph merge, `reason.py:1222-1232`), not on the general-mode retrieval, so it is not the fact route and not 「already paid for」 — candidate B pays the fact route (≈ 6 s, 1 call) on top of the further step on every escalated question.
- The two routes disagree in ways a single product cannot keep: with no product named, general mode (`DemoEngine._ask_fact`, `mvp4.CLARIFY`) asks back while `ask_live` infers the product on both its branches (fact branch `reason.py:1069-1079`, reasoning branch `1185-1203`; Fable 11-10: the disagreement is between the two modes, not between the two routes) (operator 2026-11-05: 「證據指向一個產品就直接答並標明產品」); three clarify wordings and two abstain wordings; reasoning replies skip `mvp4.filter_revisions` and the 手冊不一致 / newer-edition notes (decision 25 is not applied there); claim keys, the `model` field and the advice fields differ by route.
- Open defects on the reasoning route: unrelated manual lines cited when no evidence exists (OMS2 90 kg case), an alarm rule attached to the wrong case (rd-018, g3d-003), reply and claim pages that disagree (g3d-002), torque 0 / 2 at g2i (Guard-1 fixed offline, never run on GPU). dev_g5 has never been run.
- Fable 11-10: a business reply is `status: "answer"` with no claims (`reason.py:1170`), so `mvp4_score.py` scores a correct hand-off to sales on an ABSTAIN-gold question as an error (271). Item 9 gives business its own outcome value.

Design direction (what the measurement must confirm or reject, not yet a decision): evidence first, not question first. The fact route runs for every question because it is cheap, measured and already paid for. A controller then looks at the question together with the fact result and picks the next step from a closed list — finish, selection (spec table), sizing (calculation), diagnosis (graph, cases, reasoning), ask for the product, hand off, business reply — with at most one further step. Rules that need no model stay rules (business words, spec-table parameters, identifier lookup; PROJECT_CONTEXT 「確定解決的問題，不要優先交給 LLM」). Fable 11-10: by the same rule a controller built only from the fact result and the existing lexicons (candidate B0) is the first candidate, and the LLM controller (B) must beat it by more than the tie margin to be chosen; the fact route every candidate starts from is the general-mode `_ask_fact` (the one with the approved numbers), not the `ask_live` fact branch.

### Step 0 — judge what is already stored (Fable 11-10; CPU, no GPU, no engine edit)

0. A Claude judge agent that did not write the code judges, on the existing dev-judge brief with the Eval-2 identical-text rule, the 43 g2i dev150 replies that differ from HW-1 int4 (including all 16 reasoning-routed and 5 selection-routed replies) and reports them under both scorings of operator item 1 (strict `mvp4_score.py`; 11-05 reading). Reason: this is candidate A's dev150 result and the A-vs-reference comparison for free; if A has ≥ 2 confirmed factual errors beyond the labelled 8, A is out and step 1 skips A's dev150 further steps (≈ 15 min of GPU).

### Step 1 — measure the candidates (no engine edit)

1. Candidates, compared side by side (operator 2026-10-25: 「幫我多方比較各種可能」):
   - A. Classifier first: today's `reason.ask_live` for every question (the 思考 path as the only path).
   - B. Evidence first with a controller: fact route, then one LLM call that reads the question, the fact reply and its claims and returns one of the closed list above (JSON enum, temperature 0, thinking off); the next step runs only when it is not 「finish」. Fable 11-10: the prompt, the enum and the few-shot text (if any) are committed in `eval/flow1/` before the GPU session and run as one version; a prompt changed after seeing the matrix is a second step-1 round and B's dev numbers are then reported as 「tuned on dev」. The controller's reason text is stored per question for the confusion table.
   - B0 (Fable 11-10). Evidence first with a rule controller, no LLM: business words (`BUSINESS`) → business; `SELECT_WORD` + `selection_params` → selection; `sizing_inputs` → sizing; the alarm / blink / symptom lexicon `graph1.link` already uses → diagnosis; fact status ≠ answer and a product named or inferred → diagnosis; otherwise finish. Computed offline from the matrix.
   - C. Evidence first, escalate on a non-answer only: the reasoning route runs only when the fact route abstained or asked back and the question names or implies a product. Fable 11-10: on dev150 every one of the 30 fact non-answers is a gold-correct abstain or clarify, so C (and B / B0 when they escalate on a non-answer) is the measurement of the 「ABSTAIN hazard」 — correct non-answers turned into answers by the further step's known defect (unrelated lines cited when no evidence exists).
   - Reference: fact route only (today's 一般).
2. One GPU session produces a matrix from which every candidate is computed offline: for each question the fact reply, the classifier's class, the controller's choice, and — for every question that any candidate would send further — the reasoning or selection reply. Fable 11-10: the further-step set is the union of A's picks (classifier ≠ fact), B's picks (capped at 40; beyond the cap B's remaining picks are recorded as 「not run」 and B is reported with that gap), B0's picks and C's picks; for the 19 no-product questions (dev150's 14 CLARIFY-gold, ai_dev's 5) the fact step is run twice — general mode (asks back) and `ask_live` forced to fact (infers) — so item 8's policy is measured, not assumed. A composed candidate's latency and LLM calls are the sum of its steps (stated as such, not measured end to end); the wrapper counts `endpoint_llm` calls per step. Offline composition is valid because each step is a function of the question alone at temperature 0 (the reasoning route runs its own `_ask_fact`); what it cannot show is the lock and queue behaviour of the live server (Prod-1 9d) and cross-session vLLM drift (C1: 37 / 211 live-vs-batch replies differed), which is why eligibility compares with the fact run of the same session. Eval-only code in `eval/flow1/` drives the engine from outside (wrapping `reason.route`, never editing `reason.py`, `mvp4.py` or `demo/server.py`); the controller prompt lives there too until step 2. Code at the session: master with Guard-1 as merged; the commit is recorded.
3. Sets (all readable; no sealed set in step 1): dev150 (`eval/mvp3_dev.jsonl`), ai_dev 48, dev_g3 30, dev_g4 30, dev_g5 21. Judging: fact replies whose text equals an already judged reply keep the verdict (Eval-2); everything else is judged by a Claude judge agent that did not write the code, on the existing dev-judge brief; a factual error counts only when two independent judgements agree (rule of 2026-11-06). Fable 11-10: 「correct」 on the reasoning sets means the Graph-1 amended rule (correct or partial, no confirmed factual error); dev150 changed replies are scored both ways of operator item 1 and both numbers are reported until the operator decides.
4. Reported per candidate: on dev150 — answered, errors, replies that differ from the fact route and their verdicts, questions sent past the fact route; on the reasoning sets — correct, partial, wrong, factual errors; latency median and p95 and LLM calls per question, split by the path taken; the controller's choices against the set labels as a confusion table. Fable 11-10: also, per candidate, the ABSTAIN hazard — how many gold-ABSTAIN and gold-CLARIFY dev150 questions (and ai_dev no_data) end as answers — and LLM calls per question.
5. The same session also takes the Complete-1 measurement left open on 2026-11-10 (`eval/complete1/diag.md`): the six phrasings on the host with the reranker order, the final context and the raw model output.
6. Session rules: one self-stopping session of ≤ 3.5 h, results fetched by the job, host state checked afterwards. Fable 11-10 (estimate from stored timings: boot + pack + model 30 min; item 5 5 min; fact route 279 × 6 s ≈ 28 min + the 19 twin runs 2 min; classifier 5 min; controller 12 min; A's further steps ≈ 58 reasoning × 47 s + 16 selection ≈ 46 min; B's extra ≤ 40 ≈ 30 min; C's ≈ 45 × 45 s ≈ 34 min; fetch + stop 10 min ≈ 3.4 h, no slack; reasoning p95 96 s, sizing once hit 180 s): order — (1) item 5, (2) fact route + classifier + controller labels for all 279, (3) A's further steps, all sets, (4) B's extra picks, (5) C's picks: dev150 ABSTAIN-gold first, then CLARIFY-gold, then the reasoning sets, (6) B0's extra picks, (7) if time remains, the rest of the reasoning-set questions so any later rule controller can be scored offline without a boot. Hard stop at 3 h 15 min of job time; whatever is cut is listed as 「not run」 in the report.

Choice rule for step 1 (claude_2 decides, then `fable-planner` checks the evidence): a candidate is eligible only when dev150 has no new error and no answered question lost against the fact route; among the eligible, the most correct on the reasoning sets with the fewest factual errors; a tie goes to the lower median latency. If none is eligible the result goes to `fable-planner` as a stuck stage. Fable 11-10: 「the fact route」 here is the general-mode fact run of the same session (so a candidate differs from it only on escalated questions; the ±2 session noise concerns the Fact-2 baseline comparison, which is reported, not used for eligibility); 「error」 follows the scoring the operator picks in operator item 1 — the rule is not applied before that answer; on the reasoning sets a difference of ≤ 2 questions is a tie; B is chosen over B0 only when it is ahead by more than the tie margin (PROJECT_CONTEXT 「確定解決的問題，不要優先交給 LLM」).

### Step 2 — build the chosen flow (written in full after step 1; fixed already)

7. One entry: `engine.ask(question)` picks the flow; `mode` stays only as an evaluation switch that forces a path, and the page loses the toggle. Fable 11-10 (files): the engine side is `demo/server.py` and `reason.py` (branch `flow1` until Prod-1's release commit is fixed); the service side is `deploy/app.py` (Prod-1 item 3: `mode` absent → `general` becomes absent → the controller), `deploy/worker.py` (Prod-1 item 6 budgets are keyed by `mode`; with one entry the budget is 60 s until the controller escalates, then the think budget), the Prod-1 item 5 log record (adds the controller's choice and reason) and `demo/static/index.html` (Prod-1 item 10). Those files are being edited by Prod-1 steps (a)–(b) now, so Flow-1's service-side edits wait for Prod-1 step (c) to be merged (COLLABORATION 「同一批檔案一次只交給一個實作者」). Complete-1's eventual fix also edits `mvp4.py` / `reason.py`: one implementer at a time, sequence decided by the PM when both are ready.
8. One policy when no product is named: the operator's 2026-11-05 rule (infer when the evidence points to one product and say which, ask back with candidates otherwise) on every path.
9. One reply schema and one set of fixed wordings (clarify, abstain / hand-off, business) on every path; the revision filter and the notes of decision 25 apply to every reply that states a manual fact. Fable 11-10: business gets its own outcome value (not `answer`), matching Prod-1 item 5's outcome list, so a hand-off to sales on an ABSTAIN-gold question scores as a correct non-answer; when a further step ran, the reply keeps the fact step's result as a field (what Prod-4 shows first; no second response here). Fable 11-11 (ruling, `reviews/2026-11-11-fable-Flow1-step2.md` 補充裁定): the fixed set is four wordings — `mvp4.CLARIFY`, `mvp4.ABSTAIN`, the sales line (`reason.routing_reply`), and `flow.HANDOFF_LINE` (a hand-off appended to an answered fact reply; `mvp4.ABSTAIN` cannot follow verified facts because it says none were found). A non-answer may be preceded by one sentence that says what is missing (item 10), followed by the fixed wording; the selection route's 「比較不完整；此產品未列入規格表」 is such a sentence and stays, its tail aligned to `mvp4.ABSTAIN` after the GPU run (wording only, no verdict changes). Prod-2's `ticket_offer` must also offer engineering when `flow.next == "handoff"` on an answered reply (outcome stays `answer`).
10. A reply never states more than its evidence: when the further step finds no related evidence it says what is missing and keeps the verified facts, instead of citing unrelated lines (the open think-mode defect).
11. Waiting — moved to Prod-4 (Fable 11-10): returning the verified facts first and the analysis second is a transport / UI change (a second response or SSE stage progress) that edits `deploy/app.py` and the page, both Prod-1 / Prod-4 files; Flow-1 keeps only the data requirement in item 9 (the fact step's result travels in the reply). The need stays real: with one entry every escalated question waits ≈ 40 s with no feedback, and step 1's latency split by path is the number Prod-4 designs against.

Step 2 in full (claude_2, 2026-11-11, after step 1's Result; items 7–11 stand, the items below say how; to be challenged by `fable-planner` before the GPU verification):

12. The flow is candidate B as measured. `flow.py` (new, engine side): `flow.ask(engine, question)` = the fact route (`engine._ask_fact`), then one controller call (the measured prompt, unchanged, now `llm1_prompts/flow/controller.txt`, sha256 `6d3499ba…`; temperature 0, thinking off), then at most one further step through `reason.ask_live(forced=(route, False))` — the same call the matrix measured, without asking the classifier. `DemoEngine.ask(question)` with no mode is the flow; `mode="general"` (fact route alone) and `mode="think"` (classifier first) stay as evaluation switches; any other mode is refused. The step 1 harness reads the controller from `flow.py`, so the measured controller and the shipped one are one piece of code.
13. Fail-safe: a controller call that fails, times out or returns something outside the closed list ends as 「finish」 — the fact route's reply, the approved path. A further step that ends without an answer while the fact route had answered returns the fact reply (item 10: the customer never loses verified facts to a further step). The reply carries `flow = {next, reason}` and, when a further step ran, `fact` (item 9). Fable 11-11: ask_product or handoff chosen while the fact route answered keeps the fact reply (handoff: the hand-off line appended, as business already does); reason: `flow.fixed` as written replaces a verified answer with a fixed wording — the one structural way the flow loses an answer; B hit it on 0 of 279 dev questions, so the sealed set would be the first place it shows. Fable 11-11, after the step 2 dev run (second dev-informed adjustment, reported as such): a further step that ends without an answer changes nothing when the fact route had answered **or asked back** — the fact reply is returned (an ask-back with candidates is the more useful message than a hand-off, and the step added no information); when the fact route abstained and the further step also abstains, the further step's reply stands (it may say what is missing, item 10). On the dev run this rule turns v2's four CLARIFY-gold selection abstains (mvp3-246 / 247 / 257 / 258) and rd-034 back into the fact route's ask-back; it reads no question text and runs no model. Required before the sealed set: a unit test for the three cases, and a CPU replay over the 279 stored rows through `flow.ask(fact=, ctl=)` with the stored further-step reply, asserting the composed replies equal the report's — no GPU re-run.
14. Service side (amends item 7's budget sentence; reason: the worker runs the engine as one synchronous call, so the budget cannot change in the middle without a callback, and a fact-only reply returns in about 7 s whatever the ceiling is): a request without `mode` is `auto`; `auto` has the think budget (240 s); `general` / `think` remain accepted as evaluation switches; the request record adds `flow` (redactable text) and the record schema becomes 3; the page loses the switch and marks a reply that took a further step.
15. No-product policy (item 8) waits for operator item 1. Until it is answered the flow is B as measured: the fact route asks back, inference happens only inside a further step. If the operator picks the 11-05 reading, 「ask_product」 runs the inference path the matrix stored as `think:fact` (`ask_live(forced=("fact", False))`: one named product when the evidence points to one, ask back with candidates otherwise), measured again.
16. One controller revision is allowed in step 2, reported as 「tuned on dev」 and measured against the unchanged prompt in the same session: selection and sizing do not need a product and come before 「ask_product」 (step 1: rd-032, rd-033, rd-034 asked back, rd-036 handed off). No other prompt change; examples stay on the invented product. Fable 11-11 (`reviews/2026-11-11-fable-Flow1-step2.md`): (a) the `alarm_lookup` rule (fact gave no answer, product named, alarm / blink key with a graph row → diagnosis) is the whole of the 11-11 amendment 3; the wider rule (no finish on any 「fact abstained + product named」) is withdrawn: of B's 10 such finishes the stored replies give +1 correct (g5d-017) and +1 wrong answer on an ABSTAIN-gold question (mvp3-294), and item 10's 「say what is missing」 is implemented only as 「keep the fact reply」, which does not stop that; g3d-022 names no product (`named` = [], the fact route missed canopen-zh p9) and belongs to the fact route, not the controller. The rule fires on 1 / 279 (offline `graph1.link` over the 30 named non-answers; 23 named fact answers carry an alarm / blink key, so the non-answer gate is what keeps it rare) and is reported as n = 1, tuned on dev. (b) v2's dev gain is known before the run from stored rows: rd-032, rd-033 (selection step answered), rd-036 (sizing step answered), g5d-017 (graph step answered) — 4 of B's 8; rd-034 and g4d-023 (the selection step itself abstains), g3d-022 (fact retrieval) and g3d-011 (no-product inference, item 15; A / B0 / C / B′ all correct) are not controller matters. The 11-11 target 「8 → ≤ 2」 is restated: controller-attributable refusals 0, total ≤ 4, each remaining id assigned to its layer. (c) v1 vs v2 is decided on dev, before the sealed set: v2 is adopted when it fixes ≥ 3 of its 4 target ids and shows no regression (dev150 hazard 0 / 0 / 0, including the 14 CLARIFY-gold questions under its 「selection also when clarify」 wording; no dev150 answer lost beyond session noise; no new confirmed factual error; the 13 handoff ids unchanged under 「sizing before handoff」); otherwise v1 ships. The sealed set measures the chosen version only; the other version runs as a reference row and is never used to choose (choosing on the holdout would contaminate it). Fable 11-11 decision on the dev run (`gpu_job/flow1s2/`): v2 as measured fails the rule (dev150 strict 145 < 147: four CLARIFY-gold questions sent to selection, which abstained, returning a hand-off instead of the ask-back); v1 as measured passes but fixes none of the targets. The version that goes to the sealed set is **v2 + the item 13 non-answer rule**: dev150 149 / 149, hazard 0 / 0 / 0, scenario ok 124 / 129, targets 4 / 4, controller-attributable refusals 0 (rd-034 and g4d-023 are the selection step, g3d-022 fact retrieval, g3d-011 the no-product policy), confirmed factual errors rd-023 only, composed p95 21.4 s. Its dev numbers are exact by composition and carry the label 「tuned on dev: one prompt revision and one flow rule, both after seeing dev data」. Known sealed-set risk of v2, to be read off the hazard CLARIFY column: 4 of 14 dev CLARIFY-gold lookups phrased without a product were read as selection; on dev the selection step abstained on all four, on the sealed set it may answer one. (d) Fable 11-11 ruling: the added example may name no product (as the prompt's own ask_product example does); it must not be a dev question re-worded. The first version (12 V supply) was rd-032 with the number changed and is rejected; the replacement 「有沒有防護等級達到 IP65 的機種？」 is accepted (0 of the 279 dev questions mention IP65 or 防護等級). The measured v2 is `controller_v2.txt` sha256 `46a91dd9…`, pinned by the job manifest; the run refuses any other.
17. Item 9, wordings and checks on every path: one hand-off wording (the fact route's `mvp4.ABSTAIN`; the reasoning route's shorter 「手冊與案例查無資料，建議轉工程師」 is replaced by it), one ask-back wording, the sales line unchanged; `business` is an outcome of its own in the service record (already so in Prod-1's `outcome`); the revision filter and the decision 25 notes run over every claim a further step adds (today they run only inside the fact route's `mvp4.answer`). Fable 11-11: none of this is implemented on `flow1` yet (`reason.HANDOFF` is still returned; 3 of the 220 stored further-step replies carry it). Before the GPU run, count offline (CPU, no model) how many of the 220 stored further-step replies `mvp4.filter_revisions` would change: > 0 → implement the filter before the run (the verified flow must be the shipped flow); 0 → the filter and the wording unification may follow the run, the changed replies re-judged under the identical-text rule. Fable 11-11 ruling after implementation (fae4859, 652a86e, 8781ac4): 「every claim a further step adds」 is narrowed to the reasoning route; the selection route prints the decision-25 notes but does not run `filter_revisions` — its claims are one per model from the specification table, and the filter's winner test (same newer-edition doc + related text) does not see the model, so it would delete a qualifying model's row for another model's. Of the `NEWER` pairs only `ev-ss` is a spec sheet; the GPU report counts selection replies that cite the older edition of a paired sheet (expected 0–1) so this narrowing is checked on data.
18. Measurement before the sealed set (one GPU session, dev sets only; rewritten by Fable 11-11, reason: the item named no comparison rule, no deciding number and no send-back condition, and `matrix.py --flow` ran the fact route a third time, which hides v1-vs-v2 attribution behind session noise). Run: v1 end to end through `engine.ask(question)` on all 279 (dev150 + the four scenario sets); then v2's controller over v1's fact replies (an eval-only wrapper returns the stored v1 fact reply, so a choice difference is the prompt's alone), its further step only where the choice differs; item 15's alternative when decided; the Complete-1 claim-cap change stays out of this session (out of scope; it edits `mvp4.py` and would confound dev150 — TASKS line 147 says otherwise and is to be reconciled). Expected v2 outcome written down before the run (item 16 (b)). Comparison with step 1's composed B, per question: controller choice same / different; reply text identical → verdict reused (Eval-2), different → judged as in step 1 (two judges for a factual error). Reported: dev150 answered, hazard (ABSTAIN / CLARIFY / no_data turned into answers, sales hand-offs apart), lost ids, confirmed factual errors; scenario ok / correct / refused-though-answerable with ids and layer (controller / selection step / fact retrieval / no-product policy); latency median and p95 by path, v1 measured end to end (step 1 summed); v2's latency is composed and said so (Fable 11-11 ruling on code review round 2): a `flow2` row marked `same_as_flow` takes the v1 row's `wall_s` (same path; the v2 controller call replaces v1's), a row with a different choice takes the v1 reply's `timings.fact_s` + the `flow2` row's `wall_s` (controller + further step) — not 「fact time + wall_s」 for every row, which would undercount v2 wherever v1 already ran a further step; further-step count against step 1's 15; the count of questions whose fact reply text equals step 1's but whose choice differs (controller stability); for v2 also its 4 target ids and whether the 14 CLARIFY-gold and 13 handoff choices held. Send back when any of: a hazard question; dev150 answered < 147 (149 − 2 session noise) or a lost id whose fact reply text did not change; a new confirmed factual error; > 5 % of identical-fact questions with a different choice; further-step count differs from 15 by > 5; controller-attributable refusals > 0 under v2. After a send-back the direction of the 11-11 check holds: B0's rules first (business / selection / sizing by rule, the LLM controller for the rest), measured again. Reporting: v2's dev numbers are 「tuned on dev; 4 target ids known beforehand; one rule with n = 1」 — dev is the no-regression evidence, the sealed set is the gain evidence. Then the stage's pass measurement on the fresh sealed set as written below.


Pass for the stage (measured after step 2 on a fresh sealed set written by an independent Claude agent that sees only manuals and the brief, fact and scenario questions mixed, n ≥ 200, judged by two `sealed-judge` instances):
- fact questions: the approved numbers, unchanged — answered ≥ 95 %, factual errors ≤ 0.5 % (two judgements agree), high-risk errors 0;
- regression: dev150 and the 206 under the Fact-2 rule; (Fable 11-10, not a change: with item 8 as written, the 206's CLARIFY questions — ≈ 3 % by the Fact-2 category mix, counts only — become errors under the current sealed-judge fact rubric, so this line and item 8 cannot both hold unless operator item 1 is decided the 11-05 way and the rubric is amended by the operator; the fact-question line above is the Fact-2 wording, whose 0.5 % resolution assumed ≥ 200 fact questions — operator item 2.)
- scenario questions: operator item below;
- `rag-reviewer` passes; the operator says PASSED.

Operator items:
- the scenario-question threshold on the new sealed set. claude_2 proposes: correct or partly correct with no factual error ≥ 85 % (the number approved for the Graph sealed set on 2026-11-05), factual errors 0 after two judgements. Not needed for step 1.
- **Operator item 1 (Fable 11-10, decided before the step 1 choice, not told afterwards):** dev150 marks 14 no-product questions as CLARIFY (not 6–7); g2i's `ask_live` answered 7 of them with an inferred family (3 with a family entirely different from gold, 1 half, per `reviews/2026-11-05-fable-noproduct.md`). The 2026-11-05 decision (TASKS 151 / 168, Graph-1 item 5 amendment, Graph-2 Result) approved the **behaviour** — a labelled guess the customer can correct, ≥ 4 families → ask back — inside the Graph / think path and the Graph sealed-set rule. Scoring such a reply as 「answered」 on dev150 and the 206 changes how `eval/mvp4_score.py` and the sealed-judge fact rubric count an answer to a CLARIFY question, which is the basis of the approved 150 / 150 and of the Fact-2 regression rule (part of every pass since Fact-2) — a pass-rule change, so the operator decides. Options: (a) 11-05 reading — a reply that names the inferred family and is correct for it counts as answered on all sets (then candidates A / B / B0 with inference can be eligible, and the 206 regression rubric is amended the same way); (b) current rule — an answer to a CLARIFY question is an error (then item 8 is rewritten: the fact path keeps asking back, inference stays on the reasoning route only, and the 7 g2i replies count as errors). Step 1 reports both until this is answered.
- Fable 11-10, operator item 2: the mixed sealed set needs ≥ 200 **fact** questions for the 0.5 % resolution (Fact-2 practice; 1 error in 140 is 0.71 %), plus the scenario questions — or the operator accepts that one confirmed error fails the stage.
- Fable 11-10, operator item 3 (optional): add `eval/reason1/sheet_dev.jsonl` (24 colleague questions, dev-only, the wording closest to real customers; claude_2 may read it, Fable may not) to the step 1 sets at the lowest priority (≈ 20 min when time remains).

Out of scope: multi-turn memory beyond the existing one follow-up; new data (repair records) and new models; a planner that chains more than one further step; Graph-R d; tickets and routing contacts (Prod-2); SSE (Prod-4); changing the fact route's retrieval or claim check; the Complete-1 fix (its own spec after item 5's measurement).

### Result

- 2026-11-10 step 0 (CPU; two independent judges, Opus high, `eval/flow1/step0/judge_A.jsonl`, `judge_B.jsonl`, brief `JUDGE_BRIEF.md`). Candidate A on dev150 = the stored g2i run (code of 11/5). 53 rows judged by each (43 that differ from the HW-1 int4 reference in status or claims, plus the 10 reasoning / selection rows that do not); 97 keep the reference verdict.

  | scoring | answered | errors |
  |---|---|---|
  | reference (fact route) | 150 / 150 | 0 |
  | strict (`mvp4_score.py`), judge A / B | 140 / 141 | 9 / 8 |
  | 2026-11-05 reading, judge A / B | 147 / 148 | 2 / 1 |

  - Both judges: the 7 inferred-product answers to CLARIFY questions (mvp3-247, -252, -255, -264, -265, -266, -269) are correct for the product they name; the named product differs from the gold product in 252, 264, 265 (half in 247). mvp3-031 loses its answer under both scorings (abstains on a PASS question). mvp3-271 is a correct hand-off to sales that fails only because a business reply is stored as `status: "answer"` (item 9 gives it its own status).
  - Factual error beyond the labelled 8: judge A 1 (mvp3-127, reasoning route: an extra line gives 「encoder not connected」 to alarm 12 from the misprint on bvp-ss-en p6; bvp-ss-zh p6 and bvp-com-en p46 say alarm 13; the reply carries the 手冊不一致 note), judge B 0 (faithful to the page, off-topic). One judgement only → 「待確認」 under the 2026-11-06 rule, not a confirmed error. Confirmed factual errors beyond the labelled 8: 0, so A is not removed by step 0's 「≥ 2」 rule and its dev150 further steps stay in the matrix.
  - Open between the judges, not affecting the counts: mvp3-020 / -019 cite canopen-zh p87 (the OMSX table) for a value that is also on the BVP table p76.
  - Process note: both judges used the shared scratchpad; judge B read part of judge A's input dump (inputs only, no verdicts) before moving to a private folder. Later judge briefs give each judge its own folder.
  - What this means for the choice: A loses one answered question (031) under either scoring, and adds 16 reasoning-route replies of 28–57 s on fact questions. Whether its 7 inferred-product answers count for or against it is operator item 1.
- 2026-11-10 step 1 harness (no GPU run yet; nothing below is a measurement). Code: `eval/flow1/{matrix.py,controller.py,controller_b.txt,compose.py,dryrun.py,test_flow1.py,test_job.py}`, `gpu_flow1.sh`, `flow1_launch.sh`, `flow1_watch.sh`. Developers: Fable high (the first stalled for 100 minutes after four files and was replaced; the second finished and did the fix round).
  - Candidate B is one version, committed before any session: `controller_b.txt` sha256 `6d3499ba…`, examples on an invented product (ZX-100); `rag-reviewer` found 0 hits of its example sentences in the five dev files. It was not changed by the fix round.
  - Reviews: `rag-reviewer` `reviews/2026-11-10-Flow1-step1.md` 有條件通過 (2 🟡); code review `reviews/2026-11-10-Flow1-step1-code.md` 需要修改 (5 🟡, 2 🟢, no 🔴; none of the Prod-1 job defects repeated). Fix round, nine items, each with a test that fails when the fix is reverted: a half-written last JSONL line no longer breaks resume / summary / composer; one failing Complete-1 question no longer ends the session; the vLLM wait is bounded by the absolute end time and the job checks its own vLLM process; 「the LLM is dead」 counts only steps whose every request failed on a connection error and is confirmed by one `/v1/models` probe, with the reason in the summary; the tables state answered / run / n and a not-run column per candidate; B0's and C's host choices are stored and used by the composer; B's unparseable replies are counted; Complete-1 takes chunk ids from the hits (three groups of chunks have identical text); Taiwan time is computed with a fixed offset, not tzdata.
  - Verified by claude_2 after the fix round: 48 tests pass; the real-engine dry run (CPU, stub LLM, 10 questions) writes 41 rows, resumes without rewriting, adds 0 on a third run, and writes the six Complete-1 files with a 50-entry reranker pool; engine files have no diff.
  - claude_2 decisions: the twin fact runs cover the 28 questions for which `ask_live` infers a product (item 2 says 19 — an undercount; about one minute more); the hand-off wording used when composing B offline stays as it is until step 2; a step whose every LLM request was refused but for which the engine still returned a fallback is kept as a row marked `llm_unreachable`, counts toward the cut and is redone on a resume (the developer's choice, accepted: otherwise an outage leaves wrong 「fact」 classifier rows as results).
  - Session plan: about 3 h 15 min, start by 18:00 Taiwan time, `bash flow1_launch.sh 21:15 195 mvp3_gpu.py demo_switch.py`; cut order phase 7, then 6, then the tail of 5. Unverified until the host: service name, venv paths, that the instance stops on shutdown.
- 2026-11-11 step 1 measured (GPU session 00:00–02:49 Taiwan, commit d4bb00b, self-stopped, host `stopped` 02:57; about 3.0 h). 279 questions, 1,057 matrix rows, every planned further step run (phases 3–7: 73 / 1 / 39 / 11 / 68), nothing cut, 0 LLM failures, 0 unreadable controller replies. Files: `gpu_job/flow1/out/` (matrix, summary, provenance), `gpu_job/flow1/composed/` (`tables.md`: the tables that need no judge), `gpu_job/flow1/judge/` (verdicts, `scored_final.json`).
  - Judging: 398 distinct replies; 122 dev150 replies equal the judged Fact-4 baseline text (Eval-2). The other 276 were judged by three Opus judges (one each per part, brief `docs/briefs/2026-11-11/flow1_step1_judge.md`, candidate names removed). A second Opus judge re-judged 101 rows blind: every first-judged row of a question that has a row with a factual-error flag, a wrong or refused-though-answerable verdict, a strict-scoring failure, rows whose verdicts fall in different classes, or mvp3-127 (76 rows), plus 25 random rows of the rest. Merge rule: the verdict is the first judge's; the second judgement only confirms factual errors (an error counts when both flag it). The two give the same verdict word in 92 of 101 rows; with correct, partial and a right non-answer taken as one class (the 「ok」 column) they agree in 99 of 101; the two that differ (g3d-011, rd-037: is asking for the product acceptable there) change no candidate's eligibility. 175 of the 276 rows have one judge only; four rows of questions whose verdicts differ between candidates were not in the second judge's part (mvp3-242 / 257 / 260 from the B′ variant, mvp3-274 B's sales hand-off).
  - Result table (dev150: 150 questions; scenario sets: ai_dev 48 + dev_g3 30 + dev_g4 30 + dev_g5 21 = 129; 「ok」 = correct, partial or a right non-answer, with no confirmed factual error; latency is the sum of the steps):

    | candidate | dev150 strict | dev150 11-05 reading | dev150 questions sent past the fact route | gold non-answers turned into answers (ABSTAIN / CLARIFY / no_data) | scenario ok | scenario correct | wrong | refused although answerable | confirmed factual errors | median s | p95 s |
    |---|---|---|---|---|---|---|---|---|---|---|---|
    | reference (fact only) | 149 | 149 | 0 | 0 / 0 / 0 | 116 | 90 | 0 | 12 | rd-023 | 6.1 | 11.6 |
    | A classifier first | 141 | 149 | 22 | 0 / 8 / 0 | 123 | 104 | 1 | 3 | rd-023, g3d-003 | 7.3 | 53.6 |
    | B0 rule controller | 137 | 146 | 34 | 3 / 9 / 1 | 123 | 103 | 1 | 3 | rd-023, g3d-003 | 7.5 | 55.4 |
    | B LLM controller | 149 | 149 | 0 | 0 / 0 / 0 | 120 | 96 | 0 | 8 | rd-023 | 7.1 | 15.3 |
    | C escalate on non-answer | 137 | 146 | 24 | 3 / 9 / 1 | 123 | 98 | 1 | 4 | rd-023 | 7.2 | 42.8 |

  - dev150: the fact route of this session answered 149 (mvp3-031 abstained this session; the Fact-4 baseline answered it — session noise, the same question step 0 saw). No candidate loses an answered question against it. B changes two replies only (two ABSTAIN-gold sales questions become a sales hand-off). A answers 8 of the 14 no-product questions with an inferred product — each judged right for the product it names by both judges, a strict failure, a pass in the 11-05 reading. B0 and C answer three ABSTAIN-gold questions with unrelated manual lines (mvp3-275, mvp3-294 wrong; mvp3-283 an 「answer」 with no content): the known defect of the further step, now measured.
  - Factual errors (two judges agree): rd-023 in every candidate including the fact route (「02-01 is the limit of alarm 12」; the manual only says 02-01 caps the commanded speed) — a fact-path defect on a scenario question, not a routing matter; g3d-003 in A and B0 (the advice line applies the alarm-8 EEP rule to alarm 13). One judge only: g5d-020 in A / B0 / C (「alarm 13 cannot be cleared with ALM-RST」 without its condition) — 待確認, not counted.
  - Where B stays behind A on the scenario sets (8 refused although answerable; corrected 2026-11-11 after the `fable-planner` check): four no-product questions that B asks back although the answer is the same for every family or is a comparison across models (rd-032, rd-033, rd-034, g3d-011 — the two judges split on g3d-011), one sizing question handed off (rd-036), two fact abstains with the product named where the controller chose finish (g3d-022, g5d-017), and one where the selection step itself abstains (g4d-023). Offline variant B′ (B, but a no-product question takes the stored `ask_live` fact reply that infers the product; tuned on dev, 4 extra rows judged): dev150 strict 141 / 11-05 149, scenario ok 120, correct 98 — it moves two questions to correct and leaves the cross-model selection questions unanswered, so the gap is the controller's order (selection before 「ask the product」), not only the inference policy.
  - Eligibility (dev150: no new error, no answer lost against the same session's fact route): B under both scorings; A only under the 11-05 reading; B0 and C under neither (they turn correct non-answers into wrong answers).
  - claude_2's choice (to be checked by `fable-planner`; under the strict scoring B is the only eligible candidate, so the choice does not wait for operator item 1): **B**. Under the 11-05 reading A is 3 questions ahead on the scenario sets (above the tie margin of 2) but carries one more confirmed factual error, sends 22 dev150 fact questions past the fact route (16 through the reasoning route, median 38.7 s, longest 107 s; 6 through selection, about 5 s), and has a p95 of 54 s against 15 s; the project's bar is zero factual errors, and B's gap is a policy that step 2 changes. Step 2 therefore builds B and closes the gap with: a no-product policy decided by the operator (item 1), selection and sizing reachable without a product, and the same checks on the further step's advice lines as on claims.
  - Complete-1 on the host (same session, `gpu_job/flow1/out/complete1/`): the incomplete enumeration is the 4-claim cap (claude_2's reading of the three Q1 files: target chunk ranked 1–2 in the final context, raw output exactly 4 claims; the `fable-planner` check confirmed the claim counts only — 4 claims in 5 of the 6 files, 3 in q2a); the bilingual-citation miss did not reproduce.
  - `fable-planner` check 2026-11-11 (`reviews/2026-11-11-fable-Flow1-step1-choice.md`): all 12 columns of the table reproduce from the files; **B stands under both scorings**. Under the 11-05 reading the rule is ambiguous (A more correct, B fewer confirmed errors); Fable decides by the errors first. A's 3-question lead rests on one disputed verdict (g3d-011: with the second judge's verdict it is a tie and B is faster). The check found four wrong statements in this Result (agreement rate, two of B's eight ids, the random-sample wording, the 22-question split), corrected above. Weakness recorded: the strict scoring counts a sales hand-off on an ABSTAIN-gold question (mvp3-271, mvp3-274) as a pass, an extension of decision 23.2 that `mvp4_score.py` read literally would fail — B's strict eligibility rests on it (operator item below).
  - Spec amendments by Fable 2026-11-11 (no threshold touched): (1) choice rule — when 「most correct」 and 「fewest confirmed factual errors」 disagree, compare confirmed factual errors first, then correct, then median latency; (2) step 1 item 3 — when two judges differ, the Result lists the ids and the merge rule used; (3) step 2 item 10 — the controller must not choose finish on 「fact route abstained and a product is named」 (g3d-022, g5d-017), on condition that item 10's 「say what is missing」 is in effect, because the same rule without it produced B0's wrong answers (mvp3-275, mvp3-294). (Fable 11-11, step 2 check: withdrawn and narrowed to the `alarm_lookup` rule — item 16 (a); g3d-022 names no product, `named` = [], so it was never in this set.) Step 2 target set by Fable: B's refused-though-answerable from 8 to ≤ 2, hazard still 0 / 0 / 0, no dev150 answer lost, no new confirmed factual error; if B still has ≥ 5 or any hazard appears, put B0's rules first (business / selection / sizing by rule, the LLM controller for the rest) and measure again.
  - Operator items added by the check: whether a sales hand-off on an ABSTAIN-gold question is a correct non-answer (step 1 counts it so); rd-023 (the fact route states an inference as a fact — in every candidate) is outside Flow-1's scope: fix inside step 2 or as its own small item (Fable suggests its own item, measured offline on dev150).
- 2026-11-11 step 2, before the GPU verification (branch `flow1`; nothing below is a measurement of the flow):
  - Code: `flow.py` and `test_flow.py` (core, written by the main thread, then reviewed), `reason.ask_live(forced=)`, `DemoEngine.ask`; service side and page by an Opus developer (`a838dc7`); controller v2 and the `alarm_lookup` rule (main thread); the pre-run changes Fable required — `flow.fixed` keeps an answered fact reply, `flow.choose`, the measurement runs the fact route once (Opus developer, `34aad89`). Code review `reviews/2026-11-11-Flow1-step2-code.md`: three blocking findings (a controller or further-step exception could lose the fact reply; `DEXRAG_REASON` precedence; tests of the old default), all fixed. Spec challenge `reviews/2026-11-11-fable-Flow1-step2.md`: change three things first, done or in progress (item 17 in progress).
  - Recomposition check: with the changed `flow.fixed` the step 1 composer gives the same 1,395 candidate replies as before (0 differ) — the case 「fact answered and the controller says ask_product / handoff」 did not occur in the 279 questions.
  - Item 17 count (offline, the 220 stored further-step replies, 884 manual claims): the revision filter would drop a claim in 1 reply (g4d-011: the older bvp-com-zh 「最多 32 筆」 beside the newer English 「up to 16」); a decision-25 note is missing from the reply text in about 8 replies. More than 0, so the filter and the notes go in before the run.
  - Expected dev result of v2, written before the run (from stored rows, so the run measures v2's regressions, not its gains): of B's 8 「refused although answerable」 v2 should fix rd-032, rd-033 (selection without a product), rd-036 (sizing before hand-off) and g5d-017 (the alarm rule) — 4; rd-034 and g4d-023 are the selection step itself, g3d-022 is fact retrieval (no product named, the fact route missed canopen-zh p9), g3d-011 is the no-product policy (operator item 1). v2's dev numbers are 「tuned on dev; 4 target questions known beforehand; one rule with n = 1」: evidence of no regression only; the gain is for the sealed set to show.
- 2026-11-11 step 2, GPU verification on the dev sets (item 18; session 05:11–06:02 Taiwan, commit 3cb3aeb on `flow1`, engine = that commit unpacked beside the job, host stopped 06:11, about 1.0 h). 279 questions × 2 controller versions = 558 rows, nothing cut, 0 LLM failures. Files: `gpu_job/flow1s2/out/`, report `gpu_job/flow1s2/report/` (`eval/flow1/step2_report.py`), judges `gpu_job/flow1s2/judge/J1.jsonl`, `J2.jsonl` (two Opus judges, blind, all 9 distinct replies without a step 1 verdict; the same verdict on all 9, 0 factual errors). A reply whose text equals a judged step 1 reply keeps that verdict (Eval-2).
  - v1 (the measured controller, through `engine.ask` end to end): the fact reply text equals step 1's in 279 / 279; the controller's choice equals step 1's B in 279 / 279; 15 further steps (step 1: 15); the reply text equals step 1's composed B in 275 (the other four — rd-005, rd-019, rd-020, rd-029 — carry item 17's notes or wording and were judged again: 3 correct, 1 partial, as before). dev150: answer 119, abstain 15, clarify 14, business 2; strict 149 / 11-05 149; no answer lost against this session's fact route; hazard 0 / 16 ABSTAIN (+2 sales hand-offs), 0 / 14 CLARIFY, 0 / 8 no_data. Scenario sets: ok 120 / 129 (correct 96, partial 9, right non-answer 16, refused although answerable 8 — the same eight ids as step 1, wrong 0). Confirmed factual errors: rd-023 (the fact route's, as in step 1). Latency, measured end to end: median 7.06 s, p95 15.07 s; by path — finish 222 questions median 7.5 s (p95 12.8), ask_product 23 at 0.9 s, handoff 13 at 3.1 s, business 6 at 4.7 s, selection 4 at 12.6 s, sizing 1 at 28.8 s, diagnosis 10 at median 61.3 s (p95 87.8). So the offline composition of step 1 and the shipped entry are the same thing on these 279 questions.
  - v2 as measured (tuned on dev; four target questions known beforehand; one rule with n = 1): 14 choices change. The four targets are fixed (rd-032, rd-033 by selection without a product, rd-036 by sizing before hand-off, g5d-017 by the alarm rule — all correct); scenario ok 124 / 129, refused although answerable rd-034, g3d-011, g3d-022, g4d-023. Regression: four dev150 CLARIFY-gold questions (mvp3-246, 247, 257, 258) are read as selection, the selection step gives no answer, and the reply is the hand-off wording instead of the ask-back (both judges: refused although answerable; strict fail) — dev150 strict 145. No hazard answer, no answer lost, no new factual error. The other changes do not change a verdict (mvp3-287 / 289 finish → handoff with the same text; rd-027 / 028 selection → finish, the fact reply, correct in step 1; g5d-021 ask_product → finish, the same ask-back). Latency, composed: median 7.18 s, p95 21.4 s; 22 further steps.
  - Decision under item 18 (`fable-planner`, 「裁定三」 in `reviews/2026-11-11-fable-Flow1-step2.md`): as measured, v1 (v2's dev150 145 is below 147 and the four ask-backs lost are a real regression). Admissible for the sealed set: v2 with one flow rule — a further step that gives no answer returns the fact route's reply when that was an answer or an ask-back, and its own reply when the fact route had abstained (item 13, amended). Computed from the stored rows: dev150 strict 149 / 11-05 149, hazard 0 / 0 / 0, scenario ok 124 / 129. To be labelled 「tuned on dev — one prompt revision and one flow rule, both after seeing dev data」; conditions before it is used: unit tests of the three cases and a CPU replay of the 279 rows through the real `flow.ask` (in progress). v1 runs on the sealed set as a reference row only. Risk to watch on the sealed set: 4 of 14 dev CLARIFY questions are read as selection by v2 — on dev the selection step answered none of them.
- 2026-11-23 sealed set, blind (the stage's pass measurement on the old corpus — the manuals before the 2026-11-22 update; recorded now as the baseline before the corpus moves to `驅動器手冊2/`). Session 2026-11-11 08:04–08:57 Taiwan, commit 2527c31 (`flow1`), 365 questions (fact `/data/mvp10-sealed/mvp10_holdout.jsonl` 250 + scenario `/data/flow1-sealed/scenario/questions.jsonl` 115) × chosen version (v2 + the item 13 rule) and reference (v1) = 730 rows, nothing cut, 0 LLM failures. Judged by four `sealed-judge` instances (A and B, blind to each other; brief `docs/briefs/2026-11-11/flow1_sealed_judge.md`; files under `/data/flow1-sealed/run/judge/`, sealed). Report (counts and ids only): `gpu_job/flow1s3/report/report.{md,json}` in the master work tree, by `eval/flow1/step2_report.py --sealed --verdicts A_all.jsonl B_all.jsonl --reference-verdicts A_reference.jsonl B_reference.jsonl` (`A_all` = `A_fact` + `A_scenario` concatenated, the same for B, because the script takes one file per judge; merge rule: judge A's verdict, a factual error confirmed only when both flag it). Judge B's scenario counts come from the same script with B's file first (not kept). No one in the main thread read questions or replies.
  - Fact questions 250 (chosen): verdicts correct 186, partial 2, wrong 1 (q10h16-092, ABSTAIN-gold, answered), right non-answer 48, refused although answerable 13; identical with B first. Correct + partial + right non-answer = 236 / 250 = 94.4 %. **Answered under the Fact-2 rule (`answered()` in the script, `eval/mvp4_score.py` on the outcome) = 235 / 250 = 94.0 %**: the one ABSTAIN-gold question that got an ask-back is a right non-answer to the judges but not under Fact-2. Factual errors confirmed 0, one judge only 0; high-risk errors 0.
  - Scenario questions 115 (chosen): judge A correct 41, partial 9, wrong 10, right non-answer 48, refused although answerable 7 (correct + partial + right non-answer 98); judge B correct 36, partial 15, wrong 9, right non-answer 48, refused although answerable 7 (99). The script does not compute 「ok」 (correct, partial or right non-answer, with no confirmed factual error); f1s-b-016 is inside the 98 / 99 (every alarm verdict is correct or partial), so ok ≤ 97 (A) / ≤ 98 (B); TASKS 11-11 records exactly 97 / 98 (84.3 % / 85.2 %), read from the verdict files, not reproduced here. Confirmed factual errors (both judges) 3: f1s-a-003, f1s-b-016, f1s-b-046; one judge only (A), not counted: f1s-a-004, f1s-a-014, f1s-a-015. By type, judge A / B correct + partial: selection 4 / 6 of 15, sizing 3 / 3 of 5, alarm 20 / 20, reasoning 18 / 17 of 20; right non-answers: clarify 15 / 15, handoff 10 / 10, business 7 / 7 of 10 (+ 3 correct or partial), no_data 16 / 16 of 20 (answered: f1s-b-046, -048, -056).
  - Reference (v1) on the 9 replies that differ from the chosen version: both judges the same — correct 2, right non-answer 1, wrong 2, refused although answerable 4; ok 3 / 9, factual errors 0.
  - Latency, chosen, end to end: median 5.63 s, p95 13.17 s (finish 6.34 / 10.84; diagnosis n 9, 47.21 / 74.98; sizing n 4, 29.02 / 30.01).
  - Against the pass rule: fact questions answered ≥ 95 % — **not met** (94.0 % under Fact-2; 94.4 % counting the ask-back); factual errors 0 / 250 and high-risk 0 — met. Scenario threshold: not approved by the operator yet (claude_2's proposal: ok ≥ 85 %, factual errors 0); under the proposal not met (3 confirmed factual errors; ok 84.3 % A / 85.2 % B). Weakest type: selection. Regression line (dev150, the 206) not part of this session.

## Prod-2（工單與回饋：答不了的問題有人接、答錯的有人改）— tickets, hand-off and feedback on the Prod-1 service (spec 2026-11-10, written by claude_2 (main thread Fable 5.2) under the operator's 2026-11-10 productization instruction and the 2026-11-07 handover; basis: operator 2026-11-04 「加工單…系統內清單＋寄信給工程部…答案之後回饋知識庫」, recorded in Prod-1's Basis)

Status: challenged by Fable 2026-11-10 (`reviews/2026-11-10-fable-Prod2.md`; verdict: start after changes; wording marked 「Fable 11-10」, pass rule untouched). No engine file is edited. Work starts after Prod-1's release commit for its GPU session is fixed (the session uses a commit, so later `deploy/` changes do not disturb it). Fable 11-10: Flow-1 step 2 will edit `deploy/app.py`, `deploy/worker.py` and `demo/static/index.html` after its judging and operator item 1; Prod-2 edits the same files first, so its web changes stay in a new module (`deploy/tickets.py`, mounted from `create_app`) plus the smallest hooks in `app.py`, and in one self-contained block of `index.html` — one implementer at a time on `deploy/` (COLLABORATION rule).

Why this stage: today a reply that says 「轉給工程部」 or 「請洽業務窗口」 ends in text. Nobody is told, nothing is tracked, and the staff member has to chase it by hand. A wrong or incomplete answer has no route back either. An internal service that staff rely on needs both loops closed.

Scope note on routing: which questions go to sales or to an engineer is decided by the engine, and the single entry of Flow-1 owns that decision (its controller has 「business」 and 「handoff」). Prod-2 does not add routing rules. It acts on the outcome the engine already reports and on what the user clicks.

Fable 11-10, facts the items stand on (read-only, file:line): general mode (the Prod-1 default) yields only `answer` / `clarify` / `abstain` (`mvp4.py:42-44`, `ABSTAIN` = 「手冊裡沒有找到這個問題的答案，建議轉給工程部確認。」); `business` (`status: "answer"`, `route: "business"`, `reason.py:1170`, 「價格、交期與保固請洽業務窗口確認。」) and the hand-off wording `HANDOFF` (`reason.py:21`, `96`, status `abstain`) appear on think mode only. The Prod-1 record already normalises these into one `outcome` field (`app.py:406-408`: `business` when `route == "business"`, else the status). The page served at `/` on t48 is `demo/static/index.html` (`app.py:513-515`); `/history`, `/admin`, `/rd` are Jinja pages (`app.py:61-89`). The t48 record carries `chunk_ids`, not `hits` (`app.py:479`); `Index.hits` reads `hits` (`app.py:144`), so on t48 `/api/feedback` rejects every `cited_wrong` (`app.py:572-574`) and errata candidates get no ids (`app.py:580`, `docgap.py:320`). `ROLES` is a tuple (`auth.py:26`); `deploy.auth` has `add` and `set-level` only, and only level changes are audited (`auth.py:97-110`, `219-243`). The nftables rule matches `skuid dexrag` only (`install.sh:225-234`). Redaction is by `request_id` over `REDACTABLE` fields (`logstore.py:40-42`, `712-713`); `redact.request_ids_of` collects ids by `user.username` (`redact.py:29-35`). The discover suite drives the service with `FakeEngine` (`deploy/tests/test_t48.py:36`); only `deploy/tests/engine_t48.py` loads the engine.

Items:
1. Ticket. A ticket is created (a) by the user from any reply — one click, with a category and an optional note; (b) automatically offered, not automatically created, when the reply's outcome is abstain / hand-off or business: the page shows 「建立工單」 beside the fixed wording. One ticket per `request_id`. Fields: id, created time, asker, `request_id` (the link to the logged question, reply, claims and `chunk_ids`), category (engineering / sales / wrong answer / missing in manual), status (open → answered → closed; reopened allowed), handler, the handler's answer text, times of each change. Fable 11-10 (so 1(b) survives Flow-1 step 2 without rework): the page does not read `status` or `route` values; `handle_t48` adds one field to the `/api/ask` response, `ticket_offer` = `engineering` | `sales` | `null`, computed from the record's `outcome` in one function next to `outcome()` (`app.py:406`) — today `abstain` → `engineering`, `business` → `sales`, everything else `null`; when Flow-1 step 2 renames or adds outcome values (its item 9) it updates that one function. `ticket_offer` is added to the equivalence test's allowed extra keys (`test_t48.py:32` `ADDED`). Business is unreachable in general mode today, so the CPU tests cover it with `FakeEngine` and the walkthrough on the installed service covers abstain only. Ticket ids are human-readable and sequential (`T-YYYYMMDD-NNN`, derived from the day's events under the store lock) — they are spoken on the phone and printed in mail, and a uuid there is a permanent nuisance. Status is derived from the last state event; event types: `created`, `answered`, `closed`, `reopened`, `recategorized` (a handler moves a misfiled ticket to another queue — without it misfiled tickets rot), `viewed` (audit, item 4). The asker may close and reopen their own ticket; a handler of the category's role answers, closes and recategorizes; admin may do all. The Deploy-1 feedback category vocabulary (`app.py:34`) is reused where it fits: a 「wrong answer」 ticket created from 👎 carries the feedback category it came with (`wrong_fact`, or `bad_citation` from 「引用有誤」); 「missing in manual」 ↔ `not_in_docs`.
2. Storage. Ticket changes are appended as events in the existing hash-chained log (so they are tamper-evident and anchored like requests); the current state of a ticket is derived from its events. No second database. Fable 11-10 (what makes this true): every event carries the question's `request_id` (so `logstore.redact` by request id covers it), `user` = the asker (the owner, as `Index.add` and `redact.request_ids_of` read it) and `actor` = who made the change (a handler's own person-redaction then does not sweep the asker's question); the ticket text fields are `ticket_note` and `ticket_answer`, added to `logstore.REDACTABLE` and `redact.FIELDS`; events are written only by the web process through `store.append` (the single writer) and refuse with 503 while `store.accepting` is false (a day closure, as `handle_t48` does, `app.py:419`); 「one ticket per request」 is checked and appended under one lock (test: two simultaneous creates → one ticket). `Index` (`app.py:131-153`) gains the ticket kinds and is rebuilt from the logs at start as today. The existing readers filter by `kind` (`docgap`, `curate`, `metrics`, `verify`), so ticket events do not reach them; one test feeds a log with ticket events to each.
3. Pages, in the existing page style: 「我的工單」 for the asker (own tickets, status, the handler's answer); a queue for handlers (role `rd` for engineering, wrong answer and missing in manual; a new role `sales` for sales) showing the question, the system's reply, the cited evidence and the note, with answer and close actions. Counts of open tickets on the page header for handlers. Fable 11-10: 「existing page style」 means the Jinja pages (`/history`, `app.py:85`) for 「我的工單」, the queue and the ticket detail — no redesign (Prod-4); the DEMO page changes in two places only: a feedback / ticket bar under each assistant bubble (`appendAssistant`, `index.html:737-746`) and a link with the open count in the top bar (`index.html:293-302`), the count fetched on page load and after each ask (no polling). `sales` is added to `ROLES` (`auth.py:26`); `deploy.auth` gains `set-role` with the same two-admin rule and `audit_append` record as `set_level` (`auth.py:97-110`, kind `user_role_change`) — a handler role is an access grant and must be auditable; today a role can only be set at account creation.
4. Access. An asker sees only their own tickets; a handler sees the categories of their role; admin sees all. The L3 rule of Prod-1 applies. Every view of a ticket by someone other than the asker is an audit event. Fable 11-10: 「the L3 rule」 = the ticket text is L3 content, so a handler or admin below L3 is refused like `handle_t48` refuses (`app.py:451`); the audit event is one record per ticket detail view and one per queue page load listing the ticket ids shown (not one per row), with `actor` and ids only.
5. Notification by mail, off by default. Fable 11-10 (rewritten; the draft's isolation was not real — the nftables drop covers user `dexrag` only, `install.sh:225-234`, so a new OS user has open egress, and no mechanism was named): the web process writes no mail and opens no outbound connection. On `created` it appends one spool file to a spool directory with the handoff directory's pattern (`logstore.write_handoff`, dir mode 2750 `dexrag:dexrag-mail`, `install.sh:107`) containing the ticket id, the category and the link (`https://<host>:8443/tickets/<id>`) — no question text, no reply text, no account id or name (the handler sees the asker in-system; an account id is personal data in an outside mail service; decision 2026-10-23 「正式系統不外傳」). A sender unit as OS user `dexrag-mail` (not in group `dexrag`; it cannot read the state root) reads the spool and sends one mail per file to the mailbox configured for the category, with `IPAddressDeny=any` + `IPAddressAllow=<relay address>` in the unit and the relay credentials in a root-owned 0400 file handed in with `LoadCredential=` — never in the release, the state root or git. Tickets work fully without mail. Because the relay and the mailboxes do not exist yet (operator item), this stage builds the spool writer, the spool format and its test (a spool file contains no substring ≥ 8 characters of the question, reply, note or display name); the sender unit, its egress rule and the stub-relay test are built when the operator names the relay, so the rule is tested against a real address.
6. The answer comes back in the system: the asker sees it on the ticket and gets a badge on the page. It is not added to the knowledge base automatically. Closed engineering tickets can be exported by a curator as case candidates in the format of `docs/CASE_DATA_FORMAT.md`; adding a case to the library stays a human step (operator 2026-11-06: no real repair records yet — this export is the first source). Fable 11-10: the export is `python -m deploy.curate export-cases` (a local CLI run as `dexrag`, like the curator tool, item 22 of Deploy-1), one CSV row per closed engineering ticket with the format's columns: 日期 = close date; 產品／型號 = empty (the schema-2 record holds no product; the claims' `doc_id`s go in a 備註 column as the curator's hint); 客戶描述的症狀 = `question_asked` after `curate.deidentify` (`curate.py:38-47`); 處理方式 = `ticket_answer` after `deidentify`; 實際原因 = empty (the curator fills it); 處理人 = the handler's role only. Written under `<state>/curation/`, never into the repo (Deploy-1 O3). Running it on real tickets waits for O6 (who curates).
7. Feedback. The page gets 👍 / 👎 and 「引用有誤」 wired to the existing `/api/feedback`; 👎 and 「引用有誤」 offer a wrong-answer ticket prefilled with the request. Fable 11-10 (the existing route does not carry what this needs): `Index.add` reads `chunk_ids` for schema-2 records so `index.hits` is filled and `add_errata_candidate` gets the ids; 「引用有誤」 is a 👎 with category `bad_citation` and no `cited_wrong` — the page's evidence labels are parsed from the reply text (`index.html:510-582`), not chunk ids, so there is no vocabulary to send; the errata candidate holds the record's `chunk_ids` and the claims' `doc_id` / `pages` (ids only). A 👎 that becomes a ticket is one request: the feedback record and the `created` event share the `request_id`.
8. Redaction and retention cover ticket notes and answers exactly as request text (Prod-1 item 5); a redaction of a request redacts its ticket text. Fable 11-10: `inputs.pii_flag` (`app.py:355`) is recorded on `ticket_note` and `ticket_answer` as on the question; the ticket dialog repeats the Deploy-1 notice that customer personal data must not be pasted (`app.py:36`; the DEMO page shows no notice today).
9. Numbers for the admin page: open tickets by category and age, median time to answer, share of requests that became a ticket, top `chunk_ids` / documents behind wrong-answer and missing-in-manual tickets (ids and counts only; this feeds the doc-gap report). Fable 11-10: `metrics()` reads today's records only (`app.py:657`); the ticket numbers come from the `Index` (all logs). 「feeds the doc-gap report」 is limited to these counts on `/api/admin/metrics`: `docgap` clusters on schema-1 fields (`hits`, `decision`, `citations`, `docgap.py:85-109`) and files every schema-2 request under 「unmatched」 today; a schema-2 reader for the RD view (clusters by `chunk_ids`) is its own later item — cheap then, because the ids are already logged.
10. Tests on CPU with the replay LLM in `deploy/tests` (one engine-loading run at a time on this machine): the full loop — ask → abstain → create ticket → handler answers → asker sees it → close → reopen; each access rule, including a handler of the wrong role and another asker; one ticket per request; events verify in the chain; redaction; mail off sends nothing, mail on calls the mailer with a body that contains no question or reply text (stub relay); the `search` backend and all Prod-1 tests stay green. Fable 11-10: every ticket test drives the service with `FakeEngine` (`test_t48.py:36`) and the stub worker — none loads the engine; the only engine run is Prod-1's `engine_t48.py` equivalence (150 / 150 unchanged apart from the `ticket_offer` key), once at the end; 「mail on」 in this stage means the spool test of item 5 (the stub-relay test comes with the sender unit); added: two simultaneous creates on one request → one ticket; a ticket write during a day closure → 503; a `set-role` by one admin → refused; a mixed log of request, feedback and ticket records through `/history`, `metrics`, `docgap rd`, `curate list` and `logstore.verify`; a redacted request's `ticket_note` / `ticket_answer` read 「[redacted]」 and the ≥ 8-character substring check of Prod-1 item 5 covers the spool directory.

Pass (engineering acceptance proposed by claude_2; no answer-quality number is involved): every test of item 10 passes; `rag-reviewer` passes; one walkthrough of the full loop on the installed service (it needs no GPU beyond what Prod-1's install already has; it may ride on a later session); the operator says PASSED.

Operator items (none blocks the build; each blocks the part named):
- the mail relay and one mailbox per category (item 5 stays off until then; Fable 11-10: the sender unit is built only then);
- who gets the roles `rd` and `sales` (the queues are empty of handlers until then);
- the sales contact line shown on a business reply (today's fixed wording stays until then);
- whether mail may ever carry question text (default: no; Fable 11-10: the asker's account id is also out by default);
- Fable 11-10: handlers read the raw question, the reply and the note of a ticket. Deploy-1 gave RD aggregates only and the curator masked text; Prod-2 is the first place a colleague reads another colleague's raw question. The spec makes the asker's click the consent (the dialog names who will see what: 「建立工單後，處理人會看到您的帳號、問題與回覆」); the operator confirms this is acceptable for internal staff;
- Fable 11-10: Deploy-1 O2 (whether staff names are logged, and the retention period) and O7 (agent deny rule for the state directories) stand before any real staff ticket exists (Prod-1 already lists them for Prod-6; tickets add names and text to the same stores); O6 (who curates) blocks item 6's export on real tickets only. None blocks the build or the CPU tests, which use synthetic users.

Out of scope: routing rules (Flow-1); adding handler answers to the knowledge base automatically; service-level targets and reminders; tickets for external customers; Google login (Prod-3); the page redesign (Prod-4); attachments; ticket search; Fable 11-10: the mail sender unit until the relay is named (item 5); a schema-2 reader for the RD doc-gap view (item 9); a handler 「take / claim」 action (one event type, added when two handlers collide on one ticket); polling for badges.

### Result

## Corpus-Update-1（換新版手冊＋手冊誤植修正清單）— spec 2026-11-23, written by claude_2 (PM) from `docs/briefs/2026-11-22/corpus_update.md` and the operator's 2026-11-23 rule in `docs/TASKS.md`; recorded here after the work (pm_pending.md 2026-11-23 decision 6)

### Items
1. Rebuild corpus_v3 on engineering's updated manuals (`驅動器手冊2/驅動器手冊/`): `docs.json` / `corpus.json` point all 28 docs there with sha256 and page counts recomputed; revised docs rerun gates and cleaning; new doc `omj1e-ss` (product `omj1e`). Each revised doc passes `verify.py`, figcheck prints nothing, `build.py` runs, full verify 28/28.
2. Manual-fix list (operator 2026-11-23; exception to PROJECT_CONTEXT principle 5): a misprint whose correct value is clear from an older edition, the other-language edition, or a rule / other page of the same manual (one reasonable reading) is corrected in the canonical evidence with `[原印 X，依 Y 修正]` at the same spot, and recorded in `docs/manual-fixes-2026-11-23.json` (doc, page, printed, correct, basis). Not decidable → text as printed with `[手冊不一致]`. Operator rulings that keep the printed text carry a ruling note (`[截圖印 …]`, `[依新版規格書 …]`). Waivers cite the list entry. `corpus_v3/check_manual_fixes.py` proves every entry is in effect and every note is on the list.
3. The answer path keeps the notes: a quote matches with the corrected or the printed value; a claim that states an old printed wattage next to an R3 `[依新版規格書]` note gets 「此為舊版印刷值；以新版規格書為準：5 Ω 以上、至少 60 W，實際功率依慣量而定」 (PM 2026-11-23).
4. No regression on the dev sets on the new corpus (GPU run, judged results).

### Out of scope
Sealed answer keys (aligned to R1–R6 by sealed-judge before the 11/25 sealed regression, pm_pending.md decision 7); vectors and GPU index rebuild after this closeout (GPU session 2, 11/24).

### Result
- Commits: 8c83e81 (new manuals, 10 docs rerun, omj1e-ss), e8c6c8e (fix list dfd2821 + operator rulings R1–R4), 38af7cb (R5, R6), 484fc4c (R7 M1-UM 04-01~04-04 end 0403h／4003h; M1-UM p14/p15 減速／緩加速 same ID and address → `[手冊不一致]` with two readings, ruling B not carried to M1; R3 old-wattage notice in mvp4; `截圖印`／`依新版規格書` in verify.UNCERTAIN and their waivers removed). Log: `corpus_v3/UPDATE-2026-11-22.md` steps 1–17.
- Checks (484fc4c): verify 28/28 docs PASS (`build + ingest` only C6 duplicate-content warnings, 14, unchanged); figcheck 0 lines on changed docs; `check_manual_fixes.py` 54 entries (48 fixes, 6 rulings; 20 list numbers 3–37, X1, X2, R1–R7), 55 notes, all claimed, PASS; test_verify_v3 13 passed; test_mvp4 42 passed.
- Reviews: `reviews/2026-11-23-Corpus-Update-1.md` (8c83e81) 有條件通過; `reviews/2026-11-23-Corpus-Update-1-fixes.md` (e8c6c8e, 38af7cb) 有條件通過 (🟡 consumers of CONFIRM.md / ai_rulings expected values; fixed in the Update-1 merge: test_conflict_count 76, mvp4 self-check 4601h).
- GPU session 1 (2026-11-23, 0.95 h, host stopped; `docs/briefs/2026-11-23/update1_gpu.result.md`): new corpus (1874 chunks) vs the 11-11 baseline — dev150 strict 149/150 (baseline 149), hazard 0/0/0, scenario 124/129 (baseline 124/129), confirmed factual error rd-023 only (same as baseline); regressions 0. Complete-1 not run (GPU session 2).
- Open: M1-UM-EN keeps a pdftotext layer that still prints 0404h／4004h without a note (index_mvp3 chunk s018:c000); embeddings, GPU index and `gpu_prod1.py` CHUNKS_SHA are stale until GPU session 2. PASSED is the operator's.

## Planned order (operator approved 2026-10-20, revised 2026-10-21; details in `docs/RETRIEVAL_ROADMAP.md`; each stage's spec is written here when it starts)

Decision (2026-10-21, operator, after enabling Gemini API billing):
- Generation is not connected until the whole retrieval stack (embedding, fusion, rerank, Gate) is done: 「等embedding rerank那些所有事情做完再來處理送入LLM」. Answer generation and LLM-based ranking or query rewriting stay out of scope until then.
- Embedding: try both a local model (CPU, data stays in the company) and the Gemini embedding API; keep the one the ablation supports. Sending the corpus to the Gemini embedding API under paid-tier terms is approved for this trial. Model names are checked against Google's current model list at implementation time (older ones such as text-embedding-004 are shut down).
- Rerank: local cross-encoder, kept only if the ablation supports it.
- Dense retrieval moves ahead of B3 / B2.
- Generation target (operator 2026-10-22: 「我們要從頭處理資料跟向量資料庫等等 之後再用本地端LLM」): stage 15 uses a local LLM. The current machine (6.9 GB RAM, no GPU) cannot run a model good enough for customer answers, so stage 15 needs a GPU server; the model is chosen at stage 15 with the answer benchmark. The provider interface stays swappable. The existing company chat-bot (`../chat-bot/`, Gemini File Search) is reference only; its data and retrieval are not reused.

Decision (2026-10-23, operator, after the S8 review):
- The production system sends neither documents nor customer questions to any external API: 「正式系統不外傳」. External APIs (e.g. the Gemini embedding lane) are used only as a reference in experiments, never adopted into the answer path.
- Chat-bot head-to-head (operator 2026-10-28: 「我希望品質比這直接丟進黑盒子來的好上許多」 about `../chat-bot`, gemini-3.5-flash with Gemini File Search): the generation stage includes a blind comparison on the same dev questions, chat-bot against the local system, judged by independent agents that do not know which system wrote an answer. Criterion (operator: 「三項全部顯著勝出」): the local system must beat the chat-bot significantly on all three of correct-answer rate, factual-error rate and abstain-when-it-should rate, besides the two operator criteria (≥ 95 % answered, ≤ 0.5 % factual error). Sending dev questions (never sealed holdouts, never customer data) to the chat-bot once, as a reference only, approved (「同意，只送 dev 題」). The spec (question count for significance, judge protocol) is written when the generation stage starts.
- Stages 14b (contextual summaries) and 17 (image descriptions) use local models only; like stage 15 they wait for a GPU server.
- Stage 9 inputs (the full spec is written when stage 9 starts): local candidates `qwen3:prefix`, `bge-m3:prefix`, plus `microsoft/harrier-oss-v1-0.6b` and `ibm-granite/granite-embedding-311m-multilingual-r2` (licence and id re-checked from the model card at download); `gemini:prefix` scored from the stored vectors as a reference only, no new data sent. Precision for the new models chosen from a short bf16 vs fp32 speed and memory measurement, recorded in the spec. Local selection, fixed before any run: highest fused dev EvidenceMRR; every model whose paired bootstrap 95% interval against it includes 0 is tied, and the smallest / fastest of the tied group is chosen; holdout reported only.

Decision (2026-10-25, operator, answers 「1B 2好 3好 4好」):
1. Dense-2, Rerank (13), a new holdout stage Benchmark-4 before Gate, and Gate (14) run in one go; one combined acceptance at the end (supersedes BV2 acceptance decision 5 and the 2026-10-24 per-stage acceptance, 「我希望是每個Section驗收」). Tests, reviews and fixes inside each stage stay automatic; a review that does not pass is fixed first.
2. Benchmark-4 (new holdout): a fresh sealed holdout written by agents that see only the documents, because `holdout_v2` has gated BV2, B3 and B2 and is no longer blind. Inserted before Gate.
3. Gate first implements PASS / CLARIFY / ABSTAIN; ESCALATE waits until engineering confirms the errata registry.
4. Spec fault-finding uses Sonnet 5.5; the final milestone review stays `rag-reviewer`.
5. Every stage compares several candidates side by side and the acceptance report shows the comparison (「我希望下次驗收可以幫我多方比較各種可能」). The hand-in deadline is next Tuesday. The run stops before 14b (14b and 15 need a GPU server and a local LLM).

1. Benchmark V0 (BV0, done). 2. P1 document intake pipeline (PASSED). 3. B0 plain BM25 (PASSED). 4. B1 alias / terminology (PASSED; aliases + doc_product on).
5. BV1 benchmark expansion: ≥150 questions, fixed dev / held-out split; agent-written, not real customer questions (operator 2026-10-21, P1 item 35 (2): 「繼續用 agent 出題」).
6. B4 routing / metadata filtering: doc_type, audience, entity-resolved product filter, third-party excluded before retrieval. The product filter is also the anti-confusion measure paired with the search-layer prefix; the BM25-side prefix is ablated here, each with its own ablation (P1 item 38 (d)).
7. Retrieval CLI with `--prompt` and `--trace` (prints the evidence and the prompt; does not call any LLM).
8. Dense retrieval: local embedding model and Gemini embedding API, each as a lane with its own ablation, plus the zero-cost product / section prefix in the embedding representation, ablated (P1 item 38 (d)).
9. Fusion (RRF) of the lexical and dense lanes, only with two real lanes.
9b. BV2 benchmark expansion (operator 2026-10-24, before B3): about 600 questions in total, written by Claude agents that see only the documents (not the retriever, not the existing questions); half dev, half a new sealed holdout. Customer questions from `../chat-bot` are not used for now (「先不用chatbot的題目」).
10. B3 exact technical scoring and conflict penalty. 11. B2 identifier / unit normalization. 12. Query-side generic-term handling from corpus statistics.
13. Rerank: local cross-encoder over the fused candidates.
14. B5 Evidence QC / Gate (thresholds from dev score distributions; errata registry after engineering confirmation). (Operator 2026-10-29, `docs/PIPELINE.md` §七: D4 the errata registry is drafted only, Evidence QC and ESCALATE wait for engineering; D2 from the next stage verdicts use the three-outcome Wilson rule, PROCESS-ISSUES #2.)
14b. Contextual summaries: an LLM writes background context per chunk, search representation only, never evidence; its own ablation (P1 item 38 (c)).
15. Generation (provider swappable; human-labeled answer benchmark before any LLM judge; citation check: every cited ID must be in the query's retrieved set, else blocked; P1 item 38 (b); operator 2026-10-29, `docs/PIPELINE.md` §七: D3 the human-labelled answer set is waived because no engineer is available, every report states 「未經人工核對」; D1 target path T48 with a 15 s reply budget for the whole chain; D9 a failed answer check is rewritten once, then ABSTAIN; D6 14b and D7 multi-turn deferred; D10 PJI documents may be shown to customers but not published, so login and customer access are a deployment precondition; operator 2026-10-29 later the same day, `docs/PIPELINE.md` 「操作員 2026-10-29 追加」 and `docs/COLLABORATION.md`: severity-based acceptance with zero-tolerance counts for wrong-product answers, fabricated values and fabricated citations; full Gate confusion matrix with Gate correctness kept apart from customer-facing safety; an independent Gate behavioural blind set; generation evaluated in four parts GEN-1..4 with retrieval frozen; structured claims before customer-facing text; experiment execution is not adoption, a feature becomes default only after the operator accepts it). 16. Operations: query logging, feedback into the benchmark, held-out rotation. 17. Image descriptions (P1 item 37): after the whole RAG runs end to end, a multimodal model describes each image and the descriptions go into the vector index.

Each stage behind a config switch with an ablation run; reBot filtered before retrieval for external users; thresholds only from benchmark data.
