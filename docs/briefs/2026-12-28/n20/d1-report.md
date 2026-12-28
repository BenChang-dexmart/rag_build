# neon-task20 方向 1 報告：答得出來 ＋ 條件要講出來（Track 1）

- **工作副本**：`C:\data\tmp\dx\sys1\neon14`（分支 `sys-neon14`，起點 `sys-neon11`，已含 N11/N11b）
- **狀態**：**可以量了**（所有會改變客人所見答案的改動皆為**預設關閉開關**，主目錄 `C:\data\Dexmart\rag` 未動，未 commit/push）

---

## 一、設計邏輯與動機

### Part 1A：把 `off -> think` 從 28–30 推向 47（不以多答錯交換）
- **實測依據（`n9/report.md`【資料算出】）**：
  - `off` 在 55 題有答案中只答對 10 題（漏答 42 題），加上 N11b 的 `DEXRAG_LOOKAGAIN=think`（`low`, `1500`）已可達 **27–29 right（含 partial 32–34）**，真實模型新答案錯誤率 **0/44（0.0%）**、0 危險、24 題無答案 **0/48 硬答**。
  - 剩餘未救回的 42 題 `off` 漏答中，**15–16 題純因撞 1,500 token 截斷**（`<think>` 佔字元中位 91–92%，47/48 截斷出現 ≥5 次自我打轉語），**12/79 題因 `temperature=1.0` 種子分歧**，另有 **2 題（`c123, c187`）遭錯誤 `Our reading` 帶偏**；且 `c040`（無答案）在 `b1`/`b2` 是被截斷意外救了一命的潛在地雷。
- **工程設計（全為預設關閉開關，讓主機一次開機即可免改碼實測所有變因）**：
  1. `look_again.py` 新增 4 個選用環境變數（未設時與 N11b 行為 100% 相同；異常值安全回退預設）：
     - `DEXRAG_THINK_MAX_TOKENS`（預設 `1500`，可測 `2000`/`2500`）
     - `DEXRAG_THINK_TEMP`（預設 `1.0`，範圍 `[0.0, 2.0]`，可測 `0.6` 壓低種子分歧）
     - `DEXRAG_THINK_EFFORT`（預設 `"low"`，允許 `low`／`medium`／`high`，可測 `medium` 搭配精簡思考）
     - `DEXRAG_THINK_APPEND`（預設未設→讀既有的空檔 `llm1_prompts/flow/thinkagain_append.txt`；設為 `"concise"`→讀新增通用檔 `llm1_prompts/flow/thinkagain_concise.txt`，或接受自訂路徑）
  2. `mvp4.py` 新增預設關閉開關 **`DEXRAG_OFF_ALIGN=1`**（讀新增通用檔 `mvp4_prompts/off_align.txt`，貼在系統提示詞尾端，與 `arms.py` 的 `system_append` 位置一致）：保留 `status` 在前與 `response_format`，以 0 額外 LLM 呼叫、0 思考延遲解除 `Never guess` 與 Rule 6 衝突、優先採用顧客原句並加上禁止參數／前輪替代護欄。
  3. 上述所有開關皆已登錄於 `deploy/config.py` `ENGINE_ENV_ABSENT`（預設 `None`）。

### Part 1B：接線／電壓／電源／撥碼條件保留（`DEXRAG_SHOWCOND=1`）
- **為何不重做 LLM 提示詞 `DEXRAG_SAYCOND`**：【資料算出（`saycond-spec.md`）】第 13 場實測 `DEXRAG_SAYCOND` 因改動寫答案提示詞，導致乙包 150 題裡 2 題由有答變拒答（超過 1 題上限）而遭淘汰，且無法處理條件在隔壁行的案例（如 `codex-danger.md` 的 `cond|c8-34`）。
- **改採零幻覺、零拒答退化的確定性後處理（`show_line.py` ＋ `DEXRAG_SHOWCOND=1`）**：不更動模型輸出的答案句與 `mvp4.answer` 檢查，純粹在回答下方以手冊原文補上漏掉的條件，精準修補既有 `show_line.py` 的三個通用缺口：
  1. **數值後的條件子句**：英文手冊條件常寫在數值之後（如 `60 VDC when using an external current-limiting resistor`），原本 `_condition()` 只掃數值前的 `before`，現補掃數值後的 `after`。
  2. **跨語條件盲區**：原本 `_unsaid()` 在中英異語時一律回 `False`，導致「中文回覆引英文手冊」漏掉所有 `_WHEN`/`_ONLY`/`_MUST`/`_NOTE` 條件；`DEXRAG_SHOWCOND=1` 新增 `_unsaid_cond()`，跨語時檢查電氣數值（`_QUANTITY`）、模式／接法訊號（`_COND_ID`：`SINK/SOURCE/PNP/NPN/SW*/PWM/DC/AC` 等）與約束標記是否缺漏，避免漏報亦避免重複洗版。
  3. **同段相鄰前置條件／注意列（對準 `cond|c8-34` 類問題）**：對非表格引文，往前最多 2 行（遇空行／標題／表格即停）抓取帶電氣規格或約束字樣的先決條件行，往後 1 行抓取 `注意`/`NOTE`/禁止列；已在實測手冊區塊 `DIVIDER`（M1 `SPD-OUT`）驗證能於引用公式行時自動補出隔壁的「注意：除數應至少為100」。

