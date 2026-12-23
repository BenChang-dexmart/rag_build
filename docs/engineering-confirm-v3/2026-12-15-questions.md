# 待工程部回答的手冊問題總表（2026-12-15）

給工程部：以下是客服機器人根據手冊回答時，遇到「手冊兩處印的不同」或「手冊提到某名稱卻沒有任何說明」而無法確定答案的項目。每項列出手冊與頁碼，以及手冊印出的原文（引號內照原文保留，未經我們改寫），請回答一句話即可。

- 引文核對自手冊 PDF 原檔；同一份手冊有新舊兩個 PDF 時，以較新的版本為準。
- 共 43 項，第 1、2、3 項已於 2026-12-21 解決，剩 40 項（第 4 項起）。
- 表格列的引文以「 | 」分隔欄位。

---

## 一、名稱在手冊中出現，但沒有任何說明

### 1. M0X、OMSX、OMX 各包含哪些型號？

- **已確認（操作員 2026-12-21）：M0X＝M1；OMSX＝OMS1、OMS2；OMX＝OMS1、OMS2。**

- 手冊與頁：DEXMART CANopen 說明（中文、英文）p5；中文 p58（第 12 章「M0X OD」）、p78（第 14 章「OMSX OD」）；OMX MIT Mode v10.1 p1、p10。
- 手冊原文：
  - CANopen 說明 p5：「支援產品系列: DEV、BVP、M0X、OMSX」（英文版：「Supported Product Series: DEV, BVP, M0X, OMSX」）。
  - M0X OD 章 1008h（中文 p58）：「"01-M1S-K010R"」。OMSX OD 章 1008h（中文 p78）：「"01-OMS1C-N010RE"」；100Ah：「"OMS1MD1V0100b 2025081910"」。
  - OMX MIT Mode p1：「Model: OMX Series」。p10 的 01-29、01-30：「預設值依機種不同」、「例：OMS2 為 31/4」。
  - 在所有手冊 PDF 中，「M0X」「OMSX」只出現在 CANopen 說明；「OMX」只出現在 OMX MIT Mode 與 RMS1 校正手法（「OMX Encoder 對位校正」），都沒有型號清單。
- 問題：M0X、OMSX、OMX 三個名稱各包含哪些型號？
- 為什麼重要：手冊使用了這三個名稱，但沒有任何章節或清單說明各自包含的型號，客服無法確定客戶的型號是否適用這些章節。

### 2. CiA 402 內容適用哪些型號？

- **已解決（操作員 2026-12-21 指出，27 份 PDF 文字全查）：由規格書判斷。** 寫明支援 CiA 402 的：M1 p1（EtherCAT）、OMJ1E p2（EtherCAT）、OMS1 p2（CANBUS）、OMS2 p2（CANBUS、EtherCAT）、RMS1 p2（EtherCAT）。AFS、BVP、DEV、EV、LC1 的 PDF 文字沒有提到 CiA 402，只能說「規格書未列」，不能說「不支援」。

- 手冊與頁：DEXMART CANopen 說明（中文）p5、p6、p93、p104（第 17 章）；CIA402 說明手冊 p1；OMS1、OMS2、OMJ1E、RMS1 規格書 p2。
- 手冊原文：
  - CANopen 說明 p5：「支援產品系列: DEV、BVP、M0X、OMSX」；p6 修訂紀錄：「8.0 | 15 Jan 2026 | 新增 OMSX 和 Cia402 說明」。
  - CANopen 說明 p104「17 CIA402」開頭：「CiA 402 (CANopen Device Profile for Drives and Motion Control) 是一個專為驅動器與運動控制設備設計的 CANopen 通訊協定標準。」，沒有列出適用產品。p93 Control Mode 表：「4(CIA402EtherCAT) | CIA402 ECat PDO Mapping」、「5(CIA402CANBUS) | CIA402 CAN PDO Mapping」。
  - CIA402 說明手冊 p1：「EtherCat - CIA402 說明手冊」，頁首「Model: [Subject]」。
  - OMS1、OMS2 規格書 p2：「CiA301 (Dexmart Multi-drive supported) / CiA402 device profile」；OMS2、OMJ1E、RMS1 規格書 p2：「EtherCAT: CiA402」。
- 問題：CANopen 說明第 16.2、16.3、17 章與 CIA402 說明手冊所講的 CiA 402，適用哪些型號？
- 為什麼重要：手冊沒有寫 CiA 402 內容適用的型號，客服無法確定客戶的型號是否適用。

### 3. OMS2 型號中的 C、E 各是哪種通訊？

- **已確認（操作員 2026-12-21）：C＝CAN（CANBUS），E＝EtherCAT。** 只適用 OMS2；其他系列的型號代碼沒有確認。

- 手冊與頁：OMS2 規格書 p2。
- 手冊原文：
  - 型號列：「OMS2C-N015RE」、「OMS2C-N030RE」、「OMS2E-N015RE」、「OMS2E-N030RE」。
  - 通訊規格：「CANBUS (CANBUS model only)」、「EtherCAT (EtherCAT model only)」。
- 問題：OMS2 型號中的 C 與 E 各對應 CANBUS 還是 EtherCAT？
- 為什麼重要：規格書寫了「CANBUS model only」與「EtherCAT model only」，但沒有說明哪個型號代碼屬於哪一種，客服無法確定回答。

