# N5 理解流程清點表

基準：`C:\data\tmp\dx\sys1\neon5`（`3a27da5`）、`docs/demo/show-switches.txt`（14 開關）與 `deploy/config.py:106-112` 基線、`counts.md`（第 15 場 1,025 筆）。

## 表一：順序

### 表一 A：新對話第一句

| 步 | 檔案、函式與行號 | 自回條件 | 下交條件 | 判斷 |
|---|---|---|---|---|
| 1 | `deploy/app.py` `handle_t48(:595-636)` | `not store.accepting` 回 503；非 `danger` 且 `why`（編碼/空白/超長/mode/state）於 `:695-698` 回 400/413 | 通過檢核，或 `why=="chars"` 先交前檯檢查事故 | 【事實】`:603-637` |
| 2 | `desk.py` `front(:311-338)`（由 `app.py:637` 呼） | `taken=="danger"`（經 `door` 確認或未推翻）走 `accident(:533)`；`taken in door.FIXED`（`door.py:24`）跳過 `door` 於 `app.py:706` 走 `front_door(:525)` | `taken is None` 或非 `door.FIXED` 交 `wish`/`door` | 【事實】`app.py:637-650` |
| 3 | `wish.py` `ask(:54-69)`、`door.py` `ask(:62-78)`（`app.py:642-668` `at_the_door`/`answer_in`） | `door` 判 `accident`→`accident`；判 `person` 且 `not about_a_machine`→`front_door(human/sales)`（首句無前文 `chat_of=None` 不走 `or_person`）；純切換語言且無前文→`front_door(language)` | `lookup` 或 `about_a_machine=True` 續檢 L3/限流後送 worker（不帶 `chat`，只帶 `lang`） | 【事實】`app.py:642-729` |
| 4 | `deploy/worker.py` `run_request(:186-214)` | `turn.read` 無 `chat` 直接回空 `Read()`（`turn.py:634`）；`followup_handoff`/`resolve_followup_question` 無 `state` 不自回 | `asked.unmarked(q)` 後交 `engine.ask(q, None)` | 【事實】`worker.py:187-207` |
| 5 | `demo/server.py` `DemoEngine.ask(:798-818)` | `asked.spelling(q).ask=True` 自回 `_offer(clarify)`；`got=None` 且 `DEXRAG_DESK=1` 非 `BUSINESS` 命中 `desk.unlisted` 自回 `unlisted(abstain)` | `spelling` 無誤或靜默更正（`got.ask=False`）後交 `_ask(:820)`→`flow.ask` | 【事實】`server.py:803-818,833` |
| 6 | `demo/server.py` `_ask_fact(:836-862)`（作答前） | `asked.either(q)` 自回 `split_name(clarify)`；無型號時 `series_check.verdict` 有差異自回 `series_differs(clarify)` | 進 `retrieve_chunks(:545)`（`rule.route`、`asked.searched`、`asked.names`）後作答 | 【事實】`server.py:839-862` |
| 7 | `flow.py` `ask(:168-224)`、`control(:125-138)` 與 `demo/server.py` `ask_word(:302-325)` | `flow.choose` 依 fact 結果分流（`DEXRAG_HR=1` 下 `FURTHER` 轉 `lookup_only`，`business` 檢 `SALES_WORD`）；回 `abstain` 且符合條件時 `ask_word`→`mistyped` 命中自回 `word(clarify)` | 未觸發反問則原回覆出 worker 交 web `desk.layout` | 【事實】`flow.py:184-224`、`worker.py:207` |

### 表一 B：有前文的追問

| 步 | 檔案、函式與行號 | 自回條件 | 下交條件 | 判斷 |
|---|---|---|---|---|
| 1 | `deploy/app.py` `handle_t48(:625-640)` | 點「不是事故，請查手冊」時 `desk.after_accident(:356)` 還原原話與舊 `state` 設 `after_all` 跳過 `front`/`door`；餘同表一 A；`taken=="thanks"` 且 `desk.accepts(q,st)` 改清 `taken=None` | `taken=None` 或非 `FIXED` 續交 `wish`/`door` | 【事實】`app.py:625-640` |
| 2 | `deploy/app.py:642-668`、`chat_of(:564-585)` | `door` 判 `accident`→`accident`；判 `person` 且 `DEXRAG_HELD=1`、無 `TRADE`/`danger` 且 `chat_of` 非空→改設 `or_person=True` 下交 worker 二判（不自回）；純語言切換且有前文→`taken=None` 下交重答上題 | 經 `desk.joined(:619)` 濾 `state`，`chat_of` 帶 `rows/whole/held/keep`（與 `person`/`wish` 標記）送 worker | 【事實】`app.py:658-668,712-728` |
| 3 | `turn.py` `read(:631-643)`、`_read(:661-719)`（由 `worker.py:188` 呼） | `_put_in` 命中則退規則；否則呼叫 `turn_system.txt` 模型並經 `take`/`check`（不通過重問一次，`HELD` 兩次 `not understood` 試 `_of_the_same`）。無問題自回 `desk_nothing`、`asked_again` 或 `{"status":"person"}`（回 web 轉 `front_door(human)`）；`wish`+`SMALL_TALK` 自組上題交引擎 | 有 `read.question` 則跳過 `followup_handoff`/`resolve_followup_question`，直入 `unmarked`→`engine.ask`；`read.question=None` 且無 `read.reply` 則退回規則 | 【事實】`worker.py:188-206`、`turn.py:665-719` |
| 4 | `demo/server.py` `followup_handoff(:235-260)`、`resolve_followup_question(:94-126)`（僅退回規則時） | `asks_detail`+`_says_nothing` 或 `asks_word` 否決→`_no_detail`；`_reply_to_offer` 不清→二次 `_offer`；`_series_followup` 未對應系列→`series_unmapped` | 合併出 `q` 後驗長度（`max_chars+40`），再走表一 A 步 5–7（帶 `Talk` 物件給 `engine.ask`/`flow.ask`） | 【事實】`worker.py:196-207`、`server.py:94-260` |

