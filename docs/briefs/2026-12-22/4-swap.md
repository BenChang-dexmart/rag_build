Brief format: /data/Dexmart/rag/docs/CODEX_BRIEF.md
先讀同資料夾 common.md（CONSTRAINTS 的一部分）。

GOAL: 工程部交回正確版手冊的那天，照一份步驟做就能換版：新版 PDF → 比對差異 → 更新語料 → 重建索引 → 重跑驗證 → 列出要改的答案鍵；能用程式做的寫成程式，並用現有手冊實際演練、量時間。

FILES: worktree `/data/tmp/dx/sys1/swap`，分支 sys-swap，起點 a895b40，`index`、`index_mvp3` 是實體副本可重建。先讀上次換版：`corpus_v3/UPDATE-2026-11-22.md`、`docs/briefs/2026-11-22/corpus_update.md` 與 `manual_update_diff.md`、`docs/MILESTONES.md` 的 Corpus-Update-1、`corpus_v3/README.md`、`corpus_v3/{gen_gates,build,verify,figcheck,check_manual_fixes}.py`、`mvp_index.py`、`lookup_v3.py`、`spec_v3.py`、`hr.py`、`build_hr.py`。勘誤表 v3 的產生程式與資料在主目錄 `docs/engineering-confirm-v5/`（唯讀）。新檔建議放 `corpus_v3/swap/` 或單一 `corpus_v3/swap.py`；步驟文件 `docs/MANUAL-SWAP.md`。

ACCEPTANCE:
1. 盤點所有會因換手冊而失效的東西，寫進步驟文件：頁碼、chunk id、sha、行號引用、人工修正註記、waiver、`hr_registry.json`／`hr_list.json`、`short_refs.json`、`confirmed_facts.json`、`errata.json`、`page_conflicts` 類清單、`product_registry.json`、`CHUNKS_SHA` 之類寫死的指紋、測試裡寫死的值、題庫答案鍵、向量與重排快取。用 grep 找，不要只列這裡的。每項註明由程式檢查還是人判讀。封存題只寫「由 sealed-judge 處理」，不讀。
2. 程式（一個入口、分步子指令，可重跑、每步先檢查前置條件）：
   a. diff：新舊 PDF 逐頁比對（文字層與頁面影像），列出改變、搬頁、沒變的頁；對照勘誤表 v3 的每一項，標「已照改／改成別的值／沒改」。
   b. impact：由改變的頁與新舊 chunks 列出受影響的語料行、修正註記、高風險登記、測試固定值、開發題答案鍵（題號、手冊、頁、原因）。
   c. rebuild：重建語料、查表、規格、高風險附表、索引，並列出新舊 chunk 的新增、刪除、改變。
   d. verify：跑既有驗證（verify、figcheck、check_manual_fixes、測試執行器、CPU 重放）並彙總成一頁結果。全套測試執行器由另一位在 `/data/tmp/dx/sys1/tests` 寫（`run_tests.py --compare`），你只留呼叫點。
   能直接呼叫既有腳本就呼叫，不重寫。
3. 演練一（不變）：用現有手冊與現有語料在此 worktree 從頭重建，chunks.jsonl 必須是 `3c1f3c6e4ac6…`、lookup_v3.jsonl `30bfa88fed91…`。不同就先查出原因並回報，不要湊。
4. 演練二（真的換一本）：用舊版資料夾裡 11-22 有改版的一本小型手冊（建議 bvp-ss-zh 或 lc1-ss）當「舊版」，現行版當「新版」，走完整流程；結果要與現行語料該本內容一致，差異逐項說明。另做一個負向測試：故意改掉一個值，流程要抓得到。
5. 每一步量實際耗時，分「機器時間」與「人／agent 判讀時間」。演練中跳過或縮短的步驟（向量編碼、重排快取要 GPU；清理與看圖判讀）明寫未演練，並依 11-22／11-23 的紀錄給估計與依據。給出「1 本小改、1 本重排頁碼、28 本全換」三種情況的估計。
6. 演練在隔離副本做；worktree 裡的 `corpus_v3` 正式內容最後 `git diff` 為空。
7. 新程式有測試（至少：diff 認得搬頁、勘誤對照三種狀態、impact 不漏掉引用改變頁的答案鍵）。

CONSTRAINTS: common.md 全部。勘誤表 v3 的「AI判讀」值在工程部回覆前不進語料。
DELIVER: commit；`docs/MANUAL-SWAP.md`（給操作員與未來的 Claude 照做，步驟一條一個指令，注明哪步要人判讀、哪步要 GPU）；`docs/briefs/2026-12-22/swap-rehearsal.md`（耗時表、演練結果、未演練）。最後回覆繁中 250 字內。
