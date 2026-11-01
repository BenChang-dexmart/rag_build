<!-- page 1 -->
SS-01-S0595
BVP 系列直流無刷馬達驅動器 產品規格書 Model: BVP
Revision: 1.6
Release Date: 17 July 2025
創盟電子工業股份有限公司 新北市中和區板南路 492 號 3 樓之 5
電話: +886-2-2225-9655 傳真: +886-2-2225-9656 網址: https://www.dexmart.com.tw

## 特點

- 寬電壓使用範圍 (12 ~ 70 VDC)
- 最大 190A 輸出
- 電磁抱閘控制
- RS485 / CAN 控制 (支援多台並聯控制協議)
- 可運轉中切換位置與速度控制 (編碼器機種)
- 可調 I/O 功能與運轉參數

## 產品型號看法

| ① | 產品別 | BVP : BVP 系列直流無刷馬達驅動器 |
|---|---|---|
| ② | 通訊控制 | C : RS485/CAN BUS |
| ③ | 電源電壓 | F : 12 ~ 70VDC |
| ④ | 最大電流 | 190 : 190A |
| ⑤ | 保留碼 | - |
| ⑥ | 機種 | E :標準機種(EncodeR) |

## 電源規格

| 型號 | BVPC-F190CE |
|---|---|
| 動力電源 | 12VDC ~ 70VDC |
| 過壓放電 | 73VDC (可調整)，2Amax[手冊不一致：同類電流值表述不一致]，外接回生電阻依系統電源與慣量而定。 |
| 過壓報警電壓 | 80 VDC |
| 低壓報警電壓 | 8 VDC |
| 最大連續輸出電流 | 95 Arms |
| 峰值電流 | 190 A |
| 冷卻方式 | 自然冷卻 |
| 工作溫度 | -20 ~ 45 ℃ |
| 保存溫度 | -20 ~ 70 ℃ |
| 尺寸 (mm) | (240.5) * (140.5) * (71) |

## 輸入輸出

| 型號 | BVPC-F190CE |
|---|---|
| 數位輸入規格 | 4 組電晶體輸入(X1 ~ X4)，SOURCE/SINK 邏輯(內部 pull-up 5V)可設定。<br>1 組電晶體輸入/輸出(DIO1)， SOURCE/SINK 邏輯(輸入輸出擇一使用，內部 pull-up 5V 設定與 X1~X4 共用)。<br>1 組電晶體輸入 SINK 邏輯。<br>內部電源動作: 5VDC \|外部電源 15 ~ 60VDC<br>低電平/高電平有效可設定(低電平電壓 0.5 VDC 以下) |
| 數位輸入規格 | 2 組差動數位輸入 (XH1+/-, XH2+/-)，XH2 與 Y3 擇一使用<br>5V 差動信號 / 5V SINK 邏輯 / 外部 15 ~ 30VDC 25mA (需外接電阻 2.4K)[中英版不一致：zh p1 = 外部 15 ~ 30VDC 25mA (需外接電阻 2.4K)；en p1 = External 24VDC (external resistor 2.4K required); no voltage range or 25mA]<br>低電平/高電平有效可設定 |
| 輸入功能 | 可依需要定義功能如下: S/S(FWD)、DIR(REV)、FREE、STOP-MODE、EBRAKE/ALM-RST、ALM-RST、D0、D1、EBRAKE/RUN、SERVO-ON、E-FWD、E-REV、STOP、EXT-ERROR、CW-LIMIT、CCW-LIMIT |
| STO | STO1, STO2, 5 ~ 30VDC PNP 輸入<br>(STO 皆需給電才能運轉馬達)。 |
| 輸出規格 | 3 組數位輸出 SINK 邏輯 (Y1, Y2, Y3)，XH2 與 Y3 擇一使用<br>內部電源 5VDC 3mA \| 外部電源: 5 ~ 60VDC 25mA (導通電壓 < 0.5 VDC) |
| 抱閘/斷路器控制輸出 | 1 組 2A (主電源電壓 PWM 調適)對 GND 開關 (POUT1)<br>1 組 3A (主電源電壓 PWM 調適) 對 GND 開關 (POUT2) |
| 輸出功能 | 可依需要定義功能如下: SPD-OUT、ALM-OUT、BUSY-OUT、VA-OUT、EN-OUT、ALM-PULSE、BUSY-ALM-PULSE、RUN-OUT、DIR-OUT、VA-OUT2、VA-EN-OUT、BATT-GAUGE1、BATT-GAUGE2、RGN-OUT |
| 類比輸入 | 2 組 0 ~ 5 VDC 或 0 ~ 10VDC (A1X, A2X) |
| RS232 | 115200 bps, 可連接 PC 調試軟件或控制 |

