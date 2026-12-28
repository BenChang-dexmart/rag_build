# N7 報告：`_TUNNEL_PY` 祖先迴圈保護、奇數假 PID 與 `test_gpu_up_exit_codes` 耗時量測

- 工作副本：`C:\data\tmp\dx\sys1\neon7`（分支 `sys-neon7`，起點 `3a27da5`）
- 基準對照：`C:\data\tmp\dx\neon-base\n7\base.txt`（29 passed, 27 subtests passed, 786.87s；`test_gpu_up_exit_codes` 123.12s）
- 量測腳本與原始資料：`C:\data\tmp\dx\neon-base\n7\probe\`（`run_3x.sh`、`run3x.log`、`probe_ssh_dead.py`、`ssh_dead_xtrace.log`、`probe_result.json`）

---

## 一、改動摘要與行號

僅修改兩個檔案（均維持 LF 換行，實測 `\r` 數量皆為 0；未改動 `C:\data\Dexmart\rag` 或其他檔案）：

1. **`laptop_win.sh`（第 18–24 行，+7 / -1 行，目標 ≤ 10 行）**
   - 將 `_TUNNEL_PY` 原本在 `try` 外的 `skip = {me.pid, *(p.pid for p in me.parents())}` 改為手動逐層往上走 `p = p.parent()`：
     ```python
     skip, p = set(), me
     while p is not None and p.pid not in skip:
         skip.add(p.pid)
         try:
             p = p.parent()
         except psutil.Error:
             break
     ```
   - 依 PM 決定：不使用 `me.parents()`；遇到 `None`、`psutil.Error`（或已走過的 PID）即停止，保留此前已走到的所有祖先於 `skip`；只攔截 `psutil.Error`，非 `psutil.Error` 照常往上拋；不重試、不加 `sleep`。
   - 語法與換行檢查：`bash -n laptop_win.sh` 通過（exit 0）；`CR: 0`（純 LF）。

2. **`eval/sys1/test_laptop_win.py`（`class TunnelPy`，第 543–674 行，+62 / -15 行）**
   - 所有假 PID 全部改為奇數（避免撞上 Windows 4 的倍數真 PID）：`1001`（`bash.exe`）、`1003`（`conhost.exe`，原 `1002`）、`1005`（已結束程序，原 `1003`）、`1007`（`ssh.exe`，原 `1004`），新增測試用 `1009` / `1011` / `1013`，N2 原有 4 個測試語意不變。
   - `FakeProc` 補上 `parent()` 與 `parents()`（委派 `psutil.Process.parents(self)` 以忠實重現修前行為），`run_tunnel_py()` 支援選填 `me_pid`。
   - 新增 `test_ancestor_exited_keeps_visited_ancestors_in_skip`（祖先鏈 `1009 -> 1011 -> 1013`，`1013.parent()` 丟 `psutil.NoSuchProcess`）：驗證 `alive` 與 `reap` 皆不當掉，且 `1011`、`1013` 留在 `skip` 中（不會被 `alive` 當作連線視窗程序、不會被 `reap` 殺掉，僅真隧道程序 `1007` 被殺）。
   - 新增反向測試 `test_ancestor_walk_does_not_swallow_non_psutil_error`：`1011.parent()` 丟 `RuntimeError("unexpected")`，驗證 `alive` 與 `reap` 皆非 0 退出且 stderr 含 `RuntimeError: unexpected`。
   - 未更動 `Laptop` 類別或其他任何既有測試。

---

## 二、修改前的失敗訊息（TDD 驗收 #1）

在修改 `laptop_win.sh` 之前，執行 `pytest -v -p no:cacheprovider eval/sys1/test_laptop_win.py -k TunnelPy`：
- 結果：`3 failed`（皆為 `test_ancestor_exited_keeps_visited_ancestors_in_skip` 之三個 subtest：`alive_only_ancestors`、`alive_with_tunnel`、`reap`），原有 4 個 N2 測試（已改奇數 PID）與反向 `RuntimeError` 測試均通過。
- 失敗 traceback（三個 subtest 均於 `<tunnel_py>` 第 4 行 `me.parents()` 拋出相同未攔截例外）：

```text
SUBFAILED[alive_only_ancestors] eval/sys1/test_laptop_win.py::TunnelPy::test_ancestor_exited_keeps_visited_ancestors_in_skip
SUBFAILED[alive_with_tunnel] eval/sys1/test_laptop_win.py::TunnelPy::test_ancestor_exited_keeps_visited_ancestors_in_skip
SUBFAILED[reap] eval/sys1/test_laptop_win.py::TunnelPy::test_ancestor_exited_keeps_visited_ancestors_in_skip

