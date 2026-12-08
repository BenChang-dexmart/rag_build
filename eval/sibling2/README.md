# dev_sibling2：同頁／相鄰頁同格式表選錯的開發題（2026-12-08）

非封存開發題，可以照它修。每題的答案只在一張表（或一段清單）裡；**同一份手冊的同一頁或相鄰頁**還有一張同格式的表，條件不同（接線方式、接頭、模式、介面、軸、編碼器種類、參數值、歸原方法），印的是另一個值。這張表記為 `trap`。題目都寫出區分條件，所以 `expected_gate` 都是 PASS。這組用來量「讀者有沒有從對的那張表取值」。

與第一組 `eval/sibling/` 的差別：第一組的 gold／trap 可以在不同頁、不同手冊甚至中英版之間；這組限定 gold 與 trap 在同一份手冊、頁距 ≤ 1。

## 出題者讀了什麼、沒讀什麼

- 讀了：`eval/sibling/README.md`、`siblib.py`、`build_dev_sibling.py`、`items_sibling.py` 前 40 行（只看格式）、`dev_sibling.jsonl` 的題號與（doc_id, page）組合（只用來避免重複）；`corpus_v3/src/*.md`、`corpus_v3/docs.json`；來源 PDF（`驅動器手冊2/驅動器手冊/`）做抽查。
- 沒讀：`/data/*-sealed`、`gpu_job/`、`reviews/`、`docs/gate2-*`、`docs/gpu1-*`、`docs/briefs/` 的結果與診斷檔、其他 eval 題組、任何產品程式（根目錄 `*.py`、`demo/`、`deploy/`）。
- 沒有跑任何模型或檢索；題目只依手冊內容出，與系統答對答錯無關。

## 檔案

| 檔案 | 用途 |
|---|---|
| `dev_sibling2.jsonl` | 24 題（全部 PASS） |
| `items_sibling2.py` | 題目原稿：題目、答案說明、gold／trap 的（文件、頁、該行 regex、行數）。`cond` 欄只給統計用，不寫進 jsonl |
| `build_dev_sibling2.py` | 抽引文、檢查、寫檔；任一檢查失敗就不寫檔（沿用 `eval/sibling/siblib.py`） |

重產：`python3 -B eval/sibling2/build_dev_sibling2.py`（`-B` 避免在 `eval/sibling/__pycache__` 寫入快取檔）

最後一行印 sha256。目前輸出：`ALL CHECKS PASS 24`，`dev_sibling2.jsonl` sha256：`99f7d9342506b8cbf437a3d1d74264a06a761947917a95f7ed518ecb4ffb0707`

## 欄位

`id, question, lang, type, products, expected, gold[{doc_id,page,quote}], trap{doc_id,page,quote}, answer_value, trap_value, expected_gate, notes`，與第一組相同。題號 `ds3-001`～`ds3-024`。`notes` 寫 sibling 種類、兩張表的位置與頁距。

## 檢查（`build_dev_sibling2.py`）

沿用第一組的 5 項：

1. 每筆引文都逐字出現在該頁正規化後的文字中（兩種正規化各比一次）。
2. 主要 gold 引文在該頁只出現一次。
3. gold 引文與 trap 引文不同。
4. `answer_value` 在 gold 引文內，且不在 trap 引文內（英數字邊界比對）。
5. `trap_value` 在 trap 引文內，且 `answer_value != trap_value`。

這組另加：

6. 引文所在行帶有編修註記（`[中英版不一致`、`[手冊不一致`、`[手冊疑似錯誤`、`[原印`、`[判讀`、`[依 `）就報錯。第一組是截斷後照用；這組直接拒絕，因為規格不准在手冊不一致或疑似誤印處出題。
7. gold 與 trap 在同一份手冊，頁距 ≤ 1；`notes` 必須寫出「頁距 N」且與實際相符。
8.（doc, gold 頁, trap 頁）不得出現在 `eval/sibling/dev_sibling.jsonl`，同一頁組反過來（trap 頁, gold 頁）也不行。
9. 同一頁組（不分順序）最多 3 題；至少 8 份手冊、至少 20 題。

反向測試：在暫存資料夾放 3 個故意錯的題目（帶 `[手冊疑似錯誤]` 的列、與 ds2-001 相同的 dev-ss p4/p4、頁距 2），腳本分別報出第 6、8、7 項錯誤，也沒有寫出 jsonl。

## 統計

| 項目 | 數量 |
|---|---|
| 題數 | 24 |
| 英文／中文 | 12 / 12 |
| type | fact 24 |
| expected_gate | PASS 24 |
| 主要 gold 所在手冊 | 16 份 |
| 頁距 0／1 | 11 / 13 |

