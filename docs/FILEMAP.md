# 專案檔案地圖

2026-11-09，操作員核准後於 `tidy` worktree 整理。盤點追查 `demo/server.py`、Reason／Fact、Deploy 的 imports、函式內 imports、shell／subprocess／字串路徑與 pack glob；未讀取 sealed 題目或 `eval/reason1/sheet_dev.jsonl`。

根目錄追蹤檔由 **119 → 78**，其中 `.py/.sh` 由 **106 → 65**。共以 `git mv` 封存 42 檔（41 個原根目錄檔、1 個舊 eval 工具），42 檔內容均逐位元組不變。逐檔搬移表、測試前後比較與封包差異見 [整理報告](briefs/2026-11-09/tidy_report.md)；搬移前的逐檔測試結果見 [tidy_baseline.txt](briefs/2026-11-09/tidy_baseline.txt)。

## 現行根目錄（逐檔保留理由）

### 規範與環境

| 檔案 | 保留理由 |
|---|---|
| `.gitignore` | 排除本機索引、模型、GPU 暫存與可重建快取。 |
| `AGENTS.md` | Codex 工作範圍、禁止事項與交付規則。 |
| `CLAUDE.md` | 專案 session 入口與 milestone／協作規則。 |
| `README.md` | 現行入口、測試命令與早期檢索流程的歷史說明。 |
| `requirements-convert.txt` | requirements-embed.txt 明列的基底 constraints；保留本機 embedding 環境依賴。 |
| `requirements-embed.txt` | 本機檢索與 Deploy embedding／rerank 環境版本。 |
| `requirements-gpu.txt` | 現行 DEMO／Fact pack 與主機 embedding 環境依賴。 |
| `requirements-llm.txt` | 現行 DEMO／Reason／Fact 的 vLLM 主機環境依賴。 |

### 現行程式、設定與操作入口

| 檔案 | 保留理由 |
|---|---|
| `agy_run.sh` | COLLABORATION 現行看圖、出題與備援開發入口；本次未執行。 |
| `answer_check.py` | mvp_answer 使用的 claims 規則檢查；仍引用 generate、g1a、lookup、package2。 |
| `cases.py` | reason 的工程案例載入、產品與條件篩選。 |
| `cli.py` | 現行 retrieve 檢索 CLI；保留人工檢查入口。 |
| `codex_run.sh` | COLLABORATION 現行開發派工入口；綁原工作目錄，本次未執行。 |
| `corpus.json` | 舊檢索／Deploy corpus 設定，且仍列在 DEMO pack。 |
| `demo_down.sh` | 操作員停止展示與通道的入口。 |
| `demo_lib.sh` | demo_up／down／purge 共用通道函式。 |
| `demo_purge.sh` | 操作員展示結束後清理主機的入口。 |
| `demo_switch.py` | 現行展示版本切換、固定版本 pack 與彩排驗證工具。 |
| `demo_switch.sh` | 呼叫 demo_switch_host、watch 與 gpu_demo_rehearsal 的切換入口。 |
| `demo_switch_host.sh` | 切換主機展示版本及回復版本的腳本。 |
| `demo_switch_watch.sh` | 展示切換工作結果取回與完成狀態監看。 |
| `demo_up.sh` | 操作員展示啟動入口，呼叫 demo/install.sh。 |
| `embed.py` | retrieve／gpu／llm1_host／Deploy 共用 embedding 與 rerank 支援。 |
| `errata.json` | mvp_answer 讀取的勘誤設定。 |
| `fact2_gpu.py` | 現行 Fact-2／Fact-4 的請求、回覆與摘要工具。 |
| `fact4_watch.sh` | 現行 Fact-4 工作結果監看與取回入口。 |
| `gen1_sets.py` | answer_check → eval/bv2 共用 normalizer 的間接依賴；只載入設定，不執行舊出題工作。 |
| `g1a.py` | answer_check／generate 仍引用的回答協議支援，不能隨 Generation-1 執行器搬走。 |
| `generate.py` | answer_check／g1a／replies 仍引用的生成協議與重播支援。 |
| `gpu.py` | Demo、mvp3_gpu、embed、Deploy 共用 GPU 分數與 rerank 支援。 |
| `gpu_demo.sh` | demo/install.sh 設定的展示主機服務入口。 |
| `gpu_demo_rehearsal.sh` | demo_switch.sh 仍呼叫的展示彩排父程序。 |
| `gpu_fact2.sh` | 現行 Fact-2 主機 runner。 |
| `gpu_fact4.sh` | 現行 Fact-4 pack、重建索引與主機 runner；本次只檢查程式，未執行工作。 |
| `gpu_pack.sh` | Fact-2／Fact-4 仍使用的 pack 分派入口；舊模式的檔案路徑指向 archive。 |
| `gpu_reason1.sh` | 現行 Reason-1 runner，使用 reason 與 eval/reason1 評分器。 |
| `graph1.py` | reason 的故障圖檢索與索引建置。 |
| `graph1_view.py` | 現行故障圖檢視頁產生工具。 |
| `graph_r.py` | Graph-R 現行離線擴充、建圖與比較工具；線上採用狀態依 milestone。 |
| `graph_r2.py` | Graph-R2 現行抽取結果重建、驗證與比較工具。 |
| `ingest.py` | mvp_index 及 corpus_v3/build.py、verify.py 共用清理、分塊與頁碼處理。 |
| `llm1.py` | llm1_host、gpu、embed、package 及 Deploy 仍引用的模型／路由協議。 |
| `llm1_host.py` | Demo／Reason 的 vLLM 呼叫、模型設定與即時編碼器。 |
| `lookup.py` | answer_check／package2 仍引用的 Lookup-1 相容層，供 Deploy 使用。 |
| `lookup_v3.py` | mvp4／graph1／Graph-R 的 Lookup-2 查表支援與離線建表入口。 |
| `mvp3_gpu.py` | Demo／mvp4 直接引用的 T48 常數、dev 載入及 pack／rerank 入口。 |
| `mvp4.py` | Demo／Reason／Fact 的 claims、證據檢查、引用與回覆格式。 |
| `mvp_answer.py` | demo/server.py 仍引用的答案格式／勘誤支援。 |
| `mvp_index.py` | mvp4／spec_v3／cases 的 corpus_v3 載入與索引支援。 |
| `package.py` | deploy.answer 與 package2 使用的 evidence package。 |
| `package2.py` | answer_check／generate／replies 仍引用的新版 evidence package。 |
| `product_registry.json` | 舊檢索／Deploy 產品設定，且仍列在 DEMO pack。 |
| `reason.py` | Demo 思考模式與 Reason-1 路由、證據、推論與安全檢查。 |
| `reason1_gpu_fetch.sh` | Reason-1 runner 的進度／輸出取回入口。 |
| `reason1_gpu_up.sh` | Reason-1 runner 的主機工作上傳與啟動入口。 |
| `replies.py` | answer_check／generate 仍引用的回覆格式與檢查支援。 |
| `retrieve.py` | Demo／Reason／Fact／Deploy 共用 BM25、dense、融合及 rerank。 |
| `short_refs.json` | retrieve／llm1 的短代號與產品路由設定，列在 pack。 |
| `spec_v3.py` | reason／graph1 的規格表、型號選擇及篩選。 |
| `terminology.json` | retrieve 的詞彙正規化設定，列在 pack。 |
| `tokenizer.py` | retrieve／answer_check 的正規化與斷詞。 |

