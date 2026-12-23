# 寄給真人處理：實作結果（2026-12-23）

派工單：`2-human-mail.md`。分支 `sys-human`，開關 `DEXRAG_HUMAN_MAIL`（預設關，需同時開 `DEXRAG_DESK=1`）。
所有測試都在 Windows 筆電、本機假郵件伺服器上跑；沒有寄過真的信，沒有在 Linux 主機跑過。

## 怎麼運作

1. 客人按「寄給真人處理」→ 補資料（型號、警報碼由對話帶入）→ 預覽 → 送出。
2. 網站寫入 `ticket_created`，再把 `<request_id>.json` 放進 `state/outbox/`。
3. 寄信程式 `deploy/mail.py`（獨立行程、單一迴圈）寄出，把結果放進 `outbox/results/`。
4. 網站在啟動時、以及有人查案件狀態時，把結果收進紀錄檔，並補回遺失的待寄檔。

預覽與實際寄出的信都由 `mail.render()` 產生。送出時會比對預覽的內容標記，內容不同就要求重新預覽。

`demo/static/index.html` 沒有改。開關打開時，`deploy/tickets.py` 的 `PAGE_EDITS` 在啟動時替換固定的幾段，並換上 `demo/static/human_mail.js`；
任何一段找不到就拒絕啟動。之後若改到 `index.html` 的這幾段，要同步改 `PAGE_EDITS`。

## 紀錄欄位

| 事件 | 新增欄位 |
|---|---|
| `ticket_created` | `contact_name`、`contact_email`、`case_details`（`model`、`alarm`、`symptom`、`wiring`）；三欄都可遮蔽 |
| `ticket_mailed`（新） | `request_id`、`user`、`state`（`sent`／`failed`）、`attempts`、`ts` |

API：`GET /api/tickets/draft`、`POST /api/tickets/preview`（只在開關打開時存在）；`POST /api/tickets` 多收上述欄位與 `preview` 標記；
`GET /api/tickets` 與對話內容多一個 `mail`（`pending`／`sent`／`failed`）。

## 設定檔範例 `/etc/dexmart-rag/mail.json`

寄件帳號由 IT 決定，下面標 `UNKNOWN` 的要填；收件人依操作員目前的決定。

```json
{"mail": {
  "host": "smtp.gmail.com", "port": 587, "security": "starttls",
  "sender": "UNKNOWN", "username": "UNKNOWN", "secret_file": "/etc/dexmart-rag/mail.secret",
  "to": {"engineering": "ben.chang@dexmart.com.tw", "sales": "ben.chang@dexmart.com.tw"},
  "allow": ["ben.chang@dexmart.com.tw"],
  "per_user_daily": 10
}}
```

改用 Workspace SMTP relay 時：`host` 為 `smtp-relay.gmail.com`；若 relay 以主機 IP 驗證，拿掉 `username` 與 `secret_file`。

## 上線時 IT 要做的事

1. 決定寄件帳號，二選一：
   - 一般信箱加應用程式密碼（帳號要先開兩步驟驗證）：<https://support.google.com/accounts/answer/185833>、
     <https://knowledge.workspace.google.com/admin/gmail/send-email-from-a-printer-scanner-or-app>
   - Workspace SMTP relay：<https://knowledge.workspace.google.com/admin/gmail/advanced/route-outgoing-smtp-relay-messages-through-google>
2. 在主機建立 `/etc/dexmart-rag/mail.json`（上面的範例）與 `/etc/dexmart-rag/mail.secret`（只有密碼一行）。權限由安裝程式設定。
3. 確認主機能連到該 SMTP 主機的埠，而且主機用本機的 DNS 解析服務（例如 systemd-resolved）：寄信帳號只能連本機與該埠，不能直接連外部 DNS。
4. 版本設定的 `env` 加上 `DEXRAG_DESK=1`、`DEXRAG_HUMAN_MAIL=1`，執行 `deploy/install/install.sh`。它找到 `mail.json` 就會建立 `dexrag-mail` 帳號、
   `/var/lib/dexmart-rag-outbox`、防火牆規則與 `dexmart-rag-mail.service`；設定不合格就停下來。網站原本就在執行時，再執行 `systemctl restart dexmart-rag-web`。
5. 寄一件測試案件，在收件匣確認收到，按「回覆」確認收件人是客人的信箱。

## 已知並接受

