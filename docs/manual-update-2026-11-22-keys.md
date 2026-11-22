# 更新版手冊對答案鍵的影響清查（2026-11-22，只讀）

- 依據：`docs/manual-update-2026-11-22.md` 第 4 節「已改事實清單」（31 條，用腳本數過第 4 節的圍欄區塊）。
- 證據類別：**離線比對**。題組與答案鍵逐題讀過；新舊頁碼用 `pdftotext -layout` 對 `驅動器手冊/驅動器手冊/`（舊）與 `驅動器手冊2/驅動器手冊/`（新）的實際 PDF 查出。新值沒有經過工程部確認，「建議的新答案」只表示「新版 PDF 印的內容」。
- 本步驟沒有改任何檔案（除了這份報告）。沒有開封存題，沒有讀 `*-sealed/`、holdout、answers／judge／verdict／run 輸出。

## 1. 現行題組，以及怎麼判斷

| 題組 | 檔案 | 題數 | 最後 commit | 判斷依據 |
|---|---|---|---|---|
| dev150（Prod-1／Flow-1 開發題，corpus_v3） | `eval/mvp3_dev.jsonl` | 150 | 2026-11-02 | MILESTONES Prod-1 Pass「dev150 150／150」；Flow-1 第 3 條 sets 明列 `dev150 (eval/mvp3_dev.jsonl)`；MILESTONES MVP-3 說 `eval/mvp_dev.jsonl` 作廢，由此檔取代；`retrieve.py:46` 在 MVP 3 讀它；程式碼 11-10 還在引用 |
| Reason-1 dev（ai_dev） | `eval/reason1/ai_dev.jsonl` | 48 | 2026-11-04 | Flow-1 第 3 條 sets 列 `ai_dev 48` |
| Reason-1 dev（colleague 24 題） | `eval/reason1/sheet_dev.jsonl` | 24 | 2026-11-04 | Flow-1 item 3 選用（dev-only）。檔內只有問題和聊天機器人舊回答，沒有標準答案、沒有引用頁 |
| Graph-1 dev | `eval/graph1/dev_g3.jsonl`、`dev_g4.jsonl`、`dev_g5.jsonl` | 30／30／21 | 11-05／11-05／11-06 | Flow-1 第 3 條 sets 列 `dev_g3 30, dev_g4 30, dev_g5 21`；程式碼 11-10 還在引用 |
| Complete-1 開發題 | `eval/complete1/queries.json`（6 句）、`targets.json`（目標證據快照） | 6 句＝2 題 × 3 種問法 | 2026-11-11 | TASKS 操作員 11/9「已公開的 2 題只當開發題」；Flow-1 場次第 1 階段跑過 q1a～q2c |
| `/data/Dexmart/rag-flow1/eval/` | 同上檔案 | — | — | 是 `flow1` 分支的工作目錄。我列出其下全部 `.json`／`.jsonl`，每一個都在 `rag/eval/` 有同路徑檔案並 `cmp` 逐位元相同，沒有只存在於 rag-flow1 的 json；`diff -rq` 完整輸出的差異只有 `eval/flow1/` 的程式碼（controller／matrix／test_*／step2_*）、`SCENARIO_QBRIEF.md`、`mvp10_QBRIEF.md`，都不是題組。所以命中不重複計算 |

**不算現行**（仍然掃過，結果見第 5 節）：`eval/mvp_dev.jsonl`（MILESTONES 明寫 void；doc_id 是 corpus_v2 的 `dev`／`bvp`／`ev`／`elv`／`afs-enc`）、`eval/dev_v5.jsonl`、`eval/benchmark_v1_dev.jsonl`、`eval/benchmark_v2_dev.jsonl`、`eval/benchmark_v2_dev_en.jsonl`（doc_id 是舊的 `canopen`／`pji57`／`pji78`／`pji106`／`mit`，最後 commit 10-22～10-31，早於 corpus_v3 題庫）。`eval/graph1/{parts,parts_r2,audit,audit2,gaps}` 是圖譜抽取與稽核輸出，不是題組，不在範圍；我順手 grep 過舊值（`20 ~ 70`、`-20 ~ 45`、`Target slope`、`rtso`），0 筆。

