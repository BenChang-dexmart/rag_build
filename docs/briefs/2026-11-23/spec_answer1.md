# Answer-1 規格草稿（2026-11-23，起草：Opus；待 fable-planner 挑戰）

## 1. 目的與依據

目的：手冊有答案時系統要回答。11-11 封存盲測中，該答沒答的 13 題有 8 題**還沒檢索就反問**，問題出在產品辨識與反問條件，不在檢索。這一階段只修這兩處，並讓量測輸出記下檢索到哪些頁，下次才分得出「沒搜到」還是「搜到不答」。

依據：
- 操作員 2026-11-23：目標是「功能足以上線的客服系統」，11/27 前完成；門檻是事實題回答率 ≥ 95 %（`docs/PLAN-golive-2026-11-23.md`）。操作員也說：「能 20 分鐘做完就不要花 4 小時」（PM 轉述）。
- 操作員授權 claude_2 定案的規則（TASKS「等你決定」2026-11-23）：「題目沒寫型號時推論型號並答對＝有回答，但回答必須寫明是推論；沒寫明算事實錯誤。」
- 量測：Flow-1 封存盲測（flow1 2527c31，舊語料）事實題 250 題，回答 235（94.0 %）。門檻要 ⌈0.95 × 250⌉ = 238 題，差 3 題。PASS 題的結果是回答 188、反問 9、拒答 4（`gpu_job/flow1s3/report/report.md`，master）。
- 13 題的分類見 `docs/sealed-miss-classes-2026-11-23.md`（sealed-judge，只有題號與類別）：

| 類別 | 題數 | 意思 |
|---|---|---|
| e1 | 5 | 題目寫了型號或系列，系統沒認出來，沒檢索就反問 |
| e2 | 3 | 題目沒寫產品，但所問協定只對應一份手冊或通用標準，系統沒檢索就反問 |
| e3 | 4 | 有檢索，但輸出沒記錄檢索頁，分不出是沒搜到還是搜到不答（其中 1 題是控制器反問產品） |
| d | 1 | 答案在圖裡，當時文字缺標籤 |

  e1 加 e2 共 8 題，只要修好 3 題就跨過門檻。

## 2. 現況（程式看 `/data/Dexmart/rag-flow1`，語料看 `/data/Dexmart/rag`）

回答路線：
1. `flow.ask` 先呼叫 `DemoEngine._ask_fact`（`demo/server.py`）。
2. `_ask_fact` 呼叫 `retrieve_chunks`。第一步是 `self.rule.route(question)`，也就是 `retrieve.Analyzer(retrieve.DEFAULT).route`，只比對 `corpus_v3/product_registry.json` 的別名（加上 `model_variants` 的連字號與空格寫法）。
3. **route 是空的就不檢索、不呼叫模型**，直接進 `mvp4.answer(q, None, None)`，回 `mvp4.CLARIFY`（`llm_s` = 0）。e1 和 e2 就是在這一步被放掉的。
4. 控制器（`flow.choose`，`llm1_prompts/flow/controller_v2.txt`）看到 clarify 時，大多選 `ask_product`。v2 遇到規格欄位的問題會選 selection，但 selection 沒答出來時，item 13 規則會把結果還原成反問。

已經寫好、但事實路線沒用到的程式：`reason.ask_live(..., forced=("fact", False))` 在 route 空的時候會推論產品。流程是 `_can_infer` → `_retrieve_all_products` → `_products_from_passages`，前 5 段裡同一產品出現 ≥ 2 段才算；`_inference_evidence_ok` 判斷證據夠不夠；超過 3 個產品就反問。推論出產品後，回覆開頭由 `_scope_reply` 加一行「以下依 X 系列手冊；若您使用其他型號請告知。」。不過 `_NON_PRODUCT_FAMILIES = {canopen, cia402, omx}` 把協定手冊排除在推論之外，所以這段程式就算接上也救不了 e2。Flow-1 step 1 的 matrix 存了這條路線 28 題的輸出（`gpu_job/flow1/out/matrix.jsonl`，step `think:fact`）。

