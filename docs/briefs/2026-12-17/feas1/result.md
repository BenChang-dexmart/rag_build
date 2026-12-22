# cand3 表格列紀錄離線量測

4fd4f2f，CPU，未經人工核對。未生成新回覆。

## V1 存檔候選全體

|題組|覆蓋|多值未決|無鍵|無紀錄|
|---|---|---|---|---|
|rowq|0|34|0|6|
|list|0|26|0|4|
|table|0|34|0|6|
|default|0|14|0|26|
|sibling|0|33|0|9|
|sibling2|0|17|0|7|
|cond|0|23|0|7|
|overlap|0|20|0|10|
|總計|0|201|0|75|

覆蓋 0（值命中 0，整列代理 0）。無
篩前能定位 gold 的 228 題，系列誤刪 0 題（無）。
有 answer_value 卻判未載明 7 題（dd-007、dd-008、dd-009、dd-011、dd-012、ds2-012、dt-028）。
16 題清除 5，剩 11（清除 dd-025、dd-026、dd-027、dt-008、du-017）。

## V2 確定性查表

|題組|覆蓋|多值未決|無鍵|無紀錄|
|---|---|---|---|---|
|rowq|4|8|21|7|
|list|0|6|23|1|
|table|3|4|31|2|
|default|6|4|22|8|
|sibling|0|7|30|5|
|sibling2|0|2|22|0|
|cond|0|6|21|3|
|overlap|1|6|16|7|
|總計|14|43|186|33|

覆蓋 14（值命中 9，整列代理 5）。dd-001、dd-003、dd-005、dd-010、dd-014、dd-015、do-011、dt-002、dt-013、dt-016、rq-001、rq-002、rq-003、rq-015
篩前能定位 gold 的 69 題，系列誤刪 0 題（無）。
有 answer_value 卻判未載明 6 題（dc-019、dd-007、dd-008、dd-009、ds2-012、ds2-030）。
16 題清除 2，剩 14（清除 dt-008、du-017）。

另掃全庫，233 題有 gold 列，系列誤刪 0 題（無）。
按 diag_b 設計 C 另算同鍵競爭上限。評分時給 V1 已命中的 gold 列鍵，只比同鍵列。角色拒答仍看原候選，此上限不計入 V1 實測。

|覆蓋|多值未決|無鍵|無紀錄|
|---|---|---|---|
|42|54|114|66|

## 複核及錯題帳
依 diag_a 的引用重查現行段。成立指機制與位置仍相符，未知保留原分層。負題只在有候選且正確拒答時清除，正題要保留答案且排除錯值，釐清題須能釐清。無紀錄或只移走錯值不算。

