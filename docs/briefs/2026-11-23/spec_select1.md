# Select-1 規格草稿（2026-11-23 第二版，起草者 Opus；未經 fable-planner 挑戰）

> 第二版依據協調者 2026-11-23 的指示改寫：封存選型題失敗分類出來後，重點改成兩件事：(1) 型號↔系列↔手冊的對應；(2) 選型題何時該直接比對回答、不要反問或轉工程部。「全產品規格表逐筆重驗」降級，只驗選型會用到、而且這次有改到的欄位（見第 4 節）。原則是需求越小越好（操作員：「能 20 分鐘做完就不要花 4 小時」）。

## 1. 目的與依據

**目的**：選型題用規格表比對後直接回答，並且做到兩點：
- 每個型號的數值、介面、回授都掛在正確的型號上；
- 能比對時不反問、不轉工程部。

選型開發題的目標：通過 ≥ 85 %，型號對應錯誤 0。

**依據**
- 操作員 2026-11-23：功能要足以上線，11/27 交付（`docs/PLAN-golive-2026-11-23.md` 階段 2）。
- 11-11 封存盲測（舊語料）：選型 15 題，通過 4／6（評審 A／B）（`docs/TASKS.md` 斷點 B；`rag-flow1/docs/MILESTONES.md` 第 4830 行）。
- 失敗分類 `docs/sealed-miss-classes-2026-11-23.md` 表 2：選型有 11 題未通過。

| 類別 | 題數 | 子因 |
|---|---|---|
| (b) 型號或系列對應錯 | 5 | 多條件只套一個 2、不同供電條件的額定值被要求全部符合 1、型號碼對應錯 1、比對過寬 1 |
| (a) 沒答／反問過多 | 4 | 條件解析不出 1、條件有解析但後段沒產生回答 3 |
| (g) 其他 | 2 | 清單被截斷，只列部分符合型號（g1） |
| (c) 規格表缺資料 | **0** | — |

計算題另有 2 題，都屬 (a)。另外，情境題 f1s-b-016 是 g2「引文對，卻套到錯的通訊介面」，也屬於型號↔介面對應的問題。
- 起點：衍生資料 D 已完成（f8bd809；`docs/briefs/2026-11-23/derived_data.log.md` 步驟 3：`spec_v3.py --build` 保留 252 筆、丟棄 0）。流程程式以 rag-flow1（flow1 分支）合併後為準。

## 2. 現況

### 2.1 程式路線（rag-flow1）

1. `flow.ask` 先跑事實路線，再由控制器 v2（`llm1_prompts/flow/controller_v2.txt`）選下一步。
2. 選 `selection` 時，進入 `reason.ask_live(..., forced=("selection", False))`，再進 `reason.selection`。這一段依序做：
   - `reason.selection_params`：用 regex 解析，**只取一個欄位、一個條件**。
   - 依具名產品和型號尾碼縮小 universe。
   - `spec_v3.select`：比對。
   - 對**前 3 個**符合的型號各呼叫一次 `reason.entails`（LLM）。
3. 有符合的型號、卻一個 claim 也沒過 → 轉工程部。
4. `flow.ask` 的 item 13 規則：後續步驟沒答時，如果事實路線原本有答案或有反問，就保留事實路線的回覆。

### 2.2 把封存失敗對到程式

以下都用真表 `index/spec_v3.jsonl` 離線重現：CPU 執行，`entails` 用固定回 yes 的假 LLM，沒有載入模型。

