# 真人接手（分支 sys-human）：暫停時的狀態，2026-12-22

操作員要求先處理系統問題，本工作暫停。之後依 `/data/Dexmart/rag/docs/briefs/2026-12-22/7-human-desk.md` 的「修訂 1」（寄到 Gmail）續做。

## 已完成
- 只讀完規格與現有程式，**沒有寫任何產品程式或測試**。分支內容等於起點 a895b40 加上本檔，所以也沒有舊設計（工作台、對話內來回、核可答案）的程式要移除。

## 還沒做
- 修訂 1 的 A 到 H、原本的第 2、5、6、9 條，全部未開始。
- 寄信方式（Gmail SMTP、Workspace SMTP relay、Gmail API）**還沒查官方文件**，沒有網址也沒有結論。
- 沒有寄出任何信，沒有開主機，沒有碰 AWS。

## 續做時的第一步
1. 查 Google 官方文件，選寄信方式，網址寫進本檔。
2. 列出事件名稱與欄位，再寫會失敗的測試。

## 讀程式得到的事實（續做時可直接用）
- `deploy/logstore.py` 的 `REDACTABLE` 沒有姓名與 Email 專用的欄位。已核准可遮蔽的有 `ticket_note`、`ticket_answer`、`user.display_name` 等；規格把這個檔列為只讀，所以客人的姓名與 Email 要放進既有的可遮蔽欄位，或請 PM 同意加欄位。
- 遮蔽以 `request_id` 找紀錄；案件事件要帶原問題的 `request_id`，`user` 寫提問人（`deploy/redact.py` 的 `request_ids_of`）。待寄資料夾不在紀錄檔內，`redact.py` 的 `other_stores_for` 要另外處理。
- `deploy/install/install.sh` 第 8 步的 nftables 規則只讓使用者 `dexrag` 連本機。寄信行程若用同一個使用者會被擋，要用另一個系統使用者，並加自己的服務檔。
- 開關要加在 `deploy/config.py` 的 `T48["env"]`；`eval/sys1/demo_host.py` 的 `--set` 只接受那裡列出的名稱。規格第 9 條寫 `DEXRAG_HUMAN`，修訂 1 寫 `DEXRAG_HUMAN_MAIL`，續做時以哪個為準要先確認。
- 本機備援可用的真實錄製回覆：`/data/Dexmart/rag/gpu_job/sys1/demo/records-20261221-175606/var/lib/dexmart-rag/logs/req-2026-12-21.jsonl`，有 `view` 欄的紀錄就是當時畫面。查不到的例子：「OMS1 重量多少」「DEV 防水等級 IP 幾」；高風險附表的例子：「DEV 我要設站號 3 跟 4 撥碼怎麼撥」。

## 測試基準（未改程式）
- 指令：`deploy/.venv/bin/python -m unittest`，跑 test_tickets、test_conversations、test_desk_service、test_t48、test_app、test_logstore、test_curate、test_pins、test_docgap、test_trial_ops，`DEXRAG_TEST_TMP` 設在 `/data/tmp/dx/sys1/tmp-human/t`。
- 結果：156 個測試，4 個失敗、131 個錯誤。**這不是可用的基準。**
- 原因（重跑 test_tickets、test_conversations、test_desk_service 確認）：`/data/tmp/.git` 存在，`check_state_root` 因此拒絕 `/data/tmp` 底下的測試狀態資料夾。換到同在 `/data/tmp` 下的另一個資料夾也一樣。其他檔案的失敗沒有逐一查。
- 另有一個已看到的原因：`engine_t48.py` 需要的 `gpu_job/mvp4_out/qwen3.6-27b.jsonl` 不在這個 worktree。
- `/data/tmp/.git` 不是本工作建立的，沒有動它。
