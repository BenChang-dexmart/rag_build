# Dexmart Customer Support RAG / Agent — Project Context

> 操作員提供，2026-10-20。每次新 session（主 Claude、developer agent、rag-reviewer）都先讀本檔與 `docs/MILESTONES.md`。
> 本檔是設計原則與已核准決策；目前實作狀態以 repository 為準，兩者不一致時明確回報差異。
> 公司現行 chat-bot 的參考 clone 在 `../chat-bot/`（來源 `Dexmart-electronics/chat-bot`，2026-10-21 clone 時 `main` 為 `33e5abb`）。只供參考現況，不在那裡改程式；要看最新狀態先 `git -C ../chat-bot pull`。它是前任 IT 做的：資料處理、檢索與生成全部交給 Gemini File Search（Google 代管），自己沒有建 RAG。本專案從頭處理資料、檢索與向量資料庫，之後用本地端 LLM 生成（操作員 2026-10-22）。

你現在接手的是一個企業級客服 AI 系統重構專案。

目標不是做一個「可以聊天的 RAG demo」，而是建立：

Evidence-Grounded Customer Support Agent

服務對象是外部客戶，domain 為馬達、驅動器、關節模組、CANopen、控制參數與技術 troubleshooting。

**不要把我們現在的簡單做法當成最終架構，也不要因為知道最終架構就提前把所有東西實作進來。**

==================================================
一、最高層設計原則
==================================================

1. Evidence First

產品規格、數值、測試結果、認證、Error Code、參數等公司事實，
必須有可追溯 evidence。

沒有 evidence 不可以依靠 LLM 常識補答案。

2. No Evidence != Guess

資料不足時，系統要依情況：

PASS
CLARIFY
ABSTAIN
ESCALATE

四者語意：

PASS:
證據足夠，可以回答。

CLARIFY:
不是資料不存在，而是客戶問題缺少必要條件，例如：
「額定轉矩多少？」但沒有指定產品。

ABSTAIN:
知識庫沒有足夠資料，直接表示目前無法確認，
不一定需要人工。

ESCALATE:
問題需要工程、業務或真人進一步處理，例如客製、高風險工程決策、
正式報價、正式測試確認等。

不要把 ABSTAIN 與 ESCALATE 合併。

3. Deterministic Before LLM

能使用：

- regex
- metadata
- exact lookup
- SQL / JSON
- Product DB
- rules
- BM25

確定解決的問題，不要優先交給 LLM。

例如：
產品規格、OD index、CANopen object、parameter lookup
應優先 deterministic lookup。

4. RAG != Entire Agent

RAG 是 Knowledge Retrieval subsystem。

完整客服系統未來是：

Customer
→ Context
→ Intent / Entity
→ Router
→ Structured Tools / RAG / APIs
→ Evidence QC
→ Evidence Gate
→ Generation
→ Validation
→ Customer / Human

不要把 Vector DB 或 Retriever 當成整個 Agent Architecture。

5. Canonical Evidence 與 Search Representation 必須分離

永遠不要為了搜尋方便修改 canonical evidence。

例外（操作員 2026-11-23）：手冊誤植若能由舊版、未改版的另一語言版、或同份手冊的規則／其他頁清楚說明正確值（只有一種合理讀法），canonical evidence 收錄正確值，並在同處保留「原印 X，依 Y 修正」註記；每筆修正記在 `docs/manual-fixes-*.json`（頁碼、原文、依據）。無法判定的維持原文並標「手冊不一致」。

例如：

原文件：
「額定电压」

canonical evidence 必須保持：
「額定电压」

search representation 可以加入：
「額定電壓」
「rated voltage」

加註（2026-10-20，操作員核准）：

canonical evidence 的基準是原始 PDF，markdown 只是轉檔結果。
經核對，PJI78 PDF 原文是繁體「額定電壓」；markdown 的「額定电压」是 docling 轉檔錯誤，
已在 conv2 版修正（見 sources/pji78/A0-20260507-conv2/CONVERSION_LOG.md）。
上例仍說明原則：若原文件本身就是「額定电压」，canonical 必須保持原樣。
轉檔錯誤可修正並記錄；PDF 本身的錯不修改（MILESTONES 決定 20）。

同樣：

PJI57 / OMJ1
Nm / N.m / N·m
μH / uH
不同 hexadecimal notation

都是 retrieval normalization / expansion，
不應修改來源 evidence。

6. Metadata enrichment 可以存在，但不能偽造 source text

例如 dexmart-can section file 的 file header：

§9 參數說明