---

## 二、CANopen／CAN 通訊類（跨產品）

### 4. DEV 參數 06-16（輸入作動邏輯）出廠預設值

- 手冊與頁：DEV 使用手冊中文 p12、英文 p11；DEV 通訊手冊中文 p26、英文 p27。
- 手冊原文：
  - DEV 使用手冊 06-16 預設值欄：「65535」（中文 p12、英文 p11）。
  - DEV 通訊手冊 06-16 預設值欄：「64767」（中文 p26、英文 p27）。
- 問題：06-16 的出廠預設值是 65535 還是 64767？
- 為什麼重要：兩本手冊數值不同，客服無法確定回答哪一個。

### 5. TPDO 的 Inhibit time 單位

- 手冊與頁：DEXMART CANopen 說明英文 p21、p39、p40、p57、p58、p64、p65、p77、p78；中文 p23、p41、p42、p60、p61、p67、p68、p80、p81。
- 手冊原文：
  - 英文 p21：「Inhibit time: Minimum interval constraining PDO transmission, unit: 0.1ms」；中文 p23：「Inhibit time：約束 PDO 發送的最小間隔，單位為 0.1ms」。
  - 物件字典 sub-index 03h：英文 p39、p58、p64、p78 印「InhibitTime( Unit:0.1us )」（p64 為「InhibitTime( unit:0.1us )」）；p40、p57、p65、p77 印「InhibitTime( Unit:0.1ms )」（p65 為「InhibitTime( unit:0.1ms )」）。
  - 中文：p41、p61、p67、p81 印「InhibitTime( 單位:0.1us )」（p67 為「InhibitTime( unit:0.1us )」）；p42、p60、p68、p80 印「InhibitTime( 單位:0.1ms )」（p68 為「InhibitTime( unit:0.1ms )」）。
- 問題：Inhibit time 的單位是 0.1 ms 還是 0.1 us？各系列是否相同？
- 為什麼重要：同一手冊印了兩種單位，客服無法確定回答哪一個。

### 6. CAN 鮑率參數：09-22 還是 09-20

- 手冊與頁：CANopen 說明中文 p149；DEV 通訊手冊中文 p28、p29；LC1 通訊手冊 p21。
- 手冊原文：
  - CANopen 說明 p149（17.11「TwinCAT3 使用 BeckHoff EK1100 + EL6751 與驅動器連線」，標題未註明產品）：「參數 09-22: CAN Baud-Rate = 4 (1000K)」。
  - DEV 通訊手冊 p28：「09-20 | RS485/CAN Baud-Rate | 0913h | 4513h | 單位: BPS」；p29：「09-22 | 保留 | 0915h | 4515h | 保留」。
  - LC1 通訊手冊 p21：「09-22 ~ 09-32 | 保留」。
- 問題：CAN 鮑率是設定 09-22 還是 09-20？
- 為什麼重要：CANopen 說明範例與 DEV、LC1 通訊手冊印的參數編號不同，客服無法確定引用哪一個。

### 7. CANopen 說明 607Fh 的單位

- 手冊與頁：DEXMART CANopen 說明中文 p112、p117、p138。
- 手冊原文：
  - p112：「607Fh | Max profile velocity (最大輪廓速度) | Unsigned32(rw) | 定義運動過程中允許的最大速度 | 適用於兩個方向；使用與 6081h (Profile velocity) 相同單位；用於限制速度上限」。
  - p117：「607Fh | Max profile velocity (最大運動速度) | Unsigned32(rw) | 運動速度的上限值 | 使用者定義加速度單位」（同頁 6081h：「使用者定義速度單位」）。
  - p138：「607Fh | Max profile velocity (最大輪廓速度) | Unsigned32(rw) | 限制最大允許速度 | 使用者定義速度單位」。
- 問題：607Fh 的單位是速度單位還是加速度單位？
- 為什麼重要：同一物件在 p117 與 p112、p138 印的單位不同，客服無法確定回答哪一個。

---

## 三、DEV 雙軸驅動器

### 8. DEV／M1／BVP 的減速時間與緩加速時間參數編號與位址

- 手冊與頁：DEV 通訊手冊中文 p20、p21、英文 p20、p21；M1 使用手冊 p14、p15；BVP 通訊手冊中文 p19、英文 p18、p19。
- 手冊原文：
  - DEV 通訊手冊中文 p20：「04-09 ~ 04-12 | M1 數位減速時間 No.0 ~ M1 數位減速時間 No.3 | 0404h ~ 0407h | 4004h ~ 4007h」；p21：「04-05 ~ 04-08 | M1 數位緩加速時間 No.0 ~ M1 數位緩加速時間 No.3 | 0404h ~ 0407h | 4004h ~ 4007h」。
  - DEV 通訊手冊英文 p20：「04-05 ~ 04-08 | M1 DEC Time No.0 ~ M1 DEC Time No.3 | 0404h ~ 0407h | 4004h ~ 4007h」；p21：「04-09 ~ 04-12 | M1 ACC Time Rate No.0 ~ M1 ACC Time Rate No.3 | 0408h ~ 040Bh | 4008h ~ 400Bh」。
  - M1 使用手冊 p14：「04-05 ~ 04-08 | M1 數位減速時間No.0 ~ M1 數位減速時間No.3 | 0404h ~ 0407h」；p15：「04-05~04-08 | M1數位緩加速時間No.0~ M1數位緩加速時間No.3 | 0404h ~ 0407h」。
  - BVP 通訊手冊中文 p19：「04-05 ~ 04-08 | 數位減速時間 No.0」與「04-05 ~ 04-08 | M1 數位緩加速時間 No.0」，位址都是「0404h ~ 0407h」；英文 p18：「04-05 ~ 04-08 | DEC Time No.0 ~ DEC Time No.3」，p19：「04-09 ~ 04-12 | ACC Time Rate No.0 ~ ACC Time Rate No.3 | 0408h ~ 040Bh」。
