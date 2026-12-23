# 審查原文：推論轉人工與檢索去重（reviewer，2026-12-20，commit ad035ae）

結論：可以合併。沒發現問題。

1. **路徑**：`DEXRAG_HR=1` 時到不了 `ask_live`（`flow.py` 先進 `lookup_only`；`DemoEngine.ask` 拒絕 general、think、`DEXRAG_REASON`）。九種狀態×選擇符合規格。abstain 保留原文；answer、abstain 都給 engineering `ticket_offer`，工單仍由使用者按下才建立。HR 未設時仍走原分支。
2. **`_last_lanes`**：檢索呼叫都在 `engine.lock` 內，deploy 又是單一 executor。key 是問題原文的 sha256，整組替換，分數 dict 只讀，不會拿到別題的值。
3. **`test_h1.py` 改寫**：合理。舊前提已不存在，HR=0 那半仍驗證 `ask_live` 有跑。
4. **`hr.apply`**：出口仍呼叫。現在只是重查已查過的 fact 內容，沒有新缺口。

實跑（CPU、離線）：commit 匯出副本 147 個測試通過；180 題重放只有 g4d-018 文字改變，`ask_live` 0 次。

需上機確認：真實模型下新舊 messages 是否逐位元組相同，以及耗時。

未檢查：guard 擋下一批自寫檢查（指令名稱用了變數），依規則未重跑，所以 HR 未設／0 的新舊逐項比對、多執行緒實測、移除出口 `hr.apply` 的變異測試都沒做，相關結論來自讀碼與既有測試。另未跑 deploy 測試、全套前後失敗清單，也未審 `pool.py`、`cpu_scores.py`。
