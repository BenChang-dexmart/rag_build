# GPU 主機（Linux）全套測試的失敗歸因（2026-12-24）

## 結論

- 比基準多出的 70 項失敗，本頁歸因 43 項；`test_reboot`、`test_app`、`test_ops` 共 27 項由 PM 查（見後），也沒有產品缺陷。5 項「通過的測試消失」全部歸因。
- **找到 1 個程式缺陷：`gpu_a2.sh` 在這台主機上認不出「還有一場在跑」。** 它是 GPU 測試的啟動腳本，不在客服服務裡。
- 客服服務的程式：這 43＋5 項裡沒有找到缺陷。但 `test_e2e` 5 項和 `test_tiers` 7 項在主機上根本沒跑到測試內容，**不能當成那些功能在 Linux 上正常的證據**。

| 判定 | 新增失敗 | 消失或跳過 |
|---|---:|---:|
| 主機缺東西 | 25 | 4 |
| 隔離造成 | 0 | 0 |
| 名稱改變（基準就失敗） | 16 | 0 |
| 測試沒跟上已決定的改變 | 1 | 1 |
| **程式缺陷** | **1** | 0 |
| PM 查的 27 項（移機後的改變 25、測試擺法 1、主機缺東西 1） | 27 | 0 |
| **合計** | **70** | **5** |

比對：基準 `34cfd45`（另一台 Linux，Python 3.14）對 `0dd1d91`（GPU 主機，Python 3.12.3、pytest 9.2.0）。主機結果 2401 passed、75 failed、15 error、26 skipped，另有 27 個失敗的 subtest。紀錄在 `gpu_job/sys1/demo/accept-20261224/suite/`（`result.json`、`pytest.log`、`suite.log`）。

筆電核對用的 checkout 停在 `31c71e6`，和 `0dd1d91` 只差 `docs/TASKS.md`。

證據欄：**紀錄**＝主機的 `pytest.log` 直接寫出原因；**筆電重現**＝在 Windows 筆電跑出同樣結果，不是 Linux 上的驗證；**推測**＝沒有跑出來證明。

## 新增失敗（43 項）

