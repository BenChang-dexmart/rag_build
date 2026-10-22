# Conversion log: pji106 / A0-20260507-p4

PDF: PJI106-T10R9N-DE-NB-CN-FS-A0_20260507.pdf (sha256 bdd9d98fb8796c0bf5cb42c0975e7b810a4de61b6066935d64a340e86879ea0d)
Converter: docling 2.140.0 via pipeline.py convert (inherited from A0-20260507-p2; `raw/` is inherited unchanged except `raw/entry.json`, the pipeline-written corpus entry, updated to this version)
QC report: QC_REPORT.md

Approved: 2026-10-22 Ben (operator spot-checked 2 items against the PDF: PJI106 p1, p5; line written by claude_2 at the operator's instruction; rag-reviewer 有條件通過 2026-10-22, condition resolved per MILESTONES P1 item 43)

## 產生方式（2026-10-22）

複製 `A0-20260507-p3`，只做下列「修正紀錄」中的修正；其餘內容與 A0-20260507-p3 相同；`raw/entry.json` 只改 `version` 與 `markdown` 路徑（MILESTONES P1 item 42：獨立稽核 `reviews/2026-10-22-P1-parsing-audit.md` 後，操作員決定「3 個 🟡＋轉檔類 🟢」，轉檔類 🟢 含缺漏的標題與不是標題的 `##` 行）。A0-20260507-p3 的修正紀錄見本目錄沿用的 `CONVERSION_LOG-p3.md`，更早的見 `CONVERSION_LOG-p2.md`（標題仍寫舊版本，內容適用本版未修改的部分）。每項修正都對照 PDF 原頁（含渲染頁面）確認後才修改；PDF 本身的內容不修正。標題的寫法與 PJI78 -p2 一致（`##`，緊接在內容之前）；頁首的執行標題（`## OMS2 - Joint Motor Servo Drive`）不在本版處理，由 step 3 依決定 36(4)／39 移除，所以新標題都放在它們各自內容的正前方，移除後內容仍在自己的標題之下。

## 修正紀錄

| # | 檔案 | 新行號 | 修改前 | 修改後 | PDF 頁 | 原因 |
|---|---|---|---|---|---|---|
| p4-1 | pji106.md | 205 | 第 4 頁環境規格表（Operating／Storage Environment、連接器料號）緊接在頁首執行標題 `## OMS2 - Joint Motor Servo Drive` 之後，沒有 `General Specifications` 標題 | `## General Specifications`，位於頁首標題之後、表格之前 | 4 | 標題遺失：PDF 第 4 頁表格正上方有粗體標題 `General Specifications`（100 dpi 渲染確認；文字層 `pdftotext` 也有；目錄第 2 頁也列 `General Specifications`）。docling 未輸出。比照 PJI78 -p2 的 `## General Specifications` |
| p4-2 | pji106.md | 227、241、254、262 | `Interface` 之下的四個接頭小標題 `Power - J1 / J2`、`IO - J3`、`UART - J4`、`CANBUS - J5 / J6` 是普通段落行（不是 `##`），所以 `Interface` 到 `SW1` 之間的 Power／IO／UART／CANBUS 四個腳位表全在同一節 | `## Power - J1 / J2`（第 227 行）、`## IO - J3`（第 241 行）、`## UART - J4`（第 254 行）、`## CANBUS - J5 / J6`（第 262 行） | 5 | 標題降級：PDF 第 5 頁這四個小標題都是粗體標題（渲染確認；文字層字串與 Markdown 逐字相同）。PJI78 -p2 同類標題（`## Power - J1`、`## IO - J2`、`## UART - J3`、`## CANBUS - J4`）已是 `##`，`SW1` 在本檔也是 `##`。改成 `##` 後各腳位表在自己的標題之下，不再都歸在 `Interface` |
| p4-3 | pji106.md | 144 | 目錄表（`Product Summary … 1` 等 7 列）沒有標題，與圖框、規格表的內容同在文件開頭的前言區塊 | `內容`（普通一行，不是標題），位於目錄表之前 | 2 | 操作員 2026-10-22 決定不作為標題（rag-reviewer P1 item 42 🟡：目錄列由 ingest 清除後，`## 內容` 一節只剩分隔線，成為空 chunk；P1 決定 8 目錄不收錄；PJI78 無此標題）。原紀錄：標題遺失：PDF 第 2 頁目錄上方有標題 `內容`（淺藍色字，Word 的目錄標題樣式；渲染確認，文字層也有）。docling 未輸出。這是目錄的標題，不是文件內容的章節；依「PDF 有的標題 Markdown 要有」處理，由審核人決定是否保留（見 QC_DISPOSITION.md） |
| p4-4 | pji106.md | 55 | `## Note`（其後是圖上的兩條註記） | `Note`（普通一行，不是標題；其後的註記內容不動） | 1 | 不是標題：PDF 第 1 頁 `Note` 是工程圖上的註記標籤，字型與大小和其後的註記文字相同，不是章節標題（110 dpi 渲染確認）。作為 `##` 會把其後的修訂紀錄表、`接頭形式依不同驅動器搭配不同型式為主`、圖框標題欄、頁尾機密聲明全部劃在 `Note` 一節之下 |

## 已核對、未修改

PDF 各頁的標題與 Markdown `##` 行逐頁對照（渲染第 1–6 頁確認）：

- 第 2 頁：`內容`（目錄標題，依操作員 2026-10-22 決定保留為普通一行，p4-3）、`Product Summary`（已有）。
- 第 3 頁：`Technical Data`、`Power Specifications`、`Control Specifications`、`Communication Specifications`（已有）。
- 第 4 頁：`General Specifications`（補，p4-1）。
- 第 5 頁：`Interface`（已有）、`Power - J1 / J2`、`IO - J3`、`UART - J4`、`CANBUS - J5 / J6`（改成 `##`，p4-2）、`SW1`（已有）。第 6 頁：`EtherCAT IN / OUT`、`Wiring Diagrams`（已有）。
- 頁首執行標題 `## OMS2 - Joint Motor Servo Drive`（第 163、199、203、281、287 行，PDF 第 2–6 頁每頁頁首各印一次，不是章節標題）：不在本版處理，留待 step 3（決定 36(4)／39）移除。
- 第 4 頁 `Standard accessories include …` 在 PDF 前面有項目符號 `⚫`，Markdown 沒有；外觀，不修（決定 42）。
