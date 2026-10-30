# 5 份公開 PDF 清理計畫（決定 21 第 4 項）

規劃：Opus 5.5（2026-10-30）。執行：Codex CLI gpt-6-luna（max、fast）。最後抽查：見 §4.3。
輸入：`rag/tech file/` 的 AFS-ENC、BVP、DEV（規格書），ELV、EV（使用手冊）。共 127 頁。

## 0. 摘要（給操作員）

- **要做什麼**：把 5 份 PDF 轉成乾淨的 Markdown，一份文件一個檔。轉好的檔案每頁都標頁碼，章節有層級，表格是真正的表格，圖只留一行「[圖] 標題」，圖裡面的文字不抄（操作員 2026-10-30：「圖的文字說明先不要 只先處理正常文字說明跟表格就好」）。內容**一字不改**，PDF 本身的錯字和錯值也照抄，只是另外記下來。
- **放哪裡**：新資料夾 `rag/corpus_v2/`，放進 git。原本的 PJI／CANopen 語料（`corpus.json`、`sources/`）完全不動。
- **現有程式要不要改**：不用改。`ingest.py`（把文件切成檢索用的小段落）原本就能讀「每行的頁碼」和「標題層級」這兩種附檔。我加一支很小的 `corpus_v2/build.py`，把清理好的檔案轉成 ingest 要的樣子。這個做法已經用真的 PDF 試跑過：頁碼正確，跨頁表格會自動接起來。
- **怎麼確認沒抄錯**：`corpus_v2/verify.py` 一頁一頁比對 PDF 的文字層。原文每一個字、數字、單位符號都要出現在同一頁的清理結果裡，結果裡也不能多出原頁沒有的字。另外檢查每個數字兩邊都對得上、標題的頁碼和層級跟目錄一致、表格每列欄數相同，最後實際跑一次 ingest。全部通過才算完成。這支檢查程式也試過：故意把一個 7.2 改成 7.3，它會抓到。
- **哪些字算「圖裡面」**：這幾份 PDF 的圖（接線圖、尺寸圖、型號圖、時序圖）把圖上的字印成特定顏色（主要是 #221815），內文和表格都是純黑。verify 依顏色判定圖中文字，少數字是黑色的圖另外在 `corpus_v2/figures.json` 列出框。圖中文字**不能**出現在清理結果裡；其他字照舊全部要抄。做法見 §1.4。
- **機器檢查不到的部分**：表格裡的值有沒有放錯格子，要靠人抽查（§4.3 列了要看哪幾頁）。
- **找到的問題**：AFS-ENC 22、BVP 約 40、DEV 約 44、ELV 約 140（其中約 38 組是 PDF 本身的錯）、EV 107（其中約 42 是 PDF 本身的錯）。詳見 §2。
- **要 claude_2 決定的**：§6，共 5 項，每項都附了建議。

## 1. 目標格式，以及和現有程式的關係

### 1.1 現有流程怎麼讀文件（已讀程式確認）

- `ingest.py` 讀 manifest（`--manifest`）。每份文件是一個 Markdown 檔。檔案旁邊可以放三種附檔：
  - `<file>.pagemap.json`：每一行在 PDF 第幾頁。有了它，chunk 的 `pages` 才是逐頁精確的（`page_granularity: "page"`）。
  - `<file>.sections.json`：每個標題的層級。`section_path` 靠它。
  - `<file>.clean.json`：只有 `pipeline.py update` 需要，ingest 不需要。
- 只有 `## ` 開頭的行會被當成標題。層級來自 sections 附檔。沒有附檔的話，每個標題都會被當成比前一個深一層，`section_path` 就會錯。
- 表格是連續以 `|` 開頭的行。相鄰兩頁、欄位和表頭都相同的兩張表，會由 `merge_continued_tables` 自動接起來。
- 只有剛好等於 `<!-- image -->` 或 `[圖]` 的一行會被丟掉。另外，表格裡含 5 個以上連續句點的列，會被當成目錄列丟掉（`TOC_ROW`），所以點引線一定要去掉。
- manifest 旁邊要有 `product_registry.json`，而且每個 product_id 都要有別名（`validate_manifest`）。
- 舊的 `convert_pdf.py` 和 `pipeline.py` 這條路（docling 原檔、QC 報告、Approved 簽核）是 PJI 時期的流程。新的 MVP 不走這條路，`pipeline.py update` 只驗證根目錄的 `corpus.json`。

### 1.2 決定的格式（一個來源檔 → build → ingest）

```
rag/corpus_v2/
  src/<doc_id>.md            ← 清理結果，人和 Codex 只改這裡（審核的對象）
  build.py                   ← 規劃附上，原樣存入
  verify.py                  ← 規劃附上，原樣存入
  expected_headings.json     ← 規格書的標題清單（手冊用目錄檢查）
  figures.json               ← 圖中文字的判定：圖用的顏色＋少數手列的框（§1.4）
  tables.json                ← 每頁應有的表格與欄數（C8，2026-10-31）
  corpus.json                ← 新 manifest（5 份，classification public）
  product_registry.json      ← 5 個產品與別名
  <doc_id>.md + .pagemap.json + .sections.json   ← build.py 產生，不手改
  NOTES.md                   ← 待確認項目與 PDF 原文疑點（逐頁）
  VERIFY.txt                 ← 最後一次 verify.py 的完整輸出
```

來源檔 `src/<doc_id>.md` 的規則：

- 每一頁開頭是單獨一行的 `<!-- page N -->`，N 從 1 到最後一頁都要有，空白頁也要有。內容放在它在 PDF 中所在的那一頁。
- 標題用 `##`（第 1 層）到 `#####`（第 4 層）。build 會全部改寫成 `## `，再把層級寫進 sections 附檔。
- 表格用 GFM pipe table。合併儲存格的值要複製到它跨過的每一格。跨頁的表格在換頁處切開，下一頁重複表頭，ingest 會自動接回。
- 圖只寫一行 `[圖] <標題>`。標題是 PDF 印出的圖名或說明；沒有的話用它所在的標題文字。圖裡面的文字不寫。
- 不確定的地方標 `[待確認：原因]`，不可以猜。

build 把頁碼標記換成空行，所以跨頁的段落或表格會在換頁處分成兩塊，每一行的頁碼都正確。這個做法已用 AFS 的真檔試跑，ingest 的結果是：

- `level_markdown: 4`
- `continued_table_merged: 1`
- 每個 chunk 都有 `page_granularity: "page"`
- `section_path` 正確（例如 `['產品說明', '產品列表']`）

### 1.3 程式碼改動

- **`ingest.py`、`pipeline.py`、`convert_pdf.py`：不改。**
- manifest 的 `format` 欄位沿用 `"docling"`。這只是一個合法標籤，ingest 對 `docling` 沒有任何特殊處理。如果要語意正確，另一個做法是在 `ingest.py` 的 `FORMATS` 加一個 `"cleaned-md"`，只改一行（見 §6 第 2 項）。
- 新增 `corpus_v2/build.py`（79 行，未改）、`corpus_v2/verify.py`（408 行）和資料檔 `corpus_v2/figures.json`、`corpus_v2/tables.json`。兩支都已經在 scratchpad 用真的 PDF 和 ingest 試跑過。
- 之後 embed／rerank 要指向 `corpus_v2/corpus.json`，那是 MVP 下一步，不在這次範圍內。

### 1.4 圖中文字怎麼排除（2026-10-30 新增）

操作員決定圖裡面的文字先不處理。難處在於「哪些字在圖裡面」要客觀、可重跑，不能每次靠人判斷。做法：

1. **規則寫在資料檔** `corpus_v2/figures.json`：一組「圖用的顏色」和少數手列的框 `[x0, y0, x1, y1]`（pt，左上角為原點，和 `pdftotext -bbox` 相同）。
2. **為什麼用顏色**：五份 PDF 的圖是從繪圖軟體貼進來的，圖上的字顏色是 #221815（少數 #181823、#ff0000、#156dab、#2973ac）；內文、表格用 #000000，交互參照連結用 #1f487c、#0000ff、#4aacc5，logo 字 #999999。用 `pdftohtml -xml` 列出 5 份所有文字的顏色（圖色約 4000 段），抽看 AFS p7、ELV p6、p30 等頁確認圖色只出現在圖上，並用 Codex 已寫的 src 跑新 verify 交叉核對：沒有內文或標題被判成圖中文字。
3. **先試過的做法（不採用）**：docling 偵測的 picture 框。它常把旁邊的表格或段落一起框進去（ELV p6 的 U/V/W 線色表與數位輸出規格、ELV p30 的時序參數表、ELV p10 的說明句），框太大會讓 verify 不再要求那些內文，Codex 刪掉也照樣通過，是無聲的漏失，所以不用。
4. **手列的框**：只給字是黑色的圖。2026-10-30 先列 5 頁；2026-10-31 審核發現漏框（AFS p5/p7、BVP p4、DEV p3/p6、EV p26），改為逐頁看圖掃描 5 份全部 117 頁，共 51 個框。每個框都用 `boxcheck` 列出框內的字確認只有圖上文字，沒有內文、表格或圖名。
5. **怎麼判斷一個字**：verify 用 `pdftotext -bbox-layout` 取每個字的座標，字的中心點落在任一圖色文字段或手列框內，就是圖中文字。
6. **verify 怎麼用**：C3／C4 只拿圖外的字比對（一個都不能少）；清理結果若出現只在圖裡才有的字或數字就 FAIL；`[圖]` 行由新的 C7 檢查：一張圖只有一行 `[圖] <標題>`、標題要印在這頁或前一頁或等於上方的標題、不可以有 `圖中文字`、標題不可以落在圖裡。`python3 corpus_v2/verify.py --show <doc_id> <頁>` 會列出這頁要抄的字和不抄的圖中文字。

限制：黑色字的圖如果沒有列框，圖上的字會被當成內文要求抄寫（C3 會報「少字」，看得到，不會漏）；反過來，判定錯把內文當圖的情況只可能來自手列框，所以手列框要少、要看過圖。執行者不改 `figures.json`，覺得哪裡判錯就記在 NOTES.md 的 `figure boxes`，由 claude_2 改檔重跑。

## 2. 各文件問題清單（頁碼為 PDF 實體頁）

> 2026-10-30 起圖中文字不抄（§1.4），下面關於圖內標籤、假空格、圖文不符的項目只留作紀錄，不再處理。

共通問題（5 份都有，在這裡算一次）：

- Word 產生的 PDF，有文字層，簡繁檢查找不到簡體字。檢查時看到 EV p3 的「编码器」，其實文字層是 U+7DE8，只是字型長得像。
- 頁首頁尾每頁重複：
  - 規格書：頁首是文件號、公司、標題、`Model: X`；頁尾是 Revision、Release Date、地址電話、`Page N of M`。
  - 手冊：p1 以後的頁首是該章名稱，每章不同；頁尾是 Revision、Release Date、`TRUMMAN TECHNOLOGY CORP`、`Page N of M`。
  - 檢查程式用座標裁切去掉頁首頁尾：規格書 y 62–790pt，手冊 y 40–795pt。
- Wingdings 私用碼的意思**依字型而定**：
  - U+F081 在型號說明是 ①，在 ELV p37/39、EV p48/49 是 ○。
  - U+F0CE 是 ×，U+F0A3 是 □，U+F0AF 是 ◇。
  - U+F03C、F09F、F097、F0B7 是項目符號，U+F06E 是標題前的 ■。
- `pdftotext -raw` 的閱讀順序在雙欄頁、並排表格和圖裡會亂掉。只有接線圖、尺寸圖、面板圖這些向量圖裡的文字有假空格（`C N5`、`20 . 4 - 28. 8`、`1 00W`）。
- 單位：`℃` 是 U+2103，`Ω` 是 U+03A9，`¼` 照原樣；`mm2` 在文字層不是上標（照抄 `mm2`）。`~`、`～`、`–`、`−` 混用。
- PDF 本身的錯照抄並記錄。共通的例子：`http//www.trumman.com.tw`、`1Mps`、`施加附載`、`報警狀態器存器位址`、`可透過計 ALM LED`。

### 2.1 AFS-ENC（SS-01-S0201，Rev 2.0，11 頁）：22 項

