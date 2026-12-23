# 換手冊步驟

工程部交回正確的手冊時照這份做。工具是 `corpus_v3/swap.py`，演練結果與實測時間在 `docs/briefs/2026-12-22/swap-rehearsal.md`。

每一步標明誰做：**程式**（下指令、看結果）、**人判讀**（操作員或 Claude 看頁面決定）、**GPU**（要開 GPU 主機）。

## 先知道的事

- 工具不會改手冊內容、不會改答案鍵、不讀封存題，也不會上線。它負責找出要看的地方；列出來卻沒有處理、也沒有寫確認的，`verify` 不會通過（第 12 步）。
- 每一步都檢查前一步的產物，不符就印「停止：」和原因。修好後重跑同一步即可。
- `snapshot` 一定要在改任何檔案之前跑。漏了就沒有「換版前」可比。
- 圖裡的字程式讀不到。有圖的頁只要不是逐點相同就會列出來請人看，不靠「差異夠不夠大」判斷：一個腳位數字的差異比重新輸出整份 PDF 還小。
- 會寫檔的步驟（`snapshot`、`register`、`gates`、`rebuild`、`pin`、`verify`）在 `/data/Dexmart/rag` 會拒絕執行。
- 勘誤表的「AI判讀」值在工程部回覆前不進語料。工程部交回的 PDF 印什麼，語料就寫什麼。

## 準備

1. **程式**：開一個隔離的 worktree，不要在 `/data/Dexmart/rag` 做。

   ```
   git -C /data/Dexmart/rag worktree add /data/tmp/dx/swap-NEW -b manual-swap master
   cd /data/tmp/dx/swap-NEW
   unset PYTHONPATH
   ```

   由 Claude 修改時，先把這個路徑登記到 `/data/Dexmart/rag/.claude/hooks/rag_guard_override.json`（路徑、到期時間、理由、操作員原話），不然編輯會被擋。

2. **程式**：把現行索引與測試要用的檔案補進來（索引不在 git 裡）。印出 `MISSING` 或 `DIFFERS` 就先處理。

   ```
   /data/Dexmart/rag/.venv/bin/python run_tests.py --setup /data/tmp/dx/cand3 /data/Dexmart/rag
   ln -s /data/Dexmart/rag/驅動器手冊2 驅動器手冊2
   ```

   `index`、`index_mvp3` 必須是實體目錄；是 symlink 的話 `rebuild` 會拒絕。

3. **人判讀**：把工程部交回的 PDF 放進新的資料夾，例如 `/data/Dexmart/rag/驅動器手冊3/`，不要蓋掉 `驅動器手冊2/`。然後在 worktree 建連結：

   ```
   ln -s /data/Dexmart/rag/驅動器手冊3 驅動器手冊3
   ```

   `docs.json` 會記相對路徑，所以連結名稱要和主目錄的資料夾同名；PDF 不在這個 checkout 的路徑下時，`register` 會停下。沒改版的手冊可以不放，它們繼續用 `驅動器手冊2/`。

以下指令都在 worktree 根目錄執行，`W` 是放中間結果的資料夾，整次換版用同一個：

```
W=/data/tmp/dx/swap-NEW-work
```

## 步驟

### 1. 存下換版前的狀態（程式，約 2 分）

```
/data/Dexmart/rag/.venv/bin/python corpus_v3/swap.py snapshot --work $W
```

語料或高風險附表有還沒提交的修改時會停下。存下 src、版面檔、索引、高風險附表，並跑一遍現有檢查當基準。之後只有「新增的問題」才算問題。

### 2. 比對新舊手冊（程式，每本 1～40 秒）

```
/data/Dexmart/rag/.venv/bin/python corpus_v3/swap.py diff --work $W --new 驅動器手冊3
```

- 檔名改了、程式認不出來時，加 `--pair bvp-ss-zh=路徑/新檔名.pdf`（可重複）。
- 兩個子資料夾有同名但內容不同的 PDF，或副檔名是大寫 `.PDF`，會停下並印出路徑；整理好再跑。
- 工程部有交回勘誤表 xlsx 時，加 `--xlsx 路徑/勘誤表.xlsx`；以他們填的正確內容為準。
- 結果在 `$W/diff.md`：每本哪些頁改變、重排、搬頁、影像不同，以及勘誤表 358 項逐項「已照改／改成別的值／部分照改／沒改／需人判讀」。