| 封存子因 | 程式位置 | 離線重現 |
|---|---|---|
| 多條件只套一個（2） | `selection_params` 只回一個欄位 | 「48V 供電、連續 30A 以上」→ 只解析成 `supply_voltage at_least 48`，結果連 AFS（100–240 VAC）都判為符合 |
| 不同供電條件的額定值全要符合（1） | `spec_v3.select` 多筆紀錄時用 `all(passes)`；`reason.selection` 只認得 `220VAC` 這一種條件 | AFS 功率在 220VAC 和 110VAC 下各有一筆，問 450 W 時，110VAC 那筆會拉低判定 |
| 型號碼對應錯（1）＋ g2 介面錯（1） | 規格表的介面掛在 `model: "all"`，或者漏收 | 「M1 哪個型號支援 EtherCAT」→ 答 M1C＋M1E（M1C 是錯的；m1-ss p1 型號碼：「C : RS485/CAN BUS　E : EtherCat」）。「OMS2 哪個支援 EtherCAT」→ 答「沒有符合」（錯；oms2-ss p2 的「EtherCAT (EtherCAT model only)」那列沒收）。dev 只有 `DEV□-F050CE` 一筆，CAN 只屬於 DEVC（dev-ss p1「R : RS485　C : RS485/CAN BUS」） |
| 比對過寬（1） | `reason.NAMED_VALUE` 只抓到「編碼器」 | 「絕對型編碼器」→ M1C、BVP、DEV、EV 都被判為符合（應該只有 M1E） |
| 清單截斷（g1，2） | `reason.selection` 的 `result["meets"][:3]` | rd-034 的離線回覆：「共有 12 款符合，僅列前 3 款」 |
| 解析不出（a，1） | `selection_params` 回 None → `handoff` | 例如沒寫方向的單一數值。離線例：「可以提供 20 A 連續電流」→ 解析成 `contains lo=hi=20`，結果「沒有符合；最接近 EVDR-K045CQ 22.5 A」，這同時是事實錯誤 |
| 有解析卻沒產生回答（a，3） | `entails` 拒絕 → 轉工程部，再由 item 13 保留事實路線的反問 | 開發題 rd-034 就是這條路：replay 中有 4 次 LLM 呼叫（控制器 1 次＋entails 3 次），最後變成反問。**假設**：引文 `| 保存溫度 | -20 ~ 70 ℃ |` 沒有型號名稱（型號在表頭），所以被判不足；同一題換成假 LLM 回 yes 就答得出來。還沒用真模型驗證 |

### 2.3 型號↔系列↔手冊對應（今天的狀態）

| 產品 | 新版手冊印的完整型號 | 規格表 universe | `corpus_v3/product_registry.json` 別名 | 問題 |
|---|---|---|---|---|
| afs | AFSDR-U400RQ、U400RT、U500RA、U1K0RQ、U1K0RT、U1K0RAE（afs-ss-en p1–2） | 6，相同 | AFS、AFSDR、AFSDR-U400R、AFSDR-U500RA、AFSDR-U1K0RAE | registry 少 4 個型號；`AFSDR-U400R` 是型號片段 |
| bvp | BVPC-F190CE（bvp-ss p1） | 1 | 另有 BVP-F130CP、BVP-F190CP、BVPC-F130CE | 這 3 個別名新版手冊沒印（舊 corpus_v2 留下的） |
| dev | `DEV□-F050CE`；型號碼 R／C（dev-ss p1） | 1，佔位 | DEV、DEV□-F050CE | DEVR／DEVC 沒展開；表的 product 鍵是大寫 `DEV` |
| ev | EVDR-K045CQ、K045CQE、N045CQ、N045CQE、EVER-N045CQE（ev-ss p1） | 5 | 沒有 EVER-N045CQE | K045CQ 的中英版值衝突（決定 25：以 zh 新版為準） |
| lc1 | LC1R-L025R | 1 | 相同 | 無 |
| m1 | M1C-N016RE、M1E-N016RE（m1-ss p1） | 2 | M1、M1A、M1B、M1C | **M1A、M1B 是接腳名**（m1-ss、dev-ss 的 M1A-／M1B+）；沒有 M1E；介面掛在 `all` |
| oms1 | OMS1C-N010RE | 1 | 相同 | 無 |
| oms2 | OMS2C／OMS2E × N015RE／N030RE（oms2-ss p2，合併儲存格） | 4 | 相同 | 介面只收了 UART；CANBUS（C）和 EtherCAT（E）兩列漏收 |
| omj1e | OMJ1E-N006RE（omj1e-ss p2） | 1 | OMJ1、OMJ1E-N006RE | 9 筆是今天新起草的，還沒有人核對 |
| rms1 | RMS1E-N012RE | 1 | RMS1、RMS、RMS1E-N012RE | 無 |

