# (b)「預設有據」規則 CPU 驗收結果 2026-11-25

- 依據：`reviews/2026-11-25-fable-post-final2.md` (b)；PM brief（只動 `mvp4.check` 後置過濾；欄名從 corpus／index 全部表頭列舉；不看 `eval/table/` 選欄名；不讀封存題）。
- 開發者：claude_2 派的 Opus 5.5 開發 agent。只用 CPU、只用開發題。
- **結論：驗收不過 → 依規定不合併、不做 v3。** 兩位評審都判 correct 的句子被丟 1 句（dt-035），answer→abstain 除了預期的 dt-008 之外還有 4 題（dt-035，以及這兩場沒有評審的 do-005、do-028、dp-024）。
- 程式改動沒有進 `mvp4.py`。完整改動（`mvp4.py`＋`test_mvp4.py`）存成 `eval/default_rule/default_rule.patch`，`git apply` 就能重現；工作樹的 `mvp4.py`、`test_mvp4.py` 維持 HEAD。

## 一、實作內容（patch，未合併）

- `check()` 改名為 `_check()`。新的 `check()` 先呼叫它；結果是保留（tuple）時，再跑 `default_stated()`。不成立就回傳 `default not stated`。四條保留路徑（節標題、quote_extra、computed、一般）都會經過。開關 `DEXRAG_DEFAULT`，預設開。
- 觸發字：`預設|预设|出廠|出厂|初始(?!化)|默認|默认|缺省|default|factory|initial`。排除「初始化／initialization」。
- 只有引文對上某個表格資料列，而且該表找得到表頭時，才會檢查。表頭沿用 `table_rows` 的表格身分，跨頁續表也算。找不到表頭的表、散文引文、不在 corpus_v3 的 passage（工程案例）一律放行。引文對上多列時，只要任一列成立就放行。
- 預設類欄名：先用 `eval/default_rule/headers.py` 列舉 `corpus_v3/src/*.md` 的全部表頭格，index 的 1,834 個 chunk 結果相同。凡欄名印著「預設／Default／初始值」的都收：`預設`(89)、`Default`(67)、`初始值`(36)、`預設值`、`預設最小值`、`預設最大值`、`預設功能`、`說明 [預設功能]`、`說明 (預設功能)`、`Description (Default Function)`、`Description [Default]`、`Default Function`、`Default range`、`預設對應 / …設定方式`(4)。排除三類：一格整句的表頭（「…，預設為 Modbus RTU。」）、`Reset / …`、`DATA Definition…`。語料沒有任何「出廠／factory」表頭。
- 值相等的判定：
  - 沿用 FT-2 v2 的 `_values`／`_same`。只比數字與 hex；含數字的識別字（M1、SW2-1）和參數號（09-20）不算值；≤4 位 hex 可以是 8 位 hex 格裡位元組對齊的一段。
  - 預設格裡沒有數字時（功能名、依機種），句子必須含有整格文字或其中一行（`<br>` 分行）。
  - 空格或「-」視為沒有寫預設值。
- 豁免（我的解讀，送審時請 reviewer 判斷）：
  - 句子本身說「未列／沒有列出預設」的不丟。
  - 引文本身印了預設字樣的（例如說明格寫「預設為 X」）不丟，因為手冊在引文裡已經寫了預設。
  - 這兩項豁免只會讓句子保留，不會讓句子被丟。照 brief 字面、不加豁免的規則，丟的句子只會等於或多於下面量到的數字，所以「驗收不過」的結論不受這兩項解讀影響。
- 讀取範圍補充：為了確認沿用的 final1 判決對應的回覆沒有變，另外讀了 `/data/final1-sealed/run_final1_330d4c9/out/` 底下六個開發列資料夾。這些都是開發題，但不在 brief 寫明的例外路徑內，請 PM 確認是否可接受。這次讀取不影響任何數字。
- 回覆：全部句子都被丟、而且至少一句的理由是 `default not stated` 時，status 仍是 `abstain`，reply 前面加一句「手冊沒有列出這個項目的預設值。」（英文 "The manuals do not list a default value for this."），後面接原本的 `ABSTAIN` 轉人工句。`flow.fixed` 對同為 abstain 的 fact 會原樣保留。

## 二、驗收數字（final2 開發題 507 題重放）

- 執行指令：`git apply eval/default_rule/default_rule.patch && DEXRAG_MVP=3 DEXRAG_ROUTE=rule DEXRAG_TWIN=0 python3 eval/default_rule/replay.py`，輸出在 `eval/default_rule/replay.out`。
- 讀取範圍：只讀 `/data/final1-sealed/run/out/` 底下六個開發列資料夾（dev、dev_neg、dev_overlap、dev_proto、dev_sel、dev_table），程式寫死、不 glob，不碰 `old_off`。另外讀 final1 同名開發列資料夾，確認沿用 final1 判決的列回覆逐字相同。結果 0 列不同。
- 判決：final2 有判的用 final2 的 `J{1,2}.jsonl`，否則用 final1 的；檔名先 `removesuffix('.jsonl')`，再取點號前的部分當題組名。兩位都判 correct 的回覆有 50 則、共 83 句。
- fact 句的重建方式：開關關閉時，用 `trace.chunk_ids` 重建 passage，逐一試出原本保留的 passage 與頁碼；開關打開後，用同一個 passage 再跑一次。534 句中重建 532 句，2 句重建不到，改成直接套規則。直接套規則與完整重跑的結果一致，不一致 0。reply 句（評審看到的 617 句）一律直接套規則，對非 check 路徑（選型等）來說是保守上限。

