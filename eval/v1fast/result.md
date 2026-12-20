# v1fast 結果：上線版只查表，與沒寫產品的檢索加速（2026-12-20）

派工單：`docs/briefs/2026-12-20/v1-speed-scope.md`。起點 beb4f2a。全部在 CPU 上做，沒有開 GPU、沒有真實主機的新量測。

## 結論

- **A 完成。** `DEXRAG_HR=1` 時，選型、計算、診斷不再跑後續步驟，改轉人工。180 題重放，回覆文字只有 g4d-018 改變。
- **B 只完成去重，沒有達到 5 秒。** 同一題的編碼與 ColBERT 從 12 次降為 1 次。估計 S1 題檢索中位數從 14.3 秒降到 11–14 秒（估計，未在主機量）。
- **沒有一個 N 能讓所有題目留下的段落不變，所以沒有縮小候選數。** 留下的段落最深排在第 50 名。就算用 N=8，估計中位數也要 4.9–8.3 秒。

## 改了什麼

| 檔案 | 內容 |
|---|---|
| `flow.py` | 新函式 `lookup_only`；`ask` 在 `DEXRAG_HR=1` 且選擇屬於 selection／sizing／diagnosis 時走它，不呼叫 `reason.ask_live` |
| `test_flow.py` | 新增 `LookupOnlyTest` 6 個測試；改程式前其中 4 個失敗，改後全過 |
| `eval/h1/test_h1.py` | 一個既有測試改寫，見「測試」 |
| `demo/server.py` | 新函式 `_query_lanes`：保留上一個問題的 dense 向量與 ColBERT 分數，同一題的後續檢索直接用 |
| `eval/v1fast/` | `cpu_scores.py`、`pool.py`、`compare_host.py`、`replay_a.py`、`test_v1fast.py` 與輸出 |

`infer_scope.py`、`retrieve.py` 沒有改：沒有合格的 N，不需要新參數。
以完整 sha256 的前 16 碼搜尋全 repo，沒有檔案釘住這些程式的 hash。

## A：只查表

| fact 狀態 | 回覆 | `flow.next` |
|---|---|---|
| answer | 原回覆加 `HANDOFF_LINE` | `handoff`（會建工單） |
| clarify | 原樣保留，含 `state` | `ask_product` |
| abstain | 原樣保留 | `handoff` |

`flow.reason` 保留控制器的理由，並加上原選擇，例如 `… | diagnosis not run: lookup only`。

A3 重放（`replay_a.py`，輸出 `replay_a.json`）：e2e 113 題加 preflight 67 題，`ask_live` 呼叫 0 次。

- 回覆文字改變：**g4d-018**。它改為 fact 原回覆加轉工程部那一句。
- 回覆狀態改變：無。
- 只有 `flow.next` 改變、文字不變：dn-016、dsc-003、dsc-014、mvp3-258（selection → ask_product，fact 本來就是反問）。g4d-018 是 diagnosis → handoff。
- 40 題在 fact 回覆時就被 H1 出口接走，存檔沒有控制器選擇；重放也沒有用到選擇，文字與存檔相同。
- 對照：改程式前用同一支腳本重放，其餘 179 題也與存檔逐字相同。

## B4：一題沒寫產品的題要做多少事

開發題中有 63 題在存檔的 GPU 執行（run2、e2e）走到 S1。每題的數字都一樣：

| 項目 | 改前 | 改後 |
|---|---|---|
| 檢索次數 | 12（infer 1、產品系列 10、協定 1） | 12 |
| bge-m3 編碼 | 12 | 1 |
| ColBERT 全庫計分 | 12 | 1 |
| 重排序配對 | 469 | 469 |

infer 就找到協定範圍的題（gate 為 protocol）只有 1 次檢索、1 次編碼、50 對，改前改後相同。

派工單寫每次取 48，程式實際是 50（`mvp3_gpu.N`）。469 對 = infer 50、協定 50、六個大系列各 50、rms1 25、omj1e 16、oms2 15、oms1 13。

## B5：為什麼證據不變

