# rag-reviewer — Benchmark-10 agreement / audit-kind fix (2026-10-30)

> 原文照存（決定 19：cp 存檔）。claude_2 處理：🟡 已修（同值重複或 evidence 重複時不以位置配對，回歸測試 test_an_ambiguous_span_does_not_position_pair）；condition 由 claude_2 依決定 16 裁決（不列入同一事實判定，見 MILESTONES Result 2026-10-30）。

結論：有條件通過
審核範圍：Benchmark-10 items 3c / 5d、run 4 rulings → 2026-10-30 Result 條目；eval/bv10.py、gen1_sets.py（GEN10_SHA256）、test_bv10.py（SameFactRule、KindAuditBriefs）、docs/MILESTONES.md、docs/COLLABORATION.md、/home/ben/dexmart-rag-sealed/bv10/gen10.py（與 scratchpad/gen10.before.py 比對）

需求核對
| # | 需求（引自 MILESTONES.md） | 狀態 | 證據 |
|---|---|---|---|
| 1 | 3c「Matched / union is reported with a nominal interval. Below 0.80, every batch is extracted twice and the union is used, once.」 | ✅ | eval/bv10.py:730-746 `agreement` / `union_runs`；:783-800 `cmd_agreement` 仍算 wilson、`double_all` 門檻 `SPEC["agreement_min"]`；:844-860 `cmd_inv_merge` 每 batch `union_runs(rows, secs)`；test_bv10 `test_inv_merge_uses_the_union_under_the_rule` 通過 |
| 2 | 3c「`inv-check` refuses any evidence that is not verbatim in its section」（未改，但 same-fact 錨點依賴它） | ✅ | eval/bv10.py:646 `t["evidence"] not in secs[...]["text"]`；`_vspan` 用同一個 `section_text(chunks())` 文字（:685-693） |
| 3 | run 4 ruling 3「counts-only analysis … Then the extraction brief or the matcher is fixed as the analysis shows」 | ✅ | MILESTONES.md diff（2026-10-30 分析條目只有計數）；matcher 改為 `same_fact_pairs`；extraction brief（gen10.py:168）在 before/after diff 中無變動，與「byte-equal」聲明一致 |
| 4 | claude_2 ruling「one fact = same document and section, same value (B2 norm, whitespace removed, trailing full stop dropped) and overlapping value spans … Labels do not count; equal keys always pair; pairs are one to one」 | ⚠️ | `_vsq`（:678-680）、`same_fact_pairs`（:705-727）符合條文；但 `_vspan` 的位置錨點取「evidence 在 section 的第一次出現 + value 在 evidence 的第一次出現」，同一 evidence 內重複值／section 內重複 evidence 會被視為同一 span（見發現 1） |
| 5 | 5d 開放項「`mark_audit` / `mark_audit_voided` briefs still require answered refs for positives … Fix them to follow the item kind too」 | ✅ | gen10 diff：`KIND_MATCH`（:246）加入 markaudit voided（:256-258）、markaudit（:268-270）、recall（:278-280）；與 marker 規則（gen10.py:241）同義；test_bv10 `KindAuditBriefs` 通過 |
| 6 | item 8 H1「sha256 of bv10/gen10.py」記錄於 `gen1_sets.GEN10_SHA256` | ✅ | `sha256sum gen10.py` = 0e940bbc…d660 = gen1_sets.py:72 |

發現
| 嚴重度 | 位置 | 問題 | 失敗情境 | 建議方向（不寫程式碼） |
|---|---|---|---|---|
| 🟡 | eval/bv10.py:683-693 `_vspan`（被 `same_fact_pairs` 用於 agreement 與 inv-merge union） | 錨點不是「值在 section 的實際位置」，而是 evidence 的第一次出現加 value 在 evidence 的第一次出現。同一列兩個同值欄位、或 section 內重複出現的 evidence 子字串，會得到相同 span → 兩個不同事實被配對，union 只留第一個 run 的 tuple（第二個事實靜默遺失），agreement 多算一個 match。ruling 自己記錄「the anchor leaves 8」即此殘留。 | 真實語料：canopen section 5 列 `| DLC | 8 | 8 |`，run 1 `(x, default, 8, 整列)`、run 2 `(x, minimum, 8, 整列)` → `agreement` = (1, 1)、`union_runs` 1 列（應為 0 / 2、2 列）。canopen section 2 `| SOF | Arbitration field |` 在 section 出現 2 次，兩個 run 各指不同列、evidence 相同 → 同樣 (1, 1)、union 1 列。 | 錨點改為逐一出現位置：evidence 在 section 多次出現、或 value 在 evidence 多次出現時，視為不可唯一定位，不配對（算 union 兩筆）並在 agreement.json 計數回報；或要求 extraction 的 evidence 必須讓 value 唯一定位（inv-check 拒收歧義），再試跑驗收。 |

獨立驗證
- `python -m py_compile eval/bv10.py gen1_sets.py test_bv10.py bv10/gen10.py` → COMPILE_OK
- `env -u PYTHONPATH .venv/bin/python -m unittest test_bv10 test_gen1_host test_sealed_guards` → Ran 152 tests, OK（114 + 29 + 9）
- `sha256sum /home/ben/dexmart-rag-sealed/bv10/gen10.py` → 0e940bbccba0de585b72ac9d06407e2ab8a22754577538106fc5d126709ed660，等於 `gen1_sets.GEN10_SHA256`
- `diff gen10.before.py gen10.py` → 只多 `KIND_MATCH` 與三個 brief（markaudit voided / markaudit / recall）的規則段；extraction brief 無變動
- 確定性：`union_runs` 對同一輸入（3 個 section、6 tuples）連跑兩次結果相等（P4 True）
- 測試未涵蓋輸入 1（真實語料 canopen §5 `| DLC | 8 | 8 |`，兩欄同值、兩 run 不同標籤各取一欄）→ agreement (1, 1)、union 1 列（發現 1）
- 測試未涵蓋輸入 2（真實語料 canopen §2，evidence `| SOF | Arbitration field |` 在 section 出現 2 次，兩 run 指不同列）→ agreement (1, 1)、union 1 列（發現 1）
- 測試未涵蓋輸入 3（同 key 只差 condition：None vs "when 09-26=1"）→ agreement (1, 1)、union 只留 run 1 的無 condition 版本（見需操作員決定）
- 測試未涵蓋輸入 4：`bv10._vsq("0x6040") == bv10._vsq("6040h")` → False（`norm` 不統一十六進位寫法；ruling 分析「value notation only 0 / 0」，目前無影響）

範圍檢查：無越界（只改 3c matcher / union 與 5d 審核 brief；無 LLM、無 embedding、extraction brief 未動）

需操作員決定：
- same-fact 規則不含 `condition`：同值同 span 但 condition 不同的兩個 tuple 配成一個事實，union 保留第一個 run 的 condition（第二個 run 的 condition 文字遺失，merge 後 `type` 可能是 prose 而非 cond）；而 marker / `KIND_MATCH`（gen10.py:241, 246）定義事實為「same value of the same item under the same condition」。3c 條文未定義，需裁決 condition 是否屬於事實身分。

未檢查：ruling 中的 run 4 數字（93 / 117 = 0.795、union 117、「17 files」）——pilot 已 wipe 且 sealed 目錄不可開；completeness audit（3c，report-only）是否沿用舊的 label 比對未查。
