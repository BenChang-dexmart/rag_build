# 文字檔和 PDF 原圖不一致的地方，2026-12-25（給操作員）

抄端子表時逐頁看原圖找到的。**我沒有改任何手冊、文字檔或索引**，改不改由操作員決定；改文字檔之後要重建索引才會生效。
「看過原圖」的兩項是 claude_2 自己開 PDF 頁確認；其餘是抄表的人回報，還沒有第二人核對。

## 先改這兩項：照文字接線會損壞
| 檔案與頁 | 原圖 | 文字檔現在寫的 | 看過原圖 |
|---|---|---|---|
| `dev-um-zh.md` 第 482、484、486、488 行（DEV 使用手冊第 11 頁，外部 24V 接法） | XH0-、XH1-、XH2-、XH3-（CN7 第 19、23、20、24 腳）經開關**接地** | 四腳都寫 `24V` | 是 |
| `ev-ss-en.md` 第 569、637 行（EV 英文規格書第 10、11 頁） | 外部 0–10 VDC 接 A1（第 12 腳）或 A2（第 13 腳）與 GND，**第 11 腳 VH 空著** | 第 11 腳 VH 那一列也寫 `External 0 - 10 VDC` | 第 10 頁是；第 11 頁未看 |

## 其他

### afs
- 第 7 頁：圖塊 p7-f3 標題是「CN1 AC Power Source Connector」，裡面卻混進 CN2 線徑和兩種 CN3 的腳位表（1 W/2 NC/3 U/4 V 與 1 Earth/2 U/3 W/4 V），而且沒寫是 4.20 mm 還是 5.70 mm。原頁是 CN3 各自的兩張圖，馬達腳位可能被當成 CN1 或用錯腳距。
- 第 7 頁：圖塊 p7-f2 標題是「CN5 RS485 Communication Connector」，裡面的 8 腳表（SS_5V、RXD_MCU、TXD_MCU、GND_SS）其實是 CN6 RS232 的圖；CN5 的圖只有 1、3 兩個腳號。
- 第 7 頁：4.20 mm 的 CN3 下方，語料有「[Optional]」；PDF 文字層有這個字，但頁面上看不到（被蓋住）。
- 第 10、11 頁：語料把 6.2kΩ 寫在 X1 的「Part / rating」欄，看起來像外接零件，而且只有 X1 有；圖上是驅動器內部的輸入電阻，第 2 頁規格寫 X1 ~ X5 與 XH1 都是 6.2kΩ。
- 第 10、11 頁：語料沒寫外部 24 VDC 的極性。圖上 SINK 是 IN-COM 接正極、SOURCE 是 IN-COM 接負極；語料兩頁的 IN-COM 列都只有「20.4 - 28.8 VDC」。
- 第 9 頁：語料沒寫內建 5V 時 X1 ~ X5、XH1 的開關共同接到 CN7 第 8 腳 GND；圖上有畫。
- 第 12 頁：語料的繼電器接線只有零散標籤，沒寫接法。圖上繼電器線圈（並聯二極體）接在 DC+ 與 Y1+ 之間，Y1- 接 0V，煞車 MB+ 接 DC+、MB- 經繼電器接點到 0V。

### ev
- ev-ss-en p10：語料把「External 0 - 10 VDC」寫在 CN5-11 VH 那一列。原圖的外部 0-10 VDC 是接 CN5-12(A1) 或 CN5-13(A2) 與 CN5-7(GND)，外部電壓接法中 11 腳空著。
- ev-ss-en p11：SOURCE 圖的語料也把「External 0 - 10 VDC」寫在 CN5-11 VH 那一列。原圖同樣接 A1 或 A2 與 GND，11 腳空著。
- ev-ss-en p1：產品表的 12 VDC/200 W 與 24 VDC/350 W 在原頁是 K045CQ、K045CQE 共用的合併格。語料拆成 K045CQ=12 VDC、K045CQE=24 VDC，同列「中英版不一致」註記也照這個拆法寫；p2 規格表顯示兩個機種都有 24 V 與 12 V。
- ev-ss-en p1：建議馬達欄在原頁也是合併格，語料拆給了個別機種。
- ev-ss-en p3：高電流輸出 24VDC 2A 與 48VDC 2A，原頁剛好排在 Speed/Duty 與 Position 兩欄下，語料讀起來像依運轉模式分。中文規格書 p3 印明是依機種分（K=24 V、N=48 V）。
- ev-ss-en p7：CN4 第 2、3 腳說明原頁印反（RS232_TXD 寫 Drive RS232 RXD，RS232_RXD 寫 Drive RS232 TXD）。語料已改正並附註，和原頁不同。
- ev-ss-en p8：CN6 第 5 腳原頁印 ENA-A+，語料改為 ENC-A+ 並附註。
- ev-ss-zh p7、ev-ss-en p11：6.2kΩ 是驅動器內部的輸入電阻，語料卻放在 X1 那一列的元件欄，容易誤讀成要外接的電阻。
- ev-ss-en p11：外部電源 20-27 / 30-53 VDC 只寫在 X2 ~ X4 列，X1 列沒有。原圖是 X1 ~ X4 共用同一個電源，負端接 IN-COM。
- ev-um p9：四張輸入電路圖的標題和圖在語料中分開，也沒寫 IN-COM(6) 在 SINK 接 20~27 VDC、在 SOURCE 接 0V。
- ev-um p8：CN3 跳線圖的標籤原印「控制電源跳線連接」，語料只剩「控制電源跳」。
- ev-um p57：剝線圖的表沒寫 6~7 mm、16~26 AWG 屬於 DC+，14~15 mm、8~24 AWG 屬於 B+/B-；同頁正文有寫清楚。

