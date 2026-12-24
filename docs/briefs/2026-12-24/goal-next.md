# 下一個對話的 goal（操作員 2026-12-24 15:40「我6點下班 我想開新對話跑goal」）

把 `/goal` 那一段整段貼進新對話。細節都在這裡和它列的檔案，不用貼。

## 接手時先做

1. 讀 `docs/TASKS.md` 最上面的總覽與「斷點 2026-12-24 15:45」、`docs/PLAN-2026-12-24.md`、`docs/briefs/2026-12-24/host-run-4.md`。文件和程式不一致時，以實際跑出來的為準。
2. **先問系列停在複審前（15:53 停掉所有背景工作）**：修正已 commit `a05d9af`，worktree `C:/data/tmp/dx/sys1/askseries` 是乾淨的。下一步就是複審，一位沒寫過它的 agent：
   - 派工內容照抄 `C:/Users/ben.chang/.claude/projects/C--data-Dexmart-rag/5cedbe0b-d4ab-42c7-8599-c4dfcf4e2f5e/workflows/scripts/rag-ask-series-fix-wf_a46b3720-d2a.js` 裡的 Recheck 那一段，不要重跑 Fix。查完該查的就收，不加測範圍外的東西，不測簡體；超過 40 分鐘就去看它在做什麼。
   - 特別看 `infer_scope.all_series`：判斷「全部系列」的規則變得很長（改了約 50 行正則）。同一類再不過，就縮成「有全部／所有＋系列，而且沒有否定詞」，其餘一律再問一次，不要再補詞。
   - `test_t48.py` 的 `test_r2_search_rejects_lone_surrogates_with_a_record` 只在這個 worktree 失敗，因為它少了 `index/embeddings/granite/meta.json`；在 `suite` worktree 通過，和程式無關（已查清）。
3. 查主機是不是 `stopped`。
4. 合併後跑筆電全套：`C:/data/tmp/dx/sys1/suite` checkout 到新的 master commit；把 `C:/data/tmp/dx/sys1/tmp-pm23/suite5/f` 改名成 `f-75ecb80`、`r5.json` 複製成 `r5-75ecb80.json`；再重複跑 `.venv/Scripts/python.exe /data/tmp/dx/sys1/tmp-pm23/suite5/seg.py 480` 到剩 0 個檔案，最後從 suite worktree 跑 `cmp5.py`。記憶體低於 2 GB 它會自己停，同一個指令可以接著跑。
5. 主機第 4 場：B 段的 commit 寫進 `C:/data/tmp/dx/sys1/tmp-pm24/commit-b`（A 段 `commit-a` 已寫好）。筆電要整場開著、插電、連網路；操作員 18:00 下班，還沒說筆電會不會留在公司，沒有確認就排 12-28。

## 每一格怎麼算完成

照 `docs/PLAN-2026-12-24.md` 三之二的表：審查 PASS 並合併，或主機量過，才給分。做一半不算。

| 順序 | 做什麼 | 分 | 怎麼算完成 |
|---|---|---|---|
| 1 | 錯字補廣（`sys-typo3`） | 4 | **已完成**：`09dd69f` 合併，`reviews/2026-12-24-typo-wider.md` |
| 2 | 沒寫型號先問系列（`sys-askseries`） | 7 | 複審 PASS 合併 |
| 3 | 筆電全套測試 | – | 合併後的 commit 跑 `/data/tmp/dx/sys1/tmp-pm23/suite5/seg.py`、`cmp5.py`；產品造成的新失敗 0 |
| 4 | 主機第 4 場 | 5 | 照 `host-run-4.md`，腳本在 `C:/data/tmp/dx/sys1/tmp-pm24/`（副本 `docs/briefs/2026-12-24/host4/`）；兩位沒參與實作的 agent 評分；過了才換展示版，並重做備援頁重播與彩排頁 |
| 5 | 模型先理解 | 5 | 依第 4 場真模型的 649 句決定：照模型的判斷用，或改成反問「您是指 X 嗎」；審查 PASS、主機量過、決定開或關 |
| 6 | 12-29 彩排；對話問題分類，定下要修幾項 | 2 | 彩排照 `docs/demo/2026-12-29-rehearsal.md` 走完；分類表寫進 `docs/TASKS.md` |
| 7 | 不懂就反問一個具體細節 | 8 | 模糊題最多反問兩次再轉真人；清楚的題不反問；審查 PASS |
| 8 | 修「會答錯或卡住」那一類，主機驗過 | 13 | 只修第 6 列定下的項目，不追加 |
| 9 | 速度收尾 | 8 | 4 人同時 p95 ≤30 秒，或把要花錢的選項整理好交給操作員決定 |
| – | 真的信箱收到案件 | 6 | 等 IT 帳號，不算在 goal 裡 |
