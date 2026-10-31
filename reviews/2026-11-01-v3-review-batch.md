<!-- rag-reviewer original, corpus_v3 cleaning batch, 2026-11-01; copied verbatim from the reviewer's reply -->
# Review corpus_v3 batch 2026-11-01

Verdict: 有條件通過（1 🟡，無 🔴）

```
結論：有條件通過
審核範圍：corpus_v3 cleaning batch（decision 22，spec corpus_v3/GOAL.md）；corpus_v3/verify.py、test_verify_v3.py、corpus_v3/figcheck.py、corpus_v3/BRIEF.md、corpus_v3/waivers/*.json（23 檔 200 條）、reviews/2026-11-01-v3-spot-*.md（27 份）、corpus_v3/src/*.md（只用來驗證 waiver 與 🔴 修正）

需求核對
| # | 需求（引自 GOAL.md） | 狀態 | 證據 |
|---|---|---|---|
| 1 | 27 份每份 `verify.py <doc>` 都 PASS；修不掉的閘門誤判寫 waivers，附頁碼與原因 | ✅ | 本人重跑 27 份：27 PASS、exit 0、WAIVED 291 行；200 條 waiver 皆有 page+reason；6 條 unused（ev-um p7、afs-ss-en p13、bvp-ss-en/zh p5、cia402 p12/p53）只印 NOTE，不影響結果 |
| 2 | 帶數值的點陣圖都有 read2.json，C11 數字一致 | ✅ | 無 `read2.json is missing` FAIL 殘留；311 個 read2.json；raster C11 差異全部有 waiver 且 reason 指向圖面確認（dev-ss p5、dev-um-en p10、m1-ss p4 等） |
| 3 | `figcheck.py <27 份>` 輸出 0 行 | ✅ | 本人執行：0 行，exit 0 |
| 4 | 每份抽查一次，🔴 全修好且修後 verify PASS | ✅ | 27 份 reviews/…spot-*.md 皆在；抽樣 20 個 🔴 在 src 逐一確認已修（見獨立驗證）；9 份檔案未附修正紀錄（afs-ss-en、dev-um-en、ev-um、bvp-com-en、cia402、ev-com-en、bvp-com-zh、dev-com-zh、bvp-ss-zh），但 src 實況已修 |
| 6 | 審核範圍 verify.py、figcheck.py、BRIEF.md、waivers/、抽查紀錄 | ✅ | 本次 |

發現
| 嚴重度 | 位置 | 問題 | 失敗情境 | 建議方向 |
|---|---|---|---|---|
| 🟡 | corpus_v3/waivers/ev-um.json C3 p11、p33（p41 同類）；src/ev-um.md p11、p33 | 印在圖框外的圖面標籤被整個丟掉（不在 body、不在 fig block），waiver 理由寫「labels only, no values; not carried in the blocks」。這不是閘門誤判，是 R10「Do not leave content out」的省略被 waiver 蓋掉；這些字在 gate 圖框外，寫成 body 行本來就能過 C9，不需要 waiver | p33 PDF 文字層有「指令發送／指令接收完成」1 處，src p33 為 0 處；p11 PDF 有 SW2設定 3 處，src p11 為 0 處。客服問「連續運轉範例的時序圖中，指令接收完成落在哪個時點」時，src 沒有該標籤可對應 | 把這些標籤寫回對應頁（body 行或 block 內），刪掉對應 waiver；順便檢查其他「labels only」理由的 waiver 是否同型 |

獨立驗證
- `python3 -m py_compile corpus_v3/verify.py corpus_v3/figcheck.py test_verify_v3.py` → 通過
- `python3 -m pytest -q test_verify_v3.py`（在 rag/ 根目錄；GOAL 寫的 `cd corpus_v3 && pytest test_verify_v3.py` 路徑不存在）→ 13 passed
- `python3 verify.py <27 份>` → 27 PASS，exit 0，waived 291，unused waiver 6
- `python3 figcheck.py <27 份>` → 0 行
- 不變量：31 個向量圖有 read2.json（verify.py 新增邏輯會把 read2 併入 C11 詞彙）；抽 afs-ss-en p10-f1（block 24 個數字全部在文字層，read2 未被倚賴）、ev-ss-zh p4-f1（只靠 read2 的為 45.50 旋轉碎片 1/4/5）、ev-um p55-f1（只靠 read2 的為 ×2/×4 計數）→ 無把未印數值放進 block 的情形
- 測試未涵蓋輸入 1：ev-ss-en p20 水平安裝尺寸表（無 gate 圖、單次讀圖、waiver 放行）→ 本人 110 dpi 渲染比對 9 個值（176.50、167.20 ±0.30、145.70、(2.00)、49.30 ±0.30、102.80、(28.90)、Ø 6.00、45.50）全部一致
- 測試未涵蓋輸入 2：ev-um p8-f8（waiver 稱三方讀值 4.0 / 4.40 / 6.40 不一致，Claude 判 6.40）→ 本人 300 dpi 渲染該區：Ø 12 max.、Ø 6.40 max.，src 正確
- 測試未涵蓋輸入 3：canopen-en p110（C4 waiver：三張無文字層的位元圖）→ 本人渲染頁面比對 src 三組欄位值與位元編號，一致（內容不引述）
- 🔴 修正抽驗（src 實況）：dev-um-en p8 XH1+/XH3+ 預設、p15-f1 不再是數字袋；dev-com-en 09-09…09-15 說明已複製、p41 ISTOP 使用條件已補；afs-ss-en p13 合併說明已複製到 4 列；ev-um p5 SW1/SW2 列標、p56-f1 垂直/水平分開；ev-com-en p5 02h→88h、p28 DATA lower 兩位元組、p38 02-03=7/No.1；bvp-com-zh p6、p16 4604h 範圍；dev-com-zh p16–17 當前轉速範圍；m1-um-en 06-01…06-05、06-17/18 說明複製（06-04 以「06-04<br>06-08 ~ 06-14」合併列存在，與 PDF 同）；lc1-com p24 ISTOP；bvp-ss-zh p5 4-phi5；bvp-com-en p15 4604h、06-01…06-09 的 26 選項、09-01…09-15 選項、p40 07h/08h 條件、cia402 p25-f1 紅字註記（機密，只核 id／頁碼）→ 全部已修

範圍檢查：無越界（未動 gen_gates.py、MILESTONES.md 規格；無 LLM／embedding／GPU 操作；機密 9 份只在本機 src/、waivers/、reviews/ 內）

需操作員決定：
- GOAL.md 完成條件 5 的 corpus_v3/CONFIRM.md 尚不存在；不在本次審核範圍（條件 6）內，但整批「完成」前需產出。
- GOAL.md 寫測試指令為 `cd corpus_v3 && python3 -m pytest -q test_verify_v3.py`，實際檔案在 rag/test_verify_v3.py；哪一邊改由操作員定。

未檢查：m1-ss p4-f1 crop 圖未親自比對（只核 src 與 read2 在 6Ω／6.2k ohm 一致）；27 份抽查 🟡 未逐條驗證；canopen-zh 13 條 🔴/🟡 修正只看 src 有修正紀錄，未逐頁比對頁面圖。
```