每份手冊題數：

| 手冊 | 題數 | 題號 |
|---|---|---|
| afs-ss-en | 2 | ds3-001, 002 |
| dev-um-en | 2 | ds3-003, 004 |
| ev-ss-en | 2 | ds3-005, 006 |
| oms2-ss | 1 | ds3-007 |
| rms1-ss-en | 2 | ds3-008, 009 |
| canopen-en | 2 | ds3-010, 011 |
| dev-com-en | 1 | ds3-012 |
| dev-um-zh | 1 | ds3-013 |
| ev-ss-zh | 1 | ds3-014 |
| canopen-zh | 2 | ds3-015, 016 |
| ev-um | 2 | ds3-017, 018 |
| m1-um-zh | 1 | ds3-019 |
| lc1-ss | 1 | ds3-020 |
| cia402 | 2 | ds3-021, 022 |
| m1-ss | 1 | ds3-023 |
| bvp-com-zh | 1 | ds3-024 |

products 欄：DEV 8、EV 5、AFS 2、RMS1 2、M1 2、OMS2 1、LC1 1、BVP 1、未寫產品 2（CiA 402 通用協定題）。

條件種類：

| 條件種類 | 題數 | 例子 |
|---|---|---|
| 模式 | 5 | DEV／M1 OP 模式 2（PFM）vs 3（PWM）換算式、EV SC vs CC 模式表、EV 類比調速 vs PFM/PWM 調速的 02-03 表 |
| 接線方式 | 4 | AFS SINK 內部 5V vs SINK 外部 24V vs SOURCE 24V、EV sink vs source |
| 連接器 | 4 | DEV CN5/CN6 vs CN8、LC1 J7 vs J6、M1 CN2 vs CN3 |
| 介面 | 3 | RMS1 外接編碼器 SSI/BiSS vs RS422、OMS2 CANBUS vs EtherCAT 接頭 |
| 參數值 | 3 | Echo-BITF 0004h vs 0064h（DEV、BVP）、CiA 402 Change set immediately = 1 vs 0 |
| 兩軸 | 2 | CANopen 範例 Encoder 馬達 1 vs 馬達 2（COB-ID） |
| 編碼器種類 | 2 | CANopen 範例 Encoder 馬達 vs Hall 馬達的回應內容（中英各一） |
| 歸原方法 | 1 | CiA 402 Method 1 vs Method 2 |

## PDF 抽查（6 題）

先用 `pdftotext -f N -l N` 確認 corpus 的 page N 就是 PDF 第 N 頁（AFS p11、EV 規格書 p6/p7/p10/p11、EV 使用手冊 p18、CANopen 中文 p54/p55 都對得上）。接線圖轉出的表是清理時從圖抄的，不是 PDF 印的表格，所以 6 題中有 4 題挑接線圖題。

| 題號 | 怎麼查 | 結果 |
|---|---|---|
| ds3-002（AFS SOURCE 的 R1） | `pdftoppm` 轉 p11 看圖；`pdftotext` 讀 p10 | 符合。p11 SOURCE 圖 R1*1 畫在 CN8-6 Y1- [BUSY-OUT]；p10 SINK 24V 圖 R1*1 在 Y1+。兩頁頁首分別是「SOURCE Connection」與「SINK Connection – external 24VDC」，都寫 SW1-1 OFF |
| ds3-014（EV SOURCE 不用的接點） | p7 轉圖看；p6、p7 `pdftotext` | 符合。p7 圖左側註記「＊XH僅支援Sink連接／使用外部電源SOURCE連接時／GND接點不使用」；p6 註記「＊使用內部電源時 IN-COM接點不使用」 |
| ds3-020（LC1 J6 pin 2） | p4 轉圖看 | 符合。J6 I/O 第 2 腳 A1X (Reserved)；J7 I/O 第 2 腳 A0X 接 0 ~ 5VDC |
| ds3-006（EV SW2-8） | `pdftotext` p10、p11 | 符合。p10「Sink logic… Please set the SW2-8 to ON.」；p11「Source logic… Please set the SW2-8 to OFF.」 |
| ds3-016（CANopen Hall 馬達回應） | `pdftotext -layout` p54、p55 | 符合。p55 10.7 Hall 馬達 1：181h，Data 4–5 = M1: Motor Current、6–7 = Hall Cnt；p54 10.4 Encoder 馬達 1 回應 Data 4–5 = M1: Current Encoder Index |
| ds3-017（EV PFM/PWM 調速的 02-03 = 1） | `pdftotext -layout` p18 | 符合。5.3.2 表 02-03 = 1、No.0~1：Pulse／A1／A2／D。PDF 的「轉速 Pulse」與「轉矩限制 D」是跨 No.0~1、2~7 的合併儲存格，corpus 拆成兩列各寫一次，值不變 |