### 3. 看比對結果（人判讀）

照 `$W/diff.md` 看：

- **改成別的值**：工程部改的和我們建議的不同。以新手冊為準，但逐項開頁面確認。
- **需人判讀**：手冊有新版而文字層找不到這一處（多半在圖裡），或正確內容不是單一個值。開頁面看。這些項目在第 12 步要逐項確認。
- **已照改**：對照表上的舊文與新文掃一眼。程式只確認錯的文字不見了、正確值出現了，不保證整句通順。
- **重排**：字完全相同，只有行或順序不同。兩個值對調也會落在這裡，所以要對頁面。
- **有圖或影像不同，要看圖**：有圖的頁，內嵌影像逐位元相同、而且整頁畫出來逐點相同才免看；沒有圖的頁，影像明顯不同或疊不起來才列。工程部若把整份 PDF 重新輸出，有圖的頁會全部列出（現行 28 本共 951 頁，其中 326 頁有圖）。
- **沒改**：語料裡的修正與註記保留。

`diff.md` 列出「清單上沒有的 PDF」，而且不是改檔名時，那是新增的手冊。這份流程不處理：先把改版的手冊換完，再另外開工作加入新手冊，做法見 `corpus_v3/UPDATE-2026-11-22.md` 的 `omj1e-ss`。先登記再跑會停在 `snapshot`，因為它還沒有版面檔。

### 4. 列出受影響的地方（程式，約 5 秒）

```
/data/Dexmart/rag/.venv/bin/python corpus_v3/swap.py impact --work $W
```

結果在 `$W/impact.md`。第 7、10、11 步照它做。

### 5. 登記新 PDF（程式）

```
/data/Dexmart/rag/.venv/bin/python corpus_v3/swap.py register --work $W
```

**人判讀**：版次有變的手冊，照畫面印出的頁尾手動改 `corpus_v3/corpus.json` 的 `version`。改了版次，那一本所有段落的編號都會換，這是正常的。

### 6. 重建版面檔（程式，每頁約 6～23 秒，需要約 2 GB 記憶體）

```
/data/Dexmart/rag/.venv/bin/python corpus_v3/swap.py gates --work $W
```

一次處理一本。和其他工作共用電腦時，前面加 `flock /data/tmp/dx/sys1/.heavy.lock`。印出「框或類型改變」的圖，第 7 步要重對圖區塊。

### 7. 清理改過的頁（人判讀，最花時間）

1. 產生草稿，搬過的頁已重新編號，並列出要處理的頁。只列不改的頁，之後要在 `verify` 逐頁確認：

   ```
   /data/Dexmart/rag/.venv/bin/python corpus_v3/swap.py draft --work $W
   ```

2. 把 `$W/draft/<doc_id>.md` 複製到 `corpus_v3/src/<doc_id>.md`，照 `$W/draft/todo.json` 列的頁改。規則見 `docs/PIPELINE.md`、`corpus_v3/BRIEF.md`、`corpus_v3/READ2.md`。
   - 內容改變的頁照新版重寫。
   - 頁首頁尾變了，改 src 第一頁的版次與日期。
   - 帶數值的點陣圖，由另一個沒看過你讀值的 agent 只看圖重讀，寫 `corpus_v3/figs/<doc_id>/<圖 id>.read2.json`。
3. 處理 `$W/impact.md` 的「註記」「檢查豁免」「修正清單」「AI 判定」：新版已改正的，刪掉 src 裡的 `[原印 …]`、`[中英版不一致：…]`，以及 `docs/manual-fixes-*.json`、`corpus_v3/waivers/`、`corpus_v3/ai_rulings.json`、`corpus_v3/page_conflicts.json` 對應的項目。還成立的，把頁碼改成新版頁碼。
4. 抽查：由另一個 agent 拿新 PDF 對改過的頁。

### 8. 重建語料與索引（程式，約 12 秒）

```
/data/Dexmart/rag/.venv/bin/python corpus_v3/swap.py rebuild --work $W
```

依序建語料、段落、查表、規格、圖譜、案例、高風險附表。結果在 `$W/rebuild.md`，列出新增、刪除、改變的段落。

