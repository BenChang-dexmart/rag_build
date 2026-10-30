# MVP cleaning — independent check, spec sheets AFS/BVP/DEV (2026-10-31)

rag-reviewer report, saved verbatim. Both 🟡 (afs-enc CN1/CN2 merged cells, p1 legend placement) fixed by claude_2 afterwards; verify afs-enc PASS.

---

結論：有條件通過
審核範圍：MVP PDF cleaning 規格書最終檢查（決定 21 第 4 項；spec = docs/MVP-PDF-CLEAN-PLAN.md §3、§7.5）；corpus_v2/src/afs-enc.md、bvp.md、dev.md 全部 25 頁所有表格逐格對照 pdftoppm -r 150 頁面圖（AFS p5 另以 300/600 dpi 裁切）；corpus_v2/NOTES.md「audit fixes 2026-10-31」三段與 5 個 unsure；與 scratchpad/src-after-pass2/ 的 diff。

需求核對
| # | 需求（引自 MILESTONES.md / CLEAN-PLAN §7.5） | 狀態 | 證據 |
|---|---|---|---|
| 1 | R1「the page image decides … which cell a value belongs to」；§4.3「隨機挑 10 個值，和圖片同一格比對」 | ✅ | AFS p1/2/3/5/6/11、BVP p1/2/3/5/6、DEV p1/2/3/4/7/8 全部表格逐格比對，數值、腳位、預設功能、SW2 兩表 0/1 皆與圖一致 |
| 2 | R6(a)「Merged cells: write the merged value into every cell it spans」 | ⚠️ | 已修：AFS p2 五個雙欄標籤、BVP p1 ①/③、BVP p1 電源規格表頭；未修：AFS p5 CN1 說明欄（L1–L3 合併）與 CN2 說明欄（RG1–RG2 合併）被逐行拆到各列（見發現 1） |
| 3 | R6(b) 斷字合併（`DIR-<br>OUT`） | ✅ | dev.md:49 `DIR-OUT`；bvp.md:46 本就 `RUN-OUT、<br>DIR-OUT`（印刷換行，非斷字） |
| 4 | R6(e) DEV p3 CN7 併為一張 4 欄表、依腳位排序 | ✅ | dev.md:93–121 pins 1–26 與圖 26 格逐一相符 |
| 5 | R6(f) 跨頁表重複表頭 | ✅ | afs-enc.md:105、bvp.md:50、dev.md:54 |
| 6 | §7.4 讀取順序「reading order … left before right, top before bottom」 | ⚠️ | afs-enc.md:53–64 型號說明 ①–⑤ 放在 `## 產品版本與功能` 的表之後（見發現 2） |
| 7 | R7(b) 圖中文字不寫 | ✅ | `verify.py --show bvp 4` 將 `外部24V` 列為 body，bvp.md:152 保留符合規則；三份檔案無其他圖內文字 |
| 8 | §4.1 verify exit 0 | ✅ | 三份皆 exit 0（含 C9、C10） |
| 9 | NOTES 變更紀錄與實際 diff 一致 | ✅ | diff vs src-after-pass2：afs-enc 10 格、bvp 10 格、dev 5 處，與 NOTES 三段逐項相符 |