可以成為：

section_title = "9 參數說明"
section_title_source = "file_header"

但如果原始正文沒有：

## 9 參數說明

則禁止人工把這行插入 canonical chunk text。

Search metadata != evidence text。

7. Provenance 比 corpus size reduction 更重要

不同文件或 section 即使有完全相同文字，
也不能因為 text hash 相同就隨意刪除。

因為：

same text
!=
same provenance

需要保留：
document
revision
section
page precision
source path
source hash

8. Security / visibility 必須在 retrieval 前處理

不能把 internal / restricted 資料先送給 LLM，
再靠 prompt 叫 LLM 不要講。

External customer request：
只能 retrieve 被允許的 evidence。

Access control before retrieval, not after generation.

9. 每個 Retrieval enhancement 都必須經過 benchmark / ablation 證明價值

不要因為某技術看起來先進就加入 Production。

正確順序：

baseline
→ 加一個 feature
→ benchmark
→ 比較 metrics
→ 決定保留或移除

==================================================
二、目前實際完成狀態
==================================================

目前沒有：

- Anthropic API
- LLM API integration
- vector DB
- reranker（2026-10-26 更新：已有 gte-rr，本機內顯，前 10 筆重排，已在答案路徑；見 MILESTONES Rerank 段）
- LangChain
- LangGraph

也不要因為「企業級」三個字就提前加入。

更新（2026-10-23，操作員核准）：S8 已有 dense retrieval 實驗 lane（本機 embedding 模型與 Gemini embedding API，向量存在 `index/embeddings/`，以 stdlib cosine 檢索），只用於 benchmark，尚未融合、未進答案路徑（`retrieve.DEFAULT` 仍是 BM25）。正式系統不把文件或客戶問題送外部 API（操作員 2026-10-23，MILESTONES Planned order）。

更新（2026-10-26）：Fusion（S9）之後 dense 已進答案路徑，現行為 BM25＋granite（RRF）再以 gte-rr 重排前 10 筆（`retrieve.DEFAULT_DENSE`、`retrieve.DEFAULT_RERANK`）。

操作員準則（2026-10-26，「兩個準則 1.資料不參與AI公司模型訓練 2.RAG需要達到高品質」）：公司資料只能送到不會拿來訓練模型的地方（本機、公司 AWS、商用條款下的 API）；成果以品質為準。

目標收斂（2026-10-26，操作員 grilling 後確認「對，開始」）：
- 帳號已確認不參與訓練；系統全本地模型，不用 Gemini 服務。
- 品質目標：可回答題作答率 ≥ 95 %，事實錯誤（錯數字、錯產品、文件沒寫卻答）≤ 0.5 %；錯答與不答一樣糟。
- 最終驗收：真實客服／業務歷史紀錄（≥ 600 題，目前尚無），工程部核對答案；紀錄先在本機以程式去個資才給任何 AI；真實題封存，只用於最後驗收。開發期用現有題庫。
- 第一版給內部客服／業務當助手（人看過再回客人），達標後才對外。語言：繁中、英文。文件會增加（其他產品線），產品辨識要穩。回應 ≤ 15 秒。
- 部署借用 `/data/Dexmart/chat-bot` 的雲端做法（FastAPI、k8s）；模型與流程全本地。
- 現在重點：在 GPU 機器選 dense 與 rerank 模型；上線主機未定，按 48 GB／24 GB／純 CPU 三級各報最佳組合。
- 延後：拒答時客人看到什麼（串接 chat-bot 時討論）；上線主機（操作員與新 IT）；本地 LLM（Ollama 類）生成與在 GPU 上訓練，選完 dense／rerank 之後。Claude 不參與訓練。

本機條件（2026-10-26 更新）：
6.9 GB RAM
無獨立 GPU；Intel 內顯（iGPU）跑 rerank
GPU 主機：公司 AWS 東京 Isaac 工作站（L40S 48 GB），只做推論

目前 corpus：
5 active logical documents
來源檔數、chunk 數、block 數見 index/report.json（不在此寫死，2026-10-20 操作員決定）

Active documents：

- CANopen Rev 8
- MIT Mode Rev 7
- PJI106
- PJI57
- PJI78

reBot B601 不是公司產品，已於 2026-10-21 依操作員指示從語料移除（MILESTONES P1 決定 20）。

damiao USB-CAN PDF 不是公司文件（誤放），已於 2026-10-21 依操作員指示移除。

==================================================
三、Ingestion 狀態
==================================================

Ingestion Milestone 已正式 PASS。

