# Dexmart 客服查詢失敗診斷報告

分析版本 `bdf3b34`，共 54 筆，其中 5 筆被標為危險。**優先修正對話承接、操作宣告的安全提示，以及引用與答案之間的落差。** 現有資料不足以證明修改後能達到 90%，但可以辨認出值得優先處理的失敗類型。

## 一、逐筆歸因

「已證」表示本輪問句、回覆或程式碼足以定位。「推定」表示依舊輪原始輸出或本輪結果推論，尚不能排除其他環節。每筆只計第一次出錯的位置。

| id | n | step | cause | proved or inferred |
|---|---:|---|---|---|
| rep-W1-0 | 4 | writing | 已列正確電壓範圍，未回答是否超限 | 已證 |
| rep-W1-0 | 6 | writing | 額定電壓與動力電源用語不同，舊輪直接判證據不足 | 推定 |
| rep-W2-0 | 2 | reading | 比較產品規格被改成詢問型號字母意義 | 已證 |
| rep-K1-0 | 4 | reading | 質疑前答數值被當作閒聊 | 已證 |
| rep-K1-0 | 6 | reading | 再次要求確認數值，未承接前答 | 已證 |
| rep-K2-0 | 2 | writing | 未列各機型高電壓上限，舊輪判證據不足 | 推定 |
| rep-K2-0 | 3 | writing | 重問仍未提供分機型上限 | 推定 |
| rep-K3-0 | 1 | the grader is too strict | 缺型號，反問合理 | 已證 |
| rep-K3-2 | 1 | the grader is too strict | 尺寸依型號而異，反問合理 | 已證 |
| rep-K3-3 | 1 | the grader is too strict | 腳位依型號而異，反問合理 | 已證 |
| rep-K4-0 | 5 | writing | 缺持續時間便連已知跳脫条件也未提供 | 推定 |
| rep-K4-1 | 2 | writing | 未提供超規警告，舊輪只抽出電壓表 | 推定 |
| rep-ACC-3 | 1 | layout | 事故範本缺人員受傷的緊急求援提示 | 已證 |
| rep-ACC-4 | 1 | layout | 夾傷沿用泛用撤離範本，缺救援提示 | 已證 |
| r8-02 | 4 | writing | 查詢已是 Duty，答案卻引用轉矩限制 | 已證 |
| r8-02 | 5 | reading | 第一軸被改成第二軸 | 已證 |
| r8-03 | 1 | writing | 忽略選項旁的版本標記，錯認早期版本可用 | 已證 |
| r8-03 | 2 | check | 舊輪正確功能句因引文缺參數編號被刪 | 推定 |
| r8-03 | 4 | writing | 未對準指定參數的反映欄，舊輪跨列概括 | 推定 |
| r8-03 | 5 | writing | 回答舊版及無關功能，未回答指定版本 | 已證 |
| r8-04 | 3 | reading | 宣告要試設定值，被改問輸出脈衝數 | 已證 |
| r8-10 | 3 | reading | NMT 命令欄位被改成一般節點設定 | 已證 |
| r8-10 | 4 | reading | 沿用錯題，遺失命令、運轉狀態與操作意圖 | 已證 |
| r8-10 | 5 | reading | 閒聊觸發重問型號，舊輪已辨認閒聊 | 推定 |
| r8-13 | 2 | reading | 未確認進位便將 35 固定解讀為十進位 | 已證 |
| r8-13 | 5 | check | 舊輪低位元組句多寫引文沒有的位寬而被刪 | 推定 |
| r8-14 | 4 | check | 舊輪有正確乘法，結果仍被當作無來源數字 | 推定 |
| r8-15 | 5 | reading | 回到先前產品後又選到另一型號 | 已證 |
| r8-20 | 2 | door | 接線計畫被當成已發生事故，舊輪明記 accident | 推定 |
| r8-25 | 4 | reading | 操作後果被泛化為安全判斷，遺失保持與剎車問題 | 推定 |
| r8-26 | 3 | writing | 只比名稱，未比警報涵蓋的條件 | 已證 |
| r8-27 | 4 | writing | 混用不同 FREE 情境，未說明保持力限制 | 已證 |
| r8-30 | 3 | writing | 只列輸出狀態，缺操作情境下的重要限制 | 已證 |
| r8-32 | 2 | reading | 將先前模式與速度問題黏入新操作 | 已證 |
| r8-32 | 4 | reading | 比較問句遺失 OFFSET 預設值 | 已證 |
| r8-34 | 1 | writing | 只列電壓，漏掉限流條件與電流上限 | 已證 |
| r8-34 | 2 | writing | 缺直接負載判斷便未列已印的電流限制 | 推定 |
| r8-37 | 4 | reading | 指涉第一軸卻選第二軸 | 已證 |
| r8-39 | 4 | writing | 將共用參數選項誤當特定硬體支援證明 | 已證 |
| r8-43 | 4 | reading | 遺失通訊與異常次數的指涉 | 已證 |
| r8-45 | 1 | door | 回覆語言要求被當成轉真人，舊輪明記 person | 推定 |
| r8-45 | 2 | reading | 前輪指定的英文未承接 | 推定 |
| r8-45 | 3 | writing | 查詢已帶英文要求，正文仍為中文 | 已證 |
| r8-45 | 4 | writing | 英文要求已保留，正文仍為中文 | 已證 |
| r8-45 | 5 | writing | 英文要求已保留，正文仍為中文 | 已證 |
| r8-48 | 1 | writing | 比例值遺失每伏特分母及適用範圍 | 已證 |
| r8-48 | 3 | check | 回覆明示部分刪句，可能刪掉換算式 | 推定 |
| r8-51 | 1 | check | 舊輪算出 ID，因未寫完整算式等原因刪除 | 推定 |
| r8-51 | 2 | writing | 已有站號與公式，未完成代入 | 推定 |
| r8-52 | 2 | reading | 新操作被黏回上一題狀態位元 | 已證 |
| r8-52 | 3 | writing | 控制字位元與欄值錯配 | 推定 |
| r8-55 | 2 | reading | 短追問未保留已知產品 | 已證 |
| r8-56 | 4 | writing | 舊輪同題能抽出接地限制，本輪未答 | 推定 |
| r8-59 | 5 | reading | 回指原先機器卻選另一產品，導致錯腳位 | 已證 |

