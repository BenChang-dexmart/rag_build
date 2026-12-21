# sys-proto：沒寫型號的協定題（2026-12-21）

起點 3d6497e。全部在 CPU 上做：重放既有模型輸出，加上真手冊段落配人工寫的模型句子。**未在真主機驗證**；五題在主機上的原始模型輸出不在本機，所以下面的「原因」是由程式、手冊與 BM25 近似檢索推得。

## 五題

| 題 | 原因（推論） | 處理 |
|---|---|---|
| JG 指令碼 | 同一系列的 Multi-drive 章印 10、Multi-drive Lite 章印 1，被當成同系列兩個互斥值 | 改：依章節標題分協定，不算互斥；同值系列合併 |
| 09-22 預設值 | 只有 BVP 有值（4）；共用手冊（第 145／149 頁，也是 4）不算系列；DEV、LC1 印「保留」卻讓整題變成無法比較 | 改：共用手冊同值時併入同一條；保留的系列不列 |
| Lite 條件不符 | 同上兩項：一般版 67h、Lite 43h；共用手冊不算系列 | 改：同上 |
| 09-26 設 0 與 1 | 走單一協定手冊路徑，模型回「查不到」；近似檢索已有正確章節 | 未改，見「建議」 |
| Lite 的 CMD index | 表在操作員核定的高風險清單（Multi-CMD 對應 3051h/305Bh，PDO 映射類） | 維持轉人工：附表已含 305Bh sub 01h；改成直接回答等於改高風險清單，要操作員決定 |

仍會反問：只剩一個來源、同系列同協定兩個值而沒有各自的條件、引用高風險表。有印該編號但沒有通過核對句子的系列，會寫「本次未能確認」。共用手冊的值和系列不同時不列出。

## 重放

- 開發題 728：改變 27 題；反問變回答 2 題（g3d-020、g5d-018），其餘 25 題是同值合併成一條。轉人工題數不變。
- G5 400：改變 0 題。G5 沒有這類題，所以這次的修改在 G5 沒有測到。

## 沒寫型號為什麼慢

- 檢索：1 次全庫加 11 次分組，共 12 次；每次最多取 50 段重排，合計 469 對（由各系列段數算出），約 21 萬 token；寫明型號時只有 50 對。重排有鎖，兩人同時問要排隊。
- 模型（既存輸出，62 題對 576 題，中位數）：輸入 14,500 對 7,000 token；輸出 460 對 130 token，各系列值不同的題 697 token。token 數用本機的重排模型 tokenizer 估算，不是答題模型的。
- 沒有做縮減：手上的既存輸出沒有重排分數，無法證明答案不變。

## 建議（未實作）

1. 分組檢索的重排由每組 50 段減為 20 段：469 對降到約 260 對。要先在 GPU 上記錄 62 題各組前 2 名是否不變。
2. 全庫那次的 50 個分數留給分組檢索用，最多省 50 對（約 11%）；同一對的分數可能因批次補齊有微小差異，也要在 GPU 上核對。
3. 不建議每組只送 1 段：既存輸出引用的 258 段中有 22 段是該組第 2 名。
4. 09-26：編號印在兩個以上系列章節的標題時，先問型號、不呼叫模型，之後附對應的高風險表。728 題中「答不出且標題印有該編號」只有 1 題。

## 改變的題目：值與頁碼

### dn-010（answer→answer）關節模組驅動器有幾個數位輸出？

```text
您未寫明型號；以下依系列列出，請依您的型號對照。未列出的系列本次未確認。
1. OMJ1 關節模組驅動器有 1 個數位輸出。（OMJ1 - Joint Motor Servo Drive，第 2 頁）
2. OMS1、OMS2 系列：關節模組驅動器有 5 個數位輸出。（OMS1 - Joint Motor Servo Drive，第 2 頁）
第 2 項各系列頁碼：OMS1（OMS1 - Joint Motor Servo Drive，第 2 頁）；OMS2（OMS2 - Joint Motor Servo Drive，第 2 頁）。
```

### dn-011（answer→answer）How large should the air gap between the encoder magnet and the drive be?

```text
No model was named; this is what each series' manual prints, so match it to your model. Series not listed were not confirmed this time.
1. For the OMJ1 drive, the air gap between the encoder magnet and the drive should be 1~2 mm.（OMJ1 - Joint Motor Servo Drive，p. 8）
2. OMS1, OMS2 series: The air gap between the encoder magnet and the drive should be 2.5 ~ 3.0mm.（OMS1 - Joint Motor Servo Drive，p. 6）
3. For the RMS1 drive, the distance between the magnetic ring and the drive should be 1.5 to 1.8 mm.（RMS1 - Joint Motor Servo Drive，p. 8）
Pages by series: item 2, OMS1（OMS1 - Joint Motor Servo Drive，p. 6）; OMS2（OMS2 - Joint Motor Servo Drive，p. 7）.
```

