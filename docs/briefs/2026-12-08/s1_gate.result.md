# S1 結果：沒寫型號的題改由各群組證據決定（2026-12-08，Opus 開發者）

- 規格：`docs/briefs/2026-12-08/spec_s1_gate.md`（v2）。分支 `s1-gate`（worktree `/data/tmp/dx/s1-gate`），從 master 6114835 開出；沒合併、沒推送、沒開 GPU。
- 提交：1525272（產品程式）、6379029（單元測試）、89f3d68（CPU 驗收腳本與輸出）、5edb352（本檔初版），以及審核後的修正與重跑（本檔所在的提交）。
- 驗證分類：本檔所有數字都是 **CPU、假 LLM、CPU 代理排序（BM25＋bge-m3，沒有重排器）或 pre1 紀錄重放**。沒有任何一項在 GPU 主機或真模型上跑過。
- 沒讀 `/data/*-sealed`。

## 結論

| 項目 | 結果 | 一句話 |
|---|---|---|
| C1 開關關＝HEAD | **通過** | 599 題的 gate、route、送模型段落、LLM 請求、回覆都相同（0 題不同）|
| C2 開關開，pre1 重放 | **通過** | 有寫型號或原本是協定範圍的題，只有 F1–F3 與路由點名的 11 題改變，其他 0 題 |
| C3 段落覆蓋（估計） | **未達標** | 字面規則 4／10（6 題的 gold 只列一個家族，規則不可能成立）；改用「≥ min(2, gold 家族數)」是 8／10，差 1 題；dn-010／012／016 3／3 通過 |
| C4 `decide` 單元測試 | **通過** | 規格列的情況全部有測，另加 4 個 |
| C5 既有測試＋reviewer | **通過** | 373 過、1 略過、1 既有失敗（家族合併後重跑）；reviewer 0 🔴、0 🟡、2 🟢 |
| C6 延遲估計 | **通過（估計，餘裕約 3.5 秒）** | 一般情況估 p95 26.5 秒（≤30）。最壞情況 55.8 秒是上界，不是 p95，列為 GPU 要確認的風險。主要成本是 11 次檢索（約 18 秒）|

要操作員或 PM 決定的事列在最後一節。

## 做了什麼

全部在 `DEXRAG_S1=1` 之後，預設關。

| 項 | 檔案 | 內容 |
|---|---|---|
| F1 | `demo/server.py`、`flow.py` | 推論為協定範圍時，模型不答就維持 abstain；controller 選 ask_product 時，不把 abstain 升級成反問 |
| F2 | `series_check.py` | 題目寫了 sub-index 時，FT-3a 只比對那一格 |
| F3 | `infer_scope.py` | 前 5 名中 canopen＋cia402 合計（或 omx）≥3 時，先走協定分支 |
| item 2 | `infer_scope.py`（`s1_passages`、`s1_messages`、`s1_schema`、`s1_tokens`、`decide`、`s1_reply`）、`demo/server.py`（`_ask_fact` 分支、`call_llm` 加兩個選用參數） | gate 為 product_off／multi_product／weak_evidence 時：每個群組各檢索一次、模型分群組作答、由 `decide` 決定答、問或拒 |
| 路由 | `demo/server.py`（`question_search_route`） | 題目路由到 cia402，且寫了大寫的 `CAN` 或 `CANopen` 時，搜尋範圍加上 canopen |
| 提示詞 | `mvp4_prompts/s1_groups.txt`（新檔） | 加的那一句；只有這條路徑用到 |

### item 2 的設定

- **群組**：`scope.passage_scope` 的值（檢索時用這個分組）。**決定、`maxItems` 與回覆改以產品家族計數**（PM 2026-12-08，`infer_scope.s1_group`），見「PM 決定 2026-12-08」。
  - 產品家族：afs、bvp、dev、ev、lc1、m1、omj1e、oms1、oms2、rms1。
  - CANopen 手冊的系列章：DEV、BVP、M0X、OMSX。
  - 「通用章與協定手冊」一組。
- **檢索**：每個產品家族各呼叫一次 `retrieve_chunks_for_products(question, [family])`，再對 canopen＋cia402＋omx 呼叫一次。每題共 11 次，另加 `infer` 原本的 1 次。
  - 每次的結果依群組分開；每組取前 **k = 2** 段，合併、去重。
  - 協定那一次會分出通用組與各系列章組。