離線觀察（CPU、只跑規則路由、`DEXRAG_MVP=3`，2026-11-23 起草時跑的，**都是我自己寫的探測字串，不是封存題**）：
- master 的路由對下列寫法回空：`OMS2C`、`OMS1C`、`OMS2E`、`RMS1E`、`M1E`、`OMJ1E`、`EVER-N045CQE`、`MIT模式`（沒有空格；別名是 `MIT 模式`）、`PJI57`。
- 下列寫法認得出來：`oms2c-n030re`、`omj1e-n006re`、`M1C-N016RE`、`EVDR N045`、`bvpc f190`、`MIT mode`、`CiA-402`。
- 規則看起來是：完整型號認得；只寫「系列前綴」（型號連字號前那一段）就認不得。規格表的型號清單在 `spec_v3.load()` 的 `model` 欄（252 筆）。
- 注意：沒設 `DEXRAG_MVP=3` 時路由讀到的是舊 PJI registry，所有題目都回空。下面每個指令都要設這個環境變數。

開發題（readable）路由現況，flow1 checkout，CPU 實測：dev150 的 PASS 120/120 路由到正確產品，CLARIFY 14/14 回空，ABSTAIN 16/16 路由到產品。dev150 沒有 e1／e2 這類題，**所以不能拿它證明修好了，只能證明沒退步**。dev150 唯一沒答的 mvp3-031 是 PH-11 標題引文規則擋掉一句錯值造成的，屬於刻意的取捨，與本階段無關。

e3 的證據缺口：`_ask_fact` 回傳時丟掉了 `mvp4.answer` 的 `dropped`（被擋下的 claim 與原因）和檢索到的 ids。`eval/flow1/matrix.py` 的列只存 `reply` 和 `fact` 兩個 dict（第 498 行附近），所以事後無法分層。

## 3. 需求條文

**A1（e1，型號或系列沒認出來）**
`corpus_v3/product_registry.json` 的別名補上規格表上每個型號的系列前綴：取 `spec_v3.load()` 每個 `model` 的第一個連字號前那段，例如 `OMS2C`、`OMS2E`、`RMS1E`、`M1E`、`EVER`、`OMJ1E`。原則：
- 用一支產生腳本一次產生，不逐題手加。
- 前綴同時屬於兩個產品時，不加。
- `load_concepts` 遇到重複會報錯，這是既有的防撞機制，保留。

驗收（新檔 `eval/answer1/router_check.py`，CPU，`DEXRAG_MVP=3`）：
- (i) `spec_v3` 每個型號的完整寫法與前綴寫法，都路由到自己的產品，0 例外。
- (ii) dev150：PASS 120/120 命中、CLARIFY 14/14 仍回空、ABSTAIN 16/16 命中，與現況逐題相同。
- (iii) dev_g3、dev_g4、dev_g5、ai_dev 逐題列出路由有變的題目，每一題都要說明為什麼變。
- (iv) `pytest test_mvp_index.py test_mvp4.py` 通過。這兩個測試會讀 registry；若有 registry hash 凍結斷言而失敗，要列出來，不能直接改斷言。

**A2（e1／e2，別名比對不分 CJK 與拉丁字之間的空格）**
`MIT模式` 要等同 `MIT 模式`。只有 A1 的資料修改做不到時才改程式，位置在 `retrieve.py` 的 normalize 或 `_phrase`。

驗收：
- `router_check.py` 加一組正向案例：`MIT模式`、`CiA402模式`。
- 加一組反向案例：dev150 的 CLARIFY 14 題仍回空。
- 改程式的話，要另外確認 `retrieve.py` 不會和 master 上 D 工作未 commit 的修改撞檔（見第 6 節）。

**A3（e2，沒寫產品、但證據只指向一份手冊）**
route 空時，`flow.ask` 不直接反問，先跑既有的推論檢索 `reason.ask_live(engine, q, graph2_enabled=True, forced=("fact", False))`：
- 證據指向單一產品：照推論回答，回覆開頭必須有一行說明「這是推論」（下面第 4 點）。
- 前 5 段裡至少 2 段來自同一份協定手冊（`canopen`、`cia402`、`omx`），而且沒有任何產品家族有 ≥ 2 段：用那份協定手冊的段落回答，標明「依 CANopen／CiA 402／MIT 模式手冊」。這是把 `_NON_PRODUCT_FAMILIES` 從「不准推論」改成「當協定範圍」。
- 其他情況：照舊反問。

