# rag-reviewer — MVP PDF cleaning spot check (2026-10-31)

Verdict: 不通過 (🔴 5, 🟡 1). claude_2: all sent back to Codex with a whole-corpus sweep for the same two patterns (tables not rebuilt, figure text in body); one follow-up check after.

---

結論：不通過
審核範圍：MVP PDF cleaning（決定 21 第 4 項；spec = docs/MVP-PDF-CLEAN-PLAN.md §3、§7.5、§4.3）；corpus_v2/src/{afs-enc,bvp,dev,elv,ev}.md、corpus_v2/NOTES.md、VERIFY.txt、figures.json、verify.py --show；對照 tech file/ 五份 PDF 以 pdftoppm -r 120（局部 -r 240/300）渲染。實際看圖比對的頁：AFS p2、p5、p7；BVP p3、p4；DEV p3、p4、p6；ELV p14、p37、p39、p40；EV p18、p26、p48（含 5 個 [待確認] 與三個多出字元最多的頁）。

需求核對
| # | 需求（引自 MVP-PDF-CLEAN-PLAN.md） | 狀態 | 證據 |
|---|---|---|---|
| 1 | §3-1 / R1「字在哪一格…看頁面圖片」；§4.3「每頁隨機挑 10 個值，和圖片同一格比對」 | ❌ | EV p18 第 7 組 No.1 轉矩限制：md 寫 VR，圖為 D；ELV p14 第 2 組 No.2~7 轉矩限制：md 寫 VR2，圖為 D；ELV p39 01-03 控制模式：md `|X||`，圖為 速度 O / Duty X |
| 2 | R6(a)「合併格要複製到它跨過的每一格…Never leave a spanned cell empty」 | ❌ | ELV p39 06-02～06-08 設定範圍欄全空（`|06-02<br>(0601h)|X2 輸入功能|||13|C|||`）；9.5.1 01-02、05-01 控制模式空；9.5.2 ○○ 只寫在 02-01 列 |
| 3 | R6 表格：R6(e) DEV p3 CN7 併成 4 欄 1–26；R6(h) ELV p14/27-28/31-34、EV p8/18/31… 依圖重排；§4.3 指定頁 | ❌ | AFS p5（7 張表）、AFS p2 控制規格、BVP p3（4 張）、DEV p3（3 張，CN7 未併）、ELV p37（3 張）、EV p26、EV p48 全是 pdftotext 原始順序，無任何 `|` 表格；elv 44 頁有 34 頁、ev 58 頁有 41 頁沒有任何表格 |
| 4 | R3(f)/R7(b)「圖中文字不寫」（操作員 2026-10-30） | ❌ | AFS p5 寫入 `RS 485 - 通訊連接器`、`L1 L2 L3 E`、`1 W NC 2`、`12 6`/`7 1`、`2 SS_5V SS_5V 1`；AFS p7 `2 1`/`ON`；DEV p3 `1 8`×2、`1 2 25 26`；DEV p6 全部尺寸數字（`10.2 Max.`…`120.80 ±0.50`）；BVP p4 `140 . 50 max .`、`116 +/- 0.20`；EV p26 `Duty [%]` |
| 5 | R7(b)「classification looks wrong → record page and reason in NOTES.md under figure boxes」 | ❌ | `grep -n "figure boxes" corpus_v2/NOTES.md` 無結果；verify --show dev 6 的圖框只涵蓋 185.0/172.5 等 6 個值，其餘尺寸被當 body |
| 6 | R7(d) 公式寫成一行 | ❌ | EV p26 目標 Duty 公式拆成 8 行碎片，夾著 `(ID:03-07) (ID:03-08)`、`Duty [%]` |
| 7 | R10 / R1「不確定就標 [待確認]，不可以猜」 | ⚠️ | ev.md:1603 `[待確認：image shows 0.5V]`；300 dpi 圖片印的是 `0.0.5V`，與文字層相同；NOTES.md「image reads 0.5V」不實 |
| 8 | R4 glyph table（○ × ①–⑥） | ✅（抽查頁） | EV p48 文字層 F081×3/F0CE×3 ↔ md ○×3/××3；EV p49 1/1；ELV p39 文字層 F081×3/F0CE×1 ↔ md p37+p39 ○4/×4 |
| 9 | R5 標題 | ✅（抽查頁） | EV p18 `### 5.3.` / `#### 5.3.1.`、ELV p39 `### 9.5.` / `#### 9.5.1.`、DEV p4 四個 `###` 與圖一致 |
| 10 | §4.1 verify.py exit 0 | ✅ | VERIFY.txt 五份 PASS；但 §4.2 已載明 C3/C4 只看字元是否存在，查不出格位錯、表未建、漏複製 |