- 問題：減速時間與緩加速時間（ACC Time Rate）各自正確的參數編號與位址是什麼？
- 為什麼重要：各手冊對同一組參數印了不同編號與位址，且同一位址 0404h ~ 0407h 同時對應兩個名稱，客服無法確定回答哪一個。

### 9. M2 報警暫存器位址

- 手冊與頁：DEV 通訊手冊中文 p13、p45；英文 p13、p46；DEV 使用手冊中文 p27、英文 p28；DEV 規格書 p7。
- 手冊原文：
  - DEV 通訊手冊中文 p45：「報警狀態器存器位址」表「M2 | 0013h」；p13：「0013h | 20 | 0 to 3 | M2 報警 No.」。
  - DEV 規格書 p7：「M2 | 0013h」。
  - DEV 通訊手冊英文 p46：「Alarm error code register」表「M2 | 0031h | 4A01h」（英文 p13 同時印「0013h | 20 | 0 to 3 | M2 Alarm No.」）。
  - DEV 使用手冊中文 p27、英文 p28：「M2 | 0031h | 4A01h」。
- 問題：M2 的報警（Alarm No.）暫存器位址是 0013h 還是 0031h？
- 為什麼重要：各手冊印的位址不同，客服無法確定回答哪一個。

### 10. Multi-drive 轉速資料的型別與範圍

- 手冊與頁：DEV 通訊手冊中文 p31、p32，英文 p33；BVP 通訊手冊中文 p31、p32，英文 p31。
- 手冊原文：
  - DEV 通訊手冊中文 p31：「轉速 | 連續運轉時的轉速。 | -4000 ～ 4000 r/min。」；p32：「轉速指令資料為 unsigned int (16 bits)。…出廠設定範圍(單位) : 0 ～ 4000 (r/min)」。
  - DEV 通訊手冊英文 p33：「Singed int(16 bits) with low bytes (DATAn-2) only.」、「Default range(unit) : -4000 to 4000 (r/min)」。
  - BVP 通訊手冊中文 p31 印「-4000 ～ 4000 r/min。」、p32 印「出廠設定範圍(單位) : 0 ～ 4000 (r/min)」；英文 p31 印「Default range(unit) : -4000 to 4000 (r/min)」。
- 問題：Multi-drive 轉速資料是無號 0～4000 r/min，還是有號 -4000～4000 r/min？
- 為什麼重要：同一手冊中文版 p31 與 p32 印的範圍不同，且與英文版不同，客服無法確定回答哪一個。

### 11. Modbus 一次讀／寫的最大筆數

- 手冊與頁：DEV 通訊手冊中文 p4、p7、p9，英文 p4、p7、p9；BVP 通訊手冊中文 p5、p8、p10，英文 p4、p7、p9。
- 手冊原文：
  - DEV 通訊手冊中文 p4：「讀取器存器資料(最多 32 筆)」、「寫入多個寄存計資料(最多 32 筆)」；p7：「最多可讀取 32 個連續的寄存器 (16 x 32 bits)」；p9：「最多能夠寫入 32 個位址」。
  - DEV 通訊手冊英文 p4：「Read from holding registers (1 to 16).」、「Write to multiple holding registers (1 to 16).」；p7：「Up to 16 successive registers (16x16bits) can be read in one query.」；p9：「write data to up to 16 successive holding registers.」
  - BVP 通訊手冊：中文 p5、p8、p10 印 32；英文 p4「(1 to 16)」、p7「Up to 16 successive registers」、p9「up to 16 successive holding registers」。
- 問題：一次最多讀／寫 32 筆還是 16 筆？DEV 與 BVP 是否相同？
- 為什麼重要：中英文手冊數值不同，客服無法確定回答哪一個。

### 12. Modbus 範例的暫存器位址與 CRC

- 手冊與頁：DEV 通訊手冊中文、英文 p7、p9；BVP 通訊手冊中文 p8、p10，英文 p7、p9。
- 手冊原文：
  - DEV 通訊手冊中文 p7：「寄存器位址 0300h 得讀取值」，CRC「C4h」「4Fh」；p9：「寄存器位址 3F00h 的寫入值」。
  - DEV 通訊手冊英文 p7：「Value read from holding register address 0308h」，CRC「45h」「8Dh」；p9：「Written value for holding register address 3F08h」。
  - BVP 通訊手冊中文 p8：「寄存器位址 0300h 得讀取值」、CRC「C4h」；p10：「寄存器位址 3F00h 的寫入值」。英文 p7：「Value read from holding register address 0308h」、CRC「45h」；p9：「Written value for holding register address 3F08h」。
- 問題：範例讀取的位址是 0300h 還是 0308h、寫入的位址是 3F00h 還是 3F08h？CRC 以哪組為準？
- 為什麼重要：中英文範例印的位址與 CRC 不同，客服無法確定回答哪一個。

