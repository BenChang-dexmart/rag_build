# Update-1 結果（2026-11-23，claude_2 子 agent）

## A. 合併（本機離線）

- 合併 commit：`584000d`（父 80bf868 ＋ flow1 3e6b90b）。我把合併暫存（無文字衝突）時，PM 的並行 commit 把它一起提交，訊息只寫審核檔；內容就是合併結果，沒有改寫歷史。後續修正 `8cf3b52`。
- 合併檢查：`mvp4.py` 保留 `with_printed`／`opened`／`printed_pages_of`（`[原印]`、`[截圖印]`、`[依新版規格書]`）；flow1 的 `claim_notices` 重構併入。`reason.py` 後續步驟的手冊引文仍走 `mvp4.check`。`retrieve.py`、`lookup_v3.py` 只有 master 改過。`docs/TASKS.md` 只有 master 改過；`docs/MILESTONES.md` 兩邊都保留（Flow-1 段用 flow1 版）。
- 期望值更新：
  - mvp4 自我檢查：4061h 改為 `4601h[原印 4061h]`，兩種寫法都不出提示。另外 bvp-ss-zh p4 新版印 `0 - 5 V or 0 - 10 V`，這個舊期望值也一起改。
  - `test_conflict_count`：81 → **76**。brief 寫 77，但 38af7cb（R5 R6）又少一列：8c83e81 80、e8c6c8e 77、38af7cb 76。
- 測試：逐檔各跑兩種環境（不設與設 `DEXRAG_MVP=3`）；檔內註明用 unittest 的就用 unittest。合併樹上失敗的，都在 master 80bf868 或 flow1 原樹單獨重跑確認原本就失敗，沒有因合併才失敗的：
  - `eval/fact3/test_fact3.py` 12 個：master 也是 12，新語料造成；flow1 舊語料只失敗 1 個。
  - `eval/fact4/test_tools.py::test_current_corpus_counts`：三棵樹都失敗。
  - `deploy/tests/test_prod1_job.py` fix4 launcher：三棵樹都失敗。
  - `deploy/tests/test_app.py::test_2_web_process_imports_no_torch_or_openvino`：基準樹失敗 13–14 個。
  - `deploy/tests/test_t48.py` r2／r5：基準也錯。`test_11` 只在有 `deploy/.venv`（含 torch）的樹會跑；它失敗是因為儲存的 m3-colbert 分數屬於舊 chunks，GPU 重建後才會好。
  - `demo/test_demo.py::test_ask_dev_pass_question_matches_run12`：基準樹在 mvp3 環境無法收集，合併樹 21/22。
  - `test_lookup` 封存路徑：已知，不動。
- 全過的：test_mvp4 40、test_flow 18、eval/flow1/test_flow1（unittest）全過、test_job 29、test_reason1、test_graph1 40、test_graph_r 107、test_graph_r2、test_mvp_index 6、test_verify_v3 13、test_answer_check 41、test_package2 19、test_mvp_answer 10、eval/test_check_mvp_questions 7/7。
- 開發題 gold（新 src）：mvp3_dev 150 PASS、ai_dev 108/108、dev_g3 36/36、dev_g4 30/30、dev_g5 21/21。

| 題 | 舊 → 新（答案值都沒變） |
|---|---|
| mvp3-064 | dev-um-zh p7「建議 20~30 mm 折彎半徑」→「建議20~30 mm折彎半徑」 |
| mvp3-107 | bvp-ss-zh p4 `\| CN4 \| 7 \| XH1+ \| 24V; 2.4kΩ \|`、`\| CN4 \| 5 \| XH1- \|  \|` → `\| 7 \| XH1+ \| 24V；2.4kΩ \|`、`\| 5 \| XH1- \|  \|`（新版在 CN4 Pin 表） |
| mvp3-186 | lc1-com p11 的列改成從「SERVO-ON 為 OFF 且 01-10 為 1 或 2…」開始（新版斷列位置不同） |
| g3d-019 | bvp-ss-zh p4 表格列 → 「DC 電源輸入 (+ / -) — Main Contactor — Power Fuse（130A規格…35A 190A規格…50A）」 |
| g4d-022 | 同頁「…35A; 190A…」→「…35A 190A…」 |
| g5d-007 | dev-com-zh p22「0: 上電即」→「0:上電即」 |
| g5d-011 | dev-com-zh 06-18 列 p27 → **p26**（整列在 p26，引文改成整列） |

