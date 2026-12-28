# 方向 2（聽懂客人）報告 — neon-task20 Track 2

- **工作副本**：`C:\data\tmp\dx\sys1\neon15`（分支 `sys-neon15`，起點 `c28f00e`，含 N1/N1b/N1c/N3 修正；未 commit/merge/push，主目錄未動）
- **狀態**：**可以量了**（CPU 單元／整合測試與真實紀錄離線重放全數通過；三項改動皆掛在**預設關閉**開關下，須上 GPU 主機以真實 `Qwen3.8-27B-INT4` 量測後方可開關決定）

---

## 1. 做了什麼與為什麼這樣設計

針對方向 2 的三個具體失敗，分別以三個正交、**預設關閉（default-OFF）**且完全通用的開關實作（皆已註冊於 `deploy/config.py` `ENGINE_ENV_ABSENT`，預設 `None`，不針對任何題目、型號或特定句子寫規則，提示詞內不含任何型號、數字或紀錄範例）：

### 2a：`DEXRAG_TURN_V2=1`（修正無問號陳述句被黏到上一題，例：`OMS2E 是走 CAN`）
- **根因（【事實】見 N4 診斷與 `n4/operator-2026-12-28.jsonl` seq 28）**：
  - 舊版 `llm1_prompts/flow/turn_system.txt` L7/L9/L16/L21 將不帶問號的陳述句（如介面／設定陳述）拉進 `DOES` + `other="same"` + `holds`，導致 `seq 28`（「OMS2E 是走 CAN」）被黏回上一題過壓報警（「OMS2E 驅動器在使用 CAN 通訊時，過壓報警電壓是多少伏特？」），不僅答非所問，還誤觸 `DOES` 停機警語。
- **做法**：
  - 新增 `llm1_prompts/flow/turn_system_v2.txt`（置於 `llm1_prompts/flow/` 下，自動被 `deploy/release.py` `T48_PROMPTS` 納入發布；零型號、零數字、零紀錄範例）：
    - **保留完整 `DOES` 安全範圍**（仍包含看似無害或已定案的操作），但明確要求不可將與前題無關的新操作／介面陳述硬扭回舊題；
    - **`other` 界線明確化**：無問號的新議題、介面或確認陳述亦可判 `new`，僅延續舊題或補條件時才判 `same`；
    - **`holds` 與 `question`**：對無問號的產品事實／介面／設定陳述，改寫為針對該陳述的直接確認問句，而不帶回無關舊題。
  - 在 `turn.py`（`turn_v2_on()`）：開啟 `DEXRAG_TURN_V2=1` 時，`turn.given()` 改讀 `turn_system_v2.txt`，且 `turn.Talk.__init__()` 一併採用 `READING_SEARCH`（作答模型以客人原句優先、僅將 `Our reading` 當檢索改寫參考，同時緩解多輪前提被改偏的問題）。
- **為什麼不用在 `desk.py` 加針對句型的 regex（【事實】實測驗證）**：
  - `deploy/app.py:776` 將 `resp["question"]`（即 `turn.read` 改寫出的問句）傳入 `desk.layout()`；`desk.py:797` 會以 `desk.confirmed(asked.plain(question))` 檢查公司已確認事實。一旦 `turn_v2` 把「OMS2E 是走 CAN」改寫為直接確認問句（例如「OMS2E 是走 CAN 嗎？」）且 `other="new"`，`desk.layout()` 會**自動命中** `confirmed_facts.json`（回覆 EtherCAT 而非 CAN），且對未收錄於 `confirmed_facts.json` 的其他新陳述也能正確去查手冊對應主題，完全通用。

### 2b：`DEXRAG_TURN_THINK=1`（修正高錯字追問零思考無法解碼，例：`Dve過鴨報警是幾福特` → `DEV`）
- **根因（【事實】見 `n1b/real-replies.jsonl` seq 56/105/109 與 `n4/operator-2026-12-28.jsonl` seq 22）**：
  - N1b/N1c 已阻斷無限重問迴圈，但在零思考（`enable_thinking: false`）下，`turn` 模型遇到含多處同音錯字（如「過鴨」「福特」）的拼字反問追問時，兩次呼叫都回 `understood: false`，退回規則後仍以錯字原句檢索而答不出（`asked.likely("DEV過鴨報警是幾福特")` 只補出 `過鴨→過壓`，漏了 `福特→伏特`）。
