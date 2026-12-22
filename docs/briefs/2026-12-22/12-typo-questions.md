Brief format: /data/Dexmart/rag/docs/CODEX_BRIEF.md
先讀同資料夾 common.md（CONSTRAINTS 與環境事實全部適用）。你獨立出題：不要讀 10-typo.md、asked.py 或分支 sys-acc 的任何內容。

# GOAL
一份真實客人打字錯誤的題組，用來驗收「系統認得錯字」。

# FILES
只寫 /data/tmp/dx/sys1/tmp-typo/pairs.jsonl 與同資料夾 README.md。

內容
1. 60 對：{"id","kind","clean","typo","product","doc_id","page","value"}。clean 是正確寫法，答案必須在現行手冊（驅動器手冊2/ 與 /data/tmp/dx/cand3/index_mvp3 的 chunks）查得到，附頁碼與印出的值；typo 是同一題打錯。每個有手冊的產品系列至少 3 對。
2. kind 平均分配：model_swap（字母對調）、model_extra_or_missing、model_lookalike（0/O、1/l/I）、case_or_width（大小寫、全形、空格）、zh_homophone（注音選錯字）、zh_missing_or_extra、en_misspelling、mixed。
3. 錯法要像真人用注音、手機或英文鍵盤打的，不要刻意刁難。
4. 反例 40 題 {"id","kind":"negative","question","why"}：相近的真型號（OMS1／OMS2／OMJ1／RMS1、EV／DEV）、他牌或不存在的型號、像型號的一般英文字、參數號與物件號。why 寫明不該被改成什麼。
5. 不用現有開發題或 G5 的題目。不讀任何 /data/*-sealed。

# ACCEPTANCE
每對的 value 逐題回到 PDF 頁或 chunk 核對；用程式檢查欄位、id 唯一、各 kind 數量、每系列數量，輸出貼在 README。

# CONSTRAINTS
common.md 全部。不改程式、不進 repo。

# DELIVER
兩個檔案；回覆繁中 100 字內，只給數量，不要貼題目。
