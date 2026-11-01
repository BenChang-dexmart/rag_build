<!-- page 1 -->
SS-01-S0699
LC1 直流無刷馬達驅動器規格書 Model: LC1

## 安裝準備

### 1.1. 產品型號識別

| | | |
|---|---|---|
| 1 | 產品別 | LC1 : LC1 系列直流無刷馬達驅動器 |
| 2 | 通訊功能 | R : UART/RS485 |
| 3 | 電源電壓 | L : 20 ~ 58 VDC |
| 4 | 額定電流 | 025 : 25A |
| 5 | 機種 | R :霍爾(Hall)機種 |

<!-- fig doc_id=lc1-ss page=1 id=p1-f1 kind=other -->
[圖] 1.1. 產品型號識別
LC1 R - L 025 R
① ② ③ ④ ⑤
<!-- /fig -->

### 1.2. 基本規格

| | |
|---|---|
| 型號 | LC1R-L025R |
| 動力電源 | 20 ~ 58 VDC |
| 過壓報警電壓 | 58 VDC |
| 低壓報警電壓 | 18 VDC |
| 最大連續輸出電流 | 25 A |
| 峰值電流 | 50 A |
| 反饋信號 | 霍爾信號 |
| 冷卻方式 | 自然冷卻 |
| 工作溫度 | -20 ~ 40 ℃[手冊不一致：下限不同（-20 vs 0）；各處照原文保留][待確認：與 p5 3.1 工作環境溫度 0℃ ~ 40℃ 下限不同] |
| 保存溫度 | -20 ~ 70 ℃ |
| 尺寸 | (80) * (55) * (26) mm[手冊不一致：尺寸不一致；各處照原文保留] |

### 1.3. 基本規格

| | |
|---|---|
| 輸入規格 | 5 組數位輸入 SINK 邏輯 (X0, X1, X2, X3, X4)<br>內部電源動作: 5VDC (導通電壓 0.5 VDC 以下)<br>低電平/高電平有效可設定 |
| 輸入功能 | 可依需要定義功能如下: START/STOP (FWD)、CCW/CW(REV)、FREE、STOP-MODE、EBRAKE/ALM-RST、ALM-RST、D0、D1、EBRAKE、SERVO-ON、STOP、EXT-ERROR、CW-LIMIT、CCW-LIMIT |
| 輸出規格 | 2 組數位輸出 SINK 邏輯 (Y0, Y1) \| 內部電源 5VDC 3mA \| 外部電源: 5 ~ 40VDC 25mA max[手冊疑似錯誤：Y0/Y1 外部供電電流 p1 為 25 mA max，p4 為 15 mA] (導通電壓 < 0.5 VDC) |
| 輸出功能 | 可依需要定義功能如下: SPD-OUT、ALM-OUT、BUSY-OUT、VA-OUT、EN-OUT、ALM-PULSE、BUSY-ALM-PULSE、RUN-OUT、DIR-OUT、VA-OUT2、VA-EN-OUT |
| 類比輸入 | 1 組 0~5 VDC (轉速控制) |
| 通訊功能 | UART: 115200 bps, Modbus ASCII, 可連接 PC 調試軟件或控制<br>RS485: 115200 bps, Modbus RTU/ASCII, (Multi-drive Lite/ Multi-drive 2.0) |
| 保護功能 | 過電流保護、過負載保護、過電壓保護、低電壓保護、驅動器過溫保護、馬達信號錯誤保護、馬達過速度保護、EEP 資料錯誤保護、通訊錯誤保護 |
| 運轉功能 | 開環控制、轉速控制、簡易位置保持(霍爾機種) 、FOC |

<!-- page 2 -->
### 1.4. 驅動器各部名稱與說明

<!-- fig doc_id=lc1-ss page=2 id=p2-f1 kind=other -->
[圖] 1.4. 驅動器各部名稱與說明
J6 - IO
CN3 - UART
J8 - LED
J17 - 通訊
J7 - IO
B+
GND
J5 - Motor Hall
CN1 - Brake
W
V
U
<!-- /fig -->

#### 1.4.1. 主電源連接器

| Pin | 說明 |
|---|---|
| B+ | 主電源輸入 (20 to 58 VDC) |
| GND | 電源地 |
| U | 馬達 U 相 |
| V | 馬達 V 相 |
| W | 馬達 W 相 |

#### 1.4.2. J5 馬達回授信號連接器

