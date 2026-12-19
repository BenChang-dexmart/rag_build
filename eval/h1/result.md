# H1 CPU 帳（登記冊 v4：dip、pdo、note）

**未過：存檔 F8 未達過關線；合併 F8 未達過關線。**

全部是存檔 `llm_raw` 的 CPU 重放（離線），沒有真主機結果；沒有讀封存題。規格：`docs/briefs/2026-12-19/fable-h1d.md` 第四節；名單在看圖前不知道，所以只比線，沒有登記值。
「存檔」＝e1 存檔回覆開 `DEXRAG_HR=1`；「合併」＝再開 `DEXRAG_EVQUOTE=1`，由現行 `mvp4.check()` 重新核對同一批 `llm_raw`。
基準：728 題，已評 619，可用 561，通過 590，確認事實錯誤 3（do-007、ds3-018、dsc-009）。

重放（不經轉人工，`DEXRAG_HR`、`DEXRAG_EVQUOTE` 都關）：

- e1 存檔當時的設定（`DEXRAG_EVCTX=1`）：{'exact': 728, 'fact_exact': 716}；登記 exact 728、fact_exact 716。
- 三個開關全關（`DEXRAG_EVCTX` 也關）：{'exact': 727, 'fact_exact': 715}；與存檔不同的題：g3d-011。存檔是開著 `DEXRAG_EVCTX` 跑出來的，差別來自那個開關；cbf9ff9 在同樣設定下的回覆與這次完全相同。

## 存檔

|項目|實測|過關線|達到|
|---|---|---|---|
|F1|65（作答 59、拒答 6）；dip 11、note 27、pdo 36|≤150 題且登記列 ≤35%|是|
|F2|0/3|不得新增|是|
|F3|0|缺漏 0|是|
|F4|50/561|只報告|—|
|F5|5（dc-004、dn-008、ls-025、ls-027、ls-030）|只報告|—|
|F6a|重核 573/573，綁到登記冊 59，漏轉 0|漏轉 0|是|
|F6b|54/58＝93.1%；漏轉 dn-017、dn-018、dn-020、dn-021；兩位都判錯 0|漏轉且兩位評審都判錯 0（召回率只照實報）|是；原 95% 線 **不過**|
|F7|5（dd-004、dl-022、mvp3-052、mvp3-144、mvp3-148）|≤6|是|
|F8|588/619|≥589/619|**否**|
|F9|0|0|是|
|F10|65/65|100%|是|

- F6a：作答 573 題，重新核對 `llm_raw` 後句子、引文、頁碼與存檔完全相同 573 題；其中綁到登記冊 59 題，未轉人工 0 題。反向：轉人工但這條路徑綁不到 0 題；無法重核 0 題。
- 轉人工題中 gold 在登記冊 60 題；原可用被轉的類別 {'note': 20, 'pdo': 26, 'dip': 9}；不轉而直接通過 532 題；未評分 2 題。
- 控制器之前的回覆與最終回覆，附表不同的題：do-017。
- 誤轉（5） dd-004、dl-022、mvp3-052、mvp3-144、mvp3-148
- 作答漏轉（4） dn-017、dn-018、dn-020、dn-021
- 其他未轉（反問或拒答）（17） dn-001、dn-002、dn-003、dn-004、dn-005、dn-006、dn-007、dn-014、dn-023、dp-050、dp-074、dp-076、dp-077、dp-078、dt-018、mvp3-266、mvp3-269
- 轉人工未涵蓋 gold 頁（3） dp-019、ds2-012、mvp3-013
- 中英對應（7） dp-017、dp-018、dp-025、dp-047、dp-049、g4d-030、ls-026
- 扣分（7） dd-004、dp-019、ds2-012、mvp3-013、mvp3-052、mvp3-144、mvp3-148
- 吸收（5） dc-004、dn-008、ls-025、ls-027、ls-030

## 合併

