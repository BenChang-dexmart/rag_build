# UI-1 規劃：工程技術助理網頁介面（第一輪交付，草案）

撰寫：claude_2，2026-11-08（台灣時間）。分支 `post-demo`（`/data/Dexmart/rag-post`）。
狀態：**規劃草案，未核准**。不是 MILESTONES 的已核准階段；開工前要先過「操作員決定」與 `fable-planner` 挑戰規格（見 §11、§12）。
本輪只寫文件：沒有改 `demo/`、`deploy/` 任何程式；DEMO（11/9）前不碰 DEMO 前端與 server。

---

## 0. 結論先講

1. 已有兩套前端，都是「單檔、無建置」：DEMO 一頁式 `demo/static/index.html`（516 行），Deploy-1 的 Jinja 內嵌模板（`deploy/app.py` `TEMPLATES`）。都沒有 streaming。
2. **不要做 token streaming。** 生成是結構化 JSON（`response_format: json_schema`），之後 `mvp4.answer()` 的引用檢查會刪掉不過關的句子。逐字串流會讓客戶先看到、再消失的句子——對「可信工程助理」是最傷的體驗。改用 **階段串流**（SSE：檢索中 → 生成中 → 核對引用 → 已驗證答案一次出現）。思考模式要 60–120 秒，階段進度是必要，不是裝飾。
3. 推薦技術堆疊：**Vite + React + TypeScript + Tailwind v4 + shadcn/ui，建成靜態檔，由現有 Python（FastAPI）直接送出**。不用 Next.js：部署規則是雜湊鎖定的 Python 依賴、不可變 release、systemd，正式機上沒有 Node（`deploy/install/install.sh` 沒裝 Node）。Node 只在開發機建置。
4. assistant-ui／Vercel AI Elements：**MVP 不用**。兩者都假設自己的聊天 runtime 協定（AI SDK 的 UI message stream），要接我們非串流、自訂 schema 的 Python 後端得寫轉接層，而我們最重要的畫面（證據、claim 分類、反問型號）它們沒有現成元件。shadcn 元件 + 自己的 20 個左右元件比較省。
5. 五種工程資訊分類，後端目前能餵的只有 3 種有結構欄位；「手冊矛盾」只存在回答文字裡，「工程確認解法」只有 8 個種子案例。UI 不畫後端餵不了的東西，缺口列在 §7。
6. 「漸進式診斷、不重複問已知型號」**需要後端對話狀態**；目前只有一格 `state.pending` 字串，多輪對話在 TASKS 是「未來計畫」。這不是前端能假裝出來的，列為後端依賴。

---

## 1. Frontend readiness audit（現況盤點）

| 項目 | DEMO（`demo/server.py` + `demo/static/index.html`） | Deploy-1（`deploy/app.py`） |
|---|---|---|
| 框架 | Python stdlib `http.server`；前端 vanilla JS 單檔，CSS 變數、深色模式、手機斷點已做 | FastAPI；Jinja `DictLoader` 內嵌模板，表單 POST |
| 端點 | `GET /`、`GET /questions`、`POST /ask` | `/login` `/logout` `/healthz` `/readyz`、`POST /api/ask`、`GET /api/session`、`POST /api/feedback`、`GET /api/history`、`/admin` `/api/admin/metrics`、`/rd` |
| 請求 | `{question, state, mode: "general"\|"think"}`，問題 ≤ 500 字 | `{question}`＋`x-csrf-token` 標頭 |
| 回應 | `{status: answer\|clarify\|abstain, reply, claims[{text,title,doc_id,pages[a,b],quote}], timings, model}`；思考模式另有 `route, principles, advice[{kind}], advice_decisions, calc, selection, coverage, dropped` | 搜尋模式：passages＋引用，不生成答案；回答模式要等 Generation-1 驗收記號（`deploy/answer.py` `answer_allowed`） |
| Streaming | 無（一次回 JSON） | 無 |
| 引用／來源 | 有：每句 claim 帶文件、頁碼、原文引文 | 有：rank、title、section_path、pages、text、chunk_id |
| 對話歷史 | 只在瀏覽器記憶體；`state.pending` 一格（反問型號時把原問題接回去） | 伺服器端 `/api/history`（每人自己的問答），hash-chain 稽核 log |
| Model routing | `mode`：一般＝事實路線；思考＝`reason.ask_live`（圖、推論、多產品分開答） | worker 依存取層級 tier 分流 |
| 登入／角色 | 無 | 有：scrypt 帳號、session、CSRF、鎖定；角色 user／admin／curator／rd；存取層級 L1–L4（只核准 L3 內部） |
| 回饋 | 無 | 有：讚／倒讚、更正文字、分類、標錯引用 → errata 候選 |
| 本機部署 | GPU 主機 + SSH tunnel（DEMO） | systemd、`/opt/dexmart-rag/releases` 不可變 release、TLS、備份；正式機無 Node |

