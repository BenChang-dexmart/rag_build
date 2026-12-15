# 現行手冊資料稽核（Codex，2026-12-16）

**部分完成，仍需人工覆核。** 基準 7230dca，語料 96c2c88。唯一原文來源為驅動器手冊2/驅動器手冊，28 份 SHA-256 與 corpus_v3/docs.json 相符。逐頁執行 pdftotext -layout -f N -l N，共 951 頁。以頁標、pagemap、NFC 比對 src 與建置版，忽略空白、標記與井號後 951 頁一致，篩查寄存器、參數、數字、長詞、同列鍵值、保留／Reserved／不支援／N/A，另用 pdftoppm 查看部分表圖。頁面文字集合和同列鍵值檢查無法證明每個儲存格的上下左右關係。未逐格目視全部表、圖、標題與合併欄，也未重錄建置流程排除的目錄、頁首頁尾。現有圖面「判讀」標籤及疑誤註解未全面釐清。以下數字只涵蓋已辨識位置，不能據此宣稱零推論。

DEV 通訊 p18 第 23 列，中文版影像與文字均為 4A16h，英文版文字為 4A616h，兩份原 corpus 都照印。列入 D，不互改。DEV 規格書 p4、中文使用手冊 p5 的 SW2 表分列 D 版以後與 C 版以前。ID 3、4 在前表為 1、0，後表為 0、1，ID 5、6 分別為 0、1 和 1、0。兩處均與現行 PDF 相符。

## 依文件統計

A 以展開後的欄位計，CANopen 混用簡繁的字形按 PDF 恢復，既有 waiver 曾允許統一字形。B 按現有 73 筆清單對應的 83 個可見註記計，含 7 個裁決。保留先前裁決，補足缺頁碼的註記。C 按未查到核准改正的表頭位置計。D 按待工程部確認的來源列計，包含手冊內及跨語版差異、既有不一致標記與另查到的位置，同一爭點可能占多列。D 保留正文，只去掉 M1 中英文 p14、15 註記提出的兩種推算及 DEV-COM-EN p44 註記的換算。D 包含待確認候選，未逐條證明矛盾。各類不是修改行數。


| 文件 | 頁數 | A | B | C | D |
| --- | --- | --- | --- | --- | --- |
| afs-ss-en | 15 | 0 | 0 | 0 | 2 |
| bvp-com-en | 47 | 0 | 3 | 0 | 24 |
| bvp-com-zh | 46 | 0 | 1 | 0 | 23 |
| bvp-ss-en | 6 | 0 | 2 | 0 | 7 |
| bvp-ss-zh | 6 | 0 | 0 | 0 | 7 |
| canopen-en | 169 | 0 | 2 | 0 | 2 |
| canopen-zh | 173 | 14 | 1 | 0 | 0 |
| cia402 | 55 | 0 | 0 | 3 | 0 |
| dev-com-en | 47 | 0 | 25 | 0 | 31 |
| dev-com-zh | 46 | 0 | 5 | 0 | 32 |
| dev-ss | 7 | 0 | 1 | 0 | 2 |
| dev-um-en | 29 | 0 | 13 | 0 | 12 |
| dev-um-zh | 28 | 0 | 9 | 0 | 11 |
| ev-com-en | 39 | 0 | 1 | 0 | 6 |
| ev-ss-en | 22 | 0 | 3 | 0 | 14 |
| ev-ss-zh | 14 | 0 | 0 | 0 | 14 |
| ev-um | 58 | 0 | 1 | 0 | 0 |
| lc1-com | 35 | 0 | 4 | 0 | 2 |
| lc1-ss | 7 | 0 | 0 | 0 | 2 |
| m1-ss | 8 | 0 | 2 | 0 | 0 |
| m1-um-en | 24 | 0 | 2 | 0 | 5 |
| m1-um-zh | 24 | 0 | 7 | 0 | 5 |
| omj1e-ss | 9 | 0 | 0 | 0 | 2 |
| oms1-ss | 6 | 0 | 0 | 0 | 0 |
| oms2-ss | 7 | 0 | 0 | 0 | 4 |
| omx-mit | 11 | 0 | 0 | 0 | 0 |
| rms1-cal | 5 | 0 | 1 | 0 | 0 |
| rms1-ss-en | 8 | 0 | 0 | 0 | 0 |
| 合計 | 951 | 14 | 83 | 3 | 207 |

## C 類逐項

CIA402 p54、55 的表頭已用頁面影像核對。

| 文件 | PDF 頁 | src 行 | PDF 摘錄 | 原 corpus |
| --- | --- | --- | --- | --- |
| cia402 | 54 | 1437 | Subindex 0   5   Descrition   Note | \| Subindex 0 \| 5 \| Description \| Note \| |
| cia402 | 55 | 1449 | Subindex 0   2   Descrition   Note | \| Subindex 0 \| 2 \| Description \| Note \| |
| cia402 | 55 | 1457 | Subindex 0   5   Descrition   Note | \| Subindex 0 \| 5 \| Description \| Note \| |

## A 類逐項

| 文件 | PDF 頁 | src 行 | PDF 摘錄 | 原 corpus |
| --- | --- | --- | --- | --- |
| canopen-zh | 37 | 1064 | 保存參数 | \| 1010h \| VAR \| Store parameters 保存參數 \| |
| canopen-zh | 37 | 1065 | 恢復默認参數 | \| 1011h \| VAR \| Restore default parameters 恢復默認參數 \| |
| canopen-zh | 40 | 1146 | 保存參数 | \| 1010h \| Store parameters 保存參數 \| 00h \| Read Only \| unsigned8 \| 04h \| 表示最大可支援的 Sub-Index \| |
| canopen-zh | 40 | 1147 | 保存參数 | \| 1010h \| Store parameters 保存參數 \| 01 ~ 04h \| Read Only \| unsigned32 \| 00000000h \|  \| |
| canopen-zh | 40 | 1148 | 恢復默認参數 | \| 1011h \| Restore default parameters 恢復默認參數 \| 00h \| Read Only \| unsigned8 \| 04h \| 表示最大可支援的 Sub-Index \| |
| canopen-zh | 40 | 1149 | 恢復默認参數 | \| 1011h \| Restore default parameters 恢復默認參數 \| 01 ~ 04h \| Read Only \| unsigned32 \| 00000000h \|  \| |
| canopen-zh | 59 | 1693 | 保存參数 | \| 1010h \| Store parameters 保存參數 \| 00h \| Read Only \| unsigned8 \| 04h \| 表示最大可支援的 Sub-Index \| |
| canopen-zh | 59 | 1694 | 保存參数 | \| 1010h \| Store parameters 保存參數 \| 01 ~ 04h \| Read Only \| unsigned32 \| 00000000h \|  \| |
| canopen-zh | 59 | 1695 | 恢復默認参數 | \| 1011h \| Restore default parameters 恢復默認參數 \| 00h \| Read Only \| unsigned8 \| 04h \| 表示最大可支援的 Sub-Index \| |
| canopen-zh | 59 | 1696 | 恢復默認参數 | \| 1011h \| Restore default parameters 恢復默認參數 \| 01 ~ 04h \| Read Only \| unsigned32 \| 00000000h \|  \| |
| canopen-zh | 79 | 2185 | 保存參数 | \| 1010h \| Store parameters 保存參數 \| 00h \| Read Only \| unsigned8 \| 04h \| 表示最大可支援的 Sub-Index \| |
| canopen-zh | 79 | 2186 | 保存參数 | \| 1010h \| Store parameters 保存参數 \| 01 ~ 04h \| Read Only \| unsigned32 \| 00000000h \|  \| |
| canopen-zh | 79 | 2187 | 恢復默認参數 | \| 1011h \| Restore default parameters 恢復默認参数 \| 00h \| Read Only \| unsigned8 \| 04h \| 表示最大可支援的 Sub-Index \| |
| canopen-zh | 79 | 2188 | 恢復默認参數 | \| 1011h \| Restore default parameters 恢復默認参数 \| 01 ~ 04h \| Read Only \| unsigned32 \| 00000000h \|  \| |

## 修改抽查 30 處

按文件名、src 行號排序，從 52 個修改行以 Python random.Random(20261216).sample(rows, 30) 不放回抽取。PDF 欄節錄變更位置，空白縮排已合併，⏎ 為換行。合併欄跨列重用。

