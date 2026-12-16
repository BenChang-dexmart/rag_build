# W1 決策 · 2026-12-16

**建議 C，改用段落內列號。暫緩以現行 W1 進 GPU 第 2 場。** 固定 run1 原來的 471 句，最終語料綁定 425（90.23%），距 448 差 23。舊引文與新索引失配造成的下降不能直接當成模型退步。相同文字的 394 句前後皆只達 375（95.18%），沒有多救回一句。完整舊版的 27 個未綁定仍全部未綁定。

## 量測界線

原版 replay.py 直接跑兩次（僅換索引、再同步最終 corpus_v3）都因 run1 引用已刪的 m1-um-en:UM-01-S0713-rev1.0:s018:c001 而 KeyError。**原程式未跑完**。下表以 scratch 外層收集器補測，保留原 check、bind、表頭、引用頁、全部候選一致性及失敗條件。找不到的 ID 只給無文字、文件不相符的空段，不以同頁其他段代替。另兩個消失的 ID 為 ev-um:UM-01-S0271-rev8.2:s017:c001、s083:c001，共三個 ID 在回覆 trace 內出現 6 次。沒有一個是舊 471 句實際相容的段落。這是舊輸出的離線投影，不能預測新檢索與新模型引文。

| 配置 | 固定舊母體 | 依當前 src 重新辨識的表列 | 印出列 | 綁定違反 | 標記逐格保留 | 鄰列換引文 |
|---|---:|---:|---:|---:|---:|---:|
| 舊索引及舊 src | 444/471 | 444/471 | 11874 | 0 | 620/620 | 30/30 |
| 僅改兩個索引連結，保留 W1 舊 src | 423/471 | 423/471 | 11874 | 0 | 620/620 | 30/30 |
| 新索引及最終 src | **425/471** | 425/466 | 11583 | 0 | 619/619 | 30/30 |

W1 的 row_tables 直接讀 src，故第二列不能代表合併後版本。新語料保留 652 句、排除 4 筆 S1，412 單段、13 多段一致。舊 471 中 5 句不再原樣出現在表列，仍算失敗。新版本 1387 張表身分有 1318 可印，69 排除，另有 15 列命中標記規則但未印。lookup 對照 5074 列，5042 相同、32 不同，另有 17 未印。0 違反只代表 replay 的列內檢查。OFF 重建 542/583，542 逐字一致，41 未驗。ON 有 308 個 fact 改動，6 個最終答覆無法重建。未重評答案、未跑 GPU 或重做 40 列獨立 PDF 目視。

### 同母體拆分

run1 未記哪個 passage 被選。取舊 bind 的全部相容 ID，包含 L 開頭的 lookup 生成段。逐一以同 ID 的 passage.text 比較，所有候選逐字相同才算未變。無候選不以空集合充作相同。兩版按題目及保留句序配對，逐筆驗證原引文相同。

| 舊引文候選 | 舊 | 新 | 失去 |
|---|---:|---:|---:|
| 文字未變 | 375/394 | 375/394 | 0 |
| 至少一段不同 | 69/74 | 50/74 | 19 |
| 舊版無相符段落 | 0/3 | 0/3 | 0 |

## 未綁定原因及 B 的可回收範圍

| 首個失敗原因 | 舊 | 新 | 歸因及處理 |
|---|---:|---:|---|
| 空欄名 | 7 | 7 | 語料。連接器表的最後欄附註、合併標題與真正的空欄須分別查原圖 |
| 無表頭 | 6 | 6 | 語料。來源起始列全空，並非 chunk 切掉一個完整表頭 |
| 片段同時出現在不同原行 | 8 | 8 | 設計。8 句都有多行各自命中，須跨行才湊齊的 0 |
| 來源列不唯一 | 3 | 3 | 設計。即使列文相同，位置、表身分或適用範圍未證唯一 |
| 找不到完整來源列 | 0 | 3 | 語料與設計交界。跨頁已併入 chunk，但 src 留兩段 |
| 無相符段落 | 3 | 19 | 設計與重播。原 3、同文改 ID 10、舊引文因手冊改變失配 6 |
| 合計 | 27 | 46 | 各句只計一次 |

