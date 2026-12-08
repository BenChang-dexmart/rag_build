# GPU 主機操作步驟（GPU-1 第一次開機：S1）

> 開機一律用 `bash gpu_up.sh [HH:MM]`（2026-12-09）：先檢查 AWS 登入，缺貨時自動重試到指定時間，再建通道、記錄顯存。舊的各階段 `*_gpu_up.sh` 只保留歷史，不要再複製。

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

## 模型快取清理（操作員 2026-10-28：「下次開機先把多餘的模型刪掉清出空間」）

下次開機、上傳任何東西之前，在終端機 A（ubuntu 帳號）先列出快取：
```
du -sh ~/.cache/huggingface/hub/models--* 2>/dev/null | sort -h; df -h / | tail -1
```
保留（凍結路徑與下一階段要用）：`models--RedHatAI--gemma-4-26B-A4B-it-FP8-dynamic`（LLM-1 選定）、`models--BAAI--bge-m3`（T48 dense＋colbert）、`models--mixedbread-ai--mxbai-rerank-large-v2`（T48 重排）、`models--unsloth--embeddinggemma-300m` 與 `models--Qwen--Qwen3-Reranker-8B`（TMAX 報告列，跑完那一列後可刪）。
其餘全部刪除（GPU-1 比較過的其他重排與向量模型；LLM-1 未選的 `Qwen--Qwen3-14B-FP8`、`Qwen--Qwen3.6-27B-FP8`，共約 47 GB，生成階段若要再比較可重新下載約 10 分鐘）：
```
cd ~/.cache/huggingface/hub && ls -d models--* | grep -v -E '^models--(RedHatAI--gemma-4-26B-A4B-it-FP8-dynamic|BAAI--bge-m3|mixedbread-ai--mxbai-rerank-large-v2|unsloth--embeddinggemma-300m|Qwen--Qwen3-Reranker-8B)$' | xargs -r rm -rf; du -sh ~/.cache/huggingface/hub; df -h / | tail -1
```
刪除前把第一行的清單貼給 claude_2 看一眼。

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

# LLM-1（本地 LLM：產品辨識＋能不能答；每次 dev 開機都照這個順序）

目的：三個候選 LLM（`llm1_host.MODELS`：qwen3-14b、qwen3.6-27b、gemma4-26b-moe，模型與授權見 `docs/LLM1-models.md`）依序跑完每一題 dev 的 LLM-ID、補上重排分數、跑 LLM-ANS，最後量延遲（item 8）。規格：MILESTONES LLM-1 item 5、8、9、11。只送 dev 題（v2 dev、en dev、`eval/dev_v5.jsonl`）；`gpu_pack.sh` 用 `llm1_host.py pack-check` 檢查，不符就刪掉打包檔並拒絕。

LLM 用 vLLM 0.32.0，裝在 `.venv-llm`（不是 `.venv-gpu`：vLLM 會把 torch 換成 2.13.0，`.venv-gpu` 的 torch 2.14.1 是已存重排分數的版本）。`.venv-llm` 和模型快取在清理時保留，第一次開機要多約 10–20 分鐘安裝與下載（約 76 GB）。

## 0. 開機前（本機，不花錢）

1. 產生請求檔：`python3 llm1.py --id-requests` → `gpu_job/llm1_id_requests.jsonl`。每行 `{"key", "model", "messages", "schema", "max_tokens"}`，`key` 是 `<模型>|<dev 題 id>|<步驟>|r<版本>`（`llm1.key`），`model` 必須是 `llm1_host.MODELS` 的名字。
2. 延遲題（freeze part 1 的 10＋100 個 id）：`python3 llm1_host.py lat-file gpu_job/llm1_lat_ids.json`（`{"warmup": [...], "measure": [...]}`，只接受 dev id）→ `gpu_job/llm1_lat.json`。
3. 估算（**開機前給操作員看並記錄**）：
   ```
   cd /data/Dexmart/rag && python3 llm1_host.py estimate
   ```
   每個模型會印出：請求數、輸入 token 上限（UTF-8 bytes＋每則訊息 16）、輸出 token 上限、時數上限（用 `MODELS` 裡假設的 prefill／decode 速度，batch 1，加每個模型 0.1 h 載入）、下載量。`bounds` 一行是只有 LLM-ID 請求時的上限：重排組數 ≤ 題數 × 50（時數用 S2 的每組秒數），LLM-ANS 輸入 token ≤ 題目＋最長 6 段＋3000（每個模型的時數）。有 `gpu_job/llm1_pairs.json` 時也會印出實際組數。延遲一個模型約 10 分鐘（載入＋110 題）。費用 = 總時數 × 約 US$3.25。第一次開機再加下載時間，模型快取已有就不算。開機後確認 boot log 的 `df` 空間大於下載量。
