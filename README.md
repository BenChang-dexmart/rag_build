# Dexmart 客服 RAG — Retrieval

現行 DEMO／Reason-1、Fact 與 Deploy 的入口與依賴見 [`docs/FILEMAP.md`](docs/FILEMAP.md)，展示操作見 [`demo/README.md`](demo/README.md)。下文保留早期檢索階段的使用與設計紀錄。

> 2026-11-09：舊階段工具已收至 `archive/<stage>/`，逐檔搬移與測試結果見 [`整理報告`](docs/briefs/2026-11-09/tidy_report.md)。封存程式保留原內容，仍綁定舊 root／freeze／資料；下方歷史命令不保證從 archive 直接執行，完整重現請使用對應歷史版本的獨立工作目錄。

## 現行測試

```bash
python3 -m pytest -q test_*.py demo/test_demo.py deploy/tests eval
```

明列測試路徑可避免 pytest 走進共享 `.venv` 與封存程式。便宜的歷史合成回歸另跑 `python3 -m pytest -q archive/GPU-1/test_gpu1.py archive/Filter-2/test_filter2.py archive/eval/test_bv5.py`；其他封存測試與原有失敗見整理報告。本次不重建索引、不寫入共享資料 symlink。

## 早期檢索階段狀態

階段名稱 2026-10-24 改為「英文名-序號（中文說明）」，舊代號保留在括號與內文（對照見 `docs/PLAN.md`）。

已完成：corpus manifest、markdown ingestion（Cleaning／Structuring／Chunking：清理、結構化、分塊、metadata、版本選擇）、Tokenizer（舊 R1）、Benchmark-1（舊 BV0）、Parsing（舊 P1）文件匯入流程（`archive/Parsing/pipeline.py`、`archive/Parsing/qc.py`；當時 6 份文件已用新流程重轉為 `-p1` 版本，操作員 2026-10-20 核准；reBot 2026-10-21 移除，現行 5 份；canopen、pji106 的轉檔修正為 `-p2`，操作員 2026-10-21 核准）、BM25-1（舊 B0）plain BM25 baseline（操作員 2026-10-20 核准）、BM25-2（舊 B1）別名／用語 ablation（操作員 2026-10-20 核准，保留 aliases + doc_product）。
待做：順序以 `docs/MILESTONES.md` Planned order（2026-10-21 修訂）為準：Benchmark-2（舊 BV1）題庫擴充 → Filter（舊 S6／B4）依產品過濾 → Trace（舊 S7）CLI → Dense-1（舊 S8，PASSED 2026-10-24）→ Fusion（舊 S9，RRF，PASSED 2026-10-24，已接上答案路徑）→ Benchmark-3（舊 BV2，dev 300、holdout 298，PASSED 2026-10-24）→ BM25-3（舊 B3，PASSED 2026-10-24，規則不採用）→ BM25-4（舊 B2，PASSED 2026-10-24，採用 hex + model）→ BM25-5（舊 G，PASSED 2026-10-24，量測後不採用）→ Dense-2 → Rerank → Benchmark-4（新保留題）→ Gate（舊 B5）→ 生成端 → 圖片描述（多模態模型，進向量庫；P1 決定 37）。

## 使用

```bash
python ingest.py              # 讀 corpus.json，輸出 index/
pytest archive/eval/test_rag.py            # ingestion 不變量
```

`index/` 內容（已 gitignore）：

| 檔案 | 內容 |
|---|---|
| `chunks.jsonl` | 每行一個 chunk：`chunk_id`、`doc_id`、`version`、`title`、`product_id`、`doc_type`、`audience`、`section_index`、`section_title`、`section_path`、`section_kind`、`has_figure`、`references`、`pages`、`block_ids`、`block_lineage`、`source_block_ids`、`overlap_block_id`、`overlap_chars`、`source_path`、`source_sha256`、`n_chars`、`text` |
| `blocks.jsonl` | 切塊前的原子 block（段落／表格），供測試驗證內容無遺失 |
| `report.json` | 各 revision 的檔案、section／block／chunk 數、清理統計、warnings |
| `cleaned/{doc_id}/{version}/*.md` | 清理後的文本，可與原始 markdown diff |

