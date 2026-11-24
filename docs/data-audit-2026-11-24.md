# Data-Audit-1：資料層缺陷盤點（2026-11-24）

操作員 2026-11-24：「我需要你先把資料方面先處理乾淨完整」。本檔只做**量測**，不改語料、索引或程式。
範圍：`驅動器手冊2/驅動器手冊/` 28 份 PDF、`corpus_v3/docs.json`、`corpus_v3/src/*.md`、`index/lookup_v3.jsonl`、`index/spec_v3.jsonl`、`index_mvp3/chunks.jsonl`（live chunk）、`corpus_v3/product_registry.json`＋`scope.py`。未讀 `/data/*-sealed`、`gpu_job/`。

量測對象的版本：HEAD `a731254` 的 `scope.py`、`mvp4.py`、`lookup_v3.py`（審核時 working tree 的這三個檔與 HEAD 相同；`eval/facttable1/*` 有他人未 commit 的修改，與本檔無關）。

## 0. 結論（先看這段）

1. **完整性沒有問題**：28 份 PDF 都在 docs.json，sha256 相符；PDF 頁數＝docs.json＝md 頁碼，沒有缺頁。逐頁比對 PDF 文字層的數值（數字、hex 位址、參數 ID），**PDF 有、md 前後頁都沒有的只有 12 個**，全部可以解釋：已記錄的手冊修正 3 處（5 個 token：bvp-com-en p18 4004h、dev-com-zh p16 4061h、m1-ss p1 45）、canopen-en p38／p55 儲存格被裁切的版本字串 2 個、canopen-en p38／p56／p76 `unsigne16` 斷字 3 個、omj1e-ss p1 目錄數字 1 個、canopen-en p55 單字元「0」1 個（前後頁 md 都有，未逐一定位）。同頁數量少於 PDF、但前後頁有的 token（`missing_nearby`，約 96 個）逐一看過：全是已套用的操作員 11-23 修正（DEV 04-05～04-12 對調、20→24 V、3D1Ch）、圖上的腳位編號，或小數字的計數差，沒有發現列被放到錯頁。每頁表格數（`tablecount.py`：pdfplumber `find_tables` vs md）：全語料 pdfplumber 1746 個、md 1517 個（非目錄頁，fig 區塊外）；pdfplumber 比 md 多的 156 頁（多半是一張表被格線切成數段），抽出這些頁 6083 個含數字的 PDF 儲存格去比對 md 前後頁，98% 找得到；其餘 126 個抽查了 6 個（dev-um-zh p3／p18／p20、bvp-com-en p20、m1-um-zh p9 的 M1／M2 合併列被 md 拆成兩列；ev-com-en p2 重排）與 md=0 的頁（尺寸圖旋轉文字，值在 fig 區塊；頁尾地址框），都在 md 裡；部分未配對是比對方法造成（md 端去掉 `|`、PDF 端沒去）。其餘未逐格確認，但數值內容由逐頁 `tokens.py` 涵蓋（PDF→md 缺的數值只有上述 12 個）。**沒有發現被漏掉的表格或列**。
2. **問題集中在三類**：
   - **m1-um-en 清理不完整**（🔴）：20 頁殘留 pdftotext 排版原文（186 行），與清理後的表格重複並存；表格內保留 PDF 文字層的字距空格，使數值被拆開（05-10 預設「63 00」＝6300、07-03「1 024」、06-29 位址「0 61 Ch」查不到）。
   - **中英版修正不同步**（🔴）：dev-com-zh 已依規則修正的誤印（4061h→4601h、3D1Ch→3D1Dh），英文版 dev-com-en 同一處仍原樣；3D1Ch 那一列連註記都沒有，lookup 直接提供錯位址。
   - **表格結構與跨頁**（🟡）：1400h 位元表兩層表頭（7 本手冊）、跨頁列殘片 36 列（下一頁重寫 key、預設值等欄空白）、儲存格續頁文字被寫成段落（lookup 列看不到）、重複欄名（canopen「Data×8」）。
3. **適用性標籤有無法追溯的部分**（🟡，需工程部）：canopen 第 17 章 CIA402（270 個 chunk）及第 16.2/16.3 章 CiA402 PDO Mapping 被標成「CANopen 手冊通用章（DEV、BVP、M0X、OMSX）」，但手冊沒有寫 CiA 402 適用哪些系列；M0X、OMSX 的型號成員仍是 UNKNOWN。
4. **模型實際看到的內容**（第 7 項，32 題 CPU 代理）：每個段落都帶手冊名、章節、頁碼與適用標籤；Lookup 列都帶完整欄名；全語料 1874 個 chunk 沒有任何「沒有表頭的表格片段」。看到的問題是：章節標題重複編號（「8.1.3 8.1.3」）、跨頁殘片列、`<br>` 原樣出現在「欄名=值」行。

## 1. 方法與證據等級