4. 打包：`./gpu_pack.sh llm1-id && ./gpu_pack.sh llm1-lat`（產生 `gpu_job/llm1-id_job.tgz`、`gpu_job/llm1-lat_job.tgz`）。

## 1–4. 開機、連線

同 S5a 第 1–4 步：claude_2 開機；`ssh.socket` 保持停用（`sudo systemctl disable --now ssh.socket`），只用 `sudo systemctl start ssh` 暫時開。

## 5a. id 階段（終端機 C 上傳，終端機 A 執行；日期改成當天）

```
cd /data/Dexmart/rag && scp -P 2222 -i ~/.ssh/isaac_gpu gpu_job/llm1-id_job.tgz gpu_job/llm1-lat_job.tgz ubuntu@localhost:
```
```
mkdir -p ~/rag && tar xzf ~/llm1-id_job.tgz -C ~/rag && cd ~/rag && mkdir -p gpu_job/out && : > gpu_job/out/llm1_id.log && (nohup bash gpu_llm1.sh id 2026-10-29T21:30+08:00 >/dev/null 2>&1 &) && tail -f gpu_job/out/llm1_id.log
```
正常時每個模型一行 `llm1 <模型> llm1_id_requests.jsonl {"requests": …, "status": "run"}`，最後 `== done`。取回：
```
cd /data/Dexmart/rag && scp -P 2222 -i ~/.ssh/isaac_gpu ubuntu@localhost:rag/gpu_job/llm1_id_result.tgz gpu_job/ && tar xzf gpu_job/llm1_id_result.tgz
```
（解到 `gpu_job/llm1_out/<模型>.jsonl` 與 `<模型>.meta.json`。）接著 `python3 llm1.py --merge`（輸出存到 `eval/results/LLM1_dev_outputs/`）。

## 5b. 本機：路由後的 pair 與 LLM-ANS 請求

1. `python3 llm1.py --pairs`：寫 `gpu_job/llm1_pairs.json`、`gpu_job/llm1_queries.json`（格式同 S5a），並印出要打幾組。
2. **要打的組數大於 0**：先 `./gpu_pack.sh llm1-ans`，上傳後跑 ans 階段（見 5c）。取回後執行 `python3 llm1.py --merge`（重排分數同 `--s5a-merge`：只 append 到 `index/gpu/mxbai-rr-large/`，key 記在 `llm1_keys.txt`，GPU1.json 不變），`missing` 應為 0。
   **組數為 0**：刪掉 `gpu_job/llm1_pairs.json`、`gpu_job/llm1_queries.json`，直接做第 3 步。
3. `python3 llm1.py --ans-requests`：寫 `gpu_job/llm1_ans_requests.jsonl`（要用到 merge 後的分數，所以一定在第 2 步之後），然後 `./gpu_pack.sh llm1-ans`。

## 5c. ans 階段（可能跑兩次：先重排，再 LLM-ANS）

上傳 `gpu_job/llm1-ans_job.tgz`，然後：
```
tar xzf ~/llm1-ans_job.tgz -C ~/rag && cd ~/rag && : > gpu_job/out/llm1_ans.log && (nohup bash gpu_llm1.sh ans 2026-10-29T21:30+08:00 >/dev/null 2>&1 &) && tail -f gpu_job/out/llm1_ans.log
```
有 pair 時先跑重排（`.venv-gpu`，同 S5a，`mxbai-rr-large {… "run": "run"}`、`Llm1 done`）；有 LLM-ANS 請求時再依序跑每個模型。中斷後重跑同一行，會從斷點接續（已存的 key 不會重跑）。取回：
```
cd /data/Dexmart/rag && scp -P 2222 -i ~/.ssh/isaac_gpu ubuntu@localhost:rag/gpu_job/llm1_ans_result.tgz gpu_job/ && tar xzf gpu_job/llm1_ans_result.tgz
```
（重排分數解到 `gpu_job/llm1_gpu/`，不會蓋掉 `index/gpu/`；LLM 輸出在 `gpu_job/llm1_out/`。）接著 `python3 llm1.py --merge`。

## 5d. latency 階段（每次開機都要跑）

