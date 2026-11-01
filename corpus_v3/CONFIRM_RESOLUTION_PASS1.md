# CONFIRM resolution pass 1

範圍：原 `CONFIRM.md` 第 1 節的 89 個 `[待確認]`。原則：來源印刷錯誤與來源遮擋不再混入「工程部決策」；只有無法由現有手冊內部證據裁決的工程規格衝突才保留。

| 文件 | 頁 | 原疑點 | 第一輪判定 | 建議處理 |
|---|---:|---|---|---|
| afs-ss-en | p2 | Ver. and Mark cells empty in PDF | 來源空白（非判讀失敗） | 保留空白；移除 [待確認]。 |
| bvp-ss-en | p1 | PDF prints "3"; Y3 elsewhere on page | 可定案：`3` 應為 `Y3` | 正規化為 `3 SINK logic digital outputs (Y1, Y2, Y3)`；保留 source typo 註記。 |
| bvp-ss-en | p6 | description may belong to another row | 可定案：英文 Alarm 說明列錯位 | Use Chinese p6 row mapping. 移除 [待確認]，另註英文 PDF row-shift error。 |
| bvp-ss-en | p6 | description may belong to another row | 可定案：英文 Alarm 說明列錯位 | Use Chinese p6 row mapping. 移除 [待確認]，另註英文 PDF row-shift error。 |
| bvp-ss-en | p6 | description may belong to another row | 可定案：英文 Alarm 說明列錯位 | Use Chinese p6 row mapping. 移除 [待確認]，另註英文 PDF row-shift error。 |
| bvp-ss-en | p6 | description may belong to another row | 可定案：英文 Alarm 說明列錯位 | Use Chinese p6 row mapping. 移除 [待確認]，另註英文 PDF row-shift error。 |
| bvp-ss-en | p6 | description may belong to another row | 可定案：英文 Alarm 說明列錯位 | Use Chinese p6 row mapping. 移除 [待確認]，另註英文 PDF row-shift error。 |
| bvp-ss-zh | p2 | outlined labels B-, B+, U, V, W have no text layer | 影像可直接確認 | 補入圖中文字 `B-`, `B+`, `U`, `V`, `W`；不是工程疑點。 |
| bvp-ss-zh | p4 | outlined labels 驅動器, EM Brake, Motor1 have no text layer | 影像可直接確認 | 補入圖中文字 `驅動器`, `EM Brake`, `Motor1`；不是工程疑點。 |
| canopen-en | p105 | bit columns differ from Bit descriptions below | 可定案：Statusword 功能列整體錯位 | 以位元說明為準：bit0 rtso, bit1 so, bit2 oe, bit3 f, bit4 ve, bit5 qs, bit6 sod, bit7 w, bit8 ms, bit9 rm, bit10 tr, bit11 ila, bits12-13 oms, bits14-15 ms。保留 PDF table-shift 註記。 |
| canopen-en | p130 | row is Homing acceleration; PDF prints Deceleration | 可定案：`Deceleration` 為該列誤植 | 609Ah 正規化為 `Homing acceleration / Acceleration`；來源原文仍註記 Deceleration。 |
| canopen-en | p148 | faint taskbar text partly hidden by dialog | 來源截圖被 UI/紅框/邊界遮擋 | 不再列工程 [待確認]。只抄可見字；不可見部分標 `[source obscured]`，除非同頁正文或另一語版能逐字證明。 |
| canopen-en | p149 | second Type item partly hidden by red box; only the end of the label is visible | 來源截圖被 UI/紅框/邊界遮擋 | 不再列工程 [待確認]。只抄可見字；不可見部分標 `[source obscured]`，除非同頁正文或另一語版能逐字證明。 |
| canopen-en | p156 | value cut at top edge | 來源截圖被 UI/紅框/邊界遮擋 | 不再列工程 [待確認]。只抄可見字；不可見部分標 `[source obscured]`，除非同頁正文或另一語版能逐字證明。 |
| canopen-en | p160 | cut off at the top edge of the screenshot | 來源截圖被 UI/紅框/邊界遮擋 | 不再列工程 [待確認]。只抄可見字；不可見部分標 `[source obscured]`，除非同頁正文或另一語版能逐字證明。 |
| canopen-en | p160 | partly covered by the context menu | 來源截圖被 UI/紅框/邊界遮擋 | 不再列工程 [待確認]。只抄可見字；不可見部分標 `[source obscured]`，除非同頁正文或另一語版能逐字證明。 |
| canopen-en | p160 | cut off by the context menu | 來源截圖被 UI/紅框/邊界遮擋 | 不再列工程 [待確認]。只抄可見字；不可見部分標 `[source obscured]`，除非同頁正文或另一語版能逐字證明。 |
| canopen-en | p160 | cut off by the context menu | 來源截圖被 UI/紅框/邊界遮擋 | 不再列工程 [待確認]。只抄可見字；不可見部分標 `[source obscured]`，除非同頁正文或另一語版能逐字證明。 |
| canopen-en | p160 | cut off by the context menu | 來源截圖被 UI/紅框/邊界遮擋 | 不再列工程 [待確認]。只抄可見字；不可見部分標 `[source obscured]`，除非同頁正文或另一語版能逐字證明。 |
| canopen-en | p160 | cut off by the context menu | 來源截圖被 UI/紅框/邊界遮擋 | 不再列工程 [待確認]。只抄可見字；不可見部分標 `[source obscured]`，除非同頁正文或另一語版能逐字證明。 |
| canopen-en | p160 | cut off by the context menu | 來源截圖被 UI/紅框/邊界遮擋 | 不再列工程 [待確認]。只抄可見字；不可見部分標 `[source obscured]`，除非同頁正文或另一語版能逐字證明。 |
| canopen-en | p160 | cut off by the context menu | 來源截圖被 UI/紅框/邊界遮擋 | 不再列工程 [待確認]。只抄可見字；不可見部分標 `[source obscured]`，除非同頁正文或另一語版能逐字證明。 |
| canopen-en | p162 | row cut off at the bottom edge of the screenshot | 來源截圖被 UI/紅框/邊界遮擋 | 不再列工程 [待確認]。只抄可見字；不可見部分標 `[source obscured]`，除非同頁正文或另一語版能逐字證明。 |
| canopen-en | p162 | row cut off at the bottom edge of the table | 來源截圖被 UI/紅框/邊界遮擋 | 不再列工程 [待確認]。只抄可見字；不可見部分標 `[source obscured]`，除非同頁正文或另一語版能逐字證明。 |
| canopen-en | p162 | cut off at the combobox edge | 來源截圖被 UI/紅框/邊界遮擋 | 不再列工程 [待確認]。只抄可見字；不可見部分標 `[source obscured]`，除非同頁正文或另一語版能逐字證明。 |
| canopen-en | p162 | cut off at the bottom edge of the screenshot | 來源截圖被 UI/紅框/邊界遮擋 | 不再列工程 [待確認]。只抄可見字；不可見部分標 `[source obscured]`，除非同頁正文或另一語版能逐字證明。 |
| canopen-en | p162 | row edge covered by the red frame | 來源截圖被 UI/紅框/邊界遮擋 | 不再列工程 [待確認]。只抄可見字；不可見部分標 `[source obscured]`，除非同頁正文或另一語版能逐字證明。 |
| canopen-en | p163 | cut off at the bottom edge of the screenshot | 來源截圖被 UI/紅框/邊界遮擋 | 不再列工程 [待確認]。只抄可見字；不可見部分標 `[source obscured]`，除非同頁正文或另一語版能逐字證明。 |
| canopen-en | p163 | cut off by the value column | 來源截圖被 UI/紅框/邊界遮擋 | 不再列工程 [待確認]。只抄可見字；不可見部分標 `[source obscured]`，除非同頁正文或另一語版能逐字證明。 |
| canopen-en | p163 | cut off at the bottom edge of the screenshot | 來源截圖被 UI/紅框/邊界遮擋 | 不再列工程 [待確認]。只抄可見字；不可見部分標 `[source obscured]`，除非同頁正文或另一語版能逐字證明。 |
| canopen-en | p163 | cut off at the bottom edge of the screenshot | 來源截圖被 UI/紅框/邊界遮擋 | 不再列工程 [待確認]。只抄可見字；不可見部分標 `[source obscured]`，除非同頁正文或另一語版能逐字證明。 |
| canopen-en | p164 | cut off at the bottom edge of the screenshot | 來源截圖被 UI/紅框/邊界遮擋 | 不再列工程 [待確認]。只抄可見字；不可見部分標 `[source obscured]`，除非同頁正文或另一語版能逐字證明。 |
| canopen-en | p164 | partly covered by the red frame | 來源截圖被 UI/紅框/邊界遮擋 | 不再列工程 [待確認]。只抄可見字；不可見部分標 `[source obscured]`，除非同頁正文或另一語版能逐字證明。 |
| canopen-en | p164 | partly covered by the red frame | 來源截圖被 UI/紅框/邊界遮擋 | 不再列工程 [待確認]。只抄可見字；不可見部分標 `[source obscured]`，除非同頁正文或另一語版能逐字證明。 |
| canopen-en | p164 | partly covered by the red frame | 來源截圖被 UI/紅框/邊界遮擋 | 不再列工程 [待確認]。只抄可見字；不可見部分標 `[source obscured]`，除非同頁正文或另一語版能逐字證明。 |
| canopen-en | p164 | cut off at the bottom edge of the screenshot | 來源截圖被 UI/紅框/邊界遮擋 | 不再列工程 [待確認]。只抄可見字；不可見部分標 `[source obscured]`，除非同頁正文或另一語版能逐字證明。 |
| canopen-en | p164 | cut off at the right edge of the screenshot | 來源截圖被 UI/紅框/邊界遮擋 | 不再列工程 [待確認]。只抄可見字；不可見部分標 `[source obscured]`，除非同頁正文或另一語版能逐字證明。 |
| canopen-en | p164 | cut off at the bottom edge of the screenshot | 來源截圖被 UI/紅框/邊界遮擋 | 不再列工程 [待確認]。只抄可見字；不可見部分標 `[source obscured]`，除非同頁正文或另一語版能逐字證明。 |
| canopen-en | p166 | cut off at the bottom edge of the screenshot | 來源截圖被 UI/紅框/邊界遮擋 | 不再列工程 [待確認]。只抄可見字；不可見部分標 `[source obscured]`，除非同頁正文或另一語版能逐字證明。 |
| canopen-en | p166 | value highlighted, not legible in the image | 來源截圖被 UI/紅框/邊界遮擋 | 不再列工程 [待確認]。只抄可見字；不可見部分標 `[source obscured]`，除非同頁正文或另一語版能逐字證明。 |
| canopen-en | p167 | 660 or 680 unclear | 影像高解析確認為 `680mV` | 使用 `680mV`；移除 [待確認]。 |
| canopen-en | p167 | asterisk count approximate | 影像高解析可見 `Width=*****` | 保留 5 個星號；移除 [待確認]。 |
| canopen-zh | p108 | 表格列為 bit 2，下方說明為 bit 0 | 可定案：Statusword 功能列整體錯位 | 以位元說明為準：bit0 rtso, bit1 so, bit2 oe, bit3 f, bit4 ve, bit5 qs, bit6 sod, bit7 w, bit8 ms, bit9 rm, bit10 tr, bit11 ila, bits12-13 oms, bits14-15 ms。保留 PDF table-shift 註記。 |
| canopen-zh | p146 | figure prints 60B7h; p148 table lists 6087h | 可定案：圖中 `60B7h` 為誤植 | Torque slope 物件號正規化為 `6087h`；同手冊其他表與物件表皆為 6087h。 |
| canopen-zh | p152 | faint text behind dialog | 來源截圖被 UI/紅框/邊界遮擋 | 不再列工程 [待確認]。只抄可見字；不可見部分標 `[source obscured]`，除非同頁正文或另一語版能逐字證明。 |
| canopen-zh | p152 | faint text behind dialog | 來源截圖被 UI/紅框/邊界遮擋 | 不再列工程 [待確認]。只抄可見字；不可見部分標 `[source obscured]`，除非同頁正文或另一語版能逐字證明。 |
| canopen-zh | p152 | cut at pane edge | 來源截圖被 UI/紅框/邊界遮擋 | 不再列工程 [待確認]。只抄可見字；不可見部分標 `[source obscured]`，除非同頁正文或另一語版能逐字證明。 |
| canopen-zh | p152 | faint text behind dialog | 來源截圖被 UI/紅框/邊界遮擋 | 不再列工程 [待確認]。只抄可見字；不可見部分標 `[source obscured]`，除非同頁正文或另一語版能逐字證明。 |
| canopen-zh | p153 | second Type entry, first word hidden by the red highlight box | 來源截圖被 UI/紅框/邊界遮擋 | 不再列工程 [待確認]。只抄可見字；不可見部分標 `[source obscured]`，除非同頁正文或另一語版能逐字證明。 |
| canopen-zh | p154 | row under the menu is not legible | 來源截圖被 UI/紅框/邊界遮擋 | 不再列工程 [待確認]。只抄可見字；不可見部分標 `[source obscured]`，除非同頁正文或另一語版能逐字證明。 |
| canopen-zh | p156 | names cut by the context menu; visible prefixes only | 來源截圖被 UI/紅框/邊界遮擋 | 不再列工程 [待確認]。只抄可見字；不可見部分標 `[source obscured]`，除非同頁正文或另一語版能逐字證明。 |
| canopen-zh | p158 | row cut at the figure edge, last digit uncertain | 來源截圖被 UI/紅框/邊界遮擋 | 不再列工程 [待確認]。只抄可見字；不可見部分標 `[source obscured]`，除非同頁正文或另一語版能逐字證明。 |
| canopen-zh | p160 | names cut by the context menu; visible prefixes only | 來源截圖被 UI/紅框/邊界遮擋 | 不再列工程 [待確認]。只抄可見字；不可見部分標 `[source obscured]`，除非同頁正文或另一語版能逐字證明。 |
| canopen-zh | p162 | last letter cut by the context menu | 來源截圖被 UI/紅框/邊界遮擋 | 不再列工程 [待確認]。只抄可見字；不可見部分標 `[source obscured]`，除非同頁正文或另一語版能逐字證明。 |
| canopen-zh | p162 | left character cut by the context menu | 來源截圖被 UI/紅框/邊界遮擋 | 不再列工程 [待確認]。只抄可見字；不可見部分標 `[source obscured]`，除非同頁正文或另一語版能逐字證明。 |
| canopen-zh | p162 | cut at pane edge | 來源截圖被 UI/紅框/邊界遮擋 | 不再列工程 [待確認]。只抄可見字；不可見部分標 `[source obscured]`，除非同頁正文或另一語版能逐字證明。 |
| canopen-zh | p166 | row top covered by red highlight box | 來源截圖被 UI/紅框/邊界遮擋 | 不再列工程 [待確認]。只抄可見字；不可見部分標 `[source obscured]`，除非同頁正文或另一語版能逐字證明。 |
| canopen-zh | p170 | field shows cursor only, value not legible | 來源截圖被 UI/紅框/邊界遮擋 | 不再列工程 [待確認]。只抄可見字；不可見部分標 `[source obscured]`，除非同頁正文或另一語版能逐字證明。 |
| cia402 | p9 | 功能列較位元說明（rtso bit 0 … ms bits 14-15）整體左移兩欄，照印 | 可定案：Statusword 功能列整體錯位 | 以位元說明為準：bit0 rtso, bit1 so, bit2 oe, bit3 f, bit4 ve, bit5 qs, bit6 sod, bit7 w, bit8 ms, bit9 rm, bit10 tr, bit11 ila, bits12-13 oms, bits14-15 ms。保留 PDF table-shift 註記。 |
| dev-com-en | p44 | PDF 印 0000 0000 0011b，但 Data 為 23h（應為 0000 0010 0011b） | 可定案：bit string 印刷錯誤 | Data `23h` = `0000 0010 0011b`；正規化 bit string 為 `0000 0010 0011b`，保留 PDF typo 註記。 |
| dev-com-en | p44 | PDF 印 0000 0000 0011b，但 Data 為 23h（應為 0000 0010 0011b） | 可定案：bit string 印刷錯誤 | Data `23h` = `0000 0010 0011b`；正規化 bit string 為 `0000 0010 0011b`，保留 PDF typo 註記。 |
| dev-com-zh | p5 | glyph U+F0E0 | 可定案：U+F0E0 是箭頭 glyph | 正規化為 `→`：`詢問 03h → 例外應答: 83h`。 |
| dev-um-zh | p20 | image shows Vin_v | 可定案：`文_v` 應為 `Vin_v` | 正規化句子為 `Vin_v 是映射的虛擬電壓[V]。`（兩處）。 |
| dev-um-zh | p20 | image shows Vin_v | 可定案：`文_v` 應為 `Vin_v` | 正規化句子為 `Vin_v 是映射的虛擬電壓[V]。`（兩處）。 |
| ev-ss-zh | p6 | +5VDC 符號未標示接到哪一端子 | 可定案：圖中的 +5VDC/0V 為內部電源 rail | 不要硬綁定到未標出的 connector pin；以 schematic rail 標籤保存。移除工程 [待確認]。 |
| ev-ss-zh | p6 | 0V 符號未標示接到哪一端子 | 可定案：圖中的 +5VDC/0V 為內部電源 rail | 不要硬綁定到未標出的 connector pin；以 schematic rail 標籤保存。移除工程 [待確認]。 |
| ev-ss-zh | p6 | +5VDC 符號未標示接到哪一端子 | 可定案：圖中的 +5VDC/0V 為內部電源 rail | 不要硬綁定到未標出的 connector pin；以 schematic rail 標籤保存。移除工程 [待確認]。 |
| ev-ss-zh | p7 | 0V 符號未標示接到哪一端子 | 可定案：圖中的 +5VDC/0V 為內部電源 rail | 不要硬綁定到未標出的 connector pin；以 schematic rail 標籤保存。移除工程 [待確認]。 |
| ev-ss-zh | p7 | +5VDC 符號未標示接到哪一端子 | 可定案：圖中的 +5VDC/0V 為內部電源 rail | 不要硬綁定到未標出的 connector pin；以 schematic rail 標籤保存。移除工程 [待確認]。 |
| ev-um | p3 | link target not in text layer | 來源沒有可恢復的 link target 文字 | 保留可見句子 `E.00 ...請參閱`；不要虛構超連結目標，改標 source-link-missing。 |
| ev-um | p5 | link target not in text layer | 來源沒有可恢復的 link target 文字 | 保留可見句子 `E.00 ...請參閱`；不要虛構超連結目標，改標 source-link-missing。 |
| ev-um | p7 | link target not in text layer | 來源沒有可恢復的 link target 文字 | 保留可見句子 `E.00 ...請參閱`；不要虛構超連結目標，改標 source-link-missing。 |
| ev-um | p8 | link target not in text layer | 來源沒有可恢復的 link target 文字 | 保留可見句子 `E.00 ...請參閱`；不要虛構超連結目標，改標 source-link-missing。 |
| ev-um | p53 | PDF prints bits 0 and 1 in one cell; no separate bit 0 description printed | 可定案：Parity 是 bits 0-1 的 2-bit field | 整理為 bits 0-1 Parity (00 None, 01 Odd, 10 Even), bit2 Stop Bits, bit3 Data Bits, bit4 exception-response format, bits5-15 reserved。 |
| lc1-ss | p1 | 與 p5 3.1 工作環境溫度 0℃ ~ 40℃ 下限不同 | 需工程部決策：同一份 PDF 真實矛盾 | p1 `工作溫度 -20~40℃` vs p5 `工作環境溫度 0~40℃`。清理不能自行選一個；暫保留兩值與 conflict flag。 |
| lc1-ss | p1 | p5 3.2 圖中標註 25.36 mm | 可解釋為 nominal vs drawing dimension | 規格表 `(80)*(55)*(26) mm` 保留為名義尺寸；尺寸圖保留 `80.0 × 55.0 × 25.36 mm`。不強制改成單一值。 |
| lc1-ss | p2 | p4 2. 接線圖 pin 3 標示為 Y0 | 需工程部決策：J6 pin 3/4 在表與接線圖對調 | 表：pin3=Y1_OUT, pin4=Y0_OUT；圖：pin3=Y0, pin4=Y1。不要自行改 pinout。 |
| lc1-ss | p2 | p4 2. 接線圖 pin 4 標示為 Y1 | 需工程部決策：J6 pin 3/4 在表與接線圖對調 | 表：pin3=Y1_OUT, pin4=Y0_OUT；圖：pin3=Y0, pin4=Y1。不要自行改 pinout。 |
| lc1-ss | p3 | 06-06 X5(A0X) 初始值 0 對應 A-IN (A0X) | 可定案：名稱層級不同，不衝突 | A0X 是端子/訊號名，`SPD-IN` 是預設功能，06-06 的 function 0 `A-IN (A0X)` 是功能選項。三者可同時保留。 |
| lc1-ss | p4 | 表 1.4.5 pin 3 為 Y1_OUT | 需工程部決策：J6 pin 3/4 在表與接線圖對調 | 表：pin3=Y1_OUT, pin4=Y0_OUT；圖：pin3=Y0, pin4=Y1。不要自行改 pinout。 |
| lc1-ss | p4 | 表 1.4.5 pin 4 為 Y0_OUT | 需工程部決策：J6 pin 3/4 在表與接線圖對調 | 表：pin3=Y1_OUT, pin4=Y0_OUT；圖：pin3=Y0, pin4=Y1。不要自行改 pinout。 |
| lc1-ss | p5 | p1 1.2 工作溫度 -20 ~ 40 ℃ | 需工程部決策：同一份 PDF 真實矛盾 | 同上，-20~40℃ vs 0~40℃。 |
| m1-um-en | p14 | image shows SLIGHT-POKESKEEPING | 可定案：影像拼字錯誤 | 正規化狀態名為 `SLIGHT-POSKEEPING`；圖像 `SLIGHT-POKESKEEPING` 保留 typo 註記。 |
| oms2-ss | p2 | printed as 1Mp, possibly a unit typo; kept as printed | 可定案為單位缺字 | CANopen bit rate 正規化顯示為 `1 Mbps`，並註記 PDF 印為 `1Mp`。 |
| oms2-ss | p6 | printed beside pins 2 and 3; association unclear | 影像可定案 | `0 to 5V single-ended` 標註適用 J3 pins 1-4：ENC1-A-OUT, ENC1-B-OUT, ENC2-A-OUT, ENC2-B-OUT。 |
| rms1-cal | p3 | figure p3-f1 shows Limit ±256 | 需工程部/軟體規格決策：真實矛盾 | UI 顯示 `Limit ±256`，本文寫 `-255 ~ 255`。不應由文件清理推定哪個是實際驗收邏輯。 |
| rms1-cal | p4 | 校正目標 field hidden by dialog | 來源被對話框遮擋 | 不要補不可見值；可保留欄位名，值標 `[source obscured]`。 |
| rms1-cal | p4 | 150, 200, 250 partly hidden by red annotation | 可由座標軸規律推知，但屬推論 | 若做語義資料可記為 0,50,100,150,200,250,300,350 並標 inferred；若要求逐字轉錄則被遮擋的 150/200/250 不補。 |
| rms1-cal | p4 | tilde may be covered by red line | 影像可直接確認 `0 ~ 359` | 使用 `0 ~ 359`；移除 [待確認]。 |

