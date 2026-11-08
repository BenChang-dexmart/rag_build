# 2997be4 DEMO：11/8 rehearsal、11/9 開機

此流程由 claude_2／操作員執行。Codex 只完成本機開發與離線驗證，沒有操作 AWS 或 GPU 主機。服務為 qwen3.6-27b-int4、tier 40，`DEXRAG_TWIN=0`、`DEXRAG_ROUTE=rule`，一般走 fact，思考透過 API 的 `mode=think` 啟用 Graph-2。

## 11/8：先完成 rehearsal

新 pack 已在 `gpu_job/mvp3_job_demo_2997be4.tgz`；不要用舊的 `demo_up.sh`，它仍指向原來的 `mvp3_job.tgz`，可能重新安裝 c4ee2ec。 **11/9 更新：桌面「DEMO 開機」（`/data/Dexmart/rag/demo_up.sh`）已改指向 2997be4 pack，版本不符直接停止、不重裝，並檢查頁面 sha256。**

```bash
cd /data/Dexmart/rag-post
aws sso login --profile isaac
bash demo_switch.sh --dry-run
systemctl --user reset-failed dexmart-demo2997-start
systemd-run --user --unit=dexmart-demo2997-start --setenv=PATH="$PATH" /bin/bash /data/Dexmart/rag-post/demo_switch.sh 2026-11-08T21:30:00+08:00
```

開始後可關閉終端機。`demo_switch.sh` 用 literal AWS CLI 開機，先啟動獨立 watcher，等 instance-running 與 SSM Online，開 2222 tunnel，上傳，透過 nohup 執行 host parent。失敗會要求 EC2 stop。主機上的流程先檢查空間、驗 pack manifest，再保留 `~/rag_c4ee2ec`、切換新 pack、驗證 Fact-4 index，最後安裝並 enable 服務。

Fact-4 的 dense vectors 會依 document key 過濾後重用。該批次工作的 ColBERT 持久化資料是既有題目的 scores，沒有可供新問題使用的 document tensors；有有效 live cache 才直接重用，否則以固定 revision 的 DEMO encoder 建立一次 live cache，並逐 document 檢查與 Fact-4 dense 的 cosine ≥ 0.99。過程不重跑批次 embedding，不複製封存題 query vectors／scores。預留 8 GiB cache 空間，不複製 venv。

觀察進度：

```bash
journalctl --user -u dexmart-demo2997-start -n 50 --no-pager
systemctl --user status dexmart-demo2997-watch
ssh -p 2222 -i ~/.ssh/isaac_gpu ubuntu@127.0.0.1 'tail -30 /home/ubuntu/demo_2997be4/job.log'
```

主機依序跑一般 10 題、思考 8 題、clarify 兩輪，總共 20 個 `/ask`，記錄完整 status／reply／claims／timings。頁面等待最多 15 分鐘；每個 request 最多 180 秒且受總 deadline 限制；任何 error 都結束並關機。保留 140 秒收尾，DONE 後 `shutdown -h +2`；另外有獨立 systemd deadline timer。這次採最低要求的 `is-enabled` 驗證，沒有 reboot test，也沒有 206 live check。這不等於已證明開機後頁面可用，11/9 仍須檢查。

Watcher 每 15 秒查 DONE；DONE 後限時 60 秒取回結果，接著 stop-instances、wait stopped，成功確認 stopped 才寫 WATCH_DONE。連續 20 分鐘 SSH 失敗或到 deadline 前 60 秒會直接要求停止；取回失敗也會停止。`WATCH_DONE` 只代表已確認關機，還需檢查 `fetch_status=complete` 和 `exit_status=0`；無法確認停止則寫 WATCH_FAILED。

結果與比較：

```bash
cat gpu_job/demo_2997be4/WATCH_DONE
cat gpu_job/demo_2997be4/DONE
cat gpu_job/demo_2997be4/disk.txt
cat gpu_job/demo_2997be4/index_proof.json
cat gpu_job/demo_2997be4/service-enabled.txt
cat gpu_job/demo_2997be4/service-environment.txt
python3 demo_switch.py compare gpu_job/demo_2997be4/answers.jsonl
```

比較表列出相對 rehearsal expected 與 11/6 的 status、key value、citation、秒數。這是詞彙 smoke check，PM 仍須核對單位／條件、思考建議是否正確，並依原 rehearsal 文件挑最快且正確的思考題。不要把 F3 97.0% 當成這次 live rehearsal 的結果。保留既有結果；重跑前先歸檔結果、host upload/result 目錄與 rollback 狀態，不可直接覆寫。

## 11/9：開機、tunnel、頁面

建議會議前至少 40 分鐘開始。先確認 11/8 的 DONE exit_status=0、WATCH_DONE stopped_confirmed=1，並完成 PM 的答案核對。以 literal 指令執行：

```bash
aws sso login --profile isaac
/home/ben/.local/bin/aws --profile isaac --region ap-northeast-1 ec2 start-instances --instance-ids i-0c69a8517c63b94f1
/home/ben/.local/bin/aws --profile isaac --region ap-northeast-1 ec2 wait instance-running --instance-ids i-0c69a8517c63b94f1
/home/ben/.local/bin/aws --profile isaac --region ap-northeast-1 ssm describe-instance-information --filters Key=InstanceIds,Values=i-0c69a8517c63b94f1 --query 'InstanceInformationList[0].PingStatus' --output text
```

