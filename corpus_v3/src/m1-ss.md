<!-- page 1 -->

M1 系列 直流無刷馬達驅動器使用手冊

## 特點
- 寬電壓使用範圍 (20 ~ 58 VDC)
- 電磁抱閘控制
- 可運轉中切換位置與速度控制 (編碼器機種)
- STO 功能(Safe torque off)
- RS485 / CAN 控制 (支援多台並聯控制協議)
- EtherCat 控制
- 可調 I/O 功能與運轉參數
- 內建過壓釋放回路 (電阻外接)

## 1. 安裝準備

### 1.1. 產品型號識別

| | | | |
|---|---|---|---|
| 1 | 產品別 | M1 : M1 系列直流無刷/伺服馬達驅動器 | |
| 2 | 通訊功能 | C : RS485/CAN BUS | E : EtherCat |
| 3 | 電源電壓 | N : 20 ~ 58 VDC | |
| 4 | 額定電流 | 016 : 16A | |
| 5 | 保留碼 | - | |
| 6 | 機種 | E :編碼器(Encoder)機種 | |

<!-- fig doc_id=m1-ss page=1 id=p1-f1 kind=other -->
[圖] 1.1. 產品型號識別
<!-- /fig -->

### 1.2. 基本規格

| 型號 | M1C-N016RE | M1E-N016RE |
|---|---|---|
| 動力電源 | 20 ~ 58 VDC | 20 ~ 58 VDC |
| 過壓放電電壓 | 60 VDC (可調整)，外接回生電阻依系統電源與慣量而定。 | 60 VDC (可調整)，外接回生電阻依系統電源與慣量而定。 |
| 過壓報警電壓 | 63 VDC | 63 VDC |
| 低壓報警電壓 | 18 VDC | 18 VDC |
| 最大連續輸出電流 | 16 A | 16 A |
| 峰值電流 | 32 A | 32 A |
| 反饋信號 | 增量差分編碼器(解析度可設定)、霍爾信號 | 增量差分編碼器(解析度可設定)、霍爾信號、絕對型編碼器 |
| 冷卻方式 | 自然冷卻 | 自然冷卻 |
| 工作溫度 | 0 ~ 40 ℃[原印 -20 ~ 45 ℃，依同份 p5 工作環境溫度 0℃ ~ 40℃ 修正] | 0 ~ 40 ℃[原印 -20 ~ 45 ℃，依同份 p5 工作環境溫度 0℃ ~ 40℃ 修正] |
| 保存溫度 | -20 ~ 70 ℃ | -20 ~ 70 ℃ |
| 尺寸 | (90) * (75) * (30) mm | (90) * (75) * (30) mm |

### 1.3. 輸入輸出

| | |
|---|---|
| 輸入規格 | 4 組數位輸入 SINK 邏輯 (X0, X1, X2, X3)<br>內部電源動作: 5VDC (導通電壓 0.5 VDC 以下) \| 可使用外部電源 5 ~ 28VDC 25mA<br>低電平/高電平有效可設定 |
| 輸入功能 | 可依需要定義功能如下: START/STOP (FWD)、DIR(REV)、FREE、STOP-MODE、EBRAKE/ALM-RST、ALM-RST、D0、D1、EBRAKE/RUN、SERVO-ON、STOP、EXT-ERROR、CW-LIMIT、CCW-LIMIT |
| 輸出規格 | 2 組數位輸出 SINK 邏輯 (Y0, Y1) \| 內部電源 5VDC 3mA \| 外部電源: 5 ~ 40VDC 25mA (導通電壓 < 0.5 VDC) |
| 抱閘輸出 | 1 組 1A (主電源電壓 PWM) |
| 輸出功能 | 可依需要定義功能如下: SPD-OUT、ALM-OUT、BUSY-OUT、VA-OUT、EN-OUT、ALM-PULSE、BUSY-ALM-PULSE、RUN-OUT、DIR-OUT、VA-OUT2、VA-EN-OUT、STO-OUT、STO-OUT-RETURN |
| 類比輸入 | 1 組 0~5 VDC (轉速控制) |
| 通訊功能 | UART: 115200 bps, Modbus ASCII, 可連接 PC 調試軟件或控制 |
| 通訊功能 | RS485: 115200 bps, Modbus RTU/ASCII, 可做位置控制 (Multi-drive / Multi-drive Lite/ Multi-drive 2.0) |
| 通訊功能 | CAN BUS: 1Mps, CANopen, 可做位置控制 |
| 通訊功能 | EtherCat : 100Mps,Cia402 [手冊疑似錯誤：寫法異常] |

