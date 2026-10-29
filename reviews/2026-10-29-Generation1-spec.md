# Generation-1 spec — fault-finder review (rev 1)

- Date: 2026-10-29
- Reviewer: fault-finder agent (fresh context). Model: **Opus 5.5**. Draft item 30 (line 368) says the fault-finder is "Sonnet 5.5", and Planned order 2026-10-25 #4 says Sonnet 5.5 too, so this mismatch is recorded here.
- Draft: `/data/tmp/claude-1000/-data-Dexmart-rag/df4e50a7-2a0f-426c-ae92-5a8d78e39878/scratchpad/generation1-spec.md` (416 lines), sha256 `aa846b20338e04106490f1be91674bc8c6d617d1e7799790998d3dff64cc68b5`
- Read: rag/CLAUDE.md, docs/PIPELINE.md (all), docs/COLLABORATION.md (decisions 1–12), docs/PROCESS-ISSUES.md, MILESTONES LLM-1 / Package-1 / Benchmark-8 / Lookup-1 / Planned order, `package.py`, `package2.py` (untracked), `llm1_host.py`, `docs/LLM1-models.md`, `eval/results/LLM1.json`, `eval/results/Package1_dev.json`, `product_registry.json`. No sealed file was opened. Dev counts were computed by id and label only, with no question text.
- "Line N" means a draft line number.

## Findings

### BLOCKER

**1. The dev eligibility rule in the pick cannot be met by any configuration, so the stage stops at item 20(e).**
- Evidence:
  - Line 158 defines answered over gold PASS, requiring `final` PASS. Line 246 requires "answered ≥ 0.95 is met (Wilson lower bound) over dev gold PASS".
  - The frozen packages (`eval/results/Package1_dev.json`, computed here by id and label) contain 469 dev gold PASS questions: dev 244, dev_en 79, dev_v5 146. Only 452 have `final` PASS (239 / 73 / 140). The other 17 are 10 ABSTAIN and 7 CLARIFY, all upstream of generation and frozen (line 18).
  - The best case for any generator, with zero D9, zero `GEN_INSUFFICIENT` and zero parse stops, is 452 / 469 = 0.964. Its Wilson lower bound is **0.9427 < 0.95**. "Met" needs ≥ 455 / 469.
  - The LLM-1 (c) style denominator does not help. Gold PASS+CLARIFY gives (452 + 21) / 493, with Wilson lower 0.938.
  - So no configuration is ever dev-eligible. Item 20(e) (line 254) stops the stage, and part B is never scored.
- Fix: before freeze part 1, compute the ceiling from `Package1_dev.json` and restate the dev gate. Options:
  - (a) judge a **generator-conditional** answered rate over gold-PASS packages with `final` PASS (n = 452), reporting end-to-end answered beside it;
  - (b) use "not not-met" for the end-to-end line on dev, the LLM-1 precedent of point thresholds on dev;
  - (c) both.
- State the 17 upstream losses in every report.

**2. Part B results are read before Generation-1 freeze part 1 and part 2, through the Lookup-1 blind diagnostics.**
- Evidence:
  - Line 212: "Lookup-1 item 19 blind diagnostics on parts A **and B** (false triggers, trigger recall, row recovery, unresolved counts) are reported once, after Gate-2 is scored". Gate-2 is scored after boot 1 (lines 208–210), which is the first of up to 3 dev boots (line 328).
  - Freeze part 1, holding the prompts, the C1–C7 checker, the G1a rule and the pick rule (lines 259–266), and freeze part 2 come later.
  - Trigger recall and row recovery on part B need part B gold (`relevant_chunk_ids`, eligibility keys) and part B outputs. That contradicts line 215 ("Nothing is read locally until freeze part 2 is committed") and line 268.
  - Reading part B row recovery or trigger failures before the C4/C5 checker and the lookup prompt rules are frozen is tuning on blind results. Lookup-1 item 19 also lists "F15–F16 answer-level factual errors" as part of the same once-only report.
- Fix: split item 16. Part A diagnostics may follow Gate-2. **All part B diagnostics wait until after freeze part 2**, in the p7 analysis, scored once with the generation results. Add a guard test: part B or v8 keys are refused by the diagnostics CLI until part 2 is committed.