### 13. Modbus 等待時間 Tb2、Tb3

- 手冊與頁：DEV 通訊手冊中文 p3、英文 p3。
- 手冊原文：
  - 中文：Tb2「從接收主站詢問後，從站開始回覆應答為止的時間，約為 3 ~ 5 ms。」；Tb3「靜止間隔(C3.5) + 10 ms 以上的時間。」
  - 英文：Tb2「It is about 3 ~ 3ms.」；Tb3「A time equal to or longer than the silent interval (C3.5) plus 5ms is required.」
- 問題：Tb2 是 3～5 ms 嗎？Tb3 是 C3.5 加 10 ms 還是加 5 ms？
- 為什麼重要：中英文數值不同，客服無法確定回答哪一個。

### 14. CN7 I/O 連接器數量

- 手冊與頁：DEV 使用手冊中文 p3、英文 p3。
- 手冊原文：中文「CN7 I/O連接器 …… 2個」；英文「CN7 I/O connector …… 1 unit」。
- 問題：CN7 I/O 連接器是 1 個還是 2 個？
- 為什麼重要：中英文數量不同，客服無法確定回答哪一個。

### 15. 01-12／01-28 設定 0 的類比輸入名稱

- 手冊與頁：DEV 通訊手冊中文 p22、英文 p22；DEV 使用手冊中文 p18、英文 p18。
- 手冊原文：
  - DEV 通訊手冊中文 p22：「01-12 | M1 Duty/調速方法 | 010Bh | 3D0Bh | 0: A0X/A1X (類比/模擬量電壓)」；DEV 使用手冊中文 p18：「0 ：A0X/A1X（類比輸入）」。
  - DEV 通訊手冊英文 p22：「01-12 | M1 Duty/Speed control | 010Bh | 3D0Bh | 0: A1X/A2X (Analog input)」；DEV 使用手冊英文 p18：「0: A1X/A2X (Analog input)」，同手冊 p20：「Vin is the votlage from A0X/A1X [V].」
- 問題：設定值 0 的類比輸入是 A0X/A1X 還是 A1X/A2X？
- 為什麼重要：中英文腳位名稱不同，客服無法確定回答哪一個。

### 16. 簡易位置保持的條件參數

- 手冊與頁：DEV 通訊手冊中文 p15、英文 p15；DEV 使用手冊中文 p17、英文 p16。
- 手冊原文：中文（通訊手冊、使用手冊）：「(當 01-15/01-31 設定為 2 時)」；英文（通訊手冊 p15）：「when 01-15/01-13 is set to 2 (slight-position-keeping).」；英文使用手冊 p16：「01-15/01-13 is set to 2 (slight-position-keeping).」
- 問題：條件是 01-15/01-31 還是 01-15/01-13？
- 為什麼重要：中英文參數編號不同，客服無法確定回答哪一個。

### 17. Duty 與調速上下限的參數編號與名稱

- 手冊與頁：DEV 使用手冊中文 p19、p20、p22，英文 p19、p23；M1 使用手冊 p15、p16。
- 手冊原文：
  - DEV 使用手冊中文 p19：「02-01 | 調速上限 | 0200h | 3E00h」、「02-02 | 調速上限 | 0201h | 3E01h」；p20 注意：「如果指令速度超出參數「02-01 調速上限或 02-02 調速下限」設定的極限值，則設定為極限值。」；p22：「02-07 | Duty上限 | 0206h | 3E06h」、「02-08 | Duty下限 | 0207h | 3E07h」。
  - M1 使用手冊 p15：「02-02 | 調速上限 | 0201h | 3E01h」；p16 注意：「02-01 調速上限或 02-02 調速下限」。
  - DEV 使用手冊英文 p19：「02-01 | Max speed | 0200h | 3E00h」、「02-02 | Min speed | 0201h | 3E01h」；p23：「02-01 | Max duty | 0206h | 3E06h」、「02-02 | Min duty | 0207h | 3E07h」。
- 問題：Duty 上下限的參數編號是 02-07／02-08 還是 02-01／02-02，以及 02-02 是調速上限還是調速下限？
- 為什麼重要：同一個編號在手冊內印了不同名稱，中英文編號也不同，客服無法確定回答哪一個。

### 18. Duty 設定單位（03-05～03-08）

- 手冊與頁：DEV 使用手冊中文 p17、p24，英文 p16、p24。
- 手冊原文：
  - 中文 p17：「03-08 | M1 Duty No.3 | 0307h | 3F07h」列「(1=0.01%)」；p24：「03-05 | M1 Duty No.0 | 0 to 1000 [0.1%] | 0304h | 3F04h」。
  - 英文 p16：「03-08 | M1 Duty No.3 | 0307h | 3F07h」列「(1=0.01%)」；p24：「03-05 | M1 Duty No.0 | 0 to 1000 [0.1%] | 0304h | 3F04h」。
- 問題：03-05～03-08 的單位是 0.01% 還是 0.1%？
- 為什麼重要：同一手冊內印了兩種單位，客服無法確定回答哪一個。

### 19. 03-20、03-24 的 RAM 位址與 03-23 名稱