```
tar xzf ~/llm1-lat_job.tgz -C ~/rag && cd ~/rag && : > gpu_job/out/llm1_latency.log && (nohup bash gpu_llm1.sh latency 2026-10-29T21:30+08:00 >/dev/null 2>&1 &) && tail -f gpu_job/out/llm1_latency.log
```
每個模型一個程式（usage stats 與 telemetry 關閉），同時載入 LLM（vLLM，先載入，`--gpu-util` 預設 0.77；requests 模式只有 LLM，預設 0.90）、bge-m3、mxbai-rr-large。段落向量在載入時重算（不用已存的向量或分數），先跑 10 題暖機，再量 100 題；LLM-ANS 對每一題有檢索結果的題目都呼叫，不看 Gate（`ans_policy: "all"`，上限：主機上沒有 LLM-1 重定的門檻）。每個模型一行 `llm1 latency <模型> {"overall": {p50, p95}, …}`。取回 `rag/gpu_job/llm1_lat_result.tgz`，本機 `tar xzf` 後得到 `gpu_job/out/llm1_lat_<模型>.json`，裡面有各步驟的 p50/p95、LLM-ANS 輸入 token、記憶體（`weights_gb`、`pool_gb`、`t48_gb`、`peak_gb`、`fits_48`）、`rev`、`prompt_sha`和 `approx` 清單。這一步只量時間，不存任何分數。

## 7. 刪除主機上的公司資料（終端機 A）

保留 `.venv-gpu`、`.venv-llm` 和模型快取，其他全部刪掉：
```
find /home/ubuntu/rag -mindepth 1 -maxdepth 1 ! -name .venv-gpu ! -name .venv-llm -exec rm -rf {} + ; rm -f /home/ubuntu/llm1-*_job.tgz ; ls -a /home/ubuntu/rag ; sudo systemctl stop ssh ; systemctl is-enabled ssh.socket
```
最後一行應顯示 `disabled`。

## 8. 關機

claude_2 關機並確認狀態是 `stopped`。

# LLM-1 holdout_v6 session（只給 freeze part 2 選中的模型，T48，只打一次）

目的：`eval/results/LLM1_freeze.json` 兩段都已 commit、part 2 有 `pick` 之後，選中的模型在 holdout_v6 上跑 LLM-ID、補 T48（mxbai-rr-large）重排分數、跑 LLM-ANS，存在 `index/gpu-sealed-v6/`（LLM 輸出在 `llm/`，題目向量在 `emb/`）；同一次開機也跑 TMAX 報告列（dev，item 1）和延遲（每次開機都跑）。規格：MILESTONES LLM-1 item 1、7、10、11、12。沒有 pick 就沒有這次開機，holdout_v6 保持封存。下面每個 v6 指令在兩段凍結沒 commit 或沒有 pick 時都會拒絕（不讀題、不載入模型）。

## 0. 開機前（本機，不花錢；載入模型的工作一次一個）

```
cd /data/Dexmart/rag && .venv/bin/python -c "import llm1; print(sorted(llm1.v6_lanes()))"   # ['bge-m3', 'm3-colbert']
.venv/bin/python embed.py --model bge-m3 --v6
.venv/bin/python embed.py --model m3 --v6          # 只寫 m3-colbert
python3 llm1.py --v6-requests                      # phase id → gpu_job/llm1_v6_id_requests.jsonl
python3 llm1_host.py estimate --v6                 # 給操作員看並記錄（item 11）
./gpu_pack.sh llm1-v6-id
```
`embed.py --v6` 只嵌入 holdout_v6 題目、只給 T48 第一階段的 dense lane，寫到 `index/gpu-sealed-v6/emb/<lane>/`（不寫 `index/embeddings/`）；drift check 用 `index/embeddings/` 已存的 dev 題，模型版本用 dev lane 的 `meta.json`。`gpu_pack.sh llm1-v6-*` 用 `llm1_host.py pack-check` 檢查：凍結兩段已 commit、只有 `llm1_v6_*` 題目檔、每個請求都是 pick 模型與檔案對應的步驟、題目全是 holdout_v6 而且正好是 pair 需要的、重排模型只有 mxbai-rr-large；不符就刪掉打包檔並拒絕。

TMAX 報告列與延遲（dev 題，照 LLM-1 dev 段落）：`python3 llm1.py --pairs --tmax <pick>`，要打的組數大於 0 就 `./gpu_pack.sh llm1-ans`；`python3 llm1_host.py lat-file gpu_job/llm1_lat_ids.json && ./gpu_pack.sh llm1-lat`。

## 1–4. 開機、連線

同 S5a 第 1–4 步：claude_2 開機；`ssh.socket` 保持停用（`sudo systemctl disable --now ssh.socket`），只用 `sudo systemctl start ssh` 暫時開。

## 5a. v6 id 階段（日期改成當天）