### bvp-lc1
- bvp-ss-en 第 4 頁：原圖「XH1~XH2 External 24V」的 XH2- 印 CN4-8，語料表格改成 9（有加註「原印 8」）。表內以原頁的 8 記入爭議。
- bvp-ss-en 第 4 頁：原圖「XH1~XH2 Differential5V」第二組 Differential- 印 CN4-8，語料改成 9（有加註）。表內以原頁的 8 記入爭議。
- bvp-ss-en 第 4 頁：語料把「5 - 60 VDC 25 mA max」放在 CN7-13 GND 那一列；原圖標的是 Y1、Y2、Y3、DIO1 經 R2 所接的外部電源。
- bvp-ss-zh 與 bvp-ss-en 第 4 頁：語料把「※標準機種才有／*Standard model only」寫在 B+ 那一列；原圖標在驅動器內部 B+ 到 CTRL+ 的二極體旁。
- bvp-ss-zh 第 4 頁：語料把 KUOYUH 35A／50A 只寫在 Power Fuse 後面；原圖的標註印在 Main Contactor 與 Power Fuse 兩者上方。
- bvp-ss-zh 與 bvp-ss-en 第 4 頁：語料沒寫 CTRL+ 的 0.2A 保險絲支線是從 Main Contactor 之前的電源正端引出，原圖有畫。
- bvp-ss-zh 第 4 頁：語料看不出「+5VDC 可設定開/關」只畫在 X1~X4、DIO1；X6-KEY-IN（CN4-8）另有一個沒有標「可設定」的 +5VDC。
- lc1-ss 第 4 頁：語料沒寫 CN1-1（MB-）在驅動器內部經開關接地，原圖有畫。

### m1-dev
- m1-ss p1 工作溫度：PDF 印 -20 ~ 45 ℃，語料改成 0 ~ 40 ℃（有註記原印值）
- dev-um-zh p3 型號表 F：PDF 印 20~70VDC，語料改成 24~70VDC（有註記原印值）
- dev-um-zh p9 CN7 第 15 腳 CTRL+：PDF 印 20~70VDC，語料改成 24~70VDC（有註記原印值）
- dev-um-en p3 型號表 F：PDF 印 20~70VDC，語料改成 24~70VDC（有註記原印值）
- dev-um-en p8 CN7 第 15 腳 CTRL+：PDF 印 20~70VDC，語料改成 24~70VDC（有註記原印值）
- dev-um-zh p11 接線圖：PDF 的「5 ~ 60 VDC、25 mA max」是 YH0～YH3 四腳共用，語料只寫在 YH3 那列；「100 mA max(當使用外部電源時)」屬於整組 Y0／Y1 輸出，語料只寫在 Y0_N、Y1_N 那兩列
- m1-ss p4、m1-um-zh p8、m1-um-en p8 接線圖：PDF 的「5 ~ 40VDC、15mA」是 Y0、Y1 共用，語料只寫在 Y0 那列；STO1／STO2 共用的「5 ~ 30VDC」語料只寫在其中一腳
- m1-ss p4 接線圖：接 CANBUS Host 的第 23、25 腳，PDF 沒有印訊號名，語料補成 CANL／CANH（和接腳表相符）
- dev-um-en p9 CN2/CN3 接腳表：第 1、2 腳的 CN3 欄在 PDF 是空白，語料補成 5V／GND

### joint
- oms2-ss 第 2～3 頁：第 3 頁最上面的「ID set by parameter」是第 2 頁 UART 那一列的續行；語料把它放在 CANBUS (CANBUS model only) 底下。
- oms2-ss 第 6 頁接線圖：EtherCAT IN／OUT 被標成 J3／J4，和 IO 的 J3、UART 的 J4 重號；語料照抄但沒有標不一致（omj1e-ss 的 J6 重號有標）。
- oms2-ss 第 6 頁接線圖：圖上 J2 的 B+／B- 和 J1 並聯，共用同一個開關與約 20A 保險絲；語料的 J2 兩列空白，J1 B- 也沒寫接電源負端。
- oms2-ss 第 6 頁接線圖：圖上 STO1（6 腳）、STO2（7 腳）都經開關接 5 ~ 30VDC；語料這兩列空白，5 ~ 30VDC 散在表外。
- oms2-ss 第 6 頁接線圖：「0 to 5V single-ended」是 J3 第 1～4 腳的標註，語料沒有接到腳位；J5 與 J6 在驅動器內部相連、TP4 接地、ENC 接到馬達，語料都沒寫。
- oms2-ss 第 6 頁接線圖：UART 對上位機要交叉接（3 TX 接 RX、2 RX 接 TX、1 GND 接 GND），語料的列沒寫對方腳名，只散在表外；第 5 頁腳位表有寫。
- rms1-ss-en 第 7 頁接線圖：5 ~ 30VDC 同時供 STO1（8 腳）與 STO2（7 腳），語料只寫在 STO1，STO2 空白。
- rms1-ss-en 第 7 頁接線圖：第二組 B+／B- 與第一組並聯，共用開關與約 20A 保險絲，語料第二組空白；第一組 B- 接電源負端、TP2 接地、ENC 接馬達也沒寫。
- omj1e-ss 第 7 頁接線圖：第 3 腳在驅動器內部也接地，語料只寫和第 2 腳相連（小差異，腳位功能不變）。
