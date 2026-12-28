Brief format: C:\data\Dexmart\rag\docs\CODEX_BRIEF.md（用繁體中文回報）

這張單只讀、只清點，不改任何程式、說明文字或測試。

GOAL
交一張清點表：一句客人的話從進來到開始查手冊之前，會經過哪些規則和函式；開著展示版的開關時，哪些還會被走到、哪些走不到。會議後要精簡這段流程（先減再加），這張表是依據。
為什麼：理解的工作分散在很多條規則和多個入口（N1、N4 都是在入口之間掉球）。要合併之前，先要知道每一條現在還有沒有在用。

FILES
- 讀程式用的工作副本：C:\data\tmp\dx\sys1\neon5（分支 sys-neon5，起點 master 3a27da5）。不要在裡面改任何檔案。沒有放 index。
- 範圍（只清點「理解」這一段，不含檢索、作答、核對）：deploy/app.py（handle_t48、front_door）、door.py、desk.py（front、confirmed 和它們用到的判斷）、asked.py、turn.py、demo/server.py 裡在作答之前執行的部分（_series_followup、ask_word、mistyped 等）、deploy/worker.py 的 run_request 到呼叫作答為止、flow.py（control、ask）。
- 開關：展示版開的 14 個在 docs/demo/show-switches.txt。
- 資料：C:\data\tmp\dx\neon-base\n5\counts.md（第 15 場 1,025 個請求裡，各 route_kind、outcome、flow.next、trace 欄位出現幾次；PM 整理，沒有句子）。

PM 決定（不要改、不要提）
- 不提改法、不提新設計、不寫合併方案。這張單只回答「現在是什麼」。
- 「能不能刪」只能填三種：【走不到】（附證據：哪個開關或哪個條件擋住）、【走得到】、【看不出來】（寫缺什麼證據）。不要填「建議刪」。
- 次數只能來自 counts.md 或程式本身；counts.md 沒有的欄位就寫「紀錄看不出來」，不要估。

ACCEPTANCE
1. 表一「順序」：一句話進來後依序經過的每一步（檔案、函式、行號），每一步在什麼條件下自己回覆、什麼條件下交給下一步。分兩種情況各寫一次：新對話的第一句、有前文的追問。
2. 表二「規則清點」：範圍內每一個做判斷的函式或正規表示式一列。欄位：檔案與行號、它判斷什麼（一句話）、誰呼叫它、被哪個開關擋住（沒有就寫無）、開著展示版 14 個開關時走不走得到、紀錄裡哪個欄位能看出它動過、counts.md 的次數、能不能刪（上面三種之一）。
3. 表三「開關」：程式裡所有 DEXRAG_ 開頭的環境變數（先用搜尋數出總數）。欄位：名稱、展示版開或關、讀它的地方（檔案與行號）、關著時被跳過的程式大約幾行。只列事實。
4. 表四「同一件事有兩個地方在判斷」：例如「這句是不是追問」「這句有沒有打錯字」「客人指的是哪個型號」。每件事列出所有做這個判斷的地方（檔案、行號），以及它們的先後。
5. 每一列標【事實】（附行號）或【推測】。走不走得到如果是靠讀程式推出來的，寫明推論的那一行。
6. 可以用現有的測試來確認某一條規則走得到（跑 test_turn.py、test_typo.py、test_followups.py 之類不需要 index 的），但不要新增或修改測試。

CONSTRAINTS
- 不要改 C:\data\Dexmart\rag 主目錄，也不要改任何工作副本；唯一可以寫的地方是 C:\data\tmp\dx\neon-base\n5\。
- 小探測放 C:\data\tmp\dx\neon-base\n5\probe\（環境變數 PYTHONUTF8=1、DEXRAG_MVP=3，Python 用 C:\data\Dexmart\rag\.venv\Scripts\python.exe）。要 index 或模型的就不要跑。
- 禁止讀：C:\data\*-sealed、C:\data\tmp\dx\sys1\bank、C:\data\Dexmart\rag\gpu_job、任何 login.txt。
- 不要 commit、merge、push；不要連 AWS、不要開主機、不要送任何 CAN 訊號。
- 沒有真的查過或跑過的，不要寫成事實。

DELIVER
寫 C:\data\tmp\dx\neon-base\n5\report.md：四張表，最後一段「還有什麼沒查」。表格可以長，表格以外的文字 800 字以內。最後回覆 200 字以內。做完就停。
