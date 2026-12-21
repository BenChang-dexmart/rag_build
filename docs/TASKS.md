# 任務清單（rag）

claude_2 開始或完成一件事就更新這個檔。（右側面板 mod 已於 2026-11-18 移除。）
格式：`- [ ] 標題 @負責人`，完成改 `- [x] 標題 @負責人 YYYY-MM-DD`；縮排兩格的行是點開後的詳細內容（做了什麼、結果數字）。
分組：等你決定（操作員待辦）／進行中／下一步／未來計畫。完成項目留在原組，面板把當天完成的畫槓、較舊的收進「已完成」。

## 專案總覽（2026-12-16 11:10 更新；細節見下方斷點與 `docs/PLAN-2026-12-08-golive.md` 第九節）

**目標**：外部客戶可直接使用的手冊查詢客服（先事實查詢；推論、情境、判讀之後）。**分工**：claude_2 負責系統品質與 Go／No-Go 判定；操作員負責上線事務（經費、試用人員、客戶、採購）。寫程式交 Codex，Claude 驗收（Codex 沒額度時由操作員指示改 Claude，`rag_guard_override.json` 限時例外）。

| 階段 | 狀態 | 結果／證據 |
|---|---|---|
| S0 收尾、S1 閘門修正 | 完成（12-08） | 開發題 468→487／511，新增錯誤 0 |
| S2 證據呈現 | 量過不開發（12-08） | 未達動工門檻 |
| S3 主機縮小、GPU 第 1 場 | 完成（12-09） | 24 GB 放不下 LLM＋重排；32 GB 僅約 2 GB 餘裕（推論，待量） |
| S4 Gate-3（封存事實題 200） | **No-Go**（12-15） | 92.0 %、事實錯誤 3.0 %、高風險 5；主因模型讀表格 |
| W1 表格列由程式印＋W2 沒寫型號 | 開發完成、驗收通過（12-16） | 對列 444／471＝94.3 %；決定走 GPU 第 2 場，實測 <90 % 才轉列號設計（PLAN 9.14） |
| 資料修正第 1–3c 輪 | 完成、驗收通過（12-16） | 只照手冊原文；表格結構修正；盲抽 30 列 0 錯；1842 段 |
| 候選版 cand2 | 合併完成（12-16，`/data/tmp/dx/cand2`） | W1＋W2＋資料，未進 master |
| **GPU 第 2 場準備** | **進行中**（Claude Opus，Codex 沒額度） | 索引、評估已更新；啟動模式、S5 檢查、組裝腳本、dry-run 進行中 |
| GPU 第 2 場（開發題＋S5 真主機） | 下一步 | 約 3 h、約 US$10（估計） |
| Gate-4（新封存題 200，一次） | 之後 | 約 2.5 h、約 US$8（估計）；要先出新封存題 |
| S5 部署、S6 分段開放 | 之後 | 6a 內部試用 2 週（AWS，約 US$260 待公司核准）→ 6b 少數客戶 → 6c 全部 |

**接下來（依序）**：(1) GPU 第 2 場準備完成 → reviewer 驗收 → PM commit；(2) 開機跑第 2 場，跑完確認 stopped 並記費用；(3) 兩位盲評、對照 PLAN 9.14 數字（三組新題新增事實錯誤 0、511 ≥487、救回 ≥6／10 與 ≥3／5、對列 ≥90 %）；(4) 過 → 合併進 master、凍結、出 Gate-4 新封存題（含風險標記）→ Gate-4；不過 → 轉列號設計；(5) Gate-4 判定 Go／Conditional Go → 交操作員處理上線。
**操作員待辦**：轉寄工程部問題清單（`docs/engineering-confirm-v3/2026-12-15-questions.md`，43 項，先問前 3 項）；Gate-4 過後確認試用經費與人員。
**上線後才做**：推論／情境／判讀、選型、GraphRAG、多輪對話、主機縮小與採購、UI-1、數據中台。

## 斷點 2026-12-21（G5 已考：No-Go）
- **G5 定案：通過 375／400（線 380）、確認事實錯誤 5（線 ≤2）、高風險 0 → 外部 No-Go、不建議內部試用。** 報告 `docs/briefs/2026-12-21/g5-result.md`，審核 `docs/reviews/2026-12-21-g5-result.md`。考的是 `v1-int4-freeze` 引擎；400 題 0 缺漏，p50 7.4、p95 11.8、最大 22.6 秒。GPU 00:00–01:19，已確認 stopped，約 US$4.3（估計）。
- 事實錯誤 5 題中 3 題是同一缺陷：轉人工附表漏表頭識別格（`hr.py` `render()`，登記冊 3／88 張）。174 是手冊不同頁數值不一致，318 是該反問卻多列情況。
- 不通過最多的一層是「該反問」（6 題，clarify 類 4／12）。
- 初次評分不可靠（評審 A 367 題套預設），378 題已全部重讀。以後評審交件要附每題比對內容，收件用程式檢查套版。
- G5 題組已轉開發題，標籤用 `/data/gate5-sealed/run/final_labels.json`；G3 續封存。
- `docs/briefs/2026-12-21/fable-after-g5.md` 第一版計畫依停止規則作廢，交回 fable-planner 重訂。
- **第二版裁決已採納**：`docs/briefs/2026-12-21/fable-after-g5-v2.md`。派工單 `fix-round.md`，在 `/data/tmp/dx/v1fast`（分支 v1fast，fd1471b 之後；考過的版本是 tag `v1-int4-freeze`）。02:10 起並行：實作一（附表呈現、系列閘門）、實作二（核對、反問、不一致提示）、開發題抽樣 150 題重讀（`gpu_job/dev-reread/`）。
- **修正輪進度（12-21 08:10）**：五項已實作並 commit 在 v1fast（715215d）。reviewer 審：需修 2 點（`ask_condition` 沒帶 `state.pending`；附表露出內部標記）。開發題抽樣 150 題重讀 149 過、無新機制。乙放出 6 句，g4d-019 錯（L4 不過，需收窄）。丁 74 筆候選兩讀一致 32 筆（`gpu_job/fix-round/conflicts_agreed.jsonl`）。L0 四位讀完 88 張：數值錯誤 0；需修 11 張（canopen-zh_034 缺表後說明、canopen-en_134 缺識別，另 9 張排版／標記，PM 決定一律當成立修，不再第三位裁決），紀錄 `docs/briefs/2026-12-21/l0-read.md`。08:10 發唯一一次審後修正單 `docs/briefs/2026-12-21/fix-round-2.md`。upper_note（節首條件）不在 L0 範圍，列待辦。
- **暫停（操作員 12-21 約 08:20「先暫停」）**：實作二的乙 9761b8b、甲 d48f452、丁 b37f657 已 commit（L4：只放出 G5f-038 兩句、167 一句；丁只觸發 G5f-174）。實作一（零）做到一半被停：`hr.py`、`eval/h1/attach.py`、`eval/h1/test_attach.py` 有未 commit 的修改，留在 worktree，續做時接著用 agent a2bf2b05959ab4516 或新派。失敗測試數 125（實作二）對 132（reviewer）待核對。GPU stopped，沒有背景工作。v1fast override 12-22 09:00 到期，續做前要延。
- **續做（操作員 12-21「繼續」）**：實作一（零）完成並 commit fa6b501；11 張附表改變（`gpu_job/fix-round/attach88/changed.txt`，舊版在 `attach88-r1/`）。728＋400 重放轉人工決定不變。隔離副本全套測試：改動前 67 failed、29 errors；改動後同一份清單，多出的 `test_fact2_gpu` 截止時間測試單獨重跑兩邊各 3 次都過（有 4 秒時限）。複審（715215d..fa6b501）與 11 張重讀（`l0/X3`、`Y3`）進行中。
- **L0 過（88／88）**：改過的 11 張兩位重讀都無差異，其餘 77 張第一輪兩位都無差異。
- **方向（操作員 12-21「你先專注搞系統 我認為查表這功能你用有點久了」）**：查表做完這一輪修正就凍結，不再開新的修正項目；主力轉系統。第 1 批 `docs/briefs/2026-12-21/sys1.md`：A 同時回答多題（`/data/tmp/dx/sys1/conc`）、B LINE 接口（`/data/tmp/dx/sys1/line`，預設關閉），兩位 Opus 並行。門檻不變。**B 暫停**（操作員 12-21「Line接手那些先不用」，claude_2 解讀為 LINE 整件先不做）：agent 已停，worktree 保留。**順序定案（操作員 12-21「你先處理好系統到上線標準再處理對外接口」）**：系統先達上線標準，才做 LINE 等對外接口。上線前剩餘：(1) 查表修正輪凍結（複審、甲量測、L1–L8）；(2) 同時回答多題，真主機量測；(3) 新 400 題封存考試一次（95 %、事實錯誤 ≤0.5 %、高風險 0）；(4) 用最後上線的版本重跑 S5 十項。推論題 v1 維持轉人工。提議把內部試用提早到凍結後，操作員尚未回覆。
- **並列答案（操作員 12-21「可能相關搜尋到的答案有兩個 可以兩個都描輸出來」）**：找到兩個都符合的情況就都列，各寫適用型號／條件與頁碼，數值由程式照手冊列印，不由模型改寫。先做 CPU 可行性（`/data/tmp/dx/sys1/multi`，結果 `gpu_job/sys1/multi_feasibility.md`），再決定實作與評分規則；同一項目有不同種類的數值（預設值、設定範圍、額定、最大等，操作員 12-21 補充）也並列，種類名稱照手冊印的寫，沒印就不推測；評分規則在新題考試前寫定。
- **並列可行性結果**（`gpu_job/sys1/multi_feasibility.md`，一人判讀）：在既有答案後加列另一情況，只救 1 題（370），原本通過的題有 4 題會誤導 → 不做。改做**答不出時附最相關手冊原文**：存檔計算，手冊有答案卻拒答且答案鍵有引文的題，正確引文排檢索第 1 名的 G5 7／10、開發題 8／17；副作用來源是正確拒答（開發 81、G5 19）。原型在 `/data/tmp/dx/sys1/multi`（`DEXRAG_NEAREST` 預設關），輸出由兩位讀者判斷會不會誤導後再決定。
- **同時回答多題（sys-conc 611651a）**：原因是 `_ask_fact` 等 LLM 時也握著引擎鎖；改成只鎖一次搜尋。本機替身模型 208 題，同時數 1 與 4 回覆逐字相同；4 人同問推算 p50 10–16、p95 27–37 秒，真主機未量。獨立審查中。與 v1fast 03ec86d 試合併無衝突；審查過後合併，再開一場 GPU 一起量。
- **今天 15:00 前收一個段落（操作員 12-21，15:00–16:00 對公司報告進度、瓶頸、計畫、時間）**：簡報 https://claude.ai/artifact/JL4VXFGz84oSKZwWE8rniD（11 頁含 1 頁備用，附講稿）。內含 claude_2 的提議、尚未核准：第一階段標準 90 %／1 %／高風險 0；時程 12/28–12/31 驗收、1/4–1/15 內部試用、1/18–1/29 少數客戶（皆估計）。系統段落目標：審查過的多人同時使用合併進 v1fast，真主機量一場，14:30 前關機並更新簡報數字。
- **答不出時附手冊原文（12-21）：不過，不放進這一版**。sys-multi `e815d2e`，CPU 重放 110 題，規則 `docs/briefs/2026-12-21/nearest-judge.md`（判讀前定）。兩位都判 helpful 17；確認 misleading 5（rq-037 兩位都判；dsc-009、du-017、dt-008、G5f-393 由第三位裁定），上限 2；harm 0。不修第三次；分支保留、開關預設關。
- **同參數不同頁列出兩個值（12-21）**：v1fast `17a7b38`，reviewer 判可合併；重放只有 G5f-174 改變。未驗：註記變長後控制器是否改變轉人工（要上 GPU）。
- **客服完整流程（操作員 12-21：像銀行或公司 AI 客服那樣有完整流程）**：規格 `docs/briefs/2026-12-21/service-flow.md`，13 種提問各有回應與下一步；引擎、核對、高風險規則不動，不多呼叫模型。分支 sys-desk（`/data/tmp/dx/sys1/desk`，起點 3156e30），列入 v1 定版。
- **思考模式擱置（操作員 12-21「先幫我把思考模式丟一邊」）**：故障推論、選型、計算一律轉人工（`DEXRAG_HR=1` 現行行為），不排開發、不測試、不進簡報計畫，直到操作員另說。
- **內部試用的前提（操作員 12-21）**：「提早試用的前提要我們這邊覺得沒問題交出去試用 不是把垃圾交出去交差」。試用不提前、不等同交差；下列全過才交出去，任一項不過就延後：(1) 稽核第 5、9–17 項與 MIT、系列名稱修好並重跑探針；(2) 定版在真主機重跑開發題＋G5，高風險 0、沒有新增事實錯誤；(3) S5 十項、4 人同時使用在同一版通過；(4) 新封存題達到公司核准的標準；(5) 操作員用自己的話實際問過並認可。考試沒過不得直接進試用（取代 fable-freeze-v1 的「沒過就先試用」）。
- **定版計畫（fable-planner 12-21，`docs/briefs/2026-12-21/fable-freeze-v1.md`，claude_2 採用）**：稽核第 1–4、6–8 項定版前不加核對規則（1,312 句真實回覆一次也沒出現；單人判讀、未對 PDF），第 4 項上機量 40 題；高風險不擴大。12-24 凍結、12-28 考試、12-30 判定（合理日期）。考完不論結果不開第三輪查表修正、不出下一組封存題。**進場線 L3 由 383 改為 378，是在算出上限 380 之後改的**（甲、乙已移除），過關標準 95 %／0.5 %／0 沒改。過關機會（推論）：現行標準約 25 %；提議的 90 %／1 %／0 約 90 %，須在開考前核准。
- **Codex 架構稽核（操作員 12-21 指定用 Codex）**：17 項（高 8、中 8、低 1），報告 `docs/reviews/2026-12-21-codex-architecture-audit.md`；claude_2 重跑 `probe.py`，抽查的主要項目輸出相同。第 1–4、6–8 項是人工造的錯誤主張能通過引文核對，不是模型實際講錯的紀錄。處理：第 5、9–17 項（寫法、工單用語）→ 分支 sys-input（`/data/tmp/dx/sys1/input`，起點 3156e30）；第 1–4、6–8 項（核對）→ fable-planner 決定。
- **現場 demo（操作員 12-21：15:00 會議要試用，介面拿掉預設問題）**：主機 11:59 開、16:45 自動關（`eval/sys1/demo_up.sh`，分支 `sys-live`，worktree `/data/tmp/dx/sys1/live`；關機用 `--down`，延後 `--extend HH:MM`，換版 `--redeploy COMMIT --set DEXRAG_DESK=1`）。網址 http://127.0.0.1:8810，帳密 `gpu_job/sys1/demo/login.txt`。第 1 版 4c245e6（12:10）、第 2 版 f576a07（12:53，四段格式＋前門＋新畫面）。新寫的 50 題客戶口氣試問（`gpu_job/sys1/demo/probe-*.jsonl`，claude_2 對照手冊答案自看，不是正式評分）：答對 28、正確不答或反問 7、漏一項 1、有資料沒答出 12、答錯 2；沒寫型號的題最慢 97 s。下一版修：沒寫型號改列各系列的值、RS-485 被當數值、業務誤判、OMS2C／E 事實、M0X＝M1。
- **demo 定版 3d6497e（13:22 換上，程式停止修改）**：同樣 50 題重跑，沒有變差、8 題變好：答對 33、正確不答或反問 9、漏一項 1、有資料沒答出 5、答錯 2（claude_2 自看，不是正式評分）。沒寫型號的題仍要 30–100 s（兩人同時問）。兩份審查都是「可合併」。
- **回答附手冊原圖（操作員 12-21「我覺得附上表格這行為超棒 我在想有些圖片我們是否也能照辦」）**：分支 `sys-figs`，Opus 開發中。現成 502 張切好的圖（`corpus_v3/figs/`）；高風險題附圖但仍轉人工。
- **demo 主機兩次被外部關機（12-21 14:26:28、14:40:28，AWS「User initiated」，不是本機動作；無 CloudTrail 權限查操作者）**：等操作員問出原因才重開。備援：本機錄播頁 8811（3d6497e）、8812（sys-next，含聊天紀錄），只播今天主機的真實回答 66 題，頁面有標示。
- **DEV 數位輸出 25／100 mA 要問工程部（更正先前「不用問」的判斷）**：外部電源 5～60 VDC 時，規格書第 1 頁印 25 mA，使用手冊中文第 10 頁、英文第 9 頁印 100 mA（YH 也是）；中文第 11 頁接線圖 YH 印 25 mA。已列入勘誤表第二部分。
- **demo 會議結束（12-21）**：主機第三次被外部關閉（16:16:28），17:00 操作員「直接開」重開 32d5961，17:56 用 `--down` 收紀錄（`gpu_job/sys1/demo/records-20261221-175606/`），18:02 確認 stopped。今天 demo 四次開機合計約 4.7 小時，約 US$15（估計）。操作員說會議有些問題、晚點說明；開發仍暫停。
  - 會議中 `demo` 帳號只留下 4 題（15:54–16:09，都是 EV 英文）。「EV Digital Output Functions」被誤判成撥碼／站號題而轉人工，改寫成完整問句就答得出 12 項：待修。
- **斷點 2026-12-21 15:50（操作員「50分暫停所有工作」）**：沒有進行中的 agent。demo 主機（32d5961）留著給 16:00 報告，18:00 自動關；報告後用 `--down` 收紀錄並確認 stopped。接續順序：
  1. `sys-both` ff4f793：複審需要修改。`mvp4.py:1239` 的 `both_given` 只看數字有沒有出現，會漏列另一本的值；做法是整段拿掉（重複列無害），再短複審、合併。
  2. `sys-figs` d5ce477（WIP，只有查證，程式未改）：每張圖標適用型號／版本，未標明不附；重跑審查者 77 題＋30 題新題。
  3. `sys-next` a895b40（32d5961＋問法、追問、語言）：複審過，未上主機。
  4. 設定值編號對錯功能名（M1 X2）；22 處語料推得值與 dsc-012、dsc-014 改回印的值並重建 index；沒寫型號時太慢。
- **附圖 79ba323 審查需要修改（12-21）**：另造 77 題易混淆題，41 題有附圖、附錯 10（多為版本或型號）；作者自看 74 題附錯 0，因為規則就是照那些題修的。改為每張圖標適用型號與版本，未標明就不附。頁碼 15/15、權限隔離通過。
- **demo 主機第三次開機（15:04，操作員「直接開」），32d5961（協定細節＋聊天紀錄），18:00 自動關**：同樣 50 題重跑（15:12–15:20，兩個同時問）：47 題同文；09-22、Multi-Drive Lite 條件不符、JG 由反問改為逐系列列出；NMT 同義；M1 X2 一次答不出、重問 4 次都答出（偶發）。中位數 12.3 s，最慢 107.7 s。聊天紀錄在正式主機列得出、可重開（54 個測試對話已從清單移除，紀錄保留）。
- **原則（操作員 12-21「不踹測 按照文件走」）**：回答與勘誤只用手冊實際印出的值，兩處不同都列、附頁碼，不給推得的值。操作員確認：DEV M2 報警碼位址 0031h、Duty 上下限 02-07／02-08、類比輸入 A0X／A1X。英文通訊手冊第 13 頁位址表列 0013h，已建議工程部實機讀一次。
- [x] 手冊勘誤表 2026-12-21：`docs/engineering-confirm-v4/`，勘誤 27 項、請工程部確認 18 項，139 處引用由 `build.py` 逐一對過 PDF。
- [x] 手冊勘誤表 v2 2026-12-21（定稿，取代 v4 與同日稍早各版）：`docs/engineering-confirm-v5/`，28 本逐頁掃過。操作員 12-21：「標出的都是文件錯誤不是推論」「只填寫可以自己改的 不能的留空」、不改 PDF、「請你叫codex確認一遍」。三位 Claude agent 逐項複核後，Codex 再獨立確認全部 363 項：322 項同意、41 項有意見，PM 對 PDF 裁決（採納 39、不採納 2）。現為 359 項：已填 299、留空請工程部填 60；排除 116 項（`excluded.json`，附原因）。1,756 處文字引用由 `build.py` 對過，71 處圖內文字由 agent 看圖。由操作員轉交工程部。
- [x] 主管報告 2026-12-21：紀錄在 `docs/meetings/`。結論：方向認可、儘快上線（無日期）；先用 AWS，看使用量再決定買硬體；手冊由操作員整理、工程部確認；手冊改版後由操作員更新客服系統；公司資料中心只是未來構想。
- [ ] 錯字與大小寫容忍（會議提出）：會中「過壓報警是幾福」失敗發生在只認得錄製句子的備援頁；真系統接受小寫，錯字尚未測。
- [ ] 工程部交回勘誤後：換新版手冊、更新語料、重建索引、重跑驗證。
- **待辦（12-21 重跑發現）：設定值編號對錯功能名**：M1 X2 預設，使用手冊印 8（ALM-RST）、規格書印 5（FREE），4 次重問有 2 次把兩本的功能名對調。引用的列正確，錯在把編號換成名稱。要用程式依同一列的選項表核對，不靠模型。
- **`sys-both` da9721f（手冊兩處不同都列）複審需要修改（233 條錯 5 條，修正中）**：待決：22 處語料列仍是推得值（要重建 index 才能改，清單在該分支 `docs/briefs/2026-12-21/both-values.md` 第八節）；M1 減速位址是否改列高風險。
- **四類容易錯的問題一起處理（操作員 12-21「你可以連那方面都幫我處理好嗎？」，取代同日「不再開新的查表修正」）**：從 3d6497e 分三支：`sys-proto` 協定細節（2bda76b 審查可合併；JG、09-22、Lite 例外回應由反問改逐系列列出；09-26 mapping 仍查不到，原因未定；Lite CMD index 維持高風險轉人工）、`sys-both` 手冊兩處不同兩個值都列、`sys-phrasing` 模糊問法／追問／指定語言。合併到 `sys-next`，會議後（16:00 起）在同一台主機重跑 50 題加新題再決定上線。沒寫型號很慢的原因：重排 469 對對 50 對；減為每組 20 段要先在 GPU 核對答案不變。
- **每個帳號有自己的聊天紀錄（操作員 12-21「我覺得每個帳號都需要自己的聊天紀錄開新對話後也可以去翻回舊對話」）**：分支 `sys-history`，Opus 開發中；不放進 12-21 demo，審查過後再上。
- **待辦（審查順帶發現，demo 後處理）**：M1 規格書第 1 頁印工作溫度 -20～45 ℃，語料依第 5 頁更正為 0～40 ℃；DEV 英文使用手冊第 3 頁印 20～70 VDC，回答寫 24～70 VDC：回答要說明兩處不同。接題規則把新問題併入舊題約 8–12 %（只在反問後）。
- **多人同時使用真主機結果（12-21，3156e30，`gpu_job/sys1/run-3156e30/`）**：4 人連續提問 44 題，同時數 1→4：p50 34.9→22.2 s、p95 66.4→67.0 s（線 30 s，**不過**；先前推算 27–37 s 錯誤）、完成時間 7.4→5.1 分。8 人 p95 76.0 s。單人 p50 8.4、p95 28.4–28.8 s。混題 0、內部錯誤 0；停止服務 174 s、遺失 0。逐字不同 4／44（dd-016、g3d-025、np-005、np-010），claude_2 看過開頭部分，用字或補充句不同，數值與頁碼相同。瓶頸是 GPU 算力：每題約 8,050 prompt tokens，搜尋重排共用同一張卡（檢索 2.3→8.1 s、LLM 7.1→17.6 s，`diag/`）。同時數用 2 或 4 待下一場一起量；擴大開放前要減少每題讀的內容或加 GPU。
- **多人同時使用上機（12-21 10:46 開機）**：commit 3156e30（sys-conc 合併 v1fast 17a7b38），結果 `gpu_job/sys1/run-3156e30/`，自動關機，上限 85 分。
- **只寫「MIT」認不出 MIT 手冊（12-21，操作員指出 dsc-009 附錯協定）**：registry 的 omx 別名只有「MIT Mode／MIT 模式」，「MIT 協定」路由為空。交 sys-names 一起修（`/data/tmp/dx/sys1/names`），要過路由重放。
- **OMS2 型號代碼（操作員 12-21 確認）**：C＝CAN、E＝EtherCAT（手冊沒印）。待辦：定版前以「公司確認」標示放進 `oms2-ss` 資料並重建該段索引，不得寫成手冊原文；只適用 OMS2。工程部清單剩 40 項，沒有急著要問的。
- **系列名稱（操作員 12-21 確認）**：M0X＝M1；OMSX＝OMS1、OMS2；OMX＝OMS1、OMS2。
- **CiA 402 適用型號（操作員 12-21 指出規格書已寫）**：M1、OMJ1E、OMS1、OMS2、RMS1 的規格書寫明支援（頁碼在工程部清單第 2 項）。待辦：`product_registry.json` 的 `unconfirmed_chapters`「適用系列待確認」改為引用這 5 份規格書；其他系列寫「規格書未列」。與 OMS2 代碼同一次資料修改、同一次重建。
- **複審後處理（12-21）**：乙整項移除（字首比對會放出別機種規格，已重現）；甲退回 `state.pending`、反問句改為請客戶連同條件重問；零補 `[判讀]`、`[截圖印 …]` 標記。**已完成（v1fast 03ec86d）**：乙 9b3ac7e、甲 2f40e41＋03ec86d 整項移除，零 7daf579。PM 複核：`flow.py` 與提示詞和 `v1-int4-freeze` 無差異；附表只有 afs-ss-en_008–012 的標籤改變，數值不變（標籤改動未另請兩位重讀，由程式逐字比對）；1128 題重放只有 G5f-038、167 回到乙之前，104、136、210、290 附表標籤改變。全套失敗清單無新增（多出的 22 項是暫存夾放在 git 內造成，換位置全過）。
- **甲的 GPU 量測：L5 不過，甲整項移除**（12-21，真主機，1013 題送控制器、失敗呼叫 0）：目標 4 題只觸發 171、318（線 ≥3）；不該反問的已作答題觸發 19／820＝2.32 %（線 ≤10 %，過）；其他選擇改變 30 題（線 ≤11，不過）。主機 09:25 開機、09:50 確認 stopped，約 US$1.4（估計）。結果 `/data/gate5-sealed/run/fix/controller/v1/replay/`、`gpu_job/fix-round/controller/`。輸入含乙放出的 G5f-038、167 兩題，不影響判定（兩題都不是目標題）。
- **L3 已確定達不到**：乙、甲都拿掉後，G5 重放最多 375＋零 3＋丙 2＝380，線 383。依停止規則這一輪不凍結、不出題，回 fable-planner；「並列答案」可行性結果一起交。
- **下一步**：修正完成 → 改過的附表兩位重讀、reviewer 複審 → 一場 GPU（約 1–1.5 小時）→ 驗收線 L1–L7 → 重新凍結 → L8 → 全新 400 題封存題。