- **群組數上限**：檢索分組最多 15（10 個家族＋4 個系列章＋通用；`groups_k234.json` 實測最多 15）。決定用的家族群組最多 12（10 個家族＋M0X 系列章＋通用）。`maxItems`＝實際送出段落的家族群組數。
- **送模型字數上限**：段落區塊 30,000 字元（`S1_MAX_CHARS`）。超過時，先丟各組的第 2 名，再丟第 1 名。
  - k=2 時，34 題中有 15 題被截。
  - 請求最多 17,672 tokens（Qwen3 tokenizer 估計），加上回覆額度 4,000，在 vLLM `--max-model-len 24576` 內。
- **回覆額度**：這條路徑 `max_tokens` 改為 4,000（`S1_MAX_TOKENS`）；其他路徑仍是 2,000。
- **句子的群組**：由程式從被引段落的 `passage_scope` 算出，不讓模型填。每句都照常過 `mvp4.answer`（含 `check`），沒有改 `mvp4.check`。
- **`decide`**：比較各群組通過核對的句子的 token 集合，結果寫進 `trace.gate`（`s1_none`／`s1_one`／`s1_uncomparable`／`s1_same`／`s1_differ`）。各群組的 token 寫進 `trace.s1`（只在這條路徑有這個鍵）。
- **「全部相同」的回覆**：
  - 開頭照規格原文：「您未寫明型號；以下為手冊有列此項且數值相同的系列：OMS1（p.3）、OMS2（p.3）。其他系列的手冊本次未確認此項，若您的型號不在上列請告知。」英文題有對應的英文句。
  - `state.pending` 設為原題，`state.candidates` 設為未確認的群組。不標 inferred。
- **s1_differ**：回「此項在不同系列的手冊中數值不同（X、Y），請告知您的型號。」只列群組名，不列值。
- **s1_none、s1_one、s1_uncomparable**：回原本的 `mvp4.CLARIFY`。

## CPU 驗收

### C1：開關關＝HEAD（通過）

- 方法：`git archive 6114835` 匯出到 `/data/tmp/dx/s1_head`，與本分支各跑一次 `eval/s1_gate/probe.py run`（CPU 引擎、假 LLM，`DEXRAG_S1` 沒設）。
- 比較 599 題的 rule route、搜尋 filter、gate、route、chunk_ids、每個 LLM 請求的 sha256（messages、schema、max_tokens）、status、回覆。
- 結果：**0 題不同**（`c1_compare.out`）。
- 確認兩次確實跑了不同的程式：HEAD 那次的 log 印出 `/data/tmp/dx/s1_head/...`，且沒有 `decide`（`c1_head.log` 末行）。
- 審核後的修正完成後重跑，仍是 0 題不同。
- 兩次 C1 都換掉了 `call_llm`，所以請求內容另由單元測試 `CallLlmPayload` 確認：開關關時仍送 2,000 tokens 與 `mvp4.SCHEMA`。

### C2：開關開，pre1 trace 重放（通過）

- 腳本：`eval/s1_gate/c2_replay.py`；輸出：`c2_replay.out`。用本分支的真函式重放：
  - `infer_scope.infer`：餵入紀錄的 `searched`。關閉時 130／130 與紀錄的 gate 相同。
  - `series_check.verdict`。
  - `question_search_route`。
  - F1：用紀錄的 `fact.status` 判定。
- 路由有改變的題（全部列出）：**1 題，dl-012**（cia402 → cia402＋canopen）。沒有其他題同時路由到 cia402 又寫了 CAN。
  - CPU 代理上，gold 頁 canopen-en p99 與 canopen-zh p101 都送進段落；開關關時兩頁都不在。
- F1 路徑：9 題。
  - dn-029、dn-033、dn-034、dn-035、dn-037、dp-073：server 那一處。
  - dp-069、dn-023：flow 那一處。
  - rd-042：ai_dev 推理題，server 那一處。**規格的 8 題名單沒有列這題**，它的 fact 回覆會從反問變成 abstain，pre1 最終回覆本來就是 abstain。
- F2：1 題，g4d-026。
- F3：1 題，dp-042。
- 有寫型號或原本是協定範圍的題，改變的只有上述 11 題（F1 9、F2 1、路由 1）；其他原因造成的改變是 **0 題**。
- 進入 item 2 的題：76 題。
  - 事實題 34 題：規格說的 35 題扣掉被 F3 拿走的 dp-042。
  - 另有 dev_sel 38 題、ai_dev 4 題，見「要決定的事」第 2 點。
  - 依 pre1 判決分：clarify_ok 21、clarify_bad 13、no_answer_bad 20、partial 10、no_answer_ok 6、correct 4、correct／no_answer_bad 2。
