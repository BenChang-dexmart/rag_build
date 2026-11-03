# DEMO-1 Developer Report (`demo/NOTES.md`)

## 1. Files Written

- `demo/server.py` — Single-process stdlib `ThreadingHTTPServer` (`GET /`, `GET /questions`, `POST /ask`) with a `threading.Lock` around model calls, live T48 retrieval + MVP-4 claim verification/rendering, `urllib.request` OpenAI-compatible `/v1/chat/completions` client, and `--replay` mode.
- `demo/static/index.html` — Self-contained projector-friendly Traditional Chinese web interface (no CDN, no external fonts, status badge `回答` / `請客戶補充型號` / `手冊查無`, line-break-preserving reply box, per-claim manual title & page citations with `<details>` expandable quotes, timings, model name, and clickable prepared questions).
- `demo/parity.py` — Dev parity check (spec item 5) comparing live path + replay LLM (`qwen3.6-27b`) against `gpu_job/mvp4_requests.jsonl` and `eval/results/MVP4_dev_run12_answers.jsonl`; prints counts and differing IDs only and writes `demo/parity_result.json`.
- `demo/parity_result.json` — Output of `demo/parity.py` (`150/150` identical chunk lists, `150/150` identical replies).
- `gpu_demo.sh` — GPU-host launcher starting `.venv-llm/bin/vllm serve` (`--max-model-len 24576`, `--gpu-memory-utilization` via `llm1_host.tier_util(tier, total)` or `0.55`, plus `--language-model-only` when set), waiting for `/v1/models`, and launching `demo/server.py --device cuda`.
- `demo/test_demo.py` — Stdlib `unittest` suite covering `ReplayLLM`, `GET /` and `GET /questions`, `POST /ask` on a dev PASS question matching `MVP4_dev_run12_answers.jsonl`, `POST /ask` on a no-product question returning `clarify`, `POST /ask` refusing an over-long (`> 500` chars) question, and `DEMO_REAL=1` real `bge-m3` path test.
- `demo/README.md` — Short Traditional Chinese instructions for running laptop smoke mode and GPU host mode.
- `demo/NOTES.md` — This report.

No files outside `demo/` and `gpu_demo.sh` were modified.

## 2. Commands Run and Results

1. **Unit tests (fast fake encoder/scorer)**:
   ```bash
   python3 -m unittest demo.test_demo
   ```
   Result: `Ran 6 tests in 15.109s — OK (skipped=1)`

2. **Unit tests with real `bge-m3` encoder (`DEMO_REAL=1`)**:
   ```bash
   DEMO_REAL=1 python3 -m unittest demo.test_demo
   ```
   Result: `Ran 6 tests in 41.375s — OK`

3. **Dev parity check (150 dev questions)**:
   ```bash
   DEXRAG_MVP=3 python3 demo/parity.py --device cpu
   ```
   Result:
   ```text
   parity: 150/150 chunk lists identical (1.0000), 150/150 replies identical; chunk_diff_ids=[] reply_diff_ids=[]
   ```
   Wrote `demo/parity_result.json` (`"chunks_identical": 150`, `"chunks_identical_rate": 1.0`, `"routed_chunks_identical": 136`, `"routed_chunks_identical_rate": 1.0`, `"target_met": true`, `"replies_identical": 150`).

4. **Laptop smoke run (`demo/server.py` + two `curl` calls)**:
   ```bash
   DEXRAG_MVP=3 python3 demo/server.py --device cpu --replay gpu_job/mvp4_out/qwen3.6-27b.jsonl
   ```
   Startup output:
   ```text
   ready (26.37s) on http://127.0.0.1:8800
   ```
   - `curl` 1 (dev question `"CANopen 的 SYNC 同步報文 ID 是多少？"`):
     Returned HTTP 200 JSON with `"status": "answer"`, 3 verified claims citing `DEXMART CANopen Communication Manual` (p. 9) and `DEXMART CANopen 說明` (p. 58), `"timings": {"retrieval_s": 0.3326, "llm_s": 0.0, "total_s": 0.4719}`, `"model": "qwen3.6-27b"`.
   - `curl` 2 (no-product question `"請問你們的驅動器高度跟寬度大概幾公分？散熱空間要留多少？"`):
     Returned HTTP 200 JSON with `"status": "clarify"`, `"reply": "請問您使用的是哪一個產品型號（例如 BVP、DEV、EV、M1、OMS、PJI）？確認型號後我再查對應手冊。"`, `"claims": []`, `"timings": {"retrieval_s": 0.0002, "llm_s": 0.0, "total_s": 0.0002}`, `"model": "qwen3.6-27b"`.

5. **Shell syntax check on `gpu_demo.sh`**:
   ```bash
   bash -n gpu_demo.sh
   ```
   Result: exit code `0`.

## 3. CPU Load Time

- `llm1_host.m3_live("cpu")` model weight load alone: `~8.4s`.
- Full `DemoEngine(device="cpu", replay=...)` startup (loading `bge-m3`, 1,850 chunks, BM25 index, dense vectors, stored Colbert/reranker scores, and replay table): **`26.37s`** (`ready (26.37s) on http://127.0.0.1:8800`).
- Per-question CPU retrieval latency with live `bge-m3` query encoding: **`~0.33s`**.

## 4. Anything We Could Not Do / Environment Notes

- **No CUDA GPU on this laptop**: Could not run `gpu_demo.sh` with live `vllm serve` or `--device cuda` here (verified syntax with `bash -n gpu_demo.sh`).
- **`mxbai-rr-large` weights not in local laptop HF cache**: `~/.cache/huggingface/hub/models--mixedbread-ai--mxbai-rerank-large-v2/` on this laptop contains only tokenizer/config files, not `model.safetensors`, and downloading models is forbidden. On `--device cuda` (or whenever weights are present in the cache), `DemoEngine` loads `gpu.scorer("mxbai-rr-large", device)` live; on `--device cpu` when weights are absent offline, `DemoEngine` automatically falls back to the stored `mxbai-rr-large` scores in `index_mvp3/gpu/mxbai-rr-large/scores.jsonl` (and stored chunk vectors/scores in `index_mvp3/embeddings/` while still running `m3_live("cpu")` live on every query).
- **Colbert chunk tensor caching (`index_mvp3/demo_m3_chunks.pt`)**: Encoding all 1,850 chunks with `bge-m3` on CPU takes ~27 minutes, and a padded 3D tensor `(1850, 2117, 1024)` in fp16 would take 7.47 GiB (exceeding laptop RAM). `DemoEngine` therefore uses unpadded per-chunk fp16 tensors (1.66 GiB, bit-identical MaxSim) and caches encoded chunk vectors to `index_mvp3/demo_m3_chunks.pt` on `--device cuda` (or when `DEMO_ENCODE_CHUNKS=1`).