1. p1–11 頁首頁尾（同上）。
2. p1 特點兩欄排版，項目符號 U+F03C；運轉模式、控制命令方式、I/O 三個小標題下是 U+F09F 項目。
3. p1 型號圖 `AFSDR - C 400 R TE`：底下的 ①–⑤ 是 U+F081–F085，和說明表脫離。
4. p1 產品列表有兩層表頭（最大／連續 輸出電流），建議搭配馬達一格裡有 4 個型號。
5. p1 產品版本表：框起來的版本標籤 `C.00 C.00` 重複出現。
6. p2 產品規格：左側直排合併標籤「電/源/輸/入」，一字一行。
7. p2 控制規格：多層合併格。轉矩限制列跨到 p3，沒有重複表頭。
8. p2–3 註腳 *1–*4 各表分開編號；*3 用在兩處。
9. p3 `0℃ ~ +40℃`；`± 0.5 %` 中間有空格。
10. p4 安裝尺寸圖：數字是碎片（`180.80 ±0.30`、`190 max.`）。
11. p5 最密的一頁：面板圖、總表、CN1–CN6 六張小表並排。假空格例：`C N5`、`R S- 4 85通訊連接 器`、`S S_5V`、`GND_ SS`、`L ED`。
12. p5 `AWG16~14(1.25~2.0mm2)` 是上標遺失，照抄。
13. p5 接頭腳位圖的數字（`6 12`、`1 7`）混進表格文字。
14. p6 CN7／CN8 表：預設功能跨兩腳（BUSY-OUT 跨 pin 5–6），右邊並排接頭規格欄。
15. p7–9 三張接線圖：數百個散落標籤，有假空格（`W ( 灰)`、`20 . 4 - 28. 8`、`1 00W`）。
16. p7–9 `B Type ¼ W`、`20.0k Ω`、全形 `＊`。
17. p10 繼電器接線圖與連接範例圖（標籤碎片 `1 00 m A m a x`）。
18. p11 Alarm 表：代碼 2、13 是多行格；`ALM LED` 前面有 U+F06E。
19. p11 修訂紀錄，日期格式 `YYYYMMDD`。
20. PDF 錯字：p11 `施加附載`、`。。`；p6 `擇運轉資料`（少「選」）；p2 `馬達電磁車`（少「剎」）。
21. 頁尾網址 `http//`。
22. p5 總表把 I/O 連接器列成 `CN4 I/O`，和 CN7／CN8 的編號不一致（存疑，不改）。

### 2.2 BVP（SS-01-S0595，Rev 1.3，6 頁）：約 40 項

- p1：
  - 型號圖 `BVP C - F 130 C E` 是**點陣圖，沒有文字層**。依規則照圖轉寫在圖中文字。
  - 型號說明 ⑤ 寫「保留碼 -」，但型號第二個 `C` 對應 ⑤，兩者不一致（PDF 疑點）。
- p1→p2 輸入輸出表跨頁，p2 重複表頭。
  - 欄的意思在兩張表不同：電源規格的欄是 130A／190A，輸入輸出的欄是 CP／CE 機種。
  - 大量橫跨兩欄的格和直向合併格；格內換行斷在句中。
- p2：
  - LED 表：PWR-LED 跨 5 行，STA-LED 跨 3 行。
  - 面板照片的標註是碎片（`端 子`）。
  - 圖中的 `B+ B- U V W` 不在文字層。
- p3：
  - 四張腳位表各配一張接頭圖。
  - 腳位數字碎片（`11 1 / 12 2`）在 raw 輸出中夾在表頭和表身之間。
  - CN1 表在 raw 輸出中排在 CN4 之後。
- p4：
  - 接線圖碎片順序錯亂（`0 - V 5 / or / - 0 10 V`）。
  - 部分標籤不在文字層（`驅動器`、`EM Brake`）。
  - `*1` 沒有對應的註腳。
  - 尺寸圖數字錯序（`226 0 20 +/- .`），`4-phi5` 不在文字層。
- p5：
  - 兩個 ■ 小標題（U+F06E）。
  - 單軸產品卻寫「另一軸」、`對應軸`（從 DEV 抄來）。
  - `ALM-RESET`／`ALM-RST` 混用。
  - 錯字 `器存器`、`附載`、`計 ALM`。
- p6 修訂紀錄。
- PDF 疑點：p1 POUT2 `2Amax` 和 p2/p3 的 3A 不符；`EncodeR`；`1Mps`；`調試軟件`。

### 2.3 DEV（SS-01-S0571，Rev 1.5，8 頁）：約 44 項

- p1：
  - 型號圖有文字層，但順序亂（raw 輸出：`DEV C F 050 C E -`、`1 3 2 4 5 6`）。
  - 基本規格用 `DEV□-F050CE`（□ 是 U+25A1）。
- p1→p2 輸入輸出表跨頁，**不重複表頭**；`RS485 or`／`CAN BUS* (擇一使用)` 是被切開的同一組列。
- p2：
  - 電源端子表是兩組 Pin|說明 左右並排。
  - 面板照片標註碎片；細部放大圖 `比例 : 2 1`。
  - `標配` 和 `選配` 要照抄。
- p3：
  - CN7 是 8 欄並排表（奇數腳在左、偶數腳在右），要依腳位號碼排成一張 4 欄表。
  - 格內斷字：`數位輸 / 入`。
  - 註腳「RS485 和 CANBUS 只能擇一使用」重複兩次。
- p4：
  - CN2／CN3 兩個標題共用一張表。
  - LED 表直向合併，raw 輸出順序錯亂。
  - SW2 有 D 版以後、C 版以前兩張表，值不同，**不可合併**。
- p5：
  - 接線圖碎片（`R ≧ 5Ω` 在 raw 輸出是 `- R 5Ω ≧`）。
  - `EM Brake1/2` 不在文字層。
- p6 尺寸圖：
  - 約 30 個尺寸數字。
  - 圖上參考尺寸的括號不在文字層。
  - 精度不一致（`118.0`／`118.00`）。
- p7 Alarm（同 BVP）；p8 修訂紀錄，1.3 列的備註換到第二行。
- PDF 疑點：
  - 動力電源 `24VDC ~ 70VDC` 和其他三處 `20~70VDC` 不一致。
  - 尺寸 190×150×40 和圖 185×118×45.6 不一致。
  - `驅動器保警`。
  - LED 表寫 PWR LED 閃爍，p7 寫 ALM LED。
  - 回生電阻 `5 ohm 以上 … 至少 40w` 和圖 `R ≧ 5Ω, 50 ~ 100W` 不一致。

### 2.4 ELV（UM-01-S0177，Rev 9.1，44 頁）：約 140 項（約 38 組是 PDF 本身的錯）

- 結構：
  - p1 是封面加兩欄目錄（98 條，有點引線和頁碼，-raw 抽得乾淨）。
  - 頁首是章名，每章不同（例：pp13–20 `速度控制模式 (閉環)`）。
  - 標題格式是 `x.y.z.`，最多 3 層。
  - p44 的修訂紀錄不在目錄裡。
  - 目錄的大小寫和內文不同（`MULTI-DRIVE LITE`／`Multi-drive Lite`）。
  - 9.5.4 標題本身含 `|`。
- 無編號小標：
  - ■ 小標（U+F03C）：pp6–9、12、19、31。
  - `[n] 功能名 輸入/輸出`：pp8–10。
  - 粗體表名：`相關參數`、`參數設置`、`運轉資料寄存器位置`。p37 最後一行的這個表名屬於 p38 的表。
- 版本標籤框 `B.02/B.03/B.04/B.05/C.00`，在文字層是行內文字，照抄（pp3、8、9、13、19、21、24、26、29、39、40、42）。
- 表格：
  - 跨頁：
    - p35→36 重複表頭。
    - p36→37 不重複。
    - p39→40 在一列中間斷開（06-09 的清單斷在 `5: EN-OUT`）。
  - 大量直向合併：p37 ○/× 跨多列；pp39–42 用 ASCII `O`/`X`。
  - 格內有巢狀表：pp4、10、26、29、35、40、42。
  - 兩層表頭：pp37、38、39–42。
  - 詢問／應答表左右並排：pp27–28、31–34。
  - p14 的兩張表在 raw 輸出中完全錯亂，必須看圖重建。
- 圖：
  - pp4–7、11、15–16、18–20、22–23、28 的圖文字是碎片，有假空格。
  - 公式（pp9、15、16、18、22、23）在文字層被拆散，要依圖重排。
- 文字層：
  - U+F9A8（相容字「令」，p30），NFC 後就正常。
  - 全形和半形混用；`・`（U+30FB）；彎引號。
  - `0 5 VDC ~` 的波浪號位置錯（這是圖文字）。
- PDF 疑點（節錄）：
  - p17 `設定 < 0: 馬達正轉`。
  - p18 轉矩表頭寫成加/減速時間，編號 5–8。
  - p29 09-12 範圍寫 `0 ~ 1000`，p42 寫 `0 ~ 10000`。
  - p31 Bit4 和 Bit5 混用。
  - `05-08 (0509h)`。
  - `EBRKAE`、`Modubs`、`PULSE-INTPUT`。
  - p20 文字寫 3600 r/min，圖寫 3000。

### 2.5 EV（UM-01-S0271，Rev 8.2，58 頁）：107 項（約 42 是 PDF 本身的錯）

- 結構：
  - 目錄在 p1–2（121 條，含 `附錄 E.00 的差異說明`）。p2 下半頁開始第 1 章。
  - 標題最多 3 層。
  - 附錄 pp55–58，有 ◆ 小項（U+25C6，真的字元）。
  - p58 的修訂紀錄在附錄頁首底下。
- 版本／機種標籤框（`C.02/D.00/E.00/ENC/Hall`）是行內文字，照抄。
- 「E.00 的…請參閱」後面的連結文字不在文字層（p3、5、7、8），句子會斷掉，照抄。
- 表格：
  - 跨頁：
    - p45→46 重複表頭。
    - p49→50、p52→53 不重複表頭。
    - p49→50 06-01..05 的合併設定格斷在 `7:`。
    - p51→52 在 03-01 列中間斷開。
  - p18 兩張資料來源表、p31 CMD 表、p41 EC 表、p54 兩張表：raw 輸出順序錯亂，要看圖重建。
  - p8 CN6/CN2 腳位號碼黏進名稱（`MOT-OT3`），而且漏了「電」。
  - 並排的詢問／應答表：pp32、37–38、41–44。
  - 巢狀位元表：pp15、28、36、39、45、47、50、53。
- 圖：
  - p11 兩張完整接線圖，數百個碎片。
  - p7 尺寸圖（`600 Ø .` 就是 `Ø 6.00`）。
  - p56 的尺寸數字只在點陣圖裡，文字層沒有。
  - p21/22 圖的標籤重疊印了兩次。
  - 公式 11 處（p14、19、20、21、22、26、27）。
- PDF 疑點（節錄）：
  - YH 參數：p5 寫 06-10，p13/p50 寫 06-11。
  - 08-11 預設：p13/p24 是 0，p51 是 1。
  - p29 `2500 (09C5h`。
  - p33 用 CMR 指令卻寫 10h。
  - p54 寫 PWR LED 閃爍 3 次或 7 次。
  - 09-12 範圍：p28/p39 寫 `0 ~ 1000`，p52 寫 `0 ~ 10000`。

完整清單是四個檢查代理的原始報告（BVP+DEV、ELV、EV 各一份，AFS 由規劃者自己看）。如果需要存檔，請 claude_2 跟我要。

## 3. 清理規則（中文摘要；以 §7 英文 brief 為準）

1. **用文字層的字，用圖片排版面。** 出現什麼字由 `pdftotext` 決定。字在哪一格、什麼順序，看頁面圖片。
2. **一字不改。** 不修錯字，不換單位，不轉全形或半形，不改日期格式，不把 `mm2` 改成 `mm²`，不把 `O` 改成 ○。PDF 的錯照抄，另外記在 `NOTES.md`。
3. **要去掉的**：頁首頁尾、目錄（手冊的目錄只拿來檢查）、點引線、項目符號字形、標題前的裝飾 ■、圖中文字（依 `figures.json` 的判定）。
4. **合併格**要複製到它跨過的每一格。**跨頁的表**在下一頁重複表頭。
5. **巢狀表、多行格**用 `<br>` 串在同一格。**兩層表頭**攤平成 `上層 / 下層`。
6. **圖**：只寫一行 `[圖] 標題`，圖裡面的字都不寫（判定依 `figures.json`）。**公式**如果不是圖中文字，依圖片排成一行，算是一般段落；是圖中文字就不寫。
7. **不確定就標** `[待確認：原因]`，不可以猜。
8. **p1 的身分段**放在第一個標題前：規格書寫文件號、型號、版次、日期；手冊放封面那幾行。