```
cd /data/Dexmart/rag && scp -P 2222 -i ~/.ssh/isaac_gpu gpu_job/llm1-v6-id_job.tgz ubuntu@localhost:
```
```
mkdir -p ~/rag && tar xzf ~/llm1-v6-id_job.tgz -C ~/rag && cd ~/rag && mkdir -p gpu_job/out && : > gpu_job/out/llm1_v6-id.log && (nohup bash gpu_llm1.sh v6-id 2026-10-29T21:30+08:00 >/dev/null 2>&1 &) && tail -f gpu_job/out/llm1_v6-id.log
```
正常時一行 `llm1 <pick> llm1_v6_id_requests.jsonl {… "status": "run"}`，最後 `== done`。取回並合併：
```
cd /data/Dexmart/rag && scp -P 2222 -i ~/.ssh/isaac_gpu ubuntu@localhost:rag/gpu_job/llm1_v6_id_result.tgz gpu_job/ && tar xzf gpu_job/llm1_v6_id_result.tgz
python3 llm1.py --v6-requests                      # 合併 llm1_out_v6 → index/gpu-sealed-v6/llm/；phase pairs → llm1_v6_pairs.json
python3 llm1_host.py estimate --v6 && ./gpu_pack.sh llm1-v6-ans
```

## 5b. v6 ans 階段（跑兩次：先重排，再 LLM-ANS）

```
tar xzf ~/llm1-v6-ans_job.tgz -C ~/rag && cd ~/rag && : > gpu_job/out/llm1_v6-ans.log && (nohup bash gpu_llm1.sh v6-ans 2026-10-29T21:30+08:00 >/dev/null 2>&1 &) && tail -f gpu_job/out/llm1_v6-ans.log
```
有 pair 時先重排（`.venv-gpu`，分數寫主機的 `index/gpu-sealed-v6/`，`Llm1_v6 done`），有 LLM-ANS 請求時再跑 pick 模型。取回：
```
cd /data/Dexmart/rag && scp -P 2222 -i ~/.ssh/isaac_gpu ubuntu@localhost:rag/gpu_job/llm1_v6_ans_result.tgz gpu_job/ && tar xzf gpu_job/llm1_v6_ans_result.tgz
python3 llm1.py --v6-requests                      # 合併 llm1_gpu_v6 → index/gpu-sealed-v6/<重排>/；phase ans → llm1_v6_ans_requests.jsonl
./gpu_pack.sh llm1-v6-ans                          # 上傳後重跑上面的主機指令（第二次：LLM-ANS）
```
第二次取回後再 `python3 llm1.py --v6-requests`，應印出 `complete: --v6-score`。

## 5c. TMAX 報告列與延遲（dev）

照 LLM-1 dev 段落 5c（`gpu_llm1.sh ans`，取回後 `python3 llm1.py --merge`，再 `python3 llm1.py --ans-requests --tmax <pick>`、`./gpu_pack.sh llm1-ans`、主機再跑一次、`--merge`）和 5d（`gpu_llm1.sh latency`，取回後 `--merge`）。

## 7. 刪除主機上的公司資料（終端機 A）

保留 `.venv-gpu`、`.venv-llm` 和模型快取，其他全部刪掉（holdout_v6 題目文字、輸出、分數）：
```
find /home/ubuntu/rag -mindepth 1 -maxdepth 1 ! -name .venv-gpu ! -name .venv-llm -exec rm -rf {} + ; rm -f /home/ubuntu/llm1-*_job.tgz ; ls -a /home/ubuntu/rag ; sudo systemctl stop ssh ; systemctl is-enabled ssh.socket
```
最後一行應顯示 `disabled`。

## 8. 關機

claude_2 關機並確認狀態是 `stopped`。之後（本機）：`llm1.V6_EXPECT` 設成 Benchmark-7 的題數表，`python3 llm1.py --v6-score`（只打一次 → `eval/results/LLM1_v6.json`；檔案已存在就拒絕），只看彙總數字；`python3 llm1.py --tmax-score`。

---

# Generation-1（寫答案階段）主機操作

步驟、session 指令與清理證明見 `docs/GEN1-HOST.md`（每次 session 一個本機指令 `./gen1_session.sh <boot1|dev2|dev3|cpu|l4|sealed> <截止時間>`；開關機與主機指令由操作員執行，決定 6）。開機前先做上面的「模型快取清理」。

---

# MVP3（決定 22.7：corpus_v3 索引、重排、產品辨識）

