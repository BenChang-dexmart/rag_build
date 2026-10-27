# Filter-2 spec draft — triage of the fault-finder review (Sonnet 5.5, verbatim)

Inputs: the draft (`scratchpad/filter2-spec-draft.md`, session be996952) and `reviews/2026-10-27-Filter2-spec.md`. claude_2 applies the accepted changes to the draft; the two operator decisions (A, B) are put to the operator before the spec enters MILESTONES.

Filter-2 規格草案挑錯 triage（23 項）

讀過：草案、挑錯報告、MILESTONES（Filter / BM25-4 B2 / Benchmark-4 / Gate / Benchmark-5 / GPU-1）、GPU1 triage 格式。唯讀驗算：`retrieve.py`、`gpu.py`、`eval/benchmark.py`、`Gate_fit.json`、`GPU1_freeze.json`、`product_registry.json`、v2 dev 與 en dev。未開 v3 / v4 / sealed。
結論：23 項裡 22 項成立（部分帶修正），0 項整條不接受，2 項需要操作員。引用錯誤兩處：第 20 項說的 `--v4` 拒絕覆寫的先例不存在，第 13 項的「容忍 1 題」我改成更嚴。

## 逐項

1. 接受，採兩個 session，不採單一 session。
   - 理由：part 2（Gate fit hash）要 dev 的重排分數，v5 的 pair 清單要讀 v5 文字，單一 session 做不到 item 6 的「兩段 freeze commit 後才讀」。未達標路徑的 v5 pairs 也已經在 GPU 上算完，「sealed pairs stay unread」落空。
   - 驗證：verified `gpu.py:777` `elif s != "dev_en"`（不可回答的 dev 題只有 granite base 的 pairs）；循環來自草案 item 3 / 6 / 7 的文字。報告裡的 pair 數（18 / 17、681 / 783、1954 / 1758）not verified，我沒重算。
   - 為什麼兩個：S5a 約 700–800 pairs 每路徑，成本是開機與載模型，約 US$2（GPU-1 S4：35 分鐘、約 US$2）。S5b 只對 dev-met 路徑，未達標者的 v5 永遠不上 GPU。一個 session 的話，本機做 Gate fit 與 freeze commit 期間機器閒置計費。
   - 改文（item 7）："Two GPU sessions. S5a (dev only): for every question of v2 dev and en dev, on each path, the first stage's own fused top 50 under both routings (`short_ref` on and off), minus pairs already in the CUDA store, scored with the GPU-1 loaders into `index/gpu/`; non-answerable dev questions are included (GPU-1 stored only granite-base pairs for them). Then, locally: Gate fits, freeze part 2, dev stop rule. S5b (dev-met paths only): holdout_v5 is embedded locally and its pair list built only after the two-part freeze is committed; fused top 50 under both routings; pairs into `index/gpu-sealed-v5/`. A path that is not dev met never gets v5 pairs scored. Each session: instance stopped after, data deleted, `ssh.socket` left disabled; about US$2 each; pair count printed before boot." Item 4 的「GPU session (item 7)」改成「S5a」。

