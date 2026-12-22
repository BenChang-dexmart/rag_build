Brief format: /data/Dexmart/rag/docs/CODEX_BRIEF.md
先讀同資料夾 common.md。工作樹 /data/tmp/dx/sys1/fix4（分支 sys-fix4，從 sys-both 35147f9 開）。

# GOAL
操作員 2026-12-22：「首先希望正確率提上去」。把總帳 accuracy-ledger.md（同資料夾）已在 CPU 試過的四項小修寫進產品。

# FILES
mvp4.py、demo/server.py、以及四項機制所在的檔案（轉人工標記、rest_of_list、反問），新測試檔。不碰 asked.py 的型號辨識與 demo/static/index.html（別的單在改）；要動 asked.py 就先停下回報。

做法（PM 已定）
1. 題目沒寫型號、模型說資料不足、題目有「這台／this drive」這類指稱時，改成反問型號，不說手冊沒有。沿用現有反問。目標 mvp3-241、242、260、264。英文單獨一個 it 太寬，只有搭配 drive／driver／unit 等詞才算。
2. rest_of_list：照總帳第三節擴充觸發。目標 ls-003、005、007、013、014。rq-021、rq-028 這種只要其中幾項的題不得觸發。
3. 引文含多個表格列時逐列核對：每列都要印在同一段原文，數字要出自這些列。通過後由程式印那幾列，不放模型寫的句子（總帳第二節的漏洞）。這是 common.md「不改核對規則」的唯一例外，只准新增這條路，原本的核對一字不動。目標 ds2-020、ls-023、LC1 CN3接角。dc-022、dsc-009、g4d-019 必須仍被刪。
4. 撥碼的單列標記只看引用的那一段。目標 mvp3-144。原本通過的 24 題撥碼轉人工不得改變。
不做：「適用註記」轉人工維持原樣（PM 決定：會讓 22 題從轉人工變成直接回答）。

# ACCEPTANCE
1. 每項先有會失敗的測試，再修。每項另有反例測試：第 3 項含格子對調、捏造一列、數字不在引文列、整句沒有數字、兩腳名稱講反。
2. 重放開發題 728 題與 G5 400 題：文字、狀態、轉人工的改變只出現在目標題；其他有改變的逐題列出、對 PDF、說明。該轉人工的一題都不能少，除了 mvp3-144。
3. 新增印出的每一列都對過 PDF 頁。
4. 相關測試與修改前比沒有新增失敗。
5. 分開寫：哪些已在 CPU 證明，哪些要上主機才知道。

# CONSTRAINTS
common.md 全部，除第 3 項的例外。可讀 /data/gate5-sealed/facts.jsonl 與 run/，只寫自己的暫存 /data/tmp/dx/sys1/tmp-fix4/；其他 *-sealed 不可讀。四項各一個 commit，方便單獨撤回。試驗程式在 /data/tmp/dx/sys1/tmp-ledger/，可參考，不可直接搬未審的程式。能分開跑的檢查同時跑，重的用 .heavy.lock。

# DELIVER
四個 commit、docs/briefs/2026-12-22/fix4-result.md（在工作樹裡）；回覆繁中 200 字內。
