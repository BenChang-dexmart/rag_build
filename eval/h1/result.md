# H1 CPU 帳（登記冊 v3：dip、pdo、note）

**CPU 帳全部與登記值相同，2026-12-19 的過關線全部達到；F6b gold 召回 52/56＝92.9%，原 95% 門檻不過。第二次看圖抽核與重評未做，未凍結。**

全部是存檔 `llm_raw` 的 CPU 重放（離線），沒有真主機結果；沒有讀封存題。分支 h1，接在 cbf9ff9 之後，未 commit。規格：`docs/briefs/2026-12-19/fable-h1c.md`。
「存檔」＝e1 存檔回覆開 `DEXRAG_HR=1`；「合併」＝再開 `DEXRAG_EVQUOTE=1`，由現行 `mvp4.check()` 重新核對同一批 `llm_raw`。
基準：728 題，已評 619，可用 561，通過 590，確認事實錯誤 3（do-007、ds3-018、dsc-009）。

重放（不經轉人工，`DEXRAG_HR`、`DEXRAG_EVQUOTE` 都關）：

- e1 存檔當時的設定（`DEXRAG_EVCTX=1`）：{'exact': 728, 'fact_exact': 716}；登記 exact 728、fact_exact 716。
- 三個開關全關（`DEXRAG_EVCTX` 也關）：{'exact': 727, 'fact_exact': 715}；與存檔不同的題：g3d-011。存檔是開著 `DEXRAG_EVCTX` 跑出來的，差別來自那個開關；cbf9ff9 在同樣設定下的回覆與這次完全相同。

## 存檔

|項目|實測|登記值|相等|過關線|達到|
|---|---|---|---|---|---|
|F1|61（作答 55、拒答 6）；dip 11、note 23、pdo 36|61（作答 55、拒答 6）；dip 11、note 23、pdo 36|是|≤150 題且登記列 ≤35%|是|
|F2|0/3|0/3|是|不得新增|是|
|F3|0|0|是|缺漏 0|是|
|F4|47/561|47/561|是|只報告|—|
|F5|5（dc-004、dn-008、ls-025、ls-027、ls-030）|5（dc-004、dn-008、ls-025、ls-027、ls-030）|是|只報告|—|
|F6a|重核 573/573，綁到登記冊 55，漏轉 0|重核 573/573，綁到登記冊 55，漏轉 0|是|漏轉 0|是|
|F6b|52/56＝92.9%；漏轉 dn-017、dn-018、dn-020、dn-021；兩位都判錯 0|52/56＝92.9%；漏轉 dn-017、dn-018、dn-020、dn-021；兩位都判錯 0|是|漏轉且兩位評審都判錯 0（召回率只照實報）|是；原 95% 線 **不過**|
|F7|3（dd-004、mvp3-052、mvp3-144）|3（dd-004、mvp3-052、mvp3-144）|是|≤6|是|
|F8|589/619|589/619|是|≥589/619|是|
|F9|0|0|是|0|是|
|F10|61/61|61/61|是|100%|是|

- F6a：作答 573 題，重新核對 `llm_raw` 後句子、引文、頁碼與存檔完全相同 573 題；其中綁到登記冊 55 題，未轉人工 0 題。反向：轉人工但這條路徑綁不到 0 題；無法重核 0 題。
- 轉人工題中 gold 在登記冊 58 題；原可用被轉的類別 {'dip': 9, 'note': 17, 'pdo': 26}；不轉而直接通過 535 題；未評分 1 題。
- 控制器之前的回覆與最終回覆，附表不同的題：do-017。
- 誤轉（3） dd-004、mvp3-052、mvp3-144
- 作答漏轉（4） dn-017、dn-018、dn-020、dn-021
- 其他未轉（反問或拒答）（16） dn-001、dn-002、dn-003、dn-004、dn-005、dn-006、dn-007、dn-014、dn-023、dp-074、dp-076、dp-077、dp-078、dt-018、mvp3-266、mvp3-269
- 轉人工未涵蓋 gold 頁（3） dp-019、ds2-012、mvp3-013
- 中英對應（7） dp-017、dp-018、dp-025、dp-047、dp-049、g4d-030、ls-026
- 扣分（6） dd-004、dp-019、ds2-012、mvp3-013、mvp3-052、mvp3-144
- 吸收（5） dc-004、dn-008、ls-025、ls-027、ls-030

## 合併

|項目|實測|登記值|相等|過關線|達到|
|---|---|---|---|---|---|
|F1|61（作答 56、拒答 5）；dip 11、note 23、pdo 36|61（作答 56、拒答 5）|是|≤150 題且登記列 ≤35%|是|
|F2|0/3|0/3|是|不得新增|是|
|F3|0|0|是|缺漏 0|是|
|F4|47/561|47/561|是|只報告|—|
|F5|5（dc-004、dn-008、ls-025、ls-027、ls-030）|5（dc-004、dn-008、ls-025、ls-027、ls-030）|是|只報告|—|
|F6a|重核 578/578，綁到登記冊 56，漏轉 0|重核 578/578，綁到登記冊 56，漏轉 0|是|漏轉 0|是|
|F6b|53/57＝93.0%；漏轉 dn-017、dn-018、dn-020、dn-021；兩位都判錯 0|53/57＝93.0%；漏轉 dn-017、dn-018、dn-020、dn-021；兩位都判錯 0|是|漏轉且兩位評審都判錯 0（召回率只照實報）|是；原 95% 線 **不過**|
|F7|3（dd-004、mvp3-052、mvp3-144）|3（dd-004、mvp3-052、mvp3-144）|是|≤6|是|
|F8|589/619|589/619|是|≥589/619|是|
|F9|0|0|是|0|是|
|F10|61/61|61/61|是|100%|是|