**3. claude_2 adopts Gate-2 (line 210, choice G-9), which overturns a recorded operator rule.**
- Evidence:
  - PIPELINE.md:146: 「Gate-2 採用規則（盲測上全部成立才建議採用；**採用仍要操作員核准**）」.
  - MILESTONES Benchmark-8 item 17: '"Met" means "recommend adoption". Adoption still needs the operator (decision 7).' Both are operator-approved texts.
  - COLLABORATION decision 12 keeps 「推翻既有操作員決定」 for the operator.
  - rag/CLAUDE.md says spec text in MILESTONES changes only with operator approval, and that doc conflicts are reported rather than resolved by picking a side.
  - Lookup-1's "ADOPTED by claude_2" (Lookup-1 item 18g) is no precedent: no earlier operator rule required operator approval for lookup adoption.
- Fix: met → "recommended; operator approves". Run dev scoring with Gate-2 as a flagged experimental setting (decision 7), or ask the operator once to ratify claude_2 adoption for Gate-2 and record it with a date. Until then, `gate2=True` cannot be "the Generation-1 default".

### MAJOR

**4. Re-quantised or E2E builds can be adopted, but the sealed scores never measure them.**
- Evidence:
  - Line 18: every upstream-changing run is `E2E`, "information only". Line 143: an eligible re-quantised build is "adoptable only through item 20".
  - Part A and part B packages are built at boot 1 from **gemma FP8** LLM-ID and LLM-ANS outputs (lines 209, 215). If the pick is C-L4 (4-bit ID/ANS) or A/B-CPU (GGUF ID/ANS), p7 scores the picked generator on packages its deployment would not produce.
  - Its Gate behaviour was never blind-tested: part A ran on FP8 outputs.
  - This conflicts with fixed rule 9 (「每段用封存題判一次」) and decision 7 (盲測通過 before adoption).
  - The parity check (lines 137–141) also omits LLM-1 (a) contamination, (d) ABSTAIN recall, v2-dev (c), and gold CLARIFY → PASS flips. The last is the wrong-product (H1) risk.
- Fix: either (a) make E2E ID/ANS builds report-only in Generation-1, with the pick restricted to frozen FP8 ID/ANS stacks (R-L40S, D-L40S, or any host that runs them unchanged), or (b) produce sealed part A and part B ID/ANS outputs for each eligible E2E build at the sealed boot and score the pick on its own packages. Add CLARIFY → PASS = 0 and LLM-1 (a)/(d) to the parity conditions.

**5. D-L40S latency is borrowed from R-L40S, but the rules forbid estimates. D-L40S is also the likely cost winner.**
- Evidence:
  - Line 124 says D-L40S takes "latency from R-L40S plus a CPU / RAM note".
  - Line 232 says "Not measured … never as an estimate", and line 249 says '"not measured" is not eligible'.
  - g6e.xlarge (4 vCPU, 32 GiB, unverified) has half the CPU and RAM of the measurement host. BM25, the T48 CPU-side work and the vLLM host process are all affected.
- Fix: measure D-L40S. The operator can stop the instance, change its type and start it (OA list). Otherwise, emulate it on the g6e.2xlarge with `taskset` to 4 vCPUs and a cgroup memory cap, labelled "proxy". State which label is eligible.

**6. The tie rule treats a non-significant McNemar result as equivalence.**
- Evidence:
  - Line 252 calls a config "tied" when McNemar shows no significant difference. Line 253 then picks the cheapest tied config.
  - On n ≈ 450, a config 3 points worse on correct rate, with about 47 discordant pairs split 30 / 17, gives p ≈ 0.08. That counts as "tied" and wins on cost.
  - With up to about 10 configurations (line 150), the chance that some much worse cheap config ties grows.
  - "Factual-error count ≤ best + 1" compares counts over different answered denominators.
  - This works against the operator's stated priority on accuracy (decision 12: 「回答跟正確性可以很高」).
- Fix: pre-register a non-inferiority margin δ, for example 2 points, and require the upper bound of the paired 95 % CI of (best − candidate) correct rate to be ≤ δ. Compare factual-error **rates** with a margin. Record δ and its rationale in freeze part 1.

**7. Latency is used to eliminate configurations, and the basis for "cheap server" is not recorded.**
- Evidence:
  - G-4 (line 396) and item 18 (line 231) make p95 ≤ 15 s an eligibility filter.
  - D2 (PIPELINE.md:107) says 「延遲只報」. PROCESS-ISSUES #6 says 「在那之前延遲只報不判，不用它淘汰模型」 until the operator or IT decides production hardware. D1 (T48 + 15 s) is a budget, not a ruling that latency eliminates models.
  - Settling D1 vs D2 / #6 is claude_2 choosing between operator decisions (decision 12 reservation; rag/CLAUDE.md "report differences").
  - Line 5 ("The operator prefers a cheap server") and G-5 have no dated source in the repo. A grep of docs/ finds nothing.
  - The operator's recorded 2026-10-27 input says hardware tiers 「不是現在要考慮的 公司會有預算處理的」 and asks for the best-quality config first.
