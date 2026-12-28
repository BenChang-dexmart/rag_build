# neon-task1b 驗證與修正報告

- 工作副本：`C:\data\tmp\dx\sys1\neon1`（分支 `sys-neon1`，起點 `9e2a43f`）
- 規格依據：`C:\data\Dexmart\rag\docs\briefs\2026-12-28\neon-task1b.md`
- 約束檢查：`git -C C:\data\tmp\dx\sys1\neon1 status -s` 僅見 `M turn.py`、`M test_spelling_pick.py`；未改任何規則（`demo/server.py`、`asked.py`）、未改任何 `test_spelling_pick.py` 以外之既有測試、未改 `C:\data\Dexmart\rag`、未 commit/merge/push。

---

## 一、原因證實

**已完全證實。**
- 在 `C:\data\tmp\dx\neon-base\n1b\real-replies.jsonl` 三筆 `loop` 真主機紀錄（`host_seq` 56 `DEV`、109 `對 是 DEV`、105 `DEV`）中，模型皆回傳 `{"message_is": "answers the service", "other": "same", "about": ["DEV"], "holds": [], "understood": false, "question": ""}`。
- 修改前 `turn.py:430`（`take()`）：
  `return out._replace(why=None if waits and other == "same" and not (first and _stands(first.why)) else "not understood")`
  只要有反問在等（`waits = chat_["asks"] and desk.asks_made(state)`）且 `other == "same"`，即使客人這則訊息已經給出／同意型號（`names.now` 非空），`take()` 仍回 `why=None`。
- 回到 `turn.py:684-712`（`_read()`），因 `got.why` 為 `None` 而跳過第 2 次模型重問，直接設 `note["used"] = True`，再因 `question == ""` 進入 `turn.py:712` 呼叫 `server.asked_again(state, engine)`，把同一句「手冊裡沒有「Dve」這個型號，您是指 DEV 嗎？」原樣送回，形成無限迴圈。
- 先前 N1 的測試（`test_spelling_pick.py:93`）僅測到 `{"understood": False, "other": "new", "question": ""}`，未測 `other == "same"`，因此漏掉此迴圈。

---

## 二、改動內容與行號（Acceptance #8：目標 ≤ 3 行）

### 1. 產品程式：`turn.py`（1 行修改，`+1/-1`，符合 ≤ 3 行目標）
```diff
diff --git a/turn.py b/turn.py
index 120f19f..55d988e 100644
--- a/turn.py
+++ b/turn.py
@@ -427,7 +427,7 @@ def take(raw: str, words: str, chat_: dict, names: Named, first: Taken | None =
             full, left = check(question, other, about, words, chat_, names, state, state.get("pending") or chat_["last"] or "")
             if not left:  # it says what the message leaves out. A new question leaves nothing out, and is looked up as typed; what answers us is asked back again
                 return out._replace(question=full)
-        return out._replace(why=None if waits and other == "same" and not (first and _stands(first.why)) else "not understood")
+        return out._replace(why=None if waits and other == "same" and not names.now and not (first and _stands(first.why)) else "not understood")
     question, why = check(question, other, about, words, chat_, names, state, state.get("pending") or chat_["last"] or "")
     if not (first or why) and os.environ.get("DEXRAG_BACKCHECK") == "1" and (gone := _gone_back(question, words, chat_)):
         why = f"{BACK}: {', '.join(gone)}"  # said once: the second reply may keep it
```
- 說明：加入 `and not names.now` 後，只要訊息已提供／同意型號（`turn.named()` 已算出 `names.now` 非空），`take()` 回 `why="not understood"`；`_read()` 依既有流程重問模型一次，若仍失敗則 `_of_the_same()` 因 `names.now` 非空回 `None`，`turn.read()` 僅帶 `note` 返回，由 `deploy/worker.py:196-199` 退回規則（恢復 N1 之前行為）。無新增開關、狀態欄位或新模型呼叫種類。

### 2. 測試程式：`test_spelling_pick.py`（`+145/-2`，詳見第六節）

---

## 三、修改前的失敗訊息（TDD 驗收 #1、#2、#3、#5）