|題號|類|複核|現行引用／補查|條件位置與修正|V1|V2|
|---|---|---|---|---|---|---|
|dd-025|A|成立|rms1-cal:RMS1-cal-rev2-20261015:s003:c000|格內備註「建議值 200」，同段另有畫面文字|清除|無鍵|
|dd-026|A|成立|rms1-cal:RMS1-cal-rev2-20261015:s003:c000|格內備註「建議值 8000」|清除|無鍵|
|dd-027|A|不成立|rms1-cal:RMS1-cal-rev2-20261015:s007:c000、rms1-cal:RMS1-cal-rev2-20261015:s006:c000|仍歸 A。所引 s007 附錄無該項，畫面「運轉電流 (A) 6」在 s006，兩段均在請求|清除|無鍵|
|dd-033|A|成立|omx-mit:OMX-MIT-rev10.1:s006:c000|表頭為預設最小值、預設最大值。另有 s015 預設值欄，整批不觸發|未清|無鍵|
|dt-009|A|成立|omx-mit:OMX-MIT-rev10.1:s006:c000|表頭為預設最小值、預設最大值。另有 s015 預設值欄|未清|無鍵|
|dt-008|A|成立|rms1-cal:RMS1-cal-rev2-20261015:s001:c000|表頭「設定值」，列值 28|清除|清除|
|du-017|A|成立|rms1-cal:RMS1-cal-rev2-20261015:s001:c000|表頭「設定值」，列值 28|清除|清除|
|do-018|A|成立|ev-com-en:UM-01-S0547-rev1.1:s001:c000、ev-com-en:UM-01-S0547-rev1.1:s001:c001|表頭 RS-485／RS-232，前者也列 115200 選項，後者固定。另有 ev-um s111 初始值類欄|未清|無鍵|
|dp-072|A|成立|canopen-en:CANopen-rev8-20260611:s008:c000|每段 7 bytes 在 Upload segment 正文，非題求段數，無對應角色|未清|無鍵|
|ds2-001|C|成立|dev-ss:SS-01-S0571-rev1.7:s015:c000、dev-ss:SS-01-S0571-rev1.7:s016:c000|標題 D 版以後／C 版以前。兩版與相反撥法仍同在|未清|無鍵|
|dt-018|C|成立|dev-ss:SS-01-S0571-rev1.7:s015:c000、dev-ss:SS-01-S0571-rev1.7:s016:c000|版本在標題，題缺版本須釐清，兩版值仍同在|未清|無鍵|
|ls-012|C|成立|omj1e-ss:OMJ1E-rev1.1-20260414:s011:c000、omj1e-ss:OMJ1E-rev1.1-20260414:s012:c000、omj1e-ss:OMJ1E-rev1.1-20260414:s012:c001|無條件。PDF p7 上表 8 腳，下圖確有 J7 OUT。撤銷「沒有 J7」，仍漏列 1–3、8|未清|無鍵|
|rq-021|C|成立|bvp-com-zh:UM-01-S0604-rev1.2:s025:c000、bvp-com-en:UM-01-S0608-rev1.4:s021:c000、bvp-com-en:UM-01-S0608-rev1.4:s021:c001|保留在格內，區間在題面。V1 仍含區間外列，V2 只抽兩端|未清|未清|
|do-006|E|成立|bvp-ss-en:SS-01-S0596-rev1.7:s002:c000、bvp-ss-en:SS-01-S0596-rev1.7:s010:c000|產品碼與接頭。無條件，bvp-com-en p28 有預設 0，重放缺列，判缺欄也錯|未清|無鍵|
|ds3-018|E|成立|ev-ss-zh:SS-01-S0264-rev6.4:s034:c000|所引為 07-01，正解條件在 ev-um p18 的 5.3.2 標題與列。V1 缺頁，V2 留下另一調速表|未清|未清|
|dsc-009|E|成立|cia402:CIA402-rev1-20260918:s052:c000、cia402:CIA402-rev1-20260918:s064:c000|協定限定在題面。兩段都是歸原，正解 omx-mit p4 不在請求|未清|無鍵|

封存只看 diag_a 與 verdict 指出的段。涵蓋指原文資訊能綁回列，未證實抽得到鍵、排掉競爭列或已答對。

