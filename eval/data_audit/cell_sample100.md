# Cell-level audit, 100-row sample (seed 20261216)

Script: eval/data_audit/cell_sample100.py (sampling), cell_sample100_report.py (this file). Rows file: cell_sample100_rows.json. Page images: pg/.

Verdicts are from looking at the 150 dpi page image of the authoritative PDF (驅動器手冊2). Real-source visual check, single reader, no second read.

**Result: 94/100 rows OK, 6 with errors (row error rate 6%, Wilson 95% CI about 2.8-12.5%). Cell level: 11 wrong cells of 432 sampled (2.5%).**

Errors by type: wrong row (split row): dev-um-en:3, dev-um-en:4; shifted column (garbled diagram text): ev-um:11, ev-um:11; merged-cell (not expanded): ev-um:43, m1-um-en:18

Not found in sample: value typo, missing in-row note, missing table title/version. Caveats: sample size small (rare types may be missed); diagram-derived tables (ev-um 3.4, m1-ss 2, afs/bvp/dev connection diagrams) were judged against labels visible in the diagram; ev-um p11 shows many pdftotext-style fragment rows are garbled, so that class is likely larger than 2% in ev-um diagram sections.

| # | doc:page | line | verdict | note | row (truncated) |
|---|---|---|---|---|---|
| 0 | afs-ss-en:3 | 130 | OK | merged 3-col cell expanded correctly | / Speed Control / Speed Setting Method*3 / Select one of the following methods: [ ]: Default<br>- [ External P |
| 1 | afs-ss-en:6 | 356 | OK | [判讀] label for dimension kept | / [判讀] connector protrusion / (17.75) / |
| 2 | afs-ss-en:7 | 530 | OK |  | / VR SPD (Internal Potentiometer) / SPD / Internal speed control potentiometer<br>Clockwise: Increase speed<br |
| 3 | afs-ss-en:9 | 689 | OK |  | / CN7 / 2 / X1 [START/STOP] /  / |
| 4 | afs-ss-en:11 | 823 | OK |  | / CN2 /  / Regenerative Unit / 300Ω 100W / |
| 5 | bvp-com-en:16 | 453 | OK |  | / 461Ah / 27 / Motor Signal / Motor feedback Bit Field, Bit2=S2, Bit1=S1, Bit0=S0 / 0=OFF, 1=ON / |
| 6 | bvp-com-en:42 | 1168 | OK | Example 2 title retained before table | / Data / DATA3 / 0064h / 2 / Output current 1.00A / |
| 7 | bvp-com-en:47 | 1321 | OK | revision-history row exact | / 1.1 / 20230818 / Add torque limit function parameter description. Revise some parameter descriptions. / |
| 8 | bvp-com-zh:39 | 1059 | OK |  | / 從站位址 / ID / 00h / 1 / Modbus Slave ID 固定為 0，FC 41h 必需使用廣播模式。 / |
| 9 | bvp-com-zh:44 | 1212 | OK | CRC row, merged label sits in col 2 | /  / CRC (下位) / 87h / CRC-16 的計算結果 / |
| 10 | bvp-ss-en:4 | 216 | OK |  | / CN4 / 18 / PO-PWR / Relaycontrol / |
| 11 | bvp-ss-en:4 | 236 | OK |  | / CN4 / 7 / Differential +(5V) / / |
| 12 | bvp-ss-en:6 | 325 | OK |  | / 21 / Communication error / The parameter setup value exceeds its limit, or the communication command was not |
| 13 | bvp-ss-zh:3 | 115 | OK |  | / 4 / A+ / 編碼器信號 A+ / |
| 14 | bvp-ss-zh:4 | 280 | OK |  | / 5 / 差動- / |
| 15 | canopen-en:33 | 1080 | OK |  | / 81h / Reset node / Application Reset (equivalent to reboot) / |
| 16 | canopen-en:36 | 1186 | OK |  | / 3001h to 3009h / ARRAY / RW / DexmartParameter EEP / |
| 17 | canopen-en:43 | 1355 | OK |  | / 1A02h / TPDO3 Mapping / 06h / Read/Write / unsigned32 / 00000000h /  / |
| 18 | canopen-en:50 | 1604 | OK | merged 2-col header expanded; 2-3,4-5,6-7 spans right | / 181h (180h+ID) / 0 / 8 / M1: Motor State / M1: Alarm Code / M1: Current Speed / M1: Current Speed / M1: Curr |
| 19 | canopen-en:55 | 1767 | OK |  | / 1009h / Manufacturer hardware version / 00h / Read Only / String / "1", "2", "3" / "1" = ARev, "2" = BRev, A |
| 20 | canopen-en:59 | 1825 | OK | Index/Description carried from prior page (blank on PDF p59 top) - correct | / 3001h / ParameterEEP: 01-XX / 01h ~ 20h / Read/Write / unsigned16 / XXXXh / Sub-Index 01h MappingParameter01 |
| 21 | canopen-en:70 | 2133 | OK |  | / 1603h / RPDO4 Mapping / 02h / Read/Write / unsigned32 / 305B0210h / Index = 305Bh, Sub-Index = 02h, Size = 1 |
| 22 | canopen-en:75 | 2276 | OK |  | / 1001h / Error register / 00h / Read Only / unsigned 8 / 00h / ErrorRegister = error_reg_m0 / |
| 23 | canopen-en:92 | 2669 | OK |  | / 1601h / RPDO2 Mapping / 03h / Read/Write / unsigned32 / 00000000h /  / |
| 24 | canopen-en:94 | 2746 | OK |  | / 1600h / RPDO1 Mapping / 06h / Read/Write / unsigned32 / 00000000h /  / |
| 25 | canopen-en:101 | 2982 | OK | Index 1A03h carried from p100 - verified in PDF text | / 1A03h / TPDO4 Mapping / 03h / Read/Write / unsigned32 / 00000000h /  / |
| 26 | canopen-en:114 | 3533 | OK |  | / 12 / Set-point acknowledge / 0：etc newSettingclick<br>1：positiveAt Settingclick / |
| 27 | canopen-zh:27 | 667 | OK |  | / RPDO :<br>1600h : RPDO1<br>1601h : RPDO2<br>…<br>17FFh : RPDO512<br>1A00h : TPDO1<br>1A01h : TPDO2<br>…<br>1 |
| 28 | canopen-zh:62 | 1645 | OK |  | / 3007h / 參數 EEP: 07-XX / 01h ~ 20h / Read/Write / unsigned16 / XXXXh / Sub-Index 01h 對應參數 07-01 ( Modbus Addr |
| 29 | canopen-zh:84 | 2186 | OK |  | / 1600h / RPDO1 Mapping / 01h / Read/Write / unsigned32 / 305B0108h / Index = 305Bh, Sub-Index = 01h, Size = 8 |
| 30 | canopen-zh:97 | 2555 | OK |  | / 1A00h / TPDO1 Mapping / 08h / Read/Write / unsigned32 / 00000000h /  / |
| 31 | cia402:6 | 61 | OK |  | / 7 / 收到 Quick stop 或 Disable voltage 命令 / 無 / |
| 32 | cia402:51 | 1237 | OK |  | / 12 / Drive follows command value / 0：驅動器不跟隨命令值<br>Target torque 被忽略<br>1：驅動器跟隨命令值<br>Target torque 用作扭矩控制輸入  |
| 33 | dev-com-en:9 | 297 | OK |  | / Function Code / Function Code / 10h / Writing to holding registers / |
| 34 | dev-com-en:18 | 531 | OK | printed addr 4612h kept with suspect flag | / 4612h[手冊疑似錯誤：PDF suspect monitor register address] / 19 / M2 Hall count / The count for hall signal edge cha |
| 35 | dev-com-en:34 | 987 | OK |  | / Data / CMD4 / - / 1 / The same rules as above.<br>If the Sub ID number is 1 then the message after DATA1 low |
| 36 | dev-com-en:36 | 1056 | OK |  | / Data / Sub ID2 / 02h / Address of the second slave = 2 / |
| 37 | dev-com-en:37 | 1121 | OK | Slave 1 response table (title in text before) | / Slave ID /  / 01h / Slave address = 1 / |
| 38 | dev-com-en:45 | 1472 | OK |  | / Data / Echo-BITF1 (upper) / 00h / 0000 0000 0100b<br>Return motor speed. / |
| 39 | dev-com-zh:9 | 253 | OK |  | / M1 數位轉速 No.1 (上位) / 3Fh / 02h / 600 / |
| 40 | dev-com-zh:12 | 342 | OK |  | / 0005h / 06 / 0 to 2 / M1 指令轉速 / 設定的軸 1 目標轉速 / 0 ~ 65535 r/min / |
| 41 | dev-com-zh:23 | 625 | OK |  | / 02-12 / 調整信號閥值對應轉速 / 020Bh / 3E0Bh / 外部調整信號閥值對應轉速(單位 r/min) / 85 / C / S/D / |
| 42 | dev-com-zh:40 | 1182 | OK |  | / ALM-RST / 08h / 8 / 異常(報警)解除 / 參數 01-10 / 01-26 設定不是 0 / 0 / |
| 43 | dev-com-zh:43 | 1277 | OK |  | / 從站位址 (ID) / 02h / 從站驅動器 ID 2 / |
| 44 | dev-ss:3 | 183 | OK | CN8 table; trailing note cell kept | /1/RS232_RX/驅動器 RS232 RX/對應連接器: 選配/ |
| 45 | dev-ss:4 | 235 | OK | same values in D-and-later and C-and-earlier tables | /1/2/0/0/ |
| 46 | dev-um-en:3 | 66 | OK |  | / ④ / Max Output Current / 050 : 50A /  / |
| 47 | dev-um-en:3 | 68 | wrong row (split row) | PDF p3 product code row 6 (glyph circled-6 'Feature / E: Encoder'); corpus splits it into a stray '/ / ○ / / /' row plus '/ 6 / Feature /...' row | /  / ○ /  /  / |
| 48 | dev-um-en:4 | 100 | wrong row (split row) | 05-10 Over voltage continues on p4; corpus keeps tail of Description as its own row with Def/Eff/Mode blank (8500, C, S/D/P live in p3 row) and repeats ID/regs not printed on p4 | / 05-10 / Over voltage / 0509h / 4109h / over voltage recover).<br>1500 ~ 9000 (0.01V) /  /  /  / |
| 49 | dev-um-en:4 | 102 | OK |  | / 07-02<br>07-18 / [PID parameter]<br>M1 Control Constant Kp<br>M2 Control Constant Kp / 0701h / 4301h / Value |
| 50 | dev-um-en:5 | 126 | OK |  | / Protective earth terminals / NA / Connect to protective earth of the system. / |
| 51 | dev-um-en:20 | 835 | OK | merged Accel/Decel/Torque cell expanded in all rows | / 1 / By operation data RAM register. / By operation data RAM register (data No. can be selected depending on  |
| 52 | dev-um-zh:11 | 433 | OK |  | / CN1 MBRAKE（右） / 1 / MB+、EM BRAKE 1 /  / |
| 53 | dev-um-zh:11 | 482 | OK | diagram-derived; '+5VDC' attribution plausible | / CN7 高速輸出 / 10 / YH0 / +5VDC、R2 / |
| 54 | dev-um-zh:18 | 737 | OK | manual-discrepancy flags kept, printed D/P matches | / 01-12 / M1 Duty /速度OP 模式 / 010Bh / 3D0Bh / Duty和速度運行模式（命令來源選擇）。<br>0 ：A0X/A1X（類比輸入）<br>1 ：數位（參數控制）<br>2 ：XH0 |
| 55 | ev-com-en:12 | 375 | OK | header reconstructed from p11 (PDF p12 header cells blank) | / 0008h / 09 / 0 / Direct digital input status / Each digit as a digital input state.<br>Unit=X1, ten=X2, hund |
| 56 | ev-com-en:28 | 781 | OK |  | / Command 2 / 0Ah / JG command for the second slave. / |
| 57 | ev-com-en:32 | 951 | OK |  | /  / Echo-BITF4 / - / 2 / The same rules as above. / |
| 58 | ev-com-en:38 | 1137 | OK |  | / 2 / 0 / VR / Digital indexing / Digital indexing / A2 / |
| 59 | ev-ss-en:5 | 220 | OK | [判讀] label | / [判讀] overall width / 176.50 / |
| 60 | ev-ss-en:5 | 228 | OK | value (6.00) matches | /  / (6.00) / |
| 61 | ev-ss-en:12 | 618 | OK |  | / 6 / STOP-MODE / Set how the motor stops:<br>The motor stops instantaneously when STOP-MODE input is ON.<br>T |
| 62 | ev-ss-en:12 | 620 | OK |  | / 8 / ALM-RST / Resets the alarm:<br>Turn the ALM-RST input OFF for more than 0.5 sec then turn it to ON for m |
| 63 | ev-ss-zh:7 | 495 | OK | diagram label row (main-circuit label), harmless | / — / — / 驅動器 / — / |
| 64 | ev-ss-zh:7 | 519 | OK |  | / CN5 / 2 / X2 [CCW/CW] / — / |
| 65 | ev-um:8 | 316 | OK |  | / Ø / 12 max. / |
| 66 | ev-um:11 | 733 | shifted column (garbled diagram text) | diagram label fragments fused into one row ('外部 20.0kΩ 14 80 mA max' = ext label + resistor + pin 14 + rating from different components) | / 外部 20.0kΩ 14 80 mA max / / |
| 67 | ev-um:11 | 809 | shifted column (garbled diagram text) | 'A1 A1 9' fuses A1 label, A1 pin and Y1+ pin 9 from the diagram | / A1 A1 9 / / |
| 68 | ev-um:31 | 2367 | OK |  | /CMA/16 (10h)/116/連續絕對位置移動 (位置模式)<br>移動到設定的位置。<br>加/減速時間與轉速由運轉資料設定。/驅動器使能(SVON)<br>非 IMR 時/位置(上位)/位置(下位)/ |
| 69 | ev-um:43 | 3321 | merged-cell (not expanded) | 說明 of 寄存器位址(上位/下位) is one merged cell 'NET-IN... / 數位轉速 No.0 的 RAM 的寄存器位址'; lower-address row left blank | /資料/寄存器位址(下位)/08h// |
| 70 | ev-um:57 | 3899 | OK | diagram label; colour table (U紅 V白 W黑) is a different row | / CN1 / W / |
| 71 | lc1-com:27 | 892 | OK |  | / / 從站位址 (ID) / 02h / 從站驅動器 ID 2 / |
| 72 | lc1-com:27 | 893 | OK |  | / / 功能碼 (FC) / 42h / 從站正常應答。 / |
| 73 | lc1-com:34 | 1160 | OK |  | / 5 / Read Data2 (下位) / Data / 第二台驅動器的第 3 筆資料 / |
| 74 | lc1-ss:1 | 32 | OK |  | / 工作溫度 / 0 ~ 40 ℃ / |
| 75 | lc1-ss:2 | 73 | OK |  | / W / 馬達 W 相 / |
| 76 | m1-ss:1 | 57 | OK |  | / 通訊功能 / EtherCat : 100Mps,Cia402 [手冊疑似錯誤：寫法異常] / |
| 77 | m1-ss:3 | 150 | OK |  | / 2 / X1 / 數位輸入 X1 [CCW/CW] / |
| 78 | m1-ss:4 | 232 | OK |  | / M / / W / / |
| 79 | m1-um-en:6 | 203 | OK |  | / 21 / GND / Signal ground / 22 / GND / Signal ground / |
| 80 | m1-um-en:14 | 496 | OK | printed 0400h~0404h corrected to 0403h with original quoted in note | / 04-01 ~ 04-04 / M1 Digital Acceleration Time No. 0 ~ M1 Digital Acceleration Time No. 3 / 0400h ~ 0403h[原印 0 |
| 81 | m1-um-en:18 | 653 | merged-cell (not expanded) | 'Command speed: See the image below.' is one cell spanning throttle types 2-4; rows 3,4 left blank | / 3 (Wig-wag reverse) / V in < V_neutral : CW<br>V in > V_neutral : CCW /  / |
| 82 | m1-um-zh:6 | 188 | OK |  | / 4 / GND / 信號電源GND / |
| 83 | m1-um-zh:12 | 434 | OK |  | / 06-30 / 速度範圍 (VA) / 061Dh / 421Dh / 馬達當前轉速與命令轉速差小於此設定時，VA-OUT 輸出為ON。0 ~ 1,000 r/min。 / 100 / C / S/D/P / |
| 84 | m1-um-zh:24 | 984 | OK |  | / 閃爍22次 / 22 / 參數設定錯誤 / 參數設定值錯誤。 / |
| 85 | omj1e-ss:5 | 113 | OK |  | / 1 / GND / |
| 86 | omj1e-ss:7 | 155 | OK |  | / 2 / VBAT+ / |
| 87 | omj1e-ss:7 | 207 | OK |  | / J5 / 3 / TX / UART RX / |
| 88 | oms1-ss:3 | 56 | OK |  | / IO connectors / IO connectors / BM08B-GHS-TBT(LF)(SN) / |
| 89 | oms1-ss:5 | 135 | OK |  | / 2 / RXD (connect to host TXD) / |
| 90 | oms2-ss:2 | 42 | OK |  | / EtherCAT<br>(EtherCAT model only) / EtherCAT: CiA402<br>CSP, PP, PV, CST, PT, HM / |
| 91 | oms2-ss:5 | 111 | OK |  | / 4 / ENC2-B-OUT / |
| 92 | omx-mit:5 | 44 | OK |  | / Kp / 0 / 500 / 12 / |
| 93 | omx-mit:5 | 45 | OK |  | / Kd / 0 / 5 / 12 / |
| 94 | rms1-cal:3 | 79 | OK |  | / 校正目標 / 可以選擇:<br>馬達驅動 Encoder<br>輔助 Encoder / 依需求設定<br>廠內測試兩個 Encoder 都需要校正 / |
| 95 | rms1-cal:4 | 162 | OK |  | / 馬達驅動 Enc Master / 馬達驅動 Encoder 磁場狀態 /  / |
| 96 | rms1-cal:5 | 237 | OK |  | / 細調運轉 Duty / 單位: 0.1% / 預設值 = 500 (50.0%) / |
| 97 | rms1-ss-en:3 | 53 | OK |  | / Storage Environment / Altitude / < 3000 m / |
| 98 | rms1-ss-en:4 | 91 | OK |  | / / 79° / |
| 99 | rms1-ss-en:6 | 191 | OK |  | / 6 / RS422_A / |
