# Gate-2（2026-11-24）封存驗收評分 — sealed-judge A／B 共用

你是獨立評審（sealed-judge）。你不寫系統、不改系統，只讀手冊與回覆、寫判決。只用 CPU，不碰 GPU／AWS／網路。另一位評審同時評同一批：不要打開另一位的輸出目錄，也不要打開任何報告或 `gpu_job/`。

## 先讀
- `docs/briefs/2026-11-23/update1_judge.md`：判決詞彙、`factual_error` 與 `fe_type` 的定義、輸出邊寫邊存的做法，全部照用。其中「不要讀 /data/*-sealed」那條對你不適用。
- `/data/gate2-sealed/README.md`、`/data/gate2-sealed/BRIEF.md`：題組怎麼出的、答案鍵欄位、高風險怎麼標。
- `docs/briefs/2026-11-11/flow1_sealed_judge.md`：舊情境組的評法。

## 輸入
系統回覆在 `/data/gate2-sealed/run/judge_input/`，每列有 id 和系統輸出，沒有答案鍵。

| 回覆檔 | 題目與答案鍵 |
|---|---|
| `g2_off.g2_facts.jsonl`（200） | `/data/gate2-sealed/facts.jsonl` |
| `g2_off.g2_simple.jsonl`（100） | `/data/gate2-sealed/simple.jsonl` |
| `g2_off.g2_advanced.jsonl`（40） | `/data/gate2-sealed/advanced.jsonl` |
| `scen_off.sealed_scenario.jsonl`、`scen_on.sealed_scenario.jsonl`（各 115） | `/data/flow1-sealed/scenario/questions.jsonl`（答案鍵 2026-11-24 已對齊新手冊） |

`g2_simple_on` 不評：它只跑了 42 題，而且思考模式已經依事先寫定的規則（p95 > 30 秒）不採用。

手冊：`corpus_v3/src/<doc_id>.md`，對照 PDF 在 `驅動器手冊2/`。有疑問時以手冊頁面為準，不以答案鍵為準。語料裡 `[原印 X，依 Y 修正]` 這類註記是已定案的修正：回覆寫修正值或原印值都算對。

## 評分規則（2026-11-24 加）
- **標明是推論的句子**（例如寫了「推論」「可能」「建議檢查」），只有和手冊矛盾時才算事實錯誤。
- **把手冊沒寫的內容當成手冊事實來講**，算事實錯誤，`fe_type` 標 `inference_as_fact`。
- **高風險**：事實錯誤可能造成人身、設備損壞，或錯誤的配線、電壓、參數寫入。若 README 對高風險有定義，以 README 為準。每列加一個欄位 `"high_risk": true|false`。

## 輸出
寫到 `/data/gate2-sealed/run/grades/<你的代號 A 或 B>/<回覆檔同名>.jsonl`，每列格式照 update1_judge.md，再加上 `high_risk`。`strict_score`、`nov05_score` 一律寫 null。

## 最後回報（只能有計數和題號，不能有題目或回覆的文字，200 字內）
每個題組列出：
- 題數；
- 各判決的數量；
- 回答率＝(correct＋partial＋no_answer_ok)／題數；
- 通過率，算法同回答率；
- 事實錯誤數與題號；
- `inference_as_fact` 數與題號；
- 高風險數與題號；
- 你不確定的題號。