SSM 尚未顯示 Online 就稍等並重查；如 instance 正在 stopping，先用 literal `ec2 wait instance-stopped` 再 start。確認 Online 後啟動 2222 tunnel（若已 active 可略過）：

```bash
systemctl --user reset-failed dexmart-ssh22
systemd-run --user --unit=dexmart-ssh22 --setenv=PATH="$PATH" /home/ben/.local/bin/aws --profile isaac --region ap-northeast-1 ssm start-session --target i-0c69a8517c63b94f1 --document-name AWS-StartPortForwardingSession --parameters 'portNumber=22,localPortNumber=2222'
ssh -p 2222 -i ~/.ssh/isaac_gpu ubuntu@127.0.0.1 'cat ~/rag/.demo_pack; systemctl is-enabled dexmart-demo; systemctl is-active dexmart-demo; systemctl show dexmart-demo -p Environment'
```

`.demo_pack` 應等於本機新 pack 的 sha256，接 `qwen3.6-27b-int4 40`；Environment 應有 `DEXRAG_TWIN=0`。enable 已由切換安裝完成，開機應自動啟動；若顯示 failed／inactive，先保留 `journalctl -u dexmart-demo` 診斷，再 reset/start：

```bash
ssh -p 2222 -i ~/.ssh/isaac_gpu ubuntu@127.0.0.1 'sudo systemctl reset-failed dexmart-demo; sudo systemctl start dexmart-demo'
systemctl --user reset-failed dexmart-web
systemd-run --user --unit=dexmart-web /usr/bin/ssh -N -p 2222 -i /home/ben/.ssh/isaac_gpu -o BatchMode=yes -o ExitOnForwardFailure=yes -o ServerAliveInterval=15 -o ServerAliveCountMax=3 -L 8800:127.0.0.1:8800 ubuntu@127.0.0.1
```

等模型載入後開 **http://localhost:8800**。確認頁面與 `/questions` 可用，先跑 10 題暖機；一般應 9 answer＋1 clarify，思考使用 rehearsal 核對過的題目。11/8 的 transient shutdown timer 不會在關機後的 11/9 開機保留；既有 AWS 22:00 自動停機仍在。

會後用 literal 指令關機並確認：

```bash
systemctl --user stop dexmart-web dexmart-ssh22
/home/ben/.local/bin/aws --profile isaac --region ap-northeast-1 ec2 stop-instances --instance-ids i-0c69a8517c63b94f1
/home/ben/.local/bin/aws --profile isaac --region ap-northeast-1 ec2 wait instance-stopped --instance-ids i-0c69a8517c63b94f1
```

## Rollback：恢復 c4ee2ec 並重新安裝服務

主機已開、2222 tunnel 已通時，**一個本機指令**：

```bash
ssh -p 2222 -i ~/.ssh/isaac_gpu ubuntu@127.0.0.1 'bash /home/ubuntu/demo_2997be4_upload/demo_switch_host.sh --rollback'
```

會停止服務、將新目錄保留成 `~/rag_2997be4_rollback`、把 `~/rag_c4ee2ec` 放回 `~/rag`，移除本次 service override，執行舊版 `demo/install.sh` 後 reset/start。不要刪除 `rag_2997be4_rollback`：它保留新安裝的 venv symlink；還原後原 venv 路徑正常。只適用於 switch 已移動舊目錄之後；若在解壓前失敗，舊 `~/rag` 本來就未改動。rollback 不取消 rehearsal 正在執行的關機 timer；應在 rehearsal 已結束後執行。此操作不是關機流程，使用完仍須 stop/wait。

本機 `gpu_job/mvp3_job_demo_c4ee2ec.tgz` 保持原樣（sha256 `ae2582fa5ed808f0f0fff44351e2b58d6835c18cf012788aa6e9030b40fa30e3`）。

## 11/8 晚：新版頁面已上主機（commit c2362fb）

- 只換了主機 `~/rag/demo/static/index.html`（server 每次請求重讀，不需重啟）；問答程式仍是 2997be4。
- sha256 `ffc431136732e47156b5046998fc0bb1db72ca57192499bcd2b8b4bf021b12b0`；舊頁面保留在同目錄 `index.html.2997be4`（sha256 `9a89a662…`）。
- 11/9 檢查：`curl -s http://127.0.0.1:8800/ | sha256sum` 應等於上面的值。
- 頁面退回（主機開著、2222 通道已通，一個指令）：
  `ssh -p 2222 -i ~/.ssh/isaac_gpu ubuntu@127.0.0.1 'cp -p ~/rag/demo/static/index.html.2997be4 ~/rag/demo/static/index.html'`
- 模式切換會記在瀏覽器（localStorage）；展示前確認輸入框下方是「一般」。思考題約 80 秒。

## 11/8 21:20 更新：頁面 commit 20d2724

- 主機頁面 sha256 `642d0ba0adc8929e…`（等待計時、依據摺疊）；範例題 `demo/questions.json` 重排（舊檔 `questions.json.2997be4`）。
- 退回上一版新頁面：`cp -p ~/rag/demo/static/index.html.c2362fb ~/rag/demo/static/index.html`；退回原頁面仍用 `index.html.2997be4`。
- 展示講稿：`docs/demo/2026-11-09-DEMO-SCRIPT.md`。
