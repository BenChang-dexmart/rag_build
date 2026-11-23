# Truth-1 卡關裁定（fable-planner，2026-11-23 晚）

依 `reviews/2026-11-23-fable-Truth1-spec.md` 的停損條款：T7 規則 (i) 兩次不過。證據自己讀：`docs/briefs/2026-11-23/{truth1_t7,truth1_t8,gpu2}.result.md`、`gpu_job/truth1/out/truth1/verdicts.jsonl`（v1）、`gpu_job/truth1t8/out/truth1/verdicts.jsonl`（v2）、`gpu_job/truth1t8/t7report/report.json`、`eval/truth1/dev_input.jsonl`（335 條 claim）、`gpu_job/truth1/out/matrix.jsonl`（rd-023 現況）、`gpu_job/truth1/judge/J1.jsonl`／`J2.jsonl` 與 `gpu_job/flow1/judge/`（rd-023 兩輪評審）、`truth_check.py`、`llm1_prompts/truth/verify.txt`／`verify.v1.txt`、`docs/sealed-miss-classes-2026-11-23.md`（只有計數）。沒讀任何封存題文字。不改門檻、通過規則、封存題用法。

## 結論

**選第三條：Truth-1 以「量測完成、未採用」結案，開關維持關，Gate-2 不帶它；不做「確定性名稱核對」，也不改生成提示詞。** 理由三點：

1. **儀器比訊號還粗。** 同一個 27B int4 模型、temperature 0，只改提示詞一次，335 條判決就變了 27 條（8 %）：partial→yes 21、yes→partial 2、partial→no 2、no→yes 1，而要抓的訊號只有 1 條（rd-023#2），它本身也跟著翻（v1 partial → v2 yes）。答對回覆裡被標 partial 的比例 v1 29.9 %、v2 23.6 %；v2 新增的 2 條 no（rd-016#2、#3）引文明寫「驅動器收到 41h 的 FC 後…將以 42h 的 FC 應答」，判 no 是判官錯。這不是提示詞還差一句，是這個模型分不出「換句話說」與「多說一件事」。第三版提示詞沒有理由會不同。
2. **它要修的題已經不存在於開發題。** GPU 第 2 場（Truth-1 關）rd-023 回覆正文已不含 02-01 那句（`fact.claims` 第 2 條還在，但推理路線沒有重印），兩位盲評都判 correct、事實錯誤 0。開發題情境組確認事實錯誤已是 0／129。封存失敗分類裡 Truth-1 的類別 (d)「推論寫成事實」是 **0 題**；確定能碰到的只剩 q6h3-037（hw1，舊語料）1 題。
3. **採用的代價壓過收益，而且 11/26 前補不回來。** 就算 T8 用 lenient，答對回覆有 23–30 % 的 claim 會被改印成「推論」行：約三分之一的回覆正文改變、全部要重評，T8 退回條件 (a) 幾乎必中；11/25 那場 GPU 已排舊封存組回歸＋安裝演練，沒有第二場可修。操作員 11-23：「能 20 分鐘做完就不要花 4 小時」。

兩個備案為什麼不選：
- **確定性名稱核對（同語言）**：離線估算（335 條 claim 裡含 `nn-nn` 參數編號的 77 條；編號在引文內、編號後的名稱不在引文的 28 條），真陽性只有 rd-023#2 一條，其餘 27 條是「設為」「is set to」這類動詞，要做到不誤擋得接參數對照表（lookup 5281 筆）逐文件核對——半天工作、Gate-2 前零題可驗證。而且兩位評審判 rd-023 錯的理由是「手冊沒把 02-01 和警報 12 連在一起」（連結錯），不是名稱錯；名稱核對只碰得到這題的表面形式，是對著可見的開發題修。
- **生成提示詞加規則**（`mvp4_prompts/claims_system.txt`）：改生成端 221 則查資料回覆全部可能變文字，需要整場重評；上一份裁定凍結它的理由（dev150 與封存基準失去可比性）仍成立，而現在又少了一場 GPU。

## 證據（可查）