### dn-012（answer→answer）驅動器可以在多少溫度範圍內運轉？

```text
您未寫明型號；以下依系列列出，請依您的型號對照。未列出的系列本次未確認。
1. AFS、DEV、EV、M1 系列：驅動器的工作環境溫度範圍為 0℃ 至 +40℃。（AFS Series BLDC Motor Drive Specifications，第 3 頁）
2. BVP 系列驅動器的工作溫度範圍為 -20℃ 至 45℃。（BVP 系列直流無刷馬達驅動器 產品規格書，第 1 頁）
3. LC1、OMJ1E、OMS1、OMS2、RMS1 系列：驅動器的工作環境溫度範圍為 0℃ 至 40℃。（LC1 直流無刷馬達驅動器規格書，第 4 頁）
第 1 項各系列頁碼：AFS（AFS Series BLDC Motor Drive Specifications，第 3 頁）；DEV（DEV( I04 )系列雙通道馬達驅動器使用手冊，第 6 頁）；EV（EV 系列直流無刷馬達驅動器 產品規格書，第 3 頁）；M1（M1系列直流無刷馬達驅動器使用手冊，第 6 頁）。
第 3 項各系列頁碼：LC1（LC1 直流無刷馬達驅動器規格書，第 4 頁）；OMJ1E（OMJ1 - Joint Motor Servo Drive，第 3 頁）；OMS1（OMS1 - Joint Motor Servo Drive，第 3 頁）；OMS2（OMS2 - Joint Motor Servo Drive，第 3 頁）；RMS1（RMS1 - Joint Motor Servo Drive，第 3 頁）。
```

### dn-014（answer→answer）RS485 通訊最高可以設到多少鮑率？

```text
您未寫明型號；以下依系列列出，請依您的型號對照。未列出的系列本次未確認。
1. AFS、EV 系列：驅動器的 RS-485 通訊最高鮑率為 115200 bps。（AFS Series BLDC Motor Drive Specifications，第 3 頁）
2. BVP、DEV 系列：驅動器的 RS485 通訊最高鮑率為 115200 bps。（BVP 系列(J06) 直流無刷馬達驅動器 通訊手冊，第 28 頁）
3. LC1 系列驅動器的 RS485 通訊最高鮑率為 230400 bps。（LC1 驅動器通訊說明書，第 21 頁）
4. M1 系列驅動器的 RS485 通訊鮑率為 115200 bps。（M1 系列直流無刷/伺服馬達驅動器規格書，第 1 頁）
第 1 項各系列頁碼：AFS（AFS Series BLDC Motor Drive Specifications，第 3 頁）；EV（EV 系列直流無刷馬達驅動器 產品規格書，第 3 頁）。
第 2 項各系列頁碼：BVP（BVP 系列(J06) 直流無刷馬達驅動器 通訊手冊，第 28 頁）；DEV（DEV 驅動器通訊說明書，第 28 頁）。
```

### dn-016（answer→answer）驅動器的保存溫度範圍是多少？

```text
您未寫明型號；以下依系列列出，請依您的型號對照。未列出的系列本次未確認。
1. BVP、LC1 系列：直流無刷馬達驅動器的保存溫度範圍為 -20 ~ 70 ℃。（BVP 系列直流無刷馬達驅動器 產品規格書，第 1 頁）
2. DEV 系列雙驅直流無刷馬達驅動器的保存溫度範圍為 -20 ~ 70 ℃。（DEV 系列 雙驅直流無刷馬達驅動器 產品規格書，第 1 頁）
3. M1 系列直流無刷/伺服馬達驅動器的保存溫度範圍為 -20 ~ 70 ℃。（M1 系列直流無刷/伺服馬達驅動器規格書，第 1 頁）
4. OMJ1E、OMS1、OMS2、RMS1 系列：關節馬達伺服驅動器的保存環境溫度範圍為 -25 至 70 degC。（OMJ1 - Joint Motor Servo Drive，第 3 頁）
第 1 項各系列頁碼：BVP（BVP 系列直流無刷馬達驅動器 產品規格書，第 1 頁）；LC1（LC1 直流無刷馬達驅動器規格書，第 1 頁）。
第 4 項各系列頁碼：OMJ1E（OMJ1 - Joint Motor Servo Drive，第 3 頁）；OMS1（OMS1 - Joint Motor Servo Drive，第 3 頁）；OMS2（OMS2 - Joint Motor Servo Drive，第 3 頁）；RMS1（RMS1 - Joint Motor Servo Drive，第 3 頁）。
```