## 4. 檢查

### 4.1 自動檢查（`corpus_v2/verify.py`，exit 0 才算完成）

| 編號 | 檢查內容 | 不過的條件 |
|---|---|---|
| C1 | 頁碼標記 | 標記不是剛好 1..頁數 |
| C2 | 禁止內容與表格形狀 | 出現頁首頁尾字串、點引線、私用碼、其他 HTML 註解、tab、壞的標題行；表格沒有表頭和分隔列；某列欄數和表頭不同；有全空的列 |
| C3 | 逐頁字元覆蓋（CJK、英數、單位符號，不分大小寫空白順序；只算圖外的字，`[圖]` 行不算） | PDF 這一頁圖外本文的字有任何一個沒出現；或清理檔出現這一頁和前一頁 PDF 圖外都沒有的字（前一頁是為了跨頁重複表頭）（對照表允許的 ①–⑥○×□◇ 例外）。多出來的字（合併格複製造成）只報數量 |
| C4 | 數字雙向比對（去掉空白後做子字串比對；只算圖外） | 清理檔的數字不在原頁圖外；或原頁圖外的數字不在清理檔 |
| C5 | 標題 | 手冊：目錄每一條都要有對應的標題，而且編號、層級（依編號深度）、頁碼、順序都相同；標題文字不同只列 NOTE。規格書：要和 `expected_headings.json` 完全相同（層級、頁、文字、順序） |
| C7 | 圖（2026-10-30 新增） | 出現 `圖中文字`；`[圖` 行格式不是 `[圖] <標題>`；標題沒印在這頁或前一頁、也不等於上方的標題；標題落在圖框內 |
| C8 | 表格重建（2026-10-31 新增） | `tables.json` 列出這頁應有的表格（依 R6 後的欄數）；這頁的 pipe table 少於清單，或清單上某個欄數的表找不到 |
| C9 | 字詞出處（2026-10-31 新增） | 清理檔（`[圖]` 行除外）的英數字詞或中文片段不在這一頁 PDF 圖外文字裡；表格列也可來自前後頁（跨頁表、合併格複製） |
| C10 | 表格欄位順序（2026-10-31 新增） | 短儲存格（≤3 個詞，例如數值、代碼、型號）在頁面上的位置落在另一欄的位置下；只用在表格範圍內只出現一次的詞，找不到唯一位置的格子不檢查（長文字格、攤平的多層表頭、跨列的 ○/× 合併格目前不在檢查範圍） |
| C6 | build 與 ingest | `build.py` 成功；ingest 沒有警告；每個 chunk 都有逐頁的頁碼 |

試跑結果：

- 把文字層原樣倒成來源檔時，C1、C3、C4 都通過；C5 正確地失敗。
- ELV 和 EV 的目錄分別解析出 98 條和 121 條，正確。
- 故意把 7.2 改成 7.3，C3 和 C4 都抓到。
- 整個 verify 跑完不到 5 秒。

### 4.2 自動檢查做不到的事

- 值是否放在正確的格子（C3、C4 只看這一頁有沒有這些字和數字）。
- 手列框畫得對不對（框若太大會吃掉本文，verify 抓不到；§1.4 已逐一看圖確認）。
- 合併格複製得對不對。
- 表格的列數與每格內容（C8 只查每頁有幾張表、各幾欄；`tables.json` 由 2026-10-31 逐頁看圖整理）。

這些都要靠 §4.3 的抽查。

### 4.3 最後抽查（決定 21 第 4 項「最後抽查與原文一致」）

由 `rag-reviewer` 或操作員對照頁面圖片看下列頁：

- **一定要看**：
  - AFS p1、p2、p5、p7。
  - BVP p1、p3、p4。
  - DEV p1、p3（CN7 重排）、p4（兩張 SW2 表）、p6。
  - ELV p3、p6、p14、p26、p27、p35–37、p39–40（跨頁斷列）、p43。
  - EV p3、p8、p18、p31、p45–46、p48–50、p51–52、p54。
- **另外再看**：VERIFY.txt 每份文件「多出字元最多」的前 5 頁；所有含 `[待確認` 的頁。
- 每頁檢查：
  1. 隨機挑 10 個值，和圖片同一格比對。
  2. 合併格的複製是否正確。
  3. 有沒有漏掉列。
  4. 標題層級。

## 5. doc_id、product_id、產品名稱變體

| doc_id | product_id | version | 文件名稱（文件上印的） | 名稱變體（routing 用，都是 PDF 上的原字串） |
|---|---|---|---|---|
| afs-enc | afs | SS-01-S0201-rev2.0 | AFS 系列(F02) 直流無刷馬達驅動器 產品規格書；`Model: AFS` | AFS、AFSD、AFSDR、AFSDR-C400RTE；搭配馬達 BL5C10030／15030／20030／35030 |
| bvp | bvp | SS-01-S0595-rev1.3 | BVP 系列(J06)直流無刷馬達驅動器 產品規格書 | BVP、BVPC、BVP-F130CP、BVP-F190CP、BVPC-F130CE、BVPC-F190CE |
| dev | dev | SS-01-S0571-rev1.5 | DEV 系列(I04) 雙驅直流無刷馬達驅動器 產品規格書 | DEV、`DEV□-F050CE`（□ = R 或 C） |
| elv | elv | UM-01-S0177-rev9.1 | ELV 系列(F01) 直流無刷馬達驅動器 使用手冊；PGNUM-034 | ELV、ELVDS、ELVDR、ELVDS-K015CQ、ELVDR-K020CQ；馬達 ELVM2K04030□ 等 4 款 |
| ev | ev | UM-01-S0271-rev8.2 | EV 系列(E02) 直流無刷馬達驅動器 使用手冊；PGNUM-033 | EV、EVDR、EVDR-K045CQ(E)、EVDR-N045CQ(E)；馬達 EVM5K150／200／350、EVM5N350／500／750 |

- 公司名稱的三種寫法要一起當作別名處理：創盟電子工業股份有限公司、DEXMART（logo）、TRUMMAN TECHNOLOGY CORP（手冊頁尾）、網址 trumman.com.tw。
- 系列代碼 F01、F02、E02、I04、J06 刻意**不**放進別名，因為容易誤判。
- 韌體／版本標籤（B.02–B.05、C.00、C.02、D.00、E.00）是功能適用版本，不是產品別名。

## 6. 需要 claude_2 決定（每項都附建議）

1. **語料放在獨立的 `corpus_v2/`**，用自己的 `corpus.json` 和 `product_registry.json`，不併入根目錄的 `corpus.json`。建議：同意。決定 21 已暫停 PJI 線，兩套語料互不干擾。
2. **`format` 欄位**：建議沿用 `"docling"`，零程式改動。如果要語意正確，就在 `ingest.py` 的 `FORMATS` 加 `"cleaned-md"`，改一行，但要走審核。
3. **手冊的 `doc_type`**：現有詞彙只有 product_spec／protocol／third_party。建議 5 份都填 `product_spec`。如果要分出手冊，就新增 `user_manual`（ingest 不檢查這個欄位，pipeline 才會檢查）。
4. **別名 `DEV`、`EV`** 和一般英文（dev、電動車 EV）撞字。建議先保留，用 Benchmark 題目看誤判率再說。
5. **最後抽查由誰做**（§4.3）：建議由 `rag-reviewer` 依 §4.3 的頁數清單看圖比對，報告存在 `reviews/`。操作員只做最後驗收。

另外要確認：Codex 的 sandbox 可以寫 `rag/corpus_v2/` 和 `/tmp`，並且可以執行 `pdftotext`、`pdftoppm`、`python3`。

---

## 7. Executor brief (Codex CLI, gpt-6-luna, effort max, fast) — English, self-contained

Give the executor everything from here to the end of the file.

### 7.1 Task

Convert 5 public PDF documents into cleaned Markdown, one file per document, for Dexmart's firmware-support RAG. The files must keep every value verbatim. Run the provided checker until it passes.

You have no other context. Everything you need is in this brief and Appendices A–G.

### 7.2 Paths and permissions

- **Repository:** `/data/Dexmart/rag` (git). Work only in `/data/Dexmart/rag/corpus_v2/`, which you create. Scratch files (page images, text dumps) go under `/tmp/corpus_v2_work/`.
- **Read-only inputs**, in `/data/Dexmart/rag/tech file/`:

| doc_id | PDF | pages |
|---|---|---|
| afs-enc | AFS-ENC-SpecSheet_SS-01-S0201.pdf | 11 |
| bvp | BVP-SpecSheet_SS-01-S0595.pdf | 6 |
| dev | DEV-SpecSheet_SS-01-S0571.pdf | 8 |
| elv | ELV-UserManual_UM-01-S0177.pdf | 44 |
| ev | EV-UserManual_UM-01-S0271.pdf | 58 |

- You may read `/data/Dexmart/rag/ingest.py`. Do not modify it.
- Do **not** modify any file outside `corpus_v2/`.
- Do **not** run `git add`, `git commit` or `git push`. The files are left untracked for the reviewer.
- Never open `/home/ben/dexmart-rag-sealed` or anything matching `/data/Dexmart/rag/eval/holdout*`.
- **Allowed tools:**
  - `pdftotext` (`-raw`, `-layout`, `-bbox`, `-f/-l`, `-x/-y/-W/-H`), `pdftohtml -xml` (used by verify.py), `pdftoppm` (render pages to PNG, 100–150 dpi) and `pdfinfo`.
  - Viewing the page images.
  - `python3` (stdlib only; no pip installs).
  - Optional: a docling draft via `/data/Dexmart/rag/.venv/bin/python /data/Dexmart/rag/convert_pdf.py "<pdf>" /tmp/corpus_v2_work/docling/<doc_id>`. It writes only into that directory. A draft is a starting point only; it is not truth.
- No network.

### 7.3 Files to create

Create these with the exact content of the appendices. Do not edit them, except as §7.6 allows for `expected_headings.json` (never edit `figures.json` or `tables.json`; report a wrong box or table entry in NOTES.md):

- `corpus_v2/build.py` (Appendix A)
- `corpus_v2/verify.py` (Appendix B)
- `corpus_v2/expected_headings.json` (Appendix C)
- `corpus_v2/corpus.json` (Appendix D)
- `corpus_v2/product_registry.json` (Appendix E)
- `corpus_v2/figures.json` (Appendix F): the figure-text rule (figure colours + a few hand-listed boxes). Figure text is not transcribed.
- `corpus_v2/tables.json` (Appendix G): per page, the column count of every table the page must contain (check C8).

The same files are also available at `/data/tmp/claude-1000/-data-Dexmart-rag/0b0eb3bb-1df6-4aaa-a139-719d09fa144c/scratchpad/pdf-clean-plan-files/`. Copy them from there if it exists; otherwise use the appendices.

Create these yourself:

- `corpus_v2/src/<doc_id>.md` for each of the 5 documents. This is the main work.
- `corpus_v2/NOTES.md`, one section per doc_id. List every `[待確認：…]` item (page, text, reason), and every place where the PDF looks wrong but was kept verbatim (page, verbatim text, why it looks wrong). Write it in English or Chinese.
- `corpus_v2/VERIFY.txt`: the complete stdout of the final `python3 corpus_v2/verify.py` run.

`build.py` generates `corpus_v2/<doc_id>.md`, `.md.pagemap.json` and `.md.sections.json`. Never edit those by hand.

### 7.4 Source file format (`corpus_v2/src/<doc_id>.md`)

- **Encoding:** UTF-8, LF line endings, no tabs. Characters are NFC; `build.py` and `verify.py` normalise anyway, so U+F9A8 becomes 令 U+4EE4.
- **Page markers:**
  - Each PDF page begins with its own line `<!-- page N -->`: N = 1..last page, ascending, every page present (even if the page has no content).
  - Nothing except blank lines comes before `<!-- page 1 -->`.
  - Content goes under the marker of the page where it is printed.
  - When a paragraph, list or table continues onto the next page, cut it at the page break and continue after the next marker. Do not join a sentence across a marker.
- **Headings:**
  - `## ` is level 1, `### ` is level 2, `#### ` is level 3, `##### ` is level 4.
  - No `# `. No other line may start with `#`.
