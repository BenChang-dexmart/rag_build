# N21 現存 `DEXRAG_*` 開關只讀清點表

- 基準工作副本：`C:\data\tmp\dx\sys1\neon21`（分支 `sys-neon21`，起點 `d47f89f`；已移除 N21 五個不採用開關 `DEXRAG_THINK_APPEND`、`DEXRAG_OFF_ALIGN`、`DEXRAG_THINK_MAX_TOKENS`、`DEXRAG_THINK_TEMP`、`DEXRAG_THINK_EFFORT`）。
- 掃描範圍：工作副本內所有程式、測試、設定與腳本（排除 `docs/briefs/`、`archive/`、`reviews/`、`gpu_job/`、`sources/`、`corpus_v*`、`docs/TASKS.md`、`docs/MILESTONES.md`、`docs/reviews/`），共 **77** 個不重複 `DEXRAG_*` 名稱（接續 N5 清點 `C:\data\tmp\dx\neon-base\n5\report.md` 表三，補入 N20 新增的 `DEXRAG_SHOWCOND`、`DEXRAG_TURN_V2`、`DEXRAG_TURN_THINK`）。
- 展示版開關來源：`docs/demo/show-switches.txt`（14 個明列開關）與 `deploy/config.py:108-115`（`T48["env"]` 基線環境）。
- 本表只讀不改程式，供下一張減法整理單參考。

## 建議分類統計（共 77 個）

| 建議 | 數量 | 說明 |
|---|---:|---|
| 變成唯一做法並刪掉關閉時的分支 | 23 | 已在主機或里程碑採用、且展示版／`T48` 基線固定開啟的功能開關 |
| 整個刪掉 | 21 | 文件已判定不採用、擱置、或與已採用功能互斥且不再使用的開關與死分支 |
| 繼續當開關 | 33 | 含 5 個待量／候選功能開關、3 個執行期環境切換（`HUMAN_MAIL`／`DEVICE`／`MVP`）、9 個部署路徑／埠、5 個維運安裝參數、11 個離線評測／測試專用變數 |

## 完整清單（77 列，按類別與名稱排序）

### 一、展示版 14 個開關（`docs/demo/show-switches.txt`）