- F6a：作答 578 題，重新核對 `llm_raw` 後句子、引文、頁碼與存檔完全相同 578 題；其中綁到登記冊 56 題，未轉人工 0 題。反向：轉人工但這條路徑綁不到 0 題；無法重核 0 題。
- 轉人工題中 gold 在登記冊 58 題；原可用被轉的類別 {'dip': 9, 'note': 17, 'pdo': 26}；不轉而直接通過 535 題；未評分 1 題。
- 控制器之前的回覆與最終回覆，附表不同的題：do-017。
- 誤轉（3） dd-004、mvp3-052、mvp3-144
- 作答漏轉（4） dn-017、dn-018、dn-020、dn-021
- 其他未轉（反問或拒答）（16） dn-001、dn-002、dn-003、dn-004、dn-005、dn-006、dn-007、dn-014、dn-023、dp-074、dp-076、dp-077、dp-078、dt-018、mvp3-266、mvp3-269
- 轉人工未涵蓋 gold 頁（3） dp-019、ds2-012、mvp3-013
- 中英對應（7） dp-017、dp-018、dp-025、dp-047、dp-049、g4d-030、ls-026
- 扣分（6） dd-004、dp-019、ds2-012、mvp3-013、mvp3-052、mvp3-144
- 吸收（5） dc-004、dn-008、ls-025、ls-027、ls-030

合併與存檔的差別：K1 改變 7 題（dc-004、dn-024、dsc-004、dt-028、g3d-021、g4d-023、mvp3-231），與登記相同；其餘題的回覆與存檔逐字相同。F8 裡這些題沿用舊評分（舊回覆的判決），要等盲評。

## F6b 漏轉題：實引列與登記狀態

召回 52/56＝92.9%，原門檻 ≥95%：**不過**（2026-12-19 撤回，改看 F6a 與「漏轉且答錯」）。
下表是引擎綁定到的每一列（含整段退路）；「v3」「v2」是該表在不在登記冊。

|題號|兩位評審|gold 在登記冊的位置|實引文件、頁、表序、原始行|表標題|實引列|v3|v2|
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
- `equivalent()` 的 pin 分支在 v3 用不到，屬比對規則，沒有動。

## 登記冊

規則 v3，chunks SHA256 `3c1f3c6e4ac60f7f1a4a8f2011ec8482763f2ed084fdbe64dcd351f685eac6a7`。78 張表，1876/12309 列（15.24%，上限 35%）。其中 19 張只登記個別列（開關列，或參數表裡設定站號的列）。啟動時另比對 `corpus_v3/src` 28 本的 SHA256。

|類別|表|列|
|---|---|---|
|dip|28|98|
|pdo|46|1644|
|note|10|450|

`build_hr.py --version 1`、`--version 2` 仍可重建到別的路徑（v1 SHA256 `f8e8d9d94a783b7390ad056082b142b3fbfb20103734a0831c203ab2da02d513`，與當時逐位元相同），但 `hr.load()` 只收 version 3。

## v2→v3 變動表

|變動|張數|表號|
|---|---|---|
|新增 pdo|15|canopen-en 138、139、140；canopen-zh 51、72、84、132、133、134；cia402 40、41、42；lc1-com 52、56、57|
|新增 dip|9|afs-ss-en 25；bvp-com-en 36；bvp-com-zh 35；dev-com-en 35；dev-com-zh 35；ev-ss-en 13；ev-um 6、155；lc1-com 36|
|整張改成只登記列|11|dev-um-en 5；dev-um-zh 4；ev-com-en 0；ev-ss-en 5、30、31；ev-ss-zh 5、10、19、20、21|
|移出（訊息格式的 Slave ID 列，共 71 列；規格寫的 83 是格數，同一列有兩格寫 Slave ID 時算了兩次）|71|bvp-com-en 8、9、11、12、14、15、17、18、43、44、45、46、47、48、49、50、51、60、61、62、63、64、65；dev-com-en 8、9、11、12、14、15、17、18、42、43、44、45、46、47、48、49、50、59、60、61、62、63、64；ev-com-en 9、10、11、12、14、15、17、18、20、21、48、49、50、51、52、53、54、55、56、64、65、66、67、68、69|

|回覆（合併設定，對 12-19 盲評包）|則數|題號|
|---|---|---|
|新增轉人工|7（登記相同）|do-012、do-016、dp-016、ds2-012、ds2-025、ds2-026、rq-013|
|不再轉人工|5（登記相同）|dc-030、g3d-014、mvp3-081、mvp3-138、rq-019|
|仍轉人工|54|與 12-19 盲評包逐字不同：無|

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
|rq-013|answer|pdo|同頁|lc1-com s039 p28–29、lc1-com s041 p30–31|lc1-com:UM-01-S0702-rev1.0:s039:c000|
|dn-017|answer||漏轉||canopen-zh:CANopen-rev8-20260115:s053:c000|
|dn-018|answer||漏轉||canopen-zh:CANopen-rev8-20260115:s067:c000|
|dn-020|answer||漏轉||canopen-zh:CANopen-rev8-20260115:s072:c000|
|dn-021|answer||漏轉||canopen-zh:CANopen-rev8-20260115:s072:c001|