## 新文件或改版文件（Parsing，舊 P1 匯入流程）

```bash
# 一次性：轉檔環境（只有轉檔用 docling，其他程式純 stdlib）
python3 -m venv .venv && env -u PYTHONPATH .venv/bin/pip install -r requirements-convert.txt --extra-index-url https://download.pytorch.org/whl/cpu

# 1. PDF → 新 revision 目錄（raw docling 輸出、工作 Markdown、QC_REPORT.md、CONVERSION_LOG.md 範本）
python3 archive/Parsing/pipeline.py convert --doc-id pji78 --version A0-20260507-p1 \
    --pdf "tech file/PJI78-....pdf" --title "PJI78 ... 規格"            # 單檔
#   --sections '^## (\d+|17\.\d+) '   依章節切檔並保留頁碼；--sections '' 單檔加頁碼檔頭
#   --from-raw DIR                    重用先前 archive/Parsing/convert_pdf.py 的輸出（CANopen 173 頁約 45 分鐘）

# 2. 人工（或 agent）對照 PDF 看 QC_REPORT.md，修 Markdown，逐筆記入 CONVERSION_LOG.md
python3 archive/Parsing/qc.py "tech file/X.pdf" sources/<doc>/<ver>/*.md --out sources/<doc>/<ver>/QC_REPORT.md   # 修完重跑
#    再由人（不是 agent）把 CONVERSION_LOG.md 的 Approved 行改成 `Approved: YYYY-MM-DD 姓名`；姓名須列在 corpus.json 的 "approvers"

# 3. 把 update 印出的 entry 貼進 corpus.json（舊版 is_current 改 false），然後：
python3 archive/Parsing/pipeline.py update    # 驗 manifest → 驗 QC 核准 → ingest → benchmark remap/validate → pytest → B0／B1 跑分
```

頁碼對照檔：每個現行 Markdown 旁有 `<檔名>.pagemap.json`，記每一行在 PDF 的頁碼範圍（docling 逐頁輸出依序對齊，再用 pdftotext 文字層驗證並以 pdftotext -layout 再對齊一次交叉檢查，兩邊不一致的行會擋，要在 `<檔名>.pages.manual.json` 人工指定頁碼（該頁 PDF 文字層須有這一行，且落在 docling 與 pdftotext 兩者區間的聯集內，並附證據）；MILESTONES P1 決定 24–34）。Markdown 改過後要跑 `python3 archive/Parsing/pipeline.py pages <版本目錄>` 重產，否則 `update` 會擋。chunk 的 `pages` 是該段實際涵蓋的頁，`page_granularity` = `page`。

轉檔來源：`archive/Parsing/convert_pdf.py` 把 docling 相關套件版本、OCR 設定與 Hugging Face 模型 snapshot 寫進 `raw/*.pages.json` 的 `models`，頁碼對照檔以 `docling_models` 帶出；2026-10-21 以前轉的檔記為 `unrecorded`（MILESTONES P1 決定 36）。另存 `raw/<stem>.structure.json`（完整 DoclingDocument：區塊類型、頁碼、座標），以 `markdown_sha256` 綁定 raw Markdown，`update` 檢查（決定 39）。

清理（step 3，MILESTONES C1）：`python3 archive/Parsing/pipeline.py clean <版本目錄>` 對照 PDF 產生每個 Markdown 旁的 `<檔名>.clean.json`（綁定 Markdown／PDF／docling 結構檔 sha256 與 poppler 版本，`update` 檢查），記錄要刪的頁首重複標題（docling 結構檔顯示同一文字在兩頁以上的頁面頂端同一位置）與 PDF 文字層證實的假空格；沒證實的空格保留並列在 `spaces_not_verified`。ingest 套用對照檔，另以固定規則遮蔽內部網址為 `[內部連結]`、把 `- o` 項目符號改為第 2 層清單、還原 HTML 實體（表格內轉成 `|` 的實體保留）、刪除目錄列被刪後留下的孤立表格分隔線。來源 Markdown 不改；各規則次數在 `report.json` 的 `cleaning`。Markdown 改過後要重跑 `pages` 再跑 `clean`。

