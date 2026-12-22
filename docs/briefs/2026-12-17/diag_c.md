# diag_c：「該答沒答」分層診斷（開發題，2026-12-17）

範圍：唯讀。只讀非封存資料；沒有讀任何 `/data/*-sealed/`；封存部分只引用 `docs/reports/2026-12-17-gate4-verdict.md` §三與 `2026-12-15-gate3-verdict.md` §二的文字。沒有改任何檔案，除了這份報告。
標記：【實測】＝我用現有紀錄或 CPU 重算；【讀碼】＝讀 `/data/tmp/dx/cand3` 原始碼；**推論**＝沒有直接證據。

## 0. 結論（先看這段）

1. 開發題對不上 G4 的兩類：retrieval_miss 與 product_id。729 題開發題（run2 設定）裡，「正確頁沒進候選、而且沒答」是 0 題；「點名產品卻沒辨識」的未答也是 0 題。這兩類在 G4 各佔 2 題（1 %），開發題量不到，要看封存 trace 才能診斷（見第 6 節，我不能讀）。
2. 開發題量得到的兩類，原因很具體：
   - 程式核對刪掉正確句子（check_dropped_right）12 題，全是 `mvp4.check` 的三條規則：數字核對 8 題、標題規則 2 題、引文逐字核對 2 題。
   - 不必要反問 6 題，全是 `infer_scope` 的 S1 決策表（`decide()`）：群組集合比對太脆弱，或檢查剔除讓群組只剩 1 組。
3. 若全部修好，開發題比例推到 200 題是每 200 題最多救回約 5.8 題（上限，不是預期值）；比較可能的安全修法只救 1–3 題（見第 5 節）。
4. 重要前提：Gate-4 跑的設定是 `DEXRAG_ROWNUM`、`DEXRAG_ROWPRINT` 未設，`DEXRAG_ONESERIES=1`（`gpu_job/gate4_launch.out` 第 15 行），對應 **run2**（cand2 `78602c3`，run3 verdict 寫「開關關與 cand2 事實路徑逐位元相同」）。run3（cand3 `3299915`，ROWNUM 開）不是出貨設定，所以下面都以 **run2** 為準；run3 只用來交叉對照（第 7 節）。

## 1. 資料與方法

- 回覆與 trace：`gpu_job/run2/out/*/matrix.jsonl`（729 題，每題有 `fact.trace`：route、gate、chunk_ids、dropped 含 quote、llm_raw）。
- 分層：用 `eval/flow1/layer_report.py` 的 `classify()`，但路由與 chunk 解析換成 cand3 的產品函式（`retrieve.doc_products`、`demo/server.search_route`、`mvp4.passage/widen`）；729 題 chunk id 全部解析成功。gold 取題目檔的 `gold`（dev150 用 `evidence`）。
- 評審：run3 盲評檔 `gpu_job/run3/judge/*`（X／Y 順序隨機）。我用回覆文字比對 `assembled/pairs.jsonl` 的 `off_reply`，把 X／Y 對回 run2（OFF）回覆，得 550 題的 A、B 判定。其餘未答題用 pre1 評審檔（`gpu_job/pre1/judge*`，舊 commit，只作參考並標明）。沒有任何一方評審的題標「未評」。
- 限制：【實測】`trace.chunk_ids` 只存最後進模型的候選。**沒有 BM25／dense／rerank 各路排名**，見第 3 節。
- 開發題集是為特定弱點出的題（例如 dev_list 專測列表題），分布不等於客戶題。比例推算偏高估（**推論**）。

## 2. 開發題各分層題數（run2，729 題，狀態不是 answer 的共 140）

| 狀態 | 題數 | 說明 |
|---|---|---|
| 鑰匙就是 ABSTAIN，系統也 abstain | 71 | 正確 |
| 鑰匙是 CLARIFY，系統反問或拒答 | 37 | 計為正確（含 2 題拒答，未逐題評） |
| dev_noprod 控制題反問、dt-010、g5d-018 等經評審判正確的未答 | 10 | 正確（沒寫產品本來該問，或手冊無預設值） |
| 鑰匙 PASS／無鑰匙，系統沒答（兩位評審或 pre1 兩位都判該答，或依鑰匙） | **22** | 本報告的對象 |

合計 71＋37＋10＋22＝140。（鑰匙 CLARIFY 與控制題的歸類是我依鑰匙與 pre1 評審手工分的，不是逐題評審。）

22 題「該答沒答」的分層（列出能確認的評審來源）：

