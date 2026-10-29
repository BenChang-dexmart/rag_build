# Benchmark-10 phase 1 fixes + gen1_session linger — reviewer re-review（2026-10-29，commits 8c1edce、cb2cbae）

原文由 claude_2 照 reviewer 回覆存檔（reviewer 唯讀，不寫檔），未刪改。

---

結論：需要修改

原本的 5 個 🔴 都修好了。剩下四類問題：3 個 🟡 和 1 個 🟢 只修了一部分；新發現 2 個 🟡；`gen1_session.sh` 的 `pgrep` 寫法正確；boot1 可以打包，內容也一致。

## 一、原審核逐項（reviews/2026-10-29-Benchmark10-phase1-code-review.md）

原審核寫「13🟡」，表格實際只有 12 列 🟡，所以總數是 20 項，不是 21 項。

| 原項 | 狀態 | 證據（eval/bv10.py） |
|---|---|---|
| 🔴 PDF 用 index 對 documents | 已修 | `doc_pdfs()` 改依 doc_id 配對（:259-261）；`pdf_batches` 改用它（:788） |
| 🔴 只列 drop 的比對檔，canary 沒列出就判錯 | 已修 | `canary_judge(listed_only)`：沒列出視為 keep（:1137-1149）；`apply_decisions` 對比對類傳 `listed_only=True`（:2000） |
| 🔴 canary body 的 `id` 蓋掉 cid | 已修 | `canary_register` 剝掉 `id`／`mid`（:1117） |
| 🔴 merge reconcile 全部三個 set | 已修 | `reconcile(..., only_set)`（:2161-2163）；merge 傳入 `set_name`（:2297）。測試只有單元層級，沒有端到端 merge |
| 🔴 I-ABSTAIN 的字串 key | 已修 | `key_resolver`（:867-884），`gate_add` 解析不到就拒收（:899-905） |
| 🟡 reserve／spare 不套 cap | **部分** | `caps_ok`（:1659-1665）只檢查 key、section 內 key 數、prose。spec 7c 的「F 單一 (table, attribute) cell ≤15 %」和「每個 CLARIFY／ABSTAIN key 最多 1」都沒套 |
| 🟡 `tripwire` 沒被呼叫 | 已修 | merge 會 refuse（:2290-2292） |
| 🟡 `STEPS["G"]` 少 topic | 已修 | :84，`need()` 對非 PASS 列要求 topic（:2274） |
| 🟡 PJI 被扣兩次 | 已修 | `allocate`：`left = avail - out["pji-pass"]`（:1426） |
| 🟡 第三位 marker 拿到 0 個 item | 已修 | `c_input`：A、B 都是 UNUSED（:1293-1296）；`cmd_mark_input` 也用它 |
| 🟡 unsettled 沒有 terminal disposition | 已修 | 寫成 `dropped`，reason `verify-unsettled`（:2043-2045） |
| 🟡 I-COND 的 gold 循環驗證、value fact 頁碼／條件 | 已修 | `assign.ok()` 要求每個 value fact 都是 gold（:1450-1451）；value fact 帶自己的頁碼和 condition（:563-568）；同 key 兄弟值判成 `unsettled:other-condition-row`（:818-820） |
| 🟡 RX 編號位移 | 已修 | `released.json` 第一次給號後固定（:1588、:1596-1603） |
| 🟡 B 不重標 A-RESERVED | 已修 | B 的輸入含 RESERVED（:1251-1252、:2440）；釋出要求 B 標 UNUSED（:1592-1594） |
| 🟡 canary 從 id 外觀就看得出來 | **部分** | `_canary_id`（:1081-1097）：只要 id 裡有 `-`，結尾一律換成隨機 hex，即使真實 id 結尾是十進位數字。實測 `hg8-G03-f7`、`hg8-G03-3a`、`hf8-fc63`。hf8 的 id 是 `hf8-F01-01` 這種形狀（bv2.py:1250），所以 hf8-recheck 和 held 批次裡約 60 % 的 canary 會出現 a-f 字母，一看就知道是假的。S 槽「號碼略高於批次最大號」的殘留，開發者已揭露 |
| 🟡 `ID_TOKEN` 太寬 | **部分** | 原審核的 4 個例子現在都會被拒。但 `id: rpm-3000`、`id: mode-8`、`id: max-T1` 仍然通過（:155-156）；沒有照建議改成只放行已知前綴 |
| 🟡 `lock` 會洗白 mismatch | 已修 | :282-285 |
| 🟢 spare／替補的 lang、role 是 None | **部分** | spare 已修（:1738-1742）。`cmd_replace`（:1704-1705）用 `next(x for x in rows if x["slot"]==slot)`，而 rows 的順序是 assign.jsonl 在前、draws.jsonl 在後，所以替補「已抽出、又判 unaskable 的 R 槽」時拿到的是沒有 lang 的 reserve 列，結果仍是 lang=None |
| 🟢 widened 混入 None | 已修 | :1356 |
| 🟢 jaccard 在 pool 之前就跑 | 已修 | 退回用仍 live 的 hf8（:2113-2114） |

