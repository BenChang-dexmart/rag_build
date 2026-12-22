# 診斷 B：表格在語料、索引與 LLM 證據中的格式（PLAN 九.18 (b)）— 2026-12-17

唯讀診斷，作者 claude_2 診斷 agent。沒有讀 `/data/*-sealed/`；Gate-3／G4 封存題只用判定報告裡已寫明的段落編號。
結果類別：全部是**離線／CPU** 的檔案統計與程式閱讀，沒有跑模型或 GPU。

## 0. 稽核對象與路徑差異（要先說）

- 任務寫的 `index/blocks.jsonl`、`index/chunks.jsonl`、`index/cleaned/`（rag 主目錄）是 **10-22 的舊語料**：5 份文件（canopen、mit、pji106、pji57、pji78），311 chunk。現行系統不用它。
- 主目錄 `index_mvp3/` 是 11-24 的版本（chunks sha256 `72389781…`），也**已過期**。
- 本報告稽核的是 cand3 現行版：`/data/tmp/dx/cand3`（HEAD 4fd4f2f），`index_mvp3/chunks.jsonl`（1842 chunk，sha256 `3c1f3c6e…`，12-16 10:45 建置，與 TASKS「1842 段」相符），`index_mvp3/blocks.jsonl`（4726 block），`index/lookup_v3.jsonl`（5211 筆，其中 5156 筆表格列），語料 `corpus_v3/src/*.md`（28 份手冊）。

## 1. 表格的實際格式

共同格式（全部實際檢查過）：
- 語料 `corpus_v3/src/<doc>.md` 用 `<!-- page N -->` 分頁。表格是 **GitHub markdown pipe 表**，格內換行用 `<br>`。
- `ingest.py` 把表格切成 `kind: "table"` 的 block（1649 個），再組成約 3000 字以內的 chunk。長表切成多個 chunk 時，每個續段都**重複表頭列**，但**不帶章節標題行**：351 個表格 chunk 的文字不是從 `#` 開始。
- chunk 的 metadata 有 `doc_id`、`pages`、`section_title`、`section_path`、`product_id`（只到手冊家族，例如 `canopen`）。**沒有列層級的系列、適用性或條件欄位**。
- 系列與條件只放在三個地方：(a) 手冊本身（例如 dev-com 只屬於 DEV）；(b) 章節標題（canopen「13 BVP OD」、「…09-26 … = 1」、「(D 版以後)」）；(c) 格內的自由文字（「Reserved for BVP.」「M1 only.」「Only effective when parameter 01-12 is …」）。
- 合併格的處理**不一致**：
  - canopen 的 Index／Description 欄大多已逐列展開。
  - 其他表格有 377 列首格空白，沒有往下填；bvp-com-zh 一份就有 93 列。
  - 同一張表內也不一致：canopen-en p66 的 `1601h` 只有 sub 00h、01h 兩列的 Description 帶「Reserved for BVP.」，02h 以後只在 Remark 欄有（見下面例 2）。
- 跨頁表：語料裡跨頁處的表頭照印第二次。chunk 會跨頁（pages `[71,72]`）。給模型看時，`mvp4.shown_text` 只在顯示層刪掉重複的表頭（DA-16）。資料第 2 輪的 `build.py` 併回 23 列跨頁斷列。
- 註記：`[中英版不一致：…]`、`[手冊不一致：…]`、`[手冊疑似錯誤：…]`、`[判讀]` 直接寫在格子文字裡（不是獨立欄位）。

代表例（cand3 `index_mvp3/chunks.jsonl` 原文，已截短）：

例 1　canopen-zh p72，`canopen-zh:CANopen-rev8-20260115:s063:c000`（pages 71–72）：
```
## 13.2.2.2 The PDO Mapping list when parameter 09-26 CANOpen PDO Mapping = 1
| Index | Description | Sub-Index | Read or Write | Data Type | Example Value | Remark |
| 1600h | RPDO1 Mapping | 01h | Read/Write | unsigned32 | 305B0108h | Index = 305Bh, Sub-Index = 01h, Size = 8Bits, M1: MultiDrive-Lite CMD |
| 1601h | RPDO2 Mapping<br>Reserved for BVP. | 00h | Read/Write | unsigned8 | 00h | Reserved for BVP. Number of Entries. ... |
```

