# G5 開機：同一組設定、預檢、延遲

工作單：`docs/briefs/2026-12-19/release-fp8.md`、`docs/briefs/2026-12-20/release-int4.md`。除非註明「實測」，以下都是在 CPU 上離線檢查或由舊紀錄推算；**INT4 這一版還沒有在真的 GPU 主機上跑過 `--e2e`。**

## 1. 模型與參數的唯一來源

`deploy/config.py` 的 `SERVICE_MODEL`（現在是 `qwen3.8-27b-int4`）、`TIER_GB`（每個模型自己的 tier）、`MAX_MODEL_LEN`、`MAX_NUM_SEQS` 與 `vllm_args()`。模型的 repo、revision 與自己的啟動參數（`engine`）在 `llm1_host.py` 的 `MODELS`。

- **回滾只改一行**：`SERVICE_MODEL = "qwen3.8-27b-fp8"`。tier 會跟著回到 45.5，vLLM 參數與 cc84c7d 逐字相同（有測試）。
- 換成別的模型：`MODELS` 加一筆、`TIER_GB` 加一個數字（沒加就在載入時報錯），並重算第 3 節。
- `--kv-cache-dtype bfloat16` 只寫在 `MODELS` 的 INT4 那一筆，由 `serve_flags()` 轉成參數。少了它，vLLM 在沒有 `nvcc` 的主機上起不來。`eval/replay/reader.py` 另有一份，是當時重放的紀錄，有測試確認兩份相同。
- 四條路徑送給 vLLM 的參數，各有測試：

| 路徑 | 測試 |
|---|---|
| 服務的 `/etc/dexmart-rag-vllm.env`（`s5.py` 與 `gpu_prod1.py` 產生的設定檔，經 `install.sh` 那一行寫出） | `deploy/tests/test_service_model.py` `test_the_service_env_file` |
| `--e2e`、`--g5`（`gpu_flow1.sh`） | `eval/flow1/test_job.py` `test_e2e_and_g5_start_vllm_with_the_arguments_of_the_service_model` |
| DEMO（`gpu_demo.sh`） | `deploy/tests/test_service_model.py` `test_gpu_demo` |

- 會跟著變的：`gpu_prod1.py`、`eval/run2/s5.py`、`gpu_flow1.sh`（`--e2e`、`--g5`，也包含舊的 gate 與 run 模式）、`gpu_demo.sh` 的預設值、`cloudtrial/pack.py`（模型檔不是這個模型就拒絕打包）。
- T48 的 `model_name` 原本沒有寫在任何一個版控檔裡：`deploy/config.py` 留 `None`（必填），實際值來自 `gpu_prod1.py`／`s5.py` 產生的設定檔，或操作員給的 `--t48-config`。
- 還寫著舊 int4（`qwen3.6-27b-int4`）、沒有改的：`demo_up.sh`（預設值）、`demo/install.sh` 的呼叫方式、`demo_switch_host.sh`，以及舊的 `gpu_reader.sh`、`gpu_e1.sh`、`gpu_reason1.sh`。

## 2. 參數對照（重放量測時 vs 服務）

| 參數 | 重放（value-v1b，INT4 的品質數字來自這裡） | T48 服務、`--e2e`、`--g5` | 相同 |
|---|---|---|---|
| 模型、revision | RedHatAI/Qwen3.8-27B-INT4 @ 23af0959 | 同左 | 是 |
| KV 快取型別 | bfloat16 | 同左 | 是 |
| max-model-len | 24576 | 24576 | 是 |
| 查值 max_tokens | 2000 | 3500（2026-12-24 起，`mvp4.MAX_TOKENS`；之前 2000） | 否 |
| S1 max_tokens | 4000 | 4000 | 是 |
| temperature／seed／思考 | 0／0／關 | 0／0／關 | 是 |
| 輸出格式 | json_schema | json_schema | 是 |
| max-num-seqs | 16 | 8 | 否 |
| GPU 記憶體比例 | 0.92 | tier 40（0.6252） | 否 |
| 同時請求數 | 16 | 1（服務一次處理一題） | 否 |
| HTTP 逾時 | 600 秒 | 180 秒 | 否 |
| 輸出被截斷時 | 記成錯誤 | 沒有檢查；解析失敗就變成拒答或反問 | 否 |
| 控制器呼叫（2000 tokens） | 沒有跑 | 有跑 | **INT4 從未量過** |

