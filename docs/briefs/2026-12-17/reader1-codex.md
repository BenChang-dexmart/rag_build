# Reader1 本機驗收（feas1，4fd4f2f）

## PM 啟動

在 gpu_up.sh 成功、2222 通道就緒後執行這一行。以前景執行到取回完成，請保留終端機。

```bash
cd /data/tmp/dx/feas1 && bash flow1s2_launch.sh --reader 21:00 300
```

台灣當日 21:00 與啟動後 300 分鐘取較早者。要保留完整時段，請在 16:00 前啟動。主機工作目錄為新建的 /home/ubuntu/reader1，拒絕覆寫。若目錄已存在且沒有 DONE，視為已有工作，回傳 3，原工作負責關機。PM 可先在同一目錄執行 `bash flow1s2_launch.sh --reader --dry-run`，不連主機。

## 修改及 dry-run

- `flow1s2_launch.sh` 僅在首參數 --reader 時轉交新檔 `gpu_reader.sh`。獨立腳本讓既有 gpu_flow1.sh 的檢索引擎、matrix.py、封存上傳與單一取回目的地維持原狀。reader 只需存檔、兩個索引、四次模型服務和分流取回。
- `gpu_reader.sh` 打包 HEAD 的程式、題庫和必要資源，另帶工作樹 replay.py、reader.py 和啟動腳本。上傳 run2 的 15 個 matrix 共 729 列，cand3 兩個索引 SHA-256 逐一核對 15 份 provenance，主機再驗證封包及索引。沒有上傳 Gate-3 檔案。
- `eval/replay/reader.py` 依序啟動 a0／a1 的 Lorbus/Qwen3.6-27B-int4-AutoRound（h.MODELS，c3aea2d531678621989e5e2db034e32b22536e79）及 a2／a3 的 Qwen/Qwen3.8-27B-FP8（背景下載時解析 HF commit，兩組共用）。各模型先 off 再 on。根目錄低於 40 GiB 則略過 FP8，未刪除模型。下載程序單獨解除 HF 離線模式，有 hf_transfer 就啟用。
- dry-run 列出 4 條 serve、8 條 replay。每組 seed 0、16 sequences、0.92、24576，先用 eval/run3/probe.py 的 request、valid 送一題 anyOf，以各組 enable_thinking 執行。冒煙失敗記 failed 後換組。思考開的重放若收到可辨識的 HTTP 400 context 長度錯誤，保存 attempt24576，該組改 32768 重跑並記錄。
- `eval/replay/replay.py` 支援 --concurrency（預設 1）、--deadline（epoch 秒）及 --questions。採 Linux fork 隔離各題的暫時模組替換，依輸入順序寫檔，未改 prompt 重建及後處理。每組先跑主機 /home/ubuntu/gate4/out/g3_facts/matrix.jsonl 的 200 題，題文沿用 gate4 啟動腳本留在主機的 /home/ubuntu/gate4/sealed/facts.jsonl，再跑 run2。未完成列寫 issues.jsonl 的 status=not_run，summary.json 另計，不計 abstain。未開始或跳過的組也建立 not_run 清單，原因看 provenance.json。
- 每 10 秒輪詢。主機 g3/（含 driver、vLLM 日誌）只回到 /data/gate4-sealed/run/reader/，dev/ 回到 /data/Dexmart/rag/gpu_job/reader1/。各目的地下有 a0 到 a3 的 replay/。開發端每組另有 gpumem.csv 和 provenance.json，記錄 repo、revision、commit SHA、可取得的 HF 快取權重 SHA-256、vLLM 版本、各次設定、完成題數／兩批重放分鐘、wall_s 最近秩 p50／p95、每 5 秒採樣峰值 MiB。DONE 是驅動程序退出碼，個別組的失敗或略過須另看 status。
- 預留 75 秒收尾。主機 EXIT 寫 DONE，等最終 rsync 成功的 FETCHED，最多等 150 秒且受硬截止限制，再 sudo shutdown -h now，失敗改 poweroff。上傳前另設主機 systemd 關機計時器。通道中斷仍會關機，未取回結果留主機磁碟。
- 新增 `eval/replay/test_reader.py` 及本報告。未改產品、其他模式及索引，未 commit。

