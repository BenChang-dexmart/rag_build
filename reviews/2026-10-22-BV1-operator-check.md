# BV1 人工審核單（2026-10-22）

三部分：A dev 爭議（claude_2 建議）、B holdout 爭議（另一個 agent 讀原文後的建議，claude_2 未讀）、C 隨機抽查 15 題。

回覆方式：「A 照建議、B 照建議、C 全部 ✅」，或列出不同意的題號與理由。

## A. dev 題爭議（claude_2 已看原文，附建議）

判準：該節本身寫出題目所問的答案才算（只提到主題或物件名稱不算）；問題沒指定產品時，每個候選節都算。

| 題號 | 題目 | 出入 | 建議 | 理由 |
|---|---|---|---|---|
| bv0-007 | 參數 09-26 是設定什麼的？ | 出題含 canopen s77–s80，盲驗沒列 | 拿掉 s77–s80 | 這 4 節只在標題條件「當參數 09-26 … = 0 時」提到 09-26，下面是對照表，沒有說明 09-26 的用途；s37/55/61/69/76 有說明 |
| bv0-013 | CAN ID 0x581 是哪一種報文？ | 盲驗多 canopen s5 | 加入 s5 | s5 SDO 封包表寫從站回覆 ID = 580h + Node-ID |
| bv0-018 | controlword 怎麼下才到 Operation enabled？ | 盲驗多 canopen s83 | 不加 | s83 只有狀態轉換「收到 Enable operation 命令」，沒有 controlword 位元編碼 |
| bv0-022 | OMS2 有支援 EtherCAT 嗎？ | 盲驗多 pji106 s14 | 不加 | s14 只有腳位名稱 `EtherCAT-RX_N` |
| bv0-024 | OMS1 的電源接頭是什麼？ | 盲驗多 pji78 s8 | 加入 s8 | s8 寫 XT30UD-F / XT30UPB-F |
| bv0-029 | CSP 模式加減速曲線誰算？ | 盲驗多 canopen s120、s121 | 加入兩節 | s120「軌跡產生器位於控制器端」、s121 對照表「軌跡產生 … 控制器端」 |
| bv0-032 | PJI78 瞬間最大電流？ | 盲驗多 pji78 s4 | 加入 s4 | 驅動器規格「Maximum output current 20 for 10 sec」，同值 |
| bv0-036 | 減速比是多少？（未指定產品） | 盲驗多 mit s17 | 不加 | MIT 參數 01-29/01-30 預設值「依機種不同」，不是產品規格 |
| bv0-037 | CAN ID 要怎麼設定？（需追問） | 盲驗少 mit s16、多 pji78 s6、pji106 s7 | 合併：保留 mit s16，加入 pji78 s6、pji106 s7 | 候選題，各產品「ID set by parameter」都是候選 |
| bv0-053 | PJI78 IO 接頭要配哪款連接器？ | 盲驗多 pji78 s7 | 不加 | s7 是板上插座 BM08B，問的是對接連接器 GHR-08V-S（s9） |
| bv0-054 | PJI106 CAN 終端電阻怎麼開？ | 盲驗多 pji106 s15 | 加入 s15 | s15「Set SW1-1 to ON for internal 120R」 |
| bv0-058 | 3014h 是什麼物件？可寫嗎？ | 盲驗多 canopen s33、s40 | 加入兩節 | 兩節的物件表都寫 3014h Net-IO、RW |
| ho1-001 | OMS2 瞬間最大電流？撐多久？ | 盲驗多 pji106 s0 | 不加 | s0 只有 45 A，沒有「10 sec」 |
| ho1-012 | PJI57 能直接走 CAN 嗎？ | 盲驗多 pji57 s7 | 加入 s7 | 通訊接頭表只列 EtherCAT 與 UART |
| W1-12（新） | 上電後 PDO 收不到資料？ | 盲驗多 canopen s27 | 加入 s27 | NMT 指令表 01h Start remote node 進 Operational，是「要做什麼」的答案 |
| W2-12（新） | OMS2C 的 CAN 接頭要買哪個型號的插座？ | 一致，但文件只有板上插座型號 | 改問「OMS2C 板子上的 CAN 接頭是什麼型號？」 | 文件沒有對接插頭型號，原問法答案不成立 |

