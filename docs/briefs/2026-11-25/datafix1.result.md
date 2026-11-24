# Data-Fix-1 結果（2026-11-24 晚，Opus high）

依 `docs/data-audit-2026-11-24.md` 第 8 節順序 1–8，在清理（src）與 builder 層修資料，不改架構。前後數字都是同一支量測腳本 `eval/data_audit/datafix.py` 在 HEAD 2a38abf 快照（前）與本次工作樹（後）上跑出來的，原始數字在 `datafix1.counts.json`。

## 一、各缺陷前後

| 缺陷 | 量測（datafix.py） | 前 | 後 |
|---|---|---|---|
| DA-01 m1-um-en 清理 | 排版原文行 | 186 | 0 |
| | 被空白拆開的值（m1-um-en／dev-um-zh／m1-um-zh） | 42／1／1 | 0／0／0 |
| | m1-um-en 以 061Ch 為 key 的列（原被拆成 `0 61 Ch`） | 0 | 1 |
| DA-02 dev-com-en 中英同步 | 4061h／4A61h 未修正 | 2 | 0 |
| | 01-30 RAM 3D1Ch 未修正 | 1 | 0 |
| | 「錯誤! 找不到參照來源」 | 11 | 0 |
| DA-03 CiA 402 章標籤 | 標成系列清單的 CiA 402 chunk | 284 | 0 |
| | 標成系列清單的 CiA 402 Lookup 列 | 541 | 0 |
| DA-04 兩層表頭 | 子表頭列被當資料列 | 8 | 0 |
| | 子表頭下的列仍用上層表頭配欄名 | 7 | 0 |
| DA-05 跨頁殘片 | 同 key 跨頁殘片列 | 35 | 0 |
| DA-06 續頁文字寫成段落 | 段落行（bvp-com-en／bvp-com-zh／ev-com-en） | 1／4／3 | 0／0／0 |
| | bvp-com-en 09-27 同一筆含頭（Bit0~3）與尾（15= ASYNC 1000ms） | 0 | 1 |
| DA-07 重複欄名 | 欄名重複的列（模型看到的配對） | 21 | 0 |
| FT-1「欄名=值」 | 被迫省略配對行的 Lookup 列 | 34 | 0 |
| DA-08 ev-ss-en p20 | 「Horizontal Installation」移到 p20 數值表前（chunk s047:c000 已確認） | 錯位 | 正確 |
| DA-08 m1-um-en p16–17 | 排版原文裡脫離標籤的值（隨 DA-01 重清移回表格或標題下文字行） | 含在 186 行內 | 0 |
| DA-09 表格註解行 | 有註解行的表格 49 個，列內缺註解 | 39 | 0 |
| DA-10 [判讀] | 模型看到裸 [判讀] 的 chunk 區塊 | 31 | 0 |
| | m1-um-en p7「83.0」掛在推測名稱下 | 1 | 0 |
| DA-12 lc1-com p32 | 「請參考 6.3／6.4」 | 2 | 0 |
| DA-13 BVP 4061h | bvp-com-zh／en 未修正 | 3 | 0 |
| 同型誤印 | ev-com-en 4061h、ev-um 3F0Fhh | 1、1 | 0、0 |
| DA-18（⚪，可由另一語言補） | dev-com-en p24「05-05 ~」、m1-um-zh p11「06-23 〜」 | 2 | 0 |
| DA-21 DEV 06-16 預設 | 四列沒有 [手冊不一致] | 5 | 0 |
| 不修 | canopen-en `unsigne16`（PDF 原印 32 處） | 32 | 32 |

「前」欄的 DA-04 第二列與 DA-09 用的是修正後的量法：量測腳本原本把 `Lower` 這個值當欄名期待，並把其他表格中內容相同的列算進來；修正後重跑 HEAD 得 7 與 39（原報告為 8 與 42）。

### 稽核腳本（tables.py、context.py）的數字為什麼沒有歸零

