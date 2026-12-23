# 主機驗收步驟（2026-12-23，單 3）

**狀態：只在筆電用假網站和假模型跑過；真主機上還沒跑過任何一步。** 全部在筆電的 Git Bash 執行。時間是台灣時間，**主機 21:30 前必須停止**。

## 時間

| 步 | 內容 | 預估分鐘 | 依據 | 最晚開始 |
|---|---|---|---|---|
| 1 | 開機、安裝、建帳號 | 10 | 12-21 `up4.log`：開機到可用 8 分，加建帳號 | 20:10 |
| 2a | probe（50 題＋2 個前題，2 人） | 8 | 12-21 紀錄同一批題、2 題同時：15:12:06–15:19:48，7.7 分（實測） | 20:20 |
| 2b | pairs（60 題，2 人） | 9 | 推算：用 2a 的每題 8.9 秒 × 60；這批題沒有主機計時 | 20:28 |
| 2c | four（同 2a，4 人） | 7 | 推算：run-3156e30 的 44 題，4 人 5.1 分、單人 7.5 分；最多不超過 2a | 20:37 |
| 3 | 報告、看有沒有要重問的題 | 3 | 估計；報告本身幾秒 | 20:45 |
| 4 | rronce（63 題） | 30 | 推算（`speed-options.md`）：每題約 14＋10 秒，加載入模型；指令上限 35 分 | 20:48 |
| 5 | 取回、關機、確認 stopped | 5 | 估計 | 21:23 |
| | 合計 | 約 72 | 2a–2c 共約 24 分 | |

來不及時：20:48 還沒開始第 4 步，就把 `N=63` 改成 `N=30`（約 15 分，最晚 21:05 開始）；再晚就不做第 4 步。

## 帳號與上限（查過程式，沒有擋住的地方）

- 每日與每分鐘題數：展示服務用 `eval/run2/s5.py` `p_preflight` 寫的 `rate`，每帳號每分鐘、每天各 1,000,000 題，50＋60＋50 題（加 4 個前題）過得去。一般安裝的預設是每分鐘 20、每天 300；要改就改 t48 設定檔的 `rate`（`per_min`、`per_day`）。
- 同一帳號同時題數：程式沒有這個限制。整個服務同時答 4 題、另外排 4 題（`concurrency` 4、`queue_depth` 4），4 人同時不會被拒。**跑的時候不要另外用網頁問問題**，會影響秒數。
- 帳號：`login.txt` 只有 `demo` 一個，不夠 4 人用。第 1 步用既有的 `ensure_user` 建 `accept1`–`accept4`（已存在就換新密碼），密碼只寫到 `accept-login.txt`。

## 1. 開機、建帳號

COMMIT 必須已含本分支（主機上要有 `eval/sys1/accept.py`）。

```bash
cd /data/Dexmart/rag
COMMIT=<要驗收的 commit>
bash eval/sys1/demo_up.sh "$COMMIT" --until 21:30 --set DEXRAG_DESK=1

H=(ssh -p 2223 -i ~/.ssh/isaac_gpu -o BatchMode=yes ubuntu@127.0.0.1)
D=/data/Dexmart/rag/gpu_job/sys1/demo
(umask 077; "${H[@]}" 'cd /home/ubuntu/sys1demo/engine && PYTHONUTF8=1 /home/ubuntu/rag/.venv-llm/bin/python eval/sys1/accept.py accounts' >"$D/accept-login.txt")
grep -c '^帳號' "$D/accept-login.txt"     # 要是 4；不要把檔案內容印出來
```

## 2. 問題（約 24 分）

```bash
export PYTHONUTF8=1 PYTHONDONTWRITEBYTECODE=1
PY=/data/Dexmart/rag/.venv/Scripts/python.exe
OUT=C:/data/Dexmart/rag/gpu_job/sys1/demo/accept-20261223
"$PY" eval/sys1/accept.py run --out "$OUT" --until 20:55
```

- 20:50 起不再發新題。要做第 4 步就不要往後延；不做第 4 步可用 `--until 21:20`。
- 中斷、通道斷線（重開：`bash eval/sys1/demo_up.sh --tunnel`）或最後說有題沒結果：同一條指令再跑一次，只問還沒有結果的題。
- 500 之類的錯誤算結果，不會自動重問；要重問加 `--retry-failed`，原本的錯誤仍留在檔案和報告裡。

## 3. 報告（不需網路，關機後也能做）

```bash
"$PY" eval/sys1/accept.py report --out "$OUT" --old C:/data/Dexmart/rag/gpu_job/sys1/demo/records-20261221-175606
```

關機前先看 `report.md` 最上面的表：缺漏、非 200、內部錯誤。

## 4. rronce（重排只算一次，開與關比對）

需要的檔案都在 `demo_up.sh` 傳上去的內容裡，不用另外傳：

| 需要 | 來源 |
|---|---|
| `eval/speed/rronce.py`、`s1_ids.txt`、`eval/v1fast/{cpu_scores,compare_host,pool}.py`、題庫、`corpus_v3` | `engine.tgz`（整個 commit），解在 `/home/ubuntu/sys1demo/engine` |
| `index_mvp3/{chunks,blocks}.jsonl`、`index/*.jsonl` | `index.tgz`，解在同一處 |
| 模型權重 | 主機的 `/home/ubuntu/.cache/huggingface/hub`，`demo_up.sh` 安裝前會檢查 |

查法：照 `demo_up.sh` 的打包方式在筆電解開，`s1_ids.txt` 的 63 題都找得到，`rronce.py host --dry` 用下面這段指令跑完 63 題，結束碼 0（假模型、CPU）。不需要 `cpu_scores.jsonl`。

停掉服務（釋放 GPU）後在背景執行；ssh 斷了也會繼續。**停掉後網頁不能再用**，所以第 2 步要先完成。

```bash
"${H[@]}" bash -s <<'EOF'
set -e
N=63
sudo systemctl stop dexmart-rag-worker@L3.service dexmart-rag-vllm.service dexmart-rag-web.service
nvidia-smi --query-gpu=memory.used,memory.total --format=csv
R=/home/ubuntu/sys1demo/rronce
mkdir -p "$R"
cd /home/ubuntu/sys1demo/engine
export PYTHONUTF8=1
setsid nohup bash -c "timeout 35m /home/ubuntu/rag/.venv-llm/bin/python eval/speed/rronce.py host --ids $(head -n $N eval/speed/s1_ids.txt | tr '\n' ' ') --out $R/rronce_host.jsonl; echo \"exit \$?\"" </dev/null >"$R/rronce.log" 2>&1 &
EOF
```

看進度（最後一行是 `exit 0`＝每題送給模型的內容都相同、`exit 1`＝有不同或程式出錯，看上面幾行、`exit 124`＝超過 35 分，已完成的題仍在檔案裡）：

```bash
"${H[@]}" 'wc -l /home/ubuntu/sys1demo/rronce/rronce_host.jsonl; tail -n 6 /home/ubuntu/sys1demo/rronce/rronce.log'
```

取回（一定要在關機前）：

```bash
mkdir -p "$OUT/rronce"
scp -P 2223 -i ~/.ssh/isaac_gpu -o BatchMode=yes 'ubuntu@127.0.0.1:/home/ubuntu/sys1demo/rronce/*' "$OUT/rronce/"
```

## 5. 關機

```bash
bash eval/sys1/demo_up.sh --down     # 取回服務紀錄、關機、等到 stopped
rm -f "$D/accept-login.txt"
```

要看到 `demo: the host is stopped`。沒看到就照它印的指令再停一次。筆電斷線時，主機自己在 21:30 關機。