- **Page-1 identity block:** before the first heading on page 1, put one paragraph (consecutive lines, no blank line between them).
  - Spec sheets (afs-enc, bvp, dev): exactly 4 lines, built from the page-1 header and footer text:
    1. `創盟電子工業股份有限公司 <title line>`
    2. `Model: <X>`
    3. `<document number>`
    4. `Revision: <rev> Release Date: <date>`
    - For afs-enc, the title line is `AFS 系列(F02) 直流無刷馬達驅動器 產品規格書`, `<X>` is `AFS`, the document number is `SS-01-S0201`, the revision is `2.0` and the date is `12 December 2018`.
    - For bvp and dev, use the same pattern with their own strings from page 1.
  - Manuals (elv, ev): the cover lines in this order, each verbatim:
    1. `PGNUM-0xx (UM-01-Sxxxx)`
    2. `Model: <X>`
    3. `motors / drivers`
    4. `創盟電子工業股份有限公司`
    5. the series title line
    6. `使用手冊`
    7. the `Rev… — 22 Jan 2023` line
    8. `*本手冊內容如有變更，恕不另行通知。`
    - Then the TOC is omitted (see 7.5 R3).
- **Tables:**
  - GitHub pipe tables: a header row, then a separator row `|---|---|…|` (at least 3 hyphens per cell), then data rows.
  - Every row has the same number of cells as the header.
  - Put a blank line before and after every table.
  - Escape a literal `|` inside a cell as `\|`. Only in table cells; headings and paragraphs keep `|` as is.
  - Put a table's printed title as a normal paragraph line directly above the table, unless that title is a heading in the heading list.
- **Figures:**
  - Exactly one line `[圖] <caption>` per figure. `<caption>` is the figure's printed title or caption, verbatim. If the figure has none, use the text of the heading it sits under, verbatim.
  - Nothing else from the figure. No `圖中文字` line, no labels, no values read from the drawing (operator decision 2026-10-30).
- **Uncertainty marker:** `[待確認：<short reason>]` placed directly after the uncertain text, never instead of it.
- **No code fences, no HTML** except `<br>` inside table cells and the page markers.

### 7.5 Cleaning rules (apply literally)

**R1 Text layer decides characters; the page image decides layout.**
- Every character you write must come from the PDF text layer of the same page. Exceptions:
  - Markdown syntax.
  - `[圖] <caption>` lines, `<br>`, `[待確認：…]`.
  - The glyph table below.
  - The page-1 identity block.
- Use the page image (render with `pdftoppm -r 120 -f N -l N -png`) to decide reading order, which cell a value belongs to, row and column structure, and what a glyph is.
- If the image and the text layer disagree on a value, write the text-layer value and add `[待確認：image shows …]`.

**R2 Never rewrite.**
- Do not summarise, translate, paraphrase or correct anything. That includes:
  - typos (`EncodeR`, `EBRKAE`, `Modubs`, `PULSE-INTPUT`, `附載`, `器存器`);
  - wrong values;
  - `http//`, `1Mps`, `perV`, `3F0Fhh`, `。。`.
- Do not convert units or symbols: keep `mm2`, `℃`, `Ω`, `¼`, `us`, `ohm`, `+/-`.
- Keep full-width and half-width punctuation as printed.
- Keep `O`/`X` as letters where they are printed as letters; `○`/`×` only where the glyph table says so.
- Keep date formats (`20181212` and `12 December 2018` stay as printed).
- Keep spaces as printed (R8).
- Keep version and variant tags (`B.04`, `C.00`, `C.02`, `D.00`, `E.00`, `ENC`, `Hall`) inline, where they are printed. Do not add brackets.

**R3 Drop exactly these:**
- (a) The running header and footer on every page (header and footer text above y=62pt and below y=790pt on spec sheets; above y=40pt and below y=795pt on manuals). This includes the chapter-name header on manual pages ≥2 and `Page N of M`. Page 1 is covered by the identity block.
- (b) The table of contents: ELV p1, EV p1–p2, including the word `目次`. Content that follows the TOC on the same page (EV p2 chapter 1) is kept.
- (c) Dot leaders: replace a run of 3 or more `.` used as a leader by one space. Example: EV p3 `驅動器 ............ 1 台` becomes `驅動器 1 台`.
- (d) Bullet glyphs; the list item becomes a Markdown item `- ` (glyph table).
- (e) The decorative ■ glyph before a heading.
- (f) All figure text as defined by `figures.json` (R7).
- Nothing else is dropped. Repeated text that the PDF really prints twice (ELV p10 `[3] BUSY-OUT 輸出`, EV p14, EV p21/p22 overprinted graph labels, DEV p3 repeated footnote) is kept as many times as the text layer has it.

**R4 Glyph table (Private Use Area characters in the text layer).** Confirm each against the page image.

| code point | write | where |
|---|---|---|
| U+F03C, U+F09F, U+F097, U+F0B7 | list item `- ` (glyph removed) | bullets everywhere. When U+F03C marks a bold stand-alone sub-title, drop the glyph and apply R5 |
| U+F06E | removed | decorative ■ before `ALM LED` / `報警狀態器存器位址` (AFS p11, BVP p5, DEV p7) |
| U+F081–U+F086 | ①②③④⑤⑥ | model-code legends (AFS p1, BVP p1, DEV p1, ELV p3, EV p3) |
| U+F081 | ○ | validity marks in ELV p37/p39 and EV p48/p49 (legend `○: 有效`) |
| U+F0CE | × | validity marks in ELV p37/p39 and EV p48/p49 (legend `×: 無效`) |
| U+F0A3 | □ | placeholder in model numbers (ELV p3, EV p3, EV p9) |
| U+F0AF | ◇ | placeholder in model numbers (EV p3) |
| any other U+E000–U+F8FF | `[待確認：glyph U+XXXX]` | — |

`verify.py` rejects any Private Use Area character left in the file.

**R5 Headings.**
- Spec sheets (afs-enc, bvp, dev): the headings must be exactly the list in `expected_headings.json`: same order, same level, same page, title text as printed. No other headings. Table titles and other bold labels are paragraph lines.
- Manuals (elv, ev):
  - (a) Every numbered heading printed in the body becomes a heading. Write it as `<number as printed> <title as printed>`, e.g. `### 2.1. 產品確認`. The level is the number depth: `1.` → `##`, `2.1.` → `###`, `5.2.1.` → `####`. The body title wins over the TOC wording.
  - (b) `附錄 E.00 的差異說明` (EV p55) is `##`. `修訂紀錄` is `##` (ELV p44, EV p58).
  - (c) An unnumbered line becomes a heading **only if** it is one of these:
    - a bold stand-alone sub-title marked with ■ (U+F03C);
    - a function sub-title of the form `[n] NAME 輸入` / `[n] NAME 輸出` (ELV pp8–10, EV pp12–15);
    - a bold stand-alone table title directly above a table (e.g. `標示說明`, `產品版本說明`, `變更代碼說明`, `機種標示說明`, `運轉資料寄存器位置`, `ALM LED`).
    - Its level is one deeper than the nearest numbered heading above it, at most `#####`.
  - (d) Run-in labels (`NOTE`, `相關參數`, `參數設置`, `設定方式`, `設定說明`, `初始設定`, `例:`) are paragraph text, not headings.
- An orphan table title printed as the last line of a page belongs on that page (ELV p37 `運轉資料寄存器位置`). Put it under p37's marker; its table starts after the p38 marker.

**R6 Tables.**
- (a) **Merged cells:** write the merged value into every cell it spans, row-wise and column-wise. Examples:
  - BVP p1 rows that span both model columns: the value appears in both columns.
  - ELV p37 Alarm-history `內容`/`範圍` spanning 10 rows.
  - ELV p37 and EV p48 vertically merged ○/× cells.
  - AFS p2 vertical label `電/源/輸/入` becomes `電源輸入` in each row it spans.
  - Never leave a spanned cell empty. A cell that is empty in the PDF stays empty. `-` stays `-`.
- (b) **Multi-line cells:**
  - Line breaks that the PDF uses deliberately (list items, `0: …` / `1: …` options, separate sentences) are joined with `<br>`.
  - Line breaks caused only by column width are joined with nothing between CJK characters, and one space between Latin words or numbers.
  - A hyphenated token broken at the line end is rejoined without a space (DEV p1 `DIR-` + `OUT` → `DIR-OUT`).
- (c) **Two-level headers:** flatten to one header row whose cells read `上層 / 下層`. Examples: `控制模式 / 速度控制`, `線色 / (1)`, `Reset / IO/通訊`. Escape `|` if one appears.
- (d) **A nested table inside a cell:** write its rows inside that cell, one nested row per `<br>`, with the nested cells separated by one space and the nested header row first. Example: ELV p10 06-16 bit table becomes `Bit 功能<br>0 X1<br>1 X2<br>…`.
- (e) **Side-by-side tables:**
  - Two halves of the same table with identical headers become one table, with rows sorted by the first column ascending. Example: DEV p3 CN7, which becomes one 4-column table with pins 1–26.
  - Different tables placed side by side (query/response pairs, AFS p5 CN tables, register halves) are written as separate tables in reading order: left before right, top before bottom.
- (f) **A table continued on the next page:**
  - Repeat the header row verbatim after the next page marker, even if the PDF does not repeat it.
  - If the PDF does repeat it, do not write a third copy.
  - If a row is split by the page break (ELV p39→p40, EV p49→p50, EV p51→p52), write the part printed on each page as its own row on that page. The second part's identifying cell (ID / register) is copied from the first part. Cells that are merged across the break follow R6(a): their value is copied into the row on both pages, so each page's chunk stands alone (claude_2 ruling 2026-10-31). Other cells hold only the text printed on that page.
- (g) **Connector pin-number fragments and pitch captions** that the text layer mixes into tables (`11 1 / 12 2`, `2.50mm pitch`, `對應連接器: 選配`): if they are figure text, drop them; otherwise write them as a paragraph line after the table. `verify.py --show <doc_id> <page>` tells which.
- (h) **Rebuild these tables from the image, row by row,** because the raw text order is scrambled:
  - ELV pp14, 27–28, 31–34;
  - EV pp8, 18, 31, 32, 37–38, 41–44, 54;
  - DEV p4 LED table.

**R7 Figures and formulas.**
- (a) Every drawing, photo, wiring diagram, dimension drawing, timing chart or waveform gets one `[圖] <caption>` line at its position in reading order.
- (b) **Figure text is not transcribed** (operator decision 2026-10-30). "Figure text" is defined mechanically: a text-layer word whose centre lies in a text run printed in one of the figure colours of `figures.json`, or in one of its hand-listed boxes. Everything else (prose, headings, lists, tables, table titles, notes) is transcribed exactly as before.
  - Run `python3 corpus_v2/verify.py --show <doc_id> <page>` to see the page's body text (write it) and its figure text (do not write it).
  - C3/C4 FAIL if any body character or number is missing, or if a character or number that exists only in figure text appears in your file. C7 FAILs on any `圖中文字` line.
  - If the classification looks wrong (body text treated as figure text, or a drawing whose labels are required as body text), do not edit `figures.json` and do not work around it: write the page as verify requires, and record page and reason in NOTES.md under `figure boxes`.
- (c) Raster images are not transcribed either.
- (d) **Formulas** that are not figure text (ELV pp9, 15, 16, 18, 22, 23; EV pp14, 19, 20, 21, 22, 26, 27, as far as verify counts them as body) are written as one paragraph line each, in the visual order of the image, using the text-layer characters. Example: `馬達轉速[r/min] = SPD−OUT 輸出頻率[Hz]/12 × 60`. A stacked fraction becomes `numerator/denominator`, adding only `/` and parentheses.

**R8 Fake spaces.**
- Fake spaces occurred only in figure labels, which are no longer transcribed. Never remove spaces in body text or tables. Real spaces such as `± 0.5 %` and `< 85 % RH` stay.

**R9 Notes, warnings, tags.**
- `NOTE`, `WARNING！`, `CAUTION！` stay as the first word of their paragraph, verbatim.
- Cross-reference text (`請參閱「5.3.1 …」`) stays as printed, including unbalanced quotes.
- EV p3/p5/p7/p8 `E.00 的…請參閱` sentences end where the text layer ends. Add `[待確認：link target not in text layer]`.

**R10 When in doubt:** write what the text layer says, add `[待確認：<reason>]`, and record it in NOTES.md. Do not guess. Do not leave content out.

### 7.6 Work order

1. Create `corpus_v2/` and the 5 appendix files (§7.3). Run `python3 corpus_v2/verify.py afs-enc`. It must FAIL with `src/afs-enc.md missing`; that confirms the setup.
2. Do the documents in this order: afs-enc, bvp, dev, elv, ev. For each page:
   - (a) `pdftotext -raw -f N -l N "<pdf>" -` and `pdftotext -layout -f N -l N "<pdf>" -`;
   - (b) render and view the page image;
   - (c) write the page into `src/<doc_id>.md`.
