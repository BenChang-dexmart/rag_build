# Select-3 程式審核（reviewer，Opus medium，2026-11-24；審 f916d33、d6bdc96、4e58449，文件 b64b8a5、3025e3b）

結論：有阻擋問題

離線驗證（mock/offline，不是 GPU）：`DEXRAG_MVP=3 python3 -m unittest test_reason1` OK、`spec_v3.test()` 通過；失敗情境都是用 stub LLM（entails 固定回 yes 或 no）呼叫 `reason.selection` 或 `flow.ask` 實際跑出來的；舊版用 `git show f916d33^:reason.py` 放進 scratchpad 跑來對照。

| 嚴重度 | 位置 | 問題 | 失敗情境 | 建議 |
|---|---|---|---|---|
| 🔴 必修 | reason.py:512-518（`selection_conditions` 逐子句迴圈）、reason.py:415（`_numeric_condition`） | STO 從 `UNSUPPORTED_ATTR` 移除改成表格條件後，同一子句裡的電壓數字仍被當成驅動器供電電壓條件：STO 的輸入電壓被拿去和動力電源範圍比對，寫成肯定或否定的事實。 | (1)「哪個型號的 STO 是 5~30VDC？」解析成 `supply_voltage contains 5–30`＋`sto`，回 status=answer「規格表沒有比對到符合條件的型號」並列 AFS「不符合」；但 BVP（bvp-ss-en p1「STO1, STO2, 5 to 30V PNP input」）、M1（m1-ss p2「5~30VDC」）、RMS1（rms1-ss-en p2「STO1、STO2 (5~30VDC)」）都印了此值，屬錯誤的「沒有符合」（FN／R4）。(2)「哪些型號的 STO 輸入可以用 24V？」把 DEV 列為符合，證據是動力電源「24VDC ~ 70VDC」；DEV 的 STO 腳位表（dev-ss p3）沒有印電壓，屬 R1；EV 被列「不符合」。舊版 (1) 回 final 轉人工，這是 d6bdc96 帶進的退步。 | 子句命中 `BOOL_FIELDS` 屬性詞時，同子句的 V／A 數字放進 `unparsed`（轉人工），不算 `supply_voltage`；加上兩題回歸測試。 |
| 🔴 必修 | reason.py:450（`selection_request`）、:713、:775；配合 flow.py:119 | 帶「哪個型號」的事實題被認成選型請求，選型步驟的非回答變 `final`，`flow.ask` 第 13 條不再保留 fact 路線已驗證的答案；原 :713 的保護被 `not asked` 跳過。 | 實跑 `flow.ask`，fact=answer（附引文），`ctl={"next":"selection"}`：(a)「BVP 驅動器的 STO 要怎麼接線？哪個型號有這個端子？」固定得 abstain、final=True「規格表沒有比對到「要怎麼接線」這個條件」，fact 的接線答案被換掉；舊版非最終、fact 答案留下。(b)「OMS2 哪個型號的額定電流是 30A？」entails=no：新的 `"unverified"` final 取代 fact 答案；舊版非最終。Select-2 核准的 final 優先只涵蓋規格表無法檢查的條件。dev 437 題重播中被攔下的列沒有 fact_status=answer，所以目前沒在 dev 出現，但違反 flow.py 第 10 條與操作員「查資料第一」。 | 擇一：(1) final 轉人工只在 fact 回覆不是 `answer` 時優先；(2) `"unverified"` 不設 final，且 `unparsed` 只剩問句片語時維持非最終。都要加 fact=answer 的 flow 層測試。 |
| 🟢 可選 | reason.py:415 附近 `length` 分支 | 子句有「尺寸／外形」時，任何 mm 數字都當最長邊上限。 | 「尺寸方面寬度不超過 80 mm 的型號？」：M1 外形 90×75×30，寬度可能 75，卻因最長邊 90 列為不符合。 | 數字前是寬／高／厚／長等單一維度詞時放進 unparsed。 |

## 沒有發現問題的部分

- (3) spec_v3 規則：是／否欄位（印 X 不符合；同型號同時印有和 X 不判定，如 AFS U500RA；無紀錄未知）、轉速（預設範圍未涵蓋時不判定；「4000 rpm 以上」回 UNCONFIRMED）、外形（「<」紀錄只用於 at_most）、「不要雙驅的型號有哪些？」端到端不 crash，回 UNCONFIRMED。
- (4) 抽查約 12 筆對 `corpus_v3/src`，型號、值、頁碼都正確（AFS p1–p3，其中 p3 速度欄以 pdftotext 核對 PDF；EV zh p2；DEV p1–p3；M1 p1–p2；BVP en p1–p2；OMS1 p4、OMS2 p5 STO1-IN；OMJ1E p1、p3；RMS1 p1–p3）。AFSDR-U1K0RAE p1 那列有 [手冊不一致] 標註，未寫入，維持未知。
- (5) 新增程式碼沒有題號或型號特例；`attrs.jsonl` 依型號列出是資料。
- (6) `index/spec_v3.jsonl` sha256 實測 `8fed63a587196d8ddf92d5238fc7901cdaf0c2afb469b5dd11f511b46b26fc68`，與報告一致；`index/` 已 gitignore；舊雜湊 `fb4b8c4f` 只在 docs／briefs 紀錄中，沒有程式或 manifest 釘住。

需上機確認：GPU 開發場 2 有 7 題（ds-001、018、021、023、025、027、029）entails 拒絕全部引文，新版預期變 final 轉人工、不會答對；流程控制器遇到「哪個型號＋怎麼做」混合題會不會選 selection。

未檢查：GPU 真實執行；`graph_r.py` 用新 spec_v3 重建 graph；舊 GPU pack 帶舊 spec_v3（新條件落到欄位不存在而轉人工，安全）；`eval/sel/replay_flow.py` 與 `eval/sel/out/select3*` 逐列正確性；其餘 35 筆 attrs；封存題。
