# C 列號（DEXRAG_ROWNUM）實作報告：cand3，Claude 實作

- 日期：2026-12-16（台灣時間）
- 工作樹：`/data/tmp/dx/cand3`，分支 cand3，基底 HEAD 78602c3（= cand2）
- 沒有 commit、push、merge
- 規格：`/data/Dexmart/rag/docs/briefs/2026-12-16/C-rownumber-spec.md`
- 挑戰審查：`docs/reviews/2026-12-16-C-spec-challenge.md`，第 2 輪已依它修改

所有數字都是用 run 2 存下的模型輸出在 CPU 上重播算出來的（離線），沒有新的 GPU 輸出。

## 〇、先看這段

**1. CPU 列號上限：從 85.9% 提高到 96.3%（184/191）**
- 結果在 `eval/c_rownum/evidence/coverage.json`。
- 191 個目標列現在**全部**都有列號。
- 剩下 7 個是「同一段引文落在多個都有列號的列」，要靠模型選對：ls-007、ls-009、np-013 ×2、rq-040 ×3。
- 只要模型選對，上限就是 100%。
- 分組：

| 題組 | 已涵蓋 | 需模型選列 |
|---|---|---|
| dev_rowq | 77 | 3 |
| dev_list | 72 | 2 |
| dev_noprod | 35 | 2 |

**2. W1 退路：模型完全不用列號時，C 仍印出 188/195（96.4%）**
- 這裡把 run 2 的模型輸出（全部是 quote 形式）直接放進 ON，W1 掛在 C 下面。
- 對照：

| 方式 | 印出列數 |
|---|---|
| W1 單獨 | 164 |
| C 但不掛 W1 | 0（會退步，所以保留 W1） |

- 證據：`eval/c_rownum/evidence/fallback.json`。
- **哪個數字可以和規則 3 比**：只有 188/195 這個數字，用的是 run 3 的 `assemble3` 會用的同一條公式（已印 /（已印+丟棄+未印））。184/191 是「列號上限」，分母不同。

**3. 錯但合法的列：已加上防護**
- 列號改放在列首。
- 列事實必須回抄該列第一格（`key`）。
- np-013 的「借隔壁列號」現在會被丟掉。

**4. 分母已修正**
- rate = 已印 /（已印 + 丟棄 + 未印）。
- 被丟棄的列事實算進分母。

**5. 要決定的事**
- 依協調指示，run 3 只跑 ON（729 題）。
- OFF 基準用 run 2 的回覆。這是另一次開機，不是同一場。
- 依據是 CPU 重播證明：OFF 和 cand2 一致，而且用同一份 index、同一個模型、temperature 0。
- 這樣量不到「開機之間的差異」（drift）。新增錯誤的判定要把這點列入考量。

## 一、實作內容

**開關**
- `DEXRAG_ROWNUM`，預設關閉，=1 才開啟（`mvp4.rownum_on()`）。

**列號**
- 唯一來源是 `mvp4._tagging`。
- 編號在整個請求中統一（R1、R2…）：同一列在兩個 passage 中用同一個列號，一個列號不會指到兩列。
- 列號顯示在列首：`[R12] | 5 | 6 | 0 | 1 |`。
- `shown_text` 在判斷是不是表格列時，會先忽略列首的列號。
- corpus 中沒有任何 `[R\d+]`，不會和列號混淆。

**綁定（`_text_rows`，第 2 輪重寫）**

只看 passage 頁範圍內的原始列。比對方式：

1. 用整列的儲存格比對（同 W1/B1）。
2. 對到多條原始列時：
   - 先排除 `<!-- fig -->` 圖片轉寫裡的重複，取正文那一列。
   - 再依位置判斷：看 passage 前後的列和哪一條原始列的前後最一致，延伸最長的那條勝出。
   - 若有並列，就不給列號。
3. 對不到原始列時：試著把「跨頁續列」的兩段（同一個首格、在相鄰頁）用 `lookup_v3._cell` 接起來比對。必須剛好只有一組配對。
4. 最後該列必須能由 `row_at(c=True)` 印出。

**`row_tables` / `row_at(c=True)` 的擴充**

只有 C 會用到，W1 單獨開啟時行為不變：
- 沒有表頭、或表頭儲存格全空的表（型號說明表）：照儲存格原樣印，不加欄名。
- 第一列被當成表頭的表（首格是 ①）：把那一列當成資料列。
- 可以指定 pieces：跨頁續列會整列印出，頁碼標成 17–18。