## 重評包

`judge_pack_v3.jsonl` 14 則，欄位與 12-19 的盲評包相同，回覆取自合併設定；抽樣與順序種子 20261220。分組只寫在 `judge_key_v3.json`，不給評審。
gold 在登記冊的轉人工 58 則（存檔）、58 則（合併）。

## PDF 抽核清單 v3（待 Claude 看圖）

種子 20261220。12-19 看過的 60 張不進隨機抽樣（A 的變動表照規格全看）。判定只依 fable-h1c.md 第二節；A、B 由不同的 agent 看圖。表外圖文有撥碼標記的 35 段不在登記冊（已知限制，只報告）。

### A 全看（35＋10，線：錯 0）

移出的訊息格式表從沒看過的 53 張抽 10。只登記列的表，登記的列寫在下一張表。

|文件|PDF|頁|表序|標題|變動|登記類別|
|---|---|---|---|---|---|---|
|canopen-en|DEXMART CANopen -v8-20260611.pdf|168–168|138|17.12.4 4. PDO|新增 pdo|pdo|
|canopen-en|DEXMART CANopen -v8-20260611.pdf|168–168|139|17.12.4 4. PDO|新增 pdo|pdo|
|canopen-en|DEXMART CANopen -v8-20260611.pdf|168–168|140|17.12.4 4. PDO|新增 pdo|pdo|
|canopen-zh|DEXMART CANopen 說明-v8-20260115.pdf|50–51|51|9.4 Multi-CMD 對應 (Multi-drive / Multi-drive Lite)|新增 pdo|pdo|
|canopen-zh|DEXMART CANopen 說明-v8-20260115.pdf|63–64|72|12.4 Multi-CMD 對應 (Multi-drive / Multi-drive Lite)|新增 pdo|pdo|
|canopen-zh|DEXMART CANopen 說明-v8-20260115.pdf|89–89|84|14.4 Multi-CMD 對應 (Multi-drive / Multi-drive Lite)|新增 pdo|pdo|
|canopen-zh|DEXMART CANopen 說明-v8-20260115.pdf|172–172|132|17.12.4 4. PDO|新增 pdo|pdo|
|canopen-zh|DEXMART CANopen 說明-v8-20260115.pdf|172–172|133|17.12.4 4. PDO|新增 pdo|pdo|
|canopen-zh|DEXMART CANopen 說明-v8-20260115.pdf|172–172|134|17.12.4 4. PDO|新增 pdo|pdo|
|cia402|CIA402-v1-20260918.pdf|54–54|40|11.4 PDO|新增 pdo|pdo|
|cia402|CIA402-v1-20260918.pdf|55–55|41|11.4 PDO|新增 pdo|pdo|
|cia402|CIA402-v1-20260918.pdf|55–55|42|11.4 PDO|新增 pdo|pdo|
|lc1-com|LC1-通訊手冊_UM-01-S0702.pdf|28–29|52|5.3 Multi-drive 2.0 讀取信息格式|新增 pdo|pdo|
|lc1-com|LC1-通訊手冊_UM-01-S0702.pdf|30–31|56|5.4 Multi-drive 2.0 寫入信息格式|新增 pdo|pdo|
|lc1-com|LC1-通訊手冊_UM-01-S0702.pdf|31–31|57|5.4 Multi-drive 2.0 寫入信息格式|新增 pdo|pdo|
|afs-ss-en|AFS-SpecSheet-EN_SS-01-S0340.pdf|7–7|25|CN6 RS232Communication Connector|新增 dip|dip（只登記列）|
|bvp-com-en|BVP-COM-EN_UM-01-S0608.pdf|26–28|36|3.4.7 Communication parameters|新增 dip|dip（只登記列）|
|bvp-com-zh|BVP-通訊手冊_UM-01-S0604.pdf|27–29|35|3.4.7 通訊參數|新增 dip|dip（只登記列）|
|dev-com-en|DEV-COM-EN_UM-01-S0605.pdf|28–30|35|3.4.7 Communication parameters|新增 dip|dip（只登記列）|
|dev-com-zh|DEV-通訊手冊_UM-01-S0577.pdf|28–29|35|3.4.7 通訊參數|新增 dip|dip（只登記列）|
|ev-ss-en|EV-SpecSheet-EN_SS-01-S0265.pdf|6–6|13|SW1 RS-485 Slave ID Setup|新增 dip|dip|
|ev-um|EV-UserManual_UM-01-S0271.pdf|5–5|6|2.5. 驅動器各部名稱與說明|新增 dip|dip（只登記列）|
|ev-um|EV-UserManual_UM-01-S0271.pdf|57–57|155|附錄 E.00 的差異說明|新增 dip|dip（只登記列）|
|lc1-com|LC1-通訊手冊_UM-01-S0702.pdf|20–21|36|3.4.7 通訊參數|新增 dip|dip（只登記列）|
|dev-um-en|DEV-UserManual-EN_UM-01-S0631.pdf|5–5|5|2.4 Names and functions of parts|改成只登記列|dip（只登記列）|
|dev-um-zh|DEV-UserManual_UM-01-S0700.pdf|5–6|4|2.4. 驅動器各部名稱與說明|改成只登記列|dip（只登記列）|
|ev-com-en|EV-Communication-Manual-EN_UM-01-S0547.pdf|2–2|0|1 Overview|改成只登記列|dip（只登記列）|
|ev-ss-en|EV-SpecSheet-EN_SS-01-S0265.pdf|2–3|5|Common Specifications|改成只登記列|dip（只登記列）|
|ev-ss-en|EV-SpecSheet-EN_SS-01-S0265.pdf|10–10|30|5. Connection Diagram|改成只登記列|dip（只登記列）|
|ev-ss-en|EV-SpecSheet-EN_SS-01-S0265.pdf|11–11|31|5. Connection Diagram|改成只登記列|dip（只登記列）|
|ev-ss-zh|EV-SpecSheet_SS-01-S0264.pdf|3–3|5|共通規格|改成只登記列|dip（只登記列）|
|ev-ss-zh|EV-SpecSheet_SS-01-S0264.pdf|5–5|10|連接器與各部功能|改成只登記列|dip（只登記列）|
|ev-ss-zh|EV-SpecSheet_SS-01-S0264.pdf|6–6|19|輸入內部 5V SINK 連接(低電平作動)|改成只登記列|dip（只登記列）|
|ev-ss-zh|EV-SpecSheet_SS-01-S0264.pdf|7–7|20|輸入外部電源 SOURCE 連接|改成只登記列|dip（只登記列）|
|ev-ss-zh|EV-SpecSheet_SS-01-S0264.pdf|8–9|21|可變更分配的輸入/輸出信號功能|改成只登記列|dip（只登記列）|
|bvp-com-en|BVP-COM-EN_UM-01-S0608.pdf|34–34|44|4.8.1 Continuous (speed) operation|移出|不登記|
|bvp-com-en|BVP-COM-EN_UM-01-S0608.pdf|35–35|46|4.8.1 Continuous (speed) operation|移出|不登記|
|bvp-com-en|BVP-COM-EN_UM-01-S0608.pdf|45–45|63|5.9 Multi-drive lite message examples|移出|不登記|
|dev-com-en|DEV-COM-EN_UM-01-S0605.pdf|7–7|11|2.3.1 Read holding register (03h)|移出|不登記|
|dev-com-en|DEV-COM-EN_UM-01-S0605.pdf|37–37|45|4.8.1 Continuous (speed) operation|移出|不登記|
|dev-com-en|DEV-COM-EN_UM-01-S0605.pdf|45–45|64|5.9 Multi-drive lite message examples|移出|不登記|
|ev-com-en|EV-Communication-Manual-EN_UM-01-S0547.pdf|6–6|9|2.2.3 Exception response|移出|不登記|
|ev-com-en|EV-Communication-Manual-EN_UM-01-S0547.pdf|6–6|10|2.2.3 Exception response|移出|不登記|
|ev-com-en|EV-Communication-Manual-EN_UM-01-S0547.pdf|7–7|15|2.3.1 Read holding register (03h)|移出|不登記|
|ev-com-en|EV-Communication-Manual-EN_UM-01-S0547.pdf|35–35|65|5.9 Multi-drive let message examples|移出|不登記|

