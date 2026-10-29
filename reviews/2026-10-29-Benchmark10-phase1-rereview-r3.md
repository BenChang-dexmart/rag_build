# Benchmark-10 phase 1 + gen1_session — reviewer re-review round 3（2026-10-29，commits 74b327f、16b506f）

原文由 claude_2 照 reviewer 回覆存檔（reviewer 唯讀），未刪改。

---

結論：需要修改

**審核結論：需要修改。** 沒有新的 🔴。我沒找到會悄悄弄壞 marking、drop 或 merge 的路徑：這次的修改不是更嚴就是 fail-closed。要修改是因為 3 項只修了一部分：relay 文法、`ID_TOKEN`、`gen1_session.sh` 的「不起第二份」。這是第三輪複審，所以只回報逐項狀態和修改本身帶進來的 🔴，不另列新的 🟡／🟢。

## 一、round 2 各項（bv10.py 部分在 commit 74b327f）

| 原項 | 狀態 | 證據 |
|---|---|---|
| 🟡 caps_ok 7c | 已修 | `caps_ok` 加了 F cell 上限，算法 `cells+1 > 0.15×ceil(280/0.85)`，和 `assign()` 的 :1516 一致（eval/bv10.py:1701）。同時加了 CLARIFY／ABSTAIN 每個 topic key 最多 1 個（:1702）。`live_caps`／`_take` 也開始計算這兩項（:1679-1717）。`draw_reserve` 和 `cmd_spare` 都傳入 `r["class"]`（:1727、:1779-1780），`pji-pass` 不算進 F cell，和 assign 一樣。 |
| 🟡 canary id 形狀 | 已修 | `_canary_id`／`_split_id`（:1091-1120）：真實 id 結尾是十進位，canary 就用十進位；只有真實結尾出現 a-f 才用 hex。`hf8-NNN`、`hg8-GNN-NN`、`hi9-NNN`、`S####` 實測 60 個 seed 都沒有 a-f。「號碼略高於最大號」的殘留已揭露，現在也適用於 hf8／hi9。 |
| 🟡 `ID_TOKEN` 太寬 | **部分** | 改成只放行工具會產生的 id 形狀（:155-161），`rpm-3000`、`mode-8`、`max-T1` 都會被拒。但 slot／batch 前綴一律寫成 `\d{2,4}`，工具實際產生的寬度是固定的（S／R／RX／PR 4 位，M／W 3 位，X 2 位，P 2 或 4 位）。實測 `ids: [M12]`、`[X1234]`、`[S12]`、`[RX12]` 都會通過。情境：writer 在 draft 寫了不在 slot 清單裡的 id `M12`（接頭名稱），`cmd_check` 的 `ids=ids`（:1997）會把它原樣轉出。影響很小，但和 round 2 指出的 `mode-8` 是同一類。建議每個前綴各自固定寬度。 |
| 🟢 `cmd_replace` lang／role | 已修 | 改用 `[x for x in rows if x["slot"]==slot][-1]`，取到的是 draws 列（:1746）。draw_reserve 排除已在 draws 的 slot，所以同一個 R slot 在 draws 裡不會出現兩次。 |
| 🟡 relay VOCAB | **部分** | `say()` 的部分修好了：加入 kind、set 代號、`unresolved`／`unknown`／`other`（:152）和 `hf8recheck`；`_pdf_label`（:854）負責轉換。新的 AST 測試只掃 `say()`，但 `main()` 會把 `Refused` 的文字印到 stderr（:2579-2582）。以下 8 則仍被 withheld，不在 VOCAB 的字標在括號裡：`refused: tripwire, set: G`（:2323，`tripwire`）、`used_without_matched_ref`（:1285）、`held_rows_already_imported`（:2184）、`relock_needs_unlock`（:290）、`canary_id_space`（:1120）、`undrop_needs_date_reason`（:385）、`reference_sets_missing`（:1033）、`dev_v5_differs`（:1035）。`error: <ExceptionName>`（:2585）也一樣，例如 `error: KeyError` 會被 withheld。phase 2 的情境：G merge 觸發 20 % tripwire，主線程只看到 `withheld: 1` 和 exit 1，分不出這是 spec item 10 的「marking failed，整輪停止」還是其他 refusal。另外 item 10 要求停止時附上計數，這則訊息即使字彙通過也沒有計數。行為是 fail-closed，不會損壞資料。 |
| 🟢 G tripwire 漏算 held | 已修 | `_set_batches` 在 set 含 held 列時加入 `held`（:2143-2149），merge 已改用它（:2321）。held 的 recheck 經 `cmd_apply(batch="held")` 寫進 steps，batch 名就是 `held`（:2136-2137），對得上。測試只到單元層級，merge 的接線是我讀程式碼確認的。 |
| 🟢 novelty kind 的 unsettled | 已修 | apply_decisions 對 NOVELTY_KINDS 拒收 `unsettled`（:2066-2067）。canary 會先被 strip，所以不受影響。adjudicate 等驗證類 kind 仍寫成 `verify-unsettled`。 |

