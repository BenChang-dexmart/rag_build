# Flow-1 步驟 2 程式審查（reviewer，Opus，2026-11-11）

範圍：`git diff master..flow1`（不含 docs、reviews），到 commit f746df3 為止。審查者唯讀，本檔由 claude_2 依審查回報存檔。

結論：有阻擋問題（3 項必修），其餘檢查項目未發現問題。

## 必修

| # | 位置 | 問題 | 處理 |
|---|---|---|---|
| 1 | `demo/server.py` `ask`；`demo/test_demo.py` 三個測試 | 新的分派順序讓 `mode="general"` 蓋過 `DEXRAG_REASON=1`，既有測試 1 FAIL、1 ERROR（master 7/7 過）；不帶 mode 的測試用的替身引擎沒有 `model_name`。 | 已修：`DEXRAG_REASON=1` 照舊優先於 `general`（Reason-1 的評估環境不變）；不帶 mode 的測試改成驗證走 `flow.ask`，並加上未知 mode 被拒。`demo.test_demo` 22 跑／21 過／1 略過。 |
| 2 | `flow.py` `control` | 只接 `OSError / ValueError / KeyError / IndexError`；`http.client.IncompleteRead`、`TypeError`（`choices` 為 null）會跑出去，已答好的事實回覆變成 503。 | 已修：`except Exception`，一律 `controller_failed`、回事實回覆。測試加 `TypeError`、`IncompleteRead` 兩種。 |
| 3 | `flow.py` `ask` | 進一步步驟 `reason.ask_live` 沒有包住；它內部的 LLM 呼叫逾時會讓整個請求變 504，使用者拿不到已核對的事實。 | 已修：任何例外都回事實回覆，`flow.reason` 註明 `further step failed (<類別>)`。新測試 `test_a_further_step_that_raises_keeps_the_fact_reply_whatever_it_was`。另把 `alarm_lookup` 的例外視為規則不成立。 |

## 需上機確認
- `auto` 的時間上限 240 秒：進一步步驟若超過，網頁端仍回 504，事實回覆也一起丟。這是 item 14 接受的同步設計；實際延遲在 GPU 場次量。

## 檢查過、沒有發現問題
- `reason.ask_live(forced=…)`：非空 tuple 必為真，之後各分支與分類器回同一對值時相同。
- 鎖：`_ask_fact` 自取自放；控制器呼叫在鎖外；`ask_live` 與思考模式相同，無重入。
- 回覆欄位：finish／固定用語／進一步三條路都有 `timings`、`model`、`flow`；`dropped` 只有進一步步驟帶。
- 重播引擎直接回事實回覆，等價測試不受影響。
- 服務端：`T48_MODES`、`auto` 上限、缺上限的 release 被拒、`mode_log` 白名單、worker 的 `auto → None`、紀錄的 `flow` 欄與遮蔽清單、schema 3；找不到其他依賴 schema 2 的使用端。
- 其他不帶 mode 的呼叫端都已改成 `mode="general"`；`mvp3_gpu.py`、`gpu_prod1.py` 不呼叫 `engine.ask`；DEMO 的 HTTP 處理收到未知 mode 回 500。
- 主機工作：`${FLOW1_FLOW:+--flow}` 在 `set -u` 下安全；看守程式遠端路徑預設不變；`summary --flow` 不讀 `b_capped`；`flow`／`flow2` 列以 `(id, step)` 續跑；`controller_v2.txt` 在引擎檔案清單內。

## 審查者未檢查
真引擎與 GPU 行為、docs 與 reviews、`controller_v2.txt` 的內容品質、`reason.py` 中 `forced` 以外的推論內部、頁面除了標籤與送出內容以外的細節。

## 修正後測試（claude_2）
`test_flow` 15 過；`eval/flow1` 50 過；`demo.test_demo` 21 過 1 略過；`deploy.tests.test_t48 -k test_11_engine_part`（載入真引擎，8 個子測試）過。

## 第二輪（reviewer，Opus，commits 34aad89、fae4859、652a86e）

結論：可以合併。兩項可選：
1. `flow.ask(ctl=…)` 與 `flow2` 列的 `timings`：傳入選擇時 `controller_s≈0`、`total_s` 不含查資料步驟；`same_as_flow` 列沿用 v1 的 `timings`。量測報告不可用 `reply["timings"]` 算 v2 的延遲。處理：報告規則定為「v2 端到端時間＝v1 的查資料時間＋`flow2` 列的 `wall_s`」（`eval/flow1/` 目前只讀 `wall_s`）。
2. 線上查資料回覆的條文不帶 `revision_notices`，進一步分析重印該條文時，「舊版已被取代」的提示會消失。處理：已修（8781ac4，`_ask_fact` 的條文帶上該欄位，有測試；之後重跑載入真引擎的等價測試通過）。