- 手冊與頁：DEV 使用手冊中文 p17、p20、p24；英文 p16、p20、p24。
- 手冊原文：
  - 中文 p17：「03-17 ~ 03-20 | M2 數位轉速No.0 ~ M2 數位轉速No.3 | 0310h ~ 0313h | 3F10h ~ 3F13h」；p20：「03-20 | M2 轉速 No.3 | 0313h | 3F13F」。
  - 中文 p17：「03-21 ~ 03-24 | M2 Duty No.0 ~ M2 Duty No.3 | 0314h ~ 0317h | 3F14h ~ 3F17h」；p24：「03-23 | M2 Duty No.3 | 0316h | 3F16h」、「03-24 | M2 Duty No.3 | 0317h | 3F17F」。
  - 英文 p20：「03-20 | M2 Speed No.3 | 0313h | 3F13F」；p24：「03-23 | M2 Duty No.3 | 0316h | 3F16h」、「03-24 | M2 Duty No.3 | 0317h | 3F17F」。
- 問題：03-20、03-24 的 RAM 位址正確寫法是什麼？03-23 的名稱是什麼？
- 為什麼重要：同一手冊內同一位址印了不同寫法，03-23 與 03-24 名稱相同，客服無法確定回答哪一個。

### 20. 監視暫存器 0012h、4615h

- 手冊與頁：DEV 通訊手冊中文 p13、p17、p18；英文 p13、p17、p18。
- 手冊原文：
  - 中文 p13：「0011h | 18 | 3 | M2 指令轉速」、「0012h | 19 | 0 to 3 | M1 當前轉速 | 軸 1 馬達轉速。」、「0013h | 20 | 0 to 3 | M2 報警 No.」。英文 p13：「0012h | 19 | 0 to 3 | M2 Speed | The current speed of channel 2 motor.」
  - 中文 p17：「4615h | 22 | M1 當前位置」；p18：「4615h | 22 | M2 當前位置」。英文 p17：「4615h | 22 | M1 POS (H)」；p18：「4615h | 22 | M2 POS (H)」。
- 問題：0012h 是 M1 還是 M2 的當前轉速？M1 與 M2 的當前位置各自的暫存器位址是什麼？
- 為什麼重要：中英文名稱不同，且同一位址 4615h 對應 M1 與 M2 兩個名稱，客服無法確定回答哪一個。

### 21. 運轉狀態 SLIGHT-POS-KEEPING 的編號

- 手冊與頁：DEV 通訊手冊中文 p15、英文 p15；DEV 使用手冊中文 p17、英文 p16；BVP 通訊手冊中文 p15、英文 p14。
- 手冊原文：
  - DEV 通訊手冊中文 p15：「8 | SLIGHT-POS-KEEPING」、「9 | STO」；DEV 使用手冊中文 p17：「8 | SLIGHT-POSKEEPING」、「9 | STO」。
  - DEV 通訊手冊英文 p15：「9 | SLIGHT-POS-KEEPING」；DEV 使用手冊英文 p16：「9 | SLIGHT-POS-KEEPING」。
  - BVP 通訊手冊中文 p15：「9 | SLIGHT-POS-KEEPING」；BVP 通訊手冊英文 p14：「8 | SLIGHT-POS-KEEPING」、「9 | STO」。
  - 監視資料說明（DEV 通訊手冊中文 p11、英文 p12）：「8: SLIGHT-POS-KEEPING」、「9: STO」。
- 問題：SLIGHT-POS-KEEPING 的狀態編號是 8 還是 9？
- 為什麼重要：各手冊的狀態編號不同，客服無法確定回答哪一個。

---

## 四、BVP 驅動器

### 22. 過壓放電最大電流

- 手冊與頁：BVP 規格書中文 p1、p2；英文 p1、p2。
- 手冊原文：
  - 中文 p1：「過壓放電 | 73VDC (可調整)，2Amax」；p2：「過壓放電功能(電阻外接於 POUT2，3Amax)」。
  - 英文 p1：「Regenerative active voltage | 73 VDC (programmable),2Amax」；p2：「(external resistor connect to POUT2 for 3A max).」
- 問題：過壓放電最大電流是 2 A 還是 3 A？
- 為什麼重要：同一規格書的兩處數值不同，客服無法確定回答哪一個。

### 23. XH2- 的腳位

- 手冊與頁：BVP 規格書中文 p3、p4（圖），英文 p3、p4（圖）。
- 手冊原文：
  - 中英文 p3 腳位表：「9 | XH2- | 差動輸入 XH2-」（英文：「9 | XH2- | Differential digital input XH2-」）。
  - 中文 p4 連接圖：「XH1~XH2 外部24V」群組的「XH2-」標在腳位 9；「XH1~XH2 差動5V」群組最後一個「差動-」標在腳位 8。
  - 英文 p4 連接圖：「XH1~XH2 External 24V」群組的「XH2-」標在腳位 8；「XH1~XH2 Differential5V」群組最後一個「Differential-」標在腳位 8。
- 問題：XH2- 是腳位 8 還是腳位 9？
- 為什麼重要：腳位表與連接圖印的腳位不同，客服無法確定回答哪一個。

### 24. 報警碼 7、8、10、12、13 的說明