| 腳本 | 量測 | 前 | 後 |
|---|---|---|---|
| tables.py | 所在表格有 SUBHEAD／H_DUP／H_EMPTY 的 lookup 列 | 162／21／17 | 152／17／11 |
| context.py | lookup 空欄名／重複欄名（量 `header`） | 17／21 | 11／17 |
| context.py | 「適用」標籤為待確認的 lookup 列／chunk | 178／17 | 715／301 |

- 這兩支腳本量的是 src 表格印出的表頭（`header`）：只要表格印有第二表頭列、重複或空白欄名，表內每一列都算。本次刻意讓 `header` 保持原印，模型配對改用 `names`，所以這些數字只會隨合併、刪除子表頭列而略降，不會歸零。
- 逐項核對模型端：tables.py 標成 SUBHEAD 的 57 個列中，54 個已不是記錄；剩 3 個是腳本誤判的真資料列（canopen-en p36 `300Ah | VAR | W`、ev-com-en p15 兩個 `Reserved | NA | NA`）。七份手冊的 1400h 位元表逐列渲染：bvp-com-en、dev-com-en、dev-com-zh、lc1-com 下位列印「Bit 7=NET-X7」；ev-com-en、ev-um 原本就是 8 位元表頭（Bit 7…Bit 0），配對正確；bvp-com-zh 是單列攤平寫法，Bit 名稱寫在格內。模型看到的重複欄名為 0（datafix.py）；空欄名的格不進「欄名=值」行，值仍在列文字裡。
- 「待確認」標籤增加 537 列與 284 個 chunk，正是 DA-03 改標的 CiA 402 章節（541 列減掉合併的 4 列）。

## 二、做了什麼

1. **DA-02**：dev-com-en p16 4061h→4601h、p17 4A61h→4A01h、p22 01-30 RAM 3D1Ch→3D1Dh（01-29 不動），依中文版與同份 p46 監視表、RAM＝EEP＋3C00h；11 處 Word 交互參照失效字串改為同份 0003h／0013h 列的「A1 -Protect and alarm code」。`verify.py` 新增 **C14**（`--pairs`，全手冊跑時自動帶）：(a) 中英同參數 key 位址互不包含且無 [中英版不一致]；(b) 一邊以 [原印 X] 修了位址、另一語言同 key 仍印 X；(c) 中英、使用手冊對通訊手冊同 key 的純數字預設不同且無註記。現在 PASS；在 HEAD 會抓到 dev-com-en 4061h、01-30 與 06-16。
2. **DA-01**：m1-um-en 由 Opus agent 逐頁重清（刪排版原文、接回拆開的值、補回原文才有的接頭規格與 CN2／CN3、p7 83.0 改為空標籤）。`verify.py` 新增 **C13**：表格內被空白拆開的值、2 段以上 4 格空白的排版原文行、頁首介於兩表之間的續格段落。m1-um-en verify PASS（waiver 12）；key 數量沒有減少，只多 061Ch。
3. **DA-05／DA-06（lookup）**：`lookup_v3.merge()` 把跨頁的同一列合併成一筆（`pages`、`merged`、各頁原印 `parts`）：carry 列（續頁表格第一列 key 空白）、清理時重寫 key 的殘片，以及「其他格都照抄、只有說明欄不同」的續頁列（後者排除 Sub-Index 等不同的列）。共 51 筆合併。
4. **DA-04／DA-07**：子表頭列（Bit 7…Bit 0、上位／下位）不再成為記錄，其下各列的 `names` 取子表頭的 Bit 名稱；重複欄名編號（Data (1)…Data (8)）。`header` 保留原印，模型的「欄名=值」用 `names`。`mvp4.no_pairs()` 只留仍無法解析的列（現為 0）。
5. **DA-06／DA-08（src）**：bvp-com-en p28 重複段落刪除（p28 表已有該列）；bvp-com-zh p23、ev-com-en p15 的續格文字移入表格續列；ev-com-en p23 孤立「Register (hex)」刪除；ev-ss-en「Horizontal Installation」移到 p20 數值表前。
6. **DA-03**：registry `canopen.unconfirmed_chapters`（CiA 402：16.2、16.3、17）；`scope.label` 對這些章節的 chunk 與 Lookup 列回傳「CANopen 手冊 CiA 402 章（適用系列待確認）」，不再列系列。`passage_scope` 不變。
7. **手冊錯誤**：見第三節清單；DA-21 在四份 DEV 手冊 06-16 預設值格加同一則 [手冊不一致：…待工程部確認]，兩個值都保留、不選。
8. **DA-09／DA-10**：表格下方的註解行（*、※、註、NOTE、單位）記到該表每一列的 `notes`，`mvp4.passage` 把它接在列後面給模型；[判讀] 留在 chunk 文字（檢索用，Fact-4 刻意加的），模型看到的是「[推測名稱，非手冊印字]」，`mvp4.check` 把它對回 [判讀] 再比對引文。