### 現行根目錄測試

| 檔案 | 保留理由 |
|---|---|
| `test_answer_check.py` | 現行 claims 與回覆檢查的本機測試。 |
| `test_demo_switch.py` | 展示切換／彩排與 mock runner的本機測試。 |
| `test_fact2_gpu.py` | 現行 Fact-2／Fact-4 共用工具的本機測試。 |
| `test_fact4_gpu.py` | 現行 Fact-4 runner 與 pack的本機測試。 |
| `test_graph1.py` | Reason 使用的故障圖的本機測試。 |
| `test_graph_r.py` | 現行 Graph-R 建圖／比較的本機測試。 |
| `test_graph_r2.py` | 現行 Graph-R2 驗證／重建的本機測試。 |
| `test_llm1.py` | 共用模型／路由協議的本機測試。 |
| `test_llm1_host.py` | 現行模型呼叫與主機協議；讀取舊 shell 的路徑已更新的本機測試。 |
| `test_lookup.py` | Deploy 相容查表的本機測試。 |
| `test_mvp4.py` | 現行事實回答檢查的本機測試。 |
| `test_mvp_answer.py` | Demo 答案支援的本機測試。 |
| `test_mvp_index.py` | 現行 corpus/index 切換的本機測試。 |
| `test_package.py` | Deploy evidence package的本機測試。 |
| `test_package2.py` | 新版 evidence package的本機測試。 |
| `test_reason1.py` | 現行 Reason-1 安全與推論的本機測試。 |
| `test_verify_v3.py` | 現行 corpus_v3 清理驗證的本機測試。 |

## 現行資料夾

- `demo/`：現行 HTTP 問答服務、網頁、範例、安裝、parity 與本機測試；`gpu_demo.sh` 提供主機入口。
- `deploy/`：Deploy-1 已完成但暫停的服務支線，保留整個子專案與測試；`search/tiers → retrieve`、`inputs → embed`、`answer → package`，所以共用根模組仍在。
- `corpus_v3/`：現行清理後手冊、文件／產品設定、頁碼／結構／圖註記、`src/`、build／verify／figcheck 與清理流程；本次不搬語料、不重建索引。`figs/`、工作快取的重建仍需原始 PDF。
- `eval/reason1/`、`eval/graph1/`、`eval/fact2/`、`eval/fact3/`、`eval/fact4/`：現行開發／評測工具與結果；整個 eval 不是可任意讀取的題庫。
- `eval/benchmark.py`：retrieve／gpu 共用 benchmark 模組；它原本就在 eval，不是根目錄的 benchmark.py。其餘題目、評分器、舊結果保留原位，僅 `bv10.py` 工具搬到 archive/eval；`eval/bv2.py` 因 answer_check 引用其 normalizer 而保留。
- `llm1_prompts/`、`mvp4_prompts/`：現行模型／事實路線 prompt；`gen1_prompts/` 仍由保留的 generate 讀取，因此保留。
- `corpus_v2/`、`sources/`：舊語料、人工修正、頁碼及審核證據快照；本次不搬。仍有回歸資料與歷史 manifest 綁定路徑。
- `docs/`、`reviews/`：規格、決策、brief、報告與審核原文；保留原有歷史命令文字。
- `gpu_job/`：此 worktree 的封包、暫存及結果，非長期保存保證；本次未建立封包、上傳或取回主機檔案。
- `index/`、`index_mvp/`、`index_mvp3/`、`驅動器手冊/`、`.venv/`：本 worktree 的共享資料 symlink；本次不搬、不重建、不寫入，連結目標未改。
- `tech file/`、`驅動器手冊/` 的原始 PDF／STEP 不可由索引還原；原始來源仍須另存備份。

