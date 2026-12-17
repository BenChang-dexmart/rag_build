# H1 CPU 可行性帳

**停止，F7、F8 未達標。** 已用一次引文綁定修正，交操作員決定。未凍結，未讀封存題。

基底 34e5e6b。DEXRAG_HR=1 啟用，預設關。DEXRAG_MVP=3、DEXRAG_EVCTX=1、DEXRAG_TWIN=0。
用 python -m eval.h1.measure 重放。基準 728 題，619 已評，561 可用，加雙 partial 27 與 correct/partial 2，共 590 通過。確認事實錯誤 3 題仍在，為 do-007, ds3-018, dsc-009。

|項目|實測|門檻|結果|
|---|---|---|---|
|F1|132|105–140|過|
|F2|0/3|新增 0（CPU 原文檢查）|過|
|F3|122/122|100%|過|
|F4|110/561|85–115|過|
|F5|5|只報告|報告|
|F6|116/122 (95.08%)|≥95%|過|
|F7|10|≤6|不過|
|F8|572/619|≥589/619|不過|
|F9|0|0|過|
|F10|132/132|100%|過|

## 口徑與停止原因

轉人工 132/728（18.13%），原作答 126、拒答 6。類別可重疊。
全部 {'pin': 73, 'note': 23, 'dip': 15, 'pdo': 30}，原可用 {'pin': 65, 'note': 17, 'dip': 13, 'pdo': 20}。
首輪 F1 132、F2 0、F4 110、F6 114/120、F7 12。唯一修正為用原始 claim 精確對回段號，且 gold 跨列時要求同頁同表連續列原文正規化後唯一吻合。誤轉減少兩題，仍高於 6。
F7 包含直接引到另一張登記表、其他 claim 觸發，以及未綁單列時整段觸發。F6 漏轉包含相同資料在不同章節重複、另一份手冊的表及圖文。逐題見下。
誤轉依命中方式分組（row 為單列，passage 為整段） {'row': ['dd-004', 'dt-036', 'g3d-013', 'mvp3-052'], 'passage': ['ds3-001', 'g3d-019', 'g4d-022', 'mvp3-081', 'mvp3-211', 'mvp3-225']}。
另用控制器之前的 fact 重放，與最終 reply 的 handoff 欄位差異 ['do-017']。兩路轉人工題號相同，差異題在控制器前只附 ev-ss-zh s018，最終存檔另附 ev-com-en s001，兩路均涵蓋 gold 頁。附表按引文順序，合計最多四張。
F8 沿用未轉題評分。轉人工要求 gold 登記且附表涵蓋該頁。中英對應限同文件語言版，章號相同或上下層，或同頁至少兩組腳位號與訊號名一致。未跨產品規格書與使用手冊推認。此為頁級估計，仍待人工核對。
原通過減 23 加 5。即使略去頁碼條件，仍只有 585/619。未評不進分母。
F9 用存檔核對後的 reply 經 flow.ask replay 出口重放，比對序列化內容。716 個 prompt 由 E 程式重建雜湊，12 筆無呼叫比對 null。未重跑生成或核對器。
F10 以固定句、來源標題及頁碼與列數模板、逐行原文重組比對，另驗 claims 為空。F2 僅驗 CPU 無新增模型陳述，語料與 PDF 差異待 Claude 看圖，未經人工核對。
F3 核對四張指定表、14 個映射分段、E4 100 列及四題。缺漏 []。G3f-011/023/028 只按錯誤類型推論，109 的散文條件不涵蓋。

- 誤轉（10） dd-004、ds3-001、dt-036、g3d-013、g3d-019、g4d-022、mvp3-052、mvp3-081、mvp3-211、mvp3-225
- 作答漏轉（6） dn-017、dn-018、dn-020、dn-021、ds2-012、ds3-014
- 其他未轉（反問或拒答）（16） dn-001、dn-002、dn-003、dn-004、dn-005、dn-006、dn-007、dn-014、dn-023、dp-074、dp-076、dp-077、dp-078、dt-018、mvp3-266、mvp3-269
- 轉人工未涵蓋 gold 頁（13） dp-019、ds2-002、ds2-006、ds3-003、dt-017、dt-037、ls-021、ls-023、mvp3-013、mvp3-059、mvp3-144、mvp3-148、mvp3-195
- 中英對應（9） dp-017、dp-018、dp-025、dp-047、dp-049、g4d-030、ls-020、ls-022、ls-026
- 扣分（23） dd-004、dp-019、ds2-002、ds2-006、ds3-001、ds3-003、dt-017、dt-036、dt-037、g3d-013、g3d-019、g4d-022、ls-021、ls-023、mvp3-013、mvp3-052、mvp3-059、mvp3-081、mvp3-144、mvp3-148、mvp3-195、mvp3-211、mvp3-225
- 吸收（5） dc-004、dn-008、ls-025、ls-027、ls-030

## 登記冊

規則 v1，chunks SHA256 `3c1f3c6e4ac60f7f1a4a8f2011ec8482763f2ed084fdbe64dcd351f685eac6a7`。
引擎合併跨頁續表後 308 張，3523/12309 列（28.62%，≤35%）。名稱格列以 station 原始行索引記錄。
表外圖文命中 25 段（fig 區塊移除表列後比對 pin、dip 標記）。

|類別|表|列|
|---|---|---|
|dip|90|400|
|pdo|31|1523|
|pin|187|1646|
|note|10|450|

## 逐題轉人工與作答漏轉

