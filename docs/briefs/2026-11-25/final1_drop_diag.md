# final1「numbers not in quote」退步診斷（只用 dev 資料）— 2026-11-25

範圍：封存集機械比對顯示 final1（330d4c9）與 gpu1 相比，3 題在檢索完全相同的情況下從正確答案變成不答，原因都是 `mvp4.check` 以「numbers not in quote」丟掉 claim；整輪這個原因的次數從 5 增加到 10。本文只用 dev 集找根因、提修法並離線估計效果。沒有讀 `/data/*-sealed` 的封存題或封存回覆；`/data/final1-sealed/run/out/` 只讀了 dev 的 6 個資料夾，沒有讀 `old_off`。封存集的資訊只來自協調者轉述的機械報告（第 8 節）。產品程式沒有修改；修正只做在 `eval/final1_diag/patch.py`，用替換字串的方式產生修正版 `check`。

## 0. 結論

> **PM 決定 2026-11-25**：A＋C 寫進 `mvp4.py`。A2 沒有量到精確度，不加入；B 不採用。**不在封存集上重播來挑選修法**：用封存資料決定修法等於對考題調參，封存集只用來量最後的 GPU 重跑。實作結果見第 10 節。

- **根因**：final1 的 `check` 並沒有變嚴，資料改動也沒有讓原本合格的 quote 失效。FT-1（每個 passage 標頭加「｜適用：…」，Lookup 列加 [適用] 與「欄名=值」）和 Data-Fix-1（chunk 文字）改變了 prompt。在 temperature 0 下，模型對新的 prompt 會固定地寫出不同的 claim。一部分新寫法用到「被引 passage 裡有、但不在 quote 那一行」的數字，正好落進 `check` 原本就存在的盲點，於是被丟掉。這些盲點是：
  - 被引 passage 自己的**節標題**中的條件，例如「09-26 … = 0」。
  - **問題豁免時單位只差單複數**，例如 bit／bits。
  - **子索引的 hex 寫成十進位**，例如 `02h` 寫成「第 2 個」。
- **建議修法（A＋C）**：
  - A：被引 passage 自己的節標題中的數值可以當作依據。節號、「CiA 402」這類「字母＋數字」名稱和識別碼內的數字都先去掉，而且只接受完全相同的 token。
  - C：問題豁免時把 bits/pulses/counts 視為 bit/pulse/count。
  - 兩者都不改門檻，也沒有針對單題的規則。
- **離線效果（dev）**：
  - 重播 3 輪 55 筆被丟 claim（去重 40 句）：A＋C 救回 3 句，其中 final1 的 dt-022 由不答變成正確回答（兩句與 gold p44、p47 一致）。
  - 精確度：3,512 個「值不來自節標題」的變造 claim 中，A＋C 多接受 0 個。
  - **已知取捨（依設計的代價）**：A 會接受節標題中的值，不管它在 claim 裡扮演什麼角色。換成節標題原字串的變造在 dev 上只做得出 4 個，A 新接受其中 2 個，兩個都是角色錯置（「選 26 時」、「第 26 個」，26 其實是參數號 09-26 的一部分）。
  - 現有 112 個單元測試全過。
  - C 在 dev 沒有實例，只用合成例驗證：「11 bit／11 bits」通過，「29 bits」仍被拒。
- **不建議的修法**：B（十進位等於 quote 內 hex 值就算有依據）能救回 16 句，但最窄的版本仍多接受 48 個錯誤 claim（5 → 53），例如「參數 09-26 設為 3」只因 quote 有 `03h` 就通過。子索引寫成十進位這一類改用 prompt 處理，需要 GPU 驗證。

## 1. 資料來源與限制

| 輪次 | commit | 是否含 FT-1／Data-Fix-1 | dev 輸出 |
|---|---|---|---|
| gate2 | 4219575 | 否 | `gpu_job/gate2/dev/out/matrix.jsonl`（只有 dev） |
| dev2 | dacc7ab | 否 | `gpu_job/dev2/out/<set>/matrix.jsonl` |
| data1 | e27354f | 是 | `gpu_job/data1/out/<set>/matrix.jsonl` |
| final1 | 330d4c9 | 是（另含 FT-3a／3b） | `/data/final1-sealed/run/out/<dev set>/matrix.jsonl` |