## 表二：規則清點

| 檔案與行號 | 判斷什麼 | 誰呼叫 | 被哪個開關擋住 | 展示版 14 開關走不走得到 | 紀錄哪欄看得出 | counts.md 次數 | 能不能刪 | 判斷 |
|---|---|---|---|---|---|---|---|---|
| `deploy/app.py:512-519` `state_ok` | 驗 `state` 鍵型與 ≤2KB | `handle_t48(:625,634)` | 無 | 走得到 | `error_class="state"` | 紀錄看不出來 | 【走得到】 | 【事實】`:625,634` |
| `deploy/app.py:564-585` `chat_of` | 決定是否組 `chat` 送 `turn` | `handle_t48(:658,668,716)` | 需 `DEXRAG_TURN=1`（開） | 走得到（`NOWABOUT` 分支 `:582` 走不到） | `trace.turn` | 688 | 【走得到】 | 【事實】`:571-583` |
| `deploy/app.py:587-593` `newest` | 驗 `state` 是否為最新回覆 | `handle_t48(:764)` | 無 | 走得到（`after_all` 路徑） | 紀錄看不出來 | 紀錄看不出來 | 【走得到】 | 【事實】`:764` |
| `deploy/app.py:625-668` `handle_t48` 入口合流 | 協作 `after_accident`/`front`/`door`/`wish`/`lang` | `ask_form`/`ask_api` | `DESK`/`DOOR`/`LANG`/`HELD`（皆開） | 走得到 | `trace.door`/`trace.lang`/`route_kind` | `door`:1020、`lang`:1025 | 【走得到】 | 【事實】`:625-668` |
| `door.py:24,62-87` `FIXED`/`ask`/`read` | 模型在 web 判 `accident`/`person`/`lookup` | `app.py:552,650,783` | 需 `DEXRAG_DOOR=1`（開）；`FIXED` 跳過 | 走得到 | `trace.door` | 1020 | 【走得到】 | 【事實】`app.py:650` |
| `door.py:91-100` `_ARRANGED`/`about_a_machine` | 判訊息含產品或非約時數字 | `app.py:656` | 需 `DEXRAG_DOOR=1`（開） | 走得到 | 紀錄看不出來 | 紀錄看不出來 | 【走得到】 | 【事實】`app.py:655-656` |
| `wish.py:22-77` `_NAMES`/`names_one`/`ask`/`by_rule` | 判是否提語言並讀語言切換願望 | `app.py:609,647,661` | 需 `DEXRAG_LANG=1`（開） | 走得到 | `trace.lang` | 1025 | 【走得到】 | 【事實】`app.py:642-662` |
| `reply_language.py:24-143` `wrote`/`_judged`/`decide` | 統一決定回覆語系（`zh`/`en`/他語提示） | `app.py:558-562` `answer_in` | 需 `DEXRAG_LANG=1`（開） | 走得到 | `trace.lang`、`route_kind="desk_language"` | `lang`:1025、`desk_language`:8 | 【走得到】 | 【事實】`app.py:558-562` |
| `desk.py:32-39` `lang`/`asked_in` | 取 `ANSWER_IN` 或依字元判中英文 | 全系統多處 | `DEXRAG_LANG=1` 時 `ANSWER_IN` 優先，退路仍用於無值處 | 走得到 | `trace.lang` | 紀錄看不出來 | 【走得到】 | 【事實】`desk.py:32-39` |
| `desk.py:63-89,311-338` `front`（`HELLO_RX`/`THANK_RX`/`COMPLAINT`/`NO_MODEL_KNOWN`/`ASSISTANT`） | 短句精準比對招呼/道謝/投訴/無型號/關於 | `app.py:637` | 需 `DEXRAG_DESK=1`（開） | 走得到 | `route_kind="desk_*"` | `desk_thanks`:5；其餘 0 或未出現 | 【走得到】 | 【事實】`desk.py:317-327` |
| `desk.py:93-108,179-181,328-329` `WORDS`/`HUMAN_NOT`/`HUMAN`/`SALES`/`only` | 純轉真人或業務句 | `desk.front(:328-329)` | 需 `DEXRAG_DESK=1`（開） | 走得到 | `route_kind="desk_human"/"desk_sales"` | `desk_human`:29、`desk_sales`:6（含 `door`） | 【走得到】 | 【事實】`desk.py:328-329` |
| `desk.py:138-219` `HAZARD`/`RUNAWAY`/`danger` | 判即時事故(`now`)或疑似危險(`unsure`) | `front(:314)`、`app.py:550,710`、`warned(:229)`、`ask_word(:309)`、`flow.needs_detail(:80)` | `front`/`app` 需 `DESK=1`（開） | 走得到 | `route_kind="desk_danger"` | 27（含 `door`） | 【走得到】 | 【事實】`desk.py:189-219` |
| `desk.py:225-230` `warned` | 判輸出是否加安全警語 | `desk.layout(:822)` | 需 `DEXRAG_DESK=1`（開） | 走得到 | 紀錄看不出來 | 紀錄看不出來 | 【走得到】 | 【事實】`desk.py:822` |
| `desk.py:169-175,233-244,332-338` `TRANSLATE`/`OFF`/`unreadable` | 判翻譯/題外話/亂碼 | `desk.front(:332-338)` | 需 `DEXRAG_DESK=1`（開） | 走得到 | `route_kind="desk_*"` | 0（未見於 `counts.md`） | 【走得到】 | 【事實】`desk.py:332-338` |
| `desk.py:250-294` `OMS2_CE`/`ASK_COMM`/`ASK_CODE`/`ASK_DIFF`/`confirmed` | 比對 `confirmed_facts.json`（OMS2 C/E） | `front(:330)`、`layout(:797)` | 需 `DEXRAG_DESK=1`（開） | 走得到 | `route_kind="desk_confirmed"` | 0（未見於 `counts.md`） | 【走得到】 | 【事實】`desk.py:330,797` |
| `desk.py:356-363` `after_accident` | 判是否點「不是事故，請查手冊」 | `app.py:626` | 需 `DEXRAG_DESK=1`（開） | 走得到 | `trace.door.after_all` | 紀錄看不出來 | 【走得到】 | 【事實】`app.py:626` |
| `desk.py:366-394` `asks_detail`/`asks_word`/`asks_made`/`accepts` | 判待答狀態類型與簡短肯定回覆 | `app.py:639`、`server.py`、`turn.py` | 需 `DEXRAG_DESK=1`（開） | 走得到 | `state.candidates` | 58（所有 `state` 合計） | 【走得到】 | 【事實】`app.py:639`、`turn.py:197` |
| `desk.py:571-589` `MODELISH`/`NO_MODEL`/`models` | 抓字串內疑似型號詞 | `door.about_a_machine(:100)`、`desk.joined(:625)`、`desk._layout(:910)` | 需 `DESK`/`DOOR`（開） | 走得到 | 紀錄看不出來 | 紀錄看不出來 | 【走得到】 | 【事實】`door.py:100` |
| `desk.py:594-610` `_AS_OURS`/`unlisted` | 判我方命名風格但未收錄型號 | `server.py:108,807`、`turn.py:329` | 需 `DEXRAG_DESK=1`（開） | 走得到 | `trace.gate="unlisted"` | 紀錄看不出來 | 【走得到】 | 【事實】`server.py:807` |
| `desk.py:619-636` `joined` | 過濾「無型號查無」後的待答 `state` | `app.py:712` | 需 `DEXRAG_DESK=1`（開） | 走得到 | 紀錄看不出來 | 紀錄看不出來 | 【走得到】 | 【事實】`app.py:712` |
| `asked.py:27-44,138-256` `names`/`reading`/`keys`（`_wide`/`_parameters`/`_objects`/`_sub_index`/`_protocols`/`_long_names`/`_parted`） | 查詢正規化：全形、參數/物件/子索引、協定與產品名拆合 | `retrieve`、`server.py`、`flow.py`、`turn.py` | 無 | 走得到 | `trace.route` | 921 | 【走得到】 | 【事實】`server.py:554`、`retrieve.py:226` |
| `asked.py:55-93` `_ASKED_FOR`/`_LANGUAGE_OF`/`language`/`language_alone` | 正規式抽語言切換要求 | `wish.by_rule(:37)`、`app.py:663`、`asked.plain(:117)`、`desk.asked_in(:39)` | `DEXRAG_LANG=1` 下主流程由 `wish` 判，但 `app.py:663` 與 `wish` 退路仍呼 | 走得到 | `trace.lang` | 紀錄看不出來 | 【走得到】 | 【事實】`app.py:663`、`wish.py:37` |
| `asked.py:106-123` `codes_only`/`plain`/`unmarked` | 判純代碼、去語言詞、去程式語言標記 | `reply_language(:92)`、`worker.py:204`、`asked.searched(:343)` | `unmarked` 在 `DEXRAG_LANG=1` 必呼 | 走得到 | 紀錄看不出來 | 紀錄看不出來 | 【走得到】 | 【事實】`worker.py:204` |
| `asked.py:260-272` `_CAN`/`_CAN_VERB`/`_CAN_BUS`/`can_bus` | 判 `can` 是否指 CAN 匯流排 | `server.py:395`、`asked.meant(:334)` | 無 | 走得到 | 紀錄看不出來 | 紀錄看不出來 | 【走得到】 | 【事實】`server.py:395` |
| `asked.py:301-343` `_TWO_READINGS`/`meant`/`searched` | 雙義詞（多快/電壓/電流）補手冊詞與 `likely` 展開 | `server.py:552,604,686,717` | 無 | 走得到 | 紀錄看不出來 | 紀錄看不出來 | 【走得到】 | 【事實】`server.py:552` |
| `asked.py:367-371` `either` | 判空格歧義名（如 `D EV`） | `server.py:839`、`asked.spelling(:577)`、`desk.unlisted(:606)` | 無 | 走得到 | `trace.gate="split_name"` | 紀錄看不出來 | 【走得到】 | 【事實】`server.py:839` |
| `asked.py:429-617` `_slips`/`_meant_by`/`_whole_code`/`_slipped`/`spelling`/`corrected`/`as_typed` | 判產品型號拼錯（視覺替換靜默改，餘反問） | `server.py:100,103,803`、`turn.py:166,199` | 無 | 走得到 | `trace.gate="spelling"`、`trace.corrected` | 紀錄看不出來 | 【走得到】 | 【事實】`server.py:803` |
| `asked.py:624-892` `_SIGNS`/`agrees`/`read_reply`/`chosen`/`ask_again` | 解析「您是指 X 嗎」的回覆並合併或二次反問 | `server.py:134,160`、`turn.py:202,712` | `chosen` 僅在 `turn.read` 未接手時由 `resolve_followup_question` 呼 | 走得到（退路＋`turn.py:202` 直呼 `read_reply`） | `trace.turn.used=False` | 24（含非 `chosen` 退路，細節紀錄看不出來） | 【走得到】 | 【事實】`server.py:134`、`turn.py:202` |
| `asked.py:987-1145` `_manual_words`/`likely`/`mended` | 規則判中文音近/形近/注音拼音/英文一字錯字 | `asked.searched(:343)`、`server.py:309`、`mvp4.py:547` | 無 | 走得到 | 紀錄看不出來 | 紀錄看不出來 | 【走得到】 | 【事實】`asked.py:343`、`server.py:309` |
| `asked.py:1149-1324` `_SWITCH`/`_ITEM`/`new_question`/`follow_up`/`_joined`/`several`/`compares` | 規則判換題、合併短追問、判多型號比較 | `server.py:178,193,202,248`、`turn.py:184,358` | `follow_up`/`new_question` 僅在 `turn.read` 未接手時呼；`compares` 由 `turn` 直呼 | 走得到（退路＋`turn.py:184,358`） | `trace.turn.used=False` | 24（退路總數，細節紀錄看不出來） | 【走得到】 | 【事實】`server.py:193`、`turn.py:358` |
| `turn.py:134-150` `_models_beside`/`_put_in` | 系列括號或選系列回覆交回舊規則 | `turn._read(:667)` | 需 `DEXRAG_TURN=1`（開） | 走得到 | `trace.turn.why="left to the rules: ..."` | 1 | 【走得到】 | 【事實】`turn.py:667`、`counts.md` |
| `turn.py:155-212` `_whole`/`_products`/`named` | 彙整對話中客人曾提且未撤回的型號清單 | `turn._read(:669)` | 需 `DEXRAG_TURN=1`（開） | 走得到 | `trace.turn.about` | 664 | 【走得到】 | 【事實】`turn.py:669` |
| `turn.py:220-252` `_pieces`/`_not_said` | 驗模型改寫是否無中生有數字/單位/代碼 | `turn.check(:356)` | `DEXRAG_CHATWRITE=1`（開，使 `searched_only=True`） | **走不到**（`turn.py:351,356`：`whole in chat_` 恆真，跳過 `_not_said`） | 紀錄看不出來 | 0（未見 `not in the chat`） | 【走不到】（`DEXRAG_CHATWRITE=1` 擋住，`app.py:581`、`turn.py:351,356`） | 【事實】`turn.py:351,356` |
| `turn.py:255-259` `_asks_the_same_name` | 擋改寫再次觸發同一型號拼錯反問 | `turn.check(:361)` | 需 `DEXRAG_TURN=1`（開） | 走得到 | `trace.turn.why` | 0（未見於 `counts.md`） | 【走得到】 | 【事實】`turn.py:361` |
| `turn.py:262-270` `_ONE_QUESTION`/`_AND_ON`/`_for_one_question` | 判語言要求是否僅限這一題 | `wish.by_rule(:38)`、`turn._of_a_language(:279)` | `turn` 內被 `DEXRAG_LANG=1` 擋；`wish` 退路仍呼 | 走得到（經 `wish.py:38`） | `trace.lang` | 紀錄看不出來 | 【走得到】 | 【事實】`wish.py:38` |
| `turn.py:273-284,349-353,364` `_of_a_language`/`_wished` 與 `check` 語言檢查 | 驗模型改寫是否符合語言願望 | `turn.check(:350-353,364)` | `DEXRAG_LANG=1`（開）與 `DEXRAG_CHATWRITE=1`（開） | **走不到**（`worker.py:187` 必設 `ANSWER_IN`，`turn.py:349-352,364` 恆跳過） | 紀錄看不出來 | 0 | 【走不到】（`DEXRAG_LANG=1` 與 `DEXRAG_CHATWRITE=1` 擋住，`worker.py:187`、`turn.py:349-352,364`） | 【事實】`turn.py:349-353,364` |
| `turn.py:295-315` `_AXIS`/`_marks`/`_gone_back` | 檢查問題是否回到更早產品/軸/數字 | `turn.take(:432)` | 需 `DEXRAG_BACKCHECK=1`（關） | **走不到**（`DEXRAG_BACKCHECK` 未開） | 紀錄看不出來 | 0 | 【走不到】（`DEXRAG_BACKCHECK` 關，`turn.py:432`） | 【事實】`turn.py:432` |
| `turn.py:318-365` `_placed`/`check`（主幹） | 驗非空、長度、舊題標 `new`、產品歸屬、補缺型號、比對保留(`COMPLETE`) | `turn.take(:426,431)`、`turn._of_the_same(:657)` | 需 `DEXRAG_TURN=1`（開） | 走得到 | `trace.turn.why`/`first` | `why`:24、`first`:26 | 【走得到】 | 【事實】`turn.py:340-365` |
| `turn.py:368-371` `_something_to_look_up` | 擋把含產品/數字/大寫碼的訊息判成 `SMALL_TALK` | `turn.take(:418)` | 需 `DEXRAG_TURN=1`（開） | 走得到 | `trace.turn.first` | 紀錄看不出來 | 【走得到】 | 【事實】`turn.py:418` |
| `turn.py:374-394,463-468` `own_on`/`_carried`/`Talk.own_words` | 追問原話搜尋（`carries_on`） | `turn.take(:415)`、`given(:619)`、`server.py:919` | 需 `DEXRAG_OWNWORDS=1`（關） | **走不到**（`DEXRAG_OWNWORDS` 未開） | `trace.turn.carries_on`/`trace.ownwords` | 0 | 【走不到】（`DEXRAG_OWNWORDS` 關，`turn.py:376`） | 【事實】`turn.py:376` |
| `turn.py:409-434` `take`（含 `:420` `IN_A_LANGUAGE`） | 驗模型 JSON 結構、處理 `SMALL_TALK`/`understood=False` | `turn._read(:681)` | 需 `DEXRAG_TURN=1`（開）；`:420` 被 `DEXRAG_LANG=1` 擋 | 主幹走得到（`:420` `IN_A_LANGUAGE` **走不到**） | `trace.turn.message_is`/`why` | `used`:688、`message_is`:670 | 【走得到】（僅 `:420` 分支【走不到】，`DEXRAG_LANG=1` 擋住） | 【事實】`turn.py:409-434` |
| `turn.py:520-532` `in_reply_language` | 無 `DEXRAG_LANG` 時替 `q` 附加語言括號 | `worker.py:205-206` | `DEXRAG_LANG=1`（開，`app.py:727` 必傳 `lang`） | **走不到**（`worker.py:203` `"lang" in req` 恆真） | 紀錄看不出來 | 0 | 【走不到】（`DEXRAG_LANG=1` 擋住，`app.py:661,727`、`worker.py:203-206`） | 【事實】`worker.py:203-206` |
| `turn.py:541-545,616` `_spoken_of` | 取目前話題產品（供 `_of_the_same` 與 `NOWABOUT`） | `_of_the_same(:654)`、`given(:616)` | `:616` 需 `DEXRAG_NOWABOUT=1`（關）；`:654` 需 `HELD=1`（開） | `_of_the_same` 走得到；`:616` 走不到 | 紀錄看不出來 | 紀錄看不出來 | 【走得到】（`:616` 分支【走不到】，`DEXRAG_NOWABOUT` 關） | 【事實】`turn.py:616,654` |
| `turn.py:549-567` `_OTHER_BUS`/`_DENIES`/`_under` | 延續無型號時補前文協定手冊名 | `turn._read(:702)`、`turn._of_the_same(:653)` | 需 `DEXRAG_KEEP=1`（開） | 走得到 | 紀錄看不出來 | 紀錄看不出來 | 【走得到】 | 【事實】`turn.py:558,702` |
| `turn.py:631-719` `read`/`_of_the_same`/`_read` | 呼叫 `turn` 模型讀全對話並決定問題或自回 | `worker.py:188` | 需 `DEXRAG_TURN=1`（開） | 走得到 | `trace.turn` | 688（`used=True`:664、`False`:24） | 【走得到】 | 【事實】`worker.py:188`、`counts.md` |
| `demo/server.py:65-279` `_product_only_turn`/`resolve_followup_question`/`_reply_to_offer`/`_with_language`/`_says_nothing`/`_word_agreed`/`_with_detail`/`_resolve`/`_series_followup`/`followup_handoff`/`asked_again` | 規則版追問合併、系列/細節/錯字反問回覆處理 | `worker.py:196,199`、`turn._read(:713)`、`turn._put_in(:148)` | `turn.read` 成功時跳過 `handoff`/`resolve`；退路仍走得到 | 走得到（`turn.used=False` 或首句/無 `chat`） | `trace.turn.used=False`、`trace.gate` | 退路 24 次（細項紀錄看不出來） | 【走得到】 | 【事實】`worker.py:196-199` |
| `demo/server.py:287-325` `_KEPT_WORD`/`mistyped`/`ask_word` | 查無答案時問模型並驗一般錯字反問 | `worker.py:207` | 需 `DEXRAG_DETAIL=1`（開） | 走得到 | `timings.words_s`、`trace.gate="word"` | `words_s`:76（觸發反問次數紀錄看不出來） | 【走得到】 | 【事實】`server.py:307`、`counts.md` |
| `demo/server.py:798-834` `DemoEngine.ask`/`_ask` | 入口型號拼錯/未收錄檢查與模式分流 | `worker.py:207` | `DEXRAG_HR=1` 擋住 `mode!=None` 與 `DEXRAG_REASON=1` | 主幹走得到；`:823-832`（`think`/`general`/`REASON`）**走不到** | `trace.gate`、`trace.corrected` | 921 進引擎（細項紀錄看不出來） | 【走得到】（`:823-832` 【走不到】，`DEXRAG_HR=1` 擋住，`server.py:821`） | 【事實】`server.py:821-834` |
| `demo/server.py:839-862` `_ask_fact` 前置閘 | `asked.either` 與 `series_check.verdict` | `flow.ask(:174)` | 無 | 走得到 | `trace.gate`（`split_name`/`series_differs`） | 紀錄看不出來 | 【走得到】 | 【事實】`server.py:839,854` |
| `flow.py:43-52,71-80` `_HOW`/`_CODE`/`SALES_WORD`/`needs_detail` | 判 `abstain` 是否資訊不足需反問細節，及業務詞過濾 | `flow.choose(:157)`、`flow.ask(:190)`、`server.py:175` | `needs_detail` 需 `DEXRAG_DETAIL=1`（開） | 走得到 | `trace.detail`、`flow.next="business"` | `trace.detail`:4、`business`:11 | 【走得到】 | 【事實】`flow.py:75,190`、`counts.md` |
| `flow.py:100-160,168-224` `fixed`/`lookup_only`/`control`/`alarm_lookup`/`choose`/`ask` | 控制器判下一步（`finish`/`handoff`/`business`/`ask_product`/推論） | `server.py:834` | `DEXRAG_HR=1` 擋住 `FURTHER` 真實執行（`:192-210`） | 主幹走得到；`:194-210`（`reason.ask_live`）**走不到** | `flow.next`、`timings.controller_s` | `controller_s`:923、`finish`:797、`handoff`:141、`ask_product`:37、`business`:11 | 【走得到】（`:194-210` 【走不到】，`DEXRAG_HR=1` 擋住，`flow.py:192`） | 【事實】`flow.py:192-210`、`counts.md` |