| 開關名稱 | 預設值（未設時／`T48["env"]`） | 展示版有沒有開（`show-switches.txt`） | 文件裡最後一次的決定（附檔名與行號） | 建議 |
|---|---|---|---|---|
| `DEXRAG_CHATWRITE` | 關（`deploy/config.py:115,170` `None`） | 有（`:7` `=1`） | 採用：展示版自第 12～15 場皆開（`reviews/2026-12-26-host-run-12.md:3`、`reviews/2026-12-27-host-run-15.md:20`、`docs/demo/show-switches.txt:7`） | 變成唯一做法並刪掉關閉時的分支 |
| `DEXRAG_COMPLETE` | 關（`mvp4.py:155`、`deploy/config.py:115` `None`） | 有（`:9` `=1`） | 採用：展示版自第 12～15 場皆開（`reviews/2026-12-26-host-run-12.md:3`、`reviews/2026-12-26-host-run-13.md:3`、`docs/demo/show-switches.txt:9`） | 變成唯一做法並刪掉關閉時的分支 |
| `DEXRAG_DESK` | 關（`demo/server.py:62`、`deploy/config.py:113` `None`） | 有（`:1` `=1`） | 採用：客服前台與四段版面為展示版必備（`reviews/2026-12-24-host-run-3.md:3`、`docs/demo/show-switches.txt:1`） | 變成唯一做法並刪掉關閉時的分支 |
| `DEXRAG_DETAIL` | 關（`demo/server.py:309`、`flow.py:75`、`deploy/config.py:115` `None`） | 有（`:3` `=1`） | 採用：第 6 場過線，決定常開（`reviews/2026-12-25-host-run-6.md:15,17`、`docs/TASKS.md:372`） | 變成唯一做法並刪掉關閉時的分支 |
| `DEXRAG_DOOR` | 關（`deploy/config.py:115,190` `None`） | 有（`:8` `=1`） | 採用：展示版第 12～15 場常開，事故 14/14 過線（`reviews/2026-12-26-host-run-13.md:3,16`、`reviews/2026-12-27-host-run-15.md:10`） | 變成唯一做法並刪掉關閉時的分支 |
| `DEXRAG_HELD` | 關（`deploy/config.py:115,175` `None`） | 有（`:11` `=1`） | 採用：第 14 場通過換版條件並併入展示版（`reviews/2026-12-27-host-run-14.md:3,30`、`docs/TASKS.md:149`） | 變成唯一做法並刪掉關閉時的分支 |
| `DEXRAG_HRANSWER` | 關（`hr.py:346`、`deploy/config.py:115` `None`） | 有（`:4` `=1`） | 採用：第 6 場過線，決定常開（`reviews/2026-12-25-host-run-6.md:13,17`、`docs/TASKS.md:372`） | 變成唯一做法並刪掉關閉時的分支 |
| `DEXRAG_HUMAN_MAIL` | 關（`deploy/config.py:114,160` `None`） | 有（`:2` `=1`） | 採用：展示版第 1～15 場皆開（`docs/TASKS.md:465`、`reviews/2026-12-24-host-run-3.md:3`） | 繼續當開關（外部 SMTP 設定與本機無郵件測試仍需可關閉） |
| `DEXRAG_KEEP` | 關（`deploy/config.py:115,185`、`mvp4.py:177` `None`） | 有（`:14` `=1`） | 採用：第 15 場通過換版條件並併入展示版（`docs/TASKS.md:135`、`reviews/2026-12-27-host-run-15.md:20`） | 變成唯一做法並刪掉關閉時的分支 |
| `DEXRAG_LANG` | 關（`deploy/config.py:115,195` `None`） | 有（`:12` `=1`） | 採用：第 15 場回覆語言 168/170（98.8%）過線並併入展示版（`reviews/2026-12-27-host-run-15.md:9,20`、`docs/TASKS.md:135`） | 變成唯一做法並刪掉關閉時的分支 |
| `DEXRAG_SHOWLINE` | 關（`show_line.py:28`、`deploy/config.py:115` `None`） | 有（`:13` `=1`） | 採用：第 15 場補印 27 則、危險 0，併入展示版（`reviews/2026-12-27-host-run-15.md:20,31`、`docs/TASKS.md:135`） | 變成唯一做法並刪掉關閉時的分支 |
| `DEXRAG_SHOWROW` | 關（`show_row.py:32`、`deploy/config.py:115` `None`） | 有（`:10` `=1`） | 採用：第 12、13 場合計 21 句、錯 0、危險 0，過線留用（`reviews/2026-12-26-host-run-12.md:16`、`reviews/2026-12-26-host-run-13.md:14`） | 變成唯一做法並刪掉關閉時的分支 |
| `DEXRAG_STRICT` | 關（`mvp4.py:1324`、`deploy/config.py:115` `None`） | 有（`:6` `=1`） | 採用：第 8 場過線留用（`reviews/2026-12-25-host-run-8.md:10,25`） | 變成唯一做法並刪掉關閉時的分支 |
| `DEXRAG_TURN` | 關（`deploy/config.py:115,165` `None`） | 有（`:5` `=1`） | 採用：雖單項計分線未拿分，但第 12～15 場展示版固定開啟（`reviews/2026-12-26-host-run-13.md:3`、`reviews/2026-12-27-host-run-15.md:20`、`docs/demo/show-switches.txt:5`） | 變成唯一做法並刪掉關閉時的分支 |

### 二、`T48` 基線設定與預設開的功能開關（未列於 `show-switches.txt`，由 `deploy/config.py` 或程式預設啟用）

