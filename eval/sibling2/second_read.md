# dev_sibling2 第二讀者核對（2026-12-08）

方法：24 題逐題把 `gold` 與 `trap` 頁面從原始 PDF 轉成圖片，用眼睛讀印出的值；文字層（`pdftotext`）只用來輔助 CIA402 的動作流程。PDF 頁碼與 corpus 的 `<!-- page N -->` 一致（頁尾「Page N of M」已核對）。沒有讀 sealed、`gpu_job/`、`reviews/`、產品程式；沒有改任何檔案，只寫這一份。

結論統計：OK 21、答案鍵要改 2（ds3-017、ds3-018，輕微）、題目有歧義 1（ds3-014）、手冊問題 0（部分 OK 題附手冊或 corpus 小問題，見後段）。

| id | 結論 | PDF 頁 | 說明 |
|---|---|---|---|
| ds3-001 | OK | AFS-SpecSheet-EN p10（trap p9） | p10 標題「SINK Connection – Digital input with external 24VDC」，內文「To use external 24VDC, set SW1-1 to OFF.」，圖上 DIP 標「SW1-1:OFF」。p9 標題「with internal 5V」，「set SW1-1 to ON」，圖標「SW1-1:ON」。條件（SINK + 外部 24 V）只選到 p10。p11 SOURCE 圖也是 OFF，不影響答案。 |
| ds3-002 | OK | AFS p11（trap p10） | p11（SOURCE – external 24VDC）圖上 R1 串在 CN8 pin 6「Y1- [BUSY-OUT]」與 pin 8「Y2- [ALM-OUT]」；p10（SINK 24VDC）R1 在 pin 5「Y1+」與 pin 7「Y2+」，p9 也是 Y1+。答案 Y1-／trap Y1+ 與圖一致。註：R1 屬輸出側，題目用輸入邏輯（SOURCE）來選圖，工程師仍會選到 p11，不構成歧義。 |
| ds3-003 | OK | DEV-UserManual-EN p9 | CN8 表：4 VCC_5V「5V supply for communication (20mAmx).」、5 NC「Do not use.」、6 NC；CN5/CN6 表：5 RS485_B。與答案鍵相符。 |
| ds3-004 | OK | DEV-UserManual-EN p20 | OP Mode 3 (PWM Duty)：「Vin_v = pwm_duty[%] * 0.1 [V]」；OP Mode 2 (PFM)：「Vin_v = pulse_freq[Hz] * 0.005 [V]」。XH0 為 M1 的輸入，題目條件對得上。 |
| ds3-005 | OK | EV-SpecSheet-EN p17（trap p16） | p17 CC Mode 表第 5 列：FWD ON／REV ON／EBRAKE OFF／STOP-MODE OFF →「The motor stops by the rated of deceleration time setting.」（第 6 列 STOP-MODE ON 才是 instantaneously）。p16 SC 表 ON／ON／OFF（START/STOP／EBRAKE／STOP-MODE）→「stops instantaneously.」。題目有寫 CC mode，無歧義。 |
| ds3-006 | OK | EV-SpecSheet-EN p11（trap p10） | p11「Source logic. Digital input with external power … Please set the SW2-8 to OFF.」圖標「SW2-8:OFF」；p10「Sink logic … built-in power … SW2-8 to ON」。p11 另有一句「When using 12VDC supply please reference to Page 10, sink logic connection.」：題目沒給電壓，若外部電源是 12 V，工程師會改看 p10（SW2-8 ON）。題目說「external supply」，預設 24／48 V 可接受，列為提醒（見後段）。 |
| ds3-007 | OK | OMS2-SpecSheet p5（trap p6） | p5「CANBUS - J5 / J6」表：1 CANH、2 CANL。p6「EtherCAT IN / OUT」表：1 Res、2 Res、3 Res。p6 接線圖 J5 與 J6 也都是 pin 1 CANH、pin 2 CANL，一致。 |
| ds3-008 | OK | RMS1-SpecSheet-EN p6 | 「EXT Encoder - RS422」：1 5V、2 GND、3 RS422_Y、4 RS422_Z、5 RS422_B、6 RS422_A。「EXT Encoder - SSI / BiSS」pin 6 = DATA+。題目寫 RS422，選到前者。 |
| ds3-009 | OK | RMS1-SpecSheet-EN p6 | SSI / BiSS 表：1 5V、2 GND、3 CLK+、4 CLK-、5 DATA-、6 DATA+；RS422 表 pin 3 = RS422_Y。 |
| ds3-010 | OK | DEXMART CANopen EN p51（trap p50） | 標題 Encoder Motor 2 Speed Control（01-27 = 2、09-26 = 0）：命令 301h (300h+ID)，回應「281h (280h+ID)」DLC 8：M2 Motor State／Alarm Code／Current Speed／Current Encoder Index／Current Encoder Pos。Motor 1（p50）回應 181h。注意：PDF 上節號印成「10.55.」（「10.5」與清單號「5.」疊在一起），答案鍵用 10.5 是合理讀法。 |
| ds3-011 | OK | CANopen EN p52（trap p51） | Hall Motor 1 Speed Control（01-11 = 0、01-12 = 4、09-26 = 1）回應 181h：byte 0 Motor State、1 Alarm Code、2-3 Current Speed、4-5 Motor Current、6-7 Hall Cnt。Encoder Motor 1 回應 byte 4-5 為 Current Encoder Index。節號 PDF 印「10.77.」。 |
| ds3-012 | OK | DEV-COM-EN p43 | Example 2 Echo-BITF 0064h：「0064h = 0000 0000 0110 0100b indicates the return data is motor speed, main voltage, and output current.」；Example 1 為 0004h（只有 motor speed）。 |
| ds3-013 | OK | DEV-UserManual（中）p10 | CN8 固定分配表：4 VCC_5V「5V 電源( 20mAmx)。」（PDF 原文 mAmx 為手冊拼字錯誤，corpus 同）；CN5/CN6 表：4 RS485_A。 |
| ds3-014 | 題目有歧義 | EV-SpecSheet（中）p7（trap p6） | 見下方「ds3-014 專段」。PDF 印的答案確實是「GND接點不使用」，但同一張圖上 X5/XH 也沒有接線，題目「哪個接點不用接」可以有兩個合理答案。與 R1 位置無關。 |
| ds3-015 | OK | CANopen 中文 p54（trap p53） | 10.5「Encoder 馬達 2 速度控制」：01-27 = 2、09-26 = 0；命令 301h (300h+ID)、DLC 5、0Ah／00h／00h／B8h／0Bh；回應 281h。10.3（馬達 1）為 201h。 |
| ds3-016 | OK | CANopen 中文 p55（trap p54） | 10.7「Hall 馬達 1 速度控制」回應 181h：Data 4-5 = M1 Motor Current、6-7 = M1 Hall Cnt；p54 10.4 回應 Data 4-5 = Current Encoder Index。 |
| ds3-017 | 答案鍵要改（輕微） | EV-UserManual p18 | 5.3.2 PFM/PWM 表，02-03 = 1、運轉資料 No. 0~1：轉速 Pulse、加速 A1、減速 A2、轉矩限制 D；5.3.1 表 02-03 = 1、0~7 為 D D D D。題目只問加速／減速時間，答案是 A1／A2（外部類比）。`answer_value`「Pulse A1 A2 D」把題目沒問的轉速、轉矩欄也放進去，答對的回答（「加速 A1、減速 A2」）若逐字比對會被判不足。建議改成「加速 A1、減速 A2」或把題目改成問整列。 |
| ds3-018 | 答案鍵要改（輕微） | EV-UserManual p18 | 5.3.2 表 02-03 = 2、No. 0~1：Pulse／A1／A2／VR，說明「轉矩限制內部設定器 VR 調整」；5.3.1 表 02-03 = 2、No. 0：VR／D／D／A2。題目只問轉矩限制，答案是 VR（內部設定器）；`answer_value`「A1 A2 VR」含加減速欄，同 ds3-017 的問題。 |
| ds3-019 | OK | M1-UserManual p21（trap p20） | p21「OP 模式 3（PWM Duty）」：「Vin_v = pwm_Duty[ % ] * 0.1 [V]」，例：pwm_duty = 100% → 10 V；p20「OP 模式 2 (PFM)」：「Vin_v =脈衝頻率[ Hz ] * 0.005 [V]」，例 2000 Hz → 10 V。 |
| ds3-020 | OK | LC1-SpecSheet p4 | 接線圖：J7 I/O pin 2「A0X」，外部「0 ~ 5VDC」可變電阻接到 A0X（pin 1 為 5V）；J6 I/O pin 2「A1X (Reserved)」。答案「不行」合理（保留腳）。 |
| ds3-021 | OK | CIA402 p19（trap p18） | p19 3.8.2「設定點序列模式 (Change set immediately = 0)」流程 2.「Controlword bit 5 = 0」；p18 3.8.1「單一設定點模式 (Change set immediately = 1)」流程 2.「Controlword bit 5 = 1」。p18 3.6 表：bit 5「0：等待當前定位完成／1：立即執行新定位」。 |
| ds3-022 | OK | CIA402 p30（trap p29） | 6.5.2 Method 2：1. Positive Limit Switch = Off → 往右移動；2. 觸發 = On → 往左移動；3. 再次 = Off 時「尋找左邊第一個 Z Pulse → 設為原點」。圖（起點在左、箭頭先右後左、Index pulse 在開關轉態點左側）與文字一致。Method 1（p29）：Off → 往左、On → 往右、再次 Off 時「尋找右邊第一個 Z Pulse」。 |
| ds3-023 | OK | M1-SpecSheet p2 | 1.4.3「CN3 MB CN」：1 MB-「電磁剎車負電阻接點。」、2 MB+；1.4.2「CN2 RGN-R CN」：1 RGN-「回生電阻負接點。」。（「電磁剎車負電阻接點」是手冊用詞，「電阻」多半是「電極」之誤，不影響腳位。） |
| ds3-024 | OK | BVP-通訊手冊 p41 | 範例 2 Echo-BITF 0064h：「0064h = 0000 0000 0110 0100b 表示回傳馬達轉速、電源電壓、輸出電流。」範例 1 為 0004h（只有馬達轉速）。上一頁資料表 Bit 2 馬達轉速、5 電源電壓、6 輸出電流，與 0064h 的置位一致。 |

