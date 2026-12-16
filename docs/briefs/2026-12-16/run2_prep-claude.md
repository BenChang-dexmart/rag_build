# GPU 第 2 場（run 2）準備：cand2（Claude 實作，2026-12-16）

這份文件由 Claude 實作，原因是 Codex 額度用完、操作員指定由 Claude 做這一件事。實作還沒有經過獨立審核，也還沒有 commit。

- 規格依據：`docs/briefs/2026-12-15/fable-gate3-pivot.md` 三、六節；PLAN 九-6（S5）與 九-14（第 2 場的數字與停止規則）。
- 工作樹：`/data/tmp/dx/cand2`，HEAD f68f25c。
- `.prep/` 是 Claude 的暫存區，不要 stage。

## 0. PM 決定（2026-12-16，已照做）

1. **S5 給足 43 分鐘**：run2 的 cap 由 210 改為 235（啟動器 `CAPMAX`／`CAP_DEFAULT` 與 `gpu_flow1.sh` 的 `CAPMAX`），`RUN2_S5_MIN` 由 30 改為 43（= `s5.py plan`）。啟動器沒有低於 235 的全域上限；cap 236 會被拒絕（已驗證）。依啟動器估計，各列跑完後 S5 可用約 235 − 179 − 5 − 6 = 45 分鐘 ≥ 43，沒有階段會被切（6 分鐘留給 SIGTERM 後的收尾，見第 11 節）。
2. **W2 整場開啟被接受**：W2 在呼叫模型之前改路由，CPU 上無法重播出「沒有 W2」的 OFF。assemble.py 把 trace.gate 為 `one_series` 的列標為 `w2_route_change`，在 summary 列出數量與 id；若這種列在 511 題內，run1 比對時算「輸入改變（W2 route change）」，不算逐字比對。CPU 判定：511 題中 W2 改路由的是 **0 題**（只有 dev_noprod 19 題），所以 511 的比對不會排除任何題；實際數量以第 2 場 summary 的 `w2_route_change.in_511` 為準。
3. **422/471 接受，不擋本場**：轉向規則看的是 GPU 上新題組的比例。與 PLAN 引用的 425 相差 3 條：mvp3-084 #1、mvp3-090 #1、mvp3-090 #2（都是 Hall 計數列，現在「沒有可對應的已記錄段落」）。

## 1. 題組（從 repo 實數）

| 列（row） | 檔案 | 題數 |
|---|---|---|
| s1pop | `eval/mvp3_dev.jsonl`（dev150）、`eval/graph1/dev_g3.jsonl`、`dev_g4.jsonl`、`dev_g5.jsonl` | 150 + 30 + 30 + 21 |
| dev_sibling | `eval/sibling/dev_sibling.jsonl` | 42 |
| dev_unstated | `eval/unstated/dev_unstated.jsonl` | 20 |
| dev_layout | `eval/layout/dev_layout.jsonl` | 30 |
| dev_proto | `eval/proto/dev_proto.jsonl` | 78 |
| dev_neg | `eval/proto/dev_neg.jsonl` | 40 |
| dev_overlap | `eval/overlap/dev_overlap.jsonl` | 30 |
| dev_table | `eval/table/dev_table.jsonl` | 40 |
| dev_sibling2 | `eval/sibling2/dev_sibling2.jsonl` | 24 |
| dev_cond | `eval/cond/dev_cond.jsonl` | 30 |
| dev_default | `eval/default/dev_default.jsonl` | 40 |
| dev_scope | `eval/scope/dev_scope.jsonl` | 24 |
| dev_rowq | `eval/rowq/dev_rowq.jsonl` | 40 |
| dev_list | `eval/rowq/dev_list.jsonl` | 30 |
| dev_noprod | `eval/noprod/dev_noprod.jsonl` | 30 |

**S1 母體 511 題**：前 8 列合計，也就是 run 1 的 599 題扣掉 dev_sel 40 題和 ai_dev 48 題。

**派工單寫「sibling 66」**：指 dev_sibling 42 題加 dev_sibling2 24 題。dev_sibling 已經算在 511 題裡。

**不重複總題數 729 題**：18 個檔案的 id 互不重複（`matrix.py sets` 檢查過）。

