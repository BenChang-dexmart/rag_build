"""Build eval/cond/dev_cond.jsonl from items_cond.py and check every item.
Run: python3 -B eval/cond/build_dev_cond.py   (writes nothing if any check fails)"""
import sys, re, json, hashlib, os
from collections import Counter
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'sibling'))
from siblib import pages, norm
exec(open(os.path.join(HERE, 'items_cond.py'), encoding='utf-8').read())

ED = re.compile(r'\[(中英版不一致|手冊不一致|手冊疑似錯誤|原印|判讀|依 |截圖印)')
KINDS = {'version', 'row_select', 'axis', 'interface', 'mode', 'variant', 'power', 'other'}
def light(s): return re.sub(r'\s+', ' ', re.sub(r'<br\s*/?>', ' ', s).replace('|', ' ')).strip()
def tok(v, s): return re.search(r'(?<![A-Za-z0-9])' + re.escape(v) + r'(?![A-Za-z0-9])', s) is not None
PC = {}
def pg(d, p):
    if (d, p) not in PC: PC[(d, p)] = pages(d)[p]
    return PC[(d, p)]
errs = []

def quote(ref, iid, must=None):
    """returns (quote, line_index, raw_line) or None"""
    d, p, rx, n, sub = ref
    lines = pg(d, p).split('\n')
    hits = [i for i, l in enumerate(lines) if re.search(rx, l)]
    if len(hits) != 1:
        errs.append(f'{iid} {d} p{p} {rx!r}: {len(hits)} hits'); return None
    raw = '\n'.join(lines[hits[0]:hits[0] + n])
    q = norm(raw)
    if sub:
        m = list(re.finditer(sub, q))
        if not m: errs.append(f'{iid} {d} p{p} sub {sub!r} not found'); return None
        q = m[0].group(0)
        if ED.search(q): errs.append(f'{iid} sub quote contains editorial note')
        return q, hits[0], raw
    m = ED.search(q)
    if m: q = q[:m.start()].rstrip()
    if len(q) > 160:
        cut = q[:160]
        if must and must not in cut and must in q:
            cut = q[:max(160, q.index(must) + len(must))]
        q = cut.rstrip()
    return q, hits[0], raw

def segment(raw, q):
    """index of the <br>/| delimited printed segment that holds q (None if spread over several)"""
    segs = [norm(s) for s in re.split(r'<br\s*/?>|\|', raw)]
    for i, s in enumerate(segs):
        if q in s: return i
    return None

out = []
for k, it in enumerate(I, 1):
    iid = f'dc-{k:03d}'
    av, tv = it['av'], it['tv']
    gold = []; g0meta = None
    for j, ref in enumerate(it['gold']):
        r = quote(ref, iid, av if j == 0 else None)
        if r is None: continue
        if j == 0: g0meta = r
        gold.append({'doc_id': ref[0], 'page': ref[1], 'quote': r[0]})
    tr = quote(it['trap'], iid, tv)
    if not gold or g0meta is None or tr is None: continue
    trap = {'doc_id': it['trap'][0], 'page': it['trap'][1], 'quote': tr[0]}
    # (1) every quote verbatim on its page under two normalisations
    for g in [*gold, trap]:
        P = pg(g['doc_id'], g['page'])
        if g['quote'] not in norm(P): errs.append(f'{iid} quote not in norm page {g["doc_id"]} p{g["page"]}')
        if g['quote'] not in light(P) and g['quote'] not in re.sub(r'#+ ', '', light(P)):
            errs.append(f'{iid} quote not in light page {g["doc_id"]} p{g["page"]}: {g["quote"][:60]}')
    g0 = gold[0]
    # (2) main gold unique on its page
    if norm(pg(g0['doc_id'], g0['page'])).count(g0['quote']) != 1: errs.append(f'{iid} main gold quote not unique on page')
    # (3) values are substrings of their quotes, differ, answer not in trap
    if g0['quote'] == trap['quote']: errs.append(f'{iid} gold==trap')
    if not tok(av, g0['quote']): errs.append(f'{iid} answer {av!r} not in main gold')
    if tok(av, trap['quote']): errs.append(f'{iid} answer {av!r} in trap')
    if not tok(tv, trap['quote']): errs.append(f'{iid} trap_value {tv!r} not in trap')
    if av == tv: errs.append(f'{iid} av==tv')
    # (5) same manual, same or adjacent page
    if trap['doc_id'] != g0['doc_id'] or abs(trap['page'] - g0['page']) > 1:
        errs.append(f'{iid} trap not same/adjacent page of main gold manual')
    # (6) same md line -> must be different printed lines (<br>/cell segments)
    same_line = (trap['doc_id'], trap['page'], tr[1]) == (g0['doc_id'], g0['page'], g0meta[1])
    if same_line:
        sg, st = segment(g0meta[2], g0['quote']), segment(tr[2], trap['quote'])
        if sg is None or st is None or sg == st:
            errs.append(f'{iid} gold/trap on same md line but not separate printed lines ({sg},{st})')
    if it['kind'] not in KINDS: errs.append(f'{iid} bad cond_kind {it["kind"]}')
    if it['lang'] not in ('zh', 'en'): errs.append(f'{iid} bad lang')
    out.append({'id': iid, 'question': it['q'], 'lang': it['lang'], 'type': 'fact', 'products': it['products'],
                'expected': it['expected'], 'gold': gold, 'trap': trap, 'answer_value': av, 'trap_value': tv,
                'expected_gate': 'PASS', 'notes': it['notes'], 'cond_kind': it['kind'],
                '_same_line': same_line})

# (4) ids unique, 30 items; spread
ids = [o['id'] for o in out]
if len(set(ids)) != len(ids): errs.append('duplicate ids')
if len(out) != 30 or len(I) != 30: errs.append(f'item count {len(out)}/{len(I)} != 30')
kinds = Counter(o['cond_kind'] for o in out)
langs = Counter(o['lang'] for o in out)
mains = Counter(o['gold'][0]['doc_id'] for o in out)
series = Counter(p for o in out for p in o['products'])
for kd in ('version', 'row_select', 'axis', 'interface', 'mode', 'variant', 'power'):
    if kinds[kd] < 4: errs.append(f'cond_kind {kd} has {kinds[kd]} < 4')
if len(mains) < 8: errs.append(f'only {len(mains)} main-gold manuals')
if len(series) < 5: errs.append(f'only {len(series)} product series')
if not (langs['zh'] >= 18 and langs['en'] >= 9): errs.append(f'lang mix {dict(langs)}')

print('\n'.join(errs) or 'ALL CHECKS PASS', len(out))
print('cond_kind', dict(kinds)); print('lang', dict(langs))
print('main gold manuals', len(mains), dict(mains)); print('products', dict(series))
print('same-md-line (separate printed lines) items', [o['id'] for o in out if o['_same_line']])
if not errs:
    path = os.path.join(HERE, 'dev_cond.jsonl')
    with open(path, 'w', encoding='utf-8') as f:
        for o in out:
            o = {k: v for k, v in o.items() if k != '_same_line'}
            f.write(json.dumps(o, ensure_ascii=False) + '\n')
    print(hashlib.sha256(open(path, 'rb').read()).hexdigest())
