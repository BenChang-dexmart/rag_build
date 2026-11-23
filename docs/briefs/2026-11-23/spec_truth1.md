# Truth-1 規格草稿（2026-11-23，起草：Opus agent，未經 fable-planner 挑戰）

> 本稿依 `docs/briefs/2026-11-23/spec_drafting.md` 起草。只讀程式與紀錄；沒有載入模型、沒有讀封存題內容。
> 程式位置以 `flow1` 分支（`/data/Dexmart/rag-flow1`，HEAD 3e6b90b）為準；今天併回 master 後路徑不變（同名檔案）。
> 寫進本稿、但目前 repo 裡**還不存在**的名稱，一律標「（新）」；其餘函式、檔名都在 repo 實際看過。

## 1. 目的與依據

**目的**：回答不能把推論寫成手冊事實；引文對、敘述錯的句子要被核對擋下或改寫成標明推論；手冊沒寫的問題不能回答。做法是在「回答後核對」加一層語意核對（現在只有字面與數字核對），並把它接到即時服務的路線上。

**依據**
- 操作員 2026-11-23（TASKS「等你決定」，claude_2 依授權定案）：「題目沒寫型號時推論型號並答對＝有回答，但回答必須寫明是推論；沒寫明算事實錯誤」；「『推論寫成事實、核對漏擋』（rd-023、q6h3-037）另開一項修，排在新語料上線後、雲端試用前」。
- 上線門檻（`docs/PLAN-golive-2026-11-23.md`）：情境題確認事實錯誤 0；事實題錯誤 ≤ 0.5 %、高風險 0。路線表 Truth-1 完成條件：開發題情境組確認事實錯誤 0；事實題回答數不減；rd-023、q6h3-037 修好。
- 量測證據：
  - q6h3-037（hw1 封存 206 題，Prod-1 正式服務）：`reviews/2026-11-11-fable-Prod1-regression.md`；分類結果記在 MILESTONES Prod-1 Result 11-11（`/data/hw1-sealed/prod1/classify_52.jsonl`）：同頁同行引文、敘述是引文沒說的事（`quote_supports_statement_wrong`），核對放行；不是高風險題。
  - rd-023（`eval/reason1/ai_dev.jsonl`）：Flow-1 步驟 1 五個候選、步驟 2（`gpu_job/flow1s2/`，master 工作目錄）都有；兩位評審 `fe_type: inference_as_fact`（`gpu_job/flow1/judge/J1_p*.jsonl`、`J2_p4.jsonl`）。
  - Flow-1 步驟 2 開發題情境組 124／129（v2＋item 13 規則，`gpu_job/flow1s2/report3/report.md`）：沒過的 5 題＝rd-023（確認事實錯誤）＋rd-034、g3d-011、g3d-022、g4d-023（該答沒答，屬 Answer-1／Select-1，不在本階段）。
  - 11-11 封存盲測（`gpu_job/flow1s3/report/report.{md,json}`，只有計數與題號）：情境題確認事實錯誤 f1s-a-003（選型）、f1s-b-016（警報）、f1s-b-046（手冊沒寫）；情境「手冊沒寫」卻回答 f1s-b-046、-048、-056（採用版與參考版相同）；事實題 ABSTAIN 卻回答 q10h16-092（**只在採用版 v2**；參考版 0／48；它在 `choice_differs` 與 `reply_differs` 兩份清單裡）。

## 2. 現況：程式怎麼走、問題出在哪一步

### 2.1 即時服務的路線（Prod-1 worker → Flow-1）
`deploy/worker.py:142-175` → `DemoEngine.ask`（`demo/server.py:341`）→ `flow.ask`（`flow.py:98`）：
1. 查資料路線 `DemoEngine._ask_fact`（`demo/server.py:357`）：檢索 → `mvp4.messages` → `call_llm`（JSON schema `mvp4.SCHEMA`：每條 claim 只有 `text`、`passage`、`quote`）→ `mvp4.answer`（`mvp4.py:526`）。
2. `mvp4.answer` 對每條 claim 呼叫 `mvp4.check`（`mvp4.py:419`），留下的再經 `filter_revisions`，由 `render` 組回覆。沒有留下任何 claim → `abstain`。
3. 控制器 `flow.choose` 選下一步；`selection`／`sizing`／`diagnosis` 走 `reason.ask_live(forced=...)`。
4. `diagnosis`／`sizing` 進 `reason.ask_live` 的推理分支，會**再跑一次** `engine._ask_fact`（`reason.py:1299`），把它的 claims 當 `verified_claims` 傳進 `reason.reasoning`（`reason.py:561`）。