目的：在 L40S 上把 corpus_v3 的 1850 段（2026-11-01 清理後重建）做 bge-m3 向量與 m3-colbert 分數、150 題 dev 跑 gemma 產品辨識、mxbai 重排每題前 50 段（規則路由與 gemma 路由的聯集）。包裡有 9 份機密手冊的段落（決定 22.9 允許上 AWS，用完刪除、關機）與圖檔 PNG（22.3）；沒有封存題。預計 1–1.5 小時（多半是下載模型與 vLLM 安裝）。

- 第 0 步打包（本機）：`cd /data/Dexmart/rag && DEXRAG_MVP=3 python3 mvp3_gpu.py pack`（`gpu_job/mvp3_job.tgz`，約 76 MB；2026-11-01 sha256 23ffb51b…）。
- 第 1–4 步同 S1（開機由 claude_2 執行；終端機 A 進 shell、終端機 B 開 SSH 通道）。
- 第 5 步上傳（終端機 C）：
  ```
  cd /data/Dexmart/rag && scp -P 2222 -i ~/.ssh/isaac_gpu -o ServerAliveInterval=30 gpu_job/mvp3_job.tgz ubuntu@localhost:
  ```
  執行（終端機 A，ubuntu 帳號；截止時間照當天改）：
  ```
  mkdir -p ~/rag && tar xzf ~/mvp3_job.tgz -C ~/rag && cd ~/rag && mkdir -p gpu_job/out && : > gpu_job/out/mvp3.log && (nohup bash gpu_mvp3.sh 2026-11-02T23:00+08:00 >/dev/null 2>&1 &) && tail -f gpu_job/out/mvp3.log
  ```
  看到 `== done` 後 Ctrl-C，貼回輸出。正常是 `== MVP3 OK`。
- 第 6 步取回（終端機 C）：
  ```
  cd /data/Dexmart/rag && scp -P 2222 -i ~/.ssh/isaac_gpu ubuntu@localhost:rag/gpu_job/mvp3_result.tgz gpu_job/ && DEXRAG_MVP=3 python3 mvp3_gpu.py merge
  ```
- 第 7 步刪除主機上的公司資料（終端機 A），保留 `.venv-gpu`、`.venv-llm` 與模型快取：
  ```
  find /home/ubuntu/rag -mindepth 1 -maxdepth 1 ! -name .venv-gpu ! -name .venv-llm -exec rm -rf {} + ; rm -f /home/ubuntu/mvp3_job.tgz ; ls -a /home/ubuntu/rag
  ```
- 第 8 步關機（claude_2 執行，確認 `stopped`）。

# MVP4（決定 23：dev 端到端答案，3 個模型 × 前 6 / 前 10 段）

目的：重跑 MVP3 的檢索部分（題庫 11-02 修正後 dev 題可能有改動），在主機上產生答案請求，再用 gemma4-26b-moe、qwen3-14b、qwen3.6-27b 各跑一次（dev 150 題，其中 14 題無產品直接反問，不送 LLM；共 816 個請求）。預計 1.5–2 小時。包裡沒有封存題。

- 第 0 步打包（本機，claude_2）：`cd /data/Dexmart/rag && DEXRAG_MVP=3 python3 mvp3_gpu.py pack`（`gpu_job/mvp3_job.tgz`，2026-11-02 76.3 MB，sha256 4babcff2…）。
- 第 1–4 步同 S1（開機由 claude_2 執行；終端機 A 進 shell、終端機 B 開 SSH 通道）。
- 第 5 步上傳（終端機 C）：
  ```
  cd /data/Dexmart/rag && scp -P 2222 -i ~/.ssh/isaac_gpu -o ServerAliveInterval=30 gpu_job/mvp3_job.tgz ubuntu@localhost:
  ```
  執行（終端機 A，ubuntu 帳號；截止時間照當天改）：
  ```
  mkdir -p ~/rag && tar xzf ~/mvp3_job.tgz -C ~/rag && cd ~/rag && mkdir -p gpu_job/out && : > gpu_job/out/mvp4.log && (nohup bash gpu_mvp4.sh 2026-11-03T23:00+08:00 >/dev/null 2>&1 &) && tail -f gpu_job/out/mvp4.log
  ```
  看到 `== done` 後 Ctrl-C，貼回最後幾行。正常是 `== MVP4 OK`。
- 第 6 步取回（終端機 C）：
  ```
  cd /data/Dexmart/rag && scp -P 2222 -i ~/.ssh/isaac_gpu ubuntu@localhost:rag/gpu_job/mvp4_result.tgz gpu_job/ && DEXRAG_MVP=3 python3 mvp4.py merge
  ```
