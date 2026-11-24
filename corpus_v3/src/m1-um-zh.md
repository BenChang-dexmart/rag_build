<!-- page 1 -->
UM-01-S0701
Model： M1
M1系列直流無刷馬達驅動器使用手冊
*本手冊內容如有變更，恕不另行通知
Revision:
1.0
Release Date:
5 February 2025
創盟電子工業股份有限公司 新北市中和區板南路492號3樓-5
電話:+886-2-7729-5227 傳真:+886-2-2225-9656 網址: https://www.dexmart.com.tw

<!-- page 2 -->
## 1. 使用產品前確認
只有合格的電機和機械工程人員才能操作此產品。

### 1.1. 相關文件

| 文件名稱 | 文件號碼 |
|---|---|
| M1-SpecSheet | SS-01-S0647 |
| M1系列直流無刷馬達驅動器使用手冊（本文檔） | UM-01-S0701 |
| M1-COMM | UM-01-S0686 |
| DEXMART CANopen 說明(中文版) | UM-01-S0606 |

### 1.2. 安全須知
以下注意事項，其目的為使您能安全、正確地使用產品。以免給您和他人造成危害和損傷。請您對其內容充分理解後再使用本產品。

<!-- fig doc_id=m1-um-zh page=2 id=p2-f1 kind=other -->
[圖] 標示說明
<!-- /fig -->

標示說明

|  |  |
|---|---|
| WARNING！ | 須注意遵循以避免嚴重的人員傷亡。 |
| CAUTION！ | 未注意或不正確的操作，可能造成個人傷害、機具或財產的損壞。 |
| NOTE | 相關流程或運作的補充說明。<br>重要指引，以確保安全正確的操作本產品。 |

WARNING！
- 對馬達驅動器進行任何設置、連接、運轉・操作、檢查・故障診斷作業前，請務必先關閉主電源並確保等待足夠的時間完全放電。 （出於安全考慮，請等待 1 分鐘或直至 PWR LED 熄滅） 。
- 設置、連接、運轉・操作、檢查・故障診斷作業請由有適當資格人員實施這項工作。
- 若驅動器發生嚴重故障，應停止操作並關閉主電源。否則可能會導致火災、觸電或受傷。
- 該產品不得用於生命維持設備。
- 請勿在爆炸性或腐蝕性環境、有易燃氣體、濺水的場所使用本產品。這樣做可能會導致火災、觸電或受傷。
- 如果驅動器出現警報，請先排除原因，然後再重設警報。在不排除問題原因的情況下繼續操作可能會導致故障，導致人身傷害或設備損壞。
- 使用馬達和驅動器，不正確的組合可能會導致火災、觸電、人身傷害或設備損壞。
- 根據接線範例牢固連接電纜，否則可能會導致火災、觸電、人身傷害或設備損壞。

CAUTION！
- 請勿在端子上施加本說明書規格以外的電壓。並確保各端子接線的正確性，不然可能造成產品損壞、燒毀。
- 若驅動器發生異常警示，請先排除造成異常的問題，確認安全無慮後，才可以再讓馬達運轉。
- 不要把導電性物品如螺絲、金屬片或可燃性異物留在驅動器、馬達內。
- 馬達、驅動器與其他機具之間的間隔距離須依照本手冊之規定。
- 驅動器的接地端子務必正確接地。
- 未使用的端子接點出線請務必做好絕緣防護，以避免靜電與短路造成驅動器損壞。
- 驅動器電源需使用超低電壓供應（PELV）且非隔離性質，而非安全超低電壓供應（SELV）

<!-- page 3 -->
## 2. 準備
### 2.1. 產品確認
確認是否包含下列項目。

|  |  |
|---|---|
| 驅動器 | 1台 |
| CN2 回生電阻連接器 | 1個 |
| CN3 馬達電磁煞車控制連接器 | 1個 |
| CN6 I/O連接器 | 1個 |

### 2.2. 產品型號識別

|  |  |  |
|---|---|---|
| 1 | 產品別 | M1:M1系列直流無刷/伺服馬達驅動器 |
| 2 | 通訊功能 | S:UART<br>R:RS485<br>C:RS485/CAN BUS |
| 3 | 電源電壓 | K:20~33VDC<br>N:20~58VDC |
| 4 | 額定電流 | 010:10A<br>016:16A |
| 5 | 保留碼 | - |
| 6 | 機種 | Blank :霍爾(Hall)機種<br>E :編碼器(Encoder)機種 |

### 2.3. 驅動器與馬達的搭配
此驅動器可與不同類型和額定功率的馬達一起使用。必須根據馬達設定各種參數。
預設為驅動 24V 200W 或 48V 400W 的8極馬達，具有 2500 脈衝增量編碼器。
注意 請檢查您所使用的馬達是否設定了以下參數。
注意 預設PID 參數設定可用於大多數馬達。但在一些特殊的應用場景下可能需要進行一些調整。

WARNING！
- 請根據您的馬達和供電系統設定過壓警報和過壓恢復，以免造成人身傷害或財產損失。

| ID | 欄位名稱 | 暫存器（十六進位） / EEP | 暫存器（十六進位） / RAM | 描述 | 預設 | 生效 | 模式 |
|---|---|---|---|---|---|---|---|
| 01-01 | M1 馬達/Sensor類型 | 0100h | 3D00h | 馬達類型(bit0,1)：0=無刷 ，1=有刷<br>Sensor類型(bit2,3,4)：0=預設，1=HALL Sensor，2=簡線式增量編碼器，3=霍爾+ENC<br>設定為有刷時僅支援Duty模式。<br>Bit2,3,4僅用於編碼器機種。 | 0 | D | S/D/P |
| 01-02 | M1 HALL序列 | 0101h | 3D01h | HALL訊號與馬達反電動勢的配合極性。<br>0: B序列(正緣邏輯)<br>1: A序列(負緣邏輯) | 1 | D | S/D/P |
| 01-03 | M1 馬達極數 | 0102h | 3D02h | 轉子極數2/4/8/10 | 8 | D | S/D/P |
| 01-04 | M1 無載全轉速 | 0103h | 3D03h | 馬達無負載時，給予額定電壓的轉速(參考值)。0 ～65535轉/分 | 4188 | C | S |
| 01-06 | M1 編碼器解析度 | 0105h | 3D05h | 編碼器單相一圈脈波數。0 ～65535每圈脈波 | 2500 | D | S/D/P |
| 01-16 | M1 編碼器OFFSET | 010Fh | 3D0Fh | 當使用ENC+HALL Sensor時，設定ENC與HALL之間的角度差。 | 0 | C | S/D/P |
| 02-18 | 額定輸出% | 0211h | 3E11h | 根據馬達設定額定輸出比。500 ~ 1000 (單位:0.1%)<br>例如：當使用 24V 100W 馬達時，請將此值設為 500。 | 1000 | D | S/D/P |
| 05-10 | 過電壓保護點 | 0509h | 4109h | OVP 警報觸發電壓（應設定高於過電壓恢 | 6300 | C | S/D/P |

<!-- page 4 -->
| ID | 欄位名稱 | 暫存器（十六進位） / EEP | 暫存器（十六進位） / RAM | 描述 | 預設 | 生效 | 模式 |
|---|---|---|---|---|---|---|---|
| 05-10 | 過電壓保護點 | 0509h | 4109h | 復） 。<br>1500～6300（0.01V）[中英版不一致：zh p4 = 1500～6300 (0.01V); default 6300；en p4 = 1,500–63,000 (0.01V); default "63 00" (= 6300)] |  |  |  |
| 05-11 | 過電壓恢復點（ RGN 電壓） | 050Ah | 410Ah | 能夠重置OVP 警報的電壓。（應設定低於過電壓保護點） 。1500～6000（0.01V）[中英版不一致：zh p4 = 1500～6000 (0.01V); default 6000；en p4 = 1,500–60,000 (0.01V); default "60 00" (= 6000)]<br>*當總電壓達到此設定時，RGN輸出有效。 | 6000 | C | S/D/P |
| 07-02 | [ PID參數 ] M1 控制常數Kp | 0701h | 4301h | 值：1~ 65535 | 16 | C | S/D/P |
| 07-03 | [ PID參數 ] M1 速度控制，常數:1 | 0702h | 4302h | 值：1~ 65535 | 1024 | C | S/D/P |
| 07-04 | [ PID參數 ] M1 速度控制，常數:2 | 0703h | 4303h | 值：1~ 65535 | 0 | C | S/D/P |

<!-- page 5 -->
### 2.4. 驅動器各部名稱與說明

<!-- fig doc_id=m1-um-zh page=5 id=p5-f1 kind=other -->
[圖] 驅動器各部名稱與說明
CN6 I/O CN (IO連接器)
CN1 POWER CN (電源連接器 )
CN1 DC+ GND B+ W V U
CN6 2 1 28 27 IO
CN4 11 12 1 2 ENC CN5 8 1 STA PWR
CN4 ENC/HALL CN (馬達回授信號連接器)
PWR/AL LED (電源/報警指示燈號)
STA LED (通訊狀態指示燈號)
CN2 CN3
CN3 MB CN (電磁剎車連接器)
CN2 RGN-R CN (回生放電電阻連接器)
<!-- /fig -->

#### 2.4.1. CN1 POWER CN (電源連接器)

| Pin | 說明 |
|---|---|
| DC+ | 控制電源輸入(可不接) |
| GND | 電源地 |
| B+ | 主電源輸入 (20 to 58 VDC) |
| W | 馬達 W 相 |
| V | 馬達 V 相 |
| U | 馬達 U 相 |

壓接端子接線規格: 14AWG
適用導線: 2.5 ~ 4 mm2 (14~12AWG)
剝線長度: 10 ~ 12 mm

#### 2.4.2. CN2 RGN-R CN (回生放電電阻連接器)

| Pin | 名稱 | 說明 |
|---|---|---|
| 1 | RGN- | 回生電阻負接點。 |
| 2 | RGN+ | 回生電阻正接點。 |

對手件: JST SFKR-02V-S
端子: SSFH-001T-P0.5
適用導線: 0.33mm2 (22AWG)

#### 2.4.3. CN3 MB CN (電磁剎車連接器)

