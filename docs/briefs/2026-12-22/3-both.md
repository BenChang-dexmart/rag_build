Brief format: /data/Dexmart/rag/docs/CODEX_BRIEF.md
先讀同資料夾 common.md（CONSTRAINTS 的一部分）。

GOAL: 手冊兩處印的值不同時，回答一定把另一處的值列出來，不再因為「回覆裡剛好有那個數字」而漏列。

FILES: worktree `/data/tmp/dx/sys1/both`，分支 sys-both，起點 ff4f793。複審意見：`mvp4.py:1239` 的 `both_given` 只看數字有沒有出現在回覆裡，會漏列另一本的值；決定是整段拿掉，重複列一次無害。只改 `mvp4.py`（`both_given` 函式、`conflict_notes` 內使用 `given` 的地方）與直接測它的測試。

ACCEPTANCE:
1. 先寫一個會失敗的測試：回覆含有另一值的數字但其實不是在講那個值時，現行程式漏列。改完通過。
2. `both_given` 與只為它存在的變數、參數（例如 `kept` 若再也用不到）都清掉，沒有殘留；`c5cf6b9`「no repeats」裡屬於同一通知內去重的部分保留。「請工程師確認」那句（ff4f793）仍在。
3. 先把 sys-next（a895b40）合併進 sys-both 再改（試合併無文字衝突）；合併是一個 commit，移除是另一個 commit。
4. CPU 重放：用此分支先前的重放方式（`docs/briefs/2026-12-21/both-values.md`、`/data/tmp/dx/sys1/both-replay`、`eval/replay`）比三個版本：sys-next a895b40、合併後未移除、移除後。列出每一題改變的文字，逐題對手冊 PDF 或 corpus 頁確認新增的值與頁碼正確。
5. 相關測試（`test_mvp4.py`、`test_desk.py`、`test_phrasing.py`、`test_oneseries.py`、`test_flow.py` 與你改到的）改動前後失敗清單逐項比對，新增 0。

CONSTRAINTS: common.md 全部。不改 22 處語料推得值（要重建索引，等手冊）。不做其他查表修正。
DELIVER: 兩個 commit；`docs/briefs/2026-12-22/both-result.md`（在該 worktree）列改變的題、驗證方式、測試比對。最後回覆繁中 200 字內。
