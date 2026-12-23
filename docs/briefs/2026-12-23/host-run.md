# 主機驗收步驟（2026-12-24 執行）

**狀態：只在筆電用假網站和假模型跑過，寄信的安裝也是；真主機上還沒跑過任何一步。** 全部在筆電的 Git Bash 執行。時間是台灣時間，**主機 21:30 前必須停止**。

**最晚 20:26 開始開機；過了就不開，改天做。最晚 21:15 開始取回（第 6 步）**：排定關機前 5 分鐘（21:25，最多再早 1 分鐘）起，主機不再接受新的 ssh 登入，取不回東西。

## 怎麼執行

- 每一段指令都先 `source` 同一個檔 `eval/sys1/host_env.sh`（設好 `COMMIT`、`H`、`D`、`PY`、`OUT`、`LOG`）。換視窗或換一次工具呼叫，變數就不見了，所以每段都要有這一行。
- 標 **〔背景〕** 的指令要跑好幾分鐘：由 Claude 執行時放背景（`run_in_background`），等它自己結束的通知，再看紀錄檔最後幾行；不要用有 10 分鐘上限的前景執行。
- `demo_up.sh` 印出 `demo: ready` 之前不要中途停掉它。要放棄時：停掉後一定再跑 `bash eval/sys1/demo_up.sh --down`，看到 `demo: the host is stopped`（這時取不到紀錄是正常的）。

## 時間

| 步 | 內容 | 預估分鐘 | 依據 |
|---|---|---|---|
| 1 | 開機、安裝、建帳號、傳測試包 | 12 | 12-21 `up4.log`：開機到可用 8 分；展示帳號由 1 個變 7 個，多約 1 分；建驗收帳號 2 分、測試包 54 MB（傳送時間沒量過）是估計 |
| 1b | 加上寄信：`--redeploy` | 4 | 12-21 `redeploy2.log`：主機上 2.0 分；打包、傳 37 MB、連線約 1 分是估計；寄信的檢查案件幾秒 |
| 2a | probe（50 題＋2 個前題，2 人） | 8 | 12-21 紀錄同一批題、2 題同時：15:12:06–15:19:48，7.7 分（實測） |
| 2b | pairs（60 題，2 人；同一題的三種寫法不會同時問） | 9 | 推算：用 2a 的每題 8.9 秒 × 60；這批題沒有主機計時 |
| 2c | four（同 2a，4 人） | 7 | 推算：run-3156e30 的 44 題，4 人 5.1 分、單人 7.5 分；最多不超過 2a |
| 3 | 看報告、重問沒結果的題 | 3 | 估計；報告本身幾秒 |
| 3b | 用瀏覽器寄一件給真人 | 3 | 估計；查不到的那題在 12-21 是 8.7–9.1 秒 |
| 4 | rronce | 63 題 28；30 題 15 | 推算（`speed-options.md`）：每題約 14＋10 秒，加載入模型約 3 分。向量沿用服務已算好的；沒有沿用到就要先編 1842 個 chunk，另加約 1 分（`gpu_restore_2997be4.sh` 註解的說法，沒有量過） |
| 5 | 整套測試（與第 4 步同時） | 8–24 | `docs/testing/README.md`：另一台機器 `--jobs 3` 8 分、一次一檔 23 分；主機沒量過 |
| 6 | 取回、關機、確認 stopped | 7 | 估計 |

照開始開機的時間選一列，後面的指令用這列的值：

| 最晚開始開機 | `UNTIL`（第 2 步） | 第 4 步最晚開始 | `N` | `LIMIT` |
|---|---|---|---|---|
| 19:52 | 20:39 | 20:39 | 63 | 35m |
| 20:09 | 20:56 | 20:56 | 30 | 18m |
| 20:26 | 21:11 | 不做第 4、5 步 | | |

**第 4 步會停掉服務：一定要等第 2 步的 `accept.py` 印出結束訊息、指令返回，而且第 3b 步做完，才開始**（最後一題最晚在 `UNTIL` 前約 1 分鐘才回來）。時間不夠時先刪第 3b 步。第 4 步開始得比表上晚，就改用下一列；晚於 20:56 就不做。第 4 步的上限到 21:14；第 5 步自己在 21:14 停止。**21:15 不管跑完沒有，都做第 6 步，有什麼取回什麼。**