修改 `turn.py` 前執行 `PYTHONUTF8=1 DEXRAG_MVP=3 pytest -q -p no:cacheprovider test_spelling_pick.py`：
- 結果：**`16 failed, 94 passed, 2 warnings in 32.78s`**，穩定重現「回同一句反問」：
  - `test_real_host_loop_cases_fall_back_to_rules[seq56_dev]`、`[seq109_typed]`、`[seq105_upper]`（3 筆 `real-replies.jsonl` 真主機回覆）：均於 `test_spelling_pick.py:200` 失敗 `AssertionError: assert ('model' != 'model')`（系統直接重送同一句拼字反問）。
  - `test_model_failure_or_not_understood_falls_back_to_rules[not_understood_same-*]`（4 組）：均於 `test_spelling_pick.py:108` 失敗 `AssertionError: assert not True`（`trace.turn.used` 為 `True`）。
  - `test_second_call_understood_uses_rewritten_question`：失敗（第 1 次被直接當反問送出，未發起第 2 次重問）。
  - `test_invariant_turn_read_never_reasks_spelling_when_model_given[understood_false_same-*]`（8 組）：均於 `test_spelling_pick.py:282` 失敗，回傳原始反問字典：
    `AssertionError: assert {'status': 'clarify', 'claims': [], 'reply': '手冊裡沒有「Bpv」這個型號，您是指 BVP 嗎？', ...} is None`（`Dve`/`DVE` 亦同）。

---

## 四、修改前後 6 個測試檔數字（筆電 CPU，**假模型重放**）

執行環境：`C:\data\tmp\dx\sys1\neon1`、`PYTHONUTF8=1`、`DEXRAG_MVP=3`、`C:\data\Dexmart\rag\.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider`。

| 測試指令 | 修改前基準（`sys-neon1`） | 修改後（獨立複測實跑） | 備註 |
|---|---:|---:|---|
| `test_turn.py` | 156 passed | **156 passed**（44.76s） | 0 失敗 |
| `test_typo.py test_spelling_pick.py` | 89 passed, 3 skipped | **155 passed, 3 skipped, 5517 subtests passed**（40.60s） | +66 新案例全過，0 失敗 |
| `test_followups.py test_held.py test_keep.py` | 133 passed | **133 passed**（53.63s） | 0 失敗 |

---

## 五、Acceptance #4：影響範圍盤點（有反問在等、模型回 `understood=False`、`other="same"`）

以唯讀 spy 攔截 `turn.take()` 實跑 5 支測試檔（`test_turn.py`、`test_held.py`、`test_keep.py`、`test_followups.py`、`test_spelling_pick.py`），共盤點 46 筆去重情境（皆為假模型重放）：

### 清單 A：`names.now` 為空 → 行為完全不變（5 函式 / 15 組情境）
1. `test_turn.py:707-720` `test_a_question_with_only_its_language_against_it_outlives_a_worse_second_reply`（`kind="model"`, `words="那外殼材質呢"`, `names.now={}`；且 `first.why==NOT_WISHED`）：改前後皆回 `why="not understood"` 保留第 1 句。
2. `test_turn.py:740-753` `test_a_customer_who_needs_a_moment_is_asked_the_same_again`（2 組：`繞線溫度上限是多少` 與 `DVE 的繞線溫度上限`；`words="我去看標籤"`, `names.now={}`）：改前後皆 `why=None`，經 `turn.py:712` `asked_again` 保留原反問（確認「我去看標籤」行為不變）。
3. `test_turn.py:756-766` `test_an_ask_back_for_a_detail_is_counted_as_before`（`DEV 有點問題`；`words="我去看標籤"`, `names.now={}`）：改前後皆 `why=None`，經 `asked_again` → `_no_detail` 照舊計數。
4. `test_held.py:178-186` `test_a_question_of_its_own_is_looked_up_whatever_the_model_calls_itself`（3 `kind` × `held=False/True`，`words="CANopen 那個先不管 我直接送下去了"`, `names.now={}`）：改前後行為完全一致。
5. `test_held.py:189-197` `test_any_other_is_asked_back_again`（5 組 `LOST | said`，`words="那個先不管"`, `names.now={}`）：改前後皆 `why=None`，保留反問。