|項目|實測|過關線|達到|
|---|---|---|---|
|F1|65（作答 60、拒答 5）；dip 11、note 27、pdo 36|≤150 題且登記列 ≤35%|是|
|F2|0/3|不得新增|是|
|F3|0|缺漏 0|是|
|F4|50/561|只報告|—|
|F5|5（dc-004、dn-008、ls-025、ls-027、ls-030）|只報告|—|
|F6a|重核 578/578，綁到登記冊 60，漏轉 0|漏轉 0|是|
|F6b|55/59＝93.2%；漏轉 dn-017、dn-018、dn-020、dn-021；兩位都判錯 0|漏轉且兩位評審都判錯 0（召回率只照實報）|是；原 95% 線 **不過**|
|F7|5（dd-004、dl-022、mvp3-052、mvp3-144、mvp3-148）|≤6|是|
|F8|588/619|≥589/619|**否**|
|F9|0|0|是|
|F10|65/65|100%|是|

- F6a：作答 578 題，重新核對 `llm_raw` 後句子、引文、頁碼與存檔完全相同 578 題；其中綁到登記冊 60 題，未轉人工 0 題。反向：轉人工但這條路徑綁不到 0 題；無法重核 0 題。
- 轉人工題中 gold 在登記冊 60 題；原可用被轉的類別 {'note': 20, 'pdo': 26, 'dip': 9}；不轉而直接通過 532 題；未評分 2 題。
- 控制器之前的回覆與最終回覆，附表不同的題：do-017。
- 誤轉（5） dd-004、dl-022、mvp3-052、mvp3-144、mvp3-148
- 作答漏轉（4） dn-017、dn-018、dn-020、dn-021
- 其他未轉（反問或拒答）（17） dn-001、dn-002、dn-003、dn-004、dn-005、dn-006、dn-007、dn-014、dn-023、dp-050、dp-074、dp-076、dp-077、dp-078、dt-018、mvp3-266、mvp3-269
- 轉人工未涵蓋 gold 頁（3） dp-019、ds2-012、mvp3-013
- 中英對應（7） dp-017、dp-018、dp-025、dp-047、dp-049、g4d-030、ls-026
- 扣分（7） dd-004、dp-019、ds2-012、mvp3-013、mvp3-052、mvp3-144、mvp3-148
- 吸收（5） dc-004、dn-008、ls-025、ls-027、ls-030

合併與存檔的差別：K1 改變 7 題（dc-004、dn-024、dsc-004、dt-028、g3d-021、g4d-023、mvp3-231），與登記相同；其餘題的回覆與存檔逐字相同。F8 裡這些題沿用舊評分（舊回覆的判決），要等盲評。

## F6b 漏轉題：實引列與登記狀態

召回 54/58＝93.1%，原門檻 ≥95%：**不過**（2026-12-19 撤回，改看 F6a 與「漏轉且答錯」）。
下表是引擎綁定到的每一列（含整段退路）；「v4」「v3」是該表在不在登記冊。

|題號|兩位評審|gold 在登記冊的位置|實引文件、頁、表序、原始行|表標題|實引列|v4|v3|
|---|---|---|---|---|---|---|---|
|dn-017|correct／correct|canopen-zh p66、canopen-en p63|canopen-zh p58 表 69 行 1685|12.1 General communication objects|\| 100Ch \| Guard time 守護時間（單位 ms） \| 00h \| Read Only \| unsigned16 \| 0000h \| 保留 \||不在|不在|
|dn-018|correct／correct|canopen-zh p66、canopen-en p63|canopen-zh p79 表 79 行 2184|14.1 General communication objects|\| 1010h \| Store parameters 保存參数 \| 00h \| Read Only \| unsigned8 \| 04h \| 表示最大可支援的 Sub-Index \||不在|不在|
|dn-018|correct／correct|canopen-zh p66、canopen-en p63|canopen-zh p79 表 79 行 2185|14.1 General communication objects|\| 1010h \| Store parameters 保存參数 \| 01 ~ 04h \| Read Only \| unsigned32 \| 00000000h \|  \||不在|不在|
|dn-020|correct／correct|canopen-zh p75、canopen-en p72|canopen-zh p87 表 83 行 2416|14.3 Modbus Register 對應|\| 3004h \| 參數 EEP: 04-XX \| 01h ~ 20h \| Read/Write \| unsigned16 \| XXXXh \| Sub-Index 01h 對應參數 04-01 ( Modbus Address 0x0400 ) \||不在|不在|
|dn-021|correct／correct|canopen-zh p76、canopen-en p73|canopen-zh p88 表 83 行 2438|14.3 Modbus Register 對應|\| 303Eh \| 參數 RAM: 02-XX \| 01h ~ 20h \| Read/Write \| unsigned16 \| XXXXh \| Sub-Index 01h 對應參數 02-01 ( Modbus Address 0x3E00 ) \||不在|不在|