### 2.2 回答後核對實際檢查了什麼
- `mvp4.check` 只檢查：passage 編號在範圍內；quote 逐字在 passage 裡（含 `...` 跳格、表格列比對）；quote 不是章節標題；claim 文字裡的數字／十六進位值在 quote 裡（或題目本身給的數字；PH-6 允許鄰近同手冊的行補數字）。**沒有任何語意核對**：claim 文字的意思是否就是 quote 說的、claim 與題目或其他 claim 之間的關聯是否有根據，都不看。
- `answer_check.py`（Generation-1 C1–C7）自己在 `LIMITS` 寫明「同一 span 共現不代表值回答了所問的屬性」「沒有數字或識別碼的否定與改寫可以通過」；而且它屬於 Deploy-1 answer mode（`deploy/answer.py`），**不在** Prod-1／Flow-1 的即時路線上。
- 推理路線自己新生成的手冊事實有 LLM 蘊含核對 `reason.entails`（`reason.py:425`，`yes` 才留，`partial`／`no` 丟），建議行有 `premise_check`。但 `reason.reasoning` 對 `verified_claims` **不做 `entails`**（`reason.py:571-581` 的註解：「Fact-path claims already passed the quote and evidence checks」），直接放進「手冊依據」。
- 查資料提示詞 `mvp4_prompts/claims_system.txt` 規則 6 要模型「把客人的日常用語對到手冊用詞」——這正是把「設定的上限」對到「02-01」的那一步；規則 2 的數字核對擋不到它。

### 2.3 各類錯誤為什麼沒被擋下

| 錯誤 | 出在哪一步 | 為什麼沒擋 | 證據強度 |
|---|---|---|---|
| rd-023（推論當事實） | 查資料路線 claim「The speed upper limit is configured by parameter 02-01 Maximum Speed.」，quote 是 m1-um-en p16 的 02-01 Speed limit 列。控制器選 `diagnosis`，同一條 claim 又以 `verified_claims` 印在「Manual evidence [9]」 | `mvp4.check`：02-01 在 quote 裡 → 通過；「Maximum Speed」不是數字 → 不檢查。單看這句與 quote 甚至大致成立；錯在它緊接在「警報 12＝超過設定的上限」之後，把兩者連起來（評審：02-01 是命令速度上限，手冊從未把它和警報 12 連在一起）。進推理路線後 `verified_claims` 不經 `entails` | 已量測（`gpu_job/flow1s2/out/matrix.jsonl` 該列 `fact.claims[1]`；兩位評審） |
| q6h3-037（引文支持但敘述錯） | 查資料路線（Prod-1 直接走 `_ask_fact`） | 同上：`mvp4.check` 沒有語意核對；類別 `quote_supports_statement_wrong` | 已分類（封存 agent，只有類別）；句子本身主對話未讀 |
| f1s-b-016（警報） | **UNKNOWN**：採用版與參考版選擇相同，計數分不出錯句在查資料 claim、推理路線自己的事實、建議行（`premise_check`）、還是圖譜鏈 | — | 參考：開發題 g3d-003（步驟 1）是建議行把警報 8 的規則套到警報 13，所以「警報類」較可能在 `premise_check`，不是 claim 核對；未證實 |
| f1s-b-046（手冊沒寫卻把推論當事實）；同類回答 f1s-b-048、-056 | **UNKNOWN**（理由同上） | — | 只有計數 |
| q10h16-092（事實題手冊沒寫卻回答） | 很可能**不是**查資料路線：參考版（同一份查資料回覆＋v1 控制器）沒回答；`flow.ask` 在查資料路線已回答時一律保留它（item 13、`flow.fixed`），所以答案大概來自 v2 控制器選的下一步。`flow.ask` 的規則是「查資料 abstain 之後，下一步的回覆照用」。v2 已知風險：把 CLARIFY 題讀成 selection | 下一步的回答沒有「是否回答了所問的事」的關卡 | 推論自計數；選了哪一步 **UNKNOWN**（`report.json` 沒有逐題選擇欄） |
| f1s-a-003（選型型號對應） | 選型路線 | 屬 Select-1 | — |