| 開關名稱 | 預設值（未設時／`T48["env"]`） | 展示版有沒有開（`show-switches.txt`） | 文件裡最後一次的決定（附檔名與行號） | 建議 |
|---|---|---|---|---|
| `DEXRAG_DEVICE` | 程式預設 `"cpu"`（`embed.py:40`）；`T48` 釘 `"cuda"`（`deploy/config.py:108`） | 無（`T48` 基線 `"cuda"`） | 採用：GPU 主機釘 `cuda`、筆電維持 `cpu`（`docs/MILESTONES.md:4691`） | 繼續當開關（本機 CPU 與 GPU 主機切換必備） |
| `DEXRAG_EVCTX` | 程式預設關（`mvp4.py:350`）；`T48` 釘 `"1"`（`deploy/config.py:112`） | 無（`T48` 基線 `"1"`） | 採用：E1 規則 3 全過並凍結為出貨基線（`docs/PLAN-2026-12-08-golive.md:216`、`docs/TASKS.md:676`） | 變成唯一做法並刪掉關閉時的分支 |
| `DEXRAG_EVQUOTE` | 程式預設關（`mvp4.py:355`）；`T48` 釘 `"1"`（`deploy/config.py:112`） | 無（`T48` 基線 `"1"`） | 採用：H1/K1 凍結於 `h1-freeze` 並釘入出貨基線（`docs/PLAN-2026-12-08-golive.md:221`、`docs/briefs/2026-12-19/release-fp8.md:26`） | 變成唯一做法並刪掉關閉時的分支 |
| `DEXRAG_FACT4_HEADING` | 程式預設開 `"1"`（`mvp4.py:136`）；`T48` 釘 `None`（即開） | 無（預設即開） | 採用：Fact-4 通過 F3 224/231、0 錯（`docs/MILESTONES.md:4612`） | 變成唯一做法並刪掉關閉時的分支 |
| `DEXRAG_FACT4_IDENTIFIER` | 程式預設開 `"1"`（`mvp4.py:137`）；`T48` 釘 `None`（即開） | 無（預設即開） | 採用：Fact-4 通過 F3 224/231、0 錯（`docs/MILESTONES.md:4612`） | 變成唯一做法並刪掉關閉時的分支 |
| `DEXRAG_HR` | 程式預設關（`demo/server.py:442`、`flow.py:15`）；`T48` 釘 `"1"`（`deploy/config.py:112`） | 無（`T48` 基線 `"1"`） | 採用：H1 與操作員 12-21 定案，推論一律轉人工（`docs/PLAN-2026-12-08-golive.md:221,223`、`docs/TASKS.md:561`） | 變成唯一做法並刪掉關閉時的分支 |
| `DEXRAG_LOOKUP` | 程式預設開 `"1"`（`mvp4.py:133`）；`T48` 釘 `None`（即開） | 無（預設即開） | 採用：PH-11 dev 7/7 全對，claude_2 保留常開（`docs/MILESTONES.md:4198`） | 變成唯一做法並刪掉關閉時的分支 |
| `DEXRAG_MVP` | `retrieve.py:45` 預設 `"1"`、`demo/server.py:24` `setdefault("3")`；`T48` 強制 `"3"`（`deploy/config.py:108,124`） | 無（`T48` 強制 `"3"`） | 採用：`DEXRAG_MVP=3`（`corpus_v3`／`index_mvp3`）為現行唯一語料（`docs/MILESTONES.md:3924`） | 繼續當開關（主服務已強制 `3`，但舊 `mvp1` 測試與工具仍引用；舊測試除役後再合併為唯一做法） |
| `DEXRAG_ONESERIES` | 程式預設開 `"1"`（`infer_scope.py:46`）；`T48` 釘 `None`（即開） | 無（預設即開） | 採用：W2 盲評 19/19 全對、0 錯，預設開併入出貨（`docs/PLAN-2026-12-08-golive.md:208`、`deploy/config.py:36`） | 變成唯一做法並刪掉關閉時的分支 |
| `DEXRAG_ROUTE` | 程式預設 `"gemma"`（`mvp4.py:135`）；`T48` 釘 `"rule"`（`deploy/config.py:108`） | 無（`T48` 基線 `"rule"`） | 採用：HW-1 定案 live 路徑改用規則路由、不再載入 gemma（`docs/MILESTONES.md:4220,4261`） | 變成唯一做法並刪掉關閉時的分支 |
| `DEXRAG_S1` | 程式預設開 `"1"`（`mvp4.py:144`）；`T48` 釘 `None`（即開） | 無（預設即開） | 採用：S1 閘門自 Gate-3 起預設開為出貨設定（`docs/briefs/2026-12-09/gpu_gate3.plan.md:12,124`、`deploy/config.py:35`） | 變成唯一做法並刪掉關閉時的分支 |
| `DEXRAG_SIBLING` | 程式預設開 `"1"`（`mvp4.py:131`）；`T48` 釘 `None`（即開） | 無（預設即開） | 採用：PH-10 短段補下一段，已併入現行路徑（`docs/MILESTONES.md:4160,4176`） | 變成唯一做法並刪掉關閉時的分支 |
| `DEXRAG_TWIN` | 程式預設開 `"1"`（`mvp4.py:134`）；`T48` 釘 `"0"`（`deploy/config.py:108`） | 無（`T48` 基線 `"0"`） | 不採用：Fact-2 GPU 實測淨中性，決定維持關閉（`docs/MILESTONES.md:4547`） | 整個刪掉（移除 `TWIN=1` 邏輯，保留現行 `"0"` 行為） |