| 測試 | 數量 | 原因 | 證據 | 判定 |
|---|---:|---|---|---|
| `eval/a2/test_gpu.py::test_a_run_still_going_is_left_alone` | 1 | 見下一節 | 紀錄：預期 exit 3，得到 0，而且印出 `the host is shutting down`。`cmp` 的行為是推測 | **程式缺陷** |
| `deploy/tests/test_tiers.py` 全部 | 7 | 主機沒有 `sentence_transformers`，載不了 granite 查詢模型。只有第一項是這個錯誤；後 6 項是 pytest 重用失敗的 `setUpClass` 時的 `assert not self._finalizers`，不是另外 6 個問題 | 紀錄：`No module named 'sentence_transformers'`。筆電重現：擋掉這個套件後同樣是 1 個 `SystemExit` 加 6 個 `AssertionError` | 主機缺東西 |
| `deploy/tests/test_e2e.py` 全部 | 5 | 同上：L3 worker 啟動時載不了模型，狀態變成 `refused` | 紀錄只有 `('refused', 'start_refused')`，沒有寫原因。筆電重現：擋掉 `sentence_transformers`、`openvino` 後，worker 的說明是 `a new question needs the local granite encoder … No module named 'sentence_transformers'`，5 項同樣 error。主機上是同一句，屬推測。這兩檔測的是舊的搜尋模式；主機裝的是 t48 | 主機缺東西 |
| `eval/flow1/test_job.py::TestLauncherS2` | 7 | `flow1s2_launch.sh:153` 寫死 `cd /data/Dexmart/rag-flow1`（舊 worktree），測試包沒有這個資料夾 | 紀錄：6 項直接寫出 `cd: /data/Dexmart/rag-flow1: No such file or directory`；`test_truth1_launch…` 只有 exit 1（預期 2）。筆電有這個資料夾，同一個指令 `--truth1 --dry-run` 得到 exit 2。腳本與基準相同；補上資料夾後 7 項都會通過，屬推測 | 主機缺東西 |
| `test_demo_switch.py::test_dry_run_is_pure`（`demo_switch.sh`、`demo_switch_watch.sh`） | 2 | 兩支腳本第 4 行寫死 `cd /data/Dexmart/rag-post`，測試包沒有 | 紀錄：同樣的 `cd` 錯誤。筆電有這個資料夾，兩個 `--dry-run` 都是 exit 0。腳本與測試和基準相同 | 主機缺東西 |
| `test_fact4_gpu.py::Fact4Tests::test_shell_syntax_and_side_effect_free_dry_runs` | 1 | `fact4_watch.sh:4` 寫死 `cd /data/Dexmart/rag-post` | 同上；筆電的 `--dry-run` 是 exit 0 | 主機缺東西 |
| `test_swap.py::Pictures` | 3 | 主機和測試包都沒有 `pypdfium2`；`suite_host.sh` 開頭的缺件清單沒有檢查它。只有換手冊的工具（`corpus_v3/swap.py`、`gen_gates.py`）用它，服務不用。測試在基準之後加入 | 紀錄：`No module named 'pypdfium2'`。筆電重現：有這個套件時 3 項通過 | 主機缺東西 |
| `test_package2.py::Parity` 的 subtest | 14 | pytest 9.2.0 把名稱由 `id='bv0-001'` 改成 `id="'bv0-001'"`，比對時一邊算新增、一邊算消失 | 逐項核對：去掉多的引號後，16 項都對得到基準裡失敗的項目，錯誤訊息逐字相同（`LLM1_freeze.json part 1 does not hold what is in use (3a)`） | 名稱改變 |
| `test_package.py::Guards::test_3b_llm1_json` 的 subtest | 2 | 同上（`mut='fit'`、`mut='top'`） | 同上 | 名稱改變 |
| `deploy/tests/test_os_users.py::test_26_systemd_units_installed` | 1 | 測試要求 `deploy/install/*.service` 全部裝在系統裡；t48 的安裝刻意不裝 `dexmart-rag-worker-*`（沒有 22:30 停機時段，`install.sh` 第 10 步）。基準因為沒安裝而跳過，所以從沒比對過 t48 的安裝 | 紀錄：找不到 `dexmart-rag-worker-stop.service`；`install.sh` 的 `case … dexmart-rag-worker-*) continue`，從 `b4f0837`（2026-11-10）起。測試改好後，還會碰到 `worker@.service` 用的是 `t48/` 那一份，屬推測 | 測試沒跟上已決定的改變 |

## 程式缺陷：`gpu_a2.sh` 認不出還在跑的一場

- 位置：`gpu_a2.sh:23`，`! cmp -s $root/BOOT /proc/sys/kernel/random/boot_id || exit 3`。
- 現象：`BOOT` 的內容就是現在的 boot id、也沒有 `DONE`，應該 exit 3、什麼都不碰；主機上卻照常開新的一場，並把主機關機。
- 為什麼是這一行：資料夾在、`DONE` 不在，三個條件只剩 `cmp` 會讓它放行，所以主機上的 `cmp -s` 沒有回答「相同」。
- 原因（**已在主機證實**，2026-12-24 02:42，diffutils 3.10）：`/proc` 的檔案大小顯示為 0，`cmp -s` 先比大小就說不同；同一個內容直接比得到 1，經 `cat` 比得到 0。筆電的 `cmp` 3.12 沒有這個問題（exit 3）；換成先比大小的替代品，同一行就變成 exit 0。
- 影響：在這台主機上，有一場還在跑時再執行一次，會把它的資料夾改名並開第二場；執行 `--fetch` 會把主機關掉，跑到一半的那場就斷了（由程式碼判斷）。所有 `.sh` 檔裡只有這一處用 `cmp`。
- 建議：改成 `cat /proc/sys/kernel/random/boot_id | cmp -s $root/BOOT -`，或直接比兩邊的 `$(cat …)`。沒有改。
- 確認用的指令：`cat /proc/sys/kernel/random/boot_id >/tmp/b; cmp -s /tmp/b /proc/sys/kernel/random/boot_id; echo $?; cmp --version | head -1`（印 1 就證實）。
- 修好之前不要在主機上用 `gpu_a2.sh`。

