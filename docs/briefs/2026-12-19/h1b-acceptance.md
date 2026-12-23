# H1b 驗收結果（claude_2，2026-12-19，CPU 重放，開發題）

判定：**不凍結**。PDF 抽核未過（錯 3／60，線 ≤1）。

## 盲評（兩位 Sonnet，65 則；`gpu_job/h1b/judge/{A,B}.jsonl`，規則 `blind-grading-h1b.md`）

|項目|結果|線|判定|
|---|---|---|---|
|gold 在登記冊的轉人工，兩位都判 handoff_ok|54／55＝98.2 %（dp-025 一位判附錯表）|≥95 %|過|
|開發題通過|594／619＝96.0 %（前 590）|≥589|過|
|新增確認事實錯誤、危害|0、0（兩位都沒有判任何一則）；原有 3 題仍在|0|過|
|K1 六題兩位都判可用|6／6|≥4|過|

直接作答通過 541；轉人工通過 53（另有 1 題 handoff_ok 但不在已評 619 題內）；4 題誤轉照規則不算通過。

## PDF 抽核（`h1b-pdf-audit.md`）

登記 30 張錯 0；未登記 30 張漏 3：lc1-com 表 57（p31，說明句「PDO Mapping = 1 時, Mapping 如下」在表外）、dev-com-zh 表 35 與 bvp-com-en 表 36（09-19「RS485/CAN ID」列）。
抽樣外，claude_2 用 `build_hr.inventory()` 複核：
- canopen-zh 表 51（9.4，p50–51）、72（12.4，p63–64）、84（14.4，p89）標題都是「Multi-CMD 對應」，未登記；已確認同一節英文版 canopen-en 表 73（12.4）有登記。`PDO` 規則只認 Mapping／映射。
- 「RS485/CAN ID」名稱格未登記的文件：bvp-com-en、bvp-com-zh、dev-com-en、dev-com-zh 各 1 列。
- 登記的 dip 抽樣 21 張裡 18 張只是 Modbus 訊息格式的 Slave ID 列。

## 審查（`docs/reviews/2026-12-19-h1-k1.md`）

兩份都是有條件通過。待處理：登記冊檢查只在第一個 auto 請求時才跑；`hr.load()` 不拒絕不認得的類別；`mode=general`／`think` 不經 `flow.ask`，轉人工被繞過；sha 只釘 chunks.jsonl，沒有釘 `corpus_v3/src`；三個開關不在 `deploy/config.py` 清單。
