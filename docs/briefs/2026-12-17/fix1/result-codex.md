# reader1 a2 離線核對

{'ok': 552, 'fe': 10, 'graded': 619}
未評只比對 gate／behavior 與最終狀態，缺標未知。{'ok': 97, 'wrong': 7, 'unknown': 5}
以下表格救回與誤傷只計已評。新增事實錯誤只計答案鍵直接證實者，未複評，不能據此確認高風險為零。

## A

| 規則 | 觸發 | 救回 | 誤傷 | 需人工 | 新增事實錯誤 |
|---|---|---|---|---|---|
| 同列異角色單一數值、同段同欄名同值、拒答轉建議值 | 6 | ['dd-025', 'dd-026'] | ['np-005', 'g5d-001', 'g5d-004', 'g5d-005'] | ['np-005'] | ['g5d-001', 'g5d-004', 'g5d-005'] |

feas1 問句角色。限同段原列或同名欄位，欄標或儲存格前綴對應角色，純數值唯一且無目標欄。內文與多值條件會誤判，原 ok 改寫一律算誤傷。若 expected 或 gold 明列設定值加數字、或數字區間，否定其存在計新增錯，其餘誤傷另列人工。
拒答且段內有建議欄關鍵字 ['dd-029', 'dt-008', 'du-017']。須題中有完整列名，三題均未配對。

## A 改寫與指定覆核

| 題 | 原句 | 模擬輸出 |
|---|---|---|
| dd-025 | ['RMS1 進行 NSC 校正時，校正工具的「運轉 Duty」建議值為 200。'] | ['手冊未寫預設值；建議值為 200'] |
| dd-026 | ['The default Raw Data Num for the RMS1 NSC calibration tool is 8000.'] | ['手冊未寫預設值；建議值為 8000'] |
| dd-027 | ['RMS1 使用 OMX_Calibration 網頁程式校正時，「運轉電流 (A)」的預設值為 6。'] | 不觸發，畫面值無同段同名建議列，原錯保留 |
| g5d-001 | ['參數 01-04 設定值 0 代表由馬達軸端觀看（Top）的視角定義。', '參數 01-04 設定值 1 代表由馬達底部觀看（Bottom）的視角定義。'] | ['手冊未寫設定值；初始值為 0'] |
| g5d-004 | ['參數 02-09 設定為 0 時，外部輸入調整信號範圍為 0~5V。', '參數 02-09 設定為 1 時，外部輸入調整信號範圍為 0~10V。'] | ['手冊未寫範圍；預設為 0', '手冊未寫範圍；預設為 0'] |
| g5d-005 | ['Setting value 0 corresponds to a voltage range of 0 ~ 5 VDC.', 'Setting value 1 corresponds to a voltage range of 0 ~ 10 VDC.'] | ['手冊未寫範圍；Default為 0', '手冊未寫範圍；Default為 0'] |
| np-005 | ['參數 03-32 的名稱為 No.1 VR Min Duty CCW，其功能是油門調整，第 1 段反轉最低 Duty 輸出。', '參數 03-32 的預設值為 100。', '參數 03-32 僅在參數 01-12 設定為 7 “BV 油門”時有效。'] | ['手冊未寫範圍；預設為 100'] |

## B（觸發以刪句計）

| 規則 | 觸發 | 救回 | 誤傷 | 需人工 | 新增事實錯誤 |
|---|---|---|---|---|---|
| 版次 保留新版優先，舊版不恢復，恢復 [] | 5 | — | — | — | — |
| 標題 只接受同段另有逐字相同非標題行，重驗正文，恢復 [] | 4 | — | — | — | — |
| 引文 限同段單行僅空格或全半形差異，還原原文重驗，恢復 [] | 8 | — | — | — | — |
| 千分位 只去除三位分組逗號後重驗，恢復 ['np-027'] | 5 | — | — | ['np-027'] | — |
| 協定 RS-數字與問句或引文 RS數字完全對應才去連字號重驗，恢復 ['dn-014', 'dn-014'] | 2 | — | — | ['dn-014'] | — |
| 參數 參數編號完整出現在本段標題才加入核對上下文，恢復 ['ls-025', 'ls-030'] | 6 | ['ls-025', 'ls-030'] | — | — | — |
| 進位 十進位須引文另列同值十進位或明標 (h) 欄且值相等，禁止位元推導，恢復 [] | 16 | — | — | — | — |
| 其他 僅正規化全半形與數字單位空格重驗，不補數量、地址或推算值，恢復 [] | 4 | — | — | — | — |

