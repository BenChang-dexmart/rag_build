# Benchmark-10 phase 1 — code review (`reviewer` agent, 2026-10-29)

Scope: eval/bv10.py, test_bv10.py, test_sealed_guards.py, gen1_sets.py, gen1_sealed.py, sealed_replay.py, gen1_host.py, gen1.py, gen1_readiness.py, gpu_gen1.sh, pipeline.py, test_gen1_host.py, and the sealed bv10/gen10.py (briefs). Snapshot 16:25 (bv10.py sha256 prefix 5796784f…). Everything was fixed after the review; the fixes and their regression tests are listed in the Benchmark-10 Result (MILESTONES). The verdict and findings below are the reviewer's own text.

---

結論：有阻擋問題

整體情況：照目前的程式，phase 2 封存不了任何一個 set。有四個 🔴，其中三個會讓 run 直接卡住。pdf_batches 那一個則會讓數字默默出錯，F-only 的 pilot 也抓不到。

| 嚴重度 | 位置 | 問題 | 失敗情境 | 建議 |
|---|---|---|---|---|
| 🔴 必修 | eval/bv10.py:767-768 | `pdfs = {documents[i]["doc_id"]: p for i, p in enumerate(corpus_pdfs())}` 用「過濾後清單」的 index 去對「未過濾的 documents」 | 我實際跑過：結果是 `{'canopen': 'PJI78-…pdf'}`，mit 沒有 PDF。每個 canopen lookup fact 都被送去讀 PJI78 的頁面，mit 的 `pdf` 是 None。幾乎所有 lookup fact 都會被判 `excluded:*`，還記成 Lookup-1 finding，等於假造 finding。lookup stratum 和 ruling 8 會變成空的。pilot 抓不到：lookup 可用數變 0 後，pilot 自動改抽 prose | 改用 `{d["doc_id"]: ROOT/d["source_pdf"] for d in docs if d.get("is_current") and d.get("enabled", True)}`，並補一個測試 |
| 🔴 必修 | eval/bv10.py:1068-1070，搭配 gen10.py:310/320/330 | 只要有 canary 沒有 decision，`canary_judge` 就當成判錯。但 recheck、topic、neardup 的 brief 要 agent「只列要 drop 的 id」 | agent 照 brief 做，neg canary 就沒有 decision，整個 batch 被 void。fresh agent 重跑還是一樣，第二次就 `stopped`。結果每個 compare batch 都停掉，merge 一直報 `step_markers_missing`。測試 :286 自己替 neg 寫了 `{"action":"keep"}`，所以沒測到這個情況 | 擇一：canary 沒列出就視為 keep/different；或改 brief，要求列出每個 id |
| 🔴 必修 | eval/bv10.py:2291 | `{"id": r.pop("mid"), **r}`：canary body 裡的 `id` 會蓋掉 cid。canary brief（gen10:259）要求寫齊 12 個欄位，其中就有 `id` | agent 看到的是 body 裡的 id，decision 也用這個 id，judge 用 cid 查不到，batch 一定 void。如果 body 的 id 剛好等於某個真實 draft id，那個 drop 還會套到真實的題目上 | 在 `canary_register` 剝掉 body 的 `id`（`mid` 也一起剝） |
| 🔴 必修 | eval/bv10.py:2138-2145，搭配 2006-2022 | `merge` 會呼叫 `cmd_reconcile(full_manifest)`，而它檢查的是三個 set 全部的 slot | 先 merge F 時，G 和 I 還活著的 slot 都沒有 disposition，結果 `refused: reconcile`。換成先 merge G 或 I 也一樣，三個 set 都封存不了。pilot 只有 F，所以抓不到。要修只能在 run 中途 unlock 改工具，這違反 6f | merge 時只 reconcile 該 set 的 slot；或三個 set 一次 merge |
| 🔴 必修 | eval/bv10.py:862、1394、1125，搭配 gen10.py:224 | I-ABSTAIN 的 `key` 是 proposer 照列上寫法填的字串（例如 `"6040h"`），lookup fact 的 key 則是 `[kind,type,lo,sub_lo]` | `candidate_refs` 會對字串 key 呼叫 `written_forms(key[1], key[2])`。我跑過，str 參數會丟 TypeError，所以 mark-batches 直接 crash。就算繞過去，`assign` 裡的 `tuple("6040h")` 也對不上 fact key，F 和 I-ABSTAIN 會共用同一個 key，違反 7c | `gate-add` 時用 key 的寫法反查 lookup key tuple，查不到就拒收 |
| 🟡 應修 | eval/bv10.py:1546-1552、1590 | `draw_reserve` 和 `cmd_spare` 都不檢查 key、section 或 cell cap | reserve 大多是主抽籤時「key 已被用掉」而跳過的同 key 兄弟 fact（每個 key 約 2.5 個 fact）。第一次替補很可能抽到某個已指派 key 的兄弟，結果兩個 F row 同一個 key，或 F 和 I-COND 共用 key。這是靜默違反 7c | 抽籤時套用同一組 cap，並以目前仍 live 的 slot 為準 |
| 🟡 應修 | eval/bv10.py:1948 | `tripwire()` 沒有任何 command 呼叫 | step 8 drop 超過 20% 時不會停（item 10），marking 失敗也照樣 merge，沒有任何訊號 | 在 `cmd_apply`（recheck）或 `merge` 裡呼叫並 refuse |
| 🟡 應修 | eval/bv10.py:83-85 | `STEPS["G"]` 不包含 `topic` | G 的 CLARIFY/ABSTAIN 沒跑 topic 比對也能 merge，item 15 的 topic 取消資格沒有被強制 | G 的 clarify/abstain/trap-ABSTAIN 也要求 `topic` marker |
| 🟡 應修 | eval/bv10.py:1340-1343，搭配 1371-1374 | `avail["pji"]` 和 `avail["pji-pass"]` 是同一份清單，`allocate` 卻從 `rest` 扣掉整份 pji 數量 | PJI fact 有 50 個時：pji-pass 拿走 18 個，F pji 實際只有 32 個，但 `rest` 被扣了 50。cond/prose/table-gap 因此少分 18 個 slot，F 總數靜默低於 ⌈280/0.85⌉ | 改用 `avail["pji"] - out["pji-pass"]` |
| 🟡 應修 | eval/bv10.py:1203-1205，搭配 1226-1228、2267-2269 | `third_marker=True` 之後，A/B 都 UNUSED 的 item 被算成 `unmarked`，而 marker C 的輸入和 prior 只收 `assignable` | false-UNUSED 超過 10% 時，marker C 拿到 0 個 item，永遠沒有東西可標，所有 item 都卡在 unmarked，assign 抽不到任何題 | C 的輸入改成「A、B 都 UNUSED，且沒有 USED/RESERVED」 |
| 🟡 應修 | eval/bv10.py:1890-1892，搭配 2015-2022 | 判成 `unsettled` 的 slot 沒有 terminal disposition，也沒有任何 command 能把它轉成 dropped（apply 拒收非 live 的題，undrop 只收 dropped） | adjudicator brief 允許回 "unsettled"（gen10:298），回了之後 reconcile 永遠失敗 | 讓 unsettled 寫成 `dropped`，reason 用 `verify-unsettled` |
| 🟡 應修 | eval/bv10.py:960、524、772 | I-COND 的 `gold()` 永遠是 True，沒有經過 PDF 驗證。值不同的 value fact 拿到的是整個 key 所有列的頁碼，也沒帶條件 | 某個 family 的列有 parser 錯時，I-COND 的 answer_key 照 lookup.jsonl 寫，gold 是循環驗證（FF5）。cond fact 的 verifier 會讀到別的 family 那一列，判成 `wrong-value`，記成假的 Lookup-1 finding（`pdf_verdict` 沒有考慮同 key、同 attribute 的兄弟值） | value fact 改帶自己那幾列的頁碼和 condition；I-COND 要求所有 value fact 都是 gold |
| 🟡 應修 | eval/bv10.py:1500-1505 | `released_reserve` 每次呼叫都依 inv_id 排序重新編 `RX…` | 已經抽走 RX0002 之後，若又釋出一個 inv_id 較小的 item，RX 編號整體位移。`reconcile_slots` 用 slot id 過濾已抽走的列，結果把另一個沒被抽的 item 藏掉，`draw_reserve` 也會跳錯 item | 釋出時把 RX 編號寫進檔案，之後固定不變 |
| 🟡 應修 | eval/bv10.py:1162-1163、1500-1505 | A 標成 RESERVED 的 item，B 不會再標 | 情境：A 只看到 hf8 對應、漏看了某個 dev ref。之後那個 hf8 題被 drop，item 被釋出，光憑 A 一個人的判斷就能抽到，違反 5c 要兩位 marker 都說 UNUSED | 釋出前先送 B 標（或要求 B 已標過） |
| 🟡 應修 | eval/bv10.py:1041、2250-2254 | canary 從 id 外觀就分得出來：真實 item 是 `lf-/pf-/g?-…`（或 `S0001`），canary 是 `c` 加 8 位 hex，欄位數也不同 | agent 可以只把 canary 判對、真實 item 亂標，canary 檢查失效。這是靜默的，也違反 6c 和 register docstring 的「indistinguishable」 | 給 canary 用同樣形狀的假 id，欄位也補齊 |
| 🟡 應修 | eval/bv10.py:155 | `ID_TOKEN` 的 `[a-z]{1,4}\d{0,2}-…` 和 `[A-Z]{1,2}\d{2,4}` 會放過一些屬性字和值 | 我跑過：`items: open-loop`、`id: U32`、`ids: [max-Torque, int-Hello]`、`value: 3000` 都回 True。fact 的值或 data_type 可以經 relay 到達主線程和 agent log（6g） | 收緊 id 形狀，只放行已知前綴；並移除 `value` 這個 label |
| 🟡 應修 | eval/bv10.py:265-272 | `lock` 會重新記錄 hash，不檢查現有的 mismatch，也不需要 dated unlock | run 中途改了工具之後，再跑一次 `bv10.py lock` 就把新 hash 洗白，6f 的「unlock 前一律 refuse」被繞過 | lock 已存在且 hash 有 mismatch 時，未 unlock 就 refuse |
| 🟢 可選 | eval/bv10.py:1569-1570、1591 | spare 抽籤，以及替補「已抽出又 unaskable」的 slot 時，lang/role/doc_form 都是 None（reserve 列本來就沒有這些欄位） | writer 拿到 lang=None，zh:en 交替被打亂 | 抽籤時依序補上 |
| 🟢 可選 | eval/bv10.py:1275-1277 | Gate item 的 `doc_id` 是 None 時，會被加進 `widened` | `sorted` 遇到 None 和 str 混在一起丟 TypeError，recall-apply 失敗 | 改用 scope，或略過 None |
| 🟢 可選 | eval/bv10.py:1961 | `jaccard` 讀的 `pool.json` 只在 `pool` 之後才存在 | 先跑 neardup/jaccard 時，合格的 hf8 不在比對範圍內（違反 10.9） | jaccard 時改用暫定合格名單（hf8 中尚未被 drop 的） |

