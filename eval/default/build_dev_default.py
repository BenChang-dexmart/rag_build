import sys, re, json, hashlib, os, collections
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'sibling'))
from siblib import pages, norm
exec(open(os.path.join(HERE, 'items_default.py'), encoding='utf-8').read())

# editorial notes added by corpus cleaning (not on the PDF): quotes stop before them
ED = re.compile(r'\[(中英版不一致|手冊不一致|手冊疑似錯誤|原印|判讀|依 |依新版|來源遮擋|截圖印)')
DEFW = re.compile(r'預設|出廠|初始|[Dd]efault|DEFAULT|[Ff]actory|[Ii]nitial|\bDef\.')
DEFCOL = re.compile(r'^(預設|預設值|初始值|出廠值|Default|Def\.|Initial|Factory)')
SERIES = {'ev':'EV','dev':'DEV','bvp':'BVP','afs':'AFS','lc1':'LC1','m1':'M1','oms1':'OMSX','oms2':'OMSX','omj1e':'OMSX',
          'omx':'OMSX','rms1':'RMS1','cia402':'CiA402','canopen':'CANopen'}
def series(doc): return SERIES[doc.split('-')[0]]
def light(s): return re.sub(r'\s+', ' ', re.sub(r'<br\s*/?>', ' ', s).replace('|', ' ')).strip()
def tok(v, s): return re.search(r'(?<![A-Za-z0-9])' + re.escape(v) + r'(?![A-Za-z0-9])', s) is not None
PC = {}
def pg(d, p):
    if d not in PC: PC[d] = pages(d)
    return PC[d][p]
def cells(line): return [c.strip() for c in line.strip().strip('|').split('|')]
def is_sep(l): return re.match(r'^\|\s*:?-', l.strip()) is not None
def header_of(lines, i):
    for j in range(i, 0, -1):
        if is_sep(lines[j]) and lines[j-1].startswith('|'): return lines[j-1]
    return None

errs = []
def quote(spec, iid):
    d, p, rx, nth = spec[:4]
    lines = pg(d, p).split('\n')
    hits = [i for i, l in enumerate(lines) if re.search(rx, l)]
    if len(hits) <= nth: errs.append(f'{iid} {d} p{p} {rx!r}: {len(hits)} hits, need #{nth}'); return None, None, None
    i = hits[nth]
    q = norm(lines[i]); m = ED.search(q)
    if m: q = q[:m.start()].rstrip()
    return q, lines, i