### dn-022（answer→answer）驅動器運轉環境的海拔高度上限是多少？

```text
您未寫明型號；以下為手冊有列此項且數值相同的系列：OMJ1E（p.3）、OMS1（p.3）、OMS2（p.3）、RMS1（p.3）。其他系列的手冊本次未確認此項，若您的型號不在上列請告知。
OMJ1E、OMS1、OMS2、RMS1 系列：驅動器運轉環境的海拔高度上限為小於 1000 m。（OMJ1 - Joint Motor Servo Drive，第 3 頁）
各系列頁碼：OMJ1E（OMJ1 - Joint Motor Servo Drive，第 3 頁）；OMS1（OMS1 - Joint Motor Servo Drive，第 3 頁）；OMS2（OMS2 - Joint Motor Servo Drive，第 3 頁）；RMS1（RMS1 - Joint Motor Servo Drive，第 3 頁）。
```

### dn-024（answer→answer）驅動器工作環境的濕度上限是多少？

```text
您未寫明型號；以下為手冊有列此項且數值相同的系列：AFS（p.3）、DEV（p.6）、EV（p.3）、LC1（p.4）、M1（p.5）、OMJ1E（p.3）、OMS1（p.3）、OMS2（p.3）、RMS1（p.3）。其他系列的手冊本次未確認此項，若您的型號不在上列請告知。
1. AFS、DEV、OMJ1E、OMS1、OMS2、RMS1 系列：驅動器的工作環境濕度上限為小於 85 % RH（無冷凝）。（AFS Series BLDC Motor Drive Specifications，第 3 頁）
2. EV、LC1、M1 系列：驅動器的工作環境濕度上限為小於 85 % RH（不結霜）。（EV 系列直流無刷馬達驅動器 產品規格書，第 3 頁）
第 1 項各系列頁碼：AFS（AFS Series BLDC Motor Drive Specifications，第 3 頁）；DEV（DEV( I04 )系列雙通道馬達驅動器使用手冊，第 6 頁）；OMJ1E（OMJ1 - Joint Motor Servo Drive，第 3 頁）；OMS1（OMS1 - Joint Motor Servo Drive，第 3 頁）；OMS2（OMS2 - Joint Motor Servo Drive，第 3 頁）；RMS1（RMS1 - Joint Motor Servo Drive，第 3 頁）。
第 2 項各系列頁碼：EV（EV 系列直流無刷馬達驅動器 產品規格書，第 3 頁）；LC1（LC1 直流無刷馬達驅動器規格書，第 4 頁）；M1（M1 系列直流無刷/伺服馬達驅動器規格書，第 5 頁）。
```

### dn-025（answer→answer）What magnetic flux density should the encoder magnet provide?

```text
No model was named; these are the series whose manuals list this item with the same value: OMJ1E (p. 8), OMS1 (p. 6), OMS2 (p. 7). The manuals of the other series were not confirmed for this item this time; tell me if your model is not listed.
OMJ1E, OMS1, OMS2 series: Joint Motor Servo Drive, the encoder magnet should provide a magnetic flux density of 50 ~ 1000 mT.（OMJ1 - Joint Motor Servo Drive，p. 8）
Pages by series: OMJ1E（OMJ1 - Joint Motor Servo Drive，p. 8）; OMS1（OMS1 - Joint Motor Servo Drive，p. 6）; OMS2（OMS2 - Joint Motor Servo Drive，p. 7）.
```

### dn-026（answer→answer）編碼器磁鐵的偏心（off-axis misalignment）可以容許多少？

```text
您未寫明型號；以下為手冊有列此項且數值相同的系列：OMJ1E（p.8）、OMS1（p.6）、OMS2（p.7）。其他系列的手冊本次未確認此項，若您的型號不在上列請告知。
OMJ1E、OMS1、OMS2 系列：編碼器磁鐵的偏心（Off Axis Misalignment）最大容許值為 0.3mm。（OMJ1 - Joint Motor Servo Drive，第 8 頁）
各系列頁碼：OMJ1E（OMJ1 - Joint Motor Servo Drive，第 8 頁）；OMS1（OMS1 - Joint Motor Servo Drive，第 6 頁）；OMS2（OMS2 - Joint Motor Servo Drive，第 7 頁）。
```

### np-020（answer→answer）Can you tell me what parameter 02-27 is for?