3. After each document, run `python3 corpus_v2/verify.py <doc_id>` and fix every FAIL line. The prefixes mean:
   - `C3 … chars missing` → content was left out.
   - `C3 … chars not on this PDF page` → you wrote text that is not on that page.
   - `C4` → a number is wrong or missing.
   - `C5` → a heading's level, page or order is wrong.
   - `C7` → a figure line is wrong, figure text is present, or a heading is classified as figure text (report it in NOTES.md).
   - `C8` → a table listed in `tables.json` for that page is missing or has another column count: rebuild it from the page image (R6).
   - `C9` → a word or Chinese phrase in your file is not printed on that page (table rows may also use the neighbouring page): you copied it from elsewhere or mistyped it; write what the page prints.
   - `C10` → a table cell sits under a different column on the page than in your table: fix the column order from the page image.
4. **Fixing C5 by editing `expected_headings.json`** is allowed only in one case: for a spec sheet, when the title text in the file differs from the printed title by characters only. Then correct the title string (never the level, page or order) and record the change in NOTES.md. Any other C5 failure is fixed in `src/`.
5. Lines starting with `NOTE … body … vs TOC` are information, not failures (the TOC wording differs from the body; the body wins).
6. When all 5 documents pass, run `python3 corpus_v2/verify.py` with no arguments. It checks all five, runs `build.py` and runs ingest (check C6). Save its full stdout to `corpus_v2/VERIFY.txt`.
7. Done means: the last full run exits with code 0, and every line starts with `PASS`, `  NOTE`, or `  ingest`.

### 7.6a Resume (2026-10-30 rule change)

You already wrote `corpus_v2/src/*.md` under the old figure rule. Do not start over. For each document, in the order of §7.6:

1. Replace `corpus_v2/build.py`, `verify.py` and `figures.json` with the new copies (already in place in `corpus_v2/`; do not edit them).
2. Delete every `圖中文字：` line, and every other line or fragment that `verify.py --show` lists as figure text (labels, dimension values, pin fragments, figure-only formulas). Keep exactly one `[圖] <caption>` line per figure.
3. Keep all body text, headings and tables you already wrote; fix only what the new `verify.py` reports.
4. Rewrite NOTES.md entries that quote figure text: drop PDF-issue entries that rely only on figure text; add a `figure boxes` list for any classification you think is wrong.
5. Then continue §7.6 from the first document that does not PASS.

### 7.6b Second pass (2026-10-31 review)

`rag-reviewer` failed the first output (`reviews/2026-10-31-mvp-clean-review.md`). C3/C4 only check that characters and numbers exist, so many tables stayed in raw `pdftotext` order, and some figure text stayed in the body because black-label drawings had no box. `verify.py` now has C8, `tables.json` lists every page's tables, and `figures.json` covers all black-label drawings. The prompt for Codex:

```
Second pass on rag/corpus_v2 per docs/MVP-PDF-CLEAN-PLAN.md §7.6b and reviews/2026-10-31-mvp-clean-review.md: keep your src/*.md; use corpus_v2/verify.py, figures.json and tables.json exactly as installed (do not edit them); for every page listed in tables.json rebuild each table from the page image, cell by cell, as a pipe table with the listed column count (R6: merged cells copied into every cell they span, also across a page break; in the Modbus query/response field tables the group label such as 資料 is its own column, copied into every row it spans, giving 4 columns); delete all text that `python3 corpus_v2/verify.py --show <doc_id> <page>` lists as figure text; write each formula outside figures as one line (R7(d)); fix the review's 🔴/🟡 items (EV p18 source 7 No.1 torque limit is D; ELV p14 source 2 No.2~7 torque limit is D; ELV p39 9.5.1 control-mode cells of 01-01/01-02/01-03/05-01, 9.5.2 06-01 內容/設定範圍 copied to 06-02~06-08 and the ○○ control-mode cells copied to every row they span; EV p26 formula on one line and remove the false `[待確認：image shows 0.5V]` marker and the NOTES.md claim, because the image prints 0.0.5V like the text layer); list any figure-text or table-list entry you think is wrong in NOTES.md under `figure boxes` / `tables`; repeat until `python3 corpus_v2/verify.py` exits 0, then rewrite VERIFY.txt and report per §7.7.
```

### 7.7 Report (counts only)

Report one row per doc_id:
- pages;
- headings;
- tables;
- table_rows;
- figures (`[圖]` lines);
- `[待確認]` markers;
- `extra_chars` (from VERIFY.txt);
- the 5 pages with most extra chars;
- NOTES.md PDF-issue entries;
- ingest sections and chunks.

Then:
- the exit code of the final `verify.py` run;
- the number of `expected_headings.json` title corrections;
- the list of files created;
- the `figure boxes` entries in NOTES.md (page and reason), if any.

Do not paste document content into the report.

### Appendix A — `corpus_v2/build.py`

```python
#!/usr/bin/env python3
"""corpus_v2 build step (firmware-support MVP, decision 21).

Reads every cleaned source file corpus_v2/src/<doc_id>.md (page markers `<!-- page N -->`, headings `##`..`#####`)
and writes, next to this script, the files ingest.py reads:
  <doc_id>.md                 same text, page markers turned into blank lines, every heading written as `## `
  <doc_id>.md.pagemap.json    PDF page of every line (ingest.load_pagemap)
  <doc_id>.md.sections.json   heading level of every heading line (ingest.load_sections)
Generated files are never edited by hand; edit src/ and re-run.
Usage: python3 corpus_v2/build.py
"""
import hashlib
import json
import re
import sys
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import ingest  # noqa: E402

MARK = re.compile(r"^<!-- page (\d+) -->$")
HEAD = re.compile(r"^(#{2,5}) (\S.*)$")  # ## = level 1 ... ##### = level 4


def build(src: Path) -> tuple[int, int, int]:
    rows = []  # (text, page, level)
    page, fence = 0, False
    for n, raw in enumerate(src.read_text(encoding="utf-8").replace("\r\n", "\n").split("\n"), 1):
        ln = unicodedata.normalize("NFC", raw).rstrip()
        m = MARK.match(ln)
        if m:
            if int(m[1]) != page + 1:
                sys.exit(f"{src}:{n}: page marker {m[1]} after page {page}")
            page = int(m[1])
            rows.append(("", page, None))
            continue
        if ln.strip() and page == 0:
            sys.exit(f"{src}:{n}: text before <!-- page 1 -->")
        if ln.startswith("```"):
            fence = not fence
        h = None if fence else HEAD.match(ln)
        if ln.startswith("#") and not fence and not h:
            sys.exit(f"{src}:{n}: heading must be ## to ##### followed by one space: {ln[:40]!r}")
        rows.append((f"## {h[2]}", page, len(h[1]) - 1) if h else (ln, page, None))
    if fence:
        sys.exit(f"{src}: unclosed code fence")
    out = []  # same blank-line rules as ingest.normalize
    for r in rows:
        if r[0] == "" and (not out or out[-1][0] == ""):
            continue
        out.append(r)
    while out and out[-1][0] == "":
        out.pop()
    lines = [r[0] for r in out]
    text = "\n".join(lines) + "\n"
    assert ingest.normalize(text) == "\n".join(lines), "build output is not ingest-normalized"
    md = HERE / src.name
    md.write_text(text, encoding="utf-8", newline="\n")
    sha = hashlib.sha256(text.encode("utf-8")).hexdigest()
    runs = [[i + 1, p, p] for i, (_, p, _) in enumerate(out) if i == 0 or out[i - 1][1] != p]
    side = {"markdown": md.name, "markdown_sha256": sha, "n_lines": len(lines), "page_range": [1, page],
            "generator": "corpus_v2/build.py (page markers)", "runs": runs}
    md.with_name(md.name + ingest.PAGEMAP_SUFFIX).write_text(json.dumps(side, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    levels = [[i + 1, lvl, "markdown"] for i, (_, _, lvl) in enumerate(out) if lvl]
    md.with_name(md.name + ingest.SECTIONS_SUFFIX).write_text(
        json.dumps({"markdown_sha256": sha, "levels": levels, "preamble": []}, ensure_ascii=False, indent=1) + "\n",
        encoding="utf-8", newline="\n")
    return len(lines), page, len(levels)


if __name__ == "__main__":
    srcs = sorted((HERE / "src").glob("*.md"))
    if not srcs:
        sys.exit("no corpus_v2/src/*.md")
    for s in srcs:
        n, p, h = build(s)
        print(f"{s.name}: {n} lines, {p} pages, {h} headings")
```

### Appendix B — `corpus_v2/verify.py`

```python
#!/usr/bin/env python3
"""corpus_v2 checks (firmware-support MVP, decision 21). Exit 1 on any FAIL.

Compares every cleaned source corpus_v2/src/<doc_id>.md page by page with the PDF text layer (poppler pdftotext),
then builds and ingests the corpus. Text inside figures is not transcribed (operator 2026-10-30): a word is figure text when its centre lies in a
text run drawn in one of the figure colours of figures.json, or in a box listed there; figure text is left out of
what the page must contain, and must not appear in the cleaned page.
Usage: python3 corpus_v2/verify.py [doc_id ...]  |  python3 corpus_v2/verify.py --show <doc_id> <page>
"""
import collections
import html
import json
import re
import subprocess
import sys
import tempfile
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAG = HERE.parent
sys.path.insert(0, str(RAG))
import ingest  # noqa: E402

PDF_DIR = RAG / "tech file"
# doc_id: (pdf, body crop y_top..y_bottom in pt, TOC pages)
DOCS = {
    "afs-enc": ("AFS-ENC-SpecSheet_SS-01-S0201.pdf", (62, 790), []),
    "bvp": ("BVP-SpecSheet_SS-01-S0595.pdf", (62, 790), []),
    "dev": ("DEV-SpecSheet_SS-01-S0571.pdf", (62, 790), []),
    "elv": ("ELV-UserManual_UM-01-S0177.pdf", (40, 795), [1]),
    "ev": ("EV-UserManual_UM-01-S0271.pdf", (40, 795), [1, 2]),
}
# Spec sheets have no TOC: expected headings (level, page, title) in order. Filled from the plan, section 4.
EXPECTED = json.loads((HERE / "expected_headings.json").read_text(encoding="utf-8"))
# Tables each page must contain: column counts (after rule R6) per doc and page, checked against the page images.
TABLES = json.loads((HERE / "tables.json").read_text(encoding="utf-8"))["docs"]
# Figure boxes per page, [x0, y0, x1, y1] in pt from the top-left corner (as pdftotext -bbox); see the plan, section 1.4.
_FIG = json.loads((HERE / "figures.json").read_text(encoding="utf-8"))
FIG_COLOURS, FIGURES = set(_FIG["colours"]), _FIG["docs"]  # see figures.json "rule" and the plan, section 1.4
RUN = re.compile(r'<text top="(-?\d+)" left="(-?\d+)" width="(\d+)" height="(\d+)" font="(\d+)"')
WORD = re.compile(r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">(.*?)</word>')
# Private-use (Wingdings/Symbol) glyphs mean different things in different fonts (U+F081 is ① in model-code legends
# but ○ in ELV pp37/39), so they are not counted here; the brief's glyph table and the page image decide.
GLYPHS = set("①②③④⑤⑥○×□◇")  # what the glyph table maps PUA characters to: always allowed in cleaned text
SYMBOLS = set("℃°Ωμµ±~～×≦≧≤≥²³¼½①②③④⑤⑥⑦⑧⑨⑩□◇○●■→−%％")
MARK = re.compile(r"^<!-- page (\d+) -->$")
TOC = re.compile(r"^(?P<num>\d+(?:\.\d+)*)\.?\s*(?P<title>.*?)\s*\.{3,}\s*(?P<page>\d+)\s*$|^(?P<app>附錄.*?)\s*\.{3,}\s*(?P<apage>\d+)\s*$")
NUM_HEAD = re.compile(r"^(\d+(?:\.\d+)*)\.?(?:\s|$)")
UNCERTAIN = re.compile(r"\[待確認[:：][^\]]*\]")
NUMBER = re.compile(r"\d+(?:[.,]\d+)*")
SEP = re.compile(r"^\|(\s*:?-{3,}:?\s*\|)+$")
FORBIDDEN = [re.compile(p) for p in (r"Page \d+ of \d+", r"TRUMMAN TECHNOLOGY CORP", r"Release Date:", r"motors / drivers",
                                     r"\.{4,}", r"[-]", r"<!--(?! page \d+ -->)", r"\t")]


def clean(t: str) -> str:
    return unicodedata.normalize("NFC", re.sub(r"[\ue000-\uf8ff]", "", t))


def raw_text(pdf: Path, p: int, crop=None) -> str:
    """pdftotext -raw keeps each TOC entry on its own line (-bbox-layout joins the two TOC columns)."""
    cmd = ["pdftotext", "-raw", "-enc", "UTF-8", "-f", str(p), "-l", str(p)]
    if crop:
        cmd += ["-x", "0", "-y", str(crop[0]), "-W", "600", "-H", str(crop[1] - crop[0])]
    return clean(subprocess.run(cmd + [str(pdf), "-"], capture_output=True, text=True, check=True).stdout)


def figure_boxes(doc: str, p: int) -> list:
    """Figure areas of page p: every text run drawn in a figure colour (pdftohtml, pt) plus the hand-listed boxes."""
    xml = subprocess.run(["pdftohtml", "-xml", "-i", "-zoom", "1", "-stdout", "-f", str(p), "-l", str(p),
                          str(PDF_DIR / DOCS[doc][0])], capture_output=True, text=True, check=True).stdout
    col = dict(re.findall(r'fontspec id="(\d+)"[^>]*color="([^"]+)"', xml))
    runs = [[int(x), int(y), int(x) + int(w), int(y) + int(h)]  # unpadded: a few labels overprint body lines
            for y, x, w, h, f in RUN.findall(xml) if col[f] in FIG_COLOURS]
    return runs + FIGURES.get(doc, {}).get(str(p), [])


def page_text(pdf: Path, p: int, boxes: list, crop=None) -> tuple[str, str]:
    """(text outside figures, text inside figures) of page p, one PDF text line per line. A word belongs to a
    figure when its centre lies in one of the page's boxes; with crop, only words whose centre y is in the body."""
    xml = subprocess.run(["pdftotext", "-bbox-layout", "-enc", "UTF-8", "-f", str(p), "-l", str(p), str(pdf), "-"],
                         capture_output=True, text=True, check=True).stdout
    out, fig = [], []
    for line in re.findall(r"<line [^>]*>(.*?)</line>", xml, re.S):
        keep, inside = [], []
        for x0, y0, x1, y1, w in WORD.findall(line):
            cx, cy = (float(x0) + float(x1)) / 2, (float(y0) + float(y1)) / 2
            if crop and not crop[0] <= cy <= crop[1]:
                continue
            (inside if any(b[0] <= cx <= b[2] and b[1] <= cy <= b[3] for b in boxes) else keep).append(html.unescape(w))
        out.append(" ".join(keep))
        fig.append(" ".join(inside))
    return clean("\n".join(out)), clean("\n".join(fig))