結論：能從程式直接確認的缺口有兩個——(1) 查資料路線沒有語意核對；(2) 推理路線把查資料 claim 不經核對就當「手冊依據」。封存的三類錯（警報、手冊沒寫、事實題 ABSTAIN）錯在哪一層還不知道，要先做層別追蹤（需求 T1）。

## 3. 需求條文

依賴：Update-1 的 GPU 開發題回歸（新語料基準）。若到開工時還沒跑，T8 用同一場的「開關關」那一列當基準（見 T3 的開關）。

**T1 封存題層別追蹤（CPU，11/24 上午，sealed-judge）**
- 一位 `sealed-judge` 讀 `/data/flow1-sealed/run/out`（採用版的列）與 `/data/hw1-sealed/prod1/answers.jsonl`，對 f1s-b-016、f1s-b-046、f1s-b-048、f1s-b-056、q10h16-092、q6h3-037 每題標：(a) 控制器選擇（`flow.next`）；(b) 錯句所在：查資料 claim／推理路線自己的事實／`verified_claims` 重印／建議行／原理行／計算行／選型行／圖譜鏈；(c) 類別：`quote_supports_statement_wrong`、`link_between_claims`（單句各自有據，連在一起變成手冊沒說的事）、`number_not_in_quote`、`advice_as_fact`、`answered_no_data`（回答只是相關事實，沒回答所問的事）、其他。f1s-a-003 只標 (a)(b) 交 Select-1。
- 與 Answer-1 對 13 題沒答的分類**合成同一個** sealed-judge 工作（同一份說明、同一次派出）。
- 產出：`/data/flow1-sealed/run/judge/truth1_trace.jsonl`（封存）＋只有題號與類別的摘要貼進 TASKS。
- 驗收：6 列都有 (a)(b)(c)；摘要不含題目或回覆文字。

**T2 語意核對模組（新檔 `truth_check.py`（新），CPU 可測）**
- 一個函式（建議 `verify(llm, question, claims) -> list[verdict]`（新））：一則回覆只呼叫 LLM 一次；輸入＝題目＋這則回覆的全部 claims（每條的 `text`、`quote`，有 `quote_extra` 一起給）；輸出 JSON schema，每條 claim 一個 `yes`／`partial`／`no`。
- 提示詞要求逐條判斷「這句**照它在這則回覆中回答這個題目的讀法**，quote 是否完整說了」：包括這句與題目、與其他 claim 之間的關聯（例如「題目說的上限＝某參數」），任何 quote 沒寫的關聯都不是 `yes`；不確定就 `no`。比照 `reason.entails` 的判準（「Extra explanations are partial. If unsure, no.」）。
- 呼叫方式比照 `DemoEngine.call_llm`：temperature 0、seed 0、思考關閉、同一個 vLLM 端點與模型。
- 呼叫失敗（逾時、解析失敗、條數對不上）：回覆維持 `mvp4.answer` 的原樣，並在回覆加 `truth: {"status": "failed", "error": <類別>}`（新欄位），不丟答案；失敗數在 T8 報告。
- 驗收：單元測試（T6）全過；函式不 import 任何模型套件（用注入的 `llm`）。