發現
| 嚴重度 | 位置 | 問題 | 失敗情境 | 建議方向 |
|---|---|---|---|---|
| 🔴 | corpus_v2/src/ev.md p18 第一張表，列 `|7|1|A1|A2|A2|VR|` | 轉矩限制格值錯：PDF（240 dpi 局部）第 7 組只有 No.0 是 VR，No.1 與 No.2~7 共用合併格 D | 問「EV 運轉資料來源 7、運轉資料 No.1 的轉矩限制設定方式」→ 答 VR，正確為 D | 依圖重寫該列；同頁其他合併格已核對無誤 |
| 🔴 | corpus_v2/src/elv.md p14 第一張表，列 `|2|2 ~ 7|D|D|D|VR2|` | 轉矩限制格值錯：PDF 第 2 組 VR2 只跨 No.0、No.1，No.2~7 為 D | 問「ELV 來源 2、No.2~7 轉矩限制」→ 答 VR2，正確為 D | 依圖重寫該列 |
| 🔴 | corpus_v2/src/elv.md p39 9.5.1 列 01-01/01-02/01-03/05-01；9.5.2 列 06-02～06-08、02-01 | (a) 01-03 的 X 放進 速度 欄、Duty 欄空（圖：速度 O、Duty X）；01-01 寫 `O|O` 但圖的速度欄 O 是跨整張表的合併格，Duty 欄 O 跨 01-01/01-02；(b) 06-01 的 設定範圍（0: NC…21: EXT-ERROR）與 內容 未複製到 06-02～06-08；9.5.2 控制模式 ○○ 只在 02-01 列；01-02、05-01 控制模式空 | 問「01-03 馬達無載最高轉速在速度控制模式有效嗎」→ 讀到 X（無效），正確為 O；問「06-03 X3 輸入功能的設定範圍」→ 該列空白，無證據 | 依 R6(a) 把合併格複製到每一列；用圖重排 控制模式 兩欄 |
| 🔴 | corpus_v2/src/afs-enc.md p2（控制規格）、p5（全部 7 張表）；bvp.md p3（4 張）；dev.md p3（CN5/CN6、CN8、CN7）；elv.md p37（9.3.3、9.3.4、9.4）；ev.md p26（4 張）、p48 | 表格沒有重建，仍是 pdftotext 原始順序，沒有任何 `|` 表格列；BVP p3 的 CN1 腳位 12 列落在 `### CN4 IO 與控制電源連接器` 之後；DEV p3 CN7 左右兩半逐行交錯（`1 X0 … START/STOP 2 Y0_P … ALM-OUT`）；AFS p5 L2/L3 列與其 說明 分離（`三相 220VAC:連接至 L1, L2,\nL3\nL2\nL3`）。verify.py 偵測不到（C2 只檢查已存在的 `|` 列；VERIFY.txt afs-enc tables=9 全在 p1/p2/p3/p6/p11） | 問「BVP CN1 第 9 腳 S0 是什麼」→ 證據 chunk 的標題是 CN4；問「DEV CN7 第 5 腳 COMI 預設功能」→ 行內混著第 6 腳 Y1_P 的內容；問「ELV 3305h 是什麼」→ 無列結構 | 以 R6 重做這些頁；elv 34/44 頁、ev 41/58 頁沒有任何表格，需逐頁核對哪些頁本來就無表 |
| 🔴 | corpus_v2/src/afs-enc.md p5、p7；dev.md p3、p6；bvp.md p4；ev.md p26；corpus_v2/figures.json；NOTES.md | 圖中文字被寫進本文：AFS p5 概觀圖 callout（`RS 485 - 通訊連接器`、`CN7 I O / 連接器`、`內部設定器( ) VR`）、腳位碎片（`L1 L2 L3 E`、`RG1 RG2`、`1 W NC 2`、`3 U V 4`、`12 6`/`7 1`、`2 SS_5V SS_5V 1`）；AFS p7 `2 1`/`ON`；DEV p3 `1 8`、`1 8`、`1`/`2`/`25`/`26`（verify --show dev 3 已判為 figure text 仍寫入）；DEV p6 兩張尺寸圖的全部數字；BVP p4 `140 . 50 max .`、`116 +/- 0.20`；EV p26 軸標 `Duty [%]`。figures.json 對 DEV p6 只框到 185.0/172.5 等 6 個值，NOTES.md 沒有 `figure boxes` 段 | 問「DEV 安裝孔距」→ 回傳 `120.80 ±0.50` 等無上下文的數字串，操作員 2026-10-30 已決定不收錄；AFS p5 chunk 前半是 callout 碎片 | 補 figures.json 框（或依 R7(b) 記 NOTES figure boxes）後刪除；verify C3/C4 對單一數字、重複數字無法攔截，不能靠它 |
| 🟡 | corpus_v2/src/ev.md:1603 `設定電壓 0.0.5V[待確認：image shows 0.5V]`；NOTES.md ev「image reads 0.5V」 | 300 dpi 圖片印的就是 `0.0.5V`，與文字層一致；marker 與 NOTES 的「圖片顯示 0.5V」是捏造的差異 | 下游若依 marker 改成 0.5V，就偏離原文；同頁公式也未依 R7(d) 寫成一行 | marker 改為不確定的真實理由或移除；公式依 R7(d) 重寫 |

