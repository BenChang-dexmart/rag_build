# 工程部更新版手冊：逐列對照與改動清單（2026-11-22）

- 依據：`docs/briefs/2026-11-22/manual_update_diff.md`
- 舊版：`驅動器手冊/驅動器手冊/`（27 份，corpus_v3 目前使用）；新版：`驅動器手冊2/驅動器手冊/`（28 份）
- 證據類別：**全部是離線比對 PDF 檔**（`pdftotext -layout/-raw` 文字層逐 token 比對，加上 `pdftoppm` 頁面影像目視或疊圖比對），**沒有經過工程部確認**。「已修正」的意思是「新版 PDF 印的內容已經和對照處一致」，不代表工程部確認過哪個值正確。
- sha256：28 份中有 18 份和舊版相同，9 份不同，另新增 OMJ1E 1 份，與說明一致。頁數只有 LC1 通訊手冊改變（36→35），其餘相同。
- 頁碼一律為新版 PDF 頁碼，除非特別寫「舊 pN」。

## 摘要

| 項目 | 數量 |
|---|---|
| 確認表 30 列：已修正 | 14 |
| 確認表 30 列：改了但仍不一致 | 3（列 4、26、29） |
| 確認表 30 列：未修正 | 2（列 6、23） |
| 確認表 30 列：文件未改版 | 11 |
| 改動清單（確認表以外的實質改動） | 13 條 |
| 新版本身的新問題 | 24 條 |

---

## 1. 確認表 30 列逐列判定

「語料位置」指 `corpus_v3/src/<doc_id>.md` 的行號（目前帶有 `[待確認]`／`[手冊不一致]` 等註記的那幾行）。

