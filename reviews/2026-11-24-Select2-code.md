# Select-2 程式審核（reviewer，Opus high，2026-11-24；審 6e1626a、303b86c、99b8728、dc93b85、c59ae34、3b4b256、5cf1056）

結論：需要修改

| 嚴重度 | 位置 | 問題 | 失敗情境 | 建議 |
|---|---|---|---|---|
| 🟡 應修 | reason.py:285 | `UNSUPPORTED_ATTR` 裡的 `(?<![A-Za-z])(?:…\|CE\|UL)(?![A-Za-z])` 會命中完整型號字尾的「CE」。`F050CE`、`F190CE` 中 CE 前面是數字，lookbehind 擋不住。 | 1. 「BVPC-F190CE 和 M1C-N016RE 哪個型號支援 24V？」：HEAD 會答出 BVPC-F190CE 12VDC ~ 70VDC 與 M1C-N016RE 20 ~ 58 VDC；現在 `unparsed=["CE"]`，變成 `final` 的轉人工「規格表沒有比對到「CE」這個條件」。因為是 final，ask_live 也不會退回 fact。2. 「BVPC-F190CE 能接 24V 嗎？」：HEAD 答 12VDC ~ 70VDC；現在是非最終 abstain。3. 這兩個問法都只有一個條件，結果文件說單一條件題「行為與 HEAD 相同」，與此不符。4. 437 題開發題中，提到 F050CE／F190CE 的 3 題（rd-040、dp-019、mvp3-104）`selection_conditions` 都回傳 None，所以 parse 比對抓不到這個問題。 | 比對 `UNSUPPORTED_ATTR` 前，先把 `_NAME_RX()` 命中的型號範圍遮掉。加一個以完整型號提問的測試。 |
| 🟡 應修 | spec_v3.py:246 | 額定欄位改成「任一筆通過就算符合」，這也套用到兩筆都沒有印條件、數值卻互相矛盾的紀錄。同一 commit 對非額定欄位的矛盾紀錄是算「未判定」，兩邊處理不一致。 | 1. EVDR-K045CQ 的 `rated_power`：en p1 印 12 VDC／200 W，zh p1 與 en p2 印 350 W，三格都沒有條件字樣。2. 「EV 系列額定功率至少 300 W 的有哪些型號？」：現在把 `EVDR-K045CQ：350 W（ev-ss-zh p1）` 列為符合，沒有寫條件，並寫「共有 5 款符合」。HEAD 則把它列為不符合。3. 同一型號的 `supply_voltage`（12 V 對 24 V）在本次修改後算 missing，不算符合。 | 只在通過的紀錄帶有 `QUALIFIER` 條件時才用任一達標。若通過與不通過的都是無條件數值，該型號算 `missing`。這樣不影響 OMS2C-N030RE 與 AFS U1K0。在 `spec_v3.test()` 加入這個案例。 |
| 🟡 應修 | reason.py:417、:306、:611 | `selection_conditions` 的註解說「fact 題提到 CANopen 不可以變成型號清單」，但 `MODEL_ASK` 會命中「哪些產品系列」，於是 p0 為 None 的 fact 題也會繼續解析出介面條件。另外，:611 把協定家族從 `products` 移除後，原本會清空範圍的 `canopen` 現在改查整張規格表。 | 1. dp-001「Dexmart 的 CANopen 說明手冊支援哪些產品系列？」：條件讀成 `interfaces has_field CAN`。2. 同型問法「CANopen 手冊涵蓋哪些系列？」實測回覆列出 DEV□-F050CE、BVPC-F190CE、M1C-N016RE，並寫「共有 6 款符合」與「規格表沒有比對到下列型號支援 CANopen：…」。3. 流程控制器只要選 selection，flow.py:124-125 就會用這份型號清單取代 fact 的回答。HEAD 這題在 selection 是 abstain，fact 回答會保留。 | `MODEL_ASK` 不要讓「手冊／說明書…哪些系列」這類問法進入條件解析；或者 p0 為 None 時，只在題目有選型需求詞時才解析。補 dp-001 型的測試。 |
| 🟡 應修 | flow.py:119-123 | 正式入口 `flow.ask` 會把 selection 的 `final` 轉人工覆蓋掉：只要 fact 路線是 answer 或 clarify，就保留 fact 的回覆（item 13）。 | 「哪些驅動器有 STO 而且是 48V 直流？」：fact 路線答出 48V 的型號，流程控制器選 selection，selection 回傳 final 轉人工。客人最後看到的是 fact 的回覆，也就是 B 線要消除的「只依部分條件作答」。CPU 的 R1=0 是在強制走 selection 下量的，正式入口沒有保證；也沒有測試以 `final=True` 跑過 `flow.ask`。 | item 13 是已核准的設計，不要私下改。列入 TASKS「等你決定」，由操作員或 fable-planner 決定 `final` 的 selection 轉人工是否優先於 fact 回覆。 |

需上機確認：流程控制器在真實模型上對 dp-001、g3d-021 及多條件選型題會不會選 selection；fact 路線對選型題的回覆內容。

其他查核：
- (1) ds-040 的 R4 例外：觸發 R4 的是 s2 新增的 reason.py:742 `elif not result["meets"]`。例外只在「答案鍵標為未列的每一個型號都出現在未判定行，而且回覆有轉人工字樣」時生效；ds-040 回覆與答案鍵 expected 幾乎一字不差，HEAD 到 s5 分數沒變。結論：範圍窄、理由成立，沒有藏住否定事實。
- (2) diff 新增行沒有題號或型號特例，只有兩行註解提到 BVPC、AFS；`score_sel.py` 的 `AI_KEY` 是評分用答案鍵，不在產品程式碼內。
- (4) 不屬於選型的變動：`_selection_no_match` 新增「規格表沒有比對到符合」字樣，加上第 742 行，單一明確產品、比較不完整而且沒有任何型號符合時，ask_live 會改走 fact 退路；結果文件沒列，但依 item 13 說得通，不列為缺陷。文件寫「條件解析變動 41 題」，`eval/sel/out/s1.score.txt` 寫 40 題，紀錄差異。
- `retrieve.route_excludes` 存在（retrieve.py:163），靜態檢查為誤報。
- 驗證（離線 CPU）：281 過、1 略過、1 失敗（既有 `demo/test_demo.py::TestDemo::test_ask_dev_pass_question_matches_run12`）；`DEXRAG_MVP=3 python3 spec_v3.py --test` ok。情境以 `entails` 設通過直接呼叫 `reason.selection` 實測，並取 HEAD（50cf81e）版本對照。

未檢查：GPU／真實模型行為；`eval/sel/out/*.parse.json` 與 `*.run.json` 逐題內容；`dev_sel` 答案鍵本身是否正確；`/data/*-sealed`；`_excluded` 把「列印了其他值」視為沒有 X 是否造成實際錯誤（EV、OMJ1 未找到反例）。