2. 接受，但 floor 選 0.97，不是 0.95。
   - 驗證：verified `Gate_fit.json` 候選 C，floor 0.90 dev 229/244 = 0.9385、CV 0.9342；floor 0.95 fit 0.9549、CV 0.9494；holdout_v2 224/246 = 0.911（MILESTONES Gate Result）。(229+79)/323 = 0.9536 算術 verified；en dev 的 BM25 top-1 有 0/79 低於 t_lex，not verified。
   - 我另外發現：每個 floor 下都有 3 題 PASS 被 CLARIFY（confusion PASS→CLARIFY = 3），所以舊路徑上限是 241/244 = 0.9877。
   - 為什麼 0.97：Gate 的 fit 到 holdout 掉約 2.7 點，floor 0.95 的期望 holdout 約 0.93，達不到 0.95；dev 要有 CV 才有判別力。代價是 ABSTAIN 召回降（C 在 0.90 為 9/18，0.95 為 7/18），ABSTAIN 本階段只報告、不是目標。
   - 改文（item 3 / 0(c)）："Floors shown 0.97 / 0.95 / 0.90; 0.97 is used for the fit and the dev stop rule, fixed before any run (Gate at floor 0.90 gave PASS 0.9385 fitted, 0.934 cross-validated on dev and 0.911 on holdout_v2). Recorded before any run: the holdout answered rate is expected to be about 0.02–0.03 below the dev cross-validated figure, so (c) may be missed on the holdout while dev is met; ABSTAIN recall falls and is reported, not a target. Dev (c) is judged on v2 dev alone by the Gate item 3 5 × 20 cross-validated mean (fitted value beside it); en dev is reported apart, never pooled into the judged figure."

3. 接受，另加「有害路由」的定義。
   - 驗證：verified en-030（題面 "the 57 drive"，`entities.products = []`，relevant 在 mit）與 en-069（含 alias OMS1，`entities.products = []`）。B2 (v) 字面定義下 en-069 現況就是 wrong。我另掃 dev：「單產品 PASS 題在 B2-adopted 未路由」v2 dev 10 題、en dev 12 題，除 en-010 外全有「數字＋詞」。詞分布 10 / 10 / 3 / 3 not re-counted。
   - 改文（2(d)）："Counted against `B2-adopted` (new routes only): (1) no routed question becomes unrouted or re-routed; (2) harmful routes = 0, where harmful = the route leaves out a product document that holds a `relevant` entry; (3) off-label routes (a product outside a non-empty `entities.products`) = 0 on labelled questions; (4) partial routes = 0. Questions with empty `entities.products` and no forbidden set (en-030, en-069) are listed by id as label gaps, are not counted as wrong, and are no reason to remove a word. A word is removed only for (2)–(4), recorded; none is added after a score is seen. Ten of the fourteen words never fire on dev and are untested there; v5 reports firing per word."

4. 接受。
   - 驗證：verified GPU-1 先例 `s4_need`（`gpu.py:1274`）用各 config 自己的 fused top N；草案 item 7 只算新路由的「各 lane 前 50 聯集」，確實沒有 reference 路由的 pairs（(b) 與 item 8 要同次執行配對）。
   - 改文：已併入第 1 項（「fused top 50 under both routings」）。

5. 操作員決定（建議選項 A）。
   - 驗證：verified Benchmark-5 Result：同事實檢查只對 dev 做，v4 就剩 pji57 14 / pji78 16 / pji106 21 題，shortfall 一長串；草案反而加上 holdout_v2 與 v4。PJI 有 13 / 13 / 15 個 section（Benchmark-5 spec「13–18 chunks」；`chunks.jsonl` 的 section 計數 not re-counted）。
   - 問題與選項見「給操作員的決定」A。

6. 接受。
   - 驗證：verified `retrieve.py:57` `ROUTE_SWITCHES` 沒有 short_ref；`:627`、`:1238` 用它過濾 Dense / Scored 的 analyzer；`:736` `Fused` 在路由不同時 raise；`:299–300` `run_ablation` 跑全部 CONFIGS 只跳過 `B2-` 前綴；`GPU1_freeze.json` 的名稱是 `bm25(B2-adopted)+bge-m3+…`；`gpu.py` 在 764 / 1016 / 1051 / 1204 / 1277 / 1402 寫死 `retrieve.DEFAULT`。
   - 改文（item 1）："The paths are `retrieve.PATHS = {'GPU1-TMAX': <verdict name from GPU1_freeze.json>, 'GPU1-T48': <…>}` (names as frozen, with `(B2-adopted)`), kept outside `CONFIGS` so `run_ablation` and B1.json do not change. `F2_SWITCHES = CONFIGS['B2-adopted'] + ('short_ref',)`; `short_ref` joins `ROUTE_SWITCHES`. The GPU-1 entry points in `gpu.py` take the switch tuple as a parameter (default `retrieve.DEFAULT`); GPU1.json, GPU1_v4.json and B1.json stay byte-identical (test)."

