# GPU 開發場 2（只跑開發題：dev_sel、dev_overlap、dev_proto、dev_neg、dev）2026-11-24

- 依據：協調者 2026-11-24 的指示；操作員 13:25 同意依需要開 GPU。
- 範圍：沒有封存題，`--dev2` 模式會拒絕封存檔。只跑思考關，S3b 關（`DEXRAG_S3B` 在每一列都是空值）。

本文的數字分三類：
- **機械計數**：真實模型回覆的狀態、延遲、失敗數。
- **程式評分**：`score_sel.judge` 對真實回覆的規則判定。
- **待評**：交給評審的部分。

## 版本與環境
- 跑的 commit：`dacc7ab`。這是 master HEAD `2050343` 加上啟動器 commit；`2050343` 之前已含 Select-2 `dc85fb0`、S2、S3b 開關（預設關）。
- 啟動器改動（`dacc7ab`）：
  - 新增 `--upd1 --gpu1 --dev2`，走與 `--s3b` 相同的「只有開發題」路徑。拒絕封存檔的檢查也相同，拒絕訊息依模式顯示 `--dev2`。
  - 四個題組都必須由 HEAD 追蹤，而且與 HEAD 相同。
  - 列順序是 dev_sel、dev_overlap、dev_proto、dev_neg、dev（dev 含 Complete-1）。
  - `test_job.py` 加 1 個測試，全部 38 個通過。
  - **這個改動沒有送 reviewer，要送審。**
- 衍生索引：`aa54a7d..HEAD` 之間只有 `spec_v3.py` 有改（Select-2）。
  - 在 worktree 用真實副本重建 `spec_v3.py --build`：spec_v3 `fb4b8c4f…`、dropped 為空，與主 repo 逐位元相同。
  - 確認之後才改用 symlink。
  - 主機 provenance 的索引雜湊與前兩場相同：chunks `8c1d9e36…`、spec_v3 `fb4b8c4f…`、lookup_v3 `5b0740d0…`、graph1 `27123b32…`、cases `02a25590…`。
- 每列的 provenance：
  - commit `dacc7ab`，`differs` 為空。
  - `DEXRAG_MVP=3 DEXRAG_ROUTE=rule DEXRAG_TWIN=0`，`DEXRAG_S3B` 為空。
- 指令：
  - `FLOW1_REPO=/data/tmp/dx/dev2 bash flow1s2_launch.sh --upd1 --gpu1 --dev2 --local`：通過。
  - `… --dev2 21:15 180`。

## 主機與時數
- 13:58 第一次 `start-instances` 時 AWS 回報 InsufficientInstanceCapacity，之後每 60 秒重試一次。失敗的啟動不開機，也不收費。
- 14:08:02 啟動成功（pending）。
- 工作 14:09:42 開始（session `20261124T060942-2406`），15:23:05 結束（exit 0），工作自己關機。
- 15:31:44 用 `aws ec2 describe-instances` 確認 state=stopped（User initiated）；15:31:27 時還是 stopping。
- 開機約 **1.39 小時**（14:08:02 到約 15:31:35），以 US$3.25/h 估算約 **US$4.5**（估計）。
- SSH tunnel 已關。

## 各列結果（機械計數）
| 列 | 完成 | 錯誤 | LLM 失敗列 | answer／clarify／abstain | 中位 s | p95 s |
|---|---|---|---|---|---|---|
| dev_sel | 40/40 | 0 | 0 | 15／16／9 | 2.51 | 5.27 |
| dev_overlap | 30/30 | 0 | 0 | 29／0／1 | 8.63 | 19.23 |
| dev_proto | 78/78 | 0 | 0 | 71／5／2 | 6.88 | 13.80 |
| dev_neg | 40/40 | 0 | 0 | 11／17／12 | 4.61 | 18.67 |
| dev dev150 | 150/150 | 0 | 0 | 121／14／15 | 6.36 | 11.46 |
| dev ai_dev | 48/48 | 0 | 0 | 39／1／8 | 7.59 | 60.03 |
| dev g3／g4／g5 | 30／30／21 | 0 | 0 | 27/2/1、29/0/1、17/4/0 | 7.96／8.71／8.77 | 11.42／50.57／16.87 |
| dev 全部 279 | 279 | 0 | 0 | — | 7.29 | 16.87 |
| Complete-1 | 6/6 | 0 | — | — | — | — |

## dev_sel（40 題；`eval/flow1/dev2_report.py` → `gpu_job/dev2/report/dev2_report.json`）
- **怎麼算的**：
  - 把真實回覆轉成 `score_sel.py` 的 run 格式，再逐題用 `score_sel.judge` 評。run 格式是 status、reply，`final`＝flow.next，`handoff`＝(flow.next＝handoff)。
  - 轉好的 run 檔是 `gpu_job/dev2/report/dev_sel.run.json`，可以再用 `score_sel.py score` 重算。
  - 包裝程式的檢查：餵入 `eval/sel/out/head.run.json`（CPU 回覆）時，得到 R1 13、R2 14，與 `head.score.txt` 相同。
- **R1–R4（dev_sel 40 題）**：R1 0、R2 0、R4 0、FN 0、COND 0。R3 要有「之前」的真實回覆才能比，這是第一場，所以沒有。
  - 判定：correct 16、partial 1、handoff 23（轉人工）。answered 15。40 題的 flow.next 都是 selection。
  - 依題型：

    | 題型 | correct | handoff | partial |
    |---|---|---|---|
    | single | 2 | 8 | — |
    | multi | 4 | 6 | — |
    | negated | 1 | 4 | — |
    | conditional | 1 | 4 | — |
    | range | 4 | 1 | — |
    | no_match | 4 | — | 1 |

