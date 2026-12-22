# 2026-12-22 基礎整理：共同規則（每張單都適用）

操作員目標：等手冊的期間整理好開發基礎，讓系統繼續往上線推進，手冊一到就能快速換版。

- 只在指定的 worktree 改。不改 `/data/Dexmart/rag` 主目錄，不 push、不合併進 master、不刪除任何不是你自己建立的檔案或資料夾（發現路徑已存在就換名字，不要覆蓋）。
- 不改 `corpus_v3` 正式內容、回答提示詞、核對規則、過關門檻；不出新題。不讀 `/data/*-sealed`。不開 GPU、不碰 AWS，不把資料送到外部。
- 手冊 PDF 唯一依據：`/data/Dexmart/rag/驅動器手冊2/驅動器手冊/`。`驅動器手冊-舊版-停用/` 不得當依據（換手冊演練可當「舊版」輸入）。
- 產品程式用的索引是 `/data/tmp/dx/cand3/{index,index_mvp3}`（chunks.jsonl sha `3c1f3c6e4ac6…`、lookup_v3.jsonl `30bfa88fed91…`）。主目錄的索引（`723897811548…`）較舊，不要用。`cand3` 唯讀。
- （2026-12-22 14:40 修訂：450 MB 以下的測試與重放不用排 .heavy.lock，每個 agent 同時最多一個；以上的才要。）記憶體有限：載入 torch 模型或跑測試、重放的指令都要包在 `flock /data/tmp/dx/sys1/.heavy.lock <指令>` 裡，單次持鎖盡量短（逐檔、分批）。暫存放 `/data/tmp/dx/sys1/tmp-<工作名>/`，不要用 `/tmp`。/data 只剩約 20 GB。
- Python：`/data/Dexmart/rag/.venv/bin/python`（torch、docling）或 `/data/Dexmart/rag/deploy/.venv/bin/python`（fastapi）；guard 不接受程式名稱來自變數。shell 環境帶 ROS 的 PYTHONPATH，執行時要清掉。pytest 只有系統版（`PYTHONPATH=/usr/lib/python3/dist-packages`）。不在這兩個 venv 安裝套件。
- commit 用 `git -c user.name=claude_2 -c user.email=claude_2@dexmart.com.tw commit -- <明確路徑>`，訊息英文，結尾照你自己的系統指示加 attribution。不用 `git add .`。
- guard 擋下就停並回報，不換寫法繞過。
- 結果只寫本機實際跑出的；沒在真主機跑過的要明寫。數字附指令或檔案路徑。

## PM 定案 2026-12-22（A2 上機前）
A2 過關線第 8 條「整張表的回覆不變」：whole_table 7 題中，兩位評審判定值、代碼、狀態或列出的列有變，才算不過（與第 6 條同一定義）；只差用字不算。文字比對只留作參考清單。這是上機前定的，上機後不改。
