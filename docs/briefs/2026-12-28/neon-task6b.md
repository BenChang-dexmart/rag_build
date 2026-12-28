Brief format: C:\data\Dexmart\rag\docs\CODEX_BRIEF.md（用繁體中文回報）

GOAL
N6 的 eval/sys1/arms.py 審查後要補四個小地方。介面不變，其他行為不變。
為什麼：審查者用自己的資料試，找到兩個會讓主機實驗的數字失真的問題（第 1、2 點），和兩個小的（第 3、4 點）。第 1 點有一部分是原派工單寫得不夠清楚，這裡把規則寫死。

FILES
- 只在 C:\data\tmp\dx\sys1\neon6 改 eval/sys1/arms.py 和 eval/sys1/test_arms.py。
- 審查者的探測檔（只讀參考）：C:\data\tmp\dx\neon-base\n6\review\

PM 決定（寫死）
1. tally 從 said 取 JSON 物件的規則改成：
   - 整段（去掉頭尾空白後）能解析成物件，就用整段。
   - 否則，對文字裡每一個左大括號的位置，用 json.JSONDecoder().raw_decode 從那裡解析一個值；後面剩下的文字不管。能解析成物件的都是候選。
   - 候選裡取「結束位置最靠後」的那一個；結束位置相同時取開始位置最靠前的（最外層）。
   - 沒有候選算「讀不出」。
   重現（現在的程式）：extract_json('{"status":"e"} trailing') 回 None，要回 {"status": "e"}。
   還要成立：'{"status":"x","claims":[{"a":1}]} trailing' 要回最外層那個物件，不是裡面的 {"a": 1}；'想法 {"a":1} 然後 {"status":"y"}' 要回 {"status": "y"}。
2. 測試資料的 body 要含非 ASCII 文字（佔位用，例如 "系統文字"、"使用者文字 1"），key 的測試要能抓到「用 ensure_ascii=False 算 key」這種錯。現在把算式改成那樣，10 個測試仍全過。
3. 讀 jsonl 用 split("\n")，不用 splitlines()（後者會在 U+2028 這類字元上切行，回覆裡出現時會當掉）。
4. BASE 是空的（0 列）時，make 報錯停下，不寫輸出。

ACCEPTANCE
1. 四點各先加會失敗的測試，貼出修改前的失敗訊息，再修。
2. 原有 10 個測試照樣通過。
3. arms.py 仍在 200 行內為目標，只用標準函式庫，LF 換行。
4. 第 2 點要示範：把 key 的算式暫時改成 ensure_ascii=False，新測試會失敗（貼訊息），再改回來。

CONSTRAINTS
- 不改介面、不加選項、不動其他檔案；不要 commit、merge、push；不要對任何端點送請求。
- 禁止讀：C:\data\*-sealed、C:\data\tmp\dx\sys1\bank、C:\data\tmp\dx\sys1\headroom、C:\data\Dexmart\rag\gpu_job、任何 login.txt。
- 沒有真的跑過的，不要寫成通過。

DELIVER
在 C:\data\tmp\dx\neon-base\n6\report.md 最後加一節「第二輪」：四點各改了什麼、修改前的失敗訊息、測試數字。最後回覆 150 字以內。做完就停。