**列事實檢查（`row_fact`）**

列號必須在被引用的 passage 中，接著依序檢查：
1. `key` 要等於該列第一格（以 `row_cell` + `ws` 比較）。首格若印了多個參數（以 `<br>` 分隔），等於其中任何一個也算符合。
2. `columns` 每一個都要在表頭裡；沒有表頭的表必須是 `[]`。
3. 任一項不符就丟棄。丟棄原因分別是：
   - `row tag not in passage`
   - `key is not the row's first cell`
   - `column not in the table header`
4. 不會改去猜別的列。

全部通過時：
- 依 B4 單一擁有者規則設定 `row`、`text=row_text`、`quote=原始列`。
- 印出格式和 W1 相同：標題、適用範圍、欄=值、列註、依標記綁定的表註。
- 模型自己寫的句子不顯示。
- 模型給的 `row` dict 不採信。

**W1 掛在 C 下面**
- ON 時，quote 形式的表格事實會照 C 的綁定方式（`passage_row_c`）印成那一列。
- 引文若落在多個不同的列，就不印，改走原本的數字檢查。

**散文事實**
- 維持 quote 形式和數字檢查。

**trace**
- 被丟棄的列事實會保留 `row_tag`、`key`、`columns`。

**Schema**
- ON：`anyOf [ROW_CLAIM{passage,row,key,columns}, quote 形式]`。
- OFF：`SCHEMA` 物件本身。
- `server` 只有在 ON 時才傳 `schema=`。`matrix.py` complete1 的包裝函式改成接受 `**kw`。

**W2**
- 只取 2013bed 中 `DEXRAG_ONESERIES` 預設開啟的部分。W1 仍預設關閉。
- `replay.py` 固定設定 ONESERIES=0（重現 run 1）。
- `deploy/config.py` 的 `ENGINE_ENV_ABSENT` 加入這兩個開關。

**效能**
- `_split_rows`、`_text_rows` 加了快取。
- 654 個請求中，產生 prompt 的時間 p95 為 0.022 s。

**index**
- `index/`、`index_mvp3/` 是實體目錄，和 `cand2_index.json` 逐檔 sha256 相同。

## 二、Prompt 變更

新檔 `mvp4_prompts/claims_system_rownum.txt`，只在 ON 時使用。OFF 的 prompt 一字未改。和 `claims_system.txt` 的差異：

```
-  {"text": …, "passage": …, "quote": …}
+  a table fact (rule 9): {"passage": <the passage number>, "row": <the row tag, e.g. "R12">, "key": <that row's first cell>, "columns": [<column names from that table's header row>]}
+  any other fact: {"text": …, "passage": …, "quote": …}   (原句不變)
-8. … never the "[適用：…]" line or the "欄名=值" line.
+8. … never the "[適用：…]" line, the "欄名=值" line or a row tag.
+9. A table data row starts with its row tag, for example "[R12] | 5 | 6 | 0 | 1 |". A fact read from such a row is a
+   table fact: give the passage, the row tag, the row's first cell copied exactly as "key" (here "5"), and the header
+   names of the columns that answer the question, copied from that table's header row ("columns": [] when the table
+   has no header row); write no "text" and no "quote". The whole row is shown to the customer as the manual prints it.
+   Pick the row whose own cells match the question's conditions. Rules 3 and 4 apply: one claim per row.
```

## 三、測試（都是先寫測試，先看到失敗，再修到通過）

**第 1 輪**
- 修改前：基底 + 最終測試檔，26 failed / 7 passed。
- 修改後：31 passed。
- 證據：`evidence/tests_before_base.txt`、`tests_after_cand3.txt`。

**第 2 輪**
- 修改前：用前一版的程式跑，28 failed / 8 passed。
- 修改後：test_rownum、test_rowprint、test_rowprint_server、test_assemble3、test_s1_same 共 62 passed。
- 證據：`evidence/tests_round2_{before,after}.txt`。

**test_rownum（25 個，不需要 torch）涵蓋的情境**

（全套測試和 dry run 是在「首格多參數」這項修正之前的 clone 上跑的。之後只改了 `row_fact` 的 key 比對和 `assemble3` 的 pairs 欄位，修改後已重跑相關測試，並在封鎖 torch 的情況下跑過三種環境設定。）