```text
No model was named; this is what each series' manual prints, so match it to your model. Series not listed were not confirmed this time.
1. For the BVP series, parameter 02-27 is named "Throttle mid output" and sets the output for the throttle at the mid-point, which is only effective when parameter 01-12 is set to 5, 6, or 7.（BVP Communication Manual，p. 22）
2. DEV, LC1 series: Parameter 02-27 is reserved.（DEV 驅動器通訊說明書，p. 24）
Pages by series: item 2, DEV（DEV 驅動器通訊說明書，p. 24）; LC1（LC1 驅動器通訊說明書，p. 17）.
```

### np-024（answer→answer）我在手冊看到 參數 02-10，這項是在管什麼的？

```text
您未寫明型號；以下依系列列出，請依您的型號對照。未列出的系列本次未確認。
1. 在 AFS 系列中，參數 02-10 是「類比轉速設定下限」，用於設定透過類比轉速設定運轉速度的最小值。（AFS Series BLDC Motor Drive Specifications，第 14 頁）
2. BVP、LC1 系列：參數 02-10 是「外部輸入調整信號增益」，用於設定電壓、PFM 或 PWM 輸入時的轉速增益。（BVP 系列(J06) 直流無刷馬達驅動器 通訊手冊，第 21 頁）
3. DEV、M1 系列：參數 02-10 是「外部指令訊號增益（控制輸入增益）」，用於設定電壓、PFM 或 PWM 輸入時的轉速增益。（DEV( I04 )系列雙通道馬達驅動器使用手冊，第 22–23 頁）
4. 在 EV 系列中，參數 02-10 是「轉速調整方法」，用於選擇類比、數位、PFM、PWM 或 RS-485 等調整方式。（EV 系列(E02) 直流無刷馬達驅動器 使用手冊，第 16 頁）
第 2 項各系列頁碼：BVP（BVP 系列(J06) 直流無刷馬達驅動器 通訊手冊，第 21 頁）；LC1（LC1 驅動器通訊說明書，第 16 頁）。
第 3 項各系列頁碼：DEV（DEV( I04 )系列雙通道馬達驅動器使用手冊，第 22–23 頁）；M1（M1系列直流無刷馬達驅動器使用手冊，第 16 頁）。
```

### np-028（answer→answer）Can you tell me what parameter 09-05 is for?

```text
No model was named; this is what each series' manual prints, so match it to your model. Series not listed were not confirmed this time.
1. For the BVP series, parameter 09-05 is the NET-X5 input function setting.（BVP Communication Manual，p. 27）
2. DEV, EV, LC1 series: Parameter 09-05 is the NET-X4 input function setting.（DEV Communication Manual，p. 28）
Pages by series: item 2, DEV（DEV Communication Manual，p. 28）; EV（EV 系列(E02) 直流無刷馬達驅動器 使用手冊，p. 50）; LC1（LC1 驅動器通訊說明書，p. 20）.
```

### np-029（answer→answer）I need to know the meaning and range of parameter 01-02.

```text
No model was named; this is what each series' manual prints, so match it to your model. Series not listed were not confirmed this time.
1. BVP, DEV, LC1, M1 series: Parameter 01-02 is the Hall sequence, which sets the polarity of the Hall signal relative to the motor back EMF, with a range of 0 (B sequence) to 1 (A sequence).（BVP 系列(J06) 直流無刷馬達驅動器 通訊手冊，p. 20）
2. For the EV series, parameter 01-02 is the Motor poles, which sets the number of rotor poles, with a range of 2, 4, 8, or 10.（EV Drive Communication Manual，p. 18）
Pages by series: item 1, BVP（BVP 系列(J06) 直流無刷馬達驅動器 通訊手冊，p. 20）; DEV（DEV Communication Manual，p. 22）; LC1（LC1 驅動器通訊說明書，p. 15）; M1（M1系列直流無刷馬達驅動器使用手冊，p. 3）.
```

### dp-050（answer→answer）What is the Multi-drive command code for CS, with and without echo?

```text
No model was named; this is what each series' manual prints, so match it to your model. Series not listed were not confirmed this time.
1. BVP, DEV series: The Multi-drive command code for CS is 14 (0Eh) with echo and 114 (72h) without echo.（BVP 系列(J06) 直流無刷馬達驅動器 通訊手冊，p. 35）
2. For the EV series, the Multi-drive command code for CS is 14 (0Eh) with echo and 114 without echo.（EV 系列(E02) 直流無刷馬達驅動器 使用手冊，p. 31）
Pages by series: item 1, BVP（BVP 系列(J06) 直流無刷馬達驅動器 通訊手冊，p. 35）; DEV（DEV 驅動器通訊說明書，p. 35）.
```

### dsc-002（answer→answer）你們的產品存放的地方海拔有限制嗎？