## 帳號與上限（查過程式，沒有擋住的地方）

- 每日與每分鐘題數：展示服務用 `eval/run2/s5.py` `p_preflight` 寫的 `rate`，每帳號每分鐘、每天各 1,000,000 題，50＋60＋50 題（加 4 個前題）過得去。一般安裝的預設是每分鐘 20、每天 300；要改就改 t48 設定檔的 `rate`（`per_min`、`per_day`）。
- 同一帳號同時題數：程式沒有這個限制。整個服務同時答 4 題、另外排 4 題（`concurrency` 4、`queue_depth` 4），4 人同時不會被拒。**跑的時候不要另外用網頁問問題**，會影響秒數。
- 帳號：`login.txt` 有 `demo`、`demo1`–`demo6`，留給展示的人，一人一個；驗收不用它們，免得展示時左側清單有驗收的題目。第 1 步用既有的 `ensure_user` 建 `accept1`–`accept4`（已存在就換新密碼），密碼只寫到 `accept-login.txt`。

## 0. 開機前

COMMIT 必須已含本分支（主機上要有 `eval/sys1/accept.py`、`demo_host.py` 要有 `demo1`–`demo6`）。

```bash
cd /data/Dexmart/rag && git rev-parse --verify '<要驗收的 commit>^{commit}' >gpu_job/sys1/demo/host-commit && cat gpu_job/sys1/demo/host-commit
```

```bash
source /data/Dexmart/rag/eval/sys1/host_env.sh
aws sts get-caller-identity --profile isaac --query Account --output text >/dev/null && echo 'AWS login ok'     # 過期：操作員執行 aws sso login --profile isaac
bash eval/sys1/demo_up.sh "$COMMIT" --until 21:30 --set DEXRAG_DESK=1 --set DEXRAG_HUMAN_MAIL=1 --dry-run    # 只在筆電檢查；21:00 後會被拒
"$PY" eval/sys1/suite_pack.py "$COMMIT" --to C:/data/tmp/dx/sys1/suite-pack/suite.tgz                         # 第 5 步的測試包，約半分鐘
```

## 1. 開機、建帳號

〔背景〕約 13 分鐘。兩個指令接著跑，1a 沒有就緒就不會跑 1b：

```bash
source /data/Dexmart/rag/eval/sys1/host_env.sh
{ bash eval/sys1/demo_up.sh "$COMMIT" --until 21:30 --set DEXRAG_DESK=1 &&                                    # 1a：先不加寄信
  bash eval/sys1/demo_up.sh --redeploy "$COMMIT" --set DEXRAG_DESK=1 --set DEXRAG_HUMAN_MAIL=1; } >"$LOG" 2>&1  # 1b：加上寄信
```

- 開始後兩分鐘內看一次 `$LOG`：要有 `gpu_up: host pending`。印的是 `AWS has no free host` 就是東京缺貨，腳本每 90 秒重試；**到 20:26 還是缺貨就停掉它**，再跑 `--down` 確認主機是 stopped。
- 結束後看 `$LOG` 最後一行，要是 `demo: the mails (這封信會長這樣): http://127.0.0.1:8812`。

接著建驗收帳號、傳測試包（在問問題之前傳完，免得占用通道、影響秒數）：

```bash
source /data/Dexmart/rag/eval/sys1/host_env.sh
(umask 077; "${H[@]}" 'cd /home/ubuntu/sys1demo/engine && PYTHONUTF8=1 /home/ubuntu/rag/.venv-llm/bin/python eval/sys1/accept.py accounts' >"$D/accept-login.txt")
grep -c '^帳號' "$D/accept-login.txt"     # 要是 4；不要把檔案內容印出來
(cd /data/tmp/dx/sys1/suite-pack && scp -P 2223 -i ~/.ssh/isaac_gpu -o BatchMode=yes suite.tgz suite.tgz.sha256 ubuntu@127.0.0.1:)
"${H[@]}" 'set -e; sha256sum -c suite.tgz.sha256; [ ! -e suite ] || [ -f suite/COMMIT ] || { echo "~/suite is not ours; stop"; exit 1; }; rm -rf suite; mkdir suite; tar xzf suite.tgz -C suite; rm suite.tgz suite.tgz.sha256; cat suite/COMMIT'
```