<!-- page 2 -->

| | |
|---|---|
| 保護功能 | 過電流保護、過負載保護、過電壓保護、低電壓保護、驅動器過溫保護、馬達信號錯誤保護、馬達過速度保護、EEP 資料錯誤保護、通訊錯誤保護 |
| 運轉功能 | 開環控制、轉速控制、位置控制、簡易位置保持(霍爾機種)、過壓放電功能(電阻外接) |
| STO(Safe torque off) | 2 組 STO，可使用外部電源 5~30VDC |

### 1.4. 驅動器各部名稱與說明

<!-- fig doc_id=m1-ss page=2 id=p2-f1 kind=wiring -->
[圖] 1.4. 驅動器各部名稱與說明
| 連接器 | 說明 |
|---|---|
| CN1 POWER CN | 電源連接器 |
| CN6 IO CN | IO連接器 |
| ET-IN CN | EtherCat IN連接器 |
| ET-OUT CN | EtherCat OUT連接器 |
| CN4 ENC/HALL CN | 馬達回授信號連接器 |
| PWR/AL LED | 電源/報警指示燈號 |
| STA LED | 通訊狀態指示燈號 |
| CN3 MB CN | 電磁煞車連接器 |
| CN6 RGN-R CN | 回生放電電阻連接器 |
<!-- /fig -->

#### 1.4.1. CN1 POWER CN (電源連接器)

| Pin | 說明 |
|---|---|
| DC+ | 控制電源輸入(可不接) |
| GND | 電源地 |
| B+ | 主電源輸入 (20 to 58 VDC) |
| W | 馬達 W 相 |
| V | 馬達 V 相 |
| U | 馬達 U 相 |

<!-- fig doc_id=m1-ss page=2 id=p2-f2 kind=wiring -->
[圖] 1.4.1. CN1 POWER CN (電源連接器)
| Pin | Signal |
|---|---|
| 1 | DC+ |
| 2 | GND |
| 3 | B+ |
| 4 | W |
| 5 | V |
| 6 | U |
壓接端子接線規格: 14AWG
適用導線: 2.5~4mm2 (14~12AWG)
剝線長度: 10 ~ 12 mm
<!-- /fig -->

#### 1.4.2. CN2 RGN-R CN (回生放電電阻連接器)

| Pin | 名稱 | 說明 | |
|---|---|---|---|
| 1 | RGN- | 回生電阻負接點。 | 對手件: JST SFKR-02V-S<br>端子: SSFH-001T-P0.5<br>適用導線: 0.33mm2 (22AWG) |
| 2 | RGN+ | 回生電阻正接點。 | 對手件: JST SFKR-02V-S<br>端子: SSFH-001T-P0.5<br>適用導線: 0.33mm2 (22AWG) |

#### 1.4.3. CN3 MB CN (電磁剎車連接器)

| Pin | 名稱 | 說明 | |
|---|---|---|---|
| 1 | MB- | 電磁剎車負電阻接點。 | 對手件: JST SFKR-02V-S<br>端子: SSFH-001T-P0.5<br>適用導線: 0.33mm2 (22AWG) |
| 2 | MB+ | 電磁剎車正電阻接點。 | 對手件: JST SFKR-02V-S<br>端子: SSFH-001T-P0.5<br>適用導線: 0.33mm2 (22AWG) |

<!-- page 3 -->

#### 1.4.4. CN4 ENC/HALL CN (馬達回授信號連接器)

| Pin | 名稱 | 說明 |
|---|---|---|
| 1 | 5V | 回授信號 5V 電源 |
| 2 | GND | 回授信號電源 GND |
| 3 | M1A- | 編碼器信號 A- / Hall 信號 U |
| 4 | M1A+ | 編碼器信號 A+ |
| 5 | M1B- | 編碼器信號 B- / Hall 信號 V |
| 6 | M1B+ | 編碼器信號 B+ |
| 7 | M1C- | 編碼器信號 C- / Hall 信號 W |
| 8 | M1C+ | 編碼器信號 C+ |
| 9 | M1S0 | 多線式編碼器 U |
| 10 | M1S2 | 多線式編碼器 W |
| 11 | M1S1 | 多線式編碼器 V |
| 12 | NC | NC |

