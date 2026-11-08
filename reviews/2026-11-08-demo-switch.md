結論：有條件通過
審核範圍：DEMO switch to rag-post 2997be4 + self-stopping rehearsal（brief docs/briefs/2026-11-08/demo_switch.md）；demo_switch.py、demo_switch.sh、demo_switch_host.sh、demo_switch_watch.sh、gpu_demo_rehearsal.sh、test_demo_switch.py、eval/fact4/test_tools.py、demo_switch_RUNBOOK.md、gpu_job/mvp3_job_demo_2997be4.{tgz,manifest.json}；對照 2997be4 的 demo/install.sh、demo/server.py、gpu_demo.sh、gpu_fact4.sh、retrieve.py

需求核對
| # | 需求（引自 brief） | 狀態 | 證據 |
|---|---|---|---|
| 1 | 主機一定停機：DONE/error/deadline ≤ 21:30 台灣時間，watcher stop + wait stopped | ✅ | gpu_demo_rehearsal.sh:16-31 `finish` 在任何 exit（含 TERM/INT/timeout 124）寫 DONE 後 `shutdown -h +2`（近 deadline 改 now）；:40 獨立 `systemd-run --on-calendar` 關機 timer；demo_switch_watch.sh:19-41 `stop_host` 在 DONE/deadline-60s/20 分 SSH 失敗/取回失敗都 `stop-instances`+`wait instance-stopped`，確認後才寫 WATCH_DONE；demo_switch.sh:24-33 開機後任何失敗 `fail_stop`；`deadline 2026-11-08T21:31:00+08:00` → ValueError |
| 2 | Rollback 一個指令還原 c4ee2ec、c4ee2ec pack 不動 | ✅ | demo_switch_host.sh:5-15 `--rollback`：stop → `~/rag`→`rag_2997be4_rollback` → `rag_c4ee2ec`→`~/rag` → 刪 drop-in → `demo/install.sh "$(cat .demo_pack)" qwen3.6-27b-int4 40`（install.sh 有 daemon-reload/enable）→ start；venv 實體在 rag_c4ee2ec 內，還原後路徑正確。`sha256sum gpu_job/mvp3_job_demo_c4ee2ec.tgz` = ae2582fa…（symlink 到 /data/Dexmart/rag/gpu_job，未改） |
| 3 | 切換後 DEMO 用 Fact-4 F3 同一組 fact-path 設定（TWIN=0、route rule、int4 tier 40、Fact-4 index） | ✅ | gpu_fact4.sh:246 `DEXRAG_ROUTE=rule DEXRAG_TWIN=0`、:26/:110 `qwen3.6-27b-int4` tier 40；demo_switch_host.sh:71-78 drop-in `Environment=DEXRAG_TWIN=0 DEXRAG_ROUTE=rule` + UnsetEnvironment REASON/GRAPH*；:66 `install.sh … qwen3.6-27b-int4 40`；demo_switch.py prepare_index 要求 pack 內 index_mvp3 與 `~/fact4/index_fact4` chunks/blocks 全列相等後才把 Fact-4 chunks 裝到 retrieve.INDEX（index_mvp3）；mvp4.py:68-69 讀同兩個變數 |
| 4 | 不讀封存資料 | ✅ | `tar tzf` 新 pack：無 sealed/*.jsonl、無 sheet_dev（僅 sealed_replay.py/gen1_sealed.py 原始碼）；prepare_index 只讀 fact4 的 chunks/blocks/report/meta/vectors.jsonl 並以 document key 過濾，不複製 query vectors/scores |
| 5 | Pack 同 mvp3_job.tgz 方式、manifest 可驗 | ✅ | 解壓到 scratch 後 `verify_pack` 787 檔 hash 全對、rev 2997be4、chunks 1850、runtime graph 1889/spec 243/cases 8/lookup 5284 |
| 6 | 10 一般 + 8 思考 + 兩輪 clarify，記錄 status/answer/citations/seconds | ⚠️ | demo_switch.py rehearse 流程正確，但單一例外即中止後續（見發現 1） |
| 7 | 比較腳本、測試、RUNBOOK、test_tools 391→91 | ✅ | pytest 70 passed；`git diff eval/fact4/test_tools.py` 只改 391→91；RUNBOOK 含 sso login/boot/tunnel/URL/rollback |

發現
| 嚴重度 | 位置 | 問題 | 失敗情境 | 建議方向 |
|---|---|---|---|---|
| 🟡 | demo_switch.py `rehearse()` `ask()`（timeout=min(180, remaining)、status 檢查、`raise`） | 任一題例外就中止整個 rehearsal，之後的題目與 clarify 不跑、無 summary.json、exit_status≠0 | 2997be4 思考題開 Graph-2，rehearsal 文件本身預期可能 >120 s；若第 1 題思考 >180 s（11/6 已 37–59 s），urlopen 逾時 → 其餘 7 題思考與 clarify 無資料，操作員拿不到挑 5 題的 total_s；主機仍會關機（安全） | 每題記錄 error 後繼續，最後以 summary 標示失敗題；或思考題 timeout 放寬到 deadline 內允許值 |
| 🟡 | demo_switch_host.sh:55-68（`mv ~/rag ~/rag_c4ee2ec` 之後無失敗還原） | prepare-index（Fact-4 列不等、bge-m3 revision 不符、cosine<0.99、CUDA OOM）失敗時，~/rag 已是未驗證的 2997be4，drop-in 未裝，原 unit 仍 enabled 指向 ~/rag | 11/9 開機自動啟動 2997be4 + 預設 TWIN=1、index_mvp3 無向量（server 自行 live 編碼）→ 跑的不是 F3 量測設定；須人工 rollback，RUNBOOK 只以「先看 DONE exit_status」防呆 | 在 host switch 加 trap：mv 之後任何失敗自動執行 --rollback 路徑；或先裝 drop-in 再做 prepare-index |
| 🟡 | demo_switch.py `deadline_epoch()` 只檢時刻不檢日期 | `deadline 2026-11-09T21:00:00+08:00` → 1794229200 被接受 | 操作員打錯日期 → systemd 關機 timer 與 watcher deadline 都在 30 小時後，只剩 AWS 22:00 自動停機當底線 | 要求 deadline 日期 = 當地今日 |

獨立驗證
- `python3 -m py_compile demo_switch.py test_demo_switch.py eval/fact4/test_tools.py` → OK；`bash -n` 四個 shell 腳本 → OK
- `PYTHONPATH=…/.venv/lib/python3.14/site-packages DEXRAG_MVP=3 HF_HUB_OFFLINE=1 … pytest -q test_demo_switch.py eval/fact4/test_tools.py` → 70 passed
- `sha256sum gpu_job/mvp3_job_demo_c4ee2ec.tgz gpu_job/mvp3_job_demo_2997be4.tgz` → ae2582fa…（rollback pack 未動）/ b180faac…（與報告一致）
- 解壓新 pack 到 scratch → `demo_switch.verify_pack()` 787 檔全符；index corpus_hash b88b64a9…、chunks 1850；rehearsal_cases 10/8，think ids rd-001…g3d-012
- `tar tzf` 新 pack grep sealed/sheet/holdout → 只有 .py 原始碼，無資料檔；chunks.jsonl 無絕對路徑、has_figure 全 false（主機 Fact-4 重建等值檢查可行）
- 未涵蓋輸入：`deadline 2026-11-08T21:31:00+08:00` → ValueError（正確）；`deadline 2026-11-08T13:30:00Z` → 1794144600（=21:30 台灣，正確）；`deadline 2026-11-09T21:00:00+08:00` → 接受（發現 3）
- `git show --stat 2997be4` → 相對 Fact-4 job 版 4a387df 只改 mvp4.py/check_mvp_questions.py/測試/文件，corpus_v3/ingest 未變（支持 Fact-4 index 等值前提）
- rehearsal_2026-11-06.jsonl 思考題 total_s 37–59 s（對照 180 s timeout）

範圍檢查：無越界（未修改 answering 原始碼；未啟動 AWS/GPU；pack 只含 2997be4 既有檔）

需操作員決定：
- 無

未檢查：主機實際執行（free disk、Fact-4 等值、live cache 建置時間、服務開機）；dexmart-ssh22 既有 tunnel unit 若殘留為 active 但 session 已死，orchestrator 會在 10 分 SSH 重試後停機而不執行 rehearsal。