例 2　canopen-en p66（13.2.2.1，09-26 = 0），`corpus_v3/src/canopen-en.md` 第 2112–2115 行。Description 欄的「Reserved for BVP.」只展開到前兩列：
```
| 1601h | RPDO2 Mapping<br>Reserved for BVP. | 01h | ... | 30520108h | Reserved for BVP. Index = 3052h, ... M2: MultiDrive CMD |
| 1601h | RPDO2 Mapping | 02h | ... | 30520210h | Reserved for BVP. Index = 3052h, ... M2: MultiDrive Data1 |
```

例 3　canopen-en p69／70（13.2.2.2）。續段 `s061:c001`（p70）的文字從表頭列開始，沒有「= 1」條件。條件只在 `section_title` 裡。

例 4　dev-ss p4，G3f-155 引用的兩個 chunk。兩張表的表頭與 1、2、7、8 列完全相同，**唯一差別在標題的版本條件**：
```
s015:c000  ## SW2 通訊 ID 設定 (D 版以後)   |軸 1 ID|軸 2 ID|SW2-1|SW2-2|  |3|4|1|0|  |5|6|0|1|
s016:c000  ## SW2 通訊 ID 設定 (C 版以前)   |軸 1 ID|軸 2 ID|SW2-1|SW2-2|  |3|4|0|1|  |5|6|1|0|
```
（同頁 `s012:c000` 的 CN2／CN3 表把 M1、M2 兩軸放在不同欄：那裡選錯會是選錯欄，不是選錯列。）

例 5　bvp-com-en p22（G4 報告：G3f-079 引用 `bvp-com-en:22`）。條件和中英差異都寫在同一格的自由文字裡：
```
| 02-02 | Min speed | 0201h | 3E01h | Only effective when parameter 01-12 is 0,2,3,5 or 6.<br>...<br>Encoder model: 1 ~ 10,000 r/min<br>Hall model: 60 ~ 10,000 r/min[中英版不一致：zh p21 = 60 ~ 10,000 r/min；en p21 = ...] | 85 | C | S/D |
```

例 6　dev-com-zh p12（3.3.1 Dynamic data）。這張表把條件做成一個欄位（`09-17 / 設定`），同一個寄存器依設定值分成兩列：
```
| 寄存器 (hex) | ID | 09-17 / 設定 | 名稱 | 內容 | 範圍 |
| 0001h | 02 | 0 to 2 | 保留 | - | - |
| 0001h | 02 | 3 | M1 指令轉速 | 設定的軸 1 目標轉速 | 0 ~ 65535 r/min |
```

小結（事實）：條件出現在三種位置：欄位（例 6）、格內自由文字（例 1、2、5）、只在標題（例 3、4）。後兩種，單看「一列」無法判斷它適用於哪個系列或條件。

## 2. 統計（cand3 index_mvp3，CPU 正則統計，是近似值）