| Pin | 名稱 | 說明 | 備註 |
|---|---|---|---|
| 1 | U | Hall 信號 U | |
| 2 | V | Hall 信號 V | |
| 3 | W | Hall 信號 W | |
| 4 | +5V | 回授信號 5V 電源 | |
| 5 | GND | 回授信號電源 GND | |

<!-- fig doc_id=lc1-ss page=2 id=p2-f2 kind=other -->
[圖] 1.4.2. J5 馬達回授信號連接器
PIN1
<!-- /fig -->

#### 1.4.3. CN1 煞車連接器

| Pin | 名稱 | 說明 | 備註 |
|---|---|---|---|
| 1 | MB- | 電磁剎車負電阻接點。 | |
| 2 | MB+ | 電磁剎車正電阻接點。 | |

#### 1.4.4.

#### 1.4.5. J6 IO 連接器

| Pin | 名稱 | 說明 [預設功能] | 備註 |
|---|---|---|---|
| 1 | GND | 信號電源 GND | |
| 2 | A1X | 保留 | |
| 3 | Y1_OUT[待確認：p4 2. 接線圖 pin 3 標示為 Y0] | 數位輸出 Y1 [ALM-OUT] | |
| 4 | Y0_OUT[手冊不一致：pin 3/4 與 p4 接線圖相反；各處照原文保留][待確認：p4 2. 接線圖 pin 4 標示為 Y1] | 數位輸出 Y0 [SPD-OUT] | |
| 5 | X4 | 數位輸入 X4 [D0] | |
| 6 | 保留 | 保留(請勿使用) | |

<!-- page 3 -->
#### 1.4.6. J7 IO 連接器

| Pin | 名稱 | 說明 [預設功能] | 備註 |
|---|---|---|---|
| 1 | +5V | 信號電源 5V | |
| 2 | A0X | 類比訊號 0 [SPD-IN][手冊疑似錯誤：名稱不同；原文照印，未自行校正] | |
| 3 | X0 | 數位輸入X0 [START/STOP(FWD) ] | |
| 4 | X1 | 數位輸入X1 [CCW/CW(REV) ] | |
| 5 | X2 | 數位輸入X2 [FREE ] | |
| 6 | X3 | 數位輸入X3 [ALM-RST] | |
| 7 | GND | 信號電源 GND | |
| 8 | GND | 信號電源 GND | |

#### 1.4.7. J8 LED 連接器

| Pin | 名稱 | 說明 [預設功能] | 備註 |
|---|---|---|---|
| 1 | +5V | LED 電源 5V | |
| 2 | LED0 | LED 訊號 0(PWR+ALM) | |
| 3 | LED1 | LED 訊號 1(STA) | |
| 4 | LED2 | LED 訊號 2 | |

#### 1.4.8. CN3 UART

| Pin | 名稱 | 說明 [預設功能] | 備註 |
|---|---|---|---|
| 1 | +5V | 信號電源 5V(可參考背面標示) | |
| 2 | TXD | UART 信號 TX (連接 RX) | |
| 3 | RXD | UART 信號 RX (連接 TX) | |
| 4 | 保留 | 保留(請勿使用) | |
| 5 | 保留 | 保留(請勿使用) | |
| 6 | GND | 信號電源GND | |

#### 1.4.9. J17 通訊連接器

| Pin | 名稱 | 說明 [預設功能] | 備註 |
|---|---|---|---|
| 1 | RS485_B | RS485 B | |
| 2 | RS485_A[手冊不一致：RS485 訊號名底線不一致；各處照原文保留] | RS485 A | |
| 3 | GND | 信號電源 GND | |

<!-- page 4 -->
## 2. 接線圖

<!-- fig doc_id=lc1-ss page=4 id=p4-f1 kind=wiring -->
[圖] 2. 接線圖
驅動器
主迴路

| 端子 | 標示 | 線上零件與額定 | 另一端標示 |
|---|---|---|---|
| B+ | B+ | Fuse 參考規格58VDC 25A | 20 ~ 58 VDC |
| GND | GND | | |
| U | U | | M |
| V | V | | M |
| W | W | | M |
| J5 | HALL | | M |

J7 I/O

| 端子 | 標示 | 線上零件與額定 | 另一端標示 |
|---|---|---|---|
| 1 | 5V | | +5VDC |
| 2 | A0X | 0 ~ 5VDC | GND |
| 3 | X0 | | GND |
| 4 | X1 | | GND |
| 5 | X2 | | GND |
| 6 | X3 | | GND |
| 7 | GND | | |
| 8 | GND | | |

