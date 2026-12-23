Brief format: /data/Dexmart/rag/docs/CODEX_BRIEF.md
先讀 C:/data/Dexmart/rag/docs/briefs/2026-12-23/common-win.md（CONSTRAINTS 的一部分），再讀 C:/data/Dexmart/rag/docs/briefs/2026-12-22/7-human-desk.md 的「修訂 1、2、3」（規格；前面的工作台、對話內來回、核可答案全部不做）與本工作樹 docs/briefs/2026-12-22/human-result.md（讀程式得到的事實）。

# GOAL
AI 答不出或客人要找真人時，客人補完資料、看過預覽、按送出，系統把整理好的案件寄到公司信箱；人員按「回覆」就直接回到客人的信箱。狀態只說實話。

# FILES
工作樹 C:/data/tmp/dx/sys1/human，分支 sys-human（已併入目前 master）。現有轉人工在 deploy/tickets.py、deploy/app.py（ticket_offer）、demo/static/index.html 的 ticketBox、desk.py 的文案。主要改這些；新增 deploy/mail.py（組信＋寄信行程）、eval/sys1/fake_smtp.py、eval/sys1/human_demo.py、deploy/tests/test_human_mail.py、一個 systemd 服務檔。需要時加欄位：deploy/config.py、deploy/logstore.py（只加 REDACTABLE）、deploy/redact.py、deploy/release.py（出貨清單）、deploy/install/install.sh、eval/sys1/demo_host.py。
只讀：retrieve.py、mvp4.py、flow.py、hr.py、asked.py、demo/server.py、提示詞。

PM 決定：
1. 開關 `DEXRAG_HUMAN_MAIL`，預設關，放在現有開關所在的設定位置。關閉時頁面、API、紀錄與現在逐位元組相同。
2. 沿用現有 `ticket_created` 事件與「一題一案」規則，不加第二個資料庫。開關開啟時多帶 `contact_name`、`contact_email`、`case_details`（三者都可遮蔽），以及寄送結果事件 `ticket_mailed`（state：sent／failed，attempts，ts）。`/api/tickets/preview` 用和正式寄出同一個組信函式，不寫紀錄。
3. 待寄資料夾 `state/outbox/`：網站行程在寫入 `ticket_created` 後，以暫存檔＋改名放一個 `<request_id>.json`。寄信行程（`python -m deploy.mail --config …`，單一行程、單一迴圈、不開執行緒）逐封寄；成功或放棄時把結果以改名寫到 `outbox/results/`，再刪待寄檔。網站行程是紀錄唯一寫入者：在啟動時，以及有人查案件狀態時，於現有 store 鎖內把結果收進紀錄並刪除結果檔。啟動時，紀錄裡有案件但沒有結果也沒有待寄檔的，補放待寄檔。不加新執行緒、鎖或佇列。
4. 重試：暫時性錯誤（連線失敗、逾時、SMTP 4xx）間隔 1、5、15 分，共最多 4 次；5xx 立即失敗。每案固定一個 Message-ID；寄出後、寫結果前當掉會重寄同一 Message-ID，這是已知且接受的情況，寫進文件。
5. 設定檔 `mail` 區塊：host、port、security（starttls／ssl／none，none 只准連 127.0.0.1）、sender、username、secret_file、to（engineering、sales）、allow（收件人允許清單）、per_user_daily（預設 10）。to 不在 allow 內，或 secret_file 權限不是只有擁有者可讀（Linux），寄信行程拒絕啟動。寄信前再檢查一次收件人。程式裡不寫死任何信箱。帳密、客人 Email 不進 log 輸出。
6. 寄信方式：SMTP（smtplib、email.message.EmailMessage）。正式建議 smtp.gmail.com:587 STARTTLS＋應用程式密碼；替代是 Workspace relay smtp-relay.gmail.com:587（管理員設定）。官方來源：https://support.google.com/accounts/answer/185833 、https://knowledge.workspace.google.com/admin/gmail/send-email-from-a-printer-scanner-or-app 、https://knowledge.workspace.google.com/admin/gmail/advanced/route-outgoing-smtp-relay-messages-through-google 。
7. 畫面文字：狀態只有「待寄出」「已寄出」「寄送失敗，請稍後再試」。不寫對方已收到、不承諾回覆時間。按鈕「寄給真人處理」。預覽上方說明「以下內容會寄給公司人員」。資料欄位：型號、警報碼或燈號、現象、接線或供電（對話裡已有的用現有的型號辨識與警報碼規則帶入，不呼叫模型；都可略過）、姓名、Email（必填、格式檢查）。
8. 信件：主旨 `[案件 <編號>][技術|業務][型號][緊急] 問題前 40 字`；`Reply-To` 是客人 Email；純文字版與 HTML 版內容相同：客人補的資料、同一對話的全部問答、AI 引用的手冊名與頁碼。使用者輸入進標頭前去掉所有控制字元與換行；HTML 全部跳脫。