- `lookup_v3.jsonl` 每次都重新建。現行檔（`30bfa88f…`）是用 12-21 改動前的程式建的，現在重建會得到 `b2524627…`；兩份載入後內容相同，PM 決定先留著舊檔。第一次換版後這個差異就消失，不是錯誤。
- 有 `typo.json` 和 `build_typo.py` 時，會一起更新錯字表裡「手冊印過的詞」，注音部分不變。這個 checkout 沒有這兩個檔就略過。
- 「丟棄」數比換版前多，代表規格或圖譜的引文對不上新語料；照 `$W/impact.md` 改 `eval/reason1/spec_parts/`、`eval/graph1/parts/`、`eval/graph1/parts_r2/` 的引文後重跑。

### 9. 高風險表格（人判讀，出現時才做）

`rebuild` 以代碼 2 結束，表示有新的或改過的表格要人決定是不是高風險，或原來登記的表不見了。看 `$W/hr_todo.json`，把答案寫進 `$W/hr_answers.json`，再跑一次第 8 步。

- `new_tables`：整筆複製過去（標題、表頭、各列文字都要在），再加上決定與理由。`dip` 寫 `"all"`，或照抄屬於指撥開關的那幾列文字；也可以用 `"pdo": true`、`"note": true`；都不是就寫 `"none": true`。
- `lost`：原來登記、現在找不到相同內容的表。確認它真的不用再登記，或已經當成新表重答，複製整筆再加 `"gone": true` 與理由。

```
[{"doc_id": "bvp-ss-zh", "title": "…", "header": "| … |", "rows": ["| … |"], "none": true, "why": "接線圖腳位，不是參數或指撥開關"},
 {"doc_id": "dev-um-zh", "title": "…", "header": "| … |", "rows": ["| … | SW1 | … |", "| … | PWR | … |"], "dip": ["| … | SW1 | … |"], "why": "指撥開關那一列"},
 {"doc_id": "dev-um-zh", "table": 4, "title": "…", "gone": true, "why": "已當成新表重答"}]
```

答案只套用到標題、表頭、各列文字完全相同的表，所以之後增減行或表都不會套錯。對不上的答案會列在 `wrong_answers`，刪掉或重答才能繼續。

表格完全沒變的，原來的登記會自動沿用。清單列出 `layout` 時，`hr.py` 的 `LAYOUT` 寫死了那本手冊的表號與行號，要手動核對。

### 10. 開發題答案鍵（人判讀）

要在驗證之前做。`verify` 會檢查答案鍵的引文還在不在原頁，沒改就會報新增問題。

1. **程式**：語料改好後再列一次，這次才看得到「引文現在在 pN」「新語料找不到引文」：

   ```
   /data/Dexmart/rag/.venv/bin/python corpus_v3/swap.py impact --work $W
   ```

2. 照 `$W/impact.md` 的「開發題答案鍵」逐題對新頁面，改頁碼、引文或答案。工具只列出，不會改。
3. 「原本拒答或反問的題」看新版是不是補上了答案。
4. 沒寫手冊與頁碼的題組（清單只給數量）程式對不到，要另外看。

改了 `eval/reason1/sheet_dev.jsonl` 要重跑第 8 步，案例索引是從它建的。

### 11. 改寫死的地方（人判讀）

照 `$W/impact.md` 的「程式與設定」「測試」逐行看。測試執行器的索引指紋由程式改：

```
/data/Dexmart/rag/.venv/bin/python corpus_v3/swap.py pin --work $W
```

### 12. 驗證（程式，約 2 分，加上全套測試）

```
/data/Dexmart/rag/.venv/bin/python corpus_v3/swap.py verify --work $W
```

重建之後又改過 src、`corpus.json`、`docs.json`、規格或圖譜引文檔、`hr_answers.json`，`pin` 與 `verify` 會停下並列出檔名，先重跑第 8 步。

共用電腦時加 `--lock /data/tmp/dx/sys1/.heavy.lock`。結果在 `$W/verify.md`，結束代碼：

| 代碼 | 意思 | 接著做 |
|---|---|---|
| 0 | 全部跑過，沒有新增問題 | 第 13 步 |
| 1 | 有新增問題 | 照清單修，從第 8 步重跑 |
| 3 | 沒有新增問題，但有檢查沒執行 | 補跑；沒補之前不算通過 |

「numbers」列出某一頁印的數字和語料出現次數不同。**每一行都要對頁面看**，這是抓抄錯數值的主要檢查。確認沒錯的（例如圖裡沒有文字層、目錄頁碼），寫進 `$W/numbers_seen.json` 再重跑：

