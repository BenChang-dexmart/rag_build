# 方向 3 報告：交給工程師的信（A2、A3、A4 與工程師視角檢視）

- 工作副本：`C:\data\tmp\dx\sys1\neon12a`（分支 `sys-neon12a`，起點 `28f2aa1`）
- 修改前後樣本信：
  - `C:\data\tmp\dx\neon-base\n20\samples-d3\before.txt`、`before.html`
  - `C:\data\tmp\dx\neon-base\n20\samples-d3\after.txt`、`after.html`
  - （同步複製於 `C:\data\tmp\dx\neon-base\n12a\`：`before.txt`、`before.html`、`after.txt`、`after.html`）
- 產生腳本：`C:\data\tmp\dx\neon-base\n20\samples-d3\gen_samples.py`

---

## 一、三項問題修改前重現（實測於 `28f2aa1`）

以合成兩輪對話（第 1 輪：`DEV-4 閃了 7 下，撥碼站號怎麼設？`、AI 回覆含兩欄 Markdown 表格與 `<br>`；第 2 輪：`請幫我轉真人`）在修改前實跑：

1. **A2（重現）**：第 2 輪按下寄信時，主旨變成 `[案件 9a9db09e][技術][DEV-4] 請幫我轉真人`，`【要處理的問題】` 只剩 `請幫我轉真人`，工程師無法從主旨或問題摘要看出實際技術問題。
2. **A3（重現）**：實跑 `tickets.alarm_words()`：
   - `"DEV 紅燈閃了 7 下"` → `None`（漏掉「了」）
   - `"紅燈閃爍了3次"` → `None`
   - `"dev4 閃 2 次"` → `"4 閃"`（誤抓型號尾碼 `4`）
   - `"DEV-4 閃2下"` → `"4 閃"`
   - `"DEV-4 閃了 7 下，撥碼站號怎麼設？"` → `"4 閃"`（`/api/tickets/draft` 自動帶入 `alarm: "4 閃"`）
   - `"7 閃 2 次"` → `"7 閃"`（前後皆有數字時誤取前面）
3. **A4（重現）**：AI 回覆含兩欄表與 `<br>` 時，純文字版直接印出 `| --- | --- |` 與 `<br>`；HTML 版無 `<table>` 標籤，把 `<br>` 跳脫印成 `&lt;br&gt;` 與原始 `| --- | --- |`。

---

## 二、設計理由與改動明細

所有修改均為純修錯（不需開關）、只用 Python 標準庫、無新增第三方套件／執行緒／計時器／佇列／重試、全檔 UTF-8 純 LF（`CR: 0`）。

### A2：以系統紀錄判斷是否查過手冊（`deploy/tickets.py`、`deploy/mail.py`）

- **判斷欄位**：由 `kind == "request"` 紀錄的 `status`、`question_asked`、`route_kind`、`outcome` 判斷，於 `Tickets.add(rec)` 建立 `T.looked_up[rid] = question_asked`（服務重啟時由 `T.load(store.cfg.logs)` 自鏈結日誌完整重建），並以 `T.danger` 記錄 `route_kind == "desk_danger"`：
  - 認定為「有查過手冊／公司確認事實」：`status == "ok"`、有 `question_asked` 且非 `logstore.REDACTED`，且 `route_kind == "desk_confirmed"` 或（`outcome != "desk"` 且 `route_kind` 不以 `"desk_"` 開頭）——與 `deploy/conversations.py:74-77` 既有定義一致。
  - 若寄信的那一輪 `rid` **不在 `T.looked_up` 且不在 `T.danger`**（例如 `desk_human`「請幫我轉真人」、`desk_complaint`「你答錯了」、`desk_sales`、`desk_thanks`、`desk_nothing`、錯誤輪等），在 `talk[:pos]`（僅限 `rid` 之前，絕不偷看後面的對話）往回找最近一輪在 `T.looked_up` 的紀錄 `prev`：
    - 主旨與 `【要處理的問題】` 改用 `T.looked_up[prev["request_id"]]`（照引擎實際查詢的完整問題，並帶入 `prev` 的 `cut` 截斷標記）。
    - `rid` 的客人原話於 `【要處理的問題】` 下另列一行 `客人最後說：...`（HTML 版為 `<b>客人最後說：</b>...`）。
  - **為何排除 `T.danger`（`desk_danger` 事故回報）**：若客人在一般查詢後回報「EV 馬達冒煙了，同事的手燙傷了」，該輪本身就是緊急事故，絕不該被前面的普通技術題蓋掉主旨。
- **`T.looked_up` 為空的情況與退回行為（驗收 #2）**：
  1. 對話中從未有任何查過手冊的輪次（例如「你好」→「請幫我轉真人」）：找不到 `prev` → **與修改前完全相同**（不顯示「客人最後說」）。
  2. 前面所有查詢都失敗／被拒（`status != "ok"`，如 `error_timeout`、`rejected_input`、`WorkerUnavailable`、`question_asked=None`）：不在 `T.looked_up` → 退回本輪原問句。
  3. 紀錄經個資遮蔽（`deploy/redact.py` 將 `question_asked`/`view` 改為 `"[redacted]"`）：`T.add` 略過且 `turns()` 不納入已遮蔽輪次 → 不洩漏遮蔽內容，無其他查過輪次時退回本輪。
  4. **服務重啟後**：正常重啟時 `T.load(store.cfg.logs)` 會重播所有日誌段重建 `T.looked_up`（已於 `test_a2` 測試刪除 outbox 後重啟 `self.s.start()`＋`reconcile()` 驗證結果一致）。只有在舊日誌段遺失／損毀或無 `conversation_id`（`turns()` 只含本輪 `rid`）時，`talk[:pos]` 為空 → 安全退回 `T.asked.get(rid) or question_of(rid, username) or ""`（不當掉、與修改前一致）。

### A3：`tickets.alarm_words()` 修正（僅改 `deploy/tickets.py`，未動 `graph1.py` 或 `alarm_words.py`）

- 閃爍詞與數字之間允許選填「了」（`{blink}\s*了?\s*{NUM_PATTERN}\s*(?:下|次|times?)?`）。
- 數字在閃爍詞前方時：
  - 加負向回顧 `(?<![A-Za-z0-9-])`，緊接在英文字母、數字或連字號後的數字視為型號或長數字的一部分（排除 `dev4`、`DEV-4`、`DEV12` 等誤抓）。
  - 加負向預測 `(?!\s*了?\s*{NUM_PATTERN})`，當閃爍詞前後皆有數字（如 `7 閃 2 次`、`7 閃了 2 下`）時，跳過前方數字、改取後方次數。

### A4：共用單一 Markdown 表格解析器（`deploy/mail.py`、`deploy/app.py`）

- 原本全倉唯一將 Markdown 表格轉 HTML 的函式是 `deploy/app.py:render_text()`，但 `deploy/mail.py` 為獨立寄信程序須維持純標準庫（不可匯入 `fastapi`/`markupsafe`）。
- 因此將純標準庫的表格分段解析抽為 `deploy/mail.py:table_blocks(text)`，由 **`deploy/mail.py` 與 `deploy/app.py:render_text()` 共同呼叫**（不重複寫第二份解析器）。
- 安全與相容設計：
  - 僅對 `【完整對話】` 中的 `AI i` 回覆套用表格渲染；客人輸入（`客人 i`、姓名、表單欄位、意見）絕不解析表格或 `<br>`，避免客戶端標記注入。
  - **無表格時逐位元組不變**：若 `AI i` 不含表格區塊，文字版與 HTML 版直接走原輸出，實測與修改前逐位元組完全一致。
  - **有表格時**：
    - 純文字版：去掉 `|---|---|` 分隔列、儲存格內 `<br>`（含 `<br/>`、`<br />`）改為 `" / "`，列與欄以 ` | ` 呈現，保留表前後一般文字。
    - HTML 版：轉成真 `<table style="border-collapse:collapse;...">`（多列表首列用 `<th>` 搭淡青底 `#f0faf8`，資料列用 `<td>`），儲存格先以 `<br\s*/?>` 切段再逐段 `html.escape()` 後用 `<br>` 接回——`<script>`/`<b>` 照舊跳脫，只有合法 `<br>` 變成換行。

