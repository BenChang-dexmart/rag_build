# 彩排與展示步驟（12-29 彩排、12-31 展示）

題目與秒數來自 12-24 第三場真主機紀錄（一個人問時；開機後第一題會慢一點）。版本 `521b7f0`，和 `gpu_job/sys1/demo/host-commit`、下面備援用的紀錄是同一場。

每開一個新的 Git Bash 視窗，先跑 `cd /data/Dexmart/rag`。

## 開始前 60 分鐘

1. 一律先跑 `aws sso login --profile isaac`，再用 `aws sts get-caller-identity --profile isaac` 確認，免得展示中途過期。
2. 開主機（約 10 分鐘）。`--until` 是主機自己關機的時間，設在預定結束後至少 1 小時，最晚 21:30。`HH:MM` 換成台灣時間，例如 14:00 開始、15:00 結束就寫 `16:00`：
   ```bash
   cd /data/Dexmart/rag
   COMMIT=$(cat gpu_job/sys1/demo/host-commit)   # 在主機驗證過的那一版
   bash eval/sys1/demo_up.sh "$COMMIT" --until HH:MM --set DEXRAG_DESK=1 --set DEXRAG_HUMAN_MAIL=1
   ```
   - 等它印出 `demo: ready` 之前，不要換 Wi-Fi、不要闔上筆電、不要按 Ctrl-C。
   - 印出 `install: start` 之後安靜約 5 分鐘是正常的。超過 8 分鐘才另開視窗跑 `bash eval/sys1/demo_up.sh --tunnel`，原視窗會自己接下去；傳檔（畫面有百分比）時不要跑。
   - 看到 `AWS has no free host` 不用按鍵，它每 90 秒自己重試。開場前 15 分鐘還沒出現 `host pending`，就改用備援頁。
3. 開網頁 `http://127.0.0.1:8810/`，信件頁 `http://127.0.0.1:8812/`。帳號密碼在 `gpu_job/sys1/demo/login.txt`，不要投影出來。**一人一個帳號**：主講用 `demo`，第 9 題另外三個視窗用 `demo1`–`demo3`；`demo4`、`demo5` 備用；`demo6` 驗收時用過，不要用。同一帳號連錯 5 次密碼會鎖 15 分鐘，已登入的人不受影響；被鎖的人改用備用帳號。
4. 先問一次第 1 題暖機，再按「新對話」。看一下左側的舊對話，不想投影的先刪掉。
5. 第 9 題的四個人都在這台筆電上操作（別人的電腦打不開這個網址）。先開好四個視窗並登入：Chrome 一般視窗用 `demo`（主講的），Chrome 無痕用 `demo1`，Edge 一般視窗用 `demo2`，Edge InPrivate 用 `demo3`。同一個瀏覽器的分頁共用登入，不能算兩個人。
   瀏覽器縮放用 100–125 %；150 % 時第 8 題的寄信按鈕要往下捲才看得到。
6. 另開一個終端機視窗，備援頁先起好（見「出狀況時」），登入備援頁不會登出正式頁。

## 展示順序（約 15 分鐘）

| # | 問什麼 | 要看到什麼 | 秒 |
|---|---|---|---|
| 1 | BVP 190A 那顆連續電流多少 | 95 Arms（型號裡的 190 是峰值，主講人補一句）；點頁碼看引用的手冊原文 | 7 |
| 2 | bvp 橘色那顆燈一直閃是怎樣 | 有訊號但無法辨識，多半是速度或協定設定；小寫也查得到 | 11 |
| 3 | DEV 紅燈閃 7 下是什麼問題 | 錯誤碼 7 起動失敗，UVW 接線或 STO 參數 | 10 |
| 4 | sdo 回 abort 0602 0000 是啥意思 | 物件不存在 | 7 |
| 5 | DVE 過壓報警是幾伏 | 先反問「您是指 DEV 嗎？」，按 DEV 後答 85 VDC。若多一行「另有內容未通過核對」：系統只列出和手冊核對過的內容 | <1，再 11 |
| 6 | 我買 OMS2E 是走 CAN 嗎 | 不是，E＝EtherCAT | <1 |
| 7 | LC1 直接接 60V 電池可以嗎 | 60 V 超過 20–58 VDC 的上限；畫面不一定寫出「不行」，主講人補一句：不能接 | 9 |
| 8 | 先按「新對話」，再問：DEV 防水等級 IP 幾 | 手冊沒有，不猜 → 按「寄給真人處理」，Email 填 `customer@example.com`（其他欄可不填）、按「預覽」、再按「確認寄出」→ 信件頁看到那封信 | 5＋操作 |
| 9 | 四個視窗（`demo`、`demo1`–`demo3`，各先按「新對話」）同時問第 1、3、4、7 題 | 各自拿到自己的答案；會比單人慢 | 9–19 |