```text
您未寫明型號；以下為手冊有列此項且數值相同的系列：OMJ1E（p.3）、OMS1（p.3）、OMS2（p.3）、RMS1（p.3）。其他系列的手冊本次未確認此項，若您的型號不在上列請告知。
OMJ1E、OMS1、OMS2、RMS1 系列：產品存放環境的海拔限制為小於 3000 m。（OMJ1 - Joint Motor Servo Drive，第 3 頁）
各系列頁碼：OMJ1E（OMJ1 - Joint Motor Servo Drive，第 3 頁）；OMS1（OMS1 - Joint Motor Servo Drive，第 3 頁）；OMS2（OMS2 - Joint Motor Servo Drive，第 3 頁）；RMS1（RMS1 - Joint Motor Servo Drive，第 3 頁）。
```

### dsc-003（answer→answer）倉庫冬天很冷，產品儲存溫度範圍是多少？

```text
您未寫明型號；以下依系列列出，請依您的型號對照。未列出的系列本次未確認。
1. BVP、LC1 系列：直流無刷馬達驅動器的保存溫度範圍為 -20 ~ 70 ℃。（BVP 系列直流無刷馬達驅動器 產品規格書，第 1 頁）
2. DEV 系列雙驅直流無刷馬達驅動器的保存溫度範圍為 -20 ~ 70 ℃。（DEV 系列 雙驅直流無刷馬達驅動器 產品規格書，第 1 頁）
3. M1 系列直流無刷/伺服馬達驅動器的保存溫度範圍為 -20 ~ 70 ℃。（M1 系列直流無刷/伺服馬達驅動器規格書，第 1 頁）
4. OMJ1E、OMS1、OMS2、RMS1 系列：關節馬達伺服驅動器的保存環境溫度範圍為 -25 到 70 degC。（OMJ1 - Joint Motor Servo Drive，第 3 頁）
第 1 項各系列頁碼：BVP（BVP 系列直流無刷馬達驅動器 產品規格書，第 1 頁）；LC1（LC1 直流無刷馬達驅動器規格書，第 1 頁）。
第 4 項各系列頁碼：OMJ1E（OMJ1 - Joint Motor Servo Drive，第 3 頁）；OMS1（OMS1 - Joint Motor Servo Drive，第 3 頁）；OMS2（OMS2 - Joint Motor Servo Drive，第 3 頁）；RMS1（RMS1 - Joint Motor Servo Drive，第 3 頁）。
```

### dsc-004（answer→answer）工作環境濕度最高可以到多少？

```text
您未寫明型號；以下為手冊有列此項且數值相同的系列：AFS（p.3）、DEV（p.6）、EV（p.3）、LC1（p.4）、M1（p.5, 6）、OMJ1E（p.3）、OMS1（p.3）、OMS2（p.3）、RMS1（p.3）。其他系列的手冊本次未確認此項，若您的型號不在上列請告知。
1. AFS、DEV、M1、OMJ1E、OMS1、OMS2、RMS1 系列：驅動器的工作環境濕度需低於 85 % RH 且無冷凝。（AFS Series BLDC Motor Drive Specifications，第 3 頁）
2. EV、LC1、M1 系列：驅動器的工作環境濕度需低於 85 % RH 且不結霜。（EV 系列直流無刷馬達驅動器 產品規格書，第 3 頁）
第 1 項各系列頁碼：AFS（AFS Series BLDC Motor Drive Specifications，第 3 頁）；DEV（DEV( I04 )系列雙通道馬達驅動器使用手冊，第 6 頁）；M1（M1系列直流無刷馬達驅動器使用手冊，第 6 頁）；OMJ1E（OMJ1 - Joint Motor Servo Drive，第 3 頁）；OMS1（OMS1 - Joint Motor Servo Drive，第 3 頁）；OMS2（OMS2 - Joint Motor Servo Drive，第 3 頁）；RMS1（RMS1 - Joint Motor Servo Drive，第 3 頁）。
第 2 項各系列頁碼：EV（EV 系列直流無刷馬達驅動器 產品規格書，第 3 頁）；LC1（LC1 直流無刷馬達驅動器規格書，第 4 頁）；M1（M1 系列直流無刷/伺服馬達驅動器規格書，第 5 頁）。
```

### dsc-005（answer→answer）用 Modbus RTU 下指令，兩筆 query 之間要隔多久驅動器才會回？

