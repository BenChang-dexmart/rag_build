# 2026-12-23 共同規則（Windows 筆電，每張單都適用）
- 環境：Windows 11、Git Bash。`/data/...` 在 Git Bash 等於 `C:/data/...`；Python 程式裡用 `C:/data/...` 或相對路徑。
- Python 唯一用 `C:/data/Dexmart/rag/.venv/Scripts/python.exe`（3.14，含 fastapi、pytest），執行時設 `PYTHONUTF8=1 PYTHONDONTWRITEBYTECODE=1`。不安裝套件。沒有 flock、rsync、AF_UNIX。讀寫檔案一律指定 `encoding="utf-8"`。產品在 Linux 執行，所以產品程式不可依賴 Windows。
- 測試需要 `DEXRAG_MVP=3`。工作樹的 `index/`、`index_mvp3/` 是產品索引副本，唯讀，不要重建。
- 沙盒裡暫存資料夾類的測試可能因權限失敗；照實列出，PM 會在沙盒外重跑。
- 只改指定工作樹。不 commit、不 push、不合併、不刪不是自己建立的檔案。不讀 `/data/*-sealed`。不開主機、不碰 AWS、不連網。不送 CAN。
- 不改 `corpus_v3`、回答提示詞、核對規則、過關門檻；不為特定題目寫特例；不換算不推測手冊數值。
- 程式與註解英文，畫面文字繁中（現有英文介面保留英文）。改動越小越好，先刪再加；不新增執行緒、鎖、佇列，除非單子寫明。
- 結果只寫實際跑出的；沒在真主機跑過的要明寫。
- `git stash` is shared by all worktrees: never use it. On 2026-12-24 two agents stashed at the same moment and each got the other's change back. For a red-before check copy the file away, `git show HEAD:path > path`, test, and copy it back.