- 第 7 步刪除主機上的公司資料（終端機 A）：
  ```
  find /home/ubuntu/rag -mindepth 1 -maxdepth 1 ! -name .venv-gpu ! -name .venv-llm -exec rm -rf {} + ; rm -f /home/ubuntu/mvp3_job.tgz ; ls -a /home/ubuntu/rag
  ```
- 第 8 步關機（claude_2 執行，確認 `stopped`）。

# MVP4 sealed（MVP-4 第 5 項：封存 150 題正式驗收，qwen3.6-27b 前 10 段）

封存題只在 `/data/mvp3-sealed/` 與主機上；包與結果都不進 repo。第一次跑出的分數永久記錄（決定 23.6）。預計約 1 小時。

- 第 0 步打包（本機，claude_2）：`cd /data/Dexmart/rag && DEXRAG_MVP=3 python3 mvp4.py pack-sealed`（`/data/mvp3-sealed/mvp4_sealed_job.tgz`，2026-11-02 76.7 MB，sha256 95e535fd…）。
- 第 1–4 步同 S1（開機由 claude_2 執行；終端機 A 進 shell 並 `sudo systemctl start ssh`、終端機 B 開 SSH 通道）。
- 第 5 步上傳（終端機 C）：
  ```
  scp -P 2222 -i ~/.ssh/isaac_gpu -o ServerAliveInterval=30 /data/mvp3-sealed/mvp4_sealed_job.tgz ubuntu@localhost:
  ```
  執行（終端機 A，ubuntu 帳號；截止時間照當天改）：
  ```
  mkdir -p ~/rag && tar xzf ~/mvp4_sealed_job.tgz -C ~/rag && cd ~/rag && mkdir -p gpu_job/out && : > gpu_job/out/mvp4_sealed.log && (nohup bash gpu_mvp4_sealed.sh 2026-11-02T23:00+08:00 >/dev/null 2>&1 &) && tail -f gpu_job/out/mvp4_sealed.log
  ```
  看到 `== done` 後 Ctrl-C，貼回最後幾行（只有數量，沒有題目）。正常是 `== SEALED OK`。
- 第 6 步取回（終端機 C）：
  ```
  scp -P 2222 -i ~/.ssh/isaac_gpu ubuntu@localhost:rag/gpu_job/mvp4_sealed_result.tgz /data/mvp3-sealed/ && chmod 600 /data/mvp3-sealed/mvp4_sealed_result.tgz && cd /data/Dexmart/rag && DEXRAG_MVP=3 python3 mvp4.py merge-sealed --run run<N>   # 第一次是 run1；已存在的 run 不會被覆寫
  ```
- 第 7 步刪除主機上的資料（終端機 A；`sealed/` 也在 `~/rag` 底下，一併刪除）：
  ```
  find /home/ubuntu/rag -mindepth 1 -maxdepth 1 ! -name .venv-gpu ! -name .venv-llm -exec rm -rf {} + ; rm -f /home/ubuntu/mvp4_sealed_job.tgz ; ls -a /home/ubuntu/rag
  ```
- 第 8 步關機（claude_2 執行，確認 `stopped`）。
- 判分（claude_2）：`python3 eval/mvp4_score.py items --set sealed --run run<N>`，`/data/mvp3-sealed/run1/judge/todo.jsonl` 交兩位沒看過檢索輸出的判分者（Codex 在 repo 外執行、Sonnet 子代理），各寫 verdicts；不一致的交第三位新的判分者（沒看過檢索輸出；claude_2 看過檢索輸出，依 MVP-3 第 5 項不能讀封存題，所以不自己裁決）寫入 `adjudicated.jsonl`，仍存疑的交操作員；`python3 eval/mvp4_score.py score --set sealed --run run<N>` 只印數量與 id。

# 2026-11-03 session（索引重建 + dev 選定組合 + PH-4 封存 74 題）

兩個工作依序跑，同一次開機。合計約 2–2.5 小時（約 US$7–8）。

- 第 0 步打包（本機，claude_2，已完成）：
  - dev：`DEXRAG_MVP=3 python3 mvp3_gpu.py pack` → `gpu_job/mvp3_job.tgz`（76.3 MB，sha256 6c84fa24…）。索引已用 FIGSPACE 後的 corpus 重切（41 段文字改變）。
  - PH-4：`DEXRAG_SEALED_DIR=/data/mvp5-sealed DEXRAG_MVP=3 python3 mvp4.py pack-sealed` → `/data/mvp5-sealed/mvp4_sealed_job.tgz`（76.7 MB，74 題，sha256 37a1c45e…）。
