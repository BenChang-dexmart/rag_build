# Conversion log: mit / v7-20260611-p1

PDF: OMX MIT Mode-v7-20260611.pdf (sha256 b03cc69f6b1aae5cd40c9963b0e97706af8381b144d8b8b154d7a91cfcf4f039)
Converter: docling 2.140.0 via pipeline.py convert
QC report: QC_REPORT.md

Approved: 2026-10-20 Ben (operator spot-checked 12 items against the PDF; line written by claude_2 at the operator's instruction; agent review against PDF + main-session check done 2026-10-20)

## 產生方式與說明

- 日期：2026-10-20
- 依據：操作員決定 20、26 與 P1 第 10 項；以原始 PDF「OMX MIT Mode-v7-20260611.pdf」為準。只修正 Markdown 轉檔錯誤；PDF 本身的錯誤不修改。
- 方法：`pipeline.py convert` 以 docling 2.140.0 重新轉檔（原始輸出在 `raw/`，未修改），再做 3-way merge 承接 conv2 修正：`git merge-file --diff3`，ours = `sources/mit/v7-20260611-conv2/mit-v7.md`，base = `sources/mit/v7-20260611/mit-v7.md`，theirs = 新 docling 輸出。合併前新輸出做與舊 base 相同的正規化：刪除頁首 `## OMX MIT Mode`、`<!-- image -->` 改寫為 `[圖]`。
- 涵蓋檔案：`00-whole-document.md`（PDF p1–11）。
- 行號指的是修改後檔案的行號。
- 「修改前」「修改後」欄裡的 `¦` 代表表格的欄位分隔符號 `|`，寫成 `¦` 是為了不破壞本表格式；實際檔案中仍是 `|`。

## 修正紀錄

衝突 1–9：docling 新輸出與舊 base 的差異全部只是空白或標點前後的空格，另外衝突 8 把控制律程式碼區塊拆成兩塊（較差）；conv2 側則是已對 PDF 驗證的換行／結構修正。因此 9 個衝突全部保留 conv2 側原文。

| # | 檔案 | 新行號 | 修改前 | 修改後 | PDF 頁 | 原因 |
|---|---|---|---|---|---|---|
| 1 | 00-whole-document.md | 64-78 | 衝突：conv2（§1.4 程式碼區塊逐行，含重複 3 次的「注」）／docling-new（壓成一行，`Node ID設定` 少空格） | 保留 conv2 側 | 4 | 衝突解決；conv2 是 conv2 紀錄第 1 項的修正，換行與空格符合 PDF |
| 2 | 00-whole-document.md | 96-105 | 衝突：conv2（Byte[0]～Byte[7] 每行一個）／docling-new（擠成一行） | 保留 conv2 側 | 5 | 衝突解決；conv2 第 2 項 |
| 3 | 00-whole-document.md | 109-114 | 衝突：conv2（float_to_uint 4 行）／docling-new（一行，只修了 `float_to_uint( float` 的空格） | 保留 conv2 側 | 5 | 衝突解決；conv2 第 3 項（已含該空格修正） |
| 4 | 00-whole-document.md | 120-128 | 衝突：conv2（範例 1 共 7 行）／docling-new（一行） | 保留 conv2 側 | 5 | 衝突解決；conv2 第 4 項 |
| 5 | 00-whole-document.md | 136-144 | 衝突：conv2（範例 2 共 7 行，Data 照 PDF）／docling-new（一行） | 保留 conv2 側 | 6 | 衝突解決；conv2 第 5 項（Data 錯誤屬 PDF 原文，見疑點 1） |
| 6 | 00-whole-document.md | 157 | 衝突：conv2 `電機回傳狀態， CAN ID = 0x10 + motor\_id ：`（內文）／docling-new `## 電機回傳狀態，CAN ID = 0x10 + motor\_id：`（標題） | 保留 conv2 側 | 7 | 衝突解決；conv2 第 7 項：PDF 是內文，不是標題 |
| 7 | 00-whole-document.md | 172-177 | 衝突：conv2（uint_to_float 4 行）／docling-new（一行，已修 `(float)x`） | 保留 conv2 側 | 7 | 衝突解決；conv2 第 9 項（已含 `(float)x`） |
| 8 | 00-whole-document.md | 215-227 | 衝突：conv2（控制律公式與「其中」各項逐行縮排）／docling-new（公式在第一個程式碼區塊，`+ τ_ff 其中：…` 被拆到第二個程式碼區塊並壓成一行） | 保留 conv2 側 | 9 | 衝突解決；conv2 第 11 項，docling-new 結構錯誤 |
| 9 | 00-whole-document.md | 259-269 | 衝突：conv2（01-29、01-30 分成兩列，合併儲存格內容重複）／docling-new（兩個參數仍併在同一列 `31 4`，只改空格） | 保留 conv2 側 | 11 | 衝突解決；conv2 第 14 項，依決定 26 |
| 10 | 00-whole-document.md | 181-196 | §3.2 錯誤碼表 docling-new 版：`啟動失敗( UVW斷路 )`、`EEP異常`、`Encoder異常`、`參數05-30設定`、`參數05-30 0 :`、`原版MIT Mode定義`、`Mos過溫` | 恢復 conv2 版（舊 base 同）：`UVW 斷路`、`EEP 異常`、`Encoder 異常`、`參數 05-30 設定`、`參數 05-30 0 :`、`原版 MIT Mode 定義`、`Mos 過溫` | 7 | docling 新輸出刪掉英數與中文之間的空格，PDF 文字層有空格；conv2 符合 PDF（`05-30` 這類代號緊貼中文也不利檢索斷詞） |
| 11 | 00-whole-document.md | 118、134、146 | `## 範例1：…`、`## 範例2：…`、`## 範例3：…`（docling-new；conv2 為 `## 範例 1 ：純速度控制（ vel=…` 這種多空格寫法） | `## 範例 1：純速度控制（vel=5 rad/s, kd=1）`、`## 範例 2：…`、`## 範例 3：…` | 5-6 | PDF 文字層是「範例 1：」；docling 少了數字前空格，conv2 多了冒號前與括號內空格，改為與 PDF 一致 |

### 接受的 docling 新文字（非衝突、未逐行列表）

與 conv2 相比，其餘差異都是 docling-new 被 merge 直接採用、經核對 PDF 後接受的：

- 全形括號內側、冒號前的空格刪除，例如目錄與 §1.1–1.4、§2.2、§3.2 標題 `（ Enter Motor Mode ）` → `（Enter Motor Mode）`、`## 1.1  1.` → `## 1.1 1.`、`Data   :` → `Data :`：只差空白，PDF 文字層為 `（Enter Motor Mode）`。
- `## 內 容` → `## 內容`：PDF 文字層為「內容」。
- 頁首殘留 `Model: [Subject]`、`[圖]`、`Rev: 7` 的位置與分行改變（舊版拆成 `Model:` 與 `[Subject]` 兩行）；屬頁首雜訊，conv2 紀錄已列為刻意未處理。

## 承接 conv2 修正

conv2 `CONVERSION_LOG.md` 第 1–14 項全部存在於 p1：第 1、2、3、4、5、7、9、11、14 項經衝突解決保留 conv2 側（上表 1–9）；第 6、8、10、12、13 項的位置 docling 新輸出與舊 base 相同，merge 直接帶入（範例 3 第 150 行附近、回傳幀 Byte 第 160–167 行、第 213 行「電機內部的控制計算：」、第 229 行「這個公式讓…」、第 245–251 行多電機規則）。沒有未承接的 conv2 修正。

conv2「刻意未修改」各項（範例小標題保留 `##`、封面標題未補、頁首殘留與目錄格式）維持不變。

## QC 剩餘項目

`python3 qc.py "tech file/OMX MIT Mode-v7-20260611.pdf" sources/mit/v7-20260611-p1/00-whole-document.md`（修改後）：

| 檢查 | 項目 | 判斷 |
|---|---|---|
| 1 | 無 | — |
| 2 | 無 | — |
| 3 | `圖` | 誤報：來自正規化產生的 `[圖]` 圖片占位符（ingest 會丟棄），不是 PDF 內文 |
| 6 | 第 265 行 `03-05: M1: 數位 Duty 第 0 段 ¦ 100 ¦ …` 欄位順序與 PDF 不同：`100` | 誤報：PDF p11 參數名稱折成兩行（「03-05: M1: 數位 100 單位: 0.1%」／「Duty 第 0 段」），「Duty 第 0 段」在 PDF 上位於 `100` 的下一行，檢查程式因而判定順序顛倒。逐欄對 PDF：參數、預設值 100、描述、備註皆正確 |

第 4 節表格頁 p2、p4–p9、p11 已人工逐列對過（目錄、§2.1 物理量範圍、§3.2 錯誤碼兩段、§4 模式表、§6 參數表），未發現欄位錯位；第 5 節無。

## PDF 原文疑點（未修改）

| PDF 頁 | 原文 | 疑點 |
|---|---|---|
| 6 | 範例 2 `Data: 92 25 80 03 33 66 68 00` | 依同框 uint 值（pos 0xA026、vel 0x7FF、kp 0x333、kd 0x666、tau 0x7FF）照 §2.2 位元排列應為 `A0 26 7F F3 33 66 67 FF`（conv2 疑點 E1，未變） |
| 4 | 「注: Node ID 設定超過 0x6F, 效果 = 1」 | PDF 重複 3 次，照原樣保留 |
| 11 | 「05-30: MIT Mode Protecttion」 | 拼字錯誤，照原樣保留 |

## 主 session 統一處理（2026-10-20）

MIT 先前保留了 docling 的新空白。依「兩者都符合 PDF 時保留 conv2 文字」規則，以程式統一：conv2 與 p1 的差異段落若行數相同、去掉所有空白後完全相同，就改回 conv2 文字（行的合併或拆分屬內容判斷，不動）。共 17 行；內容（去空白後）不變，只影響 benchmark evidence 字串對得上 conv2。腳本：同一 session scratchpad `p1/respace.py`。