| Pin | 名稱 | 說明 |
|---|---|---|
| 1 | MB- | 電磁剎車負電阻接點。 |
| 2 | MB+ | 電磁剎車正電阻接點。 |

對手件: JST SFKR-02V-S
端子: SSFH-001T-P0.5
適用導線: 0.33mm2 (22AWG)

<!-- page 6 -->
#### 2.4.4. CN4 ENC/HALL CN (馬達回授信號連接器)

| Pin | 名稱 | 說明 |
|---|---|---|
| 1 | 5V | 回授信號 5V電源 |
| 2 | GND | 回授信號電源GND |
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

對應連接器: 選配
對手件: Molex 1053081212
端子保持: 1053251006
端子A: 1053002100 ; 適用導線: 22~20 AWG
端子B: 1053001100 ; 適用導線: 26~24 AWG

#### 2.4.5. CN6 I/O CN (IO連接器)

| Pin | 名稱 | 說明 [預設功能] |
|---|---|---|
| 1 | X0 | 數位輸入X0 [START/STOP] |
| 2 | X1 | 數位輸入X1 [CCW/CW] |
| 3 | X2 | 數位輸入X2 [FREE] |
| 4 | GND | 信號電源GND |
| 5 | Y0 | 數位輸出Y0 [SPD-OUT] |
| 6 | GND | 信號電源GND |
| 7 | Y1 | 數位輸出Y1 [ALM-OUT] |
| 8 | STO-OUT | STO-OUT |
| 9 | A0X | 類比信號0 [SPD-IN] |
| 10 | STO-OUT-RETURN | STO-OUT-RETURN |
| 11 | GND | 信號電源GND |
| 12 | 5V-OUT | 5V電源輸出(IO用) |
| 13 | STO1 | 馬達斷電1(5~30VDC) |
| 14 | 5V-OUT | 5V電源輸出(IO用) |
| 15 | STO2 | 馬達斷電2(5~30VDC) |
| 16 | 5V-OUT | 5V電源輸出(IO用) |
| 17 | RS485_A | RS485 A |
| 18 | RS485_A | RS485 A |
| 19 | RS485_B | RS485 B |
| 20 | RS485_B | RS485 B |
| 21 | GND | 信號電源GND |
| 22 | GND | 信號電源GND |
| 23 | CANL | CANBUS L |
| 24 | CANL | CANBUS L |
| 25 | CANH | CANBUS H |
| 26 | CANH | CANBUS H |
| 27 | TXD | UART 信號 TX (連接RX) |
| 28 | RXD | UART 信號 RX (連接TX)<br>TTL 5V |

<!-- fig doc_id=m1-um-zh page=6 id=p6-f1 kind=other -->
[圖] CN6 I/O CN (IO連接器)
CN6 1 27
2 28 IO
<!-- /fig -->

壓接端子接線規格: 0.14~0.34mm2
Dinkle: 24~22AWG
WAGO: 24~22AWG
KSS: 26~24AWG
適用導線: 0.14~1mm2 (26~18AWG)
剝線長度: 7~8 mm

## 3. 安裝與連接
### 3.1. 驅動器的安裝
請將驅動器安裝在通風良好的位置，以利於散熱。
建議將驅動器安裝在導熱率較高的金屬平板上。
如果環境溫度超過工作環境溫度上限，則需要外部冷卻風扇將其保持在工作環境溫度以內。

工作環境

|  |  |
|---|---|
| 工作環境溫度 | 0 ℃至+40 ℃(高於40 ℃請使用風扇加強散熱) |
| 工作環境濕度 | < 85 % RH（無冷凝） |

雜訊對策
避免將動力線(電源線、馬達輸出線等大電力迴路)與信號線安裝於同一線管(duct)。
建議動力線與信號線相距至少30 cm。
所有的機殼接地都應單點接到大地(Protective Earth Ground)。
所有的接地線應使用足夠粗的線徑，並越短越好(接地電阻值為100Ω以下)。
對於雜訊較敏感的場合，建議輸入電源外接雜訊濾波器。

電源
應使用超低電壓供應（PELV）且非隔離性質，而非安全超低電壓供應（SELV）

<!-- page 7 -->
### 3.2. 安裝尺寸
單位：毫米

<!-- fig doc_id=m1-um-zh page=7 id=p7-f1 kind=dimension -->
[圖] 安裝尺寸
| 尺寸 | 值 |
|---|---|
| [判讀] 安裝孔距 | 75.0 |
| [判讀] 安裝孔距 | 54.8 |
|  | 4.8 |
| [判讀] 邊距 | 4.1 |
| [判讀] 邊距 | 7.8 |
| [判讀] 邊距 | 3.5 |
| [判讀] 安裝孔距 | 74.0 |
| [判讀] 安裝孔距 | 83.0 |
| [判讀] 邊距 | 4.1 |
| [判讀] 安裝孔距 | 50.0 |
| [判讀] 本體深度 | 62.9 |
| [判讀] 邊距 | 4.0 |
| [判讀] 本體寬度 | 65.9 |
| [判讀] 全寬 | 90.0 |
| [判讀] 本體深度 | 62.9 |
| [判讀] 全深 | 72.3 |
| [判讀] 本體高度 | 23.46 |
| [判讀] 全高 | 32.62 |
CN6 2 1 28 27 IO
CN1 DC+ GND B+ W V U
CN4 12 11 2 1 ENC
CN5 8 1 STA PWR
CN6 2 1 28 27 IO
CN1 DC+ GND B+ W V U
CN4 12 11 2 1 ENC
CN5 8 1 STA PWR
CN2 CN3
<!-- /fig -->

<!-- page 8 -->
### 3.3. 連接圖

<!-- fig doc_id=m1-um-zh page=8 id=p8-f1 kind=wiring -->
[圖] 連接圖
| 接頭 | 端子 | 標示 | 零件、額定或外接 |
|---|---|---|---|
| 驅動器 | B+ |  | Fuse<br>參考規格58VDC 20A<br>20 ~ 58 VDC |
| 驅動器 | DC+ |  | Fuse<br>參考規格58VDC 1A |
| 驅動器 | GND |  |  |
| CN2 RGN-R | 1 | RGN- | 4A Max<br>(Ex: DC24V搭配6Ω)<br>50 ~ 100W<br>功率依電源電壓與負載選擇 |
| CN2 RGN-R | 2 | RGN+ | B+ |
| CN6 I/O | 1 | X0 | +5VDC |
| CN6 I/O | 2 | X1 |  |
| CN6 I/O | 3 | X2 |  |
| CN6 | 4 | GND |  |
| CN6 | 6 |  |  |
| CN6 | 9 | A0X | 0 ~ 5VDC |
| CN6 | 11 | GND |  |
| CN6 | 17 | RS485A | RS485 HOST BUS |
| CN6 | 19 | RS485B | RS485 HOST BUS |
| CN6 | 21 | GND | RS485 HOST BUS |
| CN6 | 18 | RS485A | *120R 需要終端電阻時使用 |
| CN6 | 20 | RS485B |  |
| CN6 | 27 | TXD | UART (3.3V/5V)<br>RXD |
| CN6 | 28 | RXD | UART (3.3V/5V)<br>TXD |
| CN3 MB | 1 | MB- |  |
| CN3 MB | 2 | MB+ | B+ |
| 驅動器 | U |  | M |
| 驅動器 | V |  | M |
| 驅動器 | W |  | M |
| CN4 | ENC/HALL |  | M |
| CN6 | 5 | Y0 | +5VDC<br>R2<br>5 ~ 40VDC<br>15mA |
| CN6 | 7 | Y1 | R2 |
| CN6 | 8 | STO-OUT | 5 ~ 30VDC<br>5mA max |
| CN6 | 10 | STO-OUT RETURN | 6.2k ohm |
| CN6 | 13 | STO1 | 5 ~ 30VDC |
| CN6 | 15 | STO2 |  |
| CN6 | 23 |  | CANBUS Host (CNAOPEN) |
| CN6 | 25 |  | CANBUS Host (CNAOPEN) |
| CN6 | 23 | CANL | *120R 需要終端電阻時使用 |
| CN6 | 25 | CANH |  |

主迴路
<!-- /fig -->

<!-- page 9 -->
### 3.4. 數位輸入
每個數位輸入的功能和有效邏輯可以透過參數設定。詳細參數資訊請參考文件「M1-通訊手冊_UM-01-S0577」 。
生效表示參數設定後發生作用的時機。:
A: 設定後立即反映
C: 執行 Configuration 後反映
D: 重新接通電源後反映
模式表示該參數適用的控制模式
S: 速度模式
D: Duty 模式
P: 位置模式
#### 3.4.1. 數位輸入參數

