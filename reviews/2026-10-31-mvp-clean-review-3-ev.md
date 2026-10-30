# MVP cleaning — independent check, EV (2026-10-31)

rag-reviewer report, saved verbatim. Correction 06:15: only the p47 🟡 is fully fixed. p49/p50 06-01~06-08 range: p50 rows now carry the full 0~21 list, but p49 rows 06-01 (X1) and 06-02 keep only 0~7, because verify C4 checks numbers per page only; X1 has no p50 continuation row, so X1's range stays incomplete. Open item for the operator (allow adjacent-page numbers in C4 for continued tables, as C9 does). See corpus_v2/NOTES.md.

---

結論：有條件通過
審核範圍：決定 21 MVP PDF cleaning（spec = docs/MVP-PDF-CLEAN-PLAN.md R1–R8、§1.4）；corpus_v2/src/ev.md（p3、p8、p30、p46、p47、p48–p53）、corpus_v2/NOTES.md「audit fixes 2026-10-31 (ev)」；對照 tech file/EV-UserManual_UM-01-S0271.pdf 以 pdftoppm -r 300 渲染之頁面圖（p52 控制模式 欄與 p51 頁尾另做 300 dpi 裁圖）。

## review-2 EV 項目狀態

| review-2 項目 | 狀態 | 證據 |
|---|---|---|
| p49 10.5.1 控制模式（01-03 速度 X→O、01-02 Duty、01-02/01-04/01-14/05-01 位置） | 已修 | ev.md:2570-2576 01-01 O/O/X、01-02 O/O/O、01-03 O/X/X、01-04 O/O/O、01-06 O/O/O、01-14 X/X/O、05-01 O/O/O；與 p49 圖逐格一致 |
| p51 10.5.3 02-10 速度、08-07 Duty/位置、08-11 Duty/位置 | 已修 | ev.md:2619 02-10 O/O/X、:2624 08-07 O/O/X、:2625 08-11 O/O/X；圖：速度 O 跨整表，Duty 08-07/08-11 O，位置 X |
| p52 10.5.4 03-02 Duty、03-07 Duty | 已修 | ev.md:2644 03-02 O/X、:2649 03-07 X/O；圖一致 |
| p52 10.5.4 03-03～03-06 速度（review-2 說 X）、08-09 Duty（review-2 說空白） | **修正者正確，review-2 誤判** | 300 dpi 裁圖（x 1750–2400, y 220–1370）：速度 欄的 X 格邊框只圍 03-07～03-08；03-01～03-06 是無上邊框的空格，承 p51 整表跨列的 O（p51 頁尾裁圖：速度 O 一格跨 02-04～03-01，頁底無封閉線）。Duty 欄：03-01～03-02 空格承 p51 的 X；O 一格從 03-03 跨到 08-09（03-08/08-09 之間的橫線只到 速度/Duty 欄界 x≈470，Duty 欄沒有分格線）。ev.md 03-03～03-06 O/O、08-09 O/O 正確 |
| p49/p50 10.5.2 合併格（06-02 內容/設定範圍、06-03～06-08、06-10/06-11、09-02～09-08） | 部分修 | 06-03～06-08 內容、06-10/06-11、09-02～09-08 已填（ev.md:2593-2611，值與 p50 圖一致）；但 設定範圍 跨頁合併格只各寫半邊，見 發現 1 |
| p3 圖中文字（`1 3 2 4 5`、`Rev:C`、`L M N O P`、`A B C D E`） | 已修 | `grep -c "Rev:C"` → 0；`grep -c "A B C D E\|L M N O P\|E F G H I"` → 0 |
| p8 頁尾 17 行圖中標籤 | 大致修 | `grep -c "6 12 1 7"` → 0；CN3 段落仍殘 `1 2 3` ×2（ev.md:211、:215，圖中 CN3 腳號），不改答案，不列發現 |
| p31/p45 假 `[圖]` | 已修 | `grep -c "\[圖\] 7.9\|\[圖\] 10\. "` → 0 |
| p3 2.3 表頭 `項目`、2.2 重複表頭列 | 已修 | ev.md:65 `|驅動器型號|EVDR-K045CQ□|EVDR-N045CQ□|`；:55-61 空表頭 + ①～⑤ 五列，與圖一致 |
| p46 000Ch～000Fh 第 3 列 `Index/StepH` 歸位 | 已修 | ev.md:2440/2443/2446/2449 內容 含 `Index/StepH`／`Step/StepL`，範圍 `Index or StepH`／`Index or StepL`；與 p46 圖一致 |

