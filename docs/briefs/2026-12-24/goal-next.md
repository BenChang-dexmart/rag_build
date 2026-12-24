# 下一個對話的 goal（操作員 2026-12-24 15:40「我6點下班 我想開新對話跑goal」）

把 `/goal` 那一段整段貼進新對話。細節都在這裡和它列的檔案，不用貼。

## 接手時先做

1. 讀 `docs/TASKS.md` 最上面的總覽與「斷點 2026-12-24 15:45」、`docs/PLAN-2026-12-24.md`、`docs/briefs/2026-12-24/host-run-4.md`。文件和程式不一致時，以實際跑出來的為準。
2. 看兩條分支停在哪裡（舊對話關掉時，做到一半的 agent 會停）：
   - `git -C C:/data/tmp/dx/sys1/askseries log -3 --oneline` 與 `status --short`；`git -C C:/data/tmp/dx/sys1/typo3 …` 同樣。
   - 有沒 commit 的改動：先看 `git diff`，是修正做到一半就接著做完，不要丟掉。
   - 複審有沒有做完：看 `C:/Users/ben.chang/.claude/projects/C--data-Dexmart-rag/5cedbe0b-d4ab-42c7-8599-c4dfcf4e2f5e/subagents/workflows/wf_a46b3720-d2a/journal.jsonl`（先問系列）與 `wf_799ddfc4-e60/journal.jsonl`（錯字補廣），每行一個 agent 的結果。沒有 PASS 就重派一位沒寫過這段程式的 agent 複審；派工內容在同一個 session 資料夾的 `workflows/scripts/`。
3. 查主機是不是 `stopped`。

## 每一格怎麼算完成

照 `docs/PLAN-2026-12-24.md` 三之二的表：審查 PASS 並合併，或主機量過，才給分。做一半不算。

| 順序 | 做什麼 | 分 | 怎麼算完成 |
|---|---|---|---|
| 1 | 錯字補廣（`sys-typo3`） | 4 | 複審 PASS 合併；只剩簡體的問題不擋（操作員：不會有簡體字使用者）；再不過就放棄，也算這一格結束 |
| 2 | 沒寫型號先問系列（`sys-askseries`） | 7 | 複審 PASS 合併 |
| 3 | 筆電全套測試 | – | 合併後的 commit 跑 `/data/tmp/dx/sys1/tmp-pm23/suite5/seg.py`、`cmp5.py`；產品造成的新失敗 0 |
| 4 | 主機第 4 場 | 5 | 照 `host-run-4.md`，腳本在 `C:/data/tmp/dx/sys1/tmp-pm24/`（副本 `docs/briefs/2026-12-24/host4/`）；兩位沒參與實作的 agent 評分；過了才換展示版，並重做備援頁重播與彩排頁 |
| 5 | 模型先理解 | 5 | 依第 4 場真模型的 649 句決定：照模型的判斷用，或改成反問「您是指 X 嗎」；審查 PASS、主機量過、決定開或關 |
| 6 | 12-29 彩排；對話問題分類，定下要修幾項 | 2 | 彩排照 `docs/demo/2026-12-29-rehearsal.md` 走完；分類表寫進 `docs/TASKS.md` |
| 7 | 不懂就反問一個具體細節 | 8 | 模糊題最多反問兩次再轉真人；清楚的題不反問；審查 PASS |
| 8 | 修「會答錯或卡住」那一類，主機驗過 | 13 | 只修第 6 列定下的項目，不追加 |
| 9 | 速度收尾 | 8 | 4 人同時 p95 ≤30 秒，或把要花錢的選項整理好交給操作員決定 |
| – | 真的信箱收到案件 | 6 | 等 IT 帳號，不算在 goal 裡 |