| 編號 | doc_id | 判定 | 新版證據（新版頁碼＋逐字原文） | 語料目前對應位置 |
|---|---|---|---|---|
| 1 | lc1-ss | 已修正 | p1「工作溫度　0 ~ 40 ℃」；p4（原 p5 的 3.1 節移到 p4）「工作環境溫度　0℃ ~ 40℃」 | lc1-ss.md:35、246 |
| 2 | lc1-ss | 已修正 | p2 表 1.4.4（舊編號 1.4.5）「3　Y1_OUT　數位輸出 Y1 [ALM-OUT]」「4　Y0_OUT　數位輸出 Y0 [SPD-OUT]」；p4 圖：J6 pin 3 標「Y1」、pin 4 標「Y0」（舊圖 pin 3 標 Y0、pin 4 標 Y1） | lc1-ss.md:111、112、194、195 |
| 3 | rms1-cal | 文件未改版 | sha 相同 | rms1-cal.md:97 |
| 4 | bvp-com-en | 改了但仍不一致 | p18「04-04　ACC Time No.3　0403h　4004h」、下一列「04-05 ~　DEC Time No.0 ~　0404h ~　4004h ~」。EEP 已改成 0403h，**RAM 仍印 4004h**，和 DEC Time RAM 起點 4004h 重疊；中文版 bvp-com-zh p19（未改版）RAM 為「4003h」 | bvp-com-en.md:541（另 561 為 04-09 中英註記） |
| 5 | bvp-ss-en | 已修正 | p1「Support 5V differential / Internal 5V SINK / External 15~30VDC 25mA (external resistor 2.4K required).」，和 bvp-ss-zh p1「外部 15 ~ 30VDC 25mA (需外接電阻 2.4K)」一致 | bvp-ss-en.md:49；bvp-ss-zh.md:48 |
| 6 | bvp-ss-en | 未修正 | p3「9　XH2-　Differential digital input XH2-　Reserved.」；p4 圖：XH1~XH2 External 24V 群組「XH2-」仍接 pin 8，Differential 5V 群組「Differential-」也是 pin 8。補充：**中文版 bvp-ss-zh p4 圖的外部 24V 群組已改成 pin 9**（見改動清單 C1），英文版沒有跟著改 | bvp-ss-en.md:200、249；bvp-ss-zh.md:253（中文圖，仍寫 8） |
| 7 | canopen-en | 文件未改版 | sha 相同 | canopen-en.md:2062、2098 |
| 8 | canopen-en | 文件未改版 | sha 相同。註：同一問題在 canopen-zh p108、cia402 p9 已修正，canopen-en p105 現在和中文版不一致 | canopen-en.md:3334 |
| 9 | canopen-en | 文件未改版 | sha 相同 | canopen-en.md:4269 |
| 10 | canopen-zh | 已修正 | p108「Bit 位置 15 14 13 12 11 10 9 8 7 6 5 4 3 2 1 0」「功能 ms ms oms oms ila tr rm ms w sod qs ve f oe so rtso」，rtso 對到 bit 0，和下方「rtso (bit 0): ready to switch on」一致 | canopen-zh.md:3103 |
| 11 | canopen-zh | 已修正 | p143 圖：「Torque slope (6087h)」（舊圖為 Target slope (6087h)），和 p144「6087h　Torque slope」、p148「6087h Torque slope (扭矩斜率)」一致。另：p146 圖仍印「Torque slope (60B7h)」（舊問題，未改） | canopen-zh.md:4281、4320、4471（p146 為 4400） |
| 12 | cia402 | 已修正 | p9「功能 ms ms oms oms ila tr rm ms w sod qs ve f oe so rtso」（bit 15→0），rtso 對到 bit 0 | cia402.md:162、164 |
| 13 | dev-com-zh | 已修正 | p17「4A01h　2　M2 報警 No.　目前軸 2 作動異常保護的錯誤碼。」 | dev-com-zh.md:493 |
| 14 | dev-com-zh | 已修正 | p18「4A11h　18　直接 IO 輸出(Yn)　顯示直接 IO 輸出點的狀態 Bit Field 形式」 | dev-com-zh.md:513 |
| 15 | dev-com-zh | 已修正 | p18「4A16h　23　M2 當前位置 Pos　軸 2 當前位置 Pos / Reg(L)」 | dev-com-zh.md:518 |
| 16 | dev-com-zh | 已修正 | p20「04-01 ~ 04-04　M1 數位加速時間 No.0 ~ M1 數位加速時間 No.3　0400h ~ 0403h　4000h ~ 4003h」，EEP 與 RAM 都不再重疊。**但同頁減速時間的 ID 改了、位址沒改，產生新衝突**（見新問題 N12） | dev-com-zh.md:585（相關 586、606） |
| 17 | ev-com-en | 文件未改版 | sha 相同 | ev-com-en.md:561 |
| 18 | ev-com-en | 文件未改版 | sha 相同 | ev-com-en.md:607 |
| 19 | lc1-ss | 已修正 | p1「外部電源: 5 ~ 40VDC 25mA max (導通電壓 < 0.5 VDC)」；p4 圖：J6 外部電源標「5 ~ 40VDC」「25mA」（舊圖為 15mA） | lc1-ss.md:45、194 |
| 20 | m1-um-zh | 文件未改版 | sha 相同 | m1-um-zh.md:607、801 |
| 21 | dev-com-zh | 已修正 | p15「3　EBRAKE　當 BRAKE 為 ON，馬達處於制動剎車狀態。」「8　SLIGHT-POS-KEEPING　簡易位置保持中…」「9　STO　STO 安全停機狀態。　鎖住(不通電)」，和 p11/p13/p16/p17「3: EBRAKE」「8: SLIGHT-POS-KEEPING」「9: STO」一致 | dev-com-zh.md:350、448、453 |
| 22 | dev-com-zh | 已修正 | p20「03-25 ~ 03-28　M2 數位轉矩限制 No.0 ~ M2 數位轉矩限制 No.3　0318h ~ 031Bh」 | dev-com-zh.md:589 |
| 23 | dev-ss | 未修正 | p2「回生電阻連接 5 ohm 以上 (功率依慣量而定，至少 60w)」（兩列）；p5 圖：「R>=5ohm 50 ~ 100W 功率依負載選擇」。dev-um-zh（未改版）p9 仍為 60W/200W 與 50W | dev-ss.md:122、123、301；dev-um-zh.md:293、300、471 |
| 24 | ev-ss-en | 文件未改版 | sha 相同 | ev-ss-en.md:387、388 |
| 25 | ev-ss-en | 文件未改版 | sha 相同 | ev-ss-en.md:476、494 |
| 26 | lc1-com | 改了但仍不一致 | p14「04-04　~數位加速時間 No.3　~0403h　~4004h」。EEP 已改成 0403h，**RAM 仍印 ~4004h**，和 p15「04-05 ~　數位緩加速時間 No.0 ~　0404h ~　4004h ~」的 RAM 起點重疊 | lc1-com.md:488 |
| 27 | m1-ss | 文件未改版 | sha 相同 | m1-ss.md:44（無註記）、299 |
| 28 | dev-ss | 已修正 | p1「工作溫度　0 ~ 40 ℃」，和 dev-um-zh p6「0 ℃至+40 ℃」一致 | dev-ss.md:44（無註記） |
| 29 | dev-ss | 改了但仍不一致 | dev-ss 本身已一致：p1「電源電壓　F : 24~70VDC」「動力電源　24VDC ~ 70VDC」「寬電壓使用範圍 (24 ~ 70 VDC)」、p3「CTRL+　控制電源輸入(24~70VDC)」。但本列的對照手冊 dev-um-zh（未改版）p3 仍印「電源電壓　F ：20~70VDC」、p9「CTRL+　控制電源輸入(20~70VDC)」；dev-um-en p3「F : 20~70VDC」、p8「(20~70VDC)」也一樣 | dev-ss.md:6、26、143（皆無註記） |
| 30 | ev-ss-en | 文件未改版 | sha 相同 | ev-ss-en.md:58；ev-ss-zh.md:73 |