| 分層 | 題數 | 題號 | 評審來源 |
|---|---|---|---|
| check_dropped_right（核對刪對的句子） | 12 | dd-005、dl-003、dl-007、dp-026、dp-062、g3d-022、ls-025、ls-027、ls-029、ls-030、mvp3-098、rq-027 | 10 題 run3 盲評 OFF 側 A、B 都判該答；dl-007、dp-026 為 pre1 兩位都判 no_answer_bad（舊 commit，run2 仍是 abstain 且 drop 原因相同） |
| unnecessary_clarify（不必要反問） | 6 | dp-050、g3d-011、g3d-020、g5d-020、dsc-001、dsc-003 | dp-050、g3d-011、g3d-020、g5d-020 為 pre1 兩位都判 clarify_bad；dsc-001、dsc-003 未評，依題目鑰匙 PASS 計 |
| 模型自己回 insufficient | 2 | mvp3-031（A、B 都判該答）、ds3-020（未評，鑰匙 PASS，gold 頁 lc1-ss p4 在候選內） | 見註 |
| 搜尋範圍（protocol 多數）造成 abstain | 1 | dsc-006（未評，鑰匙 PASS） | 見第 4 節 |
| S1 無群組 abstain | 1 | g5d-021（pre1 兩位判 clarify_bad，run2 為 abstain，未評） | 同上 |
| retrieval_miss（gold 頁不在候選且沒答） | **0** | — | — |
| product_id（點名產品卻沒辨識，且沒答） | **0** | — | — |

註：未評的題（ds3-020、dsc-001、dsc-003、dsc-006、g5d-021）只依鑰匙與機械分層，不是評審判定。

## 3. retrieval_miss：dev 上沒有，G4 有的原因查不到

【實測】729 題中 gold 頁不在最後候選的有 5 題（bucket retrieval_miss）：do-006、dp-019、ds3-018、ls-023、mvp3-013。**這 5 題全部有回答**（不是未答）：mvp3-013、dp-019 兩位評審判 correct（gold 清單缺同內容頁，不算真未命中）；do-006、ds3-018 兩位判 wrong（答錯，不是沒答）；ls-023 判 partial。

所以 G4 的 retrieval_miss（002、122，沒答）在開發題沒有對應實例。最接近的實例：

- **ds3-018**（EV，答錯）：gold ev-um p18。【實測】只用 BM25、限定 route=ev 的文件，gold 頁最佳名次是 **1**（chunk `ev-um:…:s057:c000`），但最終 10 個候選裡沒有它。BM25 那路不是問題，**是後段（dense 融合、colbert、mxbai rerank、`series_over_general`、`own_manual_first`、取前 10）把它擠掉**（**推論**，因為沒有各路 trace）。
- **do-006**（BVP，答錯）：gold bvp-com-en p28（09-32 預設 RS485）。【實測】BM25（限 route=bvp）最佳名次 **45**（全庫 150）。題目寫「RS485 or CAN on its communication port」，沒有 09-32 或參數編號，詞面對不上；dense 排名未知。

BM25 名次（只算 BM25 一路，不含 dense、colbert、rerank，不等於最終排名）：

| 題 | 範圍 | gold 頁 BM25 名次（限 route） |
|---|---|---|
| ds3-018 | ev | 1（但未入最終 10） |
| do-006 | bvp | 45 |
| dp-019 | bvp＋canopen | 26（最終未入候選，但回答正確） |
| mvp3-013 | canopen | 77 |
| ls-023 | dev | 該頁未被任何查詢詞命中（可能 gold 清單缺同內容頁，**推論**） |

**dense／rerank 名次需要什麼才能量**：現有 trace 只存最終 chunk_ids。要量，需要在 GPU 主機載入 `DemoEngine`，對指定題目依序呼叫 `engine.bm`、`engine.dense`、`engine.colb`、`engine.fused`（`retrieve.Fused`）、`engine.ix`（`retrieve.Reranked`，N=50，mxbai）的 `search(question, 大 k)`，記錄 gold chunk 在各路的名次。程式約 30 行，只讀，需要 GPU 的 bge-m3、m3-colbert、mxbai-rr-large（`mvp3_gpu.py:32`）。CPU 上我沒有做：本機沒有 GPU，沒有現成的 dense／rerank 向量給 run2 的題目。更好的長期做法是讓 `_ask_fact` 的 trace 直接寫每路前 50 名的 chunk id（目前只寫最終 passages，`demo/server.py` trace 段）。

