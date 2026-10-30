# MVP cleaning — independent check, ELV (2026-10-31)

rag-reviewer report, saved verbatim. The 🔴 (09-16 bit numbers, p42 and p29) fixed by claude_2 afterwards from the PDF text layer (see corpus_v2/NOTES.md).

---

# rag-reviewer — ELV final check after audit fixes (2026-10-31)

結論：不通過
審核範圍：決定 21 MVP PDF cleaning（spec = docs/MVP-PDF-CLEAN-PLAN.md §7.5 R1–R8、§1.4）；corpus_v2/src/elv.md、corpus_v2/NOTES.md「audit fixes 2026-10-31 (elv)」、reviews/2026-10-31-mvp-clean-review-2.md ELV 項目；對照 `pdftoppm -r 300` 頁面圖 p7、p25、p34、p36、p37、p39、p40、p41、p42（+ p10 上半，用於排除）。

## 前次（review-2）ELV 項目狀態

| 前次項目 | 狀態 | 證據 |
|---|---|---|
| p40 EV 殘留列（06-11 YH、第二組 09-02~09-08、C.02） | 已修 | elv.md p40（L2103–2118）只有 06-10、06-16、09-01~09-08 各一列；`grep -c -E "YH|C\.02|D\.00|AOI3|06-11|OUT1" elv.md` → 0；與 p40 圖列數一致 |
| p39–40 9.5.2 ○○ 未複製到 02-01/02-15/02-16/06-01/06-09/06-10/06-16 | 已修 | p39 各列 `\|C\|○\|○\|`；p40 06-10 `○\|○`、06-16 與 09-01~09-08 `O\|O`（圖：p40 控制模式 欄一個 O 位於 06-16~09-08 中點 y≈672/2000） |
| p39 06-07/06-08 內容 | 已修 | 兩列皆 `虛擬輸入…請勿將 START/STOP, FWD, REV 功能分配給此端子。`；圖中 `直接輸入端子…` 止於 06-06 |
| p40 9.5.3 速度 欄只在 3 列有 O | 已修 | 9 列皆 O；Duty O/O/O/O/O/X/X/O/O 與圖的四個合併格一致 |
| p39 9.5.1 文字層字母 O/X 被寫成 ○/× | 已修 | 五列 速度 O；Duty O、O、X、`O<br>O`、`O<br>O`；圖 01-04/05-01 共用格確實印兩個 O |
| p36 4603h/4604h/4605h 範圍 放錯欄 | 已修 | 4603h/4604h 範圍 皆 `-32767 ~ +32768 r/min<br>+: 正轉 -: 反轉<br>0: 停止`；4605h Bit 表在 範圍 欄，與圖一致 |
| p25 `定義依此推類` | 已修 | 8 列皆 `定義依此類推`，與圖相同 |
| p7 `15X` | 已修 | 改為 `1`（電位器段後）與 `X5`（SINK 句後）；兩者為圖中標籤但 verify 判 body，NOTES figure boxes 已記；不影響客戶答案 |

## 發現

| 嚴重度 | 位置 | 問題 | 失敗情境 | 建議方向（不寫程式碼） |
|---|---|---|---|---|
| 🔴 | corpus_v2/src/elv.md L2177（p42 9.5.6 列 `09-16 (090Fh) RS-485 通訊設定`，內容 欄巢狀 Bit 表） | Bit 編號錯位：md 寫 `0 Modbus Protocol<br>1 Parity<br>2 Stop Bits<br>3 Data Bits<br>4 例外應答格式<br>5 6 ~ 16 保留`；p42 圖與文字層（`pdftotext -raw`：`1`、`2`、`Parity`）為 Bit `1 2` Parity、`3` Stop Bits、`4` Data Bits、`5` 例外應答格式、`6 ~ 16` 保留。`5 6 ~ 16 保留` 是不存在的列（R1/R2 違反），Stop Bits/Data Bits/例外應答格式 各少 1 | 問「ELV 09-16 的 Stop Bits 是哪個 bit」→ 2（正確 3）；問「09-16 bit 5 是什麼」→ 保留（正確 例外應答格式）；問「Parity 佔哪些 bit」→ 1（正確 1、2） | 依 R6(d) 用 p42 圖重寫巢狀列：`1 2 Parity`（或依 R6(b) 的合併寫法）、`3 Stop Bits`、`4 Data Bits`、`5 例外應答格式`、`6 ~ 16 保留`；同一張表在 elv.md L1398（p28）也寫 `1 Parity<br>…<br>2 Stop Bits<br>…<br>6 ~ 16 保留`，請一併對 p28 圖核對 |

