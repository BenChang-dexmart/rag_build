# 方向 5 報告：客人看到的畫面（neon-task20 / A8–A12）

- 工作副本：`C:\data\tmp\dx\sys1\neon12c`（分支 `sys-neon12c`，起點 `master`）
- 報告路徑：`C:\data\tmp\dx\neon-base\n20\d5-report.md`
- 品牌與畫面守則：維持 `#00B4A0`、黑、白；未新增任何說明文字、測試紀錄、除錯提示或第三方套件；所有修改檔案維持 LF 換行。

---

## 一、五項問題確認與修改明細

五項（A11、A8、A9、A10、A12）在修改前皆於 `sys-neon12c` 程式中確認仍然存在，逐項修復如下：

### 1. A11（最高優先）：事故的安全句沒有紅框
- **確認仍在**：`desk.py` 的 `front_reply("danger", ...)` 只把 `SAFETY[lg]` 放進 `sections["answer"]`，沒有帶 `warning` 欄位；而 `demo/static/index.html` 的 `appendWarning()` 只在 `data.warning` 有值時才畫出 `.note.danger`（`role="alert"`）紅框。
- **改動**：
  - `desk.py:528-531`：`front_reply()` 在 `kind == "danger"` 時加入 `"warning": SAFETY[lg]`，安全句文字一字未改；`text`／`reply` 維持只出現一次安全句（不重複前綴），`sections["answer"]` 維持原狀以相容既有 `page_browser.js`（`an_accident_that_is_none` 會讀取 `reply.sections.answer[0].text`）與 `test_no_accident.py`。
  - `demo/static/index.html:737-740`：`renderDesk()` 當 `data.warning` 存在且 `s.answer` 僅有一筆且文字與 `data.warning` 完全相同、無引用時，略過重複繪製黑字 `.line`，使畫面上方呈現單一醒目紅框（`.note.danger`），下方接續聯絡資訊與「下一步／不是事故，請查手冊」按鈕，不重複顯示兩次同一句安全句。
- **新增自動測試**：
  - `test_desk.py:911-920`：`test_accident_front_reply_carries_the_safety_warning_unchanged`（測中英文 `front_reply("danger", q)` 必帶 `warning == desk.SAFETY[lg]`、文字不重複，且非事故類型不帶 `warning`）。
  - `deploy/tests/test_page.py:114-129`：靜態驗證 `renderDesk` 去重邏輯存在於原頁與 `tickets.mail_page()` 注入後頁面。

### 2. A8：150% 縮放時「95」與「Arms」被拆成兩行
- **確認仍在**：`demo/static/index.html` 原第 620 行 `say()` 寫死單位清單 `(?:VDC|VAC|A|V|W|rpm|bps|Mbps|kbps|Kbps)`，不含 `Arms` 與符號單位。
- **改動**：
  - `demo/static/index.html:619-624`：改為通用常數 `const NUM_UNIT = /((?<![A-Za-z0-9])\d+(?:[.,]\d+)* ?[A-Za-z%°Ωμµ][A-Za-z0-9%°Ωμµ/·²³]*)/;`，涵蓋「數字（含小數／千分位）＋最多 1 個空白＋以英文字母、`%`、`°`、`Ω`、`μ`/`µ` 開頭的單位」。
  - 保留既有全部單位並修正 `95 Arms`、`24V`、`50 %`、`85 °C`、`10 kΩ`、`100 μs`/`µs`、`20 N·m` 等；同時透過 `(?<![A-Za-z0-9])` 避免拆到 `OMS2C`、`DEV4` 內的數字，亦不誤匹配 2 個以上空白（`95  Arms`）、參數碼（`04-01`）、條列編號（`1. 額定電壓`）或中文量詞（`閃 3 次`）。
- **新增自動測試**：
  - `deploy/tests/test_page.py:86-112`：`TestPageStaticFixes.test_a8_number_unit_non_breaking_rule` 直接從 `demo/static/index.html` 擷取 `const NUM_UNIT = /.../;` 以 Python `re.split` 實測所有正反例（不需 Node 即可於 Windows 執行，確保與前端正規式一致）。

### 3. A9：重新整理或打開舊對話後，問題標題被上緣切掉
- **確認仍在**：`demo/static/index.html` 原第 1602 行 `openConversation()` 結束重播後直接呼叫 `messages.lastElementChild.scrollIntoView({ behavior: "instant", block: "start" })`，捲到最後一則 `.message.assistant`（回覆）的開頭，而非其對應的 `.message.user`（問題）。
- **改動**：
  - `demo/static/index.html:399-406`：`scrollNewest(node, block, behavior)` 支援指定 `behavior`（預設 `"smooth"`），並加上 `!scroller.clientHeight` 防呆。
  - `demo/static/index.html:1607`：`openConversation()` 改呼叫 `scrollNewest(messages.lastElementChild, "start", "instant")`，捲動至最後一則回覆所屬問題（`previousElementSibling` `.message.user`）的開頭，與即時回覆行為一致。

