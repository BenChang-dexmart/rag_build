## Deploy-1（內部查詢，本機先行）— internal staff web app on this machine, behind login: search mode, append-only audit log, feedback, aggregate-only doc-gap report, access tiers built as separate per-tier stores; answer-mode contract ready for Generation-1 (**DRAFT rev 4 — for freeze**, 2026-10-29, claude_2; **not accepted**. Rev 4 applies the 4 targeted edits of Codex review A2 `reviews/2026-10-29-Deploy1-codexA2.md`; see the "Codex A2 change → resolution" table. Rev 3 is archived at `reviews/drafts/2026-10-29-Deploy1-spec-rev3.md`. History: Rev 2 followed fault-finder `reviews/2026-10-29-Deploy1-spec.md`; all 23 findings are addressed. Rev 3 follows Codex review A `reviews/2026-10-29-Deploy1-codexA.md` (FAIL, 4 required changes); all 4 are applied. Both closing tables show how. Rev 2 is archived at `reviews/drafts/2026-10-29-Deploy1-spec-rev2.md`.)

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

(pending.)
