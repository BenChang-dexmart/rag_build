# 現行分工（操作員 2026-11-10，取代下方 2026-11-05 版）

> 操作員 2026-11-10：「我之後想要改成全使用claude工作 除非我特別指派」。同日稍早：「用fable5.2去產品化這專案」。
> 操作員 2026-11-10 稍後：「fable5.2主控 由你去指派模型跟effort工作」→ 主對話（Fable 5.2）是主控；每件工作用哪個 Claude 模型、哪個 effort 由主控派工時決定，下表的模型／effort 是預設值，不是固定值；派工時在 TASKS 記下用了什麼。有自己定義檔的 agent（`sealed-judge`、`rag-reviewer`、`fable-planner`、`reviewer`、`haiku-worker`）照定義檔。
> claude_2 解讀：所有工作（規劃、寫程式、看圖、出題、評審、審核）都由 Claude 模型做；Codex 與 agy 只在操作員點名指派時使用。下方 11/5 版保留作紀錄，其中「規則」與「判決方法」未被本節改動的部分仍有效。

| 角色 | 模型／effort | 負責 | 不做 |
|---|---|---|---|
| 主控／PM（主對話，claude_2） | Fable 5.2 | 指派每件工作的模型與 effort、規劃、寫規格與 brief、評開發題、檢查評測計畫、跑 GPU、commit、TASKS、回報操作員 | 不改產品程式（含小修正），只改文件；理由：寫的人不評自己的成果 |
| 開發（Agent 工具，每次派工主控自選模型與 effort） | 預設：一般＝Opus 5.5 high（`general-purpose`，model opus）；卡關／難設計＝Fable high（model fable）；brief 明確、可自我檢查的例行修改＝Sonnet 5.5 或 Haiku 5.5 max（`haiku-worker`）；effort 依難度調高或調低 | 寫程式與測試 | 不評自己的成果；同一批檔案一次只交給一個開發者 |
| 看圖（對照 PDF 頁圖、讀圖表） | Opus 5.5；要兩讀時第二讀用 Sonnet 5.5（Fact-4 做法） | 讀圖、補標籤、核對頁面 | — |
| 出題（含封存題） | Opus 5.5 或 Sonnet 5.5 的獨立 agent，只看手冊與出題 brief | 出題、整理資料 | 不看檢索輸出與既有題目；出題者不當同一題組的評審 |
| 封存題評審（agent `sealed-judge`） | Opus 5.5 high | 驗收主評審；兩位互不相見的 `sealed-judge`（A／B）各判一次；只回報數量與題號 | PM 不看封存題文字 |
| 計畫者（agent `fable-planner`） | agent 定義（Fable 5.1 high） | 新階段規格動工前挑戰；修一輪後仍未達標時決定下一步 | 不改過關標準 |
| rag-reviewer | agent 定義（Fable 5.1 high） | 階段驗收前照規格審實作 | 不提新需求 |
| reviewer | Opus 5.5 high | 每次改程式後審程式 | — |
| 雜事 | Haiku max；需要判斷的 Sonnet high | 存檔、跑測試、計數 | — |
| Codex、agy | — | 只在操作員點名指派時 | — |
| 操作員 | — | 過關標準（門檻、通過規則、封存題使用）、最後 PASSED | — |

與 11/5 版的差異：
- 原本由 agy 做的「封存題事實錯誤把關」改由第二位獨立 `sealed-judge` 做（Fact-3、Fact-4 已是這個做法）；事實錯誤仍要兩次獨立判定才算（11/6 核准的判決方法不變）。
- 少了不同廠牌模型互查（11/5 A4 是 agy 抓到錯）。補償：開發、審程式、審階段、評審用不同 agent、彼此不看對方結論；要更強的交叉檢查時由操作員指派 Codex 或 agy。
- `codex_run.sh`、`agy_run.sh`、`AGENTS.md` 留著不刪，供指派時用。

# 2026-11-05 版分工（已由上方 2026-11-10 版取代；原標題：現行分工，取代下文第 1 節的角色與第 3–4 節的 GPT 顧問交接）

