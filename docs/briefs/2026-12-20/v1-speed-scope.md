Brief format: /data/Dexmart/rag/docs/CODEX_BRIEF.md
（實作：Claude Opus 5.5 agent，操作員 2026-12-19「先不要派功給codex用claude 5.5 opus」。驗收由另一位 reviewer。）

GOAL: 上線版只查表：推論、計算、選型一律不跑後續步驟，改轉人工（PLAN 9.20）；並把「問題沒寫產品」的檢索從約 14 秒降到 5 秒以下，且送給模型的證據不變。為什麼：開發場 g4d-018 走診斷路線 432 秒、超過服務 240 秒時限；超過 30 秒的題大多是沒寫產品的題（`gpu_job/e2e/out/`）。

FILES:
- worktree `/data/tmp/dx/v1fast`，分支 `v1fast`，起點 beb4f2a。`/data/tmp/dx/h1` 正在做 GPU 量測，完全不要碰。
- A 部分改：`flow.py`（`ask`）、`test_flow.py`。
- B 部分改：`infer_scope.py`（`s1_passages`）、`demo/server.py`（`retrieve_chunks_for_products`、`_retrieve_routed_chunks`）、`retrieve.py` 的 `Reranked` 只在必要時加參數；新增 `eval/v1fast/pool.py` 與測試。
- 若有程式釘住上述檔案的 hash，列出來並照既有做法更新。
- 只讀：`/data/Dexmart/rag/gpu_job/e2e/out/{e2e,preflight}/matrix.jsonl`、`/data/Dexmart/rag/gpu_job/run2/out/*/matrix.jsonl`（開發題）。

ACCEPTANCE:
A（PM 已決定，照做）：
1. `DEXRAG_HR=1` 且控制器選 selection／sizing／diagnosis（含 alarm_lookup 規則觸發的 diagnosis）時，不呼叫 `reason.ask_live`：
   - fact 是 answer：保留原回覆，加 `HANDOFF_LINE`，`flow.next` 記為 `handoff`（工單才會建立，見 `deploy/tickets.py:54`），`flow.reason` 保留原選擇。
   - fact 是 clarify：原樣保留反問，`flow.next` 記 `ask_product`。
   - fact 是 abstain：沿用 fact 回覆（它已寫「建議轉給工程部確認」），`flow.next` 記 `handoff`。
   `DEXRAG_HR` 沒設時行為完全不變。不新增環境變數。
2. 先寫會失敗的測試，涵蓋上面三種狀態乘三種選擇、HR 沒設時不變、`ask_live` 呼叫次數為 0。
3. 用開發場 180 題存檔的 fact 回覆與控制器選擇重放 `flow.ask`（`fact=`、`ctl=`）：回覆文字改變的只能是 g4d-018，列出所有變動題號。
B：
4. 先量再改。用 CPU 數出一題沒寫產品的題要跑幾次檢索、幾次編碼、幾組重排序配對，寫進結果檔。
5. 完全相同的重複計算（同一問題的 bge-m3 編碼、ColBERT 分數）只算一次。
6. 縮小每個產品系列送重排序的候選數（協定那一次維持 48，因為它要分出多個系列章節）。依據：每個系列最後只留前 2 段。`eval/v1fast/pool.py` 對所有會走到 S1 的開發題，算出現在留下的每一段在該系列融合排序中的名次；選最小的 N（候選 8、12、16、24、32），使**全部**題目留下的段落都在前 N 名內，證明留下的段落與順序不變。要留意 `widen`、`exact`、分組、去重、字數上限的影響，逐項說明為什麼不變。沒有一個 N 能全部不變時，回報每個 N 影響的題號，不要自行放寬。
7. CPU 上沒有 `DEMO_ENCODE_CHUNKS=1` 時 ColBERT 會用存檔分數或 0，不能當證明；說明你的 ColBERT 與重排序分數從哪裡來。拿不到的分數就寫「需在主機上量」，並提供一支主機上可直接跑的新舊對照腳本（同一程序內先舊後新，逐題比對送給模型的 messages 是否逐位元組相同，並印耗時）。
8. 既有非 deploy 測試改動前後的失敗清單相同：`/data/Dexmart/rag/.venv/bin/python -m pytest -q --ignore=deploy`；deploy 測試也跑，列前後差異。

CONSTRAINTS:
- 手冊 PDF 唯一來源 `/data/Dexmart/rag/驅動器手冊2/驅動器手冊/`；`corpus_v3/src` 與 PDF 不同時以 PDF 為準。
- 只在 `/data/tmp/dx/v1fast` 改；不要改主目錄與其他 worktree；不 push、不合併、不 commit（PM 代為 commit）。
- 不得讀 `/data/*-sealed`。不開 GPU、不碰 AWS、不連 127.0.0.1:2222。
- 指令 guard 不接受程式名稱來自變數，寫 `/data/Dexmart/rag/.venv/bin/python` 全路徑。
- `index/`、`index_mvp3/` 若是 symlink 不要改。
- 不改提示詞、模型參數、核對規則、門檻。不為了湊數字放寬比對。
- 不加執行緒、鎖、佇列；同時服務多人的問題不在這張單內。
- 電腦晚上 10 點關機；長工作要能中斷後重跑。

DELIVER: `/data/tmp/dx/v1fast/eval/v1fast/result.md`（中文：改了什麼、A3 變動題號、B4 計數、B6 各 N 的結果表、未驗證項目）。最後回覆 150 字內：A 測試結果、變動題號、選定的 N 與證明範圍、預估檢索秒數（標明是估計）、測試新增失敗數。