**為什麼分兩次：** 寄信的安裝（新帳號、防火牆規則、寄信程式）還沒在 Linux 跑過。第一次開機就加的話，失敗時 `demo_up.sh` 會把主機關掉，只能整個重來（先前花的時間，加關機約 1–2 分，再加第 1a 步 8–9 分）。先開好再加，失敗時主機會留著。建帳號與問題都要在 1b 之後做：重新部署會讓所有人登出，版本編號也會變。

**1b 失敗時**（印出 `demo: failed …`，原因在 `gpu_job/sys1/demo/failed.txt`）：同一個 commit、不加寄信，再部署一次〔背景〕：

```bash
source /data/Dexmart/rag/eval/sys1/host_env.sh
bash eval/sys1/demo_up.sh --redeploy "$COMMIT" --set DEXRAG_DESK=1 >>"$LOG" 2>&1
```

這次會先刪掉主機上的 `/etc/dexmart-rag/mail.json`、停掉寄信程式，安裝時就不會再碰寄信的部分。多花 5–9 分（失敗的那次最多約 5 分，其中等檢查案件最多 2.5 分；再部署約 4 分）。之後跳過第 3b 步（省 3 分），其餘照做；趕不上原本那一列的時間就改用下一列。不要在現場修寄信。

第 1b 步會重開通道視窗，因為要多接 8812。

## 2. 問題（約 24 分）

〔背景〕結束時最後一行是 `accept: complete; …`，或說還有題要再跑一次。

```bash
source /data/Dexmart/rag/eval/sys1/host_env.sh
UNTIL=20:39     # 時間表的值
"$PY" eval/sys1/accept.py run --out "$OUT" --until "$UNTIL"
```

- `UNTIL` 前 5 分鐘起不再發新題。
- 中斷、通道斷線（重開：`bash eval/sys1/demo_up.sh --tunnel`；有寄信時會自動再接 8812，依據是筆電上的 `gpu_job/sys1/demo/mail-page`）或最後說有題沒結果：同一條指令再跑一次，只問還沒有結果的題。
- 500 之類的錯誤算結果，不會自動重問；要重問加 `--retry-failed`，原本的錯誤仍留在檔案和報告裡。

## 3. 報告（不需網路，關機後也能做）

```bash
source /data/Dexmart/rag/eval/sys1/host_env.sh
"$PY" eval/sys1/accept.py report --out "$OUT" --old C:/data/Dexmart/rag/gpu_job/sys1/demo/records-20261221-175606
```

關機前先看 `report.md` 最上面的表：缺漏、非 200、內部錯誤。中位數、p95、最大秒數只算 200 的回答，沒算進去的題數在最後一欄。

混題檢查：沒有前題的題目，服務會原樣送回（大小寫、全半形都不改，查過 `demo/server.py` 的 `resolve_followup_question`），所以只要差一個字母就列為可疑。只有接著前題問的 2 題，服務會加上前題；送出的字原樣在裡面才算改寫。

**寄信開關不影響這次比較（2026-12-23 查過程式，也實際比對過）：** 送出的欄位、登入、帳號、題數上限都一樣。12-21 錄下的回答加上 50 題 probe 和 60 題 pairs，連同 4 個另外的句子共 171 題，用假模型在筆電各跑一次開與關：HTTP 狀態、`status`、`route`、`claims`、`question` 全部相同，不同的只有 `text` 和 `sections` 裡的按鈕名稱（「轉人工」改成「寄給真人處理」），`accept.py` 不讀這兩欄。`reply` 只在打招呼、要找真人、事故這三種固定回覆不同，probe 和 pairs 沒有這類題目。

## 3b. 用瀏覽器寄一件給真人（3 分，第 4 步停掉服務之前）

1. 開 `http://127.0.0.1:8810`，用 `login.txt` 的 `demo6` 登入（展示當天不用這個帳號，因為會留下這件案件）。
2. 問「bvp 整顆重幾公斤」（手冊沒有重量，12-21 問 3 次都是查不到）。按「寄給真人處理」。
3. 型號應已填好 **BVP**（大寫，題目維持 bvp）。Email 填 `customer@example.com`，按「預覽」，再按「確認寄出」。
4. 頁面先出現「待寄出」，幾秒內變成「已寄出」。
5. 開 `http://127.0.0.1:8812`，要看到：**只有一封**；主旨有同一個案件編號、`[技術][BVP]` 和題目；「回覆到」是 `customer@example.com`；內容和預覽相同，有問與答。

