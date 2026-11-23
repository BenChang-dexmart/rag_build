# dev_proto：只靠協定手冊回答的開發題（2026-11-24）

非封存開發題，可以照它修。依據 `reviews/2026-11-24-fable-Gate2-next.md` 第 3 點：現有開發題的協定題都寫了協定名稱，沒有「不寫產品、不寫協定名稱」或「寫了產品但答案在共用 CANopen 手冊」的題目。檔案依 PM 任務指示放在 `eval/proto/`（review 寫的是 `eval/answer1/`），題型配額也照 PM 指示，不照 review (A) 的 10 題查表／10 題計算配額。

出題時沒有讀任何 `/data/*-sealed` 檔案、`docs/gate2-miss-classes-2026-11-24.md`、grades 或 miss_classes 檔；沒有跑模型；題目只依抽到的頁面內容出，與「哪些題系統答錯」無關。

## 檔案

| 檔案 | 用途 |
|---|---|
| `dev_proto.jsonl` | 78 題（68 正例＋5 ABSTAIN＋5 CLARIFY） |
| `sample_pages.py` | 抽頁程式（固定 seed） |
| `build_dev_proto.py` | 題目原稿；產生 `dev_proto.jsonl`，並自動補上 twin 引文 |
| `check_dev_proto.py` | 引文與格式檢查，印出題型統計 |
| `pdf_spot.py` | 對 PDF 抽查 10 題 |

重產：`python3 eval/proto/build_dev_proto.py && python3 eval/proto/check_dev_proto.py`

## 抽頁方式

- 手冊：`canopen-zh`（173 頁）、`canopen-en`（169 頁）、`cia402`（55 頁），頁數取自 `corpus_v3/docs.json`。
- `random.Random(20261124)`。每本手冊切成 K 個等寬區段，每段抽 1 頁：canopen-zh 45 段、canopen-en 10 段、cia402 15 段。
- 抽到的頁正規化後少於 120 字，就改用同一段的下一頁，再不行就往前找。整段都沒有可用頁時，跳過這一段。
  - 被跳過的有 canopen-zh 第 1–3 頁與 cia402 第 1–3 頁（封面與目錄）。
- 人工替換 1 頁：canopen-zh 第 156 頁只有 TwinCAT 截圖、沒有可問的事實，改用同段的第 157 頁。這項替換寫在 `sample_pages.py` 的 `MANUAL_NEXT`，重跑會得到同樣結果。
- 結果：canopen-zh 44 頁、canopen-en 10 頁、cia402 14 頁，共 68 頁。每頁出 1 題正例，該頁是這題的第一筆 gold。

## 題型

| 項目 | 數量 |
|---|---|
| 正例（`expected_gate: PASS`、`type: fact`） | 68 |
| — 不寫產品、也不寫協定名稱（不含 `corpus_v3/product_registry.json` 裡 canopen／cia402／omx 的任何別名，包括 SDO／PDO／NMT，也不含 MIT） | 35 |
| — 不寫產品，但寫了協定名稱 | 17 |
| — 寫了產品型號，答案在共用 CANopen 手冊 | 16 |
| ABSTAIN（`type: no_data`，手冊沒寫） | 5 |
| CLARIFY（`type: fact`，答案依產品而不同，題目沒寫產品） | 5 |
| 英文題（canopen-en 10 題＋負例 2 題） | 12 |

- **寫了產品的 16 題**：都來自 canopen 手冊的產品章節（DEV／M0X／BVP／OMSX OD 與 DEV 範例）。題目用手冊裡實際出現的名稱：`DEV`、`M0X`、`BVP`、`BVPC-F190CE`、`OMS1`、`OMS1C-N010RE`。
  - 除了 `M0X`，其餘都在 `corpus_v3/product_registry.json` 的別名表裡，checker 會印出 `products_not_in_registry`。
  - 這些物件（例如 1017h、3033h、1A02h、300Ah、3046h、305Bh）以 grep 確認只出現在 canopen-zh／en，產品自己的手冊裡沒有，所以答案只在共用手冊。
- **不寫產品的題目**：只從與產品無關的章節出，包括 ch 2–8、15–17 與 cia402。產品章節的頁面一律寫產品名，不會出成沒寫產品卻其實要反問的題。
  - 第 16 章 3 題（dp-024／025／026）引用的列，已用程式逐列比對 DEV／BVP／OMSX 章節同一個 index、sub-index、09-26 子表，內容一致。
  - 但 DEV 的 RPDO3 多一項，所以 dp-024 問的是「前兩個項目」。