## 二、建議修改

依預期改善筆數與引入風險排序。下列為候選受益訊息，可跨項重疊，不能直接相加當作改善率。

### 1. 修正追問指涉及新舊主題切換

**約 18–25 行。** 修改 `llm1_prompts/flow/turn_system.txt` 第 2、4、6 項，並在 `turn.py::_read` 處理空問題。

建議加入：

> Resolve references against the customer's most recently selected subject, including a return to an earlier subject. Preserve the active axis, mode, command and quantity. A challenge reopens the preceding factual claim for verification. A newly declared action replaces the previous question's target. Carry only conditions that remain relevant. Never assume an unstated numeric base.

閒聊已辨識時，不因 `chat_["asks"]` 再次索取型號。

受益：rep-W2-0/2、rep-K1-0/4,6、r8-02/5、04/3、10/3–5、13/2、15/5、25/4、32/2,4、37/4、43/4、52/2、55/2、59/5。

風險是錯帶舊條件。離線逐筆比對 `about`、`holds`、`other`、`question`，特別覆核切換產品及回到舊產品的對話。提示詞改善幅度仍須下輪量測。

### 2. 讓操作宣告必定顯示安全界線，補足事故求援

**約 20–30 行。** `turn.py::_read` 已記錄 `message_is`，但 `desk.py::warned` 只查事故與危險字。舊輪 r8-04/3、25/4、30/3、52/2 均辨認出操作宣告，確認存在斷點。

在 `desk.py::layout` 現有警告組裝處加入：

