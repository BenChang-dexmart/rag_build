Brief format: C:\data\Dexmart\rag\docs\CODEX_BRIEF.md（用繁體中文回報）

GOAL
寫一個離線小工具：拿「服務實際送給模型的請求」當底，照一份設定檔做出幾種變化版（arm），產生要送的請求檔；主機跑完後，再把各個變化版的回覆數成一張表。
為什麼：會議後可能開一次主機，量「模型說手冊沒有」能不能靠改請求救回來（例如低強度思考、先抄原文再判斷）。12-27 那次實驗的請求是用一次性的腳本做的（think.py），每換一種做法就要重寫。這個工具讓變化版只要寫設定檔。
要不要開主機、量哪幾種，由操作員在會議後決定。這張單只做工具，不跑任何模型。

FILES
- 只在這個工作副本改：C:\data\tmp\dx\sys1\neon6（分支 sys-neon6，起點 master 3a27da5）。
- 新增兩個檔：eval/sys1/arms.py、eval/sys1/test_arms.py。不改任何現有檔案。
- 只讀參考：C:\data\tmp\dx\neon-base\n6\ask.py（主機上送請求的現有程式，看它讀寫的格式）；docs/briefs/2026-12-27/think-again-spec.md（上次實驗的做法）。

PM 決定（介面寫死，不要改）
- arms.py 只用 Python 標準函式庫（主機上也要能跑），不 import 專案裡的任何模組。
- 指令一：python eval/sys1/arms.py make BASE ARMS OUT
  - BASE：jsonl，每列 {"id": 字串, "body": 服務送出的整個請求（OpenAI chat completions 的 body）}。
  - ARMS：json，一個清單，每項 {"name": 字串, "drop": [要拿掉的頂層欄位], "set": {要寫入的頂層欄位}, "schema": 檔案路徑或省略, "system_append": 檔案路徑或省略}。四個動作都可省略；全省略就是原封不動的對照版。
  - 套用順序固定：drop → set → schema → system_append。
  - set：值是物件、而且 body 原本同名欄位也是物件時，只合併一層（例如 chat_template_kwargs）；其他情況直接取代。
  - schema：用檔案裡的 JSON 取代 body["response_format"]["json_schema"]["schema"]。body 沒有 response_format（例如被 drop 掉）就報錯停下，不要默默略過。
  - system_append：把檔案的文字接在 messages[0]["content"] 後面，中間一個換行。messages[0] 的 role 不是 system 就報錯停下。
  - OUT：資料夾，寫 requests.jsonl，每列 {"key", "ids": [id], "arm": name, "body"}，key = sha256(json.dumps(body).encode("utf-8")) 的十六進位。這個格式和算法要和 ask.py 的檢查一致。
  - 同一個 key 出現兩次（兩個變化版做出一模一樣的請求）就報錯停下，寫明是哪兩個 name。name 重複、BASE 的 id 重複也報錯。
  - 不可以改動 BASE 的內容：對照版的 body 要和輸入逐位元相同（json.dumps 結果相同）。
- 指令二：python eval/sys1/arms.py tally OUT [--control NAME]
  - 讀 OUT 裡的 requests.jsonl 和 replies.jsonl（每列 {"key", "said", "s", "finish", "tokens": [prompt, completion]}）。
  - 從 said 取出回覆的 JSON 物件：整段能解析就用整段；不能的話，取「最後一個能解析成物件的片段」（從後往前找開頭的大括號）。都不行算「讀不出」。
  - 每個變化版一列：要問幾則、有回覆幾則、讀不出幾則、各 finish 值的次數、物件裡 "status" 各值的次數（沒有這個欄位算一類）、秒數的中位數和第 95 百分位、completion tokens 的中位數。
  - 有 --control 時再印一張對照表：同一個 id 在對照版和每個變化版的 status 各是什麼，數出每種「對照版 → 變化版」組合的則數。
  - 只數，不評對錯。輸出是 Markdown 表格，印到標準輸出。
- 模型的參數名稱（例如思考強度怎麼寫）不要寫進程式，也不要猜。那是設定檔的內容，由 PM 在主機上查過模型的範本後填。測試裡用到的欄位名稱用明顯是假的名字（例如 "x_fake_option"）。
- 測試資料自己造，內容用佔位文字（例如 "SYSTEM TEXT"、"USER TEXT 1"），不要寫成像客人問題或手冊內容的句子。

ACCEPTANCE
1. 先寫測試再寫程式。test_arms.py 至少涵蓋：四個動作各自的結果與固定順序；set 的一層合併與直接取代；對照版逐位元不變；key 的算法和 ask.py 第 20 行前後的檢查一致（在測試裡用同一個算式重算）；上面每一種報錯；tally 的三種取 JSON 情況（整段、前面有別的文字、讀不出）；--control 對照表的則數。
2. 用 unittest 寫，和 eval/sys1 其他測試同一種跑法：PYTHONUTF8=1 C:\data\Dexmart\rag\.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider eval/sys1/test_arms.py
3. 端到端跑一次給 PM 看：造 3 列 BASE、3 個變化版（對照、drop+set、schema+system_append），make 之後自己造一份 replies.jsonl，再跑 tally --control。把指令和輸出貼進報告。
4. arms.py 以 200 行內為目標，不加設定檔以外的選項。
5. 兩個檔都要是 LF 換行、UTF-8。

CONSTRAINTS
- 不要改 C:\data\Dexmart\rag 主目錄，也不要改其他工作副本。
- 不要 commit、merge、push；不要連 AWS、不要開主機、不要送任何 CAN 訊號；不要對任何模型端點送請求（測試裡也不要開網路連線）。
- 禁止讀：C:\data\*-sealed、C:\data\tmp\dx\sys1\bank、C:\data\tmp\dx\sys1\headroom、C:\data\Dexmart\rag\gpu_job、任何 login.txt。
- 沒有真的跑過的，不要寫成通過。

DELIVER
寫 C:\data\tmp\dx\neon-base\n6\report.md：兩個檔各做了什麼、測試數字、第 3 點的指令和輸出、還有什麼沒驗。最後回覆 200 字以內。做完就停。
