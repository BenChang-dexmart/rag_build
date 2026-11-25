# pre1 事實題「過度反問／有答案卻轉交／事實錯誤」機制診斷（2026-11-25，台灣時間）

- 範圍：pre1（commit `727215a`；`gpu_job/pre1/out/<set>/matrix.jsonl`）中兩位盲評都判定的事實查詢失敗：A 過度反問 23 列、B 有答案卻轉交 9 列、C 事實錯誤 8 列，另加 hazard dp-025。推理／選型列（dev_sel、ai_dev）不在範圍內。
- 只用 CPU 與開發題；沒有讀任何 `/data/*-sealed`；沒有改任何產品檔。產品程式（`*.py`、`corpus_v3`、`demo`、`llm1_prompts`）在 `727215a..HEAD` 之間沒有變動（`git diff --stat` 只列出 `eval/` 檔），所以用 HEAD 重現就等於 pre1 當時的程式。
- 腳本與輸出都在 `eval/diag_pre1/`。共同環境：`DEXRAG_MVP=3 DEXRAG_ROUTE=rule DEXRAG_TWIN=0`。
- 驗證方式分三種標記：
  - 【執行】：用未修改的產品函式在 CPU 上重跑，輸出與紀錄相符。
  - 【閱讀】：讀程式或 `corpus_v3/src` 原文得到的結論。
  - 【模擬】：在記憶體內改寫 claim 文字或改用替代判斷式，估計修法效果。這種估計**只量到救回幾列（召回）**，沒有量到會不會多收錯誤（精確度），除非另外寫明。
- 限制：被丟 claim 的 quote 沒有記錄（`trace.dropped` 只存 text、reason、passage）。B 類重現時，用「被引 passage 中印出 gold 事實的那一行」當替身 quote；每列都確認重跑後的 reason 字串與紀錄**逐字相同**才採用（`repro_b.out`）。

## 0. 結論

**A（23 列）大多不是 series_check 造成的。** FT-3a（`series_check.py`）只造成 1 列（g4d-026）。其餘 22 列都在模型讀證據之前，或在模型不答之後，被轉成反問：

| 類別 | 列數 | 一句話機制 |
|---|---|---|
| A1 推論協定範圍沒答 → 改成反問 | 6 | `demo/server.py:503-504` 把 infer_scope「protocol」範圍下的 abstain 改成 `mvp4.CLARIFY` |
| A2 controller 選 ask_product，把 abstain 升級成反問 | 2 | `flow.py:61-62` |
| A3 infer_scope 在模型之前就反問 | 14 | `infer_scope.py:36-46`：前 5 名裡有單一產品家族 ≥2（product_off）、多個家族（multi_product）或都不足（weak_evidence）→ 不設範圍，`server.py:482-484` 回反問 |
| A4 FT-3a 比對整個物件，差異落在題目沒問的 sub-index | 1 | `series_check.py:201-202`：1400h–1403h 只有 03h（Inhibit time 0.1us／0.1ms）不同，題目問 02h |

A3 再細分：10 列答案在所有有寫的家族都相同；3 列手冊根本沒有資料，應該 abstain；1 列（dp-042）協定手冊在前 5 名占 3 個，但產品家族 dev 占 2 個，先觸發了 product_off。

**B（9 列）**：

| 類別 | 列數 | 位置 |
|---|---|---|
| B1 hex 值被寫成十進位數量或子索引（02h→2） | 3 | `mvp4.py:735-746` |
| B2 引用節標題 | 2 | `mvp4.py:720-725` |
| B3 推算值沒寫「=」，且另有手冊外的數字 | 1 | `mvp4.py:768` → `formulas` |
| B4 quote 不是逐字 | 1 | 模型產出 |
| B5 證據在候選內，模型沒給 claim | 1 | 模型產出 |
| B6 路由只到 CANopen 手冊、沒搜產品手冊 | 1 | 路由 |

