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

14. `page_granularity` values: CANopen `chapter_range`, MIT `document_range`, PJI / reBot `unknown`.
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
2. Categories at least: exact_spec, technical_identifier, protocol_howto, alias, natural_language_paraphrase, cross_product_disambiguation, ambiguous, unsupported, third_party_contamination, known_errata.
3. Schema at least: id, question, category, answerability (answerable | ambiguous | unanswerable), entities, relevant doc_id, relevant section_index, relevant chunk_ids, forbidden_products, expected_gate (PASS | CLARIFY | ABSTAIN | ESCALATE).
4. Must include: 「額定轉矩多少？」 → CLARIFY; a PJI57 query where retrieving PJI78 is contamination; a reBot / DM bait that an external Dexmart answer must not use; a no-test-data / no-certification question that must not be answered just because top-K is non-empty.
5. Ground truth uses stable identities (doc_id + section_index, optionally chunk_id), never section_title.

Decision (2026-10-20, operator):

6. Known-errata questions (bv0-045/046/047) expect ESCALATE until engineering approves an errata registry entry with the correct value.
7. bv0-048 (customization / quote, no source) is `unanswerable` + ESCALATE; bv0-049 (over-spec load, spec table exists) stays `answerable` + ESCALATE.
8. Contamination@K denominator is always K.
9. `escalation` is a required category.

Out of scope for BV0: BM25 or any retriever, boosting, normalization changes, threshold choice.

## Planned order (PROJECT_CONTEXT §十; details not yet approved)

1. Benchmark V0 (in progress, see BV0).
2. B0 plain BM25 → baseline benchmark.
3. B1 alias / terminology normalization; B2 identifier normalization; B3 exact technical scoring and conflict penalty; B4 routing / metadata filtering; B5 Evidence QC / Gate; then context selection. Each behind a config switch with an ablation run.
4. Retrieval CLI with `--prompt` and `--trace`.
5. Dense retrieval, RRF, reranker only after a quantified lexical baseline. No fake RRF with BM25 alone.
