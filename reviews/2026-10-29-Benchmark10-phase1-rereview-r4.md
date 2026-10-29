# Benchmark-10 phase 1 + gen1_session — reviewer round 4 targeted check（2026-10-29，commits 93dafc7、d480847）

原文由 claude_2 照 reviewer 回覆存檔（reviewer 唯讀），未刪改。

---

結論：可以合併（通過）

r3 標成「部分」的三項都已修好，修改本身沒有帶進新的 🔴。這是 follow-up round，所以不列新的 🟡／🟢。

沒發現問題

## 三項逐項檢查

| 原項 | 狀態 | 證據 |
|---|---|---|
| `ID_TOKEN` 寬度 | 已修 | `eval/bv10.py:162-163` 規定 S／P／R／RX／PR 為 4 位，M／W 3 位，X／P batch 2 位。我逐一對過 mint 端：X `{i:02d}`（:439）、P batch `{:02d}`（:807）、M `{:03d}`（:1246）、S／P slot `{n:04d}`（:1540）、R／PR `{:04d}`（:1559）、RX `{:04d}`（:1626）、W `{n:03d}`（:2549），寬度全部一致。實測 `M12`、`X1234`、`S12`、`RX12`、`P123`、`R123`、`W12`、`M1234`、`RX00012` 都被拒，minted 形狀都能通過。 |
| relay：reason code 改名 | 已修 | 8 個新 code 都只用到 VOCAB 已有的字（:297、:392、:1040、:1042、:1127、:1292、:2198）。舊名在 repo 的 .py／.md／.sh 裡已經沒有任何引用，只剩 reviews/ 的紀錄。 |
| relay：tripwire 附計數 | 已修 | `tripwire_check` 送出 `refused: tripwire, set: G, dropped: N, rows: M`（:2166-2170），merge 已改呼叫它（:2336）。`test_bv10.py:1006-1017` 從 `main()` 端驗證 stderr 原文，也驗證沒有寫出 relay.json。 |
| relay：ERROR_NAMES | 已修 | 是固定的 tuple（:156-157），`main()` 遇到名單外的例外一律印 `error: other`（:2598）。實測 `RuntimeError` 和自訂 Error 都印成 `other`。 |
| relay：VOCAB 沒放寬 | 確認 | 新增的只有 `tripwire`（:153）和 12 個例外名的小寫形式。`dev-001`、`rpm-3000`、`other: rated`、`unknown: torque`、`mode-8`、`max-T1`、`open-loop`、`kind: keyerror-rpm` 實測都被拒。 |
| relay：AST 測試 | 已修 | `test_bv10.py:982-1004` 掃所有 `Refused(...)`／`SystemExit(...)` 呼叫。測試只比對 `func.id`，所以我另外掃了一次，也算進 Attribute 形式的呼叫：共 58 個，第一個參數全是字串常數或 f-string，唯一例外是 `sys.exit(main())`（:2604）。bv10.py 沒有 `raise <變數>`，也沒有在 `say`／`relay`／`main` 以外的 `print`。 |
| `gen1_session.sh` | 已修 | 主機狀態查一次（:30），結果只有 DONE／RUN:<g>／RUN:none 三種。SSH 失敗就 `exit 1`（:31），不在三種之內的狀態也 `exit 1`（:35）。別的 group 在跑就 `continue`，不 pack、不起第二份（:34）。DONE 不會進 else 分支，:62 立刻 break 去下載（:37-38）。hook 也移進 else，只在真的要啟動時才跑（:42）。用 r3 的情境走一次：group 1 在跑時重跑，G=0 判為 DONE 只下載，G=1 判為 RUN:1 只監看，不會再上傳或起第二份 job。我在 scratchpad 用假的 `gpu_gen1.sh` 實測過遠端那段 pgrep／awk：`bash …` 和 `/usr/bin/bash …` 兩種 cmdline 都抓得到，對 group 0 和 1 都回 `RUN:1`，`$S=boot` 不會配到 `boot1`，SSH 遠端那層 `bash -c` 自己的 cmdline 被錨點排除。 |

## 不在本輪範圍的觀察

以下都是這次修改之前就有的行為，不算 finding，也不擋 phase 2（phase 2 是 bv10 的 drop／mark，和 gen1 無關）：
- `gen1_session.sh:55` 是啟動後 30 秒的存活檢查，SSH 回 255 時仍會被當成「job 沒在跑」，於是設 `JOBFAIL`。這時如果 tunnel 剛好恢復，:75 的 cleanup 會刪掉還在跑的 job 的 `~/rag`。r3 提的 fail-open 指的是 :30 那一處，已經修了。
- pgrep 的 regex 限定 `$S`。如果別的 session 的 job 還留在主機上跑，換 session 重跑時偵測不到它。這次的需求只要求同一個 session，符合需求。
- `done/group$G` 不分 session。上一輪 cleanup 沒跑完時，換 session 會把舊的 marker 當成 DONE，只下載不啟動。phase 層的 `done/<p>` 本來就有同樣的問題。

## 測試

`.venv/bin/python -m unittest test_bv10 test_sealed_guards test_gen1_host test_gen1` 跑了 153 個，全部 OK。

需上機確認：
- 實際的 AWS 主機上，systemd-run unit 的 cmdline 是不是 `/usr/bin/bash gpu_gen1.sh <S> <G> <deadline>`，也就是 awk `$5` 會不會真的取到 group。

未檢查：gen10.py 和所有 sealed 檔（依規定不開）；`bv2`／`benchmark`／`lookup` 拋出的 SystemExit 文字（執行時會經過 `relay_ok`，不過就 withheld，屬 fail-closed，但 AST 測試沒涵蓋）；host 上的實際行為；deploy/ 未 commit 的修改。我只在 scratchpad 寫過檔：`/data/tmp/claude-1000/-data-Dexmart-rag/df4e50a7-2a0f-426c-ae92-5a8d78e39878/scratchpad/probe4.py` 和 `/data/tmp/claude-1000/-data-Dexmart-rag/df4e50a7-2a0f-426c-ae92-5a8d78e39878/scratchpad/sim/gpu_gen1.sh`。