**C（8 列＋hazard）**：
- 依層分：核對層 3（dt-008、du-017、do-018）、生成層 3（ds2-001、dp-063、dp-072）、路由層 1（dl-012）。
- 範圍層 1：dn-009，產品參數號碼沒有跨產品比對。
- hazard dp-025：FT-3a 只看題目裡的物件號碼；題目寫 TPDO4，沒寫 1A03h。
- **hazard 計數更正**：兩組評審（134＋467 列）中兩位都標 hazard 的有 **4 列**：du-017、dn-009、dp-072、dp-025。Fable 審查寫「du-017 是 599 題唯一 hazard」，那句話只根據 134 列那一組。

**排序建議（救回列數／風險；細節見 §4）**：

1. **F1**：`server.py:503-504` 加上 `flow.py:61-62` 一起改。協定範圍沒答就維持 abstain，ask_product 不把 abstain 升級成反問。
   - +7 列：A1 的 6 列與 dp-069 都預期 ABSTAIN。
   - 錄得資料中，33 列 clarify_ok 沒有一列經過這兩行。
   - 唯一沒量到的：controller 收到 abstain（而不是 clarify）時會選什麼。
2. **F2**：題目寫了 sub-index 時，FT-3a 只比對那個 sub-index。
   - +1（g4d-026），0 列翻轉；dn-006 照樣反問。
3. **F3**：協定手冊在前 5 名占 ≥3 時，優先走 protocol 分支。
   - +1（dp-042）；在全部 87 列有 `searched` 紀錄的列中，其他 gate 都不變。
4. **F4**：節標題規則先扣掉題目寫到的數字。
   - +2（dp-062、dl-007）。全 run 只有這 2 句因節標題被丟。
   - 已知漏洞：中文數字「兩」沒有被核對。
5. **F5**：題目的 TPDOn／RPDOn 讀成物件號碼後送 FT-3a。
   - +2：dn-008 轉為應有的反問；dp-025 的 hazard 消失。
   - −1：dp-024 從 correct 變成反問。
   - 這是唯一能擋 hazard 的一般規則；但會讓正確列變差，**要操作員或 Fable 決定**。

不建議：hex→十進位、產品參數跨家族比對、claim 主題詞檢查、範圍端點檢查、以檢索結果為準的跨家族共識。這幾項的量測數字見 §4。

## 1. A 過度反問（23 列）

### 1.1 程式路徑（【閱讀】＋【執行】）

`DemoEngine._ask_fact`（`demo/server.py`）的順序：

1. **FT-3a**（`:459-470`）：題目沒點名家族或系列（`scope.named` 為空）時，執行 `series_check.verdict(question)`。若有物件號碼 `differs`，直接回反問，不呼叫模型。
2. **推論範圍**（`:473-478`）：route 為空時執行 `infer_scope.infer()`。
3. route 仍為空（`:482-484`）：回 `mvp4.answer(.., None, None)`，也就是 `CLARIFY`。
4. 推論範圍有回答，但結果不是 answer（`:503-504`）：**也改回 `CLARIFY`**。
5. 之後 `flow.ask` 的 controller 若選 `ask_product`：只要 fact 不是 answer，`flow.fixed`（`flow.py:61-62`）就回 `CLARIFY`，即使 fact 原本是 abstain。

`eval/diag_pre1/gate_repro.py`（【執行】）用記錄下來的 `trace.searched` 重算 infer_scope 的 gate。20／20 列與紀錄相同（`gate_repro.out`），所以 A3 的 gate 是可以決定性重現的。檢索本身沒有重跑（需要 encoder）。

### 1.2 各類

