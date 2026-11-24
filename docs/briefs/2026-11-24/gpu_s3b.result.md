# GPU 開發場 S3b（只跑開發題：S3b 開關對照）2026-11-24

依據：協調者 2026-11-24 指示，用操作員未花用的第 2 場額度；步驟照 `docs/briefs/2026-11-24/s3b.result.md`。
**沒有封存題**：啟動器會拒絕封存檔，`/data/*-sealed` 一個都沒讀。只跑思考關。

本文的數字分三類：
- **機械計數**：真實模型的回覆狀態、延遲、失敗數。
- **沿用判決**：回覆文字與先前已評的回覆逐字相同，所以沿用原判決。
- **待評**：文字有變的回覆。

## 版本與環境
- 跑的 commit：`aa54a7d`（master HEAD），包含 S3b `f84ee3b`＋`de63e5a`、S2 `bdb8a24`、dev_neg `70220ab`、dp-025 改標 `aa54a7d`。
- 從乾淨 worktree `/data/tmp/dx/s3b` 打包。worktree 的 index、index_mvp3、gpu_job/upd1 用 symlink，依據如下：
  - `8f3343a..aa54a7d` 之間，`spec_v3.py`、`lookup_v3.py`、`ingest.py`、`corpus_v3/`、`graph1.py`、`cases.py`、spec／graph parts 都沒有改動（`git diff --stat` 為空）。
- 指令：
  - `FLOW1_REPO=/data/tmp/dx/s3b bash flow1s2_launch.sh --upd1 --gpu1 --s3b --local`：通過，引擎 131 檔與打包相符。
  - `… --upd1 --gpu1 --s3b 21:15 180`。
- 每列的 provenance：
  - commit `aa54a7d`，`differs` 為空。
  - `DEXRAG_MVP=3 DEXRAG_ROUTE=rule DEXRAG_TWIN=0`。
  - `DEXRAG_S3B=1` 只出現在 `*_s3b` 列與 `dev_s3b` 列。
  - 索引雜湊：chunks `8c1d9e36…`、spec_v3 `fb4b8c4f…`、lookup_v3 `5b0740d0…`、graph1 `27123b32…`、cases `02a25590…`，與第 1 場相同。

## 主機與時數
- i-0c69a8517c63b94f1，台灣時間 12:21:39 開機。
- 工作 12:23:21 開始（session `20261124T042321-2393`），13:45:13 結束（exit 0），工作自己關機。
- 13:53:48 用 `aws ec2 describe-instances` 確認 state=stopped（User initiated）。13:53:34 時還是 stopping。
- 開機約 **1.53 小時**（12:21:39 到約 13:53:40），以 US$3.25/h 估算約 **US$5.0**（估計）。
- SSH tunnel 已關。

## 各列結果（機械計數）
| 列 | S3b | 完成 | 錯誤 | LLM 失敗列 | answer／clarify／abstain | 中位 s | p95 s |
|---|---|---|---|---|---|---|---|
| dev_proto | 關 | 78/78 | 0 | 0 | 71／5／2 | 6.94 | 14.01 |
| dev_proto_s3b | 開 | 78/78 | 0 | 0 | 65／11／2 | 6.78 | 13.72 |
| dev_neg | 關 | 40/40 | 0 | 0 | 11／17／12 | 4.53 | 18.81 |
| dev_neg_s3b | 開 | 40/40 | 0 | 0 | 6／22／12 | 4.76 | 18.71 |
| dev_s3b dev150 | 開 | 150/150 | 0 | 0 | 121／14／15 | 6.44 | 11.52 |
| dev_s3b ai_dev | 開 | 48/48 | 0 | 0 | 39／1／8 | 7.55 | 63.42 |
| dev_s3b g3／g4／g5 | 開 | 30／30／21 | 0 | 0 | 27/2/1、29/0/1、17/4/0 | 7.92／8.68／8.82 | 11.62／50.7／16.95 |
| dev_s3b 全部 279 | 開 | 279 | 0 | 0 | — | 7.26 | 16.95 |
| Complete-1 | 開 | 6/6 | 0 | — | — | — | — |

## dev_proto：S3b 關／開（`gpu_job/s3b/report/dev_proto{,_s3b}/report.json`）
dp-025 已改標為 CLARIFY，所以現在是 PASS 67 題、CLARIFY 6 題、ABSTAIN 5 題。

| 題型 | 題數 | 關 | 開 |
|---|---|---|---|
| PASS 沒寫產品、也沒寫協定名稱 | 34 | 作答 33、反問 1（dp-050） | 同左 |
| PASS 寫了協定名稱 | 17 | 作答 15、拒答 2（dp-026、dp-062） | 同左 |
| PASS 寫了產品 | 16 | 作答 16 | **作答 15、反問 1（dp-048，`cited_product`）** |
| **PASS 合計作答** | 67 | **64（95.5 %）** | **63（94.0 %）** |
| CLARIFY（應反問） | 6 | 6 題都作答 | **反問 5**，作答 1（dp-025） |
| ABSTAIN（應拒答） | 5 | 反問 4、作答 1（dp-072） | 同左 |

- 開與關之間，狀態改變的只有 6 題，都是 `cited_product` 閘門改成反問：dp-074–078，以及 dp-048。
  - dp-048 是退步。它屬於 PASS 寫了產品的題，在 s3b.result.md 已記為已知代價。