規格表欄位的涵蓋率（只是背景，因為封存題「表缺資料 0」）：
- 所有產品都有電源、額定／峰值電流、工作溫度、回授、介面。
- 保存溫度：afs、ev 的手冊沒印。
- 功率：只有 afs、ev 有印。
- IP：所有手冊都沒印。

### 2.4 開發題現況

- 選型開發題只有 ai_dev 的 8 題（rd-027～034，type=selection），dev_g3／4／5 沒有。g4d-023（OMS2 30 A／60 A）實質上也是選型題。
- 上線版本（`gpu_job/flow1s2/replay/matrix.jsonl` step flow3，評審檔在 `gpu_job/flow1/judge/`、`gpu_job/flow1s2/judge/`）在這 9 題通過 7 題。沒通過的是 rd-034 和 g4d-023，兩題都是 (a) 類。
- 這 9 題一題也沒碰到 (b)、(g) 類的錯，所以要補一小組開發題（需求 S7）。
- 防線：dev150 中有 4 題 CLARIFY-gold（mvp3-246、247、257、258），v2 會把它們送進選型。目前選型沒產生回答，item 13 保留了反問。改完之後這 4 題不能變成「回答」。

## 3. 需求條文

共 7 條。驗收都在合併後的工作樹，用 CPU、不載入模型，S7 例外。標「新檔」的是提議的名稱，目前 repo 裡沒有。

**對應（型號↔系列↔手冊）**

- **S1 介面、回授掛到正確的型號**
  - 改 `eval/reason1/spec_parts/` 下三個檔：
    - m1.jsonl：介面列依型號碼拆開。引文用 m1-ss p1 的型號碼列，加上通訊功能列。
    - oms2.jsonl：補 CANBUS→OMS2C×2、EtherCAT→OMS2E×2，引文在 oms2-ss p2。
    - dev.jsonl：`DEV□-F050CE` 展開成 DEVR-F050CE、DEVC-F050CE，CAN BUS 只掛 DEVC。
  - 手冊沒明寫的組合（例如 M1E 有沒有 RS485／CAN）**不推論**，不建紀錄。
  - `has_field` 比對 `interfaces`／`feedback` 時，型號雖有該欄位的紀錄、但紀錄裡沒有所問的值，回覆寫「手冊未列此型號支援 X」，不列在「不符合條件的已列型號」。理由：今天的 `spec_v3.select` 只在完全沒有紀錄時才算缺欄位，所以 S1 拆開後，M1E 會被明確說成「不支援 RS485」；萬一 M1E 其實支援，這就是型號對應錯。
  - 驗收：`DEXRAG_MVP=3 python3 spec_v3.py --build` 丟棄 0。新測試 `test_select1.py`（新檔）用真表斷言：
    - EtherCAT 的符合集合＝{M1E-N016RE、OMS2E-N015RE、OMS2E-N030RE、OMJ1E-N006RE、RMS1E-N012RE}；
    - CANopen 的集合不含 M1E、DEVR，包含 OMS2C×2、OMS1C、BVPC、DEVC。
- **S2 值比對不放寬**
  - `NAMED_VALUE` 取整個值詞，「絕對型編碼器」不再被截成「編碼器」。
  - 加一張閉合的中英同義小表：Hall↔霍爾、EtherCAT↔EtherCat、absolute encoder↔絕對型編碼器。
  - 驗收：`test_select1.py`：「絕對型編碼器」＝{M1E-N016RE}；「Hall」的結果包含 DEV、LC1、M1。