## 統計

- 來源截圖被 UI/紅框/邊界遮擋: 43
- 可定案：英文 Alarm 說明列錯位: 5
- 可定案：圖中的 +5VDC/0V 為內部電源 rail: 5
- 來源沒有可恢復的 link target 文字: 4
- 需工程部決策：J6 pin 3/4 在表與接線圖對調: 4
- 可定案：Statusword 功能列整體錯位: 3
- 影像可直接確認: 2
- 可定案：bit string 印刷錯誤: 2
- 可定案：`文_v` 應為 `Vin_v`: 2
- 需工程部決策：同一份 PDF 真實矛盾: 2
- 來源空白（非判讀失敗）: 1
- 可定案：`3` 應為 `Y3`: 1
- 可定案：`Deceleration` 為該列誤植: 1
- 影像高解析確認為 `680mV`: 1
- 影像高解析可見 `Width=*****`: 1
- 可定案：圖中 `60B7h` 為誤植: 1
- 可定案：U+F0E0 是箭頭 glyph: 1
- 可定案：Parity 是 bits 0-1 的 2-bit field: 1
- 可解釋為 nominal vs drawing dimension: 1
- 可定案：名稱層級不同，不衝突: 1
- 可定案：影像拼字錯誤: 1
- 可定案為單位缺字: 1
- 影像可定案: 1
- 需工程部/軟體規格決策：真實矛盾: 1
- 來源被對話框遮擋: 1
- 可由座標軸規律推知，但屬推論: 1
- 影像可直接確認 `0 ~ 359`: 1