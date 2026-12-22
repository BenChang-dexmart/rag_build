Brief format: /data/Dexmart/rag/docs/CODEX_BRIEF.md
先讀同資料夾 common.md（CONSTRAINTS 與環境事實全部適用）。工作樹 /data/tmp/dx/sys1/page（分支 sys-page，a895b40）。

# GOAL
操作員 2026-12-22：打錯字時「給出連線錯誤」。客人送出問題後，畫面要說實際發生的事，問題不能不見，恢復後能接著問。

已查到的事實
- demo/static/index.html 約 1130 行：submitQuestion 的 catch 把 AbortError 以外的例外都寫成「連線錯誤／連線中斷」，範圍包含 showReply，所以畫面自己出錯也會這樣顯示。約 1296 行開啟舊對話也一樣。
- 送出時輸入框就清空，失敗後問題只留在畫面上，沒有重試。
- 12-21 展示時主機停機，筆電端通道在 14:26–14:46、16:08–17:01、17:34、17:56–18:04 重啟約 700 次（/data/tmp/dx/sys1/tmp-pm/tunnel.log）；這些時段問什麼都會失敗。
- /data/Dexmart/rag/gpu_job/sys1/demo/records-20261221-175606/var/lib/dexmart-rag/logs/req-2026-12-21.jsonl 有 206 筆 demo 帳號的真實回覆（紀錄格式與 API 回應格式不同，要先轉換）。

# FILES
demo/static/index.html、相關測試；服務端只有在必要時才改 deploy/app.py，並先說明理由。

做法
1. 先查證：把 206 筆真實回覆、空的 {}、各種服務端錯誤（error_llm、error_timeout、error_internal、rejected_busy、非 JSON 的 502）用假回應在頁面上渲染，列出哪些會丟例外而被誤報為連線錯誤。有就修根因。
2. 分開三種情況：連不到服務、服務回報錯誤、頁面顯示失敗。用語給客人看：說發生什麼、可以怎麼做；不放技術詞與測試資訊。
3. 失敗時把問題放回輸入框（客人已打新字就不要蓋掉），並給「重試」。重試前先看該對話是否已有這題的答案，有就直接顯示，避免重問。
4. 連不到服務時顯示「服務暫時無法使用」，每隔幾秒自動查一次既有的健康或 session 端點，恢復後提示可以再問。不自動重送問題。
5. 長時間等待不能被當成連線中斷：查頁面、代理與服務端的逾時設定，90 秒的回答要能正常顯示。

# ACCEPTANCE
1. 自動化頁面測試（用本機已有的瀏覽器工具；先查有什麼，不要從網路安裝）涵蓋第 1–5 項，每項先看它在舊版失敗。
2. 206 筆真實回覆全部能渲染，誤報 0。
3. 現有頁面與 deploy 測試與修改前比沒有新增失敗。
4. 截圖：三種錯誤與恢復，電腦與手機寬度。

# CONSTRAINTS
common.md 全部。不新增套件、不改回答內容、不碰 asked.py。記憶體有限：瀏覽器只開一個，用完關閉。

# DELIVER
commit、docs/briefs/2026-12-22/page-result.md（在工作樹裡）；回覆繁中 200 字內。