# ACCEPTANCE（先寫會失敗的測試，全放 deploy/tests/test_human_mail.py，用假引擎與本機假 SMTP，不需 AF_UNIX）
1. 完整流程：問 → 答不出 → 補資料 → 預覽 → 送出 → 假伺服器剛好收到一封（主旨、收件人、Reply-To、問答、手冊頁碼都對，與預覽相同）→ 查狀態為已寄出。
2. 拒收 5xx → 寄送失敗，不重試；逾時與 4xx → 重試後成功，只收到一封；寄信行程重啟後續寄；網站在寫紀錄後、放檔前當掉 → 重啟後補寄。
3. 連按兩次只有一案一封；超過每日上限被拒並有清楚訊息；收件人不在允許清單 → 一封都不寄。
4. 姓名、Email、問題含 `\r\nBcc: x@y` 不產生新標頭；含 `<script>` 在頁面與信件 HTML 都跳脫。
5. 別的帳號看不到案件、不能預覽別人的題；CSRF 照現有做法；遮蔽一筆題目後，紀錄、待寄檔與結果檔都不留姓名、Email、內容。
6. 開關關閉：現有 test_tickets、test_conversations、test_desk_service、test_app、test_redact（若有）、test_release（若有）與改前比沒有新增失敗；頁面回應相同。
7. `human_demo.py`：一個指令在 127.0.0.1 起網站（存檔的真實回覆，畫面標「展示模式：錄製的 AI 回覆」）、寄信行程、假 SMTP 與一個「這封信會長這樣」頁面；測試帳密執行時產生、寫在 git 以外；Ctrl-C 全部結束。回覆來源：C:/data/Dexmart/rag/gpu_job/sys1/demo/records-20261221-175606/var/lib/dexmart-rag/logs/req-2026-12-21.jsonl 的 `view`（可參考 eval/sys1/fallback.py）。Windows 可執行。截圖由 PM 做。
8. 真主機：`demo_up.sh --set DEXRAG_DESK=1 --set DEXRAG_HUMAN_MAIL=1` 時，demo_host 一併在主機起寄信行程與假 SMTP（只聽 127.0.0.1），並能從頁面看到「這封信會長這樣」。防火牆：寄信行程用獨立系統帳號 `dexrag-mail`；展示時只准它連 127.0.0.1。以現有假主機測試的方式驗證指令內容。

# CONSTRAINTS
common-win.md 全部。不得連任何外部郵件伺服器，不寄真的信；測試收件人用 example.com。不寫電話、服務時間、回覆時限。畫面不放測試紀錄或開發說明。沿用現有頁面風格與元件。做不完時照 1→8 的順序，做完的要完整，並明寫沒做的。

# DELIVER
改動留在工作樹不 commit。寫 docs/briefs/2026-12-23/human-mail-result.md（工作樹內）：事件欄位、設定範例、上線時 IT 要做的步驟、每條驗收的指令與結果、未驗證項。最後回覆繁中 200 字內。