## 本機結果

venv 本身缺 pytest，照既有 replay README 引用系統套件。未開 GPU、未呼叫 AWS、未讀本機封存資料。沙盒封鎖 TCP 和 socketpair 傳送，stub 以記憶體承載 HTTPConnection 和 BaseHTTPRequestHandler 的 HTTP 位元流。未實測 SSH、HF、vLLM 或關機。

```bash
export PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 PYTHONPATH=/usr/lib/python3/dist-packages
/data/Dexmart/rag/.venv/bin/python -m pytest eval/replay -q
DEXRAG_MVP=3 HF_HUB_OFFLINE=1 /data/Dexmart/rag/.venv/bin/python -m pytest --assert=plain -q --ignore=deploy --ignore=archive -k 'not deploy' --tb=line --continue-on-collection-errors
bash -n flow1s2_launch.sh && bash -n gpu_reader.sh
```

- 先寫測試，未實作時兩項均失敗。完成後 replay **10 passed**。20 題同 stub，在測試固定時鐘後並行 1 與 4 的 matrix.jsonl 逐位元一致。正式執行保留實測時間，at、wall_s、timings 會變動。過期 20 題全部 not_run。四組模擬使用合成輸入，替代模型程序與 GPU，第二組冒煙失敗後其餘組仍執行。
- 實際封包本機解壓，兩個索引校驗通過，anyOf 存在。解包後並行 4、工作樹並行 16 的 run2 dry-check 都為 **727/729**，有模型呼叫的題目 **715/717**，missing 0，errors 0。這是存檔重放忠實度，a0 真機能否重現仍待量測。
- 改前、改後一般非 deploy 指令（--ignore=deploy -k 'not deploy' --tb=no）均在收集階段出現相同 15 個錯誤。另依既有 result.md 的完整非 deploy 指令繼續跑，對照組排除新 test_reader.py，通過 705 → 708，兩次均 121 failed、47 errors、3 skipped、628 subtests passed。逐項比對 FAILED 和 ERROR 名稱，**新增清單空，消失清單空**，與 [原有失敗清單](../../../eval/replay/result.md) 相同。既有環境缺 index、index_mvp3 和測試資料，另有權限、套件與斷言錯誤。
- bash -n 兩檔通過。未安裝 shellcheck。--upd1 --gpu1 搭配 --run3 或 --gate4 的 dry-run 前後各自 cmp 相同。兩者均在 HEAD 未追蹤 eval/flow1/cand2_index.json 處拒絕，無法驗證拒絕後的輸出。

## 排程估計和風險

下表速率是排程假設，沒有 L40S 實測。每組含 200 + 729 題。

|組|思考|題數 ÷ 題/分|分鐘|
|---|---|---|---|
|a0|關|929 ÷ 30|31.0|
|a1|開|929 ÷ 15|61.9|
|a2|關|929 ÷ 24|38.7|
|a3|開|929 ÷ 12|77.4|

共 3716 題約 209 分，另估每組啟動和冒煙 5 分，共 229 分。剩餘約 71 分供上傳、未重疊下載、長度重試及收尾。若扣除 20 分啟動與 75 秒收尾，全場至少需平均 13.34 題/分。

主機既有 vLLM 對 Qwen3.8 架構、FP8、language-model-only、思考模板與 anyOf 的支援未驗證。16 並行的 KV cache 容量及實際吞吐待測。沿用 fact／S1 的 2000／4000 生成上限，思考消耗輸出額度造成的截斷不等於 context 長度錯誤。Gate-3 題文與矩陣須仍在主機，現場未確認。若主機突然斷電、程序被強殺或傳輸逾時，最後的 not_run 清單或取回結果可不完整。

## 修正輪

本節更新前文的接段、思考額度、長度重試與離線驗收結果。PM 啟動指令不變。本輪只修改 `eval/replay/{replay.py,reader.py,test_replay.py,test_reader.py,README.md}` 和本報告。參數由 reader.py 組裝，無需改 shell 或產品程式。