已具備：

- deterministic manifest traversal
- conservative cleaning
- canonical text 使用 NFC
- source block tracking
- table-aware chunking
- oversized table splitting
- block lineage
- 3000 char hard limit
- source sha256
- document/version provenance
- deterministic JSONL
- repeated ingestion byte-for-byte identical

目前輸出：

index/chunks.jsonl
index/blocks.jsonl
index/report.json
index/cleaned/...

兩次 ingestion 結果逐位元組一致。

目前 chunk 數見 index/report.json。

除非後續發現 correctness defect，
不要重新設計 chunking。
例外（操作員 2026-10-21，MILESTONES P1 決定 38 (a)：「ablation 證明更好就可改」）：indexing step 5 可以比較 parent/child chunk 等切法，benchmark ablation 證明更好才採用。

Retrieval 開始後，若只是因 Hit@K 不漂亮，
不要第一反應就亂改 chunking。

先定位 failure root cause。

==================================================
四、Section / Page Metadata 已核准決策
==================================================

PJI preamble：

不要人工建立 semantic title。

允許：

section_key = "preamble"
section_title = null

（2026-10-22 補註，MILESTONES S4 rule 3，操作員核准「前言區規則」與「標題「圖面」標為程式產生，可搜尋」）：PJI 前言改拆成規格表、前言標題、圖面三種節。規格表與前言標題節的 section_title 是原文（表頭首格、docling section_header 文字），`section_title_source` 為 `table_header`／`preamble_header`；圖面節為程式產生的「圖面」，`section_title_source: generated`，只在 metadata、不寫進內文。仍不人工建立 semantic title；其他無標題前言維持 null。

一般 heading：

section_key = "heading"

Benchmark identity 不依賴 human-readable section_title，
應使用：

doc_id
section_index
chunk_id

dexmart-can：

file-header-derived title 可以放 metadata，
但不可 synthetic inject 到 canonical evidence。

Page precision（2026-10-21 操作員指示改寫，見 MILESTONES P1 決定 24–32）：

所有現行文件：
page_granularity = "page"

每份 Markdown 旁有頁碼對照檔 `<檔名>.pagemap.json`，
記每一行在 PDF 的頁碼範圍 [lo, hi]，綁定 Markdown 的 sha256。
由 docling 逐頁輸出依順序對齊產生，以 pdftotext 文字層驗證。
chunk 的 pages = 該段實際涵蓋的頁。

確定不了單一頁的行（手抄、修正補字）給頁碼範圍，不猜單頁。
圖片頁（例如 PJI 第 1 頁規格表、TwinCAT 截圖頁）沒有文字層，
頁碼只來自 docling，程式無法獨立驗證（操作員已接受）。

舊值 chapter_range / document_range / unknown
只用於沒有頁碼對照檔的檔案，`pipeline.py update` 不接受。

不要製造假精準 citation。

==================================================
五、Tokenizer R1 狀態
==================================================

R1 tokenizer 已 PASS。

目前支援：

- NFKC retrieval normalization
- ASCII lowercase
- technical identifier preservation
- decimals
- parameter number
- hexadecimal tokens
- CJK bigrams
- deterministic output
- no external dependency

R1 已 frozen。

目前已知但刻意不在 R1 修的問題：

Nm / N.m / N·m
μ / u
簡繁 terminology
product alias
hex notation equivalence

這些屬於後續 retrieval normalization / expansion ablation。

不要回頭污染 B0 baseline。

Edge case 的正確處理流程：

發現問題
→ 加 benchmark / regression case
→ 跑 baseline
→ 證明造成 retrieval failure
→ 再加入 normalization
→ 比較改善

不是看到 edge case 就立即修改 tokenizer。

==================================================
六、Product Entity / Alias 重要資訊
==================================================

已知產品 alias：

PJI57 ↔ OMJ1
PJI78 ↔ OMS1
PJI106 ↔ OMS2

這是 Entity Resolution 問題，
不是 tokenizer replacement。

未來應建立 centralized product registry，
例如 product_registry.json。

Document 只 reference canonical product_id，
不要每份文件重複維護 aliases。

注意：

reBot B601 文件是第三方 DM 馬達分析資料。

（2026-10-21 操作員：reBot 不是公司產品，已從語料移除，見 MILESTONES P1 決定 20。以下保留為第三方文件的處理原則。欄位名稱以實作為準：source_class 對應 `doc_type`，visibility 對應 `audience`，見決定 21。）

它不能因為包含馬達規格，就被拿來回答 Dexmart 官方產品規格問題。