只登記列的表，登記的列：

|文件|表序|頁|登記的列|
|---|---|---|---|
|afs-ss-en|25|7|\| Setting Switch \| SW1 \| No.1: Digital input power source<br>ON: Built-in 5V. (SINK)<br>OFF: External power supply (24v)<br>No.2: Set RS485 terminal resistor (120Ω) (RS485 model only)<br>ON: Terminal resistor enable<br>OFF: Terminal resistor disable \||
|bvp-com-en|36|27|\| 09-19 \| RS485/CAN ID \| 0912h \| 4512h \| RS485 slave ID.<br>CAN Node ID (ID=1 when this value is 0). \| 1 \| D \| S/D/P \||
|bvp-com-zh|35|28|\| 09-19 \| RS485/CAN ID \| 0912h \| 4512h \| 軸 1 的 RS485 slave ID (軸 2 的 ID 為軸 1 ID+1)<br>CAN Node ID (設定為 0 時，ID=1)。 \| 1 \| D \| S/D/P \||
|dev-com-en|35|29|\| 09-19 \| RS485/CAN ID \| 0912h \| 4512h \| RS485 slave ID of M1 (M2 ID = M1 ID + 1)<br>CAN Node ID (ID=1 when this value is 0). \| 1 \| D \| S/D/P \||
|dev-com-zh|35|28|\| 09-19 \| RS485/CAN ID \| 0912h \| 4512h \| 軸 1 的 RS485 slave ID (軸 2 的 ID 為軸 1 ID+1)<br>CAN Node ID (設定為 0 時，ID=1)。 \| 1 \| D \| S/D/P \||
|ev-um|6|5|\|SW1[通訊站號設定]\|RS-485 通訊 ID 設定<br>0:廣播 1 ~ F: 對應站號(SlaveID)1 ~15\||
|ev-um|6|5|\|SW2[IO 與通訊設定]\|No.1 ~ No.3: RS-485 通訊速度<br>No.3 No.2 No.1 bps<br>OFF OFF OFF 9600<br>OFF OFF ON 19200<br>OFF ON OFF 38400<br>OFF ON ON 57600<br>ON OFF OFF 115200\||
|ev-um|6|5|\|SW2[IO 與通訊設定]\|No.4: RS-485 終端電阻設定(120Ω) ON =使用終端電阻. OFF =不使用終端電阻.\||
|ev-um|6|5|\|SW2[IO 與通訊設定]\|No.5: RS-485 Modbus 通訊協定 ON = Modbus ASCII OFF = Modbus RTU\||
|ev-um|6|5|\|SW2[IO 與通訊設定]\|No.6, 7: YH 功能設定<br>No.7 No.6 YH 功能<br>OFF ON 由參數 06-10 配置<br>ON OFF ENC-A(編碼器單線輸出)\||
|ev-um|6|5|\|SW2[IO 與通訊設定]\|No.8: 數位輸入電源設定 ON = 使用內部 5V(SINK) OFF = 使用外部電源\||
|ev-um|155|57|\| SW1 \| \||
|ev-um|155|57|\| SW2 \| \||
|lc1-com|36|21|\| 09-19 \| RS485 \| 0912h \| 4512h \| RS485 Slave ID (設定為 0 時，ID=1)。 \| 1 \| D \| S/D/P \||
|dev-um-en|5|5|\| Communication terminal resistor setup \| SW1 \| SW1-1<br>ON: CANBUS with internal terminal resistor 120R.<br>OFF: CANBUS without internal resistor.<br>SW1-2<br>ON: RS485 with internal terminal resistor 120R.<br>OFF: RS485 without internal resistor. \||
|dev-um-en|5|5|\| Communication ID setup \| SW2 \| M1 ID / M2 ID / SW2-1 / SW2-2<br>1 / 2 / OFF / OFF<br>3 / 4 / ON / OFF<br>5 / 6 / OFF / ON<br>7 / 8 / ON / ON \||
|dev-um-zh|4|5|\| 通訊終端電阻設定 \| SW1 \| SW1-1<br>ON ：CANBUS，使用內部終端電阻 120R。<br>OFF：CANBUS 不使用內部電阻。<br>SW1-2<br>ON：RS485，使用內部終端電阻120R。<br>OFF：RS485 不使用內部電阻。 \||
|dev-um-zh|4|5|\| 通訊ID設定 \| SW2 \| (D 版以後)<br>M1 ID / M2 ID / SW2-1 / SW2-2<br>1 / 2 / 0 / 0<br>3 / 4 / 1 / 0<br>5 / 6 / 0 / 1<br>7 / 8 / 1 / 1<br>(C 版以前)<br>M1 ID / M2 ID / SW2-1 / SW2-2<br>1 / 2 / 0 / 0<br>3 / 4 / 0 / 1<br>5 / 6 / 1 / 0<br>7 / 8 / 1 / 1 \||
|ev-com-en|0|2|\| Drive slave ID \| Set by SW1 dial:<br>0 = Broadcast　4 = ID 4　8 = ID 8　C = ID 12<br>1 = ID 1　5 = ID 5　9 = ID 9　D = ID 13<br>2 = ID 2　6 = ID 6　A = ID 10　E = ID 14<br>3 = ID 3　7 = ID 7　B = ID 11　F = ID 15 \| 17(11h) \||
|ev-com-en|0|2|\| Baud rate \| Set by SW2:<br>SW2-3　SW2-2　SW2-1　RS-485 Baud-rate (bps)<br>OFF　OFF　OFF　9600<br>OFF　OFF　ON　19200<br>OFF　ON　OFF　38400<br>OFF　ON　ON　57600<br>ON　OFF　OFF　115200 \| 115200 bps \||
|ev-com-en|0|2|\| Modbus Protocol \| Set by SW2-5<br>ON : Modbus ASCII<br>OFF : Modbus RTU \| Modbus ASCII \||
|ev-com-en|0|2|\| Terminal Resistor (120R) \| Set by SW2-4<br>ON : Link to internal terminal resistor 120R.<br>OFF : Do not use internal terminal resistor. \| NA \||
|ev-ss-en|5|3|\| High Speed Digital Outputs \| Open-Collector output<br>External power supply: 5 ~ 60 VDC 80mA max.<br>ON voltage: 0.8VDC max.<br>SINK only.<br>Programmable digital output functions for YH (SW2-6, SW2-7 setup required)<br>[ ]: Default<br>[ SPD-OUT ]、ALM-OUT、BUSY-OUT、VA-OUT、EN-OUT、ALM-PULSE、BUSY-ALM-PULSE、RUN-OUT、DIR-OUT *1、VA-OUT2 *1、VA-EN-OUT *1 \| Open-Collector output<br>External power supply: 5 ~ 60 VDC 80mA max.<br>ON voltage: 0.8VDC max.<br>SINK only.<br>Programmable digital output functions for YH (SW2-6, SW2-7 setup required)<br>[ ]: Default<br>[ SPD-OUT ]、ALM-OUT、BUSY-OUT、VA-OUT、EN-OUT、ALM-PULSE、BUSY-ALM-PULSE、RUN-OUT、DIR-OUT *1、VA-OUT2 *1、VA-EN-OUT *1 \||
|ev-ss-en|30|10|\| SW2 \| 8 \| ON \| SW2 Setting; SW2-8:ON \||
|ev-ss-en|31|11|\| SW2 \| 8 \| OFF \| SW2 Setting; SW2-8:OFF \||
|ev-ss-zh|5|3|\| 高速數位輸出信號 \| 開集極輸出方式<br>外部電源: 5 ~ 60 VDC 電流 80mA 以下<br>ON 電壓: 最大 0.8VDC<br>僅支援 SINK.<br>可利用對 YH 配置的信號功能 (ENC-A 需由撥碼 SW2-6, SW2-7 設定) [ ]: 預設功能<br>[ SPD-OUT \| ENC-A ]、ALM-OUT、BUSY-OUT、VA-OUT、EN-OUT、ALM-PULSE、BUSY-ALM-PULSE、RUN-OUT、DIR-OUT C.02、VA-OUT2 C.02、VA-EN-OUT C.02 \||
|ev-ss-zh|10|5|\| 通訊站號設定 \| SW1 \| RS-485 通訊 ID 設定<br>0:廣播 1 ~ F: 對應站號(SlaveID)1 ~ 15 \||
|ev-ss-zh|10|5|\| IO 與通訊設定 \| SW2 (No.1 ~ 3) \| No.1 ~ No.3: RS-485 通訊速度設定撥碼<br>No.3 No.2 No.1 bps<br>OFF OFF OFF 9600<br>OFF OFF ON 19200<br>OFF ON OFF 38400<br>OFF ON ON 57600<br>ON OFF OFF 115200 \||
|ev-ss-zh|10|5|\| IO 與通訊設定 \| SW2 (No.4) \| RS-485 終端電阻設定(120Ω)<br>ON =使用終端電阻. OFF =不使用終端電阻. \||
|ev-ss-zh|10|5|\| IO 與通訊設定 \| SW2 (No.5) \| RS-485 Modbus 通訊協定<br>ON = Modbus ASCII OFF = Modbus RTU \||
|ev-ss-zh|10|5|\| IO 與通訊設定 \| SW2 (No.6, 7) \| YH 功能設定<br>No.7 No.6 YH 功能<br>OFF ON 由參數 06-10 配置<br>ON OFF ENC-A(編碼器單線輸出) \||
|ev-ss-zh|10|5|\| IO 與通訊設定 \| SW2 (No.8) \| 數位輸入電源設定<br>ON = 使用內部 5V(SINK) OFF = 使用外部電源 \||
|ev-ss-zh|19|6|\| SW2 \| 8 \| ON \| SW2-8:ON \||
|ev-ss-zh|19|6|\| SW2 \| 1 \| — \| — \||
|ev-ss-zh|20|7|\| SW2 \| 8 \| OFF \| SW2-8:OFF \||
|ev-ss-zh|20|7|\| SW2 \| 1 \| — \| — \||
|ev-ss-zh|21|9|\| 輸出 \| NA \| ENC-A: \| 編碼器 Channel A 信號。要使用此功能需將 SW2-6=OFF、SW2-7=ON。 \| - \| - \||

