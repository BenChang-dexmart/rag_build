Brief format: /data/Dexmart/rag/docs/CODEX_BRIEF.md
先讀 C:/data/Dexmart/rag/docs/briefs/2026-12-23/common-win.md。

# GOAL
修完移機修改的三個審查發現，讓它可以 commit。

# FILES
直接在主目錄 C:/data/Dexmart/rag 改（這張單例外准許），只准改：laptop_win.sh、eval/sys1/test_demo.py、eval/sys1/test_laptop_win.py，以及 gpu_up.sh 與 eval/sys1/demo_up.sh 的開頭註解。

PM 決定：Linux 筆電已停用，兩支啟動腳本只支援 Windows Git Bash。

# ACCEPTANCE
1. laptop_win.sh 最前面檢查 `uname -s`：不是 MINGW*／MSYS* 就印出一行說明並 `return 1`。因此 gpu_up.sh 在碰 AWS 之前 exit 4；demo_up.sh 除了 `--down` 以外都拒絕，`--down` 仍會收紀錄並關主機。用假的 `uname`（放 PATH 前面）測這兩個情況，加進 test_laptop_win.py。
2. test_demo.py：`self.d` 在 setUp 建立；test_down_and_extend 不再依賴 start_service 才有的屬性。這支測試模擬 Linux 筆電流程，現在兩個平台都不適用：能在 Windows 用現有假 aws／ssh 涵蓋的部分確認 test_laptop_win.py 已有，然後刪掉這支測試，並在回覆列出它原本每個檢查現在由哪支測試涵蓋；缺的補上。
3. test_laptop_win.py 在讀 LOCALAPPDATA 前於非 Windows 整個模組 skip。
4. `C:/data/Dexmart/rag/.venv/Scripts/python.exe -m pytest -p no:cacheprovider -q eval/sys1/test_laptop_win.py eval/sys1/test_demo.py` 全過（沙盒造成的失敗照實列）。

# CONSTRAINTS
common-win.md 其餘全部。測試只用假 aws／ssh，不碰真的。檔案維持 LF 換行。

# DELIVER
不 commit。回覆繁中 120 字內。
