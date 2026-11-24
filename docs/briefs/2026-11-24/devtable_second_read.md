# dev_table 第二讀者複核（eval/table/dev_table.jsonl）

日期：2026-11-24　複核者：第二讀者（非作者）　範圍：40 題全數檢查，未修改 eval/table/。

## 結論

- 已檢查：40 / 40 題（每題核對 `expected`、`expected_gate`、`column`、`answer_value`、`distractor_value`）。
- 硬錯誤（錯值、錯列、錯欄、錯系列、答案等於干擾、PASS/CLARIFY 判錯）：0 題。
- 低嚴重度備註：4 題（dt-009、dt-010、dt-018、dt-021），皆不需改答案，只建議視需要補強說明。

## 方法

1. 每題以 `corpus_v3/docs.json` 找到來源 PDF，用 `pdftotext -layout -f N -l N` 取出引用頁，並與 `corpus_v3/src/*.md` 同頁比對。
2. 在 PDF 中重新找出答案列與干擾列，確認列、欄、值，再確認 `expected` 文字與 `expected_gate`。
3. 無文字層或接線圖頁（dt-036、dt-037、dt-038）用 `pdftoppm -r 130` 轉圖後目視確認。
4. 另做跨文件一致性：dt-003（03-01 在 ev-com-en、ev-ss-en、ev-ss-zh 皆為 3600）、dt-005（06-07 在 dev-um-en/zh、dev-com-en/zh 皆為 202）、dt-011/012/013/014/016（RAM/EEP 位址在同系列其他手冊一致）、dt-006（bvp-ss-en 與 bvp-ss-zh 的第 14、16 腳一致）、dt-028/dt-030（兩型號欄在對應文件一致）。
5. 未驗證：沒有用 RAG 系統實跑這些題；只核對來源文件。

## 發現表

| id | 問題 | 證據（doc:page 原文） | 建議修正 |
|---|---|---|---|
| dt-009 | 無硬錯誤。`expected` 說手冊沒有 Kp 預設值，對「MIT 的 Kp」正確。但語料另有不同的 Kp（速度環 PID 的「控制常數 Kp」）寫有預設 16，模型若混用會答 16。 | omx-mit:5 `Kp 0 500 12`；另 dev-com-en:28 `07-02 M1 Control Constant Kp ... Value: 1 ~ 65535 | 16` | 可選：在 `notes` 補一句「07-02 控制常數 Kp 預設 16 是 PID 參數，不是 MIT Kp」，讓評分者知道這不是正確答案。 |
| dt-010 | 無硬錯誤。6091h 確實沒有預設欄；但範例章節把 6091h 設為 1/1，容易被誤當預設。 | cia402:13 表格 `6091h Gear ratio (齒輪比) ... 範例: 5:1 減速機 → 5/1`（無預設）；cia402:12 範例 `6091h (Gear Ratio): Sub-index 01h = 1 / Sub-index 02h = 1`（為範例設定，非預設）；同表 `6096h ... 預設值: 1/1` | 可選：在 `notes` 註明「範例中 1/1 是示範設定，不是預設值」。 |
| dt-018 | 無硬錯誤。`ON = 1` 的對應在 dev-ss 本頁沒有明寫（表只印 0/1）；對應由 dev-um-en 補上。另 dev-um-en 的 SW2 表沒有版本欄，只能回答 D 版，檢索若只取到該頁會直接答 4 而不追問。 | dev-ss:4 `SW2 通訊 ID 設定 (D 版以後) 軸 1 ID 軸 2 ID SW2-1 SW2-2 ... 3 4 1 0` 與 `(C 版以前) ... 3 4 0 1 / 5 6 1 0`；dev-um-en:5 `3 / 4 / ON / OFF` | `expected_gate=CLARIFY` 判斷正確，不需改。可選：在 `notes` 加註 `dev-um-en` 的未標版本表是 D 版對應。 |
| dt-021 | 無硬錯誤。AFS 作業 No.5 的 M1=OFF 正確；但題目沒指定型號，而 U500RA、U1K0RAE 只有 4 組運轉資料，No.5 不存在。`expected` 已加註；gate 維持 PASS 可接受，若要嚴格也可視為 CLARIFY。 | afs-ss-en:14 `Note: AFSDR-U500RA / AFSDR-U1K0RAE have only 4 operation data settings available.`；`5 ON OFF ON`（欄序 M2 M1 M0） | 維持 PASS。若評分規則要求「型號相依就要追問」，才改 CLARIFY；請由作者與操作員決定。 |

## 逐題結果（40 題皆已核對）

