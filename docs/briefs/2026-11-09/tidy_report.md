# rag 根目錄整理結果（2026-11-09，tidy worktree）

根目錄追蹤檔案 **119 → 78**，其中 `.py/.sh` **106 → 65**。最終封存 **42 檔**（41 個原根目錄檔、1 個 eval 工具），全部以 `git mv` 搬移，42 檔內容逐位元組不變。現行保留檔案逐檔理由見 [FILEMAP](../../FILEMAP.md)。

只在 `/data/Dexmart/rag-tidy` 修改工作檔；未變動共享 symlink、重建索引、建封包、上傳、啟動 GPU／AWS／硬體工作或 commit／push。此 linked worktree 的 Git index 存在 `/data/Dexmart/rag/.git/worktrees/rag-tidy/`，位於允許修改目錄之外，故 `git mv` 使用本 worktree 內的暫存 `GIT_INDEX_FILE`。搬移證據存於 [tidy_git_moves.txt](tidy_git_moves.txt)，暫存 index 在完成後移除；原 index 未替 PM stage 這批變更，PM 可依下面的明確路徑 stage。

## 搬移表（from → to）

| 原路徑 | 封存路徑 | 從 DEMO pack 移除 |
|---|---|---|
| `gpu_s5a.sh` | `archive/Filter-2/gpu_s5a.sh` | 原本未列入 |
| `gpu_s5b.sh` | `archive/Filter-2/gpu_s5b.sh` | 原本未列入 |
| `test_filter2.py` | `archive/Filter-2/test_filter2.py` | 是 |
| `gpu_boot.sh` | `archive/GPU-1/gpu_boot.sh` | 是 |
| `gpu_s1.sh` | `archive/GPU-1/gpu_s1.sh` | 原本未列入 |
| `gpu_s2.sh` | `archive/GPU-1/gpu_s2.sh` | 原本未列入 |
| `gpu_s3.sh` | `archive/GPU-1/gpu_s3.sh` | 原本未列入 |
| `gpu_s4.sh` | `archive/GPU-1/gpu_s4.sh` | 原本未列入 |
| `test_gpu1.py` | `archive/GPU-1/test_gpu1.py` | 是 |
| `chatbot_h2h.py` | `archive/Generation-1/chatbot_h2h.py` | 是 |
| `gen1.py` | `archive/Generation-1/gen1.py` | 是 |
| `gen1_host.py` | `archive/Generation-1/gen1_host.py` | 是 |
| `gen1_judge.py` | `archive/Generation-1/gen1_judge.py` | 是 |
| `gen1_readiness.py` | `archive/Generation-1/gen1_readiness.py` | 是 |
| `gen1_sealed.py` | `archive/Generation-1/gen1_sealed.py` | 是 |
| `gen1_session.sh` | `archive/Generation-1/gen1_session.sh` | 原本未列入 |
| `gpu_gen1.sh` | `archive/Generation-1/gpu_gen1.sh` | 原本未列入 |
| `live_backend.py` | `archive/Generation-1/live_backend.py` | 是 |
| `sealed_replay.py` | `archive/Generation-1/sealed_replay.py` | 是 |
| `test_g1a.py` | `archive/Generation-1/test_g1a.py` | 是 |
| `test_gen1.py` | `archive/Generation-1/test_gen1.py` | 是 |
| `test_gen1_host.py` | `archive/Generation-1/test_gen1_host.py` | 是 |
| `test_generate.py` | `archive/Generation-1/test_generate.py` | 是 |
| `test_live_backend.py` | `archive/Generation-1/test_live_backend.py` | 是 |
| `test_sealed_guards.py` | `archive/Generation-1/test_sealed_guards.py` | 是 |
| `gpu_hw1.sh` | `archive/HW-1/gpu_hw1.sh` | 是 |
| `gpu_llm1.sh` | `archive/LLM-1/gpu_llm1.sh` | 原本未列入 |
| `gpu_mvp3.sh` | `archive/MVP-3/gpu_mvp3.sh` | 是 |
| `gpu_mvp4.sh` | `archive/MVP-4/gpu_mvp4.sh` | 是 |
| `gpu_mvp4_sealed.sh` | `archive/MVP-4/gpu_mvp4_sealed.sh` | 是 |
| `convert_pdf.py` | `archive/Parsing/convert_pdf.py` | 是 |
| `pipeline.py` | `archive/Parsing/pipeline.py` | 是 |
| `qc.py` | `archive/Parsing/qc.py` | 是 |
| `gpu_stop_when_done.sh` | `archive/Reason-1/gpu_stop_when_done.sh` | 原本未列入 |
| `eval/bv10.py` | `archive/eval/bv10.py` | 是 |
| `test_bv10.py` | `archive/eval/test_bv10.py` | 是 |
| `test_bv5.py` | `archive/eval/test_bv5.py` | 是 |
| `test_bv6.py` | `archive/eval/test_bv6.py` | 是 |
| `test_bv7.py` | `archive/eval/test_bv7.py` | 是 |
| `test_bv8.py` | `archive/eval/test_bv8.py` | 是 |
| `test_bv9.py` | `archive/eval/test_bv9.py` | 是 |
| `test_rag.py` | `archive/eval/test_rag.py` | 是 |