Traceback (most recent call last):
  File "<string>", line 54, in <module>
    exec(compile(code, "<tunnel_py>", "exec"), {"__name__": "__main__"})
    ~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<tunnel_py>", line 4, in <module>
  File "<string>", line 30, in parents
    return psutil.Process.parents(self)
           ~~~~~~~~~~~~~~~~~~~~~~^^^^^^
  File "C:\data\Dexmart\rag\.venv\Lib\site-packages\psutil\__init__.py", line 622, in parents
    proc = proc.parent()
  File "<string>", line 24, in parent
    raise EXC[err](self.pid)
psutil.NoSuchProcess: process no longer exists (pid=1013)
```

---

## 三、測試結果與基準對照

所有實測均在 Git Bash（`bash -lc`、`PYTHONUTF8=1`）依序單跑，執行前後皆確認連接埠 `2222, 2223, 8810, 8812` 為空（`HELD_PORTS: []`）且無殘留 `dexmart-ssh22` / `dexmart-demo-tunnel` 視窗或程序。

| 項目 | 結果 | 秒數 | 備註 |
|---|---|---|---|
| `bash -n laptop_win.sh` | **通過**（exit 0） | — | 純 LF（`CR: 0`） |
| 修後 `-k TunnelPy` | **6 passed, 8 subtests passed** | 3.12s | 含 N2 原 4 項（奇數 PID）＋新增 2 項 |
| 整組 `eval/sys1/test_laptop_win.py`（基準 `base.txt`） | 29 passed, 27 subtests passed | 786.87s (13m06s) | `test_gpu_up_exit_codes`: 123.12s |
| 整組 `eval/sys1/test_laptop_win.py`（本次 `sys-neon7`） | **31 passed, 32 subtests passed, 0 failed** | **917.68s (15m17s)** | 無新失敗；`test_gpu_up_exit_codes`: **PASSED (145.73s)** |

---

## 四、驗收 #6：`test_gpu_up_exit_codes` 耗時量測與原因分析（只量不改）

### 4.1 單獨依序跑三次 `test_gpu_up_exit_codes`（【事實】）

指令：`PYTHONUTF8=1 /c/data/Dexmart/rag/.venv/Scripts/python.exe -m pytest -v --durations=0 -p no:cacheprovider eval/sys1/test_laptop_win.py -k test_gpu_up_exit_codes`（詳見 `probe/run3x.log`）。

| 次數 | 狀態 | pytest call 秒數 | pytest 總秒數 | 外部 wall 秒數 |
|---|---|---:|---:|---:|
| 第 1 次 | PASSED | 156.00s | 156.12s | 157.15s |
| 第 2 次 | PASSED | 154.15s | 154.28s | 155.32s |
| 第 3 次 | PASSED | 158.92s | 159.03s | 160.14s |

### 4.2 外部量測：整支測試 9 個步驟耗時（【事實】）

由 `probe/probe_ssh_dead.py` 在不改產品程式的前提下，以與 `Laptop.setUp()` 相同的假 `aws`/`ssh`/`scp` 環境依序執行 `test_gpu_up_exit_codes` 的全部 9 次 shell 呼叫（其中第 7 步用 `bash -x` 搭配無子程序開銷的 `$EPOCHREALTIME` 與 `BASH_XTRACEFD=9` 輸出到 `probe/ssh_dead_xtrace.log`）：

| 步驟 | 內容 | 耗時 | 佔比 | exit |
|---|---|---:|---:|---:|
| 1 | `gpu_up.sh` (`mode=expired`) | 0.456s | 0.3% | 2 |
| 2 | `gpu_up.sh 00:00` (`mode=one_miss`) | 9.171s | 5.8% | 0 |
| 3 | `demo_up.sh --tunnel-close` | 5.118s | 3.2% | 0 |
| 4 | `gpu_up.sh 00:00` (`mode=capacity`) | 0.896s | 0.6% | 1 |
| 5 | `gpu_up.sh` (`mode=other`) | 0.782s | 0.5% | 3 |
| 6 | `gpu_up.sh 25:99`（bad time） | 0.154s | 0.1% | 3 |
| **7** | **`gpu_up.sh`（`ssh_dead`，40 圈）** | **129.019s** | **81.8%** | **4** |
| 8 | `gpu_up.sh`（unlink `ssh_dead` → host up） | 7.003s | 4.4% | 0 |
| 9 | `demo_up.sh --tunnel-close`（cleanup） | 5.144s | 3.3% | 0 |
| 合計 | — | **157.743s** | 100.0% | — |

### 4.3 `ssh_dead` 40 圈逐圈耗時拆解（【事實】）

- 迴圈前（`source laptop_win.sh`、`aws sts`、`listening 2222`、`start-instances`、`wait`、`ssm describe`）：**1.014s**。
- 40 圈迴圈合計：**127.935s**（佔第 7 步 99.2%），`tunnel dexmart-ssh22 opened` 僅出現 1 次（第 1 圈）。
- **第 1 圈（7.256s）**：`tunnel_alive`（無視窗）`1.863s` ＋ `tunnel_open`（含 `tunnel_close`、啟動 `conhost.exe`、輪詢 `tunnel_alive`）`5.267s` ＋ 假 `ssh` `0.061s` ＋ `sleep 0` `0.065s`。
- **第 2–40 圈（共 39 圈，合計 120.680s）**：

| 呼叫項目 | 39 圈合計 | 佔比 | min | median | mean | p95 | max |
|---|---:|---:|---:|---:|---:|---:|---:|
| **單圈總計** | **120.680s** | 100.0% | 2.854s | **3.015s** | 3.094s | 3.754s | 4.419s |
| `tunnel_alive`（`python3 -c "$_TUNNEL_PY" alive`） | **114.911s** | **95.2%** | 2.711s | **2.878s** | 2.946s | 3.584s | 4.207s |
| 假 `ssh`（MSYS2 bash script） | 2.818s | 2.3% | 0.055s | 0.069s | 0.072s | 0.096s | 0.117s |
| `sleep 0`（`/usr/bin/sleep`） | 2.932s | 2.4% | 0.057s | 0.068s | 0.075s | 0.125s | 0.148s |
| 其餘 bash 語句 | 0.019s | <0.1% | 0.0003s | 0.0005s | 0.0005s | 0.0008s | 0.0009s |

### 4.4 單次 `tunnel_alive`（`_TUNNEL_PY alive`）內部階段拆解（【事實】）

在假 `dexmart-ssh22` 視窗開啟時，外部實測 10 次樣本（量測當時筆電 16 邏輯核心、OS 總程序數 ~270–273、`bash.exe`/`conhost.exe` 共 10 個、marked roots 2 個、tree 內程序 6 個）：

| 階段 | min | median | mean | max | 佔比（對 2.744s） |
|---|---:|---:|---:|---:|---:|
| 直接呼叫完整 `_TUNNEL_PY alive` | 2.648s | **2.744s** | 2.749s | 2.932s | 100.0% |
| ↳ `python.exe` 啟動＋`import psutil` | 0.090s | **0.101s** | 0.105s | 0.140s | 3.7% |
| ↳ `me = psutil.Process()`＋走祖先（`parents`） | 0.280s | **0.289s** | 0.294s | 0.324s | 10.5% |
| ↳ `process_iter(["name"])`＋`marked(p)`（含重複 `p.name()` 與 10 次 `cmdline()`） | 1.328s | **1.382s** | 1.387s | 1.434s | **50.4%** |
| ↳ `console(p.pid)` 第 1 次（啟動子 `python.exe`＋`AttachConsole`） | 0.244s | **0.272s** | 0.272s | 0.316s | 9.9% |
| ↳ `console(p.pid)` 第 2 次（再啟動第 2 個子 `python.exe`） | 0.397s | **0.441s** | 0.434s | 0.466s | **16.1%** |
| ↳ `p.children(recursive=True)`（對 6 個程序各掃一次全機程序表） | 0.206s | **0.223s** | 0.226s | 0.277s | 8.1% |
| ↳ `candidates` 建立（`psutil.Process(pid)`） | 0.000s | 0.0001s | 0.0001s | 0.0002s | <0.1% |

以上 7 項中位數加總 `2.708s` 與完整實測 `2.744s` 幾乎一致（差 0.036s 為行程結束與測量邊界）。這代表 `ssh_dead` 40 圈合計會建立 **120+ 個 Python 行程**（每圈 1 個主 Python ＋ 2 個 `console()` 子 Python）、80+ 個 MSYS2 行程，並對 Windows 執行數百次全機程序掃描與數萬次 `OpenProcess`／程序名查詢。

### 4.5 為什麼 2026-12-28 出現 132 秒、338 秒與超時（>300 秒）？

1. **【事實】`timeout=300` 設在單次 `self.sh(...)` 上（`test_laptop_win.py:139`），而非整支測試上。**
   `test_gpu_up_exit_codes` 共呼叫 9 次 `self.sh`（含 cleanup）。只要第 7 步 `ssh_dead` 單次低於 300 秒（例如 ~270–295 秒），加上其餘 8 步（空閒時 28.7 秒、忙碌時可放大到 ~45–60 秒），整支測試總秒數就會落在 **338 秒且仍然 PASSED**；一旦 `ssh_dead` 本身超過 300 秒（平均每圈 > ~7.3 秒），就會在 `subprocess.run(..., timeout=300)` 直接拋 `TimeoutExpired`。
2. **【事實】即使在本次未跑其他重工作的環境下，同一次 40 圈內單圈 `tunnel_alive` 就已從 2.71s 抖動到 4.21s（1.55 倍），且基準 `base.txt`（123.12s）與本次 4 次執行（145.73s、156.12s、154.28s、159.03s）之間已差 ~36 秒。**
3. **【推測】132 秒 vs 338 秒／超時（約 2.5 倍差距）的主因是筆電當下的系統負載與程序總數放大了每圈 `tunnel_alive` 的固定成本。**
   單圈 95.2% 時間耗在大量 Windows 行程建立（3 個 `python.exe`/圈）與全機程序列舉（`process_iter`＋每程序再呼 `p.name()`＋6 次 `children(recursive=True)`）。當筆電同時有其他高負載工作（如其他測試/代理/建置、大量背景程序、或 Windows Defender 即時掃描新建 Python 行程與 `OpenProcess` 查詢）時，每圈 `tunnel_alive` 只要從 ~2.6–3.0 秒拉長到 ~6.5–7.6 秒，乘以 40 圈就會把 `ssh_dead` 從 ~110–129 秒推到 ~265–310 秒，正好跨過 300 秒單步上限。
4. **【事實＋推測】關於 N2 未修前 `NoSuchProcess` 導致意外重開視窗的可能性：**
   - 【事實】`test_gpu_up_exit_codes` 第 182 行斷言 `self.assertEqual(out.count("tunnel dexmart-ssh22 opened"), 1, out)`。
   - 【事實】若 N2 未修前在 40 圈內真的因 `NoSuchProcess` 觸發二次 `tunnel_open`，則 `opened` 次數會 ≥ 2，該斷言會讓測試直接 FAIL（除非在到達第 182 行前先超時）。
   - 【推測】因此 2026-12-28 沒修的版本跑出 **338 秒仍通過** 那次，並非因為重開視窗，而是因為當下系統負載讓 40 圈 `tunnel_alive` 變慢（上述第 3 點）；而超時那次同樣最可能由系統負載導致（無法完全排除未修版在超時前也曾因 `NoSuchProcess` 觸發額外 `tunnel_open`，每次額外增加 ~5 秒以上）。

### 4.6 縮短耗時的只讀建議（最多兩項，本次未改動產品程式）

1. **減少 `_TUNNEL_PY` 的重複全機程序掃描與子行程數（不改外部行為）：**
   實測單次 `tunnel_alive` 中 `process_iter(["name"])`＋`marked(p)` 佔 **50.4%（1.38s）**，主因是 `marked(p)` 呼叫 `p.name()` 重查了所有 ~273 個程序（未重用 `p.info["name"]`），接著 `p.children(recursive=True)` 又重複掃全機程序 6 次（0.22s），且 `console()` 連續啟動兩次子 `python.exe`（0.71s）。若改用 `p.info["name"]`、在單次 `process_iter(["name", "ppid"])` 建 parent→children 映射，並將兩次 `GetConsoleProcessList` 合併在同一子行程內確認，預期可將單次 `tunnel_alive` 縮短過半。
2. **比照 `GPU_UP_RETRY_S` / `GPU_UP_WAIT_S`，為 `gpu_up.sh` 的 40 圈 `ssh` 重試加可覆寫上限（例如 `GPU_UP_SSH_TRIES`，預設維持 40）：**
   測試環境設為例如 3–5 圈仍可驗證「活著的視窗不重開」與 exit 4，可讓測試中 `ssh_dead` 由 ~129 秒降至 ~15–20 秒，同時完全不影響真實開機時的 40 次重試行為。

---

## 五、還有什麼沒驗

1. **【事實】`gpu_up.sh` 第 20 行與 `eval/sys1/demo_up.sh` 第 42 行寫死 `source /data/Dexmart/rag/laptop_win.sh`：**
   本次依規定不動主目錄 `C:\data\Dexmart\rag`，也不改 `gpu_up.sh`/`demo_up.sh`。因此整組 `Laptop` 測試（25 項）載入的是主目錄 `3a27da5` 的 `laptop_win.sh`；本次在 `C:\data\tmp\dx\sys1\neon7\laptop_win.sh` 的修改，係由 `TunnelPy`（6 項，直接讀取 worktree 的 `laptop_win.sh`）與 `bash -n` 驗證。合併到主目錄 `C:\data\Dexmart\rag` 後，建議再重跑一次整組 `test_laptop_win.py` 確認整合路徑。
2. 未連線真實 AWS、未啟動 GPU 主機、未透過真實 SSM/SSH 驗證。
3. 未人為施加高系統負載以實地重現 338 秒或 >300 秒超時；132 秒 vs 338 秒的系統負載歸因已如實標記為【推測】。