判定數量：已修正 14（1、2、5、10、11、12、13、14、15、16、19、21、22、28），改了但仍不一致 3（4、26、29），未修正 2（6、23），文件未改版 11（3、7、8、9、17、18、20、24、25、27、30）。

---

## 2. 改動清單（確認表以外的實質改動）

### 2.1 頁首、頁尾、版面（每份一句話）

- **bvp-com-en**：每頁頁首由「DEXMART TECHNOLOGY CORP.」改成「創盟電子工業份有限公司 / DEXMART Technology Corporation」（缺「股」，見 N5）；PDF 由「Microsoft: Print To PDF」（Letter）改成 Word 直接輸出（A4）；p3、p29、p37 的內嵌圖解析度降低，目視內容相同；分頁不變。
- **bvp-ss-en**：每頁頁首加上「創盟電子工業份有限公司 / DEXMART Technology Corporation」；PDF 由 Print To PDF（Letter）改成 Word 輸出（A4）；版次 1.7 / 17 July 2025 不變；分頁不變。
- **bvp-ss-zh**：p1–p6 頁尾 Release Date「17 July 2025」→「15 November 2026」，版次仍 1.6；同樣由 Print To PDF（Letter）改成 Word 輸出（A4）；分頁不變。
- **cia402**：每頁頁首第二個公司名「創睿智能科技股份有限公司 / Dexmart Robotics Inc.」改成「Model: [Subject]」；頁尾日期「2026-09-1」→「01 September 2026」；p2–p4 目錄改標題「內容」並去掉重複編號（例如「1.1 1.1 CiA 402 狀態機架構」→「1.1 CiA 402 狀態機架構」），新目錄編號和內文標題一致；分頁不變。
- **canopen-zh**：除 p108、p143 外無改動。p54 疊圖有差，但逐字目視相同，150 dpi 疊圖殘差只在字形邊緣，判為渲染位移。
- **dev-ss**：無頁首頁尾改動（版次仍 1.7 / 13 Dec 2024）。p2、p6 疊圖有差：以 150 dpi 做 ±6 px 位移比對，殘差約 1–2% 像素且散布在字形邊緣，目視逐字比對沒有發現文字或數值改動，判為渲染差異。
- **dev-com-zh**：每頁頁首由「DEXMART TECHNOLOGY CORP.」改成「創盟電子工業股份有限公司 / DEXMART Technology Corporation」並加「*本手冊內容如有變更，恕不另行通知」；頁尾網址「http//www.dexmart.com.tw」改成公司地址、電話、網址；p5「例: 詢問 03h → 例外應答: 83h」補上原本缺字的「→」；p12–p15、p23–p29、p34–p35 有段落跨頁移動（總頁數 46 不變）。
- **lc1-ss**：頁尾版次 1.3 / 5 February 2026 → 1.4 / 17 April 2026；p4–p6 重新分頁（「3. 安裝 / 3.1 驅動器的裝設」由舊 p5 移到新 p4，「3.3 數位輸入信號功能」由舊 p6 移到新 p5，部分 06-0x 參數列和保護功能表跨頁移動），總頁數 7 不變。
- **lc1-com**：版次仍 1.0 / 3 February 2025；「2.1 Modbus RTU 詢問信息格式」由舊 p3 移到新 p2，之後內容整體前移，總頁數 36→35（舊 pN 大致對應新 p(N−1)）；p1 目錄頁碼隨之減 1。

### 2.2 實質改動