```text
您未寫明型號；以下為手冊有列此項且數值相同的系列：BVP（p.3）、DEV（p.3）、EV（p.3）、LC1（p.2）。其他系列的手冊本次未確認此項，若您的型號不在上列請告知。
BVP、DEV、EV、LC1 系列：使用 Modbus RTU 協定時，兩筆查詢之間的靜止間隔（C3.5）若小於 3.5 個字元長，驅動器可能不會回應。（BVP Communication Manual，第 3 頁）
各系列頁碼：BVP（BVP Communication Manual，第 3 頁）；DEV（DEV Communication Manual，第 3 頁）；EV（EV Drive Communication Manual，第 3 頁）；LC1（LC1 驅動器通訊說明書，第 2 頁）。
```

### dsc-012（answer→answer）你們的驅動器可以在零下的環境用嗎？工作溫度範圍多少？

```text
您未寫明型號；以下依系列列出，請依您的型號對照。未列出的系列本次未確認。
1. AFS、EV 系列：驅動器的工作溫度範圍為 0℃ 至 +40℃，因此無法在零下環境使用。（AFS Series BLDC Motor Drive Specifications，第 3 頁）
2. BVP 系列驅動器的工作溫度範圍為 -20℃ 至 45℃，可以在零下環境使用。（BVP 系列直流無刷馬達驅動器 產品規格書，第 1 頁）
3. DEV、LC1、M1、OMJ1E、OMS1、OMS2、RMS1 系列：驅動器的工作溫度範圍為 0℃ 至 40℃，因此無法在零下環境使用。（DEV 系列 雙驅直流無刷馬達驅動器 產品規格書，第 1 頁）
第 1 項各系列頁碼：AFS（AFS Series BLDC Motor Drive Specifications，第 3 頁）；EV（EV 系列直流無刷馬達驅動器 產品規格書，第 3 頁）。
第 3 項各系列頁碼：DEV（DEV 系列 雙驅直流無刷馬達驅動器 產品規格書，第 1 頁）；LC1（LC1 直流無刷馬達驅動器規格書，第 1 頁）；M1（M1 系列直流無刷/伺服馬達驅動器規格書，第 1 頁）；OMJ1E（OMJ1 - Joint Motor Servo Drive，第 3 頁）；OMS1（OMS1 - Joint Motor Servo Drive，第 3 頁）；OMS2（OMS2 - Joint Motor Servo Drive，第 3 頁）；RMS1（RMS1 - Joint Motor Servo Drive，第 3 頁）。
```

### dsc-014（answer→answer）What operating temperature range do your drives support?

```text
No model was named; this is what each series' manual prints, so match it to your model. Series not listed were not confirmed this time.
1. AFS, EV series: BLDC Motor Drive supports an operating ambient temperature of 0℃ to +40℃.（AFS Series BLDC Motor Drive Specifications，p. 3）
2. The BVP Series BLDC Motor Drive supports an operating temperature of -20 to 45 degC.（BVP Series BLDC Motor Drive Specifications，p. 1）
3. The DEV Series Dual Channel Motor Drive supports an operating ambient temperature of 0℃ to +40℃.（DEV Series Dual Channel Motor Drive User Manual，p. 6）
4. The DEV Series Dual Channel Motor Drive supports an operating temperature of 0 to 40 ℃.（DEV 系列 雙驅直流無刷馬達驅動器 產品規格書，p. 1）
5. The LC1 DC Brushless Motor Drive supports an operating temperature of 0 to 40 ℃.（LC1 直流無刷馬達驅動器規格書，p. 1）
6. The M1 Series DC Brushless/Servo Motor Drive supports an operating temperature of 0 to 40 ℃.（M1 系列直流無刷/伺服馬達驅動器規格書，p. 1）
7. OMJ1E, OMS1, OMS2, RMS1 series: Joint Motor Servo Drive supports an operating ambient temperature of 0 to 40 degC.（OMJ1 - Joint Motor Servo Drive，p. 3）
Pages by series: item 1, AFS（AFS Series BLDC Motor Drive Specifications，p. 3）; EV（EV Series(E02) BLDC Motor Drive Datasheet，p. 4）.
Pages by series: item 7, OMJ1E（OMJ1 - Joint Motor Servo Drive，p. 3）; OMS1（OMS1 - Joint Motor Servo Drive，p. 3）; OMS2（OMS2 - Joint Motor Servo Drive，p. 3）; RMS1（RMS1 - Joint Motor Servo Drive，p. 3）.
```

### dsc-015（answer→answer）Modbus RTU: how long must the gap between two queries be?

