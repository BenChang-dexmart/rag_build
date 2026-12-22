Brief format: /data/Dexmart/rag/docs/CODEX_BRIEF.md
（2026-12-19 起由 Claude Opus 5.5 agent 執行，格式照 CODEX_BRIEF 五段）

GOAL: 勘誤表 v3：每一項都標出「判讀方式」，原本留空的 60 項中有 17 項改由 AI 判讀填上正確內容，剩 43 項留空給工程部。操作員 2026-12-22：「哪些是我們自己可以確認的先改但標記AI判讀 給工程部那邊 雖然他們也是用AI比對」。工程部要一眼看出哪些值是手冊印的、哪些是 AI 推得的，才知道哪裡要細查。

FILES:
- 工作目錄（直接改，不開 worktree）：`/data/Dexmart/rag/docs/engineering-confirm-v5/`
  - 改：`rows.json`（359 項，key → row），`build.py`（產生 xlsx 並逐一對 PDF 文字）
  - 新產出：`驅動器手冊勘誤表-2026-12-22-v3.xlsx`；舊的 `驅動器手冊勘誤表-2026-12-21-v2.xlsx` 不動、不刪
  - 只讀：`excluded.json`、`codex-review/`
- PDF：`/data/Dexmart/rag/驅動器手冊2/驅動器手冊/`
- row 欄位：type（A＝已填／B＝留空）、series、importance、item、places[{file,page,printed,check}]、fix、basis[...]、why、basis_text、v、image、ok。`check` 是 regex，`build.py` 會在該頁 pdftotext 找；沒有 check 的是看圖的位置。

PM 決定 1：新增欄位 `judge`，每一項都要有，值只能是：
- `printed`：手冊他處（同本別頁、另一語言版、同系列規格書）印有 fix 的值。
- `derived`：fix 的值手冊沒有印，由位址規則、同列算術、連續區段或公開標準（Modbus、CiA 301、CiA 402）推得。
- `image`：關鍵依據只在頁面影像裡（basis 或 places 沒有 check、靠看圖）。
- `typo`：錯字、亂碼、漏譯、數字進位（例如 199＝C7h），本身自明，不需要他處證據。
- `engineering`：留空給工程部（fix 為空）。
現有 299 項已填的要分類：先機械判斷（fix 裡的關鍵值〔數字、位址、代碼〕有出現在任一 basis 頁的 pdftotext → printed；依據只有圖 → image；why 是錯字類 → typo；其餘 → derived），再把機械判斷不確定的逐項讀過決定。不改這 299 項的 fix、why、places、basis 內容。

PM 決定 2：下面 17 項從留空改為已填（type 改 A、填 fix、補 basis 與 basis_text、judge＝derived，另加 `"ai_1222": true`）。每項的 basis 要放能被 `build.py` 找到的證據列（check regex 指向鄰列或同列文字，因為 fix 的值本身手冊沒印）；引用標準的，basis_text 寫標準名稱與條文主題。開工前自己對 PDF 核對下列每一點依據；有任何一點和 PDF 不符，該項維持留空，回報原因，不要改用別的推法。