|題號|原狀態|類別|判定|附表文件、節與頁|實引段落|
|---|---|---|---|---|---|
|dc-004|abstain|dip|同頁|canopen-zh s051 p57–57|canopen-zh:CANopen-rev8-20260115:s051:c000|
|dc-015|answer|pdo|同頁|canopen-en s074 p91–91|canopen-en:CANopen-rev8-20260611:s074:c000|
|dc-016|answer|pin|同頁|oms1-ss s009 p5–5、oms1-ss s008 p4–4、oms1-ss s008 p5–5、oms1-ss s010 p5–5|oms1-ss:OMS1-rev1.2-20261006:s009:c000|
|dc-017|answer|pin|同頁|m1-ss s010 p3–3|m1-ss:SS-01-S0647-rev2.0:s010:c000|
|dc-018|answer|pin|同頁|bvp-ss-en s010 p3–3、bvp-ss-en s009 p3–3、bvp-ss-en s011 p3–3|bvp-ss-en:SS-01-S0596-rev1.7:s010:c000|
|dc-030|answer|dip|同頁|ev-ss-zh s012 p3–3|ev-ss-zh:SS-01-S0264-rev6.4:s012:c000|
|dd-004|answer|dip|誤轉|ev-um s111 p39–39|ev-um:UM-01-S0271-rev8.2:s111:c000|
|dd-020|answer|pin|同頁|lc1-ss s008 p2–2、lc1-ss s009 p3–3、lc1-ss s010 p3–3、lc1-ss s011 p3–3|lc1-ss:SS-01-S0699-rev1.4:s008:c000, lc1-ss:SS-01-S0699-rev1.4:s018:c000|
|dd-021|answer|pin|同頁|m1-ss s010 p3–3|m1-ss:SS-01-S0647-rev2.0:s010:c000|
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
|ds2-002|answer|pin|未涵蓋|dev-um-zh s014 p9–9|dev-um-zh:UM-01-S0700-rev1.7:s014:c000|
|ds2-006|answer|pin|未涵蓋|dev-um-zh s012 p9–9、dev-um-zh s010 p8–8、dev-um-zh s013 p9–9|dev-um-zh:UM-01-S0700-rev1.7:s012:c000|
|ds2-007|answer|dip|同頁|canopen-zh s051 p57–57|canopen-zh:CANopen-rev8-20260115:s051:c000|
|ds2-008|answer|pdo|同頁|canopen-zh s039 p45–48、canopen-zh s038 p42–45|canopen-zh:CANopen-rev8-20260115:s039:c000|
|ds2-009|answer|pdo|同頁|canopen-zh s038 p42–45、canopen-zh s039 p45–48|canopen-zh:CANopen-rev8-20260115:s038:c001|
|ds2-020|answer|pin|同頁|ev-ss-zh s020 p5–5、ev-ss-zh s021 p5–5、ev-ss-zh s022 p5–5|ev-ss-zh:SS-01-S0264-rev6.4:s020:c000|
|ds2-024|answer|pin|同頁|lc1-ss s009 p3–3、lc1-ss s008 p2–2、lc1-ss s010 p3–3、lc1-ss s011 p3–3|lc1-ss:SS-01-S0699-rev1.4:s009:c000|
|ds2-031|answer|pin|同頁|afs-ss-en s027 p8–8、afs-ss-en s022 p7–7、afs-ss-en s023 p7–7、afs-ss-en s024 p7–7|afs-ss-en:SS-01-S0340-rev2.1:s027:c000|
|ds2-032|answer|pin|同頁|afs-ss-en s024 p7–7、afs-ss-en s022 p7–7、afs-ss-en s023 p7–7、afs-ss-en s025 p7–7|afs-ss-en:SS-01-S0340-rev2.1:s024:c000|
|ds2-033|answer|pin|同頁|afs-ss-en s023 p7–7、afs-ss-en s022 p7–7、afs-ss-en s024 p7–7、afs-ss-en s025 p7–7|afs-ss-en:SS-01-S0340-rev2.1:s023:c000|
|ds2-034|answer|pin|同頁|rms1-ss-en s014 p7–7、rms1-ss-en s011 p6–6、rms1-ss-en s012 p6–6、rms1-ss-en s013 p6–6|rms1-ss-en:RMS1-rev1.1-20260504:s014:c000|
|ds2-035|answer|pin|同頁|rms1-ss-en s012 p6–6、rms1-ss-en s008 p5–5、rms1-ss-en s009 p5–5、rms1-ss-en s010 p5–5|rms1-ss-en:RMS1-rev1.1-20260504:s012:c000|
|ds2-042|answer|note|同頁|canopen-en s057 p62–63|canopen-en:CANopen-rev8-20260611:s057:c000|
|ds3-001|answer|pin|誤轉|afs-ss-en s032 p10–10、afs-ss-en s032 p10–10、afs-ss-en s031 p9–9、afs-ss-en s031 p9–9|afs-ss-en:SS-01-S0340-rev2.1:s032:c000|
|ds3-002|answer|pin|同頁|afs-ss-en s033 p11–11、afs-ss-en s032 p10–10、afs-ss-en s032 p10–10、afs-ss-en s033 p11–11|afs-ss-en:SS-01-S0340-rev2.1:s033:c001|
|ds3-003|answer|pin|未涵蓋|dev-ss s011 p3–3、dev-ss s010 p3–3|dev-ss:SS-01-S0571-rev1.7:s011:c000|
|ds3-007|answer|pin|同頁|oms2-ss s010 p5–5、oms2-ss s008 p5–5、oms2-ss s009 p5–5、oms2-ss s012 p6–6|oms2-ss:OMS2-rev1.1-20260312:s010:c000, oms2-ss:OMS2-rev1.1-20260312:s013:c000|
|ds3-008|answer|pin|同頁|rms1-ss-en s013 p6–6、rms1-ss-en s008 p5–5、rms1-ss-en s009 p5–5、rms1-ss-en s010 p5–5|rms1-ss-en:RMS1-rev1.1-20260504:s013:c000|
|ds3-009|answer|pin|同頁|rms1-ss-en s012 p6–6、rms1-ss-en s008 p5–5、rms1-ss-en s009 p5–5、rms1-ss-en s010 p5–5|rms1-ss-en:RMS1-rev1.1-20260504:s012:c000|
|ds3-013|answer|pin|同頁|dev-ss s011 p3–3、dev-um-zh s015 p10–10、dev-ss s010 p3–3、dev-um-zh s015 p10–10|dev-ss:SS-01-S0571-rev1.7:s011:c000, dev-um-zh:UM-01-S0700-rev1.7:s015:c000|
|ds3-020|answer|pin|同頁|lc1-ss s008 p2–2、lc1-ss s013 p4–4、lc1-ss s009 p3–3、lc1-ss s010 p3–3|lc1-ss:SS-01-S0699-rev1.4:s008:c000, lc1-ss:SS-01-S0699-rev1.4:s013:c000|
|ds3-023|answer|pin|同頁|m1-ss s008 p2–2、m1-ss s007 p2–2|m1-ss:SS-01-S0647-rev2.0:s008:c000|
|dt-006|answer|pin|同頁|bvp-ss-zh s005 p3–3|bvp-ss-zh:SS-01-S0595-rev1.6:s005:c001|
|dt-007|answer|note|同頁|canopen-en s057 p62–63|canopen-en:CANopen-rev8-20260611:s057:c000|
|dt-017|answer|pin|未涵蓋|dev-um-zh s016 p11–11|dev-um-zh:UM-01-S0700-rev1.7:s016:c000|
|dt-022|answer|pdo|同頁|canopen-zh s038 p42–45、canopen-zh s039 p45–48|canopen-zh:CANopen-rev8-20260115:s038:c001, canopen-zh:CANopen-rev8-20260115:s039:c001|
|dt-023|answer|dip|同頁|ev-com-en s001 p2–2|ev-com-en:UM-01-S0547-rev1.1:s001:c000|
|dt-024|answer|dip|同頁|ev-com-en s001 p2–2|ev-com-en:UM-01-S0547-rev1.1:s001:c000|
|dt-025|answer|pin|同頁|dev-ss s011 p3–3、dev-um-zh s015 p10–10、dev-ss s010 p3–3、dev-um-zh s015 p10–10|dev-ss:SS-01-S0571-rev1.7:s011:c000, dev-um-zh:UM-01-S0700-rev1.7:s015:c000|
|dt-035|answer|pin|同頁|lc1-ss s008 p2–2、lc1-ss s009 p3–3、lc1-ss s010 p3–3、lc1-ss s011 p3–3|lc1-ss:SS-01-S0699-rev1.4:s008:c000|
|dt-036|answer|pin|誤轉|oms2-ss s008 p5–5、oms2-ss s009 p5–5、oms2-ss s010 p5–5、oms2-ss s012 p6–6|oms2-ss:OMS2-rev1.1-20260312:s008:c000|
|dt-037|answer|pin|未涵蓋|rms1-ss-en s008 p5–5、rms1-ss-en s009 p5–5、rms1-ss-en s010 p5–5、rms1-ss-en s011 p6–6|rms1-ss-en:RMS1-rev1.1-20260504:s008:c000|
|dt-038|answer|pin|同頁|omj1e-ss s012 p7–7、omj1e-ss s012 p7–7、omj1e-ss s012 p7–7|omj1e-ss:OMJ1E-rev1.1-20260414:s012:c000|
|dt-039|answer|pin|同頁|m1-ss s010 p3–3|m1-ss:SS-01-S0647-rev2.0:s010:c000|
|dt-040|answer|pin|同頁|ev-ss-en s027 p7–7、ev-ss-en s025 p7–7、ev-ss-en s026 p7–7、ev-ss-en s028 p7–7|ev-ss-en:SS-01-S0265-rev5.3:s027:c000|
|g3d-013|answer|pin|誤轉|ev-ss-zh s024 p6–6|ev-um:UM-01-S0271-rev8.2:s020:c000, ev-ss-zh:SS-01-S0264-rev6.4:s024:c000|
|g3d-014|answer|dip|同頁|ev-ss-zh s012 p3–3|ev-ss-zh:SS-01-S0264-rev6.4:s012:c000, ev-ss-zh:SS-01-S0264-rev6.4:s007:c000|
|g3d-019|answer|pin|誤轉|bvp-ss-zh s006 p4–4、bvp-ss-zh s006 p4–4、bvp-ss-zh s006 p4–4、bvp-ss-zh s006 p4–4|bvp-ss-zh:SS-01-S0595-rev1.6:s006:c000|
|g4d-022|answer|pin|誤轉|bvp-ss-zh s006 p4–4、bvp-ss-zh s006 p4–4、bvp-ss-zh s006 p4–4、bvp-ss-zh s006 p4–4|bvp-ss-zh:SS-01-S0595-rev1.6:s006:c000|
|g4d-029|answer|note|同頁|canopen-en s057 p62–63|canopen-en:CANopen-rev8-20260611:s057:c000|
|g4d-030|answer|note|中英對應|canopen-zh s064 p75–77、canopen-zh s063 p71–74、canopen-zh s065 p77–77|canopen-zh:CANopen-rev8-20260115:s064:c000, canopen-en:CANopen-rev8-20260611:s038:c000, canopen-en:CANopen-rev8-20260611:s054:c000, canopen-en:CANopen-rev8-20260611:s070:c000|
|ls-005|answer|pin|同頁|bvp-ss-zh s005 p3–3、bvp-ss-zh s005 p3–3、bvp-ss-zh s005 p3–3、bvp-ss-zh s005 p3–3|bvp-ss-zh:SS-01-S0595-rev1.6:s005:c001|
|ls-006|answer|pin|同頁|dev-ss s009 p3–3|dev-ss:SS-01-S0571-rev1.7:s009:c000|
|ls-007|answer|pin|同頁|ev-ss-en s025 p7–7、ev-ss-en s025 p7–7、ev-ss-en s026 p7–7、ev-ss-en s026 p7–7|ev-ss-en:SS-01-S0265-rev5.3:s026:c000|
|ls-008|answer|pin|同頁|ev-ss-en s027 p7–7、ev-ss-en s025 p7–7、ev-ss-en s026 p7–7、ev-ss-en s028 p7–7|ev-ss-en:SS-01-S0265-rev5.3:s027:c000|
|ls-009|answer|pin|同頁|ev-ss-en s025 p7–7、ev-ss-en s025 p7–7、ev-ss-en s026 p7–7、ev-ss-en s026 p7–7|ev-ss-en:SS-01-S0265-rev5.3:s025:c000|
|ls-010|answer|pin|同頁|omj1e-ss s008 p5–5、omj1e-ss s009 p5–5、omj1e-ss s009 p5–5、omj1e-ss s009 p5–5|omj1e-ss:OMJ1E-rev1.1-20260414:s008:c000|
|ls-011|answer|pin|同頁|omj1e-ss s008 p5–5、omj1e-ss s009 p5–5、omj1e-ss s009 p5–5、omj1e-ss s009 p5–5|omj1e-ss:OMJ1E-rev1.1-20260414:s009:c000|
|ls-012|answer|pin|同頁|omj1e-ss s011 p7–7、omj1e-ss s011 p7–7、omj1e-ss s010 p6–6|omj1e-ss:OMJ1E-rev1.1-20260414:s011:c000|
|ls-013|answer|pin|同頁|rms1-ss-en s009 p5–5、rms1-ss-en s008 p5–5、rms1-ss-en s010 p5–5、rms1-ss-en s011 p6–6|rms1-ss-en:RMS1-rev1.1-20260504:s009:c000|
|ls-014|answer|pin|同頁|oms2-ss s008 p5–5、oms2-ss s009 p5–5、oms2-ss s010 p5–5、oms2-ss s012 p6–6|oms2-ss:OMS2-rev1.1-20260312:s008:c000|
|ls-015|answer|pin|同頁|oms2-ss s008 p5–5、oms2-ss s009 p5–5、oms2-ss s010 p5–5、oms2-ss s012 p6–6|oms2-ss:OMS2-rev1.1-20260312:s010:c000, oms2-ss:OMS2-rev1.1-20260312:s013:c000|
|ls-016|answer|pin|同頁|lc1-ss s009 p3–3、lc1-ss s008 p2–2、lc1-ss s010 p3–3、lc1-ss s011 p3–3|lc1-ss:SS-01-S0699-rev1.4:s009:c000|
|ls-017|answer|pin|同頁|lc1-ss s010 p3–3、lc1-ss s008 p2–2、lc1-ss s009 p3–3、lc1-ss s011 p3–3|lc1-ss:SS-01-S0699-rev1.4:s010:c000|
|ls-018|answer|pin|同頁|lc1-ss s009 p3–3、lc1-ss s010 p3–3、lc1-ss s011 p3–3、lc1-ss s012 p3–3|lc1-ss:SS-01-S0699-rev1.4:s011:c000|
|ls-019|answer|pin|同頁|bvp-ss-en s009 p3–3、bvp-ss-en s009 p3–3、bvp-ss-en s010 p3–3、bvp-ss-en s010 p3–3|bvp-ss-en:SS-01-S0596-rev1.7:s009:c000|
|ls-020|answer|pin|中英對應|bvp-ss-zh s005 p3–3、bvp-ss-zh s005 p3–3、bvp-ss-zh s005 p3–3、bvp-ss-zh s005 p3–3|bvp-ss-zh:SS-01-S0595-rev1.6:s005:c001|
|ls-021|answer|pin|未涵蓋|dev-ss s010 p3–3、dev-ss s011 p3–3|dev-ss:SS-01-S0571-rev1.7:s010:c000|
|ls-022|answer|pin|中英對應|m1-um-zh s009 p5–5、m1-um-zh s010 p5–5、m1-um-zh s011 p6–6|m1-um-zh:UM-01-S0701-rev1.0:s010:c000, m1-um-zh:UM-01-S0701-rev1.0:s009:c000|
|ls-023|answer|pin|未涵蓋|dev-ss s006 p2–2|dev-ss:SS-01-S0571-rev1.7:s006:c000|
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
|mvp3-059|answer|pin|未涵蓋|dev-um-zh s014 p9–9|dev-um-zh:UM-01-S0700-rev1.7:s014:c000|
|mvp3-081|answer|dip|誤轉|dev-com-en s011 p7–7、dev-com-en s011 p7–7、dev-com-en s012 p8–8、dev-com-en s012 p8–8|dev-com-en:UM-01-S0605-rev1.0:s011:c000|
|mvp3-107|answer|pin|同頁|bvp-ss-zh s006 p4–4|bvp-ss-zh:SS-01-S0595-rev1.6:s006:c000|
|mvp3-120|answer|pin|同頁|bvp-ss-en s012 p3–3|bvp-ss-en:SS-01-S0596-rev1.7:s012:c000|
|mvp3-138|answer|dip|同頁|ev-ss-zh s012 p3–3|ev-ss-zh:SS-01-S0264-rev6.4:s012:c000|
|mvp3-144|answer|dip|未涵蓋|ev-ss-zh s012 p3–3|ev-ss-zh:SS-01-S0264-rev6.4:s012:c000|
|mvp3-148|answer|pin|未涵蓋|ev-ss-en s031 p8–8、ev-ss-en s025 p7–7、ev-ss-en s026 p7–7、ev-ss-en s027 p7–7|ev-ss-en:SS-01-S0265-rev5.3:s031:c000|
|mvp3-175|answer|pin|同頁|ev-ss-en s050 p21–21、ev-ss-en s049 p20–20|ev-ss-en:SS-01-S0265-rev5.3:s050:c000|
|mvp3-195|answer|pin|未涵蓋|m1-ss s010 p3–3|m1-ss:SS-01-S0647-rev2.0:s010:c000|
|mvp3-196|answer|pin|同頁|m1-um-zh s015 p8–8|m1-um-zh:UM-01-S0701-rev1.0:s015:c000|
|mvp3-211|answer|pin|誤轉|m1-um-en s005 p5–5、m1-um-en s005 p5–5、m1-um-en s005 p5–5、m1-um-en s006 p6–6|m1-um-en:UM-01-S0713-rev1.0:s005:c000|
|mvp3-225|answer|pin|誤轉|afs-ss-en s034 p12–12、afs-ss-en s033 p11–11、afs-ss-en s033 p11–11|afs-ss-en:SS-01-S0340-rev2.1:s034:c000, afs-ss-en:SS-01-S0340-rev2.1:s036:c002|
|mvp3-230|answer|pin|同頁|oms1-ss s009 p5–5、oms1-ss s008 p4–4、oms1-ss s008 p5–5、oms1-ss s010 p5–5|oms1-ss:OMS1-rev1.2-20261006:s009:c000|
|rq-004|answer|pin|同頁|bvp-ss-zh s005 p3–3|bvp-ss-zh:SS-01-S0595-rev1.6:s005:c001|
|rq-005|answer|pin|同頁|dev-ss s009 p3–3|dev-ss:SS-01-S0571-rev1.7:s009:c000|
|rq-006|answer|pin|同頁|afs-ss-en s026 p8–8、afs-ss-en s022 p7–7、afs-ss-en s023 p7–7、afs-ss-en s024 p7–7|afs-ss-en:SS-01-S0340-rev2.1:s026:c000|
|rq-007|answer|pin|同頁|omj1e-ss s008 p5–5、omj1e-ss s009 p5–5、omj1e-ss s009 p5–5、omj1e-ss s009 p5–5|omj1e-ss:OMJ1E-rev1.1-20260414:s008:c000|
|rq-019|answer|dip|同頁|dev-um-zh s007 p5–6|dev-um-zh:UM-01-S0700-rev1.7:s007:c001|
|rq-025|answer|pin|同頁|bvp-ss-zh s005 p3–3|bvp-ss-zh:SS-01-S0595-rev1.6:s005:c001|
|rq-026|answer|pin|同頁|bvp-ss-en s012 p3–3|bvp-ss-en:SS-01-S0596-rev1.7:s012:c000|
|rq-027|answer|pin|同頁|dev-ss s009 p3–3|dev-ss:SS-01-S0571-rev1.7:s009:c000|
|rq-028|answer|pin|同頁|afs-ss-en s026 p8–8、afs-ss-en s027 p8–8、afs-ss-en s022 p7–7、afs-ss-en s023 p7–7|afs-ss-en:SS-01-S0340-rev2.1:s026:c000|
|rq-035|answer|pin|同頁|ev-ss-en s028 p7–7、ev-ss-en s025 p7–7、ev-ss-en s026 p7–7、ev-ss-en s027 p7–7|ev-ss-en:SS-01-S0265-rev5.3:s028:c000|
|dn-017|answer||漏轉||canopen-zh:CANopen-rev8-20260115:s053:c000|
|dn-018|answer||漏轉||canopen-zh:CANopen-rev8-20260115:s067:c000|
|dn-020|answer||漏轉||canopen-zh:CANopen-rev8-20260115:s072:c000|
|dn-021|answer||漏轉||canopen-zh:CANopen-rev8-20260115:s072:c001|
|ds2-012|answer||漏轉||cia402:CIA402-rev1-20260918:s113:c000|
|ds3-014|answer||漏轉||ev-um:UM-01-S0271-rev8.2:s017:c000|