## 測試前後

先完成 [逐檔基線](tidy_baseline.txt) 才搬移；搬後逐檔結果見 [tidy_after.txt](tidy_after.txt)。以下以 JUnit 的 collected test cases 計數，欄序為 passed／failed／errors／skipped。

| 範圍 | 案例數 | 搬前 | 搬後 |
|---|---:|---|---|
| 完整專案基線 | 1489 | 1377／67／27／18 | 見下列分類 |
| 現行 live suite | 824 | 727／63／27／7 | 727／63／27／7 |
| GPU-1／Filter-2 便宜歷史回歸 | 81 | 76／1／0／4 | 76／1／0／4 |
| BV5 便宜歷史回歸 | 9 | 9／0／0／0 | 9／0／0／0 |
| 已封存、不列入搬後驗收 | 575 | 565／3／0／7 | archived, not run |
| 獨立 DEMO（包含於 live） | 22 | 7／0／15／0 | 7／0／15／0 |
| 獨立 Deploy（包含於 live） | 89 | 28／45／12／4 | 28／45／12／4 |

**914 個可比較案例的身分與結果逐一相同，新增 live 失敗 0。** 對照結果亦存於 [tidy_outcomes.json](tidy_outcomes.json)。

pytest 終端摘要會另計部分 unittest subtests，因此數字與上表略有差異：完整基線 1378 passed／70 failed／27 errors／18 skipped、606 passed subtests（359.67 s）；搬後主命令 804 passed／67 failed／27 errors／11 skipped、513 passed subtests（150.41 s），另外 BV5 9 passed。獨立 Deploy 的終端摘要兩次都是 29 passed／48 failed／12 errors／4 skipped，DEMO 都是 7 passed／15 errors、6 passed subtests。

實際命令：

```bash
# 使用者要求的未篩選收集／執行（搬前）
python3 -m pytest -q -x --co
python3 -m pytest -q

# 明列專案測試，避開 .venv symlink（搬前）
python3 -m pytest -q -x --co test_*.py demo/test_demo.py deploy/tests eval
python3 -m pytest -q test_*.py demo/test_demo.py deploy/tests eval

# 搬後主命令，含兩組不需修改原測試的歷史合成回歸
python3 -m pytest -q test_*.py demo/test_demo.py deploy/tests eval archive/GPU-1/test_gpu1.py archive/Filter-2/test_filter2.py

# 便宜歷史評測試跑；BV5 9 passed，BV6 16 passed／1 個舊 root 綁定失敗
python3 -m pytest -q archive/eval/test_bv5.py archive/eval/test_bv6.py

# 前後各獨立執行
python3 -m pytest -q demo/test_demo.py
python3 -m pytest -q deploy/tests
```

完整專案執行設定 600 秒上限（SIGINT、15 秒 grace）；收集與獨立 DEMO 上限 180 秒、Deploy 240 秒、便宜回歸 120 秒。比較主命令皆設定 `PYTHONDONTWRITEBYTECODE=1 HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1`，並寫 JUnit sidecar。原始輸出為 `tidy_baseline.log/xml`、`tidy_final.log/xml`、`tidy_demo_before.log/xml`、`tidy_demo_final.log/xml`、`tidy_deploy_before.log/xml`、`tidy_deploy_after.log/xml`。

既有問題（依 brief 不修）：

- 未篩選 pytest 收集走進共享 `.venv`，第一個錯誤是第三方套件缺 `evaluate`；未篩選完整執行在第三方收集時中止。相對 `--ignore=.venv` 的嘗試也未避開此環境的 symlink 收集，所以以明列專案測試補足完整基線。
- DEMO 缺本 worktree 的 `gpu_job/mvp4_requests_run12.jsonl`，15 個 setup errors；未去 DEMO 工作目錄複製或產生檔案。
- Deploy 偵測 `/data/tmp` 為 Git work tree，拒絕合成 state root；`deploy/.venv` 不存在，使用現有 python3 執行。
- 其餘原有 assertion／缺少儲存資產問題保留；例如 `test_s5a_pairs_toy` 缺資產。逐檔與原始錯誤皆留在基線。

## archived, not run

下列檔案的 575 個案例不列入搬後驗收；保留舊路徑／freeze／資產假設，不為封存檔案改寫邏輯。GPU-1、Filter-2 直接可跑；BV5 僅新增 `archive/eval/conftest.py` 的 root／eval import 路徑，不更動搬移檔內容。