<!-- page 2 -->
| 型號 | BVPC-F190CE |
|---|---|
| RS485 | RS485: 115200 bps, Modbus RTU/ASCII, 可做位置控制 (Multi-drive / Multi-drive Lite) |
| CAN BUS | CAN BUS: 1Mps, CANopen, 可做位置控制 |
| 脈波差動輸入 | 功能保留 |
| 保護功能 | 過電流保護、過負載保護、過電壓保護、低電壓保護、驅動器過溫保護、<br>馬達信號錯誤保護、馬達過速度保護、EEP 資料錯誤保護、通訊錯誤保護 |
| 運轉功能 | 開環控制、轉速控制、位置控制、轉矩限制、簡易位置保持(霍爾機種)<br>過壓放電功能(電阻外接於 POUT2，3Amax)[手冊不一致：同類電流值表述不一致] |
| 馬達反饋信號 | 多線/簡線式增量差分編碼器(解析度可設定)、霍爾信號 |

## 介面

[ DC主電源輸入端子 ]

<!-- fig doc_id=bvp-ss-zh page=2 id=p2-f1 kind=other -->
[圖] 介面
[ 馬達動力輸出端子 ]
PWR LED
STA LED
CN1 [ 馬達回授訊號 ]
CN2 [通訊連接器]
CN4 [ IO與控制電源連接器 ]
CN3 [外部類比輸入連接器]
B-
B+
U
V
W
<!-- /fig -->

LED

| 功能 | 說明 |
|---|---|
| PWR-LED (綠) | 恆亮: 驅動器有電源，無異常保護<br>熄滅: 無電源輸入<br>急速閃爍(30ms): STO OFF (STO 未給電)*1<br>高速閃爍(80ms): 待機中 (驅動器為 WAIT 狀態)<br>慢速閃爍: 保護作動，有 Alarm 發生。閃爍的次數依保護功能而定。可透過計算 PWR LED 的閃爍次數，確認 Alarm 的種類 |
| STA-LED (橙) | 恆亮: RS-485/CANBUS 通訊狀況正常<br>閃爍: RS-485/CANBUS 通訊有訊號，但訊號無法辨識. (通訊速度, 協定等設定問題)<br>熄滅: RS-485/CANBUS 通訊無訊號 (未連接) |

NOTE
*1. 當 PWR-LED 出現急速閃爍的狀況，應注意 CN3 訊號線是否接上，STO 是否給電

DC 主電源輸入端子 (B+ B-)

| Pin | 說明 |
|---|---|
| B+ | 驅動器主電源輸入 |
| B- | 主電源地 |

馬達動力輸出端子 (U, V, W)

| Pin | 說明 |
|---|---|
| U | 馬達 U 相 |
| V | 馬達 V 相 |
| W | 馬達 W 相 |

<!-- page 3 -->
CN1 馬達回授信號連接器

| Pin | 功能 | 說明 |
|---|---|---|
| 1 | 5V | 回授信號 5V 電源 |
| 2 | GND | 回授信號電源地 |
| 3 | A- | 編碼器信號 A-/Hall 信號 U (擇一使用) |
| 4 | A+ | 編碼器信號 A+ |
| 5 | B- | 編碼器信號 B-/Hall 信號 V (擇一使用) |
| 6 | B+ | 編碼器信號 B+ |
| 7 | C- | 編碼器信號 C-/Hall 信號 W (擇一使用) |
| 8 | C+ | 編碼器信號 C+ |
| 9 | S0 | 多線式編碼器 U 信號/馬達過溫信號 (擇一使用) |
| 10 | S2 | 多線式編碼器 W 信號/PWM-IN (擇一使用) |
| 11 | S1 | 多線式編碼器 V 信號 |
| 12 | NC | NC |

<!-- fig doc_id=bvp-ss-zh page=3 id=p3-f1 kind=wiring -->
[圖] CN1 馬達回授信號連接器
| 上排左 | 上排右 | 下排左 | 下排右 |
|---|---|---|---|
| 11 | 1 | 12 | 2 |
<!-- /fig -->

2.50mm pitch
對應連接器: 選配

CN2 通訊連接器

| Pin | 功能 | 說明 |
|---|---|---|
| 1 | CAN_L | CANBUS L |
| 2 | CAN_H | CANBUS H |
| 3 | RS485_B | RS485 B |
| 4 | RS485_A | RS485 A |
| 5 | 5V | 信號 5V 電源 |
| 6 | GND | 信號地 |
| 7 | RS232_TX | 驅動器 RS232 TX |
| 8 | RS232_RX | 驅動器 RS232 RX |
| 9 | NC | 請勿連接 |
| 10 | NC | 請勿連接 |