def page_words(pdf: Path, p: int, boxes: list, crop=None) -> list:
    """Words outside figures as (text, x0, y0, x1, y1); PUA glyphs kept (C10 maps ○/× to them)."""
    xml = subprocess.run(["pdftotext", "-bbox-layout", "-enc", "UTF-8", "-f", str(p), "-l", str(p), str(pdf), "-"],
                         capture_output=True, text=True, check=True).stdout
    out = []
    for x0, y0, x1, y1, w in WORD.findall(xml):
        x0, y0, x1, y1 = float(x0), float(y0), float(x1), float(y1)
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        if crop and not crop[0] <= cy <= crop[1]:
            continue
        if not any(b[0] <= cx <= b[2] and b[1] <= cy <= b[3] for b in boxes):
            out.append((unicodedata.normalize("NFC", html.unescape(w)), x0, y0, x1, y1))
    return out


TOKEN = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9.\-_+/:]*[A-Za-z0-9])?")
CJK = re.compile(r"[\u3400-\u9fff]{2,}")
ALT = {"○": ("O", "\uf081"), "×": ("X", "\uf0ce")}  # cleaned glyph -> what the text layer prints


def cjk_ok(run: str, pool: str) -> bool:
    """True if the CJK run splits into pieces printed in pool; inner pieces need >= 2 chars (a cell wrapped onto
    several PDF lines reads as several pieces), the first and last piece may be 1 char."""
    n, ok = len(run), [True] + [False] * len(run)
    for j in range(1, n + 1):
        ok[j] = any(ok[i] and run[i:j] in pool and (j - i >= 2 or i == 0 or j == n) for i in range(j))
    return ok[n]


def c10_table(t: list, words: list) -> list:
    """Cell order: place each cell's tokens on the page; every token must sit under its own column.
    Only tokens found exactly once inside the table's area and its row band are used, so ambiguous cells are
    skipped rather than guessed. Returns problems as strings."""
    rows = [cells(r) for i, r in enumerate(t) if i != 1]
    def toks(c):  # short cells only (values, codes, model names); long text cells and flattened headers are skipped
        xs = [x for x in re.split(r"\s+|<br>", c) if x]
        return [] if " / " in c or len(xs) > 3 else [x for x in xs if len(x) >= 2 or x in ALT]
    index = collections.defaultdict(list)
    for w in words:
        index[w[0]].append(w)
    cands = lambda tok: [w for alt in ALT.get(tok, (tok,)) for w in index.get(alt, [])]
    uniq = [cands(x)[0] for r in rows for c in r for x in toks(c) if x not in ALT and len(cands(x)) == 1]
    if len(uniq) < 3:
        return []
    x0, x1 = min(w[1] for w in uniq) - 30, max(w[3] for w in uniq) + 30
    y0, y1 = min(w[2] for w in uniq) - 40, max(w[2] for w in uniq) + 15
    inside = lambda w: x0 <= w[1] <= x1 and y0 <= w[2] <= y1
    heads = lambda c: {ln.split()[0] for ln in c.split("<br>") if ln.split()}  # first word of each cell line
    placed = []  # (row, col, token x, cell)
    for ri, r in enumerate(rows):
        mine = collections.Counter(x for c in set(r) for x in set(toks(c)))
        hits = [(ci, x, w) for ci, c in enumerate(r) for x in toks(c) if mine[x] == 1
                for w in cands(x) if inside(w) and (x in ALT or sum(map(inside, cands(x))) == 1)]  # once in the table area
        if not hits:
            continue
        band = max({round(w[2]) for _, _, w in hits}, key=lambda y: len({ci for ci, _, w in hits if abs(w[2] - y) <= 11}))
        for ci, c in enumerate(r):
            for x in toks(c):
                ws = [w for cj, xx, w in hits if cj == ci and xx == x and abs(w[2] - band) <= 11]
                if len(ws) == 1 and x in heads(c):  # only the first word of each cell line marks the column
                    placed.append((ri, ci, ws[0][1], c))
    first = {}
    for ri, ci, x, c in placed:  # a cell's left edge: its leftmost placed token
        first[ri, ci] = min(x, first.get((ri, ci), x))
    # each column's x positions seen in at least 2 rows (side-by-side halves of one table give a column 2 positions)
    seen = collections.defaultdict(list)
    for (ri, ci), x in first.items():
        seen[ci].append(x)
    cols = {ci: [x for x in v if sum(abs(x - y) <= 15 for y in v) >= 2] or v for ci, v in seen.items()}
    dist = lambda ci, x: min(abs(x - y) for y in cols[ci])
    bad = set()
    for ri, ci, x, c in placed:
        near = min(cols, key=lambda k: dist(k, x))
        same_text = c in [rows[ri][k] for k in range(len(rows[ri])) if k != ci]  # value copied across columns (R6a)
        if near != ci and dist(near, x) + 15 < dist(ci, x) and not same_text:
            bad.add(f"row {ri + 1} col {ci + 1} {c[:30]!r} printed under column {near + 1}")
    return sorted(bad)


def n_pages(pdf: Path) -> int:
    out = subprocess.run(["pdfinfo", str(pdf)], capture_output=True, text=True, check=True).stdout
    return int(re.search(r"^Pages:\s+(\d+)", out, re.M)[1])


def counted(s: str) -> collections.Counter:
    return collections.Counter(c for c in s if c.isalnum() or c in SYMBOLS)


def cells(row: str) -> list[str]:
    return [c.strip() for c in re.split(r"(?<!\\)\|", row.strip())[1:-1]]


def split_pages(src: Path) -> dict[int, list[str]]:
    pages, cur = {}, None
    for ln in unicodedata.normalize("NFC", src.read_text(encoding="utf-8")).split("\n"):
        m = MARK.match(ln.strip())
        if m:
            cur = int(m[1])
            pages[cur] = []
        elif cur is not None:
            pages[cur].append(ln)
    return pages