## 2. 命中題目（依賴舊值）

清查方法：31 條事實每一條用關鍵字加舊值，對上面所有現行檔案（整筆 JSON，含問題、標準答案、引用 quote）做 grep，再逐筆讀命中的題；另外把所有引用到這 9 份有改動文件（lc1-ss、lc1-com、bvp-com-en、bvp-ss-en、bvp-ss-zh、canopen-zh、cia402、dev-ss、dev-com-zh）的題逐題讀過，確認標準答案或 quote 是否真的用到舊值。只有關鍵字相似的不算。

| 檔案 | 題號 | 事實（第 4 節哪一條） | 目前標準答案中的舊值原文 | 建議的新答案 | 新版頁碼 |
|---|---|---|---|---|---|
| `eval/reason1/ai_dev.jsonl` | rd-032 | dev-ss：電源電壓 F : 20~70VDC → 24~70VDC；寬電壓使用範圍 (20 ~ 70 VDC) → (24 ~ 70 VDC)；CTRL+ 控制電源輸入(20~70VDC) → (24~70VDC)（三條） | `expected` 沒有舊值；**`gold` 有三條 dev-ss quote 是舊值**：`- 寬電壓使用範圍 (20 ~ 70 VDC)`（p1）、`|③|電源電壓|F : 20~70VDC|`（p1）、`|15|CTRL+|控制電源輸入(20~70VDC)|-|`（p3） | 結論不變：「沒有。沒有列示電源範圍包含 10V 的型號……」（10V 低於 20、24、12 任一下限）。只要把三條 gold quote 換成新版原文：`- 寬電壓使用範圍 (24 ~ 70 VDC)`、`|③|電源電壓|F : 24~70VDC|`、`|15|CTRL+|控制電源輸入(24~70VDC)|-|`。同題另一條 `|動力電源|24VDC ~ 70VDC|`（p1）舊版就是 24，不用改 | dev-ss p1、p1、p3（頁碼不變，已用新版 PDF 查證） |

**命中題數：1 題，`eval/reason1/ai_dev.jsonl` 的 rd-032。其他檔案（`mvp3_dev`、`dev_g3`、`dev_g4`、`dev_g5`、`sheet_dev`、Complete-1 的 `queries.json`）0 題。**

rd-032 的 `gold` 還有兩條 `dev-um-zh` p3（`F ：20~70VDC`）與 `dev-um-en` p3（`F : 20~70VDC`），這兩份使用手冊這次沒有改版（manual-update 的 N18 也說兩份仍是 20），所以這兩條**不要改**；只改 dev-ss 那三條。

### 清單 31 條事實逐條掃描結果