- 判決變動：v1→v2 轉移矩陣（自算）yes→yes 231、partial→partial 77、partial→yes 21、yes→partial 2、partial→no 2、no→no 1、no→yes 1。
- 規則結果：v1 (i) 過（partial）、(ii) no 2、(iii) strict 61 題變拒答、(iv) 29.9 %；v2 (i) 不過（yes）、(ii) no 3（rd-013#3、rd-016#2、rd-016#3）、(iii) strict 50 題、lenient 0、(iv) 23.6 %（`gpu_job/truth1t8/t7report/report.json` rules）。
- rd-023 現況：`gpu_job/truth1/out/matrix.jsonl` step flow，`reply.reply` 不含「02-01」；`gpu_job/truth1/judge/J1.jsonl`／`J2.jsonl` 兩位 correct、`fe_type: none`。11-11 兩輪（`gpu_job/flow1/judge/`）四列都是 `inference_as_fact`，理由一致指向「02-01 是命令速度上限，手冊沒連到警報 12」。
- 封存分類（`docs/sealed-miss-classes-2026-11-23.md`）：情境題 19 題未通過裡 (d) 推論寫成事實 0、(e) 手冊沒寫卻回答 1、(a) 沒答／反問 8、(b) 型號對應 5；事實題沒答 13 題全是產品辨識／反問（e1 5、e2 3、e3 4、d 1）。Truth-1 不碰其中任何一類。
- 程式：`truth_check.gate` 在 `DEXRAG_TRUTH1` 未設時原樣回傳；T6 已規定開關關時四個測試檔不改預期值全過（GPU 第 2 場 commit a2a04da 即以關的狀態跑）。

## 下一步（誰、做什麼、怎麼量、何時改變方向）

- **PM（claude_2，文件，約 20 分鐘）**：
  1. `docs/TASKS.md`：Truth-1 改為 `- [x] … 2026-11-23 量測完成、未採用`，縮排寫 T7／T7' 數字與本裁定路徑；明早待辦刪「Truth-1 下一步」。
  2. `docs/MILESTONES.md` Truth-1 加 Result 段（claude_2 可直接更新）：實作完成（`truth_check.py`、T2–T4、T6 通過）、T7 兩版數字、停損觸發、未採用、開關預設關；寫明「rd-023 現在 correct 不是 Truth-1 修的，且 `fact.claims` 仍含 02-01 那條」。
  3. `docs/PLAN-golive-2026-11-23.md` 階段 1 列註「量測完成、未採用（11-23）」；11/25 GPU 第 3 場內容刪 T8，只剩合併版開發題回歸＋舊封存組回歸＋安裝演練。
  4. Cloud-Trial-1 的 `ct_fields.md`／安裝文件：`DEXRAG_TRUTH1`、`DEXRAG_TRUTH1_RULE` 不設；release 不帶這兩個變數。
  5. 11/24 的開發人力全部轉到 PLAN 取捨順序的下一項：安裝包與使用量紀錄（CT-c）、Select-1 資料修正、封存答案鍵對齊。
- **haiku-worker（5 分鐘）**：本機 CPU 以 `DEXRAG_TRUTH1` 未設跑一次 `test_truth_check.py`、`test_mvp4.py`、`test_reason1.py`、`test_flow.py`、`demo/test_demo.py`，把通過數記進 TASKS（確認合併版關閉狀態乾淨，之後不再動 Truth-1 檔案）。
- **不做**：第三版提示詞、封存側 T7、T8、名稱核對程式；`verify.txt`（v2）與 `verify.v1.txt` 留在 repo 當紀錄，不再修改。
- **怎麼量（Gate-2）**：兩位 `sealed-judge` 的 `fe_type` 本來就有 `inference_as_fact`；報告把它與其他類別分開計數（事實題、簡單推論各一欄）。這就是 Truth-1 類別在 Gate-2 的量測。
- **何時改變方向**：
  - Gate-2 兩位都標 `inference_as_fact` 的題 ≥ 1（簡單推論組門檻是確認錯誤 0，所以這同時是未達門檻）→ 不在 11/26 前補救（沒有可驗證的修法），照實報告差距，由操作員決定是否以內部試用起步（PLAN 已寫）；11/27 後第一項品質工作改為「Truth-2」，前提是換判官（正式主機預算內更強的本地模型，與 Reason-R 實驗合併量測），再用 `eval/truth1/dev_input.jsonl` 335 條＋v1／v2 判決當離線基準先在 CPU 比對，判官對答對回覆的 no ≤ 2、partial ≤ 5 % 才上線。
  - 11/25 合併版回歸若 rd-023 又印出 02-01 那句（推理路線重印），記錄、不開 Truth-1（v2 判它 yes，開了也擋不住；v1 會把 30 % 答對 claim 改成推論行）。