7. 接受。
   - 驗證：verified `retrieve.py:1772` `GATE_SWITCHES` 含 `bare_model`，`:1784` `names_product` 用它；預設路徑的 `Gate_fit.json`、`Gate.json` 依賴它。
   - 改文（2(c)）："`names_product` depends on the switches: with `short_ref` on it is `bool(route['products'])`; with it off it keeps the `bare_model` detector (`GATE_SWITCHES`), so `Gate_fit.json`, `Gate.json` and `--gate` are byte-identical." 刪「retired」。Item 9 的「names_product equals the detector」改成「with `short_ref` on, `names_product` equals `bool(route)`」。「alias 路由的題有無開關過濾相同」限定為題面不含會觸發的短指稱。

8. 接受，選「只過濾，不加詞」。
   - 驗證：verified `retrieve.py:245–248`，`bare_model` 會經 `BM25.terms` 加 `#product:p`。
   - 為什麼：加詞會改 BM25 top-1，也就是 Gate C 的 `t_lex` 訊號；只過濾讓 (b) 的差異完全歸因於過濾，程式也不用動 `terms()`。
   - 改文（2(c)）："Short-reference routes feed the product filter only; no `#product:` term is added to any lane's query (unlike `bare_model`), so the BM25 top-1 that Gate C reads changes only through the filter."

9. 接受。
   - 驗證：verified `retrieve.py:138` `_numbers` 取自 products 的 key（pji57 → 57），不是 alias。
   - 改文（2(a)）："Numbers are derived from the product ids (`pji57` → 57), as `Analyzer._numbers` does, not from aliases."

10. 接受，選「放棄」型保險；複數接受，倒序等召回缺口不接受。
    - 驗證：verified `retrieve.py:164–174`，`bare_product` 有 alias 不觸發、出現不只一個登錄數字不觸發。兩數字題的 dev 計數 not recomputed。
    - 為什麼選放棄：局部過濾會悄悄濾掉所需產品（損證據），沒過濾只是漏污染（還有 `_multi` CLARIFY 擋）；放棄型保險是 B2 原本的做法。
    - 倒序（model 57）與 型 / 號 / 款 / 那個 / 那兩顆 不接受：操作員只核准「數字＋指稱詞」，且是看過 dev 之後才加詞。
    - 改文（2(b)）："An occurrence of a registry number is a digit string not adjacent to another digit. It is standalone when no ASCII letter, digit, '.', '-' or ',' stands directly before it. A standalone number fires when it is followed by at most one space and a zh word, or by one space and an en word at a word boundary (a plural 's' allowed), or — right-to-left closure — by a separator (和 跟 與 及 、 , / and or vs vs.) and another firing number. 「的」 does not fire when directly followed by 時候 / 話 / 範圍. Short-reference routing applies only when every occurrence of a registry number in the query is standalone and fires; otherwise it is dropped for that query (alias routes unchanged; counted as 'abandoned'). Reverse order (model 57) and further words are out of scope. Aliases and short references are a union." 測試向量見 item 9 條目。

11. 部分接受。
    - 接受：「的」單獨報精確率；「的」後接 時候 / 話 / 範圍 不觸發；數字前加 ','（千分位「15,106 的」）。以上併入第 10 項改文。
    - 不接受：另加「ID / node / 站號」前置詞黑名單；英文「ID 57 drive」由 v5 的探針（第 12 項）量。
    - 驗證：該項各句型是審查者自擬、非語料例子，not verified。「ISO 78 那顆」仍會觸發 verified（B2 Result）。不修的理由：被誤路由的 CANopen / MIT 題，gold 在無 product_id 的協定文件，過濾不會移除，傷害主要是壓掉 CLARIFY。

