Brief format: C:\data\Dexmart\rag\docs\CODEX_BRIEF.md（用繁體中文回報）

GOAL
開機腳本檢查連線視窗時（laptop_win.sh 的 tunnel_alive），如果某個程式在「列出」和「問名字」之間剛好結束，不可以當掉；已經結束的程式就當作不存在。
為什麼：2026-12-28 09:29 真的開機時印出 psutil.NoSuchProcess（紀錄 C:\data\Dexmart\rag\gpu_job\sys1\demo\up-20261228.log）。當掉時 exit code 是 1，等於回答「連線不在」：gpu_up.sh 會因此說「port 2222 is held by another program; host not started」而不開機，eval/sys1/demo_up.sh 會把好的連線關掉重開。週四要現場開機，這個偶發錯誤要先排除。

FILES
- 只在這個工作副本改：C:\data\tmp\dx\sys1\neon2（分支 sys-neon2，起點 9e97c6c）。
- 可以改：laptop_win.sh 裡 _TUNNEL_PY 那段 Python；eval/sys1/test_laptop_win.py（只能加測試）。
- 只讀：gpu_up.sh、eval/sys1/demo_up.sh。
- 出錯的位置：act == "alive" 那一行在 try 外面呼叫 p.name()。請把 _TUNNEL_PY 裡每個 act（alive、reap、close、listening、其他）都檢查一遍，同類的地方一起修，並在報告列出每一處。

PM 決定（不要改）
- 修法是「結束的程式不算」，不是重試、不是加 sleep、不是把整段包起來吞掉所有錯誤（只接 psutil.Error）。
- 不改「什麼算一個連線視窗」的判斷，不改 gpu_up.sh 和 demo_up.sh。
- 不加新檔案（測試加在現有測試檔）。

ACCEPTANCE
1. 先寫會失敗的測試，而且要能穩定重現，不可以靠運氣碰時間差。修改前的失敗訊息要和真實紀錄是同一個例外（psutil.NoSuchProcess），貼在報告裡。
2. 修改後，在工作副本跑：
   C:\data\Dexmart\rag\.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider eval/sys1/test_laptop_win.py
   和修改前比不可以有新的失敗。修改前的結果：C:\data\tmp\dx\neon-base\n2\base.txt。先設 PYTHONUTF8=1。
   這組測試會在筆電上開幾個主控台視窗，是正常的；不要同時跑兩次。
3. bash -n laptop_win.sh 沒有錯誤。
4. 產品程式的改動以 10 行內為目標；超過要說明原因。

CONSTRAINTS
- 不要改 C:\data\Dexmart\rag 主目錄，也不要改其他工作副本。
- 不要 commit、merge、push。
- 不要真的執行 gpu_up.sh 或 demo_up.sh 去連 AWS（測試用的是假的 aws）；不要開主機；不要送任何 CAN 訊號。
- 禁止讀：C:\data\*-sealed、C:\data\tmp\dx\sys1\bank、任何 login.txt。
- 不可以為了通過而修改或刪除既有測試；有衝突就停下來回報。
- 沒有真的跑過的，不要寫成通過。

DELIVER
寫 C:\data\tmp\dx\neon-base\n2\report.md：改了哪幾行與原因、同類的地方清單、修改前後的測試數字、還有什麼沒驗。最後回覆 200 字以內。做完就停。