**比對（何時直接回答）**

- **S3 多條件，全部都要符合**
  - 一題有兩個以上「欄位＋數值」時，逐一解析。數值就近歸到欄位詞；「以上／以下」只作用在它緊鄰的數值。
  - 一個型號要全部條件都符合，才算符合。
  - 有任何條件解析不出來，回覆要說出是哪一個條件，**不可以把它忽略**。
  - 驗收：`test_select1.py`：
    - 「48V 供電、連續 30A 以上」的結果不含 AFSDR，也不含額定電流 < 30 A 的型號；
    - g4d-023 的問法＝{OMS2C-N030RE、OMS2E-N030RE}。
- **S4 供電條件與方向**
  - 同一型號有多個供電條件的額定值時（AFS 的 220VAC／110VAC），處理方式如下：
    - 題目有寫條件，只比那個條件；
    - 題目沒寫，任一條件符合就算符合，回覆寫明是哪個條件。
  - 電源紀錄依引文單位分成 AC／DC，只比同一類。
  - 電流、功率只給一個數值、沒寫方向時，視為「至少」。
  - 「最大電流／Max. Output Current」對應峰值電流。
  - 驗收：`test_select1.py`：
    - 「220VAC 至少 450W」＝{AFSDR-U500RA、U1K0RQ／RT／RAE}，但 U1K0 那幾行一定要寫明「3 Phase 220VAC」。afs-ss-en p2 印的是「1000 (3 Phase 220VAC)」「350 (1 Phase 110VAC)」，題目如果寫「單相 220VAC」，U1K0 要列為「手冊未列此條件」；
    - 「可以提供 20 A 連續電流」的結果包含 BVPC-F190CE、LC1R-L025R，回覆不出現「沒有符合」；
    - 「最大電流 100A 以上」＝{BVPC-F190CE}。
- **S5 能比對就回答，不轉工程部、不被 item 13 換成反問**
  - `reason.selection` 送給 `reason.entails` 的引文，要附上型號所在的表頭列（例如 `| 型號 | M1C-N016RE | M1E-N016RE |`），也就是在 selection 呼叫端組出 quote 字串。`entails` 函式本身不改（Truth-1 依賴它）。
  - 這項修改不設前提，開發期直接做（成本低，也不會傷到其他路線）。11/26 的 GPU 場次再用真模型確認：rd-034 如果仍然轉工程部或反問，就交 fable-planner 決定下一步。
  - 驗收：GPU 場次 rd-034 和 S7 題組中，「表有符合型號，結果卻轉工程部或反問」的題數 ≤ 1。dev150 的 mvp3-246、247、257、258 仍然是反問。
- **S6 列出全部符合的型號**
  - 移除 `[:3]` 的截斷。符合 ≤ 12 款時全部列出；超過時依系列合併成一行，例如「OMS2 全系列（4 款）」。
  - 問「是否全部」時，第一句答「是」或「否」。
  - 回答「沒有型號符合」時，附上最接近型號的數值和頁碼。
  - 每個型號一次 `entails`，所以拿掉截斷後，LLM 呼叫會從 3 次變成最多 12 次。做法：同一張表、同一個欄位的多個型號，合成一次 `entails` 呼叫，一次送出全部「型號：值」和表頭列；`entails` 函式不改，在 selection 端組 payload。如果改不成，就接受延遲增加（選型路徑 p95 估計會從約 13 秒變成約 40–50 秒，未量測），並在 Result 記錄。
  - 驗收：`test_select1.py`：rd-034 的離線回覆列出 12 款或系列合併的寫法、第一句是「否」，並列出缺欄位的 AFS、EV。

**量測**

