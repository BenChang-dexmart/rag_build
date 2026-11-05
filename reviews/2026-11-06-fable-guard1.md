# Fable 決定：Guard-1 卡關（2026-11-06）

依據：`reviews/2026-11-06-fable-next-steps.md` B3／Guard-1、`reviews/2026-11-06-guard1*.md`、`docs/briefs/2026-11-06/guard1*.md|.out`、工作樹 diff（graph1.py、reason.py、test_*.py）、`docs/MILESTONES.md` Graph-2 第 2 項鏈形狀。自己在暫存區用 HEAD 版 graph1 與工作樹版比對 109 題（ai_dev 48＋dev_g3 30＋dev_g4 30＋EV 閃 3 下）的鏈前提，並測 18 句力臂例句；沒讀封存題與 sheet_dev。

## 結論

1. **B3(c)「鏈前提 src 類別須與問題連到的實體類別一致」是錯的規則，撤回。** 它只為了 rd-018 一題，卻動到 12 題在 g2i 已通過的鏈（rd-002／005／006／012／013、g3d-008／012／015／016、g4d-001／005／006），rd-013 更是把預期答案需要的 SERVO-ON 前提整條清掉（8→0）。兩輪修補（linked_kinds、diagnostic_nodes）都是在補這條規則的洞。
2. rd-018 的真正機制：問題裡的「overload」字配到描述節點（`meaning:overload`、原文節點「Over load」），HEAD 的配對規則再把這些節點所屬的 alarm:2 升格進鏈。**只要「描述節點不能把警報碼帶進鏈」這一條，就能用 HEAD 的 chain 程式修好 rd-018，其餘 108 題鏈前提逐條與 HEAD 相同**（已驗證）。
3. ARM 🔴 用 reviewer 建議的「未知字」規則就夠：9 個負例全部不算、9 個正例（含 rd-035／036、test_reason1 新要求的 2 句）全對（已驗證）。
4. 「第 N 號警報」照 reviewer 改；100h／1000h 不改（1000h 是真實 object id，沒有量到的失敗）。
5. 這輪不再送 reviewer；PM 用兩個確定性檢查把關後直接進 C1 GPU 量測。

## 證據

| 項目 | HEAD | 工作樹（fix3） | 建議規則 |
|---|---|---|---|
| rd-018 alarm/blink 前提 | 3 | 0 | 0 |
| rd-013 前提（含 SERVOON→02-14） | 8 | 0 | 8（同 HEAD） |
| rd-005／006、g3d-012／015／016 | 8 | 3 | 8（同 HEAD） |
| rd-012、g4d-001 | 8 | 6 | 8（同 HEAD） |
| g4d-005 | 8 | 2 | 8（同 HEAD） |
| g4d-006 | 8 | 5 | 8（同 HEAD） |
| 109 題鏈前提與 HEAD 逐條相同 | — | 97/109 | 108/109（只差 rd-018） |
| EV 閃 3 下、rd-004、rd-019 | 8／4／7 | 同 | 同 |

力臂 18 句（`/data/tmp/claude-1000/-data-Dexmart-rag/db5f6176-db32-48f9-b137-b96ef6262211/scratchpad/fable_g1/arm3.py`）：負例 9/9 回 None、正例 9/9 數值正確。鏈比對腳本：同目錄 `exp.py`（參數：暫存目錄、允許配對的 key 前綴、題號或 ALL），輸出 `allow_b.txt`。

g2i 判決：ai_dev 25/26、dev_g3 28/30、dev_g4 28/30——上表「8→3／8→0」的題都在通過名單裡，沒有量到的收益，只有退步風險。

## 下一步

| 誰 | 做什麼 | 怎麼量 | 何時改變方向 |
|---|---|---|---|
| Codex dev（6.1-sol high） | 照下方 brief：chain 回到 HEAD 程式＋配對來源限制；ARM 加未知字排除；「第 N 號警報」修；刪掉 linked_kinds／diagnostic_nodes 與對應測試 | pytest 全過；PM 跑 `exp.py … ALL`：NOW 欄只有 rd-018 `same_as_HEAD=False`；`arm3.py` 的 18 句改成測試 | 比對有第二題不同 → 退回 Codex，不上 GPU |
| PM | 不送第三次 review（預算用完，且本輪是縮小 diff，不是新邏輯）；兩個檢查過就排 C1 | C1：ai_dev、dev_g3、dev_g4、dev_g5、dev150、sheet，GRAPHR 開／關；封存 g1／g2 一次。照 B1 判決規則（同文沿用、事實錯誤二次確認） | ai_dev 推論 < 25/26、sizing < 2/2、或兩次確認的事實錯誤 > 0 → 送 reviewer 一次，逐題看鏈前提與 HEAD 的差 |
| PM | 離線先報 `offline_check.py` 數字（預期 17/26、15/26 不變） | — | 下降 → 不上 GPU |

### Codex brief（PM 存成 `docs/briefs/2026-11-06/guard1_fix4.md`）