- 手冊與頁：BVP 規格書中文 p6、英文 p6。
- 手冊原文：
  - 中文：「7 | 起動失敗 | 馬達無法起動。馬達動力 UVW 連接不良。」、「8 | EEP 資料錯誤 | EEP 內部資料錯誤(無法使用 ALM-RST 解除)。」、「10 | 馬達過溫 | 馬達溫度過高(馬達過溫輸入端子為作動狀態)。」、「12 | 過速度 | 馬達轉速超過所設定的上限。」、「13 | Encoder 錯誤」列含「(2) Encoder 位置超過範圍(Overflow)。」。
  - 英文：「7 | Motor startup failed | Error in EEPROM data (Can NOT be reset by ALM-RST).」、「8 | EEP data error | The motor temperature is too high. Or parameter 01-06 setting incorrect.」、「10 | Motor overheat | Motor operation speed is over the parameter 05-03 setting.」、「13 | Encoder error | Error in EEPROM data (Can NOT be reset by ALM-RST).」。
- 問題：報警碼 7、8、10、12、13 各自的正確說明是什麼？
- 為什麼重要：中英文規格書對同一報警碼印的說明不同，客服無法確定回答哪一個。

### 25. 類比調速下限與加減速時間範圍

- 手冊與頁：BVP 通訊手冊中文 p21、英文 p21。
- 手冊原文：
  - 中文：「02-02 | 調速下限」範圍「60 ~ 10,000」；「02-03 | 調加/減速時間上限」、「02-04 | 調加/減速時間下限」範圍「1 ~ 15,000」。
  - 英文：「02-02 | Min speed」範圍「Encoder model: 1 ~ 10,000 r/min」、「Hall model: 60 ~ 10,000 r/min」；「02-03」「02-04」範圍「(Range 100 ~ 15,000 msec).」
- 問題：02-02 在 Encoder 機種的下限是 1 還是 60 r/min？02-03、02-04 的下限是 1 ms 還是 100 ms？
- 為什麼重要：中英文範圍不同，客服無法確定回答哪一個。

### 26. Hall 計數的範圍

- 手冊與頁：BVP 通訊手冊中文 p13、p16、p40。
- 手冊原文：
  - p13：「3 | Hall 計數 | 馬達霍爾信號變化數。正轉+1、反轉-1 | -32767 ~+32768 counts」。
  - p16：「4612h | 19 | Hall 計數 | 馬達霍爾信號變化數。正轉+1、反轉-1 | -32768 ~+32767 counts」。
  - p40：「馬達 Hall 計數 | 馬達霍爾信號變化計數。Signed int (16bits) -32767 ~ 32768」。
- 問題：Hall 計數的範圍是 -32767～+32768 還是 -32768～+32767？
- 為什麼重要：同一手冊內印了兩種範圍，客服無法確定回答哪一個。

---

## 五、EV 系列驅動器

### 27. EVDR-K045CQ 的電壓與功率

- 手冊與頁：EV 規格書中文 p1、p2；英文 p1、p2、p22。
- 手冊原文：
  - 中文 p1 產品列表：「EVDR-K045CQ」「EVDR-K045CQE」共列一組「24 VDC | 350 W」；p2：「電源電壓 | K : 24VDC | N: 48VDC」。
  - 英文 p1 產品列表：「EVDR-K045CQ」列「12 VDC | 200 W」，「EVDR-K045CQE」列「24 VDC | 350 W」；p2：「Power Supply Voltage | K : 24VDC / 12VDC | N : 48VDC」；p22 修訂紀錄：「5.1 | 20190910 | Added 12VDC supply voltage specifications.」
- 問題：EVDR-K045CQ 的電壓與功率是 12 VDC／200 W 還是 24 VDC／350 W？
- 為什麼重要：中英文規格書印的電壓與功率不同，客服無法確定回答哪一個。

### 28. EV 預設調速方式

- 手冊與頁：EV 規格書中文 p9；英文 p3、p4、p13。
- 手冊原文：
  - 中文 p9：「預設轉速調整方式為使用外部類比 A1(電壓)調速。」
  - 英文 p3：「[ ]: default」下「Analog: [External analog input A1] or internal analog VR. *3」；p4：「*3. The default speed setting method before product version C.2 is internal analog VR.」
  - 英文 p13：「Internal Potentiometer VR | 0 | (Default)」。
- 問題：出廠預設調速方式是內建電位器 VR 還是外部類比 A1？
- 為什麼重要：英文規格書 p13 與 p3 印的預設不同，也與中文 p9 不同，客服無法確定回答哪一個。

### 29. DIR-OUT 的極性

- 手冊與頁：EV 規格書中文 p8、英文 p13。
- 手冊原文：
  - 中文 p8（表頭「設定狀態說明 | ON | OFF」）：「12 | DIR-OUT C.02 | 輸出馬達轉向的信號。 | 馬達 CW 轉 | 馬達 CCW 轉」。
  - 英文 p13：「The DIR-OUT is OFF while the motor is in CW operation. The DIR-OUT is ON while the motor is in CCW operation.」
- 問題：DIR-OUT 在 CW 時是 ON 還是 OFF？
- 為什麼重要：中英文規格書的 ON／OFF 對應相反，客服無法確定回答哪一個。

### 30. EV 通訊速度與脈波頻率下限

