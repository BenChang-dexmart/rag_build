# H1 CPU 帳（登記冊 v2：dip、pdo、note）

**CPU 帳全部與登記值相同，2026-12-19 的過關線全部達到；F6b gold 召回 49/55＝89.1%，原 95% 門檻不過。盲評與看圖抽核未做，未凍結。**

全部是存檔 `llm_raw` 的 CPU 重放（離線），沒有真主機結果；沒有讀封存題。基底 34e5e6b，未 commit。
「存檔」＝e1 存檔回覆開 `DEXRAG_HR=1`；「合併」＝再開 `DEXRAG_EVQUOTE=1`，由現行 `mvp4.check()` 重新核對同一批 `llm_raw`。
基準：728 題，已評 619，可用 561，通過 590，確認事實錯誤 3（do-007、ds3-018、dsc-009）。

## 存檔

|項目|實測|登記值|相等|過關線|達到|
|---|---|---|---|---|---|
|F1|59（作答 53、拒答 6）；dip 15、note 23、pdo 30|59（作答 53、拒答 6）；dip 15、note 23、pdo 30|是|≤150 題且登記列 ≤35%|是|
|F2|0/3|0/3|是|不得新增|是|
|F3|0|0|是|缺漏 0|是|
|F4|45/561|45/561|是|只報告|—|
|F5|5（dc-004、dn-008、ls-025、ls-027、ls-030）|5（dc-004、dn-008、ls-025、ls-027、ls-030）|是|只報告|—|
|F6a|0|0|是|漏轉 0|是|
|F6b|49/55＝89.1%；漏轉 dn-017、dn-018、dn-020、dn-021、ds2-012、ds3-014；兩位都判錯 0|49/55＝89.1%；漏轉 dn-017、dn-018、dn-020、dn-021、ds2-012、ds3-014；兩位都判錯 0|是|漏轉且兩位評審都判錯 0（召回率只照實報）|是；原 95% 線 **不過**|
|F7|4（dd-004、mvp3-052、mvp3-081、mvp3-144）|4（dd-004、mvp3-052、mvp3-081、mvp3-144）|是|≤6|是|
|F8|589/619|589/619|是|≥589/619|是|
|F9|0|0|是|0|是|
|F10|59/59|59/59|是|100%|是|

- F6a：作答 573 題，重新核對 `llm_raw` 後句子、引文、頁碼與存檔完全相同 573 題；其中綁到登記冊 53 題，未轉人工 0 題。反向：轉人工但這條路徑綁不到 0 題；無法重核 0 題。
- 轉人工題中 gold 在登記冊 55 題；原可用被轉的類別 {'pdo': 20, 'note': 17, 'dip': 13}；不轉而直接通過 537 題；未評分 1 題。
- 控制器之前的回覆與最終回覆，附表不同的題：do-017。
- 誤轉（4） dd-004、mvp3-052、mvp3-081、mvp3-144
- 作答漏轉（6） dn-017、dn-018、dn-020、dn-021、ds2-012、ds3-014
- 其他未轉（反問或拒答）（16） dn-001、dn-002、dn-003、dn-004、dn-005、dn-006、dn-007、dn-014、dn-023、dp-074、dp-076、dp-077、dp-078、dt-018、mvp3-266、mvp3-269
- 轉人工未涵蓋 gold 頁（2） dp-019、mvp3-013
- 中英對應（7） dp-017、dp-018、dp-025、dp-047、dp-049、g4d-030、ls-026
- 扣分（6） dd-004、dp-019、mvp3-013、mvp3-052、mvp3-081、mvp3-144
- 吸收（5） dc-004、dn-008、ls-025、ls-027、ls-030

## 合併

|項目|實測|登記值|相等|過關線|達到|
|---|---|---|---|---|---|
|F1|59（作答 54、拒答 5）；dip 15、note 23、pdo 30|59（作答 54、拒答 5）|是|≤150 題且登記列 ≤35%|是|
|F2|0/3|未登記|—|不得新增|是|
|F3|0|未登記|—|缺漏 0|是|
|F4|45/561|未登記|—|只報告|—|
|F5|5（dc-004、dn-008、ls-025、ls-027、ls-030）|未登記|—|只報告|—|
|F6a|0|未登記|—|漏轉 0|是|
|F6b|50/56＝89.3%；漏轉 dn-017、dn-018、dn-020、dn-021、ds2-012、ds3-014；兩位都判錯 0|50/56＝89.3%|是|漏轉且兩位評審都判錯 0（召回率只照實報）|是；原 95% 線 **不過**|
|F7|4（dd-004、mvp3-052、mvp3-081、mvp3-144）|4|是|≤6|是|
|F8|589/619|589/619|是|≥589/619|是|
|F9|0|未登記|—|0|是|
|F10|59/59|未登記|—|100%|是|

- F6a：作答 578 題，重新核對 `llm_raw` 後句子、引文、頁碼與存檔完全相同 578 題；其中綁到登記冊 54 題，未轉人工 0 題。反向：轉人工但這條路徑綁不到 0 題；無法重核 0 題。
- 轉人工題中 gold 在登記冊 55 題；原可用被轉的類別 {'pdo': 20, 'note': 17, 'dip': 13}；不轉而直接通過 537 題；未評分 1 題。
- 控制器之前的回覆與最終回覆，附表不同的題：do-017。
- 誤轉（4） dd-004、mvp3-052、mvp3-081、mvp3-144
- 作答漏轉（6） dn-017、dn-018、dn-020、dn-021、ds2-012、ds3-014
- 其他未轉（反問或拒答）（16） dn-001、dn-002、dn-003、dn-004、dn-005、dn-006、dn-007、dn-014、dn-023、dp-074、dp-076、dp-077、dp-078、dt-018、mvp3-266、mvp3-269
- 轉人工未涵蓋 gold 頁（2） dp-019、mvp3-013
- 中英對應（7） dp-017、dp-018、dp-025、dp-047、dp-049、g4d-030、ls-026
- 扣分（6） dd-004、dp-019、mvp3-013、mvp3-052、mvp3-081、mvp3-144
- 吸收（5） dc-004、dn-008、ls-025、ls-027、ls-030