J6 I/O

| 端子 | 標示 | 線上零件與額定 | 另一端標示 |
|---|---|---|---|
| 1 | GND | | |
| 2 | A1X (Reserved) | | |
| 3 | Y0[待確認：表 1.4.5 pin 3 為 Y1_OUT] | R2 | +5VDC<br>5 ~ 40VDC 15mA[手冊疑似錯誤：Y0/Y1 外部供電電流 p4 為 15 mA，p1 為 25 mA max] |
| 4 | Y1[手冊不一致：pin 3/4 與 p2 表格相反；各處照原文保留][待確認：表 1.4.5 pin 4 為 Y0_OUT] | R2 | |
| 5 | X4 | | |
| 6 | (Reserved) | | |

J8

| 端子 | 標示 | 線上零件與額定 | 另一端標示 |
|---|---|---|---|
| 1 | | | +5VDC |
| 2 | LED0 | 680R | |
| 3 | LED1 | | |
| 4 | LED2 | | |

5V LED
5~7 mA

J17

| 端子 | 標示 | 線上零件與額定 | 另一端標示 |
|---|---|---|---|
| 1 | RS485B | | |
| 2 | RS485A[手冊不一致：RS485 訊號名底線不一致；各處照原文保留] | | |
| 3 | GND | | |

RS485 HOST BUS

CN3

| 端子 | 標示 | 線上零件與額定 | 另一端標示 |
|---|---|---|---|
| 1 | 5V | | +5VDC |
| 2 | TXD | | RXD |
| 3 | RXD | | TXD |
| 4 | (Reserved) | | |
| 5 | (Reserved) | | |
| 6 | GND | | |

UART (3.3V/5V)
<!-- /fig -->

<!-- page 5 -->
## 3. 安裝

### 3.1. 驅動器的裝設

驅動器是利用空氣對流與機框的熱傳導進行散熱。請安裝在熱傳導效果高、平滑的金屬板。

#### 工作環境

| | |
|---|---|
| 工作環境溫度 | 0℃ ~ 40℃[手冊不一致：下限不同（-20 vs 0）；各處照原文保留][待確認：p1 1.2 工作溫度 -20 ~ 40 ℃] |
| 工作環境濕度 | < 85 % RH (不結霜) |

安裝驅動器時，請確保所有的端子有穩固連接。金屬端子需加上絕緣保護套以避免短路。
散熱面(Heat Sink Surface)請與其他機器或牆面距離 10 cm 以上，或緊貼外加散熱鋁片。
NOTE 當工作環境溫度高於 40℃時，請加風扇強制通風散熱。
NOTE 當工作效率達到 60%以上[手冊疑似錯誤：工作效率語意待確認；原文照印]，請務必安裝至一定面積厚度(100*100*2mm)的鋁片上幫助散熱。

### 3.2. 安裝尺寸圖(Unit: mm)

#### 無外殼版本

<!-- fig doc_id=lc1-ss page=5 id=p5-f1 kind=dimension -->
[圖] 無外殼版本
| 尺寸 | 值 |
|---|---|
| | 38.5 |
| | 46.0 |
| | 4.5 |
| | 71.0 |
| | 4.5 |
<!-- /fig -->

<!-- fig doc_id=lc1-ss page=5 id=p5-f3 kind=dimension -->
[圖] 無外殼版本
| 尺寸 | 值 |
|---|---|
| | 80.0 |
<!-- /fig -->

<!-- fig doc_id=lc1-ss page=5 id=p5-f2 kind=dimension -->
[圖] 無外殼版本
| 尺寸 | 值 |
|---|---|
| | 25.36[手冊不一致：尺寸不一致；各處照原文保留] |
| | 55.0 |
<!-- /fig -->

#### 有外殼版本

<!-- fig doc_id=lc1-ss page=5 id=p5-f4 kind=dimension -->
[圖] 有外殼版本
| 尺寸 | 值 |
|---|---|
| | 27.3 |
| | 59.0 |
| | 25.4 |
| | 19.6 |
| | 84.0 |
<!-- /fig -->

<!-- page 6 -->
### 3.3. 數位輸入信號功能

可利用參數配置輸入端子 X0~ X5 的接點功能。輸入邏輯可用參數 06-16 配置。

