# 彩排與展示步驟（12-29 彩排、12-30 展示）

版本 `6f4875d`（`gpu_job/sys1/demo/host-commit`）。秒數後的（15）＝第 15 場，多題同時問；（13）＝第 13 場，舊一版 `963ec9e`。一個人問的秒數 UNKNOWN；第 14 場沒問這些題。

新的 Git Bash 視窗先跑 `cd /data/Dexmart/rag`。

## 開始前 75 分鐘

1. 在會議地點用現場網路跑 `aws sso login --profile isaac`，再 `aws sts get-caller-identity --profile isaac`（不保證長連線穩）。開好手機熱點當第二條線：12-27 Wi-Fi 斷過兩次。
2. 先把備援頁起好（見「出狀況時」），再開主機。
3. 開主機（約 10 分鐘）。`--until` 是主機自己關機的時間，設在預定結束後至少 1 小時，最晚 21:50、距現在不超過 6 小時。`HH:MM` 換成台灣時間：
   ```bash
   cd /data/Dexmart/rag
   COMMIT=$(cat gpu_job/sys1/demo/host-commit)
   bash eval/sys1/demo_up.sh "$COMMIT" --until HH:MM $(sed 's/^/--set /' docs/demo/show-switches.txt)
   ```
   - 印出 `demo: ready` 之前，不要換 Wi-Fi、不要闔上筆電、不要按 Ctrl-C。
   - `install: start` 之後安靜約 5 分鐘正常。等待中斷線，腳本會自己重開連線（假環境測過、審查過；主機上沒實測過【未驗】）。超過 8 分鐘還沒動靜，另開視窗跑 `bash eval/sys1/demo_up.sh --tunnel`；傳檔（畫面有百分比）時不要跑。
   - `AWS has no free host` 時它自己每 90 秒重試。開場前 15 分鐘還沒出現 `host pending`，就改用備援頁。
4. 開網頁 `http://127.0.0.1:8810/`，信件頁 `http://127.0.0.1:8812/`。帳號密碼在 `gpu_job/sys1/demo/login.txt`，不要投影。**一人一個帳號**：主講 `demo`，第 9 題另外三個視窗 `demo1`–`demo3`；`demo4`、`demo5` 備用；`demo6` 不要用。同一帳號連錯 5 次密碼鎖 15 分鐘。
5. 先問一次第 1 題暖機，按「新對話」。不想投影的舊對話刪掉。
6. 第 9 題四個人都在這台筆電上操作（別人的電腦打不開這個網址）。開四個視窗並登入：Chrome 一般 `demo`、Chrome 無痕 `demo1`、Edge 一般 `demo2`、Edge InPrivate `demo3`。瀏覽器縮放 100–125 %。

## 彩排一開始：展示題照順序各問一次（12-29）

用 `demo` 照下表問 1–8（含 1b；第 5 題打 `DVE` 再按 DEV；第 8 題寄信），再問 `DEV 過壓報警是幾伏`、`bvp 可以在幾度下用`、`OMS1 供電電壓範圍多少`。除了 1b，每題先按「新對話」。這份紀錄就是週四的備援；要在同一次開機內問完，最後用 `--down` 收（只有它會取回紀錄）。

## 展示順序（約 15 分鐘）

第 2、3、4、6 題第 15 場沒問（第 13 場答對），**彩排時確認**。

| # | 問什麼 | 要看到什麼 | 秒（場） |
|---|---|---|---|
| 1 | BVP 190A 那顆連續電流多少 | 95 Arms（190 是峰值，主講人補一句）；點頁碼看原文 | 14–21（15） |
| 1b | 接著打：那 DEV 呢 | 25 A（單路）。彩排時確認（第 15 場接在峰值後面，答 50 A） | 21–34（15） |
| 2 | bvp 橘色那顆燈一直閃是怎樣 | 有訊號但無法辨識，多半是速度或協定設定 | 17（13） |
| 3 | DEV 紅燈閃 7 下是什麼問題 | 錯誤碼 7 起動失敗，UVW 接線或 STO 參數 | 17（13） |
| 4 | sdo 回 abort 0602 0000 是啥意思 | 物件不存在 | 14（13） |
| 5 | DVE 過壓報警是幾伏 | 先反問「您是指 DEV 嗎？」，按 DEV 後答 85 VDC。反問這步彩排時確認；不打錯字，第 15 場答 85 VDC | 打對：21–29（15） |
| 6 | 我買 OMS2E 是走 CAN 嗎 | 不是，E＝EtherCAT（依公司確認） | <1（13） |
| 7 | LC1 直接接 60V 電池可以嗎 | 只列 20–58 VDC、過壓報警 58 VDC，**沒寫「不可以」**，主講人一定要補：不能接 | 22–28（15） |
| 8 | 先按「新對話」：DEV 防水等級 IP 幾 | 手冊沒有，不猜 → 按「寄給真人處理」，Email 填 `customer@example.com`、「預覽」、「確認寄出」→ 信件頁看到信。寄信這段新版彩排時確認 | 17–19（15）＋操作 |
| 9 | 四個視窗（各先按「新對話」）同時問第 1、3、4、7 題 | 各自拿到自己的答案；比單人慢。彩排時確認 | UNKNOWN |