> 操作員 2026-11-05 以 /grill-me 決定。下文 10/29 原文保留作紀錄；與本節衝突時以本節為準。

| 角色 | 模型／effort | 負責 | 不做 |
|---|---|---|---|
| Claude PM（主對話，claude_2） | Opus 5.5 medium | 規劃、拆工作、寫規格與 brief、評開發題、檢查評測計畫、跑 GPU、commit、TASKS、回報操作員 | 不改程式（含小修正），只改文件 |
| Fable 計畫者（agent `fable-planner`） | Fable 5.1 high | (1) 新階段規格寫好、動工前挑戰規格與評測計畫；(2) 修一輪後指標仍未達標時決定下一步，PM 照做 | 不改過關標準 |
| Codex（主要開發，`codex_run.sh`） | 依任務選檔位（操作員 2026-11-05「好 你有辦法自己選擇模型切換嗎」）：dev = gpt-6.1-sol high（預設）、hard = gpt-6-astra high（卡關／難設計）、bulk = gpt-6-luna max（大量機械工作）；都加 fast。PM 每次派工自選 | 寫程式與測試 | 不評自己的成果 |
| agy 看圖（`agy_run.sh image`） | Gemini 4 Argon high | 對照 PDF 頁圖、讀圖表 | — |
| agy 出題／事實把關（`agy_run.sh text`） | Gemini 3.8 Flash high（Gemini Pro 額度組；agy 沒有可選的 Pro 型號） | 出題（含封存題）、整理資料、封存題事實錯誤把關 | — |
| agy 寫程式（`agy_run.sh code`） | Claude Opus 5.5 high（agy 自己的額度） | Codex 忙或額度不夠時接程式 | 同一批檔案不與 Codex 同時改 |
| 封存題評審（agent `sealed-judge`） | Opus 5.5 high | 唯一的驗收主評審；只回報數量與題號 | Claude PM 不看封存題文字 |
| rag-reviewer | Fable 5.1 high（agent 定義） | 階段驗收前照規格審實作 | 不提新需求 |
| reviewer | Opus | 每次改程式後審程式 | — |
| 雜事 | Haiku max；需要判斷的 Sonnet high | 存檔、跑測試、計數 | — |
| 操作員 | — | 過關標準（門檻、通過規則、封存題使用）、最後 PASSED | — |

