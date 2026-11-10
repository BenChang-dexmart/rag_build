# 11/9 主管 DEMO 講稿（一頁）

主機：問答 2997be4；頁面 commit 20d2724（sha256 `642d0ba0…`）。開機按桌面「DEMO 開機」（11/9 已改成只開新版、不會重裝；最後會顯示「頁面是新版」），關機按「DEMO 關機」。**不要按「DEMO 結束刪資料」**。手動步驟見 `docs/briefs/2026-11-08/demo_switch_RUNBOOK.md`。
建議會議前 40 分鐘開機。開 http://localhost:8800，先確認：模式選「一般」、範例問題 10 題都在、先點 1 題暖機。

## 1. 開場（30 秒）

- 「這是只看公司產品手冊回答的技術支援助理，資料與模型都在自己的主機上。」
- 「每一句答案都有手冊和頁碼，可以當場核對。手冊沒寫的，它會說查無，不會亂編。」

## 2. 一般模式：查規格（約 3 分鐘，每題 3–11 秒）

範例問題（輸入框上方）由上往下點：

1. BVP-F190CE 主電源能吃幾到幾伏？→ 指著「✓ 已核對 1 處引用」，點標號 [1]，右側出現手冊原文與頁碼。
2. EVDR 的 ALM 燈閃 5 次是在報什麼？
3. CANopen 要把歸原零點直接定在現在停的位置，該選 method 幾？
4. （英文）What's the encoder magnet diameter specified for the OMS2? →「英文問、英文答，引用英文手冊」。

## 3. 沒寫型號：反問（約 1 分鐘）

1. 點最後一題「這台主電源輸入範圍是幾伏？」→ 黃色「需要補充型號」。
2. 輸入框只打 `BVP` 送出 →「它會把型號接回原問題再查，不會猜」。

## 4. 思考模式：故障排除（每題約 35–50 秒，選 2–3 題）

切到「思考」。等待時畫面會顯示「已等待 N 秒」，可以趁空檔講：「這個模式會找手冊依據、工程原理，再給檢查建議。」
彩排挑定的題目（依速度與內容，複製貼上）：

- rd-026（33 秒）We issue a stop command to an EV drive, but the axis stops immediately instead of following the deceleration ramp. Which input setting could explain that?
- g3d-012（39 秒）DEV 驅動器的 STOP-MODE 數位輸入信號分別在 ON 與 OFF 狀態下，馬達接收到停止指令時的停止行為有何不同？
- rd-009（42 秒）M1C-N016RE 安裝後只給 CTRL+，主電源 B+ 尚未接，狀態顯示 WAIT/INHIBIT。是速度參數問題嗎？
- g3d-002（43 秒）設備重新送電時，DEV 驅動器立刻觸發保護且面板 ALM-LED 持續閃爍 14 次，馬達完全不轉，這是什麼原因導致的？
- rd-019（49 秒，建議最具體：CN4 腳位）Our M1 axis on a lab robot flashes three times after a feedback cable swap. Which connection should we verify first?

答案出來後：手冊依據先顯示 4 句，可點「顯示其餘 N 句」；點「來源」任一張卡片開右側面板。
要主動說：「工程建議目前多數還是通用提醒，這部分在開發中；我們的重點是每句都有出處、不亂答。」

## 5. 收尾（30 秒）

- 下一步：多輪診斷（記住型號與已排除條件）、內部上線版（登入、紀錄、回饋）、更多真實維修案例。
- 需要主管協助：真實故障處理紀錄、手冊矛盾給產品部確認、正式主機採購。

## 出狀況時

- 某題超過 2 分鐘沒回：按右上「新對話」，改用一般模式或換下一題。
- 頁面打不開：`curl -s http://127.0.0.1:8800/questions` 看服務；照 RUNBOOK 重啟 `dexmart-demo`。
- 新頁面有問題：RUNBOOK「頁面退回」一行指令換回 2997be4 原頁面（`index.html.2997be4`）；上一版新頁面是 `index.html.c2362fb`。
- 會後：照 RUNBOOK 關機並確認 stopped。