## B. GPU 第 1 場：未開機（找不到可原樣沿用的啟動方式，依說明停下）

- 主機沒開，GPU 時數 0。
- Flow-1 開發題啟動器（`flow1s2_launch.sh` → `gpu_flow1.sh` → `matrix.py`）：
  1. `matrix.py pack` 的 `chunks_sha256` 取自 `gpu_job/demo_2997be4/index_proof.json`，是舊的 1850 段（66c766a7…）。新 chunks 是 1874 段（545b6609…）。主機端 `verify` 遇到不同的 chunks 會拒跑，而且啟動器刻意不給 `--allow-diff`。
  2. 主機引擎把 `engine/index_mvp3`、`engine/index` 連到 `/home/ubuntu/rag`，也就是 2997be4 舊樹（舊 graph1／spec／lookup）。照原樣跑，不是拒跑，就是量到舊語料。
  3. `--flow` 會略過 Complete-1（`session(flow_only)`），所以這條路量不到 Complete-1。參考版 flow2 一定會一起跑，不改程式關不掉。
- MVP3 建索引（`mvp3_gpu.py pack` → `gpu_mvp3.sh` → `merge`）：
  1. `gpu_mvp3.sh`、`gpu_boot.sh` 在 9430d69 已移到 `archive/`，不在 pack 的 CODE 清單裡。
  2. 上次是在 SSM shell 手動執行（GPU-RUNBOOK「MVP3」）。它解壓到 `~/rag`，也就是 Flow-1／Prod-1 連結的安裝樹，第 7 步還會清空它；而且不會自己關機。
- 已知事實：CUDA 上的 `DemoEngine` 會即時編碼 chunks（bge-m3＋colbert），也即時重排；`gpu_flow1.sh` 設 `DEXRAG_ROUTE=rule`。所以開發題回歸只需要主機上有新的 `index_mvp3`（chunks／blocks／report）和 `index/*.jsonl`，不讀儲存的向量、重排或產品辨識結果。兩半互相獨立。
- 最小改動提案（待 PM 決定；Fable 審過才開機）：
  1. 新 index proof：記 545b6609 與 1874 段，讓 pack 寫進 manifest。
  2. 啟動器加一個選項：上傳 `index_mvp3/{chunks,blocks}.jsonl`、`report.json` 和 `index/{graph1,spec_v3,lookup_v3,cases}.jsonl`，放到獨立目錄 `/home/ubuntu/upd1/`，`engine/index*` 改連到那裡，不動 `/home/ubuntu/rag`。
  3. 建索引的工作放回 pack，在獨立根目錄執行，用 `gpu_flow1.sh` 的 trap 自己關機；或者排在 matrix 之前，同一個工作跑。
  4. Complete-1 要另外加一段執行（目前只有非 flow 的 session 會跑）。
  估計：建索引約 1–1.5 h（runbook MVP3）、開發題約 1.0 h（11-11 flow1s2）。

## 數字對照

GPU 沒跑，所以沒有新數字。基準（MILESTONES Flow-1 step 2，採用版＝v2＋item 13 規則，舊語料）：dev150 strict 149、hazard 0/0/0、情境 ok 124／129；ai_dev、dev_g3/4/5 各組分數 UNKNOWN（只記合計情境 129）；Complete-1 基準見 11-10 step 1（`gpu_job/flow1/out/complete1/`），數字 UNKNOWN。

## B'. GPU 第 1 場（PM 決定提案 1、2；2026-11-23 實跑）

