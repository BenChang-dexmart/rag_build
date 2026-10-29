# Generation-1 (local build up to boot 1, round 2) — rag-reviewer（2026-10-29，commit 76d85dc）

原文由 claude_2 照 reviewer 回覆存檔（reviewer 不在 `rag/` 內寫檔），未刪改。

---

結論：有條件通過
審核範圍：Generation-1（local build up to boot 1，round 2，commit 76d85dc 對 36e2c88 的修正）；`/data/Dexmart/rag/answer_check.py`、`test_answer_check.py`、`generate.py`（StubCaller diff）、`gen1_prompts/r1/claims_system.txt`、`gen1.py`（BUILDS / CONFIGS / MEMORY_SOURCES / memory_table diff）、`gen1_host.py`（BUILDS / CONFIGS / SESSIONS / gguf-path diff）、`gpu_gen1.sh`、`gen1_readiness.py`、`eval/results/Generation1_local.json`、`docs/GEN1-HOST.md`、`docs/MILESTONES.md:2651-2653`；只複核 round 1 兩項發現與修正是否引入新問題，未重審全部。

需求核對
| # | 需求（引自 MILESTONES.md） | 狀態 | 證據 |
|---|---|---|---|
| R1 發現 1（🔴） | item 2「A quote is one line, one sentence (split at 。．.!?；) or one markdown table row, at most 300 characters」；C2 quote 不得為子字串片段 | ✅ 已修正 | `answer_check.py:152-158` `find_segment` 改為 `_whole(s["text"]) == q`（整段相等，不再 `in`）；`test_answer_check.py:359-364` 以真實 chunk `pji57:A0-20260507-p3:s001:c000` 把「得揭露、複製或用於」列為回歸測試 → `C2_QUOTE_NOT_IN_BODY`；獨立 probe P2c/P3b（真實 CANopen 句子片段、list 片段）皆被拒 |
| R1 發現 2（🟡） | readiness 檔 0c 與 Result 段矛盾 | ✅ 已修正 | `Generation1_local.json` 0c `{"status": "met", "bound": true, "committed": true}`；`gen1_sets.bv9_bound()` → bound True，兩者一致 |
| item 2 / 6 C2 | value claim「exactly one quote that carries the value」且 quote 須含 value 與 unit（整列為 quote） | ⚠️ | 新增 `C2_VALUE_NOT_WHOLE_CELL`（`answer_check.py:349-356`）要求 unit 在「同一格或該欄 header」；真實 PJI 規格表 unit 寫在列首標籤格（見發現 1），spec 合規的 claim 被拒 |
| item 10 | 「Builds (at most 6)」；C = gemma W4A16 on L4；不合記憶體者 dropped and listed | ⚠️ | `gen1.py` BUILDS 現為 7 個（新增 `gemma-gguf-qat-q4_0`）；CONFIGS 新增 `C-GGUF`（spec 表無此列）；`gen1.memory_table()` → `dropped: ['C', 'C-GGUF', 'REF-S']`（C-GGUF need 25.17 / 22 GiB，已如實列為 dropped）；`gen1_host.py:78-79` C-GGUF `device: "cuda"`（T48 在 GPU），與 MILESTONES:2653 ruling (4)「on L4 it runs with T48 on CPU」不一致；`gen1_host.py:724-725` l4 session 的 pack 目前直接回 `{}`，尚不可跑 |
| item 4 | prompts sha256 記錄 | ✅ | `claims_system.txt` 實際 sha `7c2c087f42b1e22e…` = readiness 檔記錄值 |
| item 27 | Tests；既有 suites 仍通過 | ✅ | 188 passed（七個 Gen1 測試檔；round 1 為 184，新增 `WholeSegment` 4 個） |
| item 11 | GGUF runs on llama.cpp CUDA (pinned build) | ✅ | `gen1_host.py:59` `LLAMA_CPP_COMMIT = "8642541b…"`；`gpu_gen1.sh:30-32` 下載後核對 sha256，不符即 return 1 |

發現
| 嚴重度 | 位置 | 問題 | 失敗情境 | 建議方向（不寫程式碼） |
|---|---|---|---|---|
| 🟡 | `answer_check.py:349-356`（`_check_value` row 分支，decision 16 ruling (2)）；`gen1_prompts/r1/claims_system.txt:22-24` | 修正把 unit 的位置限制為「value 所在格或該欄 header」，比 spec item 2「one quote carries the value（and unit）」更窄；真實 PJI 規格表把 unit 寫在列首標籤格 `[N.m]`、`[RPM]`、`[V]`，column header 只是「模組規格(Module SPEC.)」 | 真實 chunk `pji106:A0-20260507-p4:s000:c000`，整列 quote `| 額定轉矩 (Rated Torque) [N.m] | 10 |`，claim value `10` unit `N.m` → `check()` 回 `ok=False, ['C2_VALUE_NOT_WHOLE_CELL']`（quote 整列確實含 value 與 unit）；同列 unit 設 `None` 才通過，R5 會輸出「PJI106的額定轉矩：10」而無單位（`replies.py:90,96`）。`無載轉速 [RPM] / 200±10%` 同樣：`200±10% RPM` 被拒、`200±10%` 無單位才過。PJI 三份規格表 223 列中 27 列 unit 只在標籤格。後果：模型照 prompt 無法給 unit（單位從 value 欄位消失），或給 unit 後兩次失敗 → `ANSWER_CHECK_FAILED` ABSTAIN，壓低「answered」 | ruling (2) 的 unit 來源加入「該列第一格（標籤格）」，或回到 spec 原文（整列 pool 含 unit 即可）並保留 whole-cell 規則；二者都需 claude_2 記錄為 ruling，prompt 第 3 條同步改（sha 會變，仍在 host run 前） |