呼叫方點名要查的項目，檢查結果如下：
- **marker B 收到 `prior[i]["A"]` 字串**：運作正確。
- **USED 優先於 RESERVED**：正確。
- **`gen1_sealed.ALLOWED`**：恰好只豁免 `bv10/gen10.py` 和 `bv10/plan.json`，`pilot/plan.json`、`pilot_plan.json` 都不在豁免內。
- **hf8 綁定**：`hf8_check` 在 refs、pool、sealed_replay v7b、freeze part 2 都會檢查。
- **Gate-2 算式**：bv10 和 gen1 的 `gate2_rule` 都符合 item 17（E≥10 → N13>0 或 L>min(2,⌊C_b/20⌋) → B≥L+3）。gen1 的 `gate2_report` 目前只收 part A 的 rows，N13 pool 要等 Generation-1 改 caller。
- **測試**：pytest test_bv10.py 加 test_sealed_guards.py：54 passed。上面所有問題這兩組測試都沒涵蓋：沒有端到端 merge 測試，沒有 pdf_batches 測試，assign 測試只用 list 型 key。

未檢查：
- 審查期間檔案仍在被修改：gen1.py 的 diff 從 26 行長到 97 行，test_gen1.py 是新出現的修改。本報告依據 16:25 的快照：bv10.py sha256 前綴 5796784f…、gen1.py ef44af5a…、test_bv10.py 53811408…、gen1_sets.py c4423853…。之後的變更沒有審。
- test_gen1.py（呼叫方沒有點名）。
- gen10.py 只讀了 marker、audit、canary、writer、verifier、adjudicator、比對類、I-ABSTAIN 的 brief，其餘 brief 沒讀。
- bv2 helper 的內部實作（`_live8`、`provenance_problems`、`jaccard_pairs`）。
- Generation-1 在 `gate2_report` 之外的其他 consumer。
- 實際 agent 行為與 phase 2 的真實資料。