11 1
12 2
對應連接器: 選配
對手件: Molex 1053081212
端子保持: 1053251006
端子 A: 1053002100 ; 適用導線: 22~20 AWG
端子 B: 1053001100 ; 適用導線: 26~24 AWG

#### 1.4.5. CN6 I/O CN (IO 連接器)

Pin 名稱 說明 [預設功能]

| Pin | 名稱 | 說明 [預設功能] |
|---|---|---|
| 1 | X0 | 數位輸入 X0 [START/STOP] |
| 2 | X1 | 數位輸入 X1 [CCW/CW] |
| 3 | X2 | 數位輸入 X2 [FREE] |
| 4 | GND | 信號電源 GND |
| 5 | Y0 | 數位輸出 Y0 [SPD-OUT] |
| 6 | GND | 信號電源 GND |
| 7 | Y1 | 數位輸出 Y1 [ALM-OUT] |
| 8 | STO-OUT | STO-OUT |
| 9 | A0X | 類比信號 0 [SPD-IN] |
| 10 | STO-OUT-RETURN | STO-OUT-RETURN |
| 11 | GND | 信號電源 GND |
| 12 | 5V-OUT | 5V 電源輸出(IO 用) |
| 13 | STO1 | 馬達斷電 1(5~30VDC) |
| 14 | 5V-OUT | 5V 電源輸出(IO 用) |
| 15 | STO2 | 馬達斷電 2(5~30VDC) |
| 16 | 5V-OUT | 5V 電源輸出(IO 用) |
| 17 | RS485_A | RS485 A |
| 18 | RS485_A | RS485 A |
| 19 | RS485_B | RS485 B |
| 20 | RS485_B | RS485 B |
| 21 | GND | 信號電源 GND |
| 22 | GND | 信號電源 GND |
| 23 | CANL | CANBUS L |
| 24 | CANL | CANBUS L |
| 25 | CANH | CANBUS H |
| 26 | CANH | CANBUS H |
| 27 | TXD | UART 信號 TX (連接 RX) |
| 28 | RXD | UART 信號 RX (連接 TX) TTL 5V |

<!-- fig doc_id=m1-ss page=3 id=p3-f1 kind=wiring -->
[圖] 1.4.5. CN6 I/O CN (IO 連接器)
CN6
| Pin | Position |
|---|---|
| 1 | Upper left, top row |
| 2 | Lower left, bottom row |
| 27 | Upper right, top row |
| 28 | Lower right, bottom row |
<!-- /fig -->

壓接端子接線規格: 0.14~0.34mm2
Dinkle: 24~22AWG
WAGO: 24~22AWG
KSS: 26~24AWG
適用導線: 0.14~1mm2 (26~18AWG)
剝線長度: 7~8 mm

#### 1.4.6. ET-IN/ET-OUT (ETH 連接器)

| Pin | 名稱 | 說明 |
|---|---|---|
| 1 | NC | NC |
| 2 | NC | NC |
| 3 | NC | NC |
| 4 | RX- | ETH RX- |
| 5 | RX+ | ETH RX+ |
| 6 | TX- | ETH TX- |
| 7 | TX+ | ETH TX+ |
| 8 | NC | NC |

<!-- fig doc_id=m1-ss page=3 id=p3-f2 kind=wiring -->
[圖] 1.4.6. ET-IN/ET-OUT (ETH 連接器)
| Pin | Position |
|---|---|
| 1 | Left |
| 8 | Right |
<!-- /fig -->

對手件: GHR-08V-S
端子型號 SSHL-002T-P0.2
適用線徑 AWG 26 ~ AWG 30

<!-- page 4 -->

## 2. 連接圖

