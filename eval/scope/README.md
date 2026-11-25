# dev_scope：題目沒寫產品型號的開發題（2026-11-25）

非封存開發題。客人只問協定、環境規格或一般功能，沒說型號。三種：

- `s_same`（`expected_gate` PASS）：有寫到這件事的手冊都印同一個值，系統應直接回答。
- `s_diff`（CLARIFY）：各系列的值不同，`variants` 列出每個系列的值與出處，系統應先問型號。
- `s_none`（ABSTAIN）：手冊都沒寫，系統應說沒有資料並轉人工。

出題者是 claude_2 派出的獨立出題 agent。只讀了 `corpus_v3/src/*.md`，以及 `eval/sibling/` 的 README、build script、siblib.py（看格式）。沒有讀封存題、`gpu_job/`、`reviews/`、`docs/`、其他 eval 題組或產品程式，也沒有跑模型。因時間限制（18:58 截止），題數是最低的 24 題。

## 檔案

| 檔案 | 用途 |
|---|---|
| `items_scope.py` | 題目原稿：題目、答案、引文字串（siblib `norm()` 後的寫法） |
| `build_dev_scope.py` | 產生 `dev_scope.jsonl` 並檢查；任一檢查失敗就不寫檔（引用 `eval/sibling/siblib.py`） |
| `dev_scope.jsonl` | 24 題 |

重產：`python3 eval/scope/build_dev_scope.py`（印出 `ALL CHECKS PASS 24` 與 sha256）

- `dev_scope.jsonl` sha256：`46dce26723c3573adf59db0b4da9bce85d11bb89d02a0451b16bd0a0744a73e3`

## 欄位

`id (dsc-NNN), question, lang, type ("fact"), products ([]), expected, gold[{doc_id,page,quote}], variants[{series,doc_id,page,quote,value}], trap (全部 null), answer_value (s_same) 或 null, expected_gate, scope_kind, notes`

## 檢查（build script）

1. `s_same`：gold 由程式產生——掃過 corpus 全部 28 份 md 的每一頁，凡正規化後含有任一列出引文字串的（文件, 頁）都列入 gold。所以對「該字串」是窮舉的；同一事實若用另一種寫法（例如英文版翻譯）則不會被抓到，見存疑項。`answer_value` 必須在每筆 gold 引文內。
2. `s_diff`：每筆 variant 引文必須在該文件某頁出現（取第一頁）；`value` 是引文的子字串；各 variant 的值至少兩種不同。
3. `s_none`：notes 列出的每個搜尋詞，在全部 md 中（不分大小寫）0 筆。
4. id 不重複；印出各類與語言數量。

## 統計

| 項目 | 數量 |
|---|---|
| 題數 | 24 |
| s_same／s_diff／s_none | 12 / 3 / 9 |
| 中文／英文 | 15 / 9 |

與原規格（約 20／15／10、共 45）相比，s_diff 明顯不足，這是時間不夠，不是手冊裡找不到。

## 存疑項

- dsc-003（儲存溫度 -25 to 70 degC）：只用該英文字串搜尋；其他系列若用別的寫法印不同儲存溫度，沒逐一確認，此題可能其實屬於 s_diff。
- dsc-011（Fault reset）：canopen-en 的英文對應列沒納入 gold。
- dsc-001／002：只有 OMS1、OMS2、OMJ1E、RMS1 規格書寫海拔；其他系列沒寫，算「有寫的都相同」。
- dsc-012／014：DEV、OMS1、AFS 的值相同（0~40 °C），只有 BVP 不同（-20~45 °C）；未列出 EV、LC1、M1 等的 variant。
- dsc-005 與 dsc-015 是同一事實的中英兩題。
- s_none 只做字串搜尋（corpus_v3 md），沒看 PDF 圖片內文字。
- 引文沒用專案自己的 checker 跑過（不在可讀範圍）。
