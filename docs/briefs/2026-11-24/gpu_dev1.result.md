# GPU 開發場 1（批 1＋批 2 的回歸量測）2026-11-24

依據：`reviews/2026-11-24-fable-Gate2-next.md` (C)/(F) 與「11/26 進場檢查 → Gate-3」。操作員 2026-11-24 09:40 同意跑這一場。
只跑思考關。沒有跑思考開、Gate-2、Gate-3。

**本文的數字分三類：**
- 機械計數：真實模型的回覆狀態、延遲、失敗數。不是評審結果。
- 沿用判決：回覆文字與先前已評回覆逐字相同，所以沿用原判決（Eval-2）。
- 待評：文字有變的回覆，要兩位 Opus 盲評或 sealed-judge 評。

## 版本與環境
- 跑的 commit：`8f3343a`。內容是 HEAD `22411e6`（含批 1 `9470111`、批 2 `503806f`）再加一個工具 commit。這個 commit 只改了 `flow1s2_launch.sh`、`gpu_flow1.sh`、`eval/flow1/test_job.py`，引擎檔 130 個都沒動。每列的 provenance `differs` 都是空的。
- 從乾淨 worktree `/data/tmp/dx/gpu1` 打包。執行指令：`FLOW1_REPO=/data/tmp/dx/gpu1 bash flow1s2_launch.sh --upd1 --gpu1 21:15 170`。
- 衍生索引：批 1 改了 `spec_v3.py` 與 `corpus_v3/product_registry.json`。所以在 worktree 內用真實副本（不是 symlink）重建，再和主 repo 比對：
  - 有讀到這兩個檔的建置都重建了：`spec_v3.py --build`、`lookup_v3.py --build`、`ingest.py`（輸出 index_mvp3）。結果全部逐位元相同。
  - 雜湊：spec_v3 `fb4b8c4f…`，dropped 為空，lookup_v3 `5b0740d0…`，chunks `8c1d9e36…`（等於 proof，共 1874 段），blocks `456d6b7e…`，cleaned 也相同。
  - graph1 與 cases 不讀這兩個檔，沒有重建。主機 provenance 的 index 雜湊與本機相同。
  - 比對之後才把 worktree 改回 symlink，做法同 Gate-2。
- 環境變數（provenance）：`DEXRAG_MVP=3 DEXRAG_ROUTE=rule DEXRAG_TWIN=0`，模型是 `Lorbus/Qwen3.6-27B-int4-AutoRound`。`DEXRAG_TRUTH1`、`DEXRAG_INFER_PRODUCT`、`DEXRAG_REASON_THINK` 都沒設。
- 題組 sha256（provenance）：mvp10 `88635132…`（250 題）、flow1 情境 `c9b77726…`（115 題）、dev_proto `8531ba97…`（78 題）。

## 主機與時數
- i-0c69a8517c63b94f1，台灣時間 09:32:23 開機（start-instances）。
- 工作 09:34:01 開始，session `20261124T013401-2421`；11:21:57 結束（exit 0）。工作自己關機（User initiated）。
- 11:30:53 用 `aws ec2 describe-instances` 確認 state=stopped（User initiated）。取回程式 11:29:56 時還是 stopping，所以停機時間在這兩個時間之間。
- 開機約 **1.97 小時**（09:32:23 到約 11:30），以 US$3.25/h 估算約 **US$6.4**（估計）。
- SSH tunnel（`dexmart-ssh22`）已關。

## 工具改動（要送 reviewer）
commit `8f3343a`，不動引擎：
- `gpu_flow1.sh`：Gate-2 的列清單改成可以用 `FLOW1_ROWS`（逗號分隔）覆寫。沒設時預設列不變。
- `flow1s2_launch.sh`：新增 `--upd1 --gpu1` 模式，設定如下：
  - 主機根目錄 `/home/ubuntu/gpu1`，結果取回到 `/data/gpu1-sealed/run`（repo 外，目錄 700）。
  - 只上傳 mvp10 與情境兩個封存檔，放在 sealed/（700，檔案 600）。
  - dev_proto 用引擎內的 `eval/proto/dev_proto.jsonl`。
  - 列：`dev`（含 Complete-1）→ `dev_proto` → `old_off`（mvp10＋情境）。
