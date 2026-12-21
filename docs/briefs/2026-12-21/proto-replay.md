# sys-proto：沒寫型號的協定題（2026-12-21）

起點 3d6497e。全部在 CPU 上做：用真主機第三版的原始模型輸出（`eval/sys1/proto_host.json`）與既有的 728＋400 題輸出重放。**新程式還沒在真主機上跑過**。

## 五題

| 題 | 原因（由主機輸出確認） | 處理 |
|---|---|---|
| JG 指令碼 | DEV 有兩句：Multi-drive 是 10、Multi-drive Lite 是 1，被當成同系列兩個互斥值 | 改：依章節分協定，不算互斥，每行寫明是哪一種 |
| 09-22 預設值 | DEV、LC1、共用手冊取不到可比的值，整題變成「無法比較」 | 改：BVP 與共用手冊各一行，另註明 DEV、LC1 標為保留 |
| Lite 條件不符 | 只有 EV 一個系列有句子，共用手冊不算來源；另有一句把一般版的 67h 寫成 Lite | 改：寫錯協定的句子捨棄後，EV 與共用手冊同為 43h，走「數值相同」的回覆 |
| 09-26 設 0 與 1 | 原先推論錯誤。實際走分組檢索，共用手冊只帶到「= 1」的章節，沒有「= 0」，模型回資料不足 | 未改，見「建議」 |
| Lite 的 CMD index | 表在核定的高風險清單（Multi-CMD 對應 3051h/305Bh）；主機沒有附這題的 trace，無法重放 | 維持轉人工，附表已含 305Bh sub 01h |

規則：

- 一句一行，各附出處；共用手冊標「共用協定手冊（CANopen）」，沒有值就不列。
- 句子寫的協定和章節不同，或一句寫了兩種協定，就在比較各系列數值之前捨棄（兩個方向都測；認得「MD Lite」與單獨的「Lite」）。引文章節沒有寫明協定時不捨棄，例如「支援哪些協定」的句子。例外：CANopen 15.2 節標題只印「Multidrive」、附註才寫 Lite，照標題寫的句子保留並標上「Multi-drive Lite」。
- 「保留」由程式查該系列全部手冊的表格列，每一列都標保留才寫；編輯註記裡的「保留」不算。
- 仍會反問：來源少於兩個、同系列同協定兩個值而沒有各自的條件、系列引用高風險表。

## 真主機輸出重放後的回覆

### Multi-Drive Lite 條件不符的時候驅動器回什麼

```text
您未寫明型號；以下為手冊有列此項且數值相同的系列：EV（p.36）、通用章與協定手冊（p.92）。其他系列的手冊本次未確認此項，若您的型號不在上列請告知。
1. 當 Multi-Drive Lite 指令不滿足作動條件時，驅動器將回傳例外應答（FC 43h）。（EV 系列(E02) 直流無刷馬達驅動器 使用手冊，第 36 頁）
2. 在 CANopen 手冊通用章節中，當 Multi-Drive Lite 指令不滿足作動條件時，驅動器將回傳例外應答（FC 43h）。（DEXMART CANopen 說明，第 92 頁）
```

### 09-22 預設值多少 CAN baud rate

```text
您未寫明型號；以下依系列列出，請依您的型號對照。未列出的系列本次未確認。
1. BVP 系列參數 09-22 (CAN Baud-Rate) 的預設值為 4，對應 1000K bps。（BVP 系列(J06) 直流無刷馬達驅動器 通訊手冊，第 28 頁）
2. 共用協定手冊（CANopen）：CANopen 手冊中參數 09-22 (CAN Baud-Rate) 的預設值為 4，對應 1000K bps。（DEXMART CANopen Communication Manual，第 145 頁）
DEV、LC1 的手冊標為保留。
```

### 09-26 設 0 跟 1 RPDO1 mapping 差在哪

```text
手冊裡沒有找到這個問題的答案，建議轉給工程部確認。
```

### Multi-Drive 的 JG 指令碼是多少