| # | doc_id | 舊頁→新頁 | 舊值 → 新值（逐字） | 備註 |
|---|---|---|---|---|
| C1 | bvp-ss-zh | p4→p4（圖） | 圖：XH1~XH2 外部24V 群組「XH2- 8」→「XH2- 9」 | 同一張圖的 XH1~XH2 差動5V 群組「差動- 8」沒改；接線圖由向量圖加文字層改成點陣圖（1610×1327，221 ppi），**新版此頁圖內文字沒有文字層**。其餘標示（15 ~ 60V、5 ~ 30V、0 - 5 V or 0 - 10 V、5 - 60 VDC 25 mA max、Fuse (0.2A)）目視相同 |
| C2 | dev-ss | p1→p1 | 「寬電壓使用範圍 (20 ~ 70 VDC)」→「寬電壓使用範圍 (24 ~ 70 VDC)」 | 和列 29 同一件事的另一處 |
| C3 | dev-ss | p3→p3 | CN7 pin 15「CTRL+　控制電源輸入(20~70VDC)」→「控制電源輸入(24~70VDC)」 | 同上 |
| C4 | dev-com-zh | p20→p20 | M1 數位減速時間 ID「04-05 ~ 04-08」→「04-09 ~ 04-12」；位址仍「0404h ~ 0407h　4004h ~ 4007h」 | 造成和 p21 04-05~04-08（同位址）衝突，見 N12 |
| C5 | dev-com-zh | p20→p20 | M1 數位減速時間描述「軸 1 馬達加速時間數位設定。」→「軸 1 馬達減速時間數位設定。」 | |
| C6 | dev-com-zh | p20→p20 | M2 數位減速時間描述「軸 2 馬達加速時間數位設定。」→「軸 2 馬達減速時間數位設定。」 | |
| C7 | dev-com-zh | p12、p13、p16、p17、p19、p41 | 「請參閱”A1 -保護功能”」→「請參閱”0 保護功能”」（p41「請參閱 “A1 -保護功能”」→「請參閱 “0 保護功能”」） | Word 交互參照壞掉，見 N13 |
| C8 | dev-com-zh | p45→p45 | 附錄標題「A1 - 保護功能」→「保護功能」 | p1 目錄仍為「A1 - 保護功能 ... 45」 |
| C9 | dev-com-zh | p1→p1 | 目錄「3.4.1 運轉資料與轉矩限制功能 ... 20」→「3.4.1 運轉資料 ... 20」 | 內文 p20 標題沒改，見 N14 |
| C10 | dev-com-zh | p46→p46 | 修訂紀錄新增一列「1.5　（日期欄空白）　數位減速時間位址修正」；頁尾 Revision 1.4 → 1.5（Release Date 仍 11 August 2023） | 見 N10、N11 |
| C11 | lc1-ss | p4→p4（圖） | 圖：新增「CN1 MB」方塊，pin 1「MB-」、pin 2「MB+」，外接「EM brake」線圈（MB+ 接線圈一端，MB- 接另一端，線圈以虛線連到馬達 M）；驅動器內側 pin 2 接「B+」，pin 1 經開關接地 | 這就是修訂紀錄 1.4「新增煞車說明」的內容：文字部分（p2 1.4.3 CN1 煞車連接器表）**沒有改**，新增的只有接線圖上的煞車接線。接線圖仍是點陣圖（1599×1848 → 1310×1609） |
| C12 | lc1-ss | p2–p3 | 刪除空白標題「1.4.4.」；「1.4.5. J6 IO 連接器」→「1.4.4.」、「1.4.6. J7」→「1.4.5.」、「1.4.7. J8」→「1.4.6.」、「1.4.8. CN3 UART」→「1.4.7.」、「1.4.9. J17」→「1.4.8.」 | 語料 lc1-ss.md:103–150 的標題與 194、195 註記中的「表 1.4.5」都要跟著改 |
| C13 | lc1-ss | p7→p7 | 修訂紀錄新增「1.4　20260417　新增煞車說明」 | 修訂紀錄沒提到列 1、2、19 的改動，見 N21 |

確認表內 18 列的改動（列 1、2、4、5、6、10–16、19、21、22、26、28、29）不重複列在這裡；其中兩個值已在第 1 節寫明（列 4、26 只改了 EEP）。

---

## 3. 新版本身的新問題（要回報工程部）