## 需求核對

| # | 需求（引自 MVP-PDF-CLEAN-PLAN.md） | 狀態 | 證據 |
|---|---|---|---|
| 1 | R1「字在哪一格…看頁面圖片」/ §4.3 逐格比對 | ⚠️ | ○/X 格 p48–p53 抽 60+ 格全部一致；p30、p3、p46 值一致；p47 4603h/4604h 範圍 合併格放錯欄（發現 2） |
| 2 | R6(a)「Never leave a spanned cell empty」、R6(f) 跨頁合併格「value is copied into the row on both pages」 | ⚠️ | p49/p50 設定範圍 一格跨 06-01～06-08（圖：初始值 欄每列有分線，設定範圍 欄 06-01/06-02 間無分線、頁底無封閉線、p50 頂無上線）；ev.md 06-01/06-02 只寫 0～7，06-03～06-08 只寫 8～21（發現 1）；p47 4604h 範圍 空（發現 2） |
| 3 | §1.4 / R7：圖中文字不寫、每圖一行 `[圖]` | ✅ | p3/p31/p45 相關字串 grep 0；p8 殘 `1 2 3` ×2 為圖中腳號但無答案影響 |
| 4 | R2 一字不改 / 不捏造 | ✅ | p53 09-16 bit 0/1 一格僅 `Parity`，md 照印 + `[待確認]`；p52 `Overfow` 照印；p3 版本表三列與圖一致 |
| 5 | §4.1 verify exit 0 | ✅ | `python3 corpus_v2/verify.py ev` → PASS |

## 發現

| 嚴重度 | 位置 | 問題 | 失敗情境 | 建議方向（不寫程式碼） |
|---|---|---|---|---|
| 🟡 | ev.md p49 :2587-2588（06-01、06-02）與 p50 :2592-2598（06-02 續列、06-03～06-08）設定範圍 欄 | 跨頁合併格只寫各頁印的半邊。圖：設定範圍 欄 06-01～06-08 是一格（p49 內 06-01/06-02 間沒有分線、頁底無封閉線；p50 8:～21: 從頁頂無上線接續到 06-08），完整值是 0～21 共 15 項。md 06-01/06-02 只有 0～7，06-03～06-08 只有 8～21。R6(f) 寫「Cells that are merged across the break…their value is copied into the row on both pages」 | 問「EV 06-01 X1 輸入功能可以設定哪些值」→ 只得 0～7，漏 14: SERVO-EN、17: STOP 等；問「X3 (06-03) 可以設成 START/STOP 嗎」→ 列中沒有 1: START/STOP | 把 0～21 完整清單寫進 06-01～06-08 八列（兩頁都寫）；若 claude_2 認為 R6(f)「Other cells hold only the text printed on that page」應優先，列為操作員決定，但現狀對客戶答案是缺項 |
| 🟡 | ev.md p47 :2472-2474（4603h、4604h、4605h） | 合併格放錯欄、未複製。圖：範圍 欄一格跨 4603h/4604h 內容為 `-32767 ~ +32768 r/min / +: 正轉 -: 反轉 / 0: 停止`；4605h 的 Bit 表在 範圍 欄。md 把 `+: 正轉 -: 反轉 / 0: 停止` 放進 4603h 內容，4604h 範圍 空；4605h Bit 表放進 內容，範圍 空。review-2 對 ELV p36 同型頁已標 🟡，EV p47 這次列為「changed table」但沒同步修 | 問「EV 4604h 馬達轉速 的範圍／單位」→ 空，無證據（正確 -32767 ~ +32768 r/min） | 4603h/4604h 範圍 都寫完整三行；4605h Bit 表移回 範圍 |