- Fix: cite the cheap-server statement with date and wording, adding it to COLLABORATION or MILESTONES. If no such statement can be cited, rank by correctness first and show cost as a column. Report D1 compliance as a column, and list "latency as an eliminator" as a one-line operator question, or reference an explicit operator statement.

**8. Memory fit is not budgeted, and several configurations probably cannot be built as written.**
- Evidence:
  - Sizes from docs/LLM1-models.md: gemma FP8 weights are 28.64 GB. T48 in one process is 8.24 GB (GPU-1 S4).
  - On R-L40S (48 GB), the frozen ID/ANS model and any other generator must be resident together for the live latency run (line 225: "One process holds retrieval, LLM-ID/ANS and the generator").
  - qwen3.6-27b FP8 (about 28 GB) plus gemma 28.64 plus T48 8.24 is well over 48 GB. So the ceiling model cannot have a production-policy latency, cannot pass line 249, and line 148's "unless it is the only one meeting item 20" can never apply.
  - An 8B FP8 generator plus gemma plus T48 plus two KV pools at `max_model_len` 16384 (llm1_host.py:46) is also tight.
  - C-L4 (24 GB) needs gemma 4-bit (about 14–15 GB for 25.2B params, unverified) plus T48 8.24 GB plus KV for 16k context, which leaves little or nothing. The "small generator if memory allows" clause (line 125) is effectively impossible.
- Fix: add a pre-run memory table (weights + KV at the max context used + T48 + runtime overhead) per configuration, built from official file sizes. Drop or relabel configurations that cannot fit, and label every L4, 4-bit or g6e.xlarge figure "unverified" until checked.

**9. Item 1's justification ("exactly the ANS input … the same evidence the decision was bound to") is wrong for packages with lookup rows.**
- Evidence:
  - Under Lookup-1 item 15, stored verdicts are bound to `binding_sha256` (documents only). Packages with rows get `ANS_BINDING_STALE` and `scope: documents`. The Lookup-1 prototype has 76 of 547 such packages.
  - The ANS input that produced the decision did not contain the lookup rows (llm1.py:104 keeps `chunks[:GATE_N]`).
  - Feeding all 24 rows to the generator while C5 (line 88) forbids every lookup claim without G1a invites lookup-based claims. Those claims fail C5, go to rewrite, and then D9 ABSTAIN, which pushes answered down (see finding 1).
- Fix: correct the sentence. Under G0 / `scope: documents`, either omit lookup rows from the generator input, or include them with an explicit "context only, not citable" marker, and measure the D9 rate on the 76 dev packages both ways as a dev experiment.

**10. G1a has no implementation home: `package2.py` must stay byte-unchanged, yet G1a changes `scope`.**
- Evidence:
  - Lines 18 and 336 say `package2.py` stays byte-unchanged.
  - Line 193 says that if the fresh full-binding verdict is not "no", "`scope` becomes `\"package\"`".
  - `package2.py:123` sets `scope = "documents" if vrows else "package"` unconditionally, so "scope becomes package" is a change to a v2 package field produced by frozen code.
  - Lookup-1 line ~1699 also says a lookup-supported rule needs fresh ANS "that **names the asked attribute and its conditions**". The draft's G1a reuses the frozen LLM-ANS prompt, which returns only answers / partial / no, and it accepts "partial" as authorisation.
- Fix: define G1a as a separate, versioned authorisation record that `generate.py` / `answer_check.py` consult, for example `g1a.authorised = {full_binding_sha256, submitted_digest, verdict}`, without mutating the package. Require verdict == "answers", not just "not no", or state why "partial" suffices. Either meet Lookup-1's "names the attribute" condition or state that this G1a is weaker than what Lookup-1 described.

**11. Part B serves two decisions, and the G1a rule's outcome order and vacuity floor are missing.**
- Evidence:
  - G1a is decided on Benchmark-9 plus F15–F16 (lines 201–204), using part B outputs. Part B is also the once-only score of the pick (line 214).
  - The draft does not say whether the pick's headline part B row runs with G1a on or off, or whether dev scoring (p4, line 320, "fresh G1a ANS for dev packages") ran with G1a on.
  - If dev and part B ran with G1a on and G1a is then "not met", the scored configuration is not the deployed one.
  - The order of outcomes is not given (uncertain vs not met: line 204 vs line 202). Benchmark-8 item 17 pre-registers an order.
  - "Not met if any gold ABSTAIN / CLARIFY identifier question gets an answer with a lookup claim" is vacuous if few v9 questions reach `final` PASS with rows. That is likely, because the Gate abstains or clarifies first, and there is no E < 3-style floor for v9.
