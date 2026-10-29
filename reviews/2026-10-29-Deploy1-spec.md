# Deploy-1 spec — adversarial fault-finder review

- Date: 2026-10-29
- Reviewer: fault-finder agent (Claude Opus 5.5, read-only; launched by claude_2)
- Draft: `/data/tmp/claude-1000/-data-Dexmart-rag/df4e50a7-2a0f-426c-ae92-5a8d78e39878/scratchpad/deploy1-spec.md` (DRAFT rev 1)
- Draft sha256: `0158c132d30e71893f0943e3b47004a25eb5a8a037218de3ef15cfa54e1c0fbf`
- Repo HEAD read: `6ebcb49` (COLLABORATION decisions 13 and 14 are present; the draft cites only decision 12)
- Sealed paths not opened (holdout_v3/v4/v6/v7*, `index/gpu-sealed*`, `/home/ben/dexmart-rag-sealed/`).
- Not flagged (decided): Codex A and B on gpt-6-sol high (COLLABORATION decision 11).

"Draft:N" means the line number in the draft file.

---

## BLOCKER

### 1. Search mode cannot run "CPU only": the live gte-rr reranker runs only on an Intel iGPU, with no CPU fallback
- Evidence: `retrieve.py:1569-1587`. On a store miss, `_rr_scorer` calls `_rr_model` → `embed.reranker`. `embed.py:761-779` loads the OpenVINO IR "on the Intel iGPU, f16". `embed.py:748-749` compiles on `"GPU"`. `embed.py:731-738` `_igpu` raises "the reranker runs on the Intel iGPU only" / "no CPU fallback".
- Every live question that is not a stored dev pair is a store miss, so every real staff question hits this path.
- The draft says otherwise:
  - Draft:11 (R1) and Draft:366 (K2): "the only live CPU path today";
  - Draft:21: "search mode (available now, CPU only)";
  - Draft:56 (item 4);
  - Draft:264, the instance option S (c7i/m7i, "search mode only"): an AWS CPU instance has no Intel iGPU, so `/readyz` warm-up would SystemExit.
- Locally, the path uses the iGPU that the operator uses for the desktop and games (memory "Operator gaming on iGPU": GPU jobs only when no non-desktop renderD128 holder). A staff-facing service on this machine conflicts with that.
- A CPU fallback (fp32 torch or OpenVINO CPU) gives scores that differ from the f16 iGPU scores, so the byte-identical parity of item 33(a) (Draft:288) breaks.
- Fix:
  - State the fact in R1.
  - Pick the search-mode path for the target hardware as a claude_2 decision with data, for example:
    - (i) BM25+granite without rerank (`rerank=None` exists in `retrieve()`);
    - (ii) a CPU build of gte-rr, measured on dev against the iGPU scores;
    - (iii) search mode only where the iGPU exists.
  - Restate parity against that configuration.
  - Remove "CPU only" from option S until it is measured.

### 2. Real staff logs reach claude_2, an AI on an external API, against the approved data rules
- Draft:209-215 (item 24): "claude_2 (or a curator) proposes candidates from 👎, corrections and doc-gap clusters"; "the question, rewritten only to remove personal data" (by whom is not said).
- Draft:219 (item 26): copying logs to the dev machine, where claude_2 runs.
- Draft:202: doc-gap reports carry "up to 5 example questions and all correction texts".
- Draft:184 (item 22) bars only "Codex, external reviewers or any external API". claude_2 itself runs on the Anthropic API and is not covered.
- Contradicts:
  - `docs/PROJECT_CONTEXT.md:210` (target convergence, operator-confirmed): 「紀錄先在本機以程式去個資才給任何 AI」.
  - `docs/PIPELINE.md:45` rule 7: 「公司資料不送外部 API」.
  - `docs/COLLABORATION.md:366-367`, decisions 12 and 13: 「送資料到外部服務的新範圍」 / 「送資料到新的外部服務」 stay with the operator.