12. 接受三點（brief 不給詞表、探針題、標籤與前綴）；另寫明取代哪個決定。
    - 驗證：verified `benchmark.FIELDS` 恰 12 欄且無 `language`；`NEW_V2` / `NEW_V5`（`benchmark.py:43–44`）沒有 `ho6-`，`bv2_problems`（`:187`）整個跳過；MILESTONES B2 acceptance decision 2（「先不加，等新題目再驗」）與 B2 item 10 (3)（follower list 配 dev，10 of 13）原文 verified。
    - 改文（item 5）："Labels are the 12 `benchmark.FIELDS`; language is the `lang:zh|en` note (`bv2._lang`); new notes `ref:short|alias|compare|none|probe`; `ho6-` joins `benchmark.NEW_V5`; the bv6 plan (quotas by `ref:` × language × `expected_gate`) is written into the stage code. Writer brief: 'a customer names a product in natural spoken language by its model number'; no word list, no rule text, no example with a reference word. `ref:short` = names exactly one product by its bare number without an alias, whatever the next word; the detector's recall is measured on all of them, so a miss is a loss under (a) and (c), not a label change. About 12 `ref:probe` questions are carved out of the CANopen / MIT quotas: 57 / 78 / 106 appears as a value (node ID, parameter value, range), no product is named, `expected_gate: PASS`, `entities.products: []`; the detector must not fire. v5 reports detector recall on `ref:short` and `ref:compare`, firing on `ref:probe` and on every question with empty `entities.products` and no alias, per word. The lists were chosen after the dev failures were seen (B2 item 10 (3)), so dev recall is not evidence; v5 is the first fresh test B2 acceptance decision 2 waited for, and the operator's 2026-10-27 「數字＋指稱詞才算」 replaces its 'not authorised now'."
    - 是否不給詞表，見「給操作員的決定」B。

13. 接受；容忍規則採嚴格的 worse ≤ better，不採容忍 1 題。
    - 驗證：verified `gpu.py:797` `GUARD_TOP, BOOT_N, OPT_N = 20, 10000, 200`，`paired`（`:828`）用 BOOT_N，200 是 optimism；`evidence_rank`（`benchmark.py:244`）是 any-of。(1−3/170)^170 ≈ 0.05 我驗過算術。
    - 為什麼嚴格：new 與 reference 用同一份已存分數，只有被改路由的題會動，差異都可歸因；操作員說「證據率不掉」。
    - 改文（0(b)）："EvidenceHit@6 not worse: on all answerable questions, Gate ignored, new vs reference (same path, switches off) in the same run, paired with `gpu.paired` (10 000 resamples, as GPU-1; the draft's '200' was the optimism count). Met when worse ≤ better; exact paired counts and the interval are reported. For questions with two named products the same line is applied to the per-named-product share (every named product has evidence in the top 6), because any-of EvidenceHit cannot see a partial route."

14. 接受。
    - 驗證：verified `score_question`（`benchmark.py:262–298`），Contamination@6 是只含帶 forbidden 的題的 k/6 平均，不是二項比例。
    - 算術：n ≈ 105 時 0.01 約 6 個污染位置，1 題整頁污染剛好過，2 題不過。零事件 95% 上界約 3.5%（算術驗過），所以 ≤ 1% 只能是點估計線。
    - 改文（0(a)）："Contamination@6 ≤ 0.01, point estimate, over the questions that the Gate passes, carry `forbidden_products` or `forbidden_doc_ids`, and are not `escalation` / `known_errata` (any label; a passed `unsupported` question with a forbidden set counts). It is the mean over those questions of the share of the top 6 in a forbidden document, so 0.01 is about 6 contaminated positions at n ≈ 105. Reported beside it: n, contaminated positions and questions, the bootstrap 95 % interval over questions (10 000 resamples, seed 0) with its upper bound (a zero-event run at this n cannot prove 1 %), and the GPU-1 definition (all answerable questions, Gate ignored) as a second primary figure, per language." 刪 "Wilson-style"。再加報告項：偵測器在 v5 的召回與精確（見第 12 項）。