要說清楚的事：信件頁是示範用的郵件伺服器，沒有真的寄出（寄件帳號等 IT）。

## 不要現場問

- AFS 的腳位表、EV 的 VH 接法：手冊整理有已知錯誤。
- 撥碼、接線類：系統會保守轉人工，不適合當亮點。
- 沒寫型號的「過壓報警是幾伏」「CANopen 鮑率用哪個參數」：各系列不同，也比較慢。
- BVP 過壓報警幾伏，沒說是哪一本手冊：規格書是 80 VDC，通訊手冊 05-10 預設是 8500（單位 0.01 V），回答可能只列一個。
- M1 的 05-10 預設值：有時只答 6300，沒寫單位 0.01 V（實際是 63 V）。
- BVP PWR 燈的所有閃法：會漏掉「慢速閃爍＝有 Alarm」。只問一種燈號（第 2 題）可以。
- LC1 CN3 完整腳位表：12-23 只列第 1–3 腳，少了第 4–6 腳。
- PJI57、PJI78、PJI106 這些模組名稱：會答「手冊裡沒有這個型號」。
- 安全類的假設題，例如「會不會漏電」「撞到人會停嗎」：會先跳出斷電提醒。
- 太慢的（12-24 第三場主機，四人同時）：Multi-Drive 的 JG 指令碼（140 秒）、09-22 預設值（134 秒）、Multi-Drive Lite 條件不符（106 秒）、沒講型號的「過壓報警是幾伏」（105 秒）、encoder 磁鐵的 air gap（78 秒）、沒講型號的最大連續電流（70 秒）。

## 出狀況時

- 網頁斷線：`bash eval/sys1/demo_up.sh --tunnel`。失敗就先 `aws sso login --profile isaac`，再跑同一個指令。
- 要延長：`bash eval/sys1/demo_up.sh --extend HH:MM`，最晚在關機前 10 分鐘做，不能晚於 21:50。
- 主機已經自己關掉：先換備援頁；約 5 分鐘後才能再跑開機指令，開機另要約 10 分鐘。看到 `start-instances failed` 就再等 2 分鐘重跑。
- 「服務正在準備中」超過 2 分鐘：先換備援頁。
- 主機不能用：改用筆電備援，畫面會標明是錄製的回覆。兩個指令各開一個 Git Bash 視窗。
  視窗 A，含寄信流程，網頁 `http://127.0.0.1:8814/`，信件頁 `http://127.0.0.1:8815/`：
  ```bash
  cd /data/Dexmart/rag && export PYTHONUTF8=1 DEXRAG_MVP=3 && .venv/Scripts/python.exe eval/sys1/human_demo.py gpu_job/sys1/demo/records-20261224-075512
  ```
  視窗 B，只播放回答，網頁 `http://127.0.0.1:8813/`，不用登入：
  ```bash
  cd /data/Dexmart/rag && export PYTHONUTF8=1 DEXRAG_MVP=3 && .venv/Scripts/python.exe eval/sys1/fallback.py gpu_job/sys1/demo/records-20261224-075512 --list docs/demo/2026-12-29-show.txt
  ```
  - 第 5、8 題在 8814 演；8813 沒有型號按鈕，也不能寄信，第 5 題改問「DEV 過壓報警是幾伏」。第 9 題跳過。
  - 登入 8814 的帳號密碼在 `human_demo.py` 印出的 `login.txt`，和正式頁不同。
  - 可以問的題目列在 `human_demo.py` 的視窗裡（是客人的問題，不要投影）；沒錄過的型號按鈕不要按，會顯示「這一題沒有錄製」。
  - 結束用 Ctrl-C，不要直接關視窗：直接關會留下含密碼的暫存資料夾。
  - 換一份紀錄前先用 Ctrl-C 結束舊的；`fallback.py` 說 port in use 就是舊的還開著。

## 結束後

`bash eval/sys1/demo_up.sh --down`，看到 `demo: the host is stopped` 才算關好。失敗就先 `aws sso login --profile isaac`，再跑一次。
