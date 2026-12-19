# G5 開機：同一組設定、預檢、延遲

工作單：`docs/briefs/2026-12-19/release-fp8.md`。以下除非註明「實測」，都是在 CPU 上離線檢查或由舊紀錄推算；**這一版還沒有在真的 GPU 主機上跑過。**

## 1. 模型與參數的唯一來源

`deploy/config.py` 的 `SERVICE_MODEL`（現在是 `qwen3.8-27b-fp8`）、`SERVICE_TIER_GB`、`MAX_MODEL_LEN`、`MAX_NUM_SEQS` 與 `vllm_args()`；模型的 repo 與 revision 在 `llm1_host.py` 的 `MODELS`。

- **換模型只改 `SERVICE_MODEL` 一行**；模型不在 `MODELS` 裡時，先加一筆。int4（`qwen3.6-27b-int4`）仍在，改回去就是回滾。換模型後要重算第 3 節。
- 會跟著變的：`gpu_prod1.py`、`eval/run2/s5.py`、`gpu_flow1.sh`（`--e2e`、`--g5`，也包含舊的 gate 與 run 模式）、`gpu_demo.sh` 的預設值、`cloudtrial/pack.py`（模型檔不是這個模型就拒絕打包）。
- T48 的 `model_name` 原本沒有寫在任何一個版控檔裡：`deploy/config.py` 留 `None`（必填），實際值來自 `gpu_prod1.py`／`s5.py` 產生的設定檔，或操作員給的 `--t48-config`。
- 還寫著 int4、這次不能改的：`demo_up.sh`（預設值）、`demo/install.sh` 的呼叫方式、`demo_switch_host.sh`，以及舊的 `gpu_reader.sh`、`gpu_e1.sh`、`gpu_reason1.sh`。

## 2. 參數對照（重放量測時 vs 服務）

| 參數 | 重放（e1，FP8 的品質數字來自這裡） | T48 服務、`--e2e`、`--g5` | 相同 |
|---|---|---|---|
| 模型、revision | Qwen/Qwen3.8-27B-FP8 @ c3a462cc | 同左 | 是 |
| max-model-len | 24576 | 24576 | 是 |
| 查值 max_tokens | 2000 | 2000 | 是 |
| S1 max_tokens | 4000 | 4000 | 是 |
| temperature／seed／思考 | 0／0／關 | 0／0／關 | 是 |
| 輸出格式 | json_schema | json_schema | 是 |
| max-num-seqs | 16 | 8 | 否 |
| GPU 記憶體比例 | 0.92 | tier 45（約 0.73） | 否 |
| 同時請求數 | 16 | 1（服務一次處理一題） | 否 |
| HTTP 逾時 | 600 秒 | 180 秒 | 否 |
| 輸出被截斷時 | 記成錯誤 | 沒有檢查；解析失敗就變成拒答或反問 | 否 |
| 控制器呼叫（2000 tokens） | 沒有跑 | 有跑 | **FP8 從未量過** |

- 前三項「否」不改變要求的內容，但併發不同時，輸出可能有極小的數值差異。
- 截斷：e1 的 929 列裡截斷 0、解析失敗 0（實測）。要讓服務也把截斷記下來，必須改 `demo/server.py`，它不在可改清單，所以沒有動。

## 3. GPU 記憶體（由舊紀錄推算，主機上未驗證）

L40S 可用 45,456 MiB。

| 項目 | MiB |
|---|---|
| vLLM 的配額：45×10⁹ bytes − 9.5 GiB | 約 33,188 |
| vLLM 配額以外的用量 | 約 639 |
| bge-m3 與重排序模型（run3 峰值） | 約 9,492 |
| 開機基線 | 約 1,099 |
| 合計 | 約 44,418 |
| **餘裕** | **約 1,038（1.0 GiB）** |

- **實測（主機 2026-12-19 17:47）：tier 45 起不來**——KV 只剩 1.65 GiB，一個滿長度請求要 1.82。改 tier 45.5：配額 32.88 GiB，KV 約 2.1 GiB（約 1.15 個滿長度請求），整卡餘裕估約 0.6 GiB，檢索模型同卡仍待實測。下面是改之前的推算：
- vLLM 配額內：32.41 GiB − 權重 27.94 − 其他約 1.6 = KV 約 2.87 GiB，約 40k tokens，約 1.6 個滿長度請求。服務一次一題，夠用。
- tier 48 合計約 46,957 MiB，放不下；tier 44 的 KV 只剩約 1.1 個請求。因此選 45。
- 不夠時：KV 放不下，vLLM 起不來，任何題都還沒送就關機；檢索模型放不下，預檢沒有結果，判不過並關機，封存題不會送出。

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
3. `--e2e`：再跑 113 題，然後 S5 演練與負載（經 T48 服務、`auto`），最後加 4 分鐘單一使用者負載。單一使用者 p95 對 15 秒只報告、不判定。
4. `--g5`：只上傳 `/data/gate5-sealed/facts.jsonl`；本機不讀內容，主機上只檢查格式並印題數。結果只放 `/data/gate5-sealed/run/`。