結論：後端功能比前端完整。前端缺的是「把現有證據欄位呈現好」與「階段進度」，不是重寫後端。

**文件與程式不一致（照規則回報，不自行選）**：`docs/TASKS.md` 寫 DEMO 凍結在 `c4ee2ec`；git log 顯示 DEMO 已切到 `2997be4` 並彩排通過（`5d059a1`／`03f4453`）。UI-1 不受影響，但 TASKS 該行需要操作員或下次更新時對齊。

---

## 2. 推薦技術堆疊

| 層 | 選擇（npm 2026-11-08 查到的版本） | 理由 |
|---|---|---|
| 建置 | Vite 8.3.x、TypeScript | 輸出純靜態檔，Python 直接送；正式機不需 Node |
| UI | React 19.3、Tailwind CSS 4.3、shadcn/ui（CLI 4.23） | shadcn 是「複製進 repo 的原始碼」，沒有執行期依賴、可審核；Radix 底層給鍵盤與無障礙 |
| 資料 | 原生 `fetch` + `EventSource`（SSE） | 不加 React Query：只有 4 個端點 |
| Markdown | react-markdown 10 + remark-gfm；KaTeX 0.19（只在出現公式時延遲載入） | 回答有表格與計算（力矩） |
| 測試 | Playwright（已裝 MCP）做瀏覽器驗證；vitest 只測 claim 分類轉換函式 | |

不採用：Next.js（要 Node server，違反部署紀律）、assistant-ui 0.15／AI SDK 7（runtime 協定不合，見 §0-4）、狀態管理庫。
**正式整合目標**建議是 `deploy/app.py`（已有登入、歷史、回饋、稽核）；`demo/server.py` 只當開發用後端（有回答模式、可 replay 離線測）。這是操作員決定 D2。

---

## 3. Skills／MCP／Plugins 評估

| 工具 | 狀態 | 建議 | 理由 |
|---|---|---|---|
| Anthropic `frontend-design` | **已裝**（plugin） | 用 | 視覺方向與排版判斷，避免模板感 |
| Playwright MCP | **已裝** | 用（主要驗證工具） | 截圖、桌機／手機尺寸、鍵盤、console |
| shadcn/ui MCP | 未裝 | 可裝（低優先） | `npx shadcn add` CLI 已足夠；MCP 只省查元件文件 |
| Context7 | 未裝 | 裝 | Tailwind v4、React 19、shadcn 4 都是新版，避免照舊 API 寫錯；只讀文件 |
| Chrome DevTools MCP | 未裝 | 先不裝 | 與 Playwright 重疊（console、網路、截圖）；之後要量效能（LCP、長答渲染）再加 |
| Figma MCP | 未裝 | 不裝 | 沒有 Figma 設計稿；wireframe 用本文件 ASCII＋原型直接迭代 |
| Vercel AI Elements | 未裝 | 不用 | 綁 AI SDK 訊息格式；我們要的證據元件它沒有 |
| assistant-ui | 未裝 | 不用（MVP） | 同上；多輪對話後端做好後可再評估 thread 管理 |

安裝只需兩個：Context7（MCP）、shadcn（CLI，專案內）。都要操作員核准（D4）。

---

## 4. 三個視覺設計提案

共同原則：中性底、單一品牌色（沿用 Dexmart logo 色，不用紫色漸層）、等寬字體只用在參數／位址／數值、動畫只用於狀態轉換（≤ 150 ms）。

### A. 「工程工作台」三欄（Linear 式）— **推薦**
左：對話列表＋產品脈絡卡；中：對話；右：證據面板（可收合）。
- 體驗：答案與證據並排，點引用 → 右側直接跳到該頁引文；工程師習慣對照手冊。
- 成本：中。三欄響應式要做好（平板收成兩欄、手機證據改底部抽屜）。
- 風險：桌機寬度 < 1280 px 時中欄變窄 → 證據面板預設收合，點引用才開。

### B. 「安靜對話」單欄（Claude 式）
單欄閱讀寬度 720 px，引用在句尾以小標號顯示，點開在原地展開引文。
- 體驗：最乾淨，手機最好；但對照多個證據時要一直展開收合。
- 成本：低。
- 不推薦原因：比較型號、診斷時需要同時看證據，單欄效率低。

