# 方向 6：系統深度檢視、未做項目與坦白建議（Ideas & Candid Review）

本文件彙整五條線（`neon14`、`neon15`、`neon12a`、`neon12b`、`neon12c`）與獨立驗收過程中，在程式碼裡第一手看到的「還不能放著給客人無人值守用」的實質風險、刻意沒做的取捨、以及我們認為**先前方向可能走偏或不是最佳解**的地方。

---

## 一、我們認為 PM 先前方向可能走偏或次佳的 5 件事（直白說）

### 1. 開關爆炸（74 → 83 個 `DEXRAG_*`）本身已成為系統最大的隱藏風險
- **事實**：N5 盤點時系統已有 74 個開關、51 條規則、9 處重複判斷；為了遵守「改答案必須預設關閉」，本次又加上 9 個新開關，總數來到 **83 個**。
- **為什麼這會傷產品**：
  - 沒人測過 $2^{83}$ 種組合。最具體的交互地雷現在已經看得到：如果同時開啟 `DEXRAG_TURN_THINK=1`（最長耗時 45s）與 `DEXRAG_LOOKAGAIN=think`（需要剩餘 deadline ≥ `THINK_NEED_S + AFTER_S = 100s` 才啟動），一旦某題先在 `turn` 花了 35–45 秒思考重試、又花第一輪作答 15 秒，進到 `look_again` 時剩下時間就會被卡在 100 秒門檻外而被迫記 `no time left` 跳過——兩個為了救命而開的功能會互相餓死。
  - 新開發者與審查者每次改 `call_llm` 或 `turn` 都得追蹤好幾條死路徑與開關組合（本輪驗收就在 `neon15` 抓到因分支起點不同而差點漏掉 `TruncatedReply` 截斷護欄）。
- **建議**：下一次開機量完後，**立刻安排一張「純減法整理單」**——把已淘汰的實驗開關（如實測未達標的 `DEXRAG_SAYCOND`、`DEXRAG_OWNWORDS`、`DEXRAG_BACKCHECK`、`DEXRAG_NOWABOUT`）與被遮蔽的死程式碼刪掉，把確定勝出的做法升格為唯一路徑。開關應該是「實驗期保護傘」，不該變成「永久地層」。

### 2. 「4 次理解／控制 LLM 呼叫（`door` + `wish` + `turn` + `flow`）」的結構債不該靠打補丁解決
- **事實**：目前一則訊息從進來到出去，理解與決策分散在 web 端（`door.py`、`wish`）與 worker 端（`turn.py`、`flow.py`）四個地方。本次 2c 只安全跳過了「已驗證答出後」的 `flow.control()`（每題省 ~0.88s），但前段 `door` + `wish` + `turn` 仍各自獨立讀同一段對話。
- **為什麼方向上該收斂**：這正是操作員所說的「理解應該只有一個負責的地方」。只要 web 端 `door` 和 worker 端 `turn` 還是兩個獨立提示詞，就永遠會出現「`door` 覺得不是事故／不是要找人，交給 `turn` 後卻又被黏回舊題」的縫隙。
- **建議**：待 `DEXRAG_TURN_V2` 與 `DEXRAG_TURN_THINK` 主機驗證站穩後，下一大步應把 `door` 的意圖判斷（事故／找真人／詢價／技術問答）收斂為 `turn` 輸出的第一個欄位，web 端規則只留確定性的**緊急事故硬護欄（關鍵字直攔）**、型號與數字驗證。

### 3. 從 28 推往 47，單靠改 prompt 與調 `max_tokens`/`temperature` 可能有天花板
- **事實（N9 資料）**：55 題有答案中，`off` 答對 10，`think(low, 1500)` 答對 27–29，剩餘未救回裡有 15–16 題是撞 1,500 token 截斷、12 題是 `temp=1.0` 種子分歧——這兩塊是本輪 `n20_batch1_core.json` 與 `n20_batch2_push47.json` 主攻的目標（預期可推到 35–42）。
- **但接近 47 時的真正瓶頸**：剩下那 5–10 題往往是長表／跨多段落比對，讓 27B 單次自由思考很容易在 `<think>` 裡反覆複誦長表格列而耗盡預算或失焦。單純把 `max_tokens` 拉到 2500–3500 會直接傷害 4 人併發的 KV cache 與尾端延遲。
- **建議**：若 `batch1` + `batch2` 實測停在 36–41 而仍想往 47 推進，下一個方向應是「**結構化兩段讀法**」（先讓模型極短輸出「候選段落編號＋原文關鍵行」，再只把那 1–2 段丟進最終 JSON 生成），而不是繼續把 `think` prompt 越寫越長或把 `max_tokens` 越調越大。

