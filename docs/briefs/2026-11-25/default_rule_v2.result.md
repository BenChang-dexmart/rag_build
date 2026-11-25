# (b)「預設有據」v2 CPU 驗收結果 2026-11-25

- 依據：`reviews/2026-11-25-fable-post-pre1.md`「(b) v2」（設計、事先寫定的驗收 (1)–(4)、停止規則）。v1 結果見 `default_rule.result.md`。
- 開發者：claude_2 派的 Opus 5.5 開發 agent。只用 CPU、只用開發題；沒有讀任何 `/data/*-sealed`。在獨立 worktree（`/data/tmp/dx/defrule2`，detached 於 master `3d45ca5`）實作，`mvp4.py`／`test_mvp4.py` 沒有改到 master。
- **結論：驗收 (1)–(4) 全過。** 依規則接下來是 reviewer（Opus）一輪，無 🔴 才合併；未 GPU 端對端。
- 改動存成 `eval/default_rule/default_rule_v2.patch`（`mvp4.py`＋`test_mvp4.py`，對 `3d45ca5`）。重現：`git apply eval/default_rule/default_rule_v2.patch` 後跑下列指令。

## 一、改了什麼（相對 v1 patch）

- 結構沿用 v1：`check()` → `_check()`，保留的 claim 再過 `default_stated()`，不成立回 `default not stated`；開關 `DEXRAG_DEFAULT`（預設開）；觸發字、「未列」豁免、引文自己印預設字樣豁免、回覆文字（「手冊沒有列出這個項目的預設值。」＋轉人工）都不變。
- **判定改為反向條件**：claim 含預設字、引文對上表格資料列且找得到表頭時，**同時**成立才丟：
  - (i) 該表表頭沒有預設類欄；
  - (ii) claim 的某個數值／hex 值（沿用 v1 的 `cell_values`／`value_in`，參數號與識別碼不算值）印在該列某個**設定值／範圍類欄**的格內。
  - 其他一律放行（含：有預設類欄的表不論值為何都放行；claim 沒有數值；值不在設定／範圍格；無表頭；散文引文）。引文對上多列時，任一列放行就放行。v1 的 `default_cell_said` 刪除。
- 欄名集合（從 `corpus_v3/src/*.md` 全部 734 種表頭格用 `eval/default_rule/headers.py` 列舉，沒看 `eval/`；在看重放結果之前定案，之後沒改）：
  - 預設類 `DEFAULT_COLUMNS`＝v1 列舉＋`參考值`(58)、`Reference Value`(57)、`Def.`(13)。`[預設…]`／`(Default…)` 說明欄（`說明 [預設功能]`、`說明 (預設功能)`、`Description (Default Function)`、`Description [Default]`）v1 已在集合內。仍排除整句表頭、`Reset / …`、`DATA Definition…`。
  - 設定／範圍類 `SETTING_COLUMNS`：`設定值`、`設定`、`建議設定`、`設定範圍`、`範圍`、`範圍[單位]`、`Range`、`Range [Unit]`、`Setting Range`。
  - 刻意不收（理由）：`09-17 / 設定`、`09-17 Setting`、`09-11 設定`、`參數 02-04 設定`、`參數 02-10 … 設定`＝「另一個參數設成多少時此列適用」的條件欄，不是本列項目的設定值；`從站 N 設定`＝範例配置；`Value`／`值`／`Example Value`＝泛用值欄；`Index Range`＝索引範圍不是數值允許範圍；`設定方式`／`Setting Method`／`Setting Items`、`Setting / ON|OFF`（描述文字）、`功能 [設定編號]`、開關表頭。
- 單元測試 `DefaultStated` 改為 v2 語義 8 項（真實語料列）：rms1-cal `設定值` 列 zh／en 被丟；設定值／未列／初始化寫法保留；值不在設定格保留；有預設類欄的表全放行（omx `預設值` 表的 65.0 rad/s 句 v1 會丟、v2 放行；canopen `參考值`、dev-com-en `Def.`、lc1-ss `說明 [預設功能]` 實列）；散文與無表頭保留；hex 位元組對齊；開關關閉；answer 中英回覆。

## 二、驗收（寫在跑之前的 (1)–(4)）