## 4. product_id 與 unnecessary_clarify：哪條規則觸發

### 4.1 unnecessary_clarify（6 題，全在 S1 決策表）

路徑：題目沒點名產品 → `server._ask_fact` 的 route 空 → `infer_scope.infer()` 得 gate `product_off`／`multi_product`／`weak_evidence` → 走 S1（`s1_passages`，每個產品家族各搜一次）→ 模型每群組寫 claim → `infer_scope.decide()`（【讀碼】`infer_scope.py` 約 160–180 行）依群組的「引文列印出的 token 集合」決定。【實測】trace 的 `s1.groups` 顯示每題觸發的是哪一格：

| 觸發的規則（decide 結果） | 題 | 證據（trace `s1.groups`） | 為什麼是錯的反問 |
|---|---|---|---|
| `s1_uncomparable`：有群組集合為空 | g3d-011、g5d-020（另 g5d-018 pre1 判 ok，不計） | g3d-011：DEV、M1 為 `[]`，EV `[3,5,X3]`，LC1 `[4]`；g5d-020：AFS `[]`，其他有值 | 空集合的群組代表「這個家族的段落有印出相關鍵，但沒有通過檢查的 claim」（`s1_values`），不是「這個家族的答案不同」。把「模型沒寫 claim」當成「不可比」 |
| `s1_one`：只剩 1 個群組有 claim | dsc-001、g3d-020 | dsc-001：只有 OMJ1E 有 claim（題目鑰匙：OMS1、OMS2、OMJ1E、RMS1 的規格書都印）；g3d-020：AFS 的 claim 被 `quote not in passage` 刪、LC1 的 claim 被 `numbers not in quote ['14']` 刪，只剩 BVP | 「剩 1 組」可能是檢查剔除或模型少寫，不是只有 1 個家族印這個值。g3d-020 是 **check_dropped 傳到反問**，兩類相連 |
| `s1_differ`：集合不全等 | dp-050、dsc-003 | dp-050：BVP、DEV 的集合多了 `72h`，通用章多了 `30`、`30rpm`、`1`、`2`，EV 沒有；三組都有 `14`、`114`、`0Eh`（CS 指令碼）。dsc-003：AFS、EV `{0,40}`，BVP、DEV、LC1、M1 `{20,70}`，OMJ1E、OMS1、OMS2、RMS1 `{25,70}` | dp-050 的答案三組相同（14／114），集合不等只因引文列的多餘 token（【實測】判斷）。dsc-003 的集合真的不同，鑰匙說只有 OMS1／OMS2／OMJ1E／RMS1 印儲存溫度（`-25~70`），其餘家族的 `0~40`、`20~70` 可能是工作溫度或別的列（**推論**，我沒核對手冊 PDF）；若如此是「選錯列」而非「值不同」 |

其他：g5d-021（`s1_none`：全部群組沒有 claim，status insufficient 且沒有 drop → abstain），dsc-006（見 4.2）。

另一組先前就存在的規則（不是這 6 題的原因，列出供參考）：`infer_scope.infer()` 的 `product_off`（前 5 名只有 1 個產品家族，`DEXRAG_INFER_PRODUCT` 未開）、`multi_product`、`weak_evidence` 三個 gate 本身只決定要不要進 S1，pre1 診斷 `docs/briefs/2026-11-25/pre1_nonanswer_diag.md` §1 已量過，不重複。

### 4.2 product_id（G4 有 2 題，開發題 0 題未答）

開發題沒有實例，因此只能說明「哪些規則可能造成型號辨識失敗」。【實測】用 cand3 的 `retrieve.Analyzer(retrieve.DEFAULT).route()` 試了幾種寫法：

- 能辨識：`OMS1`、`OMS-1`、`OMS 1C`、`oms2e`、`EVDR-N045CQ`、`DEV-K`、`OMJ1E-N`、`RMS1`、`AFS`、`BVP`、`LC1`、`OMX`。
- 辨識不到（回傳 `[]`）：`OMSX`、`M0X`、`PJI-78`、`PJI106`、`關節模組 PJI`。【實測】`corpus_v3/product_registry.json` 的 aliases 沒有 PJI 系列號，也沒有 OMSX／M0X 這類系列名。
- 而反問文字寫「例如 BVP、DEV、EV、M1、OMS、PJI」（`mvp4.CLARIFY`），客戶若照著回答「PJI78」，下一輪 route 還是空的（**推論**：這會讓追問流程繞圈；我沒有跑多輪實測）。