| 檢查 | 工具（`eval/data_audit/`） | 覆蓋範圍 | 證據等級 |
|---|---|---|---|
| 1 過期／頁數 | `stale.py` | 28 份全部 | 檔案實測 |
| 1 完整性（數值雙向） | `tokens.py`（pdfplumber，正文區＝`gates/*/layout.json` crop；`refilter` 再用 pdftotext 前後頁複核） | 28 份全部頁（目錄頁除外） | PDF 文字層實測；圖片頁（文字層 < 5 個數值）只能目視 |
| 2 表格結構 | `tables.py` | 1663 個 pipe table、12684 列 | md 實測；每類抽樣對 PDF |
| 2 欄位對齊 | `align.py`（pdfplumber 表格格線） | 識別碼列 4091 列（`--all-rows` 再比 12 份規格書全部列） | PDF 格線實測 |
| 1 表格數 | `tablecount.py`（每頁 pdfplumber `find_tables` vs md 表格 vs docling；多出的頁再比儲存格內容） | 28 份全部頁（目錄頁除外） | PDF 格線實測 |
| 2 目視 | pdftoppm＋看圖（Sonnet 子代理逐格比對，主對話抽看） | 表格 74 個：ev-um 9、bvp-ss-en 15、bvp-ss-zh 10、dev-ss 13、ev-ss-zh 12、lc1-ss 9、rms1-cal 4、afs-ss-en 1、oms2-ss 1；圖片頁 cia402 p17、p22、m1-um-en p7、dev-ss p5、ev-ss-en p19、canopen-en p147；另看 bvp-com-en p44、omx-mit p11、ev-ss-en p5、dev-ss p6 | 人工看圖：74 個表格中 1 個缺陷（ev-um p50）；圖片頁數值全對 |
| 3 lookup 脈絡 | `tables.py`、`context.py` | 5281 列 | 實測 |
| 4 標籤 | registry、`spec_v3.jsonl`、28 份 PDF 全文搜尋 | 全部 | 實測 |
| 5 手冊錯誤 | `pairs.py`（同 key 比位址／預設值；`spec_v3` 同型號同欄位跨手冊比範圍）＋既有清單 | 5 組中英對＋2 組同語言使用手冊 vs 通訊手冊＋spec_v3 全部 | 候選逐一對 PDF |
| 6 清理 | `clean.py` | 28 份全部 | md＋pdftotext 實測 |
| 7 模型所見 | `context.py` | 32 題開發題 | **CPU 代理**：段落組裝走 live 程式，排序改用 BM25 單一 lane（非 GPU T48＋reranker） |

pdfplumber 不在專案 `.venv`；審核時裝在 scratchpad venv（`python3 -m venv pv && pv/bin/pip install pdfplumber`，0.11.11）。

嚴重度：🔴 系統實際提供錯值或錯的適用範圍；🟠 內容缺漏，問題答不出來；🟡 缺脈絡（表頭、章節、系列）可能誤導；⚪ 外觀或雜訊。

## 2. 各手冊總表

欄位說明（`eval/data_audit/summary.py` 產生）：已比對表格＝`align.py` 用 PDF 格線自動比對的表格數／對照 PDF 圖片人工目視的表格數；A＝完整性缺陷；B＝表格忠實度實例數；C＝表頭有缺陷（空／重複欄名）的 lookup 列＋表格後面的註解行（不在 lookup 列內）；D＝標籤問題；E＝語料內既有的手冊問題註記（`[手冊疑似錯誤]`、`[手冊不一致]`、`[中英版不一致]`）＋本次新發現（E 欄為合計）；F＝清理實例（排版原文行、被拆開的數值、錯誤參照、亂碼、重複章節編號標題）。A 欄在逐頁數值比對後都是 0。

| 手冊 | 頁 | md 表格 | lookup 列 | 已比對表格（自動／目視） | A | B | C | D | E（註記＋新） | F | 最高 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| afs-ss-en | 15 | 46 | 7 | 3／1 | 0 | 0 | 3 | 0 | 3 | 0 | 🟡 |
| bvp-com-en | 47 | 83 | 267 | 28／0 | 0 | 10 | 5 | 0 | 32 | 23 | 🟡 |
| bvp-com-zh | 46 | 86 | 274 | 28／0 | 0 | 6 | 1 | 0 | 30 | 26 | 🟡 |
| bvp-ss-en | 6 | 19 | 1 | 2／15 | 0 | 0 | 2 | 1 | 8 | 0 | 🟡 |
| bvp-ss-zh | 6 | 32 | 1 | 2／10 | 0 | 0 | 1 | 0 | 7 | 0 | 🟡 |
| canopen-en | 169 | 206 | 1519 | 97／0 | 0 | 10 | 15 | 3 | 4 | 160 | 🟡 |
| canopen-zh | 173 | 202 | 1435 | 100／0 | 0 | 3 | 3 | 3 | 4 | 138 | 🟡 |
| cia402 | 55 | 51 | 130 | 24／0 | 0 | 2 | 1 | 1 | 0 | 0 | 🟡 |
| dev-com-en | 47 | 86 | 296 | 28／0 | 0 | 3 | 4 | 0 | 51 | 61 | 🔴 |
| dev-com-zh | 46 | 83 | 297 | 27／0 | 0 | 2 | 4 | 0 | 38 | 51 | 🟡 |
| dev-ss | 7 | 24 | 0 | 2／13 | 0 | 0 | 2 | 1 | 3 | 0 | 🟡 |
| dev-um-en | 29 | 50 | 82 | 13／0 | 0 | 1 | 3 | 0 | 16 | 35 | 🟡 |
| dev-um-zh | 28 | 49 | 108 | 12／0 | 0 | 4 | 3 | 0 | 19 | 1 | 🟡 |
| ev-com-en | 39 | 77 | 159 | 17／0 | 0 | 3 | 4 | 0 | 15 | 49 | 🟡 |
| ev-ss-en | 22 | 55 | 7 | 3／0 | 0 | 1 | 3 | 0 | 15 | 0 | 🟡 |
| ev-ss-zh | 14 | 40 | 10 | 1／12 | 0 | 0 | 5 | 0 | 14 | 0 | 🟡 |
| ev-um | 58 | 176 | 307 | 0／9 | 0 | 2 | 17 | 0 | 9 | 0 | 🟡 |
| lc1-com | 35 | 85 | 197 | 25／0 | 0 | 3 | 4 | 0 | 9 | 2 | 🟡 |
| lc1-ss | 7 | 29 | 8 | 2／9 | 0 | 0 | 0 | 0 | 3 | 0 | 🟡 |
| m1-ss | 8 | 28 | 5 | 3／0 | 0 | 0 | 1 | 1 | 1 | 0 | 🟡 |
| m1-um-en | 24 | 40 | 70 | 13／0 | 0 | 2 | 1 | 0 | 9 | 258 | 🔴 |
| m1-um-zh | 24 | 43 | 71 | 16／0 | 0 | 3 | 1 | 0 | 8 | 1 | 🟡 |
| omj1e-ss | 9 | 18 | 0 | 9／0 | 0 | 0 | 0 | 0 | 2 | 0 | ⚪ |
| oms1-ss | 6 | 10 | 0 | 8／0 | 0 | 0 | 0 | 0 | 2 | 0 | 🟡 |
| oms2-ss | 7 | 12 | 0 | 7／1 | 0 | 0 | 0 | 1 | 3 | 0 | 🟡 |
| omx-mit | 11 | 5 | 25 | 2／0 | 0 | 0 | 0 | 1 | 0 | 0 | 🟡 |
| rms1-cal | 5 | 4 | 5 | 1／4 | 0 | 0 | 0 | 0 | 0 | 0 | ⚪ |
| rms1-ss-en | 8 | 24 | 0 | 10／0 | 0 | 0 | 0 | 0 | 0 | 0 | 🟡 |
| 合計 | 951 | 1663 | 5281 | | 0 | 55 | 83 | 12 | 305 | 805 | |

