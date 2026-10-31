# Spot check rms1-cal

Result: 🔴 0 · 🟡 1

Pages checked: 1-5 (all), each compared against the 110 dpi render; p4-f1 also against figs/rms1-cal/p4-f1.png.

Checked and found correct: all cells of the 1.1 parameter table (p2), the step-0 table and the 1.3.1 list (p3), the 8-row debug table (p4, empty remark column), the 1.5 appendix table incl. the wrapped "+ 主馬達粗調 Offset 值" cell (p5); all figure values (p3-f1 defaults 200/6/8000/0, Limit ±256; p4-f1 STOP/0/0/0.56, OK/OK/訊號弱/訊號弱, Pass, Max 170, Min -161; p5-f1 100/500/6/10/10/5, 115200/8/1/None/MODBUS RTU/255). Page 1 title, rev and date match. No value under the wrong row/column, no dropped page content. The ±255 (text) vs ±256 (figure) mismatch is already flagged by the cleaner and is a real source inconsistency, not a transcription error.

## Findings

### 🟡 1. p4-f1: red annotation "同樣效果" loses what it refers to
- Page: 4 (fig p4-f1)
- src.md: bare line `同樣效果` placed after `校正結果`, before the `確認燒錄` dialog text, with no link to either button.
- PDF: red label "同樣效果" with an arrow from the "校正結果燒錄EEP" button to the dialog's "是(Y)" button, i.e. clicking the EEP button has the same effect as clicking 是(Y).
- Impact: a question like "can I burn the result with the 校正結果燒錄EEP button instead of 是(Y)?" has no retrievable evidence; the figure text only shows an orphan phrase. Suggest e.g. `紅色箭頭「同樣效果」: 校正結果燒錄EEP → 是(Y)`.