```
[{"line": "bvp-ss-zh p5: 語料有、頁面沒有 4", "why": "4-phi5 是圖形，沒有文字層，已看圖"}]
```

「pages」列出要人處理、但 src 看不出動過的地方：第 7 步 `todo.json` 的頁若仍與草稿相同（要看圖的頁則是圖區塊仍相同），以及勘誤表每一項「需人判讀」。真的看過而且不用改的，從 `$W/pages_todo.json` 複製那一行，填上理由，存成 `$W/pages_seen.json` 再重跑。理由空白不算；每一行帶著 PDF 指紋，工程部又換一版時要重新確認：

```
[{"line": "bvp-ss-zh@5cee7c3f p4: 看圖：…", "why": "已對照新版 p4，接線圖腳位與語料相同"}]
```

### 13. 封存題

由 sealed-judge 處理。

### 14. 提交（程式）

只 stage 明確路徑：`corpus_v3/`、`hr_list.json`、`hr_registry.json`、`run_tests.py`、`typo.json`（有的話）、`hr.py`（有改的話）、改過的登記與題組。`corpus_v3/figs/` 被 `.gitignore` 忽略，新的第二次讀圖檔要另外強制加入，並核對列出的檔案數和這次新讀的圖數相同：

```
git ls-files -o -i --exclude-standard -- 'corpus_v3/figs/*.read2.json' | tee /dev/stderr | xargs -r git add -f --
```

提交後，在這個 commit 上寫 GPU 啟動器要核對的索引證明，再提交一次：

```
/usr/bin/python3 eval/flow1/data1_index_check.py --write eval/flow1/cand2_index.json $(git rev-parse HEAD)
```

它會把 `note` 寫成 `--final1` 的固定說明，不影響核對。然後照專案流程送 `rag-reviewer` 審。

### 15. GPU 主機（GPU，約 1.5～2.5 小時）

以下三項本機做不了，每次換版都要做：

1. 段落向量與 ColBERT 分數：全部段落重新編碼（1,834 段時約 90 秒，在引擎第一次載入時做）。
2. 重排分數：由主機即時計算；舊的存檔屬於舊段落，不能沿用。
3. 開發題回歸與兩位盲評。

用 `bash gpu_up.sh` 開機，照 `docs/GPU-RUNBOOK.md`。跑完一定確認主機已停。

### 16. 換上去之後

- `/data/tmp/dx/cand3/{index,index_mvp3}` 是目前產品索引的唯一來源。新索引要放到新的資料夾，並更新列出這個路徑的文件；不要蓋掉舊的，退版要用。
- `CLAUDE.md`、`docs/CODEX_BRIEF.md` 寫的「現行版 `驅動器手冊2/`」改成新資料夾。
- `docs/testing/baseline.json` 依 `docs/testing/README.md` 重建。
- 退版：把服務指回舊索引資料夾與換版前的 commit。舊索引另有一份在 `$W/old/`。

## 會過期的東西

「程式」表示工具會重建或在過期時報錯；「人」表示工具只列出位置。