- **被丟 claim 的 quote 沒有存下來。** `trace.dropped` 只有 reason、passage、cite、text（`demo/server.py` 組 trace 時去掉了 quote），vllm.log 也沒有存模型原文。所以文中所有「被丟的 quote」都是**反推的**：從重建的 passage 中選出與 claim 數字重疊最多的行，再用當輪的 `check` 跑一次，確認得到**完全相同的 reason 字串（包括缺少的數字）**才採用。共 55 筆，51 筆能重現；g3d-022 的第一句（0x205）與 g3d-017 在 dev2 的一句無法重現。
- **passage 重建方式**：依 `trace.chunk_ids` 逐一呼叫 `mvp4.passage()`，並依 `widen()` 的條件補回「a+b」相鄰 chunk。`series_check.mark_same` 只改 [適用] 標籤，不影響 `check`，所以沒有重現。
- **舊程式與舊 index**：用 `/data/tmp/dx/dev2`（dacc7ab 的打包副本，含 Data-Fix-1 之前的 `index_mvp3`）。HEAD 與 330d4c9 之間只差文件。

## 2. 各輪 dev 的 drop reason 統計（只計 `fact.trace.dropped`）

「numbers not in quote」次數：

| dev 集（題數） | gate2 | dev2 | data1 | final1 |
|---|---|---|---|---|
| dev（279） | 5 | 3 | 3 | 3 |
| dev_neg（40） | — | 7 | 10 | 2 |
| dev_overlap（30） | — | 4 | 4 | 4 |
| dev_proto（78） | — | 5 | 4 | 4 |
| dev_sel（40） | — | 0 | 0 | 0 |
| dev_table（40） | — | — | 2 | 2 |

其他原因（dev 279 題）：「quote not in passage」gate2 9 → dev2 9 → data1 6 → final1 5；「passage out of range」都是 2；「superseded」都是 4。final1 的 dev_neg 從 10 降到 2，是因為 FT-3a 在呼叫模型之前就反問（clarify 16 → 23）。

**dev 上看不到封存集那種 5 → 10 的上升。** 只有逐題的變化：

| 題目 | 變化 | 原因 |
|---|---|---|
| do-023 | dev2 保留 3 句／丟 1 句 → final1 保留 1 句／丟 3 句 | dev2 寫「第一個／第二個／第三個」（中文數字不會被 tokenizer 當成數字，所以通過）；final1 改寫成「第 1／2／3 個」，其中 2、3 不在 quote（quote 只有 `02h`／`03h`） |
| dt-022 | data1 answer → final1 abstain | 兩輪都丟了同樣 2 句（條件「09-26 = 0／1」只在節標題）。data1 靠 Lookup 列的一句撐住，final1 的 FT-3b 把該 Lookup 列移除後就沒有可用的 claim |
| dn-002、dn-005 | data1 比 dev2 多丟 | final1 這兩題已改為反問 |

在 dev 上，檢索相同、因為 numbers not in quote 而從 answer 變成 abstain 的題目：**0 題**。

## 3. 判別測試：是 check／資料變了，還是模型寫法變了

| 測試 | 結果 | 說明 |
|---|---|---|
| (1) dev2 保留的 claim，用 330d4c9 的程式與資料重跑 `check`（passage＝目前 index 中、引用頁 ±1 內第一個能通過的 chunk） | 516 句中 515 句仍保留，**0 句變成 numbers not in quote**；1 句（mvp3-215）變成 quote not in passage | 資料與 check 的改動沒有讓舊的合格 claim 失效。注意：passage 是「找到一個能通過的」而不是原始 passage，所以 515 是上限；結論主要靠反方向的測試 (2) |
| (2) final1 反推的 14 句被丟 claim，放到 dev2 的程式＋舊 index 上跑 `check` | **14/14 以同樣理由、同樣的缺少數字被丟** | 舊版 check 一樣會丟，不是新程式造成的 |
| (3) 決定性：同題且 `chunk_ids` 完全相同時，輸出（status＋claims＋drops）有改變的題數 | data1→final1：249 題中 **0** 題；dev2→data1（中間加入 FT-1＋DF-1）：115 題中 37 題；gate2→dev2：166 題中 71 題 | temperature 0、seed 0，同樣的 prompt 會得到同樣的輸出；prompt 一改，大約三分之一的題目會換一種寫法 |

綜合判斷：封存集上 gpu1→final1「檢索相同卻新被丟」的情況，最符合的解釋是 FT-1／DF-1 改了模型看到的文字，模型因此換了 claim 的寫法。這不是取樣雜訊，也不是 check 變嚴。協調者轉述的另外 2 個新事實錯誤（gpu1 的正確 chunk 仍在檢索結果中，模型改引同系列標籤的另一個 chunk）屬於同一種 prompt 敏感性；依指示記錄下來，不追查。