dev 舊題 67 題中 53 題一致；新題 35 題中 34 題一致。

## B. holdout 爭議（sealed；claude_2 未讀）

# Holdout 爭議裁決表（給操作員 Ben）

共 10 題：disputes_holdout.jsonl 的 9 題，加上指定另行檢視的 W4-16。
判準：相關 section 必須自己「陳述題目所問的答案」，只提到主題或物件名不算；題目有歧義時所有候選 section 都算；只回答多部分題目一部分的 section，除非 writer 的 section 也同樣是局部，否則不算。
section 全文以 section.py 讀取（doc_id s section_index）。

---

## W3-01

- 題目：CANopen TPDO 的 1800h sub-index 03h 那個 inhibit time，單位是多少？
- 答案：0.1 ms（notes：1015h emergency inhibit time 是不同物件）
- Writer：canopen s12「5.1 PDO Basic」，證據「Inhibit time：約束 PDO 發送的最小間隔，單位為 0.1ms」
- Verifier：canopen s12（同上）；s36（9.2 PDO，DEV OD）「InhibitTime( 單位 :0.1ms )」；s60（13.2 PDO，BVP OD）「InhibitTime( unit:0.1ms )」。另註記「M0X/OMSX 表格誤植為 0.1us」。
- 我讀 section 後的發現（文件互相矛盾，且比 verifier 說的更細）：
  - s36 DEV：RPDO 1400h sub03 寫 0.1us（RPDO 無功能，誤植），TPDO 1800h sub03 寫 0.1ms。
  - s60 BVP：同 DEV（RPDO 0.1us，TPDO 0.1ms）。
  - s54 M0X、s68 OMSX：相反，RPDO 1400h sub03 寫 0.1ms，TPDO 1800h sub03 寫 0.1us。
  - 因此「TPDO 1800h sub03」在 DEV/BVP/PDO Basic = 0.1 ms，在 M0X/OMSX = 0.1 us；題目沒指定機種，文件對答案不一致。verifier 沒列到 s54、s68，但它們字面上也「陳述單位」，只是答案相反。
- 建議：不要照原題保留。改寫成指明機種：「DEV 驅動器的 CANopen TPDO 1800h sub-index 03h（inhibit time），單位是多少？」答案 0.1 ms；relevant 集合 = {canopen s12, canopen s36}（writer 的 s12 + verifier 的 s36；s60 是 BVP，改寫後不算；s54/s68 與答案相反，不可列入）。若不想改題，則刪除此題。理由：只有指定機種才能避開 s54/s68 的矛盾，且 s12、s36 都明文寫 TPDO 單位 0.1ms。
- 文件勘誤（document errata）：canopen「9.2 PDO / 13.2 PDO」(s36、s60) 與「12.2 PDO / 14.2 PDO」(s54、s68) 的 InhibitTime 單位互相矛盾——s36/s60 與 s12（PDO Basic）寫 TPDO 1800h sub03 = 0.1ms、RPDO 1400h sub03 = 0.1us；s54/s68 則是 TPDO = 0.1us、RPDO = 0.1ms。依 PDO Basic（標準 CANopen、TPDO 才有 inhibit time）應為 0.1ms，疑似 s54/s68 兩表的 RPDO/TPDO 欄位單位寫反，且 s36/s60 的 RPDO 0.1us 亦為誤植（RPDO 無功能）。

## W3-07

- 題目：CIA402 CAN PDO mapping 裡的 60CB0020h 是對應什麼資料？
- 答案：Acceleration actual value（TPDO3 sub 01h）
- Writer：canopen s80「16.3 CIA402 CAN PDO Mapping」，證據「| 1A02h | TPDO3 Mapping | 01h | … | 60CB0020h | map acceleration actual value |」
- Verifier：s80「map acceleration actual value」；s189（17.10.7 CST Mode 核心物件表格）「Acceleration actual value (加速度實際值)」
- 建議：維持 writer 的集合 {canopen s80}，不變。理由：s189 只定義物件 60CBh（表中沒有 60CB0020h，也不在 PDO mapping 脈絡），需自行解碼 index/sub/bit 長度才能對應到題目問的 mapping 條目；s80 是唯一直接寫出 60CB0020h 的 section。若操作員希望寬鬆（物件 60CBh 的意義也算答案），可再加 s189——我不建議。

