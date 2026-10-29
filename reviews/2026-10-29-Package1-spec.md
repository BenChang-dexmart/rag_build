# Package-1 spec draft rev 1 — fault-finder (Claude general-purpose subagent, 2026-10-29)

Summary: 3 blocking, 6 should-fix, 3 minor. Local dev replay (llm1.collect, gemma r2, t_lex None) confirms item 12 counts (28→31/32 via ho6-020/110/135; CLARIFY→ABSTAIN = ho6-064; PASS→ABSTAIN 0 new), partial = PASS today (llm1.py:379, retrieve.py:1903), 547 stored ANS outputs.

1. 🔴 Item 2 hash check wrong: part2.gate_fit_sha256 is gpu._hash(fit dict) (llm1.py:657, 829), not file sha (file f169…, fit c54a… matches). Fix: as llm1.py:940 — gpu._hash(configs[m]["gate_fit"]) == part2.gate_fit_sha256[m], gpu._hash(LLM1.json) == part2.llm1_sha256; also llm1.output_sha() == part2.dev_outputs_sha256.
2. 🔴 Items 11(a)–(c) circular / impossible: collect rows hold no chunk ids (f2_row, retrieve.py:2601–2612); ANS request file gone; (a) is same code vs itself if package.py reuses collect/f2_row/Routed. Only 11(d) is against independent stored data. Fix: forbid package.py calling llm1.collect; label (b)(c) self-consistency with reference built in test from Routed.top6; add per-id anchors from LLM1.json (targets[s].c_answered.pass_clarified_ids, d_abstain lists).
3. 🔴 Item 15 drops Codex review A (COLLABORATION decision 8, line 359). Fix: add Codex A (high) before operator approval.
4. 🟡 11(d)/12: no single matrix; LLM1.json has configs[gemma].targets[s].reported.gate_confusion per set, excluding escalation and known_errata (22 ESCALATE: 12 PASS, 10 ABSTAIN). Fix: name keys, compare per set, report ESCALATE separately.
5. 🟡 Item 7: gate features must use switches=r.F2_SWITCHES, ce=None as f2_row (retrieve.py:2595); default switches change names_product (1863–1866).
6. 🟡 Item 7: filters before/after counts do not exist on T48 path (only last_route {products, filtered}); compute as retrieve.py:2316 or drop.
7. 🟡 Item 7 vs PIPELINE row 12: candidate records — add per-lane ranks (Fused.last_ranks, retrieve.py:812); "no numeric confidence" reinterprets an approved item → operator decision.
8. 🟡 Missing guards: refuse if llm1.freeze_part1_status() != "ok" and if gate_fit["corpus"] != corpus_hash(load_chunks()) (as gate_live, retrieve.py:2265).
9. 🟡 Item 14: patching builtins.open misses pathlib/io.open; use sys.addaudithook on "open".
10. 🟡 Item 5: replay has outputs for all 547 and dev has 0 no-hit questions; no-hits branch only covered by unit truth table — state it.
11. 🟢 Item 7: "path signature" undefined for T48; use gate_fit["path"] and gate_fit["config"].
12. 🟢 Items 3/15: Routed.top6 returns hits only; route and lexical top come from path.ix.last_route / path.fused.last_top side effects — say so; review files reviews/YYYY-MM-DD-<stage>.md.

No freeze risk found from importing llm1 (code_sha reads function source only); load_gpu_scores defaults sealed=False; ho6-* are dev_v5 ids (copy of holdout_v5), not holdout_v6.