def check_doc(doc: str) -> tuple[list[str], dict]:
    pdf_name, crop, toc_pages = DOCS[doc]
    boxes = lambda p: figure_boxes(doc, p)
    pdf, src = PDF_DIR / pdf_name, HERE / "src" / f"{doc}.md"
    fails, info = [], collections.Counter()
    if not src.exists():
        return [f"{src.name} missing"], info
    pages = split_pages(src)
    n = n_pages(pdf)
    if sorted(pages) != list(range(1, n + 1)):
        fails.append(f"C1 page markers {sorted(pages)[:3]}..{sorted(pages)[-3:]} != 1..{n}")
    heads = []  # (level, page, text)
    for p, lines in sorted(pages.items()):
        md = "\n".join(lines)
        # C2 forbidden content and table shape
        for i, ln in enumerate(lines):
            for f in FORBIDDEN:
                if f.search(ln) and not (p == 1 and f.pattern in ("Release Date:", "motors / drivers")):
                    fails.append(f"C2 p{p}: forbidden {f.pattern!r}: {ln[:60]!r}")
            if ln.startswith("#"):
                m = re.match(r"^(#{2,5}) (\S.*)$", ln)
                if not m:
                    fails.append(f"C2 p{p}: bad heading {ln[:60]!r}")
                else:
                    heads.append((len(m[1]) - 1, p, m[2].strip()))
        tables, cur = [], []
        for ln in lines + [""]:
            if ln.startswith("|"):
                cur.append(ln)
            elif cur:
                tables.append(cur)
                cur = []
        for t in tables:
            info["tables"] += 1
            info["table_rows"] += len(t) - 2
            if len(t) < 3 or not SEP.match(t[1].strip()):
                fails.append(f"C2 p{p}: table without header + separator row: {t[0][:60]!r}")
                continue
            w = len(cells(t[0]))
            if w < 2:
                fails.append(f"C2 p{p}: table with {w} column: {t[0][:60]!r}")
            for r in t[2:]:
                if len(cells(r)) != w:
                    fails.append(f"C2 p{p}: row has {len(cells(r))} cells, header {w}: {r[:60]!r}")
                elif not any(cells(r)):
                    fails.append(f"C2 p{p}: empty row")
        # C8 table reconstruction: every listed table must exist on this page as a pipe table with that many columns
        want_t = collections.Counter(TABLES.get(doc, {}).get(str(p), []))
        have_t = collections.Counter(len(cells(t[0])) for t in tables)
        if want_t - have_t:
            fails.append(f"C8 p{p}: tables.json lists tables with columns {sorted(want_t.elements())}, "
                         f"page has {sorted(have_t.elements())}; missing {sorted((want_t - have_t).elements())}")
        info["uncertain"] += len(UNCERTAIN.findall(md))
        info["figures"] += sum(ln.startswith("[圖]") for ln in lines)
        # C3 character coverage: body text of the page (header/footer cropped, TOC lines and figure words dropped)
        body, figtext = page_text(pdf, p, boxes(p), crop)
        full = page_text(pdf, p, boxes(p))[0]  # whole page outside figures (page-1 identity block uses the header)
        prev = page_text(pdf, p - 1, boxes(p - 1))[0] if p > 1 else ""  # a continued table repeats its header (R6f)
        # C7 figures: one `[圖] <caption>` line each, caption printed on this or the previous page (inside or outside
        # the figure) or equal to a heading above it; no figure-internal text; headings must lie outside figures
        sq = lambda s: re.sub(r"\s", "", s)
        here = sq(full + prev + figtext + (page_text(pdf, p - 1, boxes(p - 1))[1] if p > 1 else ""))
        for ln in lines:
            if "圖中文字" in ln or (ln.startswith("[圖") and not re.match(r"^\[圖\] \S", ln)):
                fails.append(f"C7 p{p}: figure-internal text or bad figure line: {ln[:60]!r}")
            elif ln.startswith("[圖] ") and sq(ln[4:]) not in here and ln[4:].strip() not in {h[2] for h in heads}:
                fails.append(f"C7 p{p}: figure caption is not printed on the page nor a heading above: {ln[:60]!r}")
            elif ln.startswith("#") and sq(ln.lstrip("#")) not in sq(full + prev) and sq(ln.lstrip("#")) in sq(figtext):
                fails.append(f"C7 p{p}: heading lies inside a figure box (box or heading wrong): {ln[:60]!r}")
        info["figure_words_excluded"] += len(figtext.split())
        if p in toc_pages:
            body = "\n".join(ln for ln in raw_text(pdf, p, crop).split("\n") if not TOC.match(ln.strip()) and ln.strip() != "目次")
            for w in figtext.split():  # figure words out of the raw body, one occurrence each
                body = body.replace(w, "", 1)
        mdc = UNCERTAIN.sub("", md).replace("<br>", " ")  # figure lines are checked by C7, not counted here
        mdc = "\n".join(ln for ln in mdc.split("\n") if not SEP.match(ln.strip()) and not ln.startswith("[圖]"))
        want, have, allowed = counted(body), counted(mdc), counted(full + prev)
        caps = "".join(ln[4:] for ln in lines if ln.startswith("[圖] "))  # a caption printed as body text counts here
        missing = want - have - counted(caps)
        new = {c: k for c, k in (have - want).items() if c not in allowed and c not in GLYPHS}
        if missing:
            fails.append(f"C3 p{p}: {sum(missing.values())} chars missing: {''.join(sorted(missing.elements()))[:80]}")
        if new:
            fails.append(f"C3 p{p}: chars not on this PDF page outside figures: {''.join(sorted(new))[:80]}")
        info["extra_chars"] += sum((have - want).values())
        info[f"extra_p{p}"] = sum((have - want).values())
        # C4 numbers, both directions, whitespace-insensitive
        flat_pdf, flat_md = re.sub(r"\s", "", full + "\n" + prev), re.sub(r"\s", "", mdc)
        for x in sorted(set(NUMBER.findall(mdc))):
            if x not in flat_pdf:
                fails.append(f"C4 p{p}: number {x!r} in cleaned text is not on the PDF page outside figures")
        for x in sorted(set(NUMBER.findall(body))):
            if x not in flat_md:
                fails.append(f"C4 p{p}: PDF number {x!r} missing from cleaned page")
        # C9 token provenance: every Latin/number token and CJK run of the cleaned page must be printed on this page
        # (outside figures); table cells may also come from the neighbouring pages (continued tables, merged cells)
        nxt = page_text(pdf, p + 1, boxes(p + 1))[0] if p < len(pages) else ""
        flat_t = re.sub(r"\s", "", full + "\n" + prev + "\n" + nxt)
        for ln in mdc.split("\n"):
            pool = flat_t if ln.startswith("|") else flat_pdf
            for x in TOKEN.findall(ln.replace("\\|", " ")):
                if x not in pool:
                    fails.append(f"C9 p{p}: token {x!r} is not printed on this page: {ln[:60]!r}")
            for run in CJK.findall(ln):
                if not cjk_ok(run, pool):
                    fails.append(f"C9 p{p}: text {run!r} is not printed on this page: {ln[:60]!r}")
        # C10 cell order: each table cell must lie in its own column on the page
        words = page_words(pdf, p, boxes(p), crop)
        for t in tables:
            if len(t) >= 3 and SEP.match(t[1].strip()):
                for b in c10_table(t, words):
                    fails.append(f"C10 p{p}: table {t[0][:40]!r}: {b}")
    # C5 headings
    sq = lambda s: re.sub(r"\s", "", s).casefold()
    if toc_pages:
        toc = []
        for p in toc_pages:
            for ln in raw_text(pdf, p).split("\n"):
                m = TOC.match(ln.strip())
                if m:
                    toc.append((m["num"], m["title"] or m["app"], int(m["page"] or m["apage"])))
        info["toc_entries"] = len(toc)
        got = {}
        for i, (lvl, p, t) in enumerate(heads):
            m = NUM_HEAD.match(t)
            key = m[1] if m else (t.split()[0] if t.startswith("附錄") else None)
            if key:
                if key in got:
                    fails.append(f"C5 heading number {key} twice")
                got[key] = (i, lvl, p, t)
        last = -1
        for num, title, page in toc:
            key = num or "附錄"
            if key not in got:
                fails.append(f"C5 TOC entry {num or ''} {title} (p{page}) has no heading")
                continue
            i, lvl, p, t = got[key]
            want_lvl = num.count(".") + 1 if num else 1
            if lvl != want_lvl:
                fails.append(f"C5 heading {key}: level {lvl}, TOC depth {want_lvl}")
            if p != page:
                fails.append(f"C5 heading {key}: on page {p}, TOC says {page}")
            if i < last:
                fails.append(f"C5 heading {key}: out of TOC order")
            last = i
            if sq(title) not in sq(t):
                info["toc_title_differs"] += 1
                print(f"  NOTE {doc} heading {key}: body {t!r} vs TOC {title!r}")
    else:
        exp = [tuple(e) for e in EXPECTED.get(doc, [])]
        if not exp:
            fails.append(f"C5 no expected headings for {doc} in expected_headings.json")
        got = [(lvl, p, sq(t)) for lvl, p, t in heads]
        want = [(lvl, p, sq(t)) for lvl, p, t in exp]
        if got != want:
            for a, b in zip(got + [None] * len(want), want + [None] * len(got)):
                if a != b:
                    fails.append(f"C5 first heading difference: cleaned {a} vs expected {b}")
                    break
    info["headings"] = len(heads)
    return fails, info


def check_ingest() -> list[str]:
    fails = []
    r = subprocess.run([sys.executable, str(HERE / "build.py")], capture_output=True, text=True)
    if r.returncode:
        return [f"C6 build.py failed: {r.stdout}{r.stderr}"]
    with tempfile.TemporaryDirectory() as out:
        rep = ingest.ingest(HERE / "corpus.json", Path(out))
        rows = [json.loads(l) for l in open(Path(out) / "chunks.jsonl", encoding="utf-8")]
    fails += [f"C6 ingest warning: {w}" for w in rep["warnings"]]
    fails += [f"C6 chunk {c['chunk_id']}: pages {c['pages']} ({c['page_granularity']})" for c in rows
              if c["page_granularity"] != "page" or not c["pages"]]
    for r_ in rep["revisions"]:
        print(f"  ingest {r_['doc_id']}: sections={r_['sections']} blocks={r_['blocks']} chunks={r_['chunks']} "
              f"structuring={r_['structuring']} cleaning={r_['cleaning']}")
    return fails


def main() -> int:
    if sys.argv[1:2] == ["--show"]:  # --show <doc_id> <page>: the page's body text and its figure (excluded) text
        doc, p = sys.argv[2], int(sys.argv[3])
        body, fig = page_text(PDF_DIR / DOCS[doc][0], p, figure_boxes(doc, p), DOCS[doc][1])
        nb = lambda t: "\n".join(ln for ln in t.split("\n") if ln.strip())
        print(f"== body (write this)\n{nb(body)}\n== inside figure boxes (do not write)\n{nb(fig)}")
        return 0
    docs = sys.argv[1:] or list(DOCS)
    bad = 0
    for d in docs:
        fails, info = check_doc(d)
        top = sorted(((v, k) for k, v in info.items() if k.startswith("extra_p")), reverse=True)[:5]
        summary = {k: v for k, v in info.items() if not k.startswith("extra_p")}
        print(f"{'FAIL' if fails else 'PASS'} {d}: {summary} most extra chars: {[(k[6:], v) for v, k in top if v]}")
        for f in fails:
            print("  " + f)
        bad += len(fails)
    if not sys.argv[1:]:
        f6 = check_ingest()
        print(("FAIL" if f6 else "PASS") + " build + ingest")
        for f in f6:
            print("  " + f)
        bad += len(f6)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
