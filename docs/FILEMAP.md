# 專案檔案地圖

盤點依據：`demo/server.py` 的執行 imports、Reason-1 開關路徑、`mvp3_gpu.py` 的 `CODE`／`DATA` pack 清單、GPU 與 demo shell 腳本、`deploy/` 的 imports，以及測試 imports。特別注意：pack 用 `*.py` 收入根目錄檔案，因此「隨包上傳」不代表「DEMO 執行依賴」。以下不列出或讀取任何 sealed holdout 的內容。

## 現行在用

### DEMO／服務

- `demo/server.py`：HTTP 問答入口、即時 T48 檢索及 MVP-4 回答檢查；由 `gpu_demo.sh` 啟動，使用者透過 `demo_up.sh` 開頁。
- `demo/static/index.html`：聊天頁面；由 `demo/server.py` 提供。
- `demo/questions.json`：頁面範例問題；由 `demo/server.py` 提供給瀏覽器。
- `demo/install.sh`：GPU 主機安裝／更新 DEMO 啟動服務；由 `demo_up.sh` 遠端呼叫。
- `demo/README.md`、`demo/BRIEF.md`、`demo/NOTES.md`：DEMO 操作、規格及已知事項，供維護者與操作員查閱。
- `demo_lib.sh`：共用 AWS／SSM／SSH 通道函式；由 `demo_up.sh`、`demo_down.sh`、`demo_purge.sh` source。
- `demo_up.sh`：開啟主機、上傳 `gpu_job/mvp3_job.tgz`、啟動 DEMO 並開本機頁面；操作員啟動展示時使用。
- `demo_down.sh`：關閉通道及 GPU 主機，保留主機 DEMO 資料；操作員展示暫停時使用。
- `demo_purge.sh`：展示結束後移除主機上的 DEMO 與資料並關機；操作員清理時使用。
- `gpu_demo.sh`：GPU 主機啟動 vLLM 與 `demo/server.py`；由 `demo/install.sh` 設定的主機服務呼叫。
- `llm1_host.py`：模型設定、vLLM 呼叫及 BGE-M3／ColBERT 編碼器；由 `demo/server.py`、Reason-1 推論路徑及 `gpu_demo.sh` 使用。
- `gpu.py`：GPU rerank／分數儲存讀取；由 `demo/server.py` 和 `mvp3_gpu.py` 使用。
- `mvp3_gpu.py`：MVP-3 GPU pack、merge、T48 rerank 常數及 Demo 開發題載入；被 `demo/server.py`、`mvp4.py` 與 GPU pack 流程直接引用。
- `mvp4.py`：MVP-4 claims、證據檢查、引用與回覆格式；由 `demo/server.py` 及 Reason-1 事實路徑使用。
- `requirements-gpu.txt`、`requirements-llm.txt`：GPU／LLM 主機環境依賴；安裝及 pack 主機環境使用。

### 推論 Reason-1

- `reason.py`：Reason-1 路由、證據、推論與安全檢查；由 `demo/server.py` 在 `DEXRAG_REASON=1` 時載入，也由 `gpu_reason1.sh` 執行。
- `cases.py`：工程案例搜尋與產品／條件相關性；由 `reason.py` 使用。
- `spec_v3.py`：讀取 corpus_v3 規格表並提供型號選擇／篩選；由 `reason.py` 使用。
- `index/spec_v3.jsonl`、`index/cases.jsonl`：Reason-1 規格紀錄與核准案例索引；執行時由 `spec_v3.py`、`cases.py` 載入（本機生成索引，不追蹤）。
- `eval/reason1/ai_dev.jsonl`、`eval/reason1/cases_seed.jsonl`：Reason-1 開發題與案例種子；GPU runner 與案例整理流程使用，不是線上請求資料。
- `gpu_reason1.sh`：在操作員控制的 GPU 主機跑 Reason-1 dev 與對照；依賴 `reason.py`、`eval/reason1/score.py`、`eval/reason1/compare.py`。
- `reason1_gpu_up.sh`、`reason1_gpu_fetch.sh`：Reason-1 GPU 主機工作目錄上傳／輸出取回輔助腳本；由操作員配合 `gpu_reason1.sh` 使用。
- `eval/reason1/score.py`、`eval/reason1/compare.py`：Reason-1 結果評分及兩路輸出比較；由 `gpu_reason1.sh` 呼叫。