```text
您未寫明型號；以下依系列列出，請依您的型號對照。未列出的系列本次未確認。
1. 在 BVP 系列 Multi-drive 協議中，JG 指令的 Echo 代碼為 10 (0Ah)，NoEcho 代碼為 110 (6Eh)。（BVP 系列(J06) 直流無刷馬達驅動器 通訊手冊，第 34 頁）
2. 在 DEV 系列 Multi-drive 協議中，JG 指令的 Echo 代碼為 10 (0Ah)，NoEcho 代碼為 110 (6Eh)。（DEV Communication Manual，第 35 頁）
3. 在 DEV 系列 Multi-drive lite 協議中，JG 指令的 Hex 代碼為 01h，Decimal 代碼為 1。（DEV 驅動器通訊說明書，第 40 頁）
4. 在 EV 系列 Multi-drive 協議中，JG 指令的 Echo 代碼為 10 (0Ah)，NoEcho 代碼為 110。（EV 系列(E02) 直流無刷馬達驅動器 使用手冊，第 31 頁）
5. 在 LC1 系列 Multi-drive lite 協議中，JG 指令的 Hex 代碼為 01h，Decimal 代碼為 1。（LC1 驅動器通訊說明書，第 24 頁）
6. 共用協定手冊（CANopen）（Multi-drive Lite）：在 CANopen 手冊通用章（DEV、BVP、M0X、OMSX）的 Multidrive 指令中，JG 指令的 Hex 代碼為 01h，Decimal 代碼為 1。（DEXMART CANopen 說明，第 92 頁）
```

## 728＋400 題重放

- 開發題 728：改變 6 題；反問變回答 2 題（g3d-020、g5d-018），其餘只是保留的說法不同。轉人工題數不變。
- G5 400：改變 0 題。G5 沒有這類題，所以這次的修改在 G5 沒有測到。

## 沒寫型號為什麼慢

- 檢索：1 次全庫加 11 次分組，共 12 次；每次最多取 50 段重排，合計 469 對，約 21 萬 token；寫明型號時只有 50 對。重排有鎖，同時問要排隊。
- 模型（既存輸出中位數，62 題對 576 題）：輸入 14,500 對 7,000 token；輸出 460 對 130 token，各系列值不同的題 697 token。token 數用本機的重排模型 tokenizer 估算。

## 建議（未實作）

1. 分組檢索的重排由每組 50 段減為 20 段：469 對降到約 254 對。先在 GPU 上比較各組前 2 名是否不變。
2. 全庫那次的 50 個分數留給分組檢索用，最多省 50 對（約 11%）。
3. 不建議每組只送 1 段：既存輸出引用的 258 段中有 22 段是該組第 2 名。
4. 09-26：編號印在共用手冊的章節標題時，把各個設定值的章節都帶進來，或先問型號。會改變送給模型的內容，要在主機上驗證。

## 改變的題目：值與頁碼

### np-020（answer→answer）Can you tell me what parameter 02-27 is for?

```text
No model was named; this is what each series' manual prints, so match it to your model. Series not listed were not confirmed this time.
For the BVP series, parameter 02-27 is named "Throttle mid output" and sets the output for the throttle at the mid-point, which is only effective when parameter 01-12 is set to 5, 6, or 7.（BVP Communication Manual，p. 22）
The DEV, LC1 manuals mark it as reserved.
```

### np-023（answer→answer）想請教 參數 02-04，它代表什麼、可以設定多少？

```text
您未寫明型號；以下依系列列出，請依您的型號對照。未列出的系列本次未確認。
1. 在 AFS 系列中，參數 02-04 為「類比輸入 OFFSET 轉速」，用於設定速度指令轉速的偏移量，設定範圍為 0 ~ 10000 r/min，預設值為 100。（AFS Series BLDC Motor Drive Specifications，第 14 頁）
2. 在 BVP 系列中，參數 02-04 為「調加/減速時間下限(保留參數)」，用於設定類比加/減速時間的下限，設定範圍為 1 ~ 15,000 ms，預設值為 1000。（BVP 系列(J06) 直流無刷馬達驅動器 通訊手冊，第 21 頁）
注意：中英文手冊此處記載不同，以較新版為準。較新版（英文版）：100 ~ 15,000 msec（BVP Communication Manual，第 21 頁）；較舊版（中文版）：1 ~ 15,000 ms（BVP 系列(J06) 直流無刷馬達驅動器 通訊手冊，第 21 頁）。
3. 在 EV 系列中，參數 02-04 為「類比輸入電壓範圍」，用於設定外部類比輸入電壓的使用範圍，設定範圍為 0: 0 ~ 5 VDC 或 1: 0 ~ 10 VDC，預設值為 0。（EV 系列直流無刷馬達驅動器 產品規格書，第 9 頁）
DEV、LC1 的手冊標為保留。
```