發現
| 嚴重度 | 位置 | 問題 | 失敗情境 | 建議方向（不寫程式碼） |
|---|---|---|---|---|
| 🟡 | corpus_v2/src/afs-enc.md:148–150（p5 CN1 表）、:158–159（p5 CN2 表） | 600 dpi 裁切確認：CN1 的 說明 欄是跨 L1、L2、L3 三列的一個合併格（名稱欄的列線在欄界線止住），內容四行 `AC 主電源輸入 / 單相 110VAC:連接至 L2, L3 / 單相 220VAC:連接至 L2, L3 / 三相 220VAC:連接至 L1, L2, L3`；CN2 的 說明 欄是跨 RG1、RG2 的合併格 `回生電阻器接點 / 回生電阻器標準規格: >300Ω 100W`。md 把合併格逐行拆給各列：L1=`AC 主電源輸入<br>單相 110VAC:…`、L2=`單相 220VAC:連接至 L2, L3`、L3=`三相 220VAC:…`；RG1=`回生電阻器接點`、RG2=`回生電阻器標準規格: >300Ω 100W`。違反 R6(a)；NOTES afs-enc 段稱 p5 已逐格檢查但未列此項 | 問「AFS CN1 L2 端子是什麼」→ 只得 `單相 220VAC:連接至 L2, L3`（原文是整組說明）；問「AFS RG2 說明」→ 只得電阻規格、`回生電阻器接點` 不見 | 依 R6(a) 把四行（含 `<br>`）完整複製到 L1、L2、L3 三列；兩行完整複製到 RG1、RG2 |
| 🟡 | corpus_v2/src/afs-enc.md:53–64（p1） | 型號說明 ①–⑤（`① 產品別 / AFSD : … / ② 電源電壓 A : 110VAC …`）在頁面上是 `產品型號看法` 標題右側的表，md 卻寫在 `## 產品版本與功能` 的表之後；afs-enc.md.sections.json 顯示該段落入 line 46 標題的區段。且 BVP/DEV 同一張表都寫成 pipe table，AFS 寫成散行。pass-2 即如此，本次未改 | 以「AFS 型號 TE 代表什麼」檢索 → chunk 的標題是 `產品版本與功能`，而非 `產品型號看法`；section 導向的檢索或引用會標錯段落 | 把 ①–⑤ 移到 afs-enc.md:42 `[圖] 產品型號看法` 之後、`## 產品列表` 之前；可比照 bvp.md:16–23 寫成 4 欄表（tables.json afs-enc p1 可補 `4`） |

獨立驗證
- `python3 corpus_v2/verify.py afs-enc|bvp|dev` → 三者 exit 0
- `diff src-after-pass2/<doc>.md corpus_v2/src/<doc>.md` → afs-enc 10 格（p2 ×5、p3 ×5）、bvp 10 格（p1）、dev 5 處（p1 表頭、輸入規格拆列、DIR-OUT、p2 CAN BUS 列入表）；與 NOTES 三段一致，無未記錄改動
- `pdftoppm -r 150` 全 25 頁 + AFS p5 `-r 300`/`-r 600` 裁切 → 逐格比對；AFS p5 CN1/CN2 合併格判定以 600 dpi 線條確認
- 測試未涵蓋的輸入（抽自語料）：BVP p3 CN4 pin 6 `DIO1 / D0 (輸入)`、pin 11 `Y3/XH2+ / SPD-OUT`、pin 18 `PO-PWR` → 與圖一致；DEV p4 兩張 SW2 表 8 列 0/1 → 與圖一致（D 版 3/4=1,0；C 版 3/4=0,1）；AFS p2 電源輸入 7 列（VAC 單/三相 200 ~ 240、% -15 ~ +10、Hz 50 / 60、% ±5、VDC 390、VDC 226）→ 與圖一致；BVP p5 / DEV p7 Alarm 表 17 列 → 與圖一致
- `python3 corpus_v2/verify.py --show bvp 4` → `外部24V` 為 body，`驅動器`、`EM Brake` 等在圖框內（md 未寫）

範圍檢查：無越界（只改 src/*.md 與 NOTES.md；未動 figures.json、tables.json、verify.py）

需操作員決定：
- NOTES dev「unsure」DEV p1 型號說明 `DEV :`｜`DEV 系列(I04)…`、`F :`｜`20~70VDC` 等拆成兩欄，BVP p1 同型表卻依 R6(a) 複製到兩欄；兩種寫法值不變但不一致，要不要統一。
- NOTES dev「checker-constrained」：DEV p3 CN7 第一個資料列是重複的 `|Pin|功能|說明|預設功能|`（C3 不允許刪），DEV p2 TB1–TB4 保持兩張表（R6(e) 要求合併但 C3 擋）。是否接受 verify 的限制，或調整 C3 對重複表頭的處理。
- BVP p1 ⑤ `-` 寫入兩欄（unsure）：圖上一個 `-` 靠左，與 ①/③ 同為跨欄格的可能性高，寫法無值差，可不處理。

未檢查：AFS p4、p7–p10、BVP p4、DEV p5–p6 只有圖與段落，無表格，未逐字核對段落；build/ingest 未重跑。
