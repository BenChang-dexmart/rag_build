# CONFIRM：工程部確認表（corpus_v3，27 份驅動器手冊）

產生日期 2026-11-01。清理時照 PDF 原樣保留、但需要工程部確認的項目。三類：
1. 清理時無法判讀或原文矛盾而標 `[待確認]` 的地方；
2. PDF 內容疑似錯誤但照印的項目；
3. 中英版數值不一致（7 組，逐表比對）。中英版多為不同版次，表內不判斷哪邊正確。

機密手冊（canopen-zh/en、cia402、oms1-ss、oms2-ss、omx-mit、rms1-ss-en、rms1-cal、bvp-com-en）的項目也在本表，本檔只供內部確認，不外傳。

## 0. 處理狀態（2026-11-01）

依操作員 2026-11-01 規則處理：PDF 本身印錯不改原文，只加註記；轉檔／文字層錯誤只依頁面影像修正；被遮住的內容不推測。

- §1：依 `CONFIRM_RESOLUTION_PASS1.md` 處理完畢，並逐頁對照影像。原 `[待確認]` 改為下列四種之一：依影像修正（無註記）、`[來源遮擋：…]`、`[手冊不一致：…]`、`[手冊疑似錯誤：…]`。DEV-UM-ZH p20 影像即印 `文_v`，改標 `[手冊疑似錯誤]`。M1-UM-EN p14 影像為 `SLIGHT-POSKEEPING`，原項目屬誤報，已從 §1、§2 刪除。
- §2：高風險 112 筆（`CONFIRM_S2_HIGH_RISK.csv`）在原文加 `[手冊疑似錯誤]` 或 `[手冊不一致]` 註記；其餘錯字類照印、不加註。
- §3：81 筆在中、英兩邊的頁面加 `[中英版不一致：zh p… = …；en p… = …]`，數值不改。
- GPT 獨立稽核（2026-11-01，347 項逐頁對照影像）：112 項不符已修正。刪除錯字類與無依據註記 98 個，8 個改為 `[手冊不一致]`，5 個改為 `[手冊疑似錯誤]`；CANopen-ZH p162 改回影像所見 `TINC^N`。操作員判定與 GPT 結果見 `jobs/_check/`（未納入版控）。
- 仍待工程部回覆的 `[待確認]`：0 個。RMS1-CAL Limit `±256` vs 本文 `-255 ~ 255` 已由操作員 2026-11-23 判定為 -255 ~ 255（見 §4）。LC1-SS 溫度規格與 J6 pin 3/4 已由 2026-11-22 新版手冊（LC1-SS 1.4）修正，見 §4。

## 1. [待確認] 項目