## 格子抽查（○/X、O/X 與數值；全部與圖一致，除上列發現）

- p37 9.4：03-09 ○/×、04-01 ○/○、04-09 ○/○、07-01 ○/○、07-09 ×/○；初始值 3000/10/10/2000/100…1000（10 格）
- p39 9.5.1：5 列 速度 O；Duty O/O/X/`O<br>O`/`O<br>O`；05-01 設定範圍 `2: 關閉保護功能 C.00`、初始值 2（11 格）
- p39 9.5.2：02-01/02-15/02-16/06-01~06-09 控制模式 皆 ○/○；初始值 0/100/1000/1/13/2/10/8/0/0/0/2（36 格）
- p39→p40 跨頁：06-09 設定範圍 0: NC…14: MBRAKE-RELEASE 完整 14 項複製到 p39 與 p40 06-10；06-10 內容 `直接輸出端子…` 複製；06-10 控制模式 ○/○（p39 合併格延續，p40 無自己的記號）
- p40 9.5.2 下半：06-16 65535/C/O/O、Bit 表 0 X1…9 Y2、10 ~ 15 保留；09-01~09-08 初始值 1/2/8/6/10/11/0/0、反映 C（合併格複製）、O/O（26 格）
- p40 9.5.3：9 列 速度 O；Duty O/O/O/O/O/X/X/O/O；02-03 設定範圍 `請參閱<br>5.3 運轉資料設定方法選擇`（20 格）
- p41 9.5.4：速度 O×12、X（03-07/03-08）、O（08-09）；Duty O/X/O/X/O/O/X/X/O×7；初始值 15 格（45 格）
- p42 9.5.5：速度 O×8；Duty O/O/X/O/O/O/O/O；05-08 (0509h)/05-09 (0508h) 依印刷保留（24 格）
- p42 9.5.6：7 列 O/O、09-16 D/O/O（16 格；巢狀 Bit 表見發現）
- p36：000Ah 3 輸出電流、000Ch 0 輸出電流、4600h 範圍 7 項（5 格）
- p25：7.3 FC 表 3 列；7.4 資料 標籤複製到 18 列、LRC/CRC 1/2（6 格）

## p34 C10 判定

- `python3 corpus_v2/verify.py elv` → exit 1，唯一 FAIL：`C10 p34: table '|網域名稱|網域名稱|資料|說明|': row 6 col 1 '資料' printed under column 3`
- `pdftotext -bbox -f 34 -l 34` → 範例 2 詢問 表：表頭 `資料` 一個 word（x 455–471, y 598.6）；直排標籤是兩個 word `資`(y 669.7)、`料`(y 680.2)，x 296–304，沒有 `資料` 一詞
- p34 圖：`資料` 直排標籤跨 寄存器位址(上位)…起點寄存器位址+1 的寫入值 (下位) 8 列；md L1893 `|資料|寄存器數 (上位)|00h|要寫入的寄存器個數<br>(2 個 =0002h)|` 的 4 格皆與圖相同
- 結論：確認為 verify.py 誤報（列內唯一可比對 token 只剩 col 0 `資料`，命中表頭）。md 不需改；修正屬 verify.py（本次未審）

## 獨立驗證

- `python3 corpus_v2/verify.py elv` → FAIL，只有上述 C10 p34 一條；統計 tables 124、table_rows 806、uncertain 0
- `grep -c -E "YH|C\.02|D\.00|AOI3|06-11|OUT1" corpus_v2/src/elv.md` → 0
- `pdftoppm -r 300` p7/p25/p34/p36/p37/p39/p40/p41/p42 → 逐格比對如上（約 200 格，1 處錯）
- `pdftotext -raw -f 42 -l 42 … | grep -B3 -A3 Parity` → `1`/`2`/`Parity`（Bit 1、2 同一格）；md L2177 寫 `1 Parity<br>2 Stop Bits`
- 測試未涵蓋的輸入：p41 9.5.4 全部控制模式格（一致）；p42 09-16 Bit 表（錯）；p36 000Ah/000Ch 09-11 設定 列（一致）
- `git status` → corpus_v2/ 未追蹤；本次未改任何檔案

範圍檢查：無越界（未見 LLM/embedding；只有 md 與 NOTES 變動）

需操作員決定：
- 無

未檢查：elv.md L1398（p28）09-16 同一張 Bit 表未對 p28 圖核對（文字與 p42 相同錯位型態）；p37/p39–p42 以外頁的 ○/X；verify.py c10 程式碼；build/ingest。