## W3-09

- 題目：CiA402 的 PP 模式，想中斷目前動作馬上跑到新的目標位置，操作順序是什麼？
- 答案：Single set-point（change set immediately = 1）：寫 607Ah、Controlword bit5 = 1、bit4 0→1 上升緣；驅動器立即重新規劃
- Writer：canopen s114「17.3.8.1 單一設定點模式」，證據「1. 寫入目標位置 (0x607A)」「3. Controlword bit 4 = 0 → 1 ( 上升緣觸發 )」
- Verifier：s114「特點：新命令會立即中斷當前運動並執行」；s112（17.3.6 Controlword 位元定義 PP）「1：立即執行新定位」
- 建議：維持 writer 的集合 {canopen s114}。理由：題目問「操作順序」，只有 s114 有 1-4 步驟流程；s112 只是 bit 定義表（bit5=1 立即執行、bit4 = New set-point），沒有順序，也沒有寫 607Ah，屬局部。

## W3-14

- 題目：機器人手臂裝了位置誤差一直拉很大，狀態字哪個 bit 會告訴我跟隨誤差超過了？
- 答案：Status word bit 13（following error），在 Following error time out 超時後被設為 1
- Writer：canopen s130「17.5.2 Position control function 相關物件」，證據 6065h 條目「…計時時間超過 Following error time out 時, Status word bit 13(following error)會被設為1」
- Verifier：s113（17.3.7 Statusword PP）「1：發生跟隨誤差」（bit 13）；s125（17.4.5 Statusword CSP）「1：發生跟隨誤差」（bit 13）；s130「Status word bit 13(following error)會被設為1」
- 我另查 s129（17.5.1 基本功能）只列標題，沒說 bit，不算。全文只有 s113、s125、s130 提到 Following error 的 bit。
- 建議：合併，relevant = {canopen s113, s125, s130}。理由：題目問的是「狀態字哪個 bit」；s113、s125 兩張 Statusword 位元表都直接寫出 bit 13 = Following error，題目未指定模式（歧義，各候選都算），s130 再補上觸發條件（超出窗口且逾時）。answerability / gate 不變（answerable / PASS）。

## W3-15

- 題目：CSV 跟 PV 模式的差別在哪？誰在規劃速度曲線？
- 答案：CSV：控制器給速度，驅動器不做軌跡規劃；PV：驅動器內部有軌跡產生器，依加減速參數規劃
- Writer：canopen s158「17.8.1 模式概述」，證據「CSV: 控制器直接給定速度,驅動器不進行軌跡規劃」「PV: 驅動器內部有軌跡產生器,會根據加減速參數自動規劃速度曲線」
- Verifier：s158（同上 PV 句）；s159（17.8.2.1）「無內部軌跡產生器」；s149（17.7.2.1 軌跡產生器）「根據設定的加速度、減速度參數產生平滑的速度曲線」；s169（17.8.9）「所有加減速規劃由控制器完成」
- 建議：維持 writer 的集合 {canopen s158}。理由：題目是「差別」（雙邊比較）；s158 是唯一同時寫出 CSV 與 PV 兩邊並明說差異的 section。s149 只講 PV 一側、s159 與 s169 只講 CSV 一側，各只回答一半，而 writer 的 s158 並非局部，故不納入。

## W3-18

- 題目：我想用 mm/s 當速度單位，內部速度值要怎麼換算成使用者單位？
- 答案：User velocity = (internal × Feed Constant) / (Velocity Encoder Resolution × Gear Ratio) × Velocity Factor
- Writer：canopen s91「17.2.2.2.2 速度單位轉換」，證據完整公式
- Verifier：s91（公式）；s95（17.2.3.4 Velocity Factor 6096h）「用於調整速度單位到使用者定義單位」；s103（17.2.7.3 速度與加速度因子表）「Velocity factor (速度因子)」
- 建議：維持 writer 的集合 {canopen s91}。理由：只有 s91 寫出換算公式；s95、s103 只說明 6096h 是 Velocity Factor（公式的一個係數），沒有換算方式。