## ds3-014 專段（ev-ss-zh p7）

PDF 圖（放大到 300 dpi 看過）：右下輸出區，R1 畫在 CN5 pin 10「Y1-」與 pin 15「Y2-」這兩條線上；Y1+（pin 9）與 Y2+（pin 14）沒有電阻，Y1+ 那條線直接接到右側的 5 - 60 VDC 電源。結論：PDF 是 R1 在 Y1-（Y2-），corpus 把 R1 放在 Y1+（Y2+）是錯的，作者的觀察正確。

佐證：英文版 EV-SpecSheet-EN p11（同一張 SOURCE 圖）也是 R1 在 Y1-／Y2-，且其 corpus（`ev-ss-en`）也正確。中文 p6（SINK 圖）R1 在 Y1+／Y2+，corpus 正確。所以 `ev-ss-zh` p7 的 corpus 是把 p6 的位置抄過來（或解析時看錯）。

ds3-014 的答案是否依賴它：不依賴。題目問「CN5 哪個接點不用接」，答案來自圖左側註記「＊XH僅支援Sink連接　使用外部電源SOURCE連接時　GND接點不使用」，與 Y1／R1 無關。

但這題有別的問題（題目有歧義）：
1. p7 圖上 CN5 pin 5「X5/XH [M0]」在 SOURCE 圖裡沒有畫任何開關或接線（X1~X4 有），註記又寫「XH僅支援Sink連接」。工程師看圖可以答「X5/XH 不接」。
2. 註記兩句連在一起，「GND接點不使用」指的是輸入側的 pin 7 GND，但同一張圖下方的 VH／A1／A2 類比調整仍用 CN5 pin 7（GND）當類比地，讀者可能疑惑「GND 不使用」是指哪一個。
3. 英文版 p11 只有「XH can only be connected in sink logic」，沒有「GND 不使用」這句，中英不一致。

