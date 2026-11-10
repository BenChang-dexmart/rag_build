# Flow-1 步驟 2 規格挑戰（Fable planner，2026-11-11）

對象：`docs/MILESTONES.md`「## Flow-1」步驟 2 條文 7–18、pass 段、Result 11-11；分支 `flow1` 的實作（`flow.py`、`controller.txt`／`controller_v2.txt`、`test_flow.py`、`reason.py` forced、`demo/server.py`、`deploy/`、`eval/flow1/matrix.py --flow`）。只讀 `gpu_job/flow1/{out,composed,judge}/` 與五個 dev 題檔；沒碰封存題；沒載模型（離線跑了 `graph1.link` 與 `test_flow.py`，15 項通過）。

## 結論

**先改三件小事再開 GPU 驗證**（都不是門檻）：(1) `flow.fixed` 在 fact 已回答時選 ask_product／handoff 會把已驗證的答案換成固定句，一行修掉；(2) flow2 要沿用 v1 的 fact 回覆，不要第三次跑 fact 路線；(3) 條文 17 的修訂過濾器先離線數影響幾則，決定在跑前或跑後做。條文 16 的縮窄（只做 alarm 規則）**可接受**，我早上第 3 點修正案的「寬規則」撤回，理由見證據 2。v2 在 dev 上的收益**跑之前就已知**（4 題，來自已存列），所以這次 GPU 跑量的是 v2 的退步，不是收益；v1／v2 在 dev 上決定，封存題只量選定的那版。

## 證據（重算自 matrix.jsonl、scored_final.json）

1. **條文 12–15 與資料一致。** B 在 279 題的選擇、fact 狀態、verdict 全部對得上 Result。`flow.messages`／`parse`／`SCHEMA` 與量測用的 `eval/flow1/controller.py` 是同一份程式（後者改成 import flow）；prompt sha `6d3499ba…` 有測試鎖住。
2. **寬規則（fact 拒答＋有型號就不准 finish）在資料上不成立。** 「fact 非回答＋有型號」共 30 題，B 選 finish 的 10 題中：g5d-017 送 graph 步會答對（B0／C 已存列 correct），**mvp3-294 送推論步會答錯**（B0／C 同一列 wrong，ABSTAIN 標準答案），其餘 8 題仍是正確的不答。+1 −1，且 −1 是 hazard。條文 10 的「沒證據就說沒有」目前只實作成「再走一步沒答就保留 fact 回覆」，擋不住 294 這種「有答但錯」。所以我的前提沒成立，寬規則撤回。
3. **g3d-022 不是控制器問題。** 它 `named=[]`（CANopen 協定題，無型號），fact 路線漏掉 canopen-zh p9；A 送推論步還答錯。早上我把它列在「有型號」是錯的，更正。
4. **alarm 規則只打中 1／279。** 離線 `graph1.link` 跑 30 題有型號的非回答：只有 g5d-017（`blink:4`、`alarm:4`）。23 題有型號的 fact **回答**帶 alarm／blink key，所以「非回答」這個閘才是讓它罕見的原因——規則本身是通則（圖裡有這筆就查），但 n＝1 無法與雜訊區分，只能標「tuned on dev，n＝1」，由封存題的警報題檢驗。
5. **v2 的 dev 收益已知。** 目標 8 題（B 該答卻拒答）拆開：rd-032、rd-033（選型步已存列 answer、correct）、rd-036（計算步 answer、correct）、g5d-017（graph 步 answer、correct）→ v2 可修 4 題；rd-034、g4d-023 是**選型步自己拒答**（oms2-ss p2 有列）；g3d-022 是 fact 檢索；g3d-011 是沒型號推論政策（A／B0／C／B′ 全答對，等操作員第 1 項）。早上「降到 ≤ 2」的目標要改寫為：**可歸因控制器的 0，總數 ≤ 4，剩下每題標明屬於哪一層**。
6. **v2 的風險面在 dev 有量尺。** 「selection 不需型號、clarify 也可選」的風險是 dev150 的 14 題 CLARIFY（都是「這台…多少」型，不是「哪一款」型）被改送選型步 → hazard CLARIFY > 0；「sizing 排在 handoff 前」的風險是 B 的 13 題 handoff 被改送計算步——13 題我讀過，沒有一題帶質量／力臂，風險低。兩者都由 dev 跑直接量到。
7. **實作與條文不符處：**
   - `flow.fixed`：fact `answer` 時選 ask_product → 回 CLARIFY 固定句；選 handoff → 回 ABSTAIN 固定句。條文 13 說「顧客不因再走一步失去已驗證的事實」，這是唯一結構性會掉答的地方。279 題 B 沒出現過（fact 回答時 B 只選過 1 次 business，rd-048，有接句），所以是未量到的風險，封存題才會第一次看到。business 已經是「接句」，handoff 照做、ask_product 視為 finish 即可。
   - 條文 17 **完全未實作**：`reason.HANDOFF` 仍在（220 則已存再走一步回覆中 3 則用它）；`mvp4.filter_revisions`／決策 25 註記沒套到再走一步的 claims。前者是字面問題，跑後補；後者會改回覆內容，若跑後才做，驗證過的流程就不是上線的流程。
   - `matrix.py --flow`：flow2 對 279 題再呼叫 `engine._ask_fact`（第三次），多 ≈ 28 分鐘，且 v1／v2 的差異會混進 fact 路線的場次雜訊（C1：37／211 live-vs-batch 不同），無法歸因。
   - `demo/server.py` 仍保留 `DEXRAG_REASON=1` → `ask_live` 的舊分支在 flow 之前；Prod-1 釘它 absent，無害，但條文 12 說只有 `mode="think"` 是分類器入口。
   - `deploy/tests/engine_t48.py` test_5 沒帶 mode 呼叫 → 主機上現在會走 flow（多一次控制器呼叫，只記錄不斷言）；150／150 等價測試明確帶 `general`，不受影響。
   - TASKS 第 147 行說完整性-1 的 4 條上限修正「併入 Flow-1 步驟 2 一起量」，MILESTONES 範圍外清單說它另開規格。它改 `mvp4.py` 會動 dev150 的 fact 回覆，混進這次驗證就分不出是流程還是上限造成的差異——**不要併入這次跑**。
   - 條文 13 的「再走一步沒答→保留 fact 回覆」在 279 題從未觸發（220 則再走一步列中 0 則在 fact 已回答時變非回答），只有單元測試覆蓋。