| 項目 | 數字 | 說明 |
|---|---|---|
| 表格 chunk | 1184／1842＝**64.3 %** | chunk 的 block_lineage 含 table |
| 表格 block | 1649／4726 | 表格資料列約 12,286（資料第 2 輪審核的母體數） |
| 續段表格 chunk（文字不含章節標題） | 351 | 條件只能從 `section_title` 看到 |
| 標題帶條件字樣的表格 chunk（= 值、以前／以後、when、時、SINK／SOURCE、mode） | 184 | 正則，上限值 |
| 同一份手冊內表頭完全相同、但在不同章節的表 | 162 組、共 621 張表 | 上限值，含正常的分組表。這些表要靠標題才能區分 |
| 格內**系列**適用註記（Reserved for BVP、僅適用 X、不支援 X） | 100 列／18 表 | 全部在 canopen-zh／en |
| 格內**軸別**註記（M1 only、僅適用於 M1） | 52 列／8 表 | DEV 的 M1／M2 是**軸**，不是 M1 產品。若用名稱比對會誤判成系列，所以系列欄只能從 registry `product_chapters` 取 |
| 格內**參數條件**（Only effective when、僅在…時、設定為…時） | 108 列／41 表 | 以 bvp-com 為主 |
| 含「保留／Reserved／預留」的列 | 589 列／228 表 | 包括整列保留與格內保留 |
| 格內附註標記（中英版不一致等） | 252 列／178 表 | |
| 首格空白（合併格沒有往下填） | 377 列 | bvp-com-zh 93、oms2-ss 31、omj1e-ss 31 |
| 表內提到 ≥2 個系列名的表 | 36 | 已排除「M1 only」以外的誤判，是近似值 |
| 共用協定手冊（canopen-zh／en、cia402）的表格 | 460 | 一張表依所在章節屬於 DEV／M0X／BVP／OMSX 其中之一，或屬於通用章 |
| 參數號（NN-NN）出現在 ≥2 個產品家族 | **240／265** 個參數號 | lookup_v3 |
| 其中預設值可比對的 | 173 個；**不同產品預設值不同：109 個**（63 %） | 已去掉千分位逗號。例：02-01 在 afs=0、bvp=3000、dev=1000／3000、ev=0 |
| 同一產品內也有 2 個以上預設值的參數號 | 39 | 例：dev 02-01 有 1000 與 3000 |
| canopen-en 的 hex 索引出現在 ≥2 個章節 | 104／273 | |
| CANopen 兩本手冊的 (Index, Sub-Index) 配對重複次數 | 128 組，平均 **11.8 次**，最多 20 次 | 1600h/01h 在 zh＋en 共印 20 次 |

具體例（lookup_v3，canopen-en 一本）：`1601h` sub `01h` 有 10 列，分別在 p41、44（9 DEV）、p66、69（13 BVP，09-26=0／1）、p79、81（14 OMSX，09-26=0／1）、p92、94（16.1）、p97（16.2）、p99（16.3）。**10 列的鍵完全相同，值不同**；區分它們的系列與 09-26 條件**都不在列裡**。

## 3. 程式怎麼把表格交給 LLM（cand3 現行）

現行設定：`DEXRAG_ROWNUM`、`DEXRAG_ROWPRINT` 都預設關（`mvp4.py:1233`、`:1422`）。PLAN 九.17 規定 cand3 用關的設定。

1. **挑證據**（程式）：
   - 產品路由（gemma 或 rule）→ T48 檢索 top k（6 或 10 個 chunk）。
   - `widen()`：300 字以下的短 chunk 併入下一段。
   - `twins()`：補中英新版的對應頁。
   - `exact()`（PH-11 Lookup-2）：問題寫了識別碼（02-01、1601h）時，在最前面插入最多 3 筆 lookup_v3 列（`L…` passage）。
2. **組 prompt**（`mvp4.messages`／`block`）：每段一行頭，格式是 `[i] 手冊名 / 章節標題 (pages a-b)｜適用：<scope.label>`，接著是 chunk 原文的 markdown 表，重複表頭已刪。
   - Lookup 列另外多一行 `[適用：系列｜章]`、表頭列＋該列（必要時含子表頭與表下註記），再加 `欄名=值；…`。
   - `適用` 是**段落或章節層級**的標籤（scope.py 依 registry `product_chapters` 判定），不是列層級。
   - 衝突例：canopen 13.x 的段落頭寫「｜適用：BVP 系列」，同一段內的列卻寫「Reserved for BVP.」。
3. **誰挑列**：**LLM**。
   - `claims_system.txt` 規則 1：quote 須「one whole table row」。規則 3：條件不明時把各條件分開列。
   - 模型從 6–10 段、每段幾十列的平文字表中，自己找出符合問題條件的那一列，抄成 quote。
   - 程式 `check()` 只驗證 quote 真的在該段、數字都在 quote 裡，**不驗證是不是對的那一列**。