## 二、新發現

| 嚴重度 | 位置 | 問題 | 失敗情境 | 建議 |
|---|---|---|---|---|
| 🟡 應修 | eval/bv10.py:138-153（VOCAB）；受影響的地方：:2316、:2308、:1719／:1746、:2096、:2465、:926、:2303、:854 | relay 文法會拒收工具自己的輸出 | 實測 `relay_ok` 對以下都回 False：`set: F／G／I`；`kind: recheck／neardup／adjudicate／hf8recheck`；label `unresolved`（I-ABSTAIN 修正新增）；`recheck_dropped`；`unknown`；pdf-apply 的 `unsettled:other_condition_row`（pdf_verdict 修正新增）。結果每次 merge 的 rows／sha256、pilot 的 pass/fail、recheck／neardup／adjudicate 的 apply 計數、每次 gate-add、出現 unsettled 時的 pdf-apply，stdout 都只剩 `withheld: 1`（已用 `say()` 重現）。檔案照樣寫入，但主線程看不到 pilot 判定和計數。`test_say_and_relay_withhold_and_count` 沒涵蓋這些 | 把 `recheck`、`neardup`、`adjudicate`、`unresolved`、`unknown`、`other` 和 set 代號加進 VOCAB；pdf-apply 的 key 也把 `unsettled:` 換掉；補一個測試，把每個 `say()` 的 label 和 kind 值都跑過一遍 |
| 🟡 應修 | gen1_session.sh:36-37 | 開了 linger 之後，舊的 host job 會活過 session；重跑腳本時可能起第二個實例 | 操作員在 group 還在跑時 Ctrl-C 或 port-forward 斷線，然後照腳本提示重跑。`gen1-$S-g$G` unit 仍是 active，`systemd-run --unit` 因為名稱重複而失敗，錯誤被 `2>/dev/null` 藏掉，接著 `||` 走 nohup，再起一個 `gpu_gen1.sh $S $G`。兩個實例會搶同一張 GPU、往同一份輸出 append。gpu_gen1.sh 沒有單一實例鎖。另外 `tar xzf` 會在 job 還在跑時覆寫它的程式碼。以前沒有 linger，舊 job 會跟著死，所以這條路徑以前到不了 | 啟動前先 `systemctl --user is-active gen1-$S-g$G`，或對 `pgrep` 結果 refuse；或在 gpu_gen1.sh 加 `flock` |
| 🟢 可選 | gen1_session.sh:40-41 | 30 秒檢查失敗時直接 `exit 1`，跳過 fetch 和 host cleanup，訊息也指錯方向 | gpu_boot.sh 在 30 秒內 `exit 1`（例如 uv 安裝失敗或 CUDA 不可用），不會留下 `done/group$G`。腳本會印「check Linger」，接著不清理 host、不停用 ssh.socket。如果是 sealed session，p3/p7 的題目檔會留在 host 上，直到下一次 session | 失敗時仍執行 cleanup 段；訊息改成請操作員看 `gpu_job/out/gen1_${S}_g${G}.log` |
| 🟢 可選 | eval/bv10.py:2289-2291 | G 的 tripwire 分母含 held 列，分子不含 | 19 列 held 在 recheck 用的批次名是 `held`，不在 `set_batches` 內。例：100 列 draft 被 drop 22 列、held 被 drop 5 列，實際 27/119=22.7 %，應該停；工具算成 22/119=18.5 %，照樣 merge | `set_batches` 也納入 `held` |
| 🟢 可選 | eval/bv10.py:2022-2045，:2164 | 比對類（novelty kind）的 `unsettled` 會寫成沒有 `matched_ref` 的 drop | recheck agent 對某一列回 `unsettled`：驗證放行，寫入 `dropped`（step 為 recheck、沒有 `matched_ref`）。之後 reconcile 報 `drop without ... matched_ref`，該 set 的 merge 被 refuse，只能 undrop 再重跑 | novelty kind 拒收 `unsettled`，或要求它帶 `matched_ref` |