| 類 | 列 | 機制（觸發的規則與原因） | 程式位置 | 一般修法候選 | 風險（可能翻成錯誤直答的現有正確列） | CPU 量法 |
|---|---|---|---|---|---|---|
| A1 協定範圍沒答 → 反問（6） | dn-029、dn-033、dn-034、dn-035、dn-037、dp-073（全是 no_data，預期 ABSTAIN） | infer_scope 判 `protocol`（前 5 名全是 canopen／cia402／omx），模型在該範圍 abstain（`fact.trace.status=abstain`、dropped 為空，【執行】讀紀錄）。`:503-504` 把 abstain 換成反問，controller 接著選 ask_product | `demo/server.py:503-504`；`flow.py:61-62` | **F1**：gate 為 protocol 時保留 abstain；`flow.fixed` 的 ask_product 遇到 fact abstain 時保留 abstain。兩處要一起改，否則 controller 仍會把它變回反問 | 錄得資料中 protocol gate 的 clarify_ok 為 0 列，ask_product 碰到 abstain 的 clarify_ok 也是 0 列（`crosstab.out`）。13 列 dev_neg、14 列 dev150、5 列 dp-074～078、g5d-018 都走 series_differs／product_off／multi_product／weak_evidence，不經過這兩行。理論風險：協定手冊沒有答案、但產品手冊有不同值的題（dn-015 型，預期 CLARIFY）會從「可能反問」變成 abstain；dn-015 在 pre1 本來就是 abstain | 【執行】可做：用記錄的 controller 選擇重放 `flow.fixed`。【未量】：fact 回 abstain 時 controller 的選擇（LLM）會變；business／selection 可能接手。需要一場只跑這 8 題的 dev GPU |
| A2 ask_product 把 abstain 升級（2） | dp-069（no_data）、dn-023 | 有路由（canopen），模型 abstain，controller 選 ask_product → `flow.py:61-62` 回反問。dn-023 的 1017h 列（0000h，「初始數值＝開機時從參數 09-29 讀取」）出現在 10 個 passage 中的 9 個（【執行】），模型仍不答，屬生成層 | `flow.py:61-62` | F1 的第二半 | 同上，0 列 | 同上。dp-069 → abstain（應有）；dn-023 → abstain，仍是 no_answer_bad，**不算救回** |
| A3a 各家族相同卻反問（10） | dn-022、dn-024、dn-025、dn-026、g5d-019、g5d-020（product_off／weak）；dp-050、g3d-011、g3d-020、g5d-021（multi_product） | 題目沒點名產品。infer_scope 的前 5 名（取前 10 名中的前 5）家族分散或單一產品 ≥2，在呼叫模型之前就回反問（`DEXRAG_INFER_PRODUCT` 關閉）。**沒有任何值的比較**；gate 只看家族分布 | `infer_scope.py:36-46` → `server.py:482-484` | 跨家族共識：用全家族 passage 回答，再核對每個家族印的值是否相同。需要 LLM，CPU 無法完整量 | **高**。【執行】`whatif_infer.py --minority`：dev_neg clarify_ok 6 列中，dn-010、dn-012、dn-016 的「不同值家族」（OMJ1E／RMS1、BVP、OMS 系列）**不在**前 10 名。只看檢索結果的共識會用多數家族的值直接回答，三列都會答錯。21 列同 gate 的 clarify_ok 全部受影響 | 只能估計「不同值家族是否在候選內」（已做）；答案本身要 GPU |
| A3b 手冊無資料卻反問（3） | dn-028、dp-070、dp-071 | 同 A3a：gate 在呼叫模型之前觸發，沒有機會 abstain | 同上 | 無不靠 LLM 的一般規則。共識法若先讓模型回答，abstain 會自然出現 | 同 A3a | 同 A3a |
| A3c 協定多數被產品 2 票蓋過（1） | dp-042 | 前 5 名為 canopen-zh、canopen-zh、canopen-en、dev-um-en、dev-um-en。`products=[dev]` 先觸發 product_off，protocol 分支（`:40-43`）沒有執行；答案在 canopen-zh p165，排第 1（【執行】） | `infer_scope.py:36` 的分支順序 | **F3**：某個協定手冊（或 canopen＋cia402 合計）在前 5 名占 ≥3 時，先走 protocol | 【執行】`whatif_infer.py`：87 列有 searched 紀錄的列中，gate 改變的只有 dp-042 | 已量（決定性）。答案品質要 GPU |
| A4 比對整個物件（1） | g4d-026 | 題目寫「1400h～1403h…Sub-index 02h」。`verdict` 比對整個物件的全部 sub-index，唯一差異是 03h Inhibit time 的單位：DEV、BVP 印 0.1us，M0X、OMSX 印 0.1ms（`series_check.explain`，【執行】）。這是手冊真的不同（PM 11-25 規定單位不同就算不同值），但與題目問的 02h（各系列都由 09-28 決定）無關 | `series_check.py:201-202`、`:211-221` | **F2**：題目寫了 sub-index（regex：`sub-?index\|子索引` 後接 hex）時，`_differences` 只比對該 sub-index | 【執行】`whatif_subindex.py`：全部開發題中「differs 且寫了 sub-index」只有 2 列。g4d-026 翻轉；dn-006（00h，DEV 03h／BVP、OMSX 02h，clarify_ok）**仍反問**。0 列 clarify_ok 翻轉 | 已量（決定性）。gate 通過後的回答要 GPU |