### C. 「答案＋來源卡」探索式（Perplexity 式）
答案上方一排來源卡，下方追問建議。
- 體驗：來源一目了然，適合「查規格」；不適合多輪診斷（來源卡每輪重刷，脈絡斷）。
- 成本：低到中。

推薦 **A**，但中欄內部採 B 的閱讀排版（720 px 行寬、句尾引用標號），手機自動退化成 B。

---

## 5. 桌面主畫面 wireframe（提案 A，1440 px）

```
┌───────────────────────────────────────────────────────────────────────────────────────┐
│ DEXMART  技術支援工作台                         [一般 | 思考]          王小明 ▾     │
├──────────────┬─────────────────────────────────────────────┬──────────────────────────┤
│ ＋ 新對話     │  產品脈絡：M1 驅動器（使用者 第2輪 提供）  ✎    │ 證據（3）            ✕ │
│              │  已排除：電源電壓不足、編碼器線                 │                          │
│ 今天          │ ─────────────────────────────────────────── │ [1] M1 使用手冊 中文版   │
│ ● AGV 跳 OC   │  你：AGV 經過地板接縫，驅動器就跳 OC        │     p.23  §6.2 保護功能  │
│ ○ SYNC ID     │                                             │ ┌──────────────────────┐ │
│ 昨天          │  助理：                     ✓ 已核對引用   │ │「過電流保護（OC）在… │ │
│ ○ 03-11 參數  │  ┌ 手冊事實 ───────────────────────────┐   │ │  …時觸發」(原文引文) │ │
│              │  │ OC 為過電流保護，觸發條件…  [1]      │   │ └──────────────────────┘ │
│              │  └─────────────────────────────────────┘   │  開啟頁面預覽 ↗          │
│              │  ┌ 可能原因（診斷假設）─────────────────┐   │                          │
│              │  │ ① 接縫震動造成馬達線接觸不良  [2]    │   │ [2] …                    │
│              │  │ ② 加速度過大…                [1]    │   │                          │
│              │  └─────────────────────────────────────┘   │ ⚠ 手冊不一致（1）        │
│              │  ┌ 建議檢查 ───────────────────────────┐   │   中文 24 V／英文 12 V   │
│              │  │ ☐ 量測…   ☐ 檢查參數 01-11 [3]       │   │   以較新版為準           │
│              │  └─────────────────────────────────────┘   │                          │
│              │  ⓘ 工程推論 1 則（展開）                    │                          │
│              │  [複製答案] [複製給客戶] 👍 👎   計算 3.2 s │                          │
│              │                                             │                          │
│              │  建議追問： [電源電壓多少？] [何時開始？]   │                          │
│              │ ┌─────────────────────────────────────────┐ │                          │
│              │ │ 輸入問題…                    (Enter 送出)│ │                          │
│              │ └─────────────────────────────────────────┘ │                          │
└──────────────┴─────────────────────────────────────────────┴──────────────────────────┘
進行中狀態（取代助理區塊）：  ● 檢索手冊 ✓  ● 生成答案 …  ○ 核對引用      [取消]
```

平板（768–1279）：左欄收成圖示列，證據面板改成覆蓋式。手機（< 768）：單欄；引用點開為底部抽屜；產品脈絡卡縮成一行可點擊的 chip。

---

## 6. Component hierarchy

```
App
├─ AuthGate（/api/session；401 → /login）
├─ AppShell
│  ├─ TopBar（品牌、ModeSwitch 一般/思考、UserMenu）
│  ├─ ConversationSidebar（NewConversationButton、ConversationList ← /api/history）
│  ├─ ChatPane
│  │  ├─ ProductContextBar（已知型號、已排除條件、編輯）
│  │  ├─ MessageList
│  │  │  ├─ UserMessage
│  │  │  └─ AssistantMessage
│  │  │     ├─ StageProgress（檢索／生成／核對；取消、逾時、重試）
│  │  │     ├─ StatusBadge（answer / clarify / abstain / error）
│  │  │     ├─ ClaimGroup × 分類（FactClaims、Hypotheses、ActionChecklist、Inferences(收合)、Calc）
│  │  │     │  └─ Claim → CitationMarker[n]
│  │  │     ├─ ConflictNotice
│  │  │     ├─ ClarifyPrompt（型號選擇 chips ← state.candidates）
│  │  │     ├─ MessageActions（複製、複製給客戶、回饋）
│  │  │     └─ FollowUpChips
│  │  └─ Composer（字數、Enter/Shift+Enter、範例問題）
│  └─ EvidencePanel（EvidenceItem：文件、版次、頁碼、章節、引文高亮、PagePreview(之後)）
└─ Toaster（錯誤、複製成功）
```

