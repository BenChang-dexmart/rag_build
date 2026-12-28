# neon-task11 驗收報告

工作副本：`C:\data\tmp\dx\sys1\neon11`（分支 `sys-neon11`，基於 `master`；未 commit／merge／push，主目錄 `C:\data\Dexmart\rag` 未動）  
環境備註：工作副本因 git worktree 不含 gitignored 索引目錄，測試前由 coordinator 建立 NTFS junction `index/` 與 `index_mvp3/` 指向 `C:\data\Dexmart\rag\index` 與 `index_mvp3`（不進 git 追蹤，不改動主目錄）。

---

## 1. 改動（檔案、行數、說明）

`git -C C:\data\tmp\dx\sys1\neon11 status -s` 僅 4 檔（皆為 UTF-8、LF，無 CRLF；合計 `3 files changed, 390 insertions(+), 4 deletions(-)` 另加 1 個空文字檔）：

| 檔案 | 變動行數 | 實際行號與內容說明 |
|---|---:|---|
| `demo/server.py` | `+6 / -2` | **L755、L769–771**：`DemoEngine.call_llm` 僅新增可選參數 `sampling: dict | None = None`；未傳時 payload bytes 與原先完全相同，replay 路徑不動；有傳時以 `payload.update(sampling)` 併入請求。<br>**L944–945**：`_ask_fact` 呼叫 `look_again.run(...)` 時多傳 `first_messages=msgs` 與 `first_schema=within.get("schema") or (mvp4.fact_schema() if mvp4.rownum_on() else mvp4.CASES_SCHEMA if by_case else mvp4.SCHEMA)`，讓 `think` 模式沿用第一次請求的 messages 與 schema（含 `CHAT_SCHEMA`／`compared`）。 |
| `look_again.py` | `+144 / -2`（全文 314 行） | **L11、L14–15**：引入 `copy`、`re`、`Path`。<br>**L27–33**：常數 `THINK_MAX_TOKENS = 1500`、`THINK_TIMEOUT_S = 90`、`THINK_NEED_S = 70`、`THINK_SAMPLING = {"temperature": 1.0, "top_p": 0.95, "top_k": 20, "seed": 1, "chat_template_kwargs": {"enable_thinking": True, "reasoning_effort": "low"}}`、`THINK_APPEND = .../llm1_prompts/flow/thinkagain_append.txt`、`_PASSAGE_STR_RX`。<br>**L36–43**：新增 `mode()` 認得 `"1"` 與 `"think"`（其餘回 `None`），`on()` 改為 `mode() is not None`。<br>**L161–236**：新增 `_extract_json`（比照 `arms.py`，先試整段 `json.loads`，否則掃所有 `{` 以 `raw_decode` 取 `(end, -pos)` 最大者）、`_valid_schema`（嚴格驗證型別、必填、`additionalProperties`、`maxItems`/`minItems`、`enum`、`anyOf`、非 `bool` 整數，支援 `SCHEMA`/`CHAT_SCHEMA`/`compared`）、`parse_think_reply(raw, schema)`（取最後一個 `</think>` 後或整段；僅寬讀 `claims[*].passage` 純數字／空白／單層 `[...]` 字串轉 `int`，與缺 `answer_type` 補 `"concise"`；不合回 `None`）。<br>**L239–285**：新增 `_think_messages`（`THINK_APPEND` 非空時於 system 後加 `\n` 與檔案內容；空檔或不存在時不接任何字）與 `_run_think`（不送 `response_format`、不做舊模式 `confirm` 短呼叫、檢查剩餘時間扣 `AFTER_S` 後 `< THINK_NEED_S` 或 `room < THINK_MAX_TOKENS` 則不問、有效回覆送 `mvp4.answer` 既有檢查、寫入 `trace["lookagain"]` 含 `way="think"`、`used`、`s`、`why`/`error`、`raw`、`repairs`；任何失敗／insufficient／dropped 維持第一次回覆不變）。<br>**L288–291**：`run()` 增 keyword-only `first_messages`/`first_schema`，`mode() == "think"` 時分派 `_run_think`，`mode() == "1"` 路徑原封不動。 |
| `llm1_prompts/flow/thinkagain_append.txt` | 新增（`0 bytes` 空檔） | 預留給下次主機量測決定要接的提示字；目前為空檔，system 維持與第一次相同。 |
| `test_look_again.py` | `+240 / -0`（全文 490 行，L251–490 純追加） | 未修改或刪除任何既有測試斷言。新增 25 個測試，覆蓋 Acceptance #1a–#1g：請求逐欄位核對、各類回覆格式與寬讀／拒讀、`compared` 對話題、`mvp4.answer` 既有引文數字核對、時間不足／逾時／例外回退、開關未設與 `"1"` 行為不變、`call_llm` 無 `sampling` 時 payload bytes 鎖定、`thinkagain_append.txt` 空／不存在／有內容三態。 |

