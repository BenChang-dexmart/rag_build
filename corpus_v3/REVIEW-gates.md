# Review: corpus_v3 gates (reviewer agent, 2026-10-31, one pass)

Scope: corpus_v3/verify.py, gen_gates.py, build.py. Verbatim report text below. The read-only reviewer could not write the file, so claude_2 saved it.

---

結論：有阻擋問題

| 嚴重度 | 位置 | 問題 | 失敗情境 | 建議 |
|---|---|---|---|---|
| 🔴 必修 | corpus_v3/verify.py:319-323（數字）、327-329（ASCII token，經 `found`） | C11 vector 用「子字串在 squash 後的串接字串裡」比對。圖內各個字先接在一起，再拿掉空白，所以任何連續片段都會算「印在圖上」。C11 只做單向檢查；body 的 C4 後面還有反向檢查和 C3 字數比對，fig block 沒有，所以數字被換掉也不會有任何檢查抓到。 | 已實測：dev p6-f1（字是 `88.5 118.0 10.6 185.0 172.5 …`）裡，`72.5`（172.5 少了首位）、`85.0`、`0.6`、`5118` 都會通過。dev p3-f1 的字 `2 26 1 25` 會接成 `226125`，接線表裡寫錯的腳位 `61`、`12`、`22` 都會通過。token 也一樣：圖上只有 `CN12` 時寫 `CN1` 也過。結果是尺寸表、接線表的錯值無聲進入 corpus，正好違反決定 22 第 3 項「每個抽出的數字…程式核對」。 | 改成有邊界的比對：數字前後不能接數字或小數點，例如 `(?<![\d.,])x(?!\d)`。同時要能接受被 PDF 拆開的片段，否則 Codex 會遇到修不掉的 FAIL：`20 . 4`（test_vector_fig_tokens）、dev p6 `±0 . 20`、bvp p4 `140 . 50`、`+/- 0 . 20`、dev p5 `C N1`、`CN 4`、`Pow er`。做法可以是：字之間用分隔符串接，只合併同一行、間距很小的相鄰片段，再做邊界比對。另外補一個故意埋錯的近似值測試（例如 p6 寫 `72.5`、p3 寫腳位 `12`）。 |
| 🔴 必修 | corpus_v3/verify.py:324-329 | 文件和程式不一致。決定 22 第 3 項要求「每個抽出的數字與**標籤**都要在該圖的文字裡找得到，程式核對」，但 C11 只查數字和長度 ≥2 的 ASCII token，fig block 裡的中文標籤完全不查。27 份裡約一半是中文。 | 接線圖寫成 `\| CN1 \| 剎車輸入 \|`，圖上印的是 `抱閘(剎車)輸出`，C11、C12 都會通過，錯的訊號名稱直接進入回答。 | 對表頭以外的每一行，把 C9 的 `cjk_ok(run, pool[0])` 套到該圖的 words pool 上。表頭繼續免查。 |
| 🟡 應修 | corpus_v3/gen_gates.py:64-82（`under` 和 texts）；gen_gates.py:228-232 | 只有最上層的 docling text 會變成 exclusion box。docling 判成 picture children 的段落（落在過大 picture 框裡的 text cluster）不會被排除，等於重現 plan §1.4 第 3 點已否決的「框太大，內文被當成圖字，無聲漏失」。表格不受影響（tables 不濾 `under`，仍是 exclusion）。 | dev p2 的註記 `(Ver:D 起，新增接地螺絲)` 在 v2 人工判定是內文，v3 變成圖字（測試 EXPLAINED 已列出這筆）。Codex 只要寫一個只有 caption 的 block，就能把這句整個刪掉，C3、C4、C9、C11、C12 全部通過。 | docling.json 只存 children 的數量，沒存它們的 bbox 和 label，所以之後要修就得重跑全部 docling。如果要修，最好在目前這輪 docling 工作跑完之前，先把 children 的 bbox 和 label 存進 cache。之後可以把非圖色、夠長的 child text 列為 exclusion，或對它做反向覆蓋檢查（可用 waiver 放行）。 |
| 🟡 應修 | corpus_v3/gen_gates.py:219、350-353；verify.py:308-317；build.py:83-84 | 圖 id 是照位置排出來的（y0、x0），重跑 gen_gates 只會刪 PNG。read2.json 和 block 都只靠 id 對應，沒有綁定 bbox 或 PNG。 | 修 generator 後重跑（README 寫明這是正常流程），同一頁兩張 raster 圖順序對調。舊 block 和舊 read2 仍然一致，所以 C11 通過；C12 也滿足。但 figs.json 會把每個 block 指到另一張圖的 PNG，回答時顯示錯的原圖。 | read2.json 和 block 記錄 bbox 或 PNG sha，verify 比對 gate；或者在 gen 發現某頁框變動時，把該頁的 read2 標成失效。 |
| 🟡 應修 | corpus_v3/verify.py:405-406 | 對 vector 的 dimension/wiring 圖，只有 caption 的 block 就能滿足 C12，沒有任何檢查要求真的抽出尺寸或接線。 | Codex 每張圖只寫 `[圖] 標題`，所有關卡通過，決定 22 第 3 項的尺寸表、接線表完全沒有產出。 | kind 是 dimension 或 wiring、且圖內有數字時，要求 block 至少有一列數值（可用 waiver 放行）。 |

