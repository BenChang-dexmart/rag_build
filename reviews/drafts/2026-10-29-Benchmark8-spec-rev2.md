## Benchmark-8（Gate 行為盲測＋CANopen／MIT 事實封存題）— two sealed blind sets: Gate behaviour (part A) and factual (part B)

> **DRAFT rev 2, not approved.** claude_2 2026-10-29. Rev 1 was reviewed by the fault-finder (`reviews/2026-10-29-Benchmark8-spec.md`, 15 items) and by Codex review A (gpt-6-astra, high, `reviews/2026-10-29-Benchmark8-codexA.md`, R1–R4). The operator decided 10b–10e after both reviews (PIPELINE §八). This text becomes the spec only when the operator approves it into `docs/MILESTONES.md` with a date. The rev 1 → rev 2 mapping is at the end.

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
- **D-b: documentation reconciliation, for operator ratification. This is not a new choice.**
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