- Fix: fix in freeze part 1 that the headline part B row is G0 (lookup claims blocked), with G1a as a paired secondary row. Pre-register the outcome order (feasibility → hard violation → benefit). Add a floor: uncertain if fewer than k (for example 5) v9 questions reach `final` PASS with lookup rows.

**12. Benchmark-9 "identifier CLARIFY" does not match the system's CLARIFY semantics or the R2 template.**
- Evidence:
  - Line 196 defines gold CLARIFY as "answer differs by drive family, PDO-mapping mode or CiA 402 mode".
  - Benchmark-8 item 4a defines CLARIFY as "No product is named, and the answer depends on which product is meant". The Gate's CLARIFY comes from product ambiguity (`_multi`).
  - CANopen chunks have `product_id: null`, and drive families are not registry products (Lookup-1 item 3).
  - R2 (line 109) asks "Which product are you using?", which is wrong for a CiA 402 mode question.
  - So gold CLARIFY in v9 is structurally unreachable by the Gate, and the reply is mis-worded. GEN-4 cells for it measure a label convention, not behaviour.
  - Benchmark-9 also lacks the "failure-informed design" disclosure that Benchmark-8 part A carries, even though its classes were chosen with Lookup-1's dev falsifiers in view (bv2-119 / bv2-121).
- Fix: re-scope the v9 "CLARIFY" class as "condition-dependent: a qualified answer is required". Score it on whether lookup claims carry the condition (C4), not on Gate CLARIFY. Or drop it. Add the disclosure line.

**13. Session feasibility: the dev and CPU workloads do not fit the 3 + 1 boot cap or the 21:30 deadline, and the CPU fallback contradicts item 25.**
- Evidence:
  - p4 (line 320) runs every model × quantisation: gemma FP8, GGUF Q8_0 / Q4_K_M and 4-bit; 2 small models × FP8 / Q8_0 / Q4_K_M; and qwen3.6-27b. That is about 11 builds, each over about 468 `final`-PASS dev packages, with claims (768 max tokens) plus render plus rewrites, at batch 1 for determinism.
  - The ANS input tokens alone are p50 2,098 and max 8,867 (LLM1.json). No hours estimate is given. LLM-1's sessions were about 2 h for far fewer generated tokens.
  - Boot 1 also carries p0–p3 (cleanup, TMAX, live check, part A + part B + v9 sealed jobs).
  - Line 152 says a GGUF build with CPU agreement < 28/30 uses **CPU-produced outputs for dev scoring**. That means about 468 × 2+ calls on CPU, at the draft's own "tens of seconds" per prefill (line 135), so many hours per build. Yet line 329 limits the CPU session to p5–p6, which has no p4.
  - p5 parity on CPU (547 × ID + ANS per GGUF quant) is likewise many hours.
- Fix: add a per-phase hours table in the spec (requests × measured LLM-1 s/request, scaled by output tokens), cut the build matrix (for example one small model, one GGUF quant), allow p4 in the CPU session or make the CPU agreement fallback "report-only, build ineligible", and reserve boot 1 for p0–p3 plus one generator.

**14. Judge workload and cost are unbounded.**
- Evidence:
  - Line 176 uses two judges plus an adjudicator per reply, line 179 blinds across "replies of all configurations", and dev is scored per revision (line 70).
  - That is up to about 11 configs × about 468 answered × 3 revisions × 2 judges, roughly 30k fresh-context agent judgements before part B and the 547-question head-to-head.
  - No batch size, model-tier rationale or time budget is given.
- Fix: judge only the final revision for all configs, judge earlier revisions on a fixed dev subset (for example 100), batch replies per judge call, and state the agent-call budget.

**15. Part A and part B share sealed store `index/gpu-sealed-v7/`, which weakens the part-specific guards.**
- Evidence:
  - Line 209 puts part A outputs in `index/gpu-sealed-v7/`. Line 215 puts part B and v9 outputs in "`index/gpu-sealed-v7/` and `index/gpu-sealed-v8/`", without saying which goes where.
  - Part A is opened with only the Gate-2 freeze (line 268), and part B needs freeze part 2.
  - With one directory, the part A reader can open part B files. A same-user guard is only an assertion (Benchmark-8 item 15).
- Fix: use separate stores per set (for example `gpu-sealed-v7a/`, `gpu-sealed-v7b/`, `gpu-sealed-v8/`), each with its own freeze key, and test that the part A loader refuses part B keys.

