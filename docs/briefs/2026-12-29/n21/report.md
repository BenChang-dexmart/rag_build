# N21 回報：只刪不加（移除五個不採用開關與三個文字檔）

- 工作副本：`C:\data\tmp\dx\sys1\neon21`（分支 `sys-neon21`，起點 `d47f89f`；未 commit、未 push）
- 開關只讀清單：`C:\data\tmp\dx\neon-base\n21\switches.md`（現存 77 個 `DEXRAG_*`）

## 一、刪了什麼（檔名與行數）

| 檔案 | 變動 | 內容說明 |
|---|---:|---|
| `look_again.py` | `+3 / -62`（淨刪 59 行） | 移除 `Path`/`sys` 未用匯入（原 L14, L16）、`THINK_EFFORTS`（L31）、`THINK_APPEND`（L34）、`think_max_tokens()`／`think_sampling()`／`think_append_path()`（L47–79）、`_think_messages()`（L287–297）、`_run_think()` 內環境變數覆寫與 `note["config"]` 與 `except FileNotFoundError` 分支（L308–318, L337–340）；改為直接使用固定常數 `THINK_MAX_TOKENS=1500`、`THINK_SAMPLING`（`temperature=1.0`、`reasoning_effort="low"`）與未附加文字的 `first_messages`。 |
| `mvp4.py` | `+0 / -7`（淨刪 7 行） | 移除 `off_align_on()`（原 L169–171）與 `messages()` 內附加 `off_align.txt` 的兩行（L608–609）。 |
| `deploy/config.py` | `+2 / -2`（移除 5 個名稱） | 自 `ENGINE_ENV_ABSENT`（L31–32）移除 `DEXRAG_THINK_MAX_TOKENS`、`DEXRAG_THINK_TEMP`、`DEXRAG_THINK_EFFORT`、`DEXRAG_THINK_APPEND`、`DEXRAG_OFF_ALIGN`。 |
| `llm1_prompts/flow/thinkagain_append.txt` | 整檔刪除（0 行） | 不採用之附加文字空檔。 |
| `llm1_prompts/flow/thinkagain_concise.txt` | 整檔刪除（5 行） | 不採用之 `DEXRAG_THINK_APPEND=concise` 附加文字檔。 |
| `mvp4_prompts/off_align.txt` | 整檔刪除（5 行） | 不採用之 `DEXRAG_OFF_ALIGN=1` 附加文字檔。 |
| `test_look_again.py` | `+84 / -87`（刪 6 舊測試、增 1 逐位元組基準鎖定測試） | 見下方「三、刪掉的測試清單與原因」。 |

- 換行格式檢查：四個修改檔（`look_again.py`、`mvp4.py`、`deploy/config.py`、`test_look_again.py`）皆為純 LF（`CRLF=0`）。

## 二、測試前後數字

指令皆於 `C:\data\tmp\dx\sys1\neon21` 執行，環境為 `PYTHONUTF8=1 DEXRAG_MVP=3`，執行檔 `C:\data\Dexmart\rag\.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider`：

| 批次 | 測試檔案 | 改之前（`d47f89f`） | 改之後（工作副本） |
|---|---|---|---|
| 批次 1 | `test_look_again.py test_again.py test_show_line.py test_turn_v2.py test_turn.py test_typo.py test_spelling_pick.py` | **469 passed, 3 skipped**, 2 warnings, 5517 subtests passed (113.62s) | **464 passed, 3 skipped**, 2 warnings, 5517 subtests passed (107.83s) |
| 批次 2 | `test_mvp4.py test_detail.py test_followups.py test_held.py test_keep.py test_desk.py test_door.py` | **401 passed**, 2 warnings, 288 subtests passed (142.59s) | **401 passed**, 2 warnings, 288 subtests passed (132.48s) |
| 額外驗證 | `deploy/tests/test_pins.py -k "not running_service"` | **2 passed, 1 deselected** (0.97s) | **2 passed, 1 deselected** (0.76s) |

- 批次 1 數量差異說明：`469 - 6（刪除僅測被刪功能的測試）+ 1（新增逐位元組基準鎖定測試）= 464`。

### 逐位元組鎖定測試驗證（ACCEPTANCE 第 1 項）

在動手修改任何產品程式前，先於原版 `d47f89f` 上記錄 `DEXRAG_LOOKAGAIN=think`（其餘四個不設）經由真實 `DemoEngine.call_llm` 送出的完整 HTTP 請求位元組並寫入 `test_look_again.py::test_n21_think_request_bytes_match_d47f89f_baseline`：

