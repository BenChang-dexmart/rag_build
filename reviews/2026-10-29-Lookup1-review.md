# Lookup-1 — rag-reviewer（2026-10-29，commit 9451f74）

原文由 claude_2 照 reviewer 回覆存檔（reviewer 規則禁止在 `rag/` 內寫檔），未刪改。

---

結論：有條件通過
審核範圍：Lookup-1；`/data/Dexmart/rag/lookup.py`、`/data/Dexmart/rag/package2.py`、`/data/Dexmart/rag/test_lookup.py`、`/data/Dexmart/rag/test_package2.py`、`/data/Dexmart/rag/eval/results/Lookup1_eligible.json`、`/data/Dexmart/rag/eval/results/Lookup1_dev.json`、`/data/Dexmart/rag/eval/results/Lookup1_off_dev.json`、`/data/Dexmart/rag/reviews/2026-10-29-Lookup1-spotcheck.md`、`/data/Dexmart/rag/index/lookup.jsonl`、`/data/Dexmart/rag/index/lookup.meta.json`（commit 9451f74）

需求核對
| # | 需求（引自 MILESTONES.md） | 狀態 | 證據 |
|---|---|---|---|
| 1 / 7e | In-scope tables T1–T10 by allow-list；per-table counts equal `LOOKUP_EXPECT` committed in `lookup.py` | ✅ | lookup.py:45–69 ALLOW / LOOKUP_EXPECT 與 item 1 表逐格相同；`lookup.meta.json` counts total 90 tables / 1,396 rows；`python3 lookup.py --validate` → failures [] |
| 2 | Out of scope tables not extracted; outside-allow-list tables reported | ✅ | meta `outside_allow_list` 31 筆全是 §4.2–4.4 frame 表與 §10 範例表（header `ID`）；17.11 列表非 pipe table 未抽取 |
| 3 | `drive_family` only from chapter heading; `products` null; `applicability_resolved=false` | ✅ | lookup.py:39, 253, 277；package2.py:89；validate (d) 檢 family label；171 rows 皆 `APPLICABILITY_UNRESOLVED` |
| 4 | Record schema; typed trace-only; `typed_caution` | ✅ | lookup.py:274–281；`answer_view.lookup` 實際 key 集合 = item 13 allow-list（見獨立驗證）；typed 只在 `trace.lookup.typed`（package2.py:116） |
| 5 | One normaliser; accepted forms; bare number never a key | ✅ | lookup.py:138–140, 504–511；probe 全形 `３０４６ｈ`、`parameter 0111`、`0x05040001`、`1003h sub 1`（十進位）皆解析正確 |
| 6 | Deterministic extraction; continued tables cite own chunk; unparsable listed; overlap dedupe reported | ✅ | lookup.py:102–114, 304–318；meta `n_unparsable 0`、`n_dedupe 0`；test_continued_table_cites_own_chunk |
| 7 (a)–(g) | Validation; stale-load refusal | ✅ | lookup.py:346–393, 434–445；test_a…test_g_stale_load 通過；`validate fails 0` |
| 8 (a)–(d) | Cross-checks reported | ✅ | meta `cross_checks`：a_counts_by_table、b_keys_whose_records_differ、b_01_11、d_skill_json（17 參數 / 26 物件分類，07-21/07-22 = not in the corpus as a number） |
| 9 | Spot sample: seed = `lookup_jsonl_sha256`, strata, ≥2 merged rows, sheet with empty ✓/✗ | ✅（OA-1 待操作員） | sheet seed `fea9a819…` = Lookup1_dev.json manifest = meta；10 列，#7 與 #10 為 merged rows；PDF 檔名已解析；✓/✗ 欄全空 |
| 10 | Trigger: one type per token, cue order, never-trigger list | ✅ | lookup.py:526–591；probe `fault code 0x10` 不觸發；`緊急停止時 3046h` 由 emcy 認領（見操作員決定） |
| 11 | Lookup lane: exact/range/broad; area rows never; range only without exact; round-robin; caps 8/24 | ✅ | lookup.py:595–707；probe `3043h:17h` 回 T10 index-level row (broad) + `303Dh to 3045h` 與四家族 `01h~20h` (range)，無 07-23；ho6-061 1600h 99 matches → 8 kept 跨 OMSX/DEV/BVP/T8/T9，`TRUNCATED` |
| 12 | `package2.py` wraps `package.build`; `package.py` byte-unchanged; freezes ok | ✅ | package2.py:104；`git log -1 -- package.py` = 13536d4（非本 commit）；parity a: blob equal、replay byte-identical、freeze_part1_status ok、f2_check_part1 ok |
| 13 | `answer_view.lookup` allow-list; citations; `decision.scope`; warnings; `trace.lookup`; manifest | ✅ | package2.py:31–38, 84–91, 121–137；stored file view keys 16 個與 item 13 相同；trace keys 僅 end/form/key/requested_key/rule/start/type（無題目文字） |
| 14 | Claim restriction codes | ✅ | lookup.py:654–705；rows 171：APPLICABILITY_UNRESOLVED 171、SCOPE_DOCUMENTS 171、BROAD 7、RANGE 9、MULTI_FAMILY 91、CONTEXT_VARIANTS 117、VALUE_CONFLICT 117、TRUNCATED 48；test_value_conflict_6071 |
| 15 | Bindings; full ANS input; v2 `accept_verdict`; `ANS_BINDING_STALE` | ✅ | package2.py:50–81, 94–96, 191–197；ANS_BINDING_STALE 75 = packages_with_rows 75；reusable 472；test_full_ans_input、test_verdict_rules |
| 16 | G0 only | ✅ | parity c 0 differences（547）；composition 68 PASS/PASS、bv0-040 ABSTAIN/ABSTAIN、bv0-041 ABSTAIN/PASS、bv2-146 ESCALATE/PASS、4 PASS/ABSTAIN，與 item 16 清單一致 |
| 17 | Pre-registered eligible set independent of `detect`; four metrics | ✅ | lookup.py:711–771（自有 `written_forms`，不用 detect）；檔案 sha `0e11b68a` 重算 byte-identical；n=66（dev 35 / dev_en 10 / dev_v5 21）；coverage 64/66、recall 64/66（bv2-031, bv2-032）、row recovery 64/64、false triggers 24（13 無 record） |
| 18 (a)(b)(c) | Package-1 untouched; off parity; on parity | ✅ | Lookup1_dev.json parity a/b/c 全 met，differences 0 |
| 18 (d) | Wrong-record count = 0, automated + reviewer audit | ✅ | 自動 0/171；本次人工審 75 個 packages、171 列（含 11 個有 rows 的 false-trigger id）= 0 wrong record；「0 次觀察到不代表真實失敗率是 0」 |
| 18 (e) | Coverage Wilson lower ≥ 0.90 | ⚠️ | 64/66，Wilson [0.8961, 0.9917] → `uncertain`（spec 三態中既非 met 也非 not met）；需 65/66（lower 0.919）才 met |
| 18 (f) | Reported-only items | ✅ | vs 0.95 uncertain、C2 misses 三題皆未觸發、by set/language、disclosure 與「未經人工核對」在 label |
| 18 (g) | Status | ⚠️ | 檔案 status = `not DEV ACCEPTED: see gates`（因 (e)）；adopted = no；`LOOKUP_DEFAULT = False`（package2.py:30） |
| 20 | Read only `index/chunks.jsonl`, `llm1.dev_sets()`, user questions; never sealed; audit-hook test | ⚠️ | test_no_sealed_path 通過；但 lookup.py:36, 479–480, 806 另讀 `corpus.json`（item 9 PDF 檔名）與 `~/.claude/skills/dexmart-can/data/*.json`（item 8d）；spec 內部條文互相牴觸，見操作員決定 |
| 21 | CLI；replay 檔 byte-identical on re-run | ✅ | `replay_dev(lookup=True/False, out=None)` 與已提交兩檔 byte-identical；`--show "3046h 是什麼"` 拒絕 |
| 22 | Tests；existing tests still pass (4 torch-only) | ✅ | 49 passed；其餘套件 484 passed / 11 skipped / 4 failed = test_gpu1 ×3 + test_filter2 ×1，同 MILESTONES.md:1076 紀錄 |
| Sizing | 「The implementation re-measures every number and reports any difference」 | ⚠️ | 數字已重量（66 vs 69 eligible、64 vs 67 covered、88 vs 89 triggered、75 vs 76 rows、472/75 vs 471/76）但差異未在任何 repo 檔案回報（Lookup1_dev.json 無 prototype 對照；Result 段仍 `(pending.)`），只在 commit message 提 64/66 |