### 4. 「條件要講出來」走確定性後處理（`DEXRAG_SHOWCOND`）優於再調 LLM 提示詞（`DEXRAG_SAYCOND`）
- **事實**：第 13 場實測已顯示 `DEXRAG_SAYCOND` 因改動寫答案提示詞，造成乙包 150 題內 2 題由有答變拒答而淘汰，且天生無法涵蓋「條件印在引文隔壁行」的情況（如 `codex-danger.md` 的 `cond|c8-34`）。
- **結論**：Track 1B 的 `DEXRAG_SHOWCOND=1` 以零幻覺、零額外 LLM、零拒答退化的方式補齊數值後條件、跨語條件與相鄰前置／NOTE 列。建議 PM 驗證 `DEXRAG_SHOWCOND=1` 若雜訊率可接受，直接放棄重調 `SAYCOND` 提示詞。

### 5. 開發環境與目標執行環境的結構性斷層拖慢每次交付
- **事實**：筆電為 Windows，沒有 `socket.AF_UNIX`、`grp`/`pwd`、`openssl`、`node`/Chrome/`playwright-core`，導致每次改動 `deploy/`（12 支測試檔跑不動）與 `demo/static/index.html`（15 個瀏覽器測試全 skip）都只能靜態驗或等開昂貴的 GPU 主機。
- **建議**：不用 GPU——只要有一台極便宜的 CPU Linux VM 或在開發機開一個精簡 Linux 容器（裝 Python + `node` + headless Chromium + `playwright-core`），就能把 100% 的 `deploy/tests/` 與前端截圖自動化前置到每次 PR 合併前，大幅降低開 GPU 主機踩雷的次數。

---

## 二、目前仍會阻擋「放著給客人無人值守用」的具體缺口

這些是 5 條線讀完程式碼後找到、但本次未擅動（避免超範圍或需操作員／PM 拍板）的真實缺口：

| 領域 | 具體現況（檔案位置） | 無人值守會怎麼壞 | 建議修法 |
|---|---|---|---|
| **部署更新（高）** | `deploy/install/install.sh` step 10 對 `t48` 只做 `systemctl enable --now`／`start`，不像 `mail.service` 會 `restart` | 重跑 `install.sh` 更新程式碼或 `.service` 檔後，**舊的 `web`/`worker`/`vllm` 行程會繼續跑舊程式**，操作員以為更新了其實沒生效 | `install.sh` 更新程式碼或 unit 變更時自動 `daemon-reload` + `restart`（或印出顯眼未重啟警示） |
| **全新主機安裝（高）** | `install.sh` 未在開頭預檢 `rsync`、`nft`、`openssl`、`python3` | 跑到 step 3/7/8 才失敗，留下半套系統與半套 systemd 狀態 | 在 root 檢查後先一次做完必備工具預檢，缺任何一項立刻退出 |
| **維運監控（高）** | `deploy/install/dexrag-ctl status` 未支援 `t48` 後端；`deploy/ops.py daily` 未查磁碟空間與 TLS 憑證到期日 | (1) `dexrag-ctl status` 會對 `t48` 呼叫 search 專用的 `start-gate` 誤報；(2) 自簽 TLS（825 天）到期或日誌塞滿磁碟前無人告警，直到整站掛掉 | 讓 `dexrag-ctl status` 認得 `t48`（列出 `web`/`worker`/`vllm`/`mail` + 探測 `/readyz`）；`ops.py daily` 增磁碟 > 85% 與憑證剩餘 < 30 天預警 |
| **工程師收信（中）** | `deploy/mail.py`：當 `hr_handoff` 附表回覆時 `【AI 引用的手冊】` 印成「沒有引用」；信件內文無台灣時間戳記；多輪對話未標記從哪一輪按下轉寄 | 工程師看到上方寫「沒有引用」、下方卻貼了一整張手冊表會困惑；轉寄信件時也看不到提問發生時間 | 需 PM 決定是否調整信件格式（會動到既有契約）：附表時標註來源頁碼、於 `【案件】` 補台灣時間戳記 |
| **工程師後台（中）** | `/rd/tickets` 目前未顯示 `case_details` 四欄，也無 `chunk_ids`/`dropped_claims` 除錯線索 | 工程師收到複雜案件要回頭追查 AI 為何答不出或哪句被刪，得手動 ssh 撈 jsonl | 保持給客人預覽的信件乾淨，將內部除錯線索補在僅限 `rd`/`admin` 的 `/rd/tickets` |
| **手機體驗（低）** | `demo/static/index.html` `#char-count` 超過 500 字時仍為灰色 `--muted` | 客人打到 520 字沒察覺，按下送出收到 413 才知道超長 | 超過 500 字時將 `#char-count` 切換為既有 `--err` 紅色（零新增文字） |
| **舊版後端（低）** | `deploy/app.py` `handle_ask`（舊 `search` 後端）遇 `WorkerUnavailable` 回 500 而非 503（現行 `t48` `handle_t48` 已正確回 503） | 若未來切回 `search` 後端，worker 重啟期間會印 500 錯誤 | 若不再維護 `search` 後端則直接註記淘汰，否則比照 `handle_t48` 回 503 |

