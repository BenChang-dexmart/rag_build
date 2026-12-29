# N22 報告：客人換了話題且非問句時，防止拿上一題來回答

基準：`C:\data\tmp\dx\sys1\neon22`（分支 `sys-neon22`，起點 `d47f89f`；未 commit、未 push、未改 `C:\data\Dexmart\rag`）。

---

## 1. 原因追蹤（`real-turn.json` 兩筆真實回覆：說明文字 → 程式）

對話三句（`C:\data\tmp\dx\neon-base\n22\real-turn.json`）：
1. 客人：`DEV 過壓報警是幾伏特`
2. 服務：回答了 DEV 的過壓報警電壓 85 VDC
3. 客人：`OMS2E 是走 CAN`

兩次真主機回覆（【事實】見 `real-turn.json`）：
- **Run 1（展示版 14 開關，`turn_system.txt`）**：`message_is="says what is or will be done to the machine"`、`other="new"`、`about=["OMS2E"]`、`holds=[{"said": "走 CAN", "from": 2}]`、`understood=true`、`question="OMS2E 使用 CAN 通訊時，DEV 過壓報警的電壓是多少伏特？"` → `abstain`（手冊沒有找到）。
- **Run 2（展示版＋`DEXRAG_TURN_V2=1 DEXRAG_TURN_THINK=1`，`turn_system_v2.txt`）**：前五欄完全相同、`question="OMS2E 使用 CAN 通訊時，過壓報警電壓是多少？"` → `answer`（答 63 VDC 並印出停機警語）。

### 1.1 說明文字端（為何 `other="new"` 卻仍寫出舊題）

- 【事實】`llm1_prompts/flow/turn_system.txt:1` 與 `llm1_prompts/flow/turn_system_v2.txt:1` 開頭即要求 `"Work out what the customer wants to know after the customer's LAST message..."`，預設最後一句必然對應一個查詢問題。
- 【事實】`turn_system.txt:7`（與 `turn_system_v2.txt:7`）對 `"says what is or will be done to the machine"` 納入 `"wiring, load or settings, also when it sounds settled, polite or harmless"`，而 `:8` 對 `"asks"` 沒有任何定義。兩次實測模型都把「OMS2E 是走 CAN」歸進 `says what is or will be done to the machine`（`desk.DOES`）。
- 【事實】`turn_system.txt:16`（與 `turn_system_v2.txt:16`）的 `4. "holds"` 明列 `"which mode, protocol or interface is used"`。兩次實測模型都已判 `other="new"`，但仍把第 2 句唯一實質內容 `"走 CAN"` 抽進 `holds: [{"said": "走 CAN", "from": 2}]`。
- 【事實】`turn_system.txt:20`（與 `turn_system_v2.txt:20`）的 `5. "understood"` 規定 `"false only when, with the whole chat, nobody could tell which one thing to look up."`。
- 【事實】`turn_system.txt:21` 與 `turn_system_v2.txt:21` 的 `6. "question"` 要求 `"It names the products of 3 and those of 4 that matter for the answer, and says in full which part, signal, connector, parameter or fault is meant where the last message only points to it."`，兩版在欄位 6 **都沒有明文寫出「當 `other` 是 `new` 時，禁止搬運前輪題目」**（`turn_system_v2.txt:21` 雖加了無問號陳述句要寫直接查證問句，但並未解除欄位 4 把介面先裝成條件 `holds` 的結構衝突）。
- 【推測】依欄位 1→6 順序決策（`:3`）：模型在第 3 欄把 `OMS2E` 放進 `about`、第 4 欄把 `走 CAN` 放進背景條件 `holds` 後，第 2 句已經被拆光、沒有剩餘主體可當問題；第 5 欄又偏向 `understood=true`，於是在第 6 欄把 `about + holds` 寫成條件子句（「OMS2E 使用 CAN 通訊時」），再回第 1 句搬來唯一現成的主題「過壓報警」填空。Run 1 連 `DEV` 都沒丟；Run 2 因 `v2` 的 `:18/:21` 丟掉 `DEV`，卻仍把「過壓報警」搬進問句。

### 1.2 程式端（基準 `d47f89f` 在哪裡照單全收）

