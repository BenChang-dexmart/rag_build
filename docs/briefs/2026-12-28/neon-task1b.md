Brief format: C:\data\Dexmart\rag\docs\CODEX_BRIEF.md（用繁體中文回報）

GOAL
N1 在真主機上驗出一個新問題：客人回答了「您是指 DEV 嗎？」之後，如果模型讀不懂那句話，系統會把同一句反問再問一次，客人再按、再問，永遠繞不出去。修到這件事不可能發生。
原則（寫死）：型號的反問一旦被回答，就交出去了。模型讀出問題就用模型的；模型沒讀出問題，就照 N1 之前的做法交給規則。不可以因為模型沒讀出問題而重問同一個型號反問。

真主機紀錄（2026-12-28 14:4x，候選版 = master＋N1＋N3；整理在 C:\data\tmp\dx\neon-base\n1b\real-replies.jsonl）：
- 待答「Dve過鴨報警是幾福特」、候選 ["DEV"]，客人按「DEV」→ 模型回 {"message_is":"answers the service","other":"same","about":["DEV"],"holds":[],"understood":false,"question":""} → 系統回同一句「手冊裡沒有「Dve」這個型號，您是指 DEV 嗎？」。連按三次、改打「對 是 DEV」、大寫「DVE」都一樣。
- N1 之前（同一天早上，展示版）：同一步走規則，查的是「DEV過鴨報警是幾福特」，回「手冊沒有找到」，可以轉真人。
- 句子其他字是對的（「DVE 過壓報警是幾伏」按 DEV）：模型回 understood true、question「DEV 的過壓報警是幾伏」→ 答 85 VDC。這一條是 N1 要的效果，要保留。
原因（PM 從程式讀出來的，請你先證實再修）：turn.py 的 take() 在 understood = false、有反問在等、other = "same" 時不給 why；回到 _read() 因為沒有 question，走 `server.asked_again(state, engine)`。N1 之前這一步在 _put_in() 就交給規則了，到不了這裡。

FILES
- 只在這個工作副本改：C:\data\tmp\dx\sys1\neon1（分支 sys-neon1，9e2a43f，就是 N1；index 已放好）。
- 可以改：turn.py 的 _read()（必要時 take()）；test_spelling_pick.py（N1 自己加的測試檔）。
- 只讀：demo/server.py（_series_followup、asked_again、resolve_followup_question、followup_handoff）、asked.py、deploy/worker.py（turn.read 回來之後怎麼接規則）。

PM 決定（不要改）
- 判斷「等著的是型號反問」用 N1 已經用的同一個條件（asked.spelling(pending) 有 ask），不要另寫一套。
- 模型沒有讀出問題時，回傳的形狀要和 N1 之前 _put_in() 交給規則時一樣（Read 只帶 note，note 裡有 why），讓 worker 照原路走規則；trace.turn.used 不可以是 True，why 用一句固定的英文，以 "left to the rules: " 開頭。
- 規則那一段（客人選了候選、說不是、答得不清楚各怎麼辦）一行都不改，照 N1 之前的行為。
- 其他種類的反問（問系列、問細節、問一般錯字）在模型讀不懂時照現在的行為，不要動。
- 不加新的模型呼叫、重試、開關或對話狀態欄位。

ACCEPTANCE
1. 先證實原因：用 real-replies.jsonl 第一列的模型回覆（測試裡把模型換成回這段文字的假模型，照 test_spelling_pick.py 現有的做法）重現「回同一句反問」。貼出修改前的結果。
2. 用 real-replies.jsonl 的三個 loop 案例各寫一個會失敗的測試，修好後：不可以回反問；交給規則後查的是把型號換掉的原句（第一列是「DEV過鴨報警是幾福特」）。
3. 兩個 works 案例照樣用模型讀出的問題（N1 的效果不能退）。
4. 反向測試：等著的不是型號反問時，模型 understood = false 的行為和修改前完全一樣（挑兩種現有測試裡已有的反問）。
5. 不變式測試：對 test_spelling_pick.py 裡所有型號反問的案例，不管假模型回什麼（understood false、空的 question、small talk、格式錯、逾時），同一個反問都不會被回第二次，除非規則那一段自己決定再問（那是 N1 之前就有的行為，要列出是哪幾個案例）。
6. 如果 N1 自己的測試裡有斷言「模型讀不懂就再問一次」，可以改，但要逐條列出改了哪一條、原本斷言什麼。
7. 跑 test_turn.py、test_typo.py、test_spelling_pick.py、test_followups.py、test_held.py、test_keep.py（環境變數 PYTHONUTF8=1、DEXRAG_MVP=3）。修改前在 sys-neon1 上是：test_turn 156 過；test_typo＋test_spelling_pick 89 過、3 跳過；另外三個 133 過。除了第 6 點列出的，不可以有新的失敗。
8. 產品程式的改動以 10 行內為目標。

CONSTRAINTS
- 不要改 C:\data\Dexmart\rag 主目錄，也不要改其他工作副本。
- 不要 commit、merge、push；不要連 AWS、不要開主機、不要送任何 CAN 訊號。
- 禁止讀：C:\data\*-sealed、C:\data\tmp\dx\sys1\bank、C:\data\Dexmart\rag\gpu_job、任何 login.txt。
- 不可以為了通過而修改或刪除 test_spelling_pick.py 以外的既有測試。
- 筆電上沒有真的模型：模型讀不讀得懂只能用假模型重放，報告裡寫清楚哪些是重放、哪些沒驗。

DELIVER
寫 C:\data\tmp\dx\neon-base\n1b\report.md：原因有沒有證實、改動、修改前的失敗訊息、測試數字、第 5 點列出的案例、第 6 點改過的斷言、還有什麼沒驗。最後回覆 200 字以內。做完就停。