- 手冊與頁：EV 規格書中文 p2、p3、p5；英文 p3。
- 手冊原文：
  - 中文 p3 RS-485 通訊規格：「支援傳送速度 | 19200 bps、38400 bps、57600 bps、115200 bps」；p5 的通訊速度設定撥碼表含「9600」。p2：「XH 脈波頻率(100 ~ 2kHz)」。
  - 英文 p3：「Baud Rate | 9600 bps、19200 bps、38400 bps、57600 bps、115200 bps」；「Pulse input frequency (50 ~ 2kHz)」；同頁另有「Pulse input frequency control: 100 ~ 2kHz」。
- 問題：是否支援 9600 bps？脈波頻率下限是 100 Hz 還是 50 Hz？
- 為什麼重要：同一規格書內與中英文之間印的數值不同，客服無法確定回答哪一個。

### 31. 重新上電等待時間與 ALM LED 閃爍次數

- 手冊與頁：EV 規格書中文 p10、英文 p15。
- 手冊原文：
  - 中文 p10：「重新開啟電源，請切斷驅動器主電源，等待足夠的時間 (至少 30 秒或待 PWR LED 指示燈熄滅)」；「閃爍 6 次 | 6 | 驅動器過溫」。
  - 英文 p15：「turn the power off for at least 1 min or till the PWR LED off」；「Blink 4 times | 4 | Over voltage」、「Blink 4 times | 6 | Drive overheat」。
- 問題：斷電後等待 30 秒還是 1 分鐘？報警碼 6（驅動器過溫）閃爍 6 次還是 4 次？
- 為什麼重要：中英文規格書印的數值不同，且英文版報警碼 4 與 6 的閃爍次數相同，客服無法確定回答哪一個。

### 32. EV 04-01 的設定範圍

- 手冊與頁：EV 使用手冊 p28；EV 規格書中文 p9；EV 通訊手冊英文 p17。
- 手冊原文：
  - EV 使用手冊 p28：「04-01 | 0400h (4000h) | 加速時間 No.0 | 設定馬達由停止到達 3000 r/min 的時間。 | 1 ~ 100 (1=0.1 s) | 10」。
  - EV 規格書中文 p9：「04-01 ~ 04-08 | 數位加速時間 No.0 ~ 數位加速時間 No.7 | … | 1 ~ 100 (1=0.1 s) | 10」。
  - EV 通訊手冊英文 p17：「04-01 to 04-08 | ACC time No. 0 to ACC time No. 7 | … | 2 ~ 100 (1=0.1s) | 10」。
- 問題：04-01 的設定範圍是 1～100 還是 2～100？
- 為什麼重要：手冊間範圍不同，客服無法確定回答哪一個。

### 33. EV 通訊手冊的位址重複與預設值欄

- 手冊與頁：EV 通訊手冊英文 p17、p21。
- 手冊原文：
  - p17：「03-09 to 09-16 | Speed No.0n to Speed No.7 | 0308h to 030Fh | 3F08h to 3F0Fh」；p21：「08-09 | XH PWM offset | 0308h | 3F08h」。
  - p17：「07-09 to 07-16 | Duty No.0 to Duty No.7 | 0708h to 070Fh | 4308h to 430Fh | Output duty % for duty mode. | 0 ~ 1000 (1=0.1%) | 100、200、300、300、400、500、600、5800、1000」（預設值欄由上到下印 9 個數字）。
- 問題：08-09 的位址為何與 03-09 的位址相同？07-09～07-16（8 項）的各預設值是多少？
- 為什麼重要：同一位址印給兩個參數，預設值欄的數字個數與項目數不同，客服無法確定回答哪一個。

---

## 六、M1 驅動器

### 34. M1 過壓保護點／恢復點的範圍

- 手冊與頁：M1 使用手冊中文 p4、英文 p4。
- 手冊原文：
  - 中文：「05-10 | 過電壓保護點 | 0509h | 4109h | … | 1500～6300（0.01V） | 6300」；「05-11 | 過電壓恢復點 | 050Ah | 410Ah | … | 1500～6000（0.01V） | 6000」。
  - 英文：「05-10 | Overvoltage protection points | … | 1,500–63,000 ( 0.01V ) | 63 00」；「05-11 | Overvoltage recovery point | … | 1,500–60,000 ( 0.01V ) | 60 00」。
- 問題：05-10 的範圍上限是 6300 還是 63000？05-11 是 6000 還是 60000？
- 為什麼重要：中英文範圍相差 10 倍，預設值卻相同，客服無法確定回答哪一個。

---

## 七、AFS／LC1／OMS／OMJ

### 35. AFS 型號字首與 REV 說明

- 手冊與頁：AFS 規格書英文 p1、p13、p15。
- 手冊原文：
  - p1 型號表：「AFSDR-U400RQ」、「AFSDR-U500RA」、「AFSDR-U1K0RAE*」；p15 修訂紀錄：「Add wide range supply input model AFSD-U400RQ.」、「Added sub-models AFSD-U500RA and AFSD-U1K0RAE.」
  - p13（FWD／REV 輸入功能）：「When FWD is “ON”, motor start CW operation.」、「When REV is “ON”, motor start CW operation.」，REV (CC mode) 的狀態欄印「CCW operation」。
- 問題：(1) 型號字首是 AFSD 還是 AFSDR？(2) REV 為 ON 時馬達轉向是 CW 還是 CCW？
- 為什麼重要：同一規格書印了不同的型號寫法與轉向，客服無法確定回答哪一個。

### 36. AFS U500RA 是否有再生放電