另外記一行（不算 finding）：raster 圖只比對數字。read2.json 和 block 都由 Codex 寫，「獨立第二次讀」只能靠流程保證，程式無法驗證；raster 上的標籤也沒有任何檢查。

已確認沒問題（離線檢查）：
- `pytest test_verify_v3.py` 結果 11 passed、1 skipped（ev 沒有 test gates）。
- 27 份的 PDF outline 深度都 ≤3 層；canopen-en、canopen-zh、cia402 的 TOC 都在 p2-4，沒有超過 4 層的編號，也沒有圖目錄或表目錄混進 TOC，C5 不會出現 Codex 修不掉的失敗。
- FIG_COLOURS 在 27 份新 PDF 的比例是 0 到 28 %。抽看 bvp-ss-en 和 afs-ss-en，圖色的長段文字都是接線圖上的註記，沒看到內文被染成圖色。
- waiver 的頁碼比對（`p1` 不會誤中 `p12`）、build.py 的 figs.json 行號範圍、ingest 的 `DROP_LINES` 只丟單獨一行 `[圖]`、`from verify import` 不會被 rag/ 下的同名模組蓋掉：都正常。

未檢查：gen_gates.py 和 docling 的實際輸出（依指示沒有執行）；27 份文件裡 picture children 吞掉內文的實際比例（docling.json 沒有 children 的 bbox，無法量）；ev 回歸測試（被 skip）；holdout 和封存檔；v2 程式碼本身。

---

## claude_2 fixes (🔴 only)

1. 🔴 C11 bounded match: `verify.fig_vocab` builds the figure's printed numbers and tokens from single words plus joined runs of up to 4 neighbouring fragments on one line (gap < 3 pt: `C N1`, `20 . 4`, `Pow er`). A block number or token must equal a whole printed one. Test `test_fig_near_miss_values`: dev p6 `72.5`, `85.0`, `0.6`, `5118` and p3 pins `61`, `12`, `22` FAIL; `172.5`, `±0.20`, `2`, `26` pass; `CN1` does not match `CN12`. Remaining ceiling: two separate numbers less than 3 pt apart on one line also join (e.g. `10 20` → `1020`).
2. 🔴 CJK labels: C11 now runs `cjk_ok` on CJK runs of the non-header lines against the figure's words (test `test_vector_fig_tokens`).
- 🟡 (not fixed, recorded): the docling cache now also stores each picture's child texts (bbox, label, text) for the PDFs whose docling run started after this change. The canopen-zh cache predates it. No exclusion rule uses them yet. The rest are left for the operator / later: fig id stability vs read2 binding; C12 accepting caption-only blocks for dimension/wiring figures.


## Follow-up (one, after 🔴), reviewer verbatim summary

結論：可以合併。Both 🔴 fixed, no new 🔴; pytest test_verify_v3.py 12 passed, 1 skipped (ev had no test gates at the time). 🔴1 C11 substring: fixed — near misses (72.5, 85.0, 0.6, 5118 on dev p6; pins 61, 12, 22 on p3; CN1 vs CN12) fail, correct ±0.20, 172.5, 2, 26 pass. 🔴2 CJK labels: fixed — cjk_ok on non-header lines; same limit as C9 (a wrong label may pass if its 2-char pieces are printed elsewhere in the figure). 未檢查：three 🟡 items; gen_gates.py and docling output.