| 項目 | 結果 | 門檻 |
|---|---|---|
| 兩位都判 correct 的句子被丟 | **1**（dt-035） | 0 → **不過** |
| answer→abstain（扣掉預期的 dt-008） | **4**（dt-035；do-005、do-028、dp-024 這兩場沒有評審） | 0 → **不過** |
| dt-008「出廠預設值為 28」 | 被丟，answer→abstain，回覆改成「手冊沒有列出…預設值」＋轉人工 | 要被丟 → 達成 |
| dt-010 | 仍是 abstain，沒有變 | 不變 → 達成 |
| dt-009「Kp 的預設最小值為 0」 | **放行**（引文是 omx-mit p5「預設最小值」欄＝0，欄名在列舉集合內）。照實記錄，沒有為它調整欄名 | 記錄 |
| 被丟句數（去重前） | fact 9、reply 9 | — |

## 三、被丟的句子逐一分類

| 題 | 句子 | 表頭／原因 | 判決 |
|---|---|---|---|
| dt-008 | RMS1 01-01 出廠預設值為 28 | `參數 \| 設定值 \| 備註`，沒有預設欄 | final2 兩位 wrong（目標，正確擋下） |
| do-018 | RS-485 預設 9600 bps | 引文對上的列沒有預設欄 | dev2 J1：wrong＋事實錯誤（手冊沒寫 RS-485 預設值）→ 正確擋下（舊場判決，僅供參考） |
| **dt-035** | J6 第 4 腳 Y0 預設功能為 SPD-OUT | `說明 [預設功能]` 欄，格內是「數位輸出 Y0 [SPD-OUT]」，預設值是方括號裡那一段。整格文字比對對不上 | **final2 兩位 correct → 誤丟** |
| do-005 | DEV 出廠時通訊口預設為 RS485 | `預設` 欄＝0，描述格寫「0=RS485」。句子寫的是代碼的意思，沒有寫代碼 0 | dev2 J1 correct（舊場）→ 誤丟 |
| do-028、dp-015、dp-024 | RPDO2 00h、TPDO EventTime 0Ah、RPDO3 預設映射 | canopen 表頭是 `參考值`／`Reference Value`（共 115 個表頭）。欄名不叫預設，所以判成沒有預設欄 | do-028 dev2 J1 correct（舊場）；dp-015、dp-024 沒有判決 → 誤丟（至少 do-028） |
| g5d-013 | factory default value is 300 | `Def.` 欄＝300。列舉時的搜尋樣式沒有涵蓋縮寫 `Def.`（13 個表頭），屬於列舉漏掉 | upd1 J1 correct（舊場）→ 誤丟 |

誤丟分四類，都是一般問題，不是單一題目的特例：
1. **預設值嵌在說明格裡**：`[預設功能]` 括號表示法，dt-035。
2. **預設格是代碼，句子寫代碼的意思**：「0=RS485」，do-005。
3. **欄名沒有「預設」字樣，但手冊和評審都把它當預設**：CANopen 的 `參考值／Reference Value`，do-028、dp-015、dp-024。
4. **縮寫欄名漏列**：`Def.`，g5d-013。

第 1、2 類是規則本身「句子必須含有和預設格相同的值」造成的。第 3、4 類是欄名集合的問題。依 brief，任一句正確句被丟就不合併、不做 v3，所以以上都沒有修，只記錄。

## 四、測試

- 單元測試：patch 在 `test_mvp4.py` 加了 `DefaultStated` 7 項，用真實語料列 rms1-cal 01-01、omx-mit 07-24。涵蓋：非預設欄被丟；設定值、未列、初始化這三種寫法保留；預設欄的值保留、他欄的值被丟；散文引文與無表頭保留；hex 位元組對齊；開關關閉；answer 的中英回覆。`test_mvp4` 65 項全過。
- C1 套件（patch 套用時；`test_mvp4 test_reason1 test_flow test_answer1 demo/test_demo test_truth_check eval/flow1/test_job.py`）：**339 過、1 略過、1 失敗**。失敗的是既有的 `test_ask_dev_pass_question_matches_run12`（引用頁 39 對 58），與本規則無關，final1_drop_diag 已記為既有失敗。
- 沒做的：Fable 驗收第 (3) 項 dev_table 變造測試（參考值，沒有門檻）。PM brief 沒有列這一項；做的話需要讀 `eval/table/` 的干擾值。
- 端對端（GPU）沒有跑，本來就不在範圍內。

## 五、交給 reviewer／PM

- 依 brief：不合併、不做 v3。11/26 的 dev-only GPU 前測**不含** (b)。
- 要決定的事（不由開發者決定）：是否把上面四類交給 `fable-planner` 重新設計。可以用這次重放的 507 題當開發組。例如：預設值可以是說明格裡方括號那一段；代碼＝意思的對照；`參考值／Reference Value／Def.` 是否算預設欄。不過重新設計就等於 v3，brief 不允許，所以只列出來，不提建議值。