## PDF 抽核（待 Claude）

種子 20261217。未登記樣本取表內、前五後四行或章節含類別標記者。允許誤判 ≤1/60，必含 0 漏。

### 登記

|文件|PDF|頁|表序|標題|類|
|---|---|---|---|---|---|
|bvp-ss-en|BVP-SpecSheet-EN_SS-01-S0596.pdf|[3, 3]|7|CN1 Motor Feedback Connector|pin|
|oms2-ss|OMS2-SpecSheet-20260312.pdf|[5, 5]|5|IO - J3|pin|
|ev-com-en|EV-Communication-Manual-EN_UM-01-S0547.pdf|[6, 6]|11|2.2.3 Exception response|dip|
|ev-ss-en|EV-SpecSheet-EN_SS-01-S0265.pdf|[8, 8]|25|CN5 IO Signal Connector|pin|
|bvp-com-en|BVP-COM-EN_UM-01-S0608.pdf|[34, 34]|44|4.8.1 Continuous (speed) operation|dip|
|dev-um-en|DEV-UserManual-EN_UM-01-S0631.pdf|[9, 9]|22|3.3.6 Commnication connection (CN5 / CN6 /CN8)|pin|
|ev-ss-en|EV-SpecSheet-EN_SS-01-S0265.pdf|[6, 6]|14|SW2 IO and Communication Set Switch|dip|
|canopen-zh|DEXMART CANopen 說明-v8-20260115.pdf|[42, 45]|48|9.2.2.1 當參數 09-26 CANOpen PDO Mapping 選擇 = 0 時, PDO Mapping 如下|pdo|
|afs-ss-en|AFS-SpecSheet-EN_SS-01-S0340.pdf|[11, 11]|37|SOURCE Connection – Digital input with external 24VDC|pin|
|ev-com-en|EV-Communication-Manual-EN_UM-01-S0547.pdf|[2, 2]|0|1 Overview|dip|
|bvp-com-en|BVP-COM-EN_UM-01-S0608.pdf|[7, 7]|11|2.3.1 Read holding register (03h)|dip|
|bvp-com-en|BVP-COM-EN_UM-01-S0608.pdf|[43, 43]|60|5.9 Multi-drive lite message examples|dip|
|ev-com-en|EV-Communication-Manual-EN_UM-01-S0547.pdf|[36, 36]|67|5.9 Multi-drive let message examples|dip|
|m1-ss|M1-SpecSheet_SS-01-S0647_20260827.pdf|[2, 2]|5|1.4.1. CN1 POWER CN (電源連接器)|pin|
|ev-ss-en|EV-SpecSheet-EN_SS-01-S0265.pdf|[7, 7]|23|CN4 Communication Connector|pin|
|m1-ss|M1-SpecSheet_SS-01-S0647_20260827.pdf|[3, 3]|11|1.4.6. ET-IN/ET-OUT (ETH 連接器)|pin|
|omj1e-ss|OMJ1E-SpecSheet-20260414.pdf|[5, 5]|6|UART|pin|
|dev-um-en|DEV-UserManual-EN_UM-01-S0631.pdf|[7, 7]|13|3.3.1. Power cable connection (B+/GND/U1,V1,W1/U2,V2,W2)|pin|
|m1-ss|M1-SpecSheet_SS-01-S0647_20260827.pdf|[3, 3]|10|1.4.5. CN6 I/O CN (IO 連接器)|pin|
|dev-com-en|DEV-COM-EN_UM-01-S0605.pdf|[38, 38]|49|4.8.2 Positioning operation|dip|
|bvp-ss-zh|BVP-SpecSheet_SS-01-S0595.pdf|[4, 4]|16|連接圖|pin|
|ev-ss-en|EV-SpecSheet-EN_SS-01-S0265.pdf|[7, 7]|24|CN4 Communication Connector|pin|
|ev-um|EV-UserManual_UM-01-S0271.pdf|[8, 8]|17|3.3. 連接|pin|
|afs-ss-en|AFS-SpecSheet-EN_SS-01-S0340.pdf|[7, 7]|20|CN3 Motor Power Connector|pin|
|dev-ss|DEV-SpecSheet_SS-01-S0571.pdf|[2, 2]|4|電源連接端子 (TB1/TB2/TB3/TB4)|pin|
|dev-com-en|DEV-COM-EN_UM-01-S0605.pdf|[44, 44]|61|5.9 Multi-drive lite message examples|dip|
|canopen-zh|DEXMART CANopen 說明-v8-20260115.pdf|[77, 77]|78|13.4 Multi-CMD Mapping (Multi-drive / Multi-drive Lite)|note,pdo|
|canopen-zh|DEXMART CANopen 說明-v8-20260115.pdf|[68, 71]|75|13.2.2.1 The PDO Mapping list when parameter 09-26 CANOpen PDO Mapping = 0|note,pdo|
|ev-com-en|EV-Communication-Manual-EN_UM-01-S0547.pdf|[28, 28]|49|4.9.1 Continuous (speed) operation|dip|
|rms1-ss-en|RMS1-SpecSheet-EN_20260616.pdf|[5, 5]|7|MBRAKE|pin|