| 文件 | 頁 | 待確認內容 | 所在行（節錄） |
|---|---|---|---|
| afs-ss-en | p2 | Ver. and Mark cells empty in PDF | \|  \|  \| FREE Input can release MBRAKE-OUT output when in alarm status.  \| |
| bvp-ss-en | p1 | PDF prints "3"; Y3 elsewhere on page | \| Outputs Specifications \| 3 SINK logic digital inputs (Y1, Y2, 3) XH2 shared the same pin with Y3.<br>Internal 5VDC 3mA \\| External 5 to 60VDC 25mA (on voltage |
| bvp-ss-en | p6 | description may belong to another row | \| 7 \| Motor startup failed \| Error in EEPROM data (Can NOT be reset by ALM-RST).  \| |
| bvp-ss-en | p6 | description may belong to another row | \| 8 \| EEP data error \| The motor temperature is too high. Or parameter 01-06 setting incorrect.  \| |
| bvp-ss-en | p6 | description may belong to another row | \| 10 \| Motor overheat \| Motor operation speed is over the parameter 05-03 setting.  \| |
| bvp-ss-en | p6 | description may belong to another row | \| 12 \| Over-speed \| (1) Encoder not connected (Can NOT be reset by ALM-RST).<br>(2) Encoder position overflow. Reset the position with CS command before ALM-RST |
| bvp-ss-en | p6 | description may belong to another row | \| 13 \| Encoder error \| Error in EEPROM data (Can NOT be reset by ALM-RST).  \| |
| bvp-ss-zh | p2 | outlined labels B-, B+, U, V, W have no text layer |  |
| bvp-ss-zh | p4 | outlined labels 驅動器, EM Brake, Motor1 have no text layer |  |
| canopen-en | p148 | faint taskbar text partly hidden by dialog | EK1100_OMS1_Demo - TcXaeShell |
| canopen-en | p149 | second Type item partly hidden by red box; only the end of the label is visible | Configuration |
| canopen-en | p156 | value cut at top edge | UIN |
| canopen-en | p160 | cut off at the top edge of the screenshot | Objects |
| canopen-en | p160 | partly covered by the context menu | nCtrl2 |
| canopen-en | p160 | cut off by the context menu | nCtr |
| canopen-en | p160 | cut off by the context menu | nCtr |
| canopen-en | p160 | cut off by the context menu | nDa |
| canopen-en | p160 | cut off by the context menu | nDa |
| canopen-en | p160 | cut off by the context menu | nDa |
| canopen-en | p160 | cut off by the context menu | nDa |
| canopen-en | p162 | row cut off at the bottom edge of the screenshot |  |
| canopen-en | p162 | row cut off at the bottom edge of the table | \| <0x1401> \| 1 \| 4 \| 769 \| 0x301  \| |
| canopen-en | p162 | cut off at the combobox edge | EK1100_OMS1x2_Dem |
| canopen-en | p162 | cut off at the bottom edge of the screenshot | TxPDO 4 |
| canopen-en | p162 | row edge covered by the red frame | \| <0x1403> \| 2 \| 1 \| 254 \| 0xFE  \| |
| canopen-en | p163 | cut off at the bottom edge of the screenshot | Out |
| canopen-en | p163 | cut off by the value column | \| Scaling Factor Denominator defau  \| 1.0 \| |
| canopen-en | p163 | cut off at the bottom edge of the screenshot | \| Minimum Position  \| 0.0 \| |
| canopen-en | p163 | cut off at the bottom edge of the screenshot | Output |
| canopen-en | p164 | cut off at the bottom edge of the screenshot | nCtrl3 |
| canopen-en | p164 | partly covered by the red frame | \| Manual Motion and Homing:  \|  \|  \| |
| canopen-en | p164 | partly covered by the red frame | \| Homing Velocity (towards plc cam)  \| 30.0 \|  \| |
| canopen-en | p164 | partly covered by the red frame | \| Homing Velocity (off plc cam)  \| 30.0 \|  \| |
| canopen-en | p164 | cut off at the bottom edge of the screenshot | Outputs |
| canopen-en | p164 | cut off at the right edge of the screenshot | General Settings Parameter Dynamics Online Functions Coupling Co |
| canopen-en | p164 | cut off at the bottom edge of the screenshot | \| Manual Motion and Homing:  \|  \| |
| canopen-en | p166 | cut off at the bottom edge of the screenshot | nCtrl4 |
| canopen-en | p166 | value highlighted, not legible in the image | Controller Kv-Factor: [mm/s/mm] |
| canopen-en | p167 | 660 or 680 unclear | 680mV |
| canopen-en | p167 | asterisk count approximate | Width=***** |
| canopen-zh | p152 | faint text behind dialog | EK1100_OMS1_Demo |
| canopen-zh | p152 | faint text behind dialog | <Local> |
| canopen-zh | p152 | cut at pane edge | 網路 |
| canopen-zh | p152 | faint text behind dialog | EK1100_OMS1_Demo - TcXaeShell |
| canopen-zh | p153 | second Type entry, first word hidden by the red highlight box | Configuration |
| canopen-zh | p154 | row under the menu is not legible |  |
| canopen-zh | p156 | names cut by the context menu; visible prefixes only | nData |
| canopen-zh | p158 | row cut at the figure edge, last digit uncertain | nState5 |
| canopen-zh | p160 | names cut by the context menu; visible prefixes only | nDat |
| canopen-zh | p162 | last letter cut by the context menu | …NTA |
| canopen-zh | p162 | left character cut by the context menu | ) (0x |
| canopen-zh | p162 | cut at pane edge | TINC^N |
| canopen-zh | p166 | row top covered by red highlight box | <0x1403>  2 1 254 0xFE |
| canopen-zh | p170 | field shows cursor only, value not legible | Controller Kv-Factor: [mm/s/mm] \| |
| dev-com-en | p44 | PDF 印 0000 0000 0011b，但 Data 為 23h（應為 0000 0010 0011b） | \| Data \| Echo-BITF1 (upper) \| 00h \| 0000 0000 0011b<br>Return motor state, hall count, and main voltage. \| |
| dev-com-en | p44 | PDF 印 0000 0000 0011b，但 Data 為 23h（應為 0000 0010 0011b） | \| Data \| Echo-BITF1 (lower) \| 23h \| 0000 0000 0011b<br>Return motor state, hall count, and main voltage. \| |
| dev-com-zh | p5 | glyph U+F0E0 | 例外應答的功能碼是詢問的功能碼加上 80h 的值。例: 詢問 03h  例外應答: 83h |
| dev-um-zh | p20 | image shows Vin_v | 文_v 是映射的虛擬電壓[V]。 |
| dev-um-zh | p20 | image shows Vin_v | 文_v 是映射的虛擬電壓[V]。 |
| ev-ss-zh | p6 | +5VDC 符號未標示接到哪一端子 | \| CN5 \| — \| +5VDC \|  \| |
| ev-ss-zh | p6 | 0V 符號未標示接到哪一端子 | \| CN5 \| — \| 0V \|  \| |
| ev-ss-zh | p6 | +5VDC 符號未標示接到哪一端子 | \| CN5 \| — \| +5VDC \|  \| |
| ev-ss-zh | p7 | 0V 符號未標示接到哪一端子 | \| CN5 \| — \| 0V \|  \| |
| ev-ss-zh | p7 | +5VDC 符號未標示接到哪一端子 | \| CN5 \| — \| +5VDC \|  \| |
| ev-um | p3 | link target not in text layer | E.00 的配件請參閱 |
| ev-um | p5 | link target not in text layer | E.00 的介面請參閱 |
| ev-um | p7 | link target not in text layer | E.00 的安裝尺寸請參閱 |
| ev-um | p8 | link target not in text layer | E.00 的連接說明請參閱 |
| ev-um | p53 | PDF prints bits 0 and 1 in one cell; no separate bit 0 description printed | \|09-16<br>(090Fh)\|RS-485 通訊設定\|RS-485 訊號與協定設定<br>通訊物理層設定 Bit field\|Bit 說明<br>0<br>1 Parity <br>0(00b): None<br>1(01b): Odd<br>2(10b): Even<br>2 Stop Bits<br>0: 1 |
| lc1-ss | p1 | p5 3.2 圖中標註 25.36 mm | \| 尺寸 \| (80) * (55) * (26) mm \| |
| lc1-ss | p3 | 06-06 X5(A0X) 初始值 0 對應 A-IN (A0X) | \| 2 \| A0X \| 類比訊號 0 [SPD-IN] \| \| |
| oms2-ss | p2 | printed as 1Mp, possibly a unit typo; kept as printed | \| CANBUS<br>(CANBUS model only) \| CANOpen, 1Mp<br>CiA301 (Dexmart Multi-drive supported) / CiA402 device profile<br>ID set by parameter \| |
| oms2-ss | p6 | printed beside pins 2 and 3; association unclear | 0 to 5V |
| rms1-cal | p3 | 已判定（操作員 2026-11-23，manual-fixes 第 3 條）：範圍 -255 ~ 255；截圖 p3-f1 印 Limit ±256，原文註記改為 `[截圖印 Limit ±256；操作員 2026-11-23 確認範圍 -255~255]` | Max 跟 Min 需在範圍內 ( -255 ~ 255 ) |
| rms1-cal | p4 | 校正目標 field hidden by dialog |  |
| rms1-cal | p4 | 150, 200, 250 partly hidden by red annotation | Position (deg): 0 50 100 150 200 250 300 350 |
| rms1-cal | p4 | tilde may be covered by red line | 圖中波形需佈滿 0 ~ 359 |

共 89 項。

## 2. PDF 疑似錯誤但照印

| 文件 | 頁 | 印出內容 | 疑點 |
|---|---|---|---|
| afs-ss-en | p1 | Single/Three Phrase | Phrase 應為 Phase（拼字錯誤） |
| afs-ss-en | p2 | NOTE The power specification is the for drive NOT including the motor. | 文句錯誤（is the for） |
| afs-ss-en | p9/p10 | *2 … An external replay … | 用字可疑（replay） |
| afs-ss-en | p13 | MBREAKE | 拼字可疑（同頁為 MBRAKE） |
| afs-ss-en | p13 | MBRAKE is “ON” to when motor is running | 文句錯誤 |
| afs-ss-en | p13 | depends | 用字可疑（notes 未附上下文） |
| afs-ss-en | p13 | motor stops Stop method | 文句可疑 |
| afs-ss-en | p14 | intput voltage | 拼字錯誤（intput） |
| afs-ss-en | p15 | can only be rest by cycling the power | rest 疑為 reset |
| afs-ss-en | p15 | before rest the alarm | rest 疑為 reset |
| afs-ss-en | p1/p15 | 版本表型號 AFSD-U400RQ、AFSD-U500RA、AFSD-U1K0RAE（p15）vs 產品表 AFSDR-U400RQ、AFSDR-U500RA、AFSDR-U1K0RAE（p1） | 型號不一致（供 reviewer 確認） |
| bvp-com-en | p3 | It is about 3 ~ 3ms. | stated range repeats 3 (notes) |
| bvp-com-en | p4 | If the slave ID is set to o | lowercase o where zero may be intended (notes) |
| bvp-com-en | p4 | Repeat step 2 to 4 for all byes. | typo: byes (notes) |
| bvp-com-en | p5 | 033 | irregular error-code string (notes) |
| bvp-com-en | p5 | 8Dj | irregular error-code string (notes) |
| bvp-com-en | p8 | The function code to data to write to a holding register. | grammatically incorrect (notes) |
| bvp-com-en | p9 | operation dara | typo: dara (notes) |
| bvp-com-en | p15 | 4061h（Alarm No. register） | sits between 4600h and 4602h, out of sequence (notes) |
| bvp-com-en | p15 | Motor acceleration time (from 3000 to 0 RPM).（DEC Time 列） | acceleration description on a DEC Time row (notes) |
| bvp-com-en | p17 | The COMM error records does not save in EEPROM. | subject-verb agreement (notes) |
| bvp-com-en | p18 | There are 4 data per operation data | grammatically incorrect (notes) |
| bvp-com-en | p18 | which of the control mode is be affected | grammatically incorrect (notes) |
| bvp-com-en | p20 | Hall u edge to the motor back emf. | irregular sentence (notes) |
| bvp-com-en | p21 | 1: Servo-lock (encoder model) / 1: short brake (hall model) | same option number 1 printed twice for Position keeping (notes) |
| bvp-com-en | p27 | matting TPDO | likely typo for matching (notes) |
| bvp-com-en | p28 | matting RPDO | likely typo for matching (notes) |
| bvp-com-en | p31 | Singed int | typographical error (notes) |
| bvp-com-en | p31 | combined in to | typographical error (notes) |
| bvp-com-en | p32 | The message length can be different depends | grammatically incorrect (notes) |
| bvp-com-en | p33 | require the slave to response | grammatically incorrect (notes) |
| bvp-com-en | p33 | respond in sequence on after one | grammatically incorrect (notes) |
| bvp-com-en | p40 | it is regard as 60 r/min | grammatically incorrect (notes) |
| bvp-com-en | p42 | The return data and message length vary depend | grammatically incorrect (notes) |
| bvp-com-en | p46 | Excessive current has flown | grammatically incorrect (notes) |
| bvp-com-en | p46 | till the PWR LED go off | grammatically incorrect (notes) |
| bvp-ss-en | p1 | 3 SINK logic digital inputs (Y1, Y2, 3) | 同頁其他處為 Y3（自相矛盾） |
| bvp-ss-en | p6 | 代碼 7 Motor startup failed ↔ 說明 Error in EEPROM data (Can NOT be reset by ALM-RST). | 代碼與說明列疑似錯位 |
| bvp-ss-en | p6 | 代碼 8 EEP data error ↔ 說明 The motor temperature is too high. Or parameter 01-06 setting incorrect. | 代碼與說明列疑似錯位 |
| bvp-ss-en | p6 | 代碼 10 Motor overheat ↔ 說明 Motor operation speed is over the parameter 05-03 setting. | 代碼與說明列疑似錯位 |
| bvp-ss-en | p6 | 代碼 12 Over-speed ↔ 說明 (1) Encoder not connected ... | 代碼與說明列疑似錯位 |
| bvp-ss-en | p6 | 代碼 13 Encoder error ↔ 說明 Error in EEPROM data ... | 代碼與說明列疑似錯位 |
| bvp-ss-en | p6 | Some alarm can only be rest by cycling the power. | rest 應為 reset |
| bvp-ss-en | p6 | before rest the alarm. | rest 應為 reset |
| bvp-ss-en | p1/p5 | Dimension (mm) (240.5) * (140.5) * (71)（p1）vs 圖 240.50 max.、140.50 max.、71 max.（p5） | 精度不同，請工程部確認 |
| bvp-ss-zh | p1/p2 | 過壓放電 2Amax（p1）vs 運轉功能 POUT2，3Amax（p2） | 同類電流值表述不一致（apparent inconsistency） |
| bvp-ss-zh | p1/p4 | 需外接電阻 2.4K（p1）vs 圖 2.4kΩ（p4） | 同值寫法不一致（apparent inconsistency） |
| bvp-ss-zh | p2 | CAN BUS: 1Mps | 單位 Mps 可疑（unit as printed） |
| bvp-ss-zh | p3/p6 | ALM-RESET（p6 本文）vs ALM-RST（p3 CN4 表、p6 ALM 表） | 同一名稱兩種寫法 |
| bvp-ss-zh | p6 | 報警狀態器存器位址（表題） | 用字可疑（wording as printed） |
| bvp-ss-zh | p6 | 可透過計 ALM LED | 用字可疑（wording as printed） |
| bvp-com-zh | p19 | 數位運轉資料可用餐數或通訊設定（餐數） | apparent error（retained as printed） |
| bvp-com-zh | p20 | 開還控制（Duty-mode 說明） | apparent error（retained as printed） |
| bvp-com-zh | p23 | 轉矩限制賭轉報警 | apparent error（retained as printed） |
| bvp-com-zh | p23 | 保警 | apparent error（retained as printed） |
| bvp-com-zh | p32 | singed int | apparent error；疑為 signed 拼錯 |
| bvp-com-zh | p35 | -300 r/mi | 單位疑似缺 n（連續速度範例） |
| bvp-com-zh | p38/p39 | Mobus | 疑似 Modbus 拼錯（通訊協定說明） |
| bvp-com-zh | p39 | Eco-BITF4 | 拼字可疑（指令格式說明） |
| bvp-com-zh | p40 | 轉速為/Duty | 用字可疑（JG 指令說明） |
| bvp-com-zh | p41 | Singed int | 疑似 signed 拼錯（馬達速度說明） |
| bvp-com-zh | p45 | 報警狀態器存器位址 | 用字可疑（報警區段） |
| bvp-com-zh | p45 | 施加附載 | 用字可疑（報警區段） |
| bvp-com-zh | p45 | 可透過計 ALM LED | 用字可疑（報警區段） |
| cia402 | p2/p10 | 2.2.1 基本轉換公式（p10 本文）vs 目次 2.2.2 基本轉換公式（p2） | 章節號不一致（本文與目次） |
| dev-com-en | p2 | config | wording/typing error (notes) |
| dev-com-en | p2 | Multi-drive lit | wording/typing error (notes) |
| dev-com-en | p3 | one of two method below | appears wrong (notes) |
| dev-com-en | p3 | It is about 3 ~ 3ms | appears wrong (notes) |
| dev-com-en | p4 | set to o | letter o may be intended as zero (notes) |
| dev-com-en | p4 | for all byes | typo for bytes (notes) |
| dev-com-en | p5 | 033（EC column） | unusual exception code (notes) |
| dev-com-en | p8 | The function code to data to write to a holding register. | grammatically wrong (notes) |
| dev-com-en | p9 | operation dara | typo (notes) |
| dev-com-en | p9 | Daya byte count | typo (notes) |
| dev-com-en | p14 | acceleration time（M2 DEC Time description） | wrong term for a deceleration row (notes) |
| dev-com-en | p15 | This is state is for encoder motor only. | grammatically wrong (notes) |
| dev-com-en | p32/p39 | The master sends a query in broadcast and the slaves respond in sequence or nothing depends on the function code in the query. | grammatically wrong (notes) |
| dev-com-en | p41 | The message length can be different depends on the number of the slaves | grammatically wrong (notes) |
| dev-com-en | p41 | it is regard as 60 r/min | grammatically wrong (notes) |
| dev-com-en | p42 | Each bit in the Echo-BITF indicates a specific data to response | grammatically wrong (notes) |
| dev-com-en | p43 | The return data and message length vary depend, | grammatically wrong (notes) |
| dev-com-en | p43 | the slaves after it would not response, | grammatically wrong (notes) |
| dev-com-en | p43 | The slave responds data | grammatically wrong (notes) |
| dev-com-en | p45 | make both slave ID1 and ID2 to stop | grammatically wrong (notes) |
| dev-com-en | p46 | Excessive current has flown through the drive, | grammatically wrong (notes) |
| dev-com-en | p46 | X may vary depends on the parameter setting, | grammatically wrong (notes) |
| dev-com-en | p46 | the input power supply voltage is under the low limit, | grammatically wrong (notes) |
| dev-com-en | p46 | the temperature of the drive is over its maximum limit | grammatically wrong (notes) |
| dev-ss | p5 | 兩個馬達圓圈都印 Motor1（U2/V2/W2 側與 U1/V1/W1 側） | 同名標示兩個馬達（照印，notes 列為疑似錯誤） |
| dev-ss | p2/p5 | CN1 煞車腳位：圖上 2+/2-、1/2 vs 表 MB1-/MB1+/MB2-/MB2+ | 跨頁不一致（照印） |
| dev-ss | p2/p5 | 回生電阻：表 回生電阻連接 5 ohm 以上 (功率依慣量而定，至少 60w) vs 圖 R>=5ohm、50 ~ 100W | 操作員 2026-11-23 判定以新版規格書 p2 為準（R3）；圖照印，註記改為 [依新版規格書 p2：5 Ω 以上、至少 60 W、依慣量而定] |
| dev-ss | p7 | 施加附載超過轉矩限制 X 秒以上。（「附載」） | 用字可疑（照印） |
| dev-ss | p7 | 可透過計 ALM LED 的閃爍次數（「計」） | 用字可疑（照印） |
| dev-ss | p7 | 報警狀態器存器位址（「存器」） | 用字可疑（照印） |
| dev-ss | p1 | CAN BUS: 1Mps（單位） | 單位可疑（照印） |
| dev-ss | p1 | DEV□-F050CE（型號含 □，U+25A1） | 型號含佔位字元，notes 列為疑似錯誤（照印） |
| dev-um-en | p2 | without the aware | grammatical/spelling error (notes) |
| dev-um-en | p2 | for 1 minutes | grammatical/spelling error (notes) |
| dev-um-en | p2 | splashin water | grammatical/spelling error (notes) |
| dev-um-en | p2 | Do not sure | grammatical/spelling error (notes) |
| dev-um-en | p3 | increamental | misspelled or unusually formatted (notes) |
| dev-um-en | p3 | Over voltage recover | misspelled or unusually formatted (notes) |
| dev-um-en | p3 | motor parameter table 的預設值與範圍（notes 未列具體值） | terms look misspelled or unusually formatted (notes) |
| dev-um-en | p4 | Regerative shunt resitor | misspelled (notes) |
| dev-um-en | p5 | resitor | misspelled (notes) |
| dev-um-en | p5 | affective | misspelled (notes) |
| dev-um-en | p6 | Instal | misspelled (notes) |
| dev-um-en | p7–8 | protetive | misspelled (notes) |
| dev-um-en | p7–8 | matting | misspelled or inconsistent (notes) |
| dev-um-en | p7–8 | buttone | misspelled (notes) |
| dev-um-en | p7–8 | Regerative | misspelled (notes) |
| dev-um-en | p7–8 | resitor | misspelled (notes) |
| dev-um-en | p7–8 | Miniumn | misspelled (notes) |
| dev-um-en | p7–8 | various is depends | ungrammatical (notes) |
| dev-um-en | p7–8 | inera | misspelled (notes) |
| dev-um-en | p7–8 | CN4 pin description 5 ohm, 40W | 照印；操作員 2026-11-23 判定以新版規格書 DEV-SS p2 為準（R3），註記改為 [依新版規格書 p2：…] |
| dev-um-en | p9 | interal | misspelled (notes) |
| dev-um-en | p9 | Diferential | misspelled (notes) |
| dev-um-en | p9 | deactive | misspelled (notes) |
| dev-um-en | p9 | 20mAmx | unit/value looks wrong (notes) |
| dev-um-en | p9 | Digital output (Y0/ X1) | printed heading; notes give no reason |
| dev-um-en | p11–15 | erefence | misspelled (notes) |
| dev-um-en | p11–15 | in put | misspelled (notes) |
| dev-um-en | p11–15 | delelerates | misspelled (notes) |
| dev-um-en | p11–15 | prection | misspelled (notes) |
| dev-um-en | p11–15 | INHIBT | misspelled (notes) |
| dev-um-en | p11–15 | leaset | misspelled (notes) |
| dev-um-en | p11–15 | pretct | misspelled (notes) |
| dev-um-en | p11–15 | reseted | misspelled (notes) |
| dev-um-en | p11–15 | outpus | misspelled (notes) |
| dev-um-en | p16 | user sernario | misspelled (notes) |
| dev-um-en | p16 | ParameterM1/M2 | reference as printed; notes give no reason |
| dev-um-en | p16 | slight-position-keeping | reference as printed; notes give no reason |
| dev-um-en | p20 | Accelration | misspelled (notes) |
| dev-um-en | p20 | votlage | misspelled (notes) |
| dev-um-en | p20 | M2 Speed No.3 register 3F13F | 5-character register value; notes give no reason |
| dev-um-en | p20 | OP mode table 印刷值（notes 未列具體值） | listed as looks wrong (notes) |
| dev-um-en | p19/p23 | 0 to 5V (4.8 VDC) / 0 to 10V (9.8 VDC)（p23） | differs from p19 range text (notes) |
| dev-um-en | p24 | Accelration | misspelled (notes) |
| dev-um-en | p24 | M2 Duty No.3 register/text 3F17F | 5-character register value; notes give no reason |
| dev-um-en | p28 | EEP data error | listed as looks wrong (notes) |
| dev-um-en | p28 | reseted | misspelled (notes) |
| dev-um-en | p28 | alarm terminology and all alarm descriptions（notes 未列具體值） | listed as looks wrong (notes) |
| dev-um-zh | p9 | 我插入電線 | 印刷錯字（Printed typos kept） |
| dev-um-zh | p11 | RGN-R（CN4 表；頁碼由 src.md 定位） | 印刷錯字（Printed typos kept） |
| dev-um-zh | p20/p25 | 生效 生效（02-25 表頭） | 表頭重複字（printed typo kept） |
| dev-um-zh | p20 | 3F13F | 印刷錯字（printed typo kept） |
| dev-um-zh | p24 | 3F17F | 印刷錯字（printed typo kept） |
| dev-um-zh | p24 | M1 Duty No.3（03-23 列，text layer） | 列名印刷錯字（printed typo kept） |
| dev-um-zh | p25 | 油門型1 | 印刷錯字（printed typo kept） |
| dev-um-zh | p26 | 節流閥類型（表頭） | 印刷錯字（printed typo kept） |
| dev-com-zh | p2 | DEV 動器支援 | 疑似漏字（驅） |
| dev-com-zh | p2 | 多器存器寫入 | 疑似錯字 |
| dev-com-zh | p4 | 讀取器存器資料 | 疑似錯字 |
| dev-com-zh | p4 | 寫入單個器存器資料 | 疑似錯字 |
| dev-com-zh | p4 | 寫入多個寄存計資料 | 疑似錯字 |
| dev-com-zh | p5 | 033（EC 欄） | 異常代碼（與相鄰 01h、02h 不同） |
| dev-com-zh | p13 | 0012h 標為 M1 當前轉速（M2 暫存器序列內） | 名稱與序列不符 |
| dev-com-zh | p11/p16 | Bit1=X2（p16，4605h input Bit Field）vs NET-X1（p11，1400h bit 1） | 同一位元名稱不一致 |
| dev-com-zh | p18 | 4612h–4615h | 與 M2 暫存器序列不一致 |
| dev-com-zh | p19 | 近期 10 的筆資料 | 疑似錯字 |
| dev-com-zh | p20 | 可用餐數或通訊設定 | 疑似錯字（餐數） |
| dev-com-zh | p20 | M1、M2 減速列說明：加速時間 | 減速列說明寫成加速時間 |
| dev-com-zh | p22 | 開還控制 (Duty) | 疑似錯字 |
| dev-com-zh | p24 | PMW 輸出頻率 | 疑似 PWM 拼錯 |
| dev-com-zh | p32 | singed int | 疑似 signed 拼錯 |
| dev-com-zh | p34 | 可的指令 | 字詞異常（appear unusual） |
| dev-com-zh | p34 | 運傳資料 | 字詞異常（appear unusual） |
| dev-com-zh | p34 | 位置下位) | 字詞與括號異常（appear unusual） |
| dev-com-zh | p35 | r/mi | 單位疑似截斷（reverse-speed 範例） |
| dev-com-zh | p38/p39 | Mobus | 疑似 Modbus 拼錯（與附近 Modbus 不一致） |
| dev-com-zh | p38 | 時接設定 | 疑似錯字 |
| dev-com-zh | p38 | 站存器 | 疑似錯字 |
| dev-com-zh | p43/p44 | r/mi | 單位疑似截斷（reverse-speed 範例） |
| canopen-en | p13 | Reversed（SDO Upload Segment 格式表） | 疑為 Reserved（notes） |
| canopen-en | p15 | Upload SDO segment fitst time / … response | 拼字 fitst（retained verbatim） |
| canopen-en | p19 | Scan Devcie（截圖按鈕標籤） | 拼字錯誤（照印） |
| canopen-en | p38 | unsigne16（1017h Data Type） | 拼字錯誤（應為 unsigned16） |
| canopen-en | p63–65 | unsigne16（Data Type 欄） | 拼字錯誤 |
| canopen-en | p64/p65 | InhibitTime( unit:0.1us )（p64 RPDO）vs InhibitTime( unit:0.1ms )（p65 TPDO） | 單位不一致 |
| canopen-en | p76/p77/p78 | unsigne16（1017h Data Type；p77 03h/05h、p78 03h/05h 同） | 拼字錯誤（應為 unsigned16） |
| canopen-en | p77 | SynchronousSynchronous：00 ~ F0h、AsynchronousAsynchronous：FEh ~ FFh（14.2.1 RPDO 02h Remarks） | 來源重複字 |
| canopen-en | p77 | Acyclic synchronous AcyclicSynchronous: 0（14.2.1 TPDO 02h Remarks） | 值印為 0，notes 列為可疑 |
| canopen-en | p78 | PDO Mapping Parameterup value Parameter09-26 CANopen PDO Mapping Selection 。 / up Aftercan SDO Modified PDO Mapping。 | 句子不通順（照原樣保留） |
| canopen-en | p88 | Isstartclick（IMR、CMR Description） | 疑為 Is start click |
| canopen-en | p88 | Time = motionquantity x 2 / connect Command Speed（IMR） | 疑為 motion quantity；句意不通 |
| canopen-en | p87/p89 | Motornot（FREE、SVOFF Description；FREE motionCondition） | 疑為 Motor not |
| canopen-en | p87/p89 | Faultcan（ALM-RST motionCondition） | 疑為 Fault can |
| canopen-en | p89 | notetc0（SVOFF motionCondition） | 字串殘缺 |
| canopen-en | p87/p89 | (StoppeddirectionSTOP-MODE Setting)（JG Description） | 疑為 Stopped direction |
| canopen-en | p89 | VelocityControlModeifDATA SettingSpeedsmall60r/min(notIs0): Speedwill60r/min。（JG DATAn-2） | 語意不清 |
| canopen-en | p91 | Mappingdirection（表頭） | 疑為 Mapping direction |
| canopen-en | p91/p96 | 2. CIA402 ECat PDO Mapping（p91 條列）vs CiA 402 EtherCAT（p96 標題／TOC） | 用字不一致 |
| canopen-en | p89 | (FC 67h)（頁首 Note）vs (FC 43h)（表後 Note） | 同類 Note 的錯誤碼不同（請核對） |
| canopen-en | p97/p98 | 00000008h（RPDO4 01h）vs 00000008（TPDO4 01h） | 同一欄值寫法不一致 |
| canopen-en | p97 | map taget position（RPDO1 04h remark） | 拼字 taget |
| canopen-en | p99 | map taget position | 拼字 taget |
| canopen-en | p110 | Defaultvalue: 1/1；use Use DefinitionVelocityUnit | 字詞可疑 |
| canopen-en | p133 | 606Eh／6070h 註記欄末尾單獨 up | 疑似歸屬錯誤（may belong to neighbouring row） |
| canopen-en | p137 | Target velocity be（12 列第一段） | 句子截斷（照抄） |
| canopen-en | p143 | Target torque be | 句子截斷（照抄） |
| canopen-en | p142 | Low velocity limit valuea(60C8h)（圖內） | 拼字 valuea（圖內即為 valuea） |
| canopen-en | p145 | Indexv= 0x3001 ( 0x3000 + 01 ) | Indexv= 拼寫可疑（照抄） |
| canopen-en | p139 | 17.9.7 7. 與 17.9.8 7. | 章節號重複 7.（outline 照抄） |
| canopen-en | p145 | Each parameter has approximately 100,000 write cycles…（警語） | 每組印 3 次（共 6 行），重複印刷 |
| canopen-en | p163 | Maximum Accerleration、Default Accerleration | 拼字 Accerleration |
| canopen-en | p164/p165 | Acticate Configuration（p164 正文） | 拼字 Acticate；p165-f1 對話框為 Activate Configuration |
| canopen-en | p168 | Descrition（三張 PDO 表各一處） | 拼字錯誤 |
| canopen-en | p168 | map taget position | 拼字 taget |
| canopen-zh | p17 | Upload SDO segment fitst time（及 … response） | 拼字 fitst（typo kept） |
| canopen-zh | p19 | e.g.object | notes 列為 appears wrong（未說明原因） |
| canopen-zh | p19 | 0800 0024h No data available | notes 列為 appears wrong（未說明原因） |
| canopen-zh | p111 | 若要停用需將 Min 和 Max 都設為 0；（607Dh 列末句） | 句子未完，該列 p111/p112 無續行 |
| canopen-zh | p117 | 使用者定義加速度單位（607Fh/6080h/6082h 列，重要注意事項欄） | 速度物件的說明寫成加速度單位 |
| canopen-zh | p118 | 軌跡產生（比較表首列） | 疑似漏字（文字層與影像皆無「器」） |
| canopen-zh | p143 | 17.9.8 7. PT Mode 核心物件表格（前節 17.9.7 亦為 7.） | 章節號 7 重複，順序上應為 8 |
| canopen-zh | p146 | Low velocity limit valuea(60C8h)（圖內） | 拼字 valuea（圖上錯字，保留） |
| canopen-zh | p149 | Indexv= 0x3001 ( 0x3000 + 01 ) | Indexv= 疑為 Index 誤植（圖上相同） |
| canopen-zh | p149 | 每個參數有大約 10 萬次的寫入限制…（警語） | 每組印 3 次（共 6 次），疑為重複印刷 |
| canopen-zh | p168 | Acticate Configuration（p168 caption） | 拼字 Acticate（dialog 為 Activate Configuration） |
| ev-com-en | p2 | to be affective. | typo (notes) |
| ev-com-en | p5 | 8biys | typo (notes) |
| ev-com-en | p5 | 033 | irregular exception code (notes) |
| ev-com-en | p6 | (E is 16 bits). | abbreviation may be wrong (notes) |
| ev-com-en | p9 | operation dara | typo (notes) |
| ev-com-en | p11 | NET-X75 | label unusual among adjacent NET-X labels (notes) |
| ev-com-en | p12 | bi5~bit7 | misspelled bit label (notes) |
| ev-com-en | p12 | bit9=Y2, bit9=YH | bit number repeated (notes) |
| ev-com-en | p14 | Release unit motor stops, then turn into Lock. | wording malformed (notes) |
| ev-com-en | p17 | 03-09 to 09-16 | ID range looks unusual (notes) |
| ev-com-en | p17 | Speed No.0n | label looks unusual (notes) |
| ev-com-en | p17 | Duty No.0 to Duty No.7 default: 100, 200, 300, 300, 400, 500, 600, 5800, 1000 | nine values for eight IDs (notes) |
| ev-com-en | p18 | Hall u edge to the motor back emf. | wording malformed (notes) |
| ev-com-en | p20 | heaving load starting | typo (notes) |
| ev-com-en | p20 | 08-11 lists 1: Servo-lock (encoder model) and 1: short brake (hall model) | same option number printed twice (notes) |
| ev-com-en | p27 | Upper (16bi) | first bit-width label looks truncated (notes) |
| ev-com-en | p29 | Data is 0 for ISTP command. | command name differs from ISTOP (notes) |
| ev-com-en | p33 | Direct I/O status: Y2 and YH both bit9 | repeated bit (notes) |
| ev-com-en | p35 | 5.9 Multi-drive let message examples | 'let' inconsistent with 'lite' (notes) |
| ev-com-en | p14 | motor state table: 9 SLIGHT-POS-KEEPING | p11, p14 and p33 register lists give SLIGHT-POS-KEEPING as 8 (found by the MVP-3 spot check 2026-11-01) |
| ev-ss-en | p3 | EERPOM error | 應為 EEPROM（原樣） |
| ev-ss-en | p3 | gain and off set | PDF 有誤（off set，原樣） |
| ev-ss-en | p6 | RS-485 Salve ID | Slave 拼成 Salve（表頭原樣） |
| ev-ss-en | p12 | When the EXT-ERROR input it ON | it 應為 is（原樣） |
| ev-ss-en | p15 | Alarm code 6 LED Blink 4 times | 與代碼 4 相同，疑為印刷錯誤（原樣） |
| ev-ss-zh | p3 | 電器特性（RS-485 表） | 疑為「電氣特性」 |
| ev-ss-zh | p8 | RUN-OU 為「OFF」 | 疑為 RUN-OUT |
| ev-ss-zh | p10 | 施加附載超過轉矩限制 X 秒以上 | 疑為「負載」 |
| ev-ss-zh | p10 | 可透過計 ALM LED 的閃爍次數 | 疑為「計算」 |
| ev-um | p3 | 「停止持保持力」參數(08-11) | 「持」重複，疑為打字錯誤 |
| ev-um | p8 | 主電源(+)連接至 N3 的 B+ | N3 疑缺 C（CN3） |
| ev-um | p9 | 數位輸入電原設定 | 電原 疑為 電源 |
| ev-um | p14 | EN-OUTVA-OUT 輸出「ON」 | 訊號名疑似缺分隔符 |
| ev-um | p14 | RUN-OU 為「OFF」 | 訊號名疑缺 T |
| ev-um | p26 | 設定電壓 0.0.5V | 數字格式異常 |
| ev-um | p29 | singed int (16 bits) | singed 疑為 signed |
| ev-um | p17/p34/p35 | Mobus | 疑為 Modbus 拼錯 |
| ev-um | p32/p37/p38 | FED4h = -300 r/mi (反轉) | r/mi 疑缺 n |
| ev-um | p40 | 讀取器存器資料 | 字元錯誤 |
| ev-um | p40 | 寫入單個器存器資料 | 字元錯誤 |
| ev-um | p40 | 寫入多個寄存計資料 | 字元錯誤 |
| ev-um | p41 | Modubs | 字母對調（Modbus） |
| ev-um | p36/p45/p46/p47 | EBRKAE | 與其他處 EBRAKE 字母對調 |
| lc1-ss | p1/p5 | 尺寸 (80) * (55) * (26) mm（p1 1.2）vs 圖標 25.36 mm（高度，p5 3.2） | 尺寸不一致 |
| lc1-ss | p3/p6 | 類比訊號 0 [SPD-IN]（p3 1.4.6 pin 2）vs 0: A-IN (A0X)（p6 06-06） | 名稱不同 |
| lc1-ss | p2 | #### 1.4.4.（標題只印 1.4.4.，下方無內容） | 疑似 PDF 缺漏 |
| lc1-ss | p6 | 施加附載超過轉矩限制 X 秒以上 | 「附載」與同列「施加負載超過額定負載」不一致（疑為「負載」） |
| lc1-ss | p6 | 可透過計 PWR LED 的閃爍次數 | 「計」疑為「計算」 |
| lc1-ss | p5 | NOTE 當工作效率達到 60%以上（「工作效率」） | 語意待確認 |
| lc1-ss | p3/p4 | RS485_B / RS485_A（p3 1.4.9）vs RS485B / RS485A（p4 接線圖） | 同一訊號名寫法不一致 |
| lc1-com | p4 | 033 | 與相鄰十六進位代碼不一致（疑似錯字） |
| lc1-com | p6 | 寄存器數 (上位) / 寄存器數 (下位)（06h 範例） | 疑為寫入值位元組，非寄存器數 |
| lc1-com | p9/p12 | -32767 ~+32768 counts（p9）vs -32768 ~+32767 counts（p12） | Hall-count 範圍正負端點相反 |
| lc1-com | p11 | 4061h（Alarm No.，位於 4600h 與 4602h 之間） | 數字可能對調 |
| lc1-com | p9/p11 | Bit1=X2（p11 直接輸入）vs Bit1=X1（p9） | 位元名稱不一致 |
| lc1-com | p13 | 近期 10 的筆資料 | 用字疑誤 |
| lc1-com | p14 | 數位運轉資料可用餐數或通訊設定 | 「餐數」疑為錯字 |
| lc1-com | p14 | 數位減速時間 No.0 ~ 數位減速時間 No.3（說明：馬達加速時間數位設定。） | 減速列說明寫成加速 |
| m1-ss | p1 | 1Mps（CAN BUS 規格） | 單位寫法異常（unusual） |
| m1-ss | p1 | 100Mps,Cia402（EtherCAT 規格） | 寫法異常（unusual） |
| m1-ss | p4 | (CNAOPEN)（CANBUS host 標示） | 疑為 CANOPEN 拼錯 |
| m1-ss | p7 | D.00 RS-485 Multi-drive Lite | 寫法異常／不完整（unusual/incomplete） |
| m1-ss | p7 | 可透過計 PWR LED | 寫法異常／不完整（unusual/incomplete） |
| m1-ss | p8 | 施加附載超過轉矩限制 | 與附近「施加負載」不一致 |
| m1-um-zh | p13 | 序號 0, 2, 3, 4, 5（無 1） | 序號跳號（照印） |
| m1-um-zh | p17 | 02-25 表頭 生效（重複兩次，末欄應為 模式） | 表頭錯誤（照印） |
| m1-um-zh | p18/p22 | Set by CCW/CW input.（p18）vs 透過 CCW/CW input. 及 (unipolar)（p22） | 同表不同頁用字不一致 |
| m1-um-zh | p17/p21 | 油門類型1（p17）vs 油門型1：Single-ended reverse（p21） | 名稱不一致 |
| m1-um-zh | p20 | 02-12 預設值 8 5 | 預設值疑為 85（照印） |
| m1-um-zh | p23 | 4.6.1. 使用Duty模式的參數設定（位於 4.6 下） | PDF 複製錯誤（notes） |
| m1-um-zh | p17/p21 | “5. | PDF 句子於此截斷（照印） |
| m1-um-zh | p23 | “ 4 ． | PDF 句子於此截斷（照印） |
| m1-um-zh | p14/p15 | M1 數位減速時間（p14）與 M1 數位緩加速時間（p15）都印 ID 04-05 ~ 04-08、0404h ~ 0407h／4004h ~ 4007h；本手冊未列 04-09 ~ 04-12 | 同 ID 同位址（照印，加 `[手冊不一致]` 並列兩種讀法，2026-11-23 PM；不套 DEV 的判定 B） |
| m1-um-en | p14/p15 | M1 Digital Deceleration Time（p14）與 M1 Digital Softening Time（p15）都印 ID 04-05 ~ 04-08、0404h ~ 0407h／4004h ~ 4007h | 同上（中英兩版印法相同，不算 §3 中英不一致） |
| oms1-ss | p2 | 1 pt: MOTOR-OT (NTC: R25=10K, R25/100~=4000) 中的 R25/100~=4000 | NTC B 值通常寫作 B25/100（kept as printed） |
| oms1-ss | p2 | CANOpen, 1Mps（CANBUS） | 單位可能為 Mbps（kept as printed） |
| oms1-ss | p3 | < (50) * (56) * (15)（General Specifications, Dimension） | 前導 < 與括號看似異常（kept as printed） |
| oms2-ss | p2 | CANOpen, 1Mp（Communication, CANBUS row） | possible unit typo ([待確認]，未核對） |
| oms2-ss | p2/p6 | 1 pt: MOTOR-OT (NTC: ...)（p2 Power）vs MOT-OT NTC（p6 圖） | naming differs (notes) |
| oms2-ss | p2/p3 | ID set by parameter（CANBUS 列，p2 與 p3 各印一次） | printed twice (notes) |
| oms2-ss | p3/p4 | Dimension < (75) * (62) * (18)（p3）vs 圖 75.00 / 60.98 / 15.63（p4） | values differ across pages, not reconciled (notes) |
| omx-mit | p5 | Byte[3] = v[3:0] \\| kp[11:8]、Byte[6] = kd[3:0] \\| t[11:8] | 「\\|」實為位元串接而非 OR；原文無移位符號（保留原文） |
| rms1-ss-en | p3 | EtherCAT 料號 M04B-SRSS-TB(LF)(SN)（前段為 BM04B-GHS-TBT(LF)(SN)） | 缺前綴 B，與前段不一致（保留原文） |
| rms1-ss-en | p7 | EXT Encoder - RS485 表第 4 列 3V3 vs 圖 3.3VDC | 同值寫法不一致（保留原文） |
| rms1-cal | p3 | 本文「Max 跟 Min 需在範圍內 ( -255 ~ 255 )」 vs 同頁圖 Limit: ±256 | 操作員 2026-11-23 判定範圍 -255~255（第 3 條）；本文照印，註記改為 [截圖印 …] |
| cia402 | p10 | 本文 2.2.1 基本轉換公式，目錄為 2.2.2 | 章節編號前後不一致 |
| dev-com-en | p44 | Slave 2 回應 Echo-BITF1 說明印 0000 0000 0011b，但 Data 為 23h，說明文字含 main voltage（應為 0000 0010 0011b） | PDF 疑似錯誤，照印 |
| dev-com-en | p16-18 | Monitor 寄存器位址疑似誤植：4061h、4A61h、411h、M2 4612h–4615h、4A616h | PDF 疑似錯誤，照印 |
| lc1-ss | p1 vs p6 | input function name SERVO-ON (p1) vs SERVO-EN (p6). (spot check) |  |
| afs-ss-en | p13 | CC mode text 'When REV is “ON”, motor start CW operation.' (REV likely CCW; table column says CCW operation). As printed. (spot check) |  |

共 335 項。

### 2b. 文字／文法疑點（不影響數值）

| 文件 | 頁 | 印出內容 | 疑點 |
|---|---|---|---|
| bvp-ss-en | p6 | 代碼 20：The hall sequences no matching the drive’s setting. | 文法錯誤 |
| canopen-en | p11 | isnoSuccessWriteCanCheckResponseFrameData 0（Remarks 欄） | 字串殘缺、連寫（malformed, concatenated） |
| canopen-en | p17 | Access failed due to an hardware error. | 文法錯誤（an hardware） |
| canopen-en | p17 | e.g.object dictionary is generated from file and generation fails because of an file error | 文法錯誤（an file） |
| canopen-en | p37 | ErrorRegister = error_reg_m0 \\| error_reg_m1、IndicatesHistoryErrorCode、Write0IsClearHistoryErrorCode、HistoryErrorCode、IsLatestErrorCode | 連寫的物件描述（concatenated, kept as printed） |
| canopen-en | p39/p40 | unsigne16、RPDO InNoneFunction、Parameterup value、PDO Mapping Parameterup value、up Aftercan SDO Modified PDO Mapping | 拼字或連寫（apparent misspellings or concatenation） |
| canopen-en | p49–52 | WriteOperational HastimesnumberLimit、canWrite、ThisLimitcan、itsotherCMD | 連寫或拼字（retained as printed） |
| canopen-en | p54 | DEV Rev A Parameter 09-19 toSetting、DEV ReV D+ | 連寫；版本名 ReV 與 Rev 不一致 |
| canopen-en | p55–58 | unsigne16、Producer heartbeat timeProducer TimeInterval、up PDO Mapping Control Mode、up Aftercan SDO Modified PDO Mapping | 拼字或連寫（retained as printed） |
| canopen-en | p103 | IdentifierIsis/no:、Settingnotsame Hasthat、Motorstaticstop = is、Motor staticstop = no | 連寫或字詞可疑（疑似有誤，依文字層保留） |
| canopen-en | p103 | up OrResetAfter motionrotation、Drive andInitialization、Startfast StoppedFunction、Enable motionFunction ClearthatHasinternalset-points | 連寫（疑似有誤，依文字層保留） |
| canopen-en | p104 | FaultReset:ifDriveNoneFaultthenClear controlword In fault reset Bit | 連寫（疑似有誤，依文字層保留） |
| canopen-en | p109 | needImportant Notes、FunctionDescription（欄頭） | 連寫（疑似有誤） |
| canopen-en | p109 | Use DefinitionUnit， Factor Group rotation Isinternal quantityvalue | 連寫（疑似有誤） |
| canopen-en | p109 | SettingDriveAtPositionModebelow TargetPosition | 連寫（疑似有誤） |
| canopen-en | p109 | EachnewTargetPositionallwillbe | 連寫（疑似有誤） |
| canopen-en | p109 | use directiondirection；UseAnd | 連寫（疑似有誤） |
| canopen-en | p109 | MotormostlargeSpeed | 連寫（疑似有誤） |
| canopen-en | p109 | DefinitionEncoder quantityAndMotorrotationnumber close | 連寫（疑似有誤） |
| canopen-en | p110 | rotationonerevolutions motion | 連寫（疑似有誤） |
| canopen-en | p110 | Feedquantity，Use Unit | 連寫（疑似有誤） |
| canopen-en | p111 | FunctionDescription、needImportant Notes（表頭） | header texts run together (notes) |
| canopen-en | p114 | Controlword 表：0：etc Current Complete、1： i.e. new、1： CurrentVelocity ToCurrentTarget， After new | 字詞殘缺（notes） |
| canopen-en | p114 | Statusword 表：0：etc newSettingclick、1：positiveAt Settingclick、1：alreadyTo TargetPosition、1： and | 字詞殘缺（notes） |
| canopen-en | p114 | 17.3.8.1／17.3.8.2 虛線框：click：newCommandwill i.e.InbreakCurrent motion、click：newCommandwilletc Current CompleteAfter、1. WritetheoneTargetPosition | 字詞殘缺（notes） |
| canopen-en | p114 | 6. Drivewill thatHasPositionclick | 字詞殘缺（notes） |
| canopen-en | p115 | 607Dh 列：SettingDriveAtPositionModebelow TargetPosition；CommandExceededRange notwill, status wordInbit7 warnwillbe Is1 | 字詞殘缺（notes） |
| canopen-en | p116 | 60F2h 列：00 = Relative BeforetimesTarget、01 = To oldTargetAfter combinenew、10 = canconnect newSetting motion、11 = most | 字詞殘缺（notes） |
| canopen-en | p116 | 17.4.1.1 表：Driveinternal、Control、Updateddirection、timesTargetPosition、Cycle ContinuousUpdated | 字詞殘缺（notes） |
| canopen-en | p117 | 17.4.1.1 續列：Velocity/AccelerationSetting、i.e. need、low、high（ Cycle） | 字詞殘缺（notes） |
| canopen-en | p119 | 17.4.5 續列：0：Drive and、1：DrivepositiveAtand Command、1： and；60B0h Positionto；60B2h use/ | 字詞殘缺（notes） |
| canopen-en | p121 | Following error window (and)、Following error time out (and)、Position window ()、Thisvaluewillopen、ThisvalueRangeinternalwillopen | 字詞殘缺（notes） |
| canopen-en | p122 | Following error actual value (Actualand value)、Current and、PositionControl outputvalue、At ControlIn IsVelocity value、Usedirection（表頭）、connectwillCurrentPosition Is click | 字詞殘缺（notes） |
| canopen-en | p122 | Onlyopenclose （None Z ） | 字詞殘缺（notes） |
| canopen-en | p123 | PerformIn、beInbreakOr Start、alreadyComplete ，but To TargetPosition（Statusword 列） | 字詞殘缺（notes） |
| canopen-en | p123 | againtimesTrigger、theone（17.6.5.1 code box） | 字詞殘缺（notes） |
| canopen-en | p124 | againtimesTrigger、theone（17.6.5.2 code box） | 字詞殘缺（notes） |
| canopen-en | p125 | TriggerHome Switch、Home SwitchagaintimesTrigger、Home SwitchTrigger、theone（17.6.5.3 code box） | 字詞殘缺（run-together words kept） |
| canopen-en | p126 | 17.6.5.4 code box（同 p125 類字串） | 字詞殘缺（notes） |
| canopen-en | p130 | 17.6.6.1：SelectionUse direction、clickAnd use click quantity、Standarddirection、itsother: Reserved、opencloseVelocity(fast）、clickVelocity(slow）Use | 字詞殘缺（notes） |
| canopen-en | p130 | 17.6.6.2：outputDriveSupported thatHasdirection、eachdirection；17.6.6.3：ReadopencloseState、negativedirection openclose、positivedirection openclose、clickopenclose | 字詞殘缺（notes） |
| canopen-en | p130 | 17.6.5.10 code box：connectSettingCurrentPositionIs click、notRequiredAt Operation Enabled State、CompleteAfter：、AbsoluteEncoderOr motion；表頭 needImportant Notes | 字詞殘缺（notes） |
| canopen-en | p133 | Statusword 表：0：Target To (Halt=0) OrAxispositiveAt (Halt=1)、1：Targetalready To (Halt=0) OrAxisVelocityIs0 (Halt=1)、0：Velocitynotetc0、1：Velocityetc0、0： Tomostlarge | 字詞殘缺（notes） |
| canopen-en | p133 | 1： Tomostlarge | 字詞殘缺（notes） |
| canopen-en | p133 | Object 表：SettingMotor TargetVelocityvalue、Motor motiondirectiondirectionAndVelocity、EachCyclecanUpdated、ReadMotorCurrentActualVelocity、breakisnoTo TargetVelocity Range | 字詞殘缺（notes） |
| canopen-en | p133 | Rangeinternalwillopen, TimeVelocity、VelocityAt internal Time、breakMotorisnostaticstop value、willopen, TimeVelocity threshold、Velocitylow value Time | 字詞殘缺（notes） |
| canopen-en | p134 | Limitmostlarge Velocity、MotormostlargeVelocity、Motor Velocity；註記 Use DefinitionUnit、to Motor | 字詞殘缺（notes） |
| canopen-zh | p18 | Access failed due to an hardware error. | 文法錯誤（an hardware） |
| canopen-zh | p19 | an file error | 文法錯誤（an file） |
| ev-ss-en | p13 | The operation data can be set are speed, ACC/DEC time, torque limit. | 文法（原樣） |
| ev-ss-en | p13 | pulse signals depends on | 文法（原樣） |
| ev-ss-en | p15 | The parameter setup value exceeds the its limit | 文法（原樣） |
| ev-ss-en | p16 | There are 2 different digital input mode (SC or CC mode) can be selected | 文法（原樣） |
| ev-ss-en | p16/p17 | the rated of deceleration time setting | 文法（原樣，p16、p17 同） |
| rms1-ss-en | p1 | All specifications in this document are subjected to change without notifications to the related stakeholders.（NOTE） | 文法異常（subjected to change） |

共 55 項。

## 3. 中英版數值不一致

### canopen zh/en
Tables compared: 203; mismatches: 0

| item | zh page | zh value | en page | en value | note |
|---|---|---|---|---|---|

No confirmed numeric mismatches. Method: 203 zh / 207 en Markdown tables aligned by section number and row key (index + sub-index / parameter / CAN-ID). Compared 1073 object-dictionary rows on sub-index, access, data type and default, plus every numeric/hex token in each table row, section and figure block (PDO setting, PDO mapping, Modbus, Multi-CMD, CiA 402 object tables, SDO/PDO frame examples, DEV CAN ID, TwinCAT figures).
Every candidate turned out to be formatting, not a value difference:
- rows split at page breaks (1400h/1800h sub 01h–02h COB-ID and TransmissionType cells; en p76→p77 checked in the PDF, 00000500h is on p76);
- en splits per-index rows that zh merges (BVP 13.2.1, 60CAh option 4 on its own en row);
- "unsigned 32" vs "unsigned32";
- digits merged into machine-translated prose (1003h "Write0Is…", 607Dh/6065h "Is1");
- byte tables laid out differently in en (sections 4 and 10);
- example text present in only one edition (6091h "5:1", TwinCAT "MDP 742", scope "680mV [待確認]").

### bvp-com zh/en
Tables compared: 85; mismatches: 18（04-01 ~ 04-04 列已依 2026-11-23 修正清單第 4 條移除）

Both editions confirmed against their own PDFs. No cleaning errors found.

| item | zh page | zh value | en page | en value | note |
|---|---|---|---|---|---|
| Tb2 transmission waiting time (std Modbus) | 4 | about 3 ~ 5 ms | 3 | "about 3 ~ 3ms" | en printed this way in the PDF; the same Tb2 in the Multi-drive and Multi-drive lite sections says 3 to 5 ms in en |
| Tb3 broadcast interval | 4 | C3.5 + 10 ms or more | 3 | C3.5 plus 5ms | |
| FC 03h max registers per read (FC table and 2.3.1 prose) | 5, 8 | up to 32 | 4, 7 | up to 16 | en also adds to the EC 03h row (p5) "requested registers over 16" |
| FC 10h max registers per write (FC table and 2.3.3 prose) | 5, 10 | up to 32 | 4, 9 | up to 16 | |
| 2.3.1 read example: start register, response addresses, query CRC | 8 | 0300h / 0301h; CRC C4h 4Fh | 7 | 0308h / 0309h; CRC 45h 8Dh | response CRC 7Fh 70h identical in both |
| 2.3.2 write example: register address, CRC | 9 | 3F00h; CRC 85h 93h (query and response) | 8 | 3F08h; CRC 04h 51h | write value 012Ch (300) identical |
| 2.3.3 multi-write example: addresses, CRCs | 10, 11 | 3F00h..3F03h (low bytes 00h..03h); query CRC 6Ch 0Ah; response CRC CDh EDh | 9, 10 | 3F08h..3F0Bh (low bytes 08h..0Bh); query CRC 8Dh D5h; response CRC 4Ch 2Fh | values 300/600/300/600 identical |
| 1400h NET-IN bit 15 | 12 | NA | 11 | NET-X15 | both editions list parameter 09-15 (NET-X15) |
| Dynamic data 0008h (ID 09), 09-17 = 3, direct IO input bit field | 13 | Bit0=X1 ... Bit3=X4, Bit4=X5(DIO1), Bit5=X6(KEY-IN), Bit6=X7(A1X), Bit7=X8(A2X), Bit8=X9(XH1), Bit9=X10(XH2), Bit10=X11(STO1), Bit11=X12(STO2), Bit13~15 reserved | 12 | Bit0=X1, Bit1=X2, Bit2=A0X, Bit3=A1X, Bit4=XH0, Bit5=XH1, Bit6=XH2, Bit7=XH3, Bit8=STO1, Bit9=STO2, Bit10~15 reserved | monitor data 4605h (zh p16 / en p15) uses the zh-style X1..X12 map in both editions |
| Dynamic data 000Ch (ID 13) and 000Dh (ID 14), 09-17 = 2 | 14 | "current command position Index" / "Pos", range 0 ~ 65535 | 13 | Reserved, range - | settings 3 (CMD pos H/L) match |
| 3.3.2 motor state table, SLIGHT-POS-KEEPING / STO | 15 | state number 9 = SLIGHT-POS-KEEPING; no STO row | 14 | 8 = SLIGHT-POS-KEEPING; 9 = STO (new row) | both editions' state lists elsewhere give 8 = SLIGHT-POS-KEEPING, 9 = STO |
| Advanced operation data, acceleration change rate No.0~3 (ID, EEP, RAM) | 19 | ID 04-05 ~ 04-08; 0404h ~ 0407h; 4004h ~ 4007h (same ID and addresses as DEC Time) | 19 | ID 04-09 ~ 04-12; 0408h ~ 040Bh; 4008h ~ 400Bh | deceleration rate 04-13 ~ 04-16 (040Ch ~ 040Fh) matches |
| 01-04 No load full speed EEP / RAM address | 20 | 0103h and 0113h; 3D03h and 3D13h | 20 | 0103h; 3D03h | |
| 02-02 Min speed range | 21 | 60 ~ 10,000 r/min | 21 | Encoder model 1 ~ 10,000; Hall model 60 ~ 10,000 r/min | |
| 02-03 / 02-04 analog ACC/DEC time max / min range | 21 | 1 ~ 15,000 ms | 21 | 100 ~ 15,000 msec | |
| 4.3.1 Multi-drive speed command data type and range | 32 | unsigned int (16 bits), 0 ~ 4000 r/min | 31 | signed int (16 bits), -4000 to 4000 r/min | the 4.3 table in zh (p31) also says -4000 ~ 4000, so zh disagrees with itself |
| 5.6 Multi-drive lite SVOFF / ALM-RST use condition | 40 | parameter 01-10 / 01-26 not 0 | 40 | parameter 01-10 not 0 | 01-26 is not defined in either parameter table |
| 5.7 Echo-BITF bit 0 motor state list | 40 | 0 ~ 8 (ends at 8: SLIGHT-POS-KEEPING) | 41 | 0 ~ 9 (adds 9: STO) | |

Present in only one edition, not counted above: zh p23-24 parameters 03-16 ~ 03-32 (VR speed/duty, 0310h ~ 0317h, defaults 3000/100/1500) are absent in en; en p20 has reserved rows 01-23 ~ 01-25 (0116h ~ 0118h, 3D16h ~ 3D18h) absent in zh; en p31 4.3 table has extra rows (speed during positioning, acceleration 0.1 ~ 10.0 sec, deceleration, torque limit 0 ~ 200.0 %) absent in zh; en p46 alarm table has an extra "Fast flashing STO" row; en 4.6 refers to parameter 08-15 for the returned position format, zh does not.

### dev-com zh/en
Tables compared: 86 (all tables, plus 7 figure blocks); mismatches: 27（M1 緩加速 04-05~04-08／ACC Time Rate 列已依 2026-11-23 修正清單 R4 移除）

Page numbers are PDF pages (zh / en). All rows confirmed with pdftotext on both PDFs; none is a cleaning error. Revisions differ (zh UM-01-S0577, en UM-01-S0605), so no side is judged. "absent" means the item prints nothing in that edition.

| item | zh page | zh value | en page | en value | note |
|---|---|---|---|---|---|
| Tb2 transmission wait time | 3 | about 3 ~ 5 ms | 3 | about 3 ~ 3ms | en upper bound is printed as 3 |
| Tb3 broadcast interval | 3 | C3.5 + 10 ms or more | 3 | C3.5 + 5ms | |
| FC 03h max registers per query | 4 | up to 32 | 4 | 1 to 16 | |
| FC 10h max registers per query | 4 | up to 32 | 4 | 1 to 16 | |
| 2.3.1 read: max registers (prose) | 7 | up to 32 consecutive (16 x 32 bits) | 7 | up to 16 successive (16x16bits) | |
| 2.3.1 read example: start address, query | 7 | 0300h (addr bytes 03h 00h) | 7 | 0308h (addr bytes 03h 08h) | response value addresses likewise: zh 0300h/0301h, en 0308h/0309h |
| 2.3.1 read example: CRC (query) | 7 | C4h (lower), 4Fh (upper) | 7 | 45h (lower), 8Dh (upper) | response CRC 7Fh/70h same in both |
| 2.3.2 write example: RAM address | 8 | 3F00h | 8 | 3F08h | |
| 2.3.2 write example: CRC (query and response) | 8 | 85h / 93h | 8 | 04h / 51h | |
| 2.3.3 write-multiple: max registers (prose) | 9 | up to 32 addresses | 9 | up to 16 successive registers | |
| 2.3.3 write-multiple example: start address | 9 | 3F00h to 3F03h | 9 | 3F08h to 3F0Bh | |
| 2.3.3 write-multiple example: CRC (query) | 9 | 6Ch / 0Ah | 9 | 8Dh / D5h | |
| 2.3.3 write-multiple example: CRC (response) | 10 | CDh / EDh | 10 | 4Ch / 2Fh | |
| 3.3.2 state 9 SLIGHT-POS-KEEPING: parameter | 15 | 01-15/01-31 | 15 | 01-15/01-13 | en prints 01-13 for the M2 parameter |
| 04-13~04-16 M1 slow-decel: range | 21 | absent (only "1 = disabled") | 21 | 1 ~ 15000 (1ms) | the other three rate rows print 1 ~ 15000 in both editions |
| 01-12 / 01-28 source option 0 | 22 | A0X/A1X | 22 | A1X/A2X | |
| 02-01 Max speed: range | 23 | absent | 23 | 100 ~ 10,000 r/min | |
| 02-02 Min speed: range | 23 | absent | 23 | encoder 1 ~ 10,000; hall 60 ~ 10,000 r/min | |
| 02-18 Rated output %: range | 24 | absent (default 1000 only) | 24 | 500 ~ 1000 (0.1%), default 1000 | |
| 05-01 Reserved: default, eff., mode | 24 | - / - / - | 24 | 2 / C / S/D/P | |
| 06-17~06-22 output function example | 27 | "102 is ALM-OUT of axis 1"; +0 or +100 = axis 1, +200 = axis 2 | 27 | "202 is ALM-OUT for M2 only"; +100 = M1, +200 = M2 | |
| 4.3.1 speed command data (Multi-drive) | 32 | unsigned int (16 bits), range 0 ~ 4000 r/min | 33 | signed int (16 bits), range -4000 to 4000 r/min | zh p31 table (section 4.3) itself prints -4000 ~ 4000, so zh is internally inconsistent |
| 4.3 command-data table (Multi-drive): extra rows | 31 | absent: acceleration time, deceleration time, torque limit | 32 | 0.1 to 10.0 sec; 0.1 to 10.0 sec; 0 to 200.0 % (plus a speed (position operation) row, -4,000 to 4,000 r/min) | the same three rows exist in section 5.3 of both editions |
| 4.2 C3.5 silent interval, 1.75 ms condition (Multi-drive) | 31 | baud rate over 19200 bps | 32 | baud rate is 19200 bps | section 2 of en says "over 19200 bps" |
| 5.3 Multi-drive lite deceleration time range | 38 | "to 10.0 sec" (lower bound 0.1 not printed) | 40 | 0.1 to 10.0 sec | zh PDF itself omits 0.1 |
| A1 alarm code register, M2 dynamic data | 45 | 0013h | 46 | 0031h | zh 0013h matches the M2 alarm row in section 3.3.1 of both editions |
| A1 alarm code register, monitor-data column | 45 | absent (only 0003h / 0013h listed) | 46 | M1 4601h, M2 4A01h | |

### dev-um zh/en
Tables compared: 34; mismatches: 13（M1 緩加速 04-05~04-08／ACC Time Rate 列已依 2026-11-23 修正清單 R5 移除）

Editions differ in revision (zh UM-01-S0700 Rev 1.0, en UM-01-S0631 Rev 1.1); every row below was checked in both PDFs with pdftotext -layout and both print it this way (no cleaning errors found).

| item | zh page | zh value | en page | en value | note |
|---|---|---|---|---|---|
| 2.1 package contents, CN7 I/O connector quantity | 3 | 2個 (2 units) | 3 | 1 unit | |
| 3.3.4 CN4 applicable shunt resistor, min power rating (48V 400W) | 9 | 60W | 8 | 100W | 48V 800W is 200W in both. 操作員 2026-11-23 判定以新版規格書 DEV-SS p2（5 ohm 以上、至少 60w、依慣量而定）為準（R3）；兩邊照印，註記改為 [依新版規格書 p2：…] |
| 3.3.4 CN4 pin R+ / R- resistor spec | 9 | > 5 ohm, 50W | 8 | > 5 ohm, 40W | wiring diagram (3.4) says 50 ~ 100W in both. 以新版規格書 DEV-SS p2 為準（R3），註記同上 |
| 4.1 motor state number for SLIGHT-POSKEEPING | 17 | state 8 (state 9 = STO) | 16 | state 9 (no state 8 row; no STO row in the table) | en 3.5.2 still calls STO "state 9" |
| 4.1 parameter that selects slight position keeping (set to 2) | 17 | 01-15/01-31 | 16 | 01-15/01-13 | |
| 4.2 advanced op data, M1/M2 deceleration-rate rows, range column | 18 | only "設為1時無效" (no 1 ~ 15000) | 17 | 1 ~ 15000 (1ms), 1 = not in use | zh ACC-rate rows do print 1 ~ 15000 |
| 4.3.1 01-12/01-28 Duty/Speed OP mode, Mode column | 18 | D/P | 18 | S/D | |
| 4.3.1 01-12/01-28 option list | 18 | 0 = A0X/A1X; options 5, 6 listed | 18 | 0 = A1X/A2X; options 0-4 only | en 4.4.2 / 4.5.2 tables still describe OP modes 5 and 6 |
| 4.5.1 duty limit parameter IDs (EEP 0206h / 0207h) | 22 | 02-07 Duty上限, 02-08 Duty下限 | 23 | 02-01 Max duty, 02-02 Min duty | en collides with 02-01/02-02 max/min speed; en own graphs use ID 02-07/02-08 |
| 4.4.2 D0/D1 table, 03-19 M2 speed item name | 20 | M2 轉速 No.2 | 20 | M2 Speed No.3 | en typo of item number; EEP 0312h/3F12h and ID 03-19 identical |
| 3.5.1 06-01~06-08 function 0 and PWM input pin lists | 12 | NC (X0, X1, XH1, XH3); PWM 輸入 (XH0, XH2) | 11 | NC (X0, X1); PWM-IN (XH0~XH3) | |
| 3.6.1 06-17~06-22 example value | 14 | EX: 102 = ALM-OUT of axis 1 | 14 | Ex: 202 = ALM-OUT for M2 | example only, same rule in both |
| 3.2 mounting dimension (bend point) | 7 | 16.4 | 6 | 16.35 | likely rounding; other dimensions printed in both match (zh also prints 10.6, 88.5, 18.9, 10.2 Max. that en does not) |

### m1-um zh/en
Tables compared: 38; mismatches: 2

| item | zh page | zh value | en page | en value | note |
|---|---|---|---|---|---|
| 05-10 Overvoltage protection point (0509h/4109h), setting range | 4 | 1500～6300 (0.01V); default 6300 | 4 | 1,500–63,000 (0.01V); default "63 00" (= 6300) | Both PDFs print it this way (not a cleaning error). Default is the same; only the upper end of the range differs (6300 vs 63,000). Unit 0.01V in both. |
| 05-11 Overvoltage recovery point (050Ah/410Ah), setting range | 4 | 1500～6000 (0.01V); default 6000 | 4 | 1,500–60,000 (0.01V); default "60 00" (= 6000) | Both PDFs print it this way (not a cleaning error). Default is the same; only the upper end of the range differs (6000 vs 60,000). |

Other differences seen and not counted: digit-grouping or spacing in the en text ("4 188", "63 00", "7 08", "8 5", "1 00", "6 5535", "3 00"); document numbers and revision dates; a page shift on some tables (zh p15 = en p16 and so on). A full per-page comparison of the PDF text found no other hex-address or number mismatches. En PDF p12 lacks the leading "2500 pulses" in the SPD-OUT example, which is a wording gap, not a value difference.

### ev-ss zh/en
Tables compared: 30; mismatches: 14（CN4 pin 2/3 列已依 2026-11-23 修正清單第 24 條移除）

Editions differ in revision (zh 6.4 / SS-01-S0264, en 5.3 / SS-01-S0265, en adds 12 VDC variant); all rows below confirmed in both PDFs via pdftotext -layout. No cleaning errors found.

| item | zh page | zh value | en page | en value | note |
|---|---|---|---|---|---|
| Product line: EVDR-K045CQ rating | 1 | 24 VDC, 350 W | 1 | 12 VDC, 200 W (K045CQE is 24 VDC, 350 W) | en adds a 12 V standard model; model code K: zh "24VDC", en "24VDC / 12VDC" (p2) |
| Product line: recommended motors | 1 | K045CQ and K045CQE each: EVM5K150, K200, K350; N045CQ and N045CQE each: EVM5N350, N500, N750 | 1 | K045CQ: K150, K200; K045CQE: K350; N045CQ: N350, N500; N045CQE/EVER: N750 | pairing differs per model |
| Spec table: 12 V column | 2 | none (only 24 V: 350 W, over 38, under 18 VDC; 48 V: 750 W, 62, 30) | 2 | extra 12 V column: 200 W, 12 VDC, over-voltage 38, under-voltage 8 VDC | 24 V and 48 V columns agree |
| Internal bus capacitance (uF) | 2 | not listed | 2 | 24/12 V: 7500 (4500 D.02); 48 V: 4000 (3000 D.02) | row exists only in en |
| RS-485 supported baud rates | 3 | 19200, 38400, 57600, 115200 bps | 3 | 9600, 19200, 38400, 57600, 115200 bps | zh SW2 table (p5) itself lists 9600 |
| RS-485 connectable units | 3 | max 14 (Multi-drive protocol max 4) | 3 | 14 units max | zh adds the 4-unit Multi-drive limit |
| Speed set by XH pulse / PWM | 2 | pulse 100 ~ 2kHz; PWM 100 ~ 500Hz, 1~99% duty | 3 | pulse 50 ~ 2kHz; PWM 50 ~ 500Hz, 1~99% duty | en high-speed-input row (p3) says 100 ~ 2kHz / 100 ~ 500Hz, so en disagrees with itself |
| Default speed command source | 9 | external analog A1 (default); p2 table also brackets external pot/DC as default | 13 | table marks "Internal Potentiometer VR (Default)", 02-03 = 0; External Analog A1 = 4 | en p4 note *3 says VR default applies only before C.2 |
| Power cycle wait to reset alarm | 10 | at least 30 s or until PWR LED off | 15 | at least 1 min or until PWR LED off | |
| Alarm code 6 (drive overheat) blink count | 10 | blink 6 times | 15 | "Blink 4 times" (same as code 4) | en likely typo, both PDFs print as stated |
| Alarm code 1 (over current) description | 10 | no 5 s figure | 15 | adds: load over rated for more than 5 sec | zh gives 5 s only under code 2 (both give 5 s for code 2) |
| DIR-OUT (no. 12) polarity | 8 | ON = motor CW, OFF = CCW | 13 | OFF in CW, ON in CCW | reversed |
| Position mode speed setting range | 2 | no range given (speed limit by 8-step digital setting only; 10 ~ 3500 r/min is the encoder model's speed range) | 4 | 2 ~ 3500 r/min | |
| Digital input X1~X4 ON voltage with external supply | 3 | not stated (only high-speed input: < 2VDC) | 2 | ON voltage < 2VDC for both 24 V and 48 V | zh states it only for XH |

### bvp-ss zh/en
Tables compared: 20; mismatches: 3

| item | zh page | zh value | en page | en value | note |
|---|---|---|---|---|---|
| Analog input A1X/A2X voltage range, connection diagram | 4 | 0-5V and 0 - 10 V (A1X, A2X) | 4 | 0-5V only (A1X, A2X); no 0-10 V | Both PDFs print it this way. The en text on p2 still says "0 to 5 VDC or 0 to 10 VDC", the same as zh p1/p2. |
| Alarm 7 / 8 / 10 / 12 / 13 descriptions (alarm table) | 6 | 7 起動失敗: UVW 連接不良; 8 EEP 資料錯誤: EEP 內部資料錯誤; 10 馬達過溫: 馬達溫度過高; 12 過速度: 轉速超過設定上限; 13 Encoder 錯誤: Encoder 未連接 / 位置 Overflow | 6 | 7 startup failed: "Error in EEPROM data"; 8 EEP data error: "motor temperature too high, or parameter 01-06 incorrect"; 10 Motor overheat: "speed over parameter 05-03"; 12 Over-speed: "Encoder not connected / overflow"; 13 Encoder error: "Error in EEPROM data" | Not a cleaning error: the en PDF text layer prints these descriptions shifted one row from alarm 7 to 13, against the code/name column. The zh PDF has each description on its own row. Parameter numbers 01-06 and 05-03 appear only in en. The cleaned en file is faithful to its PDF and adds [待確認] flags. |

Checked and equal (zh vs en): voltage 12-70 VDC, regen 73 VDC / 2A, over-voltage 80 VDC, under-voltage 8 VDC, 95 Arms / 190 A, temperatures, dimensions (240.5/140.5/71, 226, 116, 180.6, 5-M5, 4-phi5), X1-X4/DIO1 external 15-60 V, 0.5 VDC, STO 5-30 V, Y outputs 5 VDC 3 mA / 5-60 V 25 mA, POUT1 2A / POUT2 3A, RS232/RS485 115200, CAN 1 Mps, LED 30 ms / 80 ms, CN1-CN4 pin tables and pitches (2.50 / 3.0 mm), 12V 20 mA, fuses 35A/50A/0.2A, 30 s power cycle, alarm codes 1-22 and 5 s. Present in only one edition, not a mismatch: CTRL+ "12 to 70VDC" (en p3) and the 0.5 s ALM-RST timing (en p6).

## 4. 2026-11-22 新版手冊更新（Corpus-Update-1）

依 `docs/briefs/2026-11-22/corpus_update.md` 以 `驅動器手冊2/` 新版 PDF 重建語料。紀錄見 `UPDATE-2026-11-22.md`。

- 新版已修正、已從上表與原文刪除的項目：LC1-SS 工作溫度（p1 -20 vs p5 0）、J6 pin 3/4（表格與接線圖）、Y0/Y1 外部供電電流 15 vs 25 mA；CiA402 p9 狀態字 rtso 位置、p54/p55 章節號（新版目次印 11）；CANopen-ZH p108 rtso 位置、p143/p144 Target slope；DEV-COM-ZH p11/p15 SLIGHT-POS-KEEPING 代碼、p17 4A61h、p18 411h、p18 4A616h、p20 04-01~04-04 範圍、p20 03-25~03-28 名稱；BVP-SS p1 外部供電 24VDC（中英）。
- 改寫：LC1-COM p14 04-01~04-04（新版 EEP 已改為 0403h，RAM 仍印至 4004h）→ 2026-11-23 依修正清單第 26 條修正為 4003h。
- 新增註記：DEV-COM-ZH p20/p21 減速時間與緩加速時間位址重複（兩種讀法並列，待工程部確認）及 DEV-COM-EN p20 中英版對照（2026-11-23 操作員判定 B，依修正清單 R4 改為修正）；DEV-COM-ZH p15 狀態名 EBRAKE vs 條件說明 BRAKE（2026-11-23 依修正清單第 34 條改為修正）；DEV-COM-ZH p45 附錄標題「保護功能」無 A1 編號；DEV-SS／DEV-UM-ZH／DEV-UM-EN 控制電源 24 vs 20 V（2026-11-23 依修正清單 R1 改為修正）；BVP-SS-ZH p4 接線圖 XH2- pin 8/9；OMJ1E-SS p7 接線圖 IO 與 EtherCAT IN 都標 J6。
- 操作員 2026-11-23 規則（`docs/manual-fixes-2026-11-23.json`，定案 dfd2821 的 18 筆加操作員判定 R1–R4，共 35 筆）已全部套用：修正（正文為正確值，同處 `[原印 X，依 Y 修正]`）：第 4、6、8、20、24、25、26、27、34、37、X1、X2 條與 R1（DEV-UM 主電源／控制電源 24~70VDC）、R2（CANopen-EN 609Ah Acceleration/Deceleration）、R4（DEV-COM M1 減速時間 04-09~04-12＝0408h~040Bh／4008h~400Bh、緩加速時間 04-05~04-08＝0404h~0407h／4004h~4007h，依 M2 編排；操作員判定 B，尚未經工程部確認；zh p20、en p20/p21 改，zh p21 原本正確）；判定（正文照印、註記改寫）：第 3 條 RMS1-CAL、R3 DEV 回生電阻。第 7 條（InhibitTime）已由操作員撤回，canopen-en/zh 照印（DEV/M0X/OMSX 各節照原文，BVP 節 RPDO 0.1us、TPDO 0.1ms 兩處 `[手冊不一致]` 保留）。對應的 §1–§3 列：已修正者刪除（canopen-en p105、p130；canopen-zh p146、p146/p148；bvp-com-en p18 與 §3 04-01~04-04；dev-com-zh p16、p23；ev-ss-en p7、p8 與 §3 CN4 pin 2/3；lc1-com p14；m1-um-zh p16/p20；bvp-ss-en p3 vs p4），判定者改寫（rms1-cal p3 兩列、dev-ss p2/p5 回生電阻、dev-um-en CN4 40W、§3 dev-um 回生電阻兩列）；§3 dev-com M1 緩加速／ACC Time Rate 列刪除（R4）。比對：`python3 corpus_v3/check_manual_fixes.py`。
- 2026-11-23 追加 R5、R6（PM 判定，套法同 R4，`docs/manual-fixes-2026-11-23.json` 共 50 筆）：R5（操作員判定 B 套到 DEV-UM）：DEV-UM-ZH p17 M1 數位減速時間改 04-09~04-12＝0408h~040Bh／4008h~400Bh；DEV-UM-EN p16 M1 DEC Time 同改，p17 M1 ACC Time Rate 改 04-05~04-08＝0404h~0407h／4004h~4007h；DEV-UM-ZH p18 緩加速原本即為 B，正文不動，兩邊 `[中英版不一致]` 註記移除。R6（M1 加速時間 04-01~04-04 結尾位址 0404h／4004h → 0403h／4003h，依新版 DEV-通訊手冊 p20 與 4 個 ID 的規則）：DEV-COM-EN p20、DEV-UM-ZH p17、DEV-UM-EN p16。對應的 §2 dev-um-en「p17」位址重疊列與 §3 dev-um M1 緩加速列刪除。M1-UM-ZH/EN 也印 0400h ~ 0404h／4000h ~ 4004h，不在 R6 範圍，未改。
- 2026-11-23 追加 R7 與 M1-UM 註記（PM 決定 2、3，`docs/manual-fixes-2026-11-23.json` 共 54 筆）：R7（同 R6 規則）：M1-UM-ZH／EN p14 M1 加速時間 04-01~04-04 結尾位址 0404h／4004h → 0403h／4003h（新版 PDF 仍印 0404h／4004h；依同表 03-01~03-04＝0300h~0303h、04-05 起於 0404h）；M1-UM-EN 的 pdftotext 原文層照印未加註，只改表格列。M1-UM-ZH／EN p14 減速時間、p15 緩加速時間同 ID 同位址：值不改，兩列各加 `[手冊不一致]` 並列 (a)(b) 兩種讀法，見 §2；不把 DEV 的判定 B 外推到 M1。verify.py UNCERTAIN 補 `截圖印`、`依新版規格書` 兩種註記，RMS1-CAL、DEV-UM-ZH／EN 因此不再需要的 waiver 已刪，DEV-SS p5-f1 的 C11 waiver 改回不含 R3 註記數字。