**relay 文法有沒有變鬆：** 新加的字是單字母 `f`／`g`／`i`、`other`／`unknown`、`recheck` 等，都不帶內容；`other: rated`、`unknown: torque` 實測仍被拒。新的 id 形狀只有工具自己產生的 inventory 前綴 `lf`／`lc`／`pf`／`gc`／`gt`／`ga`／`gi` + 12 位 hex，前綴已和 :554、:581、:740、:916 對過。`pv-NNNN`、`hg8-GNN-NN` 也都是工具產生的形狀。round 2 說 hf8 id 是 `hf8-F01-01`，那是 bv2 的 draft 批次名。最終 id 由 bv2.py:2051 的 `f"{prefix}-{n:03d}"` 產生，prefix 是 `hf8`（bv2.py:144），所以修正和測試假設的 `hf8-NNN` 是對的。

## 二、gen1_session.sh（commit 16b506f）

| 項目 | 狀態 | 證據 |
|---|---|---|
| job 還在跑時重跑，只監看、不起第二份 | **部分** | 同一個 group：`pgrep -f '[g]pu_gen1.sh $S $G '`（gen1_session.sh:30）結尾多了空格，G=1 不會再比對到 10–19，會跳過 pack 和啟動，直接 poll，這部分正確。但這個檢查是逐 group 做的，而迴圈每次都從 G=0 開始。情境：boot1 在 group 1（p1b…p6，約 2.45 h）執行中，操作員按 Ctrl-C 或 port-forward 斷線後重跑。G=0 沒有在跑，於是重新 pack，`tar xzf` 解到 group 1 正在用的 `~/rag`，`rm -f done/group0`，再起一個 `gpu_gen1.sh boot1 0`。這份會無條件 `source gpu_boot.sh`（gpu_gen1.sh:13），對 group 1 正在用的 `.venv-gpu` 跑 `uv pip install`；兩份 job 也會共寫 `gen1_status.json`。這違反 GEN1-HOST.md 剛加的「不會重新上傳或啟動第二份」。另一條路：`if SSH "pgrep…"` 在 SSH 失敗（exit 255）時會被當成「沒在跑」，屬於 fail-open。建議：已有 `done/group$G` 的 group 直接跳過；只要有任何 `[g]pu_gen1.sh $S ` 在跑就拒絕啟動；SSH 回 255 時拒絕。 |
| job 已死：印 log、下載、清理 | 已修 | 會印 `tail -n 20` log，路徑和 gpu_gen1.sh 的 `$LOG` 一致（:46）。設 `JOBFAIL` 後跳過 poll，照樣執行 SCP 和 unpack（:58-59），接著 break 到 cleanup（:60）。 |

## 三、新測試在舊程式上會不會失敗

我把 `74b327f^:eval/bv10.py` 複製到 scratchpad，用 `sys.modules` 注入後只跑 `ReviewFixes2`：9 個全部失敗（6 FAIL、3 ERROR）。3 個 ERROR 是因為舊程式缺函式或參數，例如舊 `live_caps` 沒有 `cells`。

## 四、測試結果

- `.venv/bin/python -m unittest test_bv10 test_sealed_guards test_gen1_host test_gen1`：149 tests OK。
- 我唯一寫的檔案在 scratchpad：`/data/tmp/claude-1000/-data-Dexmart-rag/df4e50a7-2a0f-426c-ae92-5a8d78e39878/scratchpad/old/bv10.py` 和 `/data/tmp/claude-1000/-data-Dexmart-rag/df4e50a7-2a0f-426c-ae92-5a8d78e39878/scratchpad/run_old.py`。
- 審核期間 `git status` 多出 `deploy/acceptance.py`、`deploy/logstore.py`、`deploy/parity.py`、`deploy/tests/test_logstore.py` 的修改，以及未追蹤的 `deploy/tests/test_parity_device.py`。這些不是我寫的，應該是另一個 session 的工作。

需上機確認：
- 重跑時對同一個仍在跑的 group，`pgrep` 在 AWS host 上能不能真的抓到 systemd-run unit 裡的 `bash gpu_gen1.sh <S> <G> <deadline>`。
- gen10.py 的 recheck／topic／neardup prompt 如果允許 agent 回 `unsettled`，現在整份 decision 檔都會被拒（fail-closed）。gen10 是 sealed 檔，我沒讀。

未檢查：gen10.py 和所有 sealed 檔（依規定不開）；`hg8-GNN-NN` 和 held.jsonl 實際 id 是否一致；`doc_class_counts` 的 `doc` 值能不能過 relay（之前就有的程式，這次沒改）；host 上的實際行為；`pack` 實際執行。
