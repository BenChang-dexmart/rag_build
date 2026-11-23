# 驗收 GPU 場（Gate-2）執行紀錄 2026-11-24

## 版本
- 跑的 commit：`4219575`（`6925159` 之後只多了文件 `4436705` 與量測工具 `4219575`）。`git diff --stat 6925159 4219575` 只動到 `docs/TASKS.md`、`eval/flow1/{matrix.py,gate2_inputs.py,test_*.py}`、`flow1s2_launch.sh`、`gpu_flow1.sh`。引擎檔 130 個都不在其中，manifest 的 engine 雜湊與 6925159 相同。
- 語料資料：在 HEAD 語料上重切 `index_mvp3` 後，chunks 與現有的逐位元相同。sha256 `8c1d9e360936538550d0fb26fa47b433161673df373aa88e2b1b80799e5d0229`，共 1874 段，blocks 也相同。`index/spec_v3.jsonl` 在 HEAD 重建後也逐位元相同。index proof 不用改。
- 環境變數（provenance）：`DEXRAG_MVP=3 DEXRAG_ROUTE=rule DEXRAG_TWIN=0`。`DEXRAG_TRUTH1`、`DEXRAG_INFER_PRODUCT`、`DEXRAG_REASON_THINK` 都沒設。
- 封存題 sha256（provenance）：Gate-2 facts `102a33bc`、simple `11a9c40f`、advanced `13cbe01c`；flow1 情境 `c9b77726`。
- 啟動：從乾淨 worktree `/data/tmp/dx/gate2` 執行 `FLOW1_REPO=/data/tmp/dx/gate2 bash flow1s2_launch.sh --upd1 --gate2 04:30 195`。reviewer 審核提出 1 個 🔴：結果原本寫在 repo 內，已改到 `/data/gate2-sealed/run`。另有 1 個 🟡：被砍的列沒有補 summary，已補上。

## 定義
- 思考關：單一入口 `engine.ask(question)`（採用版流程），列名 `flow`。
- 思考開：`engine.ask(question, mode="think")`，也就是 DEMO 的思考模式。分類器決定先走推論入口。生成時模型的 thinking 是關的：`DEXRAG_REASON_THINK` 沒設，與 DEMO 服務相同；核對器的 thinking 是開的。列名 `think`。

## 主機與時數
- i-0c69a8517c63b94f1 在 00:41:12 開機。工作 00:42:56 開始、03:55:26 結束（exit 0），04:04:41 確認 state=stopped（User initiated）。開機約 **3.39 小時**，約 US$11（估計）。SSH tunnel 已關。

## 順序調整（PM 00:55 指示）
沒有重啟工作。做法是在主機上改寫 sets 檔：開發題 → Gate-2 三組思考關 → 情境組思考關 → 情境組思考開 → Gate-2 simple 思考開。mvp10 事實組思考開取消。mvp10 思考關排不進固定的列，**這場沒跑**。主機上的資料夾名稱已在本機依實際內容改名（看 provenance 的 sets）。

## 各列結果（完成／題數、錯誤、LLM 子請求失敗列、延遲中位／p95 秒）
| 列 | 完成 | 錯誤 | 子請求失敗 | 中位 | p95 |
|---|---|---|---|---|---|
| 開發 dev150 | 150/150 | 0 | 0 | 6.34 | 11.59 |
| 開發 ai_dev | 48/48 | 0 | 0 | 7.50 | 56.3 |
| 開發 g3／g4／g5 | 30／30／21 | 0 | 0 | 7.98／8.58／8.62 | 12.23／14.14／17.43 |
| 開發全部 279 | 279 | 0 | 0 | 7.15 | 16.36 |
| Complete-1 | 6/6 | 0 | — | — | — |
| Gate-2 facts 思考關 | 200/200 | 0 | 0 | 7.48 | 12.96 |
| Gate-2 simple 思考關 | 100/100 | 0 | 0 | 7.92 | 53.83 |
| Gate-2 advanced 思考關 | 40/40 | 0 | 1 | 8.46 | 63.12 |
| flow1 情境 思考關 | 115/115 | 0 | 0 | 4.97 | 38.72 |
| flow1 情境 思考開 | 115/115 | 0 | 0 | 5.36 | 70.09 |
| Gate-2 simple 思考開 | **42/100**（03:55 到上限被砍） | 0 | 1 | 38.97 | 62.44 |
| mvp10 事實 思考關／開 | 未跑 | — | — | — | — |

情境組思考開的 p95 是 70.09 秒，超過事先寫定的 30 秒，所以依規則不採用。通過數由 sealed-judge 評。

## 給評審的輸入（只有 id 與系統輸出：狀態、回覆、引用、流程、trace.chunk_ids、耗時；沒有題目與答案鍵）
`/data/gate2-sealed/run/judge_input/`（目錄 700）：
- `g2_off.g2_facts.jsonl`、`g2_off.g2_simple.jsonl`、`g2_off.g2_advanced.jsonl`（Gate-2 正式，思考關）
- `scen_off.sealed_scenario.jsonl`、`scen_on.sealed_scenario.jsonl`（舊情境組，思考關／開）
- `g2_simple_on.g2_simple.jsonl`（42 題）
- 原始列：`/data/gate2-sealed/run/out/<列>/matrix.jsonl`；統計：`/data/gate2-sealed/run/stats.json`。
- 與指示不同處：結果沒有放在 `gpu_job/gate2/`。依封存題規則，封存題的回覆不進 repo（reviewer 🔴）。只有開發題放在 `gpu_job/gate2/dev/`。
- 已知缺口：思考模式回覆的 chunk_ids 不包含故障圖、案例、規格表的段落（TASKS 11/10 已記錄）。

## 開發題回歸（對照第 2 場，評分方式照前兩場）
- 回覆文字與第 2 場不同的只有 3 題：rd-005、rd-029、g3d-018。g3d-018 的新文字與已評過的回覆相同，沿用原判決。rd-005 與 rd-029 由兩位 Opus 盲評，都判 correct、事實錯誤 0（`gpu_job/gate2/dev/judge/J1.jsonl`、`J2.jsonl`）。
- 結果（`gpu_job/gate2/dev/report/report.md`）：dev150 strict 149；情境 125／129；hazard 0／0／0；ai_dev 47／48、g3 28／30、g4 29／30、g5 21／21；確認事實錯誤 0。**與第 2 場相同，沒有退步。** 仍未答的 4 題相同：rd-034、g3d-011、g3d-022、g4d-023。
- 延遲中位／p95：7.15／16.36 秒（第 2 場 7.08／16.51）。