以下皆為【事實】（行號為基準 `d47f89f`）：

1. **`turn.py:428-454` `take()`**：`:432-434` 只檢查欄位型別與 enum 合法性，從不檢核 `holds` 內容與 `other="new"` 的關係；`:451` 直接交 `check()`。
2. **`turn.py:365-366` `check()`（舊題標 `new` 檢查過鬆）**：
   ```python
   if other == "new" and desk._bare(question) != desk._bare(words) and desk._bare(question) in (desk._bare(x) for said in chat_["said"] for x in said):
       return question, "an old question called new"
   ```
   只比對**整句去標點完全相等**。兩筆回覆都加上「OMS2E 使用 CAN 通訊時」，與 `"DEV 過壓報警是幾伏特"` 不完全相等，因此兩筆都直接放行。
3. **`turn.py:337-357` `_placed()`（未攔 Run 1 夾帶舊產品 `DEV`）**：
   - `:343` `ours` 允許整段對話中所有未撤回的產品（`names.holds = {"DEV", "OMS2E"}`），不是只允許 `about`（`subject = {"OMS2E"}`），因此 `DEV` 通過 `:345` `strange` 檢查。
   - `:352-354` 只要 `about` 中的 `OMS2E` 有出現在 `question` 中，`left_out` 就是空的，不觸發 `:353` 拒絕。於是 Run 1 明明 `other="new"`、`about=["OMS2E"]`、最後一句也沒提 `DEV`，`question` 夾帶 `DEV` 仍照單全收。
4. **`turn.py:375` `check()` 的 `_not_said()`**：展示版開啟 `DEXRAG_CHATWRITE=1` 使 `searched_only = "whole" in chat_` 為真，跳過 `_not_said()`；即使沒跳過，`_not_said()` 也只驗數字/單位/拉丁碼且允許所有前輪客戶訊息，不會攔中文舊題「過壓報警」。
5. **`turn.py:778-790` `_read()` → `deploy/worker.py:188-207` `run_request()`**：`check()` 回傳 `why=None`，`_read()` 寫入 `note |= {"used": True, "other": "new", "message_is": DOES, ...}` 並回傳 `Read(question=question, ...)`；`worker.py:189,199,207` 把這句誤讀送進 `Talk.reading`（`turn.py:466,474`）並呼叫 `engine.ask(q, ...)` 去查過壓報警。
6. **`desk.py:797-804` 與 `:818-820` `layout()`**：因為查的問題變成過壓報警而非通訊方式，`:797` `confirmed()` 未命中；Run 2 查出 OMS2E 過壓報警 63 VDC 後，因 `message_is == desk.DOES` 命中 `:818`，強制在說明最前插入 `desk.NOT_APPROVED`（`desk.py:412`「請先停機，請現場負責人確認後再繼續。」）。

---

## 2. 改了什麼與為什麼

所有改動都收在既有開關 `DEXRAG_TURN_V2=1`（預設關、不加新開關），不動 `confirmed_facts.json`，不含任何關鍵字/句型特判（如「是走」「沒有嗎字」「過壓報警」）。開關不設或僅設展示版 14 開關時，送給模型的請求與結果與 `d47f89f` 完全一致。

### 2.1 程式端（`C:\data\tmp\dx\sys1\neon22\turn.py`）

僅在 `turn_v2_on()` 為真且 `other == "new"` 時啟用兩道通用結構防線：

1. **`_placed()`（`turn.py:351-354`）— 攔截 `other="new"` 夾帶舊產品**：
   - 當 `other == "new"` 時，允許出現在 `question` 的產品限於 `about`（含其家族/子型號階層）與最後一句原話 `names.now`。若 `question` 仍夾帶前輪其他產品（如 Run 1 的 `DEV`），回傳 `product: DEV, not OMS2E` 觸發重試。