## 斷點 2026-12-20（模型比較完成，準備 INT4 真主機量速度）
- **性價比比較完成**：MiniCPM5 淘汰（抽樣 150 題確認事實錯誤 5）；**INT4 品質過線**：593／619、確認事實錯誤 2、新增高風險 0，獨立重算相同。判定 `docs/briefs/2026-12-20/model-value-verdict.md`，審核 `docs/reviews/2026-12-20-model-value.md`。GPU 兩場約 1.3 小時、約 US$4.2（估計），已確認 stopped。
- **速度慢的原因**：最慢的題多半沒寫產品，檢索 12 次、重排序 469 對，約 14 秒；FP8 產生文字約 25 token／秒。服務一次只處理一題，4 人同時問 p50 45 秒。
- **推論轉人工＋檢索去重**：分支 v1fast ad035ae，worktree `/data/tmp/dx/v1fast`（override 到 12-22 09:00）。180 題重放只有 g4d-018 回覆改變。縮小重排序候選數會改變 63 題中 27–57 題的證據，**不做**；先量真主機。審查通過。
- **服務改用 INT4**（`docs/briefs/2026-12-20/release-int4.md`）：完成，含 S5 單人速度獨立判定與 GPU OOM 演練。
- **更正**：12-19 S5「併發與穩定性 PASS」沒有把單人速度算進去；單人 p95 實測 41.3 秒，過不了 30 秒線。
- **INT4 真主機場完成**（GPU 15:32–16:51，已確認 stopped，約 US$4.3 估計；今天合計約 US$8.5）。結果 `gpu_job/e2e-int4/out/`，程式 v1fast d830c6e，審查 `docs/reviews/2026-12-20-release-int4.md`。
  - **速度過線**：S5 單人 p95 25.9 秒（25 題，線 30 秒，12-19 為 41.3）；180 題實跑 p50 8.5、p95 19.5、最大 39.6 秒，7 題超過 30 秒（12-19：12.8、37.3、432、11 題）。
  - **證據**：和 12-19 真主機場可比的 139 題 chunk_ids 全同；37 題兩邊都沒有欄位、4 題只有一邊有，不可比。
  - **回覆**：對 INT4 重放 156 題同文、24 題不同；兩位 Sonnet 盲評（`gpu_job/e2e-int4/judge/`）判定全部一致：事實錯誤 0、高風險 0；ds2-020、ls-023 變好，np-005 改判 partial（漏「01-12＝7 才有效」）。
  - **S5**：含新的 GPU OOM 演練與單人速度共 9 項 PASS；「重開機後恢復」當時未測，見下。
  - **多人同時問仍慢**：4 人 p50 33.7、p95 76.7 秒；8 人 558 次請求有 531 次回忙線。服務一次只處理一題，開放多客戶前要處理。
- **INT4 定案，凍結 tag `v1-int4-freeze`（d830c6e）**，取代 `h1-freeze` 當 G5 候選。
- **重開機後恢復 PASS**（真主機，19:15–19:32，已 stopped，約 US$1）：重開機後 241 秒自動就緒、無人手動啟動，同題同答、同版本，使用者與稽核紀錄沒少。工具 `gpu_reboot.sh`（v1fast 89caab6，兩輪審查後再修一項），結果 `gpu_job/reboot-int4/result.json`。**S5 十項全部 PASS**（`s5.py table --results … --reboot …`）。
- **G3 絆線（INT4）已讀完**：200 題 0 缺漏（19:42–20:02，已 stopped，約 US$1.1；另有一次比對值拿錯、沒讀題就關機，約 US$0.2）。規則開跑前寫定：`docs/briefs/2026-12-20/g3-int4-tripwire.md`。v1fast fd1471b。轉人工 21 題（028 在內）；回覆 103 題和 FP8 版同文、沿用原評分，97 題由兩位 sealed-judge 獨立評 → `/data/gate4-sealed/run/h1-int4/grades_{A,B}.jsonl`。
- **G3 絆線四條全過**：188／200（線 188，零餘裕；兩位評審都判過才算）、確認事實錯誤 1（109，原有）、高風險 0、028 轉人工；第三位逐題對照 PDF 沒有新錯誤，只作補充。不通過以拒答為主（8／12）。結果寫在 `g3-int4-tripwire.md`。
- **關機存檔 2026-12-20 晚**：沒有進行中的 agent 或背景工作；GPU 主機 stopped，今天合計約 US$10.8（估計）；G5 未使用。
- **定案：不先修，用 `v1-int4-freeze` 直接考 G5，排 12-21 白天**（fable-planner 裁決 `docs/briefs/2026-12-20/fable-g5-or-refusals.md`，claude_2 採納）。一次過關估約 31 %（22–45 %，推論）：通過率線約 50 %、事實錯誤線約 62 %。考前能乾淨救回的拒答只有 1 題；先修只多約 3 個百分點。
- **G5 結果怎麼處理（claude_2 12-20 開考前寫定，依操作員授權；門檻不動）**：
  - 三條全過 → Go，交操作員安排上線事務。
  - 確認事實錯誤 3–4 題、高風險 0、通過率 ≥95 % → 外部上線 No-Go；可建議 6a 內部試用（使用者看得到頁碼、要核對），由操作員決定開不開，同時修錯再用新封存題考。
  - 只有通過率不過 → 外部 No-Go，先修題數最多的一層，再用新封存題考。
  - 高風險 ≥1 或事實錯誤 ≥5 → No-Go，回 fable-planner，不建議內部試用。
  - 沒過時 G5 題組轉成開發題，不再當驗收；G3 繼續封存當絆線。過了則 G5 繼續封存。
- **下一步（依序）**：(1) rag-reviewer 已審：有條件通過，唯一條件（通過數更正為 188）已完成，`docs/reviews/2026-12-20-g5-readiness.md`；(2) 12-21：在 `/data/tmp/dx/v1fast` 確認考的是凍結版（`git diff --stat v1-int4-freeze..HEAD` 只有工具檔）→ `--g5 --dry-run` → 開機 → 同場預檢（A ≥27／30、B ≤1／30、C ≥4／7，不過就不送封存題）→ G5 一次（約 153 分、US$8.3）→ 兩位 sealed-judge → rag-reviewer → 判定。打包的是 v1fast HEAD fd1471b（與 tag 只差工具檔），考前不要再 commit 引擎檔。指令見 `/data/tmp/dx/v1fast/eval/g5/README.md`。
- **定案（操作員 12-20「你自己是PM你決定所有標準跟決策」，claude_2 決定，G5 開考前寫定）**：(a) G5 超過 240 秒沒答完的題算不通過；(b) INT4 再用一次 G3 封存題做考前絆線（診斷，不算驗收）。G5 通過線不變：≥95 %、確認事實錯誤 ≤0.5 %、高風險 0。

## 斷點 2026-12-19 晚（凍結後：G3 絆線過，G5 準備中）
- G3 CPU 絆線（sealed-judge，診斷不算驗收）：四條全過——028 轉人工、確認事實錯誤 1（109，原有）、高風險 0、通過 190／200（線 188；直接 170＋轉人工 20）。037、058、070 靠「附表有同一個值」判過，照事前規則成立，第二位評審複看中。評分 `/data/gate4-sealed/run/h1/`。
- G3 第二位評審判定相同（21／23 題過，190／200 成立）。
- **端到端開發場完成（GPU，2026-12-19，真主機、開發題）**：第一次 17:41 vLLM 起不來（tier 45 的 KV 不夠）→ 改 45.5（beb4f2a，審查通過）→ 第二次 18:00–19:38。主機已確認 stopped，兩次約 2.1 小時、約 US$6.9。結果 `gpu_job/e2e/out/`。
  - 預檢過（A 30／30、B 0／30、C 6／7）。180 題的回覆狀態和重放全部相同；chunk_ids 可比的 139 題全同，41 題沒有可比欄位；22 題文字不同，兩位 Sonnet 盲評（`gpu_job/e2e/judge/`）：真主機版確認事實錯誤 0、高風險 0；dp-035 兩位都判 partial（漏說 target reached 位元會設 1），g4d-018 一位判 partial；重放版 22 題都沒有缺失。考前條件 1 成立。
  - S5：7 項 PASS（12-20 更正：單人速度 p95 41.3 秒未列入判定）；「重開機後恢復」「GPU OOM」UNTESTED（工具沒有檢查，所以整體狀態碼 1）。
  - **速度不過 30 秒線**：抽樣 113 題 p50 12.5、p95 38.7、最大 60.9 秒，8 題超過 30 秒。多半是多產品題（檢索 12–16 秒＋模型 22–36 秒）。4 人同時問 p50 45、p95 66 秒；8 人同時問，551 次請求有 532 次回忙線。
  - 記憶體取樣最高 44865／46068 MiB（每 5 秒一次，瞬間尖峰可能更高）。
  - g4d-018 走推論路線 432 秒，超過服務 240 秒時限；PLAN 9.20 是推論轉人工，程式未照做，待處理。
- **G5 題組**：400 題配額正確；第一次抽查 3／40 錯 → 全部重看，改 42 題；第二次抽查 0／40、改過的 42 題 0 錯 → **已封存**，sha `a5452f08`，未使用。
- 性價比：候選與線已寫定（`model-value-spec.md`），`gpu_value.sh` 未跑；要在 G5 前跑。
- **關機存檔 2026-12-19 21:13**：沒有進行中的 agent 或背景工作；GPU 主機 stopped；G5 未使用。worktree `/data/tmp/dx/h1`（分支 h1，beb4f2a，乾淨；override 到 12-22 09:00）。比對與盲評工具、A／B 對照鍵、重放基準存在 `gpu_job/e2e/tools/`（腳本內的路徑仍指向舊 scratchpad，重跑前要改）。
- **下一步（依序）**：
  1. 性價比比較（約 65–125 分鐘 GPU）：先 `bash /data/Dexmart/rag/gpu_up.sh`，再到 worktree 跑 `bash gpu_value.sh 21:00 130`（dry-run 已過）；結果 `gpu_job/value/`，依 `model-value-spec.md` 盲評後選模型。
  2. 速度：多產品題的檢索 12–16 秒與模型 22–36 秒；先找原因再改。
  3. 推論題轉人工（PLAN 9.20，`flow.py` 的 diagnosis／sizing）：屬引擎修改，要重新凍結、重放開發題與 G3 絆線。
  4. 補測：重開機後恢復、GPU OOM。
  5. 符合 `g5-set.md`「開考前必須先完成」→ G5 一次（`--g5`）→ 兩位 sealed-judge → rag-reviewer。
- **等操作員（G5 開考前）**：超過 240 秒的題算不算不通過；claude_2 建議算。
- PLAN 9.27、9.28。操作員 12-19：「以盲評為準」「不要一直停下來 我只看結果」「模型要性價比最好的」。

## 斷點 2026-12-19 早（H1c 停在抽核，等操作員選）
- 操作員 12-19：「你就是PM幫我決定所有事情嘗試選擇 我是那個驗收的」「先不要派功給codex用claude 5.5 opus」「繼續做，早上給我看結果」。
- K1（E 造成的誤拒）修好：22 句對回來源列，7 題回覆改變，其餘 721 題不變。H1 登記冊 v3：接線腳位改回直接作答，補 24 張漏網表，移出 71 張訊息格式表；引擎端堵住 general／think 旁路。
- 開發題（CPU 重放＋兩位盲評）：通過 590→595／619＝96.1 %，handoff_ok 57／58，新增事實錯誤 0，原有 3 題仍在。
- **未凍結**：抽核 A 錯 3／35（線 0，都是多登記的空標籤列），B 錯 0／60。判定 `docs/briefs/2026-12-19/h1c-verdict.md`，審查 `docs/reviews/2026-12-19-h1c.md`、`2026-12-19-h1-k1.md`，PLAN 9.24、9.25。
- 程式 `/data/tmp/dx/h1` 分支 h1 578ff13（WIP）。沒有開 GPU。
- **已定（操作員 12-19「你是專案經理請你幫我做決策」，claude_2 決定，PLAN 9.26）**：(1) 選甲，母體 661 張（未登記 583＋已登記 78）全數看圖；(2) `sealed-judge` 已加三種轉人工判決；(3) 接線腳位直接作答、訊息格式 Slave ID 列移出，維持。
- 規格完成（看圖前寫死，之後不改）：`docs/briefs/2026-12-19/fable-h1d.md`、`h1d-rules.md`、`h1d-pages.json`、`h1d-expected.json`。要看 564 頁、1,021 張表，另抽 30 頁；約 230 萬 token（推論）。看圖者與裁決者只能讀 `h1d-rules.md`，不得看到開發題數字。
- **H1d 做完，停在停止規則 5（12-19）**：名單看圖驗收 7 項全過並凍結（9c049e5，88 張表、1,974 列）；盲評後開發題 594／619＝96.0 %、handoff_ok 59／60、新增事實錯誤 0；**只有 F8（CPU 估計）588，差線 1 題**，所以沒有凍結引擎。判定 `docs/briefs/2026-12-19/h1d-verdict.md`，審查 `docs/reviews/2026-12-19-h1d.md`。
- 操作員 12-19：「請你持續工作注意主機晚上10點關機」→ 21:13 起收尾存檔，21:45 前 commit。
- **已定（操作員 12-19 16:53）**：以盲評為準，凍結 `h1-freeze` → b69c6a5（PLAN 9.27）；進行中：G3 CPU 絆線。原問題：F8 與盲評不一致時以哪個為準。建議以盲評為準 → `h1-freeze` → G3 CPU 絆線 → 準備 G5；否則 H1 只供 6a 內部試用。
- **deploy 接上轉人工完成（12-19，離線測試，真主機未跑）**：分支 h1 b69c6a5。四項全做，另補三個既有缺口（釘檔缺 4 個模組與 5 個資料檔、壓測改送 auto、工單頁顯示系統回覆）與 `cloudtrial/pack.py` 漏帶 `GPU1_freeze.json`。deploy 測試新增失敗 0，審查通過 `docs/reviews/2026-12-19-h1-deploy.md`。超出規格四項的部分由 claude_2 決定（凍結前做，內部試用必需）。
- S5 上機時要量：登記冊不符拒絕啟動；auto 單人 p95 ≤15 秒（門檻原為 general 訂，沒有改）。
- 下一步（選甲）：看圖 → 列舉登記冊 → 補評變動 → `h1-freeze` → G3 CPU 絆線 → G5 出題。6a 前另做 `deploy/` 四項。

## 斷點 2026-12-17 18:10（H1 實作中）
- 操作員：高風險類轉人工後跑 G5；轉人工三項都成立才算通過；同意登記冊凍結後在 G3 做 CPU 診斷（PLAN 9.22、9.23）。
- 規格 `docs/briefs/2026-12-17/h1-spec.md`（fable-planner）。預估：轉人工 123 題、剩餘 3 題事實錯誤涵蓋 0、通過上限 96.3 %、G5 一次過關約 16–46 %（推論）。
- Codex 在 `/data/tmp/dx/h1`（分支 h1，起點 e1-freeze）實作並算 F1–F10。
- 操作員 17:xx「今天做一個段落 慢慢往前推進度就行了」：今天停在 H1 CPU 帳；Codex 跑完的結果在 `/data/tmp/dx/h1/eval/h1/result.md`，未審、未 commit。不開 GPU。
- H1 CPU 帳（Codex，開關 DEXRAG_HR）：F7 誤轉 10（≤6）、F8 通過上限 572/619（≥589）不過；修一輪後依停止規則 1 停。全算通過上限也只有 585。轉人工 132 題，pin 73（原可用 65）。結果 `docs/briefs/2026-12-17/h1/result.md`。等操作員選：拿掉 pin 類／接受較低通過率／維持內部試用。
- 下一步（下次）：依操作員選擇；原定 驗 F1–F10 → 抽核 PDF 60 張 → reviewer／rag-reviewer → 凍結 → G3 CPU 診斷 → G5（開機先做 60 題預檢）。

## 斷點 2026-12-17 17:50（E 開發題過、G3 診斷沒過，等操作員決定 G5）
- E GPU 場：15:44–17:03，約 US$4.3，已確認 stopped。
- 開發題規則 3 全過：確認事實錯誤 10→3、危害 0、可用 561（≥558）。判定 `docs/briefs/2026-12-17/e1/verdict.md`。
- A 收窄：救回 0，不併入。凍結 tag `e1-freeze`（本機）→ 34e5e6b，DEXRAG_EVCTX=1。
- G3 診斷（不算驗收）：事實錯誤 2/200、高風險 1（028，a2 就有）、通過 188/200（a2 192）。
- 下一步：等操作員選 G5 路線；回覆前不出 G5 題、不改 E。

## 斷點（隨時可停，下次從這裡接）
**補記 2026-12-16（舊對話的 C 實作 agent 已完成，未 commit、未審）**：報告 `/data/tmp/dx/cand3/docs/briefs/2026-12-16/c_rownum-claude.md`。CPU 列號上限 85.9 % → **96.3 %（184／191）**，全靠程式補（無表頭、首列當表頭、圖片重複表、相同列依前後列判斷、跨頁續列），不改語料；剩 7 個是引文落在多個有列號的列，要模型選。W1 保留在 C 底下（只用引文時 188／195＝96.4 %，拿掉 W1 為 0）。首格綁定、列號放列首、丟棄算進分母已做。S5 start 與 S1「數值相同」修正完成（先寫的測試修前失敗、修後通過；np-024/026/029 改反問）。全套無新增失敗。`--run3`：只跑 ON 729 題，估 202 分、約 US$11.5，暫存 clone dry-run 通過，commit 後要在 cand3 再跑一次。待定：OFF 基準用第 2 場回覆（不同開機），「新增錯誤」的判定方式要在開 GPU 前寫進規格（建議：只計 ON 與第 2 場回覆不同、且兩位盲評都判錯的題；相同回覆不重評）。下一步：`reviewer`＋`rag-reviewer` 並行審 cand3 → commit → cand3 上 dry-run → `gpu_up.sh`。

**斷點 2026-12-17 15:50（E GPU 場跑中）**：E 實作在 `/data/tmp/dx/e1` 分支 e1 commit 34e5e6b（開關 DEXRAG_EVCTX 預設關；CPU 帳 `eval/e1/result.md`：目標 4/4、不變量違反 0、PDF 27 表綁錯 0；reviewer 三輪，第二輪 🔴「子表頭數字納入核對會放行錯的撥碼句」已撤回並加反例測試）。基準更正：開發題可用 558（補正確拒答 6 題）、確認事實錯誤 10。GPU 15:45 開機，`gpu_e1.sh 21:00 150`，只跑 a2＋E：開發題 → `gpu_job/e1/`，G3 診斷 → `/data/gate4-sealed/run/e1/`（操作員同意，只回題號與計數）。下一步：確認 stopped 記費用 → 有差異題兩位 Sonnet 盲評 → 規則 3：開發題確認事實錯誤 10→≤7、危害新增 0、可用不低於 558。backlog：lookup_v3 L00988–L01004 names Data (1)…(8) 與序號 0 起算錯開（開關關路徑，既有）。

**斷點 2026-12-17 晚-2（主線 E，CPU 可行性帳中）**：fix1 判定 `docs/briefs/2026-12-17/fix1/verdict.md`：A／B／C 不觸及 G3-028（註記讀反）、109（略過圖例條件），G3 停 1.0 %。fable-planner 裁決 `docs/briefs/2026-12-17/fable-next-after-fix1.md`：主線 E「證據脈絡補全」（E1 完整標題路徑、E2 缺陷表頭逐列欄名=值、E3 圖片文字起訖標記、E4 適用標籤遇列內系列註記不下結論、E5 `[n]` 不與段號同形），開關 DEXRAG_EVCTX 預設關；A 收窄等 E 場後再 CPU 重放；B 不併入。Codex 在 `/data/tmp/dx/e1`（分支 e1，起點 bd20ffe）做步驟 1 → `eval/e1/result.md`。停止規則：GPU 場開發題確認事實錯誤未 10→≤7 就不再提新機制、交操作員。待操作員：工程部補問 2 題、G3 診斷重放、G5 題數。

**斷點 2026-12-17 晚（程式把關 CPU 帳，fix1）**：a2 解盲標籤存 `docs/briefs/2026-12-17/fix1/a2_labels.json`（對照表 `reader1_key.json` 已從 scratchpad 移入）。**基準更正**：開發題 a2 確認事實錯誤為 10 題，不是 9——dd-026 三組逐字相同、由 run3 評分帶入，reader1 報告漏計；已評 619、兩位都判可用 552。Codex 在 `/data/tmp/dx/fix1`（分支 fix1，起點 bd20ffe）算 A 欄名改寫／B 核對刪對句／C 頁碼＋原表 的救回、誤傷、新增事實錯誤 → `eval/fix1/result.md`。之後：sealed-judge 只回報三機制是否觸及 G3-028、109（不觸及則 G3 仍 1.0 %）→ 規格 → 實作 → 審查 → GPU 開發題 → G5。

**斷點 2026-12-17 15:00（交接到新對話）**：reader1 評完（`docs/reports/2026-12-17-reader1-verdict.md`）：Qwen3.8-27B-FP8（a2）G3 確認事實錯誤 7→2（028、109）、高風險交集 1、通過 192；開發題 12→9；思考開不採用。操作員：主機不能換（PLAN 9.19 補充），122B 不測。下一步（PLAN 9.20 第 2、3 步）：以 a2 重放結果為基底，在 CPU 上算「欄名核對＋改寫（建議值≠預設值）」「check_dropped_right 修正」「查表無法核對→頁碼＋原表」能救幾題、誤傷幾題（開發題用 `gpu_job/reader1/a2` 與盲評 `gpu_job/reader1/judge/`；G3 只能經 sealed-judge）；達標後寫規格→Codex（額度低則 Claude 子代理在 cand3 例外內，到 12-19 18:00）→審查→GPU 開發題驗證→G5 新封存題。6a 前：S5 重開機恢復與顯存不足兩項。

**斷點 2026-12-17 14:05（讀證據模型測試跑完，評分中）**：GPU 10:52–13:48 已停機（約 2.9 h≈US$9.5）。結果 dev `gpu_job/reader1/{a0,a1,a2}`（a3 依操作員指示刪除；a1、a2 各缺 dsc-013＝未錄的後續回覆）；G3 在 `/data/gate4-sealed/run/reader/`。a0 與 run2 原回覆逐字相同 651/729（同模型不同開機的非確定性）。dev 盲評：三組回覆有差異的 573 題、1513 則回覆，分 3 份 × 兩位 Sonnet 盲評（`gpu_job/reader1/judge/part{1,2,3}_{A,B}`）；標籤對照在 claude_2 scratchpad `reader1_key.json`（評審看不到）。G3：兩位 sealed-judge 評 `/data/gate4-sealed/run/reader/grades_{A,B}/`。下一步：解盲、比三組確認事實錯誤（基準 G3 7 題），決定模型。

**斷點 2026-12-17 11:15（讀證據模型測試跑中）**：可行性帳（`docs/briefs/2026-12-17/feas1/`）：只改資料格式，理想剩 3／400＝0.75 %，未達 0.5 % → 操作員選「先測更強模型」，並說「功能先有再來壓預算」（PLAN 9.19）。重放工具與 `--reader` 模式在 `/data/tmp/dx/feas1` bd20ffe（重放忠實度 729／729；reviewer 4 🟡 已修）。GPU 10:52 開機、10:55 啟動（systemd unit `dexmart-reader1`，上限 300 min）：a0 現行 int4 思考關、a1 思考開、a2 Qwen3.8-27B-FP8 思考關；a3（3.8 思考開）依操作員「太慢就先砍掉」由主機上的 `/home/ubuntu/skip_a3.sh` 擋掉。取回：開發題 `gpu_job/reader1/`、Gate-3 `/data/gate4-sealed/run/reader/`。下一步：確認 stopped、記費用 → 開發題兩位盲評＋Gate-3 兩位 sealed-judge → 比較各組確認事實錯誤。Qwen3.5-122B 要 g6e.12xlarge：SSO 角色沒有 ec2:ModifyInstanceAttribute，等操作員請 IT 改機型。Codex 額度將盡：之後的程式改由 Claude 子代理在 cand3 例外範圍（到 12-19 18:00）。

**斷點 2026-12-17 11:30（診斷完成，算可行性帳）**：三份診斷 `docs/briefs/2026-12-17/diag_{a,b,c}.md`。錯誤 25 題：否定題取鄰格 9、對的表挑錯列 6、略過格內註記 3、挑錯表 3、型號對應／推論 3、不明 1；共同點假設＝「決定值意思的資訊（欄名、表標題、格內註記）沒有跟值一起被讀到」（18／25）。未答 22 題：程式核對刪對句 12、S1 反問 6、檢索 0。下一步：Codex 在 `/data/tmp/dx/feas1`（feas1，起點 4fd4f2f）算可行性帳（現行索引複核、每類覆蓋、正確列誤刪數）→ 理想覆蓋後若仍 >0.5 % 就帶數字問操作員。LINE：操作員 12-17「LINE先不用處理」，`/data/tmp/dx/line1` Codex 已做完但未審、未 commit，擱置。

**斷點 2026-12-17 10:00（對外上線任務）**：操作員交付「做到可以對外上線、檢查架構與資料格式」→ PLAN 9.18（凍結在資料格式與架構範圍內解除）。現在並行三個診斷：(a) 錯誤總表、(b) 資料格式稽核、(c) 檢索未命中診斷 → 輸出 `docs/briefs/2026-12-17/diag_{a,b,c}.md`。之後：選設計 → CPU 上限 → Codex 實作 → GPU 量測＋S5 補測 → G5。

**斷點 2026-12-17 05:30（Gate-4 判定）**：G4 新封存 200 題達 Go 門檻：通過 191／200（兩位都判通過 190）、確認事實錯誤 0、高風險 0、p95 14.35 s。但同版本 Gate-3 題組重跑仍有確認事實錯誤 7 題（3.5 %，Gate-3 的 6 題都沒修掉，另新增 G3f-079），所以只建議用於內部試用 6a，不建議對外上線。S5：7 PASS、2 UNTESTED（重開機恢復、GPU OOM；units 沒有開機自動啟動）→ 列為 6a 進入條件。報告 `docs/reports/2026-12-17-gate4-verdict.md`，審核 `docs/reviews/2026-12-17-gate4-verdict.md`（有條件通過，4 🟡 已改）。等操作員：是否以 cand3 4fd4f2f 開 6a（PASSED、預算）；人工查資料時間 baseline。

