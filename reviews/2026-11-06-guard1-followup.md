# Follow-up review: Guard-1 (post-demo branch, uncommitted, after guard1_fix3) — reviewer agent, 2026-11-06

結論：有阻擋問題

上一輪：
- 🔴1 chain（graph1.py:463-500）部分修正。閃燈鏈恢復同 HEAD（EV 閃 3 下 8 筆 alarm:3；rd-004 4；rd-019 7）；rd-018 鏈無 alarm/blink。rd-012、g4d-001（8→6）、g4d-005（8→2）少的是經 protection/meaning 連到的 alarm（brief 要擋）。仍 8→0：rd-013（EVDR 02-14／Inhibit）——被拿掉的 `signal:SERVOON related_param param:02-14` 與 SERVOON state_effect 正是預期答案「需確認 SERVO-ON 輸入 ON」所需；問題只連到 param、src 是 signal，照 B3 字面規則被排除。規格與結果不一致，交 PM／Fable。
- 🔴2 ARM（reason.py:67-74）部分修正：上一輪 6 個負例都回 None；rd-035 →(12, 0.4)、rd-036 →(6, 0.25)。
- 🟡 hex（graph1.py:327）已修（each、beach、24h、12h）。剩「BVP 運轉 100h／1000h 後出現 Overload」少 alarm:2；1000h 也是真實 object id，有歧義，不阻擋。
- 🟢「N 號」（graph1.py:338-342）部分修正：「3 號腳位」「1 號軸」不連；「1 號軸跳 2 號警報」只連 alarm:2。新問題：「BVP 第 3 號警報是什麼」HEAD 連 alarm:3，現在不連——「第」排除先於「警報」檢查。改：後面沒有警報／異警時才套「第」排除。

測試未放寬：test_graph1.py 對 HEAD 只新增；EV、chain-order、distance 測試同 HEAD。test_reason1.py 2 案例由不算改為要算（「0.2 m 的力臂」「力臂需要工程師確認後才決定為 0.2 m」），屬 B3 要求。122 passed、289 subtests。

| 嚴重度 | 位置 | 問題 | 失敗情境 | 建議 |
|---|---|---|---|---|
| 🔴 必修 | reason.py:67-74（`_ARM_GAP`、`ARM`）；:583 同 regex | 30 字視窗不跨標點和數字，但跨空白和文字；句中有「不知道」類字時，客人沒給的長度仍被當力臂。 | 「負載 5 kg，臂長還沒決定 馬達法蘭 60 mm」→(5, 0.06)；「負載 5 kg 馬達法蘭 60 mm 力臂還不知道」→(5, 0.06)；「負載 8 kg，馬達軸徑 14 mm 的 arm 長度未知」→(8, 0.014)。HEAD 皆 None。會產生力矩行並跳過 retrieve_reasoning、關 thinking（:1215、:1271）。 | 不縮小 30 字；間隔內或標籤後緊接未知／不知／還沒／多少／待定／unknown／TBD／？／? 就不算命中；不擋「決定」或單獨「待」。三題加負例。 |

需上機確認：配對來源由 toks 改為 direct_codes，拿掉 signal:X0–X5 端子事實：rd-005（8→3）、rd-006（8→3）、g3d-012、g3d-015（8→3）、g3d-016（8→5）、g4d-006（8→5）。預期答案所需事實仍在，C1 才知道影響。
未檢查：dev_g5、sheet、封存、GPU 回覆、offline graph-only 分數、demo/、eval/verdict_cache.py。
Scripts: /data/tmp/claude-1000/-data-Dexmart-rag/db5f6176-db32-48f9-b137-b96ef6262211/scratchpad/r3/{chk5.py,arm2.py,lk.py}