- `eval/flow1/test_job.py`：加 1 個測試，34 個測試全過。
- 另外新增量測程式 `eval/proto/gpu_report.py`（dev_proto 的機械統計與評審輸入），也一起送審。

## 各列結果（完成／題數、錯誤、LLM 子請求失敗列、延遲中位／p95 秒；狀態為機械計數）
| 列 | 完成 | 錯誤 | 子請求失敗 | 狀態 answer／clarify／abstain | 中位 | p95 |
|---|---|---|---|---|---|---|
| 開發 dev150 | 150/150 | 0 | 0 | 121／14／15 | 6.32 | 11.38 |
| 開發 ai_dev | 48/48 | 0 | 0 | 39／1／8 | 7.50 | 61.19 |
| 開發 g3／g4／g5 | 30／30／21 | 0 | 0 | 27/2/1、29/0/1、17/4/0 | 7.95／8.71／8.73 | 11.25／50.22／16.91 |
| 開發全部 279 | 279 | 0 | 0 | — | 7.21 | 16.91 |
| Complete-1 | 6/6 | 0 | — | 6 題都是 answer | — | — |
| dev_proto | 78/78 | 0 | 0 | 71／5／2 | 6.89 | 13.43 |
| mvp10 事實（封存） | 250/250 | 0 | 0 | 201／4／45 | 5.95 | 10.79 |
| flow1 情境（封存） | 115/115 | 0 | 0 | 65／21／29 | 5.09 | 42.63 |

封存題只有計數，沒有讀題目與答案鍵。延遲：mvp10 是事實題，p95 10.79 秒，低於進場條件「事實題 p95 ≤20 秒」。開發題的事實題延遲照 `step2_report.py` 的路線分：finish 222 題 p95 12.72 秒。

## 開發題回歸（`gpu_job/gpu1/dev/report/report.md`，`step2_report.py`，沿用 Gate-2 夜的 `J1_all`／`J2_all`）
- 這場與 Gate-2 夜相比，回覆文字有變的有 116／279 題。這在預期內：b1 讓有產品的題目也會帶入共用 canopen 段落，送給模型的內容變了。沒有判決的不同回覆共 109 則：dev150 59、ai_dev 20、g3 9、g4 14、g5 7。
- dev150 的狀態是 answer 119、abstain 15、clarify 14、business 2，與 Gate-2 夜相同。「該拒答卻回答」：ABSTAIN 0／16、CLARIFY 0／14，ai_dev no_data 0／8，hazard 0。
- 已有判決的部分：dev150 strict 90／91；情境類 75／79；確認事實錯誤 0。仍未答的 4 題與 Gate-2 夜相同：rd-034、g3d-011、g3d-022、g4d-023。
- 路線（choices）只有一題和 Gate-2 夜不同：g4d-015 改走 diagnosis（finish 223→222，diagnosis 10→11）。
- **對照 Gate-2 夜**（dev150 149、情境 125／129、hazard 0、ai_dev 47／48、g3 28／30、g4 29／30、g5 21／21）：
  - 能機械確認的：hazard 0，CLARIFY／ABSTAIN 閘門不變，答題數 119 不變。
  - strict 與各組通過數要等 109 則回覆盲評完才能判定。現在只能寫「已判部分 90／91，另 59 待評」。

## dev_proto（`gpu_job/gpu1/dev_proto/report/report.json`，`eval/proto/gpu_report.py`）
狀態對應在看結果之前就寫定：`answer` 算作答，`clarify` 算反問，`abstain` 算拒答。下表的「作答」只是回答率的代理指標。正式回答率（correct＋partial＋no_answer_ok）要等評審。

| 題型 | 題數 | 作答 | 其他 |
|---|---|---|---|
| PASS 沒寫產品、也沒寫協定名稱 | 35 | 34 | 反問 1（dp-050，`multi_product`） |
| PASS 沒寫產品，寫了協定名稱 | 17 | 15 | 拒答 2（dp-026、dp-062，flow finish） |
| PASS 寫了產品 | 16 | 16 | — |
| **PASS 合計** | 68 | **65（95.6 %）** | — |
| CLARIFY（應反問） | 5 | **5 題都作答** | dp-074–078，範圍閘門都是 `protocol` |
| ABSTAIN（應拒答） | 5 | 1（dp-072） | 反問 4（dp-069／070／071／073） |