未來 metadata target：

doc_type
source_class
visibility
products
languages
product_scope

其中 reBot 類型應視為：

technical_analysis
third_party
internal

External retrieval 應在 ranking 前 filter out。

注意：
上述完整 document metadata schema 是已核准的 target architecture，
但不要假設全部已實作完成。
實際狀態必須讀 repository。

==================================================
七、Structured Exact Lookup
==================================================

現有可重用資產：

~/.claude/skills/dexmart-can/lookup.py

搭配：

data/parameters.json
data/objects.json

可查 parameter / object 並取得頁碼。

這條 future lane 屬於：

Authoritative Structured Evidence

不是普通 ranked retriever。

未來架構應為：

Query Understanding
        |
        +--> Structured Exact Lookup
        |
        +--> Document Retrieval
                 |
               BM25
               Dense
                 |
                RRF

最後才：

Evidence Assembly

不要把 exact deterministic lookup 當普通 candidate
跟 BM25 / Dense 一起 RRF。

==================================================
八、Known Errata
==================================================

存在：

guides/errata-and-pitfalls.md

這應作為 Evidence QC control data。

不要直接修改 canonical document evidence。

例如 PJI78 已知：

No Load Speed [A]

可能是 source unit error。

正確行為：

retrieve original evidence
→ detect known erratum
→ attach warning
→ Evidence Gate 決定 PASS / ABSTAIN / ESCALATE

而不是偷偷把 [A] 改成 [rpm]。

==================================================
九、Production Retrieval Target Architecture
==================================================

長期目標：

0 Request Context
1 Query Normalization
2 Query Understanding
3 Query Planning
4 Routing
5 Filter Construction
6 Candidate Retrieval
7 Fusion
8 Reranking
9 Evidence QC
10 Context Selection
11 Evidence Gate
12 Evidence Package

但現在必須 incremental implementation。

不要一次實作全部。

最終 retrieval output 應該是 Evidence Package，
而不是單純 list[TopKChunk]。

未來 Evidence Package 要能包含：

query
normalized query
entities
routing
filters
candidate trace
scores
selected evidence
provenance
warnings
gate result
confidence / diagnostics

Generation Layer 不應需要知道 BM25、Vector DB 或 RRF 細節。

==================================================
十、目前正確實作順序
==================================================

已完成：

M1 Ingestion
R1 Tokenizer

下一階段：

Benchmark V0

然後：

Plain BM25
→ baseline benchmark
→ alias / terminology normalization
→ identifier normalization
→ exact technical scoring
→ routing / metadata filtering
→ Evidence QC
→ Evidence Gate
→ Context Selection

Dense Retrieval、RRF、Cross Encoder Reranker
等 lexical architecture 有量化 baseline 後再加入。

現在只有 BM25 時：
不要實作假 RRF。

==================================================
十一、Benchmark 原則
==================================================

Benchmark 必須先於 retrieval optimization。

不能全部從文件 wording 直接抄題目。

題目應包含 realistic customer phrasing。

至少包含：

exact_spec
technical_identifier
protocol_howto
alias
natural_language_paraphrase
cross_product_disambiguation
ambiguous
unsupported
third_party_contamination
known_errata

Benchmark schema 至少能表示：

id
question
category
answerability
entities
relevant doc_id
relevant section_index
relevant chunk_ids
forbidden_products
expected_gate

answerability：

answerable
ambiguous
unanswerable

expected_gate：

PASS
CLARIFY
ABSTAIN
ESCALATE

特別必須包含：

「額定轉矩多少？」
→ 沒指定 product
→ CLARIFY

PJI57 query 但 Retriever 找 PJI78
→ cross-product contamination

reBot / DM document 當誘餌
→ external Dexmart answer 不可採用
（2026-10-21 reBot 已移除，誘餌題隨文件刪除，見 MILESTONES BV0 修訂與 P1 決定 20。）

無測試資料 / 無認證資料
→ 不可因 Top-K 一定存在就回答

==================================================
十二、Retrieval Metrics
==================================================

基礎：

Hit@1
Hit@3
Hit@6
MRR

之後可以增加：

Recall@K
nDCG

Dexmart domain-specific metrics：

CorrectProduct@1
CrossProductContamination@K
CorrectVersionRetrieval
TechnicalIdentifierRecall
EvidenceSufficiencyAccuracy
UnsupportedQuestionRejection

對 ambiguous / unsupported query：

baseline 階段先記：

top score
score margin
retrieved documents

不要拍腦袋設定 BM25 threshold。