另外三條限制：
- 新程式放在 `flow.py`。`reason.py` 不改，只呼叫它的既有函式；推論說明那行如果非改 `_scope_reply` 不可，要和 Select-1 排定先後。
- 推論路線本身沒答出來時，回到原本的 `mvp4.CLARIFY`。
- 依 11-23 規則，推論說明那行必須寫出「推論」或「推定」字樣（英文 "inferred"）。現有 `_scope_reply` 的文字沒有這兩個字，要改。

驗收：
- 單元測試（`test_flow.py`）三種情況：單一產品、單一協定、多產品反問。
- 每一則推論回覆都以推論說明那行開頭，用斷言檢查。
- dev150 的 CLARIFY 14 題逐題列出結果。答出來的題目由評審用 `clarify_answered` 標記，嚴格與 11-23 兩種計分都報告；11-23 計分下有寫明推論、而且對所稱產品正確的，才算通過。

**A4（e3，量測輸出要記錄檢索頁與擋下原因）**
`_ask_fact` 的回覆加一個內部欄位 `trace`，內容是：`route`、送進 LLM 的 passage `chunk_id` 依序列表、LLM 的 `status`、`dropped`（每筆含 `reason` 與 `passage`）。回覆文字不變。`eval/flow1/matrix.py` 的列照存這個欄位。

驗收：
- 單元測試：`trace` 存在；同一題有沒有 `trace`，回覆文字都相同。
- dry run 寫出的列帶有 `trace`。
- 服務端：Cloud-Trial-1 的回傳與紀錄會不會把 `trace` 帶給使用者是 **UNKNOWN**，要查 `deploy/app.py` 怎麼回傳 engine 的回覆。若會帶出，由 Cloud-Trial-1 負責剝除。

**A5（拒答題不能亂答，與 Truth-1 的交界）**
- A1–A3 只改「要不要檢索、在哪個範圍檢索」。不改 `mvp4.check`、`mvp4_prompts/` 或 claim 核對規則，那些是 Truth-1 的範圍。所有新的回答都要通過同一個 `mvp4.answer` 核對。
- 驗收用 `eval/flow1/step2_report.py` 的 hazard 欄（ABSTAIN／CLARIFY／no_data 被答出來的題數）。開發題 hazard 要 0 / 0 / 0。CLARIFY 的「推論且正確」不算 hazard，但兩種計分都要報。封存回歸組不得新增 hazard 題號。
- 推論回覆少了推論說明那行，一律算 A3 的缺陷，不能算到 Truth-1 頭上。
- 交界的分法：「答得出來的題沒答」歸 Answer-1；「答了但內容超出證據」歸 Truth-1。

**A6（開發題回答數不低於現況）**
基準用 Update-1 在新語料上的 GPU 開發回歸結果（數字 **UNKNOWN**，等 Update-1 E 跑完）。若當天還沒有，就用 flow1s2 v2＋item 13：dev150 嚴格 149 / 11-05 計分 149；情境 ok 124/129。

驗收：
- dev150 與四組情境開發題，逐題沒有「已回答 → 沒回答」。
- 沒有新的確認事實錯誤。

## 4. 這次不做

- 檢索、重排、取前幾段、LLM 拒答門檻都不改：13 題中 a、b、c 類都是 0，沒有證據要改。e3 的 4 題等 A4 的 `trace` 在下一次封存量測（Update-1 或 Gate-2）出來後再分層。
  - 風險：e3 裡有可能藏著真正的檢索問題。
- d 類 1 題（圖中數值缺標籤）：只有 1 題，依決定 23.6 只記錄。新語料由 Update-1 處理；可以用 `eval/fact4/dim_rows.py` 數一下新語料還有多少列沒標籤，只報告數字。
- 控制器在 fact 拒答後選 `ask_product` 的 1 題（e3 內）：改了也只是把拒答換成另一種不答，回答數不會增加。
- 新增可讀的開發題組（用寫法鬆散的型號出題）：放不進時程，改用 A1 由規格表產生的型號清單當驗收。
  - 風險：客戶的實際寫法可能比「系列前綴」更鬆，例如錯字或只寫數字（`PJI57`、`78 那顆`）。Filter-2 量過 `short_ref`，這次不開。
