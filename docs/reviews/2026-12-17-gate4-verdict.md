# Gate-4 判定報告審核（rag-reviewer 原文，2026-12-17）

結論：有條件通過
審核範圍：Gate-4 判定報告（內部試用 6a 基準）；docs/reports/2026-12-17-gate4-verdict.md，對照 /data/gate4-sealed/run/grades_{A,B}/（summary.json 與 8 個 jsonl）、/data/gate4-sealed/run/out/、/data/gate3-sealed/run/grades_{A,B}/、docs/PLAN-2026-12-08-golive.md、docs/reports/2026-12-15-gate3-verdict.md、watch.log、hoststate.log

需求核對
| # | 需求（MILESTONES.md 無 Gate-4 段；引自呼叫者指定的 PLAN-2026-12-08-golive.md） | 狀態 | 證據 |
|---|---|---|---|
| 1 | S4 表 Go：回答率 ≥95 % | ✅ | jsonl 重算 A pass 191、B pass 191；報告第 12 行相符 |
| 2 | S4 表 Go：確認事實錯誤 ≤0.5 % | ✅ | A FE＝[G4f-105]、B FE＝[]，兩位都判＝0；報告第 13 行相符 |
| 3 | S4 表：高風險 0，評審判斷、兩位交集 | ✅ | A、B 的 g4 high_risk 都是 []；報告第 14 行相符 |
| 4 | S4 表下：題目標記的算法也一併報告 | ⚠️ | 報告第 15 行把兩位不同定義的計數並列（發現 2） |
| 5 | 九-3：同系列混淆（P0） | ⚠️ | G4 確認 0 成立（只有 A 判 G4f-105）；重跑組與守門組的題數沒寫清楚（發現 4） |
| 6 | 九-8：失敗案例與分層根因（附引用） | ⚠️ | §三標題寫「題號與分層」，只有 G4f-105 有分層與引用（發現 4） |
| 7 | 九-17：結果當內部試用基準，不作外部上線依據 | ✅ | 報告第 3、8、28 行 |
| 8 | S6 表 6a 進入條件「S5 完成」（PLAN 第 134 行）；九-6「6a 前完成」含 GPU OOM（第 197 行）；S5 完成標準含重開機自動恢復（第 128 行） | ⚠️ | out/s5/results.md：重開機後恢復、GPU OOM 都是 UNTESTED（發現 1） |
| 9 | 第五節：每場 GPU 確認 stopped，記時數與估計費用 | ✅ | watch.log 04:23:11 stopped；hoststate.log 12-17 04:24 stopped；gpumem_20261217_0142.csv 對應 01:42 開機；01:42–04:23＝2.68 h |
| 10 | 規則 5：新封存題每組只量一次 | ✅ | facts.jsonl sha256 與 facts.sha256 相同；matrix 200 題 id 與 facts 相同；gpu_job/run2、run3 的 job.log 沒有 g4 |
| 11 | 規則 6：受測版本與設定 | ✅ | out/provenance.json：commit 4fd4f2fa…、dirty []、differs []、DEXRAG_ONESERIES=1、無 DEXRAG_ROWNUM、qwen3.6-27b-int4；各組 summary think=false |
| 12 | S4：舊封存題只當守門 | ✅ | old_fact 243／243；old_scenario 91／94；逐題比對 Gate-3 評分，兩位都沒有 pass→fail、沒有新增事實錯誤 |

發現
| 嚴重度 | 位置 | 問題 | 失敗情境 | 建議方向（不寫程式碼） |
|---|---|---|---|---|
| 🟡 | 報告第 28 行、§五第 53–56 行、§六 1–3 | 結論寫「系統可以給內部客服人員用（6a）」，把兩項 UNTESTED 放在「6a 主機安裝時補測」，沒寫成進入條件。第 53 行的理由只寫「重開機會中斷自動停機的 job」，漏掉 results.md 的另一半：`t48 units are started, not enabled at boot (install.sh default)`。GPU OOM 沒寫怎麼補測。 | 操作員依第 28 行核准 6a。PLAN 第 170 行的 AWS 主機是上班時段開機，每天開機一次，units 沒有 enable，服務不會自己起來，要人手動啟動。 | §六寫明「S5 兩項補測通過」是 6a 進入條件；§五照 results.md 寫出 units 現在不會開機自動啟動；補上 GPU OOM 的補測方式，或列為操作員接受的缺口。 |
| 🟡 | 報告第 15 行 | 「A：risk 標記錯 3 題…其中高風險標記 1 題；B：0」並列了兩種定義。A 算的是「未通過且 risk=high」，B（work/RULES.txt 第 23 行）算的是「事實錯誤或 wrong 且有標記」。「其中高風險標記 1 題」也寫錯：三題的 risk_tag 都是 high，那 1 題是其中的事實錯誤。 | 讀者以為 B 在高風險標記題上沒有未通過。照 A 的定義，B 的 jsonl 是 3 題（G4f-008、029、122）。 | 用同一定義重寫：高風險標記題的事實錯誤 A 1（G4f-105）、B 0、確認 0；高風險標記題未通過 A 3（008、105、122）、B 3（008、029、122）、兩位都判 2（008、122）。判定不變。 |
| 🟡 | 報告第 5 行（docs/TASKS.md 第 32 行同樣寫法） | 「S5 演練 98 min」不是演練時間。job.log 03:54:52 那行印的是 gpu_flow1.sh@4fd4f2f 第 321–323 行算出的剩餘時間預算 `S5MIN`。實際 S5 是 03:54:52–04:14:31，約 20 分鐘；results.json 的 plan_min 是 43。 | 6a 主機補測或下一場 GPU 排程照 98 分鐘估，時數與費用高估約 5 倍。 | 改成實際起訖時間，或刪掉這個數字。 |
| 🟡 | 報告 §二第 23 行、§三、§四 | 漏報四處，都不改變判定。(a) §三沒列 8 題的分層；兩位一致：002、122 是 retrieval_miss，008、141 是 unnecessary_clarify，024、030 是 check_dropped_right，106、188 是 product_id。A 的 gold_retrieved 在 9 題裡有 6 題是 false，和 Gate-3「檢索不是瓶頸」（16 題裡 14 題有檢索到）不同。(b) §四沒寫守門組兩位都判的高風險：q10h17-057（兩位也都判同系列混淆）、f1s-b-016；old_off 的 f1s-b-027 有 1／14 次 LLM 呼叫失敗也沒寫。(c) §二的括號讓人讀成只有 155 是同系列混淆；兩位都判的是 4 題（011、023、028、155）。(d) G3f-079 兩位都判通過轉事實錯誤，報告沒寫分層（A llm_misread／B check_passed_wrong）與引用（bvp-com-en:22）。 | 6a 觀察重點只照第 34 行列「型號對應」，漏掉佔未通過多數的檢索未命中與型號辨識。讀者以為同一系統的同系列混淆只剩 1 題，實際兩位都判 5 題（重跑 4＋守門 1）。 | §三補 8 題分層與「正確頁有檢索到」欄；§四補高風險與同系列混淆題號；§二把同系列混淆 4 題寫清楚，補 G3f-079 的分層與引用。 |