15. 接受。
    - 驗證：by text，草案 (c) 分母只有 `expected_gate: PASS`。
    - 改文（0(c)）："Answered rate ≥ 0.95 = (PASS-labelled questions the Gate passes + CLARIFY-labelled questions the Gate clarifies) / (PASS-labelled + CLARIFY-labelled). The PASS-only and CLARIFY shares are reported beside it."（judged 的資料範圍見第 2 項。）

16. 接受。
    - 驗證：verified `retrieve.py:1975` `gate_fit` 要 `rows["holdout_v2"]`；`gate_collect` 缺 dev 或 holdout_v2 就 `SystemExit`；`run_gate` / `gate_fit_load` 只讀 `GATE_FIT`。
    - 「四題」not reproducible：v2 dev 單產品 PASS 題在 B2-adopted 未路由的 10 題，全有「數字＋詞」，題面沒點名產品的只有 en dev 的 en-010。
    - 改文（item 3）："Fit files are written by a new function `gate_fit_path` (v2 dev rows only; no holdout_v2 row; no `adopt` block). Gate item 6 is not applied: the paths are not live, `retrieve()` returns `UNAVAILABLE / OTHER_PATH` for them, and adopting a Gate on a live path is a later decision. `Gate_fit.json`, `Gate.json` and `--gate` are byte-identical after this stage (test). The reference rows use the new path's thresholds with the old `names_product`. The two fits are expected to be near-identical (both read the same BM25 lane's top-1); both are reported. The 'four v2 dev PASS questions' sentence is deleted: PASS-labelled questions the Gate CLARIFYs are listed by id on dev and counted as a loss under (c)."

17. 接受四點。
    - 驗證：verified `retrieve.py:298` B1.json `inputs` 含 REGISTRY 的 hash；`benchmark.freeze_committed` 只查 tracked 與未改動，不查 key；`gpu._hash` 存在（`gpu.py:267`）；GPU-1 Result 寫過 hash 是 `_hash` 不是 `sha256sum`。
    - 選擇：`short_refs` 放新檔 `short_refs.json`，不改 `product_registry.json`，B1.json 的 inputs hash 與所有舊結果不動。這也讓第 21 項的 `_comment` 不必改。
    - 改文（2(a) / 6）："`short_refs` lives in a new hand-maintained `short_refs.json`; `product_registry.json` is not edited. Freeze part 1 (before S5a): path names, `short_refs.json` hash, the detector's source hash (sha256 of `inspect.getsource` of the detector and its regex constants) and the code commit. Part 2 (after the Gate fits, before S5b): the two fit hashes and each path's dev verdict. Hashes are `gpu._hash` of the parsed JSON. `benchmark.freeze_committed` gains a `keys` argument; holdout_v5 and `index/gpu-sealed-v5/` are read only when the file is committed with both parts present. v5 pairs go to `index/gpu-sealed-v5/`, not `index/gpu-sealed/` (whose GPU-1 guard is already satisfied)."

18. 接受。
    - 驗證：verified `gpu.py:1303`，`S4_QUERIES` 把 v4 題目文字寫給 host。
    - 改文（item 7）："The host receives the question texts (the reranker needs them); its scripts key their outputs by hash and print counts only (as GPU-1 S4)." 驗收單加：holdout_v5 題目文字會複製到 AWS host，用完刪除（沿用 2026-10-26「可以傳，用完刪除」）。

19. 接受，加一句，不改設計。
    - 驗證：by logic，C 的 `lex` 是 BM25 top-1，與路徑無關；en dev 0/79 低於門檻 not verified。
    - 改文（item 3）：已併入第 16 項改文（"expected to be near-identical … both are reported"）。再加 "en dev cannot test the ABSTAIN threshold; it enters (c) and (a) / (b) only".