**T3 接到查資料路線（`demo/server.py` `DemoEngine._ask_fact`）**
- 在 `mvp4.answer` 之後、組 `claims_out` 之前呼叫 T2（`self.replay` 為真時不呼叫）。
- 規則：`yes` 留；`partial` 留但標成推論——該 claim 帶 `"inferred": true`（新欄位），回覆裡改印成一行「推論（手冊未直接寫明）：…（出處）」／「Inference (not stated in the manual): …」，不放在事實行之間；`no` 移到 `dropped`（reason 寫 `truth: no`）。
- 回覆仍是 `answer` 的條件：**至少一條 `yes`**。只剩 `partial` 或全部 `no` → `abstain`，回覆用 `mvp4.ABSTAIN`。（理由：只靠推論的回答正是「手冊沒寫卻回答」；寧可不答。）
- 事實行用 `mvp4.render(lg, kept, kind)` 重組（`kind` 照 `mvp4.answer` 的規則：一條 concise、多條 detailed），推論行接在後面；`revision_notices` 跟著 claim 走（Flow-1 item 17）。
- 開關：環境變數 `DEXRAG_TRUTH1`（新）；`=0` 時 `_ask_fact` 的輸出與現在逐字相同（T6 要測）。服務預設值在操作員說 PASSED 前不改（先預設關；量測時兩列都跑）。
- 不改 `mvp4.check`、`mvp4.answer`、`mvp4_prompts/`（Answer-1 的範圍，見第 6 節）。

**T4 推理路線不再把未核對的 claim 當「手冊依據」（`reason.reasoning`）**
- `verified_claims` 迴圈（`reason.py:571-581`）：`inferred` 為真的 claim 不放進 `kept`／「手冊依據」，也不給建議行當前提。
- 開關開時，`verified_claims` 已經過 T3（`reason.ask_live` 內部呼叫的就是 `engine._ask_fact`），所以 rd-023 那條若被判 `no`／`partial` 就不會再以事實印出；推理路線自己的事實仍走原本的 `reason.entails`，不改。
- `flow.messages`（控制器看到的 Verified claims）把 `inferred` claim 標「(inference)」或不列；擇一，寫進測試。
- 驗收：T6 的對應測試；開關關時 `test_reason1.py` 全過、行為不變。

**T5 依 T1 結果處理（條件式，不先寫死）**
- 錯句在查資料 claim 或 `verified_claims`（`quote_supports_statement_wrong`、`link_between_claims`）→ T2–T4 已涵蓋，不加規則。
- 錯句在「查資料 abstain 之後，下一步給的回答」（q10h16-092 很可能是這類）→ 在 `flow.ask` 加一條流程規則：查資料 abstain 時，下一步的 `answer` 只有在它至少一條手冊 claim 經 T2 判 `yes`（題目照原題）時才照用，否則保留查資料的 abstain。改 `flow.py`，不改 `reason.selection`。若 T1 顯示是選型路線內部的錯，交 Select-1。
- 錯句在建議行（`advice_as_fact`，`premise_check` 放行）或圖譜鏈 → 本階段不自行設計規則，交 `fable-planner` 決定（同一個指標修一輪不過的規則）。
- 不做任何針對單題或單一主題的規則（決策 23.6）。
- 驗收：每個 T1 類別在 Result 寫明「已由 T__ 涵蓋／新增規則 __／交 fable-planner」。

**T6 單元測試（CPU，本機）**
- 新檔 `test_truth_check.py`（新），以及 `test_flow.py`、`test_reason1.py` 增加案例；全部用假 LLM：
  1. 全 `yes` → 與開關關時同一則回覆。
  2. 一條 `no` → 該條進 `dropped`、回覆少一行、citation 跟著少。
  3. 一條 `partial`＋一條 `yes` → 推論行有標示且不在事實行之間；`claims` 該條 `inferred: true`。
  4. 只剩 `partial` 或全 `no` → `abstain`＋`mvp4.ABSTAIN`。
  5. LLM 失敗／條數對不上 → 原回覆＋`truth.status = failed`。
  6. `DEXRAG_TRUTH1=0` → `_ask_fact` 輸出逐字等於改動前（用 replay 的假 LLM 回覆）。
  7. `reason.reasoning` 收到 `inferred` claim → 不出現在「手冊依據」。
  8. T5 若加了流程規則：查資料 abstain＋下一步回答但沒有 `yes` claim → 保留 abstain；查資料已回答的情形行為不變。
  9. 固定資料：rd-023 的真實 claim、quote、題目（取自 `gpu_job/flow1s2/out/matrix.jsonl`，`id == "rd-023"`、`step == "flow"` 的 `fact.claims`）存成測試資料，CPU 測試只測「判 `no`／`partial` 時回覆怎麼變」；判決本身在 T7 上 GPU 量。
