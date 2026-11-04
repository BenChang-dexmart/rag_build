# Codex task: Graph-1 entity linking for real customer wording (link3)

**Role: implementing developer for this task (same role as the Graph-1 linking rounds), NOT the read-only adviser of docs/ADVISER.md; claude_2 assigned this work. Operator authorization: 2026-11-05 「你的目標就是把這rag系統做到高品質 企業級的用產品的規格去做」「你自己當PM把事情做好」「(未達標)修好再量一次」. No git commit. Do not edit eval/graph1/parts/*, index/graph1.jsonl contents by hand, or docs/MILESTONES.md. Never read /data/*-sealed, eval/reason1/sheet_dev.jsonl, eval/graph1/holdout_g1.jsonl.**

Problem: on a fresh visible set eval/graph1/dev_g3.jsonl (30 agy-written troubleshooting questions) the graph reaches the gold page for only 11/30 (ai_dev reasoning 17/26). For most misses `graph1.link(question, products)` returns no node although the gold page has many edges (e.g. dev-um-en p28 has 78). Examples of wording the linker misses: "alarm error code 15", "blinking 20 times", "super-fast blink (30 ms period)", 「急速閃爍」, STO, EXT-ERROR / external stop, FREE input / 外部安全接點, 過壓放電 / regenerative overvoltage, EEP vs RAM register, peak output current. The sealed sets (claude_2 sees counts only) fail the same way: 53 % cited.

Diagnose with this script (products as the live path: `reason.resolve_products(q) or retrieve.Analyzer(retrieve.DEFAULT).route(q)`), for dev_g3 and the 26 ai_dev reasoning rows: link result, pages, gold pages, edges on the gold page and their src/dst keys and aliases. Then fix generically in graph1.py:
- number patterns: alarm/error/fault code N, 錯誤碼/警報碼/異警 N, blinking/flashing N times, 閃 N 下/次, AL-N/E-N, hex codes;
- LED patterns as nodes (fast/slow/super-fast blink, 30 ms, 急速/快速/慢速閃爍, steady on/off) where the edges have them;
- signal and function names: match node keys and aliases against the question with NFKC/casefold, CJK and Latin tokenization, hyphen/underscore/space variants (EXT-ERROR, EXT ERROR), and the edge `aliases` lists; add aliases from the edges' own quotes when the quote names the signal (no invented synonyms);
- a short synonym table only for terms that appear in the manuals' own text in both languages (e.g. 回生/regenerative, 過壓/overvoltage) — each entry must be found in corpus_v3 text; list it in the final message.
No question strings, ids or per-question constants. Keep the routed-products-only rule and the chain limits from commit 4099d84.

Guard against overfitting: report numbers separately for dev_g3 ids g3d-001..015 and g3d-016..030 before and after; changes must help both halves. ai_dev reasoning hit@all must not drop below 17/26, hit@4 not below 15/26 (eval/graph1/offline_check.py). Also report average pages returned per question (precision: do not just return more pages) and hit@4.

Done: `DEXRAG_MVP=3 python3 -m pytest -q test_graph1.py test_reason1.py` passes with new tests for each pattern family (synthetic strings). Final message: files changed, numbers (dev_g3 halves, ai_dev, avg pages, hit@4) before/after, synonym table with corpus evidence.
