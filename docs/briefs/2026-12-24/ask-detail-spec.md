# 規格：有型號但描述模糊時，反問一個具體細節（DEXRAG_DETAIL）

依據：`docs/PLAN-2026-12-24.md` 第 1 項、`docs/briefs/2026-12-24/goal-next.md` 第 7 列。
基底：`sys-askseries` 複審通過並合併之後的 master。它沒合併前不開工，因為兩者都改 `_resolve`、`followup_handoff`、`_layout`。
開關：`DEXRAG_DETAIL=1` 才開，預設關。主機量過再改預設。

## 1. 選了什麼

用 B 的觸發，加上 A 的「空回覆不再搜尋」。兩邊的章節標題選項都不做。

| 比較 | A（只用程式） | B（同一次控制器呼叫多一欄） |
|---|---|---|
| 我寫的 28 句模糊題 | 6 句被規則擋掉；3 句直接問；19 句要控制器剛好選 `diagnosis` | 2 句被規則擋掉，26 句交給模型明確回答「缺什麼」 |
| 我寫的 34 句清楚題 | **3 句會被錯問，控制器選 `finish` 也擋不住**：「RMS1 怎麼拆」「EV 怎麼裝」「BVP 線怎麼剪」。`trig.py` 的 `left()` 只收兩個字以上的中文詞，單字動詞不見了 | 12 句規則擋掉，22 句靠模型答 `none` |
| `diagnosis` 這個訊號 | 開發題存檔中，紀錄看得出型號、事實路線查無的 884 筆，控制器選它的是 0 筆。另有 3 種問法選過，存檔沒留 route | 不用它 |

A 能不能問到，全靠一個在這種情況下幾乎沒出現過的選擇，所以不選 A。
B 不會重演 12-21（在 `next` 加選項，1013 題裡 30 題的其他選擇改變）：只有篩中的題換請求，其他題的請求逐位元組相同。

## 2. 什麼時候反問

三關都過才問。

**第一關，程式**（`flow.needs_detail(question, fact)`，在 `choose` 呼叫控制器之前；高風險附表的題在更前面就回了，不會到這裡）：

1. `fact["status"] == "abstain"`、`trace.gate` 是 None、`trace.dropped` 是空的。
2. `trace.route` 扣掉 canopen、cia402、omx 後剛好一個產品，而且題目裡有型號（`asked._models()`）。
3. 題目拿掉型號後：沒有數字、`asked.keys` 是空的、沒有全大寫代碼（CN3、MTBF；整句都是大寫英文時不算）、`desk.VALUE` 不成立。
4. 再拿掉「怎麼、如何、問號、how do/can/should/to、can/should/do/does」後，`desk.ASKS` 不成立。
5. `flow.SALES_WORD` 不成立，`desk.danger(question)` 是 None。可能是事故的題完全照現在走，安全句不變。

參考寫法：`C:/data/tmp/dx/sys1/tmp-detail/judge/screen.py` 的 `screen()`。只重用現有的表，不加詞。

**第二關，模型**：篩中的題，system 用 `controller_v2.txt` 加新檔 `llm1_prompts/flow/controller_detail.txt`，schema 多一個必填欄 `missing`（`none`／`trouble`／`item`），排在 `next` 後面。`controller_v2.txt` 不改（`test_flow.py` 鎖了雜湊）。附註全文：

```
For this request add a third key, "missing", after "next": what the customer still has to say before the manuals can be searched.
- trouble: the customer says that something is wrong with the product or that it does not work, and names no alarm, blink count, error code, part or signal.
- item: only the product is named, or the product and a whole area of it (its settings, its data, how to use it), and no single thing to look up.
- none: the question says what to look up. This holds also when the manuals have no answer to it: a material, a size, a repair, a spare part, a procedure for a named part or function.
When you are unsure, use none. "missing" does not change how you choose "next".
Return JSON only: {"reason": "...", "next": "...", "missing": "<none | trouble | item>"}
ZX-100 出了狀況，請協助 -> trouble
ZX-100 的東西要去哪裡看 -> item
ZX-100 的風扇怎麼拆下來 -> none
Can the ZX-100 housing be painted? -> none
```

例句不可以用第 8 節的題目。