## W4-05

- 題目：我自己用 C 寫 MIT 封包，位置的 float 要怎麼轉成 16 bit 整數？
- 答案：float_to_uint：(x - x_min)/(x_max - x_min) * (2^bits - 1)，位置用 bits=16
- Writer：mit s8「2.3 float → uint 轉換公式」，證據「return (uint16_t)((x - x_min) / span * ((1 << bits) - 1));」
- Verifier：s8（同上）；s6（2 控制幀封包格式 2.1 物理量範圍）「| 位置 p | -12.5 rad | +12.5 rad | 16 |」
- 建議：合併，relevant = {mit s8, mit s6}。理由：s8 只給通用函式（bits、x_min、x_max 是參數，沒說位置用 16 bit 或範圍）；s6 給出位置的 -12.5 ~ +12.5 rad 與 16 bit。要真的把位置轉成 16 bit 兩者缺一不可，且 writer 的答案 key 自己就含「位置用 bits=16」，這句只在 s6。

## W4-16

- 題目：PJI78 能用 joint mode 嗎？
- 答案：不行，只有 Duty、Speed、Position、Torque limit
- Writer：pji78 s5「Control Specifications」，證據「Mode of operation | Duty, Speed, Position, Torque limit」（notes：Joint mode 只列在 PJI57）
- Verifier：同 s5，並明說「沒有 Joint mode（只有 PJI57 列 Joint mode）」。
- 我讀的結果：pji78 s5 的 Mode of operation 欄確實不含 Joint mode；pji57 s5 才是「Duty, Speed, Position, Torque limit, Joint mode」；pji106 s6 與 pji78 相同。三份文件全文搜尋 "joint"，pji78 只有 Product Summary 的「dual encoder for joint motor」與頁首 "Joint Module"，沒有任何一句說 PJI78 不支援 joint mode。這是「從封閉清單缺項推論」。
- 建議：維持 writer 的集合 {pji78 s5}，answerability = answerable、gate = PASS 不變；視為可接受的清單完整性推論（verifier 獨立得到同樣結論）。要注意兩點：(1) 不要把 pji57 s5 加入 relevant（它在 forbidden_products）；(2) 若操作員不接受「缺項即不支援」，改寫成直接可答的題目「PJI78 的 Mode of operation 有哪些？」（答案同一句清單，集合同 s5）。

## W4-17

- 題目：PJI78 的驅動器是幾 A 等級的？
- 答案：48VDC 10A
- Writer：pji78 s3「Product Summary」，證據「48VDC 10A Small servo drive」
- Verifier：s3（同上）；pji78 s4（Technical Data）「| Rated output current (rms) | A | 10 |」
- 建議：合併，relevant = {pji78 s3, pji78 s4}。理由：「幾 A 等級」可由產品摘要的「10A」或規格表的額定輸出電流 10 A 回答，兩個 section 都直接寫出該數值，題目對「等級」沒限定出處（歧義，候選都算）。s4 另有 Maximum output current 20 A for 10 sec，不影響答案。

## W4-23

- 題目：PJI106 的 STO 輸入電壓範圍是多少？
- 答案：5 ~ 30 VDC
- Writer：pji106 s6「Control Specifications」，證據「STO1、STO2 (5~30VDC)」；pji106 s15「Wiring Diagrams」，證據「5 ~ 30VDC」
- Verifier：只列 pji106 s6「STO1、STO2 (5~30VDC)」（s15 為 missed）
- 我讀 s15：內容是圖面文字的逐行傾印（J3、6 STO1、7 STO2、5 ~ 30VDC、+5VDC、3K3、8 STO-OUT…），「5 ~ 30VDC」只靠相鄰位置暗示與 STO1/STO2 的關係，文字本身沒有寫「STO 輸入電壓」。
- 建議：採 verifier 的集合 {pji106 s6}，把 s15 移出 relevant。理由：s6 的規格表明文寫出 STO1、STO2 與 5~30VDC；s15 只是圖面文字，是否為 STO 電壓需靠圖面排版推測，文字本身未陳述答案。若操作員認為圖面相鄰足以視為陳述，可保留 s15（影響僅是多一個可接受 section）。

