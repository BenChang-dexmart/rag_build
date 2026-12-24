# 先問系列：縮小（claude_2 2026-12-24 16:30）

複審 `a05d9af` FAIL，和第一次同一類：等待中的題目遺失。同一類第二次不過 → 不再補詞，把規則反過來。這是最後一次；再因同一類不過，就把 `DEXRAG_S1ASK` 預設改成關，不合併成預設行為。

## 背景
沒寫型號的題先問系列（`infer_scope.s1_ask`），state 是 `{"pending": 原題, "candidates": [系列…, 全部系列(, 都不是)]}`。worktree `C:/data/tmp/dx/sys1/askseries`（分支 `sys-askseries`）。複審的重現腳本與句子：`C:/data/tmp/dx/sys1/tmp-askseries/review-2/`（`talk.py`、`s.json`、`s2.json`、`lost.py`）。

## 目標：一條不變的性質
問了系列之後，原題一直留在 state，直到發生下面三件事之一：
1. 客人給了系列、產品或協定 → 用原題回答（現有 `resolve_followup_question` 的接法）。
2. 客人選「全部系列」→ 原題查全部系列。
3. 那句話自己是一題：有參數或物件編號（`asked.keys`）、有原題沒有的查詢項目（`asked._ITEM`）、或業務詞（`reason.BUSINESS`）。
其他任何一句（不清楚、反問、說明、標籤掉了）都是「還沒選」：第一次再問一次，第二次轉真人，兩次都留著原題。寧可多問一次，不可丟題。

## 改法
- `_series_reply` 不再用 `asked.new_question` 判斷；改用第 3 點那個小判斷（一個函式，只重用現有的表，不加詞）。`resolve_followup_question` 在這個 state 也用同一個判斷，兩處不可各判各的。
- `infer_scope.all_series` 縮成幾行：有「全部／所有／全都／all／every」，先拿掉「不知道／不確定／不清楚／don't know／not sure」之後沒有任何否定（不、沒、別、無、除、not、n't、no、except），不是「全部系列的…」這種自己的問題，也不符合上面第 3 點、沒有點名系列。刪掉 `_KINDS`、`_NOT_ALL`、`_WHICH_ONE`、`_AROUND`、`_REAL_ASK` 等不再用到的正則與 `refuses_all`。讀錯成「全部」的代價只是多查一分鐘、答的還是原題，所以寬一點沒關係；讀不出來就再問一次。
- `desk.front_reply`：問系列的 state 等待中時，每一種前台回覆（謝謝、好、找真人、事故也一樣）都把 state 留著；疑似事故的原題，安全句照留。
- 修 `test_s1_gate.py` 的 `test_both_turns_through_the_service_worker`（假引擎 route 固定是空的，每次都失敗）。
- 測試用性質寫，不列一長串句子：對一組回覆（含複審的句子），每一輪之後 state 的 pending 都是原題，或那句自己是一題；之後回「DEV」與「全部系列」都接回原題。

## 限制
`DEXRAG_S1ASK=0` 要和 master 逐位元組相同；有寫型號或協定的題不變。不改索引、提示詞、手冊、門檻；不為單一題目寫特例；不做簡體。淨行數要比現在少。

## 完成的證據
貼指令與最後一行：`test_s1_gate.py`、`test_ask_model.py`、`test_typo.py`、`test_flow.py`、`demo/test_demo.py`、`test_desk.py`；`lost.py` 的「LOST」為 0（自己是一題的除外，逐句列出）；`review-same/drive.py` 的 first 與 edge：關閉時與 master 相同；50 題重放（`replay50.py`）7 題反問、43 題相同。