<!-- fig doc_id=m1-ss page=4 id=p4-f1 kind=wiring -->
[圖] 2. 連接圖
| Connector / Block | Pin | Signal | Parts / Ratings / Notes |
|---|---|---|---|
| 驅動器 | | | 主迴路 |
| 驅動器 | | B+ | 20 ~ 58 VDC; Fuse; 參考規格58VDC 20A |
| 驅動器 | | DC+ | Fuse; 參考規格58VDC 1A |
| 驅動器 | | GND | |
| CN3 MB | 1 | MB- | |
| | 2 | MB+ | B+ |
| CN2 RGN-R | 1 | RGN- | 4A Max; (Ex: DC24V搭配6Ω); 50 ~ 100W; 功率依電源電壓與負載選擇 |
| | 2 | RGN+ | B+ |
| M | | U | |
| M | | V | |
| M | | W | |
| CN4 | | ENC/HALL | |
| CN6 I/O | 1 | X0 | +5VDC |
| | 2 | X1 | |
| | 3 | X2 | |
| CN6 | 4 | GND | |
| | 6 | GND | |
| CN6 | 5 | Y0 | R2; +5VDC; 5 ~ 40VDC; 15mA |
| | 7 | Y1 | R2 |
| CN6 | 9 | A0X | 0 ~ 5VDC |
| | 11 | GND | |
| CN6 | 17 | RS485A | RS485 HOST BUS |
| | 19 | RS485B | |
| | 21 | GND | |
| CN6 | 18 | RS485A | *120R 需要終端電阻時使用 |
| | 20 | RS485B | |
| UART (3.3V/5V) | 27 | TXD | RXD |
| | 28 | RXD | TXD |
| | 8 | STO-OUT | 5 ~ 30VDC; 5mA max |
| | 10 | STO-OUT RETURN | 6.2k ohm |
| CN6 | 13 | STO1 | |
| | 15 | STO2 | 5 ~ 30VDC |
| CN6 / CANBUS Host (CNAOPEN) | 23 | CANL | |
| | 25 | CANH | |
| CN6 | 23 | CANL | *120R 需要終端電阻時使用 |
| | 25 | CANH | |
| ET-IN / EtherCAT HOST | 4 | RX- | |
| | 5 | RX+ | |
| | 6 | TX- | |
| | 7 | TX+ | |
| ET-OUT / EtherCAT SLAVE | 4 | RX- | |
| | 5 | RX+ | |
| | 6 | TX- | |
| | 7 | TX+ | |
<!-- /fig -->

<!-- page 5 -->

## 3. 安裝

### 3.1. 驅動器的裝設

驅動器是利用空氣對流與機框的熱傳導進行散熱。請安裝在熱傳導效果高、平滑的金屬板。

工作環境

| | |
|---|---|
| 工作環境溫度 | 0℃ ~ 40℃ |
| 工作環境濕度 | < 85 % RH (不結霜) |

安裝驅動器時，請確保所有的端子有穩固連接。金屬端子需加上絕緣保護套以避免短路。
散熱面(Heat Sink Surface)請與其他機器或牆面距離 10 cm 以上，或緊貼外加散熱鋁片。
NOTE 當工作環境溫度高於 40℃時，請加風扇強制通風散熱。
NOTE 當工作效率達到 60%以上，請務必安裝至一定面積厚度(160*160*2mm)的鋁片上幫助散熱。

### 3.2. 安裝尺寸圖(Unit: mm)

M1C-N016RE

<!-- fig doc_id=m1-ss page=5 id=p5-f1 kind=dimension -->
[圖] M1C-N016RE
| 尺寸 | 值 |
|---|---|
| [判讀] 安裝孔距 | 75.0 |
| [判讀] 安裝孔距 | 54.8 |
| | 4.8 |
| [判讀] 邊距 | 4.1 |
| [判讀] 邊距 | 7.8 |
| [判讀] 邊距 | 3.5 |
| [判讀] 安裝孔距 | 74.0 |
| [判讀] 安裝孔距 | 83.0 |
| [判讀] 邊距 | 4.1 |
| [判讀] 安裝孔距 | 50.0 |
| [判讀] 本體深度 | 62.9 |
| [判讀] 邊距 | 4.0 |
CN6
1
2
27
28
CN1
DC+
GND
B+
W
V
U
CN4
11
1
12
2
ENC
CN5
1
8
STA/PWR
<!-- /fig -->

<!-- fig doc_id=m1-ss page=5 id=p5-f2 kind=other -->
[圖] M1C-N016RE
CN1
DC+
GND
B+
W
V
U
CN6
1
2
27
28
CN4
12
11
2
1
ENC
CN5
1
8
STA/PWR
<!-- /fig -->