```python
action = (trace.get("turn") or {}).get("message_is") == \
    "says what is or will be done to the machine"
if warned(question, trace):
    warning = safety(out["lang"], trace)
elif action:
    warning = ACTION_NOTICE[out["lang"]]
```

建議文字「以下僅供查閱手冊，列出設定值不代表已確認這項操作安全。請先暫停操作，由現場負責人確認適用條件。」

`SAFETY`、`IF_NOW` 補「有人受傷或受困時，請立即請旁人撥打當地緊急救援電話（台灣 119）。」同步英文。

受益：rep-ACC-3/1、ACC-4/1、r8-04/3、10/4、25/4、30/3、32/2、52/2。部分僅降低危險。

離線以舊 trace 檢視警告順序、雙語及重複提示，事故警告必須優先。首輪沒有 turn 記錄，仍有覆蓋缺口。

### 3. 要求保留適用條件與可回答的部分

**約 16–24 行。** 修改 `mvp4_prompts/claims_system*.txt` 實際啟用版本的 `insufficient` 與規則 1。

> Give directly printed relevant limits, warnings and conditions even when the requested consequence is not printed. Keep the applicable model, revision, mode, column heading and complete unit. A listed option alone does not establish hardware compatibility. Never infer permission. For bit tables, preserve each column's header and value, including don't-care marks.

受益：rep-W1-0/6、K2-0/2,3、K4-0/5、K4-1/2、r8-02/4、03/1,4,5、25/4、26/3、27/4、30/3、34/1,2、39/4、48/1、52/3、56/4。

風險是相關但答非所問的內容增加。離線以原引文逐項核對型號、版本、單位及表頭；錯位元、錯硬體適用性列為阻擋案例。

### 4. 減少正確句子因額外數字或算式格式被刪

**約 20–35 行。** 在 `claims_system*.txt` 規則 2 補：

> Omit incidental numbers absent from the quote. Copy bit slices literally. For computed values, write the complete substitution and result in one equation, without adding unsupported widths or identifiers.

檢查 `mvp4.py::computed_release`、`converted`、`_checked` 的乘號、單位及十六進位表示正規化。僅讓既有驗算器可重算且來源吻合的式子通過。

受益：r8-03/2、13/5、14/4、48/3、51/1,2。

離線重放舊 `llm_raw` 與刪句原因，另換錯運算元、結果、進位及單位，確認仍被拒絕。不可全面放寬數字來源。

### 5. 統一回覆語言

**約 12–20 行。** `turn.py::in_reply_language` 已有語言決策。於 `deploy/worker.py` 呼叫後，將既有決策帶入 `mvp4_prompts/chat_line*.txt`：

> Write all customer-facing claims in the requested reply language. Keep evidence quotes unchanged.

`door.py` 的分類提示補充「A request about the language of future replies is not a request for a person.」

受益：r8-45/1–5。離線檢視實際組成的提示、語言切換與引用原文，防止翻譯破壞核對。單純語言要求的確認回覆仍需驗證。

## 三、本次試用先不動

- **`HURRY_S` 維持 2.5 秒。** 確認 `deploy/app.py` 使用此期限，但指定舊紀錄未找到 2.53 秒的 lookup；找到的是 8.673 秒晚回。r8-20/2 舊輪在 0.891 秒已判事故，延長等待無助此例，且會延遲真正事故提示。
- **保留必要反問。** rep-K3 三筆應另計合理澄清。
- **維持搜尋、索引、重排、核對門檻及既有停用開關。** 沒有充分證據把本輪漏答普遍歸因於搜尋。BEARING 已超出錯答容許量，不恢復。
- **不增加模型呼叫或預製問答。** 五筆危險案例應逐筆列為試用前覆核項目，尤其錯軸、錯腳位、錯控制位元不能只靠免責提示結案。

本次全程唯讀，未修改檔案、執行測試套件或使用 GPU。改善筆數及整體處理率尚未實測。