編碼與 ColBERT 只看問題與全庫段落，不看產品篩選，所以同一題每次算的是同一件事。重排序的配對與批次都沒動。
`test_v1fast.py` 用固定分數的假模型、真實索引，證明送給模型的 messages 與 beb4f2a 的舊函式逐位元組相同，編碼由 12 次變 1 次。
既有測試大多把 `retrieve_chunks_for_products` 換成假函式，走不到 `_query_lanes`；B5 的直接證據是 `test_v1fast.py`。
真實模型在 GPU 上的逐位元組比對**需在主機上量**。
`reason.ask_live` 等其他呼叫者的候選數與結果不變；同一題連續檢索時，它們也會用到保留的向量。

## B6：各 N 的結果

分數來源：

- **融合排序**：服務本身的 `retrieve.Fused`，BM25 照算；dense 與 ColBERT 由 `cpu_scores.py` 用真的 bge-m3 在 CPU 上算完全部段落。與 11-03 存下的 GPU ColBERT 分數比 20,622 筆，差距最大 0.00013。主機 infer 命中的 630 段全部落在 CPU 算出的前 50 名內。
- **留下的段落**：主機真重排序器的選擇，取自存檔的 `trace.chunk_ids`（`chunks.jsonl` 雜湊相同）。
- **重排序分數**：本機沒有 mxbai-rr-large 權重，拿不到。需在主機上量。

| N | 確定改變 | 無法在 CPU 判定 | 確定不變 | 每題配對數 |
|---|---|---|---|---|
| 8 | 57 | 4 | 2 | 180 |
| 12 | 53 | 4 | 6 | 220 |
| 16 | 45 | 5 | 13 | 256 |
| 24 | 37 | 11 | 15 | 312 |
| 32 | 27 | 14 | 22 | 361 |

各 N 的題號在 `pool.out`，逐題逐系列的名次在 `ranks.json`。留下的 1,088 段中，第 1 段的名次中位數 2、p90 16、最深 49；第 2 段中位數 4、p90 26、最深 50。
「不變」以每對分數不受批次影響為前提。縮小 N 會改變批次組成，分數末位可能變動，這也只能在主機上驗證。

各項影響：

- **widen**：短段落會不會接上下一段，取決於下一段是否也在前 10 名。縮小 N 可能讓它進出前 10 名。`pool.py` 對這種情況標「無法判定」。
- **exact**：編號查表列排在最前面，但同頁已有命中段落時不放。縮小 N 可能改變哪些頁有命中，同樣標「無法判定」。
- **分組**：產品系列的檢索只回傳該系列的段落，只有一組；協定那次不縮小，所以分組不變。
- **去重**：各系列的文件不重疊，留下的段落不變時去重結果不變。
- **字數上限**：只看留下段落的長度，留下的不變它就不變。有 162 組（題 × 系列）的存檔只剩 1 段，第 2 段名次未知，未確定改變者標「無法判定」。

## 時間估計（不是量測）

用存檔 147 筆主機 `retrieval_s` 迴歸（`pool.py seconds`）：每次檢索 0.31 秒，加上每百萬補齊字元 13.8 秒；誤差中位數 0.27 秒、最大 1.99 秒。實測 S1 題改前中位數 14.3 秒、最大 16.7 秒。
範圍兩端是「去重完全沒省到」與「每次檢索的固定成本全是重複計算」。

每次檢索的 BM25 與 dense 排序去重後仍要跑，在本機 12 次合計只要 0.22 秒。其餘固定成本有多少是編碼與 ColBERT、多少是重排序，這裡分不出來。迴歸的資料只有「1 次檢索」與「12 次檢索」兩群，兩個係數的拆分不精確。

| 設定 | 中位數（秒） | 最大（秒） |
|---|---|---|
| 現在交付（N=50，去重） | 11.0–14.3 | 13.2–16.6 |
| N=32 | 9.3–12.7 | 11.4–14.8 |
| N=16 | 7.5–10.9 | 9.1–12.5 |
| N=8 | 4.9–8.3 | 6.5–9.9 |