- 第 1–4 步同 S1（開機 claude_2；終端機 A 進 shell 並 `sudo systemctl start ssh`；終端機 B 開通道）。
- 工作 1（dev，只跑選定組合 qwen3.6-27b 前 10 段）：照上面「MVP4」第 5–7 步，執行指令改成
  ```
  mkdir -p ~/rag && tar xzf ~/mvp3_job.tgz -C ~/rag && cd ~/rag && mkdir -p gpu_job/out && : > gpu_job/out/mvp4.log && (MODELS=qwen3.6-27b KS=10 nohup bash gpu_mvp4.sh 2026-11-03T23:00+08:00 >/dev/null 2>&1 &) && tail -f gpu_job/out/mvp4.log
  ```
- 工作 2（PH-4）：照上面「MVP4 sealed」第 5–7 步，路徑 `/data/mvp3-sealed/` 全部換成 `/data/mvp5-sealed/`，merge 前加 `DEXRAG_SEALED_DIR=/data/mvp5-sealed`，`--run run1`。
- 第 8 步關機（claude_2）。

# HW-1（主機規格對照：5 個模型 × 顯示卡級距，dev 150 題）

只帶 dev 題；封存題留到 dev 選出合格模型後另一次執行。產品辨識用規則（不跑 gemma）。預計 1.5–2 小時。

- 第 0 步打包（本機，claude_2）：`DEXRAG_MVP=3 python3 mvp3_gpu.py pack`（`gpu_job/mvp3_job.tgz`）。
- 第 1–4 步同 S1（開機由 claude_2 執行；終端機 A 進 shell、終端機 B 開 SSH 通道），上傳同 MVP4。
- 第 5 步執行（終端機 A，截止時間照當天改）：
  ```
  mkdir -p ~/rag && tar xzf ~/mvp3_job.tgz -C ~/rag && cd ~/rag && mkdir -p gpu_job/out && : > gpu_job/out/hw1.log && (nohup bash gpu_hw1.sh 2026-11-04T20:00+08:00 >/dev/null 2>&1 &) && tail -f gpu_job/out/hw1.log
  ```
  每個模型由小到大試級距（12、16、24、32、48 GB）：權重放不下的級距直接略過，載入失敗就換下一級，跑完 dev 再量 20 題延遲。看到 `== done` 後 Ctrl-C，貼回最後幾行。正常是 `== HW1 OK`。
- 第 6–8 步同 MVP4（取回 `gpu_job/mvp4_result.tgz`、刪資料、關機）。取回前 claude_2 先把本機 `gpu_job/mvp4_out` 改名保存，並備份 `index_mvp3/gpu/`：主機沒跑 gemma，取回的重排分數只有規則路由的候選，merge 會覆蓋本機的 gemma 路由分數。
- 本機後處理一律加 `DEXRAG_ROUTE=rule`（`mvp4.py answers`、`mvp3_gpu.py eval`）；HW-1 結束後把備份的 `index_mvp3/gpu/` 放回。

# HW-1 sealed（存活模型 × 206 封存題，加 DEMO-1 parity；2026-11-04 已執行）

- 第 0 步打包（本機，claude_2）：`cat` 三個 holdout 成 `/data/hw1-sealed/hw1_holdout.jsonl`（206 題，不讀內容）；`DEXRAG_MVP=3 python3 mvp3_gpu.py pack`（dev 包，含 parity 需要的 `gpu_job/mvp4_requests_run12.jsonl`）；`DEXRAG_SEALED_DIR=/data/hw1-sealed DEXRAG_MVP=3 python3 mvp4.py pack-sealed`。
- 上傳兩個包；先解 dev 包再解封存包，執行：
  ```
  mkdir -p ~/rag && tar xzf ~/mvp3_job.tgz -C ~/rag && tar xzf ~/mvp4_sealed_job.tgz -C ~/rag && cd ~/rag && mkdir -p gpu_job/out && : > gpu_job/out/mvp4_sealed.log && (PARITY=1 ROUTE=rule TIER=48 MODELS="qwen3.6-27b qwen3.6-27b-int4 qwen3.6-35b-a3b-awq" nohup bash gpu_mvp4_sealed.sh <截止時間> >/dev/null 2>&1 &) && tail -f gpu_job/out/mvp4_sealed.log
  ```
  約 1 小時 20 分。取回 `mvp4_sealed_result.tgz` 到 `/data/hw1-sealed/`，`DEXRAG_SEALED_DIR=/data/hw1-sealed DEXRAG_MVP=3 python3 mvp4.py merge-sealed --run run<N>`；parity 在 `run<N>/gpu_job/out/demo_parity.json`。
- Codex 判分要加 `--skip-git-repo-check`（判分目錄不在 git 內）。