| # | doc_id | 新版頁 | 原文 | 問題 |
|---|---|---|---|---|
| N1 | cia402 | p1–p55 頁首 | 「Model: [Subject]」 | Word 樣板欄位沒填（舊版此處為「創睿智能科技股份有限公司 / Dexmart Robotics Inc.」） |
| N2 | cia402 | p1–p55 頁尾 | 「Revision: 1　Date: 01 September 2026」 | 檔名為 `CIA402-v1-20260918`，舊版頁尾為截斷的「2026-09-1」。新日期 9/1 和檔名 9/18 不符，**無法判定**哪個正確 |
| N3 | cia402 | p9；全份 | 「Rev: 1」 | p9 狀態字表已改，但版次仍 1，全份沒有修訂紀錄表 |
| N4 | bvp-ss-en | p1–p6 頁首 | 「創盟電子工業份有限公司」 | 公司名少「股」（影像確認，不是文字層問題） |
| N5 | bvp-com-en | p1–p47 頁首 | 「創盟電子工業份有限公司」 | 同 N4 |
| N6 | bvp-ss-en | p1、p6 | 頁尾「1.7　17 July 2025」；p6 修訂紀錄末列「1.7　20250717　Model Revision」 | p1 數位輸入規格已改（列 5），版次、日期、修訂紀錄都沒更新 |
| N7 | bvp-ss-zh | p1–p6、p6 | 頁尾「1.6　15 November 2026」；p6 修訂紀錄末列「1.6　20250714　機種修訂」 | 發行日期改了，版次沒改，修訂紀錄沒有新條目；p4 接線圖的改動（C1）沒有記錄。舊版日期 17 July 2025 和修訂紀錄 20250714 本來就不同 |
| N8 | bvp-ss-zh | p4（圖） | 圖：外部24V 群組「XH2- 9」；差動5V 群組「差動- 8」 | 同一張圖內 XH2- 一處 pin 9、一處 pin 8；和英文版 bvp-ss-en p4（兩處都是 8）也不一致。p3 表為「9　XH2-」 |
| N9 | bvp-com-en | p18、p47 | 「04-04　ACC Time No.3　0403h　4004h」；修訂紀錄末列「1.4　20250630　Add STO description.」 | RAM 仍 4004h，和 DEC Time RAM 起點 4004h 重疊（中文版 p19 為 4003h）；改動沒有更新版次與修訂紀錄（頁尾仍 1.4 / 30 June 2025） |
| N10 | dev-com-zh | p46、全份頁尾 | 「1.5　（空白）　數位減速時間位址修正」；頁尾「1.5　11 August 2023」 | 1.5 沒有日期；頁尾 Release Date 仍是 1.4 的日期 |
| N11 | dev-com-zh | p46 | 「數位減速時間位址修正」 | 修訂紀錄只寫這一項，沒記錄 4A61h→4A01h、411h→4A11h、4A616h→4A16h、0404h→0403h、狀態碼、No.1→No.3、描述「加速」→「減速」、交互參照改變；而且「位址修正」實際只改了 ID（C4），位址沒改 |
| N12 | dev-com-zh | p20、p21 | p20「04-09 ~ 04-12　M1 數位減速時間　0404h ~ 0407h　4004h ~ 4007h」；p21「04-05 ~ 04-08　M1 數位緩加速時間 No.0 ~　0404h ~ 0407h　4004h ~ 4007h」 | 同一組位址同時給兩個參數；新 ID 和英文版 dev-com-en（未改版）p20「04-05 ~ M1 DEC Time No.0 ~ 0404h ~」、p21「04-09 ~ M1 ACC Time Rate No.0 ~ 0408h ~」不一致。LC1 新版 p14/p15 的排法是 04-09 減速＝0408h、04-05 緩加速＝0404h。DEV 正確的 ID 與位址對應**無法判定**，需工程部確認 |
| N13 | dev-com-zh | p12、p13、p16、p17、p19、p41、p45、p1 | 「請參閱”0 保護功能”」；p45 標題「保護功能」；p1 目錄「A1 - 保護功能 ... 45」 | 交互參照顯示「0」；附錄標題沒有 A1 編號，目錄卻還有 |
| N14 | dev-com-zh | p1、p20 | 目錄「3.4.1 運轉資料 ... 20」；p20 標題「3.4.1 運轉資料與轉矩限制功能」 | 目錄和內文標題不一致 |
| N15 | dev-com-zh | p16 | 「4061h　2　M1 報警 No.」 | M2 的 4A61h 已改成 4A01h，M1 的對應位址仍印 4061h（前後為 4600h、4602h），疑同類錯誤沒有一起改（語料 dev-com-zh.md:463 已有註記） |
| N16 | dev-com-zh | p15 | 「3　EBRAKE　當 BRAKE 為 ON，馬達處於制動剎車狀態。」 | 狀態名改成 EBRAKE，條件說明仍寫 BRAKE |
| N17 | dev-ss | p1、p3、p7 | 頁尾「1.7　13 Dec 2024」；p7 修訂紀錄末列「1.7　20241213　IO 功能新增 STO」 | 電源電壓、工作溫度、CTRL+ 已改，版次、日期、修訂紀錄都沒更新 |
| N18 | dev-ss ↔ dev-um-zh / dev-um-en | dev-ss p1、p3；dev-um-zh p3、p9；dev-um-en p3、p8 | dev-ss「F : 24~70VDC」「控制電源輸入(24~70VDC)」；dev-um-zh「F ：20~70VDC」「控制電源輸入(20~70VDC)」；dev-um-en「F : 20~70VDC」「(20~70VDC)」 | 規格書改成 24V 下限，兩份使用手冊沒改版，跨文件不一致 |
| N19 | canopen-zh | p6 | 「4.0　04 Jul 2025　初版發布。」「8.0　15 Jan 2026　新增 OMSX 和 Cia402 說明」 | p108、p143 已改（PDF 建立日期 2026-11-15），REV HISTORY 沒有新條目，封面仍 Rev: 8 |
| N20 | canopen-zh ↔ canopen-en；canopen-zh p146 | canopen-zh p108、p146；canopen-en p105 | canopen-en p105 Function 列仍為「ms oms ila tr rm ms w sod qs ve f oe so rtso」（rtso 在 bit 2）；canopen-zh p146 圖「Torque slope (60B7h)」 | 中文版已修 rtso，英文版沒改版，中英版現在不一致；p146 圖的物件號 60B7h 和 p144/p148 的 6087h 仍不一致（舊問題，這次沒一起修） |
| N21 | lc1-ss | p7 | 「1.4　20260417　新增煞車說明」 | 列 1（工作溫度）、列 19（25mA）、列 2（J6 接線圖 Y0/Y1）也改了，修訂紀錄沒寫 |
| N22 | lc1-com | p14、p35 | 「~0403h　~4004h」；修訂紀錄只有「1.0　20250203　Preliminary.」，頁尾「1.0　3 February 2025」 | RAM 仍和 04-05 的 4004h 重疊；有改動且重新分頁（36→35 頁），版次與修訂紀錄沒更新 |
| N23 | omj1e-ss（新增） | p1 目錄 | 「Dimension (mm) 3」「Interface 4」「Encoder Magnet Arrangement Requirement 5」「Rev History: 6」 | 實際頁碼為 Dimension p4、Interface p5、Encoder Magnet p8、Rev History p9 |
| N24 | omj1e-ss（新增） | p3 | 「MBRAKE connecotor」 | 錯字（connector） |