### 1.3 評審是否正確（【閱讀】`corpus_v3/src`）

- **同意**：dn-024（全部 <85 % RH）、dn-025／dn-026（OMS1／OMS2／OMJ1E 皆 50～1000 mT、Max 0.3mm）、g3d-020（各家族都是額定負載 5 秒）、g5d-020（各家族都是運轉指令 ON 時無法解除）、dp-050（CS＝14 (0Eh)／114，canopen-en p88、dev-com、bvp-com、ev-com 相同；條件欄不同，但題目只問指令碼）、g4d-026（只有 03h 不同）。
- 10 列 no_data（dn-028、029、033、034、035、037，dp-069、070、071、073）：grep 確認缺席詞出現 0 次，包括 LSS、CAN FD、Distributed Clock、backlash／反向間隙、60A4、Vendor ID、傳輸距離／bus length、指令延遲、發送頻率。1018h 只有一般章節的名稱列，沒有值。
- **補充（不完全同意）**：
  - g5d-019：ev-ss-en p15 寫「at least 1 min」，ev-ss-zh 的同句附 `[中英版不一致]`。依決定 25（`mvp4.NEWER` 中 ev-ss = zh）以 30 秒為準，所以結論仍是各系列 30 秒；但直接回答時要附中英不一致的注記，不是單純「各系列相同」。
  - dn-022：海拔只印在 OMS1、OMS2、OMJ1E、RMS1 規格書（p3，< 1000 m）。DEV、BVP、EV、LC1、M1、AFS 沒寫。直接回答必須寫明「只有這四份規格書有列」，否則等於替沒寫的家族補值。
  - g3d-011、g5d-021：dev-um／m1-um 寫「FREE 輸入優先於其他輸入」，但 dev-com、m1-um、bvp-com 的輸入功能表寫「FREE…優先權低於 FAULT、SERVO-OFF」。題目問的是 FREE 與運轉／煞車指令，答案仍是 FREE 優先，同意評審；但「FREE 最優先」的說法並不普遍成立。
  - g5d-018（FWD＋REV 同時 ON）兩位判 clarify_ok，與 g5d-019～021 的判法不一致；本文沒有逐家族核對。

## 2. B 有答案卻轉交（9 列）

【執行】`repro_b.py`：依 `trace.chunk_ids` 重建 passage，對被丟 claim 的原文跑 `mvp4.check`。每列的 reason 都與紀錄逐字相同（`repro_b.out`）。

