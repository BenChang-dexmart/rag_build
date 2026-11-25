# 「預設有據」v2 程式審核（reviewer，Opus，2026-11-25；審 15347ad、a001c0e，patch `eval/default_rule/default_rule_v2.patch`）

結論：有阻擋問題

| 嚴重度 | 位置 | 問題 | 失敗情境 | 建議 |
|---|---|---|---|---|
| 🔴 必修 | `mvp4.py:717`（`SETTING_COLUMNS` 收了 `設定範圍`／`範圍`／`Range`）、`:782`、`:722`／`:937`（`DEFAULT_ABSTAIN`） | 範圍欄列出所有允許值（端點 `0 ~ 1000` 或整串代碼 `0: … 1: …`），手冊寫明的預設值常剛好印在範圍格；條件 (ii) 分不出「值來自設定欄」與「預設值剛好是範圍端點／代碼」。規則只看被引的那張表，卻回「手冊沒有列出這個項目的預設值」，等於斷言整份手冊都沒寫。 | ev-um p25 表頭 `ID\|名稱\|內容\|設定範圍\|初始值` 印 03-07 初始值 1000；p27 表 `\|03-07\|Duty 輸出上限\|0 ~ 1000 (1=0.01%)\|1000\|`。模型答「03-07 出廠預設值為 1000」引 p27 → `default_stated` 回 False，句被丟、整題轉 abstain 並回「手冊沒有列出」，但 p25 有列。全語料同型 8 列（ev-um 02-04、03-07、03-08、08-09，p20／p27），都由 `設定範圍` 觸發、都在 chunk 內可檢索。599 題重放沒有題目引用這幾張表，所以驗收 (1) 為 0 不代表這型不會誤丟。 | 依 `reviews/2026-11-25-fable-post-pre1.md` 停止規則交 Fable／PM 決定。方向：丟句前查同手冊預設欄同 ID；(ii) 不採計範圍欄；回覆不要斷言「手冊沒有列出」。 |
| 🟢 可選 | `mvp4.py:757` `default_stated` | 「引文印了預設字樣就放行」只看引文不看整列；引文可截一列的一部分。 | bvp-com-zh p31「預設 10,000 Steps = 1 Index \| 0 ～ 10,000 step。」若引文只截 `= 1 Index \| 0 ～ 10,000 step。` 會被丟。 | 豁免改看整列 `row_text`。 |

其他查核：
- do-018：手冊確實沒寫 RS-485 預設（ev-com-en p2 9600 只是 SW2 一種撥碼；ev-ss-en／zh、ev-um 無「預設／出廠／default」；gold expected 亦同）。v1 擋是對的，v2 放行是真的事實錯誤；pre1 dev_overlap 回覆仍寫「The default RS-485 baud rate is 9600 bps」，final1、final2、pre1 都沒評過這題（不在 143 列內，報告 §四也沒算到）。
- 重現：worktree diff 與 patch 逐字相同；`replay_v2.py` 輸出與 `replay_v2.out` 逐位元組相同（599 列，只有 dt-008、du-017 answer→abstain，兩位都判通過的 claim 被丟 0）；`mutate_v2.py` 開關輸出與 `.out` 相同（a 44、b 318、c 37、d 5、b2 51；變造 3,536／3,542 個從 pre1 重建）；`test_mvp4` 66 過；C1 346 項只有既有 run12 失敗、1 略過。
- 無題號或型號特例（`EXPECTED_FLIPS` 只在重放腳本）。
- 599 列中 163 列有兩位評審判決；但全部被丟句只有 dt-008、du-017，覆蓋率不影響 0 誤丟。

未檢查：GPU 端對端；真實檢索是否會把 ev-um p27 排進候選（只確認 chunk 存在）；v1 patch 細節；`/data/*-sealed`；報告全文。

（reviewer 為唯讀角色，原文由 PM 依 rag/CLAUDE.md 存檔。）