## 舊階段封存

`archive/` 是歷史紀錄；不是現行 import 路徑。封存程式仍綁定原先目錄、freeze／hash 或歷史資料，不保證直接從 archive 執行。重現完整舊階段請使用對應歷史版本與資料，不替換現行依賴。

| 目錄 | 內容 |
|---|---|
| `archive/Parsing/` | pipeline、qc、convert_pdf；ingest 因現行 corpus_v3 仍引用而留在根目錄。 |
| `archive/GPU-1/` | gpu_boot、gpu_s1–s4、test_gpu1。 |
| `archive/Filter-2/` | gpu_s5a、gpu_s5b、test_filter2。 |
| `archive/LLM-1/` | 舊 gpu_llm1 runner；llm1、llm1_host 仍是現行依賴。 |
| `archive/Generation-1/` | gen1 專用執行器、host／judge／readiness／sealed、live_backend、sealed_replay、chatbot_h2h 與該階段測試。 |
| `archive/MVP-3/`、`archive/MVP-4/`、`archive/HW-1/` | 舊主機量測 runner；共用 mvp3_gpu、mvp4 保留根目錄。 |
| `archive/Reason-1/` | 綁 11/5 日期與絕對路徑的一次性 gpu_stop_when_done；現行 Reason runner 與 up／fetch 保留。 |
| `archive/eval/` | bv10 舊出題工具、BV5–10 與 test_rag 舊階段回歸。題目及結果原路徑保留。 |
| `archive/ADVISER-2026-10-29.md` | 原有協作角色歷史文件，未改。 |

## 測試與 pack

現行 suite 可用同一個命令執行（明列路徑，避免 pytest 走進共享 `.venv` 或封存測試）：

```bash
python3 -m pytest -q test_*.py demo/test_demo.py deploy/tests eval
```

便宜的歷史合成測試另可執行：

```bash
python3 -m pytest -q archive/GPU-1/test_gpu1.py archive/Filter-2/test_filter2.py archive/eval/test_bv5.py
```

BV5 只需 archive/eval/conftest.py 插入 root／eval import 路徑，原測試內容不改。其餘封存測試明列為「archived, not run」於整理報告；不為舊 root 假設、freeze 清單或缺少資料改寫測試。現行測試留在根目錄，因為搬到 tests/ 會使 pack 清單出現非封存檔案的路徑增刪。

一般 pack 無純清單模式，故僅以 AST 取得 CODE／DATA，再展開 glob 比較檔名，未 import runner 或開啟題目。**183 → 151，只有 32 個封存檔案移除，新增 0，其他檔案全保留**；見 [pack diff](briefs/2026-11-09/tidy_pack.diff)。CODE 移除舊 shell 項目，DATA 不改。

`gpu_pack.sh` 的 Fact-2／Fact-4 分派仍在；舊分支只更新到封存路徑，不代表舊 GPU 工作可直接重跑。`gpu.F2_CODE`、`llm1.CODE` 的原路徑是舊 freeze 的 commit 紀錄，`ingest` 的舊 pipeline 修復提示及 `demo_switch.REV` 的固定版本封包亦屬歷史綁定，本次未改判定／freeze 規則。

## DEMO 後整理提案（2026-11-09 執行狀態）

| 提案 | 本次結果 | 確認 |
|---|---|
| 舊 GPU／LLM runner 分階段封存 | 已搬；gpu_pack 因仍分派現行 Fact 工作而保留。 | shell 語法、現行測試、pack 差異。 |
| Generation-1 專用工具封存 | 已搬；generate／g1a／replies 因 answer_check 引用而保留。 | import 閉包與現行 claims／package 測試。 |
| 舊題庫工具及測試封存 | bv10 與舊測試已搬；bv2／gen1_sets 是共用 normalizer 依賴，保留；題目／結果未搬。 | 逐檔基線、可重跑測試與 archived-not-run 清單。 |
| Deploy-1 隔離或歸檔 | 本次保留整個 deploy 與共用依賴。 | 獨立跑 deploy/tests，記錄原有環境失敗。 |
| corpus_v2／sources 快照封存 | 本次不搬，保留證據與歷史相對路徑。 | 未變動。 |