### 檢索與索引

- `retrieve.py`：BM25、向量／ColBERT、融合、重排及 corpus/index 載入；由 Demo、MVP-4、GPU 與 Deploy 搜尋路徑共用。
- `tokenizer.py`：檢索正規化與斷詞；由 `retrieve.py`、`answer_check.py` 使用。
- `benchmark.py`：檢索基準資料載入與評量工具；由 `retrieve.py`、`gpu.py` 使用。
- `embed.py`：建立及載入 embedding；由 `gpu.py`、索引建置及 Deploy 輸入處理使用。
- `mvp_index.py`：corpus_v3 chunk／頁碼／標題資料載入及索引建置；由 `mvp4.py`、`spec_v3.py`、`cases.py` 使用。
- `corpus_v3/corpus.json`、`corpus_v3/docs.json`、`corpus_v3/product_registry.json`：現行語料清單、文件資訊及產品登錄；由 `mvp_index.py`、MVP GPU pack 使用。
- `index_mvp3/`：DEMO 使用的 corpus_v3 chunks、blocks、report、embedding 與快取；由 `retrieve.py`、`mvp_index.py`、`demo/server.py` 使用。整個資料夾被忽略且可重建，GPU 產生物需另行保留時不可只靠重建。
- `index/lookup_v3.jsonl`：Lookup-2 查表資料；Reason-1 及 MVP-4 對應路徑讀取，為本機產物。
- `product_registry.json`、`terminology.json`、`short_refs.json`、`corpus.json`：現行或歷史檢索的產品、詞彙、短代號和語料設定；DEMO pack 會帶入，部分亦供基準與舊路徑使用。
- `gpu_job/`：GPU job tarball、主機結果及請求暫存；被 `.gitignore` 排除，按各 milestone 產生，不等同長期結果保存。

### 資料轉檔管線

- `pipeline.py`：舊來源文件 manifest、轉換與索引管線控制；重建舊 `index/` 時使用，DEMO 已改用 `corpus_v3`。
- `ingest.py`：舊來源 Markdown 清理／分段與 chunk 輸出；由 `pipeline.py` 使用。
- `convert_pdf.py`：PDF 轉 Markdown 及頁碼／結構資料；由舊 intake 流程使用，不是 DEMO 啟動依賴。
- `qc.py`：舊資料轉檔品質檢查；由舊管線及資料維護者使用。
- `corpus_v3/verify.py`、`corpus_v3/figcheck.py`：檢查 corpus_v3 清理結果與圖文註記；資料清理流程使用。
- `corpus_v3/*.md`、`*.pagemap.json`、`*.sections.json`、`*.figs.json`：清理後原文、頁碼映射、結構與圖註記；DEMO pack 取用其索引來源，語料重新建索引時使用。
- `corpus_v3/figs/`：圖像抽取物；目前被忽略，缺少時需依清理來源／流程重建或重新取回，不可由索引本身還原。

### GPU 主機腳本

- `gpu_boot.sh`：舊 GPU 主機環境啟動設定；GPU-1／早期實驗使用。
- `gpu_mvp3.sh`、`gpu_mvp4.sh`、`gpu_mvp4_sealed.sh`：MVP-3／4 GPU 工作批次；主要是歷史量測入口，`mvp3_gpu.py` 會隨 pack 收入。
- `gpu_hw1.sh`：HW-1 主機規格比較工作入口；為已記錄的比較階段保留。
- `gpu_pack.sh`、`gpu_s1.sh`、`gpu_s2.sh`、`gpu_s3.sh`、`gpu_s4.sh`、`gpu_s5a.sh`、`gpu_s5b.sh`：GPU-1／Filter-2 分階段打包及主機執行腳本；保留重現早期 GPU 實驗。
- `gpu_llm1.sh`、`gpu_gen1.sh`、`gen1_session.sh`、`agy_run.sh`：LLM-1／Generation-1 或 Gemini 輔助工作入口；不屬 11/9 DEMO 啟動鏈。