### 清單 B：`names.now` 非空 → 行為因 `and not names.now` 改變
- **既有 4 支核心檔（`test_turn.py`、`test_held.py`、`test_keep.py`、`test_followups.py`）：0 筆。**
- **僅 `test_spelling_pick.py`（4 函式 / 16 組情境）**：
  1. `test_spelling_pick.py:95-115` `test_model_failure_or_not_understood_falls_back_to_rules[not_understood_same-*]`（4 組：`DEV`/`對`/`BVP`/`是`；`對`/`是` 經 `desk.accepts` 使 `turn.named()` 將候選型號放入 `names.now`）。
  2. `test_spelling_pick.py:192-205` `test_real_host_loop_cases_fall_back_to_rules`（3 組真主機：`seq56` `DEV`、`seq109` `對 是 DEV`、`seq105` `DEV`）。
  3. `test_spelling_pick.py:207-222` `test_second_call_understood_uses_rewritten_question`（1 組：`DEV` 第 1 次讀不懂、第 2 次改寫成功）。
  4. `test_spelling_pick.py:242-284` `test_invariant_turn_read_never_reasks_spelling_when_model_given[understood_false_same-*]`（8 組：`DEV`/`對`/`是`/`對 是 DEV`/`BVP`）。
- **修改前後差異**：修改前於 `turn.py:430` 回 `why=None` → `turn.py:712` 重送同一拼字反問造成迴圈；修改後回 `why="not understood"` → `turn.py:685-701` 重問第 2 次，成功則採用模型改寫題，仍失敗則退回 `deploy/worker.py:196-199` 走規則代換型號並檢索（不再重送同一拼字反問）。

---

## 六、Acceptance #5（規則端自行再問案例）與 Acceptance #6（斷言審核）

### 1. 規則端自行決定再問的案例（pre-N1 既有行為，皆有上限）
當 `turn.read()` 退回規則（`deploy/worker.py:196-199` → `followup_handoff` → `resolve_followup_question` → `DemoEngine.ask`），以下 5 類仍可能由規則自行再問：
1. **拼字反問第 1 輪回覆不明確／條件否定／矛盾／提及另一拼錯詞**（`demo/server.py:246-249` → `_reply_to_offer` `:129-134` → `asked.chosen` `asked.py:798-853` 回 `tuple`）：如「不太確定」（`test_spelling_pick.py:133-135`）、「不知道」、「我去看標籤」、重打拼錯詞「DVE」、「不是 DEV 嗎」、「DEV 或 EV 不確定」、「我是指 BPV」；觸發加「都不是」之第 2 輪反問，上限 1 次（第 2 輪 `again=True` 不再反問）。明確單選（`DEV`/`對 是 DEV`/`對`/`是`）或明確否定（`不是 DEV`/`都不是`）皆回 `str` 不反問。
2. **拼字反問第 1 輪僅要求切換回覆語言**（`asked.py:811-814` → `demo/server.py:101-102, 805`）：如「English please」，改以該語言重問 1 次（第 2 次 `repeated=True` 止）。
3. **無型號反問（`model clarify`）回覆又含新拼錯型號**（`demo/server.py:103, 115-126, 805`）：如回「DVE」觸發新拼字反問。
4. **細節反問（`asks_detail`）或錯字詞反問（`asks_word`）第 1 輪回無資訊／否認**（`demo/server.py:243-245, 265-270` → `desk._ask_detail` `desk.py:834-852`）：如「不清楚」「不是」，`asks_made <= 1` 再問 1 次，之後轉 `engineer`。
5. **規則合併後仍含空白歧義型號或檢索 abstain**（`demo/server.py:836-845` `asked.either`、`flow.ask`/`desk.layout`）。

### 2. Acceptance #6：既有測試斷言審核
- **`test_spelling_pick.py` 以外的既有測試**：**0 條斷言被推翻**，0 檔案被修改。
- **`test_spelling_pick.py` 調整清單**（`+145/-2`）：
  1. `test_model_failure_or_not_understood_falls_back_to_rules`：新增 `{"understood": False, "other": "same", "question": ""}` 參數案例（原 id `not_understood` 改名 `not_understood_new`，新增 `not_understood_same`）。
  2. 新增 `test_real_host_loop_cases_fall_back_to_rules`（3 筆 `real-replies.jsonl` `loop` 案例）。
  3. 新增 `test_second_call_understood_uses_rewritten_question` 與 `test_real_host_works_cases_keep_first_call_rewrite`（2 筆 `real-replies.jsonl` `works` 案例）。
  4. 新增 `test_invariant_turn_read_never_reasks_spelling_when_model_given`（8 組給型號回覆 × 7 種異常假模型回覆 = 56 案例不變式測試）。