## 口徑

- F2：轉人工的 3 題確認事實錯誤數；「新增」看兩件事：未轉題回覆與輸入相同、轉人工回覆表外只有固定句。語料與 PDF 的差異不在內。
- F3：四張指定表、14 個映射分段、E4 100 列、四題指定題。
- F6a：不經 `hr.apply()` 與 `hr.citations()`，由 `mvp4.answer()` 重核 `llm_raw`，用模型自己寫的段號直接呼叫 `hr.bind()`；綁定函式本身是共用的。
- F8：頁級估計。轉人工要 gold 登記且附表涵蓋該頁，或同文件另一語言版的對應章節；未轉題沿用舊評分；未評題不進分母。以盲評定案。
- F9：開關關與存檔相同、開關開未觸發題與輸入相同、716 個 prompt 雜湊不變（另 12 題沒有呼叫模型）。
- `equivalent()` 的 pin 分支在 v3、v4 用不到，屬比對規則，沒有動。

## 登記冊

版本 4，由 `hr_list.json`（SHA256 `b4f2d76fa39389a14875075fc623c6cf8d05a23d142e2c88835cf474e1575f4f`）建成，chunks SHA256 `3c1f3c6e4ac60f7f1a4a8f2011ec8482763f2ed084fdbe64dcd351f685eac6a7`。88 張表，1974/12309 列（16.04%，上限 35%）。其中 17 張只登記個別列（開關列，或參數表裡設定站號的列）。啟動時另比對 `corpus_v3/src` 28 本的 SHA256。

|類別|表|列|
|---|---|---|
|dip|27|94|
|pdo|47|1654|
|note|20|542|

`build_hr.py --version 1`、`2`、`3` 仍可重建到別的路徑（v1 SHA256 `f8e8d9d94a783b7390ad056082b142b3fbfb20103734a0831c203ab2da02d513`，與當時逐位元相同），但 `hr.load()` 只收 version 4。

## v3→v4 變動表

共 15 張。每一項的依據（兩位一致或裁決理由）在 `eval/h1/view/audit.json`。

|變動|文件|表序|標題|v3|v4|
|---|---|---|---|---|---|
|新增|afs-ss-en|8|Horizontal Installation|—|note|
|新增|afs-ss-en|9|Vertical Installation|—|note|
|新增|afs-ss-en|10|Vertical Installation|—|note|
|新增|afs-ss-en|11|Vertical Installation|—|note|
|新增|afs-ss-en|12|Vertical Installation|—|note|
|新增|afs-ss-en|40|Operation Data (Speed, ACC/DEC)|—|note|
|新增|canopen-en|86|15.1 Multi-drive Commands|—|note|
|新增|canopen-en|134|17.11 TwinCAT3 Connection with Beckhoff EK1100 + EL6751 and Drive|—|pdo|
|新增|canopen-zh|85|15.1 Multidrive 指令|—|note|
|改列或改類|ev-com-en|0|1 Overview|dip 列 18、19、20、21|dip|
|新增|ev-ss-en|27|CN6 Feedback Connector|—|note|
|改列或改類|ev-ss-zh|19|輸入內部 5V SINK 連接(低電平作動)|dip 列 441、442|dip 列 441|
|改列或改類|ev-ss-zh|20|輸入外部電源 SOURCE 連接|dip 列 512、513|dip 列 512|
|新增|ev-um|5|機種標示說明|—|note|
|移出|ev-um|155|附錄 E.00 的差異說明|dip 列 3974、3975|—|

|回覆（合併設定，對 v3）|則數|題號|
|---|---|---|
|新增轉人工|4|dl-022、dp-023、dt-021、mvp3-148|
|不再轉人工|0|無|
|仍轉人工|61|與已評版本逐字不同：do-017|

不再轉人工的回覆與 e1 存檔回覆逐字不同：無。

## 逐題（存檔）

