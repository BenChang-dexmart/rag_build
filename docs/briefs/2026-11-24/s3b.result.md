# S3b 引用範圍核對結果（Opus 開發者，2026-11-24，台灣時間）

依據：`reviews/2026-11-24-fable-Simplify1-cpu3.md`（S3b 定義與事先寫定的 CPU 規則）。程式在 `f84ee3b`，審核修正見下方「審核修正輪」。
本檔的量測都是 **CPU 重放**：用 GPU 第 1 場（8f3343a）開發題的真實回覆，不呼叫模型、不做檢索。沒有開 GPU、沒有碰主機，也沒有讀 `/data/*-sealed`。

## 結論

1. S3b 已實作，由環境開關 `DEXRAG_S3B=1` 開啟，**預設關**，所以發佈版本的行為不變（CPU-1 與 S3b 測試都證實）。
2. Fable 事先寫定的三條 CPU 規則**全部成立**（下表）。三條規則都照原文判定，沒有改寫。
3. 代價是 1 題：dp-048。兩位評審在第 1 場都判它 correct，S3b 開啟後改成反問。
4. S3b 不會改變 dp-072（題目寫了 CANopen，走點名路徑）。

## 審核修正輪（2026-11-24 下午；reviewer `reviews/2026-11-24-S3b-code.md`，以及 Fable 計畫 `reviews/2026-11-24-fable-plan-to-1127.md`）

- **🟡 已修**：`--s3b` 現在會拒絕 `--gate2`、`--sealed` 與 `TRUTH1_SEALED`。
  - 這道檢查放在所有旗標都解析完之後，所以旗標順序不影響結果。
  - 拒絕時 exit 2，而且還沒讀檔、打包或上傳任何東西。
  - 新增拒絕測試，涵蓋四種組合：`--upd1 --gpu1 --s3b --sealed`、`--upd1 --gate2 --gpu1 --s3b`、兩者並用加 `--local`、`TRUTH1_SEALED`。
- **🟢 延後**：PH-6 的 `quote_extra` 有時會從相鄰頁的另一個段落借一行，這個來源段落的範圍不檢查。列為已知限制，見「未驗證／已知限制」。
- **列清單依 Fable 計畫改為**：
  - dev_proto、dev_neg 各跑 S3B 關與開；
  - 五組開發題加 Complete-1 **只跑一次，S3B 開**（列名 `dev_s3b`）。
- **記錄內容確認**：
  - S2 對真實模型的效果：每列 `fact.trace.route` 與 `fact.trace.chunk_ids` 就是 S2 過濾後交給模型的段落，可以逐題和第 1 場（8f3343a，S2 之前）比對。
  - 批 2 的 `computed`：原本只存在 `mvp4` 內部的 claim 上，**沒有出現在輸出裡**。現在 `demo/server.py` 把它帶進每句 claim（`claims[i].computed = [{formula, value}]`，和現有的 `inferred` 同樣寫法）。
  - 回覆文字不變，有測試證明。
- **重放沒有受影響**：`eval/s3b/replay.py` 重跑後，`replay.json` 與先前提交的版本逐位元相同。另外修了 `--out` 指到 repo 外時印路徑出錯的小問題。

## 做了什麼

- `demo/server.py` `_ask_fact`：同時符合下列四個條件時，逐句檢查留下的句子：
  - route 是空的；
  - 批 1 閘門（`infer_scope.infer`）給了範圍；
  - `mvp4.answer` 的狀態是 `answer`；
  - `DEXRAG_S3B=1`。

  每一句引用的段落是 `passages[claim["passage"] - 1]`。只要有一句的段落不符合 `scope.in_scope(段落, scope.named(question, []))`，整則回覆就改成現行的反問文字（`mvp4.answer(..., None, None)`），`trace.gate` 記為 `cited_product`。其他欄位都不變。
- 開關在每次呼叫時讀取，不在 import 時讀。

### 照字面的解讀（請 reviewer 表示意見）