列號本身：
- 列號穩定、唯一。
- 列號在列首。
- 重複表頭的顯示和 C 之前相同。

依位置分辨相同儲存格的列：
- dev-ss 第 4 頁有兩處 `|1|2|0|0|`（src 244 與 253），能分辨出是哪一處。

原本印不出、現在有列號的列：

| 情況 | 例子 |
|---|---|
| 表頭儲存格全空 | dev-ss ① |
| 第一列被當成表頭 | bvp-ss-zh ① |
| 圖片轉寫重複了正文的表 | OMJ1E，取正文 src 105，標題 IO，不是 UART |
| 兩張表有完全相同的列 | AFS Hall src 585 與 Encoder src 616 |

丟棄規則：
- 列號不在 passage。
- 首格印了兩個參數（`01-02<br>01-18`，np-029 的 passage）：給 `01-02`、`01-18` 或整格都接受，給下一列的參數則丟棄。run 2 的 fact passage 中，有 446/10,953 個有列號的列屬於這種情況。
- `key` 不是該列第一格：
  - 想要 5 那一列，卻給了上一列的列號 → 丟棄；
  - np-013 借用 03-30 的列號 → 丟棄。
- 欄名錯誤 → 丟棄；沒有表頭的表給了欄名 → 丟棄。

列印：
- np-013 的 03-29 跨頁續列整列印出，頁碼 17–18。
- 相鄰列加註記：dev-ss `|5|6|0|1|` 和它的鄰列、AFS L65/L66 的 MOQ、bvp-ss-en L86/87 的 NOTE *1、4603h 的範圍警語。

其他：
- W1 掛在 C 下面。
- 散文事實走數字檢查。
- B4 單一擁有者：truth_check（strict、lenient 兩種）、reason、flow.messages、flow.ask、render 都只看到已檢查的列。

**test_rowprint**
- 固定 `DEXRAG_ROWNUM=0`，只測 W1 單獨開啟的情況。
- torch 被封鎖時，test_rowprint + test_rownum 共 49/49 通過。環境變數未設、`ROWPRINT=1`、`ROWNUM=1` 三種都通過。

**全套測試（scratch clone）**
- 基底：160 failed / 848 passed / 20 errors。
- cand3：159 failed / 890 passed / 20 errors。
- **沒有新增失敗 ID。** 少掉的那 1 個失敗是環境差異：基底是 git archive，沒有 git。
- 證據：`evidence/full_suite_vs_base.txt`。

## 四、OFF 一致性證明

`eval/c_rownum/offcheck.py` 會：
- 用 run 2 每一列自己的 trace，重建 OFF 回覆；
- 算出 fact route 送出的請求（messages + schema）的 sha。

在 cand2 基底和 cand3 各跑一次，兩邊都是 729 列、654 個請求，不一致的都只有 `[dp-024, ds2-004]`（run 2 原本就有）。兩份輸出用 `cmp` 比對，**完全相同**：
- 727/729 個 OFF 回覆等於 run 2 存下的回覆；
- 每一列的 sha 相同；
- 654 個請求的 sha 相同。

第 2 輪修改後重跑，結果仍然相同（`evidence/off_cand{2,3}.jsonl`）。

**範圍**：S1 路徑用的是存下的回覆。所以第七節 S1 修正改到的 9 列不在這個證明範圍內。

## 五、CPU 列號覆蓋

**目標列（191 個）**
- 見第〇節。
- 所有 run 2 引用過的新題組 passage 的列號：`evidence/tags_new_sets.jsonl`。
- 剩下需模型選列的 7 個：`uncovered.jsonl`。

**run 2 所有 fact passage 的資料列（1581 個 passage，11,931 列）**
- 有列號的：10,997 列（92.2%）。
- 和前一版比：新增列號 924 列，原有列號**改綁 0、遺失 0**。
- 仍沒有列號的列，原因如下：

| 原因 | 列數 | 程式能否處理 |
|---|---|---|
| 位置也判斷不出的重複列 | 483 | 不能（真正內容相同的表） |
| 首格空白（合併格或續行） | 263 | 不能 |
| 表頭部分空白 | 137 | 未處理 |
| 表頭列 | 41 | 不需要 |
| 對不到原始列（文字被改過） | 5 | 不能 |
| 子表頭 | 4 | 不能 |
| 跨表切開 | 1 | 不能 |

