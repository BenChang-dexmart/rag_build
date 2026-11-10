# Complete-1 diagnosis (CPU, measurement only)

The exact original GPU rerank and final context are **unmeasured**: the pinned `mxbai-rr-large` weights are absent locally. The original operator questions and raw LLM claims are also unavailable. The pinned BM25/dense/ColBERT stages ran on CPU; generation was not run. The tables distinguish real CPU first-stage retrieval from a diagnostic using the DEMO CPU fallback’s missing-pair semantics (zero rerank scores). This diagnostic deliberately replaces the unavailable scorer; it is not a host reconstruction. A fallback rank is not a GPU-host rank.

## Inputs and settings

- Pack: `/data/Dexmart/rag-post/gpu_job/mvp3_job_demo_2997be4.tgz`; SHA256 `b180faacbbd0d30238275894773592d44bf0e5160fe0c450b662511430261b4a`; revision `2997be499f93630fe8fa299d5debad9505664e12`.
- Exact packaged index: **1850 chunks**, SHA256 `66c766a754e3247299ac50f0a4b1406a10bb2c492fa1c76e0485286a0a0d7d68`. It matches `gpu_job/demo_2997be4/index_proof.json`; the current root index does not (also 1850 chunks, SHA256 `758cf6fc719506ab7d08460421dd26cfa72dcbdf9edc0b406f226b39adc5ef58`). All extracted runtime assets were checked against `demo_manifest.json`.
- Host manifest/service: `DEXRAG_MVP=3`, `DEXRAG_ROUTE=rule`, **`DEXRAG_TWIN=0`**, `SIBLING=1`, `LOOKUP=1`; fact mode. Original source loaded from `runtime/`, not merged HEAD.
- BM25 switches: `['aliases', 'doc_product', 'terms', 'product_filter', 'prefix', 'hex', 'model']`; RRF k=60, lane depth=50; rerank model `mxbai-rr-large`, pool=50, mode=rr.
- The DEMO live method calls `ix.search(question, 10)`. **10 is the actual generator cutoff**. Top 6 is an additional requested diagnostic; it is not substituted for the DEMO cutoff.
- Host generator: Qwen3.6-27B int4 (brief/runbook); pinned server request settings are `temperature=0`, `seed=0`, `max_tokens=2000`, JSON-schema claims with `maxItems=4`. This trace covers the general/fact path and records generator input only.
- CPU: torch `2.14.1+cpu`, 8 threads; pinned BGE-M3 fp32 CLS dense and fp16 ColBERT, same truncation/prefix and scoring as `llm1_host.m3_live`. Only the union of routed products (863/1850 chunks) is encoded; BM25 keeps all 1,850 chunks for identical IDF/length statistics. Excluded neural documents cannot enter a routed lane. CPU kernels/precision rounding can differ from GPU; GPU rank equality is not asserted.
- The resumable CPU cache includes earlier four-thread document encodings; the final pass uses 8 threads. The model revision, fp32 encoder, fp16 ColBERT output, prefix and token limit are unchanged across those encodings.
- Deliberate CPU fallback difference: no rerank weights, so the diagnostic scorer supplies 0, following the DEMO CPU fallback semantics for absent stored pairs. This preserves fused order. No stored evaluation score supplied a rank for these six phrasings.
- Rerank load error: `mixedbread-ai/mxbai-rerank-large-v2 does not appear to have a file named pytorch_model.bin or model.safetensors.`

## Rank legend

BM/D/C show lane top-50 membership; `absent (n)` gives full routed rank n beyond the cut. Fused is the full union rank and Pool is its top-50 cutoff. `absent` means measured nonmembership, not an unknown. `*` marks **CPU fallback only** in every RR/top/context column. All corresponding actual host ranks are `unmeasured`. Widen is sibling expansion (twins disabled); exact rows are prepended afterward. Context ranks refer to passage positions, including combined siblings.

## Q1

