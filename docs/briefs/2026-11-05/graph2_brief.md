# Codex task: Graph-2 items 1 and 2 — node merge and diagnostic chain as premises

**Role: implementing developer for this task (same role as the Reason-1 rounds and Graph-1 linking), NOT the read-only adviser of docs/ADVISER.md; claude_2 assigned this work. Operator approved Graph-2 on 2026-11-05 「核准提前」. No git commit. Never read /data/*-sealed, /data/graph1-sealed, eval/reason1/sheet_dev.jsonl, eval/graph1/holdout_g1.jsonl.**

Spec: docs/MILESTONES.md "## Graph-2" (read it first) and "## Graph-1". Code: graph1.py, reason.py (ask_live reasoning path, fact-path claims become premises [1..n] since round 5b), test_graph1.py, test_reason1.py. Data: index/graph1.jsonl (2,593 edges; rebuild `DEXRAG_MVP=3 python3 graph1.py --build`).

Evidence (gpu_job/reason1_out/g1a/, ai_dev think off, graph on): reasoning gold page cited 15/26. rd-001, rd-003, rd-005, rd-019, rd-026 had the gold page in evidence (retrieved and graph) but the answer did not cite it; fact-path claims were dropped as "quote not in passage". You may read those rows and ai_dev.jsonl to understand the failure, but every fix must be generic: no question-specific strings, ids, or tuned constants per question.

## Item 1: node merge
- Build: normalize dst.kind to the Graph-1 set (blink, cause, check, condition, state, behaviour, meaning, param, alarm); `cause:xxx` kinds become kind cause.
- Load: group edges by fact key (product, src.key, rel, dst.key) into one fact with a `sources` list [{doc_id, page, quote, text, lang}] (lang from the document: -zh docs zh, -en docs en, others by CJK share of the quote). graph1.pages() / passages() keep working on facts (all sources' pages still reachable). Offline numbers must not drop (offline script: docs/briefs/2026-11-04/link2_brief.md lines 12-25; currently `12: 11 all: 17 / 26`).

## Item 2: chain premises (flag DEXRAG_GRAPH2=1, default off; DEXRAG_GRAPH2 implies the Graph-1 passages too)
- New graph1.chain(question, products, cap=8) → ordered list of facts reached by linking: entity facts first (indicated_by / means / function / triggers / state_effect / behaviour), then caused_by, then check, then reset; one source per fact, in the question's language when available (CJK in question → zh), else any; dedupe identical text.
- reason.py: when the flag is on and the route is reasoning, add these facts as verified premises next to the fact-path claims, each with text, doc_id, page, quote and the same cite format the claims use, so citations and the premise check accept them without another LLM extraction. Keep the fact-path claims; order premises chain-first; total premises capped (respect the existing cap if any; otherwise ≤ 12).
- Flag off: behaviour byte-identical to now (prove with a test as A5 did). Record `evidence.chain` = [[doc_id,page],...] in the row.

## Tests and done
Add tests (synthetic edges) for merge, kind normalization, chain order, language preference, cap, flag-off identity. `DEXRAG_MVP=3 python3 -m pytest -q test_graph1.py test_reason1.py` passes. Then build the pack check: `DEXRAG_MVP=3 python3 mvp3_gpu.py pack` succeeds.
Final message: files changed, tests, offline numbers before/after, and for the 5 ids above whether chain() now returns a fact on the gold page (ids and yes/no only).