信只到主機上的假郵件伺服器，不會寄出去。超過 3 分鐘或寄送失敗就記下畫面，直接做第 4 步。

## 4. rronce（重排只算一次，開與關比對）

需要的檔案都在 `demo_up.sh` 傳上去的內容裡，不用另外傳：

| 需要 | 來源 |
|---|---|
| `eval/speed/rronce.py`、`s1_ids.txt`、`eval/v1fast/{cpu_scores,compare_host,pool}.py`、題庫、`corpus_v3` | `engine.tgz`（整個 commit），解在 `/home/ubuntu/sys1demo/engine` |
| `index_mvp3/{chunks,blocks}.jsonl`、`index/*.jsonl` | `index.tgz`，解在同一處 |
| 模型權重 | 主機的 `/home/ubuntu/.cache/huggingface/hub`，`demo_up.sh` 安裝前會檢查 |

`demo_up.sh` 沒有傳 chunk 向量（`index_mvp3/demo_m3_chunks.pt`），但安裝時服務已在主機上算好一份，下面的指令直接複製；`rronce.py` 載入時會核對語料雜湊，不符就自己重算。

查法：照 `demo_up.sh` 的打包方式在筆電解開，`s1_ids.txt` 的 63 題都找得到，`rronce.py host --dry` 用下面這段指令跑完 63 題，結束碼 0（假模型、CPU）。不需要 `cpu_scores.jsonl`。

停掉服務（釋放 GPU）後在背景執行；ssh 斷了也會繼續。**停掉後網頁不能再用**，所以第 2 步要先完成。

```bash
source /data/Dexmart/rag/eval/sys1/host_env.sh
N=63 LIMIT=35m     # 時間表的值；第二列是 N=30 LIMIT=18m
"${H[@]}" "N=$N LIMIT=$LIMIT bash -s" <<'EOF'
set -e
sudo systemctl stop dexmart-rag-worker@L3.service dexmart-rag-vllm.service dexmart-rag-web.service
nvidia-smi --query-gpu=memory.used,memory.total --format=csv
R=/home/ubuntu/sys1demo/rronce
mkdir -p "$R"
cd /home/ubuntu/sys1demo/engine
sudo install -o ubuntu -g ubuntu -m 644 /opt/dexmart-rag/app/index_mvp3/demo_m3_chunks.pt index_mvp3/ || echo 'no stored vectors: rronce encodes the chunks first'
export PYTHONUTF8=1
setsid nohup bash -c "timeout $LIMIT /home/ubuntu/rag/.venv-llm/bin/python eval/speed/rronce.py host --ids $(head -n $N eval/speed/s1_ids.txt | tr '\n' ' ') --out $R/rronce_host.jsonl; echo \"exit \$?\"" </dev/null >"$R/rronce.log" 2>&1 &
EOF
```

看進度（最後一行是 `exit 0`＝每題送給模型的內容都相同、`exit 1`＝有不同或程式出錯，看上面幾行、`exit 124`＝超過 `LIMIT`，已完成的題仍在檔案裡）：

```bash
source /data/Dexmart/rag/eval/sys1/host_env.sh
"${H[@]}" 'wc -l /home/ubuntu/sys1demo/rronce/rronce_host.jsonl; tail -n 6 /home/ubuntu/sys1demo/rronce/rronce.log'
```

## 5. 整套測試（Linux，和第 4 步同時）

第 4 步的指令停掉服務之後才開始：

```bash
source /data/Dexmart/rag/eval/sys1/host_env.sh
"${H[@]}" 'bash suite/suite_host.sh start --until 21:14'
"${H[@]}" 'bash suite/suite_host.sh status'     # 進度；最後一行 `suite: exit 0`＝和基準沒有不同、1＝有不同、2＝索引不符沒有跑
```

**為什麼能同時跑：** rronce 主要用 GPU，服務和 vLLM 已停。測試看不到 GPU，最多用 4 個核心、16 GB 記憶體，CPU 和磁碟都排在後面。g6e.2xlarge 是 8 核、64 GB（依機型規格，沒在主機上量過）；可用記憶體不到 20 GB 時 `suite_host.sh` 不會開始。rronce 比的是送給模型的內容，不受影響；它的秒數可能略受影響，要乾淨的秒數就不要同時跑。

