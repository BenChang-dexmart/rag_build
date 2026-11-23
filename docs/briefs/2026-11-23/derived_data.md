# D：新版手冊的衍生資料（2026-11-23）

目標：讓客服系統改用工程部新版手冊回答。語料 corpus_v3 已重建（commit 8c83e81），這一步把從語料衍生出來的資料跟上。你是開發者（Opus），工作目錄 `/data/Dexmart/rag`。

先讀：`CLAUDE.md`、`docs/TASKS.md` 斷點「11-22 晚」那段的步驟 2（2a–2g）、`corpus_v3/UPDATE-2026-11-22.md`、`docs/manual-update-2026-11-22.md` 第 4 節（已改事實清單）、`docs/manual-fixes-2026-11-23.json`（依舊資料修正的清單，還沒定案）。

## 現況

- `corpus_v3/src/` 的工作區裡有一部分修正清單已經套用，但沒有 commit，修正處帶 `[原印 …]` 註記；`corpus_v3/verify.py` 也有一行未 commit 的改動。**這些都不要 commit、不要還原，也不要改。** 等操作員看完修正清單再處理。
- 修正清單牽涉的值（例如 M1 工作溫度、RAM 4003h、InhibitTime 單位）可能還會變動。凡是依賴這些值的衍生資料，先做到可以重建為止，最後一次建置等通知。

## 步驟（每步做完在 `docs/briefs/2026-11-23/derived_data.log.md` 記一行）

1. **註記剝除（產品程式）**：`[原印 …]` 註記不能被當成正文送進檢索、回答或引文核對。在 `retrieve.py`、`mvp4.py`，以及其他讀 `corpus_v3/src` 或 `<doc>.md` 建 chunk 或核對引文的地方，用現有處理 `[手冊不一致 …]` 這類註記的方式一併處理 `[原印 …]`。先找出現有的註記處理在哪裡、規則是什麼，照同樣的方式做，不要另外發明。
   - 補測試：一段帶 `[原印 0404h，依英文版修正]` 的文字，建 chunk 後正文不含這段註記。另外，引文核對拿正確值的引文去比，要能通過。
   - 改完跑相關的 pytest，並跑一次 `reviewer` agent，只給它改動的路徑和目標。
2. **產品資料**：根目錄的 `product_registry.json`、`terminology.json`、`short_refs.json`、`corpus.json` 補上 OMJ1E，格式比照 OMS1／OMS2，型號從 `corpus_v3/src/omj1e-ss.md` 抄。`corpus_v3/product_registry.json` 已經有 omj1e，兩邊要一致。
3. **選型規格 `eval/reason1/spec_parts/`**：
   - dev.jsonl：dev-ss 那幾筆改成新版的值，電源 24~70 VDC、工作溫度 0~40 ℃。引文要和新 src 那一頁逐字相符。dev-um 的 20~70 不要動，那份手冊沒有改版。
   - lc1.jsonl：工作溫度那一筆改成 0~40 ℃。
   - 新增 omj1e.jsonl：格式照 oms1 的檔，由你依 omj1e-ss.md 起草，每筆的引文都要在該頁找得到。
   - m1：工作溫度那一筆依賴修正清單第 27 列，先不改，在 log 裡記下來。
   - 跑 `DEXRAG_MVP=3 python3 spec_v3.py --build`，再跑 `--test`，看 `index/spec_v3.dropped.jsonl`，確認沒有該有卻被丟掉的紀錄。
4. **圖譜 `eval/graph1/parts/`**：找出引用到這 10 份改版文件、且頁碼或引文已經跑掉的那幾列，依新 src 改好。新增 omj1e 的實體列時，比照 oms1／oms2 的列。跑 `graph1.py --build` 和它的自我檢查。
5. **可以先建的（不依賴修正清單）**：`python3 lookup_v3.py --build` 加自我檢查；`cases.py` 的建置，如果它讀 chunks 就建；`index_mvp3/` 本機的 chunks 和 blocks，用 MILESTONES 或 mvp3_gpu.py 寫的本機建置指令。如果這些建置會讀到工作區裡還沒定案的修正，照樣建，但在 log 記下「含未定案修正」。最後還要重建一次。
6. **Complete-1**：`eval/complete1/trace.py` 重出 targets。
7. **本機測試**：各模組的 `--test` 或自我檢查、pytest（`test_verify_v3.py` 在 rag 根目錄）；開發題組（mvp3_dev、ai_dev、dev_g3/4/5）的 gold 引文都要在新 src 對應的頁上找得到，用現有的檢查腳本，例如 check_mvp_questions.py 或 lookup_v3 --eval。
8. **commit**：只 stage 你改的明確路徑，不含 `corpus_v3/src`、`corpus_v3/waivers`、`corpus_v3/verify.py`（這三個是修正清單的部分）。指令用 `git -c user.name=claude_2 -c user.email=claude_2@dexmart.com.tw commit`，訊息結尾加：

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
Claude-Session: https://claude.ai/code/session_012dYQRQrN1t6T4KfxsmrmnH

## 不做

- 不碰 GPU 或 AWS。
- 不開 `/data/*-sealed`。
- 不改 `docs/TASKS.md`、`docs/MILESTONES.md`、`docs/engineering-confirm-v2/`。
- 不改修正清單。

## 回報（繁體中文）

逐步說明做了什麼和結果數字：spec 紀錄數與丟棄數、graph 列數、lookup 紀錄數、測試結果、開發題引文檢查的通過數。另外交代：哪些建置含未定案的修正、等通知後要重建哪些、reviewer 的結論、commit hash。