合併與存檔的差別：K1 改變 7 題（dc-004、dn-024、dsc-004、dt-028、g3d-021、g4d-023、mvp3-231），與登記相同；其餘題的回覆與存檔逐字相同。F8 裡這些題沿用舊評分（舊回覆的判決），要等盲評。

## F6b 漏轉題：實引列與登記狀態

召回 49/55＝89.1%，原門檻 ≥95%：**不過**（2026-12-19 撤回，改看 F6a 與「漏轉且答錯」）。
下表是引擎綁定到的每一列（含整段退路）；「v2」「v1」是該表在不在登記冊。

|題號|兩位評審|gold 在登記冊的位置|實引文件、頁、表序、原始行|表標題|實引列|v2|v1|
|---|---|---|---|---|---|---|---|
|dn-017|correct／correct|canopen-zh p66、canopen-en p63|canopen-zh p58 表 69 行 1685|12.1 General communication objects|\| 100Ch \| Guard time 守護時間（單位 ms） \| 00h \| Read Only \| unsigned16 \| 0000h \| 保留 \||不在|不在|
|dn-018|correct／correct|canopen-zh p66、canopen-en p63|canopen-zh p79 表 79 行 2184|14.1 General communication objects|\| 1010h \| Store parameters 保存參数 \| 00h \| Read Only \| unsigned8 \| 04h \| 表示最大可支援的 Sub-Index \||不在|不在|
|dn-018|correct／correct|canopen-zh p66、canopen-en p63|canopen-zh p79 表 79 行 2185|14.1 General communication objects|\| 1010h \| Store parameters 保存參数 \| 01 ~ 04h \| Read Only \| unsigned32 \| 00000000h \|  \||不在|不在|
|dn-020|correct／correct|canopen-zh p75、canopen-en p72|canopen-zh p87 表 83 行 2416|14.3 Modbus Register 對應|\| 3004h \| 參數 EEP: 04-XX \| 01h ~ 20h \| Read/Write \| unsigned16 \| XXXXh \| Sub-Index 01h 對應參數 04-01 ( Modbus Address 0x0400 ) \||不在|不在|
|dn-021|correct／correct|canopen-zh p76、canopen-en p73|canopen-zh p88 表 83 行 2438|14.3 Modbus Register 對應|\| 303Eh \| 參數 RAM: 02-XX \| 01h ~ 20h \| Read/Write \| unsigned16 \| XXXXh \| Sub-Index 01h 對應參數 02-01 ( Modbus Address 0x3E00 ) \||不在|不在|
|ds2-012|correct／correct|canopen-en p98、canopen-zh p100|cia402 p55 表 42 行 1460|11.4 PDO|\| Subindex 4 \| 0x606C0020 \| map actual velocity \|  \||不在|不在|
|ds3-014|correct／correct|ev-ss-zh p7|ev-um p11 不是表格列|引文與它所在的段落都沒有表格列，整段退路也綁不到任何表|使用外部電源 SOURCE 連接時 GND 接點不使用|不在|不在|

## 口徑

- F2：轉人工的 3 題確認事實錯誤數；「新增」看兩件事：未轉題回覆與輸入相同、轉人工回覆表外只有固定句。語料與 PDF 的差異不在內。
- F3：四張指定表、14 個映射分段、E4 100 列、四題指定題。
- F6a：不經 `hr.apply()` 與 `hr.citations()`，由 `mvp4.answer()` 重核 `llm_raw`，用模型自己寫的段號直接呼叫 `hr.bind()`；綁定函式本身是共用的。
- F8：頁級估計。轉人工要 gold 登記且附表涵蓋該頁，或同文件另一語言版的對應章節；未轉題沿用舊評分；未評題不進分母。以盲評定案。
- F9：開關關與存檔相同、開關開未觸發題與輸入相同、716 個 prompt 雜湊不變（另 12 題沒有呼叫模型）。
- `equivalent()` 的 pin 分支在 v2 用不到，屬比對規則，沒有動。

## 登記冊

規則 v2，chunks SHA256 `3c1f3c6e4ac60f7f1a4a8f2011ec8482763f2ed084fdbe64dcd351f685eac6a7`。125 張表，2057/12309 列（16.71%，上限 35%）。其中 71 張只因站號／局號名稱列而登記（例如 Modbus 訊息格式表）。

|類別|表|列|
|---|---|---|
|dip|90|400|
|pdo|31|1523|
|note|10|450|

v1 重建：`build_hr.py --version 1 --out PATH` 的 SHA256 是 `f8e8d9d94a783b7390ad056082b142b3fbfb20103734a0831c203ab2da02d513`，與換版前的 `hr_registry.json` 逐位元相同。操作員否決、還原 v1 時，`hr.NAMES` 也要加回 `pin` 一行，否則第一題接線腳位會 KeyError。

## 逐題（存檔）

