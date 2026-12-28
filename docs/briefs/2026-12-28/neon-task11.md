Brief format: C:\data\Dexmart\rag\docs\CODEX_BRIEF.md（用繁體中文回報）

GOAL
把今天量到最有效的做法做進系統：模型說「手冊裡沒有」時，用同一份說明和段落再問一次，這次讓它先想一下（思考開、強度 low）。預設關閉。
為什麼：12-28 在真主機量 79 題（你在 N9 看過的那批）。現在的做法 55 題只答對 10；說沒有時補問一次，答對 28～30、新答案 44 則錯 0、手冊沒寫的 24 題一題都沒硬答、危險 0（事後分析、舊題；docs/briefs/2026-12-28/arms-spec.md、neon9-report.md）。輸掉的地方都是工程：回覆沒有固定格式，段落編號常寫成文字；思考過程和答案在同一段文字裡。這張單就是把這些工程做好。

FILES
- 只在這個工作副本改：C:\data\tmp\dx\sys1\neon11（分支 sys-neon11，從 master 開）。
- 會動到：look_again.py（主要）、demo/server.py 的 call_llm（只加一個參數）、deploy/config.py（如果開關的值在那裡檢查）、llm1_prompts\ 底下一個新的文字檔、test_look_again.py（加測試）。
- 只讀：demo/server.py 約 940 行（look_again.wanted／run 接在哪）、mvp4.py（answer、SCHEMA、CHAT_SCHEMA、MAX_TOKENS）、deploy/worker.py（DEADLINE 怎麼設）、turn.py。
- 資料：C:\data\tmp\dx\neon-base\n9\cases.jsonl（每題四組的真實回覆；`arms.b1`、`arms.b2` 的 `said` 就是這個做法會收到的原文）。

PM 決定（寫死）
1. 一個位置、一個開關：就用現有的 look_again（server.py 約 940 行那個位置），不另開第三個「再問一次」。`DEXRAG_LOOKAGAIN=think` 是新的問法；`=1` 是舊的問法，行為一個位元都不能變；沒設＝不問。別處檢查這個開關的地方（look_again.on、deploy/config.py）跟著認得 `think`。
2. 新問法送出的請求＝第一次那個請求的 messages 原樣（同一份 system、同一份 user，不重排、不改寫），只差：
   - 沒有固定格式（response_format 不送）；
   - `temperature` 1.0、`top_p` 0.95、`top_k` 20、`seed` 1；
   - `max_tokens` 1500（寫成 look_again.py 裡一個常數）；
   - `chat_template_kwargs` ＝ {"enable_thinking": true, "reasoning_effort": "low"}；
   - system 後面接上 llm1_prompts 裡一個新檔 `thinkagain_append.txt` 的內容（前面加一個換行）。這個檔先放空的：空檔或沒有這個檔＝什麼都不接。要接什麼字由下一次主機量測決定，不在這張單。
3. call_llm 仍然是唯一組請求的地方：加一個參數（例如 `sampling: dict | None`），給了就照上面那樣送；沒給，送出去的 bytes 和現在完全一樣（寫測試釘住）。replay 那條路不動。
4. 讀回覆（寫成 look_again.py 裡一個函式，只做這件事）：
   - 取最後一個 `</think>` 之後的文字；沒有 `</think>` 就用整段。
   - 取 JSON 物件：整段是 JSON 就用；不是，就照你在 arms.py extract_json 的規則（所有 `{` 位置試 raw_decode，取結尾最後的那個物件，同結尾取開頭最早的）。
   - 寬讀只有兩項：claims 裡的 `passage` 是純數字字串（前後可以有空白、可以包一層中括號，例如 "3"、"[3]"）就轉成整數；少了 `answer_type` 不算錯（補上 "concise"；mvp4 不讀這個欄位）。
   - 其餘照第一次請求用的那個固定格式檢查型別與必要欄位（有 compared 的那種也要過）。不合＝讀不出來。
   - 讀不出來、status 是 insufficient、被上限切斷、逾時、例外：第一次的回覆照舊，客人看到的和沒開開關時一樣。
