"""Build eval/route/dev_route.jsonl from items_route.py; refuses to write if any check fails.
Checks: (1) every gold/trap quote appears verbatim on its page after normalisation (two normalisations),
(2) main gold quote unique on its page, (3) answer_value in main gold quote and not in trap quote;
trap_value in trap quote, (4) ids unique, exactly 40 items, every doc_id exists in corpus_v3/docs.json,
>= 5 items per route_kind r1..r6, >= 10 distinct main-gold docs.
Non-fatal: coverage report of pages that print answer_value but are not listed in gold/trap (--cov)."""
import sys, re, json, hashlib, os, glob
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'sibling'))
from siblib import pages, norm, R
exec(open(os.path.join(HERE, 'items_route.py'), encoding='utf-8').read())
DOCS = set(json.load(open(R + 'corpus_v3/docs.json', encoding='utf-8'))['docs'])
ED = re.compile(r'\[(中英版不一致|手冊不一致|手冊疑似錯誤|原印|判讀|依 |來源遮擋|截圖)')
def light(s): return re.sub(r'\s+', ' ', re.sub(r'<br\s*/?>', ' ', s).replace('|', ' ')).strip()
PC = {}
def pg(d, p):
    if (d, p) not in PC: PC[(d, p)] = pages(d).get(p, '')
    return PC[(d, p)]
def tok(v, s): return re.search(r'(?<![A-Za-z0-9])' + re.escape(v) + r'(?![A-Za-z0-9])', s) is not None
errs = []
def quote(e, iid, must=None, main=False):
    d, p, rx, n = e[:4]; k = e[4] if len(e) > 4 else None
    if d not in DOCS: errs.append(f'{iid} unknown doc {d}'); return None
    lines = pg(d, p).split('\n')
    hits = [i for i, l in enumerate(lines) if re.search(rx, l)]
    if k is None and len(hits) != 1: errs.append(f'{iid} {d} p{p} {rx!r}: {len(hits)} hits'); return None
    if k is not None and len(hits) <= k: errs.append(f'{iid} {d} p{p} {rx!r}: {len(hits)} hits, need #{k}'); return None
    h = hits[k or 0]
    q = norm('\n'.join(lines[h:h + n]))
    m = ED.search(q)
    if m: q = q[:m.start()].rstrip()
    if len(q) > 160:
        cut = q[:160]
        if must and must not in cut and must in q:
            i = q.index(must); cut = q[:max(160, i + len(must))]
        q = cut.rstrip()
    return {'doc_id': d, 'page': p, 'quote': q}
out = []; ids = set()
for k, it in enumerate(I, 1):
    iid = f'dr-{k:03d}'
    if iid in ids: errs.append(f'dup id {iid}')
    ids.add(iid)
    gold = [quote(e, iid, it['av'] if j == 0 else None) for j, e in enumerate(it['gold'])]
    trap = quote(it['trap'], iid, it['tv']) if it['trap'] else None
    if None in gold or (it['trap'] and trap is None): continue
    av, tv = it['av'], it['tv']
    for g in gold + ([trap] if trap else []):
        P = pg(g['doc_id'], g['page'])
        if g['quote'] not in norm(P): errs.append(f'{iid} quote not in norm page {g["doc_id"]} p{g["page"]}')
        if g['quote'] not in light(P) and g['quote'] not in re.sub(r'#+ ', '', light(P)):
            errs.append(f'{iid} quote not in light page {g["doc_id"]} p{g["page"]}: {g["quote"][:60]}')
    for d in it['wrong']:
        if d not in DOCS: errs.append(f'{iid} unknown wrong_doc {d}')
    g0 = gold[0]
    if norm(pg(g0['doc_id'], g0['page'])).count(g0['quote']) != 1: errs.append(f'{iid} main gold quote not unique on page')
    if not tok(av, g0['quote']): errs.append(f'{iid} answer {av!r} not in main gold: {g0["quote"][:80]}')
    if trap:
        if trap['quote'] == g0['quote']: errs.append(f'{iid} gold==trap')
        if tok(av, trap['quote']): errs.append(f'{iid} answer {av!r} in trap')
        if not tv or not tok(tv, trap['quote']): errs.append(f'{iid} trap_value {tv!r} not in trap: {trap["quote"][:80]}')
        if av == tv: errs.append(f'{iid} av==tv')
        if trap['doc_id'] not in it['wrong'] and trap['doc_id'] not in {g['doc_id'] for g in gold}:
            errs.append(f'{iid} trap doc {trap["doc_id"]} neither in wrong_docs nor gold docs')
    elif tv is not None: errs.append(f'{iid} trap_value without trap')
    if it['kind'] not in {'r1', 'r2', 'r3', 'r4', 'r5', 'r6'}: errs.append(f'{iid} bad kind')
    out.append({'id': iid, 'question': it['q'], 'lang': it['lang'], 'type': 'fact', 'products': it['products'],
                'expected': it['expected'], 'gold': gold, 'wrong_docs': it['wrong'], 'trap': trap,
                'answer_value': av, 'trap_value': tv, 'expected_gate': 'PASS', 'route_kind': it['kind'], 'notes': it['notes']})
if len(out) != 40: errs.append(f'{len(out)} items, need 40')
from collections import Counter
kc = Counter(o['route_kind'] for o in out); mc = Counter(o['gold'][0]['doc_id'] for o in out); lc = Counter(o['lang'] for o in out)
for k in ['r1', 'r2', 'r3', 'r4', 'r5', 'r6']:
    if kc[k] < 5: errs.append(f'route_kind {k}: {kc[k]} < 5')
if len(mc) < 10: errs.append(f'only {len(mc)} main-gold docs')
print('kinds', dict(sorted(kc.items())), '| lang', dict(lc), '| main-gold docs', len(mc), dict(mc.most_common()))
if '--cov' in sys.argv:
    allp = {}
    for f in sorted(glob.glob(R + 'corpus_v3/src/*.md')):
        d = os.path.basename(f)[:-3]; allp[d] = pages(d)
    for o in out:
        av = o['answer_value']
        if len(av) < 4: continue
        listed = {(g['doc_id'], g['page']) for g in o['gold']}
        if o['trap']: listed.add((o['trap']['doc_id'], o['trap']['page']))
        for d, P in allp.items():
            for p, t in P.items():
                if (d, p) not in listed and av in norm(t): print(f'  COV {o["id"]} {av!r} also on {d} p{p}')
print('\n'.join(errs) or 'ALL CHECKS PASS', len(out))
if not errs:
    path = os.path.join(HERE, 'dev_route.jsonl')
    with open(path, 'w', encoding='utf-8') as f:
        for o in out: f.write(json.dumps(o, ensure_ascii=False) + '\n')
    print(hashlib.sha256(open(path, 'rb').read()).hexdigest())
