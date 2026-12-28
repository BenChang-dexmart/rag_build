# N20 補修報告（neon-task20b）

本報告對應 `docs/briefs/2026-12-28/neon-task20b.md` 八項補修，皆在原工作副本（`neon15`、`neon14`、`neon12b`、`neon12c`）接著改，未 commit、未 push、未對任何模型送請求、未動主目錄，全部異動檔維持純 LF（0 個 `\r`），且新開關全關時送給模型的請求與結果與各分支起點相同。`C:\data\tmp\dx\neon-base\n20\host-kit.md` 已同步更新。

---

## 1. 拿掉 `DEXRAG_FLOW_SKIP_ANSWER`（`neon15`）
- **做了什麼**：自 `flow.py`（完全還原，`git diff flow.py` 為 0 行）、`deploy/config.py`（`ENGINE_ENV_ABSENT`）、`test_turn_v2.py` 及 `host-kit.md` 徹底移除 `DEXRAG_FLOW_SKIP_ANSWER`。
- **為什麼這樣做**：`controller_v2.txt` 在答出事實後仍需依問題類型（保證、認證、相容性聲明、客製、維修、安全核准）決定是否補掛轉人工與建案；跳過會漏掉轉人。
- **測試數字**：
  - 刪除驗證：`git -C C:\data\tmp\dx\sys1\neon15 grep DEXRAG_FLOW_SKIP_ANSWER` → **0 筆**；`host-kit.md` grep → **0 筆**。
  - `neon15` 全量（`test_turn_v2.py test_turn.py test_typo.py test_spelling_pick.py test_detail.py test_followups.py test_held.py test_keep.py`）：前 **525 passed, 3 skipped** → 後 **525 passed, 3 skipped, 5517 subtests, 0 failed**（刪 1 則 skip 測試、第 2/8 項補 1 則）；`deploy/tests/test_pins.py -k "not running_service"`：**2 passed, 1 deselected**。
- **沒驗的**：Linux `AF_UNIX` worker 整合測試（`test_t48.py`）。

---

## 2. 統一 `TruncatedReply` 定義（`neon14` 與 `neon15`）
- **做了什麼**：將 `neon14/look_again.py` 與 `neon15/look_again.py` 的 `class TruncatedReply(Exception)` 統一為完全相同簽名 `__init__(self, finish_reason: str | None = None, content: str = "")`（均保存 `self.finish_reason` 與 `self.content`），並將 `neon14/demo/server.py` `call_llm` 與 `neon15/demo/server.py` 對齊為 `raise look_again.TruncatedReply(choice.get("finish_reason"), content or "")`。
- **為什麼這樣做**：避免合併 `sys-neon14` 與 `sys-neon15` 時留錯簽名導致 `turn._read()` 讀 `e.content` 拋 `AttributeError`；預設值亦確保單參數呼叫相容。
- **測試數字**：
  - TDD 紅燈：`neon14` `test_n20b_truncated_reply_unified_signature_and_call_llm_passes_content`（`AttributeError: no attribute 'finish_reason'`）與 `neon15` `test_truncated_reply_unified_signature_and_merged_retry`（`TypeError`）皆如期失敗。
  - 修改後：`neon14` 核心 4 檔由 **212 passed** → **215 passed, 288 subtests, 0 failed**；`neon15` `test_turn_v2.py` **11 passed**（整批 **525 passed, 3 skipped**）。
- **沒驗的**：真主機 vLLM 實機打滿 `max_tokens` 回傳 `finish_reason="length"`。

---

## 3. `DEXRAG_THINK_APPEND` 指向不存在的檔案不可靜默忽略（`neon14`）
- **做了什麼**：修改 `neon14/look_again.py`：當 `DEXRAG_THINK_APPEND` 有設定（非空）但目標檔不存在時，`_think_messages()` 明確拋出 `FileNotFoundError`；`_run_think()` 改在 `_think_messages()` 成功後才寫入 `note["config"]`，遇 `FileNotFoundError` 時將路徑寫入 `stderr`、記錄 `note["error"] = "FileNotFoundError"`、**不呼叫 LLM**、也不在 `note["config"]` 寫入未使用的檔名（仍維持線上服務不崩潰、退回首輪回覆）。
- **為什麼這樣做**：防止離線／線上量測掛著某組名稱卻實際跑成「無附加提示」造成假結果，同時維持預設未設定時的靜默相容。
- **測試數字**：
  - TDD 紅燈：`test_n20b_missing_think_append_fails_loudly_and_never_records_unused_filename` 失敗（原未拋 `FileNotFoundError`）。
  - 修改後：通過（確認直呼拋錯、`_run_think` 僅 1 次首輪呼叫、stderr 印出缺檔名、`note["config"]` 不含該檔名）；`neon14` 整體 **215 passed, 288 subtests, 0 failed**。