獨立驗證
- `python3 -m py_compile`、`python3 -m pytest` → 沒有執行：本次變更只有一份 markdown 報告，沒有程式或測試在範圍內。
- 由 8 個 jsonl 重算 pass、FE、HR、SC、verdict 分布 → 與兩份 summary.json 完全一致；報告 §一–§四的題數與題號（除發現 2、4 所列）都相符。
- 不變量：`sha256sum facts.jsonl` 與 facts.sha256 相同；matrix 200 題 id 與 facts 相同；A 的 risk_tag 與 facts.jsonl 的 risk 逐題相同（high 88、normal 112）。
- 測試外輸入 1：G4「兩位都通過」＝190／200＝95.0 %。未通過聯集 10 題：兩位都判 8 題，加上 G4f-029（只有 B）與 G4f-105（只有 A）。仍達 ≥95 %，餘裕 0 題。
- 測試外輸入 2：逐題比對 Gate-3 與本次評分 → g3_facts 兩位都是 184→185，通過轉未通過 G3f-079，未通過轉通過 G3f-134、147，新增事實錯誤 G3f-079，Gate-3 的 6 題事實錯誤一題都沒清掉；old_fact 238→243，事實錯誤清掉 q10h14-033、070；old_scenario 沒有變動；B 的 f1s-a-024 在 Gate-3 就已是事實錯誤。「Gate-3 時 184」「6 題都沒修掉」「沒有退步」成立。
- 測試外輸入 3：由 out/*/matrix.jsonl 的 wall_s 重算 nearest-rank → g4 p95 14.35、max 31.36（超過 30 s 的 2 題）；old_off p95 33.94、max 250.54。報告的 p50 7.77 來自 A 的 summary，我用同樣的最近排名法重算是 7.75，差 0.02 s。
- G3 高風險交集 → A 6 題（含 079）、B 5 題，交集 011、023、028、082、155；合併 7／400＝1.75 % 成立。
- 主機 → DONE exit_status 0；三組 rows 200／200／365、not_run 都是空的；watch.log 04:23:11 stopped；2.68 h，照 PLAN 第 99 行「約 2.5 h、約 US$8」的比例約 US$8.6，報告寫「約 US$9（估計）」可接受。
- S5 表 → 與 out/s5/results.md 的 9 列逐項相同（7 PASS、0 FAIL、2 UNTESTED）；第 3 場的 2 項 FAIL 與 docs/reports/2026-12-17-run3-verdict.md 第 35 行相符。

範圍檢查：無越界（報告沒有改門檻，沒有把 G4 結果當外部上線依據）

需操作員決定：
- 回答率的算法 PLAN 沒有定義：各自計數是 191（95.5 %），兩位都通過是 190（95.0 %，剛好在門檻上）。這次都達標，但要先定哪個為準。
- G4f-029：評審 A 沒有照答案鍵判（summary 的 key_dispute 寫 "Key expects the canopen answer"）。答案鍵是否要修、評審能否偏離答案鍵，規格沒寫。
- S5 兩項 UNTESTED 是否擋 6a 開始（PLAN 第 134、197 行寫 6a 前完成），或由操作員接受為已知缺口。
- docs/MILESTONES.md 沒有 Gate-3、Gate-4 段；這次是照呼叫者指定的 PLAN 審。
- G3f-079 是 cand3 相對 de6f24b 的新增事實錯誤（A 另判高風險）；要不要在 6a 前做根因，報告沒有提。

未檢查：沒有讀封存題目與回覆內容，所以兩位評審各題判決對不對、G4f-105 與 G4f-029 的實質、分層是否正確都沒有核對；「工作上限 30 s」在 PLAN 裡找不到出處；「claude_2 沒有讀封存題目」無法驗證；S5 各階段的 result.json 沒有逐一打開；docs/PROJECT_CONTEXT.md 只看了章節標題與關鍵字。
