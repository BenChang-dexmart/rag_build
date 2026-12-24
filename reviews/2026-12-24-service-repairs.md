# 服務 5 項 K7 K9 K10 K11 K12（`sys-svc` `aa9b8a6`）的審查，2026-12-24

實作與審查各一個 Claude agent，審查者沒寫過這段程式。以下由 PM「對話不出錯」摘錄。

**結論：只讀程式的 PASS，有條件。** 沒有找到擋下的問題；審查者的故障注入、測試、和 master 的比較**都還沒執行**（17:39–18:09 共用的測試鎖只放行今晚上主機的項目）。下面的腳本跑過才算通過，才可以合併：

`C:/data/Dexmart/rag/.venv/Scripts/python.exe C:/data/tmp/dx/sys1/pm/one.py --cwd C:/data/tmp/dx/sys1/tmp-review-svc C:/Users/ben.chang/AppData/Local/Programs/Git/bin/bash.exe C:/data/tmp/dx/sys1/tmp-review-svc/allin.sh`（寫出同資料夾的 `fuzz.txt`、`branch.txt`、`master.txt`；`fuzz.py` 本身也還沒跑過）

讀程式的結果：
- 單一步驟失敗或當機都不會遺失已回覆的紀錄；正常的換日寫出的檔案與摘要和 master 相同；沒壞的紀錄讀法不變。
- 磁碟寫不進去時安全句都在；其他問題回「這一題沒有存下來，也沒有轉給人員」，屬實。
- K11 改在 `deploy/worker.py` 而不是派工單寫的 `demo/server.py`：正確，另一條路的文字會說「已查手冊、沒找到」，那不是事實。
- K7、K12 正確。

記下、不擋：
- `logstore.py:409-412`：換日改名失敗，而且下一次換日又在寫到一半時當機，會留下一個空的開頭檔，之後檢查一直報紀錄鏈斷掉（紀錄沒有少）。要兩次故障才會發生。
- `logstore.py:806`：某人的紀錄若在損壞的行後面，個資刪除會停下來要人處理；master 是默默略過。
- `load.py:182`：模型拒收不再讓壓力測試的 `error_internal_0` 不過。
- `tickets.py:396`：換日失敗過時，信裡可能少掉前一天檔案裡的意見。
- 磁碟寫滿時仍登入不了；`auth.py:234` 的登入紀錄寫法沒改（和 master 相同）。
- 主機的紀錄若檢查是好的，有四小段可以拿掉（讀過損壞行、`read_at` 的備援、`conversations.py` 的防護、刪除時的尾端檢查）。