### 評測

- `gpu_mvp4.sh`、`gpu_mvp4_sealed.sh`：MVP-4 GPU 輸出工作入口；由評測／重現流程使用，非 `demo/server.py` 的直接 import。
- `mvp_answer.py`、`answer_check.py`：答案解析與 claims 規則檢查；供 MVP-4／PH 評測、Deploy 答案準備及其測試使用。
- `package.py`、`package2.py`：舊版及新版 evidence package 組裝／重播；Deploy 答案與多個回歸工具引用，屬 Deploy-1 暫停支線依賴。
- `lookup_v3.py`：Lookup-2 資料抽取／檢查命令；離線建表流程使用。
- `eval/`：開發題、已用回歸題、評分器及歷史結果；檔案逐一受 milestone 與 ignore 規則管理，不能把目錄當成全可讀評測集。

### 測試

- `demo/test_demo.py`：Demo 頁面與本機行為測試；測 `demo/server.py`。
- `test_reason1.py`：Reason-1 安全、證據與推論測試；載入 `reason.py`、`cases.py`、`mvp4.py`、Demo engine 與評分器。
- `test_mvp_answer.py`、`test_answer_check.py`：MVP 回答與 claims 檢查測試；測 `mvp_answer.py`、`answer_check.py`。
- `test_mvp_index.py`、`test_verify_v3.py`：corpus_v3 索引與清理驗證測試；測 `mvp_index.py`、`corpus_v3/verify.py`。
- `test_package.py`、`test_package2.py`、`test_live_backend.py`：套件格式、回放及 live backend 相容性測試；會引用 `package.py`、`package2.py`、`llm1.py`、`retrieve.py`。
- `test_lookup.py`：舊 Lookup-1 查詢測試；不是 Lookup-2 的唯一驗證。
- `test_bv5.py`、`test_bv6.py`、`test_bv7.py`、`test_bv8.py`、`test_bv9.py`、`test_bv10.py`、`test_filter2.py`、`test_gpu1.py`、`test_rag.py`：早期檢索／評測 milestone 測試，供歷史回歸；不全屬 DEMO 測試。
- `test_sealed_guards.py`：sealed 資料路徑防護測試；只檢查防護規則，不代表可讀 sealed 資料。

## 舊階段（保留以重現舊審核）

依 `docs/MILESTONES.md` 階段標題及 `git log` 歷史分組；資料夾中仍有後續共用模組，以下分類是用途，不代表檔案完全無現行引用。