- 在現行題組有命中的：dev-ss 電源電壓／寬電壓／CTRL+（3 條）→ rd-032。
- canopen-zh 與 cia402 的 rtso（2 條）：Complete-1 的 Q1（q1a、q1b、q1c：CANopen 6041h 狀態字 bit 0～6）用到這兩個位置，但不算命中，因為問題、期望答案、doc_id 與頁碼都沒有舊值。`targets.json` 是 `trace.py` 的 `inventory()` 依 chunk 內「(bit n)」說明行與 section 標題 6041h 重新篩出來的快照（`verify.py` 只驗 bits＝0～6 與筆數），不是人工維護的答案；快照裡的 chunk 文字還帶舊表列和 `[手冊不一致：…rtso 印在 bit 2]` 註記。語料用新版 PDF 重建後，這份快照要重跑 `trace.py` 重產（新版 cia402 p9、canopen-zh p108 表列 rtso 在 bit 0，註記會消失；canopen-en 沒改版，不變），不用改題。
- 現行題組 0 筆的：lc1-ss 的 工作溫度、J6 pin3／pin4、15mA→25mA、CN1 MB 煞車接線、小節編號 1.4.5～1.4.9、版次 1.3；lc1-com 與 bvp-com-en 的 04-04（0404h／4004h）；bvp-ss-en 數位輸入 External 24VDC；bvp-ss-zh XH2- pin 與 Release Date；canopen-zh Target slope (6087h)；cia402 頁首頁尾；dev-ss 工作溫度 -20 ~ 45；dev-com-zh 的 4A61h／411h／4A616h、04-0x 加減速時間 ID 與地址、數位轉矩限制 No.0～No.3（03-25～03-28）、狀態 3=EBRAKE／8／9=STO、「A1 -保護功能」、版次 1.4。
- 幾個容易誤判、已逐筆讀過後排除的：
  - mvp3-247（工作環境溫度）只用 bvp-ss-zh 與 ev-ss-zh，答案是 BVP -20 ~ 45、EV 0 ~ +40，不含 LC1／DEV。mvp3-095（DEV 環境溫度 0 ~ +40，來源 dev-um-en）本來就是新值。
  - mvp3-248（一般數位輸入外接電源 BVP 15 ~ 60VDC，來源 bvp-ss-zh p1）不是 bvp-ss-en 改的那一格（XH 差動輸入 External 15~30VDC 25mA）。mvp3-107（XH1+／XH1- 接 CN4 pin 7／5）也沒碰到被改的 XH2-。
  - ai_dev rd-034 用的是保存溫度（-20 ~ 70），沒改。rd-004、g3d-006 的 lc1-ss 保護功能表只是跨頁，內容沒改，頁碼也沒變。
  - g4d-007（LC1 Y0／Y1 對應 06-17／06-18）問的是參數，不是 J6 接線圖的 pin 3／pin 4，答案不變。
  - 帶 `conflict` 標籤的 mvp3-063、081、124、136 對應的是 CONFIRM 的其他項目（dev-um、dev-com-03、bvp-com-04、ev-ss-07），不是這次 30 列確認表裡改版的項目。
  - dev-com-zh 的 3.3.2 狀態碼（EBRAKE／STO）沒有任何現行題引用。

### 附帶發現（不是題組，但答案鍵的資料來源）

`eval/reason1/spec_parts/dev.jsonl` 與 `lc1.jsonl`（最後 commit 11-04）是選型題用的規格表來源（`reason.py` 經 `spec_v3.py`、`index/spec_v3.jsonl` 讀取），裡面有舊值，重建語料或規格表時一起處理：
- `dev.jsonl`：dev-ss p1 `F : 20~70VDC`、`寬電壓使用範圍 (20 ~ 70 VDC)`、p3 `控制電源輸入(20~70VDC)`，以及 `operating_temp`「-20 ~ 45 ℃」（新版 `0 ~ 40 ℃`）。
- `lc1.jsonl`：`operating_temp` 兩筆（p1「-20 ~ 40 ℃」、p5「0℃ ~ 40℃」，conditions 寫「下限不一致」）。新版 lc1-ss p1 為 `0 ~ 40 ℃`、3.1 節移到 p4 `0℃ ~ 40℃`，兩處一致，不一致註記要拿掉。
- 目前現行題組沒有題目用到 DEV 或 LC1 的工作溫度，所以不影響現行答案鍵；用到 supply_voltage 的只有 rd-032（結論不變）。

## 3. 引用頁碼會跑掉的題目

這三份文件重新分頁：lc1-com（36→35 頁）、dev-com-zh（46 頁不變、有段落跨頁移動）、lc1-ss（7 頁不變、p4–p6 重新分頁）。現行題組裡引用這三份文件的題共 29 題（`mvp3_dev` 13、`ai_dev` 4、`dev_g3` 3、`dev_g4` 4、`dev_g5` 5；去除一題多條 quote 後），**逐條 quote 在新版 PDF 的頁碼我都查了**。

查法：每條 gold／evidence quote 以表格儲存格和 `<br>` 切成片段（去掉空白與標點，≥5 字），在新、舊 PDF 每頁的 `pdftotext -layout` 文字裡找，取命中片段最多的頁。舊版查出的頁碼全部等於題組目前引用的頁碼（驗證了方法），新版查出的頁碼如下。

