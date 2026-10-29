# Benchmark-10 pilot-mode fix — reviewer（2026-10-29，commit 8580330）

原文由 claude_2 照 reviewer 回覆存檔（reviewer 唯讀），未刪改。

---

結論：需要修改

判定：有條件通過。我沒找到任何會寫進完整工作目錄、ledger、marks 或 canaries 的路徑。有兩項 🟡 應修：一項是本 commit 的 yield 分子；一項是 commit 之前就有的寫入路徑，會逃出 pilot。

| 嚴重度 | 位置 | 問題 | 失敗情境 | 建議 |
|---|---|---|---|---|
| 🟡 應修 | /data/Dexmart/rag/eval/bv10.py:1031-1039（`proposal_yields`） | 分子 k 算的是 inventory 裡所有 `gate_kind == cls` 且 `scope`（或 `doc_id`）相符的 assignable 列，沒有限定為來自該 scope 提案檔的列。`_src` 有寫進 gate 列，`inventory_rows` 也原樣保留，但這裡沒用。分母 n 卻只算提案檔的行數，也沒檢查 k ≤ n。這不符合 item 3e「y_s = assignable / proposed」。 | 情境一：pilot 裡，orchestrator 先跑 `gate-add abstain <系統性來源檔> <audit>`（item 3e 來源 1），其中 6 列 scope 是 pji57；20 個提案只有 2 個 assignable。算出 y = 8/20，volume = ⌈4/(0.4×0.85)⌉ = 12，正確應是 y = 2/20、volume = 48。情境二：pji57 提案檔裡的列被 agent 寫成 `scope: generic`。generic 的 k 可能超過 n（例如 40/20），volume = 12，低於 target 20；pji57 則報 `exhausted`。兩種情況都不會被拒絕。 | k 只數 `_src == f"gate/abstain.{scope}.jsonl"`（I-ABSTAIN 數 `gate/iabstain.jsonl`）的列。k > n 時拒絕。 |
| 🟡 應修（commit 之前就有，不在本 diff） | /data/Dexmart/rag/eval/bv10.py:2520-2536（`cmd_pool`） | pilot 模式下不拒絕，會寫 `gen1_sets.BENCH10_POOL`（`eval/results/Bench10_pool.json`，目前不存在）。這不是完整工作目錄，但它是 Generation-1 會綁定的完整產物。整個工具裡，pilot 可寫到 WORK/BASE lock 以外的地方，只有這一處。 | 有人在 pilot 跑完 `merge --dry` 後多跑一次 `BV10_PILOT=1 bv10.py pool`：pilot 的 hf8 eligible 清單會寫進 Bench10_pool.json。`gen1_sets.pool_check` 只檢查 `hf8_sha256` 綁定，所以會通過，Generation-1 就會用到 pilot 的 pool。 | 開頭加 `if PILOT: raise Refused("refused: pilot")`，或 pilot 只寫 `WORK/pool.json`。 |
| 🟢 可選 | /data/Dexmart/rag/eval/bv10.py:1050、1081-1083 | n = 0（該 scope 根本沒有提案）也報 `exhausted: 1`，而 item 3e 的「exhausted」是指 y = 0。 | `gate/iabstain.jsonl` 只有 canopen 的列時，mit 會印 `exhausted: 1`，紀錄就錯了。依 ruling (b)，I-ABSTAIN 只做紀錄，所以影響低。 | n = 0 時另印 `proposed: 0` 而不是 exhausted，或直接拒絕。 |
| 🟢 可選 | /data/Dexmart/rag/test_bv10.py:1289-1298 | 「exact arithmetic」測試分辨不出 float 與 Fraction：所列案例在 float 下結果也一樣（17/(1.0×0.85) 的 float 值正好是 20.0）。這個測試在舊 code 上也通過。 | 把 Fraction 改回 float，測試照樣全過。但 generic t=20、k/n=16/17 時，float 得 26，正確是 25（我窮舉 n ≤ 40 找到 6 組這類差異）。 | 加一個 `v(20, Fraction(16, 17)) == 25` 之類的案例。 |

**逐項檢查結果**