| ID | 欄位名稱 | 暫存器（十六進位） / EEP | 暫存器（十六進位） / RAM | 描述 | 預設 | 生效 | 模式 |
|---|---|---|---|---|---|---|---|
| 06-01 | 輸入X0功能 | 0600h | 4200h | 直接輸入功能設定<br>0: NC (X0, X1)<br>0: A-IN (A0X)<br>1: START/STOP (FWD)<br>2: CCW/CW (REV)<br>5: FREE<br>6: STOP-MODE<br>7: EBRAKE/ALM-RST<br>8: ALM-RST<br>9: STOP-MODE2<br>10: D0<br>11: D1<br>13: EBRAKE<br>14: SERVO-EN<br>17: STOP<br>21: EXT-ERROR<br>23: STO1<br>24: STO2<br>25: CW-LIMIT<br>26: CCW-LIMIT | 1 | C | S/D/P |
| 06-02 | 輸入X1功能 | 0601h | 4201h | 直接輸入功能設定<br>0: NC (X0, X1)<br>0: A-IN (A0X)<br>1: START/STOP (FWD)<br>2: CCW/CW (REV)<br>5: FREE<br>6: STOP-MODE<br>7: EBRAKE/ALM-RST<br>8: ALM-RST<br>9: STOP-MODE2<br>10: D0<br>11: D1<br>13: EBRAKE<br>14: SERVO-EN<br>17: STOP<br>21: EXT-ERROR<br>23: STO1<br>24: STO2<br>25: CW-LIMIT<br>26: CCW-LIMIT | 2 | C | S/D/P |
| 06-03 | 輸入X2功能 | 0602h | 4202h | 直接輸入功能設定<br>0: NC (X0, X1)<br>0: A-IN (A0X)<br>1: START/STOP (FWD)<br>2: CCW/CW (REV)<br>5: FREE<br>6: STOP-MODE<br>7: EBRAKE/ALM-RST<br>8: ALM-RST<br>9: STOP-MODE2<br>10: D0<br>11: D1<br>13: EBRAKE<br>14: SERVO-EN<br>17: STOP<br>21: EXT-ERROR<br>23: STO1<br>24: STO2<br>25: CW-LIMIT<br>26: CCW-LIMIT | 8 | C | S/D/P |
| 06-05 | 輸入X4(A0X)功能 | 0604h | 4204h | 直接輸入功能設定<br>0: NC (X0, X1)<br>0: A-IN (A0X)<br>1: START/STOP (FWD)<br>2: CCW/CW (REV)<br>5: FREE<br>6: STOP-MODE<br>7: EBRAKE/ALM-RST<br>8: ALM-RST<br>9: STOP-MODE2<br>10: D0<br>11: D1<br>13: EBRAKE<br>14: SERVO-EN<br>17: STOP<br>21: EXT-ERROR<br>23: STO1<br>24: STO2<br>25: CW-LIMIT<br>26: CCW-LIMIT | 0 | C | S/D/P |
| 06-06 | 輸入X5 (STO1)功能 | 0605h | 4205h | 馬達斷電1<br>*注意：此為安全迴路，無法更改 | 23 | C | S/D/P |
| 06-07 | 輸入X6 (STO2)功能 | 0606h | 4206h | 馬達斷電2<br>*注意：此為安全迴路，無法更改 | 24 | C | S/D/P |
| 06-04 | X3(常駐ON輸入0) | 0603h | 4203h | 預設狀態將為 ON。<br>設定項目與直接輸入相同。<br>*注意：請勿將 START/STOP、FWD、REV 指派給這些輸入，除非故意這樣做，使馬達在上電後立即開始運作。 | 0 | C | S/D/P |
| 06-08 ~ 06-14 | X7(常駐ON輸入0) ~ X13 (常駐ON輸入0) | 0608h ~ 060Dh | 4208h ~ 420Dh[手冊疑似錯誤：06-08~06-14 共 7 個 ID，EEP/RAM 範圍 0608h~060Dh / 4208h~420Dh 僅 6 個位址；原文照留] | 預設狀態將為 ON。<br>設定項目與直接輸入相同。<br>*注意：請勿將 START/STOP、FWD、REV 指派給這些輸入，除非故意這樣做，使馬達在上電後立即開始運作。 | 0 | C | S/D/P |
| 06-15 | SC/CC 模式(啟動-停止/方向模式) | 060Eh | 420Eh | 0：SC 模式。使用 START/STOP、CCW/CW 輸入。<br>1：CC 模式。使用 FWD、REV 輸入。 | 0 | C | S/D/P |
| 06-16 | 輸入作動邏輯 | 060Fh | 420Fh | 設定輸入端子的邏輯，每一位對應一個輸入邏輯。<br>0：開路/高電平有效，1：閉路/低電平有效<br>Bit 0: X0作動邏輯<br>Bit 1: X1作動邏輯<br>Bit 2: X2作動邏輯<br>Bit 3: 保留<br>Bit 4: AX0作動邏輯<br>Bit 5: STO1作動邏輯 | 65535 | C | S/D/P |

<!-- page 10 -->
| ID | 欄位名稱 | 暫存器（十六進位） / EEP | 暫存器（十六進位） / RAM | 描述 | 預設 | 生效 | 模式 |
|---|---|---|---|---|---|---|---|
| 06-16 | 輸入作動邏輯 | 060Fh | 420Fh | Bit 6: STO2作動邏輯<br>Bit 7~ 15:保留 |  |  |  |

#### 3.4.2. 數位輸入功能
[1] START/STOP (FWD)
[2] CCW/CW (REV)
SC 模式（啟動/停止和 CCW/CW 模式）
當處於速度和DUTY控制模式時，如果 START/STOP 輸入為 ON，則按照 CCW/CW 輸入設定的方向，以加速時間設定所設定的速率進行加速和運行。如果 START/STOP 輸入為 OFF，馬達將以減速時間設定的速率停止。
停止模式輸入可以更改馬達的停止方式。
如果CCW/CW 輸入為 OFF，則操作方向設定為順時針方向。如果CCW/CW 輸入為 ON，則操作方向設定為逆時針方向。
當馬達運轉期間改變目標方向時，馬達減速至大約零速度，然後加速至新的設定方向。
CC 模式（FWD 和 REV 模式）
如果 FWD 輸入為 ON，則按照加速時間設定所設定的速率沿順時針方向進行加速和運轉。如果 FWD輸入為 OFF，則馬達停止。
如果 REV 輸入為 ON，則按照加速時間設定所設定的速率沿逆時針方向加速和運轉。如果輸入的REV為 OFF，則馬達停止。
停止模式輸入可以更改馬達的停止方式。
注意 如果 FWD 和 REV 同時打開，馬達停止。
注意 其他輸入優先於 FWD(START/STOP) 和 REV(CCW/CW) 輸入。
[5] FREE
如果FREE 輸入為 ON，則取消馬達激磁。這可能會導致馬達慣性停車（自由停止） 。
注意 FREE 輸入優先於其他輸入。
注意 當參數「01-10 M1 Drive Enable」為 1 時，當FREE 輸入為 ON 時，可以釋放 MBRAKE。有外力拉動馬達時要特別小心考慮。
[6] 停止模式
停止模式輸入決定馬達如何停止。如果 STOP MODE 輸入為 OFF，馬達將以減速時間設定所設定的速率停止。如果 STOP MODE 輸入為 ON，馬達將立即停止（動態煞車） 。
[7] EBRAKE / ALM-RST
EBRAKE / ALM-RST輸入在正常操作期間用作 EBRAKE 輸入。
當警報產生時（保護功能啟動且馬達停止） ，EBRAKE / ALM-RST 輸入用作警報復位輸入。
[8] ALM-RST
若要解除保護功能並重新啟動驅動系統，請將ALM-RST 輸入設定為 OFF 最短持續時間 0.5 秒，然後設定為 ON 最短持續時間 0.5 秒。
驅動系統在下一個關閉延後啟用。
注意某些保護功能無法透過 ALM-RST 輸入重設。這些警報必須透過重新上電來重置。
[10.11] D0.D1
數字索引操作資料編號選擇位。當操作資料選擇位元未使用時，其工作為OFF狀態（0） 。

| 操作資料編號 | D1 | D0 |
|---|---|---|
| 0 | OFF | OFF |
| 1 | OFF | ON |
| 2 | ON | OFF |
| 3 | ON | ON |

[13] EBRAKE
當馬達運轉時，將 EBRAKE 輸入設為 ON 將使馬達立即停止（動態煞車） 。
當 EBRAKE 輸入為 ON 時，馬達被停止（不允許操作） 。
當 EBRAKE 輸入為 OFF時，馬達啟用。
若要開始馬達運行，請務必將EBRAKE 輸入設定為 OFF。
注意EBRAKE 輸入優先於 FREE 輸入以外的其他輸入。
[14] SERVO-EN
參數「01-10 M1 Driver-Enable」為 1 或 2 ：
當SERVO-EN輸入為OFF時，馬達激磁被取消。這可能會導致馬達慣性停車（自由停車） 。

<!-- page 11 -->
馬達狀態將為 6（WAIT/INHIBT/SERVO OFF） 。
注意當參數 01-10 設定為 1 時， M-BRAKE 由 FREE 輸入控制。
注意當參數 01-10 設定為 2 時，當馬達狀態為 6 時，MBRAKE 會釋放。 （WAIT/INHIBT/SERVO OFF） 。
參數「01-10 M1 Driver-Enable」為 0 ：
上電後馬達狀態自動變成6（WAIT/INHIBT/SERVO OFF） 。不使用 SERVO-EN 輸入。
[17] 停止
當馬達運轉時，將 STOP 輸入設定為 ON 將使馬達按照減速時間設定的速率停止。停止模式輸入可以更改馬達的停止方式。
若要開始馬達運行，請務必將 STOP 輸入設定為 OFF。
[21] 外部錯誤
當EXT-ERROR 輸入為 ON 時，會產生外部停止警報。驅動器啟動保護功能，切斷馬達電源（如不受其他外力影響，馬達自由停車） 。
若要重設外部停止警報，請務必將EXTERROR輸入設定為 OFF。
[25] CW-LIMIT
當CW-LIMIT 輸入為 ON 時，馬達不能再進行 CW(FWD) 操作。可進行CCW(REV)操作。
[26] CCW-LIMIT
當CCW-LIMIT 輸入為 ON 時，馬達不能再進行 CCW(REV) 操作。可以進行CW(FWD)操作。
[23.24] STO1/STO2
如果 STO1 或 STO2 輸入之一為 OFF，則取消馬達激磁。這可能會導致馬達慣性停車（自由停車）。馬達狀態將為 9 (STO)。
若要開始馬達運行，請務必將 STO1 和 STO2 均設為 ON。

### 3.5. 數位輸出
#### 3.5.1. 數位輸出參數