---

## 4. 已改事實清單（給後面改答案鍵用）

格式：`doc_id | 舊值 | 新值 | 新版頁 | 搜尋用關鍵字`

```
lc1-ss | 工作溫度 -20 ~ 40 ℃ | 0 ~ 40 ℃ | p1 | -20 ~ 40, -20~40, -20℃, -20 ℃
lc1-ss | J6 接線圖 pin3=Y0、pin4=Y1 | pin3=Y1、pin4=Y0（與 p2 表一致） | p4（圖） | Y0, Y1, J6, pin 3, pin 4
lc1-ss | J6 接線圖外部電源 5 ~ 40VDC 15mA | 5 ~ 40VDC 25mA | p4（圖） | 15mA, 15 mA
lc1-ss | 接線圖無煞車接線 | 新增 CN1 MB：pin1 MB-、pin2 MB+、外接 EM brake | p4（圖） | CN1, MB-, MB+, 煞車, 剎車, brake
lc1-ss | 小節 1.4.5 J6 / 1.4.6 J7 / 1.4.7 J8 / 1.4.8 CN3 / 1.4.9 J17 | 1.4.4 / 1.4.5 / 1.4.6 / 1.4.7 / 1.4.8 | p2–p3 | 1.4.5, 1.4.6, 1.4.7, 1.4.8, 1.4.9
lc1-ss | 版次 1.3（5 February 2026） | 1.4（17 April 2026） | p1–p7 | 1.3, 5 February 2026, Revision
lc1-com | 數位加速時間 EEP 0400h ~ 0404h | 0400h ~ 0403h（RAM 仍 4000h ~ 4004h） | p14 | 0404h, 0400h ~ 0404h, 04-04
lc1-com | 頁數 36 | 35（舊 pN ≈ 新 p(N−1)） | 全份 | of 36, p36
bvp-com-en | ACC Time No.0~3 EEP 0400h ~ 0404h | 0400h ~ 0403h（RAM 仍 4000h ~ 4004h） | p18 | 0404h, 04-04, ACC Time
bvp-ss-en | 數位輸入 External 24VDC | External 15~30VDC 25mA | p1 | External 24VDC, 24VDC, 24 VDC
bvp-ss-zh | 接線圖 XH2-（外部24V 群組）pin 8 | pin 9（差動5V 群組仍 8） | p4（圖） | XH2-, XH2- 8
bvp-ss-zh | Release Date 17 July 2025 | 15 November 2026（版次仍 1.6） | p1–p6 | 17 July 2025, Release Date
canopen-zh | 狀態字表 rtso 印在 bit 2 欄 | rtso 在 bit 0（bit15→0：ms ms oms oms ila tr rm ms w sod qs ve f oe so rtso） | p108 | rtso, bit 2, 狀態字
canopen-zh | 圖 Target slope (6087h) | Torque slope (6087h) | p143 | Target slope
cia402 | 狀態字表 rtso 印在 bit 2 欄 | rtso 在 bit 0 | p9 | rtso, bit 2
cia402 | 頁首 創睿智能科技股份有限公司 / Dexmart Robotics Inc. | Model: [Subject] | p1–p55 | 創睿, Dexmart Robotics
cia402 | 頁尾日期 2026-09-1 | 01 September 2026 | p1–p55 | 2026-09-1, 2026-09-18
dev-ss | 電源電壓 F : 20~70VDC | 24~70VDC | p1 | 20~70, 20 ~ 70, 20V, 20VDC
dev-ss | 寬電壓使用範圍 (20 ~ 70 VDC) | (24 ~ 70 VDC) | p1 | 寬電壓, 20 ~ 70
dev-ss | CTRL+ 控制電源輸入(20~70VDC) | (24~70VDC) | p3 | CTRL+, 控制電源
dev-ss | 工作溫度 -20 ~ 45 ℃ | 0 ~ 40 ℃ | p1 | -20 ~ 45, -20~45, 45 ℃, 45℃
dev-com-zh | M2 報警 No. 4A61h | 4A01h | p17 | 4A61h, 4A61
dev-com-zh | 直接 IO 輸出(Yn) 411h | 4A11h | p18 | 411h
dev-com-zh | M2 當前位置 Pos 4A616h | 4A16h | p18 | 4A616h
dev-com-zh | M1 數位加速時間 0400h ~ 0404h / 4000h ~ 4004h | 0400h ~ 0403h / 4000h ~ 4003h | p20 | 0404h, 4004h, 04-04
dev-com-zh | M1 數位減速時間 ID 04-05 ~ 04-08 | 04-09 ~ 04-12（位址仍 0404h ~ 0407h，與 p21 衝突） | p20 | 04-05, 04-08, 數位減速時間
dev-com-zh | M1/M2 數位減速時間描述「馬達加速時間數位設定」 | 「馬達減速時間數位設定」 | p20 | 加速時間數位設定
dev-com-zh | M2 數位轉矩限制 No.0 ~ No.1（03-25~03-28） | No.0 ~ No.3 | p20 | No.1, 03-25, 數位轉矩限制
dev-com-zh | 馬達狀態說明 3=BRAKE、9=SLIGHT-POS-KEEPING、無 STO | 3=EBRAKE、8=SLIGHT-POS-KEEPING、9=STO | p15 | BRAKE, SLIGHT-POS, STO, 3.3.2
dev-com-zh | 參照「A1 -保護功能」；附錄標題「A1 - 保護功能」 | 「0 保護功能」；標題「保護功能」 | p12, p13, p16, p17, p19, p41, p45 | A1 -保護功能, A1 - 保護功能
dev-com-zh | 版次 1.4 | 1.5（Release Date 仍 11 August 2023） | p1–p46 | 1.4, Revision
```