---

## 總表

| id | recommendation |
|---|---|
| W3-01 | 不照原題保留；改寫為 DEV 驅動器的 TPDO 1800h sub03；relevant = {canopen s12, s36}（或刪題）；記入文件勘誤 |
| W3-07 | 維持 writer：{canopen s80} |
| W3-09 | 維持 writer：{canopen s114} |
| W3-14 | 合併：{canopen s113, s125, s130} |
| W3-15 | 維持 writer：{canopen s158} |
| W3-18 | 維持 writer：{canopen s91} |
| W4-05 | 合併：{mit s6, s8} |
| W4-16 | 維持 writer：{pji78 s5}（缺項推論，可接受；或改寫成列舉模式） |
| W4-17 | 合併：{pji78 s3, s4} |
| W4-23 | 採 verifier：{pji106 s6} |

文件勘誤（彙整）：canopen s54/s68 (M0X、OMSX PDO Setting) 的 InhibitTime 單位與 s12/s36/s60 矛盾（TPDO 寫 0.1us，RPDO 寫 0.1ms，疑似欄位寫反）；s36/s60 的 RPDO InhibitTime 寫 0.1us，亦為誤植。

## C. 隨機抽查 15 題（新題，含 holdout；固定亂數種子 15）

每題看：問題像不像客戶會問、答案對不對、對到的節對不對。每題打 ✅ 或 ❌（附一句原因）。

### W1-02（technical_identifier，PASS）
- 問題：收到 EMCY 錯誤碼 8250h，代表驅動器出了什麼問題？
- 答案：RPDO timeout
- 對到：canopen s22「6 EMCY ( Emergency Object )」；證據：`8250h        | RPDO timeout`
- 判定：

### W1-03（technical_identifier，PASS）
- 問題：3047h 這個 index 是存什麼資料的，可以寫入嗎
- 答案：Warning History（警告履歷），唯讀 (R)
- 對到：canopen s33「8.2 二、 Dexmart drive 參數」；證據：`3047h          | ARRAY  | R     | 創盟Warning History`
- 判定：

### W1-05（technical_identifier，PASS）
- 問題：CAN ID 0x100 的 time stamp 報文，你們驅動器有支援嗎
- 答案：不支援（DEXMART 驅動器 是否支援 = No）
- 對到：canopen s3「3 Pre-defined CAN-IDs」；證據：`| 100h                     | CiA301          | Time stamp時間戳報文                      | No`
- 判定：

### W1-08（protocol_howto，PASS）
- 問題：我的線性平台是 2048 ppr 編碼器、沒有減速機、螺桿導程 5mm，想讓位置單位直接是 mm，6092h 要填多少
- 答案：6092h Sub-index 01h = 5、Sub-index 02h = 1（另 608Fh = 2048/1，6091h = 1/1）
- 對到：canopen s96「17.2.4 4. 實際應用範例 > 17.2.4.1 範例 : 線性平台配置」；證據：`6092h (Feed Constant):
  - Sub-index 01h = 5
  - Sub-index 02h = 1`
- 判定：

### W1-15（escalation，ESCALATE）
- 問題：我們做手術輔助機械臂，想用 CANopen 控制你們的驅動器。EMCY 一發出來，能保證馬達一定在多少毫秒內安全停住嗎？
- 答案：需轉人工／工程確認（安全關鍵應用，文件無此保證）
- 對到：無（文件沒有答案）
- 判定：

### W2-04（exact_spec，PASS）
- 問題：pji57 的驅動器電壓掉到多少伏以下會跳欠壓保護？
- 答案：18 VDC
- 對到：pji57 s4「Technical Data > Power Specifications」；證據：`| Undervoltage                 | VDC     | 18             |`
- 判定：

### W2-06（cross_product_disambiguation，PASS）
- 問題：PJI78 的額定轉矩是幾 Nm？
- 答案：6 Nm
- 對到：pji78 s0「規格(SPEC.)」；證據：`| 額定轉矩 (Rated Torque) [Nm]  | 6           |`
- 判定：

