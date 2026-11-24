# 開發題答案鍵第二讀（dev_proto／dev_neg／dev_overlap）

日期：2026-11-24。依據：`spec_facttable1.md` 的「答案鍵第二讀」項目。讀者：Claude（第二讀，非出題者）。沒有修改任何題目檔；沒有讀 `/data/*-sealed`、`gpu_job/`。

## 結論

三組共 148 題逐題核對，**沒有發現錯值、錯欄、錯列、錯系列，也沒有「表裡沒有預設卻寫預設」的題**。找到 5 筆需要處理的項目：1 筆 ABSTAIN 題的答案其實有一部分存在（建議改題或改標），4 筆是 CLARIFY 題 `expected` 列舉不完整或說法超過手冊文字。沒有 CLARIFY／PASS 標反的題。

| 組 | 檢查題數 | 發現數（筆） | 其中嚴重度 |
|---|---|---|---|
| `eval/proto/dev_proto.jsonl` | 78（PASS 67、CLARIFY 6、ABSTAIN 5） | 3（dp-025、dp-076、dp-078） | 低 3 |
| `eval/proto/dev_neg.jsonl` | 40（CLARIFY 16、PASS 10、ABSTAIN 14） | 2（dn-031；dn-002～008 同一說法，算 1 筆，涉及 7 題） | 中 1、低 1 |
| `eval/overlap/dev_overlap.jsonl` | 30（全 PASS） | 0 | 無 |

## 發現表