**第三關，合併**：`missing` 是 `trouble` 或 `item`，而且 `next` 是 `finish`、`diagnosis`、`ask_product` 之一（看 `lookup_only` 改寫前的值）。讀不出來、呼叫失敗、`none`、其他選擇：照現在。
成立時只在回覆加 `reply["trace"]["detail"] = {"kind": "trouble"|"item", "blink": bool}`，其他欄位不動。`blink` 表示 `graph1.load()` 裡這個產品有 `blink` 節點；現在是 afs、bvp、dev、ev、lc1、m1，OMS、OMJ、RMS 沒有。讀不到就當 False。

## 3. 問什麼（全部由程式寫，在 `desk._layout`）

`{m}` 是題目裡的型號原字。版面用新的 `desk` 種類 `detail`。

| 句子 | 中文 | 英文 | 按鈕 |
|---|---|---|---|
| BLINK | 還不知道 {m} 出了什麼問題。請問警報燈閃幾下？／下一步：請輸入次數，例如「閃 3 下」。 | I do not know yet what is wrong with the {m}. How many times does the alarm LED blink? / Next: Type the number, for example "blinks 3 times". | 沒有閃燈／No blinking |
| ITEM | 還不知道要查 {m} 的哪一項。／下一步：請寫出一項，例如端子名稱、參數編號、警報碼，或電壓、尺寸等規格。 | I do not know yet which item of the {m} to look up. / Next: Type one, for example a terminal, a parameter number, an alarm code, or a rating such as voltage or size. | 不清楚／Not sure |
| SITUATION | 請問 {m} 發生什麼情形，或您想完成什麼？／下一步：請寫出一件事，例如「通電後馬上停」「要改通訊速率」。 | What does the {m} do, or what do you want to do with it? / Next: Describe one thing, for example "stops right after power-on" or "change the baud rate". | 不清楚／Not sure |
| 轉真人 | 還看不出要查手冊的哪一項，需要由工程人員確認。／下一步：現有的 `PREPARE` 與 `TICKET` | I still cannot tell what to look up in the manuals, so an engineer has to check it. / 同左 | 無，`desk` 用 `engineer` |

- 這一題第一次問細節：`trouble` 且有閃燈資料問 BLINK，`trouble` 沒有閃燈資料問 SITUATION，`item` 問 ITEM。
- 細節已問過一次（BLINK 或 ITEM）：一律問 SITUATION。

## 4. 狀態與兩次上限

沿用 `{"pending", "candidates", "inferred": false}`，由 `_layout` 附上（和現有「先問型號」同一種做法）。不加鍵，`state_ok` 不改。

- `candidates` 第一項是上表的按鈕字，用來認出這是細節反問。最後一次再加 `asked.NONE_OF`（都不是）當記號，它不顯示成按鈕。
- 最後一次是指：SITUATION，或在這之前已經問過一次系列、型號、錯字。
- 次數 `desk.asks_made(state)`：沒有 pending 或 `inferred` → 0；`candidates` 最後一項是「都不是」→ 2；其餘 → 1。
- 次數 2 時不再反問，回「轉真人」。
- `deploy/app.py` 把 `again` 由布林改成「有併題時傳 `st`，沒有併題傳 None」。`not again` 的現有判斷意思不變；測試傳 True 時當作 1。
- 錯字已自動更正時（`trace.corrected`），pending 存更正後的題目。

逐路徑走過（`judge/limit.py`）：沒問過、系列一次或兩次、錯字一次或兩次開頭，最多都是 2 次。
**已知例外**：先問錯字、再問系列、再問細節會是 3 次，因為現有的系列反問不記得前面問過錯字。客人否認錯字的型號又不給新型號才會走到。這次不修。

## 5. 客人回覆後（只在細節反問的狀態）

依序判斷：

1. `desk.front`、`desk.danger` 照現在：謝謝、找真人、冒煙、停不下來都不併題。
   `desk.accepts` 在這個狀態只對「沒有、沒、無、no」回 True，其他一律 False，而且要排在現有判斷之前。現況兩邊都錯：「沒有」被當道謝，題目就斷了；單一選項時「好」「OK 謝謝」反而會被送進引擎。
