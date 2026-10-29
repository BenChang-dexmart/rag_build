# Generation-1 主機操作（操作員）— draft

規格：`docs/MILESTONES.md` Generation-1 items 22、24、25；決定 6（主機指令與開關機是操作員的）、H-1（每次一個本機指令，PROCESS-ISSUES #4）。
以下每段由操作員在自己的終端機執行。輸出只會有計數、檔名與時間，不會有題目文字、判定或分數；把輸出貼回給 claude_2。

## 每次開機前（claude_2 準備，本機，不花錢）

claude_2 會先印出（item 24、25）：要跑的請求數、token 上限、每個 phase 的時數估計、下載量、以及**已核對的每小時價格**。
價格欄位一律由 AWS 公開 EC2 價目表（ap-northeast-1，Linux，on-demand）核對後填入，記錄 URL、日期與 sha256（item 19）；
未核對前顯示 `hourly_price_usd: null`，不使用任何假設價格。
2026-10-29 已抓取一次（`eval/results/Gen1_prices.json`：來源 https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws/AmazonEC2/current/ap-northeast-1/index.csv ，發布 2026-10-28T18:03:52Z，抓取 2026-10-29T06:34Z，sha256 3df3a13d…923d6）：g6e.2xlarge on-demand US$3.25168/h；每次開機前仍重新核對。

```
cd /data/Dexmart/rag && .venv/bin/python gen1_host.py estimate boot1
```

## 一次 session 的步驟

1. **開機**（操作員）：`aws ec2 start-instances --instance-ids i-0c69a8517c63b94f1 --profile isaac --region ap-northeast-1`
2. **遠端 shell（終端機 A）**：照 `docs/GPU-RUNBOOK.md` 第 2 步（`aws ssm start-session …`，`sudo -iu ubuntu`）。
   第一次或金鑰不在時做第 3 步（放公鑰）。
   **每次都要**：上一次 session 的清理會關掉 sshd（安全設計），所以先執行
   `sudo systemctl enable --now ssh.socket ssh.service; sleep 2; ss -ltn | grep ':22 '`，看到 `:22` 再開終端機 B。
3. **SSH 通道（終端機 B）**：照 runbook 第 4 步（`AWS-StartPortForwardingSession`，`localPortNumber=2222`），視窗一直開著。
4. **一個指令（終端機 C，本機）**：
   ```
   cd /data/Dexmart/rag && ./gen1_session.sh boot1 <當天日期>T21:30+08:00   # 例：2026-10-29T21:30+08:00
   ```
   第二個參數是截止時間，日期填開機當天（預設建議 21:30，因為 22:00 自動關機）。腳本會先開 linger（cb2cbae），啟動 30 秒後工作不在就報 `JOB NOT RUNNING`（印 log 末 20 行、照樣下載與清理）；工作還在主機上跑時重跑本指令，只會接手監看，不會重新上傳或啟動第二份。估計會超過截止時間的 phase 不會開始；跑到一半的 phase 在截止時間乾淨停下，下次重跑會從斷點續跑。
   腳本會：打包並檢查（只放 dev 題文字；封存題只在凍結允許的 phase 才放）、上傳、在主機用 `systemd-run --user` 啟動（SSM 斷線不會中斷）、每分鐘印一次計數、下載結果、清理主機並印出清理證明。
5. **貼回**：腳本全部輸出（尤其最後的 `== ls -a`、`== model cache`、`== ssh.socket` 三段與 `cleanup-proof` 的一行 JSON）。
6. **關機**（操作員）：腳本最後印出的兩行：
   ```
   aws ec2 stop-instances --instance-ids i-0c69a8517c63b94f1 --profile isaac --region ap-northeast-1
   aws ec2 describe-instances --instance-ids i-0c69a8517c63b94f1 --profile isaac --region ap-northeast-1 --query 'Reservations[0].Instances[0].State.Name'
   ```
   確認是 `stopped`，貼回。

清理證明不完整時（例如斷線），下一次開機的 p0 會先清理（item 25）。

## Sessions（item 25；時數是估計，之後以實測取代）

