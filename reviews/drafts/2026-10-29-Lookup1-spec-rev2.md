## Lookup-1（確定查表）— deterministic exact lookup over identifier-keyed tables the manuals define, as a separate evidence kind in a version 2 Evidence Package (DRAFT rev 2, claude_2 2026-10-29; not approved; spec details delegated under COLLABORATION decision 12; D8 binding; fault-finder `reviews/2026-10-29-Lookup1-spec.md` and Codex review A (gpt-6-sol, high) `reviews/2026-10-29-Lookup1-codexA.md` accepted in full, see "Rev 1 → rev 2")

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

(empty; DRAFT rev 2.) To record at closing: RD question C4. Which drive family (OMSX or other) applies to PJI57 (OMJ1), PJI78 (OMS1) and PJI106 (OMS2)? The corpus does not say. Until it is answered, every lookup row stays `APPLICABILITY_UNRESOLVED`.