已查過、不是問題：
- `norm()` 會先 `str()`，所以 `pdf_verdict` 遇到 i-cond 的 list 欄位不會 crash（:128-130）。
- `gen1.gate2_rule` 符合 item 17。`item17_text` 的兩個錨點只在 MILESTONES:2311／2326 各出現一次。
- `SealedReplayBackend` 在 v7b 的 `hf8_check(qpath)` 之前已定義 `qpath`。

## 三、gen1_session.sh（cb2cbae）

- `pgrep` 寫法正確。遠端 `bash -c` 的命令列裡是字面上的 `[g]pu_gen1.sh boot1 0`，regex `[g]pu_gen1.sh boot1 0` 要的是連續的 `gpu_gen1`，所以比對不到自己。真正的 job 命令列是 `bash gpu_gen1.sh boot1 0 <deadline>`，可以比對到。`$S`、`$G` 在本機展開，`~` 在遠端展開。G=1 理論上也會比對到 group 10–19，但目前的 session 最多 2–3 組，不受影響。
- `enable-linger` 放在 `&&` 鏈中：失敗就印 START FAILED，屬於 fail-closed。

## 四、boot1（gen1_host.SESSIONS['boot1']）

- 依指示跑了 `.venv/bin/python gen1_host.py estimate boot1`：7 個 phase，`ESTIMATE_H` 的 key 和 `session_phases` 一致，合計 3.05 h。sealed presence 為 v7a 未封、v7b 已封、v7c 未封、v8 未封。這個指令會改寫已 gitignore 的 `gpu_job/gen1_estimates.json`，內容和原本逐位元組相同。
- `p3_allowed()` 為 False（Gate-2 freeze 未 commit；`GEN10_SHA256`／`PLAN10_SHA256` 未齊），`p7_allowed()` 為 False。所以 boot1 不會打包任何 sealed 題目；host 端 `records --set v7a|v7b|v7c|v8` 找不到檔案時印「not shipped」並 return 0（gen1_host.py:962-966），不會把 FAIL 設成 1。
- 我沒有跑 `pack`：它會讀 sealed 檔做 pack-check，也會寫 tarball。改看本機現有的 tarball（只列成員名稱、只算程式檔 sha256）：
  - `gpu_job/gen1_boot1_g0_job.tgz`（16:49）裡的 `gen1_host.py`、`gpu_gen1.sh`、`gen1_sets.py` 和 HEAD 完全相同，沒有 `gen1_p3_*` 檔。
  - `gen1_boot1_g1_job.tgz`（14:42）是更舊的程式版本，但 `gen1_session.sh` 每一組都會重新 pack，所以這個舊檔不會被上傳。
- 新增的 import 鏈（gen1_host → gen1_sets → eval/benchmark）全部只用 stdlib，而且 `*.py`、`eval/*.py` 都會打包。

## 五、測試

- 照指示的 `.venv/bin/python -m pytest` 失敗：venv 裡沒有 pytest。我第一次跑時看到 exit 0，是 `| tail` 管線造成的假象。
- `.venv/bin/python -m unittest test_bv10 test_sealed_guards test_gen1_host test_gen1`：140 tests OK。
- `/usr/bin/python3 -m pytest -q`（同 4 個檔，MILESTONES Generation-1 ruling (7) 認可這個做法）：140 passed，93 subtests passed。
- 跑完 `git status` 是乾淨的。

需上機確認：
- AWS host 上 `sudo loginctl enable-linger ubuntu` 是否不需要密碼、能非互動執行。
- 開了 linger 之後，`systemd-run --user` 的 unit 是否真的活過 SSH session 結束。
- unit 名稱重複時，`systemd-run --user --unit` 的實際行為（失敗後是否真的走到 nohup）。

未檢查：gen10.py 和所有 sealed 檔（依規定不開）；phase 2 的真實資料與 agent 行為；`pack` 實際執行；gen1.py 中 `gate2_report` 的 caller（仍只收 part A，屬 Generation-1 待辦）；bv2 helper 的內部實作；test_gen1.py 的內容（只有執行）。