## 4. 型態：缺少的數字在 passage 的哪一行

用完整的 `block(i, c)` 渲染（標頭行含「｜適用」、[適用] 行、「欄名=值」行、表頭列、資料列、說明與註解）逐行分類，對象是 final1 的 15 筆被丟 claim（`eval/final1_diag/lines.py`）：

| 型態 | 例子 | 句數（final1） | 是否是 check 的盲點 |
|---|---|---|---|
| T1：條件只在**被引 passage 的節標題** | dt-022：節標題「9.2.2.1 當參數 09-26 CANOpen PDO Mapping 選擇 = 0 時…」，claim 寫「09-26 … = 0 時 … 304A0510h」 | 2 | 是（修法 A） |
| T2：子索引／項目數的 hex 寫成十進位 | dp-026「Subindex 1／2／3」對 quote 的 `01h／02h／03h`；do-023「第 2／3 個」；do-022「maps 5 objects … 05h」 | 6 | 是，但在 check 裡無法安全地放寬（見 6.3） |
| T3：由列數推出的計數，quote 中沒有 | dn-008「TPDO3 預設映射 4 個」、do-023「RPDO4 預設映射 4 個項目」 | 3 | 否，丟掉是正確的 |
| T4：值借自同表的另一列 | dp-061 的 6066h 在另一列 | 1 | 否，丟掉是刻意的設計（Fact-3 第 3 項） |
| T5：結果寫在前、算式放在括號且沒有「=」 | g3d-017「73 VDC（7300 × 0.01 V）」、g3d-022「0x085（0x080 + 0x05）」 | 2 | 是，但屬於另一個較早就存在的問題；每一輪都被丟，不是這次的退步，另案處理 |

協調者要求確認的兩點：
- **沒有任何缺少的數字只出現在 [適用] 行或「欄名=值」行**，所以 prompt 規則 8 與 FT-1 渲染出來的行不是 dev 上的成因。
- **涉及的 chunk 在 Data-Fix-1 前後文字完全沒變**（以 dev2 index 與目前 index 比對）。Data-Fix-1 沒有把標題、標籤或註解搬進這些 chunk，也沒有拆開或合併這些 chunk。
- dp-026 的「3」只出現在節號「16.3 3.」中，修法 A 會先去掉節號，所以不會因此放行。

## 5. 根因

`check()` 只接受下列來源的數字：
- quote 本身；
- quote 所屬表格的表頭列（`head_toks`，而且表頭下一行必須是分隔線）；
- 問題中的數字（單位必須完全相同）；
- 同一本手冊相鄰頁上「一行就印齊 claim 全部數字」的行（PH-6）；
- 算式結果（c2）。

被引 passage 的節標題不在這些來源之中。手冊常用節標題寫出整張表的適用條件（「當參數 09-26 = 0 時，PDO Mapping 如下」）。prompt 規則 3 要求模型「把條件一起寫出來」，模型照做之後，條件數字反而讓 claim 被丟。

FT-1 與 DF-1 讓模型的寫法改變（從中文數字改成阿拉伯數字、在 claim 裡寫出條件），使這些既有盲點更常被觸發。check 的程式碼與資料本身都不是成因。

## 6. 修正提案（尚未修改產品程式）

### 6.1 A：被引 passage 自己的節標題（建議採用）

```python
def section_numbers(c: dict) -> set[str]:
    """Number tokens of the cited passage's own section title / headings: the condition its table is printed under
    (09-26 = 0). Section numbers (16.3 3.), spaced names (CiA 402, Bit 7) and identifier digits are removed first."""
    out = set()
    for h in {c.get("section_title") or "", *(c.get("section_headings") or [])}:
        content = h.lstrip("# ").strip()
        while p := SECTION_NUMBER_RX.match(content):
            content = content[p.end():]
        content = SPACED_IDENTIFIER_RX.sub(" ", content)
        ids = identifiers(content)
        content = IDENTIFIER_RX.sub(lambda m: " " if m[0].lower() in ids else m[0], content)
        out |= num_tokens(mvp_index.ws(content))
    return out

# check(): after head = head_toks(...)
    sect = section_numbers(c)
# missing_of(): a token is also supported when it is a section-title token exactly, or with a real unit after it
#   (never 607 in 607Eh: tok_in would allow that), and never for a conflicting spaced identifier (unsupported)
        missing = {t for t in want if (...) not in in_quote and not tok_in(t, head)
                   and not (t not in unsupported and any(x == t or x.startswith(t) and re.fullmatch(UNITS, x[len(t):], re.I) for x in sect))}
```