```
# Codex fix round 4: Guard-1 — shrink the chain change back to HEAD + one pairing rule (worktree /data/Dexmart/rag-post, branch post-demo)
Same rules as guard1.md (no commit, no sealed files, no demo/, no mvp4.py, no index rebuild). Fable decision: reviews/2026-11-06-fable-guard1.md.

1. graph1.chain: restore the HEAD body (`git show HEAD:graph1.py`, function chain) — remove linked_kinds, node_kind, direct_codes, diagnostic_nodes and the `node_kind(...) in linked_kinds` filter. Keep ONLY this change to the two HEAD pairing lines: a code (alarm/blink/signal) is promoted into linked_codes only when the question-linked node it shares the fact with has a key prefix in
   PAIR_KINDS = {'alarm','blink','signal','param','protection','protocol','object','bit','exception','function','behaviour','state','condition'}.
   Use the raw key prefix (key.split(':',1)[0]), exactly as HEAD compares codes — NOT _normalize_kind (it maps function→meaning). Nodes with prefix meaning/cause/check/reset or no ':' (raw-text nodes such as 'Over load') never promote a code. Everything else in chain (frontier walk, `src not in linked_codes` skip, ordering, reset slot) stays HEAD.
2. graph1.link: keep the hex guard, alarm_wording rule and numbered_alarms from the working tree. Fix 「第 N 號警報」: apply the 第-exclusion only when 警報/異警 does not follow the number (「BVP 第 3 號警報是什麼」 → alarm:3; 「3 號腳位」「1 號軸」 still no alarm). 100h/1000h: leave as is.
3. reason.py ARM: keep _ARM_LABEL, _ARM_LENGTH and the 30-char window in both directions; add an unknown-word class UNK = 未知|不知|還沒|尚未|多少|待定|unknown|tbd|?|？ and (a) the gap between label and length must not contain UNK, (b) the label must not be followed within 8 non-punctuation non-digit characters by UNK. Reference regex that passed 18/18: /data/tmp/claude-1000/-data-Dexmart-rag/db5f6176-db32-48f9-b137-b96ef6262211/scratchpad/fable_g1/arm3.py (copy the construction, do not import the script). Line 583 uses the same ARM object; no other change.
4. Tests: replace test_chain_keeps_paired_alarm_and_forward_diagnostic_steps and test_chain_pairs_direct_blink_or_signal_but_not_meaning_or_protection with one test on the synthetic graph: pairing through param/protection/function/state promotes the code, pairing through meaning/cause/raw-text does not. Keep test_modbus_dev_question_keeps_zero_alarm_or_blink_premises and the hex/alarm-wording tests. Add the 18 arm sentences from arm3.py (9 None, 9 values) and the 「第 3 號警報」 case. Do not weaken any HEAD test.
5. Run: PYTHONPATH=/data/Dexmart/rag/.venv/lib/python3.14/site-packages DEXRAG_MVP=3 python3 -m pytest -q test_reason1.py test_graph1.py; DEXRAG_MVP=3 python3 eval/graph1/offline_check.py (expect 17/26, 15/26 unchanged); and python3 /data/tmp/claude-1000/-data-Dexmart-rag/db5f6176-db32-48f9-b137-b96ef6262211/scratchpad/fable_g1/exp.py <that dir> alarm,blink,signal,param,protection,protocol,object,bit,exception,function,behaviour,state,condition ALL | grep -c "NOW.*same_as_HEAD=False" — must print 1 (rd-018 only).
Report: diff stat (expect graph1.py chain diff ≈ 5 lines vs HEAD), test totals, the three numbers above, every test removed/changed and why.
```

## 規格修改（Fable 2026-11-06；門檻與通過規則未動）

1. `reviews/2026-11-06-fable-next-steps.md` B3(a) 第三句「鏈前提的 src 類別須與問題連到的實體類別一致」**撤回**，改為：「警報／閃燈／訊號碼只能經由問題連到的實體、功能或狀態節點（alarm、blink、signal、param、protection、protocol、object、bit、exception、function、behaviour、state、condition，以 key 前綴判斷）配對進鏈；經由描述節點（meaning、cause、check、reset、無前綴原文）配對不算。鏈的其餘走法與 Graph-2 第 2 項相同。」理由：原句在 109 題上改動 12 題已通過的鏈、rd-013 前提 8→0；新句只改 rd-018，其餘逐條同 HEAD。
2. B3(b) 力臂補一句：「標籤與長度之間、或標籤後 8 字內出現未知／不知／還沒／尚未／多少／待定／unknown／TBD／問號，不算客人給的力臂。」理由：reviewer 兩輪共 9 個負例全是這一類；30 字視窗保留（rd-036 需要後置標籤）。
3. Guard-1 範圍加註：「100h／1000h 這類時數寫法與 object id 同形，不處理，列已知限制。」理由：沒有量到的失敗，1000h 是真實 id。
4. Guard-1 流程：「第 4 輪不送 reviewer；以 109 題鏈前提比對（只准 rd-018 不同）與 18 句力臂測試代替；C1 結果未達 Guard-1 草案門檻才再審。」理由：審核預算用完；本輪是把 diff 縮回 HEAD，不是新邏輯，確定性比對比第三次人審更能證明「其餘不變」。

## 要操作員決定的事

無新門檻問題。提醒：Guard-1 過關門檻仍是 `fable-next-steps.md` 的「提案」（ai_dev 推論 ≥ 25/26、事實錯誤 0 兩次確認、sizing 2/2、dev_g3／dev_g4 不低於 g2i−1、dev150 退步 0、封存 g1 該答沒答 ≤ 3、事實錯誤 ≤ 1），C1 開機前請操作員一句核准或改數字。