| 封存測試 | 基線案例數 | 原因 |
|---|---:|---|
| `archive/Generation-1/test_g1a.py` | 6 | 跨封存模組與原 root／freeze／歷史資料綁定。 |
| `archive/Generation-1/test_gen1.py` | 43 | 跨封存模組與原 root／freeze／歷史資料綁定。 |
| `archive/Generation-1/test_gen1_host.py` | 29 | 跨封存模組與原 root／freeze／歷史資料綁定。 |
| `archive/Generation-1/test_generate.py` | 16 | 跨封存模組與原 root／freeze／歷史資料綁定。 |
| `archive/Generation-1/test_live_backend.py` | 13 | 跨封存模組與原 root／freeze／歷史資料綁定。 |
| `archive/Generation-1/test_sealed_guards.py` | 10 | 凍結的 root glob／guard inventory 與舊 Generation-1 路徑綁定。 |
| `archive/eval/test_bv10.py` | 118 | 跨封存模組與原 root／freeze／歷史資料綁定。 |
| `archive/eval/test_bv6.py` | 17 | 試跑 16 passed、1 failed：既有 brief self-check 由 HERE 找原 root；不僅是 import 路徑問題，故保留原檔，不列入最終比較。 |
| `archive/eval/test_bv7.py` | 12 | 跨 test_bv6.HERE 讀原 root 的 product_registry，並綁舊出題流程。 |
| `archive/eval/test_bv8.py` | 66 | 引用已封存的 Parsing pipeline／qc，並有原 root／語料與歷史資產假設。 |
| `archive/eval/test_bv9.py` | 41 | 引用已封存的 Parsing pipeline／qc，並有原 root／語料與歷史資產假設。 |
| `archive/eval/test_rag.py` | 204 | 引用已封存的 Parsing pipeline／qc，並有原 root／語料與歷史資產假設。 |

BV6 試跑記錄保留於 `tidy_archive_eval.log/xml`，這個路徑耦合失敗屬封存重現限制；live suite 沒有新增失敗。

## Pack 清單差異

一般 `pack` 沒有純清單模式，而且會寫索引 meta／請求檔，因此沒有執行。以 AST 讀取 `mvp3_gpu.py` 的 `CODE`／`DATA` 常數，使用原式 `sorted({str(p.relative_to(ROOT)) for g in CODE + DATA for p in ROOT.glob(g)})` 只列檔名；未 import runner、開啟題目或建立 tarball。

**183 → 151；移除 32、增加 0。** 32 個減項全在上方搬移表，其他 151 個原有檔名全部保留，DATA 未改。檔名包含共享資料及既有禁止讀取題目的路徑時只做 glob 列名，沒有開啟內容。完整名單：[搬前](tidy_pack_before.txt)、[搬後](tidy_pack_after.txt)、[diff](tidy_pack.diff)。

## 修改範圍與保留項目

- 程式修改僅 `mvp3_gpu.py` 的 CODE manifest、`gpu_pack.sh` 的舊 shell 路徑、`test_llm1_host.py` 的舊 shell 讀取／語法檢查路徑；新增 `archive/eval/conftest.py` 僅兩個 sys.path 插入。
- 文件修改：README、FILEMAP、TASKS；新增 archive/README、此報告與測試／pack／hash／搬移證據。
- `retrieve`、`embed`、`gpu`、`tokenizer`、`package`、`llm1`、`mvp3_gpu`、`mvp4`、`mvp_index`、`reason`、`cases`、`spec_v3`、`llm1_host` 均保留原位；除了允許的 CODE manifest 外未改其內容。
- `mvp_answer → answer_check → generate/g1a/replies/lookup/package2` 是現行間接依賴；`answer_check → eval/bv2 → gen1_sets` 也保留。第一輪搬後檢查發現 bv2 這層，再以 git mv 回復 bv2 與 gen1_sets；最終搬移表不包含兩者。
- `gpu_pack.sh` 因現行 Fact-2／Fact-4 分派而保留；`requirements-convert.txt` 是 requirements-embed 的基底 constraints；agy／codex helper 仍是 COLLABORATION 現行分工入口。未確定可淘汰的操作入口、Graph-R 離線工具及 Deploy 全數保留。
- 舊 `gpu.F2_CODE`、`llm1.CODE` 是歷史 freeze commit 清單，不改其路徑／判定；`ingest` 的舊 pipeline 修復提示、`demo_switch.REV` 固定歷史版本 pack 與現行操作腳本的原工作目錄設定亦保留。封存不承諾重跑舊 GPU 模式。
- live 測試留在根目錄：改到 tests/ 會造成非封存檔案的 pack 路徑增刪，違反本次 pack 差異限制。
- `corpus_v2/`、`sources/`、題目與結果不搬；現行語料及共享資料連結不改。

[完整性檢查](tidy_integrity.txt)：42/42 封存內容相同、5/5 symlink 目標相同；AST 比較確認 mvp3_gpu 僅 CODE 改變、test_llm1_host 僅路徑字串改變；gpu_pack 反轉路徑後與原檔逐位元組相同。編輯過的 shell／Python 語法檢查通過。[依賴追查](tidy_dependencies.txt) 涵蓋 root、eval 及 package imports，無現行 Python import 指向搬走模組。
