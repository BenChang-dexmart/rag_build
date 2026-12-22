Brief format: /data/Dexmart/rag/docs/CODEX_BRIEF.md
先讀同資料夾 common.md。工作樹 /data/tmp/dx/sys1/acc（分支 sys-acc），接在 10-typo 的 commit 之後。

# GOAL
主管 2026-12-21 展示後反映大小寫聽不懂。四個 agent 分頭查並由一個獨立重現，確認以下幾處會讓客人得到較差的結果。修掉它們。

# FILES
scope.py、asked.py、desk.py、lookup_v3.py、series_check.py、demo/server.py（只改列出的行）、測試檔。證據與重現腳本：/data/tmp/dx/sys1/tmp-case/verify/（v1.py 到 v4.py 與 .out）。

要修（位置以 a895b40 計，修法都在記憶體中試過，標「未試」的除外）
1. scope.py:27 系列名比對加 re.I：omsx、Omsx 直接問或回答反問時，會一直得到同一句反問。
2. asked.py:365 只把系列名改成 (?i:M0X|OMSX)，383 的 re.search 加 re.I：「那 omsx 呢」會丟掉前一題。不要對 365 整條加 re.I。
3. asked.py:365 帶連字號的那一段必須含數字：反問型號後問「ALM-RST 怎麼用？」「SPD-OUT 是什麼」會被併進舊問題。
4. demo/server.py:107 用 asked.names(question)：全形「ＯＭＳＸ」回答反問時沒有補上 OMS1、OMS2。
5. lookup_v3.py:33 HEX_RANGE、series_check.py:215 SUB_HEX_RX 的 h 改 [hH]：1000H~1004H 不展開並跳過該有的反問；sub-index 01H 和 02H 漏第二個。
6. asked.py:477–481 先把上一題的物件編號統一成手冊寫法再比對與替換：6040H、60ffh、0x6040 後追問「那 6081h 呢」。
7. asked.py:221 _CAN_BUS 可接的名詞加 baud、bit rate、heartbeat：「cia402 can baud rate default?」少查 CANopen 手冊。
8. desk.py models()（未試）：純字母大寫、不在型號表內、又是 asked._ITEM 的字不算型號；整段沒有小寫且有兩個以上純字母英文字時，不採用「三個以上大寫字母就是型號」。有任何副作用就放棄這項並回報。

不做：mvp4.py 的 NUM_RX（核對規則）；未登錄型號 afx、xyz-100 的小寫；把整句轉大小寫。

# ACCEPTANCE
1. 每項先有會失敗的測試，再修；大寫、小寫、首字大寫、全形各一。
2. 開發題 728 題與 G5 400 題：route、keys、範圍、搜尋文字與修改前相同，有差異的逐題列出說明。查表列與 1842 個段落的鍵不變（不必重建索引）。
3. test_asked、test_phrasing、test_s1_gate、test_desk 與相關測試沒有新增失敗。
4. 產出 /data/tmp/dx/sys1/tmp-case/host-pairs.jsonl：20 題各有原寫法、全小寫、全大寫，供 GPU 主機比較前 10 段與回答；要包含「dev 過壓報警是幾伏」與「DEV 過壓報警是幾伏」。欄位 {"id","variant","question"}。

# CONSTRAINTS
common.md 全部。一個 commit。

# DELIVER
commit、結果併入 typo-result.md 的一節；回覆繁中 200 字內（與 10-typo 的結果一起）。
