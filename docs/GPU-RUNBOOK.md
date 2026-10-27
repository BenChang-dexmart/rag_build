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

---

# S2（第二次開機：新向量模型＋量測）

目的：用兩個新的大向量模型（Qwen3-Embedding 4B、8B）把所有段落和開發題、保留題 v2/v3 轉成向量；量測每個向量模型與 8 個重排模型在 L40S 上要多少記憶體、每題要幾秒；每個重排模型先過 8 組固定測試（smoke check）。預計 1.5–2.5 小時（大多是下載模型，約 60 GB），約 US$5–8。規格：MILESTONES GPU-1 item 3、4、7、10。

步驟和 S1 相同，只有以下幾處不同：

- 第 0 步打包：
  ```
  cd /data/Dexmart/rag && .venv/bin/python gpu.py --s2-inputs && ./gpu_pack.sh s2
  ```
  打包檔是 `gpu_job/s2_job.tgz`。它含有開發題與保留題 v2/v3 的題目文字（`gpu_job/queries.json`）；沒有 holdout_v4（打包時會檢查）。
- 第 5 步：檔名換成 `s2_job.tgz`，遠端執行：
  ```
  mkdir -p ~/rag && tar xzf ~/s2_job.tgz -C ~/rag && cd ~/rag && mkdir -p gpu_job/out && : > gpu_job/out/s2.log && (nohup bash gpu_s2.sh >/dev/null 2>&1 &) && tail -f gpu_job/out/s2.log
  ```
  正常時最後是 `S2 OK` 和 `== done`。出現 `S2 HAD ERRORS` 也要把輸出貼回來（其他模型照樣會跑完）。
- 第 6 步：取回 `rag/gpu_job/s2_result.tgz`，本機解開：`tar xzf gpu_job/s2_result.tgz`（內含 `gpu_job/out/s2.json` 與 `index/gpu/`）。
- 第 7 步：刪除指令把 `s1_job.tgz` 換成 `s2_job.tgz`。

S2 結束後（本機，不花錢）：
```
cd /data/Dexmart/rag && .venv/bin/python gpu.py --pairs
```
會印出要重排的組數與每個模型的預估時數；超過 6 小時的模型會從清單後面拿掉。

# S3（第三次開機：重排模型打分數）

目的：8 個重排模型依序替所有候選段落打分數。最多 6 小時（約 US$20），而且要在 21:30 前結束（22:00 主機自動關機），所以最晚 15:30 開始。

- 第 0 步打包：`./gpu_pack.sh s3`（`gpu_job/s3_job.tgz`）。
- 第 5 步遠端執行（日期改成當天）：
  ```
  mkdir -p ~/rag && tar xzf ~/s3_job.tgz -C ~/rag && cd ~/rag && mkdir -p gpu_job/out && : > gpu_job/out/s3.log && (nohup bash gpu_s3.sh 2026-10-28T21:30+08:00 >/dev/null 2>&1 &) && tail -f gpu_job/out/s3.log
  ```
  分數每批寫入，中斷後重跑同一行會從斷點接續。SSM 視窗要一直開著（避免閒置自動關機）。
- 第 6 步：取回 `rag/gpu_job/s3_result.tgz`，本機 `tar xzf gpu_job/s3_result.tgz`。
- 第 7 步：刪除指令把檔名換成 `s3_job.tgz`。

S3 結束後（本機）：`.venv/bin/python gpu.py --tigpu`（內顯重排，不在 22:00–23:00 跑），再 `.venv/bin/python retrieve.py --gpu1` 產生 `eval/results/GPU1.json`，最後 `gpu.py --freeze` 並 commit 凍結檔。holdout_v4 在凍結檔 commit 之後才會打分（S4）。

# S4（第四次開機：holdout_v4 盲測＋單一程式量測）

目的：凍結的組合在從沒看過的 holdout_v4（204 題）上打分數（只打一次），並把 T48 / T24 選中的組合放進同一個程式量記憶體與時間（item 7）。主機只跑三個重排模型（gte-rr、mxbai-rr-large、qwen3-rr-8b）的 v4 組合，約 45 分鐘、約 US$3。規格：MILESTONES GPU-1 item 7、8。

- 第 0 步（本機，凍結檔已 commit 之後，載入模型的工作一次一個）：
  ```
  cd /data/Dexmart/rag && .venv/bin/python embed.py --model granite && .venv/bin/python embed.py --model bge-m3 && .venv/bin/python embed.py --model m3 && .venv/bin/python embed.py --model emb-gemma
  .venv/bin/python gpu.py --s4-pairs && ./gpu_pack.sh s4
  ```
  打包檔 `gpu_job/s4_job.tgz` 含 holdout_v4 題目文字（`gpu_job/s4_queries.json`），只在凍結檔 commit 之後才能打包。
