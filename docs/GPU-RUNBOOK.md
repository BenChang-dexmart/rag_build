# GPU 主機操作步驟（GPU-1 第一次開機：S1）

目的：測試能不能傳檔案、裝好環境、確認 GPU 算出來的數字和本機一致（anchors）。預計 30–45 分鐘，約 US$2–3。規格見 `docs/MILESTONES.md` GPU-1 item 6 和 item 10。

以下指令都由操作員在自己的終端機執行，一次貼一段，把輸出貼回給 claude_2。

## 0. 開機前（本機，不花錢）

1. 第一次使用時，建立一把專用的 SSH 金鑰：
   ```
   ssh-keygen -t ed25519 -N '' -C rag-gpu1 -f ~/.ssh/isaac_gpu && cat ~/.ssh/isaac_gpu.pub
   ```
   最後一行是公鑰，第 3 步會用到。
2. 打包工作檔：
   ```
   cd /data/Dexmart/rag && .venv/bin/python gpu.py --anchor-ref && ./gpu_pack.sh
   ```
   打包檔是 `gpu_job/s1_job.tgz`，大約 650 KB，裡面沒有封存題。每次開機前都要重跑這一步，確保上傳的是最新版程式。

## 1. 開機

由 claude_2 執行開機（`ec2 start-instances`）。開機後開始計費。

## 2. 進遠端 shell（終端機 A）

```
aws ssm start-session --target i-0c69a8517c63b94f1 --profile isaac --region ap-northeast-1
```

進去之後先切到 ubuntu 帳號，再查看 SSH 有沒有開，以及自動關機是怎麼設定的：
```
sudo -iu ubuntu
systemctl is-active ssh; nvidia-smi --query-gpu=name,memory.total --format=csv,noheader; df -h / | tail -1
crontab -l 2>/dev/null; sudo ls /etc/cron.d; systemctl list-timers --all | head -20
```

## 3. 放入公鑰（終端機 A，在 ubuntu 帳號下）

把第 0 步印出的公鑰貼在引號中間：
```
mkdir -p ~/.ssh && chmod 700 ~/.ssh && echo '貼上公鑰' >> ~/.ssh/authorized_keys && chmod 600 ~/.ssh/authorized_keys
```

## 4. 開 SSH 通道（終端機 B，本機）

```
aws ssm start-session --target i-0c69a8517c63b94f1 --profile isaac --region ap-northeast-1 --document-name AWS-StartPortForwardingSession --parameters 'portNumber=22,localPortNumber=2222'
```

這個視窗要一直開著。如果出現 AccessDenied，代表權限不允許轉 port 22。這時把錯誤訊息貼回來，傳檔改用別的方法。

## 5. 傳上去並執行（終端機 C，本機）

```
cd /data/Dexmart/rag && scp -P 2222 -i ~/.ssh/isaac_gpu -o StrictHostKeyChecking=accept-new gpu_job/s1_job.tgz ubuntu@localhost:
```

回到終端機 A（遠端），執行：
```
mkdir -p ~/rag && tar xzf ~/s1_job.tgz -C ~/rag && cd ~/rag && mkdir -p gpu_job/out && : > gpu_job/out/s1.log && (nohup bash gpu_s1.sh >/dev/null 2>&1 &) && tail -f gpu_job/out/s1.log
```

腳本在背景跑（SSM 視窗斷線也不會中斷），畫面持續顯示進度。看到 `== done` 後按 Ctrl-C 停止顯示，把全部輸出貼回來。正常時倒數第三行附近是 `ANCHORS OK`；如果出現 `FAILED` 或 `NOT AVAILABLE`，一樣貼回來。如果視窗斷了，重新做第 2 步的前兩行，再執行 `tail -f /home/ubuntu/rag/gpu_job/out/s1.log`。

## 6. 結果傳回來（終端機 C，本機）

```
cd /data/Dexmart/rag && scp -P 2222 -i ~/.ssh/isaac_gpu ubuntu@localhost:rag/gpu_job/s1_result.tgz gpu_job/
```

## 7. 刪除主機上的公司資料（終端機 A）

保留 `.venv-gpu` 和模型快取，其他全部刪掉：
```
find /home/ubuntu/rag -mindepth 1 -maxdepth 1 ! -name .venv-gpu -exec rm -rf {} + ; rm -f /home/ubuntu/s1_job.tgz ; ls -a /home/ubuntu/rag
```

## 8. 關機

由 claude_2 關機，並確認狀態變成 `stopped`。