8. **評測計畫（條文 18）缺的東西：** 沒定義「與步驟 1 組合的 B 比較」怎麼比、哪個數字決定 v1／v2、什麼情況退回。見下一步。
9. **重複性風險：** 控制器 temperature 0，但 fact 回覆若因場次雜訊變字，選擇也可能變。要把「fact 文字相同但選擇不同」單獨數出來，那才是控制器不穩的證據。

## 下一步（誰、做什麼、怎麼量、何時改變方向）

誰：開發 agent（Opus high）；PM 不改程式。commit 作者欄全是 claude_2，看不出 `flow.py` 誰寫的——TASKS 要記，若是主對話寫的，`rag-reviewer` 在跑前先審 `flow.py`（不等階段末）。

跑前（CPU，半天內）：
1. `flow.fixed`：fact `answer` 時 ask_product → 保留 fact 回覆（視為 finish）；handoff → fact 回覆＋轉介句（同 business）。測試：兩例都不掉 claims。
2. `matrix.py` flow2 步：用 eval 端包裝讓 `engine._ask_fact` 回傳該題 v1 列的 fact 回覆（finish 列的 reply 本身；再走一步列的 `fact` 欄）；只在 v2 選擇與 v1 不同時跑再走一步。
3. 離線跑 `mvp4.filter_revisions` 過 220 則已存再走一步回覆的 claims，數有幾則會變：> 0 → 條文 17 的過濾器跑前做；0 → 跑後補（含 HANDOFF 字面統一，3 則依文字相同規則重判）。
4. 跑前先把 v2 的預期 dev 結果寫下（第 5 點的 4 題），作為「收益已知」的對照。

GPU 跑（一場，≈ 1.5 小時含開機）：v1 走 `engine.ask(question)` 全 279 題；v2 控制器過 v1 的 fact 回覆；v2 再走一步只跑選擇不同的題。

怎麼量（報告必含）：
- 每題：v1 選擇 vs 步驟 1 的 B 選擇（同／不同）；fact 文字相同但選擇不同的題數；回覆文字與步驟 1 相同 → 沿用 verdict（Eval-2），不同 → 兩位評審（事實錯誤要兩位一致，同步驟 1）。
- dev150：回答數、hazard（ABSTAIN／CLARIFY／no_data 變回答，業務轉介另列）、掉答題號、確認事實錯誤。
- 情境 129：ok／correct／該答卻拒答（列題號並標層：控制器／選型步／fact 檢索／沒型號政策）。
- 延遲：各路徑中位與 p95，這次是端到端實測（步驟 1 是加總），再走一步題數對照步驟 1 的 15。
- v2 同上，另加：4 個目標題修了幾題；14 題 CLARIFY 與 13 題 handoff 的選擇是否不變。

決定 v1／v2（在 dev，開封存前）：v2 修 ≥ 3／4 目標題 **且** 無退步（hazard 0／0／0、dev150 不掉答（場次雜訊 ±2 內且掉的題 fact 文字有變才算雜訊）、無新確認事實錯誤）→ 採 v2；否則 v1。封存題只量選定版；另一版跑參考列，**不拿它選版**（否則是對 holdout 選模型）。