- **做法**：
  - 在 `demo/server.py` `DemoEngine.call_llm` 加 1 個選用參數 `sampling: dict | None = None`（與 N11/N11b 同設計：未傳時送出的 JSON bytes 與修改前**逐位元組完全相同**，replay 路徑不動；傳入時移除 `response_format`、更新取樣參數，且檢查 `choices[0].get("finish_reason") != "stop"`〔含缺欄〕時拋出 `look_again.TruncatedReply`，避免思考中途截斷時從草稿撈出半成品 JSON）。
  - 在 `look_again.py` 定義 `class TruncatedReply(Exception)`（與 `sys-neon11` N11b 對齊，便於後續合併）。
  - 在 `turn.py`（`turn_think_on()`）：
    - 常數：`TURN_THINK_MAX_TOKENS = 1000`、`TURN_THINK_TIMEOUT_S = 45`、`TURN_THINK_NEED_S = 20`、`TURN_THINK_SAMPLING = {"temperature": 1.0, "top_p": 0.95, "top_k": 20, "seed": 1, "chat_template_kwargs": {"enable_thinking": True, "reasoning_effort": "low"}}`。
    - **只在第一次零思考呼叫回傳 `why == "not understood"` 且剩餘時間 `>= 20s` 時**，才於**第二次重試**啟用低強度思考，並在重試提示詞加入通用語意提示（容許依句意修正明顯同音或錯別字）。
    - 若思考重試觸發 `look_again.TruncatedReply`，`_read()` 直接保留原始截斷內容於 `note["said"]` 並回 `Read(note=note | {"why": "cut"})`（不進入 `_extract_turn_json()`、不記 `error`），安全退回規則；正常完成時經 `_extract_turn_json()` 取最後一個 `</think>` 後的最終 JSON 物件，接著**原封不動走現有 `take()` + `check()` 確定性護欄**（型號、數字、單位、代碼、長度、安全檢查全照舊），仍失敗亦受 N1c 保護不卡死反問。
    - `trace["turn"]` 記錄 `think_retry: True`（含思考原文於 `said`）。
- **為什麼通用且低成本**：
  - 第一次就理解的絕大多數對話（如 `real-replies.jsonl` seq 60/64）：**0 次額外思考、0 額外延遲**；
  - 適用於任何沒看過的語音轉文字錯字、同音錯字或隱含指代追問，非針對特定字詞。

### 2c：`DEXRAG_FLOW_SKIP_ANSWER=1`（N5 理解入口精簡第一步：跳過已驗證答出後的冗餘 `flow.control` 呼叫）
- **根因（【事實】見 N5 清點表一/表四與 `n4/operator-2026-12-28.jsonl`）**：
  - 展示版開啟 `DEXRAG_HR=1` 時，`flow.py` 的 `FURTHER` 推論路線已鎖死為 `lookup_only`，且在 `fact["status"] == "answer"` 時 `needs_detail` 與 `alarm_lookup` 恆為 `False`、`ask_product` 不改答案。但每題答出後仍多送一次 `flow.control()` LLM 呼叫（實測 `operator-2026-12-28.jsonl` 9 題答出者全回 `finish`，每題平白花 `0.64s–1.20s`）。
- **做法**：
  - 在 `flow.py`（`skip_answer_on()`）：僅當 `DEXRAG_FLOW_SKIP_ANSWER=1` 且 `DEXRAG_HR=1` 且 `fact["status"] == "answer"` 且 `claims` 非空、**`dropped` 為空（全部主張通過核對）**且**不含 `SALES_WORD`（未夾帶詢價／購買）**時，跳過 `flow.control()` 直接 `finish`（`controller_s = 0.0`）。
  - 其餘所有情況（`abstain`、`clarify`、有 `dropped`、含 `SALES_WORD`、非 `DEXRAG_HR=1`、開關關閉）皆照舊執行 `flow.control()`。