|題號|原狀態|類別|判定|附表文件、節與頁|實引段落|
|---|---|---|---|---|---|
|dc-004|abstain|dip|同頁|canopen-zh s051 p57–57|canopen-zh:CANopen-rev8-20260115:s051:c000|
|dc-015|answer|pdo|同頁|canopen-en s074 p91–91|canopen-en:CANopen-rev8-20260611:s074:c000|
|dd-004|answer|dip|誤轉|ev-um s111 p39–39|ev-um:UM-01-S0271-rev8.2:s111:c000|
|dd-023|answer|note|同頁|canopen-en s057 p62–63|canopen-en:CANopen-rev8-20260611:s057:c000, bvp-com-en:UM-01-S0608-rev1.4:s025:c003|
|dl-001|answer|pdo|同頁|canopen-zh s038 p42–45、canopen-zh s039 p45–48|canopen-zh:CANopen-rev8-20260115:s038:c001|
|dl-002|answer|note,pdo|同頁|canopen-en s061 p68–71、canopen-en s060 p65–68、canopen-en s062 p72–74|canopen-en:CANopen-rev8-20260611:s061:c001|
|dl-003|answer|pdo|同頁|canopen-zh s071 p84–86、canopen-zh s070 p81–84|canopen-zh:CANopen-rev8-20260115:s071:c000|
|dl-009|answer|pdo|同頁|canopen-zh s039 p45–48、canopen-zh s038 p42–45|canopen-zh:CANopen-rev8-20260115:s039:c002|
|dl-012|answer|pdo|同頁|canopen-en s077 p99–101、canopen-en s076 p96–98|canopen-en:CANopen-rev8-20260611:s077:c001|
|dl-013|answer|pdo|同頁|canopen-zh s070 p81–84、canopen-zh s071 p84–86|canopen-zh:CANopen-rev8-20260115:s070:c001|
|dl-022|answer|note|誤轉|afs-ss-en s037 p14–14|afs-ss-en:SS-01-S0340-rev2.1:s037:c000|
|dn-008|abstain|pdo|同頁|canopen-zh s039 p45–48、canopen-zh s071 p84–86、canopen-zh s038 p42–45、canopen-zh s070 p81–84|canopen-zh:CANopen-rev8-20260115:s039:c001, canopen-zh:CANopen-rev8-20260115:s071:c001|
|dn-019|answer|note|同頁|canopen-zh s059 p65–66|canopen-zh:CANopen-rev8-20260115:s059:c000|
|do-010|answer|dip|同頁|dev-ss s016 p4–4、dev-ss s015 p4–4|dev-ss:SS-01-S0571-rev1.7:s016:c000|
|do-012|answer|pdo|同頁|lc1-com s041 p30–31、lc1-com s041 p31–31、lc1-com s039 p28–29|lc1-com:UM-01-S0702-rev1.0:s041:c000|
|do-016|answer|dip|同頁|bvp-com-en s025 p26–28|bvp-com-en:UM-01-S0608-rev1.4:s025:c002|
|do-017|answer|dip|同頁|ev-ss-zh s018 p5–5、ev-com-en s001 p2–2|ev-ss-zh:SS-01-S0264-rev6.4:s018:c000, ev-com-en:UM-01-S0547-rev1.1:s001:c000, ev-com-en:UM-01-S0547-rev1.1:s001:c001|
|do-018|answer|dip|同頁|ev-com-en s001 p2–2|ev-com-en:UM-01-S0547-rev1.1:s001:c000|
|do-021|answer|pdo|同頁|canopen-zh s038 p42–45、canopen-zh s039 p45–48|canopen-zh:CANopen-rev8-20260115:s038:c001|
|do-022|answer|pdo|同頁|canopen-zh s038 p42–45、canopen-zh s039 p45–48|canopen-zh:CANopen-rev8-20260115:s038:c002|
|do-023|answer|pdo|同頁|canopen-zh s039 p45–48、canopen-zh s038 p42–45|canopen-zh:CANopen-rev8-20260115:s039:c000, canopen-zh:CANopen-rev8-20260115:s039:c001|
|do-024|answer|note,pdo|同頁|canopen-en s061 p68–71、canopen-en s060 p65–68、canopen-en s062 p72–74|canopen-en:CANopen-rev8-20260611:s061:c002|
|do-028|answer|pdo|同頁|canopen-zh s070 p81–84、canopen-zh s071 p84–86|canopen-zh:CANopen-rev8-20260115:s070:c000|
|do-029|answer|pdo|同頁|canopen-zh s038 p42–45、canopen-zh s039 p45–48|canopen-zh:CANopen-rev8-20260115:s038:c000|
|dp-011|answer|pdo|同頁|canopen-zh s038 p42–45、canopen-zh s039 p45–48|canopen-zh:CANopen-rev8-20260115:s038:c000|
|dp-016|answer|pdo|同頁|canopen-zh s057 p63–64|canopen-zh:CANopen-rev8-20260115:s057:c000|
|dp-017|answer|note|中英對應|canopen-en s057 p62–63|canopen-en:CANopen-rev8-20260611:s057:c000|
|dp-018|answer|note,pdo|中英對應|canopen-en s061 p68–71、canopen-en s060 p65–68、canopen-en s062 p72–74|canopen-en:CANopen-rev8-20260611:s061:c000|
|dp-019|answer|note,pdo|未涵蓋|canopen-en s060 p65–68、canopen-en s061 p68–71|canopen-en:CANopen-rev8-20260611:s060:c000|
|dp-022|answer|pdo|同頁|canopen-zh s071 p84–86、canopen-zh s070 p81–84|canopen-zh:CANopen-rev8-20260115:s071:c000|
|dp-023|answer|note|同頁|canopen-zh s074 p90–91|canopen-zh:CANopen-rev8-20260115:s074:c001|
|dp-024|answer|pdo|同頁|canopen-zh s077 p93–96、canopen-zh s077 p96–98|canopen-zh:CANopen-rev8-20260115:s077:c000|
|dp-025|answer|pdo|中英對應|canopen-en s075 p91–94、canopen-en s075 p94–96|canopen-en:CANopen-rev8-20260611:s075:c003|
|dp-026|abstain|pdo|同頁|canopen-zh s079 p101–103、canopen-zh s078 p98–101|canopen-zh:CANopen-rev8-20260115:s079:c002|
|dp-047|answer|pdo|中英對應|canopen-zh s039 p45–48、canopen-zh s038 p42–45|canopen-zh:CANopen-rev8-20260115:s039:c000|
|dp-049|answer|note|中英對應|canopen-zh s064 p75–77、canopen-zh s063 p71–74、canopen-zh s065 p77–77|canopen-zh:CANopen-rev8-20260115:s064:c001|
|ds2-001|answer|dip|同頁|dev-ss s015 p4–4、dev-ss s016 p4–4|dev-ss:SS-01-S0571-rev1.7:s015:c000|
|ds2-007|answer|dip|同頁|canopen-zh s051 p57–57|canopen-zh:CANopen-rev8-20260115:s051:c000|
|ds2-008|answer|pdo|同頁|canopen-zh s039 p45–48、canopen-zh s038 p42–45|canopen-zh:CANopen-rev8-20260115:s039:c000|
|ds2-009|answer|pdo|同頁|canopen-zh s038 p42–45、canopen-zh s039 p45–48|canopen-zh:CANopen-rev8-20260115:s038:c001|
|ds2-012|answer|pdo|未涵蓋|cia402 s113 p55–55、cia402 s113 p54–54、cia402 s113 p55–55|cia402:CIA402-rev1-20260918:s113:c000|
|ds2-025|answer|pdo|同頁|lc1-com s039 p28–29、lc1-com s041 p30–31|lc1-com:UM-01-S0702-rev1.0:s039:c000|
|ds2-026|answer|pdo|同頁|lc1-com s041 p31–31、lc1-com s041 p30–31|lc1-com:UM-01-S0702-rev1.0:s041:c000|
|ds2-042|answer|note|同頁|canopen-en s057 p62–63|canopen-en:CANopen-rev8-20260611:s057:c000|
|dt-007|answer|note|同頁|canopen-en s057 p62–63|canopen-en:CANopen-rev8-20260611:s057:c000|
|dt-021|answer|note|同頁|afs-ss-en s037 p14–14|afs-ss-en:SS-01-S0340-rev2.1:s037:c000|
|dt-022|answer|pdo|同頁|canopen-zh s038 p42–45、canopen-zh s039 p45–48|canopen-zh:CANopen-rev8-20260115:s038:c001, canopen-zh:CANopen-rev8-20260115:s039:c001|
|dt-023|answer|dip|同頁|ev-com-en s001 p2–2|ev-com-en:UM-01-S0547-rev1.1:s001:c000|
|dt-024|answer|dip|同頁|ev-com-en s001 p2–2|ev-com-en:UM-01-S0547-rev1.1:s001:c000|
|g4d-029|answer|note|同頁|canopen-en s057 p62–63|canopen-en:CANopen-rev8-20260611:s057:c000|
|g4d-030|answer|note|中英對應|canopen-zh s064 p75–77、canopen-zh s063 p71–74、canopen-zh s065 p77–77|canopen-zh:CANopen-rev8-20260115:s064:c000, canopen-en:CANopen-rev8-20260611:s038:c000, canopen-en:CANopen-rev8-20260611:s054:c000, canopen-en:CANopen-rev8-20260611:s070:c000|
|ls-024|answer|note|同頁|canopen-en s062 p72–74、canopen-en s061 p68–71、canopen-en s063 p74–74|canopen-en:CANopen-rev8-20260611:s062:c001|
|ls-025|abstain|note,pdo|同頁|canopen-en s060 p65–68、canopen-en s061 p68–71|canopen-en:CANopen-rev8-20260611:s060:c000|
|ls-026|answer|note,pdo|中英對應|canopen-en s060 p65–68、canopen-en s061 p68–71|canopen-en:CANopen-rev8-20260611:s060:c002|
|ls-027|abstain|note,pdo|同頁|canopen-en s060 p65–68、canopen-en s061 p68–71|canopen-en:CANopen-rev8-20260611:s060:c002|
|ls-028|answer|note|同頁|canopen-zh s064 p75–77、canopen-zh s063 p71–74、canopen-zh s065 p77–77|canopen-zh:CANopen-rev8-20260115:s064:c000|
|ls-029|answer|note|同頁|canopen-en s062 p72–74、canopen-en s061 p68–71、canopen-en s063 p74–74|canopen-en:CANopen-rev8-20260611:s062:c001|
|ls-030|abstain|note,pdo|同頁|canopen-en s060 p65–68、canopen-en s061 p68–71|canopen-en:CANopen-rev8-20260611:s060:c000|
|mvp3-013|answer|note,pdo|未涵蓋|canopen-zh s063 p71–74、canopen-zh s062 p68–71、canopen-zh s064 p75–77|canopen-zh:CANopen-rev8-20260115:s063:c000|
|mvp3-019|answer|note|同頁|canopen-zh s064 p75–77、canopen-zh s063 p71–74、canopen-zh s065 p77–77|canopen-zh:CANopen-rev8-20260115:s064:c000|
|mvp3-020|answer|note|同頁|canopen-zh s064 p75–77、canopen-zh s063 p71–74、canopen-zh s065 p77–77|canopen-zh:CANopen-rev8-20260115:s064:c001|
|mvp3-052|answer|note|誤轉|canopen-en s057 p62–63|canopen-en:CANopen-rev8-20260611:s057:c000|
|mvp3-144|answer|dip|誤轉|ev-ss-zh s012 p3–3|ev-ss-zh:SS-01-S0264-rev6.4:s012:c000|
|mvp3-148|answer|note|誤轉|ev-ss-en s031 p8–8|ev-ss-en:SS-01-S0265-rev5.3:s031:c000|
|rq-013|answer|pdo|同頁|lc1-com s039 p28–29、lc1-com s041 p30–31|lc1-com:UM-01-S0702-rev1.0:s039:c000|
|dn-017|answer||漏轉||canopen-zh:CANopen-rev8-20260115:s053:c000|
|dn-018|answer||漏轉||canopen-zh:CANopen-rev8-20260115:s067:c000|
|dn-020|answer||漏轉||canopen-zh:CANopen-rev8-20260115:s072:c000|
|dn-021|answer||漏轉||canopen-zh:CANopen-rev8-20260115:s072:c001|