**重要：`manual-update-2026-11-22.md` 的「舊 pN ≈ 新 p(N−1)」對這些引用不成立。** 現行題組引用 lc1-com 的 8 題（共 9 條 quote）中，只有兩題頁碼動了；其餘 p2、p8、p18、p21 在新舊版是同一頁。不要對 lc1-com 的引用統一減 1，要逐題用下表。

需要改頁碼的只有兩題：

| 檔案 | 題號 | 文件 | 目前引用頁 | 新版頁碼 | 說明 |
|---|---|---|---|---|---|
| `eval/mvp3_dev.jsonl` | mvp3-181 | lc1-com | p5 | **p4** | 「2.3.1 讀取寄存器 (03h)……最多可讀取 32 個連續的寄存器」整段在新版移到 p4（舊版在 p5） |
| `eval/mvp3_dev.jsonl` | mvp3-186 | lc1-com | p11 | **p10–p11** | 狀態碼 6 WAIT/INHIBIT 的表列在新版跨頁：列頭與「以下任一條件發生時」在 p10，`SERVO-ON 為 OFF 且 01-10 為 1 或 2` 條件句在 p11。目前引用的就是條件句，仍在 p11，所以引 p11 也成立；若要完整涵蓋該列，改 p10–11 |

全部 29 題的逐題結果（「不變」＝新版 PDF 上 quote 仍在同一頁）：

| 檔案 | 題號 | 文件 | 目前引用頁 | 新版頁碼 | 結果 |
|---|---|---|---|---|---|
| `eval/mvp3_dev.jsonl` | mvp3-073 | dev-com-zh | p4 | p4 | 不變 |
| `eval/mvp3_dev.jsonl` | mvp3-074 | dev-com-zh | p20 | p20 | 不變 |
| `eval/mvp3_dev.jsonl` | mvp3-075 | dev-com-zh | p4 | p4 | 不變 |
| `eval/mvp3_dev.jsonl` | mvp3-076 | dev-com-zh | p18 | p18 | 不變 |
| `eval/mvp3_dev.jsonl` | mvp3-081 | dev-com-zh | p4 | p4 | 不變 |
| `eval/mvp3_dev.jsonl` | mvp3-178 | lc1-ss | p1 | p1 | 不變 |
| `eval/mvp3_dev.jsonl` | mvp3-181 | lc1-com | p5 | p4 | **要改** |
| `eval/mvp3_dev.jsonl` | mvp3-182 | lc1-com | p8 | p8 | 不變 |
| `eval/mvp3_dev.jsonl` | mvp3-183 | lc1-com | p21 | p21 | 不變 |
| `eval/mvp3_dev.jsonl` | mvp3-185 | lc1-com | p8 | p8 | 不變 |
| `eval/mvp3_dev.jsonl` | mvp3-186 | lc1-com | p11 | p10,11 | **要改** |
| `eval/mvp3_dev.jsonl` | mvp3-252 | lc1-ss | p1 | p1 | 不變 |
| `eval/mvp3_dev.jsonl` | mvp3-255 | lc1-com | p2 | p2 | 不變 |
| `eval/reason1/ai_dev.jsonl` | rd-004 | lc1-ss | p6 | p6 | 不變 |
| `eval/reason1/ai_dev.jsonl` | rd-032 | lc1-ss | p1 | p1 | 不變 |
| `eval/reason1/ai_dev.jsonl` | rd-033 | lc1-ss | p1 | p1 | 不變 |
| `eval/reason1/ai_dev.jsonl` | rd-034 | lc1-ss | p1 | p1 | 不變 |
| `eval/graph1/dev_g3.jsonl` | g3d-006 | lc1-ss | p6 | p6 | 不變 |
| `eval/graph1/dev_g3.jsonl` | g3d-025 | lc1-com | p2 | p2 | 不變 |
| `eval/graph1/dev_g3.jsonl` | g3d-029 | dev-com-zh | p20 | p20 | 不變 |
| `eval/graph1/dev_g4.jsonl` | g4d-001 | dev-com-zh | p25 | p25 | 不變 |
| `eval/graph1/dev_g4.jsonl` | g4d-004 | lc1-com | p18 | p18 | 不變 |
| `eval/graph1/dev_g4.jsonl` | g4d-007 | lc1-ss | p6 | p6 | 不變 |
| `eval/graph1/dev_g4.jsonl` | g4d-015 | dev-com-zh | p5 | p5 | 不變 |
| `eval/graph1/dev_g5.jsonl` | g5d-007 | dev-com-zh | p22 | p22 | 不變 |
| `eval/graph1/dev_g5.jsonl` | g5d-008 | dev-com-zh | p21 | p21 | 不變 |
| `eval/graph1/dev_g5.jsonl` | g5d-009 | dev-com-zh | p21 | p21 | 不變 |
| `eval/graph1/dev_g5.jsonl` | g5d-010 | dev-com-zh | p23 | p23 | 不變 |
| `eval/graph1/dev_g5.jsonl` | g5d-011 | dev-com-zh | p27 | p27 | 不變 |