---

## 三、想到但刻意沒做的項目（附原因）

1. **未直接合併 `door`/`wish`/`turn` 或刪除 N5 舊開關**：既有 500+ 個回歸測試分別釘住舊開關關閉時的行為，未經 PM 確認與主機量測前直接刪舊路徑風險過高。
2. **未動手冊語料／註記（例如已知 `corpus_v3/ai_rulings.json:497,508` 的 `c055` 英文誤譯）**：嚴格遵守本單「不修資料」底線。
3. **未在信件內文加入時間戳記或修改 `【AI 引用的手冊】` 標題文字**：嚴格遵守「無表格時信件逐位元組不變」與「客人預覽＝實際寄出」契約，先列於上方待 PM 拍板。
4. **未於 `deploy/tests/page_browser.js` 新增 A11/A10 瀏覽器端斷言**：本機無 Playwright 環境無法實跑驗證，避免盲寫壞測試；已於 `deploy/tests/test_page.py` 以靜態與正規式測試先釘住 A8–A12，待上 Linux 後可補進 `page_browser.js`。
5. **未把 `DEXRAG_LOOKAGAIN=think` 擴展到 `CASES_SCHEMA`／`fact_schema()`**：`CASES_SCHEMA` 有第三種 `status="cases"`，目前未經主機量測，維持 N11b 決議回 `why="form"` 最安全。

---

## 四、需要操作員／PM 拍板的 5 個決策

1. **開關收斂授權**：本次 GPU 主機量完後，是否授權開一張「純減法單」，將淘汰開關（`SAYCOND` 等）與舊死碼正式移除、並將勝出開關升格為預設？
2. **時間預算分配（`TURN_THINK` vs `LOOKAGAIN=think`）**：若兩者同時上線，是否接受放寬單題總 deadline（或將 `THINK_NEED_S` 依實測 p95 下調），避免 `turn` 思考後餓死 `look_again`？
3. **`install.sh` 原地升級行為**：重跑 `install.sh` 時，是否要自動 `systemctl restart` 更新過的 `web`/`worker`（短暫 5–15 秒回「系統啟動中」），還是維持手動重啟並於腳本尾端印提醒？
4. **工程師信件微調**：是否同意在下一版放寬「無表格逐位元組不變」，補上台灣時間戳記與 `hr_handoff` 附表來源頁碼？
5. **CPU Linux 測試環境**：是否同意為開發／驗收流程配一個無 GPU 的最小 Linux + Playwright 環境，讓 `deploy/tests/` 與前端截圖每次改碼都能 100% 實跑？