|題號|原狀態|類別|判定|附表文件、節與頁|實引段落|
|---|---|---|---|---|---|
|dc-004|abstain|dip|同頁|canopen-zh s051 p57–57|canopen-zh:CANopen-rev8-20260115:s051:c000|
|dc-015|answer|pdo|同頁|canopen-en s074 p91–91|canopen-en:CANopen-rev8-20260611:s074:c000|
|dc-030|answer|dip|同頁|ev-ss-zh s012 p3–3|ev-ss-zh:SS-01-S0264-rev6.4:s012:c000|
|dd-004|answer|dip|誤轉|ev-um s111 p39–39|ev-um:UM-01-S0271-rev8.2:s111:c000|
|dd-023|answer|note|同頁|canopen-en s057 p62–63|canopen-en:CANopen-rev8-20260611:s057:c000, bvp-com-en:UM-01-S0608-rev1.4:s025:c003|
|dl-001|answer|pdo|同頁|canopen-zh s038 p42–45、canopen-zh s039 p45–48|canopen-zh:CANopen-rev8-20260115:s038:c001|
|dl-002|answer|note,pdo|同頁|canopen-en s061 p68–71、canopen-en s060 p65–68、canopen-en s062 p72–74|canopen-en:CANopen-rev8-20260611:s061:c001|
|dl-003|answer|pdo|同頁|canopen-zh s071 p84–86、canopen-zh s070 p81–84|canopen-zh:CANopen-rev8-20260115:s071:c000|
|dl-009|answer|pdo|同頁|canopen-zh s039 p45–48、canopen-zh s038 p42–45|canopen-zh:CANopen-rev8-20260115:s039:c002|
|dl-012|answer|pdo|同頁|canopen-en s077 p99–101、canopen-en s076 p96–98|canopen-en:CANopen-rev8-20260611:s077:c001|
|dl-013|answer|pdo|同頁|canopen-zh s070 p81–84、canopen-zh s071 p84–86|canopen-zh:CANopen-rev8-20260115:s070:c001|
|dn-008|abstain|pdo|同頁|canopen-zh s039 p45–48、canopen-zh s071 p84–86、canopen-zh s038 p42–45、canopen-zh s070 p81–84|canopen-zh:CANopen-rev8-20260115:s039:c001, canopen-zh:CANopen-rev8-20260115:s071:c001|
|dn-019|answer|note|同頁|canopen-zh s059 p65–66|canopen-zh:CANopen-rev8-20260115:s059:c000|
|do-010|answer|dip|同頁|dev-ss s016 p4–4、dev-ss s015 p4–4|dev-ss:SS-01-S0571-rev1.7:s016:c000|
|do-017|answer|dip|同頁|ev-ss-zh s018 p5–5、ev-com-en s001 p2–2|ev-ss-zh:SS-01-S0264-rev6.4:s018:c000, ev-com-en:UM-01-S0547-rev1.1:s001:c000, ev-com-en:UM-01-S0547-rev1.1:s001:c001|
|do-018|answer|dip|同頁|ev-com-en s001 p2–2|ev-com-en:UM-01-S0547-rev1.1:s001:c000|
|do-021|answer|pdo|同頁|canopen-zh s038 p42–45、canopen-zh s039 p45–48|canopen-zh:CANopen-rev8-20260115:s038:c001|
|do-022|answer|pdo|同頁|canopen-zh s038 p42–45、canopen-zh s039 p45–48|canopen-zh:CANopen-rev8-20260115:s038:c002|
|do-023|answer|pdo|同頁|canopen-zh s039 p45–48、canopen-zh s038 p42–45|canopen-zh:CANopen-rev8-20260115:s039:c000, canopen-zh:CANopen-rev8-20260115:s039:c001|
|do-024|answer|note,pdo|同頁|canopen-en s061 p68–71、canopen-en s060 p65–68、canopen-en s062 p72–74|canopen-en:CANopen-rev8-20260611:s061:c002|
|do-028|answer|pdo|同頁|canopen-zh s070 p81–84、canopen-zh s071 p84–86|canopen-zh:CANopen-rev8-20260115:s070:c000|
|do-029|answer|pdo|同頁|canopen-zh s038 p42–45、canopen-zh s039 p45–48|canopen-zh:CANopen-rev8-20260115:s038:c000|
|dp-011|answer|pdo|同頁|canopen-zh s038 p42–45、canopen-zh s039 p45–48|canopen-zh:CANopen-rev8-20260115:s038:c000|
|dp-017|answer|note|中英對應|canopen-en s057 p62–63|canopen-en:CANopen-rev8-20260611:s057:c000|
|dp-018|answer|note,pdo|中英對應|canopen-en s061 p68–71、canopen-en s060 p65–68、canopen-en s062 p72–74|canopen-en:CANopen-rev8-20260611:s061:c000|
|dp-019|answer|note,pdo|未涵蓋|canopen-en s060 p65–68、canopen-en s061 p68–71|canopen-en:CANopen-rev8-20260611:s060:c000|
|dp-022|answer|pdo|同頁|canopen-zh s071 p84–86、canopen-zh s070 p81–84|canopen-zh:CANopen-rev8-20260115:s071:c000|
|dp-024|answer|pdo|同頁|canopen-zh s077 p93–96、canopen-zh s077 p96–98|canopen-zh:CANopen-rev8-20260115:s077:c000|
|dp-025|answer|pdo|中英對應|canopen-en s075 p91–94、canopen-en s075 p94–96|canopen-en:CANopen-rev8-20260611:s075:c003|
|dp-026|abstain|pdo|同頁|canopen-zh s079 p101–103、canopen-zh s078 p98–101|canopen-zh:CANopen-rev8-20260115:s079:c002|
|dp-047|answer|pdo|中英對應|canopen-zh s039 p45–48、canopen-zh s038 p42–45|canopen-zh:CANopen-rev8-20260115:s039:c000|
|dp-049|answer|note|中英對應|canopen-zh s064 p75–77、canopen-zh s063 p71–74、canopen-zh s065 p77–77|canopen-zh:CANopen-rev8-20260115:s064:c001|
|ds2-001|answer|dip|同頁|dev-ss s015 p4–4、dev-ss s016 p4–4|dev-ss:SS-01-S0571-rev1.7:s015:c000|
|ds2-007|answer|dip|同頁|canopen-zh s051 p57–57|canopen-zh:CANopen-rev8-20260115:s051:c000|
|ds2-008|answer|pdo|同頁|canopen-zh s039 p45–48、canopen-zh s038 p42–45|canopen-zh:CANopen-rev8-20260115:s039:c000|
|ds2-009|answer|pdo|同頁|canopen-zh s038 p42–45、canopen-zh s039 p45–48|canopen-zh:CANopen-rev8-20260115:s038:c001|
|ds2-042|answer|note|同頁|canopen-en s057 p62–63|canopen-en:CANopen-rev8-20260611:s057:c000|
|dt-007|answer|note|同頁|canopen-en s057 p62–63|canopen-en:CANopen-rev8-20260611:s057:c000|
|dt-022|answer|pdo|同頁|canopen-zh s038 p42–45、canopen-zh s039 p45–48|canopen-zh:CANopen-rev8-20260115:s038:c001, canopen-zh:CANopen-rev8-20260115:s039:c001|
|dt-023|answer|dip|同頁|ev-com-en s001 p2–2|ev-com-en:UM-01-S0547-rev1.1:s001:c000|
|dt-024|answer|dip|同頁|ev-com-en s001 p2–2|ev-com-en:UM-01-S0547-rev1.1:s001:c000|
|g3d-014|answer|dip|同頁|ev-ss-zh s012 p3–3|ev-ss-zh:SS-01-S0264-rev6.4:s012:c000, ev-ss-zh:SS-01-S0264-rev6.4:s007:c000|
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
|mvp3-081|answer|dip|誤轉|dev-com-en s011 p7–7、dev-com-en s011 p7–7、dev-com-en s012 p8–8、dev-com-en s012 p8–8|dev-com-en:UM-01-S0605-rev1.0:s011:c000|
|mvp3-138|answer|dip|同頁|ev-ss-zh s012 p3–3|ev-ss-zh:SS-01-S0264-rev6.4:s012:c000|
|mvp3-144|answer|dip|誤轉|ev-ss-zh s012 p3–3|ev-ss-zh:SS-01-S0264-rev6.4:s012:c000|
|rq-019|answer|dip|同頁|dev-um-zh s007 p5–6|dev-um-zh:UM-01-S0700-rev1.7:s007:c001|
|dn-017|answer||漏轉||canopen-zh:CANopen-rev8-20260115:s053:c000|
|dn-018|answer||漏轉||canopen-zh:CANopen-rev8-20260115:s067:c000|
|dn-020|answer||漏轉||canopen-zh:CANopen-rev8-20260115:s072:c000|
|dn-021|answer||漏轉||canopen-zh:CANopen-rev8-20260115:s072:c001|
|ds2-012|answer||漏轉||cia402:CIA402-rev1-20260918:s113:c000|
|ds3-014|answer||漏轉||ev-um:UM-01-S0271-rev8.2:s017:c000|