### 修改檔案與行數

| 檔案 | 變動行數 | 改動位置與內容 |
|---|---:|---|
| `deploy/tickets.py` | +24 / -4 | `Tickets.__init__`/`add`（L116–151，新增 `looked_up`、`danger`）；`alarm_words()`（L355–363）；`case_of()`（L411–426） |
| `deploy/mail.py` | +85 / -5 | 新增 `table_blocks()`、`_plain_reply()`、`_html_reply()`（L74–138）；`sections()` 加「客人最後說」與 `render()` 呼叫表格渲染（L140–178） |
| `deploy/app.py` | +6 / -16 | `render_text()`（L167–175）改呼叫 `mail.table_blocks()` 共用單一解析器 |
| `deploy/tests/test_human_mail.py` | +144 / -0 | 新增 `test_a2_...`、`test_a3_...`、`test_a4_...`（L394–536） |

---

## 三、工程師視角檢視（方向 3 延伸觀察，供 `ideas.md` 參考）

實際以收信工程師身份檢視修後的 `after.txt` 與 `after.html`，發現 4 點仍會影響現場分派效率（考量本單「無表格時逐位元組不變」與「客人預覽＝實際寄出」兩條邊界，下列均列為後續建議、本次未擅改信件契約）：

1. **`hr_handoff` 附表回覆下，`【AI 引用的手冊】` 印成「沒有引用」（實測於 `after.txt`）**：當引擎回 `status="abstain"`（`hr_handoff`）並附上整張手冊表格時，`sections["sources"]` 為空，導致信件上方顯示 `【AI 引用的手冊】沒有引用`，但下面 `AI 1` 明明貼了手冊表。若未來讓 `turn()` 同步收集附表來源或標註「詳見對話附表」，工程師可更快對應手冊頁碼。
2. **信件內文缺少台灣時間戳記**：目前 `【案件】` 與 `【完整對話】` 都沒有時間欄位（僅 SMTP `Date` 標頭為 UTC，且 demo 檢視頁 `fake_smtp.py` 未顯示 `Date`）；工程師轉寄信件或事後追查多輪對話間隔時，看不到發生時間。
3. **多輪對話中未標記「從哪一輪按下轉寄」與「觸發緊急的原文」**：對話超過 3 輪時，工程師要從頭讀完整對話才能知道客人是哪一輪遇到瓶頸，以及 `[緊急]` 是因對話內事故還是表單欄位觸發。
4. **工程師內部線索應放 `/rd/tickets` 而非客人預覽信**：因為 `seen()` 規定客人預覽的 `text` 與寄出的信逐字一致（且 `TestTrace` 禁止 `trace`/`truth` 流向客人），不宜把 `chunk_ids`／`dropped_claims` 放進信裡；建議補在僅 L3+ `rd`/`admin` 可看的 `/rd/tickets`（該頁目前也還沒顯示 `case_details` 四欄）。