| ID | 欄位名稱 | 暫存器（十六進位） / EEP | 暫存器（十六進位） / RAM | 描述 | 預設 | 生效 | 模式 |
|---|---|---|---|---|---|---|---|
| 06-17 | 輸出Y0功能 | 0610h | 4210h | 直接輸出Y0~Y1 接點的功能設置。<br>高速直接輸出YH0~YH3 接點的功能設置。<br>0: NC<br>1: SPD-OUT<br>2: ALM-OUT<br>3: BUSY-OUT<br>4: VA-OUT<br>5: EN-OUT<br>6: ALM-PULSE<br>7: BUS-ALM-PULSE<br>11: RUN-OUT<br>12: DIR-OUT<br>15: VA-OUT2<br>16: VA-EN-OUT<br>17: RELAY-OUT<br>18: SAFETY_STOP_OUT<br>20: RGN-OUT<br>22: STO-OUT<br>23: STO-OUT2 | 1 | C | S/D/P |
| 06-18 | 輸出Y1功能 | 0611h | 4211h | 直接輸出Y0~Y1 接點的功能設置。<br>高速直接輸出YH0~YH3 接點的功能設置。<br>0: NC<br>1: SPD-OUT<br>2: ALM-OUT<br>3: BUSY-OUT<br>4: VA-OUT<br>5: EN-OUT<br>6: ALM-PULSE<br>7: BUS-ALM-PULSE<br>11: RUN-OUT<br>12: DIR-OUT<br>15: VA-OUT2<br>16: VA-EN-OUT<br>17: RELAY-OUT<br>18: SAFETY_STOP_OUT<br>20: RGN-OUT<br>22: STO-OUT<br>23: STO-OUT2 | 2 | C | S/D/P |
| 06-19 | 輸出Y2 (MB)功能 | 0612h | 4212h | 0 = NC<br>13 = MBRAKE<br>14 = MBRAKE-RELEASE | 13 | C | S/D/P |
| 06-23 ~ 06-28[原印 06-23 〜，依英文版 M1-UM-EN p11 06-23 ~ 06-28 補] | 保留 | 0616h ~ 061Bh[原印 0616h ~，依英文版 p11 補] | 4216h ~ 421Bh[原印 4216h ~，依英文版 p11 補] | 保留 | - | - | - |

<!-- page 12 -->
| ID | 欄位名稱 | 暫存器（十六進位） / EEP | 暫存器（十六進位） / RAM | 描述 | 預設 | 生效 | 模式 |
|---|---|---|---|---|---|---|---|
| 06-28 | 保留 | 061Bh | 421Bh |  |  |  |  |
| 06-29 | M BRAKE（電磁煞車）控制 | 061Ch | 421Ch | 0: 抱閘電壓同主電源<br>其他設定範例:<br>50: 抱閘電壓=主電源*50% PWM<br>2050: 抱閘電壓=抱閘通主電源後2.0 秒，變為主電源*50% PWM。<br>*除非您驗證了釋放所使用的電磁煞車的要求，否則請勿變更此設定。 | 0 | C | S/D/P |
| 06-30 | 速度範圍 (VA) | 061Dh | 421Dh | 馬達當前轉速與命令轉速差小於此設定時，VA-OUT 輸出為ON。0 ~ 1,000 r/min。 | 100 | C | S/D/P |
| 06-31 | EN-OUT速度 | 061Eh | 421Eh | 馬達當前轉速高於此設定時，EN-OUT 輸出為ON。200 ~ 10,000 r/min | 1000 | C | S/D/P |
| 06-32 | 輸出邏輯 | 061Fh | 421Fh | 設定輸出功能作動(ON)的邏輯，設定值轉化為2進位制後，每個bit 對應一個輸入作動邏輯。<br>Bit 0: Y0 作動邏輯<br>Bit 1: Y1 作動邏輯<br>Bit 2: YH0 作動邏輯<br>Bit 3: YH1 作動邏輯<br>Bit 4: YH2 作動邏輯<br>Bit 5: YH3 作動邏輯<br>Bit 6 ~ 15:保留 | 65535 | C | S/D/P |
| 08-16 | M1：ENC-OUT 分頻器 | 080Fh | 440Fh | 用於編碼器回授的 SPD-OUT 輸出分頻器。將此值設為 0（停用）或大於 100。 | 0 | C | S/D/P |

#### 3.5.2. 數位輸出功能
[1] SPD - OUT
馬達轉速脈衝輸出。
用於HALL回饋
對於 8 極電機，電機每轉一圈將有 12 個脈衝。
馬達速度 = (SPD_OUT頻率[Hz] / 12) * 60。
用於編碼器回饋
當參數「08-16 M1 ENC-OUT divider」為 0 時，SPD-OUT被停用。
馬達每轉脈衝數=（編碼器解析度*2/分頻器） 。
注意：除數應至少為100 。
每通道 2500 個脈衝的編碼器，100 個分頻器：馬達每轉的脈衝數 = (2500 *2 / 100) = 50。
馬達速度 = (SPD_OUT頻率[Hz] / 50) * 60。
[2] ALM - OUT
當保護功能（警報）運作且馬達狀態處於 5（故障狀態）時，ALM-OUT 輸出為 ON 。
沒有保護功能（警報）動作且馬達狀態不是 5（故障狀態）時， ALM -OUT 輸出為 OFF。
[3] BUSY - OUT
當馬達激磁取消時， BUSY - OUT 輸出關閉。當馬達由驅動器激磁（供電）時，BUSY-OUT 輸出為 ON。
[4] VA - OUT
當馬達實際速度與指令速度之差小於參數“06-30 速度範圍（VA）”設定值時，VA-OUT 輸出 ON。
[5] EN - OUT
當馬達速度高於參數“06-31 EN-OUT 速度”設定值時，EN-OUT 輸出 ON。
[6] ALM -PULSE

<!-- page 13 -->
當有預防功能（警報）運作時，ALM-PULSE 輸出會產生與故障錯誤代碼相對應的脈衝。脈衝模式與 ALM-LED 相同。
例如，如果過載警報（錯誤代碼2）被激活，ALM-PULSE 將重複以下模式，直到警報重置。

<!-- fig doc_id=m1-um-zh page=13 id=p13-f1 kind=waveform -->
[圖] ALM-PULSE
one pattern
ON 30 msec
OFF 30 msec
ON 30 msec
OFF 30 msec
Silent (OFF) 210 msec
<!-- /fig -->

[7] BUSY-ALM - PULSE
正常操作期間，BUSY-ALM-PULSE 輸出以 BUSY-OUT 運作。
當警報產生時（保護功能啟動且馬達停止） ，BUSY-ALM-PULSE 輸出作為 ALM-PULSE 輸出。
[11] RUN - OUT
當馬達運轉中 RUN-OUT 為「ON」 ，
當馬達靜止，RUN-OU 為「OFF」
[12] DIR - OUT
當馬達處於 CW(FWD) 操作狀態時，DIR-OUT 輸出關閉。
當馬達處於 CCW(REV) 運作狀態時，DIR-OUT 輸出為 ON 。
當馬達不移動時，DIR-OUT 輸出保持最後狀態。
[15] VA - OUT2
作用與 VA-OUT 類似，但僅在指令速度不為 0 時有效。
[16] VA - EN - OUT
當馬達轉速低於參數「06-31 EN-OUT Speed」設定值時，VA-EN-OUT輸出關閉。
當馬達轉速大於參數「06-31 EN-OUT Speed」設定值時，VA-EN-OUT輸出動作。
[18] SAFETY - STOP - OUT
當異常發生時，可根據參數05-26/05-27觸發Fault Reaction機制，設定特定Alarm Code是否減速停止。
若有觸發Fault Reaction機制使警報較晚發生，SAFETY - STOP - OUT會先輸出ON。
當馬達狀態離開 5(FAULT)、6(WAIT) 或 9(STO) 時輸出為OFF。
[22/23] STO - OUT / STO - OUT - RETURN
當 STO1 與 STO2 都有通電時，驅動器脫離 STO，可以輸出動力。此時 STO - OUT 與 STO - OUT - RETURN 為斷路狀態。
當 STO1 或 STO2 有任一未通電時，驅動器進入 STO，禁止輸出動力，此時 STO - OUT 與 STO - OUT - RETURN 為短路狀態。

## 4. 操作
M1馬達驅動器可以透過直接 IO、RS485 或CANOpen進行控制，具體取決於控制模式和使用者設定。
### 4.1. 馬達狀態描述

| NO. | 馬達狀態 | 狀況 (參數M1/M2) | 電磁煞車輸出* 1 |
|---|---|---|---|
| 0 | STOP | 速度或Duty 模式(01-11/01-27=0 或1)，且簡易位置保持關閉(08-11=0 或1)。馬達停止時的狀態(S/S、FWD、REV 等信號為OFF)。 | 鎖住(不通電) |
| 2 | RUN | 速度或Duty 模式時，馬達運轉中。 | 釋放(通電) |
| 3 | BRAKE | 當BRAKE 為ON，馬達處於制動剎車狀態。<br>優先權低於FREE、FAULT、SERVO-OFF。 | 馬達停止前為釋放(通電)<br>馬達停止後鎖住(不通電) |
| 4 | FREE | 當FREE 為ON，馬達處於不激磁狀態。<br>優先權低於FAULT、SERVO-OFF。 | 釋放(通電) |
| 5 | FAULT | 有報警發生，馬達停止，不激磁。<br>優先權低於SERVO-OFF。 | FREE 為ON 時釋放(通電)<br>FREE 為OFF 時鎖住(不通電) |

<!-- page 14 -->
| NO. | 馬達狀態 | 狀況 (參數M1/M2) | 電磁煞車輸出* 1 |
|---|---|---|---|
| 6 | WAIT/INHIBIT (SERVO OFF) | 以下任一條件發生時，馬達不激磁，驅動器不輸出:<br>SERVO-ON 為OFF 且01-10/01-26 為1 或2(需要SERVO-ON 指令才使能)。<br>上電時若主電源(B+)低於低電壓保護電壓 ( 此狀況會發生在上電時 CTRL+給電, 但是B+沒給電 )。 | 01-10/01-26 為2 時釋放(通電)<br>01-10/01-26 為0 或1 且FREE為ON 時釋放(通電) |
| 7 | MOVING(SERVO ON) | 位置模式(01-11/01-27 為2 時)，且驅動器使能(SERVO-ON 為ON)。 | 釋放(通電) |
| 8 | SLIGHT-POSKEEPING | 簡易位置保持中，馬達以最大到50%額定輸出來保持位置。(當01-15/01-31 設定為2 時) | 釋放(通電) |
| 9 | STO | STO1/2任一未滿足時，馬達不激磁，驅動器不輸出: | 釋放(通電) |

* 1. 電磁煞車輸出：釋放=閉路，鎖定=開路。

### 4.2. 運行數據和扭力限制功能
運轉資料可用於設定馬達運轉的速度、輸出Duty（僅限Duty模式） 、扭力限制電流、加速度或減速度。
使用者可以在EEP中預設運作資料或在運作過程中透過通訊（RS232/RS485/CAN）設定RAM位址。
每個操作數據有 4 個數據，可以透過 D0、D1（輸入或指令）索引設定的操作數據編號來選擇。

