結論：有條件通過
審核範圍：Corpus-Update-1（spec：`docs/briefs/2026-11-22/corpus_update.md` ＋ `docs/TASKS.md` 2026-11-23 操作員規則；`docs/MILESTONES.md` 無此階段條文）；commit 8c83e81（corpus_v3/docs.json、corpus.json、product_registry.json、10 份 src、waivers、gates、figs read2、CONFIRM.md、ai_rulings.json、.gitignore、4 份抽查報告）＋工作區未 commit 的 9 份 src、3 份 waivers、verify.py

需求核對
| # | 需求（引自 brief / TASKS） | 狀態 | 證據 |
|---|---|---|---|
| 1 | docs.json 28 份改指 `驅動器手冊2/`，9 份 sha/pages 更新、lc1-com 35 頁、新增 omj1e-ss（product_id omj1e）；registry 補 omj1e | ✅ | 自算 sha256＋pdfinfo：28/28 sha 與頁數一致；9 份與舊資料夾 sha 不同、afs-ss-en/ev-um 相同；corpus.json 28 份路徑/sha 與 docs.json一致；registry `omj1e` aliases `OMJ1`、`OMJ1E-N006RE`，pdftotext p1「OMJ1 - Joint Motor Servo Drive」、p2「OMJ1E-N006RE」 |
| 2 | 備份 gates/src/figs/waivers，不 commit | ✅ | `.gitignore` +`corpus_v3/gates_bak_2026-11-22/`；commit 檔案清單無 gates_bak |
| 3 | 只重跑 10 份 gates，記下圖 id/bbox 變動 | ⚠️ | commit 只含 10 份 `gates/<doc>/`；UPDATE 步驟 4 只零星記錄（p29、p21-f1、p22-f1、p130-f1），沒有逐份的新舊 figures.json id/bbox 對照 |
| 4 | 清理 a/b/c/d；點陣圖 read2 由獨立子 agent | ✅ | read2 新增/改：bvp-ss-zh p4-f1、lc1-ss p4-f1/p5-f4/p5-f5、omj1e-ss p4-f1/p7-f2、canopen-zh p130-f1；lc1-ss J6 行 199–201、dev-com-zh p31 行 870–871、omj1e p7 行 205–228 皆為抽查後修正值 |
| 5 | 14 列「已修正」註記拿掉；仍不一致者改新版寫法；新不一致加註（DEV p20/p21） | ✅ | lc1-ss:35/109/110/45、canopen-zh 功能列、cia402:162、dev-com-zh:495/515/520/591、dev-ss:44 皆無舊註記；lc1-com:494 改寫；dev-com-zh:588/608 兩種讀法並列標 `[手冊不一致]`；ai_rulings −13；CONFIRM §4 |
| 6 | 10 份 verify PASS、figcheck 0 行、build、pytest、全量 verify | ✅ | 見獨立驗證 |
| 7 | 4 份抽查，🔴 修完 | ✅ | reviews/2026-11-22-update-spot-*：lc1-com 0、dev-com-zh 1、lc1-ss 2（PIN1 小圖屬 gate 漏列未修，資訊量低）、omj1e-ss 4；修正皆在 src |
| 8 | commit 只 stage 明確路徑、不 push；gates_bak 不進 | ✅ | `git show --name-only`：只有 corpus_v3/、.gitignore、reviews/ |
| 9 | 操作員 11-23：可推出的誤植直接改值＋`[原印 X，依 Y 修正]`，推不出的保留 | ⚠️（依協調者暫停） | 工作區：24 筆套用 20（4、6×2、7×8、8、20×3、24×2、25、27、X2），每處含原印值；未套 26、34、37、X1；5 處配對註記同步移除；此部分未 commit |
| 10 | 不做：不重建索引、不碰 GPU、不改題組/答案鍵/MILESTONES/xlsx | ✅ | commit 與工作區皆未觸及 index/、eval 題組、MILESTONES.md |

發現
沒發現問題

獨立驗證
- `python3 -m py_compile corpus_v3/{verify,build,figcheck}.py` → ok
- `python3 -m pytest -q test_verify_v3.py` → 13 passed（`.venv` 無 pytest，用系統 python3）
- `verify.py <doc>` ×16（10 份改版＋6 份套用修正清單） → 16 PASS；`figcheck.py` 10 份 → 0 行
- 確定性：複製 corpus_v3 到 `/data/tmp/cu1/wt` 重跑 `build.py`，`cmp` 28 份 .md＋figs/pagemap/sections.json＋corpus.json → 0 差異；`git archive 8c83e81` 快照同樣重建 → 與 commit 內建置檔 0 差異，且 16 份在無未 commit waiver 下皆 PASS
- 全量 `verify.py`（在複本跑，含 C6 build+ingest） → 28/28 PASS；`build + ingest` 僅 C6 duplicate-content（both kept）警告，與 UPDATE 步驟 6 說法一致
- sha256/pdfinfo 自算 → docs.json 28/28 一致
- 測試未涵蓋的輸入：lc1-ss p1 工作溫度 `0 ~ 40 ℃`、p4-f1 J6 pin3/4 `Y1/Y0`、`25mA`（新版值、無舊註記）；dev-com-zh p17/p18 `4A01h/4A11h/4A16h`（舊 4A61h/411h/4A616h 已不存在）；lc1-com p14 `~4004h[手冊不一致…]` 保留（修正清單 26 未套用，與 UPDATE 一致）；corpus.json version `OMJ1E-rev1.1-20260414`、`SS-01-S0699-rev1.4`、`UM-01-S0577-rev1.5` 對 pdftotext 頁尾 Revision 1.1/14 Apr 2026、1.4/17 April 2026、1.5 一致

範圍檢查：無越界

需操作員決定：
- `docs/MILESTONES.md` 沒有 Corpus-Update-1 條文（brief 明示不改 MILESTONES）；本次以 brief＋TASKS.md 規則為 spec，是否補寫條文與 Result 段。
- 操作員 2026-11-23「可推出的誤植直接改值」與 `docs/PROJECT_CONTEXT.md` 原則 5（canonical evidence 以原始 PDF 為準、不得修改）不一致；工作區已依新規則改 20 處（含 `[原印 …]` 註記保留原印值）。是否把此例外寫進 PROJECT_CONTEXT。
- 修正清單是否定案：未套用的 26（lc1-com p14 4004h→4003h）、34（dev-com-zh p15 BRAKE→EBRAKE）、37（p16 4061h→4601h）、X1（p23 3D1Ch→3D1Dh）；以及 20 處已套用修正與 verify.py 改動何時 commit。
- dev-com-zh p20/p21 註記內列出 (a)(b) 兩組推論位址（標「待工程部確認」）；TASKS.md A 條寫「推論出的正確值只寫進給工程部的表，不寫成事實」，是否接受以註記形式留在語料。
- omj1e-ss 的 `classification: confidential-notice / audience: internal` 是比照 oms1/oms2 的建議值，UPDATE 註明非操作員決定。

未檢查：lc1-com 36→35 頁重分頁與 dev-com-zh 11 處跨頁移動只採信抽查報告，未逐頁重對 PDF；canopen-zh 新增 20 個 outline 標題未逐一核對頁面。