**新題組**：rowq + noprod，共 100 題（dev_rowq、dev_list、dev_noprod）。

**沒有封存題**：本場不讀 `/data/*-sealed`。

## 2. 索引（驗收 1）

- **建置方式**：從 cand2 的 corpus 在兩份乾淨的 `git archive HEAD` 副本裡各重建一次（`.prep/rebuild.sh`：corpus_v3/build.py、ingest.py、lookup_v3、spec_v3、cases、graph1、graph_r、graph_r2）。
- **兩次 ingest 結果**：逐位元組相同，`diff -r` 沒有差異。
- **cand2 的 `index/`、`index_mvp3/`**：已是實體目錄，內容與重建結果相同。另外有 5 個 10 月的舊版檔案（blocks、chunks、lookup、lookup.meta、report），已移到 `.prep/legacy_index/`。這些檔案不屬於 corpus_v3 的產出；舊版測試需要它們時，從那裡複製到測試副本。
- **證明檔**：`eval/flow1/cand2_index.json`，格式同 s4_index.json。內容：1842 chunks、9 files、8 lines；chunks sha256 `3c1f3c6e4ac60f7f1a4a8f2011ec8482763f2ed084fdbe64dcd351f685eac6a7`。
- **與 data-audit-codex 的 `eval/flow1/data_audit_index.json` 比對**：files 與 lines 兩段完全相同，兩次重建都通過 `data1_index_check`，**沒有差異**。
- **corpus_v3**：建置後沒有被改動。

## 3. W1 replay（驗收 2）

指令：`eval/w1_rowprint/replay.py --baseline /data/tmp/dx/w1-on-r3/measure/old.json`。

- 這次已開啟寫檔，`summary.json`、`replay_on_changed.jsonl` 等檔案已改為目前程式產生的版本。
- `--baseline` 參數是本次加入 replay.py 的：比對舊索引上逐條 claim 的結果，已下架的 chunk id 改為略過，不再報 KeyError。
- 結束碼 1：依它自己 ≥95 % 的標準判定。

### 主要數字

- **表格列吻合：422/471 = 89.6 %**（未達 90 %）。PLAN 引用的是 Codex 先前 final 的 425；這次少 3 條：mvp3-084 #1、mvp3-090 #1、mvp3-090 #2。三條都是 Hall 計數列，現在落在「沒有可對應的已記錄段落」。
- **分群**：
  - 文字未變的 chunk：375/394；
  - 文字有變的 chunk：47/74；
  - 沒有引用：0/3。
- **未吻合原因**：沒有可對應的已記錄段落 22、引文跨多行 8、欄名空白 7、沒有表頭列 6、來源列不唯一 3、來源列不存在 3。
- **已下架的 chunk id**：dev-com-en s019:c003、ev-um s017:c001、ev-um s083:c001、m1-um-en s018:c001。
- **交叉驗證**：Codex 的 r3clog 以目前命中為基準，得到 422/466，與這次獨立算出的 422 相同。

### check1（OFF）

- 583 列：重新產生 542 列，其中 540 列完全相同；另外 41 列沿用舊結果。
- 2 列不同：mvp3-111、mvp3-125。原因是第 3c 輪把 BVP Hall/速度列 `[手冊疑似錯誤…]` 標記中的「16 位元有號整數…」一句刪掉，回答因此多出「注意：手冊此處印 -32767 ~ +32768…」。這是輸入（corpus）的改變，不是程式行為的改變。

### 其他檢查

- **check3**：1387 張表，可印 1318 張；共印 11583 列，不變式違反 0 次。
- **check3b**：比對 5074 列，相同 5042、不同 32、未印 17。
- **綁定違反**：0。
- **markers**：619/619。
- **swaps**：30/30 通過（其中 1 列沒有相鄰列、4 列不唯一）。
- ds2-001、ds3-018 都印出表格列。

## 4. 啟動器 `--run2`（驗收 3）

用法：`flow1s2_launch.sh --upd1 --gpu1 --run2 [--dry-run] [HH:MM, 最晚 21:00] [cap, 預設且最多 235]`。

上傳前在本機檢查：

