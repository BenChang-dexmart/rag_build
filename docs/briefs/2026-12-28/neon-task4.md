Brief format: C:\data\Dexmart\rag\docs\CODEX_BRIEF.md（用繁體中文回報）

這張單只讀、只診斷，不改任何程式、說明文字或測試。

GOAL
客人打一句沒有問號、沒有疑問詞的話，系統把它接到上一題，結果答了客人沒問的事。找出這件事在程式和說明文字裡是怎麼發生的，並提最多兩個通用的改法，交給 PM 決定要不要上主機量。
為什麼：理解追問是操作員排第一的障礙。2026-12-28 操作員在真主機上碰到一次（下面的例子）。
量級（patterns.md）：第 15 場 664 則追問裡，沒有問號又被接到上一題的有 199 則，其中讀對 183、接錯 5、其他讀錯 9。這一類不多，所以改法的重點是不能弄壞那 183 則；找不到這樣的改法，就照實寫「不建議改」。

例子（真主機，C:\data\tmp\dx\neon-base\n4\operator-2026-12-28.jsonl）：
- seq 26：前一題問完過壓報警後，客人只打型號「OMS2E」→ 讀成「OMS2E 過壓報警是幾伏特」，答 63 VDC（對）。
- seq 28：客人接著打「OMS2E 是走 CAN」→ trace.turn：message_is = "says what is or will be done to the machine"、other = "same"、holds = [{"said":"是走 CAN","from":6}]；question_asked =「OMS2E 驅動器在使用 CAN 通訊時，過壓報警電壓是多少伏特？」→ 又答一次 63 VDC。flow.reason 寫明這句是陳述、過壓的回答不相關，next 仍是 finish。
- seq 30：「OMS2E 是走 CAN嗎?」→ route_kind = desk_confirmed，4 ms 答「OMS2E 是 EtherCAT，不是 CAN」（對）。
注意：seq 28 這句有兩種合理的意思：(甲) 客人在確認一件事對不對；(乙) 客人在說自己的機器怎麼接。照 (乙) 讀，把「走 CAN」放進 holds 是說明文字第 4 點要的。所以問題不只是「模型讀錯」，也包括：客人說的事和公司已確認的事實相反時，系統沒有說。兩種都要診斷。

FILES
- 讀程式用的工作副本：C:\data\tmp\dx\sys1\neon4（分支 sys-neon4，起點 master 91c54e6；展示版 6f4875d 之後這幾個檔沒有變）。不要在裡面改任何檔案。沒有放 index。
- 要讀：llm1_prompts/flow/turn_system.txt（模型讀對話的說明）、turn.py（KINDS、READING、_read、_put_in、take）、desk.py（DOES、confirmed、ASK_COMM）、asked.py、demo/server.py（一句話進來後的順序）、confirmed_facts.json、test_turn.py（現有的例句）。
- 資料：C:\data\tmp\dx\neon-base\n4\operator-2026-12-28.jsonl（操作員 39 列）、C:\data\tmp\dx\neon-base\n4\patterns.md（第 15 場的數量與句型，PM 整理，只有數字和句型，沒有句子）。
- 現有的量測工具（只讀，了解它能量什麼）：eval/sys1/turn_replay.py。

PM 決定（不要改、不要提）
- 不改也不提這幾類做法：在 desk.py 的正規表示式補「沒有嗎」的寫法（一句補一條規則）；新增模型呼叫、重試、執行緒或新的對話狀態欄位；預先寫好客人的問題或答案；刪掉 flow 或 asked.py 的規則（那是 N5）。
- 改法只能落在：turn_system.txt 的文字，以及和它綁在一起的 turn.py KINDS／READING。
- "says what is or will be done to the machine" 這一類是安全用的（客人說要對機器做什麼，就去查手冊對這個動作怎麼說）。任何改法都不可以讓真的動作宣告（例如客人說要拔線、要調高電壓）少被讀成這一類。
- 改法裡不可以出現任何型號、數字、零件名，或例子與紀錄裡的句子。
- 過關線由 PM 訂，你不要訂。

ACCEPTANCE
1. 走一遍 seq 28：這句話進來後依序經過哪些規則和函式（檔案、函式、行號），每一個為什麼沒有接手；模型拿到什麼（說明文字、對話、型號清單）；message_is、other、holds 三個決定各自怎麼變成 question_asked；flow 判了不相關之後，程式在哪一行仍然放行，flow 這一步實際管哪些事。
2. 指出 turn_system.txt 裡哪幾句會把「沒有問號的陳述」推向 other = "same"、推向 DOES、推向 holds。逐句引用原文和行號。
3. 對 (甲)(乙) 兩種意思各回答：照現在的說明文字，模型應該輸出什麼？系統在哪裡有機會發現「客人說的和 confirmed_facts.json 或手冊相反」？現在有沒有任何一步會做這件事（檔案、行號）？
4. 對 patterns.md 的每一種句型，說明它是不是同一個原因；不是的話原因在哪。
5. 最多兩個改法。每個寫：要換掉的原文和換上的全文（整段，不是描述）；為什麼對沒看過的句子也成立；對下面三種句子各會怎樣：真的動作宣告、真的延續（只打一個型號、只打一個名詞）、確認事實的陳述；可能弄壞什麼，特別是 patterns.md 裡現在讀對的 183 則。改法只寫在報告裡，不要動檔案。「不建議改」也是可以交的答案，要寫理由。
6. 怎麼量：eval/sys1/turn_replay.py 能不能量這個改法，需要什麼輸入；筆電上不開模型能驗到哪裡、驗不到哪裡。
7. 每個判斷標【事實】（附檔案行號或紀錄的 seq）或【推測】。

CONSTRAINTS
- 不要改 C:\data\Dexmart\rag 主目錄，也不要改任何工作副本；唯一可以寫的地方是 C:\data\tmp\dx\neon-base\n4\。
- 可以在筆電上跑不需要模型、不需要 index 的小探測（環境變數 PYTHONUTF8=1、DEXRAG_MVP=3，Python 用 C:\data\Dexmart\rag\.venv\Scripts\python.exe），探測檔放 C:\data\tmp\dx\neon-base\n4\probe\。某個函式要 index 或模型就不要跑，改用讀程式。
- 禁止讀：C:\data\*-sealed、C:\data\tmp\dx\sys1\bank、C:\data\Dexmart\rag\gpu_job（裡面的主機紀錄含保留題）、任何 login.txt。
- 不要自己寫測試句去評分，不要訂過關線。
- 不要 commit、merge、push；不要連 AWS、不要開主機、不要送任何 CAN 訊號。
- 沒有真的查過或跑過的，不要寫成事實。

DELIVER
寫 C:\data\tmp\dx\neon-base\n4\report.md：第 1 到 6 點的結果，最後一段「還有什麼沒驗」。全文 1,500 字以內（不含引用的原文）。最後回覆 200 字以內。做完就停。
