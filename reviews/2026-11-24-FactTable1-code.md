# Fact-Table-1 程式審核（reviewer，Opus medium；daf3189 FT-1、3fb8a50 刪 S3b）— 2026-11-24

結論：需要修改

| 嚴重度 | 位置 | 問題 | 失敗情境 | 建議 |
|---|---|---|---|---|
| 🟡 應修 | mvp4.py:189 | 有些表的表頭有兩列，第二列被 lookup_v3 當成一般資料列，`zip(row["header"], row["row"])` 因此把資料配到錯的欄名，`欄名=值` 行出現錯的位元對應。 | `L00011`（bvp-com-en p11，1400h 的 Lower 列）印出 `Bit 15=NET-X7；…；Bit 8=NET-X0`；依手冊子表頭是 `L00010` 的 `Bit 7…Bit 0`，NET-X7 是 Bit 7。客戶問「BVP 1400h 的 NET-X7 在哪個 bit」時模型會寫 Bit 15；引文抄整段時 15 和 7 都在引文中，check 會放行。`L03638`、`L03934`、`L04904` 輸出成 `=NET-X7` 或 `寄存器 (hex)=NET-X7`，沒有資訊。 | 表頭有空格或重複欄名、或前一筆同表的列像子表頭（其他格都是 `Bit n`、`Upper/Lower`、`上位/下位`）時不印 `欄名=值` 行；補 `L00011` 測試。 |
| 🟡 應修 | scope.py:87-88 | `passage_scope` 為空集合時一律標「全部系列（通用章）」，也套到 cia402（117 chunk）與 omx-mit（16 chunk）兩本獨立手冊；registry 沒記錄它們適用哪些產品。canopen 通用章同樣受影響：registry 記載這本手冊只支援 DEV、BVP、M0X、OMSX。 | 「BVP 可以用 MIT 模式嗎？」「EV 的 1017h 預設？」：模型看到「適用：全部系列（通用章）」寫出「MIT 模式適用全部系列」或「EV 也適用」；句子沒有數字、引文在段落裡，check 放行。違反「標籤只來自 registry」（spec FT-1 第 3 點）。 | canopen 通用章改標「CANopen 手冊通用章（DEV、BVP、M0X、OMSX）」，清單取自 `product_chapters` 的鍵；cia402、omx-mit 依手冊名標示，不寫「全部系列」。需 Fable 或操作員修改 spec FT-1 範例條文並註明日期。 |

需上機確認：規則 8 加入、段落變長以後，模型抄引文時會不會從 `欄名=值` 或 `[適用：…]` 行抄（C7 只用舊回覆重放）。

審核者自查（CPU／離線）：
- 標籤分布（DEXRAG_MVP=3）：canopen 第 9–10 章 DEV、第 12 章 M0X（對應型號待確認）、第 13 章 BVP、第 14 章 OMSX，其餘通用章，zh／en 一致；各產品手冊標「X 產品手冊」，無空標籤。
- canopen 沒有任何一頁同時有系列章和通用章 chunk；每筆 Lookup 列的頁面上都有 chunk。
- 5226 筆 table 列表頭格數與資料格數全部相同；17 筆表頭含空格、25 筆欄名重複。
- mvp4.check 未改，比對原段落文字；測試確認抄新加的行會得到 quote not in passage。
- S3b：程式碼只剩測試和註解提到；server.py fact 分支與 f84ee3b^ 相比只多 computed 修正；舊 `--upd1 --gpu1 --s3b` 指令被截止時間格式檢查擋下（flow1s2_launch.sh:150）；--dev2 搭配 sealed／gate2／TRUTH1_SEALED 仍拒絕。
- 測試：test_answer1 36 通過、eval.flow1.test_job 37 通過。
- S3b 刪除早於規格寫的「FT-3 合併時」，但預設關、無失敗情境，不列為問題。

未檢查：GPU 上模型實際回覆；FT-2／FT-3（未合併）；eval/facttable1/replay.py 的 C1–C7 計算；docs／reviews 指向 --s3b 的舊文字；/data/*-sealed。