- **Parsing／M1-ING、P1、C1、S4、S5**：`convert_pdf.py`、`ingest.py`、`pipeline.py`、`qc.py`、`cli.py`、`corpus_v2/`、`sources/`；P1 原始轉換與 C1 清理結果仍作舊語料證據保存。
- **BM25／BV0、BV1、BV2、S6–S9、B2、B3、G、Dense-2、Rerank、Gate、BV4／BV5**：`test_rag.py`、`test_bv5.py`–`test_bv10.py`、`test_filter2.py`、`test_gpu1.py`、`gpu_pack.sh`、`gpu_s1.sh`–`gpu_s5b.sh`，以及 `gpu_boot.sh`、`gpu_llm1.sh`；各 milestone 腳本與結果是歷史工具，`retrieve.py`、`embed.py`、`gpu.py` 等被新路徑引用的模組不因此視為可移除。
- **LLM-1／Package-1／Benchmark-8／Generation-1／Lookup-1**：`llm1.py`、`package.py`、`gen1.py`、`gen1_host.py`、`gen1_judge.py`、`gen1_readiness.py`、`gen1_sealed.py`、`gen1_sets.py`、`gen1_session.sh`、`generate.py`、`g1a.py`、`chatbot_h2h.py`、`sealed_replay.py`、`replies.py`、`test_g1a.py`、`test_gen1.py`、`test_gen1_host.py`、`test_generate.py`、`test_llm1.py`、`test_llm1_host.py`；對應歷史審核、結果重播或 Deploy 相容路徑，移動前須追完其引用。
- **MVP-3／MVP-4／Production Hardening**：舊 GPU run、`eval/results/` 與評測命令保存於 milestone 記錄；`mvp3_gpu.py`、`mvp4.py`、`mvp_index.py`、`reason.py` 雖源自這些階段，仍在當前 DEMO／Reason-1 呼叫鏈上。
- **Deploy-1**：整個 `deploy/`、`deploy/install/`、`deploy/tests/` 是完成後暫停的本機服務支線；`docs/MILESTONES.md` 記錄完成狀態，但目前 11/9 DEMO 使用 `demo/server.py`。`deploy/` 的 `search.py`、`tiers.py` 會 import `retrieve.py`，`inputs.py` 會 import `embed.py`；`answer.py` 引用 `package.py`，故這些共用根模組仍有路徑依賴。
- **Spike**：`spike/` 為 2026-10-20 快速原型，整個目錄忽略，不納入現行 DEMO，也無法由正式索引重建其實驗快照。
- **用途未足以判定或跨階段**：`live_backend.py`、`sealed_replay.py`、`replies.py`、`gen1_prompts/`、`llm1_prompts/`、`mvp4_prompts/`、`errata.json`、`requirements-convert.txt`、`requirements-embed.txt`；移動前以 import／prompt 路徑／歷史結果 manifest 再核對，不單憑檔名決定。

## 資料夾

- `corpus_v2/`：MVP-3 前的五份產品手冊清理及中間產物；29 個追蹤檔案。多數 Markdown 可從來源 PDF 轉檔重建，但人工校正、核對與版本記錄不可當成可丟棄快取。
- `corpus_v3/`：現行 27 份韌體文件清理、頁碼／結構／圖註記、驗證程式及清理工作區；主要內容受 Git 追蹤（711 檔），`figs/`、`gates/*/docling.json`、`jobs/` 有忽略產物。文字／索引可重建的前提是來源 PDF 與轉檔規則齊全；原始圖像與人工清理工作成果應保留。
- `sources/`：較早 PJI、CANopen 等原文轉換結果、版本紀錄、QC 與頁碼資料；追蹤保存（573 檔）。可由 PDF 再轉出，但修改軌跡與已審核快照不可無損重建。
- `index/`、`index_mvp/`、`index_mvp3/`：`.gitignore` 排除的本機索引及模型向量／分數。可依各自 corpus 與工具重建；GPU 評測輸出若作為審核證據，需另存並保留 run／設定／版本。
- `eval/`：追蹤的 benchmark 題目、評分器及結果（258 檔）；部分生成回歸集可重跑，歷史原始結果與首次分數不可覆寫。遵守各文件與 milestone 的存取界線，不以目錄存在推定內容可讀。
- `gpu_job/`：`.gitignore` 排除的 GPU 封包、暫存請求與輸出；多可由工具重跑，但若是已記錄評測輸出，需先歸檔，不能視為可再生快取。
- `reviews/`：追蹤的審核原文與歷史決策證據（222 檔）；不可由程式重建，應保留。
- `docs/`：追蹤的規格、操作手冊、milestone、決策與報告（目前 30 個追蹤檔，含子目錄）；屬人工維護的專案紀錄，不可由程式重建。
- `spike/`：忽略的原型程式、題目及舊索引快照；非現行產物，快照不保證可重建。
- `tech file/`：被 `.gitignore` 排除的早期規格 PDF／STEP 原始檔，追蹤數 0；原始來源不可由轉檔輸出還原，需保留外部備份。
- `驅動器手冊/驅動器手冊/`：被 `.gitignore` 排除的工程部完整手冊 PDF，追蹤數 0；是 corpus_v3 來源，非可再生資料，必須保留原檔及備份。
- `deploy/`：Deploy-1 服務程式、systemd 範本與合成資料測試；程式碼受追蹤，`deploy/.venv/` 忽略且可重建。屬已完成但暫停的服務支線。

