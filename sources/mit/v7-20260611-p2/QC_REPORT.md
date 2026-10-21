# QC report: OMX MIT Mode-v7-20260611.pdf

## 00-whole-document.md (PDF p1-11, sha256 021fa93719f7bc20)

- 1. Markdown 有、PDF 沒有的數值 token（0）：無
- 3. Markdown 有、PDF 沒有的中日韓字元（1）：圖

## 2. PDF 有、Markdown 沒有的文字片段（0）

無

另有 0 個片段的每個詞都在 Markdown 裡、只是換行或欄位順序不同（多半是窄欄表格），由第 4 節人工核對涵蓋。

## 4. 必須人工核對的表格頁（欄位錯位不會被 1–3 抓到）

p2, p4, p5, p6, p7, p8, p9, p11

## 5. 必須人工核對的圖片頁（圖內文字不在文字層；括號內為該頁文字層字數）

無

## 6. 表格列與 PDF 對不上（5；疑似欄位錯位，逐列對 PDF）

- 00-whole-document.md:192 列內容散在不同行：`0x9`
- 00-whole-document.md:193 列內容散在不同行：`0xA`
- 00-whole-document.md:195 列內容散在不同行：`0xC`
- 00-whole-document.md:196 列內容散在不同行：`0xD`
- 00-whole-document.md:265 欄位順序與 PDF 不同：`100`

## 7. 逐頁數值 token：PDF 該頁比 Markdown 對應行多的 token（0）

無

## 8. CONVERSION_LOG 修改後的文字不在 Markdown（0；`pipeline.py update` 會擋）

無

## 9. PDF 沒有的字間空格（10；多為換行殘留，第 3 步 cleaning 處理）

- 00-whole-document.md:254 `預設 值`
- 00-whole-document.md:257 `速比分 母`
- 00-whole-document.md:257 `母 注`
- 00-whole-document.md:257 `減速比 分母`
- 00-whole-document.md:258 `速比分 母`
- 00-whole-document.md:258 `母 注`
- 00-whole-document.md:258 `減速比 分母`
- 00-whole-document.md:259 `後的轉 矩`
- 00-whole-document.md:260 `試時可 以先將`
- 00-whole-document.md:264 `啟保護 其他`

## 10. 不在任何 Markdown 頁範圍內的頁（封面、目錄），Markdown 沒有的文字（0）

無

自動檢查項目數：16。不論是否為 0，第 4、5 節都要人工核對後才能核准。