2. **沒有內容**：按鈕字、「都不是」、「沒有」，或去掉虛詞後什麼都不剩（不知道）。在 `followup_handoff` 直接回，不搜尋、不呼叫模型。回覆是固定不答句加 `trace.detail`，`question` 是原題，由 `_layout` 接著問 SITUATION 或轉真人。
3. 有型號：`asked.follow_up(turn, pending) or turn`。「那 EV 呢」變成 EV 的同一題；「EV 過壓報警幾伏」自己一題。
4. `asked._SWITCH` 或 `flow.SALES_WORD`：自己一題。
5. BLINK 之後只回一到兩位數字（7、7 下）：寫成「閃 7 下」，數字照原字。
6. `asked.new_question` 成立：`{型號} {回覆}`。例：「過壓報警怎麼解除」→「DEV 過壓報警怎麼解除」。**現在型號會丟掉，已重現，必修。**
7. 其他：`{回覆} {原題}`。

參考寫法：`judge/proto.py` 的 `nothing()`、`join()`。38 句中文、7 句英文回覆已用分支的函式跑過；除了第 4 點自己一題的，型號都還在。

## 6. 什麼不變

- 開關關掉：回覆、請求、版面逐位元組相同。
- 開關打開：有答案、反問系列或型號、附表轉人工、業務、疑似事故、沒篩中的題，回覆和控制器請求都逐位元組相同。篩中但模型答 `none` 的題，請求不同；客人看到的句子，除非附註影響了 `next`，否則不變。
- 模型不改寫題目、型號、數字，只從三個字裡選一個。
- 模型呼叫 0 次新增。篩中的題，同一次呼叫多約 250 個輸入 token（估計）；控制器現在中位數 0.94 秒、p95 3.25 秒（主機紀錄 1013 次）。

## 7. 要改的檔案（估計產品程式約 120 行）

| 檔案 | 內容 |
|---|---|
| `flow.py`、`llm1_prompts/flow/controller_detail.txt` | 第 2 節 |
| `asked.py` | 按鈕字常數，放在 `NONE_OF` 旁 |
| `desk.py` | `asks_made`、句子、`_layout` 分支（放在「不在 `ABSTAIN` 內」判斷之後、`ask_product` 之前）、`accepts`、`packed` 在 `detail` 時寫「可選項目／Options」 |
| `demo/server.py` | `followup_handoff` 的空回覆；`_resolve` 在 `new_question` 之前的分支 |
| `deploy/app.py` | `again` 一行 |
| `demo/static/index.html` | `DESK_STATUS` 加 `detail`：「需要補充資料」；`asksBack` 加 `detail`。B 說頁面不用改，不對：`model` 的標籤寫死「需要補充型號」 |
| `deploy/config.py` | `ENGINE_ENV_ABSENT` 加 `DEXRAG_DETAIL` 與一行說明 |

## 8. 驗收題

62 句都是我寫的，和開發題、主機紀錄沒有一句相同。不可寫進提示詞，也不可為它們加詞。原檔 `judge/v.txt`、`judge/c.txt`。

**模糊 28 句**（▲ 2 句會被第一關擋掉，照現在回，接受漏問）
1 DEV 有點問題想問一下｜2 我的 EV 好像怪怪的｜3 BVP 不太正常怎麼處理｜4 OMS1 不會動了｜5 M1 沒反應｜6 LC1 怎麼用啊｜7 OMS2 要怎麼設定｜8 我想問 DEV 的設定｜9 EV 的參數怎麼弄｜10 M1 出現警報怎麼辦｜11 BVP 燈一直閃｜12 EV 通訊有問題｜13 DEV 接線問題｜14 OMS2 連不上電腦｜15 OMJ1E 用到一半會停｜16 LC1 的資料｜17 M1 壞掉了怎麼辦｜18 RMS1 不準｜19 BVP 馬達轉起來不順｜20 EV 一直跳錯誤｜21 想了解一下 OMS1｜22 客戶說 BVP 有異常｜23▲ 你好，我們這邊 EV 一直有狀況，可以幫忙看看嗎｜24 My EV drive is not working｜25▲ DEV has an issue, what should I do?｜26 OMS2 setup｜27 M1 is acting up｜28 I need help with my BVP