- 單輪（`SCHEMA`）：第 1 次請求 `len=5515`、`timeout=180`、`sha256=df8b35e8a8cda6fe508c248395d15cbf40374c0761f44932ce247143a6b67eac`；補問第 2 次請求 `len=4981`、`timeout=90`、`sha256=82d1180dad980b8dcf36a40e9f80092eab5a64a119d754c11bb235a576cafecc`（且逐位元組等於未附加任何文字的 `first_payload["messages"]` 組合 payload）。
- 多輪（`CHAT_SCHEMA`＋`DEXRAG_COMPLETE=1`）：第 1 次請求 `len=7205`、`timeout=180`、`sha256=c0ebe0549a40f473fe07a1aecd946cffd37c659c532088bab65a0983210791ae`；補問第 2 次請求 `len=6413`、`timeout=90`、`sha256=9b48b1e1598b02214eae2b6009c108cdbf74bfab0f7fb15df7c8277542badd89`。
- 改前於 `d47f89f` 執行：
  - 未設附加文字：`1 passed`（exit 0）。
  - 設 `DEXRAG_THINK_APPEND=concise`（模擬接回附加文字）：`1 failed`（exit 1，`AssertionError` 於 byte 2640 處差異）。
- 改後於刪除版執行：
  - 正常執行：`test_n21_think_request_bytes_match_d47f89f_baseline` 通過（與 `d47f89f` 逐位元組相同）。
  - 以一次性測試包裝模擬於 `sampling` 呼叫將附加文字接回 `messages[0]["content"]`：`AssertionError` 失敗（確認該測試在有人接回附加文字時會抓到）。

## 三、刪掉的測試清單與原因（全部位於 `test_look_again.py`）

| 原函式名稱 | 原行號 | 刪除原因 |
|---|---:|---|
| `test_thinkagain_append_file_empty_missing_and_nonempty` | L470–487 | 只測 `THINK_APPEND`（`thinkagain_append.txt`）讀檔與附加行為，該功能已移除。 |
| `test_track1a_switches_registered_and_default_off` | L618–621 | 測五個被刪開關與 `DEXRAG_SHOWCOND` 登記在 `ENGINE_ENV_ABSENT`；`DEXRAG_SHOWCOND` 已有 `test_show_line.py:146` 覆蓋，未變弱。 |
| `test_track1a_think_env_overrides_max_tokens_temp_effort_and_append` | L624–646 | 只測四個被刪思考環境變數覆寫與 `thinkagain_concise.txt` 附加。 |
| `test_track1a_think_invalid_env_values_fall_back_safely` | L649–654 | 只測三個被刪思考環境變數給無效值時的退路。 |
| `test_track1a_off_align_default_off_and_appends_when_enabled` | L657–666 | 只測 `DEXRAG_OFF_ALIGN` 與 `mvp4_prompts/off_align.txt`。 |
| `test_n20b_missing_think_append_fails_loudly_and_never_records_unused_filename` | L698–713 | 只測 `DEXRAG_THINK_APPEND` 指向不存在檔案時的報錯處理。 |

- 保留：`test_n20b_truncated_reply_unified_signature_and_call_llm_passes_content` 與所有 `DEXRAG_LOOKAGAIN=1`／`=think` 本身的功能、格式修復、數字核對、時間預算、多輪、截斷測試全部保留。

## 四、Grep 檢查指令與結果（皆為 0）

1. 精確比對五個開關名與三個文字檔名（排除 `docs/briefs/`）：
   ```powershell
   cd C:\data\tmp\dx\sys1\neon21
   git grep -n -E 'DEXRAG_THINK_APPEND|DEXRAG_OFF_ALIGN|DEXRAG_THINK_MAX_TOKENS|DEXRAG_THINK_TEMP|DEXRAG_THINK_EFFORT|thinkagain_append\.txt|thinkagain_concise\.txt|off_align\.txt' -- . ':!docs/briefs'
   ```
   結果：無輸出，`LASTEXITCODE=1`（**0 筆**）。

2. 不分大小寫複查（排除 `docs/briefs/`）：
   ```powershell
   git grep -n -i -E 'DEXRAG_THINK_APPEND|DEXRAG_OFF_ALIGN|DEXRAG_THINK_MAX_TOKENS|DEXRAG_THINK_TEMP|DEXRAG_THINK_EFFORT|thinkagain_append\.txt|thinkagain_concise\.txt|off_align\.txt' -- . ':!docs/briefs'
   ```
   結果：無輸出，`LASTEXITCODE=1`（**0 筆**）。

## 五、開關清單摘要

完整清單已存於 `C:\data\tmp\dx\neon-base\n21\switches.md`（只讀、未動程式），現存共 **77** 個 `DEXRAG_*`：
- 變成唯一做法並刪掉關閉時的分支：**23** 個
- 整個刪掉：**21** 個
- 繼續當開關：**33** 個（含 5 個待量／候選功能開關、3 個執行期環境切換、14 個部署／維運參數、11 個離線評測／測試專用變數）

## 六、沒驗的

- 未在真主機、真實模型（vLLM）或 Linux 環境執行服務端／`AF_UNIX` 測試與瀏覽器頁面測試（依規則不開主機、不問模型）。
- 未實跑上述兩批以外的其他測試檔（僅跑派工單指定 14 個測試檔與 `deploy/tests/test_pins.py -k "not running_service"`）。
- `switches.md` 為靜態讀碼與文件對照結果，未改動任何其餘 77 個開關的程式或測試。
