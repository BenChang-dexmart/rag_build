# Deploy-1 — Codex review A (spec rev 2)

- Date: 2026-10-29; model gpt-6-sol, effort high; repo commit 6ebcb49 (reviewed), handoff: scratchpad deploy1-handoff-A.md
- Draft sha256: b319a2db229dd0977f6d9bd4633a47915cece7185758a1e2ef376e8d10329463

Raw output, unedited:

## VERDICT — FAIL for spec freeze

Rev 2 is a sound basis for a **search-mode local pilot**, but its data-access and acceptance claims need correction before freeze. I reviewed the draft against repository commit `6ebcb49`; this is a pre-implementation design review, so no leak or operational failure has been observed.

## ACCEPT

- Separate tier stores, server-selected levels, and filtering before retrieval are the right direction. Keeping real use at L3 while testing other levels on synthetic data limits the immediate exposure.
- The ban on AI access to raw staff logs, human curation after programmatic de-identification, and operator approval before promoting real questions into `eval/` respect the approved data boundary.
- Search mode is honestly labelled as a non-frozen path. Answer mode stays off until Generation-1 has an accepted configuration on matching hardware. The local iGPU constraint is stated clearly.

## RISKS

- Process separation alone does not enforce tier isolation: the proposed workers share a service user and state root. Also, the existing LLM-ID prompt includes the **full product registry**, so merely supplying tier-specific chunks and stores would still send higher-tier product names and aliases to a lower-tier model ([`llm1.py`](/data/Dexmart/rag/llm1.py:90), [draft](</data/tmp/claude-1000/-data-Dexmart-rag/df4e50a7-2a0f-426c-ae92-5a8d78e39878/scratchpad/deploy1-spec.md:141>)).
- The draft promises that a hidden-product query and an unknown-product query return identical evidence. Restricting the route does not ensure this: BM25 and dense retrieval still receive different question text. The full-map classification may also treat the two requests differently in history or reports ([draft](</data/tmp/claude-1000/-data-Dexmart-rag/df4e50a7-2a0f-426c-ae92-5a8d78e39878/scratchpad/deploy1-spec.md:154>)).
- The sealed pool drawn from pilot requests is useful only as a reserved candidate pool. Its random split supplies neither independent factual labels nor approval to substitute staff lookup questions for the specified final acceptance set.

## REQUIRED CHANGES

1. **Close the AI-facing report boundary before real logs are collected.** The report retains technical identifiers derived from questions, manual section paths, and overlapping weekly and eight-week counts. Three requests from two users do not prevent a distinctive identifier from appearing or a small count from being inferred by comparing reports. Make an allowlisted aggregate export for AI access with no question-derived identifiers or restricted section text; test repeated releases and differencing with synthetic canaries. Keep the more detailed RD view access-controlled. Also enforce the raw-log boundary through file permissions and the export path, not policy text alone ([draft](</data/tmp/claude-1000/-data-Dexmart-rag/df4e50a7-2a0f-426c-ae92-5a8d78e39878/scratchpad/deploy1-spec.md:212>)).

2. **Narrow or substantiate the tier-isolation claim.** A lower-tier live LLM-ID call can receive the full product list; a worker running as `dexrag` can potentially open another tier’s store. The synthetic stub-generator test does not cover that path. For freeze, state that only L3 is approved for real serving and that lower-tier isolation remains unproven. Before enabling another tier, require tier-scoped product prompts and lookup data, filesystem isolation, and instrumented live tests covering every model input, response, log view, package, error, and export. Replace the impossible general evidence-equality test with a test for unauthorized content and observable existence signals.

3. **Make log integrity and deletion claims internally consistent.** `O_APPEND`, fsync, and a daily external anchor provide tamper evidence **after anchoring**; an app-user rewrite before that point can still be anchored as valid. The draft also promises “no deletes” while proposing deletion of whole day files for one person and re-anchoring, which removes other users’ records and breaks the original chain ([draft](</data/tmp/claude-1000/-data-Dexmart-rag/df4e50a7-2a0f-426c-ae92-5a8d78e39878/scratchpad/deploy1-spec.md:163>), [retention](</data/tmp/claude-1000/-data-Dexmart-rag/df4e50a7-2a0f-426c-ae92-5a8d78e39878/scratchpad/deploy1-spec.md:197>)). Define atomic day closure and anchoring, the detection window, and a deletion procedure that preserves an auditable record of what changed. Resolve the already-listed retention item O2 before 1b.

4. **Give 1b a decision it can support.** Two weeks, 200 requests, chain checks, and reports establish some operational reliability. They do not establish that staff found useful evidence; feedback is optional, and the exit rule has no quality review. Add a human-reviewed sample of real search results, with counts for relevant evidence, wrong-product evidence, missing evidence, and feedback coverage. Define attempted versus completed requests and report busy and outside-hours outcomes separately. Label 1b acceptance **search-mode local operations only**. A stub and 30 development questions cannot authorize live answer mode or full RAG go-live ([draft](</data/tmp/claude-1000/-data-Dexmart-rag/df4e50a7-2a0f-426c-ae92-5a8d78e39878/scratchpad/deploy1-spec.md:342>)).

## OPTIONAL EXPERIMENTS

- Test whether a simpler local search configuration avoids the iGPU service window while retaining acceptable evidence quality. Keep it experimental until measured.
- Defer the sealed pilot-question pool if its governance and curation cost delays the required local pilot.

## DO NOT CHANGE

Keep the frozen T48 retrieval, Gate fit, Package-1 decisions, and Benchmark-8 part A’s regression status. Keep AWS, SSO, and customer-tier serving outside Deploy-1.

## METRIC / BENCHMARK REVIEW

The proposed 547-question parity check tests implementation equivalence to the existing laptop path, not search quality or tier safety. Synthetic canary tests are valuable for catching leaks, but “0 observed” does not prove isolation across untested paths. At 200 requests, the ≤1% error rule permits two errors and has substantial uncertainty; report counts, denominators, and each status.

## OPERATOR DECISIONS

O2 remains necessary before real-name logging. O3 and O4 remain necessary before AI access to curated real questions or use of pilot questions in final acceptance. If the team intends search-only 1b to count as acceptance of the complete local RAG, that would relax [decision 14](/data/Dexmart/rag/docs/COLLABORATION.md:368) and needs the operator; otherwise record it as a search-mode milestone.

## NEXT RECOMMENDED STEP

Revise the four freeze blockers, then freeze and build 1a. Run the real-data pilot only after its log boundary and retention decision are settled; assess answer mode separately on hardware that can run Generation-1.