F 欄的 805 中有 562 是「章節標題重複編號」（⚪），m1-um-en 的 258 ＝ 186 行排版原文＋41 個被拆開的數值或代號（如 `63 00`、`S /D/P`）（🔴）＋31 個重複編號標題。

「最高」欄由各欄背後的缺陷編號推得：🔴＝DA-01、DA-02 所在手冊；🟡＝B、C、D 任一欄 > 0（除 DA-16、17 外都是 🟡；C 欄多為 DA-09 表格後註解行），或有 🟡 的 E 項（DA-12、13、21），或含 [判讀] 標籤（DA-10）；其餘 ⚪。

### 缺陷按類別與嚴重度合計（缺陷項目數，見第 3 節）

| 類別 | 🔴 | 🟠 | 🟡 | ⚪ | 合計 |
|---|---|---|---|---|---|
| A 完整性 | 0 | 0 | 0 | 0 | 0 |
| B 表格忠實度 | 0 | 0 | 5（DA-04～08） | 2（DA-16、17） | 7 |
| C 每列脈絡 | 0 | 0 | 1（DA-09） | 0 | 1 |
| D 標籤／registry | 0 | 0 | 3（DA-03、11、14） | 0 | 3 |
| E 手冊內容錯誤（處理缺口） | 1（DA-02） | 0 | 3（DA-12、13、21） | 1（DA-18） | 5 |
| F 清理 | 1（DA-01） | 0 | 1（DA-10） | 3（DA-15、19、20） | 5 |
| 合計 | 2 | 0 | 13 | 6 | 21 |

DA-04、DA-05 同時影響 C（lookup 列帶錯表頭或殘片），歸在 B 計一次。

## 3. 缺陷清單

格式：編號｜手冊:頁｜類別｜嚴重度｜證據｜建議修法（盡量在 builder 層）。

### 🔴

**DA-01｜m1-um-en p2–p24（20 頁）｜F 清理＋B｜🔴**
- 證據（md 原文，p4 開頭，表格前面的排版原文）：`05-10        Overvoltage protection     0509h       4109h        O VP alarm trigger voltage (should be set higher        63 00          C         S/D/P`；同頁清理後的表格又有一列 05-10。`clean.py`：排版原文 186 行（p6 28 行、p14 19 行、p24 19 行…）。
- 表格內數值被拆開（PDF 文字層本身就有字距空格，清理時照抄）：`4 188`（01-04 預設，p3）、`63 00`（05-10）、`60 00`（05-11）、`1 024`（07-03）、`1 00`、`3 00`、`6 00`、`8 5`×3、`7 08`×2；位址 `0 61 Ch`（06-29 EEP，p12）使 `lookup 061Ch` 在 m1-um-en 查不到（中文版查得到）。另有 `S /D/P`×28、`O VP`、`PID parameters ]`、`S ingle-ended`。
- p3 多列描述被截頭（01-02 描述以「of the HALL signal…」開頭、02-18 只剩「according to the motor settings.」，前半段在 p4 的排版原文裡）。
- 影響：這些數值與原文行進了 `index_mvp3/chunks.jsonl`（`63 00`／`1 024` 出現在 3 個 chunk）與 lookup 列。
- 同類較輕：dev-um-zh p23、m1-um-zh p20 的 02-12 預設 `8 5`（PDF 文字層也是 `8 5`，畫面為 85）。
- 修法：m1-um-en 重新清理（刪掉排版原文段、把被截斷的描述接回）；在 `corpus_v3/verify.py` 加檢查：表格外不得有 2 段以上 4 個空白的行、儲存格不得是「1–3 位數＋空白＋1–3 位數」或「大寫字母＋空白＋/」。不在 lookup builder 層硬併空白（會把 `24 V` 類合法空白也併掉）。

**DA-02｜dev-com-en p16、p17、p22｜E 處理缺口｜🔴**
- 證據：中文版已依規則修正（`docs/manual-fixes-2026-11-23.json`：dev-com-zh p16 4061h→4601h、p23 3D1Ch→3D1Dh；內部回覆表列 13、37），英文版同一處未修：
  - p22 `| 01-14<br>01-30 | … | 010Dh<br>011Dh | 3D0Dh<br>3D1Ch |`（無任何註記；PDF p22 亦印 3D1Ch）。
  - p16 `4061h[手冊疑似錯誤：PDF suspect monitor register address] | 2 | M1 Alarm No.`、p17 `4A61h[手冊疑似錯誤…] | 2 | M2 Alarm No.`（中文版已是 4601h／4A01h）。
- 影響：問「DEV M2 信號低於閥值行為的 RAM 位址」時，英文 lookup 列給 3D1Ch，中文列給 3D1Dh；`pairs.py` 顯示這是 dev-com 中英唯一的位址差異。
- 修法：套用與中文版相同依據（同份 RAM＝EEP＋3C00h；前後列 4600h/4602h、4A00h/4A02h）到 dev-com-en，三處改為修正值並留「原印 X，依 Y 修正」；把「中英同 key 位址不同」加進 `verify.py` 全語料檢查（`pairs.py` 的邏輯）。

### 🟡