5. 讀出來的答案走和第一次一樣的檢查（mvp4.answer）。新問法**不做**那個「這幾句有沒有回答問題」的短呼叫（confirm）；那是舊問法的，舊問法照舊做。
6. 時間：只在這一題剩下的時間夠的時候才問。常數：這次呼叫最長 90 秒；剩下不到 70 秒就不問（記下 why）。照現有 run() 的算法扣掉留給後面步驟的時間。
7. 紀錄（trace["lookagain"]）：way（"think"）、used、s、why 或 error、模型回的原文（含思考）、寬讀改了什麼（幾個 passage 被轉成整數、有沒有補 answer_type）。
8. 不改畫面、不改說明文字（第一次的）、不改搜尋、不改 mvp4 的檢查。

ACCEPTANCE
1. 先寫會失敗的測試，再寫程式。測試用假的模型（照 test_look_again.py 現有的做法），至少涵蓋：
   a. 開關 `think`、第一次 insufficient → 送出第二個請求，逐欄位核對（messages 與第一次相同、沒有 response_format、六個取樣參數、max_tokens、chat_template_kwargs）。
   b. 回覆的各種樣子：思考＋JSON；passage 是 "3"、" 3 "、"[3]"；少 answer_type；JSON 後面多一句話；只有思考沒有 JSON（被切斷）；status insufficient；passage 是 "abc"；claims 不是陣列；有 compared 的對話題。每一種寫明預期。
   c. 答案裡的數字不在引文裡 → 照 mvp4 原來的檢查被拿掉（不是這張單新寫的檢查）。
   d. 剩下時間不夠 → 不問；模型逾時、丟例外 → 第一次的回覆照舊。
   e. 開關沒設、開關 `1`：送出的請求和結果與修改前一模一樣（現有 test_look_again.py、test_again.py 一個斷言都不改，全部照過；修改前 81 過）。
   f. call_llm 沒給新參數時 payload 的 bytes 不變。
   g. thinkagain_append.txt 是空的、不存在、有內容，三種情況 system 各是什麼。
2. 用真實回覆重放：n9\cases.jsonl 每一題的 `arms.b1.said`、`arms.b2.said`（共 158 則）丟進第 4 點的讀法（固定格式用同一題的 `schema`）。交一張表：讀出 answer 幾則、insufficient 幾則、讀不出來幾則（分成被切斷與格式不合），兩個種子分開。PM 手上有自己算的數字，會拿來對。再列出寬讀改過的則數（passage 轉整數幾則、補 answer_type 幾則）。
3. 跑 test_look_again.py、test_again.py、test_chatwrite.py、test_ownwords.py、test_turn.py、test_followups.py、test_held.py、test_keep.py（PYTHONUTF8=1、DEXRAG_MVP=3）。修改前先在工作副本各跑一次記下數字；修改後不可以有新的失敗。deploy/tests 裡用到 look_again 或 call_llm 的測試也找出來跑，跑不動的（需要 Linux）寫明。
4. 列出這個做法在真主機上要量才知道的事（你做不到的）：例如同時 4 人時多花幾秒、seed 固定時同一題每次是否一樣、和 DEXRAG_CHATWRITE／KEEP／HELD 同開時的行為。

CONSTRAINTS
- 不要改 C:\data\Dexmart\rag 主目錄和其他工作副本；不要 commit、merge、push；不要連 AWS、不要開主機、不對任何模型送請求；不送任何 CAN 訊號。
- 禁止讀：C:\data\*-sealed、C:\data\tmp\dx\sys1\bank、C:\data\tmp\dx\sys1\headroom、C:\data\Dexmart\rag\gpu_job、任何 login.txt。
- 不可以針對題目、型號、某一句話寫任何判斷；不可以把 n9 的題目或答案寫進程式或測試以外的地方（測試裡用你自己編的例子；第 2 點的重放寫成一支放在 n11 資料夾的腳本，不進 repository）。
- 不可以為了通過而修改或刪除既有測試的斷言。發現既有斷言和這張單衝突：列出來交給 PM，不要自己改。
- 資料（手冊文字、註記）有錯是已知的，這張單不修資料。
- 產品程式的改動盡量小：新增的函式放 look_again.py；server.py 只動 call_llm 與（必要時）940 行那一段的一兩行。

DELIVER
寫 C:\data\tmp\dx\neon-base\n11\report.md：改動（檔案與行數）、修改前的失敗訊息、測試數字（前後）、第 2 點的表、第 4 點的清單、沒驗的。最後回覆 150 字以內。做完就停。
