# Deploy-1 1a — rag-reviewer（2026-10-29，commit 77617e8）

原文由 claude_2 照 reviewer 回覆存檔（reviewer 不在 `rag/` 內寫檔），未刪改。

---

結論：有條件通過
審核範圍：Deploy-1 phase 1a；/data/Dexmart/rag/deploy/（logstore.py、app.py、redact.py、auth.py、worker.py、inputs.py、anchor.py、search.py 片段、tests/）、/data/Dexmart/rag/.gitignore、/data/Dexmart/rag/eval/results/Deploy1_1a.json；spec 為 docs/MILESTONES.md:3224-3721

需求核對
| # | 需求（引自 MILESTONES.md） | 狀態 | 證據 |
|---|---|---|---|
| 1 | 30(a) 搜尋 parity：「on all 547 dev questions … 0 differences. Run on this machine with the iGPU」 | ⚠️ | Deploy1_1a.json items.30a：`compared: 379`, `dev_v5 needs_igpu: 168, compared: 0`, `live_igpu: false`, status `pending`；結果來自 reused `parity_noigpu_1546.json` |
| 2 | 16 記錄 `seq / prev_sha256 / sha256`、每日 checkpoint、O_APPEND + fsync、單一寫入者 | ✅ | logstore.py:227-239（O_APPEND、每筆 fsync）、:229（checkpoint 帶 prev_final_sha256）；app.py:156 單一 LogStore |
| 3 | 16 digest handoff，anchor 只讀 handoff 目錄 | ✅ | logstore.py:105-118（0440）；anchor.py:16-37 只 glob handoff |
| 4 | 16 五步日結、crash 可恢復、unclosed 回報 | ✅ | logstore.py:259-288、:297-374；probe2：out-of-cycle 關段後重啟續接 s2、22:35 tick 關日、verify ok |
| 5 | 16 遮蔽步驟 3：「adds `redacted_by` and `content_sha256`」；步驟 4：「The added keys may be only `redacted_by` and `content_sha256`」；末項：verifier 接受「content no longer matches its sha256」的紀錄 | ⚠️ | logstore.py:557、:624 另加第三個鍵 `redacted_fields`；rec_hash（:60-63）改為重現原 hash，驗證規則與 spec 條文不同（見發現 1、需操作員決定 1） |
| 6 | 16 步驟 4 逐欄位驗證、未命名紀錄逐位元相同、失敗則保留舊檔 | ✅ | logstore.py:546-567、:654-661；test_33d5 通過 |
| 7 | 16 步驟 6 其他文字 store 一併遮蔽 | ✅ | redact.py:37-103；test_33d6 ×2 通過 |
| 8 | 17 request_start + request、每題一個 request_id、outside_hours 只有最小紀錄 | ✅ | app.py:311、:317-323、:49-54；test_33a 通過 |
| 9 | 6 NFKC、1,000 字、<256 rerank token、413、速率 20/min 300/day、queue 滿 503 | ⚠️ | inputs.py:67-81、app.py:339-345；但送入搜尋的文字未 NFKC（inputs.py:6-8 自述「NOT NFKC-folded」），速率超限記為 `rejected_busy`/HTTP 429（app.py:344-345），spec 無此 status（需操作員決定 2、3） |
| 10 | 7 worker `except BaseException`、SystemExit→refused_guard、起動拒絕後 /readyz 報原因 | ✅ | worker.py:106-113、:192-197；app.py:244 回傳 reason；test_30e 通過 |
| 11 | 10 scrypt(n=2^15,r=8,p=1,16B salt,maxmem 64MiB)、HttpOnly/Secure/Strict、8h/12h、5 次鎖 15 分、CSRF | ✅ | auth.py:27、:31-34、:164、:138-145；app.py:224、:284-286；test_10 通過 |
| 12 | 10 state root 在 git tree 內拒絕；`.gitignore` 加 `deploy-state/`、`*.dexrag-state` | ✅ | config.py:55-58；`git diff HEAD~1 HEAD -- .gitignore` 顯示兩行新增 |
| 13 | 8 autoescape、表格只出 table/tr/td、CSP nonce、nosniff、no-referrer、frame-ancestors | ✅ | app.py:87-105、:177-181 |
| 14 | 33(d4)、33(g3) 真實 OS 使用者權限測試 | ⚠️ | unittest：4 skipped，理由「OS user(s) ['dexrag','dexrag-anchor'] absent: install.sh not run yet」 |
| 15 | 34 8 小時 soak（「growth > 25 % fails」） | ⚠️ | Deploy1_1a.json items.34 status「partial (load reported; 8-hour soak pending)」；負載測試 `live_igpu_rerank: false` |
| 16 | 2 web 程序不 import torch/OpenVINO | ✅ | grep：app.py/auth.py/logstore.py 無 torch/openvino；inputs.py 只 import embed（tokenizers）；test_2 通過 |
| 17 | 11/12 access_levels.json 五文件皆 L3、缺者 L4、L3 store 等於全量 store | ✅ | access_levels.json；test_32f、test_32h 通過 |

