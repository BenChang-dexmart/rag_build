## Generation-1（寫答案＋答案檢查＋硬體選擇）— structured-claim generation from Evidence Package v2, deterministic answer checks, candidate generators × hardware configs, Gate-2 recommendation, blind scoring on Benchmark-8, chat-bot head-to-head (**DRAFT rev 4 — for freeze**, 2026-10-29, claude_2 under COLLABORATION decisions 12–13; rev 1 fault-found `reviews/2026-10-29-Generation1-spec.md` (fault-finder agent; all 29 findings addressed, see "Rev 1 → rev 2"); rev 2 Codex review A `reviews/2026-10-29-Generation1-codexA.md` (gpt-6-sol, high; 4 required changes, all applied, see "Rev 2 → rev 3"); rev 2 archived at `reviews/drafts/2026-10-29-Generation1-spec-rev2.md`; rev 3 Codex review A2 `reviews/2026-10-29-Generation1-codexA2.md` (gpt-6-sol, high; FAIL for freeze with 4 targeted changes, all applied, see "Rev 3 → rev 4"); rev 3 archived at `reviews/drafts/2026-10-29-Generation1-spec-rev3.md`)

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

(pending)