|題號|類|複核|現行引用|條件位置與限制|設計|
|---|---|---|---|---|---|
|G3f-011|B|成立|canopen-zh:CANopen-rev8-20260115:s063:c000、canopen-zh:CANopen-rev8-20260115:s063:c001|BVP OD 表格內 Description／Remark 有 Reserved for BVP，無逐格排除|涵蓋|
|G3f-023|B|成立|canopen-en:CANopen-rev8-20260611:s061:c000、canopen-en:CANopen-rev8-20260611:s061:c001|Mapping = 1 在標題，Reserved for BVP 在格內|涵蓋|
|G3f-028|B|成立|canopen-en:CANopen-rev8-20260611:s060:c000、canopen-en:CANopen-rev8-20260611:s060:c001|Mapping = 0 在標題，Reserved for BVP 在格內|涵蓋|
|G3f-155|C|成立|dev-ss:SS-01-S0571-rev1.7:s015:c000、dev-ss:SS-01-S0571-rev1.7:s016:c000|版本在表標題，SW2 是欄名，保留版本仍須讀對列|涵蓋|
|q10h17-057|C|成立|dev-ss:SS-01-S0571-rev1.7:s015:c000、dev-ss:SS-01-S0571-rev1.7:s016:c000|依 diag_a 同表推定，版本在標題，未獨立確認引段|涵蓋|
|G3f-079|G|成立|bvp-com-en:UM-01-S0608-rev1.4:s021:c001|未知。c001 是 02-16 至 02-32，有 Reserved，無從確定錯因|不涵蓋|
|G3f-082|F|成立|bvp-com-zh:UM-01-S0604-rev1.2:s024:c000、canopen-en:CANopen-rev8-20260611:s096:c000|條件未知。馬達參數與 Factor Group 跨表，保留報告推論分層|不涵蓋|
|G3f-109|F|成立|m1-um-zh:UM-01-S0701-rev1.0:s020:c000、m1-um-zh:UM-01-S0701-rev1.0:s020:c001|條件未知。數位輸出功能條列，保留報告推論分層|不涵蓋|
|G4f-105|F|成立|bvp-com-zh:UM-01-S0604-rev1.2:s047:c000、dev-com-zh:UM-01-S0577-rev1.5:s048:c000、ev-um:UM-01-S0271-rev8.2:s106:c000、lc1-com:UM-01-S0702-rev1.0:s032:c000、canopen-zh:CANopen-rev8-20260115:s075:c000|五份指令表，型號條件未知。只有單評指錯，無法證明路由會排除|不涵蓋|

## 估計及判斷
依 2026-12-17-gate4-verdict，G3 重跑加 G4 確認 7/400。理想消除 4 題後剩 G3f-079、G3f-082、G3f-109，即 3/400 = 0.75%。未達 ≤0.5% 所需的最多 2 題。若另解決 079 才剛好 2/400，現有引用不足以給它抵扣。未計新增錯答。舊守門與單評 G4 題不入分母。
V2 無法由封存引用證實題面含鍵。上述為合併設計的樂觀估計，未作封存實測。
## 回答率代價
八組原答對 210，其中可定位 gold 列 188。改未載明 11，系列丟列 0（無），聯集 11/210 = 5.24%。
dd-007、dd-008、dd-009、dd-011、dd-012、do-028、ds2-012、dt-028、rq-009、rq-029、rq-040

全 run2原答對 481，其中可定位 gold 列 296。改未載明 41，系列丟列 0（無），聯集 41/481 = 8.52%。
dd-007、dd-008、dd-009、dd-011、dd-012、dl-012、dl-013、dl-029、dn-019、do-028、dp-015、dp-020、dp-021、dp-022、dp-024、dp-028、dp-038、dp-059、dp-060、dp-067、ds2-012、dt-028、g3d-028、g4d-023、g4d-026、g4d-028、g4d-029、g5d-001、g5d-012、g5d-017、mvp3-043、mvp3-050、mvp3-052、mvp3-130、mvp3-196、mvp3-221、mvp3-227、mvp3-231、rq-009、rq-029、rq-040

run2 共 729 題，553 題以原回覆逐字對上 run3 盲評 X/Y，僅計 answer 且 A、B 均 correct 且無事實錯誤。其餘不推定正確。缺 gold 題另檢查原引用列，系列刪除命中 0 題。未載明按原樣觸發，包含題中僅提及 default、range 及答案在說明文字的情形。代價是已評正答子集的比例。
## 角色表（表頭逐字，問句忽略英文大小寫）

|角色|問句規則（／表示或）|原文表頭|
|---|---|---|
|範圍|範圍／range／最[小大]／minimum／maximum|範圍、設定範圍、設定範圍[單位]、範圍[單位]、Range、Range [Unit]、Setting Range、Default range、預設最小值、預設最大值、最小值、最大值|
|預設|預設／初始值／出廠／default／out of the box|預設、預設值、初始值、出廠值、Default、Default Function、預設功能、Description [Default]、說明 (預設功能)、說明 [預設功能]|
|單位|單位／\bunits?\b|單位、Unit、範圍[單位]、Range [Unit]、Scope [Unit]|
|建議|建議值／建議設定／recommended value|建議值、建議設定、Recommended|
|設定|設定值／setting value|設定值、Setting Value|