- **twin 引文**：canopen-zh 第 17 章與 cia402 內容重複。若引文逐字出現在另一本，會把那一頁一併列入 gold，共 34 筆，避免引用另一本被算成沒命中。
- **ABSTAIN**：題目是 LSS、CAN FD、EtherCAT Distributed Clock、SDO block transfer、匯流排長度。`abstain_terms` 的每個詞都已確認不出現在全部 28 份 `corpus_v3/src/*.md`，不分大小寫，由 checker 自動驗證。
  - 另外人工看過近似詞：「線長」只出現在剝線長度；canopen 手冊只在 abort code 表提到「block mode only」，沒有 block transfer 的段數。
- **CLARIFY**：題目是 1008h 設備名稱、1002h 參考值、1003h 錯誤碼格式、100Ah 韌體版本字串、09-26=1 時 1601h 的第一項。`gold` 列出每個候選產品各自的引文，至少來自 2 個不同頁面，內容也不同。
- 欄位：`id, question, lang, type, products, gold[{doc_id,page,quote}], expected, expected_gate, notes`，ABSTAIN 題另有 `abstain_terms`。
  - 欄位沿用 `eval/graph1/dev_g3.jsonl`／`dev_g5.jsonl`（`type: fact`），`products` 與 `no_data` 沿用 `eval/reason1/ai_dev.jsonl`。
  - 那些檔沒有反問題的慣例，所以每題都加了 `expected_gate`（PASS／ABSTAIN／CLARIFY）。

## 檢查結果（2026-11-24）

`check_dev_proto.py`：**OK，0 錯誤**。

- 128 筆 gold 引文都逐字出現在所標的頁面內。正規化方式與 `eval/check_mvp_questions.py` 的 `ws`／`page` 相同（它 import 的就是這兩個函式）。
- 其他檢查也都通過：id 從 dp-001 起連號、`lang` 與題目有無中文字一致、頁碼在範圍內、正例的第一筆 gold 都是抽到的頁、ABSTAIN 詞在全語料都沒出現、CLARIFY 的形狀正確。
- 反向測試：故意把一條引文改錯字、把一個頁碼加 1、把 ABSTAIN 詞換成 `Node-ID`，checker 分別報出 `NOT_VERBATIM`、`NOT_SAMPLED_PAGE`、`ABSTAIN_TERM_FOUND`，可見檢查有效。

`pdf_spot.py`（以同一個 seed 抽 10 題正例：dp-001、006、011、018、023、029、032、049、060、061）：

- 對 `docs.json` 的 `source_pdf` 執行 `pdftotext -f N -l N`，比對第一筆 gold 引文的關鍵詞有沒有出現。
- 10 題都是**同一頁命中最多**（例如 dp-029：前一頁 0、同頁 6／6、後一頁 0；dp-006：4／9／3），md 頁碼標記與 PDF 頁碼對齊，沒有位移。
- 我另外人工核對了幾處：
  - dp-018：PDF 第 72 頁有 BVP 的 09-26=1 表格（「Reserved for BVP」、1601h）。
  - dp-023：PDF 第 91 頁有「P.S. 目前僅 OMS1 支援此指」。
  - dp-061：PDF 第 26 頁有「超出 Position demand ± 此值會開始計…」。這裡 pdftotext 的輸出是「計圍時」、md 是「計時」，推測是 PDF 抽字的問題，未進一步確認。
- 比對看的是內容，不是逐字，因為表格經 pdftotext 排版後不會和 md 逐字相同。

## 未驗證／限制

- 題目與答案鍵（`expected`）是出題者自己寫的，還沒有經過另一位審核。
- 刻意避開手冊前後不一致的地方，因此沒出 Inhibit time 單位的題（0.1 ms 與 0.1 us 混用），也沒出 PT 模式 6071h 的單位題（千分之額定電流與額定扭矩混用）。
- `M0X` 是手冊的章節名稱（「M0X OD」），不在 `corpus_v3/product_registry.json` 的別名表裡。
  - 它的 1008h 範例是 "01-M1S-K010R"，可能就是 M1，但手冊沒有明說，所以沒有改名。
  - 因此 dp-015、dp-016、dp-048 這 3 題同時在測路由能不能辨識這個名稱，不只是測共用手冊的檢索。