- Real staff questions contain staff names and possibly customer personal data (Draft:182 admits that `pii_flag` only reports).
- Fix:
  - claude_2 never reads raw log text, reports or corrections.
  - A deterministic local de-identification step (script, no AI) runs first. Curation of raw text is done by a human curator on the server.
  - claude_2 receives only de-identified records, or aggregates, and only after the operator approves that scope. List it as one operator item.
  - Extend item 22 to name Claude explicitly.

---

## MAJOR

### 3. Decisions 13 and 14 are ignored; the PASSED gates deadlock and the local-first phase is missing
- Basis cites decision 12 only (Draft:3, 7, 361).
- Decision 13 (`COLLABORATION.md:367`): stages are marked 「claude_2 ACCEPTED（待最終驗收）」. PASSED comes only at the operator's final acceptance, and there are no mid-way process questions. Operator items are collected into one list, raised only when truly blocked.
- Yet the draft gates on PASSED:
  - item 1, 1c "after Generation-1 PASSED" (Draft:33);
  - item 5, "Answer mode refuses to start unless … Result is PASSED" (Draft:67);
  - 33(e) (Draft:292).
- Generation-1 cannot be PASSED before the final acceptance, so answer mode can never be shown or tested before the operator's final look. That is circular.
- Decision 14 (`COLLABORATION.md:368`): website, login, tiers, logging, feedback and doc-gap are all 「先在本機做完並實際使用測試」; AWS comes after local acceptance. The draft has:
  - 1a with "synthetic users and synthetic logs" only (Draft:31, 285);
  - the first staff use is the AWS pilot 1b (Draft:32).
- So the draft has no local real-use phase. It also gives no TLS or cookie plan for LAN use (item 8 sets `Secure` cookies, Draft:89; plain-HTTP LAN use would either break login or send passwords in clear).
- Fix:
  - Cite decisions 13 and 14.
  - Gate answer mode on "Generation-1 claude_2 ACCEPTED" for local use. Real go-live still needs the operator.
  - Add a local real-use sub-stage with a TLS plan, for example Caddy with an internal certificate on the LAN.
  - State whether local staff use counts as "上線本身".
  - Merge items 21, 25, 26, 39 and 40 into one blocked-only operator list.

### 4. Premature cloud and SSO build (scope creep)
- `rag/CLAUDE.md:8` says 「不要因為知道最終架構就提前把所有東西實作進來」, and decision 14 defers AWS and IT matters.
- The draft still ships, in v1:
  - an OIDC/ALB adapter: "v1 implements (B) fully and an adapter for (A)" (Draft:83);
  - ES256 verification with a new `cryptography` dependency (Draft:53, 98);
  - S3 and AMI artifact staging (Draft:250);
  - an instance table, EventBridge schedule and cost formula (Draft:252-271);
  - snapshot and Object Lock policy (Draft:236-239);
  - 1b drills (Draft:328).
- None of this can be tested before IT answers whether SSO even exists (Draft:342).
- Fix:
  - Deploy-1 = the local app (decision 14).
  - Move the AWS, SSO and backup items to a later revision or Deploy-2, written when local acceptance is done.
  - Drop `cryptography` from v1.

### 5. The per-level filter cannot "intersect stored score dicts with allowed ids"; stores refuse subset corpora (R4 is incomplete)
- Draft:118 (item 12): "stored score dicts (intersected with allowed ids at load)". But the stores are keyed by text hashes, not chunk ids:
  - dense vectors: `emb_key(kind, text)` (`retrieve.py:676-684`);
  - rerank store: `pair_key(q, doc)` = hash(query) + hash(text) (`retrieve.py:1549-1551`). A pair key cannot be mapped to a chunk without knowing the query.
