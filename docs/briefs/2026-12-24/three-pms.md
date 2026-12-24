# 三位 PM 的分工（操作員 2026-12-24 17:02：「分別開3個PM去負責 聽得懂/夠快/對話不出錯 然後去下放代理去做事」）

這句話取代 `goal-next.md` 的「同時最多做兩件」。其他規則不變。**總 PM（主對話）**：唯一合併到 master、唯一開關主機、唯一和操作員說話、唯一改 `docs/TASKS.md` 與 `docs/PLAN-2026-12-24.md` 的人。

## 每位 PM 都一樣
- 自己是 PM：拆工作、寫派工、派代理（Agent 工具；實作一位、審查另一位沒寫過的）、看證據、判定。能不能派不出去就自己做一段，並在回報裡講明「沒有獨立審查」，由總 PM 補派。每位 PM 同時最多兩個代理。
- 每件事一個 git worktree 與分支，放 `C:/data/tmp/dx/sys1/<名稱>`；不動別人的 worktree，不動主目錄的產品檔案，不合併、不 push、不開主機、不碰 AWS。索引從 `C:/data/tmp/dx/sys1/suite/index` 與 `index_mvp3` 複製。
- **跑測試或載入引擎一律經過共用的鎖**：`C:/data/Dexmart/rag/.venv/Scripts/python.exe C:/data/tmp/dx/sys1/pm/one.py --cwd <worktree> <指令>`。筆電只有約 2.6 GB 可用記憶體，一次只能一個。它回 97 表示主機場次進行中：停止寫程式，改讀資料或結束；回 98 就再跑一次。只跑改到的測試檔，不跑全套。
- 審查只擋這次改動造成、客人真的會碰到的問題。同一類第二次 FAIL 就縮小或放棄，不補第三次。不為一題寫特例，不靠一直加詞。
- 不讀 `/data/*-sealed`、不改手冊、索引、門檻；不做簡體；不碰 CAN；離線結果不可寫成主機驗證過；不寄信。`docs/engineering-confirm-v4`、`v5` 的 xlsx 不動。
- 用繁體中文回報，150 字內加一張表：分支與 commit、審查結果、指令與最後一行輸出、沒驗到的事、要總 PM 決定的事。

## 各自的範圍

| PM | 目標（計畫的格） | 現在做 | 不要碰 |
|---|---|---|---|
| 聽得懂 | 反問細節 8、錯字反問 5，以及值要帶單位（W3） | 反問與錯字反問已由 workflow 做在 `sys-detail`，正在收尾與審查，**不要重做**；先做 W3：只答儲存值、沒寫倍率與單位的回答（M1 05-10 只答 6300；AFS 02-02 只答 813）。這是核對規則，自己一條分支、自己一班。另外備好今晚 108 段對話（`C:/data/tmp/dx/sys1/tmp-pm24/talks-in.jsonl`）的評分派工單 | `askseries`、`detail` 兩個 worktree；`deploy/`；前台 |
| 夠快 | 4 人同時 p95 ≤30 秒，或把花錢的選項整理好（8） | 先問系列（`sys-askseries`）正在審查，不要重做。從 `speed-brief.md` 第四節選**一項**不花錢、今晚能在主機上量的設定（先回答：做完先問系列之後它有沒有機會過線），寫好指令、判定標準、還原方法，18:20 前交給總 PM；同時寫 `docs/briefs/2026-12-24/speed-options-operator.md`：一頁，給操作員選的花錢選項（每項：秒數、每月費用、哪些是實測哪些是推論、不會變的事） | 答案內容、提示詞、索引 |
| 對話不出錯 | 修定下的 14 項（扣掉 W3 是 13 項）9 | 依 `docs/TASKS.md`「對話問題分類」與 `triage/triage.json`。先做兩班：服務 5 項（`fix-service.md`，worktree `C:/data/tmp/dx/sys1/svc` 已備好）、前台 K4 K6 K8。接題 W1 W2 K1 K2 K3 要等 `sys-askseries` 與 `sys-detail` 合併後從 master 開，現在只先寫好派工單（用「題目留著，直到那句自己是一題」的同一個性質，不加詞） | `askseries`、`detail` 兩個 worktree |
