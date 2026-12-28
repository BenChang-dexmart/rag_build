Brief format: C:\data\Dexmart\rag\docs\CODEX_BRIEF.md（用繁體中文回報）

GOAL
收掉 N2 審查留下的兩個小尾巴，並查清楚開機腳本那項「時過時不過」的測試把時間花在哪裡。
1. laptop_win.sh 的 _TUNNEL_PY 開頭 `skip = {me.pid, *(p.pid for p in me.parents())}` 在 try 外面：某個祖先程式剛好在這時結束，一樣會當掉（和 N2 修的是同一類，只是更少見）。
2. N2 新增的測試用假的 pid 1004。Windows 的 pid 是 4 的倍數，1004 可能撞到真的程式；撞到時測試會誤判失敗。
3. 只量不改：eval/sys1/test_laptop_win.py 的 test_gpu_up_exit_codes 上限 300 秒，2026-12-28 沒修的版本跑三次是 超時、338 秒、132 秒，修過的版本是 123 秒和一次通過。查出時間花在哪一步、為什麼差這麼多。

FILES
- 只在這個工作副本改：C:\data\tmp\dx\sys1\neon7（分支 sys-neon7，起點 master 3a27da5，已含 N2 的修正）。
- 可以改：laptop_win.sh 的 _TUNNEL_PY；eval/sys1/test_laptop_win.py 的 TunnelPy 類別（N2 新增的那一段）。
- 只讀：gpu_up.sh、eval/sys1/demo_up.sh、test_laptop_win.py 的其他部分。
- 修改前的結果：C:\data\tmp\dx\neon-base\n7\base.txt（29 過、0 失敗，786 秒）。

PM 決定（不要改）
- 第 1 點的修法寫死：不要用 me.parents()，改成自己一層一層往上走（p = p.parent()），任何一層丟 psutil.Error 或回 None 就停在那裡。已經結束的祖先當作鏈到此為止。只接 psutil.Error；不重試、不加 sleep。
- 第 2 點：TunnelPy 裡所有假的 pid 改成奇數，測試的意思不變。
- 第 3 點只交量測和原因，可以附最多兩個「怎麼縮短」的想法，但不要動 gpu_up.sh、demo_up.sh、tunnel_alive 的其他部分，也不要改那項測試或它的時間上限。
- 這個分支會議（2026-12-31）之後才合併，展示用的開機腳本不動。

ACCEPTANCE
1. 先在 TunnelPy 加會失敗的測試：往上走祖先時某一層丟 psutil.NoSuchProcess，alive 和 reap 都不可以當掉，而且在那一層之前走到的祖先仍然在 skip 裡（不會被當成連線視窗的程式、不會被 reap 殺掉）。貼出修改前的失敗訊息，再修。
2. 加一個反向測試：往上走時丟的不是 psutil.Error（例如 RuntimeError），照樣要報錯，不可以吞掉。
3. 假 pid 全部改成奇數後，N2 的 4 個測試照樣通過。
4. bash -n laptop_win.sh 通過；laptop_win.sh 維持 LF 換行。
5. 整組 eval/sys1/test_laptop_win.py 依序跑一次（不可以平行，會開真的主控台視窗、佔用 2222、2223、8810、8812；整組要 13 到 21 分鐘，請給夠時間）。和 base.txt 比，不可以有新的失敗。test_gpu_up_exit_codes 這次過或不過都照實寫，附秒數。
6. 第 3 點：把 test_gpu_up_exit_codes 單獨跑三次，每次記總秒數；在不改產品程式的前提下量出 ssh_dead 那一步 40 圈裡每圈大約幾秒、花在哪些呼叫（可以用環境變數或包一層的方式在測試外面量，量測用的檔案放 C:\data\tmp\dx\neon-base\n7\probe\）。說明 132 秒和 338 秒的差別最可能來自哪裡，標【事實】或【推測】。
7. 產品程式的改動以 10 行內為目標。

CONSTRAINTS
- 不要改 C:\data\Dexmart\rag 主目錄，也不要改其他工作副本。
- 跑測試之前先確認 2222、2223、8810、8812 沒有人在用；有人在用（操作員開著主機或連線視窗）就不要跑，停下來回報。測試跑完確認沒有留下視窗或佔用的連接埠。
- 不要 commit、merge、push；不要連 AWS、不要開主機、不要送任何 CAN 訊號。
- 禁止讀：C:\data\*-sealed、C:\data\tmp\dx\sys1\bank、C:\data\Dexmart\rag\gpu_job、任何 login.txt。
- 不可以為了通過而修改或刪除既有測試（TunnelPy 的假 pid 除外）。
- 沒有真的跑過的，不要寫成通過。

DELIVER
寫 C:\data\tmp\dx\neon-base\n7\report.md：改動、修改前的失敗訊息、測試數字、第 6 點的量測與原因、還有什麼沒驗。最後回覆 200 字以內。做完就停。