時間大多花在重排序。要低於 5 秒，只靠「證據完全不變」的做法不夠，需要 PM 決定是否允許證據改變，再用答題品質驗收。

## 主機對照腳本

```
python3 eval/v1fast/compare_host.py --out v1fast_compare.jsonl
python3 eval/v1fast/compare_host.py --out v1fast_pools.jsonl --s1-only --pools 16 24 32
```

不需要 vLLM。同一程序內每題先跑 beb4f2a 的舊函式，再跑新的，比對 messages、schema、gate、分組，並印耗時。有任何一題不同就以 1 結束；中斷後重跑會接續。第二行另外量縮小 N 的真實影響。CPU 上只用假模型（`--dry`）試跑過流程。

- 要帶到主機：`eval/v1fast/compare_host.py`、`eval/v1fast/cpu_scores.py`，以及 `cpu_scores.py` 的 `SETS` 列出的 21 個開發題檔。少了哪個題檔，腳本會印出檔名並略過。既有打包清單 `mvp3_gpu.CODE` 不含 `eval/v1fast/`。
- 預估時間（依上面的秒數推算）：第一行 186 題約 45–85 分鐘；第二行約 75–150 分鐘。差距來自 64 題不知道會不會走到 S1。加 `--s1-only --no-deepest` 可縮短第一行，`--ids` 可只跑指定題。
- 若印出 DIFFERENT，先把舊路徑連跑兩次比對，排除 GPU 本身的不穩定，再判斷是不是這次改動造成。

## 測試

`.venv` 沒有 pytest，派工單的指令不能直接跑；改用 `.venv` 的 Python 載入系統的 pytest，設 `DEXRAG_MVP=3`，並讓收集失敗的檔案不中斷其餘測試。改動前後用同一方式。

| 範圍 | 改前 | 改後 | 失敗清單 |
|---|---|---|---|
| 非 deploy | 103 失敗、39 錯誤、1341 通過 | 103 失敗、39 錯誤、1351 通過 | 相同 |
| deploy | 22 失敗、4 錯誤、198 通過 | 22 失敗、4 錯誤、198 通過 | 相同 |

- **改了一個派工單沒列的既有測試**：`eval/h1/test_h1.py` 的 `test_later_step_is_checked` 要求 `DEXRAG_HR=1` 時 `ask_live` 的結果也要過 H1 出口。A1 規定上線版不跑這一步，前提消失，測試必然失敗。已改為 `test_later_step_does_not_run`，驗證那一步沒有被呼叫。請 reviewer 確認這個改法。
- `deploy/tests/test_prod1_job.py` 的 `test_fix8_a_load_user_that_dies_is_counted_and_fails_the_run` 在改後的第一次全跑失敗過一次，當時 CPU 正在跑編碼；單獨重跑 3 次與最後一次全跑都通過。
- 既有失敗看到的錯誤多半是這個 worktree 缺檔案（`gpu_job`、舊索引）或缺套件，沒有逐一追查。

`demo/test_demo.py` 在這個 worktree 缺 `gpu_job` 檔案，建不起來。另在暫存副本補上檔案後跑 23 題：改動前與最終版都是同樣 2 題失敗（`test_ask_dev_pass_question_matches_run12`、`test_ask_no_product_returns_clarify`）。

## 未驗證

- 真實模型在 GPU 上新舊 messages 是否逐位元組相同，以及真實耗時。
- `pool.py` 標為「無法判定」的題目。
- 沒有存檔 S1 結果的開發題：dev_sel 38 題、sheet_dev 21 題、ai_dev 5 題，共 64 題沒寫產品，但 run2 與 e2e 沒跑過，會不會走到 S1 未知。主機腳本會涵蓋。
- 端到端總時間，以及 g4d-018 在主機上的實際耗時。

## 可重新產生的檔案

`cpu_scores.jsonl`（8 MB，CPU 約 90 分鐘，可中斷接續）、`ranks.json`、`pool.out`、`replay_a.json`。要不要 commit 由 PM 決定。