| 項目 | 結果 | 判定 |
|---|---|---|
| (1) 兩位都判 correct／partial／no_answer_ok 的列，其句子被丟 | **0**（143 列；fact＋reply claim 330 筆，同句分別計） | 過 |
| (1) answer→abstain | 只有 **dt-008、du-017** | 過 |
| (2) dt-008、du-017 被丟且 reason 為 `default not stated` | 兩題重建 passage 後 `check()` 回傳都是 `default not stated`，fact／reply 都轉 abstain | 過 |
| (2) dt-009（「Kp 預設最小值為 0」，兩位判 wrong） | 放行（引文在 omx-mit 有 `預設最小值` 欄的表，(i) 不成立）。照實記錄，未調名單 | 記錄 |
| (3) `test_mvp4`（含 v2 的 8 項 DefaultStated） | 全過；C1 套件 346 項：1 失敗＝既有 `test_ask_dev_pass_question_matches_run12`、1 略過 | 過 |
| (4) 變造數字測試（規則開／關各跑一次） | 接受數 (a) 44、(b) 318、(c) 37、(d) 5、(b2) 51，開關前後**完全相同**，0 變化 | 過 |

- (1)(2) 指令：`DEXRAG_MVP=3 DEXRAG_ROUTE=rule DEXRAG_TWIN=0 python3 eval/default_rule/replay_v2.py`，輸出 `eval/default_rule/replay_v2.out`。599 列（fact claim 624 句，重建 621、3 句重建不到改直接套規則，重建與直接套規則不一致 0；reply claim 707 句）。全部被丟句只有 dt-008、du-017 各 1 句（同一事實：RMS1 校正手法 01-01 設定值 28 被當出廠預設）。沒判決的列也沒有任何句子被丟。
- (4) 指令：`DEXRAG_DEFAULT=0|1 python3 eval/default_rule/mutate_v2.py`，輸出 `mutate_v2_off.out`／`mutate_v2_on.out`。
  - `mutate_v2.py`＝`eval/final1_diag/mutate_impl.py` 的副本，只把 final1 的 6 個開發列資料夾換成 `gpu_job/pre1/out` 的同名 6 組（不讀封存目錄），並從本 checkout import `mvp4`。所以 (a)–(d) 變造數是 3,542（關）／3,536（開），不是原本的 3,512。
  - 開關打開時，變造的母句少 1 句：dt-008 那句本身就被本規則丟掉，它的 6 個變造不再產生。這 6 個變造在規則關閉時本來就全部被拒，因為各類接受數相同。規則只會多丟、不會多收，所以在同一組變造上接受數也相同。
- 讀取範圍（與 Fable 字面的差異，請 reviewer／PM 確認）：Fable 寫「只讀 `/data/final1-sealed/run/out/` 六個開發列＋pre1 三組」；PM brief 規定不讀 `/data/*-sealed`。所以 599 列一律改讀 `gpu_job/pre1/out`。
  - 產品程式在 `727215a`（pre1 的 commit）之後沒有改動。Fable 記錄過：507 題的回覆與 final2 相比，只有 g4d-018、rd-005 的文字變了，這兩題 pre1 已經重評。
  - 判決優先順序是 pre1 → final2 → final1。用 final1 判決的列，靠的是 v1 當時做過的「final1 與 final2 回覆逐字相同」核對。這次沒有讀 `run_final1_330d4c9`，所以無法再核對一次。

## 三、已知代價（不修，只記錄）

- **do-018**「The default RS-485 baud rate is 9600 bps」：v1 會擋（dev2 舊場 J1 判 wrong＋事實錯誤），v2 放行。引文是 ev-com-en 表 `Setting Items | RS-485 | RS-232` 的 `Baud rate` 列，9600 印在 `RS-485` 欄，不是設定值／範圍類欄（`Setting Items` 也刻意不收）。這屬於 v2「只在值來自設定／範圍欄時才擋」的設計代價。
- dt-009 仍放行，原因同上表。
- v2 只能擋住「值來自設定值／範圍欄、而且表上沒有預設欄」這一型。其他「手冊沒寫預設卻說預設」的寫法（散文、其他欄名）一律放行。開發題目前只有 dt-008／du-017 這一型的實例。

## 四、測試執行

- `DEXRAG_MVP=3 DEXRAG_ROUTE=rule DEXRAG_TWIN=0 .venv/bin/python -m unittest test_mvp4 test_reason1 test_flow test_answer1 demo.test_demo test_truth_check eval.flow1.test_job`：346 項，1 失敗（既有 run12），1 略過。
  - worktree 需要把 gitignored 的 `index/`、`index_mvp/`、`index_mvp3/`、`gpu_job/*` 從主 checkout symlink 進來。這些都是唯讀使用。
- 單跑 `python3 -m unittest test_mvp4.DefaultStated`：8 項全過。
- GPU 端對端沒有跑（依裁決：合併後也不另跑；報告門檻數字仍來自 b2cbef5，不含此規則）。

## 五、下一步（不由開發者決定）

- reviewer（Opus）審 `default_rule_v2.patch`。無 🔴 才把 patch 合進 `mvp4.py`／`test_mvp4.py`。
- 合併後，11/27 報告 §四第 2 列填入：「v2：CPU 重放 599 題，正確句誤丟 0，只擋下 dt-008、du-017」。