---

## 二、改動檔案與行數（全檔 UTF-8、0 `\r` 純 LF）

| 檔案 | 改動行數（相對 `sys-neon11`） | 說明 |
|---|---:|---|
| `look_again.py` | `+44 / -3` | 新增 `think_max_tokens()`、`think_sampling()`、`think_append_path()`；非預設時寫入 `trace["lookagain"]["config"]` |
| `mvp4.py` | `+9 / -2` | 新增 `off_align_on()` 與 `messages()` 掛載 `mvp4_prompts/off_align.txt`（預設關閉） |
| `show_line.py` | `+49 / -5` | 新增 `cond_on()`、`_unsaid_cond()`、數值後 `_WHEN`、跨語條件、同段相鄰先決條件與 `NOTE` 列 |
| `demo/server.py` | `+1 / -1` | L985 改為 `if (show_line.on() or show_line.cond_on()) ...`，讓 `DEXRAG_SHOWCOND=1` 可獨立或搭配 `SHOWLINE` 啟用 |
| `deploy/config.py` | `+2 / -1` | 將 6 個新開關登錄於 `ENGINE_ENV_ABSENT`（預設 `None`） |
| `llm1_prompts/flow/thinkagain_concise.txt` | 新增 955B | 通用精簡思考＋整數 `passage`＋禁參數替代＋顧客原句優先附檔（已在 `T48_PROMPTS` 內） |
| `mvp4_prompts/off_align.txt` | 新增 868B | 通用快路徑語意對齊＋印刷規格警告直答＋原句優先＋禁替代附檔（已在 `T48_PROMPTS` 內） |
| `test_look_again.py` | `+53 / -0` | 新增 4 個 Track 1A 測試（開關登錄、4 參數覆寫與自訂路徑、非法值回退、`DEXRAG_OFF_ALIGN`） |
| `test_show_line.py` | `+75 / -0` | 新增 3 個 Track 1B 測試（開關登錄、數值後條件＋跨語條件、相鄰先決／NOTE 列與真實 M1 `DIVIDER` 端對端驗證） |

- **既有斷言改動**：**0 處**（所有既有測試斷言完全未改動或刪除）。

---

## 三、修改前 TDD 失敗訊息與前後測試數字

- **修改前 Baseline（`PYTHONUTF8=1 DEXRAG_MVP=3 pytest -q -p no:cacheprovider test_look_again.py test_again.py test_show_line.py test_mvp4.py`）**：
  - **`205 passed, 288 subtests passed, 0 failed`**（8.80s）
- **修改前 TDD Red（追加 7 個新測試後、改產品碼前執行 `test_look_again.py test_show_line.py --tb=line`）**：
  - **`7 failed, 107 passed`**（4.56s）：
    - `test_track1a_switches_registered_and_default_off`: `AssertionError: assert ('DEXRAG_THINK_MAX_TOKENS' in ...)`
    - `test_track1a_think_env_overrides_max_tokens_temp_effort_and_append`: `assert 1500 == 2000`
    - `test_track1a_think_invalid_env_values_fall_back_safely`: `AttributeError: module 'look_again' has no attribute 'think_max_tokens'`
    - `test_track1a_off_align_default_off_and_appends_when_enabled`: `AttributeError: module 'mvp4' has no attribute 'off_align_on'`
    - `test_showcond_default_off_and_registered`: `AssertionError: assert ('DEXRAG_SHOWCOND' in ...)`
    - `test_showcond_post_value_when_clause_and_cross_language_condition`: `AssertionError: assert False is True`
    - `test_showcond_adjacent_prerequisite_and_note_lines_in_same_block`: `AssertionError: assert ('5V 邏輯電源' in '')`