### 三、已量測不採用／擱置／待量之實驗與候選功能開關

| 開關名稱 | 預設值（未設時／`T48["env"]`） | 展示版有沒有開（`show-switches.txt`） | 文件裡最後一次的決定（附檔名與行號） | 建議 |
|---|---|---|---|---|
| `DEXRAG_AGAIN` | 關（`mvp4.py:1757`、`deploy/config.py:115` `None`） | 無 | 不採用：第 7 場造成 c7-36 危險錯答，「沒過，關掉，不再調」（`reviews/2026-12-25-host-run-7.md:11`） | 整個刪掉 |
| `DEXRAG_BACKCHECK` | 關（`turn.py:452`、`deploy/config.py:115` `None`） | 無 | 不採用：第 14 場小試改對 0，關著不再試同類（`reviews/2026-12-27-host-run-14.md:27`、`docs/TASKS.md:151`） | 整個刪掉 |
| `DEXRAG_BEARING` | 關（`mvp4.py:161`、`deploy/config.py:115` `None`） | 無 | 不採用：第 12 場 31 句錯 2（線 1），「關，不改寫法重來」（`reviews/2026-12-26-host-run-12.md:15`） | 整個刪掉 |
| `DEXRAG_CASES` | 關（`mvp4.py:149`、`deploy/config.py:115` `None`） | 無 | 還沒量：A2 小測試因會讀封存題未跑（`docs/TASKS.md:454,483`），且與已採用之 `DEXRAG_CHATWRITE` 互斥拒啟（`deploy/config.py:136`） | 整個刪掉（與現行 `CHATWRITE` 不相容且已被 `SHOWROW`／`SHOWLINE` 取代） |
| `DEXRAG_GRAPH` | 關（`reason.py:1832`、`deploy/config.py:115` `None`） | 無 | 不採用／擱置：操作員 12-21 指示思考／推論模式擱置，且 `DEXRAG_HR=1` 擋住推論（`docs/TASKS.md:561`、`docs/PLAN-2026-12-08-golive.md:201,214`） | 整個刪掉（留 git 歷史，主線不維護死路徑） |
| `DEXRAG_GRAPH2` | 關（`reason.py:1663`、`deploy/config.py:115` `None`） | 無 | 不採用／擱置：同上，推論路線未上線且已擱置（`docs/TASKS.md:561`、`docs/MILESTONES.md:4446-4448`） | 整個刪掉 |
| `DEXRAG_GRAPH2_FACT` | 關（`reason.py:1719,1841`、`deploy/config.py:115` `None`） | 無 | 不採用：Graph-2 審查時移出事實路線後始終未啟用（`docs/MILESTONES.md:4448`、`docs/TASKS.md:1222`） | 整個刪掉 |
| `DEXRAG_INFER_PRODUCT` | 關（`infer_scope.py:107`，未在 `ENGINE_ENV_ABSENT`） | 無 | 不採用：已被 S1／W2 取代，規格明定不開（`docs/TASKS.md:922`、`docs/briefs/2026-12-08/spec_s1_gate.md:85`） | 整個刪掉 |
| `DEXRAG_LOOKAGAIN` | 關（`look_again.py:82`、`deploy/config.py:115` `None`） | 無 | `=1` 不採用（`reviews/2026-12-26-host-run-11.md:26`）；`=think` 候選待新題再考（`docs/briefs/2026-12-28/cand20-host.md:94`） | 繼續當開關（建議下一單刪掉已淘汰的 `=1` 分支，只留 `=think` 候選至新題驗收） |
| `DEXRAG_NOWABOUT` | 關（`deploy/config.py:115,180`、`turn.py:669` `None`） | 無 | 不採用：第 14 場判定過不了線、未開機問，維持關（`reviews/2026-12-27-host-run-14.md:27`） | 整個刪掉 |
| `DEXRAG_OWNWORDS` | 關（`turn.py:395`、`deploy/config.py:115` `None`） | 無 | 不採用：第 11 場變錯 2、變沒答／反問 8，照規則關掉（`reviews/2026-12-26-host-run-11.md:25`） | 整個刪掉 |
| `DEXRAG_PAGELINE` | 關（`deploy/config.py:115,200` `None`） | 無 | 還沒量／待操作員決定：「請對照手冊原圖」那行開不開待定（`docs/TASKS.md:232,241`） | 繼續當開關（等操作員決定開或刪） |
| `DEXRAG_READSEARCH` | 關（`turn.py:478`、`deploy/config.py:115` `None`） | 無 | 不採用：第 14 場小試改對 0、改壞 4、新危險 1，關著不再試同類（`reviews/2026-12-27-host-run-14.md:27`、`docs/TASKS.md:151`） | 整個刪掉 |
| `DEXRAG_REASON` | 關（`demo/server.py:831,838`、`deploy/config.py:115` `None`） | 無 | 不採用／擱置：操作員 12-21「先幫我把思考模式丟一邊」，`DEXRAG_HR=1` 固定擋住（`docs/TASKS.md:561`、`docs/PLAN-2026-12-08-golive.md:214`） | 整個刪掉（留 git 歷史，減少主線 2,000 行死碼） |
| `DEXRAG_REASON_THINK` | 關（`reason.py:1661`、`deploy/config.py:115` `None`） | 無 | 不採用／擱置：隨 `DEXRAG_REASON` 一併擱置，歷次正式場皆不設（`docs/TASKS.md:561`、`docs/briefs/2026-11-24/gate2_run.md:6`） | 整個刪掉 |
| `DEXRAG_ROWNUM` | 關（`mvp4.py:2706`、`deploy/config.py:115` `None`） | 無 | 不採用：GPU 第 3 場 C 列號設計不過、觸發停止規則，且與 `CHATWRITE` 互斥（`docs/PLAN-2026-12-08-golive.md:210`、`deploy/config.py:136`） | 整個刪掉 |
| `DEXRAG_ROWPRINT` | 關（`mvp4.py:2517`，未在 `ENGINE_ENV_ABSENT`） | 無 | 不採用：GPU 第 2 場 W1 停止規則觸發（85.9% < 90%），預設不開（`docs/PLAN-2026-12-08-golive.md:208`、`docs/briefs/2026-12-17/diag_b.md:92`） | 整個刪掉 |
| `DEXRAG_RRONCE` | 關（`infer_scope.py:189`、`deploy/config.py:115` `None`） | 無 | 不採用：12-24 第 1 場 63 題有 29 題內容不同，維持關閉（`reviews/2026-12-24-host-run-1.md:13`、`reviews/2026-12-24-host-run-3.md:28`） | 整個刪掉 |
| `DEXRAG_SAYCOND` | 關（`mvp4.py:166`、`deploy/config.py:115` `None`） | 無 | 不採用：第 13 場小試 150 題 2 題變答不出來（上限 1），判定不用（`reviews/2026-12-26-host-run-13.md:25,30`） | 整個刪掉 |
| `DEXRAG_SHOWCOND` | 關（`show_line.py:33`、`deploy/config.py:115` `None`） | 無 | 還沒量：12-28 候選場未安排專門題目量測（`docs/briefs/2026-12-28/cand20-host.md:88,97`） | 繼續當開關（待主機實測） |
| `DEXRAG_TRUTH1` | 關（`truth_check.py:40`，未在 `ENGINE_ENV_ABSENT`） | 無 | 不採用：Truth-1 結案「量測完成、未採用」（`docs/TASKS.md:779`、`reviews/2026-11-23-fable-Truth1-next.md:31`） | 整個刪掉 |
| `DEXRAG_TRUTH1_RULE` | 預設 `"strict"`（`truth_check.py:44`） | 無 | 不採用：隨 `DEXRAG_TRUTH1` 結案不採用（`reviews/2026-11-23-fable-Truth1-next.md:31`） | 整個刪掉 |
| `DEXRAG_TURN_THINK` | 關（`turn.py:57`、`deploy/config.py:115` `None`） | 無 | 還沒量／未定：與 `TURN_V2` 合開修好 D1 但未分開量（`docs/briefs/2026-12-28/cand20-host.md:88,96`） | 繼續當開關（待分開實測） |
| `DEXRAG_TURN_V2` | 關（`turn.py:53`、`deploy/config.py:115` `None`） | 無 | 還沒量／未定：D2 陳述句未修好、199 則多輪未跑且未與 `TURN_THINK` 分開量（`docs/briefs/2026-12-28/cand20-host.md:88,96`） | 繼續當開關（待分開實測） |