- 情境題「沒答／反問過多」8 題：選型 4 題屬於 Select-1；計算 2 題、推論 1 題、手冊沒寫 1 題這次不修，只在回歸裡看 A1–A3 有沒有順帶改善。
  - 風險：情境題通過率現在 84.3–85.2 %，正好在 85 % 門檻邊上。

## 5. 量測計畫

1. CPU（11/24 當天就能跑完）：`DEXRAG_MVP=3 python3 eval/answer1/router_check.py`（A1／A2 驗收），再加 `pytest test_flow.py test_mvp4.py test_mvp_index.py`。
2. 離線組合（CPU）：A3 對 dev 的影響，用 step 1 matrix 的 `think:fact` 28 列先估計。這只能估單一產品推論那部分；協定範圍是新規則，必須上 GPU 量。
3. GPU，併入 11/26 與 Truth-1、Select-1 共用的那一場：
   - `python3 eval/flow1/matrix.py run --flow` 跑開發題 dev150＋ai_dev＋dev_g3／g4／g5（279 題）。
   - 封存回歸組（mvp10 250＋情境 115）用 `--sets` 只跑採用版一次。
   - 報告用 `eval/flow1/step2_report.py`（`--sealed`／`--verdicts`）。
   - 估計時間：flow1s2 跑 558 列花約 51 分；封存 730 列花約 53 分。所以 Answer-1 的部分約 279 列 30 分＋封存 365 列 30 分，再加上開機與打包 30 分、回收 10 分，**約 1.7 小時**。這是依既有紀錄推估，沒有實測。推論路線每題多一次全產品檢索和 1–3 次 LLM 呼叫，只有 route 空的題目會走，dev 約 14＋數題。
4. 報告要列的數字：
   - 封存事實題的回答數（標「修正後、分類已知」，不算盲測證據）。
   - 13 題逐題結果（由 sealed-judge 回報，只給題號）。
   - hazard 三欄；dev150 嚴格與 11-05 兩種計分。
   - 推論回覆數，以及其中帶推論說明那行的數量。
   - 延遲中位數與 p95，含「推論」這條路徑。

## 6. 工作拆分

- **1 個開發 agent（Opus）**。A1＋A2 約 1–2 小時，A3 約半天，A4 約 1 小時。
- 會改的檔：`corpus_v3/product_registry.json`、新檔 `eval/answer1/router_check.py`（含產生別名的腳本）、`flow.py`、`test_flow.py`、`demo/server.py`（只改 `_ask_fact` 的回傳）、`eval/flow1/matrix.py`（只在需要時改，讓列存下 `trace`）。只有 A2 非改不可時才動 `retrieve.py`。
- 可能撞檔的地方：
  - `product_registry.json`：master 已有 omj1e，flow1 沒有。**要在合併到 master 之後才改**。
  - `retrieve.py`：master 上 D（衍生資料）有未 commit 的修改。A2 要等 D commit 之後才能動。
  - `demo/server.py`：Truth-1 若也要改 `_ask_fact`，要排先後。
  - `reason.py`：歸 Select-1，Answer-1 不改。
  - `mvp4.py`、`mvp4_prompts/`：歸 Truth-1，Answer-1 不改。
  - `deploy/`：歸 Cloud-Trial-1。

## 7. 風險與最不確定的三件事

1. **A1 的系列前綴能不能涵蓋 e1 那 5 題的寫法**：封存題內容我沒讀。如果客戶寫的是錯字、只寫數字或中文俗稱，前綴補不到。這要由 sealed-judge 在 A1 完成後，對那 5 題跑一次 `router_check` 的路由，只回報「現在認得幾題」。
2. **A3 的協定範圍規則會不會把 dev150 的 CLARIFY 題，或封存的 ABSTAIN／no_data 題變成回答**：現在 dev 沒有 route 空的 ABSTAIN 題，所以 hazard 只能在封存回歸裡看到。Gate-2 評審說明也必須寫進 11-23 的推論計分規則，否則推論出來的回答會被判成不通過。
3. **新語料的基準還不存在**：Update-1 的 GPU 回歸還沒跑。產品辨識的別名，以及哪些題目 route 是空的，都可能因為新語料而改變。e3 也要等 A4 上線後才分得出層，所以 11/26 量到的數字裡，有一部分可能是語料變動造成的，不是這一階段的修改。