- Subset refusals that R4 (Draft:14) does not list:
  - `_rr_scorer` calls `embed.load_rr(model, load_chunks())` with the full corpus (`retrieve.py:1578`);
  - `embed.rr_meta` raises SystemExit on any other corpus hash (`embed.py:617-627`);
  - `load_scores` does the same (`retrieve.py:1342-1345`).
- Consequences:
  - item 15's "Search mode for another level can run in staging tests" (Draft:132) SystemExits, unless the full corpus is loaded into the process for every level;
  - 34(b) "Wrappers record every chunk id passed to … the stored-score lookup" (Draft:299) has no chunk-id interface to instrument.
- Fix:
  - Correct item 12 and R4.
  - State that the process holds all-tier text in memory, and argue why that is acceptable, or use one process per level.
  - Define what 34(b) instruments: the chunk lists passed to `Dense`, `BM25` and the scorer's `cs` argument.

### 6. Tier-leak fixture test (34) is not runnable as written
- Draft:297 calls for a "synthetic fixture corpus with documents at L0–L4". Search needs, for every fixture chunk:
  - a granite vector in `index/embeddings/granite/vectors.jsonl` (`Dense.__init__` raises KeyError, "text not embedded yet", `retrieve.py:697-698`);
  - rerank scoring on the iGPU (finding 1);
  - a matching rr corpus meta (finding 5).
- `EMBEDDINGS` and `RR_OUT` are module constants. Writing fixture vectors into the real stores conflicts with the scope note "changes no … stored output" (Draft:5).
- Fix: specify a test-only store root (monkeypatched constants or a temp copy), how the fixtures are embedded (local `.venv` encoder), and that the real stores stay untouched (hash before and after).