退回（任一）：出現任何 hazard 題；dev150 回答 < 147；新確認事實錯誤；fact 文字相同的題中 > 5 % 選擇與步驟 1 不同；v1 再走一步題數與 15 差 > 5；可歸因控制器的拒答 > 0（v2）。退回後的方向同早上：B0 規則層放前面（業務／選型／計算走規則，LLM 控制器只管剩下），再量。

誠實回報的最低要求：v2 的 dev 數字標「tuned on dev；4 題目標已知、1 規則 n＝1」；dev 不算收益證據，只算無退步證據；收益由封存題證明。

## 規格修改（Fable 2026-11-11，已寫進 `docs/MILESTONES.md`，門檻、通過規則、封存題使用未動）

1. 條文 13 補：fact 已回答時 ask_product／handoff 不得換掉 fact 回覆（handoff 接句）。理由：證據 7 第一點。
2. 條文 16 補：(a) 11-11 第 3 點修正案收斂為 alarm 規則，寬規則撤回（證據 2、3、4）；(b) 目標改寫為「可歸因控制器 0、總數 ≤ 4、餘題標層」（證據 5）；(c) v1／v2 在 dev 決定，封存題只量選定版（避免對 holdout 選版）。
3. 條文 17 補：跑前離線數過濾器影響則數，> 0 跑前做。理由：驗證過的流程要等於上線的流程。
4. 條文 18 改寫：跑法、比較定義、報告欄位、退回條件如上；flow2 沿用 v1 fact 回覆；完整性-1 修正不併入。
5. Result 註：g3d-022 無型號（更正早上的「有型號」）。

## 要操作員決定的事

1. **封存題組成（計數，不是題目）**：這次流程的每個分支都要有題才量得到：建議 brief 要求情境題中至少——沒型號選型 15、計算（含「可否核准」句型）5、有型號警報／閃燈 20、有型號手冊沒寫（ABSTAIN 型）20、沒型號且答案依型號而異（CLARIFY 型）15、業務 10、須轉工程（保證／認證／報告）10；事實題 ≥ 200（11-10 第 2 項）。封存題使用是操作員的，我只建議預設值；不決定就照這個寫 brief。
2. 操作員第 1 項（沒型號計分）仍開著；新資料：g3d-011 四個會推論型號的候選全答對。它決定條文 15 要不要開 `think:fact` 推論。
3. 業務轉介答在 ABSTAIN 題算不算正確的不答（mvp3-271、-274）——B 的嚴格合格靠它（早上已列）。
4. rd-023（fact 路線把推論寫成事實，所有候選都有）另開小項（早上已列）。

## 補充裁定（Fable，2026-11-11，GPU 驗證前；HEAD 67f2808）

讀過 `flow.py`、`reason.py` 的 `_supersede`／`_notice_lines`／`selection()`、`matrix.py` 的 flow／flow2 列、兩份審核。五點裁定（條文已改，標 Fable 11-11）：

1. **selection 不跑修訂過濾器：接受，條文 17 縮窄。** 過濾器的勝出判定是「同一本新版文件＋文字相關」，不看型號；選型回覆一款一條，跑了會把別款的列當勝出而刪掉合格型號。`NEWER` 五組中只有 `ev-ss` 是規格表。驗證：GPU 報告數選型回覆引用舊版規格表的則數（預期 0–1）。
2. **「比較不完整；此產品未列入規格表，建議轉工程師。」：保留。** 條文 9 改寫為「固定用語前可加一句說缺什麼」（這正是條文 10）。尾句對齊 `mvp4.ABSTAIN` 在跑後做（純字面，不改 verdict）。
3. **`flow.HANDOFF_LINE`：接受，列入固定用語集（第四句）。** `mvp4.ABSTAIN` 說「沒找到答案」，接在已驗證事實後面自相矛盾，所以需要一句不同的話。dev 0 次、封存題會是第一次出現——報告要數它。附帶：Prod-2 的 `ticket_offer` 要在 `flow.next == "handoff"` 且 outcome 為 answer 時也提供工程工單（寫進條文 9）。
4. **v2 範例 IP65：接受。** 五個 dev 檔 0 次出現 IP65／防護等級；第一版（12 V）是 rd-032 換數字，不行。sha `46a91dd9…` 寫進條文 16，由 manifest 釘住。
5. **v2 延遲規則：更正。** `same_as_flow` 列取 v1 列的 `wall_s`（同一路徑）；選擇不同的列取 v1 回覆的 `timings.fact_s`＋flow2 列 `wall_s`。原提案對每列都加 fact 時間會在 v1 已走再一步時少算。報告標「組合值」。

另：rag-reviewer 提的 `state`（反問不帶 state，與一般模式相同、頁面保存）與 item 10 只做到「保留 fact 回覆」——都照我早上的立場：由 hazard 行為量，不擋跑。

**GPU 驗證可以開始。** 不再需要任何跑前程式修改；上面 5 點是條文與報告規則。