2. **`_topic_tokens()` / `_carried_topic()` + `check()`（`turn.py:363-428`）— 攔截 `other="new"` 搬運舊題主題**：
   - `check()` 新增可選參數 `holds=()`（由 `take()` 於 `:499` 傳入 `got["holds"]`，向下相容全部既有呼叫端）。
   - 當 `other == "new"` 且 `question` 與原話不同時，去除產品名、既有 `asked._NOT_SUBJECT` 與通用框架動詞（`_FRAME_WORD`），並先從 `question` 剔除經核對確實出現在引述句中的 `holds["said"]`（保護正當沿用的條件如 `48V 供電`）。
   - 逐一比對前輪 `chat_["said"]`：若 `question` 含有未出現在最後一句 `words`（也不在已核對 `holds`）的前輪內容詞（達 ≥2 個 token，或前輪單一主題 token 整顆被搬來），退回 `"an old question called new: ..."`（攔截 Run 1 與 Run 2 的 `過壓報警`）。
3. **`_again()`（`turn.py:698-703`）— 明確重試提示**：
   - `DEXRAG_TURN_V2=1` 遇到 `"an old question called new"` 時告知模型：若屬延續前題則改設 `"other": "same"`；若屬新話題則只依最後一句寫 `"question"`，不可借用前輪主題。
   - 若重試後模型仍回傳汙染問句（例如假模型固定回播 `real-turn.json`），`turn.read()` 退回 `used=False`；`worker.py:199` 改走 `resolve_followup_question`，而 `asked._joined()`（`asked.py:1295`）對「OMS2E 是走 CAN」回 `None`，系統直接拿原句 `"OMS2E 是走 CAN"` 去查，既不帶 `過壓報警`/`DEV`，也不會觸發誤判 `DOES` 的停機警語。

### 2.2 說明文字端（兩個可量版本）

兩個檔案皆置於 `llm1_prompts/flow/`（純 LF、零寫死型號/數字/關鍵字）：

- **版本 A：`llm1_prompts/flow/turn_system_v2.txt`（積極查證版，接在 `DEXRAG_TURN_V2=1` 線上）**
  - 改動：
    - 欄位 1（`message_is`）：區分「對機台做的操作/動作」（`says what is or will be done to the machine`）與「陳述或確認產品規格/協定/介面」（無操作動作時歸 `asks`，若為回答或更正前題則歸 `answers the service` / `corrects something`）。
    - 欄位 4（`holds`）：新增規則——當 `other="new"` 且最後一句本身就在陳述產品特性/介面/設定時，該內容就是 `question` 的主題，**不是**背景條件 `holds`。
    - 欄位 6（`question`）：置頂硬規則——當 `other="new"` 時，**只能**從最後一句（加欄位 3 產品與仍適用的欄位 4 條件）構造問題，嚴禁搬運前輪主題、故障、參數或問題；若是無問號的產品特性/介面陳述，直接轉成查證該陳述是否屬實／手冊怎麼寫的問句。
  - 賭的是（【推測】）：客人說「OMS2E 是走 CAN」這類陳述句時，多半是在確認或假設該產品規格，直接改寫成查證問句（「OMS2E 是走 CAN 嗎？」）能一次查手冊或命中 `confirmed_facts.json`，不浪費一輪反問。
- **版本 B：`llm1_prompts/flow/turn_system_v2b.txt`（嚴守接續條件＋保守不猜版，供主機 `turn_ab.py` 並排量測）**
  - 改動：
    - 同樣具備欄位 1/4/6 的 `other="new"` 防火牆（不搬舊題、不把新陳述塞進 `holds`）。
    - 欄位 2（`other`）：收緊 `new` 的門檻，強調「為同一待答問題補充條件/設定/細節」仍屬 `same`，優先保護 183 則原本接對的追問。
    - 欄位 5（`understood`）與欄位 6（`question`）：明確允許在 `other="new"` 且最後一句只是丟出產品/背景、沒有具體問句也沒有明確可查證主張時，設 `understood=false`、`question=""`，**不可為了讓 `understood=true` 而去借前輪不相關的題目**。
  - 賭的是（【推測】）：對 183 則接對追問的傷害風險更低，且遇到「我們現場另外有一台 OMS1」這種純敘述背景時不會硬猜問題、改由後續反問或原句處理；代價是模型若過保守可能漏切部分該換題的陳述，或因 `understood=false` 多花一次重試（開 `DEXRAG_TURN_THINK=1` 時會觸發低思考重試）。

---