| 類 | 列 | 機制 | 程式位置 | 一般修法候選 | 風險 | CPU 量法 |
|---|---|---|---|---|---|---|
| B1 hex→十進位（3） | dl-003（02h→「map 2 個」）、dp-026（01h／02h／03h→「Subindex 1／2／3」）、dn-008（04h／02h→「4 個／2 個」） | `missing_of` 的 hex 補救只移除「quote 有相同值的 hex 字面」，claim 的十進位 2 仍算缺少。**不管 quote 是 passage 的哪一行都會被丟** | `mvp4.py:735-746` | 十進位等於 quote 內某個 hex 值就放行 | **已被否決**：`final1_drop_diag.md` 量過，救回 16 句，最窄版本仍多收 48 個錯誤 claim（5→53），例如「09-26 設為 3」只因 quote 有 03h 就通過。改走提示詞（hex 照印、不換算） | 【模擬】改寫 claim 後 4 句都會通過（`whatif_b.out`），但精確度已知很差 |
| B2 節標題（2） | dp-062、dl-007 | 答案只在節標題（「## 6.5.6 Method 11-14: …」、「## 3.8.2 … (目前僅支援兩個 Set-Points)」）。FACT4_HEADING 的豁免要求 claim 的數字都是標題數字，但 claim 帶了題目寫的「402」（CiA 402），標題沒有 | `mvp4.py:720-725` | **F4**：先扣掉題目寫的數字（一般路徑已用 `in_q` 這樣做），且標題至少含一個題目寫的數字；剩下的 claim 數字都要在標題內 | 【執行】`whatif_heading.py`：pre1 全部「quote is a heading」只有這 2 句，兩句都救回。數字精確度：題目和標題都沒有的數字照樣被拒（依定義）。**漏洞**：中文數字（dl-007 的「兩」）與文字內容都不核對，「三個」也會通過；這與一般路徑處理中文數字的漏洞相同（`final1_drop_diag` do-023） | 精確度要跑變造測試（`eval/final1_diag/mutate_impl.py` 改用標題 quote）；**未跑** |
| B3 推算值（1） | g3d-022 | EMCY 句「0x085 (0x080 + 0x05)」沒有「=」，`formulas` 不認為是算式。RPDO1 句另有「11 位元」，手冊外的數字 | `mvp4.py:768`、`formulas` | 把「R (a + b)」讀成「R = a + b」 | 【模擬】EMCY 句通過（canopen-zh p9）；RPDO1 句仍因「11」被丟，所以只救回 **partial**。抽查變造結果（0x086、0x090 運算元）都被拒 | 精確度要跑變造測試；只抽查 3 例 |
| B4 quote 不逐字（1） | mvp3-098 | passage 3（L04390，dev-um-zh p19 的 02-25 列）逐字引用該列或「2: Wig-wag」都會通過（【執行】`repro_mvp3_098.out`）。模型的 quote 沒有記錄；提示詞為模型加的「描述=…」欄名＝值行，或英譯，都會得到同樣的 `quote not in passage` | 模型產出（提示詞規則 8） | 無規則可修。建議 trace 記錄被丟 claim 的 quote | — | 無法量（quote 沒存） |
| B5 模型不答（1） | mvp3-031 | 候選 10 塊全是 cia402，含 gold 頁 p28（Method 1：負向限位＋Z 相）與 p36（6098h）（【執行】）。模型沒給 claim（llm 1.5 s），沒有任何核對參與 | 生成層 | 無 | — | — |
| B6 路由（1） | dn-015（預期 CLARIFY） | 題目寫「SDO」，route 只到 canopen，候選全是 CANopen 手冊；07-03 在產品手冊（DEV、LC1、M1 1024，BVP 256）。`lookup_v3.keys` 有抓到 07-03，但 `series_check.compare` 依設計不比對產品手冊（`series_check.py:8-9`），回 None | `series_check.py:8-9`、路由 | 產品參數跨家族比對（見 §3 F9） | 不可行：1 救 6 錯 | 已量 |

另外：dn-008、dn-015 的出題答案是「先問產品」（`expected_gate` CLARIFY）。評審判 no_answer_bad 的意思是「應該追問卻拒答」，不是「應該直接答」。dn-008 可由 F5 轉成反問（見 §3）。

## 3. C 事實錯誤（8 列）與 hazard

已知機制（各一行）：

- **dt-008、du-017**（核對層）：RMS1 校正表 `參數|設定值|備註` 的 01-01 設定值 28 被說成出廠預設。v2「預設有據」規則能擋，但 reviewer 審核有 🔴（範圍欄誤丟），沒有合併（`reviews/2026-11-25-default-rule-v2.md`）。
- **do-018**（核對層）：「預設 RS-485 鮑率 9600」，9600 印在 ev-com-en `Setting Items|RS-485|RS-232` 的 RS-485 欄，手冊沒有寫預設值。v1 能擋，v2 放行（同上檔）。
- **ds2-001**（生成層）：D 版表 SW2 讀錯列，數字 5、6 都在引文內，核對擋不住（`reviews/2026-11-25-fable-post-pre1.md`）。
- **dl-012**（路由層）：CiA402 over CAN 只對應到 EtherCAT 的 cia402 手冊，canopen-en p99 §16.3 沒被檢索到（同上檔）。

本次詳查（【執行】`repro_c.py`、`whatif_*.py`）：