- 第 2 步之後先關掉 socket 啟動的 sshd 自動啟動：`sudo systemctl disable --now ssh.socket`，再 `sudo systemctl start ssh`（暫時開，第 7 步關）。
- 第 5 步遠端執行（日期改成當天）：
  ```
  mkdir -p ~/rag && tar xzf ~/s4_job.tgz -C ~/rag && cd ~/rag && mkdir -p gpu_job/out && : > gpu_job/out/s4.log && (nohup bash gpu_s4.sh 2026-10-28T21:30+08:00 >/dev/null 2>&1 &) && tail -f gpu_job/out/s4.log
  ```
  正常時最後是 `S4 done`、兩行 `one_process`、`== done`。
- 第 6 步：取回 `rag/gpu_job/s4_result.tgz`，本機 `tar xzf gpu_job/s4_result.tgz`（只有 `gpu_job/out/s4*` 與 `index/gpu-sealed/`）。
- 第 7 步：刪除指令把檔名換成 `s4_job.tgz`。

S4 結束後（本機）：`.venv/bin/python gpu.py --s4-local`（內顯，不在 22:00–23:00；可以在主機跑的時候同時跑），最後 `.venv/bin/python gpu.py --v4` 產生 `eval/results/GPU1_v4.json`（只跑一次）。

# S5a（Filter-2 第一次開機：dev 題的重排分數）

目的：Filter-2 的兩條路徑（TMAX：qwen3-rr-8b，T48：mxbai-rr-large）對 v2 dev＋en dev 每一題（不論能不能回答）補上重排分數，兩種路由（short_ref 開／關）的第一階段前 50 名都要有，已在 `index/gpu/` 的不重打。只用 dev 題，不碰任何封存題。約 US$2。規格：MILESTONES Filter-2 item 7。

- 第 0 步（本機，開機前，不載入模型）：先確認 `eval/results/Filter2_freeze.json` 第一段已 commit（`gpu.py --f2-freeze1` 之後 commit；沒有 commit 時下面的指令會拒絕）。
  ```
  cd /data/Dexmart/rag && .venv/bin/python gpu.py --s5a-pairs && ./gpu_pack.sh s5a
  ```
  `--s5a-pairs` 只印數字：每個模型需要幾組、已存幾組、要打幾組、估計時數（用 S2 的每組秒數）。**開機前先把這幾個數字給操作員看**；總時數超過約 0.6 小時（約 US$2）就先停下來問。打包檔 `gpu_job/s5a_job.tgz` 只含 dev 題目文字（`gpu_job/s5a_queries.json`）和 pair 的 hash（`gpu_job/s5a_pairs.json`）；`gpu_pack.sh` 會檢查第一段凍結已 commit、題目全是 dev 題，不符就拒絕打包。
- 第 2 步之後：`ssh.socket` 保持停用（`sudo systemctl disable --now ssh.socket`；`systemctl is-enabled ssh.socket` 應顯示 `disabled`），只用 `sudo systemctl start ssh` 暫時開 sshd，第 7 步關掉。
- 第 5 步遠端執行（日期改成當天）：
  ```
  mkdir -p ~/rag && tar xzf ~/s5a_job.tgz -C ~/rag && cd ~/rag && mkdir -p gpu_job/out && : > gpu_job/out/s5a.log && (nohup bash gpu_s5a.sh 2026-10-28T21:30+08:00 >/dev/null 2>&1 &) && tail -f gpu_job/out/s5a.log
  ```
  正常時最後是兩行模型狀態（`"run": "run"`）、`S5a done`、`== done`。畫面只有數字。
- 第 6 步：取回 `rag/gpu_job/s5a_result.tgz`，本機 `tar xzf gpu_job/s5a_result.tgz`。分數解到 `gpu_job/s5a_gpu/`，**不會**蓋掉本機 `index/gpu/` 的 S3 分數。接著：
  ```
  .venv/bin/python gpu.py --s5a-merge
  ```
  只把計畫內、本機還沒有的組 append 到 `index/gpu/<模型>/scores.jsonl`（設定和 chunk 集合不同就拒絕），key 記在 `index/gpu/<模型>/s5a_keys.txt`（`--gpu1` 的截斷計數不算這些，GPU1.json 不變）。`missing` 應為 0。
- 第 7 步：刪除指令把檔名換成 `s5a_job.tgz`（主機上的題目文字、分數全部刪掉），`sudo systemctl stop ssh`，再確認 `ssh.socket` 仍是 `disabled`。
- 第 8 步：claude_2 關機並確認 `stopped`。

S5a 結束後（本機）：`RAG_SLOW=1` 跑 `test_filter2.py`（`--gpu1` 重跑的 hash 要等於 GPU-1 凍結檔），然後 `python3 retrieve.py --filter2`（Gate 重定、dev 三項目標、停止規則 → `eval/results/Filter2.json`、`Gate_fit_TMAX.json`、`Gate_fit_T48.json`），commit 後 `python3 gpu.py --f2-freeze2` 並 commit 凍結檔第二段。兩條路徑都沒達標就停在這裡，holdout_v5 保持封存。