- ai_dev 的 8 題選型題：
  - 可評的 5 題：correct 3、handoff 2，R1 0。
  - **3 題無法評**（rd-027、rd-028、rd-030）。這 3 題在開發題列裡走 fact 路線，回覆行的格式 `score_sel` 認不得，程式會丟出錯誤。已列在報告的 `unscorable`，沒有丟掉。
- 狀態對照 expected_gate：

  | expected_gate | 題數 | answer | clarify | abstain |
  |---|---|---|---|---|
  | PASS | 35 | 12 | 15 | 8 |
  | ABSTAIN | 5 | 3 | 1 | 1 |

  - PASS 題常以 clarify／abstain 結束，`score_sel` 把它們記為 handoff，不是錯答。
  - ABSTAIN 的 3 題 answer（ds-038、039、040）是回答「沒有符合的型號」，`score_sel` 判為 correct。

## dev_overlap（30 題，都是寫了產品型號的題；同一份報告檔）
| 答案出處 | 題數 | 作答 | 引用頁命中 gold | 引用頁命中陷阱頁 | 只命中陷阱頁 |
|---|---|---|---|---|---|
| 產品手冊 | 20 | 20 | 14 | 0 | 0 |
| 共用手冊的系列章 | 10 | 9（do-021 拒答） | 8 | 1（do-029） | 1 |

- 作答了、但引用頁沒有命中 gold 的有 7 題：do-002、003、006、017、019、020、029。答案對不對要看評審。
- gold 頁包含 `gold_twins`，陷阱頁包含 `trap_twins`。claim 的 `pages` 區間全部展開來比對。

## dev_proto／dev_neg（`gpu_job/dev2/report/{dev_proto,dev_neg}/report.json`）
- **兩組的 78＋40 則回覆，與 S3b 場的 S3b 關列逐字相同**，狀態也相同。S3b 場的兩組回覆都已評過，所以這兩組不用送評。
- 機械數字與 S3b 場的關列相同：
  - dev_proto：PASS 作答 64／67；應反問的 6 題都作答；應拒答的 5 題中反問 4、作答 1（dp-072）。
  - dev_neg：PASS 對照作答 5／10；應反問的 16 題中作答 6、反問 6、拒答 4；應拒答的 14 題中拒答 8、反問 6。

## 開發題對照 S3b 場的 dev 列
- 狀態與 flow 路線都沒有改變，0 題。
- 回覆文字改變 6 題：g4d-018、rd-001、rd-005、rd-032、rd-033、rd-035。
  - rd-001、rd-005 的新文字與先前已評的文字（Gate-2 或第 1 場）相同，沿用原判決。
  - 要評的是 4 題：g4d-018、rd-032、rd-033、rd-035。
  - 這一場和 S3b 場差在 S3b 關（S3b 場是開），並多了 Select-2 修正；也可能只是模型輸出不一定每次相同，這裡沒有分辨。
- `step2_report.py`（判決用 Gate-2 `J*_all`＋第 1 場 109 則；S3b 場依 id 記錄的判決沒有併入）：
  - dev150 的狀態是 answer 119、abstain 15、clarify 14、business 2。
  - 該拒答卻回答是 0：CLARIFY 0／14、ABSTAIN 0／16，ai_dev no_data 0／8，hazard 0。
  - dev150 已判 149 題：91 題有 strict 分數，strict 通過 90；另 58 題是第 1 場判的 correct，第 1 場沒有 strict 分數。
  - 情境類：已判 120／124，沒答的 4 題與先前相同。確認事實錯誤 0（只算已判部分）。
- 延遲：全部 279 題中位 7.29 秒、p95 16.87 秒（S3b 場 7.26／16.95）。

## 評審輸入（兩位 Opus 盲評；沒有版本名稱）
| 內容 | 路徑 | 列數 |
|---|---|---|
| dev_sel 全部 | `/data/Dexmart/rag/gpu_job/dev2/judge_input/dev_sel.jsonl` | 40 |
| dev_overlap 全部 | `/data/Dexmart/rag/gpu_job/dev2/judge_input/dev_overlap.jsonl` | 30 |
| 開發題與已評文字不同 | `/data/Dexmart/rag/gpu_job/dev2/judge_input/dev.changed.jsonl` | 4 |
| dev_proto 有變的 | `/data/Dexmart/rag/gpu_job/dev2/judge_input/dev_proto.changed.jsonl` | 0（空檔） |
| dev_neg 有變的 | `/data/Dexmart/rag/gpu_job/dev2/judge_input/dev_neg.changed.jsonl` | 0（空檔） |

- dev_sel／dev_overlap 的每列：題目檔的欄位（不含 notes），加上系統的狀態、flow.next、回覆、引用（doc_id、pages、quote）。
- 開發題每列：id、set、label、題目、狀態、flow.next、回覆、claims。
- 原始列在 `gpu_job/dev2/out/<列>/matrix.jsonl`，統計在 `gpu_job/dev2/stats.json`（gitignore）。

## 量測程式
新增 `eval/flow1/dev2_report.py`，算 dev_sel 的 R1–R4 與 dev_overlap 的引用頁命中。沒有送 reviewer，要送審。
