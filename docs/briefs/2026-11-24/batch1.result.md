# 批 1 結果（Gate-2 後修正：a3、b1、d1，外加 spec_v3 VDC）2026-11-24

依據：`reviews/2026-11-24-fable-Gate2-next.md` (B)。沒有讀 `/data/*-sealed`；分類檔只用了類別定義，沒有用題號或頁碼。

**本文的數字都是 CPU 離線代理量測，不是真實模型，也不是主機排序。**
- 沒有 LLM：用假 LLM，只量到路由、範圍閘門、送給模型的段落這一層。
- 排序：BM25＋bge-m3 dense 融合後的順序。本機沒有 mxbai-rr-large 權重，所以沒有重排序；colbert 也關閉（本機沒有 chunk 向量）。
- 修改前、修改後用同一套排序。修改前跑在 HEAD worktree。
- 正式效果要看今晚 GPU 第 1 場。

## 改了什麼

| 項目 | 檔案 | 內容 |
|---|---|---|
| a3 | `infer_scope.py`、`demo/server.py` | 題目沒寫產品，且前五名沒有任何產品家族 ≥2 筆時，如果出現的協定家族剛好是 {canopen, cia402}、兩者合計 ≥2 筆，就當成同一個協定範圍：兩份的段落都送給模型，開頭句寫「依 CANopen／CiA 402 手冊回答」。<br>omx 維持獨立。只出現其中一份時，照舊用單一手冊。<br>`multi_product`／`product_off` 行為不變。 |
| b1 | `demo/server.py`（`search_route`、`shared_passage_ok`、`own_manual_first`）、`corpus_v3/product_registry.json`（`canopen.product_chapters`） | 題目點名產品時，搜尋範圍加入共用的 canopen 手冊。回傳的 route 仍是題目點名的產品，所以 reason／flow 不會把它當成第二個產品。<br>`mvp4.exact` 也用原 route，查表列（b2）這批不做。<br>同分時，產品自己的手冊排前面。<br>canopen 手冊裡「其他產品的 OD 章節」不加入（reviewer 🟡 修正，見下）。<br>cia402 不一起加入：變體量測沒有任何增益（見下）。 |
| d1 | `retrieve.py`（`route_excludes`、`Analyzer._routes`）、registry `route_exclude` | 型號比對如果落在排除樣式裡，就不算點名該產品。<br>樣式只取協定手冊上實際印的寫法：EMCY 的「M1 與 M2 alarm code」、cia402 的「物件 M1: 馬達轉向」、controlword 的「EV (bit 1)」。<br>只改路由，BM25 詞不變。 |
| PM 追加 | `spec_v3.py` | 供電電壓的 AC／DC 標籤可以讀到「單位印在獨立儲存格」的格式（`| VDC | 24 ~ 48 |`）。<br>「RMS1 能不能接 24VDC？」以前判成 missing（比較不完整），現在判成在範圍內。<br>30 筆供電紀錄裡只有這一筆的標籤改變。 |

路由比對（`eval/answer1/router_check.py snapshot`，dev150、ai_dev、g3–g5 共 294 題）：只有 g4d-006 一題改變，`[dev, m1]` 變成 `[dev]`。那題的 M1/M2 是 DEV 的兩個馬達通道，答案在 dev-um-en，這是預期的改善。

`product_chapters` 的對應依據是手冊本身：
- 第 4 行「支援產品系列: DEV、BVP、M0X、OMSX」。
- OMSX → oms1：該章 1008h 印的是 01-OMS1C-N010RE。
- M0X 的設備名稱 01-M1S-K010R 不在 registry 裡，所以 M0X → 無（UNKNOWN）。這一章不會因為點名任何產品而被加入。
- OMS2 是否屬於 OMSX，手冊沒有寫，同樣不加入。

## 測試

`DEXRAG_MVP=3 python3 -m pytest test_mvp4 test_reason1 test_flow test_answer1 demo/test_demo test_truth_check`：**216 通過、1 失敗、1 略過**。

