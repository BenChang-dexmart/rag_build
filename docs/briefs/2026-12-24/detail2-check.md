# 反問細節單獨上 master：只查「搬」有沒有搬壞（claude_2 2026-12-24 17:25）

先問系列（`sys-askseries`）第三次因同一類不過，不合併。反問細節與錯字反問（`sys-detail`，`711ae8b`）審查 PASS，但疊在先問系列上面，所以 claude_2 用 cherry-pick 搬到 master：worktree `C:/data/tmp/dx/sys1/detail2`，分支 `sys-detail2`。內容本身審過，**只查搬動**：

1. `DEXRAG_DETAIL` 不設：回覆、模型請求、版面和 master 完全相同（master 的副本用 `C:/data/tmp/dx/sys1/suite`，先看它的 HEAD 產品程式是不是與 master 相同）。
2. `DEXRAG_DETAIL=1`：和審過的 `C:/data/tmp/dx/sys1/detail`（設 `DEXRAG_S1ASK=0`）比，差別只能來自 master 後來的錯字規則（`asked.py`）。每一種差別都要說得出原因。
3. master 今天的錯字規則合進來之後，規格的兩個數字還成立：300 句正確句反問最多 1 句；規則沒認出、反問對的句數（標準至少 47，規則變強後會變少是正常的，報實際數字，不是阻擋）。
4. 產品程式裡沒有先問系列的殘留，也沒有用到不存在的函式。沒寫型號的題照 master 逐系列列出或問型號，不受影響。
5. 測試：`test_detail.py`、`test_flow.py`、`test_desk.py`、`test_ask_model.py`、`test_typo.py`、`test_asked.py`，和 master 比沒有新的失敗。

重用上一位審查者的腳本 `C:/data/tmp/dx/sys1/tmp-detail/review/`（`h.py` 的 `s1_ask` 假回覆要改成 master 的 `CLARIFY`；複製到 `review-2/` 再改，不要動原檔）。載入引擎或跑測試都經過共用的鎖 `C:/data/tmp/dx/sys1/pm/one.py`（用法見 `three-pms.md`）。不改產品檔。只有這次搬動造成、客人會碰到的問題才擋。

回報：verdict（PASS／FAIL）、擋下的問題（輸入、結果、原因）、其他、指令與最後一行。最晚 18:10 交。
