# rag-reviewer — MVP cleaning follow-up check (2026-10-31)

Verdict: 不通過 (🔴 4, 🟡 2). claude_2: Codex cell-level errors persist; switched to per-document Opus table audit against page images plus an automatic fabricated-row check (deviation from decision 19's one-follow-up limit, reported to operator).

---

# rag-reviewer — MVP PDF cleaning, follow-up after 🔴 (2026-10-31, second pass by Codex)

結論：不通過
審核範圍：MVP PDF cleaning 第二回合（決定 21 第 4 項；spec = docs/MVP-PDF-CLEAN-PLAN.md §3、§4、§7.5、§7.6b）；corpus_v2/src/{afs-enc,bvp,dev,elv,ev}.md、corpus_v2/NOTES.md、VERIFY.txt；對照 tech file/ 五份 PDF（pdftoppm -r 120，局部 -r 240）。實際看圖比對的頁：AFS p1；BVP p1；DEV p1；ELV p3、p6、p26、p27、p35、p36、p39、p40；EV p3、p8、p31、p45、p46、p49、p50、p51、p52、p54。前次 🔴/🟡 項目以 md 文字 + 文字層比對。

## 前次項目狀態

| 前次項目 | 狀態 | 證據 |
|---|---|---|
| EV p18 來源 7 No.1 轉矩限制 → D | 已修 | ev.md p18 `\|7\|1\|A1\|A2\|A2\|D\|` |
| ELV p14 來源 2 No.2~7 轉矩限制 → D | 已修 | elv.md p14 `\|2\|2 ~ 7\|D\|D\|D\|D\|` |
| ELV p39 01-03 控制模式（速度 O / Duty X） | 已修 | p39 `\|4188\|C\|○\|×\|`（但見發現 4：文字層印的是字母 O/X，被改成 ○/×） |
| ELV p39 06-01 內容/設定範圍 複製到 06-02~06-08 | 已修 | p39 06-02~06-08 列皆含 `0: NC (PULSE-INTPUT)…21: EXT-ERROR` |
| ELV p39 9.5.2 ○○ 複製到所有跨過的列 | **未修** | p39 02-01/02-15/02-16/06-01/06-09 與 p40 06-10/06-16 控制模式 欄仍空（`\|0\|C\|\|\|`）；圖中 ○○ 一格跨 02-01～09-08 |
| 表格未重建（AFS p2/p5、BVP p3、DEV p3、ELV p37、EV p26/p48） | 已修（結構層級） | 每頁 `\|---` 數：AFS p2 2、p5 7、BVP p3 4、DEV p3 3、ELV p37 4、EV p26 4、p48 3，與 tables.json 一致；BVP p3 pin 9 S0 已在 `### CN1` 之下；DEV p3 CN7 pin 5 COMI 與 pin 6 Y1_P 各自一列 |
| 圖中文字（AFS p5/p7、DEV p3/p6、BVP p4、EV p26） | 已修 | 前次列出的字串（`RS 485 - 通訊`、`L1 L2 L3 E`、`^2 1$`、`^1 8$`、`120.80`、`140 . 50`、`Duty \[%\]`…）grep 皆 0；AFS p5 僅剩 `SS_5V` 作為 CN 表格腳位名稱 |
| EV p26 公式一行、`[待確認：image shows 0.5V]`、NOTES 說法 | 已修 | ev.md p26 公式一行；p26 無 `待確認`；NOTES.md 無 `0.5V`/`image reads` |

## 需求核對

| # | 需求（引自 MVP-PDF-CLEAN-PLAN.md） | 狀態 | 證據 |
|---|---|---|---|
| 1 | §3-1 / R1「字在哪一格…看頁面圖片」；§4.3「隨機挑 10 個值，和圖片同一格比對」 | ❌ | BVP p1 電源規格 表頭兩欄對調；EV p49 01-03 速度 寫 X 圖為 O；EV p52 10.5.4 03-03~03-06、03-08 速度 寫 O 圖為 X；ELV p36 4603h/4604h/4605h 範圍 內容移到 內容 欄 |
| 2 | R2「一字不改」/ R1「Every character…from the PDF text layer of the same page」 | ❌ | elv.md p40 `06-11 (060Ah) YH 輸出功能` 與 `C.02`：`pdftotext -raw` 全份 ELV 出現 0 次（是 EV p50 的列）；ELV p39 9.5.1 文字層字母 O/X 寫成 ○/× |
| 3 | R6(a)「Never leave a spanned cell empty」、R6(f) 跨頁合併格複製 | ❌ | EV p49 06-02 內容/設定範圍 空；EV p50 06-03~06-08、06-10/06-11、09-02~09-08 內容/設定範圍 空；ELV p39-40 9.5.2 控制模式、9.5.3 速度 欄未複製 |
| 4 | R6 / C8 表格重建（tables.json） | ✅ | 五份 `verify.py <doc>` PASS；前次七頁現在都有 pipe table 且張數=tables.json |
| 5 | R3(f)/R7(b) 圖中文字不寫；分類有疑義記 NOTES `figure boxes` | ⚠️ | 前次六頁已清；但 EV p3 `1 3 2 4 5`、`Rev:C`、`L M N O P`、`A B C D E`（`verify --show ev 3` 列 `Rev:C`、`I J K L M`、`A B C D E` 為 figure text）仍在本文；EV p8 頁尾 `1 2 3 / 白 紅 黑 / 6 12 1 7 7 6 2 1 9 8 5 4 3`（verify 判 body，NOTES 無 EV p8 條目） |
| 6 | R7(a) 每張圖一行 `[圖]`（不多不少） | ⚠️ | ev.md p31 `[圖] 7.9. Multi-drive 指令列表 (CMD)`、p45 `[圖] 10. 寄存器、參數與資料一覽表`：頁面無任何圖，figures.json ev 無 p31/p45 |
| 7 | R7(d) 公式一行 | ✅ | EV p26 目標 Duty 兩條公式各一行 |
| 8 | R10 / §3-7 不確定才標 `[待確認]` | ✅ | EV p26 假 marker 已移除；剩 4 個皆為 R9 規定的 `link target not in text layer` |
| 9 | §4.1 verify exit 0 | ✅（抽查） | `python3 corpus_v2/verify.py afs-enc/bvp/dev/elv/ev` 各 PASS；VERIFY.txt 五份 PASS + `PASS build + ingest` |

## 發現

| 嚴重度 | 位置 | 問題 | 失敗情境 | 建議方向（不寫程式碼） |
|---|---|---|---|---|
| 🔴 | corpus_v2/src/elv.md p40 9.5.2：列 `\|06-11<br>(060Ah)\|YH 輸出功能\|\|\|1\|C\|O\|O\|`，以及第二組 `09-02`～`09-08` 列（`\|\|\|2\|C\|\|\|`…`\|0<br>C.02\|`） | 捏造內容：ELV p40 圖只有 06-10、06-16、09-01～09-08 各一列；`pdftotext -raw` 整份 ELV 沒有 `06-11`、`YH`、`C.02`。這些是 EV p50 的列（EV 有 YH 輸出與 C.02 標記）被貼進 ELV；09-02～09-08 因此重複兩次，第二組 內容/設定範圍 空 | 問「ELV 參數 06-11 是什麼」→ 回答 YH 輸出功能（ELV 沒有這個參數、沒有 YH 端子）；問「ELV 09-07 預設值」→ 兩列，其一帶 C.02 | 刪除整段 EV 殘留；用 ELV p40 圖逐列重寫 06-10、06-16、09-01～09-08；全檔 grep 其他文件專有字串（`YH`、`C.02`、`D.00`、`X5(XH)`）確認沒有其他跨文件污染 |
| 🔴 | corpus_v2/src/bvp.md p1 `## 電源規格` 表頭 `\|型號\|BVP-F130CP<br>BVP-F190CP\|BVPC-F130CE<br>BVPC-F190CE\|` | 欄位對調：圖中電源規格表的兩欄是 `BVP-F130CP / BVPC-F130CE`（130A 機種）與 `BVP-F190CP / BVPC-F190CE`（190A 機種）；md 用了下一張 輸入輸出 表的表頭（P/E 分欄）。結果 65 Arms、130 A 被標給 BVP-F190CP；95 Arms、190 A 被標給 BVPC-F130CE | 問「BVP-F190CP 最大連續輸出電流」→ 65 Arms（正確 95 Arms）；問「BVPC-F130CE 峰值電流」→ 190 A（正確 130 A） | 依 p1 圖改表頭為 `BVP-F130CP<br>BVPC-F130CE` / `BVP-F190CP<br>BVPC-F190CE` |
| 🔴 | corpus_v2/src/ev.md p49 10.5.1、p51 10.5.3、p52 10.5.4 控制模式 三欄 | 格值錯或空：p49 01-03 速度 寫 X（圖：速度 欄一個 O 跨 01-01～01-04）；01-02 Duty 空（圖 O）；01-02/01-04/01-14/05-01 位置 空（圖 O/O/O/O）。p51 02-10 速度 空（圖 O，跨整表）；08-07 Duty 寫 X（圖 O）、位置 空（圖 X）；08-11 Duty/位置 空（圖 O/X）。p52 03-02 Duty 寫 O（圖：承 p51 的 X）；03-03～03-06、03-08 速度 寫 O（圖：一個 X 跨 03-03～03-08）；03-07 Duty 空（圖 O）；08-09 Duty 寫 O（圖空白） | 問「EV 01-03 馬達無載最高轉速在速度模式有效嗎」→ X（正確 O）；問「EV 03-05 調整轉矩限制上限在速度模式有效嗎」→ O（正確 X）；同一錯誤型態前次已在 ELV p39 標 🔴，EV 對應頁沒有同步修 | 以 240 dpi 局部圖逐格重排 p49～p53 全部 控制模式 欄；合併格依 R6(a) 複製 |
| 🔴 | corpus_v2/src/ev.md p49 06-02、p50 06-03～06-08、06-10/06-11、09-02～09-08；elv.md p39 02-01/02-15/02-16/06-01/06-09、06-07/06-08、p40 06-10/06-16、9.5.3 02-03/02-10/08-01/08-11 | 合併格未複製或放錯列：EV p49 06-02 內容/設定範圍 空（圖：與 06-01 同一格）；EV p50 06-03～06-05 內容 空、06-03～06-08 設定範圍 空（圖：`8: ALM-RST…21: EXT-ERROR` 一格跨 06-02～06-08）、06-07/06-08 內容 空（圖：`虛擬輸入…請勿將…` 跨 06-06～06-08）、06-10/06-11 內容/設定範圍 空、09-02～09-08 內容/設定範圍 空。ELV p39 9.5.2 ○○ 只寫在 06-02～06-08，02-01/02-15/02-16/06-01/06-09 與 p40 06-10/06-16 空（圖：一格跨 02-01～09-08）；ELV p39 06-07 內容 寫成 `直接輸入端子…<br>虛擬輸入…<br>請勿將…`、06-08 只有 `直接輸入端子…`（240 dpi 裁圖：`直接輸入端子…` 止於 06-06，`虛擬輸入…請勿將…` 是 06-07/06-08 共用格）；ELV p40 9.5.3 速度 欄只在 02-02/02-14/08-07 寫 O，其餘空（圖：一個 O 跨整表）。另 ELV p39 9.5.1 文字層印字母 O/X（p39 文字層 PUA 只有 U+F081×3、U+F0CE×1），md 改成 ○/×，違反 §3-2「不把 O 改成 ○」 | 問「EV 06-04 X4 輸入功能的設定範圍」→ 列空白，無證據；問「ELV 06-08 AOI2 的內容」→ 得到 `直接輸入端子…`（正確 `虛擬輸入…請勿將 START/STOP…`）；問「ELV 02-15 在 Duty 模式有效嗎」→ 空 | 這是前次 🔴 第 3 項「○○ 複製到每一列」的未修部分加 EV 同型頁；依 R6(a)/(f) 把每個跨列格的值寫進所有列，含跨頁；p39 9.5.1 依 R2 保留字母 |
| 🟡 | corpus_v2/src/ev.md p3（`1 3 2 4 5`、`標籤 說明`…`Rev:C`、`L M N O P`、`A B C D E` 等 2.4 標籤碎片）、p8 頁尾 17 行（`1 2 3`×2、`白`、`紅`、`黑`、`6`、`12`、`1`、`7`、`7`、`6`、`2`、`1`、`9`、`8`、`5`、`4`、`3`）；NOTES.md `figure boxes` | 圖中文字寫進本文：p3 的 `Rev:C`、`A B C D E` 等 `verify --show ev 3` 已判為 figure text 卻仍在 md；p8 的接頭腳號/線色是圖中標籤，verify 因 figures.json 只框概觀圖而判 body，但 NOTES `figure boxes` 沒有 EV p8/p3 條目（R7(b) 要求記錄） | 「EV CN6 腳位」chunk 尾端是 `6 12 1 7 7 6 2 1 9 8 5 4 3` 無上下文數字串；p3 2.4 chunk 以 `或 / Rev:C / 或 / L M N O P` 碎片開頭 | 刪除 p3 已判 figure 的字串；p8 依 R7(b) 寫 NOTES figure boxes（框由 claude_2 補 figures.json） |
| 🟡 | ev.md p31 `[圖] 7.9. Multi-drive 指令列表 (CMD)`、p45 `[圖] 10. 寄存器、參數與資料一覽表`；ev.md p3 2.3 表頭 `\|項目\|…\|` 與 2.2 型號表重複表頭列 `\|①\|產品別\|…\|`×2；dev.md p1 基本規格 表頭 `\|型號\|規格\|`、`DIR-<br>OUT`；elv.md p36 4603h/4604h/4605h；ev.md p46 000Ch/000Dh/000Eh/000Fh 第 3 列 | 小量捏造/錯格：p31、p45 頁面無任何圖，figures.json ev 無 p31/p45，`[圖]` 行是憑空加的；`項目`、`規格` 不是該表印的表頭字；EV p3 型號表第一列與表頭完全相同（重複列）；DEV p1 `DIR-` + `OUT` 是 R6(b) 明文要合併的例子；ELV p36 圖中 `-32767 ~ +32768 r/min / +: 正轉 -: 反轉 / 0: 停止` 與 4605h 的 Bit 表都在 範圍 欄且跨 4603h/4604h，md 把它們放進 內容 欄、4604h/4605h 範圍 空；EV p46 `Index/StepH`/`Step/StepL` 圖在 內容 欄，md 併進 範圍 欄 | 查「DIR-OUT」檢索不到 DEV p1；問「ELV 4604h 馬達轉速 範圍」→ 空 | 刪假 `[圖]` 行與重複表頭列；表頭用空格或印的字；依圖歸位格子 |

## 獨立驗證

- `python3 -m py_compile corpus_v2/build.py corpus_v2/verify.py` → compiled
- `python3 corpus_v2/verify.py <afs-enc|bvp|dev|elv|ev>` → 五份皆 PASS（與 VERIFY.txt 相同的統計）；未跑無參數全量（會在 rag/ 內寫 build 輸出）
- `pdftotext -raw ELV…pdf - | grep -c 06-11` → 0；`grep C\.02` → 0；elv.md p40 有 `06-11 (060Ah) YH 輸出功能` 與 `C.02`×2 → 捏造（EV p50 內容）
- `pdftotext -raw -f 39 -l 39 ELV…pdf` PUA 計數 → U+F081×3、U+F0CE×1；elv.md p39 9.5.1 五列寫 ○/×（圖印字母 O/X）→ R2 不變量不成立
- `pdftoppm -r 120 -f 1 -l 1 BVP…pdf` → 電源規格 表頭 `BVP-F130CP/BVPC-F130CE` | `BVP-F190CP/BVPC-F190CE`；bvp.md 為 `BVP-F130CP/BVP-F190CP` | `BVPC-F130CE/BVPC-F190CE`
- `pdftoppm -r 240 -f 39 -l 39 -x 250 -y 2250 -W 1750 -H 450 ELV…pdf` → 06-07/06-08 內容 同一格 `虛擬輸入…請勿將…`；`直接輸入端子…` 止於 06-06
- `pdftoppm -r 240 -f 52 -l 52 -x 300 -y 170 -W 1900 -H 1050 EV…pdf` → 10.5.4 速度 X 跨 03-03～03-08、Duty O 跨 03-03～03-08、08-09 速度 O / Duty 空；ev.md 全部不符
- `python3 corpus_v2/verify.py --show ev 3` → figure text 含 `Rev:C`、`I J K L M`、`A B C D E`；ev.md p3 本文含 `Rev:C`、`A B C D E`
- 每頁 `|---` 統計（AFS p2/p5、BVP p3、DEV p3、ELV p37、EV p26/p48）→ 2/7/4/3/4/4/3，與 tables.json 一致
- 前次圖中文字字串 grep（AFS p5/p7、DEV p3/p6、BVP p4、EV p26）→ 0（AFS p5 `SS_5V` 僅在 CN 表列內）
- 測試未涵蓋的輸入（由語料抽）：BVP p1 電源規格 表頭（錯）；ELV p40 06-11 列（捏造）；EV p52 03-07 控制模式（錯）；EV p8 CN6 表後的腳號串（圖中文字）；ELV p26/p27、EV p31/p45/p54 表格值抽 10 格（與圖一致）
- `git status --short` → corpus_v2/ 仍為未追蹤；本次審核未改任何檔案

範圍檢查：無越界（未見 LLM/embedding；build.py/verify.py/figures.json/tables.json 依任務說明為 claude_2 檔案，未審內容）

需操作員決定：
- R6(f) 跨頁斷列的 名稱 欄：EV p50 `06-02` 第二段 名稱 空（spec 說「Other cells hold only the text printed on that page」），但 ELV p40 `06-10` 第二段把 p39 的 內容 一併複製；兩份文件做法不同，spec 沒說 名稱 是否算「identifying cell」。
- ELV p39 9.5.1 / EV p49 等頁，文字層以字母 O/X 印有效性（非 PUA）：R2 要保留字母，R4 說 p37/p39/p48/p49 的有效性記號寫 ○/×；兩條規則對同一頁衝突，Codex 選了 ○/×。

未檢查：EV p53、ELV p37/p38/p41/p42 與其他未列在 §4.3 的頁；前次 🔴 第 4 項七頁的逐格值（只確認表已重建與兩個腳位）；無參數 `verify.py` 全量 + build/ingest（VERIFY.txt 記 PASS）；build.py 切 chunk 的結果。