| ID | 欄位名稱 | 暫存器（十六進位） / EEP | 暫存器（十六進位） / RAM | 描述 | 範圍 | 預設 | 生效 |
|---|---|---|---|---|---|---|---|
| 03-01 ~ 03-04 | M1 數位轉速No.0 ~ M1 數位轉速No.3 | 0300h ~ 0303h | 3F00h ~ 3F03h | 軸1用於數位控制轉速和位置控制的馬達速度。 | 60 ~ 10000 r/min | 3000 | A |
| 03-05 ~ 03-08 | M1 Duty No.0 ~ M1 Duty No.3 | 0304h ~ 0307h | 3F04h ~ 3F07h | 軸1用於Duty模式的馬達輸出Duty。 | 0 ~ 1000 (1=0.01%) | 100 | A |
| 03-09 ~ 03-12 | M1 數位轉矩限制No.0 ~ M1 數位轉矩限制No.3 | 0308h ~ 030Bh | 3F08h ~ 3F0Bh | 軸1 馬達轉矩限制。 | 0 ~ 2000 (1=0.01%) | 2000 | A |
| 04-01 ~ 04-04 | M1 數位加速時間No.0 ~ M1 數位加速時間No.3 | 0400h ~ 0403h[原印 0400h ~ 0404h，依同表 04-01~04-04 共 4 個 ID（同表 03-01~03-04 = 0300h~0303h）、04-05 起於 0404h 修正，同 R6] | 4000h ~ 4003h[原印 4000h ~ 4004h，依同表 04-01~04-04 共 4 個 ID（同表 03-01~03-04 = 0300h~0303h）、04-05 起於 0404h 修正，同 R6] | 軸1馬達加速時間。速度：0 到 3000 RPM<br>Duty：0 到 100.0 % | 100 ~ 15000 (1=1ms) | 1000 | A |
| 04-05 ~ 04-08[手冊不一致：p14 M1 數位減速時間與 p15 M1 數位緩加速時間都印 ID 04-05 ~ 04-08、位址 0404h ~ 0407h / 4004h ~ 4007h，本手冊未列 04-09 ~ 04-12。兩種讀法都成立，待工程部確認：(a) 減速時間照印 04-05 ~ 04-08 = 0404h ~ 0407h、緩加速時間為 04-09 ~ 04-12 = 0408h ~ 040Bh；(b) 緩加速時間照印 04-05 ~ 04-08 = 0404h ~ 0407h、減速時間為 04-09 ~ 04-12 = 0408h ~ 040Bh（同 LC1 通訊手冊與 DEV M2 編排）] | M1 數位減速時間No.0 ~ M1 數位減速時間No.3 | 0404h ~ 0407h | 4004h ~ 4007h | 軸1 馬達減速時間。速度：3000 至 0 RPM<br>Duty：100.0 至 0% | 100 ~ 15000 (1=1ms) | 1000 | A |

轉矩限制功能

| ID | 欄位名稱 | 暫存器（十六進位） / EEP | 暫存器（十六進位） / RAM | 描述 | 預設 | 生效 | 模式 |
|---|---|---|---|---|---|---|---|
| 03-13 | M1 轉矩限制堵轉Alarm | 030Ch | 3F0Ch | 馬達因為轉矩限制啟動時的保護設定。<br>*需搭配參數”05-15 過電流保護設定”使用。<br>05-15 Bit1 設定為0 時:<br>0: 持續輸出(不啟動保護)<br>1 ~ 65535: 輸出電流 > 轉矩限制的累積時間超過允許時間且堵轉超過此設定時間後啟動過載保護(單位ms)<br>05-15 Bit1 設定為1 時:<br>0: 轉矩限制啟動時即啟動過載保護<br>1 ~ 65535: 輸出電流 > 轉矩限制的累積時間超過允許時間且持續超過此設定時間後啟動過載保護(單位ms) | 3000 | C | S/D/P |
| 03-14 | M1超過轉矩限制允許時間 | 030Dh | 3F0Dh | 允許輸出電流超過轉矩限制值的時間(單位0.1sec) | 300 | C | S/D/P |

<!-- page 15 -->
| ID | 欄位名稱 | 暫存器（十六進位） / EEP | 暫存器（十六進位） / RAM | 描述 | 預設 | 生效 | 模式 |
|---|---|---|---|---|---|---|---|
| 03-15 | M1低於轉矩限制恢復時間 | 030Eh | 3F0Eh | 當輸出電流低於轉矩限制值此段時間後，轉矩限制機制解除(單位0.1sec) | 600 | C | S/D/P |

進階操作數據

| ID | 欄位名稱 | 暫存器（十六進位） / EEP | 暫存器（十六進位） / RAM | 描述 | 範圍 | 預設 | 生效 |
|---|---|---|---|---|---|---|---|
| 04-05~04-08[手冊不一致：p14 M1 數位減速時間與 p15 M1 數位緩加速時間都印 ID 04-05 ~ 04-08、位址 0404h ~ 0407h / 4004h ~ 4007h，本手冊未列 04-09 ~ 04-12。兩種讀法都成立，待工程部確認：(a) 減速時間照印 04-05 ~ 04-08 = 0404h ~ 0407h、緩加速時間為 04-09 ~ 04-12 = 0408h ~ 040Bh；(b) 緩加速時間照印 04-05 ~ 04-08 = 0404h ~ 0407h、減速時間為 04-09 ~ 04-12 = 0408h ~ 040Bh（同 LC1 通訊手冊與 DEV M2 編排）] | M1數位緩加速時間No.0~M1數位緩加速時間No.3 | 0404h ~ 0407h | 4004h ~ 4007h | 軸1速度控制時，S曲線設定。加速度變化時間。<br>(位置控制無效) | 1 ~ 15000<br>(1=1ms)<br>設為1時無效 | 1 | A |
| 04-13~04-16 | M1數位緩減速時間No.0~M1數位緩減速時間No.3 | 040Ch ~ 040Fh | 400Ch ~ 400Fh | 軸1速度控制時，S曲線設定。減速度變化時間。<br>(位置控制無效) | 設為1時無效 | 1 | A |

### 4.3. 控制模式設定
有3種控制模式（速度模式、Duty模式、位置模式），可透過參數選擇。
#### 4.3.1. 控制方式設定參數

| ID | 欄位名稱 | 暫存器（十六進位） / EEP | 暫存器（十六進位） / RAM | 描述 | 預設 | 生效 | 模式 |
|---|---|---|---|---|---|---|---|
| 01-11 | M1 控制模式 | 010Ah | 3D0Ah | 0：速度（閉環）<br>1：Duty（開環）<br>2：位置（Multi-drive） | 0 | C | S/D/P |
| 01-12 | M1 Duty /速度OP 模式 | 010Bh | 3D0Bh | Duty和速度運行模式（命令來源選擇） 。<br>0 ：A0X/A1X（類比輸入）<br>1 ：數位（參數控制）<br>2 ：XH0 PFM（脈衝頻率）<br>3 ：XH0 PWM<br>4 ：Multi-Drive Lite<br>5 ：類比訊號油門<br>6 ：脈波訊號油門<br>7: A0X/Digital切換(僅適用於速度模式) | 0 | C | D/P |

控制模式設定方法
- 步驟1：設定參數「01-11 M1 控制模式」 。
- 步驟2：設定參數「01-12 M1 Duty/Speed OP mode」（僅適用於速度和Duty模式） 。

### 4.4. 速度模式
以馬達轉速作為主要運轉資料來控制馬達。
#### 4.4.1. 使用速度模式的參數設定
- 參數“01-11 M1 控制模式”設定為 0。
- 根據要使用的命令來源設定參數「01-12 M1 Duty/Speed OP mode」 。

速度模式指令參數

| ID | 欄位名稱 | 暫存器（十六進位） / EEP | 暫存器（十六進位） / RAM | 描述 | 預設 | 生效 | 模式 |
|---|---|---|---|---|---|---|---|
| 02-01 | 調速上限 | 0200h | 3E00h | 僅當參數 01-12 / 01-28 為 0,2 或 3 時有效。<br>100~10,000 r/min。 | 3000 | C | S |
| 02-02 | 調速上限[手冊不一致：02-02 在 p15 參數表印「調速上限」，p16 本文為「調速下限」；各處照原文保留] | 0201h | 3E01h | 僅當參數 01-12 / 01-28 為 0,2 或 3 時有效。<br>編碼器：1～10000 r/min<br>HALL：60～10000 r/min | 85 | C | S |

<!-- page 16 -->
| ID | 欄位名稱 | 暫存器（十六進位） / EEP | 暫存器（十六進位） / RAM | 描述 | 預設 | 生效 | 模式 |
|---|---|---|---|---|---|---|---|
| 02-09 | 類比輸入範圍 | 0208h | 3E08h | 0 ：0 ~ 5V<br>1 ：0 ~ 10V | 0 | C | S/D |
| 02-10 | 外部指令訊號增益（控制輸入增益） | 0209h | 3E09h | 僅當參數 01-12 / 01-28 為 0,2 或 3 時有效。<br>(單位r/min)<br>電壓調速0 ~ 10,000 r/min(100%) per V<br>PFM 調速0 ~ 10,000 r/min(100%) per 200Hz<br>PWM 調速0 ~ 10,000 r/min(100%) per 10% | 708 | C | S/D |
| 02-11 | 外部命令訊號OFFSET（控制輸入偏移） | 020Ah | 3E0Ah | 僅當參數01-12 / 01-28 為0,2或3時有效。<br>外部調整信號電壓/PFM/PWM 的OFFSET。<br>(單位: 0.01V / 2Hz / 0.1%) | 10 | C | S/D |
| 02-12 | 外部指令訊號OFFSET對應的轉速（偏移轉速）[原印 「OFFSET對英」「偏移轉素」，依同欄下一行「OFFSET對應轉速」修正] | 020Bh | 3E0Bh | 僅當參數 01-12 / 01-28 為 0,2 或 3 時有效。<br>外部調整信號OFFSET對應轉速(單位r/min) | 85 | C | S/D |
| 02-25 | 油門類型 | 0218h | 3E18h | 0: Single-ended<br>1: Single-ended reverse<br>2: Wig-wag<br>3: Wig-wag reverse<br>4: Unipolar | 0 | C | S/D |

