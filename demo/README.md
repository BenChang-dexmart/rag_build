# DEMO-1 客服問答展示系統

本目錄提供 `index_mvp3/` 的單機展示網頁與 HTTP 服務（T48 即時檢索 + MVP-4 引證檢查與回答）。

## 1. 筆電端測試模式（CPU + Replay）

在無 GPU 的筆電上，可使用 `--device cpu` 搭配已儲存的 `qwen3.6-27b` 開發集輸出進行離線測試：

```bash
DEXRAG_MVP=3 python3 demo/server.py --device cpu --replay gpu_job/mvp4_out_run12/qwen3.6-27b.jsonl
```

啟動並印出 `ready` 後，於瀏覽器開啟 `http://127.0.0.1:8800`，或使用 `curl` 測試：

```bash
# 1) 開發集問題（回傳引證回答）
curl -s http://127.0.0.1:8800/ask \
  -H 'Content-Type: application/json' \
  -d '{"question":"CANopen 的 SYNC 同步報文 ID 是多少？"}'

# 2) 未指定產品型號的問題（回傳請客戶補充型號）
curl -s http://127.0.0.1:8800/ask \
  -H 'Content-Type: application/json' \
  -d '{"question":"請問你們的驅動器高度跟寬度大概幾公分？散熱空間要留多少？"}'
```

執行單元測試與開發集一致性檢查（Parity Check）：

```bash
python3 -m unittest demo.test_demo
DEXRAG_MVP=3 python3 demo/parity.py --device cpu
```

## 2. GPU 主機端正式執行（vLLM + CUDA）

於解壓後的任務目錄（`/workspace/job`，已完成 `gpu_setup.sh`）執行：

```bash
# 預設保留約 45% VRAM (u=0.55) 供 bge-m3 與 mxbai-rr-large 使用
bash gpu_demo.sh qwen3.6-27b

# 若指定硬體層級（例如模擬 48 GB 卡），會自動由 llm1_host.tier_util 計算比例
bash gpu_demo.sh qwen3.6-27b 48
```

在操作端筆電建立 SSH 通道後，即可於筆電瀏覽器開啟 `http://127.0.0.1:8800`：

```bash
ssh -L 8800:127.0.0.1:8800 <gpu-host>
```

若需自訂網頁上的預設範例問題按鈕，可建立 `demo/questions.json`（格式為字串陣列 `["問題一", "問題二"]`）。