## DEMO 後整理提案

以下均為 DEMO 後的候選整理；先保留目前路徑到 2026-11-09 DEMO 完成。任何移動 `mvp3_gpu.py` pack 涵蓋檔、GPU 主機腳本或共享根模組的項目，均需操作員核准，並同步修改 pack manifest、部署腳本及文件後才可執行。

| 提案 | 可能破壞的引用／路徑 | 移動後確認命令 | 核准 |
|---|---|---|---|
| 把早期 `gpu_s1.sh`–`gpu_s5b.sh`、`gpu_pack.sh`、`gpu_boot.sh`、`gpu_llm1.sh` 移到 `archive/GPU-1/`、`archive/Filter-2/`、`archive/LLM-1/` | `mvp3_gpu.py` 的 `CODE` glob、腳本內相對路徑、舊 runbook／審核中的命令 | `python3 -m unittest test_gpu1 test_filter2 test_llm1_host` | 需操作員核准 |
| 把 `gen1*`、`g1a.py`、`generate.py`、`chatbot_h2h.py`、Generation-1 專用 `gpu_gen1.sh` 收至 `archive/Generation-1/` | `gpu_mvp3.py` pack 的 `*.py`／`eval/*.py` glob、prompts 與 `eval/results` 讀取路徑、`test_gen1*` imports | `python3 -m unittest test_gen1 test_gen1_host test_g1a test_generate` | 需操作員核准 |
| 把舊題庫測試及工作腳本按 milestone 收至 `archive/eval/`，保留題目／結果原路徑或先固定唯讀引用 | `mvp3_gpu.py` 的 `eval/*.py`、`eval/reason1/*.py` pack glob；評分器 import 路徑及歷史記錄命令 | `python3 -m unittest test_bv5 test_bv6 test_bv7 test_bv8 test_bv9 test_bv10 test_rag` | 需操作員核准 |
| 將 `deploy/` 明確隔離為服務子專案，或延後歸檔；共用根模組不得直接搬走 | `deploy.search`／`tiers` → `retrieve.py`，`deploy.inputs` → `embed.py`，`deploy.answer` → `package.py`；安裝服務單位與 `deploy/.venv` | `deploy/.venv/bin/python -m pytest deploy/tests` | 需操作員核准；先決定是否恢復 Deploy-1 |
| 將已替代的 `corpus_v2/` 及 `sources/` 快照改放 `archive/corpus-v2/`，保留來源／頁碼與審核證據 | 舊 `pipeline.py`／`ingest.py` manifest、`corpus_v2` 測試與歷史索引重建；`mvp3_gpu.py` 目前 pack 仍使用根目錄 `*.py`，但 DATA 讀取 corpus_v3 | `python3 -m unittest test_rag test_mvp_index test_verify_v3` | 需操作員核准 |

目前不提議搬動 `demo/`、`gpu_demo.sh`、`demo_*.sh`、`reason.py`、`mvp3_gpu.py`、`mvp4.py`、`retrieve.py` 或 `corpus_v3/`：DEMO／Reason-1 的直接 import 與 pack 路徑都依賴它們。若日後要改目錄，需先改 `mvp3_gpu.py` 的明確 `CODE`／`DATA` 規則（尤其目前寬泛的 `*.py`），再檢查 `demo/install.sh`、`demo_up.sh` 與 host service 路徑，跑表列回歸命令並重做 DEMO parity。
