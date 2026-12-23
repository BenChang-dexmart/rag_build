# C 列號設計 階段審查（rag-reviewer） — 2026-12-16（審核原文）

審查對象：`/data/tmp/dx/cand3` 未提交修改（基底 78602c3）。

結論：有條件通過（conditional PASS）——沒有 🔴，3 個 🟡；CPU 關卡成立，可以開 GPU 第 3 場，但 🟡1 建議開機前先決定。
審核範圍：C-rownum；`/data/tmp/dx/cand3`（`mvp4.py`、`infer_scope.py`、`demo/server.py`、`gpu_flow1.sh`、`flow1s2_launch.sh`、`eval/c_rownum/`、`eval/run3/`、`eval/s1_same/`）

需求核對

| # | 需求 | 狀態 | 證據 |
|---|---|---|---|
| 1 | CPU 上限 ≥95 % | ✅ | 重算 184／191＝96.3 %，分母與第 2 場相同（164＋20＋7），沒有排除任何類別 |
| 2 | 丟棄算進分母 | ⚠️ | 見 🟡3 |
| 3 | 首格綁定、列號在列首 | ✅ | rq-040 錯一格、np-013 借鄰列都被丟棄 |
| 4 | C 優先、W1 退回 | ✅ | 重跑 `fallback.py`：188／195 |
| 5 | 開關關＝cand2 逐字相同 | ⚠️ | 見 🟡2 |
| 6 | 第 3 場量得到規則 3 | ⚠️ | 比例與 p95 由 `assemble3.py` 算；其餘靠盲評，評審量未排 |

發現

| 嚴重度 | 位置 | 問題 | 失敗情境 | 建議方向 |
|---|---|---|---|---|
| 🟡1 | `mvp4.py` `row_fact` 欄名檢查 | 無表頭或首列被當表頭的表，`columns` 必須是 `[]`，否則整條丟棄，不退回 W1 | ls-003：段落顯示 `[R95] \| ① \| 產品別 \|…` 後接分隔線，像表頭；模型寫 `columns:["產品別"]` → 丟棄 → 拒答。191 個目標有 13 個在這類表（dev_list 12），95 % 只容許漏 9 個 | 這類表的欄名只記錄不丟棄，或開機前裁決 |
| 🟡2 | `infer_scope.py` S1 修正 | 不受 `DEXRAG_ROWNUM` 控制，「開關關＝cand2」只在 fact 路徑成立 | 開關未設時 63 個 S1 列有 8 列與第 2 場不同：np-024／026／029 由作答變反問，np-022／023／025／027、mvp3-252 換文字。實作報告寫 9 列，證據檔只有 8 | 規格改寫「開關關」定義；這 8 題不算進 C 的新增錯誤 |
| 🟡3 | `eval/run3/assemble3.py` `table_facts` | 列號事實因 passage 超出範圍被丟棄時沒有 `row_tag`，不進分母 | 模擬 passage＝99 → 計數為空，比例偏高（預期少見） | 補進分母 |

獨立驗證
- `py_compile` 7 檔 → 通過。
- `pytest`（無 torch）56 passed、6 skipped；`test_job.py` 82 passed；用專案 venv 跑 `unittest`（server、s1_gate、oneseries）52 OK。
- 重跑 `coverage.py`、`fallback.py`、`offcheck.py`、`s1_replay.py` → 列號檔、fallback、OFF、S1 重放與存檔 `cmp` 相同；OFF 727／729 等於第 2 場回覆（不符的是既有的 dp-024、ds2-004）。
- 模擬完美模型走 `mvp4.answer`（ON）→ 191 個目標都有列號且被接受印出，184 個唯一。
- 10,999 條有列號的列 → 格子與來源列不符 0、超出段落頁範圍 0；np-013 跨頁接合（754＋760、755＋761）正確。

範圍檢查：S1 修正與 S5 start 修正不在 C 規格內；TASKS 第 34 行記載 PM 要求併入，PLAN 9.16 卻寫 backlog。

需操作員決定：
- S1 修正是否留在本候選，以及「開關關」的定義。
- OFF 用另一次開機時，「新增確認事實錯誤」怎麼判；TASKS 自己列為開機前要寫進規格，目前還沒寫。
- 511 題盲評量與評審人選。
- 無表頭表的欄名規則（規格沒定）。

未檢查：
- vLLM 對 `anyOf` schema 的實際行為：CPU 驗不了，若被拒絕整場作廢。建議第一列 dev_rowq 跑完先看 `llm_raw`，不對就停機。
- cand2 那一側的 `off_cand2.jsonl` 沒有重產，用的是實作者存檔。
- 模型選列正確率、GPU 延遲、S5 修正、全套測試。
- 沒有讀任何封存題。

暫存輸出在 `/data/tmp/rr-crownum.4Jap/`。