- 沿用 `--pre1` 的全部檢查：不帶封存檔；index 證明 `eval/flow1/cand2_index.json` 必須在 HEAD 中受追蹤；`upload_check` 在開機前與 scp 前各跑一次；工作樹必須乾淨。
- s1pop 列的 4 個檔案要在 HEAD 中受追蹤，且與 HEAD 相同。
- `matrix.py sets` 分兩批解析題組：s1pop 一批，其餘 14 組一批。原因是一次解析 18 個檔案時，matrix.py 依封存場次的估計（含 reference）會超過 195 分鐘而拒絕；本場自己的時間估計另由 need_min 計算。
- 估計時間 = need_min(729) + S5 的 43 分鐘（`RUN2_S5_MIN`）。

在主機上（`gpu_flow1.sh` 的 `FLOW1_RUN2=1`，資料夾 `/home/ubuntu/run2`）：

1. 上傳前先以唯讀方式抓 `/home/ubuntu/gpumem_*.csv`，存到 `gpu_job/run2/gpumem_before/`。抓不到只記錄，不中止。
2. 環境變數：unset `DEXRAG_ROWPRINT` 和 `DEXRAG_TRUTH1`，export `DEXRAG_ONESERIES=1`。S1 維持出貨預設；cap 上限 235。
3. 依序跑 15 列，每一列都不帶 mode。W0 trace（`trace.llm_raw`、`trace.dropped[].quote`）由 server 固定寫入 matrix 每一列的 `fact`。
4. 關掉 vLLM，再跑 `eval/run2/s5.py run`。可用時間 = 到硬停止的剩餘時間減 5 分鐘；結果寫到 `out/s5/results.md` 與 `results.json`。
5. finish 階段把 `/home/ubuntu/gpumem_*.csv` 複製到 `out/gpumem/`，打包，主機自行關機。關機與確認方式與 Gate-3 模式相同（沿用原有程式碼）。

本場的結果抓回 `/data/Dexmart/rag/gpu_job/run2/`。

**W2 的決定**：整場都開 `DEXRAG_ONESERIES=1`。

- 理由：W2 已經操作員核准（Q1）。
- 影響範圍：在 CPU 上對 729 題做路由判定，只有 dev_noprod 的 19 題會改路由。
- PM 2026-12-16 已接受（第 0 節第 2 點）。

## 5. S5 檢查表（`eval/run2/s5.py`）

### 做法

- 重用 `gpu_prod1.py`（Prod-1 在 11-11 主機上實跑過的流程）的 Host 以及這些階段：preflight、install、start、drills、load、log。
- preflight 改成不檢查封存檔和 2997be4。
- 安裝方式：`deploy/install/install.sh --backend t48`，只啟動、不設開機自動啟動。結束時停掉所有 G.UNITS。
- 新增 4 個最小檢查，都走已安裝服務的 HTTPS API：access、handoff、isolation、rate_rollback。

### 階段順序與時間

| 階段 | 預估分鐘 |
|---|---|
| preflight | 2 |
| install | 12 |
| start | 3 |
| access | 1 |
| handoff | 2 |
| isolation | 2 |
| log | 4 |
| rate_rollback | 4 |
| drills | 6 |
| load | 7 |
| 合計 | 43 |

剩餘時間不夠時，該階段不啟動，對應項目記為 UNTESTED 並寫明原因。

### 檢查項目