**清楚 34 句**（● 12 句由程式擋住；其餘 22 句靠模型答 `none`）
1● DEV 的重量是多少｜2● EV 外殼是什麼材質｜3● M1 有幾種顏色｜4● BVP 可以用在船上嗎｜5 OMS1 怎麼換培林｜6 EV 怎麼換濾網｜7● LC1 清潔要注意什麼｜8● OMS2 的 MTBF｜9● DEV 在哪裡生產｜10 M1 有沒有中文手冊｜11● BVP 過溫保護幾度會跳｜12 EV 站號怎麼改｜13 OMS2 怎麼改成速度模式｜14 DEV 過壓報警怎麼解除｜15 M1 散熱片要鎖多緊｜16 LC1 噪音值｜17● OMS1 防水嗎｜18 EV 使用壽命｜19 BVP 包裝尺寸｜20● DEV 的 CN3 接什麼｜21 RMS1 怎麼拆｜22 M1 韌體怎麼更新｜23 OMS2 外殼接地怎麼接｜24 How do I update the firmware on the EV?｜25● What is the weight of the M1?｜26 OMS1 housing material｜27 EV 煞車怎麼接｜28 DEV 怎麼恢復出廠設定｜29 BVP 警報怎麼清除｜30 M1 怎麼報廢｜31 EV 怎麼裝｜32 BVP 線怎麼剪｜33● LC1 可以並聯嗎｜34 OMS1 重量

**筆電（假模型，一次一個輕程序）**，數字都已用原型算過，做得到：

| 檢查 | 標準 |
|---|---|
| 第一關對 62 句 | 模糊過 26／28，清楚擋 12／34 |
| 951 種存檔問法（開發題加主機紀錄）用存下的事實回覆重放 `flow.ask` | 控制器請求改變 0。開發題存檔裡事實路線查無的 1,753 筆，過得了題目規則的是 0 筆（`judge/fact.py`）；主機沒答出的 52 種只有「EV Digital Output Functions」過，它是附表轉人工，不會呼叫控制器 |
| 上一列的正向對照 | 28 句模糊題配「有型號、查無」的假回覆，請求要改變 26 句，否則上一列沒有意義 |
| 假模型回 `none`、讀不出來、失敗，或 `next` 是 handoff、business、selection、sizing | 句子和現在相同 |
| 對話：第 5 節每一點中英文各一；系列→細節→真人；細節→細節→真人；「好」「謝謝」結束 | 反問最多 2 次；除了自己一題的，型號遺失 0 |
| 疑似事故（「M1 突然失控」） | 安全句還在，不反問細節 |
| 重新載入對話後點按鈕 | 接回原題 |

## 9. 只有主機能回答的

搭下一場主機，用 `--set DEXRAG_DETAIL=1`，不另外開機。先寫死標準：

| 量什麼 | 標準 |
|---|---|
| 原本的 50 題與 60 行 | 反問細節 0；答錯 0 |
| 清楚 34 句 | 12 句由程式擋住的 0；其餘 22 句最多 1 |
| 模糊 28 句中，事實路線查無的 | 至少 80 % 反問。28 句全部查無時上限是 26／28＝93 %。查無的少於 10 句就只列出，不下結論 |
| 反問後各回一次「閃 7 下」或「站號怎麼設」，另各回「不清楚」兩次 | 反問超過 2 次 0；型號遺失 0；答錯 0 |
| 篩中的題，控制器秒數 | 只報告，和沒篩中的比 |

沒過就讓開關維持關，不補詞、不改提示詞再驗一次。

**最大的未知**：模糊題可能直接得到答案，這個設計就不會問。主機紀錄裡有型號的短題（「LC1 運轉功能」「EV Series 介紹一下」「OMS2 Operation data」「bvp 橘色那顆燈一直閃是怎樣」）都是有答案的；有型號、描述模糊又查無的是 0 題。直接得到答案的模糊題另外列出，由兩位評分者看對不對。
**建議**：第 4 場就用現在的版本先問這 28 句，只記下 `status`。如果查無的少於 10 句，先回報 PM 再決定要不要做這一項。

## 10. 不做

- 章節標題當選項：OMS 系列對中文題只給得出「Dimension (mm)」「Power Specifications」，RMS1 給出「校正完成後畫面如下」（A 的試算輸出）。也不做「警報、接線、通訊、規格」固定按鈕：OMS1、OMS2、OMJ1E、RMS1 的手冊沒有警報章節。
- 搜尋前就反問：會擋掉「LC1 運轉功能」這種答得出來的短題。
- 改 `controller_v2.txt` 或在 `next` 加選項。
- 沒寫型號的模糊題：歸先問系列；選了系列之後才會進到這裡。
- 有答案但題目模糊的回覆、兩個型號的模糊題、簡體。
- 第一關漏掉的句子（▲）不補詞。
