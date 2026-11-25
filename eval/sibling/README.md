# dev_sibling：相似段落選錯的開發題（2026-11-25）

非封存開發題，可以照它修。每題的答案只在一段手冊內容裡；同產品或同系列還有一段幾乎一樣的表或清單，印的是另一個值。這段記為 `trap`。相似的兩段可能是兩軸、兩種模式或條件、兩個接頭、兩個版本、參數選項 0/1、系列章 vs 另一系列章，或中英版不一致。題目都寫出區分條件（例如「D 版」「Duty 模式」「09-26 設 1」「encoder model」），所以 `expected_gate` 都是 PASS，不是 CLARIFY。

出題者是 claude_2 派出的獨立出題 agent。出題時：

- 只讀了 `corpus_v3/`（src、docs.json、product_registry.json）、一份來源 PDF（AFS 規格書 p7 的 CN3 版面），以及 `eval/table/README.md` 與 `eval/table/dev_table.jsonl` 前 3 行（只看欄位格式）。
- 沒有讀任何 `/data/*-sealed`、`gpu_job/`、`reviews/`、`docs/gate2-*`、`docs/gpu1-*`、其他 eval 題組或任何產品程式。
- 沒有跑模型；題目只依手冊內容出，與「哪些題系統答錯」無關。

## 檔案

| 檔案 | 用途 |
|---|---|
| `dev_sibling.jsonl` | 42 題（全部 PASS） |
| `items_sibling.py` | 題目原稿。每題只寫題目、答案說明，以及 gold／trap 的（文件、頁、該行 regex、連續行數）；引文由程式從 md 抽出 |
| `siblib.py` | 依 `<!-- page N -->` 切頁、正規化 |
| `build_dev_sibling.py` | 產生 jsonl 並做檢查；任一檢查失敗就不寫檔 |

重產：`python3 eval/sibling/build_dev_sibling.py`（會印出 `ALL CHECKS PASS 42` 和 sha256）

- `dev_sibling.jsonl` sha256：`5c72e16e8509eb6505e34574d68db46a709958edb2c082ce770e45a441cad1f7`
- 題目不是抽籤，是人工逐份讀手冊後挑選。

## 欄位

`id, question, lang, type, products, expected, gold[{doc_id,page,quote}], trap{doc_id,page,quote}, answer_value, trap_value, expected_gate, notes`

- `gold`：第一筆是主要答案段落。其餘是另一語言版本，或另一份手冊印同一個值的段落（例如 CiA 402 內容同時在 `cia402` 與 `canopen-zh/en` 第 17 章）。
- `trap`：相似但答案不同的那一段，只有一筆。
- `answer_value`／`trap_value`：兩段各自印的值（引文的子字串）。
- `notes`：寫出 sibling 種類與兩段的位置。

## 引文規則與檢查

- 引文取自 md 的一行（少數取連續幾行同一張表的資料列，不跨表頭分隔線）。正規化方式：`<br>` 換成空白、`|` 換成空白、去掉行首 `#`，空白合併。這是比照 `dev_table.jsonl` 前 3 行範例的引文寫法；專案的 `eval/check_mvp_questions.py` 在本次禁止閱讀範圍內，所以**引文沒有用專案自己的 checker 跑過**。最可能因正規化差異而不符的是跨 `<br>` 的引文（ds2-021、ds2-027、ds2-036、ds2-037）與取連續多行的引文（ds2-034、ds2-035）。
- 引文在 corpus 的編修註記（`[中英版不一致…]`、`[手冊不一致…]`、`[手冊疑似錯誤…]`、`[原印…]`、`[判讀]`）之前截斷，因為這些註記不在 PDF 上。超過 160 字的列只取前 160 字（答案值一定在內）。
- `build_dev_sibling.py` 逐題檢查：
  1. 每筆 gold／trap 引文都逐字出現在該頁正規化後的文字中，用兩種正規化各比一次。
  2. 主要 gold 引文在該頁只出現一次。
  3. gold 與 trap 引文不同（trap 是另一段，不是同一列的另一欄）。
  4. `answer_value` 在主要 gold 引文內，且不在 trap 引文內（以英數字邊界比對）。
  5. `trap_value` 在 trap 引文內，且 `answer_value != trap_value`。