唯一的轉換函式 `toViewModel(response)`：把兩種後端回應（DEMO `/ask`、Deploy `/api/ask`）轉成同一個 view model。分類規則全部在這一個函式（有 vitest），元件不自己猜。

---

## 7. API integration plan

### 7.1 五種工程資訊 → 現有欄位

| UI 分類 | 後端欄位 | 哪條路線有 | 狀態 |
|---|---|---|---|
| 手冊驗證事實 | `claims[]`（`quote`＋`pages`，已過 `mvp4.check`） | 一般、思考 | ✅ 有結構 |
| 工程推論 | `principles[]`（最多 3）、`calc{mass_kg, arm_m, Nm}` | 思考 | ✅ 有結構 |
| 診斷假設 | `advice[]` 中 `kind: possible_cause`；`check_item`／`action` 為檢查清單 | 思考 | ✅ 有結構 |
| 手冊矛盾未解 | `[中英版不一致]`、`[手冊不一致]` 等標記只由 `mvp4.notes()` 寫進 `reply` 文字；`demo/server.py` 輸出的 claim 只有 text/title/doc_id/pages/quote | 一般、思考 | ❌ **缺口**：要後端把 notes 以結構欄位（例 `claims[].notes[{kind, newer, older}]`）帶出，UI 才能畫矛盾徽章 |
| 工程確認解法 | `case`／`case_refs`（只在推論路線，8 個種子案例） | 思考 | ⚠ 欄位有，`demo/server.py` 沒輸出；資料太少，MVP 先不做專區 |

另外未輸出但 UI 想用：`dropped`（被檢查刪掉的句子數，可顯示「已刪除 N 句未通過核對」增加信任）、`coverage.missing`（選型時缺哪些條件 → 變成追問 chips）、`timings`（已有）。

### 7.2 最小相容層（不重寫後端）

1. **回應補欄位**（後端小改，兩個 server 共用一個 `serialize(ans)`）：claims 加 `notes`、`kind`；保留所有現有欄位；加 `schema_version`。
2. **階段串流**：新增 `POST /api/ask/stream`（SSE），事件 `stage{name: retrieve|generate|check, state}` → `result{完整現有 JSON}` → `error`。舊的 `/ask`、`/api/ask` 不動，前端串流失敗就退回一般 POST。`demo/server.py` 的 `BaseHTTPRequestHandler` 可直接寫 `text/event-stream`；FastAPI 用 `StreamingResponse`。
3. **對話 id**：請求加 `conversation_id`；Deploy 的 log 已有 request_id，歷史 API 加分組即可。
4. 不在前端存任何答案以外的稽核資料；回饋走現有 `/api/feedback`（含 `cited_wrong` 標錯引用）。

### 7.3 漸進式診斷（後端依賴，不在 UI MVP）

目前：一格 `state.pending`（反問型號時把原問題接上），`state.inferred`、`candidates`。足以做「反問型號 → 點選型號 chips → 接回原問題」。
不足：沿用已知型號到後續每一輪、記住已排除條件、不重問。需要伺服器端 conversation state（`{product, excluded[], facts_given[]}`），屬於 TASKS「多輪對話（漸進式診斷多輪版）」階段。UI 先預留 `ProductContextBar`，資料只來自 `state`，不自己推論。

### 7.4 PDF 預覽

風險：`install.sh` 刻意不把 PDF 複製到 `/opt`；證據依存取層級分 tier store。直接開 PDF 端點可能繞過 tier 隔離。建議：之後每個 tier 預先產生「頁面圖」，由 worker 依使用者層級送出；MVP 只顯示引文＋頁碼＋章節。

---

## 8. MVP UI scope

**做**：提案 A 版面；對話（新對話、瀏覽器端列表；Deploy 接 `/api/history`）；階段進度＋取消＋逾時＋重試；Markdown／表格；三種已有結構的分類呈現；引用標號 ↔ 證據面板雙向；反問型號 chips（用現有 `state`）；複製答案、複製給客戶（純文字＋文件頁碼）；讚／倒讚＋標錯引用；empty／loading／error／abstain 狀態；桌機／平板／手機；鍵盤操作與 ARIA。

**不做（列原因）**：token streaming（與引用檢查衝突）；矛盾徽章與案例專區（等後端欄位）；PDF 預覽（tier 風險）；多輪診斷記憶（後端階段）；公式 KaTeX（只在有計算題時延遲載入，先純文字）；外部客戶入口（Deploy-2）。

---

## 9. Implementation milestones（每步：測試 → rag-reviewer → 操作員）