輸出：各列 `matrix.jsonl`（每題總時間、檢索、LLM、控制器選擇）、`provenance.json`（commit、模型 revision、索引 sha、清單 sha、所有 `DEXRAG_` 變數）、`preflight/verdict.json`、`latency.json`、`s5/`。

## 5. 時間與費用

每題 17 秒是推算：run2 用 int4 實測平均 10.2 秒，LLM 部分按 FP8 的較慢倍率（1.56 到 1.88）放大。費用以 g6e.2xlarge 每小時 US$3.2517 計，不含開機等待。

| 模式 | 算式 | 分鐘 | 費用 | 最晚開始工作（21:00 停） |
|---|---|---|---|---|
| `--e2e` | 180×17 秒 + 20 + S5 50 | 121 | 約 US$6.6 | 18:59 |
| `--g5` | 467×17 秒 + 20 | 153 | 約 US$8.3 | 18:27 |
| `--value` | 見第 7 節 | 65–125 | 約 US$3.5–6.8 | — |

兩者都在 240 分鐘上限內，不需要提高併發。**同一個推算得到的單題 p95 約 39–44 秒，超過 15 秒**；要以 `--e2e` 的實測為準。

## 6. 指令

先 commit（乾跑也要求工作樹乾淨）。先乾跑，再開主機，再正式跑：

```bash
cd /data/tmp/dx/h1
FLOW1_REPO=/data/tmp/dx/h1 bash flow1s2_launch.sh --upd1 --gpu1 --e2e --dry-run
bash /data/Dexmart/rag/gpu_up.sh
FLOW1_REPO=/data/tmp/dx/h1 bash flow1s2_launch.sh --upd1 --gpu1 --e2e 21:00 240
```

```bash
cd /data/tmp/dx/h1
FLOW1_REPO=/data/tmp/dx/h1 bash flow1s2_launch.sh --upd1 --gpu1 --g5 --dry-run
bash /data/Dexmart/rag/gpu_up.sh
FLOW1_REPO=/data/tmp/dx/h1 bash flow1s2_launch.sh --upd1 --gpu1 --g5 21:00 240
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

| 測試 | 改之前 | 改之後 |
|---|---|---|
| `eval/flow1` | 153 通過 | 160 通過 |
| `deploy` | 20 失敗、199 通過、4 錯誤 | 20 失敗、200 通過、4 錯誤（失敗名單相同） |
| `eval/run2/test_s5.py`＋`test_llm1_host.py` | 7 失敗、39 通過 | 7 失敗、39 通過（名單相同） |
| `eval/replay`＋`eval/h1`＋`eval/g5` | 未跑 | 61 通過（含新增 8 個） |

- 兩個乾跑在臨時複本（先 commit）通過；`--g5` 用 400 題假檔。
- 改掉的舊測試：`test_drill_asks_use_the_mode_with_the_two_second_budget` 原本檢查演練以 `general` 模式發問；服務在 `DEXRAG_HR=1` 時只收 `auto`，所以改為檢查 `auto` 的 2 秒演練時限。`test_prod1_job.py` 的 GPU 需求由 38147 改為 42915 MiB（tier 40 改 45）。

未驗證：

1. GPU 記憶體、vLLM 以 tier 45 啟動、FP8 的控制器與端到端時間：都要等 `--e2e`。
2. **重新檢索的 chunk_ids 是否等於存檔：離線無法確認。** 索引沒有存向量，本機也沒有 bge-m3 與重排序模型的權重。能確認的只有索引 sha 與存檔那次相同。
3. 主機上的 FP8 權重是否還在：e1 下載過；現在的工作以離線模式啟動，不在就起不來並關機。
4. 主機剩餘磁碟：UNKNOWN。v1 要 25 GiB、v2 要 45 GiB，不足就跳過該組。
5. 真實內容的 `cloudtrial` 打包：`pack.sh` 被 CAN guard 擋下（它把 `${1:0:1}` 當成變數程式名），沒有繞過。打包與檢查的測試（假 repo）通過。