- 補充（CPU 代理排序，`proxy_on_vs_off.out`）：開關開跑全部 599 題沒有任何例外。有寫型號的題，只有 g4d-026（F2）與 dl-012（路由）改變。另有 55 題協定範圍的題因假 LLM 一律回 insufficient 而走 F1，這是假 LLM 造成的，不代表真模型會這樣。

### C3：段落覆蓋（未達標；估計值）

腳本：`eval/s1_gate/c3_coverage.py`；輸入：`groups_k234.json`（34 題 × k=2／3／4）；輸出：`c3_coverage.out`。只算實際送出（字數上限內）的段落。

| 題 | gold 家族 | 在自己群組內的 gold 頁 |
|---|---|---|
| dn-022 | 4 | 4（omj1e、oms1、oms2、rms1） |
| dn-024 | 9 | 9 |
| dn-025 | 3 | 3 |
| dn-026 | 3 | 3 |
| g5d-019 | 1（m1） | 1 |
| g5d-020 | 1（m1） | **0**：m1-um-en p23 在 M1 組排第 3，k=2 沒進 |
| dp-050 | 1（canopen） | **0**：canopen-en p88 在通用組排第 3–4。同值的 CS 行在 dev-com-en p35–36、bvp-com-en p33–34，這兩段有送出 |
| g3d-011 | 1（dev） | 1 |
| g3d-020 | 1（dev） | 1 |
| g5d-021 | 1（m1） | 1 |

- **字面規則**（至少 2 個 gold 家族）：4／10，未達標。原因是規格本身：10 題中有 6 題的 gold 只列一個家族，不可能有 2 個。
- **改用的規則**（至少 min(2, gold 家族數) 個）：8／10，差 1 題（需 ≥9）。
- **dn-010／012／016**：不同值的家族（omj1e＋rms1、bvp、oms1／oms2／omj1e／rms1）的 gold 頁都在各自群組裡，**3／3 通過**。這正是 pre1 前 10 名完全看不到的那幾家。
- k=3、k=4 結果相同：字數上限會先截掉第 3、4 名，所以加大 k 沒有幫助。上限也不能再放大：k=2 已到 17.7k tokens。
- 兩題沒達到的原因都是排序：gold 頁有被檢索到，只是排在群組內第 3 名以後。主機有重排器，排序可能不同；CPU 量不到。
  - g5d-020 是文字型答案，依 decide 本來就會走 `s1_uncomparable`，不是救回目標。
  - dp-050 的值另外在 DEV、BVP 兩組的段落裡，仍可能由這兩組作答。
- 沒有為任何題號、鍵或系列名加特例。
- 字數上限有沒有整組被截掉：k=2 時 0／34 題（`c3_groups_sent.out`）。
  - 填段落的順序是先產品家族、最後才是系列章與通用組。
  - 若某題各組第 1 名加起來就超過上限，最後幾組會整組沒送出。`decide` 會把沒送出的組當成「未確認」，此時可能漏掉值不同的那一組而判成相同。
  - dev 題沒有發生這種情況，列為風險。

### C4：`decide` 單元測試（通過）

`test_s1_gate.py`，共 37 個測試（含家族合併 3 個）。

- `C4Decide`：
  - 表格六列：0 組且 insufficient 且沒丟句 → abstain；0 組且有丟句 → 反問；1 組 → 反問；任一組為空 → 反問；全部相同 → 回答；有不同 → 反問。
  - 0.1 us 對 0.1 ms 判為不同。
  - 只有通用組一組 → 反問。
  - 通用組與 DEV 系列值不同 → 反問。
- 另加的測試：
  - 回覆無法解析（例如被 max_tokens 截斷）→ 反問，不是 abstain。
  - 產品名、系列名不算值。
  - 群組由被引段落決定：兩句都引 OMS1 段落時算 1 組。
  - 參數號碼和物件號碼仍算值。
- 其他：
  - 經過 `_ask_fact` 的整合測試：相同、不同、一組、insufficient、丟句、截斷、英文開頭、schema 的 `maxItems`、`mvp4.SCHEMA` 本身沒變。
  - F1、F2、F3 測試，其中 F2 用真手冊的 1400h 測。
  - 每組前 k 段與字數上限、路由。