---

## 七、還有什麼沒驗

1. **真主機與真 LLM 實測**：筆電無真實模型，上述 6 支測試（444 通過）與 `real-replies.jsonl` 重現皆為**假模型重放**；尚未在 GPU 主機以真實 Qwen 模型實測：
   - 第 1 次 `understood=false` 後，真實模型收到 `AGAIN["not understood"]` 第 2 次重問時，對「Dve過鴨報警是幾福特」＋「DEV」實際會成功改寫出「DEV過壓報警是幾伏特」，還是第 2 次仍回 `understood=false` 退回規則。
   - 兩筆 `works` 案例與其餘第 15 場真實追問在真主機上的端到端表現與延遲（退回前多 1 次重問的耗時）。
2. **其他測試檔**：未執行本次 6 支指定測試檔以外的 repo 測試（如 `deploy/tests/` 或依賴本機字典檔而被跳過的 3 個 `test_typo.py` 測試）。

---

## 第三輪（N1c）

### 1. 改動與 Diff（工作副本 `C:\data\tmp\dx\sys1\neon1`，相對 `9e2a43f`）
`git status -s` 僅見 `M turn.py`、`M test_spelling_pick.py`（`demo/server.py`、其餘測試檔與主目錄 `C:\data\Dexmart\rag` 皆未動；無新開關、欄位或模型呼叫種類）。

- **`turn.py`（`take()` 第 430–431 行，相對 `9e2a43f` 為 `+2/-1`，符合 ≤ 3 行目標）**：將原先 `not names.now` 縮回僅對「等待中為型號拼字反問（`asked.spelling(pending)` 有 `.ask`）」且 `names.now` 非空時生效；細節反問（`asks_detail`）與一般錯字反問（`asks_word`）恢復為 N1b 之前行為。
```diff
diff --git a/turn.py b/turn.py
index 120f19f..f4b85d8 100644
--- a/turn.py
+++ b/turn.py
@@ -427,7 +427,8 @@ def take(raw: str, words: str, chat_: dict, names: Named, first: Taken | None =
             full, left = check(question, other, about, words, chat_, names, state, state.get("pending") or chat_["last"] or "")
             if not left:  # it says what the message leaves out. A new question leaves nothing out, and is looked up as typed; what answers us is asked back again
                 return out._replace(question=full)
-        return out._replace(why=None if waits and other == "same" and not (first and _stands(first.why)) else "not understood")
+        spelling = bool((sp := asked.spelling((state.get("pending") or "").strip())) and sp.ask)
+        return out._replace(why=None if waits and other == "same" and not (spelling and names.now) and not (first and _stands(first.why)) else "not understood")
     question, why = check(question, other, about, words, chat_, names, state, state.get("pending") or chat_["last"] or "")
     if not (first or why) and os.environ.get("DEXRAG_BACKCHECK") == "1" and (gone := _gone_back(question, words, chat_)):
         why = f"{BACK}: {', '.join(gone)}"  # said once: the second reply may keep it
```
- **`test_spelling_pick.py`（第 288–326 行，相對 N1b 新增 `+42/-0`，相對 `9e2a43f` 累計 `+187/-2`）**：新增 `test_detail_askback_with_model_in_wait_reply_keeps_pending_and_escalates`（驗收 #1）與 `test_word_typo_askback_with_model_in_wait_reply_keeps_pending_and_escalates`（驗收 #2），各自以「`DEV 那台我等一下看`」與「`我去看一下 DEV 的標籤`」在假模型回 `understood=False, other="same"` 下驗證第 1 次保留原反問與原 `pending`、第 2 次轉 `engineer` 且 `state=None`。