# S5b（Filter-2 第二次開機：holdout_v5 的重排分數，只給 dev 達標的路徑）

目的：`eval/results/Filter2_freeze.json` 第二段判定「dev met」的路徑（TMAX：qwen3-rr-8b，T48：mxbai-rr-large），對 holdout_v5 每一題（不論能不能回答）補上重排分數，兩種路由（short_ref 開／關）的第一階段前 50 名都要有，分數放在 `index/gpu-sealed-v5/`（不是 `index/gpu/`，也不是 `index/gpu-sealed/`）。dev 沒達標的路徑不打分；兩條都沒達標就沒有 S5b，holdout_v5 保持封存。約 US$2。規格：MILESTONES Filter-2 item 6、7。

- 第 0 步（本機，開機前；凍結檔兩段都已 commit 之後才會動；載入模型的工作一次一個）：
  ```
  cd /data/Dexmart/rag && .venv/bin/python -c "import gpu; print(sorted(gpu.v5_lanes()))"   # 要嵌入的 lane
  .venv/bin/python embed.py --model bge-m3 --v5                         # 兩條路徑都用
  .venv/bin/python embed.py --model emb-gemma --v5                      # 只在 TMAX 達標時
  .venv/bin/python embed.py --model m3 --v5                             # 只在 T48 達標時（m3-colbert）
  .venv/bin/python gpu.py --s5b-pairs && ./gpu_pack.sh s5b
  ```
  `embed.py --v5` 只嵌入 holdout_v5 的題目，只給 dev 達標路徑的第一階段 lane（TMAX：bge-m3、emb-gemma；T48：bge-m3、m3-colbert，`--model m3` 一次做 m3-sparse 與 m3-colbert）；不是這些 lane、或凍結檔兩段沒有都 commit，就拒絕（不讀向量、不載入模型）。寫入前先做 drift check（重新嵌入幾題已存的 dev 題，向量不同就停，同 Benchmark-5）。第一行印出的 lane 沒有的，那一行就不要跑（跑了會被拒絕）。
  `--s5b-pairs` 只印數字：題數、要送上去的題數、每個模型需要幾組、已存幾組、要打幾組、估計時數。**開機前先把這幾個數字給操作員看**；總時數超過約 0.6 小時（約 US$2）就先停下來問。打包檔 `gpu_job/s5b_job.tgz` 含 holdout_v5 題目文字（`gpu_job/s5b_queries.json`，只有 pair 用得到的題目；重排模型需要原文）和 pair 的 hash（`gpu_job/s5b_pairs.json`）；`gpu_pack.sh` 會檢查兩段凍結已 commit、題目全是 holdout_v5 且正好是 pair 需要的、模型只屬於 dev 達標路徑，不符就刪掉打包檔並拒絕。
- 第 2 步之後：`ssh.socket` 保持停用（`sudo systemctl disable --now ssh.socket`；`systemctl is-enabled ssh.socket` 應顯示 `disabled`），只用 `sudo systemctl start ssh` 暫時開 sshd，第 7 步關掉。
- 第 5 步遠端執行（日期改成當天）：
  ```
  mkdir -p ~/rag && tar xzf ~/s5b_job.tgz -C ~/rag && cd ~/rag && mkdir -p gpu_job/out && : > gpu_job/out/s5b.log && (nohup bash gpu_s5b.sh 2026-10-29T21:30+08:00 >/dev/null 2>&1 &) && tail -f gpu_job/out/s5b.log
  ```
  正常時最後是每個達標路徑一行模型狀態（`"run": "run"`）、`S5b done`、`== done`。畫面只有數字。
- 第 6 步：取回 `rag/gpu_job/s5b_result.tgz`，本機 `tar xzf gpu_job/s5b_result.tgz`。分數解到 `gpu_job/s5b_gpu/`。接著：
  ```
  .venv/bin/python gpu.py --s5b-merge
  ```
  只把計畫內、本機還沒有的組 append 到 `index/gpu-sealed-v5/<模型>/scores.jsonl`（設定和 chunk 集合不同就拒絕；兩段凍結沒 commit 也拒絕），key 先記在 `index/gpu-sealed-v5/<模型>/s5b_keys.txt` 再寫分數。`missing` 應為 0。
- 第 7 步：刪除指令把檔名換成 `s5b_job.tgz`（主機上的 holdout_v5 題目文字、分數全部刪掉），`sudo systemctl stop ssh`，再確認 `ssh.socket` 仍是 `disabled`。
- 第 8 步：claude_2 關機並確認 `stopped`。

S5b 結束後（本機）：`python3 retrieve.py --filter2-v5`（只讀 `index/gpu-sealed-v5/`，每條達標路徑打一次分 → `eval/results/Filter2_v5.json`；檔案已存在就拒絕），只看彙總數字。