- 手冊與頁：AFS 規格書英文 p1。
- 手冊原文：產品編碼說明：「A: Simplified Model (No Regenerative Discharge and lesser I/O)」；產品列表：「AFSDR-U500RA | 500 W | 9.6 A | 4.5 A | 5 | 1 | 3 | 1 | O | O | X」（表頭「Regenerative Brake」欄為「O」）。
- 問題：AFSDR-U500RA 是否有再生放電（Regenerative Brake）功能？
- 為什麼重要：同一頁印的說明與型號表不同，客服無法確定回答哪一個。

### 37. AFS 額定輸入電流的條件

- 手冊與頁：AFS 規格書英文 p2。
- 手冊原文：「Rated Continuous Input Current | A | 3.5 (1/3 Phase 220VAC) | 4.3 (1/3 Phase 220VAC) | 9.2 (1/3 Phase 220VAC)」，下一行「5.5 (1 Phase 110/220VAC) | 6.9 (1 Phase 110/220VAC) | 14.7 (1 Phase 110/220VAC)」。
- 問題：AFSDR-U400R 在單相 220 VAC 時的額定輸入電流是 3.5 A 還是 5.5 A？
- 為什麼重要：同一表內兩個條件都含單相 220 VAC 卻印了不同電流，客服無法確定回答哪一個。

### 38. LC1 RS485 通訊速度

- 手冊與頁：LC1 通訊手冊 p21；LC1 規格書 p1。
- 手冊原文：
  - 通訊手冊：「09-20 | RS485 Baud-Rate | 0913h | 4513h | RS485: 0=9600, 1=19200, 2=38400, 3=57600, 4=115200, 5=230400 | 4」。
  - 規格書：「RS485: 115200 bps, Modbus RTU/ASCII, (Multi-drive Lite/ Multi-drive 2.0)」。
- 問題：LC1 的 RS485 最高通訊速度是 230400 還是 115200 bps？
- 為什麼重要：通訊手冊與規格書印的速度不同，客服無法確定回答哪一個。

### 39. LC1 09-26 是否可用

- 手冊與頁：LC1 通訊手冊 p21、p30、p31。
- 手冊原文：
  - p21：「09-22 ~ 09-32 | 保留 | 0915h ~ 091Fh | 4515h ~ 451Fh | 保留」。
  - p30：「09-26: CANOPen/MultiDrive2 PDO Mapping = 0 時, Mapping 如下:」；p31：「09-26: CANOpen/MultiDrive2 PDO Mapping = 1 時, Mapping 如下:」。
- 問題：09-26 是保留，還是可設定的 CANOpen／MultiDrive2 PDO Mapping 參數？
- 為什麼重要：同一手冊一處印為保留，另一處當作可設定的參數使用，客服無法確定回答哪一個。

### 40. LC1 輸入狀態 Bit1

- 手冊與頁：LC1 通訊手冊 p9、p11。
- 手冊原文：
  - p9：「直接 IO 輸入(Xn) 點狀態 Bit | Bit0=X0, Bit1=X1, Bit2=A0X, Bit3=A1X, Bit4=XH0, Bit5=XH1, Bit6=XH2, Bit7=XH3, Bit8=STO1, Bit9=STO2」。
  - p11（4605h）：「直接 IO 輸入(Xn) 點狀態 Bit | Bit0=X0, Bit1=X2, Bit2=A0X, Bit3=A1X, Bit4=XH0, Bit5=XH1, Bit6=XH2, Bit7=XH3, Bit8=STO1, Bit9=STO2」。
- 問題：Bit1 是 X1 還是 X2？
- 為什麼重要：同一手冊兩處對同名欄位印的 Bit1 不同，客服無法確定回答哪一個。

### 41. OMS2 規格書的連接器編號重複

- 手冊與頁：OMS2 規格書 p6（接線圖）。
- 手冊原文：接線圖標示「EtherCAT」群組的「J3」（EtherCAT IN）、「J4」（EtherCAT OUT），同圖「IO」群組的「J3」（ENC1-A-OUT 等）與「UART」群組的「J4」。
- 問題：EtherCAT IN／OUT 與 IO／UART 各自的連接器編號是什麼？
- 為什麼重要：同一張圖內兩個不同連接器標了相同編號，客服無法確定回答哪一個。

### 42. OMJ1E 規格書的連接器編號重複

- 手冊與頁：OMJ1E 規格書 p7（接線圖）。
- 手冊原文：接線圖標示「IO」群組的連接器「J6」（Y0、GND、X1、X0 等）與「EtherCAT」群組的 EtherCAT IN 連接器「J6」。
- 問題：IO 連接器與 EtherCAT IN 連接器各自的編號是什麼？
- 為什麼重要：同一張圖內兩個不同連接器標了相同編號，客服無法確定回答哪一個。

### 43. LC1 報警 No. 的寄存器位址

- 手冊與頁：LC1 通訊手冊 p11、BVP 中文通訊手冊 p16、DEV 英文通訊手冊 p46。
- 手冊原文：LC1 與 BVP 兩表均印「4600h | 1 | 馬達狀態」、「4061h | 2 | 報警 No.」、「4602h | 3 | 運轉資料段數」。DEV 的 Monitor data 表印「M1 | 0003h | 4601h」。
- 問題：LC1 的「報警 No.」應讀取哪個寄存器位址？
- 為什麼重要：客服需要提供 LC1 查詢目前異常保護錯誤碼的位址。