- `q1a`: CANopen 6041h Statusword 的 bit 0～6 各代表什麼？ — route `['canopen']`
- `q1b`: 請逐一說明 CANopen 6041h 狀態字 bit 0 到 bit 6 的意義。 — route `['canopen']`
- `q1c`: CANopen 的 Statusword（6041h）位元 0、1、2、3、4、5、6 分別是什麼？ — route `['canopen']`

| Run | Target chunk (pages) | BM ≤50 | D ≤50 | C ≤50 | Fused | Pool ≤50 | Live RR | RR* | Top6* | Top10* | Widen10* | Exact10* | Context10* | First global loss / uncertainty |
|---|---|---:|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|---|
| q1a | `cia402:CIA402-rev1-20260918:s006:c000` (8,9) | absent | absent | absent | absent | absent | absent (not in pool) | absent | absent | absent | absent | absent | absent | product filter |
| q1a | `cia402:CIA402-rev1-20260918:s006:c001` (9,9) | absent | absent | absent | absent | absent | absent (not in pool) | absent | absent | absent | absent | absent | absent | product filter |
| q1a | `canopen-en:CANopen-rev8-20260611:s083:c000` (105,106) | 1 | 1 | 1 | 1 | 1 | unmeasured | 1 | 1 | 1 | 1 | absent | 1 | unresolved: host rerank/top-10 |
| q1a | `canopen-en:CANopen-rev8-20260611:s083:c001` (106,106) | 4 | 18 | 4 | 5 | 5 | unmeasured | 5 | 5 | 5 | 5 | absent | 5 | unresolved: host rerank/top-10 |
| q1a | `canopen-zh:CANopen-rev8-20260115:s083:c000` (107,108) | 2 | 2 | 2 | 2 | 2 | unmeasured | 2 | 2 | 2 | 2 | absent | 2 | unresolved: host rerank/top-10 |
| q1a | `canopen-zh:CANopen-rev8-20260115:s083:c001` (108,108) | 3 | 4 | 3 | 3 | 3 | unmeasured | 3 | 3 | 3 | 3 | absent | 3 | unresolved: host rerank/top-10 |
| q1b | `cia402:CIA402-rev1-20260918:s006:c000` (8,9) | absent | absent | absent | absent | absent | absent (not in pool) | absent | absent | absent | absent | absent | absent | product filter |
| q1b | `cia402:CIA402-rev1-20260918:s006:c001` (9,9) | absent | absent | absent | absent | absent | absent (not in pool) | absent | absent | absent | absent | absent | absent | product filter |
| q1b | `canopen-en:CANopen-rev8-20260611:s083:c000` (105,106) | 3 | 2 | 2 | 2 | 2 | unmeasured | 2 | 2 | 2 | 2 | absent | 2 | unresolved: host rerank/top-10 |
| q1b | `canopen-en:CANopen-rev8-20260611:s083:c001` (106,106) | 5 | 13 | 7 | 5 | 5 | unmeasured | 5 | 5 | 5 | 5 | absent | 5 | unresolved: host rerank/top-10 |
| q1b | `canopen-zh:CANopen-rev8-20260115:s083:c000` (107,108) | 1 | 1 | 1 | 1 | 1 | unmeasured | 1 | 1 | 1 | 1 | absent | 1 | unresolved: host rerank/top-10 |
| q1b | `canopen-zh:CANopen-rev8-20260115:s083:c001` (108,108) | 2 | 3 | 3 | 3 | 3 | unmeasured | 3 | 3 | 3 | 3 | absent | 3 | unresolved: host rerank/top-10 |
| q1c | `cia402:CIA402-rev1-20260918:s006:c000` (8,9) | absent | absent | absent | absent | absent | absent (not in pool) | absent | absent | absent | absent | absent | absent | product filter |
| q1c | `cia402:CIA402-rev1-20260918:s006:c001` (9,9) | absent | absent | absent | absent | absent | absent (not in pool) | absent | absent | absent | absent | absent | absent | product filter |
| q1c | `canopen-en:CANopen-rev8-20260611:s083:c000` (105,106) | 2 | 3 | 2 | 2 | 2 | unmeasured | 2 | 2 | 2 | 2 | absent | 2 | unresolved: host rerank/top-10 |
| q1c | `canopen-en:CANopen-rev8-20260611:s083:c001` (106,106) | 7 | absent (73) | 12 | 21 | 21 | unmeasured | 21 | absent | absent | absent | absent | absent | unresolved: host rerank/top-10 |
| q1c | `canopen-zh:CANopen-rev8-20260115:s083:c000` (107,108) | 1 | 1 | 1 | 1 | 1 | unmeasured | 1 | 1 | 1 | 1 | absent | 1 | unresolved: host rerank/top-10 |
| q1c | `canopen-zh:CANopen-rev8-20260115:s083:c001` (108,108) | 6 | 6 | 3 | 5 | 5 | unmeasured | 5 | 5 | 5 | 5 | absent | 5 | unresolved: host rerank/top-10 |