另：dev-um-zh p23、m1-um-zh p20 的「8 5」接回 85（文字層字距，無註記）。

## 三、手冊修正清單 `docs/manual-fixes-2026-11-24.json`（19 筆，DF1-1～DF1-19）

dev-com-en 4061h、4A61h、3D1Ch、交互參照 ×2 頁、05-05 ~ 05-06 三格；m1-um-zh 06-23 ~ 06-28 三格；bvp-com-zh 4061h；bvp-com-en p15、p46 4061h；ev-com-en 4061h；lc1-com 6.3／6.4、p14「加速」→「減速」；ev-um 3F0Fhh。每筆都有 [原印 …] 註記與依據。`check_manual_fixes.py` 預設讀全部 `docs/manual-fixes-*.json`：73 筆、83 則註記全部對上，PASS。修正造成的 C3／C4／C9 差異逐條加 waiver，理由指向清單編號。

**不修的**：canopen-en `unsigne16`（32 處，型別名拼錯，讀者不會誤解，修了只增加註記雜訊）。dev-um-zh p20「生效｜生效」：PDF 該頁本來就印兩個「生效」，改由 DA-07 編號處理，src 不動。

## 四、驗證

- `verify.py` 全部：29 份手冊 PASS；C14 PASS；「build＋ingest」段 14 則 C6 重複內容警告與 HEAD 完全相同（既有）。
- C13／C14 植入錯誤測試（`test_verify_v3.py`）、Data-Fix-1 行為測試（`test_answer1.py`：合併列、編號欄名、註解行、推測名稱標記、CiA 402 標籤）通過。
- CPU 套件（test_mvp4、test_reason1、test_flow、test_answer1、demo/test_demo、test_truth_check、eval/flow1/test_job、test_verify_v3、test_graph1、test_graph_r、test_graph_r2）：477 passed，唯一失敗為既有的 `test_ask_dev_pass_question_matches_run12`。`test_lookup.py` 測的是舊版 `lookup.py`（Lookup-1），HEAD 快照同樣 25 個失敗，與本次無關。
- 預期變更：`test_ft1_no_column_pairs_under_a_two_row_header` 改為 `test_ft1_column_pairs_under_a_two_row_header`（L00010 已不是記錄，L00011 印 Bit 7=NET-X7）。
- 開發答案鍵檢查：overlap、proto、neg、sel、table 全部 OK；mvp3_dev 150 列 0 問題；lookup --eval 仍 13/18，mvp3-186 漏列 2→1。dn-015 的 m1-um-en 引文同步為清理後文字（`1 024`→`1024`，值不變）。
- 第 7 節「模型看到什麼」（context.py，32 題）：金頁 24/32、答案出現 15/21、金句 13，與前相同；差異是 CiA 402 標籤、推測名稱標記、交互參照字串、4601h 註記，以及 BM25 代理排序因 chunk 變動換了少數段落（dt-007、dt-016、dt-023、mvp3-069、mvp3-098）。
- tokens.py（PDF 數值雙向）：新增的「PDF 有、md 沒有」只有兩類——本次修正的原印值（保留在 [原印] 註記）與拆開數值的碎片（`8`、`5535`、`188` 等，接回後以完整值出現）；沒有真正遺失的值。
- 衍生索引：spec_v3 303 筆、`--test` ok；graph1 2380 不變；graph_r 2374→2369（少 3D1Ch 一條、m1-um-en 續頁片段上重複的位址邊 6 條，同一對應在前一頁仍在；多 3D1Dh、061Ch）；graph_r2 817 不變，0 掉落。

