# Review: Graph-R audit fix 3 — 2026-11-05

Reviewer: `reviewer` agent. Saved verbatim by PM.

結論：可以合併

沒發現問題

逐項驗證（範圍：`git diff HEAD -- graph_r.py test_graph_r.py`）：

1. **assignment 子句切分（en/zh）**
   - 我用 HEAD 版 graph_r.py 在 scratch 重建一份（OUT/REPORT/EXPORT 改寫到 scratch，沒動 index/），再和目前的 `index/graph_r.jsonl` 比 edge 集合。結果只少了 9 條，沒有新增：
     - 5 條 `assigned_by → param:09-16`：bvp-com-en/zh、dev-com-en/zh、lc1-com 的 1400h NET-IN。
     - 4 條自我參照的 `depends_on`：`object:050eh/410eh → param:05-15`，在 dev-com-zh p25 和 lc1-com p18。
   - 其他 assigned_by 全部保留：NET-IN 列的 09-01、09-15 還在（en 和 zh 都有）；ev-um / ev-com-en 的 NET-IO 列的 09-01、09-08 還在；所有 NET-Xn → 09-xx 的邊都還在。
   - 09-16 沒有遺失：5 份手冊的 1400h 都還有 `depends_on object:1400h → param:09-16`（舊版就有，這條不在這次減少的 4 條裡）。depends_on 171→167 剛好就是上面那 4 條 05-15 自我參照。
   - 補充（舊行為，這次沒改，不算 finding）：NET-IN 列的 range「09-01 ~ 09-15」只產生兩端點 09-01、09-15 的邊。09-02..09-14 是由各自的 NET-Xn 參數列產生 assigned_by。HEAD 也是這樣。

2. **object loop 的 self-exclusion**（graph_r.py:498-499）：只跳過 `source_params`，也就是這一列自己的 key 參數加第一欄的參數。實際只移除那 4 條 05-15 自我邊。指向其他參數的 depends_on/maps_to 都沒少，例如 05-15 列裡提到的 03-13/03-29。

3. **三個不變量是否真的跑完整 build()、舊行為下會不會失敗**：`full_build` fixture 呼叫真的 `graph_r.build()`，只把 OUT/REPORT/EXPORT 改到 tmp，並 assert 邊數等於 `report["totals"]["kept"]`。把新測試套在 HEAD 版 graph_r.py 上跑：`test_full_build_has_no_self_referencing_dependence_or_mention` FAIL、`test_full_build_assignment_targets_have_clause_evidence` FAIL、新增的子句、logic、own-register 單元測試也都 FAIL。把 `_without_notes` 改成直接回傳原字串再跑，`test_full_build_mapping_hex_is_printed_outside_editorial_notes` FAIL。結論：三個不變量都抓得到它們要擋的舊行為。

4. **之前的修正**：獨立掃了 `index/graph_r.jsonl`，「hex 只出現在 [...] 編輯註記裡」的 maps_to = 0；`assigned_by → 09-16` = 0。

5. **測試**：`DEXRAG_MVP=3 python3 -m pytest -q test_graph1.py test_graph_r.py test_graph_r2.py` → 159 passed。maps_to 2057、depends_on 167、assigned_by 89、mentions 48、has_model 28，總共 2389。

未檢查：offline 各題組「沒有遺失 ID」的說法（沒有重跑）；index/graph_r_report.json 和 export 的內容；docs/MILESTONES.md 的修改；PDF 原文是否和 corpus 文字一致。