**Drop-out stage:** none of the measured stages. Both native bit 0–6 chunks (canopen-en, canopen-zh `s083:c000`) are in the fused top-50 pool in **6/6** manual×phrasing cases (fused ranks 1–2 in every phrasing, top-3 in every lane). Host rerank and host top-10: **unmeasured**. CiA402 `s006` is outside the route (`canopen`), so it never enters any lane; it is a separate manual, not a CANopen one.

**Chunking:** not split. Each manual holds all of bit 0–6 (one line per bit) in one `c000` chunk; `c001` holds only the bit 4/5 polarity notes (no bit 6).

**Cause (inference, not measured):** the generation contract. The live request (`demo/server.py call_llm`) sends `mvp4.SCHEMA` as `response_format` with `claims.maxItems = 4` (checked in the code, not only in verify.py), and the system prompt says “one to four claims”, “each claim states one fact”, quote = “one whole line”. A 7-bit table printed as 7 lines therefore fits at most 4 bits if the model follows the prompt; the observed DEMO reply was exactly bits 0–3, the first four lines. The checker is not the limit: a single claim quoting bits 4–6 as a multi-line quote is kept in **3/3** manuals, single-bit claims for bits 4–6 are kept 9/9, and all 7 given straight to the checker are kept 21/21; only the schema rejects 7 claims. No revision pair exists for CANopen/CiA402, so `filter_revisions` cannot drop a bit. Nothing flags a 4-of-7 reply as incomplete. Whether the host vLLM grammar enforced `maxItems` itself is unverified; the prompt alone sets the same cap. Host context presence is a guess (the chunks are top-2 in every lane; the reranker would have to push both below 10).

- `q1a` CPU diagnostic context: 10 passages, 0 sibling joins, 0 twin additions, 0 exact rows; native targets present: bits 0–6 (canopen-en), supplemental bit 4/5 polarity notes (no bit 6) (canopen-en), bits 0–6 (canopen-zh), supplemental bit 4/5 polarity notes (no bit 6) (canopen-zh).
- `q1b` CPU diagnostic context: 10 passages, 0 sibling joins, 0 twin additions, 0 exact rows; native targets present: bits 0–6 (canopen-en), supplemental bit 4/5 polarity notes (no bit 6) (canopen-en), bits 0–6 (canopen-zh), supplemental bit 4/5 polarity notes (no bit 6) (canopen-zh).
- `q1c` CPU diagnostic context: 10 passages, 0 sibling joins, 0 twin additions, 0 exact rows; native targets present: bits 0–6 (canopen-en), bits 0–6 (canopen-zh), supplemental bit 4/5 polarity notes (no bit 6) (canopen-zh).

## Q2

- `q2a`: EVDR 預設的轉速命令來源是什麼？請比較中英文手冊。 — route `['ev']`
- `q2b`: 請對照 EVDR 中文與英文手冊，轉速命令來源的出廠預設值各是什麼？ — route `['ev']`
- `q2c`: EVDR 的速度設定來源預設為何？中英文版手冊的說法有何不同？ — route `['ev']`

