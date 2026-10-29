# Neutral handoff — Deliberation 1 (direction after LLM-1)

Date 2026-10-29 · repository commit 95de91e · prepared by claude_2 · facts and operator text only (no Claude conclusions or preferred options; operator rule 2026-10-29).
Both Claude and Codex write their Round 0 analysis from this file alone plus the repository files named here.

## Rules for the reader
- Codex: follow rag/AGENTS.md and docs/ADVISER.md (read-only; do not open sources/, tech file/, eval/*.jsonl, index/gpu-sealed*/, /home/ben/dexmart-rag-sealed/; no network, no GPU host).
- To avoid anchoring, do NOT read: anything under reviews/ dated 2026-10-29 (including this folder except this file), and any file outside the repository (e.g. /data/tmp). In docs/PIPELINE.md and docs/PROCESS-ISSUES.md, read the decisions and facts; text labelled "claude_2 建議" or "建議" is not an approved decision and is not to be used as an argument.
- Approved specs and operator decisions: docs/PROJECT_CONTEXT.md, docs/MILESTONES.md (esp. LLM-1 Result and Acceptance, Planned order 14–17), docs/PIPELINE.md (§一–§五 and the 「決定」 column of §七, 「操作員 2026-10-29 追加」), docs/COLLABORATION.md (operator decisions 1–8).

## Facts (repository state 2026-10-29)

Pipeline status (docs/PIPELINE.md §一): normalization, product identification (rules + LLM-ID), product filter, T48 retrieval (BM25 + bge-m3 + m3-colbert, RRF, mxbai-rr-large top 50) and the Gate exist, offline (stored scores) and in a host latency test. Not built: exact lookup lane, errata QC (needs engineering, D4), Evidence Package schema, context-selection rule, generation, structured claims, answer validation. Code defaults still name the laptop path (granite + gte-rr).

Measured:
- holdout_v4 (sealed, scored once): EvidenceMRR laptop path 0.868, T48 0.966.
- holdout_v6 (n 113, scored once, now spent): EvidenceHit@6 0.986, EvidenceMRR 0.969; contamination 0 of 37 Gate-passed; answered 75/75 (70 PASS passed, 5 CLARIFY clarified); ABSTAIN recall 21/38 (17 Gate CLARIFY, 0 PASS); LLM-ANS said "no" on all 38 unsupported.
- Frozen LLM-1 Gate (gemma4-26b-moe, eval/results/LLM1.json): lexical ABSTAIN off (t_lex None); ABSTAIN = zero hits or LLM-ANS "no" on a Gate PASS; CLARIFY = no product named and two or more products in the top 6; "partial" stays PASS.

Gate-2 candidate rule (carried from the LLM-1 Acceptance text): when the Gate returns CLARIFY and LLM-ANS says "no", return ABSTAIN with a hint asking the customer to name the product.
Dev counts computed from committed LLM-1 r2 outputs (no new run), sets v2 dev 300 + en dev 79 + dev_v5 168:
- LLM-ANS verdict by label: PASS 469 (answers 442, partial 17, no 10); CLARIFY 24 (partial 19, answers 4, no 1); ABSTAIN 32 (no 31, partial 1); ESCALATE 22 (answers 12, no 10).
- With the rule: ABSTAIN recall 28/32 → 31/32; of the 21 CLARIFY-labelled questions now clarified, 1 becomes ABSTAIN (with hint); of the 7 PASS-labelled questions now CLARIFY, 0 move (all "answers").
- holdout_v6 motivated the rule, so it is not independent evidence for it (COLLABORATION §6).

Benchmarks: PJI spec sheets fully cited by used question sets (100 % of chunks); MIT 17/18 chunks; CANopen 223/251 chunks (~258k characters, many facts per chunk). Operator 2026-10-29: new holdouts only from CANopen / MIT; an independent Gate behavioural blind set is approved (product-dependent questions test behaviour, not facts). No engineering help for answer labels (D3 waiver).

Constraints: local models only; deployment out of scope; GPU host operator-run (~US$3.25/h); D1 T48 path with a 15 s reply budget; D2 three-outcome Wilson verdicts with minimum n; severity tiers (zero-tolerance counts for wrong-product answers, fabricated values, fabricated citations); experiment execution is not adoption (DEV CANDIDATE → blind pass → operator → ADOPTED).

## Operator's deliberation topic (verbatim, 2026-10-29)

三項一起分析，因為彼此有依賴關係。

## A. Gate-2 是否值得繼續

目前已知 dev observation：

- 額外正確拒答：+3
- 原應 CLARIFY 卻變成 ABSTAIN：1

討論不能只看 `+3 vs -1`。

必須分析：

- high-severity risk 是否下降
- CLARIFY → ABSTAIN 的實際客服影響
- 是否只是把系統整體調得更保守
- PASS → ABSTAIN 是否存在風險
- 是否值得增加 Gate 規則複雜度
- blind set 要證明什麼才能正式採用

Gate-2 在 blind evaluation 前只能稱：`DEV CANDIDATE`，不得稱為正式採用。

## B. 接下來順序

至少比較以下候選：

Option 1: Gate-2 → Benchmark-8 → Evidence Package → Structured Lookup → Generation

Option 2: Evidence Package → Structured Lookup → Benchmark-8 / Gate-2 blind evaluation → Generation

Option 3: 雙方認為更合理的其他順序

判斷標準不是哪個技術比較進階。必須回答：

- 下一階段最大的 unresolved risk 是什麼？
- 哪個 component 是 Generation 的必要 prerequisite？
- 哪個工作若現在做，之後可能因介面改變而重做？
- 哪個階段可以在不污染 blind benchmark 的情況下先完成？
- 哪個順序最容易 isolate failure root cause？

特別評估：`Evidence Package` 是否應被視為 Retrieval/Augmentation 與 Generation 之間的正式 interface contract，而不是單純 Generation 前的小功能。

## C. Benchmark-8 Gate blind set size

不要直接拍一個「30 題」數字。必須先提出：

- 要測哪些 Gate classes
- 每個 class 至少需要多少 case
- 是否需要 hard negatives
- 是否需要 cross-product ambiguity
- 是否需要 unsupported-but-similar evidence
- 樣本數能支持什麼結論、不能支持什麼結論

報告必須使用 `numerator / denominator`，並清楚說明：觀察到 0 個錯誤 ≠ 證明真實錯誤率為 0。如果樣本不足以做精細機率估計，可以使用 severity-based zero-tolerance cases、allowed-error count、confidence interval，而不是製造三位小數的假精確度。

## Required final recommendation

1. Gate-2：DROP / KEEP AS DEV CANDIDATE / RECOMMEND ADOPTION
2. 下一個 milestone 應該是什麼？
3. Evidence Package 應位於整體架構哪一層？
4. Benchmark-8 Gate blind set 建議組成與題數。
5. 哪些元件在這一輪必須 freeze？
6. 最大的三個風險是什麼？

Answer in English, plain short sentences, using the docs/ADVISER.md section 15 structure where it fits, and end with the six numbered answers above.