**16. The preconditions and boot 1 ordering are inconsistent.**
- Evidence:
  - The preconditions are "all before freeze part 1" (line 20).
  - But boot 1 p3 (line 319) already needs part A, part B and Benchmark-9 sealed and the Gate-2 freeze committed, and that freeze includes Lookup-1 blobs "if Lookup-1 is adopted" (line 208). So Lookup-1 closure, v8 sealing and **v9 sealing** are all boot-1 preconditions.
  - v9 is written "in parallel with the dev work" (line 25). If it is late, boot 1 cannot run p3, which strains the 3 + 1 cap.
  - The OA-1 label is used for both Lookup-1's spot check (line 23) and boot operations (line 407).
- Fix: state "before boot 1" for (a)–(c) and define the fallback if v9 is not sealed by then (p3 without v9 and a separate short sealed job, counted against the cap). Rename the Generation-1 OAs to avoid the OA-1 clash.

### MINOR

**17.** `{products}` uses "display names from `product_registry.json`" (line 104), but the registry has only `aliases` and `source` per product. Specify which alias is shown.

**18.** Part A must run on the document path only (Benchmark-8 item 17, §八 3). Line 209 runs it through `package2` replay. State `lookup=False` for part A, or show that lookup cannot change any decision under G0 and pin the flag in the Gate-2 freeze.

**19.** `package.ReplayBackend` refuses non-dev questions (package.py:252), and `package.py` must stay byte-unchanged. Scoring part A, part B and v9 needs a new sealed replay backend module. It is missing from item 26, as are the `eval/benchmark.py` / `pipeline.py` entries for `holdout_v8_ident.jsonl` / `hi9-` and its `V9_EXPECT` scorer check.

**20.** C2 vs C3 conflict. C3 (line 81) allows a qualified claim naming a product while citing only protocol (`product_id: null`) chunks. But C2 (line 78) requires every model name or number in `product` / `condition` to occur in the cited evidence text, and a protocol chunk will not contain "PJI57". C3's allowance is therefore dead. C4 also requires `condition` to name a `section_path` element, so a section number like "17.10.7" in `condition` must pass C2 against cited text where it may appear only in the path. Define which fields C2 scans for lookup claims.

**21.** C2's lookup branch says "the cell whose header equals `lookup_field`" (line 78). But `answer_view.lookup` carries only `table_header` / `row_text` (Lookup-1 item 13), and headers can repeat (for example "Object Description | Object Description", Lookup-1 item 4). Say that the checker reads `cells` from `index/lookup.jsonl` by `record_id`, and how a duplicate header is disambiguated (for example by header index).

**22.** C4's "an attribute meaning default" (line 86) is free text classified "deterministically". Specify the keyword list, for example 預設/default/出廠, and test it.

**23.** Line 65 says the second step means "a weak model's prose cannot add facts". The render check only covers sentences containing numbers, units or identifiers (line 61), so non-numeric unsupported prose passes. Soften the claim and point to the judges (item 8).

**24.** Line 34 says "16384 covers today's p95". The dev ANS max is 8,867 tokens (LLM1.json). The real question is ANS input plus up to 24 lookup rows plus the claims prompt, so report that maximum. Line 135's "3–10k-token ANS input" overstates the input (p50 2.1k, p95 5.7k).

**25.** Zero tolerance for H1–H3 on dev as an eligibility gate (line 245): a single adjudicated judge H2 label, possibly noise, removes a configuration. Combined with finding 1, this raises the chance of 20(e). Consider requiring a re-judge of every H-label before it counts on dev.

**26.** On dev, "factual error is not 'not met'" (line 247) at n ≈ 450 answered allows about 5 errors (about 1.1 %), more than twice the 0.5 % target. Say so in the report.

**27.** PROCESS-ISSUES #4 says the one-command host script needs 「操作員核准「一條指令跑完整段」」. No recorded approval was found. List it explicitly as an operator action, not folded into OA-1.

**28.** The A/B-TCPU rows (line 128) are declared "not adoptable here". The CPU rows with T48 are pre-stated to miss D1 (line 132). Running them spends the single CPU session on rows that cannot affect the pick. Keep one measurement (20 questions) as the line itself proposes and drop the rest of the CPU matrix.

**29.** Item 23's factual-error McNemar on "answered pairs only" (line 294) conditions on both systems answering, which is a selection effect. Say so in the report next to the result.

## Verdict

Not ready for Codex review A: 3 BLOCKERs, all to fix before rev 2: dev eligibility unreachable (452/469, Wilson lower 0.943), part B read before freeze via Lookup-1 diagnostics, and Gate-2 adoption reserved to the operator. There are also 13 MAJOR and 13 MINOR findings.