發現
| 嚴重度 | 位置 | 問題 | 失敗情境 | 建議方向 |
|---|---|---|---|---|
| 🟡 | /data/Dexmart/rag/deploy/logstore.py:38-63、:624 | 遮蔽後的副本保留每個被遮欄位的未加鹽 `sha256(canon(value))`（`redacted_fields`），使「[redacted]」可被字典比對還原；display_name 的候選集只有 users.json 的名單 | probe1：遮蔽 wang 三筆紀錄後，`sha256(canon("王小明")) == redacted_fields["user.display_name"]` → True；猜中原問題全文 → True；verify ok。erasure 請求後仍可確認某人問過某題 | 回到 spec 16 步驟 3-4 的設計（被遮蔽紀錄不再重現原 hash，改由 redaction record + 舊 anchored digest 驗證），或改用 anchor 端持有的 key 做承諾；不可只加公開 salt（仍可字典比對） |
| 🟡 | eval/results/Deploy1_1a.json items.30a | 30(a) 只比對 379/547；dev_v5 168 題需 iGPU 未跑；status 自標 `pending`，但 README 與 commit 訊息稱 acceptance run 完成 | dev_v5 任一題在 deploy/search.py 與 retrieve.retrieve() 若有差異，目前不會被發現 | 在 iGPU 可用視窗跑完 547 題（`--live-igpu`）再標 30(a) 為 met |
| 🟢 | /data/Dexmart/rag/deploy/inputs.py:26-34、:73 | `clean()` 只去 Cc；只含 Cf 字元（如 U+200B）的問題 NFKC 後非空，`empty` 檢查不擋 | probe3：`"​"` → `ok=True, n_tokens_rr=2`，進 worker 並計入速率限制 | 「empty」判定改用去除 Cf/空白後的長度 |

獨立驗證
- `python3 -m py_compile deploy/*.py deploy/tests/*.py` → COMPILE_OK
- `deploy/.venv/bin/python -m unittest discover -s deploy/tests -t .`（pytest 未安裝於任一 venv）→ Ran 77 tests in 69.7s，OK (skipped=4)，與 Deploy1_1a.json `tests: {n:77, pass:73, fail:0, skip:4}` 一致；4 skip 皆為 OS 使用者未建立
- probe2（logstore 不變量/確定性）→ out-of-cycle 關段後重啟續接同日 s2、seq 連續；22:35 scheduler_tick 產生 `req-2026-10-29.closed.jsonl` 與 `req-2026-10-30.jsonl`；`verify ok: True, n_records 7, errors []`；`rec_hash` 對鍵序不變 → True
- probe1（測試未涵蓋輸入：對遮蔽後檔案做字典比對）→ display_name 與問題全文 hash 均可命中（見發現 1）
- probe3（測試未涵蓋輸入：全形真實問題 `ＰＪＩ５７ 的 ＣＡＮｏｐｅｎ 節點 ＩＤ`、`PJI106 ① 最大電流 ㎃`）→ ok，但送入搜尋的 `question` ≠ `question_nfkc`
- probe3（測試未涵蓋輸入：`inputs.pii_flag` 掃全部 311 筆真實 corpus chunk 文字）→ 0 誤判
- `git diff --stat HEAD~1 HEAD` → 僅 deploy/、.gitignore、eval/results/Deploy1_1a.json；retrieve.py / package.py / llm1.CODE 無變更

範圍檢查：無越界（無 LLM/外部 API；frozen 檔未改；answer mode 僅 contract，worker.py:266-268 一律 SystemExit）。附註：spec 10 說 `.gitignore` 是 deploy/ 外唯一變更，另有 eval/results/Deploy1_1a.json（驗收紀錄檔，非實作）。

需操作員決定：
- 1. 遮蔽紀錄的驗證設計：spec 16 寫「added keys may be only `redacted_by` and `content_sha256`」且 verifier 接受「content no longer matches its sha256」；實作改為 `redacted_fields` 逐欄 hash 承諾（logstore.py:34-37 註明來自「review finding」）。兩者不一致，且此改動未寫進 MILESTONES 或 Deploy1_1a.json。是否接受此設計（含發現 1 的字典比對風險）並由操作員核准修改 spec 條文。
- 2. item 6「Questions are NFKC-normalized … then two checks run」：實作只在檢查與記錄用 NFKC，送入搜尋的是未 NFKC 的原文（為了與 retrieve() parity）。只記在 inputs.py docstring，結果檔與 README 未提。
- 3. 速率超限記為 `rejected_busy`（error_class `RateLimit`、HTTP 429）；spec 17 的 status 集合無速率限制一項，會混入 item 25/34/36 的 `rejected_busy` 計數。
- 4. 1a 驗收是否可在 30(a) 547 題未全跑、8 小時 soak 未跑、33(d4)/33(g3) 因 install.sh 未執行而 skip 的狀態下標「claude_2 ACCEPTED（待最終驗收）」。

未檢查：docgap.py / curate.py / tiers.py / release.py / ops.py 內部邏輯（只看測試結果）；install/ 腳本與 systemd 單元；TLS 與 ufw 設定；30(f) audit hook 覆蓋範圍；requirements-deploy.txt hash 是否對應 .venv；iGPU 即時 rerank 路徑（本機未啟動）。