結構化（step 4，MILESTONES S4）：`python3 archive/Parsing/pipeline.py sections <版本目錄>` 產生 `<檔名>.sections.json`（綁定 Markdown／PDF／docling 結構檔／清理對照檔 sha256 與 poppler 版本，`update` 檢查；CANopen 約需 5 分鐘，因為 `pdfinfo -struct-text` 很慢）。內容：標題層級（有 PDF H 標籤用標籤，沒有用目錄縮排，兩者都沒有就是前一個有層級標題的子節）與 docling 文件前言區的角色（規格表／前言標題／圖面）。清理對照檔改過後要重跑 `sections`。ingest 依此給每個 chunk `section_path`、把 PJI 前言拆成規格表、前言標題、「圖面」三種節，另以固定規則：圖片夾在兩個標題中間時拆成獨立節（`has_figure`）、章首目錄清單排除（`report.json` `excluded_blocks`）、空節不產生 chunk（`headings_without_chunk`，標題留在子節路徑）、合併跨頁續表、`- a.` 子項縮排到前一個編號項下、程式碼區塊不拆、`參考 X`／`見 X` 記成 `references`（只是 metadata，不進搜尋；對不到的列在 `unmatched_references`）。`section_path` 經 ablation 未採用進搜尋（`eval/results/S4-analysis.md`）。前言區緊接目錄列的那一行（目錄標題）也以 `toc` 排除；PDF 標籤與編號深度不一致時列在 `report.json` `level_mismatches`；檔案中 ``` 行數為奇數（未閉合的程式碼區塊）時 ingest 發出警告。各規則次數在 `report.json` 的 `structuring`。

QC 關卡（`archive/Parsing/qc.py`）：Markdown 有而 PDF 沒有的數值與中文字、PDF 有而 Markdown 沒有的文字、表格列與 PDF 欄位對不上（疑似錯位），以及必須人工核對的表格頁與圖片頁；另有逐頁數值 token（需頁碼對照檔）、CONVERSION_LOG 修改後文字是否真的在 Markdown（`update` 會擋，被後版取代的列寫在「## 已被取代的舊紀錄」）、PDF 沒有的字間空格、Markdown 頁範圍外（封面、目錄）的遺漏文字（MILESTONES P1 決定 40）。程式只負責標出問題，核准前仍須人工對照 PDF。

## corpus.json

純設定，ingest.py 不會改寫。`doc_id` 是邏輯文件，`(doc_id, version)` 是一個修訂；每個 `doc_id` 只能有一筆 `enabled && is_current`。
`markdown` 可為路徑、路徑清單或 glob（相對於 corpus.json；支援 `~`）。
`format`：`dexmart-can-sections`（章節檔，檔頭有頁碼；最初複製自 dexmart-can skill）或 `docling`。
所有來源 markdown 都在 `sources/{doc_id}/{version}/`，進 git。canonical evidence 以原始 PDF 為準：轉檔錯誤以新 version 修正（舊版保留），每筆修正記在該目錄的 `CONVERSION_LOG.md`；PDF 本身的錯不改（MILESTONES 決定 20–21）。
`repeated_headings`：頁首重複的標題，保留第一次出現，其餘刪除。

manifest 驗證失敗（來源不存在、格式不支援、重複實體路徑等）會直接中止，不產生不完整語料。

## 切塊規則

- canonical 文本為 NFC（NFKC 留給檢索 tokenizer）。
- 只刪可確定的行：`<!-- image -->`／`[圖]`、設定的重複標題、含 `.....` 的目錄表列、章節檔頭註解。不因行短而刪。
- `## ` 標題切 section；section 內以空行分段、連續 `|` 行為表格 block。
- chunk 目標 1500 字、硬上限 3000 字（含標題與 overlap）。超大表格按列切並重複表頭；單列超長則切成 `table_overflow` 片段。衍生 block id 為 `{parent}:pNNN`，chunk 的 `block_lineage` 記 parent。
- 切塊（step 5，MILESTONES S5）：200 字以內、緊接表格的段落（表格引言）不會留在 chunk 結尾，跟表格進同一個 chunk；一節最後一個 chunk 只新增 300 字以內時併回前一個 chunk（不超過硬上限）。次數在 `report.json` 各修訂的 `chunking`（`intro_glued`、`tail_merged`、`glue_skipped`），設定在 `chunking_config`。`ingest.py --soft N`、`--page-split` 只供 ablation。`python3 retrieve.py --s5 <暫存目錄>` 跑 S5 ablation（chunk 目標 800、頁界切分、parent/child），結果寫 `eval/results/S5.json`；三者都未採用（`eval/results/S5-analysis.md`）。benchmark 另有 EvidenceHit@k／EvidenceMRR（top-k 裡含答案文字的 chunk）與 ReturnedChars@6。
- 產品路由（stage 6，MILESTONES S6）：chunk 帶 `product_id`／`doc_type`／`audience`（來自 corpus.json；`update` 檢查 product_spec 才有 product_id）。外部查詢只看 `audience: external` 且非 `third_party` 的 chunk（`retrieve.visible`，缺值一律排除）。開關 `product_filter`：查詢點名產品（只認 product_registry 別名）時，排除其他產品的規格書，協定文件保留；`prefix`：搜尋文字前加文件標題與章節路徑（S6 未採用，S7 重比後採用）。`python3 retrieve.py --s6` 寫 `eval/results/S6.json`。S7 重比後採用 `prefix`：`retrieve.DEFAULT` = aliases＋doc_product＋terms＋product_filter＋prefix（`python3 retrieve.py --s7` 寫 `eval/results/S7.json`）。
- 檢索 CLI（stage 7，MILESTONES S7）：`python3 cli.py "問題" [-k N] [--trace] [--prompt]`。預設每個結果一行（分數、chunk_id、文件、章節、頁碼）加縮短內文；`--trace` 加開關、查詢 token、產品路由、候選數、每個結果各 token 的分數貢獻；`--prompt` 印出之後要給生成模型的完整 prompt（規則＋完整證據＋問題）。不呼叫任何 LLM，只回答外部查詢。程式入口 `retrieve.retrieve()`（`dense=None` 為只用 BM25）。題庫外的新問題要即時算向量，需用 `.venv/bin/python cli.py ...`（只讀本機模型檔，不連網）；`--trace` 另印融合設定與每個結果在各 lane 的名次。融合後一定回傳結果（dense lane 總有最相近的段落），「文件沒有答案」的判斷留給 B5 Gate。
- Dense lane（stage 8，MILESTONES S8）：`env -u PYTHONPATH .venv/bin/python embed.py --model {bge-m3,qwen3,e5-small,gemini} [--children]` 計算向量存 `index/embeddings/<model>/`（只存 hash 與向量）；`python3 retrieve.py --s8` 以 cosine 評分寫 `eval/results/S8.json`。選中本機 `qwen3:prefix`、API `gemini:prefix`（API 只作參考，正式系統不外傳）。尚未融合，CLI 不變。
- RRF 融合（stage 9，MILESTONES S9）：`python3 retrieve.py --s9` 把 BM25（`S7-adopted`）與每個本機 dense lane 以 RRF（k=60、各 lane 前 50）融合，寫 `eval/results/S9.json`。四個本機候選（qwen3、bge-m3、harrier、granite，後兩者 fp32）在誤差內打平，依規則選最小的 `bm25+granite`；採用規則判定通過（dev EvidenceMRR +0.078）。`embed.py --model <m> --speed` 量 fp32 載入與單題時間寫入 meta.json。
- 不刪重複文字 chunk，只在同一 revision 內回報 warning。