| id | gate | 結果 | 核對到的原文（doc:page） |
|---|---|---|---|
| dt-001 | PASS | 正確 | omx-mit:10 `05-30: MIT Mode Protection 1`；備註欄 `Alarm Code = 23` 為干擾 |
| dt-002 | PASS | 正確 | afs-ss-en:14 `02-02 Analog input gain ... 0 ~ 10000 r/min perV 813` |
| dt-003 | PASS | 正確 | ev-um:19 `03-01 調速上限 ... 100 ~ 10000 r/min 3600`；ev-um:20 `建議設定 3000` 為干擾 |
| dt-004 | PASS | 正確 | lc1-ss:5 `06-01 X0 ... 1`、`06-02 X1 ... 2`；lc1-com 的 06-01/06-02 初始值同為 1、2 |
| dt-005 | PASS | 正確 | dev-um-en:11 `06-07 Input X6 (XH2) function ... 202`；`06-05 ... 102` |
| dt-006 | PASS | 正確 | bvp-ss-zh:3 `16 POUT2 高電流輸出 2 (3A) 外部電磁剎車(抱閘)控制輸出`；`14 POUT1 ... 主電源 Relay 控制輸出` |
| dt-007 | PASS | 正確 | canopen-en:63 `1010h Store parameters 00h Read Only unsigned8 04h`；`01 ~ 04h ... 00000000h`；此表為 Example Value 欄，作者已在 notes 說明 |
| dt-008 | PASS | 正確（無預設） | rms1-cal:2 `參數 設定值 備註 / 01-01: M1: 馬達/Sensor 類型 28`；無預設欄 |
| dt-009 | PASS | 正確（無預設）；見備註 | omx-mit:5 `預設最小值 預設最大值 Bits / Kp 0 500 12` |
| dt-010 | PASS | 正確（無預設）；見備註 | cia402:13 6091h 列無預設值 |
| dt-011 | PASS | 正確 | lc1-com:14 `03-13 轉矩限制堵轉 Alarm 030Ch 3F0Ch` |
| dt-012 | PASS | 正確 | bvp-com-en:20 `01-06 Encoder resolution ... 0105h 3D05h` |
| dt-013 | PASS | 正確 | m1-um-en:3 `01-16 M1 Encoder OFFSET 010Fh 3D0Fh` |
| dt-014 | PASS | 正確 | ev-com-en:18 `05-01 Motor OT sensor type 0500h 4100h` |
| dt-015 | PASS | 正確 | ev-um:22 `2 04-11 400Ah 040Ah`（減速時間 RAM／EEP） |
| dt-016 | PASS | 正確 | bvp-com-zh:21 `01-15 停止時保持力 010Eh 3D0Eh` |
| dt-017 | PASS | 正確 | dev-ss:4 `3 M1A- M2A- 編碼器信號 A- / Hall 信號 U` |
| dt-018 | CLARIFY | 正確；見備註 | dev-ss:4 D 版 SW2-1/SW2-2 = 1/0 → 3/4；C 版 1/0 → 5/6 |
| dt-019 | PASS | 正確 | dev-com-zh:22 `01-06 / 01-22 ... 0105h / 0115h` |
| dt-020 | PASS | 正確 | dev-com-en:19 `3300h 3310h 01 Alarm history 1` |
| dt-021 | PASS | 正確；見備註 | afs-ss-en:14 `5 ON OFF ON` |
| dt-022 | PASS | 正確 | canopen-zh:44 `1A01h TPDO2 Mapping 03h ... 304A0510h ... M2: Current Speed`；DEV 其他頁同值 |
| dt-023 | PASS | 正確 | ev-com-en:2 `Drive slave ID ... RS-232 17(11h)` |
| dt-024 | PASS | 正確 | ev-com-en:2 `Modbus Protocol ... ON : Modbus ASCII ... Modbus ASCII`（RS-232 欄） |
| dt-025 | PASS | 正確 | dev-um-zh:10 `CN8 ... 4 VCC_5V 5V 電源( 20mAmx)。` |
| dt-026 | PASS | 正確 | oms1-ss:3 `UART: DF14A-3P-1.25H(52)` |
| dt-027 | PASS | 正確 | afs-ss-en:1 `AFSDR-U500RA ... 9.6 A 4.5 A` |
| dt-028 | CLARIFY | 正確 | oms2-ss:2 `Maximum output current (rms) A 45 for 10 sec 60 for 5 sec` |
| dt-029 | PASS | 正確 | m1-ss:1 `反饋信號 增量差分編碼器(解析度可設定)、霍爾信號`（M1C 欄） |
| dt-030 | CLARIFY | 正確 | ev-ss-en:3 `Speed Control Range *1 85 ~ 3500 r/min 10 ~ 3500 r/min` |
| dt-031 | PASS | 正確 | oms1-ss:2 `Undervoltage VDC 18`；`Overvoltage ... 63` |
| dt-032 | PASS | 正確 | omj1e-ss:2 `Rated output current (rms) A 6A`；`Maximum ... 18A for 5sec+` |
| dt-033 | PASS | 正確 | rms1-ss-en:8 `OD 48 +/- 0.2 mm 33 +/- 0.2 mm`（External／Internal） |
| dt-034 | PASS | 正確 | cia402:21 `軌跡產生 驅動器內部 控制器端`（PP／CSP） |
| dt-035 | PASS | 正確 | lc1-ss:2 `4 Y0_OUT 數位輸出 Y0 [SPD-OUT]` |
| dt-036 | PASS | 正確（目視接線圖） | oms2-ss:6 圖 `IO J3 ... 6 STO1 / 7 STO2` |
| dt-037 | PASS | 正確（目視接線圖） | rms1-ss-en:7 圖 `MOTOR CONNECT 2 MB+ / 1 MB-` |
| dt-038 | PASS | 正確（目視接線圖） | omj1e-ss:7 圖 `J5 3 TX / 2 RX / 1 GND`，連到 UART RX |
| dt-039 | PASS | 正確 | m1-ss:3 `7 Y1 數位輸出 Y1 [ALM-OUT]` |
| dt-040 | PASS | 正確 | ev-ss-en:7 `CN3 Power Connector 1 DC+ / 2 B+ / 3 B-` |

## 備註

- 所有答案值與干擾值皆能在引用頁找到，且答案值不等於干擾值。
- 所有「無預設」題（dt-008、dt-009、dt-010）所引用的表確實沒有預設欄或沒有該列的預設值。
- 本次沒有發現「表上無預設卻宣稱有預設」、「PASS 應為 CLARIFY」或「CLARIFY 應為 PASS」的硬錯誤。
