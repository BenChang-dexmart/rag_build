Brief format: C:\data\Dexmart\rag\docs\CODEX_BRIEF.md（用繁體中文回報）

GOAL
讓服務放著跑不用人顧：啟動失敗會自己再起來、網頁服務重啟後正在用的人不會被登出、安裝不會漏更新檔案。另有兩個測試本身的問題。（12-24 盤點的 P1～P5；原始描述在 docs/briefs/2026-12-24/triage/triage.json。）

FILES
- 只在這個工作副本改：C:\data\tmp\dx\sys1\neon12b（分支 sys-neon12b，從 master 開）。
- 會動到：deploy/worker.py、deploy/auth.py、deploy/install/install.sh、deploy/install/t48/*.service（只在需要時）、deploy/tests/files_t48.py、deploy/tests/test_os_users.py、新增或既有的測試檔。
- 只讀：deploy/app.py（網頁端怎麼看 worker 的狀態）、deploy/tests/helpers.py。

五項與 PM 決定（寫死）
P1 worker 啟動時載入失敗一次，就永遠停在「準備中」；systemd 的 Restart=on-failure 沒有作用，因為行程沒有結束（deploy/worker.py 的 start() 只把 state 設成 error，main() 照樣 serve()）。
  - 先查清楚再改：為什麼當初失敗了還繼續 serve（看 git log、註解、測試）；state 是 refused（設定被拒，重啟也沒用）和 error（載入失敗，重啟可能會好）要分開。
  - 決定：只有 error 這一種，行程記下錯誤類別後以非 0 結束，讓 systemd 依現有的 Restart=on-failure、RestartSec=5 重啟；refused 的行為不變。worker 不在的那幾秒，網頁端給客人看到的訊息必須和現在「準備中」一樣（不可以變成 500 或連線錯誤的原文）：查 deploy/app.py 現在連不上 worker 時回什麼，不一樣就列出來交給 PM，不要自己加重試。
P2 網頁服務重啟後，8 小時前登入的人全部被登出，剛剛還在用也一樣（deploy/auth.py：last 只更新在記憶體，_save_sessions 只在登入、登出、過期時寫檔）。
  - 決定：在原本更新 last 的那個地方，距離這個 session 上次寫檔超過 60 秒就寫一次（用現有的 _save_sessions）。不加執行緒或計時器。60 寫成常數。
P3 安裝用「大小＋修改時間」判斷要不要覆蓋（deploy/install/install.sh 的 rsync -a --delete），同一秒、同大小的檔會漏更新。
  - 決定：那一行加 --checksum。其他 rsync 行逐一列出，說明要不要一起加（只列，不改）。
P4 deploy/tests/test_os_users.py 拿安裝好的服務檔比 deploy/install/*.service，但 t48 裝的是 deploy/install/t48/ 裡同名的檔。
  - 決定：測試改成比「這種後端實際安裝的那一份」（install.sh 怎麼選的，測試就怎麼選）。這個測試在這台跑不了：照讀程式改，寫明未跑。
P5 deploy/tests/files_t48.py 的路徑過濾用斜線比對，在 Windows 收不到檔。
  - 決定：用 pathlib 的相對路徑比對（as_posix），Linux 上的結果不可以變。

ACCEPTANCE
1. 每一項：重現或讀程式確認還在 → 失敗的測試 → 修改 → 通過。
2. P1 的測試不用真的 socket：把 start() 失敗（一般例外）與被拒（SystemExit）兩種情況下 main() 的結束碼與有沒有進 serve 釘住。列出既有測試裡期待「失敗後仍然 serve」的斷言（有的話不要改，交給 PM）。
3. P2 的測試用假的時間：60 秒內連續 10 個請求只寫 1 次檔；隔 61 秒再一個請求會寫；重新載入後 last 是最近寫的那個值；登入、登出、過期的寫檔行為不變。
4. P3：bash -n 過；一個測試釘住那一行有 --checksum。
5. P5：在這台跑給 PM 看（修改前收到 0 個檔、修改後收到幾個）。
6. 修改前先跑 deploy/tests 裡在這台跑得動的測試檔，逐檔記下數字（哪些檔整個跑不了也列出來）；修改後不可以有新的失敗。列出要在主機（Linux）上跑的測試。

CONSTRAINTS
- 不要改 C:\data\Dexmart\rag 主目錄和其他工作副本；不要 commit、merge、push；不要連 AWS、不要開主機、不對任何模型送請求；不送任何 CAN 訊號。
- 禁止讀：C:\data\*-sealed、C:\data\tmp\dx\sys1\bank、C:\data\tmp\dx\sys1\headroom、C:\data\Dexmart\rag\gpu_job、任何 login.txt。
- 每一項先在目前的程式上重現（行號是 12-24 盤點時的，程式已經動過）：重現不了就寫「已不存在」並附證據，不要硬改。
- 每一項先寫會失敗的測試，再改；一項一個小改動，不順手重構。
- 不可以為了通過而修改或刪除既有測試的斷言；和這張單衝突的既有斷言列出來交給 PM。
- 不可以針對某一句話、某個型號、某一題寫判斷；不新增第三方套件；不新增執行緒、計時器、佇列、重試機制（覺得需要時停下來寫給 PM）。
- 資料（手冊、註記）有錯是已知的，不修資料。
- 這台筆電沒有 Linux（Python 沒有 socket.AF_UNIX，沒有 WSL、沒有 docker）：會啟動 worker 的測試在這裡跑不了。能在 Windows 跑的就跑；跑不了的寫明，PM 會在主機上跑。

DELIVER
寫 C:\data\tmp\dx\neon-base\n12b\report.md：每一項的確認、改動（檔案與行數）、測試數字（前後）、要在主機上跑的測試清單、沒驗的。最後回覆 150 字以內。做完就停。