### np-025（answer→answer）請問參數 06-07 是什麼設定？內容跟範圍是什麼？

```text
您未寫明型號；以下依系列列出，請依您的型號對照。未列出的系列本次未確認。
1. 在 BVP 系列(J06) 中，參數 06-07 是「輸入 X7(A1X)功能」，用於設定直接輸入、模擬量輸入或高速直接輸入接點的功能，可選值範圍為 0 至 26。（BVP 系列(J06) 直流無刷馬達驅動器 通訊手冊，第 25 頁）
2. 在 DEV(I04) 系列中，參數 06-07 是「輸入X6(XH2)功能」，用於設定直接輸入功能，可選值範圍為 0 至 21，並可透過加 100 或 200 來指定僅影響軸 1 或軸 2。（DEV( I04 )系列雙通道馬達驅動器使用手冊，第 12 頁）
3. 在 M1 Series 中，參數 06-07 是「Input X6 (STO2) function」，用於設定馬達斷電 2，此為安全迴路且無法更改。（M1 Series DC Brushless Motor Driver User Manual，第 9 頁）
LC1 的手冊標為保留。
```

### np-026（answer→answer）參數 05-07 這個是做什麼用的？

```text
您未寫明型號；以下依系列列出，請依您的型號對照。未列出的系列本次未確認。
1. 在 DEV 系列驅動器中，參數 05-07 是「編碼器異常偵測設定」，用於設定連續偵測到異常的次數以啟動保護（Alarm 13），預設值為 1。（DEV 驅動器通訊說明書，第 24 頁）
2. 在 EV 系列驅動器中，參數 05-07 是「轉矩限制堵轉 Alarm」，用於設定轉矩限制功能作動時的行為。（EV 系列(E02) 直流無刷馬達驅動器 使用手冊，第 22 頁）
BVP、LC1 的手冊標為保留。
```

### g3d-020（clarify→answer）When an automated vehicle encounters mechanical jamming while pushing a crate, after how many seconds of continuous operation above rated load does the drive trigger its overload protection?

```text
No model was named; this is what each series' manual prints, so match it to your model. Series not listed were not confirmed this time.
1. For the AFS series, the overload protection is triggered when the load exceeds the rated value for more than the allowed time, which can be set through a parameter.（AFS Series BLDC Motor Drive Specifications，p. 15）
2. For the BVP series, the overload protection is triggered when the load exceeds the rated value for more than 5 seconds.（BVP Communication Manual，p. 46）
3. For the DEV series, the overload protection is triggered when the load exceeds the rated value for more than 5 seconds.（DEV Communication Manual，p. 46）
4. For the EV series, the overload protection is triggered when the load exceeds the rated value for more than 5 seconds.（EV Series(E02) BLDC Motor Drive Datasheet，p. 15）
5. For the M1 series, the overload protection is triggered when a load exceeding the rated load is applied for more than 5 seconds.（M1 Series DC Brushless Motor Driver User Manual，p. 24）
```

### g5d-018（clarify→answer）現場機台運轉時，如果控制端同時送出正轉跟反轉的開關信號，馬達會怎麼動作？

```text
您未寫明型號；以下依系列列出，請依您的型號對照。未列出的系列本次未確認。
1. 在 AFS 系列驅動器的 CC 模式下，當 FWD 與 REV 同時為 ON 且參數 08-07 為 1 時，馬達會停止。（AFS Series BLDC Motor Drive Specifications，第 13 頁）
2. 在 DEV 系列驅動器的 CC 模式下，如果 FWD 和 REV 同時打開，馬達會停止。（DEV( I04 )系列雙通道馬達驅動器使用手冊，第 13 頁）
3. 在 EV 系列驅動器的 CC 模式下，當 FWD 與 REV 同時為 ON 且參數 08-07 為 1 時，馬達會停止。（EV 系列(E02) 直流無刷馬達驅動器 使用手冊，第 12 頁）
4. 在 M1 系列驅動器的 CC 模式下，如果 FWD 和 REV 同時打開，馬達會停止。（M1系列直流無刷馬達驅動器使用手冊，第 10 頁）
```