20. 接受，但先例引用有誤。
    - 驗證：`GPU1_V4.write_text`（`gpu.py:1467`）沒有存在檢查，`--v4` 其實不拒絕覆寫，「一次」只靠紀律。
    - 改文（item 8）："`python3 retrieve.py --filter2` writes the dev blocks (byte-identical on re-run); the holdout block is written by a separate flag `--filter2-v5`, which refuses to run when `eval/results/Filter2_v5.json` exists."

21. 接受。
    - 驗證：verified registry 已有 `_comment`；`retrieve.py:109–111` 與 `pipeline.py:524` 已檢查 product_id 存在。
    - 改文（item 10）整條改成："New check only: every registry product that has a current document must have at least one alias (the index build fails otherwise). The registry and its `_comment` are not edited. Products in the price list without documents are not added." 不另寫 `_comment`；新增產品的說明放進 `short_refs.json` 的註解欄。

22. 接受。
    - 驗證：not verified（沒有 GPU1.json 的逐題污染可重算 23 / 22 題）。
    - 改文（前言）："GPU-1's 0.049 / 0.041 are pooled over the 705-question selection set; the v2 dev + en dev reference values (and the 23 / 22 contaminated-question counts) are computed by `--filter2` in the reference row and printed first." 23 / 22 這兩個數字在 `--filter2` 重算前不要引用。

23. 接受。
    - 驗證：not verified（沒查有沒有程式列舉整個 `index/gpu/`）。
    - 改文（item 9）："After S5a pairs are appended to `index/gpu/`, `--gpu1` re-runs byte-identical and `GPU1.json`'s `gpu._hash` equals the freeze."

## 給操作員的決定

A. v5 的 PJI 題可不可以重複 dev 已考過的事實（第 5 項）
   - 背景：PJI 三份文件只有 41 個 section，dev 已用掉約 34 個。Benchmark-5 只對 dev 做同事實檢查，v4 就只剩 51 題 PJI（57:14 / 78:16 / 106:21）。你定的「約 200 題、一半產品辨識」需要約 125 題 PJI 產品題，不可能全是新事實。
   - 選項：
     1. 允許重複（建議）。PJI 的短指稱 / alias / 比較 / 無產品題只在 v5 內部做同事實檢查，不對 dev 或舊 holdout 檢查；CANopen、MIT、cross 仍對 v2 dev + en dev 檢查（同 Benchmark-5）。v5 的結論限定為「路由、混入、Gate」，新事實的檢索品質由 v4 負責（已用掉）。每格 shortfall 列出、n < 8 不報。
     2. 不允許重複，產品辨識半邊縮到約 40–50 題。帶 forbidden 的題不到 40，0.01 約等於 4 個污染位置，目標沒辦法判定。
     3. 允許重複，但每個 section 最多 4 題。是選項 1 的限制版，PJI 41 個 section 可容納約 160 題，夠用。
   - 建議 1。若你要保險，併用選項 3 的上限（我可以直接加）。

B. v5 題面要不要故意避開詞表（第 12 項）
   - 選項：
     1. brief 只說「用型號數字稱呼產品」，不給詞表（建議）。偵測器的召回是真實量到的；詞表太窄時 (a) 或 (c) 會在 holdout 上沒過，並明確告訴下一階段該補哪些詞。
     2. brief 要求「數字＋指定詞」。holdout 一定好過，但只測精確與整合，不測自然口語的召回，「高品質」的證據較弱。
   - 建議 1。

沒有列為決定、但要放進驗收單的 claude_2 數字：Gate floor 0.97（代價是 ABSTAIN 召回降）、worse ≤ better 規則、`short_refs` 兩份詞表與「的」的三個排除字、v5 配比與 12 題探針、約 US$2 × 2 次 session、holdout_v5 題目文字上 AWS host。

## 草案要改的條文總表