| key | fix（正確內容） | 依據 |
|---|---|---|
| `known:01-30 的 RAM 位址` | 3D1Dh | 同表 RAM＝EEP＋3C00h（01-29 為 3D1Ch，01-30 的 EEP 位址照頁面），中英文通訊手冊 |
| `known:直接輸入狀態 0008h（09-17 設為 3）的位元` | 依中文通訊手冊：Bit2＝X3、Bit3＝X4、Bit4＝X5(DIO1)… | 英文版的 A0X、A1X、XH0 不存在於 BVP：BVP 規格書輸入只有 X1～X4、DIO1、類比 A1X／A2X |
| `known:03-05～03-08 Duty 的單位` | Duty 與轉矩限制都是 1＝0.1%（Duty 0～1000＝0～100.0%；轉矩限制 0～2000＝0～200.0%），適用 M1、DEV、LC1、BVP | 同一列印「Duty：0 到 100.0 %」；M1 類比表「0 to 1000 [0.1%]」；LC1 通訊手冊 4.3 轉矩限制「0 to 200.0 %」 |
| `devcom4` | 序號 19～22 為 4A12h、4A13h、4A14h、4A15h | 同一張 M2 表序號 18 為 4A11h、序號 23 為 4A16h；M1 表同序號為 4612h～4615h |
| `devum20` | 啟動時 Yn_P 與 Yn_N 短路（導通）；未啟動時斷開 | 英文使用手冊第 9 頁原句；中文句前半缺「啟動時」、後半缺「未」；規格書「導通電壓 < 0.5 VDC」 |
| `m1lc14` | 02-14：020Dh／3E0Dh | 同表 02-13＝020Ch、02-15＝020Eh |
| `m1lc16` | 06-08～06-14：0607h～060Dh（EEP）、4207h～420Dh（RAM） | 同表 06-07＝0606h／4206h、06-14＝060Dh／420Dh，7 個參數 7 個位址 |
| `m1lc162` | 減速時間設定範圍：0.1 to 10.0 sec（3000 to 0 r/min）。places 要擴大到 DEV 中文通訊手冊、BVP 中文通訊手冊同一張 4.3 表（同樣漏印「0.1」，PM 已看 LC1 第 22 頁影像確認是真的漏印，不是排版斷行；另兩本請你看頁面影像確認） | 同表加速時間「0.1 to 10.0 sec」；04-xx 減速時間範圍 100～15000 ms |
| `bvp12` | 03-25～03-32：0318h～031Fh（EEP）、3F18h～3F1Fh（RAM） | 同表 03-16＝030Fh、03-17～03-24＝0310h～0317h，位址依序遞增。why 加註：這 8 項的預設值與 03-17～03-24 完全相同（Duty 預設 3000 超出 Duty 範圍），預設值請工程部一併確認 |
| `ev5` | 08-09：0808h（EEP）、4408h（RAM） | EV 使用手冊第 52 頁印 0808h；RAM＝EEP＋3C00h（同表 08-11＝080Ah／440Ah） |
| `ev37` | 1＝0.1%（0～1000＝0～100.0%） | 英文通訊手冊同列印 0.1%；DEV、BVP 同類 XH Duty 監視值都印 0 ~ 1000 (0.1%) |
| `ev68` | 通訊速度超過 19200 bps 時，C3.5 固定為 1.75 ms | Modbus over Serial Line V1.02（2.5.1.1）：鮑率大於 19200 bps 時 t3.5 用固定 1.75 ms；EV 使用手冊第 29、40 頁 |
| `others44` | AFS Series 輸出 200 ~ 1000W | 同頁機型表列 AFSDR-U1K0RQ／U1K0RT／U1K0RAE 為 1000W（標 * 者為需 MOQ） |
| `canopen16` | 回應應為 80h 00h 30h 21h 00h 00h 02h 06h（Index 回傳 3000h，與請求相同） | CiA 301 SDO Abort：回應帶回請求的 Index／Sub-index；同例請求 40h 00h 30h 21h |
| `canopen26` | 60C2h 為 Record | CiA 402：60C2h Interpolation time period 為 RECORD（sub 1 值、sub 2 指數）；同本 CSV、CST 表印 Record |
| `canopen29` | 0x6000-0x67FF 是 CiA 402 標準裝置規範區（Standardized device profile area），不是製造商專屬區；製造商專屬區為 0x2000-0x5FFF | CiA 301 物件字典分區；同段 0x6040-0x60FF、0x6400-0x64FF 列為 CiA 402 標準物件 |
| `m1-0404` | 04-04：0403h（EEP）、4003h（RAM）（M1 與 LC1） | 同表 04-01＝0400h、04-05＝0404h（M1）；DEV 中文通訊手冊、BVP 中文通訊手冊 04-04 印 0403h／4003h |