開發題裡 M0X 題（do-026、dp-015、dp-016、dp-048）因為句子有 CANopen 字樣，route 走 `canopen` 協定手冊，答得對；沒有 CANopen 字樣就沒有範圍。

第二類實例（範圍，不是辨識）：
- **dsc-006**：「CAN bus 鮑率可以設哪些？最高多少？」沒寫產品。top-5 都是 CANopen 手冊 → `infer_scope._protocol_majority`（S1 F3）→ gate `protocol` → 模型在 canopen 範圍內 abstain → `server.py` 的 S1 F1 規則（`mvp4.s1_on() and gate == "protocol" and abstain` 保持 abstain）。但答案在 `bvp-com` 09-22、`dev-com` 09-20（鑰匙 gold），不在 CANopen 手冊。規則「protocol 範圍不會有產品資料」在這題不成立。
- **ds2-012**（run2 是作答，run3 才 abstain；列在此當範圍實例）：「CiA 402 drive on EtherCAT」，route 只有 `cia402`；`server.question_search_route` 只在題目有 `CAN`／`CANopen` 字樣（`CAN_RX`）時才補 canopen 手冊，題目寫 EtherCAT，所以 gold（canopen-en p98、canopen-zh p100，16.2 節 PDO mapping）不在搜尋範圍。這是 `route_miss`，不是 BM25 或 dense 的問題。

G4 的 106、188 的實際原因查不到（見第 6 節）。

### 4.3 check_dropped_right（12 題）：是哪個核對刪的

【實測】trace 的 `dropped[].reason` 與 `quote`；【讀碼】`mvp4.check`（cand3 `mvp4.py:727–818`）。

| 核對（位置） | 題數 | 題 | 實例（引文 → 被刪原因） |
|---|---|---|---|
| 數字不在引文：`numbers not in quote`（`mvp4.py:781–817`，`missing_of`） | 8 | dd-005、dl-003、dp-026、g3d-022、ls-025、ls-027、ls-029、ls-030 | **dl-003**：引文列 `… 02h …`，claim 寫「map 2 個物件」→ 十進位 `2` 不在引文（只有 hex `02h`）。**dp-026**：引文 `01h … 60410010h`，claim 寫「Subindex 1」→ `1` 被擋，3 句全被刪。**ls-029**：引文 `20h`，claim 寫「0x20 (32)」→ `32` 被擋。**ls-025／030**：claim 補上題目沒寫的條件「09-26 設 0」→ `09` 不在引文。**dd-005**：引文 `10` 與 `1=0.1 s`，claim 寫「1.0 秒」。**g3d-022**：`0x205` 是 `200h+Node ID` 的算式結果，`11 位元` 手冊外數字 |
| 標題規則：`quote is a heading`（`mvp4.py:757–762`） | 2 | dl-007、dp-062 | **dp-062**：答案只印在標題「6.5.6 Method 11-14: Home Switch + Negative limit switch + Z Pulse」，引文就是整個標題。`FACT4_HEADING` 的豁免要求 claim 的數字都在標題內，claim 帶了題目寫的「402」「11 到 14」而被否決 |
| 引文逐字核對：`quote not in passage`（`mvp4.py:756`） | 2 | mvp3-098、rq-027 | **rq-027**：引文是多列 `|10|YH0|…|保留|⏎|14|…`，模型把多列連成一個引文，與原文空白或列分隔不逐字。**mvp3-098**：引文是 `ID=02-25；欄位名稱=…；描述=0: Single-ended<br>1: …` 的「欄位=值」重建格式，與 passage 原文不逐字 |

這三條規則與 pre1 診斷（`pre1_nonanswer_diag.md` §2 B1–B3）同類。重要：hex→十進位的放行在 pre1 `final1_drop_diag.md` 量過，最窄版本也多放進 48 個錯誤 claim（5→53），已被否決；標題規則的修法（F4）才是已量過、風險低的一條。

## 5. 若修好可救回幾題（開發題比例推到 200 題）

方法：開發題 729 題。每 200 題 ＝ 開發題數 × 200／729（係數 0.274）。每類的「上限」是該類全救回；「較安全的修法」是我能指出前人已量過風險的那部分。這兩個數都是**推論**：開發題集偏重弱點，G4 與 G3 實測各類都只有 2 題上下，所以我同時列 G4／G3 實測當對照。