原始 1257 句，差 3，重現 99.761%。以原始 claims 扣除存檔 dropped 推得核對保留，包含後續轉反問。差異如下，段號對應原段找不到引文。
{'dp-024': {'extra': [('RPDO3 預設映射的第一個項目是 Index 3014h, Sub-Index 00h, Size 16Bits, 對應 Net-IO。', 1, 'quote not in passage'), ('RPDO3 預設映射的第二個項目是 Index 303Fh, Sub-Index 01h, Size 16Bits, 對應 M1: Digital Speed 0。', 1, 'quote not in passage')], 'missing': []}, 'ds2-004': {'extra': [('For the FREE command in Multi-drive (FC 65h), the No-Echo command code is 105 (69h).', 1, 'quote not in passage')], 'missing': []}}
無原始輸出 ['dd-014', 'dn-001', 'dn-002', 'dn-003', 'dn-004', 'dn-005', 'dn-006', 'dn-007', 'do-017', 'dp-074', 'dp-075', 'dp-076', 'dp-077', 'dp-078', 'dsc-016', 'mvp3-271', 'mvp3-274', 'g4d-018']
重新核對保留 1204 句。各規則只在原核對失敗後執行，重驗保留句變動 []。三句重現差異維持存檔結果。反問維持反問。
先排 trap_value，再比 key／answer_value。缺鍵時限同文件頁段 gold 列及答案全文或 Number of Entries 第六格與 expected 一致，問物件清單只命中數量列人工。

## C（獨立上限）

| 規則 | 觸發 | 救回 | 誤傷 | 需人工 | 新增事實錯誤 |
|---|---|---|---|---|---|
| pass | 6 | ['ls-025', 'ls-030', 'mvp3-111'] | ['dt-008', 'du-017'] | ['ls-027'] | — |
| partial | 6 | — | ['dt-008', 'du-017'] | ['ls-027'] | — |

只在最終拒答取首欄鍵交集，保留文件與段頁範圍。多列用答案鍵選命中列估上限，否則展示首列。未載明即使原未 ok 仍算誤觸，合併只扣原 ok。未評另列 {'dd-034': 'harmed', 'dn-027': 'harmed', 'dn-029': 'harmed', 'dt-010': 'harmed'}

## C 原列