建議：把題目改成「依 EV 規格書 p7 註記，外部電源 SOURCE 連接時 CN5 的 GND 接點如何處理？」（答：不使用），或把 `answer_value` 擴成接受「GND（輸入側 pin 7）；XH 僅支援 Sink」。若保留現題，請把 X5/XH 列入可接受答案或換成別題。

## corpus 與 PDF 不一致

| 文件 | 頁 | corpus 寫的 | PDF 實際 |
|---|---|---|---|
| ev-ss-zh | 7 | 輸出區 `CN5 9 Y1+ [BUSY-OUT] R1*1`、`CN5 14 Y2+ [ALM-OUT] R1*1`，`CN5 10 Y1-`、`15 Y2-` 無 R1 | R1 在 Y1-（pin 10）與 Y2-（pin 15）；Y1+、Y2+ 沒有 R1（本檔唯一與 PDF 圖相反的值） |
| ev-ss-zh | 7 | `SW2 \| 8 \| ON \| SW2-8:OFF`（標示欄 ON、設定欄 OFF，自相矛盾） | DIP 圖上方的「ON ↑」是方向標示，設定文字為「SW2-8:OFF」；corpus 把方向標示誤當成 pin 8 的標示。題目作者已避開這一列，答案不受影響 |
| canopen-en、canopen-zh | 50-55 | 標題為「### 10.3 10.3 3. Encoder Motor 1 …」（中文 `10.3 10.3 三、`），節號重複 | 英文 PDF 印「10.33.」（疊字），中文印「10.3三、」；corpus 重複顯示了節號，不影響 ds3-010／011／015／016 的值，但引用節號「10.5」「10.7」時要知道 PDF 英文版顯示為 10.55、10.77 |

除上表外，其餘各題的 gold／trap 引文，與 PDF 圖上印的值逐項核對後一致：AFS p9-11、EV-SpecSheet-EN p10/11/16/17、DEV-UM EN/中、OMS2 p5/6、RMS1 p6、CANopen EN/中、DEV-COM-EN p43、BVP-通訊 p41、EV-UM p18、M1-UM p20/21、LC1 p4、CIA402 p18/19/29/30、M1-SS p2。

## 手冊本身的小問題（不影響答案，供備忘）

- OMS2-SpecSheet p6 接線圖把 EtherCAT 連接器也標成 J3、J4，與 p5 的 IO-J3、UART-J4 重號（ds3-007 的 README 已註明答案不依賴 p6 的 J 編號，這點成立）。
- EV-SpecSheet-EN p11 另寫「使用 12 VDC 時請參考 p10 sink 接法」；若 ds3-006 的讀者採 12 V，答案會變 ON（題目未給電壓）。
- EV-SpecSheet 中文 p7 的 GND 註記與英文 p11 不一致（見 ds3-014）。
- DEV-UserManual 中英 p9/p10「20mAmx」為手冊拼字（max），M1-SpecSheet「電磁剎車負電阻接點」用詞不精確，corpus 與 PDF 一致。