- 首格空白、內容相同的表這兩類，要改 corpus 才能處理。corpus 已凍結，本次沒有改。
- 這 191 個目標列都不需要改 corpus。

## 六、p95 延遲估計

- 每個請求平均 92 個列號。
- 輸入 token 估計（以 Qwen3 tokenizer 代估）：

| 項目 | 數值 |
|---|---|
| 平均 | 7,322 → 7,926 |
| 增量平均 | +604 |
| 增量 p95 | +1,163 |
| 增量最大 | +1,490 |
| ON 最大 | 19,945（< 24,576 上限） |

- 用 run 2 擬合的模型：`llm_s = 0.034 + 0.000318·in + 0.02367·out`。
- fact p95 從 13.84 s 變成約 **14.13 s**，遠低於 30 s 上限。
- 列事實的輸出比 quote 短，所以這個估計偏保守。
- **未驗證**：GPU 上的實際延遲。

## 七、S1 same-value fix

**問題**（`docs/briefs/2026-12-16/noprod_clarify_diag.md`）

S1 比對各系列時，只看模型的句子。句子只帶參數編號，所以：
- np-024、026：內容不同，卻被判成「數值相同」。
- np-029：EV 有 passage，卻沒有 claim，被無聲略過。

**修正**（`infer_scope.py`，結構修正，不是答案過濾器；`decide()` 沒改）
- `s1_printed`：改成比對 claim 的 quote 實際印出的內容。若是表格列，用 `series_check._view` 切出問題所問的那個參數，並去掉產品名稱。
- `s1_values`：某系列的 passage 印有該參數、卻沒有通過的 claim 時，記為空集合，結果是 `s1_uncomparable`（反問型號）。
- 若完全沒有通過的 claim，維持原本的 `s1_none`。

**測試**（`test_s1_same.py`，用 run 2 的真實輸入 `eval/s1_same/fixtures.json`）
- 修改前 3 failed，修改後 6/6 通過。
- 涵蓋：
  - np-024、026 → 反問（differ）；
  - np-029 → 反問（uncomparable）；
  - np-029 拿掉 EV 之後，4 個系列的 Hall 序列真的相同 → 仍回答「same value」；
  - dn-024（中英文 85% RH）→ 仍是 same。

**重播 63 個 S1 列**（`eval/s1_same/s1_replay.py`）
- 修改前：63/63 和 run 2 一致。
- 修改後只有 9 列不同。真正改變狀態的只有 np-024、026、029（answer → clarify）。
- 另外 6 列原本就是 clarify，只是換了一種反問文字：np-022、023、025、027、030、mvp3-252。
- mvp3-252 屬於 511 題，所以 ON 與 run 2 OFF 的配對會因為這個修正而不同，這不是 C 造成的。
- 其他合法的 same（dn-022/024/025/026、dsc-002/004/005/013/015）都不變。np-020 不變。
- W2 的 19 題都不經過 S1。
- test_s1_gate、test_oneseries、test_job 全部通過。

## 八、S5 start fix

**修正**
- `deploy/auth.py` 新增 `show <user>` 子命令。
- `ensure_user`：
  - 使用者不存在 → add；
  - 使用者存在 → set-password；
  - 角色或等級不同 → Refused，訊息附原因。
  - 每建立一個使用者就寫一次 `creds.json`。
- 新增 `HostError`：`failed()` 只公開 Refused 和 HostError 的訊息，避免把秘密帶出去。
- start 失敗時，寫出 `pub/start/evidence.txt`，內容包括：
  - vLLM 的 `systemctl status` / `show`；
  - `journalctl` 最後 80 行，web 最後 40 行；
  - `driver.err`、`commands.log` 的結尾。

**測試**（`eval/run2/test_s5.py` 新增 4 個測試）
- 先建立全部使用者，再用沒有 creds 的新工作目錄跑 → 修改前 3 failed，修改後通過。
- deploy venv 全套測試：基底 27 failed，cand3 22 failed，**沒有新增失敗 ID**。TestFix4Launcher 在基底也失敗。
- 證據：`eval/run2/evidence/s5_deploy_tests_{base,cand3}_final.txt`。

**未驗證**
- run 2 失敗的真正原因仍是推論，主機上沒有跑過。

## 九、--run3 計畫