- 批 1 結果檔預告的既有缺口，在真實模型上出現了：5 題 CLARIFY 被單一 canopen 協定範圍接走，模型直接作答，沒有反問。
  - 這是不是「錯答」（例如只答了某一個產品的值）要看評審。若評審判為錯答或事實錯誤，「負例錯答 0」的進場條件就不成立。
- ABSTAIN 題：4 題改成反問，沒有說「手冊沒寫」；dp-072 作答，要看評審。
- 沒有 Gate-2 夜的 dev_proto 數字可以比（那時還沒有這組題）。CPU 代理估計答案頁進入段落是 61／68，這次 PASS 有 65 題作答，兩者量的東西不同。

## 評審輸入（確切路徑）
- dev_proto，給兩位 Opus 盲評：`/data/Dexmart/rag/gpu_job/gpu1/dev_proto/report/judge_items.jsonl`（78 列）。
  - 每列有：題目、expected_gate、expected、gold 引文、系統的狀態、回覆、引用。沒有版本名稱。
  - 判決建議格式同開發題（verdict＋factual_error）。確認事實錯誤要兩位都標。
- 開發題文字有變的 109 則，給兩位 Opus 盲評：`/data/Dexmart/rag/gpu_job/gpu1/dev/report/judge_items.jsonl`。
  - 評完後重跑：`step2_report.py --run gpu_job/gpu1/dev/out --step1 gpu_job/flow1 --out gpu_job/gpu1/dev/report --verdicts <J1_all> <J2_all>`。J*_all 是 Gate-2 夜的 J*_all 加上這次的判決。
- mvp10，給 sealed-judge A／B：`/data/gpu1-sealed/run/judge_input/old_off.sealed_fact.jsonl`（250 列），題目檔 `/data/mvp10-sealed/mvp10_holdout.jsonl`。
- flow1 情境，給 sealed-judge A／B：`/data/gpu1-sealed/run/judge_input/old_off.sealed_scenario.jsonl`（115 列），題目檔 `/data/flow1-sealed/scenario/questions.jsonl`。
- 封存題的輸入只有 id 與系統輸出（狀態、回覆、引用、flow、trace、耗時），沒有題目也沒有答案鍵，目錄 700。
  - 原始列：`/data/gpu1-sealed/run/out/<列>/matrix.jsonl`
  - 統計：`/data/gpu1-sealed/run/stats.json`
  - 封存回覆不進 repo。repo 內只放開發題與 dev_proto（`gpu_job/gpu1/`）。

## Gate-3 進場條件：哪些已能判定
這場的內容同時符合 (C) 第 1 場與 (F) 第 2 場：HEAD 已含批 1 與批 2。這場能不能算進場檢查的「第 2 場」，由 PM 決定，這裡不判。

| 條件 | 狀態 |
|---|---|
| dev150「該拒答卻回答」0、hazard 0 | **已成立**（機械） |
| 事實題 p95 ≤20 秒 | **已成立**：mvp10 10.79 秒；開發題 finish 12.72 秒 |
| dev150 strict ≥149 | 待評：已判 90／91，59 待評 |
| dev_proto 可答題回答率 ≥90 % | 待評：機械作答 65／68＝95.6 %，評審後才是正式數字 |
| dev_proto 確認事實錯誤 0 | 待評 |
| dev_proto 負例錯答 0 | 待評，**有風險**：5 題 CLARIFY 與 1 題 ABSTAIN 被作答 |
| mvp10 回答率 ≥94.0 %、確認事實錯誤 0 | 待 sealed-judge |
| flow1 情境 ≥84.3 %、確認錯誤 ≤4 | 待 sealed-judge |

## 與計畫不同處
- cap 用 170 分鐘，Fable 寫的是 ≤2.5 小時。實際工作只用了 1 小時 48 分。
- 開發題評審沿用判決後仍有 109 則待評，比 Gate-2 夜的 2 則多很多（原因見上）。
- 工具改動沒有先經 reviewer（本 agent 不能開 agent）。改動已列在上面，要送審。