- 前言：把 0.049 / 0.041 標為 705 題池化值，加 dev + en dev 基準另列（22）。
- 0(a)：改為 Gate 通過、帶 forbidden、不含 escalation / errata 的題，任何標籤；點估計；bootstrap 上界；GPU-1 定義並列（14）。
- 0(b)：10 000 次、`gpu.paired`、worse ≤ better、比較題逐產品證據率（13）。
- 0(c)：(PASS 通過 + CLARIFY 反問) / (PASS + CLARIFY)；dev 以 v2 dev 的 CV 判，en dev 另報（2、15）。
- 1：`retrieve.PATHS`（不放 CONFIGS）；名稱含 `(B2-adopted)`；`F2_SWITCHES`；`short_ref` 加入 `ROUTE_SWITCHES`；`gpu.py` 的 `DEFAULT` 改參數；舊輸出位元組不變（6）。
- 2(a)：`short_refs.json` 新檔，registry 不動；數字由 product id 推導（9、17）。
- 2(b)：標準數字定義、右到左連接詞閉包、「的」排除 時候 / 話 / 範圍、複數、`,` 前置排除、全部登錄數字都觸發才路由，否則放棄；倒序與新詞列為範圍外（10、11）。
- 2(c)：只過濾不加詞；`names_product` 依開關決定，關閉時沿用 `bare_model` 偵測器（7、8）。
- 2(d)：相對 B2-adopted 的新增；有害路由 = 0、離標籤路由 = 0、partial = 0；空 `entities` 題列為標註缺口；只准因這三項刪詞（3）。
- 3：floors 0.97 / 0.95 / 0.90 用 0.97；預先記錄 holdout 期望低於 dev；`gate_fit_path`；不套 item 6；reference 用新門檻；兩份 fit 近似；刪「四題」句（2、16、19）。
- 4：「GPU session」改「S5a」；dev (c) 判法同 0(c)（1、2）。
- 5：標籤用現有 12 欄 + notes 的 `lang:` / `ref:`；`ho6-` 加入 `NEW_V5`；bv6 plan；brief 不給詞表；`ref:short` 語意定義；12 題探針（從 CANopen / MIT 配額內劃出）；PJI 題的同事實規則依決定 A；註明取代 B2 acceptance decision 2；v5 回報召回與精確（5、12）。
- 6：freeze 兩段內容（含偵測器原始碼 hash 與 commit）；`gpu._hash`；`freeze_committed` 加 `keys`；v5 pairs 進 `index/gpu-sealed-v5/`（17）。
- 7：改為 S5a / S5b；fused top 50 兩種路由聯集；成本約 US$2 × 2；host 收到題目文字的正確敘述（1、4、18）。
- 8：dev 區塊與 `--filter2-v5` 分開，結果檔存在即拒絕（20）。
- 9：加入以下測試。
  - 偵測器向量：陽性 `57 那顆`、`78 的驅動板`、`the 106 drive`、`the 78 and 57 joint modules`、`PJI78 跟 57 那顆`、`the 78 and 57 drives`。
  - 陰性：`57 mm`、`0x57`、`ISO-78`、`0.57 那顆`、單獨的 `57`、`0x57 的`、`Node ID 設成 57 的時候`、`1 到 106 的範圍`、`15,106 的`。
  - 放棄型：`How does the 78 differ from the 57 joint?`、`the 78 and 0x57 drive` 不路由（歸入放棄）。
  - 其他：`names_product` 開關相依；`Gate_fit.json` / `Gate.json` / `--gate` / `GPU1.json` / `B1.json` 位元組不變；append 後 `GPU1.json` 位元組一致；v5 在兩段 freeze 前被拒；`run_ablation` 不含新路徑（7、23）。
- 10：只留「有文件的產品要有 alias」；不改 registry 與 `_comment`（21）。
- 驗收單：加入上列 claude_2 數字、v5 題目文字上 AWS host、用 floor 0.97 的代價（ABSTAIN 召回降）。