| Run | Target chunk (pages) | BM ≤50 | D ≤50 | C ≤50 | Fused | Pool ≤50 | Live RR | RR* | Top6* | Top10* | Widen10* | Exact10* | Context10* | First global loss / uncertainty |
|---|---|---:|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|---|
| q2a | `ev-ss-en:SS-01-S0265-rev5.3:s039:c000` (13,14) | absent (90) | 19 | 14 | 24 | 24 | unmeasured | 24 | absent | absent | absent | absent | absent | unresolved: host rerank/top-10 |
| q2a | `ev-ss-zh:SS-01-S0264-rev6.4:s011:c000` (2,2) | 3 | 1 | 2 | 1 | 1 | unmeasured | 1 | 1 | 1 | 1 | absent | 1 | unresolved: host rerank/top-10 |
| q2a | `ev-ss-zh:SS-01-S0264-rev6.4:s032:c000` (9,9) | 5 | 2 | 1 | 2 | 2 | unmeasured | 2 | 2 | 2 | 2 | absent | 2 | unresolved: host rerank/top-10 |
| q2b | `ev-ss-en:SS-01-S0265-rev5.3:s039:c000` (13,14) | absent (133) | 10 | 11 | 20 | 20 | unmeasured | 20 | absent | absent | absent | absent | absent | unresolved: host rerank/top-10 |
| q2b | `ev-ss-zh:SS-01-S0264-rev6.4:s011:c000` (2,2) | 3 | 2 | 2 | 1 | 1 | unmeasured | 1 | 1 | 1 | 1 | absent | 1 | unresolved: host rerank/top-10 |
| q2b | `ev-ss-zh:SS-01-S0264-rev6.4:s032:c000` (9,9) | 24 | 1 | 1 | 2 | 2 | unmeasured | 2 | 2 | 2 | 2 | absent | 2 | unresolved: host rerank/top-10 |
| q2c | `ev-ss-en:SS-01-S0265-rev5.3:s039:c000` (13,14) | absent (141) | 14 | 6 | 20 | 20 | unmeasured | 20 | absent | absent | absent | absent | absent | unresolved: host rerank/top-10 |
| q2c | `ev-ss-zh:SS-01-S0264-rev6.4:s011:c000` (2,2) | 3 | 2 | 2 | 1 | 1 | unmeasured | 1 | 1 | 1 | 1 | absent | 1 | unresolved: host rerank/top-10 |
| q2c | `ev-ss-zh:SS-01-S0264-rev6.4:s032:c000` (9,9) | absent (52) | 7 | 4 | 19 | 19 | unmeasured | 19 | absent | absent | absent | absent | absent | unresolved: host rerank/top-10 |

**Drop-out stage:** en p13 VR (`ev-ss-en:SS-01-S0265-rev5.3:s039:c000`): BM25 **90/133/141**; dense **19/10/14**; ColBERT **14/11/6**; fused **24/20/20** — in the 50-chunk rerank pool in 3/3 phrasings but outside fused top-10. zh p9 A1 fused 2/2/19; zh p2 (控制規格 + C.02 footnote) fused 1/1/1. No target is lost before the reranker. The host reranker runs in `rr` mode (`retrieve.Reranked`: the top 10 is ordered by cross-encoder score alone, fused rank only breaks ties), so fused rank 20–24 neither keeps en p13 out nor lets it in: whether en p13 and zh p9 reached the host top-10 is **unmeasured**.

**What is known about the host context:** the DEMO reply cited ev-ss-zh p2, and a claim can only cite a passage it was given (`mvp4.check`), so the p2 chunk was in the host context. That chunk itself carries the zh default (bracketed external pot / DC voltage) and the footnote “C.02 以前出廠預設轉速設定方法為內部類比設定 VR”. The zh p9 chunk also carries the inline `[中英版不一致]` note naming the en value (Internal Potentiometer VR (Default)), so the English VR value is visible to the generator whenever p9 is in context, even without en p13 (CPU zero-score contexts: visible in q2a/q2b, not q2c; 5/9 target×phrasing in context).