要說清楚：信沒有真的寄出（示範郵件伺服器；寄件帳號等 IT）。

## 不要現場問

- AFS 的腳位表、EV 的 VH 接法：手冊整理有已知錯誤。
- 撥碼、接線（第 15 場兩個危險回答都在這類）、比大小、版本差異、十六進位錯誤碼拆解。
- 沒寫型號的題：很慢。第 15 場「最大連續電流多少安培」80 秒只反問型號，「工作溫度最高可以到幾度」117 秒列出各系列。
- 安全類假設題（「會不會漏電」）：會先跳出斷電提醒。
- 舊版有毛病、第 15 場沒重問【未驗】：沒指定手冊的 BVP 過壓報警、BVP PWR 燈所有閃法、LC1 CN3 完整腳位表、PJI57／78／106。

## 出狀況時

- 網頁斷線：`bash eval/sys1/demo_up.sh --tunnel`（開好之後斷線不會自己重開）。Wi-Fi 不通就換手機熱點再跑。失敗就先 `aws sso login --profile isaac`，再跑同一個指令。
- 要延長：`bash eval/sys1/demo_up.sh --extend HH:MM`，最晚在關機前 10 分鐘做，不能晚於 21:50。
- 主機自己關掉或「服務正在準備中」超過 2 分鐘：先換備援頁。重開要等約 5 分鐘再跑開機指令；`start-instances failed` 就再等 2 分鐘。
- 主機不能用：筆電備援（畫面標明是錄製的），兩個指令各開一個視窗。
  下面的 `records-20261224-075512` 是**舊版 `521b7f0`** 的紀錄。12-29 彩排後，把兩個指令裡的資料夾換成彩排那次 `--down` 印出的 `records-…`；比對通過前，舊資料夾只當緊急備援。
  視窗 A，含寄信流程，網頁 `http://127.0.0.1:8814/`，信件頁 `http://127.0.0.1:8815/`：
  ```bash
  cd /data/Dexmart/rag && export PYTHONUTF8=1 DEXRAG_MVP=3 && .venv/Scripts/python.exe eval/sys1/human_demo.py gpu_job/sys1/demo/records-20261224-075512
  ```
  視窗 B，只播放回答，網頁 `http://127.0.0.1:8813/`，不用登入：
  ```bash
  cd /data/Dexmart/rag && export PYTHONUTF8=1 DEXRAG_MVP=3 && .venv/Scripts/python.exe eval/sys1/fallback.py gpu_job/sys1/demo/records-20261224-075512 --list docs/demo/2026-12-29-show.txt
  ```
  - 1b 這種接續題不能播。
  - 第 5、8 題在 8814 演；8813 沒有型號按鈕，也不能寄信，第 5 題改問「DEV 過壓報警是幾伏」。第 9 題跳過。
  - 登入 8814 的帳號密碼在 `human_demo.py` 印出的 `login.txt`，和正式頁不同。
  - 可問的題目列在 `human_demo.py` 視窗（客人的問題，不要投影）；沒錄過的型號按鈕不要按。
  - 結束或換紀錄用 Ctrl-C，不要直接關視窗（會留下含密碼的暫存資料夾）；port in use 就是舊的還開著。

## 結束後

`bash eval/sys1/demo_up.sh --down`，看到 `demo: the host is stopped` 才算關好。失敗就先 `aws sso login --profile isaac`，再跑一次。記下它印的 `records in …` 資料夾；印 `RECORDS NOT FETCHED` 就沒有新備援，要回報。

**彩排後**：用新資料夾跑上面視窗 B，錄到的題全部點一遍，回答和出處要和彩排當下**全部一致**，12-30 才用這份（1b、按型號按鈕那步不能重播；問過多次的播最後一次；按鈕本來就不顯示）。
