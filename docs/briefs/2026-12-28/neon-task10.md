Brief format: C:\data\Dexmart\rag\docs\CODEX_BRIEF.md（用繁體中文回報）

GOAL
你在 N9 找到的：系統自己附加在回答後面的註記，英文版把意思翻錯了，客人用英文問時會看到手冊沒有印的話。修掉這一筆，並把整份註記檔的中英文對過一遍。
證據：corpus_v3/ai_rulings.json 第 496～497、507～508 行（BVP 過壓放電）。中文「…適用位置不同。」，英文寫成 "these refer to different functions"。兩位盲評都把帶這句註記的回答判成「編造」（模型自己答的 73 VDC 是對的）。

FILES
- 只在這個工作副本改：C:\data\tmp\dx\sys1\neon10（分支 sys-neon10，從 master 開）。
- 可以改：corpus_v3/ai_rulings.json 的這兩筆的 "en"。其他都只讀。
- 讀：mvp4.py 的 rulings() 和用到它的地方（註記怎麼被附加到回答）、corpus_v3/src/*.md（手冊文字）。

PM 決定（寫死）
- 這份檔案裡，中文是原文，英文是翻譯：英文只能說中文說的事，不多不少。
- 這兩筆的英文改成（一字不差）：
  The manual lists 73VDC and 2Amax for overvoltage discharge, and 3Amax for the external regenerative resistor at POUT2; they apply at different places.
- 其他筆這張單不改，只列清單，由 PM 決定。

ACCEPTANCE
1. 改這兩筆。改完 json 仍然讀得出來，筆數仍是 231，其他欄位與其他筆一個位元都沒變（附 git diff --stat 與 diff）。
2. 把 231 筆的 zh 和 en 逐筆對過（含 "also" 欄位裡的中英文）：列出英文說了中文沒說的事、中文說了英文沒說的事、數值或單位或型號兩邊不一樣的。表格：row、doc、page、中文、英文、差在哪、嚴重度（會讓客人讀錯值＝高；只是語氣＝低）。沒有問題的不用列，只寫共對了幾筆。
3. 找出這段文字還存在哪裡：索引、快取、釘住檔案雜湊的測試或清單（例如 deploy/tests/test_pins.py、release 的清單）、其他副本。改了這個檔以後，哪些東西要跟著重做，逐一列出；你能在工作副本裡跑的就跑，不能的寫明。
4. 跑會讀到這個檔的測試（先用搜尋找出是哪些，列出來），環境變數 PYTHONUTF8=1、DEXRAG_MVP=3。修改前後各跑一次，不可以有新的失敗。
5. 寫一個小測試（放在現有合適的測試檔裡，或新檔 test_rulings_text.py）：這兩筆的英文不含 "different functions"。只測這兩筆，不要替 231 筆寫規則。

CONSTRAINTS
- 不要改 C:\data\Dexmart\rag 主目錄和其他工作副本；不要 commit、merge、push；不要連 AWS、不要開主機、不對任何模型送請求；不送任何 CAN 訊號。
- 禁止讀：C:\data\*-sealed、C:\data\tmp\dx\sys1\bank、C:\data\tmp\dx\sys1\headroom、C:\data\Dexmart\rag\gpu_job、任何 login.txt。
- 不改手冊文字（corpus_v3/src）、不改 PDF、不改中文那一欄。
- 第 2 點是你自己讀出來的判斷：標明哪些是確定的、哪些是你不確定的。

DELIVER
寫 C:\data\tmp\dx\neon-base\n10\report.md：改動、第 2 點的表、第 3 點的清單、測試數字、沒驗的。最後回覆 150 字以內。做完就停。