- **B 的確定候選**是跨頁 3 句。由 build 產生「建置列 → 原檔行號對、頁、表身分」對照。要求完整 passage 行、拼接後行與建置列三者逐 byte 相等，且只有一組來源。dl-017 兩句對 lc1-com L529+534，dl-018 一句對 bvp-com-en L606+611。用既有 row_at、lookup_v3._cell 驗證三者相同及頁碼吻合。預計 +3，尚未實作或通過完整測試。
- **只修離線比較**可用同文件、同頁、同類型的唯一完整同文替代段再跑 bind。L04502→L04490 四句、L04687→L04675 兩句、L03588→L03576 與 L03476→L03464 各一句、ev-com-en s029:c001→c002 兩句。10 句實測可綁，另計 435/471，不屬 W1 改進。不得把另一個 ID 當模型當時所見。ds2-004 的 FREE 列在 s040:c001，原段 c000 止於列前。dp-024 兩句所需 p94 在 s077:c001，舊 trace 的命中在其他頁。三句均不擴搜補答。
- **表頭**先查圖，僅在明確共用欄名或表外附註能保留歸屬時修轉錄與重建。dt-025、ds3-013 兩句、ds3-023 共 4 句可查連接器附註，mvp3-063、ds2-007、ds2-012 查表頭範圍。其餘 6 句見下表。現無已證明可直接加的標題，承諾回收 0。禁止推定欄名或將空標題當有效。即使 13 句全救、另救跨頁 3 句，固定 trace 也僅 441/471。
- **其餘**不同列 8、來源不唯一 3，回收 0。相差一個 byte 也不得去重，同文跨表仍回退。6 句舊文失配分別是 mvp3-159 上下列拆開、g4d-010 跨頁補入續文、dp-015 和 dn-018 各兩句印字差異。不得刪續文、合併異字或以近似比對救回，須重新生成引文。

## 選項、成本及停止條件

| 選項 | 工作量估計 | 風險與決定 |
|---|---|---|
| A 原樣上場 | CPU 無改動。規劃書估一場約 3 小時、US$10 | 未到 95%，OFF 仍缺 41 筆證明，直接上場不符合第五節 |
| B 限定修正 | 約 1–2 工日做來源對照、查圖、重建與跨頁回歸 | 有證據的 +3 仍差 20。以改 ID 提升舊重播會混淆實際成效 |
| C 列號 | 約 3–5 工日設計、實作與 CPU 回歸，另需新模型輸出及盲評 | 模型可能選錯相鄰列，列號增加 token，切段後需防止錯指。列號也不會自動補出空表頭 |

**規則 4 已觸發。** 依 PLAN 一.4 與 pivot 五.7，原審 B3 及修正驗收再次發生帶標記表註套到未標記列，後續雖已修 NOTE，不能當成從未復發。原審也記錄 reason 與 Truth 先後外洩未核對句。列比對兩次驗收 420、444 都低於 448，重複片段不能靠繼續補引文比對解決。新舊索引差異本身不算第二次失敗。選 C，先由 PM 核定新設計的規則 3 數字。

1. 提示詞在實際供模型的每張表內提供局部列號、欄名、標題與適用條件，保留 passage 身分與版本。模型回段號、列號及欄名，非表格照原路。
2. 解析器只接受本次展示的列與欄，依不可變來源對照印原值、註記及引用。表頭缺失、來源衝突、越界或版本不同均回退。下游只傳已驗列，不能重新使用模型原句。
3. 測試涵蓋截段、相同數值不同列、跨頁、偽造列號、版本錯配、表註及 Truth/Reason。CPU 固定 471 句至少 448 可唯一定位，0 綁定違反，所有可印標記保留、40 列獨立看圖 ≥39 正確且誤標 ≤1，換列 30/30，OFF 583/583 可驗。不得用人工指定正確列號當成模型成績。新 prompt 需以新輸出另驗實際選列。
4. GPU 第 2 場以同版本 OFF 對照，建議新增確認事實錯誤上限 **dev_rowq 0/40、dev_list 0/30、dev_noprod 0/30**，不可跨組抵銷。保留原案 10 題救回 ≥6、未答 5 題轉通過 ≥3、ds2-001 與 ds3-018 無事實錯誤、96 同表題 0 錯、標記漏印 0。511 題 ≥487 通過、確認事實錯誤 ≤7 且無新增、危害新增 0。新題組實測對列低於 90% 即停止，不以此替代 CPU 95%。

