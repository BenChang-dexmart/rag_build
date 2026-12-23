Brief format: /data/Dexmart/rag/docs/CODEX_BRIEF.md
先讀 C:/data/Dexmart/rag/docs/briefs/2026-12-23/common-win.md（CONSTRAINTS 的一部分）。

# GOAL
錯字型號的處理縮小成不會誤認、也不會弄丟客人問題的版本。上一版（分支 sys-acc ae316fb）多次審查退回，PM 決定縮小功能而不是再補規則。

# FILES
工作樹 C:/data/tmp/dx/sys1/acc，分支 sys-acc，起點 ae316fb。主要改 `asked.py`（`spelling`、`_slipped`、`_meant_by`、`_AROUND`、`chosen`、`read_reply`、`_SIGNS`、`_other_item`）、`demo/server.py`（`_reply_to_offer`、`resolve_followup_question`、`followup_handoff`），以及 `test_typo.py`、`test_letter_case.py`；`desk.py` 只在必要時。
重現腳本：C:/data/tmp/dx/sys1/tmp-pm23/repro.py（在工作樹根目錄執行，唯讀）。目前結果：反問後改問別的，463 題有 53 題的新問題不見、5 題被再問一次；「步科，型號 DVE，過壓報警幾伏」被自動更正成 DEV。

PM 決定：
1. 自動更正只留「看起來一樣」的字：0/O、1/l/I（含整串型號碼，如 0MS1C-NO10RE）。字母對調、重複字母、少字、多字一律反問「您是指 DEV 嗎？」。「旁邊有沒有別的字」的判斷（`_AROUND` 那條鄰字規則）因此不需要，刪掉。
2. 反問後的回覆只分四種，由上而下：
   a. 整句只由「所給名稱、同意詞、否定詞、客套詞、標點」組成 → 回答反問。選了名稱或同意：用該名稱接回原問題。否定且沒給名稱：拿掉那個字、照原問題問（沿用現行做法）。不清楚：再問一次，第二次後不再問（沿用）。
   b. 去掉 a 的那些詞之後還有內容，而且內容是問句或點到一個項目（有疑問詞、問號，或是「型號＋項目」）→ 這是新問題，原樣單獨問，不接原問題。型號在客人這句裡沒寫、但句首有明確同意時，才把所同意的型號補上。
   c. 有內容但不是問句（例「對，24V 的」「DEV，不用 STO」）→ 選定名稱後，內容當作條件接在原問題旁。
   d. 其他 → 再問一次。
   `_SIGNS` 那張表縮到這四種判斷需要的大小；用不到的部分刪除。
3. 單 10 的 B（內文錯字附加搜尋詞）與單 16（大小寫）的行為不變。

# ACCEPTANCE
1. 先寫會失敗的測試：(a) 反問 DEV 後說「EV 保固幾年？」「What is the warranty of the EV?」「DEV 過壓報警幾伏？」「OMS2 可以用 48V 嗎？」都原樣單獨問；(b)「步科，型號 DVE，…」「Kinco, model DVE, …」得到反問；「0MS2」「LCl」仍自動更正並說明。
2. `repro.py`：LOST 0、again 0（463 題），(b) 清單沒有任何對調字被 FIX。
3. `C:/data/tmp/dx/sys1/tmp-typo/pairs.jsonl`：60 題正確型號在自動更正或反問選項裡的比例照報，認錯型號 0；40 題反例觸發 0。
4. `test_typo.py`、`test_letter_case.py`、`test_asked.py`、`test_desk.py`、`test_phrasing.py`、`test_flow.py`、`demo/test_demo.py` 與改前（ae316fb）比沒有新增失敗。因 PM 決定 1 而改期望值的測試逐條列出，不可刪掉其他期望。
5. `asked.py` 行數比 ae316fb 少。
達不到就照實回報並分類，不可放寬。

# CONSTRAINTS
common-win.md 全部。不針對 repro.py 或 pairs.jsonl 的字句寫特例；規則要說得出通則。

# DELIVER
改動留在工作樹不 commit。寫 `docs/briefs/2026-12-23/typo-result.md`（工作樹內）：四種判斷的定義、各驗收指令與數字、改過的期望值、還會判錯的例子。最後回覆繁中 200 字內。