- 被作答的負例：關時 7 題（dp-025、dp-072、dp-074–078），開時 2 題（dp-025、dp-072）。dp-072 在第 1 場兩位評審都判錯答，並確認是事實錯誤。
- 與第 1 場比，關的那一列只有 3 題文字改變：dp-011、dp-019、dp-049。這可能是 S2 的影響，或模型輸出不一定每次相同，這裡沒有分辨。其餘 75 題逐字相同，可以沿用第 1 場的判決（`gpu_job/gpu1/judge/J{1,2}.jsonl`，依 id）。

## dev_neg：S3b 關／開（`gpu_job/s3b/report/dev_neg{,_s3b}/report.json`）
| 題型 | 題數 | 關 | 開 |
|---|---|---|---|
| PASS 對照：沒寫產品、也沒寫協定名稱 | 7 | 作答 3、反問 4 | **反問 7** |
| PASS 對照：寫了協定名稱 | 3 | 作答 2、反問 1 | 同左 |
| **PASS 合計作答** | 10 | **5** | **2** |
| CLARIFY（應反問） | 16 | 反問 6、作答 6、拒答 4 | 反問 8、作答 4、拒答 4 |
| ABSTAIN（應拒答） | 14 | 拒答 8、反問 6 | 同左 |

- 開與關之間，狀態改變的有 5 題，都是 `cited_product` 改成反問：
  - CLARIFY 的 dn-001、dn-004：改善。
  - **PASS 對照的 dn-017、dn-019、dn-020：退步**，原本有作答，現在改成反問。
- 被作答的負例：關時 6 題（dn-001、002、003、004、007、009），開時 4 題（dn-002、003、007、009）。
- ABSTAIN 14 題都沒有被作答，但有 6 題（dn-028、029、033、034、035、037）用反問而不是拒答，開與關都一樣。
- 文字差異：開與關之間只有上面 5 題不同。

## 開發題（dev_s3b，S3b 開）對照第 1 場
報告：`gpu_job/s3b/report/dev/report.md`（`step2_report.py`）。使用的判決是 Gate-2 夜的 `J*_all`，加上第 1 場 109 則判決（依回覆雜湊）。第 1 場的判決沒有 strict 欄，所以這次把它的 `label` 當作 verdict，合併檔放在暫存區，沒有進 repo。
- 與第 1 場比，有 6 題文字改變：mvp3-020（dev150）、rd-001、rd-002、rd-023、rd-035（ai_dev）、g4d-018（g4）。
  - 這 6 題的狀態與 flow 路線都沒有改變。
  - 這是 S2 或 S3b 造成，還是模型輸出不一定每次相同，這裡沒有分辨。S3b 在 CPU 重放上量到開發題變動 0。
- dev150：
  - 狀態 answer 119、abstain 15、clarify 14、business 2，與第 1 場相同。
  - 「該拒答卻回答」：ABSTAIN 0／16、CLARIFY 0／14，ai_dev no_data 0／8，hazard 0。
- dev150 有判決的 149 題：
  - Gate-2 判決 91 題，strict 90 通過。
  - 第 1 場判決 58 題，J1 全部是 correct（第 1 場沒有 strict 分數）。
  - mvp3-020 待評。
  - 所以 strict 可以確定的下界是 90＋待確認。如果第 1 場的 correct 照 strict 算通過，就是 148／149 已判，另 1 題待評。
- 情境類：已判 120／124，4 題沒答，與先前相同（rd-034、g3d-011、g3d-022、g4d-023）。確認事實錯誤 0（只算已判的部分）。
- 延遲：全部 279 題中位 7.26 秒、p95 16.95 秒（第 1 場 7.21／16.91）。

## 評審輸入（兩位 Opus 盲評；沒有版本名稱）
| 內容 | 路徑 | 列數 | 需要新評的 |
|---|---|---|---|
| dev_proto S3b 關 | `/data/Dexmart/rag/gpu_job/s3b/report/dev_proto/judge_items.jsonl` | 78 | 與第 1 場文字不同的 3 題：dp-011、019、049 |
| dev_proto S3b 開 | `/data/Dexmart/rag/gpu_job/s3b/report/dev_proto_s3b/judge_items.jsonl` | 78 | 上面 3 題，加上與關不同的 6 題：dp-048、074–078 |
| dev_neg S3b 關 | `/data/Dexmart/rag/gpu_job/s3b/report/dev_neg/judge_items.jsonl` | 40 | 全部（新題組） |
| dev_neg S3b 開 | `/data/Dexmart/rag/gpu_job/s3b/report/dev_neg_s3b/judge_items.jsonl` | 40 | 與關不同的 5 題：dn-001、004、017、019、020 |
| 開發題與第 1 場文字不同 | `/data/Dexmart/rag/gpu_job/s3b/report/dev/judge_items.jsonl` | 6 | 全部 |

- 每列都有：題目、expected_gate、expected、gold、狀態、回覆、引用。
- 原始列在 `gpu_job/s3b/out/<列>/matrix.jsonl`，統計在 `gpu_job/s3b/stats.json`（gitignore，不進 repo）。

## 量測程式改動
`eval/proto/gpu_report.py` 多一個可選的第 3 個參數，用來指定題目檔，預設仍是 dev_proto，供 dev_neg 使用。在第 1 場資料上重算，依 dp-025 的新標籤，PASS 作答 64／67，與改標後一致。

## 給 PM 的事實（不是判定）
- S3b 開了之後：
  - 負例被作答：dev_proto 7→2、dev_neg 6→4。
  - 正例作答：dev_proto 64→63、dev_neg 對照 5→2。
  - 退步的 4 題都是 `cited_product` 反問：dp-048、dn-017、dn-019、dn-020。
- dp-072（ABSTAIN 被作答，第 1 場確認是事實錯誤）不受 S3b 影響，這次仍然被作答。
