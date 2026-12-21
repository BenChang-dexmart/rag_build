# 同一項目印兩個值：盤點與回答註記（2026-12-21）

操作員：「可能相關搜尋到的答案有兩個 可以兩個都描輸出來」。

- PDF 一律用現行版 `驅動器手冊2/驅動器手冊/`；頁碼是 PDF 頁碼。
- 「先前／現在」兩欄由程式算出：用該列原文與一句寫出該值的回答，分別送進修改前（3d6497e）與修改後的 `mvp4.claim_notices`。這是離線檢查，不是在主機上實問。
- 註記只在回答寫出該值時出現；問同一列的其他內容不會多一句。
- 沒有改 `corpus_v3/src/`，所以不用重建 index。

## 一、語料已更正、與該頁 PDF 印的不同

採用值都是更正後的值，註記會說出此頁印的值與更正依據。

| 系列 | 文件＋頁 | 值 A（該頁印的） | 值 B（採用） | 依據 | 先前 | 現在 | 已逐頁核對 |
|---|---|---|---|---|---|---|---|
| BVP | bvp-com-en 第 15 頁 | 4061h | 4601h | 同頁前後的 4600h、4602h  | 不會 | 會 | 是 |
| BVP | bvp-com-en 第 18 頁 | 4000h ~ 4004h | 4000h ~ 4003h | BVP 中文通訊手冊第 19 頁 | 不會 | 會 | 是 |
| BVP | bvp-com-en 第 46 頁 | 4061h | 4601h | 同手冊第 15 頁監視資料表的順序 | 不會 | 會 | 是 |
| BVP | bvp-com-zh 第 16 頁 | 4061h | 4601h | 同頁前後的 4600h、4602h  | 不會 | 會 | 是 |
| BVP | bvp-ss-en 第 4 頁 | 8 | 9 | 同手冊第 3 頁的腳位表 | 不會 | 會 | 是 |
| BVP | bvp-ss-en 第 4 頁 | 8 | 9 | 同手冊第 3 頁的腳位表 | 不會 | 會 | 是 |
| CANOPEN | canopen-en 第 105 頁 | ms oms ila tr rm ms w sod qs ve f oe so rtso | Function | 中文版第 108 頁 | 不會 | 會 | 是 |
| CANOPEN | canopen-en 第 130 頁 | Deceleration | Acceleration/Deceleration | 中文版第 134 頁 | 不會 | 會 | 是 |
| CANOPEN | canopen-zh 第 146 頁 | 60B7h | 6087h | 同手冊第 144、148 頁 | 不會 | 會 | 是 |
| DEV | dev-com-en 第 16 頁 | 4061h | 4601h | 同手冊第 46 頁 | 不會 | 會 | 是 |
| DEV | dev-com-en 第 17 頁 | 4A61h | 4A01h | 同手冊第 46 頁 | 不會 | 會 | 是 |
| DEV | dev-com-en 第 20 頁 | 0400h ~ 0404h | 0400h ~ 0403h | DEV 中文通訊手冊第 20 頁 | 不會 | 會 | 是 |
| DEV | dev-com-en 第 20 頁 | 4000h ~ 4004h | 4000h ~ 4003h | DEV 中文通訊手冊第 20 頁 | 不會 | 會 | 是 |
| DEV | dev-com-en 第 20 頁 | 04-05 ~ 04-08 | 04-09 ~ 04-12 | 同手冊第 20、21 頁 M2 的編排 | 不會 | 會 | 是 |
| DEV | dev-com-en 第 20 頁 | 0404h ~ 0407h | 0408h ~ 040Bh | 同手冊第 20、21 頁 M2 的編排 | 不會 | 會 | 是 |
| DEV | dev-com-en 第 20 頁 | 4004h ~ 4007h | 4008h ~ 400Bh | 同手冊第 20、21 頁 M2 的編排 | 不會 | 會 | 是 |
| DEV | dev-com-en 第 21 頁 | 04-09 ~ 04-12 | 04-05 ~ 04-08 | 同手冊第 20、21 頁 M2 的編排 | 不會 | 會 | 是 |
| DEV | dev-com-en 第 21 頁 | 0408h ~ 040Bh | 0404h ~ 0407h | 同手冊第 20、21 頁 M2 的編排 | 不會 | 會 | 是 |
| DEV | dev-com-en 第 21 頁 | 4008h ~ 400Bh | 4004h ~ 4007h | 同手冊第 20、21 頁 M2 的編排 | 不會 | 會 | 是 |
| DEV | dev-com-en 第 22 頁 | 3D1Ch | 3D1Dh | 同手冊的位址規則（RAM = EEP + 3C00h） | 不會 | 會 | 是 |
| DEV | dev-com-zh 第 15 頁 | 當 BRAKE 為 ON | 當 EBRAKE 為 ON | DEV 英文通訊手冊第 15 頁 | 不會 | 會 | 是 |
| DEV | dev-com-zh 第 16 頁 | 4061h | 4601h | DEV 英文通訊手冊第 46 頁 | 不會 | 會 | 是 |
| DEV | dev-com-zh 第 20 頁 | 0404h ~ 0407h | 0408h ~ 040Bh | 同手冊第 20、21 頁 M2 的編排 | 不會 | 會 | 是 |
| DEV | dev-com-zh 第 20 頁 | 4004h ~ 4007h | 4008h ~ 400Bh | 同手冊第 20、21 頁 M2 的編排 | 不會 | 會 | 是 |
| DEV | dev-com-zh 第 23 頁 | 3D1Ch | 3D1Dh | 同手冊的位址規則（RAM = EEP + 3C00h） | 不會 | 會 | 是 |
| DEV | dev-um-en 第 3 頁 | 20~70VDC | 24~70VDC | 新版 DEV 規格書第 1、3 頁 | 不會 | 會 | 是 |
| DEV | dev-um-en 第 8 頁 | 20~70VDC | 24~70VDC | 新版 DEV 規格書第 1、3 頁 | 不會 | 會 | 是 |
| DEV | dev-um-en 第 16 頁 | 0400h ~ 0404h | 0400h ~ 0403h | 同表 04-01 ~ 04-04 共 4 個編號、下一組從 0404h（4004h）開始 | 不會 | 會 | 是 |
| DEV | dev-um-en 第 16 頁 | 4000h ~ 4004h | 4000h ~ 4003h | 同表 04-01 ~ 04-04 共 4 個編號、下一組從 0404h（4004h）開始 | 不會 | 會 | 是 |
| DEV | dev-um-en 第 16 頁 | 04-05 ~ 04-08 | 04-09 ~ 04-12 | 同手冊第 17 頁 M2 的編排 | 不會 | 會 | 是 |
| DEV | dev-um-en 第 16 頁 | 0404h ~ 0407h | 0408h ~ 040Bh | 同手冊第 17 頁 M2 的編排 | 不會 | 會 | 是 |
| DEV | dev-um-en 第 16 頁 | 4004h ~ 4007h | 4008h ~ 400Bh | 同手冊第 17 頁 M2 的編排 | 不會 | 會 | 是 |
| DEV | dev-um-en 第 17 頁 | 04-09 ~ 04-12 | 04-05 ~ 04-08 | 同手冊第 17 頁 M2 的編排 | 不會 | 會 | 是 |
| DEV | dev-um-en 第 17 頁 | 0408h ~ 040Bh | 0404h ~ 0407h | 同手冊第 17 頁 M2 的編排 | 不會 | 會 | 是 |
| DEV | dev-um-en 第 17 頁 | 4008h ~ 400Bh | 4004h ~ 4007h | 同手冊第 17 頁 M2 的編排 | 不會 | 會 | 是 |
| DEV | dev-um-zh 第 3 頁 | 20~70VDC | 24~70VDC | 新版 DEV 規格書第 1、3 頁 | 不會 | 會 | 是 |
| DEV | dev-um-zh 第 9 頁 | 20~70VDC | 24~70VDC | 新版 DEV 規格書第 1、3 頁 | 不會 | 會 | 是 |
| DEV | dev-um-zh 第 17 頁 | 0400h ~ 0404h | 0400h ~ 0403h | 同表 04-01 ~ 04-04 共 4 個編號、下一組從 0404h（4004h）開始 | 不會 | 會 | 是 |
| DEV | dev-um-zh 第 17 頁 | 4000h ~ 4004h | 4000h ~ 4003h | 同表 04-01 ~ 04-04 共 4 個編號、下一組從 0404h（4004h）開始 | 不會 | 會 | 是 |
| DEV | dev-um-zh 第 17 頁 | 04-05 ~ 04-08 | 04-09 ~ 04-12 | 同手冊第 17、18 頁 M2 的編排 | 不會 | 會 | 是 |
| DEV | dev-um-zh 第 17 頁 | 0404h ~ 0407h | 0408h ~ 040Bh | 同手冊第 17、18 頁 M2 的編排 | 不會 | 會 | 是 |
| DEV | dev-um-zh 第 17 頁 | 4004h ~ 4007h | 4008h ~ 400Bh | 同手冊第 17、18 頁 M2 的編排 | 不會 | 會 | 是 |
| EV | ev-com-en 第 14 頁 | 4061h | 4601h | EV 使用手冊第 47 頁 | 不會 | 會 | 是 |
| EV | ev-ss-en 第 7 頁 | Drive RS232 RXD | Drive RS232 TXD | EV 中文規格書第 6 頁與同頁 I/O 欄 | 不會 | 會 | 是 |
| EV | ev-ss-en 第 7 頁 | Drive RS232 TXD | Drive RS232 RXD | EV 中文規格書第 6 頁與同頁 I/O 欄 | 不會 | 會 | 是 |
| EV | ev-ss-en 第 8 頁 | ENA-A+ | ENC-A+ | 同頁的圖 | 不會 | 會 | 是 |
| EV | ev-um 第 20 頁 | 3F0Fhh | 3F0Fh | 同表其他位址的寫法 | 不會 | 會 | 是 |
| LC1 | lc1-com 第 14 頁 | ~4004h | ~4003h | 同手冊的位址規則（RAM = EEP + 3C00h） | 不會 | 會 | 是 |
| LC1 | lc1-com 第 14 頁 | 馬達加速時間數位設定 | 馬達減速時間數位設定 | 同列的名稱「數位減速時間」 | 不會 | 會 | 是 |
| LC1 | lc1-com 第 32 頁 | 6.3 | 5.3 | 同手冊的目錄與第 28 頁 | 不會 | 會 | 是 |
| LC1 | lc1-com 第 32 頁 | 6.4 | 5.4 | 同手冊的目錄與第 30 頁 | 不會 | 會 | 是 |
| M1 | m1-ss 第 1 頁 | -20 ~ 45 ℃ | 0 ~ 40 ℃ | 同手冊第 5 頁的工作環境溫度（0℃ ~ 40℃） | 不會 | 會 | 是 |
| M1 | m1-um-en 第 14 頁 | 0400h ~ 0404h | 0400h ~ 0403h | 同表 04-01 ~ 04-04 共 4 個編號、下一組從 0404h（4004h）開始 | 不會 | 會 | 是 |
| M1 | m1-um-en 第 14 頁 | 4000h ~ 4004h | 4000h ~ 4003h | 同表 04-01 ~ 04-04 共 4 個編號、下一組從 0404h（4004h）開始 | 不會 | 會 | 是 |
| M1 | m1-um-zh 第 14 頁 | 0400h ~ 0404h | 0400h ~ 0403h | 同表 04-01 ~ 04-04 共 4 個編號、下一組從 0404h（4004h）開始 | 不會 | 會 | 是 |
| M1 | m1-um-zh 第 14 頁 | 4000h ~ 4004h | 4000h ~ 4003h | 同表 04-01 ~ 04-04 共 4 個編號、下一組從 0404h（4004h）開始 | 不會 | 會 | 是 |