**DA-03｜canopen-en/zh 第 16.2、16.3、17 章；cia402｜D 標籤｜🟡（需工程部）**
- 證據：`scope.label` 給 canopen 中英第 17 章 CIA402 共 270 個 chunk（en 136、zh 134）及第 16 章「適用：CANopen 手冊通用章（DEV、BVP、M0X、OMSX）」。手冊第 17 章開頭只有 CiA 402 標準介紹，沒有寫適用產品；DEV OD（第 9 章）、BVP OD（第 13 章）、M0X OD（第 12 章）、OMSX OD（第 14 章）都沒有 6040h；改版紀錄 p2「8.0 新增 OMSX 和 Cia402 說明」。OMS2 規格書 p2 寫「CiA301 … / CiA402 device profile」，OMJ1E／RMS1 寫 EtherCAT CiA402。
- 影響：「DEV 支援 CiA 402 嗎」「BVP 可以用 6060h 切模式嗎」，模型看到的標籤暗示四個系列都適用。
- 修法：registry 的 `canopen.product_chapters` 加上「章節 → 適用系列」的可追溯來源欄；第 16.2/16.3、17 章在工程部確認前標「CiA 402 章（適用系列待確認）」，不寫四個系列名。

**DA-04｜1400h（NET-IN）位元表兩層表頭｜bvp-com-en p11、bvp-com-zh p12、dev-com-en p11、dev-com-zh p11、lc1-com p8、ev-com-en p11、ev-um p17｜B＋C｜🟡**
- 證據：`| Register (hex) |  | Bit 15 | … | Bit 8 |` 為表頭，下面 `| 1400h | Lower | Bit 7 | … | Bit 0 |` 是第二層表頭被當資料列，再下一列 `| 1400h | Lower | NET-X7 | … |`。lc1-com p8 表頭整列是「寄存器 (hex)」重複 10 次；dev-com-zh 前兩欄重複。共 21 列 lookup 受影響。
- 現況：dd551a3 之後這些列已不印「欄名=值」（`mvp4.no_pairs()` 34 列），但 Lookup 列仍印「錯的表頭列＋資料列」，模型讀表頭仍可能把 NET-X7 對到 Bit 15。
- 修法（builder 層）：`lookup_v3.records()` 偵測「第一欄以外全是 Bit n／Upper／Lower／上位／下位」的列為子表頭，後續列的 header 改用該子表頭（Upper 段用 Bit 15–8、Lower 段用 Bit 7–0），子表頭列本身不產生 record。

**DA-05｜跨頁列殘片 36 列｜B＋C｜🟡**
- 目視確認：ev-um p50 第一列 `| 06-02<br>(0601h) |  | 直接輸入端子 X1 ~X5(XH)接點<br>的功能設置。 | 0: NC (PULSE-INTPUT)<br>1: START/STOP (FWD) … |  |  | O | O | O |`；PDF p50 沒有 06-02 列，是 p49 最後一列（06-02）的合併選項格延續到 p50（從「8: ALM-RST」開始），清理時被寫成一個名稱、預設都空白的新列。
- 分布：bvp-com-en 8、canopen-en 6、bvp-com-zh 3、canopen-zh 3、dev-um-zh 3、m1-um-zh 3、cia402 2、dev-com-en 2、m1-um-en 2、dev-com-zh 1、dev-um-en 1、ev-um 1、lc1-com 1。
- 證據：bvp-com-zh p21 `L00412 | 01-14 | 信號低於閥值行為 | 010Dh | 3D0Dh | 0: 馬達停止<br>1: 維持最低速 |  |  |  |  |`（p20 已有完整的 01-14 列，預設 0）；bvp-com-en p24 `05-15 | Overload protect | 050Eh | 410Eh | 1: Alarm |  |  |`。模型在 context 裡會同時看到完整列與「預設＝空」的殘片（第 7 節 dt-016 實例）。
- 修法（builder 層）：`lookup_v3` 對「同手冊、相鄰頁、同 key、後一列其餘格較空」的兩列合併為一筆（描述格串接、空格取前一列值、page 記為 [p, p+1]）。

**DA-06｜儲存格續頁文字被寫成段落｜bvp-com-en p28、bvp-com-zh p23、ev-com-en p15、ev-com-en p23｜B｜🟡**
- 證據：bvp-com-en p28 第一行 `5 = Asynchronous (upon receipt of TPDO1)<br>6 = …<br>15= ASYNC 1000ms` 是 p27 09-27 列描述的後半；lookup 的 09-27 列只到「1 ~ 4 = 1 to 4 SYNC signal received」。bvp-com-zh p23 `Bit0: DI_5V (輸入內部 pull-up 5V) 0 = 關閉 1 = 開啟 其他 Bit 保留` 後面還有孤立的「寄存器 (hex)」；ev-com-en p15 `bit0=X1, … 1 = ON`；ev-com-en p23 孤立「Register (hex)」。
- 修法：清理時把續頁文字接回上一列的描述格（同頁碼標記保留）；`verify.py` 加 DETACHED 檢查（`tables.py` 的 `detached()`，需排除「Response」「範例 2」這類範例標題，34 筆候選中 4 筆為真）。

**DA-07｜重複欄名，資料欄無法區分｜canopen-en p50–53（「Data」×8）、dev-um-zh p20（「生效｜生效」）、lc1-com p8｜B＋C｜🟡**
- 證據：`| ID | RTR | DLC | Data | Data | Data | Data | Data | Data | Data | Data |`（12 列 lookup）；PDF 是合併表頭「Data」下 8 個 byte 欄。
- 修法：builder 對重複欄名自動加序號（Data[0]…Data[7]、生效(1)/(2)），或清理時寫成 Byte 0–7。

**DA-08｜m1-um-en p16–17、ev-ss-en p20：值脫離標籤｜B｜🟡**
- ev-ss-en p20 開頭 `| Dimension | Value |` 下 9 列第一欄全空（`|  | 176.50 |`…），是 p19 尺寸圖的續段，寫在 fig 區塊外，沒有 C11 檢查、也沒有尺寸名稱。
- 修法：併回 p19 圖塊或標成 p20 的 fig 區塊（帶 read2 第二讀）。

