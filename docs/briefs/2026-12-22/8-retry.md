Brief format: /data/Dexmart/rag/docs/CODEX_BRIEF.md
先讀同資料夾 common.md（CONSTRAINTS 的一部分）與 redesign.md 的 A1。

依據：操作員 2026-12-22「請你重新設計系統」「首先希望正確率提上去」（取代 common.md 的「不改回答提示詞」，只限本單；核對規則與門檻仍不改）。

GOAL: 模型讀對了、只是引文或句子格式沒過核對時，給它一次改正機會，不再直接刪成拒答；而且絕不因此放出錯的值。

FILES: worktree `/data/tmp/dx/sys1/acc`，分支 sys-acc，起點 a895b40。主要是 `demo/server.py` 的 `_ask_fact`（有產品的那條路；S1 沒寫型號那條這次不動）、`mvp4.py` 的 `answer()`、`mvp4_prompts/` 新提示詞一份、測試。紀錄：`/data/gate5-sealed/run/out/g5_facts/matrix.jsonl`（G5 已轉開發題，本單授權讀 G5 的 facts.jsonl 與 run/；其他 `*-sealed` 仍不得讀）、`/data/Dexmart/rag/gpu_job/{e2e-int4,value*,fix-round}/`。

ACCEPTANCE（先寫會失敗的測試）:
1. 有句子被 `check` 刪掉時，多一次模型呼叫：只給原問題、被刪的句子、每句的原因、該段原文；輸出沿用同一 schema。可以換引文、刪掉多餘的字、拆成兩句。沒有被刪的句子不送、不改；第一次全過的題，模型呼叫次數與請求內容逐位元組不變。
2. 改正後的句子要過兩關才放：(a) 同一個 `check`，一字不改；(b) 程式確認沒有新的值：句子裡每個數字、十六進位、參數編號、型號都要在被刪的那句原文裡出現過（只能少、不能多），而且否定詞、條件詞（只有／除非／不／not／only／if 之類）不得消失或新增。不過就照舊刪。最多一次，沒有迴圈。
3. 呼叫失敗、逾時、格式不對：結果與現在完全相同。時間計入該題的 `llm_s`，並受現有預算限制。紀錄保留兩次的原始輸出與放出／刪除原因，deploy 不外洩。
4. 離線模擬：用存檔找出所有有句子被刪的題（G5 與開發題），列出每題會送出的請求與大小。為每題寫「理想改正」與「惡意改正」（偷換值、去掉否定、改條件、把別列的值併進來）各至少一種，確認前者放行、後者全部擋下。必含 038、167、202、208、222、021、022、127、172、217、389、dc-022、dsc-009、g4d-019。202 若原文換行造成無論如何過不了，照實寫，不改 `check`。
5. 開關 `DEXRAG_RETRY`（預設關）；關閉時全部行為不變。`deploy/config.py` 只加設定鍵。
6. 準備 GPU 重放腳本：讀存檔證據、只重放有句子被刪的題，印出每題前後回覆；沿用現有 `gpu_value.sh` 類的開機、自動關機寫法，只做 dry-run。
7. 相關測試前後失敗清單比對，新增 0。

CONSTRAINTS: common.md 全部（上面取代的除外）。改動越小越好。
DELIVER: 1–3 個 commit；worktree 的 `docs/briefs/2026-12-22/retry-result.md`。最後回覆繁中 200 字內。