- **`deploy/config.py` 未需改動之查核**：`DEXRAG_LOOKAGAIN` 已列於 `deploy/config.py:31`（`ENGINE_ENV_ABSENT`）與 `:55–56` 註解，`t48_conf()` 無針對 `DEXRAG_LOOKAGAIN` 值的額外白名單檢核。另 `deploy/release.py:63,70` 會自動打包 `look_again.py` 並掃描 `llm1_prompts/flow/` 下全部 `.txt`（實跑 `deploy/tests/test_t48.py::TestItem8Release::test_8_manifest_pins` 輸出已見 `llm1_prompts\flow\thinkagain_append.txt` 被自動納入 `pins["prompts"]`、`size: 0`）。
- 程式與測試皆為通用規則，未寫入任何 `n9` 題目、答案或單題特例。

---

## 2. 修改前的失敗訊息（TDD Red）

先於 `test_look_again.py` 尾部追加 25 個新測試（原 `look_again.py` 與 `demo/server.py` 尚未修改），執行：

`PYTHONUTF8=1 DEXRAG_MVP=3 pytest -q -p no:cacheprovider --tb=line test_look_again.py`

結果：**`25 failed, 55 passed in 3.19s`**（既有 55 案例全過，新增 25 案例全敗）：

- `test_think_mode_second_request_fields_and_no_confirm` / `test_think_mode_mvp4_number_check_drops_unprinted_number` / `test_think_mode_keeps_first_reply_on_failure_or_insufficient[6]` / `test_think_mode_in_chat_with_compared_passes_chat_schema`：`AssertionError: assert (1 == 2)`（舊版 `on()` 不認得 `"think"` 未送第二次請求）
- `test_think_parser_valid_and_lenient_shapes` / `test_think_parser_rejects_unreadable_or_invalid_shapes[9]`：`AttributeError: module 'look_again' has no attribute 'parse_think_reply'`
- `test_think_mode_respects_time_budget[4]`：`AttributeError: module 'look_again' has no attribute 'THINK_TIMEOUT_S'`
- `test_call_llm_payload_bytes_unchanged_without_sampling_and_think_sampling_drops_response_format`：`AttributeError: module 'look_again' has no attribute 'THINK_MAX_TOKENS'`
- `test_thinkagain_append_file_empty_missing_and_nonempty`：`AttributeError: module 'look_again' has no attribute 'THINK_APPEND'`

---

## 3. 測試數字（修改前 vs 修改後）

執行環境：Windows、`PYTHONUTF8=1`、`DEXRAG_MVP=3`、`C:\data\Dexmart\rag\.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider`。

| 測試群組 | 修改前（Baseline） | 修改後（獨立實跑） | 差異／備註 |
|---|---:|---:|---|
| `test_look_again.py` + `test_again.py` | 81 passed, 0 failed | 106 passed, 0 failed（與下組併跑共 165 passed in 28.03s） | **+25 passed**（全為新增測試；既有 81 筆零修改全過） |
| `test_chatwrite.py` + `test_ownwords.py` | 59 passed, 0 failed | 59 passed, 0 failed（含於上列 165 passed） | 0 退化 |
| `test_turn.py` | 156 passed, 0 failed | 156 passed, 0 failed（47.56s） | 0 退化 |
| `test_followups.py` + `test_held.py` + `test_keep.py` | 133 passed, 0 failed | 133 passed, 0 failed（65.27s） | 0 退化 |
| **8 檔合計** | **429 passed, 0 failed** | **454 passed, 0 failed** | **+25 passed, 0 failed** |
| `deploy/tests/test_pins.py -k "not running_service"` | — | **2 passed, 1 deselected**（0.65s） | `running_service` 需連線真主機故未選取 |
| `deploy/tests/test_t48.py` + `deploy/tests/test_concurrent.py`（用到 `look_again` / `worker`） | — | **20 passed, 36 failed, 1 skipped**（198.42s，Windows 限制） | 失敗均為 Linux-only 限制：35 筆因 `deploy/worker.py:275` 使用 `socket.AF_UNIX`（Windows 無 `AF_UNIX`），1 筆 `test_8_manifest_pins` 因 Windows 反斜線路徑分隔符（`mvp4_prompts\claims_system.txt` vs `/`），與本次改動無關。 |

---

## 4. Acceptance #2：158 則真實回覆重放表

- 重放腳本（位於 repo 外）：`C:\data\tmp\dx\neon-base\n11\replay_n9.py`
- 輸入資料：`C:\data\tmp\dx\neon-base\n9\cases.jsonl`（79 題 × `arms.b1.said`、`arms.b2.said`，共 158 則；每題以該題 `schema` 呼叫 `C:\data\tmp\dx\sys1\neon11\look_again.py` 的 `look_again.parse_think_reply(raw, schema)`）
- 實跑指令：`PYTHONUTF8=1 DEXRAG_MVP=3 C:\data\Dexmart\rag\.venv\Scripts\python.exe C:\data\tmp\dx\neon-base\n11\replay_n9.py`（exit 0，由 verifier 獨立重跑核對無誤）

