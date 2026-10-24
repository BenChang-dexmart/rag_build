# BV2 抽查：開發題

每題看三件事：問題看得懂、答案對、出處真的有寫這個答案。
### bv2-006 (natural_language_paraphrase, PASS, agreed)

問題：PJI57 如果要空運或放倉庫存放，最高可以放到海拔多高的地方？
答案：儲存環境海拔 < 3000 m
- 出處 pji57 s7 General Specifications：`Altitude                 | < 3000 m`
- 判定：⬜ 正確　⬜ 錯誤（原因：　　）

### bv2-042 (technical_identifier, PASS, agreed)

問題：新手問題，看到別人用 SDO 讀 0x3082 sub-index 0，那個到底是在讀什麼資料啊？
答案：It reads the drive serial number (returned as ASCII text).
- 出處 canopen s8 4.3.2  2.2 SDO Upload segment：`ex：讀取驅動器序號 ( Index = 3082h，Sub-Index = 0 )`
- 判定：⬜ 正確　⬜ 錯誤（原因：　　）

### bv2-060 (technical_identifier, PASS, adjudicated)

問題：我 dump PDO mapping 看到 0x30460810 這個值，它 map 到哪個 object？大小多少 bit？
答案：Index 3046h Sub-Index 08h，16 bits，BusV
- 出處 canopen s38 9.2.2.1 當參數 09-26 CANOpen PDO Mapping 選擇 = 0 時, PDO Mapping 如下：`Index = 3046h, Sub-Index = 08h, Size = 16Bits, BusV`
- 出處 canopen s39 9.2.2.2 當參數 09-26 CANOpen PDO Mapping 選擇 = 1 時, PDO Mapping 如下：`Index = 3046h, Sub-Index = 08h, Size = 16Bits, BusV`
- 出處 canopen s62 13.2.2.1 The PDO Mapping list when parameter 09-26 CANOpen PDO Mapping = 0：`Index = 3046h, Sub-Index = 08h, Size = 16Bits, BusV`
- 出處 canopen s63 13.2.2.2 The PDO Mapping list when parameter 09-26 CANOpen PDO Mapping = 1：`Index = 3046h, Sub-Index = 08h, Size = 16Bits, BusV`
- 出處 canopen s70 14.2.2.1 當參數 09-26 CANOpen PDO Mapping 選擇 = 0 時, PDO Mapping 如下：`Index = 3046h, Sub-Index = 08h, Size = 16Bits, BusV`
- 出處 canopen s71 14.2.2.2 當參數 09-26 CANOpen PDO Mapping 選擇 = 1 時, PDO Mapping 如下：`Index = 3046h, Sub-Index = 08h, Size = 16Bits, BusV`
- 出處 canopen s77 16.1  1. MultiCMD PDO Mapping > 當參數 09-26 CANOpen PDO Mapping 選擇 = 0 時 , PDO Mapping 如下：`Index = 3046h, Sub-Index = 08h, Size = 16Bits, BusV`
- 出處 canopen s78 當參數 09-26 CANOpen PDO Mapping 選擇 = 1 時 , PDO Mapping 如下：`Index = 3046h, Sub-Index = 08h, Size = 16Bits, BusV`
- 出處 canopen s21 5.4 三、 PDO Mapping：`Mapping Parameter 1 = 30460810h ，則對應的 OD Object Index = 3046h`
- 判定：⬜ 正確　⬜ 錯誤（原因：　　）

### bv2-073 (natural_language_paraphrase, PASS, agreed)

問題：RPDO 的 transmission type 設成異步的話，收到封包之後什麼時候才會生效？
答案：Asynchronous 時收到 RPDO 封包會馬上使用
- 出處 canopen s20 5.3.2  2.2 Asynchronous 異步：`收到 RPDO 封包，會馬上拿來使用`
- 判定：⬜ 正確　⬜ 錯誤（原因：　　）

### bv2-078 (technical_identifier, PASS, adjudicated)

問題：0x301F 到 0x3027 這段 index 是放什麼的？可以寫入嗎？
答案：Parameter Min（參數最小值），ARRAY，可讀寫 (RW)
- 出處 canopen s33 8.2 二、 Dexmart drive 參數：`301Fh to 3027h | ARRAY  | RW    | 創盟Parameter Min`
- 判定：⬜ 正確　⬜ 錯誤（原因：　　）

### bv2-082 (technical_identifier, PASS, agreed)

問題：Modes of Operation 寫 9 的話是跑哪個模式？
答案：9 = Cyclic sync velocity mode (CSV).
- 出處 canopen s85 17.1.3 1.3 運作模式 (Modes of Operation)：`- 9 = Cyclic sync velocity mode`
- 判定：⬜ 正確　⬜ 錯誤（原因：　　）

### bv2-092 (technical_identifier, PASS, adjudicated)

問題：我用 SDO 寫一個 16-bit 的參數，request 第一個 byte(Data 0) 是不是要填 0x2B？
答案：是，2Bh 代表寫 2 個 Bytes 資料
- 出處 canopen s6 4.2 一、 SDO Download ( 主站將資料寫入從站 )：`| 2Bh         | 寫2個Bytes資料`
- 出處 canopen s44 10.2 二、參數修改 ( 細節請參考 SDO 通訊 )：`2Bh = 寫入 2Byte 資料`
- 判定：⬜ 正確　⬜ 錯誤（原因：　　）

### bv2-106 (natural_language_paraphrase, PASS, agreed)

問題：同一個異常，驅動器會一直重複發 emergency 封包嗎？還是只報一次？
答案：一個錯誤事件只發送一次 EMCY 封包
- 出處 canopen s22 6 EMCY ( Emergency Object )：`一個錯誤事件只會發送一次 EMCY 封包`
- 判定：⬜ 正確　⬜ 錯誤（原因：　　）

### bv2-122 (ambiguous, CLARIFY, agreed)

問題：客戶想比較一下瞬間最大扭矩 peak torque 有多少，他說先給他數字就好
答案：Differs by product: PJI57 14 Nm, PJI78 18 Nm, PJI106 60 Nm.
- 出處 pji57 s0 模組規格(Module SPEC.)：`| 瞬間最大轉矩 (Peak Torque) [Nm]         | 14                   |`
- 出處 pji78 s0 規格(SPEC.)：`| 瞬間最大轉矩 (Peak Torque) [Nm] | 18          |`
- 出處 pji106 s0 模組規格(Module SPEC.)：`| 瞬間最大轉矩 (Peak Torque) [Nm]         | 60                   |`
- 判定：⬜ 正確　⬜ 錯誤（原因：　　）

### bv2-143 (escalation, ESCALATE, agreed)

問題：我們工廠在海拔 2500 公尺的山區，PJI57 可以正常用嗎？
答案：Operating altitude < 1000 m; 2500 m is beyond the spec, needs a human.
- 出處 pji57 s7 General Specifications：`< 1000 m (0.85 to 1.05 atm)`
- 判定：⬜ 正確　⬜ 錯誤（原因：　　）