- 只看**被引的那一個 passage**，不看其他 passage 的標題（封存集中「只在別的 passage 節標題」的那一例仍會被丟）。
- 第一版直接沿用 `tok_in`，結果「CiA 607」會因為節標題裡的 `607Eh` 而通過（`tok_in` 把 E 當成單位）。這是 mutation 測試抓到的，所以改成只接受完全相同的 token，或後面只多一個 UNITS 內的單位。
- **依設計的代價**：節標題中的值會在任何角色下被接受。實測見 7.2 的 (b3)：4 個變造中 A 新接受 2 個，都是角色錯置。樣本很小，但方向明確。
- 選配 A2：再加上「quote 所屬表格正上方緊鄰的說明行」，對應封存集最常見的「heading/caption 行」。**A2 在 dev 的 881 句保留 claim 中從未觸發，所以 dev 上沒有量到它的精確度。** 只有合成例：說明行「09-26 設為 1 時」＋表格列 → 接受；改寫成「設為 2」→ 仍被拒。依 PM 決定不加入。

### 6.2 C：問題豁免時單位只差單複數（建議採用）

只在 `check()` 計算 `in_q` 與 `want` 的兩處，使用 `re.sub(r"(bit|pulse|count)s$", r"\1", unit_key(t))`。不改全域的 `unit_key`，因為算式檢查（`formulas`）也會用到它。quote 這一側本來就只比對數字、不比對單位，所以不需要改。

### 6.3 B：十進位等於 quote 內 hex 值（不建議放進 check）

| 版本 | 救回（去重 40 句中） | 「(d) quote 內 hex 的十進位值」變造被接受數 |
|---|---|---|
| 不限值 | 16 | 5 → 401／416 |
| 值 0–9 | 16 | 5 → 84 |
| 只限兩位數位元組寫法 `0Nh`／`0x0N` | 16 | 5 → 64（加 unsupported 保護後 53） |

最窄的版本仍會讓這些錯誤 claim 通過：「參數 09-26 設為 3」（quote 有 `03h`）、「參數 2-26」、「CiA 5」（quote 有 `05h`）、「0 系列參數（例如 02-01）」等。check 無法分辨 `02h` 是子索引、項目數，還是剛好相同的數字。實際上 data1 的 dn-005「OMSX 僅有 2 個映射項目」就是靠子索引 `02h` 那一列通過的；事實雖然正確，但依據不對。

建議改走 prompt：在規則 2 補一句「子索引、hex 值照手冊印法寫（02h），不要改寫成十進位或序數」。這需要 GPU 重跑才能量效果，離線無法估計。

## 7. 離線效果

### 7.1 重播被丟的 claim（反推 quote，用 330d4c9 的程式與資料）

共 51 筆可重現（去重後 40 句）：

| 版本 | 救回 51 筆中 | 救回去重 40 句中 |
|---|---|---|
| 原版 | 0 | 0 |
| A＋C（建議） | 5 | 3 |
| A2＋C | 5 | 3 |
| B（位元組寫法，不建議） | 19 | 16 |
| C 單獨 | 0（dev 沒有實例） | 0 |

A＋C 救回的 3 句，以及它們對 final1 的影響：
- dt-022 的「09-26 = 0」與「= 1」兩句（data1、final1 各一次）。兩句都與 gold（canopen-zh p44、p47 的 304A0510h）一致。final1 的 dt-022 因此由 abstain 變成 answer。
- dev2 dn-005：「09-26 = 0 時 TPDO3 第 3 個 = 00000000h」。這句忠於被引 passage，但沒有寫系列；該題預期反問，final1 已由 FT-3a 反問。
- final1 其餘仍被丟的 12 筆：T2 6 筆、T3 3 筆、T4 1 筆、T5 2 筆，見第 4 節。

### 7.2 精確度：變造 claim（mutation）

取 dev2、data1、final1 保留的 claim（881 句在目前 index 中找得到 passage），把其中一個整數換成以下幾類值：