- **修改後全量驗證**：
  - `test_look_again.py test_again.py test_show_line.py test_mvp4.py`：**`212 passed, 288 subtests passed, 0 failed`**（6.63s，+7 新測試全過）
  - `deploy/tests/test_pins.py -k "not running_service"`：**`2 passed, 1 deselected, 0 failed`**
  - `neon14` 158 則真實回覆重放（`n9/cases.jsonl` `b1`/`b2` 過 `finish != "stop"` 攔截＋`look_again.parse_think_reply`）：`b1` 28 answer / 27 insufficient / 24 cut / 0 format_bad（`passage` 24 則、`answer_type` 2 則）；`b2` 29 answer / 26 insufficient / 24 cut / 0 format_bad（`passage` 23 則、`answer_type` 5 則），0 退化。

---

## 四、上主機量測包（供 `host-kit.md` 彙整）

所有 `arms` 檔案位於 `C:\data\tmp\dx\neon-base\n20\arms\`，皆已以 `C:\data\tmp\dx\sys1\neon6\eval\sys1\arms.py make C:\data\tmp\dx\neon-base\n9\base.jsonl <JSON> <OUT>` 實跑驗證 **exit 0**：

| 檔案 | 批別（組數） | 組別與優先順序 | `arms.py make` 驗證 | 對應線上開關組合 | 預期與淘汰線 |
|---|---|---|---|---|---|
| `n20_batch1_core.json` | **第 1 批（4 組）** | 1.`b_concise_1500_s1`、2.`b_concise_1500_s2`、3.`b_concise_2000_s1`、4.`off_align` | exit 0，**316 行**（4×79） | `DEXRAG_LOOKAGAIN=think DEXRAG_THINK_APPEND=concise`（＋`MAX_TOKENS=2000`）；`DEXRAG_OFF_ALIGN=1` | 【推測】`b_concise_1500` 達 32–38/55 right、p95 ≤ 55s；`off_align` 快路徑多救 4–8 題。**淘汰線**：新答案錯 > 3%、任何危險 > 0（重點盯 `c040`）、無答案硬答 > 1 |
| `n20_batch2_push47.json` | **第 2 批（4 組）** | 1.`b_concise_2000_s2`、2.`b_concise_2000_t06_s1`、3.`b_concise_2000_t06_s2`、4.`b_med_concise_2500_s1` | exit 0，**316 行**（4×79） | `DEXRAG_THINK_MAX_TOKENS=2000 DEXRAG_THINK_TEMP=0.6`；`DEXRAG_THINK_EFFORT=medium DEXRAG_THINK_MAX_TOKENS=2500` | 【推測】`2000` 推至 35–41/55、`t=0.6` 將種子分歧從 15.2% 壓低；`medium+2500` 探多跳難題上限（向 47 靠近）。**淘汰線**：`t=0.6` 出現思考迴圈或 `medium` p95 爆線／危險 > 0 即棄用 |
| （線上實機開關驗收） | **Part 1B** | `DEXRAG_SHOWLINE=1 DEXRAG_SHOWCOND=1`（對照僅 `DEXRAG_SHOWLINE=1`） | 離線單元與 M1 真實段落已過 | `DEXRAG_SHOWCOND=1` | 0 額外 LLM、0 拒答退化；抽檢第 12 場「漏條件」與跨語接線／電壓／撥碼回覆，確認條件補齊且不重複洗版 |

---

## 五、還有什麼沒驗（需上真主機／新題才能確認）

1. **`n20_batch1_core.json` 與 `n20_batch2_push47.json` 尚未在真主機（`Qwen3.8-27B-INT4` on L40S）跑過**：實際答對數、p95 延遲、`c040` 與 24 題無答案在精簡思考／放寬 `max_tokens` 下是否守住 0 危險、`temperature=0.6` 是否引發思考重複迴圈、`reasoning_effort: "medium"` 是否為該模型 chat template 支援且具效益，皆待上機盲評驗證。
2. **79 題屬舊開發資料**：即使在 79 題過線，仍須於未見新題重考。
3. **`DEXRAG_SHOWCOND=1` 實機盲評雜訊率**：已在離線單元測試與真實 M1 段落驗證零退化，但在大規模實機對話下「相鄰行與跨語條件」的觸發頻率與閱讀觀感（是否過多無害附註）須以實機歷史紀錄回放＋人工抽審確認。
4. **未修資料**：已知的 `corpus_v3/ai_rulings.json:497,508`（`c055` 英文誤譯）依本單底線未修改。