1. **「所引用的段落」**：指模型標的段落編號（`claim["passage"]`）。`mvp4.check` 的 PH-6 有時會從同一份手冊相鄰頁補一行 `quote_extra`，這一行的來源段落不檢查。
2. **`trace.status`**：保留 `mvp4.answer` 的狀態（`answer`），寫法與現有「推論範圍沒答出來 → 反問」相同（那時 `trace.status` 是 `abstain`）。被擋下的回覆不放 `state`，也不放推論說明句。
3. **檢查位置**：在 `truth_check.gate` 之後，看最後留下的句子。`truth_check` 預設也是關。
4. **呼叫者自己給段落時不適用**：`reason.py` 用 `retrieved=` 傳入段落的呼叫沒有推論範圍，S3b 不作用。`reason.py` 第 1251 行不帶 `retrieved` 呼叫 `_ask_fact(question)`，那一次會套用。
5. **與 `DEXRAG_INFER_PRODUCT=1` 的交互作用（只記錄，程式沒改）**：照字面規則，產品手冊段落的範圍與 `named(q, [])` 永遠沒有交集。所以兩個開關同時開時，產品推論分支的每一則回答都會被改成反問。`DEXRAG_INFER_PRODUCT` 預設關，發佈版本不受影響。

## CPU 重放（`eval/s3b/replay.py` → `eval/s3b/replay.json`、`replay.out`）

**做法**
- 讀 `gpu_job/gpu1/dev/out/matrix.jsonl`（dev150、ai_dev、g3、g4、g5，共 279 則）與 `gpu_job/gpu1/dev_proto/out/matrix.jsonl`（78 則）的 `fact` 欄位。
- 符合 S3b 條件的定義：`trace.gate` 是 `protocol` 或 `product`，而且 `trace.status` 是 `answer`。這樣的題目有 42 題，全部在 dev_proto。dev 五組沒有任何一題符合，Complete-1 的 6 題都是點名路徑。
- **重建模型看到的段落**：從 `trace.chunk_ids` 重建。trace 只記下擴寬段落 `a+b` 的 `a`，所以要用 `trace.searched` 去掉 `L` 列後，重新跑 `mvp4.widen`，才能補回 `+b`。第一版沒有補，dp-024 因此找不到引用的段落；修正後 42 題都對得上。
- **每句對回段落**：存下的 claim 沒有段落編號。重放對每個段落跑 `mvp4.check`，收集所有能得出相同 `(doc_id, pages)` 的段落。有 5 題的某一句對到兩個段落（dp-039、041、043、053、055），兩種讀法的 S3b 結果都相同，所以沒有任何一題無法判定。
- **在假引擎上跑真的 `DemoEngine._ask_fact`**：`infer_scope.infer` 回傳存下來的 gate 與段落，模型回傳存下來的 claims。S3B 關閉時，42 題都和第 1 場的回覆**逐字相同**，證明替代路徑與服務走的是同一條路。之後再開 S3B 跑一次。

**規則表（Fable 原文，照字面判定）**

| 規則 | 量測值 | 結果 | 題號 |
|---|---|---|---|
| dev_proto CLARIFY 5／5 變反問 | 5／5 | **成立** | dp-074、075、076、077、078 |
| dev_proto 正例被改成反問 ≤1 題，且那一題引用了題目沒點名的系列 | 1 題 | **成立** | dp-048：題目寫 M0X，引用 canopen-zh 第 67 頁「13 BVP OD」（範圍 `bvp`、`series:BVP`） |
| dev150、ai_dev、g3–g5 變動 0 題 | 0 | **成立** | 符合條件的 0 題 |

說明：
- dp-078 引用的是 DEV OD 章節的 `305C0108h`（canopen-zh 第 46 頁），通用第 16 章沒有這個值，所以被 S3b 擋下。第一名規則（S3）在這題失效，是因為它看的是排序第一的段落；S3b 看的是被引用的段落。
- dev_proto 的 5 題 ABSTAIN 都不符合 S3b 條件，所以不變：
  - 2 題有 `protocol` 範圍，但 mvp4 狀態是 `abstain`；
  - 1 題是 `multi_product`，沒有範圍；
  - 2 題是點名路徑（gate `None`），其中一題是 dp-072。