# DEMO-1 當天（11/9 主管展示，Google Meet 分享畫面）

模型：`qwen3.6-27b-int4`，48 GB 級距（HW-1 選定）。

**一鍵版**（操作員 2026-11-04：DEMO 程式與資料留在主機上，直到 DEMO 結束才刪）：
- 「DEMO 開機」= `./demo_up.sh`：開機、開通道；主機沒有這份包時才上傳並裝成開機服務 `dexmart-demo`；等頁面就緒（裝好之後約 3–5 分鐘）、開 8800 通道和瀏覽器。
- 「DEMO 關機」= `./demo_down.sh`：關通道、關機，資料留著。
- 「DEMO 結束刪資料」= `./demo_purge.sh`：DEMO 全部結束後執行一次：移除服務、刪主機資料（確認刪掉才關機）、關機。
- 開機時間（2026-11-04 實測）：開機本身原本多等 4 分鐘，原因是 `systemd-networkd-wait-online` 兩次 2 分鐘逾時（網卡由 NetworkManager 管理，networkd 不管理任何網卡）。claude_2 已在主機上執行 `sudo systemctl mask systemd-networkd-wait-online.service`，要復原就用 `unmask`。模型權重 16.5 GiB 載入花 135 秒，約 125 MB/s，等於 gp3 預設吞吐量；要加快需要提高 EBS 吞吐量，但 SSO 角色沒有 ec2:DescribeVolumes／ModifyVolume 權限。
下面是手動步驟，一鍵版失敗時照著做。主管開會前至少 40 分鐘開始；開機到頁面可用約 15 分鐘。費用約 US$3.3/小時。

- 第 0 步（本機，claude_2，前一天）：`DEXRAG_MVP=3 python3 mvp3_gpu.py pack` → `gpu_job/mvp3_job.tgz`（含頁面、預設題、手冊原文、查表）。
- 第 1–4 步同 S1：claude_2 開機；終端機 A 進 shell、`sudo -iu ubuntu`、`sudo systemctl start ssh`；終端機 B 開 2222 通道。
- 第 5 步上傳（終端機 C，本機）：
  ```
  scp -P 2222 -i ~/.ssh/isaac_gpu -o ServerAliveInterval=30 /data/Dexmart/rag/gpu_job/mvp3_job.tgz ubuntu@localhost:
  ```
- 第 6 步啟動（終端機 A，遠端）。在背景跑，SSM 視窗斷了也不會停：
  ```
  mkdir -p ~/rag && tar xzf ~/mvp3_job.tgz -C ~/rag && cd ~/rag && (nohup bash gpu_demo.sh qwen3.6-27b-int4 48 > ~/demo.log 2>&1 &) && tail -f ~/demo.log
  ```
  看到 `ready (… s) on http://127.0.0.1:8800` 就好了（約 5–10 分鐘：載入模型、手冊向量）。Ctrl-C 只停止顯示，不會停服務。
- 第 7 步開頁面通道（終端機 D，本機，這個視窗整場都要開著）：
  ```
  aws ssm start-session --target i-0c69a8517c63b94f1 --profile isaac --region ap-northeast-1 --document-name AWS-StartPortForwardingSession --parameters 'portNumber=8800,localPortNumber=8800'
  ```
  瀏覽器開 `http://localhost:8800`。
- 第 8 步暖機（會議前）：10 題範例各點一次。第一題會比較慢；看狀態都是「已回答」（第 10 題是「請客戶補充型號」）。有異常就截圖給 claude_2。
- 第 9 步 Google Meet：
  - 用 Chrome 開頁面，在 Meet 選「分享分頁」（比分享整個畫面清楚），瀏覽器縮放 100%。
  - 視窗最大化或 F11 全螢幕。頁面為 1920×1080 設計，左邊問題、右邊答案與手冊依據。
  - 「全部展開原文」按鈕可以一次展開每句的手冊原文。
- 第 10 步結束：終端機 A `pkill -f gpu_demo.sh; pkill -f "vllm serve"; pkill -f demo/server.py`，再照 S1 第 7 步刪資料（保留 `.venv-gpu`、`.venv-llm`），claude_2 關機。

備案（AWS 或網路出問題）：在筆電執行
```
cd /data/Dexmart/rag && DEXRAG_MVP=3 python3 demo/server.py --device cpu --replay gpu_job/mvp4_out_run12/qwen3.6-27b.jsonl
```
開 `http://localhost:8800`。只有範例題（開發集題目）有答案：這是事先在 GPU 上算好的答案，用 27b FP8 產生（不是 int4），要跟主管說明是預錄答案。其他問題會顯示「手冊查無」。
