# Codex task: Graph-1 linking fixes (graph1.py, test_graph1.py only)

**Role: implementing developer (same role as Reason-1 rounds), NOT the read-only adviser of docs/ADVISER.md. Operator 2026-11-04: 「codex 開多名子代理去做graphrag抽關係建立關係」. Branch wip/graph1-round7. Edit graph1.py and test_graph1.py only. No git commit.** Never read /data/*-sealed, /data/graph1-sealed, eval/reason1/sheet_dev.jsonl. Another worker is writing eval/graph1/parts/m1-um-en.jsonl and m1-ss.jsonl — do not edit parts.

index/graph1.jsonl now has 1,736 edges from all documents (rebuild: `DEXRAG_MVP=3 python3 graph1.py --build`). Offline check (script below) reaches the gold page for only 4 / 12 target questions and 10 / 26 reasoning questions. Diagnosed causes — fix them GENERICALLY (no question-specific strings):
1. Product case mismatch: reason.resolve_products returns 'DEV'/'ev' etc. while edges store lowercase series ('dev'). rd-008 「DEV … 報 13 號」 links nothing although dev-um-zh has alarm:13. Compare products case-insensitively and map series names (DEV, EVDR/EVER → ev, M1C/M1E → m1, BVP, LC1, OMX/OMS, AFS, RMS1, CANopen) consistently.
2. Blink patterns are mostly stored as DST nodes (alarm --indicated_by--> blink:4), not as src keys. link() must match dst keys too and walk the edge backwards (blink:4 → alarm → causes/checks pages).
3. Protocol terms: omx-mit has protocol:mit-mode but 「OMX MIT-mode controller」 links nothing (products empty; normalization of "MIT-mode"). Make alias/key matching tolerant (hyphen/space/case, `-mode`), and when no product resolves, allow matches across all products but rank lower.
4. Questions with no explicit code (rd-006 STOP MODE behaviour, rd-016 廣播 no reply) must match signal / protocol aliases present in the edges' `aliases` and `text`; check the alias index covers `aliases` lists and src/dst keys of every kind.
Measure with this offline script (prints per-question HIT/miss); target: ≥ 10 / 12 and clearly above 10 / 26 overall, without hardcoding. Report both numbers before/after and what each fix bought.
```
DEXRAG_MVP=3 python3 - <<'PY'
import json, graph1, reason
qs=[json.loads(l) for l in open('eval/reason1/ai_dev.jsonl')]
miss={'rd-001','rd-002','rd-003','rd-005','rd-006','rd-008','rd-012','rd-016','rd-018','rd-019','rd-025','rd-026'}
h12=ha=n=0
for q in qs:
    if q.get('type')!='reasoning': continue
    n+=1; p=reason.resolve_products(q['question']); pg=graph1.pages(q['question'],p)
    got={(x[0],int(x[1])) if isinstance(x,(list,tuple)) else (x['doc_id'],int(x['page'])) for x in pg}
    gold={(g['doc_id'],int(g['page'])) for g in q.get('gold',[]) if 'doc_id' in g}
    h=bool(got&gold); ha+=h
    if q['id'] in miss: h12+=h; print(q['id'],'HIT' if h else 'miss',len(got))
print('12:',h12,'all:',ha,'/',n)
PY
```
Also report the average number of pages returned (precision matters: pages() feeds at most 4 passages).
Tests for each fix (synthetic records). `DEXRAG_MVP=3 python3 -m pytest -q test_graph1.py test_reason1.py` passes.
Report: /data/tmp/claude-1000/-data-Dexmart-rag/db5f6176-db32-48f9-b137-b96ef6262211/work/link2_report.md
