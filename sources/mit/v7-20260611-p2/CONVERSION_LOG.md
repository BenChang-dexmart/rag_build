# Conversion log: mit / v7-20260611-p2

PDF: OMX MIT Mode-v7-20260611.pdf (sha256 b03cc69f6b1aae5cd40c9963b0e97706af8381b144d8b8b154d7a91cfcf4f039)
Converter: docling 2.140.0 via pipeline.py convert (inherited from v7-20260611-p1; `raw/` is a copy of the -p1 docling output, except `raw/entry.json`, the pipeline-written corpus entry, updated to this version)
QC report: QC_REPORT.md

Approved: 2026-10-21 Ben (operator spot-checked 1 item against the PDF: MIT p7; line written by claude_2 at the operator's instruction; rag-reviewer passed 2026-10-21)

## 產生方式（2026-10-21）

複製 `v7-20260611-p1`（操作員 2026-10-20 核准），只做下列修正；其餘內容與 -p1 相同。-p1 的紀錄保留在本目錄 `CONVERSION_LOG-p1.md`（標題仍寫 -p1，內容適用本版未修改的部分）。操作員 2026-10-21 決定以新版本修正獨立稽核找到的轉檔錯誤（MILESTONES P1 第 40 項）。

## 修正紀錄

| # | 檔案 | 新行號 | 修改前 | 修改後 | PDF 頁 | 原因 |
|---|---|---|---|---|---|---|
| p2-1 | 00-whole-document.md | 118 | `## 範例 1 ：純速度控制（ vel=5 rad/s, kd=1 ）` | `## 範例 1：純速度控制（vel=5 rad/s, kd=1）` | 5 | -p1 紀錄第 11 項寫明已改成 PDF 文字層寫法，但實際未套用；PDF 文字層為「範例 1：純速度控制（vel=5 rad/s, kd=1）」 |
| p2-2 | 00-whole-document.md | 146 | `## 範例 3 ：純力矩控制（ tau=2 Nm ）` | `## 範例 3：純力矩控制（tau=2 Nm）` | 6 | 同上，PDF 文字層為「範例 3：純力矩控制（tau=2 Nm）」 |
| p2-3 | 00-whole-document.md | 192–196 | `¦ 0x9 ¦ 低電壓 ¦ ¦` …`¦ 0xD ¦ 通訊逾時 ¦ ¦`（備註欄空白） | `¦ 0x9 ¦ 低電壓 ¦ 原版 MIT Mode 定義 ¦`、`¦ 0xA ¦ 過電流 ¦ 原版 MIT Mode 定義 ¦`、`¦ 0xB ¦ Mos 過溫 ¦ 原版 MIT Mode 定義 ¦`、`¦ 0xC ¦ 馬達過溫 ¦ 原版 MIT Mode 定義 ¦`、`¦ 0xD ¦ 通訊逾時 ¦ 原版 MIT Mode 定義 ¦` | 7 | 合併儲存格（決定 26）：渲染 PDF 第 7 頁確認備註欄「原版 MIT Mode 定義」是 0x8–0xD 的合併格，Markdown 只放在 0x8 |

## QC 報告核對（2026-10-21，claude_2）

- 第 6 節比 -p1 多 4 筆（第 192、193、195、196 行 `列內容散在不同行`）：是 p2-3 依決定 26 重複的「原版 MIT Mode 定義」在 PDF 只出現一次（0x8 那一行），檢查 6 把 0x9–0xD 列對到該行而誤報；PDF 第 7 頁已渲染確認合併格範圍是 0x8–0xD。
- 第 7、8、10 節 0 筆。第 9 節 10 筆字間空格依 P1 第 40 項留給第 3 步 cleaning。
