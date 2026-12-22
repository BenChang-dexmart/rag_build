# C 列號設計 修正複審（reviewer）— 2026-12-16（審核原文）

對象：cand3 round 3 修正（commit 3299915 前的工作樹）。

結論：可以合併

沒發現問題。前一輪的四項都已修正，修法本身也沒有帶進新的 🔴。

1. **丟棄的列號事實算進分母**：已修正。`mvp4.py:733-737` 先判定是不是列號格式並設好 `row_tag`，之後才做段落範圍檢查，所以 `passage out of range` 也帶著 `row_tag`。被 `filter_revisions` 改判為 superseded 的列號事實，同樣帶著 `row_tag` 進 `assemble3.table_facts` 的分母。`test_rownum.py:246-258` 測了 passage 9、passage 0 和 R999 三種丟棄，`test_assemble3.py:72` 測到計數。
2. **欄名只記錄、首格 key 檢查**：已修正。`row_fact`（`mvp4.py:1552-1575`）不再拿欄名當丟棄理由。key 仍須是該列首格，或首格裡用 `<br>` 分開的其中一個 key。
3. **S1 比對用段落那一列**：已修正。`s1_printed`（`infer_scope.py:265-286`）比的是段落裡同時含 quote 和題目 key 的表格列，切到該 key 後取 token，不比 quote 片段。找不到這種列就回空集合，`decide` 判 `s1_uncomparable`。前一輪的「100」重現情境，`test_s1_same.py:75` 現在得到 `s1_differ` 或 `s1_uncomparable`，不會是 `s1_same`。
4. **`--run3` 開跑前的冒煙測試**：已修正。`gpu_flow1.sh:242-249` 在任何列開跑前先跑 `probe.py`。遇到 HTTP 錯誤、逾時（300 s）、回覆不合 schema 或任何例外，都會走 `refuse`，接著 `exit 1`、`finish` trap 寫 DONE 並停機。probe 的請求內容和 `demo/server.py:523` 的 fact 請求一致（`fact_schema()`、2000 tokens、seed 0）。`test_job.py:293` 驗證了 probe 失敗時一列都沒跑、最後一個動作是 `shutdown`。

測試全部通過（離線，`DEXRAG_MVP=3`，用 unittest 跑，因為 venv 沒有 pytest）：`test_rownum` 26、`test_rowprint` 25、`test_rowprint_server` 3、`test_s1_same` 7、`test_probe` 4、`test_assemble3` 4、`test_job` 83。

需上機確認：
- 正式服務的 vLLM 是否接受 `anyOf` schema，要等 GPU 第 3 場的 probe 結果才知道。

未檢查：GPU 和 vLLM 的實際行為；整份回覆解析失敗時（例如被 max_tokens 截斷），其中的列號事實不會算進比例；`flow1s2_launch.sh` 的時間估算數字；指定以外的檔案；封存題沒有讀。
