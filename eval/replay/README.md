# run2 讀證據模型重放

從 feas1 根目錄執行，每次使用新輸出目錄。`--think on|off` 必填。離線比對 run2 使用 `off`，直接讀取存檔 llm_raw，不發出 HTTP 請求。

```sh
/data/Dexmart/rag/.venv/bin/python -m eval.replay.replay \
  --matrix /data/Dexmart/rag/gpu_job/run2/out/*/matrix.jsonl \
  --think off --dry-check --out /tmp/run2-check
```

模型服務就緒後，替換 served name 和 ID 檔，可執行以下單次重放。

```sh
/data/Dexmart/rag/.venv/bin/python -m eval.replay.replay \
  --matrix /data/Dexmart/rag/gpu_job/run2/out/*/matrix.jsonl \
  --ids /tmp/reader-ids.txt --base-url http://127.0.0.1:8000/v1 \
  --model SERVED_NAME --think off --fact-max-tokens 2000 --s1-max-tokens 4000 \
  --concurrency 16 --out /tmp/run2-reader
```

## 輸入與重建

- `--matrix` 接一或多個檔案，可重複。依輸入順序合併。省略 `--ids` 取全部，亦接受逗號清單或以空白、換行、逗號分隔的文字檔。預設由 worktree 的 run2 題庫依 ID 取得題文，`--questions` 可指定另一份含 id、question 的 JSONL。
- `--index-root` 預設為 `/data/tmp/dx/cand3`，只讀取既有的 `index_mvp3/chunks.jsonl` 和 `index/lookup_v3.jsonl`。對 trace.chunk_ids 的一般段落整批呼叫 `mvp4.widen`，沿用 run2 的 SIBLING 開、TWIN 關。再以 `mvp4.passage` 讀接段內容及 L 開頭的 Lookup 列。保留原順序和重複項，不加入 searched。S1 僅保存最後選出的段落，無法驗證各次原始檢索候選清單。
- 固定 controller 決策，沿用已存的後續步驟結果。若新 fact 需要未存的後續回覆，記錯並跳過。無讀證據呼叫的題目重走原固定回覆。
- `--concurrency` 預設 1，多工以 Linux fork 隔離各題暫時替換的模組狀態，按輸入順序寫入。`--deadline` 為 Unix epoch 秒，逾時未完成的題目記為 not_run。

## 服務與生成額度

服務須支援 Chat Completions、JSON Schema、seed，可用 OPENAI_API_KEY。temperature 和 seed 均為 0。每次請求都明確設定 `chat_template_kwargs.enable_thinking`，on 傳 true，off 傳 false。urllib 將 extra_body 合併到 HTTP JSON 頂層。

單次重放的 `--fact-max-tokens` 和 `--s1-max-tokens` 分別預設為 production 的 2000 和 4000。切換 `--think` 只改模板，單獨重放思考開的組時要明確傳入兩項 16000。整場啟動器會自動套用下表，也會讓 anyOf 冒煙測試使用該組 fact 額度。用 `bash flow1s2_launch.sh --reader --dry-run` 查看指令。

| 組 | 思考 | max-model-len | fact | S1 |
|---|---|---:|---:|---:|
| a0、a2 | off | 24576 | 2000 | 4000 |
| a1、a3 | on | 32768 | 16000 | 16000 |

## 結果

- `matrix.jsonl` 僅寫成功列，保留原欄位，新增 replay_model、think、prompt_sha256。雜湊輸入為 messages 的 UTF-8 JSON（鍵排序、無多餘空白、非 ASCII 不轉義），無呼叫時為 null。dry-check 的 llm_calls 為 0。原始 messages 未存，雜湊可用於不同重放之間的比對。
- `issues.jsonl` 記缺件、錯誤、not_run 及離線不一致。收到 finish_reason=length 時優先記 status=truncated，即使內容可解析。回應或模型內容無法解析為 JSON 物件記 status=parse_error。兩者皆跳過產品後處理，計入 errors，分別累計，不計為 abstain 或 clarify。HTTP context 長度錯誤另計 context_errors。缺件不送模型。錯誤或 ID 未命中會以非零狀態結束。
- 各批 `summary.json` 依輸入上層目錄與 ALL 彙整。dry-check 的 exact 逐字比較最終 reply.reply，reader_exact 限有 llm_raw 的題目，fact_exact 另核對這些題目的 fact.reply。分母保留缺件與錯誤，不正規化。
- 整場每完成一組就更新開發端 `reader1/summary.json`。各組合併兩批的 truncated 與 total，以全部輸入題數為分母。嚴格超過 2% 才加 warning，929 題從 19 題起警告。實際 GPU 結果與 [修正輪離線比對](../../docs/briefs/2026-12-17/reader1-codex.md#修正輪) 分開判讀。

本機 venv 缺 pytest，測試時使用系統現有套件。

```sh
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 PYTHONPATH=/usr/lib/python3/dist-packages \
  /data/Dexmart/rag/.venv/bin/python -m pytest eval/replay -q
```