### 4. A10：信寄出後按「有幫助」，案件編號與「已寄出」從畫面消失
- **確認仍在**：`demo/static/index.html` 原第 1047 行 `trialActions()` 只有一個 `<span class="trial-msg">`（`msg`），回饋 `rate()` 與工單／寄信 `ticketBox()`／`mailState()` 寫入同一個 `msg.textContent`，互相覆蓋。
- **改動**：
  - `demo/static/index.html:162-164`：`.trial-msg` 設為 `inline-flex; flex-wrap: wrap; gap: .3rem .8rem`，並隱藏空的子 `span`（`.trial-msg > span:empty { display: none; }`）。
  - `demo/static/index.html:1049-1055, 1074`：在 `.trial-msg`（`role="status"`）內拆分兩個獨立元素：`<span class="trial-ticket">`（`msg`，專供案件編號／已寄出／工單狀態）與 `<span class="trial-rate">`（`rateMsg`，專供「已收到回饋，謝謝。」）。`rate()` 只寫入 `rateMsg.textContent`，絕不覆蓋 `msg`。
  - **相容性**：因外層仍為 `.trial-msg` 且工單狀態變數仍名為 `msg`，`demo/static/human_mail.js`、`deploy/tickets.py`（`PAGE_EDITS`）與 `deploy/tests/page_browser.js`（`.trial-msg` 文字與焦點檢查）皆完全相容、無需更動 `deploy/tickets.py` 或 `human_mail.js`。

### 5. A12：手機上打到第 400 字，輸入框突然變窄、文字重排
- **確認仍在**：`demo/static/index.html` 原第 259 行 `<span class="hint" id="char-count"></span>` 位於 `<form class="composer">` 內與 `<textarea>` 同一 flex 列，第 400 字出現時擠壓 `textarea` 寬度。
- **改動**：
  - `demo/static/index.html:258-262`：將 `<span class="hint" id="char-count"></span>` 移至 `</form>` 正下方，保留原 `id="char-count"` 與 `400 / 500` 行為。
  - `demo/static/index.html:177-178`：`.hint` 改為 `display: block; margin-top: .2rem; text-align: right;`；未達 400 字時仍為 `display: none`，出現時位於輸入框下方靠右對齊，不佔輸入框列寬、不遮擋輸入文字。

---

## 二、修改檔案總覽

| 檔案 | 變動摘要 |
|---|---|
| `desk.py` | `front_reply("danger", ...)` 加入 `"warning": SAFETY[lg]`（A11） |
| `demo/static/index.html` | A8（`NUM_UNIT`）、A9（`scrollNewest`）、A10（`.trial-ticket`／`.trial-rate`）、A11（`renderDesk` 不重複印安全句）、A12（`#char-count` 移至輸入框下方） |
| `test_desk.py` | 新增 A11 自動測試 `test_accident_front_reply_carries_the_safety_warning_unchanged` |
| `test_door.py` | 更新既有斷言（見第四節） |
| `deploy/tests/test_page.py` | 新增 `TestPageStaticFixes`（A8 正規式測試 + A9–A12 結構與 `mail_page` 注入測試） |

---

## 三、測試結果（修改前後）

環境：`PYTHONUTF8=1 DEXRAG_MVP=3 C:\data\Dexmart\rag\.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider ...`（Windows 筆電，無 Node／Chrome／playwright-core）

| 測試檔 | 修改前（Baseline） | 修改後（After） | 備註 |
|---|---|---|---|
| `test_desk.py` | 48 passed | **49 passed** | +1（A11） |
| `deploy/tests/test_page.py` | 1 passed, 15 skipped | **3 passed, 15 skipped** | +2（A8、A9–A12）；15 個瀏覽器測試因缺 node/Chrome/playwright 跳過 |
| `deploy/tests/test_page_lang.py` | 9 passed | **9 passed** | 驗證中英文切換與 `mail_page` 注入 |
| `test_door.py` + `test_no_accident.py` | 120 passed | **120 passed** | 含更新後的 `test_door.py:63` |
| `deploy/tests/test_human_mail.py` + `deploy/tests/test_service_repairs.py` | 73 passed, 3 skipped | **73 passed, 3 skipped** | 3 skipped 為 POSIX 檔案權限與 openssl（Windows 環境） |
| **合計（以上 7 檔）** | **251 passed, 18 skipped** | **254 passed, 18 skipped（0 failed）** | 無新增失敗 |

> 註：另試跑 `demo/test_demo.py`，因工作副本不含 gitignored 的 `gpu_job/mvp4_requests_run12.jsonl`，`TestDemo` setUp 出現 15 errors（與本次畫面改動無關，且依規定禁止讀取 `C:\data\Dexmart\rag\gpu_job`）。

---

## 四、被修改的既有測試斷言