- 前三項「否」不改變要求的內容，但併發不同時，輸出可能有極小的數值差異。
- 截斷：value-v1b 的 729 列裡截斷 0、解析失敗 0、錯誤 1（實測，`v1/provenance.json`）。要讓服務也把截斷記下來，必須改 `demo/server.py`，它不在可改清單，所以沒有動。

## 3. GPU 記憶體：INT4 用 tier 40

整卡 46,068 MiB（nvidia-smi）；torch 看到 45,456 MiB（44.39 GiB）。

**vLLM 配額**（`tier_util`）：40×10⁹ bytes − 9.5 GiB = 27.75 GiB = 28,419 MiB，比例 0.6252。

**KV**

| 項目 | 數字 | 性質 |
|---|---|---|
| 權重 | 16.5 GiB | 實測，`value-v1b/logs/v1/vllm.log` |
| 一個 24,576 token 的請求 | 21.39 GiB ÷ 11.76 = 1.82 GiB | 實測，同上（289,091 tokens） |
| 4 個滿長度請求 | 7.27 GiB | 推算 |
| 配額內的其他用量，保守 | 44.39×0.92 − 16.5 − 21.39 = 2.95 GiB | 實測，同上，但當時同時 16 題 |
| 配額內的其他用量，同時 8 題 | 44.39×0.6252 − 16.5 − 10.49 = 0.76 GiB | 實測，run3，tier 40，舊模型 Qwen3.6 INT4（權重同為 16.5 GiB） |
| **KV，保守** | **27.75 − 16.5 − 2.95 = 8.30 GiB，約 4.6 個滿長度請求** | 推算 |
| KV，較可能 | 27.75 − 16.5 − 0.76 = 10.49 GiB，約 5.8 個 | 推算 |

**整卡**

| 項目 | MiB | 性質 |
|---|---|---|
| 開機基線 | 1,099 | 實測 |
| vLLM 配額 | 28,419 | 推算 |
| vLLM 配額以外 | 639 | 舊紀錄（FP8，比例 0.92） |
| 檢索模型峰值 | 44,865 − 34,874 = 9,991 | 實測，12-19 `--e2e`：全程峰值減去 vLLM 就緒、檢索未載入時 |
| 合計 | 40,148 | 推算 |
| **餘裕** | **46,068 − 40,148 = 5,920（5.8 GiB）** | 推算，目標 3 GiB |

- 對照（實測）：run2 與 run3 同樣是 tier 40、權重 16.5 GiB，整卡峰值 39,669 與 39,649 MiB，餘裕約 6,399 MiB。
- 若以 torch 看得到的 45,456 MiB 計，餘裕是 5,308 MiB（5.2 GiB）。
- 12-19 那場整卡接近用滿，檢索模型的峰值可能受卡的大小限制；tier 40 之下的實際值待 `--e2e`。
- FP8 回滾用 tier 45.5（實測，12-19）：比例 0.7406，KV 4.33 GiB，約 2.4 個滿長度請求，整卡餘裕約 1.2 GiB。tier 45 當時起不來。

## 4. 流程

`eval/g5/session.py` 抽題與檢查（種子 20261219）；`preflight.jsonl` 67 題、`e2e.jsonl` 113 題，都是開發題。

1. 上傳前在本機比對 `DEXRAG_` 變數；主機上、vLLM 啟動前再比對模型與全部變數。和 T48 不同（少一個、多一個、值不同）就拒絕並關機。
2. 先跑預檢：

| 組 | 題數 | 過關線 |
|---|---|---|
| A 應轉人工 | 30 | 轉人工 ≥ 27 |
| B 應直接回答 | 30 | 轉人工 ≤ 1 |
| C K1 | 7 | 實際作答 ≥ 4（轉人工、反問都不算） |

   任一條不過，或有題目沒有結果，`--g5` 其他題都不送並關機；`--e2e` 只有開發題，記錄後繼續。每次開機都重跑預檢，舊的移開。K1 題先從 A、B 的題池拿掉，67 題不重複。