## 五、變動的產物與重新編碼

| 產物 | 前 → 後 | 說明 |
|---|---|---|
| `index_mvp3/chunks.jsonl`、`blocks.jsonl`、`report.json` | 1874 → 1853 chunk | 刪 44（m1-um-en 42、ev-com-en 2）、新增 23（m1-um-en）、文字改變 61；共 128 個 id，清單在 `datafix1.counts.json` |
| `index/lookup_v3.jsonl` | 5281 → 5225 | 56 個 id 消失（子表頭 8、合併掉的殘片 48）；ev-um p20 `3F0Fh` 修正後成為新記錄、m1-um-en 多 061Ch，其後 563 個 id 指向不同列（graph_r／graph_r2 建置時重新解析，程式沒有寫死真實 id） |
| `index/spec_v3.jsonl` | 303 → 303 | 重建 |
| `index/graph1.jsonl`、`graph_r.jsonl`、`graph_r2.jsonl` | 2380／2374／817 → 2380／2369／817 | 重建 |
| `corpus_v3/*.md` 與 sidecar | 12 份 | build.py 重建 |

**需要在 GPU 主機重新編碼**：chunk 文字有變（m1-um-en 重清與 src 修正），`index_mvp3/embeddings`（bge-m3、m3-colbert、m3-sparse）與 rerank 快取都要對 1853 個 chunk 重編；只改 lookup 或渲染的修正（DA-03、04、05、07、09、10 標記）沒有動 chunk 文字。上主機前要同步 `index/lookup_v3.jsonl`、`spec_v3`、三個 graph 檔與新的 chunks。563 個 lookup id 改指不同列，所以任何以 chunk id 或 L id 為 key 的快取（GPU rerank 分數快取、`eval/batch1/rr_cache.json` 之類）都要跟 chunk 一起作廢重建。

**需要 reviewer**：`lookup_v3`、`mvp4`、`scope`、`graph_r`、`verify.py` 有程式變更，依 `rag/CLAUDE.md` 要 `rag-reviewer` 審核並存 `reviews/2026-11-25-DataFix1.md`，再交操作員。

## 六、留待後續

- 需工程部：CiA 402 適用系列（DA-03）、DEV 06-16 預設（DA-21）、M0X／OMSX／OMX 成員（DA-11）。
- ⚪ 未做：DA-15 章節重複編號、DA-16 表內重複表頭、DA-17 bvp-com-zh「範圍」空欄、DA-19 截圖 UI 文字、DA-20；DA-14 registry 別名。
- m1-um-en 只有一段空白的排版行（如 `2.4.1.       CN1 …`）依「不重排」保留。
- m1-um-en p17 OP mode 4–7 的加速／減速／轉矩格帶著 p16 的「is accessed through the RAM temporary storage…」：PDF 上這是跨頁延續的同一個合併格（p16 印文字，p17 框線延續、無文字），依 R6a 合併格複製到每列的規則保留，未改。
- 只在 `eval/graph1/r_audit*_sample.jsonl`（歷史抽樣）仍有舊拆字引文，不參與建置。

## 工具

- `eval/data_audit/datafix.py`：本表量測。
- `eval/data_audit/sync_parts_quotes.py`：src 清理後同步 `eval/graph1/parts_r2` 引文（只換空白差異，或同頁同 key 唯一列、數字相同且 97 % 相同者；本次 18＋4 條，0 條留下）。

## 七、審核後修正（rag-reviewer 2026-11-25 有條件通過，`reviews/2026-11-25-DataFix1.md`）

**🟡 Lower 列上方仍印 Bit 15…Bit 8**：lookup 記錄多一個 `subhead`（子表頭列的手冊原印），`mvp4.passage` 依「上層表頭 → 子表頭 → 資料列」三列印出，三列都是原印文字，引文比對不受影響；`header` 仍為原印。共 7 列帶子表頭：L00011、L03636、L03638、L03932、L03934、L04903、L04905。例（L00011）：

