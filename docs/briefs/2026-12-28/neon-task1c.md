Brief format: C:\data\Dexmart\rag\docs\CODEX_BRIEF.md（用繁體中文回報）

GOAL
N1b 的那一行條件管得太寬，縮回到它該管的範圍：只有「等著的是型號反問」時，客人給了型號才算已經回答。
為什麼：審查者找到、PM 重現的情形（探測檔 C:\data\tmp\dx\neon-base\n1b\review\test_probe_n1b.py 的 test_probe_detail_site）：細節反問在等（先問「DEV 有點問題」，系統反問細節），客人回「DEV 那台我等一下看」或「我去看一下 DEV 的標籤」，模型兩次都回 understood = false、other = "same"。
- N1b 之前：同一個細節反問再問一次，下一則轉真人（engineer）。
- N1b 之後：訊息裡有型號，所以不算「還沒回答」，交給規則；規則把這句當成新問題，pending 被換成這句話、計數歸零，連回三次都是細節反問，永遠不轉真人，原本的問題也丟了。
對型號反問來說，客人說出型號就是回答；對細節反問來說不是。N1b 用「訊息裡有沒有型號」代替「有沒有回答這個反問」，只對前者成立。

FILES
- 只在 C:\data\tmp\dx\sys1\neon1 改（分支 sys-neon1，N1b 的改動還沒提交，接著改）。
- 可以改：turn.py take() 的那一行；test_spelling_pick.py。
- 只讀：demo/server.py 的 _series_followup（N1 在那裡已經用 asked.spelling(pending) 的 ask 判斷「等著的是型號反問」）、desk.py 的 asks_detail／asks_word／asks_made。

PM 決定（寫死）
- 條件改成：等著的是型號反問，而且這一則訊息給了型號（names.now 不為空），才不保留反問。其他種類的反問（細節、一般錯字）在等時，行為回到 N1b 之前。
- 「等著的是型號反問」用和 _series_followup 同一個判斷（asked.spelling(state 的 pending) 有 ask）。如果要寫成小函式，只寫一個、兩邊共用，不要兩份。
- 型號反問那幾個案例（N1b 修好的）一個都不能退。
- 不加開關、欄位、模型呼叫。

ACCEPTANCE
1. 先加會失敗的測試（照探測檔的做法，走到轉真人為止）：細節反問在等，客人回「DEV 那台我等一下看」「我去看一下 DEV 的標籤」，假模型兩次都回 understood = false、other = "same"；結果要和 N1b 之前一樣（再問一次同一個細節反問，下一則轉 engineer，pending 不被換掉）。貼出修改前的失敗訊息。
2. 一般錯字反問（asks_word）在等時同樣的訊息：行為和 N1b 之前一樣。
3. N1b 的測試全部照樣通過（三個 loop、兩個 works、第二次讀懂、不變式 56 案例）。
4. 型號反問在等、客人回「DEV 那台我等一下看」（有型號、但不像在回答）：寫出修改後的行為是什麼（審查者量到的是改查「DEV 那台我等一下看 繞線溫度上限是多少」），只記錄，不用改。
5. 跑六個測試檔（PYTHONUTF8=1、DEXRAG_MVP=3）：test_turn.py、test_typo.py、test_spelling_pick.py、test_followups.py、test_held.py、test_keep.py。N1b 之後是 444 過、3 跳過；不可以有新的失敗。
6. 產品程式的改動以 3 行內為目標（不含共用的小函式）。

CONSTRAINTS
- 不要改 C:\data\Dexmart\rag 主目錄，也不要改其他工作副本；不要 commit、merge、push；不要連 AWS、不要開主機、不要送任何 CAN 訊號。
- 禁止讀：C:\data\*-sealed、C:\data\tmp\dx\sys1\bank、C:\data\Dexmart\rag\gpu_job、任何 login.txt。
- 不可以為了通過而修改或刪除 test_spelling_pick.py 以外的既有測試。
- 都是假模型重放，報告裡寫清楚。

DELIVER
在 C:\data\tmp\dx\neon-base\n1b\report.md 最後加一節「第三輪（N1c）」：改動、修改前的失敗訊息、測試數字、第 4 點的行為。最後回覆 150 字以內。做完就停。