**DA-09｜表格後的註解行不在 lookup 列內｜49 個表格｜C｜🟡**
- 證據：`tables.py` NOTE_AFTER（例：afs-ss-en p1 `*This model requires an MOQ.`、ev-um 15 個）。chunk 有這些註解，lookup 列沒有。
- 修法：lookup record 加 `notes` 欄（緊接表格後、以 *、※、註、Note 開頭的行），渲染時附在列後。

**DA-10｜[判讀] 推論標籤 300 處（16 份）｜F｜🟡**
- 目視發現推論錯誤：m1-um-en p7 `[判讀] mounting hole pitch | 83.0`，圖上 83.0 的尺寸線是從左耳孔中心量到右耳外緣，不是孔距；同頁 fig 區塊漏了正視圖的「CN2」「CN3」標籤。
- 證據：ev-ss-en p19 `| [判讀] overall width | 176.50 |`、dev-um-en p7 `[判讀] body depth | 118.00`。尺寸名稱是清理者推論，不是 PDF 印的字（PROJECT_CONTEXT 原則 6：metadata 不能偽造 source text）。
- 修法：把 [判讀] 內容移到 fig sidecar 的 metadata 欄；給模型的段落只放圖上印的數值與圖題，或保留但在 prompt 規則禁止引用 [判讀] 行。

**DA-11｜M0X、OMSX、OMX 系列成員 UNKNOWN｜D｜🟡（需工程部；M0X/OMSX 已在 TASKS，OMX 為本次補列）**
- OMX：見第 6 節；`omx-mit` 全部 25 列標「OMX 產品手冊」，但沒有任何文件寫 OMX 含哪些型號（唯一線索是 MIT 手冊 01-29 的「例：OMS2 為 31/4」）。
- PDF 全文搜尋結果：只有 canopen 中英 p5「支援產品系列: DEV、BVP、M0X、OMSX」、目錄與章名「12 M0X OD」「14 OMSX OD」。M0X 章 1008h 裝置名稱印 `01-M1S-K010R`（不是任何 registry 型號）；OMSX 章印 `01-OMS1C-N010RE`、`OMS1MD1`。沒有任何一處寫 M0X 是否含 M1、OMSX 是否含 OMS2／OMJ1E／RMS1。registry 目前 `M0X: []`、`OMSX: [oms1]`，與證據一致。

**DA-12｜lc1-com p32 交互參照錯｜E｜🟡（新發現，可解釋）**
- 證據：`Read Index 請參考 6.3 讀取信息格式`／`Write Index 請參考 6.4 寫入信息格式`；手冊沒有第 6 章，同名章節是 `5.3 Multi-drive 2.0 讀取信息格式`、`5.4 … 寫入信息格式`（目錄 p2 亦同）。
- 修法：依同份目錄修正為 5.3／5.4，留「原印」註記，記入 manual-fixes。

**DA-13｜bvp-com-zh p16 4061h 未註記｜E｜🟡（已在 TASKS 待工程部）**
- 證據：`| 4061h | 2 | 報警 No. | 目前作動異常保護的錯誤碼。 |`，前後列為 4600h、4602h；英文版同處已標 `[手冊不一致：4061h is out of sequence…]`，DEV 中文版同型誤印已修。
- 修法：依 2026-11-23 規則屬「可解釋」（同份前後列＋DEV 已修先例），建議修正為 4601h 並留原印註記；若操作員要等工程部，至少補上與英文版相同的註記。

**DA-14｜registry 別名無法追溯或缺漏｜D｜🟡**
- `corpus_v3/product_registry.json` bvp 別名 `BVP-F130CP`、`BVP-F190CP`、`BVPC-F130CE` 在 28 份 corpus_v3 手冊都找不到（來源寫 corpus_v2）；corpus 實際印的 `DEVC`（dev-um-en「DEVC : DEV series dual channel」）、`AFSDR-C500R□`、`AFSDR-A500R□` 不在別名內（`DEV` 別名以字邊界比對，打「DEVC」不會路由到 DEV）。
- 修法：別名只收 corpus_v3 印出的字串，每個別名附來源頁；舊別名移到 `aliases_legacy`。

**DA-21｜DEV 06-16 輸入作動邏輯預設值，使用手冊與通訊手冊不同｜E｜🟡（新發現，需工程部）**
- 證據（四份 PDF 原印，pdftotext 確認）：dev-um-en p11 `06-16 Input logic 060Fh 420Fh … 65535`、dev-um-zh `06-16 輸入作動邏輯 … 65535`；dev-com-en p27 `06-16 Input logic 060Fh 420Fh … 64767`、dev-com-zh `06-16 輸入作動邏輯 … 64767`。65535＝FFFFh；64767＝FCFFh（bit 8、9 即 X8 STO1／X9 STO2 為 0）。語料無註記，不在 TASKS 或 11-23 回覆表。
- 影響：問「DEV 06-16 預設值」會依排到哪本手冊得到不同答案。
- 修法：工程部確認前，四處加「[手冊不一致：使用手冊 65535，通訊手冊 64767]」註記；`pairs.py` 的跨手冊比對加進 `verify.py`。

### ⚪

**DA-15｜章節標題重複編號 562 處｜F｜⚪**：渲染後影響 748 個 chunk 與 2781 個 Lookup 列的段落標題行。canopen-en 160、canopen-zh 138、dev-com 各 50、ev-com-en 49、dev-um-en 35、m1-um-en 31、bvp-com 23/26。例：`## 7 7 Network management`、`#### 17.1.1 1.1 CiA 402 狀態機架構`，模型看到「8.1.3 8.1.3 General Communication Objects」。修法：清理時去掉 PDF 自動編號與標題文字中重複的那一個。

**DA-16｜表內重複表頭列 9 個表格｜B｜⚪**：bvp-com-en p20、p22，canopen-en p43，canopen-zh p90，dev-com-zh p34，ev-um p40、p49、p51、p52：表頭在表中間再出現一次（跨頁重印的表頭被併入同一張表）。lookup 不受影響（無 key），chunk 有雜訊。

**DA-17｜虛構的空欄｜bvp-com-zh p20–p24｜B｜⚪**：表頭 `| ID 號 | 名稱 | … | 描述 | 範圍 | 預設 | 生效 | 模式 |` 的「範圍」欄在 PDF p24 表頭沒有（PDF 表頭為「ID 號 名稱 寄存器(hex) EEP RAM 描述 預設 生效 模式」），md 該欄全空。