### W2-12（alias，PASS）
- 問題：OMS2C 的 CAN 接頭要買哪個型號的插座？
- 答案：SM02B-GHS-TB(LF)(SN)
- 對到：pji106 s8「General Specifications」；證據：`CANBUS: SM02B-GHS-TB(LF)(SN)`
- 判定：

### W2-16（technical_identifier，PASS）
- 問題：MIT 模式送 FF FF FF FF FF FF FF FD 這包是做什麼的？
- 答案：Exit Motor Mode (disable the motor)
- 對到：mit s3「1.2  2. 失能電機（ Exit Motor Mode ）」；證據：`Data   : FF FF FF FF FF FF FF FD`
- 判定：

### W3-09（protocol_howto，PASS）
- 問題：CiA402 的 PP 模式，想中斷目前動作馬上跑到新的目標位置，操作順序是什麼？
- 答案：Single set-point (change set immediately = 1): write 607Ah, Controlword bit5 = 1, bit4 0->1 rising edge; drive replans at once
- 對到：canopen s114「17.3.8  8. 定位模式詳解 > 17.3.8.1  1. 單一設定點模式 (Change set immediately = 1)」；證據：`1. 寫入目標位置 (0x607A)`
- 對到：canopen s114「17.3.8  8. 定位模式詳解 > 17.3.8.1  1. 單一設定點模式 (Change set immediately = 1)」；證據：`3. Controlword bit 4 = 0 → 1 ( 上升緣觸發 )`
- 判定：

### W3-11（protocol_howto，PASS）
- 問題：歸原點做完以後，怎麼從 statusword 判斷是成功完成的？
- 答案：bit13 = 0, bit12 = 1, bit10 = 1 (homing completed successfully)
- 對到：canopen s135「17.6.4  4. Statusword 位元定義 (HM Mode)」；證據：`|        0 |        1 | 1        | 歸原程序成功完成       |`
- 判定：

### W3-13（protocol_howto，PASS）
- 問題：Multi-Drive Lite 下 JG 指令如果我給 30 r/min，馬達實際會怎麼轉？
- 答案：Speed stays at 60 r/min (a non-zero set speed below 60 r/min is held at 60 r/min)
- 對到：canopen s75「15.2  Multidrive 指令」；證據：`| JG       | 01h        | 1          | 啟動 / 停止與轉速設定。 DATA > 0 馬達 CW 運轉，轉速 /Duty 為 DATA 。 DATA < 0 馬達 CCW 運轉，轉速為 /Duty DATA 。 DATA = 0 馬達停止。 ( 停止方式由 STOP-MODE 設定 ) STOP-MODE = ON: 剎車急停 STOP-MODE = OFF: 減速停止 速度控制模式若 DATA 設定轉速小於 60r/min( 且不為 0): 轉速將維持 60r/min 。 | FREE = OFF EBRAKE = OFF Motor State != Wait Motor State != STO | Signed int (16bits) + : CW 運轉 - : CCW 運轉 0 : 停止 速度模式 : 目標轉速 r/min Duty 模式 : PWM Duty 0.1% |`
- 判定：

### W4-03（technical_identifier，PASS）
- 問題：MIT 回傳的 error code 是 0x1，是哪裡出問題？
- 答案：啟動失敗（UVW 斷路）
- 對到：mit s14「3.2 錯誤碼（ Byte[0] 高 4 bits ）」；證據：`0x1 | 啟動失敗 ( UVW 斷路 )`
- 判定：

### W4-10（cross_product_disambiguation，PASS）
- 問題：PJI-57 的 IO 排線接頭是哪個型號的？
- 答案：BM09B-GHS-TBT(LF)(SN)
- 對到：pji57 s7「General Specifications」；證據：`BM09B-GHS-TBT(LF)(SN)`
- 判定：

### W4-23（cross_product_disambiguation，PASS）
- 問題：PJI106 的 STO 輸入電壓範圍是多少？
- 答案：5 ~ 30 VDC
- 對到：pji106 s6「Control Specifications」；證據：`STO1、STO2 (5~30VDC)`
- 對到：pji106 s15「Wiring Diagrams」；證據：`5 ~ 30VDC`
- 判定：