**範圍**
- 依協調指示，只跑 ON：s1pop 加上 14 個題組，共 729 題。順序是新題組先跑，再跑 s1pop，最後是其他題組。
- 若要加 OFF，用 `RUN3_OFF="set …"` 指定題組（預設不加）。
- 開關設定：
  - ON 列（`<set>_rn`）：`DEXRAG_ROWNUM=1`，W1 經由 C 自動掛在下面。
  - ONESERIES 開，W0 trace 開，S5 和 run 2 相同。

**時間與費用**
- 估計：ON 130.5 分鐘 × 1.1 + 5 + 10 + S5 43 = **202 分鐘**（cap 240）。
- 最晚 17:28 開主機，才能在 21:00 前跑完。
- 費用：約 3.5 小時 × US$3.25 ≈ **US$11.5**。

**dry run**
- 在 scratch clone 跑，**通過**（exit 0，沒有送出任何東西）。
- 輸出：`evidence/dryrun_run3_scratch.out`。
- PM commit 之後，要在 cand3 本身再跑一次。

**跑完後**
- 指令：`DEXRAG_MVP=3 python eval/run3/assemble3.py --run gpu_job/run3/out --run2 gpu_job/run2/out --out gpu_job/run3/assembled`
- 會產出：
  - 新題組的 rate（含丟棄的列事實）、停止規則、各類別數字；
  - 給盲評的 `pairs.jsonl`，每一組都標上 `path` 和 `gate`。S1 路徑的差異來自 S1 修正，不是 C 造成的；
  - rescue 10 題、unanswered 5 題、ds2-001、ds3-018；
  - p95。
- 新增事實錯誤數、511 題的通過率、hazard，要兩位盲評判定。

## 十、未驗證、要注意

- vLLM 0.32 對 `anyOf` 的支援沒有在 GPU 上測過。建議看 run 3 第一列的 `llm_raw`。
- 模型選列是否正確，只有 GPU run 3 才知道。`key` 檢查擋不住「語意上選錯的兄弟列」，例如 PDO sub-index 只差一號的相鄰列。
- OFF 基準不是同一次開機，drift 量不到。挑戰審查建議的雜訊定義（ON 錯，且 run 2 OFF 沒錯）要事先寫進規格。
- 盲評量約 600 題以上 × 2，需要事先排定。
- 本輪沒有經過獨立審核（reviewer / rag-reviewer）。

## 檔案

**修改**
- `mvp4.py`、`demo/server.py`、`infer_scope.py`
- `gpu_prod1.py`、`deploy/auth.py`、`deploy/config.py`
- `eval/run2/s5.py`、`eval/flow1/matrix.py`
- `gpu_flow1.sh`、`flow1s2_launch.sh`
- `eval/w1_rowprint/replay.py`
- 測試：`test_rowprint.py`、`test_rowprint_server.py`、`test_oneseries.py`、`test_answer1.py`、`test_s1_gate.py`、`test_reason1.py`、`eval/run2/test_s5.py`、`eval/flow1/test_job.py`

**新增**
- `mvp4_prompts/claims_system_rownum.txt`
- `test_rownum.py`、`test_s1_same.py`
- `eval/c_rownum/{offcheck,coverage,fallback}.py`
- `eval/run3/{assemble3,test_assemble3}.py`
- `eval/s1_same/{s1_replay.py,fixtures.json}`
- 證據資料夾：`eval/c_rownum/evidence/`、`eval/s1_same/evidence/`、`eval/run2/evidence/`

## 十一、審查修正 round 3

依 PM 2026-12-16 的四項決定修正。每項先寫測試、在未修改的程式上跑出失敗，再修。證據放在 `eval/c_rownum/evidence/round3/`（以下簡稱 `r3/`）和 `eval/s1_same/evidence/`。

**1. 丟棄的列事實一律算進分母**（`mvp4.check`）
- 問題：`check()` 先 pop `row`，再因 passage out of range 直接 return，此時 `row_fact` 還沒設 `row_tag`。結果 `assemble3.table_facts` 沒算到這一筆，rate 偏高。
- 修正：在 C 開、fact 路由下，任何檢查之前先判斷是不是列形式（沒有字串 `quote`、有 `row`），是的話先記 `row_tag`。`key`、`columns` 原本就留在 claim 上，dropped 紀錄（trace）看得到。`row_tag` 只由 `check()` 設，`row_fact` 不再設。OFF、S1、reason 路由都不受影響。
- 測試：
  - `test_rownum.py::Facts::test_a_row_fact_dropped_on_any_path_still_carries_its_tag_key_and_columns`：passage 9、passage 0、tag 不在 passage 三種情況。
  - `eval/run3/test_assemble3.py::TableFacts::test_a_row_fact_dropped_for_its_passage_counts_in_the_denominator`：PM 給的重現，2 個 passage，claim 為 `{"passage":9,"row":"R1","key":"x","columns":[]}`，結果為 `dropped: row form: passage out of range` = 1，rate 0.0。
