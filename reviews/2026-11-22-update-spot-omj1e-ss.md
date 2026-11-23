# 抽查：omj1e-ss（OMJ1E SpecSheet）清理稿與 PDF 逐頁比對

- 文件：`corpus_v3/src/omj1e-ss.md`（270 行，9 個 `<!-- page N -->`）
- PDF：`驅動器手冊2/驅動器手冊/OMJ1E-SpecSheet-20260414.pdf`（9 頁，Rev 1.1，14 Apr 2026）
- 日期：2026-11-23
- 方法：每頁 `pdftoppm -r 100` 頁圖（`/data/tmp/spot-omj1e/pN-N.png`）＋ `pdftotext -layout` 全文，逐格比對表格；fig block 對照 `corpus_v3/figs/omj1e-ss/<id>.png` 裁圖與 `gates/omj1e-ss/figures.json`（bbox、words）、`p4-f1.read2.json`、`p7-f2.read2.json`。規則依 `corpus_v3/BRIEF.md` §3–4。p1 目錄依 R3b 刪除，不列為缺漏。只讀，未跑 git。
- 等級：🔴 = 值／列／頁錯或內容缺漏；🟡 = 格式問題、不失資訊（或資訊在同文件他處仍可得）；⚪ = 備註。

## 逐頁結論

| 頁 | 內容 | 結果 |
|---|---|---|
| 1 | 標題、Product Summary、NOTE、產品照片（p1-f1） | 正確 |
| 2 | Power／Control／Communication Specifications 三表 | 逐格正確 |
| 3 | General Specifications | 逐格正確（含原印錯字 `connecotor` 保留） |
| 4 | Dimension 圖 p4-f1 | 12 個尺寸／角度全對，8 個標籤全對 |
| 5 | Power 接頭、IO 表、UART 表、p5-f1 | 表值正確；見 🔴4、🟡1、🟡4 |
| 6 | MBRAKE 表、p6-f1 | 表值正確；見 🟡2 |
| 7 | EtherCAT IN / OUT 表、p7-f1、接線圖 p7-f2 | 表值正確；接線圖見 🔴1–3、🟡3、🟡5 |
| 8 | 磁鐵配置圖 p8-f1、規格表 | 正確 |
| 9 | Rev History | 正確 |

## 發現