**不會碰到展示服務：** 測試在自己的 systemd 單元裡，網路是隔開的（連不到服務的埠，也連不到外網），沒有 sudo，家目錄唯讀，看不到 `sys1demo`（密碼在那裡）等其他資料夾；`/data` 換成測試包自己的資料夾。到 `--until` 時整個單元一起結束。沒跑完時沒有 `result.json`，已跑完的檔案看 `suite.log` 和 `pytest.log`。

主機缺的東西怎麼補（都不從網路安裝）：

| 缺 | 做法 |
|---|---|
| git repository（主機上只有解開的檔案） | 測試包帶 `COMMIT` 一個 commit 的 `.git`，加上 `test_a2.py` 要比對的舊 commit 35147f9；沒有其他歷史 |
| `run_tests.py` 寫死的 `/data/Dexmart/rag` 和兩個 `.venv` | 單元內把測試包的 `data/` 掛成 `/data`；`.venv` 用主機現有的 `.venv-llm`（Python 3.12）接上，不裝套件 |
| pytest、openpyxl | 測試包帶筆電的純 Python 版本 |
| 索引、`run_tests.py --setup` 的輸入、3 份 `matrix.jsonl`、舊索引兩個模型的 tokenizer | 測試包帶；路徑含 sealed 或 holdout 的檔案一律拒絕打包 |

跑不到的測試（原因是主機缺東西，不是程式壞了）：

| 缺 | 測試 | 確定程度 |
|---|---|---|
| `sentence_transformers`、openvino 和 granite 權重（623 MB，不傳） | `test_tiers.py` 7 個、`test_e2e.py` 5 個、`test_ops.py` 用到真實索引的 2 個（`test_35_rollback…`、`test_35_window_stop…`）會是 failed 或 error | `test_tiers.py` 在筆電擋掉套件時確實如此；其他兩檔依程式碼判斷 |
| node | `test_t48.py`、`test_tickets.py`、`test_phrasing.py` 各 1 個跳過 | 主機有沒有 node 不知道，`suite.log` 開頭會列 |
| node＋Chrome＋playwright-core | `test_page.py` 9 個、`test_fallback.py` 1 個跳過（基準裡本來就沒有） | 同上 |
| pdftotext | `test_verify_v3.py` 7 個失敗 | 同上 |
| openssl | `test_trial_ops.py` 1 個跳過 | 同上 |

主機若連 git 都沒有，`suite_host.sh` 會說明並結束，整個第 5 步不能做。

看結果時注意：基準是 commit 34cfd45、Python 3.14，之後改名或刪掉的測試也會列在「通過的測試消失」（目前已知 50 個，在 `test_reboot.py`、`test_os_users.py`、`test_demo.py`；這是在 Windows 上比的，主機上可能較少）。`test_os_users.py` 在基準是跳過，主機裝了服務，所以會真的跑，只讀不寫。

## 6. 取回、關機（最晚 21:15 開始）

```bash
source /data/Dexmart/rag/eval/sys1/host_env.sh
mkdir -p "$OUT/rronce" "$OUT/suite"
scp -P 2223 -i ~/.ssh/isaac_gpu -o BatchMode=yes 'ubuntu@127.0.0.1:/home/ubuntu/sys1demo/rronce/*' "$OUT/rronce/"
scp -P 2223 -i ~/.ssh/isaac_gpu -o BatchMode=yes 'ubuntu@127.0.0.1:suite/out/*' "$OUT/suite/"
"${H[@]}" 'bash suite/suite_host.sh stop; rm -rf suite'     # 已經結束時會說沒有這個單元，不影響
rm -f "$D/accept-login.txt"
```

〔背景〕取回服務紀錄、關機、等到 stopped：

```bash
source /data/Dexmart/rag/eval/sys1/host_env.sh
bash eval/sys1/demo_up.sh --down >>"$LOG" 2>&1; tail -n 5 "$LOG"
```

沒做第 4、5 步時，兩行 `scp` 會說沒有檔案，不影響關機。取不回的東西仍在主機磁碟上，下次開機再取。要看到 `demo: the host is stopped`。沒看到就照它印的指令再停一次。筆電斷線時，主機自己在 21:30 關機。