## 盲評包

`judge_pack.jsonl` 65 則：轉人工 59＋K1 改變 7，重複 1（dc-004）只列一次。回覆取自合併設定，順序種子 20261219；分組在 `judge_key.json`，不給評審。欄位照 E 盲評檔（只有一則回覆，欄名 R1）。轉人工回覆中 43 則至少有一張附表、36 則所有附表，因超過 30 列或 2,500 字而依規格只印標題、表頭、列數與頁碼；評審在回覆裡看不到答案列，要用頁碼對 gold 判斷。靠中英對應才算涵蓋的 7 題中，7 題附表的文件不在答案鍵的 gold 裡（dp-017、dp-018、dp-025、dp-047、dp-049、g4d-030、ls-026），評審無法只憑盲評包確認。E 盲評檔的 reference 在 1,500 字截斷，本包沒有截斷。

## PDF 抽核清單 v2（待 Claude 看圖）

種子 20261217。未登記樣本：表內、前五後四行或章節有 dip、pdo、note 標記而未登記的表；「類」欄是附近出現的標記。允許誤判 ≤1/60，必含 0 漏。
表外圖文有撥碼標記的 9 段（只報告）。

### 登記（30）

|文件|PDF|頁|表序|標題|類|
|---|---|---|---|---|---|
|bvp-com-en|BVP-COM-EN_UM-01-S0608.pdf|34–34|45|4.8.1 Continuous (speed) operation|dip|
|dev-com-en|DEV-COM-EN_UM-01-S0605.pdf|37–37|46|4.8.1 Continuous (speed) operation|dip|
|canopen-en|DEXMART CANopen -v8-20260611.pdf|96–98|91|16.2 2. CiA 402 EtherCAT PDO Mapping|pdo|
|canopen-zh|DEXMART CANopen 說明-v8-20260115.pdf|71–74|76|13.2.2.2 The PDO Mapping list when parameter 09-26 CANOpen PDO Mapping = 1|note,pdo|
|ev-ss-zh|EV-SpecSheet_SS-01-S0264.pdf|3–3|5|共通規格|dip|
|bvp-com-en|BVP-COM-EN_UM-01-S0608.pdf|9–9|17|2.3.3 Writing to multiple holding registers (10h)|dip|
|canopen-en|DEXMART CANopen -v8-20260611.pdf|78–81|82|14.2.2.1 When parameter 09-26 CANOpen PDO Mapping selection = 0, the PDO Mapping is as follows:|pdo|
|canopen-zh|DEXMART CANopen 說明-v8-20260115.pdf|65–66|73|13.1 General communication objects|note|
|bvp-com-en|BVP-COM-EN_UM-01-S0608.pdf|45–45|65|5.9 Multi-drive lite message examples|dip|
|ev-com-en|EV-Communication-Manual-EN_UM-01-S0547.pdf|8–8|17|2.3.2 Writing to a holding register (06h)|dip|
|bvp-com-en|BVP-COM-EN_UM-01-S0608.pdf|8–8|14|2.3.2 Writing to a holding register (06h)|dip|
|canopen-en|DEXMART CANopen -v8-20260611.pdf|94–96|90|16.1 1. MultiCMD PDO Mapping|pdo|
|bvp-com-en|BVP-COM-EN_UM-01-S0608.pdf|8–8|15|2.3.2 Writing to a holding register (06h)|dip|
|ev-com-en|EV-Communication-Manual-EN_UM-01-S0547.pdf|29–29|51|4.9.1 Continuous (speed) operation|dip|
|ev-com-en|EV-Communication-Manual-EN_UM-01-S0547.pdf|28–28|49|4.9.1 Continuous (speed) operation|dip|
|bvp-com-en|BVP-COM-EN_UM-01-S0608.pdf|34–34|43|4.8.1 Continuous (speed) operation|dip|
|canopen-zh|DEXMART CANopen 說明-v8-20260115.pdf|57–57|68|11 DEV CAN ID|dip|
|dev-com-en|DEV-COM-EN_UM-01-S0605.pdf|7–7|12|2.3.1 Read holding register (03h)|dip|
|canopen-zh|DEXMART CANopen 說明-v8-20260115.pdf|68–71|75|13.2.2.1 The PDO Mapping list when parameter 09-26 CANOpen PDO Mapping = 0|note,pdo|
|dev-com-en|DEV-COM-EN_UM-01-S0605.pdf|8–8|14|2.3.2 Writing to a holding register (06h)|dip|
|dev-com-en|DEV-COM-EN_UM-01-S0605.pdf|36–36|42|4.8.1 Continuous (speed) operation|dip|
|canopen-en|DEXMART CANopen -v8-20260611.pdf|72–74|78|13.3 Modbus Register Mapping|note|
|ev-com-en|EV-Communication-Manual-EN_UM-01-S0547.pdf|30–30|54|4.9.2 Positioning operation|dip|
|ev-com-en|EV-Communication-Manual-EN_UM-01-S0547.pdf|28–28|50|4.9.1 Continuous (speed) operation|dip|
|canopen-en|DEXMART CANopen -v8-20260611.pdf|60–61|73|12.4 Multi-CMD Mapping (Multi-drive / Multi-drive Lite)|pdo|
|ev-com-en|EV-Communication-Manual-EN_UM-01-S0547.pdf|6–6|11|2.2.3 Exception response|dip|
|ev-com-en|EV-Communication-Manual-EN_UM-01-S0547.pdf|7–7|14|2.3.1 Read holding register (03h)|dip|
|bvp-com-en|BVP-COM-EN_UM-01-S0608.pdf|36–36|49|4.8.2 Positioning operation|dip|
|ev-ss-zh|EV-SpecSheet_SS-01-S0264.pdf|7–7|20|輸入外部電源 SOURCE 連接|dip|
|canopen-zh|DEXMART CANopen 說明-v8-20260115.pdf|96–98|89|16.1 1. MultiCMD PDO Mapping|pdo|

