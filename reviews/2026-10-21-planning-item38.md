# 審核紀錄：Planning update — MILESTONES P1 決定 38（Gemini 管線規格審查）

- 日期：2026-10-21
- 範圍：commit cffdf9f（docs/MILESTONES.md、docs/RETRIEVAL_ROADMAP.md）
- 審核者：rag-reviewer

## 審核原文

結論：通過
審核範圍：planning update（MILESTONES P1 item 38、Planned order stages 6/8/14/15；RETRIEVAL_ROADMAP rows 3/9/10、bullet 18）；commit cffdf9f vs 29a4a79；/data/Dexmart/rag/docs/MILESTONES.md、/data/Dexmart/rag/docs/RETRIEVAL_ROADMAP.md、/data/Dexmart/rag/docs/PROJECT_CONTEXT.md（原則比對）、/data/Dexmart/rag/corpus.json（`title` 欄位存在性）

需求核對
| # | 需求（引自 MILESTONES.md） | 狀態 ✅/⚠️/❌ | 證據（file:line 或命令結果） |
|---|---|---|---|
| 1 | 「Implementers update this file only when the operator approves a change, and note the date」（MILESTONES.md:3） | ✅ | MILESTONES.md:112 註明 operator 2026-10-21 與引述「對，開始做」；stages 6/8/14/15 各標 `P1 item 38 (x)` |
| 2 | Planned-order Decision 第一點：「Generation is not connected until the whole retrieval stack … is done … LLM-based ranking or query rewriting stay out of scope until then」（MILESTONES.md:190） | ✅ | item 38 (b) 歸 stage 15、(c) 「after stages 6–14」、(3) LLM rewriting 不採用；MILESTONES.md:112、203、204 |
| 3 | M1 item 9「No removal of chunks because text hashes match」（MILESTONES.md:25）與 PROJECT_CONTEXT §一.7 | ✅ | item 38 (1) 拒絕跨文件去重、允許以 hash 做 embedding cache（不刪 chunk）；ROADMAP.md:66 同義 |
| 4 | PROJECT_CONTEXT §一.5「Canonical Evidence 與 Search Representation 必須分離」 | ✅ | item 38 (c)「search representation only, never evidence」、(d)「chunk text (canonical evidence) is unchanged」；ROADMAP.md:31、32 同義 |
| 5 | PROJECT_CONTEXT §一.9 每個 enhancement 都要 ablation | ✅ | item 38 開頭「each adopted only if its own ablation supports it」；stage 6/8/14 各寫 own ablation |
| 6 | item 38 內部交叉引用（M1 item 5、B1 items 3–4、item 16、item 35 (1)、item 36 step 7、item 37、stage 16/17、Planned-order Decision 2026-10-21） | ✅ | MILESTONES.md:21、171–172、87、109、110、111、204、191 皆存在且語意相符 |
| 7 | ROADMAP 非 spec、「現行順序以 MILESTONES.md Planned order 為準」（ROADMAP.md:3） | ✅ | ROADMAP row 3 的「第 9 步」指 ROADMAP 自身 row 9（dense），對應 MILESTONES stage 8；兩套編號各自一致 |
| 8 | 本次為 doc-only，不得提前實作 item 38 | ✅ | `git diff 29a4a79 cffdf9f --name-only` 只有兩份 docs；`grep -rli "gemini\|embedding\|semantic_cache\|parent_section\|rrf" *.py` 無結果 |

發現
沒發現問題

獨立驗證
- `git diff 29a4a79 cffdf9f --name-only` → 只有 docs/MILESTONES.md、docs/RETRIEVAL_ROADMAP.md（+9/−7）；`git status --short | wc -l` → 0（工作樹未動）
- `env -u PYTHONPATH python3 -m py_compile *.py` → COMPILE_OK
- `env -u PYTHONPATH python3 -m pytest -q` → 58 passed in 24.86s
- 不變量：`git diff 29a4a79 cffdf9f -- '*.py' '*.json' '*.jsonl' corpus.json | wc -l` → 0（程式與資料未改）
- 測試未涵蓋的探查 1：item 38 (d) 的「document title」來源 → `grep -n '"title"' corpus.json` 每個 revision 都有 `title`（非偽造 metadata）
- 測試未涵蓋的探查 2：item 38 引用「B1 items 3–4 add `#product:` concept tokens」→ MILESTONES.md:171–172 確有此機制與 `doc_product` 開關
- 測試未涵蓋的探查 3：item 38 末句「Indexing steps cited in P1 items 31, 36 and 38」→ MILESTONES.md:105（step 5）、110（step 3/4/7）確有引用
- 測試未涵蓋的探查 4：ingest.py:261 的 `prefix()` 是既有的 heading 前綴（chunk 文字組裝），與 item 38 (d) 搜尋層前綴無關，且本次 diff 未動 ingest.py

範圍檢查：無越界（doc-only；無程式、無索引、無 eval 結果變動；無提前實作 embedding／parent-child／citation check）

需操作員決定：
- item 38 (a)（parent/child chunk 列為 step 5 候選）與 PROJECT_CONTEXT §三「除非後續發現 correctness defect，不要重新設計 chunking」「不要第一反應就亂改 chunking」有張力：是否確認 step 5 可以用 ablation 為由重新設計切塊，或限定只在有 correctness defect 時才做？
- item 38 (c) contextual summaries 的歸屬階段：MILESTONES.md:203 把它寫在 stage 14 句尾（「after stages 6–14」），RETRIEVAL_ROADMAP.md:32 把它放在 row 10 生成端。實質順序一致（檢索全部完成後），但「該階段開始時寫進 MILESTONES」的 spec 會寫在 stage 14 還是 stage 15 未定。
- item 38 (d) 前綴同時進 embedding 與 BM25 表示，但「ablated at the dense stage (stage 8)」與「done together with B4 … (stage 6)」並列：BM25 側的前綴是在 stage 6 還是 stage 8 做 ablation？stage 6 文字（MILESTONES.md:197）把前綴稱為「stage 8 search-layer prefix」，暗示全部在 stage 8；若是，item 38 (d) 的「done together with … (stage 6)」只是「兩者都做」而非同階段，建議明確。

未檢查：操作員引述（「對，開始做」「只加在搜尋層」「前綴＋B4 過濾都做」）來自聊天，無法從 repository 驗證；Gemini 原始規格文件未在 repo 中，無法核對「Gemini's spec has no evaluation / ablation gate …」等比較陳述；未重跑 `ingest.py`（本次無程式或資料變動）。

## 處理

- 操作員決定（2026-10-21）：
  - 38 (a) 父子 chunk 與 PROJECT_CONTEXT §三：「ablation 證明更好就可改」；PROJECT_CONTEXT §三加例外註記。
  - 38 (c) 情境摘要：「獨立成一個階段」；Planned order 新增 14b（檢索之後、生成之前），ROADMAP 生成列改為指向 14b。
  - 38 (d) 前綴：「BM25 在第 6 階段、dense 在第 8 階段」；stage 6／8 與 ROADMAP 第 3、9 列同步。