<!-- fig doc_id=bvp-ss-zh page=3 id=p3-f2 kind=wiring -->
[圖] CN2 通訊連接器
| 上排左 | 上排右 | 下排左 | 下排右 |
|---|---|---|---|
| 10 | 2 | 9 | 1 |
<!-- /fig -->

3.0mm pitch
對應連接器: 選配

CN3 外部類比輸入連接器

| Pin | 功能 | 說明 |
|---|---|---|
| 1 | STO1 | STO 輸入 1*1 |
| 2 | A2X | 類比信號 2(可設定為 5V 數位輸入) |
| 3 | STO2 | STO 輸入 2*1 |
| 4 | GND | 信號地 |
| 5 | A1X | 類比信號 1(可設定為 5V 數位輸入) |
| 6 | 5V | 信號 5V 電源 |

<!-- fig doc_id=bvp-ss-zh page=3 id=p3-f3 kind=wiring -->
[圖] CN3 外部類比輸入連接器
| 上排左 | 上排右 | 下排左 | 下排右 |
|---|---|---|---|
| 6 | 2 | 5 | 1 |
<!-- /fig -->

3.0mm pitch
對應連接器: 選配

NOTE
*1. 當 PWR-LED 出現急速閃爍的狀況，應注意 CN3 訊號線是否接上，STO 是否給電

CN4 IO 與控制電源連接器

| Pin | 功能 | 說明 | 預設功能 |
|---|---|---|---|
| 1 | X1 | 數位輸入 X1 | START/STOP(FWD) |
| 2 | X3 | 數位輸入 X3 | FREE |
| 3 | X2 | 數位輸入 X2 | CCW/CW(REV) |
| 4 | X4 | 數位輸入 X4 | ALM-RST[手冊不一致：同一名稱兩種寫法] |
| 5 | XH1- | 差動輸入 XH1- | 保留 |
| 6 | DIO1 | 數位輸入/出 DIO1 (輸入或輸出擇一使用) | D0 (輸入) |
| 7 | XH1+ | 差動輸入 XH1+ | 保留 |
| 8 | X6-KEY-IN | 數位輸入 X6 / KEY-IN | 保留 |
| 9 | XH2- | 差動輸入 XH2- | 保留 |
| 10 | Y1 | 數位輸出 Y1 | DIR-OUT |
| 11 | Y3/XH2+ | 數位輸出 Y3 /差動輸入 XH2+ (擇一使用) | ALM-OUT |
| 12 | Y2 | 數位輸出 Y2 | SPD-OUT |
| 13 | GND | DC 控制電源地 | - |
| 14 | POUT1 | 高電流輸出 1 (2A) | 主電源 Relay 控制輸出 |
| 15 | 12V | 12VDC 輸出 20mA | - |
| 16 | POUT2 | 高電流輸出 2 (3A) | 外部電磁剎車(抱閘)控制輸出 |
| 17 | CTRL+ | DC 控制電源輸入 | - |
| 18 | PO-PWR | 高電流輸出電源<br>外部電磁剎車(抱閘)電源 | - |

<!-- fig doc_id=bvp-ss-zh page=3 id=p3-f4 kind=wiring -->
[圖] CN4 IO 與控制電源連接器
| 上排左 | 上排右 | 下排左 | 下排右 |
|---|---|---|---|
| 18 | 2 | 17 | 1 |
<!-- /fig -->

3.0mm pitch
對應連接器: 選配

<!-- page 4 -->
## 連接圖

