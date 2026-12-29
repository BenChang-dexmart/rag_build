Brief format: C:\data\Dexmart\rag\docs\CODEX_BRIEF.md（用繁體中文回報）

# N21 只刪不加：把量過、決定不用的東西拿掉（小單，一個 worker 就夠）

GOAL
候選版 `sys-cand20`（`d47f89f`）12-28 深夜上過真主機。規則是開機前寫死的（`docs/briefs/2026-12-28/cand20-host.md`），照規則有五樣東西不採用。留著只會讓下一個人以為它們還是選項，也讓 83 個 `DEXRAG_*` 開關更難看懂。這張單只做刪除，不加任何新行為、新開關、新說明文字。

不採用的五樣與原因（都是量出來的，不是意見）：
1. `DEXRAG_THINK_APPEND` 與它的兩個文字檔（`llm1_prompts/flow/thinkagain_append.txt`、`thinkagain_concise.txt`）：加了之後，手冊沒寫的題會被硬答。8 組裡 7 組各硬答 1～2 題，評過的全錯，4 個危險；同一批題不加這段文字時一題都沒硬答。
2. `DEXRAG_OFF_ALIGN` 與 `mvp4_prompts/off_align.txt`：只多對 4 題，卻讓原本對的 2 題變錯、1 個預設值答錯，還比對照組慢（95 % 34 秒對 25 秒）。
3. `DEXRAG_THINK_MAX_TOKENS`：2000 沒有比 1500 好，還更慢（95 % 77 秒對 61～64 秒）。
4. `DEXRAG_THINK_TEMP`：0.6 沒有讓兩次結果更一致。
5. `DEXRAG_THINK_EFFORT`：medium 的 95 % 是 77～91 秒，過不了 60 秒線。

留下來的是「補問」本身（`DEXRAG_LOOKAGAIN=think`，1500 字上限、溫度 1.0、低強度思考、不接任何附加文字）。它在真服務 11 題答出 10 題、全對，之後要用新題再考。所以這張單改完之後，`DEXRAG_LOOKAGAIN=think` 送出去的請求必須和現在「另外四個開關都不設」時一個位元組都不差。

FILES
- 工作副本：`C:\data\tmp\dx\sys1\neon21`（分支 `sys-neon21`，起點 `d47f89f`，索引已接好）。只在這裡改。
- 會動到的地方（我 grep 到的，你自己再確認一次有沒有漏）：`look_again.py`（28～80 行的參數讀取、289～309 行的附加文字）、`mvp4.py`（169～171、608～609 行）、`deploy/config.py` 的 `ENGINE_ENV_ABSENT`（31～32 行）、`test_look_again.py`、兩個資料夾裡的三個文字檔。
- `docs/briefs/` 底下的舊報告是紀錄，不要改。
- 報告寫到 `C:\data\tmp\dx\neon-base\n21\report.md`。

要達到的事
1. 五個開關名和三個文字檔在程式、測試、設定裡都找不到（`docs/briefs/` 除外）。
2. 三個思考參數變成固定值，就是現在的預設（`look_again.py` 第 28～33 行），不再讀環境變數。
3. 只測被刪功能的測試跟著刪；測補問本身的測試留著，而且不可以因為這次刪除而變弱。刪掉哪幾個、為什麼，報告裡列出來。
4. 一份只讀的清單（不改程式）：現在剩下的每一個 `DEXRAG_*` 開關各一列——預設值、展示版有沒有開（`docs/demo/show-switches.txt`）、文件裡最後一次的決定（採用／不採用／還沒量，附檔名與行號）、你的建議（變成唯一做法並刪掉關閉時的分支／整個刪掉／繼續當開關）。這是下一張單的依據，這張單不要動它們。N5 的清點在 `C:\data\tmp\dx\neon-base\n5\`，可以拿來接著做。

底線
- 只刪。不重構、不改名、不順手整理別的地方。
- 所有開關都不設時，以及只設展示版 14 個開關時，送給模型的請求和結果與 `d47f89f` 相同。
- 不 commit、不 push、不問任何模型、不開主機。
- 禁讀：`C:\data\*-sealed`、`C:\data\tmp\dx\sys1\bank`、`C:\data\tmp\dx\sys1\headroom`、`C:\data\Dexmart\rag\gpu_job`、任何 `login.txt`。
- 做不到或不確定的寫出來，不要用聽起來合理的話帶過。

ACCEPTANCE
- 動手前先寫一個測試：在 `d47f89f` 上記下 `DEXRAG_LOOKAGAIN=think`（其餘四個不設）時補問送出的請求內容，改完之後逐位元組相同。這個測試要在「有人把附加文字接回去」時失敗。
- 改之前、改之後各跑一次同一批測試並列出數字：`test_look_again.py test_again.py test_show_line.py test_turn_v2.py test_turn.py test_typo.py test_spelling_pick.py`，以及 `test_mvp4.py test_detail.py test_followups.py test_held.py test_keep.py test_desk.py test_door.py`。
  指令：在工作副本裡 `PYTHONUTF8=1 DEXRAG_MVP=3 C:\data\Dexmart\rag\.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider <檔名>`。
- 五個名字的 grep 結果是 0（列出你用的指令）。

DELIVER
`C:\data\tmp\dx\neon-base\n21\report.md`：刪了什麼（檔名與行數）、測試前後數字、刪掉的測試清單、沒驗的；開關清單另存 `switches.md`。最後回覆 150 字以內。做完就停。