## 獨立驗證

- `pdftoppm -r 300 -f N -l N -png …EV…pdf` p3/p8/p30/p46/p47/p48–p53 → 11 頁圖；另 `-x 1750 -y 220 -W 650 -H 1150` p52、`-x 1750 -y 2900 -W 650 -H 600` p51 裁圖
- p52 裁圖 → 速度 欄：03-01～03-06 空格（上承 p51）、X 格邊框僅圍 03-07～03-08、08-09 O；Duty 欄：03-01～03-02 空格（承 X）、O 一格跨 03-03～08-09 → 修正者對 03-03～03-06 速度 O 與 08-09 Duty O 的判讀正確
- ○/X 格逐格比對（md vs 圖）：p48 10.4 五列×2 欄（10 格）、p49 10.5.1 七列×3（21）、p49 10.5.2 四列×3（12）、p51 10.5.3 九列×3（27）、p51/p52 10.5.4 十六列×2（32）、p52 10.5.5 八列×3（24）、p52/p53 10.5.6 八列×2（16）→ 全部一致（≥25 格要求達成）
- 初始值 抽查：p49 01-03 4188、01-14 2500；p50 06-04 8、06-16 65535、09-04 6；p51 02-05 708、08-03 100；p52 03-05 2000、05-07 3000；p53 09-16 0/D → 皆與圖一致
- p30 7.7：表頭 `Modbus|訊息|代碼範例|Byte|說明`、CRC 列 `CRC|CRC|-|2`、SubID3～DATA4-2 八列 說明 複製 → 與圖一致；7.8 `從站位址|ID|01h`、`功能碼|FC|66h 或 67h` 一致
- p3 2.3：六列值（4 – 10、1000 – 4000 RPM、24/48 VDC、150 W / 200 W / 350 W、~ 750 W、馬達型號）與圖一致
- `grep -c "Rev:C"`、`"A B C D E\|L M N O P\|E F G H I"`、`"\[圖\] 7.9\|\[圖\] 10\. "`、`"6 12 1 7"` → 0/0/0/0
- `sed -n 2587p | grep -c "8: ALM-RST"` → 0；`sed -n 2593p | grep -c "1: START/STOP"` → 0（發現 1 的證據）
- `python3 corpus_v2/verify.py ev` → PASS（tables 145, table_rows 995, uncertain 5）
- `git status --short corpus_v2` → `?? corpus_v2/`；本次審核未改任何檔案
- 測試未涵蓋的輸入（語料抽）：p52 08-09 Duty（修正者 vs review-2 爭議格）；p50 06-16 初始值/設定範圍；p47 4604h 範圍（發現 2）；p53 09-16 bit 表；p8 CN2 pin 3 `磁剎車接點+`（照印）

範圍檢查：無越界（只動 ev.md 與 NOTES.md；未見 LLM/embedding 產物；未取用 ELV PDF 內容）

需操作員決定：
- R6(f) 兩句互相牽制：「merged across the break…copied into the row on both pages」vs「Other cells hold only the text printed on that page」。EV p49/p50 設定範圍 合併格（發現 1）修正者採後者；若操作員認可「每頁只寫該頁印的字」，發現 1 降為紀錄，但客戶答案仍缺項。
- p50 `06-02` 續列（ev.md:2592）：PDF p50 沒有印 06-02 任何字，該列是依 R6(f) 加的；留或刪由 claude_2/操作員定（不影響值）。

未檢查：p3 2.4 段落中殘留的圖內標籤字（`標籤 說明`、`或`×3），p8 `1 2 3`×2，p50 06-16 Bit 表被放在 設定範圍 而非 內容（值未變、不影響答案）；EV 其他未列頁；build/ingest 切 chunk 結果。
