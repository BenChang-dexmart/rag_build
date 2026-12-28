Brief format: C:\data\Dexmart\rag\docs\CODEX_BRIEF.md（用繁體中文回報）

GOAL
查不到答案、系統想反問「您是指「X」嗎？」時，如果客人打的那個詞本來就是我們自己的詞彙表認得的正確用語，就不可以當成錯字反問。
為什麼：第 15 場真主機（n15-b10#1）客人問「鮑率」，系統反問「您是指「效率」嗎？」。鮑率在 terminology.json 的 baud_rate 裡，是對的詞，只是手冊沒印這兩個字；效率手冊有印，所以 demo/server.py 的 mistyped() 放行了。

重現（工作副本裡，環境變數 PYTHONUTF8=1、DEXRAG_MVP=3）：
  import json, retrieve; from demo import server
  server.mistyped("DEV 的鮑率怎麼設", json.dumps({"words":[{"typed":"鮑率","means":"效率"}]}), retrieve.load_chunks())
  現在回 ('鮑率', '效率')；修好後要回 None。

FILES
- 只在這個工作副本改：C:\data\tmp\dx\sys1\neon3（分支 sys-neon3，起點 9e97c6c；index 已放好）。
- 可以改：demo/server.py 的 mistyped()；測試加在現有涵蓋 mistyped／ask_word 的測試檔（清單在 C:\data\tmp\dx\neon-base\n3\files.txt）。
- 只讀：asked.py（_manual_words，裡面的 known 就是「客人會用的詞＋技術詞」）、terminology.json、typo.json、llm1_prompts/flow/words_system.txt。

PM 決定（不要改）
- 用現有的 asked._manual_words().known 判斷，不新增詞表、不改 terminology.json 和 typo.json、不寫針對「鮑率」的規則。
- 不改 words_system.txt（給模型的說明文字要上主機量過才能改）。
- 不加新開關、不加新的模型呼叫。

ACCEPTANCE
1. 先寫會失敗的測試（用上面真實的那一對），貼出修改前的失敗訊息，再修。
2. 加一個反向測試：真的錯字（現有測試裡已有的例子）仍然會被反問。
3. 清點現有測試裡所有「應該被反問」的例子，客人打的詞有幾個落在 known 裡。應該是 0；如果不是 0，不要改測試，停下來把清單回報給 PM。
4. 跑 C:\data\tmp\dx\neon-base\n3\files.txt 列的測試檔，和修改前（同資料夾 base.txt：265 過、3 跳過、失敗 0）比，不可以有新的失敗。
5. 量 _manual_words() 第一次呼叫在筆電上花幾秒，並查服務啟動時有沒有先載入它（檔案與行號）；只回報，不改。
6. 只讀診斷（不改程式）：修好之後這題會變成「手冊沒有找到」。請查「鮑率」這個詞在檢索時有沒有被換成手冊的說法（通訊速度、Baud rate），指出檔案與行號，並說明這題為什麼查不到。標明【事實】或【推測】。
7. 產品程式的改動以 5 行內為目標。

CONSTRAINTS
- 不要改 C:\data\Dexmart\rag 主目錄，也不要改其他工作副本。
- 不要 commit、merge、push；不要連 AWS、不要開主機、不要送任何 CAN 訊號。
- 禁止讀：C:\data\*-sealed、C:\data\tmp\dx\sys1\bank、任何 login.txt。
- 不可以為了通過而修改或刪除既有測試。
- 沒有真的跑過的，不要寫成通過。

DELIVER
寫 C:\data\tmp\dx\neon-base\n3\report.md：改動、測試數字、第 3、5、6 點的結果、還有什麼沒驗。最後回覆 200 字以內。做完就停。
