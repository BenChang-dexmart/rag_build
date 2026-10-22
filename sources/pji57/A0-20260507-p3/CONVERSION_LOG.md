# Conversion log: pji57 / A0-20260507-p3

PDF: PJI57-T5R10N-DE-NB-EC-A0_20260507.pdf (sha256 8194166c3de62a409fdf8d5e944381df38c9cd524a0101497f33c2f3fab2352a)
Converter: docling 2.140.0 via pipeline.py convert (inherited from A0-20260507-p1; `raw/` is inherited unchanged except `raw/entry.json`, the pipeline-written corpus entry, updated to this version)
QC report: QC_REPORT.md

Approved: 2026-10-22 Ben (operator spot-checked 1 item against the PDF: PJI57 p4; line written by claude_2 at the operator's instruction; rag-reviewer 有條件通過 2026-10-22, condition resolved per MILESTONES P1 item 43)

## 產生方式（2026-10-22）

複製 `A0-20260507-p2`，只做下列「修正紀錄」中的修正；其餘內容與 A0-20260507-p2 相同；`raw/entry.json` 只改 `version` 與 `markdown` 路徑（MILESTONES P1 item 42：獨立稽核 `reviews/2026-10-22-P1-parsing-audit.md` 後，操作員決定「3 個 🟡＋轉檔類 🟢」，轉檔類 🟢 含缺漏的標題）。A0-20260507-p2 的修正紀錄見本目錄沿用的 `CONVERSION_LOG-p2.md`，更早的見 `CONVERSION_LOG-p1.md`（標題仍寫舊版本，內容適用本版未修改的部分）。每項修正都對照 PDF 原頁（含渲染頁面）確認後才修改；PDF 本身的內容不修正。標題的寫法、位置與 PJI78／PJI106 的同類標題一致（`##`，緊接在內容之前）；頁首的執行標題（`## OMJ1 - Joint Motor Servo Drive`）不在本版處理，由 step 3 依決定 36(4)／39 移除，所以新標題都放在它們各自內容的正前方，移除後內容仍在自己的標題之下。

## 修正紀錄

| # | 檔案 | 新行號 | 修改前 | 修改後 | PDF 頁 | 原因 |
|---|---|---|---|---|---|---|
| p3-1 | pji57.md | 181 | 第 4 頁環境規格表（Operating／Storage Environment、連接器料號）緊接在頁首執行標題 `## OMJ1 - Joint Motor Servo Drive` 之後，沒有 `General Specifications` 標題 | `## General Specifications`，位於頁首標題之後、表格之前 | 4 | 標題遺失：PDF 第 4 頁表格正上方有粗體標題 `General Specifications`（100 dpi 渲染確認；文字層 `pdftotext` 也有；目錄第 2 頁也列 `General Specifications`）。docling 未輸出，表格因此沒有自己的標題，只在頁首執行標題之下。比照 PJI78 -p2 的 `## General Specifications` |
| p3-2 | pji57.md | 212 | `## Power` 之後的圖與 `IO Pin／Function` 腳位表（9 個腳位）都在 `## Power` 之下，沒有 `IO` 標題 | `## IO`，位於 `GND` 標籤之後、腳位表之前 | 4（表的第 4–9 列在第 5 頁） | 標題遺失：PDF 第 4 頁 Power 圖下方、腳位表上方有粗體標題 `IO`（渲染確認；文字層為 `IO`）。表格因此被當成 Power 的內容。PDF 的標題只寫 `IO`，沒有接頭編號（PJI78 的 `IO - J2`、PJI106 的 `IO - J3` 有編號，PJI57 的 PDF 沒有，不補）。比照 PJI78 -p2 的 `## IO - J2` |
| p3-3 | pji57.md | 121 | 目錄表（`Product Summary … 1` 等 7 列）沒有標題，與圖框、規格表的內容同在文件開頭的前言區塊 | `內容`（普通一行，不是標題），位於目錄表之前 | 2 | 操作員 2026-10-22 決定不作為標題（rag-reviewer P1 item 42 🟡：目錄列由 ingest 清除後，`## 內容` 一節只剩分隔線，成為空 chunk；P1 決定 8 目錄不收錄；PJI78 無此標題）。原紀錄：標題遺失：PDF 第 2 頁目錄上方有標題 `內容`（淺藍色字，Word 的目錄標題樣式；渲染確認，文字層也有）。docling 未輸出。這是目錄的標題，不是文件內容的章節；依「PDF 有的標題 Markdown 要有」處理，由審核人決定是否保留（見 QC_DISPOSITION.md） |

## 已核對、未修改

PDF 各頁的標題與 Markdown `##` 行逐頁對照（渲染第 2–6 頁確認）：

- 第 2 頁：`內容`（目錄標題，依操作員 2026-10-22 決定保留為普通一行，p3-3）、`Product Summary`（已有）。
- 第 3 頁：`Technical Data`、`Power Specifications`、`Control Specifications`、`Communication Specifications`（已有）。
- 第 4 頁：`General Specifications`（補，p3-1）、`Interface`、`Power`（已有）、`IO`（補，p3-2）。
- 第 5 頁：`UART`、`MBRAKE`（已有）。第 6 頁：`EtherCAT IN / OUT`、`Wiring Diagrams`（已有）。
- 頁首執行標題 `## OMJ1 - Joint Motor Servo Drive`（第 140、175、179、240、253 行，PDF 第 2–6 頁每頁頁首各印一次，不是章節標題）：不在本版處理，留待 step 3（決定 36(4)／39）移除。
- 第 1 頁圖框沒有章節標題；沒有任何 `##` 行是 PDF 沒有的標題。
- 頁尾機密聲明被拆成兩個清單項目（第 107–108 行，`- ※ 本文件內容涉及機密資訊…不得揭露、複製或用於其他` ／ `- 用途。`）：PDF 是同一句話在第 1 頁換行，Markdown 的拆分只是外觀，不影響內容；不修（決定 42，外觀）。