另外：lc1-ss 改頁的是 3.1 節（舊 p5→新 p4）與 3.3 節（舊 p6→新 p5），以及 06-0x 參數列和保護功能表跨頁；現行題組沒有任何題引用 lc1-ss 的 3.1、3.3，引用的 p1、p6 內容（06-17、06-18、閃爍 1 次、閃爍 6 次）新版仍在 p6，所以 lc1-ss 一題都不用動。dev-com-zh 有段落跨頁（p12–p15、p23–p29、p34–p35），但引用的 p4、5、18、20、21、22、23、25、27 的 quote 都還在同一頁。

重建語料與 pagemap 之後，這 29 題的頁碼建議再用語料實際輸出核一次（我查的是 PDF 頁碼，語料頁碼是否有別的偏移，例如目錄頁，沒有驗證）。

## 4. 沒有驗證的部分

- 沒有讀封存題（`/data/*-sealed/`、holdout 檔），所以封存題裡仍依賴舊值的題目不在本清單；封存題是否受影響要由能讀的流程另查。
- 「建議的新答案」只代表新版 PDF 印的內容，沒有經過工程部確認（確認表「工程部回覆」欄仍空）。
- 新版 bvp-ss-zh p4 接線圖是點陣圖、沒有文字層（`pdftotext` 只有 620 字元，舊版 10542）。現行題組有三題的 gold 來自這一頁：mvp3-107（XH1+ 接 CN4 pin 7、24V、2.4kΩ；XH1- 接 pin 5）、g3d-019 與 g4d-022（保險絲 130A 規格 KUOYUH 90 Series 35A、190A 規格 50A）。我把新版 p4 轉成 130 dpi 圖目視：XH1+ pin 7（24V、2.4kΩ）、XH1- pin 5、保險絲標示 35A／50A 都還在，三題答案不變；被改的是 XH2- 由 pin 8 變 pin 9，現行題組沒有題問它。小字是目視，不是文字層比對；語料重建用讀圖產生 p4 表格時，這三題要再核一次。lc1-ss p4 的接線圖我沒有看，現行題組沒有題引用 lc1-ss p4。
- 沒有掃 `eval/results/` 以及任何答案、評審、verdict 輸出。

## 5. 非現行題組掃描結果（參考，不需修改）

- `eval/mvp_dev.jsonl`（void）：mvp-045（DEV 工作溫度「-20 ~ 45 ℃」，quote 文字與舊版 dev-ss p1 相同）與 mvp-142（clarify，答案列 `dev: -20 ~ 45 ℃ (p1)`）依賴舊值；新版為 `0 ~ 40 ℃`。因為題組已作廢，不用改。
- `eval/dev_v5.jsonl`、`eval/benchmark_v1_dev.jsonl`、`eval/benchmark_v2_dev.jsonl`、`eval/benchmark_v2_dev_en.jsonl`：有 12 筆（bv0-057 在 v1、v2 重複）提到 statusword／torque slope（如 ho6-136、bv0-057、bv2-121、en-025），都問的是 bit 7 以上、bit 9–13、6040h／6041h 區分或扭矩斜率設定，不依賴 rtso 的 bit 位置，也不依賴「Target slope (6087h)」圖。0 筆命中。