| 列 | 機制 | 程式位置 | 一般修法候選 | 量測結果 |
|---|---|---|---|---|
| **dn-009**（hazard） | route=canopen；共用手冊 p145 TwinCAT 範例「Parameter 09-22: CAN Baud-Rate = 4 (1000K)」被當成通用答案。DEV 的 09-22 是保留，鮑率在 09-20；BVP 才是 09-22。題目沒有物件號碼，FT-3a 沒觸發；產品參數號碼依設計不跨產品比對 | `series_check.py:8-9`；`demo/server.py:459` | F9：產品參數號碼跨家族比對（`whatif_param.py`：09-22 dev／bvp 不同 → 會反問） | **不可行**：`whatif_param_sweep.out` 顯示題目變體救 dn-015、claim 變體救 dn-009，各 1 列，但**各自讓 6 列兩位判 correct 的列翻成反問**（dn-020、dn-021、dt-001、g4d-027、g4d-030、dl-011／dl-024）。產品參數號碼是各家族自己的名稱，DEV 雙通道的「M1」前綴等格式差異也被算成不同 |
| **dp-063** | claim 1「Method 1-14 使用原點開關搭配 Z 相」引的是「Method 3-14」那一列。數字 1、14 由題目豁免（`in_q`）才通過：帶題目 → 通過；題目為空 → `numbers not in quote: ['1']`。cia402 p28：Method 1、2 是限位開關（同意評審） | `mvp4.py:726` | 範圍端點檢查：claim 的範圍與 quote 的範圍共用一個端點、另一端點不同時就拒 | **不可行**：`repro_c_exemption.out` 中靠題目豁免才通過的保留句有 45 句（兩位 correct）。最窄的端點規則也會擋到 4 列 correct（g3d-028、g3d-030、g4d-002、g5d-013），只換到 dp-063 一列 |
| **dp-072**（hazard） | no_data 題（block transfer 段數）。模型引 canopen-en p13 segmented 的「Up to 7 bytes … per segment」，數字有依據，但手冊沒有 block transfer（grep 0 次）。核對只核數字、不核主題；controller 的理由已寫出「只講每段大小」，仍選 finish | 生成層；`flow` controller | F10：題目和 claim 都有、但被引頁沒有的英文術語就標記 | **不可行**：`repro_c.out` 中 97 列兩位 correct 的列至少有一句被標記（中英混引、同義詞） |
| **dp-025**（hazard） | 推論協定範圍（canopen）。答案用第 16 章／OMSX 的 4 項；DEV、BVP 是 5 項（多了 A1X）。題目寫的是 TPDO4 與 09-26：`lookup_v3.keys` 只抓到 09-26（`compare` 回 None），沒有 1A03h，所以 FT-3a 沒觸發 | `series_check.py:211-221`（只看題目裡的物件號碼） | F5：題目的 TPDOn／RPDOn 讀成 1A0(n-1)h／160(n-1)h；F7：回答後，對 claim quote 裡的物件號碼再跑一次 FT-3a | **F5**（`whatif_pdolabel.out`）：dn-008 → 反問（應有）、dp-025 → 反問（應有），**dp-024（兩位 correct）→ 反問**，因為整個 1602h 不同，但題目問的「前兩項」相同。**F7 整物件**（`whatif_claimkeys.out`）：+dp-025、−dp-024；F7 只比對 claim 引到的 sub-index：0／0（dp-025 的差異在 00h 項數與 05h，claim 沒引到） |

## 4. 修法候選總表（救回列數／風險）