```
| Register (hex) |  | Bit 15 | … | Bit 8 |
| 1400h | Lower | Bit 7 | Bit 6 | … | Bit 0 |
| 1400h | Lower | NET-X7 | NET-X6 | … | NET-X0 |
```

測試 `test_ft1_column_pairs_under_a_two_row_header` 加上：L00011 第二行是 Bit 7…Bit 0 子表頭、第三行是 Lower 資料列；所有帶 `subhead` 的列第二行都是自己的子表頭；Lower 列的引文仍找得到。

**C7（`mvp4.check` 逐句重放，HEAD 版 `eval/facttable1/replay.py` 複本，三場 gpu1／s3b／dev2）**：工作區的 replay.py 是暫停中的未提交版本，執行會 KeyError，所以改用 HEAD 版副本（只補「段落已不存在」分支缺的欄位）。

| | 前（HEAD 快照） | 後 |
|---|---|---|
| 留下的句子被 check 找回 | 521／521 | 479／521 |
| 段落標題行數字與 FT-1 前相同 | 336／336 | 308／308 |
| 段落文字順序相同 | 336／336 | 287／308 |

- 沒找回的 42 句全部是 id 變動，不是 check 行為改變：40 句引用的 chunk id 已不存在（m1-um-en 重切，ev-com-en s016:c001、s025:c002 因續格文字移回表格而重切）；2 句（g5d-005）引用的 `L04686` 因 ev-um p20 修正後新增 `3F0Fh` 記錄，同一列現在是 `L04687`，換回後兩句都對到 ev-um p25。段落還在的句子，結果與前完全相同。
- 段落文字有 21 題不同，是 CiA 402 標籤、註解行、子表頭行與 chunk 文字變動，屬預期。
- 這些舊 GPU 回答在 GPU 重編、重跑後才能完整重放。

**DA-08 ev-ss-en PDF 目視**（pdftoppm p19、p20）：PDF p19 頁底印「• Horizontal Installation」，水平安裝圖在 p20 上半；md 的 9 個數值（176.50、167.20 ±0.30、145.70、(2.00)、49.30 ±0.30、102.80、(28.90)、Ø6.00、45.50）都是 p20 圖上的尺寸標註，PDF 沒有印尺寸名稱，所以第一欄空白是忠實的。條列仍在 `<!-- page 20 -->` 之前（頁碼正確），現在直接接著 p20 數值表。

**PM 決定**：DF1-18 lc1-com p14「加速」→「減速」維持修正。

重建後：lookup 5225、graph_r 2369、graph_r2 817（0 掉落）；CPU 套件 477 過，只剩既有 run12；chunk 文字沒有變（變動 id 仍是 128 個）。

## 八、DA-14～DA-20（PM：builder 層且安全才做；chunk 文字不動）