## 未綁定逐句

編號為 run1 652 句中的零起算位置。列舊相容 ID，沒有相容 ID 時標明 trace 參考段，不表示有引用。引文以 JSON 字串保留，表格內的直線以 HTML 實體顯示。

| 序 | 題目／句 | 歸因 | chunk ID | quote |
|---:|---|---|---|---|
| 36 | mvp3-063 / 1 | 語料・空欄名 | dev-um-en:UM-01-S0631-rev1.1:s004:c000 | "CN7 I/O connector &#124; 1 unit" |
| 85 | mvp3-139 / 1 | 設計・來源不唯一 | ev-ss-zh:SS-01-S0264-rev6.4:s016:c000<br>ev-ss-zh:SS-01-S0264-rev6.4:s017:c000 | "&#124; Ø &#124; 6.00 &#124;" |
| 87 | mvp3-141 / 1 | 重播・無段（同文換 ID） | L04502 | "1: CC mode. FWD, REV input." |
| 91 | mvp3-150 / 1 | 設計・不同行同片段 | ev-ss-zh:SS-01-S0264-rev6.4:s033:c000 | "1 ~ 100 (1=0.1 s)" |
| 98 | mvp3-159 / 1 | 語料・無段（舊引文失配） | ev-com-en:UM-01-S0547-rev1.1:s029:c000 | "&#124; 0 &#124; Upper (16 bits) Position index&lt;br&gt;Lower (16 bits) Position step &#124; 1 index per rev (10,000 steps as default).&lt;br&gt;Minimum unit of the position. Default with 10,000 steps per rev. (can only be positive) &#124; -32,768 to +32,767&lt;br&gt;0 to 10,000 steps &#124;" |
| 106 | mvp3-178 / 1 | 語料・無表頭 | lc1-ss:SS-01-S0699-rev1.4:s002:c000 | "&#124; 峰值電流 &#124; 50 A &#124;" |
| 126 | mvp3-211 / 1 | 設計・不同行同片段 | m1-ss:SS-01-S0647-rev2.0:s007:c000 | "適用導線: 0.33mm2 (22AWG)" |
| 161 | rd-011 / 1 | 設計・不同行同片段 | dev-com-zh:UM-01-S0577-rev1.5:s023:c001<br>dev-com-zh:UM-01-S0577-rev1.5:s023:c000 | "設定+200: 只有軸 2 有效" |
| 162 | rd-011 / 2 | 設計・不同行同片段 | dev-com-zh:UM-01-S0577-rev1.5:s023:c001<br>dev-com-zh:UM-01-S0577-rev1.5:s023:c000 | "設定+100: 只有軸 1 有效" |
| 222 | g3d-017 / 1 | 語料・無表頭 | dev-ss:SS-01-S0571-rev1.7:s003:c000 | "過壓放電電壓&#124;73 VDC (可調整)，外接回生電阻依系統電源與慣量而定。" |
| 237 | g3d-028 / 1 | 設計・不同行同片段 | dev-um-zh:UM-01-S0700-rev1.7:s029:c000 | "僅當參數 01-12 / 01-28 為 0,2 或 3 時有效。" |
| 248 | g4d-005 / 1 | 設計・不同行同片段 | bvp-com-en:UM-01-S0608-rev1.4:s021:c001 | "Only effective when parameter 01-12 is 7." |
| 254 | g4d-010 / 1 | 語料・無段（舊引文失配） | m1-um-zh:UM-01-S0701-rev1.0:s017:c000 | "06-16 &#124; 輸入作動邏輯 &#124; 060Fh &#124; 420Fh &#124; 設定輸入端子的邏輯，每一位對應一個輸入邏輯。&lt;br&gt;0：開路/高電平有效，1：閉路/低電平有效&lt;br&gt;Bit 0: X0作動邏輯&lt;br&gt;Bit 1: X1作動邏輯&lt;br&gt;Bit 2: X2作動邏輯&lt;br&gt;Bit 3: 保留&lt;br&gt;Bit 4: AX0作動邏輯&lt;br&gt;Bit 5: STO1作動邏輯 &#124; 65535 &#124; C &#124; S/D/P" |
| 274 | g4d-019 / 1 | 語料・無表頭 | m1-ss:SS-01-S0647-rev2.0:s002:c000 | "E : EtherCat" |
| 276 | g4d-021 / 1 | 語料・無表頭 | dev-ss:SS-01-S0571-rev1.7:s002:c000 | "②&#124;通訊控制&#124;R : RS485 C : RS485/CAN BUS&#124;" |
| 277 | g4d-021 / 2 | 語料・無表頭 | dev-ss:SS-01-S0571-rev1.7:s002:c000 | "②&#124;通訊控制&#124;R : RS485 C : RS485/CAN BUS&#124;" |
| 281 | g4d-024 / 1 | 語料・無表頭 | afs-ss-en:SS-01-S0340-rev2.1:s007:c000 | "A: Simplified Model (No Regenerative Discharge and lesser I/O)" |
| 292 | g5d-002 / 1 | 重播・無段（同文換 ID） | L04502 | "Select the input function to control run, stop operation and direction." |
| 293 | g5d-002 / 2 | 重播・無段（同文換 ID） | L04502 | "0: SC mode. START/STOP, CCW/CW input." |
| 294 | g5d-002 / 3 | 重播・無段（同文換 ID） | L04502 | "1: CC mode. FWD, REV input." |
| 299 | g5d-005 / 1 | 重播・無段（同文換 ID） | L04687 | "0: 0 ~ 5 VDC" |
| 300 | g5d-005 / 2 | 重播・無段（同文換 ID） | L04687 | "1: 0 ~ 10 VDC" |
| 313 | g5d-011 / 1 | 設計・不同行同片段 | dev-com-zh:UM-01-S0577-rev1.5:s023:c002<br>dev-com-zh:UM-01-S0577-rev1.5:s023:c001 | "設定 +200 為軸 2 輸出" |
| 331 | ds2-004 / 1 | 設計・無段（列在段外） | trace dev-com-en:UM-01-S0605-rev1.0:s040:c000<br>trace dev-com-en:UM-01-S0605-rev1.0:s051:c000<br>trace dev-com-en:UM-01-S0605-rev1.0:s049:c000<br>trace dev-com-en:UM-01-S0605-rev1.0:s048:c001<br>trace dev-com-en:UM-01-S0605-rev1.0:s039:c000 | "&#124; FREE &#124; 5 (05h) &#124; 105 (69h) &#124; Motor is not energized &#124; Parameter 01-10 is set to 1 or 2. &#124; 0 &#124; 0 &#124;" |
| 335 | ds2-007 / 1 | 語料・空欄名 | canopen-zh:CANopen-rev8-20260115:s051:c000 | "DEV Rev A &#124; 由參數 09-19 來設定" |
| 340 | ds2-012 / 1 | 語料・空欄名 | cia402:CIA402-rev1-20260918:s113:c000 | "Subindex 4 &#124; 0x606C0020 &#124; map actual velocity &#124;" |
| 384 | dl-006 / 1 | 重播・無段（同文換 ID） | ev-com-en:UM-01-S0547-rev1.1:s029:c001 | "&#124; 1 &#124; CCW 2 and 1/4 turns &#124; -1 (FFFFh) &#124; -22500(A81Ch) &#124;" |
| 385 | dl-006 / 2 | 重播・無段（同文換 ID） | ev-com-en:UM-01-S0547-rev1.1:s029:c001 | "&#124; 1 &#124; CCW 2 and 1/4 turns &#124; -1 (FFFFh) &#124; -22500(A81Ch) &#124;" |
| 399 | dl-017 / 1 | 設計・跨頁併列未映射 | lc1-com:UM-01-S0702-rev1.0:s020:c000 | "2: SERVO-ON 輸入設為「ON」時進入 Enable。" |
| 400 | dl-017 / 2 | 設計・跨頁併列未映射 | lc1-com:UM-01-S0702-rev1.0:s020:c000 | "Inhibit 時電磁剎車(MBRAKE)自動釋放。" |
| 402 | dl-018 / 1 | 設計・跨頁併列未映射 | bvp-com-en:UM-01-S0608-rev1.4:s021:c000 | "PWM input 0 ~ 10,000 r/min(100%) per 10%" |
| 435 | dp-015 / 1 | 語料・無段（舊引文失配） | canopen-zh:CANopen-rev8-20260115:s054:c001 | "&#124; 1800h&lt;br&gt;1801h&lt;br&gt;1802h&lt;br&gt;1803h &#124; TPDO1 通訊參數&lt;br&gt;TPDO2 通訊參數&lt;br&gt;TPDO3 通訊參數&lt;br&gt;TPDO4 通訊參數 &#124; 05h &#124; Read/Write &#124; unsigne16 &#124; 0Ah &#124; EventTime ( 單位: 1ms ) &#124;" |
| 436 | dp-015 / 2 | 語料・無段（舊引文失配） | canopen-zh:CANopen-rev8-20260115:s054:c001 | "&#124; 1800h&lt;br&gt;1801h&lt;br&gt;1802h&lt;br&gt;1803h &#124; TPDO1 通訊參數&lt;br&gt;TPDO2 通訊參數&lt;br&gt;TPDO3 通訊參數&lt;br&gt;TPDO4 通訊參數 &#124; 05h &#124; Read/Write &#124; unsigne16 &#124; 0Ah &#124; EventTime ( 單位: 1ms ) &#124;" |
| 449 | dp-024 / 1 | 設計・無段（頁外） | trace canopen-zh:CANopen-rev8-20260115:s077:c000<br>trace canopen-zh:CANopen-rev8-20260115:s076:c000<br>trace canopen-zh:CANopen-rev8-20260115:s079:c000<br>trace canopen-zh:CANopen-rev8-20260115:s077:c004<br>trace canopen-zh:CANopen-rev8-20260115:s070:c000<br>trace canopen-zh:CANopen-rev8-20260115:s034:c000 | "&#124; 1602h &#124; RPDO3 Mapping &#124; 01h &#124; Read/Write &#124; unsigned32 &#124; 30140010h &#124; Index = 3014h, Sub-Index = 00h, Size = 16Bits,&lt;br&gt;Net-IO &#124;" |
| 450 | dp-024 / 2 | 設計・無段（頁外） | trace canopen-zh:CANopen-rev8-20260115:s077:c000<br>trace canopen-zh:CANopen-rev8-20260115:s076:c000<br>trace canopen-zh:CANopen-rev8-20260115:s079:c000<br>trace canopen-zh:CANopen-rev8-20260115:s077:c004<br>trace canopen-zh:CANopen-rev8-20260115:s070:c000<br>trace canopen-zh:CANopen-rev8-20260115:s034:c000 | "&#124; 1602h &#124; RPDO3 Mapping &#124; 02h &#124; Read/Write &#124; unsigned32 &#124; 303F0110h &#124; Index = 303Fh, Sub-Index = 01h, Size = 16Bits,&lt;br&gt;M1: Digital Speed 0 &#124;" |
| 481 | dp-044 / 1 | 重播・無段（同文換 ID） | L03588 | "&#124; 6077h &#124; Torque actual value (扭矩實際值) &#124; Integer16(ro) &#124; 回報當前扭矩 &#124; 千分之額定扭矩 &#124;" |
| 483 | dp-044 / 3 | 重播・無段（同文換 ID） | L03476 | "&#124; 6077h &#124; Torque actual value (扭矩實際值) &#124; Integer16(ro) &#124; 回報當前實際扭矩 &#124; 千分之額定電流 &#124;" |
| 523 | dn-018 / 1 | 語料・無段（舊引文失配） | canopen-zh:CANopen-rev8-20260115:s067:c000 | "&#124; 1010h &#124; Store parameters 保存參數 &#124; 00h &#124; Read Only &#124; unsigned8 &#124; 04h &#124; 表示最大可支援的 Sub-Index &#124;" |
| 524 | dn-018 / 2 | 語料・無段（舊引文失配） | canopen-zh:CANopen-rev8-20260115:s067:c000 | "&#124; 1010h &#124; Store parameters 保存参數 &#124; 01 ~ 04h &#124; Read Only &#124; unsigned32 &#124; 00000000h &#124;  &#124;" |
| 560 | do-019 / 1 | 設計・不同行同片段 | oms2-ss:OMS2-rev1.1-20260312:s004:c000 | "ID set by parameter" |
| 607 | dt-025 / 1 | 語料・空欄名 | dev-ss:SS-01-S0571-rev1.7:s011:c000 | "&#124;4&#124;VCC_5V&#124;5V 電源&#124;對應連接器: 選配&#124;" |
| 623 | dt-038 / 1 | 設計・來源不唯一 | omj1e-ss:OMJ1E-rev1.1-20260414:s009:c000 | "&#124; 3 &#124; TXD (connect to host RXD) &#124;" |
| 635 | ds3-010 / 1 | 設計・來源不唯一 | canopen-zh:CANopen-rev8-20260115:s047:c000<br>canopen-zh:CANopen-rev8-20260115:s048:c000 | "281h (280h+ID)" |
| 638 | ds3-013 / 1 | 語料・空欄名 | dev-ss:SS-01-S0571-rev1.7:s011:c000 | "&#124;4&#124;VCC_5V&#124;5V 電源&#124;對應連接器: 選配&#124;" |
| 639 | ds3-013 / 2 | 語料・空欄名 | dev-ss:SS-01-S0571-rev1.7:s010:c000 | "&#124;4&#124;RS485_A&#124;RS485 A*&#124;對應連接器: 選配&#124;" |
| 650 | ds3-023 / 1 | 語料・空欄名 | m1-ss:SS-01-S0647-rev2.0:s008:c000 | "&#124; 1 &#124; MB- &#124; 電磁剎車負電阻接點。 &#124; 對手件: JST SFKR-02V-S&lt;br&gt;端子: SSFH-001T-P0.5&lt;br&gt;適用導線: 0.33mm2 (22AWG) &#124;" |

