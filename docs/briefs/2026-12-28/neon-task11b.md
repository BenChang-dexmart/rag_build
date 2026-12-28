Brief format: C:\data\Dexmart\rag\docs\CODEX_BRIEF.md（用繁體中文回報）

GOAL
N11 的補修。獨立審查判定未過，原因一項（是 PM 的單子寫錯，不是你做錯）：模型思考到一半被字數上限切斷時，回覆裡沒有 </think>，程式照單子第 4 點「沒有 </think> 就用整段」去找 JSON，會把思考裡寫到一半的草稿當成答案交給客人。
審查者重現：第二次回覆是「Okay… maybe I answer like {一份格式完整的答案} but wait, passage 1 is another model, so actually I should say insuff」（被切斷）→ status answer、used True。真實資料裡 158 則有 43 則是這種被切斷、沒有 </think> 的回覆，其中 1 則（c186 b2）被撿起草稿片段，只是剛好格式不合才沒用上。

FILES
- 只在原來的工作副本改：C:\data\tmp\dx\sys1\neon11（接著你 N11 的改動，不要重來）。
- 會動到：demo/server.py 的 call_llm（只有帶 sampling 的那條路）、look_again.py、test_look_again.py。

PM 決定（寫死）
1. 「有沒有被切斷」用模型伺服器回的事實判斷，不從文字猜：call_llm 在帶 sampling 的那條路讀回應的 choices[0].finish_reason；不是 "stop" 就丟一個例外（在 look_again.py 定義一個自己的例外類別，名字寫明是被切斷）。沒帶 sampling 的路一個位元都不變（回傳值、例外、payload）。
2. _run_think 接到這個例外：第一次的回覆照舊，trace 記 why "cut"（不是 error）。
3. 讀法不變的部分：有 </think> 就只讀它之後的；沒有 </think> 而且伺服器說是正常結束（stop）才讀整段（伺服器有開 reasoning parser 時就是這種）。
4. 新問法只用在量過的兩種格式：第一次請求的格式是 mvp4.SCHEMA 或 mvp4.CHAT_SCHEMA 才問；其他（by_case 的 CASES_SCHEMA、rownum 的 fact_schema）不問，trace 記 why "form"。理由：那兩條路沒量過，而且 CASES_SCHEMA 有第三種 status（cases），現在的程式會把它丟掉。
5. replay 那條路（self.replay）不動。

ACCEPTANCE
1. 先寫會失敗的測試：
   a. 審查者那個例子：被切斷（finish_reason "length"）、思考裡有一份格式完整的答案草稿 → 第一次的回覆照舊、used False、why "cut"。用假的 urlopen 回應測到 call_llm 這一層，不要只測解析函式。
   b. finish_reason "stop"、沒有 </think>、內容就是 JSON → 照常讀。
   c. finish_reason "stop"、有 </think>、思考裡有草稿、後面是另一份 JSON → 用後面那份。
   d. 回應裡沒有 finish_reason 欄位 → 當成不是 stop（不讀）。
   e. by_case 與 rownum 的格式 → 不送第二個請求、why "form"。
   f. 「too long」那個剩餘字數檢查（N11 沒有測到）。
   g. 沒帶 sampling 的 call_llm：回應的 finish_reason 是 "length" 時行為和修改前一樣（回傳 content）。
2. 用 n9\cases.jsonl 的 158 則重放一次（這次把每則的 `finish` 一起餵進去）：answer／insufficient／被切斷 的則數要和 N11 報告相同（b1 28／27／24、b2 29／26／24），而且被切斷的 48 則全部記成 cut、沒有一則走到找 JSON 那一步。
3. 重跑 N11 的 8 個測試檔，不可以有新的失敗（N11 是 454 過）。既有斷言（含你 N11 寫的）需要改的，列出來說明為什麼。

CONSTRAINTS
- 不要改 C:\data\Dexmart\rag 主目錄和其他工作副本；不要 commit、merge、push；不要連 AWS、不要開主機、不對任何模型送請求；不送任何 CAN 訊號。
- 禁止讀：C:\data\*-sealed、C:\data\tmp\dx\sys1\bank、C:\data\tmp\dx\sys1\headroom、C:\data\Dexmart\rag\gpu_job、任何 login.txt。
- 不加重試、不加第二次呼叫、不從文字內容猜是否被切斷。改動盡量小。

DELIVER
在 C:\data\tmp\dx\neon-base\n11\report.md 後面加一段「第二輪（N11b）」：改動、修改前的失敗訊息、測試數字、第 2 點的表、沒驗的。最後回覆 150 字以內。做完就停。