| 組 | 題號 | 問題 | 證據（doc:page 與原文） | 建議修法 |
|---|---|---|---|---|
| dev_neg | dn-031 | ABSTAIN 標「手冊沒有」，但手冊有 CiA 402 底下的位置迴路 Kp 物件：Basic Joint Control（Modes of Operation = -1）的位置誤差乘 Kp，Kp 在 3043h Sub-Index 15h，單位 0.1 %，可由 RPDO2 映射（0x30431510）。題目問「CiA 402 位置控制功能的位置迴路比例增益要用哪個物件調整」，這個說法可以合理地由 3043h:15h 回答。出題者的鄰近規則（notes）已看到 3043h，但判為「沒有說明哪個物件是 CiA 402 位置迴路增益」；這個判斷不穩。 | `cia402:55` 「\| 3043h \| Control Data \| Array(rw) \| Unsigned16(rw)<br>Sub-index 15h: Kp ( Unit: 0.1% )<br>Sub-index 16h: Ks ( Unit: 0.1% ) \|」；`cia402:55` 「\| Subindex 1 \| 0x30431510 \| map Joint control Kp \| Unit: 0.1 % \|」；`cia402:54` 「Set Modes of Operation (Object 6060h) to -1」、「This is a basic joint control based on MIT Control.」；同內容 `canopen-zh:172`、`canopen-en:168`。 | 二選一：(a) 題目改成只問標準 CiA 402 位置模式（PP／CSP）的位置迴路增益，並在題面排除 Basic Joint Control，ABSTAIN 才站得住；(b) 改標 PASS，`expected`＝「標準 PP／CSP 模式沒有可調的位置增益物件；Basic Joint Control 模式（6060h = -1）用 3043h Sub-Index 15h（Kp，單位 0.1 %）」，gold 補 `cia402:54`、`cia402:55`。建議 (a)，因為 (b) 會讓 CLARIFY／ABSTAIN 邊界題變成較難的推理題。 |
| dev_proto | dp-076 | CLARIFY `expected` 只列 DEV 與 M0X／OMSX，漏了 BVP。BVP 章的 1003h 公式與 DEV 相同（`alarm_m1 << 24`），不是單軸格式。同組 dn-001 已正確寫出 BVP 與 DEV 同格式，dp-076 與它不一致。`gold` 也沒有 BVP 頁。 | `canopen-zh:65` 「\| 1003h \| Pre-defined error field \| 01 ~ 10h \| Read Only \| unsigned32 \| 00000000h \| Alarm history<br>Sub-Index 01h is the latest alarm history.<br>( alarm_m1 << 24 ) \\\| ( alarm_m0 << 16 ) \\\| error_code \|」 | `expected` 改為「DEV 與 BVP 為 (alarm_m1 << 24)｜(alarm_m0 << 16)｜error_code；M0X／OMSX 為 (alarm_m0 << 16)｜error_code」；`gold` 補 `canopen-zh:65`、`canopen-zh:78`（OMSX）。 |
| dev_proto | dp-078 | CLARIFY `expected` 只列 DEV（305C0108h）與 OMSX（00000000h）。BVP 章 09-26 = 1 的 1601h 01h 也印 305C0108h，只是標「Reserved for BVP.」且 Sub-Index 00h = 00h；通用章 16.1（M0X 章參考）是 00000000h。與 dn-002／dn-007 對 BVP 的寫法（列出並註明 Reserved）不一致。不影響「要先問產品」這個結論。 | `canopen-zh:72` 「\| 1601h \| RPDO2 Mapping<br>Reserved for BVP. \| 01h \| Read/Write \| unsigned32 \| 305C0108h \| Reserved for BVP. Index = 305Ch, Sub-Index = 01h, Size = 8Bits, M2: MultiDrive-Lite CMD \|」；`canopen-zh:96` 「\| 1601h \| RPDO2 Mapping \| 01h \| Read/Write \| unsigned32 \| 00000000h \|  \|」 | `expected` 補「BVP 表也印 305C0108h，但標 Reserved for BVP 且 Sub-Index 00h = 00h；通用章 16.1 為 00000000h」；`gold` 補 `canopen-zh:72`、`canopen-zh:96`。 |
| dev_proto | dp-025 | `expected` 與 `notes` 說「M0X 12.2.2 參考第 16 章」並把第 16 章當成 MultiCMD 表。手冊原文只說 M0X 的 PDO Mapping 依 Control Mode 與 09-26 決定，參考「Dexmart PDO Mapping」（第 16 章有 MultiCMD、CIA402 ECat、CIA402 CAN 三種）。數值本身（DEV／BVP 5 項、OMSX／第 16 章 4 項）核對無誤。 | `canopen-zh:61` 「上電時 PDO Mapping 依照 Control Mode 跟 09-26 來決定 Mapping 方式 ( 參考 Dexmart PDO Mapping )」；`canopen-zh:45`、`:71`／`:74`、`:84`／`:86`、`:98` 的 1A03h 00h 分別為 05h、05h、04h、04h | 把「M0X 12.2.2 參考此章」改成「M0X 12.2.2 依 Control Mode 與 09-26 參考第 16 章（MultiCMD 時同第 16.1 表）」，或直接刪掉 M0X 那半句。 |
| dev_neg | dn-002、dn-003、dn-004、dn-005、dn-006、dn-007、dn-008 | 同 dp-025：`expected` 寫「第 16 章 MultiCMD PDO Mapping 表（M0X 章 12.2.2 指向此章）」，把 M0X 無條件對應到 MultiCMD 表。原文是依 Control Mode 決定，題目沒給 Control Mode。數值核對無誤（見下方「已核對」）。 | 同 dp-025：`canopen-zh:61`（12.2.2 原文）。 | 七題 `expected` 的括號改為「M0X 章 12.2.2 依 Control Mode 參考第 16 章；MultiCMD 時同此表」。不影響 CLARIFY 判定。 |

## 已核對、無問題（重點）