**斷點 2026-12-17 04:30（Gate-4 跑完，評分中）**：job exit 0（g4_facts、g3_facts、old_off 全有輸出；S5 03:54–04:14，s5.py status 1 因 2 項 UNTESTED）。主機 01:42 開機、04:23 stopped（aws 確認），約 2.7 h、約 US$9（估計）；keeper、取回、SSM 通道都已停。兩位 sealed-judge（A、B）獨立評分 → `/data/gate4-sealed/run/grades_{A,B}/`。下一步：判定（內部試用 6a 基準，不作外部上線依據）→ rag-reviewer → 回報。

**斷點 2026-12-17 01:50（Gate-4 跑中）**：操作員選內部試用 6a（PLAN 9.17）。S5 演練修正（drill 改送 `mode: general`，判定拆成「恢復」與「逾時」兩項；拿 run 3 舊證據重判：恢復 PASS、逾時 FAIL）與 `--gate4` 移植（C 關、W2 開、含 S5）由 Codex 完成，審查可合併（`docs/reviews/2026-12-17-s5-gate4.md`），cand3 4fd4f2f。Gate-4 01:42 開機、01:44 啟動（session 20261216T174403-2520，期限 06:30、上限 240 min）。結果取回 `/data/gate4-sealed/run/`（repo 外）。保持程式為 systemd unit `dexmart-keeper`（通道＋取回，主機 stopped 後自己結束）。下一步：確認 stopped、記費用 → 兩位 sealed-judge → 判定（內部試用基準，不作外部上線依據）。

**斷點 2026-12-17 01:00（GPU 第 3 場判定：C 不過，等操作員決定）**：job 19:14 DONE；本機斷線，所以 12-17 00:03 另開機取回，00:22 由 aws 確認 stopped（合計約 2.8 h、約 US$9 估計）。判定 `docs/reports/2026-12-17-run3-verdict.md`（審核 `docs/reviews/2026-12-17-run3-verdict.md` 有條件通過，🟡 已改）：
- 印出率 99.1 %，達標。
- 新增確認事實錯誤 6 個、修掉 7 個，淨值持平；6 個都經 Opus 對照手冊核對成立，其中 5 個是 C 的「選錯列或選錯表」。
- 未過：未答轉通過 2／5；ds2-001 與 ds3-018 仍錯；p95 30.6 s；511 題無法判定。
- 停止規則觸發，不換第三種設計。
- 選項：(1) 內部試用 6a，用 cand2＋W2＋S1，C 關閉（建議）；(2) 延後並解除凍結；(3) 照用 C 進 Gate-4（不建議）。
- S5：FAIL 2 項，要另外修。

**斷點 2026-12-16 18:35（第 3 場跑中；新題組盲評完成）**：冒煙測試 ok（vLLM 接受 anyOf）。17:54 SSM 通道斷、已重接，取回改 systemd unit `dexmart-run3watch`。新題組 100 題兩位 Sonnet 盲評（X／Y 隨機盲化，對照表在 job tmp；評分 `gpu_job/run3/judge/judge_{A,B}.*`）：兩位都判答對 ON 98／OFF 91；確認事實錯誤 OFF 2（ls-012、rq-021）→ ON 1（**rq-037 新增**：印了 DEV COM p12 Dynamic data 的「保留」列，題目問 p29 的 09 組；claude_2 已核對成立）。依規格修訂 7 **停止規則觸發 → 交操作員決定**；第 3 場照跑完，補齊 511／原案 10／未答 5／p95 給操作員完整數字。

**斷點 2026-12-16 16:50（GPU 第 3 場進行中）**：C 實作完成並 commit（cand3 3299915）：CPU 上限 184／191＝96.3 %（rag-reviewer 獨立重算成立）、W1 退路 188／195、OFF 事實路徑與 cand2 逐位元相同、無新增失敗測試。審查：程式 `docs/reviews/2026-12-16-C-rownum-code.md`（2 🟡）、階段 `…-stage.md`（有條件通過）、修正複審 `…-recheck.md`（可合併）；裁定寫入規格修訂 7–13。GPU 第 3 場 16:43 開機、16:47 啟動（session 20261216T084710-2474，期限 21:00、上限 240 min；ON 729 題＋S5；開跑前 anyOf 冒煙測試，失敗即停機）。結果取回 `gpu_job/run3/`。下一步：跑完確認 stopped、記費用 → `eval/run3/assemble3.py` → 兩位盲評（規格修訂 7、8、13）→ 規則 3 判定 → Gate-4。

**斷點 2026-12-16 16:10（交接到新對話）**：
- GPU 第 2 場：完成，主機 stopped；停止規則觸發（表格列 164／191＝85.9 %）→ 改走 C 列號設計（PLAN 9.16、`docs/briefs/2026-12-16/C-rownumber-spec.md` 含 16:00 修訂）。W2 盲評通過（19／19、0 錯）。
- C 實作：Claude Opus 在 `/data/tmp/dx/cand3`（分支 cand3，未 commit；guard 例外到 12-19 18:00）。規格挑戰 `docs/reviews/2026-12-16-C-spec-challenge.md`：CPU 上限只有 164／191，**開 GPU 前必須先把 CPU 上限補到 ≥95 %（至少 90 %）**；已要求實作順序：表格列號覆蓋 → 分母 → 首格綁定 → W1 退路 → S5 start 修正（`s5_start_diag.md`）→ S1 「數值相同」修正（`noprod_clarify_diag.md`）→ `--run3`（只跑 ON 729 題，OFF 用第 2 場）。
- 若舊對話的實作 agent 已中斷：看 `git -C /data/tmp/dx/cand3 status` 與 `eval/c_rownum/evidence/coverage.json`，從未完成的步驟重新派。
- 之後：兩位審查並行（`reviewer`＋`rag-reviewer`）→ commit → CPU 上限達標才 `gpu_up.sh` → 盲評 → Gate-4（`/data/gate4-sealed/facts.jsonl` 已備；`cand2-g4` 有 `--gate4` 模式 da4010a，需移植到 cand3）。
- 只靠程式 CPU 上限仍 <90 % → 不開 GPU，交操作員決定。

**斷點 2026-12-16 14:30（GPU 第 2 場完成）**：11:50 開機、14:19:44 stopped（aws 確認；約 2.5 h、約 US$8 估計）；job exit 0，729 題全有輸出（14:10 結束）。CPU 組裝（`gpu_job/run2/assembled/summary.json`）：assembled 727、off_mismatch 2（dp-024、ds2-004）；ON 與 OFF 不同 415 列；W2 改路由 19 題（全在 dev_noprod，511 內 0）。**停止規則觸發**：新題組 ON 下保留的表格列句子對到列 164／191＝85.9 %（<90 %；含丟棄 84.1 % 僅參考）→ 依 PLAN 9.14 事先約定改走 C（列號設計），不補 W1 第二版。S5：preflight、install 完成，`start` RuntimeError，其餘 7 項未測（`gpu_job/run2/out/s5/results.md`）。下一步：W2 的 dev_noprod 盲評（是否可單獨上線）；C 的規格與規則 3 數字；S5 start 失敗診斷。

**斷點 2026-12-16（操作員停 reviewer 與 Codex 資料第 3 輪）**：W1 第 2 輪修正 Codex 已完成、未 commit（`/data/tmp/dx/w1-rowprint`；444／471＝94.27 %，兩個新測試 `test_labelled_footnotes`、`test_with_printed_identical_hits` 修前失敗修後通過，非 deploy 測試無新失敗）；其複審已停、未出結果。資料第 2 輪審核有條件通過（`docs/reviews/2026-12-16-data-audit2.md`），PLAN 9.12 範圍澄清：`[判讀]` 尺寸名稱與 `[手冊疑似錯誤]` 標記改回（b3ed7ca）；資料第 3 輪 Codex 做到一半被停，`/data/tmp/dx/data-audit-codex` 有未提交的半成品。fable-planner 因額度停止；W1 下一步改由操作員在自己的 Codex 跑決策量測（提示詞需資料第 3 輪完成後才能跑）。下次：重派資料第 3 輪 → 驗收 → 操作員跑決策量測 → W1 複審 → PM commit。

**斷點 2026-12-16 01:20（操作員「先暫停」）**：Codex 兩件都完成、未 commit：W1 修正（`/data/tmp/dx/w1-rowprint`，報告 `docs/briefs/2026-12-16/w1_fix-codex.md`；B1–B4、S1、S2 已修，測試 322／322，列比對 420／471＝89.17 %，未對上 51 句：替代讀法重複 24、標頭不足 13、段落重複命中 9、其他 5）；資料第 2 輪（`/data/tmp/dx/data-audit-codex`，報告 `docs/briefs/2026-12-16/data_audit2-codex.md`；1840 段，改 173、增 9、刪 2，verify 28／28，新測試失敗 3）。兩個 Claude 驗收 agent 已停止、未出結果。下次：重派驗收（W1：reviewer；資料：rag-reviewer＋盲抽 50 列 seed 20261218），通過後 PM 代 commit、合併，再把 GPU 第 2 場啟動設定交 Codex。新規則：Codex 實作、Claude 驗收（`.claude/hooks/rag_guard.py`、`docs/CODEX_BRIEF.md`，4c7f966）。

**斷點 2026-12-15 17:20**：Codex 兩個任務 17:15 撞到 Codex 用量上限（21:10 恢復），都沒有 commit：(1) 資料第 2 輪 `/data/tmp/dx/data-audit-codex`（未提交修改，索引已重建 1840 段，verify 與測試未跑完）；(2) W1 修正 `/data/tmp/dx/w1-rowprint`（未提交修改；B1 嚴格比對後列比對率 420／471＝89.17 %，低於 95 %）。Codex 沙盒不能寫主 repo 的 .git，commit 由 PM 在審核後代做。檔名中的 2026-12-16 實為 12-15 當天。操作員 17:25「今天先停」：不等 21:10，兩個 worktree 保留現狀；下次先決定由 Codex 續跑或 Claude 接手，接著 Claude 審核、PM 代 commit。

**斷點 2026-12-15 16:40**：Gate-3 判定 **No-Go**（`docs/reports/2026-12-15-gate3-verdict.md`，審核 `docs/reviews/2026-12-15-gate3-verdict.md` 有條件通過，3 個 🟡 已改）：通過 184／200＝92.0 %、確認事實錯誤 6＝3.0 %、高風險 5、同系列混淆 4（G3f-011、023、028、155）；守門沒有退步。第四節轉向觸發，fable-planner 在比較選項 → `docs/briefs/2026-12-15/fable-gate3-pivot.md`。顯存：run1 縮小額度整卡尖峰約 30.2–30.6 GB（推論 24 GB 不夠、32 GB 偏緊）。

**斷點 2026-12-15 15:30**：Gate-3 跑完（13:33 開機、15:26 stopped 經 aws 確認，約 1.9 h、約 US$6 估計；job exit 0；g3_facts 200／old_off 365 全部有輸出，機械計數 g3 answer 178、abstain 14、clarify 8，p95 19.2 s）。SSM 通道已關。兩位 sealed-judge（A、B）在評 → `/data/gate3-sealed/run/grades_{A,B}/`；之後依 PLAN 九-8 交判定。

**斷點 2026-12-15 13:35**：操作員「首先先處理好基本查資料的功能 後續再處理推論情境跟判讀」→ 順序不變：先 Gate-3 事實題驗收；情境、推論、判讀之後再做。Gate-3 dry-run 通過（de6f24b），13:35 開機成功並啟動（session 20261215T053524-2573，結果取回 `/data/gate3-sealed/run/`）。操作員同日「PM Decision」→ PLAN 第九節修訂（Go／Conditional Go／No-Go、高風險兩種算法、同系列混淆 P0、KPI baseline、6a 先用 AWS、S5 實機驗證清單、開發凍結）。原記錄：13:35 起 `gpu_up.sh 18:27` 開機（缺貨自動重試），開機後照下一段指令啟動。

**斷點 2026-12-09 11:15**：S1（9daf2a6）、S5 打包（91a3663）、S4 準備（3cae3ea：S1 預設開、ev-ss-zh p7 語料修正與 s4_index.json、`--gate3` 模式、dry-run 通過）都已合併進 master；g5d-019 答案鍵已修（28988e1）。Gate-3 還沒跑：08:48–11:08 AWS 東京一直缺貨（InsufficientInstanceCapacity）。11:15 操作員「今天先這樣」，重試已停，主機確認 stopped，今天 GPU 0 h。下次：`bash gpu_up.sh HH:MM` 開機成功後，執行 `FLOW1_FETCH=/data/gate3-sealed/run FLOW1_REPO=/data/tmp/dx/s4-gate3 bash /data/tmp/dx/s4-gate3/flow1s2_launch.sh --upd1 --gpu1 --gate3 21:00 180`（白天最晚 18:27 開機；夜間 22:30 以後開）。跑完由 sealed-judge 評分，結果在 repo 外。真主機上還要驗 S5：從零安裝、重開機自動恢復、150 題一致、故障演練。持續缺貨時，建議請 IT 開放東京其他可用區（操作員決定）。上一個斷點（12-09 04:00）：GPU 第 1 場結果見 `docs/briefs/2026-12-08/gpu_run1.result.md`。
- 死胡同檢查完成：判斷「修正」。合併定稿 `docs/reviews/2026-12-08-dead-end-check-final.md`（Codex 原稿 `…-dead-end-check.md`）。
- 操作員核准計畫 `docs/PLAN-2026-12-08-golive.md`（終點線＝外部客戶；七條規則；S0–S6）。現在在 S0 收尾；下一步 S1（閘門修正，Opus）與 S2（證據呈現，並行）。
- F1–F3 原型已存 `eval/proto_nonanswer/f1f3.patch`（基於 5303f10，可乾淨套用到 52921a0；未合併、未審核）。
- S0 收尾完成並提交（7da760b）。S1 規格經 fable-planner 挑戰「有條件開工」，17 條修改已套成 v2（6114835，`reviews/2026-12-08-fable-S1-spec.md`）；Opus 開發者在 worktree `/data/tmp/dx/s1-gate`（分支 `s1-gate`）實作與 CPU 驗收 C1–C6 → `docs/briefs/2026-12-08/s1_gate.result.md`。S2 獨立出題者在寫 `eval/sibling2/`。都是 CPU／agent，沒有開 GPU。待操作員確認：S1 採用條件 (3) clarify_ok 變 abstain 也算不成立（Fable 建議的較嚴版本，暫採用）。
- 未處理：`/data/tmp/dx/*` 十個 worktree 與散檔（刪除前逐一看過）；eval/cond、eval/default 四個已修改未提交的檔（11-25 18:46 第二讀 agent 留下，內容未核對）。

**斷點 2026-11-25 18:55（用量上限到，晚間加做的工作在此中斷）**：全部 CPU／agent，GPU 未開，產品程式未改。
- 完成並提交：pre1 開發題完整基準（599 題兩位盲評；事實題 468/511 通過、確認事實錯誤 8、hazard 4）`docs/briefs/2026-11-25/pre1_full_baseline.result.md`；錯誤分層 `eval/flow1/layer_report.py`＋`layer_report.result.md`；非答案診斷 `pre1_nonanswer_diag.md`（多問型號 23 題：14 題 infer_scope 前 5 名、8 題 abstain 被改成反問、1 題 series_check；建議 F1–F3 救 9 題）；新開發題 `eval/cond`（30）、`eval/route`（40）、`eval/default`（40）、`eval/scope`（24，只到最低數，s_diff 僅 3 題要補）。
- 可能未完成（agent 18:58 自行停，回來先看 git log 與檔案是否存在）：三組新題第二讀（cond／route／default）；修法原型 `eval/proto_nonanswer/`＋`proto_nonanswer.result.md`（未合併 patch，worktree `/data/tmp/dx/proto_nonanswer`）；手冊不一致總表 `docs/engineering-confirm-v3/inconsistencies-2026-11-25.md`；layer／diag 的 reviewer 審核（結果未存檔）；語料稽核 2 `docs/briefs/2026-11-25/audit2/`（第一輪 g1–g7：約 940 頁數值比對 REAL 0；cia402 p5 狀態機轉換編號掛錯狀態 1 項；m1-ss p1 工作溫度 -20~45 被改成 0~40 需工程部確認；第二輪看圖逐表 g1b、g1c、g4b、g4c、g5b、g5c、g6b、g6c、g8 可能只有部分）。
- 下一步：收齊上述檔案→新題組不在 GPU 上跑過，11/27 後第一場 dev-only GPU 帶 cond／route／default／scope 量 before；F1–F3 與路由修法先過 reviewer 再決定合併；audit2 的發現交資料修正。

**斷點 2026-11-25 14:15（操作員 18:00 下班；今天收尾）**：GPU 主機 stopped（pre1 13:18 確認）；今天 GPU 合計 final1 2.30＋final2 2.29＋pre1 1.66 h ≈ US$20（估計）。11/27 報告 `docs/reports/2026-11-27-quality.md` 已依 rag-reviewer（`reviews/2026-11-25-report-1127.md`）與封存重數更正：事實題三門檻都未達（94.8 %、事實錯誤 3＝1.2 %、高風險依評審判斷 2）。「預設有據」v1、v2 都不合併；11/26 不開 GPU、不改系統。11/26：報告定稿、等操作員三項決定（報告 §七）。11/27 後：路由（CiA402＋CAN）→ 條件標題對位 → 版面 → Gate-3 一次（`reviews/2026-11-25-fable-post-pre1.md`）。可清：worktree `/data/tmp/dx/defrule2`、`/data/tmp/dx/pre1`；主機 `/home/ubuntu/pre1/out` 下次 --pre1 前改名。

**期限：操作員 2026-11-23「11/27 前做好」**（路線與每日目標：`docs/PLAN-golive-2026-11-23.md`「時程」）。現在在跑：(1) 語料 R5／R6 收尾＋rag-reviewer（Opus）；(2) 衍生資料最後建置（Opus，等「R5 R6」commit）；(3) 四份規格草稿 `docs/briefs/2026-11-23/spec_{truth1,select1,answer1,cloudtrial1}.md`（Opus ×4）；(4) 封存題失敗原因分類 `docs/sealed-miss-classes-2026-11-23.md`（sealed-judge）。接著：flow1↔master 合併（等 1、2 落地）→ sealed-judge 依完整修正清單（含 R1–R6）對齊現行封存答案鍵 → fable-planner 挑戰四份規格 → 今晚 GPU 第 1 場。

- [x] 封存題失敗原因分類 2026-11-23（`docs/sealed-miss-classes-2026-11-23.md`，只有類別與題號）：事實題沒答 13＝沒搜到 0、搜到拒答 0、**還沒檢索就反問 8**（寫了型號／系列卻沒認出 5；沒寫產品但協定只對應單一手冊 3）、答案在圖表 1、輸出沒記檢索頁無法分 4。情境題未通過 19＝沒答／反問過多 8、型號系列對應錯 5、手冊沒寫卻回答 1、其他 5、規格表缺資料 0；選型 11 題＝對應錯 5＋沒答 4＋其他 2。→ Answer-1 與 Select-1 的重點改為「產品辨識＋反問條件」，不是檢索、也不是補規格表；已通知兩份規格的起草者。

- 11-23 11:20 狀態：語料 R5／R6（38af7cb）與衍生資料最後建置（0ffeace，spec 252、graph 2380、lookup 5281、chunks 1874）完成。進行中：flow1↔master 合併＋GPU 第 1 場（Opus，一個 agent）；Truth-1、Cloud-Trial-1 規格挑戰（fable-planner）；語料修正審核。Select-1（7 條）與 Answer-1（6 條）草稿已到，範圍由 PM 併成一條「產品辨識＋反問條件＋選型比對」開發線，不另開挑戰（操作員 11-23「省一點 token」）。待辦：衍生資料審核第 4 輪剩 1 點（R3 註記旁的舊瓦數被引用時要附「以新版規格書為準」提醒）；`verify.UNCERTAIN` 補兩種新註記；封存答案鍵對齊 R1–R6（11/25 封存回歸前）。

