# Fact-Table-1 程式審核 第二輪（reviewer，Opus low；commit 8cc5acb）

結論：可以合併

範圍：scope.py（label 空範圍分支、_registry、shared_name）、test_answer1.py（FactTable1Labels）、series_check.py 搬回 eval/facttable1/。對應前一輪 reviews/2026-11-24-FactTable1-code.md 的 🟡 2，規格依據 docs/briefs/2026-11-24/fable-facttable1-decision.md 第 3.4 節。

## 前一輪 🟡 2：通用段落標成「全部系列」
已修好。
- canopen 通用章：「CANopen 手冊通用章（DEV、BVP、M0X、OMSX）」。CANopen 取自 registry 的 canopen.aliases[0]，括號內系列取自 canopen.product_chapters 的鍵（scope._chapters()），沒有寫死。
- cia402：registry 標 kind=protocol、aliases[0]=「CiA 402」，標成「CiA 402 協定手冊」，不寫適用系列。
- omx-mit：registry 的 omx 條目 aliases 含「OMX Series」「MIT Mode」，source 是「OMX_MIT_Mode v10.1」，沒有標 kind，依決策 3.4 標成「OMX 產品手冊」。標籤只說手冊屬於 OMX 系列，沒說適用其他系列；寫「MIT 模式手冊」會更精確，但那要改規格，不屬於程式問題。
- 家族查不到的文件只寫手冊標題，不寫「全部系列」。

## 測試
test_ft1_general_labels_never_say_every_series 掃過所有空範圍段落，檢查 cia402、omx-mit、canopen-zh、canopen-en 標籤，確認沒有任何標籤含「全部系列」。DEXRAG_MVP=3 `pytest test_answer1.py -k FactTable1Labels` 4 passed（CPU 離線）。series_check.py 搬回原位，內容相似度 100%。

## 問題
沒發現問題

未檢查：C1、C7 完整重跑數字（只看 commit 訊息）；模型看到新標籤後的實際回覆；facttable1.result.md 與 c1.out、c7_labels.out 內容；/data/*-sealed 依指示沒讀。