### 四、部署路徑、埠號與維運／安裝環境變數（非功能實驗開關）

| 開關名稱 | 預設值（未設時／`T48["env"]`） | 展示版有沒有開（`show-switches.txt`） | 文件裡最後一次的決定（附檔名與行號） | 建議 |
|---|---|---|---|---|
| `DEXRAG_ANCHOR` | `/var/lib/dexmart-rag-anchor`（`deploy/config.py:258,283`） | 無（部署環境覆寫） | 採用：Deploy-1 稽核鏈 anchor 路徑設定（`docs/briefs/2026-12-28/neon5-inventory.md:142`） | 繼續當開關（部署環境變數） |
| `DEXRAG_BACKUP` | `/data/backup/dexmart-rag`（`deploy/config.py:260,284`） | 無（部署環境覆寫） | 採用：Deploy-1 備份目錄路徑設定（`docs/briefs/2026-12-28/neon5-inventory.md:144`） | 繼續當開關（部署環境變數） |
| `DEXRAG_EBS_USD_MONTH` | 未設（`None`，`deploy/ops.py:521`） | 無（維運報表參數） | 採用：CT-10/CT-12 試用成本估算參數（`docs/briefs/2026-11-23/ct_fields.md:88`） | 繼續當開關（維運工具參數） |
| `DEXRAG_EXPORT` | `/var/lib/dexmart-rag-export/ai`（`deploy/config.py:259,283`） | 無（部署環境覆寫） | 採用：Deploy-1 匯出目錄路徑設定（`docs/briefs/2026-12-28/neon5-inventory.md:143`） | 繼續當開關（部署環境變數） |
| `DEXRAG_HANDOFF` | `/var/lib/dexmart-rag-handoff`（`deploy/config.py:257,283`） | 無（部署環境覆寫） | 採用：Deploy-1 轉人工目錄路徑設定（`docs/briefs/2026-12-28/neon5-inventory.md:141`） | 繼續當開關（部署環境變數） |
| `DEXRAG_HF_CACHE` | `~/.cache/huggingface/hub`（`deploy/config.py:262,284`） | 無（部署環境覆寫） | 採用：Deploy-1 離線模型快取目錄設定（`docs/briefs/2026-12-28/neon5-inventory.md:146`） | 繼續當開關（部署環境變數） |
| `DEXRAG_IA_OPT` | `/opt/dexmart-rag`（`cloudtrial/install_all.sh:21,47`） | 無（安裝腳本參數） | 採用：CloudTrial 安裝腳本目標目錄覆寫（`docs/briefs/2026-12-28/neon5-inventory.md:157`） | 繼續當開關（安裝腳本參數） |
| `DEXRAG_MAIL_CONFIG` | `/etc/dexmart-rag/mail.json`（`deploy/config.py:263,285`） | 無（部署環境覆寫） | 採用：郵件設定檔路徑覆寫，測試與主機分離用（`docs/briefs/2026-12-28/neon5-inventory.md:147`） | 繼續當開關（部署環境變數） |
| `DEXRAG_PORT` | `8443`（`deploy/config.py:278,287-288`） | 無（部署環境覆寫） | 採用：Prod-1 服務監聽埠覆寫（`docs/briefs/2026-12-28/neon5-inventory.md:148`） | 繼續當開關（部署環境變數） |
| `DEXRAG_PRICE_PER_HOUR` | 未設（`None`，`deploy/ops.py:521`） | 無（維運報表參數） | 採用：CT-12 試用報表每小時單價參數（`docs/briefs/2026-11-23/ct_fields.md:87`） | 繼續當開關（維運工具參數） |
| `DEXRAG_RELEASES` | `/opt/dexmart-rag/releases`（`deploy/config.py:261,284`） | 無（部署環境覆寫） | 採用：Deploy-1 發行版目錄路徑設定（`docs/briefs/2026-12-28/neon5-inventory.md:145`） | 繼續當開關（部署環境變數） |
| `DEXRAG_STATE` | `/var/lib/dexmart-rag`（`deploy/config.py:256,283`） | 無（部署環境覆寫） | 採用：Deploy-1 狀態根目錄路徑設定（`docs/briefs/2026-12-28/neon5-inventory.md:140`） | 繼續當開關（部署環境變數） |
| `DEXRAG_TRIAL_ROSTER` | `<state>/trial/roster.csv`（`deploy/ops.py:519`） | 無（維運報表參數） | 採用：CT-10 試用名單 CSV 路徑覆寫（`docs/briefs/2026-11-23/ct_fields.md:86`） | 繼續當開關（維運工具參數） |
| `DEXRAG_TRIAL_START` | 未設（`None`，`deploy/ops.py:492,516`） | 無（維運報表參數） | 採用：CT-10 `trial-report` 預設起始日（`docs/briefs/2026-11-23/ct_fields.md:85`） | 繼續當開關（維運工具參數） |