不加註記的更正（只有字樣，沒有值）：`dev-com-en` 第 16、19 頁的 Word 斷掉的交互參照「錯誤! 找不到參照來源」，`m1-um-zh` 第 16、20 頁的錯字「OFFSET對英」。

## 二、同系列不同手冊、不同頁的值不同

兩個值都列出，不替讀者選；回答採用它引用的那一頁。

| 系列 | 項目 | 各處的值（文件＋頁） | 先前 | 現在 | 已逐頁核對 |
|---|---|---|---|---|---|
| BVP | 01-24 預設值 | 10（bvp-com-en 第 20 頁）；0（bvp-com-en 第 21 頁，bvp-com-zh 第 21 頁） | 部分頁會 | 會 | 是 |
| BVP | 01-25 預設值 | 35（bvp-com-en 第 20 頁）；0（bvp-com-en 第 21 頁，bvp-com-zh 第 21 頁） | 部分頁會 | 會 | 是 |
| DEV | 03-05、03-06、03-07、03-08 設定範圍 | 0 ~ 1000 (1=0.01%)（dev-um-en 第 16 頁，dev-com-en 第 20 頁）；0 to 1000 [0.1%]（dev-um-en 第 24 頁） | 部分頁會 | 會 | 是 |
| DEV | 03-21、03-22、03-23、03-24 設定範圍 | 0 ~ 1000 (1=0.01%)（dev-um-en 第 16、17 頁，dev-com-en 第 20 頁）；0 to 1000 [0.1%]（dev-um-en 第 24 頁） | 部分頁會 | 會 | 是 |
| DEV | 03-05、03-06、03-07、03-08、03-21、03-22、03-23、03-24 設定範圍 | 0 ~ 1000 (1=0.01%)（dev-um-zh 第 17 頁，dev-com-zh 第 20 頁）；0 to 1000 [0.1%]（dev-um-zh 第 24 頁） | 部分頁會 | 會 | 是 |
| EV | 02-06 預設值 | 10（ev-um 第 19、21、25、51 頁，ev-com-en 第 21 頁，ev-ss-zh 第 9 頁，ev-ss-en 第 14 頁）；20（ev-um 第 22 頁） | 部分頁會 | 會 | 是 |
| EV | 03-07、03-08 設定範圍 | 0 ~ 1000 (1=0.01%)（ev-um 第 25、27 頁）；0 ~ 1000 (1=0.1 %)（ev-um 第 52 頁） | 會 | 會 | 是 |
| EV | 04-01、04-09 設定範圍 | 1 ~ 100 (1=0.1 s)（ev-um 第 28 頁，ev-ss-zh 第 9 頁）；2 ~ 100 (1=0.1 s)（ev-um 第 48 頁，ev-com-en 第 17 頁） | 部分頁會 | 會 | 是 |
| EV | 06-09、06-10、06-11 設定範圍 | 15: VA-OUT2、16: VA-EN-OUT（ev-um 第 13 頁）；13: VA-OUT2、14: VA-EN-OUT（ev-um 第 50 頁） | 會 | 會 | 是 |
| EV | 08-11 預設值 | 0（ev-um 第 13、24 頁）；1（ev-um 第 51 頁，ev-com-en 第 20 頁） | 部分頁會 | 會 | 是 |
| EV | 09-12 設定範圍 | 0: 無效 0 ~ 1000 ms（ev-um 第 28、39 頁）；0: 無效 0 ~ 10000 ms（ev-um 第 52 頁） | 會 | 會 | 是 |
| M1 | 03-05、03-06、03-07、03-08 設定範圍 | 0 ~ 1000 (1=0.01%)（m1-um-zh 第 14 頁）；0 to 1000 [0.1%]（m1-um-zh 第 20 頁） | 會 | 會 | 是 |
| EV | 04-02、04-03、04-04、04-05、04-06、04-07、04-08、04-10、04-11、04-12、04-13、04-14、04-15、04-16 設定範圍 | 2 ~ 100 (1=0.1 s)（ev-um 第 48 頁，ev-com-en 第 17 頁）；1 ~ 100 (1=0.1 s)（ev-ss-zh 第 9 頁） | 不會 | 會 | 是 |
| EV | 05-01 預設值 | 2（ev-um 第 49、52 頁）；1（ev-com-en 第 18、22 頁） | 不會 | 會 | 是 |
| EV | 05-07 預設值 | 3000（ev-um 第 52 頁）；5000（ev-com-en 第 22 頁） | 不會 | 會 | 是 |
| M1 | 06-03 預設值 | 5（m1-ss 第 6 頁）；8（m1-um-zh 第 9 頁，m1-um-en 第 9 頁） | 不會 | 會 | 是 |
| DEV | 06-16 預設值 | 65535（dev-um-zh 第 12 頁，dev-um-en 第 11 頁）；64767（dev-com-zh 第 26 頁，dev-com-en 第 27 頁） | 不會 | 會 | 是 |
| M1 | 工作溫度 | -20 ~ 45 ℃（m1-ss 第 1 頁）；0℃ ~ 40℃（m1-ss 第 5 頁，m1-um-zh 第 6 頁，m1-um-en 第 6 頁） | 不會 | 會 | 是 |
| DEV | 電源電壓 | 24 ~ 70 VDC（dev-ss 第 1、3 頁）；20~70VDC（dev-um-zh 第 3、9 頁，dev-um-en 第 3、8 頁） | 不會 | 會 | 是 |
| DEV | 報警碼位址（M2） | 0013h（dev-ss 第 7 頁，dev-com-zh 第 13 頁）；0031h（dev-um-zh 第 27 頁，dev-um-en 第 28 頁） | 不會 | 會 | 是 |
| DEV | 數位輸出電流（依輸出種類與條件） | 5 ~ 60VDC 25mA（dev-ss 第 1 頁）；5 至 60 VDC 100 mA（dev-um-zh 第 10 頁，dev-um-en 第 9 頁）；Y0、Y1 為 25 mA max，使用外部電源時 100 mA max；YH0～YH3 為 25 mA max（dev-ss 第 5 頁，dev-um-zh 第 11 頁，dev-um-en 第 10 頁） | 不會 | 部分頁會 | 是 |
| DEV | 回生電阻 | 5 ohm 以上 (功率依慣量而定，至少 60w)（dev-ss 第 2 頁）；R>=5ohm、50 ~ 100W（dev-um-zh 第 11 頁，dev-ss 第 5 頁，dev-um-en 第 10 頁） | 不會 | 部分頁會 | 是 |
| EV | 轉向輸出（DIR-OUT） | CW 為 ON、CCW 為 OFF（ev-ss-zh 第 8 頁）；CW 為 OFF、CCW 為 ON（ev-ss-en 第 13 頁，ev-um 第 14 頁） | 不會 | 會 | 是 |
| EV | 電源電壓（K 型） | 只列 24 VDC（ev-ss-zh 第 1、2 頁，ev-um 第 3 頁，ev-ss-en 第 1 頁）；K 型另列 12 VDC／200 W（ev-ss-en 第 1、2 頁） | 不會 | 會 | 是 |
| EV | 低電壓下限（DC BUS，K 型） | 只列 24 V 時為 18 VDC（ev-ss-zh 第 2 頁）；24 V 時為 18 VDC、12 V 時為 8 VDC（ev-ss-en 第 2 頁） | 不會 | 會 | 是 |
| EV | 出廠預設調速來源 | C.02 版起為外部類比 A1，之前為內部電位器 VR（ev-ss-zh 第 1、2、9 頁，ev-um 第 3 頁，ev-ss-en 第 4 頁）；內部電位器 VR（C.02 版以前的預設，該頁未註明版本）（ev-ss-en 第 13 頁） | 不會 | 會 | 是 |
| DEV | 馬達狀態 8 與 9 的意義 | 9 = SLIGHT-POS-KEEPING（dev-com-en 第 15 頁，dev-um-en 第 16 頁）；8 = SLIGHT-POS-KEEPING、9 = STO（dev-com-zh 第 15、11、13、16、17 頁，dev-um-zh 第 17 頁，dev-com-en 第 16、12、13、17 頁） | 不會 | 會 | 是 |
| DEV | 電磁剎車輸出（STO 狀態） | 鎖住（不通電）（dev-com-zh 第 15 頁）；釋放（通電）（dev-um-zh 第 17 頁） | 不會 | 會 | 是 |
| BVP | 馬達狀態 8 與 9 的意義 | 9 = SLIGHT-POS-KEEPING（bvp-com-zh 第 15 頁）；8 = SLIGHT-POS-KEEPING、9 = STO（bvp-com-zh 第 16、12 頁，bvp-com-en 第 14、12、15 頁） | 不會 | 會 | 是 |
| BVP | 直接輸入狀態位元（0008h，09-17 設為 3 時） | Bit2 = A0X、Bit3 = A1X、Bit4 ~ Bit7 = XH0 ~ XH3、Bit8 = STO1、Bit9 = STO2（bvp-com-en 第 12 頁）；Bit2 = X3、Bit3 = X4、Bit4 = X5(DIO1)、Bit5 = X6(KEY-IN)、Bit6 = X7(A1…（bvp-com-zh 第 13 頁） | 不會 | 會 | 是 |
| BVP | 暫存器 000Ch 內容（09-17 設為 2 時） | 保留（bvp-com-en 第 13 頁）；當前指令位置 Index（0 ~ 65535）（bvp-com-zh 第 14 頁） | 不會 | 會 | 是 |
| BVP | 暫存器 000Dh 內容（09-17 設為 2 時） | 保留（bvp-com-en 第 13 頁）；當前指令位置 Pos（0 ~ 65535）（bvp-com-zh 第 14 頁） | 不會 | 會 | 是 |
| DEV | 06-06、06-08 0 號功能（XH1、XH3） | NC（dev-um-zh 第 12 頁）；PWM-IN（dev-um-en 第 11 頁，dev-com-zh 第 26 頁，dev-com-en 第 26 頁） | 不會 | 會 | 是 |

## 三、中英文版不同，回答引用較新版

採用較新版（既有決策 25）。先前引用舊版時會說明，引用新版時不說；現在兩邊都說。「現在」為「不會」的說明見第六節。

| 系列 | 較新版（採用）＋頁 | 值 A | 較舊版＋頁 | 值 B | 先前 | 現在 | 已逐頁核對 |
|---|---|---|---|---|---|---|---|
| BVP | bvp-com-en 第 3 頁 | "about 3 ~ 3ms" | bvp-com-zh 第 4 頁 | about 3 ~ 5 ms | 不會 | 會 | 是 |
| BVP | bvp-com-en 第 3 頁 | C3.5 plus 5ms | bvp-com-zh 第 4 頁 | C3.5 + 10 ms or more | 不會 | 會 | 是 |
| BVP | bvp-com-en 第 4 頁 | up to 16 | bvp-com-zh 第 5, 8 頁 | up to 32 | 不會 | 會 | 是 |
| BVP | bvp-com-en 第 4 頁 | up to 16 | bvp-com-zh 第 5, 10 頁 | up to 32 | 不會 | 會 | 是 |
| BVP | bvp-com-en 第 11 頁 | NET-X15 | bvp-com-zh 第 12 頁 | NA | 不會 | 不會 | 是 |
| BVP | bvp-com-en 第 19 頁 | ID 04-09 ~ 04-12; 0408h ~ 040Bh; 4008h ~ 400Bh | bvp-com-zh 第 19 頁 | ID 04-05 ~ 04-08; 0404h ~ 0407h; 4004h ~ 4007h (same ID and addres… | 不會 | 會 | 是 |
| BVP | bvp-com-en 第 20 頁 | 0103h; 3D03h | bvp-com-zh 第 20 頁 | 0103h and 0113h; 3D03h and 3D13h | 不會 | 會 | 是 |
| BVP | bvp-com-en 第 21 頁 | Encoder model 1 ~ 10,000; Hall model 60 ~ 10,000 r/min | bvp-com-zh 第 21 頁 | 60 ~ 10,000 r/min | 不會 | 會 | 是 |
| BVP | bvp-com-en 第 21 頁 | 100 ~ 15,000 msec | bvp-com-zh 第 21 頁 | 1 ~ 15,000 ms | 不會 | 會 | 是 |
| BVP | bvp-com-en 第 31 頁 | signed int (16 bits), -4000 to 4000 r/min | bvp-com-zh 第 32 頁 | unsigned int (16 bits), 0 ~ 4000 r/min | 不會 | 會 | 是 |
| BVP | bvp-com-en 第 40 頁 | parameter 01-10 not 0 | bvp-com-zh 第 40 頁 | parameter 01-10 / 01-26 not 0 | 不會 | 會 | 是 |
| BVP | bvp-com-en 第 41 頁 | 0 ~ 9 (adds 9: STO) | bvp-com-zh 第 40 頁 | 0 ~ 8 (ends at 8: SLIGHT-POS-KEEPING) | 不會 | 會 | 是 |
| DEV | dev-com-en 第 3 頁 | about 3 ~ 3ms | dev-com-zh 第 3 頁 | about 3 ~ 5 ms | 不會 | 會 | 是 |
| DEV | dev-com-en 第 3 頁 | C3.5 + 5ms | dev-com-zh 第 3 頁 | C3.5 + 10 ms or more | 不會 | 會 | 是 |
| DEV | dev-com-en 第 4 頁 | 1 to 16 | dev-com-zh 第 4 頁 | up to 32 | 不會 | 會 | 是 |
| DEV | dev-com-en 第 7 頁 | up to 16 successive (16x16bits) | dev-com-zh 第 7 頁 | up to 32 consecutive (16 x 32 bits) | 不會 | 會 | 是 |
| DEV | dev-com-en 第 9 頁 | up to 16 successive registers | dev-com-zh 第 9 頁 | up to 32 addresses | 不會 | 會 | 是 |
| DEV | dev-com-en 第 15 頁 | 01-15/01-13 | dev-com-zh 第 15 頁 | 01-15/01-31 | 不會 | 會 | 是 |
| DEV | dev-com-en 第 21 頁 | 1 ~ 15000 (1ms) | dev-com-zh 第 21 頁 | absent (only "1 = disabled") | 不會 | 不會 | 是 |
| DEV | dev-com-en 第 22 頁 | A1X/A2X | dev-com-zh 第 22 頁 | A0X/A1X | 不會 | 會 | 是 |
| DEV | dev-com-en 第 23 頁 | 100 ~ 10,000 r/min | dev-com-zh 第 23 頁 | absent | 不會 | 不會 | 是 |
| DEV | dev-com-en 第 23 頁 | encoder 1 ~ 10,000; hall 60 ~ 10,000 r/min | dev-com-zh 第 23 頁 | absent | 不會 | 不會 | 是 |
| DEV | dev-com-en 第 24 頁 | 500 ~ 1000 (0.1%), default 1000 | dev-com-zh 第 24 頁 | absent (default 1000 only) | 不會 | 不會 | 是 |
| DEV | dev-com-en 第 24 頁 | 2 / C / S/D/P | dev-com-zh 第 24 頁 | - / - / - | 不會 | 不會 | 是 |
| DEV | dev-com-en 第 32 頁 | baud rate is 19200 bps | dev-com-zh 第 31 頁 | baud rate over 19200 bps | 不會 | 會 | 是 |
| DEV | dev-com-en 第 32 頁 | 0.1 to 10.0 sec; 0.1 to 10.0 sec; 0 to 200.0 % (plus a speed (posi… | dev-com-zh 第 31 頁 | absent: acceleration time, deceleration time, torque limit | 不會 | 不會 | 是 |
| DEV | dev-com-en 第 33 頁 | signed int (16 bits), range -4000 to 4000 r/min | dev-com-zh 第 32 頁 | unsigned int (16 bits), range 0 ~ 4000 r/min | 不會 | 會 | 是 |
| DEV | dev-com-en 第 40 頁 | 0.1 to 10.0 sec | dev-com-zh 第 38 頁 | "to 10.0 sec" (lower bound 0.1 not printed) | 不會 | 不會 | 是 |
| DEV | dev-com-en 第 46 頁 | 0031h | dev-com-zh 第 45 頁 | 0013h | 不會 | 會 | 是 |
| DEV | dev-com-en 第 46 頁 | M1 4601h, M2 4A01h | dev-com-zh 第 45 頁 | absent (only 0003h / 0013h listed) | 不會 | 不會 | 是 |
| DEV | dev-um-en 第 3 頁 | 1 unit | dev-um-zh 第 3 頁 | 2個 (2 units) | 不會 | 會 | 是 |
| DEV | dev-um-en 第 16 頁 | 01-15/01-13 | dev-um-zh 第 17 頁 | 01-15/01-31 | 不會 | 會 | 是 |
| DEV | dev-um-en 第 17 頁 | 1 ~ 15000 (1ms), 1 = not in use | dev-um-zh 第 18 頁 | only "設為1時無效" (no 1 ~ 15000) | 不會 | 不會 | 是 |
| DEV | dev-um-en 第 18 頁 | 0 = A1X/A2X; options 0-4 only | dev-um-zh 第 18 頁 | 0 = A0X/A1X; options 5, 6 listed | 不會 | 會 | 是 |
| DEV | dev-um-en 第 18 頁 | S/D | dev-um-zh 第 18 頁 | D/P | 不會 | 會 | 是 |
| DEV | dev-um-en 第 20 頁 | M2 Speed No.3 | dev-um-zh 第 20 頁 | M2 轉速 No.2 | 不會 | 會 | 是 |
| DEV | dev-um-en 第 23 頁 | 02-01 Max duty, 02-02 Min duty | dev-um-zh 第 22 頁 | 02-07 Duty上限, 02-08 Duty下限 | 不會 | 會 | 是 |
| EV | ev-ss-zh 第 2 頁 | not listed | ev-ss-en 第 2 頁 | 24/12 V: 7500 (4500 D.02); 48 V: 4000 (3000 D.02) | 不會 | 不會 | 是 |
| EV | ev-ss-zh 第 2 頁 | pulse 100 ~ 2kHz; PWM 100 ~ 500Hz, 1~99% duty | ev-ss-en 第 3 頁 | pulse 50 ~ 2kHz; PWM 50 ~ 500Hz, 1~99% duty | 不會 | 會 | 是 |
| EV | ev-ss-zh 第 2 頁 | no range given (speed limit by 8-step digital setting only; 10 ~ 3… | ev-ss-en 第 4 頁 | 2 ~ 3500 r/min | 不會 | 不會 | 是 |
| EV | ev-ss-zh 第 3 頁 | not stated (only high-speed input: < 2VDC) | ev-ss-en 第 2 頁 | ON voltage < 2VDC for both 24 V and 48 V | 不會 | 不會 | 是 |
| EV | ev-ss-zh 第 3 頁 | 19200, 38400, 57600, 115200 bps | ev-ss-en 第 3 頁 | 9600, 19200, 38400, 57600, 115200 bps | 不會 | 會 | 是 |
| EV | ev-ss-zh 第 10 頁 | at least 30 s or until PWR LED off | ev-ss-en 第 15 頁 | at least 1 min or until PWR LED off | 不會 | 會 | 是 |
| EV | ev-ss-zh 第 10 頁 | no 5 s figure | ev-ss-en 第 15 頁 | adds: load over rated for more than 5 sec | 不會 | 不會 | 是 |
| EV | ev-ss-zh 第 10 頁 | blink 6 times | ev-ss-en 第 15 頁 | "Blink 4 times" (same as code 4) | 不會 | 會 | 是 |
| M1 | m1-um-en 第 4 頁 | 1,500–63,000 (0.01V); default "63 00" | m1-um-zh 第 4 頁 | 1500～6300 (0.01V); default 6300 | 不會 | 會 | 是 |
| M1 | m1-um-en 第 4 頁 | 1,500–60,000 (0.01V); default "60 00" (= 6000) | m1-um-zh 第 4 頁 | 1500～6000 (0.01V); default 6000 | 不會 | 會 | 是 |

## 四、看過頁面後不算兩個值，不加註記

審查抽 81 項錯 15 項（歸類或頁碼錯）。其餘項目已全部重看頁面影像，並用四種錯法檢查：舉例不同、跨頁表格、合併儲存格、不同條件或版本。

本輪移除：

| 原因 | 文件＋頁 |
|---|---|
| 範例位址不同，封包與 CRC 因此不同 | bvp-com-en 第 7、8、9、10 頁；bvp-com-zh 第 8、9、10、11 頁；dev-com-en 第 7、8、9、10 頁；dev-com-zh 第 7、8、9、10 頁 |
| 舉例不同，不是同一個值 | dev-com-en 第 27 頁；dev-com-zh 第 27 頁；dev-um-en 第 14 頁；dev-um-zh 第 14 頁 |
| 同一尺寸，進位不同 | dev-um-en 第 6 頁；dev-um-zh 第 7 頁 |
| 英文版為合併儲存格 | ev-ss-en 第 1 頁；ev-ss-zh 第 1 頁 |
| 兩版都是 14 台，中文版多註明 Multi-drive 上限 | ev-ss-en 第 3 頁；ev-ss-zh 第 3 頁 |
| 跨頁表格，下一頁印的就是其餘內容，沒有更正任何值 | m1-um-zh 第 11 頁 3 項；dev-com-en 第 24 頁 3 項 |

原本就沒有加註記：

- M1 英文使用手冊第 14 頁的 Default 欄印的是範圍：表格欄位錯開，不是另一個預設值。
- EV 英文通訊手冊第 17 頁的「09-16」：編號印錯，內容是另一個參數。
- EV 02-04、02-05、02-06 的範圍：PFM 與 PWM 的條件不同。
- DEV 英文使用手冊第 23 頁的 02-01、02-02：是另一個功能，該頁已有中英版註記。
- BVP 與 M1 的工作溫度：不同產品。
- CANopen 手冊 17.11 節的 09-22 與 DEV 的 09-20：共用手冊，09-22 是 BVP 的編號。
- EV 02-07 的 100 與 85：100 是算式範例。

改由第二節說明（原本用中英版註記，歸類不準）：EV K045CQ 電壓、EV 12 V 欄、EV DIR-OUT、EV 出廠預設調速來源、BVP 狀態 9、BVP 輸入狀態位元、BVP 000Ch／000Dh、DEV 狀態 8／9、DEV XH1／XH3 設為 0。

審查沒有點名、重看時另外補上：DEV 狀態 8／9 的意義；DEV 在 STO 狀態時的電磁剎車輸出，兩本中文手冊相反。

## 五、沒把握，請工程部確認

以下都不替客戶判斷哪個正確。

- EV DIR-OUT 的 ON／OFF 與轉向：中文規格書與另外兩本相反。已加註記。
- DEV 在 STO 狀態時電磁剎車是鎖住還是釋放。已加註記。
- DEV 高速輸出 YH0～YH3 使用外部電源時的電流：接線圖寫 25 mA max，使用手冊內文（中文第 10 頁、英文第 9 頁）的 YH 段落寫 100 mA。註記採用接線圖的條件。
- EV 02-03 預設值 0：C.02 版起出廠預設改為外部類比（A1），使用手冊的參數表印 0 而沒有寫版本。問 02-03 的預設值時沒有加註記。
- LC1 的 RS-485 速率：規格書寫到 115200，參數 09-20 可設到 230400。沒有加註記。
- DEV、M1、LC1 類比輸入：規格書寫 0～5 V，參數 02-09 可選 0～10 V。沒有加註記。

## 六、一則回答的註記長度與沒有涵蓋的範圍

- DEV 數位輸出 25／100 mA 不是互相矛盾：三本的接線圖（`dev-um-zh` 第 11 頁、`dev-um-en` 第 10 頁、`dev-ss` 第 5 頁）相同，電流依輸出種類與是否使用外部電源而定。註記改成寫出條件。直接引用接線圖的回答不另加註記。
- 同一列的編號、EEP、RAM 更正合併成一句。
- 一則回答最多列 3 則「另一個值」的註記。超過時，最後一句寫明另有幾項不同，並列出出處頁。安全與其他註記不受這個上限影響。
- DEV 回生電阻的「部分頁會」：引用使用手冊時，既有的「以新版規格書為準」註記已給出新值，所以不再重複一句。
- 第三節「現在」為「不會」的，除 BVP 1400h 的 Bit15（英文版 NET-X15、中文版 NA）是真的不同以外，其餘都是其中一版沒有列出該項或只列一部分。
- 跨手冊比對只涵蓋有參數編號的設定範圍與預設值，以及人工讀過的規格書主要項目；圖面尺寸與敘述文字沒有逐句比對。
- CANopen 中英版只比對參數表的預設值與範圍欄（各 45 個編號），沒有發現不同。
- 「已逐頁核對」是實作者一人看頁面影像的結果，還要由另一位審查。
- 撥碼、站號、接線題的轉人工規則沒有改。

## 七、重放結果

用既存輸出離線重放 728＋400 題，轉人工的題目與改動前完全相同（62 題與 53 題）。比較基準是 3d6497e。

- 728 題中 14 題的回答改變：dc-011、ls-001、ls-002、dn-012、dsc-012、dsc-014、ds2-030、mvp3-081、mvp3-124、mvp3-133、mvp3-136、mvp3-247、mvp3-258、g4d-008。
- 400 題中 4 題改變：G5f-028、G5f-033、G5f-144、G5f-174。
- 18 題逐題看過，註記都與該題寫出的值有關。其中 mvp3-081、mvp3-124、mvp3-136 只多了舊版的頁碼，G5f-174 只改了句型。
- g4d-008 少了一句「另有較新的英文版」：該題問 X0，兩版對 X0 寫的相同。
- ds2-030 的回答本來就列出兩個值，多出的一句是重複的。

