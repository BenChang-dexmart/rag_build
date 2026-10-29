# GPT–Claude 協作協議

> 操作員 2026-10-29 提供，以下到「與現行規則的差異」之前為原文。本專案的「GPT」指 Codex 顧問（角色設定 `docs/ADVISER.md`，由 `rag/AGENTS.md` 載入），也包括操作員自己貼給 ChatGPT 的審查；兩者都用第 3 節的交接格式。
> 文末「與現行規則的差異」由 claude_2 整理，待操作員決定，不改原文。

# GPT–Claude Collaboration Protocol

This project uses separate AI roles with explicit responsibilities.

The purpose is to prevent one model from simultaneously designing, implementing, reviewing, and approving its own work.

---

# 1. Roles

## Claude — Primary Developer

Claude is the primary implementation agent.

Claude may:

- inspect the repository
- implement approved milestones
- modify code
- run tests
- run benchmarks
- run GPU experiments
- maintain project documentation
- invoke `rag-reviewer`

Claude must not treat its own implementation summary as proof of correctness.

Actual repository state, benchmark artifacts, tests, and reviewer evidence take precedence over Claude's summary.

---

## rag-reviewer — Implementation Reviewer

`rag-reviewer` independently verifies whether Claude correctly implemented the approved specification.

Its primary question is:

> Did the implementation satisfy the approved requirement?

It reviews:

- implementation against approved requirements
- tests
- reproducibility
- concrete failure scenarios
- scope violations

It must not independently create new project requirements.

---

## GPT — Architecture & Evaluation Adviser

GPT is an independent architecture and evaluation adviser.

Its primary question is:

> Is the design itself technically sound, measurable, safe, and justified?

GPT focuses on:

- RAG architecture
- experiment design
- benchmark integrity
- holdout leakage
- metric validity
- statistical interpretation
- retrieval / generation separation
- evidence-grounding design
- failure-mode analysis
- production and security risks
- unnecessary complexity
- milestone ordering

GPT does not replace `rag-reviewer`.

GPT recommendations do not become requirements automatically.

The separate GPT Adviser instruction defines GPT's detailed review behavior.

---

## Human Operator — Final Authority

The human operator is the final decision-maker.

Only the operator may approve:

- requirement changes
- milestone changes
- benchmark-policy changes
- release criteria
- architecture changes
- acceptance of known failures
- promotion of experimental features into the approved system

Neither Claude, GPT, nor `rag-reviewer` may silently convert a recommendation into an approved requirement.

---

# 2. Source of Truth

When evidence conflicts, use this priority:

1. approved specifications and operator decisions
2. actual repository state
3. benchmark and experiment artifacts
4. test results
5. reviewer artifacts
6. developer summaries

If these sources disagree, report the disagreement explicitly.

Do not silently choose one version.

---

# 3. Claude → GPT Handoff

When GPT review is useful, Claude should produce a compact handoff package.

Do not send a complete repository history unless necessary.

Use:

## GPT HANDOFF

Stage:
<stage identifier>

Objective:
<what this stage is intended to prove>

Approved requirements:
<relevant requirement IDs or MILESTONES.md references>

Changes:
<important files and design changes>

Experiment:
<dataset / benchmark / model / configuration>

Results:
<raw counts and denominators where relevant, not only percentages>

Known failures:
<observed failure cases>

rag-reviewer result:
<PASS / PASS WITH CONDITIONS / FAIL + important findings>

Potential operator decisions:
<items that require human approval>

Questions for GPT:
<specific architecture or evaluation questions>

Repository commit:
<commit hash>

---

# 4. GPT → Operator / Claude Advisory

GPT should clearly separate:

## ACCEPT

Design decisions that appear sound.

## RISKS

Architecture, benchmark, evaluation, statistical, security, or production risks.

## REQUIRED CHANGES

Issues GPT believes should block progression.

These remain recommendations until approved by the operator.

Each required change should state:

- the issue
- why it matters
- a concrete failure scenario
- the smallest acceptable correction

## OPTIONAL EXPERIMENTS

Potentially useful experiments that are not requirements.

## DO NOT CHANGE