| 項目 | 處理 | 層級 |
|---|---|---|
| DA-14 registry 別名 | 新增印出的別名並附來源頁：`DEVC`（dev-um-zh／en p3）→ DEV；`AFSDR-A500R`、`AFSDR-C500R`（afs-ss-en p15 改版紀錄，rev 3.0 已移除的子型號）→ AFS。dev、bvp、afs 加 `alias_sources`。BVP-F130CP、BVP-F190CP、BVPC-F130CE 在 corpus_v3 找不到，標為 legacy 但**保留在 aliases**：拿掉會讓用舊型號問的問題路由不到 BVP，待工程部確認。效果：打「DEVC」現在會路由到 DEV（之前 DEV 以字邊界比對，對不到）；AFSDR-* 原本就會經由「AFSDR」路由。別名只在執行時給 BM25 與路由用，不進 embeddings。 | registry |
| DA-15 章節標題重複編號 | 模型看到的段落標題行把重複的編號只顯示一次（`8.1.3 8.1.3 X` → `8.1.3 X`；`4.2 4.2 1. SDO Download` → `4.2 1. SDO Download`，手冊自己印的子編號保留）：269 個不同標題、529 個 chunk 的標題行，去重後沒有殘留。chunk 文字與標題資料不變。 | 呈現 |
| DA-16 表內重複表頭 | 審計列的 9 處中，8 處是跨頁後重印表頭、帶分隔線的新表格（清理規則 R6f，忠實於 PDF 重印），不是錯誤；真正在同一表中間重複的只有 ev-um p40（`ID (從站位址)｜FC｜Data｜CRC`），模型看到的段落不再顯示第二次（1 個 chunk）。 | 呈現 |
| DA-17 bvp-com-zh 虛構「範圍」空欄 | 未做：要改 src 表格，p20–p24 的 chunk 文字會變，擴大重編清單。該欄全空，「欄名=值」行本來就略過空值。 | — |
| DA-19 截圖 UI 文字 | 未做：要改 canopen／cia402 圖塊，46 頁的 chunk 文字會變。 | — |
| DA-20 其他 | 交互參照已在 DF1-4／5 修；`unsigne16` 不修。未做：dev-com-zh p1 孤立字元「ˊ」（改 chunk 文字）、canopen-en 版本字串（來源未驗證）、AFS 紅字變更標記（需看圖）、spec_v3 的 `product: "DEV"` 大小寫（`spec_v3.py` 依指示不碰）、根目錄舊 `product_registry.json` 仍被 `replies.py`、`answer_check.py` 讀取（程式改動，不屬資料層）。 | — |

驗證：新增測試 `test_datafix1_shown_section_and_repeated_header`、`test_datafix1_printed_alias_routes`；CPU 套件 479 過，只剩既有 run12；ctx 32 題金頁 24、答案 15、金句 13 不變。

**GPU 重編清單定案**：chunk 文字變動 128 個 id（刪 44、新增 23、文字改變 61，清單在 `datafix1.counts.json`），審核修正與 DA-14～16 都沒有再改 chunk 文字。

## 九、DA-17、DA-19、DA-20、AFS 紅字（PM 2026-11-25：GPU 重編本來就全部重算，改 chunk 文字不增加成本，要資料完整）

