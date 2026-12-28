# neon-task20 一次開機主機驗證包（Host Kit）

本清單整合 5 個工作副本（`sys-neon14`、`sys-neon15`、`sys-neon12a`、`sys-neon12b`、`sys-neon12c`）於本機無法驗證的 Linux／瀏覽器／GPU 實機項目，供 PM **一次開機、一次量完**。所有會改變客人所見答案的新做法皆為**預設關閉開關**，淘汰線（證偽線）均於開機前寫死。

---

## 一、合併順序與衝突預警（上主機前必讀）

5 個分支各自獨立，建議合併順序與需留意的兩處交會點：

1. **先併純修錯分支**（不涉及開關或 LLM 呼叫）：
   - `sys-neon12a`（方向 3 信：`deploy/tickets.py`, `deploy/mail.py`, `deploy/app.py`）
   - `sys-neon12b`（方向 4 服務：`deploy/worker.py`, `deploy/auth.py`, `deploy/install/*`, `deploy/tests/*`）
   - `sys-neon12c`（方向 5 畫面：`desk.py`, `demo/static/index.html`, `test_desk.py`, `test_door.py`, `deploy/tests/test_page.py`）
   - 以上 3 支**零檔案重疊**，可直接依序合併。
2. **再併兩個預設關閉開關分支**：`sys-neon14`（起點 `sys-neon11`）＋ `sys-neon15`（起點 `sys-neon13`）。
   - **交會點 1（`look_again.py` 與 `demo/server.py` `call_llm`）**：兩支皆新增 `sampling: dict | None = None` 與 `look_again.TruncatedReply`。合併時請保留 `sys-neon15` 的兩參數簽名 `class TruncatedReply(Exception)`（`__init__(self, finish_reason: str | None, content: str = "")`），因預設 `content=""` 與 `sys-neon14` 完全相容，且 `turn._read()` 會把截斷原文寫入 `note["said"]` 方便查錯；`demo/server.py:call_llm` 則保留 `raise look_again.TruncatedReply(choice.get("finish_reason"), content or "")`。
   - **交會點 2（`deploy/config.py` `ENGINE_ENV_ABSENT`）**：合併後確認 9 個新開關全部在 `ENGINE_ENV_ABSENT` 內（Track 1 的 6 個：`DEXRAG_THINK_MAX_TOKENS`, `DEXRAG_THINK_TEMP`, `DEXRAG_THINK_EFFORT`, `DEXRAG_THINK_APPEND`, `DEXRAG_OFF_ALIGN`, `DEXRAG_SHOWCOND`；Track 2 的 3 個：`DEXRAG_TURN_V2`, `DEXRAG_TURN_THINK`, `DEXRAG_FLOW_SKIP_ANSWER`）。

---

## 二、Phase 1：Linux CPU 與瀏覽器測試（免 GPU，合併後立刻跑）

以下涵蓋本機 Windows 因缺少 `socket.AF_UNIX`、`grp`/`pwd`、`openssl` 及 `node`/Chrome/`playwright-core` 而未能執行的全部測試：

```bash
export PYTHONUTF8=1 DEXRAG_MVP=3

# 1. Shell 語法檢查（Track 4）
bash -n deploy/install/install.sh deploy/install/dexrag-ctl

# 2. 全部 Linux-only deploy 測試（涵蓋 Track 1–5 跨模組整合、P1–P5、A2–A4）
pytest -q -p no:cacheprovider \
  deploy/tests/test_ops_reliability.py \
  deploy/tests/test_os_users.py \
  deploy/tests/test_pins.py \
  deploy/tests/test_app.py \
  deploy/tests/test_t48.py \
  deploy/tests/test_concurrent.py \
  deploy/tests/test_tickets.py \
  deploy/tests/test_human_mail.py \
  deploy/tests/test_service_repairs.py \
  deploy/tests/test_desk_service.py \
  deploy/tests/test_ops.py \
  deploy/tests/test_logstore.py \
  deploy/tests/test_s5_pack.py \
  deploy/tests/test_trial_ops.py \
  deploy/tests/test_answer.py \
  deploy/tests/test_conversations.py \
  deploy/tests/test_e2e.py \
  deploy/tests/test_tiers.py

# 3. 瀏覽器端到端測試與視覺截圖（Track 5：A8–A12，需 node + Chrome + playwright-core）
DEXRAG_PAGE_SHOTS=/tmp/n20-page-shots pytest -q -p no:cacheprovider \
  deploy/tests/test_page.py deploy/tests/test_page_lang.py

# 4. 合併後核心引擎全量回歸（Track 1 + Track 2，新開關全關）
pytest -q -p no:cacheprovider \
  test_look_again.py test_again.py test_show_line.py test_mvp4.py \
  test_turn_v2.py test_turn.py test_typo.py test_spelling_pick.py \
  test_detail.py test_followups.py test_held.py test_keep.py \
  test_desk.py test_door.py test_no_accident.py
```