3. `--e2e`：再跑 113 題，然後 S5 演練與負載（經 T48 服務、`auto`），再加 4 分鐘單一使用者負載，最後是 GPU OOM 演練。
4. `--g5`：只上傳 `/data/gate5-sealed/facts.jsonl`；本機不讀內容，主機上只檢查格式並印題數。結果只放 `/data/gate5-sealed/run/`。

S5 的兩列（`eval/run2/s5.py`）：

- **單人速度（p95 ≤30 秒）**：依 `load/result.json` 的 `single_user` 判。p95 只算 HTTP 200 的題，所以只要有一題沒有回 200 就是 FAIL；沒量到是 UNTESTED。15 秒只印數字。「併發與穩定性」照舊。用 12-19 的存檔重放：新列 FAIL（41.3 秒），整體狀態碼 1。
- **GPU OOM**：先重啟 worker，再由另一個行程占住 GPU 剩餘記憶體（留 64 MiB），發一題，釋放，再發另一題。
  - PASS 要同時成立：worker 自己的紀錄裡，那一題期間真的出現 `CUDA out of memory`；客戶收到固定的錯誤或忙線訊息，沒有 traceback；下一題回 200；worker 與 vLLM 的 PID 不變，或 systemd 的 `NRestarts` 有增加。
  - 沒有逼出 OOM 時是 UNTESTED，不會是 PASS。有 OOM 卻仍然作答是 FAIL。
  - 占用行程在 `finally` 結束；`s5.py` 被強制終止時它的 stdin 會關閉，它自己退出；另有 420 秒上限。
  - 離線只用假件測過流程，**真的 OOM 待主機**。
- 「重開機後恢復」仍是 UNTESTED，所以 S5 的整體狀態碼目前一定是 1，要看各列。

輸出：各列 `matrix.jsonl`（每題總時間、檢索、LLM、控制器選擇）、`provenance.json`（commit、模型 revision、索引 sha、清單 sha、所有 `DEXRAG_` 變數）、`preflight/verdict.json`、`latency.json`、`s5/`。

## 5. 時間與費用

每題 17 秒沿用 FP8 的估計，對 INT4 應偏保守（同時 16 題的重放，INT4 每分鐘 18.6 題，FP8 13.9 題）。費用以 g6e.2xlarge 每小時 US$3.2517 計，不含開機等待。

| 模式 | 算式 | 分鐘 | 費用 | 最晚開始工作（21:00 停） |
|---|---|---|---|---|
| `--e2e` | 180×17 秒 + 20 + S5 53 | 124 | 約 US$6.7 | 18:56 |
| `--g5` | 467×17 秒 + 20 | 153 | 約 US$8.3 | 18:27 |
| `--value` | 見第 7 節 | 65–125 | 約 US$3.5–6.8 | — |

兩者都在 240 分鐘上限內。參考（實測）：12-19 的 FP8 `--e2e` 從 18:00 跑到 19:38，共 98 分，那時還沒有 OOM 演練（估 3 分）。INT4 的單人 p95 還沒量，要以這次 `--e2e` 為準。

## 6. 指令

先 commit（乾跑也要求工作樹乾淨）。先乾跑，再開主機，再正式跑：

```bash
cd /data/tmp/dx/v1fast
FLOW1_REPO=/data/tmp/dx/v1fast bash flow1s2_launch.sh --upd1 --gpu1 --e2e --dry-run
bash /data/Dexmart/rag/gpu_up.sh
FLOW1_REPO=/data/tmp/dx/v1fast bash flow1s2_launch.sh --upd1 --gpu1 --e2e 21:00 240
```

```bash
cd /data/tmp/dx/v1fast
FLOW1_REPO=/data/tmp/dx/v1fast bash flow1s2_launch.sh --upd1 --gpu1 --g5 --dry-run
bash /data/Dexmart/rag/gpu_up.sh
FLOW1_REPO=/data/tmp/dx/v1fast bash flow1s2_launch.sh --upd1 --gpu1 --g5 21:00 240
```