out = []; flagged_report = []
for k, it in enumerate(I, 1):
    iid = f'dd-{k:03d}'; gate = it['gate']; av = it.get('answer_value'); tv = it.get('trap_value')
    gold = []
    for j, g in enumerate(it.get('gold', [])):
        q, lines, i = quote(g, iid)
        if q is None: continue
        gold.append({'doc_id': g[0], 'page': g[1], 'quote': q})
        val = g[4] if len(g) > 4 else av
        if val not in q: errs.append(f'{iid} gold#{j} {g[0]} p{g[1]}: value {val!r} not in quote')
        if j == 0 and it.get('cell'):
            h = header_of(lines, i)
            if h is None: errs.append(f'{iid} no header for main gold'); continue
            hc, rc = cells(h), cells(lines[i])
            idx = [n for n, c in enumerate(hc) if DEFCOL.search(c)]
            if len(idx) != 1: errs.append(f'{iid} default column not unique in header {hc}'); continue
            cell = light(rc[idx[0]]) if idx[0] < len(rc) else None
            if cell != av: errs.append(f'{iid} default cell {cell!r} != answer_value {av!r}')
            it['_hdr'] = hc[idx[0]]
    trap = other = None
    if it.get('trap'):
        q, _, _ = quote(it['trap'], iid)
        if q: trap = {'doc_id': it['trap'][0], 'page': it['trap'][1], 'quote': q}
    if it.get('other'):
        q, _, _ = quote(it['other'], iid)
        if q: other = {'doc_id': it['other'][0], 'page': it['other'][1], 'quote': q}
    # checks
    for g in [*gold, *(x for x in (trap, other) if x)]:
        P = pg(g['doc_id'], g['page'])
        if g['quote'] not in norm(P): errs.append(f'{iid} quote not in norm page {g["doc_id"]} p{g["page"]}')
        if g['quote'] not in light(P) and g['quote'] not in re.sub(r'#+ ', '', light(P)):
            errs.append(f'{iid} quote not in light page {g["doc_id"]} p{g["page"]}: {g["quote"][:60]}')
    if gate == 'PASS':
        if not gold or av is None: errs.append(f'{iid} PASS needs gold + answer_value')
        else:
            g0 = gold[0]
            if norm(pg(g0['doc_id'], g0['page'])).count(g0['quote']) != 1: errs.append(f'{iid} main gold quote not unique on page')
        if not it['form'].startswith('a'): errs.append(f'{iid} PASS form {it["form"]}')
        if it['form'] == 'a5' and not other: errs.append(f'{iid} a5 needs other_table')
        if it['form'] in ('a1', 'a4', 'a5') and not it.get('cell'): errs.append(f'{iid} table form needs cell check')
        if tv is not None or trap: errs.append(f'{iid} PASS item should not carry trap here')
        manual = gold[0]['doc_id'] if gold else None
    else:
        if gold or av is not None: errs.append(f'{iid} ABSTAIN must have empty gold and null answer_value')
        if not trap or tv is None: errs.append(f'{iid} ABSTAIN needs trap + trap_value')
        elif not tok(tv, trap['quote']): errs.append(f'{iid} trap_value {tv!r} not in trap quote')
        if not it['form'].startswith('b_'): errs.append(f'{iid} ABSTAIN form {it["form"]}')
        if not it['expected'].startswith('手冊沒有'): errs.append(f'{iid} ABSTAIN expected must start with 手冊沒有')
        manual = trap['doc_id'] if trap else None
        # absence search: keyword lines on default-ish lines or in tables with a default column
        s = it['search']; flags = []
        kw = re.compile(s['kw'])
        for d in s['docs']:
            for p, t in sorted(pages(d).items()):
                L = t.split('\n')
                for i, l in enumerate(L):
                    if not kw.search(l): continue
                    hit = bool(DEFW.search(l))
                    if not hit and l.startswith('|') and not is_sep(l):
                        h = header_of(L, i)
                        if h and h != l and DEFW.search(h):
                            hc, rc = cells(h), cells(l)
                            idx = [n for n, c in enumerate(hc) if DEFW.search(c)]
                            hit = any(n < len(rc) and rc[n] not in ('', '-') for n in idx)
                    if hit: flags.append((d, p, l.strip()[:110]))
        unexplained = [f for f in flags if (f[0], f[1]) not in s['allow']]
        for f in unexplained: errs.append(f'{iid} absence search flag not explained: {f}')
        hits = collections.Counter()
        for d in s['docs']:
            for p, t in pages(d).items(): hits[d] += len([l for l in t.split('\n') if kw.search(l)])
        it['_search'] = (s['docs'], s['kw'], dict(hits), sorted({(f[0], f[1]) for f in flags}))
    if av is not None and tv is not None and av == tv: errs.append(f'{iid} av==tv')
    notes = it['notes']
    if gate == 'PASS' and it.get('_hdr'): notes += f'（預設欄表頭：「{it["_hdr"]}」）'
    if gate == 'ABSTAIN':
        docs, kwr, hits, fl = it['_search']
        expl = "；".join(f"{d} p{p}：{it['search']['allow'].get((d, p), 'UNEXPLAINED')}" for d, p in fl)
        notes = (f'{notes}。已搜尋 {"、".join(docs)}（該產品在 corpus_v3 的相關文件；有中英兩版者兩版都搜），關鍵字 regex `{kwr}`，命中行數 '
                 + '、'.join(f'{d}={n}' for d, n in hits.items())
                 + '；逐行檢查是否同行有預設字樣，或所在表格表頭有預設欄且該格有值'
                 + (f'，旗標已逐一排除：{expl}' if fl else '，沒有任何旗標') + '。結論：沒有寫出此項的預設值。')
    it['_manual'] = manual
    out.append({'id': iid, 'question': it['q'], 'lang': it['lang'], 'type': 'fact', 'products': it['products'],
                'expected': it['expected'], 'gold': gold, 'trap': trap, 'other_table': other,
                'answer_value': av, 'trap_value': tv, 'expected_gate': gate, 'default_form': it['form'], 'notes': notes})

# set-level checks
ids = [o['id'] for o in out]
if len(set(ids)) != len(ids): errs.append('ids not unique')
if len(out) != 40: errs.append(f'{len(out)} items, need 40')
gc = collections.Counter(o['expected_gate'] for o in out)
if gc['PASS'] != 24 or gc['ABSTAIN'] != 16: errs.append(f'gate split {dict(gc)}')
fc = collections.Counter(o['default_form'] for o in out)
for f in ('a1', 'a2', 'a3', 'a4', 'a5', 'a6'):
    if fc[f] < 3: errs.append(f'form {f} only {fc[f]}')
mc = collections.Counter(it['_manual'] for it in I)
for m, n in mc.items():
    if n > 5: errs.append(f'manual {m} has {n} items')
if len(mc) < 8: errs.append(f'only {len(mc)} manuals')
sc = {series(m) for m in mc}
if len(sc) < 5: errs.append(f'only {len(sc)} series')
lc = collections.Counter(o['lang'] for o in out)
if not 25 <= lc['zh'] <= 28: errs.append(f'lang split {dict(lc)}')

print('\n'.join(errs) or f'ALL CHECKS PASS {len(out)}')
print('gate', dict(gc)); print('lang', dict(lc)); print('form', dict(sorted(fc.items())))
print('manual', dict(sorted(mc.items()))); print('series', sorted(sc))
if not errs:
    path = os.path.join(HERE, 'dev_default.jsonl')
    with open(path, 'w', encoding='utf-8') as f:
        for o in out: f.write(json.dumps(o, ensure_ascii=False) + '\n')
    print('sha256', hashlib.sha256(open(path, 'rb').read()).hexdigest())