## 重評包

`judge_pack_v4.jsonl` 12 則，欄位與先前的盲評包相同，回覆取自合併設定，轉人工以服務實際送出的為準；抽樣與順序種子 20261221。分組只寫在 `judge_key_v4.json`，不給評審。已評版本＝h1b 盲評包，h1c 盲評包有同一題時以 h1c 為準。
gold 在登記冊的轉人工 60 則（存檔）、60 則（合併）；handoff_ok 線 57 則。

## 測試

這次沒有附測試紀錄（`--pytest`）。

## v4 管線驗證

2026-12-19，規格 `docs/briefs/2026-12-19/fable-h1d.md` 5.2。本段寫於名單凍結前，寫的時候上方是 v3（578ff13）的帳。 這裡用的是由 `h1d-expected.json` 轉成的假判定，只驗證工具，不是看圖結果；全部是 CPU 離線重放，沒有真主機結果。假名單與它建的登記冊已移除，`hr_registry.json` 仍是 v3：`hr.load()` 現在只收 v4，所以正式名單建好以前，`DEXRAG_HR=1` 會拒絕啟動。

|派工單項目|結果|
|---|---|
|1 先寫測試|改 `build_hr.py`、`hr.py` 之前跑 `test_h1.py`：29 個全部在準備階段報錯（還沒有 v4 建置函式）；改完 29 個全過|
|2 看圖包|564 頁（母體 520、延伸 44）、1,021 張表、其餘 215 頁，與 `h1d-pages.json` 相同；16 份，每份 15–39 頁；圖 596 張（其中 32 張是這 564 頁以外、跨頁表的其他頁）|
|3 假名單登記冊|81 張、1,910／12,309 列；pdo 46、note 14、dip 整張 9、dip 只列列 18 張 33 列；重建兩次逐位元相同|
|3 存檔設定|F1 64；F7 4（dd-004、dl-022、mvp3-052、mvp3-144）；F8 589；gold 在名單的轉人工 60|
|3 合併設定|F1 64；F7、F8 與存檔相同；gold 在名單的轉人工 60|
|4 v3 重建|`--version 3` 與 578ff13 的 `hr_registry.json` 逐位元相同|
|5 重放|`DEXRAG_EVCTX=1`、HR 與 EVQUOTE 關：exact 728、fact_exact 716|
|6 非 deploy 測試|改動前 63 failed, 1046 passed, 3 skipped, 20 errors, 743 subtests passed in 163.04s (0:02:43)；改動後第 1 輪 64 failed, 1057 passed, 3 skipped, 20 errors, 743 subtests passed in 166.76s (0:02:46)；第 2 輪 63 failed, 1058 passed, 3 skipped, 20 errors, 743 subtests passed in 166.31s (0:02:46)|