| Reviewer 發現 | 修正 | 測試 |
|---|---|---|
| 截斷或 JSON 解析錯誤進入後處理 | 先查 finish_reason，length 優先記 truncated，即使內容為合法 JSON。模型內容必須能解析為 JSON 物件。解析失敗記 parse_error。兩者皆以 RuntimeError 子類越過 S1 的例外回退，寫入 issues.jsonl 的 status，各自統計並納入 errors，不進 matrix 或產品後處理。 | `test_invalid_completion` 在 fact、S1 各測合法 JSON 被截斷、殘缺 JSON 被截斷、正常結束但解析失敗，並禁止進入 mvp4.answer。 |
| 未指定思考模式 | argparse 強制要求 --think on 或 off，包含 dry-check。HTTP 請求一律明示 chat_template_kwargs.enable_thinking 布林值。 | `test_think_required`、`test_reader`、`test_wire`、`test_order_and_deadline` |
| 存檔缺少接段 ID | 將非 Lookup 的命中段落整批送入既有 mvp4.widen，固定 run2 的 SIBLING 開與 TWIN 關，再依原順序呼叫 mvp4.passage，保留 L 列與重複項。 | `test_widen_reads_next_chunk_once` 驗證接段文字進入 messages，下一段已列出時不再接段。 |
| 共用上限改寫兩條路徑 | 移除 --max-tokens，分別使用 --fact-max-tokens、--s1-max-tokens。單獨執行預設取 mvp4.MAX_TOKENS 和 infer_scope.S1_MAX_TOKENS。 | `test_token_budgets` 覆蓋兩條路徑的預設值和不同自訂值，`test_plan` 核對四組參數。 |

### 離線比對

```bash
/data/Dexmart/rag/.venv/bin/python -m eval.replay.replay \
  --matrix /data/Dexmart/rag/gpu_job/run2/out/*/matrix.jsonl \
  --think off --dry-check --concurrency 4 --out "$(mktemp -d)"
```

最終回覆逐字相同 **729/729**（前次 727/729）。有 llm_raw 的最終回覆及 fact.reply 各 **717/717**。missing、errors、truncated、parse_error 均 0，issues.jsonl 空白。與上輪重放逐列比較，25 題的 prompt_sha256 改變，其中 dp-024、ds2-004 的回覆修正，其餘 23 題回覆不變。所有列的原始 chunk_ids 都保留。另用實際打包清單解壓後以並行 16 重跑，兩個索引 SHA-256 驗證通過，729 題 ID、prompt_sha256、fact.reply 及最終回覆與並行 4 一致。存檔沒有原始 messages 或 finish_reason，這些數字只驗證重建後的回覆。

### 四組命令與告警

`bash flow1s2_launch.sh --reader --dry-run` 印出 4 條 serve、8 條 replay。每組先 g3 再 run2，並行 16。思考開直接使用 32768，已移除先試 24576 再重跑的分支。

| 組 | 思考 | max-model-len | fact 與 anyOf 冒煙 | S1 |
|---|---|---:|---:|---:|
| a0、a2 | off | 24576 | 2000 | 4000 |
| a1、a3 | on | 32768 | 16000 | 16000 |

每組結束更新開發端 `/data/Dexmart/rag/gpu_job/reader1/summary.json`。分母取兩批輸入總題數，truncated × 100 > total × 2 才寫 warning。929 題的門檻為 19 題。`test_group_warning` 核對剛好 2% 和超過 2%，`test_session_stub` 模擬 a1 冒煙失敗、a2 截斷造成非零退出並寫入告警、a3 繼續成功。未開 GPU 或呼叫 AWS，未讀本機封存資料。思考開的新上限對真機耗時和顯存的影響仍待量測，前文速率僅供排程參考。

### 修正輪測試結果

沿用上文 pytest 環境和非 deploy 指令。先寫測試，實作前 replay 為 15 failed、8 passed，修正後 **23 passed**。非 deploy 通過數由 708 增為 721，前後各 121 failed、47 errors、3 skipped、628 subtests passed。逐項比較 pytest 列出的 FAILED、ERROR 名稱，新增清單為空，消失清單為空。既有失敗項目見 [原清單](../../../eval/replay/result.md)。