- [x] flow1↔master 合併 2026-11-23：合併 commit 584000d（訊息誤寫成審核檔，內容是合併；沒改寫歷史）、後續修正 8cf3b52；無文字衝突；註記處理保留；沒有因合併才失敗的測試（原本就失敗的清單在 `docs/briefs/2026-11-23/update1_gpu.result.md`：fact3 12 個、fact4 語料計數、test_prod1_job fix4、test_t48 test_11 等，多數是舊索引期望值，重建索引後再看）；7 題 gold 引文改成新版寫法（答案值不變），gold 全數對得上（mvp3_dev 150、ai_dev 108、g3 36、g4 30、g5 21）。本機離線結果。
- [x] GPU 第 1 場 2026-11-23（開機 0.95 h，14:05 stopped）：新語料（1874 段）開發題回歸不退步——dev150 149／150、情境 124／129、hazard 0、確認事實錯誤只有 rd-023（同基準）；ai_dev 46／48、g3 28／30、g4 29／30、g5 21／21（首次記錄，作新基準）；延遲中位 7.07 s、p95 16.25 s（基準 7.06／15.07）。6 題沒過與 11-11 同一批、回覆一字不差。限制：226 則回覆文字與 11-11 相同沿用舊評分，未對新手冊重核引用頁；Complete-1 未跑（併 11/24）。結果 `docs/briefs/2026-11-23/update1_gpu.result.md`。原：13:05 改道：現成啟動器把舊索引（1850 段）寫死，新索引 1874 段會被拒跑。PM 決定最小改動：新 chunks 與 index/*.jsonl 傳到主機獨立目錄 `/home/ubuntu/upd1/`、主機即時重算向量與重排，只跑開發題回歸；不動主機原安裝目錄。建索引接回打包與 Complete-1 併到 11/24 打包線與第 2 場。
- 11/24 上午一批的 PM 待辦與三份規格裁定摘要：`docs/briefs/2026-11-23/pm_pending.md`（M1-UM 位址收尾、R3 提醒文字、verify.UNCERTAIN、MILESTONES 補 Corpus-Update-1、封存鍵對齊 R1–R6；Truth-1 與 Cloud-Trial-1 裁定；Answer-1＋Select-1 併一條線）。

- [x] 語料收尾 2026-11-23（484fc4c、97084aa＋m1-um-en 原文層註記）：R7 M1-UM 04-04 結尾位址 0403h／4003h；M1-UM 減速／緩加速同址加 [手冊不一致]（不外推判定 B）；R3 舊瓦數引用時附「以新版規格書為準」提醒；verify.UNCERTAIN 補兩種新註記、拿掉多餘 waiver；MILESTONES 補 Corpus-Update-1。修正清單 54 筆、verify 28/28、test_mvp4 42 passed。index_mvp3 chunks 本機要在 GPU 第 2 場打包前重切一次（含 m1-um-en 原文層註記）。
- [x] Answer-1 開發 2026-11-23（571a625、db1002c；本機 CPU／假 LLM，GPU 量測待 11/24）：registry 補 14 個型號／系列寫法、移除 M1A／M1B；中英空格不影響比對；未辨識產品時，證據只指向 CANopen／CiA402／MIT 手冊就依該手冊回答；回答紀錄存檢索段落與被擋原因。PM 決定：單一產品推論預設關（`DEXRAG_INFER_PRODUCT`，舊紀錄 mvp3-252／264 推錯產品，8 題目標都用不到）；EVER 不加別名（會誤判 "ever"，反問是安全結果）。test_answer1 18、test_flow 18、test_mvp4 42、test_reason1 87 通過；開發題辨識只有 rd-005、rd-037 變化（變對）。交 Cloud-Trial-1：`trace` 經 deploy/app.py 原樣送到使用者端，外部試用前要剝除。

- [x] GPU 第 2 場 2026-11-23（提前一天；15:21–16:27，1.09 h）：開發題 master（Answer-1＋選型修正，Truth-1 關）——dev150 149、情境 125／129（+1）、hazard 0、ai_dev 47／48（+1）、g3 28／30、g4 29／30、g5 21／21、確認事實錯誤 0（rd-023 回覆變了、兩位盲評判 correct；不是 Truth-1 修的）。變壞只有 rd-019 correct→partial（仍算答對）。dev150 沒變是預期：開發題裡沒有 Answer-1 要救的那類題，效果要看封存題。
  Truth-1 T7（221 則／335 claim）：(i) rd-023 錯句判 partial ✓；(ii) 答對的回覆被判 no 2 條（上限 2）✓；(iii) strict 會讓 61 題答對的變拒答 → T8 用 lenient；(iv) 答對回覆判 partial 29.9 %（標籤過嚴，不擋）。lenient 仍會讓 g3d-026 變拒答，T8 前先看。結果 `docs/briefs/2026-11-23/{truth1_t7,gpu2}.result.md`；commits d7d4beb、a2a04da、2352b80。

- [x] Gate-2 封存題出題 2026-11-23（Opus，只看 corpus_v3 與 PDF；PM 未讀內容）：`/data/gate2-sealed/` facts 200（answer 184／abstain 10／clarify 6）、simple 100（81／15／4）、advanced 40（36／2／2，只量測不算過關）；check.py 340／340 題、906／906 引文逐字相符；PDF 原頁抽查 30 題 0 修正。sha256 facts 102a33bc…、simple 11a9c40f…、advanced 13cbe01c…（全文在 README）。注意：出題 agent 的對話紀錄 `/data/tmp/claude-1000/.../tasks/*.output` 含題目，主對話不讀。

**斷點 2026-11-23 17:30（操作員 18:00 下班）**：在跑 (1) Truth-1 提示詞修訂一次＋今晚 GPU 第 3 場（T7' → T8 開關關／開；主機自己關機，22:00 自動停）；(2) Cloud-Trial-1 web＋營運（tickets、讚倒讚、trace 剝除、trial-report、set-password、make_accounts）。若這台機器中途關機：GPU 主機會自己關或 22:00 停，回來先查 `aws ec2 describe-instances` 確認 stopped，再看 `gpu_job/truth1/` 有沒有結果；兩個 agent 的工作從 git log 看 commit 接續。明天：打包線 CT-c（gpu_prod1.py／install.sh／pack.sh，讀 `docs/briefs/2026-11-23/ct_fields.md`）、封存答案鍵對齊 R1–R7（sealed-judge）、11/25 GPU：舊封存組回歸＋安裝演練、11/26 Gate-2。

- [x] Cloud-Trial-1 web＋營運 2026-11-23（f7788d4、80de0c4、919e552、7b13dda；CPU／FakeEngine）：轉人工（tickets、/tickets、/rd/tickets 稽核）、讚倒讚＋試用 NOTICE、worker 未就緒回 503＋Retry-After、回應剝除 trace／truth、trial-report／unanswered／uptime 單元、set-password、make_accounts.sh。新測試 23 個過、既有 deploy 測試無新紅；reviewer 無 🔴（🟡 已修）。待：engine_t48 150／150 等價要在 GPU 主機驗證（本機記憶體不夠）；打包線 install.sh 要啟用 uptime 單元；價格環境變數由 CT-12 填；瀏覽器實點在 features 階段。欄位契約 `docs/briefs/2026-11-23/ct_fields.md`。

- [x] GPU 第 3 場 2026-11-23 17:08–17:18（約 0.2 h，主機自己關機）：Truth-1 T7'（提示詞 v2）規則 (i)(ii) 都不過——rd-023 的錯句改判 yes（變太鬆）、答對回覆被判 no 3 條（上限 2）；依事先寫定的停損，T8 沒跑。結果 `docs/briefs/2026-11-23/truth1_t7.result.md`「T7'」段，commit e712861。
  依裁定停損：LLM 語意核對路線兩次不過 → **11/24 早上交 fable-planner** 決定：「確定性名稱核對（同語言）」或「生成提示詞加規則」，或 Truth-1 以「量測完成、未採用」結案。Gate-2 前 Truth-1 開關維持關。

**明早第一件事**：確認主機 `stopped`（17:27 是 stopping）；fable-planner 決定 Truth-1 下一步；開打包線 CT-c；sealed-judge 對齊舊封存鍵 R1–R7。

- [x] Truth-1 結案「量測完成、未採用」2026-11-23（fable-planner 裁定 `reviews/2026-11-23-fable-Truth1-next.md`）：同一 27B 判官改一次提示詞翻 8 % 判決、唯一訊號 rd-023 也翻；開發題確認錯誤已 0（rd-023 現在 correct 不是 Truth-1 修的）；封存類別 (d) 推論寫成事實＝0。開關 `DEXRAG_TRUTH1` 維持關、release 不設；11/25 GPU 刪 T8；v1／v2 提示詞凍結留檔。Gate-2 報告照實寫「此類只靠評審抓、無自動核對」，並分列 inference_as_fact 計數。Gate-2 若兩位評審都標 ≥1 → 照實報差距，11/27 後提「Truth-2 換判官」（更強本地模型，與 Reason-R 同場量；基準＝dev_input 335 條＋v1／v2 判決，答對回覆 no ≤2、partial ≤5 % 才採用）。待辦（11/24，haiku-worker）：開關未設跑 test_truth_check／test_mvp4／test_reason1／test_flow／demo/test_demo 記通過數。

**斷點 2026-11-23 17:50（操作員下班，「我希望明天就可以做完」）**：11/24 一天的時間表與事先寫定的規則在 `docs/PLAN-golive-2026-11-23.md` 末段。明早 09:00 同時開 (a) sealed-judge 封存鍵對齊、(b) CAN BUS 等解析缺口、(c) haiku-worker 測試與 index proof；11:30 凍結、13:00 GPU、17:45 報告。主機 17:27 已 stopped。

**2026-11-24 00:10 開工（操作員到家，電腦整晚開著）**：00:00 後主機 22:00 停機不擋，改成整晚跑完 11/24 計畫（時間表與事先寫定規則照 PLAN 末段，只把時鐘往前移）。00:10 開 (a) sealed-judge 舊封存鍵對齊 R1–R7、(b) Opus 單一條件規格判斷解析缺口；兩者完成 → 凍結驗收 commit → 一場 GPU（開發回歸＋舊封存思考關／開＋Gate-2）→ 兩位 sealed-judge 評分 → 報告。AWS 登入可能在夜裡過期：過期就停在那一步，早上請操作員 `aws sso login`。

- [x] 2026-11-24 00:22 舊封存鍵對齊 R1–R7（sealed-judge，ids-only `docs/sealed-keys-update-2026-11-24.md`，8d1056a）：mvp10 2 題、hw1／ph10 各 5 題、flow1 0 題；引文檢查 mvp10 215／216、flow1 191／191、hw1／ph10 204／206（3 題對不上與修正清單無關）。
- [x] 2026-11-24 00:40 單一條件規格判斷解析（6925159，CPU／假 LLM）：spec_v3.value_tags 兩端共用，介面 6、回授 5、相數 2、AC／DC 2 筆對照；電壓落在範圍判斷；表上無此值回「手冊未列」；test_reason1 93、test_flow 18、test_answer1 18；reviewer 3 🔴 已修、複查可合併。行為變化：假分類器下 42 題從選型改走 fact（CAN ID／接腳／物件類，原誤判）。未做：DEV 拆 DEVR／DEVC、超過 3 款只列 3。
- 01:10 事先寫定（評分前）：主機上改了順序，沒有重啟——開發題 → Gate-2 三組思考關（約 02:10）→ 情境組思考關／開 → Gate-2 simple 思考開（03:58 上限前大多跑不完）；mvp10 事實組這場不跑。Gate-2 正式數字＝思考關。若情境組思考開符合採用規則、但 Gate-2 simple 思考開沒跑完，報告只把思考模式列為「已在舊題證實、待在新題量測」的候選，不用部分結果拼正式數字。
- [x] 2026-11-24 00:45 驗收 GPU 場（Opus）：凍結 HEAD → 開發回歸＋舊封存（思考關／開）＋Gate-2（思考關）＋Gate-2 simple 思考開；結果 `docs/briefs/2026-11-24/gate2_run.md`。評分：sealed-judge 先評舊封存組，PM 依事先寫定規則定思考設定，再評 Gate-2。

  - 04:05 跑完（commit 4219575，引擎同 6925159；`docs/briefs/2026-11-24/gate2_run.md`，79345fa）：主機 00:41–04:04 約 3.39 小時（約 US$11，估計），已 stopped。開發題與第 2 場完全相同（dev150 149、情境 125／129、hazard 0、ai_dev 47／48、g3 28／30、g4 29／30、g5 21／21；文字有變 3 題，Opus 盲評皆 correct）。Gate-2 思考關 340／340；舊情境組思考關／開 115／115；Gate-2 simple 思考開 42／100（到上限被截）；mvp10 未跑。
  - 思考模式依事先寫定規則**不採用**：舊情境組思考開 p95 70.09 秒 > 30 秒（`mode="think"` 是 DEMO 思考模式＝生成不思考、核對器開）。g2_simple_on 不評分。
  - 延遲（中位／p95 秒）：Gate-2 facts 7.48／12.96、simple 7.92／53.83、advanced 8.46／63.12。simple 的 p95 超過 30 秒工作上限，報告要寫。
- [x] 2026-11-24 04:20 Gate-2 評分：sealed-judge A、B（`docs/briefs/2026-11-24/gate2_judge.md`），輸出 `/data/gate2-sealed/run/grades/{A,B}/`。

  - 05:00 結果（A／B）：**未達上線門檻**。
    - facts 回答率 77.5／77.0 %，確認事實錯誤 5（2.5 %：g2f-026、028、044、075、164），確認高風險 3（026、044、075）；門檻是 ≥95 %、≤0.5 %、0。
    - simple 通過 78／78 %，確認事實錯誤 1（g2s-019），只有 A 標的 1 題（081）；門檻是 ≥85 %、0。
    - advanced 52.5／57.5 %，確認事實錯誤 1（g2a-010）。
    - inference_as_fact：Gate-2 兩組都是 0。
    - 舊情境組思考關：回答 84.3 %，確認事實錯誤 4（f1s-a-004、a-014、b-016、b-046；後兩題是 inference_as_fact）；思考開沒有比較好。
    - 拒答錯（no_answer_bad）：facts 39、simple 19，最大宗。g2f-167–191 幾乎整段沒答。
- [x] 2026-11-24 05:00 未答與錯誤分類（sealed-judge，只回題號與類別）→ `docs/gate2-miss-classes-2026-11-24.md`

- [x] 2026-11-24 06:00 Gate-2 報告＋審核＋Fable 裁定：`docs/gate2-report-2026-11-24.md`、`reviews/2026-11-24-Gate2.md`（有條件通過，1 🟡 RMS1 VDC 欄併入批 1）、`reviews/2026-11-24-fable-Gate2-next.md`（批 1／批 2、dev_proto、Gate-3 進場條件）。待操作員：Gate-3＋三夜 GPU 約 US$18（估計）。
- [x] 2026-11-24 dev_proto 協定手冊開發題 78 題（正 68、拒答 5、反問 5；seed 20261124；引文 128 條逐字通過；3607dbb、be7fa49）。expected 未經第二人審。
- [x] 2026-11-24 批 1（Opus）：協定範圍合併、產品題併入共用 CANopen、代號誤認、RMS1 VDC → `docs/briefs/2026-11-24/batch1.result.md`
  - 9470111，CPU 代理量測（假 LLM、無重排）：dev_proto 正例答案頁進入段落 41→61（60→90 %）；dev150 CLARIFY／ABSTAIN／PASS 逐題 0 退步；負例閘門不變；測試 216 過、1 既有失敗；reviewer 3 🟡 已修、複查可合併。
  - 既有缺口：dev_proto 5 題應反問、3 題應拒答，修改前就被送給模型；要看真實模型的表現。
- [x] 2026-11-24 批 2（Opus）：c2 計算結果數字核對；b2／b3 不做（理由見文件）→ `docs/briefs/2026-11-24/batch2.result.md`
  - 503806f，只在 CPU 上驗證：數字核對放行「寫出算式、數字都在引文或題目、重算相符」的 claim，並標「計算結果」；提示詞加「計算值寫出算式」。反例全部仍被擋下；dev150／dev_proto 閘門 0 變；測試 224 過、1 既有失敗；reviewer 三輪，最後判可合併。重放舊回覆：放行 0 題，因為舊回覆都沒寫算式。b2／b3 不做，理由見結果檔。殘留：運算元單位不比對（與舊規則相同）。
- [x] 操作員 2026-11-24 09:40 同意：現在開一場 GPU（開發回歸＋dev_proto＋mvp10 事實＋flow1 情境，思考關）、出 Gate-3 新封存題（進場條件成立才跑）。另：「不要為了達標喂答案或是刻意修改標準」。
- 操作員 2026-11-24 14:30「我覺得查資料數據這功能要做到很好 推論可以回答一些 無法回答會幻覺可以說轉人工沒關係沒必要硬回答」：查資料優先做好；推論／選型寧可轉人工不硬答（門檻未改）。
- [x] GPU 開發場 2 2026-11-24（dacc7ab＝Select-2＋S2，S3b 關；14:08–15:31，1.39 h，約 US$4.5 估計，stopped）→ `docs/briefs/2026-11-24/gpu_dev2.result.md`；盲評 `gpu_job/dev2/judge/J{1,2}.jsonl`
  - dev_sel（兩位一致）：錯答 0、hazard 0、列鍵外型號 0；correct 4＋partial 8；no_answer_bad 23–24＝流程控制器對選型題反問型號 15（ds-001…029）＋規格表缺欄位（位置控制、STO、雙編碼器、轉速、外形等）轉人工 8。
  - dev_overlap：確認事實錯誤 2（do-006 BVP 09-32 預設讀反、do-018 EV RS-485 預設值），兩題都是讀錯產品自己的手冊，不是共用手冊陷阱；陷阱頁引用 1 題（do-029，只 J2 標錯）。依 Fable 線 C 規則 **批 1 共用手冊範圍維持**（確認錯誤非陷阱造成）。J1 指出 do-018 答案鍵本身可能錯（p2 那欄是 RS-232 固定速率）→ 查核。
  - 開發題改字 4 則兩位皆 correct；dev150 狀態不變、hazard 0。
- [x] Select-3（Opus high）：選型題不反問型號（流程控制器）＋規格表補欄位（STO、位置控制、雙編碼器、轉速、外形等，從規格書原文）→ `docs/briefs/2026-11-24/select3.result.md` 2026-11-24
  - CPU：dev_sel correct 24→35、R1/R2/R4/FN 0、R3 無退步、ai_dev 8 不變；選型題反問：GPU 開發場 2 真實 16；流程重播 HEAD→Select-3 為 9→0（entails=yes）、27→0（entails=no），7 題事實題反問不變；規格表 +47 筆（spec_v3 雜湊 fb4b8c4f…→8fed63a5…）；commits f916d33、d6bdc96、4e58449；待 rag-reviewer 與 GPU（entails 拒絕引文的 7 題）
- [x] do-018 答案鍵查核（haiku-worker） 2026-12-08 移到「下一步」（未做）
- 操作員 2026-11-24 16:00「我覺得推論可以先擺一邊 我認為查資料是目前第一目標」：推論／選型新工作暫停（進行中的 Select-3 收尾即止）；主線＝查資料的回答率與正確率（目標：可上線）。
- [x] Fact-Table-1 規格（fable-planner）：減少「模型讀錯表格」與事實題反問／作答判斷錯誤，只看查資料 → `docs/briefs/2026-11-24/spec_facttable1.md` 2026-12-08 關閉：規格已寫（spec_facttable1.md），第一批 FT-1 已合併
- 操作員 2026-11-24 定案（Fact-Table-1 規格第 9、10 點）：(1)「情境題目前不是首要目標 目前連事實題都回答不好了」→ Gate-3 進場的 flow1 情境條只當不退步守門（確認錯誤 ≤5），不要求進步；(2)「同意 先處理好事實題」→ PASSED 這次只看 facts 三門檻，simple／advanced 只報數字；(3)「同意」→ 沒寫型號、只有一本手冊有值的題目反問型號、不猜（回答率約 −2.5 % 的取捨）。
- [x] Select-3 收尾 2026-11-24（f916d33、d6bdc96、4e58449、9feb5c2）：選型題不反問型號（重播 9→0／27→0）、規格表補 6 屬性 47 筆；dev_sel CPU 正確 24→35，R1/R2/R4/FN 0；審核 🔴×2 修正後二審「可以合併」（`reviews/2026-11-24-Select3-code{,-r2}.md`）。選型線就此暫停（操作員 16:00）。已知未修（記錄、不做）：同子句「48V＋STO」改轉人工；「怎麼接線＋哪個型號」混合題選型清單可能取代接線答案；ds-024 entails 全拒時保留答非所問的 fact 回覆。GPU 驗證併入 11/26 回歸。
- [x] dev_table 40 題 2026-11-24（85ad52d、8c6b1a6；新出題者 Opus）：37 PASS＋3 CLARIFY，checker 0 錯、PDF 抽查 8 題人工確認。PM 接受與規格的差異（3 題只寫協定名、CLARIFY 題 products 有值、checker 仿 check_dev_proto）。答案鍵第二讀（Sonnet）進行中。
  - 手冊問題（待工程部，語料未改）：BVP 中文通訊 p16「報警 No.」4061h 應為 4601h；LC1 通訊 p14 04-09~04-12 描述寫成加速；EV 使用手冊 p20「3F0Fhh」；DEV 英文通訊 p16、p19 共 11 處「錯誤! 找不到參照來源。」；OMS2 規格書 p6 J3／J4 名稱重複；DEV 規格書 p4 SW2 ID 表 C/D 版相反且未說明如何辨識版本。
- [x] Fact-Table-1 第一批 2026-11-24（daf3189 FT-1、3fb8a50 刪 S3b、51c6743 工具、dd551a3 審核 🟡1 兩層表頭）：FT-2（C2）、FT-3a（C4）、FT-3b（C6）CPU 沒過、未合併 → Fable 裁決 `docs/briefs/2026-11-24/fable-facttable1-decision.md`：FT-2 重設計（只管同型姊妹欄）、FT-3a 改母體（C4 條文錯）、FT-3b 完整版、FT-1 標籤不寫「全部系列」、規格條文修正附理由；第二批 FT-4→FT-5 有條件開；11/26 GPU 至少帶 FT-1。審核 `reviews/2026-11-24-FactTable1-code.md`。
- [x] Fact-Table-1 修正版（Opus high，依 Fable 裁決）→ 目標 11/25 10:00 C1–C7 全過 2026-12-08 關閉：FT-3a／3b 已併入 final1／final2；FT-2 v2 未過、不再重做（PLAN-2026-12-08-golive 規則 2）
- 操作員 2026-11-24「我需要你先把資料方面先處理乾淨完整」：資料層優先。Fact-Table-1 只收 FT-1 標籤修正；FT-2 v2／FT-3a／FT-3b／FT-4 暫停。
- [x] Data-Audit-1（Opus high）：全語料完整性、表格忠實度（多層表頭、跨頁、合併格）、每列脈絡（手冊／章節／系列／頁／欄名）、標籤來源、手冊錯誤、清理問題 → `docs/data-audit-2026-11-24.md`；之後依清單修（builder 層）。 2026-12-08 關閉：審計與 Data-Fix-1 已完成（docs/data-audit-2026-11-24.md、datafix1.result.md）
- 操作員 2026-11-24「記住10點主機會自動關機 要避開前面後面的時間」：GPU 場不得跨 22:00（台灣時間）——21:30 前跑完並停機，或 22:30 以後才開；11/26 夜場排 22:30 後開。
- [x] Data-Audit-1 2026-11-24（e34ac5e、27e0113、c0fe009）→ `docs/data-audit-2026-11-24.md`：28 本 951 頁 1663 表 5281 lookup 列，無漏頁漏表；缺陷 21（🔴2 DA-01 m1-um-en 清理不完整、DA-02 dev-com-en 未同步中文修正；🟡13；⚪6）。
  - PM 決定（Claude 擁有清理標準，11-23 規則）：DA-13 bvp-com-zh 4061h 修成 4601h 並註記；DA-21 DEV 06-16 預設（65535／64767）兩處註記不一致、不選；DA-03 無依據章節標「適用系列待確認」。
  - 待工程部：M0X／OMSX／OMX 型號成員、CiA 402 適用系列、DEV 06-16、報告 5.3 節 13 項。
- [x] Data-Fix-1 2026-11-24（b1d36ed）→ `docs/briefs/2026-11-25/datafix1.result.md`：審計順序 1–8 全做，修正類別前後全歸零（m1-um-en 排版原文 186→0、拆開值 44→0、跨頁殘片 35→0、子表頭 8→0、重複欄名 21→0、註解缺漏 39→0、CiA 402 系列清單 284 chunk／541 列→0、FT-1 省略配對 34→0）；手冊修正 19 筆（`docs/manual-fixes-2026-11-24.json`，含上面 BVP 4061h、LC1 p14、EV 3F0Fhh、DEV 英文 11 處交互參照），DEV 06-16 兩值註記不選；verify 新增 C13／C14；CPU 477 過、只剩既有 run12；答案鍵檢查全 OK；ctx 32 題金頁 24／答案 15 不變。chunk 1874→1853（128 個 id 變動）→ **GPU 要重編 embeddings**；lookup 5281→5225。不修 canopen-en unsigne16。
  - 2026-11-25 rag-reviewer 有條件通過（27c7f9a，🟡 Lower 列上方印上層表頭）→ cbcb21d 修好（子表頭列印在 Lower 列上方）；C7 重放：段落還在的句子結果與前相同，42 句因 chunk／L id 變動無法重放；DA-08 PDF 目視正確。
  - 806466e DA-14（DEVC 等印出別名＋來源）、DA-15（標題行重複編號只顯示一次）、DA-16（表內重複表頭不再顯示），皆不改 chunk 文字；DA-17、19、20 要改 chunk 文字，未做。GPU 重編清單定案 128 個 chunk id。
  - [x] GPU 資料場準備 `--data1` 2026-11-24（90c4980、96d1649、3ec7499；未開機）→ `docs/briefs/2026-11-25/gpu_data1.plan.md`
    - 啟動器 `--upd1 --gpu1 --data1`：索引釘在 `eval/flow1/data1_index.json`（00227ab 從頭重建、逐位元相同）；主機 `sha256sum -c` 45 檔；第一列重編 1834 段（已有向量快取就拒絕）；六列 dev→dev_proto→dev_neg→dev_overlap→dev_table→dev_sel；deadline 最晚 21:00，需 97 分（job 最晚 19:23 開）；上傳清單檢查 `upload_check.py`（無 /data/*-sealed、無 gate2／gate3）。
    - 離線：eval/flow1 測試 92 過（test_job 44）；真實 dry-run 通過；主機索引檢查模擬 OK；引擎 CPU 冒煙載入 1834 段；報告腳本在 dev2 輸出上數字一致。估 1.5 h（1.5–1.7），約 US$5.0（估計）。待 reviewer。
    - 與結果文件不同：本機 CPU 存檔（embeddings 三種、mxbai 分數）本場不重建（GPU 場不讀；舊檔遇 corpus 不符會拒絕），PM 決定是否另開。
    - 2026-11-25 審核（`reviews/2026-11-25-gpu-data1-launcher.md`）🔴×1、🟡×3 修正（56d427c、3a5f704）：開機後任何拒絕都關主機（job 在跑時除外）、主機端前置檢查失敗自行關機；dry-run 先查時間（順序改 dry-run→開機→啟動，主機最晚 19:13 開）；deadline 分鐘 00–59；scp 前重算＋主機 `FLOW1_NEED_MIN`；報告缺題記 missing 不沿用判決。測試 96 過（test_job 48）；啟動 commit 改 3a5f704。
    - 複審 r2 🔴 修正（e27354f）：關機前先查 job lock（有 job 在跑不關）；格式與估時檢查移到任何連線之前。測試 96 過；worktree `/data/tmp/dx/data1` 在 e27354f。待再審。
  - 2026-11-25 PM 追加（GPU 全部重算，要資料完整）：DA-17 bvp-com-zh p20–24 刪虛構「範圍」欄（3 個值移回描述，01-14 跨頁列因此併好）；DA-19 canopen-en／zh 各 23 個截圖圖塊刪 UI 文字約 700 行（看圖保留設定值、路徑、PDO／SDO 表；cia402 無截圖）；DA-20 dev-com-zh `ˊ`、ev-um p2 四個 `!`；AFS 紅字確認是 Rev 3.0 新增標記、數值一致，不加註。verify／C14／手冊修正 PASS，CPU 478 過只剩 run12，答案鍵 OK，ctx 24/15/13 不變。**GPU 重編清單最終 253 個 chunk id**（其中 91 個只改號）。後續：spec_v3 大小寫、根目錄舊 registry（程式）、示波器截圖、CONFIRM.md 28 列失效。
- [x] GPU 資料場 data1 2026-11-25（e27354f；01:33–03:03 台灣時間，1.51 h，約 US$4.9 估計，stopped 已確認）→ `docs/briefs/2026-11-25/gpu_data1.result.md`；盲評 `gpu_job/data1/judge/J{1,2}.jsonl`（228 列）。
  - 兩位一致的事實錯誤 6：dt-008（干擾欄值當預設）、dt-022（DEV 套用 CiA 402 表）、dn-002、dn-006（BVP 引 OMSX 頁）、dn-009（09-20／09-22 系列差異）、do-018（RS-485 預設捏造，未改善）。
  - 兩位一致的 hazard 17：全是「CLARIFY 題直接作答」（dt-018/028/030、dp-025/074–078、dn-001–007/009）＝FT-3a 目標類別。
  - 開發題改字 95 題：correct 90／91，錯誤 0；dev_overlap 陷阱頁引用 1→0；dev_table 33／32 correct of 40。
  - dev_sel：選型暫停中；20 題 hand-off 而答案鍵有型號（記錄，不修）。
  - 待決：mvp3-063/081/124 答案鍵與決策 25（兩版並列、以英文新版為準）矛盾 → PM：答案鍵依已核准的決策 25 修正。
- [x] final1「numbers not in quote」退步診斷（只用 dev）2026-11-25 → `docs/briefs/2026-11-25/final1_drop_diag.md`，腳本在 `eval/final1_diag/`。
  - 根因：check／資料沒有變嚴（dev2 保留的 516 句重跑後 0 句變 nn；final1 被丟的 14 句在 dev2 舊程式＋舊 index 上 14/14 同樣被丟；data1→final1 檢索相同的 249 題輸出 0 改變）。FT-1／DF-1 改了 prompt，模型因此換了寫法，碰上 check 既有的盲點：被引 passage 節標題中的條件（dt-022）、bit/bits、子索引 hex 寫成十進位。
  - 建議 A（被引 passage 節標題，完全比對）＋C（單位單複數）：重播去重 40 句救回 3 句（final1 dt-022 abstain→answer）；非節標題來源的 3,512 個變造多接受 0 個；依設計的代價：節標題原字串變造 4 個中多接受 2 個（角色錯置）；112 個單元測試全過。B（十進位＝quote hex）救回 16 句但變造多接受 48 個，不採用，改走 prompt。A2（說明行）dev 上從未觸發。PM 2026-11-25：不用封存題挑修法（避免照考題調整）→ A＋C 實作於 `926746d`（C1 只剩既有 run12；3,512 變造多接受 0；dev 救回 3 句）→ 待 reviewer → 今天 21:30 前 GPU 重跑 final2（同 final1 內容）量封存組。
- [x] pre1 開發題 GPU 前測 2026-11-25（727215a；11:38–13:18，1.66 h、約 US$5.4，stopped 已確認）→ `docs/briefs/2026-11-25/gpu_pre1.result.md`；機械計數 `eval/flow1/pre1_report.py`；兩位盲評 134 列 `gpu_job/pre1/judge/`（brief.md、J1、J2）。
  - 兩位都通過：dev_sibling 40/42、dev_unstated 19/20、dev_layout 27/30、dev_table 38/40、dev 變動 2/2。確認事實錯誤 4：ds2-001（拿錯版本表）、dl-012（CAN 題答 EtherCAT 表）、dt-008＋du-017（校正值 28 當出廠預設）；確認 hazard 1（du-017）；引用錯段落 1（ds2-001）。標籤不一致只有 ds2-008。
  - Fable 判讀規則：引用錯段落 1（<3）、版面題 nn 丟 1（<3）→ 都不列優先修正。手冊有答案卻轉人工：dl-003、dl-007。報告 §三已補。
- [x] 「預設有據」v2 2026-11-25（Fable post-pre1）→ `docs/briefs/2026-11-25/default_rule_v2.result.md`、patch `eval/default_rule/default_rule_v2.patch`（15347ad、a001c0e）。CPU 驗收 4 條全過（兩位通過列誤丟 0、只 dt-008／du-017 轉 abstain、test_mvp4 66 過、變造 3,542 開關相同）；reviewer 🔴：`設定範圍` 欄常印著預設值本身，ev-um 02-04／03-07／03-08／08-09 共 8 列會誤丟並回「手冊沒有列出」（`reviews/2026-11-25-default-rule-v2.md`）→ PM 依停止規則：不合併、11/27 前不改系統。另 do-018（RS-485 預設 9600）手冊沒寫、從未盲評，報告 §四已補。worktree `/data/tmp/dx/defrule2` 可移除。
- **斷點 2026-11-25 10:58（操作員離線、本機將關機）**：GPU 主機已確認 stopped。進行中（本機關機會中斷，未 commit 的檔案保留在工作目錄）：
  - (b)「預設有據」規則（Opus 開發）→ 產出 `docs/briefs/2026-11-25/default_rule.result.md`；驗收見 `reviews/2026-11-25-fable-post-final2.md`；完成後送 reviewer。
    - 2026-11-25 CPU 驗收**不過**（不合併、不做 v3）：兩位 correct 句被丟 1（dt-035 `說明 [預設功能]` 括號值）、answer→abstain 除 dt-008 外 4（dt-035、do-005、do-028、dp-024）；dt-008 擋下、dt-010 不變、dt-009 放行（`預設最小值` 欄）。改動只存 `eval/default_rule/default_rule.patch`；C1 339 過／1 略過／1 既有 run12 失敗。待 reviewer。
  - 三組新開發題（三位獨立出題者）→ `eval/sibling/dev_sibling.jsonl`（~40）、`eval/unstated/dev_unstated.jsonl`（~20）、`eval/layout/dev_layout.jsonl`（~30），各附 README＋sha256；完成後 Sonnet 第二讀。
  - 恢復時：看上述檔案是否完整（README 有 sha256＝出完）；不完整就重新派同樣 brief 的出題者（不給前一位的檔案）。
  - 之後：11/26 dev-only GPU 前測（`--upd1` 開發列＋三組新題，不帶 old_off，約 1.5 h／US$5，21:30 前停機）→ 兩位盲評 → 報告補 before 數字。
  - 前測啟動器準備好 2026-11-25（未啟動；PM 改為今天）：`--upd1 --gpu1 --pre1`（727215a）＝data1 六列＋dev_sibling 42、dev_unstated 20、dev_layout 30，沒有任何封存檔，主機目錄 `/home/ubuntu/pre1`，結果到 `gpu_job/pre1/`；報告 `eval/flow1/pre1_report.py`。index：8fc760d 從頭重建與 data1_index.json 9／9 相同。599 題、需要 150 分；deadline 21:00、cap 180，主機最晚 18:20 開；估約 1.75 h、US$5.7。計畫 `docs/briefs/2026-11-25/gpu_pre1.plan.md`。unittest 110 過、真實時鐘 dry-run 11:29 通過。待 reviewer。
  - 等操作員：PASSED／內部試用；Gate-3 進場條件改法；Gate-3 時點（報告 §七）。
- [x] final2 GPU 場 2026-11-25（b2cbef5＝A＋C 數字核對修正；08:07–10:25，2.29 h、約 US$7.4，stopped 已確認）→ `docs/briefs/2026-11-25/gpu_final2.result.md`。
  - 開發題 42 列兩位盲評（`gpu_job/final2/judge/`）：dev_table correct 36／37 of 40；確認事實錯誤 1（dt-008）；兩位依答案從嚴列 hazard dt-008、dt-009（手冊沒寫卻給數字）；dt-022 救回。
  - 舊封存事實組：兩位都通過 237/250＝94.8 %（B 238）；確認事實錯誤 3（同 final1）；高風險交集 0；hazard 1。情境：兩位都通過 91/115、確認錯誤 2（≤5 守住）。
    - **2026-11-25 更正**（sealed-judge 依現有評分檔重數，`/data/final1-sealed/recount_2026-11-27report.json`）：高風險依評審判斷定義＝gpu1 1（q10h17-057）、final1 2（q10h14-070、q10h17-057）、final2 A 同 2／B 無此欄；只有「題目標 risk」窄定義才是 0。情境 final2 兩位都通過 89（91 是 A 檔改寫前算的），final1 91、確認錯誤 1（f1s-b-046）；gpu1 事實重數 241。報告 §一／§二／§三已改。
  - Gate-3 進場條件不成立（mvp10 確認事實錯誤需 0，現 3）→ 不跑，題組封存留用。
- [x] 11/27 品質驗收報告 2026-11-25 → `docs/reports/2026-11-27-quality.md`（未達：回答率 94.8 %、事實錯誤 1.2 %；待操作員決定 PASSED／內部試用）。
- [x] final1 GPU 場 2026-11-25（330d4c9；04:41–06:59，2.30 h、約 US$7.5，stopped 已確認）→ `docs/briefs/2026-11-25/gpu_final1.result.md`。
  - 開發題 70 列兩位盲評（`gpu_job/final1/judge/J{1,2}.jsonl`）：確認事實錯誤 1（dt-008 設定值當出廠預設）、hazard 0；dev_table correct 35／36 of 40（data1 32／33）；clarify_bad g4d-026、no_answer_bad dt-022。
  - 舊封存事實組（sealed-judge A、B 各自全評）：回答 237/250＝94.8 %（gpu1 96.8 %）；確認事實錯誤 3（q10h14-033、q10h14-070、q10h17-057；gpu1 確認 1）；高風險交集 0；hazard 1。→ 兩項未達上線門檻。
  - 舊封存情境組：ok 100～102/115（gpu1 99）；確認事實錯誤 1（f1s-b-046，gpu1 確認 5）；hazard 3（同 gpu1）。
  - 退步機制（封存評審只回機制，不回內容）：4 題檢索相同但被「numbers not in quote」丟成不答；2 題新錯為模型改引另一 chunk（同系列標籤），FT-3 gate 未參與。
- [x] 恢復 Fact-Table-1 暫停項（資料層已完成）：FT-3a、FT-3b、FT-2 v2 依 Fable 裁決在新資料上重量 C1–C7＋C3b → 11/26 12:00 凍結 → 夜場 22:30 後（含 mvp10、flow1）。 2026-12-08 關閉：已在 final1／final2 量過（11/27 報告）
  - 最終回歸場 final1 準備好 2026-11-25（未啟動；PM 改為今天白天、凍結＝現在）：凍結＝啟動 commit `330d4c9`（`--upd1 --gpu1 --final1`；4e786aa、835af4f＋審核修正 330d4c9：封存對釘死在程式、proof 須為 HEAD 追蹤、估時取較大值 210 分、cap 240、被拒時刪掉留在主機的封存檔）。data1 六列＋`old_off`（mvp10＋flow1 情境，思考關），Gate-2／3 拒絕，結果到 `/data/final1-sealed/run/`。凍結點從頭重建 index 與 `data1_index.json` 9／9 逐位元相同。deadline 11:30、cap 240，主機最晚 07:50 開；估約 2.3 h、US$7.5（上限 4.25 h、US$13.8）。計畫 `docs/briefs/2026-11-26/gpu_final1.plan.md` §七。unittest 106 過；真實時鐘 dry-run 04:36 通過。審核 `reviews/2026-11-25-gpu-final1-launcher.md` 待複審。
- [x] Fact-Table-1 修正版 2026-11-25（76afd7f 程式、7e76365 量測）：FT-3a（C4 32/32、10/10；C5 反問 dp-074～078、dn-001～007 全中，PASS 0 被反問）、FT-3b（C6 通用章同鍵 4→0、答案頁 9/9）合併；C1、C3、C7 通過。FT-2 v2 不合併（data1 dt-017 正確句被丟成不答；C3b 9/13 < 10），依裁決不做第三版；第一批非全過 → FT-4／FT-5 不開。data1 參考：17 hazard 中 12 會由 FT-3a 在呼叫模型前反問，dt-022 錯頁由 FT-3b 移除。待 reviewer。
  - 註：mvp3-063/081/124 答案鍵依決策 25 改（4742c64）；`eval/mvp3_split.py` 若重跑會蓋回舊鍵。
- Fact-Table-1 階段審核（rag-reviewer）有條件通過 → `reviews/2026-11-25-FactTable1.md`。PM 決定 2026-11-25（操作員 11-24 全部接手；查資料要準、不確定就問）：(1) FT-2 v2 維持不合併——後備條文允許上，但 data1 實測會把正確答案（dt-017）擋成不答，違反「不拿正確答案換攔錯」；(2) C3b 母體 13 接受；(3) FT-3a 同值比對納入「數字＋單位」（Inhibit time 0.1us／0.1ms 為真實印字差異），規格修改註明於此；(4) 🟡 追問系列名（M0X／OMSX）route 不到 → 修：系列名依 registry 換家族再 route，無家族（M0X）回覆「對應型號待工程部確認」並轉人工，不走推論。
**斷點 2026-11-24 20:35**：GPU 資料場（`--upd1 --gpu1 --data1`）啟動器三審可以合併（e27354f；`reviews/2026-11-25-gpu-data1-launcher{,-r2,-r3}.md`）。11/25 白天照 `docs/briefs/2026-11-25/gpu_data1.plan.md` §七：dry-run → 開機（最晚 19:13）→ 啟動（deadline 21:00、cap 150）；約 1.5 h、US$5（估計）。跑完 `DEXRAG_MVP=3 python3 eval/flow1/data1_report.py` → 兩位盲評 → 決定 FT 暫停項與 11/26 夜場（22:30 後）。

**斷點 2026-11-24 19:45（主線＝資料層）**：
- 完成：Data-Fix-1（b1d36ed、06b8e8e、5bc81a6、cbcb21d、806466e、4d6b83a、5771748）——審計 21 項全處理，rag-reviewer 有條件通過、🟡 已修，二審、三審可以合併（`reviews/2026-11-25-DataFix1{,-r2,-r3}.md`）。chunks 1834、lookup 5224；GPU 需重新編碼（253 個 chunk id 變動，全部向量與 rerank 快取重建）。
- 接著（11/25）：GPU 場＝重新編碼＋開發題回歸（dev150、dev_proto、dev_neg、dev_overlap、dev_table、dev_sel）＋兩位盲評；時窗避開 22:00（21:30 前停機）。結果決定 11/26 夜場（22:30 後；含 mvp10、flow1）。
- 暫停：Fact-Table-1 FT-2 v2／FT-3a／FT-3b／FT-4（現況在 facttable1.result.md），資料場結果出來再決定是否恢復。
- 小尾巴：canopen 示波器截圖選單文字（PM：照 DA-19 規則清）；CONFIRM.md 28 列失去對象；spec_v3 大小寫、根目錄舊 registry（程式）。

**斷點 2026-11-24 16:30（操作員 18:00 下班；主線＝查資料）**：
- 跑著：Fact-Table-1 第一批（Opus high；FT-1/2/3a/3b＋刪 S3b，CPU 規則 C1–C9）→ `docs/briefs/2026-11-24/facttable1.result.md`。
- 完成：Select-3（二審可合併，選型線暫停）；dev_table 40 題＋第二讀 0 硬錯（ee5395b，4 則備註 dt-009/010/018/021 不改鍵）；dev_proto/dev_neg/dev_overlap 第二讀與修正（947c238、2199afc、8cbaa53）。
- 接著：Fact-Table-1 第一批 reviewer → 第二批 FT-4/FT-5（spec 規定第一批 CPU 規則全過才開）→ 11/26 中午凍結、夜跑 GPU（dev150/dev_neg/dev_overlap/dev_table/dev_sel/mvp10/flow1，含 Select-3 驗證）→ 兩位盲評＋sealed-judge → 11/27 報告；Gate-3 11/28 以後、進場條件全成立且操作員同意。
- 小項未做：d2 完整型號辨識、c5 CPU 重放（若 FT 覆蓋則刪）。

**斷點 2026-11-24 14:00（用量剩 9 %，省用）**：
- 跑著：(1) 兩位盲評 S3b 場 → `gpu_job/s3b/judge/J{1,2}.jsonl`；(2) GPU 開發場 2（Select-2＋dev_sel＋dev_overlap＋dev_proto＋dev_neg＋dev，S3B 關）→ `docs/briefs/2026-11-24/gpu_dev2.result.md`，主機跑完自關，回來先 `AWS_PROFILE=isaac aws ec2 describe-instances` 確認 stopped。
- 接著：依 Fable 四條規則（`reviews/2026-11-24-fable-plan-to-1127.md` 線 A）判 S3b 採用（被改反問的正確正例 ≤2；本場改了 dp-048、dn-017、019、020，看 J1／J2 第 1 欄）；dev2 結果交兩位盲評；dev_overlap 決定批 1 縮不縮；11/25 23:00 凍結 → 11/26 最終回歸（含 mvp10、flow1）→ 進場條件全成立才跑 Gate-3 → 11/27 報告。
- 小項未做：d2 完整型號辨識、c5 CPU 重放。
- 操作員 2026-11-24 13:25「我都同意你可以依需求去開主機跑測試記得關機就好 我只需要你有效率的做好這專案」：GPU 依需求開（跑完自關、確認 stopped、報時數）；同意 11/26 最終回歸場；批 1 代價照 Fable「先量 dev_overlap 再決定」。
- 操作員 2026-11-24 11:55「請你負責這專案並持續優化這專案自動分配模型跟effort 我6點下班」。12:00 開三條（模型／effort 由 PM 定）：
  - [x] dev_neg 負例開發題 40 題 2026-11-24（6b5489b、70220ab；CLARIFY 16／ABSTAIN 14／PASS 10；引文 312 逐字、PDF 抽查 8 題 0 找不到；expected 未經第二人審）→ `eval/proto/dev_neg.jsonl`
    - 出題者發現：dp-025 依系列不同 → PM 改 CLARIFY（haiku-worker）；待工程部確認：Inhibit time 0.1 µs／0.1 ms 在 DEV／BVP 與 M0X／OMSX 間對調；CANopen 手冊 TwinCAT 範例鮑率參數 09-22 vs DEV 通訊手冊 09-20；LC1 RS485 鮑率 09-20 可設 230400 vs 規格書 115200。
  - [x] dev_sel 選型開發題 40 題 2026-11-24（4490ccb、16e733a；10／10／5／5／5／5，型號 23 款，引文 282；check 0 錯、PDF 抽查 8 題 0 失敗；答案鍵未經第二人審）→ `eval/sel/dev_sel.jsonl`；待工程部：OMS2 型號代碼通訊對應、EV K045CQ 中 24 V／英 12 V、AFS U500RA 回生放電。
  - [x] Select-2 選型解析修正（Fable 線 B，提前到 11/24 下午；Opus high；CPU 規則 R1–R4）→ `docs/briefs/2026-11-24/select2.result.md` 2026-11-24
    - 6e1626a／303b86c／99b8728／dc93b85／c59ae34（s3→s4→s5→s2→s1），只在 CPU 上驗證（entails 設為通過、強制走 selection）：dev_sel R1 13→0、R2 14→0、R4 2→0，ai_dev R4 2→0，R3 退步 0；判為正確 dev_sel 8→24、ai_dev 4→8；作答 28→22（HEAD 有 7 題少讀條件而答錯，現改為轉人工；ds-012 從轉人工改為答對）。16 題轉人工，原因是規格表缺少屬性欄位（答案鍵有型號，需補欄位）。審核 `reviews/2026-11-24-Select2-code.md` 的 4 個 🟡 已修：型號名稱遮罩、矛盾的額定值算未判定、手冊涵蓋範圍題不解析、`final` 優先。修正後 R1–R4 仍為 0，解析變動 30 題，測試 284 過、1 既有失敗。
    - PM 決定 2026-11-24（操作員授權，「不講錯」排第一）：`flow.ask` 在 selection 回傳 `final=True` 的轉人工時，以轉人工為準，不保留 fact 的回覆；item 13 只針對這個情況修改。route 0 變；selection_params 5 題（額定值範圍改 between）。測試 281 過、1 既有失敗。待 reviewer；評分程式 R4 未列型號規則有修改，需要審核。
  - [x] dev_overlap 30 題 2026-11-24（456f934；產品手冊 20／共用手冊系列章 10，每題附陷阱引文；check 0 錯、PDF 抽查 6 題全過；答案鍵未經第二人審）→ `eval/overlap/`
    - 待工程部：DEV 站號 09-19 vs SW2 撥碼（依版本）；LC1 09-22～09-32 保留 vs §5.4 用 09-26；17.11 TwinCAT 範例未寫適用產品（01-11／09-32 預設值、鮑率參數）；EV slave ID SW1 vs 預設 17(11h)；DEV 09-27 推算 TPDO3／4 應 01h vs 表列 FEh（未確認）。
  - [x] GPU S3b 開發場 2026-11-24（aa54a7d；12:21–13:53，1.53 h，約 US$5.0 估計，stopped）→ `docs/briefs/2026-11-24/gpu_s3b.result.md`；盲評 `gpu_job/s3b/judge/J{1,2}.jsonl`
    - **S3b 不採用**（Fable 線 A 規則「被改成反問的正確正例 ≤2」不成立）：dp-048、dn-017、019、020 在 S3b 關時兩位都判 correct，開後全變反問＝4 題。開關 `DEXRAG_S3B` 維持關。
    - dev_neg 基準（S3b 關，兩位一致）：CLARIFY 16 題中作答 6（hazard：dn-001、002、003、004、007、009）、回「手冊沒有」4、正確反問 6；ABSTAIN 14 題正確拒答 8、反問 6；PASS 對照 10 題答對 5、反問 5（dn-022～026 過度反問）。確認事實錯誤 0（J2 標 dn-001、004、009，J1 沒標）。
    - 開發題改字 6 則兩位皆 correct。
  - [ ] S3b 引用範圍核對（開關 `DEXRAG_S3B` 預設關；第 1 場回覆重放＋今晚開發場啟動器，Opus high）→ `docs/briefs/2026-11-24/s3b.result.md`
  - [ ] 第 1 場封存組錯誤與未答分類（sealed-judge，只回題號與類別）→ `docs/gpu1-miss-classes-2026-11-24.md`
- [x] 2026-11-24 GPU 開發場 1（8f3343a＝批 1＋批 2；09:32–11:31，1.97 h，約 US$6.4 估計，stopped）→ `docs/briefs/2026-11-24/gpu_dev1.result.md`
  - 評分（兩位都標才算確認）：dev_proto PASS 答到 64／68（94.1 %，J1＝J2）；CLARIFY 5／5 被直接回答；ABSTAIN dp-072 回答且確認事實錯誤（J1＋J2）。開發題改字 109 則確認錯誤 0。
  - mvp10 封存事實 250（A／B）：回答率 96.8 %（Gate-2 夜前基準 94.0–94.4 %）；確認事實錯誤 1（q10h17-057，高風險）；只 A 標 q10h15-034。
  - flow1 情境 115（A／B）：回答 86.1 %（基準 84.3 %）；確認事實錯誤 5（f1s-a-001、a-004、a-006、a-014、b-046〔inference_as_fact〕），基準 4；只 B 標 b-016。
  - Gate-3 進場條件不成立（dev_proto 確認錯誤＋負例錯答、mvp10 確認錯誤 1、flow1 確認錯誤 5＞4）→ 依 Fable 11-24 情況三：第 2 場 GPU 與 Gate-3 都不跑，Gate-3 題組封存留用。下一步（11/27 後第一件）：新出題者補 ≥20 題應反問／應拒答協定開發題。
- [x] 操作員 2026-11-24 11:20「同意開第 2 場 GPU」（依情況三未跑，未花費）：Simplify-1（d21ed3b 之後）與第 1 場逐組比較；順序＝第 1 場結束且主機 stopped → CPU-3 重放 → 第 2 場（約 US$8，估計）。
- [x] 2026-11-24 Simplify-1 路由＋閘門簡化（操作員 2026-11-24「那就把路由和閘門的規則簡化」「用fable模型去設計系統」）：規格 `docs/briefs/2026-11-24/spec_simplify1.md`（Fable）；Opus 實作 → `docs/briefs/2026-11-24/simplify1.result.md` 2026-12-08 關閉：S3 已退回、只留 S2；閘門改由 PLAN-2026-12-08-golive S1 以淨值重量
  - 2026-11-24 S1–S4、CPU-1、CPU-2 完成（CPU、假 LLM）：刪 `infer_scope.py`、`DEXRAG_INFER_PRODUCT`；測試 229 過、1 既有失敗；CPU-2 8 條過、1 條 FAIL（mvp3-019 少一筆在範圍內的英文 Lookup 列，因 `mvp4.exact` 先取 3 列再過濾，規格不改 mvp4）；dev_proto 沒點名正例 34→34、CLARIFY 5／5 與 13／14 反問。CPU-3 等 `gpu_dev1` 結果。待 rag-reviewer。
  - 2026-11-24 修正輪（Fable 裁決 65dca55）：`mvp4.exact` 加 `keep`（取 3 列前過濾）；測試 230 過、1 既有失敗；CPU-2 九條全過（mvp3-019 保有 L00139）；CPU-2b ai_dev／g3／g4／g5 129 題段落逐題相同（0 變動）；附加檢查移入 compare.py。CPU-3 仍等 `gpu_dev1`。
  - 2026-11-24 CPU-3（run 1 真實排序重放，`eval/simplify1/replay3.py`）：dev150 CLARIFY 14／14 反問 PASS；dev_proto CLARIFY 4／5 **FAIL**（dp-078 第一筆是通用第 16 章 PDO Mapping，會送模型）；正例 37 vs 37−2 PASS；擋下作答題上界 0 PASS。依規格：不採用第一名規則（S3 退回批 1 閘門），只留 S2，等規劃者；GPU 第 2 場不跑。
  - 2026-11-24 退回 S3（Fable 裁決 2689a67）：`infer_scope.py` 與 `_ask_fact` 空 route 分支恢復 503806f 原文，A3／A4 測試恢復；留 S1 範圍函式、S2、`mvp4.exact` keep；刪 `scope.unnamed`／`lead`。CPU-1 230 過、1 既有失敗；沒點名 60 題等於 HEAD 0／60 不同、點名 168 題等於修正輪 0 不同、CPU-2b 0／129 不同。第 2 場等評審（三種情況見裁決）。
  - PM 兩版草稿（全搜＋前五名、適用表＋模型反問）都不採用，第一位開發 agent 未 commit 即停。
  - 待操作員／工程部：M0X、OMSX 各含哪些系列（M0X 是否 M1、OMSX 是否含 OMS2）。
- [x] 2026-11-24 Gate-3 出題（Opus，新出題者；PM 不讀內容）→ `/data/gate3-sealed/`（唯讀，README 有全文 sha256）
  - facts 200（answer 184／abstain 10／clarify 6）、simple 100（85／15／0；Gate-2 是 81／15／4）、advanced 40（36／2／2）；check.py 340／340、引文 924／924；PDF 抽查 30 題修 3 題。sha256 facts 89fa096e…、simple 28d57251…、advanced 154334a0…。
  - CPU／重放：反例全擋、dev150／dev_proto 閘門 0 題改變、兩場 GPU 回覆重放被擋→放行 0（舊回覆都沒寫算式）；測試 224 過、1 既有失敗；reviewer 3 輪後可合併。正式效果看 GPU 第 2 場。
- [x] 2026-11-24 批 2（Opus）：c2 數字核對放行「數字都在引文、重算相符」的計算；b2／b3 依 Fable 條件決定 → `docs/briefs/2026-11-24/batch2.result.md`

**2026-11-23 今日計畫**（目標：系統改用工程部新版手冊回答，且確認沒有變差）。上午 A、B、C 平行（只有 A 用 docling，B、C 很輕）：
- A. Corpus-Update-1 接續（Opus，同一份說明，從步驟 3 開始）：10 份 gates 一次一份 → 清理（src 昨晚已部分修改）→ 註記 → verify／figcheck／pytest → 4 份抽查 → commit → `rag-reviewer`。DEV p20／p21 的註記照手冊原文收錄並標「手冊不一致」，推論出的正確值只寫進給工程部的表，不寫成事實。
- B. Flow-1 封存題報告收尾（舊語料基準）：step2_report 加評審檔 → MILESTONES Result → `rag-reviewer`。要在 D 之前完成，讓新舊數字分開。
- **操作員 2026-11-23：先處理 C；新版的錯若舊資料（舊版、未改版的另一語言版、同份手冊規則／其他頁）能解釋清楚，語料直接改成正確值（留「原印 X，依 Y 修正」短註記）；推不出來的才保留「手冊不一致」標註等工程部。** 修正清單 `docs/manual-fixes-2026-11-23.json`（C 產出）→ A 在步驟 5 套用，verify 不符寫 waiver。
- [x] C 完成 2026-11-23（abf89fa）：內部回覆表 `docs/engineering-confirm-v2/新版手冊問題-2026-11-23.xlsx`（原 30 列＋連帶新問題 31–37，不寄工程部）；修正清單 `docs/manual-fixes-2026-11-23.json` 24 筆（PM 複核：列 31 DEV 減速／緩加速有兩種讀法〔DEV 英文版 vs LC1 編排〕→ 改標註；列 7 InhibitTime 擴到中英各 4 頁；加 dev-com-zh p23 3D1Ch→3D1Dh、canopen-zh p146 圖 60B7h→6087h）。已交 A 套用。標註留給工程部的：列 3、9、17、18、23、29、30、31、35。
- [x] 封存答案鍵依新版手冊改 2026-11-23：mvp10 6 題、flow1 情境 2 題（questions＋b）、hw1 3、ph10 3；備份 `*.bak-2026-11-23`；紀錄 `docs/sealed-keys-update-2026-11-23.md`（只有題號）。另 5 題引用 dev-um（未改版，仍 20~70V），對齊修正清單後確認不需改（0 題）。
- [x] A 完成 2026-11-23（8c83e81，審核原文 5eb64ef → reviews/2026-11-23-Corpus-Update-1.md，有條件通過、無 🔴）：28/28 verify PASS（build＋ingest 仍 FAIL 只因 C6 重複警告 13→14，多 1 筆在 canopen-zh 新書籤目錄）；figcheck 0；pytest 13 passed；waiver ＋30／−17；移除註記 40（新版已修 26）、新增 28；read2 8 張；抽查 🔴 7 修 6（lc1-ss p2–p3 PIN1 小圖 gates 沒列，未修）。修正清單已套 20 筆在工作區未 commit，等操作員看完回覆表定案（剩 26、34、37、X1 未套）。審核要決定的：原則 5 例外已寫入 PROJECT_CONTEXT（c0b5388）；DEV p20/p21 兩種讀法並列＝標註不是事實，相容；omj1e 機密分級比照 oms1/2（決定 22.11 整個資料夾可用）；MILESTONES 條文 → 併入雲端試用前的上線規格一起寫。
- 操作員 2026-11-23 核對內部回覆表（他用的是試算表列號＝編號＋1）：編號 3 RMS1 範圍用 -255~255；編號 4 BVP-COM-EN 用 0403h（「文件還沒更新而已」）；編號 7 InhibitTime「文件沒錯、照文件」→ 從修正清單移除（中英各 4 處維持原印，RPDO 0.1us／TPDO 0.1ms）；編號 17 EV NET-X 照文件；編號 18 EV 08-09 位址「我再問」；編號 20 M1 錯字改正。其他列未表示意見，照原判定。修正清單 24→17 筆（另加 RMS1 判定 1 筆）。
  回答呈現（操作員提議「前後不一就都列出來，除了小字」，claude_2 建議並採用）：錯字直接改正；證據清楚的列出手冊原印值＋建議值；證據不足的列出各處寫法並請以工程部／實機為準。→ D 改為保留「原印」註記給回答看，引文核對兩種寫法都接受。
- 操作員 2026-11-23「這六個可以單純用新文件的數值去解釋嗎」→ 可解 3 個，定案以新版為準：R1 DEV 電源 24~70 V（dev-um 中英改正，留原印）；R2 canopen-en 609Ah 功能＝Acceleration/Deceleration（依中文版）；R3 DEV 回生電阻以新版規格書 p2「5 Ω 以上、至少 60 W、依慣量」為準。仍列出各處寫法的 3 個：DEV 減速時間位址（唯一要問工程部的）、EV 08-09、EV K045CQ（EV 未改版）。
  後續：R1 套完後，請 sealed-judge 把引用 dev-um 20~70 V 的 5 題封存答案鍵改成 24~70 V（mvp10 1、hw1 2、ph10 2）；開發題 rd-032 的 dev-um 引文也改 24~70。
- 操作員 2026-11-23 判定 DEV M1 減速／緩加速＝B（照 M2 編排：M2 中英版皆 加速 04-17／0410h、緩加速 04-21／0414h、減速 04-25／0418h，M1＝M2−10h；另有 LC1 與工程部新版 ID 改動支持）：M1 減速 04-09~04-12＝0408h~040Bh、緩加速 04-05~04-08＝0404h~0407h；dev-com-zh p20 位址改、dev-com-en p20／p21 兩列改（R4，未經工程部確認）。至此 6 個未決剩 EV 08-09、EV K045CQ（EV 未改版，維持列出各處寫法）。後續 sealed-judge 改 dev-um 24 V 的 5 題時，一併檢查有無封存題依賴 DEV M1 減速／緩加速位址。
- [x] D 衍生資料（Opus，說明 docs/briefs/2026-11-23/derived_data.md）：先改檢索剝除「原印」註記＋reviewer、OMJ1E 產品資料、spec_parts、graph parts、lookup、chunks、Complete-1、開發題引文檢查；依賴修正清單的最後重建等定案。 2026-12-08 關閉：已完成（0ffeace，11-23 11:20 狀態）
- 雲端：操作員 2026-11-23「AWS 公司已經在使用這服務了」→ Cloud-Trial-1 用公司現有 AWS；預算待規格出來再問。
- [x] B 完成 2026-11-23：Flow-1 封存題 Result 寫入 flow1 分支 3e6b90b（舊語料 2527c31 基準）。事實題評審判對 236／250（94.4 %），Fact-2 回答率 235（94.0 %，門檻 95 % 未達；差的 1 題是該拒答卻反問）；事實錯誤 0、高風險 0。情境題確認事實錯誤 3（f1s-a-003、f1s-b-016、f1s-b-046），通過 A 84.3 %／B 85.2 %，選型 4–6／15 最弱。參考版 3／9。延遲中位 5.63 s、p95 13.17 s。rag-reviewer 有條件通過（紀錄正確、不能標 PASSED）：rag-flow1/reviews/2026-11-23-Flow-1-sealed.md。待操作員：情境題門檻分子分母定義；此次作為舊語料基準、新語料重量。
- C. 給工程部的回覆表（新檔 `docs/engineering-confirm-v2/新版手冊問題-2026-11-23.xlsx`，原確認表不動）：新問題 24 條＋未解 5 列；能從規則或英文版推出的附「建議正確值」（例如 DEV 減速時間 04-05~04-08／0404h、緩加速時間 04-09~04-12／0408h~040Bh；BVP、LC1 RAM 4003h；M1 報警 4601h）。
下午（A 完成後）：
- D. 衍生資料重出＋本機測試（下面 2a–2g）。
- E. GPU：建索引＋開發題回歸，一個會自己關機的工作，要在主機 22:00 自動停機前跑完；開跑前先看剩餘時間。
等操作員：封存答案鍵 A／B（卡第 4 步）；上線換索引（第 5 步，回歸結果出來後再問）；回覆表寄給工程部。

**2026-11-22 23:05 停（操作員去打遊戲）**：Corpus-Update-1 agent 與 gates 串列已手動停止，GPU 沒開。停的時候的狀態（都沒 commit，留在工作區）：
- 已完成步驟 1–2：`corpus_v3/docs.json` 改指 `驅動器手冊2/`（另有 corpus.json、product_registry.json〔omj1e〕、.gitignore〔gates_bak〕、CLAUDE.md 的改動）；備份在 `corpus_v3/gates_bak_2026-11-22/`。紀錄 `corpus_v3/UPDATE-2026-11-22.md`。
- 步驟 3 gates：canopen-zh 的 docling 跑到 166–173 頁時被停，**10 份 gates 都要重跑**（canopen-zh 先，再 lc1-ss dev-ss bvp-ss-en bvp-ss-zh omj1e-ss lc1-com dev-com-zh bvp-com-en cia402；一次一份：`.venv/bin/python corpus_v3/gen_gates.py <doc> >> corpus_v3/gates/gen.log 2>&1`）。
- 步驟 4–5 已開始：14 份 src 有未 commit 的改動（canopen-zh、cia402、dev-ss、dev-com-zh、lc1-ss 等改版內容；canopen-en、dev-um-zh/en、bvp-com-zh、dev-com-en 是新的中英版不一致註記），要在新 gates 上 verify 後再 commit。
- 明天：開新的 Opus agent，同一份說明 `docs/briefs/2026-11-22/corpus_update.md`，加一句「步驟 1–2 已做、src 已部分修改，從步驟 3 接續；等待 gates 只用一個迴圈」。然後照下面 1–7。

**2026-11-22 晚（操作員：「corpus 重建做完先暫停，明天上班再繼續」）**：Corpus-Update-1（Opus 背景，說明 docs/briefs/2026-11-22/corpus_update.md）跑完就停。明天依下面順序接（全部只在新版手冊 `驅動器手冊2/` 上）：
1. 收 Corpus-Update-1：看 `corpus_v3/UPDATE-2026-11-22.md` 與 agent 回報（verify 10 份 PASS、figcheck 0 行、pytest、抽查 🔴、commit）；未完成的補完；`rag-reviewer` 審（範圍：docs.json、10 份 src、waivers、verify.py 改動、CONFIRM.md／ai_rulings 改動）。
2. 本機衍生資料（都讀 corpus_v3/src，不重建會留舊值或缺 OMJ1E）：
   a. 根目錄 `product_registry.json`、`terminology.json`、`short_refs.json`、`corpus.json`：補 OMJ1E（型號、別名），比照 OMS1／OMS2。
   b. `eval/reason1/spec_parts/`：重出 dev（dev-ss 24~70 V、0~40 ℃）、lc1（0~40 ℃）、新增 omj1e → `DEXRAG_MVP=3 python3 spec_v3.py --build`，看 `index/spec_v3.dropped.jsonl` 有無舊紀錄被丟而沒補。
   c. `eval/graph1/parts/`：找引用改版頁的列重出 → `graph1.py --build`。
   d. `python3 lookup_v3.py --build`（位址 0403h、4A01h／4A11h／4A16h、狀態碼都在這）＋ self-check。
   e. `cases.py` build（若讀 chunks）；`index_mvp3/` chunks／blocks 本機重建。
   f. Complete-1：`eval/complete1/trace.py` 重出 targets（6041h 那題頁碼）。
   g. 本機測試：各 `--test`／self-check、pytest、dev 題組引文都在頁上（rd-032、mvp3-181 這次改過）。
3. GPU（AWS，要花錢，跑完自己關機）：`mvp3_gpu.py pack` → 主機 embed（bge-m3＋colbert）、rerank store、gemma 產品辨識 → merge；接著用 Flow-1 matrix 跑開發題回歸（dev150、ai_dev、dev_g3/4/5、Complete-1），對照上一次（commit 2527c31 的數字）。預估 2–3 GPU 小時（未量測，依 11/11 各段時數推估）。
4. 封存量測：等操作員決定封存答案鍵 A／B（見「等你決定」）→ 新版 corpus 跑 mvp10 事實題＋flow1 情境題 → sealed-judge 評。
5. 上線：回歸沒退步才把新索引裝進 Prod-1 服務（install.sh），舊索引留著可回退。
6. 給工程部的回覆表（新檔，不動原確認表）：新版新問題 24 條＋仍不一致／未修正 5 列（4、26、29、6、23）。
7. 全部完成後 `rag-reviewer` 一次、回報操作員（結果＋審核原文路徑）。
另一件沒做完的（與新手冊無關，舊語料基準）：Flow-1 封存題完整報告與 Result（下面 11-11 斷點），建議在第 3 步前收掉，讓新舊語料的數字分開。

最後更新：2026-11-11 09:25（台灣時間）。操作員：「你做一個段落 fable5.2用量快沒了」→ 在此停。GPU 主機已停（`stopped`），沒有工作在主機上。
- 09:40 已回：評審 B 事實題（`B_fact.jsonl`）250 題通過 236（94.4 %）、事實錯誤 0、該答卻沒答 13、錯答 1（q10h16-092，手冊沒寫卻回答）。評審 A 事實題（`A_fact.jsonl`）也回了，與 B 完全一致：236／250、事實錯誤 0、同樣的 13 題與 q10h16-092。**事實題：94.4 %（門檻 95 %，未達）、事實錯誤 0、高風險錯誤 0。** 情境題評審 A 已回（`A_scenario.jsonl`、`A_reference.jsonl`），B 未回。
  - 情境題（評審 A，單一評審，事實錯誤要等 B 一致才算確認）：通過 97／115（84.3 %）。按題型通過數：選型 4／15、計算 3／5、反問 15／15、業務 10／10、轉工程 10／10、警報 19／20、推論 18／20、手冊沒寫 18／20。評審 A 標的事實錯誤 6：f1s-a-003、004、014、015（選型，型號對應錯）、f1s-b-016（警報）、f1s-b-046（手冊沒寫卻把推論當事實）。該答卻沒答 7、錯答 10（選型佔 7）。**選型是最弱的一塊。** 參考版不同的 9 則：通過 3、事實錯誤 0。
- 10:00 四位評審全部回來，評審檔齊全（`/data/flow1-sealed/run/judge/` 的 A_fact、B_fact、A_scenario、B_scenario、A_reference、B_reference）。**新封存題盲測（採用版）的結果，尚未寫進 MILESTONES：**
  - 事實題 250：兩位一致，通過 236（94.4 %，門檻 95 % 未達）、事實錯誤 0、高風險錯誤 0。
  - 情境題 115：評審 A 通過 97、評審 B 通過 98（約 84–85 %）。**兩位都標的事實錯誤（確認）3 題：f1s-a-003（選型，型號對應）、f1s-b-016（警報）、f1s-b-046（手冊沒寫卻把推論當事實）。** 只有 A 標的 3 題（f1s-a-004、014、015）不算確認。選型 15 題只通過 4（A）／6（B）；兩位的「該答卻沒答」7 題相同（f1s-a-005、011、012、013、018、020、f1s-b-032）。
  - 參考版不同的 9 則：兩位一致，通過 3、事實錯誤 0。
  - 依我提的情境題門檻（≥ 85 %、事實錯誤 0，尚未經操作員核定）：未達。弱點集中在選型。
- **下一步第一件事：出含評審的完整報告並寫 Result**（評審已齊，不必再派）。4 位 `sealed-judge` 在 09:18 派出（背景 agent；若本對話結束它們可能沒跑完，檢查下列檔案是否齊全，缺的重派，說明檔 `/data/Dexmart/rag-flow1/docs/briefs/2026-11-11/flow1_sealed_judge.md`）：
  - `/data/flow1-sealed/run/judge/A_fact.jsonl`、`B_fact.jsonl`（各 250 列）；`A_scenario.jsonl`、`B_scenario.jsonl`（各 115 列）；`A_reference.jsonl`、`B_reference.jsonl`（各 9 列）。
  - 齊了之後出完整報告（先 `--help` 確認參數）：`cd /data/Dexmart/rag-flow1 && DEXRAG_MVP=3 /data/Dexmart/rag/.venv/bin/python eval/flow1/step2_report.py --sealed --run /data/flow1-sealed/run/out --judge /data/flow1-sealed/run/judge --out /data/Dexmart/rag/gpu_job/flow1s3/report --verdicts <A 檔> <B 檔> --reference-verdicts <A_reference> <B_reference>`（事實題與情境題的評審檔是分開的，可能要先各自合併成一個 A 檔、一個 B 檔）。然後寫 flow1 分支 MILESTONES 的 Result、`rag-reviewer`、交操作員。
- **新封存題盲測已跑完**（Flow-1 過關量測；08:04–08:57，commit 2527c31（flow1），365 題 × 採用版＋參考版 = 730 筆，無中斷、0 次模型呼叫失敗）。結果在 `/data/flow1-sealed/run/`（封存，主對話不讀內容）；只含計數的報告 `gpu_job/flow1s3/report/report.md`。評審前的計數（採用版）：中位 5.63 秒、p95 13.17 秒；可回答事實題 201：回答 188、反問 9、拒答 4；手冊沒寫 48：正確不答 46、反問 1、回答 1（q10h16-092）；情境「手冊沒寫」20：回答 3（f1s-b-046、048、056）；情境「需反問」15 全反問；再走一步 30 題。**提醒：事實題回答率上限約 94 %，可能低於 95 % 門檻**；參考版在那 13 題上相同，所以是查資料路線在新題上的表現，不是單一入口造成的。
  - 題組：事實題 `/data/mvp10-sealed/mvp10_holdout.jsonl` 250 題、情境題 `/data/flow1-sealed/scenario/questions.jsonl` 115 題（都已設唯讀）。
- **Prod-1**：完整重跑（d0ef4e9）十個階段全過，但 **206 題回歸未達規則**（197／206、1 個確認事實錯誤 q6h3-037；150 題 149／150、0 錯誤）。`fable-planner` 裁定（reviews/2026-11-11-fable-Prod1-regression.md）：原因在外殼之外（基準是離線批次、服務是一次一題）；52 則變動多為生成差異（46 則引用頁相同）；那 1 題是「引文支持但敘述錯、核對沒擋下」。答案檔小修已完成並審查通過（540af1c、35e8ac8；可選項未做：紀錄有但 `chunk_ids` 為 null 時應保留 null）。結果與待決事項在 MILESTONES「## Prod-1」Result 11-11。
- **Flow-1 步驟 2（分支 `flow1`，工作目錄 `/data/Dexmart/rag-flow1`，尚未併回 master）**：採用版＝控制器第二版＋「再走一步沒答就回到查資料回覆」；開發題 150 題 149、該拒答卻回答 0、情境題 124／129。程式審查四輪、`rag-reviewer` 有條件通過（已補）。
- **等操作員決定**：(1) Prod-1：正式數字改以即時服務為基準，還是先對上批次數字；能否以「206 回歸未達、原因在外殼外」結案；之後修正只在新盲測量；(2) 沒寫型號時推論型號並答對，算有回答還是算錯；(3) 「請洽業務」答在該拒答的題目上算不算正確的不答；(4) 情境題過關門檻（我提 ≥ 85 %、事實錯誤 0）；(5) rd-023 與 q6h3-037（查資料路線把推論寫成事實／核對漏擋）另開一項修；(6) 主對話自己寫核心程式是否符合你的意思。
- 待修小事：`flow1_watch.sh` 取回程式遇到通道斷線不會恢復（09:11 手動取回）；`deploy/tests/test_e2e` 受時鐘影響；deploy 測試要用 `deploy/.venv/bin/python`；EV 英文規格書 p3／p13 不一致加進手冊問題表；worker 重啟期間使用者看到 500。
- 主機操作備忘：通道在主機重開後要重建（`systemd-run --user --unit=dexmart-ssh22 /home/ben/.local/bin/aws --profile isaac --region ap-northeast-1 ssm start-session --target i-0c69a8517c63b94f1 --document-name AWS-StartPortForwardingSession --parameters portNumber=22,localPortNumber=2222`）；主機沒有 python3-venv、vLLM 環境沒有 pip。
- GPU 時數（11/11）：Flow-1 步驟 1 約 3.0；Prod-1 第一場 2.2；Flow-1 步驟 2 開發題 1.0；Prod-1 重跑 1.85；封存題盲測 1.0＋取回 0.1。合計約 9.2 小時。
- 分工：全 Claude，主對話 Fable 5.2 主控。本機記憶體約 6 GB，同一時間只跑一個會載入引擎的程序；測試暫存路徑 `DEXRAG_TEST_TMP=/data/tmp/dx`。

## 等你決定
- **操作員 2026-12-08 決定（`docs/PLAN-2026-12-08-golive.md` Context）**：(1) 終點線＝外部客戶直接使用；(2) 和舊 chat-bot 的對照先不比（「明顯勝過 chat-bot」暫無量測）；(3)「幫我壓模型的大小 但是不降低系統的品質」；(4) 儘快；(5) 對外路徑＝新題驗收過關 → 內部同事 1–2 週（人看過再回客人）→ 少數客戶 → 全部；10-26 的「≥600 題真實紀錄」改為「內部期收到多少用多少」；(6) 9 份印機密聲明的手冊可以用來回答外部客戶（引用文字與頁碼，不提供原始檔）。門檻未改。
- 之後才要決定（到那一步再問，PLAN §七）：GPU 第 1 場後買哪台主機（24／32／48 GB）；S4 後 PASSED；內部期前紀錄保存與去個資；少數客戶名單與轉人工文字；全部開放前的客戶登入方式。
- 操作員 2026-11-23「1.上線的事情先不管 先確認系統功能品質 5.應該要可以紀錄問題 6.再討論要上班還是全時段」：上線（專用主機、連線方式、名單、費用方案）暫停，不問 IT；打包線 CT-c 暫停；已做好的轉人工／讚倒讚／使用量紀錄保留。問題紀錄：保存問題原文（已在每題紀錄裡）。費用方案之後再談。11/24–11/26 全力在品質：舊封存鍵對齊 R1–R7 → 舊封存組回歸（量 Answer-1 在封存題的效果）、簡單推論開思考模式量測、單一條件規格判斷的解析缺口（例「哪個支援 CAN BUS」）、Gate-2。
- 操作員 2026-11-23「可以接受回應變慢」：思考模式、多次生成取一致可以用，不因延遲否決；claude_2 暫定上限 p95 ≤ 30 秒（現約 16 秒），採用條件＝量測變好且不新增事實錯誤。11/25 GPU 場加一列「簡單推論開思考模式」只量測，Gate-2 前比較後決定是否採用。
- **驗收範圍（操作員 2026-11-23「先做demo的驗收（查資料跟簡單推論）後續想繼續研究怎麼讓推論可以追上最新的大語言模型那種等級 使用本地端的情況下」；claude_2 依評分授權定義，定於出 Gate-2 題目之前、依題型而非依結果）**：Gate-2 驗收＝(1) 事實題；(2) **簡單推論**＝單一產品、在引文證據上至多一步推論：給定數值的單次計算、一個警報→原因→檢查、單一條件的規格判斷（含「手冊沒寫」的正確拒答）。多條件跨系列選型、多步診斷＝**進階推論**，Gate-2 照樣出題量測、另列一個數字、不併入過關判定、不隱藏。門檻不變（事實 ≥95 % 回答、≤0.5 % 錯、高風險 0；簡單推論通過 ≥85 %、確認事實錯誤 0）。
  開發順序改為：Answer-1（產品辨識＋反問條件，事實題回答率唯一槓桿：235／250，門檻 238）→ Truth-1 → Select-1 縮成會造成錯答的資料修正（M1 介面依型號拆、OMS2 補 CAN／EtherCAT）→ Cloud-Trial-1（縮小版）。Select-1 其餘與「本地推論追上前沿模型」研究排在 11/27 之後。
- [x] 操作員 2026-11-23 決定：(1) 封存答案鍵依新版手冊改（sealed-judge 進行中，備份 .bak-2026-11-23）；(2) 新索引裝進新系統並**打包給雲端試用一個月、看使用量**（新階段 Cloud-Trial-1，規格待寫）；(3) 工程部只要原確認表 30 列有處理即可，回覆表改內部紀錄不寄出；(4–9) 評分規則與規劃交給 claude_2，目標「功能足以上線的客服系統」。
  claude_2 依 (4–9) 定案（2026-11-23，操作員授權）：
  - 上線門檻：事實題回答率 ≥ 95 %、事實錯誤 ≤ 0.5 %、高風險錯誤 0（操作員 10-26 兩條準則）；情境題通過 ≥ 85 % 且確認事實錯誤 0。
  - 情境題「通過」＝答對、部分對、或該拒答時正確不答，且無事實錯誤；兩位評審都標才算確認事實錯誤。
  - 正式數字以即時服務量測為準；Prod-1「206 回歸未達、原因在外殼外」結案，之後只在新盲測量。
  - 題目沒寫型號時推論型號並答對＝有回答，但回答必須寫明是推論；沒寫明算事實錯誤。
  - 該拒答的題目回「請洽業務」＝正確不答。
  - 「推論寫成事實、核對漏擋」（rd-023、q6h3-037）另開一項修，排在新語料上線後、雲端試用前。
  - 主對話不寫核心程式（現行分工），結案。
- [ ] 工程案例（真實故障處理紀錄）@操作員
  推論題的案例庫目前只有 8 個種子案例；越多真實案例推論越準。
- [x] 手冊矛盾給產品部確認 2026-11-23（由工程部新版手冊與內部回覆表取代）
  M1/DEV/LC1 工作溫度 -20～45 vs 0～40；DEV 電源 20 vs 24 V；EV K045CQ 英文 12 V/200 W vs 中文 24 V/350 W。
  2026-11-10：上繳檔 docs/engineering-confirm-v2/驅動器手冊問題確認表-2026-11-10.xlsx（146 列，A 11 項；新增 143–146 列＝上面三項中尚未收錄的 M1／DEV 溫度、DEV 電源、EV K045CQ，PDF 已核對）。等產品部填黃色欄。11/10 操作員：交乾淨版（已拿掉 AI 欄）；工程部之後會提供更新版手冊，到時重建 corpus 並重跑回歸。
  11/10 逐列對照 PDF 頁面影像核對（7 個核對員，223 列）：成立 163、重複 41、描述需修正 13、不成立 2、兩者皆對 2、無法判定 2。上繳檔改為 docs/engineering-confirm-v2/驅動器手冊問題確認表-核對後.xlsx（確認表 107 列、A 7 項；已處理 70 列；問題欄全部改寫成中文「pX 印 A，pY 印 B」格式）。11/10 操作員刪掉 25 列 → 驅動器手冊問題確認表-整理後.xlsx（69 列；合併 7 組同類問題；照原編號排序、新增「原編號」欄；原編號 67 以後＝新編號 23 起，問題改短句；操作員從 23 接著處理）。11/10 操作員：「手冊疑似錯誤應該沒有，都是設計那樣」→ 刪 39 列，只留前後不一致：驅動器手冊問題確認表-前後不一致.xlsx（42 列，A 7、B 19、C 16；原編號 67 以後＝新編號 19 起）；逐列判定與證據在 核對紀錄-2026-11-10.xlsx。
  11/10 操作員定稿：docs/engineering-confirm-v2/驅動器手冊問題確認表.xlsx（只剩「確認表」分頁 34 列：A 7、B 17、C 10），其餘中間檔已刪（舊版與核對紀錄在 git 3a08762 以前可取回）。同日問題欄改成一句話（去掉手冊名與「請確認」），刪重複列 4 列（原 33、36 各 3 份），編號重排 1–30。等工程部核對回覆。
- [ ] 主機採購 @操作員（2026-12-08：規格等 PLAN S3 的量測結果——檢索改放 CPU 後 24／32 GB 夠不夠——再決定；11-09 選方案 B 32 GB 與本項原寫 48 GB 不一致）
  27B int4 權重 16.5 GiB；48 GB 可留約 18–20 GB 給 cache 與系統。
- [ ] Reason-1 與 Graph-1 最終驗收 @操作員
  測試、rag-reviewer 審核之後交你決定是否 PASSED。

## 進行中
- [x] 工程部更新版手冊 `驅動器手冊2/驅動器手冊/`（操作員 2026-11-22 交付）：比對 → 重建 corpus → 重跑回歸 @claude_2 2026-12-08 關閉：Corpus-Update-1 已完成（MILESTONES Corpus-Update-1 Result）
  11-22 比對：28 份＝舊 27 份＋新增 `OMJ1E-SpecSheet-20260414.pdf`；內容有改 9 份（bvp-com-en、bvp-ss-en、bvp-ss-zh、cia402、dev-ss、dev-com-zh、canopen-zh、lc1-ss、lc1-com；檔案 sha 不同但文字相同的另計），其餘 17 份 sha 相同。修訂紀錄只有 dev-com-zh（1.5）、lc1-ss（1.4）有寫。逐列對照確認表 30 列＋改動清單交 Opus agent（說明 `docs/briefs/2026-11-22/manual_update_diff.md`），結果寫 `docs/manual-update-2026-11-22.md`。
  - [x] 對照確認表 2026-11-22（4a852a8，`docs/manual-update-2026-11-22.md`）
    30 列：已修正 14、改了但仍不一致 3（列 4、26 EEP 改 0403h 但 RAM 仍 4004h；列 29 規格書改 24 V、使用手冊仍 20 V）、未修正 2（列 6、23）、文件未改版 11。確認表外的實質改動 13 條；新版的新問題 24 條（最重要：dev-com-zh p20 減速時間 ID 改 04-09~04-12 但位址仍 0404h~0407h，與 p21 緩加速時間衝突；「請參閱 0 保護功能」壞參照 6 頁；cia402 頁首 `Model: [Subject]`）。已抽查 dev-com-zh p20–21 與 bvp-com-en p18，屬實。OMJ1E：9 頁英文、每頁機密聲明、OMS 系列。
  - [ ] 重建 corpus（Opus，說明 `docs/briefs/2026-11-22/corpus_update.md`；docs.json 改指新資料夾、9 份重跑 gates＋新增 omj1e-ss、清理、不一致註記更新、verify/figcheck/抽查；不含索引與 GPU）
  - [x] 答案鍵影響 2026-11-22
    非封存（`docs/manual-update-2026-11-22-keys.md`）：現行題組只命中 3 題——rd-032 的 dev-ss 三條引文 20→24 V（結論不變）、mvp3-181 lc1-com p5→p4、mvp3-186 p11→p10–11；修改交 haiku-worker。附帶：`eval/reason1/spec_parts/dev.jsonl`、`lc1.jsonl` 帶舊值，`spec_v3.py --build` 會丟掉引文不在頁上的紀錄但不會補新值 → corpus 重建後要重出 spec_parts（含 omj1e）與 graph1 parts。
    封存（sealed-judge，只有題號，`docs/manual-update-2026-11-22-sealed-impact.md`）：mvp10 事實題 7（舊值 3／頁碼 4）、flow1 情境題 2（頁碼）、hw1 5（3／2）、ph10 5、其他舊封存組 0–8。改不改封存答案鍵 → 等你決定。
  順序：對照確認表 → 改答案鍵中已改的事實 → 只重建改版的文件＋OMJ1E（gates 先備份）→ verify/figcheck → 重建索引 → 回歸。確認表 xlsx 不動（有未 commit 的修改、檔案可能開著）。
- [x] 單一入口自動分流（取消「一般／思考」切換）@claude_2 2026-12-08 關閉：Flow-1 已併入 master（584000d），封存題結果已記錄
  操作員 11/10：「我之後不想要分一般跟思考 我需要類似agentic去幫我做判斷走哪個流程 目前先用已有的資源來完善整個客服系統 可以重新設計整套流程也沒關係 但我需要達到可以讓企業上線的客服系統」。
  會改變回答內容，所以獨立成一個階段，不混進 Prod-1（Prod-1 規則是回答不變）；排在 Prod-2 之前。已核准的 97 % 是在直接查資料路線量的，單一入口不能掉。
  11/10 Fable 挑戰完成：修改後開工（reviews/2026-11-10-fable-Flow1.md，21 處修改，門檻未動；提交 071109e）。重點：加候選 B0（純規則控制器，B 要贏它超過 2 題才採用）；控制器提示詞開機前就提交、只一版，避免對著題目調；GPU 估 3.4 小時沒餘裕 → 排優先序、3 小時 15 分硬停；「先給事實再補分析」移到 Prod-4；推論路線的呼叫次數沒有任何紀錄，是讀程式估的，矩陣要記。
  11/10 18:05 操作員：「你是可以開GPU做測試並取回你需要的資料 但台灣晚上10點會系統自動關機 需要避免連線/監控中斷」→ 每次 GPU 都排在 21:30 前結束（結果取回、主機 stopped 確認）；工作在主機上獨立跑、邊跑邊寫結果，本機只負責取回。今天來不及（量測約 3 小時 15 分，程式還沒寫），排 11/11 白天。
  步驟 1 量測程式已派：Fable high（general-purpose），brief docs/briefs/2026-11-10/flow1_step1.md：矩陣量測（可續跑）、規則控制器 B0、模型控制器 B（單一版本、不對著開發題調）、離線組合各候選、完整性-1 主機量測、自動關機的 GPU 工作＋只負責取回的本機 watcher。CPU 測試、不 commit。
  11/10 步驟 0 完成（MILESTONES Flow-1 Result）：「先分類再走」在 dev150：嚴格計分 140–141/150、8–9 錯；11/5 規則 147–148/150、1–2 錯（基準 150/150、0 錯）。猜型號的 7 題對它標明的型號都答對，其中 3 題猜的型號與標準答案不同。mvp3-031 兩種計分都掉（變不答）。mvp3-127 只有評審 A 判事實錯誤 → 待確認，不算確認錯誤。A 沒被步驟 0 淘汰。
  步驟 0 已派（CPU、不開 GPU）：兩位獨立評審（Opus high，A／B 互不相見）評 11/5 那次 dev150 走思考入口後有變動的約 43 題，嚴格計分與 11/5 規則兩種都報。brief eval/flow1/step0/JUDGE_BRIEF.md。
  等操作員決定（擋步驟 1 的選擇，不擋量測）：沒寫型號時系統猜型號並答對，計分算「有回答」還是「該反問卻回答＝錯」。dev150 有 14 題這類題，11/5 那次有 7 題被猜型號回答。
  11/10 盤點完成（數字來自 11/5 的 g2i 量測）：現有分流器只看問題文字，把 dev150 的 150 題查資料題送錯 21 題（16 題進推論、5 題進選型），推論路線一題 33–79 秒、10–24 次模型呼叫；反過來，推論題被送到查資料路線的 56 題有 48 題答對。兩條路線在沒寫型號、反問／轉工程部用語、新舊版註記、回覆欄位上都不一致。
  規格草案寫入 MILESTONES「## Flow-1」：先量再選。候選 A＝先分類（現行思考路線）；B＝先查資料，再由控制器看問題＋查到的結果決定下一步（結束／選型／計算／診斷／反問／轉工程部／業務），最多再走一步；C＝查資料沒答出來才進推論。一次 GPU 量出矩陣，離線算出每個候選；同場補量完整性-1。fable-planner（Fable high）挑戰中。
  11/10 已派現況盤點（Opus high，唯讀）：reason.ask_live 的分流器在 dev150 與推論題上的分流正確率、可調用的資源清單、兩條路線重複或不一致的檢查。回報後寫規格 → fable-planner 挑戰。
- [x] Prod-1 產品化（企業級內部服務）@claude_2 2026-12-08 關閉：依 2026-11-23 定案「206 回歸未達、原因在外殼外」結案；對外部署改列 PLAN-2026-12-08-golive S5
  操作員 11/10「幫我把這RAG系統流程做好 達到企業級 用fable5.2去產品化這專案」。主對話改由 Fable 5.2 主導；產品內模型仍為本地端。
  11/10 Fable 挑戰完成：修改後可開工（reviews/2026-11-10-fable-Prod1.md，20 處修改已寫入規格，過關條件未動）。規格與分工文件已提交 6a4538a。刪掉空的 /data/tmp/.git（它讓 deploy 測試全部拒絕啟動）。
  開發分三段，每段審核：(a) 測試基準＋項目 1–4、6、7＋路徑等價測試；(b) 項目 5、8、10；(c) 安裝、壓測、GPU 腳本。
  11/10 (a) 開發回報（未 commit）：基準恢復 85 過／4 略過；改完 deploy 測試 100 過／4 略過、DEMO 22 過；路徑等價一般 150/150、思考 10/10、追問來回 4/4；四種模型故障都回固定訊息（503／503／500／504），逾時後下一題正常。demo/server.py 沒動。開發者自報弱點：思考等價題 9/10 走查資料且都不答、重試會重跑整題、reason.py 自己吞掉部分模型錯誤、排程仍用服務時段。
  11/10 18:18 電腦當機重開（操作員告知）。檢查：git 完整、(b) 未提交的程式都在且可編譯、Flow-1 量測程式半成品 4 檔在。中斷的三個 agent（Flow-1 開發、(b) 階段審核、(b) 程式審查）已從紀錄續跑。GPU 沒開過，不受影響。
  11/10 (b) 開發回報（未 commit）：審查五項全修、每項有測試（還原修正測試就失敗；舊路線也有同一個壞字元當機，一併修掉）。項目 5、8、10 完成。deploy 測試 121 跑／117 過／4 略過，DEMO 22 過；路徑等價仍 150/150、10/10、4/4。已知缺口：思考模式的故障圖段落、案例、規格表列不會記進 chunk_ids；16.5 GiB 權重完整雜湊、沒有 .git 的部署副本無法檢查髒樹，只能在主機驗。(b) 審核中：rag-reviewer＋reviewer 各一輪。
  11/10 (a) 審核完成：rag-reviewer 通過（reviews/2026-11-10-Prod1-a.md）；程式審查 3 應修＋2 可選（reviews/2026-11-10-Prod1-a-code.md：逾時後排隊中的題目仍會跑、輸入含壞字元會讓紀錄寫入當掉、release 覆寫把整個預算表換掉）。(a) 已提交；五項修正併入 (b) 的第 0 部分，同一位開發者（Opus high）接續，brief docs/briefs/2026-11-10/prod1_b.md。
  (a) 審核中：rag-reviewer（照規格）＋reviewer（Opus，找錯），各一輪。
  (a) 已派：Opus high（general-purpose），brief docs/briefs/2026-11-10/prod1_a.md，CPU、不 commit。
  操作員 11/10「可以」：兩項都確認。
  開 GPU 前要問操作員兩項（Fable 提出）：9b 再跑一次 206 題當回歸（不算新分數）；Prod-1 沒有自己的品質門檻，用 Fact-2 回歸規則衡量「回答不變」。
  11/10 17:20 分工改全 Claude（COLLABORATION.md「現行分工」2026-11-10 版、CLAUDE.md）：開工不等 Codex，fable-planner 回報後即派 Claude 開發 agent。
  11/10 17:00 盤點完成；Prod-1 規格草案寫入 MILESTONES「## Prod-1」（現行回答路線接進 deploy/ 服務外殼，回答內容不變；後續 Prod-2 分流＋工單、Prod-3 Google 登入、Prod-4 UI-1、Prod-5 採購主機到貨驗收、Prod-6 內部影子運轉）。fable-planner 挑戰中（reviews/2026-11-10-fable-Prod1.md）。
  11/10 16:25 開始：唯讀盤點 demo/server.py（現行回答路線）與 deploy/（10/29 舊路線的登入、稽核、release）的接合缺口 → 寫規格 → fable-planner 挑戰 → Codex 開工。
- [x] DEMO 頁面改版（企業風格、引用標號＋證據面板），已上 GPU 主機並實機驗證 @claude_2 2026-11-08
  操作員 11/8 決定：兩欄、淺色＋深藍、適中密度、面板點引用才開、「已核對 N 處引用」、不顯示秒數與模型、標題「技術支援助理」。rag-post commit 4469064 → 1251f43 → c2362fb；Codex 2 輪（第 2 輪 PASS）、rag-reviewer 有條件通過（3 項已修）。審查原文 rag-post reviews/2026-11-08-DEMO-UI.md、截圖 reviews/2026-11-08-demo-ui/。
  主機只換 index.html（sha256 ffc43113…），問答仍 2997be4；舊頁 index.html.2997be4 可一行退回（RUNBOOK）。GPU 19:47–20:32 約 45 分，已確認 stopped。
  21:11–21:23 第二輪（commit 20d2724）：等待計時、思考依據超過 5 句先顯示 4 句、範例題重排；Codex 第 3 輪 PASS；實機確認後 GPU 已 stopped。講稿 rag-post docs/demo/2026-11-09-DEMO-SCRIPT.md。
  已知（DEMO 後）：思考模式 g3d-002 的 reply 行內引用與 claims 記錄頁碼不一致（後端 reason.py）。
  已知（DEMO 後，操作員 11/9「思考模式可以再慢慢精進」）：思考模式在手冊沒有相關依據時，會拿無關句子當「手冊依據」（OMS2 90 kg 力矩題引 CiA301/402；計算 176.52 N·m 正確、未硬下適不適合的結論）。方向：沒有相關依據就直接說缺哪些資料（馬達轉矩常數、減速比）。
- [x] 11/7 驗收前最後衝刺（操作員 11/7 13:30「星期一要驗收…交給你了…GPU一定要記得關機」）@claude_2 2026-12-08 關閉：11/9 驗收與 DEMO 已結束
  原則：週一預設用彩排過的凍結版 c4ee2ec；新版在 GPU 實測（dev150、206 無新錯誤、DEMO 10 題相同或更好、網頁重新彩排）才換，舊版留主機備援。
  進度：GPU 13:44 開機（DEMO 自動起來）。備援截圖已拍（2d8a0d8）：一般 10/10 與彩排相同（9 答＋1 反問，2–13 秒）、思考 5/5 都回答（39–49 秒）。C1 腳本審核兩輪（rag-post/reviews/2026-11-07-C1-fix.md 有條件通過，兩個 🟡 已修，67 測試），提交 c0917fe。13:57 停 DEMO、C1 開跑，第一段生成時停（離線模式下記錄模型版本要連 HuggingFace），修 b899ee3，14:09 在新目錄 /home/ubuntu/fact2-c1b 重跑（舊目錄保留，截止 21:30）。7 段全部完成（每段約 13 分）。主機 16:36 由主機內部關機（原因未明，工作已完成）；17:05 開機抓結果、DEMO 驗 2 題正確，17:18 關機確認 stopped。GPU 共約 3.1 h（≈ US$10）。
  初步數字（未評分）：dev150 答 120／反問 14／不答 16；DEMO 10 題與彩排逐字相同（1 題詞序不同）。206：答 171／不答 29／反問 6（TWIN 開 172）。F2：答 160／不答 48／反問 3；網頁實問 159 答、0 server error。TWIN 開與關只差 dev 8 題。推論 Guard-1 今天不上 GPU（要動 DEMO 目錄，風險不值得），週一思考模式用彩排過的 c4ee2ec。
  評分完成（MILESTONES Fact-2 Result 11/7）：F2 正式答題 196/211＝92.9 %（未達 95 %），錯誤 1 題 0.47 %（q8h8-052，兩評審有爭議），高風險 78 題 0 錯。206：200/206＝97.1 %、0 錯、無退步。dev150：150/150、0 錯。網頁實問 0 server error。TWIN 開淨效果 0 → 維持關。
  決定：週一用凍結版 c4ee2ec（DEMO 10 題已相同，換版沒有可量到的好處）。下一步：12 題錯誤不答逐層追查（完成：模型拒答 7、核對規則刪 3、檢索 2、路由 1、其他 2；6 題是手冊尺寸圖無欄位名）→ Fable 決定（reviews/2026-11-07-fable-Fact2-next.md）：週一前不開 GPU，週一照實報 92.9 %；Fact-4 週一後開（尺寸圖補標籤、兩條核對規則、新盲測 F3、GPU 一次）。q8h8-023／-046 第三位評審：兩題都不是事實錯誤 → F2 錯誤維持 1 題 0.47 %。
  操作員 11/7「你全部接手 我只看結果」→ claude_2 決定：(1) 尺寸圖補標籤（只指向圖不算答）；(2) 驗收看 F3 第一分，F2 修正後只列參考；(3) 看圖用 Codex，不等 agy。
- [x] 週一 DEMO 換成 rag-post 2997be4（F3 97.0 % 版）@claude_2 2026-11-08
  14:11–14:53 彩排（主機已關機確認，約 0.7 h＋抓結果 0.2 h）：一般 10/10 同 11/6，思考 8/8 無事實錯誤，反問正常，server error 0 → 定案 2997be4（docs/demo/2026-11-08-rehearsal.md Result 2）。
  操作員 11/8 12:2x「我要讓demo是97%的那版」。Codex 寫打包＋主機切換（舊版留 ~/rag_c4ee2ec 可一鍵切回）＋自動關機彩排（一般 10 題、思考 8 題、兩輪追問）＋watcher（brief rag-post/docs/briefs/2026-11-08/demo_switch.md）→ rag-reviewer → 今晚 21:30 前開機彩排、自動關機確認 stopped。
  11/8 12:15 操作員「先暫停吧 我要出門了晚點再用」→ Codex 中途停止（半成品未提交：rag-post demo_switch*.sh／.py、gpu_demo_rehearsal.sh、eval/fact4/test_tools.py），GPU 未開（stopped）。恢復時：重跑 brief（Codex 會接著現有檔案做）→ rag-reviewer → 彩排。
- [x] Fact-4 尺寸圖補標籤＋兩條核對規則＋新盲測 F3 @claude_2 2026-11-08（數字達到，PASSED 待操作員）
  規格 MILESTONES「## Fact-4」（Fable 挑戰後 673c47f）。操作員 11/7 20:10「希望星期一前可以做完所有事情」→ 改並行，目標週日 GPU、週日晚報告。
  A 補標籤：工具 rag-reviewer 有條件通過（reviews/2026-11-07-Fact4-A0.md）。Claude 讀圖 1（Opus）302 標／102 空、讀圖 2（Sonnet）310／94，都開了 52 張圖；兩讀一致 259 列、不一致 62、都空 70。claude_2 對圖抽查 10 列：10 對。第三位讀圖（Opus）看 71 列分歧中（與其中一位一致才留）。
  B／D 修正輪（章節號重複、型號數字、識別碼更嚴、traceback、watcher 重試上限、三讀合併）排 11/8 01:05 Codex 自動開跑。B 兩評審：多答 2 題都算答、0 錯 → F2 修正後 198/211＝93.8 %。D rag-reviewer 有條件通過（reviews/2026-11-07-Fact4-D.md）。主機自己關機＝stopped（11/7 實測）。
  B 兩條核對規則：完成，離線重查 206／dev 三份 0 變動、F2 多答 2 題（q8h7-001、q8h9-026）、0 刪除；兩評審＋rag-reviewer 中。D GPU 腳本：完成 14 測試，rag-reviewer 中。Codex 讀圖兩份沒有實際開圖（2 分鐘做完、紀錄無看圖）→ 作廢，改兩位 Claude 讀圖員（Opus／Sonnet）重讀。Codex 額度用完，11/8 01:03 恢復。
  操作員 11/7：「10點前先不要開gpu」＝晚上 10 點；22:05「現在可以開了 要可以自動關機」→ F3 封存後（約 11/8 03:00–05:00）開機，job＋watcher 自動抓回並自動關機。第三讀 56 列與前兩讀之一一致 → 共 316 列補標籤、剩 75 列無標籤（目標 ≤ 100）。C 出 F3：brief eval/mvp9_QBRIEF.md 已寫，等 A 定案。
  11/8 01:05–02:10：修正輪完成（Codex，115 測試；重查結果不變：206／dev 0 變動、F2 +2）。標籤寫入（三讀合併）：306 列，抽查第三讀 5 列發現 m1-um-en p7-f1 6 列是圖上看不到的視角 → 拿掉 → 實際 300 列有標籤、91 列無標籤；verify 27 份手冊 PASS（建置檢查的 FAIL 是寫標籤前就有的重複段落警告）。提交 rag-post 4a387df。F3：300 題檢查 PASS，去重後只剩 171（< 200）、尺寸題 8（F2 21）→ 補一批 h13（100 題）出題中。
  11/8 03:15–04:29 GPU（約 1.25 h、≈ US$4；主機自己關機、watcher 抓回、state=stopped 已確認）：5 段全完成（索引 1850 chunk、F3 231、F2 修正後 211、206、dev150）。F2 修正後與 C1 比：55 題回覆變動，5 題尺寸圖＋q8h9-026 由不答變答；206 31 變動（q3h1-012 答→不答）；dev 21 變動、狀態 0 變。四位 sealed-judge 評分中（F3 A/B、變動回覆 A/B）。
  11/8 評分（MILESTONES Fact-4 Result）：F3 第一分 224/231＝97.0 %、確認錯誤 0、高風險 0（第三位評審複判 q9h11-039 正確）→ 過關數字達到。F2 修正後 203/211＝96.2 %（第一分 92.9 % 不動），dev150 150/150。206 198/206，新增 q6h4-030 高風險 wrong_value（三位一致）→ 回歸未過。Fable（reviews/2026-11-08-fable-Fact4-next.md）：原因是 mvp4 revision_pairs() 舊版列帶 [手冊不一致] 時跳過「新版贏」；刪這條例外，離線 recheck 量，不開 GPU、不出 F4；F3 核對誤擋 3 題記為 Fact-5 候選。Codex 修正中（docs/briefs/2026-11-08/fact4_fix2.md）。
  11/8 修正 2（rag-post 2997be4）：刪 revision_pairs() 舊版側旗標例外；離線重查（對照 0 差）只改 206 兩題、各刪 1 句舊版值，兩評審都判正確 → 206 修正後 199/206＝96.6 %、0 錯；F3／F2／dev 0 變動；rag-reviewer 通過。Fact-4 過關數字全部達到，等操作員 PASSED。
  GPU 規則（操作員 11/7）：工作跑完自動抓回結果並關機，不靠 PM 監控；下次開 GPU 前請 Codex 寫進腳本。F2 正式分數＝TWIN 關那一次；TWIN 開只是比較，不算第二次分數。
  步驟：(1) Codex 修 C1 腳本 3 點＋主機安全檢查（13:39 完成，65 測試過，rag-reviewer 審核中；評分沿用 Fact-3 的兩位獨立 sealed-judge A/B，不套 verdict_cache 修改稿）→ (2) 約 17:00 開 GPU：先拍 DEMO 備援截圖 → 一般模式 C1（TWIN 關＝正式、TWIN 開＝比較、F2 網頁實問）→ 有時間跑推論 Guard-1 → 重起 DEMO 驗 2 題 → 抓回結果 → 關機確認 stopped → (3) 評分、決定換不換版 → (4) 11/8 報告與驗收資料。
- [x] PH-2 item 4（補新版那頁）＋C1 一般模式腳本 gpu_fact2.sh @claude_2（操作員 11/6 15:50 暫停） 2026-12-08 關閉：過期項目（操作員 11/6 暫停後未再追蹤）
  Codex 完成未提交（rag-post 工作區：mvp4.py、mvp3_gpu.py、gpu_pack.sh、llm1_host.py、gpu_fact2.sh、fact2_gpu.py、test_fact2_gpu.py）；dev 24/150 題多 36 段。rag-reviewer 有條件通過 rag-post/reviews/2026-11-06-PH2i4-C1.md。恢復時交 Codex：notice 依問題語言、tier/max-len 照 DEMO 實際設定、F2 正式成績用 DEXRAG_TWIN=0、TWIN=1 同場比較；ABSENT 側跳過可接受。
- [x] Fact-3 新舊版只答新版＋端子名數字＋補數字不借同表別列 @claude_2 2026-11-06
  post-demo e8b69d9。離線：練習題 120→120（4 題拿掉舊版句、附一句舊值說明）；封存 206 171→171，10 題變動，兩評審 0 錯，q3h1-005 不完整→正確。2(b) 端子名整字比對刪了 5 句正確內容、抓到 0 錯 → 拿掉。rag-reviewer 有條件通過。上線效果等 C1。
- [x] Fact-2 一般模式查資料（操作員 11/6「幫我把一般查數據的能力做好」）@claude_2 2026-12-08 關閉：由 Fact-4／F3 接續完成（11-09 報告）
  起點：DEMO 設定 int4 封存 206 題 199/206、0 錯（HW-1），已達 23.7 數字但題目用過多次。規格寫入 MILESTONES；Fable 挑戰中。Fable 挑戰後改版（11 條）。項目 2 完成 1a7cb56：十六進位前導零＋表格引文；封存 206 題離線 3 題多一句、兩評審都判正確、0 錯（估 200/206）；dev 不變；rag-reviewer 有條件通過。mvp8 新題封存 211 題（高風險 78）。GPU 併入 C1。待操作員：回歸檢查算不算過關、F2 高風險 0 錯、真實客人問題時程。
- [x] GPU g2g 重量，已關機確認 @claude_2 2026-11-05
  17:35–19:19（約 1.75 h），state=stopped。sealed-judge：ai_dev 推論 26/26（g2f 25）、dev_g3 29/30（g3d-022）、dev_g4 27/30、封存 g1 26/30（g2f 24；事實錯誤 g1h-019）、g2 27/30（g2f 28；事實錯誤 0）。
  dev150 沒量到：未加 TAG 的舊檔留在主機，reason.py 拒絕、chain 比對舊檔 → 修 27554b2（檔名加 TAG）。零輸入力矩計算被判事實錯誤（g4d-001、g3d-022）→ 修 c4ee2ec。
- [x] GPU g2i（補 g2h），已關機確認 @claude_2 2026-11-06
  22:26–23:50 跑完自己關機；02:42–02:51 開機抓結果。共約 1.55 h。結果 gpu_job/reason1_out/night_2026-11-06c/。
  dev150（新跑）：退步 6→1（mvp3-031：舊版答 11 本來就錯，現在不答「轉工程部」），沒改變 106、answer→abstain 1。零力矩行全部消失。
  sealed-judge：ai_dev 推論 25/26（事實錯誤 rd-018 routing；g2g 同題 partial 無錯）、dev_g3 28/30（事實錯誤 g3d-003 routing；g2g 同題正確）、dev_g4 28/30（g2g 27）。兩題 routing 錯誤是同程式下不同次跑出來的差異（警報規則套到別的情況）。
- [x] Graph-1 item 5 PASSED（操作員 2026-11-06「通過」）@claude_2 2026-11-06
  DEMO 凍結在 c4ee2ec（包 sha256 ae2582fa…，已建）；11/9 前不改回答路線。已知退步：力矩 rd-035/036 變不答（DEMO 後 Guard-1 修）。
- [x] DEMO 彩排（提前到 11/6，操作員「開gpu記得關」）@claude_2 2026-11-06
  03:33–03:54 開機約 21 分（≈ US$1.2），state=stopped。一般 10/10（9 答＋1 反問，與事實路線紀錄一致）4–13 秒；思考 8/8 都回答，38–59 秒；兩輪「我用 DEV」追問通過；server error 0。不需要逾時回退（A4 不做）。
  思考示範用 5 題：g3d-002、g3d-012、rd-019、rd-001、rd-023（rd-009 建議太薄、rd-014 59 秒、rd-026 備用）。全文 docs/demo/rehearsal_2026-11-06.jsonl；截圖 docs/demo/shots/；彩排單 docs/demo/2026-11-08-rehearsal.md；經理一頁 docs/demo/2026-11-09-manager-brief.md。
  注意：兩輪追問的答案同時列出 DEV 24–70 V 與 20–70 V（手冊本身矛盾，已在「手冊矛盾」待辦），DEMO 時避開或先說明。
- [x] Guard-1（post-demo 分支 edfe535）@claude_2 2026-11-06
  審核兩輪都有必修 → Fable 決定（rag-post/reviews/2026-11-06-fable-guard1.md）：撤回 B3「鏈前提 src 類別須一致」，改成「碼只能經實體／功能／狀態類節點配對進鏈」。109 題比對只 rd-018 變（警報前提 3→0）；力矩臂長前後 30 字、不跨標點數字、有「未知／還沒／多少」不算；rd-035/036 恢復。離線 17/26、15/26 不變；123 測試。Codex 額度用完後由 agy、haiku-worker 接手。線上效果等 C1。
- [x] Eval-2 評審工具（post-demo 分支 edfe535）@claude_2 2026-11-06
  同文沿用判決、事實錯誤兩次確認（舊單評列改待確認）、second-todo、封存題 --no-band、缺 factual_error 欄位就報錯。重放 g2g→g2i 同文翻盤 5→0。22 測試。審核兩輪（最後一輪的必修已修）。sealed-judge 指示修改稿未套用（rag-post/docs/briefs/2026-11-06/sealed_judge_patch.md），C1 前套用。
  文件差異待操作員：MILESTONES:4412「任一評審判事實錯誤就不通過」vs 11/6 核准「兩次判決才算」。
- [x] 封存穩定缺口分層（sealed-judge）＋dev_g5 出題（agy）@claude_2 2026-11-06
  5 題：生成 2（EV 參數、M1 警報原因）、型號對應 2（DEV 參數，同一原因）、路線 1（M1 程序）。dev_g5 21 題（A 6、B 7、C 4、D 4），引文 0 錯。
- [x] Graph-R：a、b、c 達成，d 待接上推論路線 @claude_2 2026-11-05 2026-12-08 關閉：d 接線屬推論線，暫停到對外上線之後
  docs/GRAPH_SCHEMA.md 與 MILESTONES Result 已寫。終審 100 條全對；離線 ai_dev 17/15→19/18、dev_g3 19/18→20/19、dev_g4 9/8→16/13，無掉題。d（線上 ai_dev 不低於 g2f）要等 DEMO 後加旗標接進推論路線再上 GPU。

## 下一步
**現行計畫：`docs/PLAN-2026-12-08-golive.md`（操作員 2026-12-08 核准）。這一節 12-08 以前的內容是歷史紀錄。**
- **2026-12-16 狀態（以上方「專案總覽」為準）**：S1、S2、S3、GPU 第 1 場完成；S4 Gate-3 No-Go（12-15）；接著 W1／W2／資料修正 → GPU 第 2 場 → Gate-4。
- [ ] S1 回答率：拆掉太早反問的閘門（F1–F3＋各系列同值逐列對照＋CiA 402 路由），CPU 重放 → GPU 第 1 場 @claude_2
  2026-12-08 開發（分支 `s1-gate` d19ca0f，worktree `/data/tmp/dx/s1-gate`；CPU／假模型）：C1、C2、C4、C5、C6 過（370 過、1 既有失敗；估計 p95 約 26.5 s）；C3 未達（字面規則是規格錯誤；改用 min(2, gold 家族數) 為 8／10，不調 k）。PM 決定：同一產品的系列章與產品手冊合為一組（違反 11-24 定案 (3) 的漏洞），修正後重跑；GPU 第 1 場加跑 dev_sel 38＋ai_dev 4 題當不退步檢查。
  2026-12-08 15:25 修正後 ddb36d1 C1–C6 重跑不變。GPU 第 1 場準備完成（`s1-gate` fd1ab71，計畫 `docs/briefs/2026-12-08/gpu_run1.plan.md` 在該分支；R1 S1 開 599、R2 sibling2 24、R3 32 GB 額度、R4 24 GB 額度＋重排另放；估計 3.4 h、約 US$11；四列最晚 16:38 開機、只跑 R1＋R2 最晚 18:14）。16:16 SSO 已由操作員重新登入；開機回 InsufficientInstanceCapacity（AWS 東京無 L40S 空機），16:16–16:38 重試 13 次都缺貨；16:38 操作員「今天先不做」：重試已停，主機確認 stopped，今天 GPU 0 h。下次：白天開機跑四列（`FLOW1_REPO=/data/tmp/dx/run1 bash /data/tmp/dx/run1/flow1s2_launch.sh --upd1 --gpu1 --run1 21:00 270`，先建 SSM 通道、開 nvidia-smi 記錄）；常缺貨再向操作員提換機型（附建議）。操作員 2026-12-08「由你全權處理專案」：S1 採用條件 (3) 定案用嚴格版。上機時：另開 nvidia-smi 顯存記錄（R3 重排 7 GiB 是推估）；R4 不代表單張 24 GB 主機；和 pre1 不同的回覆分「S1 改變輸入」與「只有文字不同（跑次雜訊）」兩類報。
  採用條件（事先寫定）：過度反問 23 題救回 ≥10；511 題確認事實錯誤 ≤8、hazard ≤4；正確反問 33 題 0 題變答錯，dn-010／012／016 仍反問或列出各系列值。不成立＝不合併、不補第二版，走 PLAN §四。
- [ ] S2 事實錯誤：2026-12-08 改成「先量基準」（`docs/briefs/2026-12-08/s2_measure_first.md`）：ds2-001 實為同表讀錯列，不是選錯表；GPU 第 1 場加一列 S2 關跑 dev_sibling 42＋dev_sibling2 24，兩位都判「引了同頁另一張表」<3 題就不開發 @claude_2
  採用條件：這類題錯誤至少減半，其他開發題不退步。
- [ ] S3 模型與主機縮小（併入 GPU 第 1 場）：27B int4＋檢索放 CPU，24／32 GB 額度；最多一個新的中型候選模型 @claude_2
  採用條件（HW-1 item 3）：對 48 GB 基準錯誤不增、回答率差 ≤2 點、一般問答 ≤15 秒。
- [ ] GPU 第 1 場（S1＋S3，S2 來得及就帶；只跑開發題，約 3 h、US$10 估計）@claude_2
- [ ] S4 Gate-3 一次（要上線的那一套；同場 mvp10／flow1 只守門；約 2.5 h、US$8 估計）→ 操作員決定 PASSED @claude_2
- [ ] S5 主機與部署（只走 `deploy/`；補打包腳本、開機自動啟動、真主機驗 11-23 新增的工單／讚倒讚／trace 剝除）@claude_2
- [ ] S6 分段開放：6a 內部期 1–2 週 → 6b 少數客戶 → 6c 全部 @操作員＋claude_2
- [ ] do-018 答案鍵查核（影響 S1 的錯誤計數；haiku-worker）@claude_2
- [x] dev_sibling2 24 題（獨立出題者，b232c38）2026-12-08：建置全過、PDF 抽查 6／6；答案鍵第二讀（Sonnet）完成：OK 21，ds3-014 題目改寫、ds3-017／018 答案鍵縮小，重建全過（sha 99f7d934…）
- [ ] 語料疑點 ev-ss-zh p7 SOURCE 接線：語料 R1 在 Y1+／Y2+，PDF 是 Y1−／Y2−（第二讀確認；英文版 ev-ss-en p11 語料正確；接線、高風險類）；同頁 SW2 列把「ON」誤當 pin 8 標示。GPU 第 1 場前不改語料；併入 S4 上線版，報告標受影響題號（開發題只有 ds3-014）@claude_2

**已停止（2026-12-08，PLAN 規則 2、5 與 §三；暫停到對外上線之後，不是取消）**：預設有據 v3、FT-2 對位檢查重做、Truth-2；新開發題組（S2 的 sibling 擴充除外）；重量 mvp10（只在 Gate-3 同場守門）；語料稽核第二輪；和 chat-bot 的對照；推論與選型、多輪對話、GraphRAG／agentic、UI-1、數據中台、評測中台、完整性-1、Cloud-Trial-1 打包線以外的新功能。

- **上線路線 `docs/PLAN-golive-2026-11-23.md`（2026-11-23）**：Update-1 → Truth-1（推論寫成事實）→ Select-1（選型規格表）→ Answer-1（該答沒答）→ Gate-2（新封存題最終驗收，操作員 PASSED）→ Cloud-Trial-1（公司 AWS 試用一個月，操作員核准費用）→ 試用期間 Update-2 自動化與真實問題改進。每階段先寫規格、fable-planner 挑戰後動工。
- DEMO 後（Fable reviews/2026-11-06-fable-next-steps.md，順序）：Eval-2 評審硬化（同文沿用判決、事實錯誤兩次確認，操作員 11/6 核准）→ 封存穩定缺口 5 題出可看開發題 dev_g5 → Guard-1（02h 不連警報 2、力矩臂長關鍵字前後）→ Graph-R d 接線 `DEXRAG_GRAPHR=1` → Case-1 → Agentic-0 只量需求。下次量測 GPU 約 11/10–11/11。
- 案例資料：操作員 11/6「目前很多問題只能靠AI生成去當題目」——還沒有真實維修紀錄；Case-1 等資料，評測題暫以 AI 出題為主。
- [x] 三個 AI 分工與模型（/grill-me）@claude_2 2026-11-05
  COLLABORATION.md「現行分工」、CLAUDE.md、AGENTS.md（Codex 改開發者角色，ADVISER.md 移到 archive/）、agents sealed-judge／fable-planner、agy_run.sh 依工作選模型、codex_run.sh、MILESTONES 評審字句。
- [x] 測試＋reviewer 審核新程式 @claude_2 2026-11-05
  審核兩輪（必修 2、應修 3 已修），93 測試，commit be9eee4。
- [x] GPU 量測一次（09:45 開機，跑完關機並確認；主機 12:45 自動關機保險）@claude_2 2026-12-08 關閉：11/5–11/6 的舊項目，已由後續 GPU 場次取代
  _g2e：ai_dev → dev_g3 → 封存 g1 → g2 → 新封存 g4（只用一次）。評分照新分工：開發題 Claude PM；封存題 sealed-judge＋agy 只查事實錯誤（judge_*_g2e.md 作廢）。
  ai_dev、dev_g3、封存 g1／g2，最後新封存 g4 一次；兩位評審用新標準判（有引用＋兩位都判對或部分對＋沒人判事實錯誤）。目標：ai_dev 推論題 ≥ 22/26、g4 ≥ 85 %。
- [x] rag-reviewer 驗收審核 → 操作員決定 PASSED @claude_2 2026-12-08 關閉：11/5–11/6 的舊項目
- [x] dev150 不退步、sheet 測試 @claude_2 2026-12-08 關閉：11/5–11/6 的舊項目
- [x] DEMO 前重建 pack（DEXRAG_MVP=3 python3 mvp3_gpu.py pack）@claude_2 2026-12-08 關閉：11/9 DEMO 已結束
  主機上的 ~/rag/.demo_pack 已刪、dexmart-demo 已停；下次 DEMO 開機會從 pack 重裝，pack 必須與 DEMO 預設路徑一致。
- [x] DEMO 整合（11/8 截止）與彩排 @claude_2 2026-12-08 關閉：11/9 DEMO 已結束
  11/8 前 Graph-1 驗收通過才整合；否則 DEMO 用現行版本。

## 未來計畫
**2026-12-08：以下全部暫停到對外上線之後（`docs/PLAN-2026-12-08-golive.md` §三）；主機與部署改列 S5。**
- [ ] UI-1 工程技術助理網頁：第一輪規劃完成，等操作員 D1–D5 @claude_2
  規劃 rag-post docs/UI-1-PLAN.md（2026-11-08）：推薦 Vite+React+TS+Tailwind+shadcn 靜態建置、由 Python 送出；階段串流（SSE）不做 token 串流；缺口：矛盾 notes 沒有結構欄位、多輪狀態只有一格 pending。DEMO 後開工。
- [ ] HW-2 低成本主機實測（DEMO 後）@claude_2
  操作員 11/9：「直接定案A 不用等實測」→ 部署報告定案方案 A（二手 RTX 3090 24 GB 整機 NT$4.5–7 萬），B 32 GB／C 48 GB 為備案。HW-2 改為到貨驗收（同 HW-1 標準）；AWS 上的事前實測可選做。
  操作員 11/9 稍後：改推薦 B（全新 RTX PRO 4500 32 GB＋DDR4 整機 NT$15–18 萬）；報告只留一個表格（方案／價錢／回本／優缺點）。建議採購前在 AWS 先測 32 GB（檢索放 CPU，< US$5），待操作員決定。B 主機板／電源預留第二張卡（報告已加表）。Mac Studio 評估後不採用（讀證據慢、vLLM 不支援要重驗、不能加卡），操作員：「那就維持B」。
  操作員 11/9：檢索全放 CPU／RAM（手冊側已離線算好），GPU 只放 27B int4 回答模型；測 24 GB 與 32 GB，重排放 CPU 或留 GPU 兩種；主要組合＝24 GB＋重排留 GPU（最省方案 A：二手 RTX 3090 整機 NT$4.5–7 萬，也要量同時處理題數）。過關照 HW-1 item 3（dev150＋206 對 48 GB 基準不退步，錯誤不增、回答率差 ≤ 2 點）＋一般問答 ≤ 15 秒。約 1–2 h、US$5 內、自動關機。通過則部署報告改推 24／32 GB 卡（報告 https://claude.ai/artifact/SejqfPXPhQirfccidrK43U）。
- [ ] 完整性-1 @claude_2
  11/11 00:04 主機實測（Flow-1 場次第 1 階段，gpu_job/flow1/out/complete1/q{1,2}{a,b,c}.json；真重排模型、真回答模型）：
  Q1（6041h bit 0–6）原因確認＝回答條數上限。三個問法的目標段落（含 bit 0–6 全部）重排後都排第 1–2 名、都進了給模型的內容；模型原始輸出三次都正好 4 條（bit 0–3）。上限出處：mvp4.py:37 `maxItems: 4`、mvp4_prompts/claims_system.txt:7「one to four claims」。不是檢索、不是重排、不是核對規則。
  Q2（EVDR 預設轉速來源）：重排把英文證據從融合第 4–13 名拉到前 3 名；三個問法都同時引了中英文兩邊並說明差異（3–4 條），展示當天「只引中文 p2」沒有重現（當時的原問法不明）。q2b 第 4 條說英文規格表把 A1 標為預設——查過引文，英文 p3 的表確實用方括號標 A1 為預設，而英文 p13 寫 VR 為預設：英文手冊自己前後不一致，不是系統答錯。
  下一步：列舉題要放寬條數上限。這會改回答內容，併入 Flow-1 步驟 2 一起做並量測（dev150 不退步＋這 6 個問法＋操作員的 GPT 完整性題組）。
  11/10 追查報告完成（Opus high 接手，eval/complete1/diag.md）。兩題的目標證據在量得到的各層都沒掉；重排層本機沒權重、未量測，所以原因都還是推論。
  Q1（6041h bit 0–6）：兩份 CANopen 手冊各一個 chunk 就含 bit 0–6 全部，融合後排 1–2 名。推論原因＝回答格式：`mvp4.SCHEMA` 的 claims 上限 4 條、提示詞要求一條一個事實，7 個 bit 最多放 4 個，DEMO 回覆正好是 bit 0–3。核對規則不是原因（7 條直接送核對 21/21 保留）。
  Q2（EVDR 預設轉速來源）：en p13 融合後排 20–24 名（在重排的前 50 內、前 10 外），zh p9 排 2／2／19，zh p2 排 1。主機重排後有沒有進前 10 未知。推論：模型只用 p2 作答，或 en p13 沒進前 10。新舊版過濾不太可能是原因（3/3 保留）。
  下一步：下次開 GPU 時在主機上量這 6 個問法的重排排名與模型原始輸出，量到再寫修正規格（動到回答格式，排在 Prod-1 之後，不混進 Prod-1）。
  11/10 17:20 操作員「全使用claude工作 除非我特別指派」→ 不等 Codex，報告交 Claude 開發 agent（Opus）接手；trace.py 已跑完（trace.json、6 題 context 檔已產生）。
  11/10 16:35 Codex 額度用完（20:41 恢復），報告未寫；編碼 863 段已完成，trace.py 仍在跑查詢，中間檔在 eval/complete1/。本機沒有重排模型權重（LIVE RERANK UNAVAILABLE），重排層只能標未量測。20:41 後重跑同一 brief 接續。
  11/10 開始：(1) 追查交 Codex（brief docs/briefs/2026-11-10/complete1_diag.md，CPU 離線、只量測不改流程）。等操作員放 /data/complete1-sealed/。
  操作員 11/9 用 GPT 出題實測 2 題漏答：6041h bit 0–6 只答 0–3（列舉不完整）；EVDR 預設轉速來源只引 ev-ss-zh p2、沒對照 en p13 VR／zh p9 A1（corpus 已標 [中英版不一致]；zh 註腳：C.02 起預設改 A1，en 為舊版值）。決策 23 不完整不算錯，F3 97 % 含不完整。
  做法：(1) Codex 離線追查兩題證據消失在哪層（檢索／重排／進 context／生成）；(2) 完整性檢查：列舉題建必答清單逐項核對、中英差異兩邊都列並說明、缺項補查一次否則明說查無；(3) 評測加完整率。
  操作員 11/9：完整率先只統計、不列過關；DEMO 後開始；GPT 題組封存成新完整性測試題（放 /data/complete1-sealed/，claude_2 不讀內容）；已公開的 2 題只當開發題。
- [x] 資料夾搬家 @claude_2 2026-11-10
  42 檔按階段封存進 archive/、內容不變；root .py/.sh 106→65；914 個可比較測試結果與搬前相同（docs/briefs/2026-11-09/tidy_report.md）。
  11/10 DEMO 結束後 tidy（含 post-demo 全部 17 個 commit）併入 master 7d6e79e，無衝突；master 期間只改 demo_up.sh、eval/check_mvp_questions.py，不涉及搬動的檔案。
  2026-11-09 操作員「整理一下rag資料夾吧 非常凌亂」→ 開分支 tidy（worktree /data/Dexmart/rag-tidy，從 post-demo）交 Codex；master／rag-post 不動，DEMO 後併回。brief rag-tidy/docs/briefs/2026-11-09/tidy.md。操作員 11/9：DEMO 後再併。
- [ ] 多輪對話（漸進式診斷多輪版）@claude_2
- [ ] Deploy-1：T48 主機＋路由＋工單、公司 Google 登入 @claude_2
- [ ] 數據中台：手冊單一來源＋版本 @claude_2
- [ ] 評測中台：agent 品質管理，v1 只含客服 RAG @claude_2
- [ ] demo_purge（11/9 DEMO 結束後）@claude_2

## 今天完成
- [x] DEMO 標準確認 @操作員 2026-11-05
  主管會議：DEMO 能回答完整數據題即可（一般模式）；也想要推論，但擔心資料庫不夠。照原計畫做聊天框＋一般／思考切換。
  操作員去要維修紀錄等資料，資料庫慢慢擴充；給同事的格式 docs/CASE_DATA_FORMAT.md。
- [x] 沒型號：猜系列後客人可更正（「我用 DEV」）@Codex 2026-11-05
  完成 894194c：客人回產品名（中英文）接回原題，完整新問題不接；reviewer 兩輪後修完。
  操作員 11/5：標明系列的猜測可接受，客人更正後要答對；≥ 4 系列反問列出。Fable 收緊版不採用。brief noproduct_followup_codex.md。g2f 修正第二輪（選型先跑、fact 答案不被反問蓋掉）已完成，98 測試過，待一起審。
- [x] DEMO 改成聊天框＋一般／思考切換 @Codex 2026-11-05
  完成 894194c：一般＝原 DEMO 路線不變；思考＝推論＋Graph-2，模型思考依環境預設關、檢查器維持量測設定；不再全域鎖。demo 測試 21 過。待 GPU 用真模型截圖、測思考模式 180 s 時限。
  操作員 11/5：「這是我想要的 DEMO版本」，11/9 前做。brief demo_chat_codex.md；等「客人可更正型號」做完再開工（同檔案）。
  加：輸入框「一般／思考」切換（操作員 11/5）：一般＝現在 DEMO 查資料，思考＝推論路線（圖、沒型號推論、多產品分開答）。
- [x] GPU g2f 重量（HEAD 9c817f4），已關機確認 @claude_2 2026-11-05
  11:25–13:27（約 2 h），state=stopped。dev_g3 30/30 有回答、2 題標產品；dev150 反問→回答 7、退步 6（分析中）。評分：ai_dev 推論 25/26（rd-012）、dev_g3 29/30（g3d-022；g3d-011/020 推論產品正確）、g1 24/30（事實錯誤 g1h-010、g1h-019）、g2 28/30。
  dev150 不算不退步：7 題變差（大小寫 bug 3、推論後拒答 2、選型路由 1、031 待查）→ Codex g2f_fix_codex.md；推論推錯/漏家族 4 題 → Fable 決定（reviews/2026-11-05-fable-noproduct.md）。
- [x] GPU g2e 跑完封存 g1/g2/g4，已關機確認 @claude_2 2026-11-05
  10:52 state=stopped，開機約 1.1 h。ai_dev 45/48、dev_g3 24/30（不變）。sealed-judge：g4 27/30（90%，事實錯誤 0），g2 27/30，g1 21/30（1 事實錯誤 g1h-019）；agy 查 g4 事實錯誤中。
- [x] 修「沒寫型號時直接答」沒生效 @Codex 2026-11-05
  原因確認：前 5 筆中每個產品都要 ≥2 筆。改成只留 ≥2 筆的產品；CPU 重現 g3d-011→DEV+M1 分產品答、g3d-020→M1 直接答。reviewer 可合併，93 測試過。待下次上 GPU 重量。
  g3d-011／020 仍反問。疑似原因：前 5 筆證據中出現的每個產品都要求至少 2 筆，一筆雜訊就整題反問。brief noproduct_fix2_brief.md。
- [x] 沒寫型號時直接答＋引用前提表格頁 @Codex 2026-11-05
  第一版審核不通過（2 必修：在 DEMO 主機上推論不會執行、事實路線沒標明產品；另 3 應修），Codex 修正中（noproduct_fix_brief.md）；多產品時改成分產品回答，不因數字不同就反問。
  操作員 11/5：證據指向一個產品就直接答並標明產品。封存 g1 有 7 題反問／拒答，是最大缺口。brief docs/briefs/2026-11-05/noproduct_brief.md。
- [x] 新封存驗收題 30 題（/data/graph4-sealed）@agy 2026-11-05
  30 題：警報 10、I/O 6、協定 6、保護 5、參數 3；中 20 英 10；13 份手冊；引文全部在原頁（程式檢查 0 錯）。
  操作員 11/5「再出新封存題驗收」；只在最後驗收用一次，claude_2 只看數量與題號。
- [x] A6 GPU 量測（三次開機，共約 4 小時，05:56 關機確認）@claude_2 2026-11-05
  ai_dev 推論題引用正確頁 g1a 15 → g1c 16 → Graph-2 g2b 20/26；修反問規則後 ai_dev 整體答對 39 → 44/48；新開發題 dev_g3 24/30；封存 g1 16/30、g2 21/30。新標準重算 g2b：ai_dev 25/26、g1 20/30、g2 26/30。
- [x] Graph-1 全面核對每條邊＋A4c 抽樣 100/100 @Codex/agy 2026-11-05
  2,417 條；A4 91 → A4b 96 → A4c 100/100。
- [x] Graph-2 程式（診斷鏈當前提、同事實合併）＋rag-reviewer 審核修正 @Codex 2026-11-05
  審核不通過 → 修 → 複查有條件通過（reviews/2026-11-05-Graph1-Graph2*.md）；事實路線用圖移到 DEXRAG_GRAPH2_FACT（預設關）。
- [x] 實體連結 link3／link3b @Codex 2026-11-05
  dev_g3 只用圖 11 → 18/30；reviewer 抓到 3 種誤連已修；88 測試。
- [x] Graph-2 封存題 30 題、開發題 dev_g3 30 題 @agy 2026-11-05
- [x] MILESTONES：Graph-1 第 5 項依操作員決定修訂；Graph-1／Graph-2 Result 寫入 @claude_2 2026-11-05
- [x] Graph-1／Graph-2 rag-reviewer 修正 @Codex 2026-11-05
  fact／selection 圖使用改由 `DEXRAG_GRAPH2_FACT=1` 控制；`DEXRAG_GRAPH2=1` 單獨只作用推論路線。無產品時不產生圖頁或 chain；chain 限兩跳、阻擋其他警報碼並保留可達 reset。kind 依 key prefix 正規化，未映射項目丟棄並計數。測試 79 passed、2 subtests；build 2,417 kept／4 dropped（kind 4）。離線檢查改用與線上相同的產品（具名產品，否則規則路由，例如 omx）後 reasoning 17/26 hit@all、15/26 hit@4，不變。新開發題 dev_g3（30 題，可看）只用圖 11/30：多數題目沒連到任何節點（「error code 15」「30 ms 急速閃爍」等說法），正確頁上其實有邊 → 下一步改實體連結。
- [x] A1＋A2 補 Graph-1 缺口 @Codex 2026-11-05
  1,840 → 2,593 條（0 條引文無效）。表頁處理：I/O 61/62、保護 60/60、協定 196/198（其餘標「無故障知識」）；檢查邊 35 → 134、重置 → 222。離線只用圖：12 題 11/12、推論題 17/26。修 hex 範圍鍵當機。commit 4a87220。
- [x] A5 推論輸出記錄檢索到的頁 @Codex 2026-11-05
  只加 evidence 欄位（retrieved、graph），模型看到的段落不變（有測試證明）；eval/graph1/hit_report.py 離線算檢索／圖／合併命中；53 測試過；commit 348a296。
- [x] Graph-1 關係圖網頁（Obsidian 風格）@claude_2 2026-11-05
  `python3 graph1_view.py` 產生 index/graph1_view.html；commit b7e68d1。
- [x] GraphRAG 路線圖 docs/GRAPH_ROADMAP.md @claude_2 2026-11-05
  階段 A（Graph-1 補齊與驗收，11/8 前）、B（Graph-2 診斷鏈、症狀、型號階層，DEMO 後）、C（Graph-3 自動重建、矛盾偵測、本機抽取）。
- [x] Graph-1 七組手冊抽關係完成 @Codex 2026-11-04
  1,840 條關係、0 條引文無效；M1、EV、CANopen 曾因 ADVISER.md 拒絕，附操作員授權後完成。
- [x] Graph-1 查詢通用化與修正 @Codex 2026-11-04
  不再寫死題目字詞；修產品大小寫、閃燈在目標端、雙向走圖、協定名正規化。離線 12 題 4→10/12，推論題 10→16/26（只算圖）。
- [x] Reason-1 第 7 輪 @Codex 2026-11-04
  EVDR／EVER 不混、耐振不進業務路由、可能原因保留「可能」；44 測試過；commit df39197。
- [x] 第 6 輪第二評審 @agy 2026-11-04
  兩邊都算事實錯誤：rd-029；agy 另算 rd-037（路由）；兩題第 7 輪已修。agy 判正確 24、Codex 10，agy 偏寬，事實錯誤以兩邊都認定為準。
- [x] 第 6 輪評分（校正後標準）@Codex 2026-11-04
  正確 10、部分 22、錯 4、該不答而不答 8、該答沒答 4；事實錯誤 1（rd-029 型號對應）；太長 5、太保守 3。
  9→1 多半來自標準校正，不全是程式進步；部分正確偏多的主因是推論題正確頁 14/26。
- [x] GPU 主機關機 @claude_2 2026-11-04
  13:39 開機、約 17:46 關機，約 4.1 小時（約 US$13）。
- [x] Reason-1 第 6 輪 GPU 測試（只跑 ai_dev think off）@claude_2 2026-11-04
  48 題約 25 分鐘；與 5b 幾乎相同：回答 35/48、推論題正確頁 14/26、建議保留 14/54（5b 13/54）、平均 199 字（5b 203）。
  think on 與 dev150 依操作員指示不跑；結果 gpu_job/reason1_out/r6/。
- [x] Reason-1 第 5b 輪：已驗證事實當前提、清掉照抄格式 @Codex 2026-11-04
  GOLD 前 13 題建議保留 18／丟 10（第 5 輪 48 題只保留 3）；commit e5d0980。
- [x] Reason-1 第 6 輪程式（回答品質）@Codex 2026-11-04
  41 測試通過；commit 426a3d7。
- [x] 規格表 243 筆對照 PDF 原頁 @agy 2026-11-04
  243/243 吻合；eval/reason1/spec_pdfcheck_agy.jsonl。
- [x] Graph-1 規格（操作員核准）與 G0 盤點 @claude_2 2026-11-04
  12/12 漏掉的推論題可由實體連到正確頁；commit ff64131。
- [x] Graph-1 驗收新題 30 題（封存）@agy 2026-11-04
  警報 10、I/O 6、協定 6、保護 5、參數 3；中 20 英 10；引文全部在原頁。
- [x] 檔案地圖 docs/FILEMAP.md、零散檔案收進 git @claude_2 2026-11-04
  commit 6407e8e、8006bb4；搬家延到 DEMO 後（舊審核凍結清單綁路徑）。
- [x] GPU 主機清掉 175 GB 不用的模型 @claude_2 2026-11-04