---

## 5. OMJ1E（新增文件 `OMJ1E-SpecSheet-20260414.pdf`）

共 9 頁，全英文（Word 輸出，A4）。產品是「OMJ1 - Joint Motor Servo Drive」，型號 OMJ1E-N006RE：關節馬達用的小型伺服驅動器，雙磁編碼器（Motor 與 Reducer 各 12+ bit），額定電壓 24 ~ 48 VDC、過壓 63 V、欠壓 18 V，額定電流 6 A rms、最大「18A for 5sec+」，外型「OD=50mm, T=20mm」；通訊為 EtherCAT（CiA402：CSP、PP、PV、CST、PT、HM）加 UART Modbus RTU 115200 bps（設定參數用），運轉模式多了「Joint mode」。首頁有「NOTE: This is a preliminary specification…」，**每頁頁尾（含 p1）都有機密聲明**「This document contains confidential and proprietary information of Dexmart. Unauthorized disclosure, copying, or distribution is strictly prohibited.」，版次 1.1 / 14 Apr 2026（修訂紀錄：V1 2026-0412 Preliminary draft；V1.1 2026-0414 Revise wiring diagram）。和 OMS1/OMS2 的關係：三份是同一系列、同一樣板的「Joint Motor Servo Drive」規格書（章節順序相同，63 V / 18 V 保護值相同，EtherCAT 物件模式清單與 UART 說明相同），差別是 OMS1 為 10 A（OMS1C-N010RE）、OMS2 為 15 A / 30 A（OMS2C／OMS2E），OMJ1E 是更小的 6 A 圓形板，只有 E（EtherCAT）型號，數位輸入是 5 V 單端而不是 OMS1/OMS2 的 STO1/STO2。p4 尺寸圖、p7 接線圖是點陣圖。OMS1/OMS2 在 CONFIRM.md 列為機密手冊；OMJ1E 有相同的機密聲明，納入語料時應比照處理（此為建議，未經操作員決定）。