| S5 項目 | 工具／階段 | 判定依據 | 結果的可能值 |
|---|---|---|---|
| 併發與穩定性 | gpu_prod1 load（4 人 3 分鐘、8 人 3 分鐘，closed-loop） | load passed | PASS／FAIL／UNTESTED（被切） |
| 登入、權限、限流 | access：/login 錯誤密碼回 401；staff 讀 admin metrics 與 rd tickets 回 403；rd 角色可讀。rate_rollback：切到每分鐘 2 題的 release，第 3 題回 429 | access passed 且 rate_passed | 同上 |
| 稽核紀錄與客戶資料隔離 | log：gpu_prod1 9e，刪除後掃描、hash chain verify、release pins verify。isolation：另一位使用者不能評分、不能開工單、不能讀別人的回答 | 兩者都 passed | 同上 |
| 服務重啟與故障恢復（服務層） | gpu_prod1 drills：停 vLLM 回 503、恢復後可答；worker 被 kill 後 systemd 重啟、下一題可答 | drills passed | 同上 |
| 重開機後恢復 | 無 | — | **固定 UNTESTED**：t48 units 沒有設開機自動啟動，而且重開機會結束這個會自行關機的工作 |
| 版本回滾 | rate_rollback：從限流 release 切回本場的 release，確認回應正常，release id 也正確 | rollback_passed | PASS／FAIL／UNTESTED（被切） |
| 逾時與 LLM 不可用處理 | drills：LLM 不可用時回 503；超過時間預算時回 504 | drills passed | 同上 |
| GPU OOM | 無 | — | **固定 UNTESTED**：現有工具都沒辦法讓 CUDA 真的耗盡記憶體 |
| 轉人工流程 | handoff：提問者開工程類工單，rd 使用者 `s5rd` 回覆，提問者看到「answered」 | handoff passed | PASS／FAIL／UNTESTED（被切） |

9 行中 7 行有檢查，2 行固定 UNTESTED。沒有檢查的項目一律寫 UNTESTED 和原因，不會顯示 PASS。

### CPU 測試

`eval/run2/test_s5.py` 共 3 題，用 deploy venv 執行，全數通過。

- 測試環境：deploy 測試用的 t48 shell 加 FakeEngine；preflight 與 install 用替身取代。
- 涵蓋內容：
  - 每個階段都能跑完，每個 S5 項目都產生一行結果；
  - OOM 與重開機兩行固定是 UNTESTED；
  - drills 兩行跟著 drills 結果走（shell 替身不會在 vLLM「停止」時回 503，deploy/tests 原本也沒有斷言 drills 通過，所以 CPU 上沒證明 drills 可以 PASS；Prod-1 11-11 在實機上跑過）；
  - 時間不夠時，階段被切掉，項目記為 UNTESTED；
  - 限流沒生效時記為 FAIL；
  - 密碼不會出現在公開輸出。
- **實機上沒跑過**：install.sh、vLLM unit、systemd、HTTPS 都沒有在真實主機驗證。

## 6. 組裝（`eval/run2/assemble.py`，驗收 4）

用法：`python eval/run2/assemble.py --run gpu_job/run2/out --out <dir> [--run1 gpu_job/run1/out --run1-index /data/tmp/dx/data1-proof]`

- **兩個版本的來源**：讀本場 matrix 的每一列，用同一份已存的模型原文（W0 trace）在 CPU 上組出 OFF 與 ON 兩個版本的回答。
- **OFF 自我檢查**：組出的 OFF 必須和主機上存下的回答逐字相同；不同就記為 `off_mismatch`，該題不產生 ON，程式結束碼 1。
- **不受 W1 影響的路徑**：S1 路徑和沒有呼叫模型的路徑，兩個版本都直接沿用原回答。
- **組不出 ON 的題目**：需要一個沒有記錄到的 further 步驟回答時，記為 `on_unassemblable`。
- **輸出**：`replies.jsonl`、`differs.jsonl`、`summary.json`。
- **新題組表格列吻合率（ON）**：對應 <90 % 停止規則。
- **與 run 1 的對照**：511 題中輸入沒變的題目（題目檔與引用 chunk 都相同），OFF 必須和 run 1 逐字相同；不同就結束碼 1。run 1 的索引是 `/data/tmp/dx/data1-proof`，其 provenance 中的 chunks 與 lookup_v3 hash 已核對相符。
- **環境限制**：`DEXRAG_S1` 不是 1、或有設定 `DEXRAG_TRUTH1` 時，拒絕執行。

測試：`eval/run2/test_assemble.py` 共 9 題，全數通過。

- fixture 用真的 server 產生，只把 LLM、scope、S1 換成固定值。
- 6 個情境：rowq 數字錯誤（OFF 不回答、ON 印出表格列）、轉人工、選型且 further 步驟沒有答案、選型且 further 步驟的答案成立、S1 路徑、W2 單一系列。另有一題檢查 `w2_route_change` 的標記與計數，以及 511 題內被 W2 改路由的列不進 run1 逐字比對。

## 7. Dry run（驗收 5）

