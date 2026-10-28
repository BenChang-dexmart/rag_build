# reviewer: llm1.py --v6-report (report-only fields refreshed, scores guarded)

2026-10-28. Delegated by claude_2. The optional item (idempotent label) was applied. The review text follows verbatim.

結論：可以合併

| 嚴重度 | 位置 | 問題 | 失敗情境 | 建議 |
|---|---|---|---|---|
| 🟢 可選 | /data/Dexmart/rag/llm1.py:925-927 | `label` 每次執行都會在舊值後面再接一次，`refreshed` 只列出舊檔沒有的 key | 跑兩次 `--v6-report`：label 會變成 "...; report fields refreshed ...; report fields refreshed ..."；第二次回傳 `{"refreshed": ["a_before_llm_ans"]}`，看起來像又補了一次。分數不受影響 | 已含該字串就不再接；或接受現狀，只跑一次 |

逐項核對（都根據讀過的程式碼）：
- **id／題目文字會不會寫進檔案**：
  - `exclusions.gold_product_removed` 改成 `len(...)`（llm1.py:964），`n` 和 `multi_rule_called` 本來就是計數（llm1.py:621-624）。
  - `rule_route_with_bare_number` 只有 `abandoned`／`kept_with_value` 兩個計數（llm1.py:618-620）。
  - `llm_id` 每格只留 4 個數值加 `n`。
  - `a_before_llm_ans` 是 `_cont` 的輸出，欄位是 n/mean/positions/questions/interval/upper，沒有 id（retrieve.py:2670-2678）。
  - `f2_targets` 用 `ids=False`，不會產生 `pass_clarified_ids`。
  - 結論：沒有 id 或題目文字寫進檔案的路徑。
- **`r._small` 遇到沒有 `n` 的 dict**：`v.get("n", 0)` 會得到 0，該格被壓成 `{"n": 0, "reported": False}`，偏向少報，不會漏出資料（retrieve.py:2681-2683）。新的 `llm_id` 每格都有 `n = recall_n`，所以不會掉進這條路。
- **`_strip_ans` 用在 holdout rows 上**：它只移除 `f["ans_no"]`。這個欄位是 `collect` 加的（llm1.py:379），`decide` 用 `f.get("ans_no")` 讀，沒有這個 key 時 Gate 行為就是 LLM-ANS 之前的樣子（retrieve.py:1901）。dev 端 `score_config` 用的是同一個做法（llm1.py:651）。
- **guard 有沒有比到每個分數 key**：
  - 現有 LLM1_v6.json 的頂層 key 有 config, d_abstain, f_safety, g_parse, label, llm_id_recall, llm_outputs_sha256, model, n, reported, stage, targets, thresholds。
  - 除了 `reported`／`label` 以外全部都會比對；新 compute 多出來的 `a_before_llm_ans` 在白名單裡。
  - 比對範圍是 `set(old)|set(new)`，所以任一邊多出或少了分數 key 都會拒絕。
  - JSON 讀回後是 list 不是 tuple（`paired` 和 `wilson` 回傳的都是 list），不會因型別不同而誤判成有差異；就算誤判也是拒絕寫入。
  - 拒絕時在寫檔之前就 `SystemExit`，測試也驗證了檔案沒有被動過。
- **`_v6_compute` 的新增部分**：只是對已經算好的 `rep` 取欄位，再對同一份 rows 呼叫一次 `f2_targets`。原本的 run_v6 在真實資料上已經算過 `report()`，包含 `exclusions`／`llm_id`。
- **CLI 分支**：`--v6-report` 由 argparse 轉成 `a.v6_report`，對應的 elif 放在 `ap.error` 前面（llm1.py:1016-1017）。
- **run_v6 的 "scored once"**：還是先檢查 `V6_RESULT.exists()`，再 compute，再 dump，順序跟以前一樣；`_v6_guard` 和 `V6_EXPECT` 檢查也還在 `_v6_compute` 開頭。
- **測試**：`python3 -m pytest -q test_llm1.py` 結果 52 passed（離線）。

未檢查：沒有在 sealed holdout 上實際跑 `--v6-report`（審核者不讀 holdout）；`_v6_compute` 新增的那幾行沒有離線測試涵蓋，因為測試把 `_v6_compute` mock 掉了，真實路徑要到正式執行才會跑到，不過出錯也會在寫檔前中止；`fallbacks` 的 key 字串內容（舊欄位，這次沒改）；本次變更沒有動到的檔案。