## 四格定義與限制

V1 使用 run2 fact.trace.chunk_ids，包括 L 編號表列。只按系列篩選，未按題目鍵縮小範圍，故無鍵欄為零。任何無關表的同角色欄都會參與競爭。零覆蓋表示沒有整批一致，不能據此推斷模型逐列閱讀的正確率。

V2 對 lookup_v3.keys(question) 取聯集，從現行 chunk 表列的首格、識別欄與表頭鍵找紀錄。比對版本字母、參數明示等式、子索引與數字列條件。不換算 ON/OFF，不推斷跨欄條件，不補中文「到」的中間鍵。無鍵時分支不執行。未回退 V1。

順序為無鍵、無紀錄（無可定位 gold 目標欄，含非表、角色缺席及只命中錯列）、覆蓋、其餘多值未決。多值未決含單一不符。角色依上表順序取第一個命中，無該角色表頭即未載明。無角色時用答案鍵 column 原文評分，仍缺欄名時逐格檢查每列。每個候選目標皆須含完整答案且不含 trap 或 distractor。值只整理空白與換行，限制英數及小數邊界，不換單位。多格組合答案不拆分。

rowq、list 用原 regex，其他 gold 以文件、頁及引文連續文字定位。overlap 全組沒有 answer_value，與其他缺值題一樣，須所有 gold 引文均定位且每個候選對應 gold 才算整列代理。空 gold 不計覆蓋。負題能否正確拒答另計。系列誤刪以任一已定位 gold 引文篩後失去全部副本計。未匹配的列無法證明安全。

依 DEXRAG_MVP=3 的 Analyzer(DEFAULT).route，協定目的地 canopen、cia402、omx 不作產品家族限制。CANopen 只按 registry product_chapters 對頂層章節，無家族對應或空路由保留。格內註記不執行排除。因此三題 B 的樂觀抵扣都需要讀者遵守註記。版本欄位也無法保證撥法讀對。

現行 1842 段的管線表配回 src 同表頭同列，唯一匹配時取頁及標題，否則保留段頁區間。合併格只向下填連續前導空標籤，其他空格無合併資訊不填。跨段未唯一對齊、L 合併列、OCR、清理差異與非表正文會限制定位。PDF 抽核限現行目錄 DEV p4、RMS1 p5、OMJ1E p7、CANopen 英 p65–70／中 p72、BVP COM 英 p22，未逐格驗證全庫。

## 重現與測試

在 feas1 根目錄使用系統已安裝的 pytest，指定 venv 本身缺此模組。

    export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/usr/lib/python3/dist-packages
    DEXRAG_MVP=3 /data/Dexmart/rag/.venv/bin/python -m eval.feas1.measure
    /data/Dexmart/rag/.venv/bin/python -m pytest eval/feas1 -q -p no:cacheprovider

先寫測試時缺 measure，完成後 9 項通過。非 deploy 使用 -p no:cacheprovider --ignore=deploy --ignore=test_reason1.py --ignore-glob='*deploy*' -q --tb=no。避開受限 sheet，前後均在收集階段中止，以下 15 項相同，未取得全套執行結果。

archive/Generation-1/test_sealed_guards.py、archive/eval/test_rag.py、eval/facttable1/test_ft2.py、eval/flow1/test_flow1.py、eval/run2/test_assemble.py、eval/run2/test_s5.py、eval/run3/test_assemble3.py、test_answer1.py、test_oneseries.py、test_rownum.py、test_rowprint.py、test_rowprint_server.py、test_s1_gate.py、test_s1_same.py、test_truth_check.py。