規則：
- 開發題由 Claude PM 評；封存題由 `sealed-judge` 評，agy（text）只查事實錯誤，任一位判事實錯誤即算錯。
- 判決方法（操作員 2026-11-06「可以」，Fable reviews/2026-11-06-fable-next-steps.md；不改過關門檻）：回覆文字與前次一字不差（同題號＋同回覆的 sha256）就沿用前次判決；事實錯誤要兩次獨立判定才算，只有一次記「待確認」。
- 規格：過關標準只有操作員能改；其他規格條文與做法，卡關時由 Fable 決定（每次註明日期與理由，PM 回報時列出）。
- 寫程式的一方不評自己的成果；同一批檔案一次只交給一個實作者。
- agy 的三個額度獨立（Gemini、Claude＋GPT-OSS、Argon 週額度最少），Argon 只用在看圖。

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
- design, prepare, and analyze GPU experiments. Execution on externally controlled GPU hosts remains operator-controlled unless explicitly delegated. (wording changed by operator decision 2026-10-29 #6; was "run GPU experiments")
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

# 操作員決定（2026-10-29）

1. **Codex 資料條件**：「為所有人改善模型」確認關閉，**而且**公司政策允許使用這項外部服務，兩者都成立前不交任何專案內容給 Codex。操作員 2026-10-29 確認兩者都成立（「關閉,可以」）：個人帳號的「為所有人改善模型」已關閉，公司政策允許；Codex 從此可收第 2 項範圍內的內容。
2. **Codex 可讀範圍（最小化）**：預設只給架構與規格文件、審查需要的程式、測試邏輯、彙總結果（分子／分母、指標、失敗類別）、審核發現、commit 資訊。預設不給：PJI 原始 PDF 與原文、完整題庫、機密技術原文。需要例子時，先準備最少量的去識別或抽象化例子，問過操作員才擴大。
3. **模型與推理強度**：授權環境中最強的合適推理模型；一般審查 high。只有重大架構決定、封存題污染爭議、上線決定、資安與資料治理審查、互相矛盾的實驗結果、高嚴重度安全政策變更才用 xhigh。
4. **GPT 五點建議全部採用**：獨立的 Gate 行為盲測題、依嚴重度的驗收標準、完整 Gate 混淆矩陣、生成四段評估、先結構化 claims 再產生客人看的文字（寫進 `docs/PIPELINE.md`）。
5. **Gate 正確性 ≠ 客人端安全**：標準答案 CLARIFY、實際 ABSTAIN＋「請指定產品」記為混淆矩陣的 CLARIFY → ABSTAIN；可另外標「安全的行為錯誤／非高嚴重度分類錯誤」，但不能算正確。兩個概念在評估中分開呈現。
6. **GPU 主機**：Claude 準備指令、腳本、設定、預期輸出與驗證步驟；主機上的指令與開關機由操作員執行，除非明確委託（第 1 節已改寫）。
7. **實驗執行 ≠ 功能採用**：階段內實驗照核准的計畫自動跑（10-25「1B」仍有效）；功能可以測試、在實驗設定暫時開啟、產生結果、建議採用，但要操作員接受才成為預設。流程：dev 達標 → DEV ACCEPTED／採用候選 → 盲測通過 → 建議採用 → 操作員核准 → ADOPTED。
8. **Codex 審查頻率（分級）**：影響架構、題庫設計、評估方法、Gate 行為、生成政策、資安、資料治理、上線標準、重大檢索／重排變更的階段，審兩次：A 規格草稿後、定稿前；B 實作、測試、rag-reviewer 之後。例行或機械性的步驟只要 rag-reviewer 和一般階段審核，除非操作員要求。Codex 審查原文存 `reviews/`，註明階段、審查類型（A／B）、模型與推理強度、日期、commit。

# 操作員決定（2026-10-29，方向討論 1 之後）

9. **Codex 推理強度**：顧問審查（A、B）預設 high（「codex 用high當adviser」）；例行議題 high（「以後例行議題改用 high」）。決定 3 的 xhigh 情況仍適用，但要先問操作員。
10. 方向討論 1 的其餘決定（順序、盲測題組、Gate-2 採用規則）記在 `docs/PIPELINE.md` 第八節。
11. **Codex 模型（操作員 2026-10-29「幫我用sol 6 high好了 有點消耗太快了」）**：顧問審查改用 `gpt-6-sol`、推理強度 high（呼叫時 `--model gpt-6-sol --effort high`），取代決定 3 的「最強模型」（原 `gpt-6-astra`），以節省用量。
12. **結果導向授權（操作員 2026-10-29）**：「結果論 我要看到足以上線的客服agent(RAG)中間你怎麼做我不在乎 按照你認為最合理最符合高標準去實做驗證留下數據 優化思考繼續實做把問題處理好 沒有100％的RAG但我希望回答跟正確性可以很高」。解讀：各階段的規格細節、順序、測試、審核、修正、功能採用（依數據）由 claude_2 決定並記錄日期與依據，比照 2026-10-24「Spec details are claude_2's (delegated)」；MILESTONES 新階段規格以此授權寫入並註明。仍保留給操作員：GPU 主機上的指令與開關機（決定 6）、送資料到外部服務的新範圍、上線本身、以及推翻既有操作員決定。每階段仍照「測試 → rag-reviewer →（重大階段）Codex A／B → 審核原文存 reviews/」，結果與數據留在 `eval/results/` 與 MILESTONES Result。
13. **全權執行到最終驗收（操作員 2026-10-29）**：「接下來我不干涉你所有事情你幫我把事情做完等我驗收最終成果」。解讀：決定 12 的範圍延伸到中間驗收。各階段不再逐一請操作員標 PASSED，改由 claude_2 在審核（rag-reviewer、Codex A／B）通過後標「claude_2 ACCEPTED（待最終驗收）」；操作員最後一次驗收整體成果時，才把各階段改標 PASSED。中途不再問流程問題。仍然保留、不能代做：GPU／AWS 主機上的指令與開關機（決定 6）、預算與付費資源、送資料到新的外部服務、IT 事項（帳號、網域、SSO）、上線本身。這些事集中成一份清單，只在真的卡住時一次提出，其餘工作照常往前做。
14. **先本地、後上線（操作員 2026-10-29）**：「我們這邊先本地全部測試使用都沒問題再處理上線」。解讀：Deploy-1 的網站、登入、分級、紀錄、回饋、文件缺口報告全部先在本機做完並實際使用測試；AWS staging 與上線（Deploy-1 1b、1c 的雲端部分）延到本地驗收沒問題之後，屆時才需要 AWS 帳號、網域、SSO 等 IT 事項。評估用的 GPU 主機跑分（Generation-1、Benchmark-8 計分）屬於測試，不是上線，照決定 6 由操作員執行。
15. **主機偏好（操作員 2026-10-29）**：「不需要使用GPU機器吧 我們只需要一個伺服器可以塞模型進去不用這麼好的」，以及先前「有AWS可以跑」。解讀：上線主機以便宜為優先；Generation-1 實測只用 CPU、入門 GPU（L4 級）與參考配置的正確率和延遲，依數據加預算選擇；預算與付費資源仍是操作員事項（決定 13）。
16. **規則交給 claude_2（操作員 2026-10-29）**：「我定的規則忘掉 只要達到高品質企業級RAG」。解讀：
   - 操作員先前定的評估與流程規則，由 claude_2 依「高品質企業級 RAG」重新決定，每次改動都記日期與理由。包括：Gate-2 採用規則（§八 12–17）、盲測題下限與新穎性規則（10a–10e）、題數、21 題反問條件、OA-1 由誰抽查、各階段的驗收數字。≥95 % 有回答、≤0.5 % 答錯改為品質目標，不再是寫死的門檻；能證明多少就報告多少。
   - 品質與誠信底線不變，因為它們是「高品質」的一部分：盲測題不拿來調整系統；每個結果有原始數據與審核原文；不能證明的就寫不能證明；嚴重錯誤（答錯產品、捏造數值或引用）零容忍。
   - 安全與權限不變：CAN／硬體規則；不把公司資料送到未核准的外部服務；Codex 的資料範圍（決定 1–2）；GPU／AWS 主機的指令與開關機由操作員執行（決定 6）；預算、IT 事項、上線本身仍是操作員的事（決定 13）。
   - 中間驗收仍依決定 13，最後由操作員一次驗收。
17. **Codex 用量快用完（操作員 2026-10-29）**：「我codex要沒用量了」。claude_2 決定（決定 16）：
   - 暫停例行的 Codex 審查，直到額度恢復。原本排給 Codex A／B 的審查，改由一個獨立的 Claude 審查代理（新開、只讀、不帶實作者的結論）依 `docs/ADVISER.md` 的同一份角色與 §4 格式執行，原文照樣存 `reviews/`，並在標題註明「Claude 獨立審查（代替 Codex，決定 17）」。
   - 額度恢復後，Codex 只留給最重大的一兩次審查：Generation-1 最終 B 審查，以及上線前的整體審查。
   - `rag-reviewer` 照常。
18. **先做好 RAG，系統與上線暫停（操作員 2026-10-29）**：「系統跟上線營運 先不處理我要先做好RAG」。claude_2 解讀：
   - 暫停 Deploy-1：8 小時 soak（item 34）、`install.sh`、33(d4)/(g3)、1b pilot、O1/O2/O6/O7。1a 程式碼已完成，rag-reviewer round 5 通過，保持原狀，恢復時從 soak 接續。Deploy-2（AWS）不開始。
   - 專注 RAG 品質，依序：Generation-1（GPU boot1 起的生成與答案品質量測）、Benchmark-10（盲測題）、Gate-2 盲測。
   - 最終驗收清單中屬於系統與上線的項目（install.sh、Deploy-1 O 項、Deploy-1 條文修改、上線）延後；GPU 開機、預算／配置、H-5、H-6、chat-bot key 保留。
19. **有效率的審核（操作員 2026-10-29）**：「你不要雞蛋裡挑骨頭喔」「幫我有效率的review 一直重複review很消耗token也會拉長上下文」。claude_2 決定：
   - 只修會影響結果正確性、資料安全或隱私、或卡住流程的問題。
   - 每批改動只審一次；只有發現 🔴 時才追加一次，且只確認修好與否。
   - 審核者把完整報告寫進 `/data/tmp` 的檔案，只回短摘要；claude_2 用 `cp` 存進 `reviews/`。
   - 能實際執行驗證的（測試、試跑、parity），優先用執行驗證，不多做紙上審核。
   - `.claude/agents/rag-reviewer.md` 已照此更新（758cce0）。
   - 修正不製造新問題（操作員 2026-10-30「我覺得你一直修問題中製造新的問題」）：修之前先 grep 這條規則或函式的所有使用處，同類的一起改；改動只限問題本身，不順手改（其他想法只記錄）；每個修正附一個會在原問題與同類情況失敗的測試，最後以試跑等執行結果驗收。
20. **檢索先做到高品質，再進生成（操作員 2026-10-30）**：「我要把檢索做到完美高品質再到生成」。claude_2 解讀：檢索相關工作（`docs/RETRIEVAL-GAPS.md`）排在 Generation-1 boot1 前；Benchmark-10 正式跑是檢索盲測的前提，照常進行。影響：檢索一改，G0／Gate-2 凍結與已存 LLM-ANS 的綁定失效，生成量測在檢索定案後重跑；新檢索開關預設關閉，dev 達標後走採用流程（決定 7）；已計分過的 holdout（含已轉 dev 的 dev_v5）不能再當盲測證據。
21. **方向改為韌體客服 MVP（操作員 2026-10-30 會議）**：「主要以韌體客服agent為主,韌體資料都是公開資料可以丟進AI訓練也沒差,11/9給一個MVP」。操作員逐項確認（同日 grilling，「沒問題，開始」）：
   1. 範圍：MVP 只用 5 份新文件（`tech file/` 的 AFS-ENC-SpecSheet、BVP-SpecSheet、DEV-SpecSheet、ELV-UserManual、EV-UserManual）。公開資料，可以送雲端 AI，不在意被拿去訓練。
   2. 交付：2026-11-09，給公司內部客服與工程師；介面是簡單網頁聊天，回答附來源頁碼；能力是「問答加引用來源」。
   3. 流程：parsing → embedding → rerank 全部重做，直接採用先前實測 CP 值最高的組合（T48 路徑：BM25＋bge-m3＋m3-colbert，mxbai-rr-large 重排，gemma4-26b-moe 產品辨識），不再做模型選擇階段。寫答案先用本地模型。
   4. PDF 清理：Opus 5.5 規劃清理方式與檢查規則；Codex GPT-6-Luna（max 強度、fast）依規劃執行；最後抽查與原文一致。
   5. 驗收：Sonnet 出約 150 題、另一個代理驗證，一半開發、一半留到交付前盲測（不走 Benchmark-10 的封存與暗樁）。門檻放寬為 ≥ 90 % 回答、≤ 2 % 錯誤。
   6. 主機：MVP 在試用時段開 AWS L40S；不長期放在 GPU 主機。
   7. 成本：今天交 4 種方式（本地、雲端大模型、Google File Search、買中小伺服器自架）的 3 年總成本，每天 50／500／5,000 題三種用量。
   8. 停止：Benchmark-10 取消；PJI、CANopen、MIT 工作線暫停（決定 20 的檢索待辦一起暫停）；Codex 顧問可以看公開文件與程式碼（放寬 `docs/ADVISER.md` 的內容限制，僅限公開資料；公司內部資料仍不給）。
   9. 補充（同日第二輪討論，「沒問題，開始」）：
      - 範圍只處理內文、表格、公式；圖只留「[圖] 標題」與頁碼可引用，不抄圖內文字（「圖的文字說明先不要」）。
      - 150 題以查規格為主：數值約 60 %、意思（LED、警報、開關、參數功能）約 25 %、簡單設定約 15 %；寫法照外部客戶原話（口語、錯字、型號寫法不一）；先只做繁中。
      - 答案一句話加來源頁碼；手冊沒寫就說沒寫並建議轉工程部，不猜；沒說產品先反問，客服補型號後系統記住上一題重答（只做這一種接續）。
      - 手冊前後矛盾（`docs/pdf-issues-firmware-mvp.md` A 類）：兩種寫法都列並註明「手冊前後不一致，請洽工程部」，算答對；工程部回覆後走勘誤表。
      - 11/9 內部試用、之後開放外部。開放外部前另加：無關問題拒答、防引導亂答、轉人工入口；門檻回到 ≥ 95 % 回答、≤ 0.5 % 錯誤。
      - Codex 執行模型：gpt-6-luna、effort max、fast（service tier priority；操作員「gpt6 luna max "fast"」）。
22. **資料改為工程部完整手冊（操作員 2026-10-31）**：決定 21 清理的是 `tech file/` 的 5 份，但操作員「那些資料不是預期要清理的」，正確來源是 `驅動器手冊/驅動器手冊/`（「工程師給我完整pdf了」，27 份、943 頁）。同日 grilling 定案（操作員「筆電持續跑能做的 需要用GPU主機的時候再告訴我…主要先把清理資料給處理到好 後面事情很簡單」）：
    1. 範圍：27 份全收，中英文都放；AFS-ENC、ELV 拿掉（以工程師清單為準）；CANopen 中文 0115 與英文 0611 兩份都收（同一份的中英版），中文版用新標準重清，不沿用 `sources/canopen/`。EV-UserManual S0271 與 corpus_v2 同一檔（sha 相同），內文沿用、只補圖。決定 21 其餘（MVP 11/9、門檻、回答規則、AWS 試用時段、網頁聊天）不變；「沒有做不完這選項」。
    2. 清理：Codex（gpt-6-luna max fast）清與修，同時 5 個以上；Opus 把關（「我claude的額度可能不是很夠用了要留著一些」）。機械檢查清單（圖框、表格、標題）由程式自動產生，Opus 抽看；Codex 不寫關卡。順序：大份、表格多的先。每份一次獨立抽查（表格多的大份 Opus、小份規格書 Sonnet）；抽查錯誤由 Codex 修，機械檢查再過就收，不審第二輪。
    3. 圖：取代決定 21 第 9 項「圖不納入」。圖轉文字＋尺寸表與接線表（結構化）＋附原圖：機構圖抽尺寸、接線圖抽腳位／接線、波形圖只抽圖上印出的時間數值；每個抽出的數字與標籤都要在該圖的文字裡找得到，程式核對；回答用到圖時顯示原圖與頁碼。頁面影像檢索（ColPali 類）放 MVP 後。
    4. 中英：問什麼語言優先引用那個語言版；中英數值不一致時兩值都列、進工程部確認表。
    5. 確認表：`docs/pdf-issues-firmware-mvp.md`（A01–A42、B01–B63）作廢；全部清完後重出一份，一次交工程部。
    6. 題庫：Codex 出約 300 題，中英各半，一半封存；Opus 抽查答案與頁碼。舊 150 題作廢。
    7. GPU：筆電能做的持續做；要用 GPU 主機時告訴操作員，由操作員跑腳本並傳回資料。筆電只跑清理（操作員「筆電就單純跑清資料」）；建索引（embedding）、重排、產品辨識都在 GPU 主機跑 T48（「跑我們之前中間CP值最好的 品質不怎麼掉但是規格不用那麼高」）。
    8. 機密手冊（操作員 2026-11-01「機密的9份也交給Codex清理」）：首頁有機密聲明的 9 份（canopen-zh、canopen-en、cia402、oms1-ss、oms2-ss、omx-mit、rms1-ss-en、rms1-cal、bvp-com-en）也交給 Codex 清理，放寬決定 1–2 與 21 第 8 項「公司內部資料仍不給」，僅限清理工作。前提仍是決定 1：Codex 登入帳號的「改善模型」（model improvement）設定已關閉。
    9. 機密手冊的出題與 GPU（操作員 2026-11-01，回答 claude_2 的兩個問題）：Codex 也可用這 9 份出題（22.6）；這 9 份也可以上傳 AWS L40S 建索引、重排、產品辨識（22.7），用完關機。前提同 22.8。
    10. 機密手冊可用於回答（操作員 2026-11-01，回答 claude_2「9 份機密手冊能不能出現在回答裡」）：「可以 那資料夾文件全部可以」。解讀：`驅動器手冊/驅動器手冊/` 的 27 份（含 22.8 的 9 份機密）都可以被 MVP 檢索、在回答裡引用並顯示原圖與頁碼，對象是 21.2 的內部客服與工程師。開放外部客戶（21.9）時是否同樣適用，屆時再確認。
    11. 機密手冊可給外部模型稽核（操作員 2026-11-01，回答 claude_2「要不要記成決策 22.11：機密手冊可以給 GPT 做稽核」）：「那個資料夾的內容工程師告訴我都可以自由使用」。解讀：工程部已同意 `驅動器手冊/驅動器手冊/` 的 27 份可自由使用；22.8–22.10 對 9 份機密手冊的限制（只限 Codex 清理、出題、AWS、內部回答）解除，可交給 GPT 等外部模型比對與稽核（本次由操作員在 ChatGPT 用 gpt-6-sol 稽核全部 347 項註記；與 Codex 的 gpt-6-luna 是不同管道）。決定 1 的前提（帳號關閉改善模型）仍適用。22.10 末句「開放外部客戶時是否同樣適用」依此視為可以，正式開放外部前仍照 21.9 另加的防護。
23. **驗收標準（操作員 2026-11-02 grilling，「可以 寫入」）**：操作員請 claude_2 參照「Anthropic 製作線上客服」的標準，制定開發中、MVP、上線三層標準。逐項確認：
    1. 錯誤的定義：數值錯、意思錯、引用頁碼錯（該頁找不到答案）都算錯誤。
    2. 回答率：分母是全部題目（150）；可答題給出答案、沒講產品的題目反問、手冊沒寫的題目說沒寫並建議轉工程部，各自做對都算「有回答」。
    3. 開發中（內部指標，不當驗收）：檢索以嚴格命中（證據所在的 doc 與頁）為正式值，另列「答案出現在前 k 段」為參考。每題給回答模型的段數在 dev 上實測 6 與 10，取錯誤率低者（操作員選「dev 上實測 6 與 10 再定」）。
    4. MVP 初版（11/9，內部客服）：封存 150 題端到端，回答率 ≥ 90 %、錯誤率 ≤ 2 %（同 21.5）。高風險題不另設門檻（操作員「上線才要求 0 錯」）。
    5. 判分：獨立代理（沒參與開發、沒看過檢索輸出的 agent）先判，存疑題交操作員（操作員「結果回來你先判斷 有問題可以問我」）。
    6. 沒過門檻：只修通用原因（資料錯頁、檢索參數、提示詞），不針對題型或單題加規則（操作員「不要根據題目的類型去刻意去修改模型」）；用同一批封存題重跑；第一次分數永久記錄，重跑分數標「修正後」，兩者都列（操作員「沒有所謂的訓練看過題目沒差吧…問題就這麼多很難去生成」）。
    7. 上線（外部客戶）：先內部影子運轉 2 週，用真實客戶問題，每週抽約 50 題、累計 ≥ 200 題人工核對；回答率 ≥ 95 %、錯誤率 ≤ 0.5 %（同操作員 10-26 的兩個標準）；高風險題（接線、電壓、電流、保護設定）0 錯。抽檢由獨立代理先判，存疑交操作員。21.9 的外部防護仍另外適用。
    8. 抽檢量（每週約 50、累計 ≥ 200）是 claude_2 提出、操作員一併確認的預設。
24. **MVP 通過，封存題改為回歸題庫（操作員 2026-11-02）**：操作員轉貼 GPT 的 Production Hardening 計畫，並在選項中選「兩項都核准」與「先 trace，按證據最小修」。內容：
    1. MVP-3、MVP-4 標 PASSED（2026-11-02）。MVP PASSED 不等於可上線；上線仍照 23.7。
    2. 封存 150 題（`/data/mvp3-sealed/mvp3_holdout.jsonl`）改為 official regression benchmark：claude_2 可讀逐題內容、trace、依失敗案例改進、反覆重跑。run1 的 147／0 是第一次分數（23.6），永久保留；run2 起的分數是回歸結果，不再當作未見過題目的證據（同決定 20 的原則）。每次 run 用新的 `--run run<N>`，不得覆寫舊 run，並保存 commit、設定、模型與結果。
    3. 題目文字仍留在 `/data/mvp3-sealed/`、不進 git（MVP-3 item 5 與 `test_sealed_guards.py` 不變）；回歸測試以題號引用該檔（claude_2 決定，2026-11-02）。
    4. 範圍：先追 3 題「不完整」的實際原因（`docs/production-hardening/root-cause-3-incomplete.md`），按證據做最小修正；GPT 計畫其餘項目（結構展開、關係圖、exact lookup 等）等資料證明需要再做。決定 23.6「只修通用原因、不針對單題」照舊。
25. **中英版不一致以較新版次為準（操作員 2026-11-02）**：操作員「剛剛得知先以先版本為主」，確認選項為「以較新版次為主」，另一版的寫法「翻譯過去」。claude_2 解讀：
    1. 同一份手冊的中英文版內容不同時，回答採用較新版次的內容；問題是另一種語言時，把較新版的內容譯成問題的語言回答，引用頁碼指向較新版那一頁。
    2. 較新與較舊依各文件自己的改版紀錄（最後一筆的日期）判定；日期缺漏或互相矛盾的配對列為待確認，照現行做法兩版都列。判定表放 `docs/production-hardening/revision-pairs.md`。
    3. 語料原文不改（PDF 印錯保留原文、只加標註的規則照舊）；這是回答時的規則，不是改寫手冊。`[手冊疑似錯誤]`、`[手冊不一致]`（同一份內部前後矛盾）、`[待確認]` 不受此規則影響。
    4. 工程確認表回覆後，個別項目以工程部決定為準，高於本規則。
    5. 操作員 2026-11-02 依原始檔修改時間補判：「DEV 通訊手冊 英文去年 中文前年  EV 規格書 SS去年 EN前年 BVP 規格書 同日差一分鐘而已」。DEV 通訊手冊以英文為準、EV 規格書以中文為準；BVP 規格書視為同一版，7 處差異是翻譯差異，兩版都列並交工程部。

26. **MVP 先採用 AI 預審建議（操作員 2026-11-02）**：操作員「我覺得都先採用反正只是MVP而已」。claude_2 解讀：
    1. 工程確認表（`docs/engineering-confirm-v2/engineering-confirm-v2-ai-checked.xlsx`）中 GPT 給出建議值、Codex 核對過的列（文件可直接證明 24、低風險推論 43、高風險推論 57），MVP 回答先採用 GPT 的建議值。
    2. 推論列（低風險、高風險）回答時仍附一句「依手冊前後文推定，尚未經工程部確認」；文件可直接證明的列不附。這是揭露，不擋回答（claude_2 決定：錯誤率門檻 ≤0.5 %，接線與位址答錯代價高）。
    3. 工程部必答 18 列沒有單一建議值，照現行做法兩值都列、建議洽工程部。
    4. 語料原文不改；決定 25.4 照舊：工程部回覆後以工程部為準，回答改成正式值並拿掉提醒。
    5. 範圍：MVP。上線前是否仍要工程部勾選高風險 57 列，列為操作員決定。
