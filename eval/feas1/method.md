## 四格定義與限制

V1 使用 run2 fact.trace.chunk_ids，包括 L 編號表列。只按系列篩選，未按題目鍵縮小範圍，故無鍵欄為零。任何無關表的同角色欄都會參與競爭。零覆蓋表示沒有整批一致，不能據此推斷模型逐列閱讀的正確率。

V2 對 lookup_v3.keys(question) 取聯集，從現行 chunk 表列的首格、識別欄與表頭鍵找紀錄。比對版本字母、參數明示等式、子索引與數字列條件。不換算 ON/OFF，不推斷跨欄條件，不補中文「到」的中間鍵。無鍵時分支不執行。未回退 V1。

順序為無鍵、無紀錄（無可定位 gold 目標欄，含非表、角色缺席及只命中錯列）、覆蓋、其餘多值未決。多值未決含單一不符。角色依上表順序取第一個命中，無該角色表頭即未載明。無角色時用答案鍵 column 原文評分，仍缺欄名時逐格檢查每列。每個候選目標皆須含完整答案且不含 trap 或 distractor。值只整理空白與換行，限制英數及小數邊界，不換單位。多格組合答案不拆分。

rowq、list 用原 regex，其他 gold 以文件、頁及引文連續文字定位。overlap 全組沒有 answer_value，與其他缺值題一樣，須所有 gold 引文均定位且每個候選對應 gold 才算整列代理。空 gold 不計覆蓋。負題能否正確拒答另計。系列誤刪以任一已定位 gold 引文篩後失去全部副本計。未匹配的列無法證明安全。

依 DEXRAG_MVP=3 的 Analyzer(DEFAULT).route，協定目的地 canopen、cia402、omx 不作產品家族限制。CANopen 只按 registry product_chapters 對頂層章節，無家族對應或空路由保留。格內註記不執行排除。因此三題 B 的樂觀抵扣都需要讀者遵守註記。版本欄位也無法保證撥法讀對。

現行 1842 段的管線表配回 src 同表頭同列，唯一匹配時取頁及標題，否則保留段頁區間。合併格只向下填連續前導空標籤，其他空格無合併資訊不填。跨段未唯一對齊、L 合併列、OCR、清理差異與非表正文會限制定位。PDF 抽核限現行目錄 DEV p4、RMS1 p5、OMJ1E p7、CANopen 英 p65–70／中 p72、BVP COM 英 p22，未逐格驗證全庫。

## 重現與測試

在 feas1 根目錄使用系統已安裝的 pytest，指定 venv 本身缺此模組。

    export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/usr/lib/python3/dist-packages
    DEXRAG_MVP=3 /data/Dexmart/rag/.venv/bin/python -m eval.feas1.measure
    /data/Dexmart/rag/.venv/bin/python -m pytest eval/feas1 -q -p no:cacheprovider

先寫測試時缺 measure，完成後 9 項通過。非 deploy 使用 -p no:cacheprovider --ignore=deploy --ignore=test_reason1.py --ignore-glob='*deploy*' -q --tb=no。避開受限 sheet，前後均在收集階段中止，以下 15 項相同，未取得全套執行結果。

archive/Generation-1/test_sealed_guards.py、archive/eval/test_rag.py、eval/facttable1/test_ft2.py、eval/flow1/test_flow1.py、eval/run2/test_assemble.py、eval/run2/test_s5.py、eval/run3/test_assemble3.py、test_answer1.py、test_oneseries.py、test_rownum.py、test_rowprint.py、test_rowprint_server.py、test_s1_gate.py、test_s1_same.py、test_truth_check.py。