### 7. The 1,000-character question limit exceeds the reranker's hard query cap
- `embed.py:376`: `RR_QUERY_MAX = 256` tokens.
- `embed.py:785-786`: `rr_encode` raises ValueError for any query of 256 tokens or more ("refusing to cut it").
- Draft:71 (item 6) allows 1–1,000 characters. A long zh question passes the input check and then errors in rerank.
- Fix: cap by tokenizer tokens (below 256 for the rerank tokenizer, and the encoder's limit), keep the 413 path, and test a 255- and a 256-token question.

### 8. Frozen code signals refusals with SystemExit; the service boundary does not handle BaseException
- Sources of SystemExit:
  - `package.py:53-66`, guards 3(a)–(d);
  - `package.py:176` (unvalidated backend);
  - `package.py:252-253` (replay backend on a non-dev question);
  - `embed.py:766-779`;
  - `retrieve.py:2290` (`_encoder`).
- SystemExit is not an `Exception`. Uncaught in a waitress worker, it ends the thread or process instead of returning a logged `refused_guard` / `error`. Item 19's `status` map (Draft:164) and 35(a)'s "forced guard refusal" (Draft:307) do not say that SystemExit must be caught.
- Fix: the RAG service wraps calls in `except BaseException` (re-raising KeyboardInterrupt only) and maps them to statuses. Add a test that a SystemExit inside the pipeline yields one logged `refused_guard` record, and the server stays ready.

### 9. "Tamper-evident" hash chain has no external anchor
- Draft:151-155 (item 18): the chain and the per-day anchors live on the same volume.
- Draft:281 (item 32): `deploy/state` is writable by the app user.
- Anyone with that write access can truncate or rewrite the tail and recompute every later hash. The checker then passes.
- 35(c) (Draft:309) tests only a single-byte edit, so it cannot catch this. K7's "tamper-evident" (Draft:371) is overstated.
- Fix: publish each day's final hash to a place the app cannot rewrite (an operator-held file, a git commit, or a write-once store later). Add tests for tail truncation and for a fully recomputed chain against the anchor.

### 10. Record classification ignores the asker's level; higher-tier questions leak into lower-tier views
- Draft:184 (item 22): "A log record or report inherits the highest level of the evidence it references."
- But the question text, the correction text and the doc-gap rule-2 key are written by the asker. The rule-2 key is "route products, sorted identifiers from retrieve.identifiers(question)" (Draft:191).
- A higher-tier user's question about a hidden product can still cite only visible evidence (or ABSTAIN). It then shows up in a lower-tier curator view (item 17, Draft:143) or in a lower-level doc-gap report (Draft:144, 202) with the hidden product name and identifiers.
- Fix:
  - record level = max(asker level, evidence level, level of any product or identifier recognised in the question);
  - rule-2 keys use the tier-filtered route;
  - extend 34(a) with "higher-tier asker, visible evidence".

### 11. `deploy/state` is inside the repository and not git-ignored
- Draft:87 puts `deploy/state/users.json` "outside the repo". But items 4 and 23 place `deploy/search.py` and `deploy/docgap.py` in the repo, so `deploy/state/` is in the working tree.
- `git check-ignore -v deploy/state/users.json` → not ignored. `.gitignore` covers only `index/`, `.venv/`, `.env`, and a few others.
- Password hashes, logs with staff names, packages and reports could be staged by mistake. rag/CLAUDE.md asks only for explicit-path staging, but that is not a control.
- Fix: a configurable state root outside the repo (for example `/var/lib/dexmart-rag/`), a `.gitignore` entry as a backstop, and a test that refuses to start when the state root is inside the git tree.

### 12. Retention and PII scope leaves out several stores of real text
- Item 21 (Draft:177-178) covers request, feedback, package, auth and tier logs. It does not cover:
  - doc-gap `.md`/`.csv` reports, with example questions and correction texts (Draft:202, 204);
  - `deploy/state/errata_candidates.jsonl`, with "the staff member's name" (Draft:223, 225);
  - `eval/candidates_deploy.jsonl` (Draft:209). This file sits in the git-tracked `eval/`, so real (de-identified) questions enter git history, which a 24-month deletion can never reach. It is also an `eval/*.jsonl` file under ADVISER A7.
- Fix: put every derived store under item 21, and keep candidates outside git (or in git only after de-identification, with an operator decision). State how git history fits the retention horizon.

### 13. Search-mode audit record cannot answer §十四 "why this evidence"
- Draft:161 (item 19): search mode logs ids, `section_key` and `gate_nonfrozen` only.
- `retrieve()` already produces the explanation: per-hit `terms`, `lanes` ranks, `rrf_score`/`ce_score`, `route` and `query_tokens` (`retrieve.py:2313-2340`). None of it is logged.
- Replay by re-running is not exact either: a live dense and rerank on another host or device gives different floats (finding 1).
- 35(d) (Draft:310) tests replay only for answer mode, with a stub.
- Fix: log the trace (scores, lane ranks, route, query tokens; ids, not text) and add a search-mode replay test.

### 14. Runtime tier changes contradict the immutable release that binds them
- Item 16 (Draft:135-139): an admin changes levels at runtime, records "the git commit of `access_levels.json`", and indices reload.
- Item 30 (Draft:242) makes `access_levels.json` part of an immutable, read-only release whose hash is `release_id`. Item 32 (Draft:281) says release files are read-only.
- After a runtime change, the logged `release_id` no longer describes the tier map in force, which breaks the "binds to one exact configuration" claim (Draft:160).
- Fix: a tier-map change is a new release, or every record also logs the tier-map hash. Say how the server produces a "git commit".

### 15. Unreported conflict with PROJECT_CONTEXT on the deployment stack
- `docs/PROJECT_CONTEXT.md:213`, operator-confirmed target convergence 2026-10-26: 「部署借用 `/data/Dexmart/chat-bot` 的雲端做法（FastAPI、k8s）」.
- The draft rejects FastAPI and k8s (Draft:39, 51, 357; R6) without reporting the conflict.
- rag/CLAUDE.md:10 says to report document conflicts. Decision 12 keeps 「推翻既有操作員決定」 with the operator.
- Fix: list it in "Repository facts" as a discrepancy. Either keep the PROJECT_CONTEXT direction, or put the change in the single operator list with the reasoning.

---

## MINOR

### 16. Item 39 reopens a decided effort level and misnames the fault-finder model
- Draft:335 proposes xhigh for Codex B and asks the operator. PIPELINE §八 5 (`PIPELINE.md:127`) and decisions 9 and 11 already settle A and B at high. Under decision 13 this is a mid-way process question.
- Draft:331 says "Fault-finder (Sonnet 5.5)". This review ran on Opus 5.5.
- Fix: drop the discrepancy bullet and correct the model.

### 17. Item 25 asks the operator the wrong question
- The split mechanics are benchmark design, which is claude_2's (decisions 12 and 13). The operator question is a different one: whether internal staff lookup logs can stand in for the approved final acceptance of 「真實客服／業務歷史紀錄（≥ 600 題）…工程部核對」 (`PROJECT_CONTEXT.md:210`). That would change an operator decision.
- Also, sending pool corrections to errata candidates (Draft:217) exposes pool text, which unblinds the pool.

### 18. Item 3 dependency claim
- `cryptography` is not "the only extra dependency". On CPython it requires `cffi` (and `pycparser`); verify against the pinned version.
- The hash-pinned file must list them. This is moot if finding 4 removes `cryptography` from v1.

### 19. Item 9 ALB header check is incomplete
- ALB signing keys are regional and shared by every ALB in the region.
- The check must verify the `signer` ALB ARN, `exp` and the `kid`-specific key, not only the ES256 signature (Draft:98).

### 20. Item 14's search-mode clause has no "no matching section" case
- `Dense.search` scores every allowed chunk without a threshold (`retrieve.py:706-714`), and search mode shows no Gate. Search always returns k hits, so "the same 'no matching section' page" (Draft:125) never occurs.
- Restate 34(c) for search mode as: route and evidence for a hidden-product question are the same as for an unknown-product question. This depends on the route filter wrapping `Analyzer.route` (`retrieve.py:168-176`), since `product_registry.json` is frozen in `llm1.CODE`.

### 21. Unbounded per-query caches in frozen code
- Three caches keep question-derived state for the life of the process:
  - `_norm` (`retrieve.py:935`), `lru_cache(maxsize=None)`;
  - `_ident_rx` (`retrieve.py:945`), `lru_cache(maxsize=None)`;
  - the `_rr_scorer` pair store, which grows with every new question (`retrieve.py:1578-1586`).
- They grow without bound and keep question-derived data outside the retention policy.
- The 30-minute memory check (Draft:325) will not see this. Add a restart policy or a long-run check.

### 22. The manifest misses flags and guard inputs
- Answer mode must pin `gate2` (DEV CANDIDATE, default off, PIPELINE §八 2) and the Lookup-1 flag (default `lookup=False`). It must refuse flags that are not ADOPTED (追加 6, `PIPELINE.md:64`).
- Guards 3(a)–(c) read `LLM1_freeze.json`, `LLM1.json` and the stored dev LLM outputs (`package.py:53-62`). Item 30's release contents (Draft:242) omit them, so a release built as specified fails the guard.

### 23. "Public pieces" wording (item 4)
- Composing `retrieve()` also needs private helpers: `_rr_scorer`, `_rr_model`, `_encoder`, `b3_lane`, and the Gate `path` dict that `gate_live` compares (`retrieve.py:2252-2266`).
- Name them in the spec. L3 parity does not exercise the subset code path at all, so state that 34 is the only evidence for it.

---

Counts: BLOCKER 2, MAJOR 13, MINOR 8.

**Verdict: NOT READY — revise to rev 2 before Codex review A.** Blockers: (1) the search-mode path does not run on CPU, because live rerank is iGPU-only; (2) real staff logs reach claude_2 against PROJECT_CONTEXT:210 and PIPELINE rule 7.