- **誠實說明 N5 哪些暫不直接刪除（須主機驗證後再收斂）**：
  - N5 清點出 9 處重複判斷（如 web 端 `door` + `wish` + worker 端 `turn` + `flow` 共 4 個理解 LLM 呼叫）與多條被開關遮蔽的死路徑（`_not_said`、`in_reply_language`、`IN_A_LANGUAGE`、`DEXRAG_BACKCHECK`/`NOWABOUT`/`OWNWORDS`）。因既有回歸測試仍分別測各開關關閉時的舊行為，現階段不應硬刪舊規則；待主機驗證 `DEXRAG_TURN_V2` + `DEXRAG_TURN_THINK` + `DEXRAG_FLOW_SKIP_ANSWER` 後，下一步才適合將 `door`/`wish` 與 `turn` 整合為單一入口，規則只留型號／數字／安全。

---

## 2. 改動檔案與行數

`git -C C:\data\tmp\dx\sys1\neon15 diff --stat`（全檔 UTF-8、純 LF、0 `\r`）：
- `deploy/config.py`（`+2 / -1`）：將 `DEXRAG_TURN_V2`、`DEXRAG_TURN_THINK`、`DEXRAG_FLOW_SKIP_ANSWER` 加入 `ENGINE_ENV_ABSENT`（預設 `None`）。
- `look_again.py`（`+9 / -0`）：定義 `class TruncatedReply(Exception)`（與 N11b 對齊，供 `call_llm` 與 `turn._read` 截斷保護共用）。
- `demo/server.py`（`+10 / -2`）：`DemoEngine.call_llm` 新增選用參數 `sampling: dict | None = None`，並在帶 `sampling` 且 `finish_reason != "stop"`（含缺欄）時拋出 `look_again.TruncatedReply`。
- `turn.py`（`+80 / -9`）：新增 `PROMPT_V2`、`turn_v2_on`、`turn_think_on`、`TURN_THINK_*` 常數、`_extract_turn_json`、`Talk` 串接 `READING_SEARCH`、`_read()` 低強度思考重試與 `TruncatedReply` → `why="cut"` 截斷保護、`call()` 轉傳 `sampling`。
- `flow.py`（`+11 / -0`）：新增 `skip_answer_on()`，於 `flow.ask()` 依上述四重安全條件跳過冗餘 `flow.control()`。
- `llm1_prompts/flow/turn_system_v2.txt`（新增，22 行）：`DEXRAG_TURN_V2=1` 使用的通用對話理解提示詞。
- `test_turn_v2.py`（新增，11 個測試函式）：完整覆蓋預設關閉、2a、2b（含 `finish_reason="length"`／缺欄截斷回 `why="cut"`）、2c 與 `call_llm` 位元組一致性。

**既有測試斷言修改／刪除清單**：**0 筆**（既有測試檔一字未改）。

---

## 3. 測試數字（修改前後，筆電 CPU，`PYTHONUTF8=1`, `DEXRAG_MVP=3`）

| 測試群組 | 修改前（`c28f00e`） | 修改後（新開關全關） | 備註 |
|---|---:|---:|---|
| `test_typo.py test_spelling_pick.py test_detail.py` | 225 passed, 3 skipped (5517 subtests) | 225 passed, 3 skipped (5517 subtests) | 0 回歸（3 skipped 為系統字典） |
| `test_turn.py` | 156 passed | 156 passed | 0 回歸 |
| `test_followups.py test_held.py test_keep.py` | 133 passed | 133 passed | 0 回歸 |
| `test_turn_v2.py`（新增，測新開關關與開） | — | **11 passed** | 涵蓋 2a/2b(含截斷 `why="cut"`)/2c/default-OFF/`call_llm` |
| `test_look_again.py`（驗證 `TruncatedReply` 相容） | — | **55 passed** | 0 回歸 |
| `deploy/tests/test_pins.py -k "not running_service"` | — | **2 passed, 1 deselected** | 確認發布與環境釘住未破 |
| **合計（核心 8 檔）** | **514 passed, 3 skipped** | **525 passed, 3 skipped, 0 failed** | 另加 `test_look_again.py` 55 passed |

---

## 4. 真實紀錄離線重放結果（`C:\data\tmp\dx\neon-base\n20\replay_d2.py`）