| 項目 | `b1`（79 則） | `b2`（79 則） | 合計（158 則） |
|---|---:|---:|---:|
| 讀出 `answer` | **28** | **29** | **57** |
| 讀出 `insufficient` | **27** | **26** | **53** |
| 讀不出來合計 | **24** | **24** | **48** |
| 　├ 被切斷（`finish == "length"`） | **24**（`no_json`: 23, `schema`: 1） | **24**（`no_json`: 20, `schema`: 4） | **48**（`no_json`: 43, `schema`: 5） |
| 　└ 格式不合（`finish == "stop"` 且不合） | **0** | **0** | **0** |
| **寬讀：`passage` 字串轉整數** | **24 則**（37 條 claims） | **23 則**（40 條 claims） | **47 則**（77 條 claims） |
| **寬讀：補 `answer_type`** | **2 則**（皆為 `insufficient`） | **5 則**（皆為 `insufficient`） | **7 則**（皆為 `insufficient`） |

核對結果：
- 158 則解析結果與 `n9/cases.jsonl` 的 `arms.b1/b2.outcome` 逐題比對：**0 筆差異**；寬讀修補則數（`passage` 47 則、`answer_type` 7 則）亦與 `n9` 紀錄完全一致。
- 5 則 `finish == "length"` 但回 `reason="schema"`（`b1:c059`、`b2:c014`、`b2:c029`、`b2:c186`、`b2:c215`）皆為截斷後殘留內層 claim `{...}` 或思考草稿，均被 `_valid_schema` 擋下，未放行任何半截答案。

---

## 5. Acceptance #4：真主機上要量才知道的事

以下無法在本機用假模型或離線重放測得，需於實機 GPU（vLLM + L40S）量測：

1. **併發 4 人時的尾端延遲與預算互動**：單題補問上限 `THINK_TIMEOUT_S = 90`、剩餘門檻 `THINK_NEED_S = 70`（再扣 `AFTER_S = 30`，即剩餘 deadline 至少需 100 秒才啟動）；4 人同時觸發思考模式並發解碼時，vLLM KV cache 爭用下實際 p50／p95／p99 耗時、是否頻繁觸及 `t48` budget 504 或被 `no time left` 跳過，須實測確認 `THINK_MAX_TOKENS=1500` 與 `70s/90s` 門檻是否合宜。
2. **固定 `seed=1` 的實機重現性**：vLLM 在動態批處理（continuous batching）與 `temperature=1.0, top_p=0.95, top_k=20` 下，同一題單獨跑與併發跑是否仍具可重現性，及不同批大小對截斷率（原 N9 約 30%，24/79）與答對率的波動幅度。
3. **與其他開關同開的交互行為**：`DEXRAG_LOOKAGAIN=think` 搭配 `DEXRAG_CHATWRITE`、`DEXRAG_KEEP`、`DEXRAG_HELD`、`DEXRAG_COMPLETE`、`DEXRAG_AGAIN` 同開時：
   - 追問／對話題使用 `CHAT_SCHEMA`（含 `compared`）在思考模式無 `response_format` 約束下的格式合規率與寬讀修補率；
   - 第一輪原本已多花 `turn`/`door` 時間後，進到 `look_again` 時剩餘時間是否常不足 `THINK_NEED_S + AFTER_S`（100 秒）而被跳過；
   - `think` 讀出答案後再經過 `mvp4.answer`、`DEXRAG_AGAIN`、`DEXRAG_COMPLETE` 的實際增補與刪減比例。
4. **`thinkagain_append.txt` 填入指示文字後的實際效果**：本單先留空檔；日後填入語句後，需於真主機驗證是否能壓低 `finish=="length"` 截斷率（48/158）且不破壞「手冊未寫 24 題 0 硬答、危險 0」的安全邊界。
5. **新題／未看過題目的泛化與無答案安全性**：N9 的 79 題為事後分析舊題，上線前仍需於實機以未看過的評測集驗證答對率、誤答率與無答案拒答率。

---

## 6. 還有什麼沒驗

1. **未對真實模型或 GPU 主機送出任何請求**：所有自動化測試皆以假模型（monkeypatch `call_llm`）驗證請求組裝、解析、回退與 `mvp4.answer` 銜接；Acceptance #2 為 `n9/cases.jsonl` 既錄 158 則原文之離線重放，並未重跑真機推論。
2. **Linux-only deploy 測試未於 Linux 實跑**：`deploy/tests/test_t48.py` 與 `deploy/tests/test_concurrent.py` 在 Windows 下因 `deploy/worker.py:275` 使用 `socket.AF_UNIX` 及路徑分隔符而無法完整通過（20 passed / 36 failed / 1 skipped），需於 Linux 主機補跑驗證 worker 整合、release manifest pin 與併發佇列行為。
3. **`deploy/tests/test_pins.py` 的 `running_service` 測試未跑**：該測試需連線上線中服務，依單據規範未連線外部主機。
4. **未於實機驗證 `DEXRAG_LOOKAGAIN=think` 與 `DEXRAG_CHATWRITE`/`KEEP`/`HELD`/`COMPLETE` 並開之端到端推論品質與耗時**（屬第 5 節真主機量測項目）。