- 修改前失敗：`r3/test_rownum_before.txt`。修改後通過：`r3/test_rownum_after.txt`。

**2. 欄名只記錄，不再當作丟棄的理由**（`mvp4.row_fact`）
- 刪除「column not in the table header」這個檢查。不論欄名寫什麼，都印出整列；欄名原樣留在 claim 上。安全性仍由 row tag 和首格 `key` 比對保證，`key` 檢查沒有改。
- 測試：`test_a_column_not_in_the_header_is_dropped` 改成 `test_column_names_are_recorded_and_never_drop_the_row`，涵蓋：
  - SW2 表的各種錯欄名和 `[]`；
  - ls-003 型的無表頭表（DEVSS），`["產品別"]`、`["1"]`、`[]` 三種寫法都會印出該列。
- 修改前 6 個 subtest 失敗，修改後通過。證據與第 1 項相同。
- 規格出入：主目錄的規格原文仍寫「欄名須在表頭」。這次以 PM 決定為準，規格本文沒有改（不在本 worktree 範圍）。`mvp4_prompts/claims_system_rownum.txt` 仍請模型填 `columns`，沒有改。

**3. S1：每個 quote 都改用它在 passage 裡所在的列比對**（`infer_scope.s1_printed`、`s1_values`）
- 問題題的 key 存在時，一律在該 claim 的 passage 裡找「含有這段 quote、也印有該 key」的表格列，不再拿 quote 自己的格子比。
  - 比對方式與 `check()` 相同：`retrieve.opened` + `ws`，配上 `retrieve.with_printed` + `mvp4.has`。
  - 找到的列用 `series_check._view` 切到該 key 再取 token；找不到就是空集合，`decide()` 判為 `s1_uncomparable`。
  - 完整列的 quote 找到的就是它自己那一列。片段（例如 "100"，或截斷的 `| 06-01 | Stop time |`）則看整列。
  - 第一版只處理沒有 `|` 的片段，截斷的列仍走 quote 自己的格子，會兩邊都只剩 `{06-01}` 而判成 s1_same。這一版已一併修正（修改前的失敗見 `test_round3b_before.txt`）。
- 問題題沒有 key 時：照舊用 quote 的 token（dn-024 仍是 s1_same）。這部分不在 PM 的指示範圍內，沒有改。
- 測試：`test_s1_same.py::SameValue::test_round3_a_fragment_quote_compares_the_row_it_sits_in_never_the_fragment`，題目為「06-01 的預設值是多少？」。
  - passage 文字是合成的：真實的 06-01 列預設值是 1 和 101，而且 BVP 的 chunk 裡沒有 "100"，check() 會把字面上的 "100" quote 丟掉。
  - BVP、DEV 都只 quote "100"：
    - 兩邊都是散文句（"100 ms" / "100，單位 0.1 s"）：修改前 s1_same，修改後 s1_uncomparable。
    - 兩邊是不同的表格列：修改前 s1_same，修改後 s1_differ。
    - 兩邊是相同的表格列：仍為 s1_same。
  - quote 是截斷列（`| 06-01 | Stop time |` / `| 06-01 | 停止時間 |`），兩邊的列不同：修改前 s1_same，修改後 s1_differ；兩邊的列相同時仍為 s1_same。
  - np-024、np-029（拿掉 EV）、dn-024 的結果不變。
- 證據：修改前 `eval/s1_same/evidence/test_round3_before.txt`、`test_round3b_before.txt`；修改後 `test_round3_after.txt`（含 test_s1_gate、test_oneseries，56 passed）。
- 連帶變化：np-026 的 EV claim quote 的是散文句，gate 從 s1_differ 變成 s1_uncomparable（仍是 clarify），已更新對應測試的預期值。
- run 2 S1 列重放（`eval/s1_same/s1_replay.py`，63 列）：與上一輪的 `replay_after.jsonl` 相比，只有 2 列改變，都是 clarify → clarify：
  - np-020：s1_differ → s1_uncomparable
  - np-026：s1_differ → s1_uncomparable
  - 9 列 s1_same 維持不變。
  - 證據：`eval/s1_same/evidence/replay_round3.jsonl`、`replay_round3_vs_round2.json`。