**DA-18｜範圍 key 只印起點｜dev-com-en p24「05-05 ~」、m1-um-zh p11「06-23 〜」｜E｜⚪**：PDF 本身只印起點與「~」（皆為保留區），lookup 無法展開 05-06、06-24~06-28。可依中文版／英文版補（dev-com-zh 印 05-05 ~ 05-06；m1-um-en 印 06-23 ~ 06-28）。

**DA-19｜軟體截圖 UI 文字整段轉錄｜canopen-en 21 頁、canopen-zh 20 頁、cia402 5 頁｜F｜⚪**：例 canopen-en p147 圖塊內 `File Edit View Project Build … Ctrl+C Cut Ctrl+X`。數值無誤，但成為檢索雜訊。建議圖塊只留圖題與操作步驟文字。

**DA-20｜其他小項｜F／D｜⚪**
- dev-com-zh p1 孤立字元行 `ˊ`。
- dev-com-en p16、p19 共 11 處 `錯誤! 找不到參照來源。`（已在 TASKS；可依同頁 M2 列「Refer to “A1 -Protect and alarm code”」補）。
- canopen-en p56、p76 `unsigne16`（PDF 原印，應為 unsigned16）。
- canopen-en p38、p55 版本字串 md 比 PDF 文字層長（`"M01VDU1V0200b 2023120610 "` vs PDF 儲存格裁切後 `"M01VDU1V020`），來源未驗證。
- AFS p1 型號表 U500RA 的 9.6 A／4.5 A 在 PDF 為紅字（變更標記），md 未保留。
- `spec_v3.jsonl` 21 列 `product: "DEV"`（其餘皆小寫）；目前 `reason.py` 用 casefold 或同表比較，未見失效，但應統一。
- 根目錄 `product_registry.json`（只有 PJI57/78/106 三項）仍被 `replies.py`、`answer_check.py` 讀取；live 用的是 `corpus_v3/product_registry.json`。

## 4. 每列脈絡（第 3 項）

- lookup 5281 列：每列都有 `doc_id`、`page`、`section`（空 section 0 列）、表頭（`header`），`product` 為手冊層級；系列標籤在渲染時由 `scope.label` 依頁面 chunk 推得（canopen 列帶「X 系列｜第 N 章」）。
- 多層表頭：大部分已在清理時攤平成「Register (hex) / EEP」「控制模式 / 速度」，lookup 拿到的是完整欄名；未攤平的就是 DA-04（21 列）與 DA-07（重複欄名）。
- 表頭有缺陷的列：空欄名 17 列、重複欄名 21 列（reviewer 報 17／25；重複欄名 21 與 25 的差異未解釋），1400h 子表頭 21 列。
- 續行列（`cont`）12 列；跨頁殘片 36 列（DA-05）。
- 333 列的最近標題在 2 頁以前（長參數表跨頁），section 仍正確，不算缺陷。

## 5. 手冊內容錯誤彙整（第 5 項）

### 5.1 已處理（語料已改，留「原印」註記）
`docs/manual-fixes-2026-11-23.json` 54 筆（含操作員 2026-11-23 判定 R1–R4）。`tokens.py` 確認：PDF→md 少掉的值與 md→PDF 多出的值中，凡在這 54 筆內的都已解釋。語料內現有註記：`[原印` 48、`[手冊疑似錯誤` 87、`[手冊不一致` 47、`[中英版不一致` 163。

### 5.2 本次新發現
| 編號 | 位置 | 內容 | 分類 |
|---|---|---|---|
| N1 | dev-com-en p22 | 01-30 RAM 印 3D1Ch（中文版已依 RAM＝EEP＋3C00h 修為 3D1Dh），英文版無註記 | 可解釋 → 修正（DA-02） |
| N2 | dev-com-en p16、p17 | M1／M2 Alarm No. 4061h／4A61h（中文版已修 4601h／4A01h），英文版只標疑似錯誤 | 可解釋 → 修正（DA-02） |
| N3 | lc1-com p32 | 「請參考 6.3／6.4」應為 5.3／5.4 | 可解釋（同份目錄）（DA-12） |
| N4 | canopen-en p38、p56、p76 | `unsigne16` | 可解釋（錯字） |
| N5 | dev-com-en p24、m1-um-zh p11 | 保留區範圍只印起點 | 可解釋（另一語言版） |
| N7 | dev-um-zh/en p11 vs dev-com-zh/en p27 | 06-16 輸入作動邏輯預設：使用手冊 65535（FFFFh），通訊手冊 64767（FCFFh，bit 8/9＝STO1/STO2 為 0）；中英兩版各自一致，四份 PDF 原印如此，語料無註記、不在任何清單 | 不明 → 工程部（DA-21） |
| N6 | m1-um-en p4 | 「when using a 24 V 10 0W motor」 | 文字層字距，畫面為 100W；屬轉檔問題，非手冊錯誤 |

跨手冊比對（`pairs.py`）：dev-um-zh vs dev-com-zh 10 列位址不同，都是格式差異（使用手冊只列 M1 位址，通訊手冊 M1＋M2 合列），不是錯誤；唯一的值差異是 N7。`spec_v3` 同型號同欄位跨手冊只有 EV K045CQ 電壓／功率（已知，回覆表列 30）。