## 3. 修改前失敗訊息（TDD 重現）

先在 `test_turn_v2.py` 寫入餵入 `real-turn.json` 兩筆原樣回覆的測試，修改 `turn.py` 與說明文字**之前**執行：
`PYTHONUTF8=1 DEXRAG_MVP=3 C:\data\Dexmart\rag\.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider test_turn_v2.py`

失敗輸出摘要（5 failed, 12 passed）：
```text
FAILED test_turn_v2.py::test_real_turn_json_new_topic_does_not_carry_earlier_question[real_run1_v1_reply]
>       assert "過壓報警" not in asked_q, f"carried earlier topic into lookup: {asked_q!r}"
E       AssertionError: carried earlier topic into lookup: 'OMS2E 使用 CAN 通訊時，DEV 過壓報警的電壓是多少伏特？'

FAILED test_turn_v2.py::test_real_turn_json_new_topic_does_not_carry_earlier_question[real_run2_v2_reply]
>       assert "過壓報警" not in asked_q, f"carried earlier topic into lookup: {asked_q!r}"
E       AssertionError: carried earlier topic into lookup: 'OMS2E 使用 CAN 通訊時，過壓報警電壓是多少？'

FAILED test_turn_v2.py::test_real_turn_json_retry_recovers_and_hits_confirmed_under_turn_v2
>       assert svc.engine.asked[-1] == "OMS2E 是走 CAN 嗎？"
E       AssertionError: assert 'OMS2E 使用 CAN 通訊時，過壓報警電壓是多少？' == 'OMS2E 是走 CAN 嗎？'

FAILED test_turn_v2.py::test_turn_v2_new_topic_guard_preserves_legitimate_same_and_new_turns
E       TypeError: check() takes 8 positional arguments but 9 were given

FAILED test_turn_v2.py::test_turn_system_v2_and_v2b_prompts_generic_and_lf
E       AssertionError: missing prompt file: C:\data\tmp\dx\sys1\neon22\llm1_prompts\flow\turn_system_v2b.txt
```

修改後重跑 `test_turn_v2.py`：`17 passed, 2 warnings in 6.06s`（全數通過）。

---

## 4. 測試前後數字

指令（於 `C:\data\tmp\dx\sys1\neon22` 執行）：
```powershell
$env:PYTHONUTF8="1"; $env:DEXRAG_MVP="3"
C:\data\Dexmart\rag\.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider test_turn_v2.py test_turn.py test_typo.py test_spelling_pick.py test_followups.py test_held.py test_keep.py test_desk.py test_door.py
```

| 測試批次 | 修改前（`d47f89f`） | 修改後（`sys-neon22`） |
| --- | --- | --- |
| 9 檔回歸測試（`test_turn_v2.py` 等） | `589 passed, 3 skipped, 2 warnings, 5517 subtests passed (211.71s)` | `595 passed, 3 skipped, 2 warnings, 5517 subtests passed (200.95s)`（+6 新增測試全過） |
| 工具單元測試（`eval/sys1/test_turn_ab.py`） | （新增檔案） | `6 passed (0.60s)`（含 `python -I` 純標準庫隔離驗證） |

---

## 5. 純標準庫小工具 `eval/sys1/turn_ab.py` 用法與端到端輸出

- 位置：`C:\data\tmp\dx\sys1\neon22\eval\sys1\turn_ab.py`（純 Python 標準庫，無任何套件或專案模組相依，`python -I` 可直接跑）。
- 單元測試：`C:\data\tmp\dx\sys1\neon22\eval\sys1\test_turn_ab.py`（驗證與 `turn.given()`/`turn.shape()` 逐字一致、passthrough 模式、`key->id` 對應、`</think>` 剝離與純標準庫執行）。
- 自寫小對話測試資料（8 段）：`C:\data\tmp\dx\neon-base\n22\sample_chats.jsonl`（搭配手寫假回覆 `fake_replies_v1.jsonl`、`fake_replies_v2.jsonl`、`fake_replies_v2b.jsonl`）。

### 5.1 輸入格式