獨立驗證
- `python3 -m py_compile answer_check.py generate.py gen1.py gen1_host.py gen1_readiness.py replies.py` → COMPILE_OK
- `python3 -m pytest -q test_answer_check.py test_generate.py test_gen1.py test_g1a.py test_live_backend.py test_gen1_host.py test_bv9.py` → 188 passed in 11.86s
- 確定性：真實 CANopen 列 quote（去外側 `|`、空白壓縮）`AC.check()` 兩次結果相等（`r1 == r2` True），且 `ok=True`
- `gen1.memory_table()` → `dropped: ['C', 'C-GGUF', 'REF-S']`；C-GGUF `need_gib 25.17`, `need_gib_if_t48_on_cpu 17.5`
- `gen1_sets.bv9_bound()` → `bound True`；readiness 0c `status: met`（發現 2 已修）
- `sha256sum gen1_prompts/r1/claims_system.txt` → `7c2c087f…` = readiness `prompts.sha256`
- 測試未涵蓋輸入 1（真實 `pji106:A0-20260507-p4:s000:c000` 規格表）：`額定轉矩 [N.m] | 10`，value 10 / unit N.m → `['C2_VALUE_NOT_WHOLE_CELL']`；unit None → ok（發現 1）
- 測試未涵蓋輸入 2（真實 `canopen:v8-20260115-p5:s007:c000` 多句行）：整句到 `；` 為止 → ok；跨 `；` 的「若讀取…segment」→ `C2_QUOTE_NOT_IN_BODY`（spec 以 ； 為句界，合規）；整行（兩句）→ ok（one line，合規）；短句子句「則僅需使用 SDO Upload initiate 即可」→ 拒
- 測試未涵蓋輸入 3（同 chunk list 行 `- 0：Normal transfer`）：去掉 `- ` 的「0：Normal transfer」→ ok；「Normal transfer」→ `C2_QUOTE_NOT_IN_BODY`
- 測試未涵蓋輸入 4：hex 形式 value `0x6040` 對 cell `6040h` → `cell_value` 相等（norm 統一 hex），只因 attribute 欄不符而 `C2_ATTRIBUTE_NOT_IN_ROW`，無誤判

範圍檢查：未見 retrieval、threshold、Gate、LLM-ID/ANS prompt 變動。`C-GGUF` config 與第 7 個 build 超出 item 10 表與「at most 6」字面（列入需操作員決定，非 Milestone 外功能）。

需操作員決定：
- item 10 的 config `C-GGUF` 與第 7 個 build（`gemma-gguf-qat-q4_0`）：spec 表無此列、「Builds (at most 6)」未改；claude_2 以 decision 16 (3)(4) 加入，但 MILESTONES:2653 ruling (4) 寫「on L4 it runs with T48 on CPU」，而 `gen1_host.py:78-79` C-GGUF `device: "cuda"`、`memory_table()` 以 T48 在 GPU 計算並列為 dropped、`docs/GEN1-HOST.md:69` 與 readiness 10-11 寫「ruling needed」。三處說法不一致；l4 session 開跑前需裁決並讓 code 與紀錄一致。
- item 2 的子句規則（> 300 字句子可引整個子句，`answer_check.py:52,138-141`）：spec 原文只有 line / sentence / row；round 1 已列為待決，本輪由 claude_2 ruling (1) 採納，spec 條文未改。是否接受為 item 2 的正式解釋。
- 發現 1 的 unit 位置規則：spec 只要求「整列 quote 含 value 與 unit」；ruling (2) 排除列首標籤格。要採 ruling (2)（27 列 PJI 規格值只能無單位輸出或 ABSTAIN）還是放寬。

未檢查：`gen1_host.py` 其餘邏輯（只看 BUILDS / CONFIGS / SESSIONS / gguf-path 與 pack 入口）；`gpu_gen1.sh` 其餘段落；`gen1_judge.py`、`g1a.py`、`live_backend.py`、`sealed_replay.py`（本輪未改）；readiness 檔未重新產生（`gen1_readiness.py` 寫入 `eval/results`，reviewer 不寫 `rag/`），只比對內容；未追蹤的 `deploy/` 與 `.gitignore` 修改（不在本 commit）；Gemma 4 在 llama.cpp v0.8.0 的支援與 HF 檔案 sha256 的真實性（無網路）。