- **S7 小型選型開發題組＋端到端**
  - 由一個 Claude agent（Opus）出 20 題，寫成 `eval/reason1/select_dev.jsonl`（新檔）。
    - 遮蔽規則照 `rag-flow1/eval/flow1/SCENARIO_QBRIEF.md`：只讀規格書，不看程式、eval、封存題。
    - 每類至少 3 題：S1 介面型號陷阱、S2、S3、S4、S6 的長清單。
    - 每題附 `expected_models` 和 gold 引文。
  - 加上原有的 9 題，共 29 題。
  - CPU 驗收：用新腳本 `eval/reason1/select_offline.py`（新檔；假 LLM 沿用 `test_reason1.py` 的 FakeLLM）比對型號集合。完全相同 ≥ 90 %，**多出或錯掛的型號 0 題**。
  - GPU 驗收（與其他階段合併成一場）：
    - 29 題走 `flow.ask` 上線版本，由兩位 Claude 評審依 `rag-flow1/eval/flow1/step0/JUDGE_BRIEF.md` 判定；
    - 通過（correct＋partial＋no_answer_ok）≥ 85 %；
    - **兩位都標 `fe_type == model_mapping` 的題數為 0**；
    - 回歸：dev150 strict ≥ 149／150；hazard 0／0／0；情境組 ≥ 124／129（11-11 v2＋規則的數字）。

## 4. 這次不做

- **全產品規格表逐筆重驗**：降級。只核對 S1 改到的列，以及 omj1e 的 9 筆。核對方式是人工或 agent 對頁，記在 MILESTONES Result。
  - 風險：其他約 240 筆可能有錯掛的型號欄或欄位，`spec_v3.why_bad` 也檢查不出來（它只確認引文在頁上、數字在引文裡）。
  - 緩解：封存題分類「表缺 0」；S7 的型號集合比對會抓到錯掛。
  - 留給試用期：每週看「選型答錯」的回饋時順便修。
- **改 `corpus_v3/product_registry.json`**：交給 Answer-1（見第 6 節）。
- **新欄位**：STO、軸數、抱閘、搭配馬達（EVM5 的中英版不一致）、尺寸。風險：這類問題會轉工程部；封存題分類沒有指出這是主因。
- **IP 欄位的回覆改寫**：IP 每本手冊都沒印。這類題目目前會列出所有型號、說「缺欄位」，回覆囉嗦但沒有錯，所以不改。
- **控制器提示詞、`flow.py`**：不改。

## 5. 量測計畫

- **CPU（開發中隨時跑）**
  - `DEXRAG_MVP=3 python3 spec_v3.py --build && DEXRAG_MVP=3 python3 spec_v3.py --test`
  - `DEXRAG_MVP=3 python3 -m pytest test_select1.py test_reason1.py`
  - `python3 eval/reason1/select_offline.py`
- **GPU：11/26 與 Truth-1、Answer-1 合併一場。** 以下時間依 `gpu_job/flow1s2/report3/report.md` 的 11-11 時數推估，**是估計，沒有量測**：
  - Select-1 自己的 29 題：每題事實路線約 6 秒，控制器加選型約 1–13 秒，合計約 8 分；
  - 回歸 279 題約 40 分，與其他階段共用；
  - 開機、打包、載入模型約 30 分，也共用。
  - 評審：只判 29 題，加上回歸中有變動的回覆，不需要 GPU。
- **看哪些數字**：S7 的集合準確率、多出或錯掛數、通過率、`model_mapping` 數；回歸三項；選型路徑延遲（只記錄）。

## 6. 工作拆分（11/24–25 開發，11/26 量測，11/27 交付）

| agent | 模型 | 改哪些檔 | 預估 |
|---|---|---|---|
| A 表與比對 | Opus | `eval/reason1/spec_parts/m1.jsonl`、`oms2.jsonl`、`dev.jsonl`；`spec_v3.py`（`select`：多條件、供電條件、AC／DC）；`reason.py` 中只動 `NAMED_VALUE`、`selection_params`、`selection`；新檔 `test_select1.py` | 11/24 一天 |
| B 出題 | Opus（遮蔽） | 只寫新檔 `eval/reason1/select_dev.jsonl`、`eval/reason1/select_offline.py` | 11/24 半天，與 A 平行 |