4. W1（ROWPRINT）：模型照樣挑列；程式依 quote 找到那一列，照原文印整列，並附系列與註記。C（ROWNUM）：每列加 `[R12]` 列號，模型回傳列號與首格。
   - C 的規則 9 寫「Pick the row whose own cells match the question's conditions」，但例 3、例 4 與 1601h/01h 的條件**不在列的格子裡**。
   - 兩種設計都沒有改變「由 LLM 在相似列中挑一列」這件事（PLAN 九.18 已指出）。

## 4. 以前做過的結構化嘗試

- **Lookup-1**（10-29，舊 `index/` 語料）：識別碼精確查表。舊語料用，已不再使用。
- **Lookup-2**（`lookup_v3.py` → `index/lookup_v3.jsonl`，MILESTONES 4285 行）：**現在仍在用**。
  - 每列有識別碼鍵的表格列存成一筆，欄位是 doc／product／page／section／header／row；合併格續列標 `cont`。
  - 透過 `exact()` 最多插 3 筆給 LLM。
  - **缺**：系列（product 只到 `canopen`）、標題條件（09-26=1、D 版以後）、格內排除（Reserved for X）、欄位角色（初始值與建議設定）。
  - 只認得識別碼，問題用文字描述的就查不到。`keys()` 會過度觸發：dev_list、dev_sibling、dev_table 各有題目觸發 198–204 筆（原因沒有逐題查；推論是範圍鍵或泛稱被展開）。
- **Fact-Table-1**（11-24／25，`eval/facttable1/`，TASKS 156–215 行）：
  - FT-1：段落頭加「適用」標籤，**已合併**。
  - FT-3a：同鍵跨系列比值、相同就不反問，**已合併**。
  - FT-3b：有系列章時排除通用章的同鍵列，**已合併**。
  - FT-2 v2：同型姊妹欄，**未合併**，因為會把正確的 dt-017 擋成不答。FT-4／FT-5 沒有開。
  - 這些都是**在平文字證據上加標籤或篩選**，沒有改成列紀錄。
- **Graph-1／Graph-2**（`index/graph1.jsonl`，2380 條邊：alarm→cause→check 等）：故障知識圖，服務推論題。
  - 事實路線用圖放在 `DEXRAG_GRAPH2_FACT` 後面，預設關（MILESTONES Graph-1 Result，reviews 2026-11-05）。
  - 理由是範圍：事實路線不用圖。封存題 24／30 走事實路線，所以圖的效果量不到。和表格列的選擇無關。
- **eval/fact2、fact3、fact4**：Fact-2／3／4 里程碑的工具，例如錯誤計數、核對規則稽核、尺寸圖補 `[判讀]` 標籤。是 prompt 與核對規則層的修正，**不是結構化資料**。
  - Fact-3 規定「引文不跨表格列」。Fact-4 的尺寸名稱標籤在資料第 2 輪被刪，第 3 輪改回（data-audit3）。

## 5. PLAN 9.12「100 列錯 6 列 → 重抽 ≤1 %」

- **有重抽**：
  - 第 2 輪：`reviews/2026-12-16-data-audit2.md` 獨立盲抽 50 列錯 2 列（4 %），都是合併格沒展開（ev-com-en p26、p34）。
  - 第 3 輪：`reviews/2026-12-16-data-audit3.md` 展開 98 列合併格，看圖 72 列 0 錯。審核盲抽 30 列錯 0、存疑 1（m1-ss p4 接線圖轉表沒帶 CN6）。Codex 自抽 50 列錯 1（dev-com-zh 05-12~05-14 跨頁重複列，之後 PM 決定修）。
  - TASKS 記為「盲抽 30 列 0 錯」。
- **結論**：已重抽，但**樣本量不足以宣稱 ≤1 %**。
  - 0／30 的 95 % 信賴上限約 10 %（三法則：3／n）。
  - 第 3 輪兩份抽樣合計 1／80，點估計 1.25 %。
  - 要在 0 錯的情況下宣稱 ≤1 %，約需 300 列。