- **沒驗的**：真主機上機跑 `arms` 批次量測。

---

## 4. 分離 `DEXRAG_TURN_V2` 與 `READING_SEARCH`（`neon15`）
- **做了什麼**：移除 `neon15/turn.py` `Talk.__init__`（原 L478）中的 `or turn_v2_on()`，使 `DEXRAG_TURN_V2=1` 僅切換 `turn_system_v2.txt`，而 `READING_SEARCH` 仍單獨由既有的 `DEXRAG_READSEARCH=1` 控制；並同步更新 `host-kit.md`，將「單開 `DEXRAG_TURN_V2=1`」與「`DEXRAG_TURN_V2=1 DEXRAG_READSEARCH=1` 合開對照」分列。
- **為什麼這樣做**：避免單一開關同時改變理解提示與作答閱讀提示，確保主機實驗可歸因。
- **測試數字**：
  - TDD 紅燈：`test_turn_v2_switches_prompt_without_enabling_readsearch` 失敗（單開 `DEXRAG_TURN_V2=1` 時誤拿到 `READING_SEARCH`）。
  - 修改後：通過；`neon15` 整體 **525 passed, 3 skipped, 0 failed**。
- **沒驗的**：真主機實機 A/B 比較單開與合開差異。

---

## 5. 收緊 `DEXRAG_SHOWCOND` 避免誤抓上方無關項目並補齊淘汰線（`neon14`）
- **做了什麼**：收緊 `neon14/show_line.py` `_parts()`（約 L166–187）向上掃描條件：(1) 新增 `_LIST_ITEM`（項目符號／編號列），若上方行是清單項目即停止（不跨同層條目），若引文行本身是清單項目則僅接受結尾為 `:`／`：` 的前導句；(2) 移除裸 `_QUANTITY` 條件，向上掃描必須含 `_ADJ_COND` 條件／限制詞；(3) 上下行若各自點名不同訊號／端子代號（`_names()` 非空且無交集），略過不附。同時在 `host-kit.md` 將「印了別的項目的條件」與「跨兩頁段落時頁碼不符」列為 `DEXRAG_SHOWCOND=1` 的明文淘汰條件。
- **為什麼這樣做**：純字面分析無法 100% 解決跨兩頁段落的逐行頁碼歸屬（chunk 僅有起迄頁），故同時用通用結構規則擋掉最常見的跨項目誤抓，並把殘餘風險寫進主機淘汰線。
- **測試數字**：
  - TDD 紅燈：`test_n20b_showcond_does_not_pull_sibling_item_or_unrelated_spec_above` 失敗（原把上方「煞車輸出」項目吸進「報警輸出」）。
  - 修改後：通過（且原真實 `DIVIDER` 段落「除數應至少為100」測試續過）；`neon14` 整體 **215 passed, 288 subtests, 0 failed**。
- **沒驗的**：真主機對第 12 場與跨頁段落樣本的人工抽檢。

---

## 6. 收緊 `NUM_UNIT` 不拆行規則（`neon12c`）
- **做了什麼**：將 `neon12c/demo/static/index.html` L620 的 `NUM_UNIT` 改為只保護「非 `0x` 十六進位的數字＋短單位」（`(?!0[xX][0-9A-Fa-f])`、短單位長度上限、最多單一 `/[A-Za-z²³]{1,4}` 複合單位），不再把 `0x6040/0x6041/.../0x6064` 或 `100 VDC/200 VDC` 合併成超長不可拆區塊。
- **為什麼這樣做**：保護 `95 Arms`、`24 VDC`、`0.5 m/s`、`120 Ω`、`55 °C` 等短數值單位不拆行，同時防止長十六進位清單在手機寬度撐破回覆框。
- **測試數字**：
  - TDD 紅燈：`test_a8_number_unit_non_breaking_rule` 加入 `100 VDC/200 VDC`、`0x6040/.../0x6064`、`0x1600`、`100verylongunitname` 後失敗（原把 `100 VDC/200` 吃成一塊、且把 48 字十六進位清單包成單一 span）。
  - 修改後：`neon12c` 7 檔（`test_desk.py deploy/tests/test_page.py deploy/tests/test_page_lang.py test_door.py test_no_accident.py deploy/tests/test_human_mail.py deploy/tests/test_service_repairs.py`）前 **254 passed, 18 skipped** → 後 **254 passed, 18 skipped, 54 subtests, 0 failed**。
