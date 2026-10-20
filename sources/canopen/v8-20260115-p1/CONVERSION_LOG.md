# Conversion log: canopen / v8-20260115-p1

PDF: DEXMART CANopen 說明-v8-20260115.pdf (sha256 754a173ff491b8ca9ec3c1c66f73fb20258f8b8fcf2050fdbb2ab34cc6d2e514)
Converter: docling 2.140.0 via pipeline.py convert
QC report: QC_REPORT.md

Approved: 2026-10-20 Ben (operator spot-checked 12 items against the PDF; line written by claude_2 at the operator's instruction; agent review against PDF + main-session check done 2026-10-20)

## 產生方式（2026-10-20，P1 第 8、10 項）

1. `pipeline.py convert --sections '^## (\d+|17\.\d+) '`：依 docling 每頁輸出切章，第 1–16 章與 17、17.1–17.12 各一檔，檔頭頁碼來自 docling 的頁面資訊（舊版 17-00 標示 p104-173，新版 17 只含 p104）。
2. 刪除 `00-front-matter.md`（PDF p1–6 的封面與目錄）：舊版本來就不收錄；目錄列會在檢索時造成雜訊。p6 同時是第 1 章的起始頁，第 1 章內容在 `01-1-rev-history.md`，未遺失。
3. 承接 conv2 修正：每章做 3-way merge（ours = `v8-20260115-conv2`，base = `v8-20260115`，theirs = 新 docling 輸出）。舊 base 由 dexmart-can `build_reference.py` 的 `clean_markdown` 產生，因此新輸出在合併前做相同正規化：刪除頁首 `## DEXMART CANopen 說明`、`<!-- image -->` 改寫為 `[圖]`（兩者 ingest 都會丟棄，不影響內容）。
4. 衝突解決、與 conv2 的差異核對、QC 剩餘項目，分章記錄於：
   - `CONVERSION_LOG-ch01-09.md`
   - `CONVERSION_LOG-ch10-16.md`
   - `CONVERSION_LOG-ch17.md`

## 主 session 統一處理（2026-10-20）

三個分章 agent 對「只差空白」的處理不一致（第 10–16 章依規則改回 conv2，第 1–9、17 章保留 docling 新空白）。依「兩者都符合 PDF 時保留 conv2 文字」規則，以程式統一：conv2 與 p1 的差異段落若行數相同、去掉所有空白後完全相同，就改回 conv2 文字（行的合併或拆分屬內容判斷，不動）。共 288 行，分布在 03–09、15、18–28；內容（去空白後）不變，只影響 benchmark evidence 字串對得上 conv2。腳本：同一 session scratchpad `p1/respace.py`。

## 修正紀錄

見上列分章紀錄。

## PDF 原文疑點（未修改）

見分章紀錄與 `docs/pdf-issues-for-engineering.md`。