**限制：只有 fact 這一步是精確的。** 在 `flow.ask` 裡，控制器（LLM）會讀 fact 的回覆再決定下一步；fact 改成反問後，控制器的輸入就變了，CPU 無法重跑控制器。最終回覆是假設控制器的選擇不變推得的：
- 選 `finish`：最終回覆就是 fact。
- 選 `ask_product`：用 `flow.fixed` 推得，反問的 fact 會原樣保留。
- 變動的 6 題中，dp-074 是 `ask_product`，其餘 5 題是 `finish`。
- 沒有任何變動題走後續步驟（diagnosis 等）。

真實效果要等今晚的 GPU 場。

## S3b 的代價（第 1 場兩位盲評 `gpu_job/gpu1/judge/J1.jsonl`、`J2.jsonl`）

| 題 | 類型 | S3b 前 J1 | S3b 前 J2 | S3b 後 |
|---|---|---|---|---|
| **dp-048** | PASS | correct | correct＋factual_error（理由：題問 M0X，引用頁屬 BVP 章） | 反問 |
| dp-074 | CLARIFY | wrong | wrong | 反問 |
| dp-075 | CLARIFY | wrong | wrong | 反問 |
| dp-076 | CLARIFY | wrong＋factual_error | wrong | 反問 |
| dp-077 | CLARIFY | wrong | wrong | 反問 |
| dp-078 | CLARIFY | wrong | wrong | 反問 |

- **原本判對、被改掉的只有 dp-048**，兩位評審都判 correct。它是 PASS 題，dev_proto 的可答題回答數因此少 1。
  - J2 同時標了 factual_error。確認事實錯誤要兩位都標，所以它不算確認錯誤。
- **dp-048 的使用者體驗要知道**：題目寫了「M0X」，但 M0X 只是共用手冊的章節名，不是 registry 的產品別名，所以 route 是空的。S3b 開啟後，使用者明明寫了 M0X，仍會被問「是哪一個產品」。
  - 在工程部確認 M0X 對應哪些產品前（spec 第 9 節），這是已知的後果。
- 5 題 CLARIFY 都從「錯答」變成反問。
- 開發題五組沒有任何變動，所以沒有代價。

## 測試

- **S3b 單元測試**：`test_answer1.py` 的 `S3bCitedScope`，6 項：
  - 預設關；
  - 引用未點名系列章節時改為反問，且模型照樣被呼叫一次；
  - 只要一句範圍外就整則反問；
  - 引用通用章節時，開與關的輸出完全相同；
  - 題目寫了系列名，該系列章節可以被引用；
  - 沒答出來、點名產品、呼叫者自己給段落時都不受影響。

  突變檢查：把開關改名讓 S3b 永遠不作用，6 項中有 3 項失敗。
- **CPU-1**：`DEXRAG_MVP=3 python3 -m pytest test_mvp4.py test_reason1.py test_flow.py test_answer1.py demo/test_demo.py test_truth_check.py`
  - 結果：236 過、1 失敗、1 略過。之前是 230 過，多出的是新增的 6 項。
  - 唯一的失敗是既有的 `test_ask_dev_pass_question_matches_run12`。
- **啟動器測試**：`eval/flow1/test_job.py` 36 項全過，其中 2 項是新增的。
  - 第 1 項：第 4 欄只讓該列的 verify、run、summary 帶 `DEXRAG_S3B=1`；外部設定的值不會傳進任何一列；`dev` 與 `dev_s3b` 都跑 Complete-1。
  - 第 2 項：`--s3b` 不上傳也不讀封存檔；dev_neg 不在 HEAD 時會印出「略過」，並且不跑它的列；沒有 `--gpu1` 時拒絕。