相關參數

| ID | 名稱 | 內容 | 設定範圍 | 初始值 |
|---|---|---|---|---|
| 06-01 | X0 輸入端子功能 | 輸入端子 X0 ~ X4 接點的功能設置。 | 設定編號 功能<br>0: NC (X1 ~ X4)<br>0: A-IN (A0X)<br>0: PULSE-IN (X0)<br>1: START/STOP (FWD)<br>2: CCW/CW (REV)<br>5: FREE<br>6: STOP-MODE<br>7: EBRAKE/ALM-RST<br>8: ALM-RST<br>9: STOP-MODE2<br>10: D0<br>11: D1<br>13: EBRAKE<br>14: SERVO-EN<br>17: STOP<br>21: EXT-ERROR<br>25: CW-LIMIT<br>26: CCW-LIMIT | 1 |
| 06-02 | X1 輸入端子功能 | 輸入端子 X0 ~ X4 接點的功能設置。 | 設定編號 功能<br>0: NC (X1 ~ X4)<br>0: A-IN (A0X)<br>0: PULSE-IN (X0)<br>1: START/STOP (FWD)<br>2: CCW/CW (REV)<br>5: FREE<br>6: STOP-MODE<br>7: EBRAKE/ALM-RST<br>8: ALM-RST<br>9: STOP-MODE2<br>10: D0<br>11: D1<br>13: EBRAKE<br>14: SERVO-EN<br>17: STOP<br>21: EXT-ERROR<br>25: CW-LIMIT<br>26: CCW-LIMIT | 2 |
| 06-03 | X2 輸入端子功能 | 輸入端子 X0 ~ X4 接點的功能設置。 | 設定編號 功能<br>0: NC (X1 ~ X4)<br>0: A-IN (A0X)<br>0: PULSE-IN (X0)<br>1: START/STOP (FWD)<br>2: CCW/CW (REV)<br>5: FREE<br>6: STOP-MODE<br>7: EBRAKE/ALM-RST<br>8: ALM-RST<br>9: STOP-MODE2<br>10: D0<br>11: D1<br>13: EBRAKE<br>14: SERVO-EN<br>17: STOP<br>21: EXT-ERROR<br>25: CW-LIMIT<br>26: CCW-LIMIT | 5 |
| 06-04 | X3 輸入端子功能 | 輸入端子 X0 ~ X4 接點的功能設置。 | 設定編號 功能<br>0: NC (X1 ~ X4)<br>0: A-IN (A0X)<br>0: PULSE-IN (X0)<br>1: START/STOP (FWD)<br>2: CCW/CW (REV)<br>5: FREE<br>6: STOP-MODE<br>7: EBRAKE/ALM-RST<br>8: ALM-RST<br>9: STOP-MODE2<br>10: D0<br>11: D1<br>13: EBRAKE<br>14: SERVO-EN<br>17: STOP<br>21: EXT-ERROR<br>25: CW-LIMIT<br>26: CCW-LIMIT | 8 |
| 06-05 | X4 輸入端子功能 | 輸入端子 X0 ~ X4 接點的功能設置。 | 設定編號 功能<br>0: NC (X1 ~ X4)<br>0: A-IN (A0X)<br>0: PULSE-IN (X0)<br>1: START/STOP (FWD)<br>2: CCW/CW (REV)<br>5: FREE<br>6: STOP-MODE<br>7: EBRAKE/ALM-RST<br>8: ALM-RST<br>9: STOP-MODE2<br>10: D0<br>11: D1<br>13: EBRAKE<br>14: SERVO-EN<br>17: STOP<br>21: EXT-ERROR<br>25: CW-LIMIT<br>26: CCW-LIMIT | 10 |
| 06-06 | X5(A0X) 輸入端子功能 | 輸入端子 X0 ~ X4 接點的功能設置。 | 設定編號 功能<br>0: NC (X1 ~ X4)<br>0: A-IN (A0X)[手冊疑似錯誤：名稱不同；原文照印，未自行校正]<br>0: PULSE-IN (X0)<br>1: START/STOP (FWD)<br>2: CCW/CW (REV)<br>5: FREE<br>6: STOP-MODE<br>7: EBRAKE/ALM-RST<br>8: ALM-RST<br>9: STOP-MODE2<br>10: D0<br>11: D1<br>13: EBRAKE<br>14: SERVO-EN<br>17: STOP<br>21: EXT-ERROR<br>25: CW-LIMIT<br>26: CCW-LIMIT | 0 |