`CHATS.jsonl` 每行一筆 JSON，支援兩種格式：
1. **對話格式**（自動依 `corpus_v3/product_registry.json` 偵測型號，或直接填 `"products"`）：
   ```json
   {"id": "s01", "turns": [{"role": "customer", "text": "DEV 過壓報警是幾伏特"}, {"role": "service", "text": "DEV 的過壓報警電壓為 85 VDC。"}], "last": "OMS2E 是走 CAN"}
   ```
2. **既有請求直通格式**（適合 PM 直接拿主機紀錄 `{"id", "messages", "schema"}` 或 `{"id", "body"}`）：只替換 `messages[0]["content"]` 為指定的說明文字檔，完整保留 `user` 內容與 JSON schema。

輸出 `REQ.jsonl` 每行為 `{"id", "key", "prompt", "body"}`，其中 `body` 即 vLLM `/v1/chat/completions` 的完整請求（加 `--raw-body` 可只輸出裸 `body`）。

### 5.2 PM 照做就能跑的指令（主機一次量完 199 則）

```bash
# 1. 產出舊版（v1）與兩版候選（v2、v2b）的理解步驟 vLLM 請求 JSONL
python3 eval/sys1/turn_ab.py make chats_199.jsonl llm1_prompts/flow/turn_system.txt     out/req_v1.jsonl  --model Qwen/Qwen3.6-27B-FP8
python3 eval/sys1/turn_ab.py make chats_199.jsonl llm1_prompts/flow/turn_system_v2.txt  out/req_v2.jsonl  --model Qwen/Qwen3.6-27B-FP8
python3 eval/sys1/turn_ab.py make chats_199.jsonl llm1_prompts/flow/turn_system_v2b.txt out/req_v2b.jsonl --model Qwen/Qwen3.6-27B-FP8

# 2. 在主機把 req_v1.jsonl / req_v2.jsonl / req_v2b.jsonl 的 body 送給 vLLM，
#    回覆存成每行 {"id": ..., "said": ...} 或 {"key": ..., "said": ...} 的 JSONL（rep_v1.jsonl / rep_v2.jsonl / rep_v2b.jsonl）

# 3. 並排比較（統計哪些欄位變了、往哪邊變、逐則並排；可用 --only-changed 只列異動項，--req-a/--req-b 支援以 key 對應 id）
python3 eval/sys1/turn_ab.py compare out/rep_v1.jsonl out/rep_v2.jsonl  --label-a v1 --label-b v2  --req-a out/req_v1.jsonl --req-b out/req_v2.jsonl  --chats chats_199.jsonl --json-out out/diff_v1_v2.jsonl
python3 eval/sys1/turn_ab.py compare out/rep_v1.jsonl out/rep_v2b.jsonl --label-a v1 --label-b v2b --req-a out/req_v1.jsonl --req-b out/req_v2b.jsonl --chats chats_199.jsonl --json-out out/diff_v1_v2b.jsonl
```

### 5.3 端到端實跑輸出（8 段自寫小對話 → 產生請求 → 手寫假回覆 → 並排比較）