threshold 必須從 benchmark score distribution 推導。

==================================================
十三、Ablation 要求
==================================================

每個 feature 必須可以 config 開關。

例如：

B0 plain BM25

B1
+ alias / terminology normalization

B2
+ technical identifier normalization

B3
+ exact model / identifier boost and conflict penalty

B4
+ routing / metadata filter

B5
+ Evidence QC / Gate

每一步都重新跑 benchmark。

最後應能產生類似：

                 Hit@1 Hit@3 Hit@6 MRR Product@1 Contamination
B0 BM25
B1 + alias
B2 + ID norm
B3 + boost
B4 + routing
...

只有數據支持的 feature 才保留。

==================================================
十四、Auditability
==================================================

最終統一入口：

retrieve(query, ctx, config) -> RetrievalResult

RetrievalResult 應保存 trace。

例如：

Normalization
Entity Resolution
Routing
Filters
Candidate Retrieval
BM25 score
boosts / penalties
Fusion
Reranking
Evidence QC
Selection
Gate decision

未來 CLI 應提供：

--trace

企業系統出錯時要能回答：

「為什麼這段 evidence 被找到？」

而不是只說：

「AI 判斷的。」

==================================================
十五、Reviewer Agent 制度
==================================================

每個 milestone 完成後，
先由 rag-reviewer 獨立審核。

Reviewer source of truth：

rag/docs/MILESTONES.md

Reviewer 必須：

- 自己讀程式
- 自己跑 tests
- 使用真實 corpus spot checks
- 至少測幾個現有 tests 沒涵蓋的 case
- 發現必須附 concrete failure scenario
- spec ambiguity 不得自行決策
- out-of-scope implementation 也算 finding

Reviewer 不得：

- Edit
- Write
- 修改 production code
- 自己擴充需求
- 再 spawn agent

Operator decision 才能修改 milestone requirement。

Reviewer output 保存：

rag/reviews/YYYY-MM-DD-<stage>.md

模型不同可以增加 review diversity，
但 reviewer 的可靠性主要來自：

independent spec reading
+
read-only capability
+
independent tests
+
concrete failure scenarios

不是因為某個 model 名字比較強。

==================================================
十六、Server / LLM Architecture 原則
==================================================

目前不要假設我們要訓練 LLM。

公司 Server 的主要用途可能是：

RAG backend
Search
Indexes
Product DB
Vector DB（未來）
Embedding（可選）
Reranker（可選）
Logging
Evaluation
Session
Access control
API backend

LLM 可以使用 Google Gemini 或其他外部 API，
如果公司資安政策允許。

現在尚未決定 provider。

不要把：

RAG = Claude
RAG = Gemini
RAG = Local LLM

綁死。

Generation provider 必須可替換。

我們目前沒有理由：

pretrain LLM
或
fine-tune LLM

GPU 若未來有，
也可能主要用於：

embedding
reranker
local inference

不是一定拿來 training。

LLM 的工作越集中在：

理解
整理 evidence
自然語言生成
複雜 reasoning

越好。

產品事實與安全控制不要依賴 LLM 記憶。

==================================================
十七、最重要的工程哲學
==================================================

不要追求：

「技術最多的 RAG。」

追求：

「每一層都有必要、可以量測、可以稽核的客服系統。」

遇到問題先判斷 root cause：

Data?
Ingestion?
Tokenizer?
Retrieval?
Alias?
Routing?
Metadata?
Reranker?
Evidence QC?
Generation?
Policy?

不要一看到答錯就：

換更強 LLM。

同樣不要一看到 Retrieval 不完美就：

加 Vector DB。

每個技術決策都必須能回答：

為什麼需要？
解決什麼 failure mode？
benchmark 是否證明有效？
成本是多少？
能不能 deterministic 解決？
會不會增加不可解釋性？

==================================================
十八、Session 工作規則
==================================================

每次新 Claude session 開始：

1. 先讀：
rag/docs/PROJECT_CONTEXT.md
rag/docs/MILESTONES.md

2. 再讀當前階段實際 repository。

3. Repository reality 優先於聊天摘要。
如果 PROJECT_CONTEXT 與實際 code 不一致，
不要偷偷選一個版本。

明確回報差異。

4. 不要自行跳 milestone。

5. 不要把「未來 target architecture」
誤認為「現在全部要做」。

6. 不清楚的 requirement：
列為 operator decision。

不要自行補需求。

7. 每完成一個 milestone：
tests
→ reviewer
→ review artifact
→ operator decision
→ 才進下一階段。