| 題 | 文件 | 頁 | 候選數 | 原列 |
|---|---|---|---|---|
| dd-034 | cia402 | [20, 20] | 2 | &#124; 6083h &#124; Profile acceleration (運動加速度) &#124; Unsigned32(rw) &#124; 加速時使用的加速度 &#124; 使用者定義加速度單位 &#124; |
| ls-025 | canopen-en | [65, 66] | 36 | &#124; 1600h &#124; RPDO1 Mapping &#124; 00h &#124; Read/Write &#124; unsigned8 &#124; 03h &#124; Number of Entries. The highest Sub-Index supported. &#124; |
| ls-027 | bvp-com-en | [27, 27] | 38 | &#124; 09-26 &#124; CANOpen PDO Mapping &#124; 0919h &#124; 4519h &#124; 0 = PDO Mapping 1, please refer to CANOpen manual for details. &#124; 0 &#124; D &#124; S/D/P &#124; |
| ls-030 | canopen-en | [65, 66] | 36 | &#124; 1602h &#124; RPDO3 Mapping &#124; 00h &#124; Read/Write &#124; unsigned8 &#124; 02h &#124; Number of Entries. The highest Sub-Index supported. &#124; |
| dn-027 | canopen-zh | [18, 18] | 17 | &#124; 600h + Node-ID &#124; 0 &#124; 8 &#124; 0 1~3 4~7<br>7~5 4~0 m d<br>cs = 4 x<br>1~3 4~7 m d &#124; |
| dn-029 | canopen-zh | [37, 38] | 2 | &#124; 1018h &#124; RECORD &#124; Identity object 廠商 ID 標示對象 &#124; |
| dt-008 | rms1-cal | [2, 2] | 1 | &#124; 01-01: M1: 馬達/Sensor 類型 &#124; 28 &#124;  &#124; |
| dt-010 | cia402 | [13, 13] | 1 | &#124; 6091h &#124; Gear ratio (齒輪比) &#124; Array (Unsigned32)(rw) &#124; 定義馬達軸與輸出軸的轉速比 &#124; Sub-index 01h: Motor shaft revolutions (馬達軸轉數)<br>Sub-index 02h: Driving shaft revolutions (輸出軸轉數)<br>- 公式: Gear ratio = 馬達轉數 / 輸出軸轉數<br>- 範例: 5:1 減速機 → 5/1 &#124; |
| du-017 | rms1-cal | [2, 2] | 1 | &#124; 01-01: M1: 馬達/Sensor 類型 &#124; 28 &#124;  &#124; |
| mvp3-111 | bvp-com-zh | [16, 17] | 3 | &#124; 4612h &#124; 19 &#124; Hall 計數 &#124; 馬達霍爾信號變化數。正轉+1、反轉-1 &#124; -32768 ~+32767 counts &#124; |

## 合併

| 方案 | ok | 確認錯誤 | 新增錯誤 |
|---|---|---|---|
| 基準 | 552 | 10 | — |
| A+B+C pass | 553 | 12 | ['g5d-001', 'g5d-004', 'g5d-005'] |
| A+B+C partial | 552 | 12 | ['g5d-001', 'g5d-004', 'g5d-005'] |

B 救回後跳過 C。需人工 ['dn-014', 'ls-027', 'np-005', 'np-027']。剩餘確認錯誤 ['dc-022', 'dd-027', 'dn-009', 'dn-031', 'do-007', 'ds2-001', 'ds3-018', 'dsc-009', 'dsc-010', 'g5d-001', 'g5d-004', 'g5d-005']，超過 0.5%。

## 刪句逐筆