## 統計

| 項目 | 數量 |
|---|---|
| 題數 | 42 |
| 中文／英文 | 26 / 16 |
| type | fact 42 |
| expected_gate | PASS 42 |
| 答案所在手冊家族 | dev 6、canopen 7、cia402 5、ev 5、lc1 4、bvp 3、m1 3、afs 3、rms1 3、omx 2、oms2 1 |
| products 欄 | DEV 10、EV 5、BVP 4、LC1 4、M1 3、AFS 3、RMS1 3、OMX 2、OMS1 1、OMS2 1、未寫產品 6（CiA 402 通用協定題） |
| 主要 gold 所在手冊 | 21 份 |
| gold 引文總數 | 65（第二讀後；原 66） |

| sibling 種類 | 題數 | 例子 |
|---|---|---|
| 模式 | 11 | 速度 vs Duty OP1 表、PFM vs PWM 建議表、CiA 402 PP／CSP／PV／CSV／HM 位元表 |
| 協定 | 6 | Multi-drive vs Multi-drive lite（FC、CMD）、MD 2.0 vs MD lite |
| 版本 | 3 | DEV SW2 D 版以後 vs C 版以前、DEV Rev A vs Rev B/C、AFS CN3 4.20mm vs 5.70mm |
| 兩軸 | 3 | DEV M1 vs M2（CN7、CN1、03-14/03-30） |
| 參數選項 | 3 | 09-26 = 0 vs 1 的 PDO／寫入 mapping |
| 系列章 | 3 | canopen DEV 章 vs OMSX 章、BVP 章 |
| 介面 | 3 | RMS1 外接編碼器 RS485 vs RS422 vs SSI/BiSS、CiA 402 EtherCAT vs CAN PDO mapping |
| 連接器 | 3 | LC1 J6 vs J7、AFS CN5 vs CN6、EV CN2 OUT1 vs OUT2 |
| 機種 | 2 | AFS CN4 Hall vs Encoder、OMS2 CANBUS vs EtherCAT 型 |
| 中英版不一致 | 2 | M1 05-10 範圍、BVP 報警 10 說明 |
| 其他 | 3 | 粗調 vs 細調 Duty（RMS1 校正）、OMX 控制訊框 vs 回傳訊框、OMX FC/FD/FE 指令 |

## 存疑項

- **ds2-023（BVP 報警 10）**、**ds2-030（M1 05-10）**：這兩題是中英版不一致題。原稿兩題都選中文版；第二讀（見文末）已依 `docs/production-hardening/revision-pairs.md` 改過：ds2-030 改以英文版為準，ds2-023 改為兩版並列。
- **ds2-033（AFS CN3 5.70mm）**：已用原始 PDF p7 版面確認表與 pitch 的對應（W 開頭的表配 4.20mm，Earth 開頭的表配 5.70mm）。手冊沒寫兩種各對應哪個型號，所以題目用 pitch 區分。
- **ds2-007（DEV Rev A CAN ID）**：canopen 第 11 章寫 Rev A 由參數 09-19 設定；但 dev-ss p4 第二張 SW2 表標題是「C 版以前」，沒有明確排除 A 版。`expected` 已改成引出處的寫法，仍請審核確認。
- **ds2-006（DEV CN1 MB2+）**：MB2+ 那列在 corpus 有「手冊不一致：跨頁不一致（照印）」註記，引文在註記前截斷；答案（腳位名稱）不受影響。
- **與 dev_table 可能重疊**：ds2-001 考 DEV SW2（dev_table 有一題 SW2 軸 2 ID，本題改考 D 版／C 版兩表差異）。dev_table README 也列了 LC1、RMS1、EV 的腳位題與 DEV M2 EEP 題，本組 ds2-024（LC1 J7）、ds2-034／ds2-035（RMS1 外接編碼器）、ds2-020（EV CN2）、ds2-003／ds2-005（DEV M2 位址）的主題可能相近；dev_table.jsonl 前 3 行以外不在可讀範圍，沒有逐題比對。
- **ds2-010、ds2-011、ds2-042**：canopen 各系列章的 1002h／1008h 是「參考值」，不是保證的出廠值；`expected` 已照手冊寫成範例值。
- 引文較短的題：ds2-001（`3 4 1 0`）、ds2-038（`Byte[1] = p[15:8]`）、ds2-035 的 trap（`3 RS485_B`）。它們在該頁唯一，但沒帶表頭；表頭在同頁的上一行標題。