| # | 等級 | 頁 | src 內容 | PDF 實際 |
|---|---|---|---|---|
| 🔴1 | 🔴 | 7 | p7-f2 IO 表：`\| \| 4 \| Reserved \| 0V \|`；pin 1 列 `0 to 5V; +5VDC, 3K3`，沒有 0V | `0V` 是 pin 1 輸出電路裡 MOSFET 源極接地符號的標籤（3K3 上拉到 +5VDC、MOSFET 拉到 0V）。pin 4 只有一條標 `Reserved` 的線，沒有接任何東西。0V 被放到錯的腳位，pin 1 的開汲極到 0V 也沒寫出來。 |
| 🔴2 | 🔴 | 7 | p7-f2 MOTOR CONNECT 表：`J3` 只寫在第一列，TP1、TP2、U、V、W、ENC 的 Connector 欄留空 | 依這份 fig 自己的寫法（J6 的 pin 2–9 也是留空代表同一接頭），空白會被讀成「同屬 J3」。PDF 中 `J3` 框只包含 1（MB+）、2（MB-）；TP1/TP2（焊墊）、U/V/W（焊孔）、ENC 是 MOTOR CONNECT 裡另外的端子，不屬於 J3。 |
| 🔴3 | 🔴 | 7 | p7-f2 `POWER IN (DC Supply 24/48V, Fuse ~ 20A)` 後接只有兩欄的表 `J1 B+ / B- / J2 B+ / B-`，沒有 Connected to 欄 | R7 要求額定值要跟著腳位寫（2026-11-01 m1-ss p4-f1 的前例）。PDF：24/48V DC Supply 的正極經開關、`Fuse ~ 20A` 接到 J1 B+，再經接點接到 J2 B+；負極經接點同時接到 J1 B- 與 J2 B-，所以 J1/J2 是並聯，保險絲只在 B+ 線上。src 把標籤合成一行標題，看不出保險絲在哪條線，也看不出 J1/J2 並聯。（標題括號是組合出來的文字，不是原印的一行。） |
| 🔴4 | 🔴 | 5 | IO 接頭圖上的腳位編號 `1 2 3 4 5 6 7 8 9` 在 src 中完全沒有（不在本文，也不在 p5-f1） | 文字層與頁圖都有印（figures.json p5-f1 words 也列出這 9 個數字），標示實體接頭上 pin 1→9 的位置。腳位功能表仍在，所以影響小，但屬於原印內容缺漏。 |
| 🟡1 | 🟡 | 5 | p5-f1 fig 區塊內又抄了一次 IO 表與 UART 表（本文已各有一份），UART 接頭圖的 `3 2 1` 放在本文 | 兩張表在 PDF 只印一次；docling 的 bbox 剛好把表格框進圖裡。結果語料出現重複內容，而且圖上的腳位編號 `3 2 1` 沒有放進 fig 區塊（R7：圖內文字不進本文）。不失資訊。 |
| 🟡2 | 🟡 | 6 | `2 1` 放在本文，p6-f1 只有 `[圖] MBRAKE` | `2 1` 是 p6-f1 圖框裡的文字（figures.json words = `2`, `1`），應寫在 fig 區塊內。不失資訊。 |
| 🟡3 | 🟡 | 7 | `8 7 6 5 4 3 2 1` 放在本文，p7-f1 只有 `[圖] EtherCAT IN / OUT` | 這些腳位編號印在接頭圖上（p7-f1 bbox 內）。處理方式和 p5 不一致（p5 把表抄進圖，p6/p7 沒有）。不失資訊。 |
| 🟡4 | 🟡 | 5 | `#### Power` 後面是 `B` `+` `G` `N` `D` 五行，各一個字元 | PDF 在 XT30 接頭圖下方直排印出 `B+`（左腳）與 `GND`（右腳）。逐字元斷行後 `B+`、`GND` 都不會成為完整 token，左右對應也看不出來。figures.json 沒有為這張接頭圖建立 figure（gate 漏了），所以沒有 fig 區塊。 |
| 🟡5 | 🟡 | 7 | p7-f2 各表的 Connector／Connected to 欄只寫在第一列（J1/J2、J5、J6、J7、EtherCAT IN/OUT）；J6 pin 3 的 Signal／Connected to 空白；pin 6 空白 | R6a 要求合併值寫進每一格。PDF：pin 3 接到 pin 2 的 GND 節點（圖左另有內部接地）；pin 5、6 短接到 `+5VDC`。src 只在 pin 5 寫 +5VDC，pin 3、6 的接法沒寫出來（p5 腳位表仍寫 3=GND、6=5V，所以資訊在別處還找得到）。 |
| ⚪1 | ⚪ | 7 | J6 儲存格帶 `[手冊不一致：IO 連接器與 EtherCAT IN 連接器在接線圖中都標為 J6]` | 正確：PDF 接線圖中 IO 與 EtherCAT IN 確實都標成 `J6`。 |
| ⚪2 | ⚪ | 4 | p4-f1：50、~20、84.12°、22.1、22.5、22.5、132.04°、14.3、68°、95°、27°、122°；MBRAKE/Power/IO/UART/EtherCAT Port；W V U | 和裁圖逐一核對完全一致，也和 read2 一致。Label 欄全部空白，符合 R7（圖上沒有前綴）。 |
| ⚪3 | ⚪ | 7 | p7-f2 其他連線：J3 1 MB+／2 MB- → EM BRAKE；TP1 → NTC＋3.3VDC 上拉；TP2 → NTC；U/V/W/ENC → Motor；J5 3 TX→UART RX、2 RX→UART TX、1 GND→UART GND；J6(EtherCAT) 與 J7 的 7 TX_P／6 TX_N／5 RX_P／4 RX_N → EtherCAT IN／OUT；J6(IO) 1 Y0 0 to 5V、7 GND、8 X1、9 X0 | 都和圖一致。 |
| ⚪4 | ⚪ | 2 | `R25=10K, R25/100~=4000` | PDF 中 25、25/100 是下標，攤平成一般文字，可以接受。 |
| ⚪5 | ⚪ | 1 | 第一行 `OMJ1 - Joint Motor Servo Drive` | 這是每頁都有的頁首，在 p1 當封面標題保留、其他頁刪除，符合 §3／R3a。p1 目錄的頁碼和實際頁碼不同（例如 Dimension 寫 3，實際在 p4），目錄已依 R3b 刪除，不影響內容。 |
| ⚪6 | ⚪ | 8 | p8-f1：Off-axis misalignment、Dummy Gear、N、S、Air Gap、IC、PCB；規格表 6 列 | 標籤齊全，表值逐格正確。 |

## 統計

- 🔴 4（p7 ×3、p5 ×1）
- 🟡 5
- ⚪ 6
- 表格數值（p2、p3、p5、p6、p7、p8、p9）逐格核對沒有錯值；問題集中在 p7 接線圖的連線歸屬，以及圖內文字放在 fig 區塊內還是本文。