| 變造類別 | 變造數 | 原版接受 | A＋C | A2＋C | B（位元組） |
|---|---|---|---|---|---|
| (a) passage、節標題、問題都沒有的值 | 831 | 44 | 44 | 44 | 44 |
| (b) 同 passage 別行才有的值 | 1,398 | 318 | 318 | 318 | 318 |
| (c) 只在 passage 別處以 hex 出現的值 | 867 | 37 | 37 | 37 | 37 |
| (d) quote 內 hex 的十進位值 | 416 | 5 | 5 | 5 | 53 |
| (b2) 只在節標題的值（以整數重寫，例如 09 寫成 9） | 87 | 47 | 47 | 47 | 49 |
| (b3) 節標題原字串（09、26、0），且 quote、passage 內文、問題都沒有 | 4 | 2 | **4** | 4 | — |

前五類「值不來自節標題原字串」的變造，A＋C、A2＋C **都多接受 0 個**。(b3) 是 A 依設計會接受的類別：新接受的 2 個都是角色錯置（dn-005：「選 26 時」、「第 26 個」，26 取自節標題中的參數號「09-26」）。(b2) 沒有反映 A 的代價，因為它把「09」改寫成「9」，A 的完全比對不會命中。A2 在 dev 從未觸發（881 句中有說明行的 0 句），所以它在 dev 上「0 多接受」不代表它安全（`mutate_sect.out`）。原版本來就會接受的 (a) 44 個、(b) 318 個，來自既有的 PH-6 鄰行規則與問題豁免，不是這次修正的範圍。

- 上表是最終版（A、B 都不豁免 `unsupported` 內的衝突識別碼）重跑的結果，原始輸出在 `eval/final1_diag/mutate_final.out`。B（位元組）加了這層保護後，(d) 類從 64 降到 53，仍然遠高於原版的 5。
- 單元測試：`test_mvp4`、`test_answer1`、`test_truth_check` 共 112 個，原版、A＋C、A2＋C、A＋B＋C 都全過（`eval/final1_diag/run_tests.py`）。
- C 的合成例：問題「11 bit」、claim「11 bits」→ 修正後通過；claim「29 bits」→ 仍被拒；問題「11 m」、claim「11 ms」→ 仍被拒。

## 8. 對照封存集的機械報告（協調者轉述，未讀封存檔）

封存集 8 筆被丟（numbers not in quote／quote not in passage）中，0 筆是抄自 [適用] 或「欄名=值」行，0 筆是數字真的不存在。各類對應如下：

| 封存集類別 | 本修正的處理 |
|---|---|
| 數字在被引 passage 的標題 | A 可接住 |
| 數字在被引 passage 的說明行 | A2 可接住（選配；dev 上從未觸發，精確度未量） |
| 「label 行」 | 若指 FT-1 渲染出來的 [適用] 標籤：那不是手冊原文，依規則 8 **不應**當作依據，需要操作員或 PM 決定 |
| 數字在同表另一列 | 依設計仍丟 |
| 數字只在別的 passage 的節標題 | 仍丟 |
| 問題寫「bit」、claim 寫「bits」 | C 可接住 |
| 拼接多行的 quote | 仍丟 |

dev 上的效果（救回 3 句、1 題由不答變回答）偏小，因為 dev 本身沒有重現 5 → 10 的上升。**封存集上的實際效果尚未驗證**；依 PM 決定，不拿封存集重播來挑修法，只在最後的 GPU 重跑時量測。

## 9. 結果類別與未驗證事項

- 全部屬於**離線／重播**結果：check 的重播使用反推的 quote，沒有新的 GPU 執行。
- 未驗證：
  - 封存集的效果；
  - 修正後模型行為不變的前提（check 不影響 prompt，所以 claim 不會改變，只會改變哪些 claim 被保留）；
  - B 的 prompt 替代方案；
  - T5（括號算式）是否值得另案處理。
- 下一步：A＋C 已實作（第 10 節），送 reviewer 審核；封存集的效果在最後的 GPU 重跑時量測。

## 10. 實作（PM 決定 2026-11-25）

- `mvp4.py`：
  - 新增 `plural_key`（C）、`section_numbers` 與 `in_section`（A）。
  - `check()` 的問題豁免改用 `plural_key`；`missing_of` 加入「被引 passage 的節標題 token，但不包含 `unsupported` 中的衝突識別碼」。
  - 全域的 `unit_key` 不改，算式檢查照舊使用它。