## 沒有找到同產品 sibling 的家族

- **oms1-ss**：J4/J5 兩個 CANBUS 接頭腳位相同，沒有值不同的相似段落。OMS1 只出現在 canopen OMSX 章的 1008h 題（ds2-010）。
- **omj1e-ss**：產品內沒有值不同的相似表；唯一的「相似」是接線圖中 IO 與 EtherCAT IN 都標 J6，這是手冊不一致，不適合當有標準答案的題。
- 跨產品的相似表（OMS1 vs OMS2、OMJ1E vs RMS1 的接頭編號）沒有出題，因為那是兩個產品，不是同產品 sibling。
- EV 02-06 初始值在 p21（10）與 p22（20）兩張表不同，看起來是手冊不一致，沒有出題。

## 第二讀 2026-11-25

第二位讀者（Claude）只讀 `corpus_v3/`（src、docs.json、product_registry.json）、來源 PDF（`驅動器手冊2/驅動器手冊/`）、本 README 與 `docs/production-hardening/revision-pairs.md`；沒有讀 `/data/*-sealed`、`gpu_job/`、`reviews/`、其他 eval 題組或程式（只讀了本資料夾的 `build_dev_sibling.py`、`siblib.py` 來確認檢查邏輯，並改了 `items_sibling.py`）。

**怎麼查**：重跑 `build_dev_sibling.py`（引文逐字、答案值在 gold 內、trap 值在 trap 內，42 題全過，且輸出與原檔 sha256 `77cc2f3d…` 一致）；再逐題回到 corpus 該頁讀上下文（表頭、章節、同頁另一張表），並對 ds2-023、ds2-033 讀 PDF 頁面圖，ds2-030 用 `pdftotext` 讀原文；最後檢查題目措辭是否只指向 gold。

**改動**（題號不變，沒有刪題；重產 `dev_sibling.jsonl` 後 sha256 為上方新值）：

| 題號 | 改什麼 | 理由 |
|---|---|---|
| ds2-030 | `answer_value` 改 `1,500–63,000`、`trap_value` 改 `1500～6300`；gold 改 `m1-um-en` p4，trap 改 `m1-um-zh` p4（拿掉原 gold 的 zh p3 預設值列）；`expected`、`notes` 改寫 | revision-pairs.md：m1-um 英文版（末筆 2026-01-17）較中文版（2025-02-05）新，「en wins」。原稿認為英文範圍與預設 6300 不合，其實不矛盾：預設 6300 在 1,500–63,000 之內，兩版預設值都是 6300，沒有「英文版誤印」的證據。PDF 英文版 p4 確實印 1,500–63,000。 |
| ds2-023 | `expected`、`notes` 改為並列：BVP 通訊手冊中英版 A1 表（及中文規格書）= 馬達溫度過高；英文規格書 p6 印「速度超過 05-03」；不得只憑英文規格書把原因答成 05-03。gold／trap／answer_value／trap_value 不變 | revision-pairs.md 對 bvp-ss 的裁決是「同一版本，兩版並列」，不是某一版勝。原稿寫「以中文版為準」與規則不符。PDF 頁面圖確認英文規格書 p6 的說明欄真的整欄錯位一列（印刷如此，不是抽取錯誤），答案由 bvp-com（較新英文版與中文版）獨立支持。 |
| ds2-042 | `expected` 拿掉「(single axis)」「byte 1 carries no second-axis state」 | 手冊只寫「Motor State M2 is reserved for BVP」，沒有「單軸」；原稿是推論，改成手冊原話。 |
| ds2-011 | `expected`、`notes` 拿掉「單軸」「雙軸」 | 同上，手冊沒有這樣寫；改成寫兩章 1002h 的實際內容。 |

