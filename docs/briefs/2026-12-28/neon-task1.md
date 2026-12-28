Brief format: C:\data\Dexmart\rag\docs\CODEX_BRIEF.md（用繁體中文回報）

GOAL
客人打錯型號（例：「Dve過鴨報警是幾福特」），系統反問「您是指 DEV 嗎？」，客人按 DEV 之後，這句話要交給模型理解（turn._read），不可以再被當成「系列反問」而跳過。只修這一件事。
為什麼：demo/server.py 的 _series_followup 只看候選裡有沒有系列名。DEV 和 BVP 剛好也是系列名，所以錯字反問被誤判成系列反問，turn.py 的 _put_in 回「left to the rules: a series is chosen」。

FILES
- 只在這個工作副本改：C:\data\tmp\dx\sys1\neon1（分支 sys-neon1，起點 9e97c6c）。
- 可以改：demo/server.py（_series_followup）、turn.py（_put_in）、新測試檔 test_spelling_pick.py。
- 只讀：asked.py（spelling、corrected、chosen）、deploy/app.py（state_ok）、desk.py、test_turn.py、test_typo.py。
- 真實紀錄：C:\data\Dexmart\rag\gpu_job\sys1\demo\records-20261228-094234\var\lib\dexmart-rag\logs\req-2026-12-28.jsonl 的 seq 20、22。

PM 決定（不要改）
- 不要在 state 加新欄位（例如 kind）。deploy/app.py 的 state_ok 只收 pending、candidates、inferred、last，多一個欄位就會被拒收。請用現有內容判斷：等待中的問題本身是不是錯字反問（asked.spelling 已經能判斷；要先設環境變數 DEXRAG_MVP=3，沒設會認不出錯字，新測試檔照 test_turn.py 第 19 行寫）。
- 不動 KINDS、READING、READING_SEARCH、mvp4 的格式、flow、asked.py 的規則。那些要另外量測。
- 不加新開關、不加針對單一題目的規則、不加新的模型呼叫種類。

ACCEPTANCE
1. 先寫會失敗的測試，貼出修改前的失敗訊息，再修。
2. test_spelling_pick.py 至少涵蓋：
   a. DEV 和 BVP 的錯字反問，客人按型號、或回「對」「是」：_put_in 回 None，也就是交給模型。
   b. 真正的系列反問（候選是 DEV、M0X、BVP、OMSX，等待中的問題沒有打錯型號）：行為和現在完全相同。
   c. 模型失敗或說看不懂時：退回現在的規則，得到的問題和修改前相同，不可以丟題或出錯。
   d. 按「都不是」：行為和現在相同。
3. 在工作副本裡跑下面三組，可以同時跑；和修改前比，不可以有新的失敗：
   C:\data\Dexmart\rag\.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider test_turn.py
   C:\data\Dexmart\rag\.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider test_typo.py
   C:\data\Dexmart\rag\.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider test_followups.py test_held.py test_keep.py test_spelling_pick.py
   修改前的結果在 C:\data\tmp\dx\neon1-base\。先設環境變數 PYTHONUTF8=1。基準：test_turn 156 過；test_typo 45 過、3 跳過；test_followups＋test_held＋test_keep 133 過；失敗都是 0。
4. 產品程式的改動以 15 行內為目標；超過要說明原因。

CONSTRAINTS
- 不要改 C:\data\Dexmart\rag 主目錄，也不要改其他工作副本。
- 不要 commit、merge、push；改動留在工作副本，由 Claude 審。
- 不要連 AWS、不要開主機、不要送任何 CAN 訊號。
- 禁止讀：C:\data\*-sealed、C:\data\tmp\dx\sys1\bank、任何 login.txt。
- 不可以為了通過而修改或刪除既有測試。如果既有測試和這個目標衝突，停下來回報。
- 沒有真的跑過的，不要寫成通過。

DELIVER
寫 C:\data\tmp\dx\neon1-base\report.md：改了哪幾行與原因、修改前後的測試數字、還有什麼沒驗。最後回覆 200 字以內。
做完就停，不要接著做別的項目。