| 類 | 開發題數 | 推到 200 題（上限） | G4 實測 | 較安全的修法與可救數（開發題） |
|---|---|---|---|---|
| check_dropped_right | 12 | 3.3 | 2（G3：4） | 標題規則先扣掉題目寫的數字：救 2（dl-007、dp-062；pre1 已量只影響 2 句）。引文逐字（rq-027、mvp3-098）需要別的修法，沒量風險。數字類 8 題（hex→十進位等）已被否決，不計 → **約 0.5 題／200，最多 2.2** |
| unnecessary_clarify | 6 | 1.6 | 2（G3：2） | S1 決策表：空集合群組不當「不可比」、check 剔除後只剩 1 組不當 s1_one、集合比對改成只比題目鑰匙的值。我沒有量任何一種的精確度（會不會把真正不同的值放過去）。**不能給安全數字**；上限 1.6 |
| 範圍與路由（dsc-006、ds2-012 型） | 1–2 | 0.3–0.5 | product_id 2 | 補 CiA 402 EtherCAT 的 canopen 搜尋、protocol gate 不吞掉產品手冊；各約 1 題 |
| 模型自己 insufficient（mvp3-031、ds3-020） | 2 | 0.5 | 無此類 | 生成層，沒有規則可改 |
| retrieval_miss | 0 | 無法推算 | 2（G3：2） | 開發題量不到；G4 這 2 題的上限是 1 % |
| **合計** | 22 | **約 5.8** | 8 | 較安全修法約 **0.5–1.5 題／200**（**推論**）；全部救回的上限是 G4 的 191／200 → 約 197 |

G4 的通過數是兩位評審的 191／200；8 題「該答沒答」若全救回就是 199。若只做有量過的低風險修法（標題規則、補路由），預期只多 1 題左右，不足以改變判定（Go 的主要門檻是事實錯誤，不是未答）。

## 6. 需要什麼才能診斷 G4 的 retrieval_miss 與 product_id（我不能讀）

G4 的 002、122、106、188 在封存題上，我不能讀題目或 trace。可以做的是請有權限的 `sealed-judge`（只輸出題號與計數）或操作員，對這 4 題加上 008、141、024、030 逐題輸出下列欄位，不含題目文字、不含回覆文字：

- `trace.route`、`trace.gate`、`trace.status`、`trace.dropped[].reason`（只要原因的種類，不要句子）；
- gold 頁在 `chunk_ids` 裡的位置（有或無）；
- 題目有沒有寫型號字串（是或否）、`retrieve.Analyzer.route` 的輸出。

這 8 列就能把 G4 的四個分層對回第 4 節的規則，確認是「別名沒登錄」「S1 決策表」「範圍」還是「真的檢索排名」。另外 retrieval_miss 要看各路名次，需要第 3 節的 GPU 腳本；這需要 GPU 開機，由操作員決定。

## 7. run3（ROWNUM 開）交叉對照

【實測】run2 → run3 作答變成不作答的 9 題：dc-024、ds2-012、ls-006、dn-023、dt-008、mvp3-149、mvp3-227、dp-039、dp-040。其中 dc-024、ls-006、mvp3-227、ds2-012、dp-026 的 drop 原因是 `key is not the row's first cell`／`row tag not in passage`，只存在列號設計裡（C 規格），不在 G4 出貨設定。run3 的 verdict 已判 C 不過；所以這些題不計入第 2 節。dp-039、dp-040（`quote not in passage`，引文含 `[圖]` 與多行）在 run3 變成不作答，run2 是作答，是 C 的提示詞改動造成的，不是新規則。

## 8. 沒做的事與不確定

- 沒有 dense／rerank 各路名次（第 3 節，需 GPU 腳本）。
- unnecessary_clarify 的 dsc-001、dsc-003、g5d-021、ds3-020、dsc-006 沒有評審；dsc-003 的 S1 集合差異是否是選錯列，我沒查手冊 PDF。
- 評審 X／Y 還原靠回覆文字比對；on／off 回覆相同的題（6 題）無法還原，已略過；run2 沒變的題沒有 run3 評審，改用 pre1 評審（舊 commit，標明）。
- 分層與 G4 評審的「該答沒答」分層名稱（retrieval_miss、unnecessary_clarify、check_dropped_right、product_id）的定義來自評審提示詞，我沒看到；我用的是 gold 頁是否在候選、`dropped` 原因與 gate 這些機械條件對應，可能與評審的分法有差。
- 開發題集不代表客戶題分布，第 5 節是推論。
