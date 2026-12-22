Brief format: /data/Dexmart/rag/docs/CODEX_BRIEF.md
先讀同資料夾 common.md（CONSTRAINTS 與環境事實全部適用）與 14-look.md。

# GOAL
操作員 2026-12-22 選定樣式 C（答案對照手冊），並要求「更改顏色風格」成公司品牌規範。這張單把樣品 C 改成品牌版，還是樣品，不改產品程式。

# FILES
- 起點：/data/tmp/dx/sys1/tmp-look/look-C.html 與 src/。原檔不改，新檔 look-C-brand.html，截圖放 shots/brand/。
- 品牌規範（唯讀）：'/home/ben/下載/Dexmart_Visual Guideline-20239491 (1).pdf'，頁面圖在 /data/tmp/dx/sys1/tmp-look/brand/p-1.png 到 p-9.png（檔名＝PDF 頁序，比頁尾編號多 1）。
- 操作員給的商標：/home/ben/下載/DEXMART-LOGO_BLACK.jpg（沒有 MOTORS/DRIVER 小字的版本）。

規範內容（PM 已讀原頁）
- 顏色只有 #00B4A0（RGB 0,180,160）與 #000000；底色是白與很淺的灰。
- 版面語言：白底、左側淡青到白的水平漸層、青綠細線、青綠標題、黑色內文、大量留白。
- 商標可放在淺灰、黑、淡青漸層、青綠、灰底上；黑底時字與左上弧用白，青綠底時字與左上弧用黑、右下弧用白。四周留白：左右 7.5x、上下 5.5x（x 為字母筆畫寬，見 p-4.png）。比例見 p-3.png。
- 中文：標題思源黑體 Bold、副標 Medium、內文 Light。英文：標題 Gill Sans SemiBold、副標 Regular、內文 Calibri Light。

PM 已定
1. 深藍 #142235 全部移除。左欄與登入頁左側用規範的淡青漸層配黑字，不要整片黑。登入頁左側是品牌區，參考 p-1.png。
2. 白字放青綠底對比只有 2.61，不可用。青綠底一律配黑字（8.04）。青綠文字放白底也是 2.61，只能用在大型裝飾、線條、圖示外框；需要閱讀的文字用黑。若要可讀的深青文字，用品牌色加深且對比至少 4.5，並在 README 註明是衍生色。
3. 主要按鈕（登入、送出）用青綠底黑字；次要按鈕白底黑字青綠框。選取中的對話、目前的引用用青綠線與淡青底標示。
4. 錯誤與警告不能只靠顏色分辨，要有文字；顏色用中性或既有的錯誤色，不要用青綠表示錯誤。
5. 商標用 PDF 裡的向量轉 SVG 內嵌，形狀與操作員給的 JPG 一致；不重畫、不變形、留白照規範。確認不到一致就用 JPG 並說明。
6. 字型：思源黑體在本機是 Noto Sans CJK TC（同一套字）；客戶電腦可能沒有，font-family 要有 Windows、Mac、手機的後備。Gill Sans 與 Calibri 是商用字型，不內嵌，只寫在 font-family。答案與數值用 Regular 以上，不用 Light，投影才看得清楚；註明這點與規範不同。
7. 版面、內容、功能與樣式 C 相同；不加裝飾、不加說明性提示。

# ACCEPTANCE
- 1920×1080 與 390 寬：登入頁（一般與錯誤）、開始畫面、一般回答（開與沒開證據面板）、表格回答、反問、工單表單。自己逐張看過，沒有溢出、重疊、截字。
- 檔案裡找不到 #142235 或其他藍色；列出用到的每個顏色與用途。
- 所有文字對比至少 4.5:1（程式算），焦點框至少 3:1。
- compare-brand.png：左邊原 C，右邊品牌版，登入頁一列、對話頁一列。另有 phone-brand.png。

# CONSTRAINTS
common.md 全部。不改產品程式、不裝套件、不連網。瀏覽器一次只開一個，用完關閉。

# DELIVER
look-C-brand.html、截圖、compare-brand.png、phone-brand.png、README-brand.md（顏色表、字型、與規範不同之處、改成產品要動的行）。