## 通過的測試消失或改成跳過（5 項）

| 測試 | 數量 | 原因 | 證據 | 判定 |
|---|---:|---|---|---|
| `deploy/tests/test_prod1_job.py`：`TestHostFix1Restore` 3 項、`test_host_fix8_the_pinned_index_files_are_the_packs` | 4 | 測試要讀 `/data/Dexmart/rag-post/gpu_job/mvp3_job_demo_2997be4.*`，測試包沒有帶；README「測試寫死的外部路徑」已列 | 紀錄的跳過訊息：`no local copy of the 2997be4 pack`、`… manifest`、`the 2997be4 pack is not on this machine` | 主機缺東西 |
| `eval/sys1/test_demo.py::TestDemo::test_down_and_extend` | 1 | `d186705` 刪除；`demo_up.sh` 從此只在 Windows Git Bash 執行，改由 `test_laptop_win.py` 的 `test_records`、`test_extend`、`test_down_*` 測。那個檔在 Linux 整檔跳過 | commit `d186705` 的差異 | 測試沒跟上已決定的改變（測試已移走，不用修） |

「其他消失」16 項就是上面名稱改變的那 16 項。

## test_reboot、test_app、test_ops（27 項，PM 查）

| 測試 | 數量 | 原因 | 證據 | 判定 |
|---|---:|---|---|---|
| `eval/run2/test_reboot.py::TestLaptop` | 25 | 測試會真的執行 `gpu_up.sh`。它在 `d186705` 移機後只支援 Windows Git Bash，`laptop_win.sh:9` 在 Linux 直接拒絕（exit 4），所以每一項都停在「gpu_up.sh did not start the host」 | 紀錄的訊息，加上 `laptop_win.sh:7-9` 的程式 | 測試沒跟上已決定的改變 |
| `deploy/tests/test_app.py::TestStateRoot::test_30i…` | 1 | 第三個檢查（`:395`）假設專案的上一層也在 git 裡；測試包的 `.git` 就在專案這一層。前兩個檢查（拒絕把資料放進 git）都通過 | 紀錄的行號；讀 `deploy/config.py:143` | 測試環境的擺法 |
| `deploy/tests/test_ops.py::Ops::test_35_rollback…` | 1 | 要用真索引與 granite 查詢模型，主機沒有 `sentence_transformers`；`host-run.md` 第 5 步事先列過 | 紀錄：503；原因是推測，沒有單獨重現 | 主機缺東西 |

## 定版重跑，2026-12-24 早上（521b7f0）

2,440 通過、102 失敗、15 錯誤、26 跳過。和基準比：新增失敗 69、消失 5，全部在上面已歸因的項目裡，沒有新的。`eval/a2/test_gpu.py::test_a_run_still_going_is_left_alone` 修好後通過。結果在 `gpu_job/sys1/demo/accept-20261224c/suite/`（不 commit）。

## 建議處理

1. 修 `gpu_a2.sh:23`，下次在主機重跑 `eval/a2/test_gpu.py`。
2. `test_26_systemd_units_installed` 依安裝方式（t48 或搜尋）決定要比哪些檔。
3. 下次測試包可補 `pypdfium2`。`rag-flow1`、`rag-post` 要嘛帶進測試包（`demo_switch.sh` 會執行 `rag-post` 裡的腳本，空資料夾不夠），要嘛由測試把路徑換掉。
4. 用 pytest 9.2.0 重做基準，subtest 名稱的 16 項就不會再出現。

筆電重現用的替換程式：`C:/Users/ben.chang/AppData/Local/Temp/claude/s/708904222001/scratchpad/shim2/`（`say.py` 擋套件並印出 worker 拒絕的原因）、同層 `attr/bin/cmp`（先比大小的替代品）。沒有改產品程式和測試。