- **`n1b/real-replies.jsonl`（5 筆真主機回覆）**：
  - 3 筆 `loop`（`seq 56`、`105`、`109`）：`DEXRAG_TURN_THINK=1` 下第 1 次收到主機 `understood: false` 後，第 2 次全數精準觸發低強度思考重試（`TURN_THINK_SAMPLING`, `think_retry=True`）；若假設第 2 次仍失敗亦回 `reply=None` 退回規則，不卡死反問。
  - 2 筆 `works`（`seq 60`、`64`）：第 1 次即通過，`think_calls=1`、`think_triggered_on_call2=False`（0 額外延遲）。
- **`n4/operator-2026-12-28.jsonl`（15 筆請求紀錄，12 筆有 `controller_s`）**：
  - **2c（`DEXRAG_FLOW_SKIP_ANSWER=1`）**：跳過 **9/9** 筆已驗證答出請求（`seq 3, 5, 7, 17, 24, 26, 28, 36, 38`），該 9 筆在真主機上原本 `flow.next` **100% 都是 `finish`**，共省下 **7.931 秒（平均 0.881 秒／題，區間 0.640–1.196 秒）**；3 筆 `abstain`（`seq 22, 32, 34`）全數保留呼叫 `flow.control()`。
  - **2a（`DEXRAG_TURN_V2=1`）**：`seq 28`（「OMS2E 是走 CAN」）原句 `desk.confirmed()` 為 `False`，改寫為「OMS2E 是走 CAN 嗎？」後 `desk.confirmed()` 為 `True`，可由 `desk.layout()` 自動轉 `confirmed` 回覆。

---

## 5. 上主機量測計畫（供 `host-kit.md` 納入）

1. **`DEXRAG_TURN_V2=1`（對照組：關）**：
   - 重跑多輪對話集（含 `OMS2E 是走 CAN` 及第 15 場多輪樣本 199 則與 `DOES` 樣本）。
   - **預期**：無問號介面／設定陳述改寫為 `other="new"` 並正確查詢或命中 `confirmed_facts`；原 183 則正確延續不誤切 `new`；真動作 `DOES` 警語召回不降。
   - **證偽線**：原正確延續誤切 `new` 造成漏答增加 > 2%，或 `DOES` 動作漏掉安全警語 → 退回調整提示詞。
2. **`DEXRAG_TURN_THINK=1`（對照組：關）**：
   - 重跑 `Dve過鴨報警是幾福特` → `DEV` / `對 是 DEV` 及其他多錯字追問集。
   - **預期**：第 2 次低強度思考能解碼為「DEV 過壓報警是幾伏特」並查得 85 VDC；正常首輪通過題 0 額外秒數；觸發思考重試時耗時在 45s 內且不增加編造（`check()` 守住）。
   - **證偽線**：思考重試對錯字追問仍大量截斷／無法解碼，或觸發率高導致 p95 逾預算 → 調整 `TURN_THINK_MAX_TOKENS` 或停用。
3. **`DEXRAG_FLOW_SKIP_ANSWER=1`（對照組：關，須同時開 `DEXRAG_HR=1`）**：
   - 重跑真主機對話抽樣，比對開關前後回覆差異與延遲。
   - **預期**：已驗證答出且 `dropped=[]`、無業務詞之題目平均省 ~0.7–1.2 秒／題，答案內容與安全等級零退化。
   - **證偽線**：出現原本靠 `flow.control()` 對「已答但其實答偏」補掛 `HANDOFF_LINE` 的案例明顯增加 → 補條件或停用。

---

## 6. 還沒驗的事（老實列出）

- **真實 LLM（`Qwen3.8-27B-INT4`）實測**：筆電無法連主機送請求；`turn_system_v2.txt` 在真實模型上會不會誤切原本正確的 `same` 延續、`DEXRAG_TURN_THINK=1` 第 2 次低強度思考實際能否穩定解碼「過鴨／福特」與其他未見錯字、以及 1,000 tokens 預算是否會撞截斷，全部尚未實測。
- **Linux worker / `AF_UNIX` 整合測試**：本機 Windows 無 `socket.AF_UNIX`，`deploy/tests/test_t48.py` 與 `test_concurrent.py` 未跑，須上 Linux 主機補跑。
- **`DEXRAG_TURN_V2` + `DEXRAG_TURN_THINK` + `DEXRAG_FLOW_SKIP_ANSWER` 與展示版 14 開關（含 `CHATWRITE`/`KEEP`/`HELD`/`LOOKAGAIN=think`）同開時的端到端延遲與互動**：須上主機實測。
