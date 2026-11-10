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