## 規格修改（Fable 2026-11-23；非門檻）

- **Truth-1 T8／T9（刪）**：T8 不跑、T9 不做；階段以 T7 結果結案。理由：停損條款已觸發；兩版判官對答對回覆的 partial 23–30 %，任何狀態規則下採用都會改動約三分之一回覆文字，11/26 前無法重評。
- **Truth-1 T3 開關預設（改）**：「T8 過關後合併版預設開」改為「預設關，release 不設 `DEXRAG_TRUTH1`；程式保留，只由測試用假 LLM 覆蓋」。理由：未採用。
- **Truth-1 提示詞修訂上限（維持）**：v2 是唯一一次，不開第三版；`verify.v1.txt`、`verify.txt` 凍結。理由：同一模型兩版翻動 8 % 判決，再調是對著 dev 擬合。
- **Gate-2 報告（加一句，不改計分）**：報告列「Truth-1：已實作、量測完成、未採用（開關關）；T7 v1／v2 數字；Gate-2 的 `inference_as_fact` 計數（事實題／簡單推論分列）」。理由：操作員排序「不講錯」第一，報告要讓他看到這類錯誤在新題上實際出現幾次，以及我們沒有用自動核對去擋。
- **11/25 GPU 第 3 場（改內容）**：刪 T8 兩列；只跑合併版開發題回歸、舊封存組回歸、安裝演練。理由：省時間給安裝演練。
- **PLAN 階段 1 完成條件（註記）**：「rd-023、q6h3-037 兩題修好」改為「rd-023 於 11-23 第 2 場已 correct（非 Truth-1 所致，`fact.claims` 仍含該句）；q6h3-037 未量」。理由：照實記錄。

## 對 Gate-2 計分與報告的影響

- 計分不變（事實題 ≥95 % 回答、≤0.5 % 錯、高風險 0；簡單推論 ≥85 %、確認事實錯誤 0；進階推論另列）。量到的是 `DEXRAG_TRUTH1` 未設的系統，與 11/25 回歸同一個設定。
- T8 原本要加給評審的那條「標明推論的行，與手冊矛盾才算事實錯誤」：推理路線本來就會印「Inference: because [1] + Principle 1 → …」這種標明推論的行（rd-023 第 2 場回覆即是），所以這條評分規則在 Gate-2 仍然需要，由 claude_2 依 11-23 授權定案並寫進 sealed-judge 的 brief；它與 Truth-1 開不開無關。
- 報告照實寫：「推論寫成事實」這一類在 Gate-2 只靠兩位評審抓，沒有自動核對；開發題上此類錯誤現為 0，封存舊題分類此類為 0；Truth-1 的 LLM 核對因判官不穩（8 % 判決隨提示詞翻動、答對回覆 23–30 % 被標推論）未採用。

## 要操作員決定的事

1. **知悉（不需動作）**：Truth-1 停在「量測完成、未採用」，Gate-2 不帶它；若你仍要它在 Gate-2 開著，代價是約三分之一回覆多一行「推論」標示、沒有時間重評，請明說。
2. **11/27 之後**：是否核准「Truth-2 換判官」列入試用期間計畫（本地模型、正式主機預算內，與 Reason-R 實驗同一場量；不花雲端模型、不送資料出去）。現在不花錢、不佔 11/26 前的時間。
3. **評分規則提醒**（已授權 claude_2，只請你知道）：標明「推論」的行與手冊矛盾才算事實錯誤；未標明的推論寫成事實仍算錯。Gate-2 兩位 sealed-judge 都照這條判。