### 附近有標記，未登記

|文件|PDF|頁|表序|標題|類|
|---|---|---|---|---|---|
|lc1-ss|LC1-SpecSheet_SS-01-S0699.pdf|[4, 4]|18|工作環境||
|lc1-com|LC1-通訊手冊_UM-01-S0702.pdf|[30, 30]|55|5.3.1 讀取暫存器(FC03h)||
|bvp-com-zh|BVP-通訊手冊_UM-01-S0604.pdf|[41, 42]|57|5.8 Multi-drive lite 應答信息格式 (42h, 43h)||
|ev-um|EV-UserManual_UM-01-S0271.pdf|[37, 37]|91|8.5. Multi-drive Lite 應答信息格式 (FC 42h, 43h)||
|canopen-zh|DEXMART CANopen 說明-v8-20260115.pdf|[9, 10]|5|3 Pre-defined CAN-IDs||
|bvp-com-en|BVP-COM-EN_UM-01-S0608.pdf|[4, 4]|2|2.1 Query message||
|bvp-com-zh|BVP-通訊手冊_UM-01-S0604.pdf|[45, 45]|65|A1 - 保護功能||
|ev-ss-en|EV-SpecSheet-EN_SS-01-S0265.pdf|[6, 7]|16|LED||
|m1-um-zh|M1-UserManual_UM-01-S0701.pdf|[9, 10]|13|3.4.1. 數位輸入參數||
|m1-ss|M1-SpecSheet_SS-01-S0647_20260827.pdf|[6, 7]|22|3.4. 數位輸出信號功能||
|ev-um|EV-UserManual_UM-01-S0271.pdf|[30, 30]|73|7.7. Multi-Drive 詢問信息格式 (FC65h)||
|ev-um|EV-UserManual_UM-01-S0271.pdf|[30, 30]|74|7.8. Multi-Drive 應答信息格式 (FC 66h, 67h)||
|bvp-com-zh|BVP-通訊手冊_UM-01-S0604.pdf|[39, 40]|53|5.5 Multi-drive lite 詢問信息格式 (41h)||
|dev-com-en|DEV-COM-EN_UM-01-S0605.pdf|[28, 30]|35|3.4.7 Communication parameters||
|dev-um-zh|DEV-UserManual_UM-01-S0700.pdf|[27, 28]|39|A1 -警報||
|afs-ss-en|AFS-SpecSheet-EN_SS-01-S0340.pdf|[8, 8]|26|CN4 Motor Feedback Connector (Hall model)||
|ev-um|EV-UserManual_UM-01-S0271.pdf|[9, 9]|22|3.3.1. 數位輸入信號回路||
|lc1-com|LC1-通訊手冊_UM-01-S0702.pdf|[31, 31]|57|5.4 Multi-drive 2.0 寫入信息格式||
|ev-um|EV-UserManual_UM-01-S0271.pdf|[37, 37]|92|8.5. Multi-drive Lite 應答信息格式 (FC 42h, 43h)||
|m1-ss|M1-SpecSheet_SS-01-S0647_20260827.pdf|[7, 8]|23|PWR LED||
|dev-com-zh|DEV-通訊手冊_UM-01-S0577.pdf|[39, 40]|53|5.5 Multi-drive lite 詢問信息格式 (41h)||
|dev-ss|DEV-SpecSheet_SS-01-S0571.pdf|[7, 7]|22|修訂紀錄||
|ev-um|EV-UserManual_UM-01-S0271.pdf|[12, 12]|25|3.5. 數位輸入信號功能||
|bvp-com-en|BVP-COM-EN_UM-01-S0608.pdf|[26, 28]|36|3.4.7 Communication parameters||
|ev-com-en|EV-Communication-Manual-EN_UM-01-S0547.pdf|[5, 5]|6|2.2.2 No response||
|lc1-ss|LC1-SpecSheet_SS-01-S0699.pdf|[6, 6]|25|3.4. 數位輸出信號功能||
|ev-um|EV-UserManual_UM-01-S0271.pdf|[8, 8]|12|3.3. 連接||
|ev-um|EV-UserManual_UM-01-S0271.pdf|[54, 54]|152|11.2. 故障排除與對應處置||
|m1-ss|M1-SpecSheet_SS-01-S0647_20260827.pdf|[6, 6]|21|3.3. 數位輸入信號功能||
|ev-um|EV-UserManual_UM-01-S0271.pdf|[5, 5]|6|2.5. 驅動器各部名稱與說明||