- 另外，這些抽樣只檢查「列文字是否忠於 PDF」，**不檢查列的歸屬與條件能不能從列本身讀出來**。列抄得正確，也不等於模型能選對。

## 6. 實際錯誤：區分條件在哪裡

範圍：run3 新增的確認事實錯誤（`docs/reports/2026-12-17-run3-verdict.md` 第 30 行，回覆原文在 `gpu_job/run3/assembled/pairs.jsonl`），加上 Gate-3 判定表 G3f-011／023／028／155（只用報告寫的段落編號）。

| 題 | 錯在哪 | 區分條件的位置 |
|---|---|---|
| dc-022、ds3-017 | 問 02-03=2（或 1）、No.0；印出的列是「02-03=0｜No.=0~7」（ev-um p18） | **列內的格子**（欄位）：格式足夠，是模型在相似列中選錯 |
| G3f-011、023、028 | canopen BVP PDO Mapping 表，引對了列，但略過列內「Reserved for BVP」 | **列內自由文字**（Remark／Description），合併格只部分展開；段落頭又寫「適用：BVP」 |
| G3f-155 | dev-ss p4 D 版以後與 C 版以前兩張表的列對調 | **只在標題** |
| dt-003 | 問 03-01 出廠預設；印出 5.4.4 PFM 表的「建議設定=3000」（p20），正確是參數表初始值 3600（p19） | **表的身分與欄位角色**（建議值與初始值） |
| rq-037 | 問 DEV 09 組保留參數；印出 3.3.1 Dynamic data 表的保留列 | **表的身分**：鍵的種類不同（參數 ID 與監視 ID） |
| do-007 | 問 DEV 上電後的 NMT 狀態；印出 CANopen 通用章 p32，DEV 通訊手冊 09-30 預設 0 卻沒有用 | **不同手冊或章**：系列章優先於通用章 |
| ds3-002 | AFS SOURCE＋外部 24 V，R1 在 CN8 哪一腳；印出 pin 5，正確是 pin 6 | **表裡沒有**：R1 只在接線圖上 |
| G3f-079 | bvp-com-en:22 | 沒查：要 trace，屬封存題 |

**推論**：10 題裡，有 7 題的區分條件不在「列的格子」裡（只在標題 1、表身分或欄位角色 2、跨手冊 1、列內自由文字註記 3）；另 1 題在圖上；只有 2 題（dc-022、ds3-017）是條件明明在列裡，模型仍選錯。據此判斷，**資料格式是主要根因之一，但不是唯一根因**：
- 「表格存成平文字、條件放在標題或自由文字裡」讓 C 規則 9 的前提（看列內格子就能挑）在多數錯題上不成立。
- 就算格式改好，dc-022 這類「條件在欄位裡仍選錯」的錯誤，還是要靠程式依條件篩選，不能交給 LLM 挑。

## 7. 格式缺口與可能設計（不寫程式；覆蓋率都在 CPU 上算）

共用答案鍵（非封存、cand3 `eval/`）：dev_rowq 40、dev_list 30、dev_table 40、dev_default 40、dev_sibling 42、dev_sibling2 24、dev_cond 30、dev_overlap 30，共 **276 題**。其中 dev_rowq 與 dev_list 的 gold 有整列 quote 與 regex，其他組有 `answer_value`／`trap`／`distractor`。另外再加 run2／run3 存檔請求（`gpu_job/run2/out`、`gpu_job/run3`）的 chunk_ids，以及上表 6 個 run3 錯題。

已量的初值（CPU，`retrieve.Analyzer(DEFAULT).route` ＋ `lookup_v3.lookup`，2026-12-17 本診斷時跑）：
- 276 題中只有 **90 題（33 %）**的問題文字裡有識別碼。
- 其中 64 題能查到落在 gold 頁的 lookup 列。
- 候選列數中位數 2–10，最多 204。
- 也就是說，「只靠規則抽鍵＋查表」的下限約 64／276＝23 %；其餘題要由 LLM 把文字描述對應到鍵。