\* 可由「SC/CC 模式」參數(02-01) 選擇使用 FWD, REV 或 START/STOP, CCW/CW。

### 3.4. 數位輸出信號功能

可利用參數配置輸出端子 Y0、Y1 的接點功能。輸出邏輯可用參數 06-32 配置。

相關參數

| ID | 名稱 | 內容 | 設定範圍 | 初始值 |
|---|---|---|---|---|
| 06-17 | Y0 輸出端子功能 | 輸出端子 Y0、Y1 接點的功能設置。 | 設定編號 功能<br>0: NC<br>1: SPD-OUT<br>2: ALM-OUT<br>3: BUSY-OUT<br>4: VA-OUT<br>5: EN-OUT<br>6: ALM-PULSE<br>7: BUSY-ALM-PULSE<br>11: RUN-OUT<br>12: DIR-OUT<br>15: VA-OUT2<br>16: VA-EN-OUT | 1 |
| 06-18 | Y1 輸出端子功能 | 輸出端子 Y0、Y1 接點的功能設置。 | 設定編號 功能<br>0: NC<br>1: SPD-OUT<br>2: ALM-OUT<br>3: BUSY-OUT<br>4: VA-OUT<br>5: EN-OUT<br>6: ALM-PULSE<br>7: BUSY-ALM-PULSE<br>11: RUN-OUT<br>12: DIR-OUT<br>15: VA-OUT2<br>16: VA-EN-OUT | 2 |

## 4. 保護功能 (Alarm)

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
| 閃爍 2 次 | 2 | 過負載 | 施加負載超過額定負載 5 秒以上。<br>施加附載超過轉矩限制 X 秒以上[手冊不一致：「附載」與同列「施加負載」用字不同]。(X 因參數設定而不同)。 |
| 閃爍 3 次 | 3 | 馬達回授訊號錯誤 | 霍爾或 Encoder 訊號異常或未連接。 |
| 閃爍 4 次 | 4 | 過電壓 | 電源輸入電壓高過驅動器可接受的上限。可能為剎車回生電壓造成。 |
| 閃爍 5 次 | 5 | 低電壓 | 電源輸入電壓低於驅動器可接受的下限。 |
| 閃爍 6 次 | 6 | 驅動器過溫 | 驅動器的溫度高於可承受的上限。 |
| 閃爍 7 次 | 7 | 起動失敗 | 馬達無法起動。馬達動力 UVW 連接不良。 |

<!-- page 7 -->
| LED 狀態 | 錯誤碼 | 保護功能 | 說明 |
|---|---|---|---|
| 閃爍 8 次 | 8 | EEP 資料錯誤 | EEP 內部資料錯誤(無法使用 ALM-RST 解除)。 |
| 閃爍 10 次 | 10 | 馬達過溫 | 馬達溫度過高(馬達過溫輸入端子為作動狀態)。 |
| 閃爍 12 次 | 12 | 過速度 | 馬達轉速超過所設定的上限。 |
| 閃爍 13 次 | 13 | Encoder 錯誤 | (1) Encoder 未連接，無法使用 ALM-RST 解除。<br>(2) Encoder 位置超過範圍(Overflow)。使用 ALM-RST 解除前須先下 CS 指令重置當前的位置。 |
| 閃爍 14 次 | 14 | 初期運轉禁止 | FWD 輸入或 REV 輸入為作動時，重新接入主電源。 |
| 閃爍 15 次 | 15 | 外部停止 | EXT-ERROR 輸入信號為作動狀態。 |
| 閃爍 20 次 | 20 | 霍爾序列錯誤 | 霍爾序列參數設定錯誤。 |
| 閃爍 21 次 | 21 | 通訊指令錯誤 | CAN BUS 或 RS485 通訊逾時。 |
| 閃爍 22 次 | 22 | 參數設定錯誤 | 參數設定值錯誤。 |

## 修訂紀錄

| REV | Date | Remark |
|---|---|---|
| 1.0 | 20250203 | 1st Release. |
| 1.1 | 20250210 | 修正過壓放電電壓、過壓警報電壓跟類比輸入 |
| 1.2 | 20250923 | 刪除過壓放電 |
| 1.3 | 20260205 | 新增有殼版本外型尺寸 |