#### 4.4.2. 速度運轉模式（ OP模式 ）

| 01-12 / 01-28 M1/M2 OP模式 | 速度 | 加速時間 | 減速時間 | 扭力限制 |
|---|---|---|---|---|
| 0 | A0X類比輸入 | 透過操作資料RAM暫存器（可以根據D0/D1輸入選擇資料編號） 。 | 透過操作資料RAM暫存器（可以根據D0/D1輸入選擇資料編號） 。 | 透過操作資料RAM暫存器（可以根據D0/D1輸入選擇資料編號） 。 |
| 1 | 透過操作資料RAM寄存器。 | 透過操作資料RAM暫存器（可以根據D0/D1輸入選擇資料編號） 。 | 透過操作資料RAM暫存器（可以根據D0/D1輸入選擇資料編號） 。 | 透過操作資料RAM暫存器（可以根據D0/D1輸入選擇資料編號） 。 |
| 2 | X0 PFM（脈衝頻率） 。 | 透過操作資料RAM暫存器（可以根據D0/D1輸入選擇資料編號） 。 | 透過操作資料RAM暫存器（可以根據D0/D1輸入選擇資料編號） 。 | 透過操作資料RAM暫存器（可以根據D0/D1輸入選擇資料編號） 。 |
| 3 | X0 PWM | 透過操作資料RAM暫存器（可以根據D0/D1輸入選擇資料編號） 。 | 透過操作資料RAM暫存器（可以根據D0/D1輸入選擇資料編號） 。 | 透過操作資料RAM暫存器（可以根據D0/D1輸入選擇資料編號） 。 |
| 4 | Multi-drive Lite JG 指令 | 透過操作資料RAM暫存器（可以根據D0/D1輸入選擇資料編號） 。 | 透過操作資料RAM暫存器（可以根據D0/D1輸入選擇資料編號） 。 | 透過操作資料RAM暫存器（可以根據D0/D1輸入選擇資料編號） 。 |
| 5 | A0X 作為油門類比輸入<br>油門類型可透過參數「02-25 油門類型」設定。 | 透過操作資料RAM暫存器（可以根據D0/D1輸入選擇資料編號） 。 | 透過操作資料RAM暫存器（可以根據D0/D1輸入選擇資料編號） 。 | 透過操作資料RAM暫存器（可以根據D0/D1輸入選擇資料編號） 。 |
| 6 | X0 作為油門脈衝輸入<br>油門類型可透過參數「02-25 油門類型」設定。 | 透過操作資料RAM暫存器（可以根據D0/D1輸入選擇資料編號） 。 | 透過操作資料RAM暫存器（可以根據D0/D1輸入選擇資料編號） 。 | 透過操作資料RAM暫存器（可以根據D0/D1輸入選擇資料編號） 。 |
| 7 | 第0段轉速根據A0X<br>第1.2.3段轉速根據數位轉速 | 透過操作資料RAM暫存器（可以根據D0/D1輸入選擇資料編號） 。 | 透過操作資料RAM暫存器（可以根據D0/D1輸入選擇資料編號） 。 | 透過操作資料RAM暫存器（可以根據D0/D1輸入選擇資料編號） 。 |

OP模式 0（類比）
當OP 模式為 0 時，指令速度由 A0X 的類比量輸入設定。
Command_speed [RPM]= ( Vin – V_threshold ) * control_input_gain + speed_low_threshold
Vin是A0X [V] 的電壓。
ID: 02-11 ID:02-10 ID:02-12
注意 如果指令速度超出參數「02-01 調速上限或 02-02 調速下限」設定的極限值，則設定為極限值。
OP模式 1（數位運算資料）
當OP模式為1時，命令速度由操作資料暫存器設定。
編號可以輸入D0/D1來選擇。

| D1 | D0 | DATA NO. | ID | 欄位名稱 | EEP | RAM |
|---|---|---|---|---|---|---|
| OFF | OFF | 0 | 03-01 | M1 轉速 No.0 | 0300h | 3F00h |
| OFF | ON | 1 | 03-02 | M1 轉速 No.1 | 0301h | 3F01h |
| ON | OFF | 2 | 03-03 | M1 轉速 No.2 | 0302h | 3F02h |
| ON | ON | 3 | 03-04 | M1 轉速 No.3 | 0303h | 3F03h |

OP 模式 2 (PFM)
當OP模式為2時，指令速度由輸入X0 的脈衝頻率設定。
輸入脈衝將首先被映射為虛擬電壓( Vin_v )。然後，虛擬電壓將用於映射到命令速度。
Vi n_v =脈衝頻率[ Hz ] * 0.005 [V]
Command_speed [RPM]= ( Vin _v – V_threshold ) * control_input_gain + speed_low_threshold
ID: 02-11 ID:02-10 ID:02-12

<!-- page 17 -->
pulse_freq是來自 X0 的脈衝訊號頻率 [單位=Hz] 。
文_v 是映射的虛擬電壓[V]。
注意 如果指令速度超出參數「02-01 最大速度或 02-02 最小速度」設定的極限值，則設定為極限值。
OP 模式 3（PWM Duty）
當OP模式為3時，指令速度由來自輸入X0的PWM Duty設定。
PWM將首先被映射為虛擬電壓值 ( Vin_v )。然後，虛擬電壓將用於映射到命令速度。
Vin_v = pwm_Duty[ % ] * 0. 1 [V]
Command_speed [RPM]= ( Vin _v – V_threshold ) * control_input_gain + speed_low_threshold
ID: 02-11 ID:02-10 ID:02-12
pwm_duty是來自X0 的pwmDuty訊號頻率[單位=1%]。
文_v 是映射的虛擬電壓[V]。
注意 如果指令速度超出參數「02-01 最大速度或02-02 最小速度」設定的極限值，則設定為極限值。
OP 模式 4（Multi-drive Lite）
當OP 模式為 4 時，指令速度由Multi-drive lite 指令「JG」中的通訊設定。
注意有關Multi-drive lite的更多詳細信息，請參閱文件“M1-COMM_UM-01-S0686”中的“5.
OP 模式 5（類比油門）
當OP 模式為 5 時，指令速度由來自 A0X（M1）和 A1X（M2）的類比油門訊號設定。
油門類型可透過參數「02-25 油門類型」設定。

| ID | 欄位名稱 | 暫存器（十六進位） / EEP | 暫存器（十六進位） / RAM | 描述 | 預設 | 生效 | 生效[手冊疑似錯誤：表頭錯誤（照印）] |
|---|---|---|---|---|---|---|---|
| 02-25 | 油門類型 | 0218h | 3E18h | 0: Single-ended<br>1: Single-ended reverse<br>2: Wig-wag<br>3: Wig-wag reverse<br>4: Unipolar | 0 | C | S/D |

<!-- fig doc_id=m1-um-zh page=17 id=p17-f1 kind=waveform -->
[圖] 油門類型0：Single-ended
Command speed [RPM]
ID: 02-01 Max Speed
Throttle Map V = ( Vmax + Vmin ) / 2
ID: 02-02 Min Speed
ID: 02-11 speed low threshold (Vmin)
ID: 02-26 Throttle Max (Vmax)
Vin [V]
Throttle Map command speed = ( Vmax - Vmin ) * Throttle_Map + speed_low_threshold
<!-- /fig -->

油門類型1：Single-ended reverse

<!-- page 18 -->
<!-- fig doc_id=m1-um-zh page=18 id=p18-f1 kind=waveform -->
[圖] 油門類型1：Single-ended reverse
Command speed [RPM]
ID: 02-01 Max Speed
Throttle Map V = ( Vmax + Vmin ) / 2
ID: 02-02 Min Speed
Throttle Map command speed = ( Vmax - Vmin ) * Throttle_Map + speed_low_threshold
ID: 02-11 speed low threshold (Vmin)
ID: 02-26 Throttle Max (Vmax)
Vin [V]
<!-- /fig -->

油門類型 2（ Wig-wag ）/3（Wig-wag reverse）/4（Unipolar）

| 油門類型 | 命令方向 | 指令速度 |
|---|---|---|
| 2 （Wig-wag） | Vin < V_neutral : CW<br>Vin > V neutral : CCW | 參見下圖。 |
| 3 （Wig-wag reverse） | Vin < V_neutral : CW<br>Vin > V neutral : CCW | 參見下圖。 |
| 4 （Unipolar） | Set by CCW/CW input. | 參見下圖。 |

V_neutral [V]= ( V_threshold + Throttle_max )
ID: 02-11 ID:02-26

<!-- fig doc_id=m1-um-zh page=18 id=p18-f2 kind=waveform -->
[圖] 油門類型 2（ Wig-wag ）/3（Wig-wag reverse）/4（Unipolar）
Command speed [RPM]
ID: 02-01 Max Speed
ID: 02-02 Min Speed
MinB
MaxT
Throttle Map V = ( MaxB + MinB ) / 2
Throttle Map V = ( MaxT + MinT ) / 2
MaxB
MinT
Throttle Map command speed = ( Vmax - Vmin ) * Throttle_Map + speed_low_threshold
ID: 02-11 speed low threshold (Vmin)
ID: 02-26 Throttle Max (Vmax)
ID: 02-28 Throttle DeadBand
Vin [V]
<!-- /fig -->

OP 模式 6（脈衝油門）
當OP模式為6時，指令速度由來自X0的脈衝長度設定。
脈衝長度首先被映射為虛擬電壓值（ Vin_v ）。然後，虛擬電壓將用於映射到命令速度。
注意建議將參數「02-25 油門類型」設定為 2（Wig-wag）或 3（wig-wag reverse），以實現脈衝輸入控制的中立和方向控制功能。
訊號的脈衝長度。

<!-- fig doc_id=m1-um-zh page=18 id=p18-f3 kind=waveform -->
[圖] 訊號的脈衝長度。
Voltage
On Length
Neutral length: 1.5ms
Max length: 2.0ms
Min length: 1.0ms
On Length
On Length
Time
<!-- /fig -->

將脈衝長度映射為虛擬電壓 ( Vin_v )