### 附近有標記，未登記（30）

|文件|PDF|頁|表序|標題|類|
|---|---|---|---|---|---|
|bvp-com-en|BVP-COM-EN_UM-01-S0608.pdf|4–4|1|2.1 Query message|dip|
|canopen-en|DEXMART CANopen -v8-20260611.pdf|56–58|71|12.2.1 PDO Setting|pdo|
|canopen-en|DEXMART CANopen -v8-20260611.pdf|55–56|70|12.1 General Communication Objects|pdo|
|canopen-en|DEXMART CANopen -v8-20260611.pdf|37–38|45|9.1 General Communication Objects|pdo|
|canopen-en|DEXMART CANopen -v8-20260611.pdf|34–35|42|8.1.2 Communication Profile Area|pdo|
|canopen-zh|DEXMART CANopen 說明-v8-20260115.pdf|9–10|5|3 Pre-defined CAN-IDs|dip|
|dev-com-zh|DEV-通訊手冊_UM-01-S0577.pdf|41–42|57|5.8 Multi-drive lite 應答信息格式 (42h, 43h)|dip|
|ev-com-en|EV-Communication-Manual-EN_UM-01-S0547.pdf|5–5|7|2.2.3 Exception response|dip|
|ev-com-en|EV-Communication-Manual-EN_UM-01-S0547.pdf|4–4|3|2.1 Query message|dip|
|bvp-com-zh|BVP-通訊手冊_UM-01-S0604.pdf|34–34|40|4.6 Multi-drive 應答信息格式 (66h, 67h)|dip|
|dev-com-zh|DEV-通訊手冊_UM-01-S0577.pdf|41–41|56|5.8 Multi-drive lite 應答信息格式 (42h, 43h)|dip|
|lc1-com|LC1-通訊手冊_UM-01-S0702.pdf|30–30|55|5.3.1 讀取暫存器(FC03h)|pdo|
|bvp-com-en|BVP-COM-EN_UM-01-S0608.pdf|5–5|5|2.2.2 No response|dip|
|ev-um|EV-UserManual_UM-01-S0271.pdf|37–37|91|8.5. Multi-drive Lite 應答信息格式 (FC 42h, 43h)|dip|
|dev-com-en|DEV-COM-EN_UM-01-S0605.pdf|4–4|1|2.1 Query message|dip|
|ev-um|EV-UserManual_UM-01-S0271.pdf|37–37|92|8.5. Multi-drive Lite 應答信息格式 (FC 42h, 43h)|dip|
|ev-um|EV-UserManual_UM-01-S0271.pdf|30–30|74|7.8. Multi-Drive 應答信息格式 (FC 66h, 67h)|dip|
|dev-com-zh|DEV-通訊手冊_UM-01-S0577.pdf|39–40|53|5.5 Multi-drive lite 詢問信息格式 (41h)|dip|
|ev-com-en|EV-Communication-Manual-EN_UM-01-S0547.pdf|5–5|6|2.2.2 No response|dip|
|bvp-com-zh|BVP-通訊手冊_UM-01-S0604.pdf|33–33|39|4.5 Multi-drive 詢問信息格式 (65h)|dip|
|canopen-en|DEXMART CANopen -v8-20260611.pdf|75–76|80|14.1 General Communication Objects|pdo|
|canopen-zh|DEXMART CANopen 說明-v8-20260115.pdf|61–63|71|12.3 Modbus Register 對應|pdo|
|lc1-com|LC1-通訊手冊_UM-01-S0702.pdf|31–31|57|5.4 Multi-drive 2.0 寫入信息格式|pdo|
|dev-com-zh|DEV-通訊手冊_UM-01-S0577.pdf|28–29|35|3.4.7 通訊參數|dip,pdo|
|ev-com-en|EV-Communication-Manual-EN_UM-01-S0547.pdf|4–4|2|2.1 Query message|dip|
|canopen-en|DEXMART CANopen -v8-20260611.pdf|84–85|84|14.3 Modbus Register Mapping|pdo|
|canopen-zh|DEXMART CANopen 說明-v8-20260115.pdf|59–61|70|12.2.1 PDO Setting|pdo|
|bvp-com-en|BVP-COM-EN_UM-01-S0608.pdf|26–28|36|3.4.7 Communication parameters|dip,pdo|
|canopen-en|DEXMART CANopen -v8-20260611.pdf|38–40|46|9.2.1 PDO Setting|pdo|
|lc1-com|LC1-通訊手冊_UM-01-S0702.pdf|25–25|43|4.8 Multi-drive lite 應答信息格式 (42h, 43h)|dip|

