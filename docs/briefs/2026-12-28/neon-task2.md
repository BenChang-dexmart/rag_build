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
   修改前（2026-12-28，整組 20 分 56 秒）：24 過、1 失敗。失敗的是 test_gpu_up_exit_codes：走到「ssh 一直連不上」那一步時，gpu_up.sh 超過測試給的 300 秒（單獨重跑也一樣，紀錄 base-exit-codes-alone.txt）。這是原本就有的失敗，不在這張單的範圍：不要改這個測試、不要改它的時間上限、不要為了讓它過而改 gpu_up.sh。修改後它可以照樣失敗，但失敗的原因要相同；如果你的修正讓它通過了，照實回報。
   這組測試會在筆電上開真的主控台視窗，並佔用 2222、2223、8810、8812 這幾個 port，所以只能一項接一項跑，不能平行、不能同時跑兩次；整組超過 10 分鐘，逾時請設 30 分鐘以上。開發時先只跑你新加的測試，最後才跑整組一次。
3. bash -n laptop_win.sh 沒有錯誤。
4. 產品程式的改動以 10 行內為目標；超過要說明原因。
5. 只量不改：連線視窗開著時，tunnel_alive 一次要幾秒、時間花在哪一步（沒有視窗時 PM 量到約 1.7 秒）。標明【事實】或【推測】。

CONSTRAINTS
- 不要改 C:\data\Dexmart\rag 主目錄，也不要改其他工作副本。
- 不要 commit、merge、push。
- 不要真的執行 gpu_up.sh 或 demo_up.sh 去連 AWS（測試用的是假的 aws）；不要開主機；不要送任何 CAN 訊號。
- 禁止讀：C:\data\*-sealed、C:\data\tmp\dx\sys1\bank、任何 login.txt。
- 不可以為了通過而修改或刪除既有測試；有衝突就停下來回報。
- 沒有真的跑過的，不要寫成通過。

DELIVER
寫 C:\data\tmp\dx\neon-base\n2\report.md：改了哪幾行與原因、同類的地方清單、修改前後的測試數字、還有什麼沒驗。最後回覆 200 字以內。做完就停。