## 測試

先跑 H1 測試，缺 hr 模組收集失敗。實作後 eval/h1 eval/e1 test_mvp4.py 通過 87，另 160 子測試。
虛擬環境缺 pytest，使用系統套件。非 deploy 前後均用下列指令，收集錯誤後繼續執行。

`DEXRAG_MVP=3 PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 PYTHONPATH=/usr/lib/python3/dist-packages /data/Dexmart/rag/.venv/bin/python -m pytest --ignore=deploy --ignore=archive -q --tb=no --continue-on-collection-errors`

### 改動前

63 failed, 1000 passed, 3 skipped, 24 errors, 726 subtests passed in 208.85s (0:03:28)

```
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
FAILED eval/fact4/test_tools.py::test_current_corpus_counts - assert (58, 416...
FAILED eval/flow1/test_flow1.py::TestSealedSets::test_run_refuses_a_missing_file_before_the_engine_loads_and_sets_needs_flow
FAILED eval/proto_nonanswer/test_proto_f2.py::F2::test_differs_on_named_only
FAILED eval/proto_nonanswer/test_proto_f3.py::F3::test_off_product_off - Asse...
FAILED test_llm1_host.py::test_estimate_upper_bound - FileNotFoundError: [Err...
FAILED test_llm1_host.py::test_estimate_bounds_from_id_requests - FileNotFoun...
FAILED test_llm1_host.py::test_keys_match_llm1 - TypeError: 'NoneType' object...
FAILED test_llm1_host.py::test_latency_wiring_with_stubs - TypeError: 'NoneTy...
FAILED test_llm1_host.py::test_cmd_pack_check_v6_needs_the_committed_freeze
FAILED test_llm1_host.py::test_v6_paths_match_llm1 - TypeError: 'NoneType' ob...
FAILED test_llm1_host.py::test_estimate_v6_guarded_with_bounds - TypeError: '...
FAILED test_lookup.py::Parser::test_context_rows_and_area_rows - SystemExit: ...
FAILED test_lookup.py::Parser::test_continued_table_cites_own_chunk - StopIte...
FAILED test_lookup.py::Parser::test_ellipsis_not_expanded - StopIteration
FAILED test_lookup.py::Parser::test_escaped_pipe_kept - StopIteration
FAILED test_lookup.py::Parser::test_lookup11_merged_header_split - AssertionE...
FAILED test_lookup.py::Parser::test_merged_cell_value_cells_whole - StopItera...
FAILED test_lookup.py::Parser::test_overlap_dedupe - StopIteration
FAILED test_lookup.py::Matching::test_area_rows_never_match - SystemExit: no ...
FAILED test_lookup.py::Matching::test_labels_and_no_derived_number - SystemEx...
FAILED test_lookup.py::Matching::test_no_record - SystemExit: no lookup index...
FAILED test_lookup.py::Matching::test_order_cia402_overview_first - SystemExi...
FAILED test_lookup.py::Matching::test_range_only_without_exact - SystemExit: ...
FAILED test_lookup.py::Matching::test_round_robin_and_caps - SystemExit: no l...
FAILED test_lookup.py::Matching::test_value_conflict_6071 - SystemExit: no lo...
FAILED test_lookup.py::Item7::test_a - IndexError: list index out of range
FAILED test_lookup.py::Item7::test_b - IndexError: list index out of range
FAILED test_lookup.py::Item7::test_c - IndexError: list index out of range
FAILED test_lookup.py::Item7::test_clean - AssertionError: Lists differ: [{'r...
FAILED test_lookup.py::Item7::test_d - IndexError: list index out of range
FAILED test_lookup.py::Item7::test_f - IndexError: list index out of range
FAILED test_lookup.py::Item7::test_g_stale_load - AssertionError: 0 != 1396
FAILED test_lookup.py::Item7::test_stored_index_matches_rebuild - FileNotFoun...
FAILED test_lookup.py::Eligible::test_file_reproduces - TypeError: 'NoneType'...
FAILED test_lookup.py::SpotSample::test_strata_and_merged - SystemExit: no lo...
FAILED test_lookup.py::Sealed::test_no_sealed_path - AssertionError: 1 != 0 :...
FAILED test_verify_v3.py::test_regression_v2_sources[dev] - subprocess.Called...
FAILED test_verify_v3.py::test_regression_v2_sources[bvp] - subprocess.Called...
FAILED test_verify_v3.py::test_regression_v2_sources[ev] - subprocess.CalledP...
FAILED test_verify_v3.py::test_planted_table_cell - subprocess.CalledProcessE...
FAILED test_verify_v3.py::test_planted_fig_block - subprocess.CalledProcessEr...
FAILED test_verify_v3.py::test_fig_block_id_and_shape - subprocess.CalledProc...
FAILED test_verify_v3.py::test_fig_near_miss_values - subprocess.CalledProces...
ERROR eval/run2/test_s5.py
ERROR test_answer_check.py - TypeError: 'NoneType' object is not subscriptable
ERROR test_llm1.py - TypeError: 'NoneType' object is not subscriptable
ERROR test_package.py - TypeError: 'NoneType' object is not subscriptable
ERROR test_package2.py - TypeError: 'NoneType' object is not subscriptable
ERROR demo/test_demo.py::TestDemo::test_ask_dev_pass_question_matches_run12
ERROR demo/test_demo.py::TestDemo::test_ask_no_product_returns_clarify - File...
ERROR demo/test_demo.py::TestDemo::test_ask_overlong_question_refused - FileN...
ERROR demo/test_demo.py::TestDemo::test_clarify_followup_always_joins_the_reply
ERROR demo/test_demo.py::TestDemo::test_general_mode_matches_the_default_path
ERROR demo/test_demo.py::TestDemo::test_get_routes - FileNotFoundError: [Errn...
ERROR demo/test_demo.py::TestDemo::test_inferred_followup_joins_only_a_product_and_filler
ERROR demo/test_demo.py::TestDemo::test_inferred_followup_with_a_new_question_does_not_join
ERROR demo/test_demo.py::TestDemo::test_real_path - FileNotFoundError: [Errno...
ERROR demo/test_demo.py::TestDemo::test_reason_environment_still_forces_reasoning_for_general_requests
ERROR demo/test_demo.py::TestDemo::test_replay_llm - FileNotFoundError: [Errn...
ERROR demo/test_demo.py::TestDemo::test_resolved_pending_question_is_length_checked
ERROR demo/test_demo.py::TestDemo::test_retrieval_markers_do_not_leak_between_requests
ERROR demo/test_demo.py::TestDemo::test_think_mode_keeps_operator_enabled_thinking
ERROR demo/test_demo.py::TestDemo::test_think_mode_routes_to_reason_with_graph2_for_one_request
ERROR eval/run3/test_probe.py::Probe::test_a_reply_within_the_schema_passes_and_the_request_carries_the_anyof
ERROR eval/run3/test_probe.py::Probe::test_an_error_or_a_reply_outside_the_schema_stops_the_job
ERROR eval/run3/test_probe.py::Probe::test_the_validator_agrees_with_jsonschema
ERROR eval/run3/test_probe.py::Probe::test_without_rownum_the_probe_refuses
```