發現
| 嚴重度 | 位置 | 問題 | 失敗情境 | 建議方向（不寫程式碼） |
|---|---|---|---|---|
| 🟡 | `eval/results/Lookup1_dev.json` acceptance.gates / status | 18(e) 結果 `uncertain`，依 18(g) 本階段未達 DEV ACCEPTED；兩個 miss（bv2-031、bv2-032）是 spec 預先宣告「not tuned away」 | eligible 從原型 69 縮到 66，門檻從「67/69 剛好 met」變成「64/66 uncertain」；若照 (g) 字面，lookup 不能 DEV ACCEPTED，後續 Generation-1 無法引用 | 交操作員裁決（見下）；不可為了過門檻改 detector 或補 dev 題 |
| 🟡 | Lookup1_dev.json / MILESTONES Result | Sizing 段要求回報與原型數字的差異，repo 內沒有任何對照紀錄 | 操作員讀 Lookup1_dev.json 看不出 eligible 少了 3 題、哪 3 題、為何從 met 變 uncertain | 在 Result 段或 acceptance block 列出原型 vs 實測每個數字與原因 |
| 🟢 | lookup.py:690 / package2.py:132 | 多 key 題目只要有一個 key 無 record 就加 `LOOKUP_NO_RECORD`，與非空 `lookup` 並存 | probe「3046h 與 2FFFh 的差別」→ 8 列 rows 且 warnings 含 `LOOKUP_NO_RECORD`；消費端若把該 warning 當「無 rows」會誤判 | spec item 11 只定義單 key 情形；由操作員決定語意（per-key 或 per-package） |
| 🟢 | lookup.py:679–705 lane | 同一 record 可因兩個 key 各自 range-match 而重複進 rows | bv2-078「0x301F 到 0x3027」回 `301Fh to 3027h` 兩次，佔兩個 cap 名額、在 full ANS input 產生重複 passage | 記錄為已知行為或在 spec 補 dedupe 規則；不影響正確性 |