## 表三：開關

搜尋全工作副本（排除 `archive/`、`reviews/`、`gpu_job/`、`sources/`、`corpus_v*`）所有 `.py` 與 `.sh` 檔，共計 **74** 個不重複 `DEXRAG_*` 環境變數（產品 `.py` 65 個；僅測試/評測/腳本 9 個）。下表逐一列出（皆為【事實】）：

| 名稱 | 展示版開或關 | 讀它的地方（檔案與行號） | 關著時被跳過的程式大約幾行 |
|---|---|---|---|
| `DEXRAG_DESK` | 開（`show-switches` `1`） | `deploy/config.py:153`、`demo/server.py:62` | ~961 行（`desk.py` 全檔＋`app.py` 前檯/版面整合） |
| `DEXRAG_HUMAN_MAIL` | 開（`show-switches` `1`） | `deploy/config.py:158` | ~263 行（`deploy/mail.py`＋`desk.py:925-961` 改文案） |
| `DEXRAG_DETAIL` | 開（`show-switches` `1`） | `demo/server.py:307`、`flow.py:75` | ~75 行（`ask_word`/`mistyped` ~40 行＋`needs_detail`/`blinks`/`_ask_detail` ~35 行） |
| `DEXRAG_HRANSWER` | 開（`show-switches` `1`） | `hr.py:346` | ~30 行（`hr.py` 附表模式＋`desk.py:699-708,886`） |
| `DEXRAG_TURN` | 開（`show-switches` `1`） | `deploy/config.py:163` | ~719 行（`turn.py` 全檔＋`app.py:564-585` `chat_of`） |
| `DEXRAG_STRICT` | 開（`show-switches` `1`） | `mvp4.py:1317` | ~123 行（`strict_check.py` 全檔） |
| `DEXRAG_CHATWRITE` | 開（`show-switches` `1`） | `deploy/config.py:168` | ~90 行（`turn.whole`/`Talk` 整段對話餵給作答與 `flow`） |
| `DEXRAG_DOOR` | 開（`show-switches` `1`） | `deploy/config.py:188` | ~150 行（`door.py` 100 行＋`app.py:547-556,650-660,782-788`） |
| `DEXRAG_COMPLETE` | 開（`show-switches` `1`） | `mvp4.py:155`、`turn.py:358` | ~70 行（`mvp4.py` 補參數名/單位、`CHAT_SCHEMA` 與 `turn.py:358` 比對檢查） |
| `DEXRAG_SHOWROW` | 開（`show-switches` `1`） | `show_row.py:32` | ~368 行（`show_row.py` 全檔） |
| `DEXRAG_HELD` | 開（`show-switches` `1`） | `deploy/config.py:173` | ~50 行（`turn.held`/`_of_the_same`、`app.py:658-659`、`desk.py:794`） |
| `DEXRAG_LANG` | 開（`show-switches` `1`） | `deploy/config.py:193` | ~260 行（`wish.py` 77 行＋`reply_language.py` 143 行＋`app.py:558-562,642-668`） |
| `DEXRAG_SHOWLINE` | 開（`show-switches` `1`） | `show_line.py:28` | ~223 行（`show_line.py` 全檔） |
| `DEXRAG_KEEP` | 開（`show-switches` `1`） | `deploy/config.py:183`、`mvp4.py:172` | ~65 行（`turn.keep`/`_under`、`server.py:617-628` `cited_passages`、`mvp4.py` 借數） |
| `DEXRAG_MVP` | 開（基線 `3`） | `deploy/config.py:106,124`、`retrieve.py:45`、`demo/server.py:24` | 切換至 `index_mvp3/` 與 `corpus_v3/`（跨多檔分支） |
| `DEXRAG_TWIN` | 開（基線 `0`） | `deploy/config.py:106`、`mvp4.py:134` | 設 `0` 跳過 ~25 行（`mvp4.widen` 新舊版本對照段） |
| `DEXRAG_ROUTE` | 開（基線 `rule`） | `deploy/config.py:106`、`mvp4.py:135` | 非 `rule` 改讀 gemma 路由檔（~10 行分支） |
| `DEXRAG_DEVICE` | 開（基線 `cuda`） | `deploy/config.py:106`、`embed.py:40` | 預設 `cpu`（選運算裝置，~1 行） |
| `DEXRAG_EVCTX` | 開（基線 `1`） | `deploy/config.py:110`、`mvp4.py:350` | ~20 行（`mvp4.py` 證據上下文標記） |
| `DEXRAG_EVQUOTE` | 開（基線 `1`） | `deploy/config.py:110`、`mvp4.py:355` | ~15 行（`mvp4.py` 引文回溯驗證） |
| `DEXRAG_HR` | 開（基線 `1`） | `deploy/config.py:110,148`、`flow.py:15,176,192,222`、`server.py:440,821`、`infer_scope.py:338` | ~420 行（`hr.py` 398 行＋`flow.lookup_only`＋`server.py` 護欄） |
| `DEXRAG_S1` | 關（基線 `None`；預設開 `"1"`） | `mvp4.py:144` | 設 `"0"` 跳過 ~160 行（`infer_scope.py` S1 多組作答與閘門） |
| `DEXRAG_ONESERIES` | 關（基線 `None`；預設開 `"1"`） | `infer_scope.py:46` | 設 `"0"` 跳過 ~40 行（`infer_scope.one_series` W2 單系列推論） |
| `DEXRAG_SIBLING` | 關（基線 `None`；預設開 `"1"`） | `mvp4.py:131` | 設 `"0"` 跳過 ~15 行（`mvp4.widen` 短段加下一段） |
| `DEXRAG_LOOKUP` | 關（基線 `None`；預設開 `"1"`） | `mvp4.py:133` | 設 `"0"` 跳過 ~35 行（`mvp4.exact` Lookup-2 補段） |
| `DEXRAG_FACT4_HEADING` | 關（基線 `None`；預設開 `"1"`） | `mvp4.py:136` | 設 `"0"` 跳過 ~15 行（`mvp4.py` 標題字核對） |
| `DEXRAG_FACT4_IDENTIFIER` | 關（基線 `None`；預設開 `"1"`） | `mvp4.py:137` | 設 `"0"` 跳過 ~15 行（`mvp4.py` 識別碼核對） |
| `DEXRAG_AGAIN` | 關（基線 `None`） | `mvp4.py:1750`、`deploy/config.py:134` | ~55 行（`server.py:779-796` `say_again`＋`mvp4.py` 重寫缺數句） |
| `DEXRAG_BACKCHECK` | 關（基線 `None`） | `turn.py:432` | ~25 行（`turn.py:295-315` `_marks`/`_gone_back`） |
| `DEXRAG_BEARING` | 關（基線 `None`） | `mvp4.py:161` | ~5 行（附 `mvp4_prompts/bearing.txt`） |
| `DEXRAG_CASES` | 關（基線 `None`） | `mvp4.py:149`、`deploy/config.py:134` | ~120 行（`cases.py` 92 行＋`server.py:944-951`） |
| `DEXRAG_GRAPH` | 關（基線 `None`） | `reason.py:1832` | ~529 行（`graph1.py` 故障圖譜） |
| `DEXRAG_GRAPH2` | 關（基線 `None`） | `reason.py:1663` | ~80 行（`reason.py` Graph-2 檢索推論） |
| `DEXRAG_GRAPH2_FACT` | 關（基線 `None`） | `reason.py:1719,1841` | ~20 行（`reason.py` Graph-2 事實段注入） |
| `DEXRAG_LOOKAGAIN` | 關（基線 `None`） | `look_again.py:27` | ~172 行（`look_again.py` 全檔） |
| `DEXRAG_NOWABOUT` | 關（基線 `None`） | `deploy/config.py:178` | ~5 行（`app.py:582`、`turn.py:616` 提示目前話題） |
| `DEXRAG_OWNWORDS` | 關（基線 `None`） | `deploy/config.py:136`、`turn.py:376` | ~50 行（`turn._carried`/`Talk.own_words`＋`server.py:593-615` `own_passages`） |
| `DEXRAG_PAGELINE` | 關（基線 `None`） | `deploy/config.py:198` | ~40 行（`desk.py:729-767,810-813` 電氣原圖提示行） |
| `DEXRAG_QFILE` | 關（基線 `None`） | `retrieve.py:49-50`、`mvp4.py:3216` | ~3 行（指定離線評測題庫檔路徑） |
| `DEXRAG_READSEARCH` | 關（基線 `None`） | `turn.py:458` | ~3 行（改用 `turn.READING_SEARCH`） |
| `DEXRAG_REASON` | 關（基線 `None`） | `demo/server.py:821,828`、`fact2_gpu.py:139` | ~2,002 行（`reason.py` 推論路線，離線評測用） |
| `DEXRAG_REASON_THINK` | 關（基線 `None`） | `reason.py:1661` | ~3 行（開 `reason.py` 模型 thinking） |
| `DEXRAG_ROWNUM` | 關（基線 `None`） | `mvp4.py:2699`、`deploy/config.py:134` | ~90 行（`mvp4.py` 列編號 schema 與核對） |
| `DEXRAG_RRONCE` | 關（基線 `None`） | `infer_scope.py:189` | ~35 行（`server.py:681-714` `rerank_once`） |
| `DEXRAG_SAYCOND` | 關（基線 `None`） | `mvp4.py:166` | ~5 行（附 `mvp4_prompts/saycond.txt`） |
| `DEXRAG_SEALED_DIR` | 關（基線 `None`） | `mvp4.py:3012` | ~1 行（指定離線評測目錄） |
| `DEXRAG_INFER_PRODUCT` | 關（未設） | `infer_scope.py:107` | ~15 行（無型號時推論單一產品分支） |
| `DEXRAG_ROWPRINT` | 關（未設） | `mvp4.py:2510` | ~90 行（`mvp4.py` W1 印出整列手冊） |
| `DEXRAG_TRUTH1` | 關（未設） | `truth_check.py:40` | ~134 行（`truth_check.py` 全檔） |
| `DEXRAG_TRUTH1_RULE` | 關（預設 `strict`） | `truth_check.py:44` | ~5 行（選 `truth_check` 規則嚴寬） |
| `DEXRAG_STATE` | 佈署路徑（未設取預設） | `deploy/config.py:281` | ~1 行（覆寫 state 根目錄） |
| `DEXRAG_HANDOFF` | 佈署路徑（未設取預設） | `deploy/config.py:281` | ~1 行（覆寫 handoff 目錄） |
| `DEXRAG_ANCHOR` | 佈署路徑（未設取預設） | `deploy/config.py:281` | ~1 行（覆寫 anchor 目錄） |
| `DEXRAG_EXPORT` | 佈署路徑（未設取預設） | `deploy/config.py:281` | ~1 行（覆寫 export 目錄） |
| `DEXRAG_BACKUP` | 佈署路徑（未設取預設） | `deploy/config.py:282` | ~1 行（覆寫 backup 目錄） |
| `DEXRAG_RELEASES` | 佈署路徑（未設取預設） | `deploy/config.py:282` | ~1 行（覆寫 releases 目錄） |
| `DEXRAG_HF_CACHE` | 佈署路徑（未設取預設） | `deploy/config.py:282` | ~1 行（覆寫 HF cache 目錄） |
| `DEXRAG_MAIL_CONFIG` | 佈署路徑（未設取預設） | `deploy/config.py:283` | ~1 行（覆寫 `mail.json` 路徑） |
| `DEXRAG_PORT` | 佈署設定（未設取預設） | `deploy/config.py:285-286` | ~2 行（覆寫服務監聽 port） |
| `DEXRAG_TRIAL_START` | 維運工具（未設） | `deploy/ops.py:492,516` | ~1 行（`trial-report` 起始時間） |
| `DEXRAG_TRIAL_ROSTER` | 維運工具（未設） | `deploy/ops.py:519` | ~1 行（`trial-report` 名單路徑） |
| `DEXRAG_PRICE_PER_HOUR` | 維運工具（未設） | `deploy/ops.py:521` | ~1 行（成本估算每小時單價） |
| `DEXRAG_EBS_USD_MONTH` | 維運工具（未設） | `deploy/ops.py:521` | ~1 行（成本估算 EBS 月費） |
| `DEXRAG_ACCEPT_OUT` | 驗收工具（未設） | `deploy/acceptance.py:158` | ~1 行（驗收輸出目錄） |
| `DEXRAG_TEST_TMP` | 測試工具（未設） | `run_tests.py:171` | ~2 行（測試暫存目錄） |
| `DEXRAG_DEFAULT` | 僅評測腳本 | `eval/default_rule/mutate_v2.py:2` | 評測腳本專用，主服務不讀 |
| `DEXRAG_FALLBACK_RECORDS` | 僅評測測試 | `eval/sys1/test_fallback.py:3` | 測試專用，主服務不讀 |
| `DEXRAG_IA_OPT` | 僅安裝腳本 | `cloudtrial/install_all.sh:21,47` | 安裝腳本選項，主服務不讀 |
| `DEXRAG_LIVE_IGPU` | 僅測試 | `deploy/tests/test_e2e.py:4` | 測試專用，主服務不讀 |
| `DEXRAG_NOPE` | 僅測試 | `eval/sys1/test_demo.py:81` | 測試用無效開關範例，主服務不讀 |
| `DEXRAG_PAGE` | 僅測試 | `deploy/tests/test_page.py:5` | 瀏覽器測試開關，主服務不讀 |
| `DEXRAG_PAGE_REPLIES` | 僅測試 | `deploy/tests/test_page.py:6` | 瀏覽器測試開關，主服務不讀 |
| `DEXRAG_PAGE_SHOTS` | 僅測試 | `deploy/tests/test_page.py:7` | 瀏覽器測試截圖，主服務不讀 |
| `DEXRAG_X` | 僅腳本註解 | `eval/sys1/demo_up.sh:3` | 參數範例名稱，主服務不讀 |

