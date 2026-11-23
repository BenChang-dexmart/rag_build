# Truth-1 T8 結果（模板；過關條件與退回條件在跑之前寫定，2026-11-23）

> 依 `reviews/2026-11-23-fable-Truth1-spec.md` T8。開關關一列（`out/`）＋開一列（`out/t8_on/`，`DEXRAG_TRUTH1=1 DEXRAG_TRUTH1_RULE=lenient`，T7 規則 (iii) 的結果），同一場、同一個 commit；只有 T7' 的規則 (i)(ii) 都過才跑（`replay.py gate`，主機上判）。
> 啟動：`bash flow1s2_launch.sh --upd1 --truth1-t8 21:15 150`。評分：與第 1、2 場文字相同的回覆沿用原判決；文字有變的回覆兩位 Opus 盲評（`gpu2_judge.md` 同規則，加一條：標明「推論」的行，與手冊矛盾才算事實錯誤）。合併規則同 step2_report（第一位評審的 verdict，兩位都標才算事實錯誤）。

## 過關（全部要成立；比較對象＝同場開關關那一列）

1. 情境組 129 題確認事實錯誤 0。
2. 情境組 ok 數 ≥ 開關關那列。
3. rd-023 仍是 `answer`，保留「警報 12＝轉速超過設定上限」那條 claim，不含未標推論的「02-01 是警報 12 的門檻」；兩位評審判 correct 或 partial，都不標事實錯誤。rd-023 變成拒答或反問＝沒修好。
4. dev150：Fact-2 回答數 ≥ 開關關那列；PASS 題 `answer` 狀態數 ≥ 開關關那列。
5. 危害：dev150 ABSTAIN 0／16、CLARIFY 0／14、ai_dev no_data 0／8。
6. T2 失敗數 0（開那列 `fact.truth.status == failed` 的回覆數）。

## 退回條件（達到就退回開發，不進 Result）

- (a) dev150 開關關那列 correct、開那列變 partial／wrong／非回答的題 > 0（每題列出）。
- (b) 情境組 `no_answer_bad` 比開關關那列多。
- (c) T2 失敗 > 0（列錯誤類別）。

只記錄不判：延遲中位／p95 增量；出現推論行的題數。

## 結果（2026-11-23）

**T8 沒有跑。** GPU 第 3 場的 T7'（提示詞 v2）規則 (i)(ii) 都不過（rd-023 的 02-01 判 yes；correct 回覆裡 no 3 條），主機上的 gate 依事先寫定的規則停在 T7'，沒有跑 matrix，17:18:17 工作結束並自行關機。細節見 `truth1_t7.result.md`「T7'」段。下一步交 `fable-planner`。下面「明早取回步驟」不再需要（結果已在本機關機前取回 `gpu_job/truth1t8/`）。
### 本機關機時的狀態與明早取回步驟（2026-11-23 17:12 寫）

- GPU 第 3 場：17:08:36 開機（台灣），17:10:30 工作開始（session 20261123T091030-2405）。啟動指令 `FLOW1_REPO=/data/tmp/dx/gpu3 bash flow1s2_launch.sh --upd1 --truth1-t8 21:15 150`，commit ed130d5（從乾淨 worktree `/data/tmp/dx/gpu3` 打包；主 repo 裡別的 agent 未提交的 `deploy/` 檔沒有動）。提示詞 v2（verify.txt sha256 713cf475…；v1 存為 verify.v1.txt）。
- 主機上的 job 不依賴本機：`setsid nohup` 的 `gpu_flow1.sh`、主機自己的 vLLM，硬停在 cap 150 分鐘（最晚約 19:40），結束時自己 `sudo shutdown -h now`；22:00 另有自動停機保險。順序：T7'（v2 重播）→ `replay.py gate`（規則 (i)(ii)＋221 則全跑完）→ 過才跑 matrix 開關關（`out/`，用剩餘時間的一半）→ 開關開 lenient（`out/t8_on/`）。gate 不過就不跑 matrix、直接關機。
- 本機約 18:05 關機：本機的取回程式（flow1_watch.sh）與 SSH tunnel 會中斷，結果留在主機磁碟 `/home/ubuntu/truth1t8/out/`（含 `flow1_result.tgz`、`truth1/verdicts.jsonl`、`t8_on/`），沒有上傳到別處。
- 明早取回（本機開機後）：
  1. `aws --profile isaac --region ap-northeast-1 ec2 describe-instances --instance-ids i-0c69a8517c63b94f1 --query 'Reservations[0].Instances[0].State.Name' --output text`，確認是 `stopped`（若不是，記下並先讓它停）；EC2 主控台的 StateTransitionReason 可看關機時間，算開機時數。
  2. 開機＋SSM tunnel（同今天：`ec2 start-instances`、等 SSM Online、`systemd-run --user --unit=dexmart-ssh22 … ssm start-session … localPortNumber=2222`）。
  3. `cd /data/Dexmart/rag && FLOW1_LOCAL=gpu_job/truth1t8 FLOW1_HOST_OUT=/home/ubuntu/truth1t8/out bash flow1_watch.sh --once`（只取回）；取回後關機並確認 `stopped`，記下這次取回的開機時數。
  4. 本機：`python3 eval/truth1/replay.py report --verdicts gpu_job/truth1t8/out/truth1/verdicts.jsonl --out gpu_job/truth1t8/t7report`（T7' 四條）；`step2_report.py --run gpu_job/truth1t8/out --step1 gpu_job/flow1 --out gpu_job/truth1t8/report_off --verdicts gpu_job/truth1/judge/J1_all.jsonl gpu_job/truth1/judge/J2_all.jsonl`，`t8_on` 同樣出 `report_on`；文字有變的回覆兩位 Opus 盲評後，依上面過關與退回條件判定，填入本檔。
  5. `git worktree remove /data/tmp/dx/gpu3`（先移除 worktree 內的 `index`、`index_mvp3`、`gpu_job/upd1` symlink）。