### C5：既有測試與 reviewer

- 指令（與 complete1、default_rule 結果檔同一組套件）：
  `DEXRAG_MVP=3 pytest test_mvp4.py test_reason1.py test_flow.py test_answer1.py demo/test_demo.py test_truth_check.py eval/flow1/test_job.py test_s1_gate.py`
- 結果：**373 過、1 略過、1 失敗**（家族合併後；合併前是 370 過）。基線（沒有 `test_s1_gate.py`）是 336 過、1 略過、1 失敗。
- 失敗的是既有的 `demo/test_demo.py::TestDemo::test_ask_dev_pass_question_matches_run12`。
- deploy 的測試（`deploy/.venv`）在本分支與 `/data/Dexmart/rag` 都是 13 個載入錯誤，屬於環境問題，沒有改 deploy。
- reviewer（Opus，審核原文 `reviews/2026-12-08-S1-gate-code.md`）：**可以合併**，0 🔴、0 🟡、2 🟢。
  - 🟢1：字數上限不保證在 token 上限內，超過時 vLLM 回 400。已修：S1 路徑的模型呼叫失敗時改回反問，並加測試。
  - 🟢2：同一產品算兩組，是規格層級的問題，列入「要決定的事」第 4 點。
  - 修正後重跑套件：370 過、1 略過、1 既有失敗；C1／C2／C3／C6 重跑，數字不變。

### C6：延遲估計（通過，估計值）

腳本：`eval/s1_gate/c6_estimate.py`；輸出：`c6_estimate.out`（k=2／3／4）。

**估計方式**
- 檢索：pre1 一次有路由的檢索 p50 1.63 秒、p95 2.34 秒。每題 11 次，加上原本 infer 的那一次。
- 模型時間：用 pre1 463 列擬合，llm_s ≈ −0.25 ＋ 0.43 × 千 tokens ＋ 2.11 × 句數。
- 句數：
  - 一般情況＝gold 列的產品家族數。
  - 最壞情況＝群組數。
- 其他 477 題沿用 pre1 的時間。
- 基準：pre1 事實題 `fact.timings.total_s` p95 是 **12.66 秒**；規格寫的 12.8 秒，應是含 controller 的另一種算法。

**結果（k=2）**

| 情況 | item 2 的 34 題 p50 | item 2 最慢 | 511 題事實題 p95 |
|---|---|---|---|
| 一般 | 27.1 秒 | 46.3 秒 | **26.5 秒（≤30）** |
| 最壞 | 57.7 秒 | 64.1 秒 | **55.8 秒（>30）** |

- 34 題占 511 題的 6.7 %，超過 5 %，所以 p95 幾乎由這 34 題決定。
- 11 次檢索約 18 秒，是最大的成本。
- 每次檢索各自重算 query 向量與 colbert 分數；沒做快取，因為省下的時間估計不到 1 秒。

## 偏離規格的地方與理由

1. **比值前先拿掉產品名與系列名**（`s1_tokens`）。
   - `series_check.tokens` 會把帶數字的識別字（OMS1、RMS1、M1、LC1、M0X）當成值。模型每句都寫自己的型號時，相同的值也會被判成不同，dn-022／025／026 就救不回來。
   - 拿掉的是 registry 的全部 aliases 與 `product_chapters` 名稱，一律處理，不是針對個別系列的特例。
   - `series_check.tokens` 本身沒改。
2. **加的那一句提示詞**也寫明「本題最多 N 句，取代上面 one to four claims 的限制」，並指向段落標頭的「適用：…」（段落標頭印的是「｜適用：X」，不是〔〕）。
   - 原因：`claims_system.txt` 寫死「one to four claims」，只改 schema 的 `maxItems`，模型仍可能只給 4 句。
   - 這仍然只是一句話。由程式附在 user 訊息最後，共用的提示詞檔沒動，所以開關關時完全相同。
3. **`max_tokens` 在這條路徑改成 4,000**（規格沒寫）。15 個群組、每句附 quote，2,000 會被截斷；截斷的 JSON 解析失敗後，只能退回反問。
4. **決定表第 1 列要求模型「真的回 insufficient」**。回覆解析失敗或回 answer 但 0 句時算反問，不算 abstain，避免截斷被當成「手冊沒寫」。
5. **F2 加了兩個保守的處理**（原型沒有）：
   - 題目寫的是 sub-index 範圍（如 01h～04h）時不縮小比對。
   - 題目寫的 sub-index 在任何系列都沒印時，照整個物件比對。
   - 其他兩位數 hex（如「00h 和 01h」）也算點名。
   - 這些只會讓比對縮得更少，C2 仍只有 g4d-026 改變。