| 步 | 內容 | 驗收 |
|---|---|---|
| UI-1a | Design system：色票 token、字體、間距、shadcn 基礎元件；靜態 mock 頁（假資料涵蓋 answer／clarify／abstain／思考長答） | Playwright 截圖 1440／1024／390 px，操作員看圖選定 |
| UI-1b | 原型接 `demo/server.py --replay`（離線、無 GPU）：一般模式全流程 | 開發集 10 題全部能顯示、引用全部可點 |
| UI-1c | 後端相容層：`serialize()` 補欄位＋SSE 階段事件（Codex 寫，現有測試不退步） | 現有 `demo.test_demo`、`deploy/tests` 全過；新增 SSE 測試 |
| UI-1d | 思考模式呈現（推論、假設、檢查清單、計算）＋反問型號 chips | ai_dev 推論題抽 10 題截圖檢查 |
| UI-1e | 接 Deploy-1：登入、歷史、回饋、搜尋模式 banner | `deploy/tests` 全過；e2e 登入→問→回饋 |
| UI-1f | 瀏覽器驗收：長答、引用展開、多輪、鍵盤、console 0 error、三種尺寸 | Playwright 腳本＋截圖存 `reviews/` |

估計：1a–1b 一天內，1c 半天（含審核），1d–1f 一到兩天。

---

## 10. 潛在風險與我們還沒想到的 UX 問題

1. **使用者是誰**：Deploy-1 只核准 L3 內部員工。原需求寫「客戶」。MVP 實際使用者是客服／業務同事，所以「複製給客戶」「標錯引用」比美觀更重要；外部客戶要等 Deploy-2（登入、隔離、速率限制都不同）。
2. **句子消失**：任何「先顯示再刪」的設計都會傷信任 → 只顯示已核對結果，並標明「已刪除 N 句未通過核對」。
3. **等待時間**：思考模式 60–120 s。要有階段進度、可取消、可改用一般模式重問；> 120 s 顯示逾時並建議改一般模式（DEMO 計畫 A4 同一個門檻）。
4. **不作答（abstain）不是錯誤**：要設計成有用的狀態——「手冊查無」＋建議改寫方式＋轉工程部按鈕，而不是紅色錯誤。
5. **版次與語言**：中英手冊頁碼不同（例 m1-um-en p24 ＝ m1-um-zh p23）。證據要顯示語言與版次，否則使用者翻錯本手冊。
6. **複製時引用遺失**：複製答案要帶「文件名 p.頁」純文字，否則轉貼給客戶後無法追溯。
7. **型號被錯推**：思考模式會在「證據只指向一個產品」時直接答並標產品（操作員 11/5 決定）。UI 必須把「推定型號」放在顯眼處並一鍵更正，否則錯型號的答案看起來和確定的一樣。
8. **安全相關答案**：接線、額定、保護類回答（PH-4 高風險題）應有固定的安全提示樣式，不靠模型文字。
9. **問題原文與隱私**：DEMO server 刻意不記問題文字；Deploy 有遮蔽流程。前端不可把問題寫進 URL、localStorage 以外的地方或第三方（字型 CDN 也改自架）。
10. **離線／內網**：公司內網可能無外網 → 字型、圖示全部打包，不用 Google Fonts／CDN。
11. **兩套後端分歧**：DEMO 有回答、Deploy 只有搜尋。若前端兩邊都接，`toViewModel` 要承擔差異；長期應收斂成一個後端（D2）。

---

## 11. 操作員決定（開工前）

- **D1 分工衝突**：操作員 2026-11-05 規則「Claude 當 PM 不改程式、Codex 寫程式」。本次需求要 Claude Code 當設計與實作負責人。選項：(a) Claude 改前端程式、Codex 只改後端與 code review；(b) 維持規則，Claude 出設計稿與規格、Codex 實作、Claude 用 Playwright 驗收。本規劃本身不違反規則；實作會。
- **D2 整合目標**：(a) 正式接 `deploy/app.py`，DEMO server 只當開發後端（推薦）；(b) 先只接 DEMO server。
- **D3 視覺方向**：提案 A（推薦）／B／C。
- **D4 安裝**：Context7 MCP、專案內 shadcn CLI 與 npm 依賴（Vite、React、Tailwind）。
- **D5 後端小改**：claim 帶出矛盾 notes、SSE 階段事件——屬於後端改動，要算在 UI-1 還是另開階段。

## 12. 下一步

1. 操作員回覆 D1–D5。
2. 依決定把 §9 寫成 MILESTONES `UI-1` 規格 → `fable-planner` 挑戰 → 開工。
3. 11/9 DEMO 結束前不動 `demo/`。
