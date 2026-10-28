# reviewer: gpu_llm1.sh host fixes (LLM-1 dev session r1)

2026-10-28. Delegated by claude_2. The review text follows verbatim. claude_2 applied the optional item (the install check moved after `source ./gpu_boot.sh`, so a failure lands in the log).

結論：可以合併

這次改動沒有 🔴 或 🟡。你要我查的四點逐一看過，都正確：

- **`set -uo pipefail` 與運算順序**：bash 的 `&&` 和 `||` 優先權相同、由左往右結合，所以 L23–24 解讀為 `(A || {B && C;}) || {echo; exit 1;}`，三種情況都對：
  - `Python.h` 已存在：兩個 group 都跳過。
  - `apt-get update` 失敗：`&&` 短路，group 回傳非 0，走到 `exit 1`。
  - `apt-get install` 失敗：同樣 `exit 1`。
  - 沒有新增變數，`set -u` 不受影響。L23 行尾的 `\` 後面接 `||`，換行沒有問題。
- **環境變數能否傳到各 model 的 python process**：L21 在最上層 `export`，`run_llm` 的 pipeline 子行程（L35）、latency 迴圈（L54）、rerank（L44）都會繼承。`llm1_host.py:34` 的 `os.environ.update(NO_TELEMETRY)` 只設那三個 key，L130 只設 `VLLM_ENABLE_V1_MULTIPROCESSING`，兩處都不會蓋掉 `VLLM_USE_FLASHINFER_SAMPLER`。
- **會不會改變已存的輸出**：`llm1_host.py:139` 設 `SamplingParams(temperature=0.0, ...)`，沒有設 top_k／top_p；L134 的 `generation_config="vllm"` 也不會從 HF 帶進預設 top_p。所以走的是 greedy argmax，換掉的 top-k/top-p sampler 根本不會用到，token 不變。這次 session 從頭到尾都已手動套用兩個修正，同一批結果裡不會混到兩種 sampler 的輸出。

| 嚴重度 | 位置 | 問題 | 失敗情境 | 建議 |
|---|---|---|---|---|
| 🟢 可選 | /data/Dexmart/rag/gpu_llm1.sh:23-24 | 安裝檢查排在 `source ./gpu_boot.sh` 前面，那時 `exec > >(tee "$LOG")` 和 `mkdir -p gpu_job/out` 都還沒執行 | apt 失敗時，`PYTHON3.12-DEV INSTALL FAILED` 和 apt 的 stderr 只出現在終端機，不會寫進 `$LOG`；也不會產生 `$RES`，事後沒有 log 可以帶回 | 如果要留下紀錄，把 L22–24 移到 L25 之後（安裝要在第一次 import triton 之前完成，L28／L29 才會用到，移過去仍然來得及） |

需上機確認：
- 寫死的 `/usr/include/python3.12` 只在 venv 用系統 python3.12（Ubuntu 24.04）時才對。如果 `uv` 改用自己管理的 Python，triton 會去找另一個 include 路徑，這個檢查就沒有作用。
- 開機不久時 unattended-upgrades 可能還佔著 dpkg lock，`apt-get install` 可能因此失敗。失敗會 `exit 1`，屬於安全失敗，重跑即可。
- `sudo VAR=val cmd` 依賴 sudoers 允許在命令列設環境變數（ssm-user 是 `NOPASSWD:ALL`，通常沒問題）。手動跑的那次不一定是完全相同的指令。
- vLLM 0.32.0 是否仍然認得 `VLLM_USE_FLASHINFER_SAMPLER`：只有本次 session 跑成功當間接證據，沒有讀過 vLLM 原始碼。

未檢查：主機上的實際行為（apt、sudo、triton 的 include 路徑）；vLLM 0.32.0 原始碼；`gpu_boot.sh` 的其他呼叫端（gpu_s1/s2/s3.sh）；未追蹤的 `eval/results/LLM1*` 檔案內容；runbook 文件有沒有寫到這兩個手動步驟。