### B 隨機 60 張（線：錯 ≤1，必含清單 0 漏）

登記：A 以外、沒看過的剩 33 張，抽 20。未登記：寬字彙母體 583 張（pdo 150、dip 395、note 136，可重複；未扣 A 與看過的），抽 pdo 15、dip 15、note 10。
抽法：同一個亂數產生器依序抽 A 的移出表、登記、pdo、dip、note；抽過的不再抽。登記不足 20 的差額依 pdo、dip、note 輪流補。寬字彙不分大小寫。訊息格式表＝有一格完全等於 Slave ID、Slave address、從站位址、從站的表，dip 至多 4 張（下表「格式」欄）。

|文件|PDF|頁|表序|標題|母體|登記類別|格式|
|---|---|---|---|---|---|---|---|
|canopen-en|DEXMART CANopen -v8-20260611.pdf|25–25|33|5.4 3. PDO Mapping|登記|pdo||
|canopen-en|DEXMART CANopen -v8-20260611.pdf|40–42|47|9.2.2 PDO Mapping|登記|pdo||
|canopen-en|DEXMART CANopen -v8-20260611.pdf|42–43|48|9.2.2 PDO Mapping|登記|pdo||
|canopen-en|DEXMART CANopen -v8-20260611.pdf|48–48|52|9.4 Multi-CMD Mapping (Multi-drive / Multi-drive Lite)|登記|pdo||
|canopen-en|DEXMART CANopen -v8-20260611.pdf|62–63|74|13.1 General Communication Objects|登記|note||
|canopen-en|DEXMART CANopen -v8-20260611.pdf|65–68|76|13.2.2.1 The PDO Mapping list when parameter 09-26 CANOpen PDO Mapping = 0|登記|note、pdo||
|canopen-en|DEXMART CANopen -v8-20260611.pdf|68–71|77|13.2.2.2 The PDO Mapping list when parameter 09-26 CANOpen PDO Mapping = 1|登記|note、pdo||
|canopen-en|DEXMART CANopen -v8-20260611.pdf|81–83|83|14.2.2.2 When parameter 09-26 CANOpen PDO Mapping selection = 1, the PDO Mapping is as follows:|登記|pdo||
|canopen-en|DEXMART CANopen -v8-20260611.pdf|99–101|92|16.3 3. CiA 402 CAN PDO Mapping|登記|pdo||
|canopen-zh|DEXMART CANopen 說明-v8-20260115.pdf|42–45|48|9.2.2.1 當參數 09-26 CANOpen PDO Mapping 選擇 = 0 時, PDO Mapping 如下|登記|pdo||
|canopen-zh|DEXMART CANopen 說明-v8-20260115.pdf|75–77|77|13.3 Modbus Register Mapping|登記|note||
|canopen-zh|DEXMART CANopen 說明-v8-20260115.pdf|84–86|82|14.2.2.2 當參數 09-26 CANOpen PDO Mapping 選擇 = 1 時, PDO Mapping 如下|登記|pdo||
|canopen-zh|DEXMART CANopen 說明-v8-20260115.pdf|93–93|87|16 Dexmart PDO Mapping|登記|pdo||
|canopen-zh|DEXMART CANopen 說明-v8-20260115.pdf|93–96|88|16.1 1. MultiCMD PDO Mapping|登記|pdo||
|canopen-zh|DEXMART CANopen 說明-v8-20260115.pdf|101–103|91|16.3 3. CIA402 CAN PDO Mapping|登記|pdo||
|dev-ss|DEV-SpecSheet_SS-01-S0571.pdf|4–4|13|SW2 通訊 ID 設定 (D 版以後)|登記|dip||
|dev-ss|DEV-SpecSheet_SS-01-S0571.pdf|4–4|14|SW2 通訊 ID 設定 (C 版以前)|登記|dip||
|ev-ss-en|EV-SpecSheet-EN_SS-01-S0265.pdf|6–6|14|SW2 IO and Communication Set Switch|登記|dip||
|ev-um|EV-UserManual_UM-01-S0271.pdf|9–9|21|3.3.1. 數位輸入信號回路|登記|dip||
|ev-um|EV-UserManual_UM-01-S0271.pdf|39–39|100|9.1. RS-485 通訊控制概要|登記|dip||
|bvp-com-en|BVP-COM-EN_UM-01-S0608.pdf|20–21|30|3.4.2 Motor parameter|未登記：pdo|不登記||
|bvp-com-zh|BVP-通訊手冊_UM-01-S0604.pdf|45–45|64|A1 - 保護功能|未登記：pdo|不登記||
|canopen-en|DEXMART CANopen -v8-20260611.pdf|20–20|32|5.1 PDO Basic|未登記：pdo|不登記||
|canopen-en|DEXMART CANopen -v8-20260611.pdf|122–122|113|17.6.2.1 Classification by signal source|未登記：pdo|不登記||
|canopen-zh|DEXMART CANopen 說明-v8-20260115.pdf|54–54|60|10.5 五、Encoder 馬達 2 速度控制 ( 細節請參考 PDO 通訊 )|未登記：pdo|不登記||
|canopen-zh|DEXMART CANopen 說明-v8-20260115.pdf|54–54|62|10.6 六、Encoder 馬達 2 位置控制 ( 細節請參考 PDO 通訊 )|未登記：pdo|不登記||
|canopen-zh|DEXMART CANopen 說明-v8-20260115.pdf|79–81|80|14.2.1 PDO Setting|未登記：pdo|不登記||
|dev-com-en|DEV-COM-EN_UM-01-S0605.pdf|22–23|30|3.4.2 Motor parameter|未登記：pdo|不登記||
|dev-ss|DEV-SpecSheet_SS-01-S0571.pdf|2–2|5|CN1 MBRAKE 抱閘(剎車)輸出 (MB)|未登記：pdo|不登記||
|dev-um-zh|DEV-UserManual_UM-01-S0700.pdf|20–20|31|4.4.2. 速度運轉模式（ OP模式）|未登記：pdo|不登記||
|ev-ss-zh|EV-SpecSheet_SS-01-S0264.pdf|9–9|22|多段運轉資料設定 (轉速、加/減速時間、轉矩限制)|未登記：pdo|不登記||
|ev-ss-zh|EV-SpecSheet_SS-01-S0264.pdf|13–13|36|◆ 水平安裝尺寸|未登記：pdo|不登記||
|ev-um|EV-UserManual_UM-01-S0271.pdf|27–27|66|6.3.3. 脈波頻率 PFM 調 Duty|未登記：pdo|不登記||
|ev-um|EV-UserManual_UM-01-S0271.pdf|56–56|153|附錄 E.00 的差異說明|未登記：pdo|不登記||
|lc1-com|LC1-通訊手冊_UM-01-S0702.pdf|18–20|34|3.4.5 I/O 參數|未登記：pdo|不登記||
|bvp-com-zh|BVP-通訊手冊_UM-01-S0604.pdf|43–43|58|5.9 Multi-drive lite 通訊範例|未登記：dip|不登記|是|
|bvp-com-zh|BVP-通訊手冊_UM-01-S0604.pdf|43–43|60|5.9 Multi-drive lite 通訊範例|未登記：dip|不登記|是|
|bvp-ss-en|BVP-SpecSheet-EN_SS-01-S0596.pdf|2–2|3|LED|未登記：dip|不登記||
|canopen-en|DEXMART CANopen -v8-20260611.pdf|105–105|96|17.1.4.1 6040h - Controlword|未登記：dip|不登記||
|canopen-zh|DEXMART CANopen 說明-v8-20260115.pdf|39–40|46|9.1 General communication objects|未登記：dip|不登記||
|canopen-zh|DEXMART CANopen 說明-v8-20260115.pdf|40–42|47|9.2.1 PDO Setting|未登記：dip|不登記||
|canopen-zh|DEXMART CANopen 說明-v8-20260115.pdf|55–55|63|10.6 六、Encoder 馬達 2 位置控制 ( 細節請參考 PDO 通訊 )|未登記：dip|不登記||
|dev-com-zh|DEV-通訊手冊_UM-01-S0577.pdf|5–5|4|2.2.2 無應答|未登記：dip|不登記||
|dev-com-zh|DEV-通訊手冊_UM-01-S0577.pdf|32–32|38|4.4 Multi-drive Modbus 功能碼 (FC)|未登記：dip|不登記||
|ev-com-en|EV-Communication-Manual-EN_UM-01-S0547.pdf|3–3|1|2 Standard Modbus communication mode|未登記：dip|不登記||
|ev-ss-en|EV-SpecSheet-EN_SS-01-S0265.pdf|3–3|6|RS-485 Communication Specifications|未登記：dip|不登記||
|ev-um|EV-UserManual_UM-01-S0271.pdf|32–32|81|7.11.1. 連續運轉指令範例|未登記：dip|不登記|是|
|ev-um|EV-UserManual_UM-01-S0271.pdf|44–44|131|9.5.1. RS-485 NET-IO 多台廣播控制範例|未登記：dip|不登記||
|lc1-com|LC1-通訊手冊_UM-01-S0702.pdf|26–26|46|4.9 Multi-drive lite 通訊範例|未登記：dip|不登記|是|
|oms1-ss|OMS1-SpecSheet-20261006.pdf|4–4|4|Dimension (mm)|未登記：dip|不登記||
|bvp-com-en|BVP-COM-EN_UM-01-S0608.pdf|26–26|35|3.4.6 Control PID parameters|未登記：note|不登記||
|bvp-com-zh|BVP-通訊手冊_UM-01-S0604.pdf|30–31|36|4.2 Multi-drive 通訊方式|未登記：note|不登記||
|canopen-zh|DEXMART CANopen 說明-v8-20260115.pdf|13–13|14|4.3.1 2.1 SDO Upload initiate|未登記：note|不登記||
|canopen-zh|DEXMART CANopen 說明-v8-20260115.pdf|22–22|33|5.1 PDO Basic|未登記：note|不登記||
|dev-com-zh|DEV-通訊手冊_UM-01-S0577.pdf|26–27|33|3.4.5 I/O參數|未登記：note|不登記||
|dev-um-zh|DEV-UserManual_UM-01-S0700.pdf|8–8|7|3.3.1. 電源線連接（B+/GND/U1,V1,W1/U2,V2,W2）|未登記：note|不登記||
|dev-um-zh|DEV-UserManual_UM-01-S0700.pdf|8–8|10|3.3.3. 電磁煞車連接 (CN1)|未登記：note|不登記||
|dev-um-zh|DEV-UserManual_UM-01-S0700.pdf|22–23|33|4.5.1. 使用Duty模式的參數設定|未登記：note|不登記||
|ev-ss-zh|EV-SpecSheet_SS-01-S0264.pdf|2–2|3|產品規格|未登記：note|不登記||
|omj1e-ss|OMJ1E-SpecSheet-20260414.pdf|7–7|14|Wiring Diagrams|未登記：note|不登記||