```text
No model was named; these are the series whose manuals list this item with the same value: BVP (p. 3), DEV (p. 3), EV (p. 3), LC1 (p. 2). The manuals of the other series were not confirmed for this item this time; tell me if your model is not listed.
1. BVP, DEV series: The silent interval (C3.5) between queries must be at least 3.5 characters long, or 1.75ms when the baud rate is over 19200 bps.（BVP Communication Manual，p. 3）
2. For EV drives, the silent interval (C3.5) between queries must be at least 3.5 characters long, or 1.75ms when the baud rate is 19200 bps.（EV Drive Communication Manual，p. 3）
3. For LC1 drives, the silent interval (C3.5) between queries must be at least 3.5 characters long, or 1.75ms when the communication speed is over 19200 bps.（LC1 驅動器通訊說明書，p. 2）
Pages by series: item 1, BVP（BVP Communication Manual，p. 3）; DEV（DEV Communication Manual，p. 3）.
```

### mvp3-247（answer→answer）工作環境溫度範圍幾度？

```text
您未寫明型號；以下依系列列出，請依您的型號對照。未列出的系列本次未確認。
1. AFS、DEV、EV 系列：驅動器的工作環境溫度範圍為 0℃ 至 +40℃。（AFS Series BLDC Motor Drive Specifications，第 3 頁）
2. BVP 系列驅動器的工作溫度範圍為 -20℃ 至 45℃。（BVP 系列直流無刷馬達驅動器 產品規格書，第 1 頁）
3. LC1、M1、OMJ1E、OMS1、OMS2、RMS1 系列：驅動器的工作環境溫度範圍為 0℃ 至 40℃。（LC1 直流無刷馬達驅動器規格書，第 4 頁）
第 1 項各系列頁碼：AFS（AFS Series BLDC Motor Drive Specifications，第 3 頁）；DEV（DEV( I04 )系列雙通道馬達驅動器使用手冊，第 6 頁）；EV（EV 系列直流無刷馬達驅動器 產品規格書，第 3 頁）。
第 3 項各系列頁碼：LC1（LC1 直流無刷馬達驅動器規格書，第 4 頁）；M1（M1 系列直流無刷/伺服馬達驅動器規格書，第 5 頁）；OMJ1E（OMJ1 - Joint Motor Servo Drive，第 3 頁）；OMS1（OMS1 - Joint Motor Servo Drive，第 3 頁）；OMS2（OMS2 - Joint Motor Servo Drive，第 3 頁）；RMS1（RMS1 - Joint Motor Servo Drive，第 3 頁）。
```

### mvp3-252（answer→answer）馬達回授可以接什麼訊號？

```text
您未寫明型號；以下依系列列出，請依您的型號對照。未列出的系列本次未確認。
1. BVP 系列驅動器的馬達回授信號連接器（CN1）可接編碼器信號（A、B、C）或 Hall 信號（U、V、W），以及多線式編碼器信號、馬達過溫信號或 PWM-IN。（BVP 系列直流無刷馬達驅動器 產品規格書，第 3 頁）
2. DEV 系列驅動器的馬達訊號連接器（CN2/CN3）可接編碼器信號（A、B、C）或 HALL 信號（U、V、W），以及多線式編碼器信號。（DEV( I04 )系列雙通道馬達驅動器使用手冊，第 11 頁）
3. EV 系列驅動器的馬達回授訊號連接器（CN6）可接編碼器信號（A、B、Z）或 Hall 信號（HU、HV、HW），以及馬達過溫信號。（EV 系列(E02) 直流無刷馬達驅動器 使用手冊，第 8 頁）
4. LC1 驅動器的馬達回授信號連接器（J5）可接 Hall 信號（U、V、W）。（LC1 直流無刷馬達驅動器規格書，第 2 頁）
5. OMJ1E、OMS1、OMS2 系列：驅動器支援的馬達回授為 12 位元以上的磁感編碼器（Magnetic Encoder）。（OMJ1 - Joint Motor Servo Drive，第 2 頁）
6. RMS1 驅動器支援的馬達回授為 14 位元以上的離軸環形編碼器（off-axis ring），並可接 RS422、RS485、SSI 或 BiSS 輔助編碼器。（RMS1 - Joint Motor Servo Drive，第 2 頁）
第 5 項各系列頁碼：OMJ1E（OMJ1 - Joint Motor Servo Drive，第 2 頁）；OMS1（OMS1 - Joint Motor Servo Drive，第 2 頁）；OMS2（OMS2 - Joint Motor Servo Drive，第 2 頁）。
```

### mvp3-258（answer→answer）What DC supply range does the drive accept?

