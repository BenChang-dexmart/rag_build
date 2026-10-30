# MVP 測試題建置紀錄（決定 21 第 9 項）2026-10-30

只記流程與數量；不含 holdout 題目文字。檢查腳本：`eval/check_mvp_questions.py`（`--final eval/mvp_dev.jsonl /home/ben/dexmart-rag-sealed/mvp/holdout.jsonl` 通過：150 題、0 問題）。

## 流程與 brief
- 寫題（9 個 sonnet/high 代理）：afs-enc、bvp、dev 各 1；elv 2（p1–22、p23–44）；ev 2（p1–29、p30–57）；CLARIFY 1；ABSTAIN 1。共 210 題：afs 24、bvp 18、dev 24、elv 47、ev 52、clarify 22、abstain 22（約 1.4 倍超額）。brief 規定：事實只取內文／表格／公式，不取圖內文字；繁中口語、型號寫法不一、不抄手冊句子；證據為頁面文字的逐字單行子字串；碰到 A 類矛盾就保留並填 `conflict`，answer_key 兩種寫法都列；ABSTAIN 要在 5 份文字 grep ≥3 種關鍵字。
- 盲測驗證（5 個 sonnet/high 代理）：只給 id 與題目，代理自己從 PDF 找答案、閘門判斷（PASS／CLARIFY／ABSTAIN）、逐字引用；腳本逐字檢查其引用（全數通過）。
- 比對：閘門一致、驗證者引用逐字、value 題的數字都出現且頁碼重疊，才自動算一致（113 題：91 value、22 abstain）。其餘 97 題（meaning 42、setup 26、clarify 22、value 7）交第三代理（2 個 sonnet/high，各約 48 題）判定是否等價，並決定保留／改寫／刪除。
- 近似重複檢查（字元 bigram Jaccard ＋ 同證據）：實際重複 2 組，各刪 1 題。
- 補題：不需要（每格都有超額）；依 seed 0 從超額中抽出，選取順序見下。

## 結果
- 驗證者一致率：202／210 = 96.2 %（自動一致 113 ＋ 第三代理判一致 89；不一致 8 題，全部改寫後保留：clarify 6 題（5 題因手冊矛盾項未標 conflict、1 題 BVP 數量含糊）、wdev-018 答案漏一種情況、wev1-017 題目與答案的開關方向相反）。
- 第三代理判定：KEEP 80、REWRITE 17、DROP 0。改寫原因：補 `conflict` 與雙值（9 題）、補證據或答案漏項（5 題）、澄清題措辭洩漏或含糊（3 題）。
- 剔除（選題前）：near_duplicate 2、weak_evidence 1（驗證者與第三代理都指出該 CLARIFY 題的支持引文是推論）。DROP（第三代理）0。
- 未被選入（超額）：57 題，不是品質問題。選題順序：答題類優先放有 `conflict` 的題、再優先驗證者高信心，其餘 seed 0 隨機；CLARIFY 優先無 conflict 的題。
- 分割：seed 0，依 (category, product) 分層；奇數層的多出一題以 seed 0 隨機分配，dev 剛好 75。id 為 seed 0 洗牌後重編 mvp-001…150（id 不洩漏分割或來源）。
- `conflict` 題：dev 8、holdout 9（150 題中 17，約 11 %）。

## 題數（只有數字）
| 類別／文件 | dev | holdout |
|---|---|---|
| value | 36 | 36 |
| meaning | 15 | 15 |
| setup | 9 | 9 |
| clarify | 8 | 7 |
| abstain | 7 | 8 |
| afs-enc（答題） | 8 | 10 |
| bvp（答題） | 7 | 7 |
| dev（答題） | 10 | 8 |
| elv（答題） | 16 | 16 |
| ev（答題） | 19 | 19 |
| abstain：afs-enc／bvp／dev／elv／ev | 2／1／1／1／2 | 1／1／2／2／2 |
| 合計 | 75 | 75 |

## 代理呼叫
共 16 次：寫題 9、盲測驗證 5、第三代理判定 2。

## 已知限制
- ABSTAIN 題指名產品（product = 該 doc_id），不是 null；product null 只用於 CLARIFY。
- 驗證者是同一模型家族（sonnet），和寫題代理的共同盲點不會被抓到；meaning／setup 的一致判定靠第三代理而非自動比對。
- 自動一致的 91 題 value 只比對數字與頁碼。
- ELV 的 SW1 站號題與 CLARIFY 的撥碼題主題相近（不同題型、不同閘門），保留。
- 暫存檔（寫題、驗證、判定的 jsonl 與腳本）在 session scratchpad，不入庫。
