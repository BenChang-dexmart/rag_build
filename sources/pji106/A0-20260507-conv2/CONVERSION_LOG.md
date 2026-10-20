# CONVERSION_LOG：PJI106-T10R9N-DE-NB-CN-FS-A0_20260507（conv2）

- 依據：操作員 2026-10-20 核准。以原始 PDF 為準（`tech file/PJI106-T10R9N-DE-NB-CN-FS-A0_20260507.pdf`，6 頁）；只修正 Markdown 轉換錯誤，PDF 原文的錯誤不修改。
- 前版：`sources/pji106/A0-20260507/PJI106-T10R9N-DE-NB-CN-FS-A0_20260507.md`（未修改）。
- 本版：`sources/pji106/A0-20260507-conv2/PJI106-T10R9N-DE-NB-CN-FS-A0_20260507.md`。
- 頁碼為 PDF 實體頁（第 1 頁是機構圖；第 2–6 頁的頁尾印「Page 1–5 of 5」）。
- 比對方式：PDF 頁面以 110–250 dpi 轉成圖片，用肉眼核對；尺寸文字另外用 `pdftotext -layout` 對照 PDF 文字層。
- 修正日期：2026-10-20。

## 修改清單

| # | 新檔行號 | 修改前 | 修改後 | PDF 頁 | 原因 |
|---|---|---|---|---|---|
| 1 | 15–49 | 舊檔第 15 行只有一行 `8-M4,DEEP 8 MIN`，前後沒有上下文 | 改成機構圖的完整尺寸標註 18 行，原有的 `8-M4,DEEP 8 MIN` 保留在第 27 行：`2.5`、`54±1`、`39.4±0.8`、`3-M4,DEEP 6 MIN`、`Ø79.5`、`Ø98±0.2`、`8-M4,DEEP 8 MIN`、`2-22.5°`、`3-(Ø4)`、`Ø30.36±0.2`、`B`、`Ø70 +0 -0.1`、`Ø106.0`、`2-45.0°`、`WITHOUT DRIVER`、`4-M4,DEEP 8 MIN`、`A`、`Ø98±0.2` | 1 | 遺漏 |
| 2 | 241 | 沒有這句 | `Standard accessories include Power line 15cm*1 / CAN line 15cm*1 OR ETH line 15cm*2` | 4 | 遺漏 |
| 3 | 278 | UART 腳位表上方沒有標題 | `UART - J4`（純文字行，跟同檔的 `Power - J1 / J2`、`IO - J3` 寫法一致） | 5 | 遺漏（腳位表對不到接頭） |
| 4 | 286 | CANBUS 腳位表上方沒有標題 | `CANBUS - J5 / J6`（純文字行） | 5 | 遺漏（腳位表對不到接頭） |
| 5 | 舊檔第 290 行（刪除） | 檔案最後多一個 `B` | 刪除；這個 `B` 是第 1 頁機構圖上的標記，已放進第 1 項的尺寸列表（新檔第 35 行） | 1 | 歸屬錯（錯置的雜訊字元） |
| 6 | 330–472 | `## Wiring Diagrams` 底下只有 `<!-- image -->` | 在 placeholder 後插入配線圖上的文字標籤 72 行（OMS2、MOTOR CONNECT、TP1–TP4、J1–J6、Fuse ~ 20A、24/48V、DC Supply、`Add a 120R terminal resistor at the end device.`、`Set SW1-1 to ON for internal 120R terminal resistor`、ENC1/ENC2 輸出 `0 to 5V single-ended`、STO1/STO2 `5 ~ 30VDC`、3K3、STO-OUT `0 to 5V`、EtherCAT IN/OUT 腳位等） | 6 | 遺漏 |

### 第 1、6 項的說明

- **第 1 項（尺寸）**：取自 PDF 文字層，依文字層順序列出，沒有標註各尺寸屬於哪個幾何特徵。文字層有三處抽取瑕疵，依 PDF 圖面寫法修正：
  - 文字層是 `n70 - 0.1 / +0`，Ø 的字形被抽成 n；圖面是 `Ø70 +0 -0.1`。
  - 文字層的 `2-22.5` 和 `°` 拆開，合併成 `2-22.5°`。
  - 文字層是 `2- 45.0°`，依圖面寫成 `2-45.0°`。
- **第 6 項（配線圖）**：這頁的配線圖是點陣圖，PDF 沒有文字層。文字是從 220 dpi 圖片逐字抄錄，大致依區塊由上而下排列。同一列相鄰的腳位號和訊號名合併成一行（例如 `TP1 MB+`、`1 CANH`），但**不代表線路連接關係**。建議操作員對照 PDF 第 6 頁複核。

## PDF 原文疑點（未修改）

| PDF 頁 | 原文 | 疑點 |
|---|---|---|
| 3 | `CANOpen, 1Mp` | 應為 1Mbps，照原文保留。 |
| 4 | Communication connectors 只列 CANBUS 和 UART | 文件有 EtherCAT 機型，但沒有列 EtherCAT 接頭料號。照原文保留。 |
| 6 | 配線圖 EtherCAT 區塊用 J3／J4 | 跟第 5 頁的 IO - J3、UART - J4 編號衝突（配線圖的 IO 區塊也用 J3、J4）。照原文保留。 |
| 1 | Note 2：「a load of 20 N·m」 | 額定轉矩是 10 Nm（Note 1）。20 N·m 是不是刻意寫的超載條件，無法從 PDF 判斷，照原文保留。 |

## 未處理（純外觀）

- 標題欄公差表的區間和數值被拆開排列。
- Power 腳位的 `B`、`+`、`N`、`D` 散成多行。
- Note 第 2 點被斷成多行。