<!-- page 19 -->
<!-- fig doc_id=m1-um-zh page=19 id=p19-f1 kind=waveform -->
[圖] 將脈衝長度映射為虛擬電壓 ( Vin_v )
Vin_v
10V
0V
ID: 02-30 Throttle Pulse Min
ID: 02-29 Throttle Pulse Max
On Length
Command speed [RPM]
Throttle Map command speed = ( Vmax - Vmin ) * Throttle_Map + speed_low_threshold
ID: 02-01 Max Speed
MinB
MaxT
Throttle Map V = ( MaxB + MinB ) / 2
Throttle Map V = ( MaxT + MinT ) / 2
ID: 02-02 Min Speed
MaxB
MinT
ID: 02-11 speed low threshold (Vmin)
ID: 02-26 Throttle Max (Vmax)
ID: 02-28 Throttle DeadBand
Vin [V]
<!-- /fig -->

如果參數「02-25 油門類型」為 2 或 3，指令速度設定圖與wig-wag / wig-wag reverse類型相同。
OP 模式 7（A0X/Digital切換）

| Digital Num | 目標轉速來源 | 其他運轉資料 | 備註 |
|---|---|---|---|
| 0 | A0X | 數位運轉資料 |  |
| 1 | 數位轉速第1段 | 數位運轉資料 |  |
| 2 | 數位轉速第2段 | 數位運轉資料 |  |
| 3 | 數位轉速第3段 | 數位運轉資料 |  |

### 4.5. Duty模式
使用輸出Duty %作為控制馬達的主要運轉資料。
#### 4.5.1. 使用Duty模式的參數設定
- 參數“01-11 M1 控制模式”設定為1
- 根據要使用的命令來源設定參數「01-12 M1 Duty/Speed OP mode」 。
工作模式指令參數

| ID | 欄位名稱 | 暫存器（十六進位） / EEP | 暫存器（十六進位） / RAM | 描述 | 預設 | 生效 | 模式 |
|---|---|---|---|---|---|---|---|
| 02-07 | Duty上限 | 0206h | 3E06h | 僅當參數 01-12 為 0,2 或 3 時有效。 | 1000 | C | D |
| 02-08 | Duty下限 | 0207h | 3E07h | 僅當參數 01-12 為 0,2 或 3 時有效。 | 0 | C | D |
| 02-09 | 類比輸入範圍 | 0208h | 3E08h | 0 ：0 ~ 5V （4.8 VDC ）<br>1 ：0 ~ 10V（9.8 VDC） | 0 | C | S/D |
| 02-10 | 外部指令訊號增益（控制輸入增益） | 0209h | 3E09h | 僅當參數 01-12 為 0,2 或 3 時有效。<br>(單位：r/min)<br>電壓調速0 ~ 10,000 r/min(100%) per V<br>PFM 調速0 ~ 10,000 r/min(100%) per 200Hz<br>PWM 調速0 ~ 10,000 r/min(100%) per 10% | 708 | C | S/D |
| 02-11 | 外部命令訊號OFFSET（控 | 020Ah | 3E0Ah | 僅當參數 01-12 為0,2或3時有效。 | 10 | C | S/D |

<!-- page 20 -->
| ID | 欄位名稱 | 暫存器（十六進位） / EEP | 暫存器（十六進位） / RAM | 描述 | 預設 | 生效 | 模式 |
|---|---|---|---|---|---|---|---|
| 02-11 | 外部命令訊號OFFSET（控制輸入偏移） | 020Ah | 3E0Ah | 外部調整信號電壓/PFM/PWM 的OFFSET。<br>(單位: 0.01V / 2Hz / 0.1%) |  |  |  |
| 02-12 | 外部指令訊號OFFSET對應的轉速（偏移速度）[原印 「OFFSET對英」，依 p16 同列說明「OFFSET對應轉速」修正] | 020Bh | 3E0Bh | 僅當參數 01-12 為 0,2 或 3 時有效。<br>(單位：r/min) | 85 | C | S/D |
| 02-25 | 油門類型 | 0218h | 3E18h | 0: Single-ended<br>1: Single-ended reverse<br>2: Wig-wag<br>3: Wig-wag reverse<br>4: Unipolar | 0 | C | S/D |

#### 4.5.2. Duty運作模式（ OP模式 ）

| 01-12 / 01-28 M1/M2 OP模式 | Duty | 加速時間 | 減速時間 | 扭力限制 |
|---|---|---|---|---|
| 0 | A0X類比輸入 | 透過操作資料RAM暫存器（可以根據D0/D1輸入選擇資料編號） 。 | 透過操作資料RAM暫存器（可以根據D0/D1輸入選擇資料編號） 。 | 透過操作資料RAM暫存器（可以根據D0/D1輸入選擇資料編號） 。 |
| 1 | 透過操作資料RAM寄存器。 | 透過操作資料RAM暫存器（可以根據D0/D1輸入選擇資料編號） 。 | 透過操作資料RAM暫存器（可以根據D0/D1輸入選擇資料編號） 。 | 透過操作資料RAM暫存器（可以根據D0/D1輸入選擇資料編號） 。 |
| 2 | X0 PFM（脈衝頻率） 。 | 透過操作資料RAM暫存器（可以根據D0/D1輸入選擇資料編號） 。 | 透過操作資料RAM暫存器（可以根據D0/D1輸入選擇資料編號） 。 | 透過操作資料RAM暫存器（可以根據D0/D1輸入選擇資料編號） 。 |
| 3 | X0 PWM | 透過操作資料RAM暫存器（可以根據D0/D1輸入選擇資料編號） 。 | 透過操作資料RAM暫存器（可以根據D0/D1輸入選擇資料編號） 。 | 透過操作資料RAM暫存器（可以根據D0/D1輸入選擇資料編號） 。 |
| 4 | Multi-drive Lite JG 指令 | 透過操作資料RAM暫存器（可以根據D0/D1輸入選擇資料編號） 。 | 透過操作資料RAM暫存器（可以根據D0/D1輸入選擇資料編號） 。 | 透過操作資料RAM暫存器（可以根據D0/D1輸入選擇資料編號） 。 |
| 5 | A0X 作為油門類比輸入<br>油門類型可透過參數「02-25 油門類型」設定。 | 透過操作資料RAM暫存器（可以根據D0/D1輸入選擇資料編號） 。 | 透過操作資料RAM暫存器（可以根據D0/D1輸入選擇資料編號） 。 | 透過操作資料RAM暫存器（可以根據D0/D1輸入選擇資料編號） 。 |
| 6 | X0 作為油門脈衝輸入<br>油門類型可透過參數「02-25 油門類型」設定。 | 透過操作資料RAM暫存器（可以根據D0/D1輸入選擇資料編號） 。 | 透過操作資料RAM暫存器（可以根據D0/D1輸入選擇資料編號） 。 | 透過操作資料RAM暫存器（可以根據D0/D1輸入選擇資料編號） 。 |

OP 模式 0（類比）
當OP 模式為 0 時，指令Duty由來自 A0 X（對於 M1）和A1 X（對於 M2）的類比輸入設定。
指令Duty [0.1%] 是 Vin min 和 Vin max 到Duty最小值和Duty最大值的線性映射。

<!-- fig doc_id=m1-um-zh page=20 id=p20-f1 kind=waveform -->
[圖] OP 模式 0（類比）
Command duty [0.1%]
ID: 02-07 Duty Max
ID: 02-08 Duty Min
ID: 02-11 speed low threshold (Vmin)
ID: 02-09 Analog input range = 0 ( 4.8V )
ID: 02-09 Analog input range = 1 ( 9.8V )
Vin [V]
<!-- /fig -->

OP模式 1（數位運算資料）
當OP 模式為1 時，命令職責由操作資料暫存器設定。
編號可以輸入D0/D1來選擇。

| D1 | D0 | NO. | ID | 欄位名稱 | 範圍[單位] | EEP | RAM |
|---|---|---|---|---|---|---|---|
| OFF | OFF | 0 | 03-05 | M1 Duty No.0 | 0 to 1000 [0.1%] | 0304h | 3F04h |
| OFF | ON | 1 | 03-06 | M1 Duty No.1 | 0 to 1000 [0.1%] | 0305h | 3F05h |
| ON | OFF | 2 | 03-07 | M1 Duty No.2 | 0 to 1000 [0.1%] | 0306h | 3F06h |
| ON | ON | 3 | 03-08 | M1 Duty No.3 | 0 to 1000 [0.1%] | 0307h | 3F07h |

OP 模式 2 (PFM)
當OP模式為2時，指令Duty由輸入X0 的脈衝頻率設定。
輸入脈衝將首先被映射為虛擬電壓值( Vin_v )。然後，虛擬電壓將用於映射到命令Duty。
Vin_v =脈衝頻率[ Hz ] * 0.005 [V]
例如，脈衝頻率= 2000Hz， Vin_v = 2000 * 0.005 = 10V
pulse_freq是來自 X0 的脈衝訊號頻率 [單位=Hz] 。
文_v 是映射的虛電壓[V]。
指令Duty [0.1%] 與 Vin min 和 Vin max 到Duty最小值和Duty最大值的線性映射相同。

<!-- page 21 -->
<!-- fig doc_id=m1-um-zh page=21 id=p21-f1 kind=waveform -->
[圖] OP 模式 2 (PFM)
Command duty [0.1%]
ID: 02-07 Duty Max
ID: 02-08 Duty Min
ID: 02-11 speed low threshold (Vmin)
ID: 02-09 Analog input range = 0 ( 4.8V )
ID: 02-09 Analog input range = 1 ( 9.8V )
Vin [V]
<!-- /fig -->

OP 模式 3（PWM Duty）
當OP模式為3時，指令Duty由來自輸入X0 的PWM Duty設定。
PWM將首先被映射為虛擬電壓值 ( Vin_v )。然後，虛擬電壓將用於映射到命令Duty。
Vin_v = pwm_Duty[ % ] * 0.1 [V]
例如， pwm_duty = 100%， Vin_v = 100 * 0.1 = 10V
pwm_duty是來自X0 的pwmDuty訊號頻率[單位=1%]。
文_v 是映射的虛擬電壓[V]。
指令Duty [0.1%] 與 Vin min 和 Vin max 到Duty最小值和Duty最大值的線性映射相同。