獨立驗證
- `python3 -m py_compile lookup.py package2.py test_lookup.py test_package2.py` → COMPILE_OK
- `python3 -m pytest test_lookup.py test_package2.py -q` → 49 passed, 14 subtests passed（34.9 s）
- `python3 -m pytest <其餘 10 個 test_*.py>` → 484 passed, 11 skipped, 4 failed（test_gpu1 ×3、test_filter2 ×1，同 Package-1 紀錄的 torch-only）
- `python3 lookup.py --validate` → records 1396, failures []
- 確定性：`L.extract(load_chunks())` 重建 → sha == meta `lookup_jsonl_sha256` 且 bytes == `index/lookup.jsonl`；`L.eligible()` 重算 == 已提交 `Lookup1_eligible.json`；`package2.replay_dev(lookup=True/False, out=None)` 序列化 == 已提交 `Lookup1_dev.json` / `Lookup1_off_dev.json`（皆 True）
- 不變量：stored file 每個 package `answer_view` 無 `question`；`answer_view.lookup` 欄位集合 = item 13 allow-list；`trace.lookup.keys` 僅 offsets/rule/form
- 18(d) 人工審：75 packages / 171 rows（dump 在 `/data/tmp/claude-1000/-data-Dexmart-rag/df4e50a7-2a0f-426c-ae92-5a8d78e39878/scratchpad/audit.txt`）→ 0 wrong record。有 rows 的 11 個 false-trigger id：bv0-013（581h → `581h~5FFh` range）、bv0-040 / bv0-041（3046h / 0xD 正確列，gate 不變）、bv1-008（6092h 17.2.7.2）、bv2-078（`301Fh to 3027h` range ×2）、bv2-097（60CAh 17.10.7）、en-060（1400h:02h → 四家族 merged-cell 列 broad + T8 ellipsis 列 broad）、ho6-031（3000h:0Ah → T6 index-level broad + 四家族 `01h~20h` range）、ho6-036 / ho6-167（201h / 301h → RPDO range 列）、ho6-061（1600h 99 matches → 8 kept，TRUNCATED）。每列的 key 範圍含請求 key、標籤符合 item 11、cells / pages / section_path / family 與 chunk 一致。
- 測試未涵蓋的 probe（`L.lane`）：
  - `3043h:17h 對應到哪個參數？` → 1 broad（17.12.5 Control Data index-level）+ 5 range（T6 `303Dh to 3045h`、四家族 `3043h 01h~20h 參數 RAM: 07-XX`），無 07-23 衍生
  - `SDO 回 abort 0x05040001` → `0504 0001h` exact 1 列
  - `fault code 0x10 是什麼` → 不觸發（> 0xF）
  - `1003h sub 1 的內容` → 十進位 sub → `1003h:01h`：T6 broad + 四家族 `01 ~ 10h` range（spec 7(c) 的 `01 ~ 10h` 形式）
  - `3046h sub-index 33` → `3046h:21h`，超出 01h~20h，只回 T6 index-level broad
  - `COB-ID 0x80 是 SYNC 嗎` → 不觸發；`COB-ID 080h 是 SYNC 嗎` → `080h` exact Sync 列
  - `緊急停止時 3046h 要怎麼設定？` → 3046h 被 emcy cue 認領 → `LOOKUP_NO_RECORD`，無 obj 列
  - `３０４６ｈ 是什麼物件`（全形）→ 同 3046h，8 列 + TRUNCATED
  - `0x1A00 sub 0 的值` → 7 exact（OMSX ×2、DEV ×2、BVP ×2、T9）+ T8 ellipsis broad
  - `parameter 0111 default` → 01-11 exact（預設值 6；17.11 的 5 在 document path，未混入）