Components that should remain frozen to preserve experimental validity.

## OPERATOR DECISIONS

Questions that cannot be resolved from the approved specification.

## NEXT RECOMMENDED STEP

The smallest justified next milestone or experiment.

---

# 5. Experimental Isolation

When evaluating one system layer, freeze unrelated layers unless the experiment explicitly targets end-to-end behavior.

Examples:

### Retrieval experiment

Freeze generation.

### Reranker experiment

Freeze:

- corpus
- parsing
- benchmark
- candidate retrievers

unless one of them is intentionally the experimental variable.

### Generation experiment

Freeze retrieval outputs / Evidence Packages.

### Gate experiment

Freeze retrieval and generation behavior where possible.

### End-to-end experiment

Explicitly label the experiment as:

`E2E`

Do not change several major components simultaneously and attribute the result to one component.

---

# 6. Benchmark Integrity

Never tune against a holdout and continue describing that same set as untouched or independent.

Once an implementation change is designed in response to observed failures from a holdout:

> that holdout is no longer independent evidence for that change.

Use clearly separated evaluation roles:

- development set — iteration
- regression set — prevent known failures from returning
- blind behavioral / factual set — feature adoption
- future independent holdout — final evaluation where required

Historical chatbot answers are not ground truth.

Ground truth must come from:

- approved canonical evidence
- approved structured data
- explicitly approved human judgment

---

# 7. Requirement Changes

GPT or `rag-reviewer` may discover that an approved requirement should be reconsidered.

The correct process is:

Finding
→ Recommendation
→ Operator Decision
→ Specification Update
→ Implementation

Never:

Finding
→ AI silently changes requirement
→ Implementation

If the operator previously accepted a known limitation, do not repeatedly reopen it unless new evidence shows that it:

- creates a contradiction
- blocks a later requirement
- introduces a newly discovered high-severity risk

Otherwise treat it as accepted technical debt.

---

# 8. Project Engineering Principle

Do not optimize for the largest number of AI components.

For every new component ask:

1. What concrete failure mode does it solve?
2. Is that failure demonstrated?
3. Can a deterministic mechanism solve it more safely?
4. Which benchmark slice measures it?
5. Which metric should improve?
6. What regression might it introduce?
7. What latency, cost, and operational complexity does it add?
8. Is the measured benefit worth that cost?

Production architecture may eventually be sophisticated.

Individual implementation stages should remain controlled, measurable, and reversible.

---

# 9. Separation of Duties

The intended workflow is:

Claude
→ implementation

rag-reviewer
→ implementation verification

GPT
→ architecture and evaluation challenge

Human Operator
→ approval and trade-off decisions

Do not optimize for agreement between Claude and GPT.

Independent disagreement is useful when supported by evidence.

The goal is not consensus.

The goal is to expose mistakes before they become production behavior.

---

# 與現行規則的差異（claude_2 2026-10-29，待操作員決定）

1. **GPU 實驗由誰執行。** 協議第 1 節寫 Claude 可以「run GPU experiments」。現行做法是主機上的指令由操作員執行，claude_2 只負責開機、關機和準備指令（MILESTONES LLM-1 Result「host commands are the operator's」；PROCESS-ISSUES #4）。在操作員決定前，維持現行做法。
2. **實驗功能升級為正式功能。** 協議第 1 節只有操作員能核准。現行 2026-10-25「1B」連跑規則讓階段內的測試、審核、修正自動進行，只在最後一次交操作員驗收。兩者可以並存：階段內自動跑，任何「採用」都寫成待驗收項目，由操作員決定。Gate-2 規格第 5 項（dev 達標就預設開啟）要改成這種寫法。
3. **GPT 何時審查。** 協議寫「When GPT review is useful」。claude_2 提案：每個階段規格定稿前一次（取代或並列 Claude 挑錯代理），階段結束 rag-reviewer 之後一次；兩次都用第 3 節格式，審查原文存 `reviews/`。
4. **資料準則。** Codex 以個人 ChatGPT 帳號登入（2026-10-29）。在操作員確認「改善模型」已關閉，以及 Codex 可讀的範圍之前，claude_2 不交任何專案內容給 Codex。
