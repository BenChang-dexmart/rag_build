# 彩排與展示步驟（12-29 彩排、12-31 展示）

**草稿，2026-12-23。** 題目依 12-21 主機紀錄挑選，秒數也是那次的；錯字、寄信與四人同時還沒在真主機上展示過。12-24 主機驗證後，用新紀錄定稿：任何一題答錯或超過 30 秒就換掉。

## 開始前 30 分鐘

1. `aws sts get-caller-identity --profile isaac`；過期就 `aws sso login --profile isaac`。
2. 開主機（約 10 分鐘），`COMMIT` 用驗證過的那一版，結束時間最晚 21:30：
   ```bash
   cd /data/Dexmart/rag
   bash eval/sys1/demo_up.sh "$COMMIT" --until HH:MM --set DEXRAG_DESK=1 --set DEXRAG_HUMAN_MAIL=1
   ```
3. 開網頁 `http://127.0.0.1:8810/`，信件頁 `http://127.0.0.1:8812/`。帳號密碼在 `gpu_job/sys1/demo/login.txt`，不要投影出來。
4. 先問一次第 1 題暖機，再按「新對話」。
5. 另開一個視窗，備援頁先起好（見最後一節）。

## 展示順序（約 15 分鐘）

| # | 問什麼 | 要看到什麼 | 秒 |
|---|---|---|---|
| 1 | BVP 190A 那顆連續電流多少 | 95 Arms、峰值 190 A；點頁碼看手冊原頁 | 13 |
| 2 | bvp 橘色那顆燈一直閃是怎樣 | 有訊號但無法辨識，多半是速度或協定設定；小寫也查得到 | 13 |
| 3 | DEV 紅燈閃 7 下是什麼問題 | 錯誤碼 7 起動失敗，UVW 接線或 STO 參數 | 17 |
| 4 | sdo 回 abort 0602 0000 是啥意思 | 物件不存在 | 11 |
| 5 | DVE 過壓報警幾伏 | 先反問「您是指 DEV 嗎？」，按 DEV 後答 85 VDC | 待測 |
| 6 | 我買 OMS2E 是走 CAN 嗎 | 不是，E＝EtherCAT | <1 |
| 7 | LC1 直接接 60V 電池可以嗎 | 不行，上限 58 VDC | 13 |
| 8 | DEV 防水等級 IP 幾 | 手冊沒有，不猜 → 按「寄給真人處理」，填 Email、預覽、寄出 → 信件頁看到那封信 | 7＋操作 |
| 9 | 四個人各自登入同時問第 1、3、4、7 題 | 各自拿到自己的答案；會比單人慢 | 待測 |

要說清楚的事：信件頁是示範用的郵件伺服器，沒有真的寄出（寄件帳號等 IT）。

## 不要現場問

- AFS 的腳位表、EV 的 VH 接法：手冊整理有已知錯誤。
- 撥碼、接線類：系統會保守轉人工，不適合當亮點。
- 太慢的：Multi-Drive 的 JG 指令碼（107 秒）、09-22 預設值（60 秒）、沒講型號的「過壓報警是幾伏」（48 秒）。

## 出狀況時

- 網頁斷線：`bash eval/sys1/demo_up.sh --tunnel`。
- 主機不能用：改用筆電備援，畫面會標明是錄製的回覆。`RECORDS` 換成 12-24 的紀錄資料夾。
  ```bash
  export PYTHONUTF8=1 DEXRAG_MVP=3
  .venv/Scripts/python.exe eval/sys1/human_demo.py RECORDS     # 含寄信流程，8814，信件頁 8815
  .venv/Scripts/python.exe eval/sys1/fallback.py RECORDS       # 只播放回答，8813
  ```

## 結束後

`bash eval/sys1/demo_up.sh --down`，看到 `demo: the host is stopped` 才算關好。