---

## 6. 重建範圍建議

類型：(a) 只有頁首/版面，內容相同；(b) 少數頁內容改；(c) 重新分頁＋內容改。

| doc_id | 類型 | 內容有改的新版頁 | 說明 |
|---|---|---|---|
| bvp-com-en | (b) | p18 | 每頁頁首改字；分頁不變；頁面尺寸 Letter→A4，頁內圖解析度降低 |
| bvp-ss-en | (b) | p1 | 每頁頁首加公司名；分頁不變 |
| bvp-ss-zh | (b) | p4（圖） | 頁尾日期每頁改；**p4 接線圖變成點陣圖，沒有文字層，重建需讀圖**（語料 bvp-ss-zh.md 的 p4 接線表要改 XH2- 為 9，並保留圖內 8/9 不一致註記） |
| canopen-zh | (b) | p108、p143（圖） | p54 只有渲染差異 |
| cia402 | (b) | p9 | 每頁頁首（Model: [Subject]）與日期改；p2–p4 目錄只改編號格式 |
| dev-ss | (b) | p1、p3 | p2、p6 只有渲染差異 |
| dev-com-zh | (c) | p1（目錄）、p12、p13、p15、p16、p17、p18、p19、p20、p41、p45、p46 | 每頁頁首頁尾改；p12–p15、p23–p29、p34–p35 有跨頁移動，總頁數不變 |
| lc1-ss | (c) | p1、p2、p3（節號）、p4（圖）、p7 | p4–p6 重新分頁；**p4 接線圖為點陣圖，新增煞車接線需讀圖** |
| lc1-com | (c) | p14（另 p1 目錄頁碼） | 36→35 頁，「2.1」之後整體前移一頁，pagemap 需全部重建 |
| omj1e-ss（新） | 新增 | 全 9 頁 | 尚無 doc_id 與 docs.json 條目；p4、p7 為點陣圖 |

其餘 18 份 sha 相同，不需重建。

---

## 附：方法與未驗證事項

- 文字比對：舊、新 PDF 以 `pdftotext -raw` 斷詞後整份做序列比對（去除頁首頁尾樣板字串），再以 `pdftotext -layout -f N -l N` 逐頁核對原文；本文件的引文取自新版文字層，圖內文字取自 150–220 dpi 影像目視。
- 影像比對：canopen-zh p54/p143/p146、dev-ss p2/p5/p6、lc1-ss p2/p4、bvp-ss-en p4/p6、bvp-ss-zh p2/p4/p5、bvp-com-en p3/p29/p37、cia402 頁首做過逐頁目視或疊圖。bvp-com-en、bvp-ss-*、dev-com-zh、lc1-* 其他頁只比對文字層；這些頁若有**只存在於圖中、沒有文字層**的改動，本文件沒有涵蓋（dev-com-zh、lc1-com 沒有內文圖片；bvp-com-en 只有 p3、p29、p37 有圖）。
- 「已修正」只代表新版 PDF 前後一致，正確值仍以工程部回覆為準；確認表的「工程部回覆」欄目前為空。
- 未開封存題、未使用 GPU/AWS、未改 repo 內其他檔案。
