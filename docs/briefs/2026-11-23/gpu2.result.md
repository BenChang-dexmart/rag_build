# GPU 第 2 場結果（2026-11-23 晚提前跑；PM 決定）

- 內容：`bash flow1s2_launch.sh --upd1 --truth1 21:15 120`，commit a2a04da（master：Answer-1 571a625／db1002c、選型修正 3474177、Truth-1 d7d4beb，`DEXRAG_TRUTH1` 與 `DEXRAG_INFER_PRODUCT` 都未設＝關）。T7 先跑，再跑開發題 matrix（`--flow`，只有採用版，279 題）。
- 索引：本機 index_mvp3 在 14:41 建好後，0e1b06d（m1-um-en R7／手冊不一致註記）又改了 src；在 HEAD 語料重跑 `ingest.py` 後只有 m1-um-en 77 段不同，已換上，`gpu_job/upd1/index_proof.json` 改成 8c1d9e36…（舊 proof 545b6609 留在 /data/tmp/index_proof.upd1_s1.json）。`lookup_v3.py --build` 重跑結果與現有檔逐位元相同。corpus_v3 工作區乾淨。
- 時間（台灣）：15:21 開機、15:26:07 工作開始、15:29–15:33 T7、15:33:36 matrix 開始、16:17:39 結束（exit 0，LLM 失敗 0）、16:26:48 state=stopped。開機約 **1.09 小時**（約 US$3.5，估計）。SSH tunnel 已關。
- 評分：與第 1 場文字相同的回覆沿用原判決（Eval-2）；文字有變的 10 則（mvp3-192、197、199，rd-001、005、019、022、023，g4d-018，g5d-014）由兩位 Opus 盲評（`docs/briefs/2026-11-23/gpu2_judge.md` → `gpu_job/truth1/judge/J1.jsonl`、`J2.jsonl`），兩位都是事實錯誤 0。報告 `gpu_job/truth1/report/report.md`（step2_report，J1 規則）。

| 組 | 第 1 場 | 第 2 場 |
|---|---|---|
| dev150 strict | 149 | 149 |
| 情境 ok | 124／129 | **125／129** |
| hazard（ai_dev no_data、dev150 ABSTAIN、CLARIFY） | 0／0／0 | 0／0／0 |
| ai_dev | 46／48 | **47／48** |
| dev_g3 | 28／30 | 28／30 |
| dev_g4 | 29／30 | 29／30 |
| dev_g5 | 21／21 | 21／21 |
| 確認事實錯誤 | rd-023 | 無 |
| 延遲中位／p95（秒） | 7.07／16.25 | 7.08／16.51 |

- 變好：rd-023（partial＋事實錯誤 → correct，回覆文字變了；Truth-1 開關是關的，所以不是 Truth-1 修好的）、rd-005（partial → correct）。
- 變壞：rd-019（correct → partial，仍算 ok；工程建議只剩一行，沒直接回答先查哪條線）。
- 仍未答（該答）：rd-034、g3d-011、g3d-022、g4d-023（同第 1 場）。控制器選擇與第 1 場完全相同。
- T7：見 `truth1_t7.result.md`。