## 表四：同一件事有兩個地方在判斷

| 判斷的事情 | 所有判斷位置（檔案、行號）與先後順序 | 判斷 |
|---|---|---|
| 這句是不是事故／危險 | 1. `desk.py:189-219,314` `danger`（規則）→ 2. `door.py:62-78`（`app.py:650-654` `door` 模型可加判或推翻規則）→ 3. `desk.py:225-230` `warned`（`layout:822` 再以 `danger` 掃原話與改寫句）→ 4. `app.py:782-788` 晚到 `door` 結果覆蓋回覆 | 【事實】`app.py:637,650,782`、`desk.py:822` |
| 要不要轉真人／業務 | 1. `desk.py:328-329` `HUMAN`/`SALES`（規則）→ 2. `door.py:62-78,97-100` `person`＋`about_a_machine`（`app.py:655-660`）→ 3. `turn.py:670,703` `person` 標記下交模型二判 → 4. `flow.py:47-52,157,190` 控制器 `business`/`handoff`＋`SALES_WORD` 核對 | 【事實】`app.py:637,655`、`turn.py:703`、`flow.py:190` |
| 回覆語言與語言切換 | 1. `wish.py:31-77`（`app.py:647,661` 模型判願望，失敗退 `wish.by_rule`→`asked.language`/`language_alone`＋`turn._for_one_question`）→ 2. `reply_language.py:98-143` `wrote`/`decide` 定 `ANSWER_IN` → 3. `app.py:663` 再呼 `asked.language_alone` → 4. `worker.py:204` `asked.unmarked`（`turn.py:273-284,349-353,520-532` 另有一套，展示版被 `DEXRAG_LANG=1` 擋住） | 【事實】`app.py:647-663`、`worker.py:203-206`、`turn.py:349` |
| 這句是不是追問／延續 | 1. `desk.py:619-636` `joined`（`app.py:712` 先濾舊 `state`）→ 2. `turn.py:667-719` `_put_in`＋`turn` 模型判 `other`/`question` → 3. 退路：`demo/server.py:235` `followup_handoff` → `:94,188` `resolve_followup_question`/`_resolve` → `asked.py:1182,1248` `new_question`/`follow_up` | 【事實】`app.py:712`、`worker.py:188-199` |
| 客人指的是哪個型號／產品 | 1. `desk.py:578-589` `models`（用於 `door`/`joined`/`layout`）→ 2. `turn.py:164-212,318-337` `named`/`_products`/`_placed` → 3. `demo/server.py:803-810,839` `asked.spelling`/`desk.unlisted`/`asked.either` → 4. `demo/server.py:549,554,854` `retrieve.Analyzer.route`＋`asked.names`＋`scope.named`＋`series_check.verdict` | 【事實】`turn.py:194`、`server.py:549,803,839` |
| 這句有沒有打錯字 | 1. `asked.py:561-584` `spelling`（型號錯字，進引擎前 `server.py:803` 與 `turn.py:166`）→ 2. `turn_system.txt:21`（`turn` 模型改寫順手改正明顯錯字）→ 3. `asked.py:1096-1133` `likely`（檢索前規則展開一般詞錯字，`asked.py:343`）→ 4. `demo/server.py:290-325` `ask_word`＋`mistyped`（查無答案後 LLM 反問一般錯字，`worker.py:207`） | 【事實】`server.py:302,803`、`asked.py:343` |
| 是不是寒暄／沒事要查 | 1. `desk.py:317-327,332-338` `front`（`HELLO_RX`/`THANK_RX`/`COMPLAINT`/`OFF`/`unreadable`）與 `desk.accepts(:388)` → 2. `turn.py:416-422` `SMALL_TALK`＋`_something_to_look_up` → 3. 退路：`demo/server.py:145` `_says_nothing` | 【事實】`app.py:637-640`、`turn.py:416`、`server.py:145` |
| 公司已確認事實 | 1. 進引擎前 `desk.py:330` `front` 呼叫 `confirmed(:278)` → 2. 出引擎後 `desk.py:797` `layout` 再次呼叫 `confirmed(:278)` | 【事實】`desk.py:330,797` |
| 資訊不足要不要反問細節 | 1. `flow.py:71-80,157,214` `needs_detail`＋控制器 `missing` 寫 `trace.detail` → 2. `desk.py:834-853,907` `_ask_detail` 產出反問；退路回覆由 `demo/server.py:169-185,241,271` `_with_detail`/`followup_handoff`/`asked_again` 處理 | 【事實】`flow.py:71,214`、`desk.py:834` |

## 還有什麼沒查

- `neon5` 無 `index_mvp3/chunks.jsonl`，`test_door.py` 與 `test_reply_language.py` 過 209 則純規則測試、49 則須 `hr.load()` 讀 index 者缺檔失敗；未在含 index 環境實跑完整測試。
- 僅依程式與 `counts.md` 清點，未讀第 15 場原文或禁讀目錄；`counts.md` 未細分之 `trace.gate`、`desk.front` 細項及 `ask_word` 實際反問次數標「紀錄看不出來」。
- 未清點檢索、作答、核對內部規則（僅表三列其 `DEXRAG_*` 開關）。