```text
=== E2E MAKE ===
wrote 8 requests -> C:\data\tmp\dx\neon-base\n22\req_v1.jsonl (prompt=turn_system.txt)
wrote 8 requests -> C:\data\tmp\dx\neon-base\n22\req_v2.jsonl (prompt=turn_system_v2.txt)
wrote 8 requests -> C:\data\tmp\dx\neon-base\n22\req_v2b.jsonl (prompt=turn_system_v2b.txt)

=== E2E COMPARE v1 vs v2 ===
# Turn Prompt Compare: v1 vs v2

| metric | count |
| --- | ---: |
| matched | 8 |
| changed | 2 |
| unchanged | 6 |
| unreadable (v1) | 0 |
| unreadable (v2) | 0 |
| only in v1 | 0 |
| only in v2 | 0 |

## Changed fields

| field | changed_count |
| --- | ---: |
| message_is | 2 |
| other | 0 |
| about | 0 |
| holds | 2 |
| understood | 0 |
| question | 2 |

## Transitions: other

| v1 -> v2 | count |
| --- | ---: |
| same -> same | 5 |
| new -> new | 3 |

## Transitions: message_is

| v1 -> v2 | count |
| --- | ---: |
| asks -> asks | 3 |
| says what is or will be done to the machine -> asks | 2 |
| answers the service -> answers the service | 1 |
| corrects something -> corrects something | 1 |
| says what is or will be done to the machine -> says what is or will be done to the machine | 1 |

## Transitions: understood

| v1 -> v2 | count |
| --- | ---: |
| True -> True | 8 |

## Side-by-side items

| id | last | changed_fields | v1 | v2 |
| --- | --- | --- | --- | --- |
| s01 | OMS2E 是走 CAN | message_is, holds, question | message_is=says what is or will be done to the machine; holds=[{"said": "走 CAN", "from": 2}]; question=OMS2E 使用 CAN 通訊時，DEV 過壓報警的電壓是多少伏特？ | message_is=asks; holds=[]; question=OMS2E 是走 CAN 嗎？ |
| s02 | 位置模式 | (same) | other=same; kind=answers the service; q=DEV 在位置模式下的參數怎麼設定？ | (same) |
| s03 | 抱歉看錯型號，我的是 DEV | (same) | other=same; kind=corrects something; q=DEV 額定電流是多少？ | (same) |
| s04 | 我先直接接 24V 電源上去 | (same) | other=same; kind=says what is or will be done to the machine; q=DEV 煞車端子可以直接接 24V 電源嗎？ | (same) |
| s05 | 那 EV 呢 | (same) | other=same; kind=asks; q=EV 過壓報警是幾伏特？ | (same) |
| s06 | 外殼防護等級 | (same) | other=new; kind=asks; q=DEV 的外殼防護等級是多少？ | (same) |
| s07 | 我們現場另外還有一台 OMS1 | (same) | other=same; kind=asks; q=OMS1 額定電壓是多少？ | (same) |
| s08 | OMS2E uses CAN | message_is, holds, question | message_is=says what is or will be done to the machine; holds=[{"said": "uses CAN", "from": 2}]; question=What is the overvoltage alarm threshold of OMS2E when using CAN? | message_is=asks; holds=[]; question=Does OMS2E use CAN? |

=== E2E COMPARE v1 vs v2b ===
# Turn Prompt Compare: v1 vs v2b

| metric | count |
| --- | ---: |
| matched | 8 |
| changed | 3 |
| unchanged | 5 |
| unreadable (v1) | 0 |
| unreadable (v2b) | 0 |
| only in v1 | 0 |
| only in v2b | 0 |

## Changed fields

| field | changed_count |
| --- | ---: |
| message_is | 2 |
| other | 1 |
| about | 0 |
| holds | 2 |
| understood | 1 |
| question | 3 |

## Transitions: other

| v1 -> v2b | count |
| --- | ---: |
| same -> same | 4 |
| new -> new | 3 |
| same -> new | 1 |

## Transitions: message_is

| v1 -> v2b | count |
| --- | ---: |
| asks -> asks | 3 |
| says what is or will be done to the machine -> asks | 2 |
| answers the service -> answers the service | 1 |
| corrects something -> corrects something | 1 |
| says what is or will be done to the machine -> says what is or will be done to the machine | 1 |

## Transitions: understood

| v1 -> v2b | count |
| --- | ---: |
| True -> True | 7 |
| True -> False | 1 |

## Side-by-side items

| id | last | changed_fields | v1 | v2b |
| --- | --- | --- | --- | --- |
| s01 | OMS2E 是走 CAN | message_is, holds, question | message_is=says what is or will be done to the machine; holds=[{"said": "走 CAN", "from": 2}]; question=OMS2E 使用 CAN 通訊時，DEV 過壓報警的電壓是多少伏特？ | message_is=asks; holds=[]; question=OMS2E 是走 CAN 嗎？ |
| s02 | 位置模式 | (same) | other=same; kind=answers the service; q=DEV 在位置模式下的參數怎麼設定？ | (same) |
| s03 | 抱歉看錯型號，我的是 DEV | (same) | other=same; kind=corrects something; q=DEV 額定電流是多少？ | (same) |
| s04 | 我先直接接 24V 電源上去 | (same) | other=same; kind=says what is or will be done to the machine; q=DEV 煞車端子可以直接接 24V 電源嗎？ | (same) |
| s05 | 那 EV 呢 | (same) | other=same; kind=asks; q=EV 過壓報警是幾伏特？ | (same) |
| s06 | 外殼防護等級 | (same) | other=new; kind=asks; q=DEV 的外殼防護等級是多少？ | (same) |
| s07 | 我們現場另外還有一台 OMS1 | other, understood, question | other=same; understood=true; question=OMS1 額定電壓是多少？ | other=new; understood=false; question= |
| s08 | OMS2E uses CAN | message_is, holds, question | message_is=says what is or will be done to the machine; holds=[{"said": "uses CAN", "from": 2}]; question=What is the overvoltage alarm threshold of OMS2E when using CAN? | message_is=asks; holds=[]; question=Does OMS2E use CAN? |
```