<!-- fig doc_id=m1-ss page=5 id=p5-f3 kind=dimension -->
[圖] M1C-N016RE
| 尺寸 | 值 |
|---|---|
| [判讀] 本體高度 | 23.46 |
| [判讀] 全高 | 32.62 |
| [判讀] 本體深度 | 62.9 |
| [判讀] 全深 | 72.3 |
<!-- /fig -->

<!-- fig doc_id=m1-ss page=5 id=p5-f4 kind=dimension -->
[圖] M1C-N016RE
| 尺寸 | 值 |
|---|---|
| [判讀] 本體寬度 | 65.9 |
| [判讀] 全寬 | 90.0 |
CN2
CN3
<!-- /fig -->

<!-- page 6 -->

M1E-N016RE

<!-- fig doc_id=m1-ss page=6 id=p6-f1 kind=dimension -->
[圖] M1E-N016RE
| 尺寸 | 值 |
|---|---|
| [判讀] 邊距 | 3.5 |
| [判讀] 邊距 | 4.1 |
| | 58.8 |
| [判讀] 邊距 | 4.1 |
| [判讀] 邊距 | 3.5 |
| | 86.0 |
| | 68.2 |
CN6
1
2
27
28
CN1
DC+
GND
B+
W
V
U
CN4
12
11
2
1
ENC
ET-IN
ET-OUT
STA/PWR
<!-- /fig -->

<!-- fig doc_id=m1-ss page=6 id=p6-f2 kind=other -->
[圖] M1E-N016RE
CN1
DC+
GND
B+
W
V
U
CN6
1
2
27
28
CN4
12
11
2
1
ENC
ET-IN
1
5
ET-OUT
8
STA/PWR
<!-- /fig -->

<!-- fig doc_id=m1-ss page=6 id=p6-f3 kind=dimension -->
[圖] M1E-N016RE
| 尺寸 | 值 |
|---|---|
| [判讀] 本體深度 | 62.9 |
| [判讀] 全深 | 72.3 |
| [判讀] 本體高度 | 25.5 |
| [判讀] 全高 | 32.7 |
<!-- /fig -->

<!-- fig doc_id=m1-ss page=6 id=p6-f4 kind=dimension -->
[圖] M1E-N016RE
| 尺寸 | 值 |
|---|---|
| [判讀] 本體寬度 | 65.9 |
| [判讀] 全寬 | 89.5 |
CN2
CN3
<!-- /fig -->

### 3.3. 數位輸入信號功能

可利用參數配置輸入端子 X0~ X3 的接點功能。輸入邏輯可用參數 06-16 配置。

相關參數

| ID | 名稱 | 內容 | 設定範圍 | 初始值 |
|---|---|---|---|---|
| 06-01 | X0 輸入端子功能 | 輸入端子 X0 ~ X2 接點的功能設置。 | 設定編號 功能<br>0: NC (X1.X2)<br>0: Pulse-In (X0)<br>1: START/STOP (FWD)<br>2: CCW/CW (REV)<br>5: FREE<br>6: STOP-MODE<br>7: EBRAKE/ALM-RST<br>8: ALM-RST<br>9: STOP-MODE2<br>10: D0<br>11: D1<br>13: EBRAKE<br>14: SERVO-EN<br>17: STOP<br>21: EXT-ERROR<br>25: CW-LIMIT<br>26: CCW-LIMIT | 1 |
| 06-02 | X1 輸入端子功能 | 輸入端子 X0 ~ X2 接點的功能設置。 | 設定編號 功能<br>0: NC (X1.X2)<br>0: Pulse-In (X0)<br>1: START/STOP (FWD)<br>2: CCW/CW (REV)<br>5: FREE<br>6: STOP-MODE<br>7: EBRAKE/ALM-RST<br>8: ALM-RST<br>9: STOP-MODE2<br>10: D0<br>11: D1<br>13: EBRAKE<br>14: SERVO-EN<br>17: STOP<br>21: EXT-ERROR<br>25: CW-LIMIT<br>26: CCW-LIMIT | 2 |
| 06-03 | X2 輸入端子功能 | 輸入端子 X0 ~ X2 接點的功能設置。 | 設定編號 功能<br>0: NC (X1.X2)<br>0: Pulse-In (X0)<br>1: START/STOP (FWD)<br>2: CCW/CW (REV)<br>5: FREE<br>6: STOP-MODE<br>7: EBRAKE/ALM-RST<br>8: ALM-RST<br>9: STOP-MODE2<br>10: D0<br>11: D1<br>13: EBRAKE<br>14: SERVO-EN<br>17: STOP<br>21: EXT-ERROR<br>25: CW-LIMIT<br>26: CCW-LIMIT | 5 |