獨立驗證
- `python3 -m py_compile corpus_v2/build.py corpus_v2/verify.py` → compiled
- `pdftoppm -r 240 -f 18 -l 18 -x 250 -y 1360 -W 1950 -H 200 EV…pdf` → 第 7 組：No.0 VR；No.1 與 No.2~7 共用 D（md 寫 VR）
- `pdftoppm -r 240 -f 14 -l 14 -x 250 -y 920 -W 1950 -H 160 ELV…pdf` → 第 2 組：No.0/1 VR2；No.2~7 D（md 寫 VR2）
- `pdftotext -layout -f 39 -l 39 ELV…pdf` + 120 dpi 圖 → 01-03 列 `100 ~ 65535 r/min 4188 C X`，X 在最右（Duty）欄；md 放在 速度 欄
- `pdftotext -raw` PUA 計數 vs md ○× 計數（EV p48 3/3、p49 1/1、ELV p39 3/1）→ 一致（不變量成立）
- `python3 corpus_v2/verify.py --show dev 3 / dev 6 / bvp 4 / afs-enc 7` → dev 3 的 `1 8` 等被判 figure text 但 md 仍有；dev 6 圖框只含 6 個值，其餘尺寸判為 body
- `pdftoppm -r 300 -f 26 -l 26 EV…pdf` → 圖片印 `0.0.5V`，非 0.5V
- 每頁 `|---` 統計 → afs-enc p4/p5/p7–p10 0 表；bvp p2–p4 0 表；dev p2/p3/p5/p6 0 表；elv 34 頁、ev 41 頁 0 表
- `grep -n "figure boxes" corpus_v2/NOTES.md` → 無
- 測試未涵蓋的輸入（§4.3 以外、由語料抽）：ELV p40 06-16 巢狀 bit 表（與圖一致）、EV p48 ○× 格、DEV p4 兩張 SW2 表（與圖一致：D 版 3/4→1,0；C 版 3/4→0,1）

範圍檢查：無越界（未見 LLM/embedding；build/verify 未改動的部分未審）

需操作員決定：
- R6(f) 跨頁斷列的寫法：elv.md p40 列 06-10 把 p39 的 內容 與設定範圍 0–5 一併複製（合併格跨頁），spec R6(a)「複製合併格」與 R6(f)「第二段只寫該頁印的字」互相衝突；本次不列為發現。
- 五份檔案有大量頁面只是原始文字層（見 🔴 第 4 項）；是否要求 Codex 以 §7.6 重跑全部頁，或只重做 §4.3 列表頁。

未檢查：§4.3 名單中的 AFS p1、BVP p1、DEV p1、ELV p3/p6/p26/p27/p35/p36/p43、EV p3/p8/p31/p45/p46/p49–p52/p54（時間盒內未逐頁比對）；未跑完整 `verify.py`（會在 rag/ 內寫 build 輸出）；build.py/ingest 的 chunk 切分未審。