**Cause (guess, ranked):** (1) generation: the model answered the default from p2 only and did not emit a second-language claim, although prompt rule 4 asks for both values; (2) rerank: en p13 (and possibly p9) not in the host top-10 — plausible because BM25 ranks en p13 only 90–141 for these Chinese questions (outside its top 50) and dense/ColBERT place it only 6–19. Post-generation removal is unlikely: `filter_revisions` drops the en claim only when a kept zh claim matches the whole zh annotation value (positive control 2→1); ordinary VR + A1 + footnote claims are kept 3/3. `notes()` adds no en contrast to a zh claim (zh is the newer side for ev-ss, decision 25), so a zh-only reply stays silent about the English manual. Telling (1) from (2) needs the host rerank scores.

- `q2a` CPU diagnostic context: 10 passages, 0 sibling joins, 0 twin additions, 0 exact rows; native targets present: zh p2 firmware footnote (ev-ss-zh), zh p9 A1 (ev-ss-zh).
  English VR wording visible anywhere (including an annotation): `True`; C.02-before firmware footnote visible: `True`.
- `q2b` CPU diagnostic context: 10 passages, 0 sibling joins, 0 twin additions, 0 exact rows; native targets present: zh p2 firmware footnote (ev-ss-zh), zh p9 A1 (ev-ss-zh).
  English VR wording visible anywhere (including an annotation): `True`; C.02-before firmware footnote visible: `True`.
- `q2c` CPU diagnostic context: 10 passages, 0 sibling joins, 0 twin additions, 0 exact rows; native targets present: zh p2 firmware footnote (ev-ss-zh).
  English VR wording visible anywhere (including an annotation): `False`; C.02-before firmware footnote visible: `True`.

## Claim check and revision probes

**Synthetic probes, not reconstructed DEMO generations.** The stored rehearsal has 20 rows, no 6041h question and no EV default-speed question. Its returned claim shape is `['doc_id', 'pages', 'quote', 'text', 'title']`; it does not preserve raw LLM claims that were dropped. The live handler also omits `dropped` from its HTTP response.

| Synthetic input | Input claims | Kept | Dropped |
|---|---:|---:|---:|
| cia402_bits4to6 | 3 | 3 | 0 |
| cia402_all7_checker_only | 7 | 7 | 0 |
| cia402_first4_only | 4 | 4 | 0 |
| cia402_bits4to6_one_multiline_claim | 1 | 1 | 0 |
| canopen-en_bits4to6 | 3 | 3 | 0 |
| canopen-en_all7_checker_only | 7 | 7 | 0 |
| canopen-en_first4_only | 4 | 4 | 0 |
| canopen-en_bits4to6_one_multiline_claim | 1 | 1 | 0 |
| canopen-zh_bits4to6 | 3 | 3 | 0 |
| canopen-zh_all7_checker_only | 7 | 7 | 0 |
| canopen-zh_first4_only | 4 | 4 | 0 |
| canopen-zh_bits4to6_one_multiline_claim | 1 | 1 | 0 |
| en_only | 1 | 1 | 0 |
| zh_only | 1 | 1 | 0 |
| en_zh | 2 | 2 | 0 |
| en_zh_footnote | 3 | 3 | 0 |
| annotation_matching_winner_control | 2 | 1 | 1 |
| short_quotes_both_languages | 2 | 2 | 0 |

- Q1: bits 4–6 pass individually in all three manuals (9/9); one claim quoting bits 4–6 as a multi-line quote also passes (3/3); supplying all seven directly to the checker retains 21/21. No revision pair applies to CANopen/CiA402. `SCHEMA.claims.maxItems=4` rejects seven claims; the system prompt also says “one to four claims” and one fact per claim, with one line/sentence/table row per quote. This is a structural generation constraint, not evidence of which claims the real model produced.
- Q2: natural VR + A1 + firmware-note claims survive 3/3. English-only VR survives 1/1. `revision_pairs()` recognizes its older-side annotation, but removal additionally needs `related(new_value, winning_claim.text)`, where new_value is the zh side of the annotation (“external analog A1 (default); p2 table also brackets …”, no multi-digit number). Natural Chinese A1 wording does not contain that whole value. A deliberately annotation-matching winner is the positive control: 2 input → 1 kept, VR removed as superseded, with an older-value notice on the retained Chinese claim. Thus this path **can** remove the en claim for some output shapes; it is not proven to have done so in the DEMO.
- `notes()` skips the bilingual contrast on the newer Chinese side. A Chinese-only generated claim therefore does not automatically acquire the English comparison. An English-only claim can acquire a revision notice via the annotated row. No completeness check enforces seven bits or evidence from both languages.