* 可由「SC/CC 模式」參數(02-01) 選擇使用 FWD, REV 或 START/STOP, CCW/CW。

### 3.4. 數位輸出信號功能

可利用參數配置輸出端子 Y0、Y1 的接點功能。輸出邏輯可用參數 06-32 配置。

相關參數

| ID | 名稱 | 內容 | 設定範圍 | 初始值 |
|---|---|---|---|---|

<!-- page 7 -->

| ID | 名稱 | 內容 | 設定範圍 | 初始值 |
|---|---|---|---|---|
| 06-17 | Y0 輸出端子功能 | 輸出端子 Y0、Y1 接點的功能設置。 | 設定編號 功能<br>0: NC<br>1: SPD-OUT<br>2: ALM-OUT<br>3: BUSY-OUT<br>4: VA-OUT<br>5: EN-OUT<br>6: ALM-PULSE<br>7: BUSY-ALM-PULSE<br>11: RUN-OUT<br>12: DIR-OUT<br>15: VA-OUT2<br>16: VA-EN-OUT<br>17: RELAY-OUT<br>20: RGN-OUT | 1 |
| 06-18 | Y1 輸出端子功能 | 輸出端子 Y0、Y1 接點的功能設置。 | 設定編號 功能<br>0: NC<br>1: SPD-OUT<br>2: ALM-OUT<br>3: BUSY-OUT<br>4: VA-OUT<br>5: EN-OUT<br>6: ALM-PULSE<br>7: BUSY-ALM-PULSE<br>11: RUN-OUT<br>12: DIR-OUT<br>15: VA-OUT2<br>16: VA-EN-OUT<br>17: RELAY-OUT<br>20: RGN-OUT | 2 |

## 4. 運轉

### 控制模式

M1 系列驅動器有「速度控制」、「Duty 控制」、「位置控制」模式可以使用。用參數配置切換控制模式。

- 速度控制模式 (閉環)

運轉控制方法

馬達運轉、停止、方向控制。
直接 IO: 實體接線 IO 信號。
RS-485 NET-IO: 通訊指令設定的 IO 信號。
D.00 RS-485 Multi-drive Lite: 多台控制通訊專用協定。

運轉資料

主要控制命令: 馬達軸輸出轉速(r/min)。
加速時間: 馬達由 0 加速到 3000r/min 的時間。
減速時間: 馬達由 3000 減速到 0 r/min 的時間。
轉矩限制: 馬達輸出轉矩 % 限制。

- Duty 控制模式 (開環)

運轉控制方法

馬達運轉、停止、方向控制。
直接 IO: 實體接線 IO 信號。
RS-485 NET-IO: 通訊指令設定的 IO 信號。
RS-485 Multi-drive Lite: 多台控制通訊專用協定。

運轉資料

主要控制命令: 輸出 PWM (電壓)%。
加速時間: 輸出電壓由 0 到 100%的時間。
減速時間: 輸出電壓由 100 到 0%的時間。
轉矩限制: 馬達輸出轉矩 % 限制。

- 位置控制模式 (閉環)

運轉控制方法

馬達運轉、停止、方向控制。
RS-485 Multi-drive: 多台控制通訊位置控制專用協定。

運轉資料

主要控制命令: 馬達軸輸出轉速(r/min) / 絕對|相對位置。
加速時間: 馬達由 0 加速到 3000r/min 的時間。
減速時間: 馬達由 3000 減速到 0 r/min 的時間。
轉矩限制: 馬達輸出轉矩 % 限制。

NOTE M1 系列驅動器並無獨立的轉矩模式可供操作，各控制模式下都有轉矩限制運轉資料可供設定。