### 在 cand2 工作樹直接跑

指令：`FLOW1_REPO=/data/tmp/dx/cand2 bash flow1s2_launch.sh --upd1 --gpu1 --run2 --dry-run 21:00 235`

結果被拒，原因：`run2 launch refused: uncommitted changes (the session must be one recorded commit)`。這是設計上的行為：本場必須是一個已記錄的 commit，而 cand2 目前有未 commit 的修改，所以我沒有放寬這項檢查。

### 在暫存 clone 跑

做法：在 `.prep/dry` 建一份暫存 clone，把目前工作樹的修改做成 scratch commit dc178c8（只存在本機、不 push），再跑同一個指令。結果**通過**（exit 0，沒有送出任何東西）。完整輸出：`eval/run2/evidence/dryrun_scratch.out`。

- **index**：cand2_index.json（9 files、1842 chunks）；engine 檔案與打包的 commit 相同。
- **上傳檔案（19 個）**：
  - `flow1_job.tgz`：76,795 bytes
  - `engine.tgz`：35,389,121 bytes
  - `upd1_index.tgz`：1,955,510 bytes
  - `data1_index.sha256`
  - 題組檔 15 個：`sets/{s1pop, dev_sibling, dev_unstated, dev_layout, dev_proto, dev_neg, dev_overlap, dev_table, dev_sibling2, dev_cond, dev_default, dev_scope, dev_rowq, dev_list, dev_noprod}.json`
- **upload_check**：通過，沒有封存路徑，也沒有封存成員。
- **啟動器估計**：列 179 分鐘 + S5 43 分鐘 = 222 分鐘，cap 235 可容納。截止時間 21:00 時，最晚 17:18 要啟動工作，17:08 要開主機。

**PM commit 之後要在 cand2 本身再跑一次 dry run**，因為 commit hash 會不同。乾淨工作樹的檢查用 `git status --porcelain --untracked-files=no`，所以未追蹤的 `.prep/` 不會擋。

## 8. 測試（驗收 6）

完整清單：`eval/run2/evidence/tests_master_vs_cand2.txt`。

做法：master（29211cd）與 cand2 各用一份測試副本執行。為了隔離，加了一個 audit hook，會擋下封存路徑、對外連線、aws/ssm/gpu_up；啟動器只有在 ssh、scp 都是假的（stub）時才准執行。

| 組別 | master | cand2 | 新增的失敗 ID |
|---|---|---|---|
| legacy | 35 failed / 185 passed | 35 / 185 | 無 |
| core（含 eval/、demo/、eval/flow1/test_job.py 的啟動器測試） | 34 failed / 808 passed / 15 errors | 35 / 847 / 15 | 1，見下方說明 |
| deploy（deploy venv） | 20 failed / 193 passed / 15 errors | 20 / 196 / 15 | 無（多出的 3 題通過是 test_s5） |

- **core 新增的那 1 個**：`test_rowprint.py::Review::test_with_printed_identical_hits`（test_rowprint 是 W1 帶進來的新檔，master 沒有）。原因是測試寫死了 chunk id s015:c000，而 460Eh 那一列只在 s4-gate3 的索引裡位於 c000；第 3c 輪重建後移到 c001。我已把測試改成「在 s015 的 chunk 中找含 460Eh 那一列的」，程式行為沒有改。
- **修正後**：封鎖 torch，在 DEXRAG_ROWPRINT 未設定與 =1 兩種情況下，test_rowprint 都是 **25/25**。
- **其他新增測試**：test_assemble 9/9、test_s5 5/5。改 cap 235 之後重跑 `eval/flow1/test_job.py`：80 passed。
- **master 本身就有的失敗**：多數是缺少檔案的 FileNotFoundError，或封存路徑被 hook 擋下；兩邊相同，本次沒有處理。

## 9. 時間與費用估計

- **啟動器的保守估計**：硬停止 222 分鐘，加上開機和上傳約 10–15 分鐘，約 4.0 小時 × US$3.25 ≈ **US$13**。cap 235 分鐘加開機約 4.2 小時，費用上限約 US$13.6。
- **用 run 1 實測速度推算**：
  - run 1 的 dev 列 279 題（含全量 encode）花 58 分鐘；其後 344 題花 65 分鐘，約 11.3 秒一題。
  - 本場 729 題的各列估計約 145–150 分鐘。S5 的 43 分鐘排得下，整場約 3.2 小時，約 US$10.5。
  - 這是推論，還沒有實測。
