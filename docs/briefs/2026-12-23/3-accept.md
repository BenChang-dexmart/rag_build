Brief format: /data/Dexmart/rag/docs/CODEX_BRIEF.md
先讀 C:/data/Dexmart/rag/docs/briefs/2026-12-23/common-win.md（CONSTRAINTS 的一部分）。

# GOAL
一支筆電端工具，在展示服務（eval/sys1/demo_up.sh 起的網站，http://127.0.0.1:8810）上跑完主機驗收，邊跑邊存，斷線可續，結果可直接比對。主機開著要花錢，所以不能在主機上除錯。

# FILES
工作樹 C:/data/tmp/dx/sys1/accept（分支 sys-accept）。新增 `eval/sys1/accept.py` 與 `eval/sys1/test_accept.py`；`eval/speed/rronce.py` 只在 Windows／主機模式需要時改。
只讀：eval/sys1/demo_up.sh、demo_host.py（帳號、登入）、deploy/app.py（/login、/api/session、/api/ask、CSRF、同一帳號同時題數與每日上限）、eval/sys1/conc.py 與 summary.py（同一題兩次回覆的比對方式）、gpu_job/sys1/demo/login.txt 的格式（內容是密碼，不得印出或寫進結果）、docs/briefs/2026-12-22/speed-options.md。
題目：主目錄 gpu_job/sys1/demo/probe-drives.jsonl、probe-protocol.jsonl（各 25）；C:/data/tmp/dx/sys1/tmp-case/host-pairs.jsonl（60）。
舊回答：主目錄 gpu_job/sys1/demo/records-20261221-175606 內的 req-2026-12-21.jsonl（同一題有多次，取 commit／release 為 32d5961 的最後一次；若紀錄沒有版本欄，取最後一次並註明）。

# ACCEPTANCE
1. `accept.py run --out DIR --until HH:MM [--parts probe,pairs,four]`：
   - probe：50 題，兩個帳號同時問，每題新對話。
   - pairs：60 行，兩個帳號同時問。
   - four：同一 50 題，4 個帳號同時從一個清單取題。
   每收到一題就附加寫一行到 `<DIR>/<part>.jsonl`（id、variant、question、完整回應、HTTP 狀態、開始與結束時間、帳號代號），重跑時跳過已有結果的題；到 `--until` 前 5 分鐘不再發新題並正常結束。HTTP 錯誤、逾時記成一列，不中斷其他題。登入過期自動重登一次。
2. `accept.py report --out DIR --old RECORDS`（不需網路）輸出 `report.md` 與 `report.json`：
   - 每部分題數、缺漏、非 200、狀態為內部錯誤的題、中位數、p95、最大秒數。
   - probe：每題 expect、舊回答、新回答並排，標出狀態或引用的列（claims）改變的題。只整理，不判對錯。
   - pairs：20 組，每組比對狀態、claims 的數值與代碼、引用；不一致的列出差在哪。客人原文大小寫被引述不算差異。
   - four 對 probe：同題的狀態與引用是否相同；混題檢查＝回應裡的 question 必須等於送出的題（伺服器改寫的要能對回），且回答引用的型號不屬於當時另一題獨有的型號；列出可疑題。
3. test_accept.py：用本機假網站（http.server）測續跑、逾時、500、到時停止、混題會被抓到、密碼不出現在輸出目錄。全部通過。
4. `eval/speed/rronce.py host`：核對主機指令需要的檔案都在 demo_up.sh 傳上去的內容裡（引擎路徑、eval/speed/s1_ids.txt、索引）；寫出 `docs/briefs/2026-12-23/host-run.md`：停掉服務後執行它的確切 ssh 指令、取回指令、預估時間；缺檔案就列出並改成會一併傳上去的做法。

# CONSTRAINTS
common-win.md 全部。只用標準函式庫（urllib 可）。不改產品程式。不寫判對錯的規則。不連 8810 以外的位址；開發時不要連它，用假網站。

# DELIVER
改動留在工作樹不 commit。最後回覆繁中 150 字內：檔案、測試結果、rronce 主機指令是否備妥。