**4. --run3 開跑前的快速檢查**（`eval/run3/probe.py`、`gpu_flow1.sh`）
- `gpu_flow1.sh` 只在 `FLOW1_RUN3` 時，於 vLLM ready 之後、729 列之前，以 `DEXRAG_ROWNUM=1` 執行 `eval/run3/probe.py`：
  - 送出一個 fact 請求，組法與 `demo/server.py call_llm` 相同：`mvp4.messages(rows=True)`、`response_format` 帶 `fact_schema()`（anyOf）、temperature 0、seed 0、模型的 chat template。
  - HTTP 錯誤、回覆不是 JSON、或回覆不符合 schema → exit 1 → `refuse`。之後由既有的 `finish` trap 寫 DONE（exit_status 1）並 `sudo shutdown -h now`，沒有新增關機路徑。
  - 原始回覆存在 `out/run3_probe.json`。
- schema 驗證用內建的小型驗證器，因為主機的 venv 不一定有 jsonschema。本機用 jsonschema 交叉比對 8 個樣本，結果一致。
- 測試：
  - `eval/run3/test_probe.py`：假的 127.0.0.1 伺服器。HTTP 400、HTTP 500、非 JSON、缺欄位、多一個欄位、錯誤的 enum 都 exit 1；row 形式、quote 形式、insufficient 都 exit 0，而且請求帶有 anyOf 和 row tag。
  - `eval/flow1/test_job.py::TestJob::test_run3_probes_the_c_schema_once_before_the_rows_and_a_failed_probe_stops_the_host`：probe 只跑一次、在 matrix 之前、`ROWNUM=1`；probe 失敗時沒有跑任何列也沒有跑 S5，DONE 為 1，最後一個指令是 shutdown；run 2 不跑 probe。
- 修改前失敗：`r3/test_probe_job_before.txt`。修改後：`r3/test_probe_job_after.txt`，test_job 沒有新增失敗，原有的失敗與基底相同。
- 未驗證：真正的 vLLM 0.32 對 anyOf 的反應，要到 GPU run 3 開機時才知道。probe 失敗時，這次開機只花 vLLM 載入時間加關機時間。

**重跑結果**
- coverage：**184/191（96.34 %）**，不變。`r3/cov/coverage.json`、`r3/coverage.log`。
- fallback（run 2 輸出全是 quote 形式，欄名修正不影響）：`c` 188/195 = **96.41 %**，`w1` 84.1 %，`c_no_w1` 0 %，與上一輪相同。`r3/fallback.json`。
- offcheck：729 列、654 個請求，mismatch 只有 `[dp-024, ds2-004]`（run 2 原本就有）。`r3/off_cand3_round3.jsonl` 與 `evidence/off_cand2.jsonl` 用 `cmp` 比對**完全相同**。
- 指定測試：`r3/targeted_after.txt`。失敗都在 test_job.py，而且都是基底原有的失敗。
- 全套非 deploy 測試：159 failed / 899 passed / 20 errors，**沒有相對於基底的新失敗 ID**；基底的 `TestUploadCheck::test_index_proof_write_refuses_a_commit_that_is_not_head` 這次通過。`r3/full_suite_vs_base.txt`、`r3/full_suite_round3.txt`。
- --run3 dry run（scratch clone `/data/tmp/c3-scratch/dry`，commit 69e745a = cand3 round 3 最終程式（之後只改了這份報告與證據檔），`FLOW1_REPO` 指向 clone）：**通過**，exit 0，沒有送出任何東西。`engine.tgz` 內含 `eval/run3/probe.py`，`infer_scope.py` 與 cand3 相同。輸出：`r3/dryrun_run3_scratch.out`。PM commit 後要在正式 tree 再跑一次。
- 主目錄：前兩次啟動沒有設 `FLOW1_REPO`，launcher 先 `cd /data/Dexmart/rag`，在 `git status` / `git cat-file` 檢查時就拒絕了（index proof 不是 HEAD 追蹤的檔）。之後查過：`/data/Dexmart/rag` 在那之後沒有任何檔案被寫入，`git status` 乾淨。
- 本輪沒有經過獨立審核。