```text
No model was named; this is what each series' manual prints, so match it to your model. Series not listed were not confirmed this time.
1. The BVP series drive accepts a DC supply range of 12 VDC to 70 VDC.（BVP Series BLDC Motor Drive Specifications，p. 1）
2. The DEV series drive accepts a DC supply range of 24 VDC to 70 VDC.（DEV Series Dual Channel Motor Drive User Manual，p. 3）
3. LC1, M1 series: Drive accepts a DC supply range of 20 VDC to 58 VDC.（LC1 直流無刷馬達驅動器規格書，p. 1）
4. OMJ1E, OMS1, OMS2, RMS1 series: Drive accepts a DC supply range of 24 VDC to 48 VDC.（OMJ1 - Joint Motor Servo Drive，p. 2）
Pages by series: item 3, LC1（LC1 直流無刷馬達驅動器規格書，p. 1）; M1（M1 系列直流無刷/伺服馬達驅動器規格書，p. 1）.
Pages by series: item 4, OMJ1E（OMJ1 - Joint Motor Servo Drive，p. 2）; OMS1（OMS1 - Joint Motor Servo Drive，p. 2）; OMS2（OMS2 - Joint Motor Servo Drive，p. 2）; RMS1（RMS1 - Joint Motor Servo Drive，p. 2）.
```

### mvp3-265（answer→answer）How long can acceleration or deceleration be set for?

```text
No model was named; this is what each series' manual prints, so match it to your model. Series not listed were not confirmed this time.
1. For the AFS series, the acceleration and deceleration time can be set from 0.1 to 15.0 seconds at 3000 r/min with no load.（AFS Series BLDC Motor Drive Specifications，p. 3）
2. BVP, DEV, LC1 series: The acceleration and deceleration time can be set from 0.1 to 10.0 seconds.（BVP Communication Manual，p. 38）
3. For the EV series, the acceleration and deceleration time can be set from 0.1 to 10 seconds at 3000 r/min with no load.（EV Series(E02) BLDC Motor Drive Datasheet，p. 4）
4. OMJ1E, OMS1, OMS2, RMS1 series: The acceleration and deceleration time can be set from 0.10 to 10.00 seconds for 3kRPM.（OMJ1 - Joint Motor Servo Drive，p. 2）
Pages by series: item 2, BVP（BVP Communication Manual，p. 38）; DEV（DEV Communication Manual，p. 40）; LC1（LC1 驅動器通訊說明書，p. 22）.
Pages by series: item 4, OMJ1E（OMJ1 - Joint Motor Servo Drive，p. 2）; OMS1（OMS1 - Joint Motor Servo Drive，p. 2）; OMS2（OMS2 - Joint Motor Servo Drive，p. 2）; RMS1（RMS1 - Joint Motor Servo Drive，p. 2）.
```

### g3d-020（clarify→answer）When an automated vehicle encounters mechanical jamming while pushing a crate, after how many seconds of continuous operation above rated load does the drive trigger its overload protection?

```text
No model was named; this is what each series' manual prints, so match it to your model. Series not listed were not confirmed this time.
1. For the AFS series, the overload protection is triggered when the load exceeds the rated value for more than the allowed time, which can be set through a parameter.（AFS Series BLDC Motor Drive Specifications，p. 15）
2. BVP, DEV, EV series: The overload protection is triggered when the load exceeds the rated value for more than 5 seconds.（BVP Communication Manual，p. 46）
3. For the M1 series, the overload protection is triggered when a load exceeding the rated load is applied for more than 5 seconds.（M1 Series DC Brushless Motor Driver User Manual，p. 24）
Pages by series: item 2, BVP（BVP Communication Manual，p. 46）; DEV（DEV Communication Manual，p. 46）; EV（EV Series(E02) BLDC Motor Drive Datasheet，p. 15）.
```

### g5d-018（clarify→answer）現場機台運轉時，如果控制端同時送出正轉跟反轉的開關信號，馬達會怎麼動作？

```text
您未寫明型號；以下依系列列出，請依您的型號對照。未列出的系列本次未確認。
1. AFS、EV 系列：驅動器的 CC 模式下，當 FWD 與 REV 同時為 ON 且參數 08-07 為 1 時，馬達會停止。（AFS Series BLDC Motor Drive Specifications，第 13 頁）
2. DEV、M1 系列：驅動器的 CC 模式下，如果 FWD 和 REV 同時打開，馬達會停止。（DEV( I04 )系列雙通道馬達驅動器使用手冊，第 13 頁）
第 1 項各系列頁碼：AFS（AFS Series BLDC Motor Drive Specifications，第 13 頁）；EV（EV 系列(E02) 直流無刷馬達驅動器 使用手冊，第 12 頁）。
第 2 項各系列頁碼：DEV（DEV( I04 )系列雙通道馬達驅動器使用手冊，第 13 頁）；M1（M1系列直流無刷馬達驅動器使用手冊，第 10 頁）。
```