| 檔案與行號 | 原斷言 | 修改後斷言 | 原因 |
|---|---|---|---|
| `test_door.py:63` (`is_the_accident_reply`) | `assert body["options"] == [desk.NO_ACCIDENT[desk.lang(q)]] and body["state"]["pending"] == q and "warning" not in body` | `assert body["options"] == [desk.NO_ACCIDENT[desk.lang(q)]] and body["state"]["pending"] == q and body["warning"] == desk.SAFETY[desk.lang(q)]` | 行為依 A11 規格刻意改變：`front_reply("danger", q)` 現改為攜帶 `warning: desk.SAFETY[lg]` 以觸發畫面紅框，原斷言釘住的是 A11 修復前的舊行為。 |

---

## 五、本機預覽方式與尚未驗證項目（老實回報）

### 尚未驗證項目
1. **未在真實瀏覽器開啟畫面、未截圖**：本筆電未安裝 `node`（`Get-Command node` 為空），也未裝齊 Chrome + `playwright-core`，因此：
   - `deploy/tests/test_page.py` 的 15 個 `Browser` 測試全部 skipped（未執行）。
   - 未產生 A8（150% 縮放）、A12（390px 手機寬度）及 A9／A10／A11 的瀏覽器修改前後截圖。
2. **`deploy/tests/test_desk_service.py`、`test_tickets.py` 等依賴 Unix socket (`AF_UNIX`) 的測試**：Windows 無 `AF_UNIX`，需於 Linux 主機執行。

### 給 PM 的本機／主機視覺與瀏覽器驗證指令
1. **Linux 主機跑完完整瀏覽器測試**（需 node、Chrome、playwright-core）：
   ```bash
   PYTHONUTF8=1 DEXRAG_MVP=3 pytest -q deploy/tests/test_page.py deploy/tests/test_desk_service.py deploy/tests/test_tickets.py
   ```
   （可加 `DEXRAG_PAGE_SHOTS=/tmp/n12c-shots` 自動輸出桌機與手機寬度截圖。）
2. **本機以假引擎預覽畫面（不需 GPU／模型）**：
   在 `C:\data\tmp\dx\sys1\neon12c` 啟動 `deploy.tests.test_desk_service.DeskEngine` + `deploy.app`（`uvicorn`）：
   ```powershell
   $env:PYTHONUTF8="1"; $env:DEXRAG_MVP="3"
   C:\data\Dexmart\rag\.venv\Scripts\python.exe -c "
   import http.server, json, threading, uvicorn
   from deploy.tests import helpers as H
   from deploy.tests.test_desk_service import ON, DeskEngine
   from deploy.tests.test_t48 import fake_resolve
   class Llm(http.server.BaseHTTPRequestHandler):
       def do_GET(self): self.send_response(200); self.end_headers(); self.wfile.write(json.dumps({'data':[{'id':DeskEngine.llm_model}]}).encode())
       def log_message(self, *a): pass
   llm = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Llm)
   threading.Thread(target=llm.serve_forever, daemon=True).start()
   svc = H.T48Service(DeskEngine(f'http://127.0.0.1:{llm.server_address[1]}'), resolve=fake_resolve, t48=ON)
   print('Login u0 /', svc.pw['u0'], 'at http://127.0.0.1:8899/login')
   uvicorn.run(svc.app, host='127.0.0.1', port=8899)
   "
   ```
   開啟 `http://127.0.0.1:8899/login` 登入後，可依序手測：
   - **A11**：輸入「同事剛剛觸電了」→ 確認安全句以紅框（`.note.danger`）顯示且不重複出現黑字。
   - **A8**：150% 縮放檢視含 `95 Arms` 的回覆 → 確認 `95` 與 `Arms` 不拆行。
   - **A9**：多輪對話後重新整理或切換舊對話 → 確認捲至最後一則回覆對應的問題標題開頭，標題不被上緣切掉。
   - **A10**：建立工單／寄出案件後點「有幫助」→ 確認案件編號／已寄出狀態保留，旁邊另顯示「已收到回饋，謝謝。」。
   - **A12**：DevTools 切 390px 手機寬度，輸入超過 400 字 → 確認 `400 / 500` 出現在輸入框下方靠右，輸入框寬度不變、文字不重排。

---

## 六、畫面盤點補充（供 `ideas.md` 參考，未動程式）
1. **超過 500 字時字數提示變色**：目前 `#char-count` 超過 500 字仍為 `--muted` 灰色，客人要送出收到 413 才知道超長；若後續要改善，可在 `length > 500` 時套用 `--err` 紅色，無需新增任何說明文字。
2. **A11 在 `page_browser.js` 的紅框斷言**：待有瀏覽器環境時，建議在 `deploy/tests/page_browser.js` 的 `an_accident_that_is_none` 補上檢查 `.note.danger` 存在且 `.line` 不重複印安全句，並在 `mail_form` 補上「寄出後點有幫助仍保留案件編號與已寄出」的回歸斷言。
