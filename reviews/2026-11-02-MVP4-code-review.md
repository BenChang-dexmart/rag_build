# MVP-4 code review (reviewer agent, 2026-11-02)

Scope: `mvp4.py`, `gpu_mvp4.sh`, `mvp4_prompts/*.txt`, `mvp3_gpu.py` diff (t48_lanes, CODE list). Verbatim report below.

結論：需要修改

| 嚴重度 | 位置 | 問題 | 失敗情境 | 建議 |
|---|---|---|---|---|
| 🟡 應修 | /data/Dexmart/rag/mvp4.py:42 | `NUM_RX` 的 hex 分支 `[0-9A-Fa-f]+h\b` 前面沒有邊界，也沒要求數字開頭，所以英文單字會被當成數字。另外 `\b` 遇到後面接 CJK 字會失敗。 | 實測 `findall`：`"Set each axis"`→`['each']`，`"Each input"`→`['Each']`，`"which is such"`→`['ch','ch']`，`"設定6040h為控制字"`→`['6040']`，`"6040h（Controlword）"`→`['6040h']`。實測 `check()` 兩例：(1) claim `"Each axis uses this value."`，quote `"The value applies to each axis."`，結果 `numbers not in quote: ['Each']`；(2) claim `"用物件6040h控制。"`，quote `"物件 6040h（Controlword）控制狀態。"`，結果 `numbers not in quote: ['6040']`。dev 150 題裡英文有 75 題，正確的 claim 會被大量丟掉變成 abstain，answered 率和 decision 23.3 的 (model, k) 挑選都會失真。 | 改成 `r"(?<![0-9A-Za-z])\d[0-9A-Fa-f]*h(?![0-9A-Za-z])\|\d+(?:\.\d+)?"`。已實測：`each`/`which` 變成 `[]`；`6040h為`→`['6040h']`；`60FFh`、`A1`→`['1']`、`2000h.01` 都正確。demo 加一條英文 "Each" 和一條 `6040h為`。 |
| 🟡 應修 | /data/Dexmart/rag/mvp4.py:100 | 數字檢查用的是原始 `claim["quote"]`。line 97 的 `ws()` 已經把 corpus note 去掉，但這裡比對的仍含 note。 | chunk text 是 `額定 48V [手冊不一致：p3 印 24V]`，quote 取整行，claim 寫 `額定 24V。`。實測 `check()` 回傳 `('ev-um', 19)`，claim 被保留。被引用的頁面上並沒有印 24V，按 decision 23 算錯誤。chunks 裡有 296 個帶數字的 note。 | `NUM_RX.findall(claim["quote"])` 改成 `NUM_RX.findall(quote)`（用正規化後的 quote）。 |
| 🟢 可選 | /data/Dexmart/rag/gpu_mvp4.sh:12-13 | 子行程 `gpu_mvp3.sh` 的 `mvp3.log` 是 gpu_boot.sh 裡 `exec > >(tee "$LOG")` 寫的。bash 結束時不會等 process substitution，而 line 13 在 `bash gpu_mvp3.sh` 一返回就 grep 這個檔。 | 主機負載高時，子 bash 已經結束，但它的 tee 還沒把 `== MVP3 OK` 寫進 mvp3.log。grep 落空，印出 `MVP4 STOPPED`，三個 LLM 都沒跑，整個 session 白費。gpu_mvp3.sh 永遠 exit 0，exit code 不能拿來代替這個 grep。 | 改成 `bash gpu_mvp3.sh "$DEADLINE" \| tee gpu_job/out/mvp3_outer.log`，再 grep 這個由 pipeline 寫、bash 會等它結束的檔；或者在 grep 前 `sleep 2`。 |
| 🟢 可選 | /data/Dexmart/rag/mvp4.py:136-144 | 有一個模型的輸出不完整，整個 `answers()` 就會中止；沒有輸出檔的模型則會被直接跳過，不留任何訊息。 | 三個模型共用同一個 deadline，qwen3.6-27b 最後一個跑。它停在 deadline（`left>0`）時，第一個缺的 key 觸發 `sys.exit`，已經跑完的 gemma 和 qwen3-14b 也拿不到任何 rows。反過來，某個模型完全沒跑時，pick 只比較兩個候選，畫面上不會說明。 | 某模型有缺 key 時印出該模型和缺的數量，然後跳過它；沒有輸出檔時也印一行。 |

其他已查證、沒有問題的項目：
- `demo` 通過。`requests` 寫出 816 行：3 模型 × 2 k × 136 題，另有 14 題 clarify，合計 150 題。
- key 都唯一，每個 request 至少 6 個 chunk。
- 最大 prompt 29502 字元；byte 上界 32164，內容大部分是 ASCII，實際 token 數遠低於 32768。
- 所有 doc_id 在 `corpus_v3/src` 都有檔案，沒有 chunk 的 `pages` 是空的。
- 頁碼歸屬：把 chunk 的每一行（26879 行）都當成 quote 測試，只有 3 行找不到頁、退回 `pages[0]`，都在 `bvp-com-zh…s006:c000` p.5。
- pack 規則不會擋 `gpu_mvp4.sh` 和 `mvp4_prompts/*.txt`。
- `merge` 的路徑白名單涵蓋 tar 的全部內容。
- `t48_lanes` 的抽取沒有改變 `evaluate()` 的邏輯。

需上機確認：
- vLLM 0.32 structured outputs（auto backend）能否接受 integer `"minimum": 1`（mvp4.py:36）。repo 裡只有 generate.py:57 用過，沒有它在主機上跑過的紀錄。`check()` 已經擋掉超出範圍的 passage，所以拿掉 `minimum` 也不會有損失。
- `--max-len 32768`（gpu_mvp4.sh:21）是否不超過各模型的 `max_position_embeddings`，以及 qwen3.6-27b 在 util 0.90 下 KV cache 能否容納一個 32768 長度的序列。本機 `/data/hf-cache` 沒有這三個模型的 config。
- `MAX_TOKENS 1200` 夠不夠用：最壞情況是 4 個各 300 字的中文 quote 加 claim text 和 JSON，可能超過 1200 token。被截斷就是無效 JSON，整題會 abstain（`parse_failed`）。實際會不會超過取決於 tokenizer 的字元/token 比。

未檢查：主機上 vLLM/GPU 的實際行為；docs/COLLABORATION.md decision 23 的全文（只讀了 MILESTONES MVP-4 節）；gpu.py、retrieve.py 的 `Reranked`/`stored_scorer` 內部；/data/mvp3-sealed/（依指示沒開）。

## Fix (claude_2, 2026-11-02)

All four fixed: NUM_RX as suggested (demo cases added: English "Each", `6040h為`, a noted quote); numbers checked on the note-stripped quote; gpu_mvp4.sh greps a pipe-written `mvp3_outer.log`; answers() skips a model with missing outputs and says so. Also: `minimum` removed from the schema, MAX_TOKENS 1200 → 2000. The qwen3-14b / qwen3.6-27b context limit (32768) is checked on the host; a failure there is per model and does not stop the others.