---

## 四、測試數字（修改前後）與既有斷言盤點

執行指令（`C:\data\tmp\dx\sys1\neon12a`，`PYTHONUTF8=1 DEXRAG_MVP=3`）：
`C:\data\Dexmart\rag\.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider deploy/tests/test_human_mail.py deploy/tests/test_service_repairs.py`

| 階段 | 結果 | 備註 |
|---|---|---|
| 修改前基準（`28f2aa1`） | **73 passed, 3 skipped, 54 subtests passed**（84.67s） | 3 skipped：2 項 POSIX 檔權限 + 1 項 `openssl`（Windows 環境） |
| TDD 修改前（僅跑 `-k "test_a2 or test_a3 or test_a4"`） | **3 failed**（含 10 subtests failed） | A2 主旨仍為「請幫我轉真人」、A3 10 例失敗、A4 仍含 `\| --- \|` |
| 修改後全跑（兩測試檔） | **76 passed, 3 skipped, 70 subtests passed, 0 failed**（80.77s） | 新增 3 測試、16 subtests，無任何新失敗 |
| `deploy/app.py:render_text` 獨立冒煙檢查 | **通過**（`APP_RENDER_TEXT_OK`） | 驗證共用 `mail.table_blocks()` 後輸出與 `test_app.py:360` 預期完全一致 |

- **被修改或刪除的既有測試斷言**：**0 處**（所有既有測試原封不動全數通過）。

---

## 五、需於 Linux 主機補跑的既有測試清單（因 Windows 無 `AF_UNIX`）

建議指令：
```bash
PYTHONUTF8=1 DEXRAG_MVP=3 pytest -v deploy/tests/test_tickets.py deploy/tests/test_app.py deploy/tests/test_human_mail.py deploy/tests/test_service_repairs.py
```

會經過本次改動程式的既有 Linux 測試函式：

1. **`deploy/tests/test_tickets.py`**
   - `TestOffer::test_ticket_offer_per_outcome_and_absent_on_errors`（經 `Tickets.add`）
   - `TestTickets::test_ask_abstain_ticket_answer_asker_sees_it`（經 `Tickets.add`、`Tickets.load`）
   - `TestTickets::test_h1_the_engineer_sees_the_reply_with_its_pages_and_table_escaped`（經 `app.render_text` → `mail.table_blocks`，以及 `Tickets.load`）
   - `TestTickets::test_h1_a_ticket_without_a_recorded_reply_is_still_listed`（經 `Tickets.add`、`/rd/tickets`）
   - `TestTickets::test_one_ticket_per_request_under_concurrency`（經 `Tickets.add`）
   - `TestTickets::test_access_rules`（經 `Tickets.add`）
   - `TestTickets::test_day_closure_503`（經 `tickets.create`）
   - `TestTickets::test_redaction_and_every_reader_after_it`（經 `Tickets.load` 讀取遮蔽後紀錄，驗證 `logstore.REDACTED` 保護）
   - `TestFeedbackAndContract::test_ct9_record_fields_joined_by_request_id`（經 `Tickets.add`）
2. **`deploy/tests/test_app.py`**
   - `TestApp::test_8_headers_and_rendering_safety`（第 360 行直接驗證 `A.render_text` 表格轉 HTML 與 XSS 跳脫）
3. **`deploy/tests/test_human_mail.py`**（Linux 專屬 skipped 項目）
   - `TestConfig::test_the_secret_is_for_its_owner_only`
   - `TestConfig::test_the_files_are_shared_with_the_group_only`
   - `TestConfig::test_starttls_and_a_password`

---

## 六、還有什麼沒驗

1. Windows 無法執行需要 `socket.AF_UNIX` 的 `deploy/tests/test_tickets.py` 與 `deploy/tests/test_app.py` 整檔，以及 `test_human_mail.py` 中 3 個 Linux/openssl 測試（見第五節清單）。
2. 未於真實郵件用戶端（Outlook / Gmail）與真實 SMTP 伺服器實寄開啟 `after.html` 檢視版面；僅在單元測試與樣本檔驗證純文字、HTML 與 MIME 編碼。
3. 未連線真實 AWS／GPU 主機／真實模型。