PM 決定 3：其餘 43 項維持留空、judge＝engineering。其中 `known:M1 減速時間 04-xx 的編號與位址` 特別不填：位址規則支持英文順序，但 M2 區段（04-17 加速、04-21 緩加速、04-25 減速、04-29 緩減速，中英文都是）支持中文編號，兩個規則衝突。

PM 決定 4：xlsx 改動
- 「勘誤表」與「依手冊排序」兩張表都加一欄「判讀」，放在「正確內容」後面：printed→「AI判讀：手冊他處有印」、derived→「AI判讀：依規則或標準推得」、image→「AI判讀：看頁面影像」、typo→「AI判讀：錯字／亂碼」、engineering→「請工程部填寫」。derived 的格子底色淡橘（FCE4D6），engineering 的正確內容格維持黃色。
- 排序：留空的在最前，其次 derived，其餘照原本規則。
- 「使用說明」改寫：所有比對都是 AI（Claude 與 Codex）逐頁做的，沒有人工實機確認；各判讀方式的意思各一行；請工程部填寫留空項目，並優先抽查「依規則或標準推得」與「看頁面影像」；列出各類數量。
- `D='2026-12-22'`，檔名 `驅動器手冊勘誤表-2026-12-22-v3.xlsx`。

ACCEPTANCE:
1. `cd /data/Dexmart/rag/docs/engineering-confirm-v5 && /data/Dexmart/rag/.venv/bin/python build.py` 結束碼 0，印出 `failed 0`，並印出 filled 316、blank 43。（若 .venv 沒有 openpyxl，用 `/usr/bin/python3`，回報用了哪個。）
2. `python3 -c "import json,collections;r=json.load(open('rows.json'));print(collections.Counter(e['judge'] for e in r.values()))"`：五類總和 359，engineering＝43，且 `fix` 為空 ⇔ judge＝engineering。
3. 17 項都有 `ai_1222: true`、judge＝derived、basis_text 非空、basis 至少一個有 check 的證據（三項純標準的 canopen16、canopen26、canopen29 也要放手冊頁的證據列，例如請求列、CSV 表 Record 列、同段 0x6040 列）。
4. 打開 v3.xlsx 讀回：勘誤表列數 359、「判讀」欄每列非空、前 43 列判讀＝「請工程部填寫」。
5. 299 項的 fix、why、places、basis 與改前 `git show HEAD:rag/docs/engineering-confirm-v5/rows.json` 比對一字不差（只多 judge 欄位；m1lc162 以外的 places 不變）。

CONSTRAINTS:
- 手冊 PDF 唯一來源：`/data/Dexmart/rag/驅動器手冊2/驅動器手冊/`。舊版資料夾已改名 `驅動器手冊-舊版-停用/`，不得當依據。`corpus_v3/src` 不是純原文，與 PDF 不同時以 PDF 為準。
- 只改上面 FILES 列的檔；不要改 `/data/Dexmart/rag` 其他地方；不要 commit、不要 push（PM 審後代為 commit）。
- 不得讀 `/data/*-sealed`。不開 GPU、不碰 AWS。
- guard 不接受程式名稱來自變數：寫全路徑。
- 不改 PDF。不寫「可能／疑似／likely」；derived 的依據寫清楚是哪條規則或哪份標準。
- 除了上面 17 項，不要把任何留空項目改成已填；不要改任何已填項目的 fix。覺得哪項分類或 PM 決定有誤，寫進回報，不要自己改。
- 不要動 `excluded.json`。

DELIVER:
- 檔案：更新的 `rows.json`、`build.py`、新的 v3.xlsx；另寫 `/data/Dexmart/rag/docs/engineering-confirm-v5/judge-2026-12-22.md`：各 judge 類別數量、17 項逐項的 fix 與核對結果、299 項中機械判斷不確定而人工決定的清單（key、判成什麼、一句理由）、對 PM 決定的異議。
- 最後回覆 150 字內（中文）：build 結果、五類數量、17 項有沒有維持留空的、異議幾條。
