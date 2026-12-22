# C 列號設計 程式審查（reviewer） — 2026-12-16（審核原文）

審查對象：`/data/tmp/dx/cand3` 未提交修改（基底 78602c3）。

結論：需要修改

| 嚴重度 | 位置 | 問題 | 失敗情境 | 建議 |
|---|---|---|---|---|
| 🟡 應修 | `/data/tmp/dx/cand3/mvp4.py:733-736`、`/data/tmp/dx/cand3/eval/run3/assemble3.py:81` | 列號事實的段落編號超出範圍時被丟棄，但不會算進比例的分母。這違反規格修訂 2「被丟棄的列號事實算進分母」。原因：`check()` 先把 `row` pop 掉，接著在段落範圍檢查就 return，還沒走到 `row_fact`，所以 `row_tag` 沒有被設上。 | 我重現過（CPU）：2 段 passages、模型回 `{"passage":9,"row":"R1","key":"x","columns":[]}`，結果 dropped 為 `passage out of range`，沒有 `row_tag`；`table_facts` 得到 `Counter()`，`rate` 為 `None`。混在其他題裡，這類錯誤會讓 run 3 的 rate 偏高。`demo/server.py` 的 W0 trace 也因此少了 `key`/`columns`。 | 範圍檢查之前先判定是不是列號格式（沒有字串 `quote`），並先設 `row_tag`。或者讓 `table_facts` 把沒有 quote 的 dropped claim 一律算成列號格式。 |
| 🟡 應修 | `/data/tmp/dx/cand3/infer_scope.py:265-276`（`s1_printed`） | S1 同值修正改成比對 quote 的 token。quote 只引一段片段（沒有兩個以上 `\|`）時，退回 `s1_tokens(quote)`，比的是片段，不是診斷建議的「整列切到題目 key」。 | 我重現過（CPU）：題目「06-01 的預設值是多少？」，bvp-com-en 和 dev-com-en 兩組各有一條通過的 claim，quote 都是 `100`，句子分別為「100 ms」「100，單位 0.1 s」。新邏輯判 `('answer','s1_same')`，舊邏輯判 `('clarify','s1_differ')`，客戶會看到「數值相同」的錯誤開頭。run 2 重放裡沒有題目轉進 `s1_same`（9 題改變，都是轉往 differ 或 uncomparable），所以這是構造出來的情境。 | quote 不是整列時，改用 passage 裡那一列（`_view` 切到 key）的 token；做不到時把這組設成空集合，讓結果變成 uncomparable。 |

已核對、未發現問題：
- 開關關閉時：`off_cand2.jsonl` 與 `off_cand3.jsonl` 729 列逐位元相同（含 `request_sha`）；語料裡沒有 `[R\d+]` 字樣。
- 圖片重複列改綁：全語料只有 omj1e-ss 圖片裡的 9 列（UART 改綁到 IO），就是規格點名的那個案例。
- 測試結果：`test_rownum`、`test_rowprint`、`test_rowprint_server`、`test_s1_same`、`test_oneseries`、`test_s1_gate`、`test_answer1`、`test_reason1`、`eval/run3/test_assemble3.py`、`eval/flow1/test_job.py` 全過。
- 測試檔的改動只固定環境變數並設定 `e.chunks`，沒有刪掉或放寬 assert。

需上機確認：
- 正式服務的 vLLM 是否接受 `fact_schema()` 的 `anyOf`（列號格式或 quote 格式）。事實路徑遇到 400 不像 S1 路徑那樣會接住。
- 啟動失敗時公開的 `start/evidence.txt` 含 web unit 的 journal 尾段，實際內容要在主機上看一次。

未檢查：
- `eval/run2/test_s5.py` 沒跑起來，9 個 error 都是環境問題：`/tmp` 和 `/data/tmp` 在這台機器上都算 git work tree，`StateRootRefused` 拒絕啟動。
- `flow1s2_launch.sh --run3` 的列清單組裝細節。
- `_text_rows` 用鄰列比對挑重複列，沒有拿真實 chunk 的原始位置當答案驗證。
- 所有硬體或 GPU 行為。