<!-- fig doc_id=bvp-ss-zh page=4 id=p4-f1 kind=wiring -->
[圖] 連接圖
| Connector / Block | Pin | Signal | Parts / Ratings / Notes |
|---|---|---|---|
| DC 電源輸入 |  |  |  |
| 主迴路 |  |  |  |
| 主電源 | B+ |  | Main Contactor; Power Fuse; 130A規格搭配KUOYUH, 90 Series, 35A; 190A規格搭配KUOYUH, 90 Series, 50A |
| 主電源 | B- |  |  |
| CN4 MBRAKE | 18 | PO-PWR | + |
| CN4 MBRAKE | 16 | POUT2 | - |
|  | U |  |  |
|  | V |  |  |
|  | W |  |  |
| 控制電源 CN4 | 17 | CTRL+ | Fuse (0.2A); *標準機種才有 |
| CN1 |  | Motor 信號連接器 |  |
| CN2 |  | COMM 連接器 | RS232/RS485/CAN |
| Relay控制 CN4 | 14 | POUT1 |  |
| Relay控制 CN4 | 18 | PO-PWR |  |
| X1~X4, DIO1 |  | 外部電源 SOURCE | 15 ~ 60V |
| CN4 | 1 | X1 | +5VDC; 可設定開/關; 0V |
| CN4 | 2 | X3 |  |
| CN4 | 3 | X2 |  |
| CN4 | 4 | X4 |  |
| CN4 | 6 | DIO1 |  |
| XH1~XH2 |  | 外部24V |  |
| CN4 | 7 | XH1+ | 24V; 2.4kΩ |
| CN4 | 5 | XH1- |  |
| CN4 | 11 | XH2+ | 24V; 2.4kΩ |
| CN4 | 8 | XH2- |  |
| XH1~XH2 |  | 差動5V |  |
| CN4 | 7 | 差動+(5V) |  |
| CN4 | 5 | 差動- |  |
| CN4 | 11 | 差動+(5V) |  |
| CN4 | 8 | 差動- |  |
| CN3 | 6 |  | +5VDC |
| CN3 | 5 | A1X | 5K or 20K ohm |
| CN3 | 4 | GND | 0V |
| CN3 | 6 |  | +5VDC |
| CN3 | 2 | A2X | 5K or 20K ohm |
| CN3 | 4 | GND |  |
| CN3 | 6 |  | +5VDC |
| CN3 | 5 | A1X | 0-5V or 0-10V[中英版不一致：zh p4 = 0-5V and 0 - 10 V (A1X, A2X)；en p4 = 0-5V only (A1X, A2X); no 0-10 V] |
| CN3 | 4 | GND | 0V |
| CN3 | 6 |  | +5VDC |
| CN3 | 2 | A2X | 0-5V or 0-10V[中英版不一致：zh p4 = 0-5V and 0 - 10 V (A1X, A2X)；en p4 = 0-5V only (A1X, A2X); no 0-10 V] |
| CN3 | 4 | GND | 0V |
| X1~X4, X6, DIO1 |  | SINK/內部電源 |  |
| CN4 | 1 | X1 | +5VDC; 可設定開/關; 0V |
| CN4 | 2 | X3 |  |
| CN4 | 3 | X2 |  |
| CN4 | 4 | X4 |  |
| CN4 | 6 | DIO1 |  |
| CN4 | 8 | X6-KEY-IN | +5VDC; 0V |
| CN4 | 13 | GND | 0V |
| CN4 | 10 |  | +5VDC |
| CN4 | 12 |  |  |
| CN4 | 11 |  |  |
| CN4 | 6 |  |  |
| CN4 | 13 |  |  |
| 0V |  |  |  |
| CN7 | 10 | Y1 | R2*1 |
| CN7 | 12 | Y2 | R2*1 |
| CN7 | 11 | Y3 | R2*1 |
| CN7 | 6 | DIO1 | R2*1 |
| CN7 | 13 | GND | 5 - 60 VDC; 25 mA max |
| CN3 | 1 | STO1 | 5 ~ 30V |
| CN3 | 3 | STO2 | 5 ~ 30V |
| CN3 | 1 | STO1 |  |
| CN3 | 3 | STO2 |  |
| CN3 | 6 |  | +5VDC |
驅動器
EM Brake
Motor1
<!-- /fig -->
0V
NOTE STO 須給電，否則會秀 STO Alarm

<!-- page 5 -->
## 安裝尺寸圖 (單位: mm)

<!-- fig doc_id=bvp-ss-zh page=5 id=p5-f1 kind=dimension -->
[圖] 安裝尺寸圖 (單位: mm)
| 尺寸 | 值 |
|---|---|
|  | 240.50 max. |
|  | 226 +/- 0.20 |
|  | 180.60 |
|  | 140.50 max. |
|  | 116 +/- 0.20 |
|  | 71 max. |
|  | 5 |
| 5-M5 |  |
| 4-phi5 |  |
B-
B+
U
V
W
<!-- /fig -->

<!-- page 6 -->
## 保護功能 (Alarm)

當有異常發生，本驅動器將啟動異常保護功能(報警)。
對應軸報警時，該軸馬達自然停止。對應的 ALM-OUT 輸出作動。驅動器面板上對應軸的 ALM LED 開始慢速閃爍。
要解除報警，可在異常問題排除，確保安全後，以 ALM-RESET[手冊不一致：同一名稱兩種寫法] 輸入或是重新開啟電源解除。
重新開啟電源，請切斷驅動器主電源，等待足夠的時間 (至少 30 秒或待 PWR LED 指示燈熄滅)，再重新給予電源。
NOTE 若驅動器處在可運轉之狀態(例如 START/STOP 為 ON)，無法解除保護功能。請務必讓馬達停止後，再解除。
NOTE 當 PWR-LED 出現急速閃爍的狀況，應注意 CN3 訊號線是否接上，STO 是否給電