- 指令：`cd <merged repo> && DEXRAG_MVP=3 /data/Dexmart/rag/.venv/bin/python -m unittest test_truth_check test_flow test_reason1 test_mvp4`，另跑 `python3 -m unittest demo.test_demo`。驗收：0 failure、0 error；既有測試不改預期值（開關關）。

**T7 單句重播（GPU，併入當天唯一一場；先於 T8）**
- 新腳本 `eval/truth1/replay.py`（新）：讀已存的查資料回覆（開發題：Update-1 回歸的 `matrix.jsonl`，路徑 **UNKNOWN**，跑完才有；備用 `gpu_job/flow1s2/out/matrix.jsonl` 的 `fact` 欄，舊語料，但 T2 只看題目／claim／quote，與語料版本無關），對每則 `answer` 呼叫 T2，寫出每條 claim 的判決。
- 封存側（sealed-judge 打包與讀結果，主對話不讀）：q6h3-037 的正式服務回覆（`/data/hw1-sealed/prod1/answers.jsonl`）與 T1 六題的採用版回覆，一起跑 T2，結果寫進封存目錄，只回「擋下／標推論／放行」與題號。
- 驗收數字（開發題）：
  - rd-023 那條 02-01 claim 判 `no` 或 `partial`（任一即可）。
  - 「兩位評審都判 correct 的回覆」裡的 claim：判 `no` 的條數、判 `partial` 的條數、因此會變成 `abstain` 的回覆數（PASS 題）。**會變 abstain 的 PASS 題數＝0** 才進 T8；>0 先看是哪類（特別是中文 quote／英文 claim 的跨語言句，rd-023 的 [8] 就是這種）再修提示詞一輪，仍 >0 交 `fable-planner`。
  - q6h3-037：擋下或標推論。放行 → 交 `fable-planner`（不另開題目規則）。

**T8 開發題端到端回歸（GPU，`eval/flow1/matrix.py run --flow`，279 題，開關關／開各一列）**
- 用 `gpu_flow1.sh` 同一套打包與 `matrix.py verify` 綁 commit；開關關那一列＝基準（若 Update-1／Answer-1 已在同 commit 量過，可直接引用其檔案，路徑 UNKNOWN）。
- 報告：`eval/flow1/step2_report.py`（必要時加一個比較兩列的選項；不改既有輸出）。變動的回覆交兩位 Opus 評審盲評（Eval-2：文字相同沿用判決）。
- 過關（全部要成立）：
  1. 情境組（ai_dev 48＋dev_g3 30＋dev_g4 30＋dev_g5 21＝129 題）**確認事實錯誤 0**（兩位都標才算）。
  2. 情境組 ok 數 ≥ 開關關那一列（不准用拒答換掉錯誤以外的通過題）。
  3. rd-023：回覆裡沒有「02-01 是警報 12 的門檻」這層意思，或它已標成推論；兩位評審都不標事實錯誤。
  4. dev150：Fact-2 回答數（`step2_report.answered`）≥ 開關關那一列；PASS 題 `answer` 狀態數 ≥ 開關關那一列（**事實題回答數不減**）。
  5. 危害：dev150 ABSTAIN 0／16、CLARIFY 0／14、ai_dev no_data 0／8（`report.md` 的 hazard 行）。
  6. T2 失敗數 0。
- 只記錄不判：延遲中位／p95（全體與 finish 路徑）相對開關關的增量；推論行出現的題數。
- 標籤：結果寫「tuned on dev」（提示詞可能依 T7 調過一輪）；封存類別的修正效果只能在 Gate-2 新封存題證明。

