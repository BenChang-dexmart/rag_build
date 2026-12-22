# 2026-12-22 基礎整理：磁碟可刪清單（6-inventory）

> 唯讀盤點。未刪除、未移動任何檔案；未 commit、未 push；未開 GPU、未碰 AWS、未碰 CAN。
> 盤點自台灣時間 11:24 起分輪進行；本檔於 13:06 產生。快照之後其他 agent 仍在寫入（sys1/human 於 11:33 新建、sys1/acc 於 11:39 有寫入、sys1/both 與 sys1/tests 的 HEAD 有變動），動手前請重查。
> 大小單位 MB（以 1,048,576 byte 為 1 MB，du -sxm 取得）。「可回收」＝刪除後的淨釋放量；「佔用」＝該類目前佔用、不計入回收。

## 一、總表（每類合計，分 / 與 /data）

| 類別 | 檔案系統 | 可回收 MB | 佔用（不回收）MB | 件數 | 說明 |
|---|---|---:|---:|---:|---|
| 1. 可以直接刪 | /data | 4021.0 | — | 35 | 19 個 worktree（合計 4005.0 MB，只有快取或 symlink，或分支已含於 master、sys-next）＋ dx 下 16 個 log/txt 小檔（16.0 MB）。/data/tmp/.git 為空，但被 9 處引用，列為要先確認 |
| 1. 可以直接刪 | / | 1268 | — | 4 | Chrome 快取 1239 MB（google-chrome 1226、headless 13；需先關閉 Chrome）、thumbnails 19 MB、mesa_shader_cache 10 MB |
| 2. 要先搬走才可刪（淨回收） | /data | 4271.9 | 唯一內容 524.1 MB 須先搬（仍佔 /data） | 17 | 17 個 worktree，du 合計 4796.0 MB 扣除唯一內容後的淨值；其中 cand2 約 890、data-audit-codex 約 287、h1 約 219、rag-post 約 190 MB |
| 2. 要先確認（未比內容或被引用，不計入） | /data | 30302.0 | — | 3684 | dx 595 項 1096.0 MB；claude-1000 346 項 18860.0 MB；/data/tmp 2743 項 10346.0 MB（含 Chrome 暫存 54 MB） |
| 2. 要先確認（不計入） | / | 3042 | — | 4 | codex-runtimes 1490 MB（僅保留使用中的 0.179.0，舊版本未查）、.gemini 1341、.cache/tracker3 110、.npm-global 101 |
| 3. 不要刪 | /data | — | 12131.0 | 375 | 主目錄 5423；worktree 9 個 1986.0 MB；dx 12 項 749.0 MB；claude-1000 41 項 2540.0 MB；/data/tmp 312 項 1433.0 MB（使用中、近期有寫入、或 operator 指定） |
| 3. 不要刪 | / | — | 20364 | 17 | 工具資料與使用中快取：.codex 7513、.claude 5064、.config 2370、.local 1357、miniforge3 1277、下載 966 等（未深究） |

> 以目前剩餘空間估算（未執行）：/data 原約 19 GB 可用，僅計「可以直接刪」後約 23 GB；/ 原 4.1 GB，僅計直接刪項後約 5.4 GB。「要先確認」與「不要刪」中的 dx、claude-1000、/data/tmp 項目未比對內容，不能視為可刪。

## 二、操作員指定：不列為可刪

- `sys1/{speed, swap, tests, both, acc, human, next}`：不列為可刪（operator 2026-12-22 更正）。`sys1/acc` 大小未量（盤點中途才出現）。
- `sys1/tmp-*`（tmp-swap、tmp-speed、tmp-pm、tmp-both、tmp-tests、tmp-human）：不列為可刪（同上）。
- `/data/tmp/dx/cand3`：不列為可刪；約 20 個 worktree 的 `index`、`index_mvp3` symlink 指向它。
- brief 指定：`sys1/both-replay` 今天在用，不列為可刪；`sys1/.heavy.lock` 為 flock 鎖檔，行程持有中。
- 快照時仍有行程使用（不可刪）：`dx/errata-codex`（codex broker）、`dx/v1fast`（rr.py 以 sys.path 匯入其 eval 目錄）、`dx/sys1/audit`（codex broker）、`claude-1000/s/381734321397`（replay 服務）、主目錄，以及執行中的 claude 工作階段。

## 三、判定方法與限制

- worktree 逐檔：`git ls-files -z --others`（不套 exclude，未追蹤與被忽略全數）加 `git diff --name-only`（已修改）；雜湊用 `git hash-object --no-filters`（未寫入物件庫）。
- 分類順序：快取（`__pycache__`、`.pytest_cache`）→ symlink → 與 cand3 索引相同（cand3/index、index_mvp3，44 檔）→ 與主目錄相同（gpu_job、eval、archive、index、index_mvp3，共 3866 檔）→ git 物件庫已有同內容（`git cat-file --batch-check`，未驗證可達性）→ 唯一。已修改的 tracked 檔另列為「已修改」。
- 行程：`/proc/*` 的 cwd、exe、fd、map_files 與 cmdline（快照時）。
- symlink：`find /data /home/ben -xdev -type l`，跳過 `/data/*-sealed`；統計指入 dx 項目的 symlink 數。
- 文件與程式引用：在 `/data/Dexmart/rag` 的 `*.md`、`*.py`、`*.sh`、`*.json`、`*.txt`、`*.toml` 中搜尋 `/data/tmp/` 路徑（排除 .venv、.git、gpu_job、node_modules）。只表示「有引用」，不判斷引用是否現行。
- 大小：`du -sxm`（不跨檔案系統、不追 symlink）；最後修改：項目內最新檔的 mtime。
- 「快照前 24 小時內仍有寫入」以 2026-12-21 11:24 為界，之後有寫入者列為不要刪。
- 類別定義：可以直接刪＝證據足夠（只有快取與 symlink，或 log/txt 小檔且未被引用、未使用中）；要先搬走＝有唯一內容，需先搬或保留分支；要先確認＝未比內容或被引用，不可直接刪；不要刪＝使用中、被 symlink 指入、近期有寫入，或 operator 指定。
- 限制：dx、claude-1000、/data/tmp 的目錄未做逐檔內容比對（範圍大，本次未完成），因此一律列為「要先確認」，唯一內容未知。

## 四、Git worktree（主目錄與 45 個 worktree）

| 路徑 | 分支 | 大小 MB | 含於（M=master, S=sys-next） | 獨有提交 | 已改（tracked） | 未追蹤 | 逐檔內容（件／MB） | 類別 | 可回收 MB | 依據 |
|---|---|---:|---|---:|---:|---:|---|---|---:|---|