## 測試

`DEXRAG_MVP=3 PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 PYTHONPATH=/usr/lib/python3/dist-packages /data/Dexmart/rag/.venv/bin/python -m pytest --ignore=deploy --ignore=archive -q --tb=no --continue-on-collection-errors`

新增失敗：無。消失的失敗：無。

先寫測試：換登記冊之前，`test_pin_table_is_answered`（ls-006 仍被轉人工，KeyError pin）與 `test_registry_versions`（version 1）失敗，換成 v2 後通過。
`hr.py` 除了 `NAMES`，另把 `bind()` 拆成 `source_rows()` 加登記冊篩選，供 F6b 列出未登記的實引列；判定不變。
`test_fact2_gpu.py` 的 deadline 測試時好時壞：本次改動前後都失敗，K1 的紀錄有一次通過（63 failed）。

### 改動前（K1 之後、H1b 之前）

64 failed, 1031 passed, 3 skipped, 20 errors, 743 subtests passed in 148.66s (0:02:28)

```
ERROR demo/test_demo.py::TestDemo::test_ask_dev_pass_question_matches_run12
ERROR demo/test_demo.py::TestDemo::test_ask_no_product_returns_clarify
ERROR demo/test_demo.py::TestDemo::test_ask_overlong_question_refused
ERROR demo/test_demo.py::TestDemo::test_clarify_followup_always_joins_the_reply
ERROR demo/test_demo.py::TestDemo::test_general_mode_matches_the_default_path
ERROR demo/test_demo.py::TestDemo::test_get_routes
ERROR demo/test_demo.py::TestDemo::test_inferred_followup_joins_only_a_product_and_filler
ERROR demo/test_demo.py::TestDemo::test_inferred_followup_with_a_new_question_does_not_join
ERROR demo/test_demo.py::TestDemo::test_real_path
ERROR demo/test_demo.py::TestDemo::test_reason_environment_still_forces_reasoning_for_general_requests
ERROR demo/test_demo.py::TestDemo::test_replay_llm
ERROR demo/test_demo.py::TestDemo::test_resolved_pending_question_is_length_checked
ERROR demo/test_demo.py::TestDemo::test_retrieval_markers_do_not_leak_between_requests
ERROR demo/test_demo.py::TestDemo::test_think_mode_keeps_operator_enabled_thinking
ERROR demo/test_demo.py::TestDemo::test_think_mode_routes_to_reason_with_graph2_for_one_request
ERROR eval/run2/test_s5.py
ERROR test_answer_check.py
ERROR test_llm1.py
ERROR test_package.py
ERROR test_package2.py
FAILED eval/fact2/test_count_errors.py::OfflineCounter::test_ablation_removes_only_neighbouring_line_path
FAILED eval/fact2/test_count_errors.py::OfflineCounter::test_numeric_screen_preserves_sign_and_equates_hex
FAILED eval/fact2/test_count_errors.py::OfflineCounter::test_other_acceptance_paths_survive_ablation
FAILED eval/fact2/test_count_errors.py::OfflineCounter::test_prose_supplement_is_not_a_different_table_row
FAILED eval/fact2/test_count_errors.py::OfflineCounter::test_rejections_are_preserved
FAILED eval/fact2/test_count_errors.py::OfflineCounter::test_row_association_and_split_row_continuation
FAILED eval/fact2/test_count_errors.py::OfflineCounter::test_sealed_exception_never_emits_input_details
FAILED eval/fact2/test_count_errors.py::OfflineCounter::test_twins_require_same_product_and_two_languages
FAILED eval/fact3/test_fact3.py::Evidence::test_dc24v_still_requires_numeric_support
FAILED eval/fact3/test_fact3.py::Evidence::test_different_tables_and_header_rows_stay_allowed
FAILED eval/fact3/test_fact3.py::Evidence::test_full_recheck_applies_losses_and_equal_count_swap
FAILED eval/fact3/test_fact3.py::Evidence::test_hex_and_equal_hex_fallback_remain
FAILED eval/fact3/test_fact3.py::Evidence::test_identifier_digits_are_not_numbers
FAILED eval/fact3/test_fact3.py::Evidence::test_page_break_repeated_header_continues_table
FAILED eval/fact3/test_fact3.py::Evidence::test_prose_quote_can_borrow_other_table_number
FAILED eval/fact3/test_fact3.py::Evidence::test_same_logical_row_across_pages_is_allowed
FAILED eval/fact3/test_fact3.py::Evidence::test_same_table_across_chunks_cannot_supply_number
FAILED eval/fact3/test_fact3.py::Evidence::test_same_table_other_row_cannot_supply_number
FAILED eval/fact3/test_fact3.py::Evidence::test_x5_does_not_need_other_row_voltage
FAILED eval/fact3/test_fact3.py::PublicRegression::test_dev138_previous_row_is_forbidden_but_correct_row_supports_claim
FAILED eval/fact4/test_tools.py::test_current_corpus_counts
FAILED eval/flow1/test_flow1.py::TestSealedSets::test_run_refuses_a_missing_file_before_the_engine_loads_and_sets_needs_flow
FAILED eval/proto_nonanswer/test_proto_f2.py::F2::test_differs_on_named_only
FAILED eval/proto_nonanswer/test_proto_f3.py::F3::test_off_product_off
FAILED test_fact2_gpu.py::HostHelpers::test_script_deadline_stops_live_and_keeps_official_batch
FAILED test_llm1_host.py::test_cmd_pack_check_v6_needs_the_committed_freeze
FAILED test_llm1_host.py::test_estimate_bounds_from_id_requests
FAILED test_llm1_host.py::test_estimate_upper_bound
FAILED test_llm1_host.py::test_estimate_v6_guarded_with_bounds
FAILED test_llm1_host.py::test_keys_match_llm1
FAILED test_llm1_host.py::test_latency_wiring_with_stubs
FAILED test_llm1_host.py::test_v6_paths_match_llm1
FAILED test_lookup.py::Eligible::test_file_reproduces
FAILED test_lookup.py::Item7::test_a
FAILED test_lookup.py::Item7::test_b
FAILED test_lookup.py::Item7::test_c
FAILED test_lookup.py::Item7::test_clean
FAILED test_lookup.py::Item7::test_d
FAILED test_lookup.py::Item7::test_f
FAILED test_lookup.py::Item7::test_g_stale_load
FAILED test_lookup.py::Item7::test_stored_index_matches_rebuild
FAILED test_lookup.py::Matching::test_area_rows_never_match
FAILED test_lookup.py::Matching::test_labels_and_no_derived_number
FAILED test_lookup.py::Matching::test_no_record
FAILED test_lookup.py::Matching::test_order_cia402_overview_first
FAILED test_lookup.py::Matching::test_range_only_without_exact
FAILED test_lookup.py::Matching::test_round_robin_and_caps
FAILED test_lookup.py::Matching::test_value_conflict_6071
FAILED test_lookup.py::Parser::test_context_rows_and_area_rows
FAILED test_lookup.py::Parser::test_continued_table_cites_own_chunk
FAILED test_lookup.py::Parser::test_ellipsis_not_expanded
FAILED test_lookup.py::Parser::test_escaped_pipe_kept
FAILED test_lookup.py::Parser::test_lookup11_merged_header_split
FAILED test_lookup.py::Parser::test_merged_cell_value_cells_whole
FAILED test_lookup.py::Parser::test_overlap_dedupe
FAILED test_lookup.py::Sealed::test_no_sealed_path
FAILED test_lookup.py::SpotSample::test_strata_and_merged
FAILED test_verify_v3.py::test_fig_block_id_and_shape
FAILED test_verify_v3.py::test_fig_near_miss_values
FAILED test_verify_v3.py::test_planted_fig_block
FAILED test_verify_v3.py::test_planted_table_cell
FAILED test_verify_v3.py::test_regression_v2_sources[bvp]
FAILED test_verify_v3.py::test_regression_v2_sources[dev]
FAILED test_verify_v3.py::test_regression_v2_sources[ev]
```