### 5.3 已知、尚未在語料處理（TASKS 與 2026-11-23 內部回覆表）
| 位置 | 內容 | 分類 |
|---|---|---|
| bvp-com-zh p16 | 報警 No. 4061h 應為 4601h | 可解釋（DA-13） |
| lc1-com p14 | 04-09~04-12 描述寫成加速 | 可解釋（同表位址規則；TASKS 列為待工程部） |
| ev-um p20 | 「3F0Fhh」 | 可解釋（錯字） |
| dev-com-en p16、p19 | 11 處「錯誤! 找不到參照來源。」 | 可解釋（同頁 M2 列的參照文字） |
| oms2-ss p6 | J3／J4 名稱重複 | 不明 → 工程部 |
| dev-ss p4 | SW2 ID 表 C/D 版相反、未說明如何辨識版本 | 不明 → 工程部 |
| canopen 中英 PDO 章 | Inhibit time 0.1 µs／0.1 ms 在 DEV／BVP 與 M0X／OMSX 間對調 | 不明 → 工程部 |
| canopen 17.11 TwinCAT 範例 | 鮑率參數 09-22 vs DEV 通訊手冊 09-20；範例未寫適用產品（01-11／09-32 預設值） | 不明 → 工程部 |
| lc1-com／lc1-ss | RS485 鮑率 09-20 可設 230400 vs 規格書 115200；09-22～09-32 保留 vs §5.4 使用 09-26 | 不明 → 工程部 |
| dev-com／dev-ss | 站號 09-19 vs SW2 撥碼（依版本）；09-27 推算 TPDO3／4 應 01h vs 表列 FEh | 不明 → 工程部 |
| ev-com-en p19／p23 | NET-X0~X7 說明一處為輸出、一處為輸入（回覆表列 17） | 不明 → 工程部（已標註） |
| ev-com-en p21 | 08-09 位址 0308h 與 Speed No.0~7 重疊（列 18） | 不明 → 工程部（已標註） |
| ev-ss-en p1 | K045CQ 英文 12 VDC／200 W vs 中文 24 VDC／350 W（列 30） | 不明 → 工程部（已標註） |
| ev-um／ev-com-en | slave ID SW1 vs 預設 17(11h) | 不明 → 工程部 |
| dev-ss／dev-um | 回生電阻功率、電源下限 20 vs 24 V、DEV M1 減速／緩加速位址（列 23、29、31、35） | 操作員 2026-11-23 已判定（R1、R3、R4）；仍標註待工程部確認 |
| canopen-en p130 | 609Ah 功能欄 Deceleration（列 9） | 操作員已判定 R2 |
| rms1-cal p3 | 範圍 -255~255 vs 截圖 ±256（列 3） | 操作員已判定（用內文） |
| oms2-ss | 型號代碼與通訊對應；AFS U500RA 回生放電 | 不明 → 工程部 |

## 6. 標籤與 UNKNOWN（第 4 項）

- canopen 章節 → 系列：9–11 DEV、12 M0X、13 BVP、14 OMSX，與 PDF 目錄一致（中英相同）。
- OMX：`omx-mit` 每頁印「Model: OMX Series」，registry `omx` 別名只有 OMX／OMX Series／MIT Mode；全部 PDF 中唯一的成員線索是 MIT 手冊 01-29 減速比的「例：OMS2 為 31/4」，以及 RMS1 校正手法使用「OMX_Calibration」。OMS1／OMS2／OMJ1E／RMS1 規格書都沒有提到 MIT 或 OMX。→ OMX 包含哪些型號是 UNKNOWN（問「BVP 可以用 MIT 模式嗎」時，標籤「OMX 產品手冊」無法回答）。
- UNKNOWN：OMX 系列成員；M0X 型號成員；OMSX 是否含 OMS2／OMJ1E／RMS1；第 16.2/16.3、17 章（CiA 402）適用系列；dev 型號全名（只印 `DEV□-F050CE`、`DEVC`）。
- `spec_v3.jsonl`：303 列（universe 29、spec 274）；universe 型號全部在 registry 別名內；引文不在該頁的 4 列（dev-um 中英 24~70VDC、m1-ss 0~40 ℃）是因為引文取修正後的值、src 該處帶「原印」註記，不是錯誤。

## 7. 模型實際看到的內容（第 7 項，協調者追加）

方法：`eval/data_audit/context.py`。取 mvp3_dev 10 題、dev_proto 10 題、dev_table 12 題（都只取 expected_gate＝PASS，等距抽樣），走 `demo/server.py` fact 路線的段落組裝（rule route → search_route → `scope.in_scope` 切 10 → own_manual_first → `mvp4.widen` → `mvp4.exact` → `mvp4.passage` → `mvp4.messages`／`mvp4.block`）。**排序是代理**：只用 BM25 lane，不是 GPU 的 T48 融合＋reranker，所以「哪些段落進來」只供參考；「每個段落怎麼呈現」是 live 程式碼。沒點名產品的題目，live 會走 `infer_scope`，本代理沒有重現。

| 項目 | 數字 |
|---|---|
| 題數 | 32（6 題沒有點名產品，代理不建 context） |
| 段落 | 277（chunk 266、Lookup 列 11） |
| gold 頁在 context 中 | 24／32（沒進來的 8 題：6 題無路由、dp-013、dp-019，屬排序代理問題，不是資料問題） |
| chunk 段落有適用標籤 | 266／266 |
| chunk 段落沒有章節標題 | 5（都是手冊封面／前言 chunk） |
| Lookup 列有手冊、章節、頁碼、適用標籤、完整表頭 | 11／11 |
| Lookup 列空欄名／重複欄名／子表頭當資料／欄數不符 | 0／0／0／0 |
| context 內重複段落 | 0 |
| 全語料 chunk 中「沒有表頭的表格片段」 | 0／1874 |

全體渲染（不靠排序，`context.py` 的 `population()`：對全部 lookup 列與 chunk 呼叫 `mvp4.passage`／`mvp4.block`，就是模型看到的格式）：

| 項目 | Lookup 列（5226，不含 55 筆 section 紀錄） | chunk（1874） |
|---|---|---|
| 沒有適用標籤 | 0 | 0 |
| 標籤寫「全部系列」 | 0 | 0 |
| 標籤含「待確認」 | 178（全是 M0X 章） | 17 |
| 沒有章節標題 | 0 | 27 |
| 章節標題重複編號 | 2781 | 748 |
| 空欄名／重複欄名 | 17／21 | — |
| 「欄名=值」被抑制（no_pairs） | 34 | — |
| 「欄名=值」行含 `<br>` | 1875 | — |
| 表格片段沒有表頭 | — | 0 |