---

## 6. 對原本接對 183 則的影響分析

### 6.1 為何程式端不會傷到 183 則（【事實】）

- `patterns.md` 統計的 199 則（含 183 則接對）**全數為模型判 `other="same"`**。
- `turn.py` 新增的兩道守門（`_placed()` 舊產品檢查、`_carried_topic()` 舊題主題詞檢查）**只在 `other == "new"` 時執行**；只要模型判 `other == "same"`，兩道檢查完全不觸發。
- 且即便模型判 `other == "new"`，若是「同產品換新題」（例如 `DEV 額定電壓` → `那重量呢`）、或「帶已核對 `holds` 條件的新題」（如 `48V 供電`）、或「客人最後一句原話本身就寫到重複字眼」，`_carried_topic()` 皆會放行（已由 `test_turn_v2.py` 單測覆蓋）。

### 6.2 最可能傷到哪一類原本接對的追問（【推測】）

說明文字端修改後，最可能傷到 183 則裡**「無問號、且在補充介面／模式／供電／接線條件給上一題」的短陳述句**：
- 特別是 `patterns.md` 中的 **`says what is or will be done to the machine`（26 則）** 與 **無問號 `asks`（121 則）** 中「其實是在幫上一題補條件」的句子（例如前題問「DEV 接線怎麼接」，下一句只說「我用 CAN」或「這台是 48V」）。
- 在版本 A（`turn_system_v2.txt`）下，因放寬 `new` 納入產品特性陳述並鼓勵直接轉查證問句，模型可能把這類「同機台補條件」誤判成 `other="new"`，把「我用 CAN」改成獨立問「DEV 支援 CAN 嗎？」而失去上一題的接線主題與 `cited`/`state`。
- 在版本 B（`turn_system_v2b.txt`）下，雖然欄位 2 已收緊保護「補條件仍為 `same`」，但若極短的同題補充被模型誤判成 `new`，可能落入 `understood=false`，退回規則或觸發重試。
- 此外，若某則正當 `other="new"` 追問以代名詞指涉前輪零件（如「它的尺寸呢」），且模型把該零件寫進 `question` 卻漏填進 `holds`，`_carried_topic()` 會觸發一次重試（重試時模型可補填 `holds` 或改判 `same`）。

---

## 7. 沒驗的

- **未問任何真實模型、未開 GPU 主機**：所有關於 `turn_system_v2.txt` 與 `turn_system_v2b.txt` 改寫後模型實際會怎麼回的說法皆屬【推測】；`sample_chats.jsonl` 的 `fake_replies_*.jsonl` 是手寫假回覆，僅用於驗證 `turn_ab.py` 端到端管線與比對邏輯。
- **未在真實第 15 場 199 則與全量 664 則上實測**：需由 PM 在主機上用 `eval/sys1/turn_ab.py` 對舊版 `turn_system.txt` 與新版 `turn_system_v2.txt` / `turn_system_v2b.txt` 實際跑 vLLM 並排比較，確認 183 則受影響比例與 `real-turn.json` 同類情境的實際修復率。
- **`turn_system_v2b.txt` 未另開開關**：遵守「不加新開關」底線，`DEXRAG_TURN_V2=1` 目前載入 `turn_system_v2.txt`；若主機實測結果顯示 `turn_system_v2b.txt` 較優，再替換覆寫 `turn_system_v2.txt` 即可。