- 郵件伺服器收下信、寄信程式還沒寫下結果就當掉：重啟後會再寄一次，兩封的 Message-ID 相同（PM 決定 4）。
- 「已寄出」只代表郵件伺服器收下，不代表收件人收到。之後的退信不會回到系統。
- 寄送失敗的案件可以由客人對同一題再送一次（否則「請稍後再試」做不到）；同一題仍只有一個案件編號，但會有第二筆 `ticket_created`。
- 每人每日上限以送出次數計算，失敗的也算。
- 預填的警報碼是依固定規則從文字抓的，可能抓到別的代號（例如型號旁的 `E3`）；客人可以改。

## 驗收

指令（工作樹內，`PYTHONUTF8=1 PYTHONDONTWRITEBYTECODE=1 DEXRAG_MVP=3`）：
`python -m pytest -p no:cacheprovider deploy/tests/test_human_mail.py`　→　**38 passed、2 skipped**（跳過的兩項是 Linux 檔案權限）。

| 項目 | 測試 | 結果 |
|---|---|---|
| 1 全流程 | `test_1_*`、`TestFlow` | 通過；寄信程式以獨立行程執行，假伺服器收到一封，內容等於預覽 |
| 2 失敗、重試、重啟 | `TestDelivery.test_2_*` | 通過；含寄信程式在每個寫檔點中斷、網站寫紀錄後中斷 |
| 3 重複、上限、收件人清單 | `test_3_*` | 通過 |
| 4 標頭注入、跳脫 | `test_4_*` | 通過 |
| 5 隔離、CSRF、遮蔽 | `test_5_*` | 通過（Windows 上以二進位開檔、略過 chmod 後執行遮蔽） |
| 6 開關關閉 | `test_6_as_before` 與既有測試 | 通過，與修改前逐項比對沒有新失敗（見下） |
| 7 `human_demo.py` | `test_7_*`，另以無頭 Chrome 實際操作一次 | 通過；登入→問→補資料→預覽→返回修改→連按兩次送出→待寄出→已寄出，只有一封，內容等於預覽，瀏覽器無錯誤；58 筆錄製回覆重播後的四段內容與錄製時相同；結束後暫存資料已刪除（以 Ctrl-Break 測，沒有手動按 Ctrl-C） |
| 8 真主機展示 | `test_8_*` | 命令內容通過；**沒有在真主機跑過** |

第 6 項的比對（修改前＝`e94f248`，同一台筆電）：

- `test_tickets`、`test_conversations`、`test_desk_service`、`test_logstore`：前後都是 61 passed、9 failed，失敗的項目相同。這一組用測試輔助程式（不在 git 內）以本機 TCP 代替 AF_UNIX 才能在 Windows 執行。
- `test_app`、`test_t48`、`test_prod1_job`、`test_s5_pack`、`test_demo`、`test_fallback`、`test_desk`：修改後 110 passed、54 failed；修改前 108 passed、56 failed。
  修改後沒有多出的失敗；修改前多的兩項出在沒有 `.git` 的比對副本。其餘失敗在修改前就有（Windows 沒有 AF_UNIX 與 POSIX 檔案行為），這些項目要在 Linux 再跑一次。
- `test_laptop_win`（`demo_up.sh` 的通道，假 aws／ssh）：19 passed。通道多轉送 8812，所以測試裡的假 ssh 改成能同時轉送多個埠。

派工單第 6 項列的 `test_redact`、`test_release` 兩個檔案不存在；遮蔽由 `test_5_*` 與 `test_logstore` 涵蓋。

## 展示

筆電（Git Bash，不需要主機）：

```bash
cd C:/data/tmp/dx/sys1/human && PYTHONUTF8=1 C:/data/Dexmart/rag/.venv/Scripts/python.exe eval/sys1/human_demo.py C:/data/Dexmart/rag/gpu_job/sys1/demo/records-20261221-175606
```

網站 `http://127.0.0.1:8814/`，信件頁 `http://127.0.0.1:8815/`；帳號與密碼的檔案位置印在畫面上。沒有錄製的題目會說明沒有錄製，仍可寄給真人。

GPU 主機：`demo_up.sh COMMIT --until HH:MM --set DEXRAG_DESK=1 --set DEXRAG_HUMAN_MAIL=1`，信件頁 `http://127.0.0.1:8812/`。
就緒前會先送一件檢查案件走完全程，再清空信件頁。這會覆寫主機上的 `/etc/dexmart-rag/mail.json`。

## 未驗證

- 真的郵件伺服器、Gmail 的登入與寄送、收件匣的顯示（STARTTLS 與登入只對本機假伺服器測過）。
- Linux 主機上的安裝：`dexrag-mail` 帳號、共用資料夾權限、nftables 規則是否被核心接受、systemd 沙箱。測試只檢查命令與規則的文字。
- `demo_up.sh` 的實際通道與主機展示。
- 與 `sys-acc` 分支合併後的結果。