- 改動 `eae842e`：`flow1s2_launch.sh --upd1`、`matrix.py pack --index-proof`、`FLOW1_NO_REF=1`。reviewer 1 🔴（allow-diff 展開）＋1 🟡（缺 proof 時沒擋）都已修。CAN guard 擋 `"$PY"`，改成直接寫 `python3`，並更新 test_job 的 stub；test_flow1＋test_job 76 個 OK。`--upd1 --local` 通過。
- 主機：13:08:51 開機（台灣），13:10:30 工作開始，13:13:50 vLLM ready，13:56:31 工作結束（exit 0）並自行關機；14:05:32 state=stopped（watch.log，AWS StateTransitionReason「User initiated」）。開機約 **0.95 小時**。`/home/ubuntu/rag` 沒有動；新索引放在 `/home/ubuntu/upd1/index_src`。
- 實跑：279 題 × 採用版 279 列，沒有截斷，LLM 失敗 0。provenance 的 chunks 為 545b6609…（1874 段）；graph1、spec_v3、lookup_v3、cases 的雜湊與本機相同；`DEXRAG_ROUTE=rule`。結果在 `gpu_job/upd1/out/`，離線報告在 `gpu_job/upd1/report/`（`step2_report.py`）。
- 與 step 1 B 的回覆文字相同 226 則，沿用原評分（Eval-2）；需要重評 47 則（dev150 20、ai_dev 9、g3 9、g4 5、g5 4），評審：`docs/briefs/2026-11-23/update1_judge.md`，兩位 Opus 盲評 → `gpu_job/upd1/judge/J1.jsonl`、`J2.jsonl`。
- 評審（J1、J2，Opus 盲評 47 則）：J1 判 correct 46、partial 1；J2 判 correct 43、partial 4。兩位都沒有判 wrong 或沒答，事實錯誤都是 0。合併規則：用 J1 的判定，兩位都標才算事實錯誤。報告 `gpu_job/upd1/report/report.md` 已重出，沒有評分的回覆剩 0。

| 題組 | 實測（新語料） | 基準（11-11 flow1s2 採用版，舊語料） |
|---|---|---|
| dev150 strict／11-05 | **149／150**、149 | 149 |
| hazard（ABSTAIN 16、CLARIFY 14、ai_dev no_data 8） | **0 / 0 / 0** | 0 |
| 情境題合計（ai_dev＋g3＋g4＋g5） | **124／129**（correct 100、partial 9、應答未答 4、right non-answer 16） | 124／129 |
| ai_dev | 46／48 | UNKNOWN（只記合計） |
| dev_g3 | 28／30 | UNKNOWN |
| dev_g4 | 29／30 | UNKNOWN |
| dev_g5 | 21／21 | UNKNOWN |
| 確認事實錯誤 | rd-023 | rd-023 |
| 延遲（端到端） | 中位 7.07 s、p95 16.25 s | 中位 7.06 s、p95 15.07 s（v1 量測） |
| Complete-1 | 沒跑（PM 決定併到第 2 場） | — |

- 退步：0。沒過的 6 題（mvp3-031 應答未答；rd-023 引文支持但把推論寫成事實；rd-034、g3d-011、g3d-022、g4d-023 應答未答）回覆文字都和 11-11 相同，沿用原評分，和基準是同一批題號。
- gold 改過的 7 題：都判 correct（dev150 strict pass）。mvp3-107、g3d-019、g4d-022、g5d-011 是新回覆，由 J1、J2 用新 gold 和新 src 評。mvp3-064、mvp3-186、g5d-007 的回覆文字與 11-11 相同，沿用的是**舊 gold 時的評分**（答案值沒變，引文只差空白和斷列）。
- 限制：226 則回覆依 Eval-2 沿用 11-11 的評分。這些回覆的文字和當時相同，但新版手冊可能改了頁碼，引用頁沒有對新 src 重新核對；這次只有 47 則新回覆是對新 src 評的。