6. **C3 的規則**：字面版不可能成立，另報「≥ min(2, gold 家族數)」。兩種都照實列出，都沒達標。
7. **`call_llm` 加了選用參數 `schema`、`max_tokens`**，預設值與原本相同。只有 S1 路徑會傳。
8. **`trace.status` 記模型那一步的狀態**（與既有的推論路徑相同），決定表的結果記在 `trace.gate`。
9. **S1 路徑的模型呼叫失敗時回反問**（審核 🟢1）。規格沒寫；不這樣做，使用者會看到系統錯誤。

## 沒有驗證到的事

- 真模型會不會照「每組一句」作答、會不會引對段落，以及 `s1_same`／`s1_differ` 的實際比例。全部要等 GPU。
- 主機的排序（有重排器）：C3 是 CPU 代理排序的估計；dn-026 在 CPU 上的 gate 是 protocol，主機上是 product_off。
- 延遲：C6 只是估計。4,000 tokens 的回覆額度、15 句時的實際解碼時間都沒有量。
- F1 之後 controller 收到 abstain 會怎麼選（同 11-25 診斷）。
- 通用組在模型眼中有三種標籤：CANopen 手冊通用章、CiA 402 協定手冊、OMX 產品手冊（omx 在 registry 沒有 protocol kind）。模型若照標籤各給一句，句數會超過 `maxItems`，最後一組（通用組）可能被擠掉。
- 後續對話：「全部相同」的回覆 state 沒標 inferred，所以下一句如果不是型號，舊問題仍會接在新問題後面（`resolve_followup_question`，與既有反問的 state 相同）。

## 要操作員或 PM 決定的事（2026-12-08 PM 已逐項回覆，見下節）

1. **C3 沒達標，GPU 第 1 場要不要照跑？** 字面規則 4／10 不可能成立；改用的規則 8／10，差 1 題，原因是 CPU 排序；dn-010／012／016 3／3 通過。依停止規則，這不是「靠特例才過」，也不是「完全救不到」。
2. **item 2 也會跑在 dev_sel（38 題）與 ai_dev（4 題）的 fact 步驟上。** 這兩組現在是先反問、再由 controller 接選型或推理。開關開後，fact 步驟可能先作答，而 `flow.ask` 在後續步驟沒有答案時會保留 fact 的回答。規格的 GPU 量法只算 511 題事實題；建議 GPU 第 1 場把這 42 題一起跑、一起評，否則「不動推論與選型路線」沒有被量到。
3. **C6 只有一般情況的估計過關**（26.5 秒，餘裕約 3.5 秒）；最壞上界 55.8 秒。要不要接受？若 GPU 實測 p95 超過 30 秒，能減的是檢索次數（例如只檢索 registry 中有印這一項的家族），但那是設計變更，要另外決定。
4. ~~同一產品算兩組~~：PM 2026-12-08 已決定改以產品家族計數，已實作（見下節）。
5. **「全部相同」回覆的後續對話**（上一節最後一點）：要不要改標 inferred？規格目前寫不標。
6. **rd-042（ai_dev）不在規格 F1 的 8 題名單內**，但也走 F1。它的 fact 從反問變成 abstain，pre1 最終回覆本來就是 abstain。
7. `eval/proto_nonanswer/test_proto_f2.py`、`test_proto_f3.py` 仍用原型的三個舊開關名，沒有改（原型紀錄），由 `test_s1_gate.py` 取代。

## PM 決定 2026-12-08

**要修的一項（已完成）**

- **以產品家族計算群組。** 共用手冊的系列章 `series:<x>` 與家族 <x> 的產品手冊算同一組。理由是操作員 2026-11-24 (3)：只有一個產品的手冊印了值，就要反問型號。
  - 實作：`infer_scope.s1_group`。系列章在 registry 只對應到一個家族時，併入那個家族的組；沒有家族或有好幾個家族的，自成一組；通用組不變。用在 `decide`、`maxItems`、提示詞的 N、回覆列出的名稱與 `state.candidates`。
  - 檢索仍按 `passage_scope` 分組，每組取 k 段，所以 C3 的段落不變。
  - 對應結果：DEV→dev、BVP→bvp、OMSX→oms1（registry `product_chapters` 只列 OMS1）。**無法對應到單一家族的系列章：M0X**（registry 沒有家族），自成一組。
  - 新測試（`FamilyGroups`）：
    - (a) DEV 系列章＋DEV 手冊同值 → `s1_one`，反問，`maxItems`＝1。
    - (b) DEV 系列章＋BVP 手冊同值 → `s1_same`。
    - 另測 `s1_group` 的對應規則。
  - 沒有針對題號的特例。