- **Pilot 隔離：**
  - 工具裡 `BASE` 只出現在 `gen10_path`、`lock_paths` 和 lock.json 的讀寫（這是設計上共用的單一 lock），以及 full 模式 `used-topics` 讀 `BASE/pilot`（方向是 full 讀 pilot）。
  - `inv-check` 用 regex 限定檔名。其他吃 FILE 參數的命令（`gate-add`、`completeness`、`canary` 等）沒有限制路徑，`../` 或絕對路徑可以讀到外面，但寫入一律落在 WORK。brief 只給 `{W}` 下的相對路徑。
  - `merge` 在 pilot 一律強制 dry，dry 時在任何寫入之前就 return。pilot 的 `inv-hash`、`assign` 不會呼叫 `lock_record`。
  - gen10.py 內部：`W` 和 `T` 都由 `BV10_PILOT` 決定；brief 裡沒有 `../`；`{R}` 只用在 corpus.json 與 index 的讀取指示；沒有任何 brief 執行 `lock`、`unlock`、`pool` 或 `gate-add`。
  - 提案 brief 的欄位與工具的對應（只檢查真假，不印內文）：每個 scope 的 brief 都指定 `scope` 欄位與其值；I-ABSTAIN brief 有 `doc_id`。
- **Full 模式：** `coverage_batches` 在非 pilot 時原樣回傳 sections；`used-topics` 的 full 分支邏輯沒變；`inventory_rows` 換成 `pilot_batches()` 結果相同。`test_full_mode_*` 都通過。
- **agreement / inv-merge / used-topics：** 只涵蓋 pilot 的 batch，`pilot_no_extraction`、`sections_missing`、`double_extraction_missing`、`extraction_missing`（double_all 時需兩個 run）都會拒絕，屬 fail-closed。
  - 依 ruling 4 的順序（先 inv-merge，再 used-topics，然後提案），pilot 的 used-topics 必然是 0 個 key：`topic_key` 只在 gate 列上，當時也還沒 marks。這符合 ruling 字面，不是 bug；後果是 pilot 的 y_s 偏低、full round 的 volume 偏高（偏保守）。
- **target_s 與 volume：** 算出 abstain 為 generic 20，pji57、pji78、pji106、canopen、mit 各 4；i-abstain 為 canopen 15、mit 15。符合 ruling 2 和 ruling (a)/(b)。
  - 公式 ⌈t/(y×0.85)⌉ 上限 10t，抽驗：t=4、y=3/20 得 32；t=20、y=17/20 得 28。
  - relay 文法接受全部 6 個 scope 的輸出行。
- **Lock 與 H1：**
  - `lock_check` 在 full 和 pilot 都通過；狀態為 `unlocked False`；17 個檔案沒有 mismatch。
  - 歷史依序是 lock 20:10、unlock 2026-10-29（reason `pilot-mode-fix`）、lock 20:23，commit 在 20:24。
  - eval/bv10.py、gen1_sets.py 工作樹乾淨。
  - `sha256(gen10.py)` = ff0246fd…16bc，等於 `gen1_sets.GEN10_SHA256`，也等於 lock 記錄的值。
- **新測試在舊 code 上的表現：**
  - 我把 8580330^ 解到 scratchpad，換上新的 test_bv10.py 和 gen1_sets.py 執行：19 個新測試中 12 個 ERROR、2 個 FAIL。
  - 在舊 code 上仍通過的 5 個：`test_full_mode_is_unchanged`、`test_pilot_briefs_name_no_path_outside_the_pilot_dir`、`test_the_installed_gen10_is_the_pilot_aware_one`（這 3 個讀的是已安裝的新 gen10）、`test_full_mode_used_topics_is_unchanged`（迴歸保護，本來就該過）、`test_volume_formula_is_exact…`（見上方 🟢）。

**測試：** `.venv/bin/python -m unittest test_bv10 test_sealed_guards test_gen1_host test_gen1`，共 172 個測試，結果 OK（2.8 s）。

另外說明：為了確認 scope 欄位的對應，我在自己的終端輸出中印出約 25 字元的提案 brief 片段；本報告沒有引用任何 brief 內文。

未檢查：舊版 gen10.py（bytes 已不在，3 個 gen10 brief 測試無法對舊版驗證）；orchestrator 實際會不會把系統性 ABSTAIN 列以 `abstain` kind gate-add 進 pilot；/home/ben/dexmart-rag-sealed/ 下 gen10.py 以外的檔案內容（lock.json 只透過工具讀取事件名稱、日期、unlock reason 和比對結果）；`refs`、`assign`、`slots`、`canary` 等本次沒動的命令內部邏輯；任何真實 agent run。