工作結束、失敗或拒絕都會自己關機；仍要確認主機狀態是 stopped。

## 7. 性價比重放（`gpu_value.sh`）

規格：`docs/briefs/2026-12-19/model-value-spec.md`。只重放 run 2 的開發題，不送、不讀、不寫任何封存檔。結果在 `/data/Dexmart/rag/gpu_job/value/`（啟動與安裝紀錄在其中的 `logs/`）。

- v1 `RedHatAI/Qwen3.8-27B-INT4`，用現有的 `.venv-llm`；v2 `openbmb/MiniCPM5-15B-A2.5B-GPTQ`，用新建的 `/home/ubuntu/value/.venv-v2`（vLLM 0.35.0）。任一組安裝、下載、啟動或格式檢查失敗，只記錄並跳過該組。
- v1 沿用 `--language-model-only`；v2 是否需要其他啟動參數：UNKNOWN，所以沒有加。
- 時間：v1 約 40–57 分（FP8 實測每分鐘 13.9 題，舊 int4 每分鐘 20.6 題，另加載入約 5 分）；v2 的速度 UNKNOWN，以 25–68 分估。
- v2 的安裝與下載和 v1 同時進行，可能稍微影響 v1 前幾分鐘的速度。

單獨跑：

```bash
bash gpu_value.sh --dry-run
bash gpu_value.sh 21:00 130
```

**和 `--e2e` 共用一次開機：現在做不到。** 兩個工作結束時都會自己關機，合併就要改其中一個的關機路徑，這由 PM 決定，我沒有改。若合併，合計約 200–260 分、US$11–14，主機要在 16:30 前開好。分兩次開機：先 `--e2e`，再 `--value`，多付一次開機時間。

## 8. 測試與未驗證

範圍：`eval/flow1`、`eval/run2`、`eval/g5`、`eval/replay`、`eval/h1`、`test_llm1_host.py`、`test_demo_switch.py`、`deploy/tests`。用 `deploy/.venv` 的 Python（有 fastapi）載入系統 pytest，`DEXRAG_MVP=3`。`DEXRAG_TEST_TMP` 要指到 git 樹以外：現在 `/data/tmp/.git` 存在，用預設位置會多出一百多個失敗。

| | 失敗 | 錯誤 | 通過 |
|---|---|---|---|
| 改之前（cc84c7d） | 27 | 4 | 524 |
| 改之後 | 27 | 4 | 541 |

失敗與錯誤的名單相同（同一份最終程式全跑一次）。

改掉的舊測試：

- S5 多了 3 分鐘：e2e 估計 121 改 124，gate4 估計 67 改 70，以及由它們算出的開機時刻。
- GPU 需求：43,392 改 38,147 MiB（tier 45.5 改 40）。
- `test_s5.py`：GPU OOM 由「沒有檢查」改為演練；單一使用者多記 `requests`。

乾跑：`--e2e` 與 `--g5`（400 題假檔）在臨時複本通過，沒有任何 ssh、scp、aws 呼叫。

未驗證：

1. INT4 在 tier 40、同時 8 題下的啟動、KV 與整卡用量：要等 `--e2e`。
2. INT4 的控制器、端到端時間與單人 p95。
3. 真的 CUDA OOM。有可能 worker 手上的快取夠用而沒有 OOM，那一列就會是 UNTESTED。
4. 主機上的 INT4 權重是否還在：12-20 下載過。工作以離線模式啟動，不在就起不來並關機。
5. 重新檢索的 chunk_ids 是否等於存檔：離線無法確認，本機沒有重排序模型的權重。
6. 主機剩餘磁碟。
7. 重開機後恢復：這次不做。
8. 真實內容的 `cloudtrial` 打包：沒有跑；打包測試（假 repo）通過。打包只核對模型與 revision，不核對操作員給的 `--t48-config` 有沒有 `--kv-cache-dtype`；用 S5 產生的設定檔就會有，少了 vLLM 會直接起不來。