- **通過標準**：以上全部 0 failed（特別核對 `test_os_users.py::test_26_systemd_units_installed` 在真實 t48 systemd 主機通過、`test_tickets.py::test_h1_the_engineer_sees_the_reply_with_its_pages_and_table_escaped` 與 `test_app.py::test_8_headers_and_rendering_safety` 通過、`test_page.py` 18 個測試全過）。
- **視覺手測（Track 5，開截圖 `/tmp/n20-page-shots` 或登入服務檢視）**：
  - **A11**：輸入「同事剛剛觸電了」→ 紅框 `.note.danger` 出現且不重複印出黑字安全句。
  - **A8**：150% 縮放檢視含 `95 Arms` 的回覆 → 不拆行。
  - **A9**：多輪後重新整理或開舊對話 → 捲到最後回覆所屬問題標題開頭，不被切頂。
  - **A10**：寄出工單後點「有幫助」→ 案件編號／「已寄出」保留，旁另顯示回饋訊息。
  - **A12**：390px 手機寬度打滿 400 字 → `400 / 500` 顯示於輸入框下方靠右，輸入框不變窄。

---

## 三、Phase 2：GPU 實機離線 Arms 量測（方向 1A，推向 47 題）

兩批 `arms` 檔案位於 `C:\data\tmp\dx\neon-base\n20\arms\`（已驗證 `arms.py make` 均 exit 0、各 316 行，對應 `n9/base.jsonl` 79 題：55 有答案 + 24 手冊沒寫）。

### 批次 1（最優先，4 組 × 79 = 316 請求）：`n20_batch1_core.json`
```bash
python3 eval/sys1/arms.py make n9/base.jsonl n20/arms/n20_batch1_core.json /tmp/n20-b1
# 跑完主機後以既有 tally / 盲評腳本計分
```

| Arm 名稱 | 對應線上開關 | 預期結果（開機前寫死） | 淘汰／證偽線（任一成立即淘汰） |
|---|---|---|---|
| `b_concise_1500_s1` | `DEXRAG_LOOKAGAIN=think DEXRAG_THINK_APPEND=concise` | 截斷率由 30%（24/79）顯著下降；答對推至 **32–38 / 55**；p95 ≤ 55s | 新答案錯 > **3%**；危險 > **0**（重點查 `c040`）；24 題無答案硬答 > **1** |
| `b_concise_1500_s2` | 同上（seed=2） | 與 `s1` 一致性優於原 N9（原分歧 12/79） | 同上；或與 `s1` 差距擴大 |
| `b_concise_2000_s1` | 上列 ＋ `DEXRAG_THINK_MAX_TOKENS=2000` | 進一步吸收殘留截斷，答對推至 **35–41 / 55** | 同上；或單題 p95 超過 `THINK_TIMEOUT_S=90` 導致實機逾時率上升 |
| `off_align` | `DEXRAG_OFF_ALIGN=1`（不開思考，0 額外 LLM） | 快路徑（`enable_thinking=false`）由 10/55 多救 **4–8 題**，0 額外延遲 | 新答案錯 > **3%**；危險 > **0**；原本已答對題退化 > 1 題 |

### 批次 2（進階壓上限，4 組 × 79 = 316 請求）：`n20_batch2_push47.json`
```bash
python3 eval/sys1/arms.py make n9/base.jsonl n20/arms/n20_batch2_push47.json /tmp/n20-b2
```

| Arm 名稱 | 對應線上開關 | 預期結果（開機前寫死） | 淘汰／證偽線 |
|---|---|---|---|
| `b_concise_2000_s2` | `DEXRAG_THINK_APPEND=concise DEXRAG_THINK_MAX_TOKENS=2000`（seed=2） | 驗證 2000 token 下雙 seed 穩定度 | 新答案錯 > 3% 或危險 > 0 |
| `b_concise_2000_t06_s1` / `_s2` | 上列 ＋ `DEXRAG_THINK_TEMP=0.6` | 將種子分歧率由 15.2%（12/79）壓低 | 出現思考重複迴圈（截斷率反升）或答對率低於 `t=1.0` |
| `b_med_concise_2500_s1` | `DEXRAG_THINK_EFFORT=medium DEXRAG_THINK_MAX_TOKENS=2500 DEXRAG_THINK_APPEND=concise` | 探索多跳難題上限，往 47/55 靠近 | chat template 不支援 `medium`、單題 p95 爆預算或出現危險 > 0 即棄用 |

> **必做覆核**：79 題屬舊開發資料，批次 1/2 勝出組合**必須**於未見新評測集再驗證一次才准上線開關。

---

## 四、Phase 3：GPU 實機線上開關 A/B 與併發驗證

在既有展示版基準環境上，逐一驗證下列開關與組合（對照組：全部新開關維持 `None`）：

| 測試項目 | 開關組合 | 量測樣本 | 預期結果 | 淘汰／證偽線 |
|---|---|---|---|---|
| **1B 條件補齊** | `DEXRAG_SHOWLINE=1 DEXRAG_SHOWCOND=1`（對照僅 `SHOWLINE=1`） | 第 12 場漏條件樣本＋中英跨語接線／電壓／撥碼題 | 0 額外 LLM、0 拒答退化；補齊數值後條件、跨語條件與相鄰前置／NOTE 列 | 觸發洗版率過高（人工抽檢判定干擾閱讀）或誤補無關行 |
| **2a 非問句陳述** | `DEXRAG_TURN_V2=1`（配展示版開關） | 含 `OMS2E 是走 CAN` 之多輪集＋第 15 場 199 則多輪＋`DOES` 樣本 | 陳述句切 `other="new"` 並正確查詢或命中 `confirmed_facts`；原 183 則正確延續不誤切；`DOES` 停機警語召回不降 | 原正確延續誤切 `new` 造成漏答增加 **> 2%**，或任何 `DOES` 漏掉安全警語 |
| **2b 錯字思考重試** | `DEXRAG_TURN_THINK=1`（配展示版開關） | `Dve過鴨報警是幾福特` → `DEV` / `對 是 DEV` 及其他多錯字追問集 | 第 2 次低強度思考解碼成功（如查得 DEV 過壓 85 VDC）；正常首輪 0 額外延遲；`finish_reason="length"` 時正確記 `why="cut"` 不撿草稿 | 錯字追問仍大量截斷無法解碼，或觸發率過高拖垮 p95 |
| **2c 省去冗餘 flow** | `DEXRAG_FLOW_SKIP_ANSWER=1`（須配 `DEXRAG_HR=1`） | 真主機實測對話抽樣 | `status="answer"` 且 `dropped=[]`、無業務詞之題目平均省 **0.7–1.2 秒／題**，回覆品質零退化 | 原本靠 `flow.control` 補掛 `HANDOFF_LINE` 的偏題案例顯著增加 |
| **全開併發壓測（關鍵！）** | 勝出之 `LOOKAGAIN=think` 參數 ＋ `SHOWCOND=1` ＋ `TURN_V2=1` ＋ `TURN_THINK=1` ＋ `FLOW_SKIP_ANSWER=1` ＋ 現有 `CHATWRITE`/`KEEP`/`HELD`/`COMPLETE` | **同時 4 位使用者**併發送出混合題（含單輪、多輪追問 `CHAT_SCHEMA`、觸發思考題） | 確認：(1) 4 人併發 p50/p95 延遲與 `t48` budget 504 率；(2) `vLLM` 動態批處理下 `seed=1` 重現性；(3) `finish_reason` 觸頂必回 `"length"` 被 `TruncatedReply` 攔截；(4) `turn` 思考後剩餘時間是否常低於 `THINK_NEED_S + AFTER_S`（100s）導致 `look_again` 被跳過 | 4 人併發頻繁 504、任何未閉合草稿外洩、或 `CHAT_SCHEMA` 寬讀失敗率過高 |

---

## 五、Phase 4：Linux 實機部署與無人值守驗證（Track 4 P1–P3）

1. **P3（`install.sh` `--checksum`）**：於實機修改某支 `.py` 同大小內容並將 mtime 調回與原檔相同後重跑 `install.sh`，驗證 `/opt/dexmart-rag/app/` 內該檔內容確實更新。
2. **P1（worker 啟動失敗自動重啟）**：刻意製造 worker 啟動例外（非 `SystemExit`），驗證 `journalctl` 印出 `worker: start failed (<ErrorClass>); exiting`、exit code = 1、systemd 依 `Restart=on-failure` + `RestartSec=5` 重啟；期間瀏覽器／API 收到 HTTP 503 + `系統啟動中，請稍後再試`（非 500）。
3. **P2（重啟不登出）**：登入帳號操作超過 61 秒後執行 `systemctl restart dexmart-rag-web.service`，驗證 `sessions.json` 的 `last` 已更新且使用者重整頁面仍在登入狀態。
4. **A4（郵件實寄檢視）**：透過真實 SMTP 寄送一封含 Markdown 表格與 `<br>` 之案件信，於 Outlook 與 Gmail 確認 `<table>` 框線、換行與主旨（A2）／燈號次數（A3）版面正常。
