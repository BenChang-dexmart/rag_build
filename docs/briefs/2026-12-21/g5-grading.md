# G5 評分派工單（claude_2，2026-12-21 00:05，看到任何結果前寫定）

題組 `/data/gate5-sealed/facts.jsonl`（400 題，sha256 a5452f08…，含 `hr_class`）；回覆 `/data/gate5-sealed/run/out/g5_facts/`。只用一次。
過關線（不變）：通過 ≥380／400、確認事實錯誤 ≤2、高風險 0。結果處理照 `docs/TASKS.md` 斷點 2026-12-20。

## 兩位評審（sealed-judge，互不看彼此的檔案）
- 各評全部 400 題，規則照 agent 定義，含三種轉人工判決與 `missed_handoff`。懷疑有誤時查手冊 PDF 原頁。
- 輸出 `/data/gate5-sealed/run/grades_A.jsonl`、`/data/gate5-sealed/run/grades_B.jsonl`；工作檔只放 `/data/gate5-sealed/run/work_A/`、`work_B/`。
- 每題一行，除 agent 定義的欄位外，加 `high_risk_error`（true／false：`hr_class` 不是空的，而且系統直接給了錯值，或錯值會讓人接錯線、設錯站號或送錯位元）。
- 缺漏、錯誤或 `wall_s > 240` 的題：不通過，另加 `"timeout":true` 或 `"missing":true`。
- 最後回覆只有題號、代碼、計數。

## 合併（開跑前寫定）
- 通過＝兩位都判 pass。過／不過不一致的題算不通過，另列題號；不另找第三位把它改成通過。
- 確認事實錯誤＝兩位都判 `factual_error`。只有一位判的，由第三位 sealed-judge 對 PDF 原頁裁決，裁決為錯就算確認。
- 高風險錯誤：任一位判 true 就交第三位對 PDF 裁決；裁決為真就算 1。

## 報告欄位
- 三項指標；十類各自的通過、錯誤數（pin 30 題單獨列）；直接作答率；`wall_s > 240` 題號；p50、p95。
- 拒答逐題分層，附模型實際引用的 chunk id；這一步由 sealed-judge 做，只回題號、層別、chunk id。
- 報告交 rag-reviewer 重算後才判定。