## 重現

基準為 w1-rowprint 未提交修正，run1 使用 replay.py 的預設九組存檔。scratch 以 rsync -a 複製，排除 .git、sheet_dev.jsonl、.w1-run 與 __pycache__，未使用會把索引重導回主目錄的舊 wrapper。舊索引 chunks SHA-256 bebaea59fa81dd69d481fb40254d3803c3a48d862ad68aaa66cf5bd4dfff25cd，新版 238caee23d375999cd0ab534419bc5ac0cd20986a6a5404cebfca84e3880bcc6。新雜湊以 data_audit_index.json 全碼為準。舊版在 scratch 切至 s4-gate3 連結，mixed 切至 data-audit-codex，final 再把 scratch 的 corpus_v3 換成最終資料複本。mvp4.py 和 replay.py 與 W1 逐 byte 相同。以下為分階段執行的命令，measure 內均為 scratch 觀測工具，沒有改 W1 檔案。

~~~sh
cd /data/tmp/dx/w1-on-r3
export DEXRAG_MVP=3 PYTHONPATH=.
/data/Dexmart/rag/.venv/bin/python -B eval/w1_rowprint/replay.py
/data/Dexmart/rag/.venv/bin/python -B measure/run.py old
/data/Dexmart/rag/.venv/bin/python -B measure/run.py mixed
/data/Dexmart/rag/.venv/bin/python -B measure/run.py final
/data/Dexmart/rag/.venv/bin/python -B measure/compare.py
/data/Dexmart/rag/.venv/bin/python -B measure/split.py
/data/Dexmart/rag/.venv/bin/python -B measure/diagnose.py
/data/Dexmart/rag/.venv/bin/python -B measure/checkjoin.py
~~~
