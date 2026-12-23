Brief format: docs/CODEX_BRIEF.md。先讀 C:/data/Dexmart/rag/docs/briefs/2026-12-23/common-win.md 與 1-typo.md。
# GOAL
反問「您是指 DEV 嗎？」之後，只是在選型號的回覆要接回原問題；真正的新問題仍原樣單獨問。
# FILES
工作樹 C:/data/tmp/dx/sys1/acc，分支 sys-acc（e40ec62）。`asked.py` 的 `chosen`、`_QUESTION`、`_left_out`／`_without`、`spelling` 的輸入正規化；`desk.accepts`；`test_typo.py`。審查者的探針與輸出：C:/data/tmp/dx/sys1/tmp-review23-typo/（唯讀）。
# PM 決定（修訂 1-typo.md 第 2 條）
- 順序：先把型號名、同意詞、客套詞、標點，以及只用來提出一個名稱的說法（那、呢、吧、嗎、是、換成、改成、可能、會不會、maybe、could it be、how about、what about、is it…）去掉。沒剩內容 → 這是在選名稱（規則 a），有沒有問號都一樣。
- 有剩內容，而且是疑問詞或項目 → 規則 b 新問題。
- 同意詞加客套或語助詞（好喔、好啊、好的謝謝、OK 謝謝、sure、是滴）在有反問等待時算同意，不算道謝。
- 拿掉錯字時一併拿掉它前面的冠詞與介係詞殘留，英文句子不可殘缺。
- 全形英數（ＤＶＥ）與半形同樣處理。
# ACCEPTANCE
1. 先寫會失敗的測試：審查列出的每一類各兩句以上（中、英），含多輪「OMS1…／那 OSM2 呢／那 EV 呢？」。
2. 審查者探針重跑：原本判錯的必修題全對；原本對的不變。
3. `../tmp-pm23/repro.py`：LOST 0、again 0；`../tmp-pm23/dump.py C:/data/tmp/dx/sys1/acc` 只有 G5f-173、330、359 這 3 題（master 也有）；`../tmp-pm23/score.py` 認錯 0、反例 0。
4. test_typo、test_letter_case、test_asked、test_desk、test_phrasing、test_flow 全過。
# CONSTRAINTS
common-win.md。規則要是通則，不寫特定句子。
# DELIVER
commit；寫 docs/briefs/2026-12-23/typo-result.md（工作樹內：四種判斷的定義、驗收指令與數字、改過的期望值、仍會判錯的例子）。
