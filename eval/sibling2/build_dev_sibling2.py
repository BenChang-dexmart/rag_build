"""Build eval/sibling2/dev_sibling2.jsonl from items_sibling2.py.

Quotes are extracted from corpus_v3/src/*.md (regex + line count) and checked;
the jsonl is written only if every check passes.
"""
import sys, re, json, hashlib, os
from collections import Counter
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'sibling'))
from siblib import pages, norm
exec(open(os.path.join(HERE, 'items_sibling2.py'), encoding='utf-8').read())

# editorial markers added by corpus cleaning: a quote line carrying one is refused
ED = re.compile(r'\[(中英版不一致|手冊不一致|手冊疑似錯誤|原印|判讀|依 )')
def light(s): return re.sub(r'\s+', ' ', re.sub(r'<br\s*/?>', ' ', s).replace('|', ' ')).strip()
PC = {}
def pg(d, p):
    if (d, p) not in PC: PC[(d, p)] = pages(d)[p]
    return PC[(d, p)]
def tok(v, s): return re.search(r'(?<![A-Za-z0-9])' + re.escape(v) + r'(?![A-Za-z0-9])', s) is not None

errs = []
def quote(d, p, rx, n, iid, must=None):
    lines = pg(d, p).split('\n')
    hits = [i for i, l in enumerate(lines) if re.search(rx, l)]
    if len(hits) != 1: errs.append(f'{iid} {d} p{p} {rx!r}: {len(hits)} hits'); return None
    raw = '\n'.join(lines[hits[0]:hits[0] + n])
    if ED.search(raw): errs.append(f'{iid} {d} p{p}: quoted line carries an editorial marker (manual inconsistency/misprint)'); return None
    q = norm(raw)
    if len(q) > 160:
        cut = q[:160]
        if must and must not in cut and must in q:
            i = q.index(must); cut = q[:max(160, i + len(must))]
        q = cut.rstrip()
    return q

# existing (doc, gold page, trap page) tuples and unordered page pairs from the first sibling set
OLD = set(); OLD_UN = set()
for l in open(os.path.join(HERE, '..', 'sibling', 'dev_sibling.jsonl'), encoding='utf-8'):
    o = json.loads(l)
    g, t = o['gold'][0], o['trap']
    OLD.add((g['doc_id'], g['page'], t['page']))
    if g['doc_id'] == t['doc_id']: OLD_UN.add((g['doc_id'], frozenset((g['page'], t['page']))))

out = []; pairs = Counter()
for k, it in enumerate(I, 1):
    iid = f'ds3-{k:03d}'
    gold = []
    for j, (d, p, rx, n) in enumerate(it['gold']):
        q = quote(d, p, rx, n, iid, it['answer_value'] if j == 0 else None)
        if q is None: continue
        gold.append({'doc_id': d, 'page': p, 'quote': q})
    d, p, rx, n = it['trap']; tq = quote(d, p, rx, n, iid, it['trap_value'])
    if not gold or tq is None: continue
    trap = {'doc_id': d, 'page': p, 'quote': tq}
    av, tv = it['answer_value'], it['trap_value']
    for g in [*gold, trap]:
        P = pg(g['doc_id'], g['page'])
        if g['quote'] not in norm(P): errs.append(f'{iid} quote not in norm page {g}')
        if g['quote'] not in light(P) and g['quote'] not in re.sub(r'#+ ', '', light(P)): errs.append(f'{iid} quote not in light page {g["doc_id"]} p{g["page"]}: {g["quote"][:60]}')
    g0 = gold[0]
    if norm(pg(g0['doc_id'], g0['page'])).count(g0['quote']) != 1: errs.append(f'{iid} gold quote not unique on page')
    if g0['quote'] == tq: errs.append(f'{iid} gold==trap')
    if not tok(av, g0['quote']): errs.append(f'{iid} answer {av!r} not in gold')
    if tok(av, tq): errs.append(f'{iid} answer {av!r} in trap')
    if not tok(tv, tq): errs.append(f'{iid} trap_value {tv!r} not in trap')
    if av == tv: errs.append(f'{iid} av==tv')
    # sibling2-specific checks
    if g0['doc_id'] != trap['doc_id']: errs.append(f'{iid} gold and trap in different docs')
    dist = abs(g0['page'] - trap['page'])
    if dist > 1: errs.append(f'{iid} gold/trap pages {g0["page"]},{trap["page"]} more than 1 apart')
    if f'頁距 {dist}' not in it['notes']: errs.append(f'{iid} notes do not record 頁距 {dist}')
    if (g0['doc_id'], g0['page'], trap['page']) in OLD: errs.append(f'{iid} (doc, gold page, trap page) already in dev_sibling')
    if (g0['doc_id'], frozenset((g0['page'], trap['page']))) in OLD_UN: errs.append(f'{iid} page pair already used (either order) in dev_sibling')
    pairs[(g0['doc_id'], frozenset((g0['page'], trap['page'])))] += 1
    out.append({'id': iid, 'question': it['q'], 'lang': it['lang'], 'type': 'fact', 'products': it['products'],
        'expected': it['expected'], 'gold': gold, 'trap': trap, 'answer_value': av, 'trap_value': tv,
        'expected_gate': 'PASS', 'notes': it['notes']})
for key, c in pairs.items():
    if c > 3: errs.append(f'{key[0]} pages {sorted(key[1])}: {c} questions (> 3)')
docs = {o['gold'][0]['doc_id'] for o in out}
if len(docs) < 8: errs.append(f'only {len(docs)} manuals')
if len(out) < 20: errs.append(f'only {len(out)} questions')
print('\n'.join(errs) or 'ALL CHECKS PASS', len(out))
if not errs:
    print('lang', dict(Counter(o['lang'] for o in out)), 'manuals', len(docs))
    print('per manual', dict(sorted(Counter(o['gold'][0]['doc_id'] for o in out).items())))
    print('per condition', dict(Counter(it['cond'] for it in I)))
    path = os.path.join(HERE, 'dev_sibling2.jsonl')
    with open(path, 'w', encoding='utf-8') as f:
        for o in out: f.write(json.dumps(o, ensure_ascii=False) + '\n')
    print(hashlib.sha256(open(path, 'rb').read()).hexdigest())