### 改動後

63 failed, 1004 passed, 3 skipped, 24 errors, 726 subtests passed in 188.35s (0:03:08)

```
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
FAILED eval/fact4/test_tools.py::test_current_corpus_counts - assert (58, 416...
FAILED eval/flow1/test_flow1.py::TestSealedSets::test_run_refuses_a_missing_file_before_the_engine_loads_and_sets_needs_flow
FAILED eval/proto_nonanswer/test_proto_f2.py::F2::test_differs_on_named_only
FAILED eval/proto_nonanswer/test_proto_f3.py::F3::test_off_product_off - Asse...
FAILED test_llm1_host.py::test_estimate_upper_bound - FileNotFoundError: [Err...
FAILED test_llm1_host.py::test_estimate_bounds_from_id_requests - FileNotFoun...
FAILED test_llm1_host.py::test_keys_match_llm1 - TypeError: 'NoneType' object...
FAILED test_llm1_host.py::test_latency_wiring_with_stubs - TypeError: 'NoneTy...
FAILED test_llm1_host.py::test_cmd_pack_check_v6_needs_the_committed_freeze
FAILED test_llm1_host.py::test_v6_paths_match_llm1 - TypeError: 'NoneType' ob...
FAILED test_llm1_host.py::test_estimate_v6_guarded_with_bounds - TypeError: '...
FAILED test_lookup.py::Parser::test_context_rows_and_area_rows - SystemExit: ...
FAILED test_lookup.py::Parser::test_continued_table_cites_own_chunk - StopIte...
FAILED test_lookup.py::Parser::test_ellipsis_not_expanded - StopIteration
FAILED test_lookup.py::Parser::test_escaped_pipe_kept - StopIteration
FAILED test_lookup.py::Parser::test_lookup11_merged_header_split - AssertionE...
FAILED test_lookup.py::Parser::test_merged_cell_value_cells_whole - StopItera...
FAILED test_lookup.py::Parser::test_overlap_dedupe - StopIteration
FAILED test_lookup.py::Matching::test_area_rows_never_match - SystemExit: no ...
FAILED test_lookup.py::Matching::test_labels_and_no_derived_number - SystemEx...
FAILED test_lookup.py::Matching::test_no_record - SystemExit: no lookup index...
FAILED test_lookup.py::Matching::test_order_cia402_overview_first - SystemExi...
FAILED test_lookup.py::Matching::test_range_only_without_exact - SystemExit: ...
FAILED test_lookup.py::Matching::test_round_robin_and_caps - SystemExit: no l...
FAILED test_lookup.py::Matching::test_value_conflict_6071 - SystemExit: no lo...
FAILED test_lookup.py::Item7::test_a - IndexError: list index out of range
FAILED test_lookup.py::Item7::test_b - IndexError: list index out of range
FAILED test_lookup.py::Item7::test_c - IndexError: list index out of range
FAILED test_lookup.py::Item7::test_clean - AssertionError: Lists differ: [{'r...
FAILED test_lookup.py::Item7::test_d - IndexError: list index out of range
FAILED test_lookup.py::Item7::test_f - IndexError: list index out of range
FAILED test_lookup.py::Item7::test_g_stale_load - AssertionError: 0 != 1396
FAILED test_lookup.py::Item7::test_stored_index_matches_rebuild - FileNotFoun...
FAILED test_lookup.py::Eligible::test_file_reproduces - TypeError: 'NoneType'...
FAILED test_lookup.py::SpotSample::test_strata_and_merged - SystemExit: no lo...
FAILED test_lookup.py::Sealed::test_no_sealed_path - AssertionError: 1 != 0 :...
FAILED test_verify_v3.py::test_regression_v2_sources[dev] - subprocess.Called...
FAILED test_verify_v3.py::test_regression_v2_sources[bvp] - subprocess.Called...
FAILED test_verify_v3.py::test_regression_v2_sources[ev] - subprocess.CalledP...
FAILED test_verify_v3.py::test_planted_table_cell - subprocess.CalledProcessE...
FAILED test_verify_v3.py::test_planted_fig_block - subprocess.CalledProcessEr...
FAILED test_verify_v3.py::test_fig_block_id_and_shape - subprocess.CalledProc...
FAILED test_verify_v3.py::test_fig_near_miss_values - subprocess.CalledProces...
ERROR eval/run2/test_s5.py
ERROR test_answer_check.py - TypeError: 'NoneType' object is not subscriptable
ERROR test_llm1.py - TypeError: 'NoneType' object is not subscriptable
ERROR test_package.py - TypeError: 'NoneType' object is not subscriptable
ERROR test_package2.py - TypeError: 'NoneType' object is not subscriptable
ERROR demo/test_demo.py::TestDemo::test_ask_dev_pass_question_matches_run12
ERROR demo/test_demo.py::TestDemo::test_ask_no_product_returns_clarify - File...
ERROR demo/test_demo.py::TestDemo::test_ask_overlong_question_refused - FileN...
ERROR demo/test_demo.py::TestDemo::test_clarify_followup_always_joins_the_reply
ERROR demo/test_demo.py::TestDemo::test_general_mode_matches_the_default_path
ERROR demo/test_demo.py::TestDemo::test_get_routes - FileNotFoundError: [Errn...
ERROR demo/test_demo.py::TestDemo::test_inferred_followup_joins_only_a_product_and_filler
ERROR demo/test_demo.py::TestDemo::test_inferred_followup_with_a_new_question_does_not_join
ERROR demo/test_demo.py::TestDemo::test_real_path - FileNotFoundError: [Errno...
ERROR demo/test_demo.py::TestDemo::test_reason_environment_still_forces_reasoning_for_general_requests
ERROR demo/test_demo.py::TestDemo::test_replay_llm - FileNotFoundError: [Errn...
ERROR demo/test_demo.py::TestDemo::test_resolved_pending_question_is_length_checked
ERROR demo/test_demo.py::TestDemo::test_retrieval_markers_do_not_leak_between_requests
ERROR demo/test_demo.py::TestDemo::test_think_mode_keeps_operator_enabled_thinking
ERROR demo/test_demo.py::TestDemo::test_think_mode_routes_to_reason_with_graph2_for_one_request
ERROR eval/run3/test_probe.py::Probe::test_a_reply_within_the_schema_passes_and_the_request_carries_the_anyof
ERROR eval/run3/test_probe.py::Probe::test_an_error_or_a_reply_outside_the_schema_stops_the_job
ERROR eval/run3/test_probe.py::Probe::test_the_validator_agrees_with_jsonschema
ERROR eval/run3/test_probe.py::Probe::test_without_rownum_the_probe_refuses
```

新增失敗 []