## TODO

- PDF 不進 git（`tech file/*.pdf` 已 gitignore）。原檔在 `/data/Dexmart/tech file/`；`rag/tech file/` 是工作副本，兩者以 corpus.json `pdf_sha256` 對應（同一顆硬碟，不算異地備份）。`archive/Parsing/pipeline.py update` 檢查每個現行 revision 的 PDF sha256 與登錄欄位（MILESTONES P1 決定 14–17）。
- `.step` CAD 檔不進語料。

## Tokenizer（斷詞，舊 R1）

`tokenizer.py`：`tokenize(text) -> list[str]`，chunk 與 query 共用。NFKC＋ASCII 小寫；技術識別碼保持完整（`pji57`、`3009h`、`0x706`、`07-23`、`15.5`）；型號連字號複合詞同時輸出全詞與各段；數字＋已知單位同時輸出全詞、數字、單位；CJK 用 bigram。試用：`python tokenizer.py "PJI57 額定轉矩"`。

chunk metadata 新增：`section_key`（`preamble`｜`heading`）、`section_title` 可為 null、`section_title_source`（`heading`｜`file_header`｜`table_header`｜`preamble_header`｜`generated`）、`page_granularity`（現行一律 `page`；沒有頁碼對照檔時才是 `chapter_range`｜`document_range`｜`unknown`，`update` 不接受）。評測 ground truth 以 `doc_id + section_index`（可加 `chunk_id`）為準，不用 section_title。