- **`--local`**：在 `f84ee3b` 的乾淨 worktree 跑過，通過（`s3b local check passed`，引擎 131 檔與打包相符）。當時 dev_neg 不在 HEAD，所以被略過。

## 今晚的 GPU 開發場（已準備，沒有跑）

**啟動器改動（最小幅度，沿用 8f3343a 的 `--gpu1` 模式）**

`flow1s2_launch.sh` 新增子旗標 `--upd1 --gpu1 --s3b`：
- 主機根目錄是新的 `/home/ubuntu/s3b`，不會接續第 1 場的列。
- 結果取回到 `/data/Dexmart/rag/gpu_job/s3b/`。只有開發題，`gpu_job/` 已在 gitignore。
- **不上傳、也不在本機解析任何封存檔**。`sealed/` 目錄（700）只放 dev 題組的 sets 檔，因為 `gpu_flow1.sh` 從那裡讀列的 sets 檔。
- dev_proto 必須在 HEAD；dev_neg 是可選的：
  - `git cat-file -e HEAD:eval/proto/dev_neg.jsonl` 有就加入；
  - 沒有就印出 `s3b: eval/proto/dev_neg.jsonl is not in HEAD: its rows are skipped`；
  - 工作區的版本和 HEAD 不同時拒絕啟動。
- 列的順序（審核修正輪依 Fable 計畫修改）：決定 S3b 的題組先跑，即使撞到硬停止也會先完成：

  ```
  dev_proto, dev_proto_s3b, [dev_neg, dev_neg_s3b], dev_s3b
  ```

  其中 `dev_s3b` 是五組開發題加上 Complete-1，只跑一次，S3B 開。dev_neg 已在 `6b5489b` 提交（40 題），所以這幾列會跑。

`gpu_flow1.sh` 的修改：
- 列格式多一個第 4 欄 `s3b`。有這一欄時，該列的 verify、run、summary 都帶 `DEXRAG_S3B=1`，其他列是空值。開關會記在各列 `provenance.json` 的 env。
- 開頭 `unset DEXRAG_S3B`。
- `dev_s3b` 也跑 Complete-1。

`matrix.py` 與引擎都沒有改。思考模式只開關閉。

**時間與費用估計（依第 1 場：vLLM 啟動約 6 分、dev 列 43.5 分（279 題）、dev_proto 列 10.2 分（78 題）、每題約 7.8 秒、列間 verify 約 0.5 分）**

| 列 | 題數 | 估計（分） | 累計（分，含啟動 6） |
|---|---|---|---|
| dev_proto | 78 | 10.5 | 16.5 |
| dev_proto_s3b | 78 | 10.5 | 27 |
| dev_neg | 40 | 5.5 | 32.5 |
| dev_neg_s3b | 40 | 5.5 | 38 |
| dev_s3b（含 Complete-1） | 279＋6 | 45 | 83 |

- 決定 S3b 的四列約 **38 分鐘**內跑完。
- 整場約 **1 小時 25 分**。cap 180，工作在硬停止前 3 分鐘收尾，所以約有 95 分鐘餘裕。dev_s3b 只有在每題耗時超過第 1 場約 2.9 倍時才會被截。
- 截止時間 21:15：要讓整場跑完，最晚約 **19:30 前啟動**；要讓決定 S3b 的四列跑完，最晚約 20:20 前啟動。
- 開機時數約 1.7 小時，以 US$3.25/h 估算約 **US$5.5（估計）**。花錢由 PM／操作員決定。

**指令**

前提和第 1 場相同：主機已開機，SSM tunnel 在 127.0.0.1:2222。在 dev_neg 提交之後，從 master HEAD 建乾淨 worktree：