<!-- fig doc_id=m1-um-zh page=21 id=p21-f2 kind=waveform -->
[圖] OP 模式 3（PWM Duty）
Command duty [0.1%]
ID: 02-07 Duty Max
ID: 02-08 Duty Min
ID: 02-11 speed low threshold (Vmin)
ID: 02-09 Analog input range = 0 ( 4.8V )
ID: 02-09 Analog input range = 1 ( 9.8V )
Vin [V]
<!-- /fig -->

OP 模式 4（Multi-drive Lite）
當OP 模式為 4 時，指令Duty由Multi-drive lite 指令「JG」中的通訊設定。
注意有關Multi-drive lite的更多詳細信息，請參閱文件“M1-COMM_UM-01-S0686”中的“5.
OP 模式 5（類比油門）
當OP 模式為 5 時，指令Duty由來自 A0X 的類比油門訊號設定。
油門類型可透過參數「02-25 油門類型」設定。

| ID | 欄位名稱 | 暫存器（十六進位） / EEP | 暫存器（十六進位） / RAM | 描述 | 預設 | 生效 | 模式 |
|---|---|---|---|---|---|---|---|
| 02-25 | 油門類型 | 0218h | 3E18h | 0: Single-ended<br>1: Single-ended reverse<br>2: Wig-wag<br>3: Wig-wag reverse<br>4: Unipolar | 0 | C | S/D |

<!-- fig doc_id=m1-um-zh page=21 id=p21-f3 kind=waveform -->
[圖] 油門類型0：Single-ended
Command duty [0.1%]
Throttle Map command duty = ( Duty Max - Duty Min ) * Throttle_Map + Duty Min
ID: 02-07 Duty Max
Throttle Map V = ( Vmax + Vmin ) / 2
ID: 02-08 Duty Min
ID: 02-11 speed low threshold (Vmin)
ID: 02-26 Throttle Max (Vmax)
Vin [V]
<!-- /fig -->

油門型1：Single-ended reverse

<!-- page 22 -->
<!-- fig doc_id=m1-um-zh page=22 id=p22-f1 kind=waveform -->
[圖] 油門型1：Single-ended reverse
Command duty [0.1%]
ID: 02-07 Duty Max
ID: 02-08 Duty Min
Throttle Map command duty = ( Duty Max - Duty Min ) * Throttle_Map + Duty Min
Throttle Map V = ( Vmax + Vmin ) / 2
ID: 02-11 speed low threshold (Vmin)
ID: 02-26 Throttle Max (Vmax)
Vin [V]
<!-- /fig -->

油門類型 2（ Wig-wag ）/ 3（Wig-wag reverse）/ 4（Unipolar）

| 節流閥類型 | 命令方向 | 指令速度 |
|---|---|---|
| 2 (Wig-wag) | Vin < V_neutral : CW<br>Vin > V neutral : CCW | 參見下圖。 |
| 3 (Wig-wag reverse) | Vin < V_neutral : CW<br>Vin > V neutral : CCW | 參見下圖。 |
| 4 (unipolar) | 透過 CCW/CW input. | 參見下圖。 |

V_neutral [V]= ( V_threshold + Throttle_max )

ID: 02-11 ID:02-26

<!-- fig doc_id=m1-um-zh page=22 id=p22-f2 kind=waveform -->
[圖] 油門類型 2（ Wig-wag ）/ 3（Wig-wag reverse）/ 4（Unipolar）
Command duty [0.1%]
ID: 02-07 Duty Max
Throttle Map command duty = ( Duty Max - Duty Min ) * Throttle_Map + Duty Min
MinB
MaxT
Throttle Map V = ( MaxB + MinB ) / 2
Throttle Map V = ( MaxT + MinT ) / 2
ID: 02-08 Duty Min
MaxB
MinT
ID: 02-11 speed low threshold (Vmin)
ID: 02-26 Throttle Max (Vmax)
ID: 02-28 Throttle DeadBand
Vin [V]
<!-- /fig -->

OP 模式 6（脈衝油門）
當OP 模式為 6 時，指令Duty由來自 X0 的脈衝長度設定。
脈衝長度首先被映射為虛擬電壓值（ Vin_v ）。然後，虛擬電壓將用於映射到命令Duty。
注意建議將參數「02-25 油門類型」設定為 2（Wig-wag）或 3（Wig-wag reverse） ，以實現脈衝輸入控制的中立和方向控制功能。

<!-- fig doc_id=m1-um-zh page=22 id=p22-f3 kind=waveform -->
[圖] 訊號的脈衝長度。
Voltage
On Length
Neutral length: 1.5ms
Max length: 2.0ms
Min length: 1.0ms
On Length
On Length
<!-- /fig -->

<!-- fig doc_id=m1-um-zh page=22 id=p22-f4 kind=waveform -->
[圖] 將脈衝長度映射為虛電壓 ( Vin_v )
Vin_v
10V
0V
ID: 02-30 Throttle Pulse Min
ID: 02-29 Throttle Pulse Max
On Length
<!-- /fig -->

如果參數「02-25 油門類型」為 2 或 3，指令速度設定圖與wig-wag / Wig-wag reverse類型相同。

<!-- page 23 -->
<!-- fig doc_id=m1-um-zh page=23 id=p23-f1 kind=waveform -->
[圖] 指令速度設定圖
Command duty [0.1%]
Throttle Map command duty = ( Duty Max - Duty Min ) * Throttle_Map + Duty Min
ID: 02-07 Duty Max
MinB
MaxT
Throttle Map V = ( MaxB + MinB ) / 2
Throttle Map V = ( MaxT + MinT ) / 2
ID: 02-08 Duty Min
MaxB
MinT
ID: 02-11 speed low threshold (Vmin)
ID: 02-26 Throttle Max (Vmax)
ID: 02-28 Throttle DeadBand
Vin [V]
<!-- /fig -->

### 4.6. 位置（Multi-drive）模式
使用Multi-drive協定來控制馬達的速度和位置。
Multi-drive是基於Modbus協定的客製化功能碼的RS485協定。
透過Multi-drive，可以在一條訊息中控制多達 4 個不同的驅動器進行不同的操作，以減少通訊延遲。並且每個驅動器都可以按順序響應。
多驅動器支援連續（高速）和定位運作。
注意 使用多驅動器時，M2 ID 為 M1 ID +1。
筆記 僅編碼器型號支援Multi-drive協定。
#### 4.6.1. 使用Duty模式的參數設定
[手冊疑似錯誤：PDF 複製錯誤（notes）]
- 參數「01-11 M1 控制模式」設定為2
注意有關Multi-drive的更多詳細信息，請參閱文檔“M1-COMM_UM-01-S0686”中的“ 4 ．
## A1 - 警報
當警報產生時，驅動器啟動保護功能，並切斷馬達電源（如果不受其他外力影響，馬達自由停車） 。
ALM-OUT 變成 ON，ALM-LED 閃爍（警報類型可以透過警報代碼或 ALM-LED 的閃爍次數來確認） 。
在重設警報之前，請務必消除警報原因以確保安全，並執行以下操作之一以重設警報。
將 ALM-RST 關閉 0.5 秒以上，然後再開啟 0.5 秒，然後再次關閉。
重新啟動電源。重新啟動電源時，請關閉電源至少 30 秒或直到 PWR LED 熄滅，然後再次開啟電源。
注意 有些警報只能透過重新上電才能重置
注意 如果驅動器操作指令為 ON（例如 START/STOP、FWD、REV 輸入為 ON），則警報無法重設。請將所有操作命令設為OFF後再重置警報。

警報錯誤代碼暫存器

| 頻道 | 動態數據 | 監測數據 |
|---|---|---|
| M1 | 0003h | 4601h |

警報指示燈
ALM-LED 的閃爍次數指示警報錯誤代碼。

| LED 狀態 | 錯誤碼 | 保護功能 | 說明 |
|---|---|---|---|
| 閃爍1次 | 1 | 過電流 | 驅動器輸出電流過大(硬體保護)。過載堵轉。 |
| 閃爍2次 | 2 | 過負載 | 施加負載超過額定負載5秒以上。<br>施加附載超過轉矩限制X秒以上。(X因參數設定而不同)。 |
| 閃爍3次 | 3 | 馬達回授訊號錯誤 | 霍爾或Encoder訊號異常或未連接。 |
| 閃爍4次 | 4 | 過電壓 | 電源輸入電壓高過驅動器可接受的上限。可能為剎車回生電壓造成。 |
| 閃爍5次 | 5 | 低電壓 | 電源輸入電壓低於驅動器可接受的下限。 |
| 閃爍6次 | 6 | 驅動器過溫 | 驅動器的溫度高於可承受的上限。 |
| 閃爍7次 | 7 | 起動失敗 | 馬達無法起動。馬達動力UVW連接不良。 |
| 閃爍8次 | 8 | EEP資料錯誤 | EEP內部資料錯誤(無法使用ALM-RST解除)。 |

<!-- page 24 -->
| LED 狀態 | 錯誤碼 | 保護功能 | 說明 |
|---|---|---|---|
| 閃爍10次 | 10 | 馬達過溫 | 馬達溫度過高(馬達過溫輸入端子為作動狀態)。 |
| 閃爍12次 | 12 | 過速度 | 馬達轉速超過所設定的上限。 |
| 閃爍13次 | 13 | Encoder錯誤 | (1) Encoder未連接，無法使用ALM-RST解除。<br>(2) Encoder位置超過範圍(Overflow)。使用ALM-RST解除前須先下CS指令重置當前的位置。 |
| 閃爍14次 | 14 | 初期運轉禁止 | FWD輸入或REV輸入為作動時，重新接入主電源。 |
| 閃爍15次 | 15 | 外部停止 | EXT-ERROR輸入信號為作動狀態。 |
| 閃爍20次 | 20 | 霍爾序列錯誤 | 霍爾序列參數設定錯誤。 |
| 閃爍21次 | 21 | 通訊指令錯誤 | CAN BUS 或 RS485 通訊逾時。 |
| 閃爍22次 | 22 | 參數設定錯誤 | 參數設定值錯誤。 |
| 快速閃爍 | - | STO | STO1 or 2未滿足 |

## 修訂記錄

| 版本 | 日期 | 評論 |
|---|---|---|
| 1.0 | 20250205 | Preliminary |