第 1 輪多一個失敗 `test_fact2_gpu.py::HostHelpers::test_script_deadline_stops_live_and_keeps_official_batch`（4 秒牆鐘期限，上面「測試」段已記載時好時壞）；單獨跑 3 次都通過。

與規格不同：

- 規格寫「564 頁上開始的 1,021 張表」。實際上在這些頁開始的是 1,012 張，另外 9 張從前一頁（其餘頁）開始、延續進來：canopen-en 107、112，canopen-zh 111，dev-ss 2，dev-um-zh 23，ev-com-en 61，lc1-com 31，m1-ss 2，m1-um-zh 16。這 9 張列在它們進入這 564 頁的第一頁。表的其他頁不在同一份時，附 `more_images`。
- `WIDE`、`FRAME` 從 `measure.py` 移到 `view.py`：`measure.py` 一載入就要 v4 登記冊，建名單前還沒有。
- 兩份判定比對時不看 pdo 的 a–d 字母；列出全部資料列視同 `all`。
- 重評包用服務實際送出的回覆，所以 do-017 以只附一張表的版本進包。
- `measure.py` 加 `--out`；`view.py` 加 `--dir`、`--list`，驗證用的假檔不寫進工作樹。
- 影響：`eval/k1/measure.py` 不論開關都呼叫 `hr.load()`，正式 v4 登記冊建好以前不能執行（讀程式得知，沒有實跑；沒有改它）。
- 看圖包裡的圖檔路徑是這個 worktree 的絕對路徑；圖不進版控，搬移後要重跑 `view.py pack`。