- **沒驗的**：本機無 `node`／Chrome／`playwright-core`，`test_page.py` 15 項瀏覽器實測 skipped（待 Linux 瀏覽器實機視覺驗）。

---

## 7. 區分暫時性／永久性啟動錯誤並讓 `/readyz` 看見錯誤類別（`neon12b`）
- **做了什麼**：在 `neon12b/deploy/worker.py` 新增 `PERMANENT_START_ERRORS`（`FileNotFoundError`, `IsADirectoryError`, `NotADirectoryError`, `PermissionError`, `ImportError`, `SyntaxError`, `ValueError`［含 `JSONDecodeError`/`UnicodeDecodeError`］, `LookupError`［含 `KeyError`］, `TypeError`, `AttributeError`）與 `Worker.permanent`：
  - **暫時性錯誤**（如 `RuntimeError`、`ConnectionError`、`TimeoutError`、`MemoryError`）：維持寫 stderr 並 `return 1` 讓 systemd 每 5 秒重啟自癒。
  - **永久性錯誤**（如索引檔不見 `FileNotFoundError`）：寫 stderr 後進入 `w.serve()`（不退出重啟，避免每 5 秒反覆重載模型），`/readyz` 直接取得 `state="error"` 與 `reason="FileNotFoundError"`（HTTP 503）；客人呼叫 `/api/ask` 經 `worker._handle` 回 `WorkerNotError` → `deploy/app.py` 既有 CT-15 映射回 HTTP 503 + `Retry-After: 15` + `WorkerUnavailable`（「系統啟動中，請稍後再試」）。
- **為什麼這樣做**：零額外狀態檔、直接沿用 `app.py` 既有 `WorkerNot<State>` → `WorkerUnavailable` 與 `/readyz` 查詢機制，同時兼顧暫時性自癒、永久性不空轉重載與維運可觀測性。
- **測試數字**：
  - TDD 紅燈：`test_p1_permanent_start_error_serves_error_status_without_restart_loop`（3 subtests：`FileNotFoundError` / `JSONDecodeError` / `ValueError`）全數失敗（原 `rc=1` 且不 `serve()`）。
  - 修改後：`neon12b` Windows 6 檔（`test_ops_reliability.py test_pins.py test_page_lang.py test_parity_device.py test_service_repairs.py test_usage.py`）由 **54 passed** → **56 passed, 62 subtests, 0 failed**（`test_ops_reliability.py` 12 → 14 passed，`test_pins.py` 3 passed）。
- **沒驗的**：Linux `AF_UNIX` 真 socket 與真實 systemd `Restart=on-failure` 重啟行為（已列於 `host-kit.md` Phase 4）。

---

## 8. 補強／清理 `test_turn_v2.py` 三項審查點名測試（`neon15`）
- **做了什麼**：
  1. 改寫 `test_turn_v2_switch_changes_prompt_and_routes_to_confirmed_only_when_enabled`：假模型改依實際收到的 `messages[0]["content"]` 是否為 `PROMPT_V2` 回傳不同結果，驗證關開關不會命中 `confirmed_facts`、開 `DEXRAG_TURN_V2=1` 才會命中（破壞開關會真正失敗）。
  2. 移除 `test_turn_system_v2_is_generic_and_preserves_does_safety` 中只比對提示句片段的字串斷言，僅保留禁含硬編碼型號／數字的衛生檢查 `test_turn_system_v2_has_no_hardcoded_products_or_numbers`（並誠實註記：提示詞對真模型的語意效果無法以單元測試覆蓋）。
  3. 新增 `test_truncated_reply_unified_signature_and_merged_retry`（`neon15`）與 `test_n20b_truncated_reply_unified_signature_and_call_llm_passes_content`（`neon14`），釘住合併後的 `TruncatedReply` 截斷重試路徑。
- **為什麼這樣做**：讓每個測試在功能壞掉時都能真正失敗，不留假安全感的字串測試。
- **測試數字**：`neon15` `test_turn_v2.py` **11 passed, 0 failed**；整批 **525 passed, 3 skipped, 5517 subtests, 0 failed**。
- **沒驗的**：`turn_system_v2.txt` 與 `DEXRAG_TURN_THINK=1` 在真模型 `Qwen3.8-27B-INT4` 上的語意表現。