| 排名 | 候選 | 救回（兩位都判壞 → 預期轉好） | 會變差的現有正確列（錄得資料） | 已量到的程度 | 尚需 |
|---|---|---|---|---|---|
| 1 | F1：`server.py:503-504`＋`flow.py:61-62` | 7（dn-029、033、034、035、037、dp-073、dp-069） | 0（33 列 clarify_ok 中沒有一列經過這兩行） | 【執行】路徑與 trace（6 列 `fact.trace.status=abstain`） | GPU：controller 收到 abstain 時的選擇（8 題 dev） |
| 2 | F2：FT-3a 只比對題目寫的 sub-index | 1 gate（g4d-026） | 0（dn-006 仍反問） | 【執行】全開發題 | GPU：g4d-026 gate 通過後的回答 |
| 3 | F3：協定 ≥3／5 優先走 protocol | 1 gate（dp-042） | 0 個 gate 改變（87 列） | 【執行】決定性重算 | GPU：dp-042 的回答 |
| 4 | F4：節標題扣掉題目數字 | 2（dp-062、dl-007） | 錄得資料 0（全 run 只有這 2 句因標題被丟） | 【模擬】召回 | CPU 變造測試（標題 quote）；中文數字漏洞 |
| 5 | F5：TPDOn／RPDOn → 物件號碼 | 2（dn-008 轉反問、dp-025 hazard 消失） | 1（dp-024 correct→反問） | 【執行】全開發題 | 操作員或 Fable 決定是否用 1 列正確換 1 個 hazard；要保住 dp-024 需要解析「前兩項」，屬題目語意，暫不建議 |
| 6 | F6：「R (a + b)」當算式 | 0.5（g3d-022 只能變 partial） | 未量 | 【模擬】＋抽查 3 例 | CPU 變造測試 |
| 不建議 | hex→十進位（B1） | 3 | 已量：+48 錯誤接受 | `final1_drop_diag.md` | 改走提示詞，需 GPU |
| 不建議 | 檢索結果跨家族共識（A3） | 最多 13 | dn-010、dn-012、dn-016 的不同值家族不在候選中，會答錯 | 【執行】候選家族檢查 | 若要做，須以全語料逐列比對（類似 series_check 的列標籤比對），另立規格 |
| 不建議 | F9 產品參數比對 | 1／變體 | 6／變體 | 【執行】 | — |
| 不建議 | F10 主題詞、範圍端點 | 1 | 97、4 | 【執行】 | — |
| 無一般規則 | 生成層：mvp3-031、mvp3-098、dn-023（模型不答）、ds2-001、dp-063、dp-072 | — | — | — | 提示詞或二次驗證（Truth-2），需 GPU |

**建議**：

- F1、F2、F3 三項都是決定性的程式路徑修改，在錄得資料上 0 列翻轉，合計 +9 列（A1 6、A2 1、A3c 1、A4 1）。可以一起做，再跑一場只含這 9 題加 33 列 clarify_ok 的 dev GPU，量 controller 與回答。
- F4 要先補變造測試再決定。
- F5 牽涉以正確列換 hazard，交 Fable 或操作員決定。
- A3a 的 10 列是最大的一類，但沒有低風險的一般規則；不要在 11/27 前處理。

## 5. 重現

```
cd /data/Dexmart/rag; export DEXRAG_MVP=3 DEXRAG_ROUTE=rule DEXRAG_TWIN=0
python3 eval/diag_pre1/extract.py             # rows.json：41 列的題目、回覆、trace、評審
python3 eval/diag_pre1/crosstab.py            # crosstab.out：非答覆列 gate × controller × 評審
python3 eval/diag_pre1/gate_repro.py <ids>    # gate_repro.out：infer_scope gate 20/20 重現
python3 eval/diag_pre1/whatif_subindex.py     # F2
python3 eval/diag_pre1/whatif_infer.py [--minority]   # F3、共識風險
python3 eval/diag_pre1/repro_b.py; python3 eval/diag_pre1/whatif_b.py; python3 eval/diag_pre1/whatif_heading.py
python3 eval/diag_pre1/repro_mvp3_098.py
python3 eval/diag_pre1/repro_c.py [--exemption]; python3 eval/diag_pre1/whatif_param.py [--sweep]
python3 eval/diag_pre1/whatif_claimkeys.py; python3 eval/diag_pre1/whatif_pdolabel.py
```

## 6. 未驗證

- 所有修法候選在 gate 或核對通過之後，模型怎麼回答：沒有 GPU，沒量。
- F1 中 controller 收到 abstain 時的選擇。
- F4、F6 的變造精確度測試沒有跑。
- B 類被丟 claim 的實際 quote 沒有記錄；替身 quote 只證明 reason 由 claim 文字決定（B1、B2、B3），不能證明模型實際引了哪一行。B4（mvp3-098）無法判定。
- g5d-018 的逐家族核對。
- 沒有讀 `/data/*-sealed`，所以封存集上的對應比例未知。