| 項目 | 處理 | 依據 |
|---|---|---|
| DA-17 bvp-com-zh 虛構「範圍」欄 | p20–p24 共 5 張表、52 列刪掉「範圍」欄（9 欄 → 8 欄，含之前加的 p23 接續列）。其中 3 格有值（02-01 `100 ~ 10,000`、02-02 `60 ~ 10,000`＋中英版註記、02-18 `500 ~ 1000`），PDF 印在描述欄內，移回「描述」。p19 的表 PDF 確實有「範圍」欄，不動。 | `pdftotext -layout` p19–p24 表頭：p19 有「範圍」，p20–p24 為「ID 號 名稱 寄存器 EEP RAM 描述 預設 生效 模式」 |
| DA-17 連帶效果 | 01-14 跨頁接續列（p21「0: 馬達停止／1: 維持最低速」）原本因 p20 是 8 欄、p21 是 9 欄，表頭不同而沒併入；現在併進 L00411（頁 20、21）。lookup 5225 → 5224 筆，只少這一筆，其餘相同。 | 用 HEAD worktree 重算 `lookup_v3.build()` 比對 |
| DA-19 截圖 UI 文字 | canopen-en 23 個圖塊（p19、p146–p166）1080 → 387 行；canopen-zh 23 個圖塊（p21、p150–p170）1091 → 388 行。刪掉選單、工具列、快捷鍵、狀態列、視窗標題、一般樹節點、重複的 I/O 樹。保留步驟提到的路徑與被點的選項（`Load PDOs from EDS file...`、`Change Link...`）、設定值（Cycle Time 2.000、Scaling Factor 0.00005、`max. SDO Timeout (ms): 2000`）、PDO 對應、SDO／COB-ID 表、裝置名（`Box 1 (01-OMS1C-N010RE)`、EL6751、EK1100）、EDS 檔名、診斷對話框。只刪整行，不新增文字，圖塊外不動。cia402 的 20 個圖塊都是狀態機、方塊圖、波形，沒有軟體截圖，審計的「cia402 5 頁」對不上，不改。 | 逐頁 `pdftoppm` 渲染看圖（中英版各看自己的頁），只動 src 與 C11 waiver；canopen 三份 lookup key 前後相同（280 個） |
| DA-19 waiver | C11 只比數字，刪掉帶數字的 UI 行後，第二次讀圖多出那些數字，所以新增 en 14 條、zh 17 條，更新 en 6 條、zh 3 條；`match` 用完整訊息，reason 列出刪掉的行。日後重產這些圖的 `read2.json` 時，這些 waiver 會變成 unused，可以刪掉。 | verify PASS，無新的 unused waiver |
| DA-20 孤立字元 | 全語料掃描「整行只有 1–2 個非字母數字符號」：dev-com-zh p1 的 `ˊ`（U+02CA，PDF 文字層有，不屬任何字詞）刪除，加一條 C3 waiver；ev-um p2 四行 `!` 是警示三角形圖示殘留（渲染 p2 確認，WARNING／CAUTION 文字已在表格與標題中）刪除。圖塊內的 `+`／`-`／`/` 是接線或波形圖上的極性符號，保留；omx-mit 的 `}` 是程式碼括號，保留。 | 渲染 ev-um p2 |
| AFS 紅字 | 渲染 afs-ss-en p1 確認 U500RA 的 `9.6 A`、`4.5 A` 是紅字；pdfplumber 掃整份，只有這兩格是紅字。這是 Rev 3.0（20251101，p15 改版紀錄：Added sub-models AFSD-U500RA…）新增型號的變更標記，數值與 p3 規格表（Peak 9.6、Rated Continuous 4.5）一致。**不加註記**：現有註記前綴（待確認、手冊不一致…）都會讓模型對正確數值打折扣，而「新增於 Rev 3.0」p15 已經印出且已被索引。 | 渲染 p1＋顏色掃描 |
| registry 行號 | DA-19 讓 built `canopen-en.md` 行號前移，`oms1.answer1_sources.OMS1C` 從 `:2295` 改成 `:2283`（同一行 1008h `"01-OMS1C-N010RE"`），其他來源行號都還對。 | `test_every_added_alias_is_printed_where_the_registry_says` |

驗證：
- `verify.py` 全部文件 PASS；C14 PASS；`check_manual_fixes.py` 73 筆、83 註記 PASS。
- 重建：build.py、ingest（1874 → 1834 chunk）、lookup 5224、spec、graph1 2380、graph_r 2369、graph_r2 817（0 丟）；parts 引文同步 0 筆需要改。
- CPU 套件 478 過，只剩既有 run12。
- 答案鍵檢查全部 OK，`gold_mvp.txt` 與上一輪完全相同。
- ctx 32 題：金頁 24、答案 15、金句 13，不變。
- datafix：已修類別仍為 0；只有 canopen chunk 數減少（CiA 402 章 284 → 267）與 lookup 少 1 列（01-14 合併）。

**GPU 重編清單（最終）**：相對 Data-Fix-1 前（1874 個 chunk），變動 253 個 id：刪 78、新增 38、文字改變 137，清單在 `datafix1.counts.json`。其中 91 個（dev-com-zh 68、m1-um-en 22、ev-com-en 1）的文字之前就存在，只是 section 編號前移、id 改號（dev-com-zh 是因為 p1 只含 `ˊ` 的段落被刪）；真正的新文字 84 段。以 chunk id 或 L id 為鍵的快取都要作廢。

留待後續：
- spec_v3 `product: "DEV"` 大小寫，以及根目錄舊 `product_registry.json`（replies.py／answer_check.py 使用）：都是程式，不是資料，依 PM 指示不做。
- canopen-en p167-f1／canopen-zh p171-f1 示波器截圖（zh 標 `kind=waveform`）仍有示波器選單標籤，依規則沒動。
- `CONFIRM.md` 有 28 列 `[來源遮擋…]` 所對應的 UI 文字已被 DA-19 刪除，這些列已失去對象，沒改；清單見 DA-19 工作暫存。