| Session | 內容 | 估計 |
|---|---|---|
| `boot1`（REF 主機） | p0 模型快取清理、venv、torch-only 測試；p1 TMAX 報告列（重排 → 本機合併 → ans-tmax）；p2 現場檢查（100 題 dev）；p3 封存題檢索＋FP8 ID／ANS（只回報完成數）；p4 gemma FP8 r1 dev 生成；p6 REF 延遲 | ≈ 3.5 h |
| `dev2`（REF 主機） | p4 其他 build；p5 再量化一致性；p6 REF-S、D-proxy、CPU-proxy | ≈ 4 h |
| `dev3`（REF 主機） | p4 第 3 版 prompt（若用）；其餘 p5／p6 | ≈ 3 h |
| `cpu`（選用，H-2） | 30 題一致性；A／B 延遲（提早停止規則）；CPU 上的 T48 與 TCPU 各 20 題 | ≈ 2 h |
| `l4`（選用，H-2） | 30 題一致性；C 延遲 | ≈ 1 h |
| `sealed`（REF 主機） | p7a E2E build 的封存題 ID／ANS → 本機建證據包 → p7b 生成；需要 Gen1 凍結第 2 部分已 commit | ≈ 2–3 h |

p3 需要 Gate-2 凍結（`eval/results/Gate2_freeze.json`）與 Benchmark-9 出題說明／計畫的 sha256 都已 commit，否則打包時拒絕、p3 不跑。
Benchmark-8 A 部若沒有封存（2026-10-29 現況），p3 對 A 部回報 `not run: part A not sealed`，其餘照跑。

## 模型快取（p0 自動，列出前後清單）

保留：`RedHatAI--gemma-4-26B-A4B-it-FP8-dynamic`、`BAAI--bge-m3`、`mixedbread-ai--mxbai-rerank-large-v2`、`unsloth--embeddinggemma-300m`、
`Qwen--Qwen3-Reranker-8B`（TMAX 列跑完後可刪），以及該 session 要用的 build。其餘刪除。p0 的輸出會列出刪除前後的清單。

## 操作員事項

- **H-1**：每個 session 開機、上面一個指令、關機。最多 boot1、dev2、dev3、sealed 四次（決定 6）。
- **H-2（選用，付費／IT）**：在 ap-northeast-1 開一台 CPU 機器與一台 L4（g6）機器各量一次，或暫時改機型。沒有的話，D 與 CPU 以標示 proxy 的方式在 REF 主機量（taskset 4 vCPU＋cgroup 32 GiB；CPU-proxy：`CUDA_VISIBLE_DEVICES=''`，`CPU_VCPUS` / `CPU_MEM_GIB` 依候選機型），C（L4）標為「未量測」、不可選。
- **H-4**：chat-bot 對打。先只列文件（不送題）：`GEMINI_API_KEY=… python3 chatbot_h2h.py list-store`；文件齊全才 `send`。
- 價格：一律「依 AWS 公開價目表核對」，不使用假設值。

## 尚待核對（開機前）

- 小模型、gemma 4-bit、兩個 GGUF 的 repo／revision／檔案大小／授權：`gen1_host.BUILDS` 目前為 `None`（未核對），未填前這些 build 不會載入。
- llama.cpp 固定版本：`gen1_host.LLAMA_CPP_COMMIT` = v0.8.0 的 commit 8642541b…（2026-10-29 由 GitHub API 讀取；Gemma 4 支援未驗證）。
- C-GGUF（決定 16）：`google/gemma-4-26B-A4B-it-qat-q4_0-gguf` 的 `gemma-4-26B_q4_0-it.gguf`（sha256 3eca3b8f…a51d，下載後由 `gpu_gen1.sh` 核對）。在 L4 上 **T48 跑 CPU、生成器／ID／ANS 跑 GPU**：記憶體表 17.5 GiB／22 GiB（未驗證），合；延遲標「T48 on CPU」（CPU 提早停止規則適用）。dev 生成在 dev2（REF 主機）；`l4` session 跑 30 題一致性（同 key 與 dev2 輸出比對，需 ≥ 28／30）與 p6 延遲。g6.xlarge 主機記憶體（16 GiB）放 T48 是否足夠未驗證。