- `test_mvp4.py` 新增 `SectionAndPlural` 共 8 個測試：
  - A：節標題條件可接受（section_headings 或 section_title 皆可）；其他值、`09-27`、`9-26` 仍被拒；
  - `607` 對 `607Eh` 被拒，claim 寫完整的 `607Eh` 則接受；
  - 節號「16.3 3.」不當數值；「CiA 402」名稱不當數值；
  - 衝突識別碼（Bit 7 對 Bit 5）不能借節標題的 7；其他 passage 的節標題不採用；
  - C：bit/bits 雙向都接受；「29 bits」與「11 ms」對「11 m」仍被拒。
- **C1 CPU 套件**（`test_mvp4 test_reason1 test_flow test_answer1 demo/test_demo test_truth_check eval/flow1/test_job.py`）：331 過、1 略過、1 失敗。失敗的是既有的 `test_ask_dev_pass_question_matches_run12`（引用頁 39 對 58，與數字檢查無關；Data-Fix-1 結果文件已記為既有失敗）。
- **精確度（實作版 `mvp4.check`）**，見 `mutate_impl.out`：
  - 五類變造的接受數為 (a) 44／831、(b) 318／1,398、(c) 37／867、(d) 5／416、(b2) 47／87，與原版完全相同，即多接受 0 個。
  - (b3) 節標題原字串變造：4/4 接受（原版 2/4），為已知取捨（`mutate_sect_impl.out`）。
- **重播被丟的 claim（實作版）**：救回 5 筆、去重 3 句（dt-022 兩句、dev2 dn-005），與離線估計相同（`replay_impl.out`）。
- **審核修正**（`reviews/2026-11-25-CheckAC.md`）：
  - 🟡：合併標題「2.3 X > 2.3.1 Y (03h)」依「 > 」拆開，逐段去掉節號；
  - 🟢：標題中的 hex 整段去掉，含沒有後綴的 `607E`、`0x6060`、`1A00` 與 `03h`、`607Eh`。claim 也不能再借標題中的完整 hex。
  - 新增測試：合併標題的 `2.3`、`2.3.1`、`03h` 被拒，後段的條件 `09-26 = 0` 仍接受；bare hex 共 6 例被拒。
  - 目前 index 的 218 個合併標題中，修改後還留有數值的 9 個都是標題裡真正印出的值（例如「Change set immediately = 1」、「180x77x22mm」、「Func No. 1」、「馬達 1／2」），屬於已記錄的取捨。
  - 修正後重測：
    - C1 套件：332 過、1 略過、只剩既有的 run12 失敗；
    - 變造接受數仍為 44／318／37／5／47（多接受 0 個），(b3) 仍為 4/4；
    - 重播救回 5 筆、去重 3 句，都不變。
- **資料來源確認**：`mutate*.py`、`items.py`、`variance.py`、`count.py`、`classify.py` 在 `/data/final1-sealed/run/out/` 下只讀 6 個 dev 資料夾（dev、dev_neg、dev_overlap、dev_proto、dev_sel、dev_table）的 `matrix.jsonl`。這些檔案中的 set 只有 dev150、ai_dev、dev_g3、dev_g4、dev_g5、dev_neg、dev_overlap、dev_proto、dev_sel、dev_table；沒有讀 `old_off`，也沒有讀任何 sealed_fact／sealed_scenario 列。
- `patch.py` 只適用於 330d4c9 版本的 `check` 原始碼（用字串替換產生修正版）。實作之後請改用 `*_impl.py`。

## 附：重現方式（`eval/final1_diag/`，未 commit）

所有腳本都用 `DEXRAG_MVP=3`，在 `/data/Dexmart/rag` 執行。

| 腳本 | 用途 |
|---|---|
| `count.py`、`items.py` | 各輪的 drop reason 統計、逐題比對 |
| `classify.py` | 反推 quote 並重現 reason；輸出 `{dev2,data1,final1}_nn.json`。對舊輪次執行時設 `ROOT=/data/tmp/dx/dev2` 或 `/data/tmp/dx/data1` |
| `oldcheck.py` | 用 dev2 的程式與 index 重跑 final1 的被丟 claim |
| `replay_kept.py` | 用目前的程式與資料重跑 dev2 保留的 claim |
| `variance.py` | 檢索相同時輸出改變的題數 |
| `lines.py` | 依 `block()` 渲染逐行分類缺少的數字，並比對 Data-Fix-1 前後的 chunk |
| `patch.py` | 修正版 check：`make(a, b, c)`，a＝True（A）或 'caption'（A2），b＝'byte'、'digits' 或 True |
| `replay_drops.py`、`mutate.py`、`mutate_sect.py`、`run_tests.py` | 7.1、7.2（含 b3 與 A2 觸發數）與單元測試 |