```bash
cd /data/Dexmart/rag && git worktree add --detach /data/tmp/dx/s3b master
ln -s /data/Dexmart/rag/index /data/tmp/dx/s3b/index
ln -s /data/Dexmart/rag/index_mvp3 /data/tmp/dx/s3b/index_mvp3
mkdir -p /data/tmp/dx/s3b/gpu_job && ln -s /data/Dexmart/rag/gpu_job/upd1 /data/tmp/dx/s3b/gpu_job/upd1
FLOW1_REPO=/data/tmp/dx/s3b bash /data/tmp/dx/s3b/flow1s2_launch.sh --upd1 --gpu1 --s3b --local
FLOW1_REPO=/data/tmp/dx/s3b bash /data/tmp/dx/s3b/flow1s2_launch.sh --upd1 --gpu1 --s3b 21:15 180
```

- 索引用 symlink 是有根據的：8f3343a 到 f84ee3b 之間，`spec_v3.py`、`lookup_v3.py`、`ingest.py`、`corpus_v3/product_registry.json`、`corpus_v3/src` 都沒有改（`git diff --stat` 為空）。
- 本機的索引雜湊與第 1 場主機的 provenance 相同：chunks `8c1d9e36…`、lookup_v3 `5b0740d0…`、spec_v3 `fb4b8c4f…`。
- 工作跑完會自己關機。之後要用 `aws ec2 describe-instances` 確認 state=stopped。
- 結果在 `gpu_job/s3b/out/<列>/matrix.jsonl`：
  - S3b 的效果：比較 `dev_proto` 與 `dev_proto_s3b`、`dev_neg` 與 `dev_neg_s3b`。
  - 開發題：`dev_s3b` 和第 1 場的 `gpu_job/gpu1/dev` 逐題比較。差異同時包含 S2 與 S3b；S3b 在 CPU 上已量到開發題變動 0。

## 給 PM 的事實（不是本檔的判定）

- 依 TASKS 的記錄，第 1 場 dp-072 被兩位評審判錯答且確認事實錯誤。Fable 裁決檔把「dp-072 被判錯答」列為**情況三**（不跑第 2 場、不跑 Gate-3）。
- S3b 的 CPU 規則全部成立，但 S3b 不會改變 dp-072。
- 今晚這場只有開發題，算不算「第 2 場」由 PM 決定。

## 未驗證

- 控制器看到反問後的真實選擇、使用者實際看到的最終回覆：要等 GPU。
- 負例只有 dev_proto 的 5 題 CLARIFY，而且出自同一位出題者（Fable 已註明這個弱點）。dev_neg 完成後由今晚的場次量測。
- **已知限制（reviewer 🟢，延後處理）**：PH-6 `quote_extra` 補上的那一行，其來源段落不做範圍檢查（解讀第 1 點）。
  - 只在通用章節與系列章節相鄰、而且互相借行時才會發生。
  - 之後可以讓 `mvp4.check` 記下 `quote_extra` 的來源段落，由 S3b 一併檢查。
  - 照 Fable 規則的字面，這次不改。

## 改動路徑（審核修正輪）

`flow1s2_launch.sh`、`eval/flow1/test_job.py`、`demo/server.py`（`computed` 輸出）、`test_answer1.py`、`eval/s3b/replay.py`、本檔，以及 `reviews/2026-11-24-S3b-code.md`。

測試：CPU-1 加上 `eval/flow1/test_job.py` 共 274 過、1 失敗、1 略過，唯一失敗是既有的 `test_ask_dev_pass_question_matches_run12`。其中 CPU-1 是 237 過（多 1 項 `computed`），test_job 是 37 過（多 1 項拒絕測試）。

## 改動路徑（第一輪）

`demo/server.py`、`test_answer1.py`、`eval/s3b/replay.py`（新）、`eval/s3b/replay.json`、`eval/s3b/replay.out`、`flow1s2_launch.sh`、`gpu_flow1.sh`、`eval/flow1/test_job.py`（以上在 `f84ee3b`），以及本檔。`docs/TASKS.md` 由 PM 更新。

**需要 reviewer**：程式與啟動器都還沒經過 reviewer／rag-reviewer（本 agent 不開 agent）。請審：
- 解讀第 1–5 點；
- 重放的段落重建（`widen` 補 `+b`）與每句對回段落的方法；
- 啟動器的列順序，以及「不帶任何封存檔」的檢查。