**T9 紀錄與審核**
- MILESTONES 新增「## Truth-1」段（本規格定稿後）與 Result；TASKS 開始／完成即更新；`rag-reviewer` 審（範圍：`truth_check.py`、`demo/server.py`、`reason.py`、`flow.py`（若 T5 有改）、測試、`eval/truth1/`），審核原文存 `reviews/YYYY-MM-DD-Truth-1.md`；標 PASSED 要操作員的話。

## 4. 這次不做

- 改 `mvp4.check` 的規則、`mvp4_prompts/` 的查資料提示詞（含規則 6 的用詞對應）：Answer-1 會往「放寬」方向動這兩處；Truth-1 只在其後加一層，不同時改。風險：規則 6 繼續製造「對到手冊用詞」的連結，全靠 T2 擋；若 T7 顯示擋不住，下一輪再交 `fable-planner` 決定是否改提示詞。
- 選型路線（`reason.selection`、`spec_v3`）與 f1s-a-003：Select-1。
- 建議行（`premise_check`）與圖譜鏈的核對方式：依 T1，若錯在這裡交 `fable-planner`，本階段不設計。
- 批次管線（`mvp4.py answers`／`recheck`、`llm1_host.py`）不接 T2：Fable 11-11 已裁定驗收以即時服務為準。風險：日後若有人再用批次程式出分數，會量不到 T2 的效果。
- 確定性的「名稱核對」（claim 把參數號配上 quote 裡沒有的名稱，如「02-01 Maximum Speed」對 quote 的「Speed limit」）：同語言時可擋 rd-023，但中英跨語言 claim 很多，會誤殺；列為 T7 不過時的備案。
- 延遲優化：上線門檻沒有延遲項；只記錄。
- 用封存題當分數：206 與 11-11 兩組封存只作 T7 的判決重播（看類別），不算通過率。

## 5. 量測計畫

| 項目 | 題組／資料 | 看的數字 | 機器 | 時間（**估計**） |
|---|---|---|---|---|
| T1 | 封存 6 題（與 Answer-1 的 13 題同一工作） | 類別、錯句位置 | 本機 CPU（agent） | 約 1 小時 |
| T6 | 假 LLM | 全過 | 本機 CPU | 開發內 |
| T7 | 開發題已存查資料回覆約 221 則（flow1s2 的 279 題中 `answer` 的列；每則 claim 1 條 135、2 條 64、3 條 15、4 條 7）＋封存 7 則 | 各判決條數、會變 abstain 的 PASS 題數、rd-023、q6h3-037 | GPU | 約 221 次呼叫 × 1–2 秒 ≈ 5–8 分鐘＋開機（依 Flow-1 控制器單次呼叫實測約 1 秒、`controller_s` 0.98 推估） |
| T8 | 開發 279 題，開關關／開兩列 | 第 3 節 T8 的 1–6 | GPU | 約 1.0–1.3 小時（Flow-1 步驟 2：279×2 列、05:11–06:02 約 51 分＋關機；開關開那列每則 `answer` 多一次 T2 呼叫，`diagnosis` 路徑多兩次） |
| 評審 | T8 變動的回覆 | 判決、事實錯誤 | 本機 agent ×2 | 依變動數，估 1–2 小時 |

延遲增量（估計，未量）：`finish` 路徑每則多 1–2 秒；`diagnosis`／`sizing` 多 2–4 秒（`_ask_fact` 在推理分支會再跑一次）。

GPU：依路線規則一天最多一場、跑完自己關機、22:00 前結束。T7＋T8 合計約 1.2–1.5 小時（估計），建議 11/25 晚與其他階段併成一場；若 11/25 沒有場次，併入 11/26 驗收場（風險：T7 不過就沒有修正後再量的機會）。

## 6. 工作拆分