- `python3 lookup.py --show "3046h 是什麼"` → 拒絕（keys only）
- `git log -1 -- package.py` → 13536d4（Package-1 round-2），本 commit 未動 package.py / llm1.py / retrieve.py / gpu.py / Package1_dev.json

範圍檢查：無越界。無 LLM / embedding / vector DB；無 Gate 規則變更（parity c 0 差異）；無 C1 衍生記錄（3043h:17h probe）；C2 三題未觸發；17.11、bit 表、§15 CMD 表、frame 表皆未抽取；`package.py`、`llm1.CODE`、freezes 未動。

需操作員決定：
- 18(e) 為 `uncertain`（64/66，lower 0.8961）。依 18(g) 字面本階段不是 DEV ACCEPTED。選項：(a) 接受 uncertain 並記錄為例外；(b) 維持未接受，等 Benchmark-8 part B 盲測（item 19）；(c) 其他。兩個 miss 是 spec 宣告不調整的 MIT 錯誤碼無 cue 題，不應為過門檻改 detector。
- item 20 條文「read only `index/chunks.jsonl`, `llm1.dev_sets()` and user questions」與 item 8(d)（讀 skill JSON）、item 9（PDF 檔名需 `corpus.json`）互相牴觸；實作讀了後兩者（lookup.py:36, 479–480, 806），皆非 sealed。請裁定 item 20 的例外清單。
- item 10「never trigger: 2-digit hex such as `0x80` without a CAN-ID cue」暗示有 cue 時可觸發，但規則 3 要求 3 hex digits；實作 `COB-ID 0x80` 不觸發、`080h` 觸發。哪個是意圖？
- cue 字「緊急」會把「緊急停止」（quick stop）句中的 4-hex object index 認領為 emcy（probe `緊急停止時 3046h`→ 無 obj 列）。符合 item 10 的字面，但是否為意圖？同類：「cob」cue 與 1014h（COB-ID EMCY）。
- 多 key 題目的 `LOOKUP_NO_RECORD` 語意（per-key 或 per-package），見 🟢。
- 本審核未依 caller 要求寫入 `reviews/2026-10-29-Lookup1-review.md`：reviewer 規則禁止在 `rag/` 內寫檔。請 claude_2 將本文原樣存檔。

未檢查：PDF 原件比對（OA-1 屬操作員）；item 19 盲測（後續階段）；`full_ans_messages` 與 LLM-1 template 的逐字一致性（僅依 test_full_ans_input）；eligible 檔「在讀任何 lookup 輸出之前寫入」的時序（與實作同一 commit，git 無法證明先後）；Codex review B；README 聲明；1,396 列中未被 75 packages 命中的記錄內容。