| 文件 | PDF 頁 | src 行 | PDF 摘錄 | 修改後文字 |
| --- | --- | --- | --- | --- |
| canopen-zh | 40 | 1146 | 1010h Store parameters 保存參数 00h Read Only unsigned8 04h 表示最大可支援的 Sub- ⏎ Index ⏎  ⏎ 01 ~ Read Only unsigned32 00000000h ⏎ 04h | \| 1010h \| Store parameters 保存參数 \| 00h \| Read Only \| unsigned8 \| 04h \| 表示最大可支援的 Sub-Index \| |
| dev-com-en | 19 | 594 | 3308h 3318h 09 Alarm history 9 ／ 合併欄 Refer to “錯誤! 找不到參照來源。錯誤! 找不到參照來源。” | \| 3308h \| 3318h \| 09 \| Alarm history 9 \| Alarm history from the second recent to the oldest. \| Refer to “A1 -Protect and alarm code”[原印 “錯誤! 找不到參照來源。錯誤! 找不到參照來源。”，依同份 p12／p13 0003h／0013h 列 Refer to “A1 -Protect and alarm code” 修正] \| |
| canopen-zh | 79 | 2186 | 1010h Store parameters 保存參数 00h Read Only unsigned8 04h 表示最大可支援的 Sub- ⏎ Index ⏎  ⏎ 01 ~ Read Only unsigned32 00000000h ⏎ 04h | \| 1010h \| Store parameters 保存參数 \| 01 ~ 04h \| Read Only \| unsigned32 \| 00000000h \|  \| |
| m1-um-zh | 14 | 554 | 04-05 ~ M1 數位減速時間No.0 ~ 0404h ~ 4004h ~ 軸1 馬達減速時間。 100 ~ 15000 1000 A ⏎ 04-08 M1 數位減速時間No.3 0407h 4007h 速度：3000 至 0 RPM (1=1ms) | \| 04-05 ~ 04-08[手冊不一致：p14 M1 數位減速時間與 p15 M1 數位緩加速時間都印 ID 04-05 ~ 04-08、位址 0404h ~ 0407h / 4004h ~ 4007h] \| M1 數位減速時間No.0 ~ M1 數位減速時間No.3 \| 0404h ~ 0407h \| 4004h ~ 4007h \| 軸1 馬達減速時間。速度：3000 至 0 RPM<br>Duty：100.0 至 0% \| 100 ~ 15000 (1=1ms) \| 1000 \| A \| |
| dev-com-zh | 23 | 634 | 01-30 M2 信號低於閥值行為 011Dh 3D1Ch 0: 馬達停止 | \| 01-14<br>01-30 \| M1 信號低於閥值行為<br>M2 信號低於閥值行為 \| 010Dh<br>011Dh \| 3D0Dh<br>3D1Dh[原印 3D1Ch，依同份 RAM = EEP + 3C00h（011Dh→3D1Dh）修正；本頁 p23] \| 外部控制信號低於閥值時的行為。<br>0: 馬達停止<br>1: 維持最低速 \| 0 \| C \| S/D \| |
| dev-com-en | 44 | 1550 | Echo-BITF1 (upper) 00h ／ Echo-BITF1 (lower) 23h ／ 0000 0000 0011b | \| Data \| Echo-BITF1 (lower) \| 23h \| 0000 0000 0011b[手冊疑似錯誤：PDF suspect Echo-BITF1 bit string][手冊不一致：printed 0000 0000 0011b]<br>Return motor state, hall count, and main voltage. \| |
| ev-um | 20 | 1499 | 3 3F0Bh 7 3F0Fhh | \|7\|3F0Fh[原印 3F0Fhh，依同表 3F08h～3F0Eh 寫法修正；本頁 p20]\| |
| dev-com-en | 21 | 679 | 04-09 ~ M1 ACC Time Rate No.0 ~ 0408h ~ 4008h ~ Ch1 motor acceleration 1 ~ 15000 1 A ⏎ 04-12 M1 ACC Time Rate No.3 040Bh 400Bh change rate (time for (1ms) | \| 04-05 ~ 04-08[原印 04-09 ~ 04-12，依同份 p20、p21 M2 編排修正（操作員 2026-11-23）] \| M1 ACC Time Rate No.0 ~ M1 ACC Time Rate No.3 \| 0404h ~ 0407h[原印 0408h ~ 040Bh，依同份 p20、p21 M2 編排修正（操作員 2026-11-23）] \| 4004h ~ 4007h[原印 4008h ~ 400Bh，依同份 p20、p21 M2 編排修正（操作員 2026-11-23）] \| Ch1 motor acceleration change rate (time for acceleration change from 0 to the set value).<br>(Ineffective in position mode). \| 1 ~ 15000 (1ms)<br>1 = not in use \| 1 \| A \| |
| dev-com-en | 20 | 658 | 04-05 ~ M1 DEC Time No.0 ~ 0404h ~ 4004h ~ Ch1 motor deceleration time. 100 ~ 15000 1000 A ⏎ 04-08 M1 DEC Time No.3 0407h 4007h Speed: 3000 to 0 RPM (1=1ms) | \| 04-09 ~ 04-12[原印 04-05 ~ 04-08，依同份 p20、p21 M2 編排修正（操作員 2026-11-23）] \| M1 DEC Time No.0 ~ M1 DEC Time No.3 \| 0408h ~ 040Bh[原印 0404h ~ 0407h，依同份 p20、p21 M2 編排修正（操作員 2026-11-23）] \| 4008h ~ 400Bh[原印 4004h ~ 4007h，依同份 p20、p21 M2 編排修正（操作員 2026-11-23）] \| Ch1 motor deceleration time.<br>Speed: 3000 to 0 RPM<br>Duty: 100.0 to 0% \| 100 ~ 15000 (1=1ms) \| 1000 \| A \| |
| canopen-zh | 59 | 1695 | 1011h Restore default parameters 恢 00h Read Only unsigned8 04h 表示最大可支援的 Sub- ⏎ 復默認参數 Index ⏎  ⏎ 01 ~ Read Only unsigned32 00000000h ⏎ 04h | \| 1011h \| Restore default parameters 恢復默認参數 \| 00h \| Read Only \| unsigned8 \| 04h \| 表示最大可支援的 Sub-Index \| |
| ev-ss-en | 8 | 476 | 5 ENA-A+ Differential encoder channel A+ I ENC- Z+ 3 10 ENC- B - (HV) | \| 5 \| ENC-A+[原印 ENA-A+，依同頁圖 pin 5 ENC-A+ 修正；本頁 p8] \| Differential encoder channel A+ \| I \| Connector Info.: 12-pin (male), 3.00mm pitch<br>Mating Connector: 12-pin (female), 3.00mm pitch [Optional] \| |
| cia402 | 54 | 1437 | Subindex 0 5 Descrition Note | \| Subindex 0 \| 5 \| Descrition \| Note \| |
| canopen-zh | 37 | 1065 | 1011h VAR Restore default parameters 恢復默認参數 | \| 1011h \| VAR \| Restore default parameters 恢復默認参數 \| |
| dev-um-zh | 17 | 743 | 04-05 ~ M1 數位減速時間No.0 ~ 0404h ~ 4004h ~ 軸1 馬達減速時間。 100 ~ 15000 1000 A ⏎ 04-08 M1 數位減速時間No.3 0407h 4007h 速度：3000 至 0 RPM (1=1ms) | \| 04-09 ~ 04-12[原印 04-05 ~ 04-08，依同份 p17、p18 M2 編排修正（操作員 2026-11-23）] \| M1 數位減速時間No.0 ~ M1 數位減速時間No.3 \| 0408h ~ 040Bh[原印 0404h ~ 0407h，依同份 p17、p18 M2 編排修正（操作員 2026-11-23）] \| 4008h ~ 400Bh[原印 4004h ~ 4007h，依同份 p17、p18 M2 編排修正（操作員 2026-11-23）] \| 軸1 馬達減速時間。<br>速度：3000 至 0 RPM<br>Duty：100.0 至 0% \| 100 ~ 15000 (1=1ms) \| 1000 \| A \| |
| lc1-com | 14 | 495 | 04-09 ~ 數位減速時間 No.0 0408h 4008h 馬達加速時間數位設定。 100 ~ 1000 A ⏎ 04-12 ~數位減速時間 No.3 ~040Bh ~400Bh 轉速: 3000 ~ 0 r/min 的時間 15000 | \| 04-09 ~<br>04-12 \| 數位減速時間 No.0<br>~數位減速時間 No.3 \| 0408h<br>~040Bh \| 4008h<br>~400Bh \| 馬達減速時間數位設定。[原印 馬達加速時間數位設定，依同列名稱「數位減速時間」與「轉速: 3000 ~ 0 r/min 的時間」修正；本頁 p14]<br>轉速: 3000 ~ 0 r/min 的時間<br>Duty: 100 ~ 0%的時間 \| 100 ~ 15000 (1=1ms) \| 1000 \| A \| |
| dev-com-en | 19 | 595 | 3309h 3319h 10 Alarm history 10 ／ 合併欄 Refer to “錯誤! 找不到參照來源。錯誤! 找不到參照來源。” | \| 3309h \| 3319h \| 10 \| Alarm history 10 \| Alarm history from the second recent to the oldest. \| Refer to “A1 -Protect and alarm code”[原印 “錯誤! 找不到參照來源。錯誤! 找不到參照來源。”，依同份 p12／p13 0003h／0013h 列 Refer to “A1 -Protect and alarm code” 修正] \| |
| dev-com-en | 44 | 1549 | Echo-BITF1 (upper) 00h ／ Echo-BITF1 (lower) 23h ／ 0000 0000 0011b | \| Data \| Echo-BITF1 (upper) \| 00h \| 0000 0000 0011b[手冊疑似錯誤：PDF suspect Echo-BITF1 bit string][手冊不一致：printed 0000 0000 0011b]<br>Return motor state, hall count, and main voltage. \| |
| dev-com-en | 16 | 518 | 4061h 2 M1 Alarm No. The present alarm code of channel 1 motor. Refer to “錯誤! 找不到參照來源。錯誤! ⏎ 找不到參照來源。” | \| 4601h[原印 4061h，依同份 p46 監視資料 M1 4601h、中文版 DEV-通訊手冊 p16 M1 報警 No. 4601h 與同頁前後 4600h、4602h 修正] \| 2 \| M1 Alarm No. \| The present alarm code of channel 1 motor. \| Refer to “A1 -Protect and alarm code”[原印 “錯誤! 找不到參照來源。錯誤! 找不到參照來源。”，依同份 p12／p13 0003h／0013h 列 Refer to “A1 -Protect and alarm code” 修正] \| |
| dev-com-en | 19 | 592 | 3306h 3316h 07 Alarm history 7 ／ 合併欄 Refer to “錯誤! 找不到參照來源。錯誤! 找不到參照來源。” | \| 3306h \| 3316h \| 07 \| Alarm history 7 \| Alarm history from the second recent to the oldest. \| Refer to “A1 -Protect and alarm code”[原印 “錯誤! 找不到參照來源。錯誤! 找不到參照來源。”，依同份 p12／p13 0003h／0013h 列 Refer to “A1 -Protect and alarm code” 修正] \| |
| dev-com-en | 19 | 586 | 3300h 3310h 01 Alarm history 1 The most recent alarm code. Refer to “錯誤! 找不到 ／ 合併欄 Refer to “錯誤! 找不到參照來源。錯誤! 找不到參照來源。” | \| 3300h \| 3310h \| 01 \| Alarm history 1 \| The most recent alarm code. \| Refer to “A1 -Protect and alarm code”[原印 “錯誤! 找不到參照來源。錯誤! 找不到參照來源。”，依同份 p12／p13 0003h／0013h 列 Refer to “A1 -Protect and alarm code” 修正] \| |
| canopen-zh | 37 | 1064 | 1010h VAR Store parameters 保存參数 | \| 1010h \| VAR \| Store parameters 保存參数 \| |
| m1-um-zh | 14 | 553 | 04-01 ~ M1 數位加速時間No.0 ~ 0400h ~ 4000h ~ 軸1馬達加速時間。 100 ~ 15000 1000 A ⏎ 04-04 M1 數位加速時間No.3 0404h 4004h 速度：0 到 3000 RPM (1=1ms) | \| 04-01 ~ 04-04 \| M1 數位加速時間No.0 ~ M1 數位加速時間No.3 \| 0400h ~ 0403h[原印 0400h ~ 0404h，依同表 04-01~04-04 共 4 個 ID（同表 03-01~03-04 = 0300h~0303h）、04-05 起於 0404h 修正，同 R6；本頁 p14] \| 4000h ~ 4003h[原印 4000h ~ 4004h，依同表 04-01~04-04 共 4 個 ID（同表 03-01~03-04 = 0300h~0303h）、04-05 起於 0404h 修正，同 R6；本頁 p14] \| 軸1馬達加速時間。速度：0 到 3000 RPM<br>Duty：0 到 100.0 % \| 100 ~ 15000 (1=1ms) \| 1000 \| A \| |
| dev-com-en | 19 | 587 | 3301h 3311h 02 Alarm history 2 Alarm history from the second recent to 不到參照來源。” ／ 合併欄 Refer to “錯誤! 找不到參照來源。錯誤! 找不到參照來源。” | \| 3301h \| 3311h \| 02 \| Alarm history 2 \| Alarm history from the second recent to the oldest. \| Refer to “A1 -Protect and alarm code”[原印 “錯誤! 找不到參照來源。錯誤! 找不到參照來源。”，依同份 p12／p13 0003h／0013h 列 Refer to “A1 -Protect and alarm code” 修正] \| |
| m1-um-en | 15 | 553 | 04-05~ M1 Digital Softening Time 0404h ~ 4004h ~ When controlling the speed of shaft 1, the S-curve 1 ~ 15000 1 A ⏎ 04-08 No. 0~ 0407h 4007h is set. Acceleration change time. (Position control (1 = 1ms) | \| 04-05~04-08[手冊不一致：p14 M1 Digital Deceleration Time 與 p15 M1 Digital Softening Time都印 ID 04-05 ~ 04-08、位址 0404h ~ 0407h / 4004h ~ 4007h] \| M1 Digital Softening Time No. 0~ M1 Digital Softening Time No. 3 \| 0404h ~ 0407h \| 4004h ~ 4007h \| When controlling the speed of shaft 1, the S-curve is set. Acceleration change time. (Position control is ineffective.) \| 1 ~ 15000 (1 = 1ms)<br>Setting it to 1 is invalid. \| 1 \| A \| |
| m1-um-zh | 15 | 572 | 04-05~ M1數位緩加速時間No.0~ 0404h ~ 4004h ~ 軸1速度控制時，S曲線設定。加速度變化時間。 1 ~ 15000 1 A ⏎ 04-08 M1數位緩加速時間No.3 0407h 4007h (位置控制無效) (1=1ms) | \| 04-05~04-08[手冊不一致：p14 M1 數位減速時間與 p15 M1 數位緩加速時間都印 ID 04-05 ~ 04-08、位址 0404h ~ 0407h / 4004h ~ 4007h] \| M1數位緩加速時間No.0~M1數位緩加速時間No.3 \| 0404h ~ 0407h \| 4004h ~ 4007h \| 軸1速度控制時，S曲線設定。加速度變化時間。<br>(位置控制無效) \| 1 ~ 15000<br>(1=1ms)<br>設為1時無效 \| 1 \| A \| |
| cia402 | 55 | 1457 | Subindex 0 5 Descrition Note | \| Subindex 0 \| 5 \| Descrition \| Note \| |
| dev-com-en | 19 | 593 | 3307h 3317h 08 Alarm history 8 ／ 合併欄 Refer to “錯誤! 找不到參照來源。錯誤! 找不到參照來源。” | \| 3307h \| 3317h \| 08 \| Alarm history 8 \| Alarm history from the second recent to the oldest. \| Refer to “A1 -Protect and alarm code”[原印 “錯誤! 找不到參照來源。錯誤! 找不到參照來源。”，依同份 p12／p13 0003h／0013h 列 Refer to “A1 -Protect and alarm code” 修正] \| |
| rms1-cal | 3 | 97 | Max 跟 Min 需在範圍內 ( -255 ~ 255 ) | Max 跟 Min 需在範圍內 ( -255 ~ 255 )[截圖印 Limit ±256；操作員 2026-11-23 確認範圍 -255~255；本頁 p3] |
| dev-com-zh | 20 | 587 | 04-09 ~ M1 數位減速時間 No.0 0404h ~ 4004h ~ 軸 1 馬達減速時間數位設定。 100 ~ 15000 1000 A ⏎ 04-12 ~ 0407h 4007h 轉速: 3000 ~ 0 r/min 的時間 (1=1ms) | \| 04-09 ~<br>04-12 \| M1 數位減速時間 No.0<br>~<br>M1 數位減速時間 No.3 \| 0408h ~<br>040Bh[原印 0404h ~ 0407h，依同份 p20、p21 M2 編排修正（操作員 2026-11-23）] \| 4008h ~<br>400Bh[原印 4004h ~ 4007h，依同份 p20、p21 M2 編排修正（操作員 2026-11-23）] \| 軸 1 馬達減速時間數位設定。<br>轉速: 3000 ~ 0 r/min 的時間<br>Duty: 100 ~0%的時間 \| 100 ~ 15000<br>(1=1ms) \| 1000 \| A \| |
| canopen-zh | 59 | 1696 | 1011h Restore default parameters 恢 00h Read Only unsigned8 04h 表示最大可支援的 Sub- ⏎ 復默認参數 Index ⏎  ⏎ 01 ~ Read Only unsigned32 00000000h ⏎ 04h | \| 1011h \| Restore default parameters 恢復默認参數 \| 01 ~ 04h \| Read Only \| unsigned32 \| 00000000h \|  \| |

## D 類逐項，交工程部

PDF 欄為定位摘錄，含依字串相似度自動選出的版面行及人工摘錄。多欄並排、跨行或圖中文字可能僅對應部分欄位，需以列出的 PDF 頁覆核。右欄完整列出原 corpus，包括當時的編輯註解，註解本身不可當成手冊原文。DEV 的 06-16 可直接對照中英通訊 p26、27 的 64767 與中英使用 p12、11 的 65535。OMS2 p6 接線圖的 J3、J4 及 OMJ1E p7 的 J6 均有重複標號，未判定正確接頭。

| 文件 | PDF 頁 | src 行 | PDF 摘錄 | 原 corpus |
| --- | --- | --- | --- | --- |
| afs-ss-en | 1 | 70 | AFSDR-U1K0RAE* 1000W* 17.6 A 8.8 A 5 1 3 1 O O O | \| AFSDR-U1K0RAE* [手冊不一致：p15 Revision History prints AFSD-U400RQ, AFSD-U500RA and AFSD-U1K0RAE] \| Single/Three Phrase 100 ~ 240 VAC \| 1000W* \| 17.6 A \| 8.8 A \| 5 \| 1 \| 3 \| 1 \| O \| O \| O \| |
| afs-ss-en | 15 | 1130 | 3.0 20251101 Added sub-models AFSD-U500RA and AFSD-U1K0RAE. | \| 3.0 \| 20251101 \| Added sub-models AFSD-U500RA and AFSD-U1K0RAE. [手冊不一致：p1 Product List prints AFSDR-U400RQ, AFSDR-U500RA and AFSDR-U1K0RAE]<br>Removed sub-models AFSDR-A500R□ and AFSDR-C500R□. \| |
| bvp-com-en | 3 | 48 | The time after the slave switches its communication line to the transmission mode upon receiving a | \| Tb2 \| Transmission waiting time \| The time after the slave switches its communication line to the transmission mode upon receiving a query from the master. It is about 3 ~ 3ms.[手冊疑似錯誤：stated range repeats 3][中英版不一致：zh p4 = about 3 ~ 5 ms；en p3 = "about 3 ~ 3ms"]<br>In Modbus RTU, the actual transmission waiting time is the C3.5 + processing time + Tb2. \| |
| bvp-com-en | 3 | 49 | The minimum interval between the broadcasting query and the next query. A time equal to or longer | \| Tb3 \| Broadcasting interval \| The minimum interval between the broadcasting query and the next query. A time equal to or longer than the silent interval (C3.5) plus 5ms is required.[中英版不一致：zh p4 = C3.5 + 10 ms or more；en p3 = C3.5 plus 5ms] \| |
| bvp-com-en | 4 | 70 | 03h Read from holding registers (1 to 16). No | \| 03h \| Read from holding registers (1 to 16).[中英版不一致：zh p5, 8 = up to 32；en p4, 7 = up to 16] \| No \| |
| bvp-com-en | 4 | 72 | 10h (16) Write to multiple holding registers (1 to 16). Yes | \| 10h (16) \| Write to multiple holding registers (1 to 16).[中英版不一致：zh p5, 10 = up to 32；en p4, 9 = up to 16] \| Yes \| |
| bvp-com-en | 7 | 171 | The function code to read holding registers. Up to 16 successive registers (16x16bits) can be read in one query. | The function code to read holding registers. Up to 16 successive registers (16x16bits) can be read in one query.[中英版不一致：zh p5, 8 = up to 32；en p4, 7 = up to 16] |
| bvp-com-en | 7 | 194 | Calculated CRC-16. | \| CRC (upper) \| 8Dh[中英版不一致：zh p8 = 0300h / 0301h; CRC C4h 4Fh；en p7 = 0308h / 0309h; CRC 45h 8Dh] \| Calculated CRC-16. \| |
| bvp-com-en | 8 | 234 | Calculated CRC-16. | \| CRC (upper) \| 51h[中英版不一致：zh p9 = 3F00h; CRC 85h 93h (query and response)；en p8 = 3F08h; CRC 04h 51h] \| Calculated CRC-16. \| |
| bvp-com-en | 9 | 252 | The function code to write data to up to 16 successive holding registers. | The function code to write data to up to 16 successive holding registers.[中英版不一致：zh p5, 10 = up to 32；en p4, 9 = up to 16] |
| bvp-com-en | 9 | 288 | Calculated CRC-16. | \| CRC (upper) \| D5h[中英版不一致：zh p10, 11 = 3F00h..3F03h (low bytes 00h..03h); query CRC 6Ch 0Ah; response CRC CDh EDh；en p9, 10 = 3F08h..3F0Bh (low bytes 08h..0Bh); query CRC 8Dh D5h; response CRC 4Ch 2Fh] \| Calculated CRC-16. \| |
| bvp-com-en | 10 | 302 | Calculated CRC-16. | \| CRC (upper) \| 2Fh[中英版不一致：zh p10, 11 = 3F00h..3F03h (low bytes 00h..03h); query CRC 6Ch 0Ah; response CRC CDh EDh；en p9, 10 = 3F08h..3F0Bh (low bytes 08h..0Bh); query CRC 8Dh D5h; response CRC 4Ch 2Fh] \| Calculated CRC-16. \| |
| bvp-com-en | 11 | 318 | NET-X15 NET-X14 NET-X13 NET-X12 NET-X11 NET-X10 NET-X9 NET-X8 | \| 1400h \| Upper \| NET-X15[中英版不一致：zh p12 = NA；en p11 = NET-X15] \| NET-X14 \| NET-X13 \| NET-X12 \| NET-X11 \| NET-X10 \| NET-X9 \| NET-X8 \| |
| bvp-com-en | 12 | 364 | 3 Direct IO input A binary bit field that each bit as an I/O state.Bit0=X1, Bit1=X2, 0 = OFF | \| 0008h \| 09 \| 3 \| Direct IO input status Bit \| A binary bit field that each bit as an I/O state.Bit0=X1, Bit1=X2, Bit2=A0X, Bit3=A1X, Bit4=XH0, Bit5=XH1, Bit6=XH2, Bit7=XH3, Bit8=STO1, Bit9=STO2, Bit10~Bit15=Reserved.[中英版不一致：zh p13 = Bit0=X1 ... Bit3=X4, Bit4=X5(DIO1), Bit5=X6(KEY-IN), Bit6=X7(A1X), Bit7=X8(A2X), Bit8=X9(XH1), Bit9=X10(XH2), Bit10=X11(STO1), Bit11=X12(STO2), Bit13~15 reserved；en p12 = Bit0=X1, Bit1=X2, Bit2=A0X, Bit3=A1X, Bit4=XH0, Bit5=XH1, Bit6=XH2, Bit7=XH3, Bit8=STO1, Bit9=STO2, Bit10~15 reserved] \| 0 = OFF<br>1 = ON \| |
| bvp-com-en | 13 | 382 | 2 Reserved - - | \| 000Ch \| 13 \| 2 \| Reserved \| - \| -[中英版不一致：zh p14 = "current command position Index" / "Pos", range 0 ~ 65535；en p13 = Reserved, range -] \| |
| bvp-com-en | 13 | 386 | 2 Reserved - - | \| 000Dh \| 14 \| 2 \| Reserved \| - \| -[中英版不一致：zh p14 = "current command position Index" / "Pos", range 0 ~ 65535；en p13 = Reserved, range -] \| |
| bvp-com-en | 14 | 429 | 9 STO If either one of the STO1 or STO2 input is OFF, the motor excitation is canceled. Release when the FREE is | \| 9 \| STO[中英版不一致：zh p15 = state number 9 = SLIGHT-POS-KEEPING; no STO row；en p14 = 8 = SLIGHT-POS-KEEPING; 9 = STO (new row)] \| If either one of the STO1 or STO2 input is OFF, the motor excitation is canceled. \| Release when the FREE is ON otherwise it locks. \| |
| bvp-com-en | 19 | 561 | (Ineffective in position mode). | \| 04-09 ~ 04-12 \| ACC Time Rate No.0 ~ ACC Time Rate No.3 \| 0408h ~ 040Bh \| 4008h ~ 400Bh[中英版不一致：zh p19 = ID 04-05 ~ 04-08; 0404h ~ 0407h; 4004h ~ 4007h (same ID and addresses as DEC Time)；en p19 = ID 04-09 ~ 04-12; 0408h ~ 040Bh; 4008h ~ 400Bh] \| Motor acceleration change rate (time for acceleration change from 0 to the set value).<br>(Ineffective in position mode). \| 1 ~ 15000 (1ms)<br>1 = not in use \| 1 \| A \| |
| bvp-com-en | 20 | 572 | 01-04 No load full speed 0103h 3D03h Motor full speed when rated voltage is applied. 4188 C S | \| 01-04 \| No load full speed \| 0103h \| 3D03h[中英版不一致：zh p20 = 0103h and 0113h; 3D03h and 3D13h；en p20 = 0103h; 3D03h] \| Motor full speed when rated voltage is applied.<br>0 ~ 65535 r/min \| 4188 \| C \| S \| |
| bvp-com-en | 21 | 598 | 02-02 Min speed 0201h 3E01h Only effective when parameter 01-12 is 0,2,3,5 or 6. 85 C S/D | \| 02-02 \| Min speed \| 0201h \| 3E01h \| Only effective when parameter 01-12 is 0,2,3,5 or 6.<br>Speed lower limit when set by analog / pulse input.<br>Encoder model: 1 ~ 10,000 r/min<br>Hall model: 60 ~ 10,000 r/min[中英版不一致：zh p21 = 60 ~ 10,000 r/min；en p21 = Encoder model 1 ~ 10,000; Hall model 60 ~ 10,000 r/min] \| 85 \| C \| S/D \| |
| bvp-com-en | 21 | 599 | 02-03 Analog ACC/DEC time 0202h 3E02h The max setting for ACC/DEC time set by analog 1000 C S/D | \| 02-03 \| Analog ACC/DEC time max (Reserved) \| 0202h \| 3E02h \| The max setting for ACC/DEC time set by analog input. Time in msec for 3000r/min or 100% duty change (Range 100 ~ 15,000 msec).[中英版不一致：zh p21 = 1 ~ 15,000 ms；en p21 = 100 ~ 15,000 msec] \| 1000 \| C \| S/D \| |
| bvp-com-en | 21 | 600 | 02-04 Analog ACC/DEC time 0203h 3E03h The min setting for ACC/DEC time set by analog 1000 C S/D | \| 02-04 \| Analog ACC/DEC time min (Reserved) \| 0203h \| 3E03h \| The min setting for ACC/DEC time set by analog input. Time in msec for 3000r/min or 100% duty change (Range 100 ~ 15,000 msec).[中英版不一致：zh p21 = 1 ~ 15,000 ms；en p21 = 100 ~ 15,000 msec] \| 1000 \| C \| S/D \| |
| bvp-com-en | 31 | 833 | Default range(unit) : -4000 to 4000 (r/min) | Default range(unit) : -4000 to 4000 (r/min)[中英版不一致：zh p32 = unsigned int (16 bits), 0 ~ 4000 r/min；en p31 = signed int (16 bits), -4000 to 4000 r/min] |
| bvp-com-en | 40 | 1170 | SVOFF 07h 7 Servo off (can reset alarms) 0 | \| 07h \| 7 \| SVOFF \| Servo off (can reset alarms) \| Parameter 01-10 is not 0[中英版不一致：zh p40 = parameter 01-10 / 01-26 not 0；en p40 = parameter 01-10 not 0] \| 0 \| |
| bvp-com-en | 40 | 1171 | Parameter 01-10 is not | \| 08h \| 8 \| ALM-RST \| Reset alarm. \| Parameter 01-10 is not 0[中英版不一致：zh p40 = parameter 01-10 / 01-26 not 0；en p40 = parameter 01-10 not 0] \| 0 \| |
| bvp-com-en | 41 | 1185 | 8: SLIGHT-POS-KEEPING | \| 0 \| Motor status \| Motor status<br>0: STOP<br>2: RUN<br>3: EBRAKE<br>4: FREE<br>5: FAULT<br>6: WAIT/INHIBIT<br>7: MOVING(SERVO ON)<br>8: SLIGHT-POS-KEEPING<br>9: STO[中英版不一致：zh p40 = 0 ~ 8 (ends at 8: SLIGHT-POS-KEEPING)；en p41 = 0 ~ 9 (adds 9: STO)] \| |
| bvp-com-zh | 4 | 68 | 使用 RTU 協定，實際的傳送等待時間為 C3.5 + 指令處理時間 + 傳送等待時間(Tb2)。 | \| Tb2 \| 傳送等待時間 \| 從接收主站詢問後，從站開始回覆應答為止的時間，約為 3 ~ 5 ms[中英版不一致：zh p4 = about 3 ~ 5 ms；en p3 = "about 3 ~ 3ms"]。<br>使用 RTU 協定，實際的傳送等待時間為 C3.5 + 指令處理時間 + 傳送等待時間(Tb2)。 \| |
| bvp-com-zh | 4 | 69 | Tb3 Broadcast 間隔 Broadcast 時，每次詢問間隔需求。靜止間隔(C3.5) + 10 ms 以上的時間。 | \| Tb3 \| Broadcast 間隔 \| Broadcast 時，每次詢問間隔需求。靜止間隔(C3.5) + 10 ms 以上[中英版不一致：zh p4 = C3.5 + 10 ms or more；en p3 = C3.5 plus 5ms]的時間。 \| |
| bvp-com-zh | 5 | 86 | 03h 讀取器存器資料(最多 32 筆) X | \| 03h \| 讀取器存器資料(最多 32 筆[中英版不一致：zh p5, 8 = up to 32；en p4, 7 = up to 16]) \| X \| |
| bvp-com-zh | 5 | 88 | 10h (16) 寫入多個寄存計資料(最多 32 筆) O | \| 10h (16) \| 寫入多個寄存計資料(最多 32 筆[中英版不一致：zh p5, 10 = up to 32；en p4, 9 = up to 16]) \| O \| |
| bvp-com-zh | 8 | 168 | 讀取寄存器資料(16 bits)。最多可讀取 32 個連續的寄存器 (16 x 32 bits)。請同時讀取資料的上位與下位。 | 讀取寄存器資料(16 bits)。最多可讀取 32 個連續的寄存器[中英版不一致：zh p5, 8 = up to 32；en p4, 7 = up to 16] (16 x 32 bits)。請同時讀取資料的上位與下位。 |
| bvp-com-zh | 8 | 188 | CRC-16 的計算結果 | \| CRC (上位) \| 4Fh[中英版不一致：zh p8 = 0300h / 0301h; CRC C4h 4Fh；en p7 = 0308h / 0309h; CRC 45h 8Dh] \| CRC-16 的計算結果 \| |
| bvp-com-zh | 9 | 223 | CRC-16 的計算結果 | \| CRC (上位) \| CRC (上位) \| 93h[中英版不一致：zh p9 = 3F00h; CRC 85h 93h (query and response)；en p8 = 3F08h; CRC 04h 51h] \| CRC-16 的計算結果 \| |
| bvp-com-zh | 10 | 239 | 將資料寫入數個連續的位址。最多能夠寫入 32 個位址。請同時寫入資料的上位與下位。 | 將資料寫入數個連續的位址。最多能夠寫入 32 個位址[中英版不一致：zh p5, 10 = up to 32；en p4, 9 = up to 16]。請同時寫入資料的上位與下位。 |
| bvp-com-zh | 10 | 272 | CRC-16 的計算結果 | \| CRC (上位) \|  \| 0Ah[中英版不一致：zh p10, 11 = 3F00h..3F03h (low bytes 00h..03h); query CRC 6Ch 0Ah; response CRC CDh EDh；en p9, 10 = 3F08h..3F0Bh (low bytes 08h..0Bh); query CRC 8Dh D5h; response CRC 4Ch 2Fh] \| CRC-16 的計算結果 \| |
| bvp-com-zh | 11 | 286 | CRC-16 的計算結果 | \| CRC (上位) \| CRC (上位) \| EDh[中英版不一致：zh p10, 11 = 3F00h..3F03h (low bytes 00h..03h); query CRC 6Ch 0Ah; response CRC CDh EDh；en p9, 10 = 3F08h..3F0Bh (low bytes 08h..0Bh); query CRC 8Dh D5h; response CRC 4Ch 2Fh] \| CRC-16 的計算結果 \| |
| bvp-com-zh | 12 | 298 | NA NET-X14 NET-X13 NET-X12 NET-X11 NET-X10 NET-X9 NET-X8 | \| 1400h \| Bit 15<br>NA[中英版不一致：zh p12 = NA；en p11 = NET-X15]<br>Bit 14<br>NET-X14<br>Bit 13<br>NET-X13<br>Bit 12<br>NET-X12<br>Bit 11<br>NET-X11<br>Bit 10<br>NET-X10<br>Bit 9<br>NET-X9<br>Bit 8<br>NET-X8 \| Bit 7<br>NET-X7<br>Bit 6<br>NET-X6<br>Bit 5<br>NET-X5<br>Bit 4<br>NET-X4<br>Bit 3<br>NET-X3<br>Bit 2<br>NET-X2<br>Bit 1<br>NET-X1<br>Bit 0<br>NET-X0 \|  \| |
| bvp-com-zh | 13 | 334 | 點狀態 Bit Bit0=X1, Bit1=X2, Bit2=X3, Bit3=X4, Bit4= X5(DIO1), Bit5= X6(KEY-IN), 1 = ON | \| 0008h \| 09 \| 3 \| 直接 IO 輸入(Xn)點狀態 Bit \| 顯示直接 IO 輸入點的狀態 Bit Field 形式<br>Bit0=X1, Bit1=X2, Bit2=X3, Bit3=X4, Bit4= X5(DIO1), Bit5= X6(KEY-IN), Bit6=X7(A1X), Bit7=X8(A2X), Bit8=X9(XH1), Bit9=X10(XH2), Bit10=X11(STO1), Bit11=X12(STO2), Bit13~Bit15=保留[中英版不一致：zh p13 = Bit0=X1 ... Bit3=X4, Bit4=X5(DIO1), Bit5=X6(KEY-IN), Bit6=X7(A1X), Bit7=X8(A2X), Bit8=X9(XH1), Bit9=X10(XH2), Bit10=X11(STO1), Bit11=X12(STO2), Bit13~15 reserved；en p12 = Bit0=X1, Bit1=X2, Bit2=A0X, Bit3=A1X, Bit4=XH0, Bit5=XH1, Bit6=XH2, Bit7=XH3, Bit8=STO1, Bit9=STO2, Bit10~15 reserved] \| 0 = OFF<br>1 = ON \| |
| bvp-com-zh | 14 | 356 | 2 當前指令位置 當前指令位置 Pos / Reg(L)，由 02-14 設定格式。 0 ~ 65535 | \| 000Dh \| 14 \| 2 \| 當前指令位置 Pos \| 當前指令位置 Pos / Reg(L)，由 02-14 設定格式。 \| 0 ~ 65535[中英版不一致：zh p14 = "current command position Index" / "Pos", range 0 ~ 65535；en p13 = Reserved, range -] \| |
| bvp-com-zh | 15 | 399 | 9 SLIGHT-POS- 簡易位置保持中，馬達以最大到 50%額定輸出來保持位置。 釋放(通電) | \| 9 \| SLIGHT-POS-KEEPING[中英版不一致：zh p15 = state number 9 = SLIGHT-POS-KEEPING; no STO row；en p14 = 8 = SLIGHT-POS-KEEPING; 9 = STO (new row)] \| 簡易位置保持中，馬達以最大到 50%額定輸出來保持位置。(當 01-15 設定為 2 時) \| 釋放(通電) \| |
| bvp-com-zh | 19 | 503 | 04-05 ~ M1 數位緩加速時間 No.0 0404h ~ 4004h ~ 軸 1 速度控制時，S 曲線設 1 ~ 15000 1 A | \| 04-05 ~ 04-08 \| M1 數位緩加速時間 No.0 ~ M1 數位緩加速時間 No.3 \| 0404h ~ 0407h \| 4004h ~ 4007h[中英版不一致：zh p19 = ID 04-05 ~ 04-08; 0404h ~ 0407h; 4004h ~ 4007h (same ID and addresses as DEC Time)；en p19 = ID 04-09 ~ 04-12; 0408h ~ 040Bh; 4008h ~ 400Bh] \| 軸 1 速度控制時，S 曲線設定。加速度變化時間。(位置控制無效) \| 1 ~ 15000 (1=1ms)<br>設為 1 時無效 \| 1 \| A \| |
| bvp-com-zh | 20 | 513 | 01-04 無載全轉速 0103h 3D03h 馬達無負載時，給予額定電壓的轉速(參考值)。 4188 C S | \| 01-04 \| 無載全轉速 \| 0103h<br>0113h \| 3D03h<br>3D13h[中英版不一致：zh p20 = 0103h and 0113h; 3D03h and 3D13h；en p20 = 0103h; 3D03h] \| 馬達無負載時，給予額定電壓的轉速(參考值)。<br>0 ~ 65535 r/min \| 4188 \| C \| S \| |
| bvp-com-zh | 21 | 540 | 02-02 調速下限 0201h 3E01h 僅在參數 01-12 設定為 0, 2,3,5,6 時有效。 85 C S/D | \| 02-02 \| 調速下限 \| 0201h \| 3E01h \| 僅在參數 01-12 設定為 0, 2,3,5,6 時有效。<br>類比(模擬量)/脈波輸入轉速設定下限(單位 r/min)<br>60 ~ 10,000[中英版不一致：zh p21 = 60 ~ 10,000 r/min；en p21 = Encoder model 1 ~ 10,000; Hall model 60 ~ 10,000 r/min] \| 85 \| C \| S/D \| |
| bvp-com-zh | 21 | 541 | (保留參數) 3000r/min 或 100% Duty 的變化時間 1 ~ 15,000 | \| 02-03 \| 調加/減速時間上限(保留參數) \| 0202h \| 3E02h \| 類比(模擬量)加/減速時間設定上限(單位 ms)<br>3000r/min 或 100% Duty 的變化時間 1 ~ 15,000[中英版不一致：zh p21 = 1 ~ 15,000 ms；en p21 = 100 ~ 15,000 msec] \| 1000 \| C \| S/D \| |
| bvp-com-zh | 21 | 542 | (保留參數) 3000r/min 或 100% Duty 的變化時間 1 ~ 15,000 | \| 02-04 \| 調加/減速時間下限(保留參數) \| 0203h \| 3E03h \| 類比(模擬量)加/減速時間設定下限(單位 ms)<br>3000r/min 或 100% Duty 的變化時間 1 ~ 15,000[中英版不一致：zh p21 = 1 ~ 15,000 ms；en p21 = 100 ~ 15,000 msec] \| 1000 \| C \| S/D \| |
| bvp-com-zh | 32 | 815 | 出廠設定範圍(單位) : 0 ～ 4000 (r/min) | 出廠設定範圍(單位) : 0 ～ 4000 (r/min)[中英版不一致：zh p32 = unsigned int (16 bits), 0 ~ 4000 r/min；en p31 = signed int (16 bits), -4000 to 4000 r/min] |
| bvp-com-zh | 40 | 1142 | 馬達不使能 (Servo off) 參數 01-10 / 01-26 設 | \| SVOFF \| 07h \| 7 \| 馬達不使能 (Servo off)<br>可 Reset 報警 \| 參數 01-10 / 01-26 設定不是 0[中英版不一致：zh p40 = parameter 01-10 / 01-26 not 0；en p40 = parameter 01-10 not 0] \| 0 \| |
| bvp-com-zh | 40 | 1143 | ALM-RST 08h 8 異常(報警)解除 0 | \| ALM-RST \| 08h \| 8 \| 異常(報警)解除 \| 參數 01-10 / 01-26 設定不是 0[中英版不一致：zh p40 = parameter 01-10 / 01-26 not 0；en p40 = parameter 01-10 not 0] \| 0 \| |
| bvp-com-zh | 40 | 1152 | 8: SLIGHT-POS-KEEPING (簡易位置保持中) | \| 0 \| 馬達狀態 \| 馬達狀態<br>0: STOP<br>2: RUN<br>3: EBRAKE<br>4: FREE<br>5: FAULT<br>6: WAIT/INHIBIT<br>7: MOVING(SERVO ON)<br>8: SLIGHT-POS-KEEPING[中英版不一致：zh p40 = 0 ~ 8 (ends at 8: SLIGHT-POS-KEEPING)；en p41 = 0 ~ 9 (adds 9: STO)] (簡易位置保持中) \| |
| bvp-ss-en | 1 | 52 | 3 SINK logic digital inputs (Y1, Y2, 3) XH2 shared the same pin with Y3. | \| Outputs Specifications \| 3 SINK logic digital inputs (Y1, Y2, 3)[手冊不一致：printed 3; elsewhere on p1 gives Y3] XH2 shared the same pin with Y3.<br>Internal 5VDC 3mA \\| External 5 to 60VDC 25mA (on voltage <0.5VDC). \| |
| bvp-ss-en | 4 | 261 | A2X 2 ／ 0 - 5 V | \| CN3 \| 2 \| A2X \| 0 - 5 V [中英版不一致：zh p4 = 0-5V and 0 - 10 V (A1X, A2X)；en p4 = 0-5V only (A1X, A2X); no 0-10 V] \| |
| bvp-ss-en | 6 | 332 | 7 Motor startup failed Error in EEPROM data (Can NOT be reset by ALM-RST). | \| 7 \| Motor startup failed \| Error in EEPROM data (Can NOT be reset by ALM-RST). [手冊不一致：printed "Error in EEPROM data (Can NOT be reset by ALM-RST)."; zh p6 code 7 gives "馬達無法起動。馬達動力 UVW 連接不良。"] \| |
| bvp-ss-en | 6 | 333 | 8 EEP data error The motor temperature is too high. Or parameter 01-06 setting incorrect. | \| 8 \| EEP data error \| The motor temperature is too high. Or parameter 01-06 setting incorrect. [手冊不一致：printed "The motor temperature is too high. Or parameter 01-06 setting incorrect."; zh p6 code 8 gives "EEP 內部資料錯誤(無法使用 ALM-RST 解除)。"] \| |
| bvp-ss-en | 6 | 334 | 10 Motor overheat Motor operation speed is over the parameter 05-03 setting. | \| 10 \| Motor overheat \| Motor operation speed is over the parameter 05-03 setting. [手冊不一致：printed "Motor operation speed is over the parameter 05-03 setting."; zh p6 code 10 gives "馬達溫度過高(馬達過溫輸入端子為作動狀態)。"] \| |
| bvp-ss-en | 6 | 335 | (2) Encoder position overflow. Reset the position with CS command before ALM-RST. | \| 12 \| Over-speed \| (1) Encoder not connected (Can NOT be reset by ALM-RST).<br>(2) Encoder position overflow. Reset the position with CS command before ALM-RST. [手冊不一致：printed "(1) Encoder not connected (Can NOT be reset by ALM-RST). (2) Encoder position overflow. Reset the position with CS command before ALM-RST."; zh p6 code 12 gives "馬達轉速超過所設定的上限。"] \| |
| bvp-ss-en | 6 | 336 | 13 Encoder error Error in EEPROM data (Can NOT be reset by ALM-RST). | \| 13 \| Encoder error \| Error in EEPROM data (Can NOT be reset by ALM-RST).[中英版不一致：zh p6 = 7 起動失敗: UVW 連接不良; 8 EEP 資料錯誤: EEP 內部資料錯誤; 10 馬達過溫: 馬達溫度過高; 12 過速度: 轉速超過設定上限; 13 Encoder 錯誤: Encoder 未連接 / 位置 Overflow；en p6 = 7 startup failed: "Error in EEPROM data"; 8 EEP data error: "motor temperature too high, or parameter 01-06 incorrect"; 10 Motor overheat: "speed over parameter 05-03"; 12 Over-speed: "Encoder not connected / overflow"; 13 Encoder error: "Error in EEPROM data"] [手冊不一致：printed "Error in EEPROM data (Can NOT be reset by ALM-RST)."; zh p6 code 13 gives "(1) Encoder 未連接，無法使用 ALM-RST 解除。(2) Encoder 位置超過範圍(Overflow)。使用 ALM-RST 解除前須先下 CS 指令重置當前的位置。"] \| |
| bvp-ss-zh | 1 | 33 | 過壓放電 73VDC (可調整)，2Amax，外接回生電阻依系統電源與慣量而定。 | \| 過壓放電 \| 73VDC (可調整)，2Amax[手冊不一致：同類電流值表述不一致]，外接回生電阻依系統電源與慣量而定。 \| |
| bvp-ss-zh | 2 | 64 | 過壓放電功能(電阻外接於 POUT2，3Amax) | \| 運轉功能 \| 開環控制、轉速控制、位置控制、轉矩限制、簡易位置保持(霍爾機種)<br>過壓放電功能(電阻外接於 POUT2，3Amax)[手冊不一致：同類電流值表述不一致] \| |
| bvp-ss-zh | 4 | 282 | XH2- 9 | \| 9 \| XH2-[手冊不一致：同圖 XH1~XH2 差動5V 群組的差動- 接 pin 8；p3 表 XH2- 為 pin 9] \|  \| |
| bvp-ss-zh | 4 | 297 | 差動- 8 | \| 8 \| 差動-[手冊不一致：同圖外部24V 群組 XH2- 接 pin 9；p3 表 XH2- 為 pin 9] \| |
| bvp-ss-zh | 4 | 306 | 0 - 5 V or 0 - 10 V | 0 - 5 V or 0 - 10 V[中英版不一致：zh p4 = 0-5V and 0 - 10 V (A1X, A2X)；en p4 = 0-5V only (A1X, A2X); no 0-10 V] |
| bvp-ss-zh | 4 | 332 | 0 - 5 V or 0 - 10 V | 0 - 5 V or 0 - 10 V[中英版不一致：zh p4 = 0-5V and 0 - 10 V (A1X, A2X)；en p4 = 0-5V only (A1X, A2X); no 0-10 V] |
| bvp-ss-zh | 6 | 396 | 閃爍 13 次 13 Encoder 錯誤 (2) Encoder 位置超過範圍(Overflow)。使用 ALM-RST 解除前須先下 CS 指令重置當 | \| 閃爍 13 次 \| 13 \| Encoder 錯誤 \| (1) Encoder 未連接，無法使用 ALM-RST 解除。<br>(2) Encoder 位置超過範圍(Overflow)。使用 ALM-RST 解除前須先下 CS 指令重置當前的位置。[中英版不一致：zh p6 = 7 起動失敗: UVW 連接不良; 8 EEP 資料錯誤: EEP 內部資料錯誤; 10 馬達過溫: 馬達溫度過高; 12 過速度: 轉速超過設定上限; 13 Encoder 錯誤: Encoder 未連接 / 位置 Overflow；en p6 = 7 startup failed: "Error in EEPROM data"; 8 EEP data error: "motor temperature too high, or parameter 01-06 incorrect"; 10 Motor overheat: "speed over parameter 05-03"; 12 Over-speed: "Encoder not connected / overflow"; 13 Encoder error: "Error in EEPROM data"] \| |
| canopen-en | 64 | 2050 | 03h Read/Write unsigne16 0Ah InhibitTime( unit:0.1us ) | \| 1400h \| RPDO1 parameter \| 03h \| Read/Write \| unsigne16 \| 0Ah \| InhibitTime( unit:0.1us )[手冊不一致：p65 TPDO rows print unit 0.1ms]<br>No use for RPDO \| |
| canopen-en | 65 | 2086 | 03h Read/Write unsigne16 0Ah InhibitTime( unit:0.1ms ) | \| 1800h \| TPDO1 parameter \| 03h \| Read/Write \| unsigne16 \| 0Ah \| InhibitTime( unit:0.1ms )[手冊不一致：p64 RPDO rows print unit 0.1us] \| |
| dev-com-en | 3 | 76 | The time after the slave switches its communication line to the transmission mode upon receiving a | \| Tb2 \| Transmission waiting time \| The time after the slave switches its communication line to the transmission mode upon receiving a query from the master. It is about 3 ~ 3ms[手冊疑似錯誤：appears wrong (notes)][中英版不一致：zh p3 = about 3 ~ 5 ms；en p3 = about 3 ~ 3ms].<br>In Modbus RTU, the actual transmission waiting time is the C3.5 + processing time + Tb2. \| |
| dev-com-en | 3 | 77 | The minimum interval between the broadcasting query and the next query. A time equal to or longer | \| Tb3 \| Broadcasting interval \| The minimum interval between the broadcasting query and the next query. A time equal to or longer than the silent interval (C3.5) plus 5ms[中英版不一致：zh p3 = C3.5 + 10 ms or more；en p3 = C3.5 + 5ms] is required. \| |
| dev-com-en | 4 | 102 | 03h Read from holding registers (1 to 16). No | \| 03h \| Read from holding registers (1 to 16)[中英版不一致：zh p4 = up to 32；en p4 = 1 to 16]. \| No \| |
| dev-com-en | 4 | 104 | 10h (16) Write to multiple holding registers (1 to 16). Yes | \| 10h (16) \| Write to multiple holding registers (1 to 16)[中英版不一致：zh p4 = up to 32；en p4 = 1 to 16]. \| Yes \| |
| dev-com-en | 7 | 212 | The function code to read holding registers. Up to 16 successive registers (16x16bits) can be read in one query. | The function code to read holding registers. Up to 16 successive registers (16x16bits)[中英版不一致：zh p7 = up to 32 consecutive (16 x 32 bits)；en p7 = up to 16 successive (16x16bits)] can be read in one query. |
| dev-com-en | 7 | 232 | The register address to start reading from. | \| Data \| Register address (lower) \| 08h[中英版不一致：zh p7 = 0300h (addr bytes 03h 00h)；en p7 = 0308h (addr bytes 03h 08h)] \| The register address to start reading from. \| |
| dev-com-en | 7 | 236 | Calculated CRC-16. | \| CRC (upper) \| CRC (upper) \| 8Dh[中英版不一致：zh p7 = C4h (lower), 4Fh (upper)；en p7 = 45h (lower), 8Dh (upper)] \| Calculated CRC-16. \| |
| dev-com-en | 8 | 265 | Digital speed No.0 RAM (lower) 08h 2Ch | \| Digital speed No.0 RAM (lower) \| 08h[中英版不一致：zh p8 = 3F00h；en p8 = 3F08h] \| 2Ch \| 300 \| |
| dev-com-en | 8 | 278 | Calculated CRC-16. | \| CRC (upper) \| CRC (upper) \| 51h[中英版不一致：zh p8 = 85h / 93h；en p8 = 04h / 51h] \| Calculated CRC-16. \| |
| dev-com-en | 8 | 291 | Calculated CRC-16. | \| CRC (upper) \| CRC (upper) \| 51h[中英版不一致：zh p8 = 85h / 93h；en p8 = 04h / 51h] \| Calculated CRC-16. \| |
| dev-com-en | 9 | 297 | The function code to write data to up to 16 successive holding registers. | The function code to write data to up to 16 successive holding registers[中英版不一致：zh p9 = up to 32 addresses；en p9 = up to 16 successive registers]. |
| dev-com-en | 9 | 321 | Register address to start writing from | \| Data \| Register address (lower) \| 08h[中英版不一致：zh p9 = 3F00h to 3F03h；en p9 = 3F08h to 3F0Bh] \| Register address to start writing from \| |
| dev-com-en | 9 | 334 | Calculated CRC-16. | \| CRC (upper) \| CRC (upper) \| D5h[中英版不一致：zh p9 = 6Ch / 0Ah；en p9 = 8Dh / D5h] \| Calculated CRC-16. \| |
| dev-com-en | 10 | 349 | Calculated CRC-16. | \| CRC (upper) \| CRC (upper) \| 2Fh[中英版不一致：zh p10 = CDh / EDh；en p10 = 4Ch / 2Fh] \| Calculated CRC-16. \| |
| dev-com-en | 15 | 506 | 9 SLIGHT-POS- The drive holds the motor position when it stops with a max of 50% rated torque Release. | \| 9 \| SLIGHT-POS-KEEPING \| The drive holds the motor position when it stops with a max of 50% rated torque when 01-15/01-13[中英版不一致：zh p15 = 01-15/01-31；en p15 = 01-15/01-13] is set to 2 (slight-position-keeping). \| Release. \| |
| dev-com-en | 18 | 575 | 4A616h | \| 4A616h[手冊疑似錯誤：PDF suspect monitor register address] \| 23 \| M2 POS(L) \| The position Pos/Reg(L) of channel 2 motor. \| 0 ~ 65535 \| |
| dev-com-en | 21 | 680 | 04-09 ~ M1 ACC Time Rate No.0 ~ 0408h ~ 4008h ~ Ch1 motor acceleration 1 ~ 15000 1 A ⏎ 04-12 M1 ACC Time Rate No.3 040Bh 400Bh change rate (time for (1ms) | \| 04-13 ~ 04-16 \| M1 DEC Time Rate No.0 ~ M1 DEC Time Rate No.3 \| 040Ch ~ 040Fh \| 400Ch ~ 400Fh \| Ch1 motor deceleration change rate (time for deceleration change from 0 to the set value).<br>(Ineffective in position mode). \| 1 ~ 15000 (1ms)[中英版不一致：zh p21 = absent (only "1 = disabled")；en p21 = 1 ~ 15000 (1ms)]<br>1 = not in use \| 1 \| A \| |
| dev-com-en | 22 | 701 | M2 Duty/Speed control 2: XH0 PFM(Pulse frequency) | \| 01-12<br>01-28 \| M1 Duty/Speed control source<br>M2 Duty/Speed control source \| 010Bh<br>011Bh \| 3D0Bh<br>3D1Bh \| 0: A1X/A2X[中英版不一致：zh p22 = A0X/A1X；en p22 = A1X/A2X] (Analog input)<br>1: Digital (Parameter Indexing)<br>2: XH0 PFM(Pulse frequency)<br>3: XH0 PWM<br>4: Multi-Drive Lite \| 0 \| C \| S/D \| |
| dev-com-en | 23 | 716 | 02-01 Max speed 0200h 3E00h Only effective when parameter 01-12/01-28 is 0,2 or 3000 C S/D | \| 02-01 \| Max speed \| 0200h \| 3E00h \| Only effective when parameter 01-12/01-28 is 0,2 or 3. Speed upper limit when set by analog / pulse input.<br>100 ~ 10,000 r/min.[中英版不一致：zh p23 = absent；en p23 = 100 ~ 10,000 r/min] \| 3000 \| C \| S/D \| |
| dev-com-en | 23 | 717 | 02-02 Min speed 0201h 3E01h Only effective when parameter 01-12/01-28 is 0,2 or 85 C S/D | \| 02-02 \| Min speed \| 0201h \| 3E01h \| Only effective when parameter 01-12/01-28 is 0,2 or 3. Speed lower limit when set by analog / pulse input.<br>Encoder model: 1 ~ 10,000 r/min<br>Hall model: 60 ~ 10,000 r/min[中英版不一致：zh p23 = absent；en p23 = encoder 1 ~ 10,000; hall 60 ~ 10,000 r/min] \| 85 \| C \| S/D \| |
| dev-com-en | 24 | 739 | 02-18 Rated Output % 0211h 3E11h Set the rated output ratio depends on the motor. 1000 D S/D/P | \| 02-18 \| Rated Output % \| 0211h \| 3E11h \| Set the rated output ratio depends on the motor.<br>500 ~ 1000 (Unit:0.1%) \| 1000[中英版不一致：zh p24 = absent (default 1000 only)；en p24 = 500 ~ 1000 (0.1%), default 1000] \| D \| S/D/P \| |
| dev-com-en | 24 | 747 | 05-01 Reserved 0500h 4100h Reserved 2 C S/D/P | \| 05-01 \| Reserved \| 0500h \| 4100h \| Reserved \| 2 \| C \| S/D/P[中英版不一致：zh p24 = - / - / -；en p24 = 2 / C / S/D/P] \| |
| dev-com-en | 27 | 801 | 06-16 Input logic 060Fh 420Fh Set the logic for input terminals, where each bit 64767 C S/D/P | \| 06-16 \| Input logic \| 060Fh \| 420Fh \| Set the logic for input terminals, where each bit corresponds to an input logic. 0: open-circuit/high-active, 1: closed-circuit/low-active<br>Bit 0: X0 logic<br>Bit 1: X1 logic<br>Bit 2: X2 (A0X) logic<br>Bit 3: X3 (A1X) logic<br>Bit 4: X4 (XH0) logic<br>Bit 5: X5 (XH1) logic<br>Bit 6: X6 (XH2) logic<br>Bit 7: X7 (XH3) logic<br>Bit 8: X8 (STO1) logic<br>Bit 9: X9 (STO2) logic<br>Bit 10~ 15: Reserved \| 64767[手冊不一致：06-16 預設值 DEV 使用手冊（中 p12／英 p11）印 65535（FFFFh），DEV 通訊手冊（中 p26／英 p27）印 64767（FCFFh，bit 8、9 即 STO1、STO2 為 0）；待工程部確認] \| C \| S/D/P \| |
| dev-com-en | 27 | 802 | 06-17 Output Y0 function 0610h 4210h The function setup of direct outputs 102 C S/D/P | \| 06-17 \| Output Y0 function \| 0610h \| 4210h \| The function setup of direct outputs<br>0: NC<br>1: SPD-OUT<br>2: ALM-OUT<br>3: BUSY-OUT<br>4: VA-OUT<br>5: EN-OUT<br>6: ALM-PULSE<br>7: BUS-ALM-PULSE<br>11: RUN-OUT<br>12: DIR-OUT<br>13: VA-OUT2<br>14: VA-EN-OUT<br><br>The functions above affect M1 channel only.<br>Function value + 100: affects channel M1 only.<br>Function value + 200: affects channel M2 only.<br>Ex: 202 is ALM-OUT for M2 only.[中英版不一致：zh p27 = "102 is ALM-OUT of axis 1"; +0 or +100 = axis 1, +200 = axis 2；en p27 = "202 is ALM-OUT for M2 only"; +100 = M1, +200 = M2] \| 102 \| C \| S/D/P \| |
| dev-com-en | 32 | 969 | The interval between queries. If this time is less than 3.5 characters long, the drive may not respond. The silent interval | \| C3.5 \| Silent interval \| The interval between queries. If this time is less than 3.5 characters long, the drive may not respond. The silent interval should be 1.75ms when the baud rate is 19200 bps[中英版不一致：zh p31 = baud rate over 19200 bps；en p32 = baud rate is 19200 bps]. (Silent intervals can be set by parameter 09-21 to make it shorter). \| |
| dev-com-en | 32 | 985 | Set by operation data register with standard Modbus | \| 0 / 1 \| Torque limit \| Set by operation data register with standard Modbus protocol. \| 0 to 200.0 %[中英版不一致：zh p31 = absent: acceleration time, deceleration time, torque limit；en p32 = 0.1 to 10.0 sec; 0.1 to 10.0 sec; 0 to 200.0 % (plus a speed (position operation) row, -4,000 to 4,000 r/min)] \| |
| dev-com-en | 33 | 997 | Default range(unit) : -4000 to 4000 (r/min) | Default range(unit) : -4000 to 4000 (r/min)[中英版不一致：zh p32 = unsigned int (16 bits), range 0 ~ 4000 r/min；en p33 = signed int (16 bits), range -4000 to 4000 r/min] |
| dev-com-en | 40 | 1379 | Set by operation data register with standard Modbus protocol. 0.1 to 10.0 sec | \| 16 bits \| Deceleration time \| Set by operation data register with standard Modbus protocol. \| 0.1 to 10.0 sec[中英版不一致：zh p38 = "to 10.0 sec" (lower bound 0.1 not printed)；en p40 = 0.1 to 10.0 sec]<br>(3000 to 0r/min) \| |
| dev-com-en | 44 | 1549 | Echo-BITF1 (upper) 00h ／ Echo-BITF1 (lower) 23h ／ 0000 0000 0011b | \| Data \| Echo-BITF1 (upper) \| 00h \| 0000 0000 0011b[手冊疑似錯誤：PDF suspect Echo-BITF1 bit string][手冊不一致：printed 0000 0000 0011b; Data 23h gives 0000 0010 0011b]<br>Return motor state, hall count, and main voltage. \| |
| dev-com-en | 44 | 1550 | Echo-BITF1 (upper) 00h ／ Echo-BITF1 (lower) 23h ／ 0000 0000 0011b | \| Data \| Echo-BITF1 (lower) \| 23h \| 0000 0000 0011b[手冊疑似錯誤：PDF suspect Echo-BITF1 bit string][手冊不一致：printed 0000 0000 0011b; Data 23h gives 0000 0010 0011b]<br>Return motor state, hall count, and main voltage. \| |
| dev-com-en | 46 | 1635 | M2 0031h 4A01h | \| M2 \| 0031h[中英版不一致：zh p45 = 0013h；en p46 = 0031h] \| 4A01h[中英版不一致：zh p45 = absent (only 0003h / 0013h listed)；en p46 = M1 4601h, M2 4A01h] \| |
| dev-com-zh | 3 | 63 | 使用 RTU 協定，實際的傳送等待時間為 C3.5 + 指令處理時間 + 傳送等待時間(Tb2)。 | \| Tb2 \| 傳送等待時間 \| 從接收主站詢問後，從站開始回覆應答為止的時間，約為 3 ~ 5 ms[中英版不一致：zh p3 = about 3 ~ 5 ms；en p3 = about 3 ~ 3ms]。<br>使用 RTU 協定，實際的傳送等待時間為 C3.5 + 指令處理時間 + 傳送等待時間(Tb2)。 \| |
| dev-com-zh | 3 | 64 | Tb3 Broadcast 間隔 Broadcast 時，每次詢問間隔需求。靜止間隔(C3.5) + 10 ms 以上的時間。 | \| Tb3 \| Broadcast 間隔 \| Broadcast 時，每次詢問間隔需求。靜止間隔(C3.5) + 10 ms 以上的時間[中英版不一致：zh p3 = C3.5 + 10 ms or more；en p3 = C3.5 + 5ms]。 \| |
| dev-com-zh | 4 | 84 | 03h 讀取器存器資料(最多 32 筆) X | \| 03h \| 讀取器存器資料(最多 32 筆[中英版不一致：zh p4 = up to 32；en p4 = 1 to 16]) \| X \| |
| dev-com-zh | 4 | 86 | 10h (16) 寫入多個寄存計資料(最多 32 筆) O | \| 10h (16) \| 寫入多個寄存計資料(最多 32 筆[中英版不一致：zh p4 = up to 32；en p4 = 1 to 16]) \| O \| |
| dev-com-zh | 7 | 180 | 讀取寄存器資料(16 bits)。最多可讀取 32 個連續的寄存器 (16 x 32 bits)。請同時讀取資料的上位與下位。 | 讀取寄存器資料(16 bits)。最多可讀取 32 個連續的寄存器 (16 x 32 bits)[中英版不一致：zh p7 = up to 32 consecutive (16 x 32 bits)；en p7 = up to 16 successive (16x16bits)]。請同時讀取資料的上位與下位。 |
| dev-com-zh | 7 | 202 | CRC-16 的計算結果 | \| CRC (上位) \| CRC (上位) \| 4Fh[中英版不一致：zh p7 = C4h (lower), 4Fh (upper)；en p7 = 45h (lower), 8Dh (upper)] \| CRC-16 的計算結果 \| |
| dev-com-zh | 7 | 211 | 起點寄存器位址的資料值 (上位) 0Bh | \| 資料 \| 起點寄存器位址的資料值 (上位) \| 0Bh \| 寄存器位址 0300h[中英版不一致：zh p7 = 0300h (addr bytes 03h 00h)；en p7 = 0308h (addr bytes 03h 08h)] 得讀取值<br>BB8h = 3000 \| |
| dev-com-zh | 8 | 237 | 執行寫入的寄存器位址 | \| 資料 \| 寄存器位址(下位) \| 00h[中英版不一致：zh p8 = 3F00h；en p8 = 3F08h] \| 執行寫入的寄存器位址 \| |
| dev-com-zh | 8 | 241 | CRC-16 的計算結果 | \| CRC (上位) \| CRC (上位) \| 93h[中英版不一致：zh p8 = 85h / 93h；en p8 = 04h / 51h] \| CRC-16 的計算結果 \| |
| dev-com-zh | 8 | 254 | CRC-16 的計算結果 | \| CRC (上位) \| CRC (上位) \| 93h[中英版不一致：zh p8 = 85h / 93h；en p8 = 04h / 51h] \| CRC-16 的計算結果 \| |
| dev-com-zh | 9 | 259 | 將資料寫入數個連續的位址。最多能夠寫入 32 個位址。請同時寫入資料的上位與下位。 | 將資料寫入數個連續的位址。最多能夠寫入 32 個位址[中英版不一致：zh p9 = up to 32 addresses；en p9 = up to 16 successive registers]。請同時寫入資料的上位與下位。 |
| dev-com-zh | 9 | 291 | 起點寄存器位址+3 的寫入值 (上位) 02h | \| 資料 \| 起點寄存器位址+3 的寫入值 (上位) \| 02h \| 寄存器位址 3F03h[中英版不一致：zh p9 = 3F00h to 3F03h；en p9 = 3F08h to 3F0Bh] 的寫入值 \| |
| dev-com-zh | 9 | 294 | CRC-16 的計算結果 | \| CRC (上位) \| CRC (上位) \| 0Ah[中英版不一致：zh p9 = 6Ch / 0Ah；en p9 = 8Dh / D5h] \| CRC-16 的計算結果 \| |
| dev-com-zh | 10 | 308 | CRC-16 的計算結果 | \| CRC (上位) \| CRC (上位) \| EDh[中英版不一致：zh p10 = CDh / EDh；en p10 = 4Ch / 2Fh] \| CRC-16 的計算結果 \| |
| dev-com-zh | 13 | 398 | 0012h 19 0 to 3 M1 當前轉速 軸 1 馬達轉速。 0 ~ 65535 r/min | \| 0012h[手冊不一致：名稱與序列不符；各處照原文保留] \| 19 \| 0 to 3 \| M1 當前轉速 \| 軸 1 馬達轉速。 \| 0 ~ 65535 r/min \| |
| dev-com-zh | 15 | 453 | 8 SLIGHT-POS- 簡易位置保持中，馬達以最大到 50%額定輸出來保持位置。 釋放(通電) | \| 8 \| SLIGHT-POS-KEEPING \| 簡易位置保持中，馬達以最大到 50%額定輸出來保持位置。<br>(當 01-15/01-31 設定為 2 時)[中英版不一致：zh p15 = 01-15/01-31；en p15 = 01-15/01-13] \| 釋放(通電) \| |
| dev-com-zh | 18 | 518 | 4615h 22 M2 當前位置 軸 2 當前位置 Index / Reg(H) 0 ~ 65535 | \| 4615h[手冊不一致：與 M2 暫存器序列不一致；各處照原文保留] \| 22 \| M2 當前位置 Index \| 軸 2 當前位置 Index / Reg(H) \| 0 ~ 65535 \| |
| dev-com-zh | 18 | 519 | 4A16h | \| 4A16h \| 23 \| M2 當前位置 Pos \| 軸 2 當前位置 Pos / Reg(L) \| 0 ~ 65535 \| |
| dev-com-zh | 21 | 608 | 04-13 ~ M1 數位緩減速時間 No.0 040Ch ~ 400Ch ~ 軸 1 速度控制時，S 曲線設 設為 1 時無效 1 A | \| 04-13 ~<br>04-16 \| M1 數位緩減速時間 No.0<br>~<br>M1 數位緩減速時間 No.3 \| 040Ch ~<br>040Fh \| 400Ch ~<br>400Fh \| 軸 1 速度控制時，S 曲線設定。減速度變化時間。<br>(位置控制無效) \| 設為 1 時無效[中英版不一致：zh p21 = absent (only "1 = disabled")；en p21 = 1 ~ 15000 (1ms)] \| 1 \| A \| |
| dev-com-zh | 22 | 628 | 4: 通訊 Multi-Drive Lite | \| 01-12<br>01-28 \| M1 Duty/調速方法<br>M2 Duty/調速方法 \| 010Bh<br>011Bh \| 3D0Bh<br>3D1Bh \| 0: A0X/A1X[中英版不一致：zh p22 = A0X/A1X；en p22 = A1X/A2X] (類比/模擬量電壓)<br>1: 數位設定(參數)<br>2: XH0 PFM(脈波頻率)<br>3: XH0 PWM(脈波寬度)<br>4: 通訊 Multi-Drive Lite \| 0 \| C \| S/D \| |
| dev-com-zh | 23 | 642 | 01-30 M2 信號低於閥值行為 011Dh 3D1Ch 0: 馬達停止 | \| 02-01 \| 調速上限[中英版不一致：zh p23 = absent；en p23 = 100 ~ 10,000 r/min] \| 0200h \| 3E00h \| 類比(模擬量)/脈波輸入轉速設定上限(單位 r/min) \| 3000 \| C \| S/D \| |
| dev-com-zh | 23 | 643 | 01-30 M2 信號低於閥值行為 011Dh 3D1Ch 0: 馬達停止 | \| 02-02 \| 調速下限[中英版不一致：zh p23 = absent；en p23 = encoder 1 ~ 10,000; hall 60 ~ 10,000 r/min] \| 0201h \| 3E01h \| 類比(模擬量)/脈波輸入轉速設定下限(單位 r/min) \| 85 \| C \| S/D \| |
| dev-com-zh | 24 | 664 | 02-18 功率輸出額度 0211h 3E11h 依搭配馬達調整額定輸出功率 (單位: 0.1%) 1000 D S/D/P | \| 02-18 \| 功率輸出額度 \| 0211h \| 3E11h \| 依搭配馬達調整額定輸出功率 (單位: 0.1%) \| 1000[中英版不一致：zh p24 = absent (default 1000 only)；en p24 = 500 ~ 1000 (0.1%), default 1000] \| D \| S/D/P \| |
| dev-com-zh | 24 | 671 | 05-01 保留 0500h 4100h 保留 - - - | \| 05-01 \| 保留 \| 0500h \| 4100h \| 保留 \| - \| - \| -[中英版不一致：zh p24 = - / - / -；en p24 = 2 / C / S/D/P] \| |
| dev-com-zh | 26 | 715 | 06-16 輸入作動邏輯 060Fh 420Fh 設定輸入功能作動(ON)的邏輯，設定值轉化為 2 64767 C S/D/P | \| 06-16 \| 輸入作動邏輯 \| 060Fh \| 420Fh \| 設定輸入功能作動(ON)的邏輯，設定值轉化為 2進位制後，每個 bit 對應一個輸入作動邏輯。<br>Bit 0: X0 作動邏輯<br>Bit 1: X1 作動邏輯<br>Bit 2: A0X 作動邏輯<br>Bit 3: A1X 作動邏輯<br>Bit 4: XH0 作動邏輯<br>Bit 5: XH1 作動邏輯<br>Bit 6: XH2 作動邏輯<br>Bit 7: XH3 作動邏輯<br>Bit 8: STO1<br>Bit 9: STO2<br>Bit 10~ 15:保留 \| 64767[手冊不一致：06-16 預設值 DEV 使用手冊（中 p12／英 p11）印 65535（FFFFh），DEV 通訊手冊（中 p26／英 p27）印 64767（FCFFh，bit 8、9 即 STO1、STO2 為 0）；待工程部確認] \| C \| S/D/P \| |
| dev-com-zh | 27 | 725 | 06-22 輸出 Y5 (YH3)功能 0615h 4215h 6: ALM-PULSE 201 C S/D/P | \| 06-22 \| 輸出 Y5 (YH3)功能 \| 0615h \| 4215h \| 直接輸出 Y0~Y1 接點的功能設置。<br>高速直接輸出 YH0~YH3 接點的功能設置。<br>0: NC<br>1: SPD-OUT<br>2: ALM-OUT<br>3: BUSY-OUT<br>4: VA-OUT<br>5: EN-OUT<br>6: ALM-PULSE<br>7: BUS-ALM-PULSE<br>11: RUN-OUT<br>12: DIR-OUT<br>13: VA-OUT2<br>14: VA-EN-OUT<br>以上設定 +0 或+100 為軸 1 輸出<br>設定 +200 為軸 2 輸出<br>EX: 102 為軸 1 的 ALM-OUT[中英版不一致：zh p27 = "102 is ALM-OUT of axis 1"; +0 or +100 = axis 1, +200 = axis 2；en p27 = "202 is ALM-OUT for M2 only"; +100 = M1, +200 = M2] \| 201 \| C \| S/D/P \| |
| dev-com-zh | 31 | 860 | 使用 RTU 協定，發送等待時間，請務必空 3.5 個字以上的間隔。通訊速度超過 19200 bps 時，請間隔 | \| C3.5 \| 靜止間隔 \| 使用 RTU 協定，發送等待時間，請務必空 3.5 個字以上的間隔。通訊速度超過 19200 bps[中英版不一致：zh p31 = baud rate over 19200 bps；en p32 = baud rate is 19200 bps] 時，請間隔 1.75 ms 以上。C3.5 可用參數 09-21「RTU C3.5 最小值」設定。 \| |
| dev-com-zh | 31 | 863 | 由通訊指令直接下達。定位運轉的位置資料與連續運轉的轉速資料。位置指令有兩種形式可以選擇。 | 由通訊指令直接下達。定位運轉的位置資料與連續運轉的轉速資料。位置指令有兩種形式可以選擇。[中英版不一致：zh p31 = absent: acceleration time, deceleration time, torque limit；en p32 = 0.1 to 10.0 sec; 0.1 to 10.0 sec; 0 to 200.0 % (plus a speed (position operation) row, -4,000 to 4,000 r/min)] |
| dev-com-zh | 32 | 878 | 出廠設定範圍(單位) : 0 ～ 4000 (r/min) | 出廠設定範圍(單位) : 0 ～ 4000 (r/min)[中英版不一致：zh p32 = unsigned int (16 bits), range 0 ~ 4000 r/min；en p33 = signed int (16 bits), range -4000 to 4000 r/min] |
| dev-com-zh | 38 | 1186 | 以標準 Modbus 指令寫入對應的站存器 RAM。 to 10.0 sec | \| 16 bits \| 減速時間 \| 以標準 Modbus 指令寫入對應的站存器 RAM。 \| to 10.0 sec[中英版不一致：zh p38 = "to 10.0 sec" (lower bound 0.1 not printed)；en p40 = 0.1 to 10.0 sec]<br>(3000 to 0r/min) \| |
| dev-com-zh | 45 | 1400 | 保護功能 | [手冊不一致：本附錄標題印「保護功能」（無 A1 編號），p1 目次印「A1 - 保護功能」；內文交互參照（p12、p13、p16、p17、p19、p41）印「請參閱”0 保護功能”」] |
| dev-com-zh | 45 | 1410 | M2 0013h | \| M2 \| 0013h[中英版不一致：zh p45 = 0013h；en p46 = 0031h][中英版不一致：zh p45 = absent (only 0003h / 0013h listed)；en p46 = M1 4601h, M2 4A01h] \| |
| dev-ss | 2 | 116 | MB2+ 馬達 2 抱閘(剎車)電源 (同主電源) 對應連接器: 標配 | \|MB2+\|馬達 2 抱閘(剎車)電源 (同主電源) [手冊不一致：跨頁不一致（照印）]\|3.50mm pitch<br>對應連接器: 標配\| |
| dev-ss | 5 | 279 | 2+ MB+ ／ 2- MB- | [手冊不一致：跨頁不一致（照印）] |
| dev-um-en | 3 | 63 |  CN7 I/O connector ...................................................................................................................... 1 unit | \| CN7 I/O connector \| 1 unit[中英版不一致：zh p3 = 2個 (2 units)；en p3 = 1 unit] \| |
| dev-um-en | 6 | 179 | Installation and connection | \| [判讀] connector protrusion \| 16.35[中英版不一致：zh p7 = 16.4；en p6 = 16.35] \| |
| dev-um-en | 9 | 356 | Digital output (Y0/ X1) | Digital output (Y0/ X1)[手冊不一致：p9 標題為 Y0 / X1；p8 腳位表、p14 輸出參數為 Y0/Y1] |
| dev-um-en | 11 | 603 | 06-01 Input X0 function 0600h 4200h The function setup of direct inputs 101 C S/D/P | \| 06-01 \| Input X0 function \| 0600h \| 4200h \| The function setup of direct inputs<br>0: NC (X0, X1)<br>0: A-IN (A0X, A1X)<br>0: PWM-IN (XH0~XH3)[中英版不一致：zh p12 = NC (X0, X1, XH1, XH3); PWM 輸入 (XH0, XH2)；en p11 = NC (X0, X1); PWM-IN (XH0~XH3)]<br>1: START/STOP (FWD)<br>2: CCW/CW (REV)<br>5: FREE<br>6: STOP-MODE<br>7: EBRAKE/ALM-RST<br>8: ALM-RST<br>9: STOP-MODE2<br>10: D0<br>11: D1<br>13: EBRAKE<br>14: SERVO-EN<br>17: STOP<br>21: EXT-ERROR<br><br>The functions above affect both channels.<br>Function value + 100: affects channel M1 only.<br>Function value + 200: affects channel M2 only.<br>Ex: 101 is START/STOP(FWD) for M1 only. \| 101 \| C \| S/D/P \| |
| dev-um-en | 11 | 615 | 06-16 Input logic 060Fh 420Fh Set the logic for input terminals, where each bit corresponds 65535 C S/D/P | \| 06-16 \| Input logic \| 060Fh \| 420Fh \| Set the logic for input terminals, where each bit corresponds to an input logic. 0: open-circuit/high-active, 1: closed-circuit/low-active<br>Bit 0: X0 logic<br>Bit 1: X1 logic<br>Bit 2: X2 (A0X) logic<br>Bit 3: X3 (A1X) logic<br>Bit 4: X4 (XH0) logic<br>Bit 5: X5 (XH1) logic<br>Bit 6: X6 (XH2) logic<br>Bit 7: X7 (XH3) logic<br>Bit 8: X8 (STO1) logic<br>Bit 9: X9 (STO2) logic<br>Bit 10~ 15: Reserved \| 65535[手冊不一致：06-16 預設值 DEV 使用手冊（中 p12／英 p11）印 65535（FFFFh），DEV 通訊手冊（中 p26／英 p27）印 64767（FCFFh，bit 8、9 即 STO1、STO2 為 0）；待工程部確認] \| C \| S/D/P \| |
| dev-um-en | 14 | 710 | 06-17 Output Y0 function 0610h 4210h The function setup of direct outputs 102 C S/D/P | \| 06-17 \| Output Y0 function \| 0610h \| 4210h \| The function setup of direct outputs<br>0: NC<br>1: SPD-OUT<br>2: ALM-OUT<br>3: BUSY-OUT<br>4: VA-OUT<br>5: EN-OUT<br>6: ALM-PULSE<br>7: BUS-ALM-PULSE<br>11: RUN-OUT<br>12: DIR-OUT<br>13: VA-OUT2<br>14: VA-EN-OUT<br><br>The functions above affect M1 channel only.<br>Function value + 100: affects channel M1 only.<br>Function value + 200: affects channel M2 only.<br>Ex: 202 is ALM-OUT for M2 only.[中英版不一致：zh p14 = EX: 102 = ALM-OUT of axis 1；en p14 = Ex: 202 = ALM-OUT for M2] \| 102 \| C \| S/D/P \| |
| dev-um-en | 16 | 799 | 9 SLIGHT-POS- The drive holds the motor position when it stops with a max of 50% rated torque when Release. | \| 9[中英版不一致：zh p17 = state 8 (state 9 = STO)；en p16 = state 9 (no state 8 row; no STO row in the table)] \| SLIGHT-POS-KEEPING \| The drive holds the motor position when it stops with a max of 50% rated torque when 01-15/01-13[中英版不一致：zh p17 = 01-15/01-31；en p16 = 01-15/01-13] is set to 2 (slight-position-keeping). \| Release. \| |
| dev-um-en | 17 | 839 | (Ineffective in position mode). | \| 04-13 ~ 04-16 \| M1 DEC Time Rate No.0 ~ M1 DEC Time Rate No.3 \| 040Ch ~ 040Fh \| 400Ch ~ 400Fh \| Ch1 motor deceleration change rate (time for deceleration change from 0 to the set value).<br>(Ineffective in position mode). \| 1 ~ 15000 (1ms)<br>1 = not in use[中英版不一致：zh p18 = only "設為1時無效" (no 1 ~ 15000)；en p17 = 1 ~ 15000 (1ms), 1 = not in use] \| 1 \| A \| |
| dev-um-en | 17 | 841 | (Ineffective in position mode). | \| 04-29 ~ 04-32 \| M2 DEC Time Rate No.0 ~ M2 DEC Time Rate No.3 \| 041Ch ~ 041Fh \| 401Ch ~ 401Fh \| Ch2 motor deceleration change rate (time for deceleration change from 0 to the set value).<br>(Ineffective in position mode). \| 1 ~ 15000 (1ms)<br>1 = not in use[中英版不一致：zh p18 = only "設為1時無效" (no 1 ~ 15000)；en p17 = 1 ~ 15000 (1ms), 1 = not in use] \| 1 \| A \| |
| dev-um-en | 18 | 852 | 01-12 M1 Duty/Speed OP mode 010Bh 3D0Bh Duty and speed operation mode (command source 0 C S/D | \| 01-12<br>01-28 \| M1 Duty/Speed OP mode<br>M2 Duty/Speed OP mode \| 010Bh<br>011Bh \| 3D0Bh<br>3D1Bh \| Duty and speed operation mode (command source selection).<br>0: A1X/A2X (Analog input)<br>1: Digital (Parameter Indexing)<br>2: XH0 PFM(Pulse frequency)<br>3: XH0 PWM<br>4: Multi-Drive Lite[中英版不一致：zh p18 = 0 = A0X/A1X; options 5, 6 listed；en p18 = 0 = A1X/A2X; options 0-4 only] \| 0 \| C \| S/D[中英版不一致：zh p18 = D/P；en p18 = S/D] \| |
| dev-um-en | 20 | 918 | ON OFF 2 03-03 M1 Speed No.2 0302h 3F02h | \| ON \| OFF \| 2 \| 03-03<br>03-19 \| M1 Speed No.2<br>M2 Speed No.3[中英版不一致：zh p20 = M2 轉速 No.2；en p20 = M2 Speed No.3] \| 0302h<br>0312h \| 3F02h<br>3F12h \| |
| dev-um-en | 23 | 1130 | 02-02 Min duty 0207h 3E07h Only effective when parameter 01-12/01-28 is 0,2 or 3. The 0 C D | \| 02-02 \| Min duty[中英版不一致：zh p22 = 02-07 Duty上限, 02-08 Duty下限；en p23 = 02-01 Max duty, 02-02 Min duty] \| 0207h \| 3E07h \| Only effective when parameter 01-12/01-28 is 0,2 or 3. The min setting for output duty set by analog input in 0.10%. \| 0 \| C \| D \| |
| dev-um-zh | 3 | 58 |  CN7 I/O連接器 ..................................................................................................................................... 2個 | - CN7 I/O連接器 2個[中英版不一致：zh p3 = 2個 (2 units)；en p3 = 1 unit] |
| dev-um-zh | 7 | 201 | 16.4 | \| [判讀] 接頭突出長度 \| 16.4[中英版不一致：zh p7 = 16.4；en p6 = 16.35] \| |
| dev-um-zh | 12 | 540 | 06-01 輸入X0功能 0600h 4200h 直接輸入功能設定 101 C S/D/P | \| 06-01 \| 輸入X0功能 \| 0600h \| 4200h \| 直接輸入功能設定<br>0：NC（X0、X1、XH1、XH3）<br>0：A-IN（A0X、A1X）<br>0：PWM 輸入（XH0、XH2）[中英版不一致：zh p12 = NC (X0, X1, XH1, XH3); PWM 輸入 (XH0, XH2)；en p11 = NC (X0, X1); PWM-IN (XH0~XH3)]<br>1：START/STOP (FWD)<br>2 : CCW/CW (REV)<br>5 : FREE<br>6 : STOP-MODE<br>7 : EBRAKE / ALM-RST<br>8 : ALM-RST<br>9 : STOP-MODE2<br>10: D0<br>11: D1<br>13: EBRAKE<br>14: SERVO-EN<br>17: STOP<br>21: EXT-ERROR<br>上述功能影響兩個頻道。<br>功能值+100：僅影響軸1。<br>功能值+200：僅影響軸2。<br>例如：101 僅適用於 M1 的 START/STOP(FWD)。 \| 101 \| C \| S/D/P \| |
| dev-um-zh | 12 | 552 | 06-16 輸入作動邏輯 060Fh 420Fh 設定輸入端子的邏輯，每一位對應一個輸入邏輯。 65535 C S/D/P | \| 06-16 \| 輸入作動邏輯 \| 060Fh \| 420Fh \| 設定輸入端子的邏輯，每一位對應一個輸入邏輯。<br>0：開路/高電平有效，1：閉路/低電平有效<br>Bit 0：X0邏輯<br>Bit 1：X1邏輯<br>Bit 2：X2 (A0X) 邏輯<br>Bit 3：X3 (A1X) 邏輯<br>Bit 4：X4 (XH0) 邏輯<br>Bit 5：X5 (XH1) 邏輯<br>Bit 6：X6 (XH2) 邏輯<br>Bit 7：X7 (XH3) 邏輯 \| 65535[手冊不一致：06-16 預設值 DEV 使用手冊（中 p12／英 p11）印 65535（FFFFh），DEV 通訊手冊（中 p26／英 p27）印 64767（FCFFh，bit 8、9 即 STO1、STO2 為 0）；待工程部確認] \| C \| S/D/P \| |
| dev-um-zh | 14 | 632 | 06-17 輸出Y0功能 0610h 4210h 直接輸出Y0~Y1 接點的功能設置。 102 C S/D/P | \| 06-17 \| 輸出Y0功能 \| 0610h \| 4210h \| 直接輸出Y0~Y1 接點的功能設置。<br>高速直接輸出YH0~YH3 接點的功能設置。<br>0: NC<br>1: SPD-OUT<br>2: ALM-OUT<br>3: BUSY-OUT<br>4: VA-OUT<br>5: EN-OUT<br>6: ALM-PULSE<br>7: BUS-ALM-PULSE<br>11: RUN-OUT<br>12: DIR-OUT<br>13: VA-OUT2<br>14: VA-EN-OUT<br>以上設定 +0 或+100 為軸1 輸出<br>設定 +200 為軸2 輸出<br>EX: 102 為軸1 的ALM-OUT[中英版不一致：zh p14 = EX: 102 = ALM-OUT of axis 1；en p14 = Ex: 202 = ALM-OUT for M2] \| 102 \| C \| S/D/P \| |
| dev-um-zh | 17 | 727 | 04-05 ~ M1 數位減速時間No.0 ~ 0404h ~ 4004h ~ 軸1 馬達減速時間。 100 ~ 15000 1000 A ⏎ 04-08 M1 數位減速時間No.3 0407h 4007h 速度：3000 至 0 RPM (1=1ms) | \| 8[中英版不一致：zh p17 = state 8 (state 9 = STO)；en p16 = state 9 (no state 8 row; no STO row in the table)] \| SLIGHT-POSKEEPING \| 簡易位置保持中，馬達以最大到50%額定輸出來保持位置。<br>(當01-15/01-31[中英版不一致：zh p17 = 01-15/01-31；en p16 = 01-15/01-13] 設定為2 時) \| 釋放(通電) \| |
| dev-um-zh | 18 | 774 | 04-13~ M1數位緩減速時間No.0~ 040Ch ~ 400Ch ~ 軸1速度控制時，S曲線設定。減速度變化時間。 設為1時無效 1 A | \| 04-13 ~ 04-16 \| M1數位緩減速時間No.0~ M1數位緩減速時間No.3 \| 040Ch ~ 040Fh \| 400Ch ~ 400Fh \| 軸1速度控制時，S曲線設定。減速度變化時間。<br>(位置控制無效) \| 設為1時無效[中英版不一致：zh p18 = only "設為1時無效" (no 1 ~ 15000)；en p17 = 1 ~ 15000 (1ms), 1 = not in use] \| 1 \| A \| |
| dev-um-zh | 18 | 787 | 01-12 M1 Duty /速度OP 模式 010Bh 3D0Bh Duty和速度運行模式（命令來源選擇）。 0 C D/P | \| 01-12 \| M1 Duty /速度OP 模式 \| 010Bh \| 3D0Bh \| Duty和速度運行模式（命令來源選擇）。<br>0 ：A0X/A1X（類比輸入）<br>1 ：數位（參數控制）<br>2 ：XH0 PFM（脈衝頻率）<br>3 ：XH0 PWM<br>4 ：Multi-Drive Lite<br>5 ：類比訊號油門<br>6 ：脈波訊號油門[中英版不一致：zh p18 = 0 = A0X/A1X; options 5, 6 listed；en p18 = 0 = A1X/A2X; options 0-4 only] \| 0 \| C \| D/P[中英版不一致：zh p18 = D/P；en p18 = S/D] \| |
| dev-um-zh | 19 | 806 | 02-02 調速上限 0201h 3E01h 僅當參數 01-12 / 01-28 為 0,2 或 3 時有效。 85 C S | \| 02-02 \| 調速上限[手冊不一致：02-02 在 p19 參數表印「調速上限」，p20 本文為「調速下限」；各處照原文保留] \| 0201h \| 3E01h \| 僅當參數 01-12 / 01-28 為 0,2 或 3 時有效。<br>編碼器：1～10000 r/min<br>HALL：60～10000 r/min \| 85 \| C \| S \| |
| dev-um-zh | 20 | 848 | 03-19 M2 轉速 No.2 0312h 3F12h | \| ON \| OFF \| 2 \| 03-19 \| M2 轉速 No.2[中英版不一致：zh p20 = M2 轉速 No.2；en p20 = M2 Speed No.3] \| 0312h \| 3F12h \| |
| dev-um-zh | 22 | 992 | 02-08 Duty下限 0207h 3E07h 僅當參數 01-12 / 01-28 為 0,2 或 3 時有效。 0 C D | \| 02-08 \| Duty下限[中英版不一致：zh p22 = 02-07 Duty上限, 02-08 Duty下限；en p23 = 02-01 Max duty, 02-02 Min duty] \| 0207h \| 3E07h \| 僅當參數 01-12 / 01-28 為 0,2 或 3 時有效。 \| 0 \| C \| D \| |
| ev-com-en | 19 | 560 | 09-01 NET-X0 0900h 4500h The function setup of remote input. 1 C S/D/P | \| 09-01 \| NET-X0 \| 0900h \| 4500h \| The function setup of remote input.[手冊不一致：09-01~09-08 功能值定義 p19 列輸出功能（SPD-OUT、ALM-OUT…），p23 列輸入功能（START、STOP…）；各處照原文保留]<br>0: NC<br>1: SPD-OUT<br>2: ALM-OUT<br>3: BUSY-OUT<br>4: VA-OUT<br>5: EN-OUT<br>6: ALM-PULSE<br>7: BUS-ALM-PULSE<br>11: RUN-OUT<br>12: DIR-OUT<br>13: VA-OUT2<br>14: VA-EN-OUT \| 1 \| C \| S/D/P \| |
| ev-com-en | 21 | 606 | 08-09 XH PWM offset 0308h 3F08h Signal falling/raising time offset. 0 C S/D | \| 08-09 \| XH PWM offset \| 0308h \| 3F08h[手冊不一致：p17 的 03-09 Speed No.0 也使用 0308h/3F08h；各處照原文保留] \| Signal falling/raising time offset.<br>0 ~ 32767: 1 = +0.0167us<br>65535 ~ 32768: 1 = - 0.0167us \| 0 \| C \| S/D \| |
| ev-com-en | 29 | 855 | Data is 0 for ISTP command. | \| DATA1 upper \| 00h<br>00h \| Data is 0 for ISTP command. [手冊不一致：command name differs from ISTOP] \| |
| ev-com-en | 29 | 856 | Data is 0 for ISTP command. | \| DATA1 lower \| 00h<br>00h \| Data is 0 for ISTP command. [手冊不一致：command name differs from ISTOP] \| |
| ev-com-en | 29 | 859 | Data is 0 for ISTP command. | \| DATA2 upper \| 00h<br>00h \| Data is 0 for ISTP command. [手冊不一致：command name differs from ISTOP] \| |
| ev-com-en | 29 | 860 | Data is 0 for ISTP command. | \| DATA2 lower \| 00h<br>00h \| Data is 0 for ISTP command. [手冊不一致：command name differs from ISTOP] \| |
| ev-ss-en | 1 | 58 | EVDR-K045CQ Standard Model (hall) EVM5K150 | \| EVDR-K045CQ \| 12 VDC \| 200 W[中英版不一致：zh p1 = 24 VDC, 350 W；en p1 = 12 VDC, 200 W (K045CQE is 24 VDC, 350 W)] \| 45 A \| 22.5 A \| Standard Model (hall) \| EVM5K150◇□<br>EVM5K200◇□ \| |
| ev-ss-en | 1 | 61 | EVDR-N045CQE Encoder Model EVM5N750 | \| EVDR-N045CQE<br>EVER-N045CQE \| 48 VDC \| 750 W \| 45 A \| 22.5 A \| Encoder Model \| EVM5N750◇□[中英版不一致：zh p1 = K045CQ and K045CQE each: EVM5K150, K200, K350; N045CQ and N045CQE each: EVM5N350, N500, N750；en p1 = K045CQ: K150, K200; K045CQE: K350; N045CQ: N350, N500; N045CQE/EVER: N750] \| |
| ev-ss-en | 2 | 98 | DC BUS Under Voltage Limit *1 VDC 18 8 30 | \| Power Source \| DC BUS Under Voltage Limit *1 \| VDC \| 18 \| 8[中英版不一致：zh p2 = none (only 24 V: 350 W, over 38, under 18 VDC; 48 V: 750 W, 62, 30)；en p2 = extra 12 V column: 200 W, 12 VDC, over-voltage 38, under-voltage 8 VDC] \| 30 \| |
| ev-ss-en | 2 | 102 | Internal Bus Capacitance | \| Internal Bus Capacitance \| Internal Bus Capacitance \| uF \| 7500<br>4500 D.02 \| 7500<br>4500 D.02 \| 4000<br>3000 D.02[中英版不一致：zh p2 = not listed；en p2 = 24/12 V: 7500 (4500 D.02); 48 V: 4000 (3000 D.02)] \| |
| ev-ss-en | 2 | 123 | Connectible external power supply: (use internal 5VDC when supply voltage is 12VDC). | \| Digital Inputs \| Photocoupler input. Input resistance 6.2kΩ<br>Operated by internal power supply: 5VDC (On voltage <= 0.5 VDC)<br>Connectible external power supply: (use internal 5VDC when supply voltage is 12VDC).<br>EVDR-K045CQ□ 24VDC ± 15% 50mA min. (ON voltage < 2VDC)<br>EVDR-N045CQ□ 30 ~ 53VDC 50mA min. (ON voltage < 2VDC)[中英版不一致：zh p3 = not stated (only high-speed input: < 2VDC)；en p2 = ON voltage < 2VDC for both 24 V and 48 V]<br>SINK / SOURCE input: Supplied through external wiring.<br>Only SINK input can be applied when high speed digital input is in use.<br>Programmable digital input functions for X1 ~ X4<br>[ ]: Default<br>[ START/STOP(FWD) ]、[ CCW/CW(REV) ]、[ FREE ]、STOP-MODE、EBRAKE/ALM-RST、[ ALM-RST ]、M0、M1、M2、EBRAKE、STOP、EXT-ERROR \| Photocoupler input. Input resistance 6.2kΩ<br>Operated by internal power supply: 5VDC (On voltage <= 0.5 VDC)<br>Connectible external power supply: (use internal 5VDC when supply voltage is 12VDC).<br>EVDR-K045CQ□ 24VDC ± 15% 50mA min. (ON voltage < 2VDC)<br>EVDR-N045CQ□ 30 ~ 53VDC 50mA min. (ON voltage < 2VDC)<br>SINK / SOURCE input: Supplied through external wiring.<br>Only SINK input can be applied when high speed digital input is in use.<br>Programmable digital input functions for X1 ~ X4<br>[ ]: Default<br>[ START/STOP(FWD) ]、[ CCW/CW(REV) ]、[ FREE ]、STOP-MODE、EBRAKE/ALM-RST、[ ALM-RST ]、M0、M1、M2、EBRAKE、STOP、EXT-ERROR \| |
| ev-ss-en | 3 | 147 | Baud Rate 9600 bps、19200 bps、38400 bps、57600 bps、115200 bps | \| Baud Rate \| 9600 bps、19200 bps、38400 bps、57600 bps、115200 bps[中英版不一致：zh p3 = 19200, 38400, 57600, 115200 bps；en p3 = 9600, 19200, 38400, 57600, 115200 bps] \| |
| ev-ss-en | 3 | 149 | Number of Connection Units 14 units max. | \| Number of Connection Units \| 14 units max.[中英版不一致：zh p3 = max 14 (Multi-drive protocol max 4)；en p3 = 14 units max] \| |
| ev-ss-en | 3 | 157 | Speed Setting Method Select one of the following methods: | \| Speed Setting Method \| Select one of the following methods:<br>[ ]: default<br>- Analog: [External analog input A1] or internal analog VR. *3<br>- 8 digital indexing: Operation data No. 0 ~ 7 select by M0, M1, M2.<br>- Pulse input frequency (50 ~ 2kHz)<br>- Pulse input PWM (50 ~ 500Hz, 1 ~ 99% duty)[中英版不一致：zh p2 = pulse 100 ~ 2kHz; PWM 100 ~ 500Hz, 1~99% duty；en p3 = pulse 50 ~ 2kHz; PWM 50 ~ 500Hz, 1~99% duty] \| Select one of the following methods:<br>[ ]: default<br>- Analog: [External analog input A1] or internal analog VR. *3<br>- 8 digital indexing: Operation data No. 0 ~ 7 select by M0, M1, M2.<br>- Pulse input frequency (50 ~ 2kHz)<br>- Pulse input PWM (50 ~ 500Hz, 1 ~ 99% duty) \| |
| ev-ss-en | 4 | 178 | Speed Setting Range 2 ~ 3500 r/min | \| Speed Setting Range \| 2 ~ 3500 r/min[中英版不一致：zh p2 = no range given (speed limit by 8-step digital setting only; 10 ~ 3500 r/min is the encoder model's speed range)；en p4 = 2 ~ 3500 r/min] \| |
| ev-ss-en | 13 | 721 | The DIR-OUT is OFF while the motor is in CW operation. The DIR-OUT is ON while the motor is in CCW | \| 12 \| DIR-OUT * \| The DIR-OUT is OFF while the motor is in CW operation. The DIR-OUT is ON while the motor is in CCW operation.[中英版不一致：zh p8 = ON = motor CW, OFF = CCW；en p13 = OFF in CW, ON in CCW] \| |
| ev-ss-en | 13 | 743 | Turning the internal potentiometer VR by an insulated screwdrive in the | \| Internal Potentiometer VR (Default) \| 0[中英版不一致：zh p9 = external analog A1 (default); p2 table also brackets external pot/DC as default；en p13 = table marks "Internal Potentiometer VR (Default)", 02-03 = 0; External Analog A1 = 4] \| Turning the internal potentiometer VR by an insulated screwdrive in the clockwise direction will increase the speed.<br>The ACC/DEC time, torque limit can be set by operation data No. \| |
| ev-ss-en | 15 | 819 |  Cycle the power. When cycling the power please turn the power off for at least 1 min or till the PWR LED off then turn | - Cycle the power. When cycling the power please turn the power off for at least 1 min or till the PWR LED off[中英版不一致：zh p10 = at least 30 s or until PWR LED off；en p15 = at least 1 min or until PWR LED off] then turn the power on again. |
| ev-ss-en | 15 | 831 | Excessive current has flown through the drive. Or the load exceeds | \| Blink 1 time \| 1 \| Over current \| Excessive current has flown through the drive. Or the load exceeds the rated value has applied to the motor more than 5 sec.[中英版不一致：zh p10 = no 5 s figure；en p15 = adds: load over rated for more than 5 sec] (the time allowed for the load exceeds the rated value could be different depends on the parameter setup.) \| |
| ev-ss-en | 15 | 836 | Blink 4 times 6 Drive overheat The drive’s temperature is over its maximum limit. | \| Blink 4 times[中英版不一致：zh p10 = blink 6 times；en p15 = "Blink 4 times" (same as code 4)][手冊疑似錯誤：same blink count as code 4] \| 6 \| Drive overheat \| The drive’s temperature is over its maximum limit. \| |
| ev-ss-zh | 1 | 73 | EVDR-K045CQ 一般機種(霍爾回授) EVM5K150 | \| EVDR-K045CQ \| 24 VDC \| 350 W [中英版不一致：zh p1 = 24 VDC, 350 W；en p1 = 12 VDC, 200 W (K045CQE is 24 VDC, 350 W)] \| 45 A \| 22.5 A \| 一般機種(霍爾回授) \| EVM5K150◇□<br>EVM5K200◇□<br>EVM5K350◇□ \| |
| ev-ss-zh | 1 | 76 | Encoder 位置控制功能 EVM5N750 | \| EVDR-N045CQE<br>EVER-N045CQE \| 48 VDC \| 750 W \| 45 A \| 22.5 A \| Encoder 位置控制功能 \| EVM5N350◇□<br>EVM5N500◇□<br>EVM5N750◇□[中英版不一致：zh p1 = K045CQ and K045CQE each: EVM5K150, K200, K350; N045CQ and N045CQE each: EVM5N350, N500, N750；en p1 = K045CQ: K150, K200; K045CQE: K350; N045CQ: N350, N500; N045CQE/EVER: N750] \| |
| ev-ss-zh | 2 | 95 | 額定輸出功率 W 350 750 | \| 額定輸出功率 \| 額定輸出功率 \| W \| 350 \| 750[中英版不一致：zh p2 = none (only 24 V: 350 W, over 38, under 18 VDC; 48 V: 750 W, 62, 30)；en p2 = extra 12 V column: 200 W, 12 VDC, over-voltage 38, under-voltage 8 VDC] \| |
| ev-ss-zh | 2 | 102 | 內部 DC 電源供應(控制電源) *3 VDC +5VDC 僅供 I/O 使用. | \| 內部 DC 電源供應(控制電源) *3 \| 內部 DC 電源供應(控制電源) *3 \| VDC \| +5VDC 僅供 I/O 使用. \| +5VDC 僅供 I/O 使用.[中英版不一致：zh p2 = not listed；en p2 = 24/12 V: 7500 (4500 D.02); 48 V: 4000 (3000 D.02)] \| |
| ev-ss-zh | 2 | 115 |  RS-485 Multi-Drive Lite D.00  RS-485 Multi-Drive | \| 轉速 \| 設定方法 *1 \| 可由參數設定下列任一方式: [ ]: 預設<br>- [ 外部電位器(20k ohm) 或外部 DC 電壓(0 ~ 5VDC 或 0 ~ 10VDC) ]<br>- 內部類比設定 VR<br>- 數位 8 段設定由 M0、M1、M2 組合選擇 / RS-485 通訊<br>- RS-485 Multi-Drive Lite D.00<br>- XH 脈波頻率(100 ~ 2kHz)<br>- XH PWM (100 ~ 500Hz, 1 ~ 99% duty)*2 \| 可由參數設定下列任一方式: [ ]: 預設<br>- [ 外部電位器(20k ohm) 或外部 DC 電壓(0 ~ 5VDC 或 0 ~ 10VDC) ]<br>- 內部類比設定 VR<br>- 數位 8 段設定由 M0、M1、M2 組合選擇 / RS-485 通訊<br>- RS-485 Multi-Drive<br>- RS-485 Multi-Drive Lite D.00<br>- XH 脈波頻率(100 ~ 2kHz)<br>- XH PWM (100 ~ 500Hz, 1 ~ 99% duty)*2[中英版不一致：zh p2 = pulse 100 ~ 2kHz; PWM 100 ~ 500Hz, 1~99% duty；en p3 = pulse 50 ~ 2kHz; PWM 50 ~ 500Hz, 1~99% duty] \| |
| ev-ss-zh | 2 | 126 |  [ 8 段數位設定: 數位設定 1 到 3 位元(M0, M1, M2). ] | \| 位置 \| 轉速限制 \| N/A \| 8 段數位設定: 數位設定 1 到 3 位元(M0, M1, M2). [中英版不一致：zh p2 = no range given (speed limit by 8-step digital setting only; 10 ~ 3500 r/min is the encoder model's speed range)；en p4 = 2 ~ 3500 r/min]\| |
| ev-ss-zh | 3 | 141 | PULSE-INPUT、START/STOP(FWD)、CCW/CW(REV)、FREE、STOP-MODE、EBRAKE/ALM-RST、ALM-RST、[ M0 ] 、 | \| 高速數位輸入信號 \| 光耦合輸入方式 輸入電阻 6.2kΩ<br>內部電源動作 : 5VDC (導通電壓 0.5VDC 以下)<br>可連接的外部直流電源:<br>EVDR-K045CQ□ 24VDC ± 15% 電流 50mA 以上(導通電壓 2VDC 以下)<br>EVDR-N045CQ□ 30 ~ 53VDC 電流 50mA 以上(導通電壓 2VDC 以下)[中英版不一致：zh p3 = not stated (only high-speed input: < 2VDC)；en p2 = ON voltage < 2VDC for both 24 V and 48 V]<br>僅支援 SINK.<br>脈波輸入頻率控制: 100 ~ 2kHz ; PWM 輸入控制: 100 ~ 500Hz, 1 ~ 99% duty<br>NOTE PWM 輸入有效 duty 為對地導通(低電平)，導通電壓 0.5VDC 以下。<br>可利用參數對 X5(XH)配置信號功能 [ ]: 預設功能<br>PULSE-INPUT、START/STOP(FWD)、CCW/CW(REV)、FREE、STOP-MODE、EBRAKE/ALM-RST、ALM-RST、[ M0 ] 、M1 、M2、EBRAKE/RUN、STOP、EXT-ERROR、STOP-MODE2 D.00 \| |
| ev-ss-zh | 3 | 156 | 支援傳送速度 19200 bps、38400 bps、57600 bps、115200 bps | \| 支援傳送速度 \| 19200 bps、38400 bps、57600 bps、115200 bps[中英版不一致：zh p3 = 19200, 38400, 57600, 115200 bps；en p3 = 9600, 19200, 38400, 57600, 115200 bps] \| |
| ev-ss-zh | 3 | 158 | 連接台數 最多 14 台 (Multi-drive 協定最多 4 台) | \| 連接台數 \| 最多 14 台 (Multi-drive 協定最多 4 台)[中英版不一致：zh p3 = max 14 (Multi-drive protocol max 4)；en p3 = 14 units max] \| |
| ev-ss-zh | 8 | 606 | 12 DIR-OUT C.02 輸出馬達轉向的信號。 馬達 CW 轉 馬達 CCW 轉 | \| 輸出 \| 12 \| DIR-OUT C.02 \| 輸出馬達轉向的信號。 \| 馬達 CW 轉 \| 馬達 CCW 轉[中英版不一致：zh p8 = ON = motor CW, OFF = CCW；en p13 = OFF in CW, ON in CCW] \| |
| ev-ss-zh | 9 | 640 | 預設轉速調整方式為使用外部類比 A1(電壓)調速。 外部DC電源 | 預設轉速調整方式為使用外部類比 A1(電壓)調速。[中英版不一致：zh p9 = external analog A1 (default); p2 table also brackets external pot/DC as default；en p13 = table marks "Internal Potentiometer VR (Default)", 02-03 = 0; External Analog A1 = 4] |
| ev-ss-zh | 10 | 776 | 重新開啟電源，請切斷驅動器主電源，等待足夠的時間 (至少 30 秒或待 PWR LED 指示燈熄滅)，再重新給予電源。 | 重新開啟電源，請切斷驅動器主電源，等待足夠的時間 (至少 30 秒或待 PWR LED 指示燈熄滅)，再重新給予電源。[中英版不一致：zh p10 = at least 30 s or until PWR LED off；en p15 = at least 1 min or until PWR LED off] |
| ev-ss-zh | 10 | 786 | 閃爍 1 次 1 過電流 有大電流通過驅動器。過載堵轉。 | \| 閃爍 1 次 \| 1 \| 過電流 \| 有大電流通過驅動器。過載堵轉。[中英版不一致：zh p10 = no 5 s figure；en p15 = adds: load over rated for more than 5 sec] \| |
| ev-ss-zh | 10 | 791 | 閃爍 6 次 6 驅動器過溫 驅動器的溫度高於可承受的上限。 | \| 閃爍 6 次[中英版不一致：zh p10 = blink 6 times；en p15 = "Blink 4 times" (same as code 4)] \| 6 \| 驅動器過溫 \| 驅動器的溫度高於可承受的上限。 \| |
| lc1-com | 11 | 409 | 4061h 2 報警 No. 目前作動異常保護的錯誤碼。 請參閱”A1 -保護功能” | \| 4061h[手冊不一致：數字可能對調] \| 2 \| 報警 No. \| 目前作動異常保護的錯誤碼。 \| 請參閱”A1 -保護功能” \| |
| lc1-com | 11 | 413 | Bit5=XH1, Bit6=XH2, Bit7=XH3, Bit8=STO1, Bit9=STO2, | \| 4605h \| 6 \| 直接 IO 輸入(Xn)<br>點狀態 Bit \| 顯示直接 IO 輸入點的狀態 Bit Field 形式<br>Bit0=X0, Bit1=X2[手冊不一致：位元名稱不一致], Bit2=A0X, Bit3=A1X, Bit4=XH0,<br>Bit5=XH1, Bit6=XH2, Bit7=XH3, Bit8=STO1, Bit9=STO2,<br>Bit10~Bit15=保留 \| 0 = OFF<br>1 = ON \| |
| lc1-ss | 1 | 37 | 尺寸 (80) * (55) * (26) mm | \| 尺寸 \| (80) * (55) * (26) mm[手冊不一致：尺寸不一致；各處照原文保留] \| |
| lc1-ss | 5 | 285 | 無外殼版本 25.36 | \| [判讀] 全高 \| 25.36[手冊不一致：尺寸不一致；各處照原文保留] \| |
| m1-um-en | 4 | 100 | 05-10 Overvoltage protection 0509h 4109h O VP alarm trigger voltage (should be set higher 63 00 C S/D/P | \| 05-10 \| Overvoltage protection points \| 0509h \| 4109h \| OVP alarm trigger voltage (should be set higher than overvoltage recovery).<br>1,500–63,000 ( 0.01V )[中英版不一致：zh p4 = 1500～6300 (0.01V); default 6300；en p4 = 1,500–63,000 (0.01V); default "63 00" (= 6300)] \| 6300 \| C \| S/D/P \| |
| m1-um-en | 4 | 101 | The RGN output is active when the total voltage | \| 05-11 \| Overvoltage recovery point (RGN voltage) \| 050Ah \| 410Ah \| It can reset the voltage of the OVP alarm.<br>(It should be set below the overvoltage protection point).<br>1,500–60,000 ( 0.01V )[中英版不一致：zh p4 = 1500～6000 (0.01V); default 6000；en p4 = 1,500–60,000 (0.01V); default "60 00" (= 6000)]<br>The RGN output is active when the total voltage reaches this setting. \| 6000 \| C \| S/D/P \| |
| m1-um-en | 14 | 536 | 04-05 ~ M1 Digital Deceleration Time 0404h ~ 4004h ~ Shaft 1 motor deceleration time. 100 ~ 15000 1000 A ⏎ 04-08 No. 0 ~ 0 407h 4 007h Speed : 3000 to 0 RPM (1 = 1 ms ) | \| 04-05 ~ 04-08[手冊不一致：p14 M1 Digital Deceleration Time 與 p15 M1 Digital Softening Time都印 ID 04-05 ~ 04-08、位址 0404h ~ 0407h / 4004h ~ 4007h，本手冊未列 04-09 ~ 04-12。兩種讀法都成立，待工程部確認：(a) 減速時間照印 04-05 ~ 04-08 = 0404h ~ 0407h、緩加速時間為 04-09 ~ 04-12 = 0408h ~ 040Bh；(b) 緩加速時間照印 04-05 ~ 04-08 = 0404h ~ 0407h、減速時間為 04-09 ~ 04-12 = 0408h ~ 040Bh（同 LC1 通訊手冊與 DEV M2 編排）] \| M1 Digital Deceleration Time No. 0 ~ M1 Digital Deceleration Time No. 3 \| 0404h ~ 0407h \| 4004h ~ 4007h \| Shaft 1 motor deceleration time.<br>Speed: 3000 to 0 RPM<br>Duty: 100.0 to 0% \| 100 ~ 15000 (1 = 1 ms) \| 1000 \| A \| |
| m1-um-en | 15 | 553 | 04-05~ M1 Digital Softening Time 0404h ~ 4004h ~ When controlling the speed of shaft 1, the S-curve 1 ~ 15000 1 A ⏎ 04-08 No. 0~ 0407h 4007h is set. Acceleration change time. (Position control (1 = 1ms) | \| 04-05~04-08[手冊不一致：p14 M1 Digital Deceleration Time 與 p15 M1 Digital Softening Time都印 ID 04-05 ~ 04-08、位址 0404h ~ 0407h / 4004h ~ 4007h，本手冊未列 04-09 ~ 04-12。兩種讀法都成立，待工程部確認：(a) 減速時間照印 04-05 ~ 04-08 = 0404h ~ 0407h、緩加速時間為 04-09 ~ 04-12 = 0408h ~ 040Bh；(b) 緩加速時間照印 04-05 ~ 04-08 = 0404h ~ 0407h、減速時間為 04-09 ~ 04-12 = 0408h ~ 040Bh（同 LC1 通訊手冊與 DEV M2 編排）] \| M1 Digital Softening Time No. 0~ M1 Digital Softening Time No. 3 \| 0404h ~ 0407h \| 4004h ~ 4007h \| When controlling the speed of shaft 1, the S-curve is set. Acceleration change time. (Position control is ineffective.) \| 1 ~ 15000 (1 = 1ms)<br>Setting it to 1 is invalid. \| 1 \| A \| |
| m1-um-en | 16 | 581 | 02-02 Speed limit 0201h 3E01h Only when parameters 01-12 / 01-28 is valid when it 85 C S | \| 02-02 \| Speed limit[手冊不一致：02-02 在 p16 參數表印 Speed limit，p17 本文為 Speed Lower Limit；各處照原文保留] \| 0201h \| 3E01h \| Only when parameters 01-12 / 01-28 is valid when it is 0, 2 or 3.<br>Encoder: 1～10000 r/min<br>Hall: 60 ~ 10000 r/min \| 85 \| C \| S \| |
| m1-um-zh | 4 | 106 | 1500～6300（0.01V） | \| 05-10 \| 過電壓保護點 \| 0509h \| 4109h \| 復） 。<br>1500～6300（0.01V）[中英版不一致：zh p4 = 1500～6300 (0.01V); default 6300；en p4 = 1,500–63,000 (0.01V); default "63 00" (= 6300)] \|  \|  \|  \| |
| m1-um-zh | 4 | 107 | 05-11 過電壓恢復點 050Ah 410Ah 能夠重置OVP 警報的電壓。 6000 C S/D/P | \| 05-11 \| 過電壓恢復點（ RGN 電壓） \| 050Ah \| 410Ah \| 能夠重置OVP 警報的電壓。（應設定低於過電壓保護點） 。1500～6000（0.01V）[中英版不一致：zh p4 = 1500～6000 (0.01V); default 6000；en p4 = 1,500–60,000 (0.01V); default "60 00" (= 6000)]<br>*當總電壓達到此設定時，RGN輸出有效。 \| 6000 \| C \| S/D/P \| |
| m1-um-zh | 14 | 554 | 04-05 ~ M1 數位減速時間No.0 ~ 0404h ~ 4004h ~ 軸1 馬達減速時間。 100 ~ 15000 1000 A ⏎ 04-08 M1 數位減速時間No.3 0407h 4007h 速度：3000 至 0 RPM (1=1ms) | \| 04-05 ~ 04-08[手冊不一致：p14 M1 數位減速時間與 p15 M1 數位緩加速時間都印 ID 04-05 ~ 04-08、位址 0404h ~ 0407h / 4004h ~ 4007h，本手冊未列 04-09 ~ 04-12。兩種讀法都成立，待工程部確認：(a) 減速時間照印 04-05 ~ 04-08 = 0404h ~ 0407h、緩加速時間為 04-09 ~ 04-12 = 0408h ~ 040Bh；(b) 緩加速時間照印 04-05 ~ 04-08 = 0404h ~ 0407h、減速時間為 04-09 ~ 04-12 = 0408h ~ 040Bh（同 LC1 通訊手冊與 DEV M2 編排）] \| M1 數位減速時間No.0 ~ M1 數位減速時間No.3 \| 0404h ~ 0407h \| 4004h ~ 4007h \| 軸1 馬達減速時間。速度：3000 至 0 RPM<br>Duty：100.0 至 0% \| 100 ~ 15000 (1=1ms) \| 1000 \| A \| |
| m1-um-zh | 15 | 572 | 04-05~ M1數位緩加速時間No.0~ 0404h ~ 4004h ~ 軸1速度控制時，S曲線設定。加速度變化時間。 1 ~ 15000 1 A ⏎ 04-08 M1數位緩加速時間No.3 0407h 4007h (位置控制無效) (1=1ms) | \| 04-05~04-08[手冊不一致：p14 M1 數位減速時間與 p15 M1 數位緩加速時間都印 ID 04-05 ~ 04-08、位址 0404h ~ 0407h / 4004h ~ 4007h，本手冊未列 04-09 ~ 04-12。兩種讀法都成立，待工程部確認：(a) 減速時間照印 04-05 ~ 04-08 = 0404h ~ 0407h、緩加速時間為 04-09 ~ 04-12 = 0408h ~ 040Bh；(b) 緩加速時間照印 04-05 ~ 04-08 = 0404h ~ 0407h、減速時間為 04-09 ~ 04-12 = 0408h ~ 040Bh（同 LC1 通訊手冊與 DEV M2 編排）] \| M1數位緩加速時間No.0~M1數位緩加速時間No.3 \| 0404h ~ 0407h \| 4004h ~ 4007h \| 軸1速度控制時，S曲線設定。加速度變化時間。<br>(位置控制無效) \| 1 ~ 15000<br>(1=1ms)<br>設為1時無效 \| 1 \| A \| |
| m1-um-zh | 15 | 599 | 04-05~ M1數位緩加速時間No.0~ 0404h ~ 4004h ~ 軸1速度控制時，S曲線設定。加速度變化時間。 1 ~ 15000 1 A ⏎ 04-08 M1數位緩加速時間No.3 0407h 4007h (位置控制無效) (1=1ms) | \| 02-02 \| 調速上限[手冊不一致：02-02 在 p15 參數表印「調速上限」，p16 本文為「調速下限」；各處照原文保留] \| 0201h \| 3E01h \| 僅當參數 01-12 / 01-28 為 0,2 或 3 時有效。<br>編碼器：1～10000 r/min<br>HALL：60～10000 r/min \| 85 \| C \| S \| |
| omj1e-ss | 7 | 228 | IO J6 1 Y0 | \| J6[手冊不一致：IO 連接器與 EtherCAT IN 連接器在接線圖中都標為 J6] \| 1 \| Y0 \| output 0 to 5V; inside the drive: pull-up resistor 3K3 to +5VDC, transistor to 0V \| |
| omj1e-ss | 7 | 241 | EtherCAT IN J6 7 TX_P | \| J6[手冊不一致：IO 連接器與 EtherCAT IN 連接器在接線圖中都標為 J6] \| 7 \| TX_P \| EtherCAT IN \| |
| oms2-ss | 2 | 36 | 1 pt: MOTOR-OT (NTC: R25=10K, R25/100~=4000) | \| Digital input \| 2 pts: STO1、STO2 (5~30VDC)<br>1 pt: MOTOR-OT (NTC: R25=10K, R25/100~=4000)[手冊不一致：MOTOR-OT vs MOT-OT NTC] \| |
| oms2-ss | 6 | 196 | TP3 MOT-OT NTC | \|  \| TP3 \|  \| 3.3VDC ; MOT-OT NTC[手冊不一致：MOTOR-OT vs MOT-OT NTC] \| |
| oms2-ss | 6 | 206 | EtherCAT IN J3 ／ IO J3 | \| EtherCAT J3 \| 7 \| TX_P \| EtherCAT IN \| ／ \| IO J3 \| 1 \| ENC1-A-OUT \| +5VDC ; 0V \| |
| oms2-ss | 6 | 210 | EtherCAT OUT J4 ／ UART J4 | \| EtherCAT J4 \| 7 \| TX_P \| EtherCAT OUT \| ／ \| UART J4 \| 3 \| TX \| UART \| |

## 驗證與索引

重跑時需先在 worktree 根目錄將 驅動器手冊2 連結至 /data/Dexmart/rag/驅動器手冊2。PDF 不入版控，稽核後已移除臨時連結。

- corpus_v3/build.py 後以 ingest.py --manifest corpus_v3/corpus.json --out index_mvp3 建置，再以 DEXRAG_MVP=3 依序執行 lookup_v3、spec_v3、cases、graph1、graph_r、graph_r2 的 --build。spec_v3 --test 通過。eval/flow1/data_audit_index.json 經 data1_index_check.py 核對 9 檔通過。基準 chunks 雜湊等於 s4_index.json。未重算向量或執行 GPU 作業。
- check_manual_fixes.py 通過，83 個註記全對應。verify.py 手冊 28/28 PASS，C14 PASS，沿用既有 waivers。全庫指令仍回傳失敗，C6 列出 14 組重複內容，重建前後逐對相同。未刪除手冊的重複表格或放寬驗證。

基準 1834 個 chunk，修改後 1833 個。文字改變 27 個，刪除 1 個，新增 0 個。另有 1365 個僅 source_sha256 改變。

### 文字

~~~
bvp-com-zh:UM-01-S0604-rev1.2:s019:c000
canopen-en:CANopen-rev8-20260611:s142:c000
canopen-zh:CANopen-rev8-20260115:s032:c000
canopen-zh:CANopen-rev8-20260115:s035:c000
canopen-zh:CANopen-rev8-20260115:s053:c000
canopen-zh:CANopen-rev8-20260115:s067:c000
cia402:CIA402-rev1-20260918:s113:c000
dev-com-en:UM-01-S0605-rev1.0:s019:c001
dev-com-en:UM-01-S0605-rev1.0:s020:c000
dev-com-en:UM-01-S0605-rev1.0:s023:c001
dev-com-en:UM-01-S0605-rev1.0:s025:c000
dev-com-en:UM-01-S0605-rev1.0:s052:c002
dev-com-zh:UM-01-S0577-rev1.5:s019:c000
dev-com-zh:UM-01-S0577-rev1.5:s020:c000
dev-um-en:UM-01-S0631-rev1.1:s046:c001
dev-um-en:UM-01-S0631-rev1.1:s046:c003
dev-um-zh:UM-01-S0700-rev1.7:s025:c000
ev-ss-en:SS-01-S0265-rev5.3:s031:c000
ev-um:UM-01-S0271-rev8.2:s061:c000
lc1-com:UM-01-S0702-rev1.0:s019:c000
lc1-com:UM-01-S0702-rev1.0:s043:c000
m1-um-en:UM-01-S0713-rev1.0:s016:c002
m1-um-en:UM-01-S0713-rev1.0:s018:c000
m1-um-zh:UM-01-S0701-rev1.0:s023:c000
m1-um-zh:UM-01-S0701-rev1.0:s023:c001
m1-um-zh:UM-01-S0701-rev1.0:s027:c000
rms1-cal:RMS1-cal-rev2-20261015:s004:c000
~~~

### 刪除

~~~
m1-um-en:UM-01-S0713-rev1.0:s018:c001
~~~

### 其他欄位

<details><summary>完整 ID</summary>

~~~
bvp-com-zh:UM-01-S0604-rev1.2:s000:c000
bvp-com-zh:UM-01-S0604-rev1.2:s001:c000
bvp-com-zh:UM-01-S0604-rev1.2:s002:c000
bvp-com-zh:UM-01-S0604-rev1.2:s003:c000
bvp-com-zh:UM-01-S0604-rev1.2:s004:c000
bvp-com-zh:UM-01-S0604-rev1.2:s005:c000
bvp-com-zh:UM-01-S0604-rev1.2:s006:c000
bvp-com-zh:UM-01-S0604-rev1.2:s007:c000
bvp-com-zh:UM-01-S0604-rev1.2:s008:c000
bvp-com-zh:UM-01-S0604-rev1.2:s009:c000
bvp-com-zh:UM-01-S0604-rev1.2:s010:c000
bvp-com-zh:UM-01-S0604-rev1.2:s011:c000
bvp-com-zh:UM-01-S0604-rev1.2:s012:c000
bvp-com-zh:UM-01-S0604-rev1.2:s013:c000
bvp-com-zh:UM-01-S0604-rev1.2:s013:c001
bvp-com-zh:UM-01-S0604-rev1.2:s013:c002
bvp-com-zh:UM-01-S0604-rev1.2:s014:c000
bvp-com-zh:UM-01-S0604-rev1.2:s015:c000
bvp-com-zh:UM-01-S0604-rev1.2:s016:c000
bvp-com-zh:UM-01-S0604-rev1.2:s017:c000
bvp-com-zh:UM-01-S0604-rev1.2:s017:c001
bvp-com-zh:UM-01-S0604-rev1.2:s018:c000
bvp-com-zh:UM-01-S0604-rev1.2:s020:c000
bvp-com-zh:UM-01-S0604-rev1.2:s021:c000
bvp-com-zh:UM-01-S0604-rev1.2:s022:c000
bvp-com-zh:UM-01-S0604-rev1.2:s023:c000
bvp-com-zh:UM-01-S0604-rev1.2:s023:c001
bvp-com-zh:UM-01-S0604-rev1.2:s024:c000
bvp-com-zh:UM-01-S0604-rev1.2:s025:c000
bvp-com-zh:UM-01-S0604-rev1.2:s025:c001
bvp-com-zh:UM-01-S0604-rev1.2:s025:c002
bvp-com-zh:UM-01-S0604-rev1.2:s026:c000
bvp-com-zh:UM-01-S0604-rev1.2:s027:c000
bvp-com-zh:UM-01-S0604-rev1.2:s027:c001
bvp-com-zh:UM-01-S0604-rev1.2:s027:c002
bvp-com-zh:UM-01-S0604-rev1.2:s027:c003
bvp-com-zh:UM-01-S0604-rev1.2:s028:c000
bvp-com-zh:UM-01-S0604-rev1.2:s029:c000
bvp-com-zh:UM-01-S0604-rev1.2:s029:c001
bvp-com-zh:UM-01-S0604-rev1.2:s029:c002
bvp-com-zh:UM-01-S0604-rev1.2:s030:c000
bvp-com-zh:UM-01-S0604-rev1.2:s031:c000
bvp-com-zh:UM-01-S0604-rev1.2:s032:c000
bvp-com-zh:UM-01-S0604-rev1.2:s033:c000
bvp-com-zh:UM-01-S0604-rev1.2:s034:c000
bvp-com-zh:UM-01-S0604-rev1.2:s035:c000
bvp-com-zh:UM-01-S0604-rev1.2:s036:c000
bvp-com-zh:UM-01-S0604-rev1.2:s037:c000
bvp-com-zh:UM-01-S0604-rev1.2:s038:c000
bvp-com-zh:UM-01-S0604-rev1.2:s039:c000
bvp-com-zh:UM-01-S0604-rev1.2:s039:c001
bvp-com-zh:UM-01-S0604-rev1.2:s039:c002
bvp-com-zh:UM-01-S0604-rev1.2:s039:c003
bvp-com-zh:UM-01-S0604-rev1.2:s039:c004
bvp-com-zh:UM-01-S0604-rev1.2:s040:c000
bvp-com-zh:UM-01-S0604-rev1.2:s040:c001
bvp-com-zh:UM-01-S0604-rev1.2:s041:c000
bvp-com-zh:UM-01-S0604-rev1.2:s042:c000
bvp-com-zh:UM-01-S0604-rev1.2:s043:c000
bvp-com-zh:UM-01-S0604-rev1.2:s044:c000
bvp-com-zh:UM-01-S0604-rev1.2:s045:c000
bvp-com-zh:UM-01-S0604-rev1.2:s046:c000
bvp-com-zh:UM-01-S0604-rev1.2:s047:c000
bvp-com-zh:UM-01-S0604-rev1.2:s048:c000
bvp-com-zh:UM-01-S0604-rev1.2:s049:c000
bvp-com-zh:UM-01-S0604-rev1.2:s050:c000
bvp-com-zh:UM-01-S0604-rev1.2:s050:c001
bvp-com-zh:UM-01-S0604-rev1.2:s050:c002
bvp-com-zh:UM-01-S0604-rev1.2:s050:c003
bvp-com-zh:UM-01-S0604-rev1.2:s050:c004
bvp-com-zh:UM-01-S0604-rev1.2:s051:c000
bvp-com-zh:UM-01-S0604-rev1.2:s052:c000
canopen-en:CANopen-rev8-20260611:s000:c000
canopen-en:CANopen-rev8-20260611:s001:c000
canopen-en:CANopen-rev8-20260611:s002:c000
canopen-en:CANopen-rev8-20260611:s003:c000
canopen-en:CANopen-rev8-20260611:s005:c000
canopen-en:CANopen-rev8-20260611:s006:c000
canopen-en:CANopen-rev8-20260611:s006:c001
canopen-en:CANopen-rev8-20260611:s007:c000
canopen-en:CANopen-rev8-20260611:s007:c001
canopen-en:CANopen-rev8-20260611:s007:c002
canopen-en:CANopen-rev8-20260611:s008:c000
canopen-en:CANopen-rev8-20260611:s008:c001
canopen-en:CANopen-rev8-20260611:s008:c002
canopen-en:CANopen-rev8-20260611:s008:c003
canopen-en:CANopen-rev8-20260611:s009:c000
canopen-en:CANopen-rev8-20260611:s009:c001
canopen-en:CANopen-rev8-20260611:s009:c002
canopen-en:CANopen-rev8-20260611:s010:c000
canopen-en:CANopen-rev8-20260611:s010:c001
canopen-en:CANopen-rev8-20260611:s012:c000
canopen-en:CANopen-rev8-20260611:s012:c001
canopen-en:CANopen-rev8-20260611:s012:c002
canopen-en:CANopen-rev8-20260611:s013:c000
canopen-en:CANopen-rev8-20260611:s014:c000
canopen-en:CANopen-rev8-20260611:s015:c000
canopen-en:CANopen-rev8-20260611:s016:c000
canopen-en:CANopen-rev8-20260611:s017:c000
canopen-en:CANopen-rev8-20260611:s018:c000
canopen-en:CANopen-rev8-20260611:s019:c000
canopen-en:CANopen-rev8-20260611:s020:c000
canopen-en:CANopen-rev8-20260611:s021:c000
canopen-en:CANopen-rev8-20260611:s021:c001
canopen-en:CANopen-rev8-20260611:s021:c002
canopen-en:CANopen-rev8-20260611:s022:c000
canopen-en:CANopen-rev8-20260611:s022:c001
canopen-en:CANopen-rev8-20260611:s022:c002
canopen-en:CANopen-rev8-20260611:s022:c003
canopen-en:CANopen-rev8-20260611:s024:c000
canopen-en:CANopen-rev8-20260611:s025:c000
canopen-en:CANopen-rev8-20260611:s026:c000
canopen-en:CANopen-rev8-20260611:s027:c000
canopen-en:CANopen-rev8-20260611:s028:c000
canopen-en:CANopen-rev8-20260611:s029:c000
canopen-en:CANopen-rev8-20260611:s030:c000
canopen-en:CANopen-rev8-20260611:s031:c000
canopen-en:CANopen-rev8-20260611:s032:c000
canopen-en:CANopen-rev8-20260611:s033:c000
canopen-en:CANopen-rev8-20260611:s034:c000
canopen-en:CANopen-rev8-20260611:s035:c000
canopen-en:CANopen-rev8-20260611:s036:c000
canopen-en:CANopen-rev8-20260611:s036:c001
canopen-en:CANopen-rev8-20260611:s037:c000
canopen-en:CANopen-rev8-20260611:s037:c001
canopen-en:CANopen-rev8-20260611:s037:c002
canopen-en:CANopen-rev8-20260611:s037:c003
canopen-en:CANopen-rev8-20260611:s037:c004
canopen-en:CANopen-rev8-20260611:s037:c005
canopen-en:CANopen-rev8-20260611:s037:c006
canopen-en:CANopen-rev8-20260611:s037:c007
canopen-en:CANopen-rev8-20260611:s038:c000
canopen-en:CANopen-rev8-20260611:s038:c001
canopen-en:CANopen-rev8-20260611:s038:c002
canopen-en:CANopen-rev8-20260611:s039:c000
canopen-en:CANopen-rev8-20260611:s040:c000
canopen-en:CANopen-rev8-20260611:s041:c000
canopen-en:CANopen-rev8-20260611:s042:c000
canopen-en:CANopen-rev8-20260611:s043:c000
canopen-en:CANopen-rev8-20260611:s044:c000
canopen-en:CANopen-rev8-20260611:s045:c000
canopen-en:CANopen-rev8-20260611:s046:c000
canopen-en:CANopen-rev8-20260611:s047:c000
canopen-en:CANopen-rev8-20260611:s048:c000
canopen-en:CANopen-rev8-20260611:s049:c000
canopen-en:CANopen-rev8-20260611:s050:c000
canopen-en:CANopen-rev8-20260611:s051:c000
canopen-en:CANopen-rev8-20260611:s052:c000
canopen-en:CANopen-rev8-20260611:s052:c001
canopen-en:CANopen-rev8-20260611:s053:c000
canopen-en:CANopen-rev8-20260611:s054:c000
canopen-en:CANopen-rev8-20260611:s054:c001
canopen-en:CANopen-rev8-20260611:s054:c002
canopen-en:CANopen-rev8-20260611:s055:c000
canopen-en:CANopen-rev8-20260611:s056:c000
canopen-en:CANopen-rev8-20260611:s057:c000
canopen-en:CANopen-rev8-20260611:s058:c000
canopen-en:CANopen-rev8-20260611:s058:c001
canopen-en:CANopen-rev8-20260611:s058:c002
canopen-en:CANopen-rev8-20260611:s058:c003
canopen-en:CANopen-rev8-20260611:s058:c004
canopen-en:CANopen-rev8-20260611:s059:c000
canopen-en:CANopen-rev8-20260611:s060:c000
canopen-en:CANopen-rev8-20260611:s060:c001
canopen-en:CANopen-rev8-20260611:s060:c002
canopen-en:CANopen-rev8-20260611:s061:c000
canopen-en:CANopen-rev8-20260611:s061:c001
canopen-en:CANopen-rev8-20260611:s061:c002
canopen-en:CANopen-rev8-20260611:s062:c000
canopen-en:CANopen-rev8-20260611:s062:c001
canopen-en:CANopen-rev8-20260611:s062:c002
canopen-en:CANopen-rev8-20260611:s063:c000
canopen-en:CANopen-rev8-20260611:s064:c000
canopen-en:CANopen-rev8-20260611:s065:c000
canopen-en:CANopen-rev8-20260611:s066:c000
canopen-en:CANopen-rev8-20260611:s066:c001
canopen-en:CANopen-rev8-20260611:s066:c002
canopen-en:CANopen-rev8-20260611:s067:c000
canopen-en:CANopen-rev8-20260611:s068:c000
canopen-en:CANopen-rev8-20260611:s068:c001
canopen-en:CANopen-rev8-20260611:s068:c002
canopen-en:CANopen-rev8-20260611:s069:c000
canopen-en:CANopen-rev8-20260611:s069:c001
canopen-en:CANopen-rev8-20260611:s069:c002
canopen-en:CANopen-rev8-20260611:s070:c000
canopen-en:CANopen-rev8-20260611:s070:c001
canopen-en:CANopen-rev8-20260611:s070:c002
canopen-en:CANopen-rev8-20260611:s071:c000
canopen-en:CANopen-rev8-20260611:s072:c000
canopen-en:CANopen-rev8-20260611:s072:c001
canopen-en:CANopen-rev8-20260611:s073:c000
canopen-en:CANopen-rev8-20260611:s073:c001
canopen-en:CANopen-rev8-20260611:s074:c000
canopen-en:CANopen-rev8-20260611:s075:c000
canopen-en:CANopen-rev8-20260611:s075:c001
canopen-en:CANopen-rev8-20260611:s075:c002
canopen-en:CANopen-rev8-20260611:s075:c003
canopen-en:CANopen-rev8-20260611:s075:c004
canopen-en:CANopen-rev8-20260611:s075:c005
canopen-en:CANopen-rev8-20260611:s075:c006
canopen-en:CANopen-rev8-20260611:s076:c000
canopen-en:CANopen-rev8-20260611:s076:c001
canopen-en:CANopen-rev8-20260611:s076:c002
canopen-en:CANopen-rev8-20260611:s076:c003
canopen-en:CANopen-rev8-20260611:s077:c000
canopen-en:CANopen-rev8-20260611:s077:c001
canopen-en:CANopen-rev8-20260611:s077:c002
canopen-en:CANopen-rev8-20260611:s077:c003
canopen-en:CANopen-rev8-20260611:s078:c000
canopen-en:CANopen-rev8-20260611:s079:c000
canopen-en:CANopen-rev8-20260611:s079:c001
canopen-en:CANopen-rev8-20260611:s079:c002
canopen-en:CANopen-rev8-20260611:s080:c000
canopen-en:CANopen-rev8-20260611:s081:c000
canopen-en:CANopen-rev8-20260611:s082:c000
canopen-en:CANopen-rev8-20260611:s083:c000
canopen-en:CANopen-rev8-20260611:s083:c001
canopen-en:CANopen-rev8-20260611:s084:c000
canopen-en:CANopen-rev8-20260611:s085:c000
canopen-en:CANopen-rev8-20260611:s086:c000
canopen-en:CANopen-rev8-20260611:s087:c000
canopen-en:CANopen-rev8-20260611:s088:c000
canopen-en:CANopen-rev8-20260611:s089:c000
canopen-en:CANopen-rev8-20260611:s090:c000
canopen-en:CANopen-rev8-20260611:s091:c000
canopen-en:CANopen-rev8-20260611:s092:c000
canopen-en:CANopen-rev8-20260611:s093:c000
canopen-en:CANopen-rev8-20260611:s094:c000
canopen-en:CANopen-rev8-20260611:s095:c000
canopen-en:CANopen-rev8-20260611:s096:c000
canopen-en:CANopen-rev8-20260611:s097:c000
canopen-en:CANopen-rev8-20260611:s098:c000
canopen-en:CANopen-rev8-20260611:s099:c000
canopen-en:CANopen-rev8-20260611:s100:c000
canopen-en:CANopen-rev8-20260611:s101:c000
canopen-en:CANopen-rev8-20260611:s102:c000
canopen-en:CANopen-rev8-20260611:s103:c000
canopen-en:CANopen-rev8-20260611:s104:c000
canopen-en:CANopen-rev8-20260611:s105:c000
canopen-en:CANopen-rev8-20260611:s106:c000
canopen-en:CANopen-rev8-20260611:s107:c000
canopen-en:CANopen-rev8-20260611:s108:c000
canopen-en:CANopen-rev8-20260611:s109:c000
canopen-en:CANopen-rev8-20260611:s110:c000
canopen-en:CANopen-rev8-20260611:s111:c000
canopen-en:CANopen-rev8-20260611:s112:c000
canopen-en:CANopen-rev8-20260611:s113:c000
canopen-en:CANopen-rev8-20260611:s114:c000
canopen-en:CANopen-rev8-20260611:s115:c000
canopen-en:CANopen-rev8-20260611:s116:c000
canopen-en:CANopen-rev8-20260611:s117:c000
canopen-en:CANopen-rev8-20260611:s118:c000
canopen-en:CANopen-rev8-20260611:s119:c000
canopen-en:CANopen-rev8-20260611:s120:c000
canopen-en:CANopen-rev8-20260611:s121:c000
canopen-en:CANopen-rev8-20260611:s122:c000
canopen-en:CANopen-rev8-20260611:s124:c000
canopen-en:CANopen-rev8-20260611:s125:c000
canopen-en:CANopen-rev8-20260611:s126:c000
canopen-en:CANopen-rev8-20260611:s127:c000
canopen-en:CANopen-rev8-20260611:s128:c000
canopen-en:CANopen-rev8-20260611:s129:c000
canopen-en:CANopen-rev8-20260611:s130:c000
canopen-en:CANopen-rev8-20260611:s131:c000
canopen-en:CANopen-rev8-20260611:s132:c000
canopen-en:CANopen-rev8-20260611:s133:c000
canopen-en:CANopen-rev8-20260611:s134:c000
canopen-en:CANopen-rev8-20260611:s135:c000
canopen-en:CANopen-rev8-20260611:s136:c000
canopen-en:CANopen-rev8-20260611:s137:c000
canopen-en:CANopen-rev8-20260611:s138:c000
canopen-en:CANopen-rev8-20260611:s139:c000
canopen-en:CANopen-rev8-20260611:s140:c000
canopen-en:CANopen-rev8-20260611:s141:c000
canopen-en:CANopen-rev8-20260611:s143:c000
canopen-en:CANopen-rev8-20260611:s144:c000
canopen-en:CANopen-rev8-20260611:s145:c000
canopen-en:CANopen-rev8-20260611:s146:c000
canopen-en:CANopen-rev8-20260611:s147:c000
canopen-en:CANopen-rev8-20260611:s148:c000
canopen-en:CANopen-rev8-20260611:s149:c000
canopen-en:CANopen-rev8-20260611:s150:c000
canopen-en:CANopen-rev8-20260611:s151:c000
canopen-en:CANopen-rev8-20260611:s152:c000
canopen-en:CANopen-rev8-20260611:s153:c000
canopen-en:CANopen-rev8-20260611:s154:c000
canopen-en:CANopen-rev8-20260611:s155:c000
canopen-en:CANopen-rev8-20260611:s156:c000
canopen-en:CANopen-rev8-20260611:s157:c000
canopen-en:CANopen-rev8-20260611:s158:c000
canopen-en:CANopen-rev8-20260611:s159:c000
canopen-en:CANopen-rev8-20260611:s160:c000
canopen-en:CANopen-rev8-20260611:s161:c000
canopen-en:CANopen-rev8-20260611:s162:c000
canopen-en:CANopen-rev8-20260611:s163:c000
canopen-en:CANopen-rev8-20260611:s164:c000
canopen-en:CANopen-rev8-20260611:s165:c000
canopen-en:CANopen-rev8-20260611:s166:c000
canopen-en:CANopen-rev8-20260611:s167:c000
canopen-en:CANopen-rev8-20260611:s168:c000
canopen-en:CANopen-rev8-20260611:s169:c000
canopen-en:CANopen-rev8-20260611:s170:c000
canopen-en:CANopen-rev8-20260611:s171:c000
canopen-en:CANopen-rev8-20260611:s172:c000
canopen-en:CANopen-rev8-20260611:s173:c000
canopen-en:CANopen-rev8-20260611:s174:c000
canopen-en:CANopen-rev8-20260611:s175:c000
canopen-en:CANopen-rev8-20260611:s176:c000
canopen-en:CANopen-rev8-20260611:s177:c000
canopen-en:CANopen-rev8-20260611:s178:c000
canopen-en:CANopen-rev8-20260611:s179:c000
canopen-en:CANopen-rev8-20260611:s180:c000
canopen-en:CANopen-rev8-20260611:s181:c000
canopen-en:CANopen-rev8-20260611:s182:c000
canopen-en:CANopen-rev8-20260611:s182:c001
canopen-en:CANopen-rev8-20260611:s182:c002
canopen-en:CANopen-rev8-20260611:s183:c000
canopen-en:CANopen-rev8-20260611:s184:c000
canopen-en:CANopen-rev8-20260611:s184:c001
canopen-en:CANopen-rev8-20260611:s184:c002
canopen-en:CANopen-rev8-20260611:s184:c003
canopen-en:CANopen-rev8-20260611:s184:c004
canopen-en:CANopen-rev8-20260611:s184:c005
canopen-en:CANopen-rev8-20260611:s184:c006
canopen-en:CANopen-rev8-20260611:s184:c007
canopen-en:CANopen-rev8-20260611:s185:c000
canopen-en:CANopen-rev8-20260611:s185:c001
canopen-en:CANopen-rev8-20260611:s186:c000
canopen-en:CANopen-rev8-20260611:s187:c000
canopen-en:CANopen-rev8-20260611:s188:c000
canopen-en:CANopen-rev8-20260611:s189:c000
canopen-en:CANopen-rev8-20260611:s190:c000
canopen-en:CANopen-rev8-20260611:s191:c000
canopen-zh:CANopen-rev8-20260115:s000:c000
canopen-zh:CANopen-rev8-20260115:s001:c000
canopen-zh:CANopen-rev8-20260115:s002:c000
canopen-zh:CANopen-rev8-20260115:s003:c000
canopen-zh:CANopen-rev8-20260115:s005:c000
canopen-zh:CANopen-rev8-20260115:s006:c000
canopen-zh:CANopen-rev8-20260115:s006:c001
canopen-zh:CANopen-rev8-20260115:s007:c000
canopen-zh:CANopen-rev8-20260115:s007:c001
canopen-zh:CANopen-rev8-20260115:s008:c000
canopen-zh:CANopen-rev8-20260115:s008:c001
canopen-zh:CANopen-rev8-20260115:s008:c002
canopen-zh:CANopen-rev8-20260115:s008:c003
canopen-zh:CANopen-rev8-20260115:s009:c000
canopen-zh:CANopen-rev8-20260115:s009:c001
canopen-zh:CANopen-rev8-20260115:s009:c002
canopen-zh:CANopen-rev8-20260115:s010:c000
canopen-zh:CANopen-rev8-20260115:s010:c001
canopen-zh:CANopen-rev8-20260115:s012:c000
canopen-zh:CANopen-rev8-20260115:s012:c001
canopen-zh:CANopen-rev8-20260115:s013:c000
canopen-zh:CANopen-rev8-20260115:s014:c000
canopen-zh:CANopen-rev8-20260115:s015:c000
canopen-zh:CANopen-rev8-20260115:s016:c000
canopen-zh:CANopen-rev8-20260115:s017:c000
canopen-zh:CANopen-rev8-20260115:s018:c000
canopen-zh:CANopen-rev8-20260115:s019:c000
canopen-zh:CANopen-rev8-20260115:s020:c000
canopen-zh:CANopen-rev8-20260115:s021:c000
canopen-zh:CANopen-rev8-20260115:s021:c001
canopen-zh:CANopen-rev8-20260115:s022:c000
canopen-zh:CANopen-rev8-20260115:s022:c001
canopen-zh:CANopen-rev8-20260115:s022:c002
canopen-zh:CANopen-rev8-20260115:s024:c000
canopen-zh:CANopen-rev8-20260115:s025:c000
canopen-zh:CANopen-rev8-20260115:s026:c000
canopen-zh:CANopen-rev8-20260115:s027:c000
canopen-zh:CANopen-rev8-20260115:s029:c000
canopen-zh:CANopen-rev8-20260115:s030:c000
canopen-zh:CANopen-rev8-20260115:s031:c000
canopen-zh:CANopen-rev8-20260115:s033:c000
canopen-zh:CANopen-rev8-20260115:s034:c000
canopen-zh:CANopen-rev8-20260115:s036:c000
canopen-zh:CANopen-rev8-20260115:s036:c001
canopen-zh:CANopen-rev8-20260115:s037:c000
canopen-zh:CANopen-rev8-20260115:s038:c000
canopen-zh:CANopen-rev8-20260115:s038:c001
canopen-zh:CANopen-rev8-20260115:s038:c002
canopen-zh:CANopen-rev8-20260115:s039:c000
canopen-zh:CANopen-rev8-20260115:s039:c001
canopen-zh:CANopen-rev8-20260115:s039:c002
canopen-zh:CANopen-rev8-20260115:s040:c000
canopen-zh:CANopen-rev8-20260115:s040:c001
canopen-zh:CANopen-rev8-20260115:s041:c000
canopen-zh:CANopen-rev8-20260115:s043:c000
canopen-zh:CANopen-rev8-20260115:s044:c000
canopen-zh:CANopen-rev8-20260115:s045:c000
canopen-zh:CANopen-rev8-20260115:s046:c000
canopen-zh:CANopen-rev8-20260115:s047:c000
canopen-zh:CANopen-rev8-20260115:s048:c000
canopen-zh:CANopen-rev8-20260115:s049:c000
canopen-zh:CANopen-rev8-20260115:s050:c000
canopen-zh:CANopen-rev8-20260115:s051:c000
canopen-zh:CANopen-rev8-20260115:s052:c000
canopen-zh:CANopen-rev8-20260115:s054:c000
canopen-zh:CANopen-rev8-20260115:s054:c001
canopen-zh:CANopen-rev8-20260115:s055:c000
canopen-zh:CANopen-rev8-20260115:s056:c000
canopen-zh:CANopen-rev8-20260115:s056:c001
canopen-zh:CANopen-rev8-20260115:s057:c000
canopen-zh:CANopen-rev8-20260115:s058:c000
canopen-zh:CANopen-rev8-20260115:s059:c000
canopen-zh:CANopen-rev8-20260115:s060:c000
canopen-zh:CANopen-rev8-20260115:s060:c001
canopen-zh:CANopen-rev8-20260115:s061:c000
canopen-zh:CANopen-rev8-20260115:s062:c000
canopen-zh:CANopen-rev8-20260115:s062:c001
canopen-zh:CANopen-rev8-20260115:s062:c002
canopen-zh:CANopen-rev8-20260115:s063:c000
canopen-zh:CANopen-rev8-20260115:s063:c001
canopen-zh:CANopen-rev8-20260115:s063:c002
canopen-zh:CANopen-rev8-20260115:s064:c000
canopen-zh:CANopen-rev8-20260115:s064:c001
canopen-zh:CANopen-rev8-20260115:s064:c002
canopen-zh:CANopen-rev8-20260115:s065:c000
canopen-zh:CANopen-rev8-20260115:s066:c000
canopen-zh:CANopen-rev8-20260115:s068:c000
canopen-zh:CANopen-rev8-20260115:s068:c001
canopen-zh:CANopen-rev8-20260115:s069:c000
canopen-zh:CANopen-rev8-20260115:s070:c000
canopen-zh:CANopen-rev8-20260115:s070:c001
canopen-zh:CANopen-rev8-20260115:s070:c002
canopen-zh:CANopen-rev8-20260115:s071:c000
canopen-zh:CANopen-rev8-20260115:s071:c001
canopen-zh:CANopen-rev8-20260115:s071:c002
canopen-zh:CANopen-rev8-20260115:s072:c000
canopen-zh:CANopen-rev8-20260115:s072:c001
canopen-zh:CANopen-rev8-20260115:s073:c000
canopen-zh:CANopen-rev8-20260115:s074:c000
canopen-zh:CANopen-rev8-20260115:s074:c001
canopen-zh:CANopen-rev8-20260115:s075:c000
canopen-zh:CANopen-rev8-20260115:s076:c000
canopen-zh:CANopen-rev8-20260115:s077:c000
canopen-zh:CANopen-rev8-20260115:s077:c001
canopen-zh:CANopen-rev8-20260115:s077:c002
canopen-zh:CANopen-rev8-20260115:s077:c003
canopen-zh:CANopen-rev8-20260115:s077:c004
canopen-zh:CANopen-rev8-20260115:s077:c005
canopen-zh:CANopen-rev8-20260115:s077:c006
canopen-zh:CANopen-rev8-20260115:s078:c000
canopen-zh:CANopen-rev8-20260115:s078:c001
canopen-zh:CANopen-rev8-20260115:s078:c002
canopen-zh:CANopen-rev8-20260115:s079:c000
canopen-zh:CANopen-rev8-20260115:s079:c001
canopen-zh:CANopen-rev8-20260115:s079:c002
canopen-zh:CANopen-rev8-20260115:s080:c000
canopen-zh:CANopen-rev8-20260115:s081:c000
canopen-zh:CANopen-rev8-20260115:s081:c001
canopen-zh:CANopen-rev8-20260115:s081:c002
canopen-zh:CANopen-rev8-20260115:s082:c000
canopen-zh:CANopen-rev8-20260115:s083:c000
canopen-zh:CANopen-rev8-20260115:s084:c000
canopen-zh:CANopen-rev8-20260115:s085:c000
canopen-zh:CANopen-rev8-20260115:s085:c001
canopen-zh:CANopen-rev8-20260115:s086:c000
canopen-zh:CANopen-rev8-20260115:s087:c000
canopen-zh:CANopen-rev8-20260115:s088:c000
canopen-zh:CANopen-rev8-20260115:s089:c000
canopen-zh:CANopen-rev8-20260115:s090:c000
canopen-zh:CANopen-rev8-20260115:s091:c000
canopen-zh:CANopen-rev8-20260115:s092:c000
canopen-zh:CANopen-rev8-20260115:s093:c000
canopen-zh:CANopen-rev8-20260115:s094:c000
canopen-zh:CANopen-rev8-20260115:s095:c000
canopen-zh:CANopen-rev8-20260115:s096:c000
canopen-zh:CANopen-rev8-20260115:s097:c000
canopen-zh:CANopen-rev8-20260115:s098:c000
canopen-zh:CANopen-rev8-20260115:s099:c000
canopen-zh:CANopen-rev8-20260115:s100:c000
canopen-zh:CANopen-rev8-20260115:s101:c000
canopen-zh:CANopen-rev8-20260115:s102:c000
canopen-zh:CANopen-rev8-20260115:s103:c000
canopen-zh:CANopen-rev8-20260115:s104:c000
canopen-zh:CANopen-rev8-20260115:s105:c000
canopen-zh:CANopen-rev8-20260115:s106:c000
canopen-zh:CANopen-rev8-20260115:s107:c000
canopen-zh:CANopen-rev8-20260115:s108:c000
canopen-zh:CANopen-rev8-20260115:s109:c000
canopen-zh:CANopen-rev8-20260115:s110:c000
canopen-zh:CANopen-rev8-20260115:s111:c000
canopen-zh:CANopen-rev8-20260115:s112:c000
canopen-zh:CANopen-rev8-20260115:s113:c000
canopen-zh:CANopen-rev8-20260115:s114:c000
canopen-zh:CANopen-rev8-20260115:s115:c000
canopen-zh:CANopen-rev8-20260115:s116:c000
canopen-zh:CANopen-rev8-20260115:s117:c000
canopen-zh:CANopen-rev8-20260115:s118:c000
canopen-zh:CANopen-rev8-20260115:s119:c000
canopen-zh:CANopen-rev8-20260115:s120:c000
canopen-zh:CANopen-rev8-20260115:s121:c000
canopen-zh:CANopen-rev8-20260115:s122:c000
canopen-zh:CANopen-rev8-20260115:s123:c000
canopen-zh:CANopen-rev8-20260115:s124:c000
canopen-zh:CANopen-rev8-20260115:s125:c000
canopen-zh:CANopen-rev8-20260115:s127:c000
canopen-zh:CANopen-rev8-20260115:s128:c000
canopen-zh:CANopen-rev8-20260115:s129:c000
canopen-zh:CANopen-rev8-20260115:s130:c000
canopen-zh:CANopen-rev8-20260115:s131:c000
canopen-zh:CANopen-rev8-20260115:s132:c000
canopen-zh:CANopen-rev8-20260115:s133:c000
canopen-zh:CANopen-rev8-20260115:s134:c000
canopen-zh:CANopen-rev8-20260115:s135:c000
canopen-zh:CANopen-rev8-20260115:s136:c000
canopen-zh:CANopen-rev8-20260115:s137:c000
canopen-zh:CANopen-rev8-20260115:s138:c000
canopen-zh:CANopen-rev8-20260115:s139:c000
canopen-zh:CANopen-rev8-20260115:s140:c000
canopen-zh:CANopen-rev8-20260115:s141:c000
canopen-zh:CANopen-rev8-20260115:s142:c000
canopen-zh:CANopen-rev8-20260115:s143:c000
canopen-zh:CANopen-rev8-20260115:s144:c000
canopen-zh:CANopen-rev8-20260115:s145:c000
canopen-zh:CANopen-rev8-20260115:s146:c000
canopen-zh:CANopen-rev8-20260115:s147:c000
canopen-zh:CANopen-rev8-20260115:s148:c000
canopen-zh:CANopen-rev8-20260115:s149:c000
canopen-zh:CANopen-rev8-20260115:s150:c000
canopen-zh:CANopen-rev8-20260115:s151:c000
canopen-zh:CANopen-rev8-20260115:s152:c000
canopen-zh:CANopen-rev8-20260115:s153:c000
canopen-zh:CANopen-rev8-20260115:s154:c000
canopen-zh:CANopen-rev8-20260115:s155:c000
canopen-zh:CANopen-rev8-20260115:s156:c000
canopen-zh:CANopen-rev8-20260115:s157:c000
canopen-zh:CANopen-rev8-20260115:s158:c000
canopen-zh:CANopen-rev8-20260115:s159:c000
canopen-zh:CANopen-rev8-20260115:s160:c000
canopen-zh:CANopen-rev8-20260115:s161:c000
canopen-zh:CANopen-rev8-20260115:s162:c000
canopen-zh:CANopen-rev8-20260115:s163:c000
canopen-zh:CANopen-rev8-20260115:s164:c000
canopen-zh:CANopen-rev8-20260115:s165:c000
canopen-zh:CANopen-rev8-20260115:s166:c000
canopen-zh:CANopen-rev8-20260115:s167:c000
canopen-zh:CANopen-rev8-20260115:s168:c000
canopen-zh:CANopen-rev8-20260115:s169:c000
canopen-zh:CANopen-rev8-20260115:s170:c000
canopen-zh:CANopen-rev8-20260115:s171:c000
canopen-zh:CANopen-rev8-20260115:s172:c000
canopen-zh:CANopen-rev8-20260115:s173:c000
canopen-zh:CANopen-rev8-20260115:s174:c000
canopen-zh:CANopen-rev8-20260115:s175:c000
canopen-zh:CANopen-rev8-20260115:s176:c000
canopen-zh:CANopen-rev8-20260115:s177:c000
canopen-zh:CANopen-rev8-20260115:s178:c000
canopen-zh:CANopen-rev8-20260115:s179:c000
canopen-zh:CANopen-rev8-20260115:s180:c000
canopen-zh:CANopen-rev8-20260115:s181:c000
canopen-zh:CANopen-rev8-20260115:s182:c000
canopen-zh:CANopen-rev8-20260115:s183:c000
canopen-zh:CANopen-rev8-20260115:s184:c000
canopen-zh:CANopen-rev8-20260115:s185:c000
canopen-zh:CANopen-rev8-20260115:s186:c000
canopen-zh:CANopen-rev8-20260115:s187:c000
canopen-zh:CANopen-rev8-20260115:s187:c001
canopen-zh:CANopen-rev8-20260115:s188:c000
canopen-zh:CANopen-rev8-20260115:s189:c000
canopen-zh:CANopen-rev8-20260115:s189:c001
canopen-zh:CANopen-rev8-20260115:s189:c002
canopen-zh:CANopen-rev8-20260115:s189:c003
canopen-zh:CANopen-rev8-20260115:s189:c004
canopen-zh:CANopen-rev8-20260115:s189:c005
canopen-zh:CANopen-rev8-20260115:s189:c006
canopen-zh:CANopen-rev8-20260115:s190:c000
canopen-zh:CANopen-rev8-20260115:s190:c001
canopen-zh:CANopen-rev8-20260115:s191:c000
canopen-zh:CANopen-rev8-20260115:s192:c000
canopen-zh:CANopen-rev8-20260115:s193:c000
canopen-zh:CANopen-rev8-20260115:s194:c000
canopen-zh:CANopen-rev8-20260115:s195:c000
canopen-zh:CANopen-rev8-20260115:s196:c000
cia402:CIA402-rev1-20260918:s000:c000
cia402:CIA402-rev1-20260918:s001:c000
cia402:CIA402-rev1-20260918:s002:c000
cia402:CIA402-rev1-20260918:s002:c001
cia402:CIA402-rev1-20260918:s003:c000
cia402:CIA402-rev1-20260918:s004:c000
cia402:CIA402-rev1-20260918:s005:c000
cia402:CIA402-rev1-20260918:s006:c000
cia402:CIA402-rev1-20260918:s006:c001
cia402:CIA402-rev1-20260918:s007:c000
cia402:CIA402-rev1-20260918:s008:c000
cia402:CIA402-rev1-20260918:s009:c000
cia402:CIA402-rev1-20260918:s010:c000
cia402:CIA402-rev1-20260918:s011:c000
cia402:CIA402-rev1-20260918:s012:c000
cia402:CIA402-rev1-20260918:s013:c000
cia402:CIA402-rev1-20260918:s014:c000
cia402:CIA402-rev1-20260918:s015:c000
cia402:CIA402-rev1-20260918:s016:c000
cia402:CIA402-rev1-20260918:s017:c000
cia402:CIA402-rev1-20260918:s018:c000
cia402:CIA402-rev1-20260918:s019:c000
cia402:CIA402-rev1-20260918:s020:c000
cia402:CIA402-rev1-20260918:s021:c000
cia402:CIA402-rev1-20260918:s022:c000
cia402:CIA402-rev1-20260918:s023:c000
cia402:CIA402-rev1-20260918:s024:c000
cia402:CIA402-rev1-20260918:s025:c000
cia402:CIA402-rev1-20260918:s026:c000
cia402:CIA402-rev1-20260918:s027:c000
cia402:CIA402-rev1-20260918:s028:c000
cia402:CIA402-rev1-20260918:s029:c000
cia402:CIA402-rev1-20260918:s030:c000
cia402:CIA402-rev1-20260918:s031:c000
cia402:CIA402-rev1-20260918:s032:c000
cia402:CIA402-rev1-20260918:s033:c000
cia402:CIA402-rev1-20260918:s034:c000
cia402:CIA402-rev1-20260918:s035:c000
cia402:CIA402-rev1-20260918:s036:c000
cia402:CIA402-rev1-20260918:s037:c000
cia402:CIA402-rev1-20260918:s038:c000
cia402:CIA402-rev1-20260918:s039:c000
cia402:CIA402-rev1-20260918:s040:c000
cia402:CIA402-rev1-20260918:s041:c000
cia402:CIA402-rev1-20260918:s042:c000
cia402:CIA402-rev1-20260918:s043:c000
cia402:CIA402-rev1-20260918:s044:c000
cia402:CIA402-rev1-20260918:s045:c000
cia402:CIA402-rev1-20260918:s046:c000
cia402:CIA402-rev1-20260918:s048:c000
cia402:CIA402-rev1-20260918:s049:c000
cia402:CIA402-rev1-20260918:s050:c000
cia402:CIA402-rev1-20260918:s051:c000
cia402:CIA402-rev1-20260918:s052:c000
cia402:CIA402-rev1-20260918:s053:c000
cia402:CIA402-rev1-20260918:s054:c000
cia402:CIA402-rev1-20260918:s055:c000
cia402:CIA402-rev1-20260918:s056:c000
cia402:CIA402-rev1-20260918:s057:c000
cia402:CIA402-rev1-20260918:s058:c000
cia402:CIA402-rev1-20260918:s059:c000
cia402:CIA402-rev1-20260918:s060:c000
cia402:CIA402-rev1-20260918:s061:c000
cia402:CIA402-rev1-20260918:s062:c000
cia402:CIA402-rev1-20260918:s063:c000
cia402:CIA402-rev1-20260918:s064:c000
cia402:CIA402-rev1-20260918:s065:c000
cia402:CIA402-rev1-20260918:s066:c000
cia402:CIA402-rev1-20260918:s067:c000
cia402:CIA402-rev1-20260918:s068:c000
cia402:CIA402-rev1-20260918:s069:c000
cia402:CIA402-rev1-20260918:s070:c000
cia402:CIA402-rev1-20260918:s071:c000
cia402:CIA402-rev1-20260918:s072:c000
cia402:CIA402-rev1-20260918:s073:c000
cia402:CIA402-rev1-20260918:s074:c000
cia402:CIA402-rev1-20260918:s075:c000
cia402:CIA402-rev1-20260918:s076:c000
cia402:CIA402-rev1-20260918:s077:c000
cia402:CIA402-rev1-20260918:s078:c000
cia402:CIA402-rev1-20260918:s079:c000
cia402:CIA402-rev1-20260918:s080:c000
cia402:CIA402-rev1-20260918:s081:c000
cia402:CIA402-rev1-20260918:s082:c000
cia402:CIA402-rev1-20260918:s083:c000
cia402:CIA402-rev1-20260918:s084:c000
cia402:CIA402-rev1-20260918:s085:c000
cia402:CIA402-rev1-20260918:s086:c000
cia402:CIA402-rev1-20260918:s087:c000
cia402:CIA402-rev1-20260918:s088:c000
cia402:CIA402-rev1-20260918:s089:c000
cia402:CIA402-rev1-20260918:s090:c000
cia402:CIA402-rev1-20260918:s091:c000
cia402:CIA402-rev1-20260918:s092:c000
cia402:CIA402-rev1-20260918:s093:c000
cia402:CIA402-rev1-20260918:s094:c000
cia402:CIA402-rev1-20260918:s095:c000
cia402:CIA402-rev1-20260918:s096:c000
cia402:CIA402-rev1-20260918:s097:c000
cia402:CIA402-rev1-20260918:s098:c000
cia402:CIA402-rev1-20260918:s099:c000
cia402:CIA402-rev1-20260918:s100:c000
cia402:CIA402-rev1-20260918:s101:c000
cia402:CIA402-rev1-20260918:s102:c000
cia402:CIA402-rev1-20260918:s103:c000
cia402:CIA402-rev1-20260918:s104:c000
cia402:CIA402-rev1-20260918:s105:c000
cia402:CIA402-rev1-20260918:s106:c000
cia402:CIA402-rev1-20260918:s107:c000
cia402:CIA402-rev1-20260918:s108:c000
cia402:CIA402-rev1-20260918:s108:c001
cia402:CIA402-rev1-20260918:s109:c000
cia402:CIA402-rev1-20260918:s110:c000
cia402:CIA402-rev1-20260918:s111:c000
cia402:CIA402-rev1-20260918:s112:c000
cia402:CIA402-rev1-20260918:s114:c000
dev-com-en:UM-01-S0605-rev1.0:s000:c000
dev-com-en:UM-01-S0605-rev1.0:s001:c000
dev-com-en:UM-01-S0605-rev1.0:s002:c000
dev-com-en:UM-01-S0605-rev1.0:s003:c000
dev-com-en:UM-01-S0605-rev1.0:s004:c000
dev-com-en:UM-01-S0605-rev1.0:s005:c000
dev-com-en:UM-01-S0605-rev1.0:s006:c000
dev-com-en:UM-01-S0605-rev1.0:s007:c000
dev-com-en:UM-01-S0605-rev1.0:s008:c000
dev-com-en:UM-01-S0605-rev1.0:s009:c000
dev-com-en:UM-01-S0605-rev1.0:s010:c000
dev-com-en:UM-01-S0605-rev1.0:s010:c001
dev-com-en:UM-01-S0605-rev1.0:s011:c000
dev-com-en:UM-01-S0605-rev1.0:s011:c001
dev-com-en:UM-01-S0605-rev1.0:s012:c000
dev-com-en:UM-01-S0605-rev1.0:s012:c001
dev-com-en:UM-01-S0605-rev1.0:s013:c000
dev-com-en:UM-01-S0605-rev1.0:s013:c001
dev-com-en:UM-01-S0605-rev1.0:s013:c002
dev-com-en:UM-01-S0605-rev1.0:s014:c000
dev-com-en:UM-01-S0605-rev1.0:s015:c000
dev-com-en:UM-01-S0605-rev1.0:s016:c000
dev-com-en:UM-01-S0605-rev1.0:s017:c000
dev-com-en:UM-01-S0605-rev1.0:s017:c001
dev-com-en:UM-01-S0605-rev1.0:s017:c002
dev-com-en:UM-01-S0605-rev1.0:s017:c003
dev-com-en:UM-01-S0605-rev1.0:s018:c000
dev-com-en:UM-01-S0605-rev1.0:s019:c000
dev-com-en:UM-01-S0605-rev1.0:s019:c002
dev-com-en:UM-01-S0605-rev1.0:s019:c003
dev-com-en:UM-01-S0605-rev1.0:s021:c000
dev-com-en:UM-01-S0605-rev1.0:s021:c001
dev-com-en:UM-01-S0605-rev1.0:s021:c002
dev-com-en:UM-01-S0605-rev1.0:s022:c000
dev-com-en:UM-01-S0605-rev1.0:s023:c000
dev-com-en:UM-01-S0605-rev1.0:s024:c000
dev-com-en:UM-01-S0605-rev1.0:s026:c000
dev-com-en:UM-01-S0605-rev1.0:s026:c001
dev-com-en:UM-01-S0605-rev1.0:s027:c000
dev-com-en:UM-01-S0605-rev1.0:s027:c001
dev-com-en:UM-01-S0605-rev1.0:s028:c000
dev-com-en:UM-01-S0605-rev1.0:s028:c001
dev-com-en:UM-01-S0605-rev1.0:s029:c000
dev-com-en:UM-01-S0605-rev1.0:s029:c001
dev-com-en:UM-01-S0605-rev1.0:s029:c002
dev-com-en:UM-01-S0605-rev1.0:s029:c003
dev-com-en:UM-01-S0605-rev1.0:s030:c000
dev-com-en:UM-01-S0605-rev1.0:s031:c000
dev-com-en:UM-01-S0605-rev1.0:s031:c001
dev-com-en:UM-01-S0605-rev1.0:s031:c002
dev-com-en:UM-01-S0605-rev1.0:s031:c003
dev-com-en:UM-01-S0605-rev1.0:s032:c000
dev-com-en:UM-01-S0605-rev1.0:s033:c000
dev-com-en:UM-01-S0605-rev1.0:s034:c000
dev-com-en:UM-01-S0605-rev1.0:s034:c001
dev-com-en:UM-01-S0605-rev1.0:s035:c000
dev-com-en:UM-01-S0605-rev1.0:s036:c000
dev-com-en:UM-01-S0605-rev1.0:s037:c000
dev-com-en:UM-01-S0605-rev1.0:s038:c000
dev-com-en:UM-01-S0605-rev1.0:s038:c001
dev-com-en:UM-01-S0605-rev1.0:s038:c002
dev-com-en:UM-01-S0605-rev1.0:s039:c000
dev-com-en:UM-01-S0605-rev1.0:s040:c000
dev-com-en:UM-01-S0605-rev1.0:s040:c001
dev-com-en:UM-01-S0605-rev1.0:s041:c000
dev-com-en:UM-01-S0605-rev1.0:s041:c001
dev-com-en:UM-01-S0605-rev1.0:s041:c002
dev-com-en:UM-01-S0605-rev1.0:s041:c003
dev-com-en:UM-01-S0605-rev1.0:s042:c000
dev-com-en:UM-01-S0605-rev1.0:s042:c001
dev-com-en:UM-01-S0605-rev1.0:s043:c000
dev-com-en:UM-01-S0605-rev1.0:s044:c000
dev-com-en:UM-01-S0605-rev1.0:s045:c000
dev-com-en:UM-01-S0605-rev1.0:s045:c001
dev-com-en:UM-01-S0605-rev1.0:s046:c000
dev-com-en:UM-01-S0605-rev1.0:s047:c000
dev-com-en:UM-01-S0605-rev1.0:s048:c000
dev-com-en:UM-01-S0605-rev1.0:s048:c001
dev-com-en:UM-01-S0605-rev1.0:s049:c000
dev-com-en:UM-01-S0605-rev1.0:s050:c000
dev-com-en:UM-01-S0605-rev1.0:s050:c001
dev-com-en:UM-01-S0605-rev1.0:s051:c000
dev-com-en:UM-01-S0605-rev1.0:s051:c001
dev-com-en:UM-01-S0605-rev1.0:s052:c000
dev-com-en:UM-01-S0605-rev1.0:s052:c001
dev-com-en:UM-01-S0605-rev1.0:s052:c003
dev-com-en:UM-01-S0605-rev1.0:s052:c004
dev-com-en:UM-01-S0605-rev1.0:s053:c000
dev-com-en:UM-01-S0605-rev1.0:s054:c000
dev-com-en:UM-01-S0605-rev1.0:s055:c000
dev-com-en:UM-01-S0605-rev1.0:s056:c000
dev-com-zh:UM-01-S0577-rev1.5:s000:c000
dev-com-zh:UM-01-S0577-rev1.5:s001:c000
dev-com-zh:UM-01-S0577-rev1.5:s002:c000
dev-com-zh:UM-01-S0577-rev1.5:s003:c000
dev-com-zh:UM-01-S0577-rev1.5:s004:c000
dev-com-zh:UM-01-S0577-rev1.5:s005:c000
dev-com-zh:UM-01-S0577-rev1.5:s006:c000
dev-com-zh:UM-01-S0577-rev1.5:s007:c000
dev-com-zh:UM-01-S0577-rev1.5:s007:c001
dev-com-zh:UM-01-S0577-rev1.5:s008:c000
dev-com-zh:UM-01-S0577-rev1.5:s009:c000
dev-com-zh:UM-01-S0577-rev1.5:s009:c001
dev-com-zh:UM-01-S0577-rev1.5:s009:c002
dev-com-zh:UM-01-S0577-rev1.5:s010:c000
dev-com-zh:UM-01-S0577-rev1.5:s011:c000
dev-com-zh:UM-01-S0577-rev1.5:s012:c000
dev-com-zh:UM-01-S0577-rev1.5:s013:c000
dev-com-zh:UM-01-S0577-rev1.5:s013:c001
dev-com-zh:UM-01-S0577-rev1.5:s013:c002
dev-com-zh:UM-01-S0577-rev1.5:s014:c000
dev-com-zh:UM-01-S0577-rev1.5:s015:c000
dev-com-zh:UM-01-S0577-rev1.5:s015:c001
dev-com-zh:UM-01-S0577-rev1.5:s016:c000
dev-com-zh:UM-01-S0577-rev1.5:s017:c000
dev-com-zh:UM-01-S0577-rev1.5:s018:c000
dev-com-zh:UM-01-S0577-rev1.5:s019:c001
dev-com-zh:UM-01-S0577-rev1.5:s019:c002
dev-com-zh:UM-01-S0577-rev1.5:s021:c000
dev-com-zh:UM-01-S0577-rev1.5:s022:c000
dev-com-zh:UM-01-S0577-rev1.5:s023:c000
dev-com-zh:UM-01-S0577-rev1.5:s023:c001
dev-com-zh:UM-01-S0577-rev1.5:s023:c002
dev-com-zh:UM-01-S0577-rev1.5:s024:c000
dev-com-zh:UM-01-S0577-rev1.5:s025:c000
dev-com-zh:UM-01-S0577-rev1.5:s025:c001
dev-com-zh:UM-01-S0577-rev1.5:s025:c002
dev-com-zh:UM-01-S0577-rev1.5:s025:c003
dev-com-zh:UM-01-S0577-rev1.5:s026:c000
dev-com-zh:UM-01-S0577-rev1.5:s027:c000
dev-com-zh:UM-01-S0577-rev1.5:s028:c000
dev-com-zh:UM-01-S0577-rev1.5:s029:c000
dev-com-zh:UM-01-S0577-rev1.5:s030:c000
dev-com-zh:UM-01-S0577-rev1.5:s031:c000
dev-com-zh:UM-01-S0577-rev1.5:s032:c000
dev-com-zh:UM-01-S0577-rev1.5:s033:c000
dev-com-zh:UM-01-S0577-rev1.5:s034:c000
dev-com-zh:UM-01-S0577-rev1.5:s035:c000
dev-com-zh:UM-01-S0577-rev1.5:s036:c000
dev-com-zh:UM-01-S0577-rev1.5:s037:c000
dev-com-zh:UM-01-S0577-rev1.5:s038:c000
dev-com-zh:UM-01-S0577-rev1.5:s039:c000
dev-com-zh:UM-01-S0577-rev1.5:s040:c000
dev-com-zh:UM-01-S0577-rev1.5:s040:c001
dev-com-zh:UM-01-S0577-rev1.5:s041:c000
dev-com-zh:UM-01-S0577-rev1.5:s042:c000
dev-com-zh:UM-01-S0577-rev1.5:s043:c000
dev-com-zh:UM-01-S0577-rev1.5:s044:c000
dev-com-zh:UM-01-S0577-rev1.5:s045:c000
dev-com-zh:UM-01-S0577-rev1.5:s046:c000
dev-com-zh:UM-01-S0577-rev1.5:s047:c000
dev-com-zh:UM-01-S0577-rev1.5:s048:c000
dev-com-zh:UM-01-S0577-rev1.5:s049:c000
dev-com-zh:UM-01-S0577-rev1.5:s050:c000
dev-com-zh:UM-01-S0577-rev1.5:s051:c000
dev-com-zh:UM-01-S0577-rev1.5:s051:c001
dev-com-zh:UM-01-S0577-rev1.5:s052:c000
dev-com-zh:UM-01-S0577-rev1.5:s053:c000
dev-um-en:UM-01-S0631-rev1.1:s000:c000
dev-um-en:UM-01-S0631-rev1.1:s001:c000
dev-um-en:UM-01-S0631-rev1.1:s002:c000
dev-um-en:UM-01-S0631-rev1.1:s003:c000
dev-um-en:UM-01-S0631-rev1.1:s003:c001
dev-um-en:UM-01-S0631-rev1.1:s003:c002
dev-um-en:UM-01-S0631-rev1.1:s004:c000
dev-um-en:UM-01-S0631-rev1.1:s005:c000
dev-um-en:UM-01-S0631-rev1.1:s006:c000
dev-um-en:UM-01-S0631-rev1.1:s006:c001
dev-um-en:UM-01-S0631-rev1.1:s007:c000
dev-um-en:UM-01-S0631-rev1.1:s007:c001
dev-um-en:UM-01-S0631-rev1.1:s008:c000
dev-um-en:UM-01-S0631-rev1.1:s009:c000
dev-um-en:UM-01-S0631-rev1.1:s010:c000
dev-um-en:UM-01-S0631-rev1.1:s011:c000
dev-um-en:UM-01-S0631-rev1.1:s012:c000
dev-um-en:UM-01-S0631-rev1.1:s013:c000
dev-um-en:UM-01-S0631-rev1.1:s014:c000
dev-um-en:UM-01-S0631-rev1.1:s014:c001
dev-um-en:UM-01-S0631-rev1.1:s014:c002
dev-um-en:UM-01-S0631-rev1.1:s015:c000
dev-um-en:UM-01-S0631-rev1.1:s016:c000
dev-um-en:UM-01-S0631-rev1.1:s017:c000
dev-um-en:UM-01-S0631-rev1.1:s018:c000
dev-um-en:UM-01-S0631-rev1.1:s019:c000
dev-um-en:UM-01-S0631-rev1.1:s019:c001
dev-um-en:UM-01-S0631-rev1.1:s019:c002
dev-um-en:UM-01-S0631-rev1.1:s020:c000
dev-um-en:UM-01-S0631-rev1.1:s021:c000
dev-um-en:UM-01-S0631-rev1.1:s022:c000
dev-um-en:UM-01-S0631-rev1.1:s023:c000
dev-um-en:UM-01-S0631-rev1.1:s024:c000
dev-um-en:UM-01-S0631-rev1.1:s025:c000
dev-um-en:UM-01-S0631-rev1.1:s026:c000
dev-um-en:UM-01-S0631-rev1.1:s027:c000
dev-um-en:UM-01-S0631-rev1.1:s028:c000
dev-um-en:UM-01-S0631-rev1.1:s029:c000
dev-um-en:UM-01-S0631-rev1.1:s030:c000
dev-um-en:UM-01-S0631-rev1.1:s031:c000
dev-um-en:UM-01-S0631-rev1.1:s032:c000
dev-um-en:UM-01-S0631-rev1.1:s033:c000
dev-um-en:UM-01-S0631-rev1.1:s033:c001
dev-um-en:UM-01-S0631-rev1.1:s034:c000
dev-um-en:UM-01-S0631-rev1.1:s035:c000
dev-um-en:UM-01-S0631-rev1.1:s036:c000
dev-um-en:UM-01-S0631-rev1.1:s037:c000
dev-um-en:UM-01-S0631-rev1.1:s038:c000
dev-um-en:UM-01-S0631-rev1.1:s039:c000
dev-um-en:UM-01-S0631-rev1.1:s040:c000
dev-um-en:UM-01-S0631-rev1.1:s041:c000
dev-um-en:UM-01-S0631-rev1.1:s042:c000
dev-um-en:UM-01-S0631-rev1.1:s043:c000
dev-um-en:UM-01-S0631-rev1.1:s044:c000
dev-um-en:UM-01-S0631-rev1.1:s045:c000
dev-um-en:UM-01-S0631-rev1.1:s046:c000
dev-um-en:UM-01-S0631-rev1.1:s046:c002
dev-um-en:UM-01-S0631-rev1.1:s047:c000
dev-um-en:UM-01-S0631-rev1.1:s048:c000
dev-um-en:UM-01-S0631-rev1.1:s049:c000
dev-um-en:UM-01-S0631-rev1.1:s049:c001
dev-um-en:UM-01-S0631-rev1.1:s050:c000
dev-um-en:UM-01-S0631-rev1.1:s050:c001
dev-um-en:UM-01-S0631-rev1.1:s050:c002
dev-um-en:UM-01-S0631-rev1.1:s050:c003
dev-um-en:UM-01-S0631-rev1.1:s050:c004
dev-um-en:UM-01-S0631-rev1.1:s050:c005
dev-um-en:UM-01-S0631-rev1.1:s051:c000
dev-um-en:UM-01-S0631-rev1.1:s052:c000
dev-um-en:UM-01-S0631-rev1.1:s052:c001
dev-um-en:UM-01-S0631-rev1.1:s053:c000
dev-um-en:UM-01-S0631-rev1.1:s053:c001
dev-um-en:UM-01-S0631-rev1.1:s053:c002
dev-um-en:UM-01-S0631-rev1.1:s053:c003
dev-um-en:UM-01-S0631-rev1.1:s053:c004
dev-um-en:UM-01-S0631-rev1.1:s053:c005
dev-um-en:UM-01-S0631-rev1.1:s054:c000
dev-um-en:UM-01-S0631-rev1.1:s055:c000
dev-um-en:UM-01-S0631-rev1.1:s056:c000
dev-um-en:UM-01-S0631-rev1.1:s056:c001
dev-um-en:UM-01-S0631-rev1.1:s057:c000
dev-um-zh:UM-01-S0700-rev1.7:s000:c000
dev-um-zh:UM-01-S0700-rev1.7:s001:c000
dev-um-zh:UM-01-S0700-rev1.7:s002:c000
dev-um-zh:UM-01-S0700-rev1.7:s003:c000
dev-um-zh:UM-01-S0700-rev1.7:s004:c000
dev-um-zh:UM-01-S0700-rev1.7:s005:c000
dev-um-zh:UM-01-S0700-rev1.7:s006:c000
dev-um-zh:UM-01-S0700-rev1.7:s006:c001
dev-um-zh:UM-01-S0700-rev1.7:s007:c000
dev-um-zh:UM-01-S0700-rev1.7:s007:c001
dev-um-zh:UM-01-S0700-rev1.7:s008:c000
dev-um-zh:UM-01-S0700-rev1.7:s009:c000
dev-um-zh:UM-01-S0700-rev1.7:s010:c000
dev-um-zh:UM-01-S0700-rev1.7:s011:c000
dev-um-zh:UM-01-S0700-rev1.7:s012:c000
dev-um-zh:UM-01-S0700-rev1.7:s013:c000
dev-um-zh:UM-01-S0700-rev1.7:s014:c000
dev-um-zh:UM-01-S0700-rev1.7:s014:c001
dev-um-zh:UM-01-S0700-rev1.7:s015:c000
dev-um-zh:UM-01-S0700-rev1.7:s016:c000
dev-um-zh:UM-01-S0700-rev1.7:s017:c000
dev-um-zh:UM-01-S0700-rev1.7:s018:c000
dev-um-zh:UM-01-S0700-rev1.7:s019:c000
dev-um-zh:UM-01-S0700-rev1.7:s019:c001
dev-um-zh:UM-01-S0700-rev1.7:s020:c000
dev-um-zh:UM-01-S0700-rev1.7:s020:c001
dev-um-zh:UM-01-S0700-rev1.7:s021:c000
dev-um-zh:UM-01-S0700-rev1.7:s021:c001
dev-um-zh:UM-01-S0700-rev1.7:s022:c000
dev-um-zh:UM-01-S0700-rev1.7:s023:c000
dev-um-zh:UM-01-S0700-rev1.7:s024:c000
dev-um-zh:UM-01-S0700-rev1.7:s025:c001
dev-um-zh:UM-01-S0700-rev1.7:s025:c002
dev-um-zh:UM-01-S0700-rev1.7:s026:c000
dev-um-zh:UM-01-S0700-rev1.7:s027:c000
dev-um-zh:UM-01-S0700-rev1.7:s028:c000
dev-um-zh:UM-01-S0700-rev1.7:s029:c000
dev-um-zh:UM-01-S0700-rev1.7:s030:c000
dev-um-zh:UM-01-S0700-rev1.7:s030:c001
dev-um-zh:UM-01-S0700-rev1.7:s030:c002
dev-um-zh:UM-01-S0700-rev1.7:s030:c003
dev-um-zh:UM-01-S0700-rev1.7:s030:c004
dev-um-zh:UM-01-S0700-rev1.7:s031:c000
dev-um-zh:UM-01-S0700-rev1.7:s032:c000
dev-um-zh:UM-01-S0700-rev1.7:s033:c000
dev-um-zh:UM-01-S0700-rev1.7:s033:c001
dev-um-zh:UM-01-S0700-rev1.7:s033:c002
dev-um-zh:UM-01-S0700-rev1.7:s033:c003
dev-um-zh:UM-01-S0700-rev1.7:s033:c004
dev-um-zh:UM-01-S0700-rev1.7:s034:c000
dev-um-zh:UM-01-S0700-rev1.7:s035:c000
dev-um-zh:UM-01-S0700-rev1.7:s036:c000
dev-um-zh:UM-01-S0700-rev1.7:s037:c000
ev-ss-en:SS-01-S0265-rev5.3:s000:c000
ev-ss-en:SS-01-S0265-rev5.3:s001:c000
ev-ss-en:SS-01-S0265-rev5.3:s002:c000
ev-ss-en:SS-01-S0265-rev5.3:s003:c000
ev-ss-en:SS-01-S0265-rev5.3:s004:c000
ev-ss-en:SS-01-S0265-rev5.3:s005:c000
ev-ss-en:SS-01-S0265-rev5.3:s006:c000
ev-ss-en:SS-01-S0265-rev5.3:s007:c000
ev-ss-en:SS-01-S0265-rev5.3:s008:c000
ev-ss-en:SS-01-S0265-rev5.3:s009:c000
ev-ss-en:SS-01-S0265-rev5.3:s010:c000
ev-ss-en:SS-01-S0265-rev5.3:s011:c000
ev-ss-en:SS-01-S0265-rev5.3:s012:c000
ev-ss-en:SS-01-S0265-rev5.3:s013:c000
ev-ss-en:SS-01-S0265-rev5.3:s013:c001
ev-ss-en:SS-01-S0265-rev5.3:s014:c000
ev-ss-en:SS-01-S0265-rev5.3:s015:c000
ev-ss-en:SS-01-S0265-rev5.3:s015:c001
ev-ss-en:SS-01-S0265-rev5.3:s016:c000
ev-ss-en:SS-01-S0265-rev5.3:s017:c000
ev-ss-en:SS-01-S0265-rev5.3:s018:c000
ev-ss-en:SS-01-S0265-rev5.3:s019:c000
ev-ss-en:SS-01-S0265-rev5.3:s020:c000
ev-ss-en:SS-01-S0265-rev5.3:s021:c000
ev-ss-en:SS-01-S0265-rev5.3:s022:c000
ev-ss-en:SS-01-S0265-rev5.3:s023:c000
ev-ss-en:SS-01-S0265-rev5.3:s024:c000
ev-ss-en:SS-01-S0265-rev5.3:s025:c000
ev-ss-en:SS-01-S0265-rev5.3:s026:c000
ev-ss-en:SS-01-S0265-rev5.3:s027:c000
ev-ss-en:SS-01-S0265-rev5.3:s028:c000
ev-ss-en:SS-01-S0265-rev5.3:s028:c001
ev-ss-en:SS-01-S0265-rev5.3:s029:c000
ev-ss-en:SS-01-S0265-rev5.3:s030:c000
ev-ss-en:SS-01-S0265-rev5.3:s032:c000
ev-ss-en:SS-01-S0265-rev5.3:s032:c001
ev-ss-en:SS-01-S0265-rev5.3:s032:c002
ev-ss-en:SS-01-S0265-rev5.3:s032:c003
ev-ss-en:SS-01-S0265-rev5.3:s033:c000
ev-ss-en:SS-01-S0265-rev5.3:s034:c000
ev-ss-en:SS-01-S0265-rev5.3:s034:c001
ev-ss-en:SS-01-S0265-rev5.3:s035:c000
ev-ss-en:SS-01-S0265-rev5.3:s036:c000
ev-ss-en:SS-01-S0265-rev5.3:s037:c000
ev-ss-en:SS-01-S0265-rev5.3:s038:c000
ev-ss-en:SS-01-S0265-rev5.3:s039:c000
ev-ss-en:SS-01-S0265-rev5.3:s039:c001
ev-ss-en:SS-01-S0265-rev5.3:s040:c000
ev-ss-en:SS-01-S0265-rev5.3:s041:c000
ev-ss-en:SS-01-S0265-rev5.3:s042:c000
ev-ss-en:SS-01-S0265-rev5.3:s043:c000
ev-ss-en:SS-01-S0265-rev5.3:s044:c000
ev-ss-en:SS-01-S0265-rev5.3:s045:c000
ev-ss-en:SS-01-S0265-rev5.3:s046:c000
ev-ss-en:SS-01-S0265-rev5.3:s047:c000
ev-ss-en:SS-01-S0265-rev5.3:s048:c000
ev-ss-en:SS-01-S0265-rev5.3:s049:c000
ev-ss-en:SS-01-S0265-rev5.3:s050:c000
ev-ss-en:SS-01-S0265-rev5.3:s051:c000
ev-ss-en:SS-01-S0265-rev5.3:s052:c000
ev-um:UM-01-S0271-rev8.2:s000:c000
ev-um:UM-01-S0271-rev8.2:s001:c000
ev-um:UM-01-S0271-rev8.2:s002:c000
ev-um:UM-01-S0271-rev8.2:s003:c000
ev-um:UM-01-S0271-rev8.2:s004:c000
ev-um:UM-01-S0271-rev8.2:s005:c000
ev-um:UM-01-S0271-rev8.2:s006:c000
ev-um:UM-01-S0271-rev8.2:s007:c000
ev-um:UM-01-S0271-rev8.2:s008:c000
ev-um:UM-01-S0271-rev8.2:s009:c000
ev-um:UM-01-S0271-rev8.2:s010:c000
ev-um:UM-01-S0271-rev8.2:s011:c000
ev-um:UM-01-S0271-rev8.2:s012:c000
ev-um:UM-01-S0271-rev8.2:s013:c000
ev-um:UM-01-S0271-rev8.2:s013:c001
ev-um:UM-01-S0271-rev8.2:s013:c002
ev-um:UM-01-S0271-rev8.2:s014:c000
ev-um:UM-01-S0271-rev8.2:s015:c000
ev-um:UM-01-S0271-rev8.2:s016:c000
ev-um:UM-01-S0271-rev8.2:s017:c000
ev-um:UM-01-S0271-rev8.2:s017:c001
ev-um:UM-01-S0271-rev8.2:s018:c000
ev-um:UM-01-S0271-rev8.2:s019:c000
ev-um:UM-01-S0271-rev8.2:s020:c000
ev-um:UM-01-S0271-rev8.2:s021:c000
ev-um:UM-01-S0271-rev8.2:s022:c000
ev-um:UM-01-S0271-rev8.2:s023:c000
ev-um:UM-01-S0271-rev8.2:s024:c000
ev-um:UM-01-S0271-rev8.2:s025:c000
ev-um:UM-01-S0271-rev8.2:s026:c000
ev-um:UM-01-S0271-rev8.2:s027:c000
ev-um:UM-01-S0271-rev8.2:s028:c000
ev-um:UM-01-S0271-rev8.2:s029:c000
ev-um:UM-01-S0271-rev8.2:s030:c000
ev-um:UM-01-S0271-rev8.2:s031:c000
ev-um:UM-01-S0271-rev8.2:s032:c000
ev-um:UM-01-S0271-rev8.2:s033:c000
ev-um:UM-01-S0271-rev8.2:s034:c000
ev-um:UM-01-S0271-rev8.2:s035:c000
ev-um:UM-01-S0271-rev8.2:s036:c000
ev-um:UM-01-S0271-rev8.2:s037:c000
ev-um:UM-01-S0271-rev8.2:s038:c000
ev-um:UM-01-S0271-rev8.2:s039:c000
ev-um:UM-01-S0271-rev8.2:s040:c000
ev-um:UM-01-S0271-rev8.2:s041:c000
ev-um:UM-01-S0271-rev8.2:s042:c000
ev-um:UM-01-S0271-rev8.2:s043:c000
ev-um:UM-01-S0271-rev8.2:s044:c000
ev-um:UM-01-S0271-rev8.2:s045:c000
ev-um:UM-01-S0271-rev8.2:s046:c000
ev-um:UM-01-S0271-rev8.2:s047:c000
ev-um:UM-01-S0271-rev8.2:s048:c000
ev-um:UM-01-S0271-rev8.2:s049:c000
ev-um:UM-01-S0271-rev8.2:s050:c000
ev-um:UM-01-S0271-rev8.2:s051:c000
ev-um:UM-01-S0271-rev8.2:s052:c000
ev-um:UM-01-S0271-rev8.2:s053:c000
ev-um:UM-01-S0271-rev8.2:s053:c001
ev-um:UM-01-S0271-rev8.2:s054:c000
ev-um:UM-01-S0271-rev8.2:s055:c000
ev-um:UM-01-S0271-rev8.2:s056:c000
ev-um:UM-01-S0271-rev8.2:s057:c000
ev-um:UM-01-S0271-rev8.2:s058:c000
ev-um:UM-01-S0271-rev8.2:s059:c000
ev-um:UM-01-S0271-rev8.2:s060:c000
ev-um:UM-01-S0271-rev8.2:s062:c000
ev-um:UM-01-S0271-rev8.2:s063:c000
ev-um:UM-01-S0271-rev8.2:s064:c000
ev-um:UM-01-S0271-rev8.2:s065:c000
ev-um:UM-01-S0271-rev8.2:s066:c000
ev-um:UM-01-S0271-rev8.2:s067:c000
ev-um:UM-01-S0271-rev8.2:s068:c000
ev-um:UM-01-S0271-rev8.2:s069:c000
ev-um:UM-01-S0271-rev8.2:s070:c000
ev-um:UM-01-S0271-rev8.2:s071:c000
ev-um:UM-01-S0271-rev8.2:s072:c000
ev-um:UM-01-S0271-rev8.2:s073:c000
ev-um:UM-01-S0271-rev8.2:s074:c000
ev-um:UM-01-S0271-rev8.2:s075:c000
ev-um:UM-01-S0271-rev8.2:s076:c000
ev-um:UM-01-S0271-rev8.2:s077:c000
ev-um:UM-01-S0271-rev8.2:s078:c000
ev-um:UM-01-S0271-rev8.2:s079:c000
ev-um:UM-01-S0271-rev8.2:s080:c000
ev-um:UM-01-S0271-rev8.2:s081:c000
ev-um:UM-01-S0271-rev8.2:s082:c000
ev-um:UM-01-S0271-rev8.2:s083:c000
ev-um:UM-01-S0271-rev8.2:s083:c001
ev-um:UM-01-S0271-rev8.2:s084:c000
ev-um:UM-01-S0271-rev8.2:s085:c000
ev-um:UM-01-S0271-rev8.2:s086:c000
ev-um:UM-01-S0271-rev8.2:s087:c000
ev-um:UM-01-S0271-rev8.2:s088:c000
ev-um:UM-01-S0271-rev8.2:s089:c000
ev-um:UM-01-S0271-rev8.2:s090:c000
ev-um:UM-01-S0271-rev8.2:s091:c000
ev-um:UM-01-S0271-rev8.2:s092:c000
ev-um:UM-01-S0271-rev8.2:s093:c000
ev-um:UM-01-S0271-rev8.2:s094:c000
ev-um:UM-01-S0271-rev8.2:s095:c000
ev-um:UM-01-S0271-rev8.2:s096:c000
ev-um:UM-01-S0271-rev8.2:s097:c000
ev-um:UM-01-S0271-rev8.2:s098:c000
ev-um:UM-01-S0271-rev8.2:s098:c001
ev-um:UM-01-S0271-rev8.2:s099:c000
ev-um:UM-01-S0271-rev8.2:s100:c000
ev-um:UM-01-S0271-rev8.2:s101:c000
ev-um:UM-01-S0271-rev8.2:s102:c000
ev-um:UM-01-S0271-rev8.2:s103:c000
ev-um:UM-01-S0271-rev8.2:s104:c000
ev-um:UM-01-S0271-rev8.2:s105:c000
ev-um:UM-01-S0271-rev8.2:s106:c000
ev-um:UM-01-S0271-rev8.2:s107:c000
ev-um:UM-01-S0271-rev8.2:s108:c000
ev-um:UM-01-S0271-rev8.2:s109:c000
ev-um:UM-01-S0271-rev8.2:s109:c001
ev-um:UM-01-S0271-rev8.2:s109:c002
ev-um:UM-01-S0271-rev8.2:s110:c000
ev-um:UM-01-S0271-rev8.2:s111:c000
ev-um:UM-01-S0271-rev8.2:s112:c000
ev-um:UM-01-S0271-rev8.2:s113:c000
ev-um:UM-01-S0271-rev8.2:s114:c000
ev-um:UM-01-S0271-rev8.2:s115:c000
ev-um:UM-01-S0271-rev8.2:s115:c001
ev-um:UM-01-S0271-rev8.2:s116:c000
ev-um:UM-01-S0271-rev8.2:s117:c000
ev-um:UM-01-S0271-rev8.2:s118:c000
ev-um:UM-01-S0271-rev8.2:s119:c000
ev-um:UM-01-S0271-rev8.2:s119:c001
ev-um:UM-01-S0271-rev8.2:s120:c000
ev-um:UM-01-S0271-rev8.2:s121:c000
ev-um:UM-01-S0271-rev8.2:s122:c000
ev-um:UM-01-S0271-rev8.2:s123:c000
ev-um:UM-01-S0271-rev8.2:s124:c000
ev-um:UM-01-S0271-rev8.2:s124:c001
ev-um:UM-01-S0271-rev8.2:s124:c002
ev-um:UM-01-S0271-rev8.2:s125:c000
ev-um:UM-01-S0271-rev8.2:s126:c000
ev-um:UM-01-S0271-rev8.2:s127:c000
ev-um:UM-01-S0271-rev8.2:s128:c000
ev-um:UM-01-S0271-rev8.2:s129:c000
ev-um:UM-01-S0271-rev8.2:s130:c000
ev-um:UM-01-S0271-rev8.2:s131:c000
ev-um:UM-01-S0271-rev8.2:s132:c000
ev-um:UM-01-S0271-rev8.2:s132:c001
ev-um:UM-01-S0271-rev8.2:s132:c002
ev-um:UM-01-S0271-rev8.2:s133:c000
ev-um:UM-01-S0271-rev8.2:s134:c000
ev-um:UM-01-S0271-rev8.2:s135:c000
ev-um:UM-01-S0271-rev8.2:s136:c000
ev-um:UM-01-S0271-rev8.2:s137:c000
ev-um:UM-01-S0271-rev8.2:s138:c000
ev-um:UM-01-S0271-rev8.2:s139:c000
ev-um:UM-01-S0271-rev8.2:s140:c000
ev-um:UM-01-S0271-rev8.2:s141:c000
ev-um:UM-01-S0271-rev8.2:s141:c001
ev-um:UM-01-S0271-rev8.2:s142:c000
lc1-com:UM-01-S0702-rev1.0:s000:c000
lc1-com:UM-01-S0702-rev1.0:s001:c000
lc1-com:UM-01-S0702-rev1.0:s002:c000
lc1-com:UM-01-S0702-rev1.0:s003:c000
lc1-com:UM-01-S0702-rev1.0:s004:c000
lc1-com:UM-01-S0702-rev1.0:s005:c000
lc1-com:UM-01-S0702-rev1.0:s006:c000
lc1-com:UM-01-S0702-rev1.0:s007:c000
lc1-com:UM-01-S0702-rev1.0:s008:c000
lc1-com:UM-01-S0702-rev1.0:s009:c000
lc1-com:UM-01-S0702-rev1.0:s010:c000
lc1-com:UM-01-S0702-rev1.0:s010:c001
lc1-com:UM-01-S0702-rev1.0:s011:c000
lc1-com:UM-01-S0702-rev1.0:s012:c000
lc1-com:UM-01-S0702-rev1.0:s013:c000
lc1-com:UM-01-S0702-rev1.0:s014:c000
lc1-com:UM-01-S0702-rev1.0:s015:c000
lc1-com:UM-01-S0702-rev1.0:s016:c000
lc1-com:UM-01-S0702-rev1.0:s016:c001
lc1-com:UM-01-S0702-rev1.0:s017:c000
lc1-com:UM-01-S0702-rev1.0:s018:c000
lc1-com:UM-01-S0702-rev1.0:s019:c001
lc1-com:UM-01-S0702-rev1.0:s020:c000
lc1-com:UM-01-S0702-rev1.0:s021:c000
lc1-com:UM-01-S0702-rev1.0:s022:c000
lc1-com:UM-01-S0702-rev1.0:s023:c000
lc1-com:UM-01-S0702-rev1.0:s023:c001
lc1-com:UM-01-S0702-rev1.0:s024:c000
lc1-com:UM-01-S0702-rev1.0:s025:c000
lc1-com:UM-01-S0702-rev1.0:s025:c001
lc1-com:UM-01-S0702-rev1.0:s025:c002
lc1-com:UM-01-S0702-rev1.0:s026:c000
lc1-com:UM-01-S0702-rev1.0:s027:c000
lc1-com:UM-01-S0702-rev1.0:s028:c000
lc1-com:UM-01-S0702-rev1.0:s029:c000
lc1-com:UM-01-S0702-rev1.0:s030:c000
lc1-com:UM-01-S0702-rev1.0:s031:c000
lc1-com:UM-01-S0702-rev1.0:s032:c000
lc1-com:UM-01-S0702-rev1.0:s033:c000
lc1-com:UM-01-S0702-rev1.0:s034:c000
lc1-com:UM-01-S0702-rev1.0:s035:c000
lc1-com:UM-01-S0702-rev1.0:s035:c001
lc1-com:UM-01-S0702-rev1.0:s035:c002
lc1-com:UM-01-S0702-rev1.0:s035:c003
lc1-com:UM-01-S0702-rev1.0:s036:c000
lc1-com:UM-01-S0702-rev1.0:s037:c000
lc1-com:UM-01-S0702-rev1.0:s038:c000
lc1-com:UM-01-S0702-rev1.0:s039:c000
lc1-com:UM-01-S0702-rev1.0:s040:c000
lc1-com:UM-01-S0702-rev1.0:s040:c001
lc1-com:UM-01-S0702-rev1.0:s041:c000
lc1-com:UM-01-S0702-rev1.0:s042:c000
lc1-com:UM-01-S0702-rev1.0:s044:c000
lc1-com:UM-01-S0702-rev1.0:s044:c001
lc1-com:UM-01-S0702-rev1.0:s045:c000
lc1-com:UM-01-S0702-rev1.0:s046:c000
lc1-com:UM-01-S0702-rev1.0:s047:c000
lc1-com:UM-01-S0702-rev1.0:s048:c000
m1-um-en:UM-01-S0713-rev1.0:s000:c000
m1-um-en:UM-01-S0713-rev1.0:s001:c000
m1-um-en:UM-01-S0713-rev1.0:s002:c000
m1-um-en:UM-01-S0713-rev1.0:s002:c001
m1-um-en:UM-01-S0713-rev1.0:s003:c000
m1-um-en:UM-01-S0713-rev1.0:s004:c000
m1-um-en:UM-01-S0713-rev1.0:s004:c001
m1-um-en:UM-01-S0713-rev1.0:s005:c000
m1-um-en:UM-01-S0713-rev1.0:s005:c001
m1-um-en:UM-01-S0713-rev1.0:s006:c000
m1-um-en:UM-01-S0713-rev1.0:s006:c001
m1-um-en:UM-01-S0713-rev1.0:s006:c002
m1-um-en:UM-01-S0713-rev1.0:s007:c000
m1-um-en:UM-01-S0713-rev1.0:s008:c000
m1-um-en:UM-01-S0713-rev1.0:s009:c000
m1-um-en:UM-01-S0713-rev1.0:s009:c001
m1-um-en:UM-01-S0713-rev1.0:s010:c000
m1-um-en:UM-01-S0713-rev1.0:s010:c001
m1-um-en:UM-01-S0713-rev1.0:s011:c000
m1-um-en:UM-01-S0713-rev1.0:s011:c001
m1-um-en:UM-01-S0713-rev1.0:s011:c002
m1-um-en:UM-01-S0713-rev1.0:s012:c000
m1-um-en:UM-01-S0713-rev1.0:s013:c000
m1-um-en:UM-01-S0713-rev1.0:s013:c001
m1-um-en:UM-01-S0713-rev1.0:s013:c002
m1-um-en:UM-01-S0713-rev1.0:s014:c000
m1-um-en:UM-01-S0713-rev1.0:s015:c000
m1-um-en:UM-01-S0713-rev1.0:s016:c000
m1-um-en:UM-01-S0713-rev1.0:s016:c001
m1-um-en:UM-01-S0713-rev1.0:s017:c000
m1-um-en:UM-01-S0713-rev1.0:s019:c000
m1-um-en:UM-01-S0713-rev1.0:s020:c000
m1-um-en:UM-01-S0713-rev1.0:s021:c000
m1-um-en:UM-01-S0713-rev1.0:s021:c001
m1-um-en:UM-01-S0713-rev1.0:s021:c002
m1-um-en:UM-01-S0713-rev1.0:s021:c003
m1-um-en:UM-01-S0713-rev1.0:s021:c004
m1-um-en:UM-01-S0713-rev1.0:s021:c005
m1-um-en:UM-01-S0713-rev1.0:s021:c006
m1-um-en:UM-01-S0713-rev1.0:s022:c000
m1-um-en:UM-01-S0713-rev1.0:s023:c000
m1-um-en:UM-01-S0713-rev1.0:s024:c000
m1-um-en:UM-01-S0713-rev1.0:s024:c001
m1-um-en:UM-01-S0713-rev1.0:s024:c002
m1-um-en:UM-01-S0713-rev1.0:s024:c003
m1-um-en:UM-01-S0713-rev1.0:s024:c004
m1-um-en:UM-01-S0713-rev1.0:s024:c005
m1-um-en:UM-01-S0713-rev1.0:s024:c006
m1-um-en:UM-01-S0713-rev1.0:s024:c007
m1-um-en:UM-01-S0713-rev1.0:s025:c000
m1-um-en:UM-01-S0713-rev1.0:s026:c000
m1-um-en:UM-01-S0713-rev1.0:s027:c000
m1-um-en:UM-01-S0713-rev1.0:s027:c001
m1-um-en:UM-01-S0713-rev1.0:s028:c000
m1-um-en:UM-01-S0713-rev1.0:s028:c001
m1-um-zh:UM-01-S0701-rev1.0:s000:c000
m1-um-zh:UM-01-S0701-rev1.0:s001:c000
m1-um-zh:UM-01-S0701-rev1.0:s002:c000
m1-um-zh:UM-01-S0701-rev1.0:s003:c000
m1-um-zh:UM-01-S0701-rev1.0:s004:c000
m1-um-zh:UM-01-S0701-rev1.0:s005:c000
m1-um-zh:UM-01-S0701-rev1.0:s006:c000
m1-um-zh:UM-01-S0701-rev1.0:s006:c001
m1-um-zh:UM-01-S0701-rev1.0:s007:c000
m1-um-zh:UM-01-S0701-rev1.0:s008:c000
m1-um-zh:UM-01-S0701-rev1.0:s009:c000
m1-um-zh:UM-01-S0701-rev1.0:s010:c000
m1-um-zh:UM-01-S0701-rev1.0:s011:c000
m1-um-zh:UM-01-S0701-rev1.0:s012:c000
m1-um-zh:UM-01-S0701-rev1.0:s013:c000
m1-um-zh:UM-01-S0701-rev1.0:s014:c000
m1-um-zh:UM-01-S0701-rev1.0:s015:c000
m1-um-zh:UM-01-S0701-rev1.0:s016:c000
m1-um-zh:UM-01-S0701-rev1.0:s017:c000
m1-um-zh:UM-01-S0701-rev1.0:s018:c000
m1-um-zh:UM-01-S0701-rev1.0:s018:c001
m1-um-zh:UM-01-S0701-rev1.0:s019:c000
m1-um-zh:UM-01-S0701-rev1.0:s020:c000
m1-um-zh:UM-01-S0701-rev1.0:s020:c001
m1-um-zh:UM-01-S0701-rev1.0:s021:c000
m1-um-zh:UM-01-S0701-rev1.0:s022:c000
m1-um-zh:UM-01-S0701-rev1.0:s024:c000
m1-um-zh:UM-01-S0701-rev1.0:s025:c000
m1-um-zh:UM-01-S0701-rev1.0:s026:c000
m1-um-zh:UM-01-S0701-rev1.0:s028:c000
m1-um-zh:UM-01-S0701-rev1.0:s028:c001
m1-um-zh:UM-01-S0701-rev1.0:s028:c002
m1-um-zh:UM-01-S0701-rev1.0:s028:c003
m1-um-zh:UM-01-S0701-rev1.0:s028:c004
m1-um-zh:UM-01-S0701-rev1.0:s029:c000
m1-um-zh:UM-01-S0701-rev1.0:s030:c000
m1-um-zh:UM-01-S0701-rev1.0:s031:c000
m1-um-zh:UM-01-S0701-rev1.0:s031:c001
m1-um-zh:UM-01-S0701-rev1.0:s031:c002
m1-um-zh:UM-01-S0701-rev1.0:s031:c003
m1-um-zh:UM-01-S0701-rev1.0:s031:c004
m1-um-zh:UM-01-S0701-rev1.0:s032:c000
m1-um-zh:UM-01-S0701-rev1.0:s033:c000
m1-um-zh:UM-01-S0701-rev1.0:s034:c000
m1-um-zh:UM-01-S0701-rev1.0:s035:c000
rms1-cal:RMS1-cal-rev2-20261015:s000:c000
rms1-cal:RMS1-cal-rev2-20261015:s001:c000
rms1-cal:RMS1-cal-rev2-20261015:s002:c000
rms1-cal:RMS1-cal-rev2-20261015:s003:c000
rms1-cal:RMS1-cal-rev2-20261015:s005:c000
rms1-cal:RMS1-cal-rev2-20261015:s006:c000
rms1-cal:RMS1-cal-rev2-20261015:s007:c000
~~~

</details>

## 單元測試

README 的單一 pytest 程序會混用產品設定，導致 llm1.py 收集錯誤。分批使用系統 Python 與既有 CPU 套件。測試另帶入歷史 lookup、index_mvp、granite、回放及 tech file 測試素材，未用作手冊依據。修改後舊版測試 227 通過、28 失敗（含子測試）。MVP3、demo、eval 共 782 通過、25 失敗、3 跳過、15 錯誤，與修改前同批相同。部署另跑 66 通過、147 失敗、4 跳過、15 錯誤。部署結果受暫存目錄的 .git 與程序匯入順序影響，基準取與舊版合跑的部署清單，另一次獨跑基準為 98 失敗、15 錯誤。未達全過。已見原因包括部署測試 StateRootRefused、舊版 detector_sha256 凍結值不符、缺少回放與向量、測試用 manual.md 缺失、舊版表數斷言及已知 demo run12 缺檔。沒有修改測試或凍結值。

~~~bash
export PYTHONPATH=/data/Dexmart/rag/.venv/lib/python3.14/site-packages HF_HUB_OFFLINE=1
python3 -m pytest -q test_{answer_check,llm1,llm1_host,lookup,mvp_answer,mvp_index,package,package2,verify_v3}.py
DEXRAG_MVP=3 python3 -m pytest -q test_{answer1,demo_switch,fact2_gpu,fact4_gpu,flow,graph1,graph_r,graph_r2,mvp4,reason1,s1_gate,truth_check}.py demo/test_demo.py eval
python3 -m pytest -q deploy/tests
~~~

### 前後失敗清單

含子測試及 setup 錯誤。前後共同 230 項，僅前 1 項，僅後 0 項。

#### 僅後

~~~
無
~~~

#### 僅前

~~~
FAILED deploy/tests/test_app.py::TestStateRoot::test_2_web_process_imports_no_torch_or_openvino
~~~

#### 前後共同

~~~
ERROR demo/test_demo.py::TestDemo::test_ask_dev_pass_question_matches_run12
ERROR demo/test_demo.py::TestDemo::test_ask_no_product_returns_clarify
ERROR demo/test_demo.py::TestDemo::test_ask_overlong_question_refused
ERROR demo/test_demo.py::TestDemo::test_clarify_followup_always_joins_the_reply
ERROR demo/test_demo.py::TestDemo::test_general_mode_matches_the_default_path
ERROR demo/test_demo.py::TestDemo::test_get_routes
ERROR demo/test_demo.py::TestDemo::test_inferred_followup_joins_only_a_product_and_filler
ERROR demo/test_demo.py::TestDemo::test_inferred_followup_with_a_new_question_does_not_join
ERROR demo/test_demo.py::TestDemo::test_real_path
ERROR demo/test_demo.py::TestDemo::test_reason_environment_still_forces_reasoning_for_general_requests
ERROR demo/test_demo.py::TestDemo::test_replay_llm
ERROR demo/test_demo.py::TestDemo::test_resolved_pending_question_is_length_checked
ERROR demo/test_demo.py::TestDemo::test_retrieval_markers_do_not_leak_between_requests
ERROR demo/test_demo.py::TestDemo::test_think_mode_keeps_operator_enabled_thinking
ERROR demo/test_demo.py::TestDemo::test_think_mode_routes_to_reason_with_graph2_for_one_request
ERROR deploy/tests/test_answer.py::AnswerTest::test_30c_33f_stub_generator_over_replay_through_web
ERROR deploy/tests/test_answer.py::AnswerTest::test_30c_enabling_refusals
ERROR deploy/tests/test_answer.py::AnswerTest::test_30d_each_guard_failure_keeps_answer_off_and_logs_refused_guard
ERROR deploy/tests/test_e2e.py::E2E::test_0_plain_http_refused_and_tls_verified
ERROR deploy/tests/test_e2e.py::E2E::test_30b_30f_end_to_end_over_https_30_dev_questions
ERROR deploy/tests/test_e2e.py::E2E::test_30g_docgap_and_curate_open_no_sealed_path
ERROR deploy/tests/test_e2e.py::E2E::test_30j_smoke_set
ERROR deploy/tests/test_e2e.py::E2E::test_33e_search_replay_20_logged_requests
ERROR deploy/tests/test_tiers.py::TierTest::test_32a_no_higher_tier_bytes_for_any_level_and_question
ERROR deploy/tests/test_tiers.py::TierTest::test_32b_instrumented_chunk_lists_and_opens_stay_in_tier
ERROR deploy/tests/test_tiers.py::TierTest::test_32c_no_existence_signal_hidden_vs_unknown_name
ERROR deploy/tests/test_tiers.py::TierTest::test_32d_higher_tier_asker_record_level_not_in_lower_views
ERROR deploy/tests/test_tiers.py::TierTest::test_32f_doc_missing_from_map_is_l4
ERROR deploy/tests/test_tiers.py::TierTest::test_32g_tier_map_change_without_release_refused_at_start
ERROR deploy/tests/test_tiers.py::TierTest::test_32h_v1_single_tier_and_l3_equals_full
FAILED deploy/tests/test_app.py::TestApp::test_10_body_cap_and_cited_wrong_limited_to_own_evidence
FAILED deploy/tests/test_app.py::TestApp::test_10_lockout_csrf_logout_idle_expiry
FAILED deploy/tests/test_app.py::TestApp::test_15_level_change_needs_second_admin_and_is_chained
FAILED deploy/tests/test_app.py::TestApp::test_18_feedback_own_requests_only_and_errata_candidate
FAILED deploy/tests/test_app.py::TestApp::test_20_pii_flag_and_notice
FAILED deploy/tests/test_app.py::TestApp::test_25_admin_metrics_and_roles
FAILED deploy/tests/test_app.py::TestApp::test_30e_systemexit_at_boundary_one_record_web_stays_ready
FAILED deploy/tests/test_app.py::TestApp::test_30h_input_limits_255_vs_256_tokens_and_1001_chars
FAILED deploy/tests/test_app.py::TestApp::test_32e_forged_level_fields_and_session_fixation_rejected
FAILED deploy/tests/test_app.py::TestApp::test_6_rate_limit_20_per_minute_300_per_day
FAILED deploy/tests/test_app.py::TestApp::test_8_headers_and_rendering_safety
FAILED deploy/tests/test_app.py::TestLogCompleteness::test_33a_500_scripted_requests_one_outcome_each_schema
FAILED deploy/tests/test_curate.py::TestCandidates::test_22_candidate_masked_and_labelled_outside_git
FAILED deploy/tests/test_logstore.py::LogTest::test_16_33d3_redaction_repeated_on_the_same_closed_file
FAILED deploy/tests/test_logstore.py::LogTest::test_16_33d3_tampering_with_an_already_redacted_record_is_caught
FAILED deploy/tests/test_logstore.py::LogTest::test_16_handoff_failure_removes_the_new_file_and_a_rerun_finishes
FAILED deploy/tests/test_logstore.py::LogTest::test_16_orphan_without_digest_is_removed_on_the_next_redaction
FAILED deploy/tests/test_logstore.py::LogTest::test_16_paused_redaction_then_retried_leaves_no_redacted_text
FAILED deploy/tests/test_logstore.py::LogTest::test_16_production_path_anchor_timeout_then_retried
FAILED deploy/tests/test_logstore.py::LogTest::test_16_redaction_aborts_on_a_target_record_without_nonce
FAILED deploy/tests/test_logstore.py::LogTest::test_16_unclosed_day_reported_and_next_file_references_last_anchor
FAILED deploy/tests/test_logstore.py::LogTest::test_33b_kill9_mid_request_orphan_reported_chain_verifies
FAILED deploy/tests/test_logstore.py::LogTest::test_33c_single_byte_edit_detected
FAILED deploy/tests/test_logstore.py::LogTest::test_33d2_close_day_refuses_existing_target_without_writing
FAILED deploy/tests/test_logstore.py::LogTest::test_33d2_crash_after_each_closure_step_recovered
FAILED deploy/tests/test_logstore.py::LogTest::test_33d3_redacted_record_other_fields_bound_by_its_redaction_record
FAILED deploy/tests/test_logstore.py::LogTest::test_33d3_redaction
FAILED deploy/tests/test_logstore.py::LogTest::test_33d5_redaction_aborts_on_unapproved_field_or_unnamed_record
FAILED deploy/tests/test_logstore.py::LogTest::test_33d6_active_day_redaction_closes_day_first_and_reaches_every_store
FAILED deploy/tests/test_logstore.py::LogTest::test_33d6_person_erasure_reaches_every_real_store
FAILED deploy/tests/test_logstore.py::LogTest::test_33d_closed_file_renamed_unclosed_detected
FAILED deploy/tests/test_logstore.py::LogTest::test_33d_fully_recomputed_chain_detected_against_anchor
FAILED deploy/tests/test_logstore.py::LogTest::test_33d_rewrite_inside_unanchored_window_not_detected_documented_limit
FAILED deploy/tests/test_logstore.py::LogTest::test_33d_truncated_tail_detected_against_anchor
FAILED deploy/tests/test_ops.py::Ops::test_25_daily_summary_numbers_only
FAILED deploy/tests/test_ops.py::Ops::test_27_backup_retention_35_days
FAILED deploy/tests/test_ops.py::Ops::test_29_prompt_path_refuses_start_and_hmac_rotates
FAILED deploy/tests/test_ops.py::Ops::test_35_refused_start_while_non_desktop_holds_igpu
FAILED deploy/tests/test_ops.py::Ops::test_35_restore_drill_verifies_chain_against_anchors
FAILED deploy/tests/test_ops.py::Ops::test_35_rollback_under_10_minutes_with_smoke_set
FAILED deploy/tests/test_ops.py::Ops::test_35_window_stop_2240_and_scheduler_closure
FAILED deploy/tests/test_prod1_job.py::TestFix1SourceCommit::test_fix1_a_pack_keeps_its_commit_a_checkout_writes_its_head_a_broken_one_stops
FAILED deploy/tests/test_prod1_job.py::TestFix1SourceCommit::test_fix1_sweep_install_step5_refuses_a_config_it_cannot_read
FAILED deploy/tests/test_prod1_job.py::TestFix2To5JobShell::test_fix2_4_5_the_job_stops_the_demo_waits_for_the_watcher_and_shuts_down_now
FAILED deploy/tests/test_prod1_job.py::TestFix2To5JobShell::test_fix4_5_refusals_write_done_and_shut_down_without_touching_the_demo
FAILED deploy/tests/test_prod1_job.py::TestFix2To5JobShell::test_fix4_a_second_start_leaves_the_running_job_alone
FAILED deploy/tests/test_prod1_job.py::TestFix2To5JobShell::test_host_fix2_3_a_demo_unit_that_exists_is_stopped_and_a_failed_stop_or_restore_ends_the_session
FAILED deploy/tests/test_prod1_job.py::TestFix2To5JobShell::test_host_review_the_restore_is_bounded_and_the_limit_is_taken_after_it
FAILED deploy/tests/test_prod1_job.py::TestFix3Resume::test_fix3_a_resume_with_the_demo_running_stops_before_any_phase
FAILED deploy/tests/test_prod1_job.py::TestFix3Resume::test_fix3_every_run_checks_the_host_and_a_resume_starts_the_units_first
FAILED deploy/tests/test_prod1_job.py::TestFix4Launcher::test_fix4_the_launcher_checks_uploads_and_unpacks_before_the_job_and_never_stops_the_demo
FAILED deploy/tests/test_prod1_job.py::TestFix5Kill::test_fix5_a_hung_command_is_killed_with_its_children
FAILED deploy/tests/test_prod1_job.py::TestFix5Kill::test_fix5_root_commands_carry_a_root_timeout
FAILED deploy/tests/test_prod1_job.py::TestFix5Kill::test_fix5_the_log_phase_and_the_waits_are_bounded_by_the_time_left
FAILED deploy/tests/test_prod1_job.py::TestFix6And10Watcher::test_fix10_a_killed_watcher_does_not_block_the_next_one
FAILED deploy/tests/test_prod1_job.py::TestFix6And10Watcher::test_fix6_a_done_of_an_earlier_session_does_not_end_the_watcher
FAILED deploy/tests/test_prod1_job.py::TestFix7RedactionScan::test_fix7_the_host_scan_is_item_5s_test_scoped_to_the_request
FAILED deploy/tests/test_prod1_job.py::TestFix8And9::test_fix8_a_load_user_that_dies_is_counted_and_fails_the_run
FAILED deploy/tests/test_prod1_job.py::TestFix8And9::test_fix9_the_drill_release_is_switched_back_and_load_refuses_another_release
FAILED deploy/tests/test_prod1_job.py::TestHostFix1Restore::test_host_fix1_a_failed_unpack_leaves_nothing_that_counts_as_complete
FAILED deploy/tests/test_prod1_job.py::TestHostFix1Restore::test_host_fix1_restore_verify_and_refusals_on_the_real_pack
FAILED deploy/tests/test_prod1_job.py::TestHostFix1Restore::test_host_fix1_wrong_index_unsafe_members_and_the_venvs
FAILED deploy/tests/test_prod1_job.py::TestHostFix1Restore::test_host_review_a_restore_under_umask_077_stays_readable_for_the_service_user
FAILED deploy/tests/test_prod1_job.py::TestHostFix4To7::test_host_fix4_the_desktop_agent_is_allowed_another_process_or_too_little_memory_is_not
FAILED deploy/tests/test_prod1_job.py::TestHostFix4To7::test_host_fix5_the_web_port_comes_from_the_configuration
FAILED deploy/tests/test_prod1_job.py::TestHostFix4To7::test_host_fix6_the_rebuilt_cache_is_recorded_beside_the_proof_not_compared
FAILED deploy/tests/test_prod1_job.py::TestHostFix4To7::test_host_fix7_preflight_refuses_a_missing_206_file_or_snapshot_before_anything_else
FAILED deploy/tests/test_prod1_job.py::TestHostFix4To7::test_host_fix8_the_pinned_index_files_are_the_packs
FAILED deploy/tests/test_prod1_job.py::TestHostPhasesSmoke::test_9_host_phases_run_to_completion_on_the_shell
FAILED deploy/tests/test_prod1_job.py::TestInstallAndScripts::test_9_install_sh_syntax_dry_run_and_search_path_kept
FAILED deploy/tests/test_prod1_job.py::TestInstallAndScripts::test_rb2_install_refuses_a_dirty_engine_tree_or_a_copy_without_its_commit
FAILED deploy/tests/test_prod1_job.py::TestLoadT48::test_9d_a_reply_for_another_question_is_a_mixup
FAILED deploy/tests/test_prod1_job.py::TestLoadT48::test_9d_load_against_the_shell_counts_and_checks
FAILED deploy/tests/test_prod1_job.py::TestPreflightHostFacts::test_host_facts_are_gathered_and_stop_the_session_before_the_install
FAILED deploy/tests/test_prod1_job.py::TestSession::test_9_deadline_cuts_the_late_phases_and_the_soak_but_keeps_the_log
FAILED deploy/tests/test_prod1_job.py::TestSession::test_9_fatal_failure_stops_and_the_traceback_stays_private
FAILED deploy/tests/test_prod1_job.py::TestSession::test_9_fatal_phase_cut_by_the_deadline_stops
FAILED deploy/tests/test_prod1_job.py::TestSession::test_9_launch_check_against_21_30
FAILED deploy/tests/test_prod1_job.py::TestSession::test_9_phase_order_when_the_plan_fits
FAILED deploy/tests/test_prod1_job.py::TestSession::test_9_resume_skips_completed_phases
FAILED deploy/tests/test_prod1_job.py::TestSession::test_9b_answers_are_bound_to_the_commit
FAILED deploy/tests/test_prod1_job.py::TestSession::test_9b_regression_resumes_by_id_relogs_once_and_keeps_text_out_of_public
FAILED deploy/tests/test_prod1_job.py::TestSession::test_host_a_phase_completed_by_another_commit_runs_again
FAILED deploy/tests/test_prod1_job.py::TestWorkerDrain::test_9_stop_lets_the_running_job_finish_before_the_queue_drains
FAILED deploy/tests/test_t48.py::TestItem10Page::test_10_page_served_after_login_with_nonces_and_the_api_call
FAILED deploy/tests/test_t48.py::TestItem10Page::test_flow1_page_has_no_mode_switch_and_sends_no_mode
FAILED deploy/tests/test_t48.py::TestItem10Page::test_flow1_worker_auto_is_no_mode_and_absent_stays_general
FAILED deploy/tests/test_t48.py::TestItem10Page::test_rb5_page_refetches_the_csrf_token_once_after_a_403
FAILED deploy/tests/test_t48.py::TestItem5Log::test_5_mixed_schema_1_and_2_log_feeds_every_reader
FAILED deploy/tests/test_t48.py::TestItem5Log::test_5_redaction_leaves_no_8_char_substring_in_any_service_store
FAILED deploy/tests/test_t48.py::TestItem5Log::test_5_schema2_record
FAILED deploy/tests/test_t48.py::TestItem5Log::test_5_t48_log_day_closes_at_midnight_and_digests_around_the_clock
FAILED deploy/tests/test_t48.py::TestItem5Log::test_rb4_midnight_close_is_decided_under_the_store_lock
FAILED deploy/tests/test_t48.py::TestItem5Log::test_rb_t48_rate_limits_come_from_the_release
FAILED deploy/tests/test_t48.py::TestItem8Release::test_8_changed_pinned_file_refuses_the_start
FAILED deploy/tests/test_t48.py::TestItem8Release::test_8_factory_applies_the_env_pin_and_the_pinned_model_ids
FAILED deploy/tests/test_t48.py::TestItem8Release::test_8_manifest_pins
FAILED deploy/tests/test_t48.py::TestItem8Release::test_8_t48_dirty_check_covers_the_engine_paths
FAILED deploy/tests/test_t48.py::TestItem8Release::test_8_worker_reports_refused_and_the_web_answers_refused_guard
FAILED deploy/tests/test_t48.py::TestItem8Release::test_fix1_a_release_built_in_the_installed_copy_of_a_pack_starts
FAILED deploy/tests/test_t48.py::TestItem8Release::test_rb1_build_needs_exactly_answer_embedding_and_reranker
FAILED deploy/tests/test_t48.py::TestItem8Release::test_rb2_changed_or_added_engine_code_refuses_the_start_without_git
FAILED deploy/tests/test_t48.py::TestItem8Release::test_rb3_engine_encode_cache_is_pinned
FAILED deploy/tests/test_t48.py::TestItem8Release::test_rb6_model_pins_are_the_snapshots_the_engine_loads
FAILED deploy/tests/test_t48.py::TestReviewFixes::test_r1_no_retry_after_the_deadline_and_the_record_is_error_timeout
FAILED deploy/tests/test_t48.py::TestReviewFixes::test_r1_queued_job_past_its_deadline_is_not_run
FAILED deploy/tests/test_t48.py::TestReviewFixes::test_r2_lone_surrogates_are_rejected_input_with_a_record
FAILED deploy/tests/test_t48.py::TestReviewFixes::test_r3_nested_overrides_merge_key_by_key_and_bad_tables_refuse
FAILED deploy/tests/test_t48.py::TestReviewFixes::test_r4_mode_is_logged_only_when_valid
FAILED deploy/tests/test_t48.py::TestReviewFixes::test_r5_search_readyz_keeps_its_old_shape
FAILED deploy/tests/test_t48.py::TestSearchSurrogate::test_r2_search_rejects_lone_surrogates_with_a_record
FAILED deploy/tests/test_t48.py::TestT48Budget::test_6_answer_over_the_budget_is_error_timeout_504
FAILED deploy/tests/test_t48.py::TestT48Budget::test_6_socket_deadline_is_the_budget_plus_10s_per_mode
FAILED deploy/tests/test_t48.py::TestT48Process::test_11_engine_part_in_its_own_process
FAILED deploy/tests/test_t48.py::TestT48Process::test_2_web_process_on_t48_imports_no_engine_or_torch
FAILED deploy/tests/test_t48.py::TestT48Queue::test_7_full_queue_is_rejected_busy_503_with_retry_after
FAILED deploy/tests/test_t48.py::TestT48Ready::test_6_readyz_needs_the_pinned_model_on_the_llm_endpoint
FAILED deploy/tests/test_t48.py::TestT48Shell::test_2_admin_metrics_have_no_window_alerts_on_t48
FAILED deploy/tests/test_t48.py::TestT48Shell::test_2_form_ask_is_not_served_on_t48
FAILED deploy/tests/test_t48.py::TestT48Shell::test_2_no_service_window_on_t48
FAILED deploy/tests/test_t48.py::TestT48Shell::test_3_accepted_state_shapes_and_mode_default
FAILED deploy/tests/test_t48.py::TestT48Shell::test_3_rejected_inputs_never_reach_the_engine
FAILED deploy/tests/test_t48.py::TestT48Shell::test_3_response_is_the_reply_plus_four_fields_and_the_engine_gets_strip_only
FAILED deploy/tests/test_t48.py::TestT48Shell::test_4_below_l3_refused_with_fixed_message
FAILED deploy/tests/test_t48.py::TestT48Shell::test_6_connection_error_retried_once_then_error_llm_and_no_exception_text
FAILED deploy/tests/test_t48.py::TestT48Shell::test_6_failure_in_the_followup_merge_is_logged_with_the_request_id
FAILED deploy/tests/test_tickets.py::TestCT15::test_web_ready_written_once
FAILED deploy/tests/test_tickets.py::TestCT15::test_worker_down_is_503_with_retry_after
FAILED deploy/tests/test_tickets.py::TestCT15::test_worker_not_ready_is_503_too
FAILED deploy/tests/test_tickets.py::TestFeedbackAndContract::test_ct8_feedback_api
FAILED deploy/tests/test_tickets.py::TestFeedbackAndContract::test_ct9_record_fields_joined_by_request_id
FAILED deploy/tests/test_tickets.py::TestOffer::test_ticket_offer_per_outcome_and_absent_on_errors
FAILED deploy/tests/test_tickets.py::TestTickets::test_access_rules
FAILED deploy/tests/test_tickets.py::TestTickets::test_ask_abstain_ticket_answer_asker_sees_it
FAILED deploy/tests/test_tickets.py::TestTickets::test_day_closure_503
FAILED deploy/tests/test_tickets.py::TestTickets::test_one_ticket_per_request_under_concurrency
FAILED deploy/tests/test_tickets.py::TestTickets::test_redaction_and_every_reader_after_it
FAILED deploy/tests/test_tickets.py::TestTrace::test_trace_and_truth_never_reach_the_user_and_stay_in_the_record
FAILED deploy/tests/test_trial_ops.py::Accounts::test_ct6_make_accounts_from_a_roster
FAILED deploy/tests/test_trial_ops.py::Accounts::test_ct6_set_password_unlocks_and_replaces_the_old_one
FAILED deploy/tests/test_trial_ops.py::TrialReport::test_cli_needs_a_start_date
FAILED deploy/tests/test_trial_ops.py::TrialReport::test_ct10_boot_without_shutdown_and_the_running_boot
FAILED deploy/tests/test_trial_ops.py::TrialReport::test_ct10_numbers_of_the_20_question_example
FAILED deploy/tests/test_trial_ops.py::TrialReport::test_ct10_returning_users_and_weeks
FAILED deploy/tests/test_trial_ops.py::TrialReport::test_ct10_uptime_hours_and_cost
FAILED deploy/tests/test_trial_ops.py::TrialReport::test_unanswered_quotes_formula_cells
FAILED deploy/tests/test_trial_ops.py::TrialReport::test_uptime_shell_script
FAILED eval/fact2/test_count_errors.py::OfflineCounter::test_ablation_removes_only_neighbouring_line_path
FAILED eval/fact2/test_count_errors.py::OfflineCounter::test_numeric_screen_preserves_sign_and_equates_hex
FAILED eval/fact2/test_count_errors.py::OfflineCounter::test_other_acceptance_paths_survive_ablation
FAILED eval/fact2/test_count_errors.py::OfflineCounter::test_prose_supplement_is_not_a_different_table_row
FAILED eval/fact2/test_count_errors.py::OfflineCounter::test_rejections_are_preserved
FAILED eval/fact2/test_count_errors.py::OfflineCounter::test_row_association_and_split_row_continuation
FAILED eval/fact2/test_count_errors.py::OfflineCounter::test_sealed_exception_never_emits_input_details
FAILED eval/fact2/test_count_errors.py::OfflineCounter::test_twins_require_same_product_and_two_languages
FAILED eval/fact3/test_fact3.py::Evidence::test_dc24v_still_requires_numeric_support
FAILED eval/fact3/test_fact3.py::Evidence::test_different_tables_and_header_rows_stay_allowed
FAILED eval/fact3/test_fact3.py::Evidence::test_full_recheck_applies_losses_and_equal_count_swap
FAILED eval/fact3/test_fact3.py::Evidence::test_hex_and_equal_hex_fallback_remain
FAILED eval/fact3/test_fact3.py::Evidence::test_identifier_digits_are_not_numbers
FAILED eval/fact3/test_fact3.py::Evidence::test_page_break_repeated_header_continues_table
FAILED eval/fact3/test_fact3.py::Evidence::test_prose_quote_can_borrow_other_table_number
FAILED eval/fact3/test_fact3.py::Evidence::test_same_logical_row_across_pages_is_allowed
FAILED eval/fact3/test_fact3.py::Evidence::test_same_table_across_chunks_cannot_supply_number
FAILED eval/fact3/test_fact3.py::Evidence::test_same_table_other_row_cannot_supply_number
FAILED eval/fact3/test_fact3.py::Evidence::test_x5_does_not_need_other_row_voltage
FAILED eval/fact3/test_fact3.py::PublicRegression::test_dev138_previous_row_is_forbidden_but_correct_row_supports_claim
FAILED eval/fact4/test_tools.py::test_current_corpus_counts
FAILED eval/flow1/test_flow1.py::TestSealedSets::test_run_refuses_a_missing_file_before_the_engine_loads_and_sets_needs_flow
FAILED eval/flow1/test_job.py::TestLauncherRun1::test_run1_rows_s1_on_then_sibling2_then_two_tier_rows_under_its_own_root_with_nothing_sealed
FAILED eval/proto_nonanswer/test_proto_f2.py::F2::test_differs_on_named_only
FAILED eval/proto_nonanswer/test_proto_f3.py::F3::test_off_product_off
FAILED test_lookup.py::Sealed::test_no_sealed_path
FAILED test_package.py::AllowList::test_answer_view_fields
FAILED test_package.py::Boundary::test_manifest_records_synthetic
FAILED test_package.py::Boundary::test_thresholds_must_be_frozen
FAILED test_package.py::Guards::test_3c_outputs
FAILED test_package.py::Guards::test_3d_corpus
FAILED test_package.py::Guards::test_guard_ok
FAILED test_package.py::Parity::test_self_consistency_all_dev
FAILED test_package.py::Parity::test_small_subset
FAILED test_package.py::ParityStop::test_parity_failure_writes_nothing
FAILED test_package.py::Sealed::test_replay_dev_opens_no_sealed_path
FAILED test_package2.py::Freeze::test_freezes_ok
SUBFAILED(id='bv0-001') test_package2.py::Parity::test_g0_lookup_on_changes_no_decision
SUBFAILED(id='bv0-001') test_package2.py::Parity::test_lookup_off_subset_equals_package1
SUBFAILED(id='bv0-040') test_package2.py::Parity::test_g0_lookup_on_changes_no_decision
SUBFAILED(id='bv0-040') test_package2.py::Parity::test_lookup_off_subset_equals_package1
SUBFAILED(id='bv0-041') test_package2.py::Parity::test_g0_lookup_on_changes_no_decision
SUBFAILED(id='bv0-041') test_package2.py::Parity::test_lookup_off_subset_equals_package1
SUBFAILED(id='bv2-075') test_package2.py::Parity::test_g0_lookup_on_changes_no_decision
SUBFAILED(id='bv2-075') test_package2.py::Parity::test_lookup_off_subset_equals_package1
SUBFAILED(id='bv2-146') test_package2.py::Parity::test_g0_lookup_on_changes_no_decision
SUBFAILED(id='bv2-146') test_package2.py::Parity::test_lookup_off_subset_equals_package1
SUBFAILED(id='en-010') test_package2.py::Parity::test_g0_lookup_on_changes_no_decision
SUBFAILED(id='en-010') test_package2.py::Parity::test_lookup_off_subset_equals_package1
SUBFAILED(id='ho6-020') test_package2.py::Parity::test_g0_lookup_on_changes_no_decision
SUBFAILED(id='ho6-020') test_package2.py::Parity::test_lookup_off_subset_equals_package1
SUBFAILED(mut='fit') test_package.py::Guards::test_3b_llm1_json
SUBFAILED(mut='top') test_package.py::Guards::test_3b_llm1_json
~~~