文件與程式不一致（審核者不選邊）：條文 17 寫過濾器跑過進一步步驟的每一條條文，但 `selection()` 只印提示、不跑過濾（652a86e 的理由：每個型號一條，過濾器的勝出判定不看型號，會把別的型號那一列當成勝出）。交 `fable-planner` 裁定條文。

檢查過、沒有發現問題：`reasoning()` 的編號與建議的前提在過濾後仍指向印出的條文；共用物件沒有被改到；工程案例條文不過濾也不印提示；`claim_notices` 與原 `render()` 區塊逐行相同；`selection()` 的提示印在對應型號下；全 repo 沒有其他地方用舊的轉介句；`matrix.py` 的 `flow`／`flow2` 步驟（還原、執行緒、存下的是控制器看到的那份查資料回覆、續跑）；`flow.ask(fact=, ctl=)`。測試：`test_flow` 17、`eval/flow1` 52、`test_reason1`＋`test_mvp4` 120 通過。

審核者提醒需上機確認：220 列重播數字與 3,112 組 `render` 逐字相同是開發者自報，審核者未重跑；圖譜鏈條條文的 `quote` 可能為空字串，此時 `notes()` 會掃整頁，是否印出多餘提示要用實際資料確認。

## 第三輪（reviewer，Opus，commit 032ad72：採用版＝第二版＋「再走一步沒答就不變」規則、v1 留作參考、重播）

結論：可以合併；無阻擋、無應修。一項可選：重播只比對狀態與文字，「查資料拒答、再走一步也拒答」在開發題只有 g4d-023 一則且兩邊文字相同，若有人把規則改回連拒答也保留查資料回覆，重播仍會全過（該分支另有單元測試保護）。處理：已加比對「回覆是否帶 `fact` 欄」，重跑重播 279／279 相同。

檢查過、沒有發現問題：`flow.ask` 在查資料三種狀態 × 再走一步四種結果下的回覆與欄位；全 repo 已無呼叫端傳舊的 `v2=`，預設即採用版，只有量測程式傳 `reference=True`；`matrix.py` 換義後的沿用邏輯；舊含義的資料夾會因引擎雜湊不符被拒，不會混入；重播確實呼叫真的 `flow.ask`、只換掉 `reason.ask_live`，規則列由輸入判定；審查者自己重跑重播與三版報告，數字與開發者回報一致（150 題嚴格 149／145／149；選型回覆引用舊版配對規格表 1 則，rd-029）。測試：`test_flow` 18、`eval/flow1` 57 通過。

claude_2 補跑：`deploy.tests.test_t48` 全組 42 個（含載入真引擎）在 032ad72 上通過。

## 第四輪（reviewer，Opus，commits 82b6e27、72a6c1b：封存題場次的工具）

結論：需要修改（無阻擋；2 項應修、2 項可選），未發現洩漏。
- 應修 1：啟動腳本把 CAP 原值拿去比預估時間，但主機實際硬停是 CAP 與到期限時間的較小值；晚啟動會通過檢查卻被截斷，封存題就得再開一場。已修（602d779）：用台灣時間算到期限的分鐘數，取較小值檢查。
- 應修 2：`step2_report.py --sealed` 沒有比對場次的 `provenance.json` 與現在的題目檔（筆數、sha256）；題目檔若在跑完後被改，報告會用新標籤分類、評審讀到的題目也不是被回答的那些。已修：不符就拒絕；`report.json` 帶場次的 commit。另由 claude_2 把兩個題目檔設為唯讀（400）、封存資料夾 700。
- 可選：`--run` 資料夾沒有 `matrix.jsonl` 時拒絕（原本會把評審檔寫成空檔）；高風險錯誤只算帶 `risk:` 標記的題目，其他旗標另列。都已做。
- 文件與程式不一致（審核者不選邊）：`sealed-judge.md` 寫原因檔放 `/data/*-sealed/runs/`，工具用 `/data/flow1-sealed/run/judge/`；沒有任何 guard 強制該路徑。處理：派評審時在任務訊息裡指定輸出路徑。
- 需上機確認：預估時間（每題 7.5 秒、再走一步 55 秒）加 15 分鐘沒算進檢查引擎與載入模型的時間。處理：封存場次的上限用 180 分鐘。

檢查過、沒有發現問題：錯誤訊息、紀錄、摘要、非封存報告都只含路徑、行號、題號、標籤與計數；評審檔目錄 700、檔案 600；啟動腳本每次整批重傳題目檔並先刪舊的、任一檔上傳失敗就不啟動、取回目的地是封存資料夾、開發題模式行為不變；`matrix.py` 同一組題目檔續跑、不同則拒絕；`flow` 是採用版、`flow2` 是參考版；事實錯誤要兩個評審檔都標記才算。測試：`eval/flow1` 73 個通過（修正後 76 個）。

修正後 claude_2 驗收：`eval/flow1` 76 個通過；`bash flow1s2_launch.sh --sealed --local` 通過（事實題 250、情境題 115、題號不重複、預估 120 分鐘）。