### 2. 修改前的失敗訊息（N1c 嚴格 TDD，修 `turn.py` 前實跑）
指令：`PYTHONUTF8=1 DEXRAG_MVP=3 pytest -q -p no:cacheprovider test_spelling_pick.py -k "test_detail_askback_with_model_in_wait_reply_keeps_pending_and_escalates or test_word_typo_askback_with_model_in_wait_reply_keeps_pending_and_escalates"`
結果：**`4 failed, 110 deselected in 4.72s`**
- 驗收 #1（細節反問，`test_spelling_pick.py:301`）：
  - `[DEV 那台我等一下看]`：`AssertionError: At index 1 diff: 'DEV 那台我等一下看' != 'DEV 有點問題'`（`pending` 被覆寫為新句）。
  - `[我去看一下 DEV 的標籤]`：`AssertionError: At index 1 diff: '我去看一下 DEV 的標籤' != 'DEV 有點問題'`（`pending` 被覆寫）。
- 驗收 #2（一般錯字反問，`test_spelling_pick.py:321`）：
  - `[DEV 那台我等一下看]` 與 `[我去看一下 DEV 的標籤]`：皆拋 `KeyError: 'state'`（因退回規則未保留 `DEV 的電厭規格` 反問）。

### 3. 修改後 6 個測試檔數字（筆電 CPU，**皆為假模型重放**）
獨立複測指令：`PYTHONUTF8=1 DEXRAG_MVP=3 C:\data\Dexmart\rag\.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider`（於 `C:\data\tmp\dx\sys1\neon1`）：

| 測試指令 | N1b 基準 | N1c 修改後（獨立複測實跑） | 備註 |
|---|---:|---:|---|
| `test_turn.py` | 156 passed | **156 passed**（42.36s） | 0 失敗 |
| `test_typo.py test_spelling_pick.py` | 155 passed, 3 skipped | **159 passed, 3 skipped, 5517 subtests passed**（42.97s） | +4 新 N1c 測試全過，N1b 全數保留，0 失敗 |
| `test_followups.py test_held.py test_keep.py` | 133 passed | **133 passed**（55.20s） | 0 失敗 |
| 合計 | 444 passed, 3 skipped | **448 passed, 3 skipped, 0 failed** | 全數通過 |

### 4. 驗收 #4 實測行為記錄（`typed = "DEV 那台我等一下看"`，假模型回 `understood=False, other="same"`，`answers=PRODUCTS`，只記錄不改）
1. **缺型號反問（`pending = "繞線溫度上限是多少"`, `candidates = []`）**：
   - `asked.spelling("繞線溫度上限是多少")` 為 `None`（`spelling=False`），`take()` 回 `why=None`（1 次模型呼叫，`trace.turn.used=True`）。
   - 結果：保留原缺型號反問——`desk="model"`、`status="clarify"`、`question="繞線溫度上限是多少"`、`state={"pending": "繞線溫度上限是多少", "candidates": []}`、`asked=[]`（不會像 N1b 寬條件時改查「DEV 那台我等一下看 繞線溫度上限是多少」）。
2. **拼字型號反問（`pending = "DVE 的繞線溫度上限"`, `candidates = ["DEV"]`）**：
   - `spelling=True` 且 `names.now={"DEV"}`，`take()` 回 `why="not understood"`，重問第 2 次（共 2 次模型呼叫）仍不懂後，`used=False, why="not understood"` 退回規則（`asked.chosen` 代入 `DEV` 並接上餘字）。
   - 結果：`desk="answer"`、`status="answer"`、`question="DEV 的繞線溫度上限 那台我等一下看"`、`asked=["DEV 的繞線溫度上限 那台我等一下看"]`、`state=None`。
3. **拼字型號反問（`pending = "Dve過鴨報警是幾福特"`, `candidates = ["DEV"]`）**：
   - 同上路徑（`used=False, why="not understood"`, 2 次模型呼叫）：`desk="answer"`、`question="DEV過鴨報警是幾福特 那台我等一下看"`、`asked=["DEV過鴨報警是幾福特 那台我等一下看"]`、`state=None`。

### 5. 還有什麼沒驗
- 上述所有測試與驗收 #4 觀察皆為**筆電假模型重放**，尚未於 GPU 主機以真實 Qwen 模型實測細節反問、一般錯字反問、拼字反問對「DEV 那台我等一下看」與真實追問之端到端輸出。
- 未執行 6 支指定測試檔以外的 repo 測試，亦未實跑依賴本機字典檔而被跳過的 3 個 `test_typo.py` 測試。