標籤分布（Lookup）：通用章 1208、DEV 產品手冊 781、BVP 產品手冊 543、DEV 系列 537、BVP 系列 527、EV 482、OMSX 系列 468、LC1 202、M0X 系列（對應型號待確認）178、M1 146、CiA 402 協定手冊 117、OMX 25、AFS 7、RMS1 5。

實例觀察（`--dump` 輸出，未進 repo）：
- dt-016「BVP 停止時保持力(01-15) 的 RAM 位址」：答案格 3D0Eh 同時出現在英文 Lookup 列與中文 chunk；同一個中文 chunk 也帶著 p21 的 01-14 殘片列（預設、生效、模式全空，表頭多一個 PDF 沒有的「範圍」欄）→ DA-05、DA-17。
- dt-007「BVP 1010h store parameters sub-index 00h」：前兩個段落是 canopen 第 8 章通用表（`1010h | VAR | Store parameters`，沒有值），BVP 第 13 章的 `04h` 在第 3 段；標籤正確區分「通用章」與「BVP 系列」。
- 段落標題行把重複的章節編號帶給模型：`[1] DEXMART CANopen Communication Manual / 8.1.3 8.1.3 General Communication Objects` → DA-15。
- 「欄名=值」行保留 `<br>`：`Description=Position keeping setting…<br>0: Free…`（⚪，模型讀得懂，但增加雜訊）。
- 單位與註記：參數表的單位多寫在描述格內（`(單位: 0.01V / 2Hz / 0.1%)`），有帶到；表格後的註解行不在 Lookup 列（DA-09）。

## 8. 建議修正順序

依「嚴重度 × 受影響列數」，且優先 builder 層的通用修法：

1. **DA-02 dev-com-en 三處中英同步修正**（3 個位址，最小改動，直接消除一個錯值）＋ `verify.py` 加「中英同 key 位址不同」檢查（`pairs.py` 邏輯），避免再發生。
2. **DA-01 m1-um-en 重新清理**（刪排版原文、接回截斷描述、併回被拆開的數值）＋ `verify.py` 加 RAW_LAYOUT／SPLIT_NUM 檢查；之後重切 `index_mvp3` 的 m1-um-en chunk、重建 lookup。
3. **DA-05 跨頁殘片合併**（lookup_v3 builder，一次修 36 列，13 份手冊）。
4. **DA-04 子表頭解析**（lookup_v3 builder，21 列，7 份手冊）＋ **DA-07 重複欄名加序號**（builder）。
5. **DA-06 續頁文字接回**（4 處清理）＋ **DA-08 ev-ss-en p20 尺寸續段**。
6. **DA-03 CiA 402 章標籤**改為「適用系列待確認」（scope.label，等工程部）；同時把 DA-11、DA-03 的問題併入給工程部的一張表。
7. **DA-12、DA-13、5.3 可解釋項**寫入 manual-fixes 並套用；**DA-21** 先加「手冊不一致」註記。
8. **DA-09 註解行進 lookup**、**DA-10 [判讀] 移出正文**。
9. ⚪ 項（DA-15 章節編號、DA-16、DA-17、DA-19、DA-20）在下一次全語料重建時一起處理。

每一步後重跑：`python3 corpus_v3/verify.py`、`python3 corpus_v3/build.py`、`python3 lookup_v3.py --build`、本目錄的 `tables.py`／`clean.py`／`pairs.py`，數字應下降到 0（DA-03、DA-11 除外）。

## 9. 需要工程部（或操作員）決定的項目

1. M0X 包含哪些型號（M1？）；OMSX 是否含 OMS2、OMJ1E、RMS1；OMX（MIT 模式）包含哪些型號（DA-11）。
2. CiA 402（canopen 第 16.2/16.3、17 章）適用哪些系列（DA-03）。
3. 第 5.3 節「不明 → 工程部」的 13 項，以及新發現 N7（DEV 06-16 預設 65535 vs 64767）。
4. 操作員決定：DA-13（bvp-com-zh 4061h）依 11-23 規則直接修正，或等工程部。

## 10. 未驗證

- 圖片頁（canopen 中英 41 頁、cia402 5 頁、其他 10 頁）只目視了 6 頁（cia402 p17、p22、m1-um-en p7、dev-ss p5、ev-ss-en p19、canopen-en p147），數值全對；其餘圖片頁靠既有 read2 第二讀把關。
- 目視表格 74 個集中在規格書與 ev-um（自動比對覆蓋不到的手冊）；通訊／使用手冊靠 `align.py` 自動比對（每份 12～100 個表格）。
- 欄位對齊：識別碼列 2470 列完全一致；1620 列「不一致」抽看各手冊樣本都屬配對假象（同位址多個子列、sub-index 00h／01~04h、合併格回傳 None）或已記錄修正，未逐列人工確認；規格書多為無邊框表，pdfplumber 多數配不到，只目視了 2 頁。
- 第 7 項的段落排序是 BM25 代理，不是 GPU 實際排序。
- 未查 `index_mvp3` 的 embeddings／rerank 與 chunk 是否同版（chunk 的 source_sha256 與 built md 一致，已查）。

## 重跑

```
DEXRAG_MVP=3 python3 eval/data_audit/stale.py > stale.json
<pv>/bin/python eval/data_audit/tokens.py > tok.json        # pdfplumber，約 4 分鐘
<pv>/bin/python eval/data_audit/tokens.py --refilter tok.json > tok_refilter.json   # pdftotext 前後頁複核
<pv>/bin/python eval/data_audit/tablecount.py > tablecount.json   # 每頁表格數 pdfplumber vs md vs docling
DEXRAG_MVP=3 python3 eval/data_audit/tables.py > tables.json
python3 eval/data_audit/clean.py > clean.json
DEXRAG_MVP=3 python3 eval/data_audit/pairs.py > pairs.json
<pv>/bin/python eval/data_audit/align.py [--all-rows doc ...] > align.json
DEXRAG_MVP=3 python3 eval/data_audit/context.py [--dump DIR] > context.json
DEXRAG_MVP=3 python3 eval/data_audit/summary.py tables.json clean.json align_all.json align_ss.json   # 第 2 節總表
```