### 改動後

64 failed, 1033 passed, 3 skipped, 20 errors, 743 subtests passed in 165.62s (0:02:45)

```
ERROR demo/test_demo.py::TestDemo::test_ask_dev_pass_question_matches_run12
ERROR demo/test_demo.py::TestDemo::test_ask_no_product_returns_clarify
ERROR demo/test_demo.py::TestDemo::test_ask_overlong_question_refused
ERROR demo/test_demo.py::TestDemo::test_clarify_followup_always_joins_the_reply
ERROR demo/test_demo.py::TestDemo::test_general_mode_matches_the_default_path
ERROR demo/test_demo.py::TestDemo::test_get_routes
ERROR demo/test_demo.py::TestDemo::test_inferred_followup_joins_only_a_product_and_filler
ERROR demo/test_demo.py::TestDemo::test_inferred_followup_with_a_new_question_does_not_join
ERROR demo/test_demo.py::TestDemo::test_real_path
ERROR demo/test_demo.py::TestDemo::test_reason_environment_still_forces_reasoning_for_general_requests
ERROR demo/test_demo.py::TestDemo::test_replay_llm
ERROR demo/test_demo.py::TestDemo::test_resolved_pending_question_is_length_checked
ERROR demo/test_demo.py::TestDemo::test_retrieval_markers_do_not_leak_between_requests
ERROR demo/test_demo.py::TestDemo::test_think_mode_keeps_operator_enabled_thinking
ERROR demo/test_demo.py::TestDemo::test_think_mode_routes_to_reason_with_graph2_for_one_request
ERROR eval/run2/test_s5.py
ERROR test_answer_check.py
ERROR test_llm1.py
ERROR test_package.py
ERROR test_package2.py
FAILED eval/fact2/test_count_errors.py::OfflineCounter::test_ablation_removes_only_neighbouring_line_path
FAILED eval/fact2/test_count_errors.py::OfflineCounter::test_numeric_screen_preserves_sign_and_equates_hex
FAILED eval/fact2/test_count_errors.py::OfflineCounter::test_other_acceptance_paths_survive_ablation
FAILED eval/fact2/test_count_errors.py::OfflineCounter::test_prose_supplement_is_not_a_different_table_row
FAILED eval/fact2/test_count_errors.py::OfflineCounter::test_rejections_are_preserved
FAILED eval/fact2/test_count_errors.py::OfflineCounter::test_row_association_and_split_row_continuation
FAILED eval/fact2/test_count_errors.py::OfflineCounter::test_sealed_exception_never_emits_input_details
FAILED eval/fact2/test_count_errors.py::OfflineCounter::test_twins_require_same_product_and_two_languages
FAILED eval/fact3/test_fact3.py::Evidence::test_dc24v_still_requires_numeric_support
FAILED eval/fact3/test_fact3.py::Evidence::test_different_tables_and_header_rows_stay_allowed
FAILED eval/fact3/test_fact3.py::Evidence::test_full_recheck_applies_losses_and_equal_count_swap
FAILED eval/fact3/test_fact3.py::Evidence::test_hex_and_equal_hex_fallback_remain
FAILED eval/fact3/test_fact3.py::Evidence::test_identifier_digits_are_not_numbers
FAILED eval/fact3/test_fact3.py::Evidence::test_page_break_repeated_header_continues_table
FAILED eval/fact3/test_fact3.py::Evidence::test_prose_quote_can_borrow_other_table_number
FAILED eval/fact3/test_fact3.py::Evidence::test_same_logical_row_across_pages_is_allowed
FAILED eval/fact3/test_fact3.py::Evidence::test_same_table_across_chunks_cannot_supply_number
FAILED eval/fact3/test_fact3.py::Evidence::test_same_table_other_row_cannot_supply_number
FAILED eval/fact3/test_fact3.py::Evidence::test_x5_does_not_need_other_row_voltage
FAILED eval/fact3/test_fact3.py::PublicRegression::test_dev138_previous_row_is_forbidden_but_correct_row_supports_claim
FAILED eval/fact4/test_tools.py::test_current_corpus_counts
FAILED eval/flow1/test_flow1.py::TestSealedSets::test_run_refuses_a_missing_file_before_the_engine_loads_and_sets_needs_flow
FAILED eval/proto_nonanswer/test_proto_f2.py::F2::test_differs_on_named_only
FAILED eval/proto_nonanswer/test_proto_f3.py::F3::test_off_product_off
FAILED test_fact2_gpu.py::HostHelpers::test_script_deadline_stops_live_and_keeps_official_batch
FAILED test_llm1_host.py::test_cmd_pack_check_v6_needs_the_committed_freeze
FAILED test_llm1_host.py::test_estimate_bounds_from_id_requests
FAILED test_llm1_host.py::test_estimate_upper_bound
FAILED test_llm1_host.py::test_estimate_v6_guarded_with_bounds
FAILED test_llm1_host.py::test_keys_match_llm1
FAILED test_llm1_host.py::test_latency_wiring_with_stubs
FAILED test_llm1_host.py::test_v6_paths_match_llm1
FAILED test_lookup.py::Eligible::test_file_reproduces
FAILED test_lookup.py::Item7::test_a
FAILED test_lookup.py::Item7::test_b
FAILED test_lookup.py::Item7::test_c
FAILED test_lookup.py::Item7::test_clean
FAILED test_lookup.py::Item7::test_d
FAILED test_lookup.py::Item7::test_f
FAILED test_lookup.py::Item7::test_g_stale_load
FAILED test_lookup.py::Item7::test_stored_index_matches_rebuild
FAILED test_lookup.py::Matching::test_area_rows_never_match
FAILED test_lookup.py::Matching::test_labels_and_no_derived_number
FAILED test_lookup.py::Matching::test_no_record
FAILED test_lookup.py::Matching::test_order_cia402_overview_first
FAILED test_lookup.py::Matching::test_range_only_without_exact
FAILED test_lookup.py::Matching::test_round_robin_and_caps
FAILED test_lookup.py::Matching::test_value_conflict_6071
FAILED test_lookup.py::Parser::test_context_rows_and_area_rows
FAILED test_lookup.py::Parser::test_continued_table_cites_own_chunk
FAILED test_lookup.py::Parser::test_ellipsis_not_expanded
FAILED test_lookup.py::Parser::test_escaped_pipe_kept
FAILED test_lookup.py::Parser::test_lookup11_merged_header_split
FAILED test_lookup.py::Parser::test_merged_cell_value_cells_whole
FAILED test_lookup.py::Parser::test_overlap_dedupe
FAILED test_lookup.py::Sealed::test_no_sealed_path
FAILED test_lookup.py::SpotSample::test_strata_and_merged
FAILED test_verify_v3.py::test_fig_block_id_and_shape
FAILED test_verify_v3.py::test_fig_near_miss_values
FAILED test_verify_v3.py::test_planted_fig_block
FAILED test_verify_v3.py::test_planted_table_cell
FAILED test_verify_v3.py::test_regression_v2_sources[bvp]
FAILED test_verify_v3.py::test_regression_v2_sources[dev]
FAILED test_verify_v3.py::test_regression_v2_sources[ev]
```