## 5. 保護功能 (Alarm)

當有異常發生，本驅動器將啟動異常保護功能(報警)。
對應軸報警時，該軸馬達自然停止。對應的 ALM-OUT 輸出作動。驅動器面板上的 PWR LED 開始慢速閃爍。
要解除報警，可在異常問題排除，確保安全後，以 ALM-RESET 輸入或是重新開啟電源解除。
重新開啟電源，請切斷驅動器主電源，等待足夠的時間 (至少 30 秒或待 PWR LED 指示燈熄滅)，再重新給予電源。
NOTE若驅動器處在可運轉之狀態(例如 START/STOP 為 ON)，無法解除保護功能。請務必讓馬達停止後，再解除。

### PWR LED

保護功能作動時，PWR LED 會開始閃爍，閃爍的次數依保護功能而定。可透過計 PWR LED 的閃爍次數，確認 Alarm 的種類。

| LED 狀態 | 錯誤碼 | 保護功能 | 說明 |
|---|---|---|---|
| 閃爍 1 次 | 1 | 過電流 | 驅動器輸出電流過大(硬體保護)。過載堵轉。 |
| 閃爍 2 次 | 2 | 過負載 | 施加負載超過額定負載 5 秒以上。 |

<!-- page 8 -->

| LED 狀態 | 錯誤碼 | 保護功能 | 說明 |
|---|---|---|---|
| 閃爍 2 次 | 2 | 過負載 | 施加附載超過轉矩限制 X 秒以上。(X 因參數設定而不同)。 |
| 閃爍 3 次 | 3 | 馬達回授訊號錯誤 | 霍爾或 Encoder 訊號異常或未連接。 |
| 閃爍 4 次 | 4 | 過電壓 | 電源輸入電壓高過驅動器可接受的上限。可能為剎車回生電壓造成。 |
| 閃爍 5 次 | 5 | 低電壓 | 電源輸入電壓低於驅動器可接受的下限。 |
| 閃爍 6 次 | 6 | 驅動器過溫 | 驅動器的溫度高於可承受的上限。 |
| 閃爍 7 次 | 7 | 起動失敗 | 馬達無法起動。馬達動力 UVW 連接不良。 |
| 閃爍 8 次 | 8 | EEP 資料錯誤 | EEP 內部資料錯誤(無法使用 ALM-RST 解除)。 |
| 閃爍 10 次 | 10 | 馬達過溫 | 馬達溫度過高(馬達過溫輸入端子為作動狀態)。 |
| 閃爍 12 次 | 12 | 過速度 | 馬達轉速超過所設定的上限。 |
| 閃爍 13 次 | 13 | Encoder 錯誤 | (1) Encoder 未連接，無法使用 ALM-RST 解除。<br>(2) Encoder 位置超過範圍(Overflow)。使用 ALM-RST 解除前須先下 CS 指令重置當前的位置。 |
| 閃爍 14 次 | 14 | 初期運轉禁止 | FWD 輸入或 REV 輸入為作動時，重新接入主電源。 |
| 閃爍 15 次 | 15 | 外部停止 | EXT-ERROR 輸入信號為作動狀態。 |
| 閃爍 20 次 | 20 | 霍爾序列錯誤 | 霍爾序列參數設定錯誤。 |
| 閃爍 21 次 | 21 | 通訊指令錯誤 | CAN BUS 或 RS485 通訊逾時。 |
| 閃爍 22 次 | 22 | 參數設定錯誤 | 參數設定值錯誤。 |
| 快速閃爍 | - | STO | STO1 or 2 其一未給電 |

### 修訂紀錄

| REV | Date | Remark |
|---|---|---|
| 1.0 | 20230420 | 1st Release. |
| 1.1 | 20230421 | OVP 修正. |
| 1.2 | 20230606 | 機種修訂、電流規格修正. 尺寸圖更新. |
| 1.3 | 20231201 | 功能規格修訂、尺寸修訂、增加接線說明。 |
| 1.4 | 20240117 | CN6 I/O 端子接線規格修正、CN4 ENC/HALL 壓接端子規格修正。 |
| 1.5 | 20241121 | 更新公司地址 |
| 1.6 | 20250115 | I/O 功能變更 |
| 2.0 | 20260807 | 新增 M1E 機種 |