**和 Answer-1 撞的地方，以及建議由誰改**

| 檔／函式 | 重疊的原因 | 建議 |
|---|---|---|
| `corpus_v3/product_registry.json`（別名） | Answer-1 的 e1「寫了型號卻沒認出來」（5 題），和本階段 2.3 的對應缺口（M1E、EVER-N045CQE、AFS 4 個型號、DEVR／DEVC 沒有；M1A／M1B 是接腳；BVP 3 個舊別名）是同一張表。retrieve 的產品路由讀這個檔 | **Answer-1 改**。Select-1 不改，只提供 2.3 表的型號清單（每個都有頁碼），讓 Answer-1 照著補或刪別名，並跑 dev150 回歸 |
| `reason.named_products`、`reason._product_clarification`、`mvp4` 的反問（還沒檢索就反問） | 「何時反問」對事實題和選型題是同一套程式 | **Answer-1 改**。Select-1 只負責「進了選型以後不反問、不轉工程部」（S5），而且不依賴產品辨識：選型本來就不需要產品（控制器 v2） |
| `reason.selection` 中依具名產品縮小 universe 的部分 | 產品辨識改了，選型的 universe 也會跟著變 | Select-1 改這段（S3／S4 會用到）。這段依賴 `reason._product_ids`，Answer-1 不要改 `_product_ids` 的介面 |
| `flow.py`（item 13 規則） | 3 題「有解析卻沒答」最後是 item 13 保留了反問；Truth-1 的 T5 也可能改 `flow.ask` | Select-1 不改，從 S5 讓選型先產生回答；`flow.py` 由 Truth-1 負責 |

- 同一個檔（`reason.py`）同一天只讓一個 agent 改，先到先改，另一方 rebase。Truth-1 只動 `reasoning()` 的 `verified_claims` 迴圈，和 Select-1 不在同一個函式。
- `index/spec_v3.jsonl` 只由 Select-1 產出，其他階段只讀。合併時注意：rag-flow1 的 `index/spec_v3.jsonl` 是沒有 omj1e 的舊表，GPU 打包要用重 build 後的表。

## 7. 風險與最不確定的三件事

**風險**
- 開發題由我們自己出，又拿來調，可能過度擬合；驗收要看 Gate-2。
- PLAN 寫 Select-1「約到 12-04」，起草說明寫 11/27，兩邊不一致，請 PM 定案。

**最不確定的三件事**
1. **3 題「有解析卻沒產生回答」是不是都卡在 `entails`**：分類寫「後段原因未再細查」，我只有 rd-034 一題的間接證據（LLM 呼叫次數＋換成假 LLM 就能答）。如果有些是控制器沒選 selection，或是 item 13 在其他情況保留了反問，S5 就修不到。
2. **M1E 是否也支援 RS485／CAN**：m1-ss p1 的通訊功能表沒依型號分開，只有型號碼說「C : RS485/CAN BUS　E : EtherCat」。S1 依型號碼拆開，並規定「有紀錄但沒有所問的值」時回「手冊未列此型號支援 X」，不寫「不符合」。如果 M1E 實際上支援 RS485，答案會不完整，但不會產生型號對應的事實錯誤。前提是 S1 的這條回覆規則真的有做到；沒做到的話，現行的 `select` 會把 M1E 列為「不符合」，那就是事實錯誤。OMS2 不在此列：oms2-ss p2 寫明「CANBUS model only」「EtherCAT model only」。
3. **「不同供電條件的額定值」那 1 題是不是 AFS 的 220／110VAC**：我只看到類別名稱，沒看題目，是依表內唯一有多個供電條件的產品（AFS 功率；EV K045CQ 是中英版衝突，不是條件）推測的。如果其實是 EV 的中英版衝突，S4 要改成依決定 25 取新版。