| 東西 | 檔案 | 誰確認 |
|---|---|---|
| PDF 路徑、sha、頁數 | `corpus_v3/docs.json`、`corpus_v3/corpus.json` | 程式（`register`）；版次由人 |
| 頁碼與內文 | `corpus_v3/src/*.md` | 人改，程式驗（`verify`、`numbers`） |
| 圖與表格的位置 | `corpus_v3/gates/`、`corpus_v3/figs/` | 程式（`gates`）；點陣圖讀值由人 |
| 建出來的語料、頁碼對照 | `corpus_v3/*.md*` | 程式（`rebuild`） |
| 段落編號、索引 | `index_mvp3/`、`index/` | 程式（`rebuild`） |
| 修正註記與修正清單 | src 裡的 `[原印 …]` 等、`docs/manual-fixes-*.json` | 人決定，程式驗（`check_manual_fixes.py`） |
| 檢查豁免 | `corpus_v3/waivers/*.json` | 人 |
| AI 判定 | `corpus_v3/ai_rulings.json` | 人 |
| 頁間衝突 | `corpus_v3/page_conflicts.json` | 人決定，程式驗（`fixround.conflicts check`） |
| 高風險附表（段落、src、PDF 的 sha 與行號） | `hr_list.json`、`hr_registry.json` | 沒變的表程式沿用；變了的由人 |
| 高風險版面寫死的表號與行號 | `hr.py` 的 `LAYOUT` | 人（`hr_todo.json` 的 `layout`） |
| 規格與圖譜的引文 | `eval/reason1/spec_parts/`、`eval/graph1/parts*/` | 人改，程式算丟棄數 |
| 圖面尺寸標註清單 | `corpus_v3/dimlabels/` | 人 |
| 錯字表 | `typo.json`（有才做） | 程式（`rebuild`） |
| 產品別名、簡稱、公司確認事實 | `corpus_v3/product_registry.json`、`short_refs.json`、`confirmed_facts.json` | 人；檔裡沒有頁碼，只在新增型號或工程部改變說法時要看，工具不列 |
| 舊勘誤檔 | `errata.json`（目前是空的） | 不用處理 |
| 勘誤表 | `docs/engineering-confirm-v5/rows.json` | 程式逐項判定，部分由人 |
| 測試執行器的索引指紋 | `run_tests.py` 的 `INDEX_SHA` | 程式（`pin`） |
| GPU 啟動器的索引證明 | `eval/flow1/cand2_index.json` | 程式（第 14 步） |
| 一次性工具的指紋 | `eval/v1fast/pool.py`、`gpu_prod1.py` 的 `CHUNKS_SHA`、`eval/h1/` | 不改；它們指的是過去的執行結果，重用工具時才更新 |
| 測試寫死的值 | `impact.md` 的「測試」 | 人 |
| 開發題答案鍵 | `eval/*/dev_*.jsonl`、`eval/mvp3_dev.jsonl` 等 | 程式列出，人改 |
| 產生題組的程式裡的引文 | `eval/*/build_*.py`、`items_*.py` | 人；只有要重新產生題組時才需要 |
| 封存題 | — | 由 sealed-judge 處理 |
| 向量、ColBERT、重排分數 | GPU 主機 | GPU（第 15 步） |
| 重放用的存檔回答 | `gpu_job/run2/out` | 不用改；只比「和換版前相比有沒有變」 |
| 測試基準 | `docs/testing/baseline.json` | 程式（第 16 步） |

## 檢查抓不到的事

- `verify.py` 的 C4、C9 用子字串比對。頁尾電話有 `9656`，語料把 95 寫成 96 也會通過。`numbers` 就是為這個加的。
- `numbers` 不看正負號：「-20」抄成「20」不會列出。
- `numbers` 只列「頁面有、語料少」和「語料有、頁面完全沒有」。語料把合併儲存格展開後，數字本來就比頁面多，這時抄錯其中一個、而錯的數字在頁面別處也有，不會列出（審查實測 482 個表格整數各加 1，漏 137 個）。改過的表格要逐格對頁面，第 7 步的抽查不能省。
- `pages` 只看 src 有沒有動過，不知道改得對不對；確認檔的理由也只由人負責。
- 同一頁兩個數字對調，次數不變，`numbers` 看不出來。人對頁面時特別注意表格的相鄰兩列。
- `gen_gates.py` 遇到不符的 PDF 只印 `SKIP`，結束代碼仍是 0；經由 `swap.py gates` 執行會停下。
- `eval.replay.replay` 預設讀 cand3 的索引；經由 `swap.py verify` 執行才會讀新索引。
- 單獨執行 `corpus_v3/verify.py`（不帶手冊名）會重寫建好的語料檔，不要在主目錄跑。
- 本機驗證不包含檢索與回答的品質，那要等第 15 步。

## 在 Windows 筆電上

整個流程要在 Linux 主機跑。2026-12-23 在 Windows 實測：

| 步驟 | Windows | 原因 |
|---|---|---|
| `snapshot`、`verify` | 不完整 | `verify.py` 要 poppler 的 `pdfinfo` 與 `pdftotext -bbox-layout`；CPU 重放與全套測試寫死 Linux 的 Python 路徑。只能加 `--skip` 跑其餘檢查 |
| `diff` | 不行 | 要 `pdftotext -bbox-layout`。Git 附的 `pdftotext` 是 xpdf，沒有這個選項 |
| `gates` | 不行 | 寫死 Linux 的 Python 路徑，另外要 `pdftoppm` |
| `rebuild` | 只差錯字表 | `build_typo.py` 要 `/usr/share` 的字典；沒有 `typo.json` 的副本可以跑完 |
| `impact`、`register`、`draft`、`pin` | 可以 | 需要前面步驟的產物 |