## 存疑與注意

- **ev-ss-zh p7 的 Y1 限流電阻**：PDF p7（SOURCE）的圖 R1 畫在 Y1-（第 10 腳），但 corpus 把 R1 寫在 Y1+ 那列（與 p6 SINK 相同）。這是 corpus 抄圖的差異，不在本組任何引文內；本組沒有用這列出題，建議清理時更正。
- **ev-ss-zh p7 SW2 列**：corpus 為 `| SW2 | 8 | ON | SW2-8:OFF |`，標示欄（ON）與設定欄（OFF）看起來矛盾（ON 是開關本體上的字樣），所以 EV 的 SW2-8 題改用英文規格書 p10/p11 的文字句（ds3-006）。
- **Echo-BITF 範例 2（ds3-012、ds3-024）**：兩份手冊範例 2 的 DATA1 都印 `0010h` 卻註明 256 r/min（範例 1 是 `0100h`），看起來是誤印。題目只考 Echo-BITF 列（0064h vs 0004h），不碰 DATA1。
- **ds3-001、ds3-006 的引文是一行文字**，不是表格列；它們是兩張同格式接線圖各自的頁首設定句，答案（SW1-1／SW2-8 撥 ON 或 OFF）只在這句。
- **ds3-004 與 ds3-019** 都考 PFM vs PWM 的虛擬電壓換算式（DEV 速度模式、M1 Duty 模式，數值相同）。dev-um-zh p20 與 m1-um-zh p17 的式子印成 `0. 1`（多一個空格），所以中文題用 m1-um-zh Duty 模式 p20/p21 的版本。
- **ds3-010／011（英文）與 ds3-015／016（中文）** 取自同一章範例（CANopen 中英版），但考的點不同：英文考 M2 回應 COB-ID 與 Hall 回應內容，中文考 M2 命令 COB-ID 與 Hall 回應內容。ds3-011 與 ds3-016 是同一知識點的中英版。
- **ds3-011／016 的 trap** 是 Encoder 馬達 1「位置」控制（10.4）的回應表，不是速度控制（10.3）；Encoder 馬達的回應格式在兩個範例相同，題目的條件（Hall vs Encoder）仍只指向 gold。
- **ds3-007（OMS2）**：p6 接線圖的 J 編號與 p5 介面圖不一致（接線圖把 CAN 標成「IO J5/J6」），答案只依 p5 的 CANBUS J5/J6 腳位表，不依接線圖的 J 編號。
- 引文較短的題：ds3-007（`1 CANH`／`1 Res`）、ds3-008（`6 RS422_A`／`6 DATA+`）、ds3-009（`3 CLK+`／`3 RS422_Y`）、ds3-020 gold（`2 A1X (Reserved)`）。它們在該頁唯一，但沒帶表頭；表頭是同頁上方的小標題。
- **ds3-023（M1 CN3）**：m1-ss p2 的 1.4 總表把回生電阻接頭標成 `CN6 RGN-R CN`（與 `CN6 IO CN` 重號），同頁 1.4.2 小標題是 `CN2 RGN-R CN`。答案（CN3 MB 第 1 腳 = MB-）不受影響，題目保留。
- 引文用本資料夾腳本的兩種正規化檢查過；專案的 `eval/check_mvp_questions.py` 不在可讀範圍，沒有用它跑。

## 第二讀（2026-12-08，Sonnet，逐題對照 PDF）

結果在 `second_read.md`：OK 21、答案鍵要改 2、題目有歧義 1、手冊問題 0。已修：

| 題號 | 改了什麼 |
|---|---|
| ds3-014 | 題目改成問「SOURCE 接法時 CN5 的 GND 接點怎麼處理」。原題問「哪個接點不用接」，X5/XH 也是合理答案 |
| ds3-017 | `answer_value` 縮成 `A1 A2`，只留題目問的加速、減速欄 |
| ds3-018 | `answer_value` 改成金標段落裡獨有的寫法「轉矩限制內部設定器 VR 調整」。單寫 `VR` 也會出現在陷阱表裡，建置檢查會拒絕 |

重新建置的結果：ALL CHECKS PASS 24。

語料與 PDF 不一致的地方，已記進 `docs/TASKS.md`，GPU 第 1 場之前不改語料：
- `ev-ss-zh` p7：SOURCE 圖上的 R1 應該在 Y1−／Y2−，語料寫成 Y1+／Y2+。
- `ev-ss-zh` p7：SW2 那一列把方向標示「ON」誤當成 pin 8 的標示。