報警狀態器存器位址

| 監視資料位址 | 說明 |
|---|---|
| 0003h | 報警錯誤碼，0 表示沒有報警。 |

### ALM LED

保護功能作動時，ALM LED 會開始閃爍，閃爍的次數依保護功能而定。可透過計 ALM LED 的閃爍次數，確認 Alarm 的種類。

| LED 狀態 | 錯誤碼 | 保護功能 | 說明 |
|---|---|---|---|
| 閃爍 1 次 | 1 | 過電流 | 驅動器輸出電流過大(硬體保護)。過載堵轉。 |
| 閃爍 2 次 | 2 | 過負載 | 施加負載超過額定負載 5 秒以上。<br>施加負載超過轉矩限制 X 秒以上。(X 因參數設定而不同)。 |
| 閃爍 3 次 | 3 | 馬達回授訊號錯誤 | 霍爾或 Encoder 訊號異常或未連接。 |
| 閃爍 4 次 | 4 | 過電壓 | 電源輸入電壓高過驅動器可接受的上限。可能為剎車回生電壓造成。 |
| 閃爍 5 次 | 5 | 低電壓 | 電源輸入電壓低於驅動器可接受的下限。 |
| 閃爍 6 次 | 6 | 驅動器過溫 | 驅動器的溫度高於可承受的上限。 |
| 閃爍 7 次 | 7 | 起動失敗 | 馬達無法起動。馬達動力 UVW 連接不良。 |
| 閃爍 8 次 | 8 | EEP 資料錯誤 | EEP 內部資料錯誤(無法使用 ALM-RST[手冊不一致：同一名稱兩種寫法] 解除)。 |
| 閃爍 10 次 | 10 | 馬達過溫 | 馬達溫度過高(馬達過溫輸入端子為作動狀態)。 |
| 閃爍 12 次 | 12 | 過速度 | 馬達轉速超過所設定的上限。 |
| 閃爍 13 次 | 13 | Encoder 錯誤 | (1) Encoder 未連接，無法使用 ALM-RST 解除。<br>(2) Encoder 位置超過範圍(Overflow)。使用 ALM-RST 解除前須先下 CS 指令重置當前的位置。[中英版不一致：zh p6 = 7 起動失敗: UVW 連接不良; 8 EEP 資料錯誤: EEP 內部資料錯誤; 10 馬達過溫: 馬達溫度過高; 12 過速度: 轉速超過設定上限; 13 Encoder 錯誤: Encoder 未連接 / 位置 Overflow；en p6 = 7 startup failed: "Error in EEPROM data"; 8 EEP data error: "motor temperature too high, or parameter 01-06 incorrect"; 10 Motor overheat: "speed over parameter 05-03"; 12 Over-speed: "Encoder not connected / overflow"; 13 Encoder error: "Error in EEPROM data"] |
| 閃爍 14 次 | 14 | 初期運轉禁止 | FWD 輸入或 REV 輸入為作動時，重新接入主電源。 |
| 閃爍 15 次 | 15 | 外部停止 | EXT-ERROR 輸入信號為作動狀態。 |
| 閃爍 20 次 | 20 | 霍爾序列錯誤 | 霍爾序列參數設定錯誤。 |
| 閃爍 21 次 | 21 | 通訊指令錯誤 | RS232 或 RS485 通訊逾時。 |
| 閃爍 22 次 | 22 | 參數設定錯誤 | 參數設定值錯誤。 |
| 快速閃爍 | - | STO | STO1 or 2 未給電 |

## 修訂紀錄

| REV | Date | Remark |
|---|---|---|
| 1.0 | 20220620 | 1st Release. |
| 1.1 | 20220621 | 機種修訂, 工作電壓修正, 放電功能修訂, PWR-LED 功能修訂, 接線圖與尺寸圖修正. |
| 1.2 | 20220627 | POUT1,POUT2 功能說明修正。A1X, A2X 支持電壓範圍修正。接線圖更新 |
| 1.3 | 20221206 | M0、M1 功能修正名稱為 D0、D1。POUT2 電流更新為 3Amax。輸入輸出功能描述更新。 |
| 1.4 | 20230824 | "CN4 IO 與控制電源連接器"預設功能更新。 |
| 1.5 | 20240816 | 新增 LED 和 CN3 有關 STO 說明 |
| 1.6 | 20250714 | 機種修訂 |