**查過、確認沒問題（不改）**：

- ds2-001（D 版 SW2 表）：dev-ss p4 兩張表（D 版以後 SW2-1=1、SW2-2=0 → 3、4；C 版以前同撥法 → 5、6）。canopen 第 11 章 Rev D+ 表的欄名是 ID2 (SW2-2)、ID1 (SW2-1)（和 Rev B/C 表欄序相反），按欄名讀同樣得 3、4，與 dev-ss 一致。
- ds2-006（DEV CN1 MB2+）：`CONFIRM.md` 記錄的不一致是 p5 接線圖用「2+/2-、1/2」標示，圖上馬達 2 的腳位仍是 MB+／MB-，與表一致；答案 MB2-／MB2+ 沒問題。
- ds2-007（Rev A）：canopen 第 11 章 DEV CAN ID 表明列「DEV Rev A：由參數 09-19 來設定」，且 Rev A 列沒有 SW2 欄；題目只問 Rev A，指向 gold。dev-ss「C 版以前」表不影響答案。
- ds2-033（AFS CN3 5.70mm）：PDF p7 圖面確認 W 開頭的表（pin 2 NC）配 4.20mm、Earth 開頭的表配 5.70mm。
- ds2-008／009：en 的 9.2.2.1／9.2.2.2 小標題在 corpus 內只是普通文字行，已對照 zh 同一段（p42-47）確認 1600h 的 30510108h 與 1A00h sub 04h 的 30461610h 屬 09-26 = 0，305B0108h（1600h 第 1 筆）與 30460A10h 屬 09-26 = 1。注意 305B0108h 也出現在 09-26 = 0 的 1603h（RPDO4），但題目指定 1600h，不受影響。
- 其他題的 gold／trap 引文、答案值、`expected` 的每個數字與編號都已回到 corpus 頁面逐項核對。decision 25 其他配對：ds2-004（dev-com，en 勝）、ds2-021／022（bvp-com，en 勝）、ds2-003／028／029（dev-um、m1-um，en 勝）、ds2-020（ev-ss，zh 勝）的 zh／en 答案值一致，不受影響。

**仍存疑**：

- **ds2-023**：並列後，答「馬達溫度過高」仍是正確答案，但評分時要接受答案同時提到英文規格書的不同印法。
- **ds2-030**：依規則以英文版為準，但中文版範圍 1500～6300 與英文版不同，沒有第三份文件可佐證。若工程端之後確認 05-10 實際上限是 63.00 V，要反過來改。
- **ds2-042**：trap_value（`Byte1 = Motor State M2`）是 gold 引文的子字串，區辨力弱；答案要的是手冊的「reserved for BVP」註記。
- **ds2-014、ds2-041** 的第二筆英文 gold（canopen-en p133、p137）是機器翻譯殘字（例：`Tomostlarge`），引文逐字符合 corpus，但可讀性差；主要 gold（cia402）正常。
- 引文用 `build_dev_sibling.py` 的兩種正規化檢查過，仍沒有用專案的 `eval/check_mvp_questions.py` 跑（不在可讀範圍）。
