# Select-3 程式審核追蹤（reviewer，Opus，2026-11-24；審 9feb5c2，對照 `reviews/2026-11-24-Select3-code.md`）

結論：可以合併

離線驗證（mock/offline，不是 GPU）：`DEXRAG_MVP=3 python3 -m unittest test_reason1 test_flow` 132 項 OK；上輪失敗情境以 stub LLM（entails 固定 yes／no）重跑 `reason.selection_conditions`、`reason.selection`、`flow.ask`；對照組為 `git show 9feb5c2^:reason.py` 搭配目前 `flow.py`。

| 嚴重度 | 位置 | 問題 | 失敗情境 | 建議 |
|---|---|---|---|---|
| 🔴 上輪 1 | reason.py:506-521 | 已修正 | 「哪個型號的 STO 是 5~30VDC？」「哪些型號的 STO 輸入可以用 24V？」「STO 用 24V 的型號有哪些？」解析成 `sto`、電壓進 unparsed，abstain、final=True，不再說「沒有符合」，也不再以 DEV 動力電源列為符合。電壓在另一子句時照舊讀供電電壓：「48V 直流、要有 STO」→ supply_voltage＋sto；「有位置控制、24V」→ position_control＋supply_voltage。 | — |
| 🔴 上輪 2 | flow.py:119-120 | 已修正 | fact=answer、ctl=selection、entails=no 時，接線題、「OMS2 哪個型號的額定電流是 30A？」、STO 5~30VDC 題都保留 fact 答案（reason「fact reply kept」）；fact 為反問或拒答時最終轉人工照舊取代。與 Flow-1 第 13 條原文一致。 | — |
| 🟢 上輪 | reason.py:433 | 已修正 | 「尺寸方面寬度不超過 80 mm」「外形尺寸高度不超過 40 mm」不再讀成 `size_mm`；「外形尺寸不超過 80 mm」「尺寸最大不超過 100 mm」照舊 at_most。 | — |

本輪沒有新的 🔴。

觀察（追蹤輪不列等級，留給 PM）：
- `own` 判斷以整個子句為範圍，同子句的供電電壓也被當屬性輸入而最終轉人工：「支援 STO 的 48V 直流驅動器有哪些？」「48V 有 STO 的驅動器有哪些？」修正前能正確作答，現在轉人工（reason.py:509、515）。方向是轉人工、不會講錯；fact 已作答時仍保留。437 題開發題解析無變動。
- `QUESTION_FRAME` 加入「怎麼」後，「BVP 驅動器的 STO 要怎麼接線？哪個型號有這個端子？」在 entails=yes 時選型作答，型號清單取代 fact 的接線答案；修正前保留 fact。依 Flow-1 第 9、13 條不違反文件，但客戶看到的回覆沒回答「怎麼接線」。

ds-024（select3.result.md 第 9 節）：以 `eval/sel/out/select3r.replay.no.json` 核對，entails=no 時保留的 fact 回覆為「EVDR-N045CQ 是 48 VDC 的一般機種（霍爾回授）。」本身正確、非事實錯誤，但沒回答「有哪些型號」且列的是要排除的型號；只在 entails 拒絕全部引文時出現。

需上機確認：流程控制器遇「哪個型號＋怎麼做」混合題是否選 selection；GPU 上 entails 拒絕全部引文的頻率。

未檢查：GPU 真實執行；`eval/sel/out/select3r.*` 逐列（只看 ds-024）；`score_sel` 未重跑；`replay_flow.py`；CPU 全套 294 項（只跑 test_reason1、test_flow）；封存題。