## Unmeasured, and what would measure it

- **Live RR (host rerank order and host top-10)** for all 6 phrasings: the pinned `mixedbread-ai/mxbai-rerank-large-v2` weights are not on this machine. No stored host artifact covers these questions (rehearsal `answers.jsonl`: 20 rows, no 6041h / EV default question; the server does not log questions or contexts). To measure: put the pinned weights in the HF cache (download = operator decision) and rerun `trace.py` on CPU — the 863-chunk encodings are cached, so only 6×50 rerank pairs are new.
- **The DEMO generation**: the operator wording and the raw LLM JSON are not stored. To measure: with host top-10 known, send `q*.context10.json` messages (same `response_format`, temperature 0) to the DEMO model and record raw claims before `mvp4.answer`.
- Whether the host vLLM JSON-schema backend enforced `maxItems: 4` (vs the prompt alone).

## Notes on the previous developer’s scripts

- `trace.py`, `verify.py`, `check_claims.py`: read and run; `verify.py` PASSES on the stored outputs (RRF recomputed, original `DemoEngine.retrieve_chunks` parity 6/6, 196 pack assets hash-checked). Its `valid_missing_bit_claims_retained: 9` / `21` / `3` are constants, but each is backed by an assert on the same cases.
- `schema_max_claims == 4` in `verify.py` is correct: it is read from `mvp4.SCHEMA` in the packaged runtime, and `demo/server.py call_llm` sends that schema as `response_format`.
- The `RR*`/`Top*`/`Context*` columns are the zero-score fallback, i.e. fused order. Since the host uses `rr` mode, fused rank inside the 50-pool says nothing about host top-10; those columns are not evidence of host context.
- `report.py` (finished here): the Q2 cause was three “unresolved” labels; replaced with the numbers and ranked guesses above. The Q2 revision note said the match is against the “English” annotation value; it is the zh side (written in English). Added the multi-line claim probe to `check_claims.py`. The brief said “top 50 → final top 6”; the live path uses top 10.

## Artifacts and reproduction

- `provenance.json`, `runtime/demo_manifest.json`: exact input/config hashes; `runtime/` contains only selected pack assets, no question banks or sealed files.
- `queries.json`: six disclosed development phrasings; `targets.json`: complete target text, chunk IDs, pages, bit coverage.
- `trace.json`: all lane hits/scores, fused ranks, rerank input/scores, top 6/top 10, widen/exact/context IDs and parity with original `DemoEngine.retrieve_chunks`.
- `q*.context{6,10}.{json,txt}`: exact generator messages for the measured **CPU fallback**. JSON marks `measured_host_context=false`. Actual host messages cannot be reconstructed without its rerank scores/weights; these files must not be reported as host contexts.
- `claim_checks.json` / `.log`: synthetic inputs, citations, kept/dropped claims and replies; `settings.json`, `run.log`, `verification.json` record execution and verification.
- `encodings/`: resumable document/query tensors keyed by text hash and pinned model revision.

From `/data/Dexmart/rag`, offline and CPU only:

```bash
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python eval/complete1/prepare.py
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -u eval/complete1/trace.py --threads 8 > eval/complete1/run.log 2>&1
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python eval/complete1/check_claims.py > eval/complete1/claim_checks.log 2>&1
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python eval/complete1/verify.py
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python eval/complete1/report.py
```

No pipeline files, task/status documents, shared indexes, or model caches were changed; no LLM/network/GPU/AWS/hardware command, commit, push, sealed directory or `eval/reason1/sheet_dev.jsonl` was used.