## 測試

`DEXRAG_MVP=3 PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 PYTHONPATH=/usr/lib/python3/dist-packages /data/Dexmart/rag/.venv/bin/python -m pytest --ignore=deploy --ignore=archive -q --tb=no --continue-on-collection-errors`

- 第 1 輪（63 failed, 1035 passed, 3 skipped, 20 errors, 743 subtests passed in 152.06s (0:02:32) → 64 failed, 1045 passed, 3 skipped, 20 errors, 743 subtests passed in 149.98s (0:02:29)）：新增失敗 FAILED test_fact2_gpu.py::HostHelpers::test_script_deadline_stops_live_and_keeps_official_batch；消失的失敗 無。
- 第 2 輪（63 failed, 1035 passed, 3 skipped, 20 errors, 743 subtests passed in 150.67s (0:02:30) → 63 failed, 1046 passed, 3 skipped, 20 errors, 743 subtests passed in 151.11s (0:02:31)）：新增失敗 無；消失的失敗 無。

先寫測試：改程式之前跑 `eval/h1/test_h1.py`，10 個失敗、7 個通過（登記冊 v3、五種引列、後續步驟、`hr.load()` 拒絕、引擎拒絕啟動、`mode`）；改完全部通過。其中 lc1-com 表 57 與後續步驟兩個測試，第一次失敗是因為引的列在表 56 也有，換成只有表 57 有的列；後續步驟的測試另在記憶體裡拿掉第二次判定，確認會失敗。
K1 兩列歧義：`eval/k1/test_k1.py::test_e_piece_in_two_different_rows` 已有「規格=5」同時符合兩列的情形，檔案沒有改；在記憶體裡拿掉 `mvp4.pair_rows()` 的歧義分支後，這個測試失敗。
`test_fact2_gpu.py` 的 deadline 測試用 4 秒的牆鐘期限，時好時壞（12-19 的紀錄 64 與 63 failed 就差這一個）；單獨跑，改動前後各 3 次都通過。下面的名單是第 1 輪。

### 改動前（cbf9ff9，同一台機器的暫時 worktree）

63 failed, 1035 passed, 3 skipped, 20 errors, 743 subtests passed in 152.06s (0:02:32)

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

64 failed, 1045 passed, 3 skipped, 20 errors, 743 subtests passed in 149.98s (0:02:29)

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