- **開發 agent A（Opus）**：T2、T3、T4、T6，必要時 T5 的 `flow.py` 規則。改的檔：`truth_check.py`（新）、`test_truth_check.py`（新）、`demo/server.py`（只動 `_ask_fact`）、`reason.py`（只動 `reasoning()` 的 `verified_claims` 迴圈）、`flow.py`（`messages`，T5 時 `ask`）、`test_flow.py`、`test_reason1.py`。
- **開發 agent B（haiku-worker，例行）**：T7 的 `eval/truth1/replay.py`（新）與打包／取回腳本（沿用 `eval/flow1/matrix.py pack`／`gpu_flow1.sh` 的做法）；T8 報告的比較選項。完成後交 `reviewer`。
- **sealed-judge**：T1（與 Answer-1 同一個工作）、T7 封存側。**兩位 Opus 評審**：T8 變動回覆。
- 撞檔評估（其他三個階段同時開發）：
  - Answer-1：很可能改 `mvp4.check`、`mvp4_prompts/`、`demo/server.py` 的 `retrieve_chunks`。Truth-1 不碰前兩者；`demo/server.py` 兩邊改不同函式（`_ask_fact` vs `retrieve_chunks`），文字衝突小。**方向相反**：Answer-1 放寬 claim 核對、Truth-1 在其後加嚴，合併順序建議 Answer-1 先併、Truth-1 後併，T8 的開關關那列就是「Answer-1 後」的基準；兩者的效果靠開關分開。
  - Select-1：改 `reason.selection`、`spec_v3.py`；Truth-1 只改 `reason.reasoning` 一段，同檔不同函式。T5 若要改 `flow.ask`，先與 Select-1 確認它不改 `flow.py`（**UNKNOWN**，要看 Select-1 規格）。
  - Cloud-Trial-1：`deploy/`；Truth-1 不碰 `deploy/`（開關以環境變數傳，若要寫進 release 設定，交 Cloud-Trial-1）。
  - 建議（比照 COLLABORATION 對 `deploy/` 的「一次一個實作者」）：`demo/server.py`、`reason.py` 一次只讓一個 agent 改，同一天時先到先改、後者 rebase。

時程：11/24 上午 T1、規格經 fable-planner；11/24–11/25 開發 T2–T6、`reviewer`；11/25 晚（或 11/26）GPU T7＋T8；11/26 評審、報告、`rag-reviewer`；11/27 交付。

## 7. 風險與最不確定的三件事

風險
- 核對用的模型與產生回答的是同一個 Qwen3.6-27B int4，判斷可能和生成犯同樣的錯（相關性錯誤），T2 可能放行 q6h3-037 這類句子。
- T2 太嚴會把正確的跨語言 claim 判 `no`，事實題回答數下降；T3「至少一條 `yes` 才回答」會放大這個效果。T7 是第一個證據。
- 開發題只有 1 題確認事實錯誤（rd-023），開發題「0 錯誤」幾乎只證明 rd-023 修好且沒退步；封存三類能不能修好，要到 Gate-2 才看得到。
- 封存的三類錯可能不在 claim 核對這層（警報類可能在建議行），那 T2–T4 對它們無效，只能在 T5 交 `fable-planner`，時程放不進。

最不確定的三件事
1. **一次呼叫的語意核對能不能擋住「連結型」錯誤**：rd-023 的那句單看 quote 大致成立，錯在和「警報 12 的上限」連起來；T2 要求「照它在回覆中回答題目的讀法」判斷，但同一個 27B 模型能否分辨，沒有任何量測，T7 才知道。
2. **封存三類錯（f1s-b-016、f1s-b-046、q10h16-092）出在哪一層**：計數分不出來；q10h16-092 依「只有 v2 回答」推論是下一步在查資料 abstain 後作答，但選了哪一步未知。T1 結果可能把工作推到建議行或選型（不在本階段）。
3. **「事實題回答數不減」與「partial 標推論、只剩推論就不答」的取捨**：評審會不會把標明推論的行當成非錯誤，以及至少一條 `yes` 的規則會讓幾題 PASS 題變成不答，都沒有數字；基準（Update-1 新語料的開發題回歸）也還沒跑出來。