### 設計 A：入庫成帶欄位的列紀錄；LLM 只抽鍵與條件，程式查表

- 擴充 lookup_v3：每列加上
  - `series`（只從 registry `product_chapters` 與手冊家族取，不用名稱比對）；
  - `conditions`（從章節標題解析，例如 09-26=1、D 版以後、SOURCE＋外部 24 V、PFM）；
  - `excludes`（格內的 Reserved for X、M1 only 軸別）；
  - `column_role`（初始值、建議設定、範圍）；
  - 合併格一律往下填。
- LLM 只輸出 {產品, 鍵或參數名稱, 條件值, 要的欄位}；程式篩選。
  - 剩 1 列或多列同值 → 印該列並附頁碼。
  - 剩多個不同值 → 全部帶條件列出，或反問。
- **覆蓋率算法**：
  1. 276 題的 gold quote 對到 lookup 紀錄。對不到的記為「非表格或無紀錄」。
  2. 鍵分兩層：下限＝`lookup_v3.keys(question)` 規則抽得到；上限＝假設 LLM 抽鍵完全正確，直接用 gold 列的鍵。
  3. 用該題的路由產品＋紀錄的 series／conditions 篩選。條件值由題目文字的規則解析器取得；`dev_cond`、`dev_sibling2` 可以人工標一次條件，當上限。
  4. 「覆蓋」＝剩下的紀錄的目標欄全部含 `answer_value`；「錯」＝剩下的紀錄中有 `trap_value`／`distractor_value`。
  5. 分四格回報：覆蓋、多值未決、無鍵、無紀錄。另外單獨列 6 個 run3 錯題與 G3f-155 型（dev-ss p4）能不能被正確篩出。
- 要先量的前提：可以從標題自動解析出條件的表格比例（184 個標題帶條件字樣的 chunk 是上限）。

### 設計 B：表格題只回頁碼＋原表，不擷取單列

- 回覆是「第 N 頁〈表名〉」加上該表的原文或頁圖。LLM 只決定是哪一張表，不挑列。
- **覆蓋率算法**：
  - 照 `eval/c_rownum/coverage.py` 的寫法，重放 run2／run3 存檔請求。
  - 每題看 gold (doc, page) 是否在 `chunk_ids` 對應的段落中，以及 gold 列是否在那張表內；同時統計那張表的列數（客戶要自己看多少列）。
  - 再算 6 個 run3 錯題中，模型引用的表是不是 gold 表：dc-022、ds3-017 是同一張表 → B 可以救；dt-003、rq-037、do-007 是選錯表 → B 救不了。
- 要操作員決定：這種回覆算不算「已回答」（與 run3 verdict 第 40 行的保守模式相同）。

### 設計 C：入庫時依條件拆表，條件寫進每一列（列自帶脈絡）

- 不改「LLM 挑列」，但讓列本身完整：
  - 入庫時把標題條件與系列寫成每一列的前綴欄，例如 `[BVP｜09-26=1] | 1601h | 01h | 305C0108h | Reserved for BVP …`；
  - 合併格往下填；
  - 依路由產品在送給模型**之前**刪掉其他系列或被排除的列。
  - 這樣 C 規則 9 的前提才會成立。
- **覆蓋率算法**：
  - 對 276 題與 run2／run3 存檔段落做離線改寫重放。
  - 量兩個數字：(1) 篩選後，與 gold 同鍵不同值的競爭列還剩幾列（0 視為覆蓋）；(2) 篩選後 gold 列被誤刪的比例（召回損失，必須 0）。
  - 錯題逐題核對：G3f-011／023／028、G3f-155、do-007 的競爭列是否消失。
- **推論**：C 無法處理 dc-022 這種「條件在欄位裡仍選錯」，所以 C 的上限低於 A。

**推論（整體）**：A 從根本上消除「LLM 在相似列中挑列」；B 最保守、交付最快，但回答形式要操作員同意；C 改動最小，但前提最弱。三者都能用上面的算法在 CPU 上先算上限，再決定要交哪一個給 Codex（PLAN 九.18 的順序）。
