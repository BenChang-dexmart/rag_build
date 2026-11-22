# 工程部更新版手冊：逐列對照與改動清單（2026-11-22）

你是分析員，只讀不改產品檔。輸出一份繁體中文 Markdown：`/data/Dexmart/rag/docs/manual-update-2026-11-22.md`。

## 輸入

- 舊版：`/data/Dexmart/rag/驅動器手冊/驅動器手冊/`（27 份，corpus_v3 目前用的）
- 新版：`/data/Dexmart/rag/驅動器手冊2/驅動器手冊/`（28 份，工程部更新版）
- 新增：`OMJ1E-SpecSheet-20260414.pdf`
- sha 相同（沒改）：AFS-SpecSheet-EN、BVP-通訊手冊（zh）、DEV-COM-EN、DEV-UserManual（zh/en）、DEXMART CANopen -v8-20260611（en）、EV 四份、M1 三份、OMS1、OMS2、OMX_MIT、RMS1 兩份。
- 有改的 9 份（另有 sha 不同但需你判斷的就照實寫）：BVP-COM-EN_UM-01-S0608、BVP-SpecSheet-EN_SS-01-S0596、BVP-SpecSheet_SS-01-S0595、CIA402-v1-20260918、DEV-SpecSheet_SS-01-S0571、DEV-通訊手冊_UM-01-S0577、DEXMART CANopen 說明-v8-20260115、LC1-SpecSheet_SS-01-S0699、LC1-通訊手冊_UM-01-S0702（36 頁→35 頁）。
- 已做好的輔助（可參考，但不能當結論）：
  - 文字 token 差異：`/data/tmp/claude-1000/-data-Dexmart-rag/e84e971a-15c5-498f-a1b9-4ec61699c62f/scratchpad/mdiff/<檔名>.pdf.diff.txt`（移動的文字會顯示成刪除＋插入，頁首頁尾樣板也在裡面）。
  - 50 dpi 頁面圖：`.../scratchpad/img/<檔名 stem>/a-NN.png`（舊）、`b-NN.png`（新）。逐頁像素差：bvp-com-en、bvp-ss-*、dev-com-zh、lc1-* 整份重新排版（每頁都有差）；cia402 幾乎只有頁首（p2–p4、p9 較多）；canopen-zh 只有 p54、p108、p143；dev-ss 只有 p2、p6。
  - 要看細節請自己用 `pdftoppm -r 150 -f N -l N` 出圖、`pdftotext -layout -f N -l N` 比文字。圖裡的字（接線圖、尺寸圖）文字層看不到，要看圖。
- 確認表（只讀，不要寫入）：`/data/Dexmart/rag/docs/engineering-confirm-v2/驅動器手冊問題確認表.xlsx`，分頁「確認表」30 列（編號、手冊、doc_id、頁、問題、對照手冊、對照頁）。
- 語料裡怎麼處理這些不一致：`/data/Dexmart/rag/corpus_v3/CONFIRM.md`、`corpus_v3/ai_rulings.json`、`corpus_v3/src/<doc_id>.md` 裡的 `[待確認]`／「手冊前後不一致」註記（用 grep 找）。doc_id 對照在 `corpus_v3/docs.json`。

## 要產出的內容

1. **確認表 30 列逐列判定**：表格欄位＝編號、doc_id、判定（已修正／未修正／改了但仍不一致／文件未改版）、新版證據（新版頁碼＋逐字原文；圖內的寫「圖：…」）、語料裡目前對應的位置（src 檔與行號，或「無」）。sha 相同的文件直接判「文件未改版」，不用逐頁看。
2. **改動清單（不在確認表裡的實質改動）**：每份文件列出數值、參數、位址、腳位、名稱、說明文字的改動，舊頁→新頁、舊值→新值。頁首頁尾、公司名、目錄頁碼、重新分頁、純排版只用一句話總結，不逐條列。圖的內容改了要列（例如 canopen-zh p54、p143；dev-ss p2、p6；bvp-ss-zh p4 接線圖原本有文字層、新版沒有——看是不是變成點陣圖、內容有沒有改）。lc1-ss 1.4「新增煞車說明」要找出新增了什麼。
3. **新版本身的新問題**（要回報工程部的）：例如 cia402 頁首變成樣板字 `Model:[Subject]`、bvp-ss-en 頁首「工業份有限公司」少「股」、dev-com-zh 1.5 沒有日期、bvp-ss-zh 發行日期改了但版次沒改、多數改動沒寫進修訂紀錄。逐條附頁碼與原文；也列出你找到的其他新錯字或新的前後不一致。
4. **已改事實清單**（給後面改答案鍵用）：一行一個事實，格式 `doc_id | 舊值 | 新值 | 新版頁 | 搜尋用關鍵字`（例如 `dev-ss | 電源 20~70VDC | 24~70VDC | p1、p3 | 20~70, 20 ~ 70, 20V`）。
5. **OMJ1E**：頁數、語言、產品是什麼、首頁有沒有機密聲明、與 OMS1/OMS2 的關係（一段話即可）。
6. **重建範圍建議**：每份改版文件屬於哪一種——(a) 只有頁首/版面，內容相同；(b) 少數頁內容改；(c) 重新分頁＋內容改。列出內容有改的新版頁碼。

## 規則

- 每個「已修正／新值」都要有新版頁碼與逐字原文；看不清楚就寫「無法判定」並說明，不要猜。
- 不開封存題（`/data/*-sealed`、holdout_*），不碰 GPU／AWS，不改 repo 內任何檔案（只寫上面那一份輸出檔）。
- 結束時回覆：30 列各判定的數量、改動清單條數、新問題條數、輸出檔路徑。
