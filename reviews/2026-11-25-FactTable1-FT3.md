# Review 2026-11-25 — Fact-Table-1 FT-3a / FT-3b（reviewer，Opus medium；commit 76afd7f）

結論：需要修改

| 嚴重度 | 位置 | 問題 | 失敗情境 | 建議 |
|---|---|---|---|---|
| 🟡 應修 | `series_check.py:93-103`（`compare`） | 每個系列組把 canopen-en 和 canopen-zh 的列混在一起按列序逐列比較；跨頁續列、en 版鍵格排版不同（`1400h` 或 `1400h<br>1401h<br>1402h<br>1403h`）都被當成「數值不同」。 | `1400h 的 Sub-Index 02h 預設值是多少？`（沒點名產品）→「此項（1400h）在不同系列的手冊中數值不同（DEV、M0X、BVP、OMSX），請告知您的型號。」但 zh 四系列的列完全相同（各印 FEh）；差異只來自 DEV-en p.39 多出的 01h 續列（DEV 15 列、其他 14 列）與 00h 鍵格寫法。1401h～1403h 同；1800h～1803h 也有續列（BVP-en p.65、OMSX-zh p.81），未確認去掉續列後是否還有真差異。後果：這些 PDO 通訊參數問題拿不到答案，且「數值不同」本身是錯的。C4／C5 沒抓到（`c4c5_v2.out` 沒這些鍵，開發題沒有 named 為空又問這些鍵的 PASS 題）。 | 通用修法：比較前把跨頁續列併回前一列；以「語言＋sub-index」對齊比較；確認 C4 OD_SAME／OD_DIFF 不變。 |
| 🟢 可選 | `demo/server.py:136-146`（`series_over_general`） | 以 `lookup_v3.keys(c["text"])` 判系列段落有沒有某鍵，只是「提到」同串數字也算。 | `DEV 的 EMCY 錯誤碼 3300h 是什麼意思？`：DEV 9.3 Modbus 章有「Modbus Address 0x3300」，通用章 EMCY 表 chunk（`s022:c001`）被丟（實測）；答案列 `L02166` 由 `exact` 補回，只少了表格上下文；Lookup 關閉或名額占滿時才真的遺失。0022h 同機制。 | 只有系列章 Lookup 列的 `r["key"]` 含此鍵時才丟同鍵通用段落，與 `exact` 一致。 |
| 🟢 可選 | `test_answer1.py:597` | 測試名說「點名系列就絕不反問」，但只斷言 `scope.named(...)` 非空，沒用點名題呼叫 `_ask_fact`。 | 刪掉 `_ask_fact` 的 `not scope.named(question, route)` 條件測試仍全過，`DEV 的 1601h 預設值？` 卻會被反問。 | 補斷言：點名題呼叫 `e._ask_fact`，`trace.gate != "series_differs"` 且有呼叫 `call_llm`。 |

已確認沒有問題：FT-3a 不在點名題觸發（`M0X 的 1017h／1601h` route `[]`、named `{series:M0X}`）；參數號鍵全為 `same=None`；`0x1601`、`1601h:01`、`子索引 01h` 只抽出 `1601h`；反問文字只有鍵名與系列名、無數值；無個別題號／鍵特例；FT-3b 後 119 個點名題無一失去全部產品列或全部 zh 產品列；`test_answer1` 47 通過（CPU 離線）。

未檢查：live LLM／GPU 重放（c4c5、c6 未重跑）；`flow.py` FURTHER 步驟有答案時依 item 13 取代 FT-3a 反問的路徑；`deploy/app.py` trace 白名單；封存題。