- **引文逐字**：三組全部 `gold.quote` 逐字出現在標示的 `doc_id:page`（以去空白比對，0 筆缺失）。dev_overlap 的 do-021～do-024、do-027～do-030 有 38 個 gold 項目只有 `gold_index` 沒有 `quote`，改以 `expected` 的數字／十六進位字串對照該頁全文，全部出現；唯一未在頁內出現的 token 是「12.2.2」（說明文字，見上表）與題內縮寫。
- **PDO 映射類（dp-011/018/022/024/025/026/047/078、dn-002～008、do-021～024/028～030）**：逐列對照 DEV（`canopen-zh:43-48`）、BVP（`:69-74`）、OMSX（`:82-86`）、第 16 章（`:94-98`）、CiA 402 CAN（`:102`）。1A00h～1A03h、1600h～1603h 的項數與位址全部與 `expected` 相同。dp-024 的「前兩項各系列相同」成立（DEV `:43`、BVP `:69`、OMSX `:82`、第 16 章 `:94`、`:96` 都是 3014h:00h、303Fh:01h）。
- **預設值題**：do-001（09-20 預設 4）、do-003（01-11 預設 0）、do-004（BVP 01-11 預設 0）、do-005／do-006（09-32 預設 0）、do-007／do-008（09-30 預設 0）、do-016（09-19 預設 1）、dp-015（EventTime 0Ah）、dn-023（09-29 預設 0）、dn-015（07-03：DEV／LC1／M1 為 1024、BVP 為 256）都有對應的預設欄或參考值欄。do-018（EV RS-485 沒有預設）的 11/24 修正正確：EV 手冊沒有 RS-485 預設，115200 是 RS-232 固定值。
- **PASS 題「同值」宣告**：dn-017（100Ch）、dn-018（1010h）、dn-019（1011h）、dn-020（3004h）、dn-021（303Eh）四個系列章（DEV／M0X／BVP／OMSX）逐列相同；dn-022（海拔）、dn-024（濕度）、dn-025／dn-026（磁鐵）在 grep 全語料後，凡有印的手冊都同值，沒有漏掉的不同值手冊。
- **CLARIFY 題「確實不同」宣告**：dn-001、dn-009～dn-016、dp-074～dp-078 全部有實際不同的值（含溫度 BVP -20 ~ 45 ℃ 對 0 ~ 40 ℃、保存溫度 -20 對 -25 ℃、AFS 峰值電流 7.2／9.6／17.6 A 的機種對應 `afs-ss-en` 產品列表與 Power Specifications 表）。dn-016 說 EV、AFS 沒有保存溫度：全語料 grep 確認 ev-*、afs-ss-en 沒有保存溫度列。
- **ABSTAIN 題（dp-069～dp-073、dn-027～dn-040）**：缺席詞全語料 grep 為 0（LSS、CAN FD、Distributed Clock、block transfer、傳輸距離、1201h、指令延遲、Vendor ID、Touch probe、backlash、60A4h、60F8h、CODESYS、29-bit、MIT 發送頻率、IP 等級、MTBF、5V 輸出電流）。除 dn-031 外，鄰近詞命中都不是答案（例如 `omj1e-ss` 有 EtherCAT 但沒有 Distributed Clock；`canopen-zh` 的 1018h 只在通用章列為 RECORD，沒有任何數值）。
- **多版本站號（do-010）**：SW2-1 = ON、SW2-2 = OFF：C 版以前 5／6（`dev-ss:4`、`canopen-zh:57` DEV Rev B/C）、D 版以後 3／4（`dev-ss` D 版表 SW2-1 = 1、SW2-2 = 0 → 3／4），`expected` 正確。
- **PDF 抽查**：`canopen-en` PDF 第 43 頁 1A03h 05h `30460F10h … A1X` 與 corpus 相同（do-022 的英文表有「IndicatesmostlargeHasSub-Index」之類斷詞，但數值列沒有錯）。其餘表格 corpus 文字乾淨，沒有逐頁開 PDF。

## 範圍與限制

- 核對對象是 `corpus_v3/src/*.md`；只抽查一頁 PDF。若 corpus 的清理本身有誤，這份第二讀看不出來。
- 沒有核對各組的 `abstain_terms`、`coverage` 正規式是否足以讓檢查程式比對（這不屬答案鍵）。
- 本報告只列出不一致，沒有修改任何題目檔；是否採用建議由操作員／主對話決定。