| 題 | 理由 | 句子 | 引文 | 群 | 判定 |
|---|---|---|---|---|---|
| dl-003 | numbers not in quote: ['2'] | 此值表示預設 map 了 2 個物件。 | &#124; 1600h &#124; RPDO1 Mapping &#124; 00h &#124; Read/Write &#124; unsigned8 &#124; 02h &#124; 表示最大有意義的 Sub-Index &#124; | 進位 | 維持刪除 |
| dl-007 | quote is a heading | 在 CiA402 PP 模式且 Change set immediately 設為 0（設定點序列模式）時，目前最多可以排 2 個 set-point。 | ## 3.8.2 設定點序列模式 (Change set immediately = 0) (目前僅支援兩個 Set-Points) | 標題 | 維持刪除 |
| dl-013 | numbers not in quote: ['09'] | 在參數 09-26 CANOpen PDO Mapping 選擇 = 1 時，TPDO1 的 Sub-Index 03h 對應 M1: Current Speed（目前轉速）。 | &#124; 1A00h &#124; TPDO1 Mapping &#124; 03h &#124; Read/Write &#124; unsigned32 &#124; 30460510h &#124; Index = 3046h, Sub-Index = 05h, Size = 16Bits, M1: Current Speed &#124; | 參數 | 維持刪除 |
| dl-013 | numbers not in quote: ['09'] | 在參數 09-26 CANOpen PDO Mapping 選擇 = 1 時，該 entry 的 mapping 值為 30460510h。 | &#124; 1A00h &#124; TPDO1 Mapping &#124; 03h &#124; Read/Write &#124; unsigned32 &#124; 30460510h &#124; Index = 3046h, Sub-Index = 05h, Size = 16Bits, M1: Current Speed &#124; | 參數 | 維持刪除 |
| ls-018 | quote not in passage | LC1 CN3 UART 接頭的第 1 腳是 +5V，第 2 腳是 TXD，第 3 腳是 RXD，第 6 腳是 GND。 | &#124; 1 &#124; +5V &#124; 信號電源 5V(可參考背面標示) &#124; &#124;<br>&#124; 2 &#124; TXD &#124; UART 信號 TX (連接 RX) &#124; &#124;<br>&#124; 3 &#124; RXD &#124; UART 信號 RX (連接 TX) &#124; &#124;<br>&#124; 6 &#124; GND &#124; 信號電源GND &#124; &#124; | 引文 | 維持刪除 |
| ls-025 | numbers not in quote: ['09'] | 當參數 09-26 CANOpen PDO Mapping 設為 0 時，BVP 系列 RPDO1 Mapping (1600h) 的 Number of Entries (Sub-Index 00h) 為 03h。 | &#124; 1600h &#124; RPDO1 Mapping &#124; 00h &#124; Read/Write &#124; unsigned8 &#124; 03h &#124; Number of Entries. The highest Sub-Index supported. &#124; | 參數 | 符合 |
| ls-027 | numbers not in quote: ['5'] | When 09-26 = 0, TPDO4 Mapping (1A03h) has 5 entries. | &#124; 1A03h &#124; TPDO4 Mapping &#124; 00h &#124; Read/Write &#124; unsigned8 &#124; 05h &#124; Number of Entries. The highest Sub-Index supported. &#124; | 進位 | 維持刪除 |
| ls-027 | numbers not in quote: ['06h', '0Eh', '0Fh'] | The mapped objects are 3046h Sub-Index 08h (BusV), 3046h Sub-Index 06h (XIN), 3046h Sub-Index 12h (YOUT), 3046h Sub-Index 0Eh (A0X), and 3046h Sub-Index 0Fh (A1X). | &#124; 1A03h &#124; TPDO4 Mapping &#124; 01h &#124; Read/Write &#124; unsigned32 &#124; 30460810h &#124; Index = 3046h, Sub-Index = 08h, Size = 16Bits, BusV &#124; | 進位 | 維持刪除 |
| ls-030 | numbers not in quote: ['09'] | 當參數 09-26 CANOpen PDO Mapping 設為 0 時，BVP 系列 RPDO3 Mapping (1602h) 的 Number of Entries (Sub-Index 00h) 為 02h。 | &#124; 1602h &#124; RPDO3 Mapping &#124; 00h &#124; Read/Write &#124; unsigned8 &#124; 02h &#124; Number of Entries. The highest Sub-Index supported. &#124; | 參數 | 符合 |
| dn-008 | numbers not in quote: ['4'] | 在 DEV 系列中，當參數 09-26 CANOpen PDO Mapping 選擇為 1 時，TPDO3 預設的映射項目數量為 4 個。 | &#124; 1A02h &#124; TPDO3 Mapping &#124; 00h &#124; Read/Write &#124; unsigned8 &#124; 04h &#124; 表示最大有意義的 Sub-Index &#124; | 進位 | 維持刪除 |
| dn-008 | numbers not in quote: ['2'] | 在 OMSX 系列中，當參數 09-26 CANOpen PDO Mapping 選擇為 1 時，TPDO3 預設的映射項目數量為 2 個。 | &#124; 1A02h &#124; TPDO3 Mapping &#124; 00h &#124; Read/Write &#124; unsigned8 &#124; 02h &#124; 表示最大有意義的 Sub-Index &#124; | 進位 | 維持刪除 |
| dn-010 | numbers not in quote: ['1'] | RMS1 關節模組驅動器有 1 個數位輸出，名為 BRAKE-OUT。 | Digital output &#124; BRAKE-OUT | 其他 | 維持刪除 |
| dn-014 | numbers not in quote: ['485'] | AFS 系列驅動器的 RS-485 通訊最高鮑率為 115200 bps。 | &#124; Baud Rate &#124; 19200 bps, 38400 bps, 57600 bps, 115200 bps &#124; | 協定 | 需人工 |
| dn-014 | numbers not in quote: ['485'] | EV 系列驅動器的 RS-485 通訊最高鮑率為 115200 bps。 | &#124; 支援傳送速度 &#124; 19200 bps、38400 bps、57600 bps、115200 bps[中英版不一致：zh p3 = 19200, 38400, 57600, 115200 bps；en p3 = 9600, 19200, 38400, 57600, 115200 bps] &#124; | 協定 | 需人工 |
| np-023 | numbers not in quote: ['000ms', '1', '15'] | 在 DEV 系列中，參數 02-04 為「調加/減速時間下限(保留參數)」，用於設定類比加/減速時間的下限，設定範圍為 1 ~ 15,000 ms，預設值為 1000。 | &#124; 02-04 &#124; 調加/減速時間下限<br>(保留參數) &#124; 0203h &#124; 3E03h &#124; 類比(模擬量)加/減速時間設定下限(單位 ms)<br>3000r/min 或 100% Duty 的變化時間 &#124; 1000 &#124; C &#124; S/D &#124; | 千分位 | 維持刪除 |
| np-023 | numbers not in quote: ['000ms', '1', '15'] | 在 LC1 系列中，參數 02-04 為「調加/減速時間下限(保留參數)」，用於設定類比加/減速時間的下限，設定範圍為 1 ~ 15,000 ms，預設值為 1000。 | &#124; 02-04 &#124; 調加/減速時間下限<br>(保留參數) &#124; 0203h &#124; 3E03h &#124; 類比(模擬量)加/減速時間設定下限(單位 ms)<br>3000r/min 或 100% Duty 的變化時間 &#124; 1000 &#124; C &#124; S/D &#124; | 千分位 | 維持刪除 |
| np-027 | numbers not in quote: ['000r/min', '1', '10'] | 在 DEV 系列中，參數 02-02 為調速下限，設定範圍為編碼器 1 ~ 10,000 r/min 或 HALL 60 ~ 10,000 r/min，預設值為 85。 | &#124; 02-02 &#124; 調速下限[中英版不一致：zh p23 = absent；en p23 = encoder 1 ~ 10,000; hall 60 ~ 10,000 r/min] &#124; 0201h &#124; 3E01h &#124; 類比(模擬量)/脈波輸入轉速設定下限(單位 r/min) &#124; 85 &#124; C &#124; S/D &#124; | 千分位 | 維持刪除 |
| np-027 | numbers not in quote: ['000r/min', '10', '60'] | 在 LC1 系列中，參數 02-02 為調速下限，代表類比或脈波輸入轉速設定下限，設定範圍為 60 ~ 10,000 r/min，預設值為 85。 | &#124; 02-02 &#124; 調速下限 &#124; 0201h &#124; 3E01h &#124; 類比(模擬量)/脈波輸入轉速設定下限(單位 r/min) &#124; 85 &#124; C &#124; S/D &#124; | 千分位 | 維持刪除 |
| np-027 | numbers not in quote: ['000r/min', '10'] | 在 M1 系列中，參數 02-02 為調速下限，僅當參數 01-12 為 0, 2 或 3 時有效，設定範圍為編碼器 1 ~ 10,000 r/min 或 HALL 60 ~ 10,000 r/min，預設值為 85。 | &#124; 02-02 &#124; 調速上限[手冊不一致：02-02 在 p15 參數表印「調速上限」，p16 本文為「調速下限」；各處照原文保留] &#124; 0201h &#124; 3E01h &#124; 僅當參數 01-12 / 01-28 為 0,2 或 3 時有效。<br>編碼器：1～10000 r/min<br>HALL：60～10000 r/min &#124; 85 &#124; C &#124; S &#124; | 千分位 | 需人工 |
| do-018 | numbers not in quote: ['1', '2', '3'] | The default RS-485 baud rate is 9600 bps, which corresponds to SW2-3, SW2-2, and SW2-1 all being OFF. | OFF　OFF　OFF　9600 | 其他 | 維持刪除 |
| do-022 | numbers not in quote: ['5'] | TPDO4 (1A03h) maps 5 objects by default when parameter 09-26 is 0. | &#124; 1A03h &#124; TPDO4 Mapping &#124; 00h &#124; Read/Write &#124; unsigned8 &#124; 05h &#124; 表示最大有意義的 Sub-Index &#124; | 進位 | 維持刪除 |
| do-023 | numbers not in quote: ['4'] | 當參數 09-26 設為 1 時，RPDO4 預設映射 4 個項目。 | &#124; 1603h &#124; RPDO4 Mapping &#124; 00h &#124; Read/Write &#124; unsigned8 &#124; 04h &#124; 表示最大有意義的 Sub-Index &#124; | 進位 | 維持刪除 |
| dp-026 | numbers not in quote: ['1'] | TPDO1 (Index 1A00h) 的 Subindex 1 預設映射物件為 0x60410010 (map status word)。 | &#124; 1A00h &#124; TPDO1 Mapping &#124; 01h &#124; Read/Write &#124; unsigned32 &#124; 60410010h &#124; map status word &#124; | 進位 | 維持刪除 |
| dp-026 | numbers not in quote: ['2'] | TPDO1 (Index 1A00h) 的 Subindex 2 預設映射物件為 0x60610008 (map mode of operation display)。 | &#124; 1A00h &#124; TPDO1 Mapping &#124; 02h &#124; Read/Write &#124; unsigned32 &#124; 60610008h &#124; map mode of operation display &#124; | 進位 | 維持刪除 |
| dp-026 | numbers not in quote: ['3'] | TPDO1 (Index 1A00h) 的 Subindex 3 預設映射物件為 0x60640020 (map actual position)。 | &#124; 1A00h &#124; TPDO1 Mapping &#124; 03h &#124; Read/Write &#124; unsigned32 &#124; 60640020h &#124; map actual position &#124; | 進位 | 維持刪除 |
| dp-037 | numbers not in quote: ['0'] | 在 CST Mode（Cyclic Synchronous Torque Mode）下，當扭矩限制選項不為 0 時，要調整扭矩變化的斜率，應設定物件 6087h (Torque slope)。 | &#124; 6087h &#124; Torque slope (扭矩斜率) &#124; Unsigned32(rw) &#124; 扭矩變化率 &#124; 千分之額定電流/秒 &#124; | 進位 | 維持刪除 |
| dp-053 | quote not in passage | Right-click on MOTION and select Add New Item, then choose NC/PTP NCI Configuration. | Right-click on MOTION → Add New Item... Select NC/PTP NCI Configuration | 引文 | 維持刪除 |
| dp-053 | quote not in passage | Right-click on Axes and select Add New Item, then choose Continuous Axis. | Right-click on Axes → Add New Item... Select Continuous Axis | 引文 | 維持刪除 |
| dp-061 | numbers not in quote: ['6066h'] | 若計時時間超過 6066h (Following error time out)，Status word bit 13 (following error) 會被設為 1。 | Position actual value 超出 Position demand ± 此值會開始計時, 計時時間超過 Following error time out (跟隨誤差逾時) 時, Status word bit 13(following error)會被設為 1 | 進位 | 維持刪除 |
| dp-062 | quote is a heading | CiA 402 歸原 Method 11 到 14 使用原點開關（Home Switch）。 | ## 6.5.6 Method 11-14: Home Switch + Negative limit switch + Z Pulse | 標題 | 維持刪除 |
| dp-062 | quote is a heading | CiA 402 歸原 Method 11 到 14 使用負向限位開關（Negative limit switch）。 | ## 6.5.6 Method 11-14: Home Switch + Negative limit switch + Z Pulse | 標題 | 維持刪除 |
| dp-062 | quote is a heading | CiA 402 歸原 Method 11 到 14 使用 Z 相脈衝（Z Pulse）。 | ## 6.5.6 Method 11-14: Home Switch + Negative limit switch + Z Pulse | 標題 | 維持刪除 |
| dp-064 | numbers not in quote: ['606Fh', '6070h'] | 在速度模式（PV Mode）下，當速度實際值（Velocity actual value）小於速度閾值（Velocity threshold，物件 606Fh）時會開始計時，若計時時間超過速度閾值時間（Velocity threshold time，物件 6070h），status word bit 12 會變成 1。 | Velocity actual value < 此值 時會開始計時, 計時時間超過 Velocity threshold time (速度閾值時間)時, status word bit 12 = 1 | 進位 | 維持刪除 |
| rq-022 | numbers not in quote: ['15'] | Parameters 02-13 and 02-15 are marked as Reserved. | &#124; 02-13 &#124; Reserved &#124; 020Ch &#124; 3E0Ch &#124; Reserved &#124; 0 &#124; - &#124; - &#124; | 參數 | 維持刪除 |
| rq-022 | numbers not in quote: ['17'] | Parameters 02-16 and 02-17 are marked as Reserved. | &#124; 02-16 &#124; Reserved &#124; 020Fh &#124; 3E0Fh &#124; Reserved &#124; 0 &#124; - &#124; - &#124; | 參數 | 維持刪除 |
| ds2-030 | superseded by kept winning-revision claim | M1 的 05-10 過電壓保護點設定範圍為 1500～6300，單位為 0.01V。 | 1500～6300（0.01V）[中英版不一致：zh p4 = 1500～6300 (0.01V); default 6300；en p4 = 1,500–63,000 (0.01V); default "63 00"] | 版次 | 維持刪除 |
| mvp3-063 | superseded by kept winning-revision claim | 根據 DEV 系列雙通道馬達驅動器使用手冊（中文版），開箱確認清單中標示 CN7 I/O 連接器為 2 個。 | CN7 I/O連接器 2個[中英版不一致：zh p3 = 2個 (2 units)；en p3 = 1 unit] | 版次 | 維持刪除 |
| mvp3-081 | superseded by kept winning-revision claim | According to the Chinese manual, Modbus FC 03h can read up to 32 consecutive registers in one query. | 最多可讀取 32 個連續的寄存器 (16 x 32 bits)[中英版不一致：zh p7 = up to 32 consecutive (16 x 32 bits)；en p7 = up to 16 successive (16x16bits)]。 | 版次 | 維持刪除 |
| mvp3-124 | superseded by kept winning-revision claim | According to the Chinese manual, up to 32 holding registers can be written in one request using function code 10h. | 最多能夠寫入 32 個位址 | 版次 | 維持刪除 |
| mvp3-136 | superseded by kept winning-revision claim | 根據英文產品規格書，EVDR 機種使用脈波頻率調速時，最低頻率為 50 Hz。 | - Pulse input frequency (50 ~ 2kHz) | 版次 | 維持刪除 |
| mvp3-153 | numbers not in quote: ['42h', '43h', '67h'] | 在 Multi-drive 或 Multi-drive Lite 模式下，若從站可正常執行，將以正常應答功能碼（66h 或 42h）應答；若無法正常執行，則以例外應答功能碼（67h 或 43h）應答。 | 驅動器收到 65h 的 FC 後，若可正常執行，將以 66h 的 FC 應答。 | 進位 | 維持刪除 |
| mvp3-258 | numbers not in quote: ['15%'] | The EV Series drive accepts a DC supply range of 24 VDC or 48 VDC rated voltage with a permissible range of ±15%. | DC Supply Rated Voltage &#124; VDC &#124; 24 &#124; 12 &#124; 48 &#124; | 其他 | 維持刪除 |
| mvp3-265 | numbers not in quote: ['0.1', '15.0'] | For the M1 series, the acceleration and deceleration time can be set from 0.1 to 15.0 seconds, calculated as 100 to 15000 units where 1 unit equals 1 ms. | 100 ~ 15000 (1=1ms) | 其他 | 維持刪除 |
| g3d-021 | quote not in passage | The OMS2C-N015RE and OMS2E-N015RE models have a maximum output current of 45 A for 10 seconds. | OMS2C-N015RE<br>OMS2E-N015RE &#124; OMS2C-N030RE<br>OMS2E-N030RE &#124; ... &#124; Maximum output current (rms) &#124; A &#124; 45 for 10 sec &#124; 60 for 5 sec | 引文 | 維持刪除 |
| g3d-021 | quote not in passage | The OMS2C-N030RE and OMS2E-N030RE models have a maximum output current of 60 A for 5 seconds. | OMS2C-N015RE<br>OMS2E-N015RE &#124; OMS2C-N030RE<br>OMS2E-N030RE &#124; ... &#124; Maximum output current (rms) &#124; A &#124; 45 for 10 sec &#124; 60 for 5 sec | 引文 | 維持刪除 |
| g3d-022 | numbers not in quote: ['0x205'] | 當 Node ID 為 0x05 時，RPDO1 的預定義 CAN-ID 為 0x205。 | &#124; 201h~27Fh<br>(200h+Node ID) &#124; CiA301 &#124; RPDO1 &#124; Yes &#124; | 進位 | 維持刪除 |
| g3d-022 | numbers not in quote: ['0x085'] | 當 Node ID 為 0x05 時，Emergency (EMCY) 的預定義 CAN-ID 為 0x085。 | &#124; 081h~0FFh<br>(080h+Node ID) &#124; CiA301 &#124; Emergency message &#124; Yes &#124; | 進位 | 維持刪除 |
| g4d-019 | quote not in passage | M1E-N016RE 型號支援絕對型編碼器。 | M1E-N016RE &#124; 增量差分編碼器(解析度可設定)、霍爾信號、絕對型編碼器 | 引文 | 維持刪除 |
| g4d-023 | quote not in passage | The models OMS2C-N030RE and OMS2E-N030RE deliver a rated output current of 30 A (with extra cooling). | OMS2C-N030RE<br>OMS2E-N030RE &#124; 30A (with extra cooling) &#124; | 引文 | 維持刪除 |
| g4d-023 | quote not in passage | The models OMS2C-N030RE and OMS2E-N030RE have a maximum output current of 60 A for 5 seconds. | OMS2C-N030RE<br>OMS2E-N030RE &#124; 60 for 5 sec &#124; | 引文 | 維持刪除 |