### 五、離線評測、測試與腳本專用變數（主服務不作為功能開關使用）

| 開關名稱 | 預設值（未設時／`T48["env"]`） | 展示版有沒有開（`show-switches.txt`） | 文件裡最後一次的決定（附檔名與行號） | 建議 |
|---|---|---|---|---|
| `DEXRAG_ACCEPT_OUT` | 未設（`deploy/acceptance.py:158`、`deploy/tests/helpers.py:145`） | 無 | 採用：驗收片段輸出目錄（`docs/briefs/2026-12-28/neon5-inventory.md:153`） | 繼續當開關（驗收工具參數） |
| `DEXRAG_DEFAULT` | 僅存於 `eval/default_rule/*.patch` 預設 `"1"` | 無 | 不採用：「預設有據」v2 CPU 驗收不過，不合併（`docs/TASKS.md:859`、`docs/briefs/2026-11-25/default_rule_v2.result.md:10`） | 整個刪掉（隨廢棄的 `eval/default_rule/` 清理或歸檔） |
| `DEXRAG_FALLBACK_RECORDS` | 未設（`eval/sys1/test_fallback.py:183`） | 無 | 採用：備援頁實錄重放測試開關（`docs/briefs/2026-12-28/neon5-inventory.md:156`） | 繼續當開關（測試專用） |
| `DEXRAG_LIVE_IGPU` | 關（`deploy/tests/test_e2e.py:56`） | 無 | 採用：iGPU 端到端測試選跑開關（`docs/briefs/2026-12-28/neon5-inventory.md:158`） | 繼續當開關（測試專用） |
| `DEXRAG_NOPE` | 無（測試字串，`eval/sys1/test_demo.py:81`） | 無 | 採用：測試非法開關拒絕邏輯之假名稱（`docs/briefs/2026-12-28/neon5-inventory.md:159`） | 繼續當開關（測試專用假名，非真開關） |
| `DEXRAG_PAGE` | `demo/static/index.html`（`deploy/tests/test_page.py:34`） | 無 | 採用：瀏覽器頁面測試指定受測 HTML 檔（`docs/briefs/2026-12-22/page-result.md:33`） | 繼續當開關（測試專用） |
| `DEXRAG_PAGE_REPLIES` | 未設（`deploy/tests/test_page.py:37`） | 無 | 採用：瀏覽器測試載入真實回覆樣本（`docs/briefs/2026-12-22/page-result.md:34`） | 繼續當開關（測試專用） |
| `DEXRAG_PAGE_SHOTS` | 未設（`deploy/tests/test_page.py:63`、`eval/sys1/test_fallback.py:188`） | 無 | 採用：瀏覽器測試輸出截圖目錄（`docs/briefs/2026-12-28/n20/host-kit.md:54`） | 繼續當開關（測試專用） |
| `DEXRAG_QFILE` | 未設（`retrieve.py:49-50`、`mvp4.py:3223`；`T48` 釘 `None`） | 無 | 採用：GPU 離線封存題檔指定變數（`docs/MILESTONES.md:3983,4646`） | 繼續當開關（離線評測工具，服務端保持釘 `None`） |
| `DEXRAG_SEALED_DIR` | `/data/mvp3-sealed`（`mvp4.py:3019`、`eval/mvp4_score.py:26`；`T48` 釘 `None`） | 無 | 採用：封存題目錄覆寫（`docs/GPU-RUNBOOK.md:444`、`docs/MILESTONES.md:4646`） | 繼續當開關（離線評測工具，服務端保持釘 `None`） |
| `DEXRAG_TEST_TMP` | 系統暫存目錄或 `/var/tmp`（`run_tests.py:171`、`deploy/tests/helpers.py:16`） | 無 | 採用：全套測試暫存路徑覆寫（`docs/TASKS.md:996`、`docs/briefs/2026-12-28/neon5-inventory.md:154`） | 繼續當開關（測試專用） |
| `DEXRAG_X` | 無（註解範例，`eval/sys1/demo_up.sh:3`） | 無 | 僅為 `demo_up.sh` 說明註解中的參數佔位符（`docs/briefs/2026-12-28/neon5-inventory.md:163`） | 繼續當開關（註解範例，非真開關） |

## 備註

- 另有 7 個僅出現於 `docs/TASKS.md` 歷史紀錄、程式與測試裡已不存在的舊名稱（`DEXRAG_CLOSEST`、`DEXRAG_GRAPHR`、`DEXRAG_NEAREST`、`DEXRAG_NUMCHECK`、`DEXRAG_NUMSOURCE`、`DEXRAG_S3B`、`DEXRAG_TROUBLE`），不計入現存 77 個。
- 刪除 N21 五個開關前，全工作副本（排除 `docs/briefs/`、`archive/`、`reviews/`、`gpu_job/`、`sources/`、`corpus_v*`、`docs/TASKS.md`、`docs/MILESTONES.md`、`docs/reviews/`）共有 82 個；刪除後剩餘 77 個。