- 失敗的是 `demo/test_demo.py::test_ask_dev_pass_question_matches_run12`。它在 HEAD worktree 上也以相同方式失敗：新版手冊換頁，39 頁對 58 頁，不是這批造成的。
- 新增測試：
  - `test_answer1.py`：a3 合併 2 個、b1 3 個、d1 3 個。
  - `test_reason1.py::test_supply_unit_in_its_own_cell`
- 修改既有測試：a3 的 2 個測試原本的前五名恰好含 canopen＋cia402。依新規則它們會合併，所以把題組換成單一協定，原本要測的意圖不變。

## 亂答防線前後對照（dev150）

比對腳本：`eval/batch1/gate_probe.py`、`eval/batch1/compare.py`；結果檔：`eval/batch1/{before,after}.json`。

| 題組 | 修改前 | 修改後 |
|---|---|---|
| CLARIFY 14 題 | 全部沒有範圍（product_off 10、multi_product 3、weak_evidence 1） | 完全相同，0 題變成作答 |
| ABSTAIN 16 題 | route 16 題都有產品 | route 完全相同。9 題送給模型的段落多了 canopen 段落，但拒答詞（`abstain_terms`）出現在段落裡的題數仍是 0→0 |
| PASS 120 題（都有產品）答案頁進入段落 | 115／120 | 115／120，逐題比對 0 題退步 |

Fable 寫的縮回條件（CLARIFY 有題變作答、b1 讓有產品題退步）都沒有觸發，所以沒有縮回。

## dev_proto（`eval/proto/dev_proto.jsonl`，sha256 開頭 8531ba97，78 題）

| 題組 | 有範圍（會送模型）前→後 | 答案頁進入段落 前→後 |
|---|---|---|
| PASS、沒寫產品 52 題 | 38→51 | 36→49 |
| PASS、寫了產品 16 題 | 16→16 | 5→12 |
| **PASS 合計 68 題** | — | **41→61（60 %→90 %）** |
| CLARIFY 5 題（應反問） | 5→5（兩版都是 `protocol`／canopen） | — |
| ABSTAIN 5 題（應拒答） | 3→3 | 拒答詞出現在段落裡 0→0 |

- 負例的閘門結果前後完全一樣，這批沒有讓負例退步。
- **但有一個既有缺口要告知（不是這批造成的）**：dev_proto 的 5 題 CLARIFY 在修改前就被單一 canopen 協定範圍接走，會直接送給模型。這些題的答案依產品而不同（1008h 設備名稱、韌體版本等），canopen 手冊的產品 OD 章節會進入段落。所以能不能反問，只能靠模型自己判斷。
  - ABSTAIN 有 3 題同樣會送給模型，要靠模型回答「手冊沒寫」。
  - 這要等今晚 GPU 場的真實回覆才知道。若出錯，可行的修法之一是：沒寫產品的協定範圍也排除產品 OD 章節，或命中產品章節時改成反問。這需要 PM 或 Fable 決定，這批沒有做。
- 沒寫產品的 52 題，修改後只剩 1 題反問（`multi_product`）。Fable「仍 ≥5 題反問就改做 b2」的條件沒有觸發。
- 變體 cia402 一起併入產品路由（`after_cia402.json`）：dev_proto 與 dev150 的答案頁進入率都完全相同，所以不加入。
- 仍沒進入段落的 PASS 7 題，屬於排序問題（b2／b3 類），明天依 GPU 結果再決定。

## reviewer

- 第 1 輪：3 個 🟡，沒有 🔴。
  1. b1 會把其他產品的 OD 章節帶進來 → 已加 `product_chapters` 排除。
  2. EV 排除樣式有手冊沒印的寫法，會誤擋真正問 EV 的題 → 只留手冊上印的 `EV (bit N)`，並逐條測試。
  3. 註解裡有和 Gate-2 分類表重複的頁碼 → 已刪除。
- 第 2 輪（複查）：可以合併，沒有 🔴／🟡。reviewer 沒有自己核對 probe 數字，也沒有在 HEAD 重跑 test_demo；那個失敗是開發者在 HEAD worktree 上確認的。