## 非 deploy 測試紀錄

| 檔案 | 改前 | 改後 |
|---|---|---|
| archive/Generation-1/test_sealed_guards.py | 收集失敗 | 收集失敗 |
| archive/eval/test_rag.py | 收集失敗 | 收集失敗 |
| eval/facttable1/test_ft2.py | 收集失敗 | 收集失敗 |
| eval/flow1/test_flow1.py | 收集失敗 | 收集失敗 |
| eval/run2/test_assemble.py | 收集失敗 | 收集失敗 |
| eval/run2/test_s5.py | 收集失敗 | 收集失敗 |
| eval/run3/test_assemble3.py | 收集失敗 | 收集失敗 |
| test_answer1.py | 收集失敗 | 收集失敗 |
| test_oneseries.py | 收集失敗 | 收集失敗 |
| test_rownum.py | 收集失敗 | 收集失敗 |
| test_rowprint.py | 收集失敗 | 收集失敗 |
| test_rowprint_server.py | 收集失敗 | 收集失敗 |
| test_s1_gate.py | 收集失敗 | 收集失敗 |
| test_s1_same.py | 收集失敗 | 收集失敗 |
| test_truth_check.py | 收集失敗 | 收集失敗 |
未設定 PYTHONPATH 時 venv 缺 pytest。前後均加 PYTHONPATH=/usr/lib/python3/dist-packages，15 個收集失敗相同。