- **合併影響**（`eval/s1_gate/family_merge.out`，CPU 代理段落，k=2）：34 題中有 **21 題**同時送出某家族的系列章與它自己的產品手冊，只有這些題的決定可能因合併改變。實際改成什麼要看模型，CPU 量不到。
  - A3a：6 題（dn-025、g5d-019、g5d-020、dp-050、g3d-011、g3d-020）。
  - clarify_ok：14 題（mvp3-248、252、255、258、260、264、266、269，g5d-018，dn-011、012、013、014、016）。
  - 另 1 題：dn-028（A3b）。
  - 合併只會把「兩組」變「一組」，所以方向只會從作答變成反問，不會反過來。
- **合併後重跑**（數字都與合併前相同，只有測試數增加）：
  - C1：0／599 不同。
  - C2：通過；有寫型號或原本是協定範圍的題，改變 11 題，其他原因 0 題；進入 item 2 的 76 題不變。
  - C3：字面規則 4／10；≥ min(2, gold 家族數) 8／10；dn-010／012／016 3／3；整組被截 0／34。
  - C4：`test_s1_gate.py` 37 過。
  - C5：373 過、1 略過、1 既有失敗（`test_ask_dev_pass_question_matches_run12`）。
  - C6：k=2 請求最多 17,682 tokens，一般情況 p95 估 26.5 秒。
  - 合併只改 S1 路徑的決定程式，沒有再送 reviewer。

**已定案的事（不改程式，記錄在此）**

1. **C3**：字面規則是規格錯誤（10 題中 6 題的 gold 只列一個家族），改用「≥ min(2, gold 家族數)」。8／10 不擋 GPU：
   - g5d-020 不是救回目標（文字型答案，會走 `s1_uncomparable`）。
   - dp-050 的值經由 DEV、BVP 兩組送出。
   - 不為了 C3 加大 k。
2. **GPU 第 1 場**：dev_sel（38 題）與 ai_dev（4 題）也走這條路徑，一起跑、一起評，當作不退步檢查。程式不改。
3. **後續對話的 state 不標 inferred**：符合規格 F5，維持。
4. **rd-042 走 F1 路徑**：記錄在此；它會在 GPU 那場裡。
5. **偏離規格的四項都接受**，繼續列在「偏離規格的地方」：
   - 比值前拿掉產品名與系列名。
   - 提示詞那一句解除 1–4 句的上限。
   - 這條路徑的回覆額度是 4,000 tokens。
   - 模型回覆無法解析或呼叫失敗時回反問。

## 重跑

```
cd /data/tmp/dx/s1-gate            # 需要 index_mvp3、index、gpu_job/pre1 連到主 repo（已 gitignore）
export PYTHONPATH=/data/Dexmart/rag/.venv/lib/python3.14/site-packages HF_HOME=/data/hf-cache
python3 eval/s1_gate/probe.py encode --enc ENC.json          # 由 eval/batch1/enc.json 複製後補 132 題
python3 eval/s1_gate/probe.py run --root /data/tmp/dx/s1_head --enc ENC.json --out eval/s1_gate/c1_head.json
python3 eval/s1_gate/probe.py run --enc ENC.json --out eval/s1_gate/c1_branch_off.json
python3 eval/s1_gate/c1_compare.py eval/s1_gate/c1_head.json eval/s1_gate/c1_branch_off.json
DEXRAG_MVP=3 DEXRAG_ROUTE=rule DEXRAG_TWIN=0 python3 eval/s1_gate/c2_replay.py
python3 eval/s1_gate/probe.py groups --enc ENC.json --out eval/s1_gate/groups_k234.json --k 2 3 4 --ids <34 題>
DEXRAG_MVP=3 python3 eval/s1_gate/c3_coverage.py; DEXRAG_MVP=3 python3 eval/s1_gate/c6_estimate.py eval/s1_gate/groups_k234.json 2
```
