先讀同資料夾 common.md。

GOAL: 給操作員一份可以勾選的刪除清單：哪些 worktree、暫存檔可以刪，各佔多少，裡面有沒有只存在那裡的東西。**唯讀盤點，不刪任何東西。**

範圍：`git -C /data/Dexmart/rag worktree list` 的全部；`/data/tmp/dx/` 其他約 600 個項目（可依型態歸類，超過 20 MB 或不是 log/txt 的逐一列）；`/data/tmp/claude-1000`（約 21 GB，按 session 資料夾與最後修改時間）；`/data/tmp` 其他大項；根目錄 `/`（剩 4.2 GB）中屬於使用者 ben 的大型快取（只列，不進系統目錄深究）。

每個 worktree 列：路徑、分支、實際大小、HEAD 是否包含於 master 或 sys-next（`git merge-base --is-ancestor`）、不包含時有幾筆獨有提交、未提交修改數、未追蹤檔數、被忽略的檔案（`git status --ignored`）中有沒有只存在這裡的執行紀錄（和主目錄 `gpu_job/` 比）、有沒有別處的 symlink 指進來（`/data/tmp/dx/cand3` 的索引被約 20 個 worktree 指向）、有沒有行程正在用。
暫存列：大小、最後修改時間、是否為進行中的 session（本 session 是 611176178096，不可刪）、`/data/Dexmart/rag/docs` 或程式有沒有引用該路徑。

分三類：可以直接刪／要先搬走什麼才可以刪／不要刪。每列都附判斷依據。今天正在用的：`sys1/{next,tests,both,swap,speed,both-replay}` 不要列為可刪。
DELIVER: 寫 `/data/Dexmart/rag/docs/briefs/2026-12-22/cleanup-list.md`（繁中；開頭是總表：每類合計可回收多少，分 `/` 與 `/data`）。最後回覆 150 字內。