```

### Appendix C — `corpus_v2/expected_headings.json`

Each entry is `[level, page, title]`, in document order.

```json
{
 "afs-enc": [
  [1,1,"產品說明"],[1,1,"特點"],[2,1,"運轉模式"],[2,1,"控制命令方式"],[2,1,"I/O (功能可設定)"],[1,1,"應用"],
  [1,1,"產品型號看法"],[1,1,"產品列表"],[1,1,"產品版本與功能"],
  [1,2,"產品規格"],[1,2,"控制規格"],
  [1,3,"RS-485 通訊規格"],[1,3,"一般規格"],
  [1,4,"安裝尺寸圖 (單位: mm)"],[2,4,"水平安裝"],[2,4,"垂直安裝"],
  [1,5,"連接器與各部功能"],[2,5,"CN1 AC 電源輸入連接器"],[2,5,"CN2 回生電阻器連接器"],[2,5,"CN3 馬達動力輸出連接器"],
  [2,5,"CN4 馬達回授信號連接器"],[2,5,"CN5 RS485 通訊連接器"],[2,5,"CN6 RS232 通訊連接器"],
  [2,6,"CN7 I/O 連接器 (數位輸入)"],[2,6,"CN8 I/O 連接器 (數位輸出/類比輸入)"],
  [1,7,"連接圖"],[2,7,"SINK 連接 (低電平作動) - 數位輸入使用內部 5VDC 電源"],
  [2,8,"SINK 連接 (低電平作動) - 數位輸入使用外部 24VDC 電源"],
  [2,9,"SOURCE 連接 (高電平作動) - 數位輸入使用外部 24VDC 電源"],
  [2,10,"外接 Relay 模組接線圖說明"],[2,10,"連接範例"],
  [1,11,"保護功能 (Alarm)"],[2,11,"ALM LED"],[1,11,"修訂紀錄"]
 ],
 "bvp": [
  [1,1,"特點"],[1,1,"產品型號看法"],[1,1,"電源規格"],[1,1,"輸入輸出"],
  [1,2,"介面"],[2,2,"LED"],[2,2,"DC 主電源輸入端子 (B+ B-)"],[2,2,"馬達動力輸出端子 (U, V, W)"],
  [2,3,"CN1 馬達回授信號連接器"],[2,3,"CN2 通訊連接器"],[2,3,"CN3 外部類比輸入連接器"],[2,3,"CN4 IO 與控制電源連接器"],
  [1,4,"連接圖"],[1,4,"安裝尺寸圖 (單位: mm)"],
  [1,5,"保護功能 (Alarm)"],[2,5,"報警狀態器存器位址"],[2,5,"ALM LED"],
  [1,6,"修訂紀錄"]
 ],
 "dev": [
  [1,1,"特點"],[1,1,"產品型號看法"],[1,1,"基本規格"],[1,1,"輸入輸出"],
  [1,2,"介面"],[2,2,"電源連接端子 (TB1/TB2/TB3/TB4)"],[2,2,"CN1 MBRAKE 抱閘(剎車)輸出 (MB)"],[2,2,"CN4 回生電阻連接器 (RGN)"],
  [2,3,"CN7 I/O 連接器"],[2,3,"CN5 / CN6 通訊連接器"],[2,3,"CN8 通訊連接器"],
  [2,4,"CN2 馬達 1 信號連接器"],[2,4,"CN3 馬達 2 信號連接器"],[2,4,"LED 功能說明"],[2,4,"SW1 通訊終端電阻設定"],
  [2,4,"SW2 通訊 ID 設定 (D 版以後)"],[2,4,"SW2 通訊 ID 設定 (C 版以前)"],
  [1,5,"連接圖"],
  [1,6,"安裝尺寸圖 (單位: mm)"],[2,6,"包含連接器"],[2,6,"安裝孔資訊"],
  [1,7,"保護功能 (Alarm)"],[2,7,"報警狀態器存器位址"],[2,7,"ALM LED"],
  [1,8,"修訂紀錄"]
 ]
}
```

### Appendix D — `corpus_v2/corpus.json`

```json
{
 "_comment": "corpus_v2 manifest (firmware-support MVP, decision 21). Read by ingest.py --manifest corpus_v2/corpus.json; product_registry.json next to it. Markdown files are generated by corpus_v2/build.py from corpus_v2/src/.",
 "documents": [
  {
   "doc_id": "afs-enc",
   "product_id": "afs",
   "version": "SS-01-S0201-rev2.0",
   "title": "AFS 系列(F02) 直流無刷馬達驅動器 產品規格書 (AFSDR-C400RTE)",
   "source_pdf": "../tech file/AFS-ENC-SpecSheet_SS-01-S0201.pdf",
   "markdown": "afs-enc.md",
   "pdf_sha256": "841ea73796471d88ab277273fb72b29b52bed89f05e06a65a0df944921a3f6e9",
   "is_current": true,
   "enabled": true,
   "format": "docling",
   "repeated_headings": [],
   "owner": "Dexmart 工程部",
   "origin": "Dexmart（創盟電子工業股份有限公司）",
   "classification": "public",
   "audience": "external",
   "doc_type": "product_spec"
  },
  {
   "doc_id": "bvp",
   "product_id": "bvp",
   "version": "SS-01-S0595-rev1.3",
   "title": "BVP 系列(J06)直流無刷馬達驅動器 產品規格書",
   "source_pdf": "../tech file/BVP-SpecSheet_SS-01-S0595.pdf",
   "markdown": "bvp.md",
   "pdf_sha256": "cdf173f5d60cce247c9dd54e8bcc8c13a559f36fbcd1bff9297ea033be850125",
   "is_current": true,
   "enabled": true,
   "format": "docling",
   "repeated_headings": [],
   "owner": "Dexmart 工程部",
   "origin": "Dexmart（創盟電子工業股份有限公司）",
   "classification": "public",
   "audience": "external",
   "doc_type": "product_spec"
  },
  {
   "doc_id": "dev",
   "product_id": "dev",
   "version": "SS-01-S0571-rev1.5",
   "title": "DEV 系列(I04) 雙驅直流無刷馬達驅動器 產品規格書",
   "source_pdf": "../tech file/DEV-SpecSheet_SS-01-S0571.pdf",
   "markdown": "dev.md",
   "pdf_sha256": "4de6188649d9193c293f48228e74954b7ac544565c14614ce87a3753ee5d8a5c",
   "is_current": true,
   "enabled": true,
   "format": "docling",
   "repeated_headings": [],
   "owner": "Dexmart 工程部",
   "origin": "Dexmart（創盟電子工業股份有限公司）",
   "classification": "public",
   "audience": "external",
   "doc_type": "product_spec"
  },
  {
   "doc_id": "elv",
   "product_id": "elv",
   "version": "UM-01-S0177-rev9.1",
   "title": "ELV 系列(F01) 直流無刷馬達驅動器 使用手冊",
   "source_pdf": "../tech file/ELV-UserManual_UM-01-S0177.pdf",
   "markdown": "elv.md",
   "pdf_sha256": "4f5e79722e13a6a0d9884d48f1c415f09445c3c3547553268f9d1c639a09f532",
   "is_current": true,
   "enabled": true,
   "format": "docling",
   "repeated_headings": [],
   "owner": "Dexmart 工程部",
   "origin": "Dexmart（創盟電子工業股份有限公司）",
   "classification": "public",
   "audience": "external",
   "doc_type": "product_spec"
  },
  {
   "doc_id": "ev",
   "product_id": "ev",
   "version": "UM-01-S0271-rev8.2",
   "title": "EV 系列(E02) 直流無刷馬達驅動器 使用手冊",
   "source_pdf": "../tech file/EV-UserManual_UM-01-S0271.pdf",
   "markdown": "ev.md",
   "pdf_sha256": "a46f071a6eb8f160f1fc89e7ca09f554f5a649ec7a32c7d54d5c728f0d4e7a7d",
   "is_current": true,
   "enabled": true,
   "format": "docling",
   "repeated_headings": [],
   "owner": "Dexmart 工程部",
   "origin": "Dexmart（創盟電子工業股份有限公司）",
   "classification": "public",
   "audience": "external",
   "doc_type": "product_spec"
  }
 ]
}
```

### Appendix E — `corpus_v2/product_registry.json`

```json
{
 "_comment": "corpus_v2 products (decision 21 MVP). Aliases are exact strings printed in the PDFs; series codes (F01, F02, E02, I04, J06) are left out on purpose.",
 "products": {
  "afs": {
   "aliases": [
    "AFS",
    "AFSD",
    "AFSDR",
    "AFSDR-C400RTE",
    "BL5C10030",
    "BL5C15030",
    "BL5C20030",
    "BL5C35030"
   ],
   "source": "AFS-ENC-SpecSheet SS-01-S0201 p1"
  },
  "bvp": {
   "aliases": [
    "BVP",
    "BVPC",
    "BVP-F130CP",
    "BVP-F190CP",
    "BVPC-F130CE",
    "BVPC-F190CE"
   ],
   "source": "BVP-SpecSheet SS-01-S0595 p1"
  },
  "dev": {
   "aliases": [
    "DEV",
    "DEV□-F050CE"
   ],
   "source": "DEV-SpecSheet SS-01-S0571 p1"
  },
  "elv": {
   "aliases": [
    "ELV",
    "ELVDS",
    "ELVDR",
    "ELVDS-K015CQ",
    "ELVDR-K020CQ",
    "ELVM2K04030",
    "ELVM2K08030",
    "ELVM5K10033",
    "ELVM5K15033"
   ],
   "source": "ELV-UserManual UM-01-S0177 p3"
  },
  "ev": {
   "aliases": [
    "EV",
    "EVDR",
    "EVDR-K045CQ",
    "EVDR-K045CQE",
    "EVDR-N045CQ",
    "EVDR-N045CQE",
    "EVM5K150",
    "EVM5K200",
    "EVM5K350",
    "EVM5N350",
    "EVM5N500",
    "EVM5N750"
   ],
   "source": "EV-UserManual UM-01-S0271 p3"
  }
 }
}
```

---

### Appendix F — `corpus_v2/figures.json`

The figure-text rule (§1.4); data, not code. Do not edit.

```json
{"rule": "A PDF word is figure text when its centre lies in a text run drawn in one of these colours (pdftohtml -xml) or in a box below. The drawings embedded in the five PDFs print their labels in these colours; body text, tables and cross-reference links use #000000, #1f487c, #0000ff, #4aacc5, #999999. The boxes cover the few drawings whose labels are black. Box = [x0, y0, x1, y1] in pt, top-left origin (pdftotext -bbox).",
 "colours": ["#221815", "#181823", "#ff0000", "#156dab", "#2973ac"],
 "docs": {
  "afs-enc": {"4": [[33, 112, 520, 421], [33, 434, 520, 738]], "5": [[36, 110, 252, 300], [170, 360, 255, 374], [170, 458, 222, 467], [150, 512, 222, 550], [192, 597, 236, 650], [428, 580, 485, 591], [428, 664, 550, 713]], "7": [[316, 124, 412, 177]], "8": [[320, 80, 418, 132]], "9": [[272, 96, 372, 150]]},
  "elv": {"4": [[70, 75, 490, 278]], "5": [[68, 445, 338, 620], [68, 634, 480, 724]], "6": [[507, 120, 563, 209], [507, 415, 567, 461], [45, 487, 205, 528], [118, 585, 285, 622], [185, 680, 245, 770]], "15": [[410, 645, 562, 772]], "16": [[412, 378, 568, 505], [412, 658, 568, 786]], "18": [[376, 478, 560, 605]], "22": [[390, 406, 565, 535]], "23": [[400, 300, 412, 330]], "30": [[187, 392, 414, 450]], "31": [[240, 566, 296, 616], [240, 684, 295, 731]]},
  "ev": {"7": [[68, 119, 560, 445], [68, 465, 560, 752]], "8": [[374, 140, 460, 185], [34, 470, 300, 515], [34, 558, 300, 610]], "9": [[385, 345, 460, 400]], "19": [[405, 600, 560, 740]], "20": [[405, 315, 562, 460], [405, 645, 562, 778]], "21": [[405, 600, 562, 775]], "22": [[405, 695, 562, 797]], "26": [[395, 480, 562, 650]], "27": [[386, 276, 560, 395], [390, 606, 560, 726]], "40": [[190, 401, 402, 462]], "41": [[240, 565, 292, 617], [240, 683, 292, 733]], "57": [[47, 527, 66, 572]]},
  "bvp": {"4": [[30, 445, 460, 740]]},
  "dev": {"2": [[40, 428, 190, 488]], "6": [[30, 115, 500, 405], [30, 433, 530, 785]]}
 }
}
```

### Appendix G — `corpus_v2/tables.json`

Tables per page for C8 (2026-10-31, from the page images); data, not code. Do not edit.

```json
{"rule": "Per page, the column count of every table the cleaned page must contain, after rule R6 (side-by-side halves with one header = one table; two-level headers flattened; nested tables stay inside their cell; a continued table counts on each page). Listed from the page images on 2026-10-31; tables whose column count was ambiguous are left out. C8 fails when a listed table is missing; extra tables are allowed.",
 "docs": {
  "afs-enc": {"1": [13, 3], "2": [4, 3], "3": [3, 2, 3], "4": [], "5": [2, 2, 3, 3, 3, 3, 3], "6": [4, 4], "7": [], "8": [], "9": [], "10": [], "11": [4, 3]},
  "bvp": {"1": [4, 3, 3], "2": [3, 2, 2, 2], "3": [3, 3, 3, 4], "4": [], "5": [2, 4], "6": [3]},
  "dev": {"1": [4, 2, 2], "2": [2, 2, 2, 2], "3": [4, 3, 3], "4": [4, 2, 2, 4, 4], "5": [], "6": [], "7": [2, 4], "8": [3]},
  "elv": {"1": [], "2": [2], "3": [3, 3, 3, 2], "4": [2], "5": [2], "6": [2, 4, 5, 4, 3], "7": [], "8": [5, 4], "9": [5, 5], "10": [5, 5, 5], "11": [], "12": [4, 4, 4], "13": [4, 3, 4, 10], "14": [7, 7], "15": [5, 2, 2], "16": [2, 4, 4], "17": [5, 4, 4], "18": [5], "19": [5, 5], "20": [5, 4], "21": [4, 5, 2], "22": [2, 2, 3], "23": [4, 3, 4, 3], "24": [4], "25": [4, 5], "26": [6, 3], "27": [5, 5, 4, 4, 4], "28": [4, 4, 4], "29": [4, 2], "30": [3, 4, 3], "31": [4, 2, 2, 4, 4, 3, 3, 3, 3], "32": [4, 4, 4, 4, 4, 4], "33": [4, 4, 4, 4, 4, 4, 4], "34": [4, 4, 4, 4, 4, 4, 4], "35": [4, 4, 6], "36": [6, 3, 4], "37": [4, 5, 5, 8], "38": [11], "39": [8, 8], "40": [8, 8], "41": [8], "42": [8, 8], "43": [4, 3], "44": [3]},
  "ev": {"1": [], "2": [2], "3": [3, 3], "4": [2, 3], "5": [2], "6": [2], "7": [], "8": [2, 2, 3, 3], "9": [4, 3], "10": [3], "11": [], "12": [5, 4], "13": [5, 5], "14": [5, 5], "15": [5, 5], "16": [4, 4], "17": [4, 3, 4], "18": [7, 7], "19": [5, 2, 2], "20": [2, 4, 4], "21": [5], "22": [4, 4, 5], "23": [5], "24": [5, 5, 4], "25": [4, 5], "26": [2, 2, 2, 3], "27": [4, 3, 4, 3], "28": [6], "29": [3, 4], "30": [4, 5, 5], "31": [7, 2], "32": [4, 4, 4, 4, 4, 4], "33": [4, 5, 5], "34": [4], "35": [4, 5], "36": [6, 3], "37": [5, 5, 4, 4, 4], "38": [4, 4, 4], "39": [4, 2], "40": [3, 4, 3], "41": [4, 2, 2, 4, 4, 3, 3, 3, 3], "42": [4, 4, 4, 4, 4, 4], "43": [4, 4, 4, 4, 4, 4, 4], "44": [4, 4, 4, 4, 4, 4, 4], "45": [4, 4, 6], "46": [6, 3], "47": [4], "48": [5, 5, 8], "49": [11, 9, 9], "50": [9], "51": [9, 8], "52": [8, 9, 8], "53": [8], "54": [6, 3], "55": [], "56": [], "57": [2], "58": [3]}
 }
}
```

## claude_2 決定（2026-10-30，決定 16 授權）

§6 五項全部照建議：1 獨立 `corpus_v2/`；2 `format` 沿用 `"docling"`；3 五份都填 `product_spec`；4 `DEV`、`EV` 別名保留，用 150 題量誤判；5 最後抽查由 `rag-reviewer` 依 §4.3 看圖比對，報告存 `reviews/`。執行：Codex `gpt-6-luna`、effort max、fast（service tier priority），sandbox workspace-write，工作目錄 `rag/`。