## Benchmark-1（第一版考題，舊 BV0）

`eval/benchmark_v1_dev.jsonl`（dev，102 題：BV0 55 + 舊 holdout 12 + BV1 新題 35；MILESTONES BV1）：涵蓋 PROJECT_CONTEXT §十一 全部 10 類，另加 escalation（題數見 `--validate` 輸出）。每題的 ground truth 是 `relevant[{doc_id, section_index, section_title, evidence}]`（ingestion 改變後 remap 要 evidence 與 section_title 都對上才會自動移動，否則交人工；MILESTONES P1 決定 44）；`relevant_chunk_ids` 由 evidence 子字串推導。

```bash
python3 eval/benchmark.py --validate   # schema、section 存在、evidence 命中、chunk_ids 未過期
python3 eval/benchmark.py --fill       # ingestion 改變後重算 relevant_chunk_ids
```

`benchmark.run(retriever)` 接受 `retriever(question) -> [(score, chunk)]`，輸出 Hit@1/3/6、MRR、CorrectProduct@1、Contamination@1/3/6（overall 與各類別），以及 ambiguous／unanswerable 題的 top score、score margin、retrieved docs。

## BM25-1（基本關鍵字，舊 B0）

```bash
python3 retrieve.py --bench   # 跑 benchmark，寫 eval/results/B0.json（兩次執行逐位元組相同）
```

`retrieve.py`：只索引 chunk `text`，R1 tokenizer，BM25 k1=1.2、b=0.75（固定值，不依 benchmark 調整），IDF `ln(1+(N−n+0.5)/(n+0.5))`，同分依 `chunk_id` 排序，取前 6。沒有正規化、加權、過濾。（reBot 原本在搜尋範圍內以量測污染，2026-10-21 已從語料移除。）`archive/Parsing/pipeline.py update` 最後一步會自動跑分並印出，低分不會讓 update 失敗。

失敗分析：`eval/results/B0-analysis.md`（每題原因代碼，只分析不修）。

## BM25-2（同義詞、術語，舊 B1）— 別名／用語 ablation

```bash
python3 retrieve.py --bench   # 同時寫 eval/results/B0.json 與 B1.json，印出各組合分數表
```

- `product_registry.json`：產品 id → 別名（PJI57↔OMJ1…）。corpus.json 的產品文件填 `product_id`（新 revision 的 entry 要手動加上）。
- `terminology.json`：中英／簡體同義詞組，每組註明文件出處。改清單後要重跑 ablation，且需要新的盲測題。
- 開關：`aliases`、`terms`、`doc_product`；組合定義在 `retrieve.CONFIGS`，採用的組合是 `retrieve.DEFAULT`（aliases + doc_product；terms 關）。只在搜尋層加「概念記號」（`#product:pji57`、`#term:torque`），原文與 R1 token 不變。
- 盲測題：`eval/holdout_v1.jsonl`（50 題，BV1 由 agent 出題與盲驗，主線不讀題目；封存規則見 MILESTONES BV1 rule 7）。`archive/Parsing/pipeline.py update` 會一併 remap／驗證，錯誤只印題號；結果檔只寫 holdout 總分與分類分數，不寫逐題結果。結果檔的題組名為 `dev`、`holdout`。
- 分析：`eval/results/B1-analysis.md`。