- **時間不夠時的情況**：cap 235 下，各列跑到估計的 179 分鐘時 S5 仍有約 45 分鐘。只有各列超過約 181 分鐘，S5 才會被切（最後的 load 先切）。

## 10. 尚未驗證

- **主機上都沒有跑過**：`--run2` 的主機端步驟（gpu_flow1.sh 的 FLOW1_RUN2 區塊、s5.py 在真機上的 install/systemd/HTTPS、gpumem 抓取）。本機只做過 bash 語法檢查、dry run，以及 s5.py 在 shell 替身上的測試。
- **沒有自動化測試**：gpu_flow1.sh 的 FLOW1_RUN2 分支沒有單元測試；flow1s2_launch.sh `--run2` 也沒有像其他模式一樣在 test_job.py 有 stub 測試類別，目前只有 dry run 當證據。
- **drills 在 CPU 上沒有 PASS 過**：shell 替身不模擬 vLLM 停止；只有 Prod-1 11-11 的實機紀錄。
- **OOM 與重開機**：UNTESTED，原因見第 5 節。
- **422/471 低於 90 %**：這是 W1 replay 的數字；PLAN 九-14 的停止規則看的是第 2 場新題組在 ON 下的吻合率，要等第 2 場跑完、由 assemble.py 算出才知道。
- **W2 在 511 題的影響**：CPU 判定 0 題；實際數量要看第 2 場的 summary。
- **本次加入的修改**：replay.py 的 `--baseline` 參數，以及 test_rowprint 的 fixture 修正，都需要審核。
- **寫在 cand2 以外的暫存檔（已刪除）**：`/var/tmp/dxpy`（pytest 轉接與 audit hook）、`/var/tmp/dxs5`、`/tmp/dxs5`（deploy 測試的狀態目錄）。原因：`/data/tmp/.git` 存在，deploy 的狀態目錄只要在 `/data/tmp` 底下就會拒絕啟動（`check_state_root`）；而 `/tmp` 也有一個空的 `.git`，所以最後改用 `/var/tmp`。重跑 deploy 測試時需要設 `DEXRAG_TEST_TMP` 指到 git 工作樹以外的地方。

## 11. 審核修正（`docs/reviews/2026-12-16-run2-prep.md`）

1. 🟡 **SIGTERM**：s5.py 收到 SIGTERM 時以 `sys.exit(143)` 結束，`finally` 照樣執行：停掉 t48 units、寫出 `results.json`／`results.md`、複製已完成階段的證據。執行中的階段記為「interrupted: SIGTERM」，之後的階段記為「not run: SIGTERM」，對應項目都是 UNTESTED。`gpu_flow1.sh`：`S5MIN` = 剩餘時間 − 5 − 6 分鐘；外層 `timeout` 在 `S5MIN` 時送 TERM，再給 360 秒（`--kill-after`）讓 `finally` 跑完；整場 cap 仍是 235。測試：`TestMain.test_sigterm_writes_the_results_and_copies_the_evidence`（在 handoff 階段中送 SIGTERM）。
2. 🟡 **舊的 src 不再重用**：每次執行都先刪掉 `work/src` 與 `work/public`，再從 engine 重新複製並寫入新的 `.source_commit`。測試：`TestMain.test_a_stale_engine_copy_is_never_reused`。
3. 🟢 **停止規則口徑**：`new_sets.rate` 與 `stop_rule_C` 改用「保留下來的表格列句子」（PM 決定的主要口徑）；含丟棄的比例另列為 `rate_kept_and_dropped_reference_only`，只供參考。測試：`test_the_stop_rule_rate_is_over_kept_claims_and_the_other_is_reference`。

修正後重跑：eval/run2 測試 14/14（assemble 9、s5 5）、test_rowprint 25/25（封鎖 torch，OFF／ON）、`eval/flow1/test_job.py` 80 passed；暫存 clone 上的 dry run（cap 235）通過。